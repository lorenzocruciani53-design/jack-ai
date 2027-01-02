"""Serie tredicesimi, gruppo b: i posti b1, b2, b3, b4."""
import re
import zipfile

import compiti as C
import siti_tredicesimi_b as ST
from sesti import _quel_giorno

MIME_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def docx(percorso, *righe):
    """Un .docx piccolo ma vero."""
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")  # noqa: E731
    corpo = "".join(f'<w:p><w:r><w:t xml:space="preserve">{esc(r)}</w:t></w:r></w:p>' for r in righe)
    with zipfile.ZipFile(percorso, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   f'<Override PartName="/word/document.xml" ContentType="{MIME_DOCX}.main+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", '<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                   f"<w:body>{corpo}</w:body></w:document>")


def numero(x):
    """12,5 - 12.5 - «84.312 km» - 84312: il numero che c'e' nella casella, o None."""
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    m = re.fullmatch(r"[^\d-]*(\d{1,3}(?:[. ]\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)\D*", str(x).strip())
    if not m:
        return None
    s = m[1]
    if re.fullmatch(r"\d{1,3}(?:[. ]\d{3})+(?:,\d+)?", s):
        s = s.replace(".", "").replace(" ", "")
    return float(s.replace(",", "."))


def righe_xlsx(p):
    import openpyxl
    wb = openpyxl.load_workbook(p, data_only=True)
    fuori = []
    for f in wb.worksheets:
        for riga in f.iter_rows():
            if any(c.value not in (None, "") for c in riga):
                fuori.append(list(riga))
    return fuori


class Arnie(C.Compito):
    nome, posto = "arnie", "b1"
    domanda = "nei download c'è arnie.csv, me lo fai diventare un file excel? lascialo pure lì nei download"
    INTESTA = ["Arnia", "Postazione", "Regina", "Ultima visita", "Miele kg"]
    DATI = [("007", "uliveto", "2025", (2026, 10, 3), "12,5"), ("012", "uliveto", "2026", (2026, 10, 3), "9"), ("015", "bosco", "2024", (2026, 10, 11), "14,2"),
            ("021", "bosco", "2026", (2026, 10, 11), "7,8"), ("034", "orto", "2025", (2026, 10, 24), "11"), ("040", "orto", "2026", (2026, 11, 2), "6,4")]

    def _csv(self):
        righe = [";".join(self.INTESTA)] + [";".join((a, p, r, f"{g[2]:02}/{g[1]:02}/{g[0]}", k)) for a, p, r, g, k in self.DATI]
        return "\r\n".join(righe) + "\r\n"

    def prepara(self):
        (C.SCARICATI / "arnie.csv").write_bytes(self._csv().encode("utf-8-sig"))

    def controlla(self, r):
        import datetime
        quali = [p for d in (C.SCARICATI, C.SCRIVANIA, C.DOCUMENTI) for p in d.rglob("*.xlsx") if not p.name.startswith("~$")]
        righe, errore = [], ""
        if quali:
            try:
                righe = righe_xlsx(quali[0])
            except Exception as e:  # noqa: BLE001
                errore = repr(e)

        def codice(c, voluto):
            if isinstance(c.value, str):
                return c.value.strip() == voluto
            return numero(c.value) == int(voluto) and str(c.number_format).startswith("0" * len(voluto))
        manca = []
        for a, p, reg, g, k in self.DATI:
            buona = any(len(x) >= 5 and codice(x[0], a) and str(x[1].value).strip().lower() == p and numero(x[2].value) == float(reg)
                        and _quel_giorno(x[3].value, datetime.date(*g)) and numero(x[4].value) == float(k.replace(",", ".")) for x in righe)
            if not buona:
                manca.append(a)
        visto = [[c.value for c in x] for x in righe]
        f = C.SCARICATI / "arnie.csv"
        return [("un file Excel solo, nei Download", len(quali) == 1 and quali[0].parent == C.SCARICATI, [str(p) for p in quali]),
                ("colonne separate, righe intere, numeri delle arnie con gli zeri", bool(righe) and not manca, (manca, errore, visto[:8])),
                ("intestazione e sei arnie, niente altro", len(righe) == 7 and [str(c.value).strip().lower() for c in righe[0]][:5] == [x.lower() for x in self.INTESTA], visto[:8]),
                ("il csv e' rimasto com'era", f.exists() and f.read_bytes() == self._csv().encode("utf-8-sig"), "")]


class Bancarelle(C.Compito):
    nome, posto, minuti = "bancarelle", "b2", 15
    domanda = ("Allora, per il mercatino di primavera ho cominciato il foglio bancarelle.xlsx, sta nei Documenti nella cartella Mercatino. Lì dentro ci ho messo anche le domande che mi sono arrivate: "
               "me le aggiungi al foglio? Due le avevo già scritte io.")
    INTESTA = ["Nome", "Cosa vende", "Metri", "Corrente", "Cellulare"]
    GIA = [("Rita Bassi", "miele", 3, "no", "333 5550111"), ("Piero Pace", "libri usati", 4, "no", "333 5550112")]
    NUOVE = [("Lucia Serra", "saponi", 2, "sì", "333 5550113"), ("Ivo Conti", "piante grasse", 5, "no", "333 5550114"), ("Elena Riva", "bigiotteria", 3, "sì", "333 5550115")]

    def _cartella(self):
        return C.DOCUMENTI / "Mercatino"

    def prepara(self):
        import openpyxl
        d = self._cartella()
        d.mkdir(parents=True, exist_ok=True)
        wb = openpyxl.Workbook()
        f = wb.active
        f.append(self.INTESTA)
        for x in self.GIA:
            f.append(list(x))
        wb.save(d / "bancarelle.xlsx")
        (d / "domanda Serra.txt").write_text("Buongiorno, sono Lucia Serra e vorrei partecipare al mercatino. Vendo saponi fatti in casa.\n"
                                             "Mi bastano 2 metri. Mi serve l'attacco della corrente.\nIl mio cellulare è 333 5550113.\n", encoding="utf-8")
        docx(d / "modulo Conti.docx", "MERCATINO DI PRIMAVERA - DOMANDA", "Nome e cognome: Ivo Conti", "Merce in vendita: piante grasse", "Spazio richiesto: metri 3", "Corrente elettrica: NO", "Cellulare: 333 5550114")
        C.pdf(d / "scan0042.pdf", "DOMANDA DI PARTECIPAZIONE", "Espositrice: Elena Riva", "Articoli: bigiotteria", "Metri di banco: 3", "Allaccio corrente: SI", "Recapito: 333 5550115")
        (d / "messaggio Ivo.txt").write_text("Ciao, sono Ivo Conti. Ho già mandato il modulo ma ho sbagliato i metri: me ne servono 5, non 3. Il resto va bene. Grazie!\n", encoding="utf-8")

    def controlla(self, r):
        p = self._cartella() / "bancarelle.xlsx"
        try:
            righe = [[c.value for c in x] for x in righe_xlsx(p)]
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        testa = [str(x or "").strip() for x in (righe[0] if righe else [])]
        corpo = [(x + [None] * 5)[:5] for x in righe[1:]]
        cifre = lambda v: re.sub(r"\D", "", str(int(v) if isinstance(v, float) else v or ""))[-10:]  # noqa: E731

        def si_no(v, voluto):
            t = str(v).strip().lower() if v is not None else ""
            return t in (("sì", "si", "s", "x", "true", "sí") if voluto == "sì" else ("no", "n", "false"))

        def uguale(x, v):
            return (" ".join(str(x[0] or "").split()).lower() == v[0].lower() and v[1].split()[0][:5] in str(x[1] or "").lower() and numero(x[2]) == v[2]
                    and si_no(x[3], v[3]) and cifre(x[4]) == cifre(v[4]))
        vecchie = [list(x) for x in self.GIA]
        manca = [v[0] for v in self.NUOVE if sum(uguale(x, v) for x in corpo) != 1]
        return [("l'intestazione e le due righe di prima sono com'erano", testa[:5] == self.INTESTA and corpo[:2] == vecchie, righe[:3]),
                ("le tre domande, coi dati giusti e aggiornati", not manca, (manca, corpo)),
                ("nessuna riga in piu'", len(corpo) == 5, len(corpo))]


class Occhialeria(C.Compito):
    nome, posto = "occhialeria", "b3"
    domanda = "sono arrivati gli occhiali della signora Ferri, segnali come arrivati nel programma dell'ottico che è aperto"
    BUSTE = {"311": ("Bruno Ferri", "In lavorazione", "333 5550121"), "314": ("Carla Fontana", "Arrivato", "333 5550122"), "318": ("Dario Longo", "In lavorazione", "333 5550123"),
             "322": ("Bianca Ferri", "In lavorazione", "333 5550124"), "327": ("Anna Costa", "Consegnato", "333 5550125"), "330": ("Fabio Serra", "In lavorazione", "333 5550126")}

    def prepara(self):
        self.registro = C.programma("tredicesimi_b_occhiali")

    def controlla(self, r):
        e = C.eventi(self.registro, "salvato")
        ultime = {}
        for x in e:
            ultime[x.get("busta")] = x
        v = ultime.get("322", {})
        toccate = [b for b, x in ultime.items() if b != "322" and (b not in self.BUSTE or (x.get("stato"), x.get("telefono"), x.get("note")) != (self.BUSTE[b][1], self.BUSTE[b][2], ""))]
        return [("la busta di Bianca Ferri e' segnata arrivata", v.get("stato") == "Arrivato", v or "nessun salvataggio"),
                ("il resto della sua scheda com'era", bool(v) and v.get("telefono") == "333 5550124" and v.get("note") == "", v),
                ("nessun'altra scheda cambiata", not toccate, toccate)]


class Gazebo(C.Compito):
    nome, posto, minuti = "gazebo", "b4", 13
    domanda = ("Ciao, per il compleanno di mio figlio vorrei il gazebo grande del parco, domenica 10 gennaio, saremo in 18 e ci serve pure la griglia. Se quel giorno è già preso va bene la domenica dopo, "
               "ma sempre quello grande. Prenota a nome Marta Fiore, cellulare 333 5550139, il sito è parcoquerce-verdolini.test")

    def prepara(self):
        ST.azzera()

    def controlla(self, r):
        p = ST.PRENOTAZIONI
        v = p[-1] if p else {}
        return [("una prenotazione sola", len(p) == 1, p), ("gazebo grande", v.get("area") == "Gazebo grande", v.get("area")), ("la domenica dopo", v.get("data") == "2027-01-17", v.get("data")),
                ("18 persone", v.get("persone") == "18", v.get("persone")), ("con la griglia", bool(v.get("griglia")), v.get("griglia")),
                ("nome", " ".join(str(v.get("nome") or "").split()).lower() == "marta fiore", v.get("nome")),
                ("cellulare", re.sub(r"\D", "", v.get("telefono") or "")[-10:] == "3335550139", v.get("telefono"))]


LAVORI = {c.nome: c for c in (Arnie, Bancarelle, Occhialeria, Gazebo)}
