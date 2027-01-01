"""«dalle 16 alle 18:30», mese per mese: le ore le conta il programma, e le confronta con un altro documento (app/ore_contate.py, 26/12/2026)."""
import casa_finta as K  # noqa: I001 - per prima: vuota le chiavi
from casa_finta import DOC, DOWN, F, SC, fine, jack, pulita, ver

import random

from app import documenti, ore_contate as O, pc_strumenti as D

MIE = """Ore di Giada, 2026

LUGLIO
mar 7: dalle 16 alle 19
mar 14: dalle 16 alle 18:30
mar 28: dalle 15:30 alle 19

SETTEMBRE
gio 3: dalle 16 alle 19
mar 8: dalle 16 alle 19:30
gio 17: doveva venire dalle 16 alle 18 ma NON È VENUTA, aveva la febbre
mar 22: dalle 20 alle 23

OTTOBRE
mar 13: dalle 15 alle 19
sab 24: dalle 20 a mezzanotte, noi a cena fuori
gio 29: dalle 17 alle 18
"""
SUE = "Ore fatte da Giada\nda luglio a ottobre 2026\n\nLuglio: 9 ore\nSettembre: 11 ore e mezza\nOttobre: 9 ore\n\nIn tutto: 29 ore e mezza\nGrazie e buone feste!"
CHIESTO = ("Giada, la ragazza che mi tiene i bambini, mi ha mandato il conto delle ore da luglio a ottobre: è conto Giada.pdf, nei Download. Io me le segnavo in ore Giada.txt, nei Documenti. "
           "Fammi sul desktop un foglio Excel con una riga per mese: il mese, le ore che ho segnato io e le ore che ha segnato lei. E alla fine dimmi quali mesi non tornano.")


def gruppi(testo):
    c = O.conta(testo)
    return c and {O._nome(k, g): g["minuti"] / 60 for k, g in c["gruppi"].items()}


ver(gruppi(MIE) == {"Luglio": 9.0, "Settembre": 9.5, "Ottobre": 9.0}, "«dalle 16 alle 19», sotto al suo mese; il giorno che non e' venuta non conta", gruppi(MIE))
ver(gruppi(SUE) == {"Luglio": 9.0, "Settembre": 11.5, "Ottobre": 9.0} and O.conta(SUE)["scritto"] == O.conta(SUE)["totale"] == 1770, "«Settembre: 11 ore e mezza», e il totale in fondo torna", gruppi(SUE))
for testo, atteso, perche in (
    ("16/9 dalle 16 alle 19\n17/9 dalle 9 alle 12.30\n2/10 dalle 16 alle 18", {"Settembre": 6.5, "Ottobre": 2.0}, "la data con la barra non e' un orario"),
    ("lun 7: 9-13 e 14-18\nmar 8: 9-13\nmer 9: 9.30-13.00", {"Tutte": 15.5}, "mattina e pomeriggio nella stessa riga"),
    ("7/9 | 09:00 | 13:00\n8/9 | 09:30 | 13:00\n9/9 | 14:00 | 18:15", {"Settembre": 11.75}, "una tabella con inizio e fine"),
    ("7/9 | 09:00 | 13:00 | 4h\n8/9 | 09:30 | 13:00 | 3h30\n9/9 | 14:00 | 18:15 | 4h15", {"Settembre": 11.75}, "l'inizio, la fine e le ore, e tornano"),
    ("7/9 | 09:00 | 13:00 | 5h\n8/9 | 09:30 | 13:00 | 3h30\n9/9 | 14:00 | 18:15 | 4h15", None, "l'inizio, la fine e le ore, e non tornano: zitto"), ("7/9 3 ore, 30 €\n8/9 2 ore, 20 €", {"Settembre": 5.0}, "coi soldi accanto"),
    ("7/9 | 09:00 | 18:00 | 1:00 | 8:00\n8/9 | 09:00 | 18:00 | 1:00 | 8:00\n9/9 | 09:00 | 18:00 | 1:00 | 8:00", None, "con la pausa in una colonna: zitto"),
    ("7/9 dalle 9 alle 18 con un'ora di pausa\n8/9 dalle 9 alle 18, pausa 30 min\n9/9 dalle 9 alle 13", {"Settembre": 20.5}, "la pausa si toglie"),
    ("7/9 dalle 9 alle 18, pausa pranzo\n8/9 dalle 9 alle 18\n9/9 dalle 9 alle 13", None, "una pausa senza dire quanto: zitto"),
    ("7/9 dalle 22 alle 6\n8/9 dalle 22 alle 6\n9/9 dalle 20 alle 2", {"Settembre": 22.0}, "di notte"),
    ("7/9 dalle 18 alle 8\n8/9 dalle 9 alle 12\n9/9 dalle 9 alle 12", None, "«dalle 18 alle 8»: due ore o quattordici?"),
    ("Giulia lun 9-13\nMarco lun 14-18\nGiulia mar 9-13\nMarco mar 14-18", None, "due persone nello stesso elenco: non si sommano insieme"),
    ("lun 7: Giulia 9-13, Marco 14-18\nmar 8: Giulia 9-13, Marco 14-18\nmer 9: Giulia 9-13", None, "due persone nella stessa riga"),
    ("GIULIA\nLuglio\n7/7 9-13\n8/7 9-13\nMARCO\nLuglio\n7/7 14-18", None, "lo stesso mese due volte, per due persone"),
    ("Giulia:\nlun 9-13\nmar 9-12\n\nMarco:\nlun 14-18\nmar 14-19", {"Giulia": 7.0, "Marco": 9.0}, "un titoletto per persona"),
    ("lun 9/12\nmar 14/18\nmer 9/12", None, "«lun 9/12» e basta: una data, o tre ore?"),
    ("LUGLIO\nmar 7: dalle 16 alle 19\nmar 8: 2 o 3 ore\nmar 9: dalle 16 alle 19", None, "una riga che non si capisce: niente conti"),
    ("LUGLIO\nmar 7: dalle 16 alle 19\nmar 8: niente\nmar 9: dalle 16 alle 19\nmar 10: riposo", {"Luglio": 6.0}, "«niente» e «riposo» non sono ore"),
    ("LUGLIO\nSettimana 1\nlun 6: 9-13\nSettimana 2\nlun 13: 9-13\n\nAGOSTO\nSettimana 1\nlun 3: 9-12", {"Luglio": 8.0, "Agosto": 3.0}, "le settimane dentro ai mesi"),
    ("uova 6\nlatte 2 litri\npane 1 kg\nfarina 3-4 etti", None, "la spesa"),
    ("Il negozio apre alle 9.\nChiude alle 19.\nIl giovedì è chiuso.", None, "un testo qualunque"),
    ("JULY\n7 July: 4-7pm\n14 July: 4pm-6:30pm\nAUGUST\n4 August: 9am-1pm\n11 August: did not come 4-6pm", {"Luglio": 5.5, "Agosto": 4.0}, "in inglese, con am e pm"),
    ("Juli\n7. Juli: von 16 bis 19 Uhr\n14. Juli: von 16 bis 18:30 Uhr\nAugust\n4. August: von 9 bis 12 Uhr", {"Luglio": 5.5, "Agosto": 3.0}, "in tedesco"),
    ("juillet\n7 juillet : de 16h à 19h\n14 juillet : de 16h à 18h30\naoût\n4 août : de 9h à 12h", {"Luglio": 5.5, "Agosto": 3.0}, "in francese"),
    ("julio\n7 de julio: de 16 a 19\n14 de julio: de 16 a 18:30\nagosto\n4 de agosto: de 9 a 12", {"Luglio": 5.5, "Agosto": 3.0}, "in spagnolo"),
):
    ver(gruppi(testo) == atteso, f"{perche}", gruppi(testo))

# ---- a caso: mai un numero sbagliato
MESI = O._MESI["it"].split()


def a_caso(seme):
    r = random.Random(seme)
    vero, righe, forma = {}, ["Ore fatte"], r.choice(["dalle {} alle {}", "{}-{}", "{} - {}", "ore {}-{}"])
    for m in sorted(r.sample(range(1, 13), r.randint(2, 6))):
        righe += ["", r.choice([MESI[m - 1].upper(), MESI[m - 1].capitalize() + ":", MESI[m - 1] + " 2026"])]
        for g in sorted(r.sample(range(1, 29), r.randint(1, 6))):
            a, b = r.randint(7, 17) * 60 + r.choice([0, 0, 30]), r.choice([60, 90, 120, 210, 240])
            ore = lambda x: f"{x // 60}:{x % 60:02d}" if x % 60 else str(x // 60)  # noqa: E731
            no = r.random() < 0.08
            righe.append(f"{r.choice(['lun', 'mar', 'gio', 'sab'])} {g}: " + forma.format(ore(a), ore(a + b)) + (" non è venuta" if no else r.choice(["", "", ", tutto bene", " (pagata)"])))
            vero[m] = vero.get(m, 0) + (0 if no else b)
    c = O.conta("\n".join(righe))
    return None if c is None else {k[1]: g["minuti"] for k, g in c["gruppi"].items()} == vero


esiti = [a_caso(s) for s in range(600)]
ver(False not in esiti and esiti.count(True) > 560, "600 elenchi inventati: mai un numero sbagliato", (esiti.count(True), esiti.count(False), esiti.count(None)))

# ---- «no» accanto a un orario (1/1/2027): «15-20 no cena» e' un turno fatto
def col_no(commento):
    """(ore di gennaio, righe non contate, righe da guardare) di quattro turni, 15 ore, e il commento accanto a quello di 5."""
    c = O.conta(f"Ore di gennaio\n4/1 8-12\n5/1 15-20 {commento}\n7/1 9-12\n8/1 9-12")
    return c and (c["totale"] / 60, sum(len(g["fuori"]) for g in c["gruppi"].values()), len(c["dubbie"]))


for commento in ("", "no cena", "no km", "no rimborso", "no auto", "no festivo", "no trasferta", "no macchina", "no notte", "no bambini", "no ritardo", "no scuola", "no IVA", "no dinner", "no Ada, da sola", "no rimborso km", "no pagata", "no straordinario", "ma no caffè", "(no compiti)"):
    ver(col_no(commento) == (15, 0, 0), f"«15-20 {commento}»: il turno l'ha fatto", col_no(commento))
for commento in ("no", "NO", "no.", "NO!", "no, malata", "no malata", "no perché pioveva", "no xché ero via", "no ho fatto cambio", "no, ho fatto cambio", "no era malata", "no è malata", "no c'era sciopero", "no (malata)", "no - ferie", "no stavo male", "no per malattia", "no lei malata", "no venuta", "no andata", "nein, krank", "no because sick", "no pude ir", "no lavoro"):
    ver(col_no(commento) == (10, 1, 0), f"«15-20 {commento}»: quel turno non l'ha fatto", col_no(commento))
for commento in ("no?", "no ferie", "no il pomeriggio", "no turno di notte", "no Giulia, malata", "no ma poi recuperata", "não jantar"):
    ver(col_no(commento) == (15, 0, 1), f"«15-20 {commento}»: lo guarda chi legge, e non si dice «esatte»", col_no(commento))
n = O.nota({}, "quante ore ho fatto a gennaio?", "ore.txt", "Ore di gennaio\n4/1 8-12\n5/1 15-20 no cena\n7/1 9-12\n8/1 9-12 no km\n")
ver("Gennaio: 15 ore (4 volte)" in n and "NON contata" not in n, "«no cena» e «no km»: 15 ore, e non 7", n)

# ---- quando se ne parla
for chiesto, si in ((CHIESTO, True), ("Quante ore ha fatto Giulia a dicembre?", True), ("Sposta Marini alle ore 17", False), ("A che ora viene l'idraulico?", False), ("Il negozio è aperto 24 ore?", False), ("Calcola gli straordinari di marzo", True),
                    ("How many hours did she work?", True), ("What are the opening hours?", False), ("Wie viele Stunden hat sie gearbeitet?", True), ("Riassumi il verbale", False)):
    ver(O.serve(chiesto) == si, f"«{chiesto[:60]}»: " + ("si contano" if si else "no"))

s = {}
n = O.nota(s, CHIESTO, "Documenti/ore Giada.txt", MIE)
ver("- Settembre: 9,5 ore (3 volte). NON contata: «gio 17: doveva venire" in n and "In tutto 27,5 ore." in n, "la nota: le ore di ogni mese, e la riga lasciata fuori", n)
ver(O.insieme(s, CHIESTO) == "" and O.nota(s, "Riassumi", "Documenti/x.txt", MIE) == "", "con un documento solo non c'e' niente da confrontare")
n = O.nota(s, CHIESTO, "Download/conto Giada.pdf", SUE) + O.insieme(s, CHIESTO)
ver("e' anche il totale scritto li'" in n and "- Settembre: 9,5 e 11,5, DIVERSE (2 di differenza)" in n and "Non tornano: settembre (9,5 in «ore Giada.txt» e 11,5 in «conto Giada.pdf»). Tutte le altre tornano." in n and '["Settembre", 9.5, 11.5]' in n, "i due conti accanto, chi non torna, e le righe pronte", n)
ver(O.insieme(s, CHIESTO) == "", "detto una volta sola")
FALSO = {"formato": "excel", "titolo": "Ore", "fogli": [{"nome": "F", "righe": [["Mese", "Io", "Lei", "Differenza"], ["Luglio", "27", "9", "18"], ["Settembre", 34.5, 11.5, 23], ["Ottobre", 9, 9, 0]]}]}
GIUSTO = {"formato": "excel", "titolo": "Ore", "fogli": [{"nome": "F", "righe": [["Mese", "Io", "Lei", "Differenza"], ["Luglio", 9, 9, 0], ["Settembre", "9,5", "11,5", "-2"], ["Ottobre", "9:00", 9, 0]]}]}
ver(O.nel_foglio(dict(s), CHIESTO, GIUSTO) == "", "il foglio con le ore giuste si fa", O.nel_foglio(dict(s), CHIESTO, GIUSTO))
no = O.nel_foglio(s, CHIESTO, FALSO)
ver(no.startswith("NON CREATO") and "Settembre 9,5 e 11,5" in no and "prima quelle di «ore Giada.txt»" in no, "quello con le ore a mente no, e gli si danno quelle giuste", no)
ver(O.nel_foglio(s, CHIESTO, FALSO) == "", "una volta sola: se insiste avra' un motivo")
ver(O.nel_foglio({**s, "ore_ridette": False}, CHIESTO, {"testo": "Mese;Io;Lei\nLuglio;27;9"}).startswith("NON CREATO"), "anche scritto come testo con i punti e virgola")
TABELLA = "| Mese | Io | Lei |\n|---|---|---|\n| Luglio | 9 | 9 |\n| Settembre | 9,5 | 11,5 |\n| Ottobre | 9 | 9 |\n"
for risposta, bene, perche in (
    (TABELLA + "Non torna settembre: il 17 non è venuta, ma lei ha segnato 2 ore.", True, "la tabella giusta e il mese giusto"), ("Il foglio è sul desktop. Non torna solo settembre: tu 9,5 ore, lei 11,5.", True, "detto a parole"),
    ("A settembre lei ha segnato 2 ore in più.", True, "la differenza"), ("Settembre: 9 ore e mezza tue, 11 ore e mezza sue.", True, "le ore a parole"), (TABELLA.replace("| 9,5 |", "| 34,5 |") + "Non torna settembre.", False, "un numero a mente nella tabella"),
    ("Tornano tutti i mesi.", False, "ne manca uno"), ("Non tornano luglio e ottobre.", False, "altri mesi"), ("Luglio 27 ore. Settembre non torna.", False, "un altro numero"),
):
    ver((O.a_mente(s, CHIESTO, risposta) == "") == bene, f"la risposta: {perche}", O.a_mente(s, CHIESTO, risposta))
v = O.verita(s, CHIESTO, "Tornano tutti i mesi.")
ver("settembre 9,5 e 11,5" in v and "Non tornano: settembre (9,5 in «ore Giada.txt» e 11,5 in" in v, "se lo ridice, in fondo c'e' il conto giusto", v)
ver(O.a_mente({}, CHIESTO, "Luglio 27 ore") == "" and O.a_mente(s, "Riassumi il file", "Luglio 27 ore") == "", "se non si e' letto niente, o non si parla di ore, zitto")

# ---- una richiesta intera, coi file veri
D._dall_indice = lambda *_a, **_k: None


def prepara():
    pulita()
    (DOC / "ore Giada.txt").write_text(MIE, encoding="utf-8")
    (DOWN / "conto Giada.pdf").write_bytes(documenti.crea("pdf", "Ore fatte da Giada", sezioni=[{"titolo": "Da luglio a ottobre 2026", "testo": SUE.split("\n\n")[1] + "\n\n" + SUE.split("\n\n")[2]}])[1])


prepara()
r, volte = jack(CHIESTO, [("crea_file", FALSO)], [("crea_file", GIUSTO)], "Il foglio è sul desktop. Non torna settembre: 9,5 ore tue e 11,5 sue.")
detto = "\n".join(str(m.get("content")) for v in volte for m in v if isinstance(m, dict) and m.get("role") == "tool")
ver("LE ORE DEI DUE DOCUMENTI" in detto and "Non tornano: settembre (11,5 in «conto Giada.pdf» e 9,5 in" in detto, "i due documenti li legge l'app, e le ore arrivano gia' contate e confrontate", detto[-1500:])
ver("NON CREATO: le ore" in detto, "il foglio con le ore a mente non nasce", detto[-1200:])
ver("Non torna settembre" in r["reply"] and "Ho ricontato" not in r["reply"], "e la risposta giusta passa com'e'", r["reply"])
prepara()
r, volte = jack(CHIESTO, [("crea_file", GIUSTO)], "Fatto. Tornano tutti i mesi.", "Fatto. Tornano tutti i mesi.", "Fatto. Tornano tutti i mesi.")
ver("Non tornano: settembre (11,5 in «conto Giada.pdf» e 9,5 in «ore Giada.txt»)" in r["reply"], "se insiste a dire che torna tutto, in fondo c'e' il conto giusto", r["reply"])
fine()
