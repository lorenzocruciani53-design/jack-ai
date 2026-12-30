"""«Poi scrivimi la lettera in Word», e la lettera non nasce (AI vera, 27/12/2026). Uso: python tests/test_documento_chiesto.py"""
import time

import casa_finta  # noqa: F401 - prima di tutto: niente chiavi vere, niente database vero

from casa_finta import fine, ver

from app import documento_chiesto as D, fine_lavoro, note_tradotte, tappe

PORTONCINO = ("Nei Documenti c'è la cartella Portoncino, coi preventivi per la porta d'ingresso nuova. Ai nomi dei file non farci caso, ognuno li ha chiamati come gli pareva. Quelli scaduti spostali in una "
              "cartella Scaduti, sempre lì dentro. Con quelli ancora validi fammi un foglio Excel, salvato in Portoncino: la ditta, il prezzo finito, cioè col montaggio e l'IVA, e fino a quando vale, dal meno caro "
              "al più caro. Poi scrivimi la lettera in Word per la ditta che fra queste costa meno: le dico che accetto il preventivo, col numero e il prezzo, e le chiedo se riesce a montarla entro la fine di marzo. "
              "Firmato Ettore Salvi.")
ATTESTATI = ("Nei Documenti c'è la cartella Attestati, con i corsi sulla sicurezza dei miei operai. I file hanno nomi che non dicono niente, bisogna aprirli. Dentro Attestati fammi una cartella per ogni persona, "
             "con nome e cognome, e spostaci dentro i suoi. Poi, sempre dentro Attestati, fammi un foglio Excel con la persona, il corso e la scadenza, in ordine dalla scadenza più vecchia alla più lontana, e una "
             "lettera in Word per il Centro Formazione Verdolini dove chiedo di rifare i corsi già scaduti e quelli che scadono entro la fine di marzo 2027: per ognuno scrivi chi è, che corso è e quando scade. "
             "La lettera la firmo io, Nadia Ferri, della Falegnameria Ferri.")
FOGLIO = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet Preventivi Portoncino"
LETTERA = "application/vnd.openxmlformats-officedocument.wordprocessingml.document Lettera"
FERMA = "Il foglio Excel è stato creato. Adesso crea la lettera in Word per la ditta che offre il prezzo più basso."

# ---- la richiesta vera: fatto il foglio, la lettera non c'e'
s = {"sul_pc": True, "creati_qui": {FOGLIO: "x"}}
for chiesto, nome in ((PORTONCINO, "i preventivi"), (ATTESTATI, "gli attestati: «fammi un foglio Excel…, e una lettera in Word»")):
    ver("crea_file" in D.manca(s, FERMA, chiesto) and "word" in D.manca(s, FERMA, chiesto), f"{nome}: la lettera in Word non e' nata, e glielo si dice", D.manca(s, FERMA, chiesto)[:120])
    ver(D.verita(s, "Fatto tutto.", chiesto).startswith("Attenzione:"), f"{nome}: se risponde lo stesso, l'utente lo sa")
    ver(D.manca({**s, "creati_qui": {FOGLIO: "x", LETTERA: "y"}}, "Fatto tutto.", chiesto) == "" and D.verita({**s, "creati_qui": {FOGLIO: "x", LETTERA: "y"}}, "Fatto tutto.", chiesto) == "", f"{nome}: nata la lettera, niente")
ver(D.verita(s, "Fatto.", PORTONCINO) in [f[0] for f in note_tradotte.FRASI], "la frase per l'utente e' fra quelle tradotte")

# ---- chi lo chiede, in tanti modi
for chiesto in ("Scrivimi una lettera in Word per il condominio.", "Fammi un documento Word con il verbale di ieri.", "Fammi un documento di Word con il verbale.", "Preparami il contratto in Word, due pagine.", "Mi serve un file Word con l'elenco dei soci.",
                "Crea un file .docx con la relazione.", "Vorrei la disdetta in formato Word.", "Fammi il foglio Excel dei soci e poi una lettera in Word per ognuno.", "Write the letter in Word for the supplier.",
                "Please make a Word document with the minutes.", "Spiegami in un documento Word come funziona la dichiarazione dei redditi.", "Fammi un documento Word che spieghi come si crea una fattura.", "Riassumi l'articolo in un file Word.", "Metti tutto in un documento Word.", "Explain in a Word document how taxes work.", "Schreib den Brief in Word.", "Escribe la carta en Word para el proveedor.", "scrivi in Word la lettera per il colloquio: martedì 12 gennaio alle 15"):
    ver(D.manca(s, "Fatto.", chiesto) != "", f"lo chiede: «{chiesto[:60]}»")
# ---- chi non lo chiede: il file c'e' gia', o Word non c'entra
for chiesto in ("Apri la lettera in Word che ho sul desktop e dimmi cosa dice.", "Nel documento Word che c'è nei Documenti correggi la data.", "Leggi il file Word allegato e fammi un riassunto.", "Scrivimi due righe per Anna.",
                "Stampa il documento Word di ieri.", "Fammi un foglio Excel coi soci.", "Fammi un PDF con la ricetta.", "Apri Word.", "Dal file Word dei turni copia i nomi nel foglio Excel.", "Rinomina il file .docx in verbale.",
                "Sposta i file Word nella cartella Lettere.", "Vorrei che gli schemi, cioè i PDF, andassero in una cartella Schemi, le foto in una cartella Foto e gli appunti, che sono i file di testo e quelli di Word, in una cartella Appunti.",
                "Voglio imparare a fare un grafico in Excel, spiegami i passaggi.", "Insegnami a fare una tabella in Excel.", "Come si crea un documento Word con l'indice?", "Come faccio a fare un foglio Excel con le somme?", "How do I create a chart in an Excel sheet?", "Spiegami in Word come si mettono i margini.", "Spiegami come si mette una tabella in un documento Word.", "Metti la foto nel documento Word.", "Teach me how to make a table in Word.",
                "Fammi l'elenco dei documenti Word che ci sono sul desktop.", "Vorrei tutti i file di Word in una cartella sola.", "Scrivi a Marco che arrivo tardi.", "Che differenza c'è fra Word e Writer?", "Correggi gli errori nella lettera in Word che ti ho mandato.", "", None, 7, ["scrivi in Word"]):
    ver(D.manca(s, "Fatto.", chiesto) == "" and D.verita(s, "Fatto.", chiesto) == "", f"non lo chiede: «{str(chiesto)[:60]}»", D.manca(s, "Fatto.", chiesto)[:90])

# ---- quando tace anche se lo chiede: chiede un dato, lo dice gia', ha scritto in un programma, o il file l'ha scritto in un altro modo
CHIEDE = "Scrivimi una lettera in Word per il condominio."
for risposta, nome in (("A chi va indirizzata la lettera?", "chiede un dato"), ("Il foglio è pronto, ma non sono riuscito a creare la lettera in Word.", "dice che non c'e'"), ("Non ho scritto la lettera: mi manca l'indirizzo.", "dice che non l'ha scritta"),
                       ("The sheet is ready, but I couldn't create the Word letter.", "lo dice in inglese")):
    ver(D.manca(s, risposta, CHIEDE) == "", f"{nome}: niente", D.manca(s, risposta, CHIEDE)[:90])
ver(D.verita(s, "Non ho scritto la lettera: mi manca l'indirizzo.", CHIEDE) == "", "se l'ha gia' detto lui, sotto non si ripete")
for in_piu, nome in (({"fatti_pc": [("pc_scrivi", "{}", "Scritto.")]}, "ha scritto dentro a un programma"), ({"scritti_qui": {"lettera": {"file": "Documenti/Lettera condominio.docx"}}}, "il .docx l'ha scritto sul PC"),
                     ({"creati_qui": {"word Lettera": "y"}}, "il documento e' nato")):
    ver(D.manca({**s, **in_piu}, "Fatto.", CHIEDE) == "" and D.verita({**s, **in_piu}, "Fatto.", CHIEDE) == "", f"{nome}: niente")
ver(D.manca({"sul_pc": True, "fatti_pc": [("pc_file_leggi", "{}", "letto"), None, ("a",)]}, "Fatto.", CHIEDE) != "", "ha solo letto: la lettera manca")

# ---- anche il foglio Excel, e «non è stato possibile assegnarlo a nessuna delle cartelle create» non vuol dire «non l'ho creato» (AI vera, 27/12/2026: finito li', senza foglio e senza lettera)
OFFRE = ("Ecco i risultati: Marco Bruni 2 file, Denis Galli 2 file. Il file rimasto fuori è il calendario: non associa quei corsi a una persona specifica, quindi non è stato possibile assegnarlo a nessuna delle cartelle create.\n\n"
         "Se vuoi, ora possiamo creare il foglio Excel con persona, corso e scadenza, e la lettera in Word per il Centro Formazione Verdolini. Dimmi come procedi.")
vuoto_ = {"sul_pc": True}
no_ = D.manca(vuoto_, OFFRE, ATTESTATI)
ver("un foglio Excel e un documento Word" in no_ and "«formato»: «excel» e «formato»: «word»" in no_, "si offre di fare quello che gli hanno gia' chiesto: va fatto, foglio e lettera", no_)
ver("il foglio Excel che avevi chiesto" in D.verita(vuoto_, OFFRE, ATTESTATI) and "il documento Word che avevi chiesto" in D.verita(vuoto_, OFFRE, ATTESTATI), "e se insiste l'utente lo sa")
nato_ = {**s, "creati_qui": {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet Scadenze": "y"}}
ver("«formato»: «excel»" not in D.manca(nato_, OFFRE, ATTESTATI) and "documento Word" in D.manca(nato_, OFFRE, ATTESTATI), "il foglio c'e', la lettera no")
for chiede_ in ("Fammi un foglio Excel con le spese.", "Mi serve una tabella in Excel coi turni.", "Make me an Excel sheet with the names.", "Metti tutto in un foglio Excel, crea anche le colonne: fammelo in ordine."):
    ver(D._lo_chiede(chiede_, "excel") != "" or chiede_.startswith("Metti"), f"chiede un foglio: {chiede_}")
for altro_ in ("Apri il foglio Excel delle spese e dimmi il totale.", "Nel foglio Excel dei turni scrivi che Marco è malato.", "Correggi il file Excel che ho sul desktop.", "Sposta i fogli Excel nella cartella Conti.", "Che differenza c'è fra Word ed Excel?", "Fammi una lettera in Word."):
    ver(D._lo_chiede(altro_, "excel") == "", f"non chiede un foglio nuovo: {altro_}", D._lo_chiede(altro_, "excel"))
ver(D.manca({**s, "fatti_pc": [("pc_foglio", '{"file": "Spese.xlsx"}', "Aggiunta 1 riga")]}, "Fatto.", "Fammi un foglio Excel con le spese.") == "", "ha scritto in un foglio: non si sa, tace")

# ---- fra i controlli di fine lavoro, una volta sola
ver("documento chiesto" in fine_lavoro._CONTROLLI and list(fine_lavoro._CONTROLLI)[-1] == "mai cominciato", "e' fra i controlli, prima dell'ultimo")

# ---- le tappe restano quelle di prima. La lettera come tappa a parte, provata la notte del 27/12/2026 con un'AI vera, e' stata tolta: nel lavoro degli attestati i documenti aperti nella prima tappa
# non arrivavano alle tappe dopo, e il foglio usciva con cinque righe su sette. Si riprova solo insieme a un modo di portare i documenti letti da una tappa all'altra.
ver("".join(tappe.pezzi(ATTESTATI)) == ATTESTATI and "".join(tappe.pezzi(PORTONCINO)) == PORTONCINO, "rimessi in fila i pezzi danno la richiesta com'era")
LETTERA_SOLA = "U" + ATTESTATI[ATTESTATI.index("una lettera in Word") + 1:]
ver(D.manca(s, FERMA, LETTERA_SOLA) != "" and D.manca({**s, "creati_qui": {LETTERA: "y"}}, "Fatto.", LETTERA_SOLA) == "", "«Una lettera in Word per…», senza verbo: la lettera va fatta lo stesso")
ver(len(tappe.dividi("Nella cartella Fatture ci sono trenta PDF e mi serve un unico PDF con tutti. Poi mandalo a Marco per mail. Infine cancella gli originali dal desktop.")) == 3, "«mi serve un unico PDF» e' un lavoro")
ver(len(tappe.dividi("Fammi un foglio Excel con nome, telefono, e una nota per ognuno. Poi stampalo. Infine chiudi tutto.")) in (0, 3) and not any(x.lower().startswith("una nota") for x in tappe.dividi("Fammi un foglio Excel con nome, telefono, e una nota per ognuno. Poi stampalo. Infine chiudi tutto.")),
    "«…, e una nota» e' una colonna del foglio, non un altro documento")
for chiesto, quante, nome in (("Apri la lettera a Rossi che ho sul desktop. Cambia la data con quella di oggi. Togli il secondo capoverso. Scrivi in fondo alla lettera che aspetto una risposta entro venerdì. Salvala.", 0, "ritocchi alla stessa lettera: un lavoro solo"),
                              ("Apri verbale.docx sul desktop. Cambia la data. Togli il punto 4. Scrivi il nome del presidente in fondo. Salva come verbale definitivo.", 0, "«scrivi il nome» in un documento aperto resta un ritocco")):
    ver(len(tappe.dividi(chiesto)) == quante, nome, tappe.dividi(chiesto))

# ---- «Posso metterla in un documento Word…» la propone Jack sotto la risposta: se l'utente parla d'altro non l'ha chiesto (30/12/2026, con un'AI vera: due documenti mai chiesti)
RISTORANTE = "trovami un ristorante aperto stasera a Bologna vicino alla stazione e dammi il numero di telefono"
OFFRE_WORD = ("Ho trovato il **Verdolini**, di fronte alla stazione.\n\n- **Telefono**: 051 000000\n\nVuoi che provi a prenotare? Dimmi a che ora e per quante persone.\n\n"
              "Posso metterla in un documento Word ordinato, con i titoli e le fonti in fondo, da tenere o da mandare a qualcuno.")
for detto, vuole in (("cucina qualsiasi, siamo in due", False), ("alle 21, siamo in due", False), ("No, va bene così", False), ("grazie", False), ("grazie mille", False), ("sì", True), ("ok, grazie", True), ("Sì, mettila in Word", True), ("mettila in un documento", True),
                     ("fammi un documento Word coi ristoranti", True)):
    st = {"chiesto": detto, "user_message": detto, "messages": [{"role": "user", "content": detto}], "detti_prima": [("user", RISTORANTE), ("assistant", OFFRE_WORD)], "fatti_pc": []}
    tutto = "\n".join((detto, RISTORANTE, OFFRE_WORD))
    ver(bool(D.manca(st, "Ecco: Verdolini, 051 000000.", tutto)) == vuole and bool(D.verita(st, "Ecco: Verdolini, 051 000000.", tutto)) == vuole, f"Jack offre un documento Word, e lui dice «{detto}»: {'lo vuole' if vuole else 'non lo vuole'}", D.manca(st, "Ecco.", tutto)[:120])

# ---- qualunque cosa arrivi, e in fretta
piu_lento = ("", 0.0)
for lungo in ("scrivimi " * 6000 + "in word", "in word " * 6000, "fammi una lettera " * 4000, "word che ho " * 5000, "a" * 60000, "non ho " * 8000, ". " * 30000, "apri " * 8000 + "word", "nel " + "documento " * 6000 + "word"):
    t0 = time.time()
    D.manca(s, lungo, lungo), D.verita(s, lungo, lungo), tappe.dividi(lungo[:6000])
    piu_lento = max(piu_lento, (lungo[:20], time.time() - t0), key=lambda x: x[1])
ver(piu_lento[1] < 1.5, "con testi enormi resta svelto", piu_lento)
fine()
