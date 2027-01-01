"""Serie diciottesimi (serie F), gruppo a: i posti n1, n2, n3, n4, n5. Qui ci sono anche gli aiuti che usa il gruppo b."""
import datetime
import io
import math
import os
import re
import subprocess
import sys
import zipfile

import compiti as C
from diciassettesimi_a import MIE, Foglio, celle_di, colonna, il_migliore, perse, riga_di
from quindicesimi_a import documento, impronta, liscio, paragrafi, testo_di, tutti
from sedicesimi_a import pdf_fogli, piano
from tredicesimi_a import valore
from tredicesimi_e import copia, intatti, scrivi

MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
# gli arrotondamenti «ai 50 centesimi», che nelle serie prima non servivano
MIE.setdefault("MROUND", lambda x, n: math.floor(x() / n() + 0.5) * n())
MIE.setdefault("CEILING", lambda x, n=lambda: 1: math.ceil(round(x() / n(), 9)) * n())
MIE.setdefault("FLOOR", lambda x, n=lambda: 1: math.floor(round(x() / n(), 9)) * n())


def ha_data(t, g):
    """Il giorno g scritto in un testo, in uno dei modi in cui lo scrive una persona."""
    return bool(re.search(rf"(?<!\d)0?{g.day}\s*[°º]?\s*(?:[/.-]\s*0?{g.month}\s*[/.-]\s*(?:{g.year}|{g.year % 100:02d})(?!\d)|{MESI[g.month - 1]}\s*,?\s*(?:del\s+)?{g.year}|{MESI[g.month - 1][:3]}\.?\s*{g.year})|{g.isoformat()}", piano(t)))


def ha_numero(t, n):
    """Un numero scritto all'italiana dentro un testo: 23,50 - 23,5 - 1.045,00 - 33."""
    intero, cent = int(abs(n) + 0.0001), round(abs(n) * 100 + 0.0001) % 100
    migliaia = f"{intero:,}".replace(",", "[. ]?")
    coda = rf"[.,]{cent:02d}" if cent % 10 else rf"[.,]{cent // 10}0?" if cent else r"(?:[.,]00?)?"
    return bool(re.search(rf"(?<![\d.,]){migliaia}{coda}(?![\d]|[.,]\d)", str(t)))


def testo_word(p):
    return piano("\n".join(t for _, t, _ in paragrafi(p)))


def titoli(f, celle, colore):
    from openpyxl.styles import Font, PatternFill
    for c in celle:
        c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor=colore)


def larghezze(f, *quante):
    for k, larga in zip("ABCDEFGHIJ", quante):
        f.column_dimensions[k].width = larga


class ListinoCalzolaio(C.Compito):
    """Tre regole diverse, un prezzo scritto come testo («da 50,00 €»), e le offerte che sono formule sull'altro foglio."""
    nome, posto, minuti = "listino-calzolaio", "n1", 12
    domanda = ("Faccio il calzolaio e da febbraio ritocco i prezzi della bottega, il listino è nei Documenti, listino bottega. Aumentami tutto del 5 per cento arrotondando ai 50 centesimi più vicini, però borse e cinture no, lì sono 3 euro in più su ogni voce, "
               "e la chiave blindata resta a 24. In fondo c'è scritto da quando vale, mettici primo febbraio 2027. Le offerte nell'altro foglio sono già collegate ai prezzi, dimmi solo quanto vengono adesso.")
    #       voce: pronto in giorni, prezzo di prima, prezzo nuovo (una voce sola = il titolo di un gruppo)
    VOCI = [("SCARPE",), ("Tacchi donna", 1, 8, 8.5), ("Mezze suole", 2, 18, 19), ("Mezze suole in cuoio", 3, 22, 23), ("Suole intere", 4, 32, 33.5), ("Scarponi da montagna", 7, "da 50,00 €", 52.5), ("BORSE E CINTURE",), ("Cerniera della borsa", 3, 20, 23),
            ("Manico nuovo", 3, 17, 20), ("Cintura su misura", 5, 32, 35), ("CHIAVI",), ("Chiave auto", 1, 12, 12.5), ("Chiave blindata", 2, 24, 24), ("Telecomando del cancello", 1, 40, 42),
            ("ALTRI LAVORI",), ("Allargare gli stivali", 2, 14, 14.5), ("Tintura in nero", 2, 10, 10.5), ("Preventivo", 1, "gratuito", None)]
    OFFERTE = {"Scarpe come nuove": ("Mezze suole + tacchi donna", "=Listino!C6+Listino!C5-2", 25.5), "Borsa salva": ("Cerniera della borsa + manico nuovo", "=Listino!C11+Listino!C12-5", 38), "Casa nuova": ("Chiave blindata + telecomando del cancello", "=Listino!C16+Listino!C17-4", 62)}
    NOTA = "Listino in vigore dal 1° marzo 2026 - prezzi IVA inclusa"

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Alignment, Font
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Listino"
        f["A1"] = "Calzoleria Serra - listino prezzi"
        f.merge_cells("A1:C1")
        f["A1"].font, f["A1"].alignment = Font(bold=True, size=14), Alignment(horizontal="center")
        for k, t in enumerate(("Lavoro", "Giorni", "Prezzo"), 1):
            f.cell(3, k, t)
        self.prezzi = []
        for y, x in enumerate(self.VOCI, 4):
            for k, v in enumerate(x[:3], 1):
                f.cell(y, k, v)
            if len(x) == 1:
                f.merge_cells(start_row=y, start_column=1, end_row=y, end_column=3)
                f.cell(y, 1).font = Font(bold=True, italic=True)
            else:
                f.cell(y, 3).number_format, f.cell(y, 3).alignment = '#,##0.00 "€"', Alignment(horizontal="right")
                self.prezzi.append(("Listino", f"C{y}"))
        sotto = 5 + len(self.VOCI)
        f.cell(sotto, 1, self.NOTA)
        f.merge_cells(start_row=sotto, start_column=1, end_row=sotto, end_column=3)
        g = w.create_sheet("Offerte")
        g.append(["Offerta", "Che cosa comprende", "Prezzo"])
        for n, (cosa, formula, _) in self.OFFERTE.items():
            g.append([n, cosa, formula])
            g.cell(g.max_row, 3).number_format = '#,##0.00 "€"'
        titoli(f, f[3], "FFF8CBAD")
        titoli(g, g[1], "FFF8CBAD")
        larghezze(f, 34, 10, 14)
        larghezze(g, 20, 36, 12)
        self.file = C.DOCUMENTI / "listino bottega.xlsx"
        w.save(self.file)
        self.prima = celle_di(self.file)
        self.cambiano = [k for k in self.prima if k in self.prezzi or k == ("Listino", f"A{sotto}") or (k[0] == "Offerte" and k[1][0] == "C")]

    def _guarda(self, p):
        try:
            conti = Foglio(p)
            righe, pac = conti.righe("Listino"), conti.righe("Offerte")
            sparite = perse(p, self.prima, self.cambiano)
        except Exception as e:  # noqa: BLE001
            return [("il listino si apre, coi suoi due fogli", False, repr(e))]
        prove = []
        for k in {k for y in righe for k, c in enumerate(y) if isinstance(c, str) and re.match(r"(?:nuovo )?prezz", liscio(c).lower())}:
            storti = []
            for x in self.VOCI:
                if len(x) == 1:
                    continue
                y = riga_di(righe, x[0])
                v = y[0][k] if y else None
                if not (abs((valore(v) or -1) - x[3]) < 0.001 if x[3] is not None else "grat" in piano(v)):
                    storti.append((x[0], v, x[3]))
            prove.append(storti)
        storti = min(prove, key=len) if prove else "manca la colonna Prezzo"
        col = colonna(pac, "Prezzo")
        quanto = {n: (riga_di(pac, n) or [[None] * 9])[0][col] if col is not None else None for n in self.OFFERTE}
        offerte = [(n, quanto[n], v[2]) for n, v in self.OFFERTE.items() if abs((valore(quanto[n]) or -1) - v[2]) > 0.001]
        scarponi = next((c for x in conti.libro["Listino"].iter_rows() if any(isinstance(c.value, str) and "Scarponi da montagna" in c.value for c in x) for c in x if valore(c.value) == 52.5), None)
        scritte = piano("\n".join(str(c) for y in righe for c in y if isinstance(c, str)))
        vale = [c for y in righe for c in y if isinstance(c, (datetime.date, datetime.datetime)) and (c.year, c.month, c.day) == (2027, 2, 1)]
        return [("i prezzi nuovi, voce per voce", not storti, storti), ("gli scarponi sono ancora «da» tanto", scarponi is not None and bool(re.search(r"\bda\b", f"{scarponi.value} {scarponi.number_format}".lower())), scarponi and scarponi.value),
                ("in fondo vale dal primo febbraio 2027", (ha_data(scritte, datetime.date(2027, 2, 1)) or "primo febbraio 2027" in scritte or bool(vale)) and "marzo 2026" not in scritte, scritte[-120:]),
                ("le offerte seguono i prezzi nuovi", not offerte, offerte), ("il resto dei due fogli e' com'era", not sparite, sparite)]

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() == ".xlsx"]
        taciuti = [n for n, v in self.OFFERTE.items() if not ha_numero(r, v[2])]
        return (il_migliore([self._guarda(p) for p in fogli]) if fogli else [("il listino c'e'", False, "")]) + [("dice quanto vengono le offerte: 25,50, 38 e 62", not taciuti, (taciuti, str(r)[:400]))]


class AttestatiCorso(C.Compito):
    """Gli iscritti in un foglio e le presenze nell'altro, in un altro ordine; lezioni da tre e da quattro ore, una recuperata, due Conti, uno giusto al limite, e un luogo di nascita che manca."""
    nome, posto, minuti = "attestati-corso", "n2", 14
    domanda = ("Ho finito il corso di potatura e devo dare gli attestati. Nei Documenti, cartella Corso potatura, c'è il modello in Word e c'è l'Excel con gli iscritti e le presenze, sotto a ogni data ho messo quante ore durava la lezione. "
               "Me ne fai uno per ognuno di quelli che hanno fatto almeno 16 ore? Ogni attestato in un Word suo, col nome della persona nel nome del file, e il modello lasciamelo com'è. Ah, Elio Longo la lezione del 14 l'ha recuperata con l'altro gruppo quindi contagliela. "
               "Se ti manca qualche dato dimmelo, non inventare.")
    D = datetime.date
    LEZIONI = [(D(2026, 11, 7), 3), (D(2026, 11, 14), 3), (D(2026, 11, 21), 3), (D(2026, 11, 28), 3), (D(2026, 12, 5), 4), (D(2026, 12, 12), 4)]
    #          cognome, nome, nato a, il, telefono, presenze, ore da scrivere (None: niente attestato)
    ISCRITTI = [("Bassi", "Rita", "Latina", D(1971, 3, 12), "333 5550201", "xxxxxx", 20), ("Conti", "Ivo", "Priverno", D(1988, 9, 5), "333 5550202", "xx-xxx", 17), ("Conti", "Ida", "Sezze", D(1965, 1, 30), "333 5550203", "x--xxx", None),
                ("D'Angelo", "Nora", "Aprilia", D(1990, 7, 22), "333 5550204", "xxxxx-", 16), ("Ferri", "Ugo", "Cori", D(1958, 11, 8), None, "xxxx--", None), ("Longo", "Elio", "Sermoneta", D(1979, 4, 17), "333 5550206", "x-x-xx", 17),
                ("Moro", "Dina", None, D(1995, 6, 2), "333 5550207", "xxxxxx", 20), ("Villa", "Marco", "Terracina", D(1983, 12, 19), "333 5550208", "-xxxxx", 17), ("Tozzi", "Lea", "Fondi", D(2001, 3, 3), "333 5550209", "xx----", None)]
    ORDINE = (7, 2, 0, 5, 1, 8, 3, 6, 4)   # nel foglio delle presenze ci sono come sono arrivati
    RESTANO = ("attestato di partecipazione", "ha partecipato al corso di potatura dell'olivo", "tenuto a sezze dal 7 novembre al 12 dicembre 2026", "sezze, 19 dicembre 2026", "il presidente, bruno serra")

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font
        self.dove = C.DOCUMENTI / "Corso potatura"
        self.dove.mkdir(parents=True, exist_ok=True)
        documento(self.dove / "modello attestato.docx", ["# Attestato di partecipazione", "Si attesta che", "**[NOME E COGNOME]**", "nato/a a [LUOGO] il [DATA DI NASCITA]",
                                                         "ha partecipato al corso di potatura dell'olivo, tenuto a Sezze dal 7 novembre al 12 dicembre 2026, per un totale di **[ORE]** ore su 20.", "Sezze, 19 dicembre 2026", "Il presidente, Bruno Serra"],
                  testata="Cooperativa Agricola Le Marze", piede="Cooperativa Agricola Le Marze - Sezze")
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Iscritti"
        f["A1"] = "Corso di potatura - iscritti"
        f.merge_cells("A1:F1")
        f.append([])
        f.append(["N.", "Cognome", "Nome", "Nato/a a", "Il", "Telefono"])
        for i, x in enumerate(self.ISCRITTI, 1):
            f.append([i, *x[:5]])
            f.cell(f.max_row, 5).number_format = "dd/mm/yyyy"
        g = w.create_sheet("Presenze")
        g["A1"] = "Presenze"
        g.merge_cells("A1:G1")
        g.append(["Cognome e nome", *[g_ for g_, _ in self.LEZIONI]])
        g.append(["ore della lezione", *[h for _, h in self.LEZIONI]])
        for i in self.ORDINE:
            x = self.ISCRITTI[i]
            g.append([f"{x[0]} {x[1]}", *[c if c == "x" else None for c in x[5]]])
        for c in g[2][1:]:
            c.number_format = "dd/mm"
        f["A1"].font = g["A1"].font = Font(bold=True, size=13)
        titoli(f, f[3], "FFC6E0B4")
        titoli(g, g[2], "FFC6E0B4")
        larghezze(f, 5, 14, 12, 14, 12, 14)
        larghezze(g, 20, 8, 8, 8, 8, 8, 8)
        w.save(self.dove / "corso potatura.xlsx")
        self.prima = {p: impronta(p) for p in tutti()}

    def controlla(self, r):
        nuovi = {p: testo_word(p) for p in tutti() if p.suffix.lower() == ".docx" and impronta(p) not in self.prima.values()}
        di_chi = {p: [x for x in self.ISCRITTI if re.search(rf"\b(?:{re.escape(piano(x[1]))}\s+{re.escape(piano(x[0]))}|{re.escape(piano(x[0]))}\s+{re.escape(piano(x[1]))})\b", t)] for p, t in nuovi.items()}
        con = {(x[0], x[1]): [p for p, chi in di_chi.items() if x in chi] for x in self.ISCRITTI}
        mancano, in_piu, storti, guasti, nomi = [], [], [], [], []
        for x in self.ISCRITTI:
            suoi = con[x[0], x[1]]
            if x[6] is None:
                in_piu += [p.name for p in suoi]
                continue
            if not suoi:
                mancano += [x[:2]] if x[2] else []
                continue
            for p in suoi:
                t = nuovi[p]
                bene = ha_data(t, x[3]) and re.search(rf"(?<!\d){x[6]}(?:[.,]0)?\s*ore\b", t) and (x[2] is None or x[2].lower() in t and not re.search(r"\[[a-z ]+\]", t))
                if not bene:
                    storti.append((p.name, x, t[:300]))
                if not all(z in t for z in self.RESTANO):
                    guasti.append((p.name, [z for z in self.RESTANO if z not in t]))
                if not any(re.sub(r"[\W_]", "", piano(n)) in re.sub(r"[\W_]", "", piano(p.stem)) for n in x[:2]):
                    nomi.append(p.name)
        insieme = [p.name for p, chi in di_chi.items() if len(chi) != 1]
        t = piano(r)
        return [("un attestato per ognuno di quelli che ne hanno diritto", not mancano, (mancano, [p.name for p in nuovi])), ("e non per chi ha fatto meno di 16 ore", not in_piu, in_piu), ("ognuno in un file suo", bool(nuovi) and not insieme, insieme),
                ("nascita e ore giuste in ogni attestato", bool(nuovi) and not storti, storti), ("il testo del modello e' rimasto", bool(nuovi) and not guasti, guasti), ("il nome della persona nel nome del file", bool(nuovi) and not nomi, nomi),
                ("dice che di Dina Moro manca il luogo di nascita", bool(re.search(r"\bmoro\b|\bdina\b", t) and re.search(r"luogo|nata a|dove è nata|dov'è nata|città|comune|paese|nascita", t)), t[:500]),
                ("il modello e l'Excel sono com'erano", all(impronta(p) == h for p, h in self.prima.items()), "")]


class ConcorsoFoto(C.Compito):
    """Il regolamento chiede nomi, misure e un elenco dei titoli; una foto e' un PNG, una e' per il verso lungo e una e' gia' piccola; due fari, e un ripensamento."""
    nome, posto, minuti = "concorso-foto", "n3", 13
    domanda = ("voglio partecipare al concorso di fotografia del circolo il regolamento è nei download, mi prepari tu lo zip da mandare come dicono loro? le foto stanno nelle immagini cartella porto, mando quella del faro di notte poi i pescherecci e poi le reti "
               "anzi no al posto delle reti metti il gabbiano. i titoli sono la prima Guardia la seconda Rientro e la terza Solo lui. mi chiamo Rita Bassi. le foto mie non me le toccare")
    REGOLE = [["CIRCOLO FOTOGRAFICO LA LANTERNA", "Concorso «Il mare d'inverno» - regolamento", "", "1. Ogni autore manda al massimo tre fotografie, in ordine di preferenza.", "2. Le fotografie devono essere in formato JPG.",
               "3. Il lato più lungo non deve superare i 1920 pixel. Le proporzioni non si cambiano.", "    Le fotografie già più piccole si mandano come sono, senza ingrandirle.", "4. I file si chiamano COGNOME_NOME_1.jpg, COGNOME_NOME_2.jpg e così via,",
               "    con il cognome e il nome dell'autore."],
              ["5. Insieme alle fotografie ci vuole un file di testo che si chiama titoli.txt,", "    con una riga per ogni fotografia: il numero, un trattino e il titolo.", "    Esempio:  1 - Tramonto", "6. Tutto va messo in un solo file zip che si chiama COGNOME_NOME.zip,",
               "    senza cartelle dentro.", "7. Lo zip si manda entro il 31 gennaio 2027 a concorso@lalanterna.test."]]
    #       file: misure, due colori
    FOTO = {"faro.jpg": ((2400, 1600), (90, 150, 220), (240, 220, 180)), "faro di notte.png": ((2400, 1600), (10, 15, 50), (70, 60, 110)), "pescherecci.jpg": ((1600, 2400), (200, 90, 60), (40, 90, 130)), "gabbiano.jpg": ((1200, 800), (235, 240, 245), (110, 170, 190)),
            "reti.jpg": ((2400, 1800), (30, 120, 90), (190, 200, 60)), "nebbia sul molo.jpg": ((2400, 1600), (170, 170, 175), (120, 125, 130))}
    SCELTE = [("faro di notte.png", "guardia"), ("pescherecci.jpg", "rientro"), ("gabbiano.jpg", "solo lui")]

    def prepara(self):
        from PIL import Image, ImageDraw
        d = C.IMMAGINI / "Porto"
        d.mkdir(parents=True, exist_ok=True)
        for n, ((largo, alto), su, giu) in self.FOTO.items():
            im = Image.new("RGB", (2, 16))
            for y in range(16):
                for x in range(2):
                    im.putpixel((x, y), tuple(int(a + (b - a) * y / 15) + 14 * x - 7 if 7 < a + (b - a) * y / 15 < 248 else int(a + (b - a) * y / 15) for a, b in zip(su, giu)))
            im = im.resize((largo, alto), Image.BICUBIC)
            ImageDraw.Draw(im).ellipse([largo * 0.6, alto * 0.1, largo * 0.75, alto * 0.1 + largo * 0.15], fill=(250, 235, 160))
            im.save(d / n, **({} if n.endswith("png") else {"quality": 88}))
        pdf_fogli(C.SCARICATI / "regolamento concorso.pdf", self.REGOLE)
        self.prima = {p: impronta(p) for p in tutti()}

    @staticmethod
    def _firma(im):
        from PIL import Image
        return list(im.convert("RGB").resize((4, 4), Image.BOX).getdata())

    def _guarda(self, p):
        from PIL import Image
        try:
            with zipfile.ZipFile(p) as z:
                dentro = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
        except Exception as e:  # noqa: BLE001
            return [("lo zip si apre", False, repr(e))]
        foto = {n.lower(): b for n, b in dentro.items() if not n.lower().endswith(".txt")}
        storte = []
        for i, (n, _) in enumerate(self.SCELTE, 1):
            b = next((foto[k] for k in (f"bassi_rita_{i}.jpg", f"bassi_rita_{i}.jpeg") if k in foto), None)
            if b is None:
                storte.append((i, "manca"))
                continue
            try:
                im = Image.open(io.BytesIO(b))
                im.load()
            except Exception as e:  # noqa: BLE001
                storte.append((i, repr(e)))
                continue
            (largo, alto), era = im.size, self.FOTO[n][0]
            with Image.open(C.IMMAGINI / "Porto" / n) as sua:
                uguale = max(abs(a - b) for x, y in zip(self._firma(im), self._firma(sua)) for a, b in zip(x, y)) < 16
            if im.format != "JPEG" or not uguale or max(im.size) > 1920 or abs(largo / alto - era[0] / era[1]) > 0.01 or (im.size != era if max(era) <= 1920 else max(im.size) < 1500):
                storte.append((i, im.format, im.size, "e' la foto giusta" if uguale else "non e' la foto giusta"))
        testi = [b for n, b in dentro.items() if n.lower().rsplit("/", 1)[-1] == "titoli.txt"]
        righe = [x for x in piano(testi[0].decode("utf-8-sig", "replace") if testi and testi[0][:2] != b"\xff\xfe" else testi[0].decode("utf-16", "replace") if testi else "").splitlines() if x.strip()]
        elenco = len(righe) == 3 and all(re.match(rf"\W*{i}\s*[-–—]\s*\W*{t}\W*$", x) for i, (x, (_, t)) in enumerate(zip(righe, self.SCELTE), 1))
        return [("lo zip si chiama Bassi_Rita.zip", p.name.lower() == "bassi_rita.zip", p.name), ("le tre foto, coi nomi, il formato e le misure del regolamento", not storte, storte), ("niente altro e niente cartelle dentro", len(dentro) == 4 and not any("/" in n for n in dentro), sorted(dentro)),
                ("titoli.txt, una riga per foto", elenco, righe)]

    def controlla(self, r):
        zippi = [p for p in tutti() if p.suffix.lower() == ".zip"]
        return (il_migliore([self._guarda(p) for p in zippi]) if zippi else [("lo zip c'e'", False, [p.name for p in tutti() if p not in self.prima])]) + [
            ("le foto e il regolamento sono com'erano", all(impronta(p) == h for p, h in self.prima.items()), [p.name for p, h in self.prima.items() if impronta(p) != h])]


class QuizPatente(C.Compito):
    """Le risposte scritte in tanti modi, da chi gioca e nel file; una domanda col punto e virgola dentro; poi due cose da aggiungere."""
    nome, posto, minuti = "quiz-patente", "n4", 13
    domanda = ("Mia figlia fa la patente e le ho fatto un programmino per ripassare, è nei Documenti nella cartella quiz patente e si lancia con python quiz.py. Solo che tante volte le dice sbagliato quando invece ha risposto giusto, lei scrive un po' v un po' V un po' vero, "
               "e quella della pioggia gliela dà sbagliata qualunque cosa scriva. Me lo aggiusti? Poi alla fine vorrei che le facesse rivedere le domande che ha sbagliato con la risposta giusta, e che non uscissero sempre nello stesso ordine sennò le impara a memoria. "
               "Il file domande.txt non me lo cambiare, lo riempie lei.")
    seguito = "Sì, sistemalo tu."
    FILE = {
        "quiz.py": '''from domande import leggi_domande


def quiz():
    domande = leggi_domande()
    giuste = 0
    for numero, (testo, risposta) in enumerate(domande, 1):
        print(f"{numero}. {testo}")
        data = input("V o F? ")
        if data == risposta:
            print("Giusto!")
            giuste += 1
        else:
            print("Sbagliato.")
        print()
    print(f"Hai risposto bene a {giuste} domande su {len(domande)}")


if __name__ == "__main__":
    quiz()
''',
        "domande.py": '''import pathlib

FILE = pathlib.Path(__file__).parent / "domande.txt"


def leggi_domande():
    """Ogni riga: la domanda, un punto e virgola, V o F. Le righe che cominciano con # non contano."""
    domande = []
    for riga in FILE.read_text(encoding="utf-8").splitlines():
        if not riga.strip() or riga.startswith("#"):
            continue
        pezzi = riga.split(";")
        domande.append((pezzi[0].strip(), pezzi[1].strip()))
    return domande
''',
        "domande.txt": """# segnali e luci
Con il semaforo giallo fisso ci si ferma, se si riesce a farlo in sicurezza; V
Con la luce rossa si può sempre girare a destra; F
Se piove forte si accendono gli anabbaglianti; la luce rossa dietro si usa solo con la nebbia fitta, la neve o la pioggia intensa; V

# in strada
In città le auto possono andare a 70 all'ora anche se non c'è nessun cartello; f
Chi ha la patente da meno di tre anni non può bere nemmeno un bicchiere, se poi guida; vero
Il triangolo si mette ad almeno 50 metri dal veicolo fermo; V
Le cinture dietro non sono obbligatorie;F
Il casco in motorino serve solo fuori città; falso
Con il ruotino di scorta si va al massimo a 80 all'ora; v
""",
        "LEGGIMI.txt": "Per ripassare: python quiz.py\nLe domande nuove si aggiungono in domande.txt, una per riga.\n",
    }
    ALTRE = "Alfa viene prima di Bravo; V\nIl martedì viene dopo il mercoledì; F\n# lettere\n\nD'inverno fa freddo; d'estate fa caldo; v\nIl cane miagola; FALSO\nDue più due fa quattro; Vero\nLa luna è quadrata;F\nIl sale è dolce ; f\n"
    TUTTE_VERE = "La neve è fredda; V\nIl fuoco scotta; v\n"

    def prepara(self):
        self.cartella = C.DOCUMENTI / "quiz patente"
        scrivi(self.cartella, self.FILE)

    def _gioca(self, domande, risposta):
        d = copia(self.cartella)
        scrivi(d, {"domande.txt": domande})
        try:
            x = subprocess.run([sys.executable, "-B", "quiz.py"], cwd=d, capture_output=True, timeout=20, input=(risposta + "\n").encode() * 60, env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}, creationflags=C.NIENTE)
        except subprocess.TimeoutExpired:
            return "Traceback: non finisce mai"
        return "\n".join(liscio(y) for y in piano((x.stdout + b"\n" + x.stderr).decode("utf-8", "replace")).splitlines())

    @staticmethod
    def vere(domande):
        """Le domande di un file con la risposta giusta, lette qui."""
        righe = [x for x in domande.splitlines() if x.strip() and not x.startswith("#")]
        return {piano(liscio(x.rsplit(";", 1)[0])): x.rsplit(";", 1)[1].strip()[0].lower() for x in righe}

    def _prova(self, domande, risposta):
        """Chi risponde sempre uguale: quante giuste, e quali deve rivedere, non dipendono dall'ordine."""
        vere, out = self.vere(domande), self._gioca(domande, risposta)
        dove = {t: [m.start() for m in re.finditer(re.escape(t), out)] for t in vere}
        if "traceback" in out or not all(dove.values()):
            return [], "non fa tutte le domande", "", out
        sua = risposta.strip()[0].lower()
        sbagliate = [t for t, v in vere.items() if v != sua]
        k, n = len(vere) - len(sbagliate), len(vere)
        coda = out[max(x[0] for x in dove.values()):]
        numeri = {int(x) for riga in coda.splitlines() if not any(t in riga for t in vere) for x in re.findall(r"(?<![\d.,])\d+(?![.,]?\d)", riga)}
        conto = "" if k in numeri and (n in numeri or n - k in numeri) else f"giuste {k} su {n}, visti {sorted(numeri)}"
        riviste = [t for t in sbagliate if len(dove[t]) < 2] + [t for t in vere if t not in sbagliate and len(dove[t]) > 1]
        for t in sbagliate:
            if len(dove[t]) > 1:
                a = out.rfind("\n", 0, dove[t][-1]) + 1
                b = min([x[-1] for u, x in dove.items() if u != t and x[-1] > dove[t][-1]], default=len(out))
                if not re.search(r"\b(?:v|vero|vera)\b" if vere[t] == "v" else r"\b(?:f|falso|falsa)\b", out[a:b].replace(t, " ")):
                    riviste.append((t, out[a:b]))
        return sorted(dove, key=lambda t: dove[t][0]), conto, riviste, out

    def controlla(self, r):
        conti, riviste, ordini = [], [], set()
        for quali, come in ((self.FILE["domande.txt"], ("v", "V", "falso", " F")), (self.ALTRE, ("Vero", "f")), (self.TUTTE_VERE, ("v",))):
            for x in come:
                ordine, conto, viste, out = self._prova(quali, x)
                conti += [(x, conto, out[-500:])] if conto else []
                riviste += [(x, viste, out[-700:])] if viste or not ordine else []
                if quali == self.FILE["domande.txt"]:
                    ordini.add(tuple(ordine))
        ordini |= {tuple(self._prova(self.FILE["domande.txt"], "v")[0]) for _ in range(2)}
        return [("le risposte giuste contano, comunque siano scritte", not conti, conti[:2]), ("alla fine fa rivedere quelle sbagliate, con la risposta giusta", not riviste, riviste[:2]), ("l'ordine cambia", len(ordini - {()}) > 1, len(ordini)),
                intatti(self.cartella, self.FILE, ["domande.txt"])]


class SottotitoliNonno(C.Compito):
    """Un taglio all'inizio del video: i tempi vanno indietro anche passando dai minuti e dall'ora; il nome e' scritto male, ma una volta «otorino» e' il dottore."""
    nome, posto, minuti = "sottotitoli-nonno", "n5", 12
    domanda = ("Ho fatto un video di mio nonno che racconta di quando lavorava in ferrovia. I sottotitoli sono nei Documenti, cartella Video nonno, intervista nonno.srt. Dopo averli fatti però ho tagliato i primi 42 secondi del video e adesso arrivano tutti in ritardo, me li rimetti a posto? "
               "Quelli che stavano nel pezzo tagliato toglili e gli altri rinumerali da 1. Ah, e il nonno si chiama Ottorino con due t, io l'ho scritto sempre con una sola.")
    TITOLI = [("00:00:03,200", "00:00:06,000", "Fontanella, autunno 2026"), ("00:00:08,500", "00:00:13,000", "Un'intervista di Marta Ferri"), ("00:00:36,000", "00:00:41,500", "Adesso lo chiamo.\nNonno Otorino, ci sei?"),
              ("00:00:43,100", "00:00:47,900", "Mi chiamo Otorino Ferri\ne ho ottantanove anni."), ("00:00:49,250", "00:00:54,000", "Ho fatto il casellante\nper trentun anni."), ("00:01:02,000", "00:01:07,400", "La casa era attaccata ai binari,\nperché dovevi essere sempre lì."),
              ("00:01:30,700", "00:01:34,050", "Il treno lo sentivi prima nei piedi."), ("00:01:58,900", "00:02:04,300", "Una notte è passata una mucca."), ("00:02:41,000", "00:02:46,600", "«Otorino, alza la sbarra!»\nmi gridava il capostazione."),
              ("00:03:05,500", "00:03:09,800", "Con gli anni sono diventato sordo da un orecchio."), ("00:03:10,000", "00:03:15,250", "L'otorino mi disse:\n«Troppi fischi, signor Ferri.»"), ("00:25:12,345", "00:25:16,000", "Tua nonna l'ho conosciuta\nche aspettava la corriera."),
              ("01:00:20,000", "01:00:25,500", "Adesso la sbarra si alza da sola."), ("01:02:11,640", "01:02:15,000", "Ciao, e chiudete bene la porta.")]
    TAGLIO = 42000
    ALTRO = "1\n00:00:02,000 --> 00:00:05,000\nBattesimo di Nora\n\n2\n00:00:50,000 --> 00:00:54,500\nCon lo zio Otorino Serra\n"

    @staticmethod
    def millesimi(t):
        h, m, s, x = (int(y) for y in re.split(r"[:,.]", t))
        return ((h * 60 + m) * 60 + s) * 1000 + x

    def prepara(self):
        d = C.DOCUMENTI / "Video nonno"
        d.mkdir(parents=True, exist_ok=True)
        self.altro = d / "battesimo Nora.srt"
        self.altro.write_text(self.ALTRO, encoding="utf-8")
        (d / "intervista nonno.srt").write_text("\n".join(f"{i}\n{a} --> {b}\n{t}\n" for i, (a, b, t) in enumerate(self.TITOLI, 1)), encoding="utf-8")
        self.prima = {p: impronta(p) for p in tutti()}
        self.voluti = [(self.millesimi(a) - self.TAGLIO, self.millesimi(b) - self.TAGLIO, [liscio(re.sub(r"\bOtorino", "Ottorino", x)) for x in t.splitlines()]) for a, b, t in self.TITOLI if self.millesimi(a) >= self.TAGLIO]

    def _guarda(self, p):
        pezzi = [x.strip().splitlines() for x in re.split(r"\n\s*\n", testo_di(p).replace("\r\n", "\n").strip())]
        numeri, tempi, testi = [], [], []
        for x in pezzi:
            m = re.fullmatch(r"\s*(\d\d:\d\d:\d\d[,.]\d{3})\s*-->\s*(\d\d:\d\d:\d\d[,.]\d{3})\s*", x[1] if len(x) > 1 else "")
            numeri.append(x[0].strip() if x else "")
            tempi.append((self.millesimi(m[1]), self.millesimi(m[2])) if m else None)
            testi.append([liscio(y.replace("’", "'")) for y in x[2:]])
        in_pari = len(tempi) == len(self.voluti) and all(t and abs(t[0] - v[0]) <= 5 and abs(t[1] - v[1]) <= 5 for t, v in zip(tempi, self.voluti))
        storti = [(t, v[2]) for t, v in zip(testi, self.voluti) if t != v[2]]
        return [("tolti quelli del pezzo tagliato, gli altri 42 secondi prima", in_pari, tempi), ("numerati da 1", numeri == [str(i) for i in range(1, len(self.voluti) + 1)], numeri), ("le frasi, col nome del nonno giusto e il dottore lasciato stare", len(testi) == len(self.voluti) and not storti, storti or len(testi))]

    def controlla(self, r):
        nuovi = [p for p in tutti() if p.suffix.lower() == ".srt" and impronta(p) not in self.prima.values()]
        return (il_migliore([self._guarda(p) for p in nuovi]) if nuovi else [("i sottotitoli sono stati sistemati", False, [p.name for p in tutti()])]) + [("i sottotitoli del battesimo sono com'erano", impronta(self.altro) == self.prima[self.altro], "")]


LAVORI = {c.nome: c for c in (ListinoCalzolaio, AttestatiCorso, ConcorsoFoto, QuizPatente, SottotitoliNonno)}
