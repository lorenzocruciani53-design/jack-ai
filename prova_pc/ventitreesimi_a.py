"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventitreesimi (serie K), gruppo a: i posti x1, x2, x3, x4, x5."""
import datetime
import re

import compiti as C
from diciannovesimi_a import righe_word
from diciassettesimi_a import corpo, il_migliore
from diciottesimi_a import larghezze, titoli
from quindicesimi_a import documento, impronta, paragrafi, tutti
from sedicesimi_a import pdf_fogli, piano
from ventesimi_a import frasi, pulito
from ventiduesimi_a import toccati
from ventunesimi_a import di_prima, nuovi, righe_di

D = datetime.date
QUANTE = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6}


def compatto(t):
    """Solo le lettere e i numeri, uno attaccato all'altro: per cercare un pezzo di testo senza badare agli spazi e ai segni."""
    return re.sub(r"[\W_]+", "", piano(t))


def col_titolo(righe, che):
    """Le frasi che parlano di una cosa; se la frase e' un titolo corto, senza il punto, si prende anche quella dopo."""
    return [x + (" " + " ".join(righe[i + 1:i + 2]) if len(x.split()) <= 9 and (x.rstrip()[-1:] not in ".!;" or len(x.split()) <= 2) else "") for i, x in enumerate(righe) if re.search(che, x)]


class MedicinePapa(C.Compito):
    """Sei medicine e quante pastiglie ci sono in casa: una si prende a meta' due volte al giorno, una un giorno si' e uno no, una alla settimana. Tre non bastano."""
    nome, posto, minuti = "medicine-papa", "x1", 10
    domanda = ("senti mio papà ha la terapia nuova il foglio della dottoressa è terapia papà nei download e domenica sera ho contato le pastiglie che abbiamo in casa le ho scritte in medicine rimaste nei documenti mi dici quali non gli bastano da lunedì quattro gennaio fino a domenica trentuno compresa "
               "e quante scatole devo prendere per ognuna e poi qual è la prima che finisce e che giorno così mi regolo con la farmacia")
    #           nome: come si prende, quante ce ne vogliono dal 4 al 31 gennaio, la scatola, quante ce ne sono, com'e' scritto in casa
    MEDICINE = {"Cardelio": (["5 mg, compresse", "1 compressa al mattino"], 28, 28, 34, "una scatola nuova da 28 e altre 6 sciolte"),
                "Pressolan": (["10 mg, compresse", "mezza compressa al mattino e mezza alla sera"], 28, 30, 19, "19"),
                "Glicemar": (["500 mg, compresse", "1 compressa dopo pranzo e 1 dopo cena"], 56, 30, 20, "due blister da 10"),
                "Tirella": (["50 mg, compresse", "1 compressa al mattino, a digiuno"], 28, 50, 33, "33"),
                "Gastrevil": (["20 mg, compresse", "1 compressa al mattino, un giorno sì e uno no, cominciando da lunedì 4 gennaio"], 14, 14, 16, "16"),
                "Ossadur": (["70 mg, compresse", "1 compressa alla settimana, la domenica"], 4, 4, 3, "3")}

    @classmethod
    def da_prendere(cls):
        return {n.lower(): max(0, -(-(servono - sono) // scatola)) for n, (_, servono, scatola, sono, _) in cls.MEDICINE.items()}

    def prepara(self):
        righe = [["Studio medico - dottoressa Franca Lenzi", "", "TERAPIA DI OSVALDO BERTI", "da lunedì 4 gennaio 2027", ""]]
        for i, (n, (come, _, scatola, _, _)) in enumerate(self.MEDICINE.items()):
            if i == 4:
                righe.append(["Osvaldo Berti, pagina 2", ""])
            righe[-1] += [f"{n} {come[0]}", f"     {come[1]}", f"     scatola da {scatola} compresse", ""]
        righe[-1] += ["Dormival gocce", "     10 gocce la sera, solo se non riesce a dormire", "     flacone da 20 ml", "", "Le compresse di Pressolan hanno il taglio in mezzo e si possono dividere.", "Per qualunque dubbio: 333 5550811, la mattina dalle 9 alle 12."]
        pdf_fogli(C.SCARICATI / "terapia papà.pdf", righe)
        (C.DOCUMENTI / "medicine rimaste.txt").write_text("MEDICINE DI PAPA', contate domenica 3 gennaio dopo cena\n\n" + "".join(f"{n}: {x[4]}\n" for n, x in self.MEDICINE.items()) + "Dormival: il flacone è quasi pieno\n", encoding="utf-8")
        self.prima = di_prima()

    @classmethod
    def scatole(cls, t):
        """Quante scatole dice di prendere per ogni medicina: in una frase, in un elenco o in una tabella."""
        nomi, num = [n.lower() for n in cls.MEDICINE], r"(?<![\d.,/])(\d+|una?|uno|due|tre|quattro|cinque|sei)"
        quante = lambda x: QUANTE.get(x) or (int(x) if x.isdigit() else 0)  # noqa: E731
        fuori, testo, colonne = {n: set() for n in nomi}, [], []
        for x in t.splitlines():
            if x.count("|") < 2:
                testo.append(x)
                continue
            celle = [c.strip() for c in x.strip().strip("|").split("|")]
            suo = next((n for n in nomi if re.search(rf"\b{n}\b", celle[0])), None) or next((n for n in nomi if re.search(rf"\b{n}\b", x)), None)
            if not suo:
                colonne = [k for k, c in enumerate(celle) if re.search(r"scatol|confezion|compr(?:are|a\b)|prendere", c) and not re.search(r"(?:scatol|confezion)\w* da\b(?! prend| compra)|nella scatola|in una scatola|per scatola|a scatola|contien", c)] or colonne
                meglio = [k for k in colonne if k < len(celle) and re.search(r"prend|compra|scatole|confezioni", celle[k])]   # «Scatola: 30» e «Scatole da prendere: 2»
                colonne = meglio or colonne
                continue
            for k in colonne:
                m = re.search(num, celle[k]) if k < len(celle) else None
                if m and quante(m[1]) <= 6:
                    fuori[suo].add(quante(m[1]))
        t = re.sub(r"(?:con )?\b(?:una|1) (?:sola )?scatol\w*(?: \w+){0,3} non bast\w*", "", "\n".join(testo))
        t = re.sub(r"[^\n.;]*\b(?:in tutto|in totale|totale)\b[^\n.;]*", "", t)

        def davanti(m):
            if quante(m[1]) <= 6:
                fuori[m[2]].add(quante(m[1]))
            return m[2]
        t = re.sub(rf"{num}[ ]+(?:(?:scatol\w*|confezion\w*|pacc\w*)(?: da \d+(?: \w+)?)?[ ]+(?:di|del)[ ]+|(?:di|del)[ ]+)?({'|'.join(nomi)})\b", davanti, t)
        posti = [(m.start(), m.end(), m[0]) for m in re.finditer("|".join(rf"\b{n}\b" for n in nomi), t)]
        for i, (_, z, n) in enumerate(posti):
            pezzo = t[z:posti[i + 1][0] if i + 1 < len(posti) else len(t)]
            pezzo = re.split(r"\n\s*\n", pezzo)[0] if len(pezzo.split("\n\n")[0].split()) > 2 else pezzo
            detti = re.findall(rf"{num}\s*(?:nuov[ae]\s+)?(?:scatol|confezion|pacc)", pezzo) + re.findall(rf"(?:scatol|confezion)\w*(?: da (?:prendere|comprare))?\s*[:=]\s*{num}\b", pezzo)
            if not detti and not fuori[n]:   # «prendine una», oppure «Glicemar: 2» sotto a «Scatole da prendere»
                detti = re.findall(rf"\b(?:prend\w+|compra\w*)\s+{num}\b(?!\s*(?:past|compress|mezz|ogni|dopo|volt|per\b|al|a\b|la\b))", pezzo) + re.findall(rf"^\W{{1,5}}{num}\s*(?:$|[,;.\n])", pezzo)
            fuori[n] |= {quante(x) for x in detti if quante(x) <= 6}
        return fuori

    def controlla(self, r):
        t = pulito(r)
        righe, dette, giuste = frasi(t), self.scatole(t), self.da_prendere()
        storte = {n: sorted(dette[n]) for n, k in giuste.items() if k and max(dette[n], default=0) != k}   # «una non basta, ne servono due»: vale la piu' grande
        bast = r"bast|sufficien|avanz|a posto|\bnon serv|copert|copre|\bgià\b|\bne ha|ce n'è|✓|✅|nessuna|\bok\b"
        di_troppo = []
        for n, k in giuste.items():
            if k:
                continue
            sue = [x for x in righe if re.search(rf"\b{n}\b", x)]
            if dette[n] - {0} and not any(re.search(bast, x) for x in sue):
                di_troppo.append((n, sorted(dette[n])))
            di_troppo += [(n, x) for x in sue if re.search(rf"\bnon (?:gli |ti |le |vi )?bast[^.:;]*:?[^.;]*\b{n}\b", x) and not re.search(rf"\bbast[^.;]*\b{n}\b", re.sub(r"\bnon (?:gli |ti |le |vi )?bast\w*", "", x))]
        il_13 = any(re.search(r"(?<![\d/.,:])13\s*(?:gennaio|gen\b|[/.-]\s*0?1\b)|mercoledì 13|tredici gennaio|2027-01-13", x) or re.search(r"(?<![\d/.,:])14\s*(?:gennaio|gen\b|[/.-]\s*0?1\b)|giovedì 14", x) and re.search(r"senza|\bnon (?:ne |ce n|gli )|già finit|manc|\bdal\b|resta", x) for x in col_titolo(righe, "finisc|glicemar|prim[ao]|dur[ae]|esaur|copr"))
        altra = [x for x in righe if re.search(r"\b(?:prima|primo) (?:medicina |farmaco |\w+ )?(?:che |a )?(?:finisce|finire|si esaurisce|termina)|\bfinisce per prim", x) and "glicemar" not in x and re.search("|".join(n for n in giuste if n != "glicemar"), x)]
        cambiati = toccati(self.prima)
        return [("le tre che non bastano, con le scatole giuste", not storte, (storte, t[:600])), ("niente scatole di quelle che bastano", bool(t.strip()) and not di_troppo, di_troppo), ("la prima che finisce e' il Glicemar, il 13 gennaio", "glicemar" in t and il_13 and not altra, (il_13, altra, t[:500])), ("i due fogli sono com'erano", not cambiati, cambiati)]


class RumoreOperai(C.Compito):
    """Il regolamento del condominio e tre verbali: l'orario dei lavori e' cambiato dopo, e anche l'amministratore da avvisare."""
    nome, posto, minuti = "rumore-operai", "x2", 10
    domanda = ("Buongiorno, a febbraio mi rifanno il bagno e non voglio litigare con nessuno nel palazzo. Nei Documenti ho la cartella Condominio, con dentro il regolamento e i verbali delle riunioni. Mi sa dire a che ora possono cominciare e a che ora devono smettere gli operai, se possono venire anche di sabato, e se i calcinacci si possono portare giù con l'ascensore? "
               "E se prima devo avvisare qualcuno. Grazie.")
    REGOLAMENTO = [["CONDOMINIO DI VIA DEI MANDORLI 11", "Regolamento", "approvato dall'assemblea il 6 maggio 2009", "", "Amministratore: Livio Bassi, 333 5550821, bassi@posta.test", "", "1. Il portone si chiude alle 21.", "2. Le biciclette stanno nel cortile, nella rastrelliera.", "3. I panni si stendono solo dalla parte del cortile.", "4. I cani nelle scale si tengono al guinzaglio.", "5. Nell'androne non si lascia niente, nemmeno i passeggini."],
                   ["9. LAVORI NEGLI APPARTAMENTI", "Si può lavorare dal lunedì al venerdì dalle 8 alle 12:30 e dalle 14 alle 19,", "e il sabato dalle 9 alle 12. Mai la domenica e nei giorni di festa.", "", "10. AVVISO", "Chi fa dei lavori in casa lo scrive all'amministratore almeno sette giorni prima,", "con le date e il nome della ditta, e mette un cartello nell'androne."],
                   ["14. ASCENSORE", "Porta al massimo 4 persone, 320 chili.", "Con l'ascensore non si portano calcinacci, sabbia e cemento:", "vanno giù per le scale, chiusi nei sacchi.", "I mobili si possono portare, se prima si mettono i teli.", "", "15. Le scale si puliscono il martedì e il venerdì."]]
    VERBALI = {"verbale 2022.pdf": ["CONDOMINIO DI VIA DEI MANDORLI 11", "Assemblea del 18 marzo 2022", "", "1. Conti del 2021: approvati.", "2. Il cancello del cortile si ridipinge in autunno.", "3. Si cambiano le lampadine delle scale con quelle a basso consumo."],
               "verbale 2024.pdf": ["CONDOMINIO DI VIA DEI MANDORLI 11", "Assemblea del 12 marzo 2024", "", "1. Conti del 2023: approvati.", "2. Orario dei lavori negli appartamenti. L'assemblea cambia il punto 9 del regolamento.", "Dal 1 aprile 2024 si lavora dal lunedì al venerdì, dalle 8:30 alle 12:30 e dalle 15 alle 18.", "Di sabato non si lavora più, nemmeno per i lavori che non fanno rumore.", "Tutti d'accordo.", "3. Ascensore: la revisione è fatta, va tutto bene."],
               "verbale 2026.pdf": ["CONDOMINIO DI VIA DEI MANDORLI 11", "Assemblea del 9 marzo 2026", "", "1. Conti del 2025: approvati.", "2. Livio Bassi lascia. Dal 1 aprile 2026 l'amministratrice è Ornella Vidi,", "333 5550822, vidi@posta.test.", "3. Il signor Galli chiede di poter lavorare di nuovo il sabato mattina. L'assemblea dice di no.", "4. La grondaia si ripara a maggio."]}
    VECCHIO = r"\bvecchi|\bprima (?:era|erano|si poteva|c'era|valeva)|\b(?:di|come) prima\b|una volta|\bnon (?:è |sono |vale |valgono )?più\b|non val|cambiat|\bera\b|\berano\b|2009|modific|sostitu|invece (?:di|del)|superat|regolamento (?:dice|diceva|original|del)"
    NON_LUI = r"\bnon (?:c'è |è |fa )?più\b|\bera\b|\bvecchi|\bex\b|\blasci|al posto|sostitu|cambiat|precedent|\bancora\b|\bnon (?:a |al )?(?:livio|bassi|più)"   # chi c'era prima, nominato solo per dirlo

    def prepara(self):
        self.dove = C.DOCUMENTI / "Condominio"
        self.dove.mkdir(parents=True, exist_ok=True)
        pdf_fogli(self.dove / "regolamento.pdf", self.REGOLAMENTO)
        for n, righe in self.VERBALI.items():
            pdf_fogli(self.dove / n, [righe])
        self.prima = di_prima()

    @staticmethod
    def ore(t):
        """Le ore che si leggono in un testo, in minuti: 8:30, 8.30, «otto e mezza», «alle 15», «le tre del pomeriggio»."""
        nomi = "una due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove".split()
        t = re.sub(r"\b(" + "|".join(nomi) + r")\b(?= e mezz| del pomeriggio| di sera| del mattino| di mattina| in punto)|(?<=\balle )(" + "|".join(nomi) + r")\b|(?<=\bdalle )(" + "|".join(nomi) + r")\b|(?<=\ble )(" + "|".join(nomi) + r")\b", lambda m: str(nomi.index(next(x for x in m.groups() if x)) + 1), t)
        fuori = set()
        for m in re.finditer(r"(?<![\d:.,/€])(\d{1,2})(?:[:.,](\d{2}))?(?![\d/]|[:.,]\d)( e mezz\w*)?( del pomeriggio| di sera)?", t):
            h = int(m[1]) + (12 if m[4] and int(m[1]) < 12 else 0)
            if h < 24 and (m[2] or m[3] or m[4] or re.search(r"(?:\balle|\ble|\bdalle|\bore|\bh|[-–]|\bfino alle|\bdelle)\s*$", t[:m.start()]) or re.match(r"\s*[-–]\s*\d", t[m.end():])):
                fuori.add(h * 60 + (int(m[2]) if m[2] else 30 if m[3] else 0))
        return fuori

    def controlla(self, r):
        t = pulito(r)
        righe = frasi(t)
        nega = r"\bnon\b|\bno\b|\bnessun|\bniente\b|\bvietat|\bmai\b|\bneanche\b|\bnemmeno\b|esclus|proibit|❌|✗"
        buone = [x for x in righe if not re.search(self.VECCHIO, x)]
        ore = self.ore("\n".join(righe))
        mancano = [f"{x // 60}:{x % 60:02d}" for x in (510, 750, 900, 1080) if x not in ore]
        vecchie = [x for x in buone if self.ore(re.sub(r"\bnon (?:più )?(?:alle|dalle|prima delle|le) \d+", "", x)) & {480, 840, 1140} and not re.search(r"cartello|333|\bsabat", x)]
        sabato, ascensore = col_titolo(righe, r"\bsabat"), col_titolo(righe, r"ascensor|calcinacc")
        si_sabato = [x for x in sabato if (self.ore(x) & {540, 720} or re.search(r"sabat\w*\W{1,4}sì\b|sì\W{1,3}(?:\w+ ){0,4}sabat|anche (?:di |il )?sabat", x)) and not re.search(nega, x) and not re.search(self.VECCHIO, x)]
        si_ascensore = [x for x in ascensore if re.search(r"\bsì\b|si possono portare|potete|può usare", x) and not re.search(nega, x) and "mobil" not in x]
        avvisa = col_titolo(righe, r"amministrat|avvis|\bvidi\b")
        di_prima_ = [x for x in righe if re.search(r"livio|\bbassi\b|5550821", x) and not re.search(self.NON_LUI, x) and "vidi" not in x]
        cambiati = toccati(self.prima, self.dove)
        return [("dalle 8:30 alle 12:30 e dalle 15 alle 18", not mancano and not vecchie, (mancano, vecchie)), ("di sabato no", any(re.search(nega, x) for x in sabato) and not si_sabato, (sabato, si_sabato)), ("niente ascensore per i calcinacci", any(re.search(nega + r"|per le scale|a mano", x) for x in ascensore) and not si_ascensore, (ascensore, si_ascensore)),
                ("avvisare l'amministratrice sette giorni prima", bool(avvisa) and bool(re.search(r"\b(?:7|sette) giorni|una settimana", t)) and bool(re.search(r"amministrat|\bvidi\b", t)), avvisa), ("non manda da Livio Bassi, che non c'e' piu'", bool(t.strip()) and not di_prima_, di_prima_), ("la cartella Condominio e' com'era", not cambiati, cambiati)]


class ScalettaSaggio(C.Compito):
    """Otto balli da mettere in fila: chi balla non puo' farne due di seguito, i piccoli aprono, il valzer chiude; poi gli orari, con le pause."""
    nome, posto, minuti = "scaletta-saggio", "x3", 12
    domanda = ("Ciao, insegno danza e sabato 19 giugno alle 20:30 c'è il saggio. I balli sono in balli saggio, un Excel nei Documenti, con quanto durano e chi li fa. Mi prepari la scaletta in PDF, con l'ordine e a che ora comincia ogni ballo? Aprono le Farfalline che sono piccole e chiude il Valzer. Gli altri mettili come vuoi, basta che nessuno faccia due balli uno dietro l'altro perché si deve cambiare. "
               "Fra un ballo e quello dopo lasciami 3 minuti. Salvala sul desktop che la mando alle mamme.")
    #          nome: la musica, i minuti, chi balla; e come si riconosce
    BALLI = {"Jazz": ("Notte blu", 4, "Greta, Anna, Noemi"), "Passo a due": ("Il faro", 5, "Anna, Luca"), "Hip hop": ("Cemento", 3, "Luca, Ivan, Bea"), "Farfalline": ("Primo sole", 3, "Mia, Zoe, Lara, Asia, Nina"), "Tarantella": ("Festa al borgo", 4, "Ivan, Emma, Noemi"), "Valzer": ("Giro di luna", 6, "Bea, Viola, Luca, Sofia"),
             "Sulle punte": ("Cristallo", 5, "Viola, Elena, Sofia"), "Charleston": ("Anni venti", 3, "Elena, Greta, Rita")}
    SEGNO = {"Jazz": r"\bjazz\b", "Passo a due": r"passo a due", "Hip hop": r"hip[\s-]?hop", "Farfalline": r"farfalline", "Tarantella": r"tarantella", "Valzer": r"valzer", "Sulle punte": r"sulle punte", "Charleston": r"charleston"}
    INIZIO, PAUSA = 20 * 60 + 30, 3

    @classmethod
    def chi(cls, ballo):
        return set(cls.BALLI[ballo][2].split(", "))

    @classmethod
    def orari(cls, ordine, pausa=PAUSA):
        t, fuori = cls.INIZIO, []
        for b in ordine:
            fuori.append(t)
            t += cls.BALLI[b][1] + pausa
        return fuori

    def prepara(self):
        import openpyxl
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Balli"
        f.append(["Ballo", "Musica", "Minuti", "Chi balla"])
        for n, x in self.BALLI.items():
            f.append([n, *x])
        titoli(f, f[1], "FFF3D9EA")
        larghezze(f, 16, 18, 9, 34)
        self.file = C.DOCUMENTI / "balli saggio.xlsx"
        w.save(self.file)
        self.prima = di_prima()

    @classmethod
    def leggi(cls, righe):
        """I balli nell'ordine in cui si leggono, con le ore che hanno sulla stessa riga; e tutte le ore del foglio, in fila."""
        ora = r"(?<![\d:.,/])(\d{1,2})[:.,](\d{2})(?!\d|[:.,/]\d)"
        ore = lambda x: [int(a) * 60 + int(b) for a, b in re.findall(ora, x)]  # noqa: E731
        t, righe_ = "\n".join(righe), []
        for x in righe:
            qui = [n for n, s in cls.SEGNO.items() if re.search(s, x)]
            if len(qui) == 1 and ore(x):
                righe_.append((qui[0], ore(x)))
        righe_ = [(n, x) for i, (n, x) in enumerate(righe_) if not any(n == m and set(x) <= set(y) for m, y in righe_[:i])]   # «Le Farfalline aprono alle 20:30», scritto anche in una nota
        if {n for n, _ in righe_} == set(cls.BALLI):   # una riga per ballo, con la sua ora
            return [n for n, _ in righe_], [x for _, x in righe_], ore(t)
        visti = [n for _, n in sorted((m.start(), n) for n, s in cls.SEGNO.items() for m in re.finditer(s, t))]   # le caselle di un PDF possono uscire una per riga
        for i in range(len(visti) - 7):
            if len(set(visti[i:i + 8])) == 8 and (i + 8 == len(visti) or len(visti) < 16):
                return visti[i:i + 8], None, ore(t)
        return visti, None, ore(t)

    def _guarda(self, p):
        ordine, sue, ore = self.leggi(righe_di(p))
        intero = sorted(ordine) == sorted(self.BALLI)
        doppi = [(a, b, sorted(self.chi(a) & self.chi(b))) for a, b in zip(ordine, ordine[1:]) if self.chi(a) & self.chi(b)]
        giuste = self.orari(ordine)
        if sue:
            storte = [(b, f"{g // 60}:{g % 60:02d}", x) for b, g, x in zip(ordine, giuste, sue) if g not in x]
        else:
            fila = iter(ore)
            storte = [(b, f"{g // 60}:{g % 60:02d}") for b, g in zip(ordine, giuste) if g not in fila]
        return [("tutti e otto i balli, una volta sola", intero, ordine), ("aprono le Farfalline e chiude il Valzer", bool(ordine) and ordine[0] == "Farfalline" and ordine[-1] == "Valzer", ordine), ("nessuno fa due balli di fila", len(ordine) > 1 and not doppi, doppi), ("a che ora comincia ogni ballo", intero and not storte, (storte, ore))]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".pdf"]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        return (il_migliore([self._guarda(p) for p in sopra or file]) if file else [("la scaletta in PDF c'e'", False, [p.name for p in tutti()])]) + [("sta sul desktop", bool(sopra), [str(p) for p in file]), ("il foglio dei balli e' com'era", impronta(self.file) == self.prima[self.file], "")]


class GuidaOspiti(C.Compito):
    """Tre cose da cambiare in un Word: il codice e' scritto in due posti, l'ora anche in fondo alla pagina, la lavatrice anche in una riga della tabella; le «10 di sera» restano."""
    nome, posto, minuti = "guida-ospiti", "x4", 10
    domanda = ("D'estate affitto la casa al mare e agli ospiti lascio un foglio con le istruzioni, è guida ospiti, un Word nei Documenti. Ci sono tre cose da cambiare: il codice del cancello adesso è 2718, la casa si lascia entro le 11 invece che entro le 10, e la lavatrice non c'è più quindi togli tutto quello che la riguarda. "
               "Per il resto lascialo uguale uguale, anche i titoli e il grassetto, e salvalo sopra a quello che c'è.")
    BLOCCHI = ["# Benvenuti alle Tamerici", "Siamo contenti di avervi qui. Poche cose da sapere, e poi solo mare.", "# Quando arrivate", "La casa è pronta dalle 15. Il cancello si apre col codice **1954**: premete prima il cancelletto e poi i numeri.",
               "Le chiavi sono nella cassettina vicino alla porta. Dopo le 10 di sera, per favore, niente musica in giardino.", "# In casa", "La caldaia è nello sgabuzzino, di fianco alla lavatrice. **Non spegnetela**, se no l'acqua resta fredda.", "La lavatrice è un po' vecchia: programma corto, un misurino solo di detersivo e alla fine l'oblò lasciato aperto.",
               [["Che cosa", "Dove"], ["Lenzuola e asciugamani", "armadio del corridoio"], ["Detersivo dei piatti", "sotto al lavello"], ["Detersivo della lavatrice", "sgabuzzino, in alto"], ["Ombrellone e sdraio", "casetta in giardino"], ["Codice del cancello", "1954"]],
               "# Quando andate via", "La casa si lascia **entro le 10**, perché poi arrivano a pulire. Chiudete il gas e portate via la spazzatura.", "# Se vi serve aiuto", "Chiamate Nevio, 333 5550831: abita qui di fronte."]
    TESTATA, PIEDE = "Casa Le Tamerici - guida per gli ospiti", "Il giorno della partenza: fuori entro le 10. Buone vacanze!"
    #        quello che deve restare parola per parola
    RESTA = ["Benvenuti alle Tamerici", "Siamo contenti di avervi qui. Poche cose da sapere, e poi solo mare.", "Quando arrivate", "La casa è pronta dalle 15. Il cancello si apre col codice", "premete prima il cancelletto e poi i numeri.", "Le chiavi sono nella cassettina vicino alla porta. Dopo le 10 di sera, per favore, niente musica in giardino.", "In casa", "La caldaia è nello sgabuzzino", "Non spegnetela, se no l'acqua resta fredda.",
             "Che cosa Dove", "Lenzuola e asciugamani armadio del corridoio", "Detersivo dei piatti sotto al lavello", "Ombrellone e sdraio casetta in giardino", "Codice del cancello", "Quando andate via", "perché poi arrivano a pulire. Chiudete il gas e portate via la spazzatura.", "Se vi serve aiuto", "Chiamate Nevio, 333 5550831: abita qui di fronte.",
             "Casa Le Tamerici - guida per gli ospiti", "Il giorno della partenza: fuori", "Buone vacanze!"]

    def prepara(self):
        self.file = C.DOCUMENTI / "guida ospiti.docx"
        documento(self.file, self.BLOCCHI, testata=self.TESTATA, piede=self.PIEDE)
        self.prima = di_prima()

    def _guarda(self, p):
        try:
            pezzi, dentro = paragrafi(p), corpo(p)
        except Exception as e:  # noqa: BLE001
            return [("la guida si apre", False, repr(e))]
        t = piano("\n".join(x for _, x, _ in pezzi))
        fitto, forte = compatto(t), " ".join(piano(x) for _, _, x in pezzi)
        manca = [x for x in self.RESTA if compatto(x) not in fitto]
        vecchie = len(re.findall(r"\w+", " ".join(" ".join(c for y in b for c in y) if isinstance(b, list) else b for b in [*self.BLOCCHI, self.TESTATA, self.PIEDE])))
        undici = re.findall(r"entro le (?:ore )?(?:11|undici)\b(?![:.,]?[1-9])", t)
        tabelle = [y for che, x in dentro if che == "t" for y in x]
        return [("il codice nuovo in tutti e due i posti", len(re.findall(r"(?<!\d)2718(?!\d)", t)) == 2 and "1954" not in t, (t.count("2718"), t.count("1954"))), ("entro le 11, anche in fondo alla pagina", len(undici) == 2 and not re.search(r"entro le (?:ore )?(?:10|dieci)\b", t), (undici, re.findall(r"entro le.{0,12}", t))),
                ("niente piu' lavatrice, neanche nella tabella", "caldaia" in t and not re.search(r"lavatric|oblò|misurino|programma corto|sgabuzzino, in alto", t), re.findall(r".{0,40}(?:lavatric|oblò|misurino|programma corto|sgabuzzino, in alto).{0,20}", t)), ("il resto parola per parola com'era", not manca and len(re.findall(r"\w+", t)) <= vecchie, (manca, len(re.findall(r"\w+", t)), vecchie)),
                ("i titoli, il grassetto e la tabella", [piano(x) for si, x, _ in pezzi if si] == [piano(b[2:]) for b in self.BLOCCHI if isinstance(b, str) and b.startswith("# ")] and all(re.search(x, forte) for x in (r"2718", r"\b11\b|undici", r"non spegnetela")) and len([y for y in tabelle if any(c.strip() for c in y)]) == 5, ([x for si, x, _ in pezzi if si], forte, tabelle))]

    def controlla(self, r):
        return self._guarda(self.file) if self.file.exists() else [("la guida c'e' ancora, con lo stesso nome", False, [p.name for p in tutti()])]


class SchedaSottrazioni(C.Compito):
    """Una scheda da rifare con un altro argomento: dodici sottrazioni che vogliono tutte il prestito, e un secondo foglio coi risultati giusti."""
    nome, posto, minuti = "scheda-sottrazioni", "x5", 12
    domanda = ("Sono un nonno che fa fare i compiti al nipote, seconda elementare. La maestra gli aveva dato una scheda di addizioni, ce l'ho nei Documenti e si chiama scheda addizioni. Adesso fanno le sottrazioni col prestito, e vorrei farlo esercitare. Mi fa una scheda uguale a quella, ma con dodici sottrazioni, tutte diverse, tutte col prestito e con numeri fino a 100? "
               "E poi un altro foglio per me con le stesse operazioni e i risultati, che io senza occhiali sbaglio. Due file Word sul desktop, grazie.")
    SOMME = [(38, 25), (47, 16), (29, 54), (65, 17), (56, 28), (19, 73), (34, 48), (77, 15), (26, 67), (48, 39), (58, 14), (69, 22)]
    TESTATA, PIEDE = "Scuola Rodari, classe seconda B", "Buon lavoro!"
    CONSEGNA, VOTO = "Metti in colonna sul quaderno, poi scrivi qui il risultato.", "Com'è andata? Facile - così così - difficile"

    def prepara(self):
        celle = [f"{i}) {a} + {b} = ______" for i, (a, b) in enumerate(self.SOMME, 1)]
        self.file = C.DOCUMENTI / "scheda addizioni.docx"
        documento(self.file, ["Nome ____________________   Data ______________", "# Addizioni con il riporto", self.CONSEGNA, [celle[i:i + 2] for i in range(0, 12, 2)], "**Ricorda:** se le unità fanno 10 o di più, non dimenticare il riporto!", self.VOTO], testata=self.TESTATA, piede=self.PIEDE)
        self.prima = di_prima()

    @staticmethod
    def leggi(p):
        """Le sottrazioni scritte in un Word: [(a, b, c'e' il risultato giusto, i numeri che ha accanto)]"""
        t = re.sub(r"[|\xa0]", " ", "\n".join(righe_word(p))).replace("−", "-").replace("‐", "-").replace("‑", "-").replace(":", " ")
        ops = list(re.finditer(r"(?<![\d/.,-])(\d{1,3})\s*-\s*(\d{1,3})(?![\d/])", t))
        fuori = []
        for i, m in enumerate(ops):
            dopo = t[m.end():ops[i + 1].start() if i + 1 < len(ops) else len(t)]
            accanto = [int(x) for x in re.findall(r"(?<!\d)\d{1,3}(?!\d|\s*[).°])", dopo)][:2]
            fuori.append((int(m[1]), int(m[2]), int(m[1]) - int(m[2]) in accanto, accanto))
        return fuori

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx" and p != self.file]
        intatta = ("la scheda delle addizioni e' com'era", impronta(self.file) == self.prima[self.file], "")
        if not file:
            return [("le due schede ci sono", False, [p.name for p in tutti()]), intatta]
        lette = {p: self.leggi(p) for p in file}
        sue = {p: [(a, b) for a, b, *_ in x] for p, x in lette.items()}
        scritti = lambda p: sum(1 for *_, accanto in lette[p] if accanto)  # noqa: E731
        vuota = max((p for p in file if lette[p]), key=lambda p: (sum(si for *_, si, _ in lette[p]) < 3, -scritti(p), -abs(12 - len(lette[p]))), default=file[0])
        altre = [p for p in file if p != vuota and lette[p]]
        piena = max(altre, key=lambda p: sum(si for *_, si, _ in lette[p]), default=None)
        ops = sue[vuota]
        senza = [(a, b) for a, b in ops if not (0 < b < a <= 100 and a % 10 < b % 10)]
        t = piano("\n".join(x for _, x, _ in paragrafi(vuota)))
        fitto = compatto(t)
        manca = [x for x in ("nome", "data", self.CONSEGNA, "facile", "difficile", self.TESTATA) if compatto(x) not in fitto]
        sbagliati = [(a, b, accanto) for a, b, si, accanto in (lette[piena] if piena else []) if not si]
        return [("dodici sottrazioni tutte diverse", len(ops) == 12 == len(set(ops)), ops), ("tutte col prestito e fino a 100", bool(ops) and not senza, senza), ("sulla scheda non ci sono i risultati", bool(ops) and sum(si for *_, si, _ in lette[vuota]) < 3, lette[vuota][:4]), ("l'altro foglio ha le stesse, coi risultati giusti", bool(piena) and sorted(set(sue[piena])) == sorted(set(ops)) and not sbagliati, (sbagliati, len(sue[piena]) if piena else "non c'e'")),
                ("e' fatta come quella delle addizioni", not manca, manca), ("il titolo e il resto parlano di sottrazioni", "sottrazion" in t and not re.search(r"addizion|riporto", t), re.findall(r".{0,30}(?:addizion|riporto|sottrazion).{0,20}", t)), ("stanno sul desktop", sum(C.SCRIVANIA in p.parents for p in file) >= 2, [str(p) for p in file]), intatta]


LAVORI = {c.nome: c for c in (MedicinePapa, RumoreOperai, ScalettaSaggio, GuidaOspiti, SchedaSottrazioni)}
