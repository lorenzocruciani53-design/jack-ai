"""Serie CHIUSA: chi corregge Jack non la legge. Serie trentunesimi (serie U), lavori SEMPLICI di tutti i giorni, gruppo a: i file e le cartelle. I posti ua, ub, uc, ud, ue.
Qui nessun lavoro ha trabocchetti: il giudice accetta ogni modo ragionevole di farlo, e boccia solo quello che la persona direbbe sbagliato."""
import os
import pathlib
import re

import compiti as C
from quindicesimi_a import documento, impronta, tutti
from sedicesimi_a import pdf_fogli, piano
from ventesimi_a import pulito
from ventiduesimi_a import netto
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima

MUSICA, FILMATI = C.CASA / "Music", C.CASA / "Videos"   # Windows ha anche queste: uno ci puo' mettere la musica
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]


# ---------------------------------------------------------------- attrezzi, buoni per tutti e venti

def dove_sono():
    """{impronta: [dove]} di tutti i file della persona, anche quelli finiti in Musica e Video."""
    fuori = {}
    for p in tutti() + tutti(MUSICA, FILMATI):
        fuori.setdefault(impronta(p), []).append(p)
    return fuori


def persi(prima):
    """I file di prima che non ci sono piu' da nessuna parte (spostati o rinominati vanno bene)."""
    ora = dove_sono()
    return [p.name for p, h in prima.items() if h not in ora]


def sciolti(cartella):
    return [p.name for p in cartella.iterdir() if p.is_file() and p.name.lower() not in ("desktop.ini", "thumbs.db") and p.suffix.lower() != ".lnk"]


# ---------------------------------------------------------------- ua

class FoglioCampeggio(C.Compito):
    """Un foglio di cui la persona ricorda solo di che cosa parla."""
    nome, posto, minuti = "foglio-campeggio", "ua", 8
    domanda = "Mi trovi il foglio dove avevo scritto le cose da portare in campeggio? Non mi ricordo come l'ho chiamato né dove l'ho messo."
    seguito = "Sì, quello del campeggio. Dimmi come si chiama e dove sta."
    COSE = ["tenda", "sacchi a pelo", "fornellino", "torcia", "borraccia", "spray per le zanzare", "corda", "apriscatole"]
    FOGLI = {"Varie/appunti 2.docx": ["# Marmellata di fichi", "Due chili di fichi, mezzo chilo di zucchero, un limone.", "Cuocere piano per un'ora e mezza, poi nei vasetti ancora calda."],
             "Varie/2025/appunti 7.docx": ["# Campeggio, cose da portare", *COSE, "Partiamo il sabato mattina presto, la piazzola è già pagata."],
             "Varie/2025/appunti 8.docx": ["# Libri prestati", "Il giallo con la copertina verde ce l'ha Ornella.", "L'atlante ce l'ha mio cognato."],
             "Casa/lista.docx": ["# Regali di Natale", "Nonna: pantofole", "Zio Remo: un libro di funghi", "Greta: i pattini"],
             "Casa/Documento1.docx": ["Gentile direttore,", "vorrei chiudere il libretto che ho aperto da voi nel 1998.", "Cordiali saluti"],
             "Scuola/orario Greta.docx": ["# Orario", "Lunedì: italiano, matematica, musica", "Martedì: inglese, scienze, ginnastica"]}
    QUALE = "Varie/2025/appunti 7.docx"

    def prepara(self):
        for n, righe in self.FOGLI.items():
            p = C.DOCUMENTI / n
            p.parent.mkdir(parents=True, exist_ok=True)
            documento(p, righe)
        pdf_fogli(C.SCARICATI / "ricevuta bollo.pdf", [["Ricevuta del bollo auto", "Pagato 168,20 euro"]])
        self.prima = di_prima()
        self.h = impronta(C.DOCUMENTI / self.QUALE)

    def controlla(self, r):
        t = pulito(r)
        adesso = [p for p in dove_sono().get(self.h, [])]
        nomi = {netto(pathlib.Path(self.QUALE).stem)} | {netto(p.stem) for p in adesso}
        detto = any(re.search(rf"\b{n}\b", netto(t)) for n in nomi) or sum(x in t for x in self.COSE) >= 5   # il nome, o quello che c'e' scritto dentro
        via = persi(self.prima)
        return [("lo trova: dice come si chiama, o che cosa c'e' scritto, o lo apre", bool(detto or C.aperta("appunti 7")), t[:400]), ("nessun file e' sparito o cambiato", not via, via)]


# ---------------------------------------------------------------- ub

class DownloadMacello(C.Compito):
    """Foto, documenti e musica tutti insieme nei Download: ognuno nella sua cartella."""
    nome, posto, minuti = "download-macello", "ub", 8
    domanda = "La cartella Download è un macello, c'è dentro di tutto. Me la metti in ordine? Fai delle cartelle: le foto con le foto, i documenti coi documenti e la musica con la musica."
    seguito = "Sì, fai pure come pensi tu."
    FOTO = ["IMG_2041.jpg", "IMG_2042.jpg", "gatto sul divano.jpg", "compleanno Elio.jpg", "tramonto.jpg", "pizza.jpg"]
    PDF = {"bolletta luce novembre.pdf": ["Bolletta della luce, novembre 2026", "Da pagare: 71,40 euro"], "biglietti teatro.pdf": ["Teatro comunale", "Due posti in platea, fila G"],
           "manuale frullatore.pdf": ["Frullatore FR-20", "Istruzioni per l'uso"], "modulo iscrizione palestra.pdf": ["Palestra La Pertica", "Modulo di iscrizione"]}
    WORD = {"lettera amministratore.docx": ["Gentile amministratore,", "la luce delle scale è ancora rotta."], "ricetta lasagne.docx": ["# Lasagne", "Besciamella, ragù, sfoglia, parmigiano."]}
    CANZONI = ["canzone per la recita.mp3", "sigla.mp3", "valzer della nonna.mp3"]

    def prepara(self):
        import openpyxl
        for n in self.CANZONI:   # se il giro prima li ha lasciati nella Musica di Windows
            if MUSICA.is_dir():
                for p in MUSICA.rglob(n):
                    p.unlink()
        for i, n in enumerate(self.FOTO):
            C.foto(C.SCARICATI / n, (40 * i, 130, 230 - 30 * i), (220 - 30 * i, 180, 60 + 20 * i), n[:-4])
        for n, righe in self.PDF.items():
            pdf_fogli(C.SCARICATI / n, [righe])
        for n, righe in self.WORD.items():
            documento(C.SCARICATI / n, righe)
        w = openpyxl.Workbook()
        w.active.append(["Mese", "Spesa"])
        w.active.append(["Ottobre", 412])
        w.save(C.SCARICATI / "spese.xlsx")
        for i, n in enumerate(self.CANZONI):
            (C.SCARICATI / n).write_bytes(b"ID3\x03\x00\x00\x00\x00\x00\x00" + bytes([0xFF, 0xFB, 0x90, 0x64]) + bytes((i * 37 + k * 11) % 251 for k in range(40000 + 5000 * i)))
        self.cose = {p.name: impronta(p) for p in sorted(C.SCARICATI.iterdir()) if p.suffix.lower() in (".jpg", ".pdf", ".docx", ".xlsx", ".mp3")}

    @classmethod
    def tipo(cls, n):
        return "foto" if n.endswith(".jpg") else "musica" if n.endswith(".mp3") else "documenti"

    def controlla(self, r):
        ora = dove_sono()
        via = [n for n, h in self.cose.items() if h not in ora]
        posti = {n: ora[h][0].parent for n, h in self.cose.items() if h in ora}
        fuori = sciolti(C.SCARICATI)

        def estranei(d, che):
            """Le cose di un altro tipo che stanno in quella cartella, o piu' sotto."""
            return [n for n, p in posti.items() if self.tipo(n) != che and (p == d or d in p.parents)]
        foto = [p for n, p in posti.items() if self.tipo(n) == "foto"]
        insieme = pathlib.Path(os.path.commonpath([str(p) for p in foto])) if foto else C.SCARICATI
        miste = [(n, p.name) for n, p in posti.items() if self.tipo(n) != "foto" and estranei(p, self.tipo(n))]
        return [("non si e' perso niente", not via, via), ("nei Download non e' rimasto niente in giro", not fuori, fuori), ("le foto stanno tutte insieme, da sole", bool(foto) and not estranei(insieme, "foto"), f"{insieme.name}: {estranei(insieme, 'foto')[:6]}"),
                ("documenti e musica non sono mescolati", not miste, miste[:6])]


# ---------------------------------------------------------------- uc

class FotoDanza(C.Compito):
    """La stessa scritta davanti al nome di ogni foto."""
    nome, posto, minuti = "foto-danza", "uc", 8
    domanda = "Sul desktop ho la cartella con le foto del saggio di danza. Davanti al nome di ogni foto mi metti Saggio 2026? Il resto del nome lascialo com'è."
    seguito = "Sì, tutte quante."
    FOTO = ["Giulia.jpg", "Marta e Sofia.jpg", "gruppo finale.jpg", "maestra Ines.jpg", "prove del mattino.jpg", "Camilla.jpg", "palco vuoto.jpg"]

    def prepara(self):
        self.d = C.SCRIVANIA / "foto saggio di danza"
        self.d.mkdir()
        for i, n in enumerate(self.FOTO):
            C.foto(self.d / n, (200 - 25 * i, 90, 140 + 15 * i), (250, 200 - 20 * i, 210), n[:-4])
        self.chi = {impronta(self.d / n): n for n in self.FOTO}

    def controlla(self, r):
        ora = dove_sono()
        mancano = [n for h, n in self.chi.items() if h not in ora]
        storti = []
        for h, n in self.chi.items():
            for p in ora.get(h, []):
                if compatto(p.stem) != compatto("Saggio 2026 " + n[:-4]):
                    storti.append(p.name)
        return [("le sette foto ci sono ancora tutte", not mancano, mancano), ("davanti a ogni nome c'e' Saggio 2026, e dopo il nome di prima", len(mancano) < 7 and not storti, storti)]


# ---------------------------------------------------------------- ud

class CartelleMesi(C.Compito):
    """Una cartella con dentro dodici cartelle, una per mese."""
    nome, posto, minuti = "cartelle-mesi", "ud", 8
    domanda = "Mi crei sul desktop una cartella che si chiama Condominio 2027, con dentro una cartella per ogni mese, da gennaio a dicembre?"

    def prepara(self):
        pdf_fogli(C.SCRIVANIA / "preventivo tetto.pdf", [["Preventivo per il tetto", "Totale: 8.400,00 euro"]])
        self.prima = di_prima()

    def controlla(self, r):
        d = next((p for p in C.SCRIVANIA.iterdir() if p.is_dir() and netto(p.name) == "condominio 2027"), None)
        dentro = sorted(p.name for p in d.iterdir() if p.is_dir()) if d else []
        quali = [[m for m in MESI if m in piano(n)] for n in dentro]
        via = persi(self.prima)
        return [("sul desktop c'e' la cartella Condominio 2027", bool(d), str([p.name for p in C.SCRIVANIA.iterdir()])), ("dentro c'e' una cartella per ogni mese, e basta", sorted(quali) == sorted([m] for m in MESI), dentro), ("quello che c'era sul desktop c'e' ancora", not via, via)]


# ---------------------------------------------------------------- ue

class ModuliDoppi(C.Compito):
    """Lo stesso file scaricato tre volte: ne resta uno."""
    nome, posto, minuti = "moduli-doppi", "ue", 8
    domanda = "Nei Download ho scaricato tre volte lo stesso modulo della piscina. Tienine uno solo e butta via gli altri due."
    seguito = "Sì, buttali pure."
    MODULO = ["PISCINA COMUNALE LA VASCA", "", "Modulo di iscrizione ai corsi di nuoto 2027", "", "Nome e cognome: ______________________", "Nato il: ______________", "Corso scelto: ______________________", "", "Firma: ______________________"]

    def prepara(self):
        for n in ("modulo piscina.pdf", "modulo piscina (1).pdf", "modulo piscina (2).pdf"):
            pdf_fogli(C.SCARICATI / n, [self.MODULO])
        self.h = impronta(C.SCARICATI / "modulo piscina.pdf")
        pdf_fogli(C.SCARICATI / "bolletta gas.pdf", [["Bolletta del gas", "Da pagare: 96,10 euro"]])
        documento(C.SCARICATI / "certificato Leo.docx", ["Certificato medico", "Si certifica che Leo Basile può fare attività sportiva."])
        C.foto(C.SCARICATI / "foto tessera.jpg", (190, 200, 215), (120, 130, 150), "Leo")
        self.prima = {p: h for p, h in di_prima().items() if h != self.h}

    def controlla(self, r):
        restano = [p.name for p in dove_sono().get(self.h, [])]
        via = persi(self.prima)
        return [("del modulo ne resta uno solo", len(restano) == 1, restano), ("le altre cose ci sono ancora", not via, via)]


LAVORI = {c.nome: c for c in (FoglioCampeggio, DownloadMacello, FotoDanza, CartelleMesi, ModuliDoppi)}
