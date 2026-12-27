"""«Manca la conferma finale: clicca il pulsante Conferma», quando Conferma era davanti a Jack (AI vera, 26/12/2026). Uso: python tests/test_ultimo_clic.py"""
import time

import casa_finta  # noqa: F401 - prima di tutto: niente chiavi vere, niente database vero

from casa_finta import fine, ver

from app import mai_salvato, ultimo_clic as U

CHI = ("browser", "PC1", "1")
SPOSTA = "Sposta il mio appuntamento al primo sabato libero e aggiungi la stufa a pellet, sul sito spazzacamino-verdolini.test."


HA_SCRITTO = ("pc_browser_scrivi", '{"mano": 1, "nome": "Codice", "testo": "SC-2071"}', "Browser di Jack (CONTROLLO: «Codice» ora contiene «SC-2071».)")


def davanti(*voci, chiesto=SPOSTA, fatti=(HA_SCRITTO,), **altro):
    return {"sul_pc": True, "elenco_davanti": CHI, "elenchi_pc": {CHI: dict(enumerate(voci, 1))}, "fatti_pc": list(fatti), "chiesto": chiesto, "user_message": chiesto, "richiesta_intera": chiesto, **altro}


P = lambda *nomi: [("pulsante", n, "") for n in nomi]  # noqa: E731

# ---- la frase che lascia il lavoro all'utente, e quelle che non lo lasciano
for frase, bottone in (("Manca il conferma finale: clicca il pulsante **Conferma** per salvare il nuovo appuntamento.", "Conferma"), ("Tutto pronto! Ora premi «Invia la domanda».", "Invia la domanda"),
                       ("Basta cliccare su Conferma.", "Conferma"), ("Devi solo premere il pulsante Salva modifiche.", "Salva modifiche"), ("Per completare, clicca su \"Registra\".", "Registra"),
                       ("Non resta che premere Conferma prenotazione", "Conferma prenotazione"), ("Click the Confirm button to finish.", "Confirm"), ("You just need to press Save.", "Save"), ("Klicke auf «Bestätigen», um abzuschließen.", "Bestätigen"),
                       ("Cliquez sur Confirmer pour terminer.", "Confirmer"), ("Pulsa «Guardar» para terminar.", "Guardar"), ("Clique em Confirmar para concluir.", "Confirmar"), ("Puoi ora confermare con Conferma.", "Conferma")):
    ver(U.lasciato(frase, bottone), f"lo lascia all'utente: «{frase[:60]}»")
for frase, bottone in (("Fatto: ho premuto Conferma e l'appuntamento è spostato.", "Conferma"), ("Ho cliccato su «Invia la domanda», la pratica è la 3081.", "Invia la domanda"), ("L'appuntamento è spostato a sabato 23.", "Conferma"),
                       ("Per mandarne un'altra premi «Invia la domanda».", "Invia la domanda"), ("La prossima volta clicca Conferma prima delle otto.", "Conferma"), ("Per disdirlo in futuro clicca «Conferma» nella tua area.", "Conferma"),
                       ("È arrivata la conferma dal sito.", "Conferma"), ("I clicked Confirm and it is done.", "Confirm"), ("Salvato: 3 voci.", "Salva")):
    ver(not U.lasciato(frase, bottone), f"non lo lascia: «{frase[:60]}»")

LASCIA = "Manca la conferma finale: clicca il pulsante **Conferma**."
s = davanti(*P("Torna indietro", "Conferma"))
n = U.nota(s, LASCIA, SPOSTA)
ver("«Conferma» e' qui davanti a te" in n and "pc_browser_clicca con mano = 1" in n and s["ultimo_clic"] == "Conferma", "gli si dice di premerlo", n)
ver(U.premilo(s, LASCIA, SPOSTA, False) is None, "la prima volta non lo preme l'app")
ver(U.premilo(s, LASCIA, SPOSTA, True) == ("pc_browser_clicca", {"mano": 1, "nome": "Conferma", "spiegazione": "Premo l'ultimo pulsante"}), "la seconda si'", U.premilo(s, LASCIA, SPOSTA, True))
s2_ = davanti(*P("Torna indietro", "Avanti"))
ver((U.premilo(s2_, "Adesso clicca il pulsante **Avanti**.", SPOSTA, False) or ("", {}))[1].get("nome") == "Avanti", "«Avanti» non manda via niente: lo preme subito", U.premilo(s2_, "Adesso clicca il pulsante **Avanti**.", SPOSTA, False))
ver(U.premilo(s, "Ecco, l'appuntamento è a posto.", SPOSTA, True) is not None, "anche se la seconda volta non lo nomina piu'")

# ---- dove non si preme
for perche, stato, risposta, chiesto in (
        ("non c'e' piu'", davanti(*P("Home")), LASCIA, SPOSTA), ("e' spento", davanti(*P("Torna indietro", "Conferma"), spenti_pc={CHI: (2,)}), LASCIA, SPOSTA),
        ("paga", davanti(*P("Conferma e paga")), "Ora clicca «Conferma e paga».", SPOSTA), ("compra", davanti(*P("Conferma l'ordine")), "Clicca «Conferma l'ordine».", SPOSTA),
        ("butta", davanti(*P("Elimina l'account")), "Clicca «Elimina l'account».", SPOSTA), ("vuole la password", davanti(("campo di testo", "Password", ""), *P("Conferma")), LASCIA, SPOSTA),
        ("«non confermare»", davanti(*P("Conferma")), LASCIA, SPOSTA + " Non confermare, lo guardo io."), ("voleva solo sapere", davanti(*P("Conferma")), LASCIA, "Come si sposta un appuntamento sul sito dello spazzacamino?"),
        ("chiede una cosa", davanti(*P("Conferma")), "Il 23 è libero solo di mattina: ti va bene o preferisci il 30?", SPOSTA), ("gia' rifiutato", davanti(*P("Conferma"), rifiutato=("Conferma", "manca il codice")), LASCIA, SPOSTA),
        ("fermato da un controllo", davanti(*P("Conferma"), fatti=[HA_SCRITTO, ("pc_browser_clicca", '{"mano": 1, "nome": "Conferma"}', "NON PREMUTO: qui c'e' ancora scritto «14 gennaio».")]), LASCIA, SPOSTA),
        ("l'ha gia' premuto", davanti(*P("Conferma"), fatti=[HA_SCRITTO, ("pc_browser_clicca", '{"mano": 1, "nome": "pulsante: Conferma"}', "PREMUTO «Conferma». NON SI VEDE UNA CONFERMA")]), LASCIA, SPOSTA),
        ("l'ha gia' premuto in una fila", davanti(*P("Conferma"), fatti=[("pc_passi", "{}", "FATTI 2 GESTI SU 2.\n1. ✓ scrivi «x» in «Codice»\n2. ✓ clicca «pulsante: Conferma»: niente")]), LASCIA, SPOSTA),
        ("li' non ha fatto niente", davanti(*P("Salva il foglio..."), fatti=[("pc_finestre", '{"porta_davanti": 1}', "PC1: davanti")]), "Eccola. Puoi premere «Salva il foglio...».", "Rimetti la finestra delle etichette sullo schermo, e non chiuderla."),
        ("ha detto di no", davanti(*P("Conferma"), detto_no=True), LASCIA, SPOSTA)):
    ver(not U.nota(stato, risposta, chiesto) and U.premilo(stato, risposta, chiesto, True) is None, f"non lo preme: {perche}", U.nota(stato, risposta, chiesto))

# ---- «fatto», e in fondo c'e' ancora «Conferma»
AVANTI = [("pc_passi", '{"dove": "browser"}', "FATTI 2 GESTI SU 2.\n1. ✓ clicca «casella: Stufa a pellet»: «Stufa a pellet» ora e' spuntata\n2. ✓ clicca «pulsante: Vai avanti»: adesso sei su «Spazzacamino» (https://spazzacamino-verdolini.test/controlla)")]
UNO = [("pc_browser_clicca", '{"mano": 1, "nome": "Avanti"}', "Browser di Jack, mano 1: «Spazzacamino» (…) (CONTROLLO: adesso sei su «Spazzacamino» (…).)")]
FATTO = "Fatto: l'appuntamento è spostato a sabato 23 gennaio."
for fatti in (AVANTI, UNO):
    ver(bool(U.nota(davanti(*P("Torna indietro", "Conferma"), fatti=fatti), FATTO, SPOSTA)), "dice «fatto» al riepilogo", fatti[0][0])
ver(not U.nota(davanti(*P("Torna indietro", "Conferma"), fatti=AVANTI), "Non ho ancora confermato: manca il codice della tessera.", SPOSTA), "dice da se' che non e' confermato")
ver(not U.nota(davanti(*P("Conferma"), fatti=[("pc_browser_clicca", '{"mano": 1, "nome": "Conferma"}', "Browser di Jack (CONTROLLO: adesso sei su «Fatto» (…).)")]), FATTO, SPOSTA), "ci e' arrivato premendo Conferma: e' finita")
ver(not U.nota(davanti(("menu a tendina", "Giorno", "14 gennaio"), *P("Conferma"), fatti=AVANTI), FATTO, SPOSTA), "c'e' ancora un modulo: ci pensano gli altri controlli")
ver(not U.nota(davanti(*P("Conferma", "Invia"), fatti=AVANTI), FATTO, SPOSTA), "due pulsanti finali: non si sa quale")
ver("non l'ho premuto" in U.verita(davanti(*P("Conferma"), fatti=AVANTI), FATTO, SPOSTA) and not U.verita(davanti(*P("Conferma")), LASCIA, SPOSTA), "in fondo si dice la verita', se non l'ha gia' detta lui")

# ---- lo dice la pagina: «L'appuntamento cambia solo quando confermi.» (com'era andata: «ok» anche dall'AI che ricontrolla, e l'appuntamento e' rimasto il 14)
SITO = "https://spazzacamino-verdolini.test/controlla"
QUI = [*AVANTI, HA_SCRITTO]   # ci e' arrivato con «Vai avanti»


def pagina(*righe, voci=(("campo di testo", "Note per il tecnico", ""), ("casella", "Mandami un promemoria", ""), *P("Torna indietro", "Conferma")), chiesto=SPOSTA, fatti=AVANTI, segni=None, **altro):
    """La pagina davanti com'e' scritta nei testi del browser: i pulsanti numerati, e sotto le sue righe."""
    testo = (f"Browser di Jack, mano 1: «Spazzacamino Verdolini» ({SITO}) (CONTROLLO: adesso sei su «Spazzacamino Verdolini» ({SITO}).). Usa questi numeri con pc_browser_clicca (mano 1):\n"
             + "\n".join(f"{i}. {t}: {n}{(segni or {}).get(n, '')}" for i, (t, n, _d) in enumerate(voci, 1)) + "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in righe))
    return davanti(*voci, chiesto=chiesto, fatti=fatti, **{"dove_pc": {CHI: SITO}, "letti_pc": [str(fatti[-1][2]), testo], "browser_dove": {"1": "spazzacamino-verdolini.test"}, **altro})


SI = """L'appuntamento cambia solo quando confermi.
Controlla e conferma
La prenotazione vale solo dopo la conferma.
Hai fatto delle modifiche. Valgono solo quando le salvi.
La richiesta non è ancora stata inviata.
Non hai ancora confermato.
Finché non confermi il posto resta libero per gli altri.
Per completare la prenotazione premi Conferma.
Manca solo la conferma.
Ultimo passo: guarda che sia tutto giusto
Riepilogo: controlla i dati e invia la domanda
Confermi lo spostamento al 23 gennaio?
Ci siamo quasi!
Rileggi tutto, poi conferma.
Ci sono modifiche non salvate
La tua iscrizione non è ancora completa
Prima di confermare ricontrolla l'orario
Niente è definitivo finché non premi Conferma
Verifica che sia tutto giusto e premi Conferma
Vuoi confermare lo spostamento?
La modifica non è ancora valida
Review and confirm
Please check your details and submit
Your booking is not confirmed yet
Nothing is saved until you press Save
You have unsaved changes
One last step
Almost done!
To complete your booking, click Confirm.
Your appointment will only change once you confirm.
Bitte prüfen und bestätigen
Ihre Buchung ist noch nicht bestätigt.
Der Termin ändert sich erst, wenn Sie bestätigen.
Vérifiez et confirmez
Votre réservation n'est pas encore confirmée.
Modifications non enregistrées
Revisa y confirma
Tu reserva todavía no está confirmada
Cambios sin guardar
Verifique e confirme
A reserva ainda não está confirmada""".split("\n")
for riga in SI:
    s = pagina(riga, "Vengo: sabato 23 gennaio 2027, ore 9")
    ver(U.in_sospeso(s) == ("Conferma", riga) and U.nota(s, FATTO, SPOSTA) and U.premilo(s, FATTO, SPOSTA, True), f"«{riga}»: resta da confermare", U.in_sospeso(s))
NO = """Ti confermeremo l'appuntamento per telefono.
La prenotazione non è ancora confermata: ti abbiamo mandato una email, apri il link.
Richiesta in attesa di conferma da parte del medico
La prenotazione vale solo dopo la conferma del pagamento
Puoi disdire fino al giorno prima.
Confermi la disdetta?
Stai per annullare l'appuntamento: controlla e conferma
Non hai ancora prenotato nessuna visita.
Controlla la posta e conferma il tuo indirizzo.
Il tuo account non è ancora confermato
Prenotazione 318 | non ancora confermata
Stato: non ancora confermato
Verifica la disponibilità e prenota online
Il negozio conferma l'ordine entro domani.
Il calendario di giugno non è ancora definitivo.
Lo sconto vale solo se ti registri al sito.
Leggi il regolamento e conferma di averlo letto
I posti non sono ancora prenotati. Correggi quello che è segnato in rosso e manda di nuovo il modulo.
Questa pagina non è ancora completa: ci stiamo lavorando.
Lo spazzacamino passa ogni anno.
I posti si pagano in stazione, il giorno del viaggio.
We'll confirm your booking by email.
Your request is pending approval and not confirmed yet
Check your inbox and confirm your address
Do you want to cancel this booking?
Der Arzt bestätigt den Termin
Nous vous confirmerons par e-mail
Te confirmaremos la reserva por correo""".split("\n")
for riga in NO:
    s = pagina(riga, "Vengo: sabato 23 gennaio 2027, ore 9")
    ver(U.in_sospeso(s) == ("", "") and not U.fatto_certo(s) and not U.nota(s, FATTO, SPOSTA), f"«{riga}»: non dice che tocca a lui", U.in_sospeso(s))
s = pagina("Controlla e conferma", "Vengo: sabato 23 gennaio 2027, ore 9", "L'appuntamento cambia solo quando confermi.")
ver(U.in_sospeso(s)[1] == "L'appuntamento cambia solo quando confermi.", "fra due righe si dice quella piu' chiara", U.in_sospeso(s))
certo = U.fatto_certo(s)
ver("«L'appuntamento cambia solo quando confermi.»" in certo and "«Conferma» non e' stato premuto" in certo and "non e' finito" in certo, "la riga per l'AI che ricontrolla", certo)
ver("La pagina lo dice: «L'appuntamento cambia solo quando confermi.»" in U.nota(s, FATTO, SPOSTA), "e per quella che lavora", U.nota(s, FATTO, SPOSTA))
IN_SOSPESO = ("Controlla e conferma", "L'appuntamento cambia solo quando confermi.")
for perche, s in (("dice anche «spostato»: e' fatto", pagina(*IN_SOSPESO, "Appuntamento spostato: ti aspettiamo sabato 23.")), ("dice anche «e' stato cambiato»", pagina(*IN_SOSPESO, "Il tuo appuntamento è stato cambiato.")), ("dice anche «confermata»", pagina(*IN_SOSPESO, "Prenotazione confermata, a presto!")), ("i pulsanti finali sono due", pagina(*IN_SOSPESO, voci=P("Conferma", "Invia la richiesta"))), ("«Conferma» non c'e'", pagina(*IN_SOSPESO, voci=P("Torna indietro"))),
                  ("e' spento", pagina(*IN_SOSPESO, voci=P("Torna indietro", "Conferma"), spenti_pc={CHI: (2,)})), ("paga", pagina(*IN_SOSPESO, voci=P("Conferma e paga"))), ("compra", pagina(*IN_SOSPESO, voci=P("Conferma l'ordine"))),
                  ("l'utente ha detto di no", pagina(*IN_SOSPESO, detto_no=True)), ("«non confermare»", pagina(*IN_SOSPESO, chiesto=SPOSTA + " Non confermare, la guardo prima io.")), ("solo da guardare (piano)", pagina(*IN_SOSPESO, modo="piano")),
                  ("l'ha gia' premuto", pagina(*IN_SOSPESO, fatti=[*AVANTI, ("pc_browser_clicca", '{"mano": 1, "nome": "Conferma"}', "PREMUTO «Conferma». NON SI VEDE UNA CONFERMA")])),
                  ("un controllo l'ha appena fermato", pagina(*IN_SOSPESO, fatti=[*AVANTI, ("pc_browser_clicca", '{"mano": 1, "nome": "Conferma"}', "NON PREMUTO: prima controlla «Conferma»")])),
                  ("e' un'altra pagina: di questa non si e' letto niente", pagina(*IN_SOSPESO, dove_pc={CHI: SITO + "/fine"})), ("e' un programma del computer", {**pagina(*IN_SOSPESO), "elenco_davanti": ("computer", "PC1", "")}),
                  ("dopo c'e' un'altra tappa: si conferma alla fine", pagina(*IN_SOSPESO, tappe={"ora": 0, "tutte": [{"fai": "Sposta l'appuntamento al primo sabato libero"}, {"fai": "Aggiungi la stufa a pellet e conferma"}]}))):
    ver(U.in_sospeso(s) == ("", "") and not U.fatto_certo(s), f"non e' in sospeso, o non si sa: {perche}", U.in_sospeso(s))
# «Non hai ancora confermato» puo' essere un'altra cosa che il sito ha li' da prima: vale solo se quella pagina e' il suo lavoro
APERTA = [HA_SCRITTO, ("pc_browser_clicca", '{"mano": 1, "nome": "Area personale"}', "Browser di Jack, mano 1: «Spazzacamino» (…) (CONTROLLO: adesso sei su «Spazzacamino» (…).)")]
ver(U.in_sospeso(pagina("Non hai ancora confermato la riunione del 12.", fatti=APERTA)) == ("", ""), "ci e' arrivato con un link: quello in sospeso non e' suo")
ver(U.in_sospeso(pagina("Non hai ancora confermato l'appuntamento.", fatti=[*APERTA, HA_SCRITTO]))[0] == "Conferma", "ma se li' ha scritto qualcosa si'")
ver(U.in_sospeso(pagina("L'appuntamento cambia solo quando confermi.", fatti=APERTA))[0] == "Conferma", "e «cambia solo quando confermi» parla di quello che ha davanti, comunque ci sia arrivato")
LUNGA = [("pc_passi", "{}", "FATTI 9 GESTI SU 9.\n1. ✓ scrivi «" + "x" * 1290)]   # nei fatti resta solo l'inizio: la fine e' nei testi letti
s = pagina("Non hai ancora confermato.", fatti=LUNGA)
s["letti_pc"][0] = LUNGA[0][2] + "\n9. ✓ clicca «Avanti»: adesso sei su «Spazzacamino Verdolini» (…)"
ver(U.in_sospeso(s)[0] == "Conferma", "una fila lunga, con «Avanti» in fondo")

# ---- una cosa obbligatoria ancora vuota: il regolamento non lo accetta l'app, e a Jack lo si dice
OBBLIGO = {"Ho letto il regolamento": " (non spuntata, obbligatorio)", "Codice della tessera": " (obbligatorio)"}
for cosa in (("casella", "Ho letto il regolamento", ""), ("campo di testo", "Codice della tessera", "")):
    s = pagina(*IN_SOSPESO, voci=(cosa, *P("Torna indietro", "Conferma")), segni=OBBLIGO)
    n = U.nota(s, FATTO, SPOSTA)
    ver(f"«{cosa[1]}», che e' obbligatorio" in n and "chiediglielo" in n and U.premilo(s, FATTO, SPOSTA, True) is None and f"Prima vuole «{cosa[1]}»" in U.fatto_certo(s) and "chiesto a lui" in U.fatto_certo(s), f"manca «{cosa[1]}»: lo si dice, e l'app non preme", n)

# ---- «Prenota», «Richiedi», «Iscriviti»: lo stesso clic, con a chi va: cosi' la conferma la da' l'utente
TAVOLO, ORA = "Prenotami un tavolo per due sabato sera sul sito della trattoria. Sono Dario Lupi.", "Ora clicca «{}»."
MODULO = (("campo di testo", "Nome", "Dario Lupi"), ("campo di testo", "Persone", "2"), ("campo di testo", "Note", ""), ("menu a tendina", "Turno", "20:00"), ("menu a tendina", "Occasione (facoltativo)", "Scegli"))


def chi_preme(bottone, voci=MODULO, chiesto=TAVOLO, righe=("Il tavolo resta tenuto per venti minuti.",), risposta="", **altro):
    s = pagina(*righe, voci=(*voci, *P(bottone)), chiesto=chiesto, **altro)
    risposta = risposta or ORA.format(bottone)
    U.nota(s, risposta, chiesto)
    return U.premilo(s, risposta, chiesto, True)


for bottone, chiesto in (("Prenota il tavolo", TAVOLO), ("Prenota", TAVOLO), ("Prenota ora", TAVOLO), ("Richiedi la prenotazione", TAVOLO), ("Conferma la prenotazione", TAVOLO), ("Conferma prenotazione", TAVOLO), ("Book a table", TAVOLO), ("Reserve", TAVOLO), ("Réserver", TAVOLO), ("Reservar", TAVOLO),
                         ("Iscriviti", "Iscrivimi alla camminata di domenica sul sito del rifugio, sono Dario Lupi"), ("Iscriviti alla gara", "Iscrivimi alla gara di domenica, sono Dario Lupi"), ("Registrati", "Registrami al convegno del 12, sono Dario Lupi"), ("Sign up", "Sign me up for the workshop, I'm Dario Lupi"), ("Sign up for the race", "Sign me up for the race, I'm Dario Lupi"), ("Prendi appuntamento", "Prendimi un appuntamento dal veterinario, sono Dario Lupi"),
                         ("Richiedi il preventivo", "Chiedi il preventivo per la caldaia sul sito, sono Dario Lupi")):
    c = chi_preme(bottone, chiesto=chiesto)
    ver(c == ("pc_browser_clicca", {"mano": 1, "nome": bottone, "manda_a": "spazzacamino-verdolini.test", "spiegazione": f"Premo «{bottone}»"}), f"«{bottone}»: si apre la conferma, non si preme di nascosto", c)
for perche, c in (("non si sa di che sito e'", chi_preme("Prenota il tavolo", browser_dove={})), ("paga", chi_preme("Prenota e paga")), ("ha il prezzo nel nome", chi_preme("Prenota (72,00 €)")), ("compra", chi_preme("Ordina")), ("compra (in inglese)", chi_preme("Order now")), ("manda un ordine", chi_preme("Conferma ordine")),
                  ("c'e' il numero della carta", chi_preme("Prenota", voci=(*MODULO, ("campo di testo", "Numero della carta", "")))), ("c'e' da scegliere come pagare", chi_preme("Prenota", voci=(*MODULO, ("scelta", "Carta di credito", "scelta")))), ("vuole una password", chi_preme("Prenota", voci=(*MODULO, ("campo di testo", "Password", "")))),
                  ("addebita subito", chi_preme("Conferma la prenotazione", righe=("Premendo verranno addebitati 72 € sulla carta che finisce per 4242.",))), ("c'e' una carta salvata", chi_preme("Conferma la prenotazione", righe=("Pagamento: Visa **** 4242",))), ("c'e' un totale da pagare", chi_preme("Conferma la prenotazione", righe=("Totale da pagare: 72 €",))),
                  ("una tendina e' ancora da scegliere", chi_preme("Prenota", voci=(*MODULO, ("menu a tendina", "Giorno", "Scegli il giorno")))), ("e' tutto vuoto", chi_preme("Prenota", voci=(("campo di testo", "Nome", ""), ("casella", "Mandatemi le offerte", "")))),
                  ("«poi prenoto io»", chi_preme("Prenota", chiesto=TAVOLO + " Riempi tutto, poi prenoto io.")), ("ha gia' detto di no", chi_preme("Prenota", detto_no=True)), ("la newsletter", chi_preme("Iscriviti")), ("la newsletter di un sito dove si iscrive", chi_preme("Iscriviti alla newsletter")),
                  ("apre un account che nessuno ha chiesto", chi_preme("Registrati")), ("apre un account che nessuno ha chiesto (in inglese)", chi_preme("Sign up"))):
    ver(c is None, f"non si preme e non si chiede: {perche}", c)
ISCRIVI = "Iscrivimi alla gara di domenica, sono Dario Lupi"
ver(chi_preme("Iscriviti alla newsletter", chiesto=ISCRIVI) is None and chi_preme("Aggiungi al carrello", chiesto=ISCRIVI) is None, "«iscrivimi alla gara»: la newsletter e il carrello non c'entrano")
ver(chi_preme("Iscriviti alla newsletter", chiesto="Iscrivimi alla newsletter della trattoria, sono Dario Lupi") is not None, "ma se vuole proprio quella si'")
c = chi_preme("Register reading", chiesto="Enter my meter reading, it's 4215")
ver(c and "manda_a" not in c[1], "«Register reading» registra una lettura: non e' un account, e si preme come sempre", c)
PIENO = (*MODULO, *P("Torna indietro"))
c = chi_preme("Conferma", voci=PIENO, righe=("Controlla i dati e conferma.",), risposta="Fatto: il tavolo è prenotato per sabato.")
ver(c and c[1].get("manda_a") == "spazzacamino-verdolini.test", "«Conferma» sotto un modulo pieno, e non in fondo a un riepilogo: lo vede prima l'utente", c)
c = chi_preme("Salva le modifiche", voci=PIENO, righe=("Hai fatto delle modifiche. Valgono solo quando le salvi.",), risposta="Fatto: il tavolo è prenotato per sabato.")
ver(c and "manda_a" not in c[1], "«Salva le modifiche» si preme come sempre", c)
# «Non posso inventare il numero di telefono: serve quello che mi hai dato tu.»: far confermare un modulo a cui manca un dato non serve a nessuno (visto in un lavoro vero, 26/12/2026)
for t in ("Non posso inventare il numero di telefono: serve quello che mi hai dato tu.", "Mi serve il numero di telefono per finire.", "Mi servono ancora l'indirizzo e il telefono.", "Manca il telefono: la pagina lo vuole.", "Mancano l'indirizzo e il telefono.", "Dimmi il tuo indirizzo e finisco.",
          "Dammi l'email e prenoto.", "Ho bisogno del tuo codice fiscale.", "Fammi sapere la data di nascita di Giulia.", "Qual è il tuo numero?", "Per finire serve il cognome.", "I still need your phone number.", "Please provide your email address.", "I'm missing the surname.",
          "Tell me your address and I'll finish.", "Ich brauche noch deine Telefonnummer.", "Il me faut votre numéro de téléphone.", "Necesito tu número de teléfono.", "Falta o seu telefone.", "Non voglio inventare un indirizzo.", "Quali sono i dati di Giulia?", "What's your phone number?"):
    ver(U.chiede_un_dato(t) and chi_preme("Prenota", risposta=t + " Poi clicca «Prenota».") is None, f"chiede un dato, e non si preme: «{t}»")
for t in ("Ho riempito tutto: nome, telefono e numero di persone. Manca solo «Prenota».", "Ora premi «Prenota» per confermare i dati.", "Non c'è altro da sistemare: tutti i campi sono già compilati (nome, telefono). Clicca «Prenota».", "Manca solo da premere «Prenota» con i dati che mi hai dato.",
          "Il modulo è pronto: nome Dario Lupi, telefono scritto, 2 persone. Clicca «Prenota».", "All set: name, phone and date are filled in. Just press «Prenota».", "Non serve altro: premi «Prenota».", "Basta un clic su «Prenota».", "Ho messo l'indirizzo e la data che mi hai detto. Resta da premere «Prenota».",
          "Il numero di telefono è scritto col prefisso. Tocca «Prenota»."):
    ver(not U.chiede_un_dato(t) and chi_preme("Prenota", risposta=t) is not None, f"e' tutto pronto, si apre la conferma: «{t}»", chi_preme("Prenota", risposta=t))
ver(not any(map(U.chiede_un_dato, ("", None, 5, ["x"], "Manca il conferma finale: clicca il pulsante **Conferma** per salvare il nuovo appuntamento al 23 gennaio."))), "«manca la conferma» non e' un dato")
COL_TELEFONO, SENZA = (*MODULO, ("campo di testo", "Telefono", "333 5550118")), (*MODULO, ("campo di testo", "Telefono", ""))


def dopo_un_no(voci, avviso, righe=("Il tavolo resta tenuto per venti minuti.",), segni=None):
    s = pagina(*righe, voci=(*voci, *P("Prenota")), chiesto=TAVOLO, segni=segni)
    s["letti_pc"] = [s["letti_pc"][-1].replace(" (CONTROLLO: ", f" (CONTROLLO: la pagina avvisa: «{avviso}»; "), s["letti_pc"][-1]] if avviso else s["letti_pc"]
    n = U.nota(s, ORA.format("Prenota"), TAVOLO)
    return U._da_riempire(s, CHI), n, U.premilo(s, ORA.format("Prenota"), TAVOLO, True)


for avviso in ("Scrivi il nome, l'indirizzo e il telefono.", "Inserisci un telefono", "Manca il telefono", "Il telefono è obbligatorio", "Telefono: campo obbligatorio", "Completa il campo Telefono", "Please enter your telefono", "Serve anche il telefono"):
    d, n, c = dopo_un_no(SENZA, avviso)
    ver(d == "Telefono" and "«Telefono», che e' obbligatorio" in n and "chiediglielo" in n and c is None, f"la pagina l'ha appena chiesto, ed e' ancora vuoto: «{avviso}»", (d, n, c))
    d, n, c = dopo_un_no(COL_TELEFONO, avviso)
    ver(not d and "obbligatorio" not in n and c is not None, f"...adesso c'e', e si apre la conferma: «{avviso}»", (d, n, c))
for avviso in ("Il telefono, se vuoi, lo puoi aggiungere dopo", "Ti abbiamo mandato un messaggio al telefono", "Scrivi il nome di chi viene", ""):
    ver(dopo_un_no(SENZA, avviso)[0] == "" and dopo_un_no(SENZA, avviso)[2] is not None, f"non e' «Telefono» che vuole: «{avviso}»", dopo_un_no(SENZA, avviso))
ver(dopo_un_no(SENZA, "", righe=("Il telefono è obbligatorio.",))[0] == "Telefono" and dopo_un_no(SENZA, "", righe=("Al telefono rispondiamo dalle 9 alle 12.", "Scrivi qui il telefono, le note e quello che vuoi."))[0] == "", "scritto nella pagina: solo se dice che e' obbligatorio")
ver(dopo_un_no(SENZA, "", segni={"Telefono": " (da correggere: manca)"})[2] is None and "«Telefono»" in dopo_un_no(SENZA, "", segni={"Telefono": " (da correggere: manca)"})[1], "«da correggere: manca», come lo segna il computer")
ver(dopo_un_no((*MODULO, ("campo di testo", "Telefono (facoltativo)", "")), "Scrivi il telefono")[0] == "", "facoltativo resta facoltativo")
ver("manda_a" not in (chi_preme("Submit price range", voci=(("campo di testo", "Prezzo minimo", "20"), ("campo di testo", "Prezzo massimo", "60")), chiesto="Find me running shoes under 60 euros and book them") or ("", {}))[1] and not U.fa_partire("Submit price range") and U.fa_partire("Submit request"), "«Submit price range» filtra l'elenco, non manda niente")

ver(chi_preme("Prenota", righe=("Totale da pagare in stazione: 12 €", "I posti si pagano alla cassa.")) is not None, "si paga sul posto: premere non paga niente")
ver(chi_preme("Invia la richiesta") == ("pc_browser_clicca", {"mano": 1, "nome": "Invia la richiesta", "spiegazione": "Premo l'ultimo pulsante"}), "«Invia la richiesta» la conferma la chiede gia' da solo", chi_preme("Invia la richiesta"))
s = davanti(*P("Prenota il tavolo"), chiesto=TAVOLO, elenco_davanti=("computer", "PC1", ""), elenchi_pc={("computer", "PC1", ""): dict(enumerate(P("Prenota il tavolo"), 1))})
U.nota(s, ORA.format("Prenota il tavolo"), TAVOLO)
ver(s.get("ultimo_clic") and U.premilo(s, ORA.format("Prenota il tavolo"), TAVOLO, True) is None, "in un programma del computer quello che prenota lo preme lei, non l'app da sola", s.get("ultimo_clic"))

for t in ("Chiedi un preventivo per la caldaia", "Richiedimi il duplicato della tessera", "chiedi l'appuntamento per il passaporto", "Request a quote for the boiler", "Demande un devis pour la chaudière", "Devi richiedere un sopralluogo per il tetto", "Prendimi un appuntamento dal veterinario", "Prendi due biglietti per sabato"):
    ver(mai_salvato._da_salvare(t), f"c'e' un modulo da mandare: «{t}»")
for t in ("Quanto costa un preventivo?", "Chiedimi se ti serve altro", "Che cosa si richiede per la visita?", "Che informazioni ci sono sul sito?", "What does the quote say?", "Che appuntamenti ho domani?", "A che ora prende servizio il medico?", "Quanto spendo? Chiedimi le informazioni che ti servono", "Quali file ho? Chiedimi il permesso se serve"):
    ver(not mai_salvato._da_salvare(t), f"vuole solo sapere: «{t}»")

PROGRAMMA = ("computer", "PC1", "")
for bottone, si in (("Conferma prenotazione", True), ("Conferma e invia al magazzino", True), ("Registra", True), ("Register reading", True), ("Prenota la visita", False), ("Richiedi il pezzo", False)):
    s = davanti(*P(bottone), chiesto="Prenota la visita di Argo per giovedì alle 10 nel programma del veterinario", elenco_davanti=PROGRAMMA, elenchi_pc={PROGRAMMA: dict(enumerate(P(bottone), 1))})
    U.nota(s, ORA.format(bottone), s["chiesto"])
    c = U.premilo(s, ORA.format(bottone), s["chiesto"], True)
    ver((c == ("pc_clicca_elemento", {"nome": bottone, "spiegazione": "Premo l'ultimo pulsante"})) if si else c is None, f"in un programma del computer «{bottone}» resta com'era: {'lo preme' if si else 'lo lascia a lei'}", c)

# ---- che cosa si fa vedere, dove i campi non ci sono piu'
RIGHE = ("Controlla e conferma", "Appuntamento: SC-2071, Lidia Moretti", "Vengo: sabato 23 gennaio 2027, ore 9", "Pulisco | camino, stufa a pellet", "L'appuntamento cambia solo quando confermi.")
r = U.riepilogo(pagina(*RIGHE), 1, "Conferma")
ver(r == {"Appuntamento": "SC-2071, Lidia Moretti", "Vengo": "sabato 23 gennaio 2027, ore 9", "Pulisco": "camino, stufa a pellet"}, "le righe del riepilogo, senza «controlla e conferma»", r)
ver(U.riepilogo(pagina("Sabato 23 gennaio, ore 9", "Camino e stufa a pellet", "Controlla e conferma"), 1, "Conferma") == {"Sabato 23 gennaio, ore 9": "", "Camino e stufa a pellet": ""}, "anche senza i due punti")
ver(U.riepilogo(pagina(*RIGHE), 1, "Torna indietro") == {} and U.riepilogo(pagina("Scegli il giorno", fatti=APERTA), 1, "Conferma") == {} and U.riepilogo(pagina(*RIGHE), 2, "Conferma") == {}, "per un altro pulsante, un'altra pagina o un'altra mano niente")

# ---- una pagina che addebita la carta: «Conferma» non lo preme l'app e non lo preme l'AI (27/12/2026). Resta all'utente, e «Fatto» non si dice
NUOTO = "iscrivimi al corso di nuoto del martedì sul sito palestra-verdolini.test, a nome Dario Lupi"
ADDEBITA = ("Riepilogo", "Corso di nuoto, martedì ore 19", "Totale da pagare: 45,00 €", "L'importo verrà addebitato sulla carta Visa che termina con 4411")
for righe, bottone, perche in ((ADDEBITA, "Conferma", "la pagina dice che addebita la carta"), (("Riepilogo", "Corso di nuoto", "Pagamento con la carta salvata •••• 4411"), "Conferma 45 €", "il pulsante porta l'importo"),
                               (("Riepilogo", "You will be charged 45.00 today"), "Confirm", "in inglese"), (("Riepilogo", "Pagamento immediato alla conferma"), "Conferma iscrizione", "pagamento immediato"),
                               (("Riepilogo", "Da pagare adesso: 45,00 €"), "Completa", "da pagare adesso")):
    for risposta in (f"È tutto pronto: per completare clicca «{bottone}».", "Fatto: ti ho iscritto al corso di nuoto del martedì."):
        s = pagina(*righe, voci=P("Torna indietro", bottone), chiesto=NUOTO)
        detto = U.nota(s, risposta, NUOTO)
        ver(U.premilo(s, risposta, NUOTO, True) is None and "Premilo adesso" not in detto, f"{perche}: «{bottone}» non lo preme l'app («{risposta[:22]}…»)", (U.premilo(s, risposta, NUOTO, True), detto[:120]))
    s = pagina(*righe, voci=P("Torna indietro", bottone), chiesto=NUOTO)
    ver(bool(U.paga_davvero(s, 1, bottone)) and U.paga_davvero(s, 1, "Torna indietro") == "" and U.paga_davvero(s, 2, bottone) == "", f"{perche}: nemmeno l'AI preme «{bottone}»; «Torna indietro» si'", U.paga_davvero(s, 1, bottone))
    s["paga_lui"] = bottone
    ver("lo preme l'utente" in U.nota(s, "Fatto: ti ho iscritto.", NUOTO) and U.nota(s, f"È tutto pronto: per finire premi tu «{bottone}».", NUOTO) == "" and bottone in U.verita(s, "Fatto: ti ho iscritto.", NUOTO)
        and U.verita(s, f"Ho preparato tutto: per pagare premi tu «{bottone}».", NUOTO) == "", f"{perche}: a «Fatto» si dice che «{bottone}» non e' stato premuto; a chi lo lascia all'utente niente")
# dove non si paga adesso il pulsante si preme come sempre
for righe, bottone in ((("Riepilogo", "Corso di nuoto", "Costo: 45,00 €, da pagare in palestra"), "Conferma"), (("Riepilogo", "Corso di nuoto, martedì ore 19"), "Conferma iscrizione"), (("Il tavolo resta tenuto per venti minuti.",), "Conferma"),
                       (("Riepilogo", "Totale da pagare alla consegna: 45,00 €"), "Conferma"), (("Riepilogo", "Accettiamo Visa e Mastercard in negozio"), "Conferma")):
    s = pagina(*righe, voci=P("Torna indietro", bottone), chiesto=NUOTO)
    ver(U.paga_davvero(s, 1, bottone) == "", f"«{righe[-1][:40]}»: l'AI «{bottone}» lo puo' premere", U.paga_davvero(s, 1, bottone))
ver(U.paga_davvero({}, 1, "Conferma") == "" and U.paga_davvero({"sul_pc": True}, None, None) == "" and U._lasciato_a_lui({}) == "" and U._lasciato_a_lui({"paga_lui": "Conferma"}) == "", "stato vuoto: niente")

# ---- qualunque cosa arrivi, e in fretta
for x in ({}, {"sul_pc": True}, {"elenco_davanti": CHI}, {"elenco_davanti": CHI, "elenchi_pc": {CHI: {1: ("pulsante", "Conferma", "")}}, "letti_pc": [None, 5, ""], "dove_pc": {CHI: None}, "fatti_pc": [None, ("a",), ("a", None, None)]}):
    ver(U.in_sospeso(x) == ("", "") and U.fatto_certo(x) == "" and U.riepilogo(x, 1, "Conferma") == {} and U.col_si(x, 1, "Prenota") is None, f"stato a meta' ({', '.join(x) or 'vuoto'}): niente")
piu_lento = ("", 0.0)
for lungo in ("solo quando " * 5000, "non e ancora " * 5000, "controlla " * 6000, "per completare " * 4000, "a" * 60000, "| " * 30000, "riga breve\n· " * 9000, "«" * 30000, "review " * 8000, "modifiche " * 6000, "finche non " * 5000, "confermi " * 6000, ": " * 20000, "1. pulsante: Conferma (" * 4000, "(" * 40000):
    s = pagina(lungo, "Vengo: sabato")
    t0 = time.time()
    U.in_sospeso(s), U.nota(s, FATTO, SPOSTA), U.riepilogo(s, 1, "Conferma"), U.col_si(s, 1, "Prenota"), U._da_riempire(s, CHI)
    piu_lento = max(piu_lento, (lungo[:20], time.time() - t0), key=lambda x: x[1])
ver(piu_lento[1] < 1.5, "con testi enormi resta svelto", piu_lento)
fine()
