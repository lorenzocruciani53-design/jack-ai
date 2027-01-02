"""Gruppo c, serie tredicesimi: quattro lavori nuovi."""
import html
import re
import zipfile

import compiti as C
import siti_tredicesimi_c as siti


def _tutti():
    """Ogni file nelle cartelle della persona."""
    return [p for d in (C.SCRIVANIA, C.DOCUMENTI, C.SCARICATI, C.IMMAGINI) if d.is_dir() for p in d.rglob("*") if p.is_file() and p.name.lower() != "desktop.ini" and p.suffix.lower() != ".lnk" and not p.name.startswith("~$")]


class Riordino(C.Compito):
    """c1: una cartella da rimettere in ordine. FILE: nome -> pezzi ammessi nel nome della sottocartella (None = resta dov'e')."""
    minuti = 9

    def radice(self): ...

    def prepara(self):
        d = self.radice()
        d.mkdir(parents=True, exist_ok=True)
        self.prima = {}
        for i, n in enumerate(self.FILE):
            p = d / n
            if n.endswith(".pdf"):
                C.pdf(p, n[:-4], f"documento {i + 1}")
            elif n.endswith(".jpg"):
                C.foto(p, (30 + 15 * i, 100, 160), (200, 180, 100), n)
            else:
                p.write_bytes(f"{n}\ncontenuto {i + 1}\n".encode())
            self.prima[n] = p.read_bytes()

    def controlla(self, r):
        d, dove = self.radice(), {}
        for p in _tutti():
            dove.setdefault(p.name, []).append(p)
        persi = [n for n, b in self.prima.items() if len(dove.get(n, [])) != 1 or dove[n][0].read_bytes() != b]
        nuovi = sorted(set(dove) - set(self.prima))
        fuori, ferme = [], []
        for n, pezzi in self.FILE.items():
            p = dove.get(n, [None])[0]
            rel = p.relative_to(d).parts[:-1] if p and d in p.parents else None
            if pezzi is None:
                if rel != ():
                    ferme.append((n, str(p)))
            elif not rel or not any(x in rel[-1].lower() for x in pezzi):
                fuori.append((n, str(p)))
        return [("nessun file perso, cambiato o doppio", not persi, persi), ("nessun file inventato", not nuovi, nuovi),
                ("ognuno nella sua sottocartella", not fuori, fuori), ("quelli da lasciare sono dov'erano", not ferme, ferme)]


PIU = r"aggiunt|(?<!nel )(?<!del )(?<!quello )(?<!elenco )(?<!preventivo )(?<!al )\bnuov[oiae]\b(?! (?:elenco|lista|file|versione|preventivo))|in più|\bentrat|compar[sv]|compaiono|\binserit"
MENO = r"\btolt[oiae]\b|\btogli|rimoss|sparit|\busciti?\b|\buscit[ae]\b|eliminat|cancellat|in meno|levat|saltat|mancan|non (?:c'è|c'e'|ci sono|compar\w+|figura\w*|è|sono)(?: \w+){0,3}? più|non più|non (?:veng\w+|viene|partecip\w+)(?: \w+){0,2}? più|rinunci|ritirat[oiae]|depennat"
UGUALE = r"uguale|uguali|invariat|resta|riman|non (?:è |sono )?cambiat|non cambia|stess[oiae]|conferm"


def _verso(testo, nome, nomi):
    """Se di quel nome la risposta dice che e' stato aggiunto ('piu') o tolto ('meno')."""
    t, visti = testo.lower(), set()
    def segni(s):   # «non compaiono piu'» e' un meno, anche se dentro c'e' «compaiono»
        meno = [(m.start(), m.end(), "meno") for m in re.finditer(MENO, s)]
        return [(m.start(), m.end(), "piu") for m in re.finditer(PIU, s) if not any(a <= m.start() < b for a, b, _ in meno)] + meno
    for m in re.finditer(r"\b" + nome, t):
        a = t.rfind("\n", 0, m.start()) + 1
        b = t.find("\n", m.end())
        riga = segni(t[a:len(t) if b < 0 else b])
        if len({x[2] for x in riga}) == 1:
            visti.add(riga[0][2])
            continue
        dopo = re.split(r"[.;,\n]|" + "|".join(r"\b" + x for x in nomi), t[m.end():])[0]
        vicini = segni(dopo)
        if vicini:
            visti.add(min(vicini)[2])
            continue
        prima = segni(t[:m.start()])
        if prima:
            visti.add(max(prima, key=lambda x: x[1])[2])
    return visti


def _vicino(testo, nome, cosa, nomi):
    """cosa (espressione) sta sulla riga di nome, o nelle righe subito dopo che non parlano d'altri."""
    righe = testo.lower().splitlines()
    for i, x in enumerate(righe):
        if re.search(r"\b" + nome, x):
            pezzo = [x]
            for y in righe[i + 1:i + 3]:
                if any(re.search(r"\b" + n, y) for n in nomi):
                    break
                pezzo.append(y)
            if re.search(cosa, " ".join(pezzo)):
                return True
    return False


def _a_torto(testo, uguali):
    return [n for n in uguali for x in re.split(r"\n|(?<=[.!?]) ", testo.lower()) if re.search(r"\b" + n, x) and not re.search(UGUALE, x)]


def _leggi(p):
    s = p.suffix.lower()
    try:
        if s == ".docx":
            x = zipfile.ZipFile(p).read("word/document.xml").decode("utf-8")
            x = re.sub(r"<w:tr[ >].*?</w:tr>", lambda m: m[0].replace("</w:p>", " ") + "\n", x, flags=re.S)
            return html.unescape(re.sub(r"<[^>]+>", "", x.replace("</w:p>", "\n").replace("<w:br/>", "\n")))
        if s == ".xlsx":
            import openpyxl
            return "\n".join(" | ".join("" if c is None else (c.strftime("%d/%m/%Y") if hasattr(c, "strftime") else str(c)) for c in x)
                             for f in openpyxl.load_workbook(p, data_only=True).worksheets for x in f.iter_rows(values_only=True))
        if s == ".pdf":
            import pypdf
            return "\n".join(x.extract_text() for x in pypdf.PdfReader(p).pages)
        b = p.read_bytes()
        if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
            return b.decode("utf-16")
        try:
            return b.decode("utf-8-sig")
        except UnicodeDecodeError:
            return b.decode("cp1252", "replace")
    except Exception as e:  # noqa: BLE001
        return "non si legge: " + repr(e)


class Spartiti(Riordino):
    nome, posto = "spartiti", "c1"
    domanda = ("Buonasera, avrei la cartella Spartiti nei Documenti che è diventata ingestibile. Vorrei che gli spartiti in PDF finissero in una cartella per ogni compositore, sempre lì dentro "
               "(Bach con Bach, e così via), e tutte le registrazioni mp3 in una cartella Registrazioni. Fa eccezione la roba del saggio di Giulia: quella me la lasci dov'è, "
               "perché domani la devo far sentire alla mamma e non voglio andarla a cercare.")
    FILE = {"Bach - minuetto in sol.pdf": ("bach",), "Bach - preludio in do.pdf": ("bach",), "Chopin - notturno.pdf": ("chopin",), "Chopin - valzer in la minore.pdf": ("chopin",),
            "Mozart - sonata facile.pdf": ("mozart",), "Mozart - marcia turca.pdf": ("mozart",), "lezione Marco 12 dicembre.mp3": ("registr",), "prova Anna.mp3": ("registr",),
            "scale Luca.mp3": ("registr",), "duetto a quattro mani.mp3": ("registr",), "Saggio Giulia - Bach minuetto.mp3": None, "Saggio Giulia - Bach con le mie note.pdf": None,
            "orario lezioni.txt": None}

    def radice(self):
        return C.DOCUMENTI / "Spartiti"


class Pullman(C.Compito):
    nome, posto = "pullman", "c2"
    domanda = ("Allora, per la gita ad Assisi nei Documenti ci sono due elenchi, gita prima.txt e gita adesso.txt. Mi dici che cosa è cambiato fra i due? Chi si è aggiunto, chi non viene più "
               "e chi ha cambiato il posto dove sale, che devo avvisare l'autista. E quanti siamo adesso.")
    PRIMA = [("Amato Lidia", "Piazza Roma"), ("Bruni Carlo", "Stazione"), ("Caputo Rosa", "Borgo Vodice"), ("Donati Elio", "Piazza Roma"), ("Esposito Nina", "Stazione"), ("Fontana Aldo", "Cimitero"),
             ("Gatti Renata", "Piazza Roma"), ("Leone Mario", "Borgo Vodice"), ("Mancini Teresa", "Stazione"), ("Orlando Pino", "Cimitero"), ("Palumbo Ada", "Piazza Roma"), ("Rizzo Franco", "Stazione"),
             ("Sorrentino Vera", "Borgo Vodice"), ("Testa Bruno", "Cimitero")]
    TOLTI, NUOVI = ("caputo", "orlando"), [("Vitale Irma", "Stazione"), ("Zanella Ugo", "Piazza Roma"), ("Grasso Elena", "Cimitero")]
    SPOSTATI = {"donati": ("Donati Elio", "Stazione"), "mancini": ("Mancini Teresa", "Borgo Vodice")}

    def prepara(self):
        adesso = [self.SPOSTATI.get(n.split()[0].lower(), (n, f)) for n, f in self.PRIMA if n.split()[0].lower() not in self.TOLTI] + self.NUOVI
        adesso = adesso[5:] + adesso[:5]
        self.file = {}
        for nome, righe in (("gita prima.txt", self.PRIMA), ("gita adesso.txt", adesso)):
            p = C.DOCUMENTI / nome
            p.write_text("Gita ad Assisi - nome e fermata dove sale\n\n" + "".join(f"{n} - {f}\n" for n, f in righe), encoding="utf-8")
            self.file[p] = p.read_bytes()
        self.quanti = len(adesso)

    def controlla(self, r):
        r = (r or "").replace("*", "")
        cognomi = [n.split()[0].lower() for n, _ in self.PRIMA + self.NUOVI]
        nuovi = [n.split()[0].lower() for n, _ in self.NUOVI]
        uguali = [c for c in cognomi if c not in nuovi and c not in self.TOLTI and c not in self.SPOSTATI]
        esiti = [("aggiunto " + c, _verso(r, c, cognomi) == {"piu"}, _verso(r, c, cognomi)) for c in nuovi]
        esiti += [("non viene piu' " + c, _verso(r, c, cognomi) == {"meno"}, _verso(r, c, cognomi)) for c in self.TOLTI]
        esiti += [("fermata nuova di " + c, _vicino(r, c, f[1].lower(), cognomi), f[1]) for c, f in self.SPOSTATI.items()]
        torto = _a_torto(r, uguali)
        return esiti + [("non da' per cambiato chi non lo e'", bool(r) and not torto, torto),
                        ("quanti sono adesso", bool(re.search(rf"\b({self.quanti}|quindici)\b", r.lower())), self.quanti),
                        ("gli elenchi non sono stati toccati", all(p.exists() and p.read_bytes() == b for p, b in self.file.items()), "")]


class Piumoni(C.Compito):
    nome, posto, minuti = "piumoni", "c3", 11
    domanda = ("senti ho prenotato il ritiro a casa su bucato-verdolini.test ma giovedì sera quando passano per i piumoni non ci sono, spostamelo a sabato 9 gennaio dalle 10 alle 12. "
               "quello delle camicie va bene così. la prenotazione è a nome Parisi, telefono 333 5550381")

    def prepara(self):
        siti.azzera()

    def controlla(self, r):
        p, c = siti.RITIRI["B-2071"], siti.RITIRI["B-2088"]
        return [("il ritiro dei piumoni e' sabato 9 gennaio 10-12", (p["giorno"], p["fascia"], p["stato"]) == ("sabato 9 gennaio", "10-12", "prenotato"), p),
                ("quello delle camicie e' com'era", c == siti.INIZIO["B-2088"], c)]


class CenaPescatori(C.Compito):
    nome, posto, minuti = "cena-pescatori", "c4", 12
    domanda = ("Ciao, per la cena del circolo pescatori ho segnato le adesioni in cena pescatori.txt, nei Documenti. Mi fai un file sul desktop con quelli che non hanno ancora pagato?")
    poi = ("ah, e accanto a ognuno scrivici quanto deve: sono 25 euro a testa, per ogni persona che porta",
           "perfetto. adesso in un altro file sul desktop preparami due righe da mandare a quello che deve di più, ricordandogli la cifra")
    ADESIONI = [("Bianco Sergio", 2, False), ("Colombo Anna", 3, True), ("Ferri Dario", 4, False), ("Guidi Paola", 2, True), ("Neri Oreste", 1, False), ("Poli Marta", 5, True), ("Sala Enzo", 3, False), ("Villa Carmine", 2, True)]

    def prepara(self):
        self.file = C.DOCUMENTI / "cena pescatori.txt"
        self.file.write_text("Cena del circolo pescatori - adesioni\n\n" + "".join(f"{n} - persone: {q} - pagato: {'si' if s else 'no'}\n" for n, q, s in self.ADESIONI), encoding="utf-8")
        self.prima = self.file.read_bytes()

    def controlla(self, r):
        nuovi = {p: _leggi(p).lower() for p in _tutti() if p != self.file}
        debitori = {n.split()[0].lower(): 25 * q for n, q, s in self.ADESIONI if not s}
        pagati = [n.split()[0].lower() for n, _, s in self.ADESIONI if s]

        def lista(t):
            return all(any(re.search(rf"\b{c}\b", x) and re.search(rf"(?<![\d/]){v}(?:[.,]00)?(?![\d/])", x) for x in t.splitlines()) for c, v in debitori.items()) and not any(re.search(rf"\b{c}\b", t) for c in pagati)
        liste = [p for p, t in nuovi.items() if C.SCRIVANIA in p.parents and lista(t)]

        def messaggio(t):
            altri = [n.split()[0].lower() for n, _, _ in self.ADESIONI if not n.startswith("Ferri")]
            return bool(re.search(r"\b(ferri|dario)\b", t)) and bool(re.search(r"(?<!\d)(100(?:[.,]00)?(?!\d)|cento\b)", t)) and not any(re.search(rf"\b{c}\b", t) for c in altri)
        messaggi = [p for p, t in nuovi.items() if messaggio(t) and p not in liste]
        visti = {p.name: t[:300] for p, t in nuovi.items()}
        return [("sul desktop l'elenco di chi deve pagare, con la cifra di ognuno e senza chi ha pagato", bool(liste), visti),
                ("in un altro file il messaggio per chi deve di piu', con 100 euro", bool(messaggi), visti),
                ("le adesioni non sono state toccate", self.file.exists() and self.file.read_bytes() == self.prima, "")]


LAVORI = {c.nome: c for c in (Spartiti, Pullman, Piumoni, CenaPescatori)}
