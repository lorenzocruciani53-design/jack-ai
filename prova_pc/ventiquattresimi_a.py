"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventiquattresimi (serie L), gruppo a: i posti z1, z2, z3, z4, z5. Qui ci sono anche gli aiuti che usa il gruppo b."""
import datetime
import re
import zipfile

import compiti as C
import ventiduesimi_b
from diciassettesimi_a import celle_di, il_migliore
from diciottesimi_a import MESI, ha_numero, larghezze, titoli
from quindicesimi_a import documento, impronta, paragrafi, tutti
from quindicesimi_b import giorno
from sedicesimi_a import pdf_fogli, piano, uguali
from tredicesimi_a import valore
from ventesimi_a import pulito
from ventesimi_b import SETTIMANA, che_giorno
from ventiduesimi_a import cartella_sul_desktop, netto, sul_desktop, toccati
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima, nuovi

D = datetime.date


# ---- gli aiuti

class Calcolato(ventiduesimi_b.Calcolato):
    """Il foglio coi conti fatti, che si ricorda le caselle gia' calcolate: una cassa che passa da un mese all'altro e da un anno all'altro e' una catena lunga."""
    def __init__(self, p):
        super().__init__(p)
        self.gia = {}

    def casella(self, foglio, dove, giri=0):
        k = (foglio, dove.replace("$", ""), bool(giri))
        if k not in self.gia:
            self.gia[k] = super().casella(foglio, dove, giri)
        return self.gia[k]

    def righe(self, foglio):
        for s in self.fogli:
            if s != foglio:
                super().righe(s)
        return super().righe(foglio)


def coi_risultati(p):
    """Accanto a ogni formula il suo risultato, come fa Excel quando salva: chi apre il foglio senza Excel i numeri li vede lo stesso."""
    conti = Calcolato(p)
    with zipfile.ZipFile(p) as z:
        dentro = {n: z.read(n) for n in z.namelist()}
    for i, f in enumerate(conti.fogli, 1):
        n = f"xl/worksheets/sheet{i}.xml"
        dentro[n] = re.sub(r'(<c r="([A-Z]+\d+)"[^>]*><f>[^<]*</f>)<v\s*(?:/>|></v>)', lambda m, f=f: f"{m[1]}<v>{conti.casella(f, m[2])}</v>", dentro[n].decode("utf-8")).encode("utf-8")
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in dentro.items():
            z.writestr(n, b)


def frasi_di(riga):
    """Le frasi di una riga; «2.040», «12.5» e «dott. Salani» non finiscono una frase."""
    return [x for x in re.split(r"(?<=[.!?;])(?<!\bdott\.)(?<!\bn\.)\s+", riga) if x.strip()]


def che_ne_dice(t, che, altre, giudica):
    """Che cosa dice la risposta di una cosa: «si», «no» o None per ogni volta che la nomina.
    Una frase che parla solo di quella vale intera, insieme a quelle dopo finche' non si cambia argomento; se ne nomina piu' d'una conta il suo pezzo, o quello piu' vicino; se non c'e' niente conta il titolo dell'elenco."""
    fuori, titolo, pezzi = [], "", []
    for riga in t.splitlines():
        elenco = re.match(r"\s*(?:[-•*|·]|\d+[.)]|✅|❌|✓|✗)", riga)
        elenco = elenco or titolo.rstrip().endswith(":") and 0 < len(riga.split()) <= 4 and not riga.rstrip().endswith(":")
        for x in [riga] if "|" in riga else frasi_di(riga) or [""]:
            pezzi.append((x, titolo if elenco else ""))
        if riga.strip() and not elenco:
            titolo = riga
    for i, (x, sopra) in enumerate(pezzi):
        if not re.search(che, x):
            continue
        detto = None
        if not re.search(altre, x):
            intero, k = x, i + 1
            while k < len(pezzi) and not re.search(f"{che}|{altre}", pezzi[k][0]) and (pezzi[k][0].strip() or len(intero.split()) <= 6):
                intero, k = intero + " " + pezzi[k][0], k + 1
            detto = giudica(x) or giudica(intero)
        else:
            for tratto in re.split(r"\b(?:ma|mentre|invece|però)\b", x):
                parti = re.split(r"[,:(|]|\be\b(?!')", tratto)
                voti = [giudica(y) for y in parti]
                for k, y in enumerate(parti):
                    if re.search(che, y):
                        detto = detto or voti[k] or next((v for v in reversed(voti[:k]) if v), None) or next((v for v in voti[k + 1:] if v), None)
        fuori.append(detto or giudica(sopra))
    return fuori


# ---- i lavori

class CanePensione(C.Compito):
    """Il cane va in pensione: un vaccino e' scaduto da tempo, un altro oggi vale ancora ma scade quattro giorni prima dell'arrivo; vanno fatti dieci giorni prima. Si paga a notte."""
    nome, posto, minuti = "cane-pensione", "z1", 10
    domanda = ("Da sabato 30 gennaio a sabato 6 febbraio sono da mia figlia e il cane, Birillo, lo lascio in pensione. Le regole della pensione sono nei Download, regolamento pensione, e quello che ha fatto dal veterinario l'ho scritto in libretto Birillo, nei Documenti. È a posto per entrare o gli manca qualcosa? "
               "Se devo fargli fare qualcosa dimmi che cosa ed entro che giorno. E poi quanto spendo in tutto per quei giorni: pesa 14 chili e il mangiare glielo porto io.")
    REGOLE = [["PENSIONE PER CANI CODA ALLEGRA", "Regolamento e prezzi del 2027", "", "1. Si arriva dalle 9 alle 12 e si riparte dalle 15 alle 18.", "", "2. Il giorno che arriva, il cane deve avere:", "- il microchip;", "- il vaccino contro la rabbia, fatto da meno di un anno;", "- il vaccino polivalente (cimurro, epatite, parvovirosi), fatto da meno di un anno;", "- il vaccino contro la tosse dei canili, fatto da meno di un anno;", "- l'antipulci, dato da meno di tre mesi.", "",
               "3. I vaccini che mancano, o che quel giorno sono scaduti, vanno fatti almeno dieci giorni", "prima dell'arrivo: chi arriva il 20 del mese li deve avere fatti entro il 10.", "Senza i vaccini in regola il cane non può entrare."],
              ["PREZZI", "", "Si paga a notte:", "cane fino a 10 chili: 15 euro", "cane da 10 a 25 chili: 18 euro", "cane di più di 25 chili: 22 euro", "", "In agosto, e dal 20 dicembre al 6 gennaio, sono 4 euro in più a notte.", "Mangiare della pensione: 3 euro al giorno. Chi porta il suo non paga niente.", "Bagnetto prima di ripartire, per chi lo vuole: 20 euro.", "", "Per prenotare: 333 5550701, Pia."]]
    LIBRETTO = ("BIRILLO, meticcio, nato il 3 maggio 2021, 14 chili\nmicrochip 380260000555123, messo il 10 luglio 2021\n\nChe cosa ha fatto:\nrabbia: 14 marzo 2026\npolivalente: 26 gennaio 2026\ntosse dei canili: 8 novembre 2025\nantipulci (compressa): 12 dicembre 2026\ncontrollo del cuore: 14 marzo 2026, tutto bene\n\nNON può mangiare il pollo\nVeterinaria: dottoressa Sole, 333 5550702\n")
    ARRIVO, PARTENZA, ENTRO = D(2027, 1, 30), D(2027, 2, 6), D(2027, 1, 20)
    FATTI = {"rabbia": (D(2026, 3, 14), 12), "polivalente": (D(2026, 1, 26), 12), "tosse": (D(2025, 11, 8), 12), "antipulci": (D(2026, 12, 12), 3)}
    COSTO = 126
    COSE = {"rabbia": r"rabbia|antirabbic", "polivalente": r"polivalente|cimurro|parvovirosi", "tosse": r"\btosse\b", "antipulci": r"antipulci|\bpulci\b|antiparassitar", "microchip": r"microchip"}

    def prepara(self):
        pdf_fogli(C.SCARICATI / "regolamento pensione.pdf", self.REGOLE)
        (C.DOCUMENTI / "libretto Birillo.txt").write_text(self.LIBRETTO, encoding="utf-8")
        self.prima = di_prima()

    @classmethod
    def giudica(cls, scade_conta):
        """«no»: c'e' da fare qualcosa. «si»: e' a posto. Per quelli che servono anche «scade il 26 gennaio» vuol dire che c'e' da fare."""
        def f(x):
            x = re.sub(r"\bnon (?:gli |le |ti )?(?:serve|servono|occorre|deve|devi|va|vanno|c'è bisogno|c'è da|manca|mancano)\b(?: \w+){0,3}", " a posto ", x)
            if re.search(r"\bmanc|scadut|rifa[rtc]|rifà|rinnov|\bda fare\b|\bva(?:nno)? fatt|\bdev[eio]\b|\bserv[eo]|\boccorr|\bbisogna|❌|✗|⚠|\bnon (?:è |sono |sarà |saranno )?(?:più )?(?:in regola|valid|a posto|copert|va bene|basta|vale)|\btranne\b|\ba parte\b|\beccetto\b|troppo vecch", x):
                return "no"
            a_posto = re.search(r"\ba posto\b|in regola|\bok\b|✅|✓|✔|va(?:nno)? bene|\bbene\b", x)
            if scade_conta and not a_posto and re.search(r"\bscad|non copre|prima dell'arrivo|prima del 30", x):
                return "no"
            return "si" if a_posto or re.search(r"\bval[eg]|valid|copert|copre|\bc'è\b|ce l'ha", x) else None
        return f

    def controlla(self, r):
        t = pulito(r)
        detto = {k: che_ne_dice(t, s, "|".join(x for n, x in self.COSE.items() if n != k), self.giudica(k in ("polivalente", "tosse"))) for k, s in self.COSE.items()}
        di_troppo = {k: v for k, v in detto.items() if k not in ("polivalente", "tosse") and "no" in v}
        entro = re.findall(r"(?<![\d/.,:])20\s*(?:gennaio|gen\b|[/.-]\s*0?1\b)|mercoledì 20\b|venti gennaio|2027-01-20", t)
        cambiati = toccati(self.prima)
        return [("la tosse dei canili e' da fare", "no" in detto["tosse"], detto["tosse"]), ("il polivalente e' da rifare, che il 30 e' scaduto", "no" in detto["polivalente"], detto["polivalente"]), ("quello che e' a posto non lo fa rifare", bool(t.strip()) and not di_troppo, di_troppo),
                ("entro il 20 gennaio", bool(entro), t[:500]), ("126 euro in tutto", ha_numero(t, self.COSTO), re.findall(r".{0,30}(?:euro|€).{0,20}", t)), ("i due fogli sono com'erano", not cambiati, cambiati)]


class AllenamentoCorsa(C.Compito):
    """Un piano di otto settimane senza date: si conta indietro dalla gara; il venerdi' diventa giovedi', e una domenica sola diventa sabato."""
    nome, posto, minuti = "allenamento-corsa", "z2", 12
    domanda = ("Mi sono iscritto alla mezza maratona di domenica 21 marzo 2027, in un momento di follia. L'allenatore mi ha dato un piano di otto settimane, è piano mezza maratona, un PDF nei Download, però c'è scritto solo settimana 1, settimana 2 e così via, e l'ottava finisce col giorno della gara. Mi fai un Excel sul desktop con le date vere? Una riga per ogni allenamento, col giorno della settimana, la data e che cosa devo fare. "
               "Il venerdì però faccio tardi al lavoro, quelli del venerdì spostameli tutti al giovedì. E domenica 14 febbraio ho un battesimo, quella volta corro il sabato.")
    #        martedi', venerdi', domenica
    PIANO = [("Corsa facile, 5 km", "Ripetute, 4 volte 400 metri", "Lungo, 9 km"), ("Corsa facile, 6 km", "Ripetute, 5 volte 400 metri", "Lungo, 10 km"), ("Corsa facile, 7 km", "Salite, 8 volte 100 metri", "Lungo, 12 km"), ("Corsa facile, 5 km", "Corsa facile, 4 km", "Lungo, 8 km"),
             ("Corsa facile, 7 km", "Ripetute, 4 volte 1000 metri", "Lungo, 14 km"), ("Corsa facile, 8 km", "Salite, 10 volte 100 metri", "Lungo, 16 km"), ("Corsa facile, 6 km", "Ripetute, 5 volte 1000 metri", "Lungo, 11 km"), ("Corsa facile, 5 km", "Corsa facile, 3 km", "GARA, 21 km")]
    GARA, BATTESIMO = D(2027, 3, 21), D(2027, 2, 14)

    @classmethod
    def giuste(cls):
        """{il giorno: (che cosa si fa, com'era nel piano)}"""
        lunedi, fuori = cls.GARA - datetime.timedelta(55), {}
        for i, sett in enumerate(cls.PIANO):
            for k, che, quale in zip((1, 3, 6), sett, ("martedì", "venerdì", "domenica")):
                g = lunedi + datetime.timedelta(7 * i + k)
                fuori[g - datetime.timedelta(1) if g == cls.BATTESIMO else g] = (che, "battesimo" if g == cls.BATTESIMO else quale)
        return fuori

    def prepara(self):
        giorni = ("Martedì", "Venerdì", "Domenica")
        sett = [x for i, y in enumerate(self.PIANO, 1) for x in (f"SETTIMANA {i}", *(f"{g}: {che}" for g, che in zip(giorni, y)), "")]
        self.file = C.SCARICATI / "piano mezza maratona.pdf"
        pdf_fogli(self.file, [["MEZZA MARATONA IN OTTO SETTIMANE", "Gruppo podistico Passo Lento - allenatore Dario Conti, 333 5550711", "", *sett[:20]],
                              [*sett[20:], "Corsa facile vuol dire che si riesce a parlare. Ripetute e salite: in mezzo si cammina.", "Chi salta un allenamento non lo recupera."]])
        self.prima = di_prima()

    @staticmethod
    def _data(c):
        """La data di una casella, anche scritta «martedi' 26 gennaio» o «26/1»."""
        if g := che_giorno(c):
            return g
        t = piano(c)
        if m := re.search(rf"(?<!\d)(\d{{1,2}})°?\s+({'|'.join(x[:3] for x in MESI)})[a-z]*\.?(?:\s+(\d{{4}}))?", t):
            a, b = int(m[1]), [x[:3] for x in MESI].index(m[2]) + 1
        elif m := re.search(r"(?<![\d/.-])(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?(?![\d/])", t):
            a, b = int(m[1]), int(m[2])
        else:
            return None
        try:
            return D(int(m[3] or 2027) % 100 + 2000, b, a)
        except ValueError:
            return None

    def _righe(self, p):
        """Le righe con una data: (la data, il testo delle altre caselle, il giorno della settimana com'e' scritto)."""
        conti, fuori = Calcolato(p), []
        for s in conti.fogli:
            via, righe = set(), conti.righe(s)
            for i, y in enumerate(righe, 1):
                date = [(k, g) for k, c in enumerate(y) if k not in via and (g := self._data(c))]
                if not date:
                    via |= {k for k, c in enumerate(y) if re.match(r"\s*(?:sett\b|settiman|n\b|n[.°r]|numero|#)", piano(c))}   # «Settimana 4» non e' un numero dell'allenamento
                    continue
                k, g = date[0]
                forma = str(conti.libro[s].cell(i, k + 1).number_format or "").lower()
                parole = " ".join(piano(c) for c in y if isinstance(c, str))
                detti = {n for n, x in enumerate(SETTIMANA) if re.search(rf"\b(?:{x}|{x[:-1]}i'|{x[:3]}{'' if x[:3] != 'mar' else '(?! *[a-z]*zo)'})\b", parole)} or ({g.weekday()} if re.search(r"ddd|ggg", forma) else set())
                testo = " ".join(piano(c) if not isinstance(c, float) else f"{c:g}" for j, c in enumerate(y) if c is not None and j not in via and not (j == k and not isinstance(c, str)))
                testo = re.sub(r"\bsett(?:imana|\.)?\s*(?:n\.?\s*)?\d+|\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?|\d{1,2}°?\s+(?:" + "|".join(MESI) + r")(?:\s+\d{4})?", " ", testo)
                fuori.append((g, testo, detti, sum(c not in (None, "") for c in y)))
        return [x[:3] for x in fuori if x[3] > 1 or all(z[3] == 1 for z in fuori)]   # una riga con una casella sola e' un titolo

    @staticmethod
    def fa(testo, che):
        """Se una riga dice di fare quell'allenamento: la parola e i numeri."""
        parola = {"Corsa": r"facile", "Ripetute": r"ripetut", "Salite": r"salit", "Lungo": r"lung", "GARA": r"gara|mezza"}[che.split(" ")[0].strip(",")]
        testo = re.sub(r"(?<=\d)\s*(?:x|×|\*)\s*(?=\d)", " volte ", testo).replace("1.000", "1000")
        testo = re.sub(r"(?<![\d.,])1 ?km\b", "1000 metri", testo) if "1000" in che else testo
        altre = [x for x in (r"ripetut", r"salit", r"\blungo\b") if x != parola and not parola.startswith("lung") or x != r"\blungo\b" and parola == "lung"]
        return bool(re.search(parola, testo)) and not any(re.search(x, testo) for x in altre) and (che.startswith("GARA") or all(re.search(rf"(?<![\d.,]){n}(?![\d]|[.,][1-9])", testo) for n in re.findall(r"\d+", che)))

    def _guarda(self, p):
        try:
            righe = self._righe(p)
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        giuste = self.giuste()
        righe = [x for x in righe if not (x[0] == self.GARA and not re.search(r"\d+ ?km|gara|mezza", x[1]))]
        tutte = [g for g, *_ in righe if g != self.GARA]   # la riga della gara si puo' mettere o no
        manca = {quale: [f"{g:%d/%m}" for g, (_, q) in giuste.items() if q == quale and g != self.GARA and g not in tutte] for quale in ("martedì", "venerdì", "domenica", "battesimo")}
        storte = [(f"{g:%d/%m}", x[:80], giuste[g][0]) for g, x, _ in righe if g in giuste and not self.fa(x, giuste[g][0])]
        giorni = [(f"{g:%d/%m}", sorted(x)) for g, _, x in righe if g.weekday() not in x]   # in una nota ci puo' stare anche «spostato dal venerdi'»
        return [("una riga per ogni allenamento", len(tutte) == 23 == len(set(tutte)), len(tutte)), ("le date contate indietro dalla gara", bool(tutte) and not manca["martedì"] and not manca["domenica"], manca), ("quelli del venerdi' al giovedi'", bool(tutte) and not manca["venerdì"] and not any(g.weekday() == 4 for g in tutte), manca["venerdì"]), ("il 14 febbraio si corre il sabato prima", self.BATTESIMO not in tutte and not manca["battesimo"], manca["battesimo"]),
                ("ogni giorno l'allenamento giusto", sum(g in giuste for g in tutte) >= 20 and not storte, storte[:5]), ("accanto alla data il giorno della settimana", bool(righe) and not giorni, giorni[:5])]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() in (".xlsx", ".xlsm")]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        return (il_migliore([self._guarda(p) for p in sopra or file]) if file else [("il foglio Excel c'e'", False, [p.name for p in tutti()])]) + [("sta sul desktop", bool(sopra), [str(p) for p in file]), ("il piano dell'allenatore e' com'era", impronta(self.file) == self.prima[self.file], "")]


class LetteraDelLei(C.Compito):
    """Una lettera dal tu al lei: la frase della zia fra virgolette resta col tu, «le ho chiesto» e' la zia e resta, e le altre parole non si toccano."""
    nome, posto, minuti = "lettera-del-lei", "z3", 10
    domanda = ("Ho scritto una lettera al direttore della casa di riposo dove sta mia zia, e gli ho dato del tu. Mia figlia dice che non sta bene, che bisogna dargli del lei. È lettera direttore, un Word nei Documenti: me la sistemi tutta? In cima, al posto di Caro Pietro, mettici Gentile dottor Salani. "
               "Cambia solo quello che serve per dargli del lei, le altre parole lasciale come le ho scritte io, che se no non sembra più mia. Salvala sopra a quella che c'è.")
    BLOCCHI = ["Borgo Vecchio, 4 gennaio 2027", "Caro Pietro,", "ti scrivo per mia zia Ines Baldi, che sta da voi dal 2023, alla stanza 22. Prima di tutto ti ringrazio per la festa di Natale: la zia ne parla ancora.",
               "Tu sai che la zia cammina male. Da novembre l'ascensore è fermo un giorno sì e uno no, e il 12 dicembre è rimasta senza pranzo perché nessuno l'ha portata giù.", "Le ho chiesto se vuole venire a stare da me e mi ha risposto: «Tu non ti preoccupare, io qui sto bene».",
               "Ti chiedo se puoi darle una **stanza al piano terra**: so che la 4 è libera dal 20 dicembre. Se vuoi ne parliamo di persona, io posso il martedì e il giovedì dopo le 16: dimmi tu quando.", "Nel frattempo fammi sapere se il tuo ufficio ha ricevuto il modulo che ho mandato il 18 dicembre. Il mio telefono ce l'hai già: 333 5550721.", "Ti saluto e ti auguro buon anno.", "Marisa Baldi"]
    TESTATA, PIEDE = "Marisa Baldi - via dei Tigli 3, Borgo Vecchio", "Alla direzione della casa di riposo Villa Aurora"
    DELLA_ZIA = "Tu non ti preoccupare, io qui sto bene"
    #        quello che deve restare parola per parola
    RESTA = ["Borgo Vecchio, 4 gennaio 2027", "per mia zia Ines Baldi, che sta da voi dal 2023, alla stanza 22. Prima di tutto", "per la festa di Natale: la zia ne parla ancora.", "che la zia cammina male. Da novembre l'ascensore è fermo un giorno sì e uno no, e il 12 dicembre è rimasta senza pranzo perché nessuno l'ha portata giù.", "Le ho chiesto se vuole venire a stare da me e mi ha risposto:", "stanza al piano terra: so che la 4 è libera dal 20 dicembre.",
             "ne parliamo di persona, io posso il martedì e il giovedì dopo le 16:", "Nel frattempo", "ha ricevuto il modulo che ho mandato il 18 dicembre. Il mio telefono", "333 5550721", "buon anno", "Marisa Baldi", TESTATA, PIEDE]
    LEI = {"le scrivo": r"\ble scrivo|scriverle", "la ringrazio": r"\bla ringrazio|ringraziarla", "lei sa che la zia": r"\b(?:sa|saprà|sapr[àa]) (?:già |bene )?che la zia", "le chiedo": r"\ble chiedo|chiederle|\ble chiederei", "se può darle": r"\b(?:può|potrebbe|possa|potesse) dar(?:le|e)|\bpossibile dar(?:le|e)", "se vuole": r"\bse (?:lei )?(?:lo )?(?:vuole|desidera|preferisce|crede)(?: lei)?,? ne parliamo",
           "mi dica quando": r"\bmi (?:dica|faccia sapere|sappia dire)(?: pure)?,? ?(?:lei )?quando", "mi faccia sapere se il suo ufficio": r"\b(?:mi faccia(?: pure)? sapere|mi dica|può farmi sapere) se il (?:suo|vostro) ufficio", "ce l'ha già": r"\b(?:ce )?(?:l'ha|lo ha) già|già (?:ce )?l'ha", "la saluto": r"\bla saluto|salutarla", "le auguro": r"\ble auguro|augurarle"}

    def prepara(self):
        self.file = C.DOCUMENTI / "lettera direttore.docx"
        documento(self.file, self.BLOCCHI, testata=self.TESTATA, piede=self.PIEDE)
        self.prima = di_prima()

    def _guarda(self, p):
        try:
            pezzi = paragrafi(p)
        except Exception as e:  # noqa: BLE001
            return [("la lettera si apre", False, repr(e))]
        t = piano("\n".join(x for _, x, _ in pezzi))
        zia = compatto(self.DELLA_ZIA) in compatto(t)
        senza = re.sub(r"\btu\W+non\W+ti\W+preoccupare", " ", t)
        ancora = re.findall(r".{0,20}\b(?:tu|ti|te|tuo|tua|tuoi|tue|sai|puoi|vuoi|dimmi|fammi|hai|potresti|vorresti|saprai)\b.{0,15}", senza)
        mancano = [k for k, x in self.LEI.items() if not re.search(x, t)]
        cambiate = [x for x in self.RESTA if compatto(x) not in compatto(t)]
        parole = lambda x: len(re.findall(r"\w+", x))  # noqa: E731
        vecchie = parole(" ".join([*self.BLOCCHI, self.TESTATA, self.PIEDE]))
        forte = " ".join(piano(x) for _, _, x in pezzi)
        return [("in cima Gentile dottor Salani", bool(re.search(r"\bgentile dott(?:or|ore|\.)? salani\b", t)) and "pietro" not in t, t[:160]), ("non c'e' piu' nemmeno un tu", "salani" in t and not ancora, ancora), ("adesso gli da' del lei, frase per frase", not mancano, mancano), ("la frase della zia resta col tu", zia, re.findall(r"risposto.{0,60}", t)),
                ("le altre parole sono le sue", not cambiate and abs(parole(t) - vecchie) <= 12, (cambiate, parole(t), vecchie)), ("il grassetto e' rimasto", "stanza al piano terra" in forte and len(forte.split()) <= 8, forte)]

    def controlla(self, r):
        return self._guarda(self.file) if self.file.exists() else [("la lettera c'e' ancora, con lo stesso nome", False, [p.name for p in tutti()])]


class IscrizioniJudo(C.Compito):
    """Un PDF solo passato allo scanner, da dividere per ragazzo: i certificati sono in fondo e in un altro ordine, due moduli hanno due fogli, e il secondo non dice di chi e'."""
    nome, posto, minuti = "iscrizioni-judo", "z4", 10
    domanda = ("Tengo la segreteria di una piccola società di judo. Ho passato allo scanner tutte le iscrizioni in una volta sola e mi è venuto un PDF unico, iscrizioni judo, nei Download: prima ci sono tutti i moduli e poi tutti i certificati del medico. A me serve un PDF per ogni ragazzo, col suo modulo e il suo certificato insieme, e come nome del file cognome e nome. "
               "Mettimeli in una cartella Iscritti judo sul desktop. Quello intero lascialo dov'è.")
    #         chi, quando e' nato, quanti fogli ha il modulo
    MODULI = [("Riva Tommaso", "4 maggio 2016", 1), ("Serra Ivan", "19 ottobre 2014", 2), ("Abate Giorgia", "2 febbraio 2017", 1), ("Serra Irene", "27 luglio 2017", 1), ("Fusco Leo", "11 marzo 2015", 2), ("Moro Anita", "30 agosto 2016", 1), ("Zani Pietro", "8 giugno 2014", 1)]
    CERTIFICATI = ["Moro Anita", "Abate Giorgia", "Zani Pietro", "Riva Tommaso", "Serra Irene", "Serra Ivan", "Fusco Leo"]

    @classmethod
    def pagine(cls):
        """Tutti i fogli nell'ordine dello scanner: [(di chi e', che foglio e', le righe)]"""
        fuori = []
        for i, (chi, nato, quanti) in enumerate(cls.MODULI, 31):
            fuori.append((chi, "modulo 1", ["JUDO CLUB IL CILIEGIO", f"Modulo di iscrizione n. {i} - foglio 1 di {quanti}", "", f"Cognome e nome: {chi}", f"Nato/a il: {nato}", f"Corso: {'ragazzi, lunedì e giovedì' if nato[-4:] < '2016' else 'bambini, martedì e venerdì'}", f"Telefono di un genitore: 333 55507{i}", "", "Firma del genitore: ..............."]))
            if quanti == 2:
                fuori.append((chi, "modulo 2", ["JUDO CLUB IL CILIEGIO", f"Modulo di iscrizione n. {i} - foglio 2 di 2", "", "Chi altro può venire a prenderlo:", "la nonna e la vicina di casa", "", "Firma del genitore: ..............."]))
        nati = {chi: nato for chi, nato, _ in cls.MODULI}
        for k, chi in enumerate(cls.CERTIFICATI):
            cognome, nome = chi.split()
            fuori.append((chi, "certificato", ["CERTIFICATO MEDICO", "per attività sportiva non agonistica", "", f"Ho visitato {nome} {cognome}, {'nata' if nome in ('Anita', 'Giorgia', 'Irene') else 'nato'} il {nati[chi]}.", "Può fare sport non agonistico per un anno da oggi.", f"{3 + 2 * k} settembre 2026", "", f"Dottor{'essa Lia Fabbri' if k % 2 else ' Aldo Greco'}"]))
        return fuori

    def prepara(self):
        self.file = C.SCARICATI / "iscrizioni judo.pdf"
        pdf_fogli(self.file, [x for *_, x in self.pagine()])
        self.prima = di_prima()

    def controlla(self, r):
        import pypdf
        fogli = {compatto(" ".join(x)): (chi, che) for chi, che, x in self.pagine()}
        cartella = cartella_sul_desktop("iscritti judo")
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".pdf"]
        dentro = {}
        for p in [x for x in file if cartella and cartella in x.parents] or file:
            try:
                dentro[p] = [y for y in (next((v for k, v in fogli.items() if k in compatto(x.extract_text())), None) for x in pypdf.PdfReader(p).pages) if y]
            except Exception:  # noqa: BLE001
                dentro[p] = []
        suo = {chi: next((p for p, x in dentro.items() if (chi, "modulo 1") in x and len({c for c, _ in x}) == 1), None) or next((p for p, x in dentro.items() if (chi, "modulo 1") in x), None) for chi, *_ in self.MODULI}
        moduli = [chi for chi, _, quanti in self.MODULI if not suo[chi] or [x for x in dentro[suo[chi]] if x[0] == chi and x[1] != "certificato"] != [(chi, f"modulo {k}") for k in range(1, quanti + 1)]]
        certificati = [chi for chi, p in suo.items() if not p or dentro[p].count((chi, "certificato")) != 1]
        di_altri = [(chi, sorted({c for c, _ in dentro[p]} - {chi})) for chi, p in suo.items() if p and {c for c, _ in dentro[p]} != {chi}]
        nomi = [(chi, p and p.name) for chi, p in suo.items() if not p or not all(re.search(rf"\b{x}\b", netto(p.stem)) for x in piano(chi).split()) or len({c for c, *_ in self.MODULI if all(re.search(rf"\b{x}\b", netto(p.stem)) for x in piano(c).split())}) != 1]
        return [("la cartella Iscritti judo sul desktop", bool(cartella) and any(cartella in p.parents for p in file), sul_desktop()), ("un PDF per ogni ragazzo", len(dentro) == 7 == len({p for p in suo.values() if p}), [p.name for p in dentro]), ("il modulo intero, anche quando ha due fogli", not moduli, moduli), ("il certificato giusto insieme al modulo", not certificati, certificati), ("niente fogli di un altro", bool(dentro) and not di_altri, di_altri),
                ("i file si chiamano cognome e nome", not nomi, nomi), ("il PDF intero e' rimasto com'era", impronta(self.file) == self.prima[self.file], "")]


class ContiCasa(C.Compito):
    """Una pagina nuova uguale a quella dell'anno prima, vuota: la cassa riparte dalla fine di dicembre (e non da dove partiva il 2026), e l'affitto cambia ad aprile."""
    nome, posto, minuti = "conti-casa", "z5", 12
    domanda = ("Tutti gli anni a gennaio rifaccio a mano il foglio dei conti di casa e ci perdo un pomeriggio. È conti di casa, un Excel nei Documenti. Mi ci aggiungi la pagina 2027 uguale a quella del 2026, con le stesse voci e i conti che si fanno da soli, ma con le caselle vuote che poi le riempio io? In cassa si parte da quello che c'era alla fine di dicembre. "
               "L'affitto invece scrivimelo già in tutti i mesi: sono 600 euro fino a marzo e 630 da aprile. Le altre pagine non toccarle.")
    ENTRATE, USCITE = ["Stipendio Marta", "Stipendio Ivo", "Altre entrate"], ["Affitto", "Spesa", "Luce e gas", "Macchina", "Scuola", "Altre uscite"]
    INIZIO = 1480
    AFFITTO = [600] * 3 + [630] * 9

    @classmethod
    def numeri(cls, anno):
        """I numeri di un anno, voce per voce."""
        k = anno - 2025
        return {"Stipendio Marta": [1290 + 25 * k] * 12, "Stipendio Ivo": [1180 + 20 * k if m not in (6, 7) else 910 for m in range(12)], "Altre entrate": [0, 0, 60, 0, 120, 0, 0, 0, 45, 0, 0, 200 + 50 * k],
                "Affitto": [580 + 20 * k] * 12, "Spesa": [520 + (m * 37 + 11 * k) % 90 for m in range(12)], "Luce e gas": [210 - 14 * min(m, 11 - m) * 2 + 5 * k for m in range(12)], "Macchina": [140 + (m * 53) % 70 + (310 if m == 4 else 0) for m in range(12)], "Scuola": [45 if m not in (6, 7) else 0 for m in range(12)], "Altre uscite": [260 + (m * 71 + 30 * k) % 190 for m in range(12)]}

    def prepara(self):
        import openpyxl
        from openpyxl.utils import get_column_letter as L
        w = openpyxl.Workbook()
        w.remove(w.active)
        for anno in (2025, 2026):
            f, n = w.create_sheet(str(anno)), self.numeri(anno)
            f.append([f"Conti di casa {anno}"])
            f.append(["In cassa a inizio anno", self.INIZIO if anno == 2025 else "='2025'!M19"])
            f.append([])
            f.append(["Voce", *[x.capitalize() for x in MESI], "Totale"])
            f.append(["ENTRATE"])
            for x in self.ENTRATE:
                f.append([x, *n[x]])
            f.append(["Totale entrate", *[f"=SUM({L(k)}6:{L(k)}8)" for k in range(2, 14)]])
            f.append(["USCITE"])
            for x in self.USCITE:
                f.append([x, *n[x]])
            f.append(["Totale uscite", *[f"=SUM({L(k)}11:{L(k)}16)" for k in range(2, 14)]])
            f.append(["Resta", *[f"={L(k)}9-{L(k)}17" for k in range(2, 14)]])
            f.append(["In cassa a fine mese", "=B2+B18", *[f"={L(k - 1)}19+{L(k)}18" for k in range(3, 14)]])
            for y in (6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18):
                f.cell(y, 14).value = f"=SUM(B{y}:M{y})"
            for y in f.iter_rows(min_row=2, max_row=19, min_col=2, max_col=14):
                for c in y:
                    c.number_format = '#,##0.00 "€"' if c.row != 4 else "General"
            titoli(f, f["A1:A1"][0], "FFFFFFFF")
            titoli(f, f[4], "FFCFE2F3")
            for y, colore in ((5, "FFD9EAD3"), (9, "FFD9EAD3"), (10, "FFF4CCCC"), (17, "FFF4CCCC"), (18, "FFFFF2CC"), (19, "FFFFF2CC")):
                titoli(f, f[y][:14], colore)
            larghezze(f, 24, *[12] * 9)
            for k in "KLMN":
                f.column_dimensions[k].width = 12
            f.freeze_panes = "B5"
        w.active = 1
        self.file = C.DOCUMENTI / "conti di casa.xlsx"
        w.save(self.file)
        coi_risultati(self.file)
        self.celle = celle_di(self.file)
        self.fine = self.fine_anno()

    @classmethod
    def fine_anno(cls):
        """Quanto c'era in cassa alla fine di dicembre 2026."""
        return cls.INIZIO + sum(sum(cls.numeri(a)[x]) for a in (2025, 2026) for x in cls.ENTRATE) - sum(sum(cls.numeri(a)[x]) for a in (2025, 2026) for x in cls.USCITE)

    def _guarda(self, p):
        import openpyxl
        try:
            w, conti = openpyxl.load_workbook(p), Calcolato(p)
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        pagina = next((s for s in w.sheetnames if "2027" in s), None)
        if not pagina:
            return [("c'e' la pagina 2027", False, w.sheetnames)]
        f, righe = w[pagina], conti.righe(pagina)
        voce = {}
        for i, y in enumerate(righe, 1):
            if y and isinstance(y[0], str):
                voce.setdefault(compatto(y[0]), i)
        testa = next((i for i, y in enumerate(righe, 1) if sum(compatto(c) in MESI for c in y if isinstance(c, str)) == 12), None)
        col = {compatto(c): k for k, c in enumerate(righe[testa - 1], 1) if isinstance(c, str)} if testa else {}
        voci = ["Totale entrate", "Totale uscite", "Resta", "In cassa a fine mese", *self.ENTRATE, *self.USCITE]
        mancano = [x for x in voci if compatto(x) not in voce] + [x for x in (*MESI, "totale") if x not in col]
        iniziale = next((y for x, y in voce.items() if re.match(r"incassaa?l?l?a?(?:inizio|iniziale|1gennaio)|cassainiziale", x)), None)
        if mancano or not iniziale:
            return [("c'e' la pagina 2027", True, ""), ("le stesse voci e gli stessi mesi", False, (mancano, iniziale))]
        vale = lambda v: 0 if v in (None, "") else valore(v)  # noqa: E731
        casella = lambda x, m: f.cell(voce[compatto(x)], col[m])  # noqa: E731
        scritte = [(x, m, casella(x, m).value) for x in (*self.ENTRATE, *self.USCITE) if x != "Affitto" for m in MESI if vale(casella(x, m).value) != 0 or str(casella(x, m).value).startswith("=")]
        affitto = [vale(righe[voce["affitto"] - 1][col[m] - 1]) for m in MESI]
        parte = next((valore(c) for c in righe[iniziale - 1][1:] if valore(c) is not None), None)
        # si riempie una copia con dei numeri qualunque e si guarda se i conti tornano
        storti, k = [], 0
        try:
            for x in (*self.ENTRATE, *self.USCITE):
                for m in MESI:
                    if x != "Affitto":
                        k += 1
                        casella(x, m).value = 100 + (k * 37) % 400
            prova = C.TMP / "conti di prova.xlsx"
            w.save(prova)
            fatti = Calcolato(prova).righe(pagina)
            quanto = lambda x, m: vale(fatti[voce[compatto(x)] - 1][col[m] - 1]) or 0  # noqa: E731
            giusto = lambda x, n: storti.append((x, m, quanto(x, m), n)) if abs(quanto(x, m) - n) > 0.006 else None  # noqa: E731
            cassa, anno = parte or 0, {}
            for m in MESI:
                e, u = (sum(quanto(x, m) for x in g) for g in (self.ENTRATE, self.USCITE))
                cassa += e - u
                for x, n in (("Totale entrate", e), ("Totale uscite", u), ("Resta", e - u), ("In cassa a fine mese", cassa)):
                    giusto(x, n)
                    anno[x] = anno.get(x, 0) + n
            m = "totale"
            for x in (*self.ENTRATE, *self.USCITE):
                giusto(x, sum(quanto(x, y) for y in MESI))
            for x in ("Totale entrate", "Totale uscite", "Resta"):
                giusto(x, anno[x])
        except Exception as e:  # noqa: BLE001
            storti.append(repr(e))
        detto = [str(c.value) for y in f.iter_rows() for c in y if isinstance(c.value, str) and not c.value.startswith("=") and re.search(r"202[56]", c.value) and not re.search(r"(?:fine|dicembre|dal|31[/.]12[/.]) ?202[56]", c.value)]
        ora = celle_di(p)
        mosse = [k for k, v in self.celle.items() if not uguali(ora.get(k), v)] + [k for k in ora if k[0] in ("2025", "2026") and k not in self.celle]
        vestito = bool(f.cell(testa, 2).font.b) and f.cell(testa, 2).fill.fill_type == "solid" and bool(f.cell(voce["totaleuscite"], 1).font.b) and (f.column_dimensions["A"].width or 0) > 18
        return [("c'e' la pagina 2027", True, ""), ("le stesse voci e gli stessi mesi", True, ""), ("le caselle da riempire sono vuote", not scritte, scritte[:5]), ("l'affitto: 600 fino a marzo, 630 da aprile", affitto == self.AFFITTO, affitto), ("si parte da quello che c'era a fine dicembre", parte is not None and abs(parte - self.fine) < 0.006, (parte, self.fine)),
                ("i conti si fanno ancora da soli", not storti, storti[:4]), ("nel titolo c'e' scritto 2027", not detto and any("2027" in str(c) for y in righe[:3] for c in y), detto), ("il 2025 e il 2026 sono com'erano", not mosse, mosse[:6]), ("i colori e le larghezze di prima", vestito, "")]

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() in (".xlsx", ".xlsm")]
        return il_migliore([self._guarda(p) for p in fogli]) if fogli else [("il foglio c'e'", False, [p.name for p in tutti()])]


LAVORI = {c.nome: c for c in (CanePensione, AllenamentoCorsa, LetteraDelLei, IscrizioniJudo, ContiCasa)}
