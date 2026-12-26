"""«Riempimi la colonna «Dovevano esserci»»: quanti pezzi per quanto costa l'uno, macchinetta per macchinetta. Il conto lo fa il codice (app/pezzi_per_prezzo.py, 26/12/2026). Niente AI, niente rete."""
import casa_finta as K  # noqa: I001 - per prima: vuota le chiavi
from casa_finta import DOC, DOWN, fine, jack, pulita, ver

import asyncio
import random
import time

import openpyxl

from app import dentro_i_documenti, estranei, fine_lavoro, note_tradotte, pc_strumenti as D, pezzi_per_prezzo as Z

GIRO = """GIRO DI DICEMBRE

Prezzi, dove non c'è scritto altro: caffè 0,50, tè 0,60, cioccolata 0,70, acqua 1,00, merendine 1,20

STAZIONE
caffè 140, cioccolata 20, acqua 36, merendine 15

MUNICIPIO
caffè 90, tè 10, acqua 22

OSPEDALE
caffè 210, tè 25, cioccolata 30, acqua 48, merendine 20

CARTIERA
caffè 160, tè 12, acqua 30
(dei caffè, 10 li ho fatti io per provarla e non li ha pagati nessuno)

TRIBUNALE
caffè 130, acqua 18, merendine 10
(qui il caffè costa 0,40)

MERCATO
caffè 75, cioccolata 14, acqua 26, merendine 25
"""
SOLDI = ("[Foglio: Dicembre]\nMacchinetta | Trovati | Dovevano esserci | Note\nCartiera | 112.2 | (vuota) | gettoniera nuova\nMercato | 113.3 | (vuota) | (vuota)\nMunicipio | 73 | (vuota) | (vuota)\n"
         "Ospedale | 203 | (vuota) | piano terra\nStazione | 138 | (vuota) | (vuota)\nTribunale | 82 | (vuota) | (vuota)\nTotale | (vuota) | (vuota) | (vuota)")
CHIESTO = ("Ho fatto il giro delle macchinette del caffè. In giro di dicembre.txt c'è quello che ha venduto ognuna, coi prezzi; in soldi.xlsx ci sono i soldi che ci ho trovato dentro. Stanno tutti e due nei Documenti, "
           "cartella Macchinette. Riempimi la colonna «Dovevano esserci», il resto del foglio non toccarlo, e alla fine dimmi quali macchinette non tornano.")
GIUSTI = {"Cartiera": 112.2, "Mercato": 103.3, "Municipio": 73, "Ospedale": 213, "Stazione": 138, "Tribunale": 82}
LISTINO = "caffè 1,20\ncornetto 1,50\nacqua 1,00\nspremuta d'arancia 3,50\n"


def ai(*risposte):
    """Un'AI finta: risponde in fila, e tiene quello che le si e' chiesto."""
    coda, chieste = list(risposte), []

    async def chiedi(m, gettoni):
        if Z._DIVERSO in str(m[-1]["content"]):   # «lo vuole in un altro modo?»: no, qui si guardano le altre domande
            return Z.tutte_no(m)
        chieste.append(m)
        return coda.pop(0) if len(coda) > 1 else coda[0] if coda else ""
    return chiedi, chieste


def conta(documenti, chiesto=CHIESTO, *risposte):
    """{gruppo: quanto fa}, {gruppo: la nota non chiara}. None = zitto."""
    s = {"documenti_letti": documenti if isinstance(documenti, dict) else {"Documenti/vendite.txt": documenti}}
    asyncio.run(Z.nota(s, chiesto, ai(*risposte)[0]))
    z = s.get("pezzi_per_prezzo")
    return (z["valori"], z["non_chiare"]) if z else None


# ---- il caso vero: sei macchinette, due con una nota che cambia il conto
s = {"documenti_letti": {"Documenti/Macchinette/giro di dicembre.txt": GIRO, "Documenti/Macchinette/soldi.xlsx": SOLDI}, "sul_pc": True}
chiedi, chieste = ai("TOGLI caffè 10")
detto = asyncio.run(Z.nota(s, CHIESTO, chiedi))
z = s["pezzi_per_prezzo"]
ver(z["valori"] == GIUSTI and not z["non_chiare"], "i sei conti giusti, coi nomi del foglio", z)
ver("- Mercato: 75 x 0,50 + 14 x 0,70 + 26 x 1,00 + 25 x 1,20 = 103,30" in detto and "- Cartiera: (160 - 10) x 0,50 + 12 x 0,60 + 30 x 1,00 = 112,20 (10 caffè non contati, come dice la nota)" in detto and "= 82,00 (caffè a 0,40, come dice la nota)" in detto,
    "gli addendi in vista, e che cosa si e' cambiato per le note", detto)
ver("- tutti insieme: 721,50" in detto, "e quanto fanno tutti insieme", detto)
ver(z["foglio"]["colonna"] == "Dovevano esserci" and z["foglio"]["chi"] == "Macchinetta" and s["da_fare_lei"] == [("pc_foglio", {"file": ["Documenti/Macchinette/soldi.xlsx"], "che": "compila", "righe": [
    {"Macchinetta": n, "Dovevano esserci": GIUSTI[n]} for n in ("Stazione", "Municipio", "Ospedale", "Cartiera", "Tribunale", "Mercato")], "solo_vuote": True})], "la chiamata intera, e se non la fa lei la fa l'app", s.get("da_fare_lei"))
ver(len(chieste) == 2 and all("CARTIERA" in m[1]["content"] and "OSPEDALE" not in m[1]["content"] and "STAZIONE" not in m[1]["content"] for m in chieste) and chieste[0] != chieste[1],
    "una domanda sola, due volte con l'ordine girato, e solo su quella macchinetta: il prezzo del Tribunale si legge a regole", chieste)
ver(asyncio.run(Z.nota(s, CHIESTO, chiedi)) == "" and len(chieste) == 2, "detto una volta sola, e non lo richiede")
s = {"documenti_letti": {"Documenti/Macchinette/giro di dicembre.txt": GIRO, "Documenti/Macchinette/soldi.xlsx": SOLDI}, "sul_pc": True}
detto = asyncio.run(Z.nota(s, CHIESTO, ai("")[0]))
z = s["pezzi_per_prezzo"]
ver("Cartiera" not in z["valori"] and "10 li ho fatti io" in z["non_chiare"]["Cartiera"] and len(z["valori"]) == 5 and "NON CALCOLATO: Cartiera" in detto and "Cartiera" not in str(s["da_fare_lei"]),
    "se nessuna AI risponde la Cartiera resta vuota e si dice perche': mai 117,20", detto)

# ---- le stesse cose scritte da altre persone
TAVOLI = {"Tavolo 1": 3.9, "Tavolo 2": 8.6}
for documenti, atteso, perche in (
    ("Prezzi: " + LISTINO.replace("\n", ", ").rstrip(", ") + "\n\nTavolo 1: 2 caffè, 1 cornetto\nTavolo 2: 3 caffè, 1 cornetto, 1 spremuta d'arancia", TAVOLI, "tutto su una riga, la quantita' prima del nome"),
    ("TAVOLO 1\n2 caffè\n1 cornetto\n\nTAVOLO 2\n3 caffè\n1 cornetto\n1 spremuta d'arancia\n\nLISTINO\n" + LISTINO, {k.upper(): v for k, v in TAVOLI.items()}, "il listino in fondo, una voce per riga"),
    ({"Documenti/consumazioni.txt": "Tavolo 1\n- caffè x2\n- cornetti x1\n\nTavolo 2\n- caffè x3\n- cornetti x1\n- spremute d'arancia x1", "Documenti/prezzi.txt": LISTINO}, TAVOLI, "il listino in un altro file, a elenco, al plurale"),
    ({"Documenti/consumazioni.xlsx": "[Foglio: Sabato]\nTavolo | Caffè | Cornetti | Spremuta d'arancia | Conto\nTavolo 1 | 2 | 1 | (vuota) | (vuota)\nTavolo 2 | 3 | 1 | 1 | (vuota)\nTotale | 5 | 2 | 1 | (vuota)",
      "Documenti/listino.xlsx": "[Foglio: Foglio1]\nProdotto | Prezzo\nCaffè | 1.2\nCornetto | 1.5\nSpremuta d'arancia | 3.5\nAcqua | 1"}, TAVOLI, "due tabelle di Excel, col totale in fondo"),
    ({"Documenti/consumazioni.csv": "tavolo;cosa;quanti\nTavolo 1;caffè;2\nTavolo 1;cornetto;1\nTavolo 2;caffè;3\nTavolo 2;cornetto;1\nTavolo 2;spremuta d'arancia;1", "Documenti/prezzi.txt": LISTINO}, TAVOLI, "un CSV, una riga per voce"),
    ({"Documenti/consumazioni.csv": "tavolo,cosa,quanti\nTavolo 1,caffè,2\nTavolo 1,cornetto,1\nTavolo 2,caffè,3\nTavolo 2,cornetto,1\nTavolo 2,spremuta d'arancia,1", "Documenti/prezzi.txt": LISTINO}, TAVOLI, "un CSV con le virgole"),
    ("Caffè: € 1,20\nCornetto: € 1,50\nSpremuta: € 3,50\n\nTavolo 1 - caffè 2, cornetto 1\nTavolo 2 - caffè 3, cornetto 1, spremuta 1", TAVOLI, "«€ 1,20», e il trattino dopo il tavolo"),
    ("caffè 1,20 l'uno, cornetto 1,50 l'uno, spremuta 3,50 l'una\n\nTavolo 1\n2 caffè e 1 cornetto\n\nTavolo 2\n3 caffè, 1 cornetto e 1 spremuta", TAVOLI, "«l'uno», e la «e» al posto della virgola"),
    ("Il caffè costa 1,20, il cornetto 1,50 e la spremuta 3 euro e la brioche 2 euro\n\nTavolo 1\n2 caffè e 1 cornetto\n\nTavolo 2\n3 caffè, 1 cornetto e 1 spremuta", {"Tavolo 1": 3.9, "Tavolo 2": 8.1}, "a parole"),
    ("Caffè 50 cent, tè 60 cent\n\nStazione: 140 caffè, 10 tè\nMunicipio: 90 caffè", {"Stazione": 76, "Municipio": 45}, "i centesimi"),
    ("maglia 18 euro, tuta 42 euro\n\nUnder 12: 14 maglie, 12 tute\nUnder 14: 16 maglie, 15 tute\nPrima squadra: 22 maglie, 20 tute", {"Under 12": 756, "Under 14": 918, "Prima squadra": 1236}, "le divise, coi prezzi tondi"),
    ("Gettoni di dicembre\nCosto: lavatrice 1,50 e asciugatrice 2\n\nScala A\nlavatrice 34\nasciugatrice 12\nScala B\nlavatrice 28\nasciugatrice 9\nScala C\nlavatrice 41\nasciugatrice 17", {"Scala A": 75, "Scala B": 60, "Scala C": 95.5}, "tutto attaccato, senza righe vuote"),
    ("Prezzi: volantino 0,10, manifesto 1,50\n\nBar Verdolini: volantini 1.200, manifesti 4\nEdicola: volantini 800, manifesti 10", {"Bar Verdolini": 126, "Edicola": 95}, "«1.200» volantini sono milleduecento"),
    ("Prices: coffee 0.50, tea 0.60, snacks 1.20\n\nSTATION\ncoffee 140, tea 20, snacks 15\n\nTOWN HALL\n90 coffees, 10 teas", {"STATION": 100, "TOWN HALL": 51}, "in inglese"),
    ("Prezzi: caffè 1,20, acqua 0,5 l 1,00, acqua 1,5 l 2,00\n\nTavolo 1: 2 caffè, 1 acqua 0,5 l\nTavolo 2: 1 acqua 1,5 l", {"Tavolo 1": 3.4, "Tavolo 2": 2}, "una voce col numero nel nome"),
    ("Prezzi: caffè espresso 1,20, cornetto alla crema 1,50\n\nTavolo 1: 2 caffè, 1 cornetto\nTavolo 2: 3 caffè", {"Tavolo 1": 3.9, "Tavolo 2": 3.6}, "«caffè», e nel listino di caffè ce n'è uno solo"),
    ("Prezzi: caffè 1,20, cornetto 1,50\n\nTavolo 1: 2 caffè, 1 cornetto, 1 caffè\nTavolo 2: 3 caffè", {"Tavolo 1": 5.1, "Tavolo 2": 3.6}, "la stessa voce due volte nello stesso tavolo"),
    ("Prezzi: caffè 1,20, cornetto 1,50\n\nTavolo 1: 2 caffè, 1 cornetto\nTavolo 2: 3 caffè, 2 cornetti\n\nTotale: 5 caffè, 3 cornetti", {"Tavolo 1": 3.9, "Tavolo 2": 6.6}, "il totale in fondo torna, e non e' un tavolo"),
    ("Prezzi: caffè 1,20, cornetto 1,50\r\n\r\nTavolo 1 (vicino alla porta)\r\n2 caffè\r\n1 cornetto\r\n\r\nTavolo 2\r\n3 caffè\r\n", {"Tavolo 1": 3.9, "Tavolo 2": 3.6}, "una nota che non parla di soldi ne' di quantita' non conta"),
    ("Consumazioni di sabato 12 dicembre 2026\n\nPrezzi: caffè 1,20, cornetto 1,50\n\nTavolo 1:\ncaffè (2)\ncornetto (1)\n\nTavolo 2:\ncaffè (3)", {"Tavolo 1": 3.9, "Tavolo 2": 3.6}, "la data nel titolo, e le quantita' fra parentesi"),
):
    r = conta(documenti, "Quanto deve pagare ognuno? Fammi i conti.")
    ver(r is not None and r == (atteso, {}), perche, r)

# ---- quello che non si capisce tutto: quel gruppo no, gli altri si'
BASE = "Prezzi: caffè 1,20, cornetto 1,50, acqua 1,00\n\nTavolo 1: 2 caffè, 1 cornetto\n\nTavolo 2: {}\n\nTavolo 3: 1 caffè, 1 acqua"
SOLO = {"Tavolo 1": 3.9, "Tavolo 3": 2.2}
for riga, risposte, atteso, perche in (
    ("3 caffè, 2 birre", (), None, "le birre nel listino non ci sono: il tavolo 2 non si dà per buono"),
    ("3 caffè macchiati, 1 acqua", (), None, "«macchiati» non e' nel listino"),
    ("2 cornetti, tre caffè", (), None, "un numero a parole"), ("3 caffè, 1 acqua, idem", (), None, "«idem»"), ("caffè 3, -1 acqua", (), None, "un numero negativo"),
    ("3 caffè, 1 acqua, 4,60", (), None, "un numero in piu', chissa' perche'"), ("3 caffè, 10-12 acque", (), None, "«10-12»"), ("3 caffè (uno l'ho bevuto io)", ("TOGLI caffè 1",), 2.4, "la nota toglie un caffe'"),
    ("3 caffè, 2 cornetti (1 cornetto offerto da me)", ("TOGLI cornetto 1",), 5.1, "un cornetto offerto"), ("3 caffè (qui il caffè costa 1,00)", (), 3, "il prezzo diverso si legge a regole, senza chiedere"),
    ("3 caffè (i caffè a 1 euro)", (), 3, "«a 1 euro»"), ("3 caffè (più 2 caffè presi dopo)", ("AGGIUNGI caffè 2",), 6, "pezzi da aggiungere"),
    ("3 caffè (offerti dalla casa)", ("NON CAMBIA",), None, "«non cambia», e la nota parla di offerti: non ci si crede"), ("3 caffè (2 li ho bevuti io)", ("NON CAMBIA",), None, "«non cambia», e il 2 non l'ha usato"),
    ("3 caffè (2 li ho bevuti io)", ("TOGLI caffè 2", "?", "?"), None, "due risposte diverse, e la terza dice «?»"), ("3 caffè (2 li ho bevuti io)", ("TOGLI caffè 2", "?", "TOGLI caffè 2"), 1.2, "due su tre dicono la stessa cosa"),
    ("3 caffè (2 li ho bevuti io)", ("TOGLI caffè 3",), None, "un numero che nella nota non c'e'"), ("3 caffè (4 li ho bevuti io)", ("TOGLI caffè 4",), None, "ne toglie piu' di quanti ce ne sono"),
    ("3 caffè, 2 cornetti (2 li ho presi io)", ("TOGLI caffè 2",), None, "quale dei due? La nota non lo dice, e l'AI tira a indovinare"), ("3 caffè (2 li ho bevuti io)", ("Direi di togliere 2 caffè: fanno 1,20.",), None, "non ha risposto con una riga"),
    ("3 caffè, 2 cornetti (2 caffè e 1 cornetto li ho presi io)", ("TOGLI caffè 2\nTOGLI cornetto 1",), 2.7, "una nota che dice due cose"), ("3 caffè, 2 cornetti (2 caffè e 1 cornetto li ho presi io)", ("TOGLI caffè 2",), None, "ne ha usata una sola"),
    ("3 caffè (metà prezzo)", ("?",), None, "«metà prezzo» non si fa"), ("3 caffè (qui il caffè costa 10,00)", (), None, "un prezzo otto volte tanto non e' un prezzo"), ("3 caffè (tavolo riservato)", (), 3.6, "una nota che non c'entra: niente domande"),
    ("3 caffè (chiamato il tecnico il 12)", ("NON CAMBIA",), 3.6, "una data, e l'AI dice che non cambia niente"),
):
    r = conta(BASE.format(riga), "Quanto deve pagare ogni tavolo?", *risposte)
    ver(r is not None and r[0] == {**SOLO, **({"Tavolo 2": atteso} if atteso is not None else {})} and bool(r[1]) == (atteso is None), f"{riga}: {perche}", r)

# ---- deve tacere del tutto
VENDUTI = "\n\nTavolo 1: 2 caffè, 1 cornetto\nTavolo 2: 3 caffè"
for documenti, perche in (
    ("Prezzi: caffè 1,20, cornetto 1,50\nSconto 10% sopra i 5 euro" + VENDUTI, "uno sconto"), ("Prezzi (IVA esclusa): caffè 1,20, cornetto 1,50" + VENDUTI, "l'IVA"),
    ("Prezzi: caffè 1,20, cornetto 1,50\nDa 10 pezzi in su: caffè 1,00" + VENDUTI, "gli scaglioni"), ("Prezzi: mele 1,20 al kg, pere 1,50 al kg\n\nRossi: 2 mele, 1 pere\nBianchi: 3 mele", "i prezzi al chilo"),
    ("Prezzi: caffè 1,20, cornetto 1,50\nIl caffè da gennaio 1,30" + VENDUTI, "due prezzi per la stessa voce"), ("Prezzi: caffè 1,20, cornetto 1,50\n\nTavolo 1: 2 caffè\nTavolo 2: 3 caffè\nTavolo 1: 1 cornetto", "due gruppi con lo stesso nome"),
    ("Prezzi: caffè 1,20, cornetto 1,50\n\nTavolo 1\n2 caffè\n\n3 caffè\n\nTavolo 2\n1 cornetto", "delle quantita' che non si sa di chi sono"), ("Prezzi: caffè 1,20, cornetto 1,50" + VENDUTI + "\n\nTotale: 6 caffè, 1 cornetto", "il totale in fondo non torna: qualcosa non si e' letto bene"),
    ("Prezzi: caffè 1,20, cornetto 1,50" + VENDUTI + "\n\nTutti i caffè di sabato erano offerti", "una riga che vale per tutti"), ("Preventivo A\nporta 450,00, montaggio 80,00\n\nPreventivo B\nporta 420,00, montaggio 120,00", "due preventivi"),
    ({"a.txt": "Bar Uno\ncaffè 1,20, cornetto 1,50", "b.txt": "Bar Due\ncaffè 1,10, cornetto 1,40", "c.txt": "Tavolo 1: 2 caffè, 1 cornetto\nTavolo 2: 3 caffè"}, "due listini a confronto"),
    ({"novembre.txt": "caffè 1,20, cornetto 1,50\n\nTavolo 1: 2 caffè\nTavolo 2: 3 caffè", "dicembre.txt": "Tavolo 1: 5 caffè\nTavolo 2: 1 caffè"}, "le quantita' in due documenti: quale vale?"),
    ("Prezzi: caffè 1,20, cornetto 1,50\n\nRossi\nCaffè 2\nBirre 3\nCornetti 1\nVerdi\nCaffè 1\nBirre 2\nCornetti 2", "«Birre 3» in mezzo agli altri sembrerebbe un titolo"),
    ("Prezzi: caffè 1,20, cornetto 1,50\n\nTavolo 5\nCaffè 2\nBirre 3\nCornetti 1\nTavolo 6\nCaffè 1\nBirre 2\nCornetti 2", "e pure coi tavoli numerati"), ("Tariffa: 12 euro all'ora\n\nRossi: lunedì 3 ore, martedì 4 ore\nBianchi: lunedì 5 ore", "le ore"),
    ("Prezzi: caffè 1,20, cornetto 1,50" + VENDUTI + "\nTavolo 3: 3 caffè 2 cornetti 1", "di chi e' il 2?"), ("Tavolo 1: 2 caffè, 1 cornetto\nTavolo 2: 3 caffè", "senza un listino"), ("Prezzi: caffè 1,20, cornetto 1,50\n\nTavolo 1: 2 caffè, 1 cornetto", "un tavolo solo"),
    ({"consumazioni.xlsx": "[Foglio: S]\nTavolo | Caffè | Cornetti | Acconto | Conto\nTavolo 1 | 2 | 1 | 2 | (vuota)\nTavolo 2 | 3 | 1 | 5 | (vuota)\nTavolo 3 | 1 | 1 | 1 | (vuota)", "listino.txt": "caffè 1,20\ncornetto 1,50"}, "un acconto in un'altra colonna"),
    ("Caro Marco,\nti scrivo per i 3 caffè da 1,20 e i 2 cornetti da 1,50 di ieri.\nCiao", "una lettera"), ("x" * 5950 + "\nPrezzi: caffè 1,20, cornetto 1,50" + VENDUTI, "un documento tagliato"),
):
    r = conta(documenti, "Quanto deve pagare ogni tavolo?", "TOGLI caffè 1")
    ver(r is None, f"zitto: {perche}", r)
ver(asyncio.run(Z.nota({"documenti_letti": {"a.txt": BASE.format("3 caffè")}, "letti_a_meta": {"a.txt"}}, "Quanto deve pagare ogni tavolo?", ai("")[0])) == "", "zitto: letto a meta'")

# ---- quando serve, dalle parole dell'utente
for chiesto, si in (
    (CHIESTO, True), ("Compila la colonna Conto con quello che deve pagare ogni tavolo", True), ("in divise.xlsx riempi la colonna «Da incassare»", True), ("Fammi i conti dei tavoli di ieri sera", True), ("Quanto doveva fare ogni macchinetta?", True),
    ("Dimmi quanto mi devono le squadre", True), ("Riempi la colonna Totale coi soldi di ogni scala", True), ("How much does each table owe?", True), ("Quanti soldi fanno i gettoni di ogni scala?", True), ("Metti gli importi nella colonna «Importo»", True),
    ("Riempi la colonna Totale di giro.xlsx", False), ("Riempi la colonna «Pezzi venduti»", False), ("Quanti caffè ho venduto in tutto?", False), ("Riempi la colonna «Differenza»", False), ("Riempi la colonna «Note»", False), ("Leggimi giro di dicembre.txt", False),
    ("Quanto deve pagare ogni tavolo con lo sconto del 10%?", False), ("Quanto deve pagare ogni tavolo, se il caffè adesso costa 1,30?", False), ("Riempi la colonna Conto, IVA compresa", False), ("", False), (None, False),
):
    ver(Z.vuole(chiesto) == si, f"«{str(chiesto)[-70:]}»: {'serve' if si else 'non serve'}", Z.vuole(chiesto))
for chiesto in ("Quanto deve pagare ogni tavolo, senza contare i cornetti?", "Quanto devono pagare i tavoli? Solo il tavolo 1", "Quanto deve pagare ogni tavolo? Il tavolo 2 però ha preso 2 caffè in meno"):
    ver(conta(BASE.format("3 caffè"), chiesto) is None, f"un'eccezione detta da lui: «{chiesto[-45:]}»", conta(BASE.format("3 caffè"), chiesto))
TAV = {"Documenti/consumazioni.txt": "Prezzi: caffè 1,20, cornetto 1,50\n\nTavolo 1: 2 caffè, 1 cornetto\nTavolo 2: 3 caffè\nTavolo 3: 1 cornetto", "Documenti/tavoli.xlsx": "[Foglio: Sabato]\nTavolo | Coperti | Conto\n1 | 2 | (vuota)\n2 | 3 | (vuota)\n3 | 1 | (vuota)\n4 | 2 | (vuota)"}
s = {"documenti_letti": dict(TAV)}
detto = asyncio.run(Z.nota(s, "Compila la colonna Conto con quello che deve pagare ogni tavolo", ai("")[0]))
ver(s["pezzi_per_prezzo"]["valori"] == {"1": 3.9, "2": 3.6, "3": 1.5} and '{"Tavolo": "1", "Conto": 3.9}' in detto and "Nel foglio c'e' anche 4, che nel documento non c'e'" in detto, "«Tavolo 1» nel testo, e nel foglio, sotto a «Tavolo», solo 1; e quello che manca si dice", detto)
s = {"documenti_letti": dict(TAV)}
asyncio.run(Z.nota(s, "Compila la colonna Coperti di tavoli.xlsx", ai("")[0]))
ver(not s.get("pezzi_per_prezzo"), "un'altra colonna: zitto", s)

# ---- mille documenti a caso, scritti in tanti modi: mai un numero sbagliato
VOCI = {"caffè": "caffè", "tè": "tè", "cornetto": "cornetti", "acqua": "acque", "succo": "succhi", "brioche": "brioche", "panino": "panini", "birra": "birre", "arancia": "arance", "focaccia": "focacce"}
POSTI = ["Stazione", "Municipio", "Ospedale", "Mercato", "Via Roma", "Bar Verdolini", "Palestra", "Scuola media", "Ufficio 2", "Ufficio 5", "Tavolo 1", "Tavolo 12", "Piscina", "Biblioteca"]
dado, letti, sbagliati, zitti = random.Random(26), 0, [], 0
for giro in range(1000):
    voci = dado.sample(sorted(VOCI), dado.randint(2, 6))
    prezzi = {v: dado.choice((50, 60, 70, 100, 120, 150, 180, 250, 320, 45)) for v in voci}
    posti = dado.sample(POSTI, dado.randint(2, 6))
    venduto = {p: {v: dado.choice((1, 2, 3, 7, 12, 40, 160, 1200)) for v in dado.sample(voci, dado.randint(1, len(voci)))} for p in posti}
    giusto = {p: sum(q * prezzi[v] for v, q in x.items()) for p, x in venduto.items()}
    euro = lambda c: dado.choice((f"{c / 100:.2f}".replace(".", ","), f"{c / 100:.2f}".replace(".", ",") + " €", f"€ {c / 100:.2f}".replace(".", ",")))  # noqa: E731, B023
    una = dado.choice((lambda v, q: f"{v if q == 1 else VOCI[v]} {q}", lambda v, q: f"{q} {v if q == 1 else VOCI[v]}", lambda v, q: f"{v} x{q}", lambda v, q: f"{v}: {q}", lambda v, q: f"n. {q} {VOCI[v]}"))
    testa = dado.choice(("Prezzi: " + ", ".join(f"{v} {euro(c)}" for v, c in prezzi.items()), "LISTINO\n" + "\n".join(f"{v} {euro(c)}" for v, c in prezzi.items()), "\n".join(f"- {v}: {euro(c)}" for v, c in prezzi.items())))
    corpo = dado.choice(("\n\n".join(f"{p}\n" + dado.choice((", ", "\n", "; ")).join(una(v, q) for v, q in x.items()) for p, x in venduto.items()), "\n".join(f"{p}: " + ", ".join(una(v, q) for v, q in x.items()) for p, x in venduto.items()),
                         "\n\n".join(f"{p.upper()}:\n" + "\n".join("- " + una(v, q) for v, q in x.items()) for p, x in venduto.items())))
    sporco = dado.random() < 0.35
    if sporco:   # una cosa che non si capisce, in un posto a caso
        chi = dado.choice(posti)
        nota = dado.choice((" (2 non pagati)", ", 3 bibite", ", idem", " circa", ", 12,50", " (metà offerti)"))
        righe = corpo.split("\n")
        n = next(i for i, r in enumerate(righe) if r.lower().rstrip(":") == chi.lower() or r.lower().startswith(chi.lower() + ":"))
        n = n if ":" in righe[n] and not righe[n].endswith(":") else n + 1
        righe[n] += nota
        corpo = "\n".join(righe)
    testo = dado.choice((f"{testa}\n\n{corpo}", f"{corpo}\n\n{testa}", f"Giro di dicembre 2026\n\n{testa}\n\n{corpo}"))
    r = conta(testo, "Quanto doveva incassare ognuno?", "TOGLI caffè 2")
    if r is None:
        zitti += 1
        continue
    letti += 1
    per_nome = {p.lower(): c for p, c in giusto.items()}
    if sporco:   # quel posto non si calcola; solo «2 non pagati», e li' c'e' il caffe' e nient'altro, si sa che cosa togliere
        per_nome[chi.lower()] = giusto[chi] - 2 * prezzi["caffè"] if nota == " (2 non pagati)" and list(venduto[chi]) == ["caffè"] and venduto[chi]["caffè"] >= 2 else -1
    for p, v in r[0].items():
        if round(v * 100) != per_nome.get(p.lower(), -1):
            sbagliati.append((testo, p, v, per_nome.get(p.lower())))
ver(not sbagliati, "mille documenti a caso: nessun numero sbagliato", sbagliati[:1])
ver(letti > 850, f"e ne legge {letti} su 1000", zitti)

# ---- la guardia: prima che il numero arrivi nel foglio
def pronto():
    x = {"documenti_letti": {"Documenti/Macchinette/giro di dicembre.txt": GIRO, "Documenti/Macchinette/soldi.xlsx": SOLDI}, "sul_pc": True, "chiesto": CHIESTO, "user_message": CHIESTO}
    asyncio.run(Z.nota(x, CHIESTO, ai("TOGLI caffè 10")[0]))
    return x


A_MENTE = {"Cartiera": "112.20", "Mercato": "113.30", "Municipio": "73.00", "Ospedale": "203.10", "Stazione": "138.00", "Tribunale": "82.40"}
riga = lambda v: [{"Macchinetta": n, "Dovevano esserci": x} for n, x in v.items()]  # noqa: E731
FILE = {"file": ["Documenti/Macchinette/soldi.xlsx"], "azione": "foglio", "che": "compila"}
s = pronto()
no = Z.sbagliati(s, {**FILE, "righe": riga(A_MENTE)})
ver(no.startswith("NON SCRITTO: per Mercato il conto fa 103,30, non 113.30 (75 x 0,50 + 14 x 0,70 + 26 x 1,00 + 25 x 1,20)") and "per Ospedale il conto fa 213,00, non 203.10" in no and "per Tribunale" in no and "Cartiera il conto" not in no
    and '{"Macchinetta": "Mercato", "Dovevano esserci": 103.3}' in no, "i numeri fatti a mente nella prova vera non entrano nel foglio", no)
ver(Z.sbagliati(s, {**FILE, "righe": riga(A_MENTE)}) == "", "la stessa identica la seconda volta passa: poi si rilegge")
for a, perche in (({**FILE, "righe": riga(GIUSTI)}, "i numeri giusti"), ({**FILE, "righe": riga({n: f"{v:.2f}".replace(".", ",") + " €" for n, v in GIUSTI.items()})}, "scritti con la virgola e l'euro"),
                  ({**FILE, "righe": riga({"Mercato": "=75*0.5+14*0.7+26*1+25*1.2", "Cartiera": "=(160-10)*0,5+12*0,6+30*1"})}, "con una formula che fa lo stesso"), ({**FILE, "righe": [{"Macchinetta": "Mercato", "Note": "ricontato"}]}, "un'altra colonna"),
                  ({**FILE, "file": ["Documenti/altro.xlsx"], "righe": riga(A_MENTE)}, "un altro foglio"), ({**FILE, "che": "scrivi", "quale": "Mercato", "colonna": "Dovevano esserci", "valore": "103,30"}, "una casella giusta"),
                  ({**FILE, "che": "guarda"}, "guardarlo"), ({**FILE, "righe": None}, "senza righe"), ({**FILE, "righe": ["x", 3]}, "righe che non sono righe")):
    ver(Z.sbagliati(pronto(), a) == "", f"passa: {perche}", Z.sbagliati(pronto(), a))
for a, perche in (({**FILE, "che": "scrivi", "quale": "Mercato", "colonna": "Dovevano esserci", "valore": "113,30"}, "una casella sola, sbagliata"), ({**FILE, "righe": riga(dict.fromkeys(GIUSTI, ""))}, "tutte le righe coi valori vuoti"),
                  ({**FILE, "righe": [{"Macchinetta": n} for n in GIUSTI]}, "tutte le righe coi soli nomi"), ({**FILE, "righe": riga({"Mercato": "=75*0.5+14*0.7+26*1+35*1.2"})}, "una formula col numero sbagliato"),
                  ({"file": ["Documenti/Macchinette/soldi.xlsx"], "azione": "cambia_testo", "cerca": "Mercato", "testo": "Mercato | 113.3 | 103.3\nMunicipio"}, "la tabella incollata dentro a una casella")):
    no = Z.sbagliati(x := pronto(), a)
    ver(no.startswith("NON ") and '{"Macchinetta": "Mercato", "Dovevano esserci": 103.3}' in no and len(x["da_fare_lei"]) == 1, f"si ferma: {perche}", no)
x = {"documenti_letti": {"Documenti/Macchinette/giro di dicembre.txt": GIRO, "Documenti/Macchinette/soldi.xlsx": SOLDI}}
asyncio.run(Z.nota(x, CHIESTO, ai("?")[0]))
no = Z.sbagliati(x, {**FILE, "righe": riga({"Cartiera": "117,20", "Mercato": 103.3})})
ver(no.startswith("NON SCRITTO: per Cartiera non e' chiaro «dei caffè, 10 li ho fatti io") and "quella casella si lascia vuota" in no and '"Cartiera"' not in no, "nella casella che non si e' calcolata un numero a mente non ci va", no)
ver(Z.sbagliati({}, {**FILE, "righe": riga(A_MENTE)}) == "", "senza conti, zitta")

# ---- prima di rispondere
VERA = "Ho riempito la colonna. Non tornano due macchinette: Ospedale (203 trovati, 213 previsti, mancano 10 euro) e Mercato (113,30 trovati, 103,30 previsti, 10 in più). Alla Cartiera non ho contato i 10 caffè fatti da te, e al Tribunale il caffè è a 0,40."
s = pronto()
Z.riletto(s, "«soldi.xlsx»\n" + SOLDI.replace("(vuota) | gettoniera", "112.2 | gettoniera").replace("Mercato | 113.3 | (vuota)", "Mercato | 113.3 | 103.3").replace("Municipio | 73 | (vuota)", "Municipio | 73 | 73").replace("Ospedale | 203 | (vuota)", "Ospedale | 203 | 213")
          .replace("Stazione | 138 | (vuota)", "Stazione | 138 | 138").replace("Tribunale | 82 | (vuota)", "Tribunale | 82 | 82"))
ver(Z._da_mettere(s["pezzi_per_prezzo"]) == ([], []) and not s.get("da_fare_lei"), "il foglio riletto e' a posto: non c'e' piu' niente da fare", s.get("da_fare_lei"))
for risposta, bene, perche in (
    (VERA, True, "la risposta giusta"), ("| Macchinetta | Trovati | Dovevano |\n|---|---|---|\n| Mercato | 113,30 | 103,30 |\n| Ospedale | 203,00 | 213,00 |", True, "la tabella giusta"), ("Al Mercato ci sono 10 euro in più.", True, "la differenza"),
    ("Tutto a posto, la colonna è riempita.", True, "senza numeri"), ("Stazione: 140 caffè a 0,50, 70 euro.", True, "un addendo"), ("Mercato: dovevano esserci 113,30 €, tutto torna.", False, "il numero dei soldi trovati al posto del conto"),
    ("Mercato: 113,30 trovati e 113,40 previsti.", False, "un numero a mente"), ("- Ospedale: 203,10 €\n- Mercato: 103,30 €", False, "uno solo sbagliato"), ("| Tribunale | 82,00 | 82,40 |", True, "nella riga c'e' anche quello giusto"), ("| Tribunale | 82,40 |", False, "nella tabella c'e' solo quello sbagliato"),
):
    ver((Z.a_mente(s, CHIESTO, risposta) == "") == bene, f"la risposta: {perche}", Z.a_mente(s, CHIESTO, risposta))
ver(Z.dillo(s, VERA) == VERA, "e quella giusta resta com'e'", Z.dillo(s, VERA))
d = Z.dillo(s, "Fatto, la colonna è riempita.\n\n- Mercato: 113,40 €")
ver("Ho rifatto i conti con le quantità e i prezzi scritti lì: Mercato, 75 x 0,50 + 14 x 0,70 + 26 x 1,00 + 25 x 1,20 = 103,30. Valgono questi numeri." in d and "Nei conti ho seguito le note scritte lì: Cartiera, 10 caffè non contati; Tribunale, caffè a 0,40." in d,
    "se il numero resta sbagliato in fondo c'e' quello giusto, e le note di cui si e' tenuto conto", d)
Z.riletto(x, "«soldi.xlsx»\n" + SOLDI.replace("112.2 | (vuota)", "112.2 | 117.2"))
ver("Attenzione: controlla il numero di «Cartiera», perché non mi è chiaro «dei caffè, 10 li ho fatti io" in Z.dillo(x, "Fatto, ho riempito la colonna."), "se ce l'ha scritto lo stesso, si dice di controllarlo", Z.dillo(x, "Fatto, ho riempito la colonna."))
Z.riletto(x, "«soldi.xlsx»\n" + SOLDI)
d = Z.dillo(x, "Fatto, ho riempito la colonna.")
ver("Attenzione: non ho calcolato «Cartiera», perché non mi è chiaro «dei caffè, 10 li ho fatti io per provarla e non li ha pagati nessuno»." in d, "la nota che non e' chiara si dice", d)
ver(note_tradotte.nella_sua("I filled in the column for you, the numbers are in the sheet.\n\n" + d.split("\n\n")[-1], "").endswith("because I'm not sure about “dei caffè, 10 li ho fatti io per provarla e non li ha pagati nessuno”."), "e a chi scrive in inglese in inglese",
    note_tradotte.nella_sua("I filled in the column for you, the numbers are in the sheet.\n\n" + d.split("\n\n")[-1], ""))
s = pronto()
Z.riletto(s, "«soldi.xlsx»\n" + SOLDI.replace("Mercato | 113.3 | (vuota)", "Mercato | 113.3 | 113.3"))
ver("solo_vuote" not in s["manca_di_sicuro"][0][1] and "per Mercato c'e' 113.3, e il conto fa 103,30" in Z.a_mente(s, CHIESTO, VERA) and "manca ancora Cartiera" in Z.a_mente(s, CHIESTO, VERA), "nel foglio e' rimasto un numero sbagliato: si rimette, anche se la casella e' piena", Z.a_mente(s, CHIESTO, VERA))
ver(Z.dillo({}, "Ciao") == "Ciao" and Z.a_mente({}, CHIESTO, "Mercato 113,40") == "" and Z.dillo(s, None) is None, "senza conti, niente")

# ---- una richiesta intera, col foglio vero
D._dall_indice = lambda *_a, **_k: None
CARTELLA = DOC / "Macchinette"


def prepara():
    pulita()
    CARTELLA.mkdir(exist_ok=True)
    (CARTELLA / "giro di dicembre.txt").write_text(GIRO, encoding="utf-8")
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Dicembre"
    f.append(["Macchinetta", "Trovati", "Dovevano esserci", "Note"])
    for n, t, nota in (("Cartiera", 112.2, "gettoniera nuova"), ("Mercato", 113.3, None), ("Municipio", 73, None), ("Ospedale", 203, "piano terra"), ("Stazione", 138, None), ("Tribunale", 82, None)):
        f.append([n, t, None, nota])
    f.append(["Totale", "=SUM(B2:B7)", "=SUM(C2:C7)"])
    for r in f.iter_rows(min_row=2, min_col=2, max_col=3):
        for c in r:
            c.number_format = '#,##0.00 "€"'
    w.save(CARTELLA / "soldi.xlsx")


def colonna():
    return {r[0]: r[2] for r in openpyxl.load_workbook(CARTELLA / "soldi.xlsx").active.iter_rows(min_row=2, max_row=7, values_only=True)}


class _Corre:
    """La casa finta mette da se' una risposta uguale per tutte le domande a parte: qui la domanda sulla nota ne ha una sua."""
    def __init__(self, nota):
        self.nota = nota

    def __getattr__(self, nome):
        return getattr(asyncio, nome)

    def run(self, cosa):
        prima = K.R._una_riga

        async def riga_sola(m, *a, **k):
            return Z.tutte_no(m) if Z._DIVERSO in str(m[-1]["content"]) else self.nota if "NOTA:" in str(m[-1]["content"]) and "POSTO:" in str(m[-1]["content"]) else await prima(m, *a, **k)
        K.R._una_riga = riga_sola
        return asyncio.run(cosa)


def richiesta(nota, *mosse):
    prepara()
    vera, K.asyncio = K.asyncio, _Corre(nota)
    try:
        r, volte = jack(CHIESTO, *mosse)
    finally:
        K.asyncio = vera
    return r["reply"], "\n".join(str(m.get("content")) for v in volte[-1:] for m in v if isinstance(m, dict) and m.get("role") in ("tool", "user"))


LEGGE = [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Macchinette", "file": ["giro di dicembre.txt", "soldi.xlsx"]})]
F_ = "Documenti/Macchinette/soldi.xlsx"
SBAGLIA = [("pc_foglio", {"file": F_, "che": "compila", "righe": riga(A_MENTE), "solo_vuote": True})]
r, detto = richiesta("TOGLI caffè 10", LEGGE, SBAGLIA, VERA)
ver("CONTI GIA' FATTI da Jack su «giro di dicembre.txt»" in detto and "NON SCRITTO: per Mercato il conto fa 103,30, non 113.30" in detto and colonna() == GIUSTI, "i numeri a mente non entrano, e nel foglio ci finiscono quelli giusti", (colonna(), detto[-1500:]))
ver("Ho rifatto i conti" not in r and "Non tornano due macchinette" in r, "la risposta giusta resta com'e'", r)
r, detto = richiesta("TOGLI caffè 10", LEGGE, [("pc_foglio", {"file": F_, "che": "compila", "righe": riga(dict.fromkeys(GIUSTI, "")), "solo_vuote": True})], VERA)
ver(colonna() == GIUSTI, "la chiamata coi valori vuoti, che nella prova vera contava come fatta: la colonna si riempie lo stesso", (colonna(), detto[-900:]))
r, detto = richiesta("TOGLI caffè 10", LEGGE, SBAGLIA, SBAGLIA, VERA)
ver(colonna() == GIUSTI, "insiste coi numeri a mente: si rilegge il foglio e l'app li rimette giusti", (colonna(), detto[-900:]))
r, detto = richiesta("TOGLI caffè 10", LEGGE, "Ho riempito la colonna. Non torna solo l'Ospedale: 203 trovati e 203,10 previsti.", "Ho riempito la colonna. Non torna solo l'Ospedale: 203 trovati e 203,10 previsti.")
ver(colonna() == GIUSTI and "Ospedale, 210 x 0,50 + 25 x 0,60 + 30 x 0,70 + 48 x 1,00 + 20 x 1,20 = 213,00" in r and "10 caffè non contati" in r, "dice di averlo fatto e non l'ha fatto: lo fa l'app, e il conto giusto si mette in fondo", (colonna(), r))
r, detto = richiesta("?", LEGGE, [("pc_foglio", {"file": F_, "che": "compila", "righe": riga({n: v for n, v in GIUSTI.items() if n != "Cartiera"})})], "Ho riempito la colonna, non tornano Ospedale e Mercato. Al Tribunale il caffè è a 0,40.")
ver(colonna() == {**GIUSTI, "Cartiera": None} and "Attenzione: non ho calcolato «Cartiera»" in r, "la nota non chiara: quella casella resta vuota e si dice", (colonna(), r))
r, detto = richiesta("TOGLI caffè 10", [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Macchinette", "file": ["giro di dicembre.txt"]})], [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Macchinette", "file": ["soldi.xlsx"]})], VERA, VERA)
ver(colonna() == GIUSTI, "letti uno per volta, e poi racconta senza aver scritto: li scrive l'app", (colonna(), detto[-900:]))
r, detto = richiesta("TOGLI caffè 10", [("pc_foglio", {"file": F_, "che": "guarda"})], [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Macchinette", "file": ["giro di dicembre.txt"]})], VERA, VERA)
ver(colonna() == GIUSTI, "il foglio l'ha solo guardato: lo legge l'app, e poi lo riempie", (colonna(), detto[-900:]))
# l'altra volta dal vero: la tabella incollata a pezzi dentro alle caselle, e il foglio rovinato
incolla = lambda cerca, testo: [("pc_file_cambia", {"azione": "cambia_testo", "file": "soldi.xlsx", "cartella": "Documenti/Macchinette", "cerca": cerca, "testo": testo})]  # noqa: E731
prepara()
COM_ERA = [[c.value for c in r] for r in openpyxl.load_workbook(CARTELLA / "soldi.xlsx").active.iter_rows()]
r, detto = richiesta("TOGLI caffè 10", [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Macchinette", "file": "giro di dicembre.txt"})], [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Macchinette", "file": "soldi.xlsx"})],
                     incolla("Trovati", "Trovati | Dovevano esserci | Note\nMacchinetta | Trovati | Dovevano esserci | Note"), incolla("Mercato", "Mercato | 113.3 | 103.30"), incolla("Mercato", "Mercato | 113.3 | 103.30"),
                     incolla("gettoniera nuova", "138.00 | gettoniera nuova"), VERA)
ADESSO = [[c.value for c in r] for r in openpyxl.load_workbook(CARTELLA / "soldi.xlsx").active.iter_rows()]
ver(colonna() == GIUSTI and [[v for n, v in enumerate(r) if n != 2] for r in ADESSO] == [[v for n, v in enumerate(r) if n != 2] for r in COM_ERA] and detto.count("non si riempie cambiando il testo di una casella") + detto.count("finirebbe tutto dentro a una casella sola") >= 2,
    "la tabella non si incolla dentro alle caselle, nemmeno se insiste: il resto del foglio e' com'era, e la colonna e' giusta", (ADESSO, detto[-900:]))
(CARTELLA / "giro di dicembre.txt").unlink(), (CARTELLA / "soldi.xlsx").unlink()

# ---- testi enormi e strani: mai lenta
for testo in ("caffè 0,50, " * 3000, "Tavolo 1: 2 caffè, " * 2000, "(" * 9000, ")" * 9000, "a " * 12000, "1 " * 12000, "caffè 1,20\n" * 2000, "a|b|" * 4000, "€" * 9000, "caffè " * 5000 + "1", "-" * 9000, " " * 20000, "x: " * 6000, "0,5 l " * 4000, "'" * 9000,
              "Prezzi: caffè 1,20, tè 1,00\n\n" + "\n".join(f"Posto {i}: {i} caffè (nota {i})" for i in range(400)), "\n".join(f"voce {chr(97 + i % 26)}{chr(97 + i // 26)} {i % 9 + 1},50" for i in range(300)) + "\n\nA: 1 voce aa\nB: 2 voce ba"):
    t = time.process_time()
    for d in ({"a.txt": testo[:5899]}, {"a.xlsx": testo[:5899], "b.txt": GIRO}, {"a.csv": testo[:5899]}):
        x = {"documenti_letti": d}
        asyncio.run(Z.nota(x, "Quanto deve pagare ogni tavolo? " + testo[:3000], ai("TOGLI caffè 1")[0]))
        asyncio.run(Z.nota(x, "Quanto deve pagare ogni tavolo?", ai(testo[:3000])[0]))
    y = pronto()
    Z.a_mente(y, CHIESTO, testo), Z.dillo(y, testo), Z.sbagliati(y, {**FILE, "righe": riga({"Mercato": testo, testo[:50]: testo})}), Z.riletto(y, testo), Z._la_colonna("colonna " + testo[:3000])
    ver(time.process_time() - t < 1.5, f"testo enorme «{testo[:14]!r}»", round(time.process_time() - t, 2))
fine()
