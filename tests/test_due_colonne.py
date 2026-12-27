"""«Riempi la colonna «Dovevano esserci» e dimmi quali macchinette non tornano»: il confronto fra due colonne lo fa il codice (app/due_colonne.py, 26/12/2026).

Un'AI vera, col foglio davanti: «Cartiera 112,20 diverso da 113,30», «Mercato e Municipio tornano», e un'altra volta «tornano tutte: il totale è uguale». File veri in una casa finta, AI finta. Nomi e numeri inventati."""
import datetime
import time

from casa_finta import DOC, fine, jack, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

from openpyxl import Workbook, load_workbook

from app import due_colonne as D, note_tradotte

CHIESTO = ("Ho fatto il giro delle macchinette del caffè. In giro di dicembre.txt c'è quello che ha venduto ognuna, coi prezzi; in soldi.xlsx ci sono i soldi che ci ho trovato dentro. Stanno tutti e due nei Documenti, cartella Macchinette. "
           "Riempimi la colonna «Dovevano esserci», il resto del foglio non toccarlo, e alla fine dimmi quali macchinette non tornano.")
TROVATI = {"Cartiera": 112.2, "Mercato": 113.3, "Municipio": 73, "Ospedale": 203, "Stazione": 138, "Tribunale": 82}
GIUSTI = {**TROVATI, "Mercato": 103.3, "Ospedale": 213}
NOTE = {"Cartiera": "gettoniera nuova", "Ospedale": "piano terra"}


def foglio(testa, righe, dove, nome="Dicembre", sopra=(), altri=()):
    dove.parent.mkdir(parents=True, exist_ok=True)
    w = Workbook()
    w.active.title = nome
    for r in (*sopra, testa, *righe):
        w.active.append(list(r))
    for n, rr in altri:
        f = w.create_sheet(n)
        for r in rr:
            f.append(list(r))
    w.save(dove)


def macchinette():
    pulita()
    foglio(["Macchinetta", "Trovati", "Dovevano esserci", "Note"], [[k, v, None, NOTE.get(k)] for k, v in TROVATI.items()] + [["Totale", "=SUM(B2:B7)", "=SUM(C2:C7)", None]], DOC / "Macchinette" / "soldi.xlsx")
    (DOC / "Macchinette" / "giro di dicembre.txt").write_text("GIRO DI DICEMBRE\r\n", encoding="utf-8")


def riempi(valori=GIUSTI, colonna="Dovevano esserci"):
    return [("pc_foglio", {"file": "Documenti/Macchinette/soldi.xlsx", "che": "compila", "righe": [{"Macchinetta": k, colonna: v} for k, v in valori.items()]})]


LEGGE = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/Macchinette/giro di dicembre.txt", "Documenti/Macchinette/soldi.xlsx"]})]


def esiti(v):
    return [x for m in v[-1] if m["role"] == "tool" and "Riempite" in (x := str(m["content"]))]   # il testo l'ha gia' letto l'app, prima


# ================================================================ 1. la richiesta intera
macchinette()
r, v = jack(CHIESTO, riempi(), "Ho riempito la colonna. Tornano tutte: il totale è 721,50 in tutti e due i casi.", "Non tornano l'Ospedale (mancano 10 euro) e il Mercato (10 euro in più). Le altre tornano.")
e = esiti(v)[0]
ver("CONFRONTO" in e and "Mercato (113,30 e 103,30: 10 in piu')" in e and "Ospedale (203 e 213: 10 in meno)" in e and "Uguali le altre 4: Cartiera, Municipio, Stazione, Tribunale" in e, "il confronto e' gia' nell'esito, riga per riga", e)
ver("721,50, solo perche' le differenze si compensano" in e and "Totale (" not in e, "il Totale non e' una riga, e i due totali uguali non ingannano", e)
ver(len(v) == 3 and "Ospedale" in str(v[-1][-1]["content"]) and r["reply"].startswith("Non tornano l'Ospedale"), "«tornano tutte» torna indietro coi nomi giusti, e l'AI corregge", (len(v), r["reply"]))
ver("Attenzione" not in r["reply"], "e sotto non serve niente", r["reply"])
macchinette()
r, v = jack(CHIESTO, riempi(), "Non tornano Cartiera (112,20 € diverso da 113,30 €) e Stazione (138,00 € diverso da 138,50 €). Mercato e Municipio tornano.")
ver("Attenzione: nel foglio, fra «Trovati» e «Dovevano esserci», non tornano queste righe: «Mercato: 113,30 e 103,30», «Ospedale: 203 e 213». Le altre tornano." in r["reply"], "se insiste, chi non torna lo dice il codice", r["reply"])
macchinette()
r, v = jack(CHIESTO, riempi(), "Ho riempito la colonna. Non tornano l'Ospedale (dovevano esserci 213,00 euro e ce n'erano 203,00) e il Mercato (dovevano esserci 103,30 euro e ce n'erano 113,30). Le altre tornano.")
ver(len(v) == 2 and "Attenzione" not in r["reply"], "la risposta giusta passa al primo colpo", (len(v), r["reply"]))
macchinette()
r, v = jack("Sì, riempi la colonna e dimmi quali non tornano.", LEGGE, riempi(), "Tornano tutte.", prima=[{"role": "user", "content": CHIESTO}, {"role": "assistant", "content": "Vuoi che riempia la colonna «Dovevano esserci»?"}])
ver("«Ospedale: 203 e 213»" in r["reply"], "anche quando risponde a una domanda", r["reply"])
macchinette()
r, v = jack(CHIESTO.replace(", e alla fine dimmi quali macchinette non tornano", ""), riempi(), "Ho riempito la colonna.")
ver(len(v) == 2 and "CONFRONTO" not in esiti(v)[0], "se il confronto non l'ha chiesto, niente", esiti(v))
# corregge un numero: vale il confronto nuovo; torna indietro: non vale piu'
macchinette()
s = stato(CHIESTO)
leggi(s, **LEGGE[0][1])
e = usa(s, "pc_foglio", file="Documenti/Macchinette/soldi.xlsx", che="compila", righe=[{"Macchinetta": k, "Dovevano esserci": x} for k, x in {**GIUSTI, "Cartiera": 117.2}.items()])
ver("NON sono uguali 3: Cartiera (112,20 e 117,20: 5 in meno)" in e, "coi caffe' di prova contati ne risultano tre: e' quello che c'e' nel foglio", e)
e = usa(s, "pc_foglio", file="Documenti/Macchinette/soldi.xlsx", che="scrivi", quale="Cartiera", colonna="Dovevano esserci", valore=112.2)
ver("NON sono uguali 2: Mercato" in e and not D.a_mente(s, CHIESTO, "Non tornano Ospedale e Mercato."), "corretta la Cartiera, il confronto e' rifatto", e)
usa(s, "pc_file_cambia", azione="annulla")
ver(not s.get("due_colonne") and not D.a_mente(s, CHIESTO, "Tornano tutte."), "dopo «annulla» quello di prima non vale piu'", s.get("due_colonne"))
# una casella per volta: finche' e' quasi tutta vuota non si dice niente
macchinette()
s = stato(CHIESTO)
e = [usa(s, "pc_foglio", file="Documenti/Macchinette/soldi.xlsx", che="scrivi", quale=k, colonna="Dovevano esserci", valore=x) for k, x in GIUSTI.items()]
ver("CONFRONTO" not in e[0] and "NON sono uguali 2" in e[-1], "una casella alla volta: il confronto arriva quando ce n'e' abbastanza", (e[0], e[-1]))
ver(load_workbook(DOC / "Macchinette" / "soldi.xlsx")["Dicembre"]["C8"].value == "=SUM(C2:C7)", "e il foglio non lo tocca")


# ================================================================ 2. altri mestieri, altre parole
def confronta(chiesto, testa, righe, scritta, **a):
    s = {}
    return s, D.confronta(s, "x.xlsx", [("Foglio1", testa, [list(r) for r in righe])], {"che": "compila", "righe": [{testa[0]: righe[0][0], scritta: 1}] if scritta else [], **a}, "", chiesto)


SI = {
    "magazzino": ("Riempi la colonna Arrivati con le bolle e dimmi dove non coincidono con gli ordinati", ["Codice", "Articolo", "Ordinati", "Arrivati", "Prezzo"], [["A1", "Viti", 100, 100, 3.5], ["B2", "Dadi", 200, 180, 2.1], ["C3", "Rondelle", 50, 50, 1]], "Arrivati", "Dadi (180 e 200: 20 in meno)"),
    "quote": ("Compila «Versato» coi bonifici dell'estratto conto e fammi sapere chi ha versato meno della quota", ["Socio", "Quota", "Versato"], [["Verdolini Mario", 50, 50], ["Rossetti Anna", 50, 30], ["Fontana Ugo", 50, 0]], "Versato", "Rossetti Anna (30 e 50: 20 in meno); Fontana Ugo (0 e 50: 50 in meno)"),
    "inventario": ("Metti in «Contati» i numeri del foglio che ho fotografato e segnalami le differenze con la giacenza", ["Prodotto", "Giacenza", "Contati"], [["Pasta 500 g", 40, 40], ["Riso 1 kg", 22, 19], ["Olio 1 l", 12, 13]], "Contati", "Riso 1 kg"),
    "budget in inglese": ("Fill in the Actual column from the receipts and tell me which ones don't match the budget", ["Item", "Budget", "Actual"], [["Venue", 1200, 1200], ["Catering", 800, 950.5], ["Flowers", 150, 150]], "Actual", "Catering (950,50 e 800: 150,50 in piu')"),
    "ore": ("Inserisci le ore dei cartellini nella colonna Ore fatte e dimmi chi ne ha fatte meno di quelle del contratto", ["Dipendente", "Ore da contratto", "Ore fatte"], [["Giulia", 80, 76.5], ["Marco", 40, 40], ["Sara", 60, 62]], "Ore fatte", "Giulia (76,5 e 80: 3,5 in meno)"),
    "viaggi": ("Segna i km del contachilometri e dimmi in quali viaggi c'è una differenza con quelli dichiarati", ["Viaggio", "Km dichiarati", "Km contachilometri"], [["Latina", 82, 82], ["Terracina", 60, 71], ["Fondi", 98, 98]], "Km contachilometri", "Terracina"),
    "cassa": ("Riporta gli incassi della cassa e controlla se sono uguali a quelli del registratore", ["Giorno di dicembre", "Registratore", "Cassa"], [["lunedì 14", 412.5, 412.5], ["martedì 15", 380, 375], ["mercoledì 16", 405.2, 405.2]], "Cassa", "martedì 15"),
    "condominio": ("Completa la colonna «Da pagare» coi millesimi e dimmi se quadra con quello che hanno pagato", ["Interno", "Condomino", "Pagato", "Da pagare"], [[1, "Verdolini", 120, 120], [2, "Bianchini", 100, 115.75], [3, "Ricci", 98.3, 98.3]], "Da pagare", "Bianchini (100 e 115,75: 15,75 in meno)"),
    "farmacia": ("Aggiorna le rimanenze dal foglio di ieri e dimmi quali prodotti sono sotto la scorta minima", ["Prodotto", "Scorta minima", "Rimanenze"], [["Cerotti", 10, 24], ["Garze", 20, 12], ["Guanti", 30, 31]], "Rimanenze", "Garze (12 e 20: 8 in meno)"),
    "tedesco": ("Fülle die Spalte Geliefert aus und sag mir, welche Mengen nicht übereinstimmen", ["Artikel", "Bestellt", "Geliefert"], [["Schrauben", 100, 90], ["Muttern", 50, 50]], "Geliefert", "Schrauben"),
    "francese": ("Remplis la colonne Payé et dis-moi si ça correspond au montant dû, et où il y a des écarts", ["Client", "Montant dû", "Payé"], [["Dupont", 90, 90], ["Martin", 75, 57]], "Payé", "Martin"),
    "spagnolo": ("Rellena la columna Recibido y dime cuáles no coinciden con lo pedido", ["Producto", "Pedido", "Recibido"], [["Tornillos", 100, 100], ["Tuercas", 60, 50]], "Recibido", "Tuercas"),
    "portoghese": ("Preenche a coluna Recebido e diz-me quais não batem com a encomenda", ["Produto", "Encomendado", "Recebido"], [["Parafusos", 100, 100], ["Porcas", 60, 50]], "Recebido", "Porcas"),
    "i numeri scritti come testo": ("Riempi Incassato e dimmi se i conti tornano", ["Cliente", "Fatturato", "Incassato"], [["Alfa", "1.200,00 €", 1200], ["Beta", "350,50 €", "350,50 €"], ["Gamma", "90 €", 80]], "Incassato", "Gamma (80 e 90: 10 in meno)"),
    "due righe con lo stesso nome": ("Riempi Pagato e dimmi quali non tornano", ["Data", "Cliente", "Dovuto", "Pagato"], [[datetime.datetime(2026, 12, 3), "Ricci", 50, 50], [datetime.datetime(2026, 12, 9), "Ricci", 50, 45], [datetime.datetime(2026, 12, 9), "Lodi", 30, 30]], "Pagato", "Ricci 9/12/2026 (45 e 50: 5 in meno)"),
    "coi giorni al posto dei nomi": ("Riempi Versato e dimmi in quali giorni non torna", ["Data", "Incasso", "Versato"], [[datetime.datetime(2026, 12, 3), 500, 500], [datetime.datetime(2026, 12, 4), 420, 400], [datetime.datetime(2026, 12, 5), 610, 610]], "Versato", "4/12/2026 (400 e 420: 20 in meno)"),
}
for nome, (chiesto, testa, righe, scritta, voluto) in SI.items():
    s, e = confronta(chiesto, testa, righe, scritta)
    ver(voluto in e, f"confronta: {nome}", (D.vuole(chiesto), e))

# ================================================================ 3. dove deve stare zitta
R3 = [["Viti", 100, 100], ["Dadi", 200, 180], ["Rondelle", 50, 50]]
NO = {
    "nessun confronto chiesto": ("Riempi la colonna Arrivati con le bolle", ["Articolo", "Ordinati", "Arrivati"], R3, "Arrivati"),
    "i ragazzi che tornano a casa": ("Riempi la colonna Quanti e segna quando tornano a casa i ragazzi", ["Classe", "Iscritti", "Quanti"], R3, "Quanti"),
    "chi torna in pullman": ("Riempi la colonna Posti con chi torna in pullman", ["Classe", "Iscritti", "Posti"], R3, "Posti"),
    "parole e non numeri": ("Riempi la colonna Telefono e dimmi chi manca", ["Nome", "Quota", "Telefono"], [["Ricci", 50, "333 5550134"], ["Lodi", 30, "333 5550138"]], "Telefono"),
    "il prezzo e la quantita'": ("Riempi la colonna Quantità dai documenti e dimmi quali non tornano", ["Articolo", "Prezzo", "Quantità"], [["Viti", 10, 10], ["Dadi", 8, 7], ["Rondelle", 5, 5]], "Quantità"),
    "le ore e il compenso": ("Riempi Compenso e dimmi se i conti tornano", ["Nome", "Ore", "Compenso"], [["Giulia", 10, 100], ["Marco", 12, 120], ["Sara", 8, 80]], "Compenso"),
    "la colonna e' gia' la differenza": ("Riempi la colonna Differenza e dimmi dove non tornano", ["Articolo", "Ordinati", "Arrivati", "Differenza"], [["Viti", 100, 100, 0], ["Dadi", 200, 180, -20]], "Differenza"),
    "tre colonne che vanno bene": ("Riempi Terzo e dimmi quali non tornano", ["Voce", "Primo", "Secondo", "Terzo"], [["A1x", 10, 10, 10], ["B2x", 20, 20, 21], ["C3x", 30, 31, 30]], "Terzo"),
    "«1.250» che puo' essere due numeri": ("Riempi Arrivati e dimmi quali non tornano", ["Articolo", "Ordinati", "Arrivati"], [["Farina", 1250, "1.250"], ["Zucchero", 10, 10], ["Sale", 5, 4]], "Arrivati"),
    "due righe uguali": ("Riempi Arrivati e dimmi quali non tornano", ["Articolo", "Ordinati", "Arrivati"], [["Viti", 10, 10], ["Viti", 20, 18]], "Arrivati"),
    "un'altra tabella sotto, coi suoi numeri": ("Riempi Arrivati e dimmi quali non tornano", ["Articolo", "Ordinati", "Arrivati"], [*R3, ["Materiale", "Comprati", "Usati"], ["Colla", 5, 3]], "Arrivati"),
    "codici e anni": ("Riempi la colonna Anno e dimmi quali non tornano", ["Libro", "Codice", "Anno"], [["La luna e i falò", 1950, 1950], ["Il nome della rosa", 1981, 1980]], "Anno"),
    "chi costa meno fra due preventivi": ("Confronta i due preventivi: riempi la colonna Ditta Verdi e dimmi chi costa meno", ["Voce", "Ditta Bianchi", "Ditta Verdi"], [["Porta", 300, 280], ["Finestra", 200, 210], ["Posa", 150, 160]], "Ditta Verdi"),
    "solo quelli sopra 10": ("Riempi Arrivati e dimmi quali sono più di 10", ["Articolo", "Ordinati", "Arrivati"], R3, "Prezzo"),
}
for nome, (chiesto, testa, righe, scritta) in NO.items():
    s, e = confronta(chiesto, testa, righe, scritta)
    ver(not e and not s.get("due_colonne"), f"zitta: {nome}", (D.vuole(chiesto), e))
for chiesto in ("A che ora torna mia sorella da scuola?", "Quando tornano i ragazzi dalla gita segnalo nel foglio", "Torna indietro di una pagina", "Metti il telefono nella casella corrispondente", "Fammi un quadro delle spese", "Scrivi nella riga che corrisponde al cliente",
                "Appendi i quadri in salotto", "Chi mi ha scritto oggi?", "Riempi la colonna Prezzo dal listino", "Colora di un colore diverso le righe pari", "Più di 10 pezzi mettili in rosso", "Fill in the phone numbers", "Aggiungi una riga in più"):
    ver(D.vuole(chiesto) in ("", "forse"), f"non e' un confronto: {chiesto}", D.vuole(chiesto))
for chiesto, come in (("dimmi quali non tornano", "diverse"), ("vedi se i conti tornano", "diverse"), ("controlla che torni tutto", "diverse"), ("dove c'è differenza?", "diverse"), ("quali sono diversi", "diverse"), ("elencami le differenze", "diverse"),
                      ("c'è qualcosa che non quadra?", "diverse"), ("do they match?", "diverse"), ("list the ones that don't add up", "diverse"), ("chi ha pagato meno del dovuto", "meno"), ("chi mi deve ancora dei soldi", "meno"), ("chi non ha ancora pagato tutto", "meno"),
                      ("quali sono sotto scorta", "meno"), ("dove abbiamo speso più del previsto", "piu"), ("quali hanno sforato il budget", "piu"), ("who paid less than they owed", "meno"), ("which ones are over budget", "piu")):
    ver(D.vuole(chiesto) == come, f"{come}: {chiesto}", D.vuole(chiesto))

# ================================================================ 4. che cosa dice la risposta
s, e = confronta(CHIESTO, ["Macchinetta", "Trovati", "Dovevano esserci", "Note"], [[k, TROVATI[k], GIUSTI[k], NOTE.get(k)] for k in TROVATI] + [["Totale", 721.5, 721.5, None]], "Dovevano esserci")
GIUSTE = [
    "Non tornano l'Ospedale e il Mercato.", "Le macchinette che non tornano sono due: Ospedale (mancano 10 euro) e Mercato (10 euro in più).", "Tornano tutte tranne Ospedale e Mercato.",
    "Stazione, Municipio, Cartiera e Tribunale tornano; Ospedale e Mercato no.", "- Stazione: ok\n- Municipio: ok\n- Ospedale: mancano 10,00 €\n- Cartiera: ok\n- Tribunale: ok\n- Mercato: 10,00 € in più",
    "Ho riempito la colonna. Non tornano:\n- Ospedale: dovevano esserci 213,00 €, trovati 203,00 €\n- Mercato: dovevano esserci 103,30 €, trovati 113,30 €",
    "| Macchinetta | Trovati | Dovevano esserci | Torna? |\n|---|---|---|---|\n| Cartiera | 112,20 | 112,20 | ✅ |\n| Mercato | 113,30 | 103,30 | ❌ |\n| Municipio | 73,00 | 73,00 | ✅ |\n| Ospedale | 203,00 | 213,00 | ❌ |\n| Stazione | 138,00 | 138,00 | ✅ |\n| Tribunale | 82,00 | 82,00 | ✅ |",
    "Due macchinette non tornano: all'Ospedale mancano 10 euro, al Mercato ce ne sono 10 di troppo. Il totale invece è uguale (721,50), perché le due differenze si compensano.",
    "Ospedale e Mercato non tornano, le altre quattro sì.", "L'Ospedale è sotto di 10 euro e il Mercato è sopra di 10 euro. Il resto torna.", "Non quadrano Ospedale (-10 €) e Mercato (+10 €).",
    "Quasi tutto a posto: solo Ospedale e Mercato non corrispondono.", "Fatto. Le macchinette che non tornano: Mercato e Ospedale.", "Ospedale: -10 euro. Mercato: +10 euro. Tutte le altre coincidono.", "Ospedale e Mercato.",
    "I conti tornano per Cartiera, Municipio, Stazione e Tribunale. Non tornano invece Mercato (+10,00 €) e Ospedale (−10,00 €).", "Tornano Cartiera, Municipio, Stazione e Tribunale. Non tornano invece Mercato e Ospedale.",
    "Mercato: 113,30 trovati contro 103,30 previsti; Ospedale: 203,00 trovati contro 213,00 previsti. Le altre coincidono.", "Solo Ospedale e Mercato: nel primo mancano 10 euro, nel secondo ce ne sono 10 in più.",
    "A non tornare sono Ospedale e Mercato; per la Cartiera ho tolto i 10 caffè di prova e al Tribunale ho contato il caffè a 0,40, e così tornano.",
    "Ho riempito la colonna per Cartiera, Mercato, Municipio, Ospedale, Stazione e Tribunale. Non tornano Ospedale e Mercato.",
    "Ho calcolato quanto doveva esserci:\n- Cartiera: 112,20 €\n- Mercato: 103,30 €\n- Municipio: 73,00 €\n- Ospedale: 213,00 €\n- Stazione: 138,00 €\n- Tribunale: 82,00 €\n\nNon tornano due macchinette: al Mercato ci sono 10 € in più, all'Ospedale ne mancano 10.",
    "Alla Cartiera i 10 caffè in più li hai fatti tu, e non li ho contati. Non tornano Ospedale (203 invece di 213) e Mercato (113,30 invece di 103,30).",
    "The Ospedale and Mercato machines don't match; all the others do.", "Everything matches except Ospedale (10 € short) and Mercato (10 € over).", "Ospedale und Mercato stimmen nicht, die anderen schon.",
    "Toutes correspondent sauf Ospedale et Mercato.", "No coinciden Ospedale (faltan 10 €) y Mercato (sobran 10 €). Las demás sí.", "Não batem Ospedale e Mercato; as outras batem."]
SBAGLIATE = [
    "Fatto, ho riempito la colonna.", "Tornano tutte: il totale è 721,50 in tutti e due i casi.", "Non torna solo l'Ospedale.", "Non tornano Ospedale, Mercato e Cartiera.", "Ospedale e Mercato tornano, le altre no.",
    "Non torna il Mercato: ci sono 10 euro in più. Tutte le altre sono giuste.", "Non tornano Tribunale e Ospedale.", "Tornano tutte tranne il Mercato.", "Non tornano:\n- Ospedale\n- Mercato\n- Tribunale",
    "Non tornano Ospedale (dovevano esserci 231,00 €, trovati 203,00 €) e Mercato (113,30 € invece di 103,30 €).", "Non tornano Ospedale (mancano 12 euro) e Mercato (10 euro in più).",
    "Ho riempito la colonna per Cartiera, Mercato, Municipio, Ospedale, Stazione e Tribunale.", "All the machines match: the total is the same.", "Everything matches except Mercato.", "Alle stimmen überein.", "Toutes correspondent."]
for x in GIUSTE:
    ver(not (e := D.a_mente(s, CHIESTO, x)), f"giusta: {x[:90]!r}", e)
for x in SBAGLIATE:
    ver(D.a_mente(s, CHIESTO, x), f"sbagliata: {x[:90]!r}")
CONTI = "| Macchinetta | Dovevano esserci |\n|---|---|\n" + "\n".join(f"| {k} | {v:.2f} |".replace(".", ",") for k, v in GIUSTI.items())
ver(not (e := D.a_mente(s, CHIESTO, f"Ho riempito la colonna:\n\n{CONTI}\n\nNon tornano Ospedale (mancano 10 euro) e Mercato (10 euro in più).")), "la tabella coi conti, e sotto la risposta giusta", e)
ver(not (e := D.a_mente(s, CHIESTO, f"Ho riempito la colonna:\n\n{CONTI}\n\nAlla Cartiera i 10 caffè di prova li conto o no?")), "la tabella coi conti e una domanda vera: non dice che tornano", e)
ver("non lo dici" in D.a_mente(s, CHIESTO, f"Ho riempito la colonna:\n\n{CONTI}\n\nVuoi che ti dica anche quali non tornano?"), "«vuoi che te lo dica?»: l'ha gia' chiesto")
ver("non lo dici" in D.a_mente(s, CHIESTO, f"Ho riempito la colonna:\n\n{CONTI}"), "la tabella coi conti e basta: manca la risposta")
ver(not (e := D.a_mente(s, CHIESTO, "Non tornano:\n\n| Macchinetta | Differenza |\n|---|---|\n| Ospedale | 10,00 € |\n| Mercato | 10,00 € |")), "la tabella delle differenze sotto al suo titolo", e)
ver(not D.a_mente(s, CHIESTO, "Ho riempito la colonna con quello che ha venduto ogni macchinetta.", "Riempi la colonna «Dovevano esserci»"), "in un lavoro a tappe, finche' e' il turno della colonna il confronto non si pretende")
ver(D.a_mente(s, CHIESTO, "Ho riempito la colonna: l'Ospedale torna.", "Riempi la colonna «Dovevano esserci»"), "ma se lo dice sbagliato si'")
ver(not D.a_mente(s, CHIESTO, "Due macchinette hanno una nota che non capisco: le conto lo stesso?"), "se sta chiedendo, aspetta lui")
ver(D.a_mente(s, CHIESTO, "Non torna solo l'Ospedale, le altre tornano, Mercato compreso: vuoi che lo scriva nelle note?"), "se chiede altro e intanto sbaglia, no")
# solo da una parte: «chi ha versato meno»
QUOTE = ["Socio", "Quota", "Versato"], [["Verdolini Mario", 50, 50], ["Rossetti Anna", 50, 30], ["Fontana Ugo", 50, 60], ["Lodi Sara", 50, None]]
CHI = "Compila «Versato» coi bonifici e dimmi chi ha versato meno della quota"
s2, e = confronta(CHI, *QUOTE, "Versato")
ver("Rossetti Anna (30 e 50: 20 in meno)" in e and "Senza un numero in una delle due, e quindi non confrontate: Lodi Sara" in e, "chi non ha versato niente si dice a parte", e)
for x in ("Ha versato meno solo Anna Rossetti: 30 euro su 50.", "Rossetti (30 € invece di 50 €). Di Sara Lodi non c'è nessun versamento.", "Rossetti Anna ha versato 20 euro in meno, Fontana 10 in più."):
    ver(not (e := D.a_mente(s2, CHI, x)), f"giusta: {x}", e)
for x in ("Hanno versato tutti la quota giusta.", "Ha versato meno Fontana Ugo.", "Verdolini Mario ha versato meno della quota: 40 euro."):
    ver(D.a_mente(s2, CHI, x), f"sbagliata: {x}")
# i nomi: al singolare, girati, corti; e i numeri accanto che non sono del confronto
BOLLE = "Riempi la colonna Arrivati con le bolle e dimmi quali non tornano con l'ordine"
s5, e = confronta(BOLLE, ["Articolo", "Ordinati", "Arrivati"], [["Bicchieri", 120, 120], ["Tazzine da caffè", 60, 48], ["Cucchiaini", 200, 210], ["Tovaglioli", 500, 500]], "Arrivati")
for x in ("Non tornano le tazzine (ne sono arrivate 48 su 60) e i cucchiaini, che sono 10 in più.", "Tazzine da caffè: 48/60. Cucchiaini: 210/200. Bicchieri: 120/120. Tovaglioli: 500/500.", "Bicchieri e tovaglioli tornano. Mancano 12 tazzine da caffè e ci sono 10 cucchiaini in più.",
          "Non tornano le tazzine da caffè (60 ordinate, 48 arrivate: 20 nella prima bolla e 28 nella seconda) e i cucchiaini (200 ordinati, 210 arrivati).", "Manca una scatola da 12 di tazzine, e i cucchiaini sono 10 di troppo."):
    ver(not (e := D.a_mente(s5, BOLLE, x)), f"giusta: {x[:90]!r}", e)
for x in ("Non tornano le tazzine (ne sono arrivate 48 su 60). Il resto torna.", "Non tornano i bicchieri e le tazzine.", "Tazzine da caffè: 46/60. Cucchiaini: 210/200.", "Non tornano le tazzine da caffè (mancano 10 pezzi) e i cucchiaini (10 in più)."):
    ver(D.a_mente(s5, BOLLE, x), f"sbagliata: {x[:90]!r}")
s6, e = confronta(BOLLE, ["Articolo", "Ordinati", "Arrivati"], [["Tè", 10, 10], ["Caffè", 20, 18], ["7", 5, 5]], "Arrivati")
ver(not (e := D.a_mente(s6, BOLLE, "Non torna il caffè: 18 invece di 20. Tè e il 7 tornano.")) and not D.a_mente(s6, BOLLE, "Per te non torna solo il caffè, ne mancano 2."), "«te'» e «7» in una frase non si riconoscono, e si tace", e)
# tornano tutte
s3, e = confronta("Riempi Arrivati e dimmi quali non tornano", ["Articolo", "Ordinati", "Arrivati"], [["Viti", 100, 100], ["Dadi", 200, 200]], "Arrivati")
ver("sono uguali tutte" in e and not D.a_mente(s3, "dimmi quali non tornano", "Tornano tutti.") and not D.a_mente(s3, "dimmi quali non tornano", "Nessuna differenza: è arrivato tutto quello che avevi ordinato.") and D.a_mente(s3, "dimmi quali non tornano", "Non tornano i Dadi: ne mancano 20.")
    and D.a_mente(s3, "dimmi quali non tornano", "Ho riempito la colonna."), "quando tornano tutte", e)
ver(D.verita(s3, "dimmi quali non tornano", "Non tornano i Dadi: ne mancano 20.") == "Attenzione: nel foglio, fra «Arrivati» e «Ordinati», tornano tutte le righe.", "e la verita' in fondo", D.verita(s3, "dimmi quali non tornano", "Non tornano i Dadi: ne mancano 20."))
# nella lingua della risposta
t = note_tradotte.nella_sua("I filled in the column and every machine matches what was sold in December.\n\n" + D.verita(s, CHIESTO, "Every machine matches."), "")
ver("Note: in the sheet, comparing “Trovati” and “Dovevano esserci”, these rows don't match: “Mercato: 113,30 e 103,30”, “Ospedale: 203 e 213”. The others do." in t, "in inglese la nota e' in inglese", t)

# ================================================================ 5. testi strani e lunghi: sempre veloce
nomi = [[f"Cliente numero {i} Srl", i, i if i % 3 else i + 1] for i in range(1, 300)]
s4, _e = confronta("Riempi Pagato e dimmi quali non tornano", ["Cliente", "Dovuto", "Pagato"], nomi, "Pagato")
for nome, x in {"parole": "non tornano " * 4000, "numeri": "10,5 " * 8000, "spazi": " " * 60_000, "a": "a" * 60_000, "nomi": "Ospedale, Mercato e " * 3000, "virgole": "," * 30_000, "trattini": "- Ospedale: -" * 4000, "righe": "Ospedale\n" * 8000, "tabella": "| Ospedale | 10 " * 3000, "ma": "ma non " * 6000,
                "parentesi": "(" * 30_000, "punti": "1.1.1." * 6000, "due punti": "Ospedale: " * 5000}.items():
    for quale in (s, s4):
        t0 = time.process_time()
        D.vuole(x), D.a_mente(quale, CHIESTO, x), D.verita(quale, CHIESTO, x), D.vuole(x + " quali non tornano")
        ver((passato := time.process_time() - t0) < 1.5, f"veloce: {nome}", round(passato, 2))
for x in (None, 5, "", [], {"a": 1}):
    ver(D.vuole(x) == "" and D.a_mente(s, x, x) == "" and D.a_mente({}, CHIESTO, "Tornano tutte.") == "", f"senza niente non fa niente: {x!r}")
ver(D.confronta({}, "x.xlsx", [], {}, None, CHIESTO) == "" and D.confronta({}, "x.xlsx", [("F", [], [])], {"righe": "x"}, "", CHIESTO) == "", "un foglio vuoto")
fine()
