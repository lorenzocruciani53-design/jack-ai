"""«Dividi le foto come dice lei», e lei l'ha scritto in un biglietto (app/biglietto.py, 1/1/2027). Nomi e numeri inventati; AI finta che rifa' gli sbagli di quella vera."""
import json

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import biglietto as B, controllo_finale, dove_eravamo

MAMMA = ("Ciao tesoro, allora le foto sono queste\n\n412 413 e 414 il battesimo di Leo\ndalla 420 alla 424 il mare, però la 422 no, quella è la festa di nonna Pina\n431 e 432 nonna Pina, la torta e i regali\n"
         "433 ancora il battesimo, me l'ha mandata zia dopo\n440 il mare, l'ultima sera\n\nbaci mamma\n")
GIUSTI = {"battesimo di Leo": [412, 413, 414, 433], "mare": [420, 421, 423, 424, 440], "festa di nonna Pina": [422, 431, 432]}
basso = lambda g: {k.lower(): v for k, v in g.items()}  # noqa: E731
ver(basso(B.gruppi(MAMMA)) == basso(GIUSTI), "il biglietto della mamma", B.gruppi(MAMMA))
for testo, aspetta in (("Matrimonio: 1-4, 9\nCompleanno: 5, 6, 7 e 8", {"matrimonio": [1, 2, 3, 4, 9], "compleanno": [5, 6, 7, 8]}), ("10-14 cantiere Serra\n15-20 cantiere Longo", {"cantiere serra": list(range(10, 15)), "cantiere longo": list(range(15, 21))}),
                       ("dalla 1 alla 5 gita al lago\n6 e 7 cena da Ines", {"gita al lago": [1, 2, 3, 4, 5], "cena da ines": [6, 7]}), ("IMG_0012 e IMG_0013 il gatto\nIMG_0014 il cane", {"gatto": [12, 13], "cane": [14]}),
                       ("3, 4 e 5 sono del compleanno\n6 e 7 invece sono della gita", {"compleanno": [3, 4, 5], "gita": [6, 7]})):
    ver(basso(B.gruppi(testo)) == aspetta, f"un altro modo: {testo[:30]}", B.gruppi(testo))
ver(basso(B.gruppi("dalla 101 alla 105 il mare, tranne 102, 103 e 104 che sono la festa di Ugo\n106 la torta")) == {"mare": [101, 105], "festa di ugo": [102, 103, 104], "torta": [106]}, "tranne tre", B.gruppi("dalla 101 alla 105 il mare, tranne 102, 103 e 104 che sono la festa di Ugo\n106 la torta"))
for testo, aspetta in (("dalla 101 alla 105 il mare, tranne la 103 che è sfocata\ndalla 106 alla 110 la montagna", {"mare": [101, 102, 104, 105], "montagna": [106, 107, 108, 109, 110]}), ("101 e 102 i 18 anni di Lia\n103 e 104 il mare", {"18 anni di lia": [101, 102], "mare": [103, 104]}),
                       ("mare: 101, 102, 103\nmontagna: 104, 105\nsiamo stati via 7 giorni", {"mare": [101, 102, 103], "montagna": [104, 105]}), ("101 e 102 il mare\n103 la cena\n104 ancora il mare", {"mare": [101, 102, 104], "cena": [103]})):
    ver(basso(B.gruppi(testo)) == aspetta, f"non è il numero di una foto, o non è un gruppo: {testo[:60]}", B.gruppi(testo))
ver(not B.gruppi("le prime 5 sono del mare\ndalla 6 alla 10 la montagna"), "«le prime 5» dice quante, non quale")
for come, testo in (("due gruppi sulla stessa riga", "dalla 101 alla 103 il mare, dalla 104 alla 106 la montagna\ndalla 107 alla 110 la festa di Ugo"), ("due sulla stessa riga, con «e»", "101 e 102 il mare e 104 la montagna\n107 la festa"), ("mare e mare di notte", "dalla 101 alla 103 mare\ndalla 104 alla 106 mare di notte\ndalla 107 alla 109 monti"),
                    ("la nonna e la sua festa", "dalla 101 alla 103 la nonna\ndalla 104 alla 106 la festa della nonna\n107 e 108 il mare"), ("prezzi", "Torta 12 euro\nPane 3 euro"), ("orari", "alle 9:30 dentista\nalle 11:00 banca"), ("un numero in due gruppi", "1 2 3 il mare\n3 4 5 la montagna"), ("senza un nome", "412 413\n414 415"), ("niente numeri", "ciao, tutto bene?"), ("un gruppo solo", "dalla 1 alla 9 il mare"), ("vuoto", "")):
    ver(not B.gruppi(testo), f"non è un biglietto: {come}", B.gruppi(testo))
CHIEDE = "Nei documenti c'è la cartella Telefono mamma con le foto che le ho scaricato. Lei mi ha scritto quali sono in un file lì dentro, cosa sono.txt. Me le dividi in cartelle come dice lei? E se ce n'è qualcuna doppia tienine una sola."
for detto, si in ((CHIEDE, True), ("Dividi le foto in cartelle secondo il foglietto che c'è dentro", True), ("dividi le foto in cartelle per anno", False), ("che cosa c'è scritto nel biglietto?", False), ("leggimi cosa sono.txt", False)):
    ver(B.chiesto_cosi(detto) == si, f"{'lo chiede' if si else 'non lo chiede'}: {detto[:45]}")

CASA, LI = DOC / "Telefono mamma", "Documenti/Telefono mamma"
NUMERI = [412, 413, 414, 420, 421, 422, 423, 424, 431, 432, 433, 438, 440]


def prepara(biglietto=MAMMA):
    pulita()
    CASA.mkdir(parents=True)
    for n in NUMERI:
        (CASA / f"IMG_0{n}.jpg").write_bytes(b"\xff\xd8\xff" + str(n).encode() * 50)
    (CASA / "IMG_0421 (1).jpg").write_bytes((CASA / "IMG_0421.jpg").read_bytes())
    (CASA / "cosa sono.txt").write_text(biglietto, encoding="utf-8")


def stanno():
    return {p.name: sorted(int(f.name[4:8]) for f in p.iterdir()) for p in CASA.iterdir() if p.is_dir()}


def sposta(dove, *numeri):
    return ("pc_file_cambia", {"azione": "sposta", "file": [f"IMG_0{n}.jpg" for n in numeri], "cartella": LI, "in": f"{LI}/{dove}"})


GUARDA = [("pc_file_leggi", {"azione": "elenca", "cartella": LI})]
LEGGE = [("pc_file_leggi", {"azione": "leggi", "cartella": LI, "file": ["cosa sono.txt"]})]
giuste = lambda: sorted(stanno().values()) == sorted(GIUSTI.values())  # noqa: E731
prepara()
r, v = jack(CHIEDE, GUARDA, LEGGE, [sposta("Battesimo di Leo", 412, 413, 414)], [sposta("Il mare", 420, 421, 423, 424, 440)], [sposta("Festa di nonna Pina", 422)], [sposta("Nonna Pina", 431, 432, 438)], [sposta("Battesimo di Leo", 433)],
            "Ho diviso le foto come dice tua mamma. La 438 nel biglietto non c'è, e l'ho lasciata dov'era. IMG_0421 (1) è doppia.")
visto = "\n".join(str(m["content"]) for x in v for m in x)
ver(giuste() and (CASA / "IMG_0438.jpg").exists(), "lo sbaglio vero: la nonna in una cartella sola, e la 438 dov'era", stanno())
ver("NON c'è: IMG_0438.jpg" in visto and "Sembrano doppi: IMG_0421 (1).jpg" in visto and "resta dov'è, dillo all'utente" in visto and "in una cartella sola" in visto, "e all'AI si dice perché")
prepara()
r, v = jack(CHIEDE, LEGGE, GUARDA, "Ho diviso le foto come dice tua mamma.")
ver(giuste() and (CASA / "IMG_0438.jpg").exists(), "se dice «fatto» senza averlo fatto lo fa l'app", stanno())
prepara()
jack(CHIEDE, GUARDA, LEGGE, [sposta("Battesimo", 412, 413, 414, 433)], [sposta("Mare", 420, 421, 423, 424, 440)], [sposta("Nonna", 422, 431, 432)], "Ho diviso le foto: la 438 non è nel biglietto e l'ho lasciata lì.")
ver(stanno() == {"Battesimo": GIUSTI["battesimo di Leo"], "Mare": GIUSTI["mare"], "Nonna": GIUSTI["festa di nonna Pina"]}, "i nomi li può accorciare", stanno())
prepara()
jack("Sposta la foto IMG_0438.jpg di Telefono mamma (nei documenti) in una cartella Gatto", GUARDA, [sposta("Gatto", 438)], "Fatto.")
ver(stanno() == {"Gatto": [438]}, "chi chiede altro non c'entra", stanno())
prepara("Ciao, le foto del mare sono belle. Buon anno!")
jack(CHIEDE, GUARDA, LEGGE, [sposta("Mare", 420, 438)], "Ho spostato quelle del mare.")
ver(stanno() == {"Mare": [420, 438]}, "un biglietto senza numeri: decide l'AI", stanno())

# ---- «Sì, procedi»: quello che era fatto nella risposta di prima il controllo lo sa
s = {"username": "marta", "conv_id": "c9", "chiesto": "Sì, procedi."}
vera, dove_eravamo._prima = dove_eravamo._prima, lambda _s: {"passi": ["pc_file_cambia(azione=cestina, file=['IMG_0421 (1).jpg'])"], "pc": "", "chiesto": "dividi le foto"}
ver(dove_eravamo.fatti_prima(s) == ["pc_file_cambia(azione=cestina, file=['IMG_0421 (1).jpg'])"], "«Sì, procedi» continua quella di prima")
ver(dove_eravamo.fatti_prima({**s, "chiesto": "Scrivimi una lettera per il comune di Montefaro, che chieda il permesso per la festa del paese, con tutti i dati che servono e in modo gentile"}) == [], "una richiesta nuova no")
dove_eravamo._prima = vera
chiede = json.dumps(controllo_finale.domanda("Sì, procedi.", [("pc_file_cambia", "{}", "Nel cestino: 1")], "Fatto.", gia=["pc_file_cambia(azione=cestina, file=['IMG_0421 (1).jpg'])"]), ensure_ascii=False)
ver("GIA' FATTO NELLA RISPOSTA DI PRIMA" in chiede and "IMG_0421 (1)" in chiede, "e il controllore lo legge")
ver("GIA' FATTO NELLA RISPOSTA DI PRIMA" not in json.dumps(controllo_finale.domanda("x", [("a", "{}", "b")], "c"), ensure_ascii=False), "se non c'è niente prima la domanda resta com'era")
fine()
