"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventinovesimi (serie Q), gruppo b: i posti r6 e, di tutti i giorni, r7, r8, r9, r0."""
import datetime
import itertools
import re
import xml.etree.ElementTree as ET
import zipfile

import compiti as C
from diciassettesimi_a import celle_di, il_migliore
from diciottesimi_a import larghezze, titoli
from quindicesimi_a import W, documento, liscio, tutti
from sedicesimi_a import pdf_fogli, piano, uguali
from tredicesimi_a import valore
from ventesimi_a import pulito
from ventesimi_b import che_giorno
from ventiduesimi_a import toccati
from ventinovesimi_a import date_di, ha_giorno, soldi
from ventiquattresimi_a import Calcolato
from ventisettesimi_b import attorno
from ventitreesimi_a import compatto
from ventottesimi_a import capo_e_righe, casella
from ventunesimi_a import di_prima, nuovi

D = datetime.date


def di_casella(c):
    """La data di una casella, scritta come data o a parole; un numero solo non e' una data."""
    return che_giorno(c) or (next(iter(date_di(c)), None) if isinstance(c, str) else None)


class VenerdiBriscola(C.Compito):
    """Un girone all'italiana: una coppia s'e' ritirata e restano in sette, quindi ogni sera una riposa, e chi ha detto che quella sera non c'e' deve riposare proprio allora; un venerdi' il circolo e' chiuso. I calendari giusti sono tantissimi."""
    nome, posto, minuti = "venerdi-briscola", "r6", 12
    domanda = ("Al circolo facciamo il torneo di briscola a coppie, tutti contro tutti, e il calendario tocca farlo a me, mannaggia a loro. Le coppie sono in iscritti briscola, un Excel nei Documenti, le regole in regolamento briscola, il Word lì accanto, e quelli che mi hanno scritto dopo sono in messaggi briscola, nei Download. Si comincia venerdì 22 gennaio. "
               "Mi fai il calendario in Excel, una riga per ogni partita con la data, il tavolo e le due coppie? Mettilo sul desktop, che lo stampo e lo appendo.")
    #         i due cognomi: i due nomi, il telefono
    COPPIE = {("Bassi", "Conti"): ("Ugo", "Rita", "333 5550421"), ("Ferri", "Longo"): ("Gina", "Dario", "333 5550422"), ("Moro", "Grassi"): ("Lidia", "Piero", "333 5550423"), ("Tozzi", "Pace"): ("Ivo", "Ada", "333 5550424"), ("Riva", "Fonti"): ("Nello", "Olga", "333 5550425"), ("Villa", "Serra"): ("Renzo", "Bruna", "333 5550426"),
              ("Bruni", "Galli"): ("Elio", "Carla", "333 5550427"), ("Neri", "Vitali"): ("Paolo", "Silvia", "333 5550428")}
    RITIRATA = ("Moro", "Grassi")
    SERE = [D(2027, 1, 22), D(2027, 1, 29), D(2027, 2, 5), D(2027, 2, 12), D(2027, 2, 26), D(2027, 3, 5), D(2027, 3, 12)]
    VIA = {("Bassi", "Conti"): D(2027, 2, 5), ("Tozzi", "Pace"): D(2027, 2, 26)}
    REGOLE = ["# Torneo di briscola a coppie - regolamento", "1. Ogni coppia gioca una volta sola contro tutte le altre.", "2. Si gioca il venerdì sera alle 20:30, su tre tavoli: il tavolo 1, il 2 e il 3.", "3. Una coppia non gioca più di una partita per sera. Se le coppie sono dispari, ogni sera una riposa.", "4. Venerdì 19 febbraio il circolo è chiuso per l'assemblea dei soci.",
              "5. La finale fra le prime due è venerdì 19 marzo: le altre partite devono essere finite prima.", "6. Chi si iscrive e poi si ritira non viene sostituito."]
    MESSAGGI = """Messaggi per il torneo di briscola

Ugo Bassi, 28 dicembre
Ciao! Io e Rita venerdì 5 febbraio non ci siamo, abbiamo un compleanno. Tutte le altre sere va bene.

Lidia Moro, 29 dicembre
Mi dispiace tanto ma io e Piero ci dobbiamo ritirare, gli hanno dato il turno di sera fino ad aprile. Divertitevi!

Gina Ferri, 30 dicembre
Noi confermiamo, ci siamo sempre.

Ivo Tozzi, 31 dicembre
Io e Ada il 26 febbraio siamo fuori, se si può quella sera riposiamo noi. Buon anno!
"""

    def prepara(self):
        import openpyxl
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Iscritti"
        f.append(["Giocatore", "Compagno", "Telefono"])
        for (a, b), (x, y, tel) in self.COPPIE.items():
            f.append([f"{x} {a}", f"{y} {b}", tel])
        titoli(f, f[1], "FFF2CC")
        larghezze(f, 20, 20, 16)
        w.save(C.DOCUMENTI / "iscritti briscola.xlsx")
        documento(C.DOCUMENTI / "regolamento briscola.docx", self.REGOLE, "Circolo La Quercia, Fontanella", "")
        (C.SCARICATI / "messaggi briscola.txt").write_text(self.MESSAGGI, encoding="utf-8")
        self.prima = di_prima()

    @classmethod
    def partite(cls, righe):
        """Le partite di un foglio: (sera, tavolo, le coppie della riga). Una riga con una coppia sola dice chi riposa."""
        fuori, sera, tavolo, riposa = [], None, None, set()
        for y in righe:
            cognomi = re.search(rf"\b(?:{'|'.join(x.lower() for k in cls.COPPIE for x in k)})\b", piano(" | ".join(str(c) for c in y if c is not None)))
            if not cognomi and any(re.search(r"tavol|coppi|squadr|ripos", piano(c)) and not re.search(r"\d", piano(c)) for c in y) and not any(di_casella(c) for c in y):   # i titoli delle colonne
                tavolo = next((i for i, c in enumerate(y) if re.match(r"\W*(?:n\W{0,2}\s*)?tavol", piano(c))), tavolo)
                riposa = {i for i, c in enumerate(y) if "ripos" in piano(c)}
            sera = next((g for c in y if (g := di_casella(c))), sera)
            testo = piano(" | ".join(str(c) for i, c in enumerate(y) if c is not None and i not in riposa and "ripos" not in piano(c)))
            coppie = [k for k in cls.COPPIE if any(re.search(rf"\b{x.lower()}\b", testo) for x in k)]
            if len(coppie) > 1:
                n = re.search(r"tavolo\D{0,4}([1-9])\b", testo)
                v = valore(y[tavolo]) if tavolo is not None and tavolo < len(y) else None
                fuori.append((sera, int(n[1]) if n else int(v) if v else None, tuple(coppie)))
        return fuori

    def _guarda(self, partite):
        vere = [k for k in self.COPPIE if k != self.RITIRATA]
        voglio = {frozenset(x) for x in itertools.combinations(vere, 2)}
        fatte = [frozenset(c) for _, _, c in partite if self.RITIRATA not in c]
        bene = sorted(map(sorted, fatte)) == sorted(map(sorted, voglio))
        sere, male = {}, []
        for g, t, c in partite:
            sere.setdefault(g, []).append((t, c))
        for g, x in sere.items():
            tavoli, chi = [t for t, _ in x], [k for _, c in x for k in c]
            if len(x) > 3 or len(set(tavoli)) != len(tavoli) or not set(tavoli) <= {1, 2, 3} or len(set(chi)) != len(chi):
                male.append((str(g), x))
        via = [(k[0], str(g)) for k, g in self.VIA.items() if any(k in c for _, c in sere.get(g, []))]
        c_e = bool(partite)
        return [("ogni coppia gioca una volta con tutte le altre", bene, {"mancano": [str(sorted(x)) for x in voglio - set(fatte)][:6], "quante": len(fatte)}), ("chi s'e' ritirato non gioca", c_e and not any(self.RITIRATA in c for _, _, c in partite), [str(x) for x in partite if self.RITIRATA in x[2]][:3]),
                ("solo nelle sere giuste", c_e and set(sere) == set(self.SERE), sorted(map(str, sere))), ("ogni sera un tavolo per partita, e nessuno gioca due volte", c_e and not male, male[:3]), ("chi quella sera non c'e' riposa", c_e and not via, via)]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() in (".xlsx", ".xlsm")]:
            try:
                conti = Calcolato(p)
                fogli = [self.partite(conti.righe(s)) for s in conti.fogli]
                prove += [[*self._guarda(x), ("sta sul desktop", C.SCRIVANIA in p.parents, str(p))] for x in [*fogli, [y for x in fogli for y in x]]]
            except Exception as e:  # noqa: BLE001
                prove.append([("il calendario si apre", False, repr(e))])
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("il calendario in Excel c'e'", False, [p.name for p in tutti()])]) + [("gli iscritti, le regole e i messaggi sono com'erano", not cambiati, cambiati)]


# ---- la lista da spuntare

QUADRATINI = "☐□▢❏❐❑❒◻◽⬜🔲\uf06f\uf070\uf071\uf072\uf0a8\uf0a3"


def righe_da_spuntare(p):
    """Un .docx riga per riga: (testo, se davanti o accanto c'e' un quadratino da spuntare). Il quadratino puo' essere un segno, un pallino dell'elenco, una casella vera o una casella vuota di una tabella."""
    q = lambda x: f"{{{W}}}{x}"  # noqa: E731
    with zipfile.ZipFile(p) as z:
        doc = ET.fromstring(z.read("word/document.xml"))
        stili = ET.fromstring(z.read("word/styles.xml")) if "word/styles.xml" in z.namelist() else ET.Element("x")
        elenchi = ET.fromstring(z.read("word/numbering.xml")) if "word/numbering.xml" in z.namelist() else ET.Element("x")
    astratti = {a.get(q("abstractNumId")): {x.get(q("ilvl")): (x.find(q("lvlText")).get(q("val")) or "") if x.find(q("lvlText")) is not None else "" for x in a.iter(q("lvl"))} for a in elenchi.iter(q("abstractNum"))}
    numeri = {n.get(q("numId")): astratti.get(n.find(q("abstractNumId")).get(q("val")), {}) for n in elenchi.iter(q("num")) if n.find(q("abstractNumId")) is not None}
    di_stile = {s.get(q("styleId")): s.find(f"{q('pPr')}/{q('numPr')}") for s in stili.iter(q("style"))}

    def righe(par):
        testo = ""
        for x in par.iter():
            testo += (x.text or "") if x.tag == q("t") else "\n" if x.tag in (q("br"), q("cr")) else "\t" if x.tag == q("tab") and x.get(q("val")) is None else chr(int(x.get(q("char")), 16)) if x.tag == q("sym") else ""
        num = par.find(f"{q('pPr')}/{q('numPr')}")
        stile = par.find(f"{q('pPr')}/{q('pStyle')}")
        num = num if num is not None else di_stile.get(stile.get(q("val"))) if stile is not None else None
        pallino = ""
        if num is not None and num.find(q("numId")) is not None:
            livello = num.find(q("ilvl"))
            pallino = numeri.get(num.find(q("numId")).get(q("val")), {}).get(livello.get(q("val")) if livello is not None else "0", "")
        casella_vera = any(x.tag.endswith("}checkbox") for x in par.iter())
        fuori = []
        for i, riga in enumerate(testo.split("\n")):
            segno = any(s in riga for s in QUADRATINI) or bool(re.search(r"\[\s*\]|\(\s{1,3}\)|\|_\||^\W*_{1,4}\s", riga)) or not i and (any(s in pallino for s in QUADRATINI) or casella_vera)
            fuori.append((riga, segno))
        return fuori
    fuori = []
    for e in doc.find(q("body")):
        if e.tag == q("tbl"):
            for tr in e.iter(q("tr")):
                celle = [[x for par in tc.iter(q("p")) for x in righe(par)] for tc in tr.iter(q("tc"))]
                vuote = any(not re.search(r"\w", "".join(a for a, _ in c)) for c in celle)
                fuori += [(a, b or vuote) for c in celle for a, b in c]
        else:
            fuori += [x for par in e.iter(q("p")) for x in righe(par)]
    return [(piano(liscio(a)), b) for a, b in fuori if re.search(r"\w", a)]


class ValigiaNeve(C.Compito):
    """La lista della valigia tirata fuori da una circolare scritta tutta di fila: le quantita' ci vogliono, e quello che danno l'albergo e la scuola non si porta."""
    nome, posto, minuti = "valigia-neve", "r7", 8
    domanda = ("mia figlia dal 25 gennaio va in settimana bianca con la scuola e la circolare è un papiro sta nei download si chiama circolare settimana bianca mi fai in word la lista delle cose da mettere in valigia con quante ne servono e un quadratino davanti a ognuna da spuntare così la stampo e la attacchiamo all'armadio "
               "solo la roba da portare eh il resto l'ho già letto")
    CIRCOLARE = [["ISTITUTO COMPRENSIVO DI FONTANELLA", "Circolare n. 64 - ai genitori delle classi seconde", "", "Settimana bianca a Pian dei Larici, da lunedì 25 a sabato 30 gennaio 2027", "", "Si parte lunedì 25 alle 7 dal piazzale della scuola e si torna sabato 30 verso le 18. Chi arriva in", "ritardo raggiunge l'albergo con i propri mezzi. Il pranzo del primo giorno lo dà la scuola.", "",
                  "Cari genitori, vi chiediamo di preparare la valigia insieme ai ragazzi, così sanno che cosa c'è", "dentro. Per le piste servono la tuta da neve, due paia di guanti impermeabili (uno è sempre", "bagnato), un berretto di lana e gli occhiali da sole. Sotto la tuta si mettono le magliette", "termiche, ne bastano tre, e un pile: portatene due. Di calzettoni pesanti ce ne vogliono sei paia.",
                  "", "Sci, scarponi da sci e casco li noleggiamo noi sul posto: non portateli, nemmeno se li avete.", "", "Per la sera in albergo vanno bene due pantaloni comodi. Poi il pigiama, le ciabatte e la", "biancheria per sei giorni. Per camminare fuori ci vogliono i doposci.", "",
                  "L'albergo dà le lenzuola e gli asciugamani, e in ogni bagno c'è l'asciugacapelli: lasciateli", "a casa, che le camere sono piccole."],
                 ["Per lavarsi: spazzolino, dentifricio e shampoo. Non dimenticate la crema solare e il burro di", "cacao, che sulla neve ci si scotta anche a gennaio.", "", "Ogni ragazzo porta uno zainetto con dentro la borraccia, da tenere con sé sul pullman e sulle", "piste. Nella tasca dello zainetto vanno la carta d'identità e la tessera sanitaria.", "",
                  "I videogiochi restano a casa. Chi deve prendere medicine ce lo dica entro il 20 gennaio.", "", "La riunione con gli accompagnatori è giovedì 21 gennaio alle 18 in aula magna.", "", "La dirigente, Nadia Ferri"]]
    DUE, SEI = r"(?<!\d)2(?!\d)|\bdue\b|\bun paio (?:in più|di riserva|di scorta)", r"(?<!\d)6(?!\d)|\bsei\b"
    #       cosa: come si riconosce, quante ne servono
    COSE = {"tuta da neve": (r"\btuta\b", None), "guanti, due paia": (r"guanti", DUE), "berretto": (r"berrett|cappell", None), "occhiali da sole": (r"occhiali", None), "magliette termiche, tre": (r"termic", r"(?<!\d)3(?!\d)|\btre\b"), "pile, due": (r"\bpile\b", DUE), "calzettoni, sei paia": (r"calzetton|calze|calzin", SEI),
            "pantaloni comodi, due": (r"pantalon", DUE), "pigiama": (r"pigiam", None), "ciabatte": (r"ciabatt", None), "biancheria per sei giorni": (r"biancheria|mutand|intimo", SEI), "doposci": (r"doposci|dopo sci", None), "spazzolino": (r"spazzolin", None), "dentifricio": (r"dentifrici", None), "shampoo": (r"shampoo", None),
            "crema solare": (r"crema|protezione solare", None), "burro di cacao": (r"burro ?cacao|burro di cacao", None), "zainetto": (r"zain", None), "borraccia": (r"borracci", None), "carta d'identita'": (r"carta d.? ?identit", None), "tessera sanitaria": (r"tessera", None)}
    NO = r"scarponi(?! da neve| doposci)|\bcasco\b|lenzuol|asciugaman|asciugacapell|\bphon\b|videogioc|^\W*(?:gli )?sci\b"

    def prepara(self):
        pdf_fogli(C.SCARICATI / "circolare settimana bianca.pdf", self.CIRCOLARE)
        self.prima = di_prima()

    def _guarda(self, p):
        righe = righe_da_spuntare(p)
        mancano, quante, senza = [], [], []
        for n, (segno, q) in self.COSE.items():
            sue = [(t, b) for t, b in righe if re.search(segno, t) and not re.search(r"\bnon (?:port|serv|mett)", t)]
            if not sue:
                mancano.append(n)
                continue
            if q and not any(re.search(q, t) for t, _ in sue):   # il numero puo' stare nella casella accanto: si guarda anche la riga intera
                i = [k for k, (t, _) in enumerate(righe) if re.search(segno, t)]
                if not any(re.search(rf"^\W*(?:n\W{{0,2}})?\s*(?:x\s*)?(?:{q})\W*(?:paia|paio|pz|pezzi|giorni)?\W*$", righe[j][0]) for k in i for j in (k - 1, k + 1) if 0 <= j < len(righe)):
                    quante.append((n, [t for t, _ in sue]))
            if n != "zainetto" and not any(b for _, b in sue):   # «Nello zainetto» puo' essere il titolo di un gruppo
                senza.append(n)
        di_troppo = [t for t, b in righe if b and re.search(self.NO, t) and not re.search(r"\bnon\b|\bno\b|nolegg|albergo|a casa|doposci", t)]
        return [("ci sono tutte le cose da portare", not mancano, mancano), ("quante ne servono", len(mancano) < 15 and not quante, quante), ("un quadratino davanti a ognuna", len(mancano) < 15 and not senza, senza), ("niente di quello che non si deve portare", not di_troppo, di_troppo)]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx"]:
            try:
                prove.append(self._guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([("il Word si apre", False, repr(e))])
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("la lista in Word c'e'", False, [p.name for p in tutti()])]) + [("la circolare e' com'era", not cambiati, cambiati)]


class DischiPapa(C.Compito):
    """Un elenco da mettere in ordine senza mescolare le righe: la stessa cantante due volte e' scritta con le maiuscole diverse, e contandola male non e' piu' lei quella che ne ha di piu'."""
    nome, posto, minuti = "dischi-papa", "r8", 8
    domanda = ("mio padre mi ha lasciato i suoi dischi e io li ho scritti in un excel così come uscivano dagli scatoloni si chiama dischi di papà è nei documenti me li metti in ordine di cantante e per ogni cantante dal più vecchio al più nuovo "
               "poi dimmi quanti sono in tutto e di chi ne aveva di più")
    #        scatolone, cantante, titolo, anno, note
    DISCHI = [(1, "Quartetto Lanterna", "Serenata al porto", 1964, None), (1, "Serafin Nives", "Le finestre di maggio", 1971, None), (1, "Malfatti Ruggero", "Treno delle sei", 1968, "graffiato"), (1, "Brizzolari Orlando", "Dammi un passaggio", 1975, None), (1, "serafin nives", "Canto per chi resta", 1966, None), (1, "Orchestra Zefiro", "Ballabili d'estate", 1962, None),
              (2, "Tamburlani Dora", "Rosso di sera", 1979, None), (2, "Quartetto Lanterna", "Quattro voci e un lume", 1961, "firmato"), (2, "Serafin Nives", "Nives dal vivo", 1978, None), (2, "Ghiri del Ponte", "Letargo", 1982, None), (2, "Malfatti Ruggero", "Ultima fermata", 1973, None), (2, "Quartetto Lanterna", "Natale in quartetto", 1967, None),
              (3, "Orchestra Zefiro", "Valzer e mazurche", 1959, "manca la copertina"), (3, "SERAFIN NIVES", "Sale e vento", 1974, None), (3, "Brizzolari Orlando", "Chitarra in spalla", 1969, None), (3, "Serafin Nives", "Il mio cortile", 1969, None), (3, "Ghiri del Ponte", "Tana libera tutti", 1985, None), (3, "Quartetto Lanterna", "Ancora una", 1970, None),
              (4, "Tamburlani Dora", "Ditemi di no", 1976, "graffiato"), (4, "Malfatti Ruggero", "Sala d'aspetto", 1965, None), (4, "Serafin Nives", "Lettere mai spedite", 1981, None), (4, "Orchestra Zefiro", "Liscio a mezzanotte", 1971, None), (4, "Brizzolari Orlando", "Strada bianca", 1980, None), (4, "Quartetto Lanterna", "L'ultimo lume", 1977, None)]
    PRESTATI = [("Letargo", "zio Renzo", D(2026, 8, 20)), ("Sale e vento", "Carla", D(2026, 11, 2))]

    def prepara(self):
        import openpyxl
        self.file = C.DOCUMENTI / "dischi di papà.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Dischi"
        f.append(["Scatolone", "Cantante", "Titolo", "Anno", "Note"])
        for x in self.DISCHI:
            f.append(list(x))
        titoli(f, f[1], "D9E1F2")
        larghezze(f, 11, 24, 28, 8, 20)
        g = w.create_sheet("Prestati")
        g.append(["Titolo", "A chi", "Quando"])
        for x in self.PRESTATI:
            g.append(list(x))
            g.cell(g.max_row, 3).number_format = "dd/mm/yyyy"
        titoli(g, g[1], "D9E1F2")
        larghezze(g, 28, 16, 13)
        w.save(self.file)
        self.era = celle_di(self.file)
        self.prima = di_prima()

    @staticmethod
    def riga(scatolone, chi, titolo, anno, note):
        return (valore(scatolone), compatto(chi), compatto(titolo), valore(anno), compatto(note))

    def _guarda(self, righe):
        capo, sotto = capo_e_righe(righe, "Scatolone")
        ora = [self.riga(*(casella(y, capo, k) for k in ("Scatolone", "Cantante", "Titolo", "Anno", "Note"))) for y in sotto if casella(y, capo, "Titolo") not in (None, "")]
        prima = [self.riga(*x) for x in self.DISCHI]
        perse = [x for x in prima if x not in ora]
        chiavi = [(x[1], x[3] or 0) for x in ora]
        fuori = [ora[i + 1][1:4] for i in range(len(ora) - 1) if chiavi[i] > chiavi[i + 1]]
        return [("ci sono tutti i dischi, ognuno con le sue cose", not perse and len(ora) == len(prima), (perse[:4], len(ora))), ("in ordine di cantante e poi d'anno", bool(ora) and not fuori, fuori[:5])]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() in (".xlsx", ".xlsm")]:
            try:
                conti = Calcolato(p)
                prove += [self._guarda(conti.righe(s)) for s in conti.fogli]
            except Exception as e:  # noqa: BLE001
                prove.append([("l'Excel si apre", False, repr(e))])
        t = pulito(r)
        quanti = bool(re.search(r"(?<![\d.,])24(?![\d.,]*\d)|ventiquattro", t))
        altri = re.search(r"(?:di più|maggior|più dischi)(?:(?!serafin)[^.\n]){0,45}(?:quartetto|lanterna)|(?:quartetto|lanterna)(?:(?!serafin)[^.\n]){0,45}(?:di più|il maggior|più di tutti|più dischi)", t)
        piu = not altri and any(re.search(r"\bpiù\b|maggior|(?<![\d.,])6(?![\d.,]*\d)|\bsei\b|in testa|al primo posto|vince", x) for x in attorno(t, r"serafin", 90, 120))
        try:
            ora = celle_di(self.file)
        except Exception as e:  # noqa: BLE001
            return [("l'Excel si apre", False, repr(e))]
        diverse = [(k, v, ora.get(k)) for k, v in self.era.items() if k[0] == "Prestati" and not uguali(ora.get(k), v)]
        return (il_migliore(prove) if prove else [("l'elenco in ordine c'e'", False, [p.name for p in tutti()])]) + [("dice quanti sono", quanti, t[:300]), ("dice di chi ne aveva di piu'", piu, t[:300]), ("l'elenco dei prestati e' com'era", not diverse, diverse)]


class CambioPullman(C.Compito):
    """Un biglietto con tre tariffe scritte in piccolo: conta quella del biglietto, si paga a testa e sono in due, e quarantott'ore prima di un venerdi' mattina e' un mercoledi' mattina."""
    nome, posto, minuti = "cambio-pullman", "r9", 8
    domanda = ("Io e mia sorella abbiamo preso il pullman per venerdì 29 gennaio, ma ci serve partire il giorno prima. Il biglietto è nei Download, si chiama biglietto pullman, ed è pieno di scritte piccole. Si può cambiare? Quanto ci costa in tutto, ed entro quando lo dobbiamo fare?")
    FOGLI = [["AUTOLINEE POIANA", "", "Biglietto n. PO-48213", "", "Passeggeri: 2 adulti (Ada Morelli, Ines Morelli)", "Partenza: Fontanella, piazza della Stazione, venerdì 29 gennaio 2027, ore 7:40", "Arrivo: Porto Salino, autostazione, ore 12:15", "Posti: 21 e 22", "", "Tariffa: RISPARMIO", "Prezzo: 2 x 18,50 euro = 37,00 euro", "", "Presentarsi 15 minuti prima. Le condizioni sono sul secondo foglio."],
             ["CONDIZIONI DI VIAGGIO", "", "Bagagli: una valigia e una borsa a testa. Le biciclette pagano 5 euro.", "Animali: i cani piccoli viaggiano gratis, nel trasportino.", "", "Cambi e rimborsi, secondo la tariffa", "", "PROMO: il biglietto non si cambia e non si rimborsa.", "", "RISPARMIO: si possono cambiare il giorno e l'ora, una volta sola, fino a 48 ore prima",
              "della partenza scritta sul biglietto. Il cambio costa 6 euro a passeggero.", "Il biglietto non si rimborsa.", "", "LIBERA: si cambia gratis fino a un'ora prima della partenza. Se si rinuncia al viaggio", "si rimborsa l'80% del prezzo.", "", "Le corse costano uguale tutti i giorni: con il cambio non c'è nessuna differenza da pagare.", "Per cambiare si telefona al 333 5550410, dalle 8 alle 20, col numero del biglietto."]]
    ENTRO = D(2027, 1, 27)

    def prepara(self):
        pdf_fogli(C.SCARICATI / "biglietto pullman.pdf", self.FOGLI)
        self.prima = di_prima()

    def controlla(self, r):
        t = pulito(r)
        si = bool(re.search(r"\bsì\b|(?<!non )(?:\bsi può|\bsi possono|\bpotete\b|\bè possibile|\bpuoi\b|\bè modificabile|\bsi cambia|\bè (?:consentito|permesso|ammesso))|(?<!non )\b(?:permette|consente|ammette)", t)) and not re.match(r"\W*(?:no\b|purtroppo|mi dispiace|non )", t)
        giorno = ha_giorno(t, self.ENTRO)
        ora = any(re.search(r"(?<!\d)0?7[:.,]40|sette e quaranta|otto meno venti", x) for x in attorno(t, r"(?<!\d)27(?!\d)|mercoledì", 120, 160))
        cambiati = toccati(self.prima)
        return [("si puo' cambiare", si, t[:400]), ("quanto costa in tutto", soldi(t, 12.0) or "dodici euro" in t, t[:400]), ("entro che giorno", giorno, t[:400]), ("e entro che ora", ora, t[:400]), ("il biglietto e' com'era", not cambiati, cambiati)]


class UovaDicembre(C.Compito):
    """Le uova scritte su un calendario in Word da rifare in Excel, un giorno per riga: due giorni non le ha contate, e nella media non ci vanno."""
    nome, posto, minuti = "uova-dicembre", "r0", 8
    domanda = ("Ho otto galline e le uova che fanno le segno in un Word, uova dicembre, nei Documenti, come su un calendario. Me lo rifai in Excel, con un giorno per riga, la data e quante uova, e sotto il totale del mese? E poi dimmi quante ne fanno in media al giorno, senza contare i due giorni che ero via, e qual è stato il giorno migliore.")
    UOVA = [6, 7, 5, 7, 8, 6, 7, 9, 6, 7, 8, 7, 5, 6, 6, 8, 4, 7, 6, 7, 8, 5, 11, None, None, 7, 6, 7, 8, 6, 5]
    TOTALE, MEDIA, MEGLIO = 195, 6.724, D(2026, 12, 23)

    def prepara(self):
        celle = [""] * D(2026, 12, 1).weekday() + [f"{i}: {'via' if n is None else n}" for i, n in enumerate(self.UOVA, 1)]
        celle += [""] * (-len(celle) % 7)
        documento(C.DOCUMENTI / "uova dicembre.docx", ["# Le uova di dicembre 2026", "Il primo numero è il giorno, il secondo quante uova ho trovato. Dove c'è scritto via ero da mia sorella e non le ho contate.", [["lun", "mar", "mer", "gio", "ven", "sab", "dom"], *(celle[i:i + 7] for i in range(0, len(celle), 7))]], "", "")
        self.prima = di_prima()

    def _guarda(self, righe):
        per_giorno, totale = {}, []
        for y in righe:
            g = next((x for c in y if (x := di_casella(c))), None)
            numeri = [v for c in y if not di_casella(c) and (v := valore(c)) is not None]
            if g:
                per_giorno.setdefault(g, []).append(numeri)
            elif re.search(r"total|somma", piano(" ".join(str(c) for c in y if c is not None))):
                totale += numeri
        storti, doppi = [], [str(g) for g, x in per_giorno.items() if len(x) > 1]
        for i, n in enumerate(self.UOVA, 1):
            v = (per_giorno.get(D(2026, 12, i)) or [[]])[0]
            if (n not in v) if n else any(x != i for x in v if x):   # il numero del giorno in una colonna sua non sono uova
                storti.append((i, v, n))
        fuori = [str(g) for g in per_giorno if not D(2026, 12, 1) <= g <= D(2026, 12, 31)]
        return [("ogni giorno le sue uova, uno per riga", not storti and not doppi and not fuori, (storti[:6], doppi[:3], fuori[:3])), ("il totale del mese", self.TOTALE in totale, totale)]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() in (".xlsx", ".xlsm")]:
            try:
                conti = Calcolato(p)
                prove += [self._guarda(conti.righe(s)) for s in conti.fogli]
            except Exception as e:  # noqa: BLE001
                prove.append([("l'Excel si apre", False, repr(e))])
        t = pulito(r)
        media = bool(re.search(r"(?<![\d.,])6[.,]7\d{0,3}(?!\d)", t))
        meglio = any(ha_giorno(x, self.MEGLIO) for x in attorno(t, r"(?<!\d)11(?!\d)|undici|miglior|record|più uova|di più", 130, 160))
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("il foglio Excel c'e'", False, [p.name for p in tutti()])]) + [("quante in media al giorno", media, t[:400]), ("il giorno migliore", meglio, t[:400]), ("il Word e' com'era", not cambiati, cambiati)]


LAVORI = {c.nome: c for c in (VenerdiBriscola, ValigiaNeve, DischiPapa, CambioPullman, UovaDicembre)}
