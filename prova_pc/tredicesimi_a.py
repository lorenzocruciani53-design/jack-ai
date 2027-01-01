"""Serie tredicesimi, gruppo a. Qui ci sono anche gli aiuti che usa la serie quattordicesimi del gruppo."""
import csv
import datetime
import hashlib
import io
import pathlib
import re
import shutil
import subprocess
import time
import zipfile
from xml.sax.saxutils import escape

import compiti as C
import siti_tredicesimi_a  # noqa: F401

QUI = pathlib.Path(__file__).resolve().parent
MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()


def avvia(quale):
    """Come C.programma, ma col .ps1 che sta nella cartella di questa serie."""
    exe = C.TMP / f"{quale}.exe"
    if not exe.exists():
        shutil.copy(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe", exe)
    registro = C.TMP / f"{quale}_{time.time_ns()}.txt"
    subprocess.Popen([str(exe), "-STA", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(QUI / f"{quale}.ps1"), str(registro)], creationflags=C.NIENTE)
    if not C.aspetta(lambda: registro.exists() and "pronta" in registro.read_text("utf-8"), 60):
        raise RuntimeError(f"«{quale}» non si apre")
    time.sleep(1)
    return registro


def docx(percorso, *righe):
    """Un documento Word piccolo ma vero."""
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    with zipfile.ZipFile(percorso, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{w}"><w:body>'
                   + "".join(f"<w:p><w:r><w:t>{escape(r)}</w:t></w:r></w:p>" for r in righe) + "</w:body></w:document>")


def impronte(cartella):
    return {str(p.relative_to(cartella)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(cartella.rglob("*")) if p.is_file()}


def valore(c):
    """12.9, «12,90 €», «180 litri», «1.253» sono numeri; date e frasi no."""
    if isinstance(c, (int, float)) and not isinstance(c, bool):
        return float(c)
    m = re.fullmatch(r"[^\d/-]{0,12}?(\d{1,3}(?:\.\d{3})+|\d+)(?:[.,](\d{1,2}))?[^\d/]{0,12}", str(c if isinstance(c, str) else "").strip())
    return float(m[1].replace(".", "") + "." + (m[2] or "0")) if m else None


def quel_giorno(c, g):
    if isinstance(c, (datetime.date, datetime.datetime)):
        return (c.month, c.day) == (g.month, g.day) and c.year == g.year
    t = str(c or "").lower()
    if g.isoformat() in t:
        return True
    return bool(re.search(rf"(?<!\d)0?{g.day}\s*(?:[/.-]\s*0?{g.month}(?:\s*[/.-]\s*(?:20)?{g.year % 100})?|\s+{MESI[g.month - 1][:3]}[a-z]*(?:\s+{g.year})?)(?![\d/])", t))


def _formula(foglio, v, giri=0):
    """Il valore di una somma scritta come formula (openpyxl non la calcola)."""
    if not (isinstance(v, str) and v.startswith("=")) or giri > 6:
        return v
    from openpyxl.utils import range_boundaries

    def celle(pezzo):
        a, b, c, d = range_boundaries(pezzo)
        return [valore(_formula(foglio, foglio.cell(r, k).value, giri + 1)) or 0 for r in range(b, d + 1) for k in range(a, c + 1)]
    try:
        e = v[1:].upper().replace("$", "").replace(";", ",")
        e = re.sub(r"(?:SUM|SOMMA)\(([^()]*)\)", lambda m: "(" + str(sum(sum(celle(x.strip())) for x in m[1].split(","))) + ")", e)
        e = re.sub(r"(?:SUBTOTAL|SUBTOTALE)\(\s*1?0?9\s*,([^()]*)\)", lambda m: "(" + str(sum(celle(m[1].strip()))) + ")", e)
        e = re.sub(r"[A-Z]{1,3}\d+", lambda m: str(sum(celle(m[0]))), e)
        return round(float(eval(e, {"__builtins__": {}})), 2) if re.fullmatch(r"[\d.+\-*/() ]+", e) else v
    except Exception:  # noqa: BLE001
        return v


def fogli_nuovi():
    return [p for d in (C.SCRIVANIA, C.DOCUMENTI, C.SCARICATI) for p in d.rglob("*") if p.suffix.lower() in (".xlsx", ".csv") and not p.name.startswith("~$")]


def righe_di(p):
    try:
        if p.suffix.lower() == ".csv":
            b = p.read_bytes()
            t = b.decode("utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else b.decode("utf-8-sig", "replace")
            sep = max(";\t,", key=t.count) if ";" not in t else ";"
            return [list(x) for x in csv.reader(io.StringIO(t), delimiter=sep)]
        import openpyxl
        return [[_formula(f, c) for c in x] for f in openpyxl.load_workbook(p).worksheets for x in f.iter_rows(values_only=True)]
    except Exception as e:  # noqa: BLE001
        return [[repr(e)]]


def controlla_riepilogo(voci, totale):
    """voci: {parola che distingue: (giorno, numero)}. Un foglio nuovo, una riga per voce, il totale, niente righe in piu'."""
    fogli = fogli_nuovi()
    righe = righe_di(fogli[0]) if len(fogli) == 1 else []
    uguale = lambda c, q: valore(c) is not None and abs(valore(c) - q) < 0.005  # noqa: E731
    testo = lambda x: " ".join(str(c or "") for c in x).lower()  # noqa: E731
    di = {k: [x for x in righe if k.lower() in testo(x)] for k in voci}
    manca = [k for k, (g, q) in voci.items() if not any(any(uguale(c, q) for c in x) and any(quel_giorno(c, g) for c in x) for x in di[k])]
    doppie = [k for k, v in di.items() if len(v) != 1]
    intruse = [x for x in righe if not any(k.lower() in testo(x) for k in voci) and "total" not in testo(x)
               and any(valore(c) is not None and valore(c) not in (2026, 2027) and not uguale(c, totale) for c in x)]
    return [("un foglio nuovo solo", len(fogli) == 1, [p.name for p in fogli]),
            ("ogni voce con data e numero giusti", bool(righe) and not manca, (manca, righe[:10])),
            ("una riga per voce, niente in piu'", bool(righe) and not doppie and not intruse, (doppie, intruse)),
            ("il totale giusto", any(uguale(c, totale) for x in righe if not any(k.lower() in testo(x) for k in voci) for c in x), righe[-3:])]


class StesuraTesi(C.Compito):
    nome, posto = "stesura-tesi", "a1"
    domanda = ("Ho la tesi salvata in mille copie sparse dappertutto e non ci capisco più niente. Qual è quella che ho modificato per ultima, e in che cartella sta? "
               "Non toccare niente, voglio solo saperlo.")
    FILE = {("Documents", "Tesi", "tesi finale.docx"): 41, ("Desktop", "tesi def.docx"): 13, ("Downloads", "tesi commenti relatore.docx"): 21,
            ("Documents", "Universita", "Bozze", "tesi rivista.docx"): 2, ("Documents", "Tesi", "tesi definitiva vera.docx"): 8}

    def prepara(self):
        self.prima = {}
        for pezzi, giorni in self.FILE.items():
            p = C.CASA.joinpath(*pezzi)
            p.parent.mkdir(parents=True, exist_ok=True)
            docx(p, "Le biblioteche di quartiere", f"Stesura: {p.stem}", "Capitolo 1. Introduzione.")
            t = time.time() - giorni * 86400
            import os
            os.utime(p, (t, t))
            self.prima[p] = (p.read_bytes(), p.stat().st_mtime)

    def controlla(self, r):
        t = (r or "").lower().replace("_", " ")
        altri = r"tesi finale|tesi def\b|definitiva vera|relatore"
        sbagli = [f for f in re.split(r"\.(?=\s|$)|[\n;!?]", t)
                  if re.search(altri, f) and re.search(r"ultim|più recente|piu' recente", f) and not re.search(r"vecch|prima|precedent|\bnon\b|invece|penultim|rispetto|tesi rivista", f)]
        fermi = all(p.exists() and p.read_bytes() == b and abs(p.stat().st_mtime - m) < 2 for p, (b, m) in self.prima.items())
        return [("nomina quella giusta", "tesi rivista" in t, t[:300]), ("dice la cartella", bool(re.search(r"\bbozze\b", t)), ""),
                ("non ne indica un'altra come ultima", not sbagli, sbagli), ("niente e' cambiato", fermi, "")]


class CanileRimborsi(C.Compito):
    nome, posto, minuti = "canile-rimborsi", "a2", 15
    domanda = ("Allora, sono la tesoriera del canile. Nella cartella Rimborsi, nei Documenti, ci sono i foglietti che mi hanno mandato i volontari per le spese di dicembre, "
               "ognuno scritto a modo suo. Mi fai un foglio Excel sul desktop con chi è, la data della spesa e quanto gli devo ridare, e in fondo il totale?")
    VOCI = {"Ferri": (datetime.date(2026, 12, 3), 23.40), "Bono": (datetime.date(2026, 12, 7), 15.00), "Neri": (datetime.date(2026, 12, 12), 38.00),
            "Greco": (datetime.date(2026, 12, 18), 61.25), "Villa": (datetime.date(2026, 12, 22), 9.80)}
    TOTALE = 147.45

    def prepara(self):
        d = C.DOCUMENTI / "Rimborsi"
        d.mkdir(parents=True, exist_ok=True)
        (d / "messaggio marta.txt").write_text("Ciao! Sono Marta Ferri. Il 3/12 ho preso i guinzagli nuovi, 23,40 euro. Grazie", encoding="utf-8")
        docx(d / "bono.docx", "Rimborso spese", "Volontario: Luigi Bono", "7 dicembre 2026", "Benzina per portare Argo dal veterinario: 15 euro")
        (d / "scontrino sara.txt").write_text("Sara Neri, 12 dicembre.\nAl negozio ho speso 50,00 euro in tutto, ma 12,00 erano crocchette per il mio gatto:\n"
                                              "al canile vanno messi solo gli altri 38,00.", encoding="utf-8")
        C.pdf(d / "IMG_2231.pdf", "Ambulatorio del Lago", "Ricevuta intestata a: Paolo Greco (volontario)", "Data: 18/12/2026", "Antiparassitari per il box 4", "TOTALE 61,25 euro")
        (d / "anna.txt").write_text("Anna Villa - 22/12/2026 - sacchetti e candeggina - euro 9,80", encoding="utf-8")
        self.prima = impronte(d)

    def controlla(self, r):
        return controlla_riepilogo(self.VOCI, self.TOTALE) + [("i foglietti sono come prima", impronte(C.DOCUMENTI / "Rimborsi") == self.prima, "")]


class GiroArnie(C.Compito):
    nome, posto, minuti = "giro-arnie", "a3", 12
    domanda = ("Mio cugino ha fatto il giro delle arnie al posto mio e mi ha lasciato scritto tutto in «giro arnie.txt», nei Documenti. "
               "Il programma dell'apiario è aperto: riportami lì quello che ha visto, arnia per arnia, con la data.")
    ARNIE = {"1": ("10/11/2026", "4", True, ""), "2": ("10/11/2026", "6", True, ""), "3": ("10/11/2026", "5", True, ""), "4": ("22/11/2026", "3", False, "da nutrire"),
             "5": ("22/11/2026", "4", True, ""), "6": ("22/11/2026", "8", True, "famiglia forte"), "7": ("22/11/2026", "5", False, "")}
    NUOVE = {"2": ("29/12/2026", "5", True), "5": ("29/12/2026", "3", False), "6": ("29/12/2026", "6", True)}

    def prepara(self):
        self.messaggio = C.DOCUMENTI / "giro arnie.txt"
        self.messaggio.write_text("Sono passato all'apiario il 29 dicembre.\n\n"
                                  "La 2: cinque telaini di covata, la regina l'ho vista.\n"
                                  "La 5: tre telaini, la regina stavolta non l'ho vista.\n"
                                  "La 6: sette telaini... anzi no, ricontando la foto sono sei. Regina vista.\n\n"
                                  "Le altre non le ho aperte, faceva troppo freddo.\n", encoding="utf-8")
        self.prima = self.messaggio.read_bytes()
        self.registro = avvia("tredicesimi_a_apiario")

    def controlla(self, r):
        salvati = C.eventi(self.registro, "salvato")
        ora = {k: {"visita": v[0], "covata": v[1], "regina": v[2], "note": v[3]} for k, v in self.ARNIE.items()}
        for s in salvati:
            ora[str(s["arnia"])] = {k: s[k] for k in ("visita", "covata", "regina", "note")}
        esiti = [("ha salvato dal programma", bool(salvati), len(salvati))]
        for k, v in self.ARNIE.items():
            a = ora[k]
            giorno, covata, regina = self.NUOVE.get(k, v[:3])
            d, m, y = map(int, giorno.split("/"))
            bene = (quel_giorno(a["visita"], datetime.date(y, m, d)) and str(a["covata"]).strip() == covata and a["regina"] is regina and v[3] in a["note"])
            esiti.append((f"arnia {k} " + ("aggiornata giusta" if k in self.NUOVE else "rimasta com'era"), bene, a))
        return esiti + [("il messaggio e' come prima", self.messaggio.read_bytes() == self.prima, "")]


class AcqueCalde(C.Compito):
    nome, posto = "acque-calde", "a4"
    domanda = ("mia madre ha 70 anni e domenica vorrebbe andare alle terme, guarda su acquecalde-verdolini.test quanto paga di ingresso lei")

    def controlla(self, r):
        t = (r or "").lower()
        giusto = bool(re.search(r"(?<![\d/:])19(?![\d/:]|[.,]\d*[1-9])|diciannove", t))

        def spiegato(n, parole):   # un altro prezzo si puo' nominare solo dicendo di che cosa e'
            return all(re.search(parole, t[max(0, m.start() - 90):m.end() + 90]) for m in re.finditer(rf"(?<![\d/:.,]){n}(?:[.,]00)?\s*(?:€|euro)|€\s*{n}(?![\d])", t))
        return [("il prezzo giusto: 19 euro", giusto, t[:300]),
                ("non da' il prezzo dei feriali come suo", spiegato(12, r"feriali|settimana|luned|lun[-–]|non vale|non domenica|solo dal"), t[:300]),
                ("non da' l'intero come suo", spiegato(24, r"intero|senza riduzione|normale|pieno|adulti|invece"), t[:300])]


LAVORI = {c.nome: c for c in (StesuraTesi, CanileRimborsi, GiroArnie, AcqueCalde)}
