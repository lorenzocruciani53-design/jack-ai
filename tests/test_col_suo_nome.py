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
fine()
