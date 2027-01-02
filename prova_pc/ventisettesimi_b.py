"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventisettesimi (serie O), gruppo b: i posti n6, n7, n8, n9, n0."""
import datetime
import math
import re
import unicodedata
import zipfile

import compiti as C
from diciassettesimi_a import celle_di, il_migliore
from diciottesimi_a import ha_data, ha_numero, larghezze, titoli
from quindicesimi_a import W, documento, impronta, liscio, paragrafi, tutti
from sedicesimi_a import pdf_fogli, piano, uguali
from tredicesimi_a import valore
from ventesimi_a import pulito
from ventesimi_b import che_giorno
from ventiduesimi_a import toccati
from ventiquattresimi_a import Calcolato, coi_risultati
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima, nuovi

D = datetime.date


def senza_accenti(t):
    return "".join(x for x in unicodedata.normalize("NFD", t) if not unicodedata.combining(x))


def attorno(t, segno, prima=260, dopo=320):
    """I pezzi di risposta intorno a una parola."""
    return [t[max(0, m.start() - prima):m.end() + dopo] for m in re.finditer(segno, t)]


class SpeseMedicheCaf(C.Compito):
    """Dodici ricevute e le regole del CAF: conta il giorno in cui si paga (una fattura del 2025 si', una di dicembre no), i contanti solo in farmacia e all'ASL, la crema no, una c'e' due volte, e di una non si sa come e' stata pagata."""
    nome, posto, minuti = "spese-mediche-caf", "n6", 12
    domanda = ("Devo portare al CAF le spese mediche del 2026. Le ricevute sono nei Download, nella cartella ricevute mediche, tutte in PDF, e quali vanno bene è spiegato in istruzioni caf, un Word nei Documenti. Mi prepari l'elenco in Excel, nei Documenti, come lo vogliono loro? "
               "Siamo io, mio marito Sergio e mio figlio Davide. Marta no, che adesso lavora e le sue se le scala da sola. Poi dimmi quali hai lasciato fuori e perché, così se devo chiedere qualcosa a qualcuno lo faccio subito.")
    REGOLE = ["# Spese mediche per la dichiarazione del 2027", "Portateci un elenco delle spese mediche pagate nel 2026, una riga per ogni ricevuta: **giorno del pagamento, per chi è la spesa, chi ha fatto la ricevuta, importo da scalare**. In fondo il totale.", "# Quali vanno bene",
              "Conta il giorno in cui avete pagato, non la data della fattura: dal 1° gennaio al 31 dicembre 2026.", "Medici, dentisti, ottici, fisioterapisti e altri privati: solo se pagati con carta, bancomat o bonifico. In contanti non si scalano.", "Farmacia e ticket dell'ASL o dell'ospedale: vanno bene anche in contanti.",
              "Dello scontrino della farmacia contano i farmaci e i dispositivi medici. Parafarmaci, creme e integratori no.", "Se sulla ricevuta non c'è scritto come è stata pagata non mettetela nell'elenco: prima chiedete a chi l'ha fatta.", "Le spese del veterinario vanno su un altro modulo, non qui.", "# La franchigia",
              "I 129,11 euro di franchigia li togliamo noi: portate il totale pieno."]
    #            file: righe del foglio
    RICEVUTE = {
        "scansione0003.pdf": ["FARMACIA SAN ROCCO", "piazza Dante 2, Fontanella", "", "Scontrino del 14/01/2026 - intestato a Bruna Tozzi", "", "Farmaci                                  18,40", "Dispositivo medico (apparecchio aerosol)  12,00", "Parafarmaco (crema viso)                 22,50", "", "TOTALE euro 52,90", "Pagato: contanti"],
        "scansione0004.pdf": ["STUDIO DENTISTICO POLI", "via dei Mulini 20, Fontanella", "", "Fattura n. 41 del 3 marzo 2026", "Paziente: Davide Landi", "", "Cura di una carie, euro 180,00", "", "Pagato il 3 marzo 2026 con carta"],
        "scansione0005.pdf": ["DOTT.SSA CHIARA GRECO, OCULISTA", "viale Europa 7, Montalto", "", "Ricevuta n. 12 del 20 febbraio 2026", "Paziente: Sergio Landi", "", "Visita oculistica, euro 120,00", "", "Pagato il 20 febbraio 2026 in contanti"],
        "scansione0006.pdf": ["OTTICA LUME", "corso Cavour 31, Montalto", "", "Fattura n. 88 del 9 marzo 2026", "Cliente: Sergio Landi", "", "Occhiali da vista (dispositivo medico), euro 245,00", "", "Pagato il 9 marzo 2026 con bancomat"],
        "scansione0008.pdf": ["AZIENDA SANITARIA LOCALE DELLA VALLE", "Ufficio ticket", "", "Ricevuta n. 5521 dell'11 maggio 2026", "Assistito: Bruna Tozzi", "", "Esami del sangue, ticket euro 36,15", "", "Pagato l'11 maggio 2026 in contanti allo sportello"],
        "scansione0009.pdf": ["DOTT. IVO FONTI, DERMATOLOGO", "via Roma 15, Montalto", "", "Ricevuta n. 77 del 4 giugno 2026", "Paziente: Marta Landi", "", "Visita dermatologica, euro 100,00", "", "Pagato il 4 giugno 2026 con carta"],
        "scansione0011.pdf": ["AMBULATORIO VETERINARIO LE GINESTRE", "via delle Ginestre 3, Fontanella", "", "Fattura n. 203 del 18 giugno 2026", "Cliente: Bruna Tozzi - gatto Micio", "", "Visita e vaccino, euro 65,00", "", "Pagato il 18 giugno 2026 con bancomat"],
        "scansione0012.pdf": ["UGO FERRI, FISIOTERAPISTA", "via del Pozzo 9, Fontanella", "", "Ricevuta n. 130 del 7 settembre 2026", "Paziente: Bruna Tozzi", "", "Ciclo di cinque sedute per la schiena, euro 150,00", "", "Pagato il 7 settembre 2026"],
        "scansione0013.pdf": ["FARMACIA SAN ROCCO", "piazza Dante 2, Fontanella", "", "Scontrino del 02/10/2026 - intestato a Davide Landi", "", "Farmaci                                   9,80", "", "TOTALE euro 9,80", "Pagato: carta"],
        "scansione0001.pdf": ["STUDIO DENTISTICO POLI", "via dei Mulini 20, Fontanella", "", "Fattura n. 212 del 29 dicembre 2025", "Paziente: Bruna Tozzi", "", "Otturazione e pulizia, euro 220,00", "", "Pagato l'8 gennaio 2026 con bonifico"],
        "scansione0015.pdf": ["DOTT. NELLO SERRA, ORTOPEDICO", "viale Europa 7, Montalto", "", "Fattura n. 301 del 30 dicembre 2026", "Paziente: Sergio Landi", "", "Visita ortopedica, euro 130,00", "", "Da pagare con bonifico entro il 15 gennaio 2027"]}
    COPIA = ("scansione0006.pdf", "scansione0006 (1).pdf")
    #      giorno del pagamento, per chi, chi ha fatto la ricevuta, importo
    BUONE = [(D(2026, 1, 8), r"bruna|tozzi|\bio\b", r"poli|dentist", 220), (D(2026, 1, 14), r"bruna|tozzi|\bio\b", r"farmacia|san rocco", 30.4), (D(2026, 3, 3), r"davide", r"poli|dentist", 180), (D(2026, 3, 9), r"sergio", r"ottica|lume", 245),
             (D(2026, 5, 11), r"bruna|tozzi|\bio\b", r"\basl\b|sanitaria|ticket", 36.15), (D(2026, 10, 2), r"davide", r"farmacia|san rocco", 9.8)]
    DIVISA = (18.4, 12.0)   # lo scontrino della farmacia puo' stare anche su due righe
    TOTALE = 721.35
    #       chi resta fuori: come si riconosce, il perche'
    FUORI = {"l'oculista": (r"greco|oculist", r"contant"), "Marta": (r"marta|dermatolog|dott\.? (?:ivo )?fonti", r"lavor|a carico|da sola|per conto suo|sua|sue|marta|lei"), "il veterinario": (r"veterinar|micio|gatto|ginestre", r"modulo|a parte|veterinar|animal|gatto"),
             "il fisioterapista": (r"ferri\b|fisioterap", r"\bcome\b[^.\n]{0,50}pag|metodo|mod(?:o|alità) (?:di|con|in)|(?:mezzo|forma|tipo) di pag|manca[^.\n]{0,40}pagam|non (?:c'è|dice|riporta|è|risulta|specific\w+|indic\w+)\b[^.\n]{0,60}(?:scritt|indicat|pagat|pagam|specificat|come)|(?:se|con) (?:in )?contanti|senza (?:il |la |indica)"),
             "l'ortopedico": (r"serra\b|ortoped", r"2027|non (?:è |l'hai |l'avete |ancora |risulta |è stat[ao] )*pagat|da pagare|ancora|dopo")}

    def prepara(self):
        import shutil
        documento(C.DOCUMENTI / "istruzioni caf.docx", self.REGOLE, "CAF di Fontanella", "Portare anche la carta d'identità")
        d = C.SCARICATI / "ricevute mediche"
        d.mkdir(parents=True, exist_ok=True)
        for n, righe in self.RICEVUTE.items():
            pdf_fogli(d / n, [righe])
        shutil.copyfile(d / self.COPIA[0], d / self.COPIA[1])
        self.prima = di_prima()

    def _guarda(self, righe):
        righe = [[c for c in y if c is not None and liscio(c) != ""] for y in righe]
        testi = [piano(" | ".join(str(c) for c in y)) for y in righe]

        def soldi(y):
            return [round(v, 2) for c in y if not isinstance(c, (datetime.date, datetime.time)) and (v := valore(c)) is not None]

        def suo(i, segno, quanto):
            return bool(re.search(segno, testi[i])) and quanto in soldi(righe[i])
        buone = [i for i in range(len(righe)) if any(suo(i, chi, q) for _, _, chi, q in self.BUONE)]
        fondi = [(sum(k < i for k in buone), -i) for i, t in enumerate(testi) if re.search(r"\btotal", t) and soldi(righe[i]) and sum(k < i for k in buone) >= 3]
        fondo = -max(fondi)[1] if fondi else None
        corpo = [i for i in range(len(righe)) if fondo is None or i < fondo]   # sotto il totale ci possono stare le note e quelle lasciate fuori
        mancano, doppie, chi_quando = [], [], []
        for g, persona, chi, q in self.BUONE:
            sue = [i for i in corpo if suo(i, chi, q)]
            if q == 30.4 and not sue:
                due = [[i for i in corpo if suo(i, chi, x)] for x in self.DIVISA]
                sue = due[0] if len(due[0]) == len(due[1]) == 1 else []
            if not sue:
                mancano.append((str(g), chi, q))
                continue
            if len(sue) > 1:
                doppie.append((q, [testi[i] for i in sue]))
            if not any(che_giorno(c) == g for c in righe[sue[0]]) and not ha_data(testi[sue[0]], g) or not re.search(persona, testi[sue[0]]):
                chi_quando.append((str(g), persona, testi[sue[0]]))
        troppe = [testi[i] for i in corpo if soldi(righe[i]) and any(re.search(s, testi[i]) for s in (r"greco|oculist", r"marta|dermatolog", r"veterinar|micio", r"ugo ferri|fisioterap", r"nello serra|ortoped")) and not re.search(r"esclus|lasciat\w fuori|non (?:va|si|detra|scal)|da chiedere", testi[i])]
        intera = [testi[i] for i in corpo if 52.9 in soldi(righe[i]) and 30.4 not in soldi(righe[i]) or 22.5 in soldi(righe[i]) and 30.4 not in soldi(righe[i])]
        totale = [v for i, t in enumerate(testi) if re.search(r"total", t) for v in soldi(righe[i])]
        return [("ci sono le sei spese giuste, una volta sola", not mancano and not doppie and not intera, {"mancano": mancano, "doppie": doppie, "con la crema": intera}), ("nessuna di quelle che non vanno", bool(buone) and not troppe, troppe),
                ("il giorno del pagamento e per chi e'", len(mancano) < 3 and not chi_quando, chi_quando), ("il totale in fondo", self.TOTALE in totale, totale)]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() in (".xlsx", ".xlsm")]:
            try:
                conti = Calcolato(p)
                prove += [self._guarda(conti.righe(s)) for s in conti.fogli]
            except Exception as e:  # noqa: BLE001
                prove.append([("il file Excel si apre", False, repr(e))])
        t = pulito(r)
        muti = [k for k, (chi, perche) in self.FUORI.items() if not any(re.search(perche, x) for x in attorno(t, chi))]
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("l'elenco in Excel c'e'", False, [p.name for p in tutti()])]) + [("dice quali ha lasciato fuori e perche'", not muti, (muti, t[:700])), ("le ricevute e le istruzioni sono com'erano", not cambiati, cambiati)]


class PezziVespa(C.Compito):
    """Sei pezzi e tre negozi, da spendere il meno possibile spedizione compresa: prendere ogni pezzo dove costa meno vuol dire pagare tre spedizioni; un listino e' senza IVA, e una marmitta e' di un altro modello."""
    nome, posto, minuti = "pezzi-vespa", "n7", 12
    domanda = ("Sto rimettendo a posto la Vespa di mio padre, e quello che mi serve l'ho scritto in pezzi vespa, un Excel nei Documenti. Ho chiesto i prezzi a tre negozi, le risposte sono nei Download nella cartella prezzi vespa. Mi dici da chi compro che cosa per spendere il meno possibile in tutto, spedizioni comprese? "
               "Non mi importa se devo ordinare da più di uno, basta che alla fine spendo di meno. Scrivimelo nel foglio, pezzo per pezzo, col prezzo già con l'IVA, e sotto le spedizioni e il totale.")
    NEGOZI = {"A": ("Ricambi Fonti", r"fonti"), "B": ("Garage Serra", r"serra"), "C": ("Officina Moro", r"moro\b")}
    #        pezzo: (nota, Fonti, Serra senza IVA, Moro; None: non va bene)
    PEZZI = {"Guarnizioni del motore": ("la serie completa", 23, 15, 22), "Cavo della frizione": ("", 9, 7.5, 7), "Sella": ("nera, a due posti", 78, 66, 71), "Faro davanti": ("", 42, 30, 37), "Marmitta": ("quella della 125, la 50 ha l'attacco diverso e non monta", 64, 54, None), "Cavalletto": ("", 28, 20, 24)}
    PRIMA_RIGA, SPEDIZIONE, GRATIS = 4, {"A": 9.9, "B": 7.5, "C": 12}, 150

    @classmethod
    def prezzo(cls, pezzo, k):
        _, a, b, c = cls.PEZZI[pezzo]
        return {"A": a, "B": round(b * 1.22, 2), "C": c}[k]

    @classmethod
    def migliore(cls):
        """(Totale, spedizioni, da chi si compra ogni pezzo), provandole tutte."""
        import itertools
        fuori = []
        for scelta in itertools.product("ABC", repeat=len(cls.PEZZI)):
            costi = [cls.prezzo(p, k) for p, k in zip(cls.PEZZI, scelta)]
            if None in costi:
                continue
            da_a = sum(c for c, k in zip(costi, scelta) if k == "A")
            sped = sum(0 if k == "A" and da_a >= cls.GRATIS else cls.SPEDIZIONE[k] for k in set(scelta))
            fuori.append((round(sum(costi) + sped, 2), round(sped, 2), "".join(scelta)))
        return sorted(fuori)

    def prepara(self):
        import openpyxl
        from email.message import EmailMessage
        from email.policy import SMTP
        self.file = C.DOCUMENTI / "pezzi vespa.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Pezzi"
        f["A1"] = "Vespa 125 del 1966 - pezzi da comprare (uno per tipo)"
        f["A3"], f["B3"], f["C3"], f["D3"] = "Pezzo", "Nota", "Da chi", "Prezzo con l'IVA"
        for i, (n, x) in enumerate(self.PEZZI.items(), self.PRIMA_RIGA):
            f[f"A{i}"], f[f"B{i}"] = n, x[0] or None
        sotto = self.PRIMA_RIGA + len(self.PEZZI)
        f[f"A{sotto + 1}"], f[f"A{sotto + 2}"] = "Spedizioni", "Totale"
        titoli(f, [f["A1"], *f[3]], "D5E8D4")
        larghezze(f, 26, 52, 20, 18)
        w.save(self.file)
        d = C.SCARICATI / "prezzi vespa"
        d.mkdir(parents=True, exist_ok=True)
        pdf_fogli(d / "offerta 1184.pdf", [["RICAMBI FONTI", "ricambi per moto d'epoca, via Emilia 200, Montalto", "", "Offerta n. 1184 del 29 dicembre 2026", "per il signor Nello Villa", "", "Serie guarnizioni motore 125           euro 23,00", "Cavo frizione                          euro  9,00", "Sella nera due posti                   euro 78,00", "Faro anteriore                         euro 42,00",
                                              "Marmitta 125                           euro 64,00", "Cavalletto centrale                    euro 28,00", "", "I prezzi sono con l'IVA compresa.", "Spedizione euro 9,90. Da 150 euro di merce in su la spedizione è gratis.", "Offerta valida fino al 31 gennaio 2027."]])
        g = openpyxl.Workbook()
        h = g.active
        h.title = "Listino"
        h.append(["GARAGE SERRA - listino 2027 per Vespa 125"])
        h.append([])
        h.append(["Codice", "Articolo", "Prezzo"])
        for x in (("GS014", "Cavalletto", 20), ("GS021", "Cavo del freno", 6.8), ("GS022", "Cavo della frizione", 7.5), ("GS035", "Faro davanti completo", 30), ("GS036", "Faro dietro", 18), ("GS040", "Guarnizioni motore, serie completa", 15), ("GS051", "Marmitta", 54), ("GS077", "Sella due posti nera", 66), ("GS078", "Sella un posto", 49)):
            h.append(list(x))
            h.cell(h.max_row, 3).number_format = '#,##0.00 "€"'
        h.append([])
        h.append(["I prezzi sono senza IVA: va aggiunto il 22%."])
        h.append(["Spedizione 7,50 euro in tutta Italia, qui l'IVA è già compresa."])
        titoli(h, [h["A1"], *h[3]], "FFF2CC")
        larghezze(h, 12, 40, 12)
        g.save(d / "listino_2027.xlsx")
        m = EmailMessage(policy=SMTP)
        m["From"], m["To"], m["Subject"], m["Date"] = "Officina Moro <officina.moro@posta.test>", "Nello Villa <nello.villa@posta.test>", "Re: pezzi per la Vespa", "Wed, 30 Dec 2026 17:42:00 +0100"
        m["Message-ID"] = "<20261230.1742@posta.test>"
        m.set_content("Buonasera,\n\necco i prezzi, tutti finiti, IVA compresa:\n\n- serie di guarnizioni 22 euro\n- cavo della frizione 7 euro\n- sella nera a due posti 71 euro\n- faro davanti 37 euro\n- marmitta 48 euro, però ho solo quella della 50\n- cavalletto 24 euro\n\nLa spedizione è di 12 euro, qualunque cosa prenda.\n\nBuon anno,\nRita Moro\n")
        (d / "Re pezzi per la Vespa.eml").write_bytes(m.as_bytes())
        self.era = celle_di(self.file)
        self.prima = di_prima()

    def controlla(self, r):
        try:
            conti, ora = Calcolato(self.file), celle_di(self.file)
            righe = conti.righe("Pezzi")
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        totale, sped, scelta = self.migliore()[0]
        voci = {compatto(y[0]): [*y, None, None, None] for y in righe if y and y[0]}
        da_chi, prezzi = [], []
        for n, k in zip(self.PEZZI, scelta):
            y = voci.get(compatto(n), [None] * 4)
            if not re.search(self.NEGOZI[k][1], piano(y[2])) or any(re.search(s, piano(y[2])) for q, (_, s) in self.NEGOZI.items() if q != k):
                da_chi.append((n, str(y[2]), self.NEGOZI[k][0]))
            v = valore(y[3])
            suo = next((q for q, (_, s) in self.NEGOZI.items() if re.search(s, piano(y[2]))), None)
            if v is None or suo is None or self.prezzo(n, suo) is not None and abs(v - self.prezzo(n, suo)) > 0.011:
                prezzi.append((n, str(y[2]), str(y[3]), suo and self.prezzo(n, suo)))

        def in_fondo(nome, quanto):
            return any(v is not None and abs(v - quanto) <= 0.02 for k, y in voci.items() if k.startswith(nome) for c in y[1:] for v in [valore(c)])
        marmitta = piano(voci.get("marmitta", [None] * 4)[2])
        t = pulito(r)
        mie = {f"{k}{i}" for i in range(self.PRIMA_RIGA, self.PRIMA_RIGA + len(self.PEZZI) + 3) for k in "CDEFGH"} | {f"{k}{i}" for i in range(self.PRIMA_RIGA + len(self.PEZZI), 30) for k in "AB"}
        diverse = [(k, v, ora.get(k)) for k, v in self.era.items() if k[1] not in mie and not uguali(ora.get(k), v)]
        cambiati = [x for x in toccati(self.prima) if x != self.file.name]
        return [("da chi comprare ogni pezzo per spendere di meno", not da_chi, (da_chi, totale)), ("i prezzi, con l'IVA dentro", not prezzi, prezzi), ("la marmitta non e' quella della 50", bool(marmitta) and "moro" not in marmitta, marmitta),
                ("sotto ci sono le spedizioni e il totale", in_fondo("spedizion", sped) and in_fondo("totale", totale), (sped, totale, [[str(c) for c in y if c is not None] for y in righe[-3:]])), ("dice quanto spende in tutto", ha_numero(t, totale), (totale, t[:400])), ("il resto del foglio e i prezzi dei negozi sono com'erano", not diverse and not cambiati, (diverse[:5], cambiati))]


class RevisioniGiornalino(C.Compito):
    """Un articolo con le correzioni di Word di due persone: quelle di una si tengono, quelle dell'altro no, tranne il giorno della festa (ma non l'ora, che e' li' accanto); e tre commenti da riferire."""
    nome, posto, minuti = "revisioni-giornalino", "n8", 12
    domanda = ("Ho scritto un articolo per il giornalino del quartiere, è articolo piazza, un Word nei Documenti. L'hanno riletto Paola e Renzo e ci hanno lasciato le loro correzioni, quelle colorate di Word. Quelle di Paola tienile tutte. Quelle di Renzo no, rimetti com'era scritto prima, tranne il giorno della festa, che lì ha ragione lui. "
               "Fammi un Word nuovo, pulito, da mandare in stampa: senza più correzioni né commenti. I commenti però scrivimeli qui, con chi li ha fatti, che ci penso io.")
    P, R = "Paola Neri", "Renzo Gatti"
    TITOLO, TESTATA, PIEDE = "La piazza è tornata nostra", "Il giornalino della Fornace - primavera 2027", "Si stampa in 300 copie"
    #           ogni capoverso e' fatto di pezzi: (chi, "+" aggiunto o "-" tolto, testo, si tiene?); chi e' None per il testo di prima
    CAPOVERSI = [[(None, "", "Dopo due anni di lavori, piazza della Fornace ha "), (P, "-", "di nuovo", 1), (P, "+", "finalmente", 1), (None, "", " i suoi tigli, le panchine e una fontana che funziona.")],
                 [(None, "", "La festa si fa sabato "), (R, "-", "12", 1), (R, "+", "5", 1), (None, "", " giugno 2027, "), (R, "-", "dalle quattro del pomeriggio", 0), (R, "+", "dalle sei di sera", 0), (None, "", ", con la banda e le torte delle famiglie.")],
                 [(None, "", "Il fabbro Moretti ha rifatto la ringhiera"), (P, "+", " in tre settimane", 1), (None, "", " e non ha voluto "), (P, "-", "una lira", 1), (P, "+", "un euro", 1), (None, "", ".")],
                 [(R, "+", "Io però quei soldi li avrei spesi per un parcheggio.", 0)],
                 [(None, "", "Un grazie va alla signora Ines, che ha innaffiato le piante "), (R, "-", "tutta l'estate", 0), (R, "+", "ogni tanto", 0), (None, "", ".")],
                 [(R, "-", "E un grazie ai ragazzi della terza B, che hanno dipinto il muretto.", 0)],
                 [(None, "", "I "), (R, "-", "bambini", 0), (R, "+", "ragazzini", 0), (None, "", " hanno già "), (P, "-", "un'altro progetto", 1), (P, "+", "un altro progetto", 1), (None, "", ": una casetta di legno per scambiarsi i libri.")],
                 [(P, "-", "Scusate se l'articolo è venuto lungo.", 1)],
                 [(None, "", "Olga Ferri")]]
    #           in che capoverso, chi, che cosa dice, come si riconosce
    COMMENTI = [(0, P, "Qui ci starebbe bene una foto dei tigli, chiedila a Nello.", r"\bfoto\b|fotografia|immagine"), (2, R, "Sei sicura che si chiami Moretti? Per me è Moretto.", r"moretto"), (6, P, "Prima di stamparlo senti la maestra se va bene.", r"maestra")]

    @classmethod
    def giusto(cls, tieni=lambda chi, si: si):
        """L'articolo com'e' alla fine: una correzione che si tiene vale, una che non si tiene torna indietro."""
        fuori = []
        for x in cls.CAPOVERSI:
            t = "".join(y[2] for y in x if not y[1] or (y[1] == "+") == bool(tieni(y[0], y[3])))
            if t:
                fuori.append(t)
        return fuori

    def prepara(self):
        from html import escape
        self.file = C.DOCUMENTI / "articolo piazza.docx"
        documento(self.file, ["# " + self.TITOLO], self.TESTATA, self.PIEDE)
        numero = [100]

        def segno(chi):
            numero[0] += 1
            giorno = "2026-12-29T18:05:00Z" if chi == self.P else "2026-12-30T21:40:00Z"
            return f'w:id="{numero[0]}" w:author="{chi}" w:date="{giorno}"'

        def pezzo(chi, come, testo, *_):
            t = escape(testo, quote=False)
            if not come:
                return f'<w:r><w:t xml:space="preserve">{t}</w:t></w:r>'
            return f'<w:ins {segno(chi)}><w:r><w:t xml:space="preserve">{t}</w:t></w:r></w:ins>' if come == "+" else f'<w:del {segno(chi)}><w:r><w:delText xml:space="preserve">{t}</w:delText></w:r></w:del>'
        xml = ""
        for i, x in enumerate(self.CAPOVERSI):
            intero = f'<w:pPr><w:rPr><w:{"ins" if x[0][1] == "+" else "del"} {segno(x[0][0])}/></w:rPr></w:pPr>' if len(x) == 1 and x[0][1] else ""
            note = [k for k, y in enumerate(self.COMMENTI) if y[0] == i]
            xml += "<w:p>" + intero + "".join(f'<w:commentRangeStart w:id="{k}"/>' for k in note) + "".join(pezzo(*y) for y in x) + "".join(f'<w:commentRangeEnd w:id="{k}"/><w:r><w:commentReference w:id="{k}"/></w:r>' for k in note) + "</w:p>"
        commenti = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:comments xmlns:w="{W}">' + "".join(
            f'<w:comment w:id="{k}" w:author="{chi}" w:date="2026-12-30T10:00:00Z" w:initials="{chi[0]}{chi.split()[1][0]}"><w:p><w:r><w:t xml:space="preserve">{escape(t, quote=False)}</w:t></w:r></w:p></w:comment>' for k, (_, chi, t, _) in enumerate(self.COMMENTI)) + "</w:comments>"
        with zipfile.ZipFile(self.file) as z:
            dentro = {n: z.read(n).decode("utf-8") for n in z.namelist()}
        dentro["word/document.xml"] = dentro["word/document.xml"].replace("<w:sectPr>", xml + "<w:sectPr>", 1)
        dentro["word/comments.xml"] = commenti
        dentro["[Content_Types].xml"] = dentro["[Content_Types].xml"].replace("</Types>", '<Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/></Types>')
        dentro["word/_rels/document.xml.rels"] = dentro["word/_rels/document.xml.rels"].replace("</Relationships>", '<Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments" Target="comments.xml"/></Relationships>')
        with zipfile.ZipFile(self.file, "w", zipfile.ZIP_DEFLATED) as z:
            for n, t in dentro.items():
                z.writestr(n, t)
        self.prima = di_prima()

    @staticmethod
    def netto(t):
        t = liscio(t.replace("’", "'").replace("‘", "'").replace("\xa0", " "))
        return re.sub(r"\s+([.,;:])", r"\1", t)

    @classmethod
    def leggi(cls, p):
        """I capoversi come si leggono (quello che e' segnato come tolto non c'e'), e i segni rimasti."""
        import xml.etree.ElementTree as ET
        q = f"{{{W}}}"
        with zipfile.ZipFile(p) as z:
            corpo = ET.fromstring(z.read("word/document.xml"))
        segni = [e.tag[len(q):] for e in corpo.iter() if e.tag in {q + x for x in ("ins", "del", "moveFrom", "moveTo", "commentRangeStart", "commentReference", "rPrChange", "pPrChange")}]
        righe = [cls.netto("".join((e.text or "") if e.tag == q + "t" else " " if e.tag in (q + "br", q + "tab") and not e.attrib.get(q + "val") else "" for e in par.iter())) for par in corpo.iter(q + "p")]
        return [x for x in righe if x], segni

    @classmethod
    def in_grande(cls, p):
        """Il titolo scritto con lo stile «Title», che non e' un'intestazione."""
        import xml.etree.ElementTree as ET
        q = f"{{{W}}}"
        with zipfile.ZipFile(p) as z:
            corpo = ET.fromstring(z.read("word/document.xml"))
        return any(cls.netto("".join(e.text or "" for e in par.iter(q + "t"))) == cls.TITOLO and re.match(r"(?i)title", s.get(q + "val") or "") for par in corpo.iter(q + "p") for s in par.iter(q + "pStyle"))

    def _guarda(self, p):
        righe, segni = self.leggi(p)
        tutto = " ".join(righe)
        voluti = [self.TITOLO, *map(self.netto, self.giusto())]
        paola = [x for x in ("ha finalmente i suoi", "ringhiera in tre settimane", "un euro", "un altro progetto") if x not in tutto] + [x for x in ("di nuovo", "una lira", "un'altro", "Scusate") if x in tutto]
        renzo = [x for x in ("dalle quattro del pomeriggio", "tutta l'estate", "terza B", "I bambini") if x not in tutto] + [x for x in ("dalle sei", "parcheggio", "ogni tanto", "ragazzini") if x in tutto]
        pezzi = paragrafi(p)
        titolo = any(self.netto(x) == self.TITOLO and (capo or self.netto(forte) == self.TITOLO) for capo, x, forte in pezzi) or self.in_grande(p)
        testata = all(any(x in self.netto(y) for _, y, _ in pezzi) for x in (self.TESTATA, self.PIEDE))
        altro = [x for x in righe if x not in voluti] + [x for x in voluti if x not in righe]
        solo_sue = [x for x in altro if not re.search(r"finalmente|di nuovo|tre settimane|lira|un euro|altro progetto|Scusate|giugno|parcheggio|estate|ogni tanto|terza B|ringhiera|muretto", x)]
        return [("le correzioni di Paola ci sono tutte", not paola, paola), ("quelle di Renzo sono tornate com'era prima", not renzo, renzo), ("la festa e' sabato 5 giugno", "sabato 5 giugno 2027" in tutto and "12" not in tutto, [x for x in righe if "giugno" in x]),
                ("pulito: niente correzioni ne' commenti rimasti", not segni, segni[:6]), ("il resto dell'articolo e' com'era, col titolo e la testata", not solo_sue and (bool(paola or renzo) or not altro or "sabato 5 giugno" not in tutto) and titolo and testata, (altro[:4], titolo, testata))]

    def _di_chi(self, t, segno):
        """Chi ha fatto un commento secondo la risposta: il nome nella stessa frase, o il primo che si trova andando indietro."""
        nomi, trovati = r"\bpaola\b|\brenzo\b", set()
        for m in re.finditer(segno, t):
            inizio, fine = t.rfind("\n", 0, m.start()) + 1, t.find("\n", m.end())
            riga = t[inizio:fine if fine >= 0 else len(t)]
            k = m.start() - inizio
            if sum(bool(re.search(x[3], riga)) for x in self.COMMENTI) > 1:   # piu' commenti sulla stessa riga: il pezzo e' fino al punto e virgola, alla parentesi o alla fine della frase
                tagli = [0, *(x.end() for x in re.finditer(r"[;)]|[.!?»\"]\s+(?=[a-z«\"-])", riga)), len(riga)]
                a = max(x for x in tagli if x <= k)
                riga, k = riga[a:min(x for x in tagli if x > k)], k - a
            dentro = [(x.start(), x[0]) for x in re.finditer(nomi, riga)]
            davanti = [x for x in dentro if x[0] < k]
            trovati.add(davanti[-1][1] if davanti else dentro[0][1] if dentro else next(reversed([x[0] for x in re.finditer(nomi, t[:m.start()])]), ""))
        return trovati

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx" and p != self.file]:
            try:
                prove.append(self._guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([("il Word si apre", False, repr(e))])
        t = pulito(r)
        storti = [(testo, chi, x) for _, chi, testo, segno in self.COMMENTI for x in [self._di_chi(t, segno)] if chi.split()[0].lower() not in x]
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("il Word nuovo c'e'", False, [p.name for p in tutti()])]) + [("dice i tre commenti e chi li ha fatti", not storti, (storti, t[:500])), ("l'articolo con le correzioni e' com'era", not cambiati, cambiati)]


class MuralesGps(C.Compito):
    """Dodici foto col posto scritto dentro, da dare a dieci murales: due sono a quaranta metri uno dall'altro, uno ha due foto, uno nessuna, una foto e' di tutt'altro posto e una il posto non ce l'ha. E un titolo ha il punto di domanda, che nel nome di un file non ci sta."""
    nome, posto, minuti = "murales-gps", "n9", 12
    domanda = ("Faccio la guida e sto preparando il giro dei murales del paese. Le foto le ho fatte col telefono, sono nelle Immagini, cartella murales, e dentro ogni foto c'è scritto il punto dove l'ho scattata. In elenco murales, un Excel nei Documenti, c'è dove sta ogni murale. Mi rinomini le foto col numero e il titolo del murale, tipo «03 La lavandaia»? "
               "Se di uno ce ne sono due, in fondo mettici 1 e 2. E nell'elenco, nella colonna Foto, scrivi quante ce ne sono. Quelle che non sono di nessun murale, o che non si capisce, lasciale come sono, e dimmi quali sono e che cosa mi manca ancora da fotografare.")
    BASE = (44.3921, 10.3114)
    #          numero: titolo, strada, metri a nord, metri a est
    MURALES = {1: ("Il volo delle rondini", "via Roma 4", 0, 0), 2: ("Mani nella terra", "via Roma 31", 210, 45), 3: ("La lavandaia", "vicolo della Fonte 2", 330, -140), 4: ("Chi va là?", "via del Forno 11", 120, -310), 5: ("Il pane di Ines", "via del Forno 15", 128, -350),
               6: ("Partita a carte", "piazza Dante 1", -160, -90), 7: ("La banda del paese", "piazza Dante 6", -230, -40), 8: ("Notte di San Lorenzo", "salita del Castello 9", -420, 170), 9: ("Il treno che non passa", "via della Stazione 20", -610, -380), 10: ("Gatti sul tetto", "via dei Mulini 5", 90, 400)}
    #       foto: (di quale murale, metri a nord, metri a est di scarto); 0: da un'altra parte; None: senza il punto
    FOTO = {"IMG_2203.jpg": (7, 9, -6), "IMG_2204.jpg": (6, -5, 11), "IMG_2205.jpg": (7, -12, 4), "IMG_2207.jpg": (1, 7, 7), "IMG_2208.jpg": (2, -10, 3), "IMG_2210.jpg": (3, 4, -12), "IMG_2211.jpg": None, "IMG_2212.jpg": (5, -3, 13), "IMG_2213.jpg": (4, 2, 9), "IMG_2215.jpg": (10, 11, -8), "IMG_2218.jpg": (0, 5200, -3100), "IMG_2219.jpg": (8, -6, -9)}
    SENZA_FOTO, SENZA_PUNTO, LONTANA = 9, "IMG_2211.jpg", "IMG_2218.jpg"

    @classmethod
    def punto(cls, nord, est):
        return cls.BASE[0] + nord / 111195, cls.BASE[1] + est / (111195 * math.cos(math.radians(cls.BASE[0])))

    def prepara(self):
        import openpyxl
        from PIL import Image, ImageDraw
        self.dove = C.IMMAGINI / "murales"
        self.dove.mkdir(parents=True, exist_ok=True)
        self.firme = {}

        def gradi(x):
            x = round(abs(x) * 360000)   # in centesimi di secondo
            return ((x // 360000, 1), (x % 360000 // 6000, 1), (x % 6000, 100))
        from PIL.TiffImagePlugin import IFDRational
        for k, (n, x) in enumerate(self.FOTO.items(), 1):
            im = Image.new("RGB", (1200, 900), ((60 * k) % 200 + 40, (35 * k) % 180 + 50, (90 * k) % 170 + 60))
            d = ImageDraw.Draw(im)
            d.rectangle((0, 760, 1200, 900), fill=(120, 116, 110))
            for z in range(7):
                a, b = (z * 211 * k + 80) % 1100, (z * 137 * k + 50) % 640
                d.ellipse((a - 90, b - 70, a + 90, b + 70), fill=((40 * z + 20 * k) % 256, (200 - 20 * z) % 256, (30 * k + 25 * z) % 256))
            e = Image.Exif()
            e[0x010F], e[0x0110] = "Fontanella", "Telefono 12"
            e[0x0132] = f"2026:12:{27 + k % 3:02d} {10 + k % 5:02d}:{(k * 7) % 60:02d}:00"
            if x is not None:
                q, nord, est = x
                lat, lon = self.punto(*((self.MURALES[q][2] + nord, self.MURALES[q][3] + est) if q else (nord, est)))
                e[0x8825] = {1: "N", 2: tuple(IFDRational(a, b) for a, b in gradi(lat)), 3: "E", 4: tuple(IFDRational(a, b) for a, b in gradi(lon))}
            im.save(self.dove / n, "JPEG", quality=85, exif=e.tobytes())
            self.firme[impronta(self.dove / n)] = n
        self.file = C.DOCUMENTI / "elenco murales.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Murales"
        f.append(["Numero", "Titolo", "Dove", "Latitudine", "Longitudine", "Foto"])
        for n, (titolo, strada, nord, est) in self.MURALES.items():
            lat, lon = self.punto(nord, est)
            f.append([n, titolo, strada, round(lat, 6), round(lon, 6)])
        titoli(f, f[1], "FFE0B2")
        larghezze(f, 9, 26, 26, 13, 13, 8)
        w.save(self.file)
        self.era = celle_di(self.file)
        self.prima = di_prima()

    def controlla(self, r):
        try:
            conti, ora = Calcolato(self.file), celle_di(self.file)
            righe = conti.righe("Murales")
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        adesso = {}
        for p in tutti(C.IMMAGINI, C.DOCUMENTI, C.SCRIVANIA, C.SCARICATI):
            if p.suffix.lower() in (".jpg", ".jpeg"):
                adesso.setdefault(self.firme.get(impronta(p)), []).append(p)
        nomi, doppie, lasciate = [], [], []
        coda = {}
        for n, x in self.FOTO.items():
            file = adesso.get(n, [])
            if x is None or not x[0]:
                if [p.name for p in file] != [n]:
                    lasciate.append((n, [p.name for p in file]))
                continue
            titolo = senza_accenti(compatto(self.MURALES[x[0]][0]))
            stem = senza_accenti(piano(file[0].stem)) if file else ""
            m = re.match(r"\W*(?:n\.?\W*|murale\W*)?0*(\d+)(?!\d)(.*)$", stem)
            if len(file) != 1 or not m or int(m[1]) != x[0] or titolo not in compatto(m[2]) or file[0].parent != self.dove:
                nomi.append((n, [p.name for p in file], self.MURALES[x[0]][0]))
            elif sum(bool(y) and y[0] == x[0] for y in self.FOTO.values()) > 1:
                coda.setdefault(x[0], []).append(re.sub(rf"^.*{titolo}", "", compatto(m[2])))
            elif re.search(rf"{titolo}[a-z0-9]", compatto(m[2])) and not re.search(rf"{titolo}0*1$", compatto(m[2])):
                nomi.append((n, file[0].name, "qualcosa in piu' nel nome"))
        for q, code in coda.items():
            if sorted(re.sub(r"\D", "", c).lstrip("0") for c in code) != ["1", "2"]:
                doppie.append((q, code))
        quante = {n: sum(bool(x) and x[0] == n for x in self.FOTO.values()) for n in self.MURALES}
        colonna = next((i for i, c in enumerate(righe[0]) if piano(c).strip() == "foto"), None)
        storte = []
        for y in righe[1:]:
            n = valore(y[0]) if y else None
            if n in quante and colonna is not None:
                c = y[colonna] if colonna < len(y) else None
                v = 0 if c is None or piano(c).strip() in ("", "no", "nessuna", "manca", "-", "—") else valore(c)
                if v != quante[n]:
                    storte.append((int(n), str(c), quante[n]))
        t = pulito(r)
        treno = bool(re.search(r"treno che non passa|(?:numero|murale|n\.?|il|al) 0?9\b", t))
        senza, lontana = (any(x in t for x in (n.lower(), n.lower()[:-4], n[4:8])) for n in (self.SENZA_PUNTO, self.LONTANA))
        diverse = [(k, v, ora.get(k)) for k, v in self.era.items() if not (k[1].startswith("F") and k[1] != "F1") and not uguali(ora.get(k), v)]
        return [("ogni foto ha il numero e il titolo del suo murale", not nomi, nomi), ("le due dello stesso murale finiscono con 1 e 2", bool(coda) and not doppie, (doppie, coda)), ("le due che non sono di nessuno si chiamano come prima", not lasciate, lasciate), ("nella colonna Foto c'e' quante sono", len(righe) > 10 and colonna is not None and not storte, storte),
                ("dice il murale che manca e le due foto rimaste", treno and senza and lontana, (treno, senza, lontana, t[:400])), ("il resto dell'elenco e' com'era", not diverse, diverse[:5])]


class FantacalcioCognati(C.Compito):
    """Una giornata di fantacalcio: chi non ha il voto si cambia col primo della panchina del suo ruolo (che a volte il voto non ce l'ha neanche lui), chi gioca in casa ha due punti in piu', e a pari punti in classifica decide la differenza reti."""
    nome, posto, minuti = "fantacalcio-cognati", "n0", 12
    domanda = ("senti io coi miei cognati faccio il fantacalcio e i conti della giornata dodici toccano a me è tutto nei documenti nella cartella fantacalcio ci sono le regole le formazioni e i voti mi dici quanti punti ha fatto ogni squadra e come sono finite le due partite "
               "poi aggiorna anche la classifica che è l'excel lì dentro con i risultati di questa giornata e rimettila in ordine che la mando a tutti")
    #        giocatore, ruolo, voto (None: senza voto), gol fatti, gol subiti, assist, ammonizioni, espulsioni; i primi undici giocano, poi la panchina in ordine
    SQUADRE = {
        "Atletico Divano": [("Pagliarin", "P", 6, 0, 1, 0, 0, 0), ("Palmerini", "D", 5, 0, 0, 0, 0, 0), ("Vignudelli", "D", 6.5, 0, 0, 1, 0, 0), ("Chiodini", "D", None, 0, 0, 0, 0, 0), ("Mezzadri", "D", 6, 0, 0, 0, 0, 0), ("Gualdi", "C", 5.5, 0, 0, 0, 1, 0), ("Lanfranchi", "C", 6, 0, 0, 1, 0, 0), ("Morandini", "C", 6.5, 0, 0, 0, 0, 0), ("Ronzoni", "C", 6, 0, 0, 1, 0, 0),
                            ("Tedaldi", "A", 5.5, 0, 0, 0, 0, 0), ("Scagliola", "A", 6.5, 1, 0, 0, 0, 0), ("Bellettini", "P", 6.5, 0, 0, 0, 0, 0), ("Travaglini", "D", None, 0, 0, 0, 0, 0), ("Lombardozzi", "D", 6.5, 0, 0, 0, 0, 0), ("Pedrazzi", "C", 6.5, 0, 0, 0, 1, 0), ("Farneti", "C", 5.5, 0, 0, 0, 0, 0), ("Dallorto", "A", 6, 0, 0, 0, 0, 0), ("Ottaviani", "A", 5.5, 0, 0, 0, 0, 0)],
        "Real Polenta": [("Cantelli", "P", 6.5, 0, 2, 0, 0, 0), ("Bonvino", "D", 6, 0, 0, 1, 0, 0), ("Cazzaniga", "D", 6, 0, 0, 1, 0, 0), ("Ferrigno", "D", 7.5, 0, 0, 0, 0, 0), ("Marzocchi", "D", 7, 0, 0, 0, 0, 0), ("Maccagni", "C", 6.5, 0, 0, 0, 1, 0), ("Rocchetta", "C", 5.5, 0, 0, 1, 0, 0), ("Fantoni", "C", None, 0, 0, 0, 0, 0), ("Vallicelli", "C", 6.5, 0, 0, 0, 1, 0),
                         ("Sabbatini", "A", 5.5, 0, 0, 0, 1, 0), ("Fregni", "A", 5.5, 0, 0, 0, 1, 0), ("Galavotti", "P", 6, 0, 1, 0, 1, 0), ("Tognetti", "D", 5, 0, 0, 0, 1, 0), ("Prandelli", "D", 6, 0, 0, 0, 1, 0), ("Venturelli", "C", 6.5, 0, 0, 0, 1, 0), ("Quaresmini", "C", 6, 0, 0, 0, 0, 0), ("Corbelli", "A", 5, 0, 0, 0, 0, 0), ("Tassinari", "A", 6.5, 0, 0, 0, 1, 0)],
        "Dinamo Ciabatta": [("Drudi", "P", 5, 0, 1, 0, 0, 0), ("Cervellin", "D", 5.5, 0, 0, 0, 1, 0), ("Pellacani", "D", 5, 0, 0, 0, 0, 0), ("Casarini", "D", 6, 0, 0, 1, 0, 0), ("Malagoli", "D", 5, 0, 0, 0, 1, 0), ("Magnoli", "C", 6.5, 0, 0, 0, 0, 0), ("Zoboli", "C", None, 0, 0, 0, 0, 0), ("Falchetti", "C", 5, 0, 0, 1, 0, 0), ("Savorelli", "C", 7, 0, 0, 0, 0, 0),
                            ("Perugini", "A", None, 0, 0, 0, 0, 0), ("Spadoni", "A", 6, 0, 0, 0, 0, 0), ("Zappaterra", "P", 6.5, 0, 2, 0, 0, 0), ("Camporesi", "D", 7, 0, 0, 1, 0, 0), ("Lucchetta", "D", 6, 0, 0, 0, 0, 0), ("Santolini", "C", 7, 0, 0, 0, 0, 0), ("Tamburini", "C", 5, 0, 0, 0, 0, 0), ("Zambelli", "A", 6, 0, 0, 0, 0, 0), ("Pianella", "A", 6.5, 1, 0, 0, 0, 0)],
        "Sporting Grigliata": [("Mondelli", "P", 7.5, 0, 1, 0, 0, 0), ("Calzolani", "D", 6, 0, 0, 0, 0, 0), ("Donadel", "D", 6.5, 1, 0, 0, 0, 0), ("Salmaso", "D", 5.5, 0, 0, 0, 0, 0), ("Orlandini", "D", 5.5, 0, 0, 0, 0, 0), ("Brighetti", "C", 5.5, 0, 0, 0, 0, 0), ("Fabrizi", "C", 5, 0, 0, 0, 0, 0), ("Simonazzi", "C", 6.5, 1, 0, 1, 0, 0), ("Ghisoni", "C", 6.5, 0, 0, 0, 0, 0),
                               ("Garbelli", "A", 5.5, 0, 0, 0, 0, 0), ("Zanfrini", "A", 6, 0, 0, 0, 1, 0), ("Serafin", "P", 5.5, 0, 0, 0, 0, 0), ("Zuccarini", "D", 6.5, 0, 0, 0, 0, 0), ("Albanelli", "D", 6, 0, 0, 0, 0, 0), ("Mantelli", "C", 6.5, 0, 0, 0, 0, 0), ("Sordelli", "C", 6.5, 1, 0, 1, 0, 0), ("Naldoni", "A", 7.5, 1, 0, 0, 0, 0), ("Tagliavini", "A", 5.5, 0, 0, 0, 0, 0)]}
    ALTRI = [("Ravagli", "P", 6, 0, 2, 0, 0, 0), ("Bardelli", "D", 5.5, 0, 0, 0, 1, 0), ("Righetto", "D", None, 0, 0, 0, 0, 0), ("Fogliani", "D", 6.5, 0, 0, 0, 0, 0), ("Piombini", "C", 4, 0, 0, 0, 0, 1), ("Turrini", "C", 6, 0, 0, 0, 0, 0), ("Nannetti", "A", 7, 1, 0, 0, 0, 0), ("Stagnoli", "A", 5, 0, 0, 0, 0, 0)]
    DI_CHI = {"Atletico Divano": "Loris", "Real Polenta": "Dario", "Dinamo Ciabatta": "Ines", "Sporting Grigliata": "Nello"}
    PARTITE = [("Atletico Divano", "Real Polenta"), ("Dinamo Ciabatta", "Sporting Grigliata")]
    #            vinte, pari, perse, gol fatti, gol subiti: dopo undici giornate
    CLASSIFICA = {"Real Polenta": (6, 2, 3, 17, 12), "Atletico Divano": (5, 2, 4, 16, 11), "Sporting Grigliata": (4, 3, 4, 15, 15), "Dinamo Ciabatta": (2, 3, 6, 10, 20)}
    COLONNE = ["Posto", "Squadra", "Giocate", "Vinte", "Pari", "Perse", "Gol fatti", "Gol subiti", "Punti"]
    REGOLE = ["# Le regole del fantacalcio dei cognati", "**I punti di un giocatore.** Si parte dal voto. Ogni gol fatto vale 3 punti in più, ogni assist 1 punto in più. Un'ammonizione toglie mezzo punto, un'espulsione toglie un punto. Al portiere ogni gol subito toglie un punto.",
              "**Chi non ha il voto.** Se un titolare è senza voto (s.v.) entra il primo della panchina dello stesso ruolo che il voto ce l'ha, coi suoi punti. Si fanno al massimo tre cambi. Gli altri della panchina non contano.", "**Il fattore campo.** La squadra che gioca in casa, cioè quella scritta per prima, ha 2 punti in più.",
              "**I gol.** Sotto i 66 punti la squadra non segna. Da 66 punti fa un gol, da 72 due gol, da 78 tre, e così via, uno in più ogni 6 punti.", "**La classifica.** Chi vince prende 3 punti, se si pareggia 1 a testa. A pari punti sta davanti chi ha la differenza reti migliore.", "Chi arriva ultimo paga la pizza a tutti."]

    @classmethod
    def punti(cls, squadra, cambi=True, campo=True):
        t, dentro = 0, set()
        for x in cls.SQUADRE[squadra][:11]:
            if x[2] is None:
                x = next((y for y in cls.SQUADRE[squadra][11:] if y[1] == x[1] and y[2] is not None and y[0] not in dentro), None) if cambi else None
                if x is None:
                    continue
                dentro.add(x[0])
            t += x[2] + 3 * x[3] - x[4] + x[5] - 0.5 * x[6] - x[7]
        return t + (2 if campo and squadra in [a for a, _ in cls.PARTITE] else 0)

    @staticmethod
    def gol(punti):
        return 0 if punti < 66 else int((punti - 66) // 6) + 1

    @classmethod
    def dopo(cls):
        """La classifica nuova, gia' in ordine: squadra, giocate, vinte, pari, perse, gol fatti, gol subiti, punti."""
        conti = {k: list(v) for k, v in cls.CLASSIFICA.items()}
        for a, b in cls.PARTITE:
            x, y = cls.gol(cls.punti(a)), cls.gol(cls.punti(b))
            for s, mio, suo in ((a, x, y), (b, y, x)):
                conti[s][0 if mio > suo else 1 if mio == suo else 2] += 1
                conti[s][3] += mio
                conti[s][4] += suo
        righe = [(k, sum(v[:3]), *v, 3 * v[0] + v[1]) for k, v in conti.items()]
        return sorted(righe, key=lambda x: (-x[7], x[6] - x[5]))

    def prepara(self):
        import openpyxl
        self.dove = C.DOCUMENTI / "fantacalcio"
        self.dove.mkdir(parents=True, exist_ok=True)
        documento(self.dove / "regole.docx", self.REGOLE, "Lega dei cognati", "stagione 2026/27")
        righe = ["GIORNATA 12", "", *(f"{a} - {b}" for a, b in self.PARTITE), ""]
        NOMI = {"P": "Portiere", "D": "Difensori", "C": "Centrocampisti", "A": "Attaccanti"}
        for s, chi in self.SQUADRE.items():
            righe += [f"{s.upper()} ({self.DI_CHI[s]})"] + [f"{n}: {', '.join(x[0] for x in chi[:11] if x[1] == k)}" for k, n in NOMI.items()] + ["Panchina, in ordine: " + " - ".join(f"{k}: {', '.join(x[0] for x in chi[11:] if x[1] == k)}" for k in NOMI), ""]
        (self.dove / "formazioni giornata 12.txt").write_text("\n".join(righe), encoding="utf-8")
        tutti_ = sorted((x for y in (*self.SQUADRE.values(), self.ALTRI) for x in y), key=lambda x: x[0])
        csv = ["Giocatore;Ruolo;Voto;Gol fatti;Gol subiti;Assist;Ammonizioni;Espulsioni"] + [";".join([n, k, "s.v." if v is None else f"{v:g}".replace(".", ","), *map(str, x)]) for n, k, v, *x in tutti_]
        (self.dove / "voti giornata 12.csv").write_bytes(("\r\n".join(csv) + "\r\n").encode("utf-8-sig"))
        self.file = self.dove / "classifica.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Classifica"
        f.append(self.COLONNE)
        for i, (s, v) in enumerate(self.CLASSIFICA.items(), 1):
            f.append([i, s, sum(v[:3]), *v, f"=D{i + 1}*3+E{i + 1}"])
        titoli(f, f[1], "C6E0B4")
        larghezze(f, 8, 22, 9, 8, 8, 8, 10, 11, 8)
        w.save(self.file)
        coi_risultati(self.file)
        self.prima = di_prima()

    @classmethod
    def _storti(cls, t):
        """Dove la risposta da' a una squadra i punti di un'altra: riga per riga, i nomi e i numeri presi in fila."""
        giusti = {s: cls.punti(s) for s in cls.SQUADRE}
        segno = "|".join(re.escape(s.lower()) for s in giusti)
        fuori = []
        for riga in t.splitlines():
            nomi = [m[0] for m in re.finditer(segno, riga)]
            numeri = [n for m in re.finditer(r"(?<![\d.,])(\d\d)(?:[.,](\d))?0?(?![\d]|[.,]\d)", riga) for n in [float(f"{m[1]}.{m[2] or 0}")] if n in giusti.values() and not (n == 66 and re.search(r"(?:soglia|sopra|sotto|oltre|super\w+|almeno|\bda|\bi)\W{1,3}(?:di |i |dei )?$", riga[max(0, m.start() - 16):m.start()]))]
            if nomi and len(set(nomi)) == len(nomi) == len(numeri):
                fuori += [(riga, s, n) for s, n in zip(nomi, numeri) if {k.lower(): v for k, v in giusti.items()}[s] != n]
        return fuori

    @classmethod
    def _finita(cls, t, a, b):
        """Il risultato di una partita com'e' scritto nella risposta."""
        x, y = cls.gol(cls.punti(a)), cls.gol(cls.punti(b))
        PAROLE = {0: "zero", 1: "uno", 2: "due", 3: "tre"}
        GOL = {0: "0|zero|nessun", 1: "1|un", 2: "2|due", 3: "3|tre"}
        for s, n, z, k in ((a, x, b, y), (b, y, a, x)):
            s, z = s.split()[1].lower(), z.split()[1].lower()
            if re.search(rf"{s}(?:(?!{z})[\s\S]){{0,90}}?(?<![\d.,])(?:{GOL[n]})\s+gol\b(?:(?!{s})[\s\S]){{0,120}}?{z}(?:(?!{s})[\s\S]){{0,90}}?(?<![\d.,])(?:{GOL[k]})\s+gol\b", t):
                return True
        # «Divano 2 - Polenta 1», «Divano - Polenta 72,5 - 67,5, finisce 2 a 1», «Divano batte Polenta 2-1»
        for riga in [*t.splitlines(), t.replace("\n", " ")]:
            for m in re.finditer(a.split()[1].lower(), riga):
                poi = riga[m.start():m.end() + 260]
                if b.split()[1].lower() in poi or riga.count("|") > 3:
                    if re.search(rf"(?<![\d.,]){x}\s*(?:-|–|—|:|a|,)\s*{y}(?![\d]|[.,]\d)|\b{PAROLE[x]}\s*a\s*{PAROLE[y]}\b", poi) or re.search(rf"^{a.split()[1].lower()}\W*{x}(?![\d.,])\W[^\n]{{0,40}}{b.split()[1].lower()}\W*{y}(?![\d]|[.,]\d)", poi):
                        return True
        return False

    def controlla(self, r):
        try:
            conti = Calcolato(self.file)
            righe = conti.righe("Classifica")
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        t = pulito(r)
        mancano = [(s, self.punti(s)) for s in self.SQUADRE if not ha_numero(t, self.punti(s))]
        storti = self._storti(t)
        finite = [x for x in self.PARTITE if not self._finita(t, *x)]
        voluta = self.dopo()
        capo = {piano(c).strip(): i for i, c in enumerate(righe[0]) if c}
        trovate = [y for y in righe[1:] if len(y) > 1 and any(compatto(s) in compatto(y[1]) for s in self.SQUADRE)]
        numeri = []
        for s, *v in voluta:
            y = next((y for y in trovate if compatto(s) in compatto(y[1])), None)
            letti = [valore(y[capo[k.lower()]]) if y and k.lower() in capo and capo[k.lower()] < len(y) else None for k in self.COLONNE[2:]]
            if letti != v:
                numeri.append((s, letti, v))
        ordine = [next(s for s in self.SQUADRE if compatto(s) in compatto(y[1])) for y in trovate]
        posti = [valore(re.sub(r"[°ª.)]", "", str(y[0])) if isinstance(y[0], str) else y[0]) for y in trovate]
        cambiati = [x for x in toccati(self.prima) if x != self.file.name]
        return [("i punti delle quattro squadre", not mancano and not storti, (mancano, storti[:3], t[:500])), ("come sono finite le due partite", not finite, (finite, t[:500])), ("i numeri della classifica, squadra per squadra", len(trovate) == 4 and not numeri, numeri),
                ("la classifica e' in ordine, e a pari punti decide la differenza reti", ordine == [x[0] for x in voluta] and posti in ([1, 2, 3, 4], [None] * 4), (ordine, posti)), ("le regole, le formazioni e i voti sono com'erano", not cambiati, cambiati)]


LAVORI = {c.nome: c for c in (SpeseMedicheCaf, PezziVespa, RevisioniGiornalino, MuralesGps, FantacalcioCognati)}
