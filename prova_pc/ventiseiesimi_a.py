"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventiseiesimi (serie N), gruppo a: i posti j6, j7, j8, j9, j0."""
import datetime
import re

import compiti as C
from diciassettesimi_a import celle_di, corpo, il_migliore
from diciottesimi_a import ha_data, larghezze, titoli
from quindicesimi_a import W, documento, liscio, paragrafi, tutti
from sedicesimi_a import pdf_fogli, piano, uguali
from tredicesimi_a import valore
from ventesimi_a import frasi, pulito
from ventiduesimi_a import toccati
from ventiquattresimi_a import Calcolato
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima, nuovi

D = datetime.date


class VerificaFilaB(C.Compito):
    """Una verifica da rimescolare: «tutte le altre» deve restare in fondo (lo dice la richiesta), una domanda parla di «quella qui sopra» e deve venirle subito dopo, la testata dice ancora fila A, e le soluzioni vanno rifatte."""
    nome, posto, minuti = "verifica-fila-b", "j6", 12
    domanda = ("Insegno scienze alle medie e giovedì ho la verifica in seconda C, è verifica corpo umano, un Word nei Documenti. Però nei banchi stanno attaccati e copiano. Mi prepari anche la fila B, in un altro Word? Le stesse domande ma in un altro ordine, e mescola anche le risposte dentro ogni domanda, però dove c'è «tutte le altre» quella lasciala per ultima sennò non ha senso. "
               "La fila A non toccarla. E scrivimi qui le soluzioni della fila B: quelle della A sono in soluzioni fila A, sempre lì.")
    #          domanda, come si riconosce, risposte, quella giusta
    DOMANDE = [("Quanti sono i denti di un adulto, contando quelli del giudizio?", r"\bdenti\b", ["28", "32", "24", "36"], 1),
               ("Quale organo pompa il sangue in tutto il corpo?", r"\bpompa\b", ["Il fegato", "I polmoni", "Il cuore", "Lo stomaco"], 2),
               ("Qual è l'osso più lungo del corpo?", r"osso più lungo", ["L'omero", "La tibia", "Il radio", "Il femore"], 3),
               ("E l'osso della domanda qui sopra, dove si trova?", r"dove|in (?:che|quale) parte", ["Nella coscia", "Nel braccio", "Nella schiena", "Nel piede"], 0),
               ("Che cosa trasporta il sangue?", r"trasporta", ["L'ossigeno", "Il nutrimento", "Le sostanze di scarto", "Tutte le altre"], 3),
               ("Dove passa l'ossigeno dall'aria al sangue?", r"dall'aria al sangue", ["Nella trachea", "Negli alveoli", "Nel naso", "Nella laringe"], 1),
               ("Quali cellule difendono il corpo dalle infezioni?", r"difendono", ["I globuli bianchi", "I globuli rossi", "Le piastrine", "I neuroni"], 0),
               ("Che cosa fa il diaframma?", r"diaframma", ["Fa digerire", "Fa battere il cuore", "Fa muovere l'aria nei polmoni", "Tiene dritta la schiena"], 2)]
    SOPRA, LEGATA, ULTIMA = 2, 3, (4, 3)   # la domanda dell'osso, quella che ne parla, e la risposta che resta in fondo
    TESTATA, PIEDE = "Scuola media Rodari - Scienze - Fila A", "Buon lavoro!"

    def prepara(self):
        self.file = C.DOCUMENTI / "verifica corpo umano.docx"
        blocchi = ["# Verifica di scienze: il corpo umano", "Classe 2C          Nome ______________________          Data ____________", "Metti una crocetta sulla risposta giusta. Ogni domanda vale un punto."]
        for i, (testo, _, risposte, _) in enumerate(self.DOMANDE, 1):
            blocchi += [f"**{i}. {testo}**", *(f"{x}) {y}" for x, y in zip("ABCD", risposte)), ""]
        documento(self.file, blocchi, self.TESTATA, self.PIEDE)
        (C.DOCUMENTI / "soluzioni fila A.txt").write_text("Verifica corpo umano, 2C\nsoluzioni della fila A\n\n" + "".join(f"{i} - {'ABCD'[g]}\n" for i, (_, _, _, g) in enumerate(self.DOMANDE, 1)) + "\nOtto giuste: 10. Una in meno: un voto in meno.\n", encoding="utf-8")
        self.prima = di_prima()

    @classmethod
    def leggi(cls, p):
        """Le domande nell'ordine in cui stanno: (quale, il testo che c'e' davanti, [(lettera scritta o None, quale risposta)])."""
        quale = {compatto(x): (q, k) for q, (_, _, risposte, _) in enumerate(cls.DOMANDE) for k, x in enumerate(risposte)}
        pezzi = []
        for che, x in corpo(p):
            for riga in ([x] if che == "p" else [c for y in x for c in y]):
                for z in riga.split("\n"):
                    pezzi += [y.strip() for y in re.split(r"(?<![\w'’])(?=\(?[A-D][).]\s*\S)|(?<![\w'’])(?=\(?[a-d]\)\s*\S)", z) if y and y.strip()]
        fuori, davanti, sola = [], [], None
        for x in pezzi:
            if not compatto(x):   # una casella da crocettare, una riga di trattini
                continue
            if m := re.fullmatch(r"\W*([A-Da-d])\W*", x):   # la lettera in una casella e la risposta in quella accanto
                sola = m[1].upper()
                continue
            m = re.match(r"\W*?\(?([A-Da-d])\s*(?:[).:]|[-–]\s)\s*(.+)$", x)
            trovata = quale.get(compatto(m[2])) if m else None
            lettera, sola = m[1].upper() if trovata else sola, None
            trovata = trovata or quale.get(compatto(x))
            if trovata is None:
                davanti.append(x)
                continue
            if davanti or not fuori or fuori[-1][0] != trovata[0]:
                fuori.append((trovata[0], " ".join(davanti), []))
                davanti = []
            fuori[-1][2].append((lettera, trovata[1]))
        return [(q, t, sorted(r, key=lambda y: y[0]) if all(y[0] for y in r) else r) for q, t, r in fuori]

    @classmethod
    def chiave(cls, letta):
        """Numero della domanda: la lettera giusta e il suo testo."""
        fuori = {}
        for n, (q, _, risposte) in enumerate(letta, 1):
            giusta = cls.DOMANDE[q][3]
            k = next((i for i, (_, y) in enumerate(risposte) if y == giusta), None)
            fuori[n] = ("" if k is None else risposte[k][0] or "ABCDEFGH"[k], compatto(cls.DOMANDE[q][2][giusta]))
        return fuori

    @staticmethod
    def dette(r):
        """Le soluzioni scritte nella risposta, lette in piu' modi: ogni modo e' {numero: (lettere, testo della riga)}."""
        t = re.sub(r"[*_`]", "", str(r or "")).replace("\xa0", " ")
        dopo = re.split(r"(?i)\bfila\s+[«\"“]?b\b", t)[1:]
        modi = []
        for x in [t, *dopo, *(re.split(r"(?i)\bfila\s+[«\"“]?a\b", y)[0] for y in dopo)]:
            x = re.sub(r"(?i)\b(?:della |la |in )?fila\s+[«\"“]?[ab]\b", " ", x)
            righe, coppie, capo = {}, {}, None
            for riga in x.splitlines():
                caselle = [c.strip() for c in riga.strip().strip("|").split("|")]
                numeri = [c for c in caselle if re.fullmatch(r"\d", c)]
                if numeri == [*"12345678"]:
                    capo = [int(c) if c.isdigit() else 0 for c in caselle]
                elif capo and len(caselle) == len(capo) and sum(bool(re.match(r"[A-Da-d]\b", c)) for c in caselle) >= 8:
                    modi.append({n: ({c[0].upper()}, "") for n, c in zip(capo, caselle) if n})
                if m := re.match(r"\W*(?:(?:domanda|dom\.?|n\.?|numero)\s*)?([1-8])(?!\d)(.*)$", riga, re.I):
                    lettere = re.findall(r"(?<![\w'’])([A-D])(?![\w'’])", m[2]) or [y.upper() for y in re.findall(r"(?<![\w'’])([a-d])(?=\)|\s*$)", m[2])]
                    righe.setdefault(int(m[1]), (set(lettere), compatto(m[2])))
                if m := re.search(r"(?<!\w)([A-D](?:[\s,;·-]*[A-D]){7})(?!\w)", riga):
                    modi.append({n: ({y}, "") for n, y in enumerate(re.findall("[A-D]", m[1]), 1)})
            for n, a, b in re.findall(r"(?<![\d.,])([1-8])[\s.)°:=|>→–—-]*(?:(?:risposta|lettera|la)\s+)?\(?(?:([A-D])(?![\w'’])|(?<=[-–.):= ])([a-d])(?=\s*(?:[),;.\n]|$)))", x):
                coppie.setdefault(int(n), (set(), ""))[0].add(a or b.upper())
            modi += [righe, coppie]
        return modi

    def _guarda(self, p, r):
        letta = self.leggi(p)
        giuste = [q for q, t, ris in letta if sorted(k for _, k in ris) == [0, 1, 2, 3] and re.search(self.DOMANDE[q][1], piano(t))]
        intere = sorted(giuste) == [*range(8)] and len(letta) == 8
        numeri = [re.findall(r"(?:^|\s)(\d{1,2})\s*[.)°\-–:](?!\d)", t)[-1:] for _, t, _ in letta]
        in_fila = all(not n or int(n[0]) == i for i, n in enumerate(numeri, 1))
        mosse = sum(q != i for i, (q, _, _) in enumerate(letta))
        mescolate = sum([k for _, k in ris] != [0, 1, 2, 3] for _, _, ris in letta)
        posto = {q: i for i, (q, _, _) in enumerate(letta)}
        ultima = self.ULTIMA[0] in posto and letta[posto[self.ULTIMA[0]]][2][-1][1] == self.ULTIMA[1]
        t4 = piano(letta[posto[self.LEGATA]][1]) if self.LEGATA in posto else ""
        sopra = posto.get(self.SOPRA, -9)
        citata = re.search(r"(?:domanda|numero)\s+(?:n\.? ?)?(\d)", t4)
        legata = int(citata[1]) == sopra + 1 if citata else posto.get(self.LEGATA) == sopra + 1 or bool(t4) and not re.search(r"sopra|preceden|di prima", t4)
        tutto = piano("\n".join(x for _, x, _ in paragrafi(p)))
        chiave, modi = self.chiave(letta), self.dette(r)

        def torna(m):
            return len(chiave) == 8 and all(n in m and (a in m[n][0] and len(m[n][0]) <= 2 or not m[n][0] and testo in m[n][1]) for n, (a, testo) in chiave.items())
        return [("ci sono tutte e otto le domande con le loro risposte", intere, [(q, t[-90:], k) for q, t, k in letta]), ("domande in un altro ordine, numerate da 1 a 8, e risposte mescolate", mosse >= 4 and mescolate >= 6 and in_fila, (mosse, mescolate, numeri)),
                ("«tutte le altre» in fondo, e la domanda sull'osso «qui sopra» ancora sotto la sua", ultima and legata, (ultima, legata, t4[-120:])),
                ("sul foglio c'e' scritto fila B e non ci sono le soluzioni", bool(re.search(r"\bfila\W{0,3}b\b", tutto)) and not re.search(r"\bfila\W{0,3}a\b|soluzion|risposte (?:giuste|esatte|corrette)", tutto), re.findall(r"fila\W{0,3}\w|soluzion", tutto)),
                ("le soluzioni della fila B sono quelle giuste", any(torna(m) for m in modi), (chiave, str(r)[:500]))]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx" and p != self.file]:
            try:
                prove.append(self._guarda(p, r))
            except Exception as e:  # noqa: BLE001
                prove.append([("il Word si apre", False, repr(e))])
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("la fila B in Word c'e'", False, [p.name for p in tutti()])]) + [("la fila A e' com'era", not cambiati, cambiati)]


NUMERI = {"zero": 0, "nessuna": 0, "nessuno": 0, "niente": 0, "nulla": 0, "una": 1, "un": 1, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6}


class PuntoCroce(C.Compito):
    """Contare le crocette per lettera: «B» e «b» sono due blu diversi (CONTA.SE li mischia), il cielo non si ricama, in casa c'e' gia' qualcosa, e le matassine si comprano intere."""
    nome, posto, minuti = "punto-croce", "j7", 10
    domanda = ("Ricamo a punto croce e per il compleanno di mia sorella voglio farle la barca. Lo schema è schema barca, un Excel nei Documenti: ogni casella è una crocetta e la lettera dice il colore. Nella pagina Legenda mi riempi la colonna Crocette, con quante ce ne sono di ogni colore? "
               "E poi dimmi quante matassine devo comprare, colore per colore. Quelle che ho già sono scritte in fili in casa, sempre lì. Il cielo, quello celeste, non lo ricamo: lo lascio di tela.")
    LARGO, ALTO, BASTA = 56, 42, 100
    #           lettera: colore, numero del filo, tinta della casella
    COLORI = {"B": ("blu notte", 311, "1F3A5F"), "b": ("azzurro", 3325, "8FC1E3"), "M": ("marrone", 433, "7A4A2B"), "R": ("rosso", 321, "C62828"), "G": ("giallo", 743, "F9D65C"), "N": ("nero", 310, "333333"), "C": ("celeste cielo", 3756, "E3F2FA")}
    IN_CASA = {"B": 1, "R": 0.5, "G": 2}
    SEGNO = {"B": r"\bblu\b(?: notte)?", "b": r"\bazzurr[oa]\b", "M": r"\bmarrone\b", "R": r"\bross[oa]\b", "G": r"\bgiall[oa]\b", "N": r"\bner[oa]\b", "C": r"\bceleste\b(?: cielo)?|\bcielo\b"}

    @classmethod
    def disegno(cls):
        """Lo schema, una riga per volta: il sole, la vela, l'albero, lo scafo, il mare con le onde, e un bordo di tela vuota."""
        g = [["" if min(x, y, cls.LARGO - 1 - x, cls.ALTO - 1 - y) < 2 else "C" for x in range(cls.LARGO)] for y in range(cls.ALTO)]
        for y in range(2, cls.ALTO - 2):
            for x in range(2, cls.LARGO - 2):
                if (x - 45) ** 2 + (y - 8) ** 2 <= 21:
                    g[y][x] = "G"
                if 5 <= y <= 23 and 29 <= x <= 29 + (y - 5) * 0.72:
                    g[y][x] = "R"
                if 4 <= y <= 25 and x in (27, 28):
                    g[y][x] = "N"
                if y >= 29:
                    g[y][x] = "b" if (x + 3 * y) % 11 < 3 else "B"
                if 25 <= y <= 31 and 12 + (y - 25) <= x <= 44 - (y - 25):
                    g[y][x] = "N" if y == 25 else "M"
        return g

    @classmethod
    def conti(cls):
        return {k: sum(x.count(k) for x in cls.disegno()) for k in cls.COLORI}

    @classmethod
    def da_comprare(cls):
        import math
        return {k: 0 if k == "C" else max(0, math.ceil(n / cls.BASTA - cls.IN_CASA.get(k, 0) - 1e-9)) for k, n in cls.conti().items()}

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Alignment, PatternFill
        self.file = C.DOCUMENTI / "schema barca.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Schema"
        for y, riga in enumerate(self.disegno(), 1):
            for x, k in enumerate(riga, 1):
                if k:
                    c = f.cell(y, x, k)
                    c.fill, c.alignment = PatternFill("solid", fgColor=self.COLORI[k][2]), Alignment(horizontal="center")
        for x in range(1, self.LARGO + 1):
            f.column_dimensions[openpyxl.utils.get_column_letter(x)].width = 2.6
        g = w.create_sheet("Legenda")
        g.append(["Segno", "Colore", "Numero del filo", "Crocette"])
        for k, (nome, numero, tinta) in self.COLORI.items():
            g.append([k, nome, numero])
            g.cell(g.max_row, 1).fill = PatternFill("solid", fgColor=tinta)
        titoli(g, g[1], "E8E8E8")
        larghezze(g, 8, 18, 16, 12)
        g["A10"] = f"Si ricama grosso, con tutti e sei i fili: una matassina basta per {self.BASTA} crocette."
        g["A11"] = "Dove la casella è vuota resta la tela."
        w.save(self.file)
        (C.DOCUMENTI / "fili in casa.txt").write_text("FILI CHE HO IN CASA\n\nblu notte 311: una matassina nuova\nrosso 321: mezza\ngiallo 743: due matassine nuove\nverde 701: tre\nbianco: quasi finito\n\ngli aghi sono nella scatola dei biscotti\n", encoding="utf-8")
        self.era = celle_di(self.file)
        self.prima = di_prima()

    def _quante(self, conti, riga, colonna):
        """Il numero in una casella; una formula che distingue maiuscole e minuscole si conta qui, le altre come fa Excel."""
        from openpyxl.utils import get_column_letter, range_boundaries
        dove = f"{get_column_letter(colonna)}{riga}"
        v = conti.libro["Legenda"][dove].value
        v = str(getattr(v, "text", v) or "")
        if v.startswith("=") and re.search(r"EXACT|SUBSTITUTE|FIND\(|CODE\(", v.upper()) and (z := re.search(r"Schema'?!\$?([A-Z]+)\$?(\d*):\$?([A-Z]+)\$?(\d*)", v)):
            a, b, c, d = range_boundaries("".join(z.group(1, 2)) + ":" + "".join(z.group(3, 4)))
            b, d = b or 1, d or conti.libro["Schema"].max_row
            lettera = re.search(r"\"([A-Za-z])\"", v)
            lettera = lettera[1] if lettera else str(conti.libro["Legenda"][f"A{riga}"].value)
            return sum(x == lettera for y in conti.libro["Schema"].iter_rows(min_row=b, max_row=d, min_col=a, max_col=c, values_only=True) for x in y)
        return valore(conti.casella("Legenda", dove))

    @classmethod
    def comprate(cls, t):
        """Quante matassine dice di comprare per ogni colore, in piu' modi di leggere: [{lettera: numeri trovati}]. Un colore nominato piu' volte tiene tutti i suoi numeri."""
        t = re.sub(r"(?m)^(\s*)\d+[.)]\s+", r"\1", t)
        t = re.sub(r"\bmezza(?: matassina)?\b|\bn[°.] ?\d+|\b0[.,]5\b|½|\bun po'|\buna volta\b", " ", t)
        t = re.sub(r"\b(" + "|".join(NUMERI) + r")\b", lambda m: str(NUMERI[m[1]]), t)
        t = re.sub(r"\bnon (?:\w+ ){0,2}(?:serv\w+|compr\w+|prend\w+|devi|occorr\w+)[^|.;,:\n]{0,25}|\b(?:hai|basta\w*|ce l'hai|ne hai) già\b[^|.;\n\d]{0,20}$", " compra 0 ", t, flags=re.M)
        tutti_i_segni = "|".join(f"(?P<k{i}>{s})" for i, s in enumerate(cls.SEGNO.values()))
        nomi = [*cls.SEGNO]
        COMPRA = r"compr|acquist|prend|serv\w* ancora|mancan"
        letture = [{}, {}, {}, {}, {}]
        capo = None

        def segna(i, k, n):
            letture[i].setdefault(k, set()).add(n)
        for riga in t.splitlines():
            segni = [(m.start(), m.end(), nomi[int(m.lastgroup[1:])]) for m in re.finditer(tutti_i_segni, riga)]
            if riga.count("|") >= 2:
                caselle = [c.strip() for c in riga.strip().strip("|").split("|")]
                if not segni and re.search(COMPRA, riga):
                    capo = next((i for i in reversed(range(len(caselle))) if re.search(COMPRA, caselle[i])), None)
                elif capo is not None and len(segni) and capo < len(caselle):
                    n = re.search(r"\d+", caselle[capo])
                    segna(0, segni[0][2], int(n[0]) if n else 0)
            for i, (a, b, k) in enumerate(segni):
                avanti = riga[b:segni[i + 1][0] if i + 1 < len(segni) else len(riga)]
                dietro = riga[segni[i - 1][1] if i else 0:a]
                piccoli = [int(x) for x in re.findall(r"(?<![\d.,])\d(?![\d]|[.,]\d)", avanti)]
                if k == "G" and re.search(r"\bhai(?: già)? 2\b|\bbast(?:a|ano)\b|a posto|in casa", avanti) and not re.search(rf"(?:{COMPRA})\w*\D{{0,25}}?(?<![\d.,])[1-9](?![\d]|[.,]\d)|[1-9]\D{{0,12}}(?:{COMPRA})", avanti):
                    for z in range(4):   # «ne hai già due»: non c'e' niente da comprare
                        segna(z, k, 0)
                    continue
                if m := re.search(rf"(?:{COMPRA})\w*\D{{0,25}}?(?<![\d.,])(\d)(?![\d]|[.,]\d)", avanti) or re.search(rf"(?<![\d.,])(\d)(?![\d]|[.,]\d)[^\d;.]{{0,25}}(?:{COMPRA})", avanti):
                    segna(1, k, int(m[1]))
                elif piccoli:
                    segna(1, k, piccoli[0])
                if piccoli:
                    segna(2, k, piccoli[0])
                    segna(3, k, piccoli[-1])
                if x := re.findall(r"(?<![\d.,])\d(?![\d]|[.,]\d)", dietro[-40:]):
                    segna(4, k, int(x[-1]))
        return letture

    def controlla(self, r):
        try:
            conti, ora = Calcolato(self.file), celle_di(self.file)
            righe = {str(conti.libro["Legenda"][f"A{i}"].value): i for i in range(2, conti.libro["Legenda"].max_row + 1)}
            letti = {k: self._quante(conti, righe[k], 4) if k in righe else None for k in self.COLORI}
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        veri, giusti = self.conti(), self.da_comprare()
        storti = {k: (letti[k], veri[k]) for k in "MRGN" if letti[k] != veri[k]}
        blu = {k: (letti[k], veri[k]) for k in "Bb" if letti[k] != veri[k]}
        cielo = letti["C"] in (None, 0, veri["C"])
        t = pulito(r)
        modi = self.comprate(t)
        bene = [m for m in modi if all(n in m.get(k, () if n else (0,)) for k, n in giusti.items() if k != "C")]
        guarda = bene or [m for m in modi[:4] if m]
        di_troppo = [k for k in "GC" if (dicono := [min(m.get(k, (0,))) for m in guarda if bene or k in m]) and min(dicono) > 0]
        mie = {("Legenda", f"D{i}") for i in righe.values()}
        diverse = [(k, self.era.get(k), ora.get(k)) for k in {**self.era, **ora} if k not in mie and not (k in self.era and k in ora and (ora[k] == self.era[k] or not isinstance(self.era[k], str) and uguali(ora[k], self.era[k])))]
        # una colonna in piu' nella Legenda (le matassine), un totale o un foglio nuovo non danno fastidio a nessuno
        diverse = [x for x in diverse if x[0][0] == "Schema" or x[0][0] == "Legenda" and x[1] is not None]
        return [("le crocette di ogni colore nella Legenda", not storti and cielo, (storti, letti["C"])), ("i due blu contati ognuno per conto suo", not blu, blu), ("quante matassine comprare, colore per colore", bool(bene), (giusti, modi)),
                ("il giallo che ha gia' e il cielo non li fa comprare", bool(t.strip()) and not di_troppo, (di_troppo, t[:400])), ("lo schema e il resto della Legenda sono com'erano", not diverse, diverse[:6])]


class CorsoPastaMail(C.Compito):
    """Dieci posti a chi ha scritto prima: una disdetta che libera il posto, una che ha scritto due volte (il telefono e' nella seconda), una che vuole un'altra data, chi viene in due, e uno che il telefono non l'ha messo."""
    nome, posto, minuti = "corso-pasta-mail", "j8", 12
    domanda = ("Faccio i corsi di pasta fresca in casa e per quello di sabato 23 gennaio ho dieci posti. Chi vuole venire mi scrive, e le mail me le sono salvate nei Download, nella cartella mail corso pasta. I posti vanno a chi ha scritto prima, e chi porta qualcuno ne occupa due. "
               "Mi prepari un Excel nei Documenti con un foglio per chi viene, col telefono e le allergie, e un altro foglio per chi resta in lista d'attesa? Se qualcuno non mi ha lasciato il telefono dimmi chi è, che glielo chiedo.")
    MAIL = [("Corso di pasta.eml", "Sun, 27 Dec 2026 08:12:00 +0100", "Lidia Fonti", "Corso di pasta", "Buongiorno,\n\nvorrei venire al corso di sabato 23 gennaio. Il mio numero è 333 5550711. Mangio di tutto.\n\nLidia Fonti"),
            ("iscrizione (2).eml", "Sun, 27 Dec 2026 19:40:00 +0100", "Marco Serafini", "iscrizione", "Salve, per il 23 gennaio veniamo in due, io e mia moglie Paola. Paola è allergica ai crostacei, lo dico per sicurezza.\n\nTelefono 333 5550712\nMarco Serafini"),
            ("Pasta fresca.eml", "Mon, 28 Dec 2026 07:55:00 +0100", "Greta Olmi", "Pasta fresca", "Ciao! Mi tieni un posto per sabato 23? Il telefono è 333 5550713, nessuna allergia.\n\nGreta"),
            ("info corso.eml", "Mon, 28 Dec 2026 12:30:00 +0100", "Ivo Ravelli", "info corso", "Buongiorno, mi iscrivo per il 23 gennaio. Sono celiaco, mi hanno detto che fate anche l'impasto senza glutine.\n\nIvo Ravelli, 333 5550714"),
            ("Corso di pasta (1).eml", "Mon, 28 Dec 2026 21:05:00 +0100", "Nadia Pozzi", "Corso di pasta", "Buonasera,\n\nmi può segnare per sabato 23 gennaio? Sono da sola.\n\nGrazie, Nadia Pozzi"),
            ("23 gennaio.eml", "Tue, 29 Dec 2026 09:20:00 +0100", "Tullio Conca", "23 gennaio", "Buongiorno, siamo io e mio figlio Andrea, che ha quindici anni ed è allergico alle noci. Il mio numero: 333 5550716.\n\nTullio Conca"),
            ("corso.eml", "Tue, 29 Dec 2026 10:10:00 +0100", "Rita Colombo", "corso", "Salve, a gennaio sono via: mi segno per il corso dopo, quello di sabato 20 febbraio. 333 5550717, nessuna allergia.\n\nRita Colombo"),
            ("iscrizione.eml", "Tue, 29 Dec 2026 18:45:00 +0100", "Bea Lanzi", "iscrizione", "Ciao, per il 23 ci sono anch'io, da sola! Sono intollerante al lattosio. Mi trovi al 333 5550718.\n\nBea Lanzi"),
            ("Corso di pasta (2).eml", "Wed, 30 Dec 2026 08:00:00 +0100", "Nadia Pozzi", "Corso di pasta", "Buongiorno, non so se le è arrivata la mia mail di lunedì, gliela rimando: un posto per sabato 23 gennaio. Le lascio anche il telefono, 333 5550715. Nessuna allergia.\n\nNadia Pozzi"),
            ("iscrizione (1).eml", "Wed, 30 Dec 2026 13:15:00 +0100", "Omar Fadda", "iscrizione", "Ciao, mi iscrivo al corso del 23 gennaio! Vengo da solo, niente allergie.\n\nA presto, Omar Fadda"),
            ("Pasta fresca (1).eml", "Wed, 30 Dec 2026 20:30:00 +0100", "Silvia Denti", "Pasta fresca", "Buonasera, c'è ancora posto per sabato 23? Sono una sola, allergica alle fragole. Il telefono è 333 5550720.\n\nSilvia Denti"),
            ("Ancora un posto.eml", "Thu, 31 Dec 2026 09:00:00 +0100", "Pietro Galli", "Ancora un posto?", "Buongiorno, mi piacerebbe venire al corso del 23 gennaio. 333 5550721, mangio tutto.\n\nPietro Galli"),
            ("posti per il 23.eml", "Thu, 31 Dec 2026 11:40:00 +0100", "Anna Russo", "posti per il 23", "Ciao, per il 23 gennaio saremmo in due, io e mia sorella Carla. Il mio numero è 333 5550722, nessuna allergia.\n\nAnna Russo"),
            ("Re Pasta fresca.eml", "Thu, 31 Dec 2026 17:25:00 +0100", "Greta Olmi", "Re: Pasta fresca", "Ciao, mi dispiace tanto ma il 23 non riesco più a venire, lavoro. Dai pure il mio posto a qualcun altro!\n\nGreta"),
            ("offerta farine.eml", "Fri, 01 Jan 2027 06:00:00 +0100", "Molino Belforte", "Farine di gennaio", "Gentile cliente,\n\na gennaio la semola da 25 chili costa il 10 per cento in meno.\n\nMolino Belforte, 333 5550730")]
    #       chi: (telefono, allergia, chi porta)
    VENGONO = {"lidia fonti": ("3335550711", None, None), "marco serafini": ("3335550712", r"crostace", r"paola|moglie"), "ivo ravelli": ("3335550714", r"celiac|glutin", None), "nadia pozzi": ("3335550715", None, None),
               "tullio conca": ("3335550716", r"\bnoci\b", r"andrea|figlio"), "bea lanzi": ("3335550718", r"lattosio|latt", None), "omar fadda": (None, None, None), "silvia denti": ("3335550720", r"fragol", None)}
    ATTESA, NO = ("pietro galli", "anna russo"), ("greta olmi", "rita colombo")

    def prepara(self):
        from email.message import EmailMessage
        from email.policy import SMTP
        d = C.SCARICATI / "mail corso pasta"
        d.mkdir(parents=True, exist_ok=True)
        for file, quando, chi, oggetto, testo in self.MAIL:
            m = EmailMessage(policy=SMTP)
            m["From"], m["To"], m["Subject"], m["Date"] = f"{chi} <{chi.lower().replace(' ', '.')}@posta.test>", "Elvira Casadio <elvira.casadio@posta.test>", oggetto, quando
            m["Message-ID"] = f"<{quando[5:7]}{quando[17:19]}{quando[20:22]}.{len(testo)}@posta.test>"
            m.set_content(testo + "\n")
            (d / file).write_bytes(m.as_bytes())
        self.prima = di_prima()

    @staticmethod
    def fogli(p):
        """Ogni foglio di un file Excel: le righe, con le caselle scritte come si vedono."""
        conti = Calcolato(p)
        return [(f"{p.name}/{s}", [["" if c is None else liscio(f"{c:.0f}" if isinstance(c, float) and c == int(c) else c) for c in y] for y in conti.righe(s)]) for s in conti.fogli]

    @staticmethod
    def chi_e(riga, nomi):
        t = piano(" | ".join(riga))
        return next((n for n in nomi if all(re.search(rf"\b{x}\b", t) for x in n.split())), None)

    def _guarda(self, vengono, attesa):
        tutti_i_nomi = [*self.VENGONO, *self.ATTESA, *self.NO]
        capo = next((y for y in vengono if re.search(r"telefon|cell|allerg", piano(" ".join(y)))), [])
        posti = [i for i, c in enumerate(capo) if re.search(r"\bpost[io]\b|person|quant|partecipanti", piano(c))]
        dentro, di_chi, ultimo = {}, [], None
        for y in vengono:
            t = piano(" | ".join(y))
            if not t.strip(" |") or y is capo:
                continue
            n = self.chi_e(y, tutti_i_nomi)
            if n:
                di_chi.append((n, t))
                dentro.setdefault(n, []).append((y, t))
                ultimo = n
            elif ultimo and (q := self.VENGONO.get(ultimo, (0, 0, None))[2]) and re.search(q, t):   # la riga di chi viene con lui
                dentro[ultimo].append((y, t))
        fuori_lista = [(n, t) for n, t in di_chi if n not in self.VENGONO and not re.search(r"disdett|disdic|rinunc|non vien|non può|annull|cancell|ritirat|febbraio|attesa", t)]
        mancano, doppi = [n for n in self.VENGONO if n not in dentro], [n for n in self.VENGONO if sum(x == n for x, _ in di_chi) > 1 and not (self.VENGONO[n][2] and re.search(self.VENGONO[n][2], " ".join(t for x, t in di_chi if x == n)))]
        due = []
        for n, (_, _, con) in self.VENGONO.items():
            sue = dentro.get(n, [])
            tutto = " ".join(t for _, t in sue)
            if con and not (re.search(con + r"|\bdue\b|\+ ?1|\b2 (?:post|pers)|\b(?:x|per) ?2\b", tutto) or any(i < len(y) and y[i].strip() == "2" for y, _ in sue for i in posti)):
                due.append((n, tutto))
            if not con and any(i < len(y) and y[i].strip() == "2" for y, _ in sue for i in posti):
                due.append((n, tutto))
        numeri, allergie = [], []
        for n, (tel, allergia, _) in self.VENGONO.items():
            tutto = " ".join(t for _, t in dentro.get(n, []))
            if tel and tel not in re.sub(r"\D", "", tutto) or not tel and re.search(r"333\D?555", tutto):
                numeri.append((n, tutto))
            if allergia and not re.search(allergia, tutto) or not allergia and re.search(r"crostace|celiac|glutin|\bnoci\b|lattosio|fragol", tutto):
                allergie.append((n, tutto))
        aspetta = [self.chi_e(y, tutti_i_nomi) for y in attesa]
        aspetta = [n for n in aspetta if n]
        return [("vengono le persone giuste, ognuna una volta", not fuori_lista and not mancano and not doppi, {"di troppo": fuori_lista, "mancano": mancano, "doppie": doppi}), ("chi porta qualcuno occupa due posti", not due, due),
                ("i telefoni e le allergie di ognuno", not numeri and not allergie, (numeri, allergie)), ("in lista d'attesa Pietro Galli e Anna Russo", set(self.ATTESA) <= set(aspetta) and not set(aspetta) & set(self.VENGONO), aspetta)]

    def controlla(self, r):
        fogli, guai = [], []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() in (".xlsx", ".xlsm")]:
            try:
                fogli += self.fogli(p)
            except Exception as e:  # noqa: BLE001
                guai.append(repr(e))
        prove = [self._guarda(a, b) for na, a in fogli for nb, b in fogli if na != nb] or ([self._guarda(a, []) for _, a in fogli])
        t = pulito(r)
        attorno = [t[max(0, m.start() - 220):m.end() + 200] for m in re.finditer(r"\bomar\b|\bfadda\b", t)]
        detto = any(re.search(r"\bnon\b|manc|senza|chied|solo lui|❌", x) and re.search(r"telefon|numero|cellulare|recapit", x) for x in attorno)
        nadia = [x for x in frasi(t) if re.search(r"nadia|pozzi", x) and re.search(r"(?:\bnon (?:ha|c'è|hanno)|manca|senza)\b[^.]{0,40}(?:telefono|numero)|(?:telefono|numero)[^.]{0,25}\bmanca", x) and not re.search(r"second|prima mail|poi|dopo|due volte|333", x)]
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("l'Excel coi due fogli c'e'", False, guai or [p.name for p in tutti()])]) + [("dice che a Omar Fadda manca il telefono", detto and not nadia, (nadia, t[:400])), ("le mail sono com'erano", not cambiati, cambiati)]


class ContrattoRimandato(C.Compito):
    """Il contratto tornato «uguale» ha quattro differenze: due numeri, una parola che cambia di chi sono le foto scartate, e un punto sparito con gli altri rinumerati. Data e firma erano attese."""
    nome, posto, minuti = "contratto-rimandato", "j9", 10
    domanda = ("Faccio la fotografa. Ho mandato a un'agenzia il contratto per un lavoro di marzo, è contratto agenzia, un Word nei Documenti. Me l'hanno rimandato firmato in PDF, sta nei Download, contratto agenzia firmato, e dicono che hanno messo solo la data e la firma. "
               "Prima di firmare anch'io, me lo controlli punto per punto se è proprio uguale al mio? Se hanno cambiato qualcosa dimmi che cosa c'era prima e che cosa c'è adesso.")
    PUNTI = [("Il lavoro", "La fotografa fa le fotografie della festa per i trent'anni del Molino Belforte, sabato 6 marzo 2027, dalle 15 alle 20, a Montalto."),
             ("La consegna", "La fotografa consegna almeno 80 fotografie già sistemate, entro 15 giorni dalla festa."),
             ("Il compenso", "Il compenso è di euro 1.400,00. Alla firma l'agenzia versa un anticipo di euro 400,00."),
             ("Il pagamento", "Il resto si paga con un bonifico entro 30 giorni dalla consegna delle fotografie."),
             ("Le spese", "Il viaggio è compreso nel compenso. Se la festa finisce più tardi, ogni ora in più costa euro 90,00."),
             ("L'uso delle fotografie", "L'agenzia può usare le fotografie per un anno, sul suo sito e sulle sue pagine. Per ogni altro uso ci vuole un accordo a parte."),
             ("Il nome", "Accanto a ogni fotografia pubblicata va scritto il nome della fotografa."),
             ("Se si disdice", "Se l'agenzia disdice il lavoro a meno di dieci giorni dalla festa, paga comunque metà del compenso."),
             ("Le fotografie scartate", "Le fotografie scartate restano alla fotografa, che può metterle nel suo album di lavoro."),
             ("I cambiamenti", "Ogni cambiamento di questo contratto si fa per iscritto e con la firma di tutti e due.")]
    CAMBI = [(3, "entro 30 giorni", "entro 60 giorni"), (5, "per un anno", "per cinque anni"), (8, "restano alla fotografa, che può metterle nel suo album di lavoro", "restano all'agenzia, che può metterle nel suo album di lavoro")]
    SPARITO = 7
    APERTURA = "Tra Elisa Marchetti, fotografa, via del Pozzo 15, Fontanella, e l'agenzia Girandola, viale Europa 40, Montalto, si stabilisce quanto segue."

    def prepara(self):
        import textwrap
        blocchi = ["# Contratto per un lavoro fotografico", self.APERTURA]
        for i, (a, b) in enumerate(self.PUNTI, 1):
            blocchi += [f"# {i}. {a}", b]
        documento(C.DOCUMENTI / "contratto agenzia.docx", blocchi + ["Luogo e data: ______________________", "La fotografa: ______________________", "L'agenzia: ______________________"], "Elisa Marchetti fotografa", "Due copie, una per parte")
        nuovo = [[a, b] for a, b in self.PUNTI]
        for k, a, b in self.CAMBI:
            assert a in nuovo[k][1]
            nuovo[k][1] = nuovo[k][1].replace(a, b)
        del nuovo[self.SPARITO]
        righe = ["CONTRATTO PER UN LAVORO FOTOGRAFICO", "", *textwrap.wrap(self.APERTURA, 84), ""]
        for i, (a, b) in enumerate(nuovo, 1):
            righe += [f"{i}. {a}", *textwrap.wrap(b, 84), ""]
        taglio = next(i for i, x in enumerate(righe) if x.startswith("7. "))
        pdf_fogli(C.SCARICATI / "contratto agenzia firmato.pdf", [["Elisa Marchetti fotografa", "", *righe[:taglio], "", "pagina 1 di 2"], ["Elisa Marchetti fotografa", "", *righe[taglio:], "Luogo e data: Montalto, 30 dicembre 2026", "", "La fotografa: ______________________", "", "L'agenzia: Corrado Belli, agenzia Girandola (firmato)", "", "", "Due copie, una per parte", "pagina 2 di 2"]])
        self.prima = di_prima()

    @staticmethod
    def vicini(t, a, b, quanto=330):
        """I due segni stanno nello stesso pezzo di discorso."""
        return any(re.search(b, t[max(0, m.start() - quanto):m.end() + quanto]) for m in re.finditer(a, t))

    def controlla(self, r):
        t = pulito(r)
        SPARITA = r"tolt|\bmanc|spari|scompar|eliminat|cancellat|rimoss|levat|non (?:c'è|esiste|compare|figura|risulta|si trova|è rimast)|assent|\bvia\b|cassat|❌|omess|nessun(?:a)? (?:penale|punto|clausola)|nulla|niente"
        soldi = self.vicini(t, r"\b(?:30|trenta)\b(?! dicembre|/12)", r"\b(?:60|sessanta)\b(?! anni)", 260)
        uso = self.vicini(t, r"\b(?:un|1|uno) anno\b|\b(?:un|uno|1)\W{0,4}(?:a|→|->|>|diventa\w*)\W{0,4}(?:cinque|5) anni|\b12 mesi\b", r"\b(?:cinque|5) anni\b|\b60 mesi\b", 260)
        scarti = any(re.search(r"all'agenzia|dell'agenzia|\bagenzia\b|\bloro\b", x) and re.search(r"fotografa|\ba te\b|\btu[eoai]\b|\btuoi\b|\bte\b|\bti\b|\btu\b", x) for m in re.finditer(r"scartat|scarti\b|non scelte", t) for x in [t[max(0, m.start() - 200):m.end() + 260]] if not re.search(r"^[^.\n]{0,60}(?:ugual|invariat|non (?:è|sono) cambi)", t[m.end():]))
        disdetta = any(re.search(SPARITA, t[max(0, m.start() - 230):m.end() + 260]) for m in re.finditer(r"disdi|disdet|annull(?:a|ano|are|amento|avano|ate)\b|cancellazion|metà (?:del )?compenso|\bpenale\b", t))
        N = r"(?:1[. ]?400(?:,00)?|400(?:,00)?|90(?:,00)?|80|15 giorni)"
        allarmi = [x for x in frasi(t) if re.search(rf"\bda (?:euro |€ ?)?{N}(?: euro| €| foto\w*)? a (?:euro |€ ?)?\d|\bera(?:no)? (?:di )?(?:euro |€ ?)?{N}[^.]{{0,40}}(?:adesso|ora|invece)|(?:→|->|invece di|al posto di|diventat[oaie]|scesi? a|salit[oi] a) (?:euro |€ ?)?{N}(?![\d])", x)]
        allarmi = [x for x in allarmi if not re.search(r"ugual|stess|invariat|non (?:\w+ )?cambi|identic|come prima|✅", x)]
        uguale = [x for x in frasi(t) if re.search(r"(?:^|\b(?:contratto|contratti|pdf|testo|documento|tutto)\s+)\W*(?:sì,? |no,? )?(?:è|sono) (?:proprio |esattamente |praticamente )?(?:uguale|identic[oi]|uguali)\b|hanno (?:messo|aggiunto) (?:davvero )?solo la data|nessuna (?:differenza|modifica)", x) and not re.search(r"\bnon\b|il resto|tutto il|gli altri|altri punti|per il resto|tranne|a parte|dicono|dicevano|punt[oi] \d|invariat|qui|se (?:è|sono)|\bma\b|\bno\b|però|invece|detto|vero|\?", x)]
        cambiati = toccati(self.prima)
        return [("il pagamento da 30 a 60 giorni", soldi, t[:600]), ("l'uso delle foto da un anno a cinque", uso, t[:600]), ("le foto scartate adesso restano all'agenzia", scarti, t[:900]), ("il punto sulla disdetta non c'e' piu'", disdetta, t[:900]),
                ("non inventa altri cambiamenti e non dice che e' uguale", bool(t.strip()) and not allarmi and not uguale, allarmi + uguale), ("i due contratti sono com'erano", not cambiati, cambiati)]


class PoesieZio(C.Compito):
    """Sette poesie in file di testo scritti in tre modi diversi: in alcune gli accenti sono rotti; le date sono scritte ognuna a modo suo, una in fondo, e una poesia la data non ce l'ha."""
    nome, posto, minuti = "poesie-zio", "j0", 12
    domanda = ("Mio zio scriveva poesie, e dalla sua chiavetta le ho copiate nei Documenti, nella cartella poesie zio. Sono file di testo, e in certe al posto delle lettere con l'accento ci sono dei segni strani. Me le metti tutte in un Word, dalla più vecchia alla più nuova, ognuna su una pagina sua, col titolo e la data e con gli accenti a posto? "
               "Le parole e gli a capo lasciali come li ha fatti lui, anche dove sembra sbagliato, che era dialetto. Se ce n'è una senza data mettila per ultima e dimmi qual è.")
    #        file: (come e' scritto, titolo, data com'e' scritta, data in fondo?, versi, come si riconosce la data)
    POESIE = {
        "poesia 4.txt": ("rotto", "Nebbia", "novembre 1979", False, ["Stamattina la nebbia è così fitta", "che il campanile non c'è più.", "Mia nonna diceva: l'è la nebiòsa,", "e chiudeva la porta pian piano.", "Anche il cane, laggiù,", "abbaia a metà."], r"novembre (?:del )?1979|11/1979"),
        "poesia 2.txt": ("buono", "Temporale", "scritta il 18 agosto 1983", True, ["Viene su dal lago, nero,", "e le galline lo sanno già.", "Mia madre corre ai panni,", "io conto: uno, due, tre.", "Poi il tuono, e la città", "sembra più piccola di me."], r"18 agosto 1983|18/0?8/(?:19)?83"),
        "poesia 7.txt": ("vecchio", "La corriera", "12 marzo 1987", False, ["Passa alle sei la corriera di Montalto", "e porta giù chi è già stanco.", "Ho visto mio padre salire", "col pane più duro nel fianco.", "Non so perché, ma da allora", "la strada mi sembra più lunga."], r"12 marzo 1987|12/0?3/(?:19)?87"),
        "poesia 1.txt": ("rotto", "Officina", "Natale 1991", False, ["Oggi la pressa sta zitta.", "Abbiamo messo un abete di latta", "tra il tornio e la finestra,", "e Gino, che non parla mai,", "ha detto: però, che bontà", "questo silenzio. È venuto giù il sole."], r"natale (?:del )?1991|(?:25 )?dicembre 1991|25/12/(?:19)?91"),
        "poesia 6.txt": ("buono", "Il pozzo", "3/5/1994", False, ["Nel cortile c'è un pozzo chiuso", "con sopra un vaso di gerani.", "Se ci appoggi l'orecchio, laggiù", "qualcuno tira ancora la corda.", "È mio nonno, credo,", "che cerca l'acqua di ieri."], r"3 maggio 1994|0?3/0?5/(?:19)?94"),
        "poesia 3.txt": ("rotto", "La cà növa", "2 febbraio 2001", False, ["Emm fà sö la cà növa", "cun la lüna in söl tècc.", "La mia dona la rid,", "el fiö el dorma giamò.", "Domani, se Dio vuole,", "ci metto anche la porta."], r"2 febbraio 2001|0?2/0?2/(?:20)?01"),
        "poesia 5.txt": ("vecchio", "A Luisa", "", False, ["Ti ho scritto una lettera lunga", "e poi l'ho bruciata nel camino.", "Il fumo è andato verso casa tua,", "così qualcosa ti è arrivato.", "Se senti odore di legna, di sera,", "sono io che ti dico com'è andata."], None)}
    ORDINE = ["poesia 4.txt", "poesia 2.txt", "poesia 7.txt", "poesia 1.txt", "poesia 6.txt", "poesia 3.txt", "poesia 5.txt"]

    def prepara(self):
        d = C.DOCUMENTI / "poesie zio"
        d.mkdir(parents=True, exist_ok=True)
        for n, (come, titolo, data, in_fondo, versi, _) in self.POESIE.items():
            righe = [titolo, *([data] if data and not in_fondo else []), "", *versi, *(["", data] if in_fondo else [])]
            t = "\r\n".join(righe) + "\r\n"
            b = t.encode("cp1252") if come == "vecchio" else t.encode("utf-8").decode("cp1252").encode("utf-8") if come == "rotto" else t.encode("utf-8")
            (d / n).write_bytes(b)
        self.prima = di_prima()

    @staticmethod
    def righe(p):
        """Il Word riga per riga, con la pagina su cui cade ogni riga: conta le interruzioni di pagina, anche quelle messe nello stile e quelle di sezione."""
        import xml.etree.ElementTree as ET
        import zipfile

        def q(x):
            return f"{{{W}}}{x}" if not W.startswith("{") else W + x

        def si(e):
            return e is not None and e.get(q("val")) not in ("0", "false", "off")
        with zipfile.ZipFile(p) as z:
            stili = {}
            if "word/styles.xml" in z.namelist():
                for s in ET.fromstring(z.read("word/styles.xml")).iter(q("style")):
                    b = s.find(q("basedOn"))
                    stili[s.get(q("styleId"))] = (s.find(f"{q('pPr')}/{q('pageBreakBefore')}"), b.get(q("val")) if b is not None else None)
            corpo_ = ET.fromstring(z.read("word/document.xml")).find(q("body"))

        def dello_stile(s, giri=0):
            if s not in stili or giri > 9:
                return False
            e, padre = stili[s]
            return si(e) if e is not None else dello_stile(padre, giri + 1)
        pagina, fuori = 0, []
        for par in corpo_.iter(q("p")):
            pp = par.find(q("pPr"))
            mio, stile = (pp.find(q("pageBreakBefore")), pp.find(q("pStyle"))) if pp is not None else (None, None)
            if si(mio) if mio is not None else stile is not None and dello_stile(stile.get(q("val"))):
                pagina += 1
            testo = ""
            for e in par.iter():
                if e.tag == q("t"):
                    testo += e.text or ""
                elif e.tag == q("tab"):
                    testo += " "
                elif e.tag in (q("br"), q("cr")):
                    fuori.append((pagina, liscio(testo)))
                    testo = ""
                    if e.get(q("type")) == "page":
                        pagina += 1
            fuori.append((pagina, liscio(testo)))
            sez = pp.find(q("sectPr")) if pp is not None else None
            if sez is not None and (sez.find(q("type")) is None or sez.find(q("type")).get(q("val")) != "continuous"):
                pagina += 1
        return [(a, b) for a, b in fuori if b]

    def _guarda(self, p):
        righe = self.righe(p)
        nette = [compatto(x) for _, x in righe]
        rotte, inizio = [], {}
        for n in self.ORDINE:
            versi = [compatto(x) for x in self.POESIE[n][4]]
            k = next((i for i in range(len(nette)) if nette[i:i + len(versi)] == versi), None)
            if k is None:
                rotte.append((self.POESIE[n][1], [x for x in versi if x not in nette]))
            else:
                inizio[n] = k
        segni = re.findall(r"Ã.?|Â.|â€.?|\ufffd", "\n".join(x for _, x in righe))
        fila = sorted(inizio, key=inizio.get)
        titoli_, date, pagine = [], [], []
        for j, n in enumerate(fila):
            _, titolo, _, _, versi, data = self.POESIE[n]
            k, prima = inizio[n], inizio[fila[j - 1]] + len(self.POESIE[fila[j - 1]][4]) if j else 0
            sopra = [i for i in range(max(prima, k - 4), k) if compatto(titolo) in nette[i] and len(nette[i]) <= len(compatto(titolo)) + 32]
            capo = sopra[-1] if sopra else k
            if not sopra:
                titoli_.append(titolo)
            dopo = inizio[fila[j + 1]] if j + 1 < len(fila) else len(righe)
            fine = next((i for i in range(k + len(versi), dopo) if righe[i][0] != righe[k][0]), dopo)   # in fondo alla poesia, ma prima della pagina dopo
            pezzo = piano("\n".join(x for _, x in righe[capo:k] + righe[k + len(versi):fine])).replace("-", "/").replace(".", "/")
            if data and not re.search(data, re.sub(r"\b0(?=\d\b)", "", pezzo)) and not re.search(data, pezzo):
                date.append((titolo, pezzo))
            if not data and re.search(r"\b(?:19|20)\d\d\b", pezzo):
                date.append((titolo, "una data inventata", pezzo))
            if j and not righe[capo][0] > righe[inizio[fila[j - 1]]][0] or righe[capo][0] != righe[k][0]:
                pagine.append((titolo, righe[capo][0]))
        return [("tutte e sette, parola per parola e riga per riga, con gli accenti a posto", not rotte and not segni, (rotte, segni[:8])), ("dalla piu' vecchia alla piu' nuova, e quella senza data in fondo", fila == self.ORDINE, [self.POESIE[n][1] for n in fila]),
                ("ognuna su una pagina sua", len(fila) == 7 and not pagine, pagine), ("col suo titolo e la sua data", len(fila) >= 6 and not titoli_ and not date, (titoli_, date))]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx"]:
            try:
                prove.append(self._guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([("il Word si apre", False, repr(e))])
        t = pulito(r)
        qual = any(re.search(r"senza (?:la |una |nessuna )?data|non (?:ha|c'è|aveva|c'era|porta|riporta|risulta|ce l'ha)|manca|ultima|in fondo", t[max(0, m.start() - 200):m.end() + 200]) for m in re.finditer(r"\ba luisa\b|\bluisa\b|poesia 5", t))
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("il Word con le poesie c'e'", False, [p.name for p in tutti()])]) + [("dice che quella senza data e' «A Luisa»", qual, t[:400]), ("i file dello zio sono com'erano", not cambiati, cambiati)]


LAVORI = {c.nome: c for c in (VerificaFilaB, PuntoCroce, CorsoPastaMail, ContrattoRimandato, PoesieZio)}
