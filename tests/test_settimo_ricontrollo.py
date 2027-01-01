"""Il settimo ricontrollo (1/1/2027): due lettori hanno riletto il lavoro della notte e trovato 43 errori. Qui quelli che non stanno già nella prova del loro modulo. Nomi e numeri inventati, AI finta."""
import datetime
import io

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi
from docx import Document
from openpyxl import Workbook, load_workbook

from app import da_non_scrivere, file_di_code, lavoro_pc, mai_detto, non_ho_accesso, orari_a_lettere as O, scritto_grande, tratto_di_giorni

# ---- gli orari delle corriere
VENERDI = datetime.date(2027, 1, 1)
LINEA = ("Linea 7\nPartenza | Arrivo | Note\n6.20 | 6.55 | A\n7.05 | 7.40 | B\n8.10 | 8.45 | C\n20.00 | 20.35 |\nA = {a}\nB = solo il sabato\nC = {c}\n")
partono = lambda testo, g: [o[0] for t in O.corse(testo, g, VENERDI) for o, _s, _p in t["si"]]  # noqa: E731
for a, sabato, lunedi in (("non si effettua il sabato", False, True), ("soppressa", False, False), ("feriale escluso sabato", False, True), ("Saturdays excepted", False, True), ("sabato escluso", False, True), ("festivo e prefestivo", True, False), ("feriale", True, True),
                          ("si effettua solo il sabato, dal 15 giugno al 15 settembre", False, False), ("sospesa dal 15 giugno al 15 settembre", True, True)):
    t = LINEA.format(a=a, c="tutti i giorni")
    ver(("6.20" in partono(t, 5), "6.20" in partono(t, 0)) == (sabato, lunedi), f"«{a}»", (partono(t, 5), partono(t, 0)))
ver(not O.corse(LINEA.format(a="sospesa nel mese di agosto", c="tutti i giorni"), 5, VENERDI), "«sospesa in agosto»: quella lettera non si sa, e non si conta niente")
DUE = ("ORARIO FERIALE\nPartenza | Arrivo | Note\n6.20 | 6.55 | \n7.05 | 7.40 | 5\n8.10 | 8.45 | 6\n\nORARIO FESTIVO\nPartenza | Arrivo | Note\n9.00 | 9.35 | \n15.00 | 15.35 | D\n16.00 | 16.35 | D\n\n5 = dal lunedì al venerdì\n6 = solo il sabato\nD = solo la domenica\n")
ver(partono(DUE, 5) == ["6.20", "8.10"] and partono(DUE, 6) == ["9.00", "15.00", "16.00"], "il titolo della tabella dice i giorni", (partono(DUE, 5), partono(DUE, 6)))
for chiede, insiste in (("fammi un foglietto con le corse del sabato", True), ("fammi un foglietto con le corse del sabato mattina", False), ("le corse del sabato, solo l'andata, in un foglietto", False), ("un foglietto coi pullman del sabato dopo le 13", False), ("le corse del sabato, andata e ritorno, in un foglietto", True)):
    st: dict = {}
    O._oggi = lambda: VENERDI
    O.nota(st, chiede, {"orario.txt": LINEA.format(a="feriale", c="tutti i giorni")})
    st["scritti_davvero"] = [{"testo": "Corse del sabato\n6.20 - 6.55\n7.05 - 7.40\n"}]
    ver(bool(O.manca(st, "Ecco il foglietto.")) == insiste, f"{'le vuole tutte' if insiste else 'ne ha chiesta una parte'}: {chiede}", O.manca({**st, "corse_dette": False}, "Ecco."))

# ---- «fallo avere a Marta»: il messaggio l'ha chiesto
for detto in ("controlla a che ora apre la posta domani e informa Marta", "prepara il foglio presenze di dicembre, devo mandarlo al commercialista, puoi pensarci tu?", "calcola il totale della cena diviso sei e dillo agli altri nel gruppo", "metti in ordine i turni e poi passali a Marta",
              "calcola quanto mi deve Ugo di quote e sollecitalo", "prepara la fattura di dicembre e falla avere a Marta", "trova le foto della festa e postale nel gruppo"):
    ver(not mai_detto.messaggio({}, detto), f"l'ha chiesto lui: {detto}")
for detto in ("Devo mandare il preventivo ai Ferretti: me lo fai in Word?", "fammi il riassunto del verbale in un foglio Word, poi lo mando io", "trova le informazioni sul corso di yoga e mettile in un foglio"):
    ver(mai_detto.messaggio({}, detto), f"nessuno l'ha chiesto: {detto}")

# ---- una data detta a parole, e la colonna che guarda già la casella vuota
NOLO = ["Attrezzo", "Uscito il", "Rientrato il"], ["Sci 1", datetime.date(2026, 12, 20), None], ["Sci 2", datetime.date(2026, 12, 21), datetime.date(2026, 12, 23)], ["Sci 3", datetime.date(2026, 12, 22), datetime.date(2026, 12, 29)], ["Sci 4", datetime.date(2026, 12, 22), datetime.date(2026, 12, 24)]


def nolo():
    pulita()
    w = Workbook()
    for r in NOLO:
        w.active.append(r)
    w.save(DOC / "noleggi.xlsx")


def casella(c):
    v = load_workbook(DOC / "noleggi.xlsx").active[c].value
    return v.date() if isinstance(v, datetime.datetime) else v


SCRIVI = [("pc_foglio", {"file": "Documenti/noleggi.xlsx", "che": "scrivi", "quale": "Sci 1", "colonna": "Rientrato il", "valore": "13/01/2027"})]
for detto, si in (("nel foglio noleggi gli Sci 1 tornano il tredici", True), ("nel foglio noleggi gli Sci 1 sono tornati dopo tre giorni, segnalo", True), ("nel foglio noleggi segna che Sci 1 rientra a metà gennaio", True), ("nel foglio noleggi aggiungi una colonna coi giorni fuori e il totale", False),
                  ("nel foglio noleggi agosto aggiungi una colonna con quanto paga ognuno", False)):
    nolo()
    jack(detto, SCRIVI, "Fatto.")
    ver((casella("C2") == datetime.date(2027, 1, 13)) == si, f"{'si scrive' if si else 'non si inventa'}: {detto}", casella("C2"))
for formula in ('=IF(C2="","no","sì")', '=IF(ISBLANK(C2),"da sollecitare","ok")', '=IF(C2<>"","sì","no")'):
    nolo()
    jack("nel foglio noleggi aggiungi una colonna che dice se è rientrato sì o no", [("pc_foglio", {"file": "Documenti/noleggi.xlsx", "che": "colonna", "nome_colonna": "Rientrato", "valori": formula})], "Fatto.")
    ver(casella("D2") == formula, f"la casella vuota la guarda già la formula: {formula}", casella("D2"))
nolo()
jack("nel foglio noleggi aggiungi una colonna coi giorni fuori", [("pc_foglio", {"file": "Documenti/noleggi.xlsx", "che": "colonna", "nome_colonna": "Giorni", "valori": "=C2-B2"})], "Fatto.")
ver(str(casella("D2")).startswith('=IF(C2="","",'), "una differenza con la data che manca resta vuota, come prima", casella("D2"))


# ---- due Conti: dove va messo non dice quale dei due è
def corsi():
    pulita()
    w = Workbook()
    for r in (["Nome", "Giorno", "Città"], ["Ivo Conti", "giovedì", "Latina"], ["Mara Conti", "martedì", "Roma"], ["Tea Poli", "lunedì", "Latina"]):
        w.active.append(r)
    w.save(DOC / "corsi.xlsx")


for detto, chi, r_giusta in (("nel foglio corsi sposta Conti al giovedì", "Mara Conti", None), ("nel foglio corsi metti Conti a Latina", "Mara Conti", None), ("nel foglio corsi sposta Conti, quella di Roma, al giovedì", "Mara Conti", "B3"), ("nel foglio corsi il Conti di Latina spostalo al lunedì", "Ivo Conti", "B2"), ("nel foglio corsi sposta Conti dal martedì al giovedì", "Mara Conti", "B3")):
    corsi()
    r, _v = jack(detto, [("pc_foglio", {"file": "Documenti/corsi.xlsx", "che": "scrivi", "quale": chi, "colonna": "Giorno", "valore": "sabato"})], "Fatto.")
    f = load_workbook(DOC / "corsi.xlsx").active
    ver((f[r_giusta].value == "sabato") if r_giusta else (f["B2"].value, f["B3"].value) == ("giovedì", "martedì") and "Ivo Conti" in r["reply"] and "Mara Conti" in r["reply"], f"{'si sa chi è' if r_giusta else 'lo chiede'}: {detto}", r["reply"])


# ---- la scadenza non è la data del verbale
def verbale(detto, testo):
    pulita()
    d = Document()
    for riga in ("Verbale di assemblea", "Si decide di rifare il tetto.", "Latina, 2 gennaio 2027", "Il presidente"):
        d.add_paragraph(riga)
    d.save(DOC / "verbale.docx")
    jack(detto, [("pc_file_cambia", {"azione": "scrivi", "file": ["verbale.docx"], "cartella": "Documenti", "testo": testo, "in_fondo": True})], "Fatto.")
    return [p.text for p in Document(DOC / "verbale.docx").paragraphs]


for detto, testo, resta in (("nel verbale in fondo sotto metti anche la scadenza 12 marzo 2027", "12 marzo 2027", True), ("nel verbale in fondo aggiungi la consegna delle chiavi il 12 marzo 2027", "12 marzo 2027", True), ("nel verbale in fondo metti la data della prossima riunione 12 marzo 2027", "12 marzo 2027", True),
                            ("nel verbale in fondo metti la data 4 gennaio 2027", "4 gennaio 2027", False), ("nel verbale della riunione in fondo metti la data, 4 gennaio 2027", "4 gennaio 2027", False)):
    righe = verbale(detto, testo)
    ver(("Latina, 2 gennaio 2027" in righe) == resta, f"{'un altra data' if resta else 'la data del documento'}: {detto}", righe)

# ---- «il PC è spento»
ST = {"sul_pc": True, "fatti_pc": [("pc_file_cambia", "{}", "PC1: Spostato.")], "chiesto": "sposta a.pdf nei Documenti"}
for detto, falsa in (("La copia parte alle 22, ma se il computer è spento non parte.", False), ("Ogni sera parte il backup; quando il PC è spento si salta.", False), ("Il portatile di Anna è spento.", False), ("Ho scritto il cartello: «Il PC della cassa è spento dalle 20».", False), ("Il PC 4 dell'aula è spento.", False),
                     ("Il tuo PC è spento: riaccendilo.", True), ("Non posso farlo, il computer risulta scollegato.", True), ("Il PC è offline, riprova più tardi.", True)):
    ver(bool(non_ho_accesso._spento(ST, detto)) == falsa, f"{'è falso' if falsa else 'si può dire'}: {detto}", non_ho_accesso._spento(ST, detto))

# ---- «sì ma non adesso»
def risponde(ora):
    return {"chiesto": ora, "user_message": ora, "messages": [{"role": "user", "content": "guarda app.py"}, {"role": "assistant", "content": "Manca il controllo sulle date. Vuoi che lo aggiunga?"}, {"role": "user", "content": ora}]}


for ora in ("sì", "ma certo", "va bene", "vai tranquillo", "sì ma lascia stare i colori", "ok fallo", "sì, domani lo uso a scuola", "certo, aggiungilo", "perfetto, procedi"):
    ver(file_di_code._ha_detto_si(risponde(ora)), f"è un sì: {ora}")
for ora in ("sì ma non adesso", "certo domani", "ok ho capito grazie", "magari un'altra volta", "sì però prima fammi vedere il codice", "ok ma prima spiegami perché", "certo che no", "sì sì ho capito, lascia stare", "perfetto così", "magari, ma non toccare niente per ora"):
    ver(not file_di_code._ha_detto_si(risponde(ora)), f"non è un sì: {ora}")

# ---- scritto grande
for detto, grande in (("Scrivimi una lettera al dottore: mia madre non ci vede bene da un occhio", False), ("una lettera all'assicurazione, mio padre non vede bene da quando è caduto", False), ("un foglio in Word, mia zia non ci vede bene", True), ("il foglietto delle medicine per nonno, che ci vede poco", True),
                      ("una lettera al dottore scritta in grande", True)):
    ver(scritto_grande.vuole(detto) == grande, f"{'grande' if grande else 'normale'}: {detto}")
for titolo, atteso in (("Cibi da tenere a < 4 gradi", "Cibi da tenere a < 4 gradi"), ("Sconto > 20%", "Sconto > 20%"), ("Borgo Vecchio <-> Fontanella", "Borgo Vecchio - Fontanella"), ("Andata -> Ritorno", "Andata - Ritorno"), ("C++ <vector>", "C++ vector")):
    a = scritto_grande.pulito({"chiesto": "fammi un foglio"}, {"titolo": titolo})[0]
    ver(a["titolo"] == atteso, f"il titolo «{titolo}»", a["titolo"])

# ---- un tratto di giorni: di chi è, che cosa resta fuori
def turni(**pieni):
    w = Workbook()
    w.active.title = "Gennaio 2027"
    w.active.append(["Nome", *range(1, 32)])
    for chi in ("Anna", "Bruno", "Carla"):
        w.active.append([chi, *[pieni.get(chi, {}).get(g) for g in range(1, 32)]])
    b = io.BytesIO()
    w.save(b)
    return b.getvalue()


def segnati(detto, chi, giorno, valore="F", spiegazione="", **pieni):
    riga, gia, riposo = tratto_di_giorni._le_altre(turni(**pieni), {"che": "scrivi", "quale": chi, "colonna": str(giorno), "valore": valore}, spiegazione, detto)
    return [int(k) for k in list(riga)[1:]], gia, riposo


for detto, chi, giorno, atteso in (("metti in ferie Bruno dal 19 al 22", "Bruno", 19, [19, 20, 21, 22]), ("metti in ferie Bruno dall'11 al 15, però il 13 lavora", "Bruno", 11, [11, 12, 14, 15]), ("metti in ferie Bruno dall'11 al 15 tranne il 13", "Bruno", 11, [11, 12, 14, 15]),
                                   ("Anna fa mattina dal 4 all'8 e Bruno solo il 4", "Bruno", 4, []), ("Anna fa mattina dal 4 all'8 e Bruno solo il 4", "Anna", 4, []), ("Anna in ferie dal 4 all'8, Bruno il 4 pomeriggio", "Bruno", 4, []), ("Anna in ferie dal 4 all'8, Bruno il 4 pomeriggio", "Anna", 4, [4, 5, 6, 7, 8]),
                                   ("Bruno in ferie dal 19 al 22, anzi no dal 19 al 21", "Bruno", 19, [19, 20, 21]), ("Bruno e Anna in ferie dal 19 al 22", "Bruno", 19, [19, 20, 21, 22]), ("trag Bruno Urlaub ein vom 5. bis 8.", "Bruno", 5, [5, 6, 7, 8])):
    ver(segnati(detto, chi, giorno)[0] == atteso, f"{chi}, {giorno}: {detto}", segnati(detto, chi, giorno))
g, gia, _r = segnati("metti in ferie Bruno dal 19 al 22", "Bruno", 19, Bruno={19: "M", 20: "M", 21: "P", 22: "M"})
ver(g == [19] and len(gia) == 3 and "P" in gia[1], "se c'è già il turno non si copre di nascosto: si dice all'AI", (g, gia))

# ---- quello che non va scritto nel foglio che leggono gli altri
for riga, chiesto, resta in (("Laminato: non metterlo in cucina, ma in camera va bene", "fammi un foglio Word coi consigli per i pavimenti", True), ("Non dite che non vi avevamo avvisato: sconti fino al 50%", "fammi un volantino per il negozio", True),
                             ("Sconto a sorpresa per Natale: non perdetelo", "fammi un avviso per la bacheca del negozio", True), ("Caparra di Serra: non scriverlo nel foglio", "fammi un foglio Word con le quote da dare ai soci, da questi appunti", False)):
    nota = da_non_scrivere.nota_per_se(f"Appunti\n{riga}\nRitrovo alle 9", chiesto)
    ver((riga[:20] in nota) != resta, f"{'si può scrivere' if resta else 'resta fuori'}: {riga}", nota)

# ---- «una scritta rossa sulla maglietta» non è un colore da cambiare sul PC
for detto in ("che scritta metto sulle magliette della gara? più grande si legge meglio?", "ricetta della torta con la scritta più grande in cima", "mi fai un disegno col sole più grande?"):
    ver(not (lavoro_pc._PIU_GRANDI.search(detto) and not lavoro_pc._DI_UN_ALTRA_COSA.search(detto)), f"non è il computer: {detto}")
fine()
