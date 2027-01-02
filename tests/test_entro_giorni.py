"""«Entro che giorno li devo avvisare?»: cinque giorni dal 29 dicembre è il 3 gennaio, e Jack diceva il 4 (1/1/2027)."""
import datetime
import time

from casa_finta import DOC, fine, jack, pulita, ver

from app import entro_giorni as E

D = datetime.date
OGGI = D(2027, 1, 1)
CHIEDE = "senti martedì ventinove dicembre mi si è rotto un tubo dentro al muro, io ho l'assicurazione della casa, il foglio è polizza.txt nei documenti. Mi dici entro che giorno li devo avvisare e come si fa"
POLIZZA = "POLIZZA CASA\nBisogna avvisarci entro 5 giorni da quando è successo.\nIl giorno in cui è successo non si conta. Si contano anche sabati, domeniche e feste.\nSi avvisa per iscritto, con una mail a danni@posta.test.\nPer informazioni: 333 5550718, dal lunedì al venerdì."
s = {}
n = E.nota(s, CHIEDE, {"Documenti/polizza.txt": POLIZZA}, OGGI)
ver("domenica 3 gennaio 2027" in n and "martedì 29 dicembre 2026" in n and "fra 2 giorni" in n and n.count("\n- ") == 1, "29 dicembre piu' cinque: domenica 3 gennaio", n)
ver("domenica 3 gennaio" in E.manca(s, "Devi avvisarli **entro lunedì 4 gennaio 2027** (5 giorni).") and not E.manca(s, "Devi avvisarli entro lunedì 4 gennaio 2027"), "il 4 si corregge, una volta sola")
for giusta in ("Avvisali entro domenica 3 gennaio 2027.", "Hai tempo fino al 3 gennaio.", "Avvisali entro il 3/1/2027", "La polizza vale fino al 28 febbraio 2027", "Il conto è del 4 gennaio", "", None):
    ver(E.manca({"entro_contati": s["entro_contati"]}, giusta) == "", f"va bene: {str(giusta)[:45]}", E.manca({"entro_contati": s["entro_contati"]}, giusta))

# ---- le altre regole
for chiesto, testo, fine_ in (("La fattura è arrivata il 3 dicembre 2026, entro quando la pago?", "Pagamento entro 30 giorni dal ricevimento della fattura", D(2027, 1, 2)), ("Il pacco è arrivato ieri, fino a quando posso renderlo?", "Hai quattordici giorni di tempo dalla consegna per restituire il prodotto", D(2027, 1, 14)),
                              ("Ho ricevuto la lettera il 23/12/2026, per quando devo rispondere?", "La risposta va data entro 5 giorni lavorativi dal ricevimento", D(2026, 12, 31)), ("Sono caduto sabato 26 dicembre, entro quando mando il certificato?", "Il certificato va inviato entro e non oltre tre giorni dall'infortunio", D(2026, 12, 29)),
                              ("la multa è del 30 novembre 2026, quanto tempo ho per il ricorso?", "Il ricorso si presenta entro due mesi dalla notifica", D(2027, 1, 30)), ("disdetta mandata il 31 dicembre 2026, quando scade?", "Il contratto cessa dopo 2 mesi dalla disdetta", D(2027, 2, 28)),
                              ("l'ho comprato oggi pomeriggio, entro quando lo cambio?", "Cambi entro due settimane dall'acquisto", D(2027, 1, 15))):
    s = {}
    n = E.nota(s, chiesto, {"a.txt": testo}, OGGI)
    ver(s.get("entro_contati") and s["entro_contati"][0]["fine"] == fine_, f"{testo[:55]} -> {fine_:%d/%m/%Y}", (n, s))
for chiesto, testo in (("Mi riassumi la polizza? Il tubo si è rotto il 29 dicembre", POLIZZA), ("Entro quando li devo avvisare?", POLIZZA), (CHIEDE, "La polizza vale 12 mesi.\nAperti 5 giorni su 7."), (CHIEDE, "Arrivo in 24 ore"), ("", ""), (None, None)):
    ver(E.nota({}, chiesto, {"a": testo}, OGGI) == "", f"niente da contare: {str(chiesto)[:40]}", E.nota({}, chiesto, {"a": testo}, OGGI))

# ---- tutto insieme
pulita()
(DOC / "polizza.txt").write_text(POLIZZA, encoding="utf-8")
oggi = datetime.date.today()
quando = oggi - datetime.timedelta(3)
chiede = CHIEDE.replace("martedì ventinove dicembre", f"il {quando.day} {E._MESI[quando.month - 1]}")
giusto_, sbagliato = (E._bella(quando + datetime.timedelta(k)) for k in (5, 6))
r, volte = jack(chiede, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/polizza.txt"]})], f"Devi avvisarli entro {sbagliato}, per iscritto, con una mail a danni@posta.test.", f"Devi avvisarli entro {giusto_}, per iscritto, con una mail a danni@posta.test.", "Devi avvisarli.")
ver(giusto_ in r["reply"] and sbagliato not in r["reply"], "la data sbagliata torna indietro, e arriva quella giusta", r["reply"][:300])
# ---- una risposta giusta non torna mai indietro (1/1/2027): «entro 3 giorni in caso di furto ed entro 5 negli altri casi», e per il tubo rotto il 5 tornava indietro col 3
TUBO, FURTO = "Il 29 dicembre mi si è rotto un tubo, entro quando devo avvisare l'assicurazione?", "Il sinistro va denunciato entro 3 giorni dal fatto in caso di furto ed entro 5 {}in tutti gli altri casi."
FATTURA, VERBALE, DISDETTA = "La fattura è del 30 dicembre 2026, entro quando la devo pagare?", "Ho ricevuto il verbale il 30 novembre, entro quando pago?", "Il contratto scade il 30 giugno 2027, entro quando devo mandare la disdetta?"
for nome, chiesto, testo, *giuste in (
        ("furto 3, il resto 5", TUBO, FURTO.format("giorni dal fatto "), "Hai tempo fino a domenica 3 gennaio 2027.", "Se fosse un furto, entro il 1 gennaio 2027.", "Se è un furto entro il 1 gennaio, altrimenti entro il 3 gennaio."),
        ("il secondo senza «giorni»", TUBO, FURTO.format(""), "Hai tempo fino a domenica 3 gennaio 2027."),
        ("senza «dal fatto»", TUBO, "Denuncia entro 3 giorni in caso di furto ed entro 5 negli altri casi.", "Devi avvisarli entro il 3 gennaio 2027.", "Entro venerdì 1 gennaio, se è un furto."),
        ("per i furti, per gli altri", TUBO, "Per i furti l'avviso va dato entro 3 giorni dal fatto, per gli altri danni 5 giorni.", "Devi avvisarli entro il 3 gennaio 2027."),
        ("su due righe", TUBO, "Furto: avvisare entro 3 giorni dal fatto.\nPer ogni altro danno il termine è di cinque (5) giorni.", "Devi avvisarli entro il 3 gennaio 2027."),
        ("in ore", TUBO, "Furto: avvisare entro 24 ore dal fatto.\nAltri danni: entro 3 giorni dal fatto.", "Per un furto sarebbe entro il 30 dicembre.", "Avvisali entro il 1 gennaio 2027."),
        ("fine mese", FATTURA, "Pagamento entro 30 giorni dalla data fattura fine mese", "Va pagata entro il 31 gennaio 2027.", "Va pagata entro domenica 31/01/2027."),
        ("fine mese, con la virgola", FATTURA, "Condizioni: pagamento entro 30 gg. dalla data fattura, fine mese.", "Va pagata entro il 31 gennaio 2027."),
        ("novanta giorni prima", DISDETTA, "La disdetta va mandata entro 90 giorni prima della scadenza, con raccomandata.", "Mandala entro il 1 aprile 2027.", "Mandala entro il 31 marzo 2027, così sei tranquillo."),
        ("tre mesi prima", DISDETTA, "La disdetta va data almeno tre mesi prima della scadenza.", "Mandala entro il 30 marzo 2027.", "Mandala entro il 31 marzo 2027."),
        ("sessanta giorni dalla scadenza, che deve venire", DISDETTA, "La disdetta va data entro 60 giorni dalla scadenza del contratto.", "Mandala entro il 1 maggio 2027.", "Hai tempo fino al 29 agosto 2027."),
        ("il consiglio", TUBO, POLIZZA, "Devi avvisarli entro domenica 3 gennaio. Ti conviene farlo entro sabato 2 gennaio, perché domenica l'ufficio è chiuso.", "Hai 5 giorni: ti conviene scrivere entro sabato 2 gennaio, per non rischiare.", "L'ultimo giorno è il 3 gennaio, ma scrivi entro oggi, 1 gennaio."),
        ("un'altra scadenza vera", TUBO, POLIZZA + "\nLe fatture dell'idraulico vanno mandate entro il 5 gennaio 2027.", "Avvisali entro il 3 gennaio e manda le fatture entro il 5 gennaio 2027.", "Le fatture dell'idraulico vanno mandate entro il 5 gennaio 2027.", "Hai tempo fino al 3 gennaio; l'offerta del tecnico invece scade il 4 gennaio 2027."),
        ("Capodanno compreso", TUBO, "Avvisateci entro 5 giorni dal fatto.\nIl perito è a disposizione tutti i giorni, compreso il giorno di Capodanno.", "Avvisali entro domenica 3 gennaio 2027."),
        ("la domenica slitta", TUBO, "Avvisateci entro 5 giorni dal fatto.", "Il quinto giorno è domenica, che è festivo: il termine slitta al primo giorno lavorativo, quindi hai tempo fino a lunedì 4 gennaio."),
        ("se n'è accorto dopo", "Il tubo si è rotto il 29 dicembre ma io me ne sono accorto il giorno dopo: entro quando li avviso?", "Avvisateci entro 5 giorni da quando ve ne accorgete.", "Avvisali entro il 4 gennaio 2027."),
        ("la multa", VERBALE, "Il pagamento è ridotto del 30% se effettuato entro 5 giorni dalla notifica, intero entro 60 giorni dalla notifica.", "Per intero entro il 29 gennaio 2027.", "Con lo sconto andava pagata entro il 5 dicembre 2026."),
        ("il ricorso", "La multa mi è arrivata il 10 dicembre 2026, entro quando faccio ricorso?", "Ricorso al Giudice di Pace entro 30 giorni dalla notifica, al Prefetto entro 60.", "Al Giudice di Pace entro il 9 gennaio 2027, al Prefetto entro l'8 febbraio 2027.", "Al Prefetto hai tempo fino all'8 febbraio 2027."),
        ("il recesso", "Ho firmato il 29 dicembre, entro quando posso recedere?", "Il cliente può recedere entro quattordici (14) giorni dalla firma, e la merce va resa entro altri 14 giorni.", "Puoi recedere entro il 12 gennaio 2027."),
        ("la garanzia", "L'ho comprata il 3 gennaio 2026 e si è rotta oggi pomeriggio: entro quando scrivo?", "La garanzia dura 24 mesi dall'acquisto.\nIl difetto va segnalato entro 2 mesi da quando si scopre.", "Hai tempo fino al 1 marzo 2027; la garanzia scade il 3 gennaio 2028."),
        ("la bolletta", "La bolletta è arrivata il 28 dicembre, entro quando la pago?", "Scadenza: 7 gennaio 2027.\nReclami entro 10 giorni dal ricevimento della bolletta, 40 per i conguagli.", "Pagala entro il 7 gennaio 2027.", "Per i conguagli puoi reclamare entro il 6 febbraio 2027."),
        ("la palestra", "Mi sono iscritto il 20 dicembre e l'ho pagata 10.5 euro: entro quando disdico?", "Recesso entro 14 giorni dall'iscrizione. L'abbonamento scade il 31 dicembre 2027.", "Puoi disdire entro domenica 3 gennaio 2027.", "L'abbonamento scade il 31 dicembre 2027.")):
    s = {}
    n = E.nota(s, chiesto, {"Documenti/a.txt": testo}, OGGI)
    for giusta in giuste:
        detto = E.manca({**s, "documenti_letti": {"Documenti/a.txt": testo}}, giusta)
        ver(detto == "", f"resta com'e' ({nome}): {giusta[:60]}", (detto, n))

# ---- i conti, e quelle sbagliate che tornano ancora indietro
for nome, chiesto, testo, contate, sbagliata, giusto in (
        ("tutti e due", TUBO, FURTO.format("giorni dal fatto "), [D(2027, 1, 1), D(2027, 1, 3)], "Hai tempo fino a lunedì 4 gennaio 2027.", "domenica 3 gennaio"),
        ("tutti e due, il secondo senza «giorni»", TUBO, FURTO.format(""), [D(2027, 1, 1), D(2027, 1, 3)], "Hai tempo fino a lunedì 4 gennaio 2027.", "venerdì 1 gennaio"),
        ("fine mese", FATTURA, "Pagamento entro 30 giorni dalla data fattura fine mese", [D(2027, 1, 31)], "Va pagata entro il 29 gennaio 2027.", "domenica 31 gennaio"),
        ("all'indietro", DISDETTA, "La disdetta va mandata entro 90 giorni prima della scadenza.", [D(2027, 4, 1)], "Mandala entro il 2 aprile 2027.", "giovedì 1 aprile"),
        ("almeno tre mesi prima", DISDETTA, "La disdetta va data almeno tre mesi prima della scadenza.", [D(2027, 3, 30)], "Mandala entro il 1 aprile 2027.", "martedì 30 marzo"),
        ("i commi non sono giorni", TUBO, "Avvisateci entro 5 giorni dal fatto (articolo 7, commi 2, 3 e 4), 24 ore su 24.", [D(2027, 1, 3)], "Avvisali entro il 5 gennaio 2027.", "domenica 3 gennaio"),
        ("quattordici (14)", "Ho firmato il 29 dicembre, entro quando posso recedere?", "Il cliente può recedere entro quattordici (14) giorni dalla firma.", [D(2027, 1, 12)], "Puoi recedere entro il 13 gennaio 2027.", "martedì 12 gennaio"),
        ("il consiglio dopo la scadenza", TUBO, POLIZZA, [D(2027, 1, 3)], "Ti conviene avvisarli entro il 4 gennaio 2027.", "domenica 3 gennaio"),
        ("il giorno stesso conta", TUBO, "Avvisateci entro 5 giorni dal fatto, compreso il giorno del fatto.", [D(2027, 1, 2)], "Avvisali entro il 3 gennaio 2027.", "sabato 2 gennaio")):
    s = {}
    n = E.nota(s, chiesto, {"Documenti/a.txt": testo}, OGGI)
    ver(sorted(c["fine"] for c in s.get("entro_contati", [])) == contate and all(E._bella(d) in n for d in contate), f"i giorni contati: {nome}", (n, s))
    ver(giusto in E.manca(s, sbagliata), f"torna indietro: {sbagliata[:50]}", E.manca(s, sbagliata))
for chiesto, testo in ((DISDETTA, "La disdetta va data entro 60 giorni dalla scadenza del contratto."), (FATTURA, "Pagamento entro 30 giorni dalla data fattura fine mese + 10 giorni"), (TUBO, "La polizza dura 12 mesi.\nL'ufficio è aperto 5 giorni su 7.")):
    ver(E.nota({}, chiesto, {"a": testo}, OGGI) == "", f"non si sa contare, e non si dice: {testo[:50]}", E.nota({}, chiesto, {"a": testo}, OGGI))
ver("10 maggio" not in E.nota({}, "Il pacco è arrivato il 29/12 alle 8.10, l'ho pagato 10.5 euro: entro quando posso renderlo?", {"a": "Reso entro 14 giorni dalla consegna."}, OGGI), "un prezzo e un'ora non sono un giorno")
ver(E.date_dette("è arrivato il 29.12, l'ho pagato 10.5 euro alle 8.10", OGGI) == [D(2026, 12, 29)], "«il 29.12» e' un giorno", E.date_dette("è arrivato il 29.12, l'ho pagato 10.5 euro alle 8.10", OGGI))

# ---- tutto insieme, con due termini nella stessa frase: la risposta giusta arriva com'e'
pulita()
(DOC / "polizza.txt").write_text("POLIZZA CASA\n" + FURTO.format("giorni dal fatto ") + "\n", encoding="utf-8")
giusta = f"Hai tempo fino a {giusto_}: sono 5 giorni dal fatto, perché non è un furto."
r, volte = jack(chiede, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/polizza.txt"]})], giusta, "Hai tempo fino a ieri.")
ver(r["reply"].startswith(giusta) and len(volte) == 2, "la risposta giusta non torna indietro", (len(volte), r["reply"][:300]))

t0 = time.time()
for brutto in ("entro 5 giorni " * 20_000, "entro il termine di " * 20_000, "5 giorni da " * 30_000, "29 dicembre " * 20_000, "entro 5 " * 20_000, "entro 3 giorni, 5 per " * 9_000, "entro 5 giorni dal fatto\n" * 9_000, "compreso il giorno " * 9_000, "3 mesi prima " * 9_000):
    E.nota({}, CHIEDE, {"a": brutto}, OGGI)
    E.nota({}, CHIEDE + brutto, {"a": POLIZZA}, OGGI)
    E.manca({"entro_contati": [{"da": OGGI, "fine": OGGI, "quanti": 5, "che": "giorni", "frase": "x"}]}, brutto)
ver(time.time() - t0 < 4, "svelto", round(time.time() - t0, 2))
# ---- dette in un altro modo (2/1/2027)
for q_, si_ in (('fammi la lista delle scadenze dal contratto', 1), ('che scadenze ho con questa lettera?', 1), ('calcola le date entro cui devo rispondere', 1), ('mettimi in agenda i termini scritti nel bando', 1), ('quanti giorni mancano a Natale?', 0), ('spiegami i termini usati nel testo', 0), ("scrivi una lettera per la scadenza dell'abbonamento", 0)):
    ver(bool(E.chiede(q_)) is bool(si_), f"{'parte' if si_ else 'non e per lui'}: {q_}")
fine()
