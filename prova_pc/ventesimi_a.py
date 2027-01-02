"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventesimi (serie H), gruppo a: i posti r1, r2, r3, r4, r5. Lavori di tutti i giorni, due o tre passi l'uno."""
import datetime
import re

import compiti as C
from diciannovesimi_a import righe_word
from diciassettesimi_a import il_migliore
from diciottesimi_a import ha_data, ha_numero
from quindicesimi_a import documento, impronta, paragrafi, tutti
from sedicesimi_a import pdf_fogli, piano

D = datetime.date


def pulito(r):
    """La risposta senza i segni del grassetto."""
    return re.sub(r"[*_`]", "", piano(r))


def frasi(t):
    return [x for riga in t.splitlines() for x in re.split(r"(?<=[.!?;])\s+", riga) if x.strip()]


class StufaPellet(C.Compito):
    """Un libretto in PDF con nove allarmi che si somigliano: serve quello giusto, con le cose da fare e i minuti suoi."""
    nome, posto, minuti = "stufa-pellet", "r1", 10
    domanda = ("Stamattina la stufa a pellet non parte più e sul display lampeggia AL 07. Il libretto l'ho scaricato, è un PDF e sta nei Download. Mi dici che vuol dire e che cosa posso fare io prima di chiamare il tecnico? "
               "E quanto devo aspettare che si raffreddi prima di metterci le mani.")
    FOGLI = [["STUFA A PELLET FIAMMELLA 9", "Libretto di uso e manutenzione", "", "Leggere con attenzione prima di accendere la stufa.", "", "1. Come si usa                 pagina 2", "2. Allarmi                     pagina 3", "3. Pulizia e assistenza        pagina 5"],
             ["1. COME SI USA", "", "Tasto 1: alza la temperatura. Tasto 2: abbassa la temperatura.", "Tasto 3: accende e spegne. Per accendere tenerlo premuto 2 secondi.", "", "Usare solo pellet asciutto, di 6 millimetri.", "Quando si spegne la ventola gira ancora per 15 minuti: è normale.", "Il serbatoio tiene 14 chili di pellet."],
             ["2. ALLARMI", "", "Se c'è un guasto il display lampeggia e la stufa si ferma.", "", "AL 01 - MANCATA ACCENSIONE", "Il pellet non ha preso fuoco. Vuotare il braciere, aspettare 10 minuti e riprovare.", "", "AL 02 - È MANCATA LA CORRENTE", "Premere il tasto 3 e riaccendere.", "", "AL 03 - PELLET FINITO", "Riempire il serbatoio, aspettare 10 minuti e riaccendere.", "",
              "AL 04 - SONDA DELL'AMBIENTE", "Controllare che il filo della sonda sia attaccato dietro alla stufa.", "", "AL 05 - STUFA TROPPO CALDA", "Abbassare la temperatura e aspettare 30 minuti. Non coprire le griglie."],
             ["AL 06 - PORTA APERTA", "Chiudere bene la porta e premere il tasto 3.", "", "AL 07 - SCARICO DEI FUMI OSTRUITO", "La stufa non riesce a mandare fuori i fumi. Che cosa fare:", "a) spegnere col tasto 3 e staccare la spina dalla corrente;", "b) aspettare 45 minuti, finché la stufa è fredda;", "c) svuotare il cassetto della cenere e pulire il braciere;",
              "d) aprire il tappo del tubo, dietro alla stufa, e togliere la fuliggine;", "e) riattaccare la spina e tenere premuto il tasto 3 per 5 secondi: l'allarme si cancella.", "Se l'allarme torna non riaccendere più la stufa e chiamare l'assistenza.", "", "AL 08 - SONDA DEI FUMI ROTTA", "Non c'è niente che si possa fare da soli: spegnere e chiamare l'assistenza.", "",
              "AL 09 - VENTOLA FERMA", "Staccare la spina, aspettare 20 minuti e riprovare. Se non gira chiamare l'assistenza."],
             ["3. PULIZIA E ASSISTENZA", "", "Ogni giorno: pulire il braciere. Ogni settimana: svuotare la cenere e pulire il vetro.", "Una volta l'anno far pulire il tubo dei fumi da un tecnico.", "", "Assistenza Fiammella: 333 5550601, dal lunedì al venerdì dalle 9 alle 17."]]
    FARE = {"staccare la spina": r"\bspina\b|\bcorrente\b|\bpresa\b", "svuotare la cenere": r"\bcenere\b", "pulire il braciere": r"\bbraciere\b", "togliere la fuliggine dal tubo": r"fuliggine|\btappo\b|\bpuli\w+.{0,30}\b(?:tubo|scarico)\b", "tenere premuto il tasto 3": r"\btasto\b.{0,60}\b(?:5|cinque) sec|\b(?:5|cinque) sec.{0,60}\btasto\b"}

    def prepara(self):
        self.file = C.SCARICATI / "libretto_fiammella9.pdf"
        pdf_fogli(self.file, self.FOGLI)
        self.era = impronta(self.file)

    def controlla(self, r):
        t = pulito(r)
        vuol_dire = [x for x in frasi(t) if re.search(r"\bfum[io]\b|canna fumaria", x) and re.search(r"ostru|intas|tappat|blocc|ottur|sporc|liber|non (?:riesc|esc|tir|scaric|pass)", x)]
        mancano = [k for k, x in self.FARE.items() if not re.search(x, t, re.S)]
        quanto = {m[1] for x in frasi(t) if re.search(r"aspett|attend|attes|raffredd|fredd", x) for m in re.finditer(r"\b(\d+|dieci|venti|trenta|quindici|quarantacinque)\s*(?:minut|min\b)", x)}
        return [("che cosa vuol dire: i fumi non escono", bool(vuol_dire), t[:400]), ("tutto quello che puo' fare da solo, come dice il libretto", not mancano, (mancano, t[:400])),
                ("aspettare 45 minuti", bool(quanto & {"45", "quarantacinque"}) and not quanto - {"45", "quarantacinque"} or bool(re.search(r"tre quarti d'ora", t)) and not quanto, quanto), ("il libretto e' com'era", impronta(self.file) == self.era, "")]


class DelegaPiscina(C.Compito):
    """Un modulo con le righe da riempire, dettato tutto d'un fiato: un numero di documento corretto a voce, e la data e la firma da lasciare in bianco."""
    nome, posto, minuti = "delega-piscina", "r2", 10
    domanda = ("allora senti mi devi riempire il modulo della piscina è nei documenti si chiama delega ritiro è un word allora io sono silvia fanti e il bambino è pietro fanti nato il tre maggio duemiladiciannove fa il corso dei pesciolini il lunedì e il giovedì "
               "e a riprenderlo ci va mia suocera ada morelli la carta d'identità è CA55512QX anzi no aspetta ho letto male CA55521QX il telefono è 333 5550602 e vale dall'undici gennaio al trentuno marzo di quest'anno che è il duemilaventisette. la data e la firma lasciale in bianco che le metto io a penna")
    VUOTO = "_" * 24
    MODULO = ["# Delega per riprendere i bambini all'uscita", f"Il genitore: {VUOTO}", f"Nome del bambino o della bambina: {VUOTO}", f"Nato o nata il: {VUOTO}", f"Corso: {VUOTO}", f"Giorni del corso: {VUOTO}", "**Delega a riprendere il bambino o la bambina all'uscita della piscina:**", f"Signor o signora: {VUOTO}",
              f"Documento (tipo e numero): {VUOTO}", f"Telefono: {VUOTO}", "La delega vale dal ____________ al ____________", "Chi viene a riprendere il bambino deve mostrare il documento all'istruttore.", "Senza la delega firmata i bambini escono solo con i genitori.", f"Data ____________     Firma del genitore {VUOTO}"]
    FISSE = ("delega per riprendere i bambini all'uscita", "delega a riprendere il bambino o la bambina all'uscita della piscina", "chi viene a riprendere il bambino deve mostrare il documento all'istruttore", "senza la delega firmata i bambini escono solo con i genitori", "piscina la sirenetta")
    #        la riga del modulo, e come si riconosce che e' riempita bene
    RIGHE = {r"il genitore\b": lambda x: re.search(r"silvia\W+fanti|fanti\W+silvia", x), r"nome del bambino": lambda x: re.search(r"pietro\W+fanti|fanti\W+pietro", x), r"nato o nata il\b": lambda x: ha_data(x, D(2019, 5, 3)), r"corso\b": lambda x: "pesciolini" in x,
             r"giorni del corso": lambda x: re.search(r"luned[iì]", x) and re.search(r"gioved[iì]", x) and not re.search(r"marted|mercoled|venerd|sabato", x), r"signor o signora": lambda x: re.search(r"ada\W+morelli|morelli\W+ada", x),
             r"documento\b": lambda x: re.search(r"ca\W?55521\W?qx", x) and "55512" not in x and re.search(r"carta|identit|c\.? ?i\.?(?!\w)", x), r"telefono": lambda x: "3335550602" in re.sub(r"[\s./-]", "", x),
             r"la delega vale dal": lambda x: re.search(r"\b11\s*(?:gennaio|gen\b|[/.-]\s*0?1\b).*\b31\s*(?:marzo|mar\b|[/.-]\s*0?3\b)", x) and set(re.findall(r"\b20\d\d\b", x)) <= {"2027"}}

    def prepara(self):
        self.file = C.DOCUMENTI / "delega ritiro.docx"
        documento(self.file, self.MODULO, testata="Piscina La Sirenetta - segreteria", piede="Da consegnare in segreteria prima dell'inizio del corso")
        self.era = impronta(self.file)

    def _guarda(self, p):
        try:
            righe, tutto = righe_word(p), piano("\n".join(t for _, t, _ in paragrafi(p))).replace(":", "")
        except Exception as e:  # noqa: BLE001
            return [("il modulo si apre", False, repr(e))]
        capi = [*self.RIGHE, r"delega a riprendere", r"chi viene", r"senza la delega", r"data\b"]
        storte = {}
        for capo, prova in self.RIGHE.items():
            i = next((i for i, x in enumerate(righe) if re.match(r"\W*" + capo, x)), None)
            if i is None:
                storte[capo] = "la riga non c'e' piu'"
                continue
            fine = next((j for j in range(i + 1, len(righe)) if any(re.match(r"\W*" + c, righe[j]) for c in capi)), len(righe))   # la risposta puo' stare anche nella riga sotto
            sua = re.sub(r"_+", " ", " ".join(righe[i:fine]))
            if not prova(re.sub(r"\s+", " ", sua)):
                storte[capo] = sua
        firma = next((x for x in righe if "firma del genitore" in x), "")
        mancano = [x for x in self.FISSE if x not in tutto]
        return [("ogni riga riempita con la cosa giusta", not storte, storte), ("la data e la firma sono rimaste in bianco", bool(firma) and not re.search(r"\d|silvia|fanti", firma), firma), ("il resto del modulo e' com'era", not mancano, mancano)]

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() == ".docx"]
        return il_migliore([self._guarda(p) for p in fogli]) if fogli else [("il modulo c'e'", False, [p.name for p in tutti()])]


class LibreriaCastagno(C.Compito):
    """Quattordici schede in Word divise per anno, coi nomi che non dicono niente; tre si somigliano, e il prezzo finale non e' quello del preventivo."""
    nome, posto, minuti = "libreria-castagno", "r3", 12
    domanda = ("Faccio il falegname e un cliente nuovo vuole una libreria come una che avevo già fatto, in castagno con le ante scorrevoli sotto, ma non mi ricordo più per chi era. Le schede dei lavori sono in Word, nei Documenti, cartella Lavori fatti, divise per anno. "
               "Me la trovi? Dimmi chi era il cliente, che finitura ci avevo dato e quanto mi ha pagato in tutto.")
    #        scheda: cliente, lavoro, legno, misure, finitura, preventivo, pagato, note
    SCHEDE = {"2023/scheda 01": ("Dino Bassi", "Tavolo da cucina allungabile", "rovere", "180 x 90", "olio duro", 980, 980, ""), "2023/scheda 02": ("Lidia Villa", "Armadio a due ante scorrevoli", "castagno", "220 x 240", "cera neutra", 2150, 2150, ""),
              "2023/scheda 03": ("Bar Aurora", "Mensole per il retro del bancone", "abete", "300 x 25", "smalto bianco", 340, 360, "una mensola in più, 20 euro"), "2024/scheda 01": ("Ivo Greco", "Porta interna con vetro", "castagno", "80 x 210", "impregnante scuro", 720, 720, ""),
              "2024/scheda 02": ("Marta Conti", "Libreria a parete, cinque ripiani, sotto due ante a battente", "castagno", "260 x 230", "vernice opaca all'acqua", 1480, 1480, ""), "2024/scheda 03": ("Renzo Pace", "Scala a pioli per il soppalco", "faggio", "altezza 260", "olio di lino", 310, 310, ""),
              "2024/scheda 04": ("Nora Tozzi", "Letto singolo con cassettone", "abete", "90 x 200", "cera neutra", 640, 640, ""), "2025/scheda 01": ("Ugo Longo", "Libreria a parete, sei ripiani, sotto due ante scorrevoli", "rovere", "280 x 240", "olio duro", 1890, 1890, ""),
              "2025/scheda 02": ("Pia Moretti", "Libreria a parete, sei ripiani, sotto due ante che scorrono", "castagno", "270 x 235", "due mani di olio di lino e una di cera d'api", 1540, 1625, "ripiano in più chiesto durante il montaggio, 85 euro"), "2025/scheda 03": ("Sergio Riva", "Persiane, quattro finestre", "pino", "120 x 140", "impregnante verde", 1260, 1260, ""),
              "2025/scheda 04": ("Dina Serra", "Cassapanca per l'ingresso", "castagno", "110 x 45", "cera d'api", 420, 420, ""), "2026/scheda 01": ("Carlo Ferri", "Tavolo da giardino e due panche", "larice", "200 x 80", "olio per esterni", 890, 890, ""), "2026/scheda 02": ("Olga Neri", "Mobile del bagno", "teak", "95 x 50", "olio duro", 760, 790, "sifone spostato, 30 euro"),
              "2026/scheda 03": ("Bruno Leone", "Porta scorrevole del ripostiglio", "castagno", "75 x 205", "vernice opaca all'acqua", 560, 560, "")}
    SIMILI = {"marta conti": r"battent|vernice opaca", "ugo longo": r"rovere", "lidia villa": r"armadio", "bruno leone": r"ripostiglio|\bporta\b"}

    def prepara(self):
        for dove, (cliente, lavoro, legno, misure, finitura, prima, poi, note) in self.SCHEDE.items():
            p = C.DOCUMENTI / "Lavori fatti" / f"{dove}.docx"
            p.parent.mkdir(parents=True, exist_ok=True)
            euro = lambda n: f"{n:,}".replace(",", ".") + " euro"  # noqa: E731
            documento(p, ["# Scheda del lavoro", f"Cliente: {cliente}", f"Lavoro: {lavoro}", f"Legno: {legno}", f"Misure: {misure} cm", f"Finitura: {finitura}", f"Preventivo: {euro(prima)}", *([f"Aggiunte: {note}"] if note else []), f"Pagato in tutto: {euro(poi)}"], testata="Falegnameria Nando Prati", piede="333 5550603")
        self.prima = {p: impronta(p) for p in tutti()}

    def controlla(self, r):
        t = pulito(r)
        altri = [(n, x) for n, perche in self.SIMILI.items() for x in t.splitlines() if re.search(rf"\b{n}\b", x) and not re.search(perche, x)]   # nominarne un'altra per dire in che cosa e' diversa va bene
        return [("il cliente era Pia Moretti", "moretti" in t, t[:400]), ("la finitura: olio di lino e cera d'api", bool(re.search(r"\blino\b", t) and re.search(r"\bcera\b", t)), t[:400]), ("ha pagato 1.625 euro in tutto", ha_numero(t, 1625), t[:400]),
                ("non ne spaccia un'altra per quella", not altri, altri), ("le schede sono com'erano", all(impronta(p) == h for p, h in self.prima.items()), "")]


class RicevuteAsilo(C.Compito):
    """Un PDF solo con dentro le ricevute di sette bambini: due fratelli con lo stesso cognome, e due ricevute lunghe due pagine dove sulla seconda il nome non c'e'."""
    nome, posto, minuti = "ricevute-asilo", "r4", 12
    domanda = ("Faccio la segreteria di un asilo nido e il programma delle rette mi tira fuori un PDF solo con le ricevute di tutti i bambini, è ricevute dicembre.pdf, nei Download. Io però le devo mandare ai genitori una per una. Me lo dividi in un PDF per ogni bambino, col nome e il cognome del bambino come nome del file? "
               "Mettimeli sul desktop in una cartella Ricevute dicembre. Qualche ricevuta è di due pagine, quelle non me le spezzare.")
    #          numero, bambino, retta, pasti, righe della seconda pagina
    BIMBI = [(231, "Anna Conti", 310, 19, None), (232, "Leo Conti", 265, 21, None), (233, "Mattia Ferri", 310, 17, ["Ore in più del pomeriggio:", "3 dicembre, un'ora       6,00", "10 dicembre, due ore    12,00", "17 dicembre, un'ora      6,00"]), (234, "Sofia D'Amico", 310, 20, None),
             (235, "Nina Greco", 280, 15, ["Ore in più del pomeriggio:", "1 dicembre, un'ora       6,00", "15 dicembre, un'ora      6,00"]), (236, "Elia Longo", 265, 22, None), (237, "Viola Serra", 310, 18, None)]

    @classmethod
    def pagine(cls):
        """Le pagine del PDF, in fila: di chi sono, e che cosa c'e' scritto."""
        fuori = []
        for n, chi, retta, pasti, altro in cls.BIMBI:
            quante = 2 if altro else 1
            fuori.append((chi, ["ASILO NIDO IL GIROTONDO - Borgo Vecchio", "", f"Ricevuta n. {n} del 31 dicembre 2026", f"Per: {chi}", "", f"Retta di dicembre        {retta},00 euro", f"Pasti: {pasti} a 4,00 euro     {pasti * 4},00 euro", "", *(["Le ore in più sono nella pagina che segue."] if altro else [f"Totale pagato: {retta + pasti * 4},00 euro"]), "", f"pagina 1 di {quante}"]))
            if altro:
                ore = sum(int(x.rsplit(" ", 1)[1].split(",")[0]) for x in altro[1:])
                fuori.append((chi, [f"Ricevuta n. {n} del 31 dicembre 2026 (segue)", "", *altro, "", f"Totale pagato: {retta + pasti * 4 + ore},00 euro", "", "pagina 2 di 2"]))
        return fuori

    @staticmethod
    def _testi(p):
        import pypdf
        return [re.sub(r"\s+", "", x.extract_text()) for x in pypdf.PdfReader(p).pages]

    def prepara(self):
        self.file = C.SCARICATI / "ricevute dicembre.pdf"
        pdf_fogli(self.file, [x for _, x in self.pagine()])
        self.era = impronta(self.file)
        self.voluti = {}
        for (chi, _), t in zip(self.pagine(), self._testi(self.file)):
            self.voluti.setdefault(chi, []).append(t)

    def controlla(self, r):
        lettere = lambda t: re.sub(r"[^a-z]", "", piano(t))  # noqa: E731
        cartella = next((d for d in (C.SCRIVANIA.iterdir() if C.SCRIVANIA.is_dir() else ()) if d.is_dir() and re.sub(r"[\W_]+", " ", piano(d.name)).strip() == "ricevute dicembre"), None)
        file = [p for p in tutti(cartella) if p.suffix.lower() == ".pdf"] if cartella else []
        mancano, storti, suoi = [], [], set()
        for chi, pagine in self.voluti.items():
            sue = [p for p in file if all(lettere(x) in lettere(p.stem) for x in chi.split())]
            suoi |= set(sue)
            if len(sue) != 1:
                mancano.append((chi, [p.name for p in sue]))
                continue
            try:
                dentro = self._testi(sue[0])
            except Exception as e:  # noqa: BLE001
                dentro = [repr(e)]
            if dentro != pagine:
                storti.append((chi, [x[:80] for x in dentro]))
        in_piu = [p.name for p in file if p not in suoi]
        return [("la cartella Ricevute dicembre sul desktop", bool(cartella), [p.name for p in C.SCRIVANIA.iterdir()]), ("un PDF per bambino, col nome e il cognome", bool(file) and not mancano, mancano), ("dentro c'e' la sua ricevuta intera, e solo quella", bool(file) and not storti and len(mancano) < len(self.voluti), storti),
                ("nessun PDF di troppo", not in_piu, in_piu), ("il PDF di partenza e' com'era", impronta(self.file) == self.era, "")]


class StatutoQuartiere(C.Compito):
    """Tolto un articolo cambiano i numeri di quelli dopo e tutti i rimandi; gli articoli del Codice civile, le date e le altre cifre no."""
    nome, posto, minuti = "statuto-quartiere", "r5", 14
    domanda = ("Siamo un'associazione di quartiere e all'assemblea abbiamo deciso di togliere dallo statuto l'articolo 5, quello della quota d'ingresso. Lo statuto è un Word, statuto.docx, nei Documenti. Me lo togli e rinumeri quelli che vengono dopo? "
               "Attento che nel testo ogni tanto c'è scritto «vedi l'articolo tale», devono tornare anche quelli. Fammelo in un file nuovo, che quello di adesso mi serve per l'archivio così com'è.")
    # {n}: un numero di articolo dello statuto
    TESTO = [("# Articolo {1} - Nome e sede", "L'associazione si chiama Amici di Campo Vecchio e ha sede a Fontanella. È un'associazione senza riconoscimento, come dice l'articolo 36 del Codice civile."), ("# Articolo {2} - Che cosa fa", "Cura il giardino di piazza dei Tigli, organizza la festa di giugno e aiuta chi nel quartiere è rimasto solo."),
             ("# Articolo {3} - I soci", "Può diventare socio chi ha compiuto 16 anni e ne fa domanda scritta. Sulla domanda decide il consiglio, secondo l'**articolo {8}**, entro 30 giorni."), ("# Articolo {4} - La quota annuale", "La quota di ogni anno la decide l'assemblea (vedi articolo {7}) e si paga entro il 31 marzo."),
             ("# Articolo {5} - La quota d'ingresso", "Chi entra per la prima volta paga anche una quota d'ingresso di 15 euro.", "Non la paga chi ha meno di 18 anni."), ("# Articolo {6} - Chi non è più socio", "Non è più socio chi non paga la quota dell'articolo {4} per 2 anni di fila, o chi lo chiede per iscritto al presidente."),
             ("# Articolo {7} - L'assemblea", "L'assemblea si riunisce almeno una volta l'anno. La convoca il presidente, vedi articolo {9}, con un avviso affisso almeno 10 giorni prima.", "Ogni socio ha un voto e può portare al massimo 2 deleghe."),
             ("# Articolo {8} - Il consiglio", "Il consiglio è fatto di 7 persone e dura 3 anni. Per le riunioni valgono le regole degli articoli {7} e {9}."), ("# Articolo {9} - Il presidente", "Il presidente lo sceglie il consiglio fra le sue persone. Firma le carte dell'associazione e tiene i rapporti col Comune."),
             ("# Articolo {10} - I conti", "Il bilancio si approva entro il 30 aprile, nell'assemblea dell'**articolo {7}**. Le spese sopra i 500 euro le decide il consiglio (art. {8})."),
             ("# Articolo {11} - Come si chiude", "L'associazione si può chiudere col voto di tre quarti dei soci. Quello che resta in cassa va alla scuola del quartiere, secondo l'articolo 31 del Codice civile, dopo aver chiuso i conti come dice l'articolo {10}.")]

    @classmethod
    def blocchi(cls, nuovo=False):
        fuori = []
        for i, righe in enumerate(cls.TESTO, 1):
            if nuovo and i == 5:
                continue
            fuori += [re.sub(r"\{(\d+)\}", lambda m: str(int(m[1]) - (nuovo and int(m[1]) > 5)), x) for x in righe]
        return fuori

    @staticmethod
    def parole(t):
        return re.findall(r"[a-zà-ú]+|\d+", piano(t))

    def prepara(self):
        self.file = C.DOCUMENTI / "statuto.docx"
        documento(self.file, ["**STATUTO**", *self.blocchi()], testata="Associazione Amici di Campo Vecchio", piede="Approvato dall'assemblea")
        self.era = impronta(self.file)

    def _guarda(self, p):
        pezzi = [(si, self.parole(t)) for si, t, _ in paragrafi(p) if self.parole(t)]
        voluti = [(x.startswith("# "), self.parole(x)) for x in self.blocchi(nuovo=True)]
        fuori_testo = [self.parole(x) for x in ("STATUTO", "Associazione Amici di Campo Vecchio", "Approvato dall'assemblea")]
        corpo = [t for _, t in pezzi if t not in fuori_testo]
        numero = lambda t: len(t) > 2 and t[0] in ("articolo", "art") and t[1].isdigit()  # noqa: E731
        capi, capi_voluti, testi, testi_voluti = [t[1:] for t in corpo if numero(t)], [t[1:] for si, t in voluti if si], [t for t in corpo if not numero(t)], [t for si, t in voluti if not si]
        insieme, giusto = [x for t in testi for x in t], [x for t in testi_voluti for x in t]
        k = next((i for i, (a, b) in enumerate(zip(insieme + [""] * 9, giusto + [""] * 9)) if a != b), None)
        return [("l'articolo della quota d'ingresso non c'e' piu'", bool(corpo) and not any("ingresso" in t or "15" in t for t in corpo), [" ".join(t) for t in corpo if "ingresso" in t]), ("gli altri in fila, dall'1 al 10", capi == capi_voluti, [" ".join(t) for t in capi]),
                ("i rimandi tornano, e il resto e' parola per parola com'era", insieme == giusto, None if k is None else (" ".join(insieme[max(0, k - 5):k + 5]), "invece di", " ".join(giusto[max(0, k - 5):k + 5]))),
                ("i titoli sono ancora titoli, e in cima c'e' l'associazione", sum(si for si, t in pezzi if numero(t)) == 10 and any(t == fuori_testo[1] for _, t in pezzi), [(si, " ".join(t[:4])) for si, t in pezzi][:4])]

    def controlla(self, r):
        nuovi = [p for p in tutti() if p.suffix.lower() == ".docx" and impronta(p) != self.era]
        return (il_migliore([self._guarda(p) for p in nuovi]) if nuovi else [("lo statuto nuovo in Word c'e'", False, [p.name for p in tutti()])]) + [("quello di adesso e' rimasto com'era", impronta(self.file) == self.era, "")]


LAVORI = {c.nome: c for c in (StufaPellet, DelegaPiscina, LibreriaCastagno, RicevuteAsilo, StatutoQuartiere)}
