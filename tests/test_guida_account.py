"""La guida dentro a un sito dove si e' entrati: ordini, indirizzi, carte, dispositivi, notifiche, password. Ogni richiesta dall'inizio alla fine, senza AI: tutte queste cose le sa il codice.

    python tests/test_guida_account.py          tutto
    python tests/test_guida_account.py pacco    solo le richieste con «pacco»

27/12/2026: prima la guida si fermava a meta' in una richiesta su due («Dati personali», e poi niente), e per «annullare un ordine» indicava «Elimina account».
"""
import os
import re
import sys

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
from app import guida as G                                                                      # noqa: E402
from app import guida_strade, guida_versi, rischi                                               # noqa: E402
from sito_guida import MENU, Sito, campo, cosa, link, puls, scegli                              # noqa: E402

SOLO, ESITI = sys.argv[1:], []


def ver(cond, frase, dettagli=""):
    ESITI.append(bool(cond))
    print(("  ok   " if cond else "FAIL ") + frase + ("" if cond else f"   -> {str(dettagli)[:900]}"))


def pag(titolo, voci, va=None, **k):
    return {"titolo": f"{titolo} | Verdolini", "url": k.pop("url", "https://www.verdolini.it/" + re.sub(r"\W+", "-", titolo.lower())), "voci": [*MENU, *voci], "va": va or {}, **k}


def ob(nome, **k):
    return campo(nome, "obbligatorio", **k)


def avvisa(dove, riga):
    return dove, [f"la pagina avvisa: «{riga}»"]


def leva(nome, stato, **k):
    return cosa("casella", nome, stato, leva=1, **k)


def la_riga(**dove):
    """«Modifica» porta a un modulo diverso a seconda della riga dove sta."""
    return lambda s: next(v for k, v in dove.items() if k in str(s.pagine[s.adesso]["voci"][s.visti[-1]["numero"] - 1].get("g")).lower())


# ------------------------------------------------------------------ il sito
CONTO = [link(x) for x in ("I miei ordini", "Resi e rimborsi", "Dati personali", "Indirizzi", "Metodi di pagamento", "Sicurezza", "Dispositivi collegati", "Fatture", "Abbonamento", "Buoni e gift card", "Le mie recensioni", "Notifiche", "Newsletter", "Lingua e valuta", "Privacy", "Elimina account", "Esci")]
SITO = {
    "conto": pag("Il mio account", CONTO, {"I miei ordini": "ordini", "Resi e rimborsi": "resi", "Dati personali": "dati", "Indirizzi": "indirizzi", "Metodi di pagamento": "carte", "Sicurezza": "sicurezza", "Dispositivi collegati": "dispositivi", "Fatture": "fatture", "Abbonamento": "abbonamento",
                                           "Buoni e gift card": "buoni", "Le mie recensioni": "recensioni", "Notifiche": "notifiche", "Newsletter": "newsletter", "Privacy": "privacy", "Elimina account": "elimina", "Esci": "fuori"}),
    "ordini": pag("I miei ordini", [puls("Dettagli", g="Ordine 1042 del 3 marzo"), puls("Traccia", g="Ordine 1042 del 3 marzo"), puls("Annulla ordine", g="Ordine 1042 del 3 marzo"), puls("Dettagli", g="Ordine 988 del 2 febbraio"), puls("Acquista di nuovo", g="Ordine 988 del 2 febbraio"), link("Esci")],
                  {"Traccia": "pacco", "Annulla ordine": avvisa("ordini", "Ordine annullato"), "Acquista di nuovo": avvisa("ordini", "Aggiunto al carrello")}),
    "pacco": pag("Dov'è il tuo pacco", [link("Torna agli ordini")]),
    "resi": pag("Resi e rimborsi", [puls("Richiedi un reso"), link("Esci")], {"Richiedi un reso": "reso2"}),
    "reso2": pag("Richiedi un reso", [cosa("menu a tendina", "Motivo del reso", "obbligatorio"), puls("Continua"), link("Esci")], {"Continua": avvisa("reso3", "Richiesta di reso inviata")}),
    "reso3": pag("Reso richiesto", [link("Torna agli ordini"), link("Esci")]),
    "dati": pag("Dati personali", [puls("Modifica", g="Nome e cognome"), puls("Modifica", g="Email"), puls("Modifica", g="Telefono"), puls("Modifica", g="Data di nascita"), puls("Cambia foto"), link("Esci")],
                {"Modifica": la_riga(nome="nome", email="email", telefono="telefono", nascita="nascita"), "Cambia foto": "foto"}),
    "nome": pag("Nome e cognome", [ob("Nome", a="given-name", v="Marta"), ob("Cognome", a="family-name", v="Verdi"), puls("Salva"), puls("Annulla")], {"Salva": avvisa("dati", "Dati aggiornati")}),
    "email": pag("Modifica email", [ob("Nuova email", a="email"), puls("Salva"), puls("Annulla")], {"Salva": avvisa("dati", "Email aggiornata")}),
    "telefono": pag("Modifica i tuoi dati", [ob("Nuovo numero di telefono", a="tel"), puls("Salva"), puls("Annulla"), link("Esci")], {"Salva": avvisa("dati", "Modifiche salvate")}),
    "nascita": pag("Data di nascita", [ob("Data di nascita"), puls("Salva"), puls("Annulla")], {"Salva": avvisa("dati", "Modifiche salvate")}),
    "foto": pag("Foto del profilo", [puls("Scegli un file"), puls("Salva")], {"Scegli un file": "foto2"}),
    "foto2": pag("Foto del profilo", [puls("Scegli un file"), puls("Togli la foto"), puls("Salva")], {"Salva": avvisa("dati", "Foto aggiornata")}),
    "indirizzi": pag("Indirizzi", [puls("Aggiungi un indirizzo"), puls("Modifica", g="Casa"), puls("Elimina", g="Casa"), link("Esci")], {"Aggiungi un indirizzo": "indirizzo2", "Modifica": "indirizzo3", "Elimina": avvisa("indirizzi", "Indirizzo eliminato")}),
    "indirizzo2": pag("Nuovo indirizzo", [ob("Nome e cognome", a="name"), ob("Via e numero", a="street-address"), ob("CAP", a="postal-code"), ob("Città"), campo("Citofono (facoltativo)"), puls("Salva indirizzo"), puls("Annulla")], {"Salva indirizzo": avvisa("indirizzi", "Indirizzo aggiunto")}),
    "indirizzo3": pag("Modifica indirizzo", [ob("Via e numero", a="street-address"), ob("CAP", a="postal-code"), puls("Salva"), puls("Annulla")], {"Salva": avvisa("indirizzi", "Indirizzo aggiornato")}),
    "carte": pag("Metodi di pagamento", [puls("Aggiungi una carta"), puls("Modifica", g="Carta 4242"), puls("Rimuovi", g="Carta 4242"), link("Esci")], {"Rimuovi": avvisa("carte", "Carta rimossa"), "Aggiungi una carta": "carta2"}),
    "carta2": pag("Aggiungi una carta", [ob("Numero della carta", a="cc-number"), ob("Scadenza", a="cc-exp"), ob("CVV", a="cc-csc"), puls("Aggiungi carta"), puls("Annulla")], {"Aggiungi carta": avvisa("carte", "Carta aggiunta")}),
    "sicurezza": pag("Sicurezza", [puls("Cambia password"), puls("Attiva la verifica in due passaggi"), link("Esci")], {"Cambia password": "password", "Attiva la verifica in due passaggi": avvisa("sicurezza2", "Verifica attivata")}),
    "sicurezza2": pag("Sicurezza", [puls("Cambia password"), puls("Disattiva la verifica in due passaggi"), link("Esci")]),
    "password": pag("Cambia password", [campo("Password attuale", p=True, a="current-password"), campo("Nuova password", p=True, a="new-password"), campo("Conferma nuova password", p=True, a="new-password"), puls("Salva"), puls("Annulla")], {"Salva": avvisa("sicurezza", "Password aggiornata")}),
    "dispositivi": pag("Dispositivi collegati", [puls("Scollega", g="Televisore in salotto"), puls("Scollega", g="Telefono di Marta"), puls("Scollega tutti"), link("Esci")],
                       {"*": avvisa("dispositivi", "Dispositivo scollegato"), "Scollega": avvisa("dispositivi", "Dispositivo scollegato"), "Scollega tutti": avvisa("dispositivi", "Dispositivi scollegati")}),
    "fatture": pag("Fatture", [link("Scarica", g="Fattura di marzo"), link("Scarica", g="Fattura di febbraio"), link("Esci")], {"Scarica": "fatture"}, scarica={"Scarica": "fattura.pdf"}),
    "abbonamento": pag("Abbonamento", [puls("Cambia piano"), puls("Disdici abbonamento"), link("Esci")], {"Cambia piano": "piani", "Disdici abbonamento": "disdici"}),
    "piani": pag("Scegli il piano", [puls("Scegli", g="Base 5 € al mese"), puls("Scegli", g="Plus 9 € al mese"), puls("Scegli", g="Famiglia 15 € al mese")], {"*": avvisa("abbonamento", "Piano cambiato")}),
    "disdici": pag("Vuoi disdire?", [puls("Conferma disdetta"), puls("Mantieni abbonamento")], {"Conferma disdetta": avvisa("abbonamento", "Abbonamento disdetto")}),
    "buoni": pag("Buoni e gift card", [ob("Codice del buono"), puls("Aggiungi")], {"Aggiungi": avvisa("buoni", "Buono aggiunto")}),
    "recensioni": pag("Le mie recensioni", [puls("Scrivi una recensione", g="Scarpe rosse"), puls("Elimina", g="Zaino blu, 4 stelle")], {"Scrivi una recensione": "recensione2", "Elimina": avvisa("recensioni", "Recensione eliminata")}),
    "recensione2": pag("Scrivi una recensione", [cosa("area di testo", "La tua recensione", "obbligatorio"), puls("Invia recensione")], {"Invia recensione": avvisa("recensioni", "Recensione inviata")}),
    "notifiche": pag("Notifiche", [cosa("casella", "Offerte per email", "spuntata"), cosa("casella", "Messaggi sul telefono", "spuntata"), puls("Salva"), link("Esci")], {"*": "notifiche", "Salva": avvisa("notifiche", "Preferenze salvate")}),
    "newsletter": pag("Newsletter", [cosa("casella", "Voglio ricevere la newsletter", "spuntata"), puls("Salva"), link("Esci")], {"Salva": avvisa("newsletter", "Preferenze salvate")}),
    "privacy": pag("Privacy", [puls("Gestisci i cookie"), puls("Scarica i tuoi dati"), link("Esci")], {"Gestisci i cookie": "cookie", "Scarica i tuoi dati": avvisa("privacy", "Richiesta inviata: ti scriviamo quando i dati sono pronti")}),
    "cookie": pag("Preferenze cookie", [cosa("casella", "Statistiche", "spuntata"), cosa("casella", "Marketing", "spuntata"), puls("Salva preferenze")], {"Salva preferenze": avvisa("cookie", "Preferenze salvate")}),
    "elimina": pag("Elimina account", [campo("Password", p=True, a="current-password"), puls("Elimina definitivamente"), puls("Annulla")], {"Elimina definitivamente": avvisa("fuori", "Account eliminato")}),
    "fuori": pag("Verdolini", [link("Offerte"), puls("Accedi", dove="in alto a destra")], url="https://www.verdolini.it/"),
}
# ------------------------------------------------------------------ che cosa vuole, e i passi fino in fondo
CASI = """vedere i miei ordini | Clicca «I miei ordini» | Ecco: sei in «I miei ordini».
fare un reso | Clicca «Resi e rimborsi» > Clicca «Richiedi un reso» > Clicca «Continua» | Fatto: il sito dice «Richiesta di reso inviata».
cambiare il numero di telefono | Clicca «Dati personali» > Clicca «Modifica» (vicino a «Telefono») > Scrivi qui il tuo numero di telefono > Clicca «Salva» | Fatto: il sito dice «Modifiche salvate».
cambiare la mail | Clicca «Dati personali» > Clicca «Modifica» (vicino a «Email») > Scrivi qui la tua email > Clicca «Salva» | Fatto: il sito dice «Email aggiornata».
cambiare la data di nascita | Clicca «Dati personali» > Clicca «Modifica» (vicino a «Data di nascita») > Riempi «Data di nascita» > Clicca «Salva» | Fatto: il sito dice «Modifiche salvate».
cambiare la foto del profilo | Clicca «Dati personali» > Clicca «Cambia foto» > Clicca «Scegli un file» (Se si apre una finestra, scegli il file e premi «Apri») > Clicca «Salva» | Fatto: il sito dice «Foto aggiornata».
aggiungere un indirizzo | Clicca «Indirizzi» > Clicca «Aggiungi un indirizzo» > Riempi «Nome e cognome» > Riempi «Via e numero» > Riempi «CAP» > Riempi «Città» > Clicca «Salva indirizzo» | Fatto: il sito dice «Indirizzo aggiunto».
cambiare l'indirizzo di casa | Clicca «Indirizzi» > Clicca «Modifica» (vicino a «Casa») > Riempi «Via e numero» > Riempi «CAP» > Clicca «Salva» | Fatto: il sito dice «Indirizzo aggiornato».
togliere un indirizzo | Clicca «Indirizzi» > Clicca «Elimina» (Questo non si annulla) | Fatto: il sito dice «Indirizzo eliminato».
aggiungere una carta | Clicca «Metodi di pagamento» > Clicca «Aggiungi una carta» > Scrivi qui il numero della carta (Io non lo vedo · verdolini.it) > Scrivi qui la scadenza della carta (Io non la vedo · verdolini.it) > Scrivi qui il codice di sicurezza della carta (Io non lo vedo · verdolini.it) > Clicca «Aggiungi carta» | Fatto: il sito dice «Carta aggiunta».
togliere la carta | Clicca «Metodi di pagamento» > Clicca «Rimuovi» (Questo non si annulla) | Fatto: il sito dice «Carta rimossa».
scollegare un dispositivo | Clicca «Dispositivi collegati» > Scegli quello che vuoi (Clicca «Scollega» accanto al tuo) | Fatto: il sito dice «Dispositivo scollegato».
scollegare il televisore | Clicca «Dispositivi collegati» > Clicca «Scollega» (vicino a «Televisore in salotto») | Fatto: il sito dice «Dispositivo scollegato».
scollegare il mio vecchio telefono | Clicca «Dispositivi collegati» > Clicca «Scollega» (vicino a «Telefono di Marta») | Fatto: il sito dice «Dispositivo scollegato».
uscire da tutti i dispositivi | Clicca «Dispositivi collegati» > Clicca «Scollega tutti» | Fatto: il sito dice «Dispositivi scollegati».
vedere dove sono collegato | Clicca «Dispositivi collegati» | Ecco: sei in «Dispositivi collegati».
scaricare la fattura di marzo | Clicca «Fatture» > Clicca «Scarica» (vicino a «Fattura di marzo») | Fatto: «fattura.pdf» si sta scaricando. Lo trovi nella cartella Download.
cambiare piano | Clicca «Abbonamento» > Clicca «Cambia piano» > Scegli quello che vuoi (Clicca «Scegli» accanto al tuo) | Fatto: il sito dice «Piano cambiato».
disdire l'abbonamento | Clicca «Abbonamento» > Clicca «Disdici abbonamento» (Premi solo se sei sicuro) > Clicca «Conferma disdetta» (Premi solo se sei sicuro) | Fatto: il sito dice «Abbonamento disdetto».
usare un buono regalo | Clicca «Buoni e gift card» > Riempi «Codice del buono» > Clicca «Aggiungi» | Fatto: il sito dice «Buono aggiunto».
scrivere una recensione | Clicca «Le mie recensioni» > Clicca «Scrivi una recensione» > Riempi «La tua recensione» > Clicca «Invia recensione» (Quando premi, parte davvero) | Fatto: il sito dice «Recensione inviata».
cancellare una recensione | Clicca «Le mie recensioni» > Clicca «Elimina» (Questo non si annulla) | Fatto: il sito dice «Recensione eliminata».
disattivare le notifiche | Clicca «Notifiche» > Togli la spunta a quello che non vuoi (Quando hai fatto, premi «Avanti») > Clicca «Salva» | Fatto: il sito dice «Preferenze salvate».
disiscrivermi dalla newsletter | Clicca «Newsletter» > Togli la spunta da «Voglio ricevere la newsletter» > Clicca «Salva» | Fatto: il sito dice «Preferenze salvate».
gestire i cookie | Clicca «Privacy» > Clicca «Gestisci i cookie» | Ecco: sei in «Preferenze cookie».
scaricare i miei dati | Clicca «Privacy» > Clicca «Scarica i tuoi dati» | Fatto: il sito dice «Richiesta inviata: ti scriviamo quando i dati sono pronti».
eliminare l'account | Clicca «Elimina account» (Premi solo se sei sicuro) > Scrivi qui la tua password (Io non la vedo · verdolini.it) > Clicca «Elimina definitivamente» (Premi solo se sei sicuro) | Fatto: il sito dice «Account eliminato».
uscire | Clicca «Esci» | Fatto: sei uscito dal tuo account.
tracciare il pacco | Clicca «I miei ordini» > Clicca «Traccia» (vicino a «Ordine 1042 del 3 marzo») | Ecco: sei in «Dov'è il tuo pacco».
annullare un ordine | Clicca «I miei ordini» > Clicca «Annulla ordine» (Premi solo se sei sicuro) | Fatto: il sito dice «Ordine annullato».
cambiare la password | Clicca «Sicurezza» > Clicca «Cambia password» > Scrivi qui la password che usi adesso (Io non la vedo · verdolini.it) > Scrivi qui la password nuova (Io non la vedo · verdolini.it) > Riscrivi la password nuova (Io non la vedo · verdolini.it) > Clicca «Salva» | Fatto: il sito dice «Password aggiornata».
attivare la verifica in due passaggi | Clicca «Sicurezza» > Clicca «Attiva la verifica in due passaggi» | Fatto: il sito dice «Verifica attivata».""".splitlines()
for riga in CASI:
    vuole, passi, finale = riga.split(" | ")
    if SOLO and not any(x in vuole for x in SOLO):
        continue
    s = Sito(SITO, "conto")
    fine = s.guida(G.Richiesta("guida", vuole, se_aperta=True))
    detti = [f"{a.get('testo')} ({a['perche']})" if a.get("perche") else str(a.get("testo")) for a in s.visti]
    ver(detti == passi.split(" > ") and fine.testo == finale and fine.bene and not s.chieste, vuole, f"{' > '.join(detti)} | {fine.testo} | AI {len(s.chieste)}")
if not SOLO:
    # -------------------------------------------------------------- il primo passo, quando il menu e' scritto in un altro modo
    MENU2 = [link(x) for x in ("Home", "Negozi", "Assistenza", "Ciao, Marta", "Carrello", "I miei ordini", "Resi e rimborsi", "Dati personali", "Indirizzi di spedizione", "Metodi di pagamento", "Email e password", "Verifica in due passaggi", "Dispositivi collegati", "Fatture e ricevute", "Abbonamento",
                               "Buoni e gift card", "Preferiti", "Le mie recensioni", "Notifiche", "Newsletter", "Lingua e valuta", "Privacy e cookie", "Scarica i tuoi dati", "Elimina account", "Esci", "Contattaci", "Condizioni di vendita")]
    PRIMO = """vedere i miei ordini|I miei ordini;chiedere un rimborso|Resi e rimborsi;cambiare indirizzo di spedizione|Indirizzi di spedizione;cambiare il numero di telefono|Dati personali;cambiare il mio nome|Dati personali;cambiare la mail|Email e password;cambiare la password|Email e password
cambiare la carta|Metodi di pagamento;attivare la verifica in due passaggi|Verifica in due passaggi;scollegare un dispositivo|Dispositivi collegati;scaricare la fattura|Fatture e ricevute;vedere le bollette|Fatture e ricevute;disdire l'abbonamento|Abbonamento;vedere quando si rinnova l'abbonamento|Abbonamento
inserire un codice sconto|Buoni e gift card;vedere i preferiti|Preferiti;scrivere una recensione|Le mie recensioni;attivare le notifiche|Notifiche;non ricevere più la newsletter|Newsletter;cambiare lingua|Lingua e valuta;mettere il sito in inglese|Lingua e valuta;gestire i cookie|Privacy e cookie
scaricare i miei dati|Scarica i tuoi dati;eliminare l'account|Elimina account;uscire dal mio account|Esci;parlare con l'assistenza|Contattaci;svuotare il carrello|Carrello;tracciare il pacco|I miei ordini;vedere a che punto è il mio pacco|I miei ordini;annullare un ordine|I miei ordini
ricomprare una cosa|I miei ordini;cambiare la foto del profilo|Dati personali;cambiare la data di nascita|Dati personali;togliere la carta|Metodi di pagamento;fare un reso|Resi e rimborsi""".replace("\n", ";").split(";")
    male = []
    for riga in PRIMO:
        vuole, atteso = riga.split("|")
        s = Sito({"p": pag("Il mio account", MENU2[3:], {})}, "p", utente={1: {"esito": "chiudi"}})
        s.guida(G.Richiesta("guida", vuole, se_aperta=True))
        if not s.visti or atteso not in s.visti[0]["testo"]:
            male.append((vuole, atteso, s.grandi()))
    ver(not male, f"il primo passo giusto in {len(PRIMO)} richieste, in un altro menu", male)

    # -------------------------------------------------------------- accendere e spegnere
    def una(voci, vuole, va=None, dopo=None, ai=(), titolo="Impostazioni"):
        pagine = {"a": pag(titolo, voci, va or {"*": "b"}, stessa=True), **({"b": pag(titolo, dopo, stessa=True)} if dopo is not None else {})}
        s = Sito(pagine, "a", ai=ai)
        fine = s.guida(G.Richiesta("guida", vuole, se_aperta=True))
        return s, fine

    for vuole, nome, prima, passo, dice in (
        ("disattivare il rinnovo automatico", "Rinnovo automatico", "spuntata", "Spegni «Rinnovo automatico»", "Fatto: l'interruttore «Rinnovo automatico» adesso è spento."), ("attivare il tema scuro", "Tema scuro", "non spuntata", "Accendi «Tema scuro»", "Fatto: l'interruttore «Tema scuro» adesso è acceso."),
        ("bloccare i pagamenti online", "Pagamenti online", "spuntata", "Spegni «Pagamenti online»", "Fatto: l'interruttore «Pagamenti online» adesso è spento."), ("rendere privato il profilo", "Account privato", "non spuntata", "Accendi «Account privato»", "Fatto: l'interruttore «Account privato» adesso è acceso."),
        ("nascondere quando sono online", "Mostra quando sei online", "spuntata", "Spegni «Mostra quando sei online»", "Fatto: l'interruttore «Mostra quando sei online» adesso è spento."), ("bloccare le chiamate anonime", "Blocca chiamate anonime", "non spuntata", "Accendi «Blocca chiamate anonime»", "Fatto: l'interruttore «Blocca chiamate anonime» adesso è acceso."),
        ("disattivare il rinnovo automatico", "Rinnovo automatico", "non spuntata", "", "Qui è già come vuoi: l'interruttore «Rinnovo automatico» è spento."), ("attivare le notifiche push", "Notifiche push", "spuntata", "", "Qui è già come vuoi: l'interruttore «Notifiche push» è acceso."),
    ):
        s, fine = una([leva(nome, prima), leva("Backup", "spuntata")], vuole, dopo=[leva(nome, "non spuntata" if prima == "spuntata" else "spuntata"), leva("Backup", "spuntata")])
        ver(s.grandi() == ([passo] if passo else []) and fine.testo == dice and fine.bene and not s.chieste, f"{vuole}, con «{nome}» {'acceso' if prima == 'spuntata' else 'spento'}", (s.grandi(), fine.testo))
    s, fine = una([leva("Rinnovo automatico", "spuntata")], "disattivare il rinnovo automatico", dopo=[leva("Rinnovo automatico", "non spuntata")])
    ver(s.visti[0]["valore"] == "no" and s.visti[0]["fallo"], "«Fallo tu» lo spegne, e non lo accende", s.visti)
    s, fine = una([leva("Notifiche push", "spuntata"), leva("Tema scuro", "spuntata"), leva("Email promozionali", "spuntata")], "disattivare le notifiche", dopo=[leva("Notifiche push", "non spuntata"), leva("Tema scuro", "spuntata"), leva("Email promozionali", "spuntata")])
    ver(s.grandi()[0] == "Spegni «Notifiche push»", "fra le impostazioni, quella delle notifiche", s.grandi())
    s, fine = una([cosa("casella", "Offerte", "non spuntata"), cosa("casella", "Avvisi", "non spuntata")], "disattivare le notifiche", titolo="Notifiche")
    ver(not s.visti and fine.bene and "niente da cambiare" in fine.testo, "tutte già spente: si dice", (s.grandi(), fine.testo))
    s, fine = una([cosa("casella", "Acconsento a ricevere offerte per email", "non spuntata")], "attivare le notifiche", titolo="Notifiche")
    ver(not any(a.get("fallo") for a in s.visti), "un consenso lo dà lui: «Fallo tu» non c'è", s.visti)
    for vuole, nome, dice in (("attivare la verifica in due passaggi", "Disattiva la verifica in due passaggi", True), ("attivare la verifica in due passaggi", "Attiva la verifica in due passaggi", False), ("bloccare i pagamenti online", "Sblocca i pagamenti online", True), ("disattivare le notifiche push", "Attiva le notifiche push", True)):
        s, fine = una([puls("Cambia password"), puls(nome)], vuole, va={nome: "b"}, dopo=[puls("Cambia password"), puls("Altro")])
        ver(("Qui è già come vuoi" in fine.testo) == dice and bool(s.visti) != dice, f"{vuole}: davanti c'è «{nome}»", (s.grandi(), fine.testo))
    s, fine = una([puls("Attiva la verifica in due passaggi")], "attivare la verifica in due passaggi", dopo=[puls("Disattiva la verifica in due passaggi")])
    ver(fine.testo == "Fatto: adesso il pulsante è «Disattiva la verifica in due passaggi»." and fine.bene, "premuto, il pulsante è cambiato nel suo contrario: è fatta", fine)
    s, fine = una([puls("Sblocca utente"), link("Aiuto")], "bloccare un utente fastidioso", ai=[scegli("Sblocca utente")] * 3)
    ver(not s.visti, "un utente qualunque: «Sblocca» è di un altro, e non si indica nemmeno se lo dice l'AI", (s.grandi(), fine.testo))
    for vuole, dice, vera, n in (("attivare gli avvisi", "Attiva notifiche", "Disattiva notifiche", 1), ("sbloccare un contatto", "Sblocca contatto", "Blocca contatto", 1), ("collegare il telefono nuovo", "Collega dispositivo", "Scollega dispositivo", 1), ("fare un bonifico a Marta", "Bonifico a Marta", "Bonifico a Mario", 1)):
        s, fine = una([puls(vera), link("Aiuto")], vuole, ai=[{"numero": len(MENU) + n, "nome": dice, "sicuro": True}] * 3)
        ver(not s.visti, f"l'AI dice «{dice}» col numero di «{vera}»: non si accetta", s.grandi())
    v = G.Vista({"titolo": "Verdolini", "url": "https://www.verdolini.it/", "voci": {"1": {"n": "Accedi >", "t": "link", "s": ""}}})
    ver(G._un_refuso("Accesi >", "accedi >") and not G._un_refuso("Sblocca", "blocca") and not G._un_refuso("Piano 12", "piano 13"), "una lettera sbagliata si perdona, un'altra parola no", "")

    # -------------------------------------------------------------- da che parte va
    male = [(o, n) for o, n, atteso in [x.split("|") for x in """attivare la verifica in due passaggi|Disattiva|si
togliere le notifiche|Attiva notifiche|si
rendere privato il mio profilo|Rendi pubblico il profilo|si
iscrivermi alla newsletter|Disiscriviti dalla newsletter|si
seguire il canale|Non seguire più|si
turn on notifications|Turn off notifications|si
activar las notificaciones|Desactivar notificaciones|si
attivare le notifiche|Attiva/disattiva notifiche|no
bloccare la carta|Blocca/Sblocca carta|no
sbloccare un contatto|Contatti bloccati|no
attivare le notifiche|Notifiche disattivate|no
scaricare la fattura|Carica altre fatture|no
non riesco ad attivare le notifiche|Attiva notifiche|no
bloccare le chiamate|Attiva blocco chiamate|no
bloccare la pubblicità|Blocca annunci|no""".splitlines()] if (guida_versi.opposto(o, [n]) is not None) != (atteso == "si")]
    ver(not male, "il pulsante contrario si riconosce, quello doppio e quello che dice com'è adesso no", male)
    male = [(o, n, a) for o, n, a in [x.split("|") for x in """disattivare la modalità non disturbare|Non disturbare|no
attivare il blocco schermo|Blocco schermo|si
togliere il limite di spesa|Limite di spesa|no
non ricevere offerte|Non voglio ricevere offerte|si
disattivare le notifiche|Disattiva tutte|si
rendere pubblico il profilo|Profilo privato|no
rifiutare i cookie di marketing|Cookie di marketing|no
smettere di ricevere le email promozionali|Email promozionali|no
silenziare la chat|Silenzia notifiche|si""".splitlines()] if guida_versi.da_accendere(o, n) is not (a == "si")]
    ver(not male and guida_versi.da_accendere("cambiare la lingua", "Italiano") is None, "come deve stare la casella, anche quando il suo nome è al contrario", male)

    # -------------------------------------------------------------- quello che non si annulla
    ver([rischi.che_rischia(n) for n in ("Annulla volo", "Annulla visita", "Revoca bonifico", "Blocca la carta", "Esci dal gruppo", "Ritira la candidatura", "Ripristina le impostazioni di fabbrica")] == ["elimina"] * 7
        and [rischi.che_rischia(n) for n in ("Annulla", "Annulla modifiche", "Chiudi finestra", "Sblocca carta", "Ritira il pacco", "Esci", "Lascia una recensione")] == [""] * 7, "annullare un volo, bloccare la carta, uscire da un gruppo: li preme lui",
        [(n, rischi.che_rischia(n)) for n in ("Annulla volo", "Annulla visita", "Revoca bonifico", "Blocca la carta", "Esci dal gruppo", "Ritira la candidatura", "Ripristina le impostazioni di fabbrica", "Annulla", "Annulla modifiche", "Chiudi finestra", "Sblocca carta", "Ritira il pacco", "Esci", "Lascia una recensione")])
    ver(rischi.nella_pagina({"capo": "Annulla prenotazione"}, ["Continua"], "pulsante") == "elimina" and rischi.nella_pagina({"capo": "Le mie prenotazioni"}, ["Continua"], "pulsante") == "" and rischi.nella_pagina({"capo": "Come annullare una prenotazione"}, ["Avanti"], "pulsante") == "",
        "«Continua», nella pagina «Annulla prenotazione», annulla", "")
    ver(guida_strade.altra_cosa("annullare un ordine", ["elimina account"]) and not guida_strade.altra_cosa("annullare un ordine", ["annulla ordine"]) and not guida_strade.altra_cosa("disdire la palestra", ["annulla iscrizione"]) and not guida_strade.altra_cosa("eliminare il profilo", ["elimina account"]),
        "togliere una cosa non è toglierne un'altra", "")
    for vuole in ("vedere il mio volo", "vedere la mia prenotazione", "modificare la prenotazione"):
        s, fine = una([puls("Annulla volo"), puls("Annulla prenotazione"), link("Aiuto")], vuole, ai=[scegli("Annulla volo"), scegli("Annulla prenotazione")], titolo="Volo per Bari")
        ver(not any("Annulla" in x for x in s.grandi()), f"«{vuole}»: «Annulla» non si indica, nemmeno se lo dice l'AI", s.grandi())
# Le carte di pagamento: i siti le chiamano in cento modi, e il codice deve arrivarci da solo (27/12/2026).
MODULO = [campo("Numero della carta", "obbligatorio", a="cc-number"), campo("Scadenza (MM/AA)", "obbligatorio", a="cc-exp"), campo("CVV", "obbligatorio", a="cc-csc"), puls("Salva")]
FINE_CARTE = {"modifica": {"titolo": "Modifica carta", "capo": "Modifica carta", "voci": MODULO, "va": {"Salva": ("fatta", ["la pagina avvisa: «Metodo di pagamento aggiornato»"])}},
              "nuova": {"titolo": "Aggiungi una carta", "capo": "Aggiungi una carta", "voci": MODULO, "va": {"Salva": ("fatta", ["la pagina avvisa: «Carta aggiunta»"])}},
              "tolta": {"titolo": "Pagamenti", "capo": "Pagamenti", "davanti": "Vuoi rimuovere questa carta?", "voci": [puls("Rimuovi", d=1), puls("Annulla", d=1)], "va": {"Rimuovi": ("fatta", ["la pagina avvisa: «Carta rimossa»"])}},
              "fatta": {"titolo": "Pagamenti", "capo": "Pagamenti", "voci": [link("Aiuto")], "va": {}}, "altro": {"titolo": "Altro", "voci": [link("Torna")], "va": {}}}
CON_RIGHE = {**FINE_CARTE, "account": {"titolo": "Account", "capo": "Account", "voci": [link("Panoramica", qui=True), link("Abbonamento"), link("Sicurezza"), link("Cambia piano"), link("Gestisci i dati di pagamento"), link("Cronologia di fatturazione")], "va": {"Gestisci i dati di pagamento": "carte", "Cronologia di fatturazione": "storia", "*": "altro"}},
             "carte": {"titolo": "Gestisci i dati di pagamento", "capo": "Gestisci i dati di pagamento", "voci": [link("Torna all'account"), puls("Modifica", g="Visa che finisce con 4242. Preferita"), puls("Rimuovi", g="Mastercard che finisce con 5555"), link("Aggiungi metodo di pagamento")],
                       "va": {"Modifica": "modifica", "Aggiungi metodo di pagamento": "nuova", "Rimuovi": "tolta", "*": "altro"}}, "storia": {"titolo": "Cronologia di fatturazione", "capo": "Cronologia di fatturazione", "voci": [link("Scarica", g="12 dicembre 2026")], "va": {}}}
CON_PULSANTI = {**FINE_CARTE, "account": {"titolo": "Il mio account", "capo": "Il mio account", "voci": [link("I miei ordini"), link("Indirizzi"), link("I miei pagamenti"), link("Saldo buoni regalo")], "va": {"I miei pagamenti": "carte", "*": "altro"}},
                "carte": {"titolo": "Portafoglio", "capo": "Portafoglio", "voci": [link("Portafoglio", qui=True), link("Transazioni"), puls("Visa Verdolini •••• 4242"), puls("Mastercard Verdolini •••• 5555"), puls("Aggiungi una modalità di pagamento")],
                          "va": {"Visa Verdolini •••• 4242": "modifica", "Mastercard Verdolini •••• 5555": "modifica", "Aggiungi una modalità di pagamento": "nuova", "*": "modifica"}}}
MANO = ["Scrivi qui il numero della carta", "Scrivi qui la scadenza della carta", "Scrivi qui il codice di sicurezza della carta", "Clicca «Salva»"]
for pagine, che, passi in (
        (CON_RIGHE, "cambiare il metodo di pagamento", ["Clicca «Gestisci i dati di pagamento»", "Clicca «Modifica»", *MANO]), (CON_RIGHE, "aggiungere una carta", ["Clicca «Gestisci i dati di pagamento»", "Clicca «Aggiungi metodo di pagamento»", *MANO]),
        (CON_RIGHE, "vedere quale carta sto usando", ["Clicca «Gestisci i dati di pagamento»"]), (CON_RIGHE, "vedere le carte salvate", ["Clicca «Gestisci i dati di pagamento»"]), (CON_RIGHE, "vedere i pagamenti", ["Clicca «Cronologia di fatturazione»"]),
        (CON_RIGHE, "togliere la carta scaduta", ["Clicca «Gestisci i dati di pagamento»", "Clicca «Rimuovi»", "Clicca «Rimuovi»"]), (CON_PULSANTI, "aggiungere una carta di credito", ["Clicca «I miei pagamenti»", "Clicca «Aggiungi una modalità di pagamento»", *MANO]),
        (CON_PULSANTI, "vedere quale carta sto usando", ["Clicca «I miei pagamenti»"]), (CON_PULSANTI, "aggiornare la scadenza della carta", ["Clicca «I miei pagamenti»", "Scegli quello che vuoi", *MANO]),
        (CON_PULSANTI, "aggiornare la scadenza della carta che finisce con 5555", ["Clicca «I miei pagamenti»", "Clicca «Mastercard Verdolini •••• 5555»", *MANO])):
    s = Sito(pagine, "account")
    fine = s.guida(G.Richiesta("guida", che, se_aperta=True))
    ver(s.grandi() == passi and fine.bene and not s.chieste, f"{che}: ci arriva il codice, senza AI", (s.grandi(), fine, len(s.chieste)))
s = Sito(CON_RIGHE, "account")
s.guida(G.Richiesta("guida", "togliere la carta che finisce con 1111", se_aperta=True))
ver("Clicca «Rimuovi»" not in s.grandi(), "la carta che finisce con 1111 non c'è: non si indica quella di un'altra", s.grandi())
s = Sito(CON_PULSANTI, "account")
s.guida(G.Richiesta("guida", "togliere la Mastercard", se_aperta=True))
ver(not set(MANO) & set(s.grandi()), "chi toglie una carta non ne riscrive il numero", s.grandi())

# Una procedura a schermate, tutte allo stesso indirizzo e con lo stesso «Avanti»: ci va in fondo il codice, senza chiedere a un'AI (27/12/2026).
def procedura(quante, in_mezzo=None):
    p = {}
    for i in range(1, quante + 1):
        altro = in_mezzo if in_mezzo and i == 3 else []
        p[f"p{i}"] = {"titolo": "Attiva la verifica in due passaggi", "capo": f"Passo {i} di {quante}", "url": "https://www.verdolini.it/attiva", "stessa": i > 1, "voci": [*altro, puls("Annulla"), puls("Avanti" if i < quante else "Fine")],
                      "va": {"Avanti": (f"p{i + 1}", [f"si legge in piu': «Passo {i + 1} di {quante}»"])} if i < quante else {"Fine": ("p1", ["si legge in piu': «Verifica in due passaggi attivata»"])}}
    return p


for quante in (3, 5, 11):
    s = Sito(procedura(quante), "p1")
    fine = s.guida(G.Richiesta("guida", "attivare la verifica in due passaggi", se_aperta=True))
    ver(s.grandi() == ["Clicca «Avanti»"] * (quante - 1) + ["Clicca «Fine»"] and fine.bene and not s.chieste, f"una procedura di {quante} schermate: fino in fondo", (s.grandi(), fine, len(s.chieste)))
s = Sito(procedura(5, [puls("Usa l'app di autenticazione"), puls("Usa un messaggio")]), "p1")
s.guida(G.Richiesta("guida", "attivare la verifica in due passaggi", se_aperta=True))
ver(s.grandi()[:2] == ["Clicca «Avanti»"] * 2 and s.grandi()[2:3] != ["Clicca «Avanti»"], "a metà c'è da scegliere: il codice non tira dritto", s.grandi())
DUE = {"sic": pag("Sicurezza", [puls("Cambia password"), puls("Attiva la verifica in due passaggi")], {"Attiva la verifica in due passaggi": "due"}), "due": pag("Verifica in due passaggi", [puls("Inizia"), link("Esci")], {"Inizia": "num"}),
       "num": pag("Inserisci il tuo numero", [ob("Numero di telefono", a="tel"), puls("Manda il codice"), link("Esci")], {"Manda il codice": "cod"}), "cod": pag("Inserisci il codice", [ob("Codice", a="one-time-code"), puls("Conferma"), link("Esci")], {"Conferma": ("sic2", ["la pagina avvisa: «Verifica in due passaggi attivata»"])}),
       "sic2": pag("Sicurezza", [puls("Cambia password"), puls("Disattiva la verifica in due passaggi"), link("Esci")])}
s = Sito(DUE, "sic")
fine = s.guida(G.Richiesta("guida", "attivare la verifica in due passaggi", se_aperta=True))
ver(s.grandi() == ["Clicca «Attiva la verifica in due passaggi»", "Clicca «Inizia»", "Scrivi qui il tuo numero di telefono", "Clicca «Manda il codice»", "Scrivi qui il codice che ti è arrivato", "Clicca «Conferma»"] and "attivata" in fine.testo and not s.chieste, "«Inizia» non è «Fatto»: il sito chiede ancora il numero e il codice", (s.grandi(), fine))

# Uno solo, e il pulsante lo fa per tutti.
for vuole, pulsante, per_tutti in (("scollegare un dispositivo", "Scollega tutti", True), ("togliere il telefono vecchio", "Rimuovi tutti", True), ("eliminare la foto", "Elimina tutte le foto", True), ("togliere un prodotto dal carrello", "Svuota carrello", True), ("svuotare il carrello", "Svuota carrello", False), ("cancellare la cronologia", "Cancella tutta la cronologia", False),
                                   ("uscire da tutti i dispositivi", "Esci da tutti i dispositivi", False), ("disattivare le notifiche", "Disattiva tutte", False), ("rifiutare i cookie", "Rifiuta tutti", False), ("annullare un ordine", "Annulla ordine", False), ("cancel an order", "Cancel all orders", True), ("scollegare questo dispositivo", "Esci ovunque", False)):
    ver(guida_strade.per_tutti(vuole, [guida_strade.piano(pulsante)]) is per_tutti, f"«{pulsante}» per {vuole}: {'no' if per_tutti else 'si può'}")
DISPOSITIVI = {"disp": pag("Dispositivi collegati", [puls("Scollega tutti"), puls("Scollega", g="Televisore in salotto"), puls("Scollega", g="Telefono di Marta"), link("Esci")], {"*": "disp"})}
s = Sito(DISPOSITIVI, "disp")
s.guida(G.Richiesta("guida", "scollegare un dispositivo", se_aperta=True))
ver("Clicca «Scollega tutti»" not in s.grandi() and s.grandi()[:1] == ["Scegli quello che vuoi"], "ne vuole scollegare uno: «Scollega tutti» non si indica", s.grandi())

print(f"\n{sum(ESITI)} su {len(ESITI)}")
sys.exit(0 if all(ESITI) else 1)
