"""«Da che foto a che foto va ogni casa»: divise e rinominate coi numeri da-a (app/a_intervalli.py, 1/1/2027). Senza AI e senza rete; i file sono veri, nella casa finta."""
from __future__ import annotations

import time

import casa_finta
from casa_finta import *  # noqa: F401,F403

from app import a_intervalli as x

CHIEDE = ("Ho fotografato quattro case. Le foto sono nei Documenti, nella cartella giro case, tutte insieme, e lì dentro negli appunti ho segnato da che foto a che foto va ogni casa. Me le sposti in una cartella per ogni casa e le rinomini "
          "col nome della via e un numero, tipo Mameli 1, Mameli 2 e avanti, nell'ordine che le ho scattate? Quelle che ho scartato o che non sono di nessuna casa lasciale dove stanno e dimmi quali sono.")
GIRO = "via Mameli 8, trilocale: foto dalla 9996 alla 9998\nviale Europa 31, attico: dalla 9999 alla 0003\npiazza Dante 5, bilocale: dalla 0005 alla 0008, la 0006 è mossa e non la uso\n"
FOTO = [f"IMG_{n:04d}.JPG" for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 9996, 9997, 9998, 9999)]
F60 = [f"DSC{n:05d}.jpg" for n in range(1, 61)]
quante = lambda d: d and {c: len(f) for c, f in d["piano"].items()}  # noqa: E731


# ---- 1. come lo puo' dire
for detto, voglio in (
        ("Le foto dalla 12 alla 30 sono il battesimo e dalla 31 alla 50 la cresima", {"Battesimo": 19, "Cresima": 20}),
        ("mettimi le foto in cartelle: mare dalla 1 alla 20 tranne la 7 e la 9, montagna dalla 21 alla 40 e anche la 55, il resto lascialo", {"Mare": 18, "Montagna": 21}),
        ("dividi le foto: 1-10 cucina, 11-25 bagno, 26-60 giardino", {"Cucina": 10, "Bagno": 15, "Giardino": 35}),
        ("Sort the photos into folders: from 1 to 20 are the wedding, from 21 to 60 are the party", {"Wedding": 20, "Party": 40}),
        ("via Mameli 8 dalla 1 alla 9, viale Europa 31 dalla 10 alla 20 tranne la 12, piazza Dante dalla 21 alla 30", {"via Mameli 8": 9, "viale Europa 31": 10, "piazza Dante": 10}),
        ("dalla 1 alla 20 Mare\ndalla 21 alla 40 Montagna", {"Mare": 20, "Montagna": 20}),
        ("Battesimo: 1-20 (la 7 no, è sfocata)\nCresima: 21-40\nComunione: 41-60, la 45 e la 46 sono doppie, da buttare", {"Battesimo": 19, "Cresima": 20, "Comunione": 18}),
        ("le foto dalla DSC00001 alla DSC00010 mettile in Nonna, dalla DSC00011 alla DSC00060 in Zia", {"Nonna": 10, "Zia": 50})):
    ver(quante(x.trova("", F60, {"note.txt": detto})) == voglio, f"capito: {detto[:70]!r}", quante(x.trova("", F60, {"note.txt": detto})))
d = x.trova(CHIEDE, ["appunti.txt", *FOTO], {"appunti.txt": GIRO})
ver(d and d["piano"] == {"via Mameli 8": ["IMG_9996.JPG", "IMG_9997.JPG", "IMG_9998.JPG"], "viale Europa 31": ["IMG_9999.JPG", "IMG_0001.JPG", "IMG_0002.JPG", "IMG_0003.JPG"], "piazza Dante 5": ["IMG_0005.JPG", "IMG_0007.JPG", "IMG_0008.JPG"]},
    "la macchina arriva a 9999 e ricomincia: in ordine di scatto", d)
ver(d and d["restano"] == ["IMG_0004.JPG", "IMG_0006.JPG", "IMG_0009.JPG"], "la scartata e quelle di nessuno restano", d and d["restano"])
ver(d and [d["nomi"][f] for f in d["piano"]["viale Europa 31"]] == ["Europa 1", "Europa 2", "Europa 3", "Europa 4"], "i nomi come nell'esempio", d and d["nomi"])

# ---- 2. quando tace
for detto in ("dalla 1 alla 20 Mare", "Mare: 1 - 20, la 22 forse\nMonti: 30 - 40", "Mare: 1-20\nMonti: 15-40", "Mare: 1-20\nMonti: 30-90", "Mare dalla 20 alla 1\nMonti dalla 30 alla 40", "Gita dal 12 al 15 agosto\nMare dal 20 al 22 agosto",
              "Aperto dalle 9 alle 12 e dalle 15 alle 19", "via Roma 1, mq 80-90\nvia Po 2, mq 30-40", "Mare: 1-20\nmare: 21-30"):
    ver(x.trova("", F60, {"n": detto}) is None, f"tace: {detto[:60]!r}", x.trova("", F60, {"n": detto}))
ver(x.trova("", ["IMG_0001.JPG", "DSC_0001.JPG", *F60], {"n": "Mare: 1-20\nMonti: 21-40"}) is None, "due foto con lo stesso numero: tace")
ver(x.trova("", ["20270112_1019.jpg", "WhatsApp Image 3.jpeg", "a.jpg"], {"n": "Mare: 1-20\nMonti: 21-40"}) is None, "nomi senza il numero dello scatto: tace")
ver(x.nomi_nuovi("spostale e basta", d["piano"]) == {} and x.nomi_nuovi("rinominale meglio", d["piano"]) == {}, "se non chiede il numero nel nome, i nomi restano")
ver(x.nomi_nuovi("rinominale tipo via Mameli 8 - 01", d["piano"])["IMG_0003.JPG"] == "viale Europa 31 - 04", "l'esempio col nome intero e due cifre", x.nomi_nuovi("rinominale tipo via Mameli 8 - 01", d["piano"]))
due = {"via Roma 3": ["a"], "via Roma 12": ["b"]}
ver(len(set(x.nomi_nuovi("rinominale col nome della via e un numero", due).values())) == 2, "due case nella stessa via: nomi diversi", x.nomi_nuovi("rinominale col nome della via e un numero", due))
for no in ("dividi le foto per mese", "metti in ordine il desktop", "quante foto ho?", "scrivi negli appunti di comprare il latte"):
    ver(not x.vuole(no), f"non c'entra: {no}")

# ---- 2b. trovati dalla rilettura (1/1/2027, sera)
LI = "Le foto sono nei Documenti, nella cartella giro case, e negli appunti ho segnato da che foto a che foto va ogni casa. "
for no in (LI + "Quante foto ha ogni casa?", LI + "Non spostare niente, dimmi solo quante sono.", LI + "Come le divideresti?", LI + "Le ho già spostate io, controlla se ho saltato qualcosa.", LI + "Prima di dividerle dimmi se i numeri si accavallano.", "come divido le foto in cartelle secondo la lista?",
           "ti avevo detto di dividere le foto secondo gli appunti, l'hai fatto?"):
    ver(not x.vuole(no), f"non le vuole spostate adesso: {no[-60:]!r}")
for si in (LI + "Me le dividi?", "fai una cartella per ogni casa con le foto, i numeri sono negli appunti", "Le foto dalla 1 alla 20 sono il mare e dalla 21 alla 40 la montagna, fammi due cartelle", "non riesco a dividere le foto, me le separi tu? c'è la lista nelle note", "sistemami le foto per casa, ho segnato i numeri negli appunti"):
    ver(x.vuole(si), f"le vuole divise: {si[-60:]!r}")
for no in ("dividile senza rinominarle, i nomi col numero li tengo", "dividile ma non rinominare le foto: il numero mi serve", "non le rinominare, tieni il numero"):
    ver(x.nomi_nuovi(no, d["piano"]) == {}, f"non le vuole rinominate: {no!r}", x.nomi_nuovi(no, d["piano"]))
TRE = "{}: 1-10\nmare: 11-20\nmonti: 21-30"
for scarto in ("scartate", "da eliminare", "nessuna casa", "mosse"):
    ver(x.trova("dividi le foto", F60, {"n": TRE.format(scarto)}) is None and quante(x.trova("dividile, le scartate lasciale dove sono", F60, {"n": TRE.format(scarto)})) == {"Mare": 10, "Monti": 10}, f"«{scarto}» non è una casa")
for detto in ("Mare 1-20, la 7 non è mossa\nMonti 21-40", "Mare 1-20 (la 7 no, anzi sì)\nMonti 21-40", "Mare 1-20, la 7 non scartarla\nMonti 21-40"):
    ver(x.trova("", F60, {"n": detto}) is None, f"al contrario, tace: {detto[:40]!r}", quante(x.trova("", F60, {"n": detto})))
ver(quante(x.trova("", F60, {"n": "1. Mare: 1-20\n2. Monti: 21-40"})) == {"Mare": 20, "Monti": 20} and quante(x.trova("", F60, {"n": "dalla 1 alla 20 al mare, dalla 21 alla 40 in montagna"})) == {"Mare": 20, "Montagna": 20}, "il numero dell'elenco e «al» non fanno parte del nome")
ver(x.nota({}, LI + "Me le metti ognuna nella sua cartella? Gli originali devono restare dove sono.", "", "Documenti/giro case", F60, {"n": "Mare: 1-20\nMonti: 21-40"}) == "", "gli originali restano lì: non si spostano")


# ---- 3. il giro intero: l'AI guarda la cartella, e poi dice solo «fatto»
def prepara(note: str, foto=FOTO) -> None:
    pulita()
    li = DOC / "giro case"
    li.mkdir(parents=True, exist_ok=True)
    for f in foto:
        (li / f).write_bytes(b"foto " + f.encode())
    (li / "appunti.txt").write_text(note, encoding="utf-8")


def dove_sono() -> dict[str, str]:
    """{com'era: dov'e' adesso}, letto dentro ai file."""
    li = DOC / "giro case"
    return {p.read_bytes()[5:].decode(): p.relative_to(li).as_posix() for p in li.rglob("*.*") if p.suffix.lower() == ".jpg"}


GIUSTO = {"IMG_9996.JPG": "via Mameli 8/Mameli 1", "IMG_9997.JPG": "via Mameli 8/Mameli 2", "IMG_9998.JPG": "via Mameli 8/Mameli 3", "IMG_9999.JPG": "viale Europa 31/Europa 1", "IMG_0001.JPG": "viale Europa 31/Europa 2", "IMG_0002.JPG": "viale Europa 31/Europa 3",
          "IMG_0003.JPG": "viale Europa 31/Europa 4", "IMG_0005.JPG": "piazza Dante 5/Dante 1", "IMG_0007.JPG": "piazza Dante 5/Dante 2", "IMG_0008.JPG": "piazza Dante 5/Dante 3", "IMG_0004.JPG": "IMG_0004", "IMG_0006.JPG": "IMG_0006", "IMG_0009.JPG": "IMG_0009"}
ELENCA = [("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/giro case"})]
FATTO = "Fatto: ogni casa ha la sua cartella. Sono rimaste dov'erano IMG_0004, IMG_0006 (mossa) e IMG_0009."
prepara(GIRO)
r, volte = jack(CHIEDE, ELENCA, *[FATTO] * 4)
ora = {k: v.rpartition(".")[0] for k, v in dove_sono().items()}
ver(ora == GIUSTO, "l'AI non ha spostato niente: le sposta l'app, al posto giusto e col nome giusto", {k: v for k, v in ora.items() if GIUSTO.get(k) != v})
ver(len(casa_finta.DOMANDE) == 0, "in Auto senza chiedere", casa_finta.DOMANDE[:2])

prepara(GIRO)
mossa = ("pc_file_cambia", {"azione": "sposta", "cartella": "Documenti/giro case", "file": ["IMG_9999.JPG", "IMG_0001.JPG", "IMG_0002.JPG", "IMG_0003.JPG"], "in": "Documenti/giro case/viale Europa 31", "nomi": ["Europa 1", "Europa 2", "Europa 3", "Europa 4"]})
r, volte = jack(CHIEDE, ELENCA, [mossa], *[FATTO] * 4)
ora = {k: v.rpartition(".")[0] for k, v in dove_sono().items()}
ver(ora == GIUSTO, "l'AI ne fa una giusta: passa, e le altre le fa l'app", {k: v for k, v in ora.items() if GIUSTO.get(k) != v})

prepara(GIRO)
mossa = ("pc_file_cambia", {"azione": "sposta", "cartella": "Documenti/giro case", "file": ["IMG_0005.JPG", "IMG_0006.JPG", "IMG_0007.JPG", "IMG_0008.JPG"], "in": "Documenti/giro case/piazza Dante 5"})
r, volte = jack(CHIEDE, ELENCA, [mossa], *[FATTO] * 4)
ora = {k: v.rpartition(".")[0] for k, v in dove_sono().items()}
ver(ora == GIUSTO, "l'AI prende anche la foto mossa: fermata, e poi tutto giusto", {k: v for k, v in ora.items() if GIUSTO.get(k) != v})

# l'AI fa da sola tutte le mosse giuste, poi chiude con una domanda e l'utente dice si': il lavoro e' finito, e la foto mossa resta dov'e' (AI vera, 1/1/2027)
prepara(GIRO)
sposta = lambda casa, nome, *foto: ("pc_file_cambia", {"azione": "sposta", "cartella": "Documenti/giro case", "file": [f"IMG_{n}.JPG" for n in foto], "in": f"Documenti/giro case/{casa}", "nomi": [f"{nome} {i}" for i in range(1, len(foto) + 1)]})  # noqa: E731
tutte = [sposta("via Mameli 8", "Mameli", 9996, 9997, 9998), sposta("viale Europa 31", "Europa", 9999, "0001", "0002", "0003"), sposta("piazza Dante 5", "Dante", "0005", "0007", "0008")]
CHIUDE = FATTO + " Vuoi che faccia altro con queste foto?"
r, volte = jack(CHIEDE, ELENCA, tutte, CHIUDE)
ora = {k: v.rpartition(".")[0] for k, v in dove_sono().items()}
ver(ora == GIUSTO and not any("rimasti dov'erano" in str(m["content"]) for v in volte for m in v), "nessuno spinge l'AI a spostare la foto scartata", ({k: v for k, v in ora.items() if GIUSTO.get(k) != v}, len(volte)))
sola = ("pc_file_cambia", {"azione": "sposta", "cartella": "Documenti/giro case", "file": ["IMG_0006.JPG"], "in": "Documenti/giro case/via Mameli 8"})
casa_finta.RIGA[0] = lambda m, *a, **k: "\n".join(f"{i} = via Mameli 8" for i in range(1, 6)) if "numero = nome della cartella" in str(m) else None
r, volte = jack("Sì, procedi.", ELENCA, "Le foto sono già tutte al loro posto: non c'è altro da fare.", prima=[{"role": "user", "content": CHIEDE}, {"role": "assistant", "content": FATTO + " Procedo così?"}])
casa_finta.RIGA[0] = None
ora = {k: v.rpartition(".")[0] for k, v in dove_sono().items()}
ver(ora == GIUSTO and any("GIA' DIVISA nella richiesta di prima" in str(m["content"]) for v in volte for m in v), "dopo il si' non si sposta piu' niente", ({k: v for k, v in ora.items() if GIUSTO.get(k) != v}, r["reply"][:200]))
r, volte = jack("Sì, procedi.", ELENCA, "mai", prima=[{"role": "user", "content": CHIEDE}, {"role": "assistant", "content": FATTO + " Vuoi che faccia altro con queste foto o con gli appunti?"}])
ver(not volte and "che cosa ti serve" in r["reply"] and dove_sono()["IMG_0006.JPG"] == "IMG_0006.JPG", "«vuoi altro?», «sì»: chiede che cosa, senza toccare niente", (len(volte), r["reply"][:200]))
r, volte = jack("Sì, mettila in piazza Dante", ELENCA, [("pc_file_cambia", {**sola[1], "in": "Documenti/giro case/piazza Dante 5"})], "Fatto: IMG_0006 è in piazza Dante 5.", prima=[{"role": "user", "content": CHIEDE}, {"role": "assistant", "content": "Fatto. Vuoi che metta anche la IMG_0006 in piazza Dante 5?"}])
ver(dove_sono()["IMG_0006.JPG"].startswith("piazza Dante 5/"), "se adesso la vuole li', ci va", dove_sono()["IMG_0006.JPG"])

prepara("via Mameli 8: le foto belle\nviale Europa 31: le altre\n")
r, volte = jack(CHIEDE, ELENCA, *["Negli appunti non ci sono i numeri: quali foto sono di via Mameli?"] * 3)
ver(all("/" not in v for v in dove_sono().values()), "appunti senza numeri: non si sposta niente", dove_sono())

# ---- 4. i testi enormi
for pezzo in (" ", "1 ", "dalla 1 alla ", "a", "- ", " e ", "via ", "dalla 1 alla 2 ", "1-2 ", ", la 7", "non ", "non la ", "original ", "1. ", "scart ", "non le rinomina "):
    t = pezzo * (60_000 // len(pezzo))
    prima = time.thread_time()
    x.vuole(t), x.intervalli(t), x.trova(t, F60, {"n": t}), x.nomi_nuovi(t, due)
    ver(time.thread_time() - prima < .5, f"in poco tempo: {pezzo!r}", round(time.thread_time() - prima, 2))
# ---- chi detta: «dalla uno alla venti» (1/1/2027)
CASE = [f"IMG_{i:04}.JPG" for i in range(1, 36)]
DETTATA = "Dividi le foto: via Mameli dalla uno alla venti e via Roma dalla ventuno alla trentacinque, la sette è mossa"
d = x.trova(DETTATA, CASE, {})
ver(x.vuole(DETTATA) and d == x.trova("Dividi le foto: via Mameli dalla 1 alla 20 e via Roma dalla 21 alla 35, la 7 è mossa", CASE, {}) and d is not None and [len(v) for v in d["piano"].values()] == [19, 15], "i numeri detti a voce valgono come le cifre", d)
for detto, dopo in (("via Venti Settembre dalla uno alla nove, tranne la tre", "via Venti Settembre dalla 1 alla 9, tranne la 3"), ("dal dieci al quindici", "dal 10 al 15"), ("vado dal nonno alla festa, la sei è sua", "vado dal nonno alla festa, la sei è sua"), ("le tre case: 1-10 cucina", "le tre case: 1-10 cucina")):
    ver(x.in_cifre(detto) == dopo, f"a voce: {detto}", x.in_cifre(detto))
fine()
