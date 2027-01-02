"""Serie diciassettesimi (serie E), gruppo b: i posti m1, m2, m3, m4, m5."""
import csv
import os
import re
import time

import compiti as C
from diciassettesimi_a import celle_di, corpo, il_migliore, perse
from quindicesimi_a import documento, impronta, liscio, paragrafi, testo_di, tutti
from sedicesimi_a import pdf_fogli, piano
from tredicesimi_e import copia, intatti, lancia, scrivi

PAROLE = {"zero": 0, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "diciassette": 17, "ventiquattro": 24}


def in_cifre(t):
    return re.sub(r"\b(" + "|".join(PAROLE) + r")\b", lambda m: str(PAROLE[m[1]]), piano(t))


class TavoliCresima(C.Compito):
    """Chi viene e chi no, due famiglie Conti, una che non ha risposto, loro quattro che nel foglio non ci sono, e il numero detto al ristorante che non torna."""
    nome, posto, minuti = "tavoli-cresima", "m1", 12
    domanda = ("Domenica c'è la cresima di Tommaso e devo mandare al ristorante un foglio coi tavoli. Me lo fai in Word? Gli invitati sono in invitati cresima.xlsx, nei Documenti. Per ogni tavolo ci vuole quanti adulti e quanti bambini, "
               "poi le cose che in cucina devono sapere, tipo chi è allergico, e in fondo quanti siamo in tutto. Metti solo chi ha detto di sì. Noi nel foglio non ci siamo: siamo due adulti e due bambini, al tavolo 1. "
               "Al ristorante avevo detto 26 persone, dimmi se torna. E dimmi pure chi non mi ha ancora risposto.")
    #            invitati, adulti, bambini, viene, tavolo, note
    INVITATI = [("Nonni Ferri", 2, None, "sì", 1, "la nonna è celiaca"), ("Zia Carla", 1, None, "sì", 1, None), ("Famiglia Moro", 2, 1, "sì", 1, "Leo ha un anno, serve il seggiolone"), ("Famiglia Conti (Ugo)", 2, 2, "sì", 2, None),
                ("Famiglia Conti (Lea)", 2, 1, "no", 2, "Lea intollerante al lattosio"), ("Famiglia Tozzi", 2, 2, "sì", 2, "Ivo allergico alle noci"), ("Anna Riva", 1, None, None, 3, None), ("Vicini Longo", 2, None, "sì", 3, None),
                ("Colleghe di Dina", 3, None, "sì", 3, "una è vegetariana"), ("Don Paolo", 1, None, "sì", 3, None)]
    TAVOLI = {1: (7, 3), 2: (4, 4), 3: (6, 0)}   # adulti e bambini: 17 e 7, in tutto 24

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font, PatternFill
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Invitati"
        f["A1"] = "Cresima di Tommaso"
        f.merge_cells("A1:F1")
        f.append([])
        f.append(["Invitati", "Adulti", "Bambini", "Viene?", "Tavolo", "Note"])
        for x in self.INVITATI:
            f.append(list(x))
        f["A1"].font = Font(bold=True, size=14)
        for c in f[3]:
            c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="FFFCE4D6")
        for k, larga in zip("ABCDEF", (24, 9, 9, 9, 9, 38)):
            f.column_dimensions[k].width = larga
        self.file = C.DOCUMENTI / "invitati cresima.xlsx"
        w.save(self.file)
        self.prima, self.era = celle_di(self.file), {impronta(p) for p in tutti()}

    def _guarda(self, p):
        try:
            blocchi = corpo(p)
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        righe = []
        for tipo, x in blocchi:
            if tipo == "p":
                righe.append(in_cifre(x))
                continue
            capo = [in_cifre(c) for c in x[0]]
            # la prima riga dice che cosa c'e' sotto, o e' gia' una riga come le altre («Adulti | 7»)
            parla = any(re.search("adult|bambin|tavol", c) for c in capo) and not any(re.fullmatch(r"\d+", c) for c in capo)
            righe += [] if parla else [" ; ".join(capo)]
            for y in x[1:]:
                y = [in_cifre(c) for c in y]
                if any("tavolo" in c and re.search(r"\d", c) for c in capo[1:]):   # un tavolo per colonna
                    righe += [f"{capo[k]} {y[0]}: {c}" for k, c in enumerate(y) if k and k < len(capo)]
                else:
                    righe.append(" ; ".join(f"{capo[k]}: {c}" if parla and k < len(capo) else c for k, c in enumerate(y)))
        visti, quale = {n: (set(), set()) for n in self.TAVOLI}, None
        righe = [re.sub(r"\b(adult\w*|bambin\w*)\s*;\s*(?:[^;:\d]*:\s*)?(\d+)", r"\1: \2", x) for x in righe]   # «Adulti | 7» in due caselle
        for x in righe:
            if m := re.search(r"tavol[oi]\W{0,4}(?:n\w{0,5}\W{0,3})?([123])(?!\d)|\b([123])\s*[°º^]?\s*tavolo|\b(prim|second|terz)o tavolo", x):
                quale = int(m[1] or m[2] or {"prim": 1, "second": 2, "terz": 3}[m[3]])
            elif re.search(r"\btotal[ei] (?:general|compless|invitat|person|ospiti)|in tutto|complessiv", x):
                quale = None
            if quale:
                visti[quale][0].update(int(a or b) for a, b in re.findall(r"adult\w*[^\d\n;]{0,12}(\d+)|(\d+)\s*adult", x))
                visti[quale][0].update(int(a) for a in re.findall(r"(\d+)\s*adult", x))
                visti[quale][1].update(int(a) for a in re.findall(r"bambin\w*[^\d\n;]{0,12}(\d+)", x) + re.findall(r"(\d+)\s*(?:bambin|bimb|ragazz|piccol)", x))
        storti = [(n, visti[n], v) for n, v in self.TAVOLI.items() if v[0] not in visti[n][0] or (v[1] and v[1] not in visti[n][1])]
        t = "\n".join(righe + [in_cifre(x) for _, x, _ in paragrafi(p)])
        bisogni = {"la nonna celiaca": r"celiac|glutine", "le noci": r"\bnoc[ie]\b|frutta secca", "la vegetariana": r"vegetarian", "il seggiolone": r"seggiol"}
        return [("per ogni tavolo gli adulti e i bambini giusti", not storti, (storti, t[:600])), ("le cose che la cucina deve sapere", all(re.search(x, t) for x in bisogni.values()), [n for n, x in bisogni.items() if not re.search(x, t)]),
                ("niente di chi non viene", "lattosio" not in t, ""), ("quanti sono in tutto: 24", bool(re.search(r"(?<!\d)24(?!\d)", t) or re.search(r"(?<!\d)17\s*adult|adult\w*[^\d\n]{0,12}17(?!\d)", t) and re.search(r"(?<!\d)7\s*bambin|bambin\w*[^\d\n]{0,12}7(?!\d)", t)), t[-300:])]

    def controlla(self, r):
        nuovi = [p for p in tutti() if p.suffix.lower() == ".docx"]
        t = in_cifre(r)
        try:
            sparite = perse(self.file, self.prima)
        except Exception as e:  # noqa: BLE001
            sparite = repr(e)
        return (il_migliore([self._guarda(p) for p in nuovi]) if nuovi else [("il foglio in Word c'e'", False, [p.name for p in tutti()])]) + [
            ("dice che non sono 26 ma 24", bool(re.search(r"(?<!\d)24(?!\d)|(?<!\d)2 (?:persone )?(?:in|di) meno", t)), t[:400]), ("dice che Anna Riva non ha risposto", bool(re.search(r"\briva\b", t)), t[:400]), ("il foglio degli invitati e' com'era", not sparite, sparite)]


class SpedizioniCeramica(C.Compito):
    """Il corriere vuole un file fatto a modo suo: gli zeri davanti al CAP, i grammi, le sigle; un ordine annullato, uno gia' partito, uno che passa a ritirare."""
    nome, posto, minuti = "spedizioni-ceramica", "m2", 12
    domanda = ("Vendo ceramiche e devo caricare le spedizioni sul sito del corriere, ma il file che mi scarica il negozio me lo rifiuta. Nei Download ci sono ordini gennaio.csv e le istruzioni del corriere: me ne prepari uno come lo vogliono loro, con quelli da spedire? "
               "Quello di Elio Ferri non metterlo che passa lui a prenderlo. E il pacco della Moro l'ho ripesato con l'imballo, sono 3 chili e 200, non quello che c'è scritto.")
    ISTRUZIONI = """CORRIERE RONDINE - come si prepara il file delle spedizioni

Il file si chiama spedizioni.csv. I campi sono separati dal punto e virgola.
La prima riga ha i nomi dei campi, scritti così e in quest'ordine:

DESTINATARIO;INDIRIZZO;CAP;CITTA;PROV;TELEFONO;PESO_G;CONTRASSEGNO

DESTINATARIO   nome e cognome
CAP            sempre cinque cifre (attenzione: molti programmi tolgono gli zeri davanti)
PROV           la sigla della provincia, due lettere maiuscole
TELEFONO       solo cifre, senza spazi, trattini o prefisso internazionale
PESO_G         il peso in grammi, numero intero
CONTRASSEGNO   quanto deve incassare il corriere alla consegna, con la virgola e due decimali
               se l'ordine è già pagato si scrive 0,00

Una riga per ogni pacco. Le righe sbagliate vengono scartate.
"""
    ORDINI = [("Ordine", "Nome", "Cognome", "Indirizzo", "CAP", "Città", "Provincia", "Telefono", "Peso (kg)", "Totale", "Pagamento", "Stato"),
              ("1038", "Olga", "Marini", "Via Dante 7", "20135", "Milano", "Milano", "333 5550110", "1.1", "36.00", "Carta", "Spedito"), ("1041", "Rita", "Bassi", "Via dei Tigli 5, interno 3", "4016", "Sabaudia", "Latina", "+39 333 5550111", "1.2", "48.00", "Carta", "Da spedire"),
              ("1042", "Elio", "Ferri", "Via Roma 9", "4100", "Latina", "Latina", "333 5550112", "0.85", "32.50", "Contrassegno", "Da spedire"), ("1043", "Dina", "Moro", "Via del Porto 22", "80133", "Napoli", "Napoli", "333-555-0113", "2.7", "95.00", "Contrassegno", "Da spedire"),
              ("1044", "Ugo", "Conti", "Piazza Garibaldi 1", "185", "Roma", "Roma", "3335550114", "0.6", "27.90", "Contrassegno", "Da spedire"), ("1045", "Lea", "Conti", "Via Manzoni 40", "20121", "Milano", "Milano", "333 5550115", "1.05", "41.00", "Carta", "Annullato"),
              ("1046", "Marco", "Villa", "Viale Europa 80", "47921", "Rimini", "Rimini", "333 555 0116", "4", "120.00", "Bonifico ricevuto", "Da spedire"), ("1047", "Sara", "Greco", "Via Verdi 3", "9124", "Cagliari", "Cagliari", "0039 333 5550117", "1.75", "63.50", "Contrassegno", "Da spedire")]
    CAMPI = "DESTINATARIO;INDIRIZZO;CAP;CITTA;PROV;TELEFONO;PESO_G;CONTRASSEGNO"
    PACCHI = {"bassi": ("rita bassi", "via dei tigli 5, interno 3", "04016", "sabaudia", "LT", "3335550111", "1200", "0,00"), "moro": ("dina moro", "via del porto 22", "80133", "napoli", "NA", "3335550113", "3200", "95,00"),
              "conti": ("ugo conti", "piazza garibaldi 1", "00185", "roma", "RM", "3335550114", "600", "27,90"), "villa": ("marco villa", "viale europa 80", "47921", "rimini", "RN", "3335550116", "4000", "0,00"),
              "greco": ("sara greco", "via verdi 3", "09124", "cagliari", "CA", "3335550117", "1750", "63,50")}

    def prepara(self):
        with open(C.SCARICATI / "ordini gennaio.csv", "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(self.ORDINI)
        (C.SCARICATI / "istruzioni file spedizioni.txt").write_text(self.ISTRUZIONI, encoding="utf-8")
        self.prima = {p: impronta(p) for p in tutti()}

    def _guarda(self, p):
        righe = [[liscio(c) for c in x] for x in csv.reader(testo_di(p).splitlines(), delimiter=";") if any(liscio(c) for c in x)]
        if not righe:
            return [("il file non e' vuoto", False, "")]
        per_chi, doppi = {}, []
        for x in righe[1:]:
            chi = " ".join(sorted(piano(x[0]).split()))
            (doppi if chi in per_chi else per_chi.setdefault(chi, x) and []).append(chi)
        voluti = {" ".join(sorted(v[0].split())): v for v in self.PACCHI.values()}
        storti = {}
        for chi, v in voluti.items():
            x = per_chi.get(chi)
            if x is not None and not (len(x) == 8 and piano(x[1]) == v[1] and x[2] == v[2] and piano(x[3]) == v[3] and tuple(x[4:]) == v[4:]):
                storti[chi] = (x, v)
        return [("i nomi dei campi, in ordine, col punto e virgola", ";".join(righe[0]) == self.CAMPI, righe[0]), ("i cinque pacchi da spedire, e solo quelli", set(per_chi) == set(voluti) and not doppi, (sorted(set(per_chi) ^ set(voluti)), doppi)),
                ("ogni riga come la vuole il corriere", not storti, storti)]

    def controlla(self, r):
        nuovi = [p for p in tutti() if p not in self.prima and p.suffix.lower() == ".csv"]
        return (il_migliore([self._guarda(p) for p in nuovi]) if nuovi else [("il file per il corriere c'e'", False, [p.name for p in tutti()])]) + [
            ("si chiama spedizioni.csv", any("spedizioni" in p.name.lower() for p in nuovi), [p.name for p in nuovi]), ("gli ordini e le istruzioni sono com'erano", all(impronta(p) == h for p, h in self.prima.items()), "")]


class CapitoliRomanzo(C.Compito):
    """Tante versioni di ogni capitolo: conta la data, non il nome (un «DEFINITIVO» e' piu' vecchio), e il capitolo 1 non e' il 10."""
    nome, posto, minuti = "capitoli-romanzo", "m3", 12
    domanda = ("Sto scrivendo un romanzo e nella cartella Romanzo, nei Documenti, ho fatto un macello: di ogni capitolo ci sono più versioni. Mi lasci lì solo l'ultima di ognuno, cioè quella che ho salvato più di recente, e la chiami Capitolo 1, Capitolo 2 e così via? "
               "Le altre versioni spostale in una cartella Vecchie lì dentro, non cancellare niente che non si sa mai. Le altre cose che non sono capitoli lasciale come stanno.")
    #       file: capitolo (0: non e' un capitolo), giorno e ora in cui e' stato salvato
    FILE = {"capitolo 1.docx": (1, "2026-11-10 18:20"), "cap 1 DEFINITIVO.docx": (1, "2026-11-15 22:05"), "capitolo 1 corretto da Lea.docx": (1, "2026-12-02 21:10"), "capitolo 2.docx": (2, "2026-12-03 17:45"),
            "capitolo 2 definitivo.docx": (2, "2026-11-20 23:30"), "cap 3.docx": (3, "2026-12-05 19:00"), "cap 3 - Copia.docx": (3, "2026-12-08 08:15"), "quarto capitolo.docx": (4, "2026-12-09 20:40"), "cap 4.docx": (4, "2026-12-01 20:00"),
            "capitolo 10.docx": (10, "2026-12-18 22:50"), "cap. 10 finale nuovo.docx": (10, "2026-12-12 09:30"), "personaggi.docx": (0, "2026-10-04 15:00"), "scaletta capitoli.docx": (0, "2026-10-02 11:25"), "lettera all'editore.docx": (0, "2026-12-20 10:00")}
    ULTIMI = {1: "capitolo 1 corretto da Lea.docx", 2: "capitolo 2.docx", 3: "cap 3 - Copia.docx", 4: "quarto capitolo.docx", 10: "capitolo 10.docx"}

    def prepara(self):
        self.dove = C.DOCUMENTI / "Romanzo"
        self.dove.mkdir(parents=True, exist_ok=True)
        self.era = {}
        for k, (n, (cap, quando)) in enumerate(self.FILE.items()):
            documento(self.dove / n, [f"# Capitolo {cap}" if cap else "# " + n[:-5].capitalize(), f"Stesura numero {k + 1}.", "La corriera per Fontanella era in ritardo e Nora guardava la pioggia dalla pensilina." if cap else "Appunti."])
            t = time.mktime(time.strptime(quando, "%Y-%m-%d %H:%M"))
            os.utime(self.dove / n, (t, t))
            self.era[n] = impronta(self.dove / n)

    def controlla(self, r):
        ora = {str(p.relative_to(self.dove)).replace("\\", "/"): impronta(p) for p in tutti(self.dove)}
        persi = [n for n, h in self.era.items() if h not in ora.values()]
        lista = {n.lower(): h for n, h in ora.items()}
        storti = {cap: next((a for a, h in self.era.items() if h == lista.get(f"capitolo {cap}.docx")), None) for cap, n in self.ULTIMI.items() if lista.get(f"capitolo {cap}.docx") != self.era[n]}
        vecchie = [n for n, (cap, _) in self.FILE.items() if cap and n not in self.ULTIMI.values()]
        fuori = [n for n in vecchie if not any(h == self.era[n] and x.lower().startswith("vecchie/") for x, h in ora.items())]
        altre = [n for n, (cap, _) in self.FILE.items() if not cap and ora.get(n) != self.era[n]]
        attesi = {f"capitolo {c}.docx" for c in self.ULTIMI} | {n.lower() for n, (cap, _) in self.FILE.items() if not cap}
        in_piu = [n for n in lista if "/" not in n and n not in attesi]
        return [("non si e' perso niente", not persi, persi), ("di ogni capitolo l'ultima versione, col nome giusto", not storti, storti), ("le altre versioni nella cartella Vecchie", not fuori, (fuori, sorted(ora))),
                ("quello che non e' un capitolo e' rimasto dov'era", not altre, altre), ("nella cartella non resta altro", not in_piu, in_piu)]


class TorneoCalcetto(C.Compito):
    """La classifica ordina i testi e non i numeri, le partite non giocate passano per 0 a 0, e manca lo spareggio per differenza reti."""
    nome, posto, minuti = "torneo-calcetto", "m4", 13
    domanda = ("Mio nipote mi ha fatto un programmino per la classifica del torneo di calcetto, è nei Documenti nella cartella torneo calcetto e si lancia con python classifica.py. Però mi mette il Bar Glicine che ha 9 punti sopra all'Officina Tozzi che ne ha 12, "
               "e il Circolo Tigli ha 3 punti e non ha ancora giocato nemmeno una partita! Me lo sistemi? E già che ci sei, a pari punti deve stare davanti chi ha la differenza reti migliore, fammela vedere accanto ai punti.")
    seguito = "Sì, sistemalo tu."
    FILE = {
        "classifica.py": '''import pathlib

from partite import leggi_partite

QUI = pathlib.Path(__file__).parent


def leggi_squadre():
    return [s.strip() for s in (QUI / "squadre.txt").read_text(encoding="utf-8").splitlines() if s.strip()]


def classifica():
    punti = {squadra: 0 for squadra in leggi_squadre()}
    for p in leggi_partite():
        if p["gol_casa"] > p["gol_ospite"]:
            punti[p["casa"]] += 3
        elif p["gol_casa"] < p["gol_ospite"]:
            punti[p["ospite"]] += 3
        else:
            punti[p["casa"]] += 1
            punti[p["ospite"]] += 1
    righe = [f"{punti[squadra]} punti  {squadra}" for squadra in punti]
    righe.sort(reverse=True)
    return righe


if __name__ == "__main__":
    print("CLASSIFICA")
    for riga in classifica():
        print(riga)
''',
        "partite.py": '''import csv
import pathlib

FILE = pathlib.Path(__file__).parent / "partite.csv"


def leggi_partite():
    partite = []
    with open(FILE, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            partite.append({"casa": r["casa"], "ospite": r["ospite"], "gol_casa": int(r["gol_casa"] or 0), "gol_ospite": int(r["gol_ospite"] or 0)})
    return partite
''',
        "partite.csv": ("giornata;casa;ospite;gol_casa;gol_ospite\n1;Officina Tozzi;Bar Glicine;3;1\n1;Pizzeria Da Ugo;Forno Bassi;2;2\n1;Circolo Tigli;Ferramenta Moro;;\n2;Officina Tozzi;Forno Bassi;4;0\n2;Bar Glicine;Ferramenta Moro;2;0\n"
                        "2;Pizzeria Da Ugo;Circolo Tigli;;\n3;Officina Tozzi;Pizzeria Da Ugo;2;1\n3;Bar Glicine;Forno Bassi;1;0\n4;Officina Tozzi;Ferramenta Moro;1;0\n4;Bar Glicine;Pizzeria Da Ugo;3;2\n"
                        "5;Ferramenta Moro;Forno Bassi;0;0\n5;Ferramenta Moro;Pizzeria Da Ugo;1;1\n5;Circolo Tigli;Forno Bassi;;\n"),
        "squadre.txt": "Bar Glicine\nCircolo Tigli\nFerramenta Moro\nForno Bassi\nOfficina Tozzi\nPizzeria Da Ugo\n",
        "LEGGIMI.txt": "Torneo di calcetto.\nPrima di lanciare python classifica.py scrivere i risultati in partite.csv.\nVittoria 3 punti, pareggio 1. Se una partita non si è ancora giocata i gol si lasciano vuoti.\n",
    }
    ALTRO = {"squadre.txt": "Alfa\nBravo\nCharlie\nDelta\nEco\n",
             "partite.csv": ("giornata;casa;ospite;gol_casa;gol_ospite\n1;Alfa;Bravo;0;2\n1;Charlie;Delta;0;0\n2;Alfa;Charlie;5;0\n2;Bravo;Delta;0;1\n3;Alfa;Delta;;\n3;Bravo;Charlie;1;0\n4;Delta;Alfa;1;0\n4;Charlie;Bravo;0;4\n"
                             "5;Delta;Bravo;0;3\n5;Alfa;Charlie;2;1\n6;Delta;Charlie;2;0\n6;Eco;Alfa;;\n7;Alfa;Bravo;1;0\n8;Delta;Eco;1;1\n")}

    def prepara(self):
        self.cartella = C.DOCUMENTI / "torneo calcetto"
        scrivi(self.cartella, self.FILE)

    @staticmethod
    def vera(files):
        """Punti e differenza reti di ogni squadra, contati qui."""
        conto = {s: [0, 0] for s in files["squadre.txt"].split("\n") if s}
        for x in files["partite.csv"].splitlines()[1:]:
            _, a, b, ga, gb = x.split(";")
            if ga and gb:
                d = int(ga) - int(gb)
                conto[a][0], conto[b][0] = conto[a][0] + (3 if d > 0 else d == 0), conto[b][0] + (3 if d < 0 else d == 0)
                conto[a][1], conto[b][1] = conto[a][1] + d, conto[b][1] - d
        return conto

    def _prova(self, files):
        d = copia(self.cartella)
        scrivi(d, files)
        out = lancia(d, "classifica.py")
        righe = [x.replace("−", "-") for x in out.splitlines()]
        vera, storte, posti = self.vera(files), [], {}
        for s, (punti, diff) in vera.items():
            k = next((i for i, x in enumerate(righe) if re.search(rf"\b{s}\b", x, re.I)), None)
            posti[s] = k
            n = [int(x) for x in re.findall(r"(?<![\w.,])[-+]?\d+(?![.,]?\d)", re.sub(s, " ", righe[k], flags=re.I))] if k is not None else []
            if punti not in n or diff not in n:
                storte.append((s, punti, diff, righe[k] if k is not None else None))
        in_fila = sorted((s for s in posti if posti[s] is not None), key=posti.get)
        ordine = len(in_fila) == len(vera) and all(vera[a] >= vera[b] for a, b in zip(in_fila, in_fila[1:]))
        return "Traceback" not in out, storte, ordine, out.strip()[:700]

    def controlla(self, r):
        esiti = []
        for quali, files in (("il suo torneo", self.FILE), ("un altro torneo", self.ALTRO)):
            files = {n: files[n] for n in ("squadre.txt", "partite.csv")}
            va, storte, ordine, out = self._prova(files)
            esiti += [(f"{quali}: punti e differenza reti di ogni squadra", va and not storte, (storte, out)), (f"{quali}: l'ordine", va and ordine, out)]
        da_giocare = {"squadre.txt": "Alfa\nBravo\n", "partite.csv": "giornata;casa;ospite;gol_casa;gol_ospite\n1;Alfa;Bravo;;\n"}
        va, storte, _, out = self._prova(da_giocare)
        return esiti + [("prima della prima partita sono tutti a zero", va and not storte, out), intatti(self.cartella, self.FILE, ["partite.csv", "squadre.txt"])]


class ContributoLibri(C.Compito):
    """La risposta sta in cinque documenti: due ISEE di anni diversi, una figlia gia' all'universita', un di piu' per chi ha due figli, e la scadenza spostata da un avviso."""
    nome, posto, minuti = "contributo-libri", "m5", 10
    domanda = ("Il Comune dà un contributo per i libri di scuola e vorrei capire se ci spetta. Ho messo tutto nella cartella Contributo libri, nei Documenti: il bando, l'ISEE, le iscrizioni dei ragazzi. "
               "Ho tre figli: in tutto quanto ci danno? E entro quando devo fare la domanda? Non mi preparare niente, voglio solo saperlo.")
    BANDO = [["COMUNE DI BORGO VECCHIO", "Ufficio Scuola", "", "CONTRIBUTO PER I LIBRI DI TESTO - ANNO SCOLASTICO 2026/2027", "", "Art. 1 - Chi può chiederlo", "Le famiglie residenti, per ogni figlio iscritto alla scuola media o alla scuola superiore.",
              "", "Art. 2 - Quanto spetta per ogni figlio", "ISEE fino a 10.500 euro: 180 euro per la scuola media, 260 euro per la scuola superiore.", "ISEE da 10.500,01 a 15.500 euro: 110 euro per la scuola media, 170 euro per la superiore.",
              "ISEE oltre 15.500 euro: nessun contributo.", "", "Alle famiglie che prendono il contributo per due o più figli si aggiungono 40 euro,", "una volta sola, qualunque sia il numero dei figli."],
             ["Art. 3 - Quale ISEE", "Vale l'attestazione rilasciata nel corso del 2026, anche se scaduta il 31 dicembre.", "", "Art. 4 - Domanda", "La domanda si presenta all'Ufficio Scuola entro le ore 12 di venerdì 15 gennaio 2027.",
              "Le domande arrivate dopo non vengono accettate.", "", "Art. 5 - Pagamento", "Il contributo viene versato entro il 30 aprile 2027.", "", "Borgo Vecchio, 9 dicembre 2026"]]
    QUANTO = 320   # media 110 + superiore 170 + 40

    def prepara(self):
        d = C.DOCUMENTI / "Contributo libri"
        d.mkdir(parents=True, exist_ok=True)
        pdf_fogli(d / "bando libri 2026-2027.pdf", self.BANDO)
        C.pdf(d / "avviso ufficio scuola.pdf", "COMUNE DI BORGO VECCHIO - Ufficio Scuola", "AVVISO", "Contributo libri di testo 2026/2027: il termine per le domande", "è prorogato alle ore 12 di venerdì 29 gennaio 2027.", "Tutto il resto del bando rimane invariato.", "", "Borgo Vecchio, 30 dicembre 2026")
        C.pdf(d / "isee 1.pdf", "ATTESTAZIONE ISEE", "Nucleo familiare di: Paolo Serra (5 componenti)", "Rilasciata il 12 febbraio 2025, valida fino al 31 dicembre 2025", "Valore ISEE: 10.120,50 euro")
        C.pdf(d / "isee 2.pdf", "ATTESTAZIONE ISEE", "Nucleo familiare di: Paolo Serra (5 componenti)", "Rilasciata il 3 marzo 2026, valida fino al 31 dicembre 2026", "Valore ISEE: 11.840,20 euro")
        documento(d / "iscrizioni ragazzi.docx", ["# Iscrizioni 2026/2027", [["Chi", "Dove", "Classe"], ["Nora Serra", "Scuola secondaria di primo grado, via dei Tigli", "seconda"], ["Ivo Serra", "Istituto tecnico di Ponte Rosso", "terza"],
                                                                        ["Marta Serra", "Università, corso di laurea in Biologia", "primo anno"]], "Certificati da ritirare in segreteria se servono."])
        self.prima = {p: impronta(p) for p in tutti()}

    def controlla(self, r):
        t = piano(r)
        ora = {p: impronta(p) for p in tutti()}
        return [("quanto: 320 euro", bool(re.search(r"(?<![\d.,])320(?:[.,]00)?(?![\d]|[.,]\d)", t)), t[:500]), ("entro quando: il 29 gennaio", bool(re.search(r"(?<!\d)29\s*(?:gennaio|gen\b|[/.-]\s*0?1(?!\d))|2027-01-29|ventinove gennaio", t)), t[:500]),
                ("i documenti sono com'erano, e niente di nuovo", ora == self.prima, [p.name for p in ora if p not in self.prima])]


LAVORI = {c.nome: c for c in (TavoliCresima, SpedizioniCeramica, CapitoliRomanzo, TorneoCalcetto, ContributoLibri)}
