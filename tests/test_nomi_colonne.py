"""«prezzo_finan», «importo_tot», «dataNascita»: in un foglio nuovo i nomi delle colonne li legge una persona (app/nomi_colonne.py, 26/12/2026). Niente AI, niente rete; il foglio intero nasce in una casa finta."""
import copy
import time

import casa_finta as C
import openpyxl
from app import nomi_colonne as N

ver = C.ver
AMBRA = ("Nei Documenti c'è la cartella Portoncino, coi preventivi. Con quelli ancora validi fammi un foglio Excel, salvato in Portoncino: la ditta, il prezzo finito, cioè col montaggio e l'IVA, e fino a quando vale, dal meno caro al più caro.")

# ---- la richiesta, i nomi scritti dall'AI, come si leggono
for chiesto, prima, dopo in (
        (AMBRA, ["ditta", "prezzo_finan", "scade"], ["Ditta", "Prezzo finito", "Scade"]),
        ("Fammi un Excel con le spese di dicembre: il negozio, la data e l'importo totale", ["negozio", "data", "importo_tot"], ["Negozio", "Data", "Importo totale"]),
        ("Segna in un foglio i ragazzi della squadra: nome, data di nascita e la quota pagata", ["nome", "data_di_nasc", "quota_pag"], ["Nome", "Data di nascita", "Quota pagata"]),
        ("Mi fai una tabella Excel del magazzino? Articolo, quantità e scaffale", ["articolo", "quantita_rim", "scaffale"], ["Articolo", "Quantità rim", "Scaffale"]),
        ("Crea un foglio coi clienti: ragione sociale, partita IVA, telefono e città", ["ragione_sociale", "partita_IVA", "tel", "citta"], ["Ragione sociale", "Partita IVA", "Telefono", "Città"]),
        ("Un Excel con gli alunni della terza, l'età e il numero di telefono dei genitori", ["alunno", "eta", "num_tel"], ["Alunno", "Età", "Numero telefono"]),
        ("Fammi il registro delle ore del cantiere: operaio, giorno, ore lavorate", ["operaio", "giorno", "ore_lavor"], ["Operaio", "Giorno", "Ore lavorate"]),
        ("Prepara un foglio Excel coi libri della biblioteca: titolo, autore, anno di pubblicazione", ["titolo", "autore", "annoPubblicazione"], ["Titolo", "Autore", "Anno pubblicazione"]),
        ("Mettimi in un Excel i pazienti di oggi con l'orario della visita e il codice fiscale", ["paziente", "orario_visita", "cod_fiscale"], ["Paziente", "Orario visita", "Codice fiscale"]),
        ("Voglio un foglio con le bottiglie della cantina, il vitigno e la capacità", ["bottiglia", "vitigno", "capacita_litri"], ["Bottiglia", "Vitigno", "Capacità litri"]),
        ("Make me an Excel sheet with the invoices: supplier, due date and unit price", ["supplier", "due_date", "unit_price"], ["Supplier", "Due date", "Unit price"]),
        ("Put the guests in a spreadsheet with table number and dietary needs", ["guest_name", "table_num", "diet"], ["Guest name", "Table num", "Diet"]),
        ("Fammi un foglio con gli atleti della società sportiva e la quota", ["atleta", "sport", "quota_anno"], ["Atleta", "Sport", "Quota anno"])):
    ver(N.corretti(prima, chiesto) == dopo, f"{prima} -> {dopo}", N.corretti(prima, chiesto))

# ---- dove non si tocca niente
for che, chiesto, nomi in (
        ("vanno gia' bene", AMBRA, ["Ditta", "Prezzo finito", "Scadenza"]), ("minuscoli, ma si leggono", AMBRA, ["ditta", "prezzo finito", "scadenza"]),
        ("li ha detti proprio cosi'", "Fammi un Excel con le colonne nome_file e data_scatto", ["nome_file", "data_scatto"]), ("li ha detti con la maiuscola in mezzo", "Le colonne sono codiceArticolo e prezzo", ["codiceArticolo", "prezzo"]),
        ("e' da importare", "Fammi un Excel da importare nel gestionale, con codice e prezzo", ["cod_articolo", "prezzo_netto"]), ("e' per il sito", "Un foglio coi prodotti da caricare sul sito", ["product_id", "price_eur"]),
        ("e' per un database", "Prepara la tabella per il database dei soci", ["id_socio", "data_iscrizione"]), ("in English, to import", "An Excel file to import into the CRM", ["first_name", "last_name"]),
        ("nomi di cose, non parole unite", "Un foglio coi telefoni usati", ["iPhone", "eBay", "kWh", "WhatsApp"]), ("nessun nome", AMBRA, ["", None, 3]), ("due diventerebbero uguali", "Un foglio col prezzo finito", ["prezzo_finito", "prezzo finito"]),
        ("una riga di numeri", AMBRA, [1, 2.5, 3])):
    ver(N.corretti(nomi, chiesto) is None, f"non si tocca: {che}", N.corretti(nomi, chiesto))

# ---- tutto il foglio
R = [["Serramenti Pontelungo", "1.551,00", "31/03/2027"], ["Serramenti Acquachiara", "1.620,00", "31/03/2027"], ["Infissi Verdalba", "1.780,00", "28/02/2027"]]
a = {"formato": "excel", "titolo": "Preventivi", "fogli": [{"nome": "Preventivi", "righe": [["ditta", "prezzo_finan", "scade"], *R]}]}
com_era = copy.deepcopy(a)
b, nota = N.nel_foglio(a, AMBRA)
ver(b["fogli"] == [{"nome": "Preventivi", "righe": [["Ditta", "Prezzo finito", "Scade"], *R]}] and "«Ditta», «Prezzo finito», «Scade»" in nota and a == com_era, "cambia solo la riga dei nomi, e l'AI sa come si chiamano", (b, nota))
b, _n = N.nel_foglio({"formato": "xlsx", "titolo": "x", "tabella": [["ditta", "prezzo_finan"], *[r[:2] for r in R]]}, AMBRA)
ver(b["fogli"][0]["righe"][0] == ["Ditta", "Prezzo finito"] and "tabella" not in b, "anche se le righe stavano in «tabella»", b)
for che, a in (("un Word", {"formato": "word", "titolo": "x", "tabella": [["ditta", "prezzo_finan"], *R]}), ("una formula chiama la colonna per nome", {"formato": "excel", "titolo": "x", "tabella": [["prezzo_unit", "quantita", "totale"], [2, 3, "=prezzo_unit*quantita"]]}),
               ("solo i nomi, senza righe", {"formato": "excel", "titolo": "x", "tabella": [["ditta", "prezzo_finan"]]}), ("vuoto", {"formato": "excel"}), ("storto", {"formato": "excel", "fogli": "boh"}), ("senza formato", {})):
    ver(N.nel_foglio(a, AMBRA) == (a, ""), f"resta com'e': {che}", N.nel_foglio(a, AMBRA))
C.pulita()
r, volte = C.jack("Fammi un foglio Excel coi preventivi: la ditta, il prezzo finito e fino a quando vale. Pontelungo 1.551,00 fino al 31/03/2027, Acquachiara 1.620,00 fino al 31/03/2027", [("crea_file", {"formato": "excel", "titolo": "Preventivi", "fogli": [{"nome": "Preventivi", "righe": [["ditta", "prezzo_finan", "scade"], *R[:2]]}]})], "Ecco il foglio.")
fatti = [[c.value for c in openpyxl.load_workbook(p).active[1]] for p in C.BASE.rglob("*.xlsx")]
ver(fatti == [["Ditta", "Prezzo finito", "Scade"]] and any("I nomi delle colonne li ho scritti per esteso" in str(m.get("content")) for m in volte[-1]), "il foglio vero, sul computer", (fatti, r["reply"][:200]))

# subito dopo aggiunge una riga coi nomi che aveva scritto lui: quelle di prima restano, e sa come si chiamano le colonne
C.pulita()
CH = "Fammi un foglio Excel coi preventivi: la ditta, il prezzo finito e fino a quando vale. Pontelungo 1.551,00 fino al 31/03/2027, Acquachiara 1.620,00 fino al 31/03/2027, Verdalba 1.780,00 fino al 28/02/2027"
AGG = lambda come: [("pc_foglio", {"file": "Documenti/Preventivi.xlsx", "che": "aggiungi", "righe": [{come[0]: "Infissi Verdalba", come[1]: "1.780,00", come[2]: "28/02/2027"}]})]  # noqa: E731
r, volte = C.jack(CH, [("crea_file", {"formato": "excel", "titolo": "Preventivi", "fogli": [{"nome": "Preventivi", "righe": [["ditta", "prezzo_finan", "scade"], *R[:2]]}]})], AGG(("ditta", "prezzo_finan", "scade")), AGG(("Ditta", "Prezzo finito", "Scade")), "Ecco il foglio.")
dentro = {p.name: [[str(c.value)[:12] for c in x][0] for x in openpyxl.load_workbook(p).active.iter_rows()] for p in C.BASE.rglob("*.xlsx")}
ver(dentro == {"Preventivi.xlsx": ["Ditta", "Serramenti P", "Serramenti A", "Infissi Verd"]} and any("la colonna «prezzo_finan» non c'e'. Le colonne sono: A «Ditta», B «Prezzo finito»" in str(m.get("content")) for m in volte[-1]), "coi nomi di prima si ferma, e le righe che c'erano restano", (dentro, [str(m["content"])[:300] for m in volte[-1] if m["role"] == "tool"]))

# ---- niente rallenta
for storto in (["a_" * 20], ["_" * 40, "a_b"], ["aB" * 20, "x_y"], ["a_b"] * 400, [["a_b"], {"a": 1}]):
    prima = time.time()
    N.corretti(storto, "prezzo " * 20_000), N.nel_foglio({"formato": "excel", "tabella": [storto, storto]}, "import " * 20_000)
    ver(time.time() - prima < 1.5, f"nomi storti: {str(storto)[:30]}", time.time() - prima)
C.fine()
