"""«Manca la conferma finale: clicca il pulsante Conferma», quando Conferma era davanti a Jack (AI vera, 26/12/2026). Uso: python tests/test_ultimo_clic.py"""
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
s = davanti(*P("Prenota il tavolo"))
U.nota(s, "Ora clicca «Prenota il tavolo».", "Prenotami un tavolo per due sabato sera sul sito della trattoria.")
ver(s.get("ultimo_clic") and U.premilo(s, "Ora clicca «Prenota il tavolo».", "Prenotami un tavolo per due sabato sera sul sito della trattoria.", True) is None, "chi prenota lo preme lei, non l'app da sola", s.get("ultimo_clic"))
fine()
