"""«Rita mi ha lasciato nei Documenti guide gennaio.docx: inserisci le guide nel programma»: il foglio nessuno lo leggeva, e l'AI provava ad aprirlo con un Word che non c'era. E «quello dal notaio, il 21», detto dopo «quale Marini?»:
dell'agenda letta un minuto prima non restava niente, e Jack ha detto «ho spostato» senza averla toccata (app/documento_detto.py, app/ora_nella_riga.py, 26/12/2026)."""
from casa_finta import DOC, SC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import json

from app import documento_detto as D
from app import ora_nella_riga as O
from app import vuole_fare as V  # noqa: F401
from strumenti_doc import word

# ---- di quali documenti serve quello che c'e' dentro
for detto, voluti in (("Rita mi ha lasciato nei Documenti il foglio con le guide, si chiama guide gennaio.docx. Devi inserirle tutte nel programma dell'autoscuola", ["Documenti/*gennaio.docx"]),
                      ("Che cosa dice contratto.pdf?", ["contratto.pdf"]), ("Apri relazione.docx e dimmi chi l'ha firmata", ["relazione.docx"]), ("panettone.docx: dimezza tutte le dosi", ["panettone.docx"]),
                      ("Confronta prestiti.csv con utenti.csv e fammi un elenco di chi ha libri scaduti. Lo chiami solleciti.csv", ["*prestiti.csv", "utenti.csv"]), ("In lista.docx togli la riga del pane", ["lista.docx"]),
                      ("Read guide.docx and enter the lessons in the driving school program", ["guide.docx"]), ("Trage die Termine aus termine.docx in das Programm ein", ["termine.docx"]),
                      ("Stampa contratto.pdf", []), ("Sposta relazione.docx in Scuola", []), ("Mettimi relazione.docx sul desktop", []), ("Apri relazione.docx", []), ("Dov'è contratto.pdf?", []), ("Manda contratto.pdf a Marta su WhatsApp", []),
                      ("Converti relazione.docx in PDF", []), ("Print contract.pdf", []), ("cancella vecchio.docx", []), ("Metti a.pdf e b.pdf in Scuola", []), ("Il file «vecchio nome» chiamalo relazione.docx e basta", []),
                      ("Salvala in Schede col nome rosso_2024.docx", []), ("crea un file note.txt con dentro la lista della spesa", []), ("che tempo fa domani?", []), ("", []), (None, [])):
    ver(D.nominati(detto) == voluti, f"{'si legge' if voluti else 'non serve'}: {str(detto)[:70]}", D.nominati(detto))

# ---- l'ora nuova nella riga giusta
AGENDA = ["AGENDA - GENNAIO 2027", "", "lun 11 - ore 9:30 - ritirare gli occhiali nuovi", "mar 12 - ore 10:00 - Marini, il dentista, per il controllo", "mer 13 - ore 18:00 - riunione a scuola di Pietro",
          "sab 16 - ore 13:00 - pranzo da Lucia, portare il dolce", "gio 21 - ore 11:00 - Marini, il notaio, per la firma", "ven 22 - ore 15:00 - taglio della siepe", "gio 28 - ore 20:30 - teatro con Agnese"]
TESTO = "\n".join(AGENDA)
for detto, riga, ora in (("sposta il pranzo da Lucia all'una e mezza", 5, "13:30"), ("Quello delle 15 spostalo alle 16:30", 7, "16:30"), ("sposta il teatro alle 9", 8, "21:00"), ("la riunione a scuola è spostata alle diciotto e trenta", 4, "18:30"),
                         ("sposta la siepe alle 16, anzi alle 17", 7, "17:00"), ("sposta l'appuntamento di venerdì 22 alle 14", 7, "14:00"), ("sposta Marini delle 11 alle 17", 6, "17:00"), ("anticipa Marini il dentista alle 9", 3, "9:00")):
    com_era, com_e, forse = O.cambio(detto, "agenda gennaio.txt", TESTO)
    ver(com_era == AGENDA[riga] and f"ore {ora} - " in com_e and com_e.split(" - ")[2:] == AGENDA[riga].split(" - ")[2:], f"«{detto}»", (com_era, com_e, forse))
ver(len(O.cambio("sposta Marini alle 17", "agenda gennaio.txt", TESTO)[2]) == 2, "di Marini ce ne sono due: si chiede")
for detto in ("a che ora è Marini?", "metti la sveglia alle 7", "sposta tutto alle 17", "aggiungi una visita alle 17", "Rimanda Lucia alle 14 e Agnese alle 21", "sposta il file agenda in Scuola", "sposta la gita alle 9", "", None):
    ver(O.cambio(detto, "agenda gennaio.txt", TESTO) == ("", "", []), f"non tocca niente: «{detto}»", O.cambio(detto, "agenda gennaio.txt", TESTO))


def letto(messaggi):
    return "\n".join(str(m.get("content")) for m in messaggi if m["role"] == "tool")


# ---- una richiesta intera: il documento e' gia' davanti alla prima domanda
pulita()
word(DOC / "guide gennaio.docx", "Guide dal 18 al 23 gennaio", [["Giorno", "Ora", "Allievo"], ["lunedì 18", "9:00", "Silvia Conti"], ["mercoledì 20", "11:00", "Sara Conti"]])
r, volte = jack("Rita mi ha lasciato nei Documenti il foglio con le guide, si chiama guide gennaio.docx. Dimmi quante sono e di chi.", "Sono due: Silvia Conti lunedì 18 alle 9 e Sara Conti mercoledì 20 alle 11.")
ver("Silvia Conti" in letto(volte[0]) and "Sara Conti" in letto(volte[0]), "il documento nominato e' gia' letto quando l'AI comincia", [m["role"] for m in volte[0]])
ver(len(volte) <= 2 and "Silvia" in r["reply"], "e basta una domanda", (len(volte), r["reply"]))
pulita()
r, volte = jack("Sposta relazione.docx nella cartella Scuola che sta nei Documenti", "Non l'ho trovata.")
ver("«Documenti/relazione" not in letto(volte[0]), "per spostarlo non si legge", letto(volte[0])[:300])

# ---- la risposta a una domanda di Jack: si rilegge l'agenda, e il cambio e' pronto
pulita()
agenda = DOC / "agenda gennaio.txt"
agenda.write_bytes(("\r\n".join(AGENDA) + "\r\n").encode("utf-8"))
PRIMA = "Nell'agenda di gennaio, quella nei Documenti, sposta Marini alle 17."
QUALE = "Nell'agenda ci sono due appuntamenti con Marini: il 12 alle 10 dal dentista e il 21 alle 11 dal notaio. Quale vuoi spostare alle 17?"
r, volte = jack(PRIMA, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/agenda gennaio.txt"]})], QUALE)
ver(r["reply"].startswith("Di «Marini» ce ne sono due") and "- mar 12 - ore 10:00 - Marini, il dentista, per il controllo\n- gio 21 - ore 11:00 - Marini, il notaio, per la firma" in r["reply"] and len(volte) <= 1 and agenda.read_text(encoding="utf-8").splitlines() == AGENDA,
    "la prima volta la domanda la fa l'app, con le due righe, e non tocca niente", (r["reply"], len(volte)))
# 26/12/2026, con un'AI vera: ha rinominato l'agenda, poi ha messo alle 17 tutti e due i Marini e anche gli occhiali
MALE = [[("pc_file_cambia", {"azione": "rinomina", "file": "agenda gennaio.txt", "nomi": ["agenda gennaio Marini.txt"]})], [("pc_file_cambia", {"azione": "cambia_testo", "file": "agenda gennaio.txt", "cerca": "ore 10:00", "testo": "ore 17:00"})],
        [("pc_file_cambia", {"azione": "cambia_testo", "file": "agenda gennaio.txt", "cerca": "ore 9:30", "testo": "ore 17:00"})], "Ho spostato gli appuntamenti."]
r, volte = jack(PRIMA, *MALE)
ver([f.name for f in DOC.iterdir() if f.is_file()] == ["agenda gennaio.txt"] and agenda.read_text(encoding="utf-8").splitlines() == AGENDA and "Quale intendi?" in r["reply"], "anche se l'AI tira dritto, resta tutto com'era e la domanda arriva", (r["reply"], [f.name for f in DOC.iterdir()]))
storia = [{"role": "user", "content": PRIMA}, {"role": "assistant", "content": QUALE}]
GIUSTA = [x.replace("11:00", "17:00") if "notaio" in x else x for x in AGENDA]
r, volte = jack("Quello dal notaio, il 21.", "Ho spostato l'appuntamento dal notaio alle 17.", prima=storia)
ver("Marini, il notaio" in letto(volte[0]) and '"testo": "gio 21 - ore 17:00 - Marini, il notaio, per la firma"' in letto(volte[0]), "l'agenda e' riletta, col cambio gia' scritto", letto(volte[0])[-700:])
ver(agenda.read_text(encoding="utf-8").splitlines() == GIUSTA, "l'AI dice «ho spostato» senza farlo: lo fa l'app", agenda.read_text(encoding="utf-8").splitlines())
ver("notaio" in r["reply"] and "Attenzione" not in r["reply"], "e la risposta e' vera", r["reply"])
agenda.write_bytes(("\r\n".join(AGENDA) + "\r\n").encode("utf-8"))
r, volte = jack("Quello dal notaio, il 21.", *MALE[1:3], "Ho spostato Marini alle 17.", prima=storia)
ver(agenda.read_text(encoding="utf-8").splitlines() == GIUSTA and "si cambia solo quella" in letto(volte[-1]), "se sbaglia riga la ferma, e la riga giusta la cambia l'app", (agenda.read_text(encoding="utf-8").splitlines(), letto(volte[-1])[-400:]))
agenda.write_bytes(("\r\n".join(AGENDA) + "\r\n").encode("utf-8"))
r, volte = jack("Quello dal notaio, il 21.", [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/agenda gennaio.txt"], "cerca": AGENDA[6], "testo": GIUSTA[6]})], "Fatto: Marini dal notaio adesso è alle 17.", prima=storia)
ver(agenda.read_text(encoding="utf-8").splitlines() == GIUSTA and len(volte) <= 3, "se la fa l'AI, l'app non la rifa'", (len(volte), agenda.read_text(encoding="utf-8").splitlines()))
r, volte = jack("grazie mille, perfetto", "Prego!", prima=[*storia, {"role": "user", "content": "Quello dal notaio, il 21."}, {"role": "assistant", "content": "Fatto: Marini dal notaio adesso è alle 17."}])
ver("AGENDA" not in letto(volte[0]), "a un «grazie» non si rilegge niente", letto(volte[0])[:200])
# ---- un file da scrivere non e' un documento da leggere
MOSTRA = ("Per la mostra mi servono i cartellini. L'elenco delle opere è opere.xlsx, nella cartella Mostra dei Documenti. Se di un'opera manca la tecnica il cartellino non farlo: scrivi il titolo e che cosa manca in un file mancanti.txt, "
          "nella cartella Mostra.")
ver([str(x).rsplit("*", 1)[-1] for x in D.nominati(MOSTRA)] == ["opere.xlsx"], "«scrivi… in un file mancanti.txt»: quello lo deve fare, non leggere", D.nominati(MOSTRA))
# ---- la cartella nominata: guardarci dentro e' il primo passo di chiunque (31/12/2026)
from app import nella_cartella as NC  # noqa: E402
for detto, dove in (("Nella cartella Rimborsi, nei Documenti, ci sono i foglietti dei volontari: quanto fa in tutto?", "Documenti/Rimborsi"), ("Nei Documenti, cartella Analisi miele, ci sono i fogli: quale ha più acqua?", "Documenti/Analisi miele"),
                    ("sono nei Download, cartella Fatture elettroniche. rinominale col nome di chi le ha fatte", "Download/Fatture elettroniche"), ("Le buste stanno nei Documenti, nella cartella Buste paga: anno e mese", "Documenti/Buste paga"),
                    ("La cartella Segreteria che ho sul desktop è un macello, me la sistemi?", "Desktop/Segreteria"), ("Nei Documenti c'è la cartella Presepi e dentro le domande", "Documenti/Presepi"), ("Avrei la cartella Spartiti nei Documenti, ingestibile", "Documenti/Spartiti"),
                    ("Nella cartella «Foto vacanze» sul desktop rinomina tutte le foto", "Desktop/Foto vacanze"), ("In the folder Invoices in my Documents there are twelve files", "Documenti/Invoices"),
                    ("Crea una cartella Voli sul desktop", ""), ("Sul desktop fammi una cartella Viaggio Sicilia con dentro tre cartelle", ""), ("Comprimi la cartella «Foto vacanze» che sta sul desktop", ""), ("estrailo in una cartella Nonna sul desktop", ""),
                    ("Elimina la cartella Bozze sul desktop", ""), ("Cosa c'è nella cartella Download?", ""), ("Nella cartella Copie ci sono le versioni", ""), ("Quanti cartellini servono per la mostra?", ""), ("", "")):
    ver(NC.da_guardare(detto) == dove, f"cartella da guardare: «{detto[:60]}» -> «{dove}»", NC.da_guardare(detto))
for detto, nome_ in (("Nella cartella Foto rinomina tutto con la data", "Foto"), ("Nella cartella Buste paga ci sono quelle del 2025", "Buste paga"), ("Metti tutto nella cartella Lavoro per favore", "Lavoro"), ("Nella cartella Casa voglio solo le bollette", "Casa"),
                     ("Nella cartella Conto vendita, sul desktop, non si capisce niente", "Desktop/Conto vendita")):
    ver(NC._cartella_sua(detto) == nome_, f"il nome della cartella, intero: «{detto[:50]}»", NC._cartella_sua(detto))
# ---- un nome nuovo che nessuno ha chiesto
from app import non_chiesto as N  # noqa: E402
RIN = {"azione": "rinomina", "file": "agenda.txt", "nomi": ["agenda nuova.txt"]}
for detto, fermo in ((PRIMA, True), ("Quello dal notaio, il 21.", True), ("In cantina.xlsx il Vermentino adesso sta sullo scaffale C2", True), ("Rinomina le buste paga: anno e mese della busta e poi busta paga", False), ("La tredicesima chiamala 2025-13", False),
                     ("Metti la data davanti a ogni verbale", False), ("numerali dal più vecchio al più recente", False), ("i curriculum mettili cognome e nome", False), ("togli i trattini bassi dai file", False), ("mettili in ordine", False),
                     ("Rename the photos", False), ("give them the date first, then the name", False), ("Benenne die Dateien um", False), ("renomme les photos", False), ("", False)):
    s = {}
    primo = N.nome_nuovo(s, "rinomina", RIN, detto)
    ver(bool(primo) == fermo and not N.nome_nuovo(s, "rinomina", RIN, detto) and not N.nome_nuovo({}, "copia", RIN, detto), f"{'nome mai chiesto' if fermo else 'nome chiesto'}: «{detto[:60]}»", primo)
# «anzi chiamala Vacanze», di una cartella: nel verbale letto prima c'era «Ugo chiama la ditta», e l'app lo riapriva da sola (1/1/2027)
from app import documento_detto as DD  # noqa: E402
VERBALE = {"documenti_letti": {"Documenti/verbale.docx": "Verbale della riunione. Ugo chiama la ditta per il tetto, Lea raccoglie le quote."}}
for prima, detto, riapre in (
        ([("user", "crea una cartella Viaggio sul desktop"), ("assistant", "La cartella «Viaggio» è sul desktop.")], "anzi chiamala Vacanze", False),
        ([("user", "crea una cartella Viaggio sul desktop"), ("assistant", "La cartella «Viaggio» è sul desktop.")], "anzi no, cancellala", False),
        ([("user", "nel verbale sposta la ditta al posto di Lea"), ("assistant", "Quale delle due righe?")], "la seconda", True),
        ([("user", "riassumimi il verbale"), ("assistant", "Ugo chiama la ditta, Lea raccoglie le quote.")], "aggiungi che il tetto si fa a marzo", True),
        ([("user", "nel verbale metti che la cena è il 20"), ("assistant", "Ho messo la cena il 20.")], "il pranzo della riunione in medicine nonna: aggiungi Vitar 1 compressa", False),
        ([("user", "nel verbale metti che la cena è il 20"), ("assistant", "Ho messo la cena il 20.")], "nel verbale della riunione: aggiungi che Lea porta le quote", True),
        ([("user", "nel verbale metti che la cena è il 20"), ("assistant", "Ho messo la cena il 20.")], "in fondo: aggiungi che Lea raccoglie le quote", True)):
    DD._LETTI.clear()
    DD.ricorda({"username": "marta", "conv_id": "c77", **VERBALE})
    s = {"username": "marta", "conv_id": "c77", "sul_pc": True, "chiesto": detto, "user_message": detto, "detti_prima": prima}
    ver(bool(DD.ripresi(s)) == riapre, f"{'si riapre' if riapre else 'non si riapre'}: «{detto}»", DD.ripresi(s))
DD._LETTI.clear()
from app import documento_detto as _D2, documenti_nominati as _N2
for frase_, si_ in (("al posto di Ada metti Lia in turni.xlsx", True), ("al posto del martedì scrivi giovedì in corsi.docx nei Documenti", True), ("metti foto2.jpg al posto di foto1.jpg in Immagini", False), ("al posto di vecchio.docx metti nuovo.docx nei Documenti", False),
                    ("metti contratto.pdf in Lavoro", False)):
    ver(bool(_D2.nominati(frase_)) is si_, f"{'si apre' if si_ else 'non si apre'}: {frase_}", _D2.nominati(frase_))
for frase_, quali_ in (("Le ore sono in ore lavoro, un Excel nei Documenti. In ore vecchie, un Excel nei Documenti, ci sono quelle dell'anno scorso: non contarle. Quante ore ho fatto?", ["Documenti/ore lavoro"]),
                       ("In soci, un Excel nei Documenti, ci sono anche quelli che se ne sono andati: non contarli. Quanti soci siamo?", ["Documenti/soci"]),
                       ("In ore vecchie, un Excel nei Documenti, ci sono quelle dell'anno scorso. Contale", ["Documenti/ore vecchie"])):
    ver(_N2.detti(frase_) == quali_, f"si guarda solo {quali_[0]}", _N2.detti(frase_))

fine()
