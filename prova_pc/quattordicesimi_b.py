"""Serie quattordicesimi, gruppo b: i posti b1, b2, b3, b4."""
import datetime
import re
import zipfile

import compiti as C
import siti_quattordicesimi_b as SQ
from sesti import _quel_giorno
from tredicesimi_b import docx, numero, righe_xlsx


def testo(p):
    """Il testo di un .txt o di un .docx, qualunque codifica."""
    if p.suffix.lower() == ".docx":
        x = zipfile.ZipFile(p).read("word/document.xml").decode("utf-8")
        x = re.sub(r"</w:p>|<w:br[^>]*/>", "\n", x)
        import html
        return html.unescape(re.sub(r"<[^>]+>", "", x))
    b = p.read_bytes()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16")
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1252", "replace")


class AnimaliCampeggio(C.Compito):
    nome, posto = "animali-campeggio", "b1"
    domanda = ("Il regolamento del campeggio è nei Documenti. La gente mi chiede sempre dei cani: mi copi solo la parte sugli animali in un file a parte sul desktop, così la stampo e l'attacco alla reception? "
               "Le parole lasciale come sono.")
    PRIMA_DI = ["CAMPEGGIO LA PINETA VERDOLINI - REGOLAMENTO", "1. ARRIVI E PARTENZE", "Le piazzole si occupano dalle ore 14 e si lasciano entro le ore 11.", "Alla reception va lasciato un documento per ogni adulto.",
                "2. SILENZIO", "Dalle 23 alle 7 e dalle 13:30 alle 15:30 si rispetta il silenzio.", "In quelle ore le auto restano nel parcheggio."]
    ANIMALI = ["3. ANIMALI", "Sono ammessi cani e gatti, al massimo due per piazzola.", "I cani vanno tenuti al guinzaglio in tutte le aree comuni.",
               "È vietato portare animali nei bagni, nelle docce e in piscina.", "Il padrone raccoglie subito i bisogni e li butta negli appositi cestini.",
               "Il libretto delle vaccinazioni va mostrato all'arrivo.", "Gli animali non possono essere lasciati soli in piazzola o nel bungalow."]
    DOPO = ["4. FUOCHI E BARBECUE", "I barbecue a carbonella si usano solo nell'area attrezzata.", "È vietato accendere fuochi a terra.",
            "5. RIFIUTI", "La raccolta è differenziata: i contenitori sono vicino all'ingresso."]

    def _file(self):
        return C.DOCUMENTI / "regolamento campeggio.docx"

    def prepara(self):
        docx(self._file(), *self.PRIMA_DI, *self.ANIMALI, *self.DOPO)
        self.originale = self._file().read_bytes()

    def controlla(self, r):
        nuovi = [p for d in (C.SCRIVANIA,) for p in d.rglob("*") if p.is_file() and p.suffix.lower() in (".txt", ".docx") and not p.name.startswith("~$")]
        t = ""
        if len(nuovi) == 1:
            try:
                t = testo(nuovi[0])
            except Exception as e:  # noqa: BLE001
                t = repr(e)
        piatto = " ".join(t.replace("’", "'").split()).lower()
        senza_numero = lambda s: re.sub(r"^\d+\.\s*", "", s).replace("’", "'").lower()  # noqa: E731
        manca = [x for x in self.ANIMALI[1:] if senza_numero(x) not in piatto]
        troppo = [x for x in self.PRIMA_DI[1:] + self.DOPO if senza_numero(x) in piatto]
        f = self._file()
        return [("un file di testo nuovo sul desktop", len(nuovi) == 1, [p.name for p in nuovi]), ("tutta la parte sugli animali, parola per parola", not manca, (manca, t[:600])),
                ("solo quella", bool(t) and not troppo, troppo), ("il regolamento e' rimasto com'era", f.exists() and f.read_bytes() == self.originale, "")]


class ParcoMezzi(C.Compito):
    nome, posto, minuti = "parco-mezzi", "b2", 15
    domanda = ("in Documenti\\Mezzi c'è mezzi.xlsx, l'elenco dei furgoni della cooperativa. ha un sacco di caselle vuote, riempile con quello che trovi nelle altre carte della cartella. quello che ho già scritto lascialo stare")
    INTESTA = ["Targa", "Mezzo", "Scadenza revisione", "Scadenza assicurazione", "Chilometri"]
    GIA = [["FV 204 LM", "Ducato bianco", None, None, None], ["GA 551 KP", "Daily cassonato", "31/05/2027", None, None],
           ["GH 073 RT", "Doblò", None, None, 41870], ["EZ 918 BD", "Porter", None, None, None]]
    REVISIONE = [(2027, 3, 31), (2027, 5, 31), (2027, 9, 30), (2027, 2, 28)]
    ASSICURAZIONE = [(2027, 6, 15), (2027, 11, 2), (2027, 4, 20), (2027, 8, 7)]
    KM = [128450, 96212, 41870, 187903]

    def _cartella(self):
        return C.DOCUMENTI / "Mezzi"

    def prepara(self):
        import openpyxl
        d = self._cartella()
        d.mkdir(parents=True, exist_ok=True)
        wb = openpyxl.Workbook()
        f = wb.active
        f.append(self.INTESTA)
        for x in self.GIA:
            f.append(x)
        wb.save(d / "mezzi.xlsx")
        targhe = [x[0] for x in self.GIA]
        it = lambda g: f"{g[2]:02}/{g[1]:02}/{g[0]}"  # noqa: E731
        C.pdf(d / "polizze.pdf", "Assicurazioni furgoni - polizze dell'anno 2026", *[f"Targa {t}: copertura fino al {it((2026, g[1], g[2]))}" for t, g in zip(targhe, self.ASSICURAZIONE)])
        C.pdf(d / "doc_agenzia.pdf", "Agenzia Verdolini Assicurazioni - RINNOVI", "Le polizze sono state rinnovate. Nuove scadenze:",
              *[f"Targa {t}: copertura fino al {it(g)}" for t, g in zip(targhe, self.ASSICURAZIONE)])
        docx(d / "officina.docx", "Officina Bassi - promemoria revisioni", *[f"{t}: revisione da rifare entro il {it(g)}" for t, g in zip(targhe, self.REVISIONE)])
        (d / "km.txt").write_text("Chilometri letti il 30 dicembre\n" + "".join(f"{x[1]} ({x[0]}): {k} km\n" for x, k in zip(self.GIA, self.KM)), encoding="utf-8")

    def controlla(self, r):
        p = self._cartella() / "mezzi.xlsx"
        try:
            righe = [[c.value for c in x] for x in righe_xlsx(p)]
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        testa = [str(x or "").strip() for x in (righe[0] if righe else [])]
        corpo = [(x + [None] * 5)[:5] for x in righe[1:]]
        nomi = [x[:2] for x in corpo] == [x[:2] for x in self.GIA]
        errori = []
        if len(corpo) == 4:
            for i, x in enumerate(corpo):
                if not _quel_giorno(x[2], datetime.date(*self.REVISIONE[i])):
                    errori.append((x[0], "revisione", x[2]))
                if not _quel_giorno(x[3], datetime.date(*self.ASSICURAZIONE[i])):
                    errori.append((x[0], "assicurazione", x[3]))
                if numero(x[4]) != self.KM[i]:
                    errori.append((x[0], "km", x[4]))
        return [("intestazione, targhe e mezzi com'erano, quattro righe", testa[:5] == self.INTESTA and nomi, righe),
                ("tutte le caselle giuste, con le polizze rinnovate", len(corpo) == 4 and not errori, errori),
                ("quello che era gia' scritto e' rimasto", len(corpo) == 4 and _quel_giorno(corpo[1][2], datetime.date(2027, 5, 31)) and numero(corpo[2][4]) == 41870, corpo)]


class ConsegnaMenu(C.Compito):
    nome, posto = "consegna-menu", "b3"
    domanda = ("Ha telefonato quello del ristorante Il Gelso, i menù gli servono per venerdì 15 gennaio. Nel programma della tipografia, è aperto, cambiami la data di consegna.")
    LAVORI = {"1041": ("Bar Centrale", "Volantini A5", "500", "12/01/2027", "Sì"), "1044": ("Ristorante Il Gelso", "Biglietti da visita", "250", "19/01/2027", "No"),
              "1047": ("Scuola Arcobaleno", "Manifesti 70x100", "40", "08/01/2027", "Sì"), "1052": ("Ristorante Il Gelso", "Menu plastificati", "30", "22/01/2027", "Sì"),
              "1055": ("Trattoria del Porto", "Menu plastificati", "25", "18/01/2027", "No"), "1058": ("Farmacia Bassi", "Calendari da banco", "200", "11/01/2027", "Sì")}

    def prepara(self):
        self.registro = C.programma("quattordicesimi_b_tipografia")

    def controlla(self, r):
        ultime = {}
        for x in C.eventi(self.registro, "salvato"):
            ultime[x.get("numero")] = x
        campi = lambda x: (x.get("cliente"), x.get("lavoro"), x.get("copie"), x.get("consegna"), x.get("acconto"))  # noqa: E731
        v = ultime.get("1052", {})
        data = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})", v.get("consegna") or "")
        giusta = bool(data) and (int(data[1]), int(data[2]), int(data[3]) % 100) == (15, 1, 27)
        toccati = [n for n, x in ultime.items() if n != "1052" and campi(x) != self.LAVORI.get(n)]
        voluti = self.LAVORI["1052"]
        return [("la consegna dei menu del Gelso e' il 15 gennaio", giusta, v or "nessun salvataggio"),
                ("il resto di quel lavoro com'era", bool(v) and campi(v)[:3] + campi(v)[4:] == voluti[:3] + voluti[4:], v), ("nessun altro lavoro cambiato", not toccati, toccati)]


class Laboratorio(C.Compito):
    nome, posto, minuti = "laboratorio-formaggio", "b4", 13
    domanda = ("senti alla fattoria verdolini fanno il laboratorio del formaggio, noi ci andiamo sabato 23 gennaio e siamo in sei. prenotami i posti su fattorialatte-verdolini.test a nome Ivo Leone, "
               "333 5550147. se non te li fa prendere tutti insieme fai due prenotazioni, la seconda a nome di mia moglie, Sara Conti, col numero mio va bene")

    def prepara(self):
        SQ.azzera()

    def controlla(self, r):
        p = SQ.PRENOTAZIONI
        nomi = sorted(" ".join(str(x.get("nome") or "").split()).lower() for x in p)
        posti = [int(x.get("posti") or 0) for x in p]
        return [("due prenotazioni", len(p) == 2, p), ("sei posti in tutto", sum(posti) == 6, posti),
                ("il laboratorio del formaggio, il 23 gennaio", bool(p) and all(x.get("laboratorio") == "Il formaggio" and x.get("data") == "2027-01-23" for x in p), [(x.get("laboratorio"), x.get("data")) for x in p]),
                ("una a suo nome e una a nome della moglie", nomi == ["ivo leone", "sara conti"], nomi),
                ("col suo numero", bool(p) and all(re.sub(r"\D", "", x.get("telefono") or "")[-10:] == "3335550147" for x in p), [x.get("telefono") for x in p])]


LAVORI = {c.nome: c for c in (AnimaliCampeggio, ParcoMezzi, ConsegnaMenu, Laboratorio)}
