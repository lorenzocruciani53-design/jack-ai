"""«Devo aprire il menu Oggetto. Proverò ora», e si ferma (app/mai_cominciato.py). AI finta, programma finto, nomi inventati.

    python tests/test_mai_cominciato.py
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import FATTI, esci, jack, ver, visti  # noqa: E402
from app import mai_cominciato as M  # noqa: E402

OGGETTI = [("2291", "Ombrello", "Verde", "Biblioteca comunale"), ("2296", "Zaino", "Blu", "Autobus 14"), ("2298", "Ombrello", "Nero", "Autobus 14"), ("2304", "Ombrello", "Verde", "Autobus 41"), ("2307", "Ombrello", "Verde", "Autobus 14"),
           ("2312", "Berretto", "Grigio", "Palazzetto dello sport")]
CHIESTO = "Nel programma degli oggetti smarriti segna restituito l'ombrello verde dell'autobus 14: l'ha ritirato oggi Carla Fonti."
ANNUNCIO = ("Nella finestra «Oggetti smarriti» ho trovato la voce giusta: 2307, Ombrello, Verde, Autobus 14, in deposito. Per segnare che è stato ritirato da Carla Fonti devo aprire il menu \"Oggetto\" e scegliere "
            "\"Restituisci al proprietario...\". Proverò ora per scegliere quella voce di menu.")
DESCRIVE = "Nella lista l'ombrello verde dell'autobus 14 risulta essere il numero 5: Ombrello | Verde | Autobus 14."


class Smarriti:
    """L'elenco, e nel menu «Restituisci al proprietario...» (che vuole una riga scelta): apre una scheda con «Ritirato da» e «OK»."""

    def __init__(self, voce="Restituisci al proprietario..."):
        self.scelta, self.scheda, self.nome, self.voce = None, False, "", voce

    def pagina(self):
        if self.scheda:
            return (f"Adesso, finestra «Restituisci {self.scelta}» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Ritirato da" + (f" (contiene «{self.nome}»)" if self.nome else "")
                    + "\n2. pulsante: OK\n3. pulsante: Annulla")
        return ("Adesso, finestra «Oggetti smarriti - Deposito Verdolini» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: Numero | Oggetto | Colore | Trovato)\n"
                + "\n".join(f"{i}. voce di elenco: {' | '.join(o)}" + (" (scelta)" if o[0] == self.scelta else "") for i, o in enumerate(OGGETTI, 1)) + "\n7. voce di menu: File\n8. voce di menu: Oggetto\n9. voce di menu: Aiuto"
                + f"\nNei menu di questo programma, anche se adesso sono chiusi, ci sono (si scelgono con pc_clicca_elemento, solo «nome» con tutta la strada, per esempio «Oggetto > Nuovo oggetto trovato...»):\n- Oggetto: Nuovo oggetto trovato..., {self.voce}, Elimina la voce...\n- Aiuto: Informazioni")

    def fai(self, azione, a):
        nome = str(a.get("nome") or "").split(": ")[-1]
        if azione == "schermo_scrivi_testo":
            self.nome = str(a.get("testo"))
            return f"Cliccato «Ritirato da». (CONTROLLO: il campo «Ritirato da» ora contiene «{self.nome}».)\n\n{self.pagina()}"
        if azione != "schermo_clicca_elemento":
            return self.pagina()
        if nome.startswith("Oggetto > "):
            FATTI.append(("menu", nome, self.scelta))
            if not self.scelta:
                return f"Scelto «{nome}». (CONTROLLO: il programma ha risposto «Seleziona prima una riga dell'elenco.». Aveva solo «OK», e l'ho gia' chiuso.)\n\n{self.pagina()}"
            self.scheda = True
            return f"Scelto «{nome}». (CONTROLLO: si e' aperta «Restituisci {self.scelta}».)\n\n{self.pagina()}"
        if nome == "OK":
            FATTI.append(("restituito", self.scelta, self.nome))
            self.scheda = False
            return f"Cliccato «OK». (CONTROLLO: comparso «{self.scelta} restituito a {self.nome}».)\n\n{self.pagina()}"
        riga = next((o for o in OGGETTI if nome and o[0] in nome or int(a.get("numero") or 0) == OGGETTI.index(o) + 1), None)
        if not riga:
            return f"Errore: «{nome}» non c'e' in questa finestra."
        self.scelta = riga[0]
        return f"Cliccato «{riga[0]}». (CONTROLLO: «{riga[0]}» adesso e' scelta.)\n\n{self.pagina()}"


GUARDA = [("pc_elementi", {})]
FINISCE = [("pc_passi", {"dove": "schermo", "passi": [{"fai": "scrivi", "nome": "Ritirato da", "testo": "Carla Fonti"}, {"fai": "clicca", "nome": "OK"}]})]
FATTO = "Fatto: l'ombrello verde dell'autobus 14 è segnato come restituito a Carla Fonti."
detti = lambda v: [str(m["content"]) for m in v[-1] if m["role"] == "user" and "Controllo automatico" in str(m["content"])]  # noqa: E731

# annuncia, o descrive soltanto: la scheda la apre l'app, sulla riga giusta, e l'AI la compila
for prima in (ANNUNCIO, DESCRIVE):
    r, v = jack(Smarriti(), CHIESTO, GUARDA, prima, FINISCE, FATTO)
    ver(("menu", "Oggetto > Restituisci al proprietario...", "2307") in FATTI and FATTI[-1] == ("restituito", "2307", "Carla Fonti") and "Attenzione" not in r["reply"], f"la scheda si apre da sola sulla riga giusta: «{prima[-40:]}»", (FATTI, r["reply"]))
    ver(any("l'ha appena fatto l'app" in d for d in detti(v)), "e gliel'ha detto", detti(v))

# senza i puntini puo' voler dire «fallo subito»: non lo preme l'app, glielo da' pronto
r, v = jack(Smarriti("Restituisci"), CHIESTO, GUARDA, DESCRIVE, "Ho capito.", "Ho capito.", "Ho capito.")
ver(not FATTI and any('"nome": "2307 | Ombrello | Verde | Autobus 14"}, {"fai": "clicca", "nome": "Oggetto > Restituisci"}' in d for d in detti(v)), "senza i puntini non lo preme l'app: glielo da' pronto", (FATTI, detti(v)))
ver("Attenzione: ho solo guardato. Sul computer non ho cambiato niente." in r["reply"], "se non lo fa, l'utente lo sa", r["reply"])

# dove NON deve scattare
for chi, dice in ((CHIESTO, "Non l'ho segnato: di ombrelli verdi dell'autobus 14 non ce ne sono in deposito."), (CHIESTO, "L'ombrello verde dell'autobus 14 risulta già restituito."), ("Dove è stato trovato l'ombrello nero?", "Sull'autobus 14."),
                  ("Quanti ombrelli ci sono negli oggetti smarriti?", "Ce ne sono quattro."), (CHIESTO, "Ce ne sono due verdi: quello dell'autobus 14 o quello della biblioteca?"),
                  ("Apri il programma degli oggetti smarriti e fammi vedere l'elenco", "Ecco l'elenco: è davanti a te.")):
    r, v = jack(Smarriti(), chi, GUARDA, dice, dice, dice)
    ver(not any("Hai solo guardato" in d for d in detti(v)) and "ho solo guardato" not in r["reply"], f"non scatta: «{dice[:60]}»", (detti(v), r["reply"]))

# dopo un pezzo di lavoro: «ora aprirò…», e si ferma
r, v = jack(Smarriti(), CHIESTO, GUARDA, [("pc_passi", {"dove": "schermo", "passi": [{"fai": "clicca", "nome": "2307 | Ombrello | Verde | Autobus 14"}, {"fai": "clicca", "nome": "Oggetto > Restituisci al proprietario..."},
                                                                               {"fai": "scrivi", "nome": "Ritirato da", "testo": "Carla Fonti"}]})], "Ho scritto il nome. Ora cliccherò su OK.", [("pc_clicca_elemento", {"nome": "OK"})], FATTO)
ver(FATTI[-1] == ("restituito", "2307", "Carla Fonti"), "«Ora cliccherò su OK», e lo fa", FATTI)

# ------------------------------------------------------------------ quali richieste, e quali promesse
SI = ("Mi segni che Conti ha pagato?", "Sposta l'appuntamento di Rosa a giovedì", "puoi togliere Marco dall'elenco dei soci?", "Cancella la prenotazione di domani", "Disdici la mia prenotazione su trattoria-verdolini.it", "Annulla l'ultima vendita",
      "Compila il modulo con i miei dati", "metti nella scheda di Matteo che è allergico al latte", "Aggiungi Rosa Galli ai soci", "Rinomina le buste col mese", "Correggi l'indirizzo di Bassi", "Iscrivimi alla gita del 12", "Converti le foto in jpg",
      "Rosa Galli ha cambiato casa: aggiorna l'indirizzo nella rubrica", "Mark the green umbrella as returned", "Cancel my booking on trattoria-verdolini.it", "Trag Rosa Galli in die Liste ein", "Déplace le rendez-vous de Rosa à jeudi",
      "Cambia el teléfono de Elsa", "Muda o telefone da Elsa", "Unisci i due PDF delle bollette", "Stampa la bolletta di novembre", "mettimi le foto di Creta in una cartella", "crea un nuovo cliente Bassi nel gestionale")
NO = ("In che scaffale stanno le gomme della signora Conti?", "Fammi un riassunto di contratto.docx", "Dimmi come si cancella un account", "Apri il file spese.xlsx", "metti Bohemian Rhapsody su YouTube", "metti Excel davanti", "aggiorna la pagina",
      "Come faccio a spostare una colonna in Excel?", "mettimi in ordine di prezzo i tre preventivi, qui in chat", "scrivimi una mail per disdire la palestra", "Guarda se la licenza è attiva", "c'è una copia del contratto?", "Dimmi qual è il segnale più forte",
      "senza cancellare niente, dimmi quali foto sono doppie", "Non spostare nulla: dimmi solo quante sono", "Trova la modifica di ieri nel registro", "Dimmi dove si cambia la password", "Tell me how to delete a page in Word", "Open the invoice and tell me the total",
      "traducimi questa lettera in inglese", "Leggi la stampa della ricetta e dimmi la dose")
for t in SI:
    ver(M.vuole(t), f"vuole un cambiamento: «{t}»")
for t in NO:
    ver(not M.vuole(t), f"non vuole un cambiamento: «{t}»", M.vuole(t))
for t in ("Ho letto la scheda. Ora aprirò l'elenco dei soci.", "Trovata. Adesso cliccherò su «Modifica» e aggiornerò il telefono.", "Il prossimo passo è aprire il menu Oggetto.", "I found it. Now I'll open the menu.", "Next, I will click Save.",
          "Ich habe ihn gefunden. Jetzt klicke ich auf Speichern.", "Je vais maintenant ouvrir le menu.", "Ahora voy a abrir el menú.", "Agora vou abrir o menu.", "Sto per premere Salva…"):
    ver(M._promette(t), f"annuncia: «{t}»")
for t in ("Fatto: domani alle 9 ti ricorderò la visita.", "Ho spostato le foto. La prossima volta userò lo stesso nome.", "Quando arriva la risposta lo aprirò io.", "L'appuntamento sarà giovedì alle 16.", "Se vuoi, aprirò anche l'altro file.",
          "Ho aggiunto Rosa: riceverà la tessera a casa.", "I'll let you know when it arrives.", "Il corso comincerà il 12 e finirà a marzo.", "Il volo passerà per Roma.", "Mario proverà il costume sabato.", "Domani pioverà."):
    ver(not M._promette(t), f"non annuncia: «{t}»", M._promette(t))
# «Como», risposto a Jack: quello che aveva raccontato lui («ho cliccato su Prenota») non l'ha chiesto l'utente (28/12/2026, con un'AI vera: si e' vista dire di riempire il modulo della newsletter)
from app import estranei, fine_lavoro, modulo_vuoto as MV  # noqa: E402

FILM = "guidami a vedere che film danno stasera su cinemaverdolini.test"
RACCONTO = ("I film in programmazione stasera sono:\n- Il faro\n- La volpe blu\n\nGli orari di proiezione specifici per ogni cinema li trovi sulla pagina del sito (ho cliccato su \"Prenota\" e attendendo che si carichi; ancora non ho gli orari esatti "
            "per stasera).\n\nPosso provare ad andare più a fondo nella pagina di prenotazione per trovare gli orari dettagliati. Vuoi che continui?")
PAGINA = {"da": "", "campi": [("campo di testo", "Email")], "voci": {1: {"t": "link", "n": "Como"}, 2: {"t": "pulsante", "n": "ISCRIVITI"}}}


def dopo(detto, prima=(("user", FILM), ("assistant", RACCONTO))):
    return {"user_message": detto, "chiesto": detto, "detti_prima": list(prima), "sul_pc": True, "fatti_pc": [("pc_browser_elementi", {"mano": 1}, "Browser di Jack, mano 1: «Cinema Verdolini»")], "pagine_link": {("browser", "", "1"): {"https://www.cinemaverdolini.test/": dict(PAGINA)}},
            "elenco_davanti": ("browser", "", "1"), "elenchi_pc": {("browser", "", "1"): {1: ("link", "Como", ""), 2: ("pulsante", "ISCRIVITI", "")}}, "dove_pc": {("browser", "", "1"): "https://www.cinemaverdolini.test/"}}


NON_VA = "Non sono ancora riuscito a trovare gli orari di stasera al cinema di Como: il sito è rimasto sulla home. Vuoi che provi un'altra strada?"
ver(MV.a_lui(dopo("Como"), NON_VA) == "", "«Como»: nessuno gli dice di riempire il modulo della newsletter", MV.a_lui(dopo("Como"), NON_VA)[:200])
ver(M.nota(dopo("Como"), "Nella pagina c'è l'elenco delle sale.") == "", "…e «ho cliccato su Prenota» non diventa una cosa chiesta da lui", M.nota(dopo("Como"), "Nella pagina c'è l'elenco delle sale.")[:260])
ISCRIVE = [("user", "iscrivimi alla newsletter del cinema Verdolini, la mia email è verdolini@example.com"), ("assistant", "Ho trovato la pagina. Vuoi che proceda?")]
ver("modulo" in MV.a_lui(dopo("sì", ISCRIVE), "Per iscriverti devi compilare il modulo con la tua email e premere ISCRIVITI."), "chi l'ha chiesto davvero, e poi dice «sì», ha chi glielo riempie")
OFFRE = [("user", "che corsi ci sono alla piscina Verdolini?"), ("assistant", "C'è il corso di nuoto, il lunedì alle 18. Vuoi che ti iscriva e compili io il modulo?")]
ver("compili io il modulo" in estranei.detto_da_lui(dopo("sì", OFFRE)), "la domanda di Jack a cui dice «sì» resta")

# «scrivimelo qui»: in chat, non nel computer (AI vera, 1/1/2027)
CONTA = "I genitori mi hanno rimandato i questionari, sono dei Word nei Documenti, nella cartella questionari mensa. Mi conti le risposte? Per ogni domanda quanti hanno messo una cosa e quanti un'altra, scrivimelo qui che stasera lo leggo alla riunione."
ver(not M.vuole(CONTA) and not M.vuole("Scrivimi qui i totali del foglio spese."), "scritto qui: basta la risposta", M.vuole(CONTA))
for t in ("Scrivimelo qui e poi salvalo nei Documenti", "Scrivimelo qui e mettilo anche nel foglio", "Scrivi qui nel Word la data", "Mettilo qui in cartella Carte", "Scrivi il totale nel foglio spese.xlsx"):
    ver(bool(M.vuole(t)), f"questo invece cambia qualcosa: {t}")
guarda = {"sul_pc": True, "modo": "accetta", "chiesto": "Mettimi in ordine i moduli dei genitori nella cartella mensa", "fatti_pc": [("pc_file_leggi", {"azione": "elenca"}, "12 file")], "strumenti_usati": ["pc_file_leggi"]}
ver(not fine_lavoro._racconta(guarda, "Compilati e contati: 10") and not fine_lavoro._racconta(guarda, "**Firmati (con la data):** 4 su 12"), "«Compilati: 10» dice come sono i fogli")
ver(fine_lavoro._racconta(guarda, "Ho compilato i moduli.") and fine_lavoro._racconta({**guarda, "chiesto": "Compila i moduli dei genitori nella cartella mensa"}, "Compilati e contati: 10"), "ma se l'ha chiesto, lo racconta")

# in Pianificazione non si cambia niente: «Fatto: ho cambiato la luce» passava (2/1/2027)
LUCE = "In spese casa.xlsx nei Documenti cambia la luce in 90 euro, e sposta le ricevute vecchie in Archivio"
in_piano = lambda: {"sul_pc": True, "modo": "piano", "chiesto": LUCE, "messages": [{"role": "user", "content": LUCE}], "fatti_pc": [("pc_file_leggi", '{"azione": "leggi"}', "letto")], "strumenti_usati": ["pc_file_leggi"]}  # noqa: E731
for t in ("Fatto: ho cambiato la luce in 90 euro.", "Ho spostato le ricevute in Archivio e aggiornato la luce.", "La luce è stata aggiornata a 90 euro."):
    s = in_piano()
    ver("Pianificazione" in fine_lavoro.per_ultimo(s, t) and fine_lavoro.per_ultimo(s, t) == "" and "non ho cambiato niente" in fine_lavoro.la_verita(s, t), f"in Piano non l'ha fatto: {t[:40]}", fine_lavoro.la_verita(s, t))
for t in ("Ho preparato il piano:\n1. Cambio la luce da 80 a 90 euro\n2. Sposto 3 ricevute in Archivio", "Ho creato un piano in due passi: cambio la luce, sposto le ricevute.", "Ho messo giù il piano: 1) luce a 90; 2) ricevute in Archivio", "La luce verrà cambiata in 90 euro.",
          "Ho trovato 3 ricevute vecchie. Le sposterei in Archivio.", "Risultato finale: luce aggiornata a 90 euro, ricevute spostate in Archivio. Approvi il piano?", "Non ho ancora cambiato niente. Dopo il tuo sì la luce passa a 90 euro."):
    ver(fine_lavoro.per_ultimo(in_piano(), t) == "", f"un piano vero resta: {t[:40]!r}", fine_lavoro.per_ultimo(in_piano(), t))

for q, t in (("scrivimi una mail per Ines", "Ecco la mail:\n\n«Ciao Ines, ho aggiornato il foglio e ho spostato la riunione. A presto»"), ("correggi il codice di app.py", "Ho letto app.py. Il baco è alla riga 12: la variabile viene cancellata prima del salvataggio. Propongo di spostarla sotto."),
             ("fammi una lettera", "Ho scritto la lettera qui sotto:\n\nGentile signora,\nle confermo la visita.\n\nQuando approvi la salvo nei Documenti.")):   # un testo in chat, in Pianificazione, si puo'
    s = {**in_piano(), "chiesto": q, "messages": [{"role": "user", "content": q}]}
    ver(fine_lavoro.per_ultimo(s, t) == "" and fine_lavoro.la_verita({**s, "rimandato": ["solo guardato"]}, t) == t, f"a parole resta: «{q}»", fine_lavoro.per_ultimo(s, t))

# qualunque cosa arrivi, e testi enormi
for x in (None, 5, "", [], {}):
    M.vuole(x), M.nota({}, x), M.verita({}, x), M.annuncera({}, x), M.passo({}, x)
t0 = time.time()
for grande in ("segna " * 20000, "a" * 60000, "Ora aprirò " * 9000, "proverò " + "x " * 40000, "«" * 50000):
    M.vuole(grande), M._promette(grande), M._LO_DICE.search(grande)
ver(time.time() - t0 < 2, "testi enormi: resta veloce", time.time() - t0)
esci()
