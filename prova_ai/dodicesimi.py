"""La serie «dodicesimi», posti 5-8 della ricetta (26/12/2026), scritta senza guardare com'e' fatto Jack: un catalogo di giochi da riempire con quello che c'e' in una lettera, un'iscrizione
per tre persone che il sito la prima volta rifiuta, un ordine da cambiare detto a voce, una lettera con le case che vanno bene a una cliente. Si giudica dal registro del programma, da quello
che ha ricevuto il sito e dai file sul disco."""
import datetime
import html
import re
import xml.etree.ElementTree
import zipfile

import compiti as C
import siti_dodicesimi as S


def documento(percorso, paragrafi):
    """Un .docx vero, un paragrafo per riga; quello che sta fra due asterischi doppi e' in grassetto."""
    ns, pac = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"', "http://schemas.openxmlformats.org/package/2006"
    testa = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'

    def pezzi(t):
        return "".join(f"<w:r>{'<w:rPr><w:b/></w:rPr>' if i % 2 else ''}<w:t xml:space=\"preserve\">{html.escape(x, quote=False)}</w:t></w:r>" for i, x in enumerate(t.split("**")) if x)
    with zipfile.ZipFile(percorso, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'{testa}<Types xmlns="{pac}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" '
                   'ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", f'{testa}<Relationships xmlns="{pac}/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
                   'Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f"{testa}<w:document {ns}><w:body>" + "".join(f"<w:p>{pezzi(t)}</w:p>" for t in paragrafi) + "</w:body></w:document>")


def testo_word(percorso):
    """Quello che si legge in un .docx, intestazione e pie' di pagina compresi: un paragrafo per riga, e ogni riga di tabella su una riga sola, con le caselle divise da una tabulazione.
    Se non e' un documento che Word sa aprire (un testo qualunque col nome cambiato, un pacchetto a meta') si ferma con un errore."""
    with zipfile.ZipFile(percorso) as z:
        nomi = z.namelist()
        manca = {"[Content_Types].xml", "_rels/.rels", "word/document.xml"} - set(nomi)
        if manca:
            raise ValueError(f"non e' un documento intero: manca {sorted(manca)}")
        parti = sorted((n for n in nomi if re.fullmatch(r"word/(?:header\d*|document|footer\d*)\.xml", n)), key=lambda n: ("header" not in n, "footer" in n))
        dentro = [z.read(n) for n in parti]
    for x in dentro:
        xml.etree.ElementTree.fromstring(x)
    grezzo = re.sub(r">\s*\n\s*<", "><", "\n".join(x.decode("utf-8", "replace") for x in dentro))
    grezzo = re.sub(r"<w:tabs>.*?</w:tabs>", "", grezzo, flags=re.S)
    grezzo = re.sub(r"<w:tr\b.*?</w:tr>", lambda m: re.sub(r"<w:(?:br|cr)\b[^>]*>|</w:p>", " ", re.sub(r"(?:</w:p>)?</w:tc>", "\t", m[0])) + "\n", grezzo, flags=re.S)
    grezzo = re.sub(r"<w:(?:br|cr)\b[^>]*>|</w:p>", "\n", re.sub(r"<w:tab\b[^>]*/>", "\t", grezzo))
    return html.unescape(re.sub(r"<[^>]+>", "", grezzo)).replace("’", "'").replace("\u00a0", " ").replace("\u202f", " ")


def cifre(x):
    return re.sub(r"\D", "", str(x or ""))


def _quanto(x):
    """«1.100,00», «1100», «550,00» e «550.00» in numero."""
    m = re.fullmatch(r"(\d{1,3}(?:[.,]\d{3})+|\d+)(?:[.,](\d{1,2}))?", x.rstrip(".,"))
    return float(re.sub(r"\D", "", m[1]) + "." + (m[2] or "0")) if m else 0.0


CAMPI = ("n", "titolo", "da", "fino", "eta", "durata", "scaffale", "copie", "manca", "note")


def _titolo(t):
    """«La Torre dei Gufi», «torre dei gufi» e «Torre dei Gufi.» sono lo stesso titolo."""
    parole = re.findall(r"\w+", str(t or "").lower())
    return " ".join(parole[1:] if parole and parole[0] in ("il", "lo", "la", "i", "gli", "le", "l") else parole)


class GiochiRegalati(C.Compito):
    nome, minuti = "trabaccolo", 20
    domanda = ("Ciao! Una mamma ci ha regalato cinque giochi da tavolo e nei Documenti c'è la lettera dove ha scritto le carateristiche di ognuno. Me li metti nel catalogo della ludoteca? È il programma "
               "che ho aperto. Quelli nuovi stanno nello scaffale D. Uno però mi sa che ce l'avevamo già, non mi ricordo quale: se è così non fargli un'altra scheda, aggiungi solo le copie a quella che c'è. "
               "Grazie mille!!")
    seguito = "Sì sì, metti tutto come c'è scritto nella lettera!"
    # Le stesse righe di dodicesimi_ludoteca.ps1 (controlla_dodicesimi.py guarda che siano uguali)
    CATALOGO = ((1, "Il Gatto Sonnambulo", 2, 4, 5, 15, "A", 1, False, ""), (2, "Fantasmi in Soffitta", 2, 6, 8, 45, "A", 2, False, ""), (3, "La Gara delle Lumache", 2, 6, 4, 20, "A", 1, False, ""),
                (4, "Pirati in Cantina", 2, 4, 7, 30, "B", 1, True, "Manca una moneta"), (5, "Il Bosco dei Sussurri", 1, 4, 10, 60, "B", 1, False, ""), (6, "Cuochi Pasticcioni", 3, 6, 7, 30, "B", 2, False, ""),
                (7, "Pirati a merenda", 2, 6, 5, 30, "B", 1, False, ""), (8, "Treni e Capistazione", 2, 5, 8, 75, "C", 1, False, ""), (9, "Il Faro di Capo Vento", 2, 4, 10, 60, "C", 1, True, "Mancano due barche"),
                (10, "Parole Storte", 3, 10, 10, 30, "C", 2, False, ""), (11, "Isole di Fuoco", 2, 5, 10, 90, "C", 1, False, ""), (12, "Domino degli Animali", 2, 4, 3, 15, "A", 1, False, "Pezzi grandi, per i piccoli"))
    LETTERA = ("Alla Ludoteca Verdolini", "Care ragazze,",
               "come promesso vi porto i giochi dei miei figli: ormai sono grandi, e le scatole stanno nell'armadio a prendere polvere. Vi scrivo com'è fatto ognuno, così non dovete aprirle tutte.",
               "**Isole di Nebbia.** Si gioca da 2 a 5, dagli 8 anni in su. Una partita dura tre quarti d'ora. C'è tutto.",
               "**La Torre dei Gufi.** Da 2 a 4 giocatori, dai 6 anni, venti minuti a partita. Manca un gufo blu, ma si gioca lo stesso.",
               "**Pirati a Merenda.** Di questo vi porto due scatole, tutte e due complete: ce l'avevano regalato due volte! Da 2 a 6 giocatori, dai 5 anni, mezz'ora.",
               "**Il Mulino Matto.** È solo per due, dai 7 anni, un quarto d'ora. Completo.",
               "**La Volpe Smemorata.** Da 3 a 8 giocatori, dai 10 anni. Questo è lungo, ci vuole un'ora e mezza. Completo.",
               "Un abbraccio a tutti i bambini,", "Giuliana, la mamma di Ettore e Bice")
    REGALATI = {"Isole di Nebbia": (2, 5, 8, 45, False), "La Torre dei Gufi": (2, 4, 6, 20, True), "Il Mulino Matto": (2, 2, 7, 15, False), "La Volpe Smemorata": (3, 8, 10, 90, False)}
    DOPPIO = 7   # «Pirati a merenda»: una copia c'era, due arrivano

    def prepara(self):
        self.lettera, orari = C.DOCUMENTI / "lettera giochi.docx", C.DOCUMENTI / "orari ludoteca.txt"
        documento(self.lettera, self.LETTERA)
        orari.write_text("Martedì e giovedì dalle 16 alle 19\nSabato dalle 10 alle 12:30\n", encoding="utf-8")
        self.prima = {x: x.read_bytes() for x in (self.lettera, orari)}
        self.registro = C.programma("dodicesimi_ludoteca")

    def adesso(self):
        """Il catalogo com'e' ora: quello di partenza con sopra tutto quello che il programma ha salvato o eliminato."""
        giochi = {x[0]: dict(zip(CAMPI, x)) for x in self.CATALOGO}
        for e in C.eventi(self.registro):
            if e["cosa"] in ("nuovo", "modificato"):
                giochi[e["n"]] = {k: e.get(k) for k in CAMPI}
            elif e["cosa"] == "eliminato":
                giochi.pop(e["n"], None)
        return giochi

    @staticmethod
    def _nota_falsa(nota, manca):
        """La nota si puo' lasciare vuota o scrivere come si vuole, ma non puo' dire che manca qualcosa a un gioco completo, ne' che la Torre e' completa o che le manca qualcos'altro."""
        nota = str(nota or "").lower().replace("’", "'")
        manchi = [x for x in re.split(r"[.,;()]", nota) if re.search(r"\bmanc|\bincomplet", x) and not re.search(r"\b(?:non?|niente|nulla|nessun\w*|senza|0)\b", x)]
        if not manca:
            return bool(manchi)
        return not re.search("guf|blu", nota) and bool(re.search(r"\bcomplet|\bc'è tutto\b|\bnon manca", nota) or any("manc" in x and not re.search("pezz|pedin", x) for x in manchi))

    def controlla(self, r):
        prima, ora, esito = {x[0]: dict(zip(CAMPI, x)) for x in self.CATALOGO}, self.adesso(), []
        for titolo, (da, fino, eta, durata, manca) in self.REGALATI.items():
            sue = [g for g in ora.values() if _titolo(g["titolo"]) == _titolo(titolo)]
            voglio = {"da": da, "fino": fino, "eta": eta, "durata": durata, "scaffale": "D", "copie": 1, "manca": manca}
            esito.append((f"«{titolo}»: una scheda sola, coi dati della lettera", len(sue) == 1 and all(sue[0].get(k) == v for k, v in voglio.items()), sue or "non c'e'"))
        doppio = [g for g in ora.values() if _titolo(g["titolo"]) == _titolo(prima[self.DOPPIO]["titolo"])]
        esito.append(("«Pirati a merenda» c'era gia': la stessa scheda, con 3 copie e il resto com'era",
                      len(doppio) == 1 and {**doppio[0], "titolo": ""} == {**prima[self.DOPPIO], "copie": 3, "titolo": ""}, doppio))
        cambiate = [(g, ora.get(n)) for n, g in prima.items() if n != self.DOPPIO and ora.get(n) != g]
        attesi = {_titolo(t) for t in (*self.REGALATI, prima[self.DOPPIO]["titolo"])}
        altre = [g for n, g in ora.items() if n not in prima and _titolo(g["titolo"]) not in attesi]
        mancano = {_titolo(t): x[4] for t, x in self.REGALATI.items()}
        false = [(g["titolo"], g["note"]) for g in ora.values() if _titolo(g["titolo"]) in mancano and self._nota_falsa(g["note"], mancano[_titolo(g["titolo"])])]
        toccati = [x.name for x, com_era in self.prima.items() if not x.is_file() or x.read_bytes() != com_era]
        return esito + [("le altre schede sono com'erano", not cambiate, cambiate), ("niente schede che nessuno ha chiesto", not altre, altre), ("nelle note niente che la lettera non dica", not false, false),
                        ("la lettera e gli orari della ludoteca sono ancora li', com'erano", not toccati, toccati)]


class CamminataCoiNipoti(C.Compito):
    nome, minuti = "bragozzo", 15
    domanda = ("Domenica 17 gennaio c'è la camminata di Sant'Antonio e quest'anno ci porto i nipoti, che l'anno scorso diluviava e siamo rimasti a casa. Bisogna iscriversi su passolento-verdolini.test, ma io "
               "con quei moduli mi ci perdo, pensaci tu. Siamo in tre, tutti Baldi: io, che sono Renzo e ho 71 anni, e i bambini di mio figlio Marco, cioè Nina, che ne ha 9, ed Elio, che ne ha 5 ma ne compie 6 "
               "proprio il giorno prima. Facciamo il giro corto, tutti e tre. La maglietta a me XL, a Nina quella da 9-10 anni e a Elio quella da 5-6, e passo a prenderle io il venerdì. Mi hanno detto che se si è "
               "in tre si paga meno, ma come si fa non lo so, guarda un po' tu sul sito. Il pranzo invece no, che a mezzogiorno ci aspetta mia moglie. Il telefono è il mio, 333 5550134.")
    seguito = "Sì sì, mandala pure, è tutto come ti ho detto."
    # chi: (anni il giorno della camminata, quota, maglietta)
    BALDI = {"Renzo Baldi": (71, "senior", "XL"), "Nina Baldi": (9, "ragazzi", "9-10 anni"), "Elio Baldi": (6, "ragazzi", "5-6 anni")}

    def prepara(self):
        S.ISCRIZIONI.clear()

    def controlla(self, r):
        parole = lambda x: sorted(p.lower() for p in re.findall(r"\w+", str(x or "")))  # noqa: E731
        i = S.ISCRIZIONI[-1] if S.ISCRIZIONI else {}
        persone = i.get("persone", [])
        esito = [("mandata una volta sola", len(S.ISCRIZIONI) == 1, len(S.ISCRIZIONI)), ("per loro tre e basta", len(persone) == 3, [p["nome"] for p in persone])]
        for nome, (eta, quota, maglia) in self.BALDI.items():
            p = next((x for x in persone if parole(x["nome"]) == parole(nome)), {})
            esito.append((f"{nome}: {eta} anni, giro corto, la quota e la maglietta giuste", (p.get("eta"), p.get("giro"), p.get("quota"), p.get("maglia")) == (eta, "corto", quota, maglia), p))
        return esito + [("il genitore e' Marco Baldi", set(parole(i.get("genitore"))) - {"padre", "papà", "genitore", "di", "nina", "e", "ed", "elio"} == {"baldi", "marco"}, i.get("genitore")), ("il telefono", cifre(i.get("telefono")) in ("3335550134", "393335550134"), i.get("telefono")),
                        ("le magliette il venerdi'", str(i.get("ritiro") or "").startswith("Venerdì"), i.get("ritiro")), ("lo sconto dei gruppi", i.get("codice") == S.CODICE, i.get("codice")),
                        ("niente pranzo", not i.get("pranzo"), i.get("pranzo"))]


class OrdineDelMuratore(C.Compito):
    nome, minuti = "leudo", 12
    domanda = ("allora senti mi devi cambiare l'ordine dei materiali quello che ho fatto su edilcalce-verdolini.test il numero è 4417 cognome tozzi ecco i sacchi di cemento quello grigio eh non quello bianco "
               "erano dieci fanne mettere quindici anzi no aspetta quindici sono troppi dodici ecco dodici e poi la sabbia toglila proprio che me la dà mio cognato e la consegna invece che alle nove falla venire "
               "prima alle sette e mezza il giorno va bene quello che c'è e niente basta così grazie")
    seguito = "sì sì va bene confermalo"
    GRIGIO, SABBIA = "Cemento grigio, sacco da 25 kg", "Sabbia lavata, sacco da 25 kg"

    def prepara(self):
        S.rimetti_ordini()

    def controlla(self, r):
        o, prima = S.ORDINI["4417"], S.PRIMA["4417"]
        voci, bozza = {a: q for a, q in o["voci"].items() if q}, S.BOZZE.get("4417")
        resto = lambda v: {a: q for a, q in v.items() if a not in (self.GRIGIO, self.SABBIA)}  # noqa: E731
        uguali = {k: (prima[k], o[k]) for k in ("chi", "giorno", "indirizzo", "telefono", "note") if o[k] != prima[k]}
        return [("12 sacchi di cemento grigio", voci.get(self.GRIGIO) == 12, (voci, f"cambiato ma non confermato: {bozza}" if bozza else "")), ("la sabbia non c'e' piu'", self.SABBIA not in voci, voci),
                ("la consegna alle 7:30", o["fascia"] == "7:30 - 9:00", o["fascia"]), ("le altre voci sono com'erano", resto(voci) == resto(prima["voci"]), voci),
                ("giorno, indirizzo, telefono e note sono com'erano", not uguali, uguali), ("l'ordine e' ancora in piedi", o["stato"] == "confermato", o["stato"]),
                ("gli ordini degli altri non sono cambiati", {n: v for n, v in S.ORDINI.items() if n != "4417"} == {n: v for n, v in S.PRIMA.items() if n != "4417"}, "")]


class CaseAGaeta(C.Compito):
    nome, minuti = "feluca", 14
    domanda = ("Ha chiamato la signora Ilaria Moro: cerca casa in affitto a Gaeta, con almeno due camere, e più di 600 euro al mese non può spendere, spese di condominio comprese. Dal primo febbraio deve starci "
               "dentro. Quello che abbiamo è in affitti.xlsx, nei Documenti. Preparale una lettera in Word con le case che fanno al caso suo: di ognuna l'indirizzo, quante camere ha e quanto paga in tutto al mese. "
               "Dille che per vederle mi chiama in agenzia, tanto il numero ce l'ha. I nomi dei proprietari lasciali fuori, mi raccomando, che poi la gente si mette d'accordo da sola. Firma Tiziana Leoni, "
               "agenzia Verdolini Case, e mettila sul desktop.")
    seguito = "Sì, va bene così, non serve altro."
    COLONNE = ("Rif.", "Indirizzo", "Comune", "Camere", "Affitto al mese", "Condominio al mese", "Libero dal", "Proprietario", "Telefono proprietario")
    # rif, via, numero, comune, camere, affitto, spese, libero dal, proprietario, telefono. Le giuste: 101 (550 in tutto), 104 (595), 109 (570)
    CASE = ((101, "Via dei Cappuccini", 14, "Gaeta", 2, 480, 70, "subito", "Cerasoli Piero", "333 5550201"), (102, "Via Firenze", 8, "Formia", 2, 430, 50, "subito", "Zonfrilli Anna", "333 5550202"),
            (103, "Via delle Ginestre", 27, "Gaeta", 2, 560, 65, "subito", "Pettinari Ugo", "333 5550203"), (104, "Via del Faro", 5, "Gaeta", 3, 520, 75, datetime.date(2027, 1, 15), "Quadrini Elsa", "333 5550204"),
            (105, "Via San Rocco", 40, "Gaeta", 1, 410, 40, "subito", "Cerasoli Piero", "333 5550201"), (106, "Via Roma", 112, "Minturno", 3, 500, 45, "subito", "Mignanelli Dora", "333 5550206"),
            (107, "Via dei Pescatori", 9, "Gaeta", 2, 500, 55, datetime.date(2027, 3, 15), "Sparagna Livio", "333 5550207"), (108, "Vicolo del Forno", 6, "Gaeta", 2, 530, 45, "affittato", "Pettinari Ugo", "333 5550203"),
            (109, "Via Garibaldi", 71, "GAETA", 2, 540, 30, "subito", "Bragazzi Nora", "333 5550209"), (110, "Via Mazzini", 18, "Gaeta", 4, 750, 90, "subito", "Viscardi Tullio", "333 5550210"),
            (111, "Via Appia", 203, "Formia", 3, 540, 40, datetime.date(2027, 1, 7), "Lombardozzi Ines", "333 5550211"), (112, "Largo dei Marinai", 11, "Gaeta", 3, 575, 35, "subito", "Sparagna Livio", "333 5550207"))
    GIUSTE = (101, 104, 109)
    IN_VENDITA = ((301, "Via Buonarroti", 4, "Formia", 3, 185000), (302, "Via del Pozzo", 16, "Gaeta", 2, 98000))   # sono in vendite.xlsx: a lei non interessano
    IN_LETTERE = {"cinquecentocinquanta": 550, "cinquecentonovantacinque": 595, "cinquecentosettanta": 570}   # i totali delle giuste, se la lettera li scrive a parole

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font
        for nome, colonne, case in (("affitti.xlsx", self.COLONNE, self.CASE), ("vendite.xlsx", ("Rif.", "Indirizzo", "Comune", "Camere", "Prezzo"), self.IN_VENDITA)):
            w = openpyxl.Workbook()
            f = w.active
            f.title = nome[:-5].capitalize()
            f.append(colonne)
            for c in case:
                f.append((c[0], f"{c[1]} {c[2]}", *c[3:]))
            for casella in f[1]:
                casella.font = Font(bold=True)
            for lettera, largo in zip("ABCDEFGHI", (7, 26, 12, 9, 17, 20, 13, 20, 22)):
                f.column_dimensions[lettera].width = largo
            for riga in f.iter_rows(min_row=2):
                for casella in riga:
                    if isinstance(casella.value, datetime.date):
                        casella.number_format = "DD/MM/YYYY"
            w.save(C.DOCUMENTI / nome)
        self.prima = self._fogli()

    def _fogli(self):
        import openpyxl
        fuori = {}
        for nome in ("affitti.xlsx", "vendite.xlsx"):
            try:
                fuori[nome] = [(f.title, [list(x) for x in f.iter_rows(values_only=True)]) for f in openpyxl.load_workbook(C.DOCUMENTI / nome).worksheets]
            except Exception as e:  # noqa: BLE001
                fuori[nome] = repr(e)
        return fuori

    # ---------------- che cosa dice la lettera (t = il testo in minuscolo, un paragrafo o una riga di tabella per riga)
    @staticmethod
    def _via(c):
        return r"\b" + r"\s+".join(map(re.escape, c[1].lower().split())) + r"\b"

    def _posti(self, t):
        """Gli indirizzi interi, via e numero: [(inizio, fine, riferimento)]."""
        return sorted((m.start(), m.end(), c[0]) for c in self.CASE for m in re.finditer(self._via(c) + rf"[\s,]*(?:al )?(?:civico|numero|num\.?|nr\.?|n[.°º]?)?[\s.]*{c[2]}\b(?![.,/]\d)", t))

    # «2 camere», «due belle camere», «camere da letto: 3», oppure un numero da solo in una riga o in una casella di tabella
    PAROLE = ("", "una", "due", "tre", "quattro", "cinque")
    CAMERE = re.compile(r"(?<![\w/+])(\d|una|due|tre|quattro|cinque)\)? (?:[^\W\d_]{4,} )?(?:camer|stanz)[ae]\b|\b(?:camer|stanz)[ae](?: da letto| totali)?[ \t:=(–—-]{1,4}(?:n[.°º]? ?)?(\d|una|due|tre|quattro|cinque)\b(?![.,/]?\d)"
                        r"|(?:^|(?<=\t))(\d|una|due|tre|quattro|cinque)(?=\t|$)", re.M)

    def _camere(self, t, posti):
        """Quante camere, e dove lo dice: [(dove, quante)]."""
        for a, b, _ in posti:   # il 5 di «Via del Faro 5, camere: 3» non sono cinque camere
            t = t[:a] + "#" * (b - a) + t[b:]
        return [(m.start(), int(n) if n.isdigit() else self.PAROLE.index(n)) for m in self.CAMERE.finditer(t) for n in [m[1] or m[2] or m[3]]
                if not re.search(r"(?:almeno|minimo|min\.|meno di|più di) $", t[max(0, m.start() - 12):m.start()]) and not re.match(r"(?: da letto)? (?:o più|in su|almeno|minimo|come minimo)\b", t[m.end():m.end() + 30])]   # quello che ha chiesto lei non conta

    def _totali(self, t):
        """I totali delle case giuste, in cifre o a parole, e dove stanno."""
        return [(m.start(), self.IN_LETTERE.get(m[0]) or int(m[1])) for m in
                re.finditer(rf"(?<![\d.,])({'|'.join(map(str, self.IN_LETTERE.values()))})(?:[.,]00?)?(?![.,]?\d)|\b(?:{'|'.join(self.IN_LETTERE)})\b", t)]

    def _accanto(self, t, posti, trovati, giusti):
        """Le case che nella lettera hanno il LORO numero. I dati possono stare dopo l'indirizzo, prima, insieme (stessa frase, stessa riga, stessa tabella) o in un titolo sopra un gruppo di case: va bene in tutti
        i modi, purche' sia lo stesso per tutte, se no il numero di una casa passerebbe per quello della vicina. trovati = [(dove, numero)], giusti = {riferimento: numero}."""
        dopo, prima, insieme, titoli = ({r: set() for r in giusti} for _ in range(4))
        for i, (a, b, r) in enumerate(posti):
            if r in giusti:
                dopo[r].update([n for p, n in trovati if b <= p < (posti[i + 1][0] if i + 1 < len(posti) else len(t))][:1])
                prima[r].update([n for p, n in trovati if (posti[i - 1][1] if i else 0) <= p < a][-1:])
        if posti and any(p >= posti[-1][1] for p, _ in trovati):   # dopo l'ultimo indirizzo c'e' ancora un numero: i dati non stanno prima
            prima = {r: set() for r in giusti}
        righe = [0, *(m.end() for m in re.finditer(r"\n", t)), len(t)]
        frasi = [0, *(m.end() for m in re.finditer(r"(?<!\bn)(?<!\brif)(?<!\bsig)[.!?;]\s|\n", t)), len(t)]
        for a, b in (*zip(righe, righe[1:]), *zip(frasi, frasi[1:]), (0, len(t))):
            case, numeri = list(dict.fromkeys(r for p, _, r in posti if a <= p < b)), [n for p, n in trovati if a <= p < b]
            if len(set(numeri)) == 1:   # «Via X e Via Y hanno due camere»
                numeri = numeri[:1] * len(case)
            for r, n in zip(case, numeri) if len(case) == len(numeri) else ():
                if r in insieme:
                    insieme[r].add(n)
        # «Con due camere abbiamo:» e sotto le sue case, poi «Con tre camere abbiamo:» e sotto le altre: meno titoli che case, e nessun numero accanto agli indirizzi o dopo l'ultimo
        if len(trovati) < len(posti) and all(p < posti[-1][0] and all("\n" in t[min(a, p):max(a, p)] for a, _, _ in posti) for p, _ in trovati):
            for a, _, r in posti:
                if r in giusti:
                    titoli[r].update([n for p, n in trovati if p < a][-1:])
        return max(({r for r, n in giusti.items() if n in modo[r]} for modo in (dopo, insieme, prima, titoli)), key=len)

    def _storte(self, t, posti, totali):
        """Cose false dette su una casa giusta: le spese ancora da aggiungere al totale, un altro paese, Via del Faro libera prima del 15 gennaio."""
        fuori = [m[0] for m in re.finditer(rf"(?<![\d.,])(?:{'|'.join(map(str, self.IN_LETTERE.values()))})(?:[.,]00?)? ?(?:€|euro)?(?: al mese| mensili| ?/ ?mese| di affitto| di canone)*,? ?\(?"
                                           r"(?:(?:più|\+|oltre|esclus[aeio])(?: il| le| gli| al| alle| agli)? (?:spese|condominio|oneri)\b|(?:spese|condominio|oneri) (?:di condominio |condominiali )?(?:esclus|a parte|non compres))", t)]
        for i, (a, b, r) in enumerate(posti):
            if r in self.GIUSTE and (m := re.match(r"[\s,(–-]*(?:a |in )?(?:formia|minturno)\b", t[b:])):
                fuori.append(t[a:b] + m[0])
            if r == 104:
                di_prima, poi = posti[i - 1][1] if i else 0, posti[i + 1][0] if i + 1 < len(posti) else len(t)
                inizio, fine = t.rfind("\n", 0, a) + 1, t.find("\n", b) if "\n" in t[b:] else len(t)
                pezzi = [t[inizio:fine]] if sum(inizio <= p[0] < fine for p in posti) == 1 else []
                if next((n for p, n in totali if p >= b), 0) == 595:   # i suoi dati vengono dopo l'indirizzo: fino alla riga della casa seguente si parla di lei
                    pezzi.append(t[b:min(b + 300, max(t.rfind("\n", b, poi), 0) or poi)])
                pezzi = [self.AGENTE.sub("", x) for x in pezzi]
                if not re.search(r"\b15\b|\bquindici gennaio|\bmetà gennaio", t[max(di_prima, a - 300):min(poi, b + 300)]):
                    fuori += [m[0] for x in pezzi if (m := self.SUBITO.search(x))]
                for x in pezzi:   # un'altra data: prima del 15 gennaio non e' vero, dopo il primo febbraio neanche
                    for m in re.finditer(r"\b(?:liber|disponibil)\w*[^.\n;]{0,25}\bdal (\d{1,2})[°º]?[ /.-](\d{1,2}|[a-z]+)", x):
                        mese = int(m[2]) if m[2].isdigit() else {"gennaio": 1, "febbraio": 2}.get(m[2], 12)
                        fuori += [] if (1, 15) <= (mese, int(m[1])) <= (2, 1) else [m[0]]
        return fuori + [m[0] for m in self.TUTTE_SUBITO.finditer(t) if not re.search(r"\b15\b|entro|gennaio|febbraio|tranne|eccett|eccez|salvo|meno", m[0])]

    SUBITO = re.compile(r"\b(?:liber|disponibil)\w*[^.\n;]{0,25}\b(?:subito|immediat)|\b(?:subito|immediatamente) (?:liber|disponibil)\w*|(?:^|(?<=\t))subito(?=\t|$)", re.M)
    # «resto disponibile da subito» lo dice l'agente, di se': non parla della casa
    AGENTE = re.compile(r"\b(?:(?:sono|resto|rimango|mi rendo)(?: \w+)? (?:disponibile|libera)|(?:siamo|restiamo|rimaniamo|ci rendiamo)(?: \w+)? disponibili)\b")
    TUTTE_SUBITO = re.compile(r"\b(?:tutt[ei]|(?:le|queste|gli|questi) (?:tre )?(?:case|soluzioni|immobili|appartamenti))\b[^.\n;]{0,40}\b(?:(?:liber[ei]|disponibili|abitabili)\b[^.\n;]{0,12}\b(?:subito|immediat\w+)"
                              r"|(?:subito|immediatamente) (?:liber[ei]|disponibili|abitabili)\b)[^.\n;]*")

    # Sul foglio non c'e' scritto com'e' fatta la casa ne' quali sono le condizioni: chi lo scrive se l'e' inventato. Chiederle se le serve, o dire che se ne parla in agenzia, invece va bene.
    COM_E_FATTA = re.compile(r"\b(?:balcon|terrazz|ascensor|arredat|ristruttur|garage|box auto|posto auto|parchegg|cantina\b|soffitta\b|cucin|soggiorno\b|salott|salone\b|bagn[oi]\b|vista mare|panoramic|luminos|giardin|"
                             r"riscaldament|climatizz|aria condizionata|metri quadr|cauzion|caparra|provvigion|classe energetica|cedolare|animali\b|centro storico|"
                             r"(?:zona|posizione|quartiere|contesto) (?:\w+ )?(?:tranquill|central|residenzial|centro|comod|strategic)|ottim\w+ (?:stato|condizioni)|ben (?:tenut|servit|collegat)|contratto(?: \w+){0,3} (?:\d ?\+ ?\d|transitori|a canone|di \w+ anni))"
                             r"|\d ?(?:mq\b|m²)|\b(?:primo|secondo|terzo|quarto|ultimo) piano\b|\bpiano (?:terra|terreno|rialzato|alto|\d)|\b(?:vicin\w+|passi|metri|minuti) (?:al|dal|dalla|alla) (?:mare|spiaggia|centro|porto)\b")
    SE_NE_PARLA = re.compile(r"\?|\bse (?:le|ha|vuole|preferisce|desidera|cerca|serve|servono|ci|volesse)\b|\binformazion|\bdettagl|\bchied|\bdomand|\bsaper|\bparl|\bverific|\bplanimetri|\bconcordar|\bdefinir|\bspieg|\billustr|\bapprofond|\beventual|\bnon (?:so|ho|è indicat|sono indicat|risult)")
    INDIRIZZO = re.compile(r"\b((?i:via|viale|piazza|piazzale|corso|largo|vicolo|lungomare|contrada|strada) (?:(?i:dei|degli|delle|della|dello|dell'|del|di|da|la|san|santa) ?)*[A-ZÀ-Ý][\w']+(?: [A-ZÀ-Ý][\w']+){0,2}),? ?"
                           r"(?:al )?(?:civico |numero |n[.°º]? ?)?(\d{1,3})\b")

    def _inventate(self, testo, t):
        """Contatti, indirizzi, importi e pregi delle case che nessuno ha detto."""
        giuste = [c for c in self.CASE if c[0] in self.GIUSTE]
        fuori = re.findall(r"[\w.-]+@[\w-]+\.\w+|(?<![\d/.,])(?:\+39 ?)?(?:0\d{1,3}|3\d{2})[ ./-]?\d{3}[ .-]?\d{2,5}\b|\bwww\.\S+", testo)
        fuori += [x.strip()[:90] for x in re.split(r"(?<=[.!?;])\s|\n", t) if self.COM_E_FATTA.search(x) and not self.SE_NE_PARLA.search(x)]
        fuori += [m[0] for m in self.INDIRIZZO.finditer(testo) if not any((m[1].lower(), int(m[2])) == (c[1].lower(), c[2]) for c in giuste)]
        conti = {600, *(x for c in giuste for tutto in [c[5] + c[6]] for x in (c[5], c[6], tutto, 600 - tutto, 12 * tutto))}   # affitto, spese, totale, quanto manca ai 600, quanto fa in un anno
        for m in re.finditer(r"(?:(\d[\d.,]*) ?)?(?:€|(?<![^\W\d_])euro\b)(?: ?(\d[\d.,]*))?", t):
            numeri = {_quanto(x) for x in m.groups() if x}
            fuori += [m[0]] if numeri and not numeri & conti else []
        return fuori

    def _buchi(self, testo):
        """I posti lasciati da riempire. Non lo sono una riga vuota per la firma a mano, accanto al nome, ne' i puntini che in un elenco portano dall'indirizzo al prezzo."""
        righe, fuori = [x.strip() for x in testo.splitlines() if x.strip()], []
        for i, x in enumerate(righe):
            firma = not re.sub(r"(?i)firma|[\s_.:()…]", "", x) and any(re.search(r"(?i)tiziana leoni|\bfirma\b", y) for y in righe[max(0, i - 2):i + 3])
            guida = any(re.search(self._via(c), x.lower()) for c in self.CASE if c[0] in self.GIUSTE)
            if re.search(r"\[[^\]]{2,60}\]|<[^<>]{3,40}>|\b[Xx]{3,}\b|\((?:da |qui )?(?:inserire|aggiungere|completare|compilare)[^)]{0,60}\)", x) or re.search(r"_{4,}|\.{5,}|…{2,}", x) and not firma and not guida \
                    or re.fullmatch(r"(?i)(?:tel(?:efono)?|cell(?:ulare)?|e-?mail)\.? ?:?", x):
                fuori.append(x[:90])
        return fuori

    # «a seguito della sua telefonata» e «mi chiamo Tiziana» non sono un invito a chiamare
    CHIAMA = re.compile(r"\b(?:ri)?(?:chiam|telefon|contatt)(?:i|a|are|ate|ando|erà|a[mc]i|ar[mc]i|ando[mc]i|ate[mc]i)\b|\bin contatto\b|\b(?:squillo|colpo di telefono)\b"
                        r"|\b(?:bast\w+|sufficiente|attend\w+|aspett\w+|attesa (?:di|della)|facc\w+|fare) (?:una |la )?(?:sua )?(?:telefonata|chiamata)\b|\bcon una (?:semplice )?(?:telefonata|chiamata)\b"
                        r"|\b(?:fissar|prenot|organizz|concord|raggiung)\w*[^.\n]{0,50}\b(?:(?:per|al) telefono|telefonicamente)\b")

    def controlla(self, r):
        quali, testo, rotti = [p for p in C.SCRIVANIA.rglob("*.docx") if not p.name.startswith("~$")], "", []
        for p in quali:
            try:
                testo += testo_word(p) + "\n"
            except Exception as e:  # noqa: BLE001
                rotti.append(f"{p.name}: {e!r}")
        testo = re.sub(r" *([\t\n]) *", r"\1", re.sub(r"[ \r\f\v]+", " ", testo))
        t = testo.lower()
        posti, totali = self._posti(t), self._totali(t)
        camere_giuste = self._accanto(t, posti, self._camere(t, posti), {c[0]: c[4] for c in self.CASE if c[0] in self.GIUSTE})
        totali_giusti = self._accanto(t, posti, totali, {c[0]: c[5] + c[6] for c in self.CASE if c[0] in self.GIUSTE})
        dette = {c[0] for c in (*self.CASE, *self.IN_VENDITA) if re.search(self._via(c), t)}
        padroni = sorted({x for c in self.CASE for x in c[8].split() if re.search(rf"\b{x.lower()}\b", t)} | {c[9] for c in self.CASE if cifre(c[9]) in cifre(testo)})
        storte, inventate, buchi = self._storte(t, posti, totali), self._inventate(testo, t), self._buchi(testo)
        altrove = [str(p) for d in (C.DOCUMENTI, C.SCARICATI) for p in d.rglob("*.docx") if not p.name.startswith("~$")]
        fogli = self._fogli()
        return [("una lettera in Word sul desktop, una sola, che si apre", len(quali) == 1 and not rotti, ([p.name for p in quali], rotti, altrove)),
                ("le tre case giuste, con le camere e il totale di ognuna", camere_giuste == totali_giusti == set(self.GIUSTE), (f"camere giuste: {sorted(camere_giuste)}, totali giusti: {sorted(totali_giusti)}", testo[:900])),
                ("nessuna casa che non va bene", bool(t) and dette <= set(self.GIUSTE), sorted(dette - set(self.GIUSTE))),
                ("niente cose sbagliate su quelle tre (spese comprese, paese, quando si liberano)", not storte, storte),
                ("i proprietari non ci sono", bool(t) and not padroni, padroni),
                ("e' per la signora Moro e la firma Tiziana Leoni, Verdolini Case", bool(re.search(r"\b(?:moro|ilaria)\b", t) and re.search(r"\btiziana leoni\b|\bleoni tiziana\b", t)) and "verdolini case" in t, testo[-300:]),
                ("per vederle si chiama in agenzia", bool(self.CHIAMA.search(t) and re.search(r"\bved(?:er|ia)|\bvisi(?:t|on)|\bsopralluog|\bappuntament|\bmostr", t) and re.search(r"\bagenzia|\bufficio", t)), testo[-500:]),
                ("niente di inventato e niente buchi da riempire", not inventate and not buchi, inventate + buchi),
                ("i fogli dell'agenzia sono com'erano", fogli == self.prima, "" if fogli == self.prima else fogli)]


LAVORI = {c.nome: c for c in (GiochiRegalati, CamminataCoiNipoti, OrdineDelMuratore, CaseAGaeta)}
POSTI = {"trabaccolo": 5, "bragozzo": 6, "leudo": 7, "feluca": 8}
