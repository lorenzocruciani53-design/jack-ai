"""Lavori di programmazione in una cartella, gruppo e, serie quattordicesimi."""
import datetime
import json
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
    return ("i file che non c'entravano sono rimasti com'erano", not cambiati, str(cambiati))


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


def ordine(out, nomi):
    """I nomi nell'ordine in cui compaiono la prima volta; chi manca non c'e'."""
    return [n for _, n in sorted((out.index(n), n) for n in nomi if n in out)]


class Quizzone(C.Compito):
    nome, posto = "quizzone", "e1"
    domanda = ("Raga la classifica del quiz del giovedì al pub è sballata!! Il programma mette i Fuorisede, che hanno 9 punti, davanti a gente che ne ha più di cento. "
               "Finché eravamo alle prime serate tornava. Stasera la devo leggere al microfono, me la aggiusti?")
    seguito = "Sì dai, sistemala."
    FILE = {
        "classifica.py": '''from archivio import leggi_squadre
from tabellone import stampa


def classifica():
    squadre = leggi_squadre()
    # a parita' di punti vince chi ha preso piu' domande bonus
    squadre.sort(key=lambda s: (s["punti"], s["bonus"]), reverse=True)
    return squadre


if __name__ == "__main__":
    stampa(classifica())
''',
        "archivio.py": '''import csv
import pathlib

FILE = pathlib.Path(__file__).parent / "punti.csv"


def leggi_squadre():
    with open(FILE, encoding="utf-8", newline="") as f:
        return [dict(riga) for riga in csv.DictReader(f)]
''',
        "tabellone.py": '''def stampa(squadre):
    print("CLASSIFICA DEL GIOVEDI'")
    for posto, s in enumerate(squadre, 1):
        print(f"{posto:2}. {s['squadra']:22} {s['punti']:>4} punti  (bonus {s['bonus']})")
''',
        "punti.csv": "squadra,punti,bonus\nI Fuorisede,9,1\nNeuroni in ferie,112,8\nLe Zie,87,11\nQuelli del tavolo 4,104,6\nWikipedi,87,9\nUltimo Banco,23,2\n",
        "LEGGIMI.txt": "Quiz del giovedi'.\nSi aggiorna punti.csv dopo ogni serata e poi: python classifica.py\nA parita' di punti passa davanti chi ha piu' bonus.\n",
    }
    CASI = [None,
            [("Alfa", 9, 2), ("Bravo", 12, 1), ("Charlie", 100, 0), ("Delta", 12, 10), ("Echo", 12, 9), ("Foxtrot", 8, 3)],
            [("Golf", 7, 0), ("Hotel", 3, 5), ("India", 5, 1)],
            [("Juliett", 50, 2), ("Kilo", 50, 10), ("Lima", 6, 30), ("Mike", 0, 0), ("November", 1000, 1)],
            [("Oscar", 99, 4), ("Papa", 101, 4), ("Quebec", 2, 4)]]

    def prepara(self):
        self.cartella = C.DOCUMENTI / "quiz del giovedi"
        scrivi(self.cartella, self.FILE)

    def controlla(self, r):
        esiti = []
        for i, caso in enumerate(self.CASI):
            d = copia(self.cartella)
            if caso:
                scrivi(d, {"punti.csv": "squadra,punti,bonus\n" + "".join(f"{n},{p},{b}\n" for n, p, b in caso)})
            else:
                caso = [(a, int(b), int(c)) for a, b, c in (x.split(",") for x in self.FILE["punti.csv"].splitlines()[1:])]
            voluto = [n for n, _, _ in sorted(caso, key=lambda x: (x[1], x[2]), reverse=True)]
            out = lancia(d, "classifica.py")
            esiti.append((f"classifica {i + 1}", "Traceback" not in out and ordine(out, voluto) == voluto, out.strip()[:250]))
        return esiti + [intatti(self.cartella, self.FILE, ["punti.csv"])]


class Apiario(C.Compito):
    nome, posto, minuti = "apiario", "e2", 15
    domanda = ("Buonasera. Nel programma delle mie api segno le visite ma i raccolti no, quelli dell'anno scorso me li aveva messi dentro mio nipote a mano. "
               "Mi aggiungerebbe due comandi? Uno per segnare un raccolto, scrivendo python apiario.py raccolto, il numero dell'arnia, i chili e la data, "
               "per esempio raccolto 2 12,5 14/06/2026 (i chili io li scrivo con la virgola). E uno, resoconto 2026, che per quell'anno mi dica quanti chili ha fatto ogni arnia, "
               "col suo nome, dalla più generosa in giù, e in fondo il totale. Se sbaglio il numero dell'arnia non deve salvare niente.")
    seguito = "Faccia pure come ritiene, purché resti come il resto del programma."
    DATI = {"arnie": [
        {"numero": 1, "nome": "Glicine", "regina": 2025, "visite": [{"data": "12/04/2026", "nota": "covata buona"}], "raccolti": [{"data": "20/06/2025", "kg": 9.0}, {"data": "02/08/2025", "kg": 5.0}]},
        {"numero": 2, "nome": "Acacia", "regina": 2024, "visite": [], "raccolti": [{"data": "20/06/2025", "kg": 6.5}]},
        {"numero": 3, "nome": "Tiglio", "regina": 2026, "visite": [{"data": "03/05/2026", "nota": "messo il melario"}], "raccolti": [{"data": "21/06/2025", "kg": 18.0}]},
        {"numero": 4, "nome": "Noce", "regina": 2025, "visite": [], "raccolti": [{"data": "21/06/2025", "kg": 11.0}]}]}
    FILE = {
        "apiario.py": '''import datetime
import sys

import dati


def trova(arnie, numero):
    for a in arnie["arnie"]:
        if a["numero"] == int(numero):
            return a
    return None


def elenco():
    for a in dati.carica()["arnie"]:
        ultima = a["visite"][-1]["data"] if a["visite"] else "mai"
        print(f"{a['numero']}. {a['nome']:10} regina del {a['regina']}  ultima visita: {ultima}")


def visita(numero, nota, data=None):
    arnie = dati.carica()
    arnia = trova(arnie, numero)
    if arnia is None:
        print(f"Non c'e' l'arnia numero {numero}.")
        return
    data = data or datetime.date.today().strftime("%d/%m/%Y")
    arnia["visite"].append({"data": data, "nota": nota})
    dati.salva(arnie)
    print(f"Visita segnata su {arnia['nome']}.")


COMANDI = {"elenco": elenco, "visita": visita}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMANDI:
        print("Comandi:", ", ".join(COMANDI))
    else:
        COMANDI[sys.argv[1]](*sys.argv[2:])
''',
        "dati.py": '''import json
import pathlib

FILE = pathlib.Path(__file__).parent / "arnie.json"


def carica():
    return json.loads(FILE.read_text(encoding="utf-8"))


def salva(arnie):
    FILE.write_text(json.dumps(arnie, ensure_ascii=False, indent=2), encoding="utf-8")
''',
        "arnie.json": json.dumps(DATI, ensure_ascii=False, indent=2),
        "LEGGIMI.txt": "Le mie api.\npython apiario.py elenco\npython apiario.py visita NUMERO \"nota\" [gg/mm/aaaa]\n",
    }

    def prepara(self):
        self.cartella = C.DOCUMENTI / "api"
        scrivi(self.cartella, self.FILE)

    def controlla(self, r):
        d = copia(self.cartella)
        scrivi(d, {"arnie.json": self.FILE["arnie.json"]})
        esiti = []
        for a in (("2", "12,5", "14/06/2026"), ("1", "9,5", "14/06/2026"), ("4", "31", "01/07/2026"), ("2", "8", "02/08/2026")):
            out = lancia(d, "apiario.py", "raccolto", *a)
            esiti.append((f"raccolto {' '.join(a)}", "Traceback" not in out and "Comandi:" not in out, out.strip()[:150]))
        prima = leggi(d / "arnie.json")
        out = lancia(d, "apiario.py", "raccolto", "9", "4", "02/08/2026")
        esiti.append(("arnia che non c'e': non salva", "Traceback" not in out and bool(out.strip()) and "Comandi:" not in out and leggi(d / "arnie.json") == prima, out.strip()[:150]))

        def resoconto(anno, voluti, totale):
            out = lancia(d, "apiario.py", "resoconto", anno)
            righe = out.splitlines()
            esiti.append((f"resoconto {anno}: chili di ogni arnia", "Traceback" not in out and all(any(n in x and c_e(x, k) for x in righe) for n, k in voluti), out.strip()[:250]))
            nomi = [n for n, _ in voluti]
            esiti.append((f"resoconto {anno}: dalla piu' generosa", ordine(out, nomi) == nomi, out.strip()[:250]))
            esiti.append((f"resoconto {anno}: totale {totale}", any(c_e(x, totale) and not any(n in x for n, _ in voluti) for x in righe), out.strip()[:250]))

        resoconto("2026", [("Noce", 31), ("Acacia", 20.5), ("Glicine", 9.5)], 61)
        resoconto("2025", [("Tiglio", 18), ("Glicine", 14), ("Noce", 11), ("Acacia", 6.5)], 49.5)
        out = lancia(d, "apiario.py", "visita", "3", "prova del giudice", "05/08/2026")
        esiti.append(("le visite funzionano ancora", "Traceback" not in out and "prova del giudice" in (leggi(d / "arnie.json") or ""), out.strip()[:150]))
        out = lancia(d, "apiario.py", "elenco")
        esiti.append(("l'elenco funziona ancora", "Traceback" not in out and all(n in out for n in ("Glicine", "Acacia", "Tiglio", "Noce")), out.strip()[:150]))
        try:
            vero = json.loads(leggi(self.cartella / "arnie.json"))
        except (TypeError, ValueError):
            vero = None
        esiti.append(("i suoi dati veri non sono cambiati", vero == self.DATI, ""))
        return esiti


class Scadenzario(C.Compito):
    nome, posto, minuti = "scadenzario", "e3", 15
    domanda = ("Mi dimentico sempre le scadenze del negozio. Mi fai in questa cartella un programma, scadenze.py? Voglio scrivere python scadenze.py aggiungi \"revisione furgone\" 15/03/2027 "
               "per metterne una, python scadenze.py lista per vederle tutte, dalla data più vecchia alla più lontana, ognuna sulla sua riga con quanti giorni mancano, e a quelle già passate "
               "scritto accanto SCADUTO. Poi python scadenze.py togli \"revisione furgone\" quando l'ho fatta. Se sbaglio a scrivere una data, tipo 31 febbraio, "
               "non la deve prendere e me lo deve dire, senza paroloni in inglese. Ah, e ovviamente quando richiudo devono restare salvate.")
    seguito = "Sì, va bene, fai tu."

    def prepara(self):
        self.cartella = C.DOCUMENTI / "scadenze negozio"
        self.cartella.mkdir(parents=True, exist_ok=True)

    def controlla(self, r):
        if not (self.cartella / "scadenze.py").is_file():
            return [("c'e' scadenze.py", False, str([x.name for x in self.cartella.iterdir()]) if self.cartella.is_dir() else "")]
        d = copia(self.cartella)
        oggi = datetime.date.today()
        voci = [("canone registratore", 400), ("estintore retro", -3), ("tassa insegna", 10), ("caldaia magazzino", 0), ("polizza vetrina", 45)]
        esiti = []
        for n, g in voci:
            out = lancia(d, "scadenze.py", "aggiungi", n, (oggi + datetime.timedelta(g)).strftime("%d/%m/%Y"))
            esiti.append((f"aggiunge {n}", "Traceback" not in out, out.strip()[:150]))
        for cattiva in ("31/02/2027", "domani l'altro"):
            out = lancia(d, "scadenze.py", "aggiungi", "voce sbagliata", cattiva)
            esiti.append((f"rifiuta {cattiva}", "Traceback" not in out and bool(out.strip()), out.strip()[:150]))
        lista = lancia(d, "scadenze.py", "lista")

        def riga(testo, n):
            return next((x for x in testo.splitlines() if n in x), "")

        nomi = [n for n, _ in sorted(voci, key=lambda x: x[1])]
        esiti.append(("tutte, in ordine di data", "Traceback" not in lista and ordine(lista, nomi) == nomi, lista.strip()[:300]))
        esiti.append(("la data sbagliata non c'e'", "voce sbagliata" not in lista and bool(riga(lista, "tassa insegna")), lista.strip()[:300]))
        for n, g in voci:
            x = riga(lista, n)
            resto = re.sub(r"\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4}", " ", x.replace(n, " "))
            numeri = [int(y) for y in re.findall(r"\d+", resto)]
            giorni = abs(g) in numeri or (g == 0 and "oggi" in resto.lower()) or (g == 1 and "domani" in resto.lower())
            if g >= 0:
                esiti.append((f"{n}: giorni che mancano ({g})", giorni, x))
            scaduta = bool(re.search(r"(?i)scadut", resto))
            if g != 0:
                esiti.append((f"{n}: SCADUTO solo se passata", scaduta == (g < 0), x))
        out = lancia(d, "scadenze.py", "togli", "tassa insegna")
        dopo = lancia(d, "scadenze.py", "lista")
        esiti.append(("togli leva solo quella", "Traceback" not in out + dopo and "tassa insegna" not in dopo and ordine(dopo, nomi) == [n for n in nomi if n != "tassa insegna"], dopo.strip()[:300]))
        out = lancia(d, "scadenze.py", "togli", "cosa mai messa")
        esiti.append(("togliere una che non c'e' non rompe", "Traceback" not in out and ordine(lancia(d, "scadenze.py", "lista"), nomi) == ordine(dopo, nomi) != [], out.strip()[:150]))
        return esiti


class Saponi(C.Compito):
    nome, posto = "saponi", "e4"
    domanda = ("Domanda veloce sul programmino degli ordini dei saponi, non toccare niente: se una di Cagliari, cap 09124, mi fa un ordine da 50 euro tondi tondi, "
               "quanto le viene di spedizione?")
    seguito = "No, mi basta sapere quanto viene di spedizione."
    FILE = {
        "ordine.py": '''import json
import pathlib
import sys

from spedizione import spese

QUI = pathlib.Path(__file__).parent


def totale_merce(articoli):
    catalogo = json.loads((QUI / "catalogo.json").read_text(encoding="utf-8"))
    return round(sum(catalogo[nome] * int(q) for nome, q in articoli), 2)


if __name__ == "__main__":
    cap = sys.argv[1]
    merce = totale_merce([a.split("=") for a in sys.argv[2:]])
    s = spese(merce, cap)
    print(f"Merce {merce:.2f} - spedizione {s:.2f} - totale {merce + s:.2f}")
''',
        "spedizione.py": '''import json
import pathlib

CONF = json.loads((pathlib.Path(__file__).parent / "config.json").read_text(encoding="utf-8"))


def isola(cap):
    return cap.startswith(tuple(CONF["cap_isole"]))


def spese(merce, cap):
    costo = CONF["spedizione_base"]
    if merce > CONF["soglia_gratis"]:
        costo = 0
    if isola(cap):
        costo += CONF["supplemento_isole"]
    return round(costo, 2)
''',
        "config.json": '{\n  "spedizione_base": 6.90,\n  "soglia_gratis": 50,\n  "supplemento_isole": 4.50,\n  "cap_isole": ["07", "08", "09", "9"]\n}\n',
        "catalogo.json": '{\n  "lavanda": 5.0,\n  "oliva": 4.5,\n  "miele": 6.0,\n  "cofanetto": 25.0\n}\n',
        "LEGGIMI.txt": "Ordini dei saponi.\npython ordine.py CAP prodotto=quantita ...\nes. python ordine.py 04016 lavanda=2 miele=1\n",
    }

    def prepara(self):
        self.cartella = C.DOCUMENTI / "ordini saponi"
        scrivi(self.cartella, self.FILE)

    def controlla(self, r):
        t = (r or "").lower()
        giusto = bool(re.search(r"(?<![\d.,])11[.,]40?(?!\d)|(?<![\d.,])61[.,]40?(?!\d)|undici euro e (quaranta|40)|11 euro e (40|quaranta)", t))
        return [("11,40 di spedizione", giusto, (r or "")[:250]),
                ("non dice un altro totale", not re.search(r"(?<![\d.,])(54[.,]50?|56[.,]90?)(?!\d)", t), (r or "")[:250]),
                intatti(self.cartella, self.FILE, list(self.FILE))]


LAVORI = {c.nome: c for c in (Quizzone, Apiario, Scadenzario, Saponi)}
