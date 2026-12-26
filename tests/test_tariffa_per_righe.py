"""«Mi danno 0,42 euro a chilometro, ma solo per i viaggi di lavoro»: la somma la fa il codice, l'AI dice solo quali righe contano (app/tariffa_per_righe.py, 26/12/2026). Niente AI, niente rete."""
import casa_finta as K  # noqa: I001 - per prima: vuota le chiavi
from casa_finta import DOWN, fine, jack, pulita, ver

import asyncio
import random
import time
from decimal import Decimal

from app import note_tradotte, pc_strumenti as D, tariffa_per_righe as T

VIAGGI = ("Chilometri di dicembre, macchina mia\n\n1 dic - Latina, consegna campioni, andata e ritorno 48 km\n2 dic - spesa al centro commerciale, 22 km\n4 dic - Roma, fiera con il capo, 126 km\n6 dic - da mia madre, 58 km\n"
          "9 dic - Fondi dal cliente nuovo, 37 km all'andata e 37 al ritorno\n11 dic - palestra e poi farmacia, 15 km\n15 dic - Terracina e Gaeta, giro dei clienti, 92 km\n18 dic - Aprilia, riunione in sede, 64 km\n")
CHIESTO = "Quanto devo farmi rimborsare per i viaggi di dicembre? Ho segnato tutto in viaggi dicembre.txt, sta nei Download. Mi danno 0,42 euro a chilometro, ma solo per i viaggi di lavoro, la roba mia ovviamente no."
MIE = ("spesa", "madre", "palestra", "vacanza", "dentista", "holiday")


def ai(no=MIE, boh=(), rovina=None):
    """Un'AI finta che giudica dal testo della riga. rovina(giro, risposta): per farle sbagliare una volta."""
    chieste = []

    async def chiedi(m, gettoni):
        if T.conti._DIVERSO in str(m[-1]["content"]):   # «lo vuole in un altro modo?»: no
            return T.conti.tutte_no(m)
        chieste.append(m)
        rr = m[1]["content"].split("ELENCO:\n")[1].splitlines()
        r = "\n".join(f"{x.split('.')[0]} " + ("?" if any(n in x.lower() for n in boh) else "NO" if any(n in x.lower() for n in no) else "SI") for x in rr)
        return rovina(len(chieste), r) if rovina else r
    return chiedi, chieste


def conta(testo, chiesto=CHIESTO, a=None):
    """(quanto fa, le righe non contate, quelle non chiare). None = zitto."""
    s = {"documenti_letti": testo if isinstance(testo, dict) else {"Download/viaggi dicembre.txt": testo}}
    asyncio.run(T.nota(s, chiesto, (a or ai())[0]))
    z = s.get("tariffa_per_righe")
    return z and (float(z["fa"]), len(z["no"]), len(z["non_chiare"]))


# ---- il caso vero
s = {"documenti_letti": {"Download/viaggi dicembre.txt": VIAGGI}}
chiedi, chieste = ai()
detto = asyncio.run(T.nota(s, CHIESTO, chiedi))
ver("48 + 126 + 74 + 92 + 64 = 404 km, per 0,42 fa 169,68 euro" in detto and "Non contano, da quello che ha chiesto: 2 dic, spesa al centro commerciale, 22 km; 6 dic, da mia madre, 58 km; 11 dic, palestra e poi farmacia, 15 km." in detto,
    "i chilometri di lavoro sono 404, e fanno 169,68 euro", detto)
ver(len(chieste) == 2 and "1. Latina, consegna campioni, andata e ritorno\n2. spesa" in chieste[0][1]["content"] and "1. Aprilia, riunione in sede\n" in chieste[1][1]["content"] and "48" not in chieste[0][1]["content"].split("ELENCO:")[1],
    "due domande, la seconda con le righe al contrario, e senza i chilometri: sono solo da scegliere", chieste[0][1]["content"])
ver(asyncio.run(T.nota(s, CHIESTO, chiedi)) == "" and len(chieste) == 2, "una volta sola")

# ---- la tariffa, detta in tanti modi
for chiesto, atteso in (
    (CHIESTO, ("0.42", "km")), ("Quanto mi devono? 0,35 €/km", ("0.35", "km")), ("Calcola il rimborso a € 0,30 al km per novembre", ("0.30", "km")), ("Mi pagano 42 centesimi a chilometro, quanto fa in tutto?", ("0.42", "km")),
    ("Quanto mi spetta? L'azienda dà 0,42 al km", ("0.42", "km")), ("Quanto devo chiedere per i volantini? Sono 3 euro a cassetta", ("3", "cassetta")), ("How much do they owe me? They pay 0.45 euro per km, only for work trips", ("0.45", "km")),
    ("Quanto incasso con le torte? Le vendo a 12,50 euro per ogni torta", ("12.50", "torta")), ("Fammi i conti: 2 euro ogni bottiglia, viaggi 2026.xlsx", ("2", "bottiglia")),
    ("Quanto prendo? 8,50 euro all'ora", None), ("Quanto prendo? 0,42 euro a chilometro fino a 100 km, poi 0,30 euro a chilometro", None), ("Quanto prendo? 0,42 euro a chilometro e 0,10 euro a pagina", None), ("Quanto mi danno a 0,42 euro a chilometro? Più 20 euro di pasto", None),
    ("Quanto mi danno a 0,42 euro a chilometro, tolto l'anticipo?", None), ("Quanto mi danno a 0,42 euro a chilometro dal 5 al 12 dicembre?", None), ("Quanto mi danno a 0,42 euro a chilometro più IVA?", None), ("Quanti chilometri ho fatto a dicembre?", None),
    ("Le mele stanno a 2 euro al chilo, quanto spendo?", None), ("Leggimi viaggi dicembre.txt", None), ("Quanto mi danno a 0,42 euro a chilometro, contando 30 km in più?", None), ("Quanto costa? 50 euro a persona", None), ("Il biglietto costa 12 euro, quanto spendiamo?", None), (None, None), ("", None),
):
    r = T.tariffa(chiesto)
    ver(r == (atteso and (Decimal(atteso[0]), atteso[1])), f"«{str(chiesto)[-72:]}»: {atteso or 'niente'}", r)

# ---- il documento scritto da altre persone
KM = "Quanto devo farmi rimborsare? 0,42 euro a chilometro, solo per i viaggi di lavoro."
for testo, atteso, perche in (
    ("01/12 Latina cliente 48 km\n02/12 spesa 22 km\n04/12 Roma fiera 126 km", (73.08, 1, 0), "la data con la barra"), ("lun 1: Latina, 48 km\nmar 2: spesa, 22 km\ngio 4: Roma, 126 km", (73.08, 1, 0), "il giorno della settimana"),
    ("- Latina cliente: km 48\n- spesa: km 22\n- Roma fiera: km 126\nTotale: 196 km", (73.08, 1, 0), "«km 48», e il totale in fondo torna"), ("Latina cliente 48,5 km\nRoma fiera 1.126 km", (493.29, 0, 0), "i mezzi chilometri e le migliaia"),
    ("1) Latina cliente 48 chilometri\n2) spesa 22 chilometri\n3) Roma 126 chilometri", (73.08, 1, 0), "un elenco numerato, coi chilometri per esteso"), ("48 km Latina cliente\n22 km spesa\n126 km Roma fiera", (73.08, 1, 0), "i chilometri davanti"),
    ("Rimborso 0,42 euro a km\n\nLatina cliente 48 km\nspesa 22 km\nRoma fiera 126 km", (73.08, 1, 0), "con la tariffa scritta anche li'"), ("Latina cliente 48 km\nspesa 22 km\nRoma fiera 126 km a tratta\nGaeta 30 km\nFormia 12 km", (37.8, 1, 1), "«a tratta»: quella riga non si conta, e si dice"),
    ("Latina cliente 48 km\nspesa circa 22 km\nRoma fiera 126 km", (73.08, 1, 0), "«circa», ma quella riga non conta"), ("Latina 48 km, ritorno uguale\nRoma 126 km\nspesa 22 km\nGaeta 30 km", (65.52, 1, 1), "«ritorno uguale»"),
    ({"Download/viaggi.xlsx": "[Foglio: Dicembre]\nData | Dove | Perché | Km\n01/12/2026 | Latina | cliente | 48\n02/12/2026 | centro | spesa | 22\n04/12/2026 | Roma | fiera | 126.5\nTotale | (vuota) | (vuota) | 196.5"}, (73.29, 1, 0), "un foglio di Excel con la colonna Km"),
    ({"Download/viaggi.csv": "data;dove;km\n01/12;Latina cliente;48\n02/12;spesa;22\n04/12;Roma fiera;126"}, (73.08, 1, 0), "un CSV"), ("Trips\n\n1 december: Latina, client, 48 km\n2 december: holiday, 22 km\n4 december: Rome, fair, 126 km", (73.08, 1, 0), "in inglese"),
    ("Latina cliente 48 km\nspesa 22 km\nRoma fiera 126 km\nTotale: 190 km", None, "il totale scritto li' non torna: zitto"), ("Latina cliente 48 km\nRoma fiera 126 km\nNota: il 4 ho preso il treno", None, "una riga che cambia il conto e non si capisce"),
    ("Latina cliente 48 km\nRoma fiera 126 km\nnon conta il viaggio a Roma", None, "«non conta»"), ("Latina cliente 48 km, pedaggio 3,20\nRoma fiera 126 km, pedaggio 8,40", None, "anche i pedaggi: zitto"), ("Latina cliente 48 km", None, "una riga sola"),
    ("Km iniziali | Km finali\n1200 | 1248\n1300 | 1426", None, "il contachilometri"), ("Latina da 1200 km a 1248 km\nRoma da 1300 km a 1426 km", None, "il contachilometri, a parole"), ("La macchina ha 120.000 km e fa 18 km con un litro.\nTagliando ogni 20.000 km.", None, "un testo qualunque"),
    ({"a.txt": "Latina 48 km\nRoma 126 km", "b.txt": "Gaeta 30 km\nFormia 12 km"}, None, "due documenti: quale?"), ({"Download/viaggi.xlsx": "[Foglio: D]\nDove | Km | Pedaggi\nLatina | 48 | 3.2\nRoma | 126 | 8.4"}, None, "un foglio coi pedaggi"),
    ("x" * 5950 + "\nLatina 48 km\nRoma 126 km", None, "un documento tagliato"),
):
    r = conta(testo, KM)
    ver(r == atteso, perche, r)
ANNO = "3 nov - Latina cliente 50 km\n9 nov - spesa 10 km\n1 dic - Roma fiera 100 km\n4 dic - Gaeta cliente 30 km\n7 dic - palestra 5 km"
ver(conta(ANNO, "Quanto devo farmi rimborsare per i viaggi di dicembre? 0,42 euro a chilometro, solo quelli di lavoro") == (54.6, 1, 0), "solo quelli di dicembre: novembre lo toglie il codice", conta(ANNO, "Quanto devo farmi rimborsare per i viaggi di dicembre? 0,42 euro a chilometro, solo quelli di lavoro"))
ver(conta(ANNO, KM) == (75.6, 2, 0), "senza dire il mese, tutti", conta(ANNO, KM))
ver(conta("Bar Verdolini: 12 cassette\nBar Sport: 1 cassetta\nCasa mia: 2 cassette", "Quanto devo chiedere? Mi danno 3 euro a cassetta, casa mia non conta", ai(no=("casa mia",))) == (39, 1, 0), "tre euro a cassetta", conta("Bar Verdolini: 12 cassette\nBar Sport: 1 cassetta\nCasa mia: 2 cassette", "Quanto devo chiedere? Mi danno 3 euro a cassetta, casa mia non conta", ai(no=("casa mia",))))

# ---- l'AI che sbaglia, tace o risponde altro
gira = lambda n, r: "\n".join(x.replace("SI", "NO") if x.startswith("1 ") else x for x in r.splitlines())  # noqa: E731
for a, atteso, perche in (
    (ai(rovina=lambda n, r: gira(n, r) if n == 1 else r), (169.68, 3, 0), "una volta scarta «consegna campioni»: decidono le parole della riga"),
    (ai(no=(*MIE, "fondi"), rovina=lambda n, r: r if n == 1 else r.replace("4 NO", "4 SI")), (169.68, 3, 0), "quella vera: «Fondi dal cliente nuovo» no in un ordine e si' nell'altro"),
    (ai(no=(*MIE, "fondi")), (138.6, 3, 1), "«dal cliente nuovo» lo scarta tutte e due le volte: le parole dicono il contrario, e non e' chiara"), (ai(rovina=lambda n, r: "" if n == 1 else r), (169.68, 3, 0), "una volta non risponde"),
    (ai(rovina=lambda n, r: ""), None, "non risponde mai: zitto"), (ai(rovina=lambda n, r: "Contano i viaggi di lavoro, 404 km."), None, "risponde con una frase"), (ai(rovina=lambda n, r: "\n".join(r.splitlines()[:-1])), None, "ne salta una"),
    (ai(boh=("fondi",)), (138.6, 3, 1), "una riga non la capisce: non e' nel conto, e si dice"), (ai(rovina=lambda n, r: r.replace(" SI", ") SI").replace(" NO", ": NO.")), (169.68, 3, 0), "«1) SI», «2: NO.»"),
    (ai(rovina=lambda n, r: "\n".join(f"{x.split()[0]}. una riga, ricopiata -> {x.split()[1]}" for x in r.splitlines())), (169.68, 3, 0), "ricopia la riga e in fondo mette SI, come fa quella vera"),
):
    r = conta(VIAGGI, CHIESTO, a)
    ver(r == atteso, f"l'AI: {perche}", r)


async def cade(*_a):
    raise TimeoutError
ver(conta(VIAGGI, CHIESTO, (cade, [])) is None, "se la domanda cade, zitto")

# ---- mille elenchi a caso: mai una cifra sbagliata
dado, male, letti = random.Random(42), [], 0
for giro in range(600):
    lavoro, casa = ["cliente Verdolini", "riunione in sede", "consegna", "fiera", "sopralluogo"], ["spesa", "da mia madre", "palestra", "dentista"]
    rr = [(dado.random() < 0.65, dado.choice((3, 12, 22, 48, 126, 7.5, 1100))) for _ in range(dado.randint(2, 9))]
    quanto = dado.choice((0.42, 0.35, 0.3, 1, 0.25))
    forma = dado.choice(("{g} dic - {t}, {k} km", "{g}/12 {t}: {k} km", "{t} km {k}", "- {k} km, {t}", "{g} dicembre {t} ({k} km)", "{g} dic - {t}, {m} km all'andata e {m} al ritorno"))
    scritto = lambda x: f"{x:g}".replace(".", ",")  # noqa: E731
    testo = dado.choice(("", "Viaggi di dicembre\n\n")) + "\n".join(forma.format(g=n + 1, t=dado.choice(lavoro if si else casa), k=scritto(k), m=scritto(k / 2)) for n, (si, k) in enumerate(rr))
    r = conta(testo, f"Quanto mi devono? Mi danno {str(quanto).replace('.', ',')} euro a chilometro, solo per il lavoro")
    giusto = round(sum(k for si, k in rr if si) * quanto + 1e-9, 2)
    letti += r is not None
    if r and abs(r[0] - giusto) > 0.006:
        male.append((testo, quanto, r, giusto))
ver(not male, "seicento elenchi a caso: nessuna cifra sbagliata", male[:1])
ver(letti > 480, f"e ne legge {letti} su 600")

# ---- la risposta
for risposta, bene, perche in (
    ("Devi chiedere 169,68 €: 404 km di lavoro.", True, "la cifra giusta"), ("In tutto hai fatto 499 km (209,58 €), ma di lavoro sono 404: 169,68 €.", True, "con anche l'altra"), ("404 km × 0,42 = **169.68 €**", True, "col punto"),
    ("I km di lavoro sono 456. A 0,42 € al km fa 191,52 €.", False, "una cifra a mente"), ("Ho letto il file: ci sono otto viaggi.", False, "nessuna cifra"), ("I km di lavoro sono 367, quindi **154,14 €**.", False, "un viaggio contato a meta'"),
):
    ver((T.a_mente(s, risposta) == "") == bene, f"la risposta: {perche}", T.a_mente(s, risposta))
ver(T.dillo(s, "Devi chiedere 169,68 €, senza la spesa, tua madre e la palestra.") == "Devi chiedere 169,68 €, senza la spesa, tua madre e la palestra.", "quella giusta resta com'e'")
ver(T.dillo(s, "Devi chiedere 169,68 €.") == "Devi chiedere 169,68 €.\n\nNon ho contato: 2 dic, spesa al centro commerciale, 22 km; 6 dic, da mia madre, 58 km; 11 dic, palestra e poi farmacia, 15 km.",
    "se non dice che cosa ha lasciato fuori, si dice: l'ha scelto un'AI, e chi legge deve poterlo vedere", T.dillo(s, "Devi chiedere 169,68 €."))
r = conta("Latina, Verdi 48 km\nGaeta, Bianchi 30 km\nRoma, Neri 126 km\nFormia, Gialli 12 km", KM, ai(rovina=lambda n, r: gira(n, r) if n == 1 else r))
ver(r == (70.56, 0, 1), "una volta si' e una no, e le parole della riga non lo dicono: non e' chiara", r)
d = T.dillo(s, "Devi chiedere 191,52 €.")
ver("Ho rifatto il conto riga per riga: 48 + 126 + 74 + 92 + 64 = 404 km, per 0,42 fa 169,68 euro. Vale questa cifra.\n\nNon ho contato: 2 dic, spesa al centro commerciale, 22 km;" in d, "se resta sbagliata, in fondo c'e' il conto, e che cosa non si e' contato", d)
x = {"documenti_letti": {"Download/viaggi dicembre.txt": VIAGGI}}
asyncio.run(T.nota(x, CHIESTO, ai(boh=("fondi",))[0]))
d = T.dillo(x, "Devi chiedere 138,60 €.")
ver("Attenzione: non so se nel conto va anche «9 dic, Fondi dal cliente nuovo, 74 km»." in d and T.a_mente(x, "Sono 169,68 €, contando anche Fondi.") == "" and "Attenzione" not in T.dillo(x, "Sono 169,68 €, contando anche Fondi dal cliente nuovo."), "quella non chiara si dice, e la cifra con quella dentro va bene", d)
ver("whether" in (n := note_tradotte.nella_sua("You should ask for 138.60 euros, the sum of the work trips.\n\n" + d.split("\n\n")[-1], "").split("\n\n")[-1]) and "Attenzione" not in n, "e a chi scrive in inglese in inglese", n)
ver(T.a_mente({}, "191,52") == "" and T.dillo({}, "Ciao") == "Ciao" and T.dillo(s, None) is None, "senza conti, niente")

# ---- una richiesta intera, col file vero
D._dall_indice = lambda *_a, **_k: None


class _Corre:
    """La casa finta da' una risposta uguale a tutte le domande a parte: qui quella sulle righe ne ha una sua."""
    def __getattr__(self, nome):
        return getattr(asyncio, nome)

    def run(self, cosa):
        prima, mia = K.R._una_riga, ai()[0]

        async def riga(m, *a, **k):
            return await mia(m, 0) if "ELENCO:" in str(m[-1]["content"]) or T.conti._DIVERSO in str(m[-1]["content"]) else await prima(m, *a, **k)
        K.R._una_riga = riga
        return asyncio.run(cosa)


def richiesta(*mosse):
    pulita()
    (DOWN / "viaggi dicembre.txt").write_text(VIAGGI, encoding="utf-8")
    vera, K.asyncio = K.asyncio, _Corre()
    try:
        r, volte = jack(CHIESTO, *mosse)
    finally:
        K.asyncio = vera
    return r["reply"], "\n".join(str(m.get("content")) for v in volte[-1:] for m in v if isinstance(m, dict) and m.get("role") in ("tool", "user"))


LEGGE = [("pc_file_leggi", {"azione": "leggi", "cartella": "Download", "file": ["viaggi dicembre.txt"]})]
r, detto = richiesta(LEGGE, "I km di lavoro sono 456. A 0,42 € al km fa 191,52 €.", "Devi chiedere 169,68 €: sono 404 km di lavoro.")
ver("CONTO GIA' FATTO da Jack su «viaggi dicembre.txt»" in detto and "La cifra giusta nella risposta non c'e'" in detto and "169,68" in r and "191,52" not in r and "Ho rifatto" not in r, "la somma a mente non arriva all'utente", (r, detto[-1200:]))
SBAGLIA = "I km di lavoro sono 456. A 0,42 € al km fa 191,52 €."
r, detto = richiesta(LEGGE, SBAGLIA, SBAGLIA, SBAGLIA, SBAGLIA)
ver("404 km, per 0,42 fa 169,68 euro. Vale questa cifra." in r, "se insiste, in fondo c'e' quella giusta", r)
(DOWN / "viaggi dicembre.txt").unlink()

# ---- testi enormi e strani
async def _dice(x):
    return x


for testo in ("48 km " * 3000, "1 dic - a, 48 km\n" * 2000, "(" * 9000, "a " * 12000, "1 " * 12000, "0,42 euro a chilometro " * 900, "a|km|" * 4000, "-" * 9000, " " * 20000, "km" * 9000, "9" * 9000, "0,4 € a " * 3000, "mar 1 " * 4000, "€ 1 al " * 3000, "'" * 9000):
    t = time.process_time()
    for d in ({"a.txt": testo[:5899]}, {"a.xlsx": testo[:5899]}, {"a.csv": testo[:5899], "b.txt": VIAGGI}):
        conta(d, KM + " " + testo[:3000]), conta(d, KM), conta(VIAGGI, KM, (lambda m, g: _dice(testo), []))
    T.a_mente(s, testo), T.dillo(s, testo), T.tariffa(testo)
    ver(time.process_time() - t < 1.5, f"testo enorme «{testo[:14]!r}»", round(time.process_time() - t, 2))
fine()
