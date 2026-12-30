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

from . import team_mestieri

SEMPRE = ("fatture", "clienti")  # in ogni Team, qualunque sia il settore
# Accesi in partenza per tutti (si possono spegnere): conti, cose da pagare, documenti che scadono e assunzioni servono a ogni mestiere.
BASE = ("conti", "da_pagare", "documenti_azienda", "personale")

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
            {"id": "paese", "nome": "Paese", "tipo": "testo"},  # vuoto = Italia (team_fatture._nazione)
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
    # ---------------------------------------------------------------- servono a tutti
    "documenti_azienda": {
        "nome": "Documenti e scadenze", "dipendenti": "niente",
        "descrizione": "DURC, assicurazioni, attestati, visite mediche, verifiche: quando scadono, con l'avviso un mese prima.",
        "schede": {"documenti": {"nome": "Documenti", "titolo": "cosa", "campi": [
            {"id": "cosa", "nome": "Documento", "tipo": "testo", "obbligatorio": True},
            {"id": "tipo", "nome": "Tipo", "tipo": "scelta", "opzioni": ["Azienda", "Persona", "Sicurezza", "Mezzo o macchina", "Locale", "Assicurazione", "Altro"]},
            {"id": "di_chi", "nome": "Di chi o di cosa", "tipo": "testo"},
            {"id": "rilasciato", "nome": "Fatto il", "tipo": "data"},
            {"id": "scade", "nome": "Scade il", "tipo": "data"}, _FOTO, _NOTE]}},
        "scadenze": [{"scheda": "documenti", "campo": "scade", "preavviso": 30, "testo": "Documento in scadenza"}],
        "esempi": ["Il DURC scade il 15 marzo", "Quali documenti dobbiamo rinnovare?", "Che documenti deve avere un'attività come la nostra?"],
    },
    "personale": {
        "nome": "Assunzioni", "dipendenti": "niente",
        "descrizione": "Chi cercate, con che caratteristiche, i candidati e i colloqui.",
        "schede": {"posizioni": {"nome": "Chi cerchiamo", "titolo": "ruolo", "campi": [
            {"id": "ruolo", "nome": "Ruolo", "tipo": "testo", "obbligatorio": True},
            {"id": "requisiti", "nome": "Che cosa deve avere", "tipo": "testo_lungo"},
            {"id": "gradito", "nome": "Meglio se", "tipo": "testo_lungo"},
            {"id": "orario", "nome": "Orario e giorni", "tipo": "testo"},
            {"id": "contratto", "nome": "Contratto", "tipo": "scelta", "opzioni": ["Tempo indeterminato", "Tempo determinato", "Apprendistato", "Stagionale", "A chiamata", "Collaborazione"]},
            {"id": "retribuzione", "nome": "Retribuzione da scrivere nell'annuncio", "tipo": "testo"},
            {"id": "entro", "nome": "Serve entro", "tipo": "data"},
            {"id": "stato", "nome": "Stato", "tipo": "scelta", "opzioni": ["Aperta", "Sospesa", "Coperta"]}, _NOTE]},
            "candidati": {"nome": "Candidati", "titolo": "nome", "campi": [
                _NOME, {"id": "posizione", "nome": "Per", "tipo": "rif", "a": "personale.posizioni"},
                {"id": "telefono", "nome": "Telefono", "tipo": "telefono"}, {"id": "email", "nome": "Email", "tipo": "email"},
                {"id": "esperienza", "nome": "Esperienza e titoli", "tipo": "testo_lungo"},
                {"id": "disponibile", "nome": "Disponibilità", "tipo": "testo"},
                {"id": "colloquio", "nome": "Colloquio", "tipo": "data_ora"},
                {"id": "stato", "nome": "Stato", "tipo": "scelta", "opzioni": ["Da sentire", "Colloquio", "In prova", "Assunto", "Non adatto"]},
                {"id": "tenere_fino", "nome": "Tenere i dati fino al", "tipo": "data"}, _NOTE]}},
        "scadenze": [{"scheda": "candidati", "campo": "colloquio", "preavviso": 1, "testo": "Colloquio"},
                     {"scheda": "candidati", "campo": "tenere_fino", "preavviso": 0, "testo": "Dati del candidato da cancellare"}],
        "esempi": ["Scrivi l'annuncio per una persona nuova", "Che domande faccio al colloquio?", "Cosa serve per assumere qualcuno?"],
    },
    "incassi": {
        "nome": "Incassi del giorno", "dipendenti": "usa",
        "descrizione": "La chiusura di cassa di ogni giorno: contanti, carte, consegne a domicilio. Entra nei Conti da sola.",
        "schede": {"giorni": {"nome": "Incassi", "titolo": "data", "campi": [
            {"id": "data", "nome": "Giorno", "tipo": "data", "obbligatorio": True},
            {"id": "contanti", "nome": "Contanti", "tipo": "euro"}, {"id": "carte", "nome": "Carte e bancomat", "tipo": "euro"},
            {"id": "altro", "nome": "Buoni, app e consegne", "tipo": "euro"},
            {"id": "scontrini", "nome": "Quanti scontrini", "tipo": "numero"}, _NOTE]}},
        "istruzioni": "Gli incassi del giorno si scrivono con l'IVA dentro, come nella chiusura di cassa: non sostituiscono lo scontrino elettronico.",
        "esempi": ["Oggi abbiamo incassato 480 in contanti e 1.250 con le carte", "Quanto abbiamo incassato questa settimana?"],
    },
    "canoni": {
        "nome": "Contratti e canoni", "dipendenti": "niente",
        "descrizione": "I contratti che tornano ogni mese o ogni anno: quando fatturare, quando scadono, quando si disdicono.",
        "schede": {"contratti": {"nome": "Contratti", "titolo": "cosa", "campi": [
            {"id": "cosa", "nome": "Contratto", "tipo": "testo", "obbligatorio": True}, _CLIENTE,
            {"id": "importo", "nome": "Canone senza IVA", "tipo": "euro"},
            {"id": "ogni_mesi", "nome": "Si fattura ogni quanti mesi", "tipo": "numero"},
            {"id": "ultima", "nome": "Ultima fattura", "tipo": "data"},
            {"id": "prossima", "nome": "Prossima fattura", "tipo": "data"},
            {"id": "dal", "nome": "Dal", "tipo": "data"}, {"id": "scade", "nome": "Scade il", "tipo": "data"},
            {"id": "disdetta", "nome": "Disdetta entro", "tipo": "data"}, _NOTE]}},
        "scadenze": [{"scheda": "contratti", "campo": "prossima", "preavviso": 3, "testo": "Canone da fatturare", "ripeti_mesi": "ogni_mesi"},
                     {"scheda": "contratti", "campo": "disdetta", "preavviso": 15, "testo": "Ultimi giorni per la disdetta", "solo_prima": True},
                     {"scheda": "contratti", "campo": "scade", "preavviso": 30, "testo": "Contratto in scadenza"}],
        "esempi": ["Quali canoni dobbiamo fatturare questo mese?", "Che contratti scadono?"],
    },
    # ---------------------------------------------------------------- di un mestiere solo
    "mezzi": {
        "nome": "Mezzi dell'azienda", "dipendenti": "usa",
        "descrizione": "Furgoni, camion e auto vostri: revisione, assicurazione, bollo, tachigrafo.",
        "schede": {"mezzi": {"nome": "Mezzi", "titolo": "targa", "campi": [
            {"id": "targa", "nome": "Targa", "tipo": "testo", "obbligatorio": True},
            {"id": "modello", "nome": "Marca e modello", "tipo": "testo"}, _CHI, {"id": "km", "nome": "Chilometri", "tipo": "numero"},
            {"id": "revisione", "nome": "Revisione entro", "tipo": "data"},
            {"id": "assicurazione", "nome": "Assicurazione fino al", "tipo": "data"},
            {"id": "bollo", "nome": "Bollo entro", "tipo": "data"},
            {"id": "tagliando", "nome": "Prossimo tagliando", "tipo": "data"},
            {"id": "tachigrafo", "nome": "Verifica del tachigrafo entro", "tipo": "data"}, _NOTE]}},
        "scadenze": [{"scheda": "mezzi", "campo": "revisione", "preavviso": 30, "testo": "Revisione del mezzo"},
                     {"scheda": "mezzi", "campo": "assicurazione", "preavviso": 20, "testo": "Assicurazione del mezzo"},
                     {"scheda": "mezzi", "campo": "bollo", "preavviso": 15, "testo": "Bollo del mezzo"},
                     {"scheda": "mezzi", "campo": "tagliando", "preavviso": 15, "testo": "Tagliando del mezzo"},
                     {"scheda": "mezzi", "campo": "tachigrafo", "preavviso": 30, "testo": "Verifica del tachigrafo"}],
        "esempi": ["Quali furgoni hanno la revisione in scadenza?", "L'assicurazione del Daily scade il 10 maggio"],
    },
    "noleggi": {
        "nome": "Noleggi", "dipendenti": "usa",
        "descrizione": "Chi ha il veicolo, da quando a quando, chilometri, cauzione e danni con le foto.",
        "schede": {"noleggi": {"nome": "Noleggi", "titolo": "veicolo", "campi": [
            {"id": "veicolo", "nome": "Veicolo", "tipo": "rif", "a": "veicoli.veicoli", "obbligatorio": True}, _CLIENTE,
            {"id": "dal", "nome": "Dal", "tipo": "data_ora"}, {"id": "al", "nome": "Al", "tipo": "data_ora"},
            {"id": "km_uscita", "nome": "Chilometri all'uscita", "tipo": "numero"}, {"id": "km_rientro", "nome": "Chilometri al rientro", "tipo": "numero"},
            {"id": "cauzione", "nome": "Cauzione", "tipo": "euro"}, {"id": "prezzo", "nome": "Prezzo", "tipo": "euro"},
            {"id": "danni", "nome": "Danni e carburante", "tipo": "testo_lungo"}, _FOTO,
            {"id": "firma", "nome": "Firma del cliente", "tipo": "firma"},
            {"id": "stato", "nome": "Stato", "tipo": "scelta", "opzioni": ["Prenotato", "Fuori", "Rientrato"]}]}},
        "scadenze": [{"scheda": "noleggi", "campo": "al", "preavviso": 1, "testo": "Rientro del veicolo", "solo_prima": True}],
        "offline": True,
        "esempi": ["Quali veicoli rientrano domani?", "Chi aveva la Panda il 12 marzo?"],
    },
    "servizi_ncc": {
        "nome": "Servizi e viaggi", "dipendenti": "usa",
        "descrizione": "Partenza, arrivo, orari e chilometri di ogni servizio, pronti per il foglio di servizio.",
        "schede": {"servizi": {"nome": "Servizi", "titolo": "partenza", "campi": [
            {"id": "inizio", "nome": "Inizio", "tipo": "data_ora", "obbligatorio": True}, {"id": "fine", "nome": "Fine", "tipo": "data_ora"},
            {"id": "partenza", "nome": "Partenza", "tipo": "testo", "obbligatorio": True}, {"id": "destinazione", "nome": "Destinazione", "tipo": "testo"},
            _CLIENTE, _CHI, {"id": "targa", "nome": "Targa", "tipo": "testo"},
            {"id": "km_partenza", "nome": "Chilometri alla partenza", "tipo": "numero"}, {"id": "km_arrivo", "nome": "Chilometri all'arrivo", "tipo": "numero"},
            {"id": "prezzo", "nome": "Prezzo", "tipo": "euro"}, _NOTE]}},
        "istruzioni": "La scheda Servizi non sostituisce il foglio di servizio elettronico del Ministero: ne raccoglie i dati.",
        "offline": True,
        "esempi": ["Domani alle 6 dall'hotel all'aeroporto, 3 persone", "Che servizi abbiamo domani?"],
    },
    "gomme": {
        "nome": "Gomme in deposito", "dipendenti": "usa",
        "descrizione": "Le gomme dei clienti in magazzino: misura, consumo, scaffale e quando rimontarle.",
        "schede": {"gomme": {"nome": "Gomme", "titolo": "misura", "campi": [
            {"id": "misura", "nome": "Misura e marca", "tipo": "testo", "obbligatorio": True}, _CLIENTE,
            {"id": "veicolo", "nome": "Veicolo", "tipo": "rif", "a": "veicoli.veicoli"},
            {"id": "stagione", "nome": "Stagione", "tipo": "scelta", "opzioni": ["Estive", "Invernali", "Quattro stagioni"]},
            {"id": "quante", "nome": "Quante", "tipo": "numero"}, {"id": "battistrada", "nome": "Battistrada in mm", "tipo": "numero"},
            {"id": "posizione", "nome": "Scaffale", "tipo": "testo"},
            {"id": "rimontare", "nome": "Da rimontare dal", "tipo": "data"}, _FOTO, _NOTE]}},
        "scadenze": [{"scheda": "gomme", "campo": "rimontare", "preavviso": 21, "testo": "Cambio gomme da fissare", "richiamo": True}],
        "esempi": ["Dove sono le invernali di Rossi?", "Chi deve cambiare le gomme questo mese?"],
    },
    "rifiuti": {
        "nome": "Rifiuti e ritiri", "dipendenti": "usa",
        "descrizione": "Oli, filtri, batterie e altri rifiuti: quanto ce n'è, chi li ritira e con che formulario.",
        "schede": {"ritiri": {"nome": "Rifiuti", "titolo": "rifiuto", "campi": [
            _DATA, {"id": "rifiuto", "nome": "Rifiuto", "tipo": "testo", "obbligatorio": True},
            {"id": "codice", "nome": "Codice EER", "tipo": "testo"}, {"id": "kg", "nome": "Chili", "tipo": "numero"},
            {"id": "verso", "nome": "Carico o scarico", "tipo": "scelta", "opzioni": ["Carico", "Scarico"]},
            {"id": "ritirato_da", "nome": "Chi lo ritira", "tipo": "testo"}, {"id": "formulario", "nome": "Numero del formulario", "tipo": "testo"},
            {"id": "prossimo", "nome": "Prossimo ritiro", "tipo": "data"}, _NOTE]}},
        "scadenze": [{"scheda": "ritiri", "campo": "prossimo", "preavviso": 3, "testo": "Ritiro dei rifiuti"}],
        "istruzioni": "La scheda Rifiuti è un promemoria: il registro ufficiale resta quello del RENTRI.",
        "esempi": ["Ritirati oggi 120 chili di olio esausto", "Quanti chili di batterie abbiamo?"],
    },
    "ospiti": {
        "nome": "Ospiti e adempimenti", "dipendenti": "usa",
        "descrizione": "Arrivi e partenze, con le comunicazioni alla Questura e alla Regione e l'imposta di soggiorno.",
        "schede": {"ospiti": {"nome": "Ospiti", "titolo": "nome", "campi": [
            _NOME, {"id": "arrivo", "nome": "Arrivo", "tipo": "data", "obbligatorio": True}, {"id": "partenza", "nome": "Partenza", "tipo": "data"},
            {"id": "camera", "nome": "Camera", "tipo": "testo"}, {"id": "persone", "nome": "Persone", "tipo": "numero"},
            {"id": "questura", "nome": "Comunicati ad Alloggiati Web", "tipo": "spunta"},
            {"id": "regione", "nome": "Comunicati alla Regione", "tipo": "spunta"},
            {"id": "imposta", "nome": "Imposta di soggiorno", "tipo": "euro"}, _NOTE]}},
        "scadenze": [{"scheda": "ospiti", "campo": "arrivo", "preavviso": 0, "testo": "Ospiti da comunicare ad Alloggiati Web", "salta_se": "questura"}],
        "istruzioni": "Gli ospiti si comunicano ad Alloggiati Web entro 24 ore dall'arrivo (subito, se restano meno di un giorno): lo fa la struttura dal sito, Jack lo ricorda. I numeri dei documenti qui non si scrivono.",
        "esempi": ["Arriva la famiglia Rossi, 4 persone, camera 12, fino a domenica", "Chi devo ancora comunicare alla Questura?"],
    },
    "antiriciclaggio": {
        "nome": "Verifiche antiriciclaggio", "dipendenti": "niente",
        "descrizione": "Per ogni cliente: identificato quando, con che rischio, e quando ricontrollare.",
        "schede": {"verifiche": {"nome": "Verifiche", "titolo": "operazione", "campi": [
            {"id": "operazione", "nome": "Incarico o operazione", "tipo": "testo", "obbligatorio": True}, _CLIENTE,
            {"id": "identificato", "nome": "Identificato il", "tipo": "data"},
            {"id": "documento_scade", "nome": "Il suo documento scade il", "tipo": "data"},
            {"id": "rischio", "nome": "Rischio", "tipo": "scelta", "opzioni": ["Non significativo", "Poco significativo", "Abbastanza significativo", "Molto significativo"]},
            {"id": "ricontrollare", "nome": "Da ricontrollare il", "tipo": "data"}, _NOTE]}},
        "scadenze": [{"scheda": "verifiche", "campo": "ricontrollare", "preavviso": 15, "testo": "Verifica antiriciclaggio da rifare"},
                     {"scheda": "verifiche", "campo": "documento_scade", "preavviso": 15, "testo": "Documento del cliente in scadenza"}],
        "istruzioni": "Il livello di rischio lo decide il professionista: non proporlo tu.",
        "esempi": ["Quali verifiche dobbiamo rifare?", "Chi non è ancora stato identificato?"],
    },
    "verbali": {
        "nome": "Assemblee e verbali", "dipendenti": "niente",
        "descrizione": "Le riunioni dei soci e del direttivo: cosa si è deciso, e il verbale pronto.",
        "schede": {"verbali": {"nome": "Verbali", "titolo": "ordine", "campi": [
            _DATA, {"id": "tipo", "nome": "Tipo", "tipo": "scelta", "opzioni": ["Assemblea dei soci", "Consiglio direttivo"]},
            {"id": "ordine", "nome": "Ordine del giorno", "tipo": "testo", "obbligatorio": True},
            {"id": "presenti", "nome": "Presenti", "tipo": "numero"},
            {"id": "deciso", "nome": "Che cosa si è deciso", "tipo": "testo_lungo"}, _FOTO]}},
        "scadenze": [{"scheda": "verbali", "campo": "data", "preavviso": 7, "testo": "Riunione in arrivo", "solo_prima": True}],
        "esempi": ["Prepara il verbale dell'assemblea di ieri", "Cosa abbiamo deciso sul campo nuovo?"],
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
            {"id": "variante", "nome": "Taglia, colore o misura", "tipo": "testo"},
            {"id": "lotto", "nome": "Lotto", "tipo": "testo"},
            {"id": "scade", "nome": "Scade il", "tipo": "data"},
            {"id": "fornitore", "nome": "Fornitore", "tipo": "testo", "riservato": True},
            {"id": "valore", "nome": "Valore unitario", "tipo": "euro", "riservato": True}, _FOTO]}},
        "scadenze": [{"scheda": "articoli", "campo": "scade", "preavviso": 7, "testo": "Merce in scadenza"}],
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
            {"id": "ape", "nome": "Classe energetica (APE)", "tipo": "testo"},
            {"id": "incarico_fino", "nome": "Incarico fino al", "tipo": "data"},
            {"id": "provvigione", "nome": "Provvigione", "tipo": "euro", "riservato": True}, _FOTO, _NOTE]},
            "richieste": {"nome": "Chi cerca casa", "titolo": "cosa", "campi": [
                {"id": "cosa", "nome": "Cosa cerca", "tipo": "testo", "obbligatorio": True}, _CLIENTE,
                {"id": "contratto", "nome": "Vendita o affitto", "tipo": "scelta", "opzioni": ["Vendita", "Affitto"]},
                {"id": "zona", "nome": "Zona", "tipo": "testo"},
                {"id": "prezzo_massimo", "nome": "Prezzo massimo", "tipo": "euro"},
                {"id": "locali", "nome": "Locali", "tipo": "numero"}, _NOTE]},
            "visite": {"nome": "Visite", "titolo": "immobile", "campi": [
                {"id": "quando", "nome": "Quando", "tipo": "data_ora", "obbligatorio": True},
                {"id": "immobile", "nome": "Immobile", "tipo": "rif", "a": "immobili.immobili"}, _CLIENTE, _CHI, _NOTE]}},
        "scadenze": [{"scheda": "immobili", "campo": "incarico_fino", "preavviso": 30, "testo": "Incarico in scadenza"}],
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
            {"id": "coltura", "nome": "Coltura", "tipo": "testo"}, {"id": "superficie", "nome": "Ettari", "tipo": "numero"},
            {"id": "motivo", "nome": "Contro cosa (malattia o insetto)", "tipo": "testo"},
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
                     "moduli": ["impianti", "rapportini", "certificati", "sopralluoghi", "agenda", "mezzi"]},
    "idraulici": {"gruppo": "Casa e impianti", "nome": "Idraulici e termoidraulici",
                  "moduli": ["impianti", "manutenzioni", "rapportini", "certificati", "agenda", "mezzi"]},
    "caldaie": {"gruppo": "Casa e impianti", "nome": "Caldaie e assistenza tecnica",
                "moduli": ["impianti", "manutenzioni", "rapportini", "magazzino", "certificati", "agenda", "canoni"]},
    "condizionatori": {"gruppo": "Casa e impianti", "nome": "Condizionatori",
                       "moduli": ["impianti", "manutenzioni", "rapportini", "certificati", "agenda", "canoni"]},
    "depuratori": {"gruppo": "Casa e impianti", "nome": "Depuratori e trattamento acqua",
                   "moduli": ["impianti", "manutenzioni", "rapportini", "magazzino", "vendite", "canoni"]},
    "fotovoltaico": {"gruppo": "Casa e impianti", "nome": "Fotovoltaico",
                     "moduli": ["impianti", "pratiche", "manutenzioni", "sopralluoghi", "certificati", "vendite"]},
    "tetti": {"gruppo": "Casa e impianti", "nome": "Tetti e coperture",
              "moduli": ["sopralluoghi", "cantieri", "computo", "sal", "garanzie", "mezzi"]},
    "edilizia": {"gruppo": "Casa e impianti", "nome": "Edilizia e muratori",
                 "moduli": ["cantieri", "computo", "sal", "turni", "ordini_fornitori", "mezzi"]},
    "imbianchini": {"gruppo": "Casa e impianti", "nome": "Imbianchini e cartongesso",
                    "moduli": ["sopralluoghi", "cantieri", "computo", "agenda"]},
    "serramenti": {"gruppo": "Casa e impianti", "nome": "Serramenti e infissi",
                   "moduli": ["sopralluoghi", "ordini_fornitori", "cantieri", "garanzie"]},
    "falegnami": {"gruppo": "Casa e impianti", "nome": "Falegnami",
                  "moduli": ["sopralluoghi", "produzione", "magazzino", "ordini_fornitori"]},
    "giardinieri": {"gruppo": "Casa e impianti", "nome": "Giardinieri e verde",
                    "moduli": ["manutenzioni", "agenda", "rapportini", "canoni", "mezzi"]},
    "pulizie": {"gruppo": "Casa e impianti", "nome": "Pulizie e sanificazioni",
                "moduli": ["manutenzioni", "turni", "rapportini", "canoni"]},
    "sicurezza": {"gruppo": "Casa e impianti", "nome": "Allarmi e sicurezza",
                  "moduli": ["impianti", "manutenzioni", "rapportini", "certificati", "canoni"]},
    "piscine": {"gruppo": "Casa e impianti", "nome": "Piscine",
                "moduli": ["impianti", "manutenzioni", "rapportini", "magazzino", "canoni"]},
    "ascensori": {"gruppo": "Casa e impianti", "nome": "Ascensori",
                  "moduli": ["impianti", "manutenzioni", "rapportini", "certificati", "canoni"]},
    "traslochi": {"gruppo": "Casa e impianti", "nome": "Traslochi",
                  "moduli": ["sopralluoghi", "agenda", "turni", "mezzi"]},
    # Auto e trasporti
    "ricambi": {"gruppo": "Auto e trasporti", "nome": "Ricambi auto e moto",
                "moduli": ["magazzino", "listino", "ordini_fornitori", "garanzie", "vendite", "incassi"]},
    "officine": {"gruppo": "Auto e trasporti", "nome": "Officine meccaniche",
                 "moduli": ["veicoli", "lavori_officina", "magazzino", "agenda", "rifiuti"]},
    "carrozzerie": {"gruppo": "Auto e trasporti", "nome": "Carrozzerie",
                    "moduli": ["veicoli", "lavori_officina", "sopralluoghi", "ordini_fornitori", "rifiuti"]},
    "gommisti": {"gruppo": "Auto e trasporti", "nome": "Gommisti",
                 "moduli": ["veicoli", "gomme", "magazzino", "agenda", "rifiuti"]},
    "concessionari": {"gruppo": "Auto e trasporti", "nome": "Concessionari",
                      "moduli": ["vendite", "veicoli", "documenti_modelli", "garanzie"]},
    "noleggio": {"gruppo": "Auto e trasporti", "nome": "Noleggio",
                 "moduli": ["veicoli", "noleggi", "prenotazioni", "documenti_modelli"]},
    "trasporti": {"gruppo": "Auto e trasporti", "nome": "Trasporti e logistica",
                  "moduli": ["consegne", "ordini_clienti", "turni", "mezzi"]},
    "ncc": {"gruppo": "Auto e trasporti", "nome": "NCC e taxi",
            "moduli": ["servizi_ncc", "agenda", "mezzi", "turni"]},
    # Commercio
    "abbigliamento": {"gruppo": "Commercio", "nome": "Negozi di abbigliamento",
                      "moduli": ["incassi", "magazzino", "listino", "garanzie", "turni", "recensioni"]},
    "ferramenta": {"gruppo": "Commercio", "nome": "Ferramenta e materiali edili",
                   "moduli": ["magazzino", "listino", "ordini_fornitori", "incassi", "ordini_clienti"]},
    "ingrosso": {"gruppo": "Commercio", "nome": "Ingrosso e distribuzione",
                 "moduli": ["listino", "ordini_clienti", "consegne", "magazzino", "ordini_fornitori"]},
    "alimentari": {"gruppo": "Commercio", "nome": "Alimentari",
                   "moduli": ["incassi", "magazzino", "ordini_fornitori", "haccp", "turni"]},
    "ottici": {"gruppo": "Commercio", "nome": "Ottici",
               "moduli": ["agenda", "magazzino", "garanzie", "ordini_clienti", "incassi"]},
    "ecommerce": {"gruppo": "Commercio", "nome": "E-commerce",
                  "moduli": ["ordini_clienti", "magazzino", "assistenza", "garanzie", "recensioni"]},
    "negozi": {"gruppo": "Commercio", "nome": "Altri negozi",
               "moduli": ["incassi", "magazzino", "listino", "ordini_fornitori"]},
    # Ristorazione e ospitalita'
    "ristoranti": {"gruppo": "Ristorazione e ospitalità", "nome": "Ristoranti e pizzerie",
                   "moduli": ["prenotazioni", "menu", "food_cost", "haccp", "turni", "incassi", "ordini_fornitori", "recensioni"]},
    "bar": {"gruppo": "Ristorazione e ospitalità", "nome": "Bar",
            "moduli": ["incassi", "magazzino", "haccp", "turni", "ordini_fornitori"]},
    "catering": {"gruppo": "Ristorazione e ospitalità", "nome": "Catering ed eventi",
                 "moduli": ["ordini_clienti", "menu", "food_cost", "haccp", "turni", "agenda"]},
    "ospitalita": {"gruppo": "Ristorazione e ospitalità", "nome": "Hotel, B&B, agriturismi",
                   "moduli": ["prenotazioni", "ospiti", "turni", "incassi", "recensioni"]},
    # Benessere e salute
    "parrucchieri": {"gruppo": "Benessere e salute", "nome": "Parrucchieri e barbieri",
                     "moduli": ["agenda", "incassi", "magazzino", "turni", "recensioni"]},
    "estetisti": {"gruppo": "Benessere e salute", "nome": "Estetisti",
                  "moduli": ["agenda", "abbonamenti", "incassi", "magazzino", "recensioni"]},
    "palestre": {"gruppo": "Benessere e salute", "nome": "Palestre",
                 "moduli": ["abbonamenti", "corsi", "turni", "incassi"]},
    "studi_medici": {"gruppo": "Benessere e salute", "nome": "Studi medici, dentisti, fisioterapisti",
                     "moduli": ["agenda", "pazienti_agenda", "documenti_modelli", "turni"]},
    "veterinari": {"gruppo": "Benessere e salute", "nome": "Veterinari",
                   "moduli": ["agenda", "pazienti_agenda", "magazzino", "turni"]},
    # Professioni
    "commercialisti": {"gruppo": "Professioni", "nome": "Commercialisti",
                       "moduli": ["pratiche", "parcelle", "documenti_modelli", "antiriciclaggio", "canoni"]},
    "consulenti_lavoro": {"gruppo": "Professioni", "nome": "Consulenti del lavoro",
                          "moduli": ["pratiche", "parcelle", "documenti_modelli", "antiriciclaggio", "canoni"]},
    "avvocati": {"gruppo": "Professioni", "nome": "Avvocati",
                 "moduli": ["pratiche", "parcelle", "documenti_modelli", "agenda", "antiriciclaggio"]},
    "tecnici": {"gruppo": "Professioni", "nome": "Architetti, geometri, ingegneri",
                "moduli": ["progetti", "pratiche", "cantieri", "sopralluoghi", "parcelle"]},
    "immobiliari": {"gruppo": "Professioni", "nome": "Agenzie immobiliari",
                    "moduli": ["immobili", "vendite", "agenda", "documenti_modelli", "antiriciclaggio"]},
    "assicurazioni": {"gruppo": "Professioni", "nome": "Assicurazioni",
                      "moduli": ["polizze", "vendite", "agenda"]},
    # Servizi
    "informatica": {"gruppo": "Servizi", "nome": "Informatica e sviluppo",
                    "moduli": ["code", "progetti", "assistenza", "canoni"]},
    "marketing": {"gruppo": "Servizi", "nome": "Agenzie di marketing e comunicazione",
                  "moduli": ["progetti", "recensioni", "vendite", "canoni"]},
    "fotografi": {"gruppo": "Servizi", "nome": "Fotografi e video",
                  "moduli": ["agenda", "progetti", "documenti_modelli", "vendite"]},
    "eventi": {"gruppo": "Servizi", "nome": "Organizzazione eventi e matrimoni",
               "moduli": ["progetti", "agenda", "ordini_fornitori", "vendite", "documenti_modelli"]},
    "formazione": {"gruppo": "Servizi", "nome": "Scuole e formazione",
                   "moduli": ["corsi", "agenda", "vendite", "documenti_modelli"]},
    "tipografie": {"gruppo": "Servizi", "nome": "Tipografie e stampa",
                   "moduli": ["ordini_clienti", "produzione", "listino", "magazzino"]},
    # Produzione e agricoltura
    "produzione": {"gruppo": "Produzione e agricoltura", "nome": "Laboratori e produzione",
                   "moduli": ["produzione", "magazzino", "ordini_clienti", "ordini_fornitori", "turni"]},
    "agricoltura": {"gruppo": "Produzione e agricoltura", "nome": "Aziende agricole e cantine",
                    "moduli": ["campi", "vendite", "magazzino", "mezzi"]},
    # Associazioni
    "associazioni": {"gruppo": "Associazioni", "nome": "Associazioni e sport",
                     "moduli": ["soci_quote", "corsi", "verbali", "documenti_modelli"]},
    # Su misura
    "altro": {"gruppo": "Altro", "nome": "Altro (lo descrivo io)", "moduli": []},
}

TIPI_CAMPO = {"testo", "testo_lungo", "numero", "euro", "data", "data_ora", "scelta", "telefono", "email",
              "foto", "firma", "spunta", "rif", "persona"}


def moduli_del_settore(settore: str) -> list[str]:
    """I moduli di partenza di un settore: quelli di sempre piu' quelli del mestiere, senza doppioni."""
    s = SETTORI.get(settore) or SETTORI["altro"]
    return list(dict.fromkeys([*SEMPRE, *s["moduli"], *BASE]))


def descrizione_modulo(mid: str, settore: str = "") -> tuple[str, list[str]]:
    """(descrizione, esempi): a chi lavora senza preventivi non se ne parla."""
    if mid == "fatture" and settore in team_mestieri.SENZA_PREVENTIVI:
        return "Fatture, incassi e solleciti, con PDF e file per la fattura elettronica.", ["Fai una fattura a Rossi per la cena di ieri" if settore in ("ristoranti", "bar") else "Fai una fattura a Rossi", *MODULI[mid]["esempi"][1:]]
    return MODULI[mid]["descrizione"], MODULI[mid].get("esempi", [])


def nome_modulo(mid: str, settore: str = "") -> str:
    """«Preventivi e fatture», ma solo «Fatture» per chi lavora senza preventivi (ristoranti, bar, negozi…)."""
    return "Fatture" if mid == "fatture" and settore in team_mestieri.SENZA_PREVENTIVI else MODULI[mid]["nome"]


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
