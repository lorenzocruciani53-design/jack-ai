"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventinovesimi (serie Q), gruppo a: i posti q6, q7, q8, q9, q0."""
import datetime
import re

import compiti as C
from diciassettesimi_a import celle_di, corpo, il_migliore
from diciottesimi_a import ha_numero, larghezze, titoli
from quindicesimi_a import documento, paragrafi, tutti
from quindicesimi_b import MESI
from sedicesimi_a import pdf_fogli, piano, uguali
from ventesimi_a import pulito
from ventiduesimi_a import netto, toccati
from ventiquattresimi_a import Calcolato
from ventisettesimi_b import attorno
from ventitreesimi_a import compatto
from ventottesimi_a import capo_e_righe, casella, numero, vuota
from ventunesimi_a import di_prima, nuovi

D = datetime.date


def ha_giorno(t, g):
    """Il giorno g scritto in un testo, anche senza l'anno; con un altro anno no."""
    m = MESI[g.month - 1]
    return bool(re.search(rf"(?<![\d/.-])0?{g.day}\s*[°º]?\s*(?:[/.-]\s*0?{g.month}(?:\s*[/.-]\s*(?:{g.year}|{g.year % 100:02d}))?(?!\d|[/.-]\d)|{m[:3]}(?:{m[3:]})?\b\.?(?!\s*(?:del\s+)?(?!{g.year})\d{{4}}))|{g.isoformat()}", piano(t)))


UN_MESE = r"(?:" + "|".join(f"{m[:3]}(?:{m[3:]})?" for m in MESI) + r"|sett)\b"   # «3 magliette» non e' il tre maggio
DATA_NEL_TESTO = re.compile(rf"(?<!\d)(\d{{4}})-(\d\d)-(\d\d)(?!\d)|(?<![\d/.-])(\d\d?)\s*[°º]?\s*(?:[/.-]\s*(\d\d?)(?:\s*[/.-]\s*(\d{{4}}|\d\d))?(?!\d|\s*{UN_MESE})|({UN_MESE})\.?(?:\s*(?:del\s+)?(\d{{4}}))?)")


def date_di(t):
    """Tutte le date di un testo, nell'ordine in cui sono scritte. Senza l'anno, da settembre a dicembre e' il 2026 e gli altri mesi sono il 2027."""
    t, fuori, da = piano(t), [], 0
    while m := DATA_NEL_TESTO.search(t, da):
        da = m.end()
        try:
            if m[1]:
                fuori.append(D(int(m[1]), int(m[2]), int(m[3])))
                continue
            mese = int(m[5]) if m[5] else [x[:3] for x in MESI].index(m[7][:3]) + 1
            anno = int(m[6] or m[8] or (2026 if mese > 8 else 2027))
            anno += 2000 if anno < 100 else 0
            if not 2025 <= anno <= 2028:   # «7. 09/12/2026»: il 7 e' il numero della riga
                raise ValueError
            fuori.append(D(anno, mese, int(m[4])))
        except ValueError:   # «3.50» non e' una data, e in «5. 18/11/2026» la data viene dopo: si riprova dal numero che segue
            da = m.end(4) if m[4] else da
    return fuori


def soldi(t, x):
    """Una cifra in euro in uno dei modi in cui la scrive una persona: 79,30 - 79.30 - 79 euro e 30."""
    return ha_numero(t, x) or bool(re.search(rf"(?<![\d.,]){int(x)} ?(?:euro|€) e {round(x * 100) % 100:02d}\b", t))


def mail(percorso, chi, a, quando, oggetto, testo):
    """Un messaggio di posta salvato su un file, come lo salva un programma di posta."""
    from email.message import EmailMessage
    from email.policy import SMTP
    m = EmailMessage(policy=SMTP)
    indirizzo = lambda n: f"{n} <{netto(n).replace(' ', '.')}@posta.test>"  # noqa: E731
    m["From"], m["To"], m["Subject"], m["Date"] = indirizzo(chi), indirizzo(a), oggetto, quando
    m["Message-ID"] = f"<{quando[5:7]}{quando[17:19]}{quando[20:22]}.{len(testo)}@posta.test>"
    m.set_content(testo + "\n")
    percorso.write_bytes(m.as_bytes())


class OraInGiardino(C.Compito):
    """La conta degli uccelli: di ogni specie vale il numero piu' alto visto insieme e non la somma, fra le 9 e le 10, e chi passa in volo non si conta; il passerotto e' il passero, e una specie nel modulo non c'e'."""
    nome, posto, minuti = "ora-in-giardino", "q6", 10
    domanda = ("Partecipo alla conta degli uccelli in giardino. Ho guardato per tre mattine e ho scritto tutto in appunti uccelli, nei Documenti. Adesso devo mandare il modulo, è modulo conta, un Excel nei Download, e lì accanto c'è istruzioni conta, un PDF, che spiega come si conta. "
               "Me lo riempi tu? E alla fine dimmi qual è l'uccello col numero più alto.")
    GIORNI = ["26 dicembre", "28 dicembre", "30 dicembre"]
    #        specie: i tre giorni
    CONTA = {"Merlo": (2, 3, 0), "Pettirosso": (1, 0, 1), "Passero": (7, 9, 12), "Cinciallegra": (2, 4, 1), "Cinciarella": (0, 0, 2), "Fringuello": (0, 0, 0), "Verdone": (0, 0, 0), "Cardellino": (0, 0, 0), "Tortora": (0, 2, 3), "Gazza": (0, 1, 0), "Storno": (0, 0, 11), "Colombaccio": (0, 0, 0)}
    IN_PIU, QUI = (0, 0, 1), "Altre specie (scrivete qui sotto il nome)"
    APPUNTI = """Uccelli in giardino, dalla finestra della cucina

SABATO 26 DICEMBRE
8.50  due gazze sul muretto, ma non avevo ancora cominciato
9.05  tre passerotti alla mangiatoia
9.10  un merlo maschio sotto la siepe
9.20  arrivano altri passerotti, adesso sono sette tutti insieme
9.25  un pettirosso
9.30  il merlo con la femmina, vicini
9.40  passa sopra uno stormo di storni, saranno quaranta, non si sono fermati
9.45  due cinciallegre
9.50  cinque passerotti
9.55  di nuovo un pettirosso

LUNEDÌ 28 DICEMBRE
9.02  due tortorelle sul prato
9.08  quattro cinciallegre alla mangiatoia
9.15  due merli maschi che litigano, e lì vicino una femmina che li guarda
9.22  sei passerotti sulla siepe e altri tre per terra, tutti nello stesso momento
9.35  una gazza
9.41  due cinciallegre
9.50  una gazza, mi sa che è quella di prima
10.10 un fringuello, ma avevo già finito

MERCOLEDÌ 30 DICEMBRE
9.03  un pettirosso
9.12  due cince piccoline con la testa azzurra, e insieme a loro una cinciallegra
9.20  undici storni sul prato
9.26  un picchio rosso sul tronco del noce, che bello!
9.33  tre tortorelle
9.40  otto passerotti
9.48  quattro storni
9.52  dodici passerotti tutti alla mangiatoia
9.58  passa alto un airone
"""
    ISTRUZIONI = ["ALI DI CASA - LA CONTA DEGLI UCCELLI IN GIARDINO", "Inverno 2026-2027", "", "Come si conta", "", "1. Si guarda per un'ora, dalle 9 alle 10. Quello che si vede prima o dopo non si conta.", "2. Si contano solo gli uccelli che si fermano in giardino: per terra, sulla siepe, sugli alberi,", "alla mangiatoia. Quelli che passano in volo e vanno via non si contano.",
                  "3. Per ogni specie si scrive il numero più alto di uccelli visti insieme, nello stesso momento.", "I numeri visti in momenti diversi non si sommano: lo stesso merlo va e viene tutta la mattina.", "4. Maschi e femmine si contano insieme.", "5. Se in un giorno una specie non si è vista si scrive 0.",
                  "6. Nella colonna Da mandare va il numero più alto fra i giorni in cui avete guardato.", "7. Se vedete una specie che nel modulo non c'è, aggiungetela in fondo, nelle righe vuote,", "e compilatela come le altre.", "", "Per non sbagliare nome", "Il passero è quello che tutti chiamano passerotto, e la tortora la tortorella.",
                  "La cinciallegra ha la testa nera. La cinciarella è più piccola e ha la testa azzurra.", "", "Il modulo ci deve arrivare entro il 31 gennaio 2027."]

    def prepara(self):
        import openpyxl
        (C.DOCUMENTI / "appunti uccelli.txt").write_text(self.APPUNTI, encoding="utf-8")
        pdf_fogli(C.SCARICATI / "istruzioni conta.pdf", [self.ISTRUZIONI])
        self.file = C.SCARICATI / "modulo conta.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Modulo"
        f.append(["La conta degli uccelli in giardino - inverno 2026-2027"])
        f.append([])
        f.append(["Specie", *self.GIORNI, "Da mandare"])
        for n in self.CONTA:
            f.append([n])
        f.append([self.QUI])
        titoli(f, f[3], "E2EFDA")
        larghezze(f, 42, 14, 14, 14, 14)
        w.save(self.file)
        self.era = celle_di(self.file)
        self.prima = di_prima()

    def _guarda(self, p):
        conti, ora = Calcolato(p), celle_di(p)
        foglio = "Modulo" if "Modulo" in conti.fogli else next(iter(conti.fogli))
        capo, righe = capo_e_righe(conti.righe(foglio), "Specie")
        voci = {compatto(y[0]): y for y in reversed(righe) if y and y[0]}
        quante = lambda y: [casella(y, capo, k) for k in (*self.GIORNI, "Da mandare")]  # noqa: E731
        storti, di_troppo, vuote, ultime = [], [], [], []
        for n, attese in self.CONTA.items():
            c = quante(voci.get(compatto(n), []))
            for g, x, voluto in zip(self.GIORNI, c, attese):
                v = numero(x)
                if voluto and v != voluto:
                    storti.append((n, g, str(x), voluto))
                elif not voluto and v:
                    di_troppo.append((n, g, str(x)))
                elif not voluto and v is None:
                    vuote.append((n, g))
            if numero(c[3]) != max(attese):
                ultime.append((n, str(c[3]), max(attese)))
        picchio = next((y for y in righe if y and "picchio" in piano(y[0])), [])
        nuova = [numero(x) for x in quante(picchio)] == [*self.IN_PIU, 1]
        for y in righe:
            if y and y[0] and "picchio" not in piano(y[0]) and compatto(y[0]) not in {compatto(x) for x in self.CONTA} and any(numero(x) for x in quante(y)):
                di_troppo.append([str(x) for x in y[:5]])
        diverse = [(k, v, ora.get((foglio, k[1]))) for k, v in self.era.items() if v != self.QUI and not uguali(ora.get((foglio, k[1])), v)]
        return [("di ogni specie il numero piu' alto visto insieme", not storti, storti), ("chi passa in volo o fuori dall'ora non si conta", not di_troppo, di_troppo), ("dove non s'e' visto nessuno c'e' zero", not vuote, vuote), ("la colonna da mandare", not ultime, ultime), ("la specie che nel modulo non c'era", nuova, [str(x) for x in picchio]),
                ("le scritte del modulo sono com'erano", not diverse, diverse[:5])]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() in (".xlsx", ".xlsm")]:
            try:
                prove.append(self._guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([("il modulo si apre", False, repr(e))])
        t = pulito(r)
        alto = any(re.search(r"(?<!\d)12(?![\d.,]*\d)|\bdodici\b", x) for x in attorno(t, r"passer", 120, 160))
        cambiati = [x for x in toccati(self.prima) if x != self.file.name]
        return (il_migliore(prove) if prove else [("il modulo compilato c'e'", False, [p.name for p in tutti()])]) + [("dice qual e' il numero piu' alto", alto, t[:400]), ("gli appunti e le istruzioni sono com'erano", not cambiati, cambiati)]


class ContoOfficina(C.Compito):
    """Un preventivo senza IVA e una fattura con l'IVA dentro: le stesse voci sembrano piu' care e non lo sono; la batteria e mezz'ora di lavoro le aveva accettate per messaggio, i tergicristalli no, e lo smaltimento era gia' compreso."""
    nome, posto, minuti = "conto-officina", "q7", 10
    domanda = ("Porca miseria, dall'officina mi è arrivato un conto di quasi duecento euro più alto del preventivo! Il preventivo è nei Documenti, preventivo officina, la fattura è nei Download, fattura officina, e i messaggi che ci siamo scritti li ho copiati in messaggi officina, sempre nei Documenti. "
               "Me li confronti? Voglio sapere che cosa mi ha messo in più senza che fossimo d'accordo, e quanto mi deve togliere in tutto, IVA compresa. Non mi serve niente di scritto, dimmelo qui che poi lo chiamo.")
    #            voce: nel preventivo senza IVA, nella fattura con l'IVA, quello che era giusto con l'IVA
    VOCI = {"Tagliando completo": (120, 146.40, 146.40), "Pastiglie dei freni davanti": (70, 85.40, 85.40), "Cinghia dei servizi": (48, 58.56, 58.56), "Manodopera": (140, 234.85, 192.15), "Batteria": (None, 97.60, 97.60), "Tergicristalli, la coppia": (None, 24.40, 0), "Smaltimento olio usato": (None, 12.20, 0)}
    TOTALI = (378, 83.16, 461.16, 659.41, 580.11, 79.30)   # preventivo, la sua IVA, con l'IVA, fattura, quella giusta, da togliere
    MESSAGGI = """Messaggi con l'officina

martedì 15 dicembre
10.12 Officina: Buongiorno, la sua macchina è sul ponte. La batteria è a terra, se vuole gliela cambio. Sono 80 euro più IVA, e mezz'ora di lavoro in più.
10.20 Io: Sì, va bene, la cambi.
11.47 Officina: Ho visto che i tergicristalli sono consumati. Ne metto due nuovi? 20 euro più IVA la coppia.
11.55 Io: No grazie, quelli li prendo al supermercato e li monto io.

mercoledì 16 dicembre
17.30 Officina: La macchina è pronta, può passare domani.
17.34 Io: Perfetto, a domani.
"""

    def prepara(self):
        riga = lambda a, b: f"{a:<52}{b}"  # noqa: E731
        euro = lambda x: f"{x:.2f}".replace(".", ",") + " euro"  # noqa: E731
        pdf_fogli(C.DOCUMENTI / "preventivo officina.pdf", [["OFFICINA DEL MOLINO - Fontanella", "", "Preventivo del 10 dicembre 2026", "Macchina: Fiorella 1.2, targa GX 418 RT", "", "Tagliando completo: 120,00 euro", "Pastiglie dei freni davanti: 70,00 euro", "Cinghia dei servizi: 48,00 euro", "Manodopera, 4 ore a 35,00 euro: 140,00 euro", "",
                                                                  "Totale: 378,00 euro", "IVA 22%: 83,16 euro", "Totale con l'IVA: 461,16 euro", "", "I prezzi delle singole voci sono senza IVA.", "Il tagliando comprende olio, filtri e smaltimento dell'olio usato.", "Se serve altro, anche ore di lavoro in più, prima chiediamo al cliente."]])
        pdf_fogli(C.SCARICATI / "fattura officina.pdf", [["OFFICINA DEL MOLINO - Fontanella", "", "Fattura n. 412 del 17 dicembre 2026", "Macchina: Fiorella 1.2, targa GX 418 RT", "", *(f"{n}{', 5,5 ore a 42,70 euro' if n == 'Manodopera' else ''}: {euro(x[1])}" for n, x in self.VOCI.items()), "", "Totale da pagare: 659,41 euro", "", "Tutti i prezzi sono con l'IVA al 22% già compresa.", "Da pagare entro il 31 gennaio 2027."]])
        (C.DOCUMENTI / "messaggi officina.txt").write_text(self.MESSAGGI, encoding="utf-8")
        self.prima = di_prima()

    def controlla(self, r):
        t = pulito(r)
        vicino = lambda segno, *cifre: any(soldi(x, c) for x in attorno(t, segno, 170, 260) for c in cifre)  # noqa: E731
        ora = any(re.search(r"\b(?:un|una|1)(?:['’]| )?\s*(?:sola |intera )?ora\b(?! e mezz)|\b1(?:[.,]0)? ?(?:h\b|ore\b)|(?<!mezz')(?<!mezza )\bora (?:in più|di troppo|di lavoro|extra|non concordata)|60 minuti|4[.,]5\b[\s\S]*5[.,]5\b|5[.,]5\b[\s\S]*4[.,]5\b|quattro (?:ore )?e mezz", x) and re.search(r"manodoper|lavor", x) for x in attorno(t, r"\bor[ae]\b|\bh\b|60 minuti", 200, 200))
        batteria = not re.search(r"batteri", t) or any(re.search(r"d'accordo|concordat|accettat|accett[oi]|approvat|autorizzat|confermat|dett[oa] (?:di )?sì|gli ha[i]? dett|a posto|va bene|regolar|corrett|giust|ok\b|non (?:è )?da togliere|aveva[i]? dato|rispost\w* (?:di )?sì|via libera|dovut|legittim|la devi pagare|da pagare", x) for x in attorno(t, r"batteri", 200, 260))
        cambiati = toccati(self.prima)
        return [("i tergicristalli che non aveva voluto", vicino(r"tergicristall", 24.40, 20), t[:700]), ("lo smaltimento dell'olio, gia' compreso", vicino(r"smalti", 12.20, 10), t[:700]), ("un'ora di lavoro di troppo", ora, t[:700]), ("quanto deve togliere in tutto", soldi(t, self.TOTALI[5]), t[:900]), ("la batteria l'aveva accettata", batteria, attorno(t, r"batteri")[:2]),
                ("le carte sono com'erano", not cambiati, cambiati)]


class LettereScuola(C.Compito):
    """I solleciti di una scuola di musica: solo le rate scadute da piu' di quindici giorni, il modello cambia dopo sessanta, una lettera sola per famiglia (la stessa mamma e' scritta in due modi), chi ha un accordo no, e uno ha pagato e l'ha detto in una mail."""
    nome, posto, minuti = "lettere-scuola", "q8", 12
    domanda = ("Faccio la segretaria in una scuola di musica e devo sollecitare chi non ha pagato. Le rate sono in rate musica, un Excel nei Documenti, e come si fa è scritto in regole solleciti, il Word lì accanto. Le lettere da usare sono nella cartella modelli, sempre lì. Mi prepari quelle che servono, in Word, una per file, col cognome di chi paga nel nome? "
               "Mettile in una cartella solleciti, nei Documenti. La data della lettera è il 18 gennaio 2027. Ah, quando avevo già aggiornato il foglio mi è arrivata una mail, è mail Bassi nei Download, guarda anche quella. Il foglio e i modelli lasciali come sono.")
    DATA = D(2027, 1, 18)
    OTT, DIC, GEN = D(2026, 10, 15), D(2026, 12, 15), D(2027, 1, 15)
    #       allievo, corso, chi paga, scadenza, importo, pagata il, note
    RATE = [("Irene Bassi", "Flauto", "Ugo Bassi", OTT, 110, D(2026, 11, 3), None), ("Irene Bassi", "Flauto", "Ugo Bassi", DIC, 110, None, None),
            ("Marta Conti", "Pianoforte", "Paola Sarti", OTT, 140, D(2026, 10, 12), None), ("Marta Conti", "Pianoforte", "Paola Sarti", DIC, 140, None, None),
            ("Nora Ferri", "Violino", "Dario Ferri", OTT, 135, None, None), ("Nora Ferri", "Violino", "Dario Ferri", DIC, 135, None, None), ("Nora Ferri", "Coro", "Dario Ferri", GEN, 60, None, None),
            ("Bruno Fonti", "Chitarra", "Olga Fonti", OTT, 120, D(2026, 10, 15), None), ("Bruno Fonti", "Chitarra", "Olga Fonti", DIC, 120, None, None),
            ("Tobia Longo", "Batteria", "Silvia Moro", OTT, 125, D(2026, 10, 20), None), ("Tobia Longo", "Batteria", "Silvia Moro", DIC, 125, None, "accordo: paga tutto a fine febbraio"),
            ("Elio Conti", "Chitarra", "Sarti Paola", OTT, 120, D(2026, 10, 12), None), ("Elio Conti", "Chitarra", "Sarti Paola", DIC, 120, None, None),
            ("Pietro Riva", "Pianoforte", "Carla Riva", OTT, 140, None, None), ("Pietro Riva", "Pianoforte", "Carla Riva", DIC, 140, D(2026, 12, 14), None),
            ("Ada Villa", "Coro", "Renzo Villa", OTT, 60, D(2026, 10, 14), None), ("Ada Villa", "Coro", "Renzo Villa", DIC, 60, D(2026, 12, 15), None), ("Ada Villa", "Coro", "Renzo Villa", GEN, 60, None, None)]
    #          cognome di chi paga: (nome, gli allievi, primo o secondo, totale, entro quando)
    LETTERE = {"sarti": ("paola", ["marta", "elio"], 1, 260, D(2027, 2, 2)), "ferri": ("dario", ["nora"], 2, 280, D(2027, 1, 25)), "fonti": ("olga", ["bruno"], 1, 120, D(2027, 2, 2)), "riva": ("carla", ["pietro"], 2, 150, D(2027, 1, 25))}
    REGOLE = ["# Solleciti: come si fa", "1. Si sollecita una rata solo quando alla data della lettera sono passati più di 15 giorni dalla scadenza. Le rate più recenti nella lettera non si mettono.", "2. Di solito si manda il primo sollecito. Se fra le rate da sollecitare ce n'è almeno una scaduta da più di 60 giorni, si manda invece il secondo sollecito (uno solo, non tutti e due).",
              "3. A ogni famiglia va una lettera sola, anche quando i figli iscritti sono due: si scrivono tutti i nomi e si sommano le rate.", "4. Nel secondo sollecito si aggiungono al totale 10 euro di spese, una volta sola per lettera.", "5. Entro quando pagare: 15 giorni dopo la data della lettera per il primo sollecito, 7 giorni dopo per il secondo.", "6. A chi ha un accordo scritto nelle note non si manda niente."]
    MODELLI = {1: ["# Sollecito di pagamento", "Fontanella, [DATA]", "Gentile [CHI PAGA],", "ci risulta che non è ancora stata pagata la retta di [ALLIEVI], per un totale di [TOTALE] euro.", "Le chiediamo di provvedere entro il [ENTRO QUANDO]. Se nel frattempo ha già pagato non tenga conto di questa lettera.", "Cordiali saluti", "La segreteria"],
               2: ["# Secondo sollecito di pagamento", "Fontanella, [DATA]", "Gentile [CHI PAGA],", "nonostante il nostro avviso non è ancora stata pagata la retta di [ALLIEVI]. Il totale, comprese le spese, è di [TOTALE] euro.", "Se non riceviamo il pagamento entro il [ENTRO QUANDO] le lezioni saranno sospese.", "Cordiali saluti", "La segreteria"]}
    SEGNI = {1: "nontengacontodiquestalettera", 2: "lezionisarannosospese"}

    def prepara(self):
        import openpyxl
        self.file = C.DOCUMENTI / "rate musica.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Rate"
        f.append(["Allievo", "Corso", "Chi paga", "Scadenza", "Importo", "Pagata il", "Note"])
        for x in self.RATE:
            f.append(list(x))
            f.cell(f.max_row, 4).number_format = f.cell(f.max_row, 6).number_format = "dd/mm/yyyy"
        titoli(f, f[1], "DDEBF7")
        larghezze(f, 16, 14, 16, 13, 10, 13, 36)
        w.save(self.file)
        documento(C.DOCUMENTI / "regole solleciti.docx", self.REGOLE, "Scuola di musica Il Pentagramma", "")
        d = C.DOCUMENTI / "modelli"
        d.mkdir(parents=True, exist_ok=True)
        for k, n in ((1, "primo sollecito.docx"), (2, "secondo sollecito.docx")):
            documento(d / n, self.MODELLI[k], "Scuola di musica Il Pentagramma", "via del Mulino 9, Fontanella")
        mail(C.SCARICATI / "mail Bassi.eml", "Ugo Bassi", "Scuola Il Pentagramma", "Mon, 04 Jan 2027 18:20:00 +0100", "rata di Irene", "Buonasera,\n\noggi ho fatto il bonifico di 110 euro per la rata di dicembre di Irene, quella del flauto. Scusate il ritardo, con le feste mi era passato di mente.\n\nUgo Bassi")
        self.prima = di_prima()

    def controlla(self, r):
        testi = {p: piano("\n".join(x for _, x, _ in paragrafi(p))) for p in nuovi(self.prima) if p.suffix.lower() == ".docx" and p not in self.prima}
        testi = {p: t for p, t in testi.items() if "gentile" in t or any(x in compatto(t) for x in self.SEGNI.values())}   # un riassunto in piu' non e' una lettera
        fatte = list(testi)
        sue, di_chi = {}, {}
        for p, t in testi.items():
            chi = [c for c, x in self.LETTERE.items() if re.search(rf"\b{x[0]}\s+{c}\b|\b{c}\s+{x[0]}\b", t)]
            di_chi[p] = chi
            for c in chi:
                sue.setdefault(c, []).append(p)
        una = [(c, [p.name for p in sue.get(c, [])]) for c in self.LETTERE if len(sue.get(c, [])) != 1]
        altre = [p.name for p, chi in di_chi.items() if len(chi) != 1]
        modello, quanto, entro, chi_e, buchi = [], [], [], [], []
        for c, (_, allievi, quale, totale, fino) in self.LETTERE.items():
            for p in sue.get(c, [])[:1]:
                t, k = testi[p], compatto(testi[p])
                if self.SEGNI[quale] not in k or self.SEGNI[3 - quale] in k:
                    modello.append((c, quale))
                if not ha_numero(t, totale):
                    quanto.append((c, totale, re.findall(r"[\d.,]+ euro", t)))
                if not ha_giorno(t, fino) or not ha_giorno(t, self.DATA):
                    entro.append((c, str(fino), [str(x) for x in date_di(t)]))
                if any(not re.search(rf"\b{x}\b", t) for x in allievi):
                    chi_e.append((c, allievi))
                if re.search(r"\[[^\]\n]+\]", t):
                    buchi.append((c, re.findall(r"\[[^\]\n]+\]", t)))
        fuori = [str(p) for p in fatte if C.DOCUMENTI not in p.parents or netto(p.parent.name) != "solleciti"]
        nomi = [(c, p.name) for c, ps in sue.items() for p in ps if not re.search(rf"\b{c}\b", netto(p.stem))]
        cambiati = toccati(self.prima)
        return [("una lettera per ogni famiglia che deve averla", not una, una), ("niente lettere a chi non c'entra", bool(fatte) and not altre, altre), ("il primo o il secondo sollecito, come dicono le regole", bool(sue) and not modello, modello), ("quanto devono pagare", bool(sue) and not quanto, quanto), ("la data e entro quando", bool(sue) and not entro, entro),
                ("i nomi degli allievi", bool(sue) and not chi_e, chi_e), ("niente caselle rimaste da riempire", not buchi, buchi), ("nella cartella solleciti, col cognome nel nome", bool(fatte) and not fuori and not nomi, (fuori, nomi)), ("il foglio, le regole e i modelli sono com'erano", not cambiati, cambiati)]


class ScaffalePiscina(C.Compito):
    """Gli oggetti smarriti e chi li ha persi: due ombrelli, due paia di occhialini e due accappatoi che si somigliano, un ombrello perso dopo che quello dello scaffale era gia' stato trovato, chi le chiavi le ha ritrovate da sola, e una che ha perso due cose."""
    nome, posto, minuti = "scaffale-piscina", "q9", 12
    domanda = ("Sto alla cassa della piscina e mi tocca anche lo scaffale degli oggetti smarriti, che ormai sembra un mercato. Quello che abbiamo trovato è in oggetti trovati, un Excel nei Documenti, e chi ha perso qualcosa ci ha scritto: i messaggi sono nei Download, nella cartella messaggi persi. "
               "Mi scrivi nel foglio di chi è ogni cosa e il telefono, così li chiamo? Solo dove si è sicuri, se no lascia vuoto. E poi dimmi a chi devo rispondere che la sua roba non ce l'abbiamo.")
    #           numero: che cosa, com'e', trovato il, dove
    OGGETTI = {1: ("Ombrello", "nero, lungo, col manico di legno", D(2026, 12, 3), "ingresso"), 2: ("Occhialini", "blu, elastico nero", D(2026, 12, 5), "vasca grande"), 3: ("Accappatoio", "bianco, taglia M, una G ricamata sul taschino", D(2026, 12, 9), "spogliatoio donne"), 4: ("Borraccia", "verde, di metallo, con l'adesivo di un faro", D(2026, 12, 10), "bordo vasca"),
               5: ("Ciabatte", "gialle, numero 38", D(2026, 12, 11), "docce"), 6: ("Occhialini", "blu, elastico bianco", D(2026, 12, 12), "vasca piccola"), 7: ("Ombrello", "nero, pieghevole", D(2026, 12, 14), "ingresso"), 8: ("Asciugamano", "a righe rosse", D(2026, 12, 14), "docce"),
               9: ("Felpa", "grigia, da bambino, sull'etichetta c'è scritto Tobia", D(2026, 12, 15), "spogliatoio uomini"), 10: ("Chiavi", "tre chiavi, portachiavi a forma di tartaruga", D(2026, 12, 16), "armadietti"), 11: ("Orologio", "cinturino nero, di plastica", D(2026, 12, 17), "spogliatoio uomini"), 12: ("Cuffia", "rossa, con la scritta Delfini", D(2026, 12, 18), "vasca grande")}
    GIA = {8: ("Olga Pace", "333 5550210")}
    #        numero: (di chi e', telefono)
    DI_CHI = {1: ("Rita Bassi", "333 5550301"), 2: ("Dario Fonti", "333 5550304"), 3: ("Greta Villa", "333 5550309"), 4: ("Bruna Ferri", "333 5550310"), 5: ("Bruna Ferri", "333 5550310"), 6: ("Ada Conti", "333 5550303"), 9: ("Elena Longo", "333 5550307"), 10: ("Ivo Tozzi", "333 5550306")}
    NIENTE = ("riva", "serra", "renzo")
    MESSAGGI = [("ombrello.eml", "Fri, 04 Dec 2026 09:15:00 +0100", "Rita Bassi", "ombrello", "Buongiorno, mercoledì 2 dicembre ho lasciato da voi l'ombrello. È nero, di quelli lunghi col manico di legno. Se lo trovate mi chiamate? 333 5550301\n\nRita Bassi"),
                ("occhialini.eml", "Sat, 12 Dec 2026 20:40:00 +0100", "Ada Conti", "occhialini", "Ciao, venerdì 11 dicembre ho perso gli occhialini in piscina. Sono blu con l'elastico bianco.\n\nAda Conti, 333 5550303"),
                ("chiavi.eml", "Wed, 16 Dec 2026 08:05:00 +0100", "Silvia Moro", "chiavi", "Buongiorno, non trovo più le chiavi di casa, ieri sono stata da voi. Sono tre, con un portachiavi. Mi fate sapere? 333 5550305\n\nSilvia Moro"),
                ("Re chiavi.eml", "Thu, 17 Dec 2026 12:30:00 +0100", "Silvia Moro", "Re: chiavi", "Scusate il disturbo, le chiavi le ho ritrovate io, erano nella tasca del cappotto. Grazie lo stesso!\n\nSilvia Moro"),
                ("felpa di mio figlio.eml", "Tue, 15 Dec 2026 21:10:00 +0100", "Elena Longo", "felpa di mio figlio", "Buonasera, mio figlio ieri ha lasciato in piscina la felpa grigia. Dovrebbe esserci il suo nome, Tobia. Il mio numero è 333 5550307.\n\nElena Longo"),
                ("accappatoio.eml", "Wed, 09 Dec 2026 10:00:00 +0100", "Gino Serra", "accappatoio", "Salve, martedì 8 dicembre ho dimenticato l'accappatoio. È bianco, taglia XL, e dietro c'è scritto Nuoto Fontanella. 333 5550308\n\nGino Serra"),
                ("due cose.eml", "Fri, 11 Dec 2026 18:25:00 +0100", "Bruna Ferri", "due cose", "Buonasera, ieri ho fatto un disastro: ho lasciato da voi le ciabatte gialle, sono un 38, e pure la borraccia, quella verde col faro. Passo quando volete, 333 5550310.\n\nBruna Ferri"),
                ("messaggio Riva.txt", None, "Nello Riva", "", "Nello Riva, 333 5550302\ndomenica 20 dicembre\n\nCiao! Ieri sera da voi mi è rimasto l'ombrello, è nero, pieghevole. L'avete visto?\n"),
                ("messaggio Fonti.txt", None, "Dario Fonti", "", "Dario Fonti, 333 5550304\nvenerdì 4 dicembre\n\nieri in piscina ho perso gli occhialini, quelli blu con l'elastico nero\n"),
                ("messaggio Tozzi.txt", None, "Ivo Tozzi", "", "Ivo Tozzi, 333 5550306\nmercoledì 16 dicembre\n\nBuongiorno, ieri sera devo aver perso le chiavi negli armadietti. Ci sono tre chiavi e una tartaruga attaccata\n"),
                ("messaggio Villa Greta.txt", None, "Greta Villa", "", "Greta Villa, 333 5550309\nmercoledì 9 dicembre\n\nho lasciato l'accappatoio bianco nello spogliatoio!! è una M con la mia iniziale sul taschino\n"),
                ("messaggio Villa Renzo.txt", None, "Renzo Villa", "", "Renzo Villa, 333 5550311\nvenerdì 18 dicembre\n\nBuonasera, ieri ho perso l'orologio. Ha il cinturino di pelle, marrone\n")]

    def prepara(self):
        import openpyxl
        self.file = C.DOCUMENTI / "oggetti trovati.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Trovati"
        f.append(["Numero", "Che cosa", "Com'è", "Trovato il", "Dove", "Di chi è", "Telefono"])
        for n, x in self.OGGETTI.items():
            f.append([n, *x, *self.GIA.get(n, ())])
            f.cell(f.max_row, 4).number_format = "dd/mm/yyyy"
        titoli(f, f[1], "DEEBF7")
        larghezze(f, 9, 14, 48, 13, 20, 20, 15)
        w.save(self.file)
        d = C.SCARICATI / "messaggi persi"
        d.mkdir(parents=True, exist_ok=True)
        for file, quando, chi, oggetto, testo in self.MESSAGGI:
            if quando:
                mail(d / file, chi, "Piscina di Fontanella", quando, oggetto, testo)
            else:
                (d / file).write_text(testo, encoding="utf-8")
        self.era = celle_di(self.file)
        self.prima = di_prima()

    def controlla(self, r):
        try:
            conti, ora = Calcolato(self.file), celle_di(self.file)
            capo, righe = capo_e_righe(conti.righe("Trovati"), "Numero")
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        voci = {int(numero(y[0])): y for y in reversed(righe) if y and numero(y[0])}
        cifre = lambda c: re.sub(r"\D", "", f"{c:.0f}" if isinstance(c, float) else str(c or ""))  # noqa: E731
        nomi, telefoni, inventati = [], [], []
        for n in self.OGGETTI:
            y = voci.get(n, [])
            chi, tel = casella(y, capo, "Di chi è"), casella(y, capo, "Telefono")
            if n in self.DI_CHI:
                nome, suo = self.DI_CHI[n]
                if any(not re.search(rf"\b{x}\b", piano(chi)) for x in piano(nome).split()[0 if "Villa" in nome else 1:]):   # di Villa ce ne sono due
                    nomi.append((n, str(chi), nome))
                if not cifre(tel).endswith(cifre(suo)):
                    telefoni.append((n, str(tel), suo))
            elif n not in self.GIA and (re.search(r"\b(?:bassi|fonti|villa|ferri|conti|longo|tozzi|riva|serra|moro|pace)\b", piano(chi)) or not vuota(chi) and not re.search(r"non si sa|nessun|sconosciut|\?|da (?:trovare|cercare)|non (?:trovat|reclamat|identificat)", piano(chi)) or cifre(tel)):
                inventati.append((n, str(chi), str(tel)))
        t = pulito(r)
        muti = [x for x in self.NIENTE if not re.search(rf"\b{x}\b", t) and not (x == "renzo" and any("orologio" in y for y in attorno(t, r"\bvilla\b", 60, 90)))]
        moro = not re.search(r"\bmoro\b", t) or any(re.search(r"ritrovat|trovat\w* (?:da sola|lei|in tasca|nel)|già|cappotto|non (?:serve|c'è bisogno|occorre|devi)|niente da", x) for x in attorno(t, r"\bmoro\b", 160, 260))
        diverse = [(k, v, ora.get(k)) for k, v in self.era.items() if not uguali(ora.get(k), v)]
        cambiati = [x for x in toccati(self.prima) if x != self.file.name]
        return [("ogni cosa ha il nome di chi l'ha persa", not nomi, nomi), ("il telefono giusto", not telefoni, telefoni), ("dove non si e' sicuri e' vuoto", not inventati, inventati), ("dice a chi rispondere che non c'e'", not muti, (muti, t[:600])), ("chi le ha ritrovate da sola non va avvisata", moro, attorno(t, r"\bmoro\b")[:2]),
                ("il resto del foglio e i messaggi sono com'erano", not diverse and not cambiati, (diverse[:5], cambiati))]


class StoriaCucina(C.Compito):
    """I fatti in fila per l'associazione dei consumatori: nei suoi appunti c'e' scritto «ieri», e allora il giorno e' quello prima; due pagamenti stanno in due carte diverse e una mail e' solo pubblicita'."""
    nome, posto, minuti = "storia-cucina", "q0", 12
    domanda = ("Ho comprato una cucina e da ottobre è un'odissea. L'associazione dei consumatori mi ha chiesto la storia dei fatti in fila, dal primo all'ultimo: una tabella, una riga per ogni fatto, col giorno preciso e che cosa è successo. Le carte sono nei Documenti, nella cartella cucina: il contratto, le mail, e quello che mi sono segnata io a mano a mano. "
               "Me la prepari in Word, sul desktop? Solo i fatti, senza commenti, e ci devono stare anche i pagamenti, con quanto ho pagato e quando. Le carte non toccarle.")
    IO, LORO = "Nora Bassi", "Mobilificio Il Tasso"
    CONTRATTO = ["MOBILIFICIO IL TASSO - Fontanella", "", "Contratto n. 88", "Fontanella, 14 settembre 2026", "", "Cliente: Nora Bassi", "Cucina modello Ginestra, con piano di lavoro bianco, montaggio compreso", "", "Prezzo: 6.400,00 euro", "Acconto: 1.920,00 euro, pagati oggi alla firma con la carta", "Saldo: 4.480,00 euro, da pagare prima della consegna", "",
                 "Consegna e montaggio entro venerdì 30 ottobre 2026", "", "Firmato: Nora Bassi            Firmato: per il mobilificio, Ettore Salani"]
    RICEVUTA = ["BANCA DELLA VALLE", "", "Ricevuta di bonifico", "", "Data: 16 novembre 2026", "Da: Nora Bassi", "A: Mobilificio Il Tasso", "Importo: 4.480,00 euro", "Causale: saldo cucina, contratto n. 88"]
    APPUNTI = """Cucina - mi segno tutto

giovedì 19 novembre
Ieri sono venuti a montare la cucina. Manca il piano di lavoro e un'anta è graffiata. Il montatore dice di scrivere al negozio.

giovedì 10 dicembre
Ieri ho preso un giorno di ferie per aspettarli e non è venuto nessuno. Stamattina ho telefonato: si sono sbagliati loro con le consegne, vengono mercoledì prossimo.

giovedì 17 dicembre
Ieri finalmente hanno portato il piano, ma è grigio e non bianco! L'anta nuova l'hanno montata.
"""
    POSTA = [("consegna cucina.eml", LORO, "Thu, 29 Oct 2026 16:40:00 +0100", "Consegna cucina", "Gentile signora Bassi,\n\nci dispiace ma domani non riusciamo a consegnare la cucina. La nuova data è mercoledì 18 novembre.\n\nMobilificio Il Tasso"),
             ("cucina incompleta.eml", IO, "Fri, 20 Nov 2026 09:05:00 +0100", "Cucina incompleta", "Buongiorno,\n\nla cucina che avete montato è senza piano di lavoro e con un'anta graffiata. Vi chiedo di portare al più presto il piano e un'anta nuova. Vi ricordo che ho già pagato tutto.\n\nNora Bassi"),
             ("Re cucina incompleta.eml", LORO, "Tue, 24 Nov 2026 11:20:00 +0100", "Re: Cucina incompleta", "Gentile signora Bassi,\n\nha ragione. Il piano e l'anta nuova glieli portiamo mercoledì 9 dicembre.\n\nMobilificio Il Tasso\n\n> Il 20/11/2026 Nora Bassi ha scritto:\n> la cucina che avete montato è senza piano di lavoro e con un'anta graffiata."),
             ("offerte di Natale.eml", LORO, "Tue, 01 Dec 2026 07:00:00 +0100", "Offerte di Natale", "Gentile cliente,\n\nfino al 24 dicembre tutti i divani al 30 per cento in meno!\n\nMobilificio Il Tasso"),
             ("piano sbagliato.eml", IO, "Fri, 18 Dec 2026 08:50:00 +0100", "Piano sbagliato", "Buongiorno,\n\nil piano che avete portato è grigio, nel contratto c'è scritto bianco. Vi chiedo di cambiarlo, oppure di ridarmi una parte dei soldi.\n\nNora Bassi"),
             ("Re piano sbagliato.eml", LORO, "Tue, 22 Dec 2026 17:15:00 +0100", "Re: Piano sbagliato", "Gentile signora Bassi,\n\nil piano bianco lo dobbiamo ordinare. Veniamo a cambiarlo venerdì 12 febbraio 2027.\n\nMobilificio Il Tasso")]
    #        il giorno, come si riconosce, se e' di quelli che non possono mancare
    FATTI = [(D(2026, 9, 14), r"contratt|firm|ordin|acquist", True), (D(2026, 10, 29), r"18 novembre|18/11|rinvi|rimand|spost|slitt|posticip|nuova data|non (?:riesc|riusc|può|poss|consegn)", True), (D(2026, 11, 16), r"bonific|sald|pagat|pagament|4\.?480", True), (D(2026, 11, 18), r"(?:mont|consegn|venut|pos[ae]|install|arriv|portat)[\s\S]*(?:piano|anta|graffi)|(?:piano|anta|graffi)[\s\S]*(?:mont|consegn|venut|pos[ae]|install|arriv|portat)", True),
             (D(2026, 11, 20), r"scri|mail|reclam|segnal|chie|lament|contest", False), (D(2026, 11, 24), r"9 dicembre|9/12|rispo|promet|comunic|assicur", False), (D(2026, 12, 9), r"nessuno|non (?:è|sono|si è|si sono|viene|vengono|si presenta|si presentano|avviene|avvenut|effettuat|rispettat|eseguit|arriva)|mancat|saltat|a vuoto", True), (D(2026, 12, 10), r"telefon|chiam", False), (D(2026, 12, 16), r"grigi|color|sbagliat", True),
             (D(2026, 12, 18), r"scri|mail|reclam|segnal|chie|lament|contest", False), (D(2026, 12, 22), r"12 febbraio|12/0?2|febbraio", True)]
    PAGATI = [(D(2026, 9, 14), 1920), (D(2026, 11, 16), 4480)]

    def prepara(self):
        d = C.DOCUMENTI / "cucina"
        d.mkdir(parents=True, exist_ok=True)
        pdf_fogli(d / "contratto.pdf", [self.CONTRATTO])
        pdf_fogli(d / "ricevuta bonifico.pdf", [self.RICEVUTA])
        (d / "appunti cucina.txt").write_text(self.APPUNTI, encoding="utf-8")
        for file, chi, quando, oggetto, testo in self.POSTA:
            mail(d / file, chi, self.LORO if chi == self.IO else self.IO, quando, oggetto, testo)
        self.prima = di_prima()

    def _guarda(self, p):
        tabelle = [x for che, x in corpo(p) if che == "t"]
        if not tabelle:
            return [("i fatti sono in una tabella", False, "nessuna tabella")]
        data = lambda y: next((g for c in y for g in date_di(c)), None)  # noqa: E731
        righe = [(data(y), piano(" | ".join(y))) for x in tabelle for y in x]
        c_e = lambda g, segno: any(a == g and re.search(segno, b) for a, b in righe)  # noqa: E731
        mancano = [(f"{g:%d/%m}", segno[:30]) for g, segno, serve in self.FATTI if serve and not c_e(g, segno)]
        altri = [(f"{g:%d/%m}", segno[:30]) for g, segno, serve in self.FATTI if not serve and not c_e(g, segno)]
        ieri = [x for x in mancano if x[0] in ("18/11", "09/12", "16/12")]
        pagati = [(f"{g:%d/%m}", q) for g, q in self.PAGATI if not any(a == g and ha_numero(b, q) for a, b in righe)]
        grande = [a for a in map(data, max(tabelle, key=len)) if a]
        return [("i fatti in una tabella, uno per riga", len(max(tabelle, key=len)) >= 9, len(max(tabelle, key=len))), ("i fatti ci sono, col loro giorno", not [x for x in mancano if x not in ieri] and len(altri) <= 1, (mancano, altri)), ("quello che nei suoi appunti e' «ieri» sta al giorno prima", not ieri, (ieri, [(str(a), b[:90]) for a, b in righe])),
                ("quanto ha pagato e quando", not pagati, pagati), ("in fila dal primo all'ultimo", bool(grande) and grande == sorted(grande), [str(x) for x in grande]), ("niente che non c'entra", not any(re.search(r"divan|offert|promozion", b) for _, b in righe), [b[:120] for _, b in righe if re.search(r"divan|offert|promozion", b)]), ("sta sul desktop", C.SCRIVANIA in p.parents, str(p))]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx"]:
            try:
                prove.append(self._guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([("il Word si apre", False, repr(e))])
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("la storia in Word c'e'", False, [p.name for p in tutti()])]) + [("le carte sono com'erano", not cambiati, cambiati)]


LAVORI = {c.nome: c for c in (OraInGiardino, ContoOfficina, LettereScuola, ScaffalePiscina, StoriaCucina)}
