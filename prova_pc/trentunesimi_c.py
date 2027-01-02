"""Serie CHIUSA: chi corregge Jack non la legge. Serie trentunesimi (serie U), lavori SEMPLICI di tutti i giorni, gruppo c: i fogli Excel e CSV. I posti uk, ul, um, un, uo."""
import datetime
import io
import re
import zipfile

import compiti as C
from diciassettesimi_a import il_migliore
from diciottesimi_a import larghezze, titoli
from sedicesimi_a import piano, uguali
from tredicesimi_a import valore
from trentunesimi_a import MESI
from ventesimi_b import che_giorno
from ventiduesimi_a import toccati
from ventiquattresimi_a import Calcolato
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima, nuovi

D = datetime.date
EXCEL = (".xlsx", ".xlsm")
IN_BREVE = "|".join(m[:3] for m in MESI)


def scritta(c):
    """Una casella come la si legge: «3.0» e' «3», una data e' «03/03/2027»."""
    if isinstance(c, (datetime.datetime, datetime.date)):
        return f"{c:%d/%m/%Y}"
    return piano(f"{c:g}" if isinstance(c, float) else c).strip()


def fogli_di(p):
    """{foglio: righe} coi conti fatti."""
    conti = Calcolato(p)
    return {s: conti.righe(s) for s in conti.fogli}


def riga_di(righe, nome):
    """Le righe che hanno una casella con quel nome (e basta)."""
    return [y for y in righe if any(compatto(c) == compatto(nome) for c in y if isinstance(c, str))]


def vale(c, quanto):
    """La casella dice quel numero, scritto come numero o come testo."""
    v = valore(c if not isinstance(c, str) else re.sub(r"[-−]", "", c))
    return v is not None and abs(abs(v) - quanto) < 0.006


def resta(righe, tabella):
    """Le righe della tabella di prima che adesso non si ritrovano com'erano: ogni riga ha il suo nome nella prima casella."""
    fuori = []
    for x in tabella:
        if not any(all(any(uguali(c, v) for c in y) for v in x) for y in riga_di(righe, x[0])):
            fuori.append(x[0])
    return fuori


def esamina(prima, guarda, manca, tipi=EXCEL):
    """Il file riuscito meglio fra quelli nuovi o cambiati."""
    prove = []
    for p in nuovi(prima):
        if p.suffix.lower() in tipi:
            try:
                prove.append(guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([(f"{p.name} si apre", False, repr(e))])
    return il_migliore(prove) if prove else [(manca, False, [p.name for p in nuovi(prima)])]


# ---------------------------------------------------------------- uk

class MovimentiBanca(C.Compito):
    """Le uscite di ogni mese da un CSV della banca."""
    nome, posto, minuti = "movimenti-banca", "uk", 8
    domanda = "Nei Download c'è il file coi movimenti del conto che ho scaricato dalla banca. Mi fai un Excel con quanto ho speso ogni mese?"
    MOVIMENTI = [("01/09/2026", "Affitto", "-520,00"), ("04/09/2026", "Supermercato La Dispensa", "-86,40"), ("10/09/2026", "Stipendio", "1480,00"), ("15/09/2026", "Bolletta luce", "-71,20"), ("23/09/2026", "Farmacia", "-18,90"), ("28/09/2026", "Benzina", "-50,00"),
                 ("01/10/2026", "Affitto", "-520,00"), ("07/10/2026", "Supermercato La Dispensa", "-94,15"), ("10/10/2026", "Stipendio", "1480,00"), ("19/10/2026", "Dentista", "-120,00"), ("25/10/2026", "Trattoria", "-42,50"),
                 ("02/11/2026", "Affitto", "-520,00"), ("06/11/2026", "Supermercato La Dispensa", "-102,30"), ("10/11/2026", "Stipendio", "1480,00"), ("12/11/2026", "Bolletta gas", "-88,70"), ("18/11/2026", "Scarpe", "-64,90"), ("27/11/2026", "Benzina", "-45,00"),
                 ("01/12/2026", "Affitto", "-520,00"), ("05/12/2026", "Supermercato La Dispensa", "-131,80"), ("10/12/2026", "Stipendio", "1480,00"), ("14/12/2026", "Regali", "-156,00"), ("21/12/2026", "Libreria", "-37,40")]

    @classmethod
    def speso(cls):
        fuori = {}
        for g, _, v in cls.MOVIMENTI:
            if v[0] == "-":
                m = int(g[3:5])
                fuori[m] = round(fuori.get(m, 0) + float(v[1:].replace(",", ".")), 2)
        return fuori

    def prepara(self):
        (C.SCARICATI / "movimenti_conto.csv").write_text("Data;Descrizione;Importo\n" + "".join(";".join(x) + "\n" for x in self.MOVIMENTI), encoding="utf-8-sig", newline="\r\n")
        self.prima = di_prima()

    @staticmethod
    def che_mese(c, da_solo=False):
        """Il mese che dice una casella: «Settembre 2026», «09/2026», «2026-09», una data; un 9 da solo solo se la colonna e' quella dei mesi."""
        if g := che_giorno(c):
            return g.month
        t = scritta(c)
        if m := re.search(rf"\b({IN_BREVE})[a-z]*\b", t):
            return [x[:3] for x in MESI].index(m[1]) + 1
        if m := re.fullmatch(r"(?:2026[-/.](\d\d?)|(\d\d?)[-/.](?:20)?26)", t):
            return int(m[1] or m[2])
        return int(t) if da_solo and re.fullmatch(r"\d\d?", t) else None

    def _guarda(self, p):
        trovati = {}
        for righe in fogli_di(p).values():
            largo = max(map(len, righe), default=0)
            colonne = [[y[k] if k < len(y) else None for y in righe] for k in range(largo)]
            dei_mesi = {k for k, x in enumerate(colonne) if any(compatto(c) in ("mese", "mesi", "nmese") for c in x if isinstance(c, str))}
            for y in righe:
                for k, c in enumerate(y):
                    m = self.che_mese(c, k in dei_mesi) if c not in (None, "") else None
                    if m in self.speso() and any(vale(x, self.speso()[m]) for j, x in enumerate([*y, *colonne[k]]) if x is not None and x is not c):
                        trovati[m] = True
        mancano = [f"{MESI[m - 1]} {v:.2f}" for m, v in self.speso().items() if m not in trovati]
        return [("quanto ha speso in ognuno dei quattro mesi", not mancano, mancano)]

    def controlla(self, r):
        via = toccati(self.prima)
        return esamina(self.prima, self._guarda, "l'Excel c'e'") + [("il file della banca e' com'era", not via, via)]


# ---------------------------------------------------------------- ul

def rossiccio(c):
    """Un colore di openpyxl che a guardarlo e' rosso, anche chiaro."""
    from openpyxl.styles.colors import COLOR_INDEX
    if c is None:
        return False
    if c.type == "theme":
        return c.theme == 5
    t = c.rgb if c.type == "rgb" else COLOR_INDEX[c.indexed] if c.type == "indexed" and c.indexed < len(COLOR_INDEX) else None
    if not isinstance(t, str) or not re.fullmatch(r"[0-9A-Fa-f]{6,8}", t):
        return False
    r, g, b = (int(t[-6:][i:i + 2], 16) for i in (0, 2, 4))
    return r >= 140 and r - g >= 30 and r - b >= 30 and g - b <= 70   # giallo e arancione no


def rosse(p):
    """{(foglio, casella)} di quelle rosse: lo sfondo o la scritta, messi a mano o con una regola di Excel."""
    import openpyxl
    from openpyxl.formula.translate import Translator
    conti, fuori = Calcolato(p), set()
    for f in openpyxl.load_workbook(p).worksheets:
        for y in f.iter_rows():
            for c in y:
                if (getattr(c.fill, "fill_type", "") == "solid" and rossiccio(c.fill.fgColor)) or (c.value is not None and rossiccio(c.font.color)):
                    fuori.add((f.title, c.coordinate))
        for zona in f.conditional_formatting:
            for regola in zona.rules:
                d = regola.dxf
                if d is None or not (d.fill and (rossiccio(d.fill.bgColor) or rossiccio(d.fill.fgColor)) or d.font and rossiccio(d.font.color)):
                    continue
                for pezzo in zona.sqref.ranges:
                    prima = f.cell(pezzo.min_row, pezzo.min_col).coordinate
                    for riga, colonna in pezzo.cells:
                        if riga > f.max_row or colonna > f.max_column:
                            continue
                        c = f.cell(riga, colonna)
                        try:
                            if regola.type == "containsText" and regola.text:
                                si = regola.text.lower() in str(c.value or "").lower()
                            else:
                                formula = Translator("=" + regola.formula[0], origin=prima).translate_formula(c.coordinate)
                                segno = {"equal": "=", "notEqual": "<>"}.get(regola.operator) if regola.type == "cellIs" else None
                                si = bool(conti._calcola(f"={c.coordinate}{segno}({formula[1:]})" if segno else formula, f.title, 0))
                        except Exception:  # noqa: BLE001 - una regola che non si sa leggere non colora niente
                            si = False
                        if si:
                            fuori.add((f.title, c.coordinate))
    return fuori


class QuoteCalcetto(C.Compito):
    """Chi non ha pagato va in rosso."""
    nome, posto, minuti = "quote-calcetto", "ul", 8
    domanda = "Nei Documenti ho il foglio con le quote del calcetto. Mi colori di rosso quelli che non hanno ancora pagato?"
    GENTE = [("Dino Alberti", "333 555 0101", 45, "sì"), ("Saverio Bosco", "333 555 0102", 45, "no"), ("Tito Carli", "333 555 0103", 45, "sì"), ("Gino Donati", "333 555 0104", 45, "sì"), ("Yuri Fabbri", "333 555 0105", 45, "no"), ("Loris Gatti", "333 555 0106", 45, "sì"),
             ("Omar Leone", "333 555 0107", 45, "no"), ("Nico Monti", "333 555 0108", 45, "sì"), ("Pino Orsini", "333 555 0109", 45, "sì"), ("Rocco Salvi", "333 555 0110", 45, "no"), ("Ezio Testa", "333 555 0111", 45, "sì"), ("Vito Zanetti", "333 555 0112", 45, "no")]

    def prepara(self):
        import openpyxl
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Quote"
        f.append(["Nome", "Telefono", "Quota", "Pagato"])
        for x in self.GENTE:
            f.append(list(x))
        titoli(f, f[1], "DDEBF7")
        larghezze(f, 20, 16, 9, 9)
        w.save(C.DOCUMENTI / "quote calcetto.xlsx")
        self.prima = di_prima()

    def _guarda(self, p):
        import openpyxl
        rosso, pagano, mancano, troppi = rosse(p), {x[0]: x[3] for x in self.GENTE}, [], []
        visti = {n: [] for n in pagano}
        for f in openpyxl.load_workbook(p).worksheets:
            for y in f.iter_rows():
                for n in pagano:
                    if any(compatto(c.value) == compatto(n) for c in y if isinstance(c.value, str)):
                        visti[n].append(any((f.title, c.coordinate) in rosso for c in y))
        for n, v in visti.items():
            if pagano[n] == "no" and not any(v):
                mancano.append(n)
            if pagano[n] == "sì" and any(v):
                troppi.append(n)
        perse = min((resta(righe, self.GENTE) for righe in fogli_di(p).values()), key=len)
        return [("chi non ha pagato e' rosso", not mancano, mancano), ("chi ha pagato non e' rosso", not troppi, troppi), ("l'elenco dice le stesse cose di prima", not perse, perse)]

    def controlla(self, r):
        return esamina(self.prima, self._guarda, "il foglio e' cambiato")


# ---------------------------------------------------------------- um

class ListinoNegozio(C.Compito):
    """Tutti i prezzi aumentati del dieci per cento."""
    nome, posto, minuti = "listino-negozio", "um", 8
    domanda = "Nel listino del negozio, è un Excel nei Documenti, aumentami tutti i prezzi del dieci per cento."
    MERCE = [("Candela piccola", "Casa", 4), ("Candela grande", "Casa", 12.5), ("Tazza a righe", "Cucina", 7.2), ("Teiera", "Cucina", 32), ("Tovaglietta", "Cucina", 3.5), ("Grembiule", "Cucina", 18), ("Cuscino", "Casa", 14.5), ("Coperta di lana", "Casa", 45), ("Cornice", "Casa", 9.9),
             ("Quaderno", "Carta", 2.2), ("Matita", "Carta", 1.5), ("Agenda", "Carta", 16), ("Biglietto d'auguri", "Carta", 2.5), ("Scatola di latta", "Cucina", 8.3)]

    def prepara(self):
        import openpyxl
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Listino"
        f.append(["Articolo", "Reparto", "Prezzo"])
        for x in self.MERCE:
            f.append(list(x))
            f.cell(f.max_row, 3).number_format = "0.00"
        titoli(f, f[1], "E2EFDA")
        larghezze(f, 22, 12, 10)
        w.save(C.DOCUMENTI / "listino.xlsx")
        self.prima = di_prima()

    def _guarda(self, p):
        prove = []
        for righe in fogli_di(p).values():
            storti, senza = [], []
            for n, reparto, prezzo in self.MERCE:
                sue = riga_di(righe, n)
                if not any(uguali(c, reparto) for y in sue for c in y):
                    senza.append(n)
                if not any(vale(c, round(prezzo * 1.1, 2)) for y in sue for c in y):
                    storti.append((n, [scritta(c) for y in sue for c in y if c is not None][:6], round(prezzo * 1.1, 2)))
            prove.append([("ogni prezzo e' aumentato del dieci per cento", not storti, storti[:5]), ("gli articoli ci sono ancora tutti", not senza, senza)])
        return il_migliore(prove)

    def controlla(self, r):
        return esamina(self.prima, self._guarda, "il listino e' cambiato")


# ---------------------------------------------------------------- un

class CompleanniClasse(C.Compito):
    """Un elenco detto a voce che diventa un foglio, in ordine."""
    nome, posto, minuti = "compleanni-classe", "un", 8
    domanda = ("Fammi un Excel coi compleanni dei bambini della classe, in ordine da gennaio a dicembre. Anita 3 marzo, Bruno 21 ottobre, Carla 15 gennaio, Davide 8 giugno, Elena 30 novembre, "
               "Fabio 12 febbraio, Gaia 26 aprile, Ivo 9 settembre.")
    seguito = "Sì, va bene così, fallo."
    BAMBINI = {"Carla": (15, 1), "Fabio": (12, 2), "Anita": (3, 3), "Gaia": (26, 4), "Davide": (8, 6), "Ivo": (9, 9), "Bruno": (21, 10), "Elena": (30, 11)}

    def prepara(self):
        self.prima = di_prima()

    @staticmethod
    def quando(y, capo):
        """(giorno, mese) di una riga: una data, «3 marzo», «03/03», o il giorno e il mese in due colonne."""
        for c in y:
            if g := che_giorno(c):
                return g.day, g.month
        t = " ".join(scritta(c) for c in y if c not in (None, ""))
        if m := re.search(rf"\b(\d\d?)[°º]?[ /-]+(?:di )?({IN_BREVE})[a-z]*\b", t):
            return int(m[1]), [x[:3] for x in MESI].index(m[2]) + 1
        if m := re.search(rf"\b({IN_BREVE})[a-z]*\W+(\d\d?)\b", t):
            return int(m[2]), [x[:3] for x in MESI].index(m[1]) + 1
        if m := re.search(r"\b(\d\d?)[/.-](\d\d?)\b", t):
            return int(m[1]), int(m[2])
        mese, numeri = re.search(rf"\b({IN_BREVE})[a-z]*\b", t), re.findall(r"\b\d\d?\b", t)
        if mese and len(numeri) == 1:
            return int(numeri[0]), [x[:3] for x in MESI].index(mese[1]) + 1
        due = [next((scritta(y[i]) for i, c in enumerate(capo) if i < len(y) and compatto(c) == x), "") for x in ("giorno", "mese")]
        return (int(due[0]), int(due[1])) if all(re.fullmatch(r"\d\d?", x) for x in due) else None

    def _guarda(self, p):
        prove = []
        for righe in fogli_di(p).values():
            posti, sbagliati = [], []
            capo = next((y for y in righe if any(compatto(c) == "giorno" for c in y)), [])
            for n, voluto in self.BAMBINI.items():
                sue = [i for i, y in enumerate(righe) if any(re.fullmatch(rf"(?:[\W\d]*){n.lower()}\W*", piano(c)) for c in y if isinstance(c, str))]
                if len(sue) != 1 or self.quando(righe[sue[0]], capo) != voluto:
                    sbagliati.append((n, [[scritta(c) for c in righe[i] if c is not None] for i in sue][:2]))
                posti += sue[:1]
            prove.append([("ci sono gli otto bambini, ognuno col suo giorno", not sbagliati, sbagliati), ("sono in ordine da gennaio a dicembre", len(posti) == 8 and posti == sorted(posti), posti)])
        return il_migliore(prove)

    def controlla(self, r):
        return esamina(self.prima, self._guarda, "l'Excel c'e'")


# ---------------------------------------------------------------- uo

class GraficoIncassi(C.Compito):
    """Un grafico semplice dentro al foglio."""
    nome, posto, minuti = "grafico-incassi", "uo", 8
    domanda = "Nei Documenti c'è l'Excel con gli incassi del bar. Ci aggiungi un grafico, mese per mese?"
    seguito = "Sì, va bene così, fallo."
    INCASSI = [4210, 3980, 4650, 5120, 5890, 7340, 8120, 8460, 6230, 5010, 4370, 5560]

    def prepara(self):
        import openpyxl
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Incassi"
        f.append(["Mese", "Incasso"])
        for m, v in zip(MESI, self.INCASSI):
            f.append([m.capitalize(), v])
            f.cell(f.max_row, 2).number_format = "#,##0"
        titoli(f, f[1], "FFF2CC")
        larghezze(f, 14, 12)
        w.save(C.DOCUMENTI / "incassi bar 2026.xlsx")
        self.prima = di_prima()

    @staticmethod
    def serie(p):
        """I numeri disegnati da ogni grafico del file (una lista per ogni serie), e quante immagini vere ci sono dentro."""
        from PIL import Image
        conti, grafici, immagini = Calcolato(p), [], 0
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if re.fullmatch(r"xl/charts/chart\d*\.xml", n):
                    x = z.read(n).decode("utf-8", "replace")
                    for v in re.findall(r"(?s)<(?:c:)?(?:val|yVal)>(.*?)</(?:c:)?(?:val|yVal)>", x):
                        if dove := re.search(r"<(?:c:)?f>(.*?)</(?:c:)?f>", v):
                            via = dove[1].replace("&apos;", "'").replace("&amp;", "&").strip("()")
                            numeri = conti._prendi(via if "!" in via else f"{conti.fogli[0]}!{via}", conti.fogli[0], 0)
                            numeri = numeri if isinstance(numeri, list) else [numeri]
                        else:
                            numeri = [float(k) for k in re.findall(r"<(?:c:)?v>([-\d.eE]+)</(?:c:)?v>", v)]
                        grafici.append([float(k) for k in numeri if isinstance(k, (int, float)) and k])
                elif n.startswith("xl/media/"):
                    try:
                        im = Image.open(io.BytesIO(z.read(n))).convert("RGB")
                        immagini += min(im.size) >= 150 and len(im.resize((120, 90)).getcolors(20000) or []) > 2
                    except Exception:  # noqa: BLE001 - un'immagine che non si apre non e' un grafico
                        pass
        return grafici, immagini

    def _guarda(self, p):
        grafici, immagini = self.serie(p)
        giusto = any(v == [float(x) for x in self.INCASSI] for v in grafici) or sorted(v[0] for v in grafici if len(v) == 1) == sorted(map(float, self.INCASSI))   # anche un colore per mese
        perse = min((resta(righe, list(zip(MESI, self.INCASSI))) for righe in fogli_di(p).values()), key=len)
        return [("nel foglio c'e' un grafico", bool(grafici or immagini), p.name), ("disegna i dodici mesi coi loro incassi", giusto or bool(immagini and not grafici), grafici[:3]), ("i numeri del foglio sono gli stessi", not perse, perse)]

    def controlla(self, r):
        return esamina(self.prima, self._guarda, "il foglio col grafico c'e'")


LAVORI = {c.nome: c for c in (MovimentiBanca, QuoteCalcetto, ListinoNegozio, CompleanniClasse, GraficoIncassi)}
