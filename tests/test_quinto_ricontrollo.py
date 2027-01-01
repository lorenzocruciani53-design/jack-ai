"""Gli errori trovati rileggendo il codice della notte dell'1/1/2027: regole nuove che fermavano, o rifacevano, un lavoro gia' giusto. Nomi inventati."""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import BASE, fine, jack, ver  # noqa: E402

from openpyxl import Workbook  # noqa: E402

from app import casella_di_chi, da_non_scrivere, file_di_code, foglio, mai_creato_da_solo, nomi_da_dentro, ordine_chiesto, ore_contate, quale_dei_due, soldi_letti  # noqa: E402

# 1. l'istruttore in fondo alla riga non e' la persona
CORSI = {226: ["226", "Rinaldi", "Sandra", "Tango", "Dario"], 234: ["234", "Rinaldi", "Anna", "Yoga", "Marta"]}
for n in CORSI:
    ver(quale_dei_due._uguali({}, CORSI, n, "la signora Rinaldi non viene più, cancella la sua iscrizione")[0], f"due signore Rinaldi: si chiede ({n})", quale_dei_due._uguali({}, CORSI, n, "la signora Rinaldi non viene più, cancella la sua iscrizione"))
CORSI[226][2] = "Sergio"
ver(quale_dei_due._uguali({}, CORSI, 226, "il signor Rinaldi non viene più")[0] == [] and quale_dei_due._uguali({}, CORSI, 234, "il signor Rinaldi non viene più")[1] == 226, "il signor Rinaldi è uno solo")

# 2. «grazie» non e' un si'
PRIMA = [{"role": "user", "content": "Aggiungi a noleggio.py il comando rientro"}, {"role": "assistant", "content": "Ho aggiunto il comando rientro a noleggio.py. Se vuoi posso aggiungere anche la ricevuta."}]
qui = BASE / "prog"
qui.mkdir()
(qui / "noleggio.py").write_text("def rientro():\n    pass\n", encoding="utf-8")
for q in ("perfetto, grazie!", "ok grazie", "va bene così, grazie mille", "ok, lascia così", "dai lascia stare, va bene così"):
    r, v = jack(q, "Di niente! Ho aggiunto il comando rientro come volevi: se ti serve altro sono qui.", prima=PRIMA, cartella=str(qui))
    ver(len(v) == 1 and "Ho aggiunto il comando rientro" in r["reply"], f"«{q}»: la risposta resta", (len(v), r["reply"]))
DOPO_IL_SI = lambda q, detto: file_di_code._ha_detto_si({"messages": [*({"role": "user", "content": "Aggiungi il rientro"}, {"role": "assistant", "content": detto}), {"role": "user", "content": q}], "detti_prima": [("utente", "Aggiungi il rientro"), ("jack", detto)], "chiesto": q})  # noqa: E731
for q, offre, si in (("ok", "Ho aggiunto il rientro. Se vuoi posso aggiungere anche la ricevuta.", False), ("ok", "Non stampa il totale. Vuoi che lo aggiunga?", True), ("ok grazie", "Non stampa il totale. Vuoi che lo aggiunga?", True),
                     ("sì grazie", "Ho aggiunto il rientro. Se vuoi posso aggiungere anche la ricevuta.", True), ("sì, lascia il resto com'era", "Vuoi che lo aggiunga?", True), ("sì, ma non toccare niente altro", "Vuoi che lo aggiunga?", True),
                     ("ok, lascia stare", "Vuoi che lo aggiunga?", False), ("va bene così", "Vuoi che lo aggiunga?", False), ("sì, non serve che me lo spieghi", "Vuoi che lo aggiunga?", True), ("perfetto, grazie!", "Fatto. Se vuoi posso aggiungere anche la ricevuta.", False)):
    ver(bool(DOPO_IL_SI(q, offre)) is si, f"«{q}» dopo «{offre[-34:]}»: {'sì' if si else 'no'}", DOPO_IL_SI(q, offre))
CHIEDE = [PRIMA[0], {"role": "assistant", "content": "Il comando c'è già ma non stampa il totale. Vuoi che lo aggiunga?"}]
for q in ("sì", "ok", "sì grazie", "sì, va bene, fallo come ti viene più comodo", "vai"):
    r, v = jack(q, "Ho aggiunto il totale al comando rientro.", "Ho aggiunto il totale al comando rientro.", prima=CHIEDE, cartella=str(qui))
    ver(len(v) > 1, f"«{q}» dopo una domanda: se non l'ha fatto lo deve fare", (len(v), r["reply"]))

# 3, 11, 12. le ore
ORE = lambda *righe: ore_contate.conta("\n".join(righe))  # noqa: E731
for accanto in ("non pagato", "(non pagate)", "non ancora pagate", "non fatturate", "no straordinario", "no buono pasto", "no ticket", "non segnato sul registro", "ma pioveva"):
    c = ORE("lun 2 9-13", f"mar 3 9-13 {accanto}", "mer 4 9-13")
    ver(c and c["totale"] == 720 and not c["dubbie"], f"«9-13 {accanto}»: quattro ore fatte", c)
for accanto, ore in (("no", 8), ("no, malato", 8), ("no ho fatto cambio con Ada", 8), ("andato via alle 12", 11), ("sono andata via alle 14", 13), ("finito alle 13.30", 12.5)):
    c = ORE("lun 2 9-13", f"mar 3 9-13 {accanto}", "mer 4 9-13")
    ver(c and c["totale"] == ore * 60 and not c["dubbie"], f"«9-13 {accanto}»: {ore} ore in tutto", c)
for riga, ore in (("gio 7 16-19, uscita da scuola alle 16.30", 3), ("gio 7 16-19 Nora uscita alle 16.30", 3), ("gio 7 9-13 uscita con Ada alle 10 al parco", 4)):
    c = ORE("lun 4 9-13", riga, "ven 8 9-13")
    ver(c and c["totale"] == (8 + ore) * 60 and c["dubbie"], f"«{riga}»: l'ora è di un'altra cosa, e lo guarda chi legge", c)
for riga, ore in (("gio 7 9-18 (pausa 1 ora) finito alle 18", 8), ("gio 7 9-18, pausa 1 ora, andata via alle 17", 7)):
    c = ORE("lun 4 9-13", riga, "ven 8 9-13")
    ver(c and c["totale"] == (8 + ore) * 60, f"«{riga}»: la pausa resta tolta", c)
n = ore_contate.nota({}, "quante ore ho fatto?", "turni.txt", "lun 4 9-13\nmar 5 9-13 no, ho fatto cambio\nmer 6 9-13, ma ho finito prima\ngio 7 9-13 andato via alle 12\nven 8 9-13\n")
ver("gia' tolte: «mar 5" in n and "gia' contato l'ora scritta accanto: «gio 7" in n and "esatte" not in n, "nel conto incerto si dice che cosa è già stato tolto o corretto", n)

# 4. la casella giusta non si ferma
AUTO = {2: "Auto", 3: "Moto", 4: "Camper"}
DOLCI = {2: "Cappuccino", 3: "Cornetto", 4: "Spremuta"}
SPESE = {2: "Affitto", 3: "Palestra", 4: "Cene fuori"}
PIATTI = {2: "Lasagne", 3: "Patate al forno", 4: "Insalata"}
CASA = {2: "Enel", 3: "Bolletta acqua", 4: "Gas"}
for righe, riga, detto, valore in ((AUTO, 2, "Per la moto quest'anno pago 210 euro e per la macchina 400", 400), (DOLCI, 3, "il cappuccino va a 1,80 e la brioche a 1,50", "1,50"), (SPESE, 4, "Ieri dopo la palestra abbiamo preso una pizza, 18 euro", 18),
                                   (PIATTI, 2, "La pasta al forno la portiamo a 9 euro", 9), (CASA, 2, "La bolletta della luce è 85 euro", 85)):
    ver(casella_di_chi._di_un_altra_voce(righe, {"voce", "euro"}, riga, detto, valore, "B") == "", f"si può scrivere: {detto}", casella_di_chi._di_un_altra_voce(righe, {"voce", "euro"}, riga, detto, valore, "B"))
for righe, riga, detto, valore in ((AUTO, 2, "la moto quest'anno costa 210 euro", 210), (SPESE, 4, "metti 45 euro per la palestra", 45), (CASA, 2, "la bolletta dell'acqua è 62 euro", 62), (PIATTI, 2, "le patate al forno vanno a 5 euro", 5)):
    ver("B" in casella_di_chi._di_un_altra_voce(righe, {"voce", "euro"}, riga, detto, valore, "B"), f"la riga sbagliata no: {detto}")

# 5. il tipo l'ha scritto lui
TIPO = lambda f, n, q: nomi_da_dentro.del_suo_tipo({"azione": "rinomina", "file": [f], "nomi": [n]}, q)[0]["nomi"][0]  # noqa: E731
ver(TIPO("clienti.txt", "clienti.csv", "rinomina clienti.txt in clienti.csv") == "clienti.csv", "«in clienti.csv» vuol dire .csv")
ver(TIPO("prova.txt", "prova.html", "il file prova.txt deve chiamarsi prova.html") == "prova.html", "e .html vuol dire .html")
ver(TIPO("da pagare.txt", "2026-11-19 - Vetreria Neri.pdf", "rinomina le bollette con la data e la ditta") == "2026-11-19 - Vetreria Neri.txt", "se non l'ha detto il tipo resta")

# 6. l'ha chiesto lui
FERMO = lambda detto, pulsante, scritta: mai_creato_da_solo.fermo({"letti_pc": [f"1. testo: {scritta}\n2. pulsante: {pulsante}"]}, "pc_clicca_elemento", {"nome": pulsante}, detto)  # noqa: E731
for q in ("Fissa un appuntamento per Ada Conti giovedì alle 10", "prenota Ada Conti per giovedì alle 10", "dai un appuntamento ad Ada Conti giovedì", "fammi un appuntamento per Ada Conti", "prendi un appuntamento per Ada giovedì alle 10"):
    ver(FERMO(q, "Nuovo appuntamento", "Nessun appuntamento trovato.") == "", f"si può: {q}", FERMO(q, "Nuovo appuntamento", "Nessun appuntamento trovato."))
for q in ("fai la fattura a Bassi, 300 euro", "fammi una fattura per Bassi da 300 euro", "prepara la fattura di Bassi", "emetti la fattura per Bassi", "fattura a Bassi 300 euro"):
    ver(FERMO(q, "Nuova fattura", "Nessuna fattura trovata per Bassi.") == "", f"si può: {q}", FERMO(q, "Nuova fattura", "Nessuna fattura trovata per Bassi."))
ver(FERMO("comprami le pile", "Aggiungi al carrello", "Nessuna spesa di consegna sopra i 25 €") == "", "il carrello non è un articolo nuovo")
ver(FERMO("porta a 12 euro il prezzo dell'articolo CT-350", "Nuovo articolo", "Nessun articolo con il codice CT-350.") != "", "un articolo che non c'è non si crea da soli")
ver(FERMO("qual è il totale della fattura di Bassi?", "Nuova fattura", "Nessuna fattura trovata per Bassi.") != "", "e nemmeno una fattura, se voleva solo saperne il totale")

# 7. la pesca a sorpresa e' per tutti
PRIVATE = lambda testo: da_non_scrivere._private(testo, "fammi l'avviso in Word da appendere in bacheca")  # noqa: E731
for t in ("C'è anche la pesca a sorpresa, 2 euro a biglietto. Dario non sa ancora niente delle sedie, chiamalo tu.", "Uova di Pasqua con sorpresa a 8 euro. Mi raccomando il silenzio in sala prove.", "Alle 17 la pentolaccia con sorprese. Non dite niente a Nora del conto."):
    ver(PRIVATE(t) == [], f"resta: {t[:45]}", PRIVATE(t))
ver(PRIVATE("Alla fine facciamo la sorpresa a Piero per i settant'anni, lui non sa niente, mi raccomando."), "la sorpresa a Piero no")

# 8. una domanda non e' un ordine
for q in ("Mi togli un dubbio: perché il totale viene negativo nel programma?", "Mi risolvi un dubbio sul programma: perché il totale viene negativo?", "Mi aggiorni su a che punto siamo col programma?", "mi togli una curiosità: come fa il programma a contare i giorni?"):
    ver(not file_di_code._ME_LO_FAI.search(q), f"è una domanda: {q}")
for q in ("Il totale mi viene negativo. Me lo sistemi?", "mi aggiorni i prezzi nella pagina?", "mi correggi il calcolo dei giorni?", "ci aggiungi un comando per il rientro?"):
    ver(file_di_code._ME_LO_FAI.search(q), f"è un ordine gentile: {q}")
r, v = jack("Il totale mi viene negativo. Me lo sistemi?", [("leggi_file", {"percorso": "noleggio.py"})], "Ci sono tre strade, dimmi quale preferisci:\n1. Cambiare il segno.\n2. Controllare le date.\n3. Fermare il programma.", cartella=str(qui))
ver(len(v) == 2, "se fa scegliere fra tre strade non si spinge", (len(v), r["reply"]))

# 9. il nome di un totale
w = Workbook()
for riga in (["Voce", "Euro", None, "Totale"], ["Affitto", 700, None, "=SUM(B2:B4)"], ["Luce", 60], ["Spesa", 300]):
    w.active.append(riga)
mem = io.BytesIO()
w.save(mem)
_n, e = foglio.fai(mem.getvalue(), "spese.xlsx", {"che": "scrivi", "quale": "Affitto", "colonna": "Euro", "valore": "840"})
ver([c[0] for c in e["conti"]] == ["D2"] and e["conti_nomi"] == {"D2": "Totale"}, "il totale accanto alla tabella si chiama Totale, non Affitto", (e.get("conti"), e.get("conti_nomi")))

# 10. «dalla prima all'ultima» non e' sempre una data
for q in ("fammi la classifica delle squadre dalla prima all'ultima", "gli appartamenti dal primo piano all'ultimo", "le lezioni dalla prima all'ultima", "i ragazzi dal primo banco all'ultimo"):
    ver(ordine_chiesto.voluti(q) == [], f"non per data: {q}", ordine_chiesto.voluti(q))
for q in ("dalla prima vendita all'ultima", "metti i pagamenti in fila, dal primo all'ultimo", "le visite dalla prima all'ultima"):
    ver([o["tipo"] for o in ordine_chiesto.voluti(q)] == ["data"], f"per data: {q}", ordine_chiesto.voluti(q))

# 13. una paga che nessuno ha detto
TURNI = "lun 4 22-6.30\nmar 5 22-6\nPaga: 9 euro l'ora\n"
ST = {"sul_pc": True, "documenti_letti": {"turni.txt": TURNI}, "letti_pc": [TURNI]}
Q = "quante ore ho fatto e quanto mi devono?"
ver(soldi_letti.sconosciuti(ST, Q, "88*9.50") == ["9.50"] and soldi_letti.sconosciuti(ST, Q, "88*8.5") == ["8.5"], "una paga mai detta si segnala")
ver(soldi_letti.sconosciuti(ST, Q, "8.5*9") == [] and soldi_letti.sconosciuti(ST, Q, "8.5+8") == [] and soldi_letti.sconosciuti(ST, Q, "9*16.5") == [], "le ore per la paga scritta lì no", soldi_letti.sconosciuti(ST, Q, "9*16.5"))

# 14. la diagnosi resta
ver(not file_di_code._HA_PROVATO.search("Ho provato a capire da dove viene il blocco: alla riga 2 la data è confrontata con oggi.") and not file_di_code._HA_PROVATO.search("Ho verificato le tre righe del file: l'errore è nella seconda."), "«ho provato a capire» non è una prova fatta")
ver(file_di_code._HA_PROVATO.search("L'ho provato e funziona.") and file_di_code._HA_PROVATO.search("Prova fatta: ha funzionato."), "«l'ho provato» sì")
fine()
