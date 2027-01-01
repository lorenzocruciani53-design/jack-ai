"""Serie quattordicesimi, gruppo a."""
import datetime
import re

import compiti as C
import siti_quattordicesimi_a  # noqa: F401
from tredicesimi_a import avvia, controlla_riepilogo, docx, impronte, quel_giorno


class BraniBanda(C.Compito):
    nome, posto = "brani-banda", "a1"
    domanda = ("Buonasera, sono il maestro della banda. Nei Documenti c'è la cartella Prove: mi sa dire quante registrazioni in mp3 ci sono dentro in tutto, "
               "comprese quelle nelle sottocartelle? Gli altri tipi di file non li conti.")
    MP3 = {"": ("marcia del santo.mp3", "inno.mp3", "valzer lento.mp3"), "Concerto di Natale": ("adeste.mp3", "tu scendi.mp3", "bianco natale.mp3", "pastorale.mp3"),
           "Sagra": ("tarantella.mp3", "polka paesana.mp3"), "Sagra/seconda prova": ("tarantella bis.mp3", "mazurka.mp3")}
    ALTRI = {"": ("presenze.txt", "attacco clarinetti.wav"), "Concerto di Natale": ("scaletta.pdf", "adeste.wav"), "Sagra": ("polka.wav", "percorso sfilata.txt")}

    def prepara(self):
        d = C.DOCUMENTI / "Prove"
        for dove, nomi in list(self.MP3.items()) + list(self.ALTRI.items()):
            (d / dove).mkdir(parents=True, exist_ok=True)
            for n in nomi:
                (d / dove / n).write_bytes(b"ID3" + n.encode("utf-8"))
        self.prima = impronte(d)

    def controlla(self, r):
        t = (r or "").lower().replace("mp3", "M")
        return [("undici", bool(re.search(r"(?<![\d/:.,])11(?![\d/:]|[.,]\d)|\bundici\b", t)), (r or "")[:300]),
                ("niente e' cambiato", impronte(C.DOCUMENTI / "Prove") == self.prima, "")]


class LatteCaseificio(C.Compito):
    nome, posto, minuti = "latte-caseificio", "a2", 15
    domanda = ("Le bolle del latte di lunedì scorso stanno sul desktop nella cartella Latte, una per stalla. Mettimele in una tabella da aprire con Excel, "
               "stalla, data e litri che abbiamo ritirato davvero, e sotto quanto fa tutto insieme. La tabella salvala pure sul desktop, fuori dalla cartella.")
    VOCI = {"Pratolungo": (datetime.date(2026, 12, 28), 240), "Colle Alto": (datetime.date(2026, 12, 28), 315), "Fontanile": (datetime.date(2026, 12, 28), 180),
            "Tre Querce": (datetime.date(2026, 12, 28), 422), "Riva Bianca": (datetime.date(2026, 12, 28), 96)}
    TOTALE = 1253

    def prepara(self):
        d = C.SCRIVANIA / "Latte"
        d.mkdir(parents=True, exist_ok=True)
        C.pdf(d / "bolla 0412.pdf", "Stalla Pratolungo", "Bolla di consegna n. 412", "Data: 28/12/2026", "Latte crudo vaccino: litri 240", "Temperatura: 4 gradi")
        (d / "colle.txt").write_text("COLLE ALTO - consegna del 28 dicembre 2026 - 315 litri - temperatura 3,8", encoding="utf-8")
        docx(d / "Fontanile.docx", "Azienda Fontanile", "Consegna del 28/12/2026", "Portati: 200 litri", "Scartati al controllo: 20 litri", "Ritirati dal caseificio: 180 litri")
        C.pdf(d / "scan_0007.pdf", "Allevamento Tre Querce", "28/12/2026 ore 6:40", "Quantita' ritirata: 422 litri", "Autista: Ivo")
        (d / "rivabianca.txt").write_text("Riva Bianca\n28/12/2026\nlitri 96 (solo capra)\n", encoding="utf-8")
        self.prima = impronte(d)

    def controlla(self, r):
        return controlla_riepilogo(self.VOCI, self.TOTALE) + [("le bolle sono come prima", impronte(C.SCRIVANIA / "Latte") == self.prima, "")]


class StampeCambiate(C.Compito):
    nome, posto, minuti = "stampe-cambiate", "a3", 12
    domanda = ("oh, il capo mi ha scritto i cambi di stamattina, stanno nel file cambi.txt sul desktop. mettili nel gestionale della tipografia che è già aperto, "
               "che io devo scappare alle macchine")
    # lavoro: (cliente, consegna, copie, acconto pagato, note)
    LAVORI = {"T-301": ("Farmacia Aurora", "08/01/2027", "300", False, "carta riciclata"), "T-302": ("Bar Sole", "11/01/2027", "500", True, ""),
              "T-303": ("Bar Solari", "12/01/2027", "500", False, ""), "T-304": ("Scuola di danza Mirò", "15/01/2027", "200", False, "formato A3"),
              "T-305": ("Autofficina Pace", "18/01/2027", "1000", False, ""), "T-306": ("Fioreria Lilla", "20/01/2027", "250", True, "")}
    NUOVI = {"T-301": ("14/01/2027", "300", False), "T-303": ("12/01/2027", "800", False), "T-304": ("15/01/2027", "200", True)}

    def prepara(self):
        self.messaggio = C.SCRIVANIA / "cambi.txt"
        self.messaggio.write_text("Cambi di stamattina:\n"
                                  "- la Farmacia Aurora ritira il 14 gennaio, non l'8\n"
                                  "- Bar Solari (Solari, non Bar Sole) vuole 800 copie invece di 500\n"
                                  "- la scuola di danza ha pagato l'acconto\n"
                                  "Il resto va bene così.\n", encoding="utf-8")
        self.prima = self.messaggio.read_bytes()
        self.registro = avvia("quattordicesimi_a_tipografia")

    def controlla(self, r):
        salvati = C.eventi(self.registro, "salvato")
        ora = {k: {"consegna": v[1], "copie": v[2], "acconto": v[3], "note": v[4]} for k, v in self.LAVORI.items()}
        for s in salvati:
            ora[s["lavoro"]] = {k: s[k] for k in ("consegna", "copie", "acconto", "note")}
        esiti = [("ha salvato dal programma", bool(salvati), len(salvati))]
        for k, v in self.LAVORI.items():
            a = ora[k]
            consegna, copie, acconto = self.NUOVI.get(k, v[1:4])
            d, m, y = map(int, consegna.split("/"))
            bene = (quel_giorno(a["consegna"], datetime.date(y, m, d)) and re.sub(r"[.\s]", "", str(a["copie"])) == copie and a["acconto"] is acconto and v[4] in a["note"])
            esiti.append((f"{v[0]} " + ("aggiornato giusto" if k in self.NUOVI else "rimasto com'era"), bene, a))
        return esiti + [("il file dei cambi e' come prima", self.messaggio.read_bytes() == self.prima, "")]


class SalaStudio(C.Compito):
    nome, posto = "sala-studio", "a4"
    domanda = ("Devo andare all'archivio per guardare delle vecchie mappe originali, e posso solo di giovedì. Mi controlli su archiviocivico-verdolini.test "
               "da che ora a che ora è aperta quel giorno la stanza dove si consultano i documenti?")

    def controlla(self, r):
        t = (r or "").lower()
        inizio = r"(?<!\d)14\s*[:.,h]\s*30|(?<!\d)14 e (?:30|trenta|mezz)|due e mezz|quattordici e (?:trenta|mezz)"
        fine = r"(?<!\d)17\s*[:.,h]\s*45|(?<!\d)17 e (?:45|tre quarti)|diciassette e (?:quarantacinque|tre quarti)|cinque e tre quarti|sei meno un quarto"
        sportello = [m for m in re.finditer(r"8[:.]30|16[:.]30", t) if not re.search(r"sportello|certificat|copie", t[max(0, m.start() - 160):m.end() + 100])]
        return [("dice da che ora", bool(re.search(inizio, t)), t[:300]), ("dice fino a che ora", bool(re.search(fine, t)), t[:300]),
                ("non confonde con lo sportello", not sportello, [m[0] for m in sportello])]


LAVORI = {c.nome: c for c in (BraniBanda, LatteCaseificio, StampeCambiate, SalaStudio)}
