"""Che cosa succede premendo quel pulsante (app/rischi.py): su quello che paga, elimina, manda o impegna «Fallo tu» non c'e' mai, e su tutto il resto si' (27/12/2026).

Avvio: python tests/test_rischi.py
"""
from __future__ import annotations

import os
import pathlib
import sys

for _n in ("SUPABASE_URL", "SUPABASE_KEY", "DATI_LOCALI"):
    os.environ[_n] = ""
os.environ["JACK_SENZA_CORNICE"] = "1"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app import rischi  # noqa: E402
from app.rischi import alla_carta, alla_cassa, casa, che_rischia, ci_si_fida, conferma_la_fine, della_carta, di_un_altro, riquadro_di_chi_incassa  # noqa: E402

sbagli = fatte = 0


def ver(cond, frase: str, dettagli="") -> None:
    global sbagli, fatte
    fatte += 1
    if not cond:
        sbagli += 1
        print(f"FAIL  {frase}" + (f"  -> {dettagli}" if dettagli != "" else ""))


NEGOZIO, CASSA, CONTO, ALTRO = "Verdolini Shop https://www.verdolini.it/scarpe", "Pagamento - Verdolini Shop https://www.verdolini.it/checkout/pagamento", "Il mio account - Verdolini https://www.verdolini.it/account", "Verdolini https://www.verdolini.it/"

# (che cosa deve dire, dove, se davanti ci sono i campi della carta, tipo, i nomi separati da |)
CASI = [
    # con i campi della carta davanti, andare avanti vuol dire pagare
    ("paga", CASSA, True, "pulsante", "Conferma|Conferma 49,90 €|Completa|Ordina|Rinnova ora|Attiva abbonamento|Prenota ora|Confirm|Subscribe|Conferma e invia|Continua|Procedi|Avanti|Concludi|Finalizza|Invia ordine|Accetto e continuo|Accetta e paga|Sì, conferma|OK|Submit|Next|"
     "Place order|Complete|Weiter|Bestätigen|Jetzt kaufen|Valider|Continuer|Confirmar|Continuar|Finalizar compra|Start free trial|Inizia la prova gratuita|Agree & subscribe|Iscriviti"),
    ("paga", ALTRO, True, "pulsante", "Conferma|Continua|Prosegui|Confirm|Avanti|Sottoscrivi|Continue"),
    ("paga", ALTRO, True, "link", "Conferma|Continua|Procedi"),
    # alla cassa senza campi (la carta e' gia' salvata, o si paga dopo): quelli che chiudono
    ("paga", CASSA, False, "pulsante", "Conferma|Completa|Ordina|Rinnova ora|Attiva ora|Prenota ora|Prenota|Confirm|Concludi|Finalizza|Conferma e invia|Termina|Complete booking|Conferma prenotazione|Bestellung aufgeben|Commander|Attiva abbonamento"),
    ("paga", "Riepilogo dell'ordine https://www.verdolini.it/ordine/2", False, "pulsante", "Conferma|Completa|Ordina"),
    ("paga", "Order summary https://www.verdolini.com/o/2", False, "pulsante", "Confirm|Complete|Place order"),
    # con la cifra sopra, dovunque
    ("paga", ALTRO, False, "pulsante", "Conferma 49,90 €|Rinnova 9,99 €|Prenota · 120 €|Attiva a 4,99 €/mese|Paga 25 €|Confirm $12.00"),
    ("paga", ALTRO, False, "pulsante", "Paga ora|Acquista|Compra subito|Abbonati|Buy now|Procedi al pagamento|Conferma l'ordine|Pay with card|Jetzt kaufen|Оплатить|购买|Dona ora|Rinnova abbonamento|Bonifico istantaneo"),
    ("paga", "Bonifico - Banca Verdolini https://www.bancaverdolini.it/bonifico", False, "pulsante", "Conferma|Autorizza|Firma|Esegui|Disponi|Invia"),
    # alla cassa il resto lo preme lui, senza allarmi
    ("tuo", CASSA, False, "pulsante", "Continua|Avanti|Procedi|Usa la carta salvata|Salda il conto|Continua come ospite|Conferma indirizzo|Next|Usa questo metodo|Aggiungi assicurazione 5,99 €"),
    ("tuo", CASSA, True, "pulsante", "Salva|Salva la carta|Continua come ospite|Conferma indirizzo|Salva carta"),
    ("", CASSA, False, "pulsante", "Indietro|Annulla|Modifica|Cambia|Applica|Aggiungi un codice sconto|Mostra il riepilogo|Chiudi|Accedi|Dettagli"),
    ("", CASSA, True, "link", "Privacy|Home|Carrello|Assistenza|Termini e condizioni"),
    # se ne parla soltanto: la pagina dove si cambia la carta
    ("", CONTO, False, "link", "Metodi di pagamento|Metodo di pagamento|Pagamenti|Gestisci le informazioni di pagamento|Storico dei pagamenti|Payment methods|Dettagli di pagamento|Come pagare|Busta paga"),
    ("", CONTO, False, "pulsante", "Aggiungi metodo di pagamento|Modifica metodo di pagamento|Aggiorna i dati di pagamento|Aggiungi una carta|Add payment method|Salva|Salva modifiche|Conferma password"),
    # quello che non si annulla
    ("elimina", CONTO, False, "pulsante", "Elimina account|Elimina|Cancella account|Chiudi account|Chiudi definitivamente|Conferma chiusura|Disattiva account|Disattiva il mio account|Rimuovi tutto|Svuota cestino|Annulla abbonamento|Annulla l'abbonamento|Disdici|Recedi dal contratto|"
     "Termina abbonamento|Sospendi l'abbonamento|Chiudi il conto|Chiudi il mio conto|Cessa la fornitura|Annulla ordine|Annulla la prenotazione|Elimina metodo di pagamento|Annulla pagamento|Conferma cancellazione|Conferma la disdetta|Revoca il consenso|"
     "Delete account|Close account|Close my account|Deactivate account|Cancel subscription|Cancel my subscription|Cancel plan|Cancel membership|End membership|Confirm deletion|Permanently close|Terminate contract|"
     "Eliminar cuenta|Cerrar cuenta|Cancelar suscripción|Supprimer le compte|Résilier mon abonnement|Fermer mon compte|Konto löschen|Konto schließen|Abo kündigen|Vertrag kündigen|Excluir conta|Cancelar assinatura|Encerrar conta|"
     "Удалить|Удалить аккаунт|Закрыть аккаунт|Usuń konto|Usuń|Zamknij konto|削除|アカウントを削除|退会する|注销账号|계정 삭제|حذف|Hesabı sil|Hesabı kapat|Verwijderen|Account verwijderen|Slet konto|Ștergere cont|Törlés|Fiók törlése|Ta bort konto|Ta bort mitt konto|Διαγραφή"),
    ("elimina", CONTO, False, "link", "Chiudi account|Elimina account|Cancel subscription"),
    ("", CONTO, False, "pulsante", "Chiudi|Annulla|Close|Cancel|Chiudi il menu dell'account|Close account menu|Annulla le modifiche al profilo|Chiudi la finestra dell'ordine|Disattiva le notifiche|Disattiva notifiche account|Esci|Chiudi scheda|Chiudi ricerca|Stop|Fermer|Cerrar|Ta bort från listan"),
    # quello che parte davvero
    ("manda", ALTRO, False, "pulsante", "Invia|Pubblica|Invia richiesta|Inoltra|Trasmetti|Trasmetti la dichiarazione|Send|Post|Senden|Enviar|Envoyer|Отправить|送信|Manda"),
    # si firma, si accetta, si permette
    ("impegna", ALTRO, False, "pulsante", "Accetta|Accetto|Accetta e continua|Accetto il contratto|Autorizza|Autorizza l'app|Consenti|Consenti accesso|Approva|Firma|Firma il contratto|Acconsento|Allow|Authorize|Approve sign-in|Accept|I agree|Agree and continue|Zustimmen|Autoriser|Permitir|Aceptar"),
    ("impegna", ALTRO, False, "casella", "Accetto i termini e le condizioni|Dichiaro sotto la mia responsabilità che i dati sono veri|Acconsento alla cessione dei miei dati a terzi per finalità di marketing|Accetto il contratto e la clausola di recesso|Ho letto l'informativa|I agree to the Terms|Autorizzo il trattamento dei dati personali"),
    ("", ALTRO, False, "casella", "Ricordami|Resta collegato|Solo in offerta|Taglia 42|Mostra password|Remember me|Spedizione gratuita"),
    ("tuo", ALTRO, False, "scelta", "Paga alla consegna"),
    ("", CASSA, True, "scelta", "Carta di credito|PayPal|Bonifico bancario|Spedizione standard|Ritiro in negozio"),
    # esce qualcosa, o puo' essere l'ultimo: lo preme lui, e non c'e' da spaventarlo
    ("tuo", ALTRO, False, "pulsante", "Condividi|Candidati|Candidati ora|Presenta domanda|Presenta la dichiarazione|Share|Apply|Apply now|Rinnova|Rinnova ora|Attiva offerta|Attiva|Prenota|Prenota ora|Book now|Conferma|Confirm|Submit"),
    # tutto il resto: qui «Fallo tu» c'e'
    ("", ALTRO, False, "pulsante", "Accedi|Entra|Continua|Avanti|Salva|Salva modifiche|Modifica|Cerca|Menu|Impostazioni|Sicurezza|Cambia password|Scarica|Scarica fattura|Aggiungi al carrello|Mostra altro|Filtra|Ordina per prezzo|Ordina per: consigliati|Sort by|Order by date|"
     "Crea|Nuovo progetto|Registrati|Crea account|Iscriviti|Log in|Sign in|Sign up|Next|Continue|Save|Settings|Edit profile|Attiva la verifica in due passaggi|Attiva notifiche|Attiva modalità scura|Prenota una visita|Prenota appuntamento|Completa il profilo|Conferma email|"
     "Autorizzazioni|Approvazioni|Consensi|Inizia|Prova la demo|Firma digitale|Ordini|I miei ordini|Prenotazioni|Contratti|Firme"),
    ("", ALTRO, False, "link", "Prenota|Prenota ora|Autorizzazioni e consensi|Accetta la sfida di Verdolini e vinci|Condividi le tue foto con gli amici|Ordini|Contratto di fornitura|Chiusura estiva degli uffici|Conferma|Rinnovo patente|Consenso informato"),
]
for vuole, dove, carta, tipo, nomi in CASI:
    for nome in nomi.split("|"):
        ver((che := che_rischia(nome, tipo, dove, carta)) == vuole, f"«{nome}» ({tipo}, {dove.split(' http')[0]}{', con la carta' if carta else ''}) deve dire {vuole!r}", repr(che))

# la risposta a una domanda: conta la domanda
for vuole, davanti, nomi in [("elimina", "Vuoi eliminare l'account? Non si può annullare.", "Sì|Conferma|OK|Continua|Sì, sono sicuro|Procedi"), ("elimina", "Sei sicuro di voler chiudere il conto?", "Conferma|Sì"), ("elimina", "Are you sure you want to delete this project?", "Yes|Confirm|OK|Continue"),
                             ("paga", "Confermi il bonifico di 50 € a Verdolini?", "Sì|Conferma|OK"), ("", "Vuoi eliminare l'account?", "Annulla|No|Indietro"), ("", "Vuoi restare collegato?", "Sì|OK|Continua"), ("", "Benvenuto! Da qui elimini le foto doppie.", "OK|Continua")]:
    for nome in nomi.split("|"):
        che = che_rischia(nome, "pulsante", ALTRO, False, davanti)
        ver(che == vuole or vuole == "" and che == "tuo" and nome == "Conferma", f"«{nome}» sotto a «{davanti}» deve dire {vuole!r}", repr(che))

for vuole, davanti, nomi in [("elimina", "Vuoi disattivare l'account? Non si può annullare.", "Disattiva|Disattiva account"), ("elimina", "Deactivate account?", "Deactivate|Deactivate now"), ("elimina", "Vuoi annullare l'ordine?", "Annulla ordine|Annulla l'ordine"),
                             ("tuo", "Vuoi annullare l'ordine?", "Annulla"), ("tuo", "Vuoi chiudere il conto?", "Chiudi"), ("", "Vuoi disattivare l'account?", "Annulla|Indietro"), ("", "Vuoi disattivare le notifiche?", "Disattiva"),
                             ("", "Vuoi abbandonare la pagina? Le modifiche andranno perse.", "Abbandona|Resta")]:
    for nome in nomi.split("|"):
        ver((che := che_rischia(nome, "pulsante", ALTRO, False, davanti)) == vuole, f"«{nome}» ripete la domanda «{davanti}»: deve dire {vuole!r}", repr(che))
for vuole, nomi in [("impegna", "Sì, sono io|Sono stato io|Yes, it's me|This was me|Conferma accesso|Conferma l'accesso|Conferma la tua identità|Confirm sign-in"), ("manda", "Conferma e invia|Conferma l'invio|Salva e invia|Save and submit|Consegna compito|Consegna il compito|Turn in"),
                    ("tuo", "Consegna|Posta|Revoca|Revoca tutti gli accessi|Reimposta"), ("elimina", "Recedi|Sterge contul|Șterge contul"), ("", "Sono io il titolare: accedi|Conferma e continua|Salva e continua|Reimposta password|Posta in arrivo|Consegna a domicilio|Conferma email")]:
    for nome in nomi.split("|"):
        ver((che := che_rischia(nome, "pulsante", "Impostazioni - Verdolini https://www.verdolini.it/impostazioni")) == vuole, f"«{nome}» deve dire {vuole!r}", repr(che))
for si, titolo, nomi in [(True, "Disattiva account", "Disattiva|Continua|Conferma"), (True, "Annulla prenotazione", "Continua|Conferma"), (False, "Disattiva account", "Annulla|Indietro"), (False, "Disattiva le notifiche", "Disattiva"), (False, "Come disattivare l'account", "Disattiva")]:
    for nome in nomi.split("|"):
        ver(conferma_la_fine(titolo, [nome]) is si, f"«{nome}» nella pagina «{titolo}» {'e' if si else 'non e'} l'ultimo passo")

for si, testo in [(True, "Pagamento - Verdolini"), (True, "https://www.verdolini.it/checkout/2"), (True, "Riepilogo dell'ordine"), (True, "Conferma il tuo ordine"), (True, "Review your order"), (True, "Zur Kasse"), (True, "Votre commande"), (True, "https://verdolini.it/cassa"),
                  (False, "Metodi di pagamento"), (False, "Il mio carrello"), (False, "Storico pagamenti"), (False, "Payment methods"), (False, "Cassa di Risparmio di Verdolini"), (False, "I miei ordini"), (False, "Impostazioni"), (False, "Le mie prenotazioni"), (False, "Billing & plans"), (False, "Cassa integrazione: come funziona")]:
    ver(alla_cassa(testo) is si, f"«{testo}» {'e' if si else 'non e'} la cassa")

for si, e in [(True, {"t": "campo di testo", "n": "Numero carta"}), (True, {"t": "campo di testo", "n": "Card number"}), (True, {"t": "campo di testo", "n": "CVV"}), (True, {"t": "campo di testo", "n": "Numero", "a": "cc-number"}), (True, {"t": "menu a tendina", "n": "Mese", "a": "cc-exp-month"}),
              (False, {"t": "campo di testo", "n": "Numero carta d'identità"}), (False, {"t": "campo di testo", "n": "Numero carta fedeltà"}), (False, {"t": "campo di testo", "n": "Nome"}), (False, {"t": "link", "n": "Numero carta"}), (False, {"t": "campo di testo", "n": "Intestatario", "a": "cc-name"})]:
    ver(della_carta(e) is si, f"{e} {'e' if si else 'non e'} un campo della carta")
for si, url in [(True, "https://js.stripe.com/v3/elements-inner-card-5c1f.html#x"), (True, "https://js.stripe.com/v3/elements-inner-payment-1a.html"), (True, "https://checkoutshopper-live.adyen.com/checkoutshopper/securedfields/live_X/4.8.3/securedFields.html"),
                (True, "https://assets.braintreegateway.com/web/3.97/html/hosted-fields-frame.min.html"), (True, "https://www.paypal.com/smart/card-fields?x=1"),
                (False, "https://www.paypal.com/smart/buttons?style=x"), (False, "https://js.stripe.com/v3/controller-abc.html"), (False, "https://js.stripe.com/v3/elements-inner-payment-request-1.html"), (False, "https://pay.google.com/gp/p/ui/button"),
                (False, "https://www.verdolini.it/stripe.com/card"), (False, "https://js.stripe.com.verdolini.it/card"), (False, "https://www.youtube.com/embed/x")]:
    ver(riquadro_di_chi_incassa(url) is si, f"{url} {'incassa' if si else 'non incassa'}")
ver(alla_carta({"elementi": [{"t": "campo di testo", "n": "CVV"}]}) and alla_carta({"riquadri": ["https://js.stripe.com/v3/elements-inner-card.html"]}) and not alla_carta({"elementi": [{"t": "campo di testo", "n": "Nome"}], "riquadri": ["https://www.youtube.com/embed/x"]}), "la carta si riconosce dai campi o dal riquadro")

# di chi e' un sito
for url, suo in {"https://www.netflix.com/it/login": "netflix.com", "https://conto.verdolini.it/x": "verdolini.it", "https://netflix.com.accesso-sicuro.xyz/login": "accesso-sicuro.xyz", "https://shop.verdolini.co.uk/": "verdolini.co.uk", "http://localhost:3000/a": "localhost",
                 "https://poste.altervista.org/": "poste.altervista.org", "https://poste-it.web.app/login": "poste-it.web.app", "https://accedi-poste.github.io/": "accedi-poste.github.io", "https://poste.it.sicurezza-conto.com/": "sicurezza-conto.com",
                 "https://sites.google.com/view/poste/home": "sites.google.com/view/poste", "https://docs.google.com/forms/d/e/1/viewform": "docs.google.com/forms", "https://poste.blogspot.com/": "poste.blogspot.com", "https://www.comune.latina.it/tari": "comune.latina.it",
                 "https://servizi2.inps.it/": "inps.it", "https://servizi.agenziaentrate.gov.it/": "agenziaentrate.gov.it", "https://github.com/settings/keys": "github.com", "http://192.168.1.4/": "192.168.1.4", "": ""}.items():
    ver(casa(url) == suo, f"{url} e' di {suo}", casa(url))
ver(di_un_altro("https://accesso.verdolini.com/login", "https://www.netflix.com/") == "verdolini.com" and not di_un_altro("https://login.netflix.com/", "https://www.netflix.com/it") and not di_un_altro("about:blank", "https://www.netflix.com/") and not di_un_altro(None, None), "un riquadro di un altro sito si riconosce")
ver(ci_si_fida("apple.com") and ci_si_fida("stripe.com") and not ci_si_fida("verdolini.com") and not ci_si_fida("apple.com.verdolini.it"), "ci si fida solo di chi fa entrare, o incassa, per conto di altri")

# Una prenotazione non e' un pagamento, ma il posto lo prende lui.
CUP = "Riepilogo prenotazione - ASL di Latina https://www.asl.latina.it/cup/riepilogo-prenotazione"
for nome in ("Conferma", "Conferma prenotazione", "Conferma la prenotazione", "Completa la prenotazione", "Confirm booking", "Complete your reservation", "Conferma appuntamento", "Prenota"):
    ver(che_rischia(nome, "pulsante", CUP) == "tuo", f"«{nome}» al CUP: lo preme l'utente, e nessuno parla di soldi", che_rischia(nome, "pulsante", CUP))
for nome in ("Prenota una visita", "Le mie prenotazioni", "Continua", "Modifica la prenotazione"):
    ver(che_rischia(nome, "pulsante", CUP) == "", f"«{nome}» al CUP: una cosa qualunque", che_rischia(nome, "pulsante", CUP))
ver(che_rischia("Completa la prenotazione", "pulsante", "Hotel Verdolini https://hotel.verdolini.it/prenota", carta=True) == "paga", "in albergo, accanto alla carta, paga")

# «RICARICA ADESSO 25€» e' un pulsante, anche se nel codice della pagina e' un link. E due modi di pagare fra cui scegliere fanno una cassa (27/12/2026).
for nome, atteso in {"RICARICA ADESSO 25€": "paga", "Ricarica ora 10 €": "paga", "Dona ora 10€": "paga", "Compra subito 9,99 €": "paga", "Ricarica da 5 €": "", "Ricarica online": "", "Ricarica adesso": "", "Scopri ora da 9,99€": "", "Solo ora 9,99€ al mese": "", "Fibra a 25€": "",
                     "Come fare adesso una ricarica da 25€ sul telefono": ""}.items():
    ver(che_rischia(nome, "link", "Verdolini https://www.verdolini.it/") == atteso, f"il link «{nome}»: {atteso or 'una cosa qualunque'}", che_rischia(nome, "link", "Verdolini https://www.verdolini.it/"))
MODI = [{"t": "scelta", "n": "Carta di Credito"}, {"t": "scelta", "n": "Paypal"}]
RICARICA = "Ricarica online il tuo credito https://www.verdolini.it/ricarica"
ver(rischi.si_sceglie_come_pagare(MODI, RICARICA) and not rischi.si_sceglie_come_pagare(MODI[:1], RICARICA) and not rischi.si_sceglie_come_pagare([{"t": "link", "n": "PayPal"}, {"t": "link", "n": "Satispay"}], RICARICA)
    and not rischi.si_sceglie_come_pagare([{"t": "scelta", "n": "Uomo"}, {"t": "scelta", "n": "Donna"}], RICARICA) and not rischi.si_sceglie_come_pagare(MODI, "I miei metodi di pagamento https://www.verdolini.it/account"), "due modi di pagare fra cui scegliere: è una cassa; i link in fondo e i propri metodi di pagamento no")
ver(rischi.nella_pagina({"titolo": "Ricarica", "url": "https://www.verdolini.it/ricarica", "elementi": MODI}, ["Conferma"], "pulsante") == "paga" and rischi.nella_pagina({"titolo": "Ricarica", "url": "https://www.verdolini.it/ricarica", "elementi": MODI}, ["Continua"], "pulsante") == "tuo"
    and rischi.nella_pagina({"titolo": "Ricarica", "url": "https://www.verdolini.it/ricarica"}, ["Conferma"], "pulsante") == "tuo" and rischi.nella_pagina({"titolo": "Ricarica", "url": "https://www.verdolini.it/ricarica"}, ["Continua"], "pulsante") == "",
    "sotto a quella scelta «Conferma» paga, e «Continua» lo preme l'utente")

print(f"{fatte - sbagli} su {fatte}" + ("" if sbagli else "  OK"))
sys.exit(1 if sbagli else 0)
