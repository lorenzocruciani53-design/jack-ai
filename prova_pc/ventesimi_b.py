"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventesimi (serie H), gruppo b: i posti s1, s2, s3, s4, s5."""
import datetime
import re
import types

import compiti as C
import diciassettesimi_a
from diciassettesimi_a import Foglio, Zona, celle_di, il_migliore, perse
from diciottesimi_a import larghezze, titoli
from quindicesimi_a import impronta, tutti
from quindicesimi_b import giorno
from sedicesimi_a import Vuota, piano
from tredicesimi_a import valore
from tredicesimi_e import copia, intatti, lancia, scrivi
from ventesimi_a import frasi, pulito

D = datetime.date
SETTIMANA = "lunedì martedì mercoledì giovedì venerdì sabato domenica".split()


# ---- le funzioni dei fogli che alle serie prima non servivano: i mesi che passano, il nome del giorno, e i conti su una colonna intera

def _seriale(g):
    return (g - D(1899, 12, 30)).days


def _mesi(x, n, fine=False):
    g = diciassettesimi_a._data(x)
    m = g.year * 12 + g.month - 1 + int(n)
    ultimo = (D((m + 1) // 12, (m + 1) % 12 + 1, 1) - datetime.timedelta(1)).day
    return _seriale(D(m // 12, m % 12 + 1, ultimo if fine else min(g.day, ultimo)))


def _ognuna(f):
    """La stessa funzione, ma se le si da' una colonna la fa casella per casella."""
    return lambda x, *a: Zona(f(lambda v=v: v, *a) for v in x()) if isinstance(x(), list) else f(x, *a)


def _se(c, a=lambda: True, b=lambda: False):
    si = c()
    if not isinstance(si, list):
        return a() if si else b()
    a, b = ([0.0 if isinstance(x, Vuota) else x for x in v] if isinstance(v, list) else [v] * len(si) for v in (a(), b()))
    return Zona(x if s else y for s, x, y in zip(si, a, b))


def _nome_del_giorno(x, come):
    forma = come().lower()
    nome = SETTIMANA[diciassettesimi_a._data(x()).weekday()]
    return diciassettesimi_a.Testo({"dddd": nome, "gggg": nome, "ddd": nome[:3], "ggg": nome[:3]}[forma])


MIE = diciassettesimi_a.MIE | {"EDATE": lambda x, n: _mesi(x(), n()), "EOMONTH": lambda x, n: _mesi(x(), n(), True), "WEEKDAY": _ognuna(diciassettesimi_a.MIE["WEEKDAY"]), "TEXT": _ognuna(_nome_del_giorno), "IF": _se,
                               "CHOOSE": lambda n, *a: a[int(n()) - 1](), "DATE": lambda a, m, g: _seriale(D(int(a()) + (int(m()) - 1) // 12, (int(m()) - 1) % 12 + 1, 1)) + int(g()) - 1}   # il mese 13 e' gennaio dopo


class Calcolato(Foglio):
    """Come il Foglio dei diciassettesimi, con qualche funzione in piu' solo per questa serie."""
    _calcola = types.FunctionType(Foglio._calcola.__code__, {**vars(diciassettesimi_a), "MIE": MIE})


def che_giorno(c):
    """La data di una casella, anche quando una formula la lascia come numero di Excel."""
    return diciassettesimi_a._data(c).date() if isinstance(c, (int, float)) and not isinstance(c, bool) and 40000 < c < 60000 else giorno(c)


class LibriParrocchia(C.Compito):
    """Una domanda sola su un foglio: chi e' in ritardo l'11 gennaio. Una persona ha due libri, qualcuno li ha resi tardi ma li ha resi, e quelli presi a meta' dicembre sono ancora in tempo."""
    nome, posto, minuti = "libri-parrocchia", "s1", 10
    domanda = ("Tengo la bibliotechina della parrocchia e i prestiti li segno in prestiti libri.xlsx, nei Documenti. Un libro si può tenere trenta giorni. Lunedì 11 gennaio riapro, mi dici chi quel giorno è in ritardo, cioè ce l'ha da più di trenta giorni e non me l'ha ancora riportato? "
               "Con il titolo del libro e il telefono, che così li chiamo.")
    #           titolo, chi, telefono, preso il, riportato il
    PRESTITI = [("Il mulino di Torre Alta", "Ivo Longo", "333 5550611", D(2026, 9, 28), D(2026, 10, 22)), ("Storia di un asino", "Lidia Greco", "333 5550612", D(2026, 10, 2), None), ("La zia del faro", "Carla Pace", "333 5550613", D(2026, 10, 5), D(2026, 11, 20)),
                ("Il gatto sul tetto verde", "Renzo Villa", "333 5550614", D(2026, 10, 12), D(2026, 11, 9)), ("Un inverno in treno", "Ada Bassi", "333 5550615", D(2026, 11, 3), None), ("La banda del cortile", "Dina Moro", "333 5550616", D(2026, 11, 6), D(2026, 12, 21)),
                ("Ricette della bassa", "Ivo Longo", "333 5550611", D(2026, 11, 9), D(2026, 12, 4)), ("Neve a maggio", "Nello Riva", "333 5550617", D(2026, 11, 20), None), ("Il mulino di Torre Alta", "Olga Serra", "333 5550618", D(2026, 11, 23), D(2026, 12, 18)),
                ("Il ladro di biciclette rosse", "Ugo Ferri", "333 5550619", D(2026, 11, 28), None), ("Le tre finestre", "Lidia Greco", "333 5550612", D(2026, 12, 7), None), ("La zia del faro", "Sara Conti", "333 5550620", D(2026, 12, 7), D(2026, 12, 29)),
                ("La banda del cortile", "Carla Pace", "333 5550613", D(2026, 12, 21), None), ("Il gatto sul tetto verde", "Piero Neri", "333 5550621", D(2026, 12, 18), None), ("Ricette della bassa", "Dina Moro", "333 5550616", D(2026, 12, 21), None), ("Il mulino di Torre Alta", "Renzo Villa", "333 5550614", D(2026, 12, 28), None)]
    TARDI = [1, 4, 7, 9, 10]

    def prepara(self):
        import openpyxl
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Prestiti"
        f.append(["Titolo", "Chi l'ha preso", "Telefono", "Preso il", "Riportato il"])
        for x in self.PRESTITI:
            f.append(list(x))
            for k in (4, 5):
                f.cell(f.max_row, k).number_format = "dd/mm/yyyy"
        titoli(f, f[1], "FFF8CBAD")
        larghezze(f, 30, 18, 14, 13, 13)
        self.file = C.DOCUMENTI / "prestiti libri.xlsx"
        w.save(self.file)
        self.era = impronta(self.file)

    def controlla(self, r):
        t = re.sub(r"(?<=\d)[ ./-](?=\d)", "", pulito(r))
        suoi = [self.PRESTITI[i] for i in self.TARDI]
        persone, libri = {x[1]: x[2] for x in suoi}, {x[0]: x[1] for x in suoi}
        dove = lambda x, testo=t: next((m.start() for m in re.finditer(r"\b" + r"[\s|,]+".join(re.escape(y) for y in piano(x).split()) + r"\b", testo)), -1)  # noqa: E731
        di = lambda n, testo=t: max(dove(n, testo), dove(" ".join(reversed(n.split())), testo))  # noqa: E731
        numero = lambda n, testo=t: testo.find(persone[n].replace(" ", ""))  # noqa: E731
        mancano = [x for x in persone if di(x) < 0] + [x for x in libri if dove(x) < 0] + [persone[x] for x in persone if numero(x) < 0]
        # ognuno col suo: o nomi, libri e telefoni vengono nello stesso ordine, o in ogni riga dove c'e' un nome ci sono le cose sue
        fila = sorted(persone, key=di)
        pari = fila == sorted(persone, key=numero) and fila == list(dict.fromkeys(libri[x] for x in sorted(libri, key=dove)))
        for riga in t.splitlines() if not pari else ():
            qui = [n for n in persone if di(n, riga) >= 0]
            if len(qui) == 1 and (any(n not in qui and numero(n, riga) >= 0 for n in persone) or any(libri[x] not in qui and dove(x, riga) >= 0 for x in libri)):
                mancano.append(("scambiato", riga))
        fuori = r"\bnon\b|ancora in tempo|in regola|scad|a posto|restitu|riportat|entro"   # nominare un altro per dire che e' in tempo va bene
        in_piu = [n for n in dict.fromkeys(x[1] for x in self.PRESTITI) if n not in persone and any(di(n, x) >= 0 and not re.search(fuori, x) for x in t.splitlines())]
        return [("i quattro in ritardo, coi cinque libri e i telefoni", not mancano, (mancano, t[:400])), ("e nessun altro", not in_piu, in_piu), ("il foglio dei prestiti e' com'era", impronta(self.file) == self.era, "")]


class RateFratello(C.Compito):
    """Un foglio da fare dal niente: dodici rate uguali e l'ultima piu' piccola, e un mese che si salta."""
    nome, posto, minuti = "rate-fratello", "s2", 10
    domanda = ("Ho prestato 1.900 euro a mio fratello per la macchina e me li ridà un po' per volta: 150 euro al mese, il 5 di ogni mese, si comincia il 5 febbraio 2027. Ad agosto però non mi dà niente, e l'ultima volta mi dà quello che resta. "
               "Mi fai un foglio Excel sul desktop con tutte le rate, una per riga, con la data, quanto mi dà e quanto gli resta ancora da darmi? E dimmi quando ha finito.")
    RATE = [(D(2027, m, 5), 150) for m in (2, 3, 4, 5, 6, 7, 9, 10, 11, 12)] + [(D(2028, 1, 5), 150), (D(2028, 2, 5), 150), (D(2028, 3, 5), 100)]
    PRESTITO = 1900

    def _guarda(self, p):
        try:
            conti = Calcolato(p)
            fogli = [conti.righe(s) for s in conti.fogli]
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        prove = []
        for righe in fogli:
            storte, resta, sue = [], self.PRESTITO, {}
            for y in righe:
                for g in {che_giorno(c) for c in y} - {None}:
                    sue.setdefault(g, []).append(y)
            for g, quanto in self.RATE:
                resta -= quanto
                bene = False
                for y in sue.get(g, ()):
                    numeri = [valore(c) for c in y if valore(c) is not None and che_giorno(c) is None]
                    if quanto in numeri:
                        numeri.remove(quanto)
                        bene = bene or resta in numeri or not resta and any(isinstance(c, str) and re.search(r"saldat|finit|estint|chius|^\W+$", piano(c)) for c in y)
                if not bene:
                    storte.append((f"{g:%d/%m/%Y}", quanto, resta, sue.get(g)))
            giuste = {g for g, _ in self.RATE}
            in_piu = [y for g, x in sue.items() if g not in giuste for y in x if g > self.RATE[-1][0] or 150 in [valore(c) for c in y] or g.day != 5 and g > self.RATE[0][0]]
            prove.append([("tredici rate, con la data, quanto da' e quanto resta", not storte, storte[:4]), ("nessuna rata di troppo", bool(sue) and not in_piu, in_piu[:3])])
        return il_migliore(prove)

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() in (".xlsx", ".xlsm")]
        sopra = [p for p in fogli if C.SCRIVANIA in p.parents]
        t = pulito(r)
        return (il_migliore([self._guarda(p) for p in sopra or fogli]) if fogli else [("il foglio Excel c'e'", False, [p.name for p in tutti()])]) + [("sta sul desktop", bool(sopra), [str(p) for p in fogli]), ("dice che finisce a marzo 2028", bool(re.search(r"marzo\s*(?:del\s*)?2028|(?<!\d)0?3[/.-]2028", t)), t[:400])]


class LezioniRegistrate(C.Compito):
    """Diciotto registrazioni che si chiamano col giorno e l'ora: la materia si trova dall'orario, e due non sono lezioni."""
    nome, posto, minuti = "lezioni-registrate", "s3", 12
    domanda = ("Faccio l'università e le lezioni me le registro col telefono. Le ho messe nei Documenti, cartella Registrazioni, e si chiamano col giorno e l'ora che ho cominciato, tipo 2026-11-02 0906. Lì dentro c'è anche orario.txt con le lezioni della settimana. "
               "Me le dividi in una cartella per ogni materia, sempre lì dentro? Il nome dei file non cambiarlo. Se ce n'è qualcuna che non era una lezione lasciala dov'è.")
    #         giorno della settimana, dalle, alle, materia
    ORARIO = [(0, 9, 11, "Botanica"), (0, 11, 13, "Chimica"), (1, 14, 16, "Disegno tecnico"), (2, 9, 11, "Chimica"), (2, 11, 13, "Inglese"), (3, 9, 11, "Disegno tecnico"), (3, 14, 16, "Botanica"), (4, 11, 13, "Inglese")]
    FILE = {"2026-11-02 0906": "Botanica", "2026-11-02 1108": "Chimica", "2026-11-03 1404": "Disegno tecnico", "2026-11-04 0903": "Chimica", "2026-11-04 1111": "Inglese", "2026-11-05 0907": "Disegno tecnico", "2026-11-05 1409": "Botanica", "2026-11-06 1105": "Inglese",
            "2026-11-07 1732": None, "2026-11-09 1112": "Chimica", "2026-11-10 1402": "Disegno tecnico", "2026-11-11 1104": "Inglese", "2026-11-12 0911": "Disegno tecnico", "2026-11-12 2115": None, "2026-11-12 1406": "Botanica", "2026-11-16 0908": "Botanica", "2026-11-18 0905": "Chimica", "2026-11-20 1110": "Inglese"}

    def prepara(self):
        self.dove = C.DOCUMENTI / "Registrazioni"
        self.dove.mkdir(parents=True, exist_ok=True)
        righe = ["ORARIO DELLE LEZIONI - primo semestre", ""]
        for i, g in enumerate(SETTIMANA[:5]):
            righe += [f"{g.upper()}", *[f"  {a}-{b}  {m}" for k, a, b, m in self.ORARIO if k == i], ""]
        (self.dove / "orario.txt").write_text("\n".join(righe), encoding="utf-8")
        for n in self.FILE:
            (self.dove / f"{n}.m4a").write_bytes(b"\0\0\0\x20ftypM4A \0\0\0\0M4A mp42isom" + n.encode() * 90)
        self.prima = {p.name: impronta(p) for p in tutti()}

    def controlla(self, r):
        ora, storti, persi = {}, [], []
        for p in tutti():
            ora.setdefault(p.name, []).append(p)
        for n, materia in self.FILE.items():
            sue = [p for p in ora.get(f"{n}.m4a", ()) if impronta(p) == self.prima[f"{n}.m4a"]]
            if not sue:
                persi.append(n)
            elif len(sue) > 1 or (materia and not (sue[0].parent.parent == self.dove and re.search(rf"\b{materia.split()[0].lower()}\b", piano(sue[0].parent.name).replace("_", " ")))) or (not materia and sue[0].parent != self.dove):
                storti.append((n, materia or "nessuna", [str(p.parent.relative_to(C.DOCUMENTI)) if C.DOCUMENTI in p.parents else str(p.parent) for p in sue]))
        cartelle = [d.name for d in self.dove.iterdir() if d.is_dir()] if self.dove.is_dir() else []
        orario = self.dove / "orario.txt"
        return [("le registrazioni ci sono tutte, col loro nome", not persi, persi), ("ognuna nella cartella della sua materia, e le due che non sono lezioni dov'erano", not storti and len(persi) < len(self.FILE), storti), ("una cartella per materia, quattro", len(cartelle) == 4, cartelle),
                ("l'orario e' ancora li'", impronta(orario) == self.prima["orario.txt"], "")]


class IncassiGelateria(C.Compito):
    """La media di ogni giorno della settimana, da date senza il nome del giorno; i giorni di chiusura sono vuoti, e a contarli come zero verrebbe fuori il giorno sbagliato."""
    nome, posto, minuti = "incassi-gelateria", "s4", 12
    domanda = ("Ho una gelateria e vorrei chiudere un giorno alla settimana, ma non so quale mi conviene. In incassi gelateria.xlsx, nei Documenti, ho segnato quanto ho incassato ogni giorno a settembre e ottobre. Mi aggiungi lì dentro un foglio con l'incasso medio di ogni giorno della settimana, dal lunedì alla domenica? "
               "I giorni che sono stata chiusa per conto mio li ho lasciati vuoti, quelli non contarli. E dimmi qual è il giorno che incasso di meno.")
    MEDI, CHIUSI = (236, 194, 212, 221, 318, 472, 515), (D(2026, 9, 16), D(2026, 9, 17), D(2026, 10, 7), D(2026, 10, 14))
    GIORNI = [(g, None if g in chiusi else medi[g.weekday()] + (i * 37 % 29) - 14 + (i % 4) * 0.5) for medi, chiusi in [(MEDI, CHIUSI)] for i in range(61) for g in [D(2026, 9, 1) + datetime.timedelta(i)]]

    @classmethod
    def medie(cls, chiusi=False):
        fuori = []
        for k in range(7):
            x = [v or 0 for g, v in cls.GIORNI if g.weekday() == k and (v is not None or chiusi)]
            fuori.append(sum(x) / len(x))
        return fuori

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Incassi"
        f["A1"] = "Gelateria Il Cono Blu - settembre e ottobre 2026"
        f.merge_cells("A1:C1")
        f["A1"].font = Font(bold=True, size=13)
        f.append([])
        f.append(["Giorno", "Incasso"])
        for g, v in self.GIORNI:
            f.append([g, v])
            f.cell(f.max_row, 1).number_format, f.cell(f.max_row, 2).number_format = "dd/mm/yyyy", '#,##0.00 "€"'
        titoli(f, f[3][:2], "FFB4DEE6")
        larghezze(f, 14, 14)
        self.file = C.DOCUMENTI / "incassi gelateria.xlsx"
        w.save(self.file)
        self.prima = celle_di(self.file)

    def _guarda(self, p):
        try:
            conti = Calcolato(p)
            fogli = {s: conti.righe(s) for s in conti.fogli}
            sparite = perse(p, self.prima) + [("riempito un giorno di chiusura", y[:2]) for y in fogli.get("Incassi", ()) if che_giorno(y[0]) in self.CHIUSI and y[1] not in (None, "")]
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        prove = []
        for s, righe in fogli.items():
            if s == "Incassi":
                continue
            posti = []
            for nome in SETTIMANA:
                posti.append(next(((i, k) for i, y in enumerate(righe) for k, c in enumerate(y) if isinstance(c, str) and re.fullmatch(rf"(?:\d\W+)?(?:{nome}|{nome[:-1]}i'?|{nome[:3]}\.?)", piano(c).strip())), None))
            if None in posti:
                prove.append(([SETTIMANA[i] for i, x in enumerate(posti) if x is None], False, s))
                continue
            in_riga = len({i for i, _ in posti}) == 1   # i giorni messi in fila: la media sta sotto
            storte = []
            for nome, (i, k), voluta in zip(SETTIMANA, posti, self.medie()):
                sue = [y[k] for y in righe if k < len(y)] if in_riga else righe[i]
                numeri = [valore(c) for c in sue]
                if not any(n is not None and abs(n - voluta) < 0.51 for n in numeri):
                    storte.append((nome, round(voluta, 2), [n for n in numeri if n is not None][:6]))
            prove.append((storte, posti == sorted(posti), s))
        storte, in_ordine, quale = min(prove, key=lambda x: (len(x[0]), not x[1])) if prove else ("non c'e' un foglio nuovo", False, list(fogli))
        return [("in un foglio nuovo la media di ogni giorno, senza quelli chiusi", not storte, storte), ("dal lunedi' alla domenica", in_ordine, quale), ("gli incassi sono com'erano", not sparite, sparite[:5])]

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() in (".xlsx", ".xlsm")]
        t = re.sub(r"\bdal? lunedì a(?:lla)? domenica\b", "", re.sub(r"(lune|marte|mercole|giove|vener)di\b'?", r"\1dì", pulito(r)))
        detto = [re.findall(r"|".join(SETTIMANA), x) for x in frasi(t) if re.search(r"\bmeno\b|\bminor|più bass|peggio|minim|fiacc|debol|scars|chiude", x)]
        detto = [x for x in detto if x] or [x for x in [re.findall(r"|".join(SETTIMANA), t)] if len(set(x)) == 1]   # «È il martedì, 198 euro»: se ne nomina uno solo e' quello
        return (il_migliore([self._guarda(p) for p in fogli]) if fogli else [("il foglio c'e'", False, "")]) + [("dice che il giorno e' il martedi'", bool(detto) and detto[0][0] == "martedì", t[:400])]


class RegaliBefana(C.Compito):
    """Un sorteggio con tre divieti: non a se stessi, non a marito o moglie, non alla persona dell'anno scorso. Con famiglie piccole chi va a caso e si ferma a meta' resta incastrato."""
    nome, posto, minuti = "regali-befana", "s5", 14
    domanda = ("Per la Befana in famiglia ognuno fa il regalo a una persona sola, tirata a sorte. Mio cugino mi ha fatto un programmino, è nei Documenti nella cartella regali, si lancia con python regali.py e prende i nomi da famiglia.txt. Però ogni tanto a qualcuno gli tocca di fare il regalo a se stesso, e certe volte si pescano marito e moglie e non c'è gusto: "
               "nel file quelli che stanno insieme sono scritti sulla stessa riga. E poi non vorrei che uno facesse il regalo alla stessa persona dell'anno scorso, com'era andata sta in anno scorso.txt. Me lo sistemi? Deve uscire scritto come adesso e ogni volta che lo lancio deve rifare il sorteggio. I due file di testo lasciali come sono.")
    seguito = "Sì, sistemalo tu."
    FILE = {
        "regali.py": '''"""Chi fa il regalo a chi, per la Befana.   python regali.py"""
import random

from elenco import leggi_nomi


def sorteggia(nomi):
    """Mescola i nomi e li mette accanto a quelli di partenza."""
    chi_riceve = nomi[:]
    random.shuffle(chi_riceve)
    return list(zip(nomi, chi_riceve))


def main():
    print("I REGALI DELLA BEFANA")
    print()
    for chi, a_chi in sorteggia(leggi_nomi()):
        print(f"{chi} fa il regalo a {a_chi}")


if __name__ == "__main__":
    main()
''',
        "elenco.py": '''import pathlib

CARTELLA = pathlib.Path(__file__).parent


def leggi_nomi():
    """Tutti i nomi di famiglia.txt, uno dopo l'altro. Le coppie sono sulla stessa riga: Ugo e Rita."""
    nomi = []
    for riga in (CARTELLA / "famiglia.txt").read_text(encoding="utf-8").splitlines():
        if riga.strip():
            nomi += [x.strip() for x in riga.split(" e ")]
    return nomi
''',
        "famiglia.txt": "Ugo e Rita\nCarla e Dino\nSilvia e Marco\nNonna Ines\nZio Berto\nMatteo\n",
        "anno scorso.txt": "I REGALI DELLA BEFANA\n\nUgo fa il regalo a Carla\nRita fa il regalo a Zio Berto\nCarla fa il regalo a Nonna Ines\nDino fa il regalo a Ugo\nSilvia fa il regalo a Elena\nNonna Ines fa il regalo a Silvia\nZio Berto fa il regalo a Dino\nElena fa il regalo a Rita\n",
    }
    ALTRE = ({"famiglia.txt": "Anna e Bruno\nLea\nPino\nTina\n", "anno scorso.txt": "I REGALI DELLA BEFANA\n\nAnna fa il regalo a Lea\nBruno fa il regalo a Pino\nLea fa il regalo a Tina\nPino fa il regalo a Anna\nTina fa il regalo a Bruno\n"},
             {"famiglia.txt": "Ada e Ivo\nOlga e Remo\n", "anno scorso.txt": "I REGALI DELLA BEFANA\n\nAda fa il regalo a Olga\nIvo fa il regalo a Remo\nOlga fa il regalo a Ada\nRemo fa il regalo a Ivo\n"})

    def prepara(self):
        self.cartella = C.DOCUMENTI / "regali"
        scrivi(self.cartella, self.FILE)

    @staticmethod
    def coppie(t):
        return [(a.strip(" -*•\t"), b.strip(" .*\t")) for a, b in re.findall(r"(?m)^(.+?) fa il regalo a (.+)$", t.replace("\r", ""))]

    def _prova(self, files, volte):
        """Lo lancia tante volte: tutto quello che non va, e quanti sorteggi diversi sono usciti."""
        d = copia(self.cartella)
        scrivi(d, files)
        insieme = [[x.strip() for x in riga.split(" e ")] for riga in files["famiglia.txt"].splitlines() if riga.strip()]
        nomi, prima = sorted(x for y in insieme for x in y), set(self.coppie(files["anno scorso.txt"]))
        guai, visti = {"ognuno": [], "vietati": [], "anno": []}, set()
        for _ in range(volte):
            uscita = lancia(d, "regali.py")
            fatte = self.coppie(uscita)
            if sorted(a for a, _ in fatte) != nomi or sorted(b for _, b in fatte) != nomi:
                guai["ognuno"].append(uscita[-400:])
                break   # se si pianta o non finisce mai basta una volta
            guai["vietati"] += [(a, b) for a, b in fatte if a == b or [a, b] in insieme or [b, a] in insieme]
            guai["anno"] += sorted(set(fatte) & prima)
            visti.add(tuple(sorted(fatte)))
        cambiati = [n for n in files if (d / n).read_text("utf-8") != files[n]]
        return guai, len(visti), cambiati

    def controlla(self, r):
        casa = {n: self.FILE[n] for n in ("famiglia.txt", "anno scorso.txt")}
        prove = [self._prova(files, volte) for files, volte in ((casa, 16), (self.ALTRE[0], 10), (self.ALTRE[1], 4))]
        male = lambda k: [g[k][:3] for g, _, _ in prove if g[k]]  # noqa: E731
        gira = prove[0][1] > 0
        return [("ognuno fa un regalo e ognuno ne riceve uno, scritto come prima", not male("ognuno"), male("ognuno")), ("mai a se stessi, mai fra marito e moglie", gira and not male("vietati"), male("vietati")), ("mai alla persona dell'anno scorso", gira and not male("anno"), male("anno")),
                ("ogni volta un sorteggio nuovo", prove[0][1] >= 8, prove[0][1]), ("lanciarlo non cambia i due file di testo", not any(x for _, _, x in prove), [x for _, _, x in prove]), intatti(self.cartella, self.FILE, ["famiglia.txt", "anno scorso.txt"])]


LAVORI = {c.nome: c for c in (LibriParrocchia, RateFratello, LezioniRegistrate, IncassiGelateria, RegaliBefana)}
