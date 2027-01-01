"""«Il programma giorno per giorno, con gli orari e i codici»: diviso per tipo, coi giorni mischiati e un codice in meno (app/giorno_per_giorno.py, 26/12/2026). E «38,50 euro» che nessuno aveva scritto
(app/soldi_letti.py). Prenotazioni inventate.

    python tests/test_giorno_per_giorno.py
"""
from casa_finta import SC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import datetime
import time

from app import documenti, giorno_per_giorno as G, soldi_letti as S, somme

CHIESTO = ("Le prenotazioni di Lisbona sono nella cartella Lisbona sul desktop. Mi servono due documenti, lasciali nella stessa cartella: uno col programma giorno per giorno, con gli orari e i codici di prenotazione, e un altro con quello "
           "che dobbiamo ancora pagare, a chi, e quanto fa in tutto.")
D = "Desktop/Lisbona/"
DOC7 = {
    "andata.txt": "VOLI VERDOLINI - Conferma di prenotazione\nPrenotato il 28/11/2026\n\nVolo VD 318, domenica 14 marzo 2027\nPartenza da Roma ore 10:55, arrivo a Lisbona ore 13:05\nCodice di prenotazione: QX4TRM\nImporto: 236,40 euro, pagato con carta",
    "casa.txt": "Casa Verdolim\nRua do Verdolim 8, Lisbona\nArrivo: domenica 14 marzo 2027, dalle ore 15:00\nPartenza: giovedì 18 marzo 2027, entro le ore 11:00\nCodice: LM-70452\nAcconto già ricevuto: 92,00 euro.\nIl saldo di 300,00 euro si paga all'arrivo.",
    "parcheggio.txt": "Parcheggio Verdolini - aeroporto\nCodice: LP-3307\nIngresso: domenica 14 marzo 2027, ore 8:30\nUscita: giovedì 18 marzo 2027, la sera\nPrezzo: 45,00 euro, si pagano alla cassa quando ritirate l'auto.",
    "cena.txt": "TABERNA DO PINTASSILGO AZUL\nCena con musica dal vivo\nLunedì 15 marzo 2027, ore 20:30\nCodice: TG-8814\nMenù fisso: 76,00 euro, già pagati online il 2/12/2026",
    "gita.txt": "Gite Sul Fiume\nEscursione a Sintra con guida in italiano\nMercoledì 17 marzo 2027, ritrovo alle ore 8:45 davanti alla stazione\nCodice: GF-556\nPrezzo per due persone: 70,00 euro\nDa pagare alla guida il giorno della gita, in contanti",
    "museo.txt": "Museo delle Barche di Carta\n2 biglietti interi\nMartedì 16 marzo 2027\nIngresso alle ore 10:30\nCodice MB-2291\n18,00 euro - pagato",
    "ritorno.txt": "VOLI VERDOLINI - Conferma di prenotazione\nPrenotato il 28/11/2026\n\nVolo VD 327, giovedì 18 marzo 2027\nPartenza da Lisbona ore 17:20, arrivo a Roma ore 21:15\nCodice di prenotazione: RZ9KLP\nImporto: 251,10 euro, pagato con carta"}
stato = lambda **x: {"chiesto": CHIESTO, "user_message": CHIESTO, "sul_pc": True, "documenti_letti": {D + n: t for n, t in DOC7.items()}, "letti_pc": list(DOC7.values()), **x}  # noqa: E731
OGGI = datetime.date(2026, 12, 26)

# ---- 1. i giorni in fila
e = G.eventi(stato(), OGGI)
ver([g.day for g in e] == [14, 15, 16, 17, 18] and [x["codice"] for x in e[datetime.date(2027, 3, 14)]] == ["LP-3307", "QX4TRM", "LM-70452"], "cinque giorni, e il primo in ordine d'ora: parcheggio, volo, casa", {str(g): [(x["ora"], x["codice"]) for x in v] for g, v in e.items()})
ver([(x["ora"], x["codice"]) for x in e[datetime.date(2027, 3, 18)]] == [((11, 0)), "LM-70452"] or [x["codice"] for x in e[datetime.date(2027, 3, 18)]] == ["LM-70452", "RZ9KLP", "LP-3307"], "l'ultimo: si lascia la casa alle 11, il volo alle 17:20, il parcheggio la sera", e[datetime.date(2027, 3, 18)])
n = G.nota(s := stato(), CHIESTO)
ver("GIORNO PER GIORNO" in n and "domenica 14 marzo 2027:\n- ore 8:30: Parcheggio Verdolini" in n and "[codice LM-70452]" in n and "28/11" not in n and "28 novembre" not in n and G.nota(s, CHIESTO) == "", "sotto ai documenti, una volta sola, e il giorno della prenotazione non c'entra", n[:900])
for altro in ("Rinomina le prenotazioni in ordine di data", "Quanto dobbiamo pagare in tutto?", "Apri il programma di contabilità", "Che programma c'è stasera?", "Scrivi la lettera al padrone di casa", None):
    ver(G.nota(stato(), altro) == "", f"non e' questo che ha chiesto: «{str(altro)[:46]}»", G.nota(stato(), altro)[:100])
for lui in ("Make me an itinerary with times", "a day-by-day plan of the trip", "Mach mir einen Plan Tag für Tag", "un programme jour par jour", "el plan día a día", "o roteiro da viagem", "Fammi il programma del viaggio", "prepara una scaletta con gli orari"):
    ver(G.vuole(lui), f"si': «{lui}»")
ver(G.nota({"documenti_letti": {"a.txt": "ciao", "b.txt": "14 marzo 2027"}}, CHIESTO) == "" and G.nota({}, CHIESTO) == "" and G.eventi({"documenti_letti": {"a": None}}) == {}, "un giorno solo, o niente: zitto")

# ---- 2. il documento che sta per scrivere
PER_TIPO = {"formato": "word", "titolo": "Programma Lisbona - Marzo 2027", "sezioni": [
    {"titolo": "Volo di andata", "punti": ["Volo VD 318 domenica 14 marzo 2027, partenza ore 10:55", "Codice: QX4TRM"]}, {"titolo": "Alloggio", "punti": ["Casa Verdolim", "Arrivo domenica 14 marzo 2027 ore 15:00", "Partenza giovedì 18 marzo 2027 entro le 11:00"]},
    {"titolo": "Parcheggio", "punti": ["Codice: LP-3307", "Ingresso domenica 14 marzo 2027 ore 8:30", "Uscita giovedì 18 marzo 2027 la sera"]}, {"titolo": "Escursione", "punti": ["Mercoledì 17 marzo 2027, ritrovo ore 8:45", "Codice: GF-556"]},
    {"titolo": "Museo", "punti": ["Martedì 16 marzo 2027, ingresso ore 10:30", "Codice: MB-2291"]}]}
s = stato()
a, nota, no = G.in_fila(s, PER_TIPO)
ver(no.startswith("NON SCRITTO") and "i giorni non sono in fila" in no and "manca lunedì 15 marzo 2027" in no and "«LM-70452» (casa.txt)" in no and "«RZ9KLP» (ritorno.txt)" in no and "domenica 14 marzo 2027:\n- ore 8:30" in no, "diviso per tipo, senza un giorno e senza tre codici: ci si ferma, coi giorni pronti", no[:900])
ver(G.in_fila(s, PER_TIPO)[2] == "", "una volta sola: se insiste passa")
BENE = {"formato": "word", "titolo": "Programma Lisbona", "sezioni": [{"titolo": G._bella(g).capitalize(), "punti": [f"ore {x['ora'][0]}:{x['ora'][1]:02d} {x['titolo']}, codice {x['codice']}" if x["ora"] else f"{x['titolo']}, codice {x['codice']}" for x in v]} for g, v in e.items()]}
ver(G.in_fila(stato(), BENE) == (BENE, "", ""), "fatto bene: passa", G.in_fila(stato(), BENE)[2][:400])
A_RIGHE = {"azione": "scrivi", "file": [D + "programma.txt"], "testo": "PROGRAMMA\n" + "\n".join(f"{g.day}/{g.month}/{g.year} " + "; ".join(f"{x['ora'][0]}:{x['ora'][1]:02d} {x['codice']}" if x["ora"] else x["codice"] for x in v) + (" (la casa si lascia il 18 marzo)" if g.day == 14 else "") for g, v in e.items())}
ver(G.in_fila(stato(), A_RIGHE)[2] == "", "una riga per giorno, e nella prima si parla anche dell'ultimo: passa", G.in_fila(stato(), A_RIGHE)[2][:300])
PAGARE = {"formato": "word", "titolo": "Da pagare a Lisbona", "sezioni": [{"titolo": "Importi da saldare", "punti": ["Casa Verdolim: saldo 300,00 euro, il 14 marzo", "Parcheggio: 45,00 euro, il 18 marzo", "Escursione: 70,00 euro, il 17 marzo", "Totale 415,00 euro"]}]}
ver(G.in_fila(stato(), PAGARE)[2] == "", "quello che resta da pagare non e' il programma: passa", G.in_fila(stato(), PAGARE)[2][:300])
ver(G.in_fila({**stato(), "chiesto": "Fammi l'elenco dei codici", "user_message": "Fammi l'elenco dei codici"}, PER_TIPO)[2] == "", "non l'ha chiesto giorno per giorno: passa")
for strano in ({}, {"sezioni": "x"}, {"sezioni": [None, 3, {"titolo": None, "punti": None}]}, {"testo": None}, {"azione": "cambia_testo"}):
    ver(G.in_fila(stato(), strano)[2] == "" or strano, f"dati strani: {str(strano)[:40]}")
t0 = time.time()
G.in_fila({**stato(), "documenti_letti": {f"{i}.txt": f"Titolo {i}\n{i % 28 + 1} marzo 2027 ore 10:30\nCodice: AB-{1000 + i}\n" + "riga 12:30 di testo lunga 14/3 " * 300 for i in range(24)}}, {"titolo": "Programma", "testo": "14 marzo 2027 ore 10:30 AB-1000 " * 3000})
ver(time.time() - t0 < 3, "svelta", f"{time.time() - t0:.1f} s")

# ---- 3. un prezzo che nessuno ha scritto
s = stato()
q = S.quali(s)
ver("«gita.txt»: Prezzo per due persone: 70,00 euro" in q and "«parcheggio.txt»: Prezzo: 45,00 euro" in q, "i soldi letti davvero, documento per documento", q[:600])
ver(S.sconosciuti(s, CHIESTO, "71.35 + 45 + 38.5") == ["71.35", "38.5"] and S.sconosciuti(s, CHIESTO, "300 + 45 + 70") == [] and S.sconosciuti(s, CHIESTO, "70 * 2 * 1.22") == [], "nel conto, le cifre mai lette", S.sconosciuti(s, CHIESTO, "71.35 + 45 + 38.5"))
testo, vale = S.dopo_il_conto(s, CHIESTO, "71.35 + 45 + 38.5", "71.35 + 45 + 38.5 = 154.85")
ver(not vale and "«71.35», «38.5» non sono in niente" in testo and "70,00 euro" in testo, "il risultato torna con quello che non va, e coi numeri veri", testo[:300])
ver(S.dopo_il_conto(s, CHIESTO, "300 + 45 + 70", "300 + 45 + 70 = 415") == ("300 + 45 + 70 = 415", True) and S.dopo_il_conto({}, "quanto fa 71.35 + 38.5?", "71.35 + 38.5", "x") == ("x", True), "coi numeri veri, o senza computer: com'era")
RISPOSTA = "Da pagare:\n- Casa: 300,00 €\n- Parcheggio: 45,00 €\n- Escursione: 38,50 €\nTotale: 383,50 €"
m = next(x for x in somme._SOLDI.finditer(RISPOSTA) if "38,50" in x[0])
nota = somme._inventato(s, CHIESTO, RISPOSTA, m)
ver("«38,50» non c'e' in quello che hai letto" in nota and "71.35" not in nota and "38.5»" not in nota and "70,00 euro" in nota, "la correzione porta i prezzi veri, e nessun conto d'esempio da copiare", nota)
ver(S.verita(s, RISPOSTA, CHIESTO).startswith("Attenzione: «38,50»") and S.verita(s, RISPOSTA.replace("38,50", "70,00").replace("383,50", "415,00"), CHIESTO) == "", "se resta li', l'utente lo sa; e con quelli giusti niente", (S.verita(s, RISPOSTA, CHIESTO), S.verita(s, RISPOSTA.replace("38,50", "70,00").replace("383,50", "415,00"), CHIESTO)))

# ---- 4. la richiesta intera: diviso per tipo, fermato, rifatto
pulita()
(SC / "Lisbona").mkdir()
for nome, testo in DOC7.items():
    (SC / "Lisbona" / nome).write_text(testo, encoding="utf-8")
TUTTI = {"azione": "leggi", "cartella": "Desktop/Lisbona", "file": list(DOC7)}
r, v = jack(CHIESTO, [("pc_file_leggi", TUTTI)], [("crea_file", {**PER_TIPO, "cartella": "Desktop/Lisbona"})], [("crea_file", {**BENE, "cartella": "Desktop/Lisbona"})], [("crea_file", {**PAGARE, "cartella": "Desktop/Lisbona"})],
            [("calcola", {"espressione": "300 + 45 + 70"})], "Il programma e quello che resta da pagare sono nella cartella Lisbona: in tutto 415,00 euro.")
detti = [x for m in v[-1] if m["role"] == "tool" and not (x := str(m["content"])).startswith("PC1: ")]
detti = [detti[0], *(x for x in detti[1:] if not x.startswith("7 documenti"))]   # l'AI finta li rilegge
ver("GIORNO PER GIORNO" in detti[0] and detti[1].startswith("NON SCRITTO") and sorted(p.name for p in (SC / "Lisbona").glob("*.docx")) == ["Da pagare a Lisbona.docx", "Programma Lisbona.docx"], "i giorni sotto ai documenti, il primo programma fermato, il secondo scritto", (detti[0][-300:], detti[1][:200], [p.name for p in (SC / "Lisbona").iterdir()]))
ver("415" in r["reply"] and "Attenzione" not in r["reply"], "e la risposta passa com'e'", r["reply"][-300:])
# ---- la prenotazione di un altro viaggio: il controllo la faceva aggiungere (1/1/2027)
ALTRO = "Desktop/Lisbona/conferma.txt"
TRIESTE = "HOTEL SCOGLIETTO - Trieste\nOspite: Ines Poli, 1 persona\nDal 3 al 5 giugno 2027, due notti\nLa camera è pronta dalle 15:00\nCodice della prenotazione: 77120"
con_altro = lambda chi=CHIESTO: {**stato(chiesto=chi, user_message=chi), "documenti_letti": {**{D + n: x for n, x in DOC7.items()}, ALTRO: TRIESTE}}  # noqa: E731
n = G.nota(con_altro(), CHIESTO)
ver("giugno" not in n.split("NON SONO")[0] and "NON SONO DI QUESTO VIAGGIO" in n and "«conferma.txt»" in n, "l'albergo di giugno non entra nei giorni, e si dice", n[-300:])
giusto = {"formato": "word", "titolo": "Programma Lisbona", "sezioni": [{"titolo": G._bella(g), "testo": "\n".join(f"- ore {e['ora'][0]}:{e['ora'][1]:02d}: {e['titolo']} - codice {e['codice']}" if e["ora"] else f"- {e['titolo']} codice {e['codice']}" for e in v)} for g, v in G.eventi(stato(), OGGI).items()]}
ver(G.in_fila(con_altro(), giusto)[2] == "", "il programma giusto passa, senza «manca il 3 giugno»", G.in_fila(con_altro(), giusto)[2][:200])
sbagliato = {**giusto, "sezioni": [*giusto["sezioni"], {"titolo": "giovedì 3 giugno 2027", "testo": "- ore 15:00: Hotel Scoglietto, codice 77120"}]}
ver("altro viaggio" in G.in_fila(con_altro(), sbagliato)[2], "e se ce lo mette, si dice di toglierlo", G.in_fila(con_altro(), sbagliato)[2][:200])
ver(G.del_viaggio(G.eventi(con_altro(), OGGI), "il programma del viaggio di giugno, giorno per giorno")[1] != ["conferma.txt"], "se ha detto giugno, vale giugno")
ver(G.del_viaggio({datetime.date(2027, 3, 1): [{"doc": "a"}], datetime.date(2027, 5, 1): [{"doc": "b"}]}, "giorno per giorno")[1] == [], "due gite lontane e basta: restano tutte e due")
# ---- il giorno della settimana lo sa il calendario, e «l'ho lasciata fuori» si dice in chat (AI vera, due volte su due, 1/1/2027)
GIUSTI = [s["titolo"] for s in giusto["sezioni"]]
spostati = {**giusto, "sezioni": [{**s, "titolo": " ".join([G._GIORNI["it"][(G._GIORNI["it"].index(s["titolo"].split()[0]) + 1) % 7], *s["titolo"].split()[1:]])} for s in giusto["sezioni"]]}
a, nota, no = G.in_fila(con_altro(), spostati)
ver([s["titolo"] for s in a["sezioni"]] == GIUSTI and not no and "l'ha corretto l'app" in nota, "i giorni della settimana tornano quelli veri", ([s["titolo"] for s in a["sezioni"]], nota, no))
con_nota = {**giusto, "sezioni": [*giusto["sezioni"][:-1], {**giusto["sezioni"][-1], "testo": giusto["sezioni"][-1]["testo"] + "\nBuon viaggio! Conferma albergo a Trieste (giugno, codice 77120): non fa parte di questo viaggio, l'ho lasciata fuori."}, {"titolo": "Nota", "testo": "L'albergo di Trieste l'ho lasciato fuori."}]}
a, nota, no = G.in_fila(con_altro(), con_nota)
ver(not no and "Trieste" not in str(a) and "77120" not in str(a) and "Buon viaggio!" in str(a) and len(a["sezioni"]) == len(giusto["sezioni"]) and "TOLTO DAL DOCUMENTO" in nota, "la nota sull'altro viaggio non resta nel foglio, il resto si'", (a["sezioni"][-1], nota, no))
ver(G.in_fila(con_altro(), giusto)[:2] == (giusto, ""), "a quello giusto non si tocca una virgola", G.in_fila(con_altro(), giusto)[1])
s = con_altro()
G.in_fila(s, sbagliato)
ver([x["titolo"] for x in G.in_fila(s, spostati)[0]["sezioni"]] == GIUSTI, "anche la seconda volta, dopo che si e' gia' fermato")
# ---- «l'ultimo giorno la camera si lascia entro le 10:30», e nel programma per i genitori non c'era (AI vera, 1/1/2027)
def con_entro(riga):
    docs = {D + n: x for n, x in DOC7.items()}
    primo = next(iter(docs))
    return {**stato(), "documenti_letti": {**docs, primo: docs[primo] + "\n" + riga}}


TUTTO = {**giusto, "sezioni": [{**s, "testo": s["testo"] + "\n" + "; ".join(r for r, d, _o in G.da_rispettare(stato(), G.del_viaggio(G.eventi(stato()), CHIESTO)[0]))} for s in giusto["sezioni"]]}
LASCIA = "L'ultimo giorno la camera si lascia entro le 10:35."
ver("E QUESTE ORE" in (n := G.nota(con_entro(LASCIA), CHIESTO)) and "entro le 10:35" in n, "le ore da rispettare stanno gia' nella nota", n[-400:])
s = con_entro(LASCIA)
a, _n, no = G.in_fila(s, TUTTO)
ver("mancano delle ore da rispettare" in no and "10:35" in no and G.in_fila(s, TUTTO)[2] == "", "se ne salta una ci si ferma, una volta", no[:400])
ver(G.in_fila(con_entro(LASCIA), {**TUTTO, "sezioni": [*TUTTO["sezioni"][:-1], {**TUTTO["sezioni"][-1], "testo": TUTTO["sezioni"][-1]["testo"] + "\n- lasciare la camera prima delle 10:35"}]})[2] == "", "se c'e', detta a parole sue, passa")
for riga in ("Cancellazione gratuita entro le 18:35 del giorno prima.", "Per assistenza telefonare entro le 19:35.", "La colazione è dalle 7:35.", "Saldo entro le 12:35 in contanti."):
    ver(G.in_fila(con_entro(riga), TUTTO)[2] == "", "queste non sono del programma", (riga, G.in_fila(con_entro(riga), TUTTO)[2][:200]))
ver(G._ore_di("presentarsi entro le 20") == {"20:00"} and G._ore_di("entro le 20 persone") == set(), "«entro le 20»")
# ---- nella cartella c'e' anche un altro viaggio, e spariva l'ultimo giorno; e il diario dell'anno scorso (ricontrollo dell'1/1/2027)
DOCS = {"volo.txt": "Volo Bergamo-Palermo\nlunedì 12 aprile 2027, ore 9:30\ncodice AB12CD", "casa.txt": "Casa Aurora Palermo\n12 aprile 2027, partenza 14 aprile 2027\ncodice HT5566", "gita.txt": "Gita a Cefalù\n13 aprile 2027 ore 10:00\ncodice GT7788",
        "trieste.txt": "Prenotazione Hotel Miramare Trieste\n3 giugno 2027\ncodice TS9900"}
CHI2 = "Mi fai il programma giorno per giorno del viaggio di aprile, coi codici?"
def con(docs, chi=CHI2): return {**stato(chiesto=chi, user_message=chi), "documenti_letti": docs}  # noqa: E704
TRE = {"formato": "word", "titolo": "Programma", "sezioni": [{"titolo": "Lunedì 12 aprile 2027", "testo": "Ore 9:30 volo per Palermo, AB12CD.\nCasa Aurora, HT5566. La colazione non è compresa nella prenotazione."}, {"titolo": "Martedì 13 aprile 2027", "testo": "Ore 10:00 gita a Cefalù, GT7788.\nPranzo fuori. Rientro in hotel per le 19."},
       {"titolo": "Mercoledì 14 aprile 2027", "testo": "Entro le 10:00 bagagli fuori dalla stanza dell'hotel.\nLa prenotazione del taxi non è confermata."}]}
ver(G.in_fila(con(DOCS), TRE) == (TRE, "", ""), "«bagagli fuori dall'hotel» resta, e il giorno anche", G.in_fila(con(DOCS), TRE)[1:])
a, _n, _no = G.in_fila(con(DOCS), {**TRE, "sezioni": [*TRE["sezioni"][:2], {"titolo": "Mercoledì 14 aprile 2027", "testo": "L'hotel di Trieste l'ho lasciato fuori."}]})
ver(len(a["sezioni"]) == 3, "un giorno intero non sparisce mai", a["sezioni"])
TAB = {"formato": "word", "titolo": "Programma", "sezioni": [{"titolo": "Programma", "tabella": [["Giorno", "Ora", "Cosa", "Note"], ["Lunedì 12 aprile 2027", "9:30", "Volo AB12CD", "Casa Aurora HT5566"], ["Martedì 13 aprile 2027", "10:00", "Gita GT7788", "Trieste non è di questo viaggio"], ["Mercoledì 14 aprile 2027", "", "Partenza", "taxi"]]}]}
a, _n, _no = G.in_fila(con(DOCS), TAB)
ver([len(r) for r in a["sezioni"][0]["tabella"]] == [4, 4, 4, 4] and a["sezioni"][0]["tabella"][2][3] == "", "nella tabella la casella resta al suo posto", a["sezioni"][0]["tabella"])
VECCHI = {"volo.txt": "Volo Bergamo-Palermo\nvenerdì 12 giugno, ore 9:30\ncodice AB12CD", "casa.txt": "Casa Aurora Palermo\narrivo venerdì 12 giugno, partenza lunedì 15 giugno\ncodice HT5566", "gita.txt": "Gita a Cefalù\nsabato 13 giugno ore 10:00\ncodice GT7788"}
DIARIO = {"formato": "word", "titolo": "Programma", "sezioni": [{"titolo": "Venerdì 12 giugno", "testo": "Ore 9:30 volo per Palermo, AB12CD. Casa Aurora, HT5566"}, {"titolo": "Sabato 13 giugno", "testo": "Ore 10:00 gita a Cefalù, GT7788"}, {"titolo": "Lunedì 15 giugno", "testo": "Partenza"}]}
ver(G.in_fila(con(VECCHI, "Mi fai il diario giorno per giorno del viaggio di giugno scorso?"), DIARIO)[0] == DIARIO, "vale il giorno scritto nei biglietti")
fine()
