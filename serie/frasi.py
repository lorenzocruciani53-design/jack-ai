import sys, os, pathlib; sys.path.insert(0, ".")
from app import guida as G
p = G.piano
male = ["Pagamento non completato", "Il pagamento non è stato completato", "Ordine non completato", "Ordine non confermato", "Messaggio non inviato", "Il messaggio non è stato inviato", "Richiesta non inviata", "La richiesta non è stata inviata", "Domanda non inviata", "Modifiche non salvate", "Le modifiche non sono state salvate", "Nessuna modifica salvata", "Prenotazione non confermata", "Prenotazione non completata", "Pagamento non ricevuto", "Pagamento annullato", "Ordine annullato", "Ordine cancellato", "Transazione non completata", "Transazione annullata", "Operazione annullata", "Operazione non completata", "Abbonamento non attivato", "Abbonamento non disdetto", "Account non eliminato", "Email non inviata", "Codice non inviato", "Carta non aggiunta", "File non inviato", "Payment not completed", "Your order was not completed", "Your message was not sent", "Message not sent", "Changes not saved", "Payment cancelled", "Order cancelled", "Transaction cancelled", "Your payment has been cancelled", "Bonifico annullato", "Ricarica non completata", "Non hai completato il pagamento", "L'ordine non è ancora confermato", "In attesa: pagamento non ancora completato", "Pagamento scaduto: ordine annullato", "Sessione scaduta, ordine cancellato", "Pagamento non eseguito", "Il pagamento non è andato a buon fine", "Nessun pagamento effettuato", "Pagamento non andato a buon fine", "Payment declined"]
bene = ["Pagamento riuscito", "Pagamento effettuato", "Il pagamento è andato a buon fine", "Bonifico eseguito", "Ordine confermato", "Ordine n. 12 ricevuto", "Domanda n. 401 inviata correttamente", "Modifiche salvate", "Password aggiornata", "Preferenze salvate", "Messaggio inviato", "Iscrizione completata. Non riceverai altre email", "Payment successful", "Thank you for your order", "Your changes have been saved", "Grazie per il tuo ordine", "Prenotazione confermata"]
async def niente(*a, **k): return "no"
class V: avvisi = []; titolo = capo = ""; url = "x"; davanti = ""; voci = []
def dice(frase, vuole="pagare l'ordine"):
    g = G.Guida(G.Mani(niente, niente, niente, niente, lambda x: None), G.Richiesta("guida", vuole), "it", ("prova", "c"))
    g.fatti = [G.Passo(fai="guarda", testo="x", cosa="ai", url="x")]
    f = g.arrivata(V(), [f"si legge in piu': «{frase}»"])
    return bool(f)
print("no preso per si':", len(q := [f for f in male if dice(f)]), "su", len(male), q[:60]); print("si' non capito:", [f for f in bene if not dice(f)])
