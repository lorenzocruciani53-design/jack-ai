"""Quello che ha trovato il terzo ricontrollo del codice, e i due lavori mai visti andati male (1/1/2027): ogni riga e' un caso provato, e prima falliva.

- «la disdetta 5 giorni prima, non più 2»: cambiavano anche le prenotazioni, i guasti e le chiavi; e la data «in fondo» finiva a meta' del regolamento;
- le regole scritte la notte prima, con le stesse parole dette in un altro modo."""
import asyncio
import io

from casa_finta import BASE, DOC, esiti, fine, jack, leggi, pulita, ver
from app import casella_di_chi, che_e_cambiato, il_sito_e_questo, nella_cartella, schede_che_ci_sono, schede_numerate, totale_in_fondo, totali_insieme
from app import data_in_fondo as DF
from app import dappertutto as D
from app import numero_detto as ND

# ---- tutti, o solo quello (con le parole dell'utente per intero, e il nome vero del file)
LISTINO = ["Iscrizione: 10 euro", "Tessera: 10 euro", "Cena: 10 euro"]
REGOLE = ["Chi vuole prenotare lo fa almeno 2 giorni prima.", "La disdetta va data al custode almeno 2 giorni prima.", "Chi rompe qualcosa lo dice al custode entro 2 giorni", "Le chiavi si ritirano dal custode, o al più tardi entro 2 giorni."]
for righe, cerca, nome, frasi in (
        (LISTINO, "10 euro", "listino", (
            ("Nel listino tutti i prezzi restano uguali, solo l'iscrizione passa da 10 euro a 12 euro", [0]), ("nel listino tutti i costi restano gli stessi tranne l'iscrizione che passa da 10 a 12 euro", [0]),
            ("ogni cosa resta com'è, cambia solo l'iscrizione da 10 a 12 euro", [0]), ("cambia tutti i prezzi dell'iscrizione da 10 a 12 euro", [0]), ("aggiorna il listino iscrizione da 10 a 12 euro", [0]), ("sul volantino iscrizione passa da 10 a 12 euro", [0]),
            ("tutti i 10 euro diventano 12 euro tranne la tessera", [0, 2]), ("tutto quello che costa 10 euro passa a 12, la tessera resta a 10", [0, 2]), ("cambia da 10 a 12 euro, ma la tessera no: resta uguale", [0, 2]),
            ("L'iscrizione da 10 passa a 12 euro. La tessera e la cena non cambiano.", [0]), ("l'iscrizione e la cena passano da 10 a 12 euro", [0, 2]), ("porta l'iscrizione a 12 euro, gli altri prezzi restano gli stessi", [0]),
            ("tutti i 10 euro diventano 12 euro", []), ("cambia 10 euro in 12 euro nel listino", []), ("tutto quello che costa 10 euro ora costa 12 euro, iscrizione compresa", []), ("tutti i prezzi del listino da 10 euro vanno a 12 euro", []))),
        (LISTINO, "10 euro", "iscrizione", (("nel file iscrizione cambia 10 euro in 12 euro", []), ("nel file iscrizione la tessera passa da 10 a 12 euro", [1]))),
        (REGOLE, "2 giorni", "regolamento sala", (("la disdetta adesso bisogna darla 5 giorni prima, non più 2", [1]), ("per le chiavi 5 giorni invece di 2", [3]), ("nel regolamento sala cambia i 2 giorni in 5 giorni", [])))):
    for frase, voglio in frasi:
        sono = D.di_altro(cerca, righe, frase, [nome])
        ver(sono[0] == voglio, f"{'solo quelle giuste' if voglio else 'tutte'}: «{frase[:80]}»", sono)

# ---- la data in fondo
FONDO = "Sala prove\nApprovato il 12 marzo 2024\nArticolo 1\nSi suona piano.\nSabaudia, 12 marzo 2024\nIl presidente\nOreste Marini"
A = lambda t, **k: {"azione": "scrivi", "file": ["Documenti/regolamento.docx"], "testo": t, "in_fondo": True, **k}  # noqa: E731
for testo, fondo, voglio in (("4 gennaio 2027", FONDO, "Sabaudia, 4 gennaio 2027"), ("Sabaudia, 4 gennaio 2027", FONDO, "Sabaudia, 4 gennaio 2027"), ("04/01/2027", FONDO, "Sabaudia, 4 gennaio 2027"),
                             ("4 gennaio 2027", FONDO.replace("Sabaudia, 12 marzo 2024", "Sabaudia, lì 12/03/2024"), "Sabaudia, lì 04/01/2027"), ("4 gennaio 2027", FONDO.replace("Sabaudia, ", "Data: "), "Data: 4 gennaio 2027"),
                             ("4 gennaio 2027", FONDO.replace("Sabaudia, 12 marzo 2024\n", ""), ""), ("4 gennaio 2027", "Diario\nlunedì 12 marzo 2024\nOggi piove.", ""), ("4 gennaio 2027", FONDO + "\nLatina, 3 maggio 2025", "")):
    sua = DF.la_vecchia(A(testo), fondo)
    ver((sua[0]["testo"] if sua else "") == voglio, f"la data in fondo: «{voglio or 'si aggiunge'}»", sua)
ver(DF.solo_una_data(A("4 gennaio 2027"), "in fondo mettici la data del 4 gennaio 2027") and not DF.solo_una_data(A("4 gennaio 2027"), "in fondo mettici un'altra data, 4 gennaio 2027") and not DF.solo_una_data(A("Riunione il 4 gennaio 2027 alle 9"), "in fondo aggiungi la riunione"),
    "solo se si aggiunge una data e basta")
C = lambda c, t, f="Documenti/regolamento.docx": {"azione": "cambia_testo", "file": [f], "cerca": c, "testo": t}  # noqa: E731
RIGA = "La disdetta va data 5 giorni prima."
ver((x := DF.sistema(C(RIGA, RIGA + "\n\n4 gennaio 2027"), "la disdetta 5 giorni prima, e in fondo mettici la data del 4 gennaio 2027")) and x["azione"] == "scrivi" and x.get("in_fondo") and x["testo"] == "4 gennaio 2027" and "cerca" not in x, "una riga in piu' che voleva in fondo ci va", x)
ver((x := DF.sistema(C(RIGA, RIGA + "\nChi non avvisa paga."), "dopo la disdetta aggiungi che chi non avvisa paga")) and x["cerca"] == RIGA and not x.get("in_fondo"), "una riga in piu' in mezzo resta sotto alla sua", x)
ver(DF.sistema(C("2 giorni", "5 giorni"), "in fondo") is None and DF.sistema(C(RIGA, RIGA + " Sempre."), "in fondo") is None and DF.sistema(C("a = 1", "a = 1\nb = 2", "conti.py"), "in fondo b = 2") is None, "un cambio vero resta un cambio")


def word(*righe):
    from docx import Document
    d = Document()
    for r in righe:
        d.add_paragraph(r)
    fuori = io.BytesIO()
    d.save(fuori)
    return fuori.getvalue()


def dice(p):
    from docx import Document
    return [x.text for x in Document(str(p)).paragraphs if x.text.strip()]


CHIESTO = "Nel regolamento della sala, regolamento sala.docx, sta nei Documenti, la disdetta adesso bisogna darla 5 giorni prima, non più 2. Correggilo tu, e in fondo mettici la data del 4 gennaio 2027."
TESTO = ["Regolamento della sala, approvato il 12 marzo 2024", *REGOLE, "Sabaudia, 12 marzo 2024", "Il presidente", "Oreste Marini"]
F = "Documenti/regolamento sala.docx"
GIUSTO = [t.replace("La disdetta va data al custode almeno 2", "La disdetta va data al custode almeno 5").replace("Sabaudia, 12 marzo 2024", "Sabaudia, 4 gennaio 2027") for t in TESTO]
NUOVA = REGOLE[1].replace("2 giorni", "5 giorni")
cambio = lambda c, t: [("pc_file_cambia", {"azione": "cambia_testo", "file": [F], "cerca": c, "testo": t})]  # noqa: E731
for che, mosse in (("tutti e quattro insieme, poi quello giusto, e la data sotto all'articolo", (cambio("2 giorni", "5 giorni"), cambio(REGOLE[1], NUOVA), cambio(NUOVA, NUOVA + "\n\n4 gennaio 2027"))),
                   ("la data aggiunta in fondo", (cambio(REGOLE[1], NUOVA), [("pc_file_cambia", {"azione": "scrivi", "file": [F], "testo": "4 gennaio 2027", "in_fondo": True})])),
                   ("la data cambiata li'", (cambio(REGOLE[1], NUOVA), cambio("Sabaudia, 12 marzo 2024", "Sabaudia, 4 gennaio 2027")))):
    pulita()
    (DOC / "regolamento sala.docx").write_bytes(word(*TESTO))
    r, volte = jack(CHIESTO, *mosse, "Ho corretto il regolamento: la disdetta va data 5 giorni prima, e in fondo c'è la data del 4 gennaio 2027.")
    ver(dice(DOC / "regolamento sala.docx") == GIUSTO, f"il regolamento: {che}", (dice(DOC / "regolamento sala.docx"), [str(m.get("content"))[:500] for m in volte[-1] if m["role"] == "tool"]))
    ver(not any("C'e' ancora" in str(m.get("content")) for m in volte[-1]), "e non dice «c'e' ancora» di una riga giusta")

# ---- il totale in fondo: quando si aggiunge e quando no
SPESE = [["Voce", "Importo"], ["pane", 2.5], ["latte", 1.8], ["mele", 3]]
IL_TOTALE = "fammi un excel con le spese e in fondo il totale"


def con_la_somma(righe, chiesto):
    fuori = totale_in_fondo.nel_foglio({"tabella": [list(r) for r in righe]}, chiesto)[0]["tabella"]
    return len(fuori) - len(righe)


for t in (IL_TOTALE, "fammi un excel delle spese e sotto mettici il totale", "un foglio delle spese con la riga del totale", "mettimi le spese in un excel e facci il totale", "fammi un foglio con le spese con in fondo la somma"):
    ver(con_la_somma(SPESE, t) == 1, f"il totale c'e': «{t}»")
for t in ("fammi un excel con le spese, senza totale", "fammi un excel con le spese, il totale lo metto io", "fammi un excel con le spese ed evita il totale in fondo", "fammi un excel con le spese senza la riga del totale"):
    ver(con_la_somma(SPESE, t) == 0, f"non lo vuole: «{t}»")
for che, righe, t in (("il prezzo di un pezzo solo", [["Prodotto", "Quantità", "Prezzo unitario"], ["Viti", 10, "2,00 €"], ["Dadi", 5, "3,00 €"]], "fammi un preventivo in excel con in fondo il totale"),   # dal quarto ricontrollo il conto giusto lo fa l'app: quantita' per prezzo
                      ("il prezzo al chilo", [["Prodotto", "Kg", "Prezzo al kg"], ["Mele", 10, "2,00 €"], ["Pere", 5, "3,00 €"]], "fammi un excel con la frutta e in fondo il totale")):
    a, detto = totale_in_fondo.nel_foglio({"tabella": righe}, t)
    ver([r[-1] for r in a["tabella"]] == ["Importo", "20,00 €", "15,00 €", "=SUM(D2:D3)"] and "35,00" in detto, f"si somma quantità per prezzo: {che}", a)
for che, righe, t in (("il totale c'e' gia', nella seconda colonna", [["Data", "Voce", "Importo"], ["01/01/2027", "affitto", 500], ["02/01/2027", "luce", 50], ["", "Totale spese", 550]], IL_TOTALE),
                      ("c'e' gia', scritto «Tot.»", [["Voce", "Importo"], ["affitto", 500], ["luce", 50], ["Tot.", 550]], IL_TOTALE),
                      ("i gradi non si sommano", [["Giorno", "Gradi"], ["lunedì", 30], ["martedì", 45]], "fammi un excel con le temperature e in fondo il totale"),
                      ("il saldo di ogni giorno non si somma", [["Data", "Saldo"], ["01/01/2027", "100,00 €"], ["02/01/2027", "150,00 €"]], "fammi un excel col saldo giorno per giorno e in fondo il totale")):
    ver(con_la_somma(righe, t) == 0, f"nessun totale sbagliato: {che}")

# ---- i numeri scritti a parole nelle schede: o interi, o niente
for t, unita, voglio in (("3 metri più 2 di ingresso", "m", ""), ("5mila euro", "#", ""), ("7 o 8 metri", "m", ""), ("5 euro e 50", "#", ""), ("5 euro e venti", "#", ""), ("10/12", "#", ""), ("18.30", "#", ""), ("4 per 2 metri", "m", ""),
                         ("18 euro - pagato", "#", "18"), ("17 metri (angolo)", "m", "17"), ("1.250", "#", "1250"), ("12 circa", "#", "12")):
    ver((x := schede_numerate._valore(t, unita)) == voglio, f"«{t}» e' «{voglio or 'da leggere'}»", x)

# ---- una riga con un importo non e' l'intestazione
for riga, voglio in ((["Auto", "300"], False), (["Acconto", "500"], False), (["Telefono", "25 euro"], False), (["Menu bambini", "8"], False), (["Cognome", "Quota 2026"], True), (["Voce", "2025", "2026"], True), (["Nome", "Data di nascita"], True), (["Servizio", "Prezzo (€)"], True)):
    ver(che_e_cambiato._e_testata(riga) == voglio, f"{'sono i nomi delle colonne' if voglio else 'e una riga come le altre'}: {' | '.join(riga)}")
x = che_e_cambiato.confronto("Acconto | 500\nAuto | 300\nCasa | 200", "Acconto | 650\nAuto | 300\nCasa | 200", "prima", "dopo")
ver("500" in x and "650" in x and "nomi delle colonne" not in x, "e se cambia la prima riga, si dice", x)


# ---- la riga giusta nella finestra di un programma
def quale(colonne, righe, scheda):
    testi = [" | ".join(r) for r in righe]
    finestra = {i: ("riga", t, "") for i, t in enumerate(testi)} | {99: ("pulsante", "Apri scheda...", "")}
    sua = schede_che_ci_sono.trova({"righe_delle_finestre": {"x": testi}, "colonne_delle_finestre": {"x": " | ".join(colonne)}}, finestra, [scheda], "", lambda k: None)
    return sua.righe[id(scheda)][0] if sua and id(scheda) in sua.righe else ""


ORE = (("Ora", "Cliente", "Servizio"), (("09:00", "Anna Rossi", "taglio"), ("10:00", "Ugo Bo", "barba"), ("11:00", "Rita Bassi", "piega")))
for scheda, voglio in (({"Ora": "11:00", "Cliente": "Ugo Bo"}, ""), ({"Ora": "11:00", "Cliente": "Signora Bassi"}, 2), ({"Ora": "11:00", "Cliente": "Rita Bassi"}, 2), ({"Ora": "11:00", "Cliente": None}, 2)):
    ver((x := quale(*ORE, scheda)) == voglio or str(x) == str(voglio) or voglio == 2 and "11:00" in str(x), f"{'la sua riga' if voglio else 'quella e di un altro'}: {scheda}", x)
for colonne, righe, scheda in ((("Targa", "Autista", "Furgone"), (("AB123", "Ugo Bo", "grande"), ("CD456", "Rita Bassi", "piccolo")), {"Targa": "CD456", "Autista": "Ugo Bo"}),
                               (("Reparto", "Responsabile", "Banco"), (("Pane", "Rita Bassi", "12"), ("Pesce", "Ugo Bo", "3")), {"Reparto": "Pane", "Responsabile": "Ugo Bo"})):
    ver(str(quale(colonne, righe, scheda)) != "", f"l'autista e il responsabile si possono cambiare: {scheda}")


# ---- il sito della cartella, o quello di un altro
def suo(t):
    return il_sito_e_questo.forse({"luogo_pc": {"pc": "p", "cartella": "C:/Users/x/sito-verdolini"}, "messages": [{"role": "user", "content": t}], "chiesto": t, "user_message": t}, "ricerca_web", {"query": "x"})


for t in ("cambia il mio numero di telefono nel sito", "nel sito cambia il mio IBAN", "nel sito metti il link a facebook", "nel sito aggiungi 'prenota online'", "nel sito l'orario è sbagliato, correggilo", "Cambia nel sito l'email in info@verdolini.it", "nel sito Dobbiamo cambiare il telefono", "nel sito il ridotto deve diventare 7 euro"):
    ver(suo(t), f"e' il suo: «{t}»")
for t in ("sul sito unipol cambia la targa", "sul sito generali cambia il telefono", "sul sito lidl cambia il negozio", "sul sito del treno cambia il biglietto da 20 a 30 euro", "nel sito della scuola cambia la mail di contatto di mia figlia", "cambia il mio indirizzo di consegna su amazon"):
    ver(not suo(t), f"e' di un altro: «{t}»")

# ---- di chi e' la casella
QUOTE = [["Nome", "Quota", "Pagato"], ["Rita Bassi", 30, "no"], ["Piero Pace", 40, "no"], ["Ada Conti", 20, "no"], ["Rosa Bianchi", 20, "no"], ["Franco Rossi", 25, "no"]]
CASA = [["Voce", "Importo", "Pagato"], ["Casa", 300, "no"], ["Cibo", 120, "si"], ["Trasporti", 60, "si"]]
ARMADIETTI = [["N", "Nome", "Quota"], [1, "Rita Bassi", 30], [2, "Piero Pace", 40], [3, "Ada Conti", 20]]


def fermata(righe, chiesto, casella, valore):
    import openpyxl
    w = openpyxl.Workbook()
    for r in righe:
        w.active.append(r)
    fuori = io.BytesIO()
    w.save(fuori)

    async def letto(*_a):
        return fuori.getvalue(), "x.xlsx"
    vero, casella_di_chi.valori_mancanti._letto = casella_di_chi.valori_mancanti._letto, letto
    try:
        return asyncio.run(casella_di_chi.guarda({}, {"che": "scrivi", "file": ["quote.xlsx"], "casella": casella, "valore": valore}, "Aggiorno", None, chiesto))
    finally:
        casella_di_chi.valori_mancanti._letto = vero


for righe, chiesto, casella, valore in ((QUOTE, "rosa ha pagato", "C2", "si"), (QUOTE, "la signora conti ha pagato", "C2", "si"), (QUOTE, "Giovanni ha pagato", "C2", "si"), (QUOTE, "Rita Neri ha pagato", "C2", "si")):
    ver(fermata(righe, chiesto, casella, valore), f"non e' la sua riga: «{chiesto}», {casella}")
for righe, chiesto, casella, valore in ((QUOTE, "segna che ha pagato la prima", "C2", "si"), (QUOTE, "mario verdi ha pagato per il suo amico, quello che deve 40", "C3", "si"), (QUOTE, "piero pace si è ritirato, subentra ugo bo", "A3", "Ugo Bo"), (QUOTE, "togli il pagamento a rita, avevo sbagliato, era quello sotto", "C3", "si"),
                                        (CASA, "tornando a casa ho fatto benzina 70 euro", "B4", 70), (ARMADIETTI, "il 2 passa a 50", "C3", 50), (ARMADIETTI, "piero pace deve 3 euro", "C3", 3)):
    ver(not (x := fermata(righe, chiesto, casella, valore)), f"si scrive: «{chiesto}», {casella}", x)

# ---- i numeri detti di qualcuno
PERSONE = [["Rita Bassi", "x"], ["Piero Pace", "x"], ["Ada Conti", "x"], ["Ugo Neri", "x"]]
LISTINI = [["Taglio", "15"], ["Barba", "12"], ["Piega", "20"]]
SPESE_CASA = [["Casa", "300"], ["Cibo", "120"], ["Trasporti", "60"]]
for righe, t, voglio in ((PERSONE, "Conti prende 5 metri", [(2, 5.0)]), (PERSONE, "Domani Neri passa a 7 metri", [(3, 7.0)]), (PERSONE, "Piero prende 5 metri e mezza corsia", [(1, 5.0)]), (PERSONE, "Piero prende 5 metri e mezzo", [(1, 5.5)]), (LISTINI, "la piega passa a 22", [(2, 22.0)]),
                         (LISTINI, "taglio donna 25", []), (LISTINI, "la piega lunga 25 euro", []), (SPESE_CASA, "tornando a casa ho fatto benzina 70 euro", []), (SPESE_CASA, "il cibo è 130", [(1, 130.0)])):
    x = [(n, v) for n, _k, v in ND.coppie(t, righe)]
    ver(x == voglio, f"di chi e' il numero: «{t}»", x)

# ---- i totali che non sono quelli dei documenti
BOLLETTE = {"D/luce.txt": "Bolletta Lumen\nPeriodo gennaio 2027\nTotale da pagare 81,40 €", "D/gas.txt": "Bolletta Fiamma\nPeriodo gennaio 2027\nTotale da pagare 120,00 €", "D/acqua.txt": "Bolletta Fonte\nPeriodo gennaio 2027\nTotale da pagare 45,20 €"}


def non_scritto(chiesto, colonna="Importo", luce=91.40):
    stato = {"documenti_letti": dict(BOLLETTE)}
    totali_insieme.segna(stato, chiesto, BOLLETTE)
    return totali_insieme.non_suoi(stato, {"fogli": [{"righe": [["Voce", colonna], ["Luce", luce], ["Gas", 120.0], ["Acqua", 45.2]]}]}, chiesto)


for t in ("leggi le bollette e fammi un excel con importo e totale, il resto lascialo stare", "fammi un excel con le bollette mensili e il totale", "fammi un excel con le bollette, iva compresa, e il totale", "fammi un excel con le bollette e il totale, mi manca solo questo", "fammi un foglio con le bollette, siamo io e mia moglie e dobbiamo capire quanto spendiamo"):
    ver("81,40" in non_scritto(t) and not non_scritto(t, luce=81.40), f"91,40 al posto di 81,40 si ferma: «{t}»")
for c in ("A pagare", "Importo di gennaio", "Importo in euro"):
    ver("81,40" in non_scritto("fammi un foglio con le bollette e il totale", c), f"anche con la colonna «{c}»")
for t in ("fammi un excel con le bollette divise a metà", "fammi un foglio con le bollette, siamo in tre: quanto a testa", "fammi un foglio con quanto viene la luce al mese"):
    ver(not non_scritto(t), f"un altro conto non si ferma: «{t}»")

# ---- la cartella nominata
for t, voglio in (("nei documenti nella cartella spese gennaio quanto ho speso", "Documenti/spese gennaio"), ("nei documenti nella cartella bollette luce e gas dimmi il totale", "Documenti/bollette luce e gas"), ("nei documenti nella cartella ricevute del condominio quanto ho speso", "Documenti/ricevute del condominio"),
                  ("nei documenti nella cartella lavoro vedi quanto ho fatturato", "Documenti/lavoro"), ("somma le ricevute sul desktop ma lascia fuori la cartella Vecchie dei Documenti", ""), ("somma le ricevute sul desktop, la cartella Vecchie dei Documenti non mi serve", "")):
    ver((x := nella_cartella.da_guardare(t)) == voglio, f"«{t}» → «{voglio or 'non quella'}»", x)

# ---- «Ho scritto»: solo se era da scrivere nei file
CARTELLA = BASE / "lavoro"
CARTELLA.mkdir(exist_ok=True)
(CARTELLA / "noleggio.py").write_text("def elenco():\n    print('niente')\n\nelenco()\n", encoding="utf-8")
(CARTELLA / "diario.txt").write_text("Lunedi: ho cambiato lavoro e ho scritto a Ivo.\nMartedi: mare.\n", encoding="utf-8")
LEGGE = lambda n: [("leggi_file", {"percorso": n})]  # noqa: E731
for chiesto, file, risposta, preso in (
        ("leggi noleggio.py e scrivimi una mail per il cliente che spiega cosa fa", "noleggio.py", "Ho scritto la mail per il cliente:\n\nGentile cliente, il programma mostra le cose a noleggio.", False),
        ("cosa c'è scritto in diario.txt?", "diario.txt", "Nel diario c'è scritto: lunedì ho cambiato lavoro e ho scritto a Ivo; martedì mare.", False),
        ("fammi vedere qui il codice corretto di noleggio.py, poi lo incollo io", "noleggio.py", "Ecco il codice. Ho corretto la stampa:\n\n```python\nprint('ciao')\n```", False),
        ("aggiungi in noleggio.py la funzione di rientro", "noleggio.py", "Aggiunta la funzione di rientro in noleggio.py.", True),
        ("aggiungi in noleggio.py la funzione di rientro", "noleggio.py", "Modifica completata in noleggio.py: ora c'è il rientro.", True),
        ("aggiungi la data prima del nome in noleggio.py", "noleggio.py", "Ho aggiunto la data prima del nome in noleggio.py.", True)):
    r, volte = jack(chiesto, LEGGE(file), risposta, risposta, risposta, risposta, cartella=str(CARTELLA))
    x = "Non ho ancora cambiato" in str(r) or any("nessuno strumento ha scritto niente" in str(m.get("content")) for m in volte[-1])
    ver(x == preso, f"{'non ha scritto niente, e si dice' if preso else 'non cera niente da scrivere'}: «{chiesto[:60]}» → «{risposta[:40]}»", str(r)[:300])

if __name__ == "__main__":
    fine()
