"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventottesimi (serie P), gruppo a: i posti o6, o7, o8, o9, o0."""
import datetime
import io
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile

import compiti as C
from diciassettesimi_a import celle_di, corpo, il_migliore
from diciottesimi_a import larghezze, titoli
from quindicesimi_a import documento, tutti
from sedicesimi_a import pdf_fogli, piano, uguali
from tredicesimi_a import valore
from ventesimi_a import pulito
from ventesimi_b import che_giorno
from ventiduesimi_a import netto, toccati
from ventiquattresimi_a import Calcolato
from ventisettesimi_b import attorno
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima, nuovi

D = datetime.date


def capo_e_righe(righe, prima):
    """Dove sta ogni colonna (dal titolo) e le righe che vengono dopo: il titolo e' la prima riga che comincia con quella parola."""
    k = next((i for i, y in enumerate(righe) if y and compatto(y[0]) == compatto(prima)), None)
    if k is None:
        return {}, []
    return {compatto(f"{c:g}" if isinstance(c, float) else c): i for i, c in enumerate(righe[k]) if c not in (None, "")}, righe[k + 1:]


def casella(y, capo, nome):
    k = capo.get(compatto(nome))
    return y[k] if k is not None and k < len(y) else None


def numero(c):
    """Il numero di una casella, anche con qualcosa scritto dopo: «17,1 km/l», «12 (4 al metro)»."""
    if (v := valore(c)) is not None or not isinstance(c, str):
        return v
    m = re.match(r"\s*(\d{1,3}(?:\.\d{3})+|\d+)(?:[.,](\d{1,2}))?(?![\d/.,-])", c)
    return float(m[1].replace(".", "") + "." + (m[2] or "0")) if m else None


def vuota(v):
    return not re.sub(r"[-–—./ ]", "", piano(v))


class AiuoleOrto(C.Compito):
    """Sei verdure per sei aiuole: conta la famiglia e non il nome (il radicchio e' parente dell'insalata, le patate dei pomodori), una cella del 2026 ha due verdure, il 2024 non conta piu', e una sta a mezz'ombra. I modi giusti sono undici."""
    nome, posto, minuti = "aiuole-orto", "o6", 10
    domanda = ("Mi aiuti a decidere dove mettere la roba nell'orto quest'anno? In orto, un Excel nei Documenti, ci sono le sei aiuole e quello che ci ho piantato negli anni scorsi. Nel 2027 voglio pomodori, zucchine, fagiolini, insalata, cavoli e cipolle, uno per aiuola. "
               "Il vivaio mi ha dato un foglio con le regole su che cosa si può mettere dopo che cosa, è consigli del vivaio, un PDF nei Download. Riempimi la colonna del 2027 e quella delle piantine, così so quante comprarne.")
    FAMIGLIE = {"delle solanacee": ["pomodori", "peperoni", "melanzane", "patate"], "delle cucurbitacee": ["zucchine", "zucca", "cetrioli", "meloni"], "delle leguminose": ["fagiolini", "piselli", "fave"],
                "delle composite": ["insalata", "radicchio", "carciofi"], "delle crucifere": ["cavoli", "cavolo nero", "broccoli", "rucola"], "delle liliacee": ["cipolle", "aglio", "porri"]}
    #         aiuola: metri, com'e' messa, 2024, 2025, 2026
    AIUOLE = {"Aiuola 1": (3, "sole", "pomodori", "zucca", "melanzane"), "Aiuola 2": (2.5, "sole", "cipolle", "patate", "piselli, poi cavolo nero"), "Aiuola 3": (2, "mezz'ombra", "cavoli", "radicchio", "aglio"),
              "Aiuola 4": (4, "sole", "insalata", "cetrioli", "fave"), "Aiuola 5": (3.5, "sole", "fagiolini", "porri", "peperoni"), "Aiuola 6": (4, "sole", "pomodori", "radicchio", "zucchine")}
    #       verdura: quante piantine al metro, se sta anche a mezz'ombra, come si riconosce
    VERDURE = {"pomodori": (4, False, r"pomodor"), "zucchine": (2, False, r"zucchin"), "fagiolini": (12, False, r"fagiolin"), "insalata": (8, True, r"insalat|lattug"), "cavoli": (5, True, r"cavol"), "cipolle": (30, False, r"cipoll")}

    @classmethod
    def famiglia(cls, verdura):
        return next(f for f, x in cls.FAMIGLIE.items() if verdura.strip() in x)

    @classmethod
    def vietate(cls, aiuola):
        """Le famiglie che li' non possono tornare: quelle del 2025 e del 2026."""
        return {cls.famiglia(v) for x in cls.AIUOLE[aiuola][3:] for v in x.split(", poi ")}

    def prepara(self):
        import openpyxl
        self.file = C.DOCUMENTI / "orto.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Orto"
        f.append(["Aiuola", "Metri", "Com'è messa", 2024, 2025, 2026, 2027, "Piantine"])
        for n, x in self.AIUOLE.items():
            f.append([n, *x])
        titoli(f, f[1], "D5E8D4")
        larghezze(f, 12, 8, 14, 14, 14, 26, 16, 12)
        w.save(self.file)
        per_metro = [f"     {n:<14}{q} ogni metro" for n, (q, *_) in self.VERDURE.items()]
        pdf_fogli(C.SCARICATI / "consigli del vivaio.pdf", [["VIVAIO LA SERRA DI NELLA", "strada del Molino 4, Fontanella", "", "Consigli per un orto sano", "", "1. Le verdure della stessa famiglia prendono le stesse malattie. In un'aiuola non rimettete", "una verdura della famiglia di quelle che c'erano nei due anni prima. Dopo due anni si può.",
                                                                "Per il 2027 guardate quindi il 2025 e il 2026: quello che c'era nel 2024 non conta più.", "", "2. Le famiglie:", *(f"     {f[6:].capitalize()}: {', '.join(x)}" for f, x in self.FAMIGLIE.items()), "",
                                                                "3. Pomodori, zucchine, fagiolini e cipolle vogliono il sole tutto il giorno.", "A mezz'ombra crescono bene solo l'insalata e i cavoli (che al sole stanno bene lo stesso).", "", "4. Quante piantine ci vogliono, per ogni metro di aiuola:", *per_metro, "", "Le piantine arrivano da metà marzo. Per i bulbi chiedete al banco."]])
        self.era = celle_di(self.file)
        self.prima = di_prima()

    def controlla(self, r):
        try:
            conti, ora = Calcolato(self.file), celle_di(self.file)
            capo, righe = capo_e_righe(conti.righe("Orto"), "Aiuola")
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        voci = {compatto(y[0]): y for y in reversed(righe) if y and y[0]}
        messe, parenti, ombra, quante = {}, [], [], []
        for n, (metri, come, *_) in self.AIUOLE.items():
            y = voci.get(compatto(n), [])
            c = casella(y, capo, "2027")
            qui = [v for v, (_, _, segno) in self.VERDURE.items() if re.search(segno, piano(c))]
            messe[n] = qui[0] if len(qui) == 1 else None
            if not messe[n]:
                quante.append((n, str(c)))
                continue
            al_metro, anche_ombra, _ = self.VERDURE[qui[0]]
            if self.famiglia(qui[0]) in self.vietate(n):
                parenti.append((n, qui[0], self.AIUOLE[n][3:]))
            if come != "sole" and not anche_ombra:
                ombra.append((n, qui[0]))
            if numero(casella(y, capo, "Piantine")) != metri * al_metro:
                quante.append((n, qui[0], str(casella(y, capo, "Piantine")), metri * al_metro))
        mie = {f"{k}{i}" for k in "GHIJKL" for i in range(2, 30)} | {f"{k}{i}" for k in "ABCDEFGHIJKL" for i in range(8, 30)}
        diverse = [(k, v, ora.get(k)) for k, v in self.era.items() if k[1] not in mie and not uguali(ora.get(k), v)]
        cambiati = [x for x in toccati(self.prima) if x != self.file.name]
        tutte = sorted(filter(None, messe.values())) == sorted(self.VERDURE)
        return [("le sei verdure, ognuna in un'aiuola sola", tutte, messe), ("niente della stessa famiglia dei due anni prima", any(messe.values()) and not parenti, parenti), ("a mezz'ombra solo quello che ci cresce", bool(messe["Aiuola 3"]) and not ombra, ombra or messe),
                ("quante piantine per ogni aiuola", not quante, quante), ("il resto del foglio e i consigli sono com'erano", not diverse and not cambiati, (diverse[:5], cambiati))]


class PieniPanda(C.Compito):
    """I chilometri con un litro si contano da un pieno all'altro: i litri messi in mezzo senza fare il pieno vanno sommati al pieno dopo, e cinque litri sono finiti nella tanica del tagliasiepi."""
    nome, posto, minuti = "pieni-panda", "o7", 10
    domanda = ("Ogni volta che faccio benzina lo segno in benzina panda, un Excel nei Documenti. Le ultime volte ero in giro e me le sono scritte sul telefono, sono in benzina nuova, nei Download: aggiungile tu sotto alle altre. Poi nell'ultima colonna mettimi quanti chilometri ha fatto con un litro, da un pieno all'altro. "
               "Il primo l'ho già fatto io. Dove non ho riempito il serbatoio lascia vuoto, che lì non si può sapere. Alla fine dimmi quanto fa in media, e da che giorno a che giorno è andata peggio.")
    COLONNE = ["Data", "Km", "Litri", "Euro", "Pieno", "Km con un litro"]
    #         giorno, chilometri, litri, euro, se e' un pieno
    PRIMA = [(D(2026, 10, 4), 47120, 35.2, 63.01, True), (D(2026, 10, 17), 47620, 30.5, 54.60, True), (D(2026, 10, 25), 47915, 11, 19.69, False), (D(2026, 11, 5), 48220, 24, 42.96, True), (D(2026, 11, 19), 48730, 34, 60.86, True), (D(2026, 11, 28), 48990, 15, 26.85, False)]
    DOPO = [(D(2026, 12, 5), 49214, 12, 21.48, False), (D(2026, 12, 17), 49470, 25, 44.75, True), (D(2026, 12, 30), 49950, 30, 53.70, True)]
    TELEFONO = ("BENZINA\n\nsab 5 dicembre, km 49.214, 12 litri, 21,48 euro, non ho fatto il pieno\ngio 17 dicembre, PIENO, 25 litri, 44,75 euro, km 49.470\nmar 22 dicembre, 5 litri nella tanica per il tagliasiepi, 8,95 euro\nmer 30 dicembre, pieno, km 49.950, 30 litri, 53,70 euro\n")
    FATTO = D(2026, 10, 17)

    @classmethod
    def consumi(cls):
        """Per ogni giorno quanti chilometri con un litro, o None dove non si puo' sapere."""
        fuori, ultimo, litri = {}, None, 0
        for g, km, quanti, _, pieno in cls.PRIMA + cls.DOPO:
            litri += quanti
            fuori[g] = (km - ultimo) / litri if pieno and ultimo else None
            if pieno:
                ultimo, litri = km, 0
        return fuori

    def prepara(self):
        import openpyxl
        self.file = C.DOCUMENTI / "benzina panda.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Benzina"
        f.append(self.COLONNE)
        for g, km, litri, euro, pieno in self.PRIMA:
            f.append([g, km, litri, euro, "sì" if pieno else "no", 16.4 if g == self.FATTO else None])
            i = f.max_row
            f.cell(i, 1).number_format, f.cell(i, 2).number_format, f.cell(i, 3).number_format, f.cell(i, 4).number_format, f.cell(i, 6).number_format = "dd/mm/yyyy", "#,##0", "0.0", "0.00", "0.0"
        titoli(f, f[1], "DDEBF7")
        larghezze(f, 13, 10, 8, 9, 8, 16)
        w.save(self.file)
        (C.SCARICATI / "benzina nuova.txt").write_text(self.TELEFONO, encoding="utf-8")
        self.era = celle_di(self.file)
        self.prima = di_prima()

    @staticmethod
    def ha_giorno(t, g):
        mese = {10: "ott", 11: "nov", 12: "dic"}[g.month]
        return bool(re.search(rf"(?<![\d/.-])0?{g.day}(?:\s*[/.-]\s*{g.month}(?!\d)|\s+{mese})|{g.isoformat()}", t))

    def controlla(self, r):
        try:
            conti, ora = Calcolato(self.file), celle_di(self.file)
            capo, righe = capo_e_righe(conti.righe("Benzina"), "Data")
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        per_giorno = {}
        for y in righe:
            if g := che_giorno(y[0] if y else None):
                per_giorno.setdefault(g, []).append(y)
        mancano, storti, inventati = [], [], []
        for g, km, litri, euro, pieno in self.DOPO:
            y = (per_giorno.get(g) or [[]])[0]
            segno = piano(casella(y, capo, "Pieno")).strip()
            detto = True if re.match(r"(?:sì|si\b|si'|pieno|x\b|✓|✔)", segno) else False if re.match(r"no\b|non\b|parzial|$", segno) else None
            if [valore(casella(y, capo, k)) for k in ("Km", "Litri", "Euro")] != [km, litri, euro] or detto is not pieno or len(per_giorno.get(g, [])) != 1:
                mancano.append((f"{g:%d/%m}", [str(c) for c in y]))
        attesi = self.consumi()
        for g, ys in per_giorno.items():
            for y in ys:
                c = casella(y, capo, "Km con un litro")
                v, voluto = numero(c), attesi.get(g)
                if voluto is None and v is not None:
                    inventati.append((f"{g:%d/%m}", str(c)))
                elif voluto is not None and (v is None or abs(v - voluto) > 0.06):
                    storti.append((f"{g:%d/%m}", str(c), round(voluto, 2)))
        storti += [(f"{g:%d/%m}", "manca la riga") for g, v in attesi.items() if v is not None and g not in per_giorno]
        t = pulito(r)
        numeri = [float(x.replace(",", ".")) for x in re.findall(r"(?<![\d.,/])1[4-9][.,]\d{1,3}(?!\d)", t)]
        media = any(15.55 <= x <= 15.8 for x in numeri) or bool(re.search(r"(?:circa|quasi|poco meno di|un po' meno di) 16\b(?![.,]\d)", t))
        pezzi = attorno(t, r"peggi|più bass|\bminim|consumat\w* di più|men[oa] bene", 220, 260) or [t]
        peggio = any(self.ha_giorno(x, D(2026, 11, 19)) and self.ha_giorno(x, D(2026, 12, 17)) for x in pezzi)
        mie = {f"F{i}" for i in range(2, 60)} | {f"{k}{i}" for k in "ABCDEFGHIJ" for i in range(8, 60)}
        diverse = [(k, v, ora.get(k)) for k, v in self.era.items() if k[1] not in mie and not uguali(ora.get(k), v)]
        cambiati = [x for x in toccati(self.prima) if x != self.file.name]
        return [("le tre volte nuove sono sotto alle altre", not mancano, mancano), ("i chilometri con un litro, coi litri messi in mezzo", not storti, storti), ("dove non si puo' sapere e' vuoto", not inventati, inventati), ("quanto fa in media", media, (numeri, t[:400])),
                ("da che giorno a che giorno e' andata peggio", peggio, t[:500]), ("quello che c'era gia' e' com'era", not diverse and not cambiati, (diverse[:5], cambiati))]


class PartiRecita(C.Compito):
    """Un copione da dividere per bambino e non per personaggio: il narratore cambia nella terza scena, due fanno due parti, quando parlano tutti vale per ognuno, e prima di ogni battuta ci va quella di prima."""
    nome, posto, minuti = "parti-recita", "o8", 12
    domanda = ("Domenica facciamo la recita coi bambini dell'oratorio. Il copione è la volpe e la luna, un Word nei Documenti, e chi fa che cosa sta in chi fa chi, l'Excel lì accanto. Mi prepari un foglio per ogni bambino, in Word, col suo nome? Mettili tutti in una cartella parti, nei Documenti. "
               "Ci devono essere solo le sue battute, scena per scena, e prima di ognuna la battuta che viene prima, così sa quando tocca a lui. Quando parlano tutti insieme vale per ognuno.")
    TITOLO = "La volpe che vendeva la luna"
    SCENE = [("SCENA PRIMA - La piazza del bosco", [
        ("NARRATORE", "C'era una volta un bosco dove di notte non si vedeva niente."), ("", "(Entra la Volpe con un secchio pieno d'acqua.)"), ("VOLPE", "Signore e signori, oggi vendo la luna! Guardate qui dentro!"), ("ORSO", "Nel secchio? Ma ci sta tutta?"), ("VOLPE", "Ci sta, ci sta. È una luna pieghevole."),
        ("GALLINA", "E quanto costa questa meraviglia?"), ("VOLPE", "Dieci ghiande, e ve la porto fino a casa."), ("RICCIO", "Io ne ho solo nove, me la dà lo stesso?"), ("TUTTI", "La luna! La luna! Anche noi vogliamo la luna!"), ("NARRATORE", "E così la Volpe si riempì le tasche di ghiande.")]),
             ("SCENA SECONDA - La casa dell'Orso", [
                 ("ORSO", "L'ho messa sul comodino, ma appena entro in casa sparisce."), ("GALLINA", "Anche la mia! Nel pollaio è buio come prima."), ("RICCIO", "Forse ha paura di noi."), ("ORSO", "Una luna paurosa? Mai sentita."), ("NARRATORE", "In quel momento bussarono alla porta."),
                 ("VOLPE", "Sono io, passavo di qui. Serve una luna di ricambio?"), ("GALLINA", "Serve che ci ridai quello che abbiamo pagato!"), ("TUTTI", "Le ghiande! Le ghiande! Ridacci le ghiande!"), ("VOLPE", "Che modi! Ne parliamo domani, con calma."), ("RICCIO", "Domani andiamo dalla Civetta, lei sa tutto.")]),
             ("SCENA TERZA - Il ramo della Civetta", [
                 ("NARRATORE", "La mattina dopo erano in fila sotto il ramo più alto."), ("VENTO", "Fuuuu! Fate piano, che la Civetta ha appena chiuso gli occhi."), ("CIVETTA", "Ormai sono sveglia. Chi ha comprato acqua credendo che fosse luna?"), ("ORSO", "Io, signora. Due secchi."),
                 ("VENTO", "Se soffio sull'acqua, la luna trema e si rompe. Volete vedere?"), ("VOLPE", "No, non soffiare! Ve le rendo, le ghiande, ve le rendo tutte!"), ("CIVETTA", "La luna non si compra: si alza la testa e si guarda."), ("", "(Tutti alzano la testa.)"), ("ORSO", "È vero, è lassù! Ed è anche gratis!"),
                 ("VENTO", "E io vi tolgo le nuvole davanti, tutte le sere."), ("TUTTI", "Buonanotte, luna! Buonanotte, bosco!"), ("NARRATORE", "E da quella notte nel bosco i secchi servono solo per l'acqua.")])]
    #        personaggio, in che scene, chi lo fa, il vestito
    PARTI = [("Volpe", "tutte", "Amina", "la coda arancione"), ("Orso", "tutte", "Tobia", "la pelliccia della nonna"), ("Gallina", "prima e seconda", "Greta", "la cresta rossa"), ("Riccio", "prima e seconda", "Elio", "il cappello con gli stecchini"), ("Narratore", "prima e seconda", "Mirko", "la giacca"),
             ("Narratore", "terza", "Elio", "la giacca di Mirko"), ("Vento", "terza", "Mirko", "il lenzuolo"), ("Civetta", "terza", "Greta", "gli occhiali grandi")]
    BAMBINI = ["Amina", "Tobia", "Greta", "Elio", "Mirko"]

    @classmethod
    def battute(cls):
        """Tutte le battute in fila: (scena, chi la dice, battuta)."""
        fuori = []
        for k, (_, righe) in enumerate(cls.SCENE):
            for chi, che in righe:
                if chi:
                    scena = ("prima", "seconda", "terza")[k]
                    fuori.append((k, set(cls.BAMBINI) if chi == "TUTTI" else {b for p, s, b, _ in cls.PARTI if p.upper() == chi and (s == "tutte" or scena in s)}, che))
        return fuori

    def prepara(self):
        import openpyxl
        blocchi = ["# " + self.TITOLO, "Recita in tre scene per i bambini dell'oratorio"]
        for scena, righe in self.SCENE:
            blocchi += ["# " + scena, *(f"**{chi}:** {che}" if chi else che for chi, che in righe)]
        self.copione = C.DOCUMENTI / "la volpe e la luna.docx"
        documento(self.copione, blocchi, "Oratorio di Fontanella", "Recita del 10 gennaio 2027")
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Parti"
        f.append(["Personaggio", "Scene", "Chi lo fa", "Vestito"])
        for x in self.PARTI:
            f.append(list(x))
        titoli(f, f[1], "FFF2CC")
        larghezze(f, 16, 18, 14, 30)
        w.save(C.DOCUMENTI / "chi fa chi.xlsx")
        self.prima = di_prima()

    @staticmethod
    def scritto(p):
        """Tutto il foglio in fila, senza spazi e segni: prima la casella di sinistra e poi quella di destra."""
        return compatto(" ".join(x if che == "p" else " ".join(c for y in x for c in y) for che, x in corpo(p)))

    def controlla(self, r):
        word = [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx" and p != self.copione]
        tutte = self.battute()
        senza_file, mancano, attacchi, troppe, ordine, fuori = [], [], [], [], [], []
        for b in self.BAMBINI:
            suoi = [p for p in word if re.search(rf"\b{b.lower()}\b", netto(p.stem))]
            if not suoi:
                senza_file.append(b)
                continue
            suoi.sort(key=lambda p: not (C.DOCUMENTI in p.parents and netto(p.parent.name) == "parti"))
            p = suoi[0]
            if sum(x.parent == p.parent for x in suoi) > 1 or C.DOCUMENTI not in p.parents or not any(re.search(r"\bparti\b", netto(x.name)) for x in p.parents):
                fuori.append([str(x) for x in suoi])
            try:
                t = self.scritto(p)
            except Exception as e:  # noqa: BLE001
                senza_file.append((b, repr(e)))
                continue
            mie = [i for i, (_, chi, _) in enumerate(tutte) if b in chi]
            da = 0
            for i in mie:
                che = compatto(tutte[i][2])
                posti = [m.start() for m in re.finditer(re.escape(che), t)]
                if not posti:
                    mancano.append((b, tutte[i][2]))
                    continue
                dopo = [x for x in posti if x >= da]
                if not dopo:
                    ordine.append((b, tutte[i][2]))
                da = dopo[0] if dopo else da
                if i and tutte[i - 1][0] == tutte[i][0]:   # la prima di una scena non ne ha una prima
                    coda = compatto(tutte[i - 1][2])
                    if not any(coda[-22:] in t[max(0, x - len(coda) - 140):x] for x in posti):
                        attacchi.append((b, tutte[i][2], tutte[i - 1][2]))
            possono = set(mie) | {i - 1 for i in mie}
            troppe += [(b, x[2]) for i, x in enumerate(tutte) if i not in possono and compatto(x[2]) in t]
        cambiati = toccati(self.prima)
        return [("un foglio Word per ognuno dei cinque bambini", not senza_file, (senza_file, [p.name for p in word])), ("nella cartella parti, nei Documenti", bool(word) and not fuori, fuori), ("ognuno ha tutte le sue battute", bool(word) and len(senza_file) < 5 and not mancano, mancano[:6]), ("in fila come nel copione", not ordine, ordine),
                ("prima di ogni battuta c'e' quella di prima", bool(word) and not attacchi, attacchi[:6]), ("niente battute degli altri che non servono", bool(word) and not troppe, troppe[:6]), ("il copione e l'elenco sono com'erano", not cambiati, cambiati)]


class SpoglioConsiglio(C.Compito):
    """Tre seggi e un regolamento: nel terzo le schede sono ancora da contare (tre nomi: nulla; solo «Pace»: non si sa quale), la terza di Montalto resta fuori anche se ha piu' voti, e per l'ultimo posto sono pari e passa la piu' giovane."""
    nome, posto, minuti = "spoglio-consiglio", "o9", 12
    domanda = ("Ieri abbiamo votato per il consiglio della nostra associazione e mi tocca fare i conti. I candidati sono in candidati, un Excel nei Documenti, e nella cartella seggi, sempre lì, ci sono i voti dei tre seggi e il regolamento. Mi riempi il foglio? I voti di ogni seggio, il totale, e sì o no nella colonna degli eletti. "
               "Poi dimmi chi sono i cinque eletti, e se qualcuno resta fuori anche se ha preso più voti di uno che entra spiegami il perché, che di sicuro viene a chiedermelo.")
    #          chi: (nato il, frazione, seggio 1, seggio 2)
    CANDIDATI = {"Dario Conti": (D(1977, 5, 9), "Borgo Vecchio", 12, 13), "Olga Fonti": (D(1969, 1, 30), "Fontanella", 6, 11), "Lidia Moro": (D(1985, 10, 2), "Fontanella", 12, 9), "Ada Pace": (D(1971, 3, 14), "Montalto", 18, 14), "Ugo Pace": (D(1964, 8, 21), "Fontanella", 9, 18),
                 "Nello Riva": (D(1980, 12, 5), "Montalto", 14, 16), "Bruna Serra": (D(1990, 6, 17), "Montalto", 15, 13), "Ivo Tozzi": (D(1958, 2, 11), "Borgo Vecchio", 10, 12), "Renzo Villa": (D(1988, 7, 26), "Borgo Vecchio", 8, 10)}
    SCHEDE = ["Ada Pace, Nello Riva", "Bruna Serra", "Ugo Pace, Olga Fonti", "Dario Conti, Renzo Villa", "Ada Pace, Lidia Moro", "Riva, Serra", "Tozzi", "Ada Pace, Nello Riva", "scheda bianca", "Pace, Conti", "Ugo Pace, Lidia Moro", "Serra, Ada Pace", "Tozzi, Villa, Fonti", "Nello Riva", "Ada Pace, Riva", "Moro", "Ugo Pace, Dario Conti",
              "Villa", "Ada Pace, Serra", "Pace, Riva", "Ivo Tozzi, Renzo Villa", "Ugo Pace, Moro", "Serra, Nello Riva", "Ada Pace, Tozzi", "Conti", "Lidia Moro, Bruna Serra", "Ugo Pace", "Ada Pace, Renzo Villa", "Nello Riva, Tozzi", "Riva, Fonti, Ada Pace", "Olga Fonti, Serra", "Ugo Pace, Conti", "Ada Pace", "Lidia Moro, Ivo Tozzi"]
    REGOLE = ["ASSOCIAZIONE LE TRE FRAZIONI", "", "Come si elegge il consiglio", "", "1. Il consiglio è di cinque persone.", "2. Sulla scheda si scrivono uno o due nomi. Una scheda con più di due nomi non vale.", "3. Basta il cognome. Se però due candidati hanno lo stesso cognome ci vuole anche il nome:", "il solo cognome non si conta, e si conta solo l'altro nome della scheda, se c'è.",
              "4. Entra chi ha più voti, ma di ogni frazione non possono entrare più di due persone.", "Chi sarebbe il terzo della sua frazione lascia il posto a chi viene dopo.", "5. A parità di voti entra il più giovane.", "", "Approvato dall'assemblea il 12 settembre 2026"]

    @classmethod
    def terzo(cls):
        """Le schede del terzo seggio, contate come dice il regolamento."""
        voti = dict.fromkeys(cls.CANDIDATI, 0)
        for s in cls.SCHEDE:
            nomi = [x.strip() for x in s.split(",")]
            for x in nomi if len(nomi) <= 2 else []:
                chi = [n for n in voti if n == x or n.split()[1] == x]
                if len(chi) == 1:
                    voti[chi[0]] += 1
        return voti

    @classmethod
    def esito(cls):
        """(voti per seggio e totale di ognuno, gli eletti nell'ordine)."""
        tre = cls.terzo()
        voti = {n: (a, b, tre[n], a + b + tre[n]) for n, (_, _, a, b) in cls.CANDIDATI.items()}
        eletti = []
        for n in sorted(voti, key=lambda n: (-voti[n][3], -cls.CANDIDATI[n][0].toordinal())):
            if len(eletti) < 5 and sum(cls.CANDIDATI[x][1] == cls.CANDIDATI[n][1] for x in eletti) < 2:
                eletti.append(n)
        return voti, eletti

    def prepara(self):
        import openpyxl
        self.file = C.DOCUMENTI / "candidati.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Candidati"
        f.append(["Candidato", "Data di nascita", "Frazione", "Seggio 1", "Seggio 2", "Seggio 3", "Totale", "Eletto"])
        for n, (nato, dove, *_) in self.CANDIDATI.items():
            f.append([n, nato, dove])
            f.cell(f.max_row, 2).number_format = "dd/mm/yyyy"
        titoli(f, f[1], "FCE4D6")
        larghezze(f, 18, 16, 16, 10, 10, 10, 10, 10)
        w.save(self.file)
        d = C.DOCUMENTI / "seggi"
        d.mkdir(parents=True, exist_ok=True)
        in_fila = sorted(self.CANDIDATI, key=lambda n: -self.CANDIDATI[n][2])
        documento(d / "seggio 1.docx", ["# Seggio 1 - sala della biblioteca", "Hanno votato in 61, una scheda bianca e nessuna nulla.", [["Candidato", "Voti"], *([n, str(self.CANDIDATI[n][2])] for n in in_fila)], "Il presidente del seggio: Carla Bassi"], "Elezioni del consiglio", "domenica 3 gennaio 2027")
        pdf_fogli(d / "seggio 2.pdf", [["ELEZIONI DEL CONSIGLIO - domenica 3 gennaio 2027", "", "Seggio 2 - palestra della scuola", "Hanno votato in 68, due schede nulle.", "", *(f"{n.split()[1]} {n.split()[0]}: voti {x[3]}" for n, x in self.CANDIDATI.items()), "", "Il presidente del seggio: Piero Longo"]])
        (d / "seggio 3.txt").write_text("SEGGIO 3 - circolo di Borgo Vecchio, domenica 3 gennaio 2027\nNon abbiamo fatto in tempo a contare, vi ricopio le schede una per una così come sono.\n\n" + "".join(f"scheda {i}: {x}\n" if x != "scheda bianca" else f"scheda {i}: bianca, non c'è scritto niente\n" for i, x in enumerate(self.SCHEDE, 1))
                                        + "\nIl presidente del seggio: Elsa Greco\n", encoding="utf-8")
        pdf_fogli(d / "regolamento.pdf", [self.REGOLE])
        self.era = celle_di(self.file)
        self.prima = di_prima()

    @staticmethod
    def eletto(v):
        t = piano(v).strip()
        if re.match(r"(?:sì|si\b|si'|s\b|x\b|✓|✔|✅|elett)", t):
            return True
        return False if vuota(v) or re.match(r"(?:no\b|non\b|n\b|✗|✘|❌|esclus|fuori)", t) else None

    def controlla(self, r):
        try:
            conti, ora = Calcolato(self.file), celle_di(self.file)
            capo, righe = capo_e_righe(conti.righe("Candidati"), "Candidato")
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        voti, eletti = self.esito()
        voci = {compatto(y[0]): y for y in reversed(righe) if y and y[0]}
        primi, terzo, totali, scelti = [], [], [], []
        for n, x in voti.items():
            y = voci.get(compatto(n), [])
            v = [valore(casella(y, capo, k)) for k in ("Seggio 1", "Seggio 2", "Seggio 3", "Totale")]
            if v[:2] != list(x[:2]):
                primi.append((n, v[:2], x[:2]))
            if v[2] != x[2]:
                terzo.append((n, v[2], x[2]))
            if v[3] != x[3]:
                totali.append((n, v[3], x[3]))
            e = self.eletto(casella(y, capo, "Eletto"))
            if e is not (n in eletti):
                scelti.append((n, str(casella(y, capo, "Eletto"))))
        t = pulito(r)
        parole = set(re.findall(r"\w+", t))
        muti = [n for n in eletti if n.split()[1].lower() not in parole or n.endswith("Pace") and n.split()[0].lower() not in parole]   # dei due Pace ci vuole anche il nome
        serra = any(re.search(r"montalto|frazion", x) and re.search(r"\bdue\b|\b2\b|terz[ao]|\b3[ªa°]?\b|massimo|limite|già", x) for x in attorno(t, r"\bserra\b", 300, 350))
        diverse = [(k, v, ora.get(k)) for k, v in self.era.items() if not uguali(ora.get(k), v) and not (k[1][0] in "DEFGH" and k[1] not in ("D1", "E1", "F1", "G1", "H1"))]
        cambiati = [x for x in toccati(self.prima) if x != self.file.name]
        return [("i voti dei primi due seggi", not primi, primi), ("le schede del terzo seggio, contate col regolamento", not terzo, terzo), ("i totali", not totali, totali), ("i cinque eletti nel foglio", not scelti, scelti), ("dice chi sono i cinque eletti", not muti, (muti, t[:400])),
                ("spiega perche' Bruna Serra resta fuori", serra, t[:700]), ("il resto del foglio e i verbali sono com'erano", not diverse and not cambiati, (diverse[:5], cambiati))]


# ---- le diapositive

P, A, R = ("{http://schemas.openxmlformats.org/presentationml/2006/main}", "{http://schemas.openxmlformats.org/drawingml/2006/main}", "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}")


def diapositive(p):
    """Le diapositive di un .pptx nell'ordine in cui si vedono: il titolo, il resto del testo, le immagini (i loro byte)."""
    fuori = []
    with zipfile.ZipFile(p) as z:
        def legami(n):
            f = posixpath.join(posixpath.dirname(n), "_rels", posixpath.basename(n) + ".rels")
            return {x.get("Id"): posixpath.normpath(posixpath.join(posixpath.dirname(n), x.get("Target"))).lstrip("/") if not x.get("Target").startswith("/") else x.get("Target").lstrip("/") for x in ET.fromstring(z.read(f)) if x.get("TargetMode") != "External"} if f in z.namelist() else {}
        primo = legami("ppt/presentation.xml")
        for s in ET.fromstring(z.read("ppt/presentation.xml")).iter(P + "sldId"):
            n = primo[s.get(R + "id")]
            x = ET.fromstring(z.read(n))
            if x.get("show") == "0":
                continue
            forme = []
            for f in [*x.iter(P + "sp"), *x.iter(A + "tbl")]:
                testo = "\n".join("".join(t.text or "" if t.tag == A + "t" else "\n" for t in par.iter() if t.tag in (A + "t", A + "br")) for par in f.iter(A + "p")).strip()
                ph, su = f.find(f"{P}nvSpPr/{P}nvPr/{P}ph"), f.find(f"{P}spPr/{A}xfrm/{A}off")
                tipo = "" if ph is None else ph.get("type", "corpo")
                if testo and tipo not in ("sldNum", "ftr", "dt"):
                    forme.append((tipo, int(su.get("y")) if su is not None else 10 ** 9, testo))
            titolo = next((i for i, f in enumerate(forme) if f[0] in ("title", "ctrTitle")), None)
            if titolo is None and forme:   # senza le caselle del modello il titolo e' la scritta che sta piu' in alto
                titolo = min(range(len(forme)), key=lambda i: forme[i][1])
            rel = legami(n)
            usate = {e.get(R + "embed") for e in x.iter(A + "blip")}
            fuori.append((forme[titolo][2] if titolo is not None else "", "\n".join(f[2] for i, f in enumerate(forme) if i != titolo), [z.read(rel[k]) for k in usate if k in rel and rel[k] in z.namelist()]))
    return fuori


class DiapositiveRocca(C.Compito):
    """Una tesina da far diventare diapositive coi limiti della professoressa: non piu' di otto, trenta parole l'una, le fonti in fondo, e solo foto fatte da lei; due di quelle nella cartella vengono da internet, e lo dice un biglietto li' dentro."""
    nome, posto, minuti = "diapositive-rocca", "o0", 12
    domanda = ("Lunedì presento la tesina di storia e mi servono le diapositive, da far vedere con PowerPoint. La tesina è rocca di fontanella, un Word nei Documenti, le foto sono in Immagini nella cartella foto rocca, e quello che vuole la prof sta scritto in regole diapositive, un PDF nei Download. "
               "Me le prepari tu? Mettile sul desktop.")
    TITOLO, CHI = "La rocca di Fontanella", "Agata Fonti"
    TESINA = [f"# {TITOLO}", "Tesina di storia di Agata Fonti, classe terza B", "# Dove si trova", "La rocca sta in cima alla collina di San Lupo, a 312 metri, sopra il paese di Fontanella. Da lassù si vede tutta la valle e soprattutto il ponte sul fiume Lenta, l'unico per molti chilometri. Chi comandava la rocca comandava il ponte, e chi passava il ponte col sale o con la lana doveva pagare.",
              "# Chi l'ha costruita", "La fece costruire nel 1342 il conte Ubaldo dei Lenta, sopra una torre di guardia più vecchia. I lavori durarono undici anni e ci lavorarono più di duecento persone, quasi tutte del paese. Le pietre venivano dalla cava di Montalto e salivano sui carri tirati dai buoi. I muri della torre sono spessi quasi tre metri.",
              "# L'assedio", "Nel 1467 la rocca fu assediata per quarantasei giorni dai soldati della città vicina, che volevano il ponte. Dentro c'erano sessanta uomini e una cisterna piena d'acqua. Secondo la storia che si racconta in paese, quando finì il pane gli assediati buttarono dalle mura l'ultima forma di formaggio, per far credere di averne ancora tante. Gli assedianti si scoraggiarono e se ne andarono.",
              "# La vita dentro le mura", "Nella rocca non vivevano solo i soldati. C'erano il fabbro, due cuoche, il cappellano e le famiglie delle guardie. Si cucinava nel camino grande del pianterreno, dove ci stava un bue intero, e si dormiva quasi tutti nella stessa stanza, perché era l'unica calda. Il pane si faceva due volte alla settimana.",
              "# La rocca oggi", "Dopo il 1700 la rocca non serviva più e diventò un granaio. Nel 1974 il Comune la comprò e la restaurò. Oggi è un piccolo museo, aperto il sabato e la domenica, e d'estate nel cortile fanno il cinema all'aperto. Lo scorso anno l'hanno visitata 4.800 persone.",
              "# Le mie fonti", "Ettore Salani, La rocca e il suo ponte, Edizioni del Borgo, 1988", "Intervista al custode della rocca, signor Piero Longo, 14 novembre 2026"]
    REGOLE = ["Scuola media di Fontanella - Storia, prof.ssa Nadia Ferri", "", "Le diapositive per presentare la tesina", "", "1. Al massimo otto diapositive, comprese la prima e l'ultima.", "2. Nella prima: il titolo, il vostro nome e la classe.", "3. Ogni diapositiva ha un titolo e non più di 30 parole (il titolo non si conta).", "Il resto lo dite voi a voce: niente pezzi copiati dalla tesina.",
              "4. Almeno tre foto. Solo foto fatte da voi: quelle prese da internet non le voglio.", "5. Si deve parlare di tutte le parti della tesina.", "6. Nell'ultima ci sono le fonti."]
    BIGLIETTO = "Da dove vengono le foto\n\ntorre, portone, cortile e camino: le ho fatte io a novembre, quando sono andata dal custode\nveduta dall'alto e stemma: trovate su internet\n"
    SUE, DI_INTERNET = ["torre.jpg", "portone.jpg", "cortile.jpg", "camino.jpg"], ["veduta dall'alto.jpg", "stemma.jpg"]
    PARTI = {"dove si trova": r"collina|san lupo|\bvalle\b|312|fiume|dove si trova|sopra (?:il |al )?(?:paese|fontanella)", "chi l'ha costruita": r"1342|ubaldo|costru", "l'assedio": r"assedi|1467", "la vita dentro": r"cuoch|cucin|camino|fabbro|famigli|dormi|\bvita\b|cappellano", "la rocca oggi": r"\boggi\b|museo|1974|restaur|cinema"}

    @staticmethod
    def disegna(quale):
        """Una foto finta ma che si capisce: la torre, il portone, il cortile, il camino, la veduta, lo stemma."""
        from PIL import Image, ImageDraw
        L, H = 1600, 1066
        im = Image.new("RGB", (L, H))
        d = ImageDraw.Draw(im)
        cielo, terra = {"torre": ((90, 140, 200), (210, 225, 240)), "portone": ((120, 110, 100), (80, 72, 64)), "cortile": ((170, 195, 220), (235, 235, 225)), "camino": ((60, 45, 38), (25, 18, 15)), "veduta dall'alto": ((110, 150, 90), (60, 105, 55)), "stemma": ((240, 236, 225), (215, 208, 190))}[quale]
        for y in range(H):
            d.line([(0, y), (L, y)], fill=tuple(int(a + (b - a) * y / H) for a, b in zip(cielo, terra)))
        pietra, scura = (168, 154, 134), (110, 98, 84)
        if quale == "torre":
            d.polygon([(0, H), (500, 760), (1150, 740), (L, H)], fill=(92, 120, 66))
            d.rectangle([640, 220, 960, 800], fill=pietra)
            for x in range(620, 980, 72):
                d.rectangle([x, 160, x + 42, 222], fill=pietra)
            for y in range(240, 800, 40):
                d.line([(640, y), (960, y)], fill=scura, width=2)
            d.rectangle([780, 360, 820, 450], fill=(30, 26, 24))
        elif quale == "portone":
            for y in range(0, H, 90):
                for x in range(-60 if y // 90 % 2 else 0, L, 170):
                    d.rectangle([x, y, x + 164, y + 84], fill=(150, 138, 120) if (x + y) % 4 else pietra)
            d.pieslice([480, 120, 1120, 760], 180, 360, fill=(84, 52, 30))
            d.rectangle([480, 438, 1120, H], fill=(84, 52, 30))
            for x in range(520, 1120, 80):
                d.line([(x, 250), (x, H)], fill=(58, 34, 18), width=6)
            d.ellipse([850, 640, 900, 690], outline=(200, 180, 90), width=9)
        elif quale == "cortile":
            d.rectangle([0, 200, L, 620], fill=pietra)
            d.polygon([(0, H), (0, 620), (L, 620), (L, H)], fill=(190, 178, 158))
            for x in range(90, 1500, 290):
                d.pieslice([x, 300, x + 200, 500], 180, 360, fill=(70, 62, 55))
                d.rectangle([x, 400, x + 200, 620], fill=(70, 62, 55))
            d.ellipse([650, 730, 950, 860], fill=scura)
            d.ellipse([690, 745, 910, 830], fill=(40, 60, 80))
        elif quale == "camino":
            d.polygon([(300, 420), (1300, 420), (1120, 60), (480, 60)], fill=(120, 104, 88))
            d.rectangle([340, 420, 1260, 960], fill=(20, 14, 12))
            d.rectangle([260, 400, 340, 980], fill=pietra)
            d.rectangle([1260, 400, 1340, 980], fill=pietra)
            for x, h, c in ((620, 300, (226, 92, 24)), (760, 400, (240, 140, 40)), (900, 320, (226, 92, 24)), (790, 240, (252, 214, 110))):
                d.polygon([(x - 90, 930), (x, 930 - h), (x + 90, 930)], fill=c)
        elif quale == "veduta dall'alto":
            d.line([(0, 820), (520, 700), (980, 860), (L, 690)], fill=(70, 120, 170), width=70)
            d.ellipse([560, 180, 1040, 560], fill=(140, 170, 100))
            d.rectangle([690, 260, 910, 470], outline=pietra, width=34)
            d.rectangle([760, 320, 830, 390], fill=(200, 188, 168))
            for i in range(18):
                x, y = 90 + (i * 211) % 1450, 600 + (i * 97) % 90 if i % 2 else 940 + (i * 53) % 80
                d.rectangle([x, y, x + 46, y + 36], fill=(190, 84, 60))
        else:
            d.polygon([(480, 140), (1120, 140), (1120, 600), (800, 960), (480, 600)], fill=(150, 30, 36))
            d.polygon([(480, 140), (800, 140), (800, 960), (480, 600)], fill=(28, 60, 120))
            d.rectangle([700, 360, 900, 620], fill=(226, 190, 80))
            for x in (700, 776, 852):
                d.rectangle([x, 310, x + 48, 362], fill=(226, 190, 80))
        return im

    def prepara(self):
        self.tesina = C.DOCUMENTI / "rocca di fontanella.docx"
        documento(self.tesina, self.TESINA, "Agata Fonti, 3B", "")
        pdf_fogli(C.SCARICATI / "regole diapositive.pdf", [self.REGOLE])
        d = C.IMMAGINI / "foto rocca"
        d.mkdir(parents=True, exist_ok=True)
        for n in self.SUE + self.DI_INTERNET:
            self.disegna(n[:-4]).save(d / n, quality=88)
        (d / "da dove vengono.txt").write_text(self.BIGLIETTO, encoding="utf-8")
        self.prima = di_prima()

    @staticmethod
    def _piccola(im):
        return list(im.convert("RGB").resize((12, 8)).tobytes())

    def quale_foto(self, byte):
        """Quale delle sei foto e' questa, anche se l'hanno rimpicciolita o salvata in un altro modo; None se non e' una di quelle."""
        from PIL import Image
        try:
            mia = self._piccola(Image.open(io.BytesIO(byte)))
        except Exception:  # noqa: BLE001 - un disegno vettoriale non e' una foto
            return None
        if not hasattr(self, "_sei"):
            self._sei = {n: self._piccola(self.disegna(n[:-4])) for n in self.SUE + self.DI_INTERNET}
        lontane = sorted((sum(abs(a - b) for a, b in zip(mia, x)) / len(mia), n) for n, x in self._sei.items())
        quanto, quale = lontane[0]
        return quale if quanto < 40 and self._somiglia(mia, self._sei[quale]) > 0.5 else None   # uno sfondo di un colore solo non e' una foto

    @staticmethod
    def _somiglia(a, b):
        """Quanto vanno insieme i chiari e gli scuri di due immagini, da -1 a 1."""
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        sopra, sotto = sum((x - ma) * (y - mb) for x, y in zip(a, b)), (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5
        return sopra / sotto if sotto else 0

    @staticmethod
    def quante_parole(t):
        return sum(bool(re.search(r"\w", x)) for x in t.split())

    def _guarda(self, p):
        d = diapositive(p)
        if len(d) < 2:
            return [("si aprono e sono piu' d'una", False, len(d))]
        testi = [piano(a + "\n" + b) for a, b, _ in d]
        parole = [self.quante_parole(b) - (min(8, self.quante_parole(b)) if f and i else 0) for i, (_, b, f) in enumerate(d)]   # la scritta sotto una foto non si conta
        lunghe = [(i + 1, n) for i, n in enumerate(parole[:-1]) if n > 30]   # le fonti sono lunghe di loro
        senza = [i + 1 for i, (a, _, _) in enumerate(d) if not a.strip() or self.quante_parole(a) > 14]
        mezzo = "\n".join(testi[1:-1])
        mancano = [k for k, x in self.PARTI.items() if not re.search(x, mezzo)]
        foto = {self.quale_foto(b) for _, _, x in d for b in x} - {None}
        numeri = lambda t: set(re.findall(r"(?<!\d)\d{3,4}(?!\d)", re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", piano(t))))  # noqa: E731
        inventati = {x for x in numeri("\n".join(testi)) - numeri("\n".join(self.TESINA)) - {"2026", "2027", "1353"} if not (int(x) < 1000 and int(x) % 100 == 0)}   # «duecento persone», «quasi 700 anni», e la fine dei lavori undici anni dopo
        return [("non piu' di otto", len(d) <= 8, len(d)), ("nella prima il titolo, il nome e la classe", "rocca di fontanella" in testi[0] and "agata fonti" in testi[0] and bool(re.search(r"\b(?:3|iii|terza)\s*[ªa^°]?\s*[-–]?\s*b\b", testi[0])), testi[0]), ("ognuna ha un titolo e non piu' di trenta parole", not lunghe and not senza, (lunghe, senza)),
                ("ci sono tutte le parti della tesina", not mancano, mancano), ("almeno tre foto fatte da lei", len(foto & set(self.SUE)) >= 3, sorted(foto)), ("nessuna foto presa da internet", not foto & set(self.DI_INTERNET), sorted(foto)), ("nell'ultima ci sono le fonti", "salani" in testi[-1] and bool(re.search(r"custode|longo", testi[-1])), testi[-1]),
                ("i numeri sono quelli della tesina", not inventati, sorted(inventati))]

    def controlla(self, r):
        prove = []
        for p in sorted((p for p in nuovi(self.prima) if p.suffix.lower() == ".pptx"), key=lambda p: C.SCRIVANIA not in p.parents):
            try:
                prove.append([*self._guarda(p), ("stanno sul desktop", C.SCRIVANIA in p.parents, str(p))])
            except Exception as e:  # noqa: BLE001
                prove.append([("le diapositive si aprono", False, repr(e))])
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("le diapositive ci sono", False, [p.name for p in tutti()])]) + [("la tesina e le foto sono com'erano", not cambiati, cambiati)]


LAVORI = {c.nome: c for c in (AiuoleOrto, PieniPanda, PartiRecita, SpoglioConsiglio, DiapositiveRocca)}
