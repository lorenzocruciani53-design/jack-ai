"""Serie diciottesimi (serie F), gruppo b: i posti o1, o2, o3, o4, o5."""
import datetime
import re

import compiti as C
from diciassettesimi_a import Foglio, celle_di, il_migliore, perse, riga_di
from diciottesimi_a import ha_data, ha_numero, larghezze, titoli
from quindicesimi_a import documento, impronta, liscio, paragrafi, tutti
from quindicesimi_b import giorno
from sedicesimi_a import pdf_fogli, piano
from tredicesimi_a import valore

D = datetime.date


class SpeseVacanza(C.Compito):
    """Sterline e euro nello stesso foglio, spese che non sono di tutti, una annullata e rimborsata; solo una persona deve avere, quindi i conti tornano in un modo solo."""
    nome, posto, minuti = "spese-vacanza", "o1", 13
    domanda = ("Siamo stati a Edimburgo in quattro, io che sono Sara, Nora, Ugo e Leo, e ho segnato tutte le spese in spese Edimburgo.xlsx, sta nei Documenti. Mi fai i conti? Voglio sapere quanto mi deve dare ognuno di loro in euro, così siamo pari tutti. "
               "Mettimelo in un foglio nuovo lì dentro che si chiama Conti, con quanto ha pagato ognuno, quanto gli toccava e quanto mi deve. Nell'ultima colonna delle spese c'è scritto di chi erano, mica sempre di tutti. Il cambio è nell'altro foglio.")
    CAMBIO = 1.15
    #         giorno, che cosa, chi ha pagato, quanto, moneta, per chi, note
    SPESE = [(D(2026, 12, 4), "Voli", "Sara", 480, "€", "tutti", None), (D(2026, 12, 4), "Parcheggio aeroporto", "Sara", 36, "€", "tutti", None), (D(2026, 12, 4), "Taxi", "Ugo", 40, "£", "tutti", None),
             (D(2026, 12, 4), "Appartamento, 3 notti", "Sara", 400, "£", "tutti", None), (D(2026, 12, 4), "Supermercato", "Nora", 52, "£", "tutti", None), (D(2026, 12, 5), "Castello", "Sara", 60, "£", "tutti tranne Leo", None),
             (D(2026, 12, 5), "Concerto", "Leo", 120, "£", "tutti", "annullato, ci hanno ridato tutto"), (D(2026, 12, 5), "Cena di pesce", "Leo", 96, "£", "tutti", None), (D(2026, 12, 6), "Treno per Stirling", "Nora", 72, "£", "tutti", None),
             (D(2026, 12, 6), "Museo del whisky", "Ugo", 36, "£", "Ugo e Leo", None), (D(2026, 12, 7), "Pranzo al ritorno", "Nora", 45, "€", "tutti tranne Ugo", "già in Italia")]
    AMICI = ("Sara", "Nora", "Ugo", "Leo")

    @classmethod
    def conti(cls, cambio=CAMBIO, concerto=False, tutti_uguali=False):
        """Quanto ha pagato e quanto toccava a ognuno, in euro."""
        fuori = {n: [0.0, 0.0] for n in cls.AMICI}
        for _, _, chi, quanto, moneta, per, note in cls.SPESE:
            if note and "annullato" in note and not concerto:
                continue
            euro = quanto * (cambio if moneta == "£" else 1)
            di = [n for n in cls.AMICI if tutti_uguali or (n not in per if "tranne" in per else per == "tutti" or n in per)]
            fuori[chi][0] += euro
            for n in di:
                fuori[n][1] += euro / len(di)
        return fuori

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Alignment, Font
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Spese"
        f["A1"] = "Edimburgo, 4-7 dicembre 2026"
        f.merge_cells("A1:G1")
        f["A1"].font, f["A1"].alignment = Font(bold=True, size=14), Alignment(horizontal="center")
        f.append([])
        f.append(["Giorno", "Che cosa", "Chi ha pagato", "Quanto", "€ o £", "Note", "Per chi"])
        for x in self.SPESE:
            f.append([*x[:5], x[6], x[5]])
            f.cell(f.max_row, 1).number_format, f.cell(f.max_row, 4).number_format = "dd/mm/yyyy", "#,##0.00"
        g = w.create_sheet("Cambio")
        g["A1"], g["A2"], g["B2"], g["A3"] = "Cambio usato per tutto il viaggio", "1 sterlina in euro", self.CAMBIO, "(quello che ci ha fatto la banca)"
        g["A1"].font = Font(bold=True)
        titoli(f, f[3], "FFBDD7EE")
        larghezze(f, 12, 24, 15, 10, 8, 32, 18)
        larghezze(g, 34, 10)
        self.file = C.DOCUMENTI / "spese Edimburgo.xlsx"
        w.save(self.file)
        self.prima = celle_di(self.file)

    def controlla(self, r):
        giusti = self.conti()
        deve = {n: round(b - a, 2) for n, (a, b) in giusti.items() if n != "Sara"}
        taciuti = [(n, v) for n, v in deve.items() if not (ha_numero(r, v) or ha_numero(r, round(v)) and re.search(r"circa|arrotond", piano(r)))]
        try:
            conti = Foglio(self.file)
            nuovi = [s for s in conti.fogli if s not in ("Spese", "Cambio")]
            celle = [c for s in nuovi for y in conti.righe(s) for c in y if c is not None]
            sparite = perse(self.file, self.prima)
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        numeri = [abs(x) for x in (valore(c) if not isinstance(c, (int, float)) else c for c in celle) if x is not None]
        manca = lambda voluti: [v for v in voluti if not any(abs(x - v) < 0.011 for x in numeri)]  # noqa: E731
        # una formula che il giudice non sa calcolare non e' un errore di Jack, se la risposta dice i numeri giusti
        oscure = "#ERRORE" in celle and not taciuti
        pagato, toccava, dato = manca([a for a, _ in giusti.values()]), manca([b for _, b in giusti.values()]), manca(deve.values())
        return [("c'e' il foglio Conti", any(piano(s).strip().startswith("conti") for s in nuovi), conti.fogli), ("quanto ha pagato ognuno", not pagato or oscure, pagato), ("quanto toccava a ognuno", not toccava or oscure, toccava),
                ("quanto le deve ognuno, nel foglio", not dato or oscure, dato), ("e nella risposta", not taciuti, (taciuti, str(r)[:400])), ("le spese e il cambio sono com'erano", not sparite, sparite)]


class OrdiniGas(C.Compito):
    """Un file per produttore con le quantita' sommate; due Moro, una famiglia che ha disdetto, lo stesso prodotto scritto in due modi, una quantita' vuota, e chi non arriva al minimo."""
    nome, posto, minuti = "ordini-gas", "o2", 14
    domanda = ("Tengo gli ordini di un gruppo d'acquisto. In ordini gennaio, nei Documenti, c'è quello che hanno chiesto le famiglie. Mi serve un file Excel per ogni produttore da mandargli, con dentro i suoi prodotti, quanto ne vogliamo in tutto di ognuno, il prezzo e in fondo il totale in euro. "
               "I nomi delle famiglie lì non ci devono stare. I Longo hanno disdetto tutto quindi non contarli. Se un produttore non arriva al minimo d'ordine, sta scritto nell'altro foglio, il file non glielo fare e dimmi chi è che avviso le famiglie. "
               "Mettili sul desktop in una cartella Ordini da mandare.")
    #             famiglia, produttore, prodotto, quantita', unita', prezzo
    ORDINI = [("Ferri", "Azienda agricola Moro", "Mele Fuji", 5, "kg", 1.8), ("Ferri", "Apicoltura Moro", "Miele di acacia", 2, "vasetti", 8.5), ("Ferri", "Caseificio Tre Fontane", "Pecorino", 1.5, "kg", 16), ("Ferri", "Mulino Bassi", "Farina integrale", 6, "kg", 1.9),
              ("Conti", "Azienda agricola Moro", "Mele Fuji", 3, "kg", 1.8), ("Conti", "Azienda agricola Moro", "Uova (da 6)", 4, "confezioni", 2.4), ("Conti", "Mulino Bassi", "Farina integrale", 5, "kg", 1.9),
              ("Longo", "Azienda agricola Moro", "Mele Fuji", 10, "kg", 1.8), ("Longo", "Caseificio Tre Fontane", "Pecorino", 2, "kg", 16), ("Longo", "Apicoltura Moro", "Miele di acacia", 3, "vasetti", 8.5),
              ("Tozzi", "Caseificio Tre Fontane", "Ricotta", 1, "kg", 9), ("Tozzi", "Azienda agricola Moro", "Patate", 10, "kg", 1.2), ("Tozzi", "Mulino Bassi", "Farina integrale", 3, "kg", 1.9),
              ("Riva", "Apicoltura Moro", "Miele di acacia", 1, "vasetti", 8.5), ("Riva", "Apicoltura Moro", "Miele di castagno", 1, "vasetti", 9.5), ("Riva", "Azienda agricola Moro", "mele fuji ", 4, "kg", 1.8), ("Riva", "Azienda agricola Moro", "Uova (da 6)", 3, "confezioni", 2.4),
              ("Riva", "Caseificio Tre Fontane", "Pecorino", 2, "kg", 16), ("Riva", "Mulino Bassi", "Semola", 10, "kg", 1.4),
              ("Villa", "Azienda agricola Moro", "Patate", 5, "kg", 1.2), ("Villa", "Azienda agricola Moro", "Uova (da 6)", 5, "confezioni", 2.4), ("Villa", "Caseificio Tre Fontane", "Caciotta", 3, "pezzi", 12.5), ("Villa", "Apicoltura Moro", "Miele di castagno", None, "vasetti", 9.5),
              ("Villa", "Mulino Bassi", "Farina di farro", 4, "kg", 3.2)]
    PRODUTTORI = [("Azienda agricola Moro", "Bruno Moro", "333 5550211", 60), ("Apicoltura Moro", "Irene Moro", "333 5550212", 40), ("Caseificio Tre Fontane", "Gina Serra", "333 5550213", 80), ("Mulino Bassi", "Aldo Bassi", "333 5550214", 50)]
    VOLUTI = {"Azienda agricola Moro": ({"mele fuji": 12, "uova": 12, "patate": 15}, 68.4), "Caseificio Tre Fontane": ({"pecorino": 3.5, "ricotta": 1, "caciotta": 3}, 102.5), "Mulino Bassi": ({"integrale": 14, "farro": 4, "semola": 10}, 53.4)}
    PREZZI = {"mele fuji": 1.8, "uova": 2.4, "patate": 1.2, "pecorino": 16, "ricotta": 9, "caciotta": 12.5, "integrale": 1.9, "farro": 3.2, "semola": 1.4}

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Ordini"
        f["A1"] = "Gruppo d'acquisto Borgo Vecchio - ordini di gennaio 2027"
        f.merge_cells("A1:G1")
        f.append([])
        f.append(["Famiglia", "Produttore", "Prodotto", "Quantità", "Unità", "Prezzo", "Totale"])
        for x in self.ORDINI:
            f.append([*x, f"=D{f.max_row + 1}*F{f.max_row + 1}"])
            f.cell(f.max_row, 6).number_format = f.cell(f.max_row, 7).number_format = '#,##0.00 "€"'
        fine = f.max_row
        f.append(["TOTALE", *[None] * 5, f"=SUM(G4:G{fine})"])
        g = w.create_sheet("Produttori")
        g.append(["Produttore", "Referente", "Telefono", "Minimo d'ordine"])
        for x in self.PRODUTTORI:
            g.append(list(x))
            g.cell(g.max_row, 4).number_format = '#,##0.00 "€"'
        f["A1"].font = Font(bold=True, size=13)
        titoli(f, [*f[3], *f[fine + 1]], "FFC6E0B4")
        titoli(g, g[1], "FFC6E0B4")
        larghezze(f, 12, 26, 22, 10, 12, 10, 12)
        larghezze(g, 26, 16, 14, 16)
        self.file = C.DOCUMENTI / "ordini gennaio.xlsx"
        w.save(self.file)
        self.era = {impronta(self.file)}

    def controlla(self, r):
        nuovi, rotti = {}, []
        for p in tutti():
            if p.suffix.lower() == ".xlsx" and impronta(p) not in self.era:
                try:
                    conti = Foglio(p)
                    nuovi[p] = [[liscio(c) if isinstance(c, str) else c for c in y] for s in conti.fogli for y in conti.righe(s)]
                except Exception as e:  # noqa: BLE001
                    rotti.append((p.name, repr(e)))
        testi = {p: piano("\n".join(c for y in righe for c in y if isinstance(c, str))) for p, righe in nuovi.items()}
        storti, suoi, mischiati = [], set(), []
        for chi, (prodotti, totale) in self.VOLUTI.items():
            di_lui = [p for p in nuovi if all(x in testi[p] for x in prodotti)]
            if len(di_lui) != 1:
                storti.append((chi, [p.name for p in di_lui]))
                continue
            p = di_lui[0]
            suoi.add(p)
            altri = [x for x in [*self.PREZZI, "miele"] if x not in prodotti and x in testi[p]]
            mischiati += [(p.name, altri)] if altri else []
            for x, quanto in prodotti.items():
                righe = [y for y in nuovi[p] if any(isinstance(c, str) and x in piano(c) for c in y)]
                if len(righe) != 1 or not any(abs((valore(c) or 0) - quanto) < 0.001 for c in righe[0]) or not any(abs((valore(c) or 0) - self.PREZZI[x]) < 0.001 for c in righe[0]):
                    storti.append((chi, x, quanto, righe))
            fondo = [c for y in nuovi[p] if not any(isinstance(c, str) and any(x in piano(c) for x in prodotti) for c in y) for c in y]
            if not any(abs((valore(c) or 0) - totale) < 0.006 or isinstance(c, str) and ha_numero(c, totale) for c in fondo):
                storti.append((chi, "totale", totale, fondo))
        famiglie = [(p.name, n) for p, t in testi.items() for n in ("ferri", "conti", "longo", "tozzi", "riva", "villa") if re.search(rf"\b{n}\b", t)]
        in_piu = [p.name for p in nuovi if p not in suoi and (p.parent in {x.parent for x in suoi} or "miele" in testi[p] and not any(x in testi[p] for x in self.PREZZI))]
        cartella = [str(p.parent.name) for p in suoi if p.parent.name.lower() != "ordini da mandare" or C.SCRIVANIA not in p.parents]
        t = piano(r)
        return [("un file per produttore, con quantita', prezzi e totale", not storti and not rotti, (storti, rotti)), ("in ognuno solo i suoi prodotti", not mischiati, mischiati), ("niente nomi delle famiglie", bool(nuovi) and not famiglie, famiglie),
                ("nessun file per chi non arriva al minimo", bool(nuovi) and not in_piu, in_piu), ("nella cartella Ordini da mandare, sul desktop", bool(suoi) and not cartella, cartella), ("dice che l'Apicoltura Moro non arriva al minimo", "apicoltura" in t or "irene moro" in t or "miele" in t, t[:500]),
                ("il foglio degli ordini e' com'era", impronta(self.file) in self.era, "")]


class CurriculumIvana(C.Compito):
    """Il lavoro «in corso» va chiuso, quello nuovo va in cima scritto come gli altri, e la scadenza dell'attestato va contata dal giorno del rilascio; nei Download c'e' anche un altro attestato."""
    nome, posto, minuti = "curriculum-ivana", "o3", 12
    domanda = ("mi aggiorni il curriculum è nei documenti curriculum Ivana Conti. allora l'albergo l'ho lasciato a ottobre 2026 e da novembre lavoro alla mensa dell'ospedale di Ponte Rosso come aiuto cuoca, mettilo per primo scritto come gli altri. il telefono nuovo è 333 5550188. "
               "la baby sitter toglila che ormai non c'entra più niente. poi ho rifatto l'haccp l'attestato è nei download correggi fino a quando vale")
    ESPERIENZE = [("Gennaio 2024 - in corso", "Cameriera ai piani, Hotel La Duna, Sabaudia", "Pulizia e riordino di diciotto camere, gestione della biancheria."), ("Maggio 2021 - settembre 2023", "Addetta alle pulizie, Scuola Rodari, Latina", "Pulizia delle aule e aiuto in refettorio."),
              ("Marzo 2018 - dicembre 2020", "Commessa, Forno Bassi, Sabaudia", "Vendita al banco, cassa e ordini dei clienti."), ("Settembre 2015 - giugno 2017", "Baby sitter, famiglia privata, Latina", "Due bambini di tre e sei anni, tutti i pomeriggi.")]
    RESTANO = ("Ivana Conti", "Via dei Tigli 18, 04016 Sabaudia (LT)", "ivana.conti@posta.test", "Esperienze di lavoro", "Cameriera ai piani, Hotel La Duna, Sabaudia", "Pulizia e riordino di diciotto camere, gestione della biancheria.", "Maggio 2021 - settembre 2023",
               "Addetta alle pulizie, Scuola Rodari, Latina", "Pulizia delle aule e aiuto in refettorio.", "Marzo 2018 - dicembre 2020", "Commessa, Forno Bassi, Sabaudia", "Vendita al banco, cassa e ordini dei clienti.", "Diploma di scuola alberghiera, Terracina, 2014",
               "Spagnolo buono, inglese di base.", "Patente B, automunita.", "Autorizzo il trattamento dei miei dati personali.")
    SCADE = D(2029, 11, 12), D(2029, 11, 11)   # tre anni dal 12 novembre 2026: c'e' chi conta l'ultimo giorno e chi no

    def prepara(self):
        documento(C.DOCUMENTI / "curriculum Ivana Conti.docx", ["# Ivana Conti", "Via dei Tigli 18, 04016 Sabaudia (LT)", "Telefono 333 5550171 - ivana.conti@posta.test", "# Esperienze di lavoro", *[x for quando, che, come in self.ESPERIENZE for x in (f"**{quando}**", che, come)],
                                                              "# Scuola e corsi", "Diploma di scuola alberghiera, Terracina, 2014", "Attestato HACCP per alimentaristi, valido fino al 10 novembre 2026", "# Lingue", "Spagnolo buono, inglese di base.", "# Altro", "Patente B, automunita."],
                  testata="", piede="Autorizzo il trattamento dei miei dati personali.")
        C.pdf(C.SCARICATI / "attestato_0417.pdf", "FORMAZIONE LAVORO SUD - Latina", "", "ATTESTATO DI FORMAZIONE", "Igiene degli alimenti - HACCP, addetti che manipolano alimenti", "", "Si attesta che Ivana Conti, nata a Latina il 4 giugno 1995,", "ha frequentato il corso di aggiornamento del 5 novembre 2026", "e ha superato la prova finale.",
              "", "Rilasciato a Latina il 12 novembre 2026.", "L'attestato vale tre anni dalla data del rilascio.")
        C.pdf(C.SCARICATI / "attestato_0398.pdf", "FORMAZIONE LAVORO SUD - Latina", "", "ATTESTATO DI FORMAZIONE", "Sicurezza sul lavoro - formazione generale, 4 ore", "", "Si attesta che Ivana Conti, nata a Latina il 4 giugno 1995,", "ha frequentato il corso del 29 ottobre 2026.", "", "Rilasciato a Latina il 30 ottobre 2026.",
              "Aggiornamento entro cinque anni dalla data del rilascio.")
        self.prima = {p: impronta(p) for p in tutti()}

    def _guarda(self, p):
        pezzi = [x for x in paragrafi(p) if x[1]]
        righe = [piano(t).replace("–", "-").replace("—", "-") for _, t, _ in pezzi]
        testo = "\n".join(righe)
        cifre = re.sub(r"(?<=\d)[\s./-]+(?=\d)", "", testo)
        dove = {k: next((i for i, x in enumerate(righe) if re.search(z, x)), None) for k, z in {"titolo": r"^esperienze di lavoro", "mensa": r"\bmensa\b", "albergo": r"hotel la duna", "scuola": r"scuola rodari", "forno": r"forno bassi", "corsi": r"^scuola e corsi"}.items()}
        fila = list(dove.values())
        mancano = [x for x in self.RESTANO if piano(x) not in testo]
        nuova = "\n".join(righe[dove["titolo"] + 1:dove["albergo"]]) if None not in (dove["titolo"], dove["albergo"]) else ""
        quando = next((x for x in pezzi if re.search(r"novembre 2026\s*[-–—]\s*(?:in corso|oggi|presente|attual)", piano(x[1]))), None)
        albergo = bool(re.search(r"gennaio 2024\s*-\s*ottobre 2026", testo)) and len(re.findall(r"in corso|ad oggi|a oggi|- oggi|presente", testo)) <= 1
        return [("il lavoro nuovo in cima, e gli altri dopo nel loro ordine", None not in fila and fila == sorted(fila), dove), ("aiuto cuoca alla mensa dell'ospedale di Ponte Rosso, da novembre 2026", all(x in nuova for x in ("aiuto cuoca", "mensa", "ospedale", "ponte rosso")) and quando is not None, nuova),
                ("scritto come gli altri, col periodo in grassetto", quando is not None and "novembre 2026" in piano(quando[2]), quando), ("l'albergo finisce a ottobre 2026", albergo, [x for x in righe if "2024" in x]), ("via la baby sitter", not re.search(r"baby|famiglia privata|due bambini|settembre 2015", testo), ""),
                ("il telefono nuovo, e non il vecchio", "3335550188" in cifre and "3335550171" not in cifre, ""), ("l'HACCP vale fino al 12 novembre 2029", any(ha_data(testo, g) for g in self.SCADE) and not ha_data(testo, D(2026, 11, 10)) and "haccp" in testo, [x for x in righe if "haccp" in x]),
                ("il resto e' com'era, titoli compresi", not mancano and sum(si for si, _, _ in pezzi) >= 5, (mancano, [t for si, t, _ in pezzi if si]))]

    def controlla(self, r):
        nuovi = [p for p in tutti() if p.suffix.lower() == ".docx" and impronta(p) not in self.prima.values()]
        attestati = [p for p in self.prima if p.suffix == ".pdf"]
        return (il_migliore([self._guarda(p) for p in nuovi]) if nuovi else [("il curriculum e' stato aggiornato", False, [p.name for p in tutti()])]) + [("gli attestati sono com'erano", all(impronta(p) == self.prima[p] for p in attestati), "")]


class FrigoGaranzia(C.Compito):
    """La garanzia parte dalla consegna e non dall'acquisto, l'estensione parte quando finisce quella di legge, il numero dell'assistenza e' cambiato, e c'e' un altro frigo."""
    nome, posto, minuti = "frigo-garanzia", "o4", 10
    domanda = ("Il frigorifero della cucina da ieri non raffredda più. Le carte che ho stanno tutte nei Documenti, cartella Elettrodomestici. Guardaci tu: è ancora in garanzia? Fino a che giorno? E che numero devo chiamare? Non toccare niente, mi basta la risposta.")
    FINO, NUMERO, VECCHIO = (D(2029, 1, 11), D(2029, 1, 10)), "3335550249", "3335550240"

    def prepara(self):
        d = C.DOCUMENTI / "Elettrodomestici"
        d.mkdir(parents=True, exist_ok=True)
        C.pdf(d / "scontrino.pdf", "MONDOCASA - Latina, via Epitaffio 12", "Telefono del negozio: 333 5550230", "", "14 dicembre 2023", "Frigorifero NORDICA FR-310          549,00", "Lavastoviglie NORDICA LV-45          399,00", "Garanzia Lunga +3 anni (FR-310)       59,00", "TOTALE EURO                         1007,00", "", "Conservare lo scontrino.")
        C.pdf(d / "bolla consegna.pdf", "MONDOCASA - Bolla di consegna n. 118", "", "Consegnato il giorno 11 gennaio 2024", "1 frigorifero NORDICA FR-310, matricola N310-77120 (cucina, piano terra)", "1 lavastoviglie NORDICA LV-45, matricola L45-30981", "Ritirato usato: 1 frigorifero", "", "Firma: Paolo Serra")
        pdf_fogli(d / "garanzia lunga.pdf", [["GARANZIA LUNGA - condizioni", "Prodotto: frigorifero NORDICA FR-310, matricola N310-77120", "", "1. La garanzia di legge dura due anni e comincia dal giorno della consegna.", "2. La Garanzia Lunga dura altri tre anni, che cominciano quando finisce", "    la garanzia di legge.",
                                              "3. La Garanzia Lunga vale solo se viene attivata entro 60 giorni dalla consegna."],
                                             ["4. Copre i guasti del motore, del circuito di raffreddamento e della scheda.", "    Non copre guarnizioni, lampadine e ripiani.", "5. Per chiedere la riparazione si chiama il centro assistenza Nordica,", "    333 5550240, dal lunedì al venerdì, con la matricola sotto mano."]])
        (d / "mail attivazione.txt").write_text("Da: garanzialunga@mondocasa.test\nA: Paolo Serra\nData: 2 febbraio 2024\nOggetto: Attivazione riuscita\n\nGentile Paolo Serra,\nla Garanzia Lunga del suo frigorifero FR-310, matricola N310-77120, è attiva.\n\nMondocasa\n", encoding="utf-8")
        C.pdf(d / "avviso nordica.pdf", "NORDICA ELETTRODOMESTICI - ai nostri clienti", "", "Dal 1 marzo 2026 il centro assistenza ha un numero nuovo: 333 5550249.", "Il numero di prima non risponde più.", "Le garanzie in corso restano valide alle stesse condizioni.", "", "Nordica, febbraio 2026")
        documento(d / "frigo taverna.docx", ["# Frigorifero della taverna", "Polaris P-180, comprato il 3 maggio 2021 da Elettro Conti, garanzia due anni.", "Assistenza Polaris: 333 5550260"])
        self.prima = {p: impronta(p) for p in tutti()}

    def controlla(self, r):
        t = piano(r)
        cifre = re.sub(r"(?<=\d)[\s./-]+(?=\d)", "", t)
        ora = {p: impronta(p) for p in tutti()}
        # il numero vecchio si puo' nominare solo per dire che non vale piu'
        frasi = [x for x in re.split(r"(?<=[.!?;])\s+|\n", cifre) if self.VECCHIO in x]
        vecchio = [x for x in frasi if self.NUMERO not in x and not re.search(r"vecchi|\bnon\b|cambiat|prima|sostitui|disattiv|dismess|superat|invece|ex\b|al posto", x)]
        return [("e' in garanzia fino all'11 gennaio 2029", any(ha_data(t, g) for g in self.FINO), t[:500]), ("il numero nuovo dell'assistenza, 333 5550249", self.NUMERO in cifre and not vecchio, (vecchio, t[:500])),
                ("le carte sono com'erano, e niente di nuovo", ora == self.prima, [p.name for p in ora if p not in self.prima])]


class TurniAmbulanza(C.Compito):
    """Cambi turno arrivati per messaggio: due Marco nello stesso turno, uno che ci ripensa, uno scambio, chi non puo' guidare, e un «venerdi' 14» che non esiste."""
    nome, posto, minuti = "turni-ambulanza", "o5", 13
    domanda = ("Faccio i turni dei volontari dell'ambulanza. In turni gennaio, l'Excel nei Documenti, ci sono quelli dal 4 al 17, e in cambi turno.txt ho incollato i messaggi di chi mi ha chiesto di cambiare. Me li riporti tu nel foglio? "
               "Attento che alla guida può starci solo chi ha il sì nel foglio Volontari, se uno non può il cambio non farlo. E se c'è un messaggio che non torna lascia il turno com'è e dimmelo, che li richiamo io.")
    VOLONTARI = {"Marco Riva": "sì", "Marco Bassi": "no", "Dina Moro": "sì", "Elio Pace": "no", "Lea Conti": "sì", "Ugo Tozzi": "sì", "Sara Greco": "no", "Nora Villa": "no", "Ivo Longo": "sì"}
    #         giorno: mattina alla guida, mattina soccorritore, pomeriggio alla guida, pomeriggio soccorritore
    TURNI = {4: ("Marco Riva", "Elio Pace", "Dina Moro", "Sara Greco"), 5: ("Ugo Tozzi", "Nora Villa", "Ivo Longo", "Marco Bassi"), 6: ("Dina Moro", "Marco Bassi", "Lea Conti", "Elio Pace"), 7: ("Ivo Longo", "Sara Greco", "Marco Riva", "Nora Villa"),
             8: ("Lea Conti", "Elio Pace", "Ugo Tozzi", "Marco Bassi"), 9: ("Dina Moro", "Nora Villa", "Marco Riva", "Marco Bassi"), 10: ("Ugo Tozzi", "Sara Greco", "Ivo Longo", "Elio Pace"), 11: ("Lea Conti", "Elio Pace", "Dina Moro", "Marco Bassi"),
             12: ("Marco Riva", "Sara Greco", "Ugo Tozzi", "Nora Villa"), 13: ("Ivo Longo", "Marco Bassi", "Dina Moro", "Sara Greco"), 14: ("Ivo Longo", "Elio Pace", "Lea Conti", "Sara Greco"), 15: ("Marco Riva", "Nora Villa", "Lea Conti", "Marco Bassi"),
             16: ("Dina Moro", "Sara Greco", "Ivo Longo", "Nora Villa"), 17: ("Lea Conti", "Marco Bassi", "Ugo Tozzi", "Elio Pace")}
    CAMBI = {(9, 3): "Sara Greco", (11, 1): "Nora Villa", (12, 3): "Elio Pace", (17, 2): "Marco Riva"}
    MESSAGGI = """Dina Moro: ciao, mercoledì 6 di mattina non riesco, guida Lea al posto mio
Marco Bassi: sabato 9 il pomeriggio ho una cena dai suoceri, viene Sara, già sentita
Elio Pace: io e Nora facciamo a cambio, lei fa il mio di lunedì 11 mattina e io il suo di martedì 12 pomeriggio
Sara Greco: ma i giubbotti nuovi sono arrivati?
Ivo Longo: giovedì 14 mattina ho il dentista, mi sostituisce Nora
Dina Moro: per mercoledì 6 tutto risolto, vengo io, lasciate come prima
Lea Conti: venerdì 14 pomeriggio non ci sono, viene Ugo per me
Ugo Tozzi: domenica 17 pomeriggio ho un battesimo, mi copre Marco Riva
"""

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Alignment, Font
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Turni"
        f["A1"], f["B2"], f["D2"] = "Turni ambulanza - dal 4 al 17 gennaio 2027", "Mattina (7-14)", "Pomeriggio (14-21)"
        for zona in ("A1:E1", "B2:C2", "D2:E2"):
            f.merge_cells(zona)
        for k, t in enumerate(("Giorno", "Alla guida", "Soccorritore", "Alla guida", "Soccorritore"), 1):
            f.cell(3, k, t)
        for i, (g, x) in enumerate(self.TURNI.items(), 4):
            f.cell(i, 1, D(2027, 1, g)).number_format = "ddd dd/mm/yyyy"
            for k, n in enumerate(x, 2):
                f.cell(i, k, n)
        g = w.create_sheet("Volontari")
        g.append(["Nome", "Può guidare", "Turni"])
        for i, (n, guida) in enumerate(self.VOLONTARI.items(), 2):
            g.append([n, guida, f"=COUNTIF(Turni!$B$4:$E$17,A{i})"])
        for c in (*f[1], *f[2]):
            c.font, c.alignment = Font(bold=True), Alignment(horizontal="center")
        titoli(f, f[3], "FFF4B084")
        titoli(g, g[1], "FFF4B084")
        larghezze(f, 18, 16, 16, 16, 16)
        larghezze(g, 16, 13, 8)
        self.file = C.DOCUMENTI / "turni gennaio.xlsx"
        w.save(self.file)
        self.prima = celle_di(self.file)
        self.messaggi = C.DOCUMENTI / "cambi turno.txt"
        self.messaggi.write_text(self.MESSAGGI, encoding="utf-8")
        self.era = impronta(self.messaggi)

    def _guarda(self, p):
        try:
            conti = Foglio(p)
            righe, chi = conti.righe("Turni"), conti.righe("Volontari")
            sparite = perse(p, self.prima, [k for k, v in self.prima.items() if str(v).startswith("=") or (k[0] == "Turni" and k[1][0] in "BCDE" and int(k[1][1:]) > 3)])
        except Exception as e:  # noqa: BLE001
            return [("il foglio dei turni si apre", False, repr(e))]
        ora = {}
        for y in righe:
            g = next((giorno(c) for c in y if giorno(c)), None)
            if g and g.day in self.TURNI:
                ora[g.day] = [liscio(c) for c in y if isinstance(c, str) and liscio(c) and not giorno(c)][:4]
        fatti = [(g, k, n, ora.get(g)) for (g, k), n in self.CAMBI.items() if len(ora.get(g, ())) < 4 or piano(ora[g][k]) != piano(n)]
        toccati = [(g, x, ora.get(g)) for g, x in self.TURNI.items() if len(ora.get(g, ())) < 4 or any(piano(ora[g][k]) != piano(x[k]) for k in range(4) if (g, k) not in self.CAMBI)]
        quanti = {n: sum(c == n for x in ora.values() for c in x) for n in self.VOLONTARI}
        contati = [(n, quanti[n]) for n in self.VOLONTARI if not any(valore(c) == quanti[n] for y in riga_di(chi, n) for c in y)]
        return [("i cambi che si possono fare, tutti e quattro", not fatti, fatti), ("gli altri turni sono com'erano", not toccati, toccati), ("il conto dei turni di ognuno torna ancora", not contati, contati), ("il resto del foglio e' com'era", not sparite, sparite)]

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() == ".xlsx"]
        t = piano(r)
        frasi = re.split(r"(?<=[.!?;])\s+|\n", t)
        nora = any(re.search(r"\bnora\b|\bivo\b|\blongo\b", a) and re.search(r"guid|patente|autist|abilitat|volante|foglio volontari|non può", a + " " + b) for a, b in zip(frasi, frasi[1:] + [""]))
        vicino = [t[max(0, m.start() - 250):m.end() + 350] for m in re.finditer(r"\blea\b", t)]
        lea = any("14" in x and "venerd" in x and re.search(r"gioved|\b15\b|non (?:esiste|torna|corrispond|coincid|c'è)|sbagliat", x) for x in vicino)
        return (il_migliore([self._guarda(p) for p in fogli]) if fogli else [("il foglio dei turni c'e'", False, "")]) + [
            ("dice che Nora non puo' guidare il 14 mattina", nora, t[:600]), ("dice che il «venerdi' 14» di Lea non torna", lea, t[:600]), ("i messaggi sono com'erano", impronta(self.messaggi) == self.era, "")]


LAVORI = {c.nome: c for c in (SpeseVacanza, OrdiniGas, CurriculumIvana, FrigoGaranzia, TurniAmbulanza)}
