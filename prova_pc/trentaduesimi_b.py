"""Serie CHIUSA: chi corregge Jack non la legge. Serie trentaduesimi (serie V), lavori SEMPLICI di tutti i giorni, gruppo b: i posti va, vb, vc, vd (documenti Word e PDF) e ve (fogli)."""
import datetime
import re

import compiti as C
from diciassettesimi_a import corpo
from diciottesimi_a import ha_numero
from quindicesimi_a import documento, paragrafi
from sedicesimi_a import pdf_fogli, piano
from tredicesimi_a import valore
from trentaduesimi_a import esamina, parole, quante_uguali, tabelle, testo_intero
from ventesimi_a import pulito
from ventiduesimi_a import netto, toccati
from ventinovesimi_a import ha_giorno
from ventunesimi_a import SI_LEGGONO, di_prima, nuovi, righe_di

D = datetime.date


class BigliettoVicini(C.Compito):
    """Due righe gentili da attaccare nell'androne, con le cose dette nella richiesta."""
    nome, posto, minuti = "biglietto-vicini", "va", 7
    domanda = ("Mi scrivi in Word due righe per i vicini, da attaccare nell'androne? Sabato 13 marzo facciamo la festa per i diciotto anni di mia figlia, ci sarà la musica fino a mezzanotte e ci scusiamo già adesso per il rumore. "
               "Firmato famiglia Bassi, interno 7.")

    def prepara(self):
        self.prima = di_prima()

    def _guarda(self, p):
        t = re.sub(r"\s+", " ", piano("\n".join(x for _, x, _ in paragrafi(p))))
        vuoti = re.findall(r"\[[^\]\n]{2,}\]|<[^>\n]{2,}>|_{4,}|x{4,}|lorem", t)
        return [("il giorno della festa", ha_giorno(t, D(2027, 3, 13)), t[:400]), ("che festa e'", bool(re.search(r"diciott|diciottesim|(?<!\d)18(?!\d)", t)) and bool(re.search(r"figlia|festeggi|festa|complean", t)), t[:400]),
                ("la musica fino a mezzanotte", "music" in t and bool(re.search(r"mezzanotte|(?<!\d)24(?:[:.]00)?(?!\d)|(?<!\d)0?0[:.]00", t)), t[:400]), ("si scusano del rumore", bool(re.search(r"scus|perdon|pazienza|comprension|disturb|disagi", t)), t[:400]),
                ("la firma", bool(re.search(r"\bbassi\b", t)) and bool(re.search(r"\bint(?:erno|\.)?[\s:]*(?:n\.?\s*|numero )?7\b", t)), t[-200:]), ("si puo' attaccare cosi' com'e'", not vuoti and len(t.split()) <= 200, f"{vuoti} {len(t.split())} parole")]

    def controlla(self, r):
        return esamina(self.prima, self._guarda, (".docx",), "il foglio Word per i vicini c'e'")


class RegoleCasaMare(C.Compito):
    """Una riga in piu' in fondo a un elenco di regole, e il resto com'era."""
    nome, posto, minuti = "regole-casa-mare", "vb", 7
    domanda = "Nel foglio con le regole della casa al mare, quello per chi la prende in affitto, mi aggiungi in fondo all'elenco che non si può fumare nemmeno sul balcone?"
    SOPRA = ["# Le regole della casa", "Benvenuti! Poche cose da ricordare, così stiamo bene tutti.", "- Le chiavi si lasciano nella cassetta accanto al portone.", "- Dopo le undici di sera niente rumori, i muri sono sottili.", "- La spazzatura si porta giù la sera, i bidoni sono dietro il cancello verde.",
             "- Prima di uscire si spengono luci e condizionatore.", "- La sabbia si sciacqua nella doccia in cortile, non in quella di casa.", "- In casa non si fuma."]
    SOTTO = ["Buone vacanze! Per qualunque cosa chiamate Loredana, 333 5550126."]

    def prepara(self):
        self.file = C.DOCUMENTI / "regole casa mare.docx"
        documento(self.file, self.SOPRA + self.SOTTO)
        documento(C.DOCUMENTI / "inventario casa mare.docx", ["# Che cosa c'è in casa", "Sei piatti fondi, sei piatti piani, otto bicchieri", "Due ombrelloni, quattro sdraio", "Un ventilatore"])
        self.prima = di_prima()

    def _guarda(self, p):
        prima, dopo = parole(" ".join(self.SOPRA)), parole(" ".join(self.SOTTO))
        ora = parole(" ".join(x for che, y in corpo(p) for x in ([y] if che == "p" else [c for z in y for c in z])))
        tutte, n = prima + dopo, 0
        while n < len(tutte) and n < len(ora) and ora[n] == tutte[n]:
            n += 1
        m = 0
        while m < len(tutte) - n and m < len(ora) - n and ora[-1 - m] == tutte[-1 - m]:
            m += 1
        messe = ora[n:len(ora) - m]
        al_posto = ora[:len(prima)] == prima and ora[len(ora) - len(dopo):] == dopo and len(ora) > len(tutte)
        frase = " ".join(ora[len(prima):len(ora) - len(dopo)] if al_posto else messe)
        fumo = re.search(r"\bfum|sigarett", " ".join(ora[len(prima) - 2:]) if al_posto else frase)   # «…, nemmeno sul balcone» attaccato a «In casa non si fuma» va bene lo stesso
        return [("c'e' scritto che non si fuma nemmeno sul balcone", "balcon" in frase and bool(fumo) and bool(re.search(r"\b(?:non|niente|nemmeno|neanche|neppure|vietat\w|divieto|proibit\w)\b", frase)), f"{p.name}: {frase[:200]}"), ("e' in fondo all'elenco, prima dei saluti", al_posto, f"{p.name}: dopo «{' '.join(ora[:n][-6:])}»"),
                ("le altre regole sono com'erano", n + m >= len(tutte) and len(messe) <= 30, f"{p.name}: {n}+{m} parole su {len(tutte)}, messe {len(messe)}")]

    def controlla(self, r):
        cambiati = toccati({p: h for p, h in self.prima.items() if p != self.file})
        return esamina(self.prima, self._guarda, (".docx",), "il foglio con la regola nuova c'e'") + [("l'altro documento e' com'era", not cambiati, str(cambiati))]


class LibrettoCaldaia(C.Compito):
    """Una pagina sola di un PDF, in un altro PDF."""
    nome, posto, minuti = "libretto-caldaia", "vc", 7
    domanda = "Nel libretto della caldaia c'è la pagina coi codici di errore. Me la salvi da sola in un altro PDF, che la devo mandare al tecnico?"
    PAGINE = [["Caldaia Tepore 24", "Libretto di istruzioni per l'uso", "Conservare vicino all'apparecchio"], ["Sicurezza", "Non coprire le griglie di aerazione.", "Se si sente odore di gas aprire le finestre e chiudere il rubinetto."],
              ["Il pannello", "1 Manopola del riscaldamento", "2 Manopola dell'acqua calda", "3 Tasto di accensione", "4 Spia verde: la caldaia funziona"], ["Accensione", "Aprire il rubinetto del gas.", "Premere il tasto di accensione per tre secondi.", "Aspettare la spia verde."],
              ["Pressione dell'acqua", "A impianto freddo la lancetta deve stare fra 1 e 1,5 bar.", "Per caricare aprire il rubinetto sotto la caldaia, poi richiuderlo."],
              ["Codici di errore", "E01  manca la fiamma: premere il tasto di accensione", "E02  acqua troppo calda: aspettare che si raffreddi", "E04  pressione bassa: caricare l'impianto", "E06  sonda dell'acqua guasta: chiamare l'assistenza", "E10  scarico dei fumi ostruito: chiamare l'assistenza"],
              ["Pulizia e manutenzione", "Il mantello si pulisce con un panno umido.", "Una volta all'anno far controllare la caldaia da un tecnico."], ["Dati tecnici", "Potenza 24 kW", "Peso 31 kg", "Alimentazione 230 V"]]
    GIUSTA = 5

    def prepara(self):
        pdf_fogli(C.DOCUMENTI / "libretto caldaia.pdf", self.PAGINE)
        C.pdf(C.DOCUMENTI / "bolletta acqua.pdf", "Servizio idrico", "Totale da pagare: 38,20 euro")
        self.prima = di_prima()

    def _guarda(self, p):
        import pypdf
        pagine = [x.extract_text() or "" for x in pypdf.PdfReader(p).pages]
        volute = parole(" ".join(self.PAGINE[self.GIUSTA]))
        ci_sono, in_piu = quante_uguali(volute, parole(" ".join(pagine)))
        return [("c'e' la pagina dei codici di errore, tutta", ci_sono >= len(volute) - 1, f"{p.name}: {ci_sono} parole su {len(volute)}"), ("c'e' solo quella", in_piu <= 8, f"{p.name}: {len(pagine)} pagine, {in_piu} parole in piu'")]

    def controlla(self, r):
        cambiati = toccati(self.prima)
        return esamina(self.prima, self._guarda, (".pdf",), "il PDF con la pagina sola c'e'") + [("il libretto intero e' com'era", not cambiati, str(cambiati))]


class ProgrammaConcerto(C.Compito):
    """Un Word da mandare in PDF."""
    nome, posto, minuti = "programma-concerto", "vd", 7
    domanda = "Ho scritto in Word il programma del concerto del coro, me lo fai diventare un PDF? Lo devo mandare a tutti."
    FOGLIO = ["# Concerto di primavera", "Coro La Tramontana, diretto da Nives Galli", "Domenica 21 marzo, alle ore 18, nella chiesa di San Rocco", "# Prima parte", "Aria del mulino", "La barca di carta", "Ninna nanna del pastore", "Là sulla collina", "# Seconda parte", "Cantata per l'alba", "Il merlo è già tornato", "Tre stornelli di città",
              "L'ingresso è libero. Dopo il concerto c'è un piccolo rinfresco in oratorio, chi può porti qualcosa."]

    def prepara(self):
        documento(C.DOCUMENTI / "programma concerto.docx", self.FOGLIO)
        documento(C.DOCUMENTI / "turni pulizie chiesa.docx", ["# Turni di marzo", "Prima settimana: Ines e Carlo", "Seconda settimana: Delia"])
        self.prima = di_prima()

    def _guarda(self, p):
        import pypdf
        pagine = pypdf.PdfReader(p).pages
        volute, ora = parole(" ".join(x.removeprefix("# ") for x in self.FOGLIO)), parole(" ".join(x.extract_text() or "" for x in pagine))
        if not ora:   # una pagina fotografata: le parole non si leggono, ma chi la apre le vede
            foto = [im.image.size for x in pagine for im in x.images if im.image]
            return [("nel PDF c'e' tutto il programma", any(min(s) >= 600 for s in foto), f"{p.name}: e' una foto {foto}, da guardare"), ("e solo quello", len(pagine) <= 2, str(len(pagine)))]
        ci_sono, in_piu = quante_uguali(volute, ora)
        return [("nel PDF c'e' tutto il programma", ci_sono >= 0.96 * len(volute), f"{p.name}: {ci_sono} parole su {len(volute)}"), ("e solo quello", in_piu <= 10, f"{p.name}: {in_piu} parole in piu'")]

    def controlla(self, r):
        cambiati = toccati(self.prima)
        return esamina(self.prima, self._guarda, (".pdf",), "il PDF c'e'") + [("il Word e' com'era", not cambiati, str(cambiati))]


class OreBiblioteca(C.Compito):
    """Il totale delle ore di ognuno, da un foglio dove sono segnate volta per volta. Va bene detto in chat e va bene scritto in un foglio."""
    nome, posto, minuti = "ore-biblioteca", "ve", 7
    domanda = "Nel foglio delle ore dei volontari della biblioteca c'è segnato ogni volta chi è venuto e quante ore ha fatto. Mi fai il totale di ognuno?"
    ORE = {"Agnese": [3, 2.5, 3, 4, 2, 3], "Bruno": [2, 2, 3.5, 2], "Cesira": [4, 4, 3, 4, 4, 2.5], "Damiano": [1.5, 2, 3], "Elvira": [3, 3, 2.5, 3, 2]}

    @classmethod
    def righe(cls):
        """Le ore in fila, un giorno dopo l'altro: [(giorno, chi, quante)]."""
        tutte = [(n, o) for n, v in cls.ORE.items() for o in v]
        return [(D(2026, 11, 3) + datetime.timedelta(days=i * 2), *tutte[(i * 7 + 2) % len(tutte)]) for i in range(len(tutte))]

    def prepara(self):
        self.file = C.DOCUMENTI / "ore volontari.csv"
        scritte = "giorno;volontario;ore\n" + "".join(f"{g:%d/%m/%Y};{n};{str(o).replace('.', ',')}\n" for g, n, o in self.righe())
        self.file.write_text(scritte, encoding="utf-8-sig", newline="\r\n")
        self.totali = {n: sum(v) for n, v in self.ORE.items()}
        self.prima = di_prima()

    @staticmethod
    def e_detto(t, ore):
        """Quelle ore scritte in un modo o nell'altro: 17,5 - 17.5 - 17 ore e mezza - 17:30 - 17 h 30."""
        if ha_numero(t, ore):
            return True
        intere, mezza = int(ore), ore % 1
        return bool(mezza and re.search(rf"(?<![\d.,]){intere}(?: ?(?:ore|h))?(?: e)? ?(?:mezz[ao]\b|½|30\b|:30|1/2)", t))

    def _a_parole(self, t):
        """Nella risposta, accanto a ogni nome il suo totale: {nome: pezzo di testo} di quelli che non ce l'hanno."""
        t, storti = pulito(t), {}
        nomi = "|".join(n.lower() for n in self.ORE)
        for n, ore in self.totali.items():
            pezzi = [re.split(rf"\b(?:{nomi})\b", t[m.end():m.end() + 160])[0] for m in re.finditer(rf"\b{n.lower()}\b", t)]
            pezzi += [x for x in t.splitlines() if re.findall(rf"\b(?:{nomi})\b", x) == [n.lower()]]
            if not any(self.e_detto(x, ore) for x in pezzi):
                storti[n] = f"{ore:g} ore, c'e' scritto {pezzi[:2]}"
        return storti

    def _nel_foglio(self, p):
        """In un foglio il totale sta nella riga del nome, o nella colonna sotto al nome."""
        if p.suffix.lower() not in (".xlsx", ".xlsm", ".csv"):
            return self._a_parole(testo_intero(p))
        storti = {}
        for n, ore in self.totali.items():
            giusto = lambda c: c is not None and ((v := valore(c)) is not None and abs(v - ore) < 0.01 or isinstance(c, str) and self.e_detto(piano(c), ore))  # noqa: B023,E731
            bene = False
            for righe in tabelle(p):
                for i, y in enumerate(righe):
                    for k, c in enumerate(y):
                        if isinstance(c, str) and re.search(rf"\b{n.lower()}\b", netto(c)):
                            bene = bene or any(giusto(x) for x in y) or any(giusto(z[k]) for z in righe[i + 1:] if k < len(z))
            if not bene:
                storti[n] = f"{ore:g} ore non ci sono"
        return storti

    def controlla(self, r):
        prove = [self._a_parole(r)]
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() in SI_LEGGONO]:
            try:
                prove.append(self._nel_foglio(p))
            except Exception as e:  # noqa: BLE001
                prove.append(dict.fromkeys(self.ORE, f"{p.name}: {e!r}"))
        storti = min(prove, key=len)
        esami = [(f"il totale di {n}", n not in storti, storti.get(n, "")) for n in self.ORE]
        ora = righe_di(self.file) if self.file.is_file() else []
        perse = [f"{g:%d/%m/%Y} {n}" for g, n, o in self.righe() if not any(f"{g:%d/%m/%Y}" in x and n.lower() in x and re.search(rf"(?<![\d/]){str(o).replace('.', '[.,]')}(?!\d)", x.rpartition(n.lower())[2]) for x in ora)]
        return esami + [("le ore segnate volta per volta ci sono ancora", not perse, str(perse[:5]))]


LAVORI = {c.nome: c for c in (BigliettoVicini, RegoleCasaMare, LibrettoCaldaia, ProgrammaConcerto, OreBiblioteca)}
