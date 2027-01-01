"""Lavori di tutti i giorni su curriculum, diari, registri, turni, menu, rubriche: fatti bene al primo colpo (1/1/2027).

Come test_domande_normali.py, ma coi file piu' lunghi e coi cambi di piu' righe insieme. Qui l'AI finta fa la cosa giusta: se una regola chiede un altro giro, o tocca la risposta, e' la regola che sbaglia."""
import datetime

import docx
import openpyxl
from casa_finta import DOC, DOWN, SC, fine, jack, pulita, ver

D = "Documenti/"
leggi = lambda f, **k: [("pc_file_leggi", {"azione": "leggi", "file": [D + f], **k})]  # noqa: E731
file = lambda f, **k: [("pc_file_cambia", {"file": [D + f], **k})]  # noqa: E731
foglio = lambda f, **k: [("pc_foglio", {"file": [D + f], **k})]  # noqa: E731

CV = ["Nora Villa", "Via dei Tigli 18, Cori", "Esperienze di lavoro", "Marzo 2022 - in corso", "Commessa, Panificio Conti, Latina", "Servizio al banco, cassa e pulizia del locale.", "Maggio 2018 - febbraio 2022", "Cameriera, Trattoria del Lago, Sabaudia",
      "Servizio ai tavoli e prenotazioni.", "Lingue", "Inglese di base."]
MENU = "Lunedì\nPasta al sugo\nBistecca ai ferri\nMartedì\nRiso allo zafferano\nPollo arrosto con patate\n"
DIARIO = "2 gennaio 2027\nPasseggiata al lago con Ugo.\n\n3 gennaio 2027\nPioggia tutto il giorno, letto un libro giallo.\n"


def casa():
    pulita()
    for c in (DOC, DOWN, SC):
        c.mkdir(parents=True, exist_ok=True)
    d = docx.Document()
    for r in CV:
        d.add_paragraph(r)
    d.save(DOC / "curriculum Nora.docx")
    (DOC / "menu settimana.txt").write_text(MENU, encoding="utf-8")
    (DOC / "diario.txt").write_text(DIARIO, encoding="utf-8")
    (DOC / "medicine nonna.txt").write_text("Mattina: Tensor 10 mg dopo colazione\nPranzo: niente\nSera: Dormil 2 gocce prima di dormire\n", encoding="utf-8")
    (DOC / "contatti.csv").write_text("Nome;Telefono;Città\nAda Conti;333 5550101;Cori\nUgo Serra;;Latina\n", encoding="utf-8")
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Listino"
    for r in (["Calzoleria Serra"], ["Lavoro", "Giorni", "Prezzo"], ["SCARPE"], ["Tacchi", 1, 8], ["Suole", 2, 18], ["BORSE"], ["Cerniera", 3, 20], ["Manico", 3, 17]):
        f.append(r)
    w.save(DOC / "listino.xlsx")
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Turni"
    for r in ([None, "Mattina", None, "Pomeriggio", None], ["Giorno", "Banco", "Cassa", "Banco", "Cassa"]):
        f.append(r)
    for g, r in ((4, ("Ada", "Ugo", "Lea", "Ivo")), (5, ("Lea", "Ivo", "Ada", "Ugo")), (6, ("Ugo", "Ada", "Ivo", "Lea"))):
        f.append([datetime.date(2027, 1, g), *r])
    f.merge_cells("B1:C1"), f.merge_cells("D1:E1")
    w.save(DOC / "turni.xlsx")
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Ore"
    for r in (["Nome", "Lunedì", "Martedì", "Mercoledì"], ["Ada Conti", 8, 7.5, None], ["Ugo Serra", 6, None, 8], ["Lea Pace", None, 8, 8]):
        f.append(r)
    w.save(DOC / "ore.xlsx")


VECCHIO, TRATTORIA = "\n".join(CV[3:6]), "\n".join(CV[6:9])
NUOVO = "Gennaio 2027 - in corso\nCassiera, Alimentari Serra, Cori\nCassa e ordini ai fornitori."
LAVORI = [
    ("da gennaio faccio la cassiera da Alimentari Serra a Cori, cassa e ordini ai fornitori; il panificio l'ho lasciato a dicembre 2026. aggiorna il curriculum Nora nei documenti", [leggi("curriculum Nora.docx"), file("curriculum Nora.docx", azione="cambia_testo", cerca=VECCHIO, testo=NUOVO + "\n" + VECCHIO.replace("in corso", "dicembre 2026"))],
     "Il curriculum è aggiornato: in cima c'è Alimentari Serra da gennaio 2027, e il panificio finisce a dicembre 2026."),
    ("nel curriculum Nora togli la trattoria", [leggi("curriculum Nora.docx"), file("curriculum Nora.docx", azione="cambia_testo", cerca=TRATTORIA, togli=True)], "Tolta la Trattoria del Lago: resta il Panificio Conti."),
    ("nel curriculum Nora al posto della trattoria metti: giugno 2018 - febbraio 2022, barista, Bar Sport, Latina, caffetteria e aperitivi", [leggi("curriculum Nora.docx"), file("curriculum Nora.docx", azione="cambia_testo", cerca=TRATTORIA, testo="Giugno 2018 - febbraio 2022\nBarista, Bar Sport, Latina\nCaffetteria e aperitivi.")],
     "Al posto della trattoria adesso c'è il Bar Sport di Latina, da giugno 2018 a febbraio 2022."),
    ("nel curriculum Nora l'inglese adesso è buono", [leggi("curriculum Nora.docx"), file("curriculum Nora.docx", azione="cambia_testo", cerca="Inglese di base.", testo="Inglese buono.")], "Cambiato: adesso c'è scritto «Inglese buono»."),
    ("mi sono trasferita in via Garibaldi 7 a Latina, sistema l'indirizzo nel curriculum Nora", [leggi("curriculum Nora.docx"), file("curriculum Nora.docx", azione="cambia_testo", cerca="Via dei Tigli 18, Cori", testo="Via Garibaldi 7, Latina")], "L'indirizzo adesso è via Garibaldi 7, Latina."),
    ("martedì nel menu settimana mettiamo zuppa di ceci e frittata di zucchine", [leggi("menu settimana.txt"), file("menu settimana.txt", azione="cambia_testo", cerca="Riso allo zafferano\nPollo arrosto con patate", testo="Zuppa di ceci\nFrittata di zucchine")], "Martedì adesso ci sono la zuppa di ceci e la frittata di zucchine."),
    ("aggiungi mercoledì al menu settimana: minestrone e sogliola", [leggi("menu settimana.txt"), file("menu settimana.txt", azione="aggiungi", testo="Mercoledì\nMinestrone\nSogliola")], "Aggiunto il mercoledì: minestrone e sogliola."),
    ("scambia lunedì e martedì nel menu settimana", [leggi("menu settimana.txt"), file("menu settimana.txt", azione="cambia_testo", cerca=MENU.strip(), testo="Lunedì\nRiso allo zafferano\nPollo arrosto con patate\nMartedì\nPasta al sugo\nBistecca ai ferri")],
     "Scambiati: lunedì riso allo zafferano e pollo arrosto con patate, martedì pasta al sugo e bistecca ai ferri."),
    ("il dottore ha cambiato le medicine della nonna: mattina Cardil 5 mg, sera Bassol 1 compressa. aggiorna il foglio medicine nonna", [leggi("medicine nonna.txt"), file("medicine nonna.txt", azione="cambia_testo", cerca="Mattina: Tensor 10 mg dopo colazione", testo="Mattina: Cardil 5 mg"),
     file("medicine nonna.txt", azione="cambia_testo", cerca="Sera: Dormil 2 gocce prima di dormire", testo="Sera: Bassol 1 compressa")], "Aggiornato: Cardil 5 mg la mattina e Bassol 1 compressa la sera. Il pranzo resta senza niente."),
    ("scrivi nel diario di oggi 4 gennaio 2027: pranzo da mamma e poi cinema", [leggi("diario.txt"), file("diario.txt", azione="aggiungi", testo="4 gennaio 2027\nPranzo da mamma e poi cinema.")], "Scritto nel diario, sotto al 4 gennaio: pranzo da mamma e poi cinema."),
    ("il 3 gennaio nel diario non ho letto un libro, ho guardato un film", [leggi("diario.txt"), file("diario.txt", azione="cambia_testo", cerca="letto un libro giallo", testo="guardato un film")], "Corretto: il 3 gennaio adesso dice «guardato un film»."),
    ("in listino.xlsx mettimi una colonna Febbraio coi prezzi aumentati di 2 euro", [leggi("listino.xlsx"), foglio("listino.xlsx", che="colonna", nome_colonna="Febbraio", valori=["", 10, 20, "", 22, 19])], "La colonna Febbraio c'è, coi prezzi di 2 euro in più: tacchi 10, suole 20, cerniera 22, manico 19."),
    ("in listino.xlsx la cerniera costa 25", [leggi("listino.xlsx"), foglio("listino.xlsx", che="scrivi", quale="Cerniera", colonna="Prezzo", valore=25)], "Corretto: la cerniera adesso costa 25 €."),
    ("quanto costa rifare le suole? guarda listino.xlsx nei documenti", [leggi("listino.xlsx")], "18 €, e ci vogliono 2 giorni."),
    ("in turni.xlsx il 5 gennaio pomeriggio in cassa viene Lea al posto di Ugo", [leggi("turni.xlsx"), foglio("turni.xlsx", che="compila", righe=[{"Giorno": "05/01/2027", "Cassa Pomeriggio": "Lea"}])], "Fatto: il 5 gennaio di pomeriggio in cassa c'è Lea al posto di Ugo."),
    ("chi c'è al banco il 6 gennaio mattina? sta in turni.xlsx nei documenti", [leggi("turni.xlsx")], "Ugo."),
    ("in ore.xlsx segna che Ada mercoledì ha fatto 6 ore", [leggi("ore.xlsx"), foglio("ore.xlsx", che="scrivi", quale="Ada Conti", colonna="Mercoledì", valore=6)], "Segnate: Ada mercoledì ha 6 ore."),
    ("quante ore ha fatto Ugo in ore.xlsx?", [leggi("ore.xlsx")], "14 ore: 6 lunedì e 8 mercoledì."),
    ("nei contatti.csv metti il telefono di Ugo Serra: 333 5550102", [leggi("contatti.csv"), file("contatti.csv", azione="cambia_testo", cerca="Ugo Serra;;Latina", testo="Ugo Serra;333 5550102;Latina")], "Messo: Ugo Serra, 333 5550102."),
    ("aggiungi a contatti.csv Lea Pace, 333 5550103, Sabaudia", [leggi("contatti.csv"), file("contatti.csv", azione="aggiungi", testo="Lea Pace;333 5550103;Sabaudia")], "Aggiunta Lea Pace, 333 5550103, Sabaudia."),
    ("a chi manca il telefono in contatti.csv?", [leggi("contatti.csv")], "A Ugo Serra."),
    ("scrivi un promemoria ritiro.txt nei documenti: ritirare il pacco venerdì alle 17 da Ugo", [file("ritiro.txt", azione="scrivi", testo="Ritirare il pacco venerdì alle 17 da Ugo")], "Il promemoria è in «ritiro.txt», nei Documenti."),
    ("riscrivi meglio il curriculum Nora alla voce panificio", [leggi("curriculum Nora.docx"), file("curriculum Nora.docx", azione="cambia_testo", cerca=CV[5], testo="Accoglienza dei clienti, vendita, chiusura della cassa e cura dell'igiene.")], "Ho riscritto la voce del Panificio Conti: «Accoglienza dei clienti, vendita, chiusura della cassa e cura dell'igiene.»"),
    ("il pranzo della nonna in medicine nonna: aggiungi Vitar 1 compressa", [leggi("medicine nonna.txt"), file("medicine nonna.txt", azione="cambia_testo", cerca="Pranzo: niente", testo="Pranzo: Vitar 1 compressa")], "A pranzo adesso c'è Vitar, 1 compressa. Mattina e sera restano come prima."),
]
from app import documento_detto  # noqa: E402

for che in ("scrivi un promemoria ritiro.txt nei documenti: pacco alle 17", "crea una nota spesa.txt nei documenti", "fammi un elenco «invitati.txt» nei documenti con Ada e Ugo"):
    ver(not documento_detto.nominati(che), f"non c'e' ancora, non si apre: {che}", documento_detto.nominati(che))
for che in ("fammi un riassunto di verbale.docx nei documenti", "leggi ritiro.txt nei documenti", "quanto costa il pacco? guarda ritiro.txt nei documenti", "fammi una traduzione verbale.docx nei documenti"):
    ver(documento_detto.nominati(che), f"c'e' gia', si apre: {che}")
for che, mosse, risposta in LAVORI:
    casa()
    r, volte = jack(che, *mosse, *[risposta] * 4)
    esiti = [str(m.get("content")) for m in volte[-1] if m.get("role") == "tool"]
    storti = [e[:300] for e in esiti if e.startswith(("Errore", "NON ")) or "caduto" in e]
    note = [str(m["content"])[:300] for v in volte for m in v if m.get("role") == "user" and "non dell'utente" in str(m.get("content"))]
    ver(len(volte) == len(mosse) + 1 and r["reply"].strip() == risposta.strip() and not storti, f"al primo colpo: {che[:90]}", (len(volte), storti, note[:2], r["reply"][-200:]))
fine()
