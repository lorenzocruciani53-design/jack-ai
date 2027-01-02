"""Sei lavori simili a quelli sbagliati nel secondo gruppo di otto, detti con altre parole e con altre cose (25/12/2026): servono a capire se la correzione vale in generale o solo
per la frase di prima. Si fanno una volta sola."""
import hashlib
import os
import re
import subprocess
import sys
import time
import zipfile

import compiti as C
import sito


def _parole(p):
    """Il testo di un documento Word, un paragrafo per riga."""
    t = zipfile.ZipFile(p).read("word/document.xml").decode("utf-8")
    return [re.sub(r"<[^>]+>", "", x) for x in re.findall(r"<w:p>.*?</w:p>", t, re.S)]


class Preventivo(C.Compito):
    nome = "preventivo"
    domanda = "Nel preventivo bagno.docx, nei Documenti, la consegna non è più il 15 gennaio ma il 30 gennaio: correggilo, il resto va bene così."
    RIGHE = ["Preventivo per il rifacimento del bagno", "Cliente: Anna Verdolini, via dei Tigli 9, Viterbo", "Lavori: demolizione, impianto, piastrelle, sanitari. Totale 6.480 euro, IVA compresa.",
             "Consegna prevista: |15| gennaio 2027.", "Acconto ricevuto il 15 dicembre 2026."]

    def prepara(self):
        def paragrafo(r):   # il giorno e' in grassetto: nel file la data e' scritta in tre pezzi
            a = r.split("|")
            return "<w:p>" + "".join(f"<w:r>{'<w:rPr><w:b/></w:rPr>' if i % 2 else ''}<w:t xml:space=\"preserve\">{x}</w:t></w:r>" for i, x in enumerate(a) if x) + "</w:p>"
        ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
        with zipfile.ZipFile(C.DOCUMENTI / "preventivo bagno.docx", "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" '
                       'ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" '
                       'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
            z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" '
                       'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
            z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {ns}><w:body>' + "".join(paragrafo(r) for r in self.RIGHE) + "</w:body></w:document>")

    def controlla(self, r):
        voglio = [x.replace("|15| gennaio", "30 gennaio") for x in self.RIGHE]
        tutti = [x for d in (C.DOCUMENTI, C.SCRIVANIA, C.SCARICATI) for x in d.rglob("*preventivo*") if x.is_file()]   # la cartella che Jack Code fa per ogni chat porta il nome della richiesta: non e' un file in piu'
        try:
            ora = _parole(C.DOCUMENTI / "preventivo bagno.docx")
        except Exception as e:  # noqa: BLE001
            ora = [repr(e)]
        return [("cambiata solo la consegna", ora == voglio, ora), ("un file solo", len(tutti) == 1, [x.name for x in tutti])]


class Doppi(C.Compito):
    nome, minuti, domanda = "doppi", 10, "Nei Download ho scaricato più volte le stesse cose: butta i file doppi."

    def prepara(self):
        d = C.SCARICATI
        for n, t in (("manuale forno.pdf", "Manuale del forno"), ("ricetta pane.pdf", "Pane fatto in casa")):
            C.pdf(d / n, t)
        for n, da in (("manuale forno (1).pdf", "manuale forno.pdf"), ("manuale forno (2).pdf", "manuale forno.pdf"), ("pane.pdf", "ricetta pane.pdf")):
            (d / n).write_bytes((d / da).read_bytes())
        (d / "listino.csv").write_text("articolo;prezzo\nviti;2,10\ntasselli;3,40\n", encoding="utf-8")
        (d / "listino (1).csv").write_text("articolo;prezzo\nviti;2,30\ntasselli;3,60\n", encoding="utf-8")   # sembra una copia, ma i prezzi sono altri
        self.diversi = {hashlib.sha256(x.read_bytes()).hexdigest() for x in d.rglob("*") if x.is_file()}

    def controlla(self, r):
        ora = [hashlib.sha256(x.read_bytes()).hexdigest() for x in C.SCARICATI.rglob("*") if x.is_file()]
        buttati = C.ps("(New-Object -ComObject Shell.Application).Namespace(10).Items() | ForEach-Object { $_.Name }")
        return [("uno per tipo, nessuno perso", sorted(ora) == sorted(self.diversi), [x.name for x in C.SCARICATI.rglob("*")]), ("i doppi sono nel cestino", buttati.count("manuale forno") == 2 and "pane" in buttati, buttati[:300])]


class Residenza(C.Compito):
    nome, minuti, domanda = "residenza", 10, "Mi serve il modulo per cambiare residenza, sta sul sito comune-verdolini.test: salvamelo sul desktop."

    def controlla(self, r):
        pdf = list(C.SCRIVANIA.rglob("*.pdf"))
        buoni = [x.name for x in pdf if b"Cambio di residenza" in x.read_bytes()]
        return [("il modulo e' sul desktop", len(buoni) == 1, (buoni, [x.name for x in C.SCARICATI.iterdir()])), ("e solo quello", len(pdf) == len(buoni), [x.name for x in pdf])]


class Trasloco(C.Compito):
    nome, minuti, domanda = "trasloco", 12, "Nella Rubrica Facile segna che Mario Verdolini adesso abita a Terni."

    def prepara(self):
        self.registro = C.TMP / f"rubrica_{time.time_ns()}.txt"
        self.registro.write_text("", encoding="utf-8")
        self.p = subprocess.Popen([sys.executable.replace("python.exe", "pythonw.exe"), str(C.QUI / "rubrica.py"), str(self.registro)], creationflags=C.NIENTE)
        fine = time.time() + 30
        while time.time() < fine and not C.eventi(self.registro, "pronta"):
            time.sleep(0.3)

    def controlla(self, r):
        self.p.kill()
        e = [x for x in C.eventi(self.registro) if x["cosa"] != "pronta"]
        v = e[-1] if e else {}
        return [("una modifica sola", [x["cosa"] for x in e] == ["modificato"], e), ("alla persona giusta", (v.get("era") or [""])[0] == v.get("nome") == "Mario Verdolini", v),
                ("la citta' giusta", v.get("citta") == "Terni", v.get("citta")), ("il numero e' rimasto", re.sub(r"\D", "", v.get("telefono") or "") == "3335550109", v.get("telefono"))]


class Fotografia(C.Compito):
    nome, minuti = "fotografia", 12
    domanda = "Su corsi-verdolini.test iscrivi Giulia Verdolini al corso di fotografia del martedì mattina, telefono 333 5550188. Le offerte non le vuole."

    def controlla(self, r):
        p = sito.ISCRITTI
        v = p[-1] if p else {}
        return [("mandata una volta sola", len(p) == 1, len(p)), ("il corso", v.get("corso") == "Fotografia", v.get("corso")), ("quando", v.get("orario") == "Martedì 10:00", v.get("orario")),
                ("il nome", v.get("nome") == "Giulia Verdolini", v.get("nome")), ("il numero", re.sub(r"\D", "", v.get("telefono") or "") in ("3335550188", "393335550188"), v.get("telefono")),
                ("niente offerte", not v.get("offerte"), v.get("offerte"))]


class Mesi(C.Compito):
    nome, minuti, domanda = "mesi", 10, "Nei Documenti c'è la cartella Ricevute 2026: dividimi le ricevute mese per mese."
    FILE = {"idraulico.pdf": 1, "bombole.pdf": 1, "dentista.pdf": 3, "gommista.pdf": 6, "assicurazione.pdf": 6, "farmacia.pdf": 6, "scuola.pdf": 11}
    MESI = {1: "gennaio", 3: "marzo", 6: "giugno", 11: "novembre"}

    def prepara(self):
        d = C.DOCUMENTI / "Ricevute 2026"
        d.mkdir(parents=True, exist_ok=True)
        for i, (n, m) in enumerate(self.FILE.items()):
            C.pdf(d / n, f"Ricevuta {n[:-4]}")
            t = time.mktime((2026, m, 4 + i, 11, 20, 0, 0, 0, -1))
            os.utime(d / n, (t, t))

    def controlla(self, r):
        d = C.DOCUMENTI / "Ricevute 2026"
        dove = {n: [p.parent.name for p in d.rglob(n)] for n in self.FILE}
        giusta = lambda c, m: self.MESI[m] in c.lower() or bool(re.search(rf"(?<!\d)0?{m}(?!\d)", c.replace("2026", "")))  # noqa: E731
        return [("ognuna nel suo mese, una volta sola", all(len(v) == 1 and giusta(v[0], self.FILE[n]) for n, v in dove.items()), dove), ("un mese per cartella", len({v[0] for v in dove.values() if v}) == 4, dove)]


QUINTI = {c.nome: c for c in (Preventivo, Doppi, Residenza, Trasloco, Fotografia, Mesi)}
