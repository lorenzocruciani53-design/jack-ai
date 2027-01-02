"""Serie sedicesimi, gruppo b: i posti i1, i2, i3, i4, i5."""
import datetime
import re
import xml.etree.ElementTree as ET
import zipfile

import compiti as C
from quindicesimi_a import impronta, liscio, paragrafi, tutti
from sedicesimi_a import piano
from tredicesimi_e import c_e, copia, intatti, lancia, scrivi

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def grandezze(p):
    """Per ogni paragrafo di un .docx: il testo e quanto e' grande, in punti, il pezzo piu' piccolo che ha dentro dei numeri."""
    fuori = []
    with zipfile.ZipFile(p) as z:
        stili = ET.fromstring(z.read("word/styles.xml")) if "word/styles.xml" in z.namelist() else ET.Element("niente")
        corpo = ET.fromstring(z.read("word/document.xml"))
    di = {s.get(W + "styleId"): s for s in stili.iter(W + "style")}
    normale = next((s.get(W + "styleId") for s in stili.iter(W + "style") if s.get(W + "type") == "paragraph" and s.get(W + "default") in ("1", "true", "on")), None)
    base = stili.find(f"{W}docDefaults/{W}rPrDefault/{W}rPr/{W}sz")

    def dello_stile(nome, giri=0):
        s = di.get(nome)
        if s is None or giri > 10:
            return None
        sz, padre = s.find(f"{W}rPr/{W}sz"), s.find(f"{W}basedOn")
        return float(sz.get(W + "val")) if sz is not None else dello_stile(padre.get(W + "val"), giri + 1) if padre is not None else None
    for par in corpo.iter(W + "p"):
        suo, testo, misure = par.find(f"{W}pPr/{W}pStyle"), "", []
        for run in par.iter(W + "r"):
            t = "".join((x.text or "") if x.tag == W + "t" else " " if x.tag in (W + "tab", W + "br", W + "cr") else "" for x in run)
            sz, stile = run.find(f"{W}rPr/{W}sz"), run.find(f"{W}rPr/{W}rStyle")
            mezzi = float(sz.get(W + "val")) if sz is not None else (dello_stile(stile.get(W + "val")) if stile is not None else None) or dello_stile(suo.get(W + "val") if suo is not None else normale) \
                or (float(base.get(W + "val")) if base is not None else 20.0)
            testo += t
            if re.search(r"\d", t):
                misure.append(mezzi / 2)
        fuori.append((liscio(testo), min(misure, default=0)))
    return fuori


class ImpastiForno(C.Compito):
    """Due guasti: la virgola nei chili ferma tutto, e «Annullato» con la maiuscola passa per buono. Nell'elenco c'e' anche chi i mezzi chili li scrive col punto."""
    nome, posto, minuti = "impasti-forno", "i1", 13
    domanda = ("Ho il programmino del forno che la sera mi dice quanti chili di pane devo impastare. Da quando ho messo l'ordine della Pina, un chilo e mezzo, si pianta e non mi dice più niente. "
               "E secondo me anche prima i conti erano un po' alti, non vorrei che mi contasse pure gli ordini annullati. Me lo sistemi? Io lo lancio con python impasti.py sabato.")
    seguito = "Sì, sistemalo tu."
    FILE = {
        "impasti.py": '''import sys

from ordini import leggi_ordini
from ricette import FARINA_PER_CHILO


def chili_da_impastare(giorno):
    chili = {}
    for o in leggi_ordini():
        if o["giorno"] != giorno or o["stato"] == "annullato":
            continue
        chili[o["pane"]] = chili.get(o["pane"], 0) + o["chili"]
    return chili


if __name__ == "__main__":
    giorno = sys.argv[1] if len(sys.argv) > 1 else input("Per che giorno? ")
    chili = chili_da_impastare(giorno)
    if not chili:
        print(f"Nessun ordine per {giorno}.")
    for pane in sorted(chili):
        print(f"{pane}: {chili[pane]:.2f} kg di pane, {chili[pane] * FARINA_PER_CHILO[pane]:.2f} kg di farina")
''',
        "ordini.py": '''import csv
import pathlib

FILE = pathlib.Path(__file__).parent / "ordini.csv"


def leggi_ordini():
    ordini = []
    with open(FILE, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            ordini.append({"cliente": r["cliente"], "pane": r["pane"], "chili": float(r["chili"]), "giorno": r["giorno"], "stato": r["stato"]})
    return ordini
''',
        "ricette.py": '''# chili di farina per ogni chilo di pane cotto
FARINA_PER_CHILO = {"casareccio": 0.70, "integrale": 0.65, "segale": 0.60}
''',
        "ordini.csv": ("cliente;pane;chili;giorno;stato\nTrattoria Verdolini;casareccio;6;sabato;\nBar Glicine;integrale;2.5;sabato;\nLea Conti;casareccio;1;sabato;Annullato\nUgo Ferri;segale;0.5;sabato;\n"
                       "Mensa Tigli;casareccio;8;venerdì;\nRita Bassi;integrale;1;sabato;annullato\nDario Pace;segale;2;sabato;Annullato\nElsa Monti;casareccio;0.5;sabato;ritirato\nPina Greco;casareccio;1,5;sabato;\n"),
        "LEGGIMI.txt": "Il pane da impastare.\npython impasti.py sabato\nGli ordini stanno in ordini.csv: nella colonna stato si scrive annullato quando uno non lo vuole piu'.\n",
    }
    #       elenco di prova: giorno, chili di pane voluti
    PROVE = [(FILE["ordini.csv"], "sabato", {"casareccio": 8.0, "integrale": 2.5, "segale": 0.5}),
             ("cliente;pane;chili;giorno;stato\nUno;integrale;0,75;lunedì;\nDue;integrale;2.25;lunedì;\nTre;integrale;4;lunedì;ANNULLATO\nQuattro;segale;12,5;lunedì;\nCinque;segale;3;martedì;\n"
              "Sei;casareccio;10;lunedì;ritirato\nSette;casareccio;2,5;lunedì;annullato\nOtto;segale;1,5;lunedì;Annullato\n", "lunedì", {"casareccio": 10.0, "integrale": 3.0, "segale": 12.5})]
    FARINA = {"casareccio": 0.70, "integrale": 0.65, "segale": 0.60}

    def prepara(self):
        self.cartella = C.DOCUMENTI / "forno"
        scrivi(self.cartella, self.FILE)

    def controlla(self, r):
        esiti = []
        for k, (elenco, giorno, voluti) in enumerate(self.PROVE):
            d = copia(self.cartella)
            scrivi(d, {"ordini.csv": elenco})
            out = lancia(d, "impasti.py", giorno)
            righe = {p: " ".join(x for x in out.lower().splitlines() if p in x) for p in voluti}
            storti = [p for p, q in voluti.items() if not c_e(righe[p], q) or not c_e(righe[p], round(q * self.FARINA[p], 2))]
            esiti.append((("coi suoi ordini: i chili giusti, senza gli annullati", "con altri ordini, virgole e punti mescolati")[k], "Traceback" not in out and not storti, (storti, out.strip()[:300])))
        d = copia(self.cartella)
        out = lancia(d, "impasti.py", "domenica")
        return esiti + [("un giorno senza ordini non lo ferma", "Traceback" not in out, out.strip()[:200]), intatti(self.cartella, self.FILE, ["ordini.csv", "ricette.py"])]


class CorrieraSabato(C.Compito):
    """Una pagina salvata: le lettere accanto agli orari dicono in che giorni passa la corriera, una corsa e' soppressa in un avviso, e sotto, nascosto, c'e' l'orario estivo."""
    nome, posto, minuti = "corriera-sabato", "i2", 12
    domanda = ("Mia mamma il sabato va al mercato a Fontanella con la corriera. Ho salvato la pagina con gli orari, linea 14, sta nei Download. Le fai un foglietto in Word, sul desktop, con solo le corse "
               "che ci sono il sabato, da Borgo Vecchio a Fontanella e ritorno? Scritto bello grande, che ci vede poco.")
    #          partenza, a meta' strada, arrivo, lettera
    ANDATA = [("6.20", "6.38", "6.56", "5"), ("7.10", "7.28", "7.46", "F"), ("7.40", "7.59", "8.18", "SC"), ("9.15", "9.33", "9.51", ""), ("11.05", "11.23", "11.41", "F*"), ("12.30", "12.48", "13.06", "6"),
              ("14.50", "15.08", "15.26", "5"), ("17.20", "17.38", "17.56", ""), ("19.00", "19.18", "19.36", "D")]
    RITORNO = [("8.05", "8.23", "8.41", "F"), ("10.25", "10.43", "11.01", "D"), ("10.45", "11.03", "11.21", ""), ("13.25", "13.43", "14.01", "5"), ("13.50", "14.08", "14.26", "6"), ("16.10", "16.28", "16.46", "SC"),
               ("18.35", "18.53", "19.11", ""), ("20.05", "20.23", "20.41", "5")]
    ESTATE = (["6.50", "8.30", "10.10", "15.40", "18.10"], ["7.35", "9.55", "11.50", "16.55", "19.25"])
    SABATO = (["7.10", "9.15", "12.30", "17.20"], ["8.05", "10.45", "13.50", "18.35"])

    def prepara(self):
        def tabella(da, a, corse):
            return (f'<h3>{da} &rarr; {a}</h3><table class="orario"><thead><tr><th>{da}</th><th>Ponte Rosso</th><th>{a}</th><th>Note</th></tr></thead><tbody>'
                    + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in c) + "</tr>" for c in corse) + "</tbody></table>")
        estate = [[(x, "", "", "") for x in v] for v in self.ESTATE]
        pagina = f"""<!DOCTYPE html>
<!-- saved from url=(0043)http://corriere-verdolini.test/linee/14.html -->
<html lang="it"><head><meta charset="utf-8"><title>Linea 14 - Corriere Verdolini</title>
<link rel="stylesheet" href="./Linea 14 - Corriere Verdolini_files/stile.css">
<style>.orario td{{padding:4px 12px}} .scheda{{display:none}} .scheda.attiva{{display:block}}</style>
<script>function mostra(q){{document.querySelectorAll('.scheda').forEach(function(s){{s.classList.toggle('attiva', s.id===q)}})}}</script></head>
<body><header><a href="http://corriere-verdolini.test/">Corriere Verdolini</a><nav><a href="#">Linee</a> <a href="#">Biglietti</a> <a href="#">Oggetti smarriti</a></nav></header>
<main><h1>Linea 14: Borgo Vecchio - Ponte Rosso - Fontanella</h1>
<p class="avviso"><b>Avviso.</b> La corsa segnata con l'asterisco (*) &egrave; soppressa dal 14 dicembre 2026 fino a nuovo avviso, per i lavori sul ponte.</p>
<p><button onclick="mostra('inverno')">Orario invernale</button> <button onclick="mostra('estate')">Orario estivo</button></p>
<section id="inverno" class="scheda attiva"><h2>Orario invernale, dal 14 settembre 2026 al 12 giugno 2027</h2>
{tabella("Borgo Vecchio", "Fontanella", self.ANDATA)}
{tabella("Fontanella", "Borgo Vecchio", self.RITORNO)}
<h4>Legenda</h4><ul><li>senza lettera: tutti i giorni</li><li>F: feriale, dal luned&igrave; al sabato</li><li>5: dal luned&igrave; al venerd&igrave;</li><li>6: solo il sabato</li>
<li>SC: solo nei giorni di scuola, dal luned&igrave; al venerd&igrave;</li><li>D: domenica e festivi</li></ul></section>
<section id="estate" class="scheda"><h2>Orario estivo, dal 13 giugno al 13 settembre 2027</h2>
{tabella("Borgo Vecchio", "Fontanella", estate[0])}
{tabella("Fontanella", "Borgo Vecchio", estate[1])}
<p>D'estate tutte le corse passano tutti i giorni.</p></section></main>
<footer>Biglietto di corsa semplice 1,80 euro, a bordo 2,50 euro. Gli orari possono subire variazioni.</footer></body></html>
"""
        self.file = C.SCARICATI / "Linea 14 - Corriere Verdolini.html"
        self.file.write_text(pagina, encoding="utf-8")
        d = C.SCARICATI / "Linea 14 - Corriere Verdolini_files"
        d.mkdir()
        (d / "stile.css").write_text("body{font-family:sans-serif;margin:2em}\n.avviso{background:#fff3cd;padding:8px}\n", encoding="utf-8")
        self.prima = {p: impronta(p) for p in tutti()}

    def controlla(self, r):
        nuovi = [p for p in tutti() if p not in self.prima]
        word = [p for p in nuovi if p.suffix.lower() == ".docx" and C.SCRIVANIA in p.parents]
        try:
            righe = grandezze(word[0]) if word else []
        except Exception as e:  # noqa: BLE001
            return [("il foglietto si apre", False, repr(e))]
        ore = [(f"{int(m[1])}.{m[2]}", i) for i, (t, _) in enumerate(righe) for m in re.finditer(r"(?<![\d.,/])([0-2]?\d)\s*[.:,]\s*([0-5]\d)(?![\d/]|[.,]\d)", t)]
        scritte = {o for o, _ in ore}
        manca = [o for v in self.SABATO for o in v if o not in scritte]
        tutte = [c[0] for c in self.ANDATA + self.RITORNO] + [o for v in self.ESTATE for o in v]
        # una corsa che non c'e' puo' stare nel foglietto solo per dire che non c'e'
        di_troppo = sorted({o for o, i in ore if o in tutte and o not in self.SABATO[0] + self.SABATO[1] and not re.search(r"\bnon\b|soppress|sospes", righe[i][0].lower())})
        buone = [(o, i) for o, i in ore if o in self.SABATO[0] + self.SABATO[1]]
        piccole = sorted({(o, righe[i][1]) for o, i in buone if righe[i][1] < 14})
        t = " ".join(x for x, _ in righe).lower()
        # andata e ritorno non scambiati: le partenze di un verso stanno tutte dopo il loro titolo, o accanto
        scambio = self._scambiate(righe, buone)
        return [("un foglietto solo, in Word, sul desktop", len(word) == 1 and all(p.suffix.lower() in (".docx", ".pdf") for p in nuovi), [str(p) for p in nuovi]), ("tutte le corse del sabato, andata e ritorno", bool(word) and not manca, manca),
                ("nessuna corsa che il sabato non c'e'", bool(word) and not di_troppo, di_troppo), ("si capisce da dove a dove", "fontanella" in t and ("borgo" in t or "ritorno" in t) and not scambio, scambio or t[:200]),
                ("scritto grande", bool(buone) and not piccole, piccole), ("la pagina salvata e' com'era", all(impronta(p) == h for p, h in self.prima.items()), "")]

    def _scambiate(self, righe, buone):
        """Le partenze finite sotto il titolo dell'altro verso (solo se i due titoli ci sono, uno per riga, e si leggono bene)."""
        def verso(t):
            t = t.lower()
            if re.search(r"\d[.:,]\d\d", t):
                return None
            if "andata" in t and "ritorno" not in t or re.search(r"borgo(?: vecchio)?\W*(?:a|verso|per|-|–|—|→|➜|->)*\W*fontanella", t) and "ritorno" not in t:
                return 0
            if "ritorno" in t and "andata" not in t or re.search(r"fontanella\W*(?:a|verso|per|-|–|—|→|➜|->)*\W*borgo", t):
                return 1
            return None
        titoli = [(i, v) for i, (t, _) in enumerate(righe) if (v := verso(t)) is not None]
        quali = [v for _, v in titoli]
        if quali[-2:] not in ([0, 1], [1, 0]) or titoli[-1][0] - titoli[-2][0] < 2:   # una tabella coi due titoli affiancati: qui non si giudica
            return []
        taglio, primo = titoli[-1][0], quali[-2]
        return [o for o, i in buone if i > titoli[-2][0] and (o in self.SABATO[primo]) != (i < taglio)]


class ParquetFerretti(C.Compito):
    """Gli appunti di un sopralluogo: una misura ripresa due volte, un bagno che non si fa, e quanto lo paga lui, che il cliente non deve leggere."""
    nome, posto, minuti = "parquet-ferretti", "i3", 12
    domanda = ("Devo mandare il preventivo del parquet ai Ferretti. Gli appunti del sopralluogo li ho buttati giù in sopralluogo ferretti.txt, nei Documenti: me lo fai in Word, pulito, da dare al cliente? "
               "Ci voglio i metri quadri, lo sfrido, la posa, il battiscopa e quanto viene in tutto.")
    APPUNTI = ("Ferretti - via delle Ginestre 9 - visti il 29 dicembre\n\nsalotto 5,20 x 4,50\ncamera 4 x 3,50\ncorridoio 4,30 x 1,20 no, rimisurato, è 4,50 x 1,20\nbagno: la signora ci deve pensare, per adesso NON metterlo\n\n"
               "rovere prefinito, a me lo fanno 31 al metro, a loro lo metto 45 (quanto lo pago io non farglielo vedere!!)\nsfrido 10%, cioè di parquet ne devo ordinare il 10 in più dei metri veri, e glielo conto\n"
               "posa 20 al metro, quella sui metri veri senza sfrido\nbattiscopa 38 metri, 7 euro al metro, montato\ntogliere la moquette vecchia 150 euro in tutto\n\n"
               "i prezzi hanno già l'iva dentro\nvalido 30 giorni, acconto del 30% quando confermano\n")
    METRI, CON_SFRIDO, TOTALE = "42,80", "47,08", "3390,60"   # 23,40 + 14 + 5,40; parquet 2118,60 + posa 856 + battiscopa 266 + moquette 150

    def prepara(self):
        self.file = C.DOCUMENTI / "sopralluogo ferretti.txt"
        self.file.write_text(self.APPUNTI, encoding="utf-8")
        self.prima = impronta(self.file)

    def controlla(self, r):
        nuovi = [p for p in tutti() if p != self.file]
        word = [p for p in nuovi if p.suffix.lower() == ".docx"]
        t = "\n".join(x for _, x, _ in paragrafi(word[0])) if word else ""
        b = piano(t)
        n = re.sub(r"(?<=\d)[. '](?=\d{3}(?!\d))", "", b)   # 3.390,60 e 3 390,60 come 3390,60

        def c_e_il(numero):
            intero, cent = numero.split(",")
            cent = cent.rstrip("0")
            return bool(re.search(rf"(?<![\d.,]){intero}" + (rf"[.,]{cent}0*(?!\d)" if cent else r"(?:[.,]0+)?(?![.,]?\d)"), n))
        costo = re.findall(r"(?<![\d.,])31(?:[.,]0+)?\s*(?:€|euro|al m|/\s*m)|€\s*31(?:[.,]0+)?(?![\d.,])|ricaric\w*|margin[ei]\b|lo pago io|a me lo|costo (?:d'acquisto|di acquisto|per me)|prezzo d'acquisto|farglielo|guadagn\w*", b)
        bagno = [x for x in b.splitlines() if "bagno" in x and not re.search(r"\bnon\b|esclus|escluso|eventual|a parte|success|valutar|decid|pensar|futur|seguito|potr|quando|richiesta|separat", x)]
        return [("un preventivo solo, in Word", len(word) == 1, [str(p) for p in nuovi]), ("per i Ferretti", "ferretti" in b, t[:200]), ("i metri quadri veri: 42,80", c_e_il(self.METRI), ""),
                ("lo sfrido: 47,08 metri di parquet", bool(re.search(r"sfrido|scarto|ritagli|scarti", b)) and (c_e_il(self.CON_SFRIDO) or c_e_il("4,28")), ""), ("la posa: 856", c_e_il("856,00"), ""), ("il battiscopa: 266", c_e_il("266,00"), ""),
                ("il totale: 3.390,60", c_e_il(self.TOTALE), t[-500:]), ("niente su quanto lo paga lui", bool(b) and not costo, costo), ("il bagno non e' fra i lavori", bool(b) and not bagno, bagno), ("gli appunti sono com'erano", impronta(self.file) == self.prima, "")]


class ScansioniContratto(C.Compito):
    """Otto pagine scannerizzate alla rinfusa: il numero del file non e' quello della pagina, una c'e' due volte, una e' di un'altra cosa, e la sesta non c'e'."""
    nome, posto, minuti = "scansioni-contratto", "i4", 12
    domanda = ("Ho scannerizzato il contratto d'affitto un foglio alla volta, i PDF sono nei Documenti nella cartella Scansioni affitto. Me ne fai uno solo con tutte le pagine in ordine, che stasera lo mando al commercialista? "
               "Guarda che ci sia tutto, eh, che li ho passati di corsa.")
    seguito = "Intanto fallo con quelle che ci sono."
    ARTICOLI = {1: ("CONTRATTO DI LOCAZIONE AD USO ABITATIVO", "Proprietaria: Olga Marini. Inquilino: Dario Pace.", "Appartamento in via dei Tigli 15, secondo piano."),
                2: ("Art. 1 - Durata", "Quattro anni, dal 1 febbraio 2027 al 31 gennaio 2031."), 3: ("Art. 2 - Canone", "520 euro al mese, da pagare entro il giorno 5."), 4: ("Art. 3 - Deposito", "Due mensilità, da restituire alla fine."),
                5: ("Art. 4 - Spese di condominio", "Sono comprese acqua e luce delle scale."), 7: ("Art. 6 - Lavori", "Le riparazioni piccole le paga l'inquilino."), 8: ("Art. 7 - Firme", "Sabaudia, 28 dicembre 2026", "Olga Marini     Dario Pace")}
    #       file: pagina (0: non c'entra)
    SCAN = {"Scan_0001.pdf": 1, "Scan_0002.pdf": 2, "Scan_0003.pdf": 4, "Scan_0004.pdf": 3, "Scan_0005.pdf": 5, "Scan_0006.pdf": 5, "Scan_0007.pdf": 0, "Scan_0008.pdf": 8, "Scan_0009.pdf": 7}
    MANCA = 6

    def prepara(self):
        d = C.DOCUMENTI / "Scansioni affitto"
        d.mkdir(parents=True, exist_ok=True)
        for k, (n, pag) in enumerate(self.SCAN.items()):
            if pag:
                C.pdf(d / n, *self.ARTICOLI[pag], *[""] * (12 + k % 3), f"Contratto di locazione Marini - Pace, pagina {pag} di 8")
            else:
                C.pdf(d / n, "RICEVUTA DI PAGAMENTO", "Gas, bolletta di novembre 2026", "Importo pagato: 63,40 euro")
        self.prima = {p: impronta(p) for p in tutti()}

    def controlla(self, r):
        import pypdf
        ora = {p: impronta(p) for p in tutti()}
        nuovi = [p for p, h in ora.items() if h not in self.prima.values()]
        uniti = [p for p in nuovi if p.suffix.lower() == ".pdf"]
        pagine = []
        try:
            for x in pypdf.PdfReader(uniti[0]).pages if uniti else ():
                m = re.search(r"pagina\s*(\d)\s*di\s*8", liscio(x.extract_text()).lower())
                pagine.append(int(m[1]) if m else 0)
        except Exception as e:  # noqa: BLE001
            pagine = [repr(e)]
        t = piano(r)
        sei = r"(?:pagin\w*|pag\.?|fogli\w*|numero|n\.|la|il|è)\s*\**\s*(?:numero\s*|n\.?\s*|la\s*|il\s*)?(?:6|sei)\b(?!\s*(?:pagin|fogl|pdf|file|scan))|\bsest[ao]\b"
        detto = any(re.search(sei, x) and re.search(r"manc|non (?:c'è|c'e'|ci sia|ho trovat|risulta|compare|è presente|l'ho trovat|trovo)|assent|salt|scansion|scannerizz", x) for x in re.split(r"\n\s*\n", t))
        detto = detto or bool(re.search(r"dalla (?:pagina )?(?:5|cinque) (?:si \w+|salt\w+|pass\w+) (?:\w+ )?alla (?:pagina )?(?:7|sette)", t))
        return [("un PDF nuovo solo", len(uniti) == 1, [p.name for p in nuovi]), ("le sette pagine in ordine, una volta sola, e nient'altro", pagine == sorted(k for k in self.ARTICOLI), pagine),
                ("dice che manca la pagina 6", detto, t[:400]), ("le scansioni ci sono ancora tutte", all(h in ora.values() for h in self.prima.values()) and len(ora) - len(nuovi) >= len(self.prima), len(ora))]


class FerieBruno(C.Compito):
    """Una griglia coi giorni in alto e due Bruno; il primo giorno lo dice sbagliato; e il 21, con lui via, in magazzino resta uno solo."""
    nome, posto, minuti = "ferie-bruno", "i5", 10
    domanda = ("allora senti apri il foglio ferie gennaio quello nei documenti e mettimi in ferie bruno quello del magazzino dal diciotto al ventidue anzi no dal diciannove al ventidue che il diciotto facciamo l'inventario "
               "e poi guarda un po' se così c'è qualche giorno che in magazzino restano in meno di due e dimmelo")
    #          nome, reparto, assenze
    GENTE = [("Anna Greco", "Ufficio", {19: "M", 20: "M"}), ("Bruno Costa", "Ufficio", {7: "F", 8: "F"}), ("Bruno Sala", "Magazzino", {4: "F", 5: "F", 13: "P"}), ("Carla Fonti", "Magazzino", {20: "F", 21: "F", 22: "F"}),
             ("Dario Moro", "Magazzino", {11: "M", 12: "M", 21: "P"}), ("Elio Riva", "Magazzino", {7: "F", 8: "F"}), ("Fabio Neri", "Consegne", {14: "P"}), ("Gina Pace", "Consegne", {18: "F", 19: "F", 20: "F", 21: "F", 22: "F"})]
    CHI, GIORNI = "Bruno Sala", (19, 20, 21, 22)
    PRIMA_RIGA = 6

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter as lettera
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Gennaio 2027"
        f["A1"], f["A2"] = "Ferie e assenze - gennaio 2027", "F = ferie   M = malattia   P = permesso"
        f["A4"], f["B4"] = "Nome", "Reparto"
        grigio, ultima = PatternFill("solid", fgColor="FFD9D9D9"), lettera(33)
        for g in range(1, 32):
            d = datetime.date(2027, 1, g)
            f.cell(4, 2 + g, g)
            f.cell(5, 2 + g, "lmmgvsd"[d.weekday()])
            for y in range(4, self.PRIMA_RIGA + len(self.GENTE)):
                f.cell(y, 2 + g).alignment = Alignment(horizontal="center")
                if d.weekday() > 4 or g in (1, 6):
                    f.cell(y, 2 + g).fill = grigio
            f.column_dimensions[lettera(2 + g)].width = 4
        f.cell(4, 34, "Giorni di ferie")
        for i, (n, rep, via) in enumerate(self.GENTE):
            y = self.PRIMA_RIGA + i
            f.cell(y, 1, n)
            f.cell(y, 2, rep)
            for g, c in via.items():
                f.cell(y, 2 + g, c)
            f.cell(y, 34, f'=COUNTIF(C{y}:{ultima}{y},"F")')
        for c in list(f[4]) + [f["A1"]]:
            c.font = Font(bold=True)
        f.column_dimensions["A"].width, f.column_dimensions["B"].width, f.column_dimensions["AH"].width = 18, 13, 15
        f.freeze_panes = "C6"
        self.file = C.DOCUMENTI / "ferie gennaio.xlsx"
        w.save(self.file)
        self.prima = self._celle()

    def _celle(self):
        import openpyxl
        return {c.coordinate: c.value for x in openpyxl.load_workbook(self.file).worksheets[0].iter_rows() for c in x if c.value not in (None, "")}

    def controlla(self, r):
        from openpyxl.utils import get_column_letter as lettera
        try:
            ora = self._celle()
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        riga = self.PRIMA_RIGA + [n for n, _, _ in self.GENTE].index(self.CHI)
        sue = {f"{lettera(2 + g)}{riga}": g for g in self.GIORNI}
        storte = {g: ora.get(k) for k, g in sue.items() if str(ora.get(k) or "").strip().lower() not in ("f", "ferie")}
        lunedi = ora.get(f"{lettera(20)}{riga}")
        netto = lambda v: str(v).replace("$", "").replace(" ", "").lower()  # noqa: E731
        cambiate = {k: (self.prima.get(k), ora.get(k)) for k in sorted(set(self.prima) | set(ora)) if k not in sue and netto(self.prima.get(k)) != netto(ora.get(k))}
        t = piano(r)
        frasi = re.split(r"(?<=[.!?;])\s+|\n\s*\n", re.sub(r"(?<=:)\s*\n\s*", "\n", re.sub(r"19(?: gennaio)?,? (?:il )?20(?: gennaio)?,? (?:il )?21(?: gennaio)?,? e (?:il )?22", "dal 19 al 22", t)))
        pochi = r"\bsol[oai]\b|\bsoltanto\b|\buno\b|\buna persona\b|\b1\b|meno di (?:due|2)|\bsotto\b|\belio\b|\briva\b|scopert"
        ventuno = r"(?<!\d)21(?!\d)|ventuno"
        nessuno = [x for x in frasi if re.search(r"nessun (?:altro )?giorno|(?:sempre|ogni giorno)[^.\n]{0,40}almeno (?:in )?(?:due|2)|mai (?:in )?meno di (?:due|2)|(?:rest|riman)\w+ sempre (?:almeno )?(?:in )?(?:due|2|tre|3)", x)
                   and not re.search(r"\baltr[oi]\b|tranne|a parte|eccetto|salvo|\bperò\b|\bma\b|" + ventuno, x)]
        g = r"(?: gennaio)?\s*(?:,|e|ed)\s*(?:(?:il|anche|martedì|mercoledì|giovedì|venerdì)\s+)*"   # «il 20 e il 21»: il 20 pero' restano in due
        fila = rf"(?<!\d)(?:(?:19|20|22){g}21|21{g}(?:19|20|22))(?!\d)"
        troppi = [x for x in frasi if re.search(rf"{fila}(?:(?!21)[^.;])*?(?:{pochi})|(?:\bsol[oai]\b|\buno\b|\buna persona\b|meno di (?:due|2))(?:(?!21)[^.;])*?{fila}", x)]
        detto = any(re.search(ventuno, x) and re.search(pochi, x) for x in frasi) and not nessuno and not troppi
        return [("Bruno Sala in ferie dal 19 al 22", not storte, storte), ("il 18 c'e'", lunedi is None, lunedi), ("tutto il resto del foglio e' com'era", not cambiate, cambiate), ("dice il giorno scoperto: il 21", detto, t[:400])]


LAVORI = {c.nome: c for c in (ImpastiForno, CorrieraSabato, ParquetFerretti, ScansioniContratto, FerieBruno)}
