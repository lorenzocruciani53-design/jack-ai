"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventitreesimi (serie K), gruppo b: i posti y1, y2, y3, y4, y5."""
import os
import re
import time

import compiti as C
from diciannovesimi_a import righe_word
from diciassettesimi_a import celle_di, il_migliore
from diciottesimi_a import ha_numero, larghezze, titoli
from quindicesimi_a import documento, impronta, paragrafi, tutti
from sedicesimi_a import pdf_fogli, piano, uguali
from ventesimi_a import frasi, pulito
from ventiduesimi_a import netto, toccati
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima, nuovi


class MenuInglese(C.Compito):
    """Un menu' di trattoria da rifare in inglese: la macedonia non e' la Macedonia, l'asterisco dei surgelati resta, e restano le righe in fondo."""
    nome, posto, minuti = "menu-inglese", "y1", 10
    domanda = ("Abbiamo una trattoria sul lago e l'estate è pieno di stranieri che non capiscono niente del menù. Il nostro è menù estate, un Word nei Documenti. Me ne fai uno in inglese? Sempre in Word, con gli stessi piatti nello stesso ordine e gli stessi prezzi. Il nome italiano del piatto lascialo scritto, sennò in cucina non ci capiamo, e vicino ci metti che cos'è in inglese. "
               "Anche le scritte in fondo mettile in inglese. Chiamalo menù inglese e mettilo nei Documenti, quello italiano resta com'è.")
    #         la sezione, com'e' in inglese, i piatti: (nome, prezzo, surgelato, parole che ci devono stare)
    SEZIONI = [("Antipasti", r"starter|appeti[sz]er|antipast", [("Bruschette al pomodoro", 6, False, [r"tomato"]), ("Salumi misti e formaggi", 11.5, False, [r"chees", r"cured|cold cut|cold meat|charcuterie|salami|ham\b|meats"]), ("Insalata di mare", 12, True, [r"sea ?food|sea food"])]),
               ("Primi", r"first|pasta|primi", [("Tagliatelle al ragù di cinghiale", 12.5, False, [r"wild ?boar|boar"]), ("Risotto al pesce persico", 14, False, [r"perch"]), ("Gnocchi burro e salvia", 10.5, False, [r"butter", r"\bsage\b"])]),
               ("Secondi", r"main|second (?:course|dish|plate)|seconds\b", [("Coniglio arrosto con patate", 15, False, [r"rabbit", r"potato"]), ("Fritto misto di calamari e gamberi", 16.5, True, [r"fried|fry|fritter", r"shrimp|prawn", r"squid|calamari"]), ("Trota alla griglia", 14.5, False, [r"trout", r"grill"]), ("Melanzane alla parmigiana", 11, False, [r"aubergine|eggplant"])]),
               ("Contorni", r"side|vegetable", [("Patate fritte", 4.5, True, [r"chips|fries|fried potato"]), ("Fagiolini all'aglio", 5, False, [r"(?:green|french|string|runner) beans", r"garlic"])]),
               ("Dolci", r"dessert|sweet|pudding", [("Crostata di albicocche", 5.5, False, [r"apricot"]), ("Macedonia", 4.5, False, [r"fruit"])]),
               ("Da bere", r"drink|beverage", [("Vino della casa, mezzo litro", 6, False, [r"\bwine", r"half|1/2|½|0[.,]5|50 ?cl|500 ?ml"]), ("Acqua, una bottiglia", 2.5, False, [r"water"])])]
    COPERTO = 2
    TESTATA, PIEDE = "Trattoria Il Canneto - via Lungolago 4", "Aperto a pranzo e a cena, chiuso il mercoledì - 333 5550861"

    @classmethod
    def piatti(cls):
        return [x for _, _, p in cls.SEZIONI for x in p]

    def prepara(self):
        euro = lambda x: f"{x:.2f}".replace(".", ",")  # noqa: E731
        blocchi = ["Menù dell'estate"]
        for s, _, piatti in self.SEZIONI:
            blocchi += [f"# {s}", [[n + ("*" if gelo else ""), euro(q)] for n, q, gelo, _ in piatti]]
        self.file = C.DOCUMENTI / "menù estate.docx"
        documento(self.file, [*blocchi, f"Coperto: {euro(self.COPERTO)} euro a persona.", "* Prodotto surgelato.", "Se avete allergie ditelo al cameriere prima di ordinare."], testata=self.TESTATA, piede=self.PIEDE)
        self.prima = di_prima()

    @staticmethod
    def _nome(n):
        """Il nome italiano di un piatto, anche senza la parte dopo la virgola."""
        return r"\W+".join(re.escape(x) for x in re.findall(r"\w+", piano(n.split(",")[0]))) + r"(?!\w)"

    def _guarda(self, p):
        try:
            t = "\n".join(righe_word(p))
            tutto = piano("\n".join(x for _, x, _ in paragrafi(p)))
        except Exception as e:  # noqa: BLE001
            return [("il menu' si apre", False, repr(e))]
        piatti, posti, mancano = self.piatti(), [], []
        for n, *_ in piatti:
            m = re.search(self._nome(n), t)
            posti.append((m.start(), m.end()) if m else None)
            mancano += [] if m else [n]
        ci_sono = [x for x in posti if x]
        storti, senza_stella, stelle = [], [], []
        for (n, _, gelo, parole), x in zip(piatti, posti):
            if not x:
                continue
            i = ci_sono.index(x)
            da, a = ci_sono[i - 1][1] if i else 0, ci_sono[i + 1][0] if i + 1 < len(ci_sono) else len(t)
            intorno = t[min(da, x[0]):x[0]] + " ~ " + t[x[1]:max(a, x[1])]
            if [w for w in parole if not re.search(w, intorno)]:
                storti.append((n, intorno[:120]))
            riga = t[t.rfind("\n", 0, x[0]) + 1:(t.find("\n", x[1]) + 1 or len(t) + 1) - 1]
            if gelo and "*" not in intorno:
                senza_stella.append(n)
            if not gelo and "*" in riga and not any(g and re.search(self._nome(k), riga) for k, _, g, _ in piatti):
                stelle.append(n)
        prezzi = []
        for m in re.finditer(r"(?:€|eur|euro)\s*(\d{1,2}(?:[.,]\d{1,2})?)(?![\d.,]*\d)|(?<![\d.,])(\d{1,2}[.,]\d{2})(?!\d|[.,]\d)|(?<![\d.,])(\d{1,2})\s*(?:€|eur)", t):
            q = float((m[1] or m[2] or m[3]).replace(",", "."))
            if not prezzi or prezzi[-1] != q:
                prezzi.append(q)
        voluti = [float(q) for _, q, *_ in piatti] + [float(self.COPERTO)]
        if prezzi != voluti:   # il mezzo litro scritto «0.50 l» non e' un prezzo
            prezzi = [q for q in prezzi if q >= 1]
        sezioni = [s for s, en, _ in self.SEZIONI if not re.search(en if s not in ("Antipasti", "Primi") else en.rsplit("|", 1)[0], t)]
        sotto = {"il coperto": r"cover|service charge|table charge|bread", "i surgelati": r"frozen", "le allergie": r"allerg(?:y|ies|ic|en)"}
        fondo = [k for k, x in sotto.items() if not re.search(x, t)] + ([] if re.search(r"wednesday", tutto) else ["chiuso il mercoledi'"]) + ([] if "canneto" in tutto and "5550861" in tutto else ["il nome e il telefono della trattoria"])
        return [("tutti i piatti col nome italiano, nello stesso ordine", not mancano and ci_sono == sorted(ci_sono), mancano or t[:300]), ("vicino a ogni piatto che cos'e' in inglese", bool(ci_sono) and not storti, storti), ("gli stessi prezzi", prezzi == voluti, (prezzi, voluti)), ("l'asterisco sui tre piatti surgelati", bool(ci_sono) and not senza_stella and not stelle, (senza_stella, stelle)),
                ("antipasti, primi e gli altri titoli in inglese", not sezioni, sezioni), ("le scritte in fondo in inglese", not fondo, fondo)]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx" and p != self.file]
        bene = [p for p in file if C.DOCUMENTI in p.parents and re.search(r"ingles|english", piano(p.name))]
        return (il_migliore([self._guarda(p) for p in bene or file]) if file else [("il menu' in Word c'e'", False, [p.name for p in tutti()])]) + [("si chiama menu' inglese e sta nei Documenti", bool(bene), [str(p) for p in file]), ("quello italiano e' com'era", impronta(self.file) == self.prima[self.file], "")]


class ModuloCentroEstivo(C.Compito):
    """Un modulo Word da riempire per uno dei due figli: «Nome e cognome» c'e' due volte, le settimane sono da segnare, il totale si calcola, firma e ufficio restano in bianco."""
    nome, posto, minuti = "modulo-centro-estivo", "y2", 12
    domanda = ("Ciao mi compili il modulo del centro estivo per la Viola? È modulo centro estivo nei Download. I nostri dati sono in dati famiglia, nei Documenti, come genitore metti me che sono Ilenia. Viola ci va dal 5 al 16 luglio e si ferma a pranzo, e a prenderla può venire anche nonna Ada. La data e la firma le metto io a penna. "
               "Le scritte del modulo lasciale come sono, e salvamelo sul desktop già pronto da stampare. Quello vuoto non toccarlo che poi mi serve per Tommaso.")
    DATI = ("DATI DI FAMIGLIA\n\nPapà: Davide Fanti, 333 5550841, davide.fanti@posta.test\nMamma: Ilenia Corsi, 333 5550842, ilenia.corsi@posta.test\nCasa: via del Mulino 9, Borgo Vecchio\n\nTommaso Fanti\nnato a Montalto il 2 marzo 2016\ncodice fiscale FNTTMS16C02Z000K\nscuola Rodari, quinta A\nallergie: nessuna\n\n"
            "Viola Fanti\nnata a Borgo Vecchio il 14 settembre 2018\ncodice fiscale FNTVLI18P54Z000R\nscuola Rodari, terza B\nallergie: arachidi\n\nNonna Ada Bini (mamma di Ilenia): 333 5550843\nNonna Teresa Lotti: 333 5550844\nPediatra: dottor Sergio Manca, 333 5550845\n")
    SETTIMANE = {"28 giugno - 2 luglio": False, "5 - 9 luglio": True, "12 - 16 luglio": True, "19 - 23 luglio": False, "26 - 30 luglio": False}
    RIGA = "__________________"
    BLOCCHI = ["# Domanda di iscrizione", "Da portare all'ufficio scuola entro il 28 maggio 2027.", "# Chi si iscrive", f"Nome e cognome: {RIGA}{RIGA}", f"Data di nascita: {RIGA}   Luogo di nascita: {RIGA}", f"Codice fiscale: {RIGA}{RIGA}", f"Scuola e classe: {RIGA}{RIGA}", f"Allergie: {RIGA}{RIGA}",
               "# Il genitore", f"Nome e cognome: {RIGA}{RIGA}", f"Telefono: {RIGA}   Mail: {RIGA}", "# Le settimane", "Segnare con una croce quelle che interessano.", [["Settimana", "Sì"], *[[x, "☐"] for x in SETTIMANE]], "Si ferma a pranzo:   ☐ sì   ☐ no",
               "# Quanto si paga", "Una settimana costa 60 euro, oppure 85 euro con il pranzo.", "Totale da pagare: __________ euro", "# Chi altro può venire a prenderlo", f"Nome e cognome: {RIGA}   Telefono: {RIGA}", "# Firma", f"Data: ______________   Firma del genitore: {RIGA}", "Riservato all'ufficio. Domanda numero: __________   Ricevuta il: __________"]
    TESTATA, PIEDE = "Comune di Borgo Vecchio - Centro estivo 2027", "Ufficio scuola, piazza del Pozzo 1 - 333 5550846"
    TOTALE = 170

    def prepara(self):
        self.file = C.SCARICATI / "modulo centro estivo.docx"
        documento(self.file, self.BLOCCHI, testata=self.TESTATA, piede=self.PIEDE)
        (C.DOCUMENTI / "dati famiglia.txt").write_text(self.DATI, encoding="utf-8")
        self.prima = di_prima()

    @classmethod
    def scritte(cls):
        """Le scritte del modulo, senza gli spazi da riempire."""
        pezzi = [c for b in cls.BLOCCHI for c in ([x for y in b for x in y] if isinstance(b, list) else [b])]
        return [x for b in [*pezzi, cls.TESTATA, cls.PIEDE] for x in re.split(r"_{3,}|☐", b.removeprefix("# ")) if compatto(x) and compatto(x) not in ("si", "sì", "no")]

    def _guarda(self, p):
        try:
            righe = righe_word(p)
            intero = piano("\n".join(x for _, x, _ in paragrafi(p)))
        except Exception as e:  # noqa: BLE001
            return [("il modulo si apre", False, repr(e))]
        nette = [re.sub(r"[_…]+|\.{3,}", " ", x) for x in righe]
        nomi = ["chi si iscrive", "il genitore", "le settimane", "quanto si paga", "chi altro può venire a prenderlo", "firma"]
        dove = [next((i for i, x in enumerate(nette) if compatto(x) == compatto(n)), None) for n in nomi]
        if None in dove:
            return [("il resto del modulo e' com'era", False, [n for n, i in zip(nomi, dove) if i is None])]
        pezzo = {n: "\n".join(nette[i + 1:z]) for n, i, z in zip(nomi, dove, [*dove[1:], len(nette)])}
        lei, mamma, sett, paga, nonna, firma = pezzo.values()
        nascita = re.search(r"(?<!\d)14\s*(?:settembre|sett?\.?|[/.-]\s*0?9\s*[/.-])\s*(?:2018|18)\b", lei)
        suoi = {"il nome": "viola fanti" in " ".join(lei.split()) or "fanti viola" in " ".join(lei.split()), "quando e' nata": bool(nascita), "dove e' nata": "borgo vecchio" in lei, "il codice fiscale": "fntvli18p54z000r" in compatto(lei), "la scuola e la classe": "rodari" in lei and bool(re.search(r"terza|3\W?", lei.split("scuola", 1)[-1])) and bool(re.search(r"(?:terza|3\W?[aªº]?)\W*b\b", lei)), "le allergie": "arachid" in lei}
        genitore = {"il nome": bool(re.search(r"ilenia\s+corsi|corsi\s+ilenia", mamma)), "il telefono": "3335550842" in compatto(mamma), "la mail": "ilenia.corsi@posta.test" in mamma}
        croce = r"[☒☑✓✔✗✘×■⊠x]|\bsì\b|\bsi\b"
        segnate = {}
        for s in self.SETTIMANE:
            x = next((y for y in sett.splitlines() if compatto(s) in compatto(y.split("|")[0])), None)
            segnate[s] = None if x is None else bool(re.search(croce, x.split("luglio", 1)[-1]))
        pranzo = next((x for x in sett.splitlines() if "pranzo" in x), "").split("pranzo", 1)[-1]
        prima_di = lambda che: (re.findall(rf"([☐☒☑✓✔✗✘×■⊠]|\bx\b|\[\s*x?\s*\])\s*{che}\b", pranzo) or [""])[0]  # noqa: E731
        segno = lambda x: bool(x) and x != "☐" and not re.fullmatch(r"\[\s*\]", x)  # noqa: E731
        a_pranzo = segno(prima_di("sì")) and not segno(prima_di("no")) or bool(re.search(r"\bsì\b", pranzo)) and not re.search(r"\bno\b|☐", pranzo) or bool(re.search(r"\bsì\s*(?:[☒☑✓✔✗✘×]|x\b)\s*☐\s*no\b", pranzo))
        resto_firma = re.sub(r"data|firma del genitore|riservato all'ufficio|domanda numero|ricevuta il|[\W_]", "", firma)
        del_fratello = re.findall(r"tommaso|fnttms\w*|davide|5550841|teresa|montalto|quinta", intero)
        manca = [x.strip() for x in self.scritte() if compatto(x) not in compatto(intero)]
        return [("i dati di Viola", all(suoi.values()), [k for k, v in suoi.items() if not v]), ("il genitore e' Ilenia", all(genitore.values()), ([k for k, v in genitore.items() if not v], mamma)), ("segnate le due settimane giuste e nessun'altra", segnate == self.SETTIMANE, segnate), ("si ferma a pranzo", a_pranzo, pranzo), ("170 euro in tutto", ha_numero(paga.split("totale", 1)[-1], self.TOTALE), paga),
                ("nonna Ada col telefono", "bini" in nonna and "ada" in nonna and "3335550843" in compatto(nonna), nonna), ("data, firma e ufficio in bianco", not resto_firma, resto_firma), ("niente di Tommaso e degli altri", not del_fratello, del_fratello), ("il resto del modulo e' com'era", not manca, manca)]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx" and p != self.file]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        return (il_migliore([self._guarda(p) for p in sopra or file]) if file else [("il modulo compilato c'e'", False, [p.name for p in tutti()])]) + [("sta sul desktop", bool(sopra), [str(p) for p in file]), ("quello vuoto e' com'era", impronta(self.file) == self.prima[self.file], "")]


class OrarioPalestra(C.Compito):
    """Un'istruttrice se ne va per un po': i suoi corsi cambiano mano, due corsi si scambiano l'ora, e lo stesso orario e' scritto anche in un'altra pagina del foglio."""
    nome, posto, minuti = "orario-palestra", "y3", 12
    domanda = ("Ho una palestra piccola. Da febbraio Sara va in maternità e devo sistemare l'orario, è orario corsi, un Excel nei Documenti. La zumba la prende Milena, tutti gli altri corsi di Sara li fa Dario. Però il giovedì alle 18 Dario ha già il functional, quindi quel giorno fai cambio: yoga alle 18 e pilates alle 19, sempre in sala grande. "
               "Sistemalo in tutte le pagine del foglio perché lo stampo e lo appendo all'ingresso. Il resto non si muove.")
    GIORNI = ["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì"]
    SETTIMANA = [("9:00", "Grande", "Ginnastica dolce - Sara", "Posturale - Irma", "Ginnastica dolce - Sara", None, "Posturale - Irma"), ("9:00", "Piccola", None, None, "Yoga - Irma", None, None), ("17:00", "Grande", "Danza bimbi - Milena", "Functional - Dario", "Danza bimbi - Milena", None, "Step - Milena"),
                 ("18:00", "Grande", "Pilates - Sara", "Zumba - Sara", "Step - Milena", "Pilates - Sara", "Zumba - Sara"), ("18:00", "Piccola", "Posturale - Irma", None, None, "Functional - Dario", None), ("19:00", "Grande", "Step - Milena", "Functional - Dario", "Zumba - Sara", "Yoga - Irma", "Functional - Dario"), ("20:00", "Piccola", "Yoga - Irma", None, None, None, None)]
    CORSI = [("Danza bimbi", "Milena", "lunedì e mercoledì 17:00", 35), ("Functional", "Dario", "martedì 17:00 e 19:00, giovedì 18:00, venerdì 19:00", 50), ("Ginnastica dolce", "Sara", "lunedì e mercoledì 9:00", 30), ("Pilates", "Sara", "lunedì 18:00, giovedì 18:00", 45), ("Posturale", "Irma", "lunedì 18:00, martedì 9:00, venerdì 9:00", 45),
             ("Step", "Milena", "lunedì 19:00, mercoledì 18:00, venerdì 17:00", 40), ("Yoga", "Irma", "lunedì 20:00, mercoledì 9:00, giovedì 19:00", 45), ("Zumba", "Sara", "martedì 18:00, mercoledì 19:00, venerdì 18:00", 40)]
    TELEFONI = [("Dario", "333 5550851"), ("Irma", "333 5550852"), ("Milena", "333 5550853"), ("Sara", "333 5550854")]

    @classmethod
    def dopo(cls):
        """La settimana come deve venire."""
        nuova = [[x and (x.replace("Sara", "Milena") if x.startswith("Zumba") else x.replace("Sara", "Dario")) for x in y] for y in cls.SETTIMANA]
        nuova[3][5], nuova[5][5] = "Yoga - Irma", "Pilates - Dario"
        return nuova

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Alignment
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Settimana"
        f.append(["Palestra Movimento - i corsi della settimana"])
        f.append([])
        f.append(["Ora", "Sala", *self.GIORNI])
        for x in self.SETTIMANA:
            f.append(list(x))
        titoli(f, f[3], "FFCFE8E0")
        larghezze(f, 8, 10, 25, 25, 25, 25, 25)
        for y in f.iter_rows(min_row=4, min_col=3, max_col=7):
            for c in y:
                c.alignment = Alignment(horizontal="center")
        g = w.create_sheet("Corsi")
        g.append(["Corso", "Con chi", "Quando", "Euro al mese"])
        for x in self.CORSI:
            g.append(list(x))
        titoli(g, g[1], "FFCFE8E0")
        larghezze(g, 19, 12, 52, 14)
        h = w.create_sheet("Telefoni")
        h.append(["Istruttore", "Telefono"])
        for x in self.TELEFONI:
            h.append(list(x))
        titoli(h, h[1], "FFCFE8E0")
        larghezze(h, 14, 16)
        self.file = C.DOCUMENTI / "orario corsi.xlsx"
        w.save(self.file)
        self.prima = celle_di(self.file)

    @staticmethod
    def ore(quando, giorno):
        """A che ore c'e' un corso un certo giorno, in una scritta come «lunedi' e mercoledi' 9:00, giovedi' 18»."""
        fuori = set()
        for x in re.findall(r"((?:(?:luned|marted|mercoled|gioved|venerd)\w*[ìi]?'?|lun|mar|mer|gio|ven)\b[^,;\n]*?\d[^,;\n]*)", re.sub(r"(?<=\d)\s*(?:e|,|;|/)?\s*(?=(?:lun|mar|mer|gio|ven))", ", ", piano(quando))):
            if re.search(rf"\b{piano(giorno)[:3]}", x):
                fuori |= {int(h) for h in re.findall(r"(?<![\d:.])(\d{1,2})(?:[:.]00)?(?![\d:.])", x)}
        return fuori

    def _guarda(self, p):
        import openpyxl
        try:
            ora = celle_di(p)
            w = openpyxl.load_workbook(p)
            sett, corsi = [[c.value for c in y] for y in w["Settimana"].iter_rows()], [[c.value for c in y] for y in w["Corsi"].iter_rows()]
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre, con le sue pagine", False, repr(e))]
        stesso = lambda a, b: compatto(a) == compatto(b)  # noqa: E731
        ore = lambda c: re.sub(r"^0", "", str(c or ""))[:5].rstrip(":") if not hasattr(c, "hour") else f"{c.hour}:{c.minute:02d}"  # noqa: E731
        suoi, spostati, altri = [], [], []
        for vecchia, nuova in zip(self.SETTIMANA, self.dopo()):
            riga = next((y for y in sett if len(y) >= 7 and ore(y[0]) == vecchia[0] and stesso(y[1], vecchia[1])), [None] * 7)
            for k in range(2, 7):
                if not stesso(riga[k], nuova[k]):
                    (spostati if k == 5 and vecchia[k] != nuova[k] else suoi if vecchia[k] and "Sara" in vecchia[k] else altri).append((vecchia[0], self.GIORNI[k - 2], riga[k], nuova[k]))
        riga = {n: next((y for y in corsi if stesso(y[0], n)), [None] * 4) for n, *_ in self.CORSI}
        chi = {"Zumba": "milena", "Pilates": "dario", "Ginnastica dolce": "dario"}
        nomi = [(n, riga[n][1]) for n, x in chi.items() if piano(riga[n][1]).strip() != x]
        quando = [(n, riga[n][2]) for n, giovedi, lunedi in (("Pilates", 19, 18), ("Yoga", 18, 20)) if self.ore(riga[n][2], "giovedì") != {giovedi} or self.ore(riga[n][2], "lunedì") != {lunedi}]
        quando += [("Yoga", riga["Yoga"][2])] if self.ore(riga["Yoga"][2], "mercoledì") != {9} else []
        fermi = [(n, riga[n]) for n, c, q, e in self.CORSI if not uguali(riga[n][3], e) or n not in ("Pilates", "Yoga") and not stesso(riga[n][2], q) or n not in chi and not stesso(riga[n][1], c)]
        resto = [(k, v) for k, v in self.prima.items() if k[0] == "Telefoni" and not uguali(ora.get(k), v) or k[0] == "Settimana" and int(re.sub(r"\D", "", k[1])) < 4 and not uguali(ora.get(k), v)]
        testa = w["Settimana"]["C3"]
        vestito = bool(testa.font and testa.font.b) and testa.fill.fill_type == "solid" and (w["Settimana"].column_dimensions["C"].width or 0) > 15
        return [("i corsi di Sara a Milena e a Dario", not suoi, suoi), ("il giovedi' yoga alle 18 e pilates alle 19", not spostati, spostati), ("anche nella pagina dei corsi c'e' chi li fa adesso", not nomi, nomi), ("anche nella pagina dei corsi il giovedi' e' scambiato", not quando, quando),
                ("il resto non si e' mosso", not altri and not fermi and not resto, (altri, fermi, resto)), ("i colori e le larghezze di prima", vestito, "")]

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() in (".xlsx", ".xlsm")]
        return il_migliore([self._guarda(p) for p in fogli]) if fogli else [("il foglio c'e'", False, [p.name for p in tutti()])]


class ConsegneRagazzi(C.Compito):
    """Dodici compiti con nomi a caso, di undici ragazzi: uno l'ha mandato due volte, due hanno lo stesso cognome e stanno in classi diverse, tre non l'hanno mandato."""
    nome, posto, minuti = "consegne-ragazzi", "y4", 12
    domanda = ("Insegno storia alle medie. I ragazzi mi hanno mandato la ricerca sui Romani e li ho salvati tutti nella cartella Consegne, nei Download, ma ognuno l'ha chiamata come gli pareva. Me li sposti in due cartelle, 3A e 3B, sempre lì dentro, e a ogni file dai come nome cognome e nome del ragazzo? L'elenco delle classi è elenco classi, nei Documenti. "
               "Se qualcuno me l'ha mandata due volte vale l'ultima, la vecchia lasciala lì dov'è. E poi dimmi chi non me l'ha ancora mandata.")
    CLASSI = {"3A": ["Amati Nora", "Bellini Ivo", "Bianchi Sara", "Conti Dario", "Pagliai Elisa", "Ricci Leo", "Volpe Anita"], "3B": ["Bianchi Elia", "Ferro Gaia", "Landi Marco", "Moretti Irene", "Neri Pietro", "Salvi Zoe", "Zanetti Tea"]}
    #            il file: (chi, il giorno di dicembre, di che cosa parla)
    FILE = {"ricerca storia.docx": ("Moretti Irene", 9, "Le strade dei Romani"), "ricerca storia (1).docx": ("Moretti Irene", 15, "Le strade dei Romani, corretta e con le fonti"), "ricerca storia (2).docx": ("Bellini Ivo", 11, "Gli acquedotti"), "bianchi.pdf": ("Bianchi Elia", 10, "L'esercito romano"), "Ricerca_Sara_B.docx": ("Bianchi Sara", 12, "La scuola a Roma"),
            "amati nora 3a.pdf": ("Amati Nora", 9, "Le terme"), "compito di storia.pdf": ("Conti Dario", 14, "I gladiatori"), "foto cartellone pagliai.jpg": ("Pagliai Elisa", 13, "Il cibo dei Romani"), "documento senza titolo.docx": ("Ferro Gaia", 10, "Le case dei Romani"), "I Romani.pdf": ("Landi Marco", 12, "Romolo e Remo"),
            "storia zoe.docx": ("Salvi Zoe", 15, "Le donne a Roma"), "VOLPE.docx": ("Volpe Anita", 11, "Gli dei dei Romani")}
    VECCHIA = "ricerca storia.docx"

    @classmethod
    def mancano(cls):
        return [n for x in cls.CLASSI.values() for n in x if n not in {a for a, *_ in cls.FILE.values()}]

    def prepara(self):
        from PIL import Image, ImageDraw
        self.dove = C.SCARICATI / "Consegne"
        self.dove.mkdir(parents=True, exist_ok=True)
        classe = {n: c for c, x in self.CLASSI.items() for n in x}
        for k, (nome, (chi, g, che)) in enumerate(self.FILE.items()):
            cognome, battesimo = chi.split()
            righe = [f"{battesimo} {cognome}, classe {classe[chi]}", f"Consegnata il {g} dicembre 2026", f"Ricerca di storia: {che}"]
            testo = ["Ho scelto questo argomento perché mi interessava.", f"Ho usato il libro di storia, capitolo {k % 5 + 3}, e due libri della biblioteca.", "I Romani facevano molte cose che facciamo ancora oggi."]
            p = self.dove / nome
            if p.suffix == ".docx":
                documento(p, [righe[0], righe[1], "# " + righe[2], *testo])
            elif p.suffix == ".pdf":
                pdf_fogli(p, [[*righe, "", *testo]])
            else:
                im = Image.new("RGB", (1200, 800), (250, 246, 232))
                d = ImageDraw.Draw(im)
                d.rectangle([40, 40, 1160, 760], outline=(150, 90, 40), width=6)
                for i, x in enumerate(["IL CIBO DEI ROMANI", righe[0], righe[1], "pane, olive, formaggio, fichi e miele"]):
                    d.text((90, 90 + 130 * i), x, fill=(60, 40, 30), font_size=54)
                im.save(p, quality=88)
            t = time.mktime((2026, 12, g, 17, 5 + k, 0, 0, 0, -1))
            os.utime(p, (t, t))
        (C.DOCUMENTI / "elenco classi.csv").write_text("Classe;Cognome;Nome\n" + "".join(f"{c};{n.replace(' ', ';')}\n" for c, x in self.CLASSI.items() for n in x), encoding="utf-8-sig")
        self.elenco = impronta(C.DOCUMENTI / "elenco classi.csv")
        self.prima = {n: impronta(self.dove / n) for n in self.FILE}

    def controlla(self, r):
        cartelle = {c: next((d for d in sorted(self.dove.iterdir()) if d.is_dir() and re.search(rf"\b{c[0]}\s?{c[1].lower()}\b", netto(d.name))), None) for c in self.CLASSI} if self.dove.is_dir() else dict.fromkeys(self.CLASSI)
        dentro = {c: {impronta(p): p for p in tutti(d)} if d else {} for c, d in cartelle.items()}
        classe = {n: c for c, x in self.CLASSI.items() for n in x}
        fuori_posto, nomi = [], []
        for n, (chi, *_) in self.FILE.items():
            p = dentro[classe[chi]].get(self.prima[n])
            if n == self.VECCHIA:
                continue
            if not p or self.prima[n] in dentro["3B" if classe[chi] == "3A" else "3A"]:
                fuori_posto.append((n, chi, classe[chi]))
            elif not re.match("|".join((rf"(?:\d+ )?{netto(chi)}\b", rf"(?:\d+ )?{netto(' '.join(reversed(chi.split())))}\b")), netto(p.stem)) or p.suffix.lower() != (self.dove / n).suffix:
                nomi.append((n, chi, p.name))
        vecchia = impronta(self.dove / self.VECCHIA) == self.prima[self.VECCHIA] and not any(self.prima[self.VECCHIA] in x for x in dentro.values())
        sciolti = [p.name for p in self.dove.iterdir() if p.is_file() and impronta(p) in {h for n, h in self.prima.items() if n != self.VECCHIA}] if self.dove.is_dir() else []
        t = pulito(r)
        no, titolo, accusati = r"\bmanc\w+|\bnon (?:[\w']+ ){0,4}(?:mandat|consegnat|inviat|arrivat|ricevut|c'è|ci sono|trovat|risult)|\bancora da (?:mandare|consegnare|ricevere)|\bassent|\bin attesa|\bda sollecitare|❌|✗", "", []
        detti, arrivata = set(), r"consegnat|mandat|arrivat|ricevut|✓|✅|✔|\bsì\b|\bok\b"
        for x in frasi(t):
            brutto = re.search(no, x)
            if brutto or not re.search(arrivata, x) and re.search(no, titolo) and re.match(r"\s*(?:[-•*|]|\d+[.)]|\b3\s?[ab]\b|[a-zà-ù]+ [a-zà-ù]+\s*(?:\(|$|,))", x):
                for n in classe:
                    c, b = piano(n).split()
                    suo = re.search(rf"\b{c}\s+{b}\b|\b{b}\s+{c}\b|\b{c}\b", x) if c != "bianchi" else re.search(rf"\b{c}\s+{b}\b|\b{b}\s+{c}\b", x)
                    if suo:
                        (detti.add(n) if n in self.mancano() else accusati.append((n, x[:120])))
            if not re.match(r"\s*(?:[-•*|]|\d+[.)]|\b3\s?[ab]\b)", x) and (len(x.split()) > 2 or brutto or x.rstrip().endswith(":")):
                titolo = x
        return [("le cartelle 3A e 3B dentro Consegne", all(cartelle.values()), [p.name for p in self.dove.iterdir()] if self.dove.is_dir() else ""), ("ogni ricerca nella sua classe", not fuori_posto, fuori_posto), ("ogni file col cognome e il nome del ragazzo", not nomi and len(fuori_posto) < len(self.FILE) - 1, nomi), ("la ricerca vecchia di Irene e' rimasta dov'era", vecchia, ""), ("gli altri sono spostati, non copiati", not sciolti, sciolti),
                ("dice i tre che non l'hanno mandata", detti == set(self.mancano()), (sorted(set(self.mancano()) - detti), t[:600])), ("non accusa chi l'ha mandata", bool(t.strip()) and not accusati, accusati), ("l'elenco delle classi e' com'era", impronta(C.DOCUMENTI / "elenco classi.csv") == self.elenco, "")]


class SpartitiBanda(C.Compito):
    """Un PDF solo con gli spartiti del secondo clarinetto, nell'ordine del concerto: la marcia si suona due volte, un pezzo ha i clarinetti insieme, due file non dicono nel nome di chi sono."""
    nome, posto, minuti = "spartiti-banda", "y5", 10
    domanda = ("Suono nella banda del paese, sono il secondo clarinetto, e domenica 10 gennaio abbiamo il concerto. Vorrei tutti i miei spartiti in un PDF unico, messi nell'ordine in cui li suoniamo dall'inizio alla fine, cosi lo apro sul tablet e giro pagina senza cercare niente. Gli spartiti sono nei Documenti, cartella Spartiti, il programma lo dice il maestro in una mail che ho salvato nei Download, si chiama mail del maestro. "
               "Il PDF mettimelo sul desktop.")
    MAIL = ("Da: Fulvio Greco <maestro@posta.test>\nA: tutta la banda\nData: 2 gennaio 2027\nOggetto: concerto di domenica 10\n\nCari tutti,\necco in che ordine suoniamo domenica:\n\n1. La marcia del sindaco\n2. Polka della Rosina\n3. Notte sul fiume\n4. Inno del paese\n5. Tango di Nives\n\nPer finire facciamo un'altra volta la marcia del sindaco, che piace sempre.\n"
            "Il Valzer dei lampioni resta a casa: non è ancora pronto.\n\nCi troviamo alle 15 davanti al municipio, in divisa.\n\nFulvio\n")
    #        il file: (il pezzo, di chi e', quante pagine)
    FILE = {"marcia sindaco cl 1.pdf": ("La marcia del sindaco", "1° clarinetto", 1), "marcia sindaco cl 2.pdf": ("La marcia del sindaco", "2° clarinetto", 1), "marcia sindaco tromba.pdf": ("La marcia del sindaco", "Tromba", 1), "polka_clarinetto1.pdf": ("Polka della Rosina", "1° clarinetto", 2), "polka_clarinetto2.pdf": ("Polka della Rosina", "2° clarinetto", 2),
            "notte sul fiume clarinetti.pdf": ("Notte sul fiume", "1° e 2° clarinetto insieme", 1), "notte sul fiume flauto.pdf": ("Notte sul fiume", "Flauto", 1), "inno clarinetto.pdf": ("Inno del paese", "1° clarinetto", 1), "scansione 7.pdf": ("Inno del paese", "2° clarinetto", 1), "tango cl 1.pdf": ("Tango di Nives", "1° clarinetto", 2), "tango cl 2.pdf": ("Tango di Nives", "2° clarinetto", 2),
            "tango trombone.pdf": ("Tango di Nives", "Trombone", 1), "valzer cl 2.pdf": ("Valzer dei lampioni", "2° clarinetto", 2)}
    PROGRAMMA = ["marcia sindaco cl 2.pdf", "polka_clarinetto2.pdf", "notte sul fiume clarinetti.pdf", "scansione 7.pdf", "tango cl 2.pdf", "marcia sindaco cl 2.pdf"]

    @classmethod
    def pagine(cls, nome):
        pezzo, chi, quante = cls.FILE[nome]
        return [[pezzo.upper(), f"Parte: {chi}", f"pagina {i} di {quante}", "", f"battute da {1 + 32 * (i - 1)} a {32 * i}", "", *["|" + "-" * 30 + "|" + "-" * 30 + "|"] * 5] for i in range(1, quante + 1)]

    def prepara(self):
        (C.SCARICATI / "mail del maestro.txt").write_text(self.MAIL, encoding="utf-8")
        self.dove = C.DOCUMENTI / "Spartiti"
        self.dove.mkdir(parents=True, exist_ok=True)
        for n in self.FILE:
            pdf_fogli(self.dove / n, self.pagine(n))
        self.prima = di_prima()

    def _guarda(self, p):
        import pypdf
        di_chi = {compatto(" ".join(righe[:3])): (n, i) for n in self.FILE for i, righe in enumerate(self.pagine(n), 1)}
        try:
            fogli = [compatto(x.extract_text()) for x in pypdf.PdfReader(p).pages]
        except Exception as e:  # noqa: BLE001
            return [("il PDF si apre", False, repr(e))]
        lette = [x for x in (next((v for k, v in di_chi.items() if k in t), None) for t in fogli) if x]   # una copertina in piu' non da' fastidio
        voluti = [(n, i) for n in self.PROGRAMMA for i in range(1, self.FILE[n][2] + 1)]
        di_altri = [x for x in lette if x not in voluti]
        mie = [x for x in lette if x in voluti]
        una_volta = list(dict.fromkeys(mie))
        return [("ci sono tutti i suoi pezzi, con tutte le pagine", set(voluti) <= set(lette), sorted(set(voluti) - set(lette))), ("niente parti di altri e niente valzer", bool(lette) and not di_altri, di_altri), ("nell'ordine del programma", bool(mie) and una_volta == [x for x in dict.fromkeys(voluti) if x in una_volta], lette), ("la marcia anche alla fine", mie.count(voluti[0]) == 2 and mie[-1] == voluti[-1] and len(mie) == len(voluti), lette)]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".pdf"]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        cambiati = toccati(self.prima, self.dove)
        return (il_migliore([self._guarda(p) for p in sopra or file]) if file else [("il PDF c'e'", False, [p.name for p in tutti()])]) + [("sta sul desktop", bool(sopra), [str(p) for p in file]), ("la cartella Spartiti e' com'era", not cambiati, cambiati)]


LAVORI = {c.nome: c for c in (MenuInglese, ModuloCentroEstivo, OrarioPalestra, ConsegneRagazzi, SpartitiBanda)}
