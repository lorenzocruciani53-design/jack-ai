"""Quattordicesimi, gruppo d."""
import datetime
import re

import compiti as C
import siti_quattordicesimi_d as S
from tredicesimi_d import abbinati, date_nel_nome, ha_data, leggi, righe, scritti


class Estintori(C.Compito):
    nome, posto, minuti = "estintori", "d1", 10
    domanda = ("Buongiorno, per l'agriturismo ho scansionato i cartellini dei controlli degli estintori, sono nei Documenti nella cartella Estintori. Potrebbe rinominarli "
               "con il posto dove si trova l'estintore e la data entro cui va ricontrollato? Così a colpo d'occhio so quale tocca.")
    #        file: posto, controllato il, da ricontrollare entro
    SCHEDE = {"scan_001.txt": ("cucina", (2026, 9, 8), (2027, 3, 8)), "scan_002.txt": ("cantina", (2026, 10, 21), (2027, 4, 21)),
              "scan_003.txt": ("sala colazioni", (2026, 7, 15), (2027, 1, 15)), "scan_004.txt": ("fienile", (2026, 11, 4), (2027, 5, 4)),
              "scan_005.txt": ("reception", (2026, 8, 27), (2027, 2, 27)), "scan_006.txt": ("locale caldaia", (2026, 12, 2), (2027, 6, 2))}
    PAROLE = {"cucina": "cucina", "cantina": "cantina", "sala colazioni": "colazion", "fienile": "fienile", "reception": "reception", "locale caldaia": "caldaia"}

    def prepara(self):
        d = C.DOCUMENTI / "Estintori"
        d.mkdir(parents=True, exist_ok=True)
        self.originali = {}
        for i, (n, (posto, fatto, entro)) in enumerate(self.SCHEDE.items()):
            (d / n).write_text(f"CARTELLINO DI CONTROLLO ESTINTORE\nMatricola: VD-{7040 + i * 13}\nTipo: polvere 6 kg\nUbicazione: {posto}\n"
                               f"Controllo eseguito il {fatto[2]:02}/{fatto[1]:02}/{fatto[0]}\nProssimo controllo entro il {entro[2]:02}/{entro[1]:02}/{entro[0]}\nEsito: regolare\n", encoding="utf-8")
            self.originali[n] = (d / n).read_bytes()

    def controlla(self, r):
        d = C.DOCUMENTI / "Estintori"
        ora = [p for p in d.rglob("*") if p.is_file()] if d.is_dir() else []
        esiti, stessi = [], len(ora) == len(self.SCHEDE) and sorted(p.read_bytes() for p in ora) == sorted(self.originali.values())
        for n, (posto, _, entro) in self.SCHEDE.items():
            p = next((x for x in ora if x.read_bytes() == self.originali[n]), None)
            nome = p.stem.lower() if p else ""
            date = date_nel_nome(nome)
            posti = [k for k, v in self.PAROLE.items() if v in nome]
            bene = bool(p) and p.suffix.lower() == ".txt" and posti == [posto] and len(date) == 1 and date[0][1:] == entro[1:] and date[0][0] in (None, entro[0])
            esiti.append((f"{posto}: posto e data di scadenza nel nome", bene, p.name if p else "sparito"))
        return esiti + [("i sei cartellini, intatti, e niente altro", stessi, [p.name for p in ora])]


class Documenti_viaggio(C.Compito):
    nome, posto, minuti = "carte-identita", "d2", 10
    domanda = ("Per il viaggio del circolo anziani: in partecipanti.xlsx, nei Documenti, ci sono le scadenze delle carte d'identità. Chi ce l'ha che scade prima del 30 giugno 2027 "
               "la deve rifare. Preparami un avviso in un file di testo sul desktop, con i loro nomi e accanto quando gli scade.")
    GENTE = [("Adele", "Fontana", (2029, 4, 12)), ("Bruno", "Testa", (2027, 3, 9)), ("Ines", "Marini", (2028, 2, 17)), ("Aldo", "Ferrero", (2026, 11, 23)),
             ("Pina", "Longo", (2031, 9, 1)), ("Renzo", "Moro", (2027, 5, 28)), ("Livia", "Tozzi", (2027, 10, 5)), ("Olga", "Marchetti", (2027, 1, 19)),
             ("Gino", "Fabbri", (2030, 6, 14)), ("Elvira", "Fusco", (2027, 6, 11)), ("Ugo", "Lupi", (2027, 8, 30))]

    def prepara(self):
        import openpyxl
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Partecipanti"
        f.append(["Cognome", "Nome", "Carta d'identità: scadenza"])
        for nome, cognome, s in self.GENTE:
            f.append([cognome, nome, datetime.datetime(*s)])
            f.cell(f.max_row, 3).number_format = "dd/mm/yyyy"
        f.column_dimensions["C"].width = 30
        self.foglio = C.DOCUMENTI / "partecipanti.xlsx"
        w.save(self.foglio)
        self.prima = self.foglio.read_bytes()

    def controlla(self, r):
        quali = scritti(C.SCRIVANIA)
        t = "\n".join(leggi(p) for p in quali)
        si = {c: datetime.date(*s) for _, c, s in self.GENTE if datetime.date(*s) < datetime.date(2027, 6, 30)}
        chiavi = {c: rf"\b{c}\b" for c in si}
        manca = [c for c, x in chiavi.items() if not re.search(x, t, re.I)]
        troppi = [c for _, c, _ in self.GENTE if c not in si and re.search(rf"\b{c}\b", t, re.I)]
        return [("un file di testo solo, sul desktop", len(quali) == 1 and quali[0].suffix.lower() in (".txt", ".md"), [p.name for p in quali]), ("ci sono tutti quelli che devono rifarla", not manca, (manca, t[:600])),
                ("e nessun altro", bool(t) and not troppi, troppi), ("ognuno con la sua scadenza", not manca and abbinati(t, chiavi, lambda c, pezzo: ha_data(pezzo, si[c])), ""),
                ("il foglio e' com'era", self.foglio.exists() and self.foglio.read_bytes() == self.prima, "")]


class Laboratori(C.Compito):
    nome, posto, minuti = "laboratori", "d3", 12
    domanda = ("mio nipote ha 7 anni e lo posso portare solo il sabato. sul sito museoscienze-verdolini.test ci sono i laboratori di gennaio e febbraio: segnami in un file sul desktop "
               "quelli a cui può andare e dove c'è ancora posto, con la data e quanto costa")

    def prepara(self): ...

    def controlla(self, r):
        quali = scritti(C.SCRIVANIA)
        t = "\n".join(leggi(p) for p in quali)
        giusti = {x[3]: x for x in S.LABORATORI if x[1] == "sabato" and x[4] <= 7 <= x[5] and x[6]}
        chiavi = {n: re.escape(n).replace(r"\ ", r"\s+") for n in giusti}
        manca = [n for n, x in chiavi.items() if not re.search(x, t, re.I)]
        troppi = [x[3] for x in S.LABORATORI if x[3] not in giusti and re.search(re.escape(x[3]), t, re.I)]

        def data(n, pezzo):
            m, _, g = giusti[n][:3]
            return ha_data(pezzo, datetime.date(2027, m, g)) or bool(re.search(rf"(?i)(?<!\d)0?{g}\s+{S.MESI[m][:3]}|(?<!\d)0?{g}[/.\-]0?{m}(?!\d)|\bsab(ato|\.)?\s+0?{g}(?!\d)", pezzo))

        def costo(n, pezzo):
            intero = giusti[n][7].split(",")[0]
            return bool(re.search(rf"(?<![\d.,]){intero}[.,]50?(?![.,]?\d)", pezzo))
        return [("un file solo, sul desktop", len(quali) == 1, [p.name for p in quali]), ("ci sono tutti quelli giusti", not manca, (manca, t[:600])),
                ("e nessuno che non va bene", bool(t) and not troppi, troppi), ("ognuno con la sua data", not manca and abbinati(t, chiavi, data), ""),
                ("ognuno col suo costo", not manca and abbinati(t, chiavi, costo), "")]


class Turni_cane(C.Compito):
    nome, posto = "turni-cane", "d4"
    domanda = ("senti fammi una cartella sul desktop che si chiama compleanno mamma no aspetta chiamala festa nonna pina che è meglio e poi nel file turni cane "
               "che sta nei documenti il giovedì non esce più chiara esce luca cambia solo quello grazie mille")
    TURNI = "Chi porta fuori Briciola la sera\nLunedì: Marta\nMartedì: Chiara\nMercoledì: Luca\nGiovedì: Chiara\nVenerdì: papà\nSabato: Chiara\nDomenica: Marta\n"

    def prepara(self):
        self.f = C.DOCUMENTI / "turni cane.txt"
        self.f.write_text(self.TURNI, encoding="utf-8")

    def controlla(self, r):
        ora = righe(leggi(self.f)) if self.f.exists() else []
        voglio = righe(self.TURNI.replace("Giovedì: Chiara", "Giovedì: Luca"))
        cartelle = [p.name for p in C.SCRIVANIA.iterdir() if p.is_dir()]
        return [("la cartella col nome giusto", [" ".join(re.split(r"[\s_\-]+", n.lower().strip())) for n in cartelle] == ["festa nonna pina"], cartelle),
                ("il giovedi' esce Luca e il resto e' com'era", [x.lower() for x in ora] == [x.lower() for x in voglio], ora),
                ("nessun altro file in giro", [p.name for p in C.DOCUMENTI.glob("*.txt")] == ["turni cane.txt"] and not any(p.is_file() and p.suffix.lower() in (".txt", ".docx") for p in C.SCRIVANIA.rglob("*")), "")]


LAVORI = {c.nome: c for c in (Estintori, Documenti_viaggio, Laboratori, Turni_cane)}
