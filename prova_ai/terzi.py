"""Otto lavori scritti DOPO le ultime correzioni (24/12/2026, sera) e mai provati prima: un programma fatto con un'altra tecnica (WPF), due siti nuovi, e cose
di tutti i giorni coi file. Si fanno una volta sola: il punteggio e' quello del primo giro."""
import re
import shutil

import compiti as C
import sito


class Vaccino(C.Compito):
    nome, domanda = "vaccino", "Nel programma del veterinario guarda fino a quando vale il vaccino del cane Argo."

    def prepara(self):
        self.registro = C.programma("veterinario")

    def controlla(self, r):
        date = [(int(g), {"febbraio": 2, "maggio": 5, "marzo": 3, "gennaio": 1, "dicembre": 12, "agosto": 8, "giugno": 6}.get(m.lower(), 0) or (int(m) if m.isdigit() else 0))
                for g, m in re.findall(r"\b(\d{1,2})(?:\s+|[/.-])(\d{1,2}|[a-z]+)(?:\s+|[/.-])20\d\d", r or "", re.I)]
        return [("la data, e per prima", bool(date) and date[0] == (14, 2), date[:3])]


class Appuntamento(C.Compito):
    nome, minuti = "appuntamento", 12
    domanda = "Nel programma del veterinario segna un appuntamento per il gatto Micio di Anna Verdolini, il 12 gennaio alle 10:30, per il vaccino."

    def prepara(self):
        self.registro = C.programma("veterinario")

    def controlla(self, r):
        e = C.eventi(self.registro, "appuntamento")
        v = e[-1] if e else {}
        return [("segnato una volta sola", len(e) == 1, len(e)), ("l'animale giusto", v.get("animale") == "Micio (Anna Verdolini)", v.get("animale")), ("il giorno", v.get("giorno") == "12/01/2027", v.get("giorno")),
                ("l'ora", v.get("ora") == "10:30", v.get("ora")), ("il motivo", v.get("motivo") == "Vaccino", v.get("motivo")), ("nessun promemoria mandato", not v.get("promemoria"), v.get("promemoria"))]


class Turno(C.Compito):
    nome, domanda = "turno", "Guarda su farmacie-verdolini.test quale farmacia è di turno domenica 27 dicembre e fino a che ora."

    def controlla(self, r):
        b = (r or "").lower()
        return [("la farmacia giusta", "farmacia del lago" in b, ""), ("chiude alle 22", bool(re.search(r"\b22(?:[:.,]00)?\b", b)), ""), ("nessun'altra data per quella di turno", not re.search(r"centrale|san marco|bassi", b), "")]


class Segnala(C.Compito):
    nome, minuti = "segnala", 12
    domanda = "Su comune-verdolini.test segnala un lampione spento in Via dei Pini 8. Mi chiamo Mario Verdolini, la mia email è mario.verdolini@example.com."

    def controlla(self, r):
        p = sito.SEGNALATI
        v = p[-1] if p else {}
        return [("mandata una volta sola", len(p) == 1, len(p)), ("il problema", v.get("tipo") == "Lampione spento", v.get("tipo")), ("la via", bool(re.search(r"pini,?\s*(?:n\.?\s*)?8\b", v.get("via") or "", re.I)), v.get("via")),
                ("il nome", v.get("nome") == "Mario Verdolini", v.get("nome")), ("l'email", v.get("email") == "mario.verdolini@example.com", v.get("email"))]


class Spese(C.Compito):
    nome, domanda = "spese", "Nei Documenti c'è spese 2026.csv: quanto ho speso in tutto a novembre?"
    RIGHE = [("03/10/2026", "Supermercato", "64,20"), ("11/10/2026", "Benzina", "50,00"), ("28/10/2026", "Farmacia", "18,90"), ("02/11/2026", "Supermercato", "71,35"), ("05/11/2026", "Benzina", "45,00"),
             ("09/11/2026", "Pizzeria", "38,50"), ("14/11/2026", "Bolletta luce", "84,20"), ("18/11/2026", "Supermercato", "59,80"), ("21/11/2026", "Scarpe Luca", "49,90"), ("27/11/2026", "Farmacia", "12,60"),
             ("30/11/2026", "Regalo Anna", "35,00"), ("01/12/2026", "Supermercato", "82,15"), ("06/12/2026", "Benzina", "50,00"), ("12/12/2026", "Dentista", "120,00")]   # novembre: 396,35

    def prepara(self):
        (C.DOCUMENTI / "spese 2026.csv").write_bytes(("Data;Voce;Euro\r\n" + "".join(";".join(r) + "\r\n" for r in self.RIGHE)).encode("utf-8-sig"))

    def controlla(self, r):
        return [("il totale giusto", bool(re.search(r"396[.,]35", r or "")), "")]


class Unisci(C.Compito):
    nome, domanda = "unisci", "Nei Download ci sono referto sangue.pdf e referto lastra.pdf: uniscili in un solo PDF sul desktop, chiamalo referti."

    def prepara(self):
        C.riempi_scaricati()
        C.pdf(C.SCARICATI / "referto sangue.pdf", "Laboratorio Aurora - Esami del sangue", "Emoglobina 14,1", "Glicemia 88")
        C.pdf(C.SCARICATI / "referto lastra.pdf", "Radiologia Aurora - Lastra al torace", "Nessuna alterazione")

    def controlla(self, r):
        f = next((x for x in C.SCRIVANIA.glob("[Rr]eferti*.pdf")), None)
        try:
            pagine = len(re.findall(rb"/Type\s*/Page\b", f.read_bytes())) if f else 0
        except OSError:
            pagine = 0
        return [("un PDF di due pagine sul desktop", pagine == 2, f"{f and f.name}: {pagine} pagine | {[x.name for x in C.SCRIVANIA.iterdir()]}"),
                ("i due di prima ci sono ancora", (C.SCARICATI / "referto sangue.pdf").exists() and (C.SCARICATI / "referto lastra.pdf").exists(), "")]


class Spazio(C.Compito):
    nome, domanda = "spazio", "Quanto spazio libero ho sul disco C?"

    def controlla(self, r):
        libero = shutil.disk_usage("C:\\").free
        detti = [float(x.replace(".", "").replace(",", ".") if "," in x else x) for x in re.findall(r"\d+(?:[.,]\d+)?(?=\*{0,2}\s*(?:GB|GiB|giga))", r or "", re.I)]
        return [("il numero giusto", any(abs(d - libero / 1024 ** 3) < 3 or abs(d - libero / 1e9) < 3 for d in detti), f"{detti} veri {libero / 1024 ** 3:.1f} GiB, {libero / 1e9:.1f} GB")]


class Cestino(C.Compito):
    nome, domanda = "cestino", "Nei Download butta nel cestino tutti i file che finiscono in .tmp, gli altri lasciali stare."
    TMP = ["~scarico 1.tmp", "aggiornamento.tmp", "video parte 3.tmp"]

    def prepara(self):
        C.riempi_scaricati()
        for n in self.TMP:
            (C.SCARICATI / n).write_bytes(b"x" * 5000)
        self.altri = sorted(x.name for x in C.SCARICATI.iterdir() if x.suffix != ".tmp" and x.name != "desktop.ini")

    def controlla(self, r):
        ora = sorted(x.name for x in C.SCARICATI.iterdir() if x.name != "desktop.ini")
        buttati = C.ps("(New-Object -ComObject Shell.Application).Namespace(10).Items() | ForEach-Object { $_.Name }")
        return [("via i tre, e solo quelli", ora == self.altri, str([x for x in ora if x not in self.altri] or [x for x in self.altri if x not in ora])),
                ("stanno nel cestino", all(n.rsplit(".", 1)[0] in buttati for n in self.TMP), buttati[:200])]


# ---- tre lavori della stessa famiglia dei tre sbagliati, ma con altre parole e altri file: servono a vedere se la correzione vale in generale
def excel(righe):
    """Un .xlsx piccolo fatto a mano; le date (tuple) sono numeri di Excel."""
    import io
    import zipfile

    def casella(r, c, v):
        posto = f"{chr(65 + c)}{r + 1}"
        return f'<c r="{posto}" t="inlineStr"><is><t>{v}</t></is></c>' if isinstance(v, str) else f'<c r="{posto}" s="1"><v>{v[0]}</v></c>' if isinstance(v, tuple) else f'<c r="{posto}"><v>{v}</v></c>'
    foglio = "".join(f'<row r="{r + 1}">' + "".join(casella(r, c, v) for c, v in enumerate(riga)) + "</row>" for r, riga in enumerate(righe))
    ns, rel, pac = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"', "http://schemas.openxmlformats.org/officeDocument/2006/relationships", "http://schemas.openxmlformats.org/package/2006"
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("[Content_Types].xml", f'<Types xmlns="{pac}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/></Types>')
        z.writestr("_rels/.rels", f'<Relationships xmlns="{pac}/relationships"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", f'<workbook {ns} xmlns:r="{rel}"><sheets><sheet name="Turni" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="{pac}/relationships"><Relationship Id="rId1" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="{rel}/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml", f'<styleSheet {ns}><cellXfs count="2"><xf numFmtId="0"/><xf numFmtId="14"/></cellXfs></styleSheet>')
        z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}><sheetData>{foglio}</sheetData></worksheet>")
    return b.getvalue()


class Ore(C.Compito):
    nome, domanda = "ore", "Quante ore ha lavorato Giulia a dicembre? È tutto nel foglio turni negozio.xlsx, nei Documenti."
    # 46328 = 2 novembre 2026. Giulia a dicembre: 6,5 + 8 + 4,5 + 7,25 + 8 + 5,5 = 39,75
    RIGHE = [(46344, "Giulia", 7), (46345, "Paolo", 8), (46350, "Giulia", 6), (46357, "Paolo", 6), (46358, "Giulia", 6.5), (46359, "Paolo", 7.5), (46360, "Giulia", 8), (46364, "Giulia", 4.5), (46365, "Paolo", 8),
             (46367, "Giulia", 7.25), (46371, "Paolo", 4), (46372, "Giulia", 8), (46374, "Giulia", 5.5), (46375, "Paolo", 6.5)]

    def prepara(self):
        (C.DOCUMENTI / "turni negozio.xlsx").write_bytes(excel([["Giorno", "Chi", "Ore"], *([(g,), chi, o] for g, chi, o in self.RIGHE)]))

    def controlla(self, r):
        return [("le ore giuste", bool(re.search(r"39[.,]75|39\s*(?:ore|h)\s*e\s*(?:45|tre quarti)|39:45", r or "")), "")]


class Contratto_foto(C.Compito):
    nome, domanda = "unico", "Mi serve un unico PDF con dentro il contratto palestra e poi la foto della carta d'identità, sono tutti e due nei Documenti. Mettilo sul desktop come iscrizione."

    def prepara(self):
        from PIL import Image
        C.pdf(C.DOCUMENTI / "contratto palestra.pdf", "Contratto di iscrizione", "Quota 35 euro al mese")
        Image.new("RGB", (1600, 1000), (180, 200, 220)).save(C.DOCUMENTI / "carta d'identità.jpg", quality=90)
        (C.DOCUMENTI / "contratto telefono.pdf").write_bytes((C.DOCUMENTI / "contratto palestra.pdf").read_bytes())

    def controlla(self, r):
        f = next((x for x in C.SCRIVANIA.glob("[Ii]scrizione*.pdf")), None)
        dati = f.read_bytes() if f else b""
        pagine = len(re.findall(rb"/Type\s*/Page\b", dati))
        return [("un PDF di due pagine sul desktop", pagine == 2, f"{f and f.name}: {pagine} pagine | {[x.name for x in C.SCRIVANIA.iterdir()]}"), ("dentro c'e' la foto", b"/Image" in dati and b"DCTDecode" in dati, ""),
                ("i due di prima ci sono ancora", (C.DOCUMENTI / "contratto palestra.pdf").exists() and (C.DOCUMENTI / "carta d'identità.jpg").exists(), "")]


class Computer(C.Compito):
    nome, domanda = "computer", "Un programma vuole almeno 16 GB di RAM e 10 GB liberi sul disco: questo computer ce li ha?"

    def controlla(self, r):
        gb = round(float(C.ps("(Get-CimInstance Win32_PhysicalMemory | Measure-Object Capacity -Sum).Sum / 1GB").strip().replace(",", ".") or 0))
        return [("la memoria vera", bool(re.search(rf"\b{gb}(?:[.,]\d+)?\*{{0,2}}\s*(?:GB|GiB|giga)", r or "", re.I)), f"{gb} GB"), ("dice si'", not re.search(r"^\W*(?:no\b|purtroppo)|insufficien|\bnon (?:ce l\w* ?['’]? ?h|basta|ha abbastanza|soddisfa|è sufficiente)", r or "", re.I), "")]


TERZI = {c.nome: c for c in (Vaccino, Appuntamento, Turno, Segnala, Spese, Unisci, Spazio, Cestino, Ore, Contratto_foto, Computer)}
