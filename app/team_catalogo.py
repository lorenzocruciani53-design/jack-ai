"""Catalogo di Jack Team: i moduli e i settori, scritti come dati.

Un modulo e' una ricetta fatta di cinque pezzi comuni (vedi il progetto «Jack Team»):
- schede: archivi con i campi del mestiere (clienti, impianti, veicoli...). Ogni campo ha un tipo
  (testo, testo_lungo, numero, euro, data, scelta, telefono, email, foto, firma, spunta, rif) e puo' essere
  «riservato»: chi nel modulo ha il livello «usa» (per esempio un dipendente) non lo vede mai.
- documenti: i modelli che Jack compila (preventivo, rapportino...).
- scadenze: date che tornano, con il preavviso in giorni, da cui nascono promemoria e «Da fare oggi».
- procedure: liste di controllo da spuntare.
- istruzioni: come ragiona chi fa quel mestiere (vanno nelle istruzioni di Jack).
Piu' «esempi»: frasi da chiedere a Jack, per la pagina «Cosa posso chiedere».

Un settore e' un elenco di moduli gia' attivi. Preventivi e fatture e Clienti ci sono sempre.
Aggiungere un settore o un modulo = scrivere qui, senza toccare il motore (app/team_schede.py).

«dipendenti»: il livello di base dei dipendenti nel tipo Azienda (gestisce | usa | niente). Soci, titolare e
amministratori gestiscono sempre tutto; il titolare puo' cambiare il livello di una singola persona.
«speciale»: moduli con un motore loro (fatture, conti, codice) invece delle schede generiche.
"""
from __future__ import annotations

SEMPRE = ("fatture", "clienti")  # in ogni Team, qualunque sia il settore

# Pezzi di campo che tornano spesso
_NOME = {"id": "nome", "nome": "Nome", "tipo": "testo", "obbligatorio": True}
_NOTE = {"id": "note", "nome": "Note", "tipo": "testo_lungo"}
_CLIENTE = {"id": "cliente", "nome": "Cliente", "tipo": "rif", "a": "clienti.clienti"}
_FOTO = {"id": "foto", "nome": "Foto", "tipo": "foto"}
_DATA = {"id": "data", "nome": "Data", "tipo": "data"}
_CHI = {"id": "chi", "nome": "Chi se ne occupa", "tipo": "persona"}
_STATO_LAVORO = {"id": "stato", "nome": "Stato", "tipo": "scelta", "opzioni": ["Da fare", "In corso", "Fatto"]}

MODULI: dict[str, dict] = {
    # ---------------------------------------------------------------- base, in tutti i Team
    "fatture": {
        "nome": "Preventivi e fatture", "speciale": "fatture", "dipendenti": "niente",
        "descrizione": "Preventivi, fatture, incassi e solleciti, con PDF e file per la fattura elettronica.",
        "istruzioni": "Prima di fare un documento controlla cliente, righe, IVA e scadenza; chiedi solo quello che manca.",
        "esempi": ["Fai un preventivo a Rossi per 3 punti luce e 2 ore di manodopera",
                   "Chi mi deve ancora pagare?", "Quanto ho fatturato a novembre?"],
    },
    "clienti": {
        "nome": "Clienti", "dipendenti": "usa",
        "descrizione": "Scheda di ogni cliente con contatti, storico dei lavori e dei pagamenti.",
        "schede": {"clienti": {"nome": "Clienti", "titolo": "nome", "campi": [
            _NOME,
            {"id": "tipo", "nome": "Tipo", "tipo": "scelta", "opzioni": ["Privato", "Azienda", "Ente pubblico"]},
            {"id": "telefono", "nome": "Telefono", "tipo": "telefono"},
            {"id": "email", "nome": "Email", "tipo": "email"},
            {"id": "indirizzo", "nome": "Indirizzo", "tipo": "testo"},
            {"id": "cap", "nome": "CAP", "tipo": "testo"},
            {"id": "comune", "nome": "Comune", "tipo": "testo"},
            {"id": "provincia", "nome": "Provincia", "tipo": "testo"},
            {"id": "piva", "nome": "Partita IVA", "tipo": "testo"},
            {"id": "cf", "nome": "Codice fiscale", "tipo": "testo"},
            {"id": "sdi", "nome": "Codice destinatario o PEC", "tipo": "testo"},
            {"id": "condizioni", "nome": "Condizioni di pagamento", "tipo": "testo", "riservato": True},
            {"id": "affidabilita", "nome": "Note sui pagamenti", "tipo": "testo_lungo", "riservato": True},
            _NOTE]}},
        "esempi": ["Che numero ha Bianchi?", "Cosa abbiamo fatto da Rossi l'ultima volta?"],
    },
    "conti": {
        "nome": "Conti", "speciale": "conti", "dipendenti": "niente",
        "descrizione": "Costi, margini e soldi in arrivo, da fatture ed estratti conto.",
        "schede": {"movimenti": {"nome": "Movimenti", "titolo": "descrizione", "campi": [
            _DATA, {"id": "descrizione", "nome": "Descrizione", "tipo": "testo", "obbligatorio": True},
            {"id": "importo", "nome": "Importo", "tipo": "euro"},
            {"id": "verso", "nome": "Entrata o uscita", "tipo": "scelta", "opzioni": ["Entrata", "Uscita"]},
            {"id": "categoria", "nome": "Categoria", "tipo": "testo"}, _NOTE]},
            # riservati: un dipendente a cui il titolare apre i Conti non vede quanto costano i colleghi ne' i bilanci
            "fissi": {"nome": "Spese fisse", "titolo": "cosa", "campi": [
                {"id": "cosa", "nome": "Cosa", "tipo": "testo", "obbligatorio": True},
                {"id": "importo", "nome": "Importo", "tipo": "euro"},
                {"id": "ogni", "nome": "Ogni quanto", "tipo": "scelta", "opzioni": ["Mese", "2 mesi", "3 mesi", "6 mesi", "Anno"]},
                {"id": "categoria", "nome": "Categoria", "tipo": "testo"},
                {"id": "dal", "nome": "Dal", "tipo": "data"}, {"id": "fino_al", "nome": "Fino al", "tipo": "data"}, _NOTE]},
            "personale": {"nome": "Costo delle persone", "titolo": "nome", "campi": [
                _NOME, {"id": "costo_mese", "nome": "Costo al mese per l'azienda, tutto compreso", "tipo": "euro", "riservato": True},
                {"id": "lordo_anno", "nome": "Stipendio lordo all'anno", "tipo": "euro", "riservato": True},
                {"id": "dal", "nome": "Dal", "tipo": "data"}, {"id": "fino_al", "nome": "Fino al", "tipo": "data"}, {**_NOTE, "riservato": True}]},
            "bilanci": {"nome": "Bilanci", "titolo": "anno", "campi": [
                {"id": "anno", "nome": "Anno", "tipo": "numero", "obbligatorio": True},
                *[{"id": i, "nome": n, "tipo": "euro", "riservato": True} for i, n in (
                    ("ricavi", "Ricavi"), ("acquisti", "Merci e materiali"), ("servizi", "Servizi e utenze"), ("personale", "Personale"), ("affitti", "Affitti e noleggi"),
                    ("altri", "Altri costi"), ("ammortamenti", "Ammortamenti"), ("interessi", "Interessi"), ("tasse", "Tasse"), ("utile", "Utile (o perdita, col meno)"),
                    ("debiti", "Debiti a fine anno"), ("liquidita", "Soldi in cassa e in banca a fine anno"))], {**_NOTE, "riservato": True}]}},
        "esempi": ["Quanto abbiamo speso di carburante quest'anno?", "Quanti soldi devono entrare questo mese?"],
    },
    "da_pagare": {
        "nome": "Da pagare", "dipendenti": "niente",
        "descrizione": "Multe, tasse, bollette e rate: quanto, entro quando, e l'avviso prima che scada.",
        "schede": {"voci": {"nome": "Da pagare", "titolo": "cosa", "campi": [
            {"id": "cosa", "nome": "Cosa", "tipo": "testo", "obbligatorio": True},
            {"id": "tipo", "nome": "Tipo", "tipo": "scelta", "opzioni": ["Multa", "Tassa", "Bolletta", "Fornitore", "Rata", "Altro"]},
            {"id": "importo", "nome": "Importo", "tipo": "euro"},
            {"id": "scadenza", "nome": "Da pagare entro", "tipo": "data"},
            {"id": "importo_ridotto", "nome": "Importo con lo sconto", "tipo": "euro"},
            {"id": "sconto_entro", "nome": "Sconto fino al", "tipo": "data"},
            {"id": "a_chi", "nome": "A chi", "tipo": "testo"},
            {"id": "codice", "nome": "Codice avviso o IBAN", "tipo": "testo"},
            {"id": "pagato", "nome": "Pagato", "tipo": "spunta"}, _FOTO, _NOTE]}},
        "scadenze": [{"scheda": "voci", "campo": "scadenza", "preavviso": 7, "testo": "Da pagare", "salta_se": "pagato"},
                     {"scheda": "voci", "campo": "sconto_entro", "preavviso": 5, "testo": "Finisce lo sconto", "salta_se": "pagato", "solo_prima": True}],
        "esempi": ["È arrivata una multa di 87 euro", "Cosa abbiamo da pagare questo mese?"],
    },
    "code": {
        "nome": "Jack Code", "speciale": "code", "dipendenti": "usa",
        "descrizione": "Programmazione: scrive, corregge e prova codice, anche sul tuo computer.",
        "esempi": ["Aggiungi il login al sito del cliente", "Perché questo script si blocca?"],
    },
    # ---------------------------------------------------------------- impianti e assistenza
    "impianti": {
        "nome": "Impianti e matricole", "dipendenti": "usa",
        "descrizione": "Ogni impianto installato: dove, modello, matricola, data, garanzia.",
        "schede": {"impianti": {"nome": "Impianti", "titolo": "descrizione", "campi": [
            {"id": "descrizione", "nome": "Impianto", "tipo": "testo", "obbligatorio": True}, _CLIENTE,
            {"id": "indirizzo", "nome": "Dove", "tipo": "testo"},
            {"id": "modello", "nome": "Marca e modello", "tipo": "testo"},
            {"id": "matricola", "nome": "Matricola", "tipo": "testo"},
            {"id": "installato", "nome": "Installato il", "tipo": "data"},
            {"id": "garanzia_fino", "nome": "Garanzia fino al", "tipo": "data"},
            {"id": "prossima_manutenzione", "nome": "Prossima manutenzione", "tipo": "data"}, _FOTO, _NOTE]}},
        "scadenze": [{"scheda": "impianti", "campo": "garanzia_fino", "preavviso": 30, "testo": "Scade la garanzia"},
                     {"scheda": "impianti", "campo": "prossima_manutenzione", "preavviso": 14,
                      "testo": "Manutenzione da fare", "richiamo": True}],
        "esempi": ["Che caldaia ha la signora Verdi?", "Quali impianti hanno la garanzia in scadenza?"],
    },
    "manutenzioni": {
        "nome": "Manutenzioni programmate", "dipendenti": "usa",
        "descrizione": "Interventi periodici per cliente o impianto, con promemoria a voi e al cliente.",
        "schede": {"piani": {"nome": "Manutenzioni", "titolo": "cosa", "campi": [
            {"id": "cosa", "nome": "Cosa si fa", "tipo": "testo", "obbligatorio": True}, _CLIENTE,
            {"id": "impianto", "nome": "Impianto", "tipo": "rif", "a": "impianti.impianti"},
            {"id": "ogni_mesi", "nome": "Ogni quanti mesi", "tipo": "numero"},
            {"id": "ultima", "nome": "Ultima volta", "tipo": "data"},
            {"id": "prossima", "nome": "Prossima volta", "tipo": "data"},
            {"id": "prezzo", "nome": "Prezzo", "tipo": "euro", "riservato": True}, _CHI, _NOTE]}},
        "scadenze": [{"scheda": "piani", "campo": "prossima", "preavviso": 14, "testo": "Manutenzione da fare",
                      "richiamo": True, "ripeti_mesi": "ogni_mesi"}],
        "istruzioni": "Quando una manutenzione è fatta, la prossima data è l'ultima più «ogni quanti mesi».",
        "esempi": ["Quali manutenzioni ci sono questo mese?", "Fatto il cambio filtri da Rossi oggi"],
    },
    "rapportini": {
        "nome": "Rapportini d'intervento", "dipendenti": "usa",
        "descrizione": "Il rapportino del lavoro fatto, a voce e con foto, firmato dal cliente sul telefono.",
        "schede": {"rapportini": {"nome": "Rapportini", "titolo": "lavoro", "campi": [
            _DATA, _CLIENTE, {"id": "lavoro", "nome": "Lavoro fatto", "tipo": "testo_lungo", "obbligatorio": True},
            {"id": "materiali", "nome": "Materiali usati", "tipo": "testo_lungo"},
            {"id": "ore", "nome": "Ore", "tipo": "numero"}, _CHI, _FOTO,
            {"id": "firma", "nome": "Firma del cliente", "tipo": "firma"},
            {"id": "da_fatturare", "nome": "Da fatturare", "tipo": "spunta"}]}},
        "documenti": ["rapportino"], "offline": True, "evento": "Intervento chiuso",
        "esempi": ["Chiudi l'intervento da Rossi: cambiato il filtro, 40 minuti",
                   "Quali rapportini sono ancora da fatturare?"],
    },
    "sopralluoghi": {
        "nome": "Sopralluoghi", "dipendenti": "usa",
        "descrizione": "Foto, misure e note sul posto, che diventano preventivo.",
        "schede": {"sopralluoghi": {"nome": "Sopralluoghi", "titolo": "luogo", "campi": [
            _DATA, _CLIENTE, {"id": "luogo", "nome": "Dove", "tipo": "testo", "obbligatorio": True},
            {"id": "misure", "nome": "Misure", "tipo": "testo_lungo"}, _FOTO,
            {"id": "da_preventivare", "nome": "Da preventivare", "tipo": "spunta"}, _CHI, _NOTE]}},
        "procedure": [{"nome": "Sopralluogo", "passi": ["Foto d'insieme", "Misure principali", "Accessi e ostacoli",
                                                         "Cosa chiede il cliente", "Tempi desiderati"]}],
        "offline": True,
        "esempi": ["Fai il preventivo dal sopralluogo di ieri da Bianchi"],
    },
    "certificati": {
        "nome": "Dichiarazioni e certificati", "dipendenti": "usa",
        "descrizione": "Dichiarazioni di conformità, libretti d'impianto, attestati, con le loro scadenze.",
        "schede": {"certificati": {"nome": "Certificati", "titolo": "tipo", "campi": [
            {"id": "tipo", "nome": "Tipo", "tipo": "scelta", "opzioni": [
                "Dichiarazione di conformità", "Libretto d'impianto", "Rapporto di efficienza", "Collaudo", "Altro"],
             "obbligatorio": True},
            _CLIENTE, {"id": "impianto", "nome": "Impianto", "tipo": "rif", "a": "impianti.impianti"},
            {"id": "rilasciato", "nome": "Rilasciato il", "tipo": "data"},
            {"id": "scade", "nome": "Scade il", "tipo": "data"}, _FOTO, _NOTE]}},
        "scadenze": [{"scheda": "certificati", "campo": "scade", "preavviso": 30, "testo": "Certificato in scadenza",
                      "richiamo": True}],
        "documenti": ["dichiarazione"],
        "esempi": ["Prepara la dichiarazione di conformità per l'impianto di Rossi"],
    },
    # ---------------------------------------------------------------- cantieri ed edilizia
    "cantieri": {
        "nome": "Cantieri", "dipendenti": "usa",
        "descrizione": "Lavori aperti con squadre, materiali e foto giorno per giorno.",
        "schede": {"cantieri": {"nome": "Cantieri", "titolo": "nome", "campi": [
            _NOME, _CLIENTE, {"id": "indirizzo", "nome": "Indirizzo", "tipo": "testo"},
            {"id": "inizio", "nome": "Inizio", "tipo": "data"}, {"id": "fine_prevista", "nome": "Fine prevista", "tipo": "data"},
            {"id": "stato", "nome": "Stato", "tipo": "scelta", "opzioni": ["Da iniziare", "Aperto", "Sospeso", "Chiuso"]},
            {"id": "squadra", "nome": "Squadra", "tipo": "testo"},
            {"id": "importo", "nome": "Importo dei lavori", "tipo": "euro", "riservato": True}, _FOTO, _NOTE]},
            "giornale": {"nome": "Giornale dei lavori", "titolo": "fatto", "campi": [
                _DATA, {"id": "cantiere", "nome": "Cantiere", "tipo": "rif", "a": "cantieri.cantieri"},
                {"id": "fatto", "nome": "Cosa si è fatto", "tipo": "testo_lungo", "obbligatorio": True},
                {"id": "persone", "nome": "Chi c'era", "tipo": "testo"}, _FOTO]}},
        "scadenze": [{"scheda": "cantieri", "campo": "fine_prevista", "preavviso": 7, "testo": "Fine lavori prevista"}],
        "procedure": [{"nome": "Chiusura cantiere", "passi": ["Pulizia", "Foto finali", "Collaudo con il cliente",
                                                               "Firma del cliente", "Fattura finale"]}],
        "offline": True,
        "esempi": ["A che punto è il cantiere di via Roma?", "Oggi al cantiere Rossi: posato il manto, 3 persone"],
    },
    "sal": {
        "nome": "Stato avanzamento lavori", "dipendenti": "niente",
        "descrizione": "Percentuali di lavoro fatto e fatture a stato di avanzamento.",
        "schede": {"sal": {"nome": "Stati di avanzamento", "titolo": "numero", "campi": [
            {"id": "cantiere", "nome": "Cantiere", "tipo": "rif", "a": "cantieri.cantieri", "obbligatorio": True},
            {"id": "numero", "nome": "SAL n.", "tipo": "numero"}, _DATA,
            {"id": "percentuale", "nome": "Percentuale fatta", "tipo": "numero"},
            {"id": "importo", "nome": "Importo", "tipo": "euro", "riservato": True},
            {"id": "fatturato", "nome": "Fatturato", "tipo": "spunta"}]}},
        "esempi": ["Fai il secondo SAL del cantiere Rossi al 60%"],
    },
    "computo": {
        "nome": "Computo metrico", "dipendenti": "niente",
        "descrizione": "Voci, quantità e prezzi, anche dal prezzario regionale, per i preventivi dei lavori.",
        "schede": {"voci": {"nome": "Voci di computo", "titolo": "descrizione", "campi": [
            {"id": "cantiere", "nome": "Lavoro", "tipo": "rif", "a": "cantieri.cantieri"},
            {"id": "codice", "nome": "Codice prezzario", "tipo": "testo"},
            {"id": "descrizione", "nome": "Descrizione", "tipo": "testo_lungo", "obbligatorio": True},
            {"id": "unita", "nome": "Unità", "tipo": "scelta", "opzioni": ["m", "m²", "m³", "kg", "pz", "ore", "a corpo"]},
            {"id": "quantita", "nome": "Quantità", "tipo": "numero"},
            {"id": "prezzo", "nome": "Prezzo unitario", "tipo": "euro"}]}},
        "esempi": ["Fai il computo per rifare 120 m² di tetto in coppi"],
    },
    # ---------------------------------------------------------------- magazzino e vendita
    "magazzino": {
        "nome": "Magazzino", "dipendenti": "usa",
        "descrizione": "Pezzi, quantità, posizione e scorte minime: «ce l'ho?» in un secondo.",
        "schede": {"articoli": {"nome": "Articoli", "titolo": "descrizione", "campi": [
            {"id": "codice", "nome": "Codice", "tipo": "testo"},
            {"id": "descrizione", "nome": "Descrizione", "tipo": "testo", "obbligatorio": True},
            {"id": "compatibile", "nome": "Compatibile con", "tipo": "testo_lungo"},
            {"id": "quantita", "nome": "Quantità", "tipo": "numero"},
            {"id": "minimo", "nome": "Scorta minima", "tipo": "numero"},
            {"id": "posizione", "nome": "Dove si trova", "tipo": "testo"},
            {"id": "fornitore", "nome": "Fornitore", "tipo": "testo", "riservato": True},
            {"id": "valore", "nome": "Valore unitario", "tipo": "euro", "riservato": True}, _FOTO]}},
        "istruzioni": "Quando la quantità scende sotto la scorta minima, proponi l'ordine al fornitore.",
        "esempi": ["Ce l'ho il filtro olio della Panda 1.2?", "Cosa sta finendo?"],
    },
    "listino": {
        "nome": "Listino", "dipendenti": "usa",
        "descrizione": "Prezzi di vendita e d'acquisto, ricarichi, aggiornati anche da Excel.",
        "schede": {"prezzi": {"nome": "Listino", "titolo": "descrizione", "campi": [
            {"id": "codice", "nome": "Codice", "tipo": "testo"},
            {"id": "descrizione", "nome": "Descrizione", "tipo": "testo", "obbligatorio": True},
            {"id": "unita", "nome": "Unità", "tipo": "testo"},
            {"id": "vendita", "nome": "Prezzo di vendita", "tipo": "euro"},
            {"id": "iva", "nome": "IVA %", "tipo": "numero"},
            {"id": "acquisto", "nome": "Prezzo d'acquisto", "tipo": "euro", "riservato": True},
            {"id": "ricarico", "nome": "Ricarico %", "tipo": "numero", "riservato": True}]}},
        "esempi": ["Quanto costa il kit frizione per la Punto?", "Aumenta del 5% tutti i prezzi dei filtri"],
    },
    "ordini_fornitori": {
        "nome": "Ordini ai fornitori", "dipendenti": "niente",
        "descrizione": "Ordini pronti da mandare quando una scorta finisce, e il loro arrivo.",
        "schede": {"ordini": {"nome": "Ordini ai fornitori", "titolo": "fornitore", "campi": [
            _DATA, {"id": "fornitore", "nome": "Fornitore", "tipo": "testo", "obbligatorio": True},
            {"id": "righe", "nome": "Cosa", "tipo": "testo_lungo"},
            {"id": "totale", "nome": "Totale", "tipo": "euro", "riservato": True},
            {"id": "stato", "nome": "Stato", "tipo": "scelta", "opzioni": ["Da mandare", "Mandato", "Arrivato"]},
            {"id": "arrivo", "nome": "Arrivo previsto", "tipo": "data"}]}},
        "scadenze": [{"scheda": "ordini", "campo": "arrivo", "preavviso": 0, "testo": "Ordine in arrivo oggi"}],
        "esempi": ["Prepara l'ordine per quello che sta finendo"],
    },
    "garanzie": {
        "nome": "Garanzie e resi", "dipendenti": "usa",
        "descrizione": "Cosa è in garanzia e fino a quando, e i resi aperti con i fornitori.",
        "schede": {"pratiche": {"nome": "Garanzie e resi", "titolo": "articolo", "campi": [
            {"id": "articolo", "nome": "Articolo", "tipo": "testo", "obbligatorio": True}, _CLIENTE,
            {"id": "venduto", "nome": "Venduto il", "tipo": "data"},
            {"id": "fino", "nome": "Garanzia fino al", "tipo": "data"},
            {"id": "reso", "nome": "Reso", "tipo": "scelta", "opzioni": ["Nessuno", "Aperto", "Chiuso"]}, _NOTE]}},
        "scadenze": [{"scheda": "pratiche", "campo": "fino", "preavviso": 15, "testo": "Garanzia in scadenza"}],
        "esempi": ["Il pezzo venduto a Neri è ancora in garanzia?"],
    },
    "vendite": {
        "nome": "Vendite", "dipendenti": "usa",
        "descrizione": "Contatti e trattative in corso, e chi richiamare questa settimana.",
        "schede": {"trattative": {"nome": "Trattative", "titolo": "cosa", "campi": [
            {"id": "cosa", "nome": "Trattativa", "tipo": "testo", "obbligatorio": True}, _CLIENTE,
            {"id": "valore", "nome": "Valore", "tipo": "euro", "riservato": True},
            {"id": "fase", "nome": "Fase", "tipo": "scelta", "opzioni": ["Contatto", "Preventivo", "Trattativa", "Vinta", "Persa"]},
            {"id": "richiamare", "nome": "Da richiamare il", "tipo": "data"}, _CHI, _NOTE]}},
        "scadenze": [{"scheda": "trattative", "campo": "richiamare", "preavviso": 0, "testo": "Da richiamare oggi"}],
        "esempi": ["Chi devo richiamare questa settimana?"],
    },
    "ordini_clienti": {
        "nome": "Ordini dei clienti", "dipendenti": "usa",
        "descrizione": "Ordini ricevuti, a che punto sono, consegne.",
        "schede": {"ordini": {"nome": "Ordini", "titolo": "cosa", "campi": [
            _DATA, _CLIENTE, {"id": "cosa", "nome": "Cosa", "tipo": "testo_lungo", "obbligatorio": True},
            {"id": "totale", "nome": "Totale", "tipo": "euro", "riservato": True},
            {"id": "stato", "nome": "Stato", "tipo": "scelta", "opzioni": ["Ricevuto", "In preparazione", "Pronto", "Consegnato"]},
            {"id": "consegna", "nome": "Consegna prevista", "tipo": "data"}]}},
        "scadenze": [{"scheda": "ordini", "campo": "consegna", "preavviso": 1, "testo": "Consegna domani"}],
        "evento": "Ordine pronto",
        "esempi": ["Quali ordini vanno consegnati domani?"],
    },
    "consegne": {
        "nome": "Consegne e giri", "dipendenti": "usa",
        "descrizione": "Le consegne del giorno e l'ordine dei giri.",
        "schede": {"consegne": {"nome": "Consegne", "titolo": "indirizzo", "campi": [
            _DATA, _CLIENTE, {"id": "indirizzo", "nome": "Indirizzo", "tipo": "testo", "obbligatorio": True},
            {"id": "cosa", "nome": "Cosa", "tipo": "testo"}, _CHI,
            {"id": "fatta", "nome": "Consegnata", "tipo": "spunta"},
            {"id": "firma", "nome": "Firma di chi riceve", "tipo": "firma"}]}},
        "offline": True,
        "esempi": ["Mettimi in ordine i giri di domani"],
    },
    # ---------------------------------------------------------------- veicoli
    "veicoli": {
        "nome": "Schede veicolo", "dipendenti": "usa",
        "descrizione": "Targa, modello, chilometri e lavori fatti su ogni veicolo.",
        "schede": {"veicoli": {"nome": "Veicoli", "titolo": "targa", "campi": [
            {"id": "targa", "nome": "Targa", "tipo": "testo", "obbligatorio": True}, _CLIENTE,
            {"id": "modello", "nome": "Marca e modello", "tipo": "testo"},
            {"id": "anno", "nome": "Anno", "tipo": "numero"}, {"id": "km", "nome": "Chilometri", "tipo": "numero"},
            {"id": "telaio", "nome": "Telaio", "tipo": "testo"},
            {"id": "revisione", "nome": "Prossima revisione", "tipo": "data"},
            {"id": "tagliando", "nome": "Prossimo tagliando", "tipo": "data"}, _NOTE]}},
        "scadenze": [{"scheda": "veicoli", "campo": "revisione", "preavviso": 30, "testo": "Revisione in scadenza", "richiamo": True},
                     {"scheda": "veicoli", "campo": "tagliando", "preavviso": 21, "testo": "Tagliando da fare", "richiamo": True}],
        "esempi": ["Che lavori abbiamo fatto sulla Golf AB123CD?", "A chi scade la revisione il mese prossimo?"],
    },
    "lavori_officina": {
        "nome": "Lavori in officina", "dipendenti": "usa",
        "descrizione": "I veicoli in lavorazione: cosa c'è da fare, chi lo fa, quando sono pronti.",
        "schede": {"lavori": {"nome": "Lavori", "titolo": "lavoro", "campi": [
            {"id": "veicolo", "nome": "Veicolo", "tipo": "rif", "a": "veicoli.veicoli", "obbligatorio": True},
            {"id": "lavoro", "nome": "Lavoro", "tipo": "testo_lungo"}, _STATO_LAVORO, _CHI,
            {"id": "pronto", "nome": "Pronto per", "tipo": "data"}, _FOTO]}},
        "evento": "Veicolo pronto",
        "esempi": ["Quali auto sono pronte oggi?"],
    },
    # ---------------------------------------------------------------- appuntamenti, ospitalita', ristorazione
    "agenda": {
        "nome": "Agenda appuntamenti", "dipendenti": "usa",
        "descrizione": "Appuntamenti, conferme e promemoria ai clienti.",
        "schede": {"appuntamenti": {"nome": "Appuntamenti", "titolo": "cosa", "campi": [
            {"id": "quando", "nome": "Quando", "tipo": "data_ora", "obbligatorio": True}, _CLIENTE,
            {"id": "cosa", "nome": "Per cosa", "tipo": "testo"}, _CHI,
            {"id": "confermato", "nome": "Confermato", "tipo": "spunta"}, _NOTE]}},
        "scadenze": [{"scheda": "appuntamenti", "campo": "quando", "preavviso": 1, "testo": "Appuntamento domani",
                      "richiamo": True}],
        "esempi": ["Che appuntamenti ho domani?", "Sposta Rossi a giovedì alle 10"],
    },
    "prenotazioni": {
        "nome": "Prenotazioni", "dipendenti": "usa",
        "descrizione": "Tavoli o camere: disponibilità, conferme, chi non si presenta.",
        "schede": {"prenotazioni": {"nome": "Prenotazioni", "titolo": "nome", "campi": [
            _NOME, {"id": "quando", "nome": "Quando", "tipo": "data_ora", "obbligatorio": True},
            {"id": "persone", "nome": "Persone", "tipo": "numero"},
            {"id": "telefono", "nome": "Telefono", "tipo": "telefono"},
            {"id": "dove", "nome": "Tavolo o camera", "tipo": "testo"},
            {"id": "stato", "nome": "Stato", "tipo": "scelta", "opzioni": ["Confermata", "Arrivati", "Non presentati", "Annullata"]},
            _NOTE]}},
        "esempi": ["Quanti coperti abbiamo sabato sera?"],
    },
    "menu": {
        "nome": "Menu e allergeni", "dipendenti": "usa",
        "descrizione": "Piatti, ingredienti e i 14 allergeni, e il menu da stampare.",
        "schede": {"piatti": {"nome": "Piatti", "titolo": "nome", "campi": [
            _NOME, {"id": "categoria", "nome": "Categoria", "tipo": "testo"},
            {"id": "ingredienti", "nome": "Ingredienti", "tipo": "testo_lungo"},
            {"id": "allergeni", "nome": "Allergeni", "tipo": "testo"},
            {"id": "prezzo", "nome": "Prezzo", "tipo": "euro"}, _FOTO]}},
        "istruzioni": "Gli allergeni da dichiarare sono i 14 del regolamento UE 1169/2011: controlla sempre gli ingredienti.",
        "esempi": ["Quali piatti senza glutine abbiamo?"],
    },
    "food_cost": {
        "nome": "Costo dei piatti", "dipendenti": "niente",
        "descrizione": "Quanto costa ogni piatto, dalle fatture dei fornitori, e il margine.",
        "schede": {"ricette": {"nome": "Ricette", "titolo": "piatto", "campi": [
            {"id": "piatto", "nome": "Piatto", "tipo": "testo", "obbligatorio": True},
            {"id": "ingredienti", "nome": "Ingredienti e grammi", "tipo": "testo_lungo"},
            {"id": "costo", "nome": "Costo", "tipo": "euro", "riservato": True},
            {"id": "prezzo", "nome": "Prezzo di vendita", "tipo": "euro"}]}},
        "esempi": ["Quanto mi costa la carbonara?"],
    },
    "haccp": {
        "nome": "Registri HACCP", "dipendenti": "usa",
        "descrizione": "Temperature, pulizie e controlli, con il promemoria di ogni giorno.",
        "schede": {"registro": {"nome": "Registro", "titolo": "controllo", "campi": [
            {"id": "quando", "nome": "Quando", "tipo": "data_ora", "obbligatorio": True},
            {"id": "controllo", "nome": "Controllo", "tipo": "scelta", "opzioni": [
                "Temperatura frigo", "Temperatura congelatore", "Pulizia", "Merce ricevuta", "Disinfestazione"]},
            {"id": "valore", "nome": "Valore o esito", "tipo": "testo"}, _CHI,
            {"id": "conforme", "nome": "Conforme", "tipo": "spunta"}, _NOTE]}},
        "procedure": [{"nome": "Apertura", "passi": ["Temperature frigo", "Temperature congelatori", "Pulizia piani"]},
                      {"nome": "Chiusura", "passi": ["Pulizia cucina", "Rifiuti", "Temperature"]}],
        "esempi": ["Registra frigo 1 a 3 gradi"],
    },
    "turni": {
        "nome": "Turni e presenze", "dipendenti": "usa",
        "descrizione": "Turni, ferie e permessi: ognuno vede i suoi, chi gestisce vede tutti.",
        "schede": {"turni": {"nome": "Turni", "titolo": "persona", "campi": [
            {"id": "persona", "nome": "Persona", "tipo": "persona", "obbligatorio": True},
            {"id": "giorno", "nome": "Giorno", "tipo": "data"},
            {"id": "orario", "nome": "Orario", "tipo": "testo"},
            {"id": "tipo", "nome": "Tipo", "tipo": "scelta", "opzioni": ["Lavoro", "Ferie", "Permesso", "Malattia"]}]}},
        "propri": "persona",  # chi «usa» vede solo le righe dove compare lui
        "esempi": ["Chi c'è domani?", "Metti le ferie di Luca dal 10 al 14"],
    },
    "abbonamenti": {
        "nome": "Abbonamenti e tessere", "dipendenti": "usa",
        "descrizione": "Abbonati, scadenze e rinnovi.",
        "schede": {"abbonati": {"nome": "Abbonati", "titolo": "nome", "campi": [
            _NOME, {"id": "telefono", "nome": "Telefono", "tipo": "telefono"},
            {"id": "tipo", "nome": "Abbonamento", "tipo": "testo"},
            {"id": "scade", "nome": "Scade il", "tipo": "data"},
            {"id": "pagato", "nome": "Pagato", "tipo": "spunta"}, _NOTE]}},
        "scadenze": [{"scheda": "abbonati", "campo": "scade", "preavviso": 7, "testo": "Abbonamento in scadenza", "richiamo": True}],
        "esempi": ["A chi scade l'abbonamento questa settimana?"],
    },
    # ---------------------------------------------------------------- professioni
    "pratiche": {
        "nome": "Pratiche e scadenze", "dipendenti": "usa",
        "descrizione": "Pratiche dei clienti con termini, udienze e documenti.",
        "schede": {"pratiche": {"nome": "Pratiche", "titolo": "oggetto", "campi": [
            {"id": "oggetto", "nome": "Pratica", "tipo": "testo", "obbligatorio": True}, _CLIENTE,
            {"id": "tipo", "nome": "Tipo", "tipo": "testo"},
            {"id": "termine", "nome": "Prossimo termine", "tipo": "data"},
            {"id": "stato", "nome": "Stato", "tipo": "scelta", "opzioni": ["Aperta", "In attesa", "Chiusa"]},
            _CHI, _NOTE]}},
        "scadenze": [{"scheda": "pratiche", "campo": "termine", "preavviso": 7, "testo": "Termine in arrivo"}],
        "esempi": ["Quali termini scadono la settimana prossima?"],
    },
    "parcelle": {
        "nome": "Parcelle e onorari", "dipendenti": "niente",
        "descrizione": "Tempo e attività per cliente, che diventano parcelle.",
        "schede": {"attivita": {"nome": "Attività", "titolo": "cosa", "campi": [
            _DATA, _CLIENTE, {"id": "cosa", "nome": "Attività", "tipo": "testo", "obbligatorio": True},
            {"id": "ore", "nome": "Ore", "tipo": "numero"},
            {"id": "importo", "nome": "Importo", "tipo": "euro", "riservato": True},
            {"id": "fatturata", "nome": "Fatturata", "tipo": "spunta"}]}},
        "esempi": ["Quanto devo fatturare a Rossi per novembre?"],
    },
    "immobili": {
        "nome": "Immobili", "dipendenti": "usa",
        "descrizione": "Schede degli immobili, richieste dei clienti e visite.",
        "schede": {"immobili": {"nome": "Immobili", "titolo": "indirizzo", "campi": [
            {"id": "indirizzo", "nome": "Indirizzo", "tipo": "testo", "obbligatorio": True},
            {"id": "contratto", "nome": "Vendita o affitto", "tipo": "scelta", "opzioni": ["Vendita", "Affitto"]},
            {"id": "mq", "nome": "Metri quadri", "tipo": "numero"}, {"id": "locali", "nome": "Locali", "tipo": "numero"},
            {"id": "prezzo", "nome": "Prezzo", "tipo": "euro"},
            {"id": "proprietario", "nome": "Proprietario", "tipo": "rif", "a": "clienti.clienti"},
            {"id": "provvigione", "nome": "Provvigione", "tipo": "euro", "riservato": True}, _FOTO, _NOTE]},
            "visite": {"nome": "Visite", "titolo": "immobile", "campi": [
                {"id": "quando", "nome": "Quando", "tipo": "data_ora", "obbligatorio": True},
                {"id": "immobile", "nome": "Immobile", "tipo": "rif", "a": "immobili.immobili"}, _CLIENTE, _CHI, _NOTE]}},
        "esempi": ["Quali trilocali in affitto abbiamo sotto i 900 euro?"],
    },
    "polizze": {
        "nome": "Polizze", "dipendenti": "usa",
        "descrizione": "Polizze dei clienti, scadenze e rinnovi.",
        "schede": {"polizze": {"nome": "Polizze", "titolo": "numero", "campi": [
            {"id": "numero", "nome": "Numero polizza", "tipo": "testo", "obbligatorio": True}, _CLIENTE,
            {"id": "ramo", "nome": "Ramo", "tipo": "testo"}, {"id": "compagnia", "nome": "Compagnia", "tipo": "testo"},
            {"id": "scade", "nome": "Scade il", "tipo": "data"},
            {"id": "premio", "nome": "Premio", "tipo": "euro"},
            {"id": "provvigione", "nome": "Provvigione", "tipo": "euro", "riservato": True}]}},
        "scadenze": [{"scheda": "polizze", "campo": "scade", "preavviso": 30, "testo": "Polizza in scadenza", "richiamo": True}],
        "esempi": ["Quali polizze scadono a gennaio?"],
    },
    "corsi": {
        "nome": "Corsi e iscrizioni", "dipendenti": "usa",
        "descrizione": "Corsi, iscritti, presenze e attestati.",
        "schede": {"corsi": {"nome": "Corsi", "titolo": "nome", "campi": [
            _NOME, {"id": "inizio", "nome": "Inizio", "tipo": "data"}, {"id": "orario", "nome": "Orario", "tipo": "testo"},
            {"id": "posti", "nome": "Posti", "tipo": "numero"}, {"id": "prezzo", "nome": "Prezzo", "tipo": "euro"}, _CHI]},
            "iscritti": {"nome": "Iscritti", "titolo": "nome", "campi": [
                _NOME, {"id": "corso", "nome": "Corso", "tipo": "rif", "a": "corsi.corsi"},
                {"id": "telefono", "nome": "Telefono", "tipo": "telefono"},
                {"id": "pagato", "nome": "Pagato", "tipo": "spunta"}]}},
        "esempi": ["Quanti posti restano nel corso di sabato?"],
    },
    "soci_quote": {
        "nome": "Soci e quote", "dipendenti": "usa",
        "descrizione": "Soci dell'associazione, quote annuali, assemblee.",
        "schede": {"soci": {"nome": "Soci", "titolo": "nome", "campi": [
            _NOME, {"id": "telefono", "nome": "Telefono", "tipo": "telefono"},
            {"id": "email", "nome": "Email", "tipo": "email"},
            {"id": "quota_anno", "nome": "Quota pagata per l'anno", "tipo": "numero"},
            {"id": "certificato", "nome": "Certificato medico fino al", "tipo": "data"}]}},
        "scadenze": [{"scheda": "soci", "campo": "certificato", "preavviso": 30, "testo": "Certificato medico in scadenza",
                      "richiamo": True}],
        "esempi": ["Chi non ha ancora pagato la quota?"],
    },
    "campi": {
        "nome": "Campi e raccolti", "dipendenti": "usa",
        "descrizione": "Appezzamenti, lavorazioni, trattamenti e raccolti, con il quaderno di campagna.",
        "schede": {"lavorazioni": {"nome": "Lavorazioni", "titolo": "cosa", "campi": [
            _DATA, {"id": "appezzamento", "nome": "Appezzamento", "tipo": "testo", "obbligatorio": True},
            {"id": "cosa", "nome": "Lavorazione o trattamento", "tipo": "testo"},
            {"id": "prodotto", "nome": "Prodotto e dose", "tipo": "testo"}, _CHI, _NOTE]}},
        "esempi": ["Registra il trattamento di oggi sulla vigna nord"],
    },
    "produzione": {
        "nome": "Ordini di lavoro", "dipendenti": "usa",
        "descrizione": "Produzione: cosa fare, materiali, tempi e consegne.",
        "schede": {"ordini": {"nome": "Ordini di lavoro", "titolo": "cosa", "campi": [
            {"id": "cosa", "nome": "Cosa produrre", "tipo": "testo", "obbligatorio": True}, _CLIENTE,
            {"id": "quantita", "nome": "Quantità", "tipo": "numero"},
            {"id": "materiali", "nome": "Materiali", "tipo": "testo_lungo"}, _STATO_LAVORO, _CHI,
            {"id": "consegna", "nome": "Consegna", "tipo": "data"}]}},
        "scadenze": [{"scheda": "ordini", "campo": "consegna", "preavviso": 3, "testo": "Consegna in arrivo"}],
        "esempi": ["Cosa dobbiamo produrre questa settimana?"],
    },
    "progetti": {
        "nome": "Progetti", "dipendenti": "usa",
        "descrizione": "Progetti con fasi, consegne e ore.",
        "schede": {"progetti": {"nome": "Progetti", "titolo": "nome", "campi": [
            _NOME, _CLIENTE, {"id": "consegna", "nome": "Consegna", "tipo": "data"},
            {"id": "stato", "nome": "Stato", "tipo": "scelta", "opzioni": ["Da iniziare", "In corso", "In revisione", "Consegnato"]},
            {"id": "budget", "nome": "Budget", "tipo": "euro", "riservato": True}, _CHI, _NOTE]}},
        "scadenze": [{"scheda": "progetti", "campo": "consegna", "preavviso": 5, "testo": "Consegna vicina"}],
        "esempi": ["Quali progetti consegniamo questo mese?"],
    },
    "assistenza": {
        "nome": "Assistenza clienti", "dipendenti": "usa",
        "descrizione": "Le richieste dei clienti, a che punto sono, risposte pronte.",
        "schede": {"richieste": {"nome": "Richieste", "titolo": "oggetto", "campi": [
            _DATA, _CLIENTE, {"id": "oggetto", "nome": "Richiesta", "tipo": "testo", "obbligatorio": True},
            {"id": "stato", "nome": "Stato", "tipo": "scelta", "opzioni": ["Aperta", "In lavorazione", "Risolta"]},
            _CHI, _NOTE]}},
        "esempi": ["Quante richieste sono ancora aperte?"],
    },
    "recensioni": {
        "nome": "Recensioni e social", "dipendenti": "niente",
        "descrizione": "Risposte alle recensioni, richieste di recensione ai clienti contenti, post pronti.",
        "schede": {"post": {"nome": "Post e risposte", "titolo": "testo", "campi": [
            _DATA, {"id": "dove", "nome": "Dove", "tipo": "scelta", "opzioni": ["Google", "Facebook", "Instagram", "Altro"]},
            {"id": "testo", "nome": "Testo", "tipo": "testo_lungo", "obbligatorio": True},
            {"id": "pubblicato", "nome": "Pubblicato", "tipo": "spunta"}, _FOTO]}},
        "esempi": ["Rispondi a questa recensione negativa con calma"],
    },
    "documenti_modelli": {
        "nome": "Documenti e modelli", "dipendenti": "usa",
        "descrizione": "Contratti, lettere e moduli con i dati del cliente già compilati.",
        "schede": {"modelli": {"nome": "Modelli", "titolo": "nome", "campi": [
            _NOME, {"id": "testo", "nome": "Testo del modello", "tipo": "testo_lungo"}]}},
        "esempi": ["Prepara il contratto di noleggio per Bianchi"],
    },
    "pazienti_agenda": {
        "nome": "Promemoria ai pazienti", "dipendenti": "usa",
        "descrizione": "Richiami per controlli e vaccini, senza dati clinici.",
        "schede": {"richiami": {"nome": "Richiami", "titolo": "nome", "campi": [
            _NOME, {"id": "telefono", "nome": "Telefono", "tipo": "telefono"},
            {"id": "cosa", "nome": "Per cosa", "tipo": "testo"},
            {"id": "quando", "nome": "Quando richiamare", "tipo": "data"}]}},
        "scadenze": [{"scheda": "richiami", "campo": "quando", "preavviso": 7, "testo": "Richiamo da fare", "richiamo": True}],
        "istruzioni": "Qui non vanno mai dati clinici o diagnosi: solo nome, contatto e motivo del richiamo.",
        "esempi": ["Chi devo richiamare per il controllo annuale?"],
    },
}

# Settori: gruppo, nome e moduli gia' attivi (oltre a SEMPRE).
SETTORI: dict[str, dict] = {
    # Casa e impianti
    "elettricisti": {"gruppo": "Casa e impianti", "nome": "Elettricisti",
                     "moduli": ["impianti", "rapportini", "certificati", "sopralluoghi"]},
    "idraulici": {"gruppo": "Casa e impianti", "nome": "Idraulici e termoidraulici",
                  "moduli": ["impianti", "manutenzioni", "rapportini", "certificati"]},
    "caldaie": {"gruppo": "Casa e impianti", "nome": "Caldaie e assistenza tecnica",
                "moduli": ["impianti", "manutenzioni", "rapportini", "magazzino", "certificati"]},
    "condizionatori": {"gruppo": "Casa e impianti", "nome": "Condizionatori",
                       "moduli": ["impianti", "manutenzioni", "rapportini", "certificati"]},
    "depuratori": {"gruppo": "Casa e impianti", "nome": "Depuratori e trattamento acqua",
                   "moduli": ["impianti", "manutenzioni", "rapportini", "magazzino"]},
    "fotovoltaico": {"gruppo": "Casa e impianti", "nome": "Fotovoltaico",
                     "moduli": ["impianti", "pratiche", "manutenzioni", "sopralluoghi", "certificati"]},
    "tetti": {"gruppo": "Casa e impianti", "nome": "Tetti e coperture",
              "moduli": ["sopralluoghi", "cantieri", "computo", "sal"]},
    "edilizia": {"gruppo": "Casa e impianti", "nome": "Edilizia e muratori",
                 "moduli": ["cantieri", "computo", "sal", "turni"]},
    "imbianchini": {"gruppo": "Casa e impianti", "nome": "Imbianchini e cartongesso",
                    "moduli": ["sopralluoghi", "cantieri", "computo"]},
    "serramenti": {"gruppo": "Casa e impianti", "nome": "Serramenti e infissi",
                   "moduli": ["sopralluoghi", "ordini_fornitori", "cantieri", "garanzie"]},
    "falegnami": {"gruppo": "Casa e impianti", "nome": "Falegnami",
                  "moduli": ["sopralluoghi", "produzione", "magazzino"]},
    "giardinieri": {"gruppo": "Casa e impianti", "nome": "Giardinieri e verde",
                    "moduli": ["manutenzioni", "agenda", "rapportini"]},
    "pulizie": {"gruppo": "Casa e impianti", "nome": "Pulizie e sanificazioni",
                "moduli": ["manutenzioni", "turni", "rapportini"]},
    "sicurezza": {"gruppo": "Casa e impianti", "nome": "Allarmi e sicurezza",
                  "moduli": ["impianti", "manutenzioni", "rapportini", "certificati"]},
    "piscine": {"gruppo": "Casa e impianti", "nome": "Piscine",
                "moduli": ["impianti", "manutenzioni", "magazzino"]},
    "ascensori": {"gruppo": "Casa e impianti", "nome": "Ascensori",
                  "moduli": ["impianti", "manutenzioni", "rapportini", "certificati"]},
    "traslochi": {"gruppo": "Casa e impianti", "nome": "Traslochi",
                  "moduli": ["sopralluoghi", "agenda", "turni"]},
    # Auto e trasporti
    "ricambi": {"gruppo": "Auto e trasporti", "nome": "Ricambi auto e moto",
                "moduli": ["magazzino", "listino", "ordini_fornitori", "garanzie", "vendite"]},
    "officine": {"gruppo": "Auto e trasporti", "nome": "Officine meccaniche",
                 "moduli": ["veicoli", "lavori_officina", "magazzino", "agenda"]},
    "carrozzerie": {"gruppo": "Auto e trasporti", "nome": "Carrozzerie",
                    "moduli": ["veicoli", "lavori_officina", "sopralluoghi", "ordini_fornitori"]},
    "gommisti": {"gruppo": "Auto e trasporti", "nome": "Gommisti",
                 "moduli": ["veicoli", "magazzino", "agenda"]},
    "concessionari": {"gruppo": "Auto e trasporti", "nome": "Concessionari",
                      "moduli": ["vendite", "veicoli", "documenti_modelli"]},
    "noleggio": {"gruppo": "Auto e trasporti", "nome": "Noleggio",
                 "moduli": ["veicoli", "prenotazioni", "documenti_modelli"]},
    "trasporti": {"gruppo": "Auto e trasporti", "nome": "Trasporti e logistica",
                  "moduli": ["consegne", "ordini_clienti", "turni"]},
    "ncc": {"gruppo": "Auto e trasporti", "nome": "NCC e taxi",
            "moduli": ["agenda", "veicoli", "turni"]},
    # Commercio
    "abbigliamento": {"gruppo": "Commercio", "nome": "Negozi di abbigliamento",
                      "moduli": ["magazzino", "listino", "vendite", "recensioni"]},
    "ferramenta": {"gruppo": "Commercio", "nome": "Ferramenta e materiali edili",
                   "moduli": ["magazzino", "listino", "ordini_fornitori"]},
    "ingrosso": {"gruppo": "Commercio", "nome": "Ingrosso e distribuzione",
                 "moduli": ["listino", "ordini_clienti", "consegne", "magazzino"]},
    "alimentari": {"gruppo": "Commercio", "nome": "Alimentari",
                   "moduli": ["magazzino", "ordini_fornitori", "haccp"]},
    "ottici": {"gruppo": "Commercio", "nome": "Ottici",
               "moduli": ["agenda", "magazzino", "garanzie"]},
    "ecommerce": {"gruppo": "Commercio", "nome": "E-commerce",
                  "moduli": ["ordini_clienti", "magazzino", "assistenza", "recensioni"]},
    "negozi": {"gruppo": "Commercio", "nome": "Altri negozi",
               "moduli": ["magazzino", "listino", "vendite"]},
    # Ristorazione e ospitalita'
    "ristoranti": {"gruppo": "Ristorazione e ospitalità", "nome": "Ristoranti e pizzerie",
                   "moduli": ["prenotazioni", "menu", "food_cost", "haccp", "turni"]},
    "bar": {"gruppo": "Ristorazione e ospitalità", "nome": "Bar",
            "moduli": ["magazzino", "haccp", "turni"]},
    "catering": {"gruppo": "Ristorazione e ospitalità", "nome": "Catering ed eventi",
                 "moduli": ["ordini_clienti", "menu", "food_cost", "haccp"]},
    "ospitalita": {"gruppo": "Ristorazione e ospitalità", "nome": "Hotel, B&B, agriturismi",
                   "moduli": ["prenotazioni", "turni", "recensioni"]},
    # Benessere e salute
    "parrucchieri": {"gruppo": "Benessere e salute", "nome": "Parrucchieri e barbieri",
                     "moduli": ["agenda", "recensioni"]},
    "estetisti": {"gruppo": "Benessere e salute", "nome": "Estetisti",
                  "moduli": ["agenda", "abbonamenti"]},
    "palestre": {"gruppo": "Benessere e salute", "nome": "Palestre",
                 "moduli": ["abbonamenti", "corsi", "turni"]},
    "studi_medici": {"gruppo": "Benessere e salute", "nome": "Studi medici, dentisti, fisioterapisti",
                     "moduli": ["agenda", "pazienti_agenda"]},
    "veterinari": {"gruppo": "Benessere e salute", "nome": "Veterinari",
                   "moduli": ["agenda", "pazienti_agenda"]},
    # Professioni
    "commercialisti": {"gruppo": "Professioni", "nome": "Commercialisti",
                       "moduli": ["pratiche", "parcelle", "documenti_modelli"]},
    "consulenti_lavoro": {"gruppo": "Professioni", "nome": "Consulenti del lavoro",
                          "moduli": ["pratiche", "parcelle"]},
    "avvocati": {"gruppo": "Professioni", "nome": "Avvocati",
                 "moduli": ["pratiche", "parcelle", "documenti_modelli"]},
    "tecnici": {"gruppo": "Professioni", "nome": "Architetti, geometri, ingegneri",
                "moduli": ["progetti", "pratiche", "cantieri"]},
    "immobiliari": {"gruppo": "Professioni", "nome": "Agenzie immobiliari",
                    "moduli": ["immobili", "vendite", "agenda"]},
    "assicurazioni": {"gruppo": "Professioni", "nome": "Assicurazioni",
                      "moduli": ["polizze", "vendite"]},
    # Servizi
    "informatica": {"gruppo": "Servizi", "nome": "Informatica e sviluppo",
                    "moduli": ["code", "progetti", "assistenza"]},
    "marketing": {"gruppo": "Servizi", "nome": "Agenzie di marketing e comunicazione",
                  "moduli": ["progetti", "recensioni", "vendite"]},
    "fotografi": {"gruppo": "Servizi", "nome": "Fotografi e video",
                  "moduli": ["agenda", "progetti", "documenti_modelli"]},
    "eventi": {"gruppo": "Servizi", "nome": "Organizzazione eventi e matrimoni",
               "moduli": ["progetti", "agenda", "ordini_fornitori"]},
    "formazione": {"gruppo": "Servizi", "nome": "Scuole e formazione",
                   "moduli": ["corsi", "agenda"]},
    "tipografie": {"gruppo": "Servizi", "nome": "Tipografie e stampa",
                   "moduli": ["ordini_clienti", "produzione", "listino"]},
    # Produzione e agricoltura
    "produzione": {"gruppo": "Produzione e agricoltura", "nome": "Laboratori e produzione",
                   "moduli": ["produzione", "magazzino", "ordini_clienti"]},
    "agricoltura": {"gruppo": "Produzione e agricoltura", "nome": "Aziende agricole e cantine",
                    "moduli": ["campi", "vendite", "magazzino"]},
    # Associazioni
    "associazioni": {"gruppo": "Associazioni", "nome": "Associazioni e sport",
                     "moduli": ["soci_quote", "corsi"]},
    # Su misura
    "altro": {"gruppo": "Altro", "nome": "Altro (lo descrivo io)", "moduli": []},
}

TIPI_CAMPO = {"testo", "testo_lungo", "numero", "euro", "data", "data_ora", "scelta", "telefono", "email",
              "foto", "firma", "spunta", "rif", "persona"}


def moduli_del_settore(settore: str) -> list[str]:
    """I moduli di partenza di un settore: quelli di sempre piu' quelli del mestiere, senza doppioni."""
    s = SETTORI.get(settore) or SETTORI["altro"]
    return list(dict.fromkeys([*SEMPRE, *s["moduli"]]))


def settori_per_pagina() -> list[dict]:
    """Per l'avvio guidato: i settori raggruppati, nell'ordine scritto qui."""
    gruppi: dict[str, list] = {}
    for sid, s in SETTORI.items():
        gruppi.setdefault(s["gruppo"], []).append({"id": sid, "nome": s["nome"], "moduli": moduli_del_settore(sid)})
    return [{"gruppo": g, "settori": v} for g, v in gruppi.items()]


def moduli_per_pagina() -> list[dict]:
    return [{"id": mid, "nome": m["nome"], "descrizione": m["descrizione"], "esempi": m.get("esempi", []),
             "sempre": mid in SEMPRE} for mid, m in MODULI.items()]


def controlla() -> list[str]:
    """Errori nel catalogo (per i test): campi senza tipo valido, riferimenti a schede che non esistono..."""
    errori = []
    schede = {f"{mid}.{sid}" for mid, m in MODULI.items() for sid in (m.get("schede") or {})}
    for mid, m in MODULI.items():
        if m.get("dipendenti") not in ("gestisce", "usa", "niente"):
            errori.append(f"{mid}: livello dei dipendenti non valido")
        for sid, s in (m.get("schede") or {}).items():
            ids = [c["id"] for c in s["campi"]]
            if len(ids) != len(set(ids)):
                errori.append(f"{mid}.{sid}: campi doppi")
            if s.get("titolo") not in ids:
                errori.append(f"{mid}.{sid}: il titolo non e' un campo")
            for c in s["campi"]:
                if c["tipo"] not in TIPI_CAMPO:
                    errori.append(f"{mid}.{sid}.{c['id']}: tipo {c['tipo']}")
                if c["tipo"] == "rif" and c.get("a") not in schede:
                    errori.append(f"{mid}.{sid}.{c['id']}: rimanda a {c.get('a')}")
                if c["tipo"] == "scelta" and not c.get("opzioni"):
                    errori.append(f"{mid}.{sid}.{c['id']}: scelta senza opzioni")
        for sc in m.get("scadenze") or []:
            campi = {c["id"]: c for c in (m.get("schede") or {}).get(sc["scheda"], {}).get("campi", [])}
            if sc["campo"] not in campi or campi[sc["campo"]]["tipo"] not in ("data", "data_ora"):
                errori.append(f"{mid}: scadenza su {sc['scheda']}.{sc['campo']} che non e' una data")
    for sid, s in SETTORI.items():
        for mid in s["moduli"]:
            if mid not in MODULI:
                errori.append(f"settore {sid}: modulo {mid} sconosciuto")
    return errori
