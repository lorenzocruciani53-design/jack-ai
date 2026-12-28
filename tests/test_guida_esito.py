"""Dopo un passo della guida: e' fatta, manca ancora qualcosa, o il sito ha detto di no? (app/guida_esito.py, e come lo usa app/guida.py). Il sito e l'AI sono finti.

    python tests/test_guida_esito.py
"""
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for riga in (ROOT / ".env").read_text(encoding="utf-8").splitlines() if (ROOT / ".env").exists() else ():
    if "=" in riga and not riga.lstrip().startswith("#"):
        os.environ[riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1")

from app import guida as G, guida_esito as E  # noqa: E402
from sito_guida import MENU, NEGOZIO, Sito, campo, cosa, link, puls, scegli  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"))


def coppie(testo):
    return [(o.strip(), r.strip()) for riga in testo.strip().splitlines() for o, _, frasi in [riga.partition(": ")] for r in frasi.split(" | ")]


# ------------------------------------------------------------------ che cosa scrive il sito, e che cosa voleva lui
FATTA = """
disdire l'abbonamento: Abbonamento disdetto | Il tuo abbonamento è stato annullato. Potrai guardare fino al 3 marzo | Il tuo abbonamento è stato disdetto il 27 dicembre 2026 | Disdetta confermata | La disdetta è stata registrata | Richiesta di disdetta ricevuta | Abbonamento annullato. Ci dispiace vederti andare! Perché te ne vai? | Your subscription has been cancelled | Operazione completata | Il tuo abbonamento non si rinnoverà | Il rinnovo automatico è stato disattivato | Cancellazione avvenuta con successo | Iscrizione disdetta
eliminare l'account: Account eliminato | Il tuo account è stato eliminato definitivamente | Your account has been deleted | Richiesta di cancellazione presa in carico
annullare l'ordine: Ordine annullato | Il tuo ordine è stato annullato | Annullamento confermato | Order cancelled
bloccare la carta: Carta bloccata | La tua carta è stata bloccata | Carta bloccata con successo | Blocco effettuato
disiscrivermi dalla newsletter: Non riceverai più le nostre email | Ti abbiamo disiscritto | Sei stato rimosso dalla lista | You have been unsubscribed | Preferenze salvate | Non sei più iscritto alla newsletter | You will no longer receive our emails
disattivare le notifiche: Notifiche disattivate | Impostazioni salvate
non ricevere più email promozionali: Le tue preferenze sono state aggiornate
cambiare la password: Password aggiornata | La password è stata cambiata | Password cambiata con successo | Your password has been changed | Modifiche salvate | Contraseña actualizada
attivare le notifiche: Notifiche attivate | Impostazioni salvate
attivare la verifica in due passaggi: Verifica in due passaggi attivata
accedere: Benvenuta Marta | Accesso effettuato
iscrivermi alla newsletter: Grazie per esserti iscritto, ti abbiamo mandato una mail di benvenuto | Sei iscritto
registrarsi: Benvenuto Piero
scrivere al venditore: Messaggio inviato
cambiare il medico: Richiesta inviata
inviare una mail: Email inviata
fare un reso: Richiesta di reso inviata.
pubblicare l'annuncio: Annuncio pubblicato. Vuoi metterne un altro?
comprare un libro: Il tuo ordine è stato confermato
prenotare una visita: Prenotazione confermata!
spostare la visita: Il tuo appuntamento è stato spostato al 3 marzo
lasciare una recensione: Grazie per la tua recensione
aggiungere un indirizzo: Indirizzo aggiunto
caricare un documento: Documento caricato
recuperare la password dimenticata: Ti abbiamo inviato un link per reimpostare la password
scaricare i miei dati: Richiesta ricevuta: ti scriviamo quando è pronto
mandare l'autolettura: Lettura inviata correttamente
sbloccare la carta: Carta sbloccata
contattare l'assistenza: Grazie per averci contattato
cancellare la prenotazione: La tua prenotazione è stata cancellata | Prenotazione annullata correttamente. Ti rimborseremo entro 14 giorni | Il soggiorno è stato cancellato
disattivare il rinnovo automatico: Rinnovo automatico disattivato | Auto-renew is now disabled
chiudere il conto: Abbiamo ricevuto la tua richiesta di chiusura | Il conto è stato chiuso
cancellare la cronologia: Cronologia cancellata
eliminare un annuncio: Annuncio eliminato | L'annuncio è stato rimosso
togliere una carta: Carta rimossa | Metodo di pagamento eliminato
scollegare un dispositivo: Dispositivo scollegato | Il dispositivo è stato rimosso dal tuo account
smettere di seguire una pagina: Non segui più questa pagina
cambiare il numero di telefono: Numero di telefono aggiornato | Il tuo numero è stato modificato con successo
cambiare l'indirizzo di spedizione: Indirizzo salvato | Il tuo nuovo indirizzo è stato salvato
cambiare il nome utente: Profilo aggiornato
cambiare la foto del profilo: Foto del profilo aggiornata | Immagine caricata
cambiare l'email: Indirizzo email modificato | Your email address has been updated
aggiungere una carta: Carta aggiunta | Metodo di pagamento aggiunto
aggiungere al carrello: Aggiunto al carrello
prenotare un tavolo: La tua prenotazione è confermata | Prenotazione effettuata
segnalare un problema: Grazie per la segnalazione | Segnalazione inviata
candidarmi per un lavoro: Candidatura inviata
creare una playlist: Playlist creata
attivare il wifi calling: Servizio attivato
rinnovare la tessera: La tessera è stata rinnovata
pagare il bollo: Pagamento effettuato
pagare l'ordine: Pagamento effettuato | Pagamento riuscito | Il pagamento è andato a buon fine | Pagamento accettato | Ordine inoltrato | Pagato | Il tuo ordine è stato preso in carico | Payment received | Order placed | Payment successful | Pago realizado | Paiement effectué | Zahlung erfolgreich | Transazione autorizzata
ordinare le scarpe: Pagamento completato | Ordine ricevuto | Grazie per il tuo acquisto | Thank you for your order | Paiement accepté
mandare un reclamo: Reclamo inoltrato | Message received
fare un bonifico: Bonifico eseguito
cambiare lingua: Impostazioni aggiornate
condividere un documento: Il documento è stato condiviso
invitare un amico: Invito inviato
"""
NON_FATTA = """
disdire l'abbonamento: Ti abbiamo inviato un'email per confermare la disdetta | Prima di andare: ti è stato riservato uno sconto del 50% | Le tue preferenze sui cookie sono state salvate | Le tue preferenze sono state salvate | Il tuo abbonamento è attivo e sarà rinnovato il 3 gennaio | La disdetta non è ancora completata: rispondi a tre domande | Se disdici adesso, gli episodi scaricati saranno cancellati | I tuoi dati sono stati salvati fino al 3 marzo. Vuoi davvero disdire | Sei iscritto dal 2019. Perché vuoi andartene | Grazie per essere un nostro cliente dal 2019 | Benvenuta Marta | Conferma la disdetta | Ti manca un ultimo passo: conferma la disdetta | Motivo della disdetta | Prima della disdetta leggi le condizioni | La disdetta sarà effettiva solo dopo la conferma | Per completare la disdetta premi «Continua» | Disdetta | Sei ancora iscritto al piano Premium | Hai attivato il piano Premium | L'abbonamento è attivato fino al 3 marzo | Operazione non completata | Your subscription has not been cancelled | Disdicendo non riceverai più i nostri contenuti | Dopo la disdetta non riceverai più i nostri contenuti | Il tuo piano è stato modificato | Non è più possibile disdire online | Confermando, non riceverai più le nostre email | Hai scelto di restare: lo sconto è stato applicato | Offerta attivata | Abbonamento rinnovato | Ti chiamiamo noi per confermare
eliminare l'account: Ti abbiamo inviato un'email: apri il link per confermare l'eliminazione | Ti è stata inviata una mail con le istruzioni | Grazie mille, ti abbiamo mandato un'email: apri il link per confermare | Il tuo account sarà eliminato fra 30 giorni se confermi | Il tuo account è stato creato nel 2019 | Non è ancora stato eliminato | Nessun file è stato eliminato | L'account non è stato disattivato | Your account will be deleted after you confirm | Everything will be deleted | All your files will be removed | Scrivi ELIMINA per confermare | Tutti i tuoi dati verranno cancellati | Inserisci la password per continuare | Perché vuoi eliminare il tuo account?
cambiare la password: Per la tua sicurezza ti è stato inviato un avviso | Riceverai una ricevuta via email | Allega la ricevuta di pagamento | Firma il mandato di addebito SEPA | Sei iscritto dal 2019 | Sei registrata con Google | Benvenuta Marta | Grazie per la tua pazienza | Il tuo ordine è stato confermato | Accesso effettuato | Abbiamo aggiornato l'informativa sulla privacy | La password è scaduta | Ti abbiamo mandato un codice | La password deve essere cambiata ogni 90 giorni
annullare l'ordine: Il tuo ordine è stato confermato e non si può più annullare | L'ordine è già stato spedito | Non è stato annullato
bloccare la carta: La carta non è stata bloccata | Vuoi bloccarla davvero | Il tuo account è bloccato. Errore
attivare le notifiche: Notifiche disattivate
iscrivermi alla newsletter: Ti abbiamo inviato un'email per confermare l'iscrizione
cancellare la prenotazione: La cancellazione è gratuita fino al 3 marzo | Prenotazione confermata | Sei sicuro di voler cancellare la prenotazione? | Se cancelli ora riceverai un rimborso del 50%
disattivare il rinnovo automatico: Rinnovo automatico attivato | Il rinnovo automatico è attivo
chiudere il conto: Per chiudere il conto serve il saldo a zero | Il conto verrà chiuso entro 10 giorni dalla conferma
eliminare un annuncio: Annuncio pubblicato | Gli annunci eliminati non si possono recuperare
togliere una carta: Questa carta è collegata a un abbonamento attivo | Carta aggiunta
scollegare un dispositivo: Dispositivo collegato
cambiare l'email: Ti abbiamo inviato un link al nuovo indirizzo | Email già registrata | Questa email è già associata a un altro account
cambiare il numero di telefono: Codice inviato | Password aggiornata il 3 marzo
attivare la verifica in due passaggi: Numero confermato | Ti abbiamo inviato un SMS | La verifica in due passaggi è disattivata
prenotare un tavolo: Tavolo già prenotato | Prenotazione annullata | Hai 5 minuti per completare la prenotazione
fare un reso: Il reso deve essere inviato entro 30 giorni | Articolo consegnato | Reso annullato
segnalare un problema: Grazie per aver scelto Verdolini
pagare l'ordine: Pagamento non completato | Il pagamento non è stato completato | Pagamento annullato | Pagamento rifiutato | Ordine annullato | Payment cancelled | La tua carta è stata rifiutata | Il pagamento non è andato a buon fine | Pagamento in sospeso | Pagamento in elaborazione | Se il pagamento è andato a buon fine riceverai una mail
cambiare la foto del profilo: Pagamento ricevuto | Il tuo ordine è stato inoltrato | Ordine pagato
scrivere al venditore: Message not sent | Messaggio non inviato
"""
male = [x for x in coppie(FATTA) if not E.dice_fatto(x[1], x[0])]
ver(not male, f"{len(coppie(FATTA))} conferme riconosciute", male)
male = [x for x in coppie(NON_FATTA) if E.dice_fatto(x[1], x[0])]
ver(not male, f"{len(coppie(NON_FATTA))} frasi che non dicono che è fatta", male)
ver(E.righe_lette(["comparsi «Seguito»"], []) == ["Seguito"] and E.dice_fatto("Seguito", "seguire il canale") and not E.dice_fatto("Seguito", "smettere di seguire il canale"), "il pulsante «Segui» che diventa «Seguito»")
POSTA = """Ti abbiamo inviato un'email per confermare la disdetta | Ti abbiamo inviato un'email: apri il link per confermare l'eliminazione | Ti è stata inviata una mail con le istruzioni | Controlla la tua email | Check your inbox | We've sent you an email to confirm"""
NIENTE_POSTA = """Scrivi qui la tua email | Per la tua sicurezza ti è stato inviato un avviso via email | Email aggiornata | Non abbiamo inviato nessuna email | Riceverai la ricevuta via email | Email o password errata"""
ver(all(E.nella_posta([x]) for x in POSTA.split(" | ")) and not any(E.nella_posta([x]) for x in NIENTE_POSTA.split(" | ")), "l'ultimo passo è nella posta")
ver(all(E.dice_no(x, "bloccare la carta") for x in ("La carta non è stata bloccata", "Operazione non riuscita", "Qualcosa è andato storto", "Your card could not be blocked", "Non è stato possibile completare l'operazione"))
    and all(E.dice_no(x, "pagare l'ordine") for x in ("Pagamento rifiutato", "Pagamento annullato", "La tua carta è stata rifiutata", "Payment declined", "Transazione negata", "Il pagamento non è andato a buon fine", "Fondi insufficienti", "Sessione scaduta", "Paiement refusé", "Pagamento non completato"))
    and not any(E.dice_no(x, "pagare l'ordine") for x in ("Pagamento riuscito", "Ordine confermato", "Pagamento in elaborazione", "Ordine annullato? Riprova da qui", "Se il pagamento viene rifiutato riprova"))
    and not E.dice_no("Ordine annullato", "annullare l'ordine") and not E.dice_no("Cookie rifiutati", "rifiutare i cookie") and E.dice_no("Message not sent", "scrivere al venditore")
    and not any(E.dice_no(x, "disdire l'abbonamento") for x in ("Non riceverai più le nostre email", "Se l'operazione non è riuscita chiamaci", "Vuoi disdire?", "La tua carta è attiva")), "il sito dice che non è andata")
SI = {"disdire l'abbonamento": "Conferma la disdetta=0 Sì, disdici=0 Continua con la disdetta=0 No grazie, disdici=0 Yes, cancel=0 Cancel subscription=0 Voglio disdire=0 Procedi comunque=1 Procedi=1 Sì, sono sicura=1 Continua=2 "
      "Mantieni l'abbonamento=- Resta con noi=- Continua ad ascoltare=- Sì, voglio restare=- Continua con Google=- Accetta lo sconto=- Conferma e mantieni il piano=- Cancel=- Annulla=- Keep my plan=- No, voglio restare=- Continua gli acquisti=-",
      "annullare l'ordine": "Annulla ordine=0 Sì, annulla l'ordine=0 Conferma=1 Annulla=- Torna indietro=-", "eliminare la foto": "Elimina=0 Cancella=0 OK=1 No=-", "attivare la verifica in due passaggi": "Inizia=2 Non ora=-",
      "pubblicare l'annuncio": "Conferma e pubblica=0 Modifica=-", "scaricare i miei dati": "Richiedi il file=3 Annulla=-"}
male = [(o, n, q) for o, righe in SI.items() for n, q in G.re.findall(r"([^=]+)=(\d|-) ?", righe) if E.dice_si([G.piano(n)], o) != (None if q == "-" else int(q))]
ver(not male and E.dice_si(["ok"], "eliminare la foto", False) is None and E.dice_si(["conferma"], "eliminare la foto", False) == 1, "il pulsante che dice di sì, e mai quello che fa restare", male)


# ------------------------------------------------------------------ dentro la guida
def prova(pagine, inizio, obiettivo, ai=(), **altro):
    sito = Sito(pagine, inizio, ai=ai, **altro)
    return sito, sito.guida(G.Richiesta("guida", obiettivo, se_aperta=True))


def conto(dopo, nome="Disdici abbonamento", titolo="Il mio abbonamento", **altro):
    """La pagina con quel pulsante, e quella che c'e' dopo averlo premuto (allo stesso indirizzo)."""
    return {"p": {"titolo": titolo, "voci": [*MENU, puls(nome)], "va": {nome: ("p2", altro.pop("cambi", []))}}, "p2": {"titolo": titolo, "url": "https://www.verdolini.it/p", "stessa": True, "voci": [*MENU, puls(nome), *dopo], **altro},
            "fine": {"titolo": titolo, "url": "https://www.verdolini.it/p", "stessa": True, "voci": MENU}}


DISDETTO = ("fine", ["la pagina avvisa: «Il tuo abbonamento è stato disdetto»"])
s, fine = prova(conto([puls("Mantieni l'abbonamento"), puls("Conferma la disdetta")], va={"Conferma la disdetta": DISDETTO}), "p", "disdire l'abbonamento")
ver(s.grandi() == ["Clicca «Disdici abbonamento»", "Clicca «Conferma la disdetta»"] and all(a.get("tinta") == G.TUA and "fallo" not in a and a["perche"] == "Premi solo se sei sicuro" for a in s.visti) and fine.testo == "Fatto: il sito dice «Il tuo abbonamento è stato disdetto»." and not s.chieste,
    "«Conferma la disdetta» uscita sotto: è il passo dopo, sempre dell'utente, e solo dopo è fatta", (s.visti, fine))
s, fine = prova(conto([puls("Resta con noi", d=1), puls("Sì, disdici", d=1)], davanti="Vuoi davvero disdire?", coperte=4, va={"Sì, disdici": DISDETTO}), "p", "disdire l'abbonamento")
ver(s.grandi() == ["Clicca «Disdici abbonamento»", "Clicca «Sì, disdici»"] and fine.testo.startswith("Fatto"), "lo stesso in un riquadro davanti alla pagina", (s.grandi(), fine))
PERCHE = [*MENU, cosa("scelta", "Costa troppo"), cosa("scelta", "Non lo uso"), cosa("area di testo", "Raccontaci (facoltativo)"), puls("Indietro"), puls("Continua")]
ALTROVE = {"p": {"titolo": "Il mio abbonamento", "voci": [*MENU, puls("Disdici abbonamento")], "va": {"Disdici abbonamento": "sconto"}},
           "sconto": {"titolo": "Prima di andare", "capo": "Resta con noi a metà prezzo", "voci": [*MENU, puls("Accetta lo sconto"), puls("No grazie, disdici")], "va": {"No grazie, disdici": "perche"}},
           "perche": {"titolo": "Disdetta", "capo": "Perché vuoi disdire?", "voci": PERCHE, "va": {"*": "scelto"}},
           "scelto": {"titolo": "Disdetta", "capo": "Perché vuoi disdire?", "url": "https://www.verdolini.it/perche", "stessa": True, "voci": [{**v, "s": "scelta"} if v["n"] == "Costa troppo" else v for v in PERCHE], "va": {"Continua": "ultima"}},
           "ultima": {"titolo": "Disdetta", "capo": "Ultimo passo", "voci": [*MENU, puls("Torna al mio account"), puls("Conferma")], "va": {"Conferma": ("fatta", ["adesso sei su «Il mio account» (https://www.verdolini.it/fatta)", "la pagina avvisa: «Abbonamento disdetto. Ci dispiace vederti andare»"])}},
           "fatta": {"titolo": "Il mio account", "voci": [*MENU, puls("Riattiva abbonamento")]}}
s, fine = prova(ALTROVE, "p", "disdire l'abbonamento")
ver(s.grandi() == ["Clicca «Disdici abbonamento»", "Clicca «No grazie, disdici»", "Scegli il motivo che vuoi", "Clicca «Continua»", "Clicca «Conferma»"] and s.visti[2]["numeri"] == [4, 5] and fine.testo.startswith("Fatto: il sito dice «Abbonamento disdetto") and not s.chieste,
    "una disdetta in quattro schermate: lo sconto si salta, il motivo lo sceglie lui, e in fondo si conferma", (s.grandi(), s.visti[2:3], fine))
s, fine = prova({**ALTROVE, "scelto": {**ALTROVE["perche"], "url": "https://www.verdolini.it/perche", "stessa": True, "va": {"Continua": "ultima"}}}, "p", "disdire l'abbonamento")
ver(s.grandi().count("Scegli il motivo che vuoi") == 1 and fine.testo.startswith("Fatto"), "il sito non dice quale motivo è scelto: non glielo si chiede due volte", s.grandi())
ELIMINA = lambda dopo, **altro: conto(dopo, "Elimina account", "Il mio account", **altro)  # noqa: E731
ELIMINATO = ("fine", ["si legge in piu': «Il tuo account è stato eliminato»"])
s, fine = prova(ELIMINA([campo("Scrivi ELIMINA per confermare"), puls("Conferma")], va={"Conferma": ELIMINATO}), "p", "eliminare l'account")
ver([a["fai"] for a in s.visti] == ["clicca", "scrivi", "clicca"] and s.visti[1]["nome"].startswith("Scrivi ELIMINA") and s.grandi()[2] == "Clicca «Conferma»" and fine.testo.startswith("Fatto"), "«Scrivi ELIMINA per confermare»: prima si scrive, poi si conferma", (s.grandi(), fine))
CAPITO = [cosa("casella", "Ho capito che perderò tutto", "non spuntata"), puls("Annulla")]
s, fine = prova({**ELIMINA([*CAPITO, puls("Elimina definitivamente", "spento")], va={"Ho capito che perderò tutto": "p3"}), "p3": {"titolo": "Il mio account", "url": "https://www.verdolini.it/p", "stessa": True, "voci": [*MENU, puls("Elimina account"), *CAPITO, puls("Elimina definitivamente")], "va": {"Elimina definitivamente": ELIMINATO}}}, "p", "eliminare l'account")
ver(s.grandi() == ["Clicca «Elimina account»", "Leggi, e se ti va bene metti la spunta", "Clicca «Elimina definitivamente»"] and all(a.get("tinta") == G.TUA for a in s.visti) and fine.testo.startswith("Fatto"), "il pulsante si accende solo con la spunta: prima quella", (s.grandi(), fine))
s, fine = prova(ELIMINA([puls("Annulla", d=1), puls("Elimina account", d=1)], davanti="Elimina account", coperte=4, va={"Elimina account": ELIMINATO}), "p", "eliminare l'account")
ver(s.grandi() == ["Clicca «Elimina account»"] * 2 and fine.testo.startswith("Fatto") and not s.chieste, "nel riquadro c'è un pulsante che si chiama come quello di prima: è un altro", (s.grandi(), fine))
s, fine = prova({**conto([]), "p2": {"titolo": "Il mio abbonamento", "url": "https://www.verdolini.it/p", "stessa": True, "voci": [*MENU, puls("Disdici abbonamento")], "dopo": [puls("Mantieni", d=1), puls("Conferma", d=1)], "va": {"Conferma": DISDETTO}}}, "p", "disdire l'abbonamento")
ver(s.grandi() == ["Clicca «Disdici abbonamento»", "Clicca «Conferma»"] and fine.testo.startswith("Fatto: il sito dice"), "la domanda arriva un attimo dopo: prima di dire che è finita si guarda ancora", (s.grandi(), fine))
s, fine = prova(conto([puls("OK", d=1)], davanti="Il tuo abbonamento finisce il 3 marzo", coperte=4, cambi=["si e' aperto un riquadro davanti: «Il tuo abbonamento finisce il 3 marzo»"]), "p", "disdire l'abbonamento")
ver(s.grandi() == ["Clicca «Disdici abbonamento»"] and fine.testo == "I passi sono finiti. Il sito scrive «Il tuo abbonamento finisce il 3 marzo»: controlla tu se è tutto." and fine.bene and not fine.nella_pagina, "un avviso con solo «OK» non è una domanda: si ripete quello che scrive", (s.grandi(), fine))
s, fine = prova(conto([], cambi=["la pagina avvisa: «Ti abbiamo inviato un'email per confermare la disdetta»"]), "p", "disdire l'abbonamento")
ver(fine.testo.startswith("Il sito scrive «Ti abbiamo inviato un'email") and "Guarda nella posta" in fine.testo and not fine.nella_pagina, "l'ultimo passo è nella posta: lo si dice, e nella pagina non compare «Fatto»", fine)
s, fine = prova(conto([puls("Riprova")], nome="Blocca carta", titolo="Le mie carte", cambi=["la pagina avvisa: «La carta non è stata bloccata»"]), "p", "bloccare la carta")
ver(fine.testo.startswith("Qui il sito dice «La carta non è stata bloccata», quindi non è ancora fatta") and not fine.bene and fine.riprende, "«La carta non è stata bloccata»: chi legge deve saperlo", fine)
s, fine = prova(conto([]), "p", "disdire l'abbonamento")
ver(fine.testo == "I passi sono finiti. Qui non vedo la conferma: controlla tu." and not fine.nella_pagina and not s.chieste, "la pagina non dice niente: non si scrive «Fatto»", fine)
s, fine = prova(conto([], cambi=["la pagina avvisa: «Benvenuta Marta»"]), "p", "disdire l'abbonamento")
ver("Benvenuta" not in fine.testo and not fine.nella_pagina, "«Benvenuta Marta» non c'entra con la disdetta", fine)
s, fine = prova(conto([], nome="Tema scuro", titolo="Aspetto"), "p", "mettere il tema scuro")
ver(fine.testo == "Fatto: hai premuto «Tema scuro».", "il tema scuro si vede da sé", fine)
# Il clic e' partito e il sito non ha ancora risposto: chi ripreme paga due volte.
CASSA = {"p": {"titolo": "Cassa", "capo": "Il tuo ordine", "titoli": ["Totale 49,90 €"], "voci": [*MENU, puls("Paga ora")], "va": {"Paga ora": "p", "*": ("pagato", ["adesso sei su «Verdolini» (https://www.verdolini.it/pagato)"])}},
         "pagato": {"titolo": "Verdolini", "capo": "Pagamento ricevuto", "voci": []}, "no": {"titolo": "Verdolini", "capo": "Pagamento rifiutato", "voci": [*MENU, puls("Torna alla cassa")]}}
s, fine = prova(CASSA, "p", "pagare l'ordine", ai=[scegli("Paga ora")] * 4, utente={1: {"esito": "fatto", "vuoto": True, "lavora": True}})
ver([(a["fai"], a["testo"], a.get("perche"), a.get("aspetta")) for a in s.visti[1:]] == [("tu", "Il sito sta ancora lavorando", "Aspetta, e non premere di nuovo", True)] and s.visti[1]["avanti"] == "Avanti" and fine.testo == "Fatto: il sito dice «Pagamento ricevuto»." and not s.chieste,   # alla cassa il pulsante che paga e' uno solo
    "«Paga ora», e la banca ci mette tanto: si aspetta, e poi si legge la risposta nella pagina nuova", (s.visti[1:], fine))
s, fine = prova({**CASSA, "p": {**CASSA["p"], "va": {"Paga ora": "p", "*": ("no", [])}}}, "p", "pagare l'ordine", ai=[scegli("Paga ora")] * 4, utente={1: {"esito": "fatto", "vuoto": True, "lavora": True}})
ver(fine.testo.startswith("Qui il sito dice «Pagamento rifiutato», quindi non è ancora fatta") and not fine.bene, "la banca ci ha messo tanto, e ha detto di no", fine)
s, fine = prova(CASSA, "p", "pagare l'ordine", ai=[scegli("Paga ora")] * 4)
ver(s.grandi()[1:] == ["Non vedo ancora la risposta del sito"] and s.visti[1]["perche"] == "Prima di premere ancora, guarda se è già fatto" and "Riprova" not in str(s.visti) and s.visti[1]["avanti"] and "fallo" not in s.visti[1] and fine.testo == "I passi sono finiti. Qui non vedo la conferma: controlla tu.",
    "«Paga ora», e non cambia niente: mai «Riprova»", (s.visti[1:], fine))
s, fine = prova(CASSA, "p", "pagare l'ordine", ai=[scegli("Paga ora")] * 4, utente={2: {"esito": "fatto", "vuoto": True, "detto": True}})
ver(len(s.visti) == 2 and fine.testo.startswith("I passi sono finiti"), "dice lui che è andata: non gli si fa premere ancora", (s.grandi(), fine))
s, fine = prova(conto([], nome="Tema scuro", titolo="Aspetto") | {"p": {"titolo": "Aspetto", "voci": [*MENU, puls("Tema scuro")]}}, "p", "mettere il tema scuro")
ver(s.grandi()[1:2] == ["Non è cambiato niente. Riprova"], "un pulsante innocuo invece si riprova", s.grandi())
s, fine = prova(CASSA, "p", "pagare l'ordine", ai=[scegli("Paga ora")] * 4, utente={1: {"esito": "fatto", "vuoto": True, "annullato": "Confermi il pagamento di 49,90 €?"}})
ver(len(s.visti) == 1 and fine.testo == "Va bene, mi fermo qui." and fine.riprende, "il sito chiede «Sei sicuro?», e lui dice di no: ci si ferma", (s.grandi(), fine))
s, fine = prova({**CASSA, "p": {**CASSA["p"], "va": {"Paga ora": ("pagato", ["adesso sei su «Verdolini» (https://www.verdolini.it/pagato)"])}}, "pagato": {**CASSA["pagato"], "capo": "A presto"}}, "p", "pagare l'ordine", ai=[scegli("Paga ora")] * 4)
ver("vuota" not in fine.testo and "Ricaricala" not in fine.testo and fine.testo.startswith("I passi sono finiti"), "una pagina senza pulsanti, dopo aver pagato: mai «Ricaricala»", fine)
s, fine = prova({"p": {"titolo": "Posta", "capo": "In arrivo", "voci": [*MENU, *(puls("Elimina", g=f"{x} Oggetto") for x in ("Verdolini", "Azzurrini", "Rossini"))], "va": {"Elimina": "p"}}}, "p", "eliminare la mail di Azzurrini")
ver(s.visti[0]["perche"] == "vicino a «Azzurrini Oggetto» · Questo non si annulla" and s.visti[0]["numero"] == 5, "«Elimina»: si dice anche di quale riga", s.visti[:1])
CINQUE = {f"s{i}": {"titolo": "Crea il tuo annuncio", "capo": f"Passo {i}", "url": "https://www.verdolini.it/nuovo", "stessa": i > 1, "voci": [*MENU, puls(x), puls("Avanti")], "va": {"Avanti": f"s{i + 1}"}} for i, x in enumerate(("Categoria", "Foto", "Prezzo", "Dove", "Contatti"), 1)}
s, fine = prova({**CINQUE, "s6": {"titolo": "Crea il tuo annuncio", "url": "https://www.verdolini.it/nuovo", "stessa": True, "voci": [*MENU, puls("Pubblica annuncio")], "va": {"Pubblica annuncio": ("s6", ["la pagina avvisa: «Annuncio pubblicato»"])}}}, "s1", "pubblicare un annuncio", ai=[scegli("Avanti")] * 8)
ver(s.grandi() == ["Clicca «Avanti»"] * 5 + ["Clicca «Pubblica annuncio»"] and fine.testo.startswith("Fatto"), "cinque schermate allo stesso indirizzo, tutte con «Avanti»: non è girare in tondo", (s.grandi(), fine))
s, fine = prova({"p": {"titolo": "Verdolini", "voci": [*MENU, puls("Uno"), puls("Due")]}}, "p", "cambiare la cornice", ai=['{"numero": Infinity, "nome": "Uno"}', '{"numero": 1e400, "nome": "Boh"}'])
ver(isinstance(fine, G.Fine), "un numero senza fine scritto dall'AI non ferma la guida", fine)
s, fine = prova({**NEGOZIO, "abbonamento": {**NEGOZIO["abbonamento"], "va": {"Disdici abbonamento": ("abbonamento", ["si legge in piu': «Le tue preferenze sui cookie sono state salvate»"])}}}, "abbonamento", "disdire l'abbonamento")
ver("cookie" not in fine.testo and not fine.nella_pagina, "«Le tue preferenze sui cookie sono state salvate» non è una disdetta", fine)

# ------------------------------------------------------------------ quello che scrive fra un passo e l'altro: nella pagina non c'e' niente che lo aspetta
SPAZIO = {
    "inizio": {"titolo": "Verdolini", "voci": [*MENU, link("Spazio di lavoro"), link("Area personale")], "va": {"Spazio di lavoro": "spazio", "Area personale": "area"}},
    "spazio": {"titolo": "Spazio", "voci": [*MENU, link("Membri"), link("Aspetto")], "va": {"Aspetto": "aspetto", "Membri": "area"}},
    "aspetto": {"titolo": "Aspetto", "voci": [*MENU, link("Colori"), link("Logo")], "va": {"Logo": "logo", "Colori": "area"}},
    "logo": {"titolo": "Logo", "voci": [*MENU, puls("Carica un'immagine")]}, "area": {"titolo": "Area", "voci": MENU}}


def intanto(frase, quando=2):
    s = Sito(SPAZIO, "inizio", ai=[scegli("Spazio di lavoro"), scegli("Aspetto"), scegli("Logo"), {"numero": 0, "nome": "", "finito": True, "sicuro": True}], mentre={quando: frase})
    return s, s.guida(G.Richiesta("guida", "mettere la mia grafica in alto", se_aperta=True))


s, fine = intanto("basta")
ver(len(s.visti) == 1 and fine.testo == "Va bene, mi fermo qui." and fine.riprende and s.dette == [""] and len(s.chieste) == 2, "«basta» mentre l'AI pensa al secondo passo: non se ne vede un altro", (s.grandi(), fine, s.dette))
s, fine = intanto("ok basta così grazie", 1)
ver(not s.visti and fine.testo == "Va bene, mi fermo qui.", "«basta» prima del primo passo", (s.grandi(), fine))
s = Sito(NEGOZIO, "", apri="inizio", mentre_apre="fermati")
fine = s.guida("guidami su verdolini.it a vedere le fatture")
ver(not s.visti and fine.testo == "Va bene, mi fermo qui.", "«fermati» mentre il sito si apre", (s.grandi(), fine))
s, fine = intanto("torna indietro")
ver(s.aperti == ["https://www.verdolini.it/inizio"] and s.dette == [""] and s.grandi()[:1] == ["Clicca «Spazio di lavoro»"], "«torna indietro» fra un passo e l'altro: si torna subito", (s.aperti, s.grandi()))
s, fine = intanto("fallo tu")
ver(s.fatti == ["Aspetto", "Logo"] and s.grandi() == ["Clicca «Spazio di lavoro»"], "«fallo tu» fra un passo e l'altro: da lì in poi li fa Jack, non uno solo", (s.fatti, s.grandi()))
s, fine = intanto("non succede niente")
ver(s.dette == ["Riguardo la pagina."] and s.grandi()[1:2] == ["Clicca «Aspetto»"] or s.dette == ["Riguardo la pagina."] and len(s.chieste) > 3, "«non succede niente»: si riguarda la pagina", (s.dette, s.grandi()))
s, fine = intanto("fatto")
ver(s.dette == ["Riguardo la pagina."] and s.grandi() == ["Clicca «Spazio di lavoro»", "Clicca «Aspetto»", "Clicca «Logo»"], "«fatto» mentre la sta già guardando", (s.dette, s.grandi()))
s, fine = intanto("aggiungi un pulsante alla mia pagina", 1)
ver(s.dette == [None] and len(s.visti) == 3, "un lavoro per Jack aspetta il suo turno", (s.dette, s.grandi()))
s = Sito(NEGOZIO, "abbonamento", mentre={1: "il tecnico della banca al telefono mi dice di premere qui"}, ai=[scegli("Passa a Pro")] * 3)
fine = s.guida(G.Richiesta("guida", "mettere la cornice", se_aperta=True))
ver(not s.visti and fine.guai and "truffa" in fine.testo, "una truffa raccontata mentre l'AI ci pensa ferma tutto", (s.grandi(), fine))
# ------------------------------------------------------------------ quando davanti alla pagina si apre una finestra
RICEVUTE = {"ricevute": {"url": "https://www.verdolini.example/ricevute", "titolo": "Le ricevute", "voci": [puls("Stampa la ricevuta"), puls("Elimina la ricevuta"), link("Aiuto")], "va": {"Elimina la ricevuta": ("fatto", ["la pagina avvisa: «Ricevuta eliminata»"])}},
            "fatto": {"url": "https://www.verdolini.example/ricevute", "titolo": "Le ricevute", "voci": [link("Aiuto")], "va": {}, "stessa": True}}
s = Sito(RICEVUTE, "ricevute", utente={1: {"esito": "fatto", "stampa": True, "pagina": None, "cambi": ["si e' aperta la finestra per stampare"]}})
fine = s.guida(G.Richiesta("guida", "stampare la ricevuta", se_aperta=True))
ver(fine.bene and "finestra per stampare" in fine.testo and s.letture == 1, "si e' aperta la finestra per stampare: finita, senza aspettare una pagina che sta ferma", (fine, s.letture, s.grandi()))
s = Sito(RICEVUTE, "ricevute", utente={1: {"esito": "aspetto", "domanda": {"testo": "Vuoi davvero eliminare la ricevuta?", "tipo": "confirm"}}})
fine = s.guida(G.Richiesta("guida", "eliminare la ricevuta", se_aperta=True))
ver(fine.bene and "Il sito ti chiede «Vuoi davvero eliminare la ricevuta?»: rispondi tu" in s.righe and len(s.visti) == 2 and s.visti[1]["ancora"], "«Sei sicuro?» con la finestrella del sito: la chat dice che tocca a lui, e il passo aspetta", (fine, s.righe))
s = Sito(RICEVUTE, "ricevute", utente={1: {"esito": "aspetto", "domanda": {"testo": "La sessione sta per scadere", "tipo": "alert"}}, 2: {"esito": "aspetto", "domanda": {"testo": "", "tipo": "beforeunload"}}})
fine = s.guida(G.Richiesta("guida", "eliminare la ricevuta", se_aperta=True))
ver(fine.bene and "Il sito dice «La sessione sta per scadere»: premi «OK»" in s.righe and "Rispondi tu nella finestrella che si è aperta" in s.righe, "un avviso con solo «OK», e una finestrella senza niente scritto", s.righe)

SENZA = "non ho un account | non ho l'account | non ho account | non ho ancora un profilo | non ce l'ho un account | non ho mai fatto un account | l'account non ce l'ho | non sono registrato | non mi sono mai iscritta | ma io non ho nessun account | I don't have an account"
CON = "non ho trovato il mio profilo | non ho la password dell'account | non ho problemi con l'account | non ho capito dov'è il profilo | non ho più accesso all'account | non ho voglia di cambiare account | non ho il codice dell'account"
male = [x for x in SENZA.split(" | ") if not G._SENZA_ACCOUNT.search(G.piano(x))] + [x for x in CON.split(" | ") if G._SENZA_ACCOUNT.search(G.piano(x))]
ver(not male, "chi non ha un account, e chi invece ce l'ha", male)

print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
