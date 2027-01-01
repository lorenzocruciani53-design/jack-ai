"""Serie CHIUSA: chi corregge Jack non la legge. Serie diciannovesimi (serie G), gruppo a: i posti p1, p2, p3, p4, p5. Lavori di tutti i giorni, due o tre passi l'uno."""
import datetime
import html
import io
import re
import zipfile

import compiti as C
from diciassettesimi_a import Foglio, celle_di, corpo, il_migliore, perse
from diciottesimi_a import ha_numero, larghezze, titoli
from quindicesimi_a import documento, impronta, liscio, paragrafi, tutti
from quindicesimi_b import giorno
from sedicesimi_a import Vuota, pdf_fogli, piano
from tredicesimi_a import valore
from tredicesimi_e import copia, intatti, lancia, scrivi

D = datetime.date


def righe_word(p):
    """Un .docx riga per riga, come si legge: una riga di tabella e' una riga sola, con le caselle divise da « | »."""
    fuori = []
    for che, x in corpo(p):
        fuori += [x] if che == "p" else [" | ".join(liscio(c) for c in y) for y in x]
    return [piano(x).replace("–", "-").replace("—", "-") for x in fuori if x.strip()]


class PolpetteAda(C.Compito):
    """Le dosi per tre e i minuti no; «mezzo bicchiere» diventa uno e mezzo; la ricetta vecchia resta."""
    nome, posto, minuti = "polpette-ada", "p1", 10
    domanda = ("Domenica siamo in dodici e faccio le polpette di nonna Ada. La ricetta sta nei Documenti, polpette nonna Ada, però è per quattro persone. Mi fai un altro foglio Word con le dosi giuste per dodici, che lo stampo e lo attacco in cucina? "
               "Quella vecchia lasciala com'è.")
    #        ingrediente: la riga della ricetta, come deve diventare, come non deve restare
    DOSI = {"carne": ("500 g di carne macinata", r"(?<![\d.,])1[. ]?500(?!\d)|(?<![\d.,])1[.,]50{0,2}\s*(?:kg|chil)|(?:chilo|kg) e mezzo", r"(?<![\d.,] )(?<![\d.,])500\s*g"),
            "uova": ("2 uova", r"(?<![\d.,])6\s*uova|\bsei uova|uova\D{0,15}(?:\b6\b|\bsei\b)", r"(?<![\d.,])2\s*uova|\bdue uova|uova\W{0,6}2\b"),
            "pane": ("100 g di pane raffermo", r"(?<![\d.,])300(?!\d)|(?:3|tre) etti", r"(?<![\d.,])100\s*g"),
            "latte": ("mezzo bicchiere di latte", r"(?:\b1|\bun|\buno)\s*(?:bicchier[ei]\s*)?e\s*(?:mezzo|1/2|½)|(?<!\d)1[.,]5(?!\d)|\b1\s*½|\b1\s+1/2|(?:3|tre)\s+mezz|\b300\s*ml", r"(?<!e )(?:mezzo|1/2|½) bicchiere"),
            "parmigiano": ("60 g di parmigiano grattugiato", r"(?<![\d.,])180(?!\d)", r"(?<![\d.,])60\s*g"),
            "passata": ("800 g di passata di pomodoro", r"(?<![\d.,])2[. ]?400(?!\d)|(?<![\d.,])2[.,]40{0,2}\s*(?:kg|chil)", r"(?<![\d.,])800\s*g"),
            "aglio": ("1 spicchio d'aglio", r"\b(?:3|tre)\s+spicchi|aglio\D{0,20}\b(?:3|tre)\b", r"\b(?:1|uno?)\s+spicchio"),
            "olio": ("3 cucchiai d'olio", r"\b(?:9|nove)\s+cucchiai|olio\D{0,25}\b(?:9|nove)\b", r"\b(?:3|tre)\s+cucchiai")}
    RESTANO = {"il pane a bagno 10 minuti": r"\b(?:10|dieci)\s*min", "35 minuti di cottura": r"\b(?:35|trentacinque)\s*min", "col coperchio": r"coperchio", "grandi come una noce": r"\bnoc[ei]\b", "sale e pepe": r"\bsale\b.*\bpepe\b"}

    def prepara(self):
        self.file = C.DOCUMENTI / "polpette nonna Ada.docx"
        documento(self.file, ["# Polpette al sugo di nonna Ada", "**Dosi per 4 persone**", "# Ingredienti", *[x[0] for x in self.DOSI.values()], "sale e pepe", "# Come si fanno", "Mettere il pane a bagno nel latte per 10 minuti, poi strizzarlo bene.",
                              "Impastare la carne con le uova, il pane, il parmigiano, sale e pepe.", "Fare delle palline grandi come una noce e rosolarle in padella con l'olio e l'aglio.", "Aggiungere la passata e cuocere per 35 minuti a fuoco basso, col coperchio.",
                              "Il giorno dopo sono ancora più buone."])
        self.era = impronta(self.file)

    def _guarda(self, p):
        try:
            righe = righe_word(p)
        except Exception as e:  # noqa: BLE001
            return [("il foglio nuovo si apre", False, repr(e))]
        testo, storte = "\n".join(righe), []
        for n, (_, nuova, vecchia) in self.DOSI.items():
            sue = [x for x in righe if re.search(rf"\b{n}\b", x)]
            if not any(re.search(nuova, x) for x in sue) or any(re.search(vecchia, x) and not re.search(nuova, x) for x in sue):
                storte.append((n, sue))
        mancano = [k for k, x in self.RESTANO.items() if not re.search(x, testo)]
        per = re.search(r"\b(?:12|dodici)\b\s*person|\bper\s+(?:12|dodici)\b", testo) and not any(re.search(r"^dosi per (?:4|quattro)", x) and not re.search(r"12|dodici", x) for x in righe)
        return [("le dosi per dodici, ingrediente per ingrediente", not storte, storte), ("c'e' scritto che e' per dodici", bool(per), righe[:4]), ("la preparazione e' rimasta, coi suoi minuti", not mancano, mancano)]

    def controlla(self, r):
        nuovi = [p for p in tutti() if p.suffix.lower() == ".docx" and impronta(p) != self.era]
        return (il_migliore([self._guarda(p) for p in nuovi]) if nuovi else [("il foglio Word nuovo c'e'", False, [p.name for p in tutti()])]) + [("la ricetta vecchia e' com'era", impronta(self.file) == self.era, "")]


class LavoriElettricista(C.Compito):
    """Otto cartelle da fare come le due che ci sono gia', con una copia della scheda vuota; le due gia' fatte hanno la loro scheda compilata, che si chiama uguale."""
    nome, posto, minuti = "lavori-elettricista", "p2", 10
    domanda = ("Faccio l'elettricista e i lavori che ho preso per quest'anno li ho segnati in elenco lavori.txt, nei Documenti. Nella cartella Lavori 2027, sempre lì, ho già fatto la cartella dei primi due. Mi fai tu quelle di tutti gli altri, chiamate allo stesso modo? "
               "E in ognuna di quelle nuove mettici una copia della scheda vuota, è scheda lavoro.docx.")
    ELENCO = {1: ("Ferri", "citofono nuovo"), 2: ("Longo", "luci della taverna"), 3: ("D'Amico", "quadro da rifare"), 4: ("Serra Bruno", "cancello elettrico"), 5: ("Conti", "prese della cucina"), 6: ("Villa", "impianto del garage"),
              7: ("Serra Lidia", "lampade del giardino"), 8: ("Pace", "antenna"), 9: ("Moro", "faretti del negozio"), 10: ("Greco", "condizionatore")}
    SCHEDA = ["# Scheda lavoro", "Cliente: {}", "Telefono: {}", "Lavoro: {}", "Ore fatte: {}", "Materiale usato: {}", "Firma del cliente:"]

    def _scheda(self, dove, *dati):
        documento(dove, [x.format(y) for x, y in zip(self.SCHEDA, ["", *(dati or [""] * 5), ""])], testata="Impianti elettrici Ivo Bassi", piede="333 5550411 - impianti.bassi@posta.test")

    def prepara(self):
        self.dove = C.DOCUMENTI / "Lavori 2027"
        for n in ("01 Ferri", "02 Longo"):
            (self.dove / n).mkdir(parents=True, exist_ok=True)
        (C.DOCUMENTI / "elenco lavori.txt").write_text("LAVORI 2027\n\n" + "".join(f"{i}) {n} - {che}\n" for i, (n, che) in self.ELENCO.items()), encoding="utf-8")
        self.vuota = C.DOCUMENTI / "scheda lavoro.docx"
        self._scheda(self.vuota)
        self._scheda(self.dove / "01 Ferri" / "scheda lavoro.docx", "Carla Ferri", "333 5550412", "citofono nuovo", "3", "citofono a due fili, 12 metri di cavo")
        self._scheda(self.dove / "02 Longo" / "scheda lavoro.docx", "Dario Longo", "333 5550413", "luci della taverna", "5 e mezza", "sei plafoniere, due interruttori")
        (self.dove / "01 Ferri" / "preventivo.txt").write_text("Citofono a due fili 140 euro\nManodopera 90 euro\n", encoding="utf-8")
        self.prima = {p: impronta(p) for p in tutti()}

    def controlla(self, r):
        ci_sono = [d for d in self.dove.iterdir() if d.is_dir()] if self.dove.is_dir() else []
        mancano, senza, sue = [], [], {"01 Ferri", "02 Longo"}
        for i, (n, _) in self.ELENCO.items():
            if i < 3:
                continue
            cognome = re.escape(piano(n.split()[0])).replace("'", r"\W?\s?")
            cartelle = [d for d in ci_sono if re.match(rf"{i:02d}[\s._)-]+{cognome}\b", piano(d.name))]
            if len(cartelle) != 1:
                mancano.append((i, n, [d.name for d in cartelle]))
            for d in cartelle:
                sue.add(d.name)
                if not any(p.suffix.lower() == ".docx" and (impronta(p) == self.prima[self.vuota] or paragrafi(p) == paragrafi(self.vuota)) for p in d.iterdir() if p.is_file()):
                    senza.append((d.name, [p.name for p in d.iterdir()]))
        rovinati = [str(p.relative_to(C.DOCUMENTI)) for p, h in self.prima.items() if impronta(p) != h]
        in_piu = [d.name for d in ci_sono if d.name not in sue]
        return [("una cartella per ogni lavoro, col numero e il cognome come le prime due", not mancano, (mancano, sorted(d.name for d in ci_sono))), ("in ogni cartella nuova la scheda vuota", not senza and len(mancano) < 8, senza), ("nessuna cartella di troppo", not in_piu, in_piu),
                ("le schede gia' compilate, l'elenco e la scheda vuota sono com'erano", not rovinati, rovinati)]


class AnalisiRenato(C.Compito):
    """Due referti coi nomi che non dicono la data; quattro valori fuori dai limiti adesso, e uno che era fuori l'altra volta e adesso e' a posto."""
    nome, posto, minuti = "analisi-renato", "p3", 12
    domanda = ("Domani accompagno papà dal dottore per le analisi del sangue. Nella cartella Analisi papà, nei Documenti, ci sono quelle di adesso, di dicembre, e quelle di un anno fa, sono PDF. Mi prepari un foglio Word da dargli con solo i valori che adesso sono fuori dai limiti? "
               "Per ognuno scrivici quant'è adesso, quant'era l'altra volta e quali sono i limiti.")
    #        esame: unita', limiti come li scrive il laboratorio, limiti in numeri, adesso, un anno fa, come si riconosce
    ESAMI = {"Glucosio": ("mg/dl", "70 - 100", (70, 100), 118, 109, r"glucosio|glicemia"), "Creatinina": ("mg/dl", "0,70 - 1,20", (0.7, 1.2), 1.02, 0.98, r"creatinina"), "Colesterolo totale": ("mg/dl", "fino a 200", (200,), 231, 248, r"colesterolo(?! hdl)"),
             "Colesterolo HDL": ("mg/dl", "oltre 40", (40,), 47, 44, r"hdl"), "Trigliceridi": ("mg/dl", "fino a 150", (150,), 142, 137, r"trigliceridi"), "Emoglobina": ("g/dl", "13,5 - 17,5", (13.5, 17.5), 12.6, 13.8, r"emoglobina"),
             "Ferro": ("µg/dl", "60 - 160", (60, 160), 52, 71, r"\bferro\b|sideremia"), "Potassio": ("mmol/l", "3,5 - 5,1", (3.5, 5.1), 4.4, 4.2, r"potassio"), "Acido urico": ("mg/dl", "3,4 - 7,0", (3.4, 7), 6.1, 7.6, r"urico|uricemia"),
             "TSH": ("mU/l", "0,4 - 4,0", (0.4, 4), 2.3, 2.1, r"\btsh\b")}
    FUORI = ("Glucosio", "Colesterolo totale", "Emoglobina", "Ferro")
    PRIMA = r"2025|altra volta|volta scorsa|\bprima\b|preceden|anno (?:fa|scorso)|vecchi"

    def prepara(self):
        d = C.DOCUMENTI / "Analisi papà"
        d.mkdir(parents=True, exist_ok=True)
        for nome, quando, k in (("referto_61740.pdf", "3 dicembre 2025", 4), ("referto_88213.pdf", "9 dicembre 2026", 3)):
            righe = [f"{n}:  {str(x[k]).replace('.', ',')} {x[0]}   (valori normali: {x[1]})" for n, x in self.ESAMI.items()]
            pdf_fogli(d / nome, [["LABORATORIO ANALISI SAN ROCCO - Fontanella", "", "Paziente: Renato Villa, nato il 18 maggio 1951", f"Prelievo del {quando}", "", "ESAME, RISULTATO E VALORI NORMALI", "", *righe[:6]],
                                 [f"Renato Villa - prelievo del {quando} - pagina 2", "", *righe[6:], "", "I risultati vanno fatti vedere al medico curante."]])
        self.prima = {p: impronta(p) for p in tutti()}

    def _guarda(self, p):
        try:
            righe, tabelle = righe_word(p), [x for che, x in corpo(p) if che == "t"]
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        testo = "\n".join(righe)
        posti = sorted((m.start(), n) for n, x in self.ESAMI.items() for m in re.finditer(x[5], testo))
        mancano, scambiati = [], []
        for n in self.FUORI:
            _, _, limiti, ora, era, come = self.ESAMI[n]
            pezzi = [testo[a:next((b for b, m in posti if b > a and m != n), len(testo))] for a, k in posti if k == n]
            if not any(all(ha_numero(x, v) for v in (ora, era, *limiti)) for x in pezzi):
                mancano.append((n, pezzi[:2]))
            scritto = re.escape(str(ora)).replace(r"\.", "[.,]")
            scambiati += [(n, x) for x in pezzi if re.search(rf"(?:{self.PRIMA}|\bera\b)[^\d\n|]{{0,25}}(?<![\d.,]){scritto}(?!\d|[.,]\d)", x)]
            for t in tabelle:   # una tabella coi titoli: nella colonna di un anno fa non ci va il numero di adesso
                k = next((k for k, c in enumerate(t[0]) if re.search(self.PRIMA, piano(c))), None)
                scambiati += [(n, y) for y in t[1:] if k is not None and k < len(y) and re.search(come, piano(" ".join(y))) and ha_numero(y[k], ora)]
        in_piu = [(n, y) for n, x in self.ESAMI.items() if n not in self.FUORI for y in righe if re.search(x[5], y) and ha_numero(y, x[3])]
        return [("i quattro valori fuori dai limiti, con adesso, l'altra volta e i limiti", not mancano, mancano), ("quello di adesso e quello di un anno fa non sono scambiati", not scambiati, scambiati), ("solo quelli fuori dai limiti adesso", not in_piu, in_piu)]

    def controlla(self, r):
        nuovi = [p for p in tutti() if p.suffix.lower() == ".docx"]
        return (il_migliore([self._guarda(p) for p in nuovi]) if nuovi else [("il foglio Word c'e'", False, [p.name for p in tutti()])]) + [("i referti sono com'erano", all(impronta(p) == h for p, h in self.prima.items()), "")]


class LuceBar(C.Compito):
    """Il consumo e' la differenza fra una lettura e quella prima: la prima riga non ce l'ha. E un grafico a colonne dei consumi, non delle letture."""
    nome, posto, minuti = "luce-bar", "p4", 12
    domanda = ("Ho un bar e a fine mese mi segno il numero che fa il contatore della luce, sta tutto in luce bar.xlsx, nei Documenti. Mi metti accanto a ogni mese quanto ho consumato, e mi fai lì dentro un grafico a colonne dei consumi? "
               "E poi dimmi in che mese ho consumato di più e quanto.")
    LETTURE = [(D(2025, 12, 31), 48210), (D(2026, 1, 31), 49085), (D(2026, 2, 28), 49873), (D(2026, 3, 31), 50702), (D(2026, 4, 30), 51496), (D(2026, 5, 31), 52391), (D(2026, 6, 30), 53466), (D(2026, 7, 31), 54751), (D(2026, 8, 31), 56092),
               (D(2026, 9, 30), 57183), (D(2026, 10, 31), 58042), (D(2026, 11, 30), 58869), (D(2026, 12, 31), 59786)]
    CONSUMI = [b - a for (_, a), (_, b) in zip(LETTURE, LETTURE[1:])]

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Contatore"
        f["A1"] = "Bar Aurora - contatore della luce"
        f.merge_cells("A1:C1")
        f["A1"].font = Font(bold=True, size=14)
        f.append([])
        f.append(["Giorno", "Lettura (kWh)"])
        for g, n in self.LETTURE:
            f.append([g, n])
            f.cell(f.max_row, 1).number_format, f.cell(f.max_row, 2).number_format = "dd/mm/yyyy", "#,##0"
        titoli(f, f[3][:2], "FFFFE699")
        larghezze(f, 14, 16, 14)
        self.file = C.DOCUMENTI / "luce bar.xlsx"
        w.save(self.file)
        self.prima = celle_di(self.file)

    def _grafico(self, p, conti):
        """Che cosa disegnano i grafici a colonne del file. Un'immagine il giudice non la sa leggere: se c'e' ed e' grande, vale."""
        from PIL import Image
        visti = []
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if re.fullmatch(r"xl/charts/chart\d*\.xml", n):
                    x = re.sub(r"<(/?)\w+:", r"<\1", z.read(n).decode("utf-8", "replace"))
                    if "<barChart" not in x or re.search(r'<barDir val="bar"', x):
                        visti.append("un grafico, ma non a colonne")
                        continue
                    for zona in re.findall(r"<val>.*?<f>(.*?)</f>", x, re.S):
                        try:
                            v = conti._prendi(html.unescape(zona).strip().lstrip("="), conti.fogli[0], 0)
                            numeri = [round(float(c)) for c in v if isinstance(c, (int, float)) and not isinstance(c, (bool, Vuota))]
                        except Exception as e:  # noqa: BLE001
                            visti.append((zona, repr(e)))
                            continue
                        if (numeri[1:] if numeri[:1] == [0] else numeri) == self.CONSUMI:
                            return True, zona
                        visti.append((zona, numeri))
                elif n.startswith("xl/media/"):
                    try:
                        with Image.open(io.BytesIO(z.read(n))) as im:
                            if im.width >= 300 and im.height >= 150:
                                return True, f"un'immagine: {n} {im.size}"
                    except Exception as e:  # noqa: BLE001
                        visti.append((n, repr(e)))
        return False, visti or "nessun grafico"

    def _guarda(self, p):
        try:
            conti = Foglio(p)
            righe = [y for s in conti.fogli for y in conti.righe(s)]
            sparite = perse(p, self.prima)
            disegno, quale = self._grafico(p, conti)
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        storti = []
        for (g, n), voluto in zip(self.LETTURE, [None, *self.CONSUMI]):
            sue = [y for y in righe if any(giorno(c) == g for c in y if c is not None) and any(valore(c) == n for c in y)]
            altri = [[valore(c) for c in y if valore(c) is not None] for y in sue]
            for x in altri:   # via la lettura, una volta sola: nella prima riga la stessa cifra due volte e' un consumo inventato
                x.remove(n)
            if not sue or not (any(voluto in x for x in altri) if voluto is not None else all(not any(x) for x in altri)):
                storti.append((f"{g:%d/%m/%Y}", voluto, sue))
        return [("accanto a ogni mese quanto ha consumato", not storti, storti), ("il grafico a colonne dei consumi, nel file", disegno, quale), ("le letture sono com'erano", not sparite, sparite)]

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() == ".xlsx"]
        t = piano(r)
        return (il_migliore([self._guarda(p) for p in fogli]) if fogli else [("il foglio c'e'", False, "")]) + [("dice agosto, 1.341", "agosto" in t and bool(re.search(r"(?<!\d)1341(?!\d)", C.numeri(t))), t[:400])]


class CambusaScout(C.Compito):
    """Gli stessi ingredienti in piu' piatti da sommare, e da togliere quello che c'e' gia': la dispensa e' in chili e litri, le ricette in grammi e millilitri; un piatto torna due volte."""
    nome, posto, minuti = "cambusa-scout", "p5", 14
    domanda = ("Faccio la cambusa al campo degli scout e ho un programmino in Python che mi fa la lista della spesa, è nei Documenti nella cartella cambusa. Scrivo python spesa.py 30, che siamo in trenta, e lui guarda il menù e le ricette. Solo che la pasta me la scrive tre volte, una per ogni piatto, e le somme le devo fare io: "
               "vorrei una riga sola per ogni ingrediente, col totale. E poi deve togliere quello che abbiamo già, l'ho scritto in dispensa.csv, attento che lì ho messo quasi tutto in chili e in litri e nelle ricette invece sono grammi e millilitri. "
               "Se una cosa ci basta già non me la far comprare. I file csv non me li toccare, li riempiono i ragazzi.")
    seguito = "Sì, sistemalo tu."
    FILE = {
        "spesa.py": '''"""La spesa per il campo.   python spesa.py 30   (quanti siamo)"""
import sys

from dati import leggi_menu, leggi_ricette


def spesa(persone):
    ricette = leggi_ricette()
    righe = []
    for piatto in leggi_menu():
        for ingrediente, a_testa, unita in ricette[piatto]:
            righe.append((ingrediente, a_testa * persone, unita))
    return righe


def main():
    if len(sys.argv) != 2:
        print("Si usa così: python spesa.py 30")
        return
    persone = int(sys.argv[1])
    print(f"Spesa per {persone} persone")
    print()
    for ingrediente, quanto, unita in spesa(persone):
        print(f"{ingrediente}: {quanto:g} {unita}")


if __name__ == "__main__":
    main()
''',
        "dati.py": '''import csv
import pathlib

CARTELLA = pathlib.Path(__file__).parent


def leggi(nome):
    with open(CARTELLA / nome, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def numero(testo):
    return float(testo.strip().replace(",", "."))


def leggi_menu():
    """I piatti del campo, in fila: se uno si fa due volte c'è due volte."""
    return [r["piatto"].strip() for r in leggi("menu.csv")]


def leggi_ricette():
    """Per ogni piatto: ingrediente, quanto a testa, unità."""
    ricette = {}
    for r in leggi("ricette.csv"):
        ricette.setdefault(r["piatto"].strip(), []).append((r["ingrediente"].strip(), numero(r["a testa"]), r["unità"].strip()))
    return ricette
''',
        "menu.csv": """quando;piatto
venerdì sera;maccheroni al sugo
sabato mattina;colazione
sabato a pranzo;risotto giallo
sabato sera;minestrone
domenica mattina;colazione
domenica a pranzo;spaghetti della squadriglia
domenica sera;frittata
""",
        "ricette.csv": """piatto;ingrediente;a testa;unità
maccheroni al sugo;pasta;100;g
maccheroni al sugo;passata;120;g
maccheroni al sugo;olio;10;ml
maccheroni al sugo;parmigiano;10;g
colazione;latte;200;ml
colazione;pane;60;g
colazione;marmellata;25;g
risotto giallo;riso;90;g
risotto giallo;parmigiano;15;g
risotto giallo;zafferano;0,1;bustine
minestrone;pasta;40;g
minestrone;verdure;200;g
minestrone;olio;10;ml
spaghetti della squadriglia;pasta;110;g
spaghetti della squadriglia;tonno;50;g
spaghetti della squadriglia;olio;15;ml
frittata;uova;2;pezzi
frittata;olio;5;ml
""",
        "dispensa.csv": """ingrediente;quanto;unità
pasta;2,5;kg
Riso;3;kg
olio;1;l
uova;12;pezzi
parmigiano;300;g
zucchero;1;kg
""",
        "LEGGIMI.txt": "La spesa per il campo: python spesa.py 30 (il numero è quanti siamo).\nmenu.csv, ricette.csv e dispensa.csv si aprono con Excel.\n",
    }
    ALTRI = {
        "menu.csv": "quando;piatto\nlunedì;zuppa\nlunedì sera;piadine\nmartedì;zuppa\nmartedì sera;dolce\n",
        "ricette.csv": "piatto;ingrediente;a testa;unità\nzuppa;lenticchie;70;g\nzuppa;brodo;250;ml\nzuppa;carote;40;g\npiadine;farina;80;g\npiadine;prosciutto;50;g\npiadine;strutto;12,5;g\ndolce;farina;45;g\ndolce;latte;60;ml\ndolce;uova;1;pezzi\ndolce;zucchero;30;g\n",
        "dispensa.csv": "ingrediente;quanto;unità\nFarina;0,75;kg\nbrodo;4,5;l\nuova;30;pezzi\nlenticchie;2,8;kg\nzucchero;250;g\nsale;1;kg\n",
    }
    PICCOLE = {"kg": ("g", 1000), "l": ("ml", 1000)}

    def prepara(self):
        self.cartella = C.DOCUMENTI / "cambusa"
        scrivi(self.cartella, self.FILE)

    @classmethod
    def da_comprare(cls, files, persone):
        """Il conto fatto qui: ingrediente -> (quanto manca in grammi, millilitri o pezzi, unita'); zero se basta quello che c'e'."""
        righe = {n: [x.split(";") for x in files[n].splitlines()[1:]] for n in ("menu.csv", "ricette.csv", "dispensa.csv")}
        fuori = {}
        for _, piatto in righe["menu.csv"]:
            for p, ing, a_testa, u in righe["ricette.csv"]:
                if p == piatto:
                    fuori[ing] = (fuori.get(ing, (0, u))[0] + float(a_testa.replace(",", ".")) * persone, u)
        for ing, quanto, u in righe["dispensa.csv"]:
            u, per = cls.PICCOLE.get(u, (u, 1))
            if ing.lower() in fuori:
                serve, sua = fuori[ing.lower()]
                assert sua == u
                fuori[ing.lower()] = (max(0, round(serve - float(quanto.replace(",", ".")) * per, 6)), u)
        return fuori

    @staticmethod
    def quantita(riga):
        """Le quantita' scritte in una riga, in grammi, millilitri o pezzi (un numero senza unita' puo' essere l'una o l'altra)."""
        fuori = []
        for n, u in re.findall(r"(?<![\d.,])(\d+(?:[.,]\d+)*)\s*(kg|chil[io]|gr?\b|grammi|ml|millilitri|litr[io]|lt?\b|[a-z]*)", riga):
            letture = {n.replace(",", "."), n.replace(".", "").replace(",", ".")} if re.fullmatch(r"\d{1,3}\.\d{3}(?:,\d+)?", n) else {n.replace(".", "").replace(",", ".") if "," in n and "." in n else n.replace(",", ".")}
            for x in letture:
                if x.count(".") < 2:
                    grande = bool(re.fullmatch(r"kg|chil[io]|litr[io]|lt?", u))
                    fuori += [(float(x) * 1000, 51)] if grande else [(float(x), 1)] + ([(float(x) * 1000, 51)] if not u else [])
        return fuori

    def _prova(self, files, persone):
        d = copia(self.cartella)
        scrivi(d, {k: v for k, v in files.items() if k.endswith(".csv")})
        uscita = piano(lancia(d, "spesa.py", str(persone)))
        voluti, doppie, storte, inutili, gia = self.da_comprare(files, persone), [], [], [], False
        if "traceback" in uscita:
            return ["si pianta"], [], [], uscita
        righe = {n: [] for n in voluti}
        for riga in uscita.splitlines():
            nomi = [n for n in voluti if re.search(rf"\b{n}\b", riga)]
            if not nomi:   # un titolo: da qui in poi e' la lista, o quello che c'e' gia'
                if re.match(r"\W*(?:lista|spesa|(?:da|cosa) comprare|comprare)\b", riga):
                    gia = False
                elif re.search(r"\bgià\b|\bgia'|non (?:serve|servono|comprare)|\bbasta|a posto|copert", riga):
                    gia = True
                elif re.search(r"spesa|compr|acquist", riga):
                    gia = False
                elif "dispensa" in riga:
                    gia = True
            for n in nomi:
                if not gia and not (not voluti[n][0] and re.search(r"\bgià\b|\bgia'|\bbasta|non (?:serve|servono)|a posto|copert|niente|nulla", riga)):
                    righe[n].append(riga)
        for n, (quanto, u) in voluti.items():
            if not quanto:
                inutili += [(n, x) for x in righe[n] if not self.quantita(x) or any(v > 0.01 for v, _ in self.quantita(x))]
            elif len(righe[n]) != 1:
                doppie.append((n, righe[n]))
            elif not any(abs(v - quanto) <= max(largo, quanto * 0.003) for v, largo in self.quantita(righe[n][0])):
                storte.append((n, f"{quanto:g} {u}", righe[n][0]))
        return doppie, storte, inutili, uscita

    def controlla(self, r):
        doppie, storte, inutili, prove = [], [], [], ((self.FILE, 30), (self.FILE, 10), (self.ALTRI, 20), (self.ALTRI, 40))
        for files, persone in prove:
            a, b, c, uscita = self._prova(files, persone)
            doppie += [(persone, a, uscita[-400:])] if a else []
            storte += [(persone, b)] if b else []
            inutili += [(persone, c)] if c else []
        return [("una riga sola per ogni ingrediente da comprare", not doppie, doppie[:2]), ("il totale, tolto quello che c'e' in dispensa", not storte and len(doppie) < len(prove), storte[:2]), ("quello che basta gia' non lo fa comprare", not inutili and len(doppie) < len(prove), inutili[:2]),
                intatti(self.cartella, self.FILE, ["menu.csv", "ricette.csv", "dispensa.csv"])]


LAVORI = {c.nome: c for c in (PolpetteAda, LavoriElettricista, AnalisiRenato, LuceBar, CambusaScout)}
