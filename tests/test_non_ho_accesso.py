"""«Non ho accesso ai file del tuo computer, incolla qui il contenuto»: il computer e' collegato, e Jack ci arriva (1/1/2027)."""
import time

from casa_finta import DOC, fine, jack, pulita, usa, ver
from app import fine_lavoro, lavoro_pc, mai_cominciato, non_ho_accesso as n, note_tradotte, verita

FALSE = ("Mi dispiace, non ho accesso ai file del tuo computer. Puoi incollare qui il contenuto?", "Non posso accedere direttamente al tuo PC.", "Come intelligenza artificiale non posso aprire i programmi.",
         "Sono un modello di linguaggio e non ho accesso al tuo computer.", "Purtroppo non riesco a vedere il tuo schermo.", "Non ho la possibilità di leggere i documenti sul tuo computer.", "I don't have access to your files.",
         "I can't open files on your computer.", "Non sono in grado di accedere ai tuoi file.", "Je n'ai pas accès à ton ordinateur.", "No tengo acceso a tus archivos.", "Ich habe keinen Zugriff auf deinen Computer.")
VERE = ("Non posso aprire il file: è protetto da una password.", "Windows ha negato l'accesso alla cartella.", "Non ho accesso alla tua posta: prima devi entrare con il tuo account.", "Ho aperto il file sul tuo computer e l'ho corretto.",
        "Non riesco a leggere i dati della scansione: è troppo sfocata.", "Il bando dice che chi non ha accesso al computer può fare domanda a mano.", "Non ho trovato il file nei tuoi Documenti.", "Non posso aprire il tuo file perché è danneggiato.",
        "Il programma non ti dà accesso ai dati del cliente.", "Ho copiato il testo: incollalo qui nella casella 2.", "Non ho accesso al tuo PC di casa, che è spento.")
for t in FALSE:
    ver(n.dice(t), f"falsa: {t[:60]}")
for t in VERE:
    ver(not n.dice(t), f"vera: {t[:60]}", n.dice(t))
ver(not n.manca({}, FALSE[0]), "senza un computer collegato è vero, e si può dire")
ver("incollare" not in n.verita({"sul_pc": True}, FALSE[0]) and "non ho accesso" not in n.verita({"sul_pc": True}, FALSE[0]), "la scusa non resta scritta", n.verita({"sul_pc": True}, FALSE[0]))
lunga = "Nella cartella ci sono tre ricevute di gennaio e due di marzo. Non ho accesso ai file del tuo computer."
ver(n.verita({"sul_pc": True}, lunga).startswith("Nella cartella ci sono tre ricevute"), "quello che c'è di buono resta", n.verita({"sul_pc": True}, lunga))
ver(n.verita({"sul_pc": True}, VERE[0]) == VERE[0], "una cosa vera non si tocca")

pulita()
(DOC / "turni bar.txt").write_text("Lunedì: Ines\nMartedì: Fulvio\n", encoding="utf-8")
r, volte = jack("Nei Documenti c'è turni bar.txt: chi c'è martedì?", FALSE[0], "Martedì c'è Fulvio.")
ver("Fulvio" in r["reply"] and "incollare" not in r["reply"], "gli dice di guardare, e guarda", r["reply"])
r, volte = jack("Nei Documenti c'è turni bar.txt: chi c'è martedì?", FALSE[0])
ver("non ho accesso" not in r["reply"].lower() and "incollare" not in r["reply"], "lo ripete: la scusa falsa non arriva all'utente", r["reply"])
r, volte = jack("Nei Documenti c'è turni bar.txt: chi c'è martedì?", "Certo, adesso guardo.")
ver("Martedì" in str(volte[0]), "il file nominato lo apre l'app da sola, prima dell'AI")
r, volte = jack("In turni bar.txt chi c'è martedì?", "Certo, adesso me ne occupo io.")
ver("non è cambiato niente" not in r["reply"], "a una domanda non si risponde «non è cambiato niente»", r["reply"])
for q, domanda in (("Quanto ho speso a novembre?", 1), ("Apri Paint e disegni una casa?", 0), ("Mi sposti le foto in Vacanze?", 0), ("Puoi alzare il volume?", 0), ("Quando scade il contratto?", 1)):
    ver(("rispondere" in (x := verita.a_mani_vuote({"sul_pc": True, "chiesto": q})) or "risponderti" in x) == bool(domanda), f"a mani vuote: {q}", x)
for x in (verita._NON_L_HO_VISTO, n.verita({"sul_pc": True}, FALSE[0])):
    ver(any(v[0] == x and len(set(v)) == 6 for v in note_tradotte.FRASI), f"ha le traduzioni: {x[:40]}")

# ---- «Un attimo, me ne occupo io»: e' l'ultima risposta, e dopo non succede piu' niente
PROMESSA = "Perfetto, adesso me ne occupo io e sistemo tutto. Un attimo."
r, volte = jack("Nei Documenti c'è turni bar.txt: se manca domenica, aggiungila con Ines.", PROMESSA)
ver("me ne occupo" not in r["reply"] and "attimo." not in r["reply"] and "formulare" not in r["reply"], "la promessa a vuoto non resta", r["reply"])
r, volte = jack("Mettimi in ordine la cartella Ricette che ho nei Documenti: non si capisce niente.", PROMESSA)
ver("me ne occupo" not in r["reply"] and "formulare" not in r["reply"] and "non è cambiato niente" in r["reply"], "nemmeno dopo aver guardato", r["reply"])
for t in ("Nella cartella ci sono nove file: tre sono ricette di dolci. Adesso li sposto.", "Quale dei due preferisci?", "Martedì c'è Fulvio.", "Ho aggiunto domenica con Ines."):
    ver(not mai_cominciato.solo_una_promessa({"sul_pc": True}, t), f"dice anche altro: {t[:50]}", mai_cominciato.solo_una_promessa({"sul_pc": True}, t))
PASSI = "Ecco come fare:\n1. Apri il file nei Documenti.\n2. Cerca la riga giusta.\n3. Cambia il valore e salva.\nSe vuoi ti aiuto."
ver(fine_lavoro._DICE_CAMBIATO.search(PASSI) is None, "i passi da fare restano tutti: «3. Cambia il valore» non è un racconto")
com_era = fine_lavoro._racconta
fine_lavoro._racconta = lambda _stato, testo: "Ho cambiato il valore." if "Ho cambiato" in testo else ""
ver("3." not in (x := fine_lavoro._senza_il_racconto({"sul_pc": True}, "Ecco:\n1. Ho aperto il file.\n2. C'è la riga.\n3. Ho cambiato il valore.\nSe vuoi ti aiuto.", "Attenzione: ho solo guardato.")) and "2. C'è la riga." in x, "un punto dell'elenco tolto non lascia il numero da solo", x)
fine_lavoro._racconta = com_era

# ---- le carte di cui parla stanno sul suo computer: e' un lavoro da fare li' (di trenta frasi cosi' ne sfuggivano quindici)
for t in ("dove ho messo la dichiarazione dei redditi dell'anno scorso?", "mi ritrovi la ricetta del ragù che avevo scritto mesi fa?", "mi serve il codice della vernice del salotto, l'avevo scritto in un file", "quanto ho speso a novembre? ho tutto segnato in un foglio",
          "quanto spazio mi resta?", "non si sente più niente dalle casse", "ho scaricato una cosa dieci minuti fa e non la trovo", "mi controlli se ho già pagato la bolletta di dicembre? le ricevute le salvo tutte", "guarda nei miei appunti cosa avevo deciso per il regalo di Ines",
          "prendi l'ultima versione della lettera e cambia la data con quella di oggi", "il codice del cancello l'ho scritto da qualche parte, me lo trovi?", "fammi la somma delle spese di casa", "quante ore ho lavorato a dicembre? sta tutto nel registro",
          "ho due preventivi dell'idraulico, quale conviene?", "fammi un riassunto dei verbali dell'assemblea che ho salvato", "non trovo più il foglio dove avevo segnato le misure delle finestre"):
    ver(lavoro_pc.e_uso(t, [], sue_cose=True), f"sul computer: {t[:60]}")
for t in ("scrivimi una lettera per il condominio sul rumore", "come si scrive un verbale di assemblea?", "che cos'è una bolletta?", "fammi una lista di film da vedere stasera", "dammi la ricetta della carbonara", "trovami una ricetta col pollo", "ho perso il lavoro e sono triste, che faccio?",
          "non trovo le parole per dirglielo", "quanto spazio c'è fra la terra e la luna?", "leggi la poesia che ti incollo e dimmi se ti piace", "traduci in inglese: dove ho messo le chiavi", "qual è la differenza fra un contratto a tempo e uno fisso?", "sistemami questo codice, non parte",
          "il codice della funzione somma è sbagliato", "trova l'errore nel codice del gioco", "ho due figli, quale regalo conviene?"):
    ver(not lavoro_pc.e_uso(t, [], sue_cose=True), f"non sul computer: {t[:60]}")
t = time.time()
for c in ("non ho accesso ", "non posso ", "il tuo ", "incolla ", "sono un "):
    n.verita({"sul_pc": True}, c * 12000)
ver(time.time() - t < 3, "testi enormi", f"{time.time() - t:.1f} s")

# «è spento o scollegato», e l'ultimo gesto era riuscito un momento prima (1/1/2027)
RIUSCITO = {"sul_pc": True, "chiesto": "butta il file vecchio", "fatti_pc": [("pc_file_cambia", "{}", "PC1: Nel cestino: 1, controllato. «cosa sono.txt».")]}
for t in ("Non posso agire su PC1 da qui (è spento o scollegato).", "Il tuo computer risulta spento, quindi non l'ho fatto.", "Il PC non è più collegato.", "Appena il PC si ricollega, dimmelo e lo cestino subito.", "Your computer is offline right now."):
    ver(n.manca(RIUSCITO, t) == n.NOTA_SPENTO and n.verita(RIUSCITO, "Ho buttato il file. " + t) == "Ho buttato il file.", f"non è spento: {t[:50]}", n.verita(RIUSCITO, "Ho buttato il file. " + t))
for t in ("Ho spento il Wi-Fi del PC.", "Il secondo monitor del PC è scollegato.", "La stampante è spenta: accendila.", "Ho buttato il file dal PC.", "Il PC si spegnerà alle 23.", "Il file parla di un computer spento.", "PC2 è spento: lì non ci sono arrivato."):
    ver(not n.manca(RIUSCITO, t) and n.verita(RIUSCITO, t) == t, f"questa resta: {t}", n.verita(RIUSCITO, t))
SPENTO = {**RIUSCITO, "fatti_pc": [("pc_file_cambia", "{}", "Errore: PC1 e' spento o senza Jack.")]}
ver(not n.manca(SPENTO, "Il PC è spento."), "se è spento davvero si dice")
ver(not n.manca({**RIUSCITO, "chiesto": "spegni il computer"}, "Il computer è spento."), "e se l'ha fatto spegnere lui pure")
fine()
