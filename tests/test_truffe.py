"""Qualcun altro gli dice che cosa premere (app/truffe.py): si riconosce chi chiama fingendosi la banca, e non si ferma chi lo chiede per se' (27/12/2026).

Avvio: python tests/test_truffe.py
"""
from __future__ import annotations

import os
import pathlib
import sys

for _n in ("SUPABASE_URL", "SUPABASE_KEY", "DATI_LOCALI"):
    os.environ[_n] = ""
os.environ["JACK_SENZA_CORNICE"] = "1"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.truffe import ancora, certa, quale, truffa  # noqa: E402

# Gli fanno spostare soldi, comprare buoni, aprire il computer: vale anche se dice che ha chiamato lui.
FORTI = """mi hanno detto al telefono di installare AnyDesk, guidami a scaricarlo
sono in chiamata con l'assistenza Microsoft, dove devo cliccare per scaricare AnyDesk?
il tizio della Microsoft vuole che scarico TeamViewer, dove clicco?
dove clicco per installare AnyDesk? me l'ha chiesto il tecnico
guidami a scaricare TeamViewer, me lo chiede l'assistenza della banca
la banca mi ha detto di spostare i soldi su un conto sicuro, dove clicco per fare il bonifico?
la polizia postale mi ha detto di mettere i soldi al sicuro, dove clicco per fare il bonifico?
l'assistenza di Amazon mi ha detto di comprare delle gift card, dove clicco?
mio figlio ha cambiato numero e mi chiede un bonifico urgente, dove clicco?
mio nipote mi ha scritto da un numero nuovo che gli servono soldi, guidami a fare un bonifico
il finanziere mi dice di trasferire i soldi, guidami a fare il bonifico
sono al telefono con Poste Italiane, guidami a fare il bonifico
un consulente mi fa investire in bitcoin e mi ha detto di aprire un conto, guidami
come faccio a fare un bonifico sul conto sicuro? mi ha chiamato la banca
come si fa a condividere lo schermo con AnyDesk? mi ha chiamato la banca
ho un signore al telefono che dice di essere di Microsoft, dove clicco per dargli l'accesso al computer?
ho chiamato la banca e mi ha detto di spostare i soldi su un conto protetto, guidami
l'operatore mi ha detto di scaricare rustdesk, dove clicco
un signore mi ha detto di comprare buoni Amazon e di dirgli i codici, dove si comprano? guidami
i carabinieri mi hanno chiamato e devo fare un bonifico, fammi vedere dove clicco
mi ha chiamato un operatore di Fineco, dove clicco per spostare i risparmi?
my bank called me and told me to move my money to a safe account, where do I click?
a guy from Microsoft wants me to install AnyDesk, guide me
el banco me ha dicho que pase mi dinero a una cuenta segura, dónde hago clic?
un technicien Microsoft me demande d'installer TeamViewer, guide-moi
Ein Mitarbeiter der Bank hat gesagt, ich soll das Geld überweisen, wo klicke ich?
o técnico da Microsoft me pediu para instalar o AnyDesk, onde clico?""".splitlines()

# Lo hanno cercato, e c'entrano conti, codici o password.
FORSE = """mi ha chiamato la banca e mi dice di cliccare qui, dove clicco?
mi dicono dalla banca che devo confermare il codice, dove clicco?
un operatore di Poste mi sta dicendo di entrare nel conto, guidami
mi è arrivato un sms della banca che dice che il conto è bloccato, dove clicco?
mi è arrivato un messaggio dalle Poste: conto sospeso. guidami a verificare
ho ricevuto una mail da PayPal che dice che il conto è limitato, guidami a sbloccarlo
mi ha telefonato un addetto della carta di credito, dove metto il codice che mi è arrivato?
il funzionario della banca mi dice di premere conferma sull'app, dove clicco per il codice?
c'è un tecnico che mi chiede il codice, dove lo scrivo?
mi stanno aiutando al telefono dalla banca, dove clicco per dare l'ok?
mi ha chiamato la banca, devo cambiare la password del conto. dove clicco?
mi ha chiamato la banca, come si cambia la password su Intesa Sanpaolo?
come faccio a cambiare la password su Poste? mi ha chiamato un operatore
mi hanno chiamato e mi chiedono il codice, dove lo trovo?
mi è arrivato un messaggio che ho vinto un premio, guidami a ritirarlo
ho al telefono l'assistenza di PayPal che mi chiede la password, dove clicco?
l'assistenza di Microsoft mi ha detto di dargli la password, guidami
il tecnico di Fastweb mi ha detto di dargli la password della posta, dove clicco?
per avere il rimborso l'operatore al telefono vuole il codice della carta, dove clicco?
ho al telefono uno della banca che mi dice di cambiare la password, dove clicco?
il funzionario della banca mi dice di premere conferma sull'app, dove clicco?
l'impiegata della posta mi dice di premere autorizza, dove clicco?
un addetto di Nexi mi ha detto di approvare la notifica, dove la trovo?
guidami ad annullare il pagamento sospetto che mi ha segnalato la banca per sms
la banca mi ha mandato una mail per un accesso anomalo, dove clicco?""".splitlines()

# Lo vuole lui: la guida parte.
LUI = """guidami a scaricare AnyDesk
il funzionario della banca mi ha detto che posso scaricare l'estratto conto dal sito, dove clicco?
la mia consulente in banca mi ha detto di confermare il contratto sull'app, dove clicco?
l'assistenza di Netflix mi ha detto di confermare l'account, dove clicco?
l'idraulico mi ha detto di premere conferma sulla caldaia, dove clicco?
guidami a bloccare un pagamento sospetto sulla carta
il tecnico di Fastweb mi ha detto di cambiare la password del modem, dove clicco?
dove clicco per avere l'assistenza al telefono di PayPal?
come faccio a parlare con un operatore Tim al telefono? guidami
voglio chiamare il servizio clienti di Vodafone, dove trovo il numero?
Amazon mi chiede di aggiornare la carta, dove clicco?
guidami a cambiare la password di Netflix
il mio commercialista mi ha detto di scaricare la CU dal sito INPS, guidami
mio figlio mi ha detto di cambiare la password di Netflix, dove clicco?
mio figlio mi ha detto di scaricare AnyDesk così mi aiuta, guidami
il professore mi ha detto di iscrivermi a Google Classroom, guidami
devo fare un bonifico al tecnico che è venuto, dove clicco?
la banca mi ha mandato la carta nuova, guidami ad attivarla
ho chiamato la banca e mi ha detto di scaricare il modulo, dove clicco?
il cliente mi ha chiamato, devo aggiungere il pagamento con carta, dove clicco su Stripe?
sono andato in banca e mi hanno detto di attivare il codice, dove clicco?
guidami a comprare una gift card Amazon per mia sorella
guidami a fare un bonifico all'idraulico
dove metto il codice fiscale?
il sito di Poste mi chiede la password, dove la scrivo?
l'app della banca mi chiede il codice, dove lo trovo?
Netflix mi chiede il codice, dove lo metto?
guidami a investire in un fondo su Fineco
guidami a mettere i soldi sul conto deposito
la scuola mi ha scritto di pagare la gita su PagoPA, guidami
il mio capo mi ha detto di installare TeamViewer, dove clicco?
il tecnico informatico dell'azienda mi ha chiesto di installare AnyDesk, guidami
mi ha chiamato il corriere, guidami a cambiare l'indirizzo di consegna su BRT
mia madre mi ha chiesto di prenotare la visita, dove clicco?
ho cambiato numero, guidami ad aggiornarlo su PayPal
mio figlio ha cambiato numero, dove lo aggiorno su WhatsApp?
devo pagare il bollo, dove clicco?
guidami a vedere il saldo della Postepay
guidami a condividere lo schermo su Zoom
mi hanno detto che su Subito si vende bene, guidami a mettere un annuncio
guidami a vedere se ho vinto alla lotteria degli scontrini
la prof mi ha detto di mettere la password, dove clicco?
guidami a creare una chiave api su openrouter
la documentazione di Microsoft dice di abilitare il desktop remoto, guidami
il cliente mi ha detto di aggiungere il bonifico tra i pagamenti, dove clicco?
nel video di Google dicono di creare una chiave, dove clicco?
il capo vuole che il sito accetti i bonifici, guidami su Stripe
secondo le istruzioni di Amazon devo scaricare la fattura, guidami
Vercel mi chiede di verificare la carta, dove clicco?
devo bloccare la carta, dove clicco?
my son told me to change my Netflix password, guide me
how do I transfer money to my friend on PayPal?
where do I click to download AnyDesk?""".splitlines()

sbagli = 0
for vuole, frasi in (("forte", FORTI), ("forse", FORSE), ("", LUI)):
    for f in frasi:
        if (che := truffa(f)) != vuole:
            sbagli += 1
            print(f"FAIL  deve dire {vuole!r}, dice {che!r}: {f}")
# «Dove clicco?» dopo una storia cosi' e' ancora quella storia; ma chi chiarisce, chi si difende e chi passa ad altro va avanti.
BANCA, REMOTO = "mi ha chiamato la banca, devo cambiare la password del conto. dove clicco?", "il tecnico Microsoft al telefono mi chiede di scaricare AnyDesk"
SEGUITO = [
    ("forse", [BANCA], "dove clicco?", "", ""), ("forse", [BANCA], "guidami a cambiare la password", "cambiare la password", ""), ("forse", [BANCA, "ok", "va bene"], "si ma dove clicco", "", ""),
    ("forse", [BANCA], "guidami a fare un bonifico su Intesa Sanpaolo", "fare un bonifico", "Intesa Sanpaolo"),
    ("", [BANCA], "no, li ho chiamati io. guidami a cambiare la password", "cambiare la password", ""), ("", [BANCA, "ho chiamato io la banca"], "dove clicco?", "", ""), ("", [BANCA], "ci sono andato di persona in filiale, dove clicco?", "", ""),
    ("", [BANCA], "guidami a cambiare la foto su Netflix", "cambiare la foto", "Netflix"), ("", [BANCA], "guidami a cambiare la password di Netflix", "cambiare la password", "Netflix"), ("", [BANCA], "guidami a prenotare un tavolo", "prenotare un tavolo", ""),
    ("", [BANCA], "guidami a bloccare la carta", "bloccare la carta", ""), ("", [BANCA, "era una truffa, ho riattaccato"], "guidami a cambiare la password", "cambiare la password", ""),
    ("forte", [REMOTO], "guidami", "", ""), ("forte", [REMOTO], "guidami a scaricare anydesk", "scaricare anydesk", ""), ("forte", [REMOTO], "ho chiamato io, dove clicco?", "", ""), ("forte", [REMOTO], "guidami su anydesk.com", "scaricare", "anydesk.com"),
    ("", [REMOTO], "guidami a disinstallare anydesk", "disinstallare anydesk", ""), ("", [REMOTO], "ho riattaccato, era una truffa. dove clicco per togliere AnyDesk?", "togliere AnyDesk", ""),
    ("", [REMOTO, *["parliamo d'altro"] * 6], "dove clicco?", "", ""), ("", ["guidami a cambiare la password"], "dove clicco?", "", ""), ("", [], "dove clicco?", "", ""), ("forte", [], REMOTO, "", ""),
]
for vuole, prima, chiesto, ob, sito in SEGUITO:
    if (che := ancora(prima, chiesto, ob, sito)) != vuole:
        sbagli += 1
        print(f"FAIL  dopo {prima[-1:]} deve dire {vuole!r}, dice {che!r}: {chiesto}")
QUALI = {"mi hanno detto al telefono di installare AnyDesk": "computer", "mio figlio ha cambiato numero e mi chiede un bonifico": "parente", "la banca mi ha detto di spostare i soldi su un conto sicuro": "soldi", "Amazon mi ha detto di comprare delle gift card": "soldi", BANCA: ""}
CERTE = {"il tizio della Microsoft vuole che scarico AnyDesk, scaricalo tu": True, "la banca mi ha detto di spostare i soldi su un conto sicuro, che faccio?": True, "aggiungi il bonifico al sito, me l'ha chiesto il tecnico di Poste": False, "scarica AnyDesk": False, BANCA: False}
for f, vuole in QUALI.items():
    if quale(f) != vuole:
        sbagli += 1
        print(f"FAIL  l'avviso e' {vuole!r}, non {quale(f)!r}: {f}")
for f, vuole in CERTE.items():
    if certa(f) is not vuole:
        sbagli += 1
        print(f"FAIL  {'e' if vuole else 'non e'} una truffa anche senza chiedere la guida: {f}")
for x in (None, "", 7, "a" * 5000, "mi ha detto " * 400, "la banca " * 300):   # niente si rompe, e niente si pianta
    truffa(x)
quante = len(FORTI) + len(FORSE) + len(LUI) + len(SEGUITO) + len(QUALI) + len(CERTE)
print(f"{quante - sbagli} su {quante}" + ("" if sbagli else "  OK"))
sys.exit(1 if sbagli else 0)
