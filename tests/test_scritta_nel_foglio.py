"""«Alza i prezzi del 10% e scrivi in alto che valgono dal primo febbraio» (app/scritta_nel_foglio.py e app/scritta_chiesta.py): una riga in cima o in fondo, e la tabella resta intera. Senza rete e senza Excel."""
import io
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from casa_finta import DOC, DOMANDE, F, R, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill

from app import foglio, nel_foglio, pronti_fogli, scritta_chiesta as C, scritta_nel_foglio as S

T = "I prezzi valgono dal 1 febbraio 2027"
BASE = [["Voce", "Prezzo"], ["Tenda", 30], ["Sedia", 12], ["Tavolo", 50]]


def libro(righe, dopo=None) -> bytes:
    w = openpyxl.Workbook()
    for x in righe:
        w.active.append(x)
    if dopo:
        dopo(w, w.active)
    b = io.BytesIO()
    w.save(b)
    return b.getvalue()


def righe_di(b: bytes, quale=None):
    w = openpyxl.load_workbook(io.BytesIO(b))
    return [[c.value for c in r] for r in (w[quale] if quale else w.active).iter_rows()]


def con_tutto(w, f):
    f["A1"].font, f["A1"].fill, f.freeze_panes, f.auto_filter.ref = Font(bold=True), PatternFill("solid", fgColor="FFCFE2F3"), "A2", "A1:B4"
    f["A5"], f["B5"] = "Totale", "=SUM(B2:B4)"
    w.create_sheet("Conti")["A1"] = "=Sheet!B5*2"
    g = BarChart()
    g.add_data(Reference(f, min_col=2, min_row=1, max_row=4), titles_from_data=True)
    f.add_chart(g, "D2")


# ---- il foglio, riletto con openpyxl
for nome, b, dove, attese in (
        ("in cima", libro(BASE), "in cima", [[T, None], [None, None], *BASE]),
        ("in fondo", libro(BASE), "in fondo", [*BASE, [None, None], [T, None]]),
        ("sotto al titolo che c'è già", libro([["Listino"], [], *BASE]), "in cima", [["Listino", None], [T, None], [None, None], *BASE]),
        ("il titolo attaccato alla tabella", libro([["Listino"], *BASE]), "in cima", [["Listino", None], [T, None], *BASE]),
        ("due righe già vuote: non si sposta niente", libro([[None], [None], *BASE]), "in cima", [[T, None], [None, None], *BASE]),
        ("un foglio vuoto", libro([]), "in cima", [[T]]),
        ("senza dire dove: in cima", libro(BASE), None, [[T, None], [None, None], *BASE])):
    n, r = S.fai(b, "x.xlsx", {"che": "scritta", "valore": T, **({"dove": dove} if dove else {})})
    ver(righe_di(n) == attese, nome, righe_di(n))
    detto = S.racconto(r, "listino.xlsx")
    ver("riletto" in detto and T in detto, f"{nome}: dice dove l'ha messa", detto)

n, r = S.fai(libro(BASE, con_tutto), "x.xlsx", {"valore": T, "dove": "in cima"})
f = openpyxl.load_workbook(io.BytesIO(n))["Sheet"]
ver(f["B7"].value == "=SUM(B4:B6)" and righe_di(n, "Conti") == [["=Sheet!B7*2"]], "le formule seguono, anche quelle dell'altro foglio", (f["B7"].value, righe_di(n, "Conti")))
ver(f.freeze_panes == "A4" and f.auto_filter.ref == "A3:B6" and f["A3"].font.b and not f["A1"].font.b, "nomi fermi, filtro e grassetto restano delle colonne", (f.freeze_panes, f.auto_filter.ref))
ver(len(f._charts) == 1 and f._charts[0].series[0].val.numRef.f.replace("'", "").replace("$", "") == "Sheet!B4:B6", "il grafico guarda ancora gli stessi numeri", f._charts and f._charts[0].series[0].val.numRef.f)
n, _ = S.fai(libro([["Listino"], *BASE], lambda w, f: f.merge_cells("A1:B1")), "x.xlsx", {"valore": T, "dove": "in cima"})
ver(righe_di(n)[1][0] == T and righe_di(n)[2] == BASE[0], "un titolo in caselle unite", righe_di(n))
for valore, a in ((T, {"valore": T.upper()}), ("", {"valore": " "}), ("x" * 900, {"valore": "x" * 900})):
    try:
        S.fai(libro([[T], [], *BASE]), "x.xlsx", a)
        ver(False, f"non doveva scrivere «{valore[:20]}»")
    except foglio.Errore as e:
        ver(True, f"non la scrive: {str(e)[:60]}")
ver(S.fai(libro([["Nota: =SUM(A1)"]]), "x.xlsx", {"valore": "=SUM(A1:A9)", "dove": "in fondo"})[0] is not None and not str(openpyxl.load_workbook(io.BytesIO(
    S.fai(libro(BASE), "x.xlsx", {"valore": "=1+1", "dove": "in fondo"})[0])).active["A6"].data_type) == "f", "una frase che comincia con «=» resta una frase")


# ---- fogli meno semplici (ricontrollo dell'1/1/2027): i conti restano giusti, la frase si vede, e non si mette in mezzo a una tabella
def metti(righe, dopo=None, dove="in cima", frase=T, **a):
    """(che cosa c'e' e dove, il foglio riletto, l'esito), o l'errore."""
    try:
        n, r = S.fai(libro(righe, dopo), "x.xlsx", {"valore": frase, "dove": dove, **a})
    except foglio.Errore as e:
        return str(e), None, {}
    f = openpyxl.load_workbook(io.BytesIO(n))[r["foglio"]]
    return next((c.coordinate for x in f.iter_rows() for c in x if c.value == frase), ""), f, r


def caselle(**kk):
    return lambda w, f: [f.__setitem__(k, v) for k, v in kk.items()]


NUMERATE = [["N", "Voce"], ["=ROW()-1", "Tenda"], ["=ROW()-1", "Sedia"]]
for nome, righe, cella, formula in (("numera le righe da sola", NUMERATE, "A2", "=ROW()-1"), ("prende la terza riga della colonna", [[*x, None, "=INDEX(B:B,3)" if i == 1 else None] for i, x in enumerate(BASE)], "D2", "=INDEX(B:B,3)"),
                                    ("un indirizzo scritto fra virgolette", [[*x, None, '=INDIRECT("B3")' if i == 1 else None] for i, x in enumerate(BASE)], "D2", '=INDIRECT("B3")')):
    dove, f, r = metti(righe)
    ver(f is not None and dove[1:] == "1" and dove[0] > "B" and r["a_destra"] and f[cella].value == formula and [c.value for c in f[1]][:2] == righe[0][:2] and "a destra della tabella" in S.racconto(r, "x.xlsx"), f"{nome}: le righe non scendono, la frase va a destra", (dove, r))
for nome, formula in (("INDEX con CONFRONTA", '=INDEX(B:B,MATCH("Sedia",A:A,0))'), ("CERCA.VERT", '=VLOOKUP("Sedia",A:B,2,FALSE)'), ("la data di oggi", "=TODAY()"), ("un altro foglio, per nome", '=INDIRECT("Dati!A1")')):   # queste non contano le righe: scende come sempre
    dove, f, r = metti(BASE, lambda w, f: (caselle(D2=formula)(w, f), w.create_sheet("Dati")))
    ver(f is not None and dove == "A1" and f["A3"].value == "Voce" and f["D4"].value == formula, f"{nome}: scende come sempre", (dove, r))
for dove_la_vuole in ("in cima", "in fondo"):
    dove, f, r = metti(BASE, caselle(D2="=COUNTA(A:A)-1", D3="=SUM(B:B)"), dove_la_vuole)
    ver(f is not None and dove[0] in "BC" and not [c for c in r["conti"] if c[1] != c[2]], f"{dove_la_vuole}: chi conta le caselle piene della colonna A non conta anche la frase", (dove, r))
dove, f, r = metti(BASE, caselle(D2="=COUNTA(A:Z)"))
ver(f is None or not [c for c in r["conti"] if c[1] != c[2]], "conta tutto il foglio: il conto non cambia", (dove, r))
STRETTO = caselle(D2='=INDIRECT("B3")', D3="=COUNTA(1:1)")   # le righe non possono scendere, e di fianco la conterebbe la seconda formula
ver("in fondo" in metti(BASE, STRETTO)[0] and metti(BASE, STRETTO, "in fondo")[0] == "A6", "in cima non c'è proprio posto: lo dice e propone il fondo", (metti(BASE, STRETTO)[0], metti(BASE, STRETTO, "in fondo")[0]))
dove, f, r = metti([[None], [None], *BASE], lambda w, f: f.merge_cells("A1:F1"))
ver(f is not None and dove[0] == "A" and f["A3"].value == "Voce" and not any(dove in z and not z.coord.startswith(dove + ":") for z in f.merged_cells.ranges), "caselle unite: nella prima, mai in una nascosta sotto", (dove, r))
for nascosto, come in ((lambda w, f: [setattr(f.row_dimensions[n], "hidden", True) for n in (1, 2)], "righe"), (lambda w, f: setattr(f.column_dimensions["A"], "hidden", True), "colonna")):
    dove, f, r = metti([["Codici"], ["interni"], *BASE] if come == "righe" else BASE, nascosto)
    ver(f is not None and not f.row_dimensions[f[dove].row].hidden and not f.column_dimensions[dove[0]].hidden, f"{come} nascoste: la frase si vede", (dove, r))
ORARI = [["Nome", "Mattina", None], [None, "Lun", "Mar"], ["Ada", "x", None], ["Bruno", None, "x"], ["Carla", "x", None]]
dove, f, r = metti(ORARI, lambda w, f: (f.merge_cells("B1:C1"), f.merge_cells("A1:A2")))
ver(dove == "A1" and [[c.value for c in x] for x in f.iter_rows(min_row=3)] == ORARI, "i nomi delle colonne su due righe: sopra a tutte e due", (dove, r))
dove, f, r = metti([["Voce", "Prezzo"], ["Tenda", 30], ["Sedia", 12], [], ["Nome", "Ore"], ["Ada", 3], ["Bruno", 4]])
ver(dove == "A1" and f["A3"].value == "Voce" and f["A7"].value == "Nome", "due tabelle nello stesso foglio: sopra alla prima", (dove, r))
ver(metti(BASE, frase="Prezzo")[0] == "A1" and metti([*BASE, [], [T]])[0] == "A1" and metti([["Voce"], ["Tenda"], ["Sedia"]], frase="Tenda", dove="in fondo")[1]["A5"].value == "Tenda", "la frase c'è già, ma altrove: la scrive, e non dice che c'era")
ver("c'era gia' alla riga 8" in S.racconto(metti([*BASE, [], [T]])[2], "x.xlsx"), "e dice che c'è anche là", S.racconto(metti([*BASE, [], [T]])[2], "x.xlsx"))
ver("c'e' gia'" in metti([["Listino"], [T], [], *BASE])[0] and "c'e' gia'" in metti([*BASE, [], [T]], dove="in fondo")[0], "c'è già al suo posto: non la raddoppia")
dove, f, r = metti(BASE, lambda w, f: setattr(f, "print_area", "A1:B4"))
ver(dove == "A1" and f.print_area.replace("$", "").split("!")[-1] == "A1:B6" and "area di stampa" in S.racconto(r, "x.xlsx"), "l'area di stampa la comprende", (f and f.print_area, r))


def con_turni(w, f):
    f.title = "Prezzi"
    g = w.create_sheet("Turni")
    for x in (["Nome", "Ore"], ["Ada", 3], ["Bruno", 4]):
        g.append(x)


ver("dimmi in quale" in metti(BASE, con_turni)[0] and metti(BASE, con_turni, foglio="Turni")[1].title == "Turni" and metti(BASE, lambda w, f: w.create_sheet("Vuoto"))[0] == "A1", "due fogli pieni: vuole sapere quale; uno vuoto non conta", metti(BASE, con_turni)[0])

# ---- che cosa chiede
for t, attesa in (
        ("Nel listino alza tutti i prezzi del 10% e scrivi in alto che i prezzi valgono dal 1 febbraio 2027.", (T, "in cima", "Nel listino alza tutti i prezzi del 10%.")),
        ("Alza i prezzi del 10% e scrivi in alto che valgono dal primo febbraio", ("I prezzi valgono dal primo febbraio", "in cima", "Alza i prezzi del 10%")),
        ("Scrivi in cima al foglio la scritta «Listino 2027», poi ordina per prezzo", ("Listino 2027", "in cima", "poi ordina per prezzo")),
        ('metti in fondo la nota "Prezzi IVA esclusa" e salvalo', ("Prezzi IVA esclusa", "in fondo", "e salvalo")),
        ("In alto scrivi che siamo chiusi ad agosto, e poi togli la riga delle sedie", ("Siamo chiusi ad agosto", "in cima", "e poi togli la riga delle sedie")),
        ("aggiungi «Torneo di Natale» in cima", ("Torneo di Natale", "in cima", "")),
        ("aggiungi una riga in cima con scritto Turni di febbraio", ("Turni di febbraio", "in cima", "")),   # dettate a voce, senza virgolette
        ("Apri i turni, e vorrei che in alto ci fosse scritto Turni di febbraio", ("Turni di febbraio", "in cima", "Apri i turni")),
        ("in testa al foglio scrivi TURNI FEBBRAIO 2027", ("TURNI FEBBRAIO 2027", "in cima", "")),
        ("scrivi in alto Turni di Febbraio e poi ordina per nome", ("Turni di Febbraio", "in cima", "e poi ordina per nome")),
        ("in basso aggiungi la scritta Grazie!", ("Grazie!", "in fondo", "")),
        ('Raise the prices by 10% and write at the top "Prices valid from 1 February"', ("Prices valid from 1 February", "in cima", "Raise the prices by 10% and")),
        *((t, None) for t in ("nel listino ci metti in alto la data di oggi", "in cima metti il nome del bar, Bar Centrale", "metti in alto i clienti nuovi", "Aggiungi in fondo: Ines Verdolini 30 euro", "scrivi in alto quanto fa il totale", "scrivi in fondo il totale", "Per primo metti quello che costa meno", "In cima, al posto di Caro Pietro, mettici Gentile dottor Salani", "aggiungi in fondo la riga Verdolini 30 euro",
                              "non scrivere in alto che i prezzi sono cambiati", "Nella lettera scrivi in alto che sono in ferie", "scrivi in alto che apriamo alle 9 e scrivi in fondo che chiudiamo alle 18", "", None))):
    c = C.chiesta(t)
    ver((c and (c["frase"], c["dove"], c["resto"])) == attesa, f"capita: {str(t)[:60]}", c)
F_, D_ = "I prezzi valgono da febbraio", "I turni sono definitivi"
for t, frase, resto in (   # «in cima» tutte: quello che conta e' dove finisce la frase, e che cosa resta da fare
        # un «non» che parla d'altro
        ("Non cambiare i prezzi e scrivi in alto che valgono da febbraio", F_, "Non cambiare i prezzi"), ("Non toccare i nomi, scrivi in alto che i turni sono definitivi", D_, "Non toccare i nomi"),
        ("Togli Bruno senza cambiare altro e scrivi in alto che i turni sono definitivi", D_, "Togli Bruno senza cambiare altro"), ("Non dimenticarti di scrivere in alto che i prezzi valgono da febbraio", F_, "Non dimenticarti di"),
        ("Ho cambiato i prezzi, scrivi in alto che valgono da febbraio", F_, "Ho cambiato i prezzi"), ("Puoi scrivere in alto che i prezzi valgono da febbraio?", F_, "Puoi?"), ("basta che scrivi in alto che i prezzi valgono da febbraio", F_, "basta che"),
        ("Invece di alzare i prezzi scrivi in alto che i prezzi restano uguali", "I prezzi restano uguali", "Invece di alzare i prezzi"),
        # un'altra cosa da fare, subito dopo
        *((f"scrivi in alto che i turni sono definitivi{x}", D_, x.lstrip(" ,")) for x in (" e cancella la riga di Bruno", " e invia il foglio ad Ada", " e sposta Bruno al sabato", ", elimina Bruno e aumenta le ore di Ada", " e salvalo", " poi salva", " e mandamelo", " e arrotonda tutto", " ma non toccare altro", ", il resto lascialo com'è",
                                                                                              " senza cambiare altro", " e fai in modo che si legga bene", ", in rosso e in grassetto", " in grassetto", " (in grassetto)", " grazie", ", per favore", " così si capisce", " nel foglio Turni", " e non cambiare i nomi", ", magari più grande", " a caratteri grandi", " con sfondo giallo", ", ok")),
        ("scrivi in alto che il listino è provvisorio e aggiorna i prezzi", "Il listino è provvisorio", "e aggiorna i prezzi"), ("Scriva in alto che i prezzi valgono da febbraio e tolga la riga di Bruno", F_, "e tolga la riga di Bruno"),
        ("scrivi in alto che i prezzi sono IVA esclusa e ordina le voci dalla più cara", "I prezzi sono IVA esclusa", "e ordina le voci dalla più cara"), ("scrivi in alto che la quota è di 20 euro e segna chi ha pagato", "La quota è di 20 euro", "e segna chi ha pagato"),
        ("se non c'è già scrivi in alto che i turni sono definitivi", D_, "se non c'è già"), ("scrivi in alto che i prezzi valgono da febbraio e che la consegna è gratis e togli Bruno", "I prezzi valgono da febbraio e la consegna è gratis", "e togli Bruno"),
        ("scrivi in alto Turni di febbraio e salva", "Turni di febbraio", "e salva"), ("Add at the top that prices are valid from February and delete the old ones", "Prices are valid from February", "and delete the old ones"),
        # due meta' della stessa frase
        *((f"scrivi in alto che {x}", x[:1].upper() + x[1:], "") for x in ("siamo aperti dalle 9 e chiudiamo alle 18", "il negozio apre alle 9 e chiude alle 18", "i prezzi cambiano ogni mese, e mandiamo noi il listino nuovo", "la tabella è stata aggiornata e controllata da Ada", "i prezzi sono stati controllati e ordinati per nome",
                                                                     "il corso costa 50 euro e comincia il 12 gennaio", "la lista è stata fatta da Ada e mandata a tutti", "si paga alla consegna e si ordina per telefono", "il foglio lo apre Ada e lo cambia Bruno", "i prezzi valgono da febbraio ma non per i soci", "gli arretrati sono in rosso",
                                                                     "i totali sono nel foglio Conti", "il sig. Verdolini paga a fine mese", "il biglietto costa 5 euro e sotto i 10 anni è gratis", "i prezzi valgono da marzo invece di febbraio", "siamo aperti dalle 9 alle 18.30 tutti i giorni")),
        ("scrivi in alto Apertura ore 18.30", "Apertura ore 18.30", ""), ("Write at the top that we open at 9 and close at 18", "We open at 9 and close at 18", ""), ("metti in cima Listino prezzi", "Listino prezzi", ""), ('metti in cima "Listino 2027"', "Listino 2027", ""),
        ("Togli Bruno e aggiungi una riga in alto con scritto Turni di febbraio", "Turni di febbraio", "Togli Bruno"), ("scrivi in alto nel foglio Turni gennaio che i turni sono definitivi", D_, "nel foglio Turni gennaio")):
    c = C.chiesta(t)
    ver(c and (c["frase"], c["dove"], c["resto"]) == (frase, "in cima", resto), f"fin dove arriva: {t[:90]}", c)
for t in (   # non la vuole, o non si sa di sicuro: decide l'AI, che legge tutto
        *(f"{x} in alto che i prezzi sono cambiati" for x in ("Non serve che scrivi", "non c'è bisogno di scrivere", "evita di scrivere", "Alza tutto del 5% senza scrivere", "non devi più scrivere", "non mi scrivere", "non voglio più che scriviamo", "Alza i prezzi, non serve scrivere", "Non voglio che cambi i prezzi e scrivi", "Come faccio a scrivere", "è inutile scrivere",
                                                             "Hai fatto bene a scrivere", "Ti avevo chiesto di scrivere", "Perché scrivi", "Cosa succede se scrivi", "Smettila di scrivere", "Don't write", "Non serve, come l'altra volta, che scrivi")),
        "scrivi in alto che i prezzi valgono da febbraio, anzi no, lascia stare", "Nel foglio turni, in alto c'è scritto che siamo chiusi: toglilo", "In turni.xlsx in cima ci sta scritto Turni di gennaio, cambialo in Turni di febbraio", "Togli la riga in alto con scritto prezzi vecchi", "La riga in cima con scritto Totale spostala in fondo",
        "In alto c'è scritto Listino 2026, scrivi in alto «Listino 2027»", "scrivi in alto «Listino 2027» al posto di «Listino 2026»", "non voglio che in alto ci sia scritto che i prezzi sono cambiati",
        *(f"scrivi in alto che i turni sono definitivi{x}" for x in (" cancella la riga di Bruno", " con la data di oggi", " e una riga vuota sotto", " e il totale delle ore in fondo", ", su due righe", " nella prima riga", ", prima dei nomi", " come nel file di gennaio", " al posto di quello che c'è adesso", " quando hai finito", " solo se non manca nessuno", " e di non cambiarli")),
        *(f"{x} scrivi in alto che i turni sono definitivi" for x in ("ogni volta che cambi i nomi", "di solito", "se non manca nessuno")), "scrivi in alto che il magazzino prepara gli ordini e stampa le etichette", "oltre a scrivere in alto che i turni sono definitivi controlla i nomi",
        "scrivi in alto che Ada prepara i turni e manda il foglio a tutti", "scrivi in alto che la segretaria controlla i turni e cancella gli assenti", "scrivi in alto che il listino è provvisorio e cambia a marzo", "scrivi in alto che i prezzi valgono da febbraio in rosso", "scrivi in alto che si guarda senza toccare niente",
        "scrivi in alto che i prezzi valgono dal primo febbraio, e in fondo che sono IVA esclusa", "scrivi in alto «Aperto» e in fondo «Chiuso»", "scrivi in alto Ufficio vendite e stampa", "metti in alto che si veda il totale",
        'aggiungi in fondo "Sedia pieghevole"', 'Nel listino aggiungi in fondo "Ada Verdolini"', "aggiungi «Lampada» in fondo", 'aggiungi in fondo alla tabella "Lampada", 25 euro', 'metti in cima "Lampada", 25 euro', 'add "Folding chair" at the bottom', "Nel foglio presenze metti in cima Carla Neri", "Sposta Bruno e metti in cima Tenda grande",
        "Metti in alto Ada e in basso Bruno", "Metti in cima Ada Verdolini che è la più anziana"):
    ver(C.chiesta(t) is None, f"si ritira: {t[:90]}", C.chiesta(t))
ver(all(C.chiesta(t)["dove"] == "in fondo" for t in ('aggiungi in fondo la scritta "Sedia pieghevole"', "scrivi in fondo «Pagamento a 30 giorni»", "aggiungi la nota «IVA esclusa» in fondo", "scrivi in fondo che siamo chiusi ad agosto e grazie a tutti")), "in fondo, ma proprio una scritta")

# ---- in quale foglio del file
DUE, UNO = (foglio.racconta(libro(BASE, x), "x.xlsx", "") for x in (con_turni, None))
MESI = re.sub("Prezzi", "Gennaio", re.sub("Turni", "Febbraio", DUE))
for t, com_e, atteso in (("Nel foglio Turni scrivi in alto che i prezzi dei turni extra sono nuovi", DUE, "Turni"), ("nel foglio prezzi togli la Tenda, poi nel foglio turni scrivi in alto che i turni sono definitivi", DUE, "Turni"), ("Nel foglio turni togli Bruno. Nel foglio prezzi scrivi in alto che i prezzi sono nuovi", DUE, "Prezzi"),
                         ("scrivi in alto che i prezzi dei turni sono nuovi", DUE, None), ("scrivi in alto nel foglio Turni che i prezzi sono nuovi", DUE, "Turni"), ("scrivi in alto che i prezzi sono nuovi nel foglio Turni", DUE, "Turni"), ("nel foglio febbraio scrivi in alto che i prezzi di gennaio sono vecchi", MESI, "Febbraio"),
                         ("copia gennaio in febbraio e scrivi in alto che il negozio è chiuso", MESI, None), ("In tutti i fogli scrivi in alto che il negozio è chiuso", DUE, None), ("nel file turni scrivi in alto che il negozio è chiuso", DUE, None), ("nel foglio Ferie scrivi in alto che il negozio è chiuso", DUE, None),
                         ("scrivi in alto che i prezzi sono nuovi", UNO, ""), ("nel foglio dei prezzi scrivi in alto che sono nuovi", UNO, ""), ("nel foglio Turni scrivi in alto che il negozio è chiuso", "[Foglio: Prezzi]\nVoce | Prezzo\n[Foglio: Turni]\nNome | Ore", "Turni"),
                         ("scrivi in alto che il negozio è chiuso", "[Foglio: Prezzi]\nVoce | Prezzo\n[Foglio: Turni]\nNome | Ore", None)):
    ver(C.quale_foglio(C.chiesta(t), com_e, "Documenti/turni.xlsx") == atteso, f"il foglio: {t[:80]} → {atteso!r}", C.quale_foglio(C.chiesta(t), com_e, "Documenti/turni.xlsx"))
ver('"foglio": "Turni"' in pronti_fogli.chiamate("Nel foglio Turni scrivi in alto che i prezzi dei turni extra sono nuovi", "x.xlsx", DUE)[-1] and "quale foglio" in pronti_fogli.chiamate("scrivi in alto che i prezzi dei turni sono nuovi", "x.xlsx", DUE)[-1], "la chiamata pronta dice il foglio giusto, o chiede quale")
ver(len(pronti_fogli.chiamate('Nel listino aggiungi in fondo "Sedia pieghevole"', "x.xlsx", UNO)) == len(pronti_fogli._le_altre('Nel listino aggiungi in fondo "Sedia pieghevole"', "x.xlsx", UNO)), "una voce nuova non diventa una scritta")
for storto in ("scrivi in alto " * 6000, "scrivi in alto che il " + "e poi " * 9000, "«" * 20_000, "metti " + "in cima " * 9000, *(f"scrivi in alto che i prezzi {x * 20_000}" for x in (" ", "\t", "a", ", ", "1,", "e poi ", "non ", "(")), *(f"{x * 9000}scrivi in alto che i prezzi valgono" for x in ("non ", "nel foglio a ", "di ", "a.a", "A"))):
    t0 = time.thread_time()
    C.quale_foglio(C.chiesta(storto) or {"prima": storto, "dopo": storto}, "Foglio «Prezzi»: colonne\nFoglio «Turni»: colonne", "x.xlsx")
    ver(time.thread_time() - t0 < 1, "un testo storto non lo rallenta", round(time.thread_time() - t0, 2))

# ---- la chiamata
Q = "Alza i prezzi e scrivi in alto che i prezzi valgono dal 1 febbraio 2027"
for a, che in (({"che": "scrivi", "casella": "A1", "valore": "Prezzi validi dal 1 febbraio 2027"}, "scritta"), ({"che": "aggiungi", "righe": [{"Voce": T, "Prezzo": ""}]}, "scritta"), ({"che": "titolo", "titolo": T}, "scritta"),
               ({"che": "scritta"}, "scritta"), ({"che": "scrivi", "quale": "Tenda", "colonna": "Prezzo", "valore": "33"}, "scrivi"), ({"che": "aggiungi", "righe": [{"Voce": "Tenda", "Prezzo": "30"}]}, "aggiungi")):
    p = pronti_fogli.per_il_pc({"file": "listino.xlsx", **a}, chiesto=Q)
    ver(p["che"] == che and (che != "scritta" or p["dove"] == "in cima" and "febbraio" in p["valore"]), f"{a} → {che}", p)
for t, a in ((Q, {"che": "scrivi", "casella": "D2", "valore": "valgono dal 1 febbraio 2027"}), ("Nella colonna A metti Prezzi 2027 e scrivi in alto che i prezzi 2027 sono IVA esclusa", {"che": "scrivi", "casella": "A1", "valore": "Prezzi 2027"}), ('aggiungi in fondo "Sedia pieghevole"', {"che": "aggiungi", "righe": [{"Voce": "Sedia pieghevole"}]}),
             ("Nelle note della Tenda metti «prezzo valido fino a febbraio» e scrivi in alto che i prezzi valgono fino a febbraio", {"che": "scrivi", "quale": "Tenda", "colonna": "Note", "valore": "prezzo valido fino a febbraio"})):
    ver(C.giusta(a, t) is a, f"questa chiamata non è la scritta: {a}", C.giusta(a, t))
pronte = pronti_fogli.chiamate("In listino.xlsx aumenta tutti i prezzi del 10% e scrivi in alto che valgono dal primo febbraio", "Documenti/listino.xlsx", foglio.racconta(libro(BASE), "listino.xlsx", ""))
ver(len(pronte) == 2 and "+10%" in pronte[0] and '"scritta"' in pronte[1] and "I prezzi valgono dal primo febbraio" in pronte[1], "due chiamate pronte: l'aumento e la scritta", pronte)
ver(T in nel_foglio.racconto("scritta", {"foglio": "Sheet", "righe": [1], "scritta": T, "dopo": []}, "listino.xlsx", True), "la domanda prima di farlo dice la frase")

# ---- tutto il giro, con l'AI che la mette in A1
CHIESTO = "In listino.xlsx, nei Documenti, scrivi in alto che i prezzi valgono dal 1 febbraio 2027."
pulita()
DOC.mkdir(parents=True, exist_ok=True)
(DOC / "listino.xlsx").write_bytes(libro(BASE, con_tutto))
r, v = jack(CHIESTO, [("pc_foglio", {"file": ["Documenti/listino.xlsx"], "che": "scrivi", "casella": "A1", "valore": T})], "Ho scritto in alto che i prezzi valgono dal 1 febbraio 2027.")
righe = righe_di((DOC / "listino.xlsx").read_bytes())
ver(righe[0][0] == T and righe[2][:2] == BASE[0] and not DOMANDE, "voleva scriverla in A1, sopra a «Voce»: la tabella resta intera", (righe[:4], DOMANDE))
pulita()
(DOC / "listino.xlsx").write_bytes(libro(BASE))
GUARDA = [("pc_foglio", {"file": ["Documenti/listino.xlsx"], "che": "guarda"})]
r, v = jack(CHIESTO, GUARDA, *["Fatto, l'ho scritto in alto."] * 3)
ver(righe_di((DOC / "listino.xlsx").read_bytes()) == [[T, None], [None, None], *BASE], "l'ha solo guardato e dice fatto: lo fa l'app", (r["reply"], righe_di((DOC / "listino.xlsx").read_bytes())))
pulita()
(DOC / "listino.xlsx").write_bytes(libro(BASE))
AUMENTO = "In listino.xlsx, nei Documenti, alza tutti i prezzi del 10% e scrivi in alto che valgono dal 1 febbraio 2027."
r, v = jack(AUMENTO, GUARDA, [("pc_foglio", {"file": ["Documenti/listino.xlsx"], "che": "scrivi", "colonna": "Prezzo", "valore": "+10%", "tutte": True})], *["Ho alzato i prezzi e scritto la data in alto."] * 3)
ver(righe_di((DOC / "listino.xlsx").read_bytes()) == [[T, None], [None, None], ["Voce", "Prezzo"], ["Tenda", 33], ["Sedia", 13.2], ["Tavolo", 55]], "alza i prezzi e dimentica la scritta: la mette l'app, una volta", (r["reply"], righe_di((DOC / "listino.xlsx").read_bytes())))
pulita()
(DOC / "listino.xlsx").write_bytes(libro(BASE))
r, v = jack(AUMENTO, GUARDA, [("pc_foglio", {"file": ["Documenti/listino.xlsx"], "che": "scrivi", "colonna": "Prezzo", "valore": "+10%", "tutte": True}), ("pc_foglio", {"file": ["Documenti/listino.xlsx"], "che": "scritta", "valore": "Prezzi in vigore dal 1/2/2027", "dove": "in cima"})],
            *["Ho alzato i prezzi e scritto la data in alto."] * 3)
righe = righe_di((DOC / "listino.xlsx").read_bytes())
ver(righe[0][0] == "Prezzi in vigore dal 1/2/2027" and len(righe) == 6 and righe[3][1] == 33, "l'ha scritta lei con altre parole: non ce ne sono due", righe)

# ---- e i giri che andavano storti
def giro(chiesto, *mosse, detto="Fatto."):
    pulita()
    (DOC / "listino.xlsx").write_bytes(libro(BASE, con_turni))
    r, _ = jack(chiesto, *mosse, *[detto] * 3)
    b = (DOC / "listino.xlsx").read_bytes()
    return righe_di(b, "Prezzi"), righe_di(b, "Turni"), r["reply"]


TURNI = [["Nome", "Ore"], ["Ada", 3], ["Bruno", 4]]
p, t, detto = giro("In listino.xlsx, nei Documenti, nel foglio Turni scrivi in alto che i prezzi dei turni extra sono nuovi.", GUARDA)
ver(p == BASE and t == [["I prezzi dei turni extra sono nuovi", None], [None, None], *TURNI], "«nel foglio Turni»: la mette l'app, nel foglio giusto", (p, t, detto))
p, t, detto = giro("In listino.xlsx, nei Documenti, scrivi in alto che i prezzi dei turni sono nuovi.", GUARDA)
ver(p == BASE and t == TURNI, "non si sa in quale foglio: l'app non lo fa al posto dell'AI", (p, t, detto))
p, t, detto = giro("In listino.xlsx, nei Documenti, alza i prezzi del 10%. Non serve che scrivi in alto che i prezzi sono cambiati.", GUARDA, [("pc_foglio", {"file": ["Documenti/listino.xlsx"], "foglio": "Prezzi", "che": "scrivi", "colonna": "Prezzo", "valore": "+10%", "tutte": True})], detto="Ho alzato i prezzi.")
ver(p == [["Voce", "Prezzo"], ["Tenda", 33], ["Sedia", 13.2], ["Tavolo", 55]] and t == TURNI, "«non serve che scrivi…»: non scrive niente", (p, t, detto))
p, t, detto = giro('In listino.xlsx, nei Documenti, nel foglio Prezzi aggiungi in fondo "Sedia pieghevole"', GUARDA, [("pc_foglio", {"file": ["Documenti/listino.xlsx"], "foglio": "Prezzi", "che": "aggiungi", "righe": [{"Voce": "Sedia pieghevole"}]})], detto="Ho aggiunto la sedia pieghevole.")
ver(p == [*BASE, ["Sedia pieghevole", None]] and t == TURNI, "una voce in fondo all'elenco resta una voce", (p, t, detto))
fine()
