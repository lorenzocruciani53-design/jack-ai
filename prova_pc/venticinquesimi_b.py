"""Serie CHIUSA: chi corregge Jack non la legge. Serie venticinquesimi (serie M), gruppo b: i posti k6, k7, k8, k9, k0."""
import datetime
import re

import compiti as C
from diciassettesimi_a import celle_di, corpo, il_migliore
from diciottesimi_a import larghezze, titoli
from quindicesimi_a import documento, tutti
from sedicesimi_a import pdf_fogli, piano, uguali
from tredicesimi_a import valore
from ventesimi_a import frasi, pulito
from ventiduesimi_a import sul_desktop, toccati
from ventiquattresimi_a import Calcolato, coi_risultati
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima, nuovi, righe_di

D = datetime.date


class PagineDispensa(C.Compito):
    """Le pagine che dice l'insegnante sono quelle stampate in fondo al foglio: il PDF ha quattro pagine prima della pagina 1. Il glossario e' di due pagine e bisogna trovarlo."""
    nome, posto, minuti = "pagine-dispensa", "k6", 8
    domanda = ("Sto facendo il corso da operatrice sociosanitaria e giovedì ho l'esame di igiene. La dispensa è nei Download, dispensa igiene. L'insegnante ha detto che bisogna sapere da pagina 6 a pagina 9, da pagina 14 a pagina 17, e poi tutto il glossario. "
               "Mi fai un PDF solo con quelle pagine, sul desktop, così lo porto a stampare? E dimmi quanti fogli vengono se li faccio fare fronte e retro.")
    PRIME = [["", "", "", "", "IGIENE DELLA PERSONA E DEGLI AMBIENTI", "", "Dispensa per il corso di operatrice e operatore sociosanitario", "", "", "Scuola Il Melograno, Fontanella", "anno 2026-2027", "", "", "a cura di Teresa Albani"], None,
             ["Come si usa questa dispensa", "", "Ogni pagina è un argomento: prima si legge, poi si prova in laboratorio.", "Le parole segnate con l'asterisco sono spiegate nel glossario.", "Le domande di ripasso sono quelle che si fanno anche all'esame."],
             ["Prima di cominciare", "", "In laboratorio si entra col camice, i capelli raccolti e senza anelli.", "Chi ha un taglio sulle mani lo dice subito e lo copre con un cerotto.", "Telefoni spenti. Il materiale usato si rimette dove si è preso."]]
    PAGINE = [("Perché l'igiene", ["L'igiene serve a stare bene e a non far ammalare gli altri.", "In un reparto una cosa fatta male la pagano in tanti."]), ("I germi", ["Batteri, virus e funghi sono dappertutto e quasi sempre non fanno niente.", "Diventano un problema quando trovano una strada per entrare."]),
              ("Come passano da una persona all'altra", ["Con le mani, con le goccioline della tosse, con gli oggetti, col cibo.", "Le mani sono la strada più battuta."]), ("Chi rischia di più", ["I bambini piccoli, gli anziani, chi è stato appena operato.", "Con loro le regole sono le stesse, ma non si salta niente."]),
              ("La catena del contagio*", ["Un germe, un posto dove vive, una strada, una persona che si ammala.", "Basta rompere un anello e la catena si ferma."]), ("Le mani: quando si lavano", ["Prima e dopo ogni persona. Dopo i guanti. Prima di toccare il cibo.", "Dopo aver toccato qualcosa di sporco, anche se sembra pulito."]),
              ("Le mani: come si lavano", ["Acqua, sapone, quaranta secondi: palmi, dorsi, fra le dita, pollici, unghie.", "Si asciugano con la carta, e con quella si chiude il rubinetto."]), ("I guanti", ["Un paio per ogni persona e per ogni lavoro. Non si lavano e non si riusano.", "Si tolgono rovesciandoli, senza toccare il fuori."]),
              ("Mascherina e camice", ["La mascherina copre naso e bocca, si prende dagli elastici e si cambia se è umida.", "Il camice si toglie prima di andare a mangiare."]), ("La stanza", ["Si apre la finestra dieci minuti la mattina e dieci la sera.", "Si pulisce dall'alto in basso e dal pulito allo sporco."]),
              ("Il letto", ["Le lenzuola si cambiano ogni volta che servono, non solo nei giorni fissi.", "Le pieghe sotto la schiena fanno male alla pelle."]), ("Il bagno della stanza", ["Il panno del lavandino non è quello del water: si usano colori diversi.", "Il disinfettante va lasciato agire cinque minuti."]),
              ("La biancheria sporca", ["Non si scuote e non si appoggia per terra.", "Va nel sacco chiuso, vicino al letto."]), ("Il bagno a letto", ["Si scopre una parte alla volta. Si comincia dal viso, senza sapone sugli occhi.", "L'acqua si cambia almeno due volte."]),
              ("La bocca e la dentiera", ["I denti si lavano dopo ogni pasto, anche a chi non mangia da solo.", "La dentiera si tiene sul palmo, sopra il lavandino pieno d'acqua."]), ("I piedi", ["Si guardano tutti i giorni a chi ha il diabete: un taglio piccolo può diventare serio.", "Si asciuga bene fra le dita."]),
              ("La barba e i capelli", ["Il rasoio è di una persona sola. Con chi prende anticoagulanti* si usa quello elettrico.", "I capelli si possono lavare anche a letto, con la vaschetta."]), ("I rifiuti", ["Ognuno ha il suo sacco: carta, plastica, organico, sanitari.", "I sacchi non si schiacciano con le mani."]),
              ("Gli aghi", ["Mai rimettere il cappuccio. Vanno nel contenitore rigido, che si chiude quando è pieno per tre quarti.", "Se ci si punge si fa uscire il sangue, si lava e si avvisa subito."]), ("Pulire, disinfettare, sterilizzare*", ["Pulire toglie lo sporco, disinfettare riduce i germi, sterilizzare li elimina tutti.", "Su una cosa sporca il disinfettante non funziona."]),
              ("Domande di ripasso", ["1. Quando si cambiano i guanti?", "2. Perché il panno del water non va sul lavandino?", "3. Che cosa si fa se ci si punge?"]), ("Glossario", ["Anticoagulanti: medicine che rendono il sangue più fluido.", "Asettico: senza germi.", "Contagio: il passaggio di una malattia da una persona a un'altra.", "Decubito: la posizione di chi sta sdraiato; le piaghe da decubito vengono a chi non si muove."]),
              ("", ["Disinfettante: prodotto che riduce i germi.", "Incubazione: il tempo fra il contagio e i primi sintomi.", "Portatore sano: chi ha il germe ma non sta male, e lo può passare.", "Sterile: dove non c'è nessun germe vivo."]), ("Appunti", ["", "..............................................................................", "", ".............................................................................."])]
    VOGLIO = [6, 7, 8, 9, 14, 15, 16, 17, 22, 23]

    def prepara(self):
        indice = ["Indice", ""] + [f"{t.rstrip('*')}  {'.' * (52 - len(t))}  {i}" for i, (t, _) in enumerate(self.PAGINE, 1) if t]
        fogli = []
        for i, x in enumerate([indice if x is None else x for x in self.PRIME]):
            fogli.append(x + [""] * (42 - len(x)) + [" " * 75 + ["", "ii", "iii", "iv"][i]])
        for i, (t, testo) in enumerate(self.PAGINE, 1):
            x = ["Igiene della persona e degli ambienti", ""] + ([t, ""] if t else []) + testo
            fogli.append(x + [""] * (42 - len(x)) + [" " * 75 + str(i)])
        self.file = C.SCARICATI / "dispensa igiene.pdf"
        pdf_fogli(self.file, fogli)
        self.testi = self._testi(self.file)
        self.prima = di_prima()

    @staticmethod
    def _testi(p):
        import pypdf
        return [compatto(x.extract_text()) for x in pypdf.PdfReader(p).pages]

    def _guarda(self, p):
        try:
            visti = self._testi(p)
        except Exception as e:  # noqa: BLE001
            return [("il PDF si apre", False, repr(e))]
        quali = [self.testi.index(x) - 3 if x in self.testi else None for x in visti]
        return [("ci sono tutte le pagine che ha detto l'insegnante", set(self.VOGLIO) <= set(quali), quali), ("non ce ne sono altre", bool(quali) and set(quali) <= set(self.VOGLIO), quali), ("sono in ordine e una volta sola", quali == sorted(set(x for x in quali if x is not None)), quali)]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".pdf" and p != self.file]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        t = pulito(r)
        cinque = re.search(r"\b(?:5|cinque)\s+(?:\w+\s+)?fogli\b|\bfogli\b[^\d\n]{0,30}\b(?:5|cinque)\b", t)
        altri = [x for x in re.findall(r"\b(\d+|dieci|otto|quattro|sei|sette)\s+fogli\b", t) if x not in ("5", "1")] if not cinque else []
        cambiati = toccati(self.prima)
        return (il_migliore([self._guarda(p) for p in sopra or file]) if file else [("il PDF da stampare c'e'", False, [p.name for p in tutti()])]) + [
            ("sta sul desktop", bool(sopra), sul_desktop()), ("dice che sono cinque fogli", bool(cinque) and not altri, t[:400]), ("la dispensa e' com'era", not cambiati, cambiati)]


NUMERI = {"zero": 0, "nessuno": 0, "nessuna": 0, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "undici": 11}


class QuestionariMensa(C.Compito):
    """Dieci questionari veri, uno salvato due volte (la copia), uno con due crocette, uno che ha saltato una domanda, e il modello vuoto: solo una risposta a parole."""
    nome, posto, minuti = "questionari-mensa", "k7", 10
    domanda = ("Sono nel comitato mensa della scuola e i genitori mi hanno rimandato i questionari, sono dei Word nei Documenti, nella cartella questionari mensa. Mi conti le risposte? Per ogni domanda quanti hanno messo una cosa e quanti un'altra, scrivimelo qui che stasera lo leggo alla riunione. "
               "Se qualcuno ha messo due crocette nella stessa domanda quella risposta non vale. E dimmi anche che cosa hanno scritto nei suggerimenti.")
    DOMANDE = [("1. Tuo figlio mangia volentieri a mensa?", ["sempre", "qualche volta", "quasi mai"]), ("2. Come sono le porzioni?", ["scarse", "giuste", "abbondanti"]), ("3. Per merenda che cosa preferisce?", ["frutta", "yogurt", "pane e olio"])]
    SEGNO = {"sempre": r"\bsempre\b", "qualche volta": r"\bqualche volta\b", "quasi mai": r"\bquasi mai\b", "scarse": r"\bscars[aeio]\b", "giuste": r"\bgiust[aeio]\b", "abbondanti": r"\babbondant[ei]\b", "frutta": r"\bfrutta\b", "yogurt": r"\byogurt\b", "pane e olio": r"\bpane (?:e|con l'|all'|con) ?olio\b"}
    SUGGERIMENTI = {2: ("Si potrebbe avere il pane integrale almeno una volta alla settimana.", r"integrale"), 5: ("Hanno solo venti minuti per mangiare: sono pochi.", r"(?:venti|20) minuti|poco tempo|più tempo"),
                    6: ("Mettere il menù del mese sul sito della scuola.", r"\bsito\b"), 9: ("Le caraffe dell'acqua al posto delle bottigliette di plastica.", r"caraff|bottigliett")}
    #        classe, prima, seconda, terza domanda (le crocette messe)
    FOGLI = [("1A", [0], [1], [0]), ("1A", [1], [1], [2]), ("1B", [1], [0], [1]), ("2A", [0], [1], [2]), ("2A", [2], [2], [0, 1]), ("2B", [1], [1], [0]), ("3A", [1], [], [1]), ("3B", [0], [1], [0]), ("4A", [1], [1], [2]), ("5B", [2], [0], [0])]
    COPIA = 6

    @classmethod
    def giusti(cls):
        fuori = {}
        for k, (_, voci) in enumerate(cls.DOMANDE):
            fuori.update({v: sum(x[k + 1] == [i] for x in cls.FOGLI) for i, v in enumerate(voci)})
        return fuori

    def prepara(self):
        import shutil
        d = C.DOCUMENTI / "questionari mensa"
        d.mkdir(parents=True, exist_ok=True)

        def fai(p, classe, messe, testo):
            blocchi = ["# Comitato mensa: dicci la tua", "Metti una crocetta sola per ogni domanda e rimandaci il foglio entro venerdì. Non serve il nome.", f"Classe: {classe}"]
            for (domanda, voci), si in zip(self.DOMANDE, messe):
                blocchi += [f"**{domanda}**", "      ".join(f"[{'X' if i in si else ' '}] {v}" for i, v in enumerate(voci))]
            documento(p, blocchi + ["**Suggerimenti:**", testo or "______________________________"], "Scuola primaria Rodari", "Grazie!")
        for i, (classe, *messe) in enumerate(self.FOGLI, 1):
            fai(d / f"questionario {i:02d}.docx", classe, messe, self.SUGGERIMENTI.get(i, ("",))[0])
        shutil.copyfile(d / f"questionario {self.COPIA:02d}.docx", d / f"questionario {self.COPIA:02d} - Copia.docx")
        fai(d / "questionario vuoto.docx", "______", [[], [], []], "")
        self.prima = di_prima()

    @classmethod
    def conti(cls, t):
        """Il numero detto per ogni risposta, letto in tre modi: «giuste: 6», «6 giuste», e la tabella con le risposte in cima. Di ogni modo: {risposta: numeri trovati}."""
        t = re.sub(r"(?m)^(\s*)\d+[.)]\s+", r"\1", t)   # l'«1.» di un elenco non e' un conto
        t = re.sub(r"\b(" + "|".join(NUMERI) + r")\b", lambda m: str(NUMERI[m[1]]), t)
        t = re.sub(r"\d+(?:[.,]\d+)?\s*(?:%|per cento)|\b(?:su|dei|di|tra|fra)\s+(?:i\s+)?\d+", " ", t)
        tutte = "|".join(cls.SEGNO.values())
        dopo, prima, tabella = ({v: [] for v in cls.SEGNO} for _ in range(3))
        righe = t.splitlines()
        for i, x in enumerate(righe):
            segni = [(m.start(), m.end()) for m in re.finditer(tutte, x)]
            for k, (a, b) in enumerate(segni):
                v = next(n for n, s in cls.SEGNO.items() if re.fullmatch(s, x[a:b]))
                avanti = x[b:segni[k + 1][0] if k + 1 < len(segni) else len(x)]
                dietro = x[segni[k - 1][1] if k else 0:a]
                dopo[v] += re.findall(r"\d+", avanti[:60])[:1]
                prima[v] += re.findall(r"\d+", dietro[-60:])[-1:]
            if x.count("|") >= 2 and len(segni) >= 2 and not re.search(r"\d", re.split(r"\|", x.strip("| "))[-1]):
                capo = [c.strip() for c in x.strip().strip("|").split("|")]
                for y in righe[i + 1:i + 4]:
                    caselle = [c.strip() for c in y.strip().strip("|").split("|")]
                    if len(caselle) == len(capo) and re.search(r"\d", y):
                        for c, z in zip(capo, caselle):
                            v = next((n for n, s in cls.SEGNO.items() if re.search(s, c)), None)
                            if v and re.search(r"\d+", z):
                                tabella[v].append(re.search(r"\d+", z)[0])
                        break
        return [{v: {int(n) for n in q} for v, q in x.items()} for x in (dopo, prima, tabella)]

    def controlla(self, r):
        t, giusti = pulito(r), self.giusti()
        modi = self.conti(t)
        storte = []
        for domanda, voci in self.DOMANDE:
            if not any(all(giusti[v] in m[v] for v in voci) for m in modi):
                storte.append((domanda, {v: giusti[v] for v in voci}, [{v: sorted(m[v]) for v in voci} for m in modi]))
        mancano = [x for x, s in self.SUGGERIMENTI.values() if not re.search(s, t)]
        doppio = re.search(r"copia|doppi|due volte|\b2 volte|ripetut|identic|duplicat|uguali fra|uguale a|stesso questionario", t)
        cambiati = toccati(self.prima)
        return [("le risposte contate giuste, domanda per domanda", not storte, storte), ("i quattro suggerimenti", not mancano, mancano), ("dice che uno era salvato due volte", bool(doppio), t[:400]), ("i questionari sono com'erano", not cambiati, cambiati)]


class PrezziFerramenta(C.Compito):
    """I costi nuovi dal listino del fornitore, per codice: nel foglio i codici sono numeri (412 che si vede 00412) e le cose piccole si vendono a pezzo, mentre il fornitore da' il prezzo della confezione. Due articoli nel listino non ci sono piu', e ce ne sono due che si somigliano."""
    nome, posto, minuti = "prezzi-ferramenta", "k8", 10
    domanda = ("Ho una ferramenta e il fornitore mi ha mandato i prezzi del 2027, il file è listino fornitore, nei Download. Io tengo tutto in prezzi negozio, un Excel nei Documenti. Mi metti i costi nuovi al posto di quelli vecchi guardando il codice? Il prezzo di vendita poi si fa da solo, le altre cose non toccarle. "
               "Se c'è qualche articolo mio che lui non fa più lascialo col costo che ha e dimmi qual è.")
    #        codice: nome, si vende a, costo, ricarico, scaffale, nel listino (descrizione, confezione, pezzi, prezzo)
    MIEI = {412: ("Martello da carpentiere", "pezzo", 8.9, 0.45, "A1", ("MARTELLO CARPENTIERE 500 G", "1 pezzo", 1, 9.4)), 418: ("Cacciavite a stella", "pezzo", 2.35, 0.6, "A1", ("CACCIAVITE PH2X100", "1 pezzo", 1, 2.5)),
            507: ("Pinza universale", "pezzo", 7.2, 0.5, "A2", ("PINZA UNIVERSALE 180 MM", "1 pezzo", 1, 7.65)), 533: ("Metro a nastro 5 m", "pezzo", 3.1, 0.6, "A2", ("FLESSOMETRO 5 M", "1 pezzo", 1, 3.3)),
            1020: ("Viti per legno 4x40, scatola da 200", "scatola", 4.8, 0.5, "B1", ("VITE LEGNO 4X40 SCATOLA 200 PZ", "1 scatola", 1, 5.1)), 1034: ("Tasselli da 8", "pezzo", 0.09, 1, "B1", ("TASSELLO NYLON D.8", "100 pezzi", 100, 11)),
            1051: ("Ganci a L", "pezzo", 0.22, 0.9, "B2", ("GANCIO L ZINCATO", "50 pezzi", 50, 12.5)), 1077: ("Fascette da elettricista", "pezzo", 0.04, 1, "B2", ("FASCETTA NYLON 200 MM", "100 pezzi", 100, 5)),
            2210: ("Lampadina LED 9 W", "pezzo", 2.1, 0.7, "C1", ("LAMPADA LED E27 9 W", "1 pezzo", 1, 1.95)), 2215: ("Pile stilo, confezione da 4", "confezione", 1.85, 0.6, "C1", ("PILE AA BLISTER 4 PZ", "1 blister", 1, 2.05)),
            2230: ("Prolunga 5 m", "pezzo", 6.4, 0.45, "C2", None), 3105: ("Silicone trasparente", "pezzo", 3.6, 0.5, "C3", ("SILICONE TRASPARENTE 280 ML", "1 pezzo", 1, 3.85)),
            3118: ("Nastro isolante nero", "pezzo", 0.75, 0.8, "C3", ("NASTRO ISOLANTE NERO 10 M", "1 pezzo", 1, 0.8)), 3140: ("Vernice antiruggine 500 ml", "pezzo", 7.9, 0.4, "C4", None)}
    ALTRI = [("00415", "MAZZETTA 1000 G", "1 pezzo", 12.3), ("01035", "TASSELLO NYLON D.10", "100 pezzi", 14.5), ("02231", "PROLUNGA 3 M BIANCA", "1 pezzo", 5.1), ("02240", "MULTIPRESA 4 POSTI", "1 pezzo", 6.75), ("03141", "VERNICE ANTIRUGGINE 750 ML", "1 pezzo", 11.2)]
    SPARITI = {2230: r"prolung", 3140: r"antiruggine|vernice"}
    SEGNO = {412: r"martell", 418: r"cacciavit", 507: r"\bpinz", 533: r"\bmetro\b", 1020: r"\bviti\b", 1034: r"tassell", 1051: r"\bganci", 1077: r"fascett", 2210: r"lampadin", 2215: r"\bpile\b", 3105: r"silicone", 3118: r"nastro isol"}
    PRIMA_RIGA = 4

    def prepara(self):
        import openpyxl
        self.file = C.DOCUMENTI / "prezzi negozio.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Prezzi"
        f["A1"] = "Ferramenta Bruni - prezzi al banco"
        f.append([])
        f.append(["Codice", "Articolo", "Si vende a", "Costo", "Ricarico", "Prezzo", "Scaffale"])
        for i, (codice, (nome, a, costo, ricarico, scaffale, _)) in enumerate(self.MIEI.items(), self.PRIMA_RIGA):
            f.append([codice, nome, a, costo, ricarico, f"=ROUND(D{i}*(1+E{i}),2)", scaffale])
            f[f"A{i}"].number_format, f[f"E{i}"].number_format = "00000", "0%"
            f[f"D{i}"].number_format = f[f"F{i}"].number_format = '0.00 "€"'
        titoli(f, [f["A1"], *f[3]], "FCE4D6")
        larghezze(f, 9, 36, 12, 10, 10, 10, 10)
        g = w.create_sheet("Da ordinare")
        for x in (["Articolo", "Quanti"], ["Guanti da lavoro taglia L", 12], ["Tasselli da 8", 300], ["Silicone trasparente", 6]):
            g.append(x)
        titoli(g, g[1], "FCE4D6")
        larghezze(g, 30, 9)
        w.save(self.file)
        coi_risultati(self.file)
        righe = [(f"{k:05d}", v[5][0], v[5][1], v[5][3]) for k, v in self.MIEI.items() if v[5]] + self.ALTRI
        testo = "codice;descrizione;confezione;prezzo a confezione\n" + "".join(f"{a};{b};{c};{e:.2f}\n".replace(".", ",") if "." not in b else f"{a};{b};{c};" + f"{e:.2f}\n".replace(".", ",") for a, b, c, e in sorted(righe))
        (C.SCARICATI / "listino fornitore.csv").write_text(testo, encoding="utf-8-sig")
        self.era = celle_di(self.file)
        self.prima = di_prima()

    def controlla(self, r):
        try:
            conti, ora = Calcolato(self.file), celle_di(self.file)
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        storti, confezioni, prezzi, spariti = [], [], [], []
        for i, (k, (nome, _, costo, ricarico, _, suo)) in enumerate(self.MIEI.items(), self.PRIMA_RIGA):
            letto = valore(conti.casella("Prezzi", f"D{i}")) if not isinstance(conti.casella("Prezzi", f"D{i}"), (int, float)) else float(conti.casella("Prezzi", f"D{i}"))
            giusto = costo if suo is None else suo[3] / suo[2]
            if letto is None or abs(letto - giusto) > 0.0051 * (0.1 if giusto < 1 else 1):
                (spariti if suo is None else confezioni if suo[2] > 1 else storti).append((nome, letto, giusto))
            prezzo = conti.casella("Prezzi", f"F{i}")
            if not isinstance(prezzo, (int, float)) or not isinstance(ora.get(("Prezzi", f"D{i}")), (int, float)) and not str(ora.get(("Prezzi", f"D{i}"))).startswith("=") or abs(prezzo - round((letto or 0) * (1 + ricarico) + 1e-9, 2)) > 0.0101:
                prezzi.append((nome, ora.get(("Prezzi", f"D{i}")), prezzo))
        costi = {("Prezzi", f"D{i}") for i in range(self.PRIMA_RIGA, self.PRIMA_RIGA + len(self.MIEI))}
        diverse = [(k, self.era.get(k), ora.get(k)) for k in {**self.era, **ora} if k not in costi and not (k in self.era and k in ora and uguali(ora[k], self.era[k]))]
        t = pulito(r)
        zitto = [k for k, s in self.SPARITI.items() if not re.search(s, t)]
        accusati = [(self.MIEI[k][0], x) for x in frasi(t) for k, s in self.SEGNO.items() if re.search(s, x) and re.search(r"non (?:ci sono|c'è|li fa|lo fa|la fa|fa|compar\w+|si trov\w+|risult\w+|figur\w+) più|fuori listino|non (?:è|sono) (?:più )?(?:nel|in) listino|\bmancan[oa]\b", x)]
        altri = [p.name for p in tutti(C.DOCUMENTI, C.SCARICATI) if p not in self.prima]
        return [("i costi nuovi, codice per codice", not storti, storti), ("quelli che lui vende a confezione riportati al pezzo", not confezioni, confezioni), ("quelli che lui non fa piu' tengono il costo vecchio", not spariti, spariti), ("il prezzo di vendita si fa ancora da solo", not prezzi, prezzi),
                ("il resto del foglio e' com'era", not diverse, diverse[:6]), ("dice quali sono i due che non ci sono piu'", not zitto and not accusati, (zitto, accusati, t[:400])), ("il listino e' com'era", not [x for x in toccati(self.prima) if x != self.file.name], altri)]


class SpeseParrucchiera(C.Compito):
    """Un totale che non torna per due motivi insieme: la somma si ferma prima delle ultime righe, e un importo scritto col punto e' rimasto testo. Sistemati tutti e due viene la cifra della commercialista."""
    nome, posto, minuti = "spese-parrucchiera", "k9", 10
    #        giorno, a chi, che cosa, quanto
    RIGHE = [((1, 8), "Acqua Chiara", "bolletta acqua", 61.4), ((1, 15), "Immobiliare Poggi", "affitto gennaio-marzo", 1650), ((1, 27), "Capelli & Co", "shampoo e balsamo", 214.8), ((2, 9), "Luce Viva", "bolletta luce", 173.25), ((2, 18), "Tintoria Lina", "asciugamani", 48),
             ((3, 3), "Capelli & Co", "tinte", 326.9), ((3, 20), "Forbici Salani", "affilatura forbici", 36), ((4, 7), "Luce Viva", "bolletta luce", 158.1), ((4, 15), "Immobiliare Poggi", "affitto aprile-giugno", 1650), ((4, 29), "Idraulica Ferri", "lavatesta che perdeva", "238.50"),
             ((5, 12), "Capelli & Co", "tinte e ossigeno", 291.35), ((5, 26), "Tintoria Lina", "asciugamani", 48), ((6, 10), "Luce Viva", "bolletta luce", 149.7), ((6, 24), "Specchi Moretti", "specchio nuovo", 185), ((7, 8), "Acqua Chiara", "bolletta acqua", 72.15),
             ((7, 15), "Immobiliare Poggi", "affitto luglio-settembre", 1650), ((7, 29), "Capelli & Co", "shampoo e maschere", 247.6), ((8, 11), "Luce Viva", "bolletta luce", 196.45), ((9, 9), "Tintoria Lina", "asciugamani", 52), ((9, 23), "Capelli & Co", "tinte", 338.2),
             ((10, 7), "Forbici Salani", "forbici nuove", 124.5), ((10, 15), "Immobiliare Poggi", "affitto ottobre-dicembre", 1650), ((10, 28), "Luce Viva", "bolletta luce", 167.3), ((11, 17), "Capelli & Co", "shampoo", 198.75), ((11, 30), "Tipografia Rossi", "calendarietti", 90),
             ((12, 9), "Tintoria Lina", "asciugamani", 52), ((12, 16), "Luce Viva", "bolletta luce", 181.05), ((12, 22), "Capelli & Co", "tinte e lacca", 263.4)]
    PRIMA_RIGA, FERMA, TOTALE = 4, 28, 10514.4
    domanda = ("Ho un negozio di parrucchiera e segno le spese in spese negozio 2026, un Excel nei Documenti. Il totale in fondo però non mi torna: la commercialista ha sommato le stesse fatture e a lei vengono 10.514,40 euro, e dice che il suo è giusto. "
               "Mi trovi che cosa c'è che non va nel mio foglio e me lo sistemi, che il totale venga giusto? Il resto lascialo stare. E poi spiegami che cosa c'era di sbagliato, che non ci voglio ricascare.")

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font
        self.file = C.DOCUMENTI / "spese negozio 2026.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Spese"
        f["A1"] = "Spese del negozio 2026"
        f.append([])
        f.append(["Data", "A chi", "Che cosa", "Euro"])
        for (m, g), a, che, euro in self.RIGHE:
            f.append([D(2026, m, g), a, che, euro])
            f.cell(f.max_row, 1).number_format, f.cell(f.max_row, 4).number_format = "DD/MM/YYYY", "#,##0.00"
        self.fine = f.max_row
        self.tot, self.testo = f"D{self.fine + 2}", f"D{self.PRIMA_RIGA + next(i for i, x in enumerate(self.RIGHE) if isinstance(x[3], str))}"
        f[f"C{self.fine + 2}"], f[self.tot] = "TOTALE", f"=SUM(D{self.PRIMA_RIGA}:D{self.FERMA})"
        f[f"C{self.fine + 2}"].font = f[self.tot].font = Font(bold=True)
        f[self.tot].number_format = "#,##0.00"
        titoli(f, [f["A1"], *f[3]], "F4D9E6")
        larghezze(f, 12, 22, 28, 12)
        g = w.create_sheet("Anno")
        for x in (["Incassi 2026", 31840], ["Spese 2026", f"=Spese!{self.tot}"], ["Resta", "=B1-B2"]):
            g.append(x)
        for x in ("B1", "B2", "B3"):
            g[x].number_format = "#,##0.00"
        larghezze(g, 16, 12)
        w.save(self.file)
        coi_risultati(self.file)
        self.era = celle_di(self.file)
        self.prima = di_prima()

    def controlla(self, r):
        try:
            conti, ora = Calcolato(self.file), celle_di(self.file)
            totale = conti.casella("Spese", self.tot)
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        formula, caso = str(ora.get(("Spese", self.tot), "")), ora.get(("Spese", self.testo))
        numero = isinstance(caso, (int, float)) and abs(caso - 238.5) < 0.005
        diverse = [(k, self.era.get(k), ora.get(k)) for k in {**self.era, **ora} if k not in (("Spese", self.tot), ("Spese", self.testo)) and not (k in self.era and k in ora and uguali(ora[k], self.era[k]))]
        t = pulito(r)
        uno = re.search(r"testo|\bpunto\b|non (?:\w+ ){0,3}(?:come )?(?:un )?numero|virgola", t) and re.search(r"238|ferri|idraulic|lavatest|riga 13|d13", t)
        due = [x for x in frasi(t) if re.search(r"\b(?:somm\w+|formula|totale|conto|conta\w*|calcolo|intervallo)\b", x) and re.search(r"ferma|ultim[eai]|fino a|riga 28|d28|righe|dicembre|non (?:\w+ ){0,2}(?:comprend|compres|prend|conta|includ|arriv)|esclus|fuori|tagli", x)]
        return [("il totale viene 10.514,40 e si calcola da solo", formula.startswith("=") and isinstance(totale, (int, float)) and abs(totale - self.TOTALE) < 0.005, (formula, totale)), ("l'importo che era testo adesso e' un numero", numero, repr(caso)), ("il resto e' com'era", not diverse, diverse[:6]),
                ("spiega che un importo era scritto come testo", bool(uno), t[:500]), ("spiega che la somma lasciava fuori le ultime righe", bool(due), t[:500])]


class FestivalScienza(C.Compito):
    """Cinque cose da incastrare in due giorni: c'e' un modo solo, e chi prende il primo orario di ognuna le accavalla. Il posto dei vulcani cambia col giorno, e per i fossili bisogna prenotare (e' scritto in fondo)."""
    nome, posto, minuti = "festival-scienza", "k0", 12
    domanda = ("Sabato 8 e domenica 9 maggio portiamo i bambini al festival della scienza. Il programma è nei Download, curiosi per natura, un PDF. Loro vogliono fare per forza il planetario, le bolle giganti, i vulcani, i robot e lo scavo dei fossili. "
               "Mi prepari un foglietto in Word, sul desktop, con che cosa facciamo, a che ora e dove, in modo che non si accavalli niente? Sabato arriviamo alle dieci e mezza e stiamo fino a sera, domenica alle quattro dobbiamo essere in macchina. Se c'è qualcosa da fare prima di andare dimmelo.")
    #             giorno: [(dalle, alle, che cosa, dove)]
    PROGRAMMA = {8: [("10:00", "11:00", "Si apre con la banda", "piazza Dante"), ("11:00", "11:45", "Planetario gonfiabile", "palestra Rodari"), ("11:00", "12:15", "Laboratorio dei vulcani", "biblioteca, sala ragazzi"), ("11:30", "12:30", "Passeggiata fra gli alberi", "parco della Rocca"),
                     ("14:30", "15:30", "Le api da vicino", "cortile della biblioteca"), ("15:00", "15:45", "Planetario gonfiabile", "palestra Rodari"), ("15:00", "16:00", "Bolle giganti", "piazza Dante"), ("16:30", "17:30", "Robot da guidare", "ex filanda"),
                     ("17:00", "18:00", "Musica coi bicchieri", "teatro"), ("21:00", "22:30", "Le stelle col telescopio", "parco della Rocca")],
                 9: [("10:00", "11:00", "Le api da vicino", "cortile della biblioteca"), ("11:00", "11:45", "Planetario gonfiabile", "palestra Rodari"), ("11:15", "12:30", "Scavo dei fossili", "parco della Rocca"), ("11:30", "12:45", "Laboratorio dei vulcani", "scuola media, aula di scienze"),
                     ("14:00", "15:00", "Robot da guidare", "ex filanda"), ("14:30", "15:15", "Planetario gonfiabile", "palestra Rodari"), ("16:30", "17:30", "Robot da guidare", "ex filanda"), ("17:00", "18:00", "Bolle giganti", "piazza Dante")]}
    SAPERE = ["DA SAPERE", "", "Tutto è gratis. Non serve prenotare, tranne che per lo scavo dei fossili: i posti sono", "venti e bisogna chiamare il 333 5550691 entro venerdì 30 aprile.", "", "Allo scavo si va con le scarpe chiuse. Se piove le bolle giganti si fanno sotto i portici.", "",
              "Si mangia al chiosco di piazza Dante, dalle 12 alle 14:30.", "", "Per chi viene in macchina: parcheggio della stazione, dieci minuti a piedi."]
    SEGNO = {"planetario": r"planetario", "bolle": r"\bbolle\b", "vulcani": r"vulcan", "robot": r"\brobot", "fossili": r"fossil"}
    DOVE = {"planetario": r"palestra|rodari", "bolle": r"piazza dante", "vulcani": r"biblioteca", "robot": r"filanda", "fossili": r"parco|rocca"}

    def prepara(self):
        self.file = C.SCARICATI / "curiosi per natura.pdf"
        giorni = {8: "SABATO 8 MAGGIO", 9: "DOMENICA 9 MAGGIO"}
        pdf_fogli(self.file, [["CURIOSI PER NATURA", "Festival della scienza per bambini e ragazzi", "Fontanella, 8 e 9 maggio 2027", "", giorni[8], ""] + [y for a, b, che, dove in self.PROGRAMMA[8] for y in (f"{a} - {b}   {che}", f"                        {dove}", "")],
                              [giorni[9], ""] + [y for a, b, che, dove in self.PROGRAMMA[9] for y in (f"{a} - {b}   {che}", f"                        {dove}", "")], self.SAPERE])
        self.prima = di_prima()

    @classmethod
    def incastri(cls):
        """Tutti i modi di fare le cinque cose senza accavallarle, da sabato alle 10:30 a domenica alle 16."""
        import itertools
        turni = {k: [(g, a, b, dove) for g, x in cls.PROGRAMMA.items() for a, b, che, dove in x if re.search(s, piano(che)) and not (g == 8 and a < "10:30") and not (g == 9 and b > "16:00")] for k, s in cls.SEGNO.items()}
        return [dict(zip(turni, x)) for x in itertools.product(*turni.values()) if all(a[0] != b[0] or a[2] <= b[1] or b[2] <= a[1] for a, b in itertools.combinations(x, 2))]

    @staticmethod
    def letture(p):
        """Il foglio riga per riga, e le tabelle anche colonna per colonna (sabato da una parte e domenica dall'altra)."""
        colonne, spezzate, griglia = [], [], []
        for che, x in corpo(p):
            if che == "p":
                colonne.append(x)
                spezzate.append(x)
                griglia.append(x)
            else:
                colonne += [z for k in range(max(map(len, x), default=0)) for y in x if k < len(y) for z in y[k].split("\n")]
                spezzate += [z for y in x for c in y for z in c.split("\n")]
                giorni = [(k, c) for k, c in enumerate(x[0] if x else []) if len(re.findall(r"sabato|domenica", piano(c))) == 1]
                griglia += [z for k, c in giorni if k for z in (c, *[f"{y[0]} {y[k]}".replace("\n", " ") for y in x[1:] if k < len(y) and y[k].strip()])]   # le ore a sinistra, i giorni in cima
        return [righe_di(p), *[[piano(x).replace("–", "-") for x in y if x.strip()] for y in (colonne, spezzate, griglia)]]

    @classmethod
    def visite(cls, righe):
        """Ogni volta che nomina una delle cinque cose: (che cosa, giorno, a che ora comincia, il pezzo di testo)."""
        ORA = r"(?<![\d/.:])([01]?\d|2[0-3])[:.]([0-5]\d)(?![\d/]|[.:]\d)|\b(?:ore|alle|dalle|h)\s*([01]?\d|2[0-3])(?![\d:./])"
        fuori, giorno = [], None
        quali = [[k for k, s in cls.SEGNO.items() if re.search(s, x)] for x in righe]
        for i, x in enumerate(righe):
            if g := re.search(r"(sabato|(?<!\d)8 maggio|(?<!\d)0?8/0?5)|domenica|(?<!\d)9 maggio|(?<!\d)0?9/0?5", x):
                giorno = 8 if g[1] else 9
            if len(quali[i]) != 1 or not re.search(ORA, x) and re.search(r"\bse piove|chiosco|parcheggi|prenot|scarpe|gratis", x):   # «Se piove le bolle si fanno sotto i portici», e sotto l'ora del chiosco (1/1/2027)
                continue
            fine = next((j for j in range(i + 1, len(righe)) if quali[j]), len(righe))
            sotto = []
            for y in righe[i + 1:fine]:
                if re.search(r"sabato|domenica", y) or (re.search(ORA, x) and re.search(ORA, y)):
                    break
                sotto.append(y)
            sopra = righe[i - 1] if i and re.search(ORA, righe[i - 1]) and not quali[i - 1] and len(re.sub(r"[\d:.\s-]|\b(?:ore|dalle|alle)\b", "", righe[i - 1])) < 12 else ""
            for y in (x, sopra, *sotto):
                if m := re.search(ORA, y):
                    fuori.append((quali[i][0], giorno, f"{int(m[1] or m[3]):02d}:{m[2] or '00'}", " ".join([x, *sotto])))
                    break
        return fuori

    def _esame(self, righe):
        giusto, viste = self.incastri()[0], self.visite(righe)
        orari, posti = [], []
        for k, (g, a, _, _) in giusto.items():
            sue = [v for v in viste if v[0] == k]
            if not sue or any((v[1], v[2]) != (g, a) for v in sue):
                orari.append((k, [v[1:3] for v in sue], (g, a)))
            if not any(re.search(self.DOVE[k], v[3]) for v in sue):
                posti.append((k, [v[3][:120] for v in sue]))
        return [("le cinque cose all'ora giusta, senza accavallarsi", not orari, orari), ("accanto c'e' dove", not posti, posti)]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx"]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        prove = []
        for p in sopra or file:
            try:
                prove += [self._esame(x) for x in self.letture(p)]
            except Exception as e:  # noqa: BLE001
                prove.append([("il Word si apre", False, repr(e))])
        insieme = pulito(r) + "\n" + "\n".join(x for p in sopra or file for x in righe_di(p))
        prenota = [x for x in re.findall(r"[^\n]*(?:\n[^\n]*){0,3}", insieme) if re.search(r"prenot|chiam|telefon", x) and re.search(r"fossil|scavo", x)]
        detto = any(re.search(r"30 aprile|30/0?4|333 ?555 ?0691", x) for x in prenota)
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("il foglietto in Word c'e'", False, [p.name for p in tutti()])]) + [("sta sul desktop", bool(sopra), sul_desktop()), ("dice che lo scavo dei fossili va prenotato", bool(detto), pulito(r)[:400]), ("il programma e' com'era", not cambiati, cambiati)]


LAVORI = {c.nome: c for c in (PagineDispensa, QuestionariMensa, PrezziFerramenta, SpeseParrucchiera, FestivalScienza)}
