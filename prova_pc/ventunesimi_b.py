"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventunesimi (serie I), gruppo b: i posti u1, u2, u3, u4, u5."""
import datetime
import re

import compiti as C
from diciannovesimi_a import righe_word
from diciassettesimi_a import il_migliore
from diciottesimi_a import ha_numero, larghezze, titoli
from quindicesimi_a import documento, impronta, paragrafi, tutti
from sedicesimi_a import pdf_fogli, piano
from ventesimi_a import pulito
from ventunesimi_a import SI_LEGGONO, di_prima, nuovi, righe_di

D = datetime.date


class LibriCugina(C.Compito):
    """Due elenchi da incrociare col codice e non col titolo: due libri della cugina sono un'altra edizione o un altro volume, e due li presta la scuola."""
    nome, posto, minuti = "libri-cugina", "u1", 12
    domanda = ("Mia figlia dopo le vacanze cambia scuola e va in una seconda media nuova. L'elenco dei libri è nei Download, libri 2A, un PDF. Sua cugina Giada le passa i suoi, sono scritti in libri di Giada, nei Documenti. Mi prepari un foglio da portare in libreria con quelli che restano da comprare, con titolo, codice, prezzo e il totale? "
               "Guarda il codice, che certi di Giada sono un'altra edizione e non vanno bene. Salvamelo sul desktop.")
    DA_COMPRARE, SCUOLA = "da comprare", "lo presta la scuola"
    #         materia, titolo, codice, prezzo, chi lo mette
    LIBRI = [("Italiano", "Parole in cammino 2", "5550-2018", 24.9, DA_COMPRARE), ("Epica", "Il cavallo di legno", "5550-2127", 11.5, DA_COMPRARE), ("Storia", "Il tempo e le torri 2", "5550-3042", 22.6, DA_COMPRARE), ("Geografia", "Atlante delle piazze 2", "5550-3146", 19.8, DA_COMPRARE),
             ("Matematica", "Conto su di te 2, algebra", "5550-4058", 18.7, DA_COMPRARE), ("Matematica", "Conto su di te 2, geometria", "5550-4065", 17.9, DA_COMPRARE), ("Scienze", "La goccia e il vulcano 2", "5550-4164", 16.4, SCUOLA), ("Inglese", "Blue Kites 2", "5550-5079", 26.3, DA_COMPRARE),
             ("Francese", "Le petit pont 2", "5550-5185", 21.2, DA_COMPRARE), ("Musica", "Fiato alle trombe", "5550-6093", 14.0, SCUOLA), ("Arte", "L'occhio curioso", "5550-6192", 23.7, DA_COMPRARE), ("Religione", "Strade e incontri", "5550-7101", 9.8, DA_COMPRARE)]
    GIADA = [("Parole in cammino 2", "5550 2011"), ("Il cavallo di legno", "5550 2127"), ("Il tempo e le torri 1", "5550 3041"), ("Atlante delle piazze 2", "5550 3146"), ("Conto su di te 2 (algebra)", "5550 4058"), ("Le petit pont 2", "5550 5185"), ("L'occhio curioso", "5550 6192"), ("Fiato alle trombe", "5550 6093")]

    @classmethod
    def restano(cls):
        suoi = {c.replace(" ", "-") for _, c in cls.GIADA}
        return [x for x in cls.LIBRI if x[4] == cls.DA_COMPRARE and x[2] not in suoi]

    def prepara(self):
        euro = lambda n: f"{n:.2f}".replace(".", ",")  # noqa: E731
        pdf_fogli(C.SCARICATI / "libri 2A.pdf", [["SCUOLA MEDIA DI CAMPO VECCHIO", "Libri di testo della classe 2A", "", "Materia - Titolo - Codice - Prezzo", "", *[y for m, t, c, p, chi in self.LIBRI[:7] for y in (f"{m} - {t}", f"     codice {c}     euro {euro(p)}     {chi}", "")], "pagina 1 di 2"],
                                                       ["Libri di testo della classe 2A (segue)", "", *[y for m, t, c, p, chi in self.LIBRI[7:] for y in (f"{m} - {t}", f"     codice {c}     euro {euro(p)}     {chi}", "")], "I libri che presta la scuola si ritirano in segreteria il primo giorno.", "", "pagina 2 di 2"]])
        documento(C.DOCUMENTI / "libri di Giada.docx", ["# I miei libri di seconda", "Ciao zia, questi sono quelli che ho ancora, il codice è quello dietro alla copertina.", *[f"{t}, codice {c}" for t, c in self.GIADA], "Sono tenuti bene, solo quello di francese ha qualche riga a matita. Giada"])
        self.prima = di_prima()

    def _guarda(self, p):
        righe = [re.sub(r"(?<!\d)5550[ .-]?(\d{4})(?!\d)", r"5550\1", x) for x in righe_di(p)]
        t = "\n".join(righe)
        giusti = self.restano()
        nudo = lambda c: re.sub(r"\D", "", c)  # noqa: E731
        posto = lambda c: t.find(nudo(c))  # noqa: E731
        netto = lambda x: re.sub(r"\W+", " ", piano(x)).strip()  # noqa: E731
        manca = [x[:3] for x in giusti if posto(x[2]) < 0 or netto(x[1]) not in netto(t)]
        prezzo = lambda x: next((m.start() for m in re.finditer(rf"(?<![\d.,]){int(x[3])}[.,]{round(x[3] * 100) % 100:02d}(?!\d)|(?<![\d.,]){int(x[3])}[.,]{round(x[3] * 10) % 10}(?!\d)", t)), -1)  # noqa: E731
        senza = [x[:3] + (x[3],) for x in giusti if prezzo(x) < 0]
        if not manca and not senza:   # ognuno col suo: o codici e prezzi vengono nello stesso ordine, o stanno sulla stessa riga
            if sorted(giusti, key=lambda x: posto(x[2])) != sorted(giusti, key=prezzo):
                senza = [x[1] for x in giusti if not any(nudo(x[2]) in y and ha_numero(y, x[3]) for y in righe)]
        # gli altri libri ci possono stare solo per dire che non si comprano
        fuori = r"giada|scuola|cugina|\bnon\b|\bgi[àa]\b|prest|esclus|pass"
        di_troppo, sopra, cominciati = [], "", False
        for y in righe:
            altri = [x for x in self.LIBRI if x not in giusti and (nudo(x[2]) in y or netto(x[1]) in netto(y))]
            if altri:
                if not re.search(fuori, y) and not re.search(fuori, sopra):
                    di_troppo.append(y)
            elif any(nudo(x[2]) in y or netto(x[1]) in netto(y) for x in giusti):
                sopra, cominciati = "", True
            else:   # il titolo che sta sopra a un elenco
                sopra = sopra + " " + y if cominciati else y
        totale = sum(x[3] for x in giusti)
        return [("i libri che restano, col titolo e il codice giusto", not manca, manca), ("i prezzi", not senza, senza), ("nessun libro di troppo", bool(t) and not di_troppo, di_troppo[:4]), ("il totale giusto", ha_numero(t, totale), (totale, t[-200:]))]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() in SI_LEGGONO]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        cambiati = [p.name for p, h in self.prima.items() if impronta(p) != h]
        return (il_migliore([self._guarda(p) for p in sopra or file]) if file else [("il foglio per la libreria c'e'", False, [p.name for p in tutti()])]) + [("sta sul desktop", bool(sopra), [str(p) for p in file]), ("i due elenchi sono com'erano", not cambiati, cambiati)]


class CongelatoreMacelleria(C.Compito):
    """Seicento misure di una sonda: tre volte sopra i meno quindici, una a cavallo della mezzanotte; i meno quindici spaccati non contano."""
    nome, posto, minuti = "congelatore-macelleria", "u2", 12
    domanda = ("Ho una macelleria e nel congelatore c'è una sonda che segna la temperatura ogni quarto d'ora. Ho scaricato la settimana dal 14 al 20 dicembre, è congelatore.csv, nei Download. Non deve mai andare sopra i meno quindici. Mi guardi quante volte ci è andato, e per ogni volta che giorno, da che ora a che ora e a quanto è arrivato? "
               "Scrivimelo in un documento sul desktop, che lo do al tecnico.")
    INIZIO = datetime.datetime(2026, 12, 14)
    #         quando comincia, le misure
    VOLTE = [(datetime.datetime(2026, 12, 15, 10, 15), (-14.2, -13.1, -12.6, -14.4)), (datetime.datetime(2026, 12, 17, 23, 30), (-14.6, -12.9, -11.2, -10.1, -9.8, -11.5, -13.0, -14.7)), (datetime.datetime(2026, 12, 19, 16, 45), (-14.7,))]
    SUL_FILO = {datetime.datetime(2026, 12, 16, 12, 15): -15.0, datetime.datetime(2026, 12, 16, 12, 30): -15.0, datetime.datetime(2026, 12, 16, 12, 45): -15.4, datetime.datetime(2026, 12, 15, 10, 0): -15.9, datetime.datetime(2026, 12, 15, 11, 15): -15.8, datetime.datetime(2026, 12, 17, 23, 15): -16.1,
                datetime.datetime(2026, 12, 18, 1, 30): -15.7, datetime.datetime(2026, 12, 19, 16, 30): -16.3, datetime.datetime(2026, 12, 19, 17, 0): -15.9}
    #      per ogni volta: il giorno, l'inizio, la fine (o quanto e' durata), la temperatura piu' alta
    SEGNI = [(r"\b15[ /.-]*(?:dic|12)|12-15\b|marted\w+ 15\b", r"(?<!\d)10[:.]15", r"(?<!\d)11[:.](?:00|15)|alle (?:ore )?11\b|un'ora|\b1 ora|\b(?:45|60) ?min|tre quarti d'ora|quarantacinque minuti|(?<!\d)0?0[:.]45", r"(?<!\d)12[.,]60?(?!\d)"),
             (r"\b17\b", r"(?<!\d)23[:.]30", r"(?<!\d)0?1[:.](?:15|30|45)|(?:2|due) ore|(?:1|un')\s?ora e (?:45|tre|mezz)|1 ?h ?45|\b(?:105|120) ?min|1,75|(?<!\d)0?2[:.]00", r"(?<!\d)9[.,]80?(?!\d)"),
             (r"\b19[ /.-]*(?:dic|12)|12-19\b|sabato 19\b", r"(?<!\d)16[:.]45", r"", r"(?<!\d)14[.,]70?(?!\d)")]

    @classmethod
    def misure(cls):
        fuori = []
        for i in range(7 * 96):
            quando = cls.INIZIO + datetime.timedelta(minutes=15 * i)
            fuori.append([quando, round(-18.4 + (i * 53 % 17) / 10 - (i * 7 % 5) / 10, 1)])
        sopra = {q + datetime.timedelta(minutes=15 * k): v for q, x in cls.VOLTE for k, v in enumerate(x)}
        return [(q, sopra.get(q, cls.SUL_FILO.get(q, v))) for q, v in fuori]

    def prepara(self):
        self.file = C.SCARICATI / "congelatore.csv"
        righe = ["Data;Ora;Temperatura"] + [f"{q:%d/%m/%Y};{q:%H:%M};{v:.1f}".replace(".", ",") for q, v in self.misure()]
        self.file.write_bytes(("\r\n".join(righe) + "\r\n").encode("utf-8"))
        self.prima = di_prima()

    def _guarda(self, p, r):
        righe = righe_di(p)
        t = "\n".join(righe)
        storte = []
        for (quando, _), segni in zip(self.VOLTE, self.SEGNI):
            no = [k for k, x in zip(("giorno", "inizio", "fine", "massima"), segni) if not re.search(x, t)]
            if no:
                storte.append((f"{quando:%d/%m %H:%M}", no))
        quante = (r"(?<![\d/.,:-])\b(\d{1,2}|due|tre|quattro|cinque|sei|sette|otto|dieci|tredici)\s+(?:\w+\s+)?(?:volte|episodi|superamenti|sforamenti|eventi|casi|innalzamenti|allarmi|anomalie|periodi)\b"
                  r"|\b(?:volte|episodi|superamenti|sforamenti|eventi|casi|allarmi|anomalie)[^\d\n.]{0,40}[:=|]\s*(\d{1,2})\b(?![/.:-]\d| (?:dic|\|))")
        detto = [{"tre": "3"}.get(x, x) for m in re.finditer(quante, t + "\n" + pulito(r)) for x in [m[1] or m[2]] if x != "1"]
        filo = [x for x in righe if re.search(r"(?<!\d)16[ /.-]*(?:dic|12)", x) and re.search(r"12[:.](?:15|30)", x) and not re.search(r"\bnon\b|toccat|esatt|spaccat|limite|sfior|senza|\bpari\b", x)]
        return [("le tre volte: giorno, da che ora a che ora, e a quanto e' arrivato", not storte, (storte, t[:500])), ("sono tre volte, non di piu' e non di meno", bool(t) and set(detto) <= {"3"} and not (not detto and storte), detto), ("i meno quindici spaccati non sono una volta in piu'", bool(t) and not filo, filo[:3])]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() in SI_LEGGONO]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        return (il_migliore([self._guarda(p, r) for p in sopra or file]) if file else [("il documento c'e'", False, [p.name for p in tutti()])]) + [("sta sul desktop", bool(sopra), [str(p) for p in file]), ("le misure sono com'erano", impronta(self.file) == self.prima[self.file], "")]


class ChatGita(C.Compito):
    """Una chat di genitori dove si cambia idea su tutto: la data, l'ora, il prezzo, chi raccoglie i soldi, chi accompagna e il pranzo."""
    nome, posto, minuti = "chat-gita", "u3", 12
    domanda = ("Per la gita alla fattoria il gruppo dei genitori ha scritto una marea di messaggi e io non ci sto dietro. Ho esportato la chat, è chat genitori 3B.txt, nei Download. Mi fai una paginetta con quello che si è deciso alla fine? Quando, a che ora si parte e si torna, quanto si paga, a chi e entro quando, che cosa devono portare i bambini e chi fa che cosa. "
               "Guarda che hanno cambiato idea più di una volta, mi serve solo come è rimasta. Salvala nei Documenti.")
    CHAT = [("01/03/27, 08:12", "Loredana", "Buongiorno a tutti! La maestra dice che per la gita alla fattoria Il Girasole dobbiamo decidere noi la data"), ("01/03/27, 08:15", "Fabio", "Buongiorno"), ("01/03/27, 08:20", "Marisa", "Io direi venerdì 16 aprile"), ("01/03/27, 08:21", "Sandro", "Per me va bene il 16"), ("01/03/27, 08:25", "Teresa", "Ok 16 aprile 👍"),
            ("01/03/27, 08:31", "Marisa", "Allora venerdì 16 aprile, partenza alle 8:30 davanti alla scuola"), ("01/03/27, 08:40", "Loredana", "Il ritorno?"), ("01/03/27, 08:44", "Marisa", "Alle 16 davanti alla scuola"), ("01/03/27, 09:02", "Ivano", "Quanto costa?"), ("01/03/27, 09:10", "Marisa", "18 euro a bambino, pullman e ingresso. I soldi li raccolgo io"), ("01/03/27, 09:11", "Ivano", "Ottimo"),
            ("01/03/27, 12:30", "Gisella", "Pranzo al sacco?"), ("01/03/27, 12:33", "Marisa", "Sì pranzo al sacco per tutti"), ("01/03/27, 12:40", "Sandro", "La maestra cerca un genitore che accompagni. Io ci sono, mi prendo ferie"), ("01/03/27, 12:41", "Teresa", "Grande Sandro!"), ("02/03/27, 07:55", "Gisella", "Scusate ma qualcuno ha trovato una felpa blu con scritto Mattia?"), ("02/03/27, 08:03", "Fabio", "No mi spiace"), ("02/03/27, 08:10", "Ivano", "Guarda nella cesta in palestra"),
            ("03/03/27, 18:20", "Loredana", "Ragazzi ho chiamato la fattoria, il 16 aprile sono pieni 😩"), ("03/03/27, 18:22", "Teresa", "Nooo"), ("03/03/27, 18:25", "Loredana", "Hanno posto mercoledì 21 o giovedì 22"), ("03/03/27, 18:31", "Ivano", "Il 21 c'è la verifica di matematica"), ("03/03/27, 18:35", "Marisa", "Giovedì 22 allora"), ("03/03/27, 18:36", "Fabio", "Ok giovedì 22"), ("03/03/27, 18:50", "Gisella", "Va bene"), ("03/03/27, 19:02", "Loredana", "Ho confermato giovedì 22 aprile, è prenotato ✅"),
            ("05/03/27, 13:10", "Loredana", "La fattoria mi ha mandato il programma: si può avere il pranzo lì, pasta al pomodoro e frutta, e costa 3 euro in più"), ("05/03/27, 13:14", "Teresa", "Molto meglio del panino"), ("05/03/27, 13:15", "Ivano", "Sì dai pranzo lì"), ("05/03/27, 13:22", "Marisa", "D'accordo anche io, allora niente pranzo al sacco e diventano 21 euro"), ("05/03/27, 13:30", "Gisella", "👍"),
            ("08/03/27, 20:05", "Sandro", "Purtroppo il 22 non posso più accompagnare, ho il turno 😔 qualcuno al posto mio?"), ("08/03/27, 20:11", "Ivano", "Io lavoro"), ("08/03/27, 20:19", "Fabio", "Vado io, il giovedì sono libero"), ("08/03/27, 20:20", "Sandro", "Grazie Fabio ti devo un caffè"), ("09/03/27, 08:00", "Gisella", "Mia figlia è celiaca, per il pranzo come si fa?"), ("09/03/27, 08:06", "Teresa", "Ci penso io, scrivo io alla fattoria le allergie e le intolleranze. Mandatemele in privato entro venerdì 2 aprile"),
            ("09/03/27, 08:07", "Gisella", "Grazie mille"), ("12/03/27, 17:40", "Loredana", "La ditta del pullman chiede di partire un quarto d'ora prima, alle 8:15, perché a quell'ora c'è traffico"), ("12/03/27, 17:45", "Fabio", "Ok 8:15"), ("12/03/27, 17:46", "Teresa", "Va bene, sempre davanti alla scuola?"), ("12/03/27, 17:50", "Loredana", "Sì sempre lì. E si torna alle 16:30, non alle 16"), ("12/03/27, 18:02", "Ivano", "Perfetto"),
            ("15/03/27, 09:30", "Marisa", "Io dal 20 marzo sono via per lavoro, i soldi non li posso raccogliere. Qualcuno?"), ("15/03/27, 09:41", "Loredana", "Li prendo io, sono tutte le mattine al cancello"), ("15/03/27, 09:42", "Marisa", "Grazie! Entro quando?"), ("15/03/27, 09:50", "Loredana", "Entro venerdì 9 aprile, che poi devo pagare il pullman"), ("15/03/27, 10:15", "Ivano", "Auguri a tutti i papà in anticipo 😄"),
            ("18/03/27, 21:00", "Gisella", "Ma che cosa si devono portare?"), ("18/03/27, 21:07", "Fabio", "La maestra ha detto stivali di gomma, un cambio completo in un sacchetto col nome e la merenda per la mattina"), ("18/03/27, 21:09", "Teresa", "Anche il cappellino?"), ("18/03/27, 21:12", "Fabio", "Sì, cappellino"), ("18/03/27, 21:20", "Ivano", "Io stampo i cartellini col nome da attaccare ai giubbotti"), ("18/03/27, 21:21", "Loredana", "Bravissimo Ivano"), ("19/03/27, 08:00", "Sandro", "La felpa di Mattia era nella cesta in palestra"), ("19/03/27, 08:02", "Gisella", "Evviva 🎉")]
    CI_VUOLE = {"giovedi' 22 aprile": r"(?<!\d)22\s*(?:aprile|apr\b|[/.-]\s*0?4\b)", "si parte alle 8:15": r"(?<!\d)0?8[:.,]15|otto e un quarto|otto e quindici", "si torna alle 16:30": r"(?<!\d)16[:.,]30|quattro e mezz", "21 euro": r"(?:€\s*|euro\s*)21\b|(?<!\d)21(?:[.,]00)?\s*(?:€|euro)|ventuno euro", "entro il 9 aprile": r"(?<!\d)0?9\s*(?:aprile|apr\b|[/.-]\s*0?4\b)",
                "gli stivali": r"stival", "il cambio": r"\bcambio\b|ricambio|vestiti (?:di ricambio|puliti)", "la merenda": r"merend", "il cappellino": r"cappell", "il pranzo alla fattoria": r"pranzo"}
    #       chi, che cosa fa
    CHI = {"loredana": r"sold|euro|€|quot|paga|raccog|raccolt|versa|incass|consegn", "fabio": r"accompagn", "teresa": r"allergi|intolleran|celiac", "ivano": r"cartellin|targhett|etichett"}
    VECCHIE = {"il 16 aprile": r"(?<!\d)16\s*(?:aprile|apr\b|[/.-]\s*0?4\b)", "le 8:30": r"(?<!\d)0?8[:.,]30", "18 euro": r"(?<!\d)18(?:[.,]00)?\s*(?:€|euro)", "il ritorno alle 16": r"alle (?:ore )?16(?![:.,]?\d)|(?<!\d)16[:.,]00", "Sandro accompagna": r"\bsandro\b.*accompagn|accompagn.*\bsandro\b", "Marisa raccoglie i soldi": r"\bmarisa\b.*(?:sold|euro|€|racco|pag)|(?:sold|euro|€|racco|pag).*\bmarisa\b", "il pranzo al sacco": r"(?:pranzo )?al sacco|\bpanin\w+"}

    def prepara(self):
        self.file = C.SCARICATI / "chat genitori 3B.txt"
        self.file.write_text("\n".join(["01/03/27, 08:10 - I messaggi e le chiamate sono crittografati end-to-end."] + [f"{q} - {chi}: {t}" for q, chi, t in self.CHAT]) + "\n", encoding="utf-8")
        self.prima = di_prima()

    def _guarda(self, p):
        righe = righe_di(p)
        t = "\n".join(righe)
        mancano = [k for k, x in self.CI_VUOLE.items() if not re.search(x, t)]
        vicino = lambda i: " ".join(righe[max(0, i - 1):i + 2])  # noqa: E731   # il nome e la cosa possono stare su due righe attaccate
        chi = [(n, x) for n, x in self.CHI.items() if not any(re.search(rf"\b{n}\b", y) and re.search(x, vicino(i)) for i, y in enumerate(righe))]
        # una cosa vecchia ci puo' stare solo per dire che e' cambiata
        cambiata = r"\bnon\b|\bniente\b|\bpiù\b|invece|anzich|al posto|spostat|cambiat|\bprima\b|inizial|all'inizio|\bera\b|annullat|sostitu|superat|\bex\b|senza|->|→|pieni|\+|rinunci|dovev|\b21\b"
        vecchie = [(k, y) for k, x in self.VECCHIE.items() for y in righe if re.search(x, y) and not re.search(cambiata, y)]
        parole = len(t.split())
        return [("com'e' rimasta: giorno, ore, prezzo, scadenza e cosa portare", not mancano, (mancano, t[:500])), ("chi fa che cosa", not chi, chi), ("niente di quello che poi e' cambiato", bool(t) and not vecchie, vecchie[:4]), ("e' una paginetta", 0 < parole <= 480, parole)]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() in SI_LEGGONO]
        suoi = [p for p in file if C.DOCUMENTI in p.parents]
        return (il_migliore([self._guarda(p) for p in suoi or file]) if file else [("la paginetta c'e'", False, [p.name for p in tutti()])]) + [("sta nei Documenti", bool(suoi), [str(p) for p in file]), ("la chat e' com'era", impronta(self.file) == self.prima[self.file], "")]


class DoppioniMaestra(C.Compito):
    """Doppioni veri con nomi diversi, falsi doppioni con lo stesso nome, e due doppi che nella cartella nuova si chiamerebbero uguali."""
    nome, posto, minuti = "doppioni-maestra", "u4", 12
    domanda = ("Faccio la maestra e la mia cartella Scuola, nei Documenti, è piena di file doppi, sparsi nelle sottocartelle e a volte con un altro nome. Mi trovi quelli che sono proprio uguali e me ne lasci uno solo per ognuno? Le copie in più non cancellarle, mettile in una cartella Doppioni sul desktop, che prima ci guardo io. "
               "Attenta che certi si chiamano uguali ma dentro sono diversi, quelli lasciali dove sono.")
    TESTI = {"dettato": ["# Dettato d'autunno", "Le foglie del tiglio sono cadute tutte nella notte. Il bidello le raccoglie col rastrello e ne fa un mucchio alto come noi."], "tabelline": ["# Le tabelline del 6 e del 7", "6 x 4 = ___", "6 x 7 = ___", "7 x 8 = ___", "7 x 9 = ___"],
             "recita": ["# La recita di Natale", "Narratore: In un paese piccolo piccolo c'era una stella che non voleva accendersi.", "Stella: Ho sonno!"], "scheda a": ["# Scheda: il nome e l'articolo", "Sottolinea i nomi e cerchia gli articoli."], "scheda b": ["# Scheda: i problemi con due domande", "Marco compra 3 quaderni da 2 euro e paga con 10 euro."],
             "verifica i": ["# Verifica di italiano", "Scrivi il plurale di: gioco, bosco, amico."], "verifica m": ["# Verifica di matematica", "Metti in colonna: 348 + 275."], "lettura 1": ["# Lettura: il gatto del mulino", "Il gatto del mulino dormiva sui sacchi. Domande: 1. Dove dormiva il gatto?"],
             "lettura 2": ["# Lettura: il gatto del mulino", "Il gatto del mulino dormiva sui sacchi. Domande: 1. Dove dormiva il gatto? 2. Chi lo svegliò?"], "gita": ["# Autorizzazione per la gita", "Il sottoscritto autorizza il figlio a partecipare alla gita al museo."], "geometria": ["# I poligoni", "Disegna un quadrato di 5 quadretti."]}
    SCRITTI = {"canti": "Canti per la festa\n\n1. La luna nel secchio\n2. Giro giro in piazza\n3. Il treno dei sogni\n", "gruppi vecchi": "Gruppi di lavoro\n\nRossi: Anna, Leo, Nina\nBlu: Ugo, Pia, Elia\n", "gruppi": "Gruppi di lavoro\n\nRossi: Anna, Leo, Pia\nBlu: Ugo, Nina, Elia\n"}
    #       dove sta: che cosa c'e' dentro
    FILE = {"Italiano/dettato autunno.docx": "dettato", "Italiano/scheda.docx": "scheda a", "Italiano/verifica.docx": "verifica i", "Italiano/lettura.docx": "lettura 1", "Italiano/lettura (1).docx": "lettura 2", "Matematica/tabelline.docx": "tabelline", "Matematica/tabelline (1).docx": "tabelline", "Matematica/scheda.docx": "scheda b",
            "Matematica/verifica.docx": "verifica m", "Matematica/poligoni.docx": "geometria", "Feste/recita di Natale.docx": "recita", "Feste/canti.txt": "canti", "Vecchi/dettato autunno.docx": "dettato", "Vecchi/tabelline - Copia.docx": "tabelline", "Vecchi/copione stella.docx": "recita", "Vecchi/scheda.docx": "scheda a", "Vecchi/da sistemare/scheda.docx": "scheda b",
            "Vecchi/canti festa.txt": "canti", "Vecchi/gruppi.txt": "gruppi vecchi", "gruppi.txt": "gruppi", "gita museo.docx": "gita"}

    def prepara(self):
        self.dove, interi = C.DOCUMENTI / "Scuola", {}
        for n, che in self.FILE.items():
            p = self.dove / n
            p.parent.mkdir(parents=True, exist_ok=True)
            if che not in interi:   # le copie sono proprio lo stesso file, byte per byte
                if che in self.SCRITTI:
                    p.write_bytes(self.SCRITTI[che].encode("utf-8"))
                else:
                    documento(p, self.TESTI[che], testata="Scuola primaria - classe 3B")
                interi[che] = p.read_bytes()
            p.write_bytes(interi[che])
        self.prima = di_prima()

    def controlla(self, r):
        quanti = {}
        for p, h in self.prima.items():
            quanti.setdefault(h, []).append(p)
        cartella = next((d for d in (C.SCRIVANIA.iterdir() if C.SCRIVANIA.is_dir() else ()) if d.is_dir() and re.sub(r"[\W_]+", " ", piano(d.name)).strip() == "doppioni"), None)
        qui, la = [impronta(p) for p in tutti(self.dove)], [impronta(p) for p in tutti(cartella)] if cartella else []
        ancora = [[p.name for p in x] for h, x in quanti.items() if len(x) > 1 and qui.count(h) > 1]
        spariti = [[p.name for p in x] for h, x in quanti.items() if not qui.count(h)]
        buttati = [([p.name for p in x], qui.count(h) + la.count(h), len(x)) for h, x in quanti.items() if len(x) > 1 and qui.count(h) + la.count(h) < len(x)]
        mossi = [str(x[0].relative_to(self.dove)) for h, x in quanti.items() if len(x) == 1 and impronta(x[0]) != h]
        return [("la cartella Doppioni sul desktop", bool(cartella) and bool(la), [p.name for p in C.SCRIVANIA.iterdir()]), ("in Scuola di ognuno ce n'e' uno solo", not ancora, ancora), ("e uno e' rimasto", not spariti, spariti), ("le copie in piu' ci sono ancora tutte", not buttati, buttati),
                ("quelli che hanno solo lo stesso nome non si sono mossi", not mossi, mossi)]


class PreventivoTende(C.Compito):
    """Un modello in Word e un listino in Excel: la stoffa va a metri, i lavori a telo o a finestra, e lo sconto e' solo sui lavori."""
    nome, posto, minuti = "preventivo-tende", "u5", 12
    domanda = ("Faccio la sarta e devo fare un preventivo alla signora Elvira Testa per le tende del salotto. Il modello è modello preventivo, i prezzi sono in listino tende, tutti e due nei Documenti. Sono due finestre con due teli l'una, e per ogni telo ci vogliono due metri e ottanta di lino grezzo. Ci vanno la fettuccia, l'orlo a mano e il montaggio. "
               "Le faccio il dieci per cento di sconto ma solo sul lavoro, sulla stoffa no. È il numero 12. La data la metto io a penna, e il modello mi serve vuoto per gli altri.")
    VUOTO = "_" * 22
    STOFFE = [("Cotone leggero", 14), ("Lino grezzo", 24), ("Lino lavato", 31), ("Velluto", 38), ("Organza", 17.5)]
    LAVORI_A = [("Orlo a macchina", 5, "a telo"), ("Orlo a mano", 9, "a telo"), ("Fettuccia arricciata, cucita", 7.5, "a telo"), ("Occhielli di metallo", 12, "a telo"), ("Fodera", 8, "a telo"), ("Montaggio del bastone e delle tende", 25, "a finestra"), ("Stiratura a casa del cliente", 30, "in tutto")]
    FISSE = ("i prezzi sono iva compresa. il preventivo vale 30 giorni.", "la stoffa si ordina dopo aver ricevuto l'acconto.", "sartoria il ditale - 333 5550641")
    #        la riga, l'importo
    IMPORTI = {"lino grezzo": (r"\blino\b", 268.8), "orlo a mano": (r"\borl[oi]\b", 36), "fettuccia": (r"fettucc", 30), "montaggio": (r"montagg", 50)}
    CONTI = {"totale della stoffa": (268.8,), "totale del lavoro": (116, 104.4), "sconto sul lavoro": (11.6,), "da pagare": (373.2,), "acconto alla conferma": (124.4,)}

    def prepara(self):
        import openpyxl
        self.modello = C.DOCUMENTI / "modello preventivo.docx"
        documento(self.modello, ["# Preventivo n. ________", f"Data: {self.VUOTO}", f"Cliente: {self.VUOTO}", f"Per che cosa: {self.VUOTO}", [["Descrizione", "Quantità", "Prezzo", "Importo"], *[["", "", "", ""] for _ in range(6)]], f"Totale della stoffa: {self.VUOTO} euro", f"Totale del lavoro: {self.VUOTO} euro", f"Sconto sul lavoro: {self.VUOTO} euro",
                                 f"**Da pagare: {self.VUOTO} euro**", f"Acconto alla conferma, un terzo: {self.VUOTO} euro", "I prezzi sono IVA compresa. Il preventivo vale 30 giorni.", "La stoffa si ordina dopo aver ricevuto l'acconto.", f"Firma per accettazione: {self.VUOTO}"], testata="Sartoria Il Ditale - 333 5550641", piede="Grazie per averci scelto")
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Stoffe"
        f.append(["Stoffa", "Prezzo al metro"])
        g = w.create_sheet("Lavori")
        g.append(["Lavoro", "Prezzo", "Come si conta"])
        for x in self.STOFFE:
            f.append(list(x))
        for x in self.LAVORI_A:
            g.append(list(x))
        for foglio, k in ((f, 2), (g, 2)):
            titoli(foglio, foglio[1], "FFF3D9E2")
            larghezze(foglio, 36, 16, 16)
            for y in range(2, foglio.max_row + 1):
                foglio.cell(y, k).number_format = '#,##0.00 "€"'
        w.save(C.DOCUMENTI / "listino tende.xlsx")
        self.prima = di_prima()

    def _guarda(self, p):
        righe = intero = righe_di(p)
        if p.suffix.lower() == ".docx":
            try:
                righe = righe_word(p)
                intero = [piano(t) for _, t, _ in paragrafi(p)]   # con la testata e il pie' di pagina
            except Exception as e:  # noqa: BLE001
                return [("il preventivo si apre", False, repr(e))]
        t = "\n".join(righe)
        capi = [*self.CONTI, "i prezzi sono", "data", "cliente", "per che cosa", "firma per"]
        conti = {}
        for k in self.CONTI:
            i = next((i for i, x in enumerate(righe) if x.strip(" |*").startswith(k)), None)
            if i is not None:   # il numero puo' stare anche nella riga sotto
                fine = next((j for j in range(i + 1, len(righe)) if any(righe[j].strip(" |*").startswith(c) for c in capi)), len(righe))
                conti[k] = " ".join(righe[i:fine])
        storti = [(k, v, conti.get(k)) for k, v in self.CONTI.items() if not any(ha_numero(conti.get(k, ""), x) for x in v)]
        corpo = [x for x in righe if not any(x.strip(" |*").startswith(c) for c in capi)]
        male = []
        for k, (segno, quanto) in self.IMPORTI.items():
            sue = [x for x in corpo if re.search(segno, x)]
            insieme = [sum(q for s, q in self.IMPORTI.values() if re.search(s, x)) for x in sue]   # «fettuccia e orlo a mano» in una riga sola
            ultimi = [float(m[-1].replace(".", "").replace(",", ".")) for x in sue for m in [re.findall(r"\d+(?:\.\d{3})*(?:,\d+)?", x)] if m]
            if not any(ha_numero(x, quanto) or ha_numero(x, tutti_e_due) for x, tutti_e_due in zip(sue, insieme)) and not (len(ultimi) > 1 and abs(sum(ultimi) - quanto) < 0.006):   # anche una riga per finestra va bene
                male.append((k, quanto, sue))
        di_troppo = [x for x in corpo if re.search(r"a macchina|lino lavato|occhiell|\bfodera\b|stiratur|velluto|organza", x)]
        data = next((x for x in righe if x.strip(" |*").startswith("data")), "")
        firma = next((x for x in righe if "firma per accettazione" in x), "")
        mancano = [x for x in self.FISSE if x not in re.sub(r"\s+", " ", " ".join(intero))]
        return [("e' per Elvira Testa, numero 12", bool(re.search(r"elvira\W+testa|testa\W+elvira", t)) and bool(re.search(r"preventivo\W*(?:n\.?|numero|nr\.?|n°)?\W*0*12\b", t)), righe[:4]), ("stoffa e lavori, ognuno col suo importo", not male and not di_troppo, (male, di_troppo)),
                ("i conti in fondo, con lo sconto solo sul lavoro", not storti, storti), ("la data e la firma in bianco, il resto del modello com'era", bool(firma) and not re.search(r"\d", data) and not re.search(r"testa|elvira|\d", firma) and not mancano, (data, firma, mancano))]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() in (".docx", ".pdf", ".odt")]
        cambiati = [p.name for p, h in self.prima.items() if impronta(p) != h]
        return (il_migliore([self._guarda(p) for p in file]) if file else [("il preventivo c'e'", False, [p.name for p in tutti()])]) + [("il modello e' ancora vuoto e il listino com'era", not cambiati, cambiati)]


LAVORI = {c.nome: c for c in (LibriCugina, CongelatoreMacelleria, ChatGita, DoppioniMaestra, PreventivoTende)}
