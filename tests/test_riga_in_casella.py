"""Una riga intera scritta dentro a una casella di un foglio Excel (26/12/2026): si ferma prima della domanda all'utente, con la chiamata giusta. Il computer e' file_pc.py vero su una casa finta, l'AI e' finta.
Prima: «Mercato» → «Mercato | 113.3 | 103.30» finiva tutto nella casella del nome, «Morellino» → «Morellino | 4» in cinque righe, e all'utente arrivava una domanda per ogni pezzo di foglio rovinato."""
import datetime
import io
import json
import time

from casa_finta import DOC, DOMANDE, fine, jack, leggi, pulita, stato, usa, ver
from openpyxl import Workbook, load_workbook

from app import riga_in_casella as C


def libro(*fogli):
    w = Workbook()
    w.remove(w.active)
    for nome, righe in fogli:
        f = w.create_sheet(nome)
        for r in righe:
            f.append(r)
    b = io.BytesIO()
    w.save(b)
    return b.getvalue()


def prepara(nome, *fogli, appunti=""):
    pulita()
    (DOC / nome).write_bytes(libro(*fogli))
    if appunti:
        (DOC / "appunti.txt").write_text(appunti, encoding="utf-8")


def dentro(nome, foglio=0):
    return [[c.value for c in r] for r in load_workbook(DOC / nome).worksheets[foglio].iter_rows()]


def cambia(chiesto, nome, cerca, testo, appunti=False, volte=1):
    """(lo stato, quello che legge l'AI, quante domande all'utente)."""
    s = stato(chiesto)
    leggi(s, azione="leggi", file=[f"Documenti/{nome}", *(["Documenti/appunti.txt"] if appunti else [])])
    DOMANDE.clear()
    for _ in range(volte):
        r = usa(s, azione="cambia_testo", file=f"Documenti/{nome}", testo=testo, **({"cerca": cerca} if cerca else {}))
    return s, r, len(DOMANDE)


def pronte(r):
    return [json.JSONDecoder().raw_decode(p, p.index("{"))[0] for p in r.split("pc_foglio con ")[1:]]


# ---- le chiamate che si fermano: ognuna con la sua giusta, che poi si fa davvero
SOLDI = ("Dicembre", [["Macchinetta", "Trovati", "Dovevano esserci", "Note"], ["Cartiera", 112.2, None, "gettoniera nuova"], ["Mercato", 113.3, None, None], ["Ospedale", 203, None, "piano terra"], ["Stazione", 138, None, None], ["Totale", "=SUM(B2:B5)", "=SUM(C2:C5)", None]])
RIEMPI = "In appunti.txt c'è quello che ha venduto ognuna. Riempimi la colonna «Dovevano esserci» di soldi.xlsx, stanno tutti e due nei Documenti, e dimmi quali macchinette non tornano."
CANTINA = ("Cantina", [["Vino", "Annata", "Regione", "Bottiglie", "Prezzo", "Scaffale"], ["Morellino", 2018, "Toscana", 6, 11, "B2"], ["Morellino", 2019, "Toscana", 6, 11.5, "B1"], ["Vermentino", 2023, "Sardegna", 3, 10.5, "C4"], ["Barbera", 2021, "Piemonte", 12, 9, "A1"]])
BEVE = "In cantina.xlsx, nei Documenti: del Morellino 2019 mi restano 4 bottiglie, non 6, e il Vermentino adesso sta sullo scaffale C2. Il resto non toccarlo."
SOCI = ("Soci", [["Tessera", "Cognome e nome", "Nato il", "Telefono"], [44, "Verdolini Marta", datetime.datetime(1961, 3, 9), "333 5550305"], [45, "Serra Nino", datetime.datetime(1953, 5, 2), "333 5550312"]])
CLASSE = ("Voti", [["Alunno", "Compito", "Voto"], ["Verdolini Marta", "frazioni", None], ["Bini Luca", "frazioni", None]])
VOLTI = ("2A", [["Bambino", "Classe", "Allergie"], ["Marta", "2A", None], ["Luca", "2B", "noci"]])
COLLI = ("Order", [["Code", "Item", "Arrived"], ["CS-101", "Bowls", None], ["CS-115", "Jars", None]])
LAGER = ("Lager", [["Artikel", "Regal", "Menge"], ["Schrauben", "A", None], ["Dübel", "B", None]])
QUOTE = ("Cuotas", [["Nombre", "Grupo", "Pagado"], ["García Ana", "A", None], ["Ruiz Leo", "B", None]])
VERSE = ("Feuille", [["Nom", "Ville", "Versé"], ["Dupont Marie", "Lyon", None], ["Martin Luc", "Nice", None]])
ACQUA = ("Acqua", [["Interno", "Condomino", "Consumo"], [1, "Famiglia Verdolini", None], [2, "Famiglia Bini", None]])
MEZZI = ("Flotta", [["Furgone", "Targa", "Chilometri"], ["Il bianco", "AB123CD", 98000], ["Il rosso", "EF456GH", 120000]])
ORARI = ("Corsi", [["Corso", "Giorno", "Ora"], ["Yoga", "lunedì", "18:30"], ["Pilates", "martedì", "19:00"]])
NUMERI = "103,30 138 213 8 41 12 60 40 25 30 120400 4"
for che, chiesto, nome, foglio, cerca, testo, dopo in (
    ("la riga intera nella casella del nome", RIEMPI, "soldi.xlsx", SOLDI, "Mercato", "Mercato | 113.3 | 103.30", (2, 2, 103.3)),
    ("il valore prima della nota", RIEMPI, "soldi.xlsx", SOLDI, "gettoniera nuova", "138.00 | gettoniera nuova", (1, 2, 138)),
    ("cerca una riga che nel file non c'e'", RIEMPI, "soldi.xlsx", SOLDI, "Ospedale | 203", "Ospedale | 203 | 213.00", (3, 2, 213)),
    ("e al posto della nota", RIEMPI, "soldi.xlsx", SOLDI, "Cartiera | 112.2 | gettoniera nuova", "Cartiera | 112.2 | 138.00", (1, 2, 138)),
    ("con le tabulazioni", RIEMPI, "soldi.xlsx", SOLDI, "Mercato\t113,3", "Mercato\t113,3\t103,30", (2, 2, 103.3)),
    ("un pezzo sotto l'altro", RIEMPI, "soldi.xlsx", SOLDI, "Mercato", "Mercato\n113,3\n103,30", (2, 2, 103.3)),
    ("la casella del numero", RIEMPI, "soldi.xlsx", SOLDI, "112.2", "112.2 | 138.00", (1, 2, 138)),
    ("le barrette da tutte e due le parti", RIEMPI, "soldi.xlsx", SOLDI, "Mercato", "| Mercato | 113,30 € | 103,30 € |", (2, 2, 103.3)),
    ("la cantina, la riga intera", BEVE, "cantina.xlsx", CANTINA, "Morellino | 2019 | Toscana | 6 | 11.5 | B1", "Morellino | 2019 | Toscana | 4 | 11.5 | B1", (2, 3, 4)),
    ("la cantina, dal nome", BEVE, "cantina.xlsx", CANTINA, "Vermentino", "Vermentino | C2", (3, 5, "C2")),
    ("senza dire che cosa cerca", BEVE, "cantina.xlsx", CANTINA, "", "Vermentino | 2023 | Sardegna | 3 | 10.5 | C2", (3, 5, "C2")),
    ("la maestra", "Metti in compiti.xlsx, nei Documenti, i voti che ho scritto negli appunti: riempi la colonna Voto", "compiti.xlsx", CLASSE, "Verdolini Marta", "Verdolini Marta | frazioni | 8", (1, 2, 8)),
    ("le allergie", "Completa la colonna Allergie di elenco.xlsx, nei Documenti: Marta è allergica al latte", "elenco.xlsx", VOLTI, "Marta", "Marta | 2A | latte", (1, 2, "latte")),
    ("il condominio", "Riempi la colonna Consumo di acqua.xlsx, nei Documenti, coi numeri degli appunti", "acqua.xlsx", ACQUA, "Famiglia Bini", "2 | Famiglia Bini | 41", (2, 2, 41)),
    ("i furgoni", "Il rosso adesso ha 120400 chilometri: scrivilo in flotta.xlsx, che sta nei Documenti", "flotta.xlsx", MEZZI, "EF456GH | 120000", "EF456GH | 120400", (2, 2, 120400)),
    ("il telefono di un socio", "Serra ha cambiato numero, adesso è 333 5550377: aggiorna soci.xlsx nei Documenti", "soci.xlsx", SOCI, "Serra Nino", "Serra Nino | 333 5550377", (2, 3, "333 5550377")),
    ("l'ora del corso", "Pilates si sposta alle 20:00: cambialo in corsi.xlsx, nei Documenti", "corsi.xlsx", ORARI, "Pilates", "Pilates | martedì | 20:00", (2, 2, "20:00")),
    ("in inglese", "Fill in the Arrived column of order.xlsx, in my Documents, from my notes", "order.xlsx", COLLI, "CS-115", "CS-115 | Jars | 60", (2, 2, 60)),
    ("in tedesco", "Füll in lager.xlsx, in meinen Dokumenten, die Spalte Menge aus", "lager.xlsx", LAGER, "Dübel", "Dübel | B | 40", (2, 2, 40)),
    ("in francese", "Remplis la colonne Versé de cotisations.xlsx, dans mes Documents", "cotisations.xlsx", VERSE, "Martin Luc", "Martin Luc | 25", (2, 2, 25)),
    ("in spagnolo", "Rellena la columna Pagado de cuotas.xlsx, está en Documentos", "cuotas.xlsx", QUOTE, "Ruiz Leo | B", "Ruiz Leo | B | 30", (2, 2, 30)),
):
    prepara(nome, foglio, appunti=NUMERI)
    prima = dentro(nome)
    s, r, domande = cambia(chiesto, nome, cerca, testo, True)
    ver(r.startswith("NON CAMBIATO") and not domande and dentro(nome) == prima and len(pronte(r)) == 1 and pronte(r)[0]["che"] == "compila", f"si ferma: {che}", (r, domande))
    r = usa(s, "pc_foglio", **pronte(r)[0])
    adesso, (i, j, v) = dentro(nome), dopo
    adesso_senza, prima_senza = [[x for c, x in enumerate(q) if (k, c) != (i, j)] for k, q in enumerate(adesso)], [[x for c, x in enumerate(q) if (k, c) != (i, j)] for k, q in enumerate(prima)]
    letto = adesso[i][j]
    letto = f"{letto:%H:%M}" if isinstance(letto, datetime.time) else letto
    ver(letto == v and adesso_senza == prima_senza, f"e con quella chiamata cambia solo la casella giusta: {che}", (r, adesso))

# ---- due righe con lo stesso nome: non si sa quale, e non si inventa
prepara("cantina.xlsx", CANTINA)
s, r, domande = cambia(BEVE, "cantina.xlsx", "Morellino", "Morellino | 4")
ver(r.startswith("NON CAMBIATO") and not domande and not s.get("da_fare_lei") and "<le parole di quella riga>" in r and "Bottiglie" in r and dentro("cantina.xlsx") == [list(x) for x in CANTINA[1]], "«Morellino» c'e' due volte: si ferma, e quale riga lo dice lei", r)
s, r, domande = cambia(BEVE, "cantina.xlsx", "Morellino | 6", "Morellino | 4")
ver(r.startswith("NON CAMBIATO") and not s.get("da_fare_lei") and "riga 2" not in r and "B2" not in r, "anche se cerca la riga: ce ne sono due con sei bottiglie", r)
# ---- i nomi delle colonne ricopiati, il foglio intero, il Totale, righe nuove, una colonna nuova
prepara("soldi.xlsx", SOLDI)
for che, cerca, testo in (("i nomi delle colonne", "Trovati", "Trovati | Dovevano esserci | Note\nMacchinetta | Trovati | Dovevano esserci | Note"), ("una riga e i nomi delle colonne", "Mercato", "Mercato | 113.3\nMacchinetta | Trovati | Dovevano esserci | Note"), ("il Totale", "Totale", "Totale | 566,5 | 592,3"),
                          ("un numero che non torna con quello scritto", "Mercato", "Mercato | 120 | 103,30")):
    s, r, domande = cambia(RIEMPI, "soldi.xlsx", cerca, testo)
    c = pronte(r)
    ver(r.startswith("NON CAMBIATO") and not domande and not s.get("da_fare_lei") and [q["Macchinetta"] for q in c[0]["righe"]] == ["Cartiera", "Mercato", "Ospedale", "Stazione"] and all(q["Dovevano esserci"] == "…" for q in c[0]["righe"]), f"{che}: la chiamata con le righe da riempire, senza valori inventati", r)
s, r, domande = cambia(RIEMPI, "soldi.xlsx", "Macchinetta", "Macchinetta | Trovati | Dovevano esserci\n---|---|---\nCartiera | 112,2 | 138\nMercato | 113,3 | 103,3\nOspedale | 203 | 213\nStazione | 138 | 138")
ver(pronte(r)[0]["righe"] == [{"Macchinetta": n, "Dovevano esserci": v} for n, v in (("Cartiera", "138"), ("Mercato", "103,3"), ("Ospedale", "213"), ("Stazione", "138"))], "il foglio intero riscritto in una casella: ogni valore alla sua riga", r)
prepara("soci.xlsx", SOCI)
s, r, domande = cambia("Aggiungi a soci.xlsx, nei Documenti, Testa Bruno, nato il 14/02/1956, telefono 333 5550341, tessera 46", "soci.xlsx", "45 | Serra Nino | 1953-05-02 00:00:00 | 333 5550312", "45 | Serra Nino | 1953-05-02 00:00:00 | 333 5550312\n46 | Testa Bruno | 14/02/1956 | 333 5550341")
ver(r.startswith("NON CAMBIATO") and not domande and pronte(r)[0]["che"] == "aggiungi" and pronte(r)[0]["righe"] == [{"Tessera": "46", "Cognome e nome": "Testa Bruno", "Nato il": "14/02/1956", "Telefono": "333 5550341"}] and not s.get("da_fare_lei"), "una riga nuova scritta sotto all'ultima: «aggiungi»", r)
r = usa(s, "pc_foglio", **pronte(r)[0])
ver(dentro("soci.xlsx")[-1] == [46, "Testa Bruno", datetime.datetime(1956, 2, 14), "333 5550341"], "e la riga nuova c'e', ogni cosa al suo posto", (r, dentro("soci.xlsx")))
prepara("soci.xlsx", SOCI)
s, r, domande = cambia("Aggiungi una colonna «Pagato» a soci.xlsx, che sta nei Documenti", "soci.xlsx", "Telefono", "Telefono | Pagato")
ver(r.startswith("NON CAMBIATO") and not domande and pronte(r)[0]["che"] == "colonna", "una colonna nuova non si scrive accanto al nome di un'altra", r)
prepara("due.xlsx", ("Novembre", SOLDI[1]), SOLDI)
s, r, domande = cambia(RIEMPI.replace("soldi.xlsx", "due.xlsx, foglio Dicembre"), "due.xlsx", "Mercato | 113,3", "Mercato | 113,3 | 103,30")
ver(r.startswith("NON CAMBIATO") and not s.get("da_fare_lei"), "due fogli uguali: non si dice quale", r)
prepara("due.xlsx", ("Listino", [["Bevanda", "Prezzo"], ["Tè", 0.5]]), SOLDI)
s, r, domande = cambia(RIEMPI.replace("soldi.xlsx", "due.xlsx"), "due.xlsx", "Mercato", "Mercato | 113,3 | 103,30")
ver(pronte(r)[0].get("foglio") == "Dicembre", "due fogli diversi: si dice quale", r)

# ---- l'app la fa da sola se l'AI chiude senza rifarla, e solo quando ogni pezzo ha il suo posto
prepara("soldi.xlsx", SOLDI, appunti="Mercato: 103,30")
F = "Documenti/soldi.xlsx"
r, volte = jack("In appunti.txt c'è quanto doveva esserci al Mercato. Scrivilo nella colonna «Dovevano esserci» di soldi.xlsx: stanno tutti e due nei Documenti.", [("pc_file_cambia", {"azione": "cambia_testo", "file": F, "cerca": "Mercato", "testo": "Mercato | 113.3 | 103.30"})],
                "Fatto: al Mercato dovevano esserci 103,30 euro.", "Fatto: al Mercato dovevano esserci 103,30 euro.")
ver(dentro("soldi.xlsx")[2] == ["Mercato", 113.3, 103.3, None] and not DOMANDE and "Dovevano esserci" not in str(dentro("soldi.xlsx")[1:]), "la richiesta intera: il valore finisce nella sua casella, senza domande all'utente", (r["reply"], r["azioni"], dentro("soldi.xlsx")))

# ---- quello che resta un cambio di parole
TURNI = ("Turni", [["Giorno", "Mattina", "Pomeriggio"], ["Lunedì", "Marta", "Ugo"], ["Martedì", "Anna", None], ["Mercoledì", "Lun | Mar", None]])
LISTINO = ("Listino", [["Listino 2025", None, None], [None, None, None], ["Dolce", "Prezzo", "Note"], ["Crostata", 12, "senza latte"], ["Sacher", 20, None]])
for che, chiesto, nome, foglio, cerca, testo in (
    ("una nota su due righe", "In soldi.xlsx, nei Documenti, aggiungi alla nota dell'Ospedale che bisogna citofonare", "soldi.xlsx", SOLDI, "piano terra", "piano terra\ncitofonare Verdolini"),
    ("due nomi nello stesso turno", "In turni.xlsx, nei Documenti, lunedì mattina c'è anche Luca insieme a Marta", "turni.xlsx", TURNI, "Marta", "Marta | Luca"),
    ("due nomi, uno sotto l'altro", "In turni.xlsx, nei Documenti, lunedì mattina c'è anche Luca insieme a Marta", "turni.xlsx", TURNI, "Marta", "Marta\nLuca"),
    ("una casella che le barrette le ha", "In turni.xlsx, nei Documenti, aggiungi anche mercoledì mattina", "turni.xlsx", TURNI, "Lun | Mar", "Lun | Mar | Mer"),
    ("le ha scritte lui", "In soldi.xlsx, nei Documenti, al posto di Mercato scrivi «Mercato | 24 ore»", "soldi.xlsx", SOLDI, "Mercato", "Mercato | 24 ore"),
    ("le vuole nella stessa casella", "In soci.xlsx, nei Documenti, metti il telefono di Serra nella stessa casella del nome", "soci.xlsx", SOCI, "Serra Nino", "Serra Nino\n333 5550312"),
    ("con l'a capo, l'ha chiesto lui", "In soci.xlsx, nei Documenti, dopo Serra Nino vai a capo e scrivi il telefono", "soci.xlsx", SOCI, "Serra Nino", "Serra Nino\n333 5550312"),
    ("in inglese, nella stessa casella", "In soci.xlsx, in Documents, put the phone in the same cell as Serra's name", "soci.xlsx", SOCI, "Serra Nino", "Serra Nino\n333 5550312"),
    ("il titolo su due righe", "In listino.xlsx, nei Documenti, sotto al titolo scrivi che i prezzi sono con l'IVA, e metti 2026", "listino.xlsx", LISTINO, "Listino 2025", "Listino 2026\nprezzi con l'IVA"),
    ("un nome piu' lungo", "In soldi.xlsx, nei Documenti, chiama il Mercato «Mercato coperto»", "soldi.xlsx", SOLDI, "Mercato", "Mercato coperto"),
    ("una nota con la barretta", "In listino.xlsx, nei Documenti, la crostata è anche senza uova", "listino.xlsx", LISTINO, "senza latte", "senza latte | senza uova"),
    ("la barretta e un nome di posto", "In soldi.xlsx, nei Documenti, la Stazione adesso è anche la Metro", "soldi.xlsx", SOLDI, "Stazione", "Stazione | Metro"),
):
    prepara(nome, foglio)
    s, r, _domande = cambia(chiesto, nome, cerca, testo)
    ver(not r.startswith("NON CAMBIATO") and "Cambiato" in r and testo in [str(x) for q in dentro(nome) for x in q], f"passa: {che}", (r, dentro(nome)))
# ---- se non era sicuro, e l'AI insiste, passa; se era una riga di sicuro no
prepara("soldi.xlsx", SOLDI)
s, r, domande = cambia("In soldi.xlsx, nei Documenti, l'Ospedale adesso è al 2", "soldi.xlsx", "Ospedale", "Ospedale | 2", volte=2)
ver("Cambiato" in r and dentro("soldi.xlsx")[3][0] == "Ospedale | 2", "al dubbio si ferma una volta sola", r)
prepara("soldi.xlsx", SOLDI)
s, r, domande = cambia(RIEMPI, "soldi.xlsx", "Mercato", "Mercato | 113.3 | 103.30", volte=3)
ver(r.startswith("NON CAMBIATO") and not domande, "due caselle ricopiate insieme non passano mai", r)
# ---- Word e i testi: li' le barrette le capisce il computer, e non si guarda
for file in ("lettera.docx", "elenco.txt", "elenco.csv", "conti.ods", ["a.xlsx", "b.xlsx"], None, 5, []):
    ver(C.da_guardare({"file": file, "cerca": "Mercato", "testo": "Mercato | 1 | 2"}, RIEMPI) is False, f"non si guarda: {file}")
ver(C.da_guardare({"file": ["Documenti/a.xlsx"], "cerca": "Mercato", "testo": "Mercato | 1"}, RIEMPI) and not C.da_guardare({"file": "a.xlsx", "cerca": "a | b"}, RIEMPI) and not C.da_guardare({"file": "a.xlsx", "cerca": "Mercato", "testo": "Mercato nuovo"}, RIEMPI), "si guardano solo i fogli, e solo con qualcosa da dividere")
# ---- un foglio che non si legge resta al computer
pulita()
(DOC / "rotto.xlsx").write_bytes(b"non e' un foglio")
s = stato(RIEMPI)
r = usa(s, azione="cambia_testo", file="Documenti/rotto.xlsx", cerca="Mercato", testo="Mercato | 1 | 2")
ver("finirebbe tutto" not in r, "un foglio rovinato: lo dice il computer", r)

# ---- veloce
grande = libro(("A", [["Codice", "Nome", "Arrivati", "Quando"], *[[f"CS-{i}", f"Verdolini {i}", i, None] for i in range(4_000)]]))
t0 = time.process_time()
r = C._giudica({"file": ["x.xlsx"], "cerca": "CS-3000", "testo": "\n".join(f"CS-{i} | Verdolini {i} | {i + 1}" for i in range(3000, 3060))}, grande, "x.xlsx", "Riempi la colonna Quando di x.xlsx")
ver(r.get("sicura") and time.process_time() - t0 < 8, "quattromila righe, sessanta insieme", time.process_time() - t0)
piccolo = libro(SOLDI)
for storto in ("|" * 15_000, "a|" * 7_000, "Mercato | " * 1_900, "\n|\n" * 4_000, "- | " * 4_000, "1 " * 7_000 + "|", "\t" * 15_000 + "x", "Mercato" + "\n" * 9_000 + "| 3"):
    t0 = time.process_time()
    a = {"file": ["x.xlsx"], "cerca": "Mercato", "testo": storto}
    if C.da_guardare(a, "una " * 1_500):
        C._giudica(a, piccolo, "x.xlsx", "Riempi la colonna «Dovevano esserci» di x.xlsx")
    ver(time.process_time() - t0 < 1.5, f"veloce: {storto[:12]!r}", time.process_time() - t0)
fine()
