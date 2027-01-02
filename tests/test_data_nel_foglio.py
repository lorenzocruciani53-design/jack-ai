"""«In fondo c'è scritto da quando vale, mettici primo febbraio 2027» (1/1/2027): la casella sotto al listino cambia davvero, e solo la data."""
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001

import openpyxl  # noqa: E402

from app import conti_a_programma as C, data_nel_foglio as D  # noqa: E402

TESTO = "[Foglio: Listino]\nCalzoleria Serra - listino prezzi | (vuota) | (vuota)\nLavoro | Giorni | Prezzo\nSCARPE | (vuota) | (vuota)\nTacchi | 1 | 8\nSuole | 2 | 18\nPreventivo | 1 | gratuito\nListino in vigore dal 1° marzo 2026 - prezzi IVA inclusa | (vuota) | (vuota)\n[Foglio: Offerte]\nOfferta | Comprende | Prezzo\nCoppia | Suole + tacchi | 24\n"
TT = {"Documenti/listino.xlsx": TESTO}
SU = "Aumentami tutto del 5 per cento arrotondando ai 50 centesimi. In fondo c'è scritto da quando vale, mettici primo febbraio 2027."
VECCHIA, NUOVA = "Listino in vigore dal 1° marzo 2026 - prezzi IVA inclusa", "Listino in vigore dal 1° febbraio 2027 - prezzi IVA inclusa"
ver(D.serve(SU, TT) == ("Documenti/listino.xlsx", VECCHIA, NUOVA), "quale frase, e come diventa", D.serve(SU, TT))
for frase, data in (("Dove dice da quando vale scrivi 4 febbraio 2027", "4 febbraio 2027"), ("cambia la data in fondo, metti 01/03/2027", "1° marzo 2027"), ("aggiorna la validità: vale dal 15 gennaio 2027", "15 gennaio 2027"), ("la data di validità mettila al primo aprile 2027", "1° aprile 2027")):
    ver((D.serve(frase, TT) or ("",) * 3)[2] == VECCHIA.replace("1° marzo 2026", data), f"anche: {frase}", D.serve(frase, TT))
for no in ("Aggiungi una riga: suole di gomma, 2 giorni, 20 euro, dal primo febbraio 2027", "Aggiungi una colonna con la data, metti 1 febbraio 2027 in fondo a ogni riga", "In fondo non mettere la data del primo febbraio 2027, la scrivo io", "Da quando vale il listino?", "In fondo metti primo marzo 2026",
           "In fondo metti che siamo chiusi dal 3 gennaio 2027 al 7 gennaio 2027", "Mettimi un promemoria: il listino vale dal primo febbraio 2027", "Sotto la data di marzo in fondo metti anche la data 4 aprile 2027", ""):
    ver(D.serve(no, TT) is None, f"qui no: {no[:60]}", D.serve(no, TT))
ver(D.serve(SU, {"Documenti/listino.docx": TESTO}) is None and D.serve(SU, {"Documenti/l.xlsx": TESTO.replace("SCARPE | (vuota)", "Prezzi rivisti il 3 marzo 2025 | (vuota)")}) is None and D.serve(SU, {"Documenti/l.xlsx": "[Foglio: A]\nNome | Nato\nIda Verdolini | 12 marzo 1980\n"}) is None,
    "non in un Word, non con due date, non dentro alle tabelle")

# «gratuito» per il programma era zero, e bastava a non preparare piu' niente
LISTINO = {"Listino": [{"Lavoro": "Tacchi", "Giorni": 1, "Prezzo": 8}, {"Lavoro": "Suole", "Giorni": 2, "Prezzo": 18}, {"Lavoro": "Preventivo", "Giorni": 1, "Prezzo": "gratuito"}]}
P5 = "righe = [{'chi': r['Lavoro'], 'Prezzo nuovo': round((numero(r['Prezzo']) or 0) * 1.05 * 2) / 2} for r in fogli['Listino']]"
pronta = C.cambiate(C.fai(P5, LISTINO), LISTINO, "Documenti/listino.xlsx", SU)
ver(len(pronta) == 1 and '"Prezzo": 8.5' in pronta[0] and "Preventivo" not in pronta[0], "«gratuito» resta «gratuito», e gli altri si scrivono", pronta)

pulita()
lib = openpyxl.Workbook()
f = lib.active
f.title = "Listino"
for r in (["Calzoleria Serra - listino prezzi"], ["Lavoro", "Giorni", "Prezzo"], ["SCARPE"], ["Tacchi", 1, 8], ["Suole", 2, 18], ["Cerniera", 2, 20], ["Preventivo", 1, "gratuito"], [], [VECCHIA]):
    f.append(r)
o = lib.create_sheet("Offerte")
for r in (["Offerta", "Comprende", "Prezzo"], ["Coppia", "Suole + tacchi", "=Listino!C4+Listino!C5-2"]):
    o.append(r)
lib.save(DOC / "listino bottega.xlsx")
GIA = openpyxl.load_workbook(DOC / "listino bottega.xlsx")
r, volte = jack("Il listino è nei Documenti, listino bottega. In fondo c'è scritto da quando vale, mettici primo febbraio 2027.", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/listino bottega.xlsx"]})],
                *["Fatto: in fondo ho messo che il listino vale dal 1° febbraio 2027."] * 4)
d = openpyxl.load_workbook(DOC / "listino bottega.xlsx")
ver(d["Listino"]["A9"].value == NUOVA, "l'AI dice fatto senza farlo: lo fa l'app", d["Listino"]["A9"].value)
ver([[c.value for c in r] for r in d["Listino"].iter_rows(max_row=8)] == [[c.value for c in r] for r in GIA["Listino"].iter_rows(max_row=8)] and d["Offerte"]["C2"].value == "=Listino!C4+Listino!C5-2", "e il resto e' com'era")
ver(any("La data che l'utente vuole cambiare sta qui" in str(m.get("content")) for v in volte for m in v), "l'AI sa quale casella")
ver(D._voluta("Nel listino la data di validità diventa 1/2/2027") and not D._voluta("segna che il 1/2/2027 è chiuso") and not D._voluta("aggiungi Ada con data 1/2/2027"), "«diventa»")
ver(D._voluta("Il listino: cambia anche la data di validità: 1/2/2027") and not D._voluta("sotto la data di validità metti anche la data 4/4/2027"), "«cambia anche la data», e non «metti anche la data»")
fine()
