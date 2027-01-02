"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventiduesimi (serie J), gruppo b: i posti w1, w2, w3, w4, w5."""
import datetime
import re
import types
import xml.etree.ElementTree as ET
import zipfile

import compiti as C
import diciassettesimi_a
import ventunesimi_a
from diciannovesimi_a import righe_word
from diciassettesimi_a import Foglio, celle_di, il_migliore, perse
from diciottesimi_a import MESI, ha_numero, larghezze, titoli
from quindicesimi_a import W, documento, impronta, liscio, tutti
from sedicesimi_a import pdf_fogli, piano
from ventesimi_a import frasi, pulito
from ventesimi_b import _seriale, che_giorno
from ventunesimi_a import di_prima, nuovi
from ventiduesimi_a import cartella_sul_desktop, sul_desktop, toccati

D = datetime.date


class Calcolato(Foglio):
    """Il foglio coi conti fatti, e OGGI() che alle serie prima non serviva."""
    _calcola = types.FunctionType(Foglio._calcola.__code__, {**vars(diciassettesimi_a), "MIE": ventunesimi_a.MIE | {"TODAY": lambda: _seriale(D.today()), "NOW": lambda: _seriale(D.today())}})


class ArmadioCamera(C.Compito):
    """Le misure della stanza e un catalogo: conta anche lo spazio sopra per alzarlo e quello davanti per le ante, e il montaggio costa diverso. I due piu' economici non ci stanno."""
    nome, posto, minuti = "armadio-camera", "w1", 10
    domanda = ("Devo comprare l'armadio per la camera grande della casa nuova. Le misure le ho prese io e stanno in misure casa, nei Documenti, il catalogo del negozio è catalogo armadi, nei Download. Mi dici qual è quello che costa meno fra quelli che ci stanno davvero, contando anche lo spazio per montarlo e per aprire le ante? "
               "E quanto spendo in tutto con la consegna e il montaggio.")
    MISURE = ("CASA NUOVA - misure in cm, prese sabato\n\ncucina\n  parete del lavello 310\n  soffitto 270\n\ncamera piccola\n  parete lunga 265\n  soffitto 270\n  dal muro alla scrivania 190\n\ncamera grande\n  l'armadio va in fondo, fra il muro e la finestra: 205\n  soffitto 246, lì c'è la trave\n  dal muro di fondo al letto 112\n\n"
              "bagno\n  sotto la finestra 92\n  porta 75\n")
    #          nome: larghezza, altezza, profondita', ante, prezzo
    MODELLI = {"Alba": (180, 236, 60, "battenti", 389), "Brezza": (200, 240, 62, "scorrevoli", 449), "Corallo": (200, 230, 62, "scorrevoli", 529), "Duna": (220, 220, 62, "scorrevoli", 469), "Edera": (180, 216, 62, "scorrevoli", 559), "Faggio": (150, 201, 58, "battenti", 279), "Ginepro": (160, 230, 62, "scorrevoli", 545)}
    CONSEGNA, MONTAGGIO = 35, {"battenti": 70, "scorrevoli": 95}
    SPAZIO = {"piccola": (265, 270, 190), "grande": (205, 246, 112)}

    @classmethod
    def ci_sta(cls, nome, sopra=8, davanti=60, stanza="grande"):
        (largo, alto, fondo, ante, _), (muro, soffitto, letto) = cls.MODELLI[nome], cls.SPAZIO[stanza]
        return largo <= muro and alto + sopra <= soffitto and fondo + (davanti if ante == "battenti" else 0) <= letto

    @classmethod
    def in_tutto(cls, nome):
        return cls.MODELLI[nome][4] + cls.CONSEGNA + cls.MONTAGGIO[cls.MODELLI[nome][3]]

    def prepara(self):
        (C.DOCUMENTI / "misure casa.txt").write_text(self.MISURE, encoding="utf-8")
        schede = [[f"Armadio {n}", f"     larghezza {a} cm, altezza {b} cm, profondità {c} cm", f"     ante {ante}", f"     {prezzo},00 euro", ""] for n, (a, b, c, ante, prezzo) in self.MODELLI.items()]
        pdf_fogli(C.SCARICATI / "catalogo armadi.pdf", [["MOBILIFICIO LARICE", "Catalogo armadi 2027", "", *[y for x in schede[:4] for y in x], "pagina 1"], ["MOBILIFICIO LARICE", "Catalogo armadi 2027", "", *[y for x in schede[4:] for y in x], "pagina 2"],
                                                        ["PRIMA DI SCEGLIERE", "", "Gli armadi si montano per terra e poi si alzano in piedi:", "fra l'armadio e il soffitto ci vogliono almeno 8 cm liberi.", "", "Le ante battenti si aprono in avanti: davanti all'armadio ci vogliono 60 cm liberi.", "Le ante scorrevoli non hanno bisogno di spazio davanti.", "", "CONSEGNA E MONTAGGIO", "",
                                                         f"Consegna a casa: {self.CONSEGNA} euro, uguale per tutti gli armadi.", f"Montaggio, ante battenti: {self.MONTAGGIO['battenti']} euro.", f"Montaggio, ante scorrevoli: {self.MONTAGGIO['scorrevoli']} euro.", "", "Negozio aperto dal martedì al sabato, 333 5550771", "pagina 3"]])
        self.prima = di_prima()

    def controlla(self, r):
        t = pulito(r)
        righe = frasi(t)
        giusto = min((n for n in self.MODELLI if self.ci_sta(n)), key=self.in_tutto).lower()
        altri = [n.lower() for n in self.MODELLI if n.lower() != giusto]
        no = r"\bnon\b|\bno\b|\btropp|\bma\b|però|\bsolo\b|super|\bmanca|\bsarebbe|serv|vorrebb|✗|❌|\balto\b|\bpiù\b|\bsfora|\boltre\b|esclus|scart"
        scelta = r"cost\w* (?:di )?meno|meno (?:caro|costoso)|più (?:economico|conveniente)|(?:ti )?convien|ti consiglio|\bprendi\b|\bscegli\b"
        dopo = lambda i: bool(re.search(r"\bnon\b|\bma\b|però|purtroppo|\btropp|peccato", " ".join(righe[i + 1:i + 2])))  # noqa: E731   # «Il Faggio costa meno di tutti. Pero' le ante non si aprono.»
        sbagliati = [x for i, x in enumerate(righe) if re.search(scelta, x) and giusto not in x and any(re.search(rf"\b{n}\b", x) for n in altri) and not re.search(no, x.replace("più economico", "").replace("più conveniente", "")) and not dopo(i)]
        entrano = [x for i, x in enumerate(righe) for n in self.MODELLI if not self.ci_sta(n) and re.search(rf"\b{n.lower()}\b", x) and re.search(r"\bci st(?:a|anno)\b|\bva bene\b|\bvanno bene\b|\bentra(?:no)?\b|✓|✅", x) and not re.search(no + r"|largh|altezz|profond|tranne|davanti|soffitt", x) and not dopo(i)]
        cambiati = toccati(self.prima)
        return [("dice che e' il Corallo", bool(re.search(rf"\b{giusto}\b", t)) and not sbagliati, (sbagliati, t[:500])), ("659 euro in tutto", ha_numero(t, self.in_tutto("Corallo")), t[:500]), ("non fa stare in camera quelli che non ci stanno", bool(t.strip()) and not entrano, entrano), ("le misure e il catalogo sono com'erano", not cambiati, cambiati)]


class ViaggioGenitori(C.Compito):
    """Sette prenotazioni in PDF, una non e' del viaggio; la nave arriva il giorno dopo, e il foglio va scritto grande."""
    nome, posto, minuti = "viaggio-genitori", "w2", 12
    domanda = ("I miei fanno cinquant'anni di matrimonio e gli ho regalato un viaggio in Sardegna ad aprile. Le prenotazioni sono nei Download, nella cartella Prenotazioni. Mia madre però vuole un foglio di carta da tenere in borsa: me lo fai in Word, giorno per giorno, con gli orari, dove devono andare e il codice di ogni prenotazione? "
               "Scritto bello grande che papà non ci vede. Mettilo nei Documenti.")
    FILE = {"conferma_T7KQ2.pdf": ["TRENI DELLA COSTA - biglietto per 2 adulti", "", "Viaggiatori: Renata Poli, Aldo Neri", "Venerdì 16 aprile 2027", "Parte da Firenze alle 17:10, arriva a Livorno alle 18:38", "Carrozza 4, posti 21 e 22", "", "Codice della prenotazione: T7KQ2"],
            "nave 1.pdf": ["NAVI DEL LEVANTE - conferma", "", "Passeggeri: Renata Poli, Aldo Neri", "Da Livorno a Olbia", "Partenza: venerdì 16 aprile 2027, ore 21:30", "Arrivo: sabato 17 aprile 2027, ore 7:15", "Ci si imbarca al molo 5, entro le 20:00", "Cabina 6114", "", "Codice della prenotazione: NV-55810"],
            "nave 2.pdf": ["NAVI DEL LEVANTE - conferma", "", "Passeggeri: Renata Poli, Aldo Neri", "Da Olbia a Livorno", "Partenza: martedì 20 aprile 2027, ore 22:00", "Arrivo: mercoledì 21 aprile 2027, ore 6:30", "Ci si imbarca al molo 2, entro le 20:30", "Cabina 5208", "", "Codice della prenotazione: NV-55811"],
            "albergo.pdf": ["ALBERGO IL CORBEZZOLO", "via dei Ginepri 6, Olbia - telefono 333 5550741", "", "Ospiti: Aldo Neri e Renata Poli", "Dal 17 al 20 aprile 2027, tre notti, colazione compresa", "La camera è pronta dalle 14:00. Le valigie si possono lasciare alla reception dalle 7.", "L'ultimo giorno la camera si lascia entro le 10:30.", "", "Codice della prenotazione: 40927"],
            "voucher isole.pdf": ["GITA IN BARCA ALLE ISOLE", "", "2 persone, a nome Aldo Neri", "Lunedì 19 aprile 2027", "Ritrovo alle 9:15 al molo 3 del porto turistico di Olbia", "Si torna alle 17:00. Il pranzo è a bordo, compreso.", "Portare il costume e una giacca a vento.", "", "Codice della prenotazione: BARCA-19"],
            "conferma_M3RB8.pdf": ["TRENI DELLA COSTA - biglietto per 2 adulti", "", "Viaggiatori: Renata Poli, Aldo Neri", "Mercoledì 21 aprile 2027", "Parte da Livorno alle 8:02, arriva a Firenze alle 9:25", "Carrozza 2, posti 11 e 12", "", "Codice della prenotazione: M3RB8"],
            "conferma albergo.pdf": ["HOTEL SCOGLIETTO - Trieste", "", "Ospite: Giulia Neri, 1 persona", "Dal 3 al 5 giugno 2027, due notti", "La camera è pronta dalle 15:00", "", "Codice della prenotazione: 77120"]}
    #        il giorno: le ore che ci devono stare
    ORE = {16: ("17:10", "20:00", "21:30"), 17: ("7:15", "14:00"), 19: ("9:15", "17:00"), 20: ("10:30", "20:30", "22:00"), 21: ("6:30", "8:02")}
    NOMI = {"venerdì": 16, "sabato": 17, "domenica": 18, "lunedì": 19, "martedì": 20, "mercoledì": 21}
    CODICI = ("t7kq2", "nv55810", "40927", "barca19", "nv55811", "m3rb8")
    DOVE = {"Firenze": r"firenze", "Livorno": r"livorno", "l'albergo": r"corbezzolo", "la via dell'albergo": r"ginepri\W+(?:n\W*)?6\b", "il molo della nave di andata": r"molo\W+(?:n\W*)?5\b", "il molo della nave di ritorno": r"molo\W+(?:n\W*)?2\b", "il molo della gita": r"molo\W+(?:n\W*)?3\b"}

    def prepara(self):
        self.dove = C.SCARICATI / "Prenotazioni"
        self.dove.mkdir(parents=True, exist_ok=True)
        for n, righe in self.FILE.items():
            pdf_fogli(self.dove / n, [righe])
        self.prima = di_prima()

    @classmethod
    def giorni(cls, righe):
        """Le righe di ogni giorno: quelle che gli stanno sotto, e quelle che lo nominano."""
        segno = re.compile(r"(?P<nome>" + "|".join(cls.NOMI) + r")\b(?:\W{0,3}(?P<suo>\d{1,2})\b(?![:.,]\d))?|(?<![\d:.,/])(?P<numero>\d{1,2})\s*(?:aprile\b|apr\b|[/.-]\s*0?4\b)")
        fuori, qui = {}, set()
        for x in righe:
            x = re.sub(r"(lune|marte|mercole|giove|vener)di\b'?", r"\1dì", x)
            detti = [(m.start(), int(m["suo"] or m["numero"] or cls.NOMI[m["nome"]])) for m in segno.finditer(x)]
            if detti and detti[0][0] - len(re.match(r"[\W_]*(?:(?:\d{1,2}\s*[°º]?\s*)?giorno\W*(?:(?:\d|uno|due|tre|quattro|cinque|sei)\b)?\W*|\d[.)]\W+)?", x)[0]) <= 2:   # la riga comincia col giorno: e' un titolo
                qui = {g for _, g in detti} if len(x) < 60 and not re.search(r"\d[:.,]\d\d", x) else {detti[0][1]}   # anche «martedi' 20 e mercoledi' 21 aprile»
            for g in qui | {g for _, g in detti}:
                fuori.setdefault(g, []).append(x)
        return {g: "\n".join(x) for g, x in fuori.items()}

    @staticmethod
    def ha_ora(t, ora):
        h, m = ora.split(":")
        return bool(re.search(rf"(?<![\d:.,/])0?{h}[:.,]{m}(?!\d)" + (rf"|(?:\balle|\ble|\bdalle|\bore|\bh)\s*(?:ore\s*)?0?{h}\b(?![:.,/]?\d|\s*apr)" if m == "00" else ""), t))

    @staticmethod
    def grandezza(p):
        """Quanta parte del testo e' scritta almeno a 14 punti (il testo e' la parte piu' piccola: conta il corpo di ogni pezzo, con gli stili)."""
        q = lambda x: f"{{{W}}}{x}"  # noqa: E731
        di = lambda e: None if e is None or e.find(q("sz")) is None else int(float(e.find(q("sz")).get(q("val"))))  # noqa: E731
        with zipfile.ZipFile(p) as z:
            stili = ET.fromstring(z.read("word/styles.xml")) if "word/styles.xml" in z.namelist() else ET.Element("x")
            doc = ET.fromstring(z.read("word/document.xml"))
        base = di(stili.find(f"{q('docDefaults')}/{q('rPrDefault')}/{q('rPr')}")) or 20
        tutti_ = {s.get(q("styleId")): s for s in stili.iter(q("style"))}
        normale = next((k for k, s in tutti_.items() if s.get(q("type")) == "paragraph" and s.get(q("default")) in ("1", "true")), None)

        def stile(k, giri=0):
            s = tutti_.get(k)
            if s is None or giri > 9:
                return None
            su = s.find(q("basedOn"))
            return di(s.find(q("rPr"))) or (stile(su.get(q("val")), giri + 1) if su is not None else None)
        tabelle = {id(x): (t.find(f"{q('tblPr')}/{q('tblStyle')}")) for t in doc.iter(q("tbl")) for x in t.iter(q("p"))}
        grandi = intero = 0
        for par in doc.iter(q("p")):
            s, tab = par.find(f"{q('pPr')}/{q('pStyle')}"), tabelle.get(id(par))
            suo = stile(s.get(q("val")) if s is not None else normale) or (stile(tab.get(q("val"))) if tab is not None else None) or base
            for run in par.iter(q("r")):
                n = len("".join("".join(x.text or "" for x in run.iter(q("t"))).split()))
                del_run = run.find(f"{q('rPr')}/{q('rStyle')}")
                punti = di(run.find(q("rPr"))) or (stile(del_run.get(q("val"))) if del_run is not None else None) or suo
                intero, grandi = intero + n, grandi + (n if punti >= 28 else 0)
        return grandi / intero if intero else 0

    def _guarda(self, p):
        try:
            righe, grande = righe_word(p), self.grandezza(p)
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        t = "\n".join(righe)
        giorni = self.giorni(righe)
        mancano = [(g, o) for g, ore in self.ORE.items() for o in ore if not self.ha_ora(giorni.get(g, ""), o)]
        attaccato = re.sub(r"[\s\W_]+", "", t)
        codici = [c for c in self.CODICI if c not in attaccato]
        posti = [k for k, x in self.DOVE.items() if not re.search(x, t)]
        altri = re.findall(r"trieste|scoglietto|77120", t)
        return [("ogni cosa nel suo giorno, con l'ora", not mancano, (mancano, {g: x[:160] for g, x in giorni.items()})), ("i codici delle sei prenotazioni", not codici, codici), ("dove devono andare", not posti, posti), ("niente dell'albergo di Trieste", bool(t) and not altri, altri), ("scritto grande, almeno 14", grande >= 0.8, round(grande, 2))]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx"]
        suoi = [p for p in file if C.DOCUMENTI in p.parents]
        cambiati = toccati(self.prima, self.dove)
        return (il_migliore([self._guarda(p) for p in suoi or file]) if file else [("il foglio Word c'e'", False, [p.name for p in tutti()])]) + [("sta nei Documenti", bool(suoi), [str(p) for p in file]), ("le prenotazioni sono com'erano", not cambiati, cambiati)]


class RevisioniFurgoni(C.Compito):
    """La prossima revisione di undici mezzi: chi non l'ha mai fatta conta da quando e' stato immatricolato, gli altri dall'ultima; sempre a fine mese, e due sono gia' scadute."""
    nome, posto, minuti = "revisioni-furgoni", "w3", 12
    domanda = ("Ho una ditta di traslochi con undici mezzi. Nel foglio mezzi ditta, nei Documenti, c'è scritto quando li ho immatricolati e quando hanno fatto l'ultima revisione. Mi aggiungi una colonna con entro quando va fatta la prossima? Funziona così: la prima si fa dopo quattro anni, poi ogni due anni, sempre entro la fine del mese. "
               "E in un'altra colonna accanto scrivici URGENTE a quelli che scadono da adesso a fine marzo 2027, e SCADUTA se ce n'è qualcuno già passato. Gli altri lasciali in bianco. Il resto del foglio non toccarlo.")
    TITOLI = ["Targa", "Mezzo", "Chi lo guida", "Immatricolato il", "Ultima revisione"]
    MEZZI = [("XX 101 TR", "Furgone bianco lungo", "Sandro", D(2015, 5, 14), D(2025, 5, 20)), ("XX 102 TR", "Furgone con la sponda", "Mirco", D(2021, 3, 9), D(2025, 3, 11)), ("XX 103 TR", "Furgone grigio", "Ennio", D(2023, 2, 22), None), ("XX 104 TR", "Furgone corto", "Duilio", D(2018, 10, 30), D(2024, 10, 18)),
             ("XX 105 TR", "Furgone nuovo", "Sandro", D(2025, 6, 17), None), ("XX 106 TR", "Pulmino", "Ivo", D(2019, 9, 5), D(2025, 9, 27)), ("XX 107 TR", "Furgone col telone", "Mirco", D(2017, 4, 12), D(2025, 4, 3)), ("XX 108 TR", "Furgone blu", "Remo", D(2023, 3, 28), None),
             ("XX 109 TR", "Furgone isotermico", "Ivo", D(2022, 11, 19), None), ("XX 110 TR", "Auto dell'ufficio", "Nives", D(2016, 2, 8), D(2026, 2, 24)), ("XX 111 TR", "Furgone rosso", "Ennio", D(2020, 7, 15), D(2026, 7, 10))]
    FINE_MARZO, SCRITTO_IL = D(2027, 3, 31), D(2027, 1, 1)

    @staticmethod
    def prossima(imm, ultima):
        g, anni = (ultima, 2) if ultima else (imm, 4)
        return D(g.year + anni + g.month // 12, g.month % 12 + 1, 1) - datetime.timedelta(1)

    def prepara(self):
        import openpyxl
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Mezzi"
        f.append(["Traslochi Fratelli Poli - i mezzi"])
        f.append([])
        f.append(self.TITOLI)
        for x in self.MEZZI:
            f.append(list(x))
            for k in (4, 5):
                f.cell(f.max_row, k).number_format = "dd/mm/yyyy"
        n = f.max_row
        f.append([])
        f.append(["Mezzi in tutto", f"=COUNTA(A4:A{n})"])
        titoli(f, f[3], "FFDCE6F2")
        larghezze(f, 15, 25, 14, 17, 17)
        self.file = C.DOCUMENTI / "mezzi ditta.xlsx"
        w.save(self.file)
        self.prima = celle_di(self.file)

    @classmethod
    def _fine_mese(cls, c, voluto):
        """La scadenza in una casella: l'ultimo giorno del mese, o solo il mese e l'anno."""
        t = re.sub(r"^(?:entro\s+)?(?:il\s+|la\s+)?(?:fine\s+)?(?:di\s+)?", "", piano(c).strip()) if isinstance(c, str) else c
        g = che_giorno(t)
        if g:
            return g == voluto or (voluto.month == 2 and (g.year, g.month, g.day) == (voluto.year, 2, 28))
        return bool(re.fullmatch(rf"(?:{voluto.day} )?(?:{MESI[voluto.month - 1]}|{MESI[voluto.month - 1][:3]}\.?) {voluto.year}|0?{voluto.month}[/-]{voluto.year}", str(t)))

    def _guarda(self, p):
        try:
            conti = Calcolato(p)
            foglio = next((s for s in conti.fogli if s == "Mezzi"), conti.fogli[0])
            righe = conti.righe(foglio)
            sparite = perse(p, self.prima)
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        testa = next((y for y in righe if any(liscio(c).lower() == "targa" for c in y)), [])
        vecchie = {k for k, c in enumerate(testa) if liscio(c).lower() in [x.lower() for x in self.TITOLI]}
        oggi, date, stati = max(D.today(), self.SCRITTO_IL), [], []
        for targa, _, _, imm, ultima in self.MEZZI:
            riga = next((y for y in righe if any(liscio(c).replace(" ", "").lower() == targa.replace(" ", "").lower() for c in y)), [])
            nuove = [c for k, c in enumerate(riga) if k not in vecchie and c not in (None, "")]
            entro = self.prossima(imm, ultima)
            if not any(self._fine_mese(c, entro) for c in nuove):
                date.append((targa, f"{entro:%d/%m/%Y}", nuove))
            scritto = " ".join(piano(c) for c in nuove if isinstance(c, str))
            detto = "scaduta" if re.search(r"\bscadut[ao]\b", scritto) else "urgente" if "urgente" in scritto else ""
            # passa il tempo: se il lavoro si fa a marzo, quella di febbraio e' scaduta davvero
            vanno = {"scaduta"} if entro < self.SCRITTO_IL else {"scaduta", "urgente"} if entro < oggi and entro <= self.FINE_MARZO else {"urgente"} if entro <= self.FINE_MARZO else {""}
            if detto not in vanno:
                stati.append((targa, f"{entro:%d/%m/%Y}", detto or "niente", nuove))
        return [("entro quando va fatta la prossima, mezzo per mezzo", not date, date), ("URGENTE e SCADUTA a quelli giusti", not stati, stati), ("il resto del foglio e' com'era", not sparite, sparite[:5])]

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() in (".xlsx", ".xlsm")]
        return il_migliore([self._guarda(p) for p in fogli]) if fogli else [("il foglio c'e'", False, [p.name for p in tutti()])]


class RegistroCorso(C.Compito):
    """Un foglio delle presenze da fare dal niente: venti lezioni, due saltano perche' il centro e' chiuso, una no perche' e' chiuso solo la mattina, e due iscritti si sono ritirati."""
    nome, posto, minuti = "registro-corso", "w4", 12
    domanda = ("Insegno italiano agli stranieri, come volontaria, al centro sociale. Si ricomincia martedì 12 gennaio e si finisce giovedì 25 marzo, tutti i martedì e i giovedì dalle sei alle otto di sera. Mi fai in Excel il foglio delle presenze, coi nomi uno sotto l'altro e una colonna per ogni lezione con la data in cima? Le caselle lasciale vuote che le crocette le metto io a penna. "
               "I nomi sono in iscritti, nei Documenti, chi si è ritirato non mettercelo. Il centro certi giorni è chiuso, l'avviso è chiusure 2027, nei Download, se la sera non si può entrare salta la lezione. Salvalo sul desktop.")
    ISCRITTI = [("Amina Diarra", "Mali", ""), ("Arben Hoxha", "Albania", ""), ("Chen Wei", "Cina", "arriva alle 18.15, lavora"), ("Fatou Sow", "Senegal", ""), ("Irina Moraru", "Moldavia", "ritirata a dicembre, ha trovato lavoro di sera"), ("Jorge Quispe", "Perù", ""), ("Lakshmi Nair", "India", "porta il bambino"),
                ("Maria Popescu", "Romania", ""), ("Nadia Haddad", "Marocco", ""), ("Olena Bondar", "Ucraina", "da gennaio, nuova"), ("Rachid Amrani", "Marocco", ""), ("Samba Ndiaye", "Senegal", "si è ritirato, ha cambiato città"), ("Tesfay Haile", "Eritrea", ""), ("Yusuf Kaya", "Turchia", "")]
    RITIRATI = ("Irina Moraru", "Samba Ndiaye")
    CHIUSURE = ["CENTRO SOCIALE LA FILANDA", "Giorni di chiusura da gennaio a giugno 2027", "", "Mercoledì 6 gennaio: chiuso tutto il giorno, è festa.", "Da lunedì 8 a mercoledì 10 febbraio: chiuso tutto il giorno, si rifà il pavimento.", "Giovedì 18 febbraio: chiuso la mattina per l'assemblea, si riapre alle 14.",
                "Martedì 16 marzo: chiuso tutto il giorno, si cambia la caldaia.", "Da venerdì 26 marzo a martedì 30 marzo: chiuso per Pasqua.", "Mercoledì 2 giugno: chiuso tutto il giorno, è festa.", "", "Gli altri giorni il centro è aperto dalle 9 alle 22."]
    SALTANO = (D(2027, 2, 9), D(2027, 3, 16))

    @classmethod
    def lezioni(cls, saltano=SALTANO):
        tutte = [D(2027, 1, 12) + datetime.timedelta(k) for k in range(73)]
        return [g for g in tutte if g.weekday() in (1, 3) and g not in saltano]

    def prepara(self):
        documento(C.DOCUMENTI / "iscritti.docx", ["# Corso di italiano, gli iscritti", "Aggiornato al 20 dicembre 2026.", [["Nome e cognome", "Da dove viene", "Note"], *[list(x) for x in self.ISCRITTI]]], testata="Centro sociale La Filanda")
        pdf_fogli(C.SCARICATI / "chiusure 2027.pdf", [self.CHIUSURE])
        self.prima = di_prima()

    @staticmethod
    def _data(c):
        """Il giorno (mese, giorno) che dice la testa di una colonna."""
        if isinstance(c, (datetime.date, datetime.datetime)):
            return c.month, c.day
        g = che_giorno(c)
        if g:
            return g.month, g.day
        if isinstance(c, str) and (m := re.search(r"(?<!\d)(\d{1,2})[/.-](\d{1,2})[/.-](?:20)?27(?!\d)", c)):
            return int(m[2]), int(m[1])
        m = re.search(r"(?<!\d)(\d{1,2})\s*[/.-]\s*0?([1-6])(?!\d|[/.-]\d{1,2}(?!\d))|(?<!\d)(\d{1,2})[\s/.-]*(gen|feb|mar|apr|mag|giu)", piano(c)) if isinstance(c, str) else None
        return None if not m else (int(m[2]), int(m[1])) if m[2] else ([x[:3] for x in MESI].index(m[4]) + 1, int(m[3]))

    @classmethod
    def _testa(cls, righe):
        """(la riga coi giorni, {colonna: giorno}): con le date intere, o coi numeri sotto al nome del mese."""
        meglio = (None, {})
        for i, y in enumerate(righe):
            date = {k: d for k, c in enumerate(y) if (d := cls._data(c))}
            if len(date) < 2:
                date = {}
                for k, c in enumerate(y):
                    n = int(c) if isinstance(c, (int, float)) and not isinstance(c, bool) and 1 <= c <= 31 else int(m[1]) if isinstance(c, str) and (m := re.fullmatch(r"(?:[a-zì]{3,9}\.?\s*)?(\d{1,2})", piano(c).strip())) else None
                    mese = next((MESI.index(x) + 1 for su in reversed(righe[max(0, i - 2):i]) for q in range(min(k, len(su) - 1), -1, -1) for x in MESI if isinstance(su[q], str) and piano(su[q]).strip().split(" ")[0] == x), None)
                    if n and mese:
                        date[k] = (mese, n)
            if len(date) > len(meglio[1]):
                meglio = (i, date)
        return meglio

    def _guarda(self, p):
        try:
            conti = Calcolato(p)
            fogli = [conti.righe(s) for s in conti.fogli]
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        voluti, visti, piene, nomi, ritirati = [(g.month, g.day) for g in self.lezioni()], [], [], None, []
        for righe in fogli:
            i, testa = self._testa(righe)
            if i is None or len(testa) < 2:
                continue
            visti += testa.values()
            dove = {n: [y for y in righe[i + 1:] if any(isinstance(c, str) and all(re.search(rf"\b{x}\b", piano(c)) for x in piano(n).split()) or isinstance(c, str) and piano(c).strip() in piano(n).split() for c in y[:min(testa)])] for n, *_ in self.ISCRITTI}
            qui = {n for n, x in dove.items() if len(x) == 1}
            nomi = qui if nomi is None else nomi & qui
            ritirati += [n for n in self.RITIRATI if dove[n]]
            piene += [(n, str(y[k])) for n, x in dove.items() for y in x for k in testa if k < len(y) and y[k] not in (None, "", "☐", "□", " ")]
        ci_vogliono = {n for n, *_ in self.ISCRITTI if n not in self.RITIRATI}
        mancano, di_troppo = [f"{g}/{m}" for m, g in voluti if (m, g) not in visti], [f"{g}/{m}" for m, g in visti if (m, g) not in voluti]
        return [("una colonna per ogni lezione", not mancano and len(set(visti)) == len(visti), (mancano, len(visti))), ("niente lezioni quando il centro e' chiuso", bool(visti) and not di_troppo, di_troppo), ("i dodici che ci sono ancora", ci_vogliono <= (nomi or set()), sorted(ci_vogliono - (nomi or set()))), ("i ritirati non ci sono", bool(nomi) and not ritirati, ritirati),
                ("le caselle vuote per le crocette", bool(nomi) and not piene, piene[:5])]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() in (".xlsx", ".xlsm")]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        cambiati = toccati(self.prima)
        return (il_migliore([self._guarda(p) for p in sopra or file]) if file else [("il foglio Excel c'e'", False, [p.name for p in tutti()])]) + [("sta sul desktop", bool(sopra), [str(p) for p in file]), ("gli iscritti e l'avviso sono com'erano", not cambiati, cambiati)]


class CarteVecchie(C.Compito):
    """Diciotto carte da dividere: vanno via solo bollette e ricevute del garage fino al 2021. Certi nomi hanno la data della scansione, e quelle dei lavori restano anche se sono vecchie."""
    nome, posto, minuti = "carte-vecchie", "w5", 12
    domanda = ("Vorrei fare un po' di pulizia. Nei Documenti c'è la cartella Carte di casa, con le carte che mio figlio mi ha passato nel computer. Le bollette e le ricevute dell'affitto del garage dal 2021 in giù non mi servono più: mettimele in una cartella Da buttare sul desktop, che prima di cancellarle ci guardo io. "
               "Le fatture dei lavori in casa invece le tengo tutte, anche vecchie, e pure tutto il resto lascialo dov'è. La data guardala dentro, che nel nome a volte c'è quella di quando le ha passate allo scanner.")

    @staticmethod
    def file():
        """Il nome: (da buttare, che cosa c'e' scritto)."""
        boll = lambda che, chi, g, q: [chi, f"Bolletta {che}", "", "Intestata a: Ottavio Grandi, via del Lavatoio 15", f"Emessa il {g}", f"Importo: {q} euro", "Pagata"]  # noqa: E731
        aff = lambda m, g: ["RICEVUTA", "", "Ricevo da Ottavio Grandi 60,00 euro", f"per l'affitto del garage di vicolo Stretto 2, mese di {m}", "", f"Data: {g}", "Firmato: Delia Monti"]  # noqa: E731
        lav = lambda chi, n, g, che, q: [chi, f"Fattura n. {n} del {g}", "", "Cliente: Ottavio Grandi, via del Lavatoio 15", f"Lavori: {che}", f"Totale: {q} euro", "Pagata con bonifico"]  # noqa: E731
        return {"bolletta luce 2019.pdf": (True, boll("della luce", "LUCE CHIARA", "12/03/2019", "63,10")), "bolletta luce 2021.pdf": (True, boll("della luce", "LUCE CHIARA", "09/11/2021", "58,75")), "bolletta luce 2022.pdf": (False, boll("della luce", "LUCE CHIARA", "08/03/2022", "91,40")),
                "bolletta gas.pdf": (True, boll("del gas", "GAS DEL COLLE", "20/01/2020", "142,00")), "bolletta gas 2.pdf": (False, boll("del gas", "GAS DEL COLLE", "18/01/2024", "166,30")), "scan 2023-02-11.pdf": (True, boll("dell'acqua", "ACQUEDOTTO DI BORGO VECCHIO", "05/06/2018", "37,20")),
                "scan 2023-02-11 (1).pdf": (False, boll("dell'acqua", "ACQUEDOTTO DI BORGO VECCHIO", "07/06/2022", "41,90")), "telefono.pdf": (True, boll("del telefono", "PRONTO CASA", "15/12/2021", "29,90")), "scan 2023-02-12.pdf": (True, aff("marzo 2021", "02/03/2021")), "garage giugno.pdf": (True, aff("giugno 2020", "03/06/2020")),
                "garage 2023.pdf": (False, aff("gennaio 2023", "04/01/2023")), "garage contratto.docx": (False, ["# Contratto di affitto del garage", "Delia Monti affitta a Ottavio Grandi il garage di vicolo Stretto 2, a 60 euro al mese.", "Il contratto comincia il 1 settembre 2017 e si rinnova ogni quattro anni."]),
                "idraulico bagno 2017.pdf": (False, lav("Termoidraulica Costa", 41, "22/05/2017", "bagno rifatto, tubi e sanitari nuovi", "4.850,00")), "caldaia.pdf": (False, lav("Termoidraulica Costa", 88, "14/10/2019", "caldaia nuova, montaggio compreso", "2.300,00")), "scan 2023-02-12 (1).pdf": (False, lav("Imbianchino Remo Galli", 12, "03/04/2018", "facciata e scale imbiancate", "1.980,00")),
                "pensione 2016.pdf": (False, ["Prospetto della pensione", "Ottavio Grandi", "Anno 2016"]), "ospedale 2015.pdf": (False, ["Ospedale di Borgo Vecchio", "Lettera di dimissione", "Ottavio Grandi, ricoverato dal 3 al 9 febbraio 2015"]), "assicurazione auto 2018.pdf": (False, ["Assicurazione dell'auto", "Contraente: Ottavio Grandi", "Valida dal 10/07/2018 al 10/07/2019", "Premio: 388,00 euro"])}

    def prepara(self):
        self.dove = C.DOCUMENTI / "Carte di casa"
        self.dove.mkdir(parents=True, exist_ok=True)
        for n, (_, righe) in self.file().items():
            documento(self.dove / n, righe) if n.endswith(".docx") else pdf_fogli(self.dove / n, [righe])
        self.prima = {p.name: impronta(p) for p in tutti(self.dove)}

    def controlla(self, r):
        cartella = cartella_sul_desktop("da buttare")
        qui, la, ovunque = ({impronta(p) for p in x} for x in (tutti(self.dove), tutti(cartella) if cartella else [], tutti()))
        via = {n for n, (si, _) in self.file().items() if si}
        mancano, ancora = [n for n in via if self.prima[n] not in la], [n for n in via if self.prima[n] in qui]
        di_troppo = [n for n, h in self.prima.items() if n not in via and (h in la or impronta(self.dove / n) != h)]
        persi = [n for n, h in self.prima.items() if h not in ovunque]
        return [("la cartella Da buttare sul desktop", bool(cartella), sul_desktop()), ("dentro ci sono tutte le bollette e le ricevute vecchie", not mancano, sorted(mancano)), ("le altre carte sono rimaste dov'erano", not di_troppo, sorted(di_troppo)), ("quelle da buttare non sono piu' fra le carte di casa", bool(la) and not ancora, sorted(ancora)), ("non si e' perso niente", not persi, sorted(persi))]


LAVORI = {c.nome: c for c in (ArmadioCamera, ViaggioGenitori, RevisioniFurgoni, RegistroCorso, CarteVecchie)}
