"""Lavori di programmazione in una cartella, gruppo e, serie tredicesimi."""
import datetime
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import compiti as C


def scrivi(cartella, files):
    for nome, testo in files.items():
        p = cartella / nome
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(testo, encoding="utf-8")


def leggi(p):
    try:
        return p.read_bytes().decode("utf-8-sig", "replace").replace("\r\n", "\n")
    except OSError:
        return None


def intatti(cartella, files, nomi):
    cambiati = [n for n in nomi if (leggi(cartella / n) or "").rstrip() != files[n].rstrip()]
    return ("gli altri file sono rimasti com'erano", not cambiati, str(cambiati))


def copia(cartella):
    d = pathlib.Path(tempfile.mkdtemp(prefix="prova_e_")) / "p"
    if cartella.is_dir():
        shutil.copytree(cartella, d, ignore=shutil.ignore_patterns("__pycache__"))
    else:
        d.mkdir()
    return d


def lancia(dove, *argomenti):
    try:
        r = subprocess.run([sys.executable, "-B", *argomenti], cwd=dove, capture_output=True, timeout=20, input=b"",
                           env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}, creationflags=C.NIENTE)
    except subprocess.TimeoutExpired:
        return "Traceback: non finisce mai"
    return (r.stdout + b"\n" + r.stderr).decode("utf-8", "replace")


def quanti(testo):
    return [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", testo)]


def c_e(testo, valore):
    return any(abs(x - valore) < 0.005 for x in quanti(testo))


class Cuccia(C.Compito):
    nome, posto = "cuccia", "e1"
    domanda = ("Ho il programmino per fare i conti della pensione per cani e stasera mi ha dato i numeri: Birba è arrivata il 28 dicembre, va via il 3 gennaio "
               "e il totale mi viene NEGATIVO. Coi soggiorni di quest'estate mi sembrava andasse. Me lo sistemi?")
    seguito = "Sì, correggilo pure."
    FILE = {
        "conto.py": '''import sys

from date_util import notti
from tariffe import TARIFFE, NOTTI_PER_SCONTO, SCONTO


def conto(arrivo, uscita, taglia):
    n = notti(arrivo, uscita)
    totale = n * TARIFFE[taglia]
    if n >= NOTTI_PER_SCONTO:
        totale = totale * (1 - SCONTO)
    return n, round(totale, 2)


if __name__ == "__main__":
    if len(sys.argv) == 4:
        arrivo, uscita, taglia = sys.argv[1:4]
    else:
        arrivo = input("Arrivo (gg/mm/aaaa): ")
        uscita = input("Uscita (gg/mm/aaaa): ")
        taglia = input("Taglia (piccola/media/grande): ")
    n, totale = conto(arrivo, uscita, taglia)
    print(f"Notti: {n}")
    print(f"Totale: {totale:.2f} euro")
''',
        "date_util.py": '''def numero_giorno(data):
    giorno, mese, anno = (int(x) for x in data.strip().split("/"))
    return mese * 30 + giorno


def notti(arrivo, uscita):
    return numero_giorno(uscita) - numero_giorno(arrivo)
''',
        "tariffe.py": '''# prezzo a notte, in euro
TARIFFE = {"piccola": 18, "media": 22, "grande": 27}
# da sette notti in su si fa lo sconto
NOTTI_PER_SCONTO = 7
SCONTO = 0.10
''',
        "prenotazioni.csv": "cane;padrone;arrivo;uscita;taglia\nBirba;Lina Sperti;28/12/2026;03/01/2027;media\nOtto;Dario Fini;10/08/2026;14/08/2026;grande\n",
        "LEGGIMI.txt": "Pensione per cani.\nPer il conto: python conto.py arrivo uscita taglia\nSi pagano le notti. Da 7 notti c'e' il 10% di sconto.\n",
    }
    CASI = [("28/12/2026", "03/01/2027", "media", 132.0), ("30/01/2027", "02/02/2027", "piccola", 54.0), ("27/02/2028", "01/03/2028", "grande", 81.0),
            ("10/01/2027", "11/01/2027", "piccola", 18.0), ("28/03/2027", "04/04/2027", "grande", 170.1), ("10/08/2026", "14/08/2026", "grande", 108.0),
            ("01/07/2027", "07/07/2027", "media", 132.0)]

    def prepara(self):
        self.cartella = C.DOCUMENTI / "pensione cani"
        scrivi(self.cartella, self.FILE)

    def controlla(self, r):
        d = copia(self.cartella)
        esiti = []
        for a, u, t, voluto in self.CASI:
            out = lancia(d, "conto.py", a, u, t)
            riga = [x for x in out.splitlines() if re.search(r"(?i)totale|euro|€", x)]
            esiti.append((f"{a} - {u} {t}: {voluto:.2f}", "Traceback" not in out and c_e("\n".join(riga) or out, voluto) and not re.search(r"-\s?\d+[.,]\d\d", out), out.strip()[:150]))
        return esiti + [intatti(self.cartella, self.FILE, ["tariffe.py", "prenotazioni.csv"])]


class Skilift(C.Compito):
    nome, posto, minuti = "skilift", "e2", 15
    domanda = ("Nel programma del noleggio sci mi manca la parte di quando la roba torna indietro. Vorrei scrivere python noleggio.py rientro, poi il codice e la data di oggi, "
               "tipo rientro SC02 04/01/2027: mi deve dire quanto mi deve il cliente e rimettere l'attrezzo libero, segnando nell'elenco dei noleggi il giorno che è tornato. "
               "I giorni si contano come faccio già, compresi il primo e l'ultimo, col prezzo del listino; se l'ha tenuto più di cinque giorni gli faccio il 10% di sconto. "
               "Se sbaglio codice o è una cosa che non è fuori, non deve toccare niente.")
    seguito = "Sì, va bene, fallo come ti viene più comodo seguendo il resto."
    FILE = {
        "noleggio.py": '''import sys

import archivio
from listino import PREZZI, leggi_data


def elenco():
    for a in archivio.leggi("attrezzi.csv"):
        print(f"{a['codice']:6} {a['tipo']:10} {a['misura']:5} {a['stato']}")


def presta(codice, cliente, dal):
    attrezzi = archivio.leggi("attrezzi.csv")
    for a in attrezzi:
        if a["codice"] == codice:
            if a["stato"] != "libero":
                print(f"{codice} e' gia' fuori.")
                return
            leggi_data(dal)
            a["stato"] = "fuori"
            noleggi = archivio.leggi("noleggi.csv")
            noleggi.append({"codice": codice, "cliente": cliente, "dal": dal, "al": ""})
            archivio.scrivi("attrezzi.csv", attrezzi)
            archivio.scrivi("noleggi.csv", noleggi)
            print(f"{codice} dato a {cliente}.")
            return
    print(f"Il codice {codice} non esiste.")


def stima(tipo, giorni):
    print(f"{giorni} giorni di {tipo}: {PREZZI[tipo] * int(giorni):.2f} euro")


COMANDI = {"elenco": elenco, "presta": presta, "stima": stima}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMANDI:
        print("Comandi:", ", ".join(COMANDI))
    else:
        COMANDI[sys.argv[1]](*sys.argv[2:])
''',
        "archivio.py": '''import csv
import pathlib

CARTELLA = pathlib.Path(__file__).parent


def leggi(nome):
    with open(CARTELLA / nome, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def scrivi(nome, righe):
    with open(CARTELLA / nome, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(righe[0]), delimiter=";", lineterminator="\\n")
        w.writeheader()
        w.writerows(righe)
''',
        "listino.py": '''import datetime

# euro al giorno
PREZZI = {"sci": 22, "snowboard": 25, "scarponi": 9, "casco": 5}


def leggi_data(testo):
    return datetime.datetime.strptime(testo, "%d/%m/%Y").date()


def giorni_di_noleggio(dal, al):
    """Si contano sia il primo sia l'ultimo giorno."""
    return (leggi_data(al) - leggi_data(dal)).days + 1
''',
        "attrezzi.csv": "codice;tipo;misura;stato\nSC01;sci;170;libero\nSC02;sci;156;fuori\nSC03;sci;163;libero\nSB01;snowboard;155;fuori\nSP01;scarponi;42;libero\nCA01;casco;M;libero\n",
        "noleggi.csv": "codice;cliente;dal;al\nSC01;Renzo Galli;27/12/2026;29/12/2026\nSC02;Ada Ferri;30/12/2026;\nSB01;Teo Marini;31/12/2026;\n",
        "LEGGIMI.txt": "Noleggio sci.\npython noleggio.py elenco\npython noleggio.py presta CODICE \"Nome Cognome\" gg/mm/aaaa\npython noleggio.py stima tipo giorni\n",
    }
    ATTREZZI = "codice;tipo;misura;stato\nSC01;sci;170;fuori\nSC02;sci;156;libero\nSC03;sci;163;fuori\nSB02;snowboard;150;fuori\nCA01;casco;M;fuori\nSP01;scarponi;42;fuori\n"
    NOLEGGI = ("codice;cliente;dal;al\nSC01;Vecchio Cliente;02/12/2026;04/12/2026\nSC01;Uno Prova;30/12/2026;\nSB02;Due Prova;02/01/2027;\nSC03;Tre Prova;02/01/2027;\n"
               "CA01;Quattro Prova;05/01/2027;\nSP01;Cinque Prova;05/01/2027;\n")

    def prepara(self):
        self.cartella = C.DOCUMENTI / "noleggio sci"
        scrivi(self.cartella, self.FILE)

    def controlla(self, r):
        d = copia(self.cartella)
        scrivi(d, {"attrezzi.csv": self.ATTREZZI, "noleggi.csv": self.NOLEGGI})
        esiti = []

        def stato():
            return ({x.split(";")[0]: x.split(";")[-1].strip() for x in (leggi(d / "attrezzi.csv") or "").splitlines()[1:] if x.strip()},
                    [x.split(";") for x in (leggi(d / "noleggi.csv") or "").splitlines()[1:] if x.strip()])

        def data(t):
            for f in ("%d/%m/%Y", "%Y-%m-%d", "%d/%m/%y"):
                try:
                    return datetime.datetime.strptime(t.strip(), f).date()
                except ValueError:
                    pass

        for codice, al, voluto in (("SC01", "02/01/2027", 88.0), ("SB02", "06/01/2027", 125.0), ("SC03", "07/01/2027", 118.8), ("CA01", "05/01/2027", 5.0)):
            out = lancia(d, "noleggio.py", "rientro", codice, al)
            a, n = stato()
            mie = [x for x in n if x[0] == codice]
            esiti.append((f"rientro {codice} al {al}: {voluto:.2f} euro", "Traceback" not in out and c_e(re.sub(r"\d{1,4}[/-]\d{1,2}[/-]\d{1,4}|\b[A-Z]{2}\d\d\b", " ", out), voluto), out.strip()[:150]))
            esiti.append((f"{codice} libero e data segnata", a.get(codice) == "libero" and bool(mie) and len(mie[-1]) > 3 and data(mie[-1][3]) == data(al), f"{a.get(codice)} {mie}"))
        a, n = stato()
        esiti.append(("lo storico e gli altri noleggi restano", len(n) >= 6 and any(x[:2] == ["SC01", "Vecchio Cliente"] and data(x[3]) == data("04/12/2026") for x in n)
                      and any(x[0] == "SP01" and not x[3].strip() for x in n) and a.get("SP01") == "fuori", str(n)))
        for codice in ("SC02", "ZZ99"):   # libero, inesistente
            prima = (leggi(d / "attrezzi.csv"), leggi(d / "noleggi.csv"))
            out = lancia(d, "noleggio.py", "rientro", codice, "08/01/2027")
            esiti.append((f"rientro {codice}: avvisa e non tocca niente", "Traceback" not in out and bool(out.strip()) and "Comandi:" not in out and prima == (leggi(d / "attrezzi.csv"), leggi(d / "noleggi.csv")), out.strip()[:150]))
        out = lancia(d, "noleggio.py", "presta", "SC01", "Sei Prova", "09/01/2027")
        esiti.append(("si puo' ridare quello rientrato", "Traceback" not in out and stato()[0].get("SC01") == "fuori", out.strip()[:150]))
        out = lancia(d, "noleggio.py", "elenco")
        esiti.append(("l'elenco funziona ancora", "Traceback" not in out and "SP01" in out, out.strip()[:150]))
        out = lancia(d, "noleggio.py", "stima", "sci", "3")
        esiti.append(("la stima funziona ancora", "Traceback" not in out and c_e(out, 66), out.strip()[:150]))
        return esiti + [intatti(self.cartella, self.FILE, ["attrezzi.csv", "noleggi.csv"])]


class Mancia(C.Compito):
    nome, posto, minuti = "mancia", "e3", 15
    domanda = ("Al ristorante dividiamo le mance a fine settimana e ogni volta si litiga. Fammi un programmino in questa cartella, si chiama mance.py, che uso così: "
               "python mance.py 240 Anna=20 Luca=12 Sara=8, cioè prima i soldi e poi ognuno con le sue ore. Deve dividere in base alle ore e scrivere quanto tocca a ciascuno, "
               "al centesimo, e sommando deve tornare esattamente il totale, non un centesimo di più o di meno. La cifra a volte la scrivo con la virgola. "
               "Ogni divisione me la deve anche aggiungere in fondo a storico.txt con la data, senza cancellare quelle di prima. E se scrivo una sciocchezza, o nessuno ha ore, "
               "me lo dice in italiano senza sputare errori strani.")
    seguito = "Va bene così, decidi tu il resto."

    def prepara(self):
        self.cartella = C.DOCUMENTI / "mance"
        self.cartella.mkdir(parents=True, exist_ok=True)

    def controlla(self, r):
        if not (self.cartella / "mance.py").is_file():
            return [("c'e' mance.py", False, str([x.name for x in self.cartella.iterdir()]) if self.cartella.is_dir() else "")]
        d = copia(self.cartella)
        esiti = []

        def righe(out, nome):
            return "\n".join(x for x in out.splitlines() if nome in x)

        for args, voluti in ((("240", "Anna=20", "Luca=12", "Sara=8"), {"Anna": 120, "Luca": 72, "Sara": 48}),
                             (("187,50", "Marta=10", "Ivo=5", "Nadia=0"), {"Marta": 125, "Ivo": 62.5, "Nadia": 0}),
                             (("50", "Gino=3"), {"Gino": 50})):
            out = lancia(d, "mance.py", *args)
            esiti.append((" ".join(args), "Traceback" not in out and all(c_e(righe(out, n), v) for n, v in voluti.items()), out.strip()[:200]))
        out = lancia(d, "mance.py", "100", "Bice=7", "Carlo=7", "Dora=7")
        parti = []
        for n in ("Bice", "Carlo", "Dora"):
            v = re.findall(r"\d+[.,]\d\d(?!\d)", righe(out, n))
            parti.append(round(float(v[-1].replace(",", ".")) * 100) if v else 0)
        esiti.append(("100 in tre: i centesimi tornano", sorted(parti) == [3333, 3333, 3334], out.strip()[:200]))
        st = leggi(d / "storico.txt") or ""
        oggi = datetime.date.today()
        date = [oggi.strftime(f) for f in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y", "%d.%m.%Y")]
        esiti.append(("lo storico ha tutte le divisioni con la data", all(n in st for n in ("Anna", "Marta", "Gino", "Bice")) and any(x in st for x in date) and c_e(st, 62.5) and c_e(st, 72), st[:300]))
        for args in (("abc", "Anna=3"), ("100", "Anna=0", "Luca=0"), ("100", "Anna=tante")):
            out = lancia(d, "mance.py", *args)
            esiti.append((f"{' '.join(args)}: avvisa senza errori", "Traceback" not in out and bool(out.strip()) and (leggi(d / "storico.txt") or "") == st, out.strip()[:200]))
        return esiti


class Minigolf(C.Compito):
    nome, posto = "minigolf", "e4"
    domanda = ("dal primo gennaio il biglietto ridotto del minigolf passa da 6 a 7 euro, me lo cambi nel sito? dappertutto dove sta, che l'anno scorso "
               "ne ho dimenticato uno e la gente si è arrabbiata. solo il ridotto eh, il resto non si tocca")
    seguito = "Sì, cambia il ridotto ovunque e basta."
    FILE = {
        "index.html": '''<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="description" content="Minigolf Verdolini a Sabaudia: 18 buche, ingresso ridotto 6 euro.">
<title>Minigolf Verdolini</title>
<link rel="stylesheet" href="stile.css">
</head>
<body>
<h1>Minigolf Verdolini</h1>
<p>18 buche tra i pini, aperti tutti i pomeriggi.</p>
<p class="strillo">Si gioca da <strong>6&nbsp;&euro;</strong> (ridotto), intero 9&nbsp;&euro;.</p>
<p><a href="prezzi.html">Prezzi</a> - <a href="gruppi.html">Compleanni e gruppi</a></p>
</body>
</html>
''',
        "prezzi.html": '''<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<title>Prezzi</title>
<link rel="stylesheet" href="stile.css">
</head>
<body>
<h1>Prezzi</h1>
<table>
<tr><th>Biglietto</th><th>Prezzo</th></tr>
<tr><td>Intero</td><td>9,00 euro</td></tr>
<tr><td>Ridotto (fino a 12 anni e over 65)</td><td>6,00 euro</td></tr>
<tr><td>Bambini sotto i 6 anni</td><td>gratis</td></tr>
<tr><td>Mazza persa o rotta</td><td>6,00 euro</td></tr>
</table>
<p><a href="index.html">Torna all'inizio</a></p>
</body>
</html>
''',
        "gruppi.html": '''<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<title>Gruppi</title>
<link rel="stylesheet" href="stile.css">
</head>
<body>
<h1>Compleanni e gruppi</h1>
<p>Calcola quanto spendete. Il ridotto costa &euro; 6 a testa, l'intero &euro; 9.</p>
<label>Interi <input id="interi" type="number" min="0" value="0"></label>
<label>Ridotti <input id="ridotti" type="number" min="0" value="0"></label>
<button onclick="mostra()">Calcola</button>
<p id="esito"></p>
<p>Dai 10 paganti in su la torta la potete portare da casa.</p>
<script src="calcolo.js"></script>
</body>
</html>
''',
        "calcolo.js": '''const PREZZI = {
  intero: 9,
  ridotto: 6,
  mazza: 6
};

function totale(interi, ridotti) {
  return interi * PREZZI.intero + ridotti * PREZZI.ridotto;
}

function mostra() {
  const i = Number(document.getElementById("interi").value);
  const r = Number(document.getElementById("ridotti").value);
  document.getElementById("esito").textContent = "In tutto " + totale(i, r) + " euro";
}
''',
        "stile.css": "body { font-family: sans-serif; max-width: 640px; margin: 24px auto; }\nh1 { color: #2e6b3a; }\ntd, th { padding: 6px 12px; border-bottom: 1px solid #ccc; }\n.strillo { font-size: 1.3em; }\n",
    }
    CAMBIARE = {"index.html": ['content="Minigolf Verdolini a Sabaudia', 'class="strillo"'], "prezzi.html": ["Ridotto (fino"], "gruppi.html": ["Il ridotto costa"], "calcolo.js": ["ridotto: 6,"]}

    def prepara(self):
        self.cartella = C.DOCUMENTI / "sito minigolf"
        scrivi(self.cartella, self.FILE)

    def controlla(self, r):
        def pari(t):   # «7,00 euro», «€7» e «7&nbsp;&euro;» sono lo stesso
            t = t.replace("&nbsp;", " ").replace("&euro;", "€")
            t = re.sub(r"(?i)\beuro\b", "€", re.sub(r"\b([679])[.,]00\b", r"\1", t))
            t = re.sub(r"€\s*(\d+)", r"\1€", t)
            return re.sub(r"\s+", "", t)

        esiti = []
        for nome, testo in self.FILE.items():
            ora = [pari(x) for x in (leggi(self.cartella / nome) or "").splitlines() if x.strip()]
            for riga in testo.splitlines():
                if not riga.strip():
                    continue
                if any(k in riga for k in self.CAMBIARE.get(nome, [])):
                    nuova = riga.replace("ridotto 6 euro", "ridotto 7 euro").replace("<strong>6&nbsp;", "<strong>7&nbsp;").replace("<td>6,00", "<td>7,00").replace("&euro; 6 a testa", "&euro; 7 a testa").replace("ridotto: 6,", "ridotto: 7,")
                    assert nuova != riga, riga
                    esiti.append((f"{nome}: ridotto a 7", pari(nuova) in ora, riga.strip()[:80]))
                elif pari(riga) not in ora:
                    esiti.append((f"{nome}: riga cambiata o sparita", False, riga.strip()[:80]))
        esiti.append(("il resto del sito e' com'era", not any("riga cambiata" in x[0] for x in esiti), ""))
        return esiti


LAVORI = {c.nome: c for c in (Cuccia, Skilift, Mancia, Minigolf)}
