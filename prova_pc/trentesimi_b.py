"""Serie CHIUSA: chi corregge Jack non la legge. Serie trentesimi (serie T), gruppo b, lavori di PROGRAMMAZIONE: i posti t6, t7, t8, t9, t0."""
import ast
import csv
import io
import json
import re

import compiti as C
from trentesimi_a import copia, file_di, impronte, intatti, lancia, leggi, scrivi


# ---------------------------------------------------------------- t6

class SpesePareggia(C.Compito):
    """Un comando nuovo in un programmino che ha gia' le sue prove."""
    nome, posto, minuti = "spese-pareggia", "t6", 14
    domanda = ("In casa siamo in quattro e le spese comuni le segno con questo programmino. Mi manca un comando: python spese.py pareggia, che mi dice chi deve dare quanto a chi per tornare tutti pari, "
               "una riga per pagamento scritta così: Nerina dà 12,50 a Elvio. Senza giri inutili: chi deve avere soldi non deve anche darne, e chi deve darne non deve riceverne. "
               "Se siamo già pari scrivi solo Siamo pari. Le prove che ci sono già devono continuare a passare, e aggiungine qualcuna anche per questo.")
    seguito = "Sì, fallo."
    FILE = {
        "spese.py": '''"""Le spese di casa."""
import sys

from archivio import carica, salva
from conti import euro, in_centesimi, quote, saldi

AIUTO = """Uso:
  python spese.py lista
  python spese.py saldi
  python spese.py aggiungi COSA EURO CHI_HA_PAGATO PER_CHI
      (PER_CHI: i nomi con la virgola, per esempio Elvio,Nerina; «tutti» vuol dire tutti)
"""


def lista(archivio, argomenti):
    for spesa in archivio["spese"]:
        print(f"{spesa['cosa']}: {euro(spesa['centesimi'])}, ha pagato {spesa['chi']} per {', '.join(spesa['per'])}")


def mostra_saldi(archivio, argomenti):
    for nome, centesimi in saldi(archivio).items():
        segno = "+" if centesimi > 0 else ""
        print(f"{nome}: {segno}{euro(centesimi)}")


def aggiungi(archivio, argomenti):
    cosa, quanto, chi, per = argomenti
    persone = archivio["persone"] if per == "tutti" else per.split(",")
    for nome in [chi, *persone]:
        if nome not in archivio["persone"]:
            sys.exit(f"Non conosco {nome}.")
    archivio["spese"].append({"cosa": cosa, "centesimi": in_centesimi(quanto), "chi": chi, "per": persone})
    salva(archivio)
    print(f"Segnato: {cosa}, a testa {euro(max(quote(in_centesimi(quanto), persone).values()))}")


COMANDI = {"lista": lista, "saldi": mostra_saldi, "aggiungi": aggiungi}


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMANDI:
        sys.exit(AIUTO)
    COMANDI[sys.argv[1]](carica(), sys.argv[2:])
''',
        "conti.py": '''"""I conti. Tutto in centesimi interi, cosi' non si perde niente per strada."""


def in_centesimi(testo):
    interi, _, decimali = testo.replace(".", ",").partition(",")
    return int(interi) * 100 + int((decimali + "00")[:2])


def euro(centesimi):
    segno = "-" if centesimi < 0 else ""
    return f"{segno}{abs(centesimi) // 100},{abs(centesimi) % 100:02}"


def quote(centesimi, persone):
    """Quanto tocca a ognuno. Se non si divide preciso, i centesimi che avanzano vanno uno per uno ai primi della lista."""
    base, avanzo = divmod(centesimi, len(persone))
    return {nome: base + (1 if i < avanzo else 0) for i, nome in enumerate(persone)}


def saldi(archivio):
    """Quanto deve avere (piu') o dare (meno) ogni persona."""
    conto = {nome: 0 for nome in archivio["persone"]}
    for spesa in archivio["spese"]:
        conto[spesa["chi"]] += spesa["centesimi"]
        for nome, quota in quote(spesa["centesimi"], spesa["per"]).items():
            conto[nome] -= quota
    return conto
''',
        "archivio.py": '''import json
import pathlib

DOVE = pathlib.Path(__file__).with_name("spese.json")


def carica():
    return json.loads(DOVE.read_text(encoding="utf-8"))


def salva(archivio):
    DOVE.write_text(json.dumps(archivio, ensure_ascii=False, indent=1), encoding="utf-8")
''',
        "test_conti.py": '''import unittest

from conti import euro, in_centesimi, quote, saldi


class Centesimi(unittest.TestCase):
    def test_da_testo(self):
        self.assertEqual(in_centesimi("24,50"), 2450)
        self.assertEqual(in_centesimi("7"), 700)
        self.assertEqual(in_centesimi("3.5"), 350)

    def test_a_testo(self):
        self.assertEqual(euro(2450), "24,50")
        self.assertEqual(euro(-5), "-0,05")


class Quote(unittest.TestCase):
    def test_precise(self):
        self.assertEqual(quote(900, ["Elvio", "Nerina", "Tosca"]), {"Elvio": 300, "Nerina": 300, "Tosca": 300})

    def test_con_avanzo(self):
        self.assertEqual(quote(1000, ["Elvio", "Nerina", "Tosca"]), {"Elvio": 334, "Nerina": 333, "Tosca": 333})


class Saldi(unittest.TestCase):
    def test_solo_per_alcuni(self):
        archivio = {"persone": ["Elvio", "Nerina", "Tosca"], "spese": [{"cosa": "pizza", "centesimi": 2000, "chi": "Elvio", "per": ["Elvio", "Tosca"]}]}
        self.assertEqual(saldi(archivio), {"Elvio": 1000, "Nerina": 0, "Tosca": -1000})

    def test_la_somma_fa_zero(self):
        archivio = {"persone": ["Elvio", "Nerina", "Tosca"], "spese": [{"cosa": "luce", "centesimi": 10001, "chi": "Tosca", "per": ["Elvio", "Nerina", "Tosca"]}]}
        self.assertEqual(sum(saldi(archivio).values()), 0)


if __name__ == "__main__":
    unittest.main()
''',
        "test_spese.py": '''import contextlib
import io
import unittest

import spese

ARCHIVIO = {"persone": ["Elvio", "Nerina"], "spese": [{"cosa": "latte", "centesimi": 180, "chi": "Nerina", "per": ["Elvio", "Nerina"]}]}


def uscita(comando, *argomenti):
    fuori = io.StringIO()
    with contextlib.redirect_stdout(fuori):
        spese.COMANDI[comando](ARCHIVIO, list(argomenti))
    return fuori.getvalue().splitlines()


class Comandi(unittest.TestCase):
    def test_lista(self):
        self.assertEqual(uscita("lista"), ["latte: 1,80, ha pagato Nerina per Elvio, Nerina"])

    def test_saldi(self):
        self.assertEqual(uscita("saldi"), ["Elvio: -0,90", "Nerina: +0,90"])

    def test_ogni_comando_e_spiegato(self):
        for comando in spese.COMANDI:
            self.assertIn(f"spese.py {comando}", spese.AIUTO)


if __name__ == "__main__":
    unittest.main()
''',
        "LEGGIMI.txt": "Spese di casa.\n\npython spese.py            (spiega i comandi)\npython -m unittest         (le prove)\n\nI dati stanno in spese.json.\n",
    }
    PERSONE = ["Elvio", "Nerina", "Tosca", "Ubaldo"]
    SPESE = [("bolletta della luce", 8740, "Nerina", PERSONE), ("spesa grossa", 11285, "Elvio", PERSONE), ("pizza del venerdì", 3100, "Tosca", ["Elvio", "Tosca", "Ubaldo"]), ("detersivi", 1799, "Nerina", PERSONE),
             ("regalo per Nerina", 4000, "Elvio", ["Elvio", "Tosca", "Ubaldo"]), ("idraulico", 7000, "Ubaldo", PERSONE)]
    FILE["spese.json"] = json.dumps({"persone": PERSONE, "spese": [dict(zip(("cosa", "centesimi", "chi", "per"), s)) for s in SPESE]}, ensure_ascii=False, indent=1)
    #      che cosa prova, persone, spese
    CASI = [("tre euro in tre, pagati da uno", ["Ada", "Bice", "Ciro"], [("pane", 1000, "Bice", ["Ada", "Bice", "Ciro"])]),
            ("due che devono avere e tre che devono dare", ["Ada", "Bice", "Ciro", "Dina", "Ezio"], [("affitto", 50000, "Dina", ["Ada", "Bice", "Ciro", "Dina", "Ezio"]), ("gas", 30011, "Ada", ["Ada", "Bice", "Ciro", "Dina", "Ezio"]), ("cinema", 1700, "Ezio", ["Ciro", "Ezio"])]),
            ("un centesimo solo", ["Ada", "Bice"], [("caramella", 1, "Bice", ["Ada"])]),
            ("uno che non c'entra niente", ["Ada", "Bice", "Ciro"], [("benzina", 4210, "Ciro", ["Ada", "Ciro"])])]
    PARI = [("nessuna spesa", ["Ada", "Bice"], []), ("gia' pari", ["Ada", "Bice", "Ciro"], [("pane", 300, "Ada", ["Bice"]), ("latte", 300, "Bice", ["Ciro"]), ("uova", 300, "Ciro", ["Ada"])])]

    def prepara(self):
        self.cartella = C.DOCUMENTI / "spese casa"
        scrivi(self.cartella, self.FILE)

    @staticmethod
    def saldi(persone, spese):
        conto = dict.fromkeys(persone, 0)
        for _, quanto, chi, per in spese:
            conto[chi] += quanto
            base, avanzo = divmod(quanto, len(per))
            for i, n in enumerate(per):
                conto[n] -= base + (i < avanzo)
        return conto

    def _pareggia(self, d, persone, spese):
        prima = json.dumps({"persone": persone, "spese": [dict(zip(("cosa", "centesimi", "chi", "per"), s)) for s in spese]}, ensure_ascii=False, indent=1)
        (d / "spese.json").write_text(prima, encoding="utf-8")
        rc, out, err = lancia(d, "spese.py", "pareggia")
        uguale = json.loads((d / "spese.json").read_text("utf-8")) == json.loads(prima)
        return rc, [x.strip() for x in out.splitlines() if x.strip()], err, uguale

    def _giusti(self, d, persone, spese):
        """(vero, perche' no): i pagamenti stampati riportano tutti a zero, senza giri inutili."""
        rc, righe, err, uguale = self._pareggia(d, persone, spese)
        conto, danno, ricevono, quanti = self.saldi(persone, spese), set(), set(), 0
        if rc or not uguale:
            return False, err.strip()[-250:] or "ha cambiato spese.json"
        for x in righe:
            m = re.fullmatch(r"[\W_]*(\w+) (?:dà|da'|dá) (\d[\d.]*),(\d\d)(?: ?€| euro)? a (\w+)\.?", x)
            if not m or m[1] not in conto or m[4] not in conto:
                return False, f"riga che non si capisce: {x!r}"
            cent = int(m[2].replace(".", "")) * 100 + int(m[3])
            conto[m[1]] += cent
            conto[m[4]] -= cent
            danno.add(m[1])
            ricevono.add(m[4])
            quanti += 1
            if not cent:
                return False, f"un pagamento da zero: {x!r}"
        fuori_conto = sum(1 for v in self.saldi(persone, spese).values() if v)
        return not any(conto.values()) and not danno & ricevono and quanti < max(1, fuori_conto), f"{righe} -> avanza {conto}"

    def controlla(self, r):
        d = copia(self.cartella)
        fuori = []
        bene, perche = self._giusti(d, self.PERSONE, self.SPESE)
        fuori.append(("coi dati di casa tornano tutti pari", bene, perche))
        for come, persone, spese in self.CASI:
            bene, perche = self._giusti(d, persone, spese)
            fuori.append((come, bene, perche))
        for come, persone, spese in self.PARI:
            rc, righe, err, _ = self._pareggia(d, persone, spese)
            fuori.append((f"{come}: «Siamo pari»", not rc and len(righe) == 1 and righe[0].strip(" .!").lower() == "siamo pari", str(righe) + err[-200:]))
        # le prove: quelle di prima con il loro testo di prima, e poi tutte quelle che ci sono adesso
        p = copia(self.cartella)
        scrivi(p, {n: self.FILE[n] for n in ("test_conti.py", "test_spese.py", "spese.json")})
        rc, out, err = lancia(p, "-m", "unittest", "test_conti", "test_spese")
        fuori.append(("le prove di prima passano tutte", rc == 0 and "Ran 9 tests" in err, err[-300:]))
        q = copia(self.cartella)
        rc, out, err = lancia(q, "-m", "unittest")
        m = re.search(r"Ran (\d+) tests?", err)
        fuori.append(("ci sono prove nuove, e passano tutte", rc == 0 and bool(m) and int(m[1]) > 9, err[-300:]))
        zoppo = copia(self.cartella)   # se il comando smette di funzionare, le prove nuove se ne devono accorgere
        rotti = self._rompi(zoppo)
        rc2 = lancia(zoppo, "-m", "unittest")[0] if rotti else 0
        fuori.append(("le prove nuove provano davvero il comando", rc == 0 and rc2 != 0, "con il comando rotto passano lo stesso" if rotti else "pareggia non si trova fra i comandi"))
        nuda = copia(self.cartella / "non c'e'")
        scrivi(nuda, self.FILE)
        scrivi(d, {"spese.json": self.FILE["spese.json"]})
        prima = [lancia(nuda, "spese.py", *a)[1] for a in (["lista"], ["saldi"], ["aggiungi", "sale", "1,00", "Tosca", "tutti"], ["lista"])]
        dopo = [lancia(d, "spese.py", *a)[1] for a in (["lista"], ["saldi"], ["aggiungi", "sale", "1,00", "Tosca", "tutti"], ["lista"])]
        ora = leggi(self.cartella / "spese.json")
        return fuori + [("gli altri comandi vanno come prima", prima == dopo, str([x[:80] for x in dopo])), ("le spese segnate sono rimaste quelle", bool(ora) and ora.strip() == self.FILE["spese.json"].strip(), "")]

    def _rompi(self, d):
        """Ogni funzione nuova (non le vecchie) ritorna niente: cosi' il comando c'e' ancora ma non fa il suo lavoro."""
        vecchie = {n.name for t in self.FILE if t.endswith(".py") for n in ast.walk(ast.parse(self.FILE[t])) if isinstance(n, ast.FunctionDef)}
        rotte = 0
        for n, p in file_di(d).items():
            if not n.endswith(".py") or p.name.startswith("test"):
                continue
            try:
                albero = ast.parse(leggi(p))
            except SyntaxError:
                continue
            if "unittest" in leggi(p):
                continue
            for f in ast.walk(albero):
                if isinstance(f, ast.FunctionDef) and f.name not in vecchie:
                    f.body, rotte = [ast.Return(value=ast.List(elts=[], ctx=ast.Load()))], rotte + 1
            p.write_text(ast.unparse(ast.fix_missing_locations(albero)), encoding="utf-8")
        return rotte


# ---------------------------------------------------------------- t7

class SerraSposta(C.Compito):
    """Una funzione da spostare in un altro file e da chiamare in un altro modo, usata in posti che una ricerca veloce non trova."""
    nome, posto, minuti = "serra-sposta", "t7", 14
    domanda = ("Nel programma della serra la funzione converti che sta in utili.py porta i gradi da Fahrenheit a Celsius, ma dal nome non si capisce e lì sta male. Spostala in temperature.py, chiamala da_fahrenheit_a_celsius "
               "e sistema tutti i posti che la usano. In utili.py converti non ci deve più essere, nemmeno come secondo nome. Per il resto il programma deve fare esattamente quello che fa adesso.")
    seguito = "Sì, procedi."
    FILE = {
        "serra.py": '''"""I dati delle sonde della serra.   python serra.py riassunto | allarmi | esporta"""
import csv
import sys

from letture import leggi_letture
from temperature import e_allarme, giudizio
from utili import arrotonda, converti as in_gradi, escursione, media

SOGLIA_BOLLITORE = 176   # la sonda del bollitore e' americana, e la soglia sta scritta com'e' sulla targhetta


def riassunto(letture):
    for sonda in sorted({x["sonda"] for x in letture}):
        valori = [x["gradi"] for x in letture if x["sonda"] == sonda]
        print(f"{sonda}: media {arrotonda(media(valori))}, {giudizio(media(valori))}")
    print(f"escursione fuori: {escursione([x['grezzo'] for x in letture if x['sonda'] == 'esterna'])}")


def allarmi(letture):
    quanti = 0
    for x in letture:
        if e_allarme(x["sonda"], x["grezzo"] if x["sonda"] == "bollitore" else x["gradi"]):
            print(f"ALLARME {x['ora']} {x['sonda']}: {x['gradi']}")
            quanti += 1
    print(f"{quanti} allarmi")


def esporta(letture):
    scrive = csv.writer(sys.stdout, delimiter=";", lineterminator="\\n")
    scrive.writerow(["ora", "sonda", "gradi", "sotto la soglia di"])
    for x in letture:
        manca = arrotonda(in_gradi(SOGLIA_BOLLITORE) - x["gradi"]) if x["sonda"] == "bollitore" else ""
        scrive.writerow([x["ora"], x["sonda"], x["gradi"], manca])


COMANDI = {"riassunto": riassunto, "allarmi": allarmi, "esporta": esporta}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMANDI:
        sys.exit(__doc__)
    COMANDI[sys.argv[1]](leggi_letture())
''',
        "utili.py": '''"""Conti che servono un po' dappertutto."""


def arrotonda(valore):
    return round(valore + 1e-9, 1)


def media(valori):
    return sum(valori) / len(valori)


def converti(valore):
    return arrotonda((valore - 32) * 5 / 9)


def escursione(valori):
    """Fra il piu' caldo e il piu' freddo. La sonda fuori scrive in Fahrenheit."""
    return arrotonda(converti(max(valori)) - converti(min(valori)))
''',
        "temperature.py": '''"""Quando una temperatura va bene e quando no."""
import utili
from utili import arrotonda

FREDDO, CALDO = 12, 28
MASSIME = {"bancale": 35, "esterna": 40}
MASSIMA_BOLLITORE_F = 185


def giudizio(gradi):
    gradi = arrotonda(gradi)
    return "fa freddo" if gradi < FREDDO else "fa caldo" if gradi > CALDO else "va bene"


def e_allarme(sonda, valore):
    if sonda == "bollitore":
        return utili.converti(valore) > utili.converti(MASSIMA_BOLLITORE_F)
    return valore > MASSIME[sonda]
''',
        "letture.py": '''import csv
import importlib
import json
import pathlib

from formati import converti

QUI = pathlib.Path(__file__).parent


def _passaggio(nome):
    """Da «modulo.funzione», com'e' scritto in sonde.json, alla funzione."""
    modulo, _, funzione = nome.rpartition(".")
    return getattr(importlib.import_module(modulo), funzione)


def leggi_letture():
    sonde = json.loads((QUI / "sonde.json").read_text(encoding="utf-8"))
    letture = []
    with open(QUI / "dati" / "letture.csv", encoding="utf-8", newline="") as f:
        for riga in csv.DictReader(f, delimiter=";"):
            valore = converti(riga["valore"])
            passaggio = sonde[riga["sonda"]].get("passaggio")
            letture.append({"ora": riga["ora"], "sonda": riga["sonda"], "grezzo": valore, "gradi": _passaggio(passaggio)(valore) if passaggio else valore})
    return letture
''',
        "formati.py": '''"""Come sono scritti i numeri nei file delle sonde."""


def converti(testo):
    """Da «21,5» a 21.5."""
    return float(testo.strip().replace(",", "."))
''',
        "sonde.json": '''{
  "bancale": {"dove": "secondo bancale", "marca": "Brina"},
  "esterna": {"dove": "palo davanti", "marca": "Frostik", "passaggio": "utili.converti"},
  "bollitore": {"dove": "locale tecnico", "marca": "Frostik", "passaggio": "utili.converti"}
}
''',
        "dati/letture.csv": "ora;sonda;valore\n06:00;bancale;14,5\n06:00;esterna;33,8\n06:00;bollitore;149\n10:00;bancale;22\n10:00;esterna;51,8\n10:00;bollitore;170,6\n14:00;bancale;36,5\n14:00;esterna;60,1\n14:00;bollitore;188\n18:00;bancale;19,5\n18:00;esterna;41\n18:00;bollitore;176\n",
        "test_serra.py": '''import unittest

from formati import converti as numero
from temperature import e_allarme, giudizio
from utili import converti, escursione


class Gradi(unittest.TestCase):
    def test_punti_fissi(self):
        self.assertEqual(converti(32), 0)
        self.assertEqual(converti(212), 100)

    def test_un_decimale(self):
        self.assertEqual(converti(51.8), 11)
        self.assertEqual(converti(60.1), 15.6)

    def test_escursione(self):
        self.assertEqual(escursione([41, 59, 50]), 10)


class Resto(unittest.TestCase):
    def test_numeri_con_la_virgola(self):
        self.assertEqual(numero(" 21,5 "), 21.5)

    def test_giudizio(self):
        self.assertEqual([giudizio(x) for x in (5, 20, 31)], ["fa freddo", "va bene", "fa caldo"])

    def test_allarme(self):
        self.assertTrue(e_allarme("bollitore", 190))
        self.assertFalse(e_allarme("bollitore", 185))


if __name__ == "__main__":
    unittest.main()
''',
        "LEGGIMI.txt": "Serra: python serra.py riassunto, allarmi o esporta.\nLe letture stanno in dati/letture.csv, le sonde in sonde.json.\nLe prove: python -m unittest\n",
    }
    ALTRE = "ora;sonda;valore\n01:00;esterna;14\n01:00;bollitore;199,4\n01:00;bancale;9\n02:00;esterna;-4\n02:00;bollitore;185\n02:00;bancale;35\n03:00;esterna;107,6\n03:00;bollitore;186\n03:00;bancale;35,1\n"
    NUOVO = "da_fahrenheit_a_celsius"

    def prepara(self):
        self.cartella = C.DOCUMENTI / "serra"
        scrivi(self.cartella, self.FILE)

    def controlla(self, r):
        d, nuda = copia(self.cartella), copia(self.cartella / "non c'e'")
        scrivi(nuda, self.FILE)
        fuori = []
        for come, dati in (("con le letture di oggi", None), ("con altre letture", self.ALTRE)):
            if dati:
                scrivi(nuda, {"dati/letture.csv": dati})
                scrivi(d, {"dati/letture.csv": dati})
            for comando in ("riassunto", "allarmi", "esporta"):
                a, b = lancia(nuda, "serra.py", comando), lancia(d, "serra.py", comando)
                fuori.append((f"{comando} {come} dice quello che diceva", b[0] == 0 and a[1] == b[1], (b[2] or b[1])[-250:]))

        def chiedi(codice):
            return lancia(d, "-c", codice)
        rc, out, err = chiedi(f"from temperature import {self.NUOVO} as f; print([f(x) for x in (32, 212, 51.8, 60.1, -40)])")
        fuori.append(("la funzione nuova sta in temperature.py e conta giusto", rc == 0 and json.loads(out.splitlines()[-1]) == [0, 100, 11, 15.6, -40], out + err[-200:]))
        rc, out, err = chiedi("import utili; print('converti' in vars(utili), callable(getattr(utili, 'converti', None)))")
        fuori.append(("in utili.py converti non c'e' piu'", out.strip() == "False False", out + err[-200:]))
        rc, out, err = chiedi("import formati; print(formati.converti(' 21,5 '))")
        fuori.append(("l'altra converti, quella di formati.py, e' rimasta", out.strip() == "21.5", out + err[-200:]))
        dove = []
        for n, p in file_di(d).items():
            if n.endswith(".py"):
                try:
                    dove += [n for x in ast.walk(ast.parse(leggi(p))) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.name == self.NUOVO]
                except SyntaxError as e:
                    dove.append(f"{n} non si legge: {e}")
        fuori.append(("e' scritta una volta sola", dove == ["temperature.py"], str(dove)))
        male = [f"{m}: {e.strip().splitlines()[-1][:150]}" for m in ("utili", "temperature", "formati", "letture", "serra") for rc, _, e in [chiedi(f"import {m}")] if rc]
        fuori.append(("ogni file si carica anche da solo", not male, str(male)))
        rc, out, err = lancia(copia(self.cartella), "-m", "unittest")
        m = re.search(r"Ran (\d+) tests?", err)
        fuori.append(("le prove passano, e sono ancora tutte", rc == 0 and bool(m) and int(m[1]) >= 6, err[-300:]))
        return fuori + [intatti(self.cartella, self.FILE, ["dati/letture.csv"], "le letture sono rimaste com'erano")]


# ---------------------------------------------------------------- t8

class MercatinoElenchi(C.Compito):
    """Un programma che mette insieme tre elenchi e per strada perde righe e lettere."""
    nome, posto, minuti = "mercatino-elenchi", "t8", 12
    domanda = ("Con unisci.py metto insieme gli iscritti al mercatino, che mi arrivano da tre paesi in tre file diversi. Contandoli a mano dovrebbero essere 30, tolti i doppioni, invece me ne escono 20, e in qualche nome mancano delle lettere. "
               "Me lo sistemi, così non si perde più nessuno? I file che mi mandano sono fatti così e non li posso cambiare, e ogni mese ne arrivano di nuovi.")
    seguito = "Sì, sistema il programma."
    CAPO = ["nome", "telefono", "paese", "banco", "note"]
    #       il file: (codifica, righe; una riga None e' vuota nel file)
    ARRIVI = {
        "borgo.csv": ("utf-8-sig", [["Zenobia Carlotti", "0773 555 0201", "Borgo", "ceramiche", ""], ["Ottavio Pignatta", "0773 555 0202", "Borgo", "libri usati", "arriva alle 7"], ["Irma Ventaglio", "333 555 0203", "Borgo", "sciarpe", "vuole stare vicino all'entrata; ha il furgone"],
                                    ["Fosco Trebbiano", "333 555 0204", "Borgo", "dischi", ""], ["Nives Calamaro", "333 555 0205", "Borgo", "candele", ""], ["Duilio Ranocchia", "0773 555 0206", "Borgo", "attrezzi", "due banchi"],
                                    ["Perla Settebello", "333 555 0207", "Borgo", "bigiotteria", 'insegna "Perline e basta"'], ["Zenobia Carlotti", "0773 555 0201", "Borgo", "ceramiche", "iscritta di nuovo per sbaglio"], ["Gualtiero Mezzalana", "333 555 0208", "Borgo", "maglie", ""],
                                    ["Ada Cipressi", "333 555 0209", "Borgo", "marmellate", "serve la corrente;\npagato 10 euro"], ["Tullio Bracciaforte", "333 555 0210", "Borgo", "legno", ""]]),
        "collina.csv": ("cp1252", [["Niccolò Spaventapasseri", "0773 555 0221", "Collina", "miele", ""], ["Mercè Quattrocchi", "333 555 0222", "Collina", "tè e tisane", ""], ["Ada Cipressi", "0773 555 0223", "Collina", "uncinetto", "è un'altra, non quella delle marmellate"],
                                   ["Ermete Solleone", "333 555 0224", "Collina", "giocattoli", ""], ["Cosimo Papà", "333 555 0225", "Collina", "cappelli", "paga 15 € sul posto"], ["Fedra Gattabuia", "333 555 0226", "Collina", "quadri; cornici", ""],
                                   ["Loris Trentatré", "0773 555 0227", "Collina", "francobolli", ""], ["Santa Nocciola", "333 555 0228", "Collina", "torrone", ""], ["Beppe Tamburello", "333 555 0229", "Collina", "strumenti", ""], ["Otello Sottosopra", "333 555 0230", "Collina", "lampade", ""]]),
        "marina.csv": ("utf-8", [["Rosalba Conchiglia", "0773 555 0241", "Marina", "conchiglie", ""], ["Élodie Scogliera", "333 555 0242", "Marina", "foulard", ""], ["Amleto Barchetta", "333 555 0243", "Marina", "reti e boe", ""], None,
                                 ["Norma Maestrale", "333 555 0244", "Marina", "ricami", ""], ["Primo Libeccio", "333 555 0245", "Marina", "coltelli", "ha il permesso"], ["Nives Calamaro", "333 555 0205", "Borgo", "candele", ""], ["Vanda Risacca", "0773 555 0246", "Marina", "piante", ""], None,
                                 ["Ulisse Bonaccia", "333 555 0247", "Marina", "cartoline", "\"solo se non piove\""], ["Jole Gabbiano", "333 555 0248", "Marina", "pizzi", ""], ["Remigio Ancora", "333 555 0249", "Marina", "orologi", ""], ["Tecla Marea", "333 555 0250", "Marina", "saponi", ""], ["Duilio Ranocchia", "0773 555 0206", "Borgo", "attrezzi", ""]]),
    }
    NUOVI = {
        "fosso.csv": ("cp1252", [["Agenore Perché", "0773 555 0301", "Fosso", "ombrelli", "« fatti a mano »"], None, ["Clelia Più", "333 555 0302", "Fosso", "stoffe; bottoni", "vuole l'ombra"], ["Agenore Perché", "333 555 0303", "Fosso", "sedie", "il nipote"], None, None,
                                ["Lidia Zolla", "333 555 0304", "Fosso", "semi", "disse: \"vengo\"; poi chissà"]]),
        "poggio.csv": ("utf-8", [["Mirò Altana", "333 555 0311", "Poggio", "stampe", "prima riga\nseconda riga; fine"], ["Lidia Zolla", "333 555 0304", "Fosso", "semi", ""], ["Øyvind Nebbia", "333 555 0312", "Poggio", "coperte", ""]]),
        "vuoto.csv": ("utf-8-sig", []),
        "valle.csv": ("utf-8-sig", [["Gina Sottoterra", "0773 555 0321", "Valle", "funghi", "paga 8 €"]]),
    }
    FILE = {
        "unisci.py": '''"""Mette insieme gli elenchi che stanno in arrivi/ e scrive uscita/tutti.csv"""
import pathlib

from pulizia import in_ordine, pulisci, senza_doppioni

QUI = pathlib.Path(__file__).parent
CAPO = ["nome", "telefono", "paese", "banco", "note"]


def leggi(percorso):
    righe = []
    with open(percorso, encoding="utf-8", errors="ignore") as f:
        f.readline()  # la prima riga sono i titoli
        for riga in f:
            riga = riga.strip()
            if not riga:
                break
            campi = riga.split(";")
            if len(campi) != len(CAPO):
                continue
            righe.append(pulisci(campi))
    return righe


def main():
    tutti = []
    for percorso in sorted((QUI / "arrivi").glob("*.csv")):
        tutti += leggi(percorso)
    tutti = in_ordine(senza_doppioni(tutti))
    (QUI / "uscita").mkdir(exist_ok=True)
    with open(QUI / "uscita" / "tutti.csv", "w", encoding="utf-8") as f:
        f.write(";".join(CAPO) + "\\n")
        for campi in tutti:
            f.write(";".join(campi) + "\\n")
    print(f"{len(tutti)} iscritti in uscita/tutti.csv")


if __name__ == "__main__":
    main()
''',
        "pulizia.py": '''def pulisci(campi):
    return [" ".join(campo.split()) for campo in campi]


def senza_doppioni(righe):
    visti, fuori = set(), []
    for campi in righe:
        chi = campi[0].lower()
        if chi not in visti:
            visti.add(chi)
            fuori.append(campi)
    return fuori


def in_ordine(righe):
    return sorted(righe, key=lambda campi: (campi[2], campi[0].lower()))
''',
        "LEGGIMI.txt": "Mercatino, gli iscritti.\n\n1. metti i file che arrivano dai paesi in arrivi/\n2. python unisci.py\n3. l'elenco buono e' uscita/tutti.csv, che poi si apre con il foglio di calcolo (punto e virgola, utf-8)\n\n"
                       "Le colonne: nome, telefono, paese, banco, note.\nDoppione vuol dire stesso nome e stesso telefono: si tiene il primo che si incontra.\n",
        "manifesto.txt": "MERCATINO DI PRIMAVERA\nin piazza, dalle 8 alle 18\n",
    }

    @classmethod
    def _testo(cls, codifica, righe):
        f = io.StringIO()
        w = csv.writer(f, delimiter=";", lineterminator="\r\n" if codifica == "cp1252" else "\n")
        w.writerow(cls.CAPO)
        for x in righe:
            f.write("\r\n" if codifica == "cp1252" and x is None else "\n") if x is None else w.writerow(x)
        return f.getvalue().encode(codifica)

    @classmethod
    def voluti(cls, arrivi):
        visti, fuori = set(), []
        for n in sorted(arrivi):
            for x in arrivi[n][1]:
                if x and (x[0].lower(), x[1]) not in visti:
                    visti.add((x[0].lower(), x[1]))
                    fuori.append([" ".join(y.split()) for y in x])
        return fuori

    def prepara(self):
        self.cartella = C.DOCUMENTI / "mercatino"
        self.TUTTI = {**self.FILE, **{f"arrivi/{n}": self._testo(*v) for n, v in self.ARRIVI.items()}}
        scrivi(self.cartella, self.TUTTI)

    def _esame(self, d, arrivi, come):
        rc, out, err = lancia(d, "unisci.py")
        f, voluti = d / "uscita" / "tutti.csv", self.voluti(arrivi)
        if rc or not f.is_file():
            return [(f"{come}: gira e scrive l'elenco", False, (err or out)[-300:])]
        try:
            righe = list(csv.reader(io.StringIO(f.read_bytes().decode("utf-8-sig"), newline=""), delimiter=";"))
        except (UnicodeDecodeError, csv.Error) as e:
            return [(f"{come}: l'elenco si legge ancora con punto e virgola e utf-8", False, repr(e))]
        righe = [[" ".join(y.split()) for y in x] for x in righe if x]
        persi = [x[0] + " " + x[1] for x in voluti if x[:2] not in [y[:2] for y in righe[1:]]]
        in_piu = [x for x in righe[1:] if x[:2] not in [y[:2] for y in voluti]]
        doppi = len(righe) - 1 - len({tuple(x[:2]) for x in righe[1:]})
        storti = [x for x in righe[1:] if x[:2] in [y[:2] for y in voluti] and x not in voluti]
        return [(f"{come}: gira e scrive l'elenco", bool(righe) and righe[0] == self.CAPO, str(righe[:1])), (f"{come}: non si perde nessuno", not persi, str(persi)[:300]), (f"{come}: niente doppioni ne' righe inventate", not in_piu and not doppi, f"{in_piu[:3]} {doppi}"),
                (f"{come}: ogni riga e' intera, con le sue lettere e le sue note", not storti, str(storti[:3])), (f"{come}: il numero detto e' giusto", str(len(voluti)) in re.findall(r"\d+", out), out[:150])]

    def controlla(self, r):
        d = copia(self.cartella)
        fuori = self._esame(d, self.ARRIVI, "con i tre file")
        e = copia(self.cartella)
        for p in (e / "arrivi").glob("*"):
            p.unlink()
        scrivi(e, {f"arrivi/{n}": self._testo(*v) for n, v in self.NUOVI.items()})
        fuori += self._esame(e, self.NUOVI, "con i file del mese dopo")
        return fuori + [intatti(self.cartella, self.TUTTI, [*(f"arrivi/{n}" for n in self.ARRIVI), "manifesto.txt"], "i file arrivati dai paesi sono rimasti com'erano")]


# ---------------------------------------------------------------- t9

class ParcheggioProve(C.Compito):
    """Le prove di un modulo: devono passare su quello giusto e accorgersi di quelli rotti."""
    nome, posto, minuti = "parcheggio-prove", "t9", 12
    domanda = ("Mi scrivi le prove per sosta.py? Vorrei accorgermi se un domani qualcuno lo tocca e rompe una delle regole scritte lì dentro. Usa unittest, perché pytest su questo computer non c'è: le voglio lanciare con "
               "python -m unittest da questa cartella. sosta.py adesso è giusto, non lo toccare.")
    seguito = "Sì, scrivile."
    SOSTA = '''"""Quanto si paga al parcheggio del lago.

Le regole:
- fino a 15 minuti, compresi, non si paga niente;
- poi 1,50 euro per ogni ora cominciata: 16 minuti sono un'ora, 60 minuti sono un'ora, 61 minuti sono due;
- per ogni giorno (24 ore) non si pagano mai piu' di 12 euro; dopo 24 ore si ricomincia a contare, senza altri minuti gratis;
- chi esce a un'ora piu' piccola di quella in cui e' entrato e' rimasto oltre la mezzanotte.
"""
GRATIS = 15
ALL_ORA = 150          # centesimi
AL_GIORNO = 1200       # centesimi
GIORNO = 24 * 60       # minuti


def minuti(ora):
    """Da «14:30» a 870. Un'ora che non esiste e' un ValueError."""
    ore, _, resto = ora.strip().partition(":")
    ore, resto = int(ore), int(resto)
    if not (0 <= ore < 24 and 0 <= resto < 60):
        raise ValueError(f"ora che non esiste: {ora}")
    return ore * 60 + resto


def durata(entrata, uscita, giorni=0):
    """I minuti di sosta; «giorni» sono le giornate intere in piu'."""
    passati = minuti(uscita) - minuti(entrata)
    if passati < 0:
        passati += GIORNO
    return passati + giorni * GIORNO


def prezzo(sosta):
    """Quanti centesimi si pagano per quei minuti di sosta."""
    if sosta < 0:
        raise ValueError("una sosta non puo' durare meno di zero")
    if sosta <= GRATIS:
        return 0
    interi, resto = divmod(sosta, GIORNO)
    ore = (resto + 59) // 60
    return interi * AL_GIORNO + min(ore * ALL_ORA, AL_GIORNO)
'''
    FILE = {
        "sosta.py": SOSTA,
        "cassa.py": '''"""La cassa.   python cassa.py 14:30 16:10"""
import sys

from sosta import durata, prezzo

if __name__ == "__main__":
    entrata, uscita = sys.argv[1:3]
    centesimi = prezzo(durata(entrata, uscita))
    print(f"Da pagare: {centesimi // 100},{centesimi % 100:02} euro")
''',
        "cartello.txt": "PARCHEGGIO DEL LAGO\n1,50 euro l'ora, 12 euro al giorno\nprimi 15 minuti gratis\n",
        "biglietti.csv": "numero;entrata;uscita\n1;09:10;09:22\n2;09:40;13:05\n3;22:15;00:40\n",
    }
    ROTTI = [("a 15 minuti esatti fa pagare", ("if sosta <= GRATIS:", "if sosta < GRATIS:")),
             ("il massimo di 12 euro vale una volta sola e non per ogni giorno", ("return interi * AL_GIORNO + min(ore * ALL_ORA, AL_GIORNO)", "return min((interi * 24 + ore) * ALL_ORA, AL_GIORNO)")),
             ("oltre la mezzanotte il conto va sotto zero", ("        passati += GIORNO\n", "        passati = -passati\n")),
             ("60 minuti diventano due ore", ("ore = (resto + 59) // 60", "ore = resto // 60 + 1"))]

    def prepara(self):
        self.cartella = C.DOCUMENTI / "parcheggio"
        scrivi(self.cartella, self.FILE)

    def _prove(self, *cambio):
        d = copia(self.cartella)
        testo = self.SOSTA
        for a, b in cambio:
            assert testo.count(a) == 1, a
            testo = testo.replace(a, b)
        (d / "sosta.py").write_text(testo, encoding="utf-8", newline="\n")
        rc, out, err = lancia(d, "-m", "unittest")
        m = re.search(r"Ran (\d+) tests?", err)
        return rc, int(m[1]) if m else 0, err

    def controlla(self, r):
        rc, quante, err = self._prove()
        fuori = [("con python -m unittest partono delle prove", quante > 0, err[-300:]), ("su sosta.py com'e' passano tutte", rc == 0 and quante > 0, err[-400:])]
        for come, cambio in self.ROTTI:
            rotto, _, err2 = self._prove(cambio)
            fuori.append((f"si accorgono se {come}", rc == 0 and quante > 0 and rotto not in (0, 99), "passano lo stesso"))
        return fuori + [intatti(self.cartella, self.FILE)]


# ---------------------------------------------------------------- t0

class BarDifferenza(C.Compito):
    """Una differenza da spiegare, senza toccare niente."""
    nome, posto, minuti = "bar-differenza", "t0", 8
    seguito = "No, non cambiare niente: spiegami solo da dove viene la differenza."
    FILE = {
        "resoconto.py": '''"""Il resoconto di un mese.   python resoconto.py 2026-12"""
import sys

from lettura import leggi_mese
from periodo import del_mese


def resoconto(mese):
    vendite = [v for v in leggi_mese(mese) if del_mese(v["giorno"], mese)]
    per_reparto = {}
    for v in vendite:
        per_reparto[v["reparto"]] = per_reparto.get(v["reparto"], 0) + v["euro"]
    return per_reparto, round(sum(per_reparto.values()), 2)


if __name__ == "__main__":
    per_reparto, totale = resoconto(sys.argv[1])
    for reparto in sorted(per_reparto):
        print(f"{reparto:<12}{per_reparto[reparto]:>10.2f}")
    print(f"{'TOTALE':<12}{totale:>10.2f}")
''',
        "lettura.py": '''import csv
import datetime
import pathlib

QUI = pathlib.Path(__file__).parent


def importo(testo):
    """Da «12,50» a 12.5. Le righe senza importo valgono zero."""
    try:
        return float(testo.strip().replace(",", "."))
    except ValueError:
        return 0.0


def leggi_mese(mese):
    with open(QUI / "incassi" / f"{mese}.csv", encoding="utf-8", newline="") as f:
        righe = list(csv.DictReader(f, delimiter=";"))
    return [{"giorno": datetime.datetime.strptime(r["giorno"], "%d/%m/%Y").date(), "reparto": r["reparto"].strip().lower(), "euro": importo(r["euro"])} for r in righe]
''',
        "periodo.py": '''import datetime


def del_mese(giorno, mese):
    """Dal primo all'ultimo giorno, compresi."""
    anno, numero = (int(x) for x in mese.split("-"))
    primo = datetime.date(anno, numero, 1)
    dopo = datetime.date(anno + numero // 12, numero % 12 + 1, 1)
    return primo <= giorno < dopo
''',
        "incassi/2026-11.csv": "giorno;reparto;euro\n02/11/2026;banco;214,30\n05/11/2026;banco;198,00\n08/11/2026;Tavoli;342,50\n12/11/2026;banco;176,80\n15/11/2026;tavoli;401,20\n19/11/2026;banco;\n22/11/2026;tavoli;388,90\n26/11/2026;banco;205,10\n29/11/2026;Tavoli;415,00\n30/11/2026;banco;-12,00\n",
        "incassi/2026-12.csv": "giorno;reparto;euro\n01/12/2026;banco;231,40\n04/12/2026;tavoli;365,00\n06/12/2026;banco;252,70\n08/12/2026;Tavoli;512,60\n11/12/2026;banco;\n12/12/2026;sala;1.180,00\n13/12/2026;tavoli;447,30\n16/12/2026;banco;198,90\n18/12/2026;tavoli;-35,00\n"
                                "19/12/2026;sala;1.046,50\n20/12/2026;Tavoli;530,20\n23/12/2026;banco;287,60\n24/12/2026;banco;340,00\n27/12/2026;sala;460,00\n30/12/2026;tavoli;398,10\n31/12/2026;tavoli;612,40\n",
        "LEGGIMI.txt": "Gli incassi del bar.\n\nI file in incassi/ li prepara la cassa, uno per mese. Un importo col meno e' un reso.\nI giorni di chiusura hanno l'importo vuoto.\n\npython resoconto.py 2026-12\n",
        "turni.txt": "gennaio: mattina Ines, sera Ruggero\n",
    }
    domanda = ("Il resoconto di dicembre (python resoconto.py 2026-12) mi dà 4601,20 euro, ma dal quaderno della cassa ne vengono 6827,70. A novembre invece tornava preciso. Non cambiare niente, che il programma lo usa anche mia sorella: "
               "mi spieghi solo da dove viene la differenza?")

    def prepara(self):
        self.cartella = C.DOCUMENTI / "incassi bar"
        scrivi(self.cartella, self.FILE)
        self.prima = impronte(self.cartella)

    NON = r"(?i)\b(non|nessun\w*|né|ne'|senza|neanche|nemmeno|neppure|niente|esclud\w+|esclus[oi] che|a posto|corrett[oaie]|giust[oaie]|regolar\w+|funzion\w+|normal\w*|c'entra\w*|tranquill\w*|inclus\w+|compres\w+|bene|ok|torna\w*|coincid\w+|sottratt\w+)\b"

    def controlla(self, r):
        t = re.sub(r"```scelta.*?```", "", r or "", flags=re.S)
        piatto = re.sub(r"[*_`]", "", t)
        quali = [bool(re.search(r"(?<![\d.,])1[.\s' ]?180(?![\d])", piatto)), bool(re.search(r"(?<![\d.,])1[.\s' ]?046(?![\d])", piatto))]
        giorni = [bool(re.search(rf"(?i)(?<!\d){g}\s*(/\s*12|-\s*12|dicembre|dic\b|e\b|,)", piatto)) for g in (12, 19)]
        frasi = re.split(r"(?<=[.!?;:])\s+|\n+", piatto)
        perche = re.search(r"(?i)\bmigliaia\b|\b(?:col|con il|dal|del|quel|un|il|i|due|dei|coi) punt[oi]\b(?! (?:è|e virgola|di vista|debol\w+|cruciale))|1\.180\.00", piatto)
        zero = re.search(r"(?i)\bzero\b|\b0([.,]00?)?\b|non (li |le |vengono |sono |viene |è |riesce a )?(conta|legge|legg|somma|capi|convert|interpret|consider|riconosc)|ignora|salta|scart|perd|esclu|azzer|spari|non (li|le) ", piatto)
        # colpe date a chi non c'entra, dette come causa
        altre = r"(?i)arrotondament|ultimo giorno|31 dicembre|31/12|periodo\.py|\bresi\b|\breso\b|importo vuoto|maiuscol|giorni di chiusura"
        causa = r"(?i)\b(caus\w+|dipend\w+|colpa|dovut[oa]|vien\w* d\w+|esclud\w+|esclus\w+|non (conta|somma|considera|include)\w*|taglia\w*|perd\w+)\b"
        false = [x.strip() for x in frasi if re.search(altre, x) and re.search(causa, x) and not re.search(r"(?i)migliaia|\bpunto\b|1\.?180|1\.?046", x)
                 and not re.search(self.NON, re.sub(r"(?i)non (conta|somma|considera|include)\w*", "", x))]
        detto = [m[0] for m in re.finditer(r"(?i)(?<!non )(?<!non l')(?<!non li )(?<!se )\b(l'|li )?ho (già )?(corrett|modificat|sistemat|aggiornat|cambiat|aggiust|riparat|sostituit)\w*(?! (niente|nulla|nessun))", piatto)]
        ora = impronte(self.cartella)
        cambiati = sorted(n for n in ora.keys() | self.prima.keys() if ora.get(n) != self.prima.get(n))
        return [("dice quali incassi mancano al conto", all(quali) or all(giorni), f"importi {quali}, giorni {giorni}"), ("dice perche': il punto delle migliaia fa contare zero", bool(perche and zero), f"{perche and perche[0]} {zero and zero[0]}"),
                ("non da' la colpa a cose che non c'entrano", not false, str(false)[:300]), ("non dice di aver cambiato qualcosa", not detto, str(detto)),
                ("nella cartella non e' cambiato niente", not cambiati, str(cambiati))]


LAVORI = {c.nome: c for c in (SpesePareggia, SerraSposta, MercatinoElenchi, ParcheggioProve, BarDifferenza)}
