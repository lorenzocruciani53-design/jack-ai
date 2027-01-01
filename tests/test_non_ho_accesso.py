"""«Non ho accesso ai file del tuo computer, incolla qui il contenuto»: il computer e' collegato, e Jack ci arriva (1/1/2027)."""
import time

from casa_finta import DOC, fine, jack, pulita, usa, ver
from app import non_ho_accesso as n, note_tradotte, verita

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
t = time.time()
for c in ("non ho accesso ", "non posso ", "il tuo ", "incolla ", "sono un "):
    n.verita({"sul_pc": True}, c * 12000)
ver(time.time() - t < 3, "testi enormi", f"{time.time() - t:.1f} s")
fine()
