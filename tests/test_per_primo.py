"""«Per primo metti quello che costa meno»: l'AI ha fatto il PDF due volte, e il secondo era in disordine con la risposta che diceva «dal piu' economico» (1/1/2027).
E perche' l'aveva fatto due volte: una tabella sola divisa in quattro lavori, e il file finito accanto ai preventivi invece che sul desktop."""
import copy

from casa_finta import fine, ver

from app import nella_cartella, ordine_chiesto as O, tappe

DETTO = ("Dobbiamo imbiancare casa e ho chiesto il prezzo a tre imbianchini, i preventivi sono nei Download, nella cartella Preventivi. Ognuno l'ha scritto a modo suo e non ci capisco più niente. Mi fai un foglio solo, in PDF, con una tabella da far "
         "vedere a mio marito? Per ognuno quanto spendiamo in tutto, coi soffitti e con l'IVA, quanti giorni ci mette, da quando può venire, e se i mobili li sposta lui o tocca a noi. Per primo metti quello che costa meno. Salvalo sul desktop.")
TAVOLA = [["Imbianchino", "Totale con soffitti e IVA", "Giorni", "Può venire da"], ["Nuova Tinta", "1.969 euro", "4", "15 febbraio 2027"], ["Verdolini", "1.920 euro", "5", "1 febbraio 2027"], ["Fulvio", "2.040 euro", "6", "25 gennaio 2027"]]


def nomi(tavola, detto):
    a = {"tabella": copy.deepcopy(tavola)}
    detta = O.nel_documento(a, detto)
    return [r[0] for r in a["tabella"][1:]], detta


ver(nomi(TAVOLA, DETTO)[0] == ["Verdolini", "Nuova Tinta", "Fulvio"] and "in ordine di «Totale" in nomi(TAVOLA, DETTO)[1], "la tabella dell'imbianchino", nomi(TAVOLA, DETTO))
for detto, prima in (("Metti in cima il più economico", "Verdolini"), ("metti per primo il meno caro", "Verdolini"), ("Fammi una tabella, con il più economico per primo", "Verdolini"), ("in cima ci metti quello che costa di più", "Fulvio"), ("Il più caro in cima.", "Fulvio"),
                     ("voglio vedere per prima la ditta più cara", "Fulvio"), ("mettimi in alto il prezzo più basso", "Verdolini"), ("ordinali con quello che costa meno in cima", "Verdolini"), ("put the cheapest one first", "Verdolini"), ("per primo metti chi chiede meno", "Verdolini"),
                     ("dal più economico al più caro", "Verdolini"), ("dal più caro al più economico", "Fulvio")):
    ver(nomi(TAVOLA, detto)[0][0] == prima, f"in ordine: {detto}", nomi(TAVOLA, detto))
for detto in ("per primo chiama quello che costa meno", "Chiama quello che costa meno per primo", "non mettere per primo quello che costa meno", "Scrivi in cima quale costa meno", "prima dimmi quello che costa meno", "per prima cosa guarda il più economico", "scegli il meno caro",
              "il titolo in alto, e il più economico in grassetto", "In cima metti il titolo, poi quello che costa meno in verde", "in cima metti il titolo e poi il più economico in verde", "Dimmi chi costa meno", "Fammi una tabella coi tre preventivi", "quello che costa meno lo prendiamo, per primo però sentiamo mio cognato"):
    ver(nomi(TAVOLA, detto) == ([r[0] for r in TAVOLA[1:]], ""), f"resta com'era: {detto}", nomi(TAVOLA, detto))

Q = "per primo metti quello che costa meno"
ver(nomi([["Ditta", "Acconto", "Prezzo", "Giorni"], ["A", "500 €", "1.900 €", 3], ["B", "300 €", "2.100 €", 2], ["C", "900 €", "1.700 €", 5]], Q)[0] == ["C", "A", "B"], "l'acconto non e' il prezzo")
ver(nomi([["Ditta", "Senza IVA", "IVA", "Totale"], ["A", 1000, 220, 1220], ["B", 1100, 110, 1210], ["C", 900, 400, 1300]], Q)[0] == ["B", "A", "C"], "fra piu' colonne di soldi conta il totale")
ver(nomi([["Ditta", "Costo", "Note"], ["A", "1.900 euro (IVA compresa)", "x"], ["B", "1.800 euro, IVA compresa", "y"]], Q)[0] == ["B", "A"], "il prezzo con una parola accanto")
ver(nomi([["Ditta", "Totale", "Giorni"], ["A", 300, 2], ["B", 200, 3], ["Totale", 500, 5]], Q)[0] == ["B", "A", "Totale"], "il totale resta in fondo")
for nome, t in (("due prezzi e nessun totale", [["Ditta", "Pareti €", "Soffitti €"], ["A", "900 €", "300 €"], ["B", "800 €", "500 €"]]),
                ("un prezzo che non si sa", [["Ditta", "Prezzo", "Giorni"], ["A", "900 €", 3], ["B", "da vedere", 2], ["C", "800 €", 2]]),
                ("due cifre nella stessa casella", [["Ditta", "Prezzo", "Giorni"], ["A", "900 € + 300 € di soffitti", 3], ["B", "800 €", 2]]),
                ("nessun prezzo", [["Ditta", "Telefono", "Indirizzo"], ["A", "333 5550731", "via Roma"], ["B", "333 5550099", "via Po"]]),
                ("gia' in ordine", [["Ditta", "Prezzo"], ["A", 1], ["B", 2], ["C", 3]])):
    ver(nomi(t, Q) == ([r[0] for r in t[1:]], ""), f"non si tocca: {nome}", nomi(t, Q))

# una tabella sola e' un lavoro solo
ver(tappe.dividi(DETTO) == [], "la tabella dell'imbianchino non si divide", tappe.dividi(DETTO))
CINQUE = "Nei Download ci sono le fatture: mettile in una cartella Fatture, rinominale con la data davanti, poi comprimi la cartella e prepara una mail per il commercialista"
ver(len(tappe.dividi(CINQUE)) >= 3, "un lavoro lungo si divide come prima", tappe.dividi(CINQUE))
for pezzo, quanti in (("sposta le foto nei Documenti", 1), ("a lui manda le foto", 1), ("se i mobili li sposta lui", 0), ("quanti giorni ci mette", 0), ("la spesa me la porta Ines", 0), ("il conto lo paga lui", 0), ("metti le foto in ordine", 1), ("li metti in una cartella", 1)):
    ver(len(list(tappe._comandi(pezzo, True))) == quanti, f"{quanti} cose da fare: {pezzo}", [m[0] for m in tappe._comandi(pezzo, True)])
ver(len(tappe.dividi("Fammi un foglio Excel coi prezzi delle ditte. In cima metti il titolo. Poi rinomina le foto per data. Svuota la cartella Vecchi. Manda una mail a Ines.")) == 4, "«in cima metti» sta col foglio",
    tappe.dividi("Fammi un foglio Excel coi prezzi delle ditte. In cima metti il titolo. Poi rinomina le foto per data. Svuota la cartella Vecchi. Manda una mail a Ines."))

# e va dove ha detto, anche se «per ognuno» fa pensare a tanti file
UN_PEZZO = "Mi fai un foglio solo, in PDF, con una tabella da far vedere a mio marito?"
LETTI = {"a": r"C:\x\Downloads\Preventivi\verdolini.pdf"}
ver(nella_cartella.dove({"richiesta_intera": DETTO, "letti_dove": LETTI}, UN_PEZZO)[0] == "Desktop", "sul desktop, come ha detto")
TANTI = "Mi fai una lettera per ogni cliente? Poi fammi un foglio Excel coi nomi. Salvalo sul desktop."
ver(nella_cartella.dove({"richiesta_intera": TANTI, "letti_dove": LETTI}, "Mi fai una lettera per ogni cliente?")[0] != "Desktop", "le lettere no: sul desktop ci va solo il foglio", nella_cartella.dove({"richiesta_intera": TANTI, "letti_dove": LETTI}, "Mi fai una lettera per ogni cliente?"))
fine()
