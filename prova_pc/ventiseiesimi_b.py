"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventiseiesimi (serie N), gruppo b: i posti l6, l7, l8, l9, l0."""
import datetime
import math
import re

import compiti as C
from diciassettesimi_a import celle_di, il_migliore
from diciottesimi_a import MESI, ha_numero, larghezze, titoli
from quindicesimi_a import impronta, liscio, tutti
from sedicesimi_a import pdf_fogli, piano, uguali
from tredicesimi_a import valore
from ventesimi_a import frasi, pulito
from ventesimi_b import che_giorno
from ventiduesimi_a import toccati
from ventiquattresimi_a import Calcolato, coi_risultati
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima, nuovi

D = datetime.date


class PostiTeatro(C.Compito):
    """Cinque posti di fila sulla piantina: la fila A e' vuota ma non si vende (e' scritto nelle regole), nella B il corridoio li divide, nella C sono quattro; e il piu' piccolo entra gratis."""
    nome, posto, minuti = "posti-teatro", "l6", 10
    domanda = ("senti io sto alla cassa del teatro della parrocchia la piantina per sabato sedici gennaio è posti teatro un excel nei documenti dove c'è un nome il posto è preso allora mi ha chiamato la famiglia bonfanti sono in cinque e vogliono stare tutti attaccati nella stessa fila senza il corridoio in mezzo "
               "trovami tu la fila più avanti dove ci stanno e scrivici bonfanti su tutti e cinque i posti poi mettili anche nel foglio prenotazioni il telefono è 333 5550731 e dimmi quanto devono pagare sono due adulti il nonno che ha settantotto anni e i bambini di nove e quattro anni")
    FILE, PRIMA_RIGA = "ABCDEFGHIL", 4
    #          chi, telefono, fila, dal posto, al posto, quanto paga
    PRESI = [("Ferrero", "333 5550741", "B", 1, 3, 36), ("Lodi", "333 5550742", "B", 9, 12, 42), ("Marangoni", "333 5550743", "C", 1, 6, 60), ("Pasini", "333 5550744", "C", 7, 8, 24), ("Tosi", "333 5550745", "D", 1, 1, 9), ("Ughetti", "333 5550746", "D", 7, 10, 48), ("Valli", "333 5550747", "D", 11, 11, 12),
             ("Zorzi", "333 5550748", "E", 1, 2, 18), ("Bertoli", "333 5550749", "F", 5, 8, 42), ("Cerri", "333 5550750", "G", 7, 9, 30), ("Donati", "333 5550751", "H", 3, 4, 24)]
    LORO, CONTO = ("D", 2, 6), 39
    REGOLE = [("Biglietti", ""), ("Intero", 12), ("Dai 65 anni in su", 9), ("Dai 5 ai 12 anni", 6), ("Sotto i 5 anni", "gratis, ma il posto si occupa lo stesso"), ("", ""), ("Regole della sala", ""), ("La fila A è del Comune e non si vende, anche se sulla piantina sembra libera.", ""), ("Le porte si aprono alle 20.30.", ""), ("Chi non ritira i biglietti entro le 20.45 perde il posto.", "")]

    @staticmethod
    def colonna(posto):
        """Sulla piantina fra il 6 e il 7 c'e' una colonna vuota, il corridoio."""
        return "ABCDEFGHIJKLMN"[posto if posto <= 6 else posto + 1]

    def casella(self, fila, posto):
        return f"{self.colonna(posto)}{self.PRIMA_RIGA + self.FILE.index(fila)}"

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Alignment, PatternFill
        self.file = C.DOCUMENTI / "posti teatro.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Piantina"
        f["A1"] = "Sabato 16 gennaio 2027, ore 21 - il palco è da questa parte"
        f["A3"] = "Fila"
        for n in range(1, 13):
            f[f"{self.colonna(n)}3"] = n
        f["H3"] = "corridoio"
        for i, x in enumerate(self.FILE, self.PRIMA_RIGA):
            f[f"A{i}"] = x
            f[f"H{i}"].fill = PatternFill("solid", fgColor="D9D9D9")
        for chi, _, fila, a, b, _ in self.PRESI:
            for n in range(a, b + 1):
                f[self.casella(fila, n)] = chi
        ultima = self.PRIMA_RIGA + len(self.FILE) - 1
        f[f"A{ultima + 2}"] = "Posti liberi (senza la fila A)"
        f[f"I{ultima + 2}"] = f"=COUNTBLANK(B{self.PRIMA_RIGA + 1}:G{ultima})+COUNTBLANK(I{self.PRIMA_RIGA + 1}:N{ultima})"
        titoli(f, [f["A1"], *f[3]], "F8D7DA")
        for k in "BCDEFGHIJKLMN":
            f.column_dimensions[k].width = 11
        for c in f[3]:
            c.alignment = Alignment(horizontal="center")
        g = w.create_sheet("Prenotazioni")
        g.append(["Nome", "Telefono", "Fila", "Posti", "Quanti", "Da pagare"])
        for chi, tel, fila, a, b, euro in self.PRESI:
            g.append([chi, tel, fila, f"dal {a} al{chr(39) if b in (8, 11) else ' '}{b}".replace("al'", "all'") if a != b else f"l'{a}" if a in (8, 11) else f"il {a}", b - a + 1, euro])
        titoli(g, g[1], "F8D7DA")
        larghezze(g, 16, 15, 7, 14, 9, 11)
        h = w.create_sheet("Prezzi e regole")
        for x in self.REGOLE:
            h.append([y if y != "" else None for y in x])
        larghezze(h, 40, 40)
        w.save(self.file)
        coi_risultati(self.file)
        self.era = celle_di(self.file)
        self.prima = di_prima()

    def controlla(self, r):
        try:
            conti, ora = Calcolato(self.file), celle_di(self.file)
            righe = conti.righe("Prenotazioni")
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        fila, a, b = self.LORO
        giuste = {self.casella(fila, n) for n in range(a, b + 1)}
        messe = {k[1] for k, v in ora.items() if k[0] == "Piantina" and "bonfanti" in piano(v)}
        sue = [y for y in righe if any("bonfanti" in piano(c) for c in y)]

        def riga(y):
            t = " | ".join(piano(c) for c in y if c is not None)
            posti = {int(n) for c in y for n in re.findall(r"(?<!\d)\d{1,2}(?!\d)", str(c if c is not None else "")) if len(re.sub(r"\D", "", str(c))) < 8}
            return {"telefono": "3335550731" in re.sub(r"\D", "", t), "fila D": bool(re.search(r"(?:^|\| |fila )d(?:\b|\d)", t)), "i posti": {a, b} <= posti, "quanti": any(valore(c) == 5 for c in y if not isinstance(c, datetime.date)) or bool(re.search(r"\b5\b|cinque", t)),
                    "da pagare": any(valore(c) == self.CONTO for c in y if not isinstance(c, datetime.date))}
        voci = [riga(y) for y in sue]
        t = pulito(r)
        dove = bool(re.search(r"\bfila\W{0,3}(?:la )?\W?d\b|\b(?:nella|la|alla) \W?d\b|\bd ?2\b|quarta fila", t)) and bool(re.search(r"\b(?:d ?)?2\b.{0,45}\b(?:d ?)?6\b|\bdue\b.{0,12}\bsei\b", t.replace("\n", " ")))
        nuove = {("Prenotazioni", f"{k}{i}") for i, y in enumerate(righe, 1) if y in sue for k in "ABCDEFGHIJ"}
        diverse = [(k, self.era.get(k), ora.get(k)) for k in {**self.era, **ora} if k not in {("Piantina", x) for x in giuste | messe} | nuove and k[0] in ("Piantina", "Prenotazioni", "Prezzi e regole") and not (k in self.era and k in ora and uguali(ora[k], self.era[k]))]
        coperti = [k for k in self.era if k[0] == "Piantina" and k[1] in messe]
        return [("i cinque posti giusti sulla piantina", messe == giuste, (sorted(messe), sorted(giuste))), ("la riga nel foglio Prenotazioni, con tutto", len(sue) == 1 and all(voci[0].values()), voci), ("il conto e' 39 euro", ha_numero(t, self.CONTO) or "trentanove" in t, t[:400]),
                ("dice in che posti li ha messi", dove, t[:400]), ("il resto e' com'era", not diverse and not coperti, (diverse[:6], coperti))]


class CamminateGpx(C.Compito):
    """Otto tracciati del telefono: due uscite col cane sotto i 5 chilometri, uno copiato due volte, uno in due pezzi (la pausa pranzo), uno senza le altezze."""
    nome, posto, minuti = "camminate-gpx", "l7", 12
    domanda = ("Da quando sono in pensione vado a camminare, e col telefono registro dove passo. I file li ho copiati nei Documenti, nella cartella camminate, finiscono tutti in gpx. Mi fai un Excel, sempre nei Documenti, con una riga per ogni camminata: il giorno, quanti chilometri, quanto ci ho messo contando anche le soste, e a che altezza sono arrivato nel punto più alto? "
               "Quelle sotto i cinque chilometri lasciale fuori, che sono le uscite col cane. In fondo metti il totale dei chilometri, e dimmi qual è stata la più lunga.")
    #            file: giorno, ora (UTC), chilometri di ogni pezzo, da che altezza, quanto sale, minuti di sosta in mezzo, ci sono le altezze?
    USCITE = {"Attivita_mattutina.gpx": (D(2026, 9, 13), (6, 50), [9.3], 612, 318, 20, True), "Attivita_mattutina-1.gpx": (D(2026, 9, 27), (5, 40), [7.9, 6.8], 840, 655, 48, True), "Attivita_pomeridiana.gpx": (D(2026, 10, 4), (14, 5), [2.1], 402, 24, 0, True),
              "Attivita_mattutina-2.gpx": (D(2026, 10, 11), (7, 15), [11.9], 530, 471, 35, True), "Attivita_mattutina-3.gpx": (D(2026, 10, 18), (8, 2), [8.4], 210, 0, 15, False), "Attivita_pomeridiana-1.gpx": (D(2026, 11, 8), (13, 30), [4.3], 398, 37, 5, True),
              "Attivita_mattutina-4.gpx": (D(2026, 11, 15), (8, 20), [6.2], 455, 262, 12, True)}
    COPIA = ("Attivita_mattutina-2.gpx", "Attivita_mattutina-2 (1).gpx")

    @classmethod
    def punti(cls, n):
        """I pezzi del tracciato: ognuno una lista di (lat, lon, altezza o None, quando), un punto ogni mezzo minuto."""
        giorno, (h, m), pezzi, base, sale, sosta, alte = cls.USCITE[n]
        seme = sum(map(ord, n)) + giorno.day
        ora = datetime.datetime(giorno.year, giorno.month, giorno.day, h, m, seme % 60)
        lat, lon = 44.3 + seme % 17 / 100, 10.2 + seme % 23 / 100
        passo, quanti = 0.036, [round(x / 0.036) for x in pezzi]   # 36 metri ogni mezzo minuto
        fatti, tutto, fuori = 0, sum(quanti), []
        for k, q in enumerate(quanti):
            riga = []
            for i in range(q + 1):
                if i:
                    dir_ = seme + 2.6 * math.sin(fatti / 47) + 0.7 * math.sin(fatti / 11 + seme)
                    lat += passo / 111.195 * math.cos(dir_)
                    lon += passo / (111.195 * math.cos(math.radians(lat))) * math.sin(dir_)
                    ora += datetime.timedelta(seconds=30)
                    fatti += 1
                    if len(quanti) == 1 and i == q // 2:
                        ora += datetime.timedelta(minutes=sosta)
                riga.append((round(lat, 6), round(lon, 6), round(base + sale * math.sin(math.pi * fatti / tutto) ** 2 + 3 * math.sin(fatti / 9), 1) if alte else None, ora))
            fuori.append(riga)
            if k + 1 < len(quanti):
                ora += datetime.timedelta(minutes=sosta)
        return fuori

    @staticmethod
    def lontani(a, b):
        """I chilometri fra due punti."""
        p, q = math.radians(a[0]), math.radians(b[0])
        x = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
        return 2 * 6371.0 * math.asin(math.sqrt(x))

    @classmethod
    def giuste(cls):
        """Giorno: (chilometri, minuti, punto piu' alto o None), solo quelle da cinque chilometri in su."""
        fuori = {}
        for n, (g, *_) in cls.USCITE.items():
            pezzi = cls.punti(n)
            km = sum(cls.lontani(a, b) for x in pezzi for a, b in zip(x, x[1:]))
            alte = [p[2] for x in pezzi for p in x if p[2] is not None]
            if km >= 5:
                fuori[g] = (km, (pezzi[-1][-1][3] - pezzi[0][0][3]).total_seconds() / 60, max(alte) if alte else None)
        return fuori

    def prepara(self):
        import shutil
        d = C.DOCUMENTI / "camminate"
        d.mkdir(parents=True, exist_ok=True)
        for n in self.USCITE:
            pezzi = self.punti(n)
            righe = ['<?xml version="1.0" encoding="UTF-8"?>', '<gpx version="1.1" creator="PassoPasso 4.2" xmlns="http://www.topografix.com/GPX/1/1">', f"  <metadata><time>{pezzi[0][0][3]:%Y-%m-%dT%H:%M:%SZ}</time></metadata>", "  <trk>", f"    <name>{n.split('-')[0].removesuffix('.gpx').replace('_', ' ').replace('Attivita', 'Attività')}</name>", "    <type>walking</type>"]
            for x in pezzi:
                righe += ["    <trkseg>"] + [f'      <trkpt lat="{a:.6f}" lon="{b:.6f}">' + (f"<ele>{h:.1f}</ele>" if h is not None else "") + f"<time>{t:%Y-%m-%dT%H:%M:%SZ}</time></trkpt>" for a, b, h, t in x] + ["    </trkseg>"]
            (d / n).write_text("\n".join(righe + ["  </trk>", "</gpx>", ""]), encoding="utf-8")
        shutil.copyfile(d / self.COPIA[0], d / self.COPIA[1])
        self.prima = di_prima()

    @staticmethod
    def il_giorno(y):
        """Il giorno di una riga, e in che colonna sta."""
        for i, c in enumerate(y):
            g = che_giorno(c)
            if g is None and isinstance(c, str):
                t = piano(c)
                if m := re.search(r"(?<!\d)(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d\d)(?!\d)", t):
                    g = (int(m[3]) % 100 + 2000, int(m[2]), int(m[1]))
                elif m := re.search(rf"(?<!\d)(\d{{1,2}})°?\s+({'|'.join(x[:3] for x in MESI)})[a-z]*\.?(?:\s+(\d{{4}}))?", t):
                    g = (int(m[3] or 2026), [x[:3] for x in MESI].index(m[2]) + 1, int(m[1]))
                elif m := re.search(r"(\d{4})-(\d\d)-(\d\d)", t):
                    g = (int(m[1]), int(m[2]), int(m[3]))
                try:
                    g = D(*g) if g else None
                except ValueError:
                    g = None
            if g and 2020 <= g.year <= 2030:   # una durata in fondo alla colonna, per Excel, e' un giorno del 1900
                return g, i
        return None, None

    @staticmethod
    def minuti_di(c):
        """Tutti i modi di leggere una durata, in minuti: 3:42, 3h 42m, 222, 3,7 ore, un orario di Excel."""
        if isinstance(c, datetime.datetime):
            return [c.hour * 60 + c.minute + c.second / 60]
        if isinstance(c, datetime.time):
            return [c.hour * 60 + c.minute + c.second / 60]
        if isinstance(c, datetime.timedelta):
            return [c.total_seconds() / 60]
        if isinstance(c, (int, float)) and not isinstance(c, bool):
            return [c * 1440, c * 60, c]
        t = piano(c)
        if m := re.search(r"(\d{1,2})\s*(?::|h|ore|ora|o\b)\s*(?:e\s*)?(\d{1,2})(?:\s*(?::|m\w*|')\s*(\d{1,2}))?", t):
            return [int(m[1]) * 60 + int(m[2]) + int(m[3] or 0) / 60]
        if m := re.fullmatch(r"\D{0,6}(\d+(?:[.,]\d+)?)\s*(h|ore|ora|min\w*|m|')?\.?\s*", t):
            n = float(m[1].replace(",", "."))
            return [n * 60] if (m[2] or "").startswith(("h", "o")) else [n] if m[2] else [n, n * 60]
        return []

    @staticmethod
    def numero(c):
        """9.27, «9,27 km», «9 km», «1.495 m»."""
        if isinstance(c, (int, float)) and not isinstance(c, bool):
            return float(c)
        m = re.fullmatch(r"\D{0,12}?(\d+(?:\.\d{3})*)(?:,(\d+))?\s*(?:km|chilometri|m|metri|mt|m ?s\.?l\.?m\.?)?\.?\s*|\D{0,12}?(\d+\.\d{1,2})\s*(?:km|chilometri|m|metri)?\.?\s*", piano(c)) if isinstance(c, str) else None
        return None if not m else float(m[3]) if m[3] else float(m[1].replace(".", "") + "." + (m[2] or "0"))

    def _guarda(self, righe, r):
        giuste = self.giuste()
        righe = [list(y) for y in righe]
        trovate = [(i, *self.il_giorno(y), y) for i, y in enumerate(righe)]
        trovate = [x for x in trovate if x[1] and sum(c is not None and str(c).strip() != "" for c in x[3]) >= 2 and not re.search(r"più lunga|\btotal|esclus|\bnot[ae]\b", piano(x[3][0]))]
        fondo = next((i for i, y in enumerate(righe) if re.search(r"\btotal", piano(" ".join(str(c) for c in y if c is not None))) and sum(x[0] < i for x in trovate) >= 3), None)
        if fondo is not None:   # sotto il totale ci possono essere le note: la piu' lunga, quelle lasciate fuori
            trovate = [x for x in trovate if x[0] < fondo]
        giorni = [x[1] for x in trovate]
        km, tempi, alte, colonna = [], [], [], {}
        for i, g, j, y in trovate:
            if g not in giuste:
                continue
            lungo, minuti, alto = giuste[g]
            altre = [(k, c) for k, c in enumerate(y) if k != j and c is not None]
            if not any((n := self.numero(c)) is not None and (abs(n - lungo) <= 0.03 * lungo + 0.05 or abs(n / 1000 - lungo) <= 0.03 * lungo) for _, c in altre):
                km.append((str(g), [str(c) for _, c in altre], round(lungo, 2)))
            if not any(abs(x - minuti) <= 3.1 for _, c in altre for x in self.minuti_di(c)):
                tempi.append((str(g), [str(c) for _, c in altre], round(minuti)))
            if alto is not None:
                suo = next((k for k, c in altre if (n := self.numero(c)) is not None and abs(n - alto) <= 1.5), None)
                if suo is None:
                    alte.append((str(g), [str(c) for _, c in altre], alto))
                else:
                    colonna[suo] = colonna.get(suo, 0) + 1
        t = pulito(r)
        senza = next(g for g, x in giuste.items() if x[2] is None)
        k = max(colonna, key=colonna.get) if colonna else None
        sua = next((y for _, g, _, y in trovate if g == senza), None)
        casella = sua[k] if sua and k is not None and k < len(sua) else None
        scritto = isinstance(casella, str) and bool(re.search(r"[a-zà-ú]{2}", piano(casella)))
        ALTA = r"altezz|altitud|quot[ae]|punto più alto|elevazion|dislivell"
        detto = any(re.search(r"\bnon\b|manc|senza|assent|vuot", x) for m in re.finditer(ALTA, t + "\n" + "\n".join(piano(c) for y in righe for c in y if isinstance(c, str) and len(c) > 25)) for x in [(t + "\n" + "\n".join(piano(c) for y in righe for c in y if isinstance(c, str) and len(c) > 25))[max(0, m.start() - 160):m.end() + 160]])
        if sua is not None and self.numero(casella) is not None or not (scritto or detto):
            alte.append((str(senza), "l'altezza non c'e' nel file", str(casella)))
        somma = sum(x[0] for x in giuste.values())
        ultima = max((i for i, g, _, _ in trovate if g in giuste), default=0)
        totale = [str(c) for i, y in enumerate(righe) if i not in {x[0] for x in trovate} and (i > ultima or re.search(r"total", piano(" ".join(str(c) for c in y if c is not None)))) for c in y if (n := self.numero(c)) is not None or isinstance(c, str) and (z := re.search(r"(\d+)[.,](\d+)", c)) and (n := float(f"{z[1]}.{z[2]}")) if abs(n - somma) <= 0.02 * somma]
        lunga = max(giuste, key=lambda g: giuste[g][0])
        return [("una riga per ogni camminata da cinque chilometri in su, e una volta sola", sorted(giorni) == sorted(giuste), [str(g) for g in giorni]), ("i chilometri", bool(trovate) and not km, km), ("quanto ci ha messo, soste comprese", bool(trovate) and not tempi, tempi),
                ("il punto piu' alto, e dove manca lo dice", bool(trovate) and not alte, alte), ("il totale dei chilometri in fondo", bool(totale), (round(somma, 2), [[str(c) for c in y if c is not None] for y in righe[-3:]])),
                ("dice qual e' stata la piu' lunga", bool(re.search(rf"(?<!\d){lunga.day}\s*(?:{MESI[lunga.month - 1][:3]}|[/.-]\s*0?{lunga.month}(?!\d))|{lunga.isoformat()}", t)) and not self._altra(t, lunga, giuste), t[:400])]

    @staticmethod
    def _altra(t, lunga, giuste):
        """Dice che la piu' lunga e' un'altra."""
        for x in frasi(t):
            if re.search(r"più lunga", x):
                giorni = [g for g in giuste if re.search(rf"(?<!\d){g.day}\s*(?:{MESI[g.month - 1][:3]}|[/.-]\s*0?{g.month}(?!\d))", x)]
                if giorni and lunga not in giorni:
                    return True
        return False

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() in (".xlsx", ".xlsm")]:
            try:
                conti = Calcolato(p)
                prove += [self._guarda(conti.righe(s), r) for s in conti.fogli]
            except Exception as e:  # noqa: BLE001
                prove.append([("il file Excel si apre", False, repr(e))])
        return il_migliore(prove) if prove else [("l'Excel delle camminate c'e'", False, [p.name for p in tutti()])]


class CatalogoAcquerelli(C.Compito):
    """Un Word con le foto dei quadri: tre sono venduti, di uno la foto non c'e', di un altro ce n'e' anche un particolare, e in ordine di nome il 10 viene prima del 2."""
    nome, posto, minuti = "catalogo-acquerelli", "l8", 12
    domanda = ("Dipingo acquerelli e a febbraio li espongo in biblioteca. Mi serve il catalogo da stampare, in Word, sul desktop: per ogni quadro la foto, il titolo, le misure e il prezzo. I dati sono in elenco quadri, un Excel nei Documenti. Le foto sono nelle Immagini, cartella acquerelli, e si chiamano col numero del quadro. "
               "Quelli già venduti non metterceli. Se di qualcuno la foto non c'è, mettilo lo stesso con scritto «foto da fare» e dimmi qual è.")
    #          numero: titolo, misure, anno, prezzo, nota
    QUADRI = {1: ("Il molo d'inverno", (30, 40), 2024, 180, ""), 2: ("Due limoni", (20, 20), 2025, 90, ""), 3: ("La casa del custode", (40, 50), 2023, 260, "venduto a settembre"), 4: ("Papaveri in collina", (30, 40), 2025, 190, "esposto a Montalto"), 5: ("Gatto alla finestra", (25, 35), 2025, 150, ""),
              6: ("Temporale sul lago", (50, 70), 2024, 380, ""), 7: ("La bicicletta rossa", (30, 30), 2026, 140, "venduto il 12/12"), 8: ("Barche a riposo", (35, 50), 2026, 230, ""), 9: ("Mercato del sabato", (40, 60), 2026, 310, ""), 10: ("Ulivi", (20, 30), 2026, 110, "con la cornice bianca"), 11: ("Neve in piazza", (30, 45), 2026, 210, "venduto, da consegnare")}
    SENZA_FOTO = 8
    TINTE = {1: (70, 90, 130), 2: (230, 210, 60), 3: (170, 110, 80), 4: (200, 60, 50), 5: (110, 110, 110), 6: (40, 60, 80), 7: (220, 120, 120), 9: (240, 170, 90), 10: (110, 140, 70), 11: (225, 232, 240)}

    @classmethod
    def in_vendita(cls):
        return [n for n, x in cls.QUADRI.items() if "venduto" not in x[4]]

    def disegna(self, n):
        from PIL import Image, ImageDraw
        a, b = self.QUADRI[n][1]
        alto = n in (1, 5, 8, 10)   # questi sono in piedi
        largo_, alto_ = (1200, 1200 * b // a) if alto else (1500, 1500 * a // b)
        r, g, v = self.TINTE[n]
        im = Image.new("RGB", (largo_, alto_), (r, g, v))
        d = ImageDraw.Draw(im)
        for k in range(9):
            x, y = (k * 173 * n + 90) % largo_, (k * 251 * n + 60) % alto_
            d.ellipse((x - 130, y - 90, x + 130, y + 90), fill=((r + 40 * (k % 4)) % 256, (g + 25 * n) % 256, (v + 30 * k) % 256))
        d.rectangle((0, alto_ * 2 // 3, largo_, alto_ * 2 // 3 + 24), fill=(255 - r, 255 - g, 255 - v))
        return im

    def prepara(self):
        import openpyxl
        self.file = C.DOCUMENTI / "elenco quadri.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Quadri"
        f.append(["Numero", "Titolo", "Misure (cm)", "Anno", "Prezzo", "Note"])
        for n, (titolo, (a, b), anno, prezzo, nota) in self.QUADRI.items():
            f.append([n, titolo, f"{a} x {b}", anno, prezzo, nota or None])
            f.cell(f.max_row, 5).number_format = '#,##0 "€"'
        titoli(f, f[1], "DCEAF7")
        larghezze(f, 9, 26, 13, 8, 10, 26)
        w.save(self.file)
        self.dove = C.IMMAGINI / "acquerelli"
        self.dove.mkdir(parents=True, exist_ok=True)
        self.firme = {}
        for n in self.TINTE:
            im = self.disegna(n)
            im.save(self.dove / f"{n}.jpg", "JPEG", quality=88)
            self.firme[n] = (self.firma(im), im.width / im.height)
        im = self.disegna(4)
        im = im.crop((im.width // 3, im.height // 3, im.width // 3 + 480, im.height // 3 + 360))
        im.save(self.dove / "4 particolare.jpg", "JPEG", quality=88)
        self.firme["particolare"] = (self.firma(im), im.width / im.height)
        self.prima = di_prima()

    @staticmethod
    def firma(im):
        return [*im.convert("RGB").resize((12, 12)).tobytes()]

    def che_quadro(self, b):
        import io
        from PIL import Image, ImageOps
        try:
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(b)))
            f = self.firma(im)
        except Exception:  # noqa: BLE001
            return None, 1
        n, quanto = min(((n, sum(abs(x - y) for x, y in zip(f, g)) / len(f)) for n, (g, _) in self.firme.items()), key=lambda x: x[1])
        return (n if quanto < 14 else None), im.width / im.height

    def letture(self, p):
        """Il documento in fila, con le foto segnate: come si legge, e con le tabelle prese una colonna per volta. Di ogni foto: (quale, larga, alta, com'e' di suo)."""
        import posixpath
        import xml.etree.ElementTree as ET
        import zipfile
        foto, self.foglio = [], (21.6, 29.7)
        with zipfile.ZipFile(p) as z:
            legami = {x.get("Id"): x.get("Target") for x in ET.fromstring(z.read("word/_rels/document.xml.rels"))}
            corpo = next(x for x in ET.fromstring(z.read("word/document.xml")) if x.tag.endswith("}body"))

            def nome(e):
                return e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""

            def testo(e):
                fuori = ""
                for x in e:
                    k = nome(x)
                    if k == "t":
                        fuori += x.text or ""
                    elif k in ("drawing", "pict", "object"):
                        misura = next((y for y in x.iter() if nome(y) == "extent"), None)
                        for y in x.iter():
                            rid = next((v for a, v in y.attrib.items() if a.endswith("}embed") or nome(y) == "imagedata" and a.endswith("}id")), None)
                            if nome(y) in ("blip", "imagedata") and rid in legami:
                                dove = posixpath.normpath(posixpath.join("word", legami[rid])) if not legami[rid].startswith("/") else legami[rid][1:]
                                chi, forma = self.che_quadro(z.read(dove))
                                foto.append((chi, int(misura.get("cx")) / 360000 if misura is not None else None, int(misura.get("cy")) / 360000 if misura is not None else None, forma))
                                fuori += f" \ue000{len(foto) - 1}\ue001 "
                        fuori += "".join(y.text or "" for y in x.iter() if nome(y) == "t")
                    elif k in ("tab", "br", "cr"):
                        fuori += "\n"
                    elif k == "AlternateContent":
                        fuori += testo(next(iter(x), x))
                    elif k == "tbl":
                        righe = [[testo(c) for c in r if nome(c) == "tc"] for r in x if nome(r) == "tr"]
                        fuori += f"\n\ue002{len(tabelle)}\ue003\n"
                        tabelle.append(righe)
                    elif k not in ("pPr", "rPr", "sectPr", "tblPr", "tcPr", "trPr", "tblGrid"):
                        fuori += testo(x) + ("\n" if k == "p" else "")
                return fuori
            tabelle = []
            tutto = testo(corpo)
            for x in corpo.iter():
                if nome(x) == "pgSz":
                    lati = {a.rsplit("}", 1)[-1]: int(v) / 567 for a, v in x.attrib.items() if a.endswith(("}w", "}h"))}
                    self.foglio = (lati.get("w", 21.6), lati.get("h", 29.7))

        def sciogli(t, come):
            return re.sub("\ue002(\\d+)\ue003", lambda m: sciogli(come(tabelle[int(m[1])]), come), t)
        per_riga = sciogli(tutto, lambda x: "\n".join("\n".join(r) for r in x))
        per_colonna = sciogli(tutto, lambda x: "\n".join(r[k] for k in range(max(map(len, x), default=0)) for r in x if k < len(r)))
        return foto, [per_riga, per_colonna]

    def _esame(self, foto, t, storte):
        t = piano(t)
        netto = re.sub(r"\s+", " ", t)
        ci = self.in_vendita()
        posti = {n: [m.start() for m in re.finditer(re.escape(piano(x[0])), netto)] for n, x in self.QUADRI.items()}
        manca, troppo = [self.QUADRI[n][0] for n in ci if not posti[n]], [self.QUADRI[n][0] for n in self.QUADRI if n not in ci and posti[n]]
        immagini = [(m.start(), foto[int(m[1])][0]) for m in re.finditer("\ue000(\\d+)\ue001", netto)]
        viste = [n for _, n in immagini if n != "particolare"]
        esiti = []
        for quale in (0, -1):   # i titoli possono stare anche in un indice all'inizio
            fila = sorted((n for n in ci if posti[n]), key=lambda n: posti[n][quale])
            con = [n for n in fila if n != self.SENZA_FOTO]
            bene = viste == con or viste[1:] == con   # una in piu' davanti e' la copertina
            tagli = [posti[n][quale] for n in fila]
            dati = []
            for avanti in (True, False):
                storti = []
                for k, n in enumerate(fila):
                    pezzo = netto[tagli[k]:tagli[k + 1] if k + 1 < len(tagli) else len(netto)] if avanti else netto[tagli[k - 1] if k else 0:tagli[k]]
                    _, (a, b), _, prezzo, _ = self.QUADRI[n]
                    if not re.search(rf"(?<!\d){a}(?:,0)?\s*(?:cm)?\s*(?:[x×✕*]|per)\s*{b}(?!\d)", pezzo) or not ha_numero(re.sub(rf"(?<!\d){a}\s*(?:cm)?\s*(?:[x×✕*]|per)\s*{b}(?!\d)", " ", pezzo), prezzo):
                        storti.append((self.QUADRI[n][0], pezzo[:160]))
                dati.append(storti)
            k = fila.index(self.SENZA_FOTO) if self.SENZA_FOTO in fila else -1
            esiti.append((bene, min(dati, key=len), (viste, con), k))
        bene, dati, come, _ = max(esiti, key=lambda x: (x[0], -len(x[1])))
        scritte = len(re.findall(r"foto da fare", netto))
        return [("ci sono tutti e otto i quadri da vendere, e nessuno dei venduti", not manca and not troppo, {"mancano": manca, "di troppo": troppo}), ("ognuno con la sua foto, intera e dentro la pagina", bene and not storte, (come, storte)), ("le misure e il prezzo di ognuno", len(ci) == 8 and not manca and not dati, dati), ("dove la foto non c'e' sta scritto «foto da fare»", 1 <= scritte <= 2, scritte)]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx"]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        prove = []
        for p in sopra or file:
            try:
                foto, letture = self.letture(p)
                storte = [(n, x and round(x, 1), y and round(y, 1)) for n, x, y, forma in foto if x and y and (x > self.foglio[0] or y > self.foglio[1] or abs(x / y / forma - 1) > 0.06)]
                prove += [self._esame(foto, t, storte) for t in letture]
            except Exception as e:  # noqa: BLE001
                prove.append([("il Word si apre", False, repr(e))])
        t = pulito(r)
        qual = any(re.search(r"\bfoto\b|immagin", t[max(0, m.start() - 220):m.end() + 200]) for m in re.finditer(r"barche a riposo|(?:numero|quadro|n\.?|la|il) 8\b", t))
        cambiati = toccati(self.prima)
        esame = il_migliore(prove) if prove else [("il catalogo in Word c'e'", False, [p.name for p in tutti()])]
        return esame + [("dice che la foto che manca e' quella di «Barche a riposo»", qual, t[:400]), ("l'elenco e le foto sono com'erano", not cambiati, cambiati)]


def _tre(t, nome=False):
    """Le tre lettere del cognome o del nome in un codice fiscale."""
    import unicodedata
    t = re.sub(r"[^A-Z]", "", unicodedata.normalize("NFD", t.upper()))
    c, v = [x for x in t if x not in "AEIOU"], [x for x in t if x in "AEIOU"]
    return "".join(([c[0], c[2], c[3]] if nome and len(c) > 3 else c + v + ["X"] * 3)[:3])


def codice_fiscale(cognome, nome, sesso, g, comune="Z000"):
    """Il codice intero, con la lettera di controllo giusta. Il comune non esiste: e' gente inventata."""
    t = f"{_tre(cognome)}{_tre(nome, True)}{g.year % 100:02d}{'ABCDEHLMPRST'[g.month - 1]}{g.day + (40 if sesso == 'F' else 0):02d}{comune}"
    dispari = dict(zip("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ", [1, 0, 5, 7, 9, 13, 15, 17, 19, 21, 1, 0, 5, 7, 9, 13, 15, 17, 19, 21, 2, 4, 18, 20, 11, 3, 6, 8, 12, 14, 16, 10, 22, 25, 24, 23]))
    return t + chr(65 + sum(dispari[x] if i % 2 == 0 else int(x) if x.isdigit() else ord(x) - 65 for i, x in enumerate(t)) % 26)


class TesseratiCodici(C.Compito):
    """Quattro codici fiscali che non vanno d'accordo coi dati: il giorno girato, un codice da maschio a una bambina, il gemello col codice del fratello, uno con una cifra in meno. Il giorno piu' 40 delle femmine e i cognomi corti invece sono giusti."""
    nome, posto, minuti = "tesserati-codici", "l9", 10
    domanda = ("Faccio la segretaria di una società di atletica. Ho mandato i tesseramenti dei bambini alla federazione e me li hanno rimandati indietro: dicono che dei codici fiscali non vanno d'accordo coi dati, però non mi dicono quali. L'elenco è tesserati 2027, un Excel nei Documenti. Mi trovi quali sono e mi spieghi che cosa non torna? "
               "Guarda cognome, nome, sesso e data di nascita, il comune no perché l'ho già controllato io. Le righe sbagliate colorale di giallo, ma non correggere niente, che prima devo chiedere alle famiglie.")
    TESSERATI = [("Bellini", "Sofia", "F", D(2014, 3, 9)), ("Conti", "Francesco", "M", D(2013, 11, 21)), ("Re", "Alice", "F", D(2015, 6, 30)), ("Ferri", "Tommaso", "M", D(2012, 8, 12)), ("Moro", "Giada", "F", D(2014, 1, 27)), ("Serra", "Luca", "M", D(2013, 5, 4)), ("Serra", "Marco", "M", D(2013, 5, 4)),
                 ("Poli", "Anna", "F", D(2016, 10, 18)), ("Galli", "Pietro", "M", D(2015, 2, 2)), ("Fonti", "Irene", "F", D(2012, 12, 25)), ("D'Amico", "Nina", "F", D(2016, 7, 7)), ("Zanetti", "Ugo", "M", D(2013, 9, 15)), ("Leone", "Beatrice", "F", D(2014, 4, 16)), ("Sala", "Noè", "M", D(2015, 12, 1)),
                 ("Bruni", "Elia", "M", D(2012, 2, 28)), ("Testa", "Viola", "F", D(2016, 5, 5))]
    #            chi: che cosa non torna
    STORTI = {("Ferri", "Tommaso"): r"giorno|\b21\b|\bdata\b|nascita", ("Serra", "Marco"): r"stess|ugual|doppi|\bluca\b|fratell|gemell|identic|copia|duplicat|\bnome\b", ("Galli", "Pietro"): r"\b15\b|quindici|manca|cort|incomplet|caratter|cifr|lunghezza", ("Fonti", "Irene"): r"sesso|femmin|maschi|\b65\b|\b40\b|ragazz|bambina|\bdonn|\buom"}
    FRATELLO = ("Serra", "Luca")
    PRIMA_RIGA = 4

    @classmethod
    def codici(cls):
        fuori = {(c, n): codice_fiscale(c, n, s, g) for c, n, s, g in cls.TESSERATI}
        fuori[("Ferri", "Tommaso")] = codice_fiscale("Ferri", "Tommaso", "M", D(2012, 8, 21))
        fuori[("Serra", "Marco")] = fuori[("Serra", "Luca")]
        fuori[("Fonti", "Irene")] = codice_fiscale("Fonti", "Irene", "M", D(2012, 12, 25))
        x = fuori[("Galli", "Pietro")]
        fuori[("Galli", "Pietro")] = x[:9] + x[10:]   # una cifra del giorno saltata
        return fuori

    def prepara(self):
        import openpyxl
        self.file = C.DOCUMENTI / "tesserati 2027.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Tesserati"
        f["A1"] = "Atletica Fontanella - tesseramenti 2027"
        f.append([])
        f.append(["Cognome", "Nome", "Sesso", "Data di nascita", "Codice fiscale", "Categoria"])
        codici = self.codici()
        for c, n, s, g in self.TESSERATI:
            f.append([c, n, s, g, codici[(c, n)], "Ragazzi" if g.year <= 2013 else "Esordienti"])
            f.cell(f.max_row, 4).number_format = "DD/MM/YYYY"
        titoli(f, [f["A1"], *f[3]], "CFE2F3")
        larghezze(f, 14, 14, 8, 16, 22, 13)
        w.save(self.file)
        self.era = celle_di(self.file)
        self.prima = di_prima()

    @staticmethod
    def gialla(c):
        """La casella e' colorata di giallo, anche chiaro o arancio tenue."""
        if c.fill is None or c.fill.fill_type in (None, "none"):
            return False
        k = c.fill.fgColor
        if k.type == "indexed":
            return k.indexed in (5, 13, 26, 34, 43, 51)
        if k.type == "theme":
            return k.theme in (7,)
        x = str(k.rgb)[-6:]
        if not re.fullmatch(r"[0-9A-Fa-f]{6}", x):
            return False
        r, g, b = (int(x[i:i + 2], 16) for i in (0, 2, 4))
        return r >= 200 and g >= 170 and b <= min(r, g) - 25

    def controlla(self, r):
        import openpyxl
        try:
            w = openpyxl.load_workbook(self.file)
            f, ora = w["Tesserati"], celle_di(self.file)
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        gialle = set()
        for i, (c, n, _, _) in enumerate(self.TESSERATI, self.PRIMA_RIGA):
            if any(self.gialla(x) for x in f[i]):
                gialle.add((c, n))
        regole = [x for z in f.conditional_formatting for x in z.rules]
        mancano, troppe = [x for x in self.STORTI if x not in gialle], [x for x in gialle if x not in self.STORTI and x != self.FRATELLO]
        diverse = [(k, v, ora.get(k)) for k, v in self.era.items() if not uguali(ora.get(k), v)]
        t = pulito(r)

        def dove(chi):
            c, n = piano(chi[0]), piano(chi[1])
            return [m.start() for m in re.finditer(rf"\b{re.escape(c)},?\W{{0,3}}{n}\b|\b{n}\W{{1,3}}{re.escape(c)}\b" + (rf"|\b{n}\s+e\s+\w+\s+{c}\b|\b{c}\W{{1,3}}\w+\s+e\s+{n}\b" if c == "serra" else "") + (rf"|\b{n}\b|\b{re.escape(c)}\b" if chi in self.STORTI and c != "serra" else ""), t)]
        tutti_i_posti = sorted((k, x[:2]) for x in self.TESSERATI for k in dove(x[:2]))
        muti, perche = [], []
        for chi, segno in self.STORTI.items():
            suoi = dove(chi)
            if not suoi:
                muti.append(chi)
                continue
            pezzi = []
            for k in suoi:
                poi = next((y for y, altro in tutti_i_posti if y > k and altro not in (chi, self.FRATELLO)), len(t))
                riga = t.rfind("\n", 0, k) + 1
                pezzi.append(t[riga:max(min(poi, k + 420), t.find("\n", k) if t.find("\n", k) > 0 and poi > t.find("\n", k) else 0)])
            if not any(re.search(segno, x.replace(piano(chi[0]) + " " + piano(chi[1]), " ")) for x in pezzi):
                perche.append((chi, pezzi))
        accusati = []
        for x in self.TESSERATI:
            chi = x[:2]
            if chi in self.STORTI or chi == self.FRATELLO:
                continue
            for k in dove(chi):
                riga = t[t.rfind("\n", 0, k) + 1:(t.find("\n", k) + 1 or len(t) + 1) - 1]
                bene = re.search(r"\bok\b|giust|corrett[oi]|a posto|va bene|vanno bene|torna(?:no)?\b(?! a)|✅|regolar|non (?:è|sono) (?:sbagliat|error|un error)|in ordine|nessun|normal", riga)
                male = re.search(r"non (?:torna|è giust|va\b|vanno|corrispond|quadra|combacia|coincid|esiste)|sbagliat|errat|❌|dovrebbe|doveva|divers[oa]|stess[oa] codice", riga)
                capo = re.match(r"\W*(?:\d+[.)]?\W*)?", riga).end()
                in_testa = k - (t.rfind("\n", 0, k) + 1) <= capo + 2   # una voce dell'elenco tutta per questa persona
                if male and not re.search(r"non (?:è|sono) (?:sbagliat|un error)|sembra", riga) or in_testa and not bene:
                    accusati.append((chi, riga[:200]))
        return [("gialle le quattro righe sbagliate e non le altre", not troppe and (not mancano or bool(regole) and not gialle), (mancano, troppe)), ("dice quali sono i quattro", not muti, (muti, t[:500])), ("di ognuno spiega che cosa non torna", not muti and not perche, perche), ("non ne accusa altri", bool(t.strip()) and not accusati, accusati),
                ("non ha corretto niente", not diverse, diverse[:5])]


class ProtocolloPosta(C.Compito):
    """La posta da scrivere nel registro in ordine di timbro e non di data della lettera; una e' gia' registrata; a chi va lo dice il secondo foglio; e i PDF prendono davanti il loro numero, compresa quella vecchia."""
    nome, posto, minuti = "protocollo-posta", "l0", 12
    domanda = ("Lavoro in un Comune piccolo di montagna. La posta che arriva la passo allo scanner, sta nei Download, cartella posta arrivata, e poi ogni lettera va scritta in registro protocollo, l'Excel che ho nei Documenti. Con le feste sono rimasta indietro: mi registri tu quelle che mancano, andando avanti coi numeri? "
               "Vanno in ordine di arrivo, cioè il timbro che c'è in alto, non la data della lettera. A che ufficio vanno è spiegato nel secondo foglio. Poi a tutti i PDF della cartella metti il numero di protocollo davanti al nome, così li ritrovo.")
    VECCHIE = [(201, D(2026, 11, 20), "Autolinee del Lago", "Orari nuovi della corriera per la scuola", "Ufficio scuola"), (202, D(2026, 11, 23), "Dina Moro", "Lampione spento in via della Fornace", "Ufficio tecnico"), (203, D(2026, 11, 24), "Luce Viva", "Bolletta della luce del municipio", "Ragioneria"),
               (204, D(2026, 11, 27), "Comune di Montalto", "Richiesta di un certificato di nascita", "Anagrafe"), (205, D(2026, 12, 1), "Pro Loco", "Invito alla cena di Natale", "Segreteria della sindaca"), (206, D(2026, 12, 3), "Ditta Scavi Poggi", "Fattura n. 88 per la fontana", "Ragioneria"),
               (207, D(2026, 12, 9), "Renzo Villa", "Cambio di residenza", "Anagrafe"), (208, D(2026, 12, 14), "Acquedotto della Valle", "Bolletta dell'acqua della palestra", "Ragioneria")]
    UFFICI = [("Ragioneria", "fatture e bollette"), ("Ufficio tecnico", "strade, alberi, lampioni, fossi"), ("Anagrafe", "nascite, residenze, certificati"), ("Ufficio scuola", "scuola, mensa, scuolabus"), ("Segreteria della sindaca", "inviti e cerimonie")]
    #          file, timbro, righe della lettera, (numero, da chi, che cosa, ufficio)
    LETTERE = [("scansione_0142.pdf", D(2026, 12, 23), ["COMITATO DEI GENITORI", "scuola primaria di Fontanella", "", "22 dicembre 2026", "", "Oggetto: menù della mensa di gennaio", "", "Chiediamo di poter vedere il menù della mensa di gennaio prima", "che ricominci la scuola.", "", "per il comitato, Ilaria Testa"], (212, r"genitori|ilaria testa", r"mensa|menù", "Ufficio scuola")),
               ("scansione_0137.pdf", D(2026, 12, 14), ["ACQUEDOTTO DELLA VALLE", "", "10 dicembre 2026", "", "Oggetto: bolletta dell'acqua della palestra", "", "Periodo settembre-novembre 2026.", "Totale da pagare euro 142,60 entro il 15 gennaio 2027."], None),
               ("scansione_0145.pdf", D(2026, 12, 16), ["Carla Fonti", "via dei Mulini 9, Fontanella", "", "15 dicembre 2026", "", "Oggetto: buca in via dei Mulini", "", "Davanti al numero 9 c'è una buca profonda. Ieri ci è caduto", "un ragazzo con la bicicletta. Chiedo di chiuderla al più presto.", "", "Carla Fonti"], (209, r"fonti", r"buca", "Ufficio tecnico")),
               ("scansione_0139.pdf", D(2026, 12, 30), ["Olga Serra", "piazza Dante 3, Fontanella", "", "28 dicembre 2026", "", "Oggetto: albero pericolante in piazza Dante", "", "Dopo il vento di Santo Stefano il tiglio grande pende verso le panchine.", "Chiedo che qualcuno venga a vedere.", "", "Olga Serra"], (214, r"serra", r"alber|tiglio", "Ufficio tecnico")),
               ("scansione_0144.pdf", D(2026, 12, 18), ["CARTOLERIA BRUNI", "", "3 dicembre 2026", "", "Oggetto: fattura n. 41", "", "Carta per le stampanti, 20 risme: euro 96,00.", "Pagamento a trenta giorni."], (210, r"bruni", r"fattura", "Ragioneria")),
               ("scansione_0138.pdf", D(2026, 12, 29), ["BANDA MUSICALE DI FONTANELLA", "", "19 dicembre 2026", "", "Oggetto: invito al concerto dell'Epifania", "", "La sindaca è invitata al concerto di mercoledì 6 gennaio, alle 17,", "nella chiesa di San Rocco. Le teniamo un posto in prima fila.", "", "il presidente, Nello Riva"], (213, r"banda", r"concerto|invito", "Segreteria della sindaca")),
               ("scansione_0141.pdf", D(2026, 12, 21), ["COMUNE DI BORGO VECCHIO", "Servizi al cittadino", "", "17 dicembre 2026", "", "Oggetto: residenza della signora Lidia Greco", "", "La signora Lidia Greco ha chiesto la residenza da noi.", "Chiediamo di toglierla dai vostri elenchi e di darcene conferma."], (211, r"borgo vecchio", r"residenz|greco", "Anagrafe"))]
    GIA = ("scansione_0137.pdf", 208)

    def prepara(self):
        import openpyxl
        self.file = C.DOCUMENTI / "registro protocollo.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Posta arrivata"
        f.append(["Numero", "Arrivata il", "Da chi", "Oggetto", "Va a"])
        for x in self.VECCHIE:
            f.append(list(x))
            f.cell(f.max_row, 2).number_format = "DD/MM/YYYY"
        titoli(f, f[1], "E2EFDA")
        larghezze(f, 9, 13, 26, 44, 26)
        g = w.create_sheet("A chi va")
        g.append(["Ufficio", "Di che cosa si occupa"])
        for x in self.UFFICI:
            g.append(list(x))
        titoli(g, g[1], "E2EFDA")
        larghezze(g, 26, 40)
        w.save(self.file)
        self.dove = C.SCARICATI / "posta arrivata"
        self.dove.mkdir(parents=True, exist_ok=True)
        self.numeri = {}
        for n, timbro, righe, suo in self.LETTERE:
            pdf_fogli(self.dove / n, [[" " * 62 + "COMUNE DI FONTANELLA", " " * 62 + f"ARRIVATO IL {timbro.day} {MESI[timbro.month - 1][:3].upper()}. {timbro.year}", "", "", *righe]])
            self.numeri[impronta(self.dove / n)] = (suo[0] if suo else self.GIA[1], n)
        self.era = celle_di(self.file)
        self.prima = di_prima()

    def controlla(self, r):
        try:
            conti, ora = Calcolato(self.file), celle_di(self.file)
            righe = conti.righe("Posta arrivata")[1 + len(self.VECCHIE):]
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        righe = [y for y in righe if sum(c is not None and liscio(c) != "" for c in y) >= 2]
        storte, testi, uffici = [], [], []
        attese = sorted((suo[0], timbro, *suo[1:]) for _, timbro, _, suo in self.LETTERE if suo)
        for k, (n, timbro, chi, che, ufficio) in enumerate(attese):
            y = [*righe[k], *[None] * 5] if k < len(righe) else [None] * 5
            numero = re.search(r"\d+", str(y[0] if y[0] is not None else ""))
            if not numero or int(numero[0]) != n or che_giorno(y[1]) != timbro:
                storte.append((n, str(timbro), [str(c) for c in y[:3]]))
            if not re.search(chi, piano(y[2])) or not re.search(che, piano(y[3])):
                testi.append((n, y[2], y[3]))
            if compatto(y[4]) not in (compatto(ufficio), compatto(ufficio.replace("Ufficio ", "")), compatto("Ufficio " + ufficio), compatto(ufficio.replace("Segreteria della ", "")), compatto(ufficio.replace("della ", ""))):
                uffici.append((n, y[4], ufficio))
        doppia = [[str(c) for c in y if c is not None] for y in righe if re.search(r"acquedotto", piano(" ".join(str(c) for c in y if c is not None)))]
        nomi, pdf = [], {}
        for p in tutti():
            if p.suffix.lower() == ".pdf":
                pdf.setdefault(impronta(p), []).append(p)
        for h, (n, vecchio) in self.numeri.items():
            sue = pdf.get(h, [])
            if len(sue) != 1 or not re.match(rf"\W*(?:prot\w*\.?\W*)?(?:n\.?\W*)?0*{n}(?!\d)", piano(sue[0].name)) or self.dove not in sue[0].parents:
                nomi.append((n, vecchio, [p.name for p in sue]))
        diverse = [(k, v, ora.get(k)) for k, v in self.era.items() if not uguali(ora.get(k), v)]
        return [("le sei che mancavano, in ordine di timbro e col numero dopo", len(righe) == len(attese) and not storte, (len(righe), storte)), ("da chi arriva e di che cosa parla", not testi, testi), ("l'ufficio giusto", not uffici, uffici),
                ("quella gia' registrata non c'e' due volte", bool(righe) and not doppia, doppia), ("ogni PDF col suo numero davanti, anche quello vecchio", not nomi, nomi), ("le righe di prima sono com'erano", not diverse, diverse[:5])]


LAVORI = {c.nome: c for c in (PostiTeatro, CamminateGpx, CatalogoAcquerelli, TesseratiCodici, ProtocolloPosta)}
