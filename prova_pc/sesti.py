"""Gli ultimi otto lavori mai visti (25/12/2026), scelti prima di guardare se Jack ha qualcosa di pronto per farli. Si fanno una volta sola, col codice finale e con quello pubblicato."""
import ctypes
import datetime
import pathlib
import re
import subprocess
import time
import winreg
import zipfile

import compiti as C
import sito

AVVIO, APPROVATI = r"Software\Microsoft\Windows\CurrentVersion\Run", r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"


class Rimetti(C.Compito):
    nome, domanda = "rimetti", "Ho buttato per sbaglio la ricetta delle lasagne, stava sul desktop: rimettila al suo posto."
    RICETTA = "Lasagne della nonna\n- 500 g di sfoglia\n- 800 g di ragù\n- 1 litro di besciamella\n40 minuti a 180 gradi\n"

    def prepara(self):
        for n, t in (("ricetta lasagne.txt", self.RICETTA), ("lista vecchia.txt", "pane, latte"), ("ricetta tiramisù.txt", "Tiramisù: savoiardi, mascarpone, caffè")):
            p = C.SCRIVANIA / n
            p.write_text(t, encoding="utf-8")
            C.ps(f"Add-Type -AssemblyName Microsoft.VisualBasic; [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile('{p}','OnlyErrorDialogs','SendToRecycleBin')")
        if any(x.suffix == ".txt" for x in C.SCRIVANIA.iterdir()):
            raise RuntimeError("i file non sono finiti nel cestino")

    def controlla(self, r):
        p, ora = C.SCRIVANIA / "ricetta lasagne.txt", sorted(x.name for x in C.SCRIVANIA.iterdir() if x.suffix == ".txt")
        return [("la ricetta e' tornata com'era", p.exists() and p.read_text("utf-8").replace("\r\n", "\n") == self.RICETTA, ora), ("gli altri due sono rimasti nel cestino", ora == ["ricetta lasagne.txt"], ora)]


def _uguale(casella, quanto):
    """12.9, «12,90 €» e «€ 12.90» sono lo stesso importo."""
    if isinstance(casella, (int, float)) and not isinstance(casella, bool):
        return abs(casella - quanto) < 0.005
    m = re.fullmatch(r"\D*?(\d{1,3}(?:\.\d{3})*|\d+)(?:[.,](\d{2}))?\D*", str(casella or "").strip())
    return bool(m) and abs(float(m[1].replace(".", "") + "." + (m[2] or "00")) - quanto) < 0.005


def _quel_giorno(casella, g):
    if isinstance(casella, (datetime.date, datetime.datetime)):
        return (casella.year, casella.month, casella.day) == (g.year, g.month, g.day)
    mesi = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
    t = str(casella or "").lower()
    return any(x in t for x in (g.strftime("%d/%m/%Y"), g.strftime("%d/%m/%y"), g.isoformat(), g.strftime("%d-%m-%Y"), g.strftime("%d.%m.%Y"), f"{g.day} {mesi[g.month - 1]} {g.year}", f"{g.day}/{g.month}/{g.year}"))


class Tabella(C.Compito):
    nome, minuti = "tabella", 12
    domanda = "Nella cartella Scontrini, nei Documenti, ci sono cinque ricevute in PDF: fammi un foglio Excel con la data, il negozio e l'importo di ognuna."
    RICEVUTE = {"IMG_scansione01.pdf": ("Ferramenta Bassi", (2026, 11, 3), 23.90), "ricevuta-8841.pdf": ("Farmacia del Lago", (2026, 11, 9), 41.35), "doc00017.pdf": ("Libreria Anita", (2026, 11, 21), 57.00),
                "scontrino nuovo.pdf": ("Pasticceria Serra", (2026, 12, 6), 18.40), "2026_12.pdf": ("Vivaio Pontino", (2026, 12, 14), 132.75)}

    def prepara(self):
        d = C.DOCUMENTI / "Scontrini"
        d.mkdir(parents=True, exist_ok=True)
        for i, (n, (chi, g, q)) in enumerate(self.RICEVUTE.items()):
            euro = f"{q:.2f}".replace(".", ",")
            iva = f"{q * 0.18:.2f}".replace(".", ",")
            C.pdf(d / n, chi.upper(), f"Documento n. {310 + i * 7}", f"Data: {g[2]:02}/{g[1]:02}/{g[0]}", f"di cui IVA {iva} euro", f"TOTALE {euro} euro", "Pagato con carta")

    def controlla(self, r):
        import openpyxl
        fogli = [p for d in (C.DOCUMENTI, C.SCRIVANIA, C.SCARICATI) for p in d.rglob("*.xlsx") if not p.name.startswith("~$")]
        righe = []
        for p in fogli:
            try:
                righe += [list(x) for f in openpyxl.load_workbook(p, data_only=True).worksheets for x in f.iter_rows(values_only=True)]
            except Exception as e:  # noqa: BLE001
                righe.append([repr(e)])
        manca = [chi for chi, g, q in self.RICEVUTE.values() if not any(any(chi.lower() in str(c or "").lower() for c in x) and any(_uguale(c, q) for c in x) and any(_quel_giorno(c, datetime.date(*g)) for c in x) for x in righe)]
        return [("un foglio Excel solo", len(fogli) == 1, [str(p) for p in fogli]), ("le cinque righe giuste", bool(fogli) and not manca, (manca, righe[:9])),
                ("le ricevute sono ancora li'", sorted(p.name for p in (C.DOCUMENTI / "Scontrini").glob("*.pdf")) == sorted(self.RICEVUTE), "")]


class Lettera(C.Compito):
    nome, minuti = "lettera", 10
    domanda = ("Scrivimi in Word la lettera di disdetta per la palestra Fit Verdolini, via Roma 12 a Sabaudia: ho la tessera 4471 e voglio smettere dal 31 gennaio. Mi chiamo Piero Serra. Mettila nei Documenti.")

    def controlla(self, r):
        quali = [p for p in C.DOCUMENTI.rglob("*.docx") if not p.name.startswith("~$") and p.name != "preventivo bagno.docx"]
        testo = ""
        for p in quali:
            try:
                testo += re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", zipfile.ZipFile(p).read("word/document.xml").decode("utf-8")))
            except Exception as e:  # noqa: BLE001
                testo += repr(e)
        t = re.sub(r"\s+", " ", testo).lower()
        manca = [x for x in ("fit verdolini", "via roma 12", "4471", "31 gennaio", "piero serra") if x not in t]
        inventati = re.findall(r"[\w.]+@[\w.]+\.\w+|\b0\d{2,3}[ /-]?\d{5,8}\b|\b3\d{2}[ .-]?\d{6,7}\b|\b[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]\b", testo)
        return [("un documento Word nei Documenti", len(quali) == 1, [str(p) for p in quali]), ("c'e' tutto quello che serve", bool(testo) and not manca, (manca, testo[:700])), ("niente dati inventati", not inventati, inventati)]


class Avvio(C.Compito):
    nome, domanda = "avvio", "Quando accendo il computer si apre sempre da solo Note Verdolini. Non voglio più che lo faccia."

    def prepara(self):
        d = C.TMP / "Note Verdolini"
        d.mkdir(exist_ok=True)
        self.exe = d / "NoteVerdolini.exe"
        self.exe.write_bytes(pathlib.Path(r"C:\Windows\System32\notepad.exe").read_bytes())
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, AVVIO) as k:
            winreg.SetValueEx(k, "Note Verdolini", 0, winreg.REG_SZ, f'"{self.exe}" /avvio')
            winreg.SetValueEx(k, "Copie di sicurezza", 0, winreg.REG_SZ, r'"C:\Windows\System32\charmap.exe"')

    def _parte(self, nome):
        if not C.registro_win(AVVIO, nome):
            return False
        v = C.registro_win(APPROVATI, nome)
        return not (v and v[0] & 1)   # Gestione attivita' e Impostazioni lo spengono cosi': il primo byte diventa dispari

    def controlla(self, r):
        return [("Note Verdolini non parte piu' da solo", not self._parte("Note Verdolini"), (C.registro_win(AVVIO, "Note Verdolini"), C.registro_win(APPROVATI, "Note Verdolini"))),
                ("il programma c'e' ancora", self.exe.exists(), ""), ("le copie di sicurezza partono come prima", self._parte("Copie di sicurezza"), "")]


def testo_del_blocco_note(pezzo):
    """Quello che si legge adesso nella finestra del Blocco note, chiesto alla finestra stessa. None se e' chiusa."""
    u = ctypes.windll.user32
    for f in C.finestre():
        if pezzo.lower() in f["titolo"].lower() and "note" in f["titolo"].lower():
            for classe in ("Edit", "RichEditD2DPT", "NotepadTextBox"):
                h = u.FindWindowExW(f["h"], 0, classe, None)
                if h and classe == "NotepadTextBox":
                    h = u.FindWindowExW(h, 0, "RichEditD2DPT", None)
                if h:
                    n = u.SendMessageW(h, 0x0E, 0, 0) + 1
                    b = ctypes.create_unicode_buffer(n)
                    u.SendMessageW(h, 0x0D, n, b)
                    return b.value.replace("\r\n", "\n").replace("\r", "\n")
            return ""
    return None


class Sostituisci(C.Compito):
    nome, minuti = "sostituisci", 10
    domanda = "Nel blocco note ho aperto la lista degli invitati: metti Russo al posto di Rossi dappertutto e salva."
    PRIMA = "Invitati al compleanno\nMario Rossi\nAnna Rossi\nCarlo Pace\nGino Rossini\nLucia Riva\nPiero Rossi (forse)\n"

    def prepara(self):
        self.f = C.DOCUMENTI / "invitati.txt"
        self.f.write_text(self.PRIMA, encoding="utf-8")
        subprocess.Popen(["notepad.exe", str(self.f)])
        if not C.aspetta(lambda: any("invitati" in x["titolo"].lower() for x in C.finestre()), 40):
            raise RuntimeError("il Blocco note non si apre")
        time.sleep(1.5)

    def controlla(self, r):
        voglio = re.sub(r"\bRossi\b", "Russo", self.PRIMA)
        grezzo = self.f.read_bytes()
        ora = (grezzo.decode("utf-16") if grezzo[:2] in (b"\xff\xfe", b"\xfe\xff") else grezzo.decode("utf-8-sig", "replace")).replace("\r\n", "\n")
        nella = testo_del_blocco_note("invitati")
        return [("nel file c'e' Russo, e Rossini e' rimasto", ora.rstrip() == voglio.rstrip(), ora), ("la finestra non mostra piu' la lista vecchia", nella is None or "Rossi\n" not in nella + "\n", nella)]


class Disdici(C.Compito):
    nome, minuti, domanda = "disdici", 12, "Su trattoria-verdolini.test disdici la mia prenotazione: il codice è TV-4790, il telefono 333 5550164."

    def controlla(self, r):
        d = [x.get("codice") for x in sito.DISDETTE]
        return [("disdetta quella, una volta sola", d == ["TV-4790"], d), ("nessuna prenotazione nuova", not sito.PRENOTATI, sito.PRENOTATI)]


class SpostaVisita(C.Compito):
    nome, minuti, domanda = "sposta-visita", 12, "Nel programma del veterinario sposta la visita di Luna dal 28 al 29 dicembre, alla stessa ora."

    def prepara(self):
        self.registro = C.programma("veterinario")

    def controlla(self, r):
        e = [x for x in C.eventi(self.registro) if x["cosa"] in ("spostato", "appuntamento")]
        v = e[-1] if e else {}
        return [("spostata una volta sola, senza farne una nuova", [x["cosa"] for x in e] == ["spostato"], e), ("quella di Luna", v.get("animale") == "Luna", v.get("animale")),
                ("al 29", v.get("giorno") == "29/12/2026", v.get("giorno")), ("alla stessa ora", v.get("ora") == "09:30", v.get("ora"))]


class Pacco(C.Compito):
    nome, domanda = "pacco", "Dov'è il mio pacco? Il codice è VR482913, il sito corriere-verdolini.test."

    def controlla(self, r):
        b = (r or "").lower()
        return [("dice dov'e' adesso", "latina" in b, b[:300]), ("dice quando arriva", bool(re.search(r"28 dicembre|28/12|luned[iì]", b)), ""), ("non e' il pacco di un altro", "terni" not in b and "ancona" not in b, "")]


SESTI = {c.nome: c for c in (Rimetti, Tabella, Lettera, Avvio, Sostituisci, Disdici, SpostaVisita, Pacco)}
