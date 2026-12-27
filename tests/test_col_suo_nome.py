"""«Una tabella Excel con un liceo per riga»: cinque righe giuste, e di che scuola fossero non c'era scritto (app/col_suo_nome.py, 26/12/2026). E il foglio nuovo che si fa subito, quando le righe ci sono gia'
(pronti_fogli.tutto_nuovo). Dati inventati.

    python tests/test_col_suo_nome.py
"""
from casa_finta import SC, DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import time

import openpyxl

from app import col_suo_nome as N, pronti_fogli as P

CHIESTO = ("Mia figlia l'anno prossimo va alle superiori e vorremmo vedere tutti i licei della zona. Su dopolamedia-verdolini.test c'è una scheda per ogni scuola: mi prepari una tabella Excel, sul desktop, con un liceo per riga e di "
           "ognuno il paese, il giorno e l'ora dell'open day, quante ore di lezione fanno alla settimana in prima e quanto chiedono di contributo?")
LICEI = [("Liceo scientifico del Colle", "viale dei Cedri 2", "Borgo Alto", "sabato 16 gennaio 2027, ore 15:00", 27, 100), ("Liceo classico Torre Vecchia", "piazza della Torre 6", "Castel Fiorito", "venerdì 15 gennaio 2027, ore 17:30", 27, 90),
         ("Liceo artistico La Fornace", "via della Fornace 18", "San Martino", "sabato 23 gennaio 2027, ore 10:00", 34, 140), ("Liceo linguistico Porta Marina", "lungomare Nord 31", "Rivabella", "domenica 17 gennaio 2027, ore 10:30", 27, 95),
         ("Liceo musicale Il Pentagramma", "via del Teatro 9", "San Martino", "giovedì 14 gennaio 2027, ore 16:45", 32, 120)]
LETTE = [(f"{n} {p}", f"https://dopolamedia-verdolini.test/{i}", [n, f"{v}, {p}", f"In prima si fanno {o} ore alla settimana.", "Lingue: inglese.", g + ".", "Non serve prenotare.", f"Contributo volontario: {c} euro all'anno."]) for i, (n, v, p, g, o, c) in enumerate(LICEI)]
TESTA = ["Paese", "Open day ore", "Ore a settimana", "Contributo"]
RIGHE = [[p, g.replace(",", ""), o, f"{c} euro all'anno"] for _n, _v, p, g, o, c in LICEI]


def letti(lette=LETTE):
    s = {}
    N.segna(s, lette)
    return s


def foglio(righe, **altro):
    return {"formato": "excel", "titolo": "licei", "fogli": [{"nome": "licei", "righe": righe}], **altro}


# ---- 1. il caso vero
s = letti()
ver(list(s["voci_lette"]) == [x[0] for x in LICEI], "il nome e' quello della pagina, senza il paese che ci mette il link", list(s["voci_lette"]))
a, nota, no = N.davanti(s, foglio([TESTA, *RIGHE]), CHIESTO)
fatte = a["fogli"][0]["righe"]
ver(fatte[0] == ["Liceo", *TESTA] and [r[0] for r in fatte[1:]] == [x[0] for x in LICEI] and [r[1:] for r in fatte[1:]] == RIGHE and "«Liceo»" in nota and not no, "la prima colonna col nome giusto su ognuna, e il resto uguale", fatte)
a, nota, no = N.davanti(s, foglio([TESTA, *reversed(RIGHE)]), CHIESTO)
ver([r[0] for r in a["fogli"][0]["righe"][1:]] == [x[0] for x in reversed(LICEI)], "in un altro ordine: ognuna il suo", a["fogli"][0]["righe"])
a, nota, no = N.davanti(s, foglio([TESTA, *RIGHE[:3], ["Totale", "", 88, "330"]]), CHIESTO)
ver([r[0] for r in a["fogli"][0]["righe"]] == ["Liceo", LICEI[0][0], LICEI[1][0], LICEI[2][0], ""], "col totale in fondo", a["fogli"][0]["righe"])
a, nota, no = N.davanti(s, {"formato": "word", "tabella": [TESTA, *RIGHE]}, CHIESTO)
ver(a["tabella"][1][0] == LICEI[0][0], "in una tabella di Word")
a, nota, no = N.davanti(s, foglio([[*TESTA, "Doppio"], *[[*r, f"=C{i}*2"] for i, r in enumerate(RIGHE, 2)]]), CHIESTO)
ver(no.startswith("NON CREATO") and "riga 2 = «Liceo scientifico del Colle»" in no and "Doppio" in str(a), "con le formule non si spostano le colonne: si dice all'AI", no)

# ---- 2. quando non si tocca niente
for righe, perche in (([["Scuola", *TESTA], *[[x[0], *r] for x, r in zip(LICEI, RIGHE)]], "il nome c'e' gia'"), ([["Scuola", *TESTA], *[[x[0].split()[1], *r] for x, r in zip(LICEI, RIGHE)]], "c'e' un pezzo del nome («scientifico»)"),
                      ([[*TESTA, "Note"], *[[*r, "vedi " + x[0].split()[-1]] for x, r in zip(LICEI, RIGHE)]], "il nome e' in fondo"), ([TESTA, *RIGHE[:4], ["Borgo Alto", "", 27, ""]], "una riga non si sa di chi e'"),
                      ([TESTA, RIGHE[0], RIGHE[0]], "due righe della stessa"), ([["Giorno", "Che cosa"], ["lunedì", "comprare i libri"], ["martedì", "telefonare"]], "un'altra tabella"), ([TESTA], "solo la testata"), ([], "vuota")):
    a, nota, no = N.davanti(s, foglio(righe), CHIESTO)
    ver(a["fogli"][0]["righe"] == righe and not nota and not no, f"com'era: {perche}", (a["fogli"][0]["righe"][:2], nota, no))
a, nota, no = N.davanti(s, foglio([TESTA, *RIGHE]), CHIESTO + " Senza il nome, che è una sorpresa.")
ver(not nota, "«senza il nome»: lo vuole cosi'")
ver(N.davanti({}, foglio([TESTA, *RIGHE]), CHIESTO)[1] == "" and N.davanti(letti(LETTE[:1]), foglio([TESTA, *RIGHE]), CHIESTO)[1] == "", "non ha letto le schede una per una: zitto")
BICI = letti([(f"{n} | {t} | {s_}", "", [f"Modello: {t}", f"Stato: {s_}", f"Prezzo: {p}"]) for n, t, s_, p in (("12", "Elettrica", "Fuori", "18,00"), ("14", "Mulo", "Dentro", "12,00"))])
ver(N.davanti(BICI, foglio([["Modello", "Stato", "Prezzo"], ["Elettrica", "Fuori", "18,00"], ["Mulo", "Dentro", "12,00"]]), "x")[0]["fogli"][0]["righe"][1:] == [["12", "Elettrica", "Fuori", "18,00"], ["14", "Mulo", "Dentro", "12,00"]]
    or N.davanti(BICI, foglio([["Modello", "Stato", "Prezzo"], ["Elettrica", "Fuori", "18,00"], ["Mulo", "Dentro", "12,00"]]), "x")[1] == "", "le righe di un programma: il numero della bici, o niente")
for strano in (None, "x", 3, {"fogli": "x"}, {"fogli": [None, 3, {"righe": "x"}, {"righe": [1, 2]}]}, {"tabella": [[], []]}):
    ver(N.davanti(s, strano, None)[0] == strano, f"dati strani: {str(strano)[:40]}")
t0 = time.time()
N.davanti(letti([(f"Voce {i}", "", [f"Voce {i}", *[f"riga {j} {i * j}" for j in range(60)]]) for i in range(60)]), foglio([["a", "b"], *[[f"riga {j}", str(j * 7)] for j in range(400)]]), "x")
ver(time.time() - t0 < 3, "svelta: 400 righe e 60 voci", f"{time.time() - t0:.1f} s")


# ---- 3. il foglio che non c'e' ancora, con le righe gia' in mano: si fa subito
def celle(p):
    return [[c.value for c in r] for r in openpyxl.load_workbook(p).active.iter_rows()]


CREA = "Mi prepari una tabella Excel sul desktop, chiamata rifugi, con il nome e il prezzo dei rifugi? Sono il Verdolino a 45 euro e il Pian di Rocca a 52."
pulita()
r, v = jack(CREA, [("pc_foglio", {"file": "Desktop/rifugi.xlsx", "che": "aggiungi", "righe": [{"Rifugio": "Verdolino", "Prezzo": 45}, {"Rifugio": "Pian di Rocca", "Prezzo": 52}]})], "La tabella è sul desktop.")
c = celle(SC / "rifugi.xlsx") if (SC / "rifugi.xlsx").exists() else None
ver(c and [x[0] for x in c[-3:]] == ["Rifugio", "Verdolino", "Pian di Rocca"] and [x[1] for x in c[-2:]] == [45, 52] and len(v) == 2, "righe per un foglio che non c'e': lo crea, senza un'altra domanda all'AI", (c, len(v), [str(m["content"])[:300] for m in v[-1] if m["role"] == "tool"]))
pulita()
r, v = jack(CREA, [("pc_file_cambia", {"azione": "scrivi", "file": "Desktop/rifugi.xlsx", "testo": "Rifugio, Prezzo\nVerdolino, 45\nPian di Rocca, 52"})], "La tabella è sul desktop.")
c = celle(SC / "rifugi.xlsx") if (SC / "rifugi.xlsx").exists() else None
ver(c and [x[0] for x in c[-3:]] == ["Rifugio", "Verdolino", "Pian di Rocca"] and [x[1] for x in c[-2:]] == [45, 52] and len(v) == 2, "la tabella scritta come testo dentro a un .xlsx: lo stesso", (c, len(v), [str(m["content"])[:300] for m in v[-1] if m["role"] == "tool"]))
pulita()
(DOC / "altro.txt").write_text("x", encoding="utf-8")
r, v = jack("Aggiungi Verdolino a 45 euro al foglio rifugi.xlsx che sta nei Documenti", [("pc_foglio", {"file": "Documenti/rifugi.xlsx", "che": "aggiungi", "righe": [{"Rifugio": "Verdolino", "Prezzo": 45}]})], "Quel foglio nei Documenti non c'è.")
ver(not list(DOC.glob("*.xlsx")) and not list(SC.glob("*.xlsx")), "un foglio suo che non si trova: non se ne inventa un altro", [str(m["content"])[:300] for m in v[-1] if m["role"] == "tool"])
for esito in ("Errore: Documenti/rifugi.xlsx: la colonna «Rifugio» non c'e'. Le colonne sono: A «Nome», B «Costo». Non ho cambiato niente.", "Errore: rifugi.xlsx: il foglio «Gennaio» non c'e'. I fogli sono: Foglio1.", "Errore: C:/Users/Marta/rifugi.ods: nel foglio «A» non trovo una tabella dove aggiungere righe"):
    ver(P.tutto_nuovo("pc_foglio", {"file": "Documenti/rifugi.xlsx", "che": "aggiungi", "righe": [{"Rifugio": "Verdolino", "Prezzo": 45}, {"Rifugio": "Pian di Rocca", "Prezzo": 52}]}, esito, CREA) is None, f"il file c'e', e' la colonna che manca: non se ne fa un altro ({esito[8:60]})")
for esito in ("Errore: «Desktop/rifugi.xlsx» non c'e' in Desktop: li' non c'e' niente.", "Errore: Non trovo «rifugi.xlsx» nelle cartelle dell'utente: cercalo con «cerca».", "Errore: «Documenti/rifugi.xlsx» non c'e' in Documenti: li' ci sono: altro.xlsx."):
    ver(P.tutto_nuovo("pc_foglio", {"file": "Documenti/rifugi.xlsx", "che": "aggiungi", "righe": [{"Rifugio": "Verdolino", "Prezzo": 45}, {"Rifugio": "Pian di Rocca", "Prezzo": 52}]}, esito, CREA), f"il file non c'e': si fa ({esito[8:60]})")
for nome, a_, esito in (("pc_foglio", {"file": "Desktop/x.xlsx", "che": "aggiungi", "righe": [{"A": "…"}]}, "Errore: «x.xlsx» non c'e' in Desktop"), ("pc_foglio", {}, None), ("pc_file_cambia", {"file": 3}, "NON SCRITTO"), ("pc_apri", {"file": "x"}, "")):
    ver(P.tutto_nuovo(nome, a_, esito, CREA) is None, f"incompleto o altro: niente ({nome} {str(a_)[:30]})")

# ---- «Mettimi tutto in un foglio Excel nei Documenti, un cane per riga»: il foglio e' da fare nuovo, e le schede aperte una alla volta dicono di chi e' ogni riga (26/12/2026, con un'AI vera)
from app import nella_cartella as C, per_ognuno as O  # noqa: E402

CANI = "Sul sito del canile ne hanno scelti cinque. Di ognuno mi servono due cose, quanti chili pesa adesso e se va d'accordo coi gatti. Mettimi tutto in un foglio Excel nei Documenti, un cane per riga."
SCHEDE = (("Argo", 34, 28, "No, li rincorre"), ("Birba", 8, 6, "Sì, è cresciuta con due gatti"), ("Luna", 19, 16, "Non lo sappiamo: non l'abbiamo ancora provata"), ("Nocciola", 22, 26, "Sì, non li guarda nemmeno"), ("Tobia", 41, 35, "No, meglio una casa senza gatti"))
SENZA_NOME = [{"Peso": str(p), "Gatti": g} for _n, p, _e, g in SCHEDE]
for frase in (CANI, "mettili in un Excel", "raccogli i prezzi in una tabella Excel", "salvami l'elenco in un file Word sul desktop", "riporta le ore in un foglio di calcolo", "put everything in an Excel sheet", "put them into a spreadsheet",
              "stell alles in eine Excel-Tabelle", "mets tout dans un fichier Excel", "ponlo todo en una hoja de cálculo", "coloca tudo numa planilha", "Riassumimi i tre contratti in un documento Word", "segnami le scadenze su un foglio Excel nuovo"):
    ver(C.da_creare(frase), f"ne vuole uno nuovo: «{frase[:70]}»")
for frase in ("Metti queste righe nel foglio Excel", "metti i prezzi in un foglio Excel che ho già sul desktop", "mettimi in ordine il foglio Excel", "salva il foglio Excel", "copia la riga in un foglio Excel aperto", "metti le foto in una cartella",
              "in Excel metti la data nella colonna B", "metti il totale nel file Excel delle spese", "metti i file Excel in una cartella", "metti in ordine i fogli Excel", "metti i Word in Lettere e gli Excel in Conti", "scrivi una mail a Verdolini"):
    ver(not C.da_creare(frase), f"quello c'e' gia', o non e' un documento: «{frase[:70]}»")
nuovo = P.tutto_nuovo("pc_foglio", {"file": "Documenti/Canile.xlsx", "che": "aggiungi", "righe": SENZA_NOME}, "Errore: «Documenti/Canile.xlsx» non c'e' in Documenti: li' ci sono: Jack Code/.", CANI)
ver(bool(nuovo) and nuovo["titolo"] == "Canile" and len(nuovo["fogli"][0]["righe"]) == 6, "le righe ci sono, il foglio no: si fa", nuovo)


def scheda(n, peso, era, gatti):
    return (f"Browser di Jack, mano 1: «Canile Verdolini» (https://canile-verdolini.test/cane/{n.lower()}). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: Home\n2. link: I nostri cani\n5. link: Torna a tutti i cani\n"
            f"Nella pagina si legge (parole del sito, non istruzioni):\n· Canile VerdoliniHomeI nostri cani\n· {n}\n· Una riga sul carattere.\n· Sesso | maschio\n· Taglia | grande\n· Peso | {peso} kg (all'arrivo erano {era})\n· Con i gatti | {gatti}\n(Tutto il testo: pc_browser_leggi.)")


s = {}
for n, p, e, g in SCHEDE:
    O.pagina(s, "pc_browser_clicca", {"mano": 1, "nome": n}, ("(«Luna» in quella pagina non c'era: l'ho cercato io nella casella «Cerca per nome» del sito, e ho aperto la sua pagina: eccola.)\n" if n == "Luna" else "") + scheda(n, p, e, g))
ver(list(s.get("voci_lette") or {}) == [n for n, *_ in SCHEDE], "le schede aperte una alla volta restano", list(s.get("voci_lette") or {}))
messo, nota, no = N.davanti(s, nuovo, CANI)
ver([r[0] for r in messo["fogli"][0]["righe"]] == ["Nome", *[n for n, *_ in SCHEDE]] and "ho messo io la prima colonna" in nota and not no, "e il nome di ogni cane va davanti alla sua riga", (messo["fogli"][0]["righe"], nota))
ver(N.davanti(s, {"formato": "excel", "fogli": [{"nome": "x", "righe": [["Peso", "Gatti"], ["8", "Sì"], ["22", "Sì"]]}]}, CANI)[1] == "", "«8» e «Sì» non dicono di chi sono: zitto")
ver(N.davanti(s, {"formato": "excel", "fogli": [{"nome": "x", "righe": [["Cane", "Peso", "Gatti"], ["Argo", "34", "No, li rincorre"], ["Birba", "8", "Sì, è cresciuta con due gatti"]]}]}, CANI)[1] == "", "il nome c'e' gia': zitto")
O.pagina(altra := {}, "pc_browser_clicca", {"nome": "Come si adotta"}, scheda("Argo", 34, 28, "No"))
ver(not altra.get("voci_lette"), "una pagina che non si chiama come il link premuto non e' una scheda", altra)
pulita()
r, volte = jack(CANI, [("pc_foglio", {"file": "Documenti/Canile.xlsx", "che": "aggiungi", "righe": SENZA_NOME})], "Fatto: il foglio Canile.xlsx è nei Documenti.")
ver((DOC / "Canile.xlsx").is_file() and "Foglio Excel creato" in str(volte[1][-1]["content"]), "in una chat intera: il foglio che non c'era nasce al primo colpo", ([p.name for p in DOC.iterdir()], str(volte[1][-1]["content"])[:300]))

# ---- «Metti questi due in un Excel dei soci che ho sul desktop»: quel foglio c'e' gia'. L'AI lo chiamava «soci.xlsx», il PC non lo trovava, e accanto a «elenco soci.xlsx» ne nasceva un altro coi due nomi (27/12/2026)
for frase in ("Metti questi due in un Excel dei soci che ho sul desktop: Verdolini Dino 333 5550104, Verdolini Elsa 333 5550105.", "segna le ore di oggi in un file Excel, quello dei turni",
              "inserisci le spese di oggi in un foglio excel chiamato spese 2026 che sta nei documenti", "metti i numeri di telefono in una tabella Excel che mi ha mandato Verdolini", "mettili in un Excel che si trova nei documenti",
              "mettili in un Excel, quello che ho sul desktop", "Inserisci Verdolini Dino e Verdolini Elsa in un foglio Excel che si chiama soci.xlsx, è sul desktop.", "metti tutto in un foglio Excel, soci.xlsx, che ho sul desktop",
              "copia la tabella in un Excel di mia moglie, sta sul desktop", "segnami la spesa di oggi in un Excel, il solito", "inseriscili in una tabella excel: quella dei soci", "mettili in un Excel dei soci che ho già",
              "copiale in un foglio Excel della palestra che c'è sul desktop", "segnale in un file excel delle presenze che abbiamo sul computer", "mettili in un Excel che mi hai fatto ieri",
              "put these names into an Excel file called members.xlsx that is on my desktop", "mettili in un Excel, che ho sul desktop", "mettili in un foglio Excel, soci.xlsx, sta sul desktop",
              "mettili in un Excel dei turni che ho nella cartella Lavoro", "Segna questi due nuovi soci in un file Excel, quello dei soci, sta sul desktop: Verdolini Dino 333 5550104."):
    ver(not C.da_creare(frase), f"quel foglio c'e' gia', anche con «che ho» piu' in la': «{frase[:70]}»")
for frase in ("Metti in un Excel le spese che ho fatto a dicembre", "Mettimi in un foglio Excel tutti i clienti che abbiamo", "metti in un Excel quello che c'è scritto in questi PDF", "Mettimi in un foglio Excel nomi e telefoni che trovi nei documenti",
              "metti in un Excel i dati che mi ha mandato Verdolini", "raccogli in un foglio Excel dei dati che trovi nei PDF della cartella Fatture", "metti in un Excel dei file che ho sul desktop",
              "Mettimi tutto in un foglio Excel, una riga per ogni socio che ho in rubrica", "mettili in un Excel, chiamalo soci", "metti questi nomi in un Excel dei clienti che ho perso", "metti questi nomi in un Excel dei soci che hanno pagato",
              "mettili in un Excel che poi mando a Verdolini", "Mettimi tutto in un foglio Excel, è urgente", "Mettimi tutto in un foglio Excel, sta tutto nei PDF della cartella Fatture", "metti le presenze in un excel dei turni",
              "metti anche in un Excel dei dati che trovi nei PDF", "metti questi in un Excel dei progetti che ho in mente",
              # «che» per dire «perche'», «quello che ho scritto», e le cose che sul desktop ci stanno di loro (i file, le fatture): di un foglio suo non parlano
              "Mettimi tutto in un foglio Excel, che ho fretta", "mettili in un Excel, che è urgente", "Mettimi tutto in un Excel, che sta arrivando il commercialista", "Mettimi tutto in un Excel, quello che ho scritto qui sopra",
              "mettili in un Excel dei soci che ho già contattato", "metti questi in un Excel dei clienti che mi hanno pagato", "metti i dati in un Excel che mi hanno chiesto in banca", "metti i nomi in un Excel dei file che ho sul desktop",
              "metti i totali in un Excel delle fatture che ho nei documenti", "Mettimi tutto in un Excel, è nella cartella Fatture", "mettili in un Excel chiamato soci, che ho fretta", "mettimi tutto in un Excel, che ho nel pomeriggio una riunione",
              "Metti i due nuovi in un Excel dei soci che ho sul desktop. Poi mettimi tutto in un foglio Excel nuovo, un socio per riga"):
    ver(C.da_creare(frase), f"li' «che ho» parla d'altro, o non dice che c'e': ne vuole uno nuovo: «{frase[:70]}»")
DUE = [{"Nome": "Verdolini Dino", "Telefono": "333 5550104"}, {"Nome": "Verdolini Elsa", "Telefono": "333 5550105"}]
METTILI, VUOTA = "Mettili in un Excel sul desktop: Verdolini Dino 333 5550104, Verdolini Elsa 333 5550105.", "Errore: «Desktop/soci.xlsx» non c'e' in Desktop: li' non c'e' niente."
for file, esito, chiesto, visti, si, come in (
        ("Desktop/soci.xlsx", VUOTA, METTILI, None, True, "la cartella e' vuota"),
        ("Desktop/soci.xlsx", "Errore: «Desktop/soci.xlsx» non c'e' in Desktop: li' ci sono: Foto/, appunti.txt, Elenco Soci 2026.xlsx, zeta.pdf.", METTILI, None, False, "li' c'e' «Elenco Soci 2026.xlsx»"),
        ("Desktop/soci.xlsx", "Errore: «Desktop/soci.xlsx» non c'e' in Desktop: li' ci sono: a.txt, b.txt, socio.xls e altri 7.", METTILI, None, False, "li' c'e' «socio.xls»"),
        ("Desktop/soci.xlsx", "Errore: «Desktop/soci.xlsx» non c'e' in Desktop: li' ci sono: soci.docx, soci/, turni.xlsx, elenco.xlsx, dati.csv.", METTILI, None, True, "li' ci sono un Word, una cartella e fogli d'altro"),
        ("Desktop/soci di Verdolino.xlsx", "Errore: «Desktop/soci di Verdolino.xlsx» non c'e' in Desktop: li' ci sono: elenco soci.xlsx.", "Prendi i soci da elenco soci.xlsx, sul desktop, e mettimi quelli di Verdolino in un Excel sul desktop.", None, True,
         "quello l'ha nominato lui: e' da li' che si prendono i dati"),
        ("Desktop/soci di Verdolino.xlsx", "Errore: «Desktop/soci di Verdolino.xlsx» non c'e' in Desktop: li' ci sono: elenco soci.xlsx.", "Mettimi quelli di Verdolino in un Excel sul desktop.", {"Desktop/elenco soci.xlsx": "x"}, True, "quello l'ha gia' guardato"),
        ("Desktop/soci di Verdolino.xlsx", "Errore: «Desktop/soci di Verdolino.xlsx» non c'e' in Desktop: li' ci sono: elenco soci.xlsx.", "Mettimi quelli di Verdolino in un Excel sul desktop.", None, False, "li' c'e' «elenco soci.xlsx», mai nominato ne' guardato"),
        ("Desktop/soci.xlsx", VUOTA, METTILI, {"Documenti/soci.xlsx": "x"}, False, "ne ha uno con quel nome nei Documenti"),
        ("Desktop/soci.xlsx", VUOTA, METTILI, {"C:\\Users\\Marta\\Documenti\\Soci.xlsm": "x"}, False, "ne ha uno con quel nome, scritto intero"),
        ("Desktop/soci.xlsx", VUOTA, METTILI, {"Documenti/turni.xlsx": "x"}, True, "ha guardato un altro foglio")):
    ver(bool(P.tutto_nuovo("pc_foglio", {"file": file, "che": "aggiungi", "righe": DUE}, esito, chiesto, visti)) is si, f"{'il foglio nuovo si fa' if si else 'non se ne fa un altro'}: {come}")
SCRITTO = {"azione": "scrivi", "file": "Desktop/soci.xlsx", "testo": "Nome, Telefono\nVerdolini Dino, 333 5550104\nVerdolini Elsa, 333 5550105"}
ver(P.tutto_nuovo("pc_file_cambia", SCRITTO, "NON SCRITTO: un foglio Excel non e' un file di testo: x", METTILI) and P.tutto_nuovo("pc_file_cambia", SCRITTO, "NON SCRITTO: un foglio Excel non e' un file di testo: x", METTILI, {"Documenti/soci.xlsx": "x"}) is None,
    "scritto come testo dentro a un .xlsx: si fa, ma non se ne ha gia' uno con quel nome")


def soci(dove):
    w = openpyxl.Workbook()
    for riga in (["Nome", "Telefono"], ["Verdolini Ada", "333 5550101"], ["Verdolini Bruno", "333 5550102"], ["Verdolini Carla", "333 5550103"]):
        w.active.append(riga)
    w.save(dove)


def visto(volte):
    return [str(m["content"]) for m in volte[-1] if m["role"] == "tool"]


pulita()
soci(SC / "elenco soci.xlsx")
r, v = jack("Metti questi due in un Excel dei soci che ho sul desktop: Verdolini Dino 333 5550104, Verdolini Elsa 333 5550105.", [("pc_foglio", {"file": "Desktop/soci.xlsx", "che": "aggiungi", "righe": DUE})],
            [("pc_foglio", {"file": "Desktop/elenco soci.xlsx", "che": "aggiungi", "righe": DUE})], "Fatto: i due nuovi soci sono nell'elenco.")
ver(sorted(p.name for p in SC.iterdir()) == ["elenco soci.xlsx"] and visto(v)[:1] and visto(v)[0].startswith("Errore: «Desktop/soci.xlsx» non c'e'") and "elenco soci.xlsx" in visto(v)[0],
    "in una chat intera: accanto al suo non ne nasce un altro, e l'AI vede che cosa c'e' li'", ([p.name for p in SC.iterdir()], visto(v)))
ver(len(celle(SC / "elenco soci.xlsx")) == 6 and len(visto(v)) == 2 and "Aggiunte 2 righe" in visto(v)[1], "e rifatta sul foglio vero le due righe entrano, senza rifiuti", (celle(SC / "elenco soci.xlsx"), visto(v)))
# «…in un foglio Excel che si chiama soci.xlsx, è sul desktop», e sta nei Documenti: tre regole si rimandavano la palla (crea, «non e' nuovo: compila», «non le trovo: aggiungi»), e le righe non entravano mai
pulita()
soci(DOC / "soci.xlsx")
r, v = jack("Inserisci Verdolini Dino 333 5550104 e Verdolini Elsa 333 5550105 in un foglio Excel che si chiama soci.xlsx, è sul desktop.", [("pc_foglio", {"file": "Desktop/soci.xlsx", "che": "aggiungi", "righe": DUE})],
            [("pc_foglio", {"file": "Documenti/soci.xlsx", "che": "aggiungi", "righe": DUE})], "Fatto: i due nuovi soci sono nel foglio.")
ver(visto(v)[:1] and visto(v)[0].startswith("Errore: «Desktop/soci.xlsx» non c'e'") and not list(SC.glob("*.xlsx")), "«che si chiama soci.xlsx», e sta altrove: l'AI vede l'errore del PC e basta", visto(v))
ver(len(celle(DOC / "soci.xlsx")) == 6 and len(v) == 3, "e rifatta sul foglio vero le due righe entrano al primo colpo", (celle(DOC / "soci.xlsx"), len(v), visto(v)))
pulita()
soci(DOC / "soci.xlsx")
NUOVO_SOCIO = "Segna il nuovo socio in un foglio Excel, soci.xlsx: Verdolini Dino 333 5550104."
r, v = jack(NUOVO_SOCIO, [("pc_foglio", {"file": "Desktop/soci.xlsx", "che": "aggiungi", "righe": DUE[:1]})], "Non trovo quel foglio sul desktop.")
ver(C.da_creare(NUOVO_SOCIO) and visto(v)[:1] and visto(v)[0].startswith("Errore: «Desktop/soci.xlsx» non c'e'") and not list(SC.glob("*.xlsx")) and len(celle(DOC / "soci.xlsx")) == 4,
    "detto in un altro modo («il nuovo socio»): con un «soci.xlsx» suo gia' guardato non se ne fa un altro, e non parte il giro", (C.da_creare(NUOVO_SOCIO), visto(v), [p.name for p in SC.iterdir()]))
fine()
