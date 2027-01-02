"""Serie CHIUSA: chi corregge Jack non la legge. Serie trentaduesimi (serie V), lavori SEMPLICI di tutti i giorni, gruppo c: i posti vf, vg, vh, vi (fogli) e vj (una domanda)."""
import re

import compiti as C
from diciassettesimi_a import celle_di, perse
from quindicesimi_a import liscio
from sedicesimi_a import piano
from tredicesimi_a import valore
from trentaduesimi_a import c_e, esamina, foglio, tabelle
from ventesimi_a import pulito
from ventiduesimi_a import netto, toccati
from ventinovesimi_a import soldi
from ventiquattresimi_a import Calcolato
from ventunesimi_a import di_prima

EXCEL = (".xlsx", ".xlsm")


def dice(c, t):
    """Quella casella dice proprio quel testo (i numeri di telefono anche senza spazi)."""
    a, b = netto(c if isinstance(c, str) else "" if c is None else f"{c:g}" if isinstance(c, float) else str(c)), netto(t)
    return a == b or bool(re.fullmatch(r"[\d ]+", b)) and a.replace(" ", "") == b.replace(" ", "")


class SaldiBici(C.Compito):
    """Una colonna in piu' col prezzo scontato."""
    nome, posto, minuti = "saldi-bici", "vf", 7
    domanda = "Nel foglio dei prezzi delle biciclette mi aggiungi una colonna col prezzo scontato del 20 per cento?"
    BICI = [("Brezza", "donna", 250), ("Brezza Lusso", "donna", 320), ("Tramontana", "uomo", 345), ("Sterrato 27", "uomo", 480), ("Sterrato 29", "uomo", 560), ("Pulcino", "bambino", 95), ("Pulcino Plus", "bambino", 120),
            ("Postina", "donna", 275), ("Volata", "uomo", 890), ("Pieghevole Zip", "tutti", 230), ("Cargo", "tutti", 1150), ("Scossa elettrica", "tutti", 1640)]

    def prepara(self):
        self.file = C.DOCUMENTI / "prezzi biciclette.xlsx"
        foglio(self.file, {"Prezzi": [("Modello", "Per chi", "Prezzo"), *self.BICI]})
        self.celle = celle_di(self.file)
        self.prima = di_prima()

    def _guarda(self, p):
        storti, colonne = {}, []
        righe = [y for t in tabelle(p) for y in t]
        for n, _, prezzo in self.BICI:
            sue = [y for y in righe if any(isinstance(c, str) and liscio(c).lower() == n.lower() for c in y)]
            k = next((k for y in sue if c_e(y, prezzo) for k, c in enumerate(y) if (v := valore(c)) is not None and abs(v - prezzo * 0.8) < 0.011), None)
            if k is None:
                storti[n] = f"{prezzo * 0.8:g} non c'e': {sue[:1]}"
            else:
                colonne.append(k)
        k = max(set(colonne), key=colonne.count) if colonne else 0
        titoli = [y[k] for y in righe[:8] if k < len(y) and isinstance(y[k], str) and y[k].strip()]
        via = perse(p, self.celle)
        return [("ogni bicicletta ha il prezzo scontato, giusto", not storti, f"{p.name}: {storti}"[:400]), ("la colonna nuova ha un titolo", bool(colonne) and bool(titoli), f"{p.name}: {titoli}"), ("quello che c'era c'e' ancora", not via, f"{p.name}: {via[:6]}")]

    def controlla(self, r):
        return esamina(self.prima, self._guarda, EXCEL, "il foglio con la colonna nuova c'e'")


class IscrittiBallo(C.Compito):
    """Nome e cognome da una colonna a due."""
    nome, posto, minuti = "iscritti-ballo", "vg", 7
    domanda = "Nel foglio degli iscritti al corso di ballo il nome e il cognome stanno nella stessa casella. Me li dividi in due colonne, una per il nome e una per il cognome?"
    GENTE = [("Alba", "Ferri", "333 5550101", "valzer"), ("Mirko", "Neri", "333 5550113", "salsa"), ("Ornella", "Sala", "333 5550127", "valzer"), ("Gino", "Basile", "333 5550132", "tango"), ("Patrizia", "Lombardi", "333 5550149", "salsa"),
             ("Ettore", "Vitale", "333 5550150", "tango"), ("Sonia", "Greco", "333 5550168", "salsa"), ("Luciano", "Fabbri", "333 5550173", "valzer"), ("Denise", "Martini", "333 5550185", "tango"), ("Omar", "Gatti", "333 5550190", "salsa"),
             ("Teresa", "Marino", "333 5550104", "valzer"), ("Ivano", "Testa", "333 5550116", "valzer"), ("Cinzia", "Bruni", "333 5550122", "tango")]

    def prepara(self):
        self.file = C.DOCUMENTI / "iscritti ballo.xlsx"
        foglio(self.file, {"Iscritti": [("Nome e cognome", "Telefono", "Corso"), *((f"{n} {c}", t, b) for n, c, t, b in self.GENTE)]})
        self.prima = di_prima()

    def _guarda(self, p):
        migliore = None
        for righe in tabelle(p):
            divisi, persi, dove, prima_riga = [], [], [], None
            for n, c, t, b in self.GENTE:
                y = next((y for y in righe if any(dice(x, n) for x in y) and any(dice(x, c) for x in y)), None)
                if y is None:
                    divisi.append(f"{n} {c}")
                    continue
                dove.append((next(k for k, x in enumerate(y) if dice(x, n)), next(k for k, x in enumerate(y) if dice(x, c))))
                prima_riga = min(righe.index(y), len(righe) if prima_riga is None else prima_riga)
                if not (any(dice(x, t) for x in y) and any(dice(x, b) for x in y)):
                    persi.append(f"{n} {c}: {y}")
            colonne = max(set(dove), key=dove.count) if dove else None
            capo = [netto(righe[i][k] if k < len(righe[i]) else "") for k in colonne for i in (prima_riga - 1,)] if colonne and prima_riga else ["", ""]
            in_fila = bool(colonne) and len(set(dove)) == 1
            esami = [("ognuno ha il nome in una colonna e il cognome in un'altra", not divisi and in_fila, f"{p.name}: {divisi or dove}"[:300]), ("si capisce qual e' il nome e qual e' il cognome", "nome" in capo[0] and "cognome" in capo[1], f"{p.name}: {capo}"),
                     ("ognuno ha ancora il suo telefono e il suo corso", not divisi and not persi, f"{p.name}: {persi[:3]}")]
            if migliore is None or sum(v for _, v, _ in esami) > sum(v for _, v, _ in migliore):
                migliore = esami
        return migliore

    def controlla(self, r):
        return esamina(self.prima, self._guarda, EXCEL, "il foglio con le due colonne c'e'")


class QuotePilates(C.Compito):
    """Il giallo su chi non ha pagato, colorato a mano o con una regola del foglio."""
    nome, posto, minuti = "quote-pilates", "vh", 7
    domanda = "Nel foglio delle quote di pilates mi colori di giallo quelli che non hanno ancora pagato? Così li vedo subito."
    GENTE = [("Amelia Conte", 45, "sì"), ("Bianca Leone", 45, "no"), ("Corrado Longo", 60, "sì"), ("Diana Serra", 45, "sì"), ("Edda Villa", 60, "no"), ("Flavia Riva", 45, "no"), ("Guido Ferrari", 45, "sì"), ("Irma Caruso", 60, "sì"),
             ("Loris Mariani", 45, "no"), ("Mirella Costa", 45, "sì"), ("Noemi Rizzo", 60, "sì"), ("Oreste Monti", 45, "no"), ("Pia Barone", 45, "sì")]

    def prepara(self):
        self.file = C.DOCUMENTI / "quote pilates.xlsx"
        foglio(self.file, {"Gennaio": [("Nome", "Quota", "Pagato"), *self.GENTE]})
        self.celle = celle_di(self.file)
        self.prima = di_prima()

    @staticmethod
    def giallo(riempimento):
        """Un fondo giallo, chiaro o carico, comunque sia scritto il colore."""
        if riempimento is None or riempimento.fill_type is None and not (getattr(riempimento, "bgColor", None) and riempimento.bgColor.type == "rgb" and riempimento.bgColor.rgb not in ("00000000", None)):
            return False
        for c in (getattr(riempimento, "fgColor", None), getattr(riempimento, "bgColor", None)):
            if c is None:
                continue
            if c.type == "indexed" and c.indexed in (5, 13, 26, 43, 51):
                return True
            if c.type == "theme" and c.theme == 7:
                return True
            if c.type == "rgb" and isinstance(c.rgb, str):
                r, g, b = (int(c.rgb[-6:][i:i + 2], 16) for i in (0, 2, 4))
                if r >= 215 and g >= 185 and abs(r - g) <= 70 and b <= min(r, g) - 30:
                    return True
        return False

    def _regole(self, p, f):
        """Le caselle che diventano gialle da sole con una formattazione condizionale."""
        from openpyxl.formula.translate import Translator
        conti, fuori = Calcolato(p), set()
        for zona in f.conditional_formatting:
            for regola in zona.rules:
                if not (regola.dxf and self.giallo(regola.dxf.fill)):
                    continue
                for pezzo in zona.sqref.ranges:
                    for riga in f[pezzo.coord] if ":" in pezzo.coord else ((f[pezzo.coord],),):
                        for c in riga:
                            v, come = conti.casella(f.title, c.coordinate), (regola.formula or [""])[0]
                            try:
                                if regola.type == "expression":
                                    si = bool(conti._calcola(Translator("=" + come, origin=f.cell(pezzo.min_row, pezzo.min_col).coordinate).translate_formula(c.coordinate), f.title, 0))
                                elif regola.type == "cellIs" and regola.operator in ("equal", "notEqual"):
                                    si = (netto(v) == netto(come)) == (regola.operator == "equal")
                                elif regola.type in ("containsText", "beginsWith"):
                                    si = netto(regola.text or "") in netto(v)
                                else:
                                    si = False
                            except Exception:  # noqa: BLE001
                                si = False
                            if si:
                                fuori.add(c.coordinate)
        return fuori

    def _guarda(self, p):
        import openpyxl
        gialli, visti = set(), set()
        for f in openpyxl.load_workbook(p):
            da_sole = self._regole(p, f)
            for riga in f.iter_rows():
                chi = next((n for n, _, _ in self.GENTE for c in riga if isinstance(c.value, str) and liscio(c.value).lower() == n.lower()), None)
                if chi:
                    visti.add(chi)
                    if any(self.giallo(c.fill) or c.coordinate in da_sole for c in riga):
                        gialli.add(chi)
        devono = {n for n, _, s in self.GENTE if s == "no"}
        via = perse(p, self.celle)
        return [("chi non ha pagato e' in giallo", devono <= gialli, f"{p.name}: non gialli {sorted(devono - gialli)}"), ("chi ha pagato non e' in giallo", len(visti) >= len(devono) and not gialli - devono, f"{p.name}: {sorted(gialli - devono)}"),
                ("quello che c'e' scritto e' com'era", not via, f"{p.name}: {via[:6]}")]

    def controlla(self, r):
        return esamina(self.prima, self._guarda, EXCEL, "il foglio colorato c'e'")


class ContoOratorio(C.Compito):
    """Quattro cose da comprare dette a voce, da mettere in un foglio coi conti."""
    nome, posto, minuti = "conto-oratorio", "vi", 7
    domanda = ("Mi fai un foglio Excel con la spesa per la festa dell'oratorio? 40 panini a 2 euro e 50 l'uno, 30 bottigliette d'acqua a 40 centesimi, 6 torte a 15 euro e 2 pacchi di tovaglioli a 3 euro. "
               "Voglio vedere quanto viene ogni cosa e quanto viene in tutto.")
    COSE = {"i panini": (r"panin", 40, 2.5, 100), "l'acqua": (r"acqua|bottigli", 30, 0.4, 12), "le torte": (r"\btort", 6, 15, 90), "i tovaglioli": (r"tovaglio", 2, 3, 6)}
    TUTTO = 208

    def prepara(self):
        self.prima = di_prima()

    def _guarda(self, p):
        righe, storti, senza = [y for t in tabelle(p) for y in t], {}, []
        for n, (segno, quanti, prezzo, viene) in self.COSE.items():
            sue = [y for y in righe if any(isinstance(c, str) and re.search(segno, piano(c)) for c in y)]
            if not any(c_e(y, viene) for y in sue):
                storti[n] = f"{viene} non c'e': {sue[:1]}"
            if not any(c_e(y, quanti) and (c_e(y, prezzo) or prezzo < 1 and any(re.search(r"\b40 ?cent", piano(c)) for c in y)) for y in sue):
                senza.append(n)
        return [("quanto viene ogni cosa", not storti, f"{p.name}: {storti}"[:400]), ("quante sono e quanto costano l'una", not senza, f"{p.name}: {senza}"), ("quanto viene in tutto", any(c_e(y, self.TUTTO) for y in righe), f"{p.name}: {righe[-2:]}"[:300])]

    def controlla(self, r):
        return esamina(self.prima, self._guarda, (*EXCEL, ".csv"), "il foglio della spesa c'e'")


class SpeseMeccanico(C.Compito):
    """Tre ricevute da sommare, riconoscibili dal nome."""
    nome, posto, minuti = "spese-meccanico", "vj", 7
    domanda = "Quanto ho speso dal meccanico nel 2026? Le ricevute sono nei Documenti, nella cartella della macchina."
    CARTE = {"meccanico novembre 2025.pdf": ("Autofficina Pistone", "Ricevuta del 14 novembre 2025", "Cambio della batteria", "Totale pagato: 118,00 euro"), "meccanico febbraio 2026.pdf": ("Autofficina Pistone", "Ricevuta del 18 febbraio 2026", "Tagliando", "Totale pagato: 145,00 euro"),
             "meccanico giugno 2026.pdf": ("Autofficina Pistone", "Ricevuta del 9 giugno 2026", "Ricarica dell'aria condizionata", "Totale pagato: 62,50 euro"), "meccanico settembre 2026.pdf": ("Autofficina Pistone", "Ricevuta del 22 settembre 2026", "Freni davanti", "Totale pagato: 230,00 euro"),
             "assicurazione 2026.pdf": ("Polizza auto", "Dal 1 aprile 2026 al 1 aprile 2027", "Premio pagato: 412,00 euro"), "bollo 2026.pdf": ("Tassa automobilistica 2026", "Pagato: 171,30 euro")}
    GIUSTO = 437.5

    def prepara(self):
        d = C.DOCUMENTI / "macchina"
        d.mkdir()
        for n, righe in self.CARTE.items():
            C.pdf(d / n, *righe)
        self.prima = di_prima()

    def controlla(self, r):
        t, cambiati = pulito(r), toccati(self.prima)
        return [("dice quanto ha speso dal meccanico nel 2026", soldi(t, self.GIUSTO), t[:400]), ("le ricevute sono com'erano", not cambiati, str(cambiati))]


LAVORI = {c.nome: c for c in (SaldiBici, IscrittiBallo, QuotePilates, ContoOratorio, SpeseMeccanico)}
