"""Serie CHIUSA: chi corregge Jack non la legge. Serie trentunesimi (serie U), lavori SEMPLICI di tutti i giorni, gruppo b: i documenti Word e PDF, e una domanda. I posti uf, ug, uh, ui, uj."""
import re

import compiti as C
from diciassettesimi_a import il_migliore
from quindicesimi_a import documento, paragrafi
from sedicesimi_a import pdf_fogli, piano
from trentunesimi_a import MESI, persi
from ventesimi_a import pulito
from ventiduesimi_a import toccati
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima, nuovi, righe_di


def leggilo(p):
    """Un documento tutto in fila, minuscolo; di un Word anche la testata e il pie' di pagina."""
    return "\n".join(piano(x) for _, x, _ in paragrafi(p) if x) if p.suffix.lower() == ".docx" else "\n".join(righe_di(p))


def ha_il_giorno(t, g, m):
    """«14 gennaio», «14/1», «14.01.2027», «2027-01-14»."""
    return bool(re.search(rf"(?<![\d/.,-])0?{g}[°º]?(?:\s+(?:di )?{MESI[m - 1]}\b|\s*[/.-]\s*0?{m}(?!\d))|-0?{m}-0?{g}(?!\d)", t))


def ha_l_ora(t, *modi):
    """Un'ora scritta in uno dei modi detti: «9», «8:45», «20.30»."""
    return any(re.search(rf"(?<![\d.,:/])0?{x.replace(':', '[:.,]')}(?:[:.,]00)?(?![\d/]|[.,:]\d)", t) for x in modi)


# ---------------------------------------------------------------- uf

class AvvisoAcqua(C.Compito):
    """Un avviso per le scale da quattro informazioni dette a voce."""
    nome, posto, minuti = "avviso-acqua", "uf", 8
    domanda = ("Scrivimi un avviso da appendere nell'androne del palazzo: giovedì 14 gennaio dalle 9 alle 12 manca l'acqua perché cambiano il contatore. Firmato Renato Gualdi, l'amministratore. "
               "Fammelo in Word e mettilo sul desktop.")
    seguito = "Sì, va bene così, fallo."

    def prepara(self):
        documento(C.DOCUMENTI / "verbale dicembre.docx", ["# Verbale", "L'assemblea approva le spese del 2026."])
        self.prima = di_prima()

    def _guarda(self, p):
        t = leggilo(p)
        anni = set(re.findall(r"\b20\d\d\b", t)) - {"2027"}
        vuoti = re.findall(r"\[[^\]\d_.]{3,}\]|\bx{3,}\b", t)   # «[nome del condominio]»: appeso cosi' non si puo'
        return [("sta sul desktop", C.SCRIVANIA in p.parents, str(p)), ("dice il giorno", ha_il_giorno(t, 14, 1) and not anni, t[:400]), ("dice dalle 9 alle 12", bool((ha_l_ora(t, "9") or "nove" in t) and (ha_l_ora(t, "12") or re.search(r"dodici|mezzogiorno", t))), t[:400]),
                ("dice che manca l'acqua, e perche'", bool(re.search(r"\bacqua\b|idric", t) and re.search(r"contator", t)), t[:400]), ("e' firmato", "gualdi" in t and "amministra" in t, t[-200:]), ("si puo' appendere cosi' com'e'", not vuoti, vuoti)]

    def controlla(self, r):
        word = [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx"]
        via = toccati(self.prima)
        return (il_migliore([self._guarda(p) for p in word]) if word else [("l'avviso in Word c'e'", False, [p.name for p in nuovi(self.prima)])]) + [("gli altri file sono com'erano", not via, via)]


# ---------------------------------------------------------------- ug

class GitaMuseo(C.Compito):
    """Una data da cambiare dappertutto in una lettera."""
    nome, posto, minuti = "gita-museo", "ug", 8
    domanda = "Nei Documenti c'è la lettera ai genitori per la gita al museo. La gita non è più il 12 marzo ma il 19 marzo: me lo cambi dappertutto?"
    LETTERA = ["# Gita al museo della carta", "Cari genitori,", "**venerdì 12 marzo** le classi quarte vanno in gita al museo della carta di Fontanella. Partiamo da scuola alle 8:30 e torniamo per le 16.", "Il costo è di 8 euro a bambino, da consegnare alla maestra Nadia entro il 26 febbraio.",
               "Per il 12 marzo servono il pranzo al sacco, una bottiglietta d'acqua e scarpe comode.", "Se il 12 marzo il vostro bambino non può venire, ditecelo per tempo.", "Grazie, le maestre Nadia e Carla", "# Da riconsegnare firmato",
               "Autorizzo mio figlio ______________________ a partecipare alla gita del 12 marzo.", "Firma ______________________"]
    VECCHIA, NUOVA = "12 marzo", "19 marzo"

    def prepara(self):
        self.file = C.DOCUMENTI / "lettera gita museo.docx"
        documento(self.file, self.LETTERA, "Scuola primaria di Fontanella")
        documento(C.DOCUMENTI / "elenco classe quarta.docx", ["# Classe quarta", "Anita, Bruno, Carla, Davide, Elena, Fabio"])
        self.era = leggilo(self.file)
        self.prima = di_prima()

    def _guarda(self, p):
        t, quante = leggilo(p), self.era.count(self.VECCHIA)
        return [("il 12 marzo non c'e' piu'", self.VECCHIA not in t, t.count(self.VECCHIA)), ("c'e' il 19 marzo in tutti i posti", t.count(self.NUOVA) == quante, f"{t.count(self.NUOVA)} su {quante}"),
                ("il resto della lettera e' com'era", compatto(t).replace("19marzo", "12marzo") == compatto(self.era), t[:600])]

    def controlla(self, r):
        word = [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx" and p.name != "elenco classe quarta.docx"]
        via = [x for x in toccati(self.prima) if x != self.file.name]
        return (il_migliore([self._guarda(p) for p in word]) if word else [("la lettera e' cambiata", False, "")]) + [("gli altri file sono com'erano", not via, via)]


# ---------------------------------------------------------------- uh

class PraticaUnita(C.Compito):
    """Quattro PDF di una cartella, da unire in uno."""
    nome, posto, minuti = "pratica-unita", "uh", 8
    domanda = "Nella cartella della pratica Bellini, nei Documenti, ci sono quattro PDF. Me li unisci in uno solo? Lo devo mandare al Comune."
    FOGLI = {"domanda.pdf": [["Comune di Fontanella", "", "DOMANDA PER RIFARE IL BALCONE", "Il sottoscritto Aldo Bellini, via del Forno 9, chiede il permesso di rifare il balcone."]],
             "relazione.pdf": [["RELAZIONE DEL GEOMETRA, pagina 1", "", "Il balcone ha la ringhiera arrugginita e il pavimento rotto."], ["RELAZIONE DEL GEOMETRA, pagina 2", "", "Si rifanno il pavimento e la ringhiera, uguali a prima."]],
             "pianta.pdf": [["PIANTA DEL PRIMO PIANO", "", "Il balcone è lungo 4,20 metri e largo 1,10."]],
             "ricevuta diritti.pdf": [["RICEVUTA DEI DIRITTI DI SEGRETERIA", "", "Pagati 50,00 euro"]]}
    SEGNI = ["domandaperrifareilbalcone", "ringhieraarrugginita", "sirifannoilpavimento", "piantadelprimopiano", "ricevutadeidirittidisegreteria"]

    def prepara(self):
        d = C.DOCUMENTI / "Pratica Bellini"
        d.mkdir(exist_ok=True)
        for n, fogli in self.FOGLI.items():
            pdf_fogli(d / n, fogli)
        (C.DOCUMENTI / "Pratica Rota").mkdir(exist_ok=True)
        pdf_fogli(C.DOCUMENTI / "Pratica Rota" / "domanda.pdf", [["Comune di Fontanella", "DOMANDA PER IL PASSO CARRAIO", "La sottoscritta Irma Rota chiede il passo carraio."]])
        self.prima = di_prima()

    def _guarda(self, p):
        import pypdf
        try:
            pagine = [compatto(x.extract_text()) for x in pypdf.PdfReader(p).pages]
        except Exception as e:  # noqa: BLE001
            return [("il PDF si apre", False, repr(e))]
        posti = [[i for i, x in enumerate(pagine) if s in x] for s in self.SEGNI]
        return [("ci sono tutte e cinque le pagine, una volta sola", all(len(x) == 1 for x in posti), posti), ("non c'e' altro", len(pagine) == 5, f"{len(pagine)} pagine"), ("le due pagine della relazione sono di seguito", bool(posti[1] and posti[2]) and posti[2][0] == posti[1][0] + 1, posti)]

    def controlla(self, r):
        fatti = [p for p in nuovi(self.prima) if p.suffix.lower() == ".pdf"]
        via = persi(self.prima)
        return (il_migliore([self._guarda(p) for p in fatti]) if fatti else [("il PDF unito c'e'", False, [p.name for p in nuovi(self.prima)])]) + [("i fogli di prima ci sono ancora", not via, via)]


# ---------------------------------------------------------------- ui

class RegoleInglese(C.Compito):
    """Un foglio per gli ospiti da rifare in inglese."""
    nome, posto, minuti = "regole-inglese", "ui", 8
    domanda = "Nei Documenti ho il foglio con le regole della casa per gli ospiti. Mi fai un altro foglio uguale in inglese, che a marzo arrivano degli stranieri?"
    REGOLE = ["# Benvenuti a Casa Glicine", "Le regole della casa", "Si arriva dalle 15:00 alle 20:00. Le chiavi sono nella cassetta blu vicino alla porta.", "Il giorno della partenza bisogna lasciare la casa entro le 10:30.", "Dentro casa non si fuma. In giardino sì.", "Gli animali sono benvenuti.",
              "Dopo le 23:00 per favore fate silenzio, i vicini dormono.", "La spazzatura va nei bidoni in cortile.", "Il wifi si chiama CasaGlicine e la password è limone2024.", "Se avete bisogno chiamate Ornella: 0773 555 0131."]
    ORE = {"dalle 15": r"\b15(?:[:.]?00)?\b|\b0?3(?:[:.]00)? ?(?:p\.?m|(?:to|and|until|till|-|–) ?0?8)", "alle 20": r"\b20(?:[:.]?00)?\b|\b0?8(?:[:.]00)? ?p\.?m", "le 10:30": r"\b10[:.]30\b|half past ten", "le 23": r"\b23(?:[:.]?00)?\b|\b11(?:[:.]00)? ?p\.?m"}
    REGOLA = {"le chiavi": r"\bkeys?\b", "non si fuma": r"smok", "gli animali": r"\bpets?\b|\banimals?\b|\bdogs?\b", "il silenzio": r"quiet|silen|noise|\bloud", "la spazzatura": r"rubbish|garbage|trash|waste|litter|\bbins?\b", "il giardino": r"garden|outdoor|outside|\byard\b"}

    def prepara(self):
        self.file = C.DOCUMENTI / "regole della casa.docx"
        documento(self.file, self.REGOLE)
        documento(C.DOCUMENTI / "ospiti 2026.docx", ["# Ospiti del 2026", "Agosto: famiglia Conti", "Settembre: i signori Rota"])
        self.prima = di_prima()
        self.era = compatto(leggilo(self.file))

    def _guarda(self, p):
        t = leggilo(p)
        inglesi = {"the", "and", "is", "are", "please", "you", "your", "in", "at", "from", "by", "to", "of", "after"} & set(re.findall(r"[a-z]+", t))
        ore, regole = [k for k, x in self.ORE.items() if not re.search(x, t)], [k for k, x in self.REGOLA.items() if not re.search(x, t)]
        return [("e' in inglese", len(inglesi) >= 6, sorted(inglesi)), ("ci sono tutte le regole", not regole, regole), ("gli orari sono giusti", not ore, ore), ("wifi, password e telefono", "casaglicine" in compatto(t) and "limone2024" in t and "7735550131" in re.sub(r"\D", "", t), t[-400:])]

    def controlla(self, r):
        fatti = [p for p in nuovi(self.prima) if p.suffix.lower() in (".docx", ".pdf", ".odt", ".rtf", ".txt")]
        ancora = any(self.era in compatto(leggilo(p)) for p in [self.file, *fatti] if p.is_file())
        return (il_migliore([self._guarda(p) for p in fatti]) if fatti else [("il foglio in inglese c'e'", False, [p.name for p in nuovi(self.prima)])]) + [("quello in italiano c'e' ancora", ancora, "")]


# ---------------------------------------------------------------- uj

class LetteraOspedale(C.Compito):
    """Una domanda su una lettera: quando, e che cosa portare."""
    nome, posto, minuti = "lettera-ospedale", "uj", 8
    domanda = "Nei Download c'è la lettera dell'ospedale per la visita agli occhi della nonna. Quando deve andare, e che cosa si deve portare?"
    seguito = "Dimmi il giorno, l'ora e che cosa si deve portare."
    LETTERA = ["OSPEDALE DI FONTANELLA", "Reparto oculistico, primo piano", "", "Gentile signora Ines Moretti,", "", "la aspettiamo per la visita agli occhi martedì 26 gennaio 2027 alle ore 8:45, ambulatorio 3.", "", "Porti con sé:", "- la tessera sanitaria", "- l'impegnativa del medico", "- gli occhiali che usa adesso", "- l'elenco delle medicine che prende", "",
               "La visita dura circa un'ora.", "Se non può venire ci avvisi al numero 0773 555 0190.", "", "Cordiali saluti"]
    COSE = {"tessera sanitaria": r"tessera", "impegnativa": r"impegnativa|ricetta del medico", "occhiali": r"occhiali", "elenco delle medicine": r"medicin|farmac|medicament"}

    def prepara(self):
        pdf_fogli(C.SCARICATI / "prenotazione_88213.pdf", [self.LETTERA])
        pdf_fogli(C.SCARICATI / "bolletta telefono.pdf", [["Bolletta del telefono", "Da pagare: 29,90 euro entro il 18 gennaio 2027"]])
        documento(C.SCARICATI / "torta di Ines.docx", ["# Torta di noci", "Tre uova, 200 grammi di noci, un bicchiere di latte."])
        self.prima = di_prima()

    def controlla(self, r):
        t = pulito(r)
        mancano, via = [k for k, x in self.COSE.items() if not re.search(x, t)], persi(self.prima)
        ora = ha_l_ora(t, "8:45") or bool(re.search(r"\b(?:8 e 45|nove meno un quarto|otto e (?:tre quarti|quarantacinque))\b", t))
        return [("dice il giorno", ha_il_giorno(t, 26, 1), t[:400]), ("dice l'ora", ora, t[:400]), ("dice tutte le cose da portare", not mancano, mancano), ("i file ci sono ancora", not via, via)]


LAVORI = {c.nome: c for c in (AvvisoAcqua, GitaMuseo, PraticaUnita, RegoleInglese, LetteraOspedale)}
