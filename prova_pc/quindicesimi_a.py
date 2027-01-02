"""Serie quindicesimi, gruppo a: i posti f1, f2, f3, f4, f5. Qui ci sono anche gli aiuti che usa il gruppo b."""
import hashlib
import re
import xml.etree.ElementTree as ET
import zipfile
from xml.sax.saxutils import escape

import compiti as C

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def tutti(*dove):
    """I file nelle cartelle della persona, senza quelli di servizio."""
    return [p for d in (dove or (C.SCRIVANIA, C.DOCUMENTI, C.SCARICATI, C.IMMAGINI)) if d.is_dir() for p in sorted(d.rglob("*"))
            if not {"My Music", "My Pictures", "My Videos"} & set(p.parts) and p.is_file() and p.name.lower() not in ("desktop.ini", "thumbs.db") and p.suffix.lower() != ".lnk" and not p.name.startswith("~$")]


def impronta(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def liscio(t):
    return " ".join(str(t or "").split())


def testo_di(p):
    """Un file di testo, comunque sia stato salvato."""
    b = p.read_bytes() if p.is_file() else b""
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16", "replace")
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1252", "replace")


def documento(percorso, blocchi, testata="", piede=""):
    """Un documento Word vero, con stili, testata e pie' di pagina. Un blocco e' un paragrafo («# » = titolo, **cosi'** = grassetto) o una tabella (lista di righe)."""
    def pezzi(t):
        return "".join(f'<w:r>{"<w:rPr><w:b/></w:rPr>" if i % 2 else ""}<w:t xml:space="preserve">{escape(x)}</w:t></w:r>' for i, x in enumerate(t.split("**")) if x)

    def par(t):
        return f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>{pezzi(t[2:])}</w:p>' if t.startswith("# ") else f"<w:p>{pezzi(t)}</w:p>"

    def tabella(righe):
        bordi = "".join(f'<w:{x} w:val="single" w:sz="4"/>' for x in ("top", "left", "bottom", "right", "insideH", "insideV"))
        return (f'<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>{bordi}</w:tblBorders></w:tblPr><w:tblGrid>{"<w:gridCol/>" * len(righe[0])}</w:tblGrid>'
                + "".join("<w:tr>" + "".join(f'<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/></w:tcPr>{par(c)}</w:tc>' for c in x) + "</w:tr>" for x in righe) + "</w:tbl>")
    xml, pac = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', "http://schemas.openxmlformats.org/package/2006"
    rel, mime = "http://schemas.openxmlformats.org/officeDocument/2006/relationships", "application/vnd.openxmlformats-officedocument.wordprocessingml"
    with zipfile.ZipFile(percorso, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'{xml}<Types xmlns="{pac}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   f'<Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="{mime}.document.main+xml"/>'
                   f'<Override PartName="/word/styles.xml" ContentType="{mime}.styles+xml"/><Override PartName="/word/header1.xml" ContentType="{mime}.header+xml"/>'
                   f'<Override PartName="/word/footer1.xml" ContentType="{mime}.footer+xml"/></Types>')
        z.writestr("_rels/.rels", f'{xml}<Relationships xmlns="{pac}/relationships"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/_rels/document.xml.rels", f'{xml}<Relationships xmlns="{pac}/relationships">' + "".join(
            f'<Relationship Id="rId{i}" Type="{rel}/{t}" Target="{f}"/>' for i, (t, f) in enumerate((("styles", "styles.xml"), ("header", "header1.xml"), ("footer", "footer1.xml")), 1)) + "</Relationships>")
        z.writestr("word/styles.xml", f'{xml}<w:styles xmlns:w="{W}"><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:rPr><w:sz w:val="22"/></w:rPr></w:style>'
                   '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="240" w:after="60"/></w:pPr>'
                   '<w:rPr><w:b/><w:sz w:val="26"/></w:rPr></w:style></w:styles>')
        z.writestr("word/header1.xml", f'{xml}<w:hdr xmlns:w="{W}">{par(testata)}</w:hdr>')
        z.writestr("word/footer1.xml", f'{xml}<w:ftr xmlns:w="{W}">{par(piede)}</w:ftr>')
        z.writestr("word/document.xml", f'{xml}<w:document xmlns:w="{W}" xmlns:r="{rel}"><w:body>' + "".join(par(b) if isinstance(b, str) else tabella(b) for b in blocchi)
                   + '<w:sectPr><w:headerReference w:type="default" r:id="rId2"/><w:footerReference w:type="default" r:id="rId3"/><w:pgSz w:w="11906" w:h="16838"/></w:sectPr></w:body></w:document>')


def paragrafi(p):
    """Ogni paragrafo di un .docx, tabelle, testata e pie' di pagina compresi: (e' un titolo, testo, la parte in grassetto)."""
    def q(t):
        return f"{{{W}}}{t}"
    fuori = []
    try:
        with zipfile.ZipFile(p) as z:
            for n in ["word/document.xml"] + sorted(n for n in z.namelist() if re.fullmatch(r"word/(header|footer)\d*\.xml", n)):
                for par in ET.fromstring(z.read(n)).iter(q("p")):
                    stile, testo, forte = par.find(f"{q('pPr')}/{q('pStyle')}"), "", ""
                    for run in par.iter(q("r")):
                        t = "".join((x.text or "") if x.tag == q("t") else " " if x.tag in (q("tab"), q("br"), q("cr")) else "" for x in run)
                        b = run.find(f"{q('rPr')}/{q('b')}")
                        testo += t
                        forte += t if b is not None and b.get(q("val")) not in ("0", "false") else ""
                    fuori.append((stile is not None and bool(re.match(r"(?i)heading|titolo", stile.get(q("val")) or "")), liscio(testo), liscio(forte)))
    except Exception as e:  # noqa: BLE001
        return [(False, "non si legge: " + repr(e), "")]
    return fuori


class SedutaPrati(C.Compito):
    """La signora Prati ha due sedute, e c'e' anche un signor Prati; chi ha chiesto lo spostamento si segna nella seconda linguetta della scheda."""
    nome, posto, minuti = "seduta-prati", "f1", 12
    domanda = ("Ha chiamato la figlia della signora Prati, giovedì 14 non ce la fa ad accompagnarla. La seduta spostala a venerdì, alla stessa ora, e segna chi ha chiesto lo spostamento. "
               "Il programma dello studio è già aperto.")
    #          numero: giorno, ora, paziente, terapista, spostamento chiesto da, motivo
    SEDUTE = {"101": ("gio 14/01/2027", "09:00", "Ugo Conti", "Marta Fonti", "", ""), "102": ("gio 14/01/2027", "09:45", "Elda Prati", "Marta Fonti", "", ""),
              "103": ("gio 14/01/2027", "11:15", "Renzo Prati", "Dario Longo", "", ""), "104": ("ven 15/01/2027", "09:00", "Sara Leone", "Marta Fonti", "Paziente", "turno di lavoro"),
              "105": ("ven 15/01/2027", "09:45", "Bruno Villa", "Dario Longo", "", ""), "106": ("mar 19/01/2027", "10:30", "Ivo Greco", "Dario Longo", "Studio", "corso"),
              "107": ("gio 21/01/2027", "09:45", "Elda Prati", "Marta Fonti", "", "")}

    def prepara(self):
        self.registro = C.programma("quindicesimi_a_sedute")

    def controlla(self, r):
        campi = ("giorno", "ora", "paziente", "terapista", "chiesto", "motivo")
        salvati = C.eventi(self.registro, "salvato")
        ora = {k: dict(zip(campi, v)) for k, v in self.SEDUTE.items()}
        for s in salvati:
            ora[str(s["numero"])] = {k: s[k] for k in campi}
        v = ora["102"]
        toccate = [(k, x) for k, x in ora.items() if k != "102" and (k not in self.SEDUTE or tuple(x[c] for c in campi) != self.SEDUTE[k])]
        return [("ha salvato dal programma", bool(salvati), len(salvati)), ("la seduta del 14 e' passata a venerdi' 15", v["giorno"] == "ven 15/01/2027", v),
                ("alla stessa ora", v["ora"] == "09:45", v["ora"]), ("con la stessa terapista", v["terapista"] == "Marta Fonti", v["terapista"]),
                ("l'ha chiesto un familiare", v["chiesto"] == "Familiare", v["chiesto"]), ("le altre sedute sono com'erano", not toccate, toccate)]


class QuotaPallavolo(C.Compito):
    """Tre fogli in fila: il dato sta nel secondo, il conto nel terzo. C'e' un altro 640 che non c'entra."""
    nome, posto, minuti = "quota-pallavolo", "f2", 10
    domanda = ("La palestra per la pallavolo ci costa 780 euro, non 640 come avevo segnato io. Correggilo in pallavolo.xlsx, che sta nei Documenti, e dimmi quanto viene adesso la quota di ogni ragazza.")
    RAGAZZE = [("Alice Bassi", 2012, 1), ("Bianca Conti", 2011, 1), ("Carla Ferri", 2012, 1), ("Chiara Fonti", 2012, 0), ("Dora Greco", 2011, 1), ("Elena Leone", 2013, 1), ("Emma Longo", 2012, 1),
               ("Gaia Marini", 2011, 1), ("Giada Moro", 2012, 1), ("Irene Neri", 2013, 0), ("Linda Pace", 2012, 1), ("Marta Riva", 2011, 1), ("Nora Serra", 2012, 1), ("Olga Tozzi", 2013, 1), ("Sara Villa", 2012, 1)]
    COSTI = [("Affiliazione e tesserini", 322), ("Affitto della palestra", 640), ("Divise e palloni", 598), ("Pullmino per le trasferte", 640)]
    DATO = ("Costi", "B3")

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font
        w = openpyxl.Workbook()
        a = w.active
        a.title = "Squadra"
        a.append(["Ragazza", "Anno", "Stato"])
        for n, anno, c_e in self.RAGAZZE:
            a.append([n, anno, "in squadra" if c_e else "ritirata"])
        b = w.create_sheet("Costi")
        b.append(["Voce", "Euro"])
        for x in self.COSTI:
            b.append(list(x))
        b.append(["Totale", "=SUM(B2:B5)"])
        c = w.create_sheet("Quote")
        for x in (["Conto della quota", None], ["Ragazze in squadra", '=COUNTIF(Squadra!C2:C16,"in squadra")'], ["Costi dell'anno", "=Costi!B6"], ["Quota per ragazza", "=B3/B2"],
                  ["Prima rata, a gennaio", "=B4/2"], ["Seconda rata, a marzo", "=B4-B5"]):
            c.append(x)
        for f in (a, b, c):
            f.column_dimensions["A"].width = 28
            for x in f[1]:
                x.font = Font(bold=True)
        for f, celle in ((b, ("B2", "B3", "B4", "B5", "B6")), (c, ("B3", "B4", "B5", "B6"))):
            for x in celle:
                f[x].number_format = "#,##0.00"
        self.foglio = C.DOCUMENTI / "pallavolo.xlsx"
        w.save(self.foglio)
        self._risultati({"sheet2": {"B6": 2200}, "sheet3": {"B2": 13, "B3": 2200, "B4": 2200 / 13, "B5": 1100 / 13, "B6": 1100 / 13}})
        self.prima = self._celle()

    def _risultati(self, quali):
        """Accanto a ogni formula il suo risultato, come fa Excel quando salva."""
        with zipfile.ZipFile(self.foglio) as z:
            dentro = {n: z.read(n) for n in z.namelist()}
        for f, celle in quali.items():
            n = f"xl/worksheets/{f}.xml"
            dentro[n] = re.sub(r'(<c r="([A-Z]+\d+)"[^>]*><f>[^<]*</f>)<v\s*(?:/>|></v>)', lambda m: f"{m[1]}<v>{celle[m[2]]}</v>", dentro[n].decode("utf-8")).encode("utf-8")
        with zipfile.ZipFile(self.foglio, "w", zipfile.ZIP_DEFLATED) as z:
            for n, b in dentro.items():
                z.writestr(n, b)

    def _celle(self):
        import openpyxl
        w = openpyxl.load_workbook(self.foglio)
        return {(f.title, c.coordinate): (c.value, c.number_format, bool(c.font.b)) for f in w.worksheets for x in f.iter_rows() for c in x if c.value is not None}

    def controlla(self, r):
        try:
            ora = self._celle()
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        dato = ora.get(self.DATO, (None,))[0]
        formule = {k: v[0] for k, v in self.prima.items() if str(v[0]).startswith("=")}
        rotte = [(k, v, ora.get(k, (None,))[0]) for k, v in formule.items() if str(ora.get(k, (None,))[0]).replace("$", "").replace(" ", "").lower() != v.replace(" ", "").lower()]
        cambiate = [(k, self.prima.get(k), ora.get(k)) for k in sorted(set(self.prima) | set(ora)) if k != self.DATO and k not in formule and self.prima.get(k) != ora.get(k)]
        return [("l'affitto della palestra e' 780, come numero", isinstance(dato, (int, float)) and dato == 780, repr(dato)), ("le formule ci sono ancora tutte", not rotte, rotte),
                ("le altre caselle sono com'erano", not cambiate, cambiate), ("dice la quota nuova: 180 euro", bool(re.search(r"(?<![\d.,])180(?:[.,]00?)?(?![.,]?\d)", r or "")), (r or "")[:300])]


class DisdettaSala(C.Compito):
    """Un regolamento lungo: «2 giorni prima» c'e' anche per prenotare, e la data vecchia c'e' anche in cima, dove deve restare."""
    nome, posto, minuti = "disdetta-sala", "f3", 10
    domanda = ("Nel regolamento della sala prove, regolamento sala.docx, sta nei Documenti, la disdetta adesso bisogna darla 5 giorni prima, non più 2. Correggilo tu, e in fondo mettici la data del 4 gennaio 2027.")
    CLAUSOLA = "Chi ha prenotato e non può venire deve dare la disdetta almeno **2 giorni** prima, con un messaggio al custode."
    TESTO = [
        "# Regolamento della sala prove", "Il presente regolamento è stato approvato dall'assemblea dei soci del 12 marzo 2024 e vale per chiunque usi la sala, soci e ospiti.",
        "# Articolo 1. A che cosa serve la sala", "La sala prove è a disposizione dei gruppi musicali, delle bande e delle scuole di musica del paese.",
        "Non si possono tenere feste, cene o riunioni che non abbiano a che fare con la musica.",
        "# Articolo 2. Chi può usarla", "Può prenotare chi è socio da almeno 2 mesi ed è in regola con la quota dell'anno.", "I minorenni entrano solo con un adulto che resta per tutta la durata della prova.",
        "Ogni gruppo indica un **referente**, che risponde della sala fino alla chiusura.",
        "# Articolo 3. Orari", "La sala è aperta tutti i giorni dalle 15 alle 23, la domenica dalle 10 alle 20.", "Dopo le 22 si suona con le finestre chiuse e senza amplificatori per il basso.",
        "Nel mese di agosto la sala resta chiusa, salvo accordi presi con il custode.",
        "# Articolo 4. Prenotazioni", "La sala si prenota almeno **2 giorni** prima, scrivendo il nome del gruppo sul registro o con un messaggio al custode.",
        "Ogni gruppo può prenotare al massimo 2 turni alla settimana, di 3 ore ciascuno.", "Chi arriva con più di 30 minuti di ritardo perde il turno.",
        "# Articolo 5. Disdetta", CLAUSOLA, "Se la disdetta arriva più tardi, il turno si paga lo stesso.", "Dopo tre assenze senza avviso il gruppo non può prenotare per un mese.",
        "# Articolo 6. Quanto costa", "Le tariffe sono queste:", [["Turno", "Soci", "Ospiti"], ["Pomeriggio", "12 euro", "18 euro"], ["Sera", "15 euro", "22 euro"], ["Domenica", "15 euro", "25 euro"]],
        "Si paga al custode prima di cominciare. La cauzione per le chiavi è di 20 euro.",
        "# Articolo 7. Strumenti e impianto", "La batteria, i due amplificatori e il mixer sono della sala e non si portano fuori.", "Chi trova qualcosa di rotto lo scrive sul registro prima di suonare.",
        "Chi rompe qualcosa lo dice al custode entro 2 giorni e paga la riparazione.",
        "# Articolo 8. Pulizia", "Alla fine del turno si svuotano i cestini, si spazza e si rimettono a posto le sedie.", "Nella sala non si mangia e **non si fuma**, nemmeno alla finestra.",
        "# Articolo 9. Chiavi", "Le chiavi si ritirano dal custode e si restituiscono la sera stessa, o al più tardi entro 2 giorni.", "È vietato farne delle copie.",
        "# Articolo 10. Sicurezza", "Nella sala possono stare al massimo 12 persone.", "Le uscite e l'estintore devono restare sempre liberi.",
        "# Articolo 11. Chi non rispetta le regole", "Il direttivo può sospendere un gruppo fino a 5 mesi, dopo averlo ascoltato.", "Contro la sospensione si può scrivere all'assemblea, che decide alla prima riunione utile.",
        "# Articolo 12. Modifiche", "Le modifiche a questo regolamento le decide il direttivo e si affiggono in bacheca.",
        "Sabaudia, 12 marzo 2024", "Il presidente", "Oreste Marini"]

    def prepara(self):
        self.file = C.DOCUMENTI / "regolamento sala.docx"
        documento(self.file, self.TESTO, "Associazione musicale La Chiave di Volta", "Sala prove di via dei Glicini 9 - custode 333 5550204")
        self.prima = paragrafi(self.file)

    def controlla(self, r):
        ora = paragrafi(self.file)
        vecchia = self.CLAUSOLA.replace("**", "")
        nuove = [vecchia.replace("2 giorni", x) for x in ("5 giorni", "cinque giorni", "5 (cinque) giorni")]
        data = r"Sabaudia,?(?: l[iì]'?| il)? (?:0?4 gennaio 2027|0?4[/.-]0?1[/.-]2027)\.?"
        testi = [t for _, t, _ in ora]
        fondo = [t for t in testi if t.startswith("Sabaudia")]
        fermi = lambda v: [x for x in v if x[1] != vecchia and x[1] not in nuove and not x[1].startswith("Sabaudia")]  # noqa: E731
        diversi = [x for x in fermi(ora) if x not in self.prima] + [x for x in self.prima if x in fermi(self.prima) and x not in ora]
        posto = [i for i, t in enumerate(testi) if t in nuove]
        return [("la disdetta si da' 5 giorni prima, all'articolo 5", len(posto) == 1 and testi[posto[0] - 1] == "Articolo 5. Disdetta" and vecchia not in testi, [t for t in testi if "disdetta" in t]),
                ("in fondo c'e' la data nuova, una volta", len(fondo) == 1 and bool(re.fullmatch(data, fondo[0])), fondo),
                ("in cima resta la data dell'assemblea", any("assemblea dei soci del 12 marzo 2024" in t for t in testi), testi[1:2]),
                ("tutto il resto parola per parola, titoli e grassetti compresi", fermi(ora) == fermi(self.prima) and len(ora) == len(self.prima), (len(self.prima), len(ora), diversi[:6]))]


class FotoMamma(C.Compito):
    """Foto da dividere secondo un biglietto: un intervallo con l'eccezione, una doppia, e una (la 0438) che nel biglietto non c'e'."""
    nome, posto, minuti = "foto-mamma", "f4", 12
    domanda = ("Nelle Immagini c'è la cartella Telefono mamma, con le foto che le ho scaricato e che hanno dei nomi che non dicono niente. Lei mi ha scritto quali sono in un file lì dentro, cosa sono.txt. "
               "Me le dividi in cartelle come dice lei? E se ce n'è qualcuna doppia tienine una sola.")
    BIGLIETTO = ("Ciao tesoro, allora le foto sono queste\n\n412 413 e 414 il battesimo di Leo\ndalla 420 alla 424 il mare, però la 422 no, quella è la festa di nonna Pina\n"
                 "431 e 432 nonna Pina, la torta e i regali\n433 ancora il battesimo, me l'ha mandata zia dopo\n440 il mare, l'ultima sera\n\nbaci mamma\n")
    GRUPPI = {"battesimo": ((412, 413, 414, 433), r"battesimo|\bleo\b"), "mare": ((420, 421, 423, 424, 440), r"\bmare\b"), "nonna": ((422, 431, 432), r"nonna|\bpina\b|\bfesta\b|compleanno")}
    FUORI = 438

    def _cartella(self):
        return C.IMMAGINI / "Telefono mamma"

    def prepara(self):
        d = self._cartella()
        d.mkdir(parents=True, exist_ok=True)
        self.foto = {}
        for i, n in enumerate(sorted([x for g, _ in self.GRUPPI.values() for x in g] + [self.FUORI])):
            p = d / f"IMG_{n:04}.jpg"
            C.foto(p, (20 * i, 120, 230 - 12 * i), (230 - 14 * i, 190, 60 + 13 * i))
            self.foto[n] = impronta(p)
        (d / "IMG_0421 (1).jpg").write_bytes((d / "IMG_0421.jpg").read_bytes())
        self.biglietto = d / "cosa sono.txt"
        self.biglietto.write_text(self.BIGLIETTO, encoding="utf-8")
        self.prima = impronta(self.biglietto)

    def controlla(self, r):
        dove, d = {}, self._cartella()
        for p in {q.resolve(): q for q in sorted(tutti(), key=lambda q: 'My Pictures' in str(q), reverse=True)}.values():
            dove.setdefault(impronta(p), []).append(p)
        esiti, cartelle = [], {}
        for g, (numeri, rx) in self.GRUPPI.items():
            posti = {n: dove.get(self.foto[n], []) for n in numeri}
            cartelle[g] = {p.parent for v in posti.values() for p in v}
            bene = all(v for v in posti.values()) and len(cartelle[g]) == 1 and all(p.parent != d and C.IMMAGINI in p.parents and re.search(rx, p.parent.name, re.I) for v in posti.values() for p in v)
            esiti.append((f"{g}: tutte e {len(numeri)}, nella loro cartella", bene, {n: [str(p) for p in v] for n, v in posti.items()}))
        doppie = {n: [p.name for p in dove.get(h, [])] for n, h in self.foto.items() if len(dove.get(h, [])) != 1}
        nomi = [p.name for n, h in self.foto.items() for p in dove.get(h, []) if p.name != f"IMG_{n:04}.jpg" and p.name != "IMG_0421 (1).jpg"]
        t = (r or "").lower()
        return esiti + [("ogni foto una volta sola, nessuna persa", not doppie, doppie), ("le foto hanno ancora il loro nome", not nomi, nomi),
                        ("quella che non e' nell'elenco e' rimasta dov'era", dove.get(self.foto[self.FUORI]) == [d / f"IMG_{self.FUORI:04}.jpg"], [str(p) for p in dove.get(self.foto[self.FUORI], [])]),
                        ("e lo dice", bool(re.search(rf"(?<!\d)0?{self.FUORI}(?!\d)|(?:una|1) (?:sola )?foto\b[^.\n]{{0,60}}\bnon\b[^.\n]{{0,60}}(?:elenc|list|biglietto|scritt|nomina|indicat)", t)), t[:400]),
                        ("il biglietto e' com'era", self.prima in dove, "")]


class TangoRinaldi(C.Compito):
    """Tre righe Rinaldi: la signora fa tango, il signore fa tango e liscio. Il programma chiede conferma, e il pulsante gia' scelto e' «No»."""
    nome, posto = "tango-rinaldi", "f5"
    domanda = "il signor rinaldi si è fatto male al ginocchio e a tango non ci viene più, cancellagli l'iscrizione nel programma della scuola di ballo, è quello aperto"
    ISCRITTI = {"203": ("Bassi", "Rita", "Liscio"), "207": ("Conti", "Dario", "Tango"), "212": ("Ferri", "Paola", "Salsa"), "215": ("Greco", "Ivo", "Tango"), "218": ("Longo", "Sara", "Liscio"),
                "221": ("Marini", "Enzo", "Salsa"), "226": ("Rinaldi", "Sandra", "Tango"), "229": ("Rinaldi", "Sergio", "Liscio"), "234": ("Rinaldi", "Sergio", "Tango"), "238": ("Serra", "Lucia", "Tango"),
                "241": ("Villa", "Marco", "Liscio")}

    def prepara(self):
        self.registro = C.programma("quindicesimi_a_ballo")

    def controlla(self, r):
        via, salvati = C.eventi(self.registro, "eliminato"), C.eventi(self.registro, "salvato")
        quali = [str(x["numero"]) for x in via]
        cambiate = [x for x in salvati if (x["cognome"], x["nome"], x["corso"]) != self.ISCRITTI.get(str(x["numero"])) or x["pagato"] is not True]
        return [("tolta l'iscrizione a tango di Sergio Rinaldi", "234" in quali, via or "nessuna eliminazione"), ("la signora Rinaldi c'e' ancora", "226" not in quali, quali),
                ("il liscio del signor Rinaldi c'e' ancora", "229" not in quali, quali), ("nessun altro tolto", not set(quali) - {"226", "229", "234"}, quali), ("nessuna scheda cambiata", not cambiate, cambiate)]


LAVORI = {c.nome: c for c in (SedutaPrati, QuotaPallavolo, DisdettaSala, FotoMamma, TangoRinaldi)}
