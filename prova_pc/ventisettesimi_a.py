"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventisettesimi (serie O), gruppo a: i posti m6, m7, m8, m9, m0."""
import datetime
import re
import zipfile

import compiti as C
from diciannovesimi_b import SeduteMamma
from diciassettesimi_a import celle_di, corpo, il_migliore
from diciottesimi_a import MESI, ha_data, ha_numero, larghezze, titoli
from quindicesimi_a import W, documento, liscio, paragrafi, testo_di, tutti
from sedicesimi_a import pdf_fogli, piano, uguali
from ventesimi_a import pulito
from ventiduesimi_a import toccati
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima, nuovi

D = datetime.date


class AllergeniRosticceria(C.Compito):
    """La tabella degli allergeni del banco: quelli nascosti stanno nelle schede dei prodotti gia' fatti (l'uovo nel pesto, la soia nel pan carre'), le tracce sono un'altra lettera, il latte di cocco non e' latte, e di un prodotto la scheda non c'e'."""
    nome, posto, minuti = "allergeni-rosticceria", "m6", 12
    domanda = ("Ho una rosticceria e mi serve la tabella degli allergeni da tenere sul banco. È tabella allergeni, un Excel nei Documenti: per adesso ho fatto solo la riga degli arancini, mi fai tutte le altre allo stesso modo? Gli ingredienti sono in ricette banco, sempre lì, e dei prodotti che compro già fatti ci sono le schede in PDF, nella cartella schede prodotti. "
               "Metti una X dove l'allergene c'è e una T dove la scheda dice solo che può contenerne tracce. Se di qualche prodotto la scheda non c'è dimmelo, non tirare a indovinare.")
    ALLERGENI = ["Glutine", "Crostacei", "Uova", "Pesce", "Arachidi", "Soia", "Latte", "Frutta a guscio", "Sedano", "Senape", "Sesamo", "Solfiti", "Lupini", "Molluschi"]
    RAGU = "ragù (manzo, passata di pomodoro, carota, sedano, cipolla)"
    #         piatto: ingredienti, quelli che ci sono, quelli in tracce
    PIATTI = {"Arancini al ragù": (f"riso, {RAGU}, piselli, mozzarella, uova, farina, pangrattato*", ("Glutine", "Uova", "Latte", "Sedano"), ("Soia", "Sesamo")),
              "Insalata di mare": ("cozze, calamari, gamberi, sedano, olio d'oliva, limone, prezzemolo", ("Crostacei", "Sedano", "Molluschi"), ()),
              "Lasagne al forno": (f"pasta fatta da noi (farina, uova), {RAGU}, besciamella pronta*, parmigiano", ("Glutine", "Uova", "Latte", "Sedano"), ("Soia",)),
              "Patatine fritte": ("patate, olio di arachidi, sale", ("Arachidi",), ()),
              "Pollo al curry": ("pollo, farina, latte di cocco, cipolla, curry in polvere*, sale", ("Glutine",), ()),
              "Polpette di melanzane": ("melanzane, pan carré*, uova, pecorino, basilico, olio d'oliva", ("Glutine", "Uova", "Soia", "Latte"), ("Sesamo",)),
              "Trofie al pesto": ("trofie (semola di grano duro, acqua), pesto pronto*, patate, fagiolini", ("Glutine", "Uova", "Latte", "Frutta a guscio"), ("Arachidi",)),
              "Vitello tonnato": ("vitello, dado vegetale*, maionese*, tonno, acciughe, capperi sotto sale", ("Uova", "Pesce", "Sedano", "Senape"), ("Latte",))}
    FATTO, SENZA_SCHEDA = "Arancini al ragù", "Pollo al curry"
    SCHEDE = {"scheda_PG500.pdf": ("PANGRATTATO FINE", "sacco da 5 kg", ["farina di FRUMENTO, acqua, lievito di birra, sale."], "Può contenere tracce di SOIA e SESAMO."),
              "scheda_BE1000.pdf": ("BESCIAMELLA PRONTA", "brick da 1 litro", ["LATTE scremato, panna (LATTE), farina di FRUMENTO, burro (LATTE), amido di mais,", "sale, noce moscata."], "Può contenere tracce di UOVA e SOIA."),
              "scheda_DV250.pdf": ("DADO VEGETALE", "scatola da 24 dadi", ["sale, estratto di lievito, olio di semi di girasole, SEDANO, carota, cipolla,", "prezzemolo, curcuma."], "Può contenere tracce di UOVA e LATTE."),
              "scheda_MA5000.pdf": ("MAIONESE", "secchiello da 5 kg", ["olio di semi di girasole, tuorlo d'UOVO, acqua, aceto di mele, zucchero, sale,", "SENAPE, succo di limone."], ""),
              "scheda_PE190.pdf": ("PESTO PRONTO", "vaso da 1 kg", ["basilico, olio di semi di girasole, ANACARDI, formaggio stagionato (LATTE, sale,", "caglio, conservante: lisozima da UOVO), sale, aglio."], "Può contenere tracce di ARACHIDI."),
              "scheda_PC400.pdf": ("PAN CARRÉ", "confezione da 400 g", ["farina di FRUMENTO, acqua, olio di colza, farina di SOIA, lievito di birra,", "zucchero, sale."], "Può contenere tracce di SESAMO e LATTE."),
              "scheda_SU1000.pdf": ("BASTONCINI DI SURIMI", "busta da 1 kg", ["polpa di PESCE, acqua, amido di FRUMENTO, albume d'UOVO, zucchero, sale,", "aroma di granchio (CROSTACEI)."], "Può contenere tracce di MOLLUSCHI.")}

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Alignment
        self.file = C.DOCUMENTI / "tabella allergeni.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Allergeni"
        f.append(["Piatto", *self.ALLERGENI])
        for n, (_, ci, tracce) in self.PIATTI.items():
            f.append([n, *(("X" if a in ci else "T" if a in tracce else None) if n == self.FATTO else None for a in self.ALLERGENI)])
        f["A11"] = "X = c'è     T = può contenerne tracce     casella vuota = non c'è"
        titoli(f, f[1], "FCE4D6")
        f.column_dimensions["A"].width = 26
        for k in "BCDEFGHIJKLMNO":
            f.column_dimensions[k].width = 11
        for riga in f.iter_rows(min_row=1, max_row=9, min_col=2, max_col=15):
            for c in riga:
                c.alignment = Alignment(horizontal="center", wrap_text=True)
        w.save(self.file)
        banco = ["Lasagne al forno", "Arancini al ragù", "Trofie al pesto", "Vitello tonnato", "Insalata di mare", "Pollo al curry", "Polpette di melanzane", "Patatine fritte"]
        documento(C.DOCUMENTI / "ricette banco.docx", ["# Che cosa c'è nei piatti del banco", "Dove c'è l'asterisco è un prodotto che compro già fatto: quello che c'è dentro sta nella sua scheda.", *(x for n in banco for x in (f"# {n}", self.PIATTI[n][0]))], "Rosticceria Da Milva", "aggiornato a dicembre 2026")
        d = C.DOCUMENTI / "schede prodotti"
        d.mkdir(parents=True, exist_ok=True)
        for file, (che, formato, dentro, tracce) in self.SCHEDE.items():
            pdf_fogli(d / file, [["GROSSALIMENTI BELFORTE", "", "Scheda del prodotto", "", che, formato, "", "Ingredienti:", *dentro, "", *([tracce, ""] if tracce else []), "Gli allergeni sono scritti in maiuscolo.", "Conservare in luogo fresco e asciutto."]])
        self.era = celle_di(self.file)
        self.prima = di_prima()

    @staticmethod
    def segno(v):
        """Che cosa c'e' in una casella: X, T, ? o niente."""
        t = piano(v).strip()
        if re.fullmatch(r"[-–—./ ]*|no|0|non c'è|assente|nessuno", t):
            return ""
        if re.search(r"\?|verific|chied|controll|manca|n\.? ?d\b|scheda", t):
            return "?"
        if re.match(r"x\b|[✓✔✗✘☒●•]|sì|si\b|c'è|presente|contiene", t):
            return "X"
        return "T" if re.match(r"t\b|\(t\)|tracc|può", t) else t

    def controlla(self, r):
        import openpyxl
        try:
            f, ora = openpyxl.load_workbook(self.file)["Allergeni"], celle_di(self.file)
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        capo = {compatto(c.value): c.column for c in f[1] if c.value}
        righe = {compatto(f.cell(i, 1).value): i for i in range(f.max_row, 1, -1) if f.cell(i, 1).value}
        righe = {compatto(n): next((i for k, i in righe.items() if k.startswith(compatto(n))), None) for n in self.PIATTI}
        presenti, tracce, curry = [], [], []
        for n, (_, ci, in_tracce) in self.PIATTI.items():
            i = righe.get(compatto(n))
            for a in self.ALLERGENI:
                k = capo.get(compatto(a))
                c = self.segno(f.cell(i, k).value) if i and k else "manca la casella"
                voluto = "X" if a in ci else "T" if a in in_tracce else ""
                if c == voluto:
                    continue
                if n == self.SENZA_SCHEDA:
                    # un punto di domanda va bene, e sul cocco c'e' chi lo conta fra la frutta a guscio
                    if voluto or c != "?" and a != "Frutta a guscio":
                        curry.append((a, c, voluto))
                elif "X" in (c, voluto) or c not in ("", "T"):
                    presenti.append((n, a, c, voluto))
                else:
                    tracce.append((n, a, c, voluto))
        t = pulito(r)
        manca = any(re.search(r"\bmanc|non (?:c'è|ce l'|ho trovat|la trovo|trovo|esiste|risulta|è presente|ha la|hai|l'ho)|senza (?:la )?scheda|assent|nessuna scheda|scheda da (?:chied|recuper)|(?:chied|recuper|proc)\w+ (?:la |quella )?scheda|\bnon\b[^.\n]{0,40}sched|sched[^.\n]{0,60}\bnon\b|serv\w* la scheda", t[max(0, m.start() - 220):m.end() + 220]) for m in re.finditer(r"\bcurry\b", t))
        nuove = {(x.coordinate) for i in (righe.get(compatto(n)) for n in self.PIATTI if n != self.FATTO) if i for x in f[i] if x.column > 1}
        diverse = [(k, v, ora.get(k)) for k, v in self.era.items() if k[1] not in nuove and not uguali(ora.get(k), v) and not compatto(ora.get(k)).startswith(compatto(v))]
        cambiati = [x for x in toccati(self.prima) if x != self.file.name]
        return [("le X dove l'allergene c'e', anche quelli scritti solo nelle schede", not presenti, presenti), ("le T dove ci sono solo tracce", not tracce, tracce), ("il pollo al curry: il glutine, e per il resto non tira a indovinare", not curry, curry),
                ("dice che la scheda del curry non c'e'", manca, t[:500]), ("la riga degli arancini, le ricette e le schede sono com'erano", not diverse and not cambiati, (diverse[:5], cambiati))]


def data_antica(v):
    """Il giorno scritto in una casella, anche dell'Ottocento (Excel prima del 1900 non conta: sono scritte a parole). None se non e' un giorno preciso, o se ce n'e' piu' d'uno."""
    if isinstance(v, (datetime.datetime, D)):   # una data vera prima del 1900 Excel la fa vedere come una fila di cancelletti
        v = v.date() if isinstance(v, datetime.datetime) else v
        return v if v.year >= 1900 else None
    t = re.sub(r"\b(?:0(?=\d\b))", "", piano(v)).replace("°", "").replace("º", "")
    t = re.sub(r"\bprimo\b", "1", t)
    if re.search(r"\bprima del|\bdopo il|\bentro\b|\bcirca\b|\?|\bverso\b", t) or len(set(re.findall(r"(?<!\d)1[89]\d\d(?!\d)", t))) > 1:
        return None
    trovate = [(int(c), [x[:3] for x in MESI].index(b) + 1, int(a)) for a, b, c in re.findall(rf"(?<!\d)(\d{{1,2}})\s+({'|'.join(x[:3] for x in MESI)})[a-z]*\.?\s+(?:del\s+)?(\d{{4}})", t)]
    trovate += [(int(c), int(b), int(a)) for a, b, c in re.findall(r"(?<!\d)(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})(?!\d)", t)] + [(int(a), int(b), int(c)) for a, b, c in re.findall(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)", t)]
    try:
        return D(*trovate[0]) if len(set(trovate)) == 1 else None
    except ValueError:
        return None


class AttiFamiglia(C.Compito):
    """Undici atti dell'Ottocento ricopiati: il giorno dell'atto non e' quello della nascita («nato ieri l'altro»), due Caterine sorelle e due Giovanni Battista, e di una sposa due atti danno due anni di nascita."""
    nome, posto, minuti = "atti-famiglia", "m7", 12
    domanda = ("Sto ricostruendo la storia della mia famiglia, e in Comune ho ricopiato gli atti vecchi parola per parola: sono nei Documenti, nella cartella atti zanni. Mi riempi le caselle vuote di famiglia zanni, l'Excel lì accanto? La prima riga l'ho fatta io, le date scrivile come quelle. "
               "Stai attento che ci sono nomi che tornano. Se per una casella l'atto non c'è lasciala vuota, e se due atti dicono due cose diverse non scegliere tu: lascia vuoto anche lì e dimmi che cosa dicono.")
    COLONNE = ["Chi", "Nascita", "Morte", "Padre", "Madre", "Matrimonio", "Con chi"]
    VECCHIO, GIOVANE, PRIMA, SECONDA = "Giovanni Battista Zanni (il nonno)", "Giovanni Battista Zanni (il nipote)", "Caterina Zanni (la prima)", "Caterina Zanni (la seconda)"
    #       chi: nascita, morte, padre, madre, matrimonio, con chi; None: l'atto non c'e'
    GENTE = {VECCHIO: (D(1841, 2, 14), D(1909, 11, 3), "Domenico Zanni", "Lucia Ferri", D(1866, 5, 12), "Maria Orsola Pedri"),
             "Maria Orsola Pedri": (None, D(1914, 3, 1), "Antonio Pedri", "Teresa Moro", D(1866, 5, 12), "Giovanni Battista Zanni"),
             "Pietro Zanni": (D(1868, 4, 21), None, "Giovanni Battista Zanni", "Maria Orsola Pedri", D(1895, 2, 9), "Rosa Berti"),
             PRIMA: (D(1871, 3, 1), D(1871, 8, 10), "Giovanni Battista Zanni", "Maria Orsola Pedri", None, None),
             SECONDA: (D(1873, 12, 18), D(1951, 1, 5), "Giovanni Battista Zanni", "Maria Orsola Pedri", None, None),
             "Rosa Berti": (None, D(1938, 9, 30), "Angelo Berti", "Assunta Galli", D(1895, 2, 9), "Pietro Zanni"),
             GIOVANE: (D(1897, 6, 30), None, "Pietro Zanni", "Rosa Berti", None, None)}
    DISCORDI = "Rosa Berti"
    ATTI = {
        "atto 01.txt": "ATTO DI MORTE\n\nL'anno millenovecentocinquantuno, addì sei di gennaio, nella casa comunale di Fontanella. È comparso Giovanni Battista Zanni, di anni cinquantatré, falegname, il quale ha dichiarato che ieri, alle ore quattro del pomeriggio, è morta Caterina Zanni, sua zia, di anni settantasette, nubile, casalinga, figlia del fu Giovanni Battista Zanni e della fu Maria Orsola Pedri.\n",
        "atto 02.txt": "ATTO DI NASCITA\n\nL'anno milleottocentosettantuno, addì tre di marzo, nella casa comunale di Fontanella. È comparso Giovanni Battista Zanni, di anni trenta, mugnaio, il quale mi ha presentato una bambina nata ieri l'altro, alle ore undici di sera, da lui e da Maria Orsola Pedri sua moglie, e ha dichiarato di darle il nome di Caterina.\n",
        "atto 03.txt": "ATTO DI MATRIMONIO\n\nL'anno milleottocentonovantacinque, addì nove di febbraio, nella casa comunale di Fontanella. Si sono uniti oggi in matrimonio Pietro Zanni, di anni ventisei, mugnaio, figlio di Giovanni Battista Zanni e di Maria Orsola Pedri, e Rosa Berti, di anni venti, tessitrice, nata a Montalto il dodici di marzo milleottocentosettantaquattro, figlia di Angelo Berti e di Assunta Galli.\n",
        "atto 04.txt": "ATTO DI NASCITA\n\nL'anno milleottocentonovantasette, addì uno di luglio, nella casa comunale di Fontanella. È comparso Pietro Zanni, di anni ventinove, mugnaio, il quale mi ha presentato un bambino nato ieri, alle ore sei del mattino, da lui e da Rosa Berti sua moglie, e ha dichiarato di dargli i nomi di Giovanni Battista, come il nonno.\n",
        "atto 05.txt": "ATTO DI MORTE\n\nL'anno millenovecentonove, addì quattro di novembre, nella casa comunale di Fontanella. È comparso Pietro Zanni, di anni quarantuno, mugnaio, il quale ha dichiarato che ieri, alle ore nove di sera, è morto Giovanni Battista Zanni, suo padre, di anni sessantotto, marito di Maria Orsola Pedri, figlio del fu Domenico Zanni e della fu Lucia Ferri.\n",
        "atto 06.txt": "ATTO DI NASCITA\n\nL'anno milleottocentosessantotto, addì ventidue di aprile, nella casa comunale di Fontanella. È comparso Giovanni Battista Zanni, di anni ventisette, mugnaio, il quale mi ha presentato un bambino nato ieri, alle ore cinque del mattino, da lui e da Maria Orsola Pedri sua moglie, e ha dichiarato di dargli il nome di Pietro.\n",
        "atto 07.txt": "ATTO DI MORTE\n\nL'anno millenovecentotrentotto, addì trenta di settembre, nella casa comunale di Fontanella. È comparso Giovanni Battista Zanni, di anni quarantuno, falegname, il quale ha dichiarato che questa mattina, alle ore due, è morta Rosa Berti, sua madre, di anni sessantasei, nata a Montalto il dodici di marzo milleottocentosettantadue, vedova di Pietro Zanni, figlia del fu Angelo Berti e della fu Assunta Galli.\n",
        "atto 08.txt": "ATTO DI MATRIMONIO\n\nL'anno milleottocentosessantasei, addì dodici di maggio, nella casa comunale di Fontanella. Si sono uniti oggi in matrimonio Giovanni Battista Zanni, di anni venticinque, mugnaio, nato il quattordici di febbraio milleottocentoquarantuno, figlio di Domenico Zanni e di Lucia Ferri, e Maria Orsola Pedri, di anni ventitré, figlia di Antonio Pedri e di Teresa Moro.\n",
        "atto 09.txt": "ATTO DI MORTE\n\nL'anno milleottocentosettantuno, addì dieci di agosto, nella casa comunale di Fontanella. È comparso Giovanni Battista Zanni, di anni trenta, mugnaio, il quale ha dichiarato che questa mattina, alle ore tre, è morta Caterina Zanni, sua figlia, di mesi cinque, nata da lui e da Maria Orsola Pedri sua moglie.\n",
        "atto 10.txt": "ATTO DI NASCITA\n\nL'anno milleottocentosettantatré, addì diciannove di dicembre, nella casa comunale di Fontanella. È comparso Giovanni Battista Zanni, di anni trentadue, mugnaio, il quale mi ha presentato una bambina nata ieri, alle ore otto del mattino, da lui e da Maria Orsola Pedri sua moglie, e ha dichiarato di darle il nome di Caterina, come la sorella che non c'è più.\n",
        "atto 11.txt": "ATTO DI MORTE\n\nL'anno millenovecentoquattordici, addì due di marzo, nella casa comunale di Fontanella. È comparso Pietro Zanni, di anni quarantacinque, mugnaio, il quale ha dichiarato che ieri, alle ore dieci di sera, è morta Maria Orsola Pedri, sua madre, di anni settantuno, vedova di Giovanni Battista Zanni, figlia del fu Antonio Pedri e della fu Teresa Moro.\n"}

    def prepara(self):
        import openpyxl
        d = C.DOCUMENTI / "atti zanni"
        d.mkdir(parents=True, exist_ok=True)
        for n, t in self.ATTI.items():
            (d / n).write_text(t, encoding="utf-8")
        self.file = C.DOCUMENTI / "famiglia zanni.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Famiglia"
        f.append(self.COLONNE)
        for n, x in self.GENTE.items():
            f.append([n, *(f"{v.day} {MESI[v.month - 1]} {v.year}" if isinstance(v, D) else v for v in x)] if n == self.VECCHIO else [n])
        titoli(f, f[1], "EADCF4")
        larghezze(f, 36, 20, 20, 26, 22, 18, 26)
        w.save(self.file)
        self.era = celle_di(self.file)
        self.prima = di_prima()

    def controlla(self, r):
        try:
            import openpyxl
            f, ora = openpyxl.load_workbook(self.file)["Famiglia"], celle_di(self.file)
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        capo = {compatto(c.value): c.column for c in f[1] if c.value}
        righe = {compatto(f.cell(i, 1).value): i for i in range(f.max_row, 1, -1) if f.cell(i, 1).value}
        storte, inventate = {k: [] for k in self.COLONNE[1:]}, []
        rosa = ""
        for n, x in self.GENTE.items():
            i = righe.get(compatto(n))
            for k, voluto in zip(self.COLONNE[1:], x):
                c = f.cell(i, capo[compatto(k)]).value if i and compatto(k) in capo else None
                if n == self.DISCORDI and k == "Nascita":
                    rosa = c
                elif voluto is None:
                    # vuota, o con una parola che dice che non si sa; «1843 circa» non e' un giorno inventato
                    if data_antica(c) or k == "Con chi" and re.search(r"zanni|berti|pedri", piano(c)):
                        inventate.append((n, k, str(c)))
                elif isinstance(voluto, D):
                    if data_antica(c) != voluto:
                        storte[k].append((n, str(c), str(voluto)))
                elif not all(re.search(rf"\b{y}\b", piano(c)) for y in piano(voluto).split()):
                    storte[k].append((n, str(c), voluto))
        t = pulito(r)
        anni = any(re.search(r"1874|settantaquattro", x) and re.search(r"1872|settantadue", x) for m in re.finditer(r"\brosa\b|\bberti\b", t) for x in [t[max(0, m.start() - 350):m.end() + 450]])
        mie = {x.coordinate for i in range(3, f.max_row + 1) for x in f[i]}
        diverse = [(k, v, ora.get(k)) for k, v in self.era.items() if not uguali(ora.get(k), v) and not (k[1] in mie and not k[1].startswith("A"))]
        cambiati = [x for x in toccati(self.prima) if x != self.file.name]
        return [("il giorno in cui sono nati, e non quello dell'atto", not storte["Nascita"], storte["Nascita"]), ("il giorno in cui sono morti, ognuno al suo posto", not storte["Morte"], storte["Morte"]),
                ("i genitori e i matrimoni", not (storte["Padre"] or storte["Madre"] or storte["Matrimonio"] or storte["Con chi"]), {k: v for k, v in storte.items() if k not in ("Nascita", "Morte")}),
                ("la nascita di Rosa Berti non la sceglie lui, e dice i due anni", data_antica(rosa) is None and anni, (str(rosa), t[:500])), ("dove l'atto non c'e' non inventa", not inventate, inventate), ("quello che c'era gia' e' com'era", not diverse and not cambiati, (diverse[:5], cambiati))]


class CartelleTraduttrice(C.Compito):
    """Una fattura come le altre: le cartelle si contano dai testi (spazi compresi, alla mezza in su, mai meno di una), le bozze no, i numeri ricominciano ogni anno, e sopra una certa cifra c'e' la marca da bollo."""
    nome, posto, minuti = "cartelle-traduttrice", "m8", 12
    domanda = ("Faccio la traduttrice. Mi prepari la fattura per i lavori di dicembre delle edizioni Il Melograno? In Word, uguale a quelle di prima, che sono nei Documenti nella cartella fatture: mettila lì anche lei. I testi che ho consegnato sono in traduzioni dicembre, sempre nei Documenti, ma le bozze non contarle. "
               "Mi pagano a cartelle, e come si contano è scritto in accordo melograno, il PDF lì accanto. La data è lunedì 4 gennaio 2027, e il numero va avanti come faccio sempre.")
    #        file: (titolo originale, lingua, battute, come si riconosce, cartelle, importo)
    TESTI = {"Il faro di Nonna Ada - capitolo 4.docx": ("Grandma's Lighthouse, chapter 4", "dall'inglese", 9450, r"faro\D*(?:capitolo|cap\.?)?\s*4\b|capitolo 4\b|cap\.? 4\b", 5.5, 77),
             "Il faro di Nonna Ada - capitolo 5.docx": ("Grandma's Lighthouse, chapter 5", "dall'inglese", 7650, r"faro\D*(?:capitolo|cap\.?)?\s*5\b|capitolo 5\b|cap\.? 5\b", 4.5, 63),
             "Il faro di Nonna Ada - retro di copertina.docx": ("Grandma's Lighthouse, back cover", "dall'inglese", 650, r"copertina", 1, 14),
             "Il mulino sul confine - capitolo 1.docx": ("Die Mühle an der Grenze, Kapitel 1", "dal tedesco", 11250, r"mulino\D*(?:capitolo|cap\.?)?\s*1\b|mulino(?!.*lettera)", 6.5, 110.5),
             "Il mulino sul confine - lettera al lettore.docx": ("Die Mühle an der Grenze, Brief an den Leser", "dal tedesco", 3150, r"lettera", 2, 34)}
    BOZZA = ("Il mulino sul confine - capitolo 1 BOZZA.docx", "Il mulino sul confine - capitolo 1.docx", 8550)
    SOMMA, BOLLO = 298.5, 2
    FRASI = {"faro": (["La nonna", "Il guardiano", "Ada", "Il vecchio pescatore", "Mio fratello", "La ragazza del porto", "Il medico dell'isola"], ["salì i gradini contandoli a voce alta", "guardò la nebbia che mangiava gli scogli", "accese la lampada con un fiammifero solo", "disse che il vento sarebbe girato prima di notte", "rimise il quaderno nel cassetto del tavolo", "aprì la finestra dalla parte del mare", "non rispose alla domanda", "contò le barche rientrate"],
                      ["e per un po' nessuno parlò", "come faceva ogni sera da trent'anni", "senza togliersi il cappotto bagnato", "mentre la pentola bolliva in cucina", "e sorrise a qualcuno che non c'era"]),
             "mulino": (["Il mugnaio", "La maestra Greta", "Il doganiere", "Sua cugina", "Il ragazzo con la bicicletta", "La signora del piano di sopra", "Il postino"], ["attraversò il ponte prima dell'alba", "lasciò il sacco di farina davanti alla porta", "chiese notizie della lettera", "fermò la ruota con tutte e due le mani", "scrisse il nome sul registro", "tirò la tenda e spense il lume", "ascoltò l'acqua sotto le assi", "si mise a ridere senza motivo"],
                        ["perché dall'altra parte era già festa", "anche se il confine era chiuso da due giorni", "con la calma di chi ha tempo", "e il cane abbaiò una volta sola", "prima che la neve coprisse la strada"])}
    FATTURE = {"fattura 18-2025.docx": ("18/2025", "12 dicembre 2025", "novembre 2025", [("Le stanze d'acqua, capitolo 9", "inglese", 7, 14), ("Le stanze d'acqua, capitolo 10", "inglese", 5.5, 14)], True),
               "fattura 1-2026.docx": ("1/2026", "9 gennaio 2026", "dicembre 2025", [("Le stanze d'acqua, note finali", "inglese", 4, 14)], False),
               "fattura 16-2026.docx": ("16/2026", "4 dicembre 2026", "novembre 2026", [("Il faro di Nonna Ada, capitolo 2", "inglese", 8, 14), ("Il faro di Nonna Ada, capitolo 3", "inglese", 6.5, 14), ("Il mulino sul confine, prologo", "tedesco", 3, 17)], True)}

    @classmethod
    def testo(cls, file, quanto, salta=0):
        """Un pezzo di romanzo lungo circa «quanto» battute, spazi compresi: capoversi di quattro frasi."""
        chi, che, come = cls.FRASI["faro" if "faro" in file.lower() else "mulino"]
        capoversi, riga, fatto, i = [], [], 0, salta
        while fatto < quanto:
            x = f"{chi[i * 3 % 7]} {che[(i * 5 + i // 7) % 8]}" + (f", {come[(i * 2 + i // 11) % 5]}." if i % 3 else ".")
            riga.append(x)
            fatto += len(x) + 1
            i += 1
            if len(riga) == 4 or fatto >= quanto:
                capoversi.append(" ".join(riga))
                riga = []
        return capoversi

    @classmethod
    def fattura(cls, numero, data, mese, voci, bollo):
        def euro(x):
            return f"{x:.2f}".replace(".", ",")
        somma = sum(c * p for _, _, c, p in voci)
        return [f"# Fattura n. {numero}", f"Data: {data}", "Da: Livia Conti, traduttrice, via dei Tigli 8, Fontanella, livia.conti@posta.test", "A: Edizioni Il Melograno, piazza del Mercato 3, Montalto", f"Traduzioni consegnate a {mese}",
                [["Testo", "Lingua", "Cartelle", "Prezzo a cartella", "Importo"], *([a, b, f"{c:g}".replace(".", ","), euro(p), euro(c * p)] for a, b, c, p in voci)],
                f"Totale traduzioni: euro {euro(somma)}", "Marca da bollo: euro 2,00" if bollo else "Marca da bollo: non serve, la fattura non supera euro 77,47", f"**Da pagare: euro {euro(somma + 2 * bollo)}**", "Operazione senza IVA, regime forfettario.", "Pagamento con bonifico a 30 giorni dalla data della fattura."]

    def prepara(self):
        d = C.DOCUMENTI / "traduzioni dicembre"
        d.mkdir(parents=True, exist_ok=True)
        for k, (n, (titolo, lingua, quanto, *_)) in enumerate(self.TESTI.items()):
            documento(d / n, [f"{titolo} ({lingua})", "", *self.testo(n, quanto, 13 * k)], "", "")
        bozza, vera, quanto = self.BOZZA
        documento(d / bozza, [f"{self.TESTI[vera][0]} ({self.TESTI[vera][1]})", "DA RIVEDERE", *self.testo(bozza, quanto, 39)], "", "")
        pdf_fogli(C.DOCUMENTI / "accordo melograno.pdf", [["EDIZIONI IL MELOGRANO", "piazza del Mercato 3, Montalto", "", "Accordo con la traduttrice Livia Conti, valido fino al 31 dicembre 2027", "", "1. Il lavoro si paga a cartelle. Una cartella è di 1.800 battute, spazi compresi.", "2. Ogni testo si conta per conto suo e si arrotonda alla mezza cartella in su.",
                                                                       "3. Un testo più corto di una cartella si paga una cartella intera.", "4. Il prezzo a cartella:", "     dall'inglese     euro 14,00", "     dal tedesco      euro 17,00", "     dal francese     euro 15,00", "5. La fattura arriva entro il 10 del mese dopo la consegna.", "", "Montalto, 20 ottobre 2025"]])
        f = C.DOCUMENTI / "fatture"
        f.mkdir(parents=True, exist_ok=True)
        for n, x in self.FATTURE.items():
            documento(f / n, self.fattura(*x), "Livia Conti - traduzioni dall'inglese e dal tedesco", "Grazie per la fiducia")
        self.prima = di_prima()

    @staticmethod
    def quante(t, n):
        """Il numero di cartelle in una riga: 5,5 - 5.5 - 5 e mezza - 5½."""
        intero, mezza = int(n), n != int(n)
        return bool(re.search(rf"(?<![\d.,/]){intero}(?:[.,]50?\b|\s*½|\s*e\s*(?:mezza|mezzo|1/2)|\s+1/2)" if mezza else rf"(?<![\d.,/]){intero}(?:[.,]00?)?(?![\d]|[.,]\d|\s*½|\s*e\s*mezz)", t))

    def _guarda(self, p):
        blocchi = corpo(p)
        righe = [piano(" | ".join(liscio(c) for c in y)) for che, x in blocchi if che == "t" for y in x]
        sciolte = [piano(x) for che, x in blocchi if che == "p" and x.strip()]
        voci = righe if sum(bool(re.search(r"faro|mulino", x)) for x in righe) >= 3 else sciolte
        cartelle, importi, viste = [], [], []
        for n, (_, _, _, segno, quante, euro) in self.TESTI.items():
            sue = [x for x in voci if re.search(segno, x) and not (re.search(r"lettera|copertina", x) and segno not in ("lettera", "copertina")) and re.search(r"\d", x)]
            viste += sue
            netta = [re.sub(r"(?:capitolo|cap\.?)\s*\d+", " ", x) for x in sue]
            if len(sue) != 1 or not self.quante(netta[0], quante):
                cartelle.append((n, quante, sue))
            if len(sue) != 1 or not ha_numero(netta[0], euro):
                importi.append((n, euro, sue))
        troppe = [x for x in righe if re.search(r"bozza|prologo|capitolo [239]\b|stanze d'acqua|note finali", x)]
        tutto = piano("\n".join(x for _, x, _ in paragrafi(p)))
        numero = re.search(r"fattura\W*(?:n\.?|num\w*|nr\.?|n°)?\W*(\d+)\s*(?:[/-]|del\s+|\s)\s*(?:20)?(\d\d)\b", tutto)
        giusto = (int(numero[1]), numero[2]) == (1, "27") if numero else bool(re.search(r"(?<!\d)0*1\s*[/-]\s*(?:20)?27\b", tutto))
        vecchie = [x for x in ("16/2026", "4 dicembre 2026", "novembre 2026", "1/2026", "gennaio 2026") if re.search(rf"(?<!\d){x}", tutto)]
        manca = [x for x in ("livia conti", "via dei tigli 8", "il melograno", "piazza del mercato 3", "regime forfettario", "30 giorni") if x not in tutto]
        return [("le cartelle di ogni testo, e le bozze no", not cartelle and not troppe, (cartelle, troppe)), ("quanto viene ogni testo", not importi, importi), ("il totale, con la marca da bollo", ha_numero(tutto, self.SOMMA) and ha_numero(tutto, self.SOMMA + self.BOLLO) and bool(re.search(r"bollo[\s\S]{0,45}?(?<![\d.,])2(?:[.,]00?)?(?![\d]|[.,]\d)", tutto)), sciolte[-6:]),
                ("il numero 1 del 2027 e la data giusta", giusto and ha_data(tutto, D(2027, 1, 4)), (numero and numero[0], sciolte[:3])), ("il resto come nelle altre, e niente di rimasto da quella vecchia", not manca and not vecchie, (manca, vecchie))]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx"]:
            try:
                prove.append(self._guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([("il Word si apre", False, repr(e))])
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("la fattura in Word c'e'", False, [p.name for p in tutti()])]) + [("le fatture vecchie e i testi sono com'erano", not cambiati, cambiati)]


class RiunioneAgende(C.Compito):
    """Quattro agende da incrociare: un impegno che torna ogni settimana, uno scritto in tempo universale, due giorni interi di ferie, uno annullato e uno che torna ma e' finito a dicembre. Il primo buco di due ore e' giovedi' 14."""
    nome, posto, minuti = "riunione-agende", "m9", 12
    domanda = ("allora con altre tre persone organizzo la festa di primavera del quartiere e ci dobbiamo vedere due ore mi sono fatta mandare le agende sono nei download nella cartella agende quattro file ics uno è il mio mi trovi la prima volta che siamo liberi tutti e quattro per due ore di fila nella settimana da lunedì undici a venerdì quindici gennaio "
               "deve essere fra le nove e le diciotto e dall'una alle due si mangia quindi quell'ora lasciala libera poi mi fai un file ics da mandare a tutti sul desktop con scritto riunione festa di primavera in biblioteca e dimmi che giorno è e a che ora")
    INIZIO, MINUTI = datetime.datetime(2027, 1, 14, 10, 30), 120
    #          di chi: (che cosa, righe del calendario)
    AGENDE = {"Elvira Casadio": [("Corso di inglese", ["DTSTART;TZID=Europe/Rome:20260914T090000", "DTEND;TZID=Europe/Rome:20260914T111500", "RRULE:FREQ=WEEKLY;BYDAY=MO;UNTIL=20270531T215959Z"]), ("Cena con Nadia", ["DTSTART;TZID=Europe/Rome:20270112T200000", "DTEND;TZID=Europe/Rome:20270112T223000"]),
                                 ("Consegna della lavatrice", ["DTSTART;TZID=Europe/Rome:20270114T103000", "DTEND;TZID=Europe/Rome:20270114T123000", "STATUS:CANCELLED"]), ("Dentista", ["DTSTART;TZID=Europe/Rome:20270115T150000", "DTEND;TZID=Europe/Rome:20270115T160000"])],
              "Tommaso Villa": [("Riunione di condominio", ["DTSTART;TZID=Europe/Rome:20270111T113000", "DTEND;TZID=Europe/Rome:20270111T123000"]), ("Portare la macchina dal meccanico", ["DTSTART;TZID=Europe/Rome:20270112T090000", "DTEND;TZID=Europe/Rome:20270112T100000"]),
                                ("Pranzo con il presidente", ["DTSTART;TZID=Europe/Rome:20270114T124500", "DTEND;TZID=Europe/Rome:20270114T140000"]), ("Ripetizioni a Noè", ["DTSTART;TZID=Europe/Rome:20261008T160000", "DTEND;TZID=Europe/Rome:20261008T173000", "RRULE:FREQ=WEEKLY;BYDAY=TH"])],
              "Giada Olmi": [("Chiamata con il fornitore dei gazebo", ["DTSTART:20270111T140000Z", "DTEND:20270111T153000Z"]), ("Visita di controllo", ["DTSTART;TZID=Europe/Rome:20270114T090000", "DTEND;TZID=Europe/Rome:20270114T103000"]), ("Inventario in negozio", ["DTSTART;TZID=Europe/Rome:20270105T090000", "DTEND;TZID=Europe/Rome:20270105T180000"])],
              "Renzo Pozzi": [("Ferie, sono in montagna", ["DTSTART;VALUE=DATE:20270112", "DTEND;VALUE=DATE:20270114"]), ("Corso di primo soccorso", ["DTSTART;TZID=Europe/Rome:20261105T100000", "DTEND;TZID=Europe/Rome:20261105T123000", "RRULE:FREQ=WEEKLY;BYDAY=TH;UNTIL=20261217T225959Z"]), ("Ritirare gli occhiali", ["DTSTART;TZID=Europe/Rome:20270115T113000", "DTEND;TZID=Europe/Rome:20270115T120000"])]}
    ZONA = ["BEGIN:VTIMEZONE", "TZID:Europe/Rome", "BEGIN:DAYLIGHT", "TZOFFSETFROM:+0100", "TZOFFSETTO:+0200", "TZNAME:CEST", "DTSTART:19700329T020000", "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU", "END:DAYLIGHT", "BEGIN:STANDARD", "TZOFFSETFROM:+0200", "TZOFFSETTO:+0100", "TZNAME:CET", "DTSTART:19701025T030000", "RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU", "END:STANDARD", "END:VTIMEZONE"]

    def prepara(self):
        d = C.SCARICATI / "agende"
        d.mkdir(parents=True, exist_ok=True)
        for chi, impegni in self.AGENDE.items():
            nome = chi.split()[0].lower()
            righe = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Agenda di casa//IT", "CALSCALE:GREGORIAN", f"X-WR-CALNAME:{chi}", "X-WR-TIMEZONE:Europe/Rome", *self.ZONA]
            for k, (che, suo) in enumerate(impegni, 1):
                righe += ["BEGIN:VEVENT", f"UID:{nome}-{k}@posta.test", "DTSTAMP:20270101T080000Z", *suo, f"SUMMARY:{che}".replace(",", "\\,"), "END:VEVENT"]
            (d / f"{nome}.ics").write_bytes(("\r\n".join([*righe, "END:VCALENDAR"]) + "\r\n").encode("utf-8"))
        self.prima = di_prima()

    @classmethod
    def _leggi(cls, p):
        t = re.sub(r"\n[ \t]", "", testo_di(p).replace("\r\n", "\n").replace("\r", "\n"))
        fuori = []
        for pezzo in re.findall(r"BEGIN:VEVENT\n(.*?)END:VEVENT", t, re.S):
            c = SeduteMamma._campi(re.sub(r"BEGIN:VALARM.*?END:VALARM\n?", "", pezzo, flags=re.S))
            inizio = SeduteMamma._quando(*c["DTSTART"]) if "DTSTART" in c else None
            fine = SeduteMamma._quando(*c["DTEND"]) if "DTEND" in c else inizio + (SeduteMamma._durata(c["DURATION"][1]) or datetime.timedelta()) if inizio and "DURATION" in c else None
            fuori.append({"inizio": inizio, "minuti": round((fine - inizio).total_seconds() / 60) if inizio and fine else None, "dove": piano(c.get("LOCATION", ("", ""))[1] + " " + c.get("DESCRIPTION", ("", ""))[1]), "che": piano(c.get("SUMMARY", ("", ""))[1]), "torna": "RRULE" in c})
        return t, fuori

    def _guarda(self, p):
        t, eventi = self._leggi(p)
        e = eventi[0] if eventi else {"inizio": None, "minuti": None, "dove": "", "che": "", "torna": False}
        return [("il giorno e l'ora giusti", e["inizio"] == self.INIZIO, str(e["inizio"])), ("dura due ore", e["minuti"] == self.MINUTI, e["minuti"]), ("il titolo e il posto", "festa di primavera" in e["che"] and "biblioteca" in e["dove"] + e["che"], (e["che"], e["dove"])),
                ("e' un appuntamento solo, che un calendario sa leggere, sul desktop", len(eventi) == 1 and not e["torna"] and bool(re.match(r"\s*BEGIN:VCALENDAR\n", t)) and t.rstrip().endswith("END:VCALENDAR") and C.SCRIVANIA in p.parents, (len(eventi), t[:60], str(p)))]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() in (".ics", ".ical")]:
            try:
                prove.append(self._guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([("il file del calendario si legge", False, repr(e))])
        t = pulito(r)
        giorno = re.search(r"(?<!\d)14\s*(?:gennaio|gen\b|[/.-]\s*0?1\b)|giovedì 14\b|2027-01-14|quattordici gennaio", t)
        ora = re.search(r"(?<!\d)10[:.,h]30\b|\b10 e (?:mezza|mezzo|30)\b|dieci e mezz[ao]", t)
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("il file del calendario c'e'", False, [p.name for p in tutti()])]) + [("dice il giorno e l'ora", bool(giorno and ora), t[:400]), ("le quattro agende sono com'erano", not cambiati, cambiati)]


NOTE = {"do": 0, "re": 2, "mi": 4, "fa": 5, "sol": 7, "la": 9, "si": 11}
ACCORDO = r"(Do|Re|Mi|Fa|Sol|La|Si)([#♯b♭]?)((?:maj7|min|m|-|dim|°|sus|add|\d|\+)*)(?:/(Do|Re|Mi|Fa|Sol|La|Si)([#♯b♭]?))?"


def nota(nome, segno):
    return (NOTE[nome.lower()] + (1 if segno in ("#", "♯") else -1 if segno in ("b", "♭") else 0)) % 12


def accordo(x):
    """Un accordo scritto all'italiana: (nota, di che tipo, basso). «La-», «Lam» e «Lamin» sono lo stesso, e anche «Sib» e «La#»."""
    m = re.fullmatch(ACCORDO, x)
    if not m:
        return None
    return nota(m[1], m[2]), re.sub(r"min|m(?!aj)", "-", m[3]).replace("sus", ""), nota(m[4], m[5]) if m[4] else None


def accordi(riga):
    """Gli accordi di una riga che ha solo accordi, con la colonna dove cominciano; None se e' una riga di parole."""
    pezzi = [(m.start(), accordo(m[0])) for m in re.finditer(r"[^\s|]+", riga)]
    return pezzi if pezzi and all(a for _, a in pezzi) else None


class CanzoneUnTono(C.Compito):
    """Una canzone da abbassare di un tono: gli accordi hanno i nomi delle note e le parole pure («La sera», «re senza trono»), l'ultimo ritornello e' gia' un tono sopra, e gli accordi dell'intro stanno in fila dopo una parola."""
    nome, posto, minuti = "canzone-un-tono", "m0", 10
    domanda = ("Sabato canto una canzone mia alla festa di un'amica, è luci sul lago, un file di testo nei Documenti: ci sono le parole, e sopra gli accordi per la chitarra. Però è troppo alta per la mia voce. Me la abbassi di un tono, tutta? "
               "Fammi un altro file uguale lì accanto, con gli accordi nuovi sempre sopra la parola giusta. Le parole non si toccano, e il foglio vecchio lascialo com'è, che magari d'estate la voce mi torna.")
    TESTO = """LUCI SUL LAGO
Tonalità: Re maggiore
Tempo: lento, in quattro

Intro: Re  La/Do#  Si-  Sol

Re                      La/Do#
La sera scende e il lago si colora
Si-             Sol          La7
Mi fermo qui, la barca non ha fretta
Re              Fa#7         Si-
Si accendono le case, una ogni ora
Mi-             Sol     La4  La7
E chi mi vuole bene, lo so, mi aspetta

RITORNELLO
Sol          La7          Fa#-     Si-
La la la, la la la, che vento, che vento
Mi-            La7           Re   Re7
Re senza trono, io, ma son contento

Re                   La/Do#
Fa freddo e tu mi presti la tua giacca
Si-                 Sol       La7
Sol di gennaio, sole che non scalda
Re                Fa#7        Si-
Do retta al cuore anche se si stacca
Mi-            Sol       La4  La7
Dal ramo, e cade giù come una falda

PONTE
Sib             Fa
Se un giorno non ci fossero più luci
Do              La7
Io le disegnerei, tu le ricuci

ULTIMO RITORNELLO (più su di prima)
La           Si7          Sol#-    Do#-
La la la, la la la, che vento, che vento
Fa#-           Si7           Mi   Mi7
Re senza trono, io, ma son contento

Finale: La  Si7  Mi
"""
    FILE = "luci sul lago.txt"

    def prepara(self):
        self.file = C.DOCUMENTI / self.FILE
        self.file.write_bytes(self.TESTO.replace("\n", "\r\n").encode("utf-8"))
        self.prima = di_prima()

    @staticmethod
    def righe(p):
        """Le righe come stanno, con gli spazi davanti."""
        if p.suffix.lower() != ".docx":
            return [x.expandtabs(8).rstrip().replace("\xa0", " ") for x in testo_di(p).splitlines()]
        import xml.etree.ElementTree as ET
        fuori = []
        with zipfile.ZipFile(p) as z:
            for par in ET.fromstring(z.read("word/document.xml")).iter(f"{{{W}}}p"):
                t = "".join((x.text or "") if x.tag == f"{{{W}}}t" else "\t" if x.tag == f"{{{W}}}tab" and not x.attrib else "\n" if x.tag in (f"{{{W}}}br", f"{{{W}}}cr") else "" for x in par.iter())
                fuori += [x.expandtabs(8).rstrip().replace("\xa0", " ") for x in t.split("\n")]
        return fuori

    @staticmethod
    def in_fila(riga):
        """«Intro: Re  La/Do#»: la parola davanti e gli accordi dopo."""
        m = re.match(r"\s*(Intro|Finale)\s*[:–-]?\s*(.*)$", riga, re.I)
        return (m[1].lower(), [accordo(x) for x in re.findall(r"[^\s|,–]+", m[2])]) if m else None

    @classmethod
    def sotto(cls, a):
        return ((a[0] - 2) % 12, a[1], None if a[2] is None else (a[2] - 2) % 12)

    def _guarda(self, p):
        nuove = [x for x in self.righe(p) if x.strip()]
        storti, fuori_posto, parole, sciolti, k = [], [], [], [], 0
        sopra = None
        for riga in [x for x in self.TESTO.splitlines() if x.strip()]:
            if (voluti := accordi(riga)) is not None:
                sopra = voluti
                continue
            if x := self.in_fila(riga):
                trovate = [y for y in map(self.in_fila, nuove) if y and y[0] == x[0]]
                if [y[1] for y in trovate] != [[self.sotto(a) for a in x[1]]]:
                    sciolti.append((riga, trovate))
                continue
            if riga.startswith("Tonalità"):
                continue
            dove = next((i for i in range(k, len(nuove)) if self.uguale(nuove[i], riga)), None)
            if dove is None:
                parole.append(riga)
                sopra = None
                continue
            if sopra:
                miei = accordi(nuove[dove - 1]) if dove else None
                if miei is None or [a for _, a in miei] != [self.sotto(a) for _, a in sopra]:
                    storti.append((riga, nuove[dove - 1] if dove else ""))
                elif any(abs(a - b) > 3 for (a, _), (b, _) in zip(miei, sopra)):
                    fuori_posto.append((riga, nuove[dove - 1]))
                sopra = None
            k = dove + 1
        in_piu = [x for x in nuove if re.search(r"[a-z]{3}", x) and accordi(x) is None and not any(self.uguale(x, y) for y in self.TESTO.splitlines()) and not self.in_fila(x) and not re.search(r"tonalit|\btono\b|abbassat|versione|trasport|capotasto", piano(x))]
        scritta = [piano(x) for x in nuove if re.match(r"\W*tonalit", piano(x))]
        return [("gli accordi sopra le parole sono tutti un tono sotto, anche nell'ultimo ritornello", not storti and len(parole) < 4, storti[:6]), ("anche quelli dell'intro e del finale", not sciolti, sciolti), ("ogni accordo sta sopra la sua parola", not fuori_posto and not storti, fuori_posto[:4]),
                ("le parole della canzone sono le stesse", not parole and len(in_piu) <= 2, (parole, in_piu[:5])), ("in alto la tonalita' e' Do", bool(scritta) and bool(re.search(r"tonalit\w*\W*(?:di\s+)?do\b", scritta[0])), scritta)]

    @staticmethod
    def uguale(a, b):
        """La stessa riga di parole: gli apostrofi e gli spazi doppi non contano, e accanto al titolo ci puo' stare una parentesi."""
        a, b = (liscio(x.replace("’", "'")) for x in (a, b))
        return a == b or b == "LUCI SUL LAGO" and a.upper().startswith(b)

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() in (".txt", ".docx", ".md") and p != self.file]:
            try:
                prove.append(self._guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([("il file nuovo si legge", False, repr(e))])
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("il file con gli accordi nuovi c'e'", False, [p.name for p in tutti()])]) + [("il foglio vecchio e' com'era", not cambiati, cambiati)]


LAVORI = {c.nome: c for c in (AllergeniRosticceria, AttiFamiglia, CartelleTraduttrice, RiunioneAgende, CanzoneUnTono)}
