"""Quello che l'app mette a posto da sola, senza rimandarlo all'AI: ogni cosa che non deve rifare e' una domanda in meno da pagare (27/12/2026, dagli errori di un'AI vera)."""
import copy
import datetime
import json
import time

import casa_finta as H  # noqa: F401, I001 - per prima: vuota le chiavi
from casa_finta import fine, ver

from app import elenco_nella_lettera as E, entro_quando as Q, in_ordine as O, non_chiesto as N, strumento_giusto as S, tabelle_scritte as T, una_riga_ognuno as U

OGGI = datetime.date(2026, 12, 27)
INIZIO = "CENTRO VERDOLINI\nVia dei Mille 1 - Tel. 0773 555021\nAttestato di frequenza n. {}\n"
UNO = INIZIO + "Partecipante: {}\nCorso: {}\nData del corso: 3 marzo 2022\nValido fino al {}"
DUE = INIZIO + "Si attesta che {}\nha frequentato il corso di {} (8 ore)\nRilasciato il 04/05/2021\nScadenza: {}"
CARTE = {f"Documenti/Corsi/{n}": t for n, t in (
    ("a.pdf", UNO.format(1219, "Rossi Mario", "uso del carrello elevatore", "20 maggio 2028")), ("b.pdf", UNO.format(1367, "Verdi Lucia", "antincendio", "14 giugno 2027")),
    ("c.pdf", DUE.format(1330, "LUCIA VERDI", "LAVORI IN QUOTA", "06/11/2026")), ("d.pdf", UNO.format(1256, "Neri Ada", "primo soccorso", "18 marzo 2027")),
    ("e.pdf", DUE.format(1293, "ADA NERI", "ANTINCENDIO", "09/10/2030")), ("f.pdf", DUE.format(1182, "MARIO ROSSI", "PRIMO SOCCORSO", "12/02/2027")))}
CHIESTO = ("Nei Documenti c'è la cartella Corsi. Fammi un foglio Excel con la persona, il corso e la scadenza, in ordine dalla scadenza più vecchia alla più lontana, e una lettera in Word per il Centro Verdolini "
           "dove chiedo di rifare i corsi già scaduti e quelli che scadono entro la fine di marzo 2027: per ognuno scrivi chi è, che corso è e quando scade.")
TUTTE = [["Lucia Verdi", "lavori in quota", "06/11/2026"], ["Mario Rossi", "primo soccorso", "12/02/2027"], ["Ada Neri", "primo soccorso", "18/03/2027"], ["Lucia Verdi", "antincendio", "14/06/2027"],
         ["Mario Rossi", "uso del carrello elevatore", "20/05/2028"], ["Ada Neri", "antincendio", "09/10/2030"]]


def stato():
    s = {"documenti_letti": dict(CARTE), "messages": []}
    Q.segna(s, CHIESTO, list(CARTE.items()), OGGI)
    return s


# --- il foglio scritto una casella alla volta, con tre righe su sei
caselle = [{"titolo": k, "testo": v} for r in (TUTTE[2], TUTTE[3], TUTTE[4]) for k, v in zip(("Persona", "Corso", "Scadenza"), r)]
foglio = lambda: T.sistemati({"formato": "excel", "titolo": "Corsi", "righe": json.dumps(caselle, ensure_ascii=False)}, True)  # noqa: E731
ver(foglio()["fogli"][0]["righe"][:2] == [["Persona", "Corso", "Scadenza"], TUTTE[2]], "«titolo: Persona, testo: Ada Neri»: e' una tabella con tre colonne", foglio())
due = [{"titolo": "Dune", "testo": "bello"}, {"titolo": "Emma", "testo": "così così"}, {"titolo": "Dune", "testo": "riletto"}]
ver(T.righe(due) == [["titolo", "testo"], *[list(r.values()) for r in due]], "due colonne vere che si chiamano cosi' restano due colonne", T.righe(due))
s = stato()
no = U.nel_foglio(s, CHIESTO, foglio(), OGGI)[2]
ver(all(str(json.dumps(r, ensure_ascii=False)) in no for r in TUTTE), "le righe che mancano sono gia' scritte, anche di quelli «Si attesta che…»", no)
a, detto, no = U.nel_foglio(s, CHIESTO, foglio(), OGGI)
ver(not no and a["fogli"][0]["righe"][1:] == TUTTE, "la seconda volta le mette l'app, tutte e in ordine", a.get("fogli"))

# --- la lettera a frasi
FRASI = "1. Corso di primo soccorso per Ada Neri - Scadenza: 18/03/2027\n2. Corso di antincendio per Lucia Verdi - Scadenza: 14/06/2027 (da valutare)"
GIUSTE = ["1. Corso di lavori in quota per Lucia Verdi - Scadenza: 06/11/2026", "2. Corso di primo soccorso per Mario Rossi - Scadenza: 12/02/2027", "3. Corso di primo soccorso per Ada Neri - Scadenza: 18/03/2027"]
lettera = lambda elenco: {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": f"Spett.le Centro Verdolini,\nvi chiedo di rifare:\n\n{elenco}\n\nCordiali saluti"}]}  # noqa: E731
no = Q.nella_lettera(s, CHIESTO, lettera(FRASI), OGGI)
ver(all(r in no for r in GIUSTE), "l'elenco giusto e' scritto con la sua frase", no)
a = lettera(FRASI)
ver(Q.nella_lettera(s, CHIESTO, a, OGGI) == "" and a["sezioni"][0]["testo"].split("\n")[3:6] == GIUSTE and "14/06/2027" not in a["sezioni"][0]["testo"] and a["sezioni"][0]["testo"].endswith("\n\nCordiali saluti"), "la seconda volta lo mette a posto l'app", a)
s2 = {**stato(), "righe_dei_documenti": s["righe_dei_documenti"]}
ver(Q.nella_lettera(s2, CHIESTO, lettera("\n".join(GIUSTE)), OGGI) == "", "quella giusta passa subito")
s2 = {**stato(), "righe_dei_documenti": s["righe_dei_documenti"]}
Q.nella_lettera(s2, CHIESTO, a := lettera("1. Corso di primo soccorso per Ada Neri - Scadenza: 18/03/2027\n2. Corso di vela per Pippo Bianchi - Scadenza: 12/02/2027"), OGGI)
Q.nella_lettera(s2, CHIESTO, a, OGGI)
ver(a["sezioni"][0]["testo"].split("\n")[3:6] == GIUSTE, "la data giusta con un nome inventato: la riga si rifa'", a)
prima = copy.deepcopy(misto := lettera(FRASI.replace("\n2.", "\nE poi, a parte:\n2.")))
E.guarda(s2, CHIESTO, misto, [(d, g) for d, g in s2["scadenze_lette"].items()][:1], {"scaduti": True, "entro": None}, OGGI)
ver(misto == prima, "altro in mezzo all'elenco: non si tocca")

# --- una virgoletta di troppo
ver(S._scritto('[{"N."": "7", "Specie": "tiglio", "Note": ""}]') == [{"N.": "7", "Specie": "tiglio", "Note": ""}], "«{\"N.\"\": \"7\"}» si legge lo stesso")
ver(S._scritto('[{"N.\\"": "7", "Specie": "tiglio"}]') is not None and S._scritto('{"x": "dice \\"ciao\\"", "y": ""}') == {"x": 'dice "ciao"', "y": ""}, "quello scritto bene resta com'e'")

# --- le finestre
DUE_PDF = {"affianca": ["a.pdf", "c.pdf"]}
ver(N.finestre(DUE_PDF, CHIESTO) != "" and N.finestre({"porta_davanti": "Excel"}, CHIESTO) == "", "nessuno ha chiesto di affiancarle: restano dove sono")
for chiesto in ("Metti il blocco note a sinistra e la calcolatrice a destra", "Voglio vedere i due preventivi uno accanto all'altro", "Affiancami Word ed Excel", "Put Word and Excel side by side", "Confronta i due file e fammeli vedere", ""):
    ver(N.finestre(DUE_PDF, chiesto) == "", f"queste si': {chiesto}")

# --- lo scaffale e' quello del catalogo
GIOCHI = "Una mamma ci ha regalato cinque giochi e nei Documenti c'è la lettera. Me li metti nel catalogo della ludoteca? È il programma che ho aperto. Quelli nuovi stanno nello scaffale D."
ver(N.sui_file("crea_cartella", {"cartella": "Desktop/Scaffale D"}, GIOCHI) != "", "niente cartella «Scaffale D» sul Desktop")
for chiesto, nome in (("Crea una cartella Scaffale D sul desktop e mettici i file dei giochi", "Scaffale D"), ("Registra le fatture nel gestionale e poi sistemale per anno", "2026"), ("Metti le foto della gita in una cartella Gita", "Gita"), ("Esporta dal programma l'elenco e spostalo in Scuola", "Scuola")):
    ver(N.sui_file("crea_cartella", {"cartella": f"Documenti/{nome}"}, chiesto) == "", f"questa si': {chiesto}", N.sui_file("crea_cartella", {"cartella": f"Documenti/{nome}"}, chiesto))

ver(N.sui_file("scrivi", {"file": "Desktop/giochi.txt", "testo": "Dune"}, GIOCHI).startswith("NON SCRITTO"), "ne' un file di testo: vanno nel programma")
for chiesto in ("Scrivi in un file i giochi che ci sono nel catalogo", "Guarda nel gestionale chi non ha pagato e fammi un elenco", "Aggiungi una riga in spesa.txt e segnalo nel registro", "Scrivimi una poesia sul mare"):
    ver(N.sui_file("scrivi", {"file": "Desktop/x.txt", "testo": "x"}, chiesto) == "", f"questo si': {chiesto}", N.sui_file("scrivi", {"file": "Desktop/x.txt", "testo": "x"}, chiesto))

# --- da spostare «dentro» a un file
o = {"in_ordine": {"file": ["calendario.pdf", "a.pdf"], "dove": {}, "va_in": {"calendario.pdf": "calendario.pdf", "a.pdf": "Mario Rossi"}, "fermi": []}}
ver(O.fuori_posto(o)[0] == {"Mario Rossi": ["a.pdf"]}, "un file non e' una cartella", O.fuori_posto(o))

# --- «si paga meno» non e' «paga», e «bisogna aprirli» non e' un lavoro
from app import pagamenti_detti as PD, tappe as TA  # noqa: E402
ver(PD.genere("Iscrivimi alla corsa, pensaci tu. Mi hanno detto che se si è in tre si paga meno, guarda sul sito.") != PD.PAGA, "parla di quanto costa")
for chiesto in ("Paga la bolletta della luce, pensaci tu", "C'è da pagare la mensa, pensaci tu", "Si paga la quota sul sito: pensaci tu e paga"):
    ver(PD.genere(chiesto) == PD.PAGA, f"qui chiede di pagare: {chiesto}", PD.genere(chiesto))
CORSI = "Nei Documenti c'è la cartella Corsi, con gli attestati dei miei operai. I file hanno nomi che non dicono niente, bisogna aprirli. Dentro Corsi fammi una cartella per ogni persona e spostaci dentro i suoi. Poi fammi un foglio Excel con la persona e il corso, e infine svuota il cestino del computer."
ver(TA.dividi(CORSI)[0].startswith("Nei Documenti c'è") and "spostaci dentro" in TA.dividi(CORSI)[0], "la descrizione sta con la prima cosa da fare", TA.dividi(CORSI))
ver(TA._parla("La macchina di mia moglie ha finito il gasolio e bisogna portarla subito dal meccanico in via Roma") and TA._parla("Vorrei che la cartella dei preventivi del 2025 stesse in Archivio, e bisogna aprirli tutti per saperlo"), "quello che chiede davvero resta")
giro = {"messages": [], "fatti_pc": []}
TA.comincia(giro, CORSI, ["uno", "due", "tre"])
if TA.attive(giro):
    chi = lambda n: {"function": {"name": n}}  # noqa: E731
    TA.letto(giro, chi("pc_file_leggi"), {"azione": "elenca", "cartella": "Corsi"}, "PC1: Documenti/Corsi: 0 cartelle, 8 file.\n- a.pdf - 875 byte\n- b.pdf - 860 byte")
    ver(len(giro["tappe"]["letti"]) == 1, "l'elenco si tiene per dopo")
    a = {"azione": "sposta", "file": ["a.pdf"], "in": "Documenti/Corsi/Ada Neri"}
    giro["fatti_pc"].append(("pc_file_cambia", json.dumps(a), "PC1: Spostati in Documenti/Corsi/Ada Neri: 1, controllato che ci siano (cartella creata adesso). «a.pdf»."))
    TA.letto(giro, chi("pc_file_cambia"), a, giro["fatti_pc"][-1][2])
    ver(giro["tappe"]["letti"] == [], "dopo averli spostati l'elenco di prima non vale piu'", giro["tappe"]["letti"])
else:
    ver(False, "tappe finte non riconosciute")

from app import ultimo_clic as UC  # noqa: E402
SUA = "Iscrivimi alla corsa. Il telefono è il mio, 333 5550134."
ver(UC.dato_gia_detto("Manca il telefono. Hai già dato il tuo numero, 333 5550134: vuoi che proceda inserendolo e mandando il modulo?", SUA), "chiede il permesso per un dato che ha gia'")
for risposta, perche in (("Qual è il tuo numero di telefono?", "un dato che manca"), ("Vuoi che usi il 333 9990000?", "un altro numero"), ("Ho messo il 333 5550134 e ho mandato il modulo.", "nessuna domanda"), ("Vuoi il giro corto o quello lungo?", "una scelta")):
    ver(not UC.dato_gia_detto(risposta, SUA), f"questa resta: {perche}")

# ---- il conto vendita (AI vera, 27/12/2026)
from app import azioni_pc as AZ, estranei as ES, nella_cartella as NC  # noqa: E402
LUNGA = "Però non ho ancora creato il foglio Excel che mi hai chiesto.\n\nVuoi che crei subito il file Excel **Desktop/Conto vendita/Incassi negozi.xlsx** con questi dati (una riga per negozio: nome, incasso totale, percentuale, tuo importo, loro importo)?"
ver(AZ.chiede_permesso(LUNGA) and not AZ.domanda_vera(LUNGA) and AZ.chiede_quello(LUNGA, "crei un foglio Excel"), "una domanda lunga e' lo stesso un permesso")
ver(AZ.domanda_vera("Quale dei due negozi intendi, quello di via Roma, che ha chiuso a novembre, oppure quello di piazza Garibaldi, che ha mandato il resoconto il 20 dicembre e che nella cartella compare due volte?"), "una domanda vera lunga resta vera")
for detto, si in (("vai su verdolinilandia.test e dimmi che film danno stasera", False), ("Vai sull'app Foto e cerca le foto di Trieste di agosto", False), ("go to verdolinilandia.test and tell me what is on tonight", False), ("go on verdolinilandia.test and find me two seats for tonight", False),
                  ("vai", True), ("Vai avanti così, per me va benissimo tutto quello che hai scritto", True), ("go on, this is exactly what I wanted and nothing else", True), ("Vai pure con la prima che mi hai detto, quella col balcone", True),   # «vai» che manda in un posto non e' un «sì» (31/12/2026)
                  ("Faccia come le ho detto, nient'altro. Grazie.", True), ("Faccia pure, grazie", True), ("Come ti ho già detto, il foglio nella cartella e le lettere sul desktop", True), ("Faccia una lettera al condominio per dire che il cancello è rotto", False)):
    ver(ES._un_seguito(detto) is si, f"«{detto}»: {'conta la richiesta di prima' if si else 'e una richiesta nuova'}")
PRIMA = [("user", "Nella cartella Conto vendita, sul desktop, mi serve un foglio Excel, sempre in Conto vendita, con quanto mi deve ciascuno: loro tengono il 30 per cento."), ("assistant", LUNGA)]
ver("30 per cento" in ES.intera({"chiesto": "Faccia come le ho detto, nient'altro. Grazie.", "detti_prima": PRIMA}), "«come le ho detto» si porta dietro la richiesta")
ver(NC.dove({"sul_pc": True}, PRIMA[0][1])[0] == "Desktop/Conto vendita", "la cartella col nome di due parole", NC.dove({"sul_pc": True}, PRIMA[0][1]))
ver(NC.dove({"sul_pc": True, "documenti_letti": {"Desktop/Conto vendita/Tufo/a.docx": ""}}, PRIMA[0][1])[0] == "Desktop/Conto vendita", "e il percorso intero, se ci ha letto dentro")
ver(NC.dove({"sul_pc": True}, "Mettilo nella cartella Fatture, grazie")[0] == "Fatture", "una parola sola resta una")
from app import dentro_i_documenti as DD  # noqa: E402
NEG = {"C/1.pdf": "CASA VERDOLINI - Oggetti per la casa\nResoconto del 20 dicembre\nTazza: vendute 2", "C/2.pdf": "CASA VERDOLINI - Oggetti per la casa\nResoconto del 23 dicembre\nPiatto da portata: venduti 3",
       "C/3.pdf": "CASA VERDOLINI - Oggetti per la casa\nResoconto di ottobre\nCiotola: vendute 5", "C/4.docx": "Cara Livia,\nabbiamo venduto 9 piastrelle.\nEmporio Tufo", "C/5.txt": "Galleria Levante\nVaso: venduti 3"}
VUOLE = "Fammi un foglio Excel con il totale che mi deve dare ciascuno"
ver(DD.mancano({"documenti_letti": NEG}, VUOLE, "Negozio | Credito\nCasa Verdolini | 356,65\nEmporio Tufo | 177,60\nGalleria Levante | 130,20") == "", "una riga per negozio, con tre resoconti dello stesso: ci sono tutti")
ver("5.txt" in DD.mancano({"documenti_letti": NEG}, VUOLE, "Negozio | Credito\nCasa Verdolini | 356,65\nEmporio Tufo | 177,60 euro"), "se un negozio manca davvero, lo dice", DD.mancano({"documenti_letti": NEG}, VUOLE, "Negozio | Credito\nCasa Verdolini | 356,65\nEmporio Tufo | 177,60 euro"))
# ---- chi cerca l'utente sta nella scheda chiusa; il campo e poi il dato (AI vera, 27/12/2026)
from app import al_posto_suo as AP, elenco_visto as EV, passi_pc as PP  # noqa: E402


def finestra(chiesto, righe, dove="schermo"):
    s = {"pc_id": "PC1", "chiesto": chiesto, "richiesta_intera": chiesto}
    testa = "Adesso, finestra «Mensa» (usa questi numeri con pc_clicca_elemento):\n" if dove == "schermo" else "Browser di Jack, mano 1: «C» (https://c.test/i). Usa questi numeri con pc_browser_clicca (mano 1):\n"
    EV.segna(s, "PC1", dove + "_elementi", {} if dove == "schermo" else {"mano": 1}, {"ok": True, "testo": testa + righe})
    return s
SCHEDE = "1. voce di elenco: 1A | 19\n2. scheda: Presenze di oggi (aperta)\n3. scheda: Menu della settimana\n4. scheda: Bambini"
MATTEO = "La mamma di Matteo Riva, quello di seconda A, ci ha detto che abbiamo sbagliato la dieta. Sistema la sua scheda nel programma della mensa"
ver(AP.dove_sta_lui(finestra(MATTEO, SCHEDE)) == ("pc_clicca_elemento", {"nome": "Bambini"}), "Matteo sta in «Bambini»", AP.dove_sta_lui(finestra(MATTEO, SCHEDE)))
ver(AP.dove_sta_lui(finestra(MATTEO, SCHEDE.replace("1A | 19", "Riva Matteo | 2A"))) is None, "se la sua riga e' gia' li' non si apre niente")
ver(AP.dove_sta_lui(finestra("Quanti sono presenti in 1A?", SCHEDE)) is None, "senza una persona non si apre niente")
MODULO = "6. campo di testo: Nome e cognome\n7. campo di testo: Età\n8. pulsante: Avanti"
IO = "Iscrivimi: Renzo Baldi, 71 anni"
unisci = lambda passi: PP._campo_e_poi_dato(finestra(IO, MODULO, "browser"), "browser", None, passi)  # noqa: E731
ver(unisci([{"fai": "clicca", "nome": "Nome e cognome"}, {"fai": "testo", "testo": "Renzo Baldi"}, {"fai": "clicca", "nome": "Età"}, {"fai": "clicca", "nome": "71"}, {"fai": "clicca", "nome": "Avanti"}])
    == [{"fai": "scrivi", "nome": "Nome e cognome", "testo": "Renzo Baldi"}, {"fai": "scrivi", "nome": "Età", "testo": "71"}, {"fai": "clicca", "nome": "Avanti"}], "il campo e poi il dato sono un gesto solo")
ver(unisci([{"fai": "clicca", "nome": "Nome e cognome"}, {"fai": "clicca", "nome": "Avanti"}])[1] == {"fai": "clicca", "nome": "Avanti"}, "un pulsante resta un clic")
ver(unisci([{"fai": "clicca", "nome": "Nome e cognome"}, {"fai": "clicca", "nome": "Conferma"}])[1]["fai"] == "clicca", "quello che l'utente non ha detto non si scrive")
# ---- due bambini con lo stesso nome: si cambia la scheda di quello giusto (AI vera, 27/12/2026)
import asyncio as _asy  # noqa: E402
from app import la_sua_riga as LR  # noqa: E402

DUE = ("1. voce di elenco: Amadei Sofia | 1A\n2. voce di elenco: Riva Martina | 2A | Senza uova\n3. voce di elenco: Riva Matteo | 2A | Senza uova{}\n4. voce di elenco: Rivi Matteo | 2B\n"
       "5. voce di elenco: Riva Matteo | 4B | Senza uova{}\n6. casella: Senza latte (non spuntata)\n7. pulsante: Salva scheda\n8. pulsante: Chiudi")


def omonimo(quale, chiesto=MATTEO, risposta="Cliccato.", nome="pc_clicca_elemento", a=None):
    fatti = []

    async def gesto(n, aa):
        fatti.append((n, aa.get("numero")))
        return risposta
    s = finestra(chiesto, DUE.format(*(" (scelta)" if n == quale else "" for n in (3, 5))))
    return _asy.run(LR.omonimo(s, nome, a or {"nome": "Senza latte"}, chiesto, gesto)), fatti


detto, fatti = omonimo(5)
ver(fatti == [("pc_clicca_elemento", 3)] and "2A" in detto, "era scelto quello di 4B: si rimette quello di 2A", (detto, fatti))
ver(omonimo(5, a={"nome": "Salva scheda"})[1] == [("pc_clicca_elemento", 3)], "anche prima di salvare")
ver(omonimo(3) == ("", []), "se e' gia' scelto quello giusto non si tocca niente")
ver(omonimo(5, a={"nome": "Chiudi"}) == ("", []), "«Chiudi» non cambia la scheda")
ver(omonimo(5, chiesto="La dieta di Matteo Riva è sbagliata: togli le uova") == ("", []), "senza la classe non si sceglie a caso")
ver(omonimo(5, risposta="Errore: non c'e'")[0].startswith("NON FATTO"), "se non si riesce a sceglierlo ci si ferma")
RIGHE = {1: ["Riva Matteo", "2A"], 2: ["Riva Matteo", "4B"], 3: ["Conti Emma", "1B"]}
for frase, giusta in (("Matteo Riva, 2A, senza latte", 1), ("Matteo Riva di quarta B, senza latte", 2), ("Matteo Riva della classe 4 B, senza latte", 2), ("Matteo Riva ha 2 allergie", 0), ("Matteo Riva, la seconda A volte sbaglia, e la quarta B anche", 0)):
    ver(LR._con_la_sigla(RIGHE, [1, 2], frase) == giusta, f"la classe decide: «{frase}»", LR._con_la_sigla(RIGHE, [1, 2], frase))
# ---- il pranzo che non vuole, e il codice sconto letto sul sito: al secondo «Invia» ci pensa l'app (AI vera, 27/12/2026)
from app import dato_rimasto as DR, sconto_chiesto as SC  # noqa: E402

GITA = "Iscrivici alla camminata, siamo in tre. Mi hanno detto che in tre si paga meno, guarda un po' tu sul sito. Il pranzo invece no, che a mezzogiorno ci aspetta mia moglie."
FORM = "26. campo di testo: Codice sconto (chi ce l'ha){}\n27. casella: Pranzo all'arrivo per tutti: polenta e dolce, 8 € a testa ({})\n28. casella: Abbiamo letto il regolamento (spuntata)\n29. pulsante: Invia l'iscrizione"
INVIA = {"mano": 1, "nome": "Invia l'iscrizione"}
QUOTE = "Browser di Jack, mano 1: «C» ({}/quote)\nGruppi: in tre o più si paga il 10% in meno.\nBasta scrivere {} nella casella del codice sconto."


def gita(chiesto=GITA, codice="", pranzo="spuntata", letti=(QUOTE.format("https://c.test", "INSIEME27"),), premuto=True):
    s = finestra(chiesto, FORM.format(codice, pranzo), "browser")
    s["letti_pc"] = list(letti)
    if premuto:
        s["ricontrollati"] = {("1", DR._piano("Invia l'iscrizione"))}
    return s


PRANZO = ["casella: Pranzo all'arrivo per tutti: polenta e dolce, 8 € a testa"]
ver(DR.scambio_da_fare(gita(), "pc_browser_clicca", INVIA, GITA) == PRANZO, "gliel'ha detto e ripreme: il pranzo lo toglie l'app", DR.scambio_da_fare(gita(), "pc_browser_clicca", INVIA, GITA))
ver(DR.scambio_da_fare(gita(premuto=False), "pc_browser_clicca", INVIA, GITA) == [] and DR.scambio_da_fare(gita(pranzo="non spuntata"), "pc_browser_clicca", INVIA, GITA) == [], "la prima volta, o se e' gia' tolto: niente")
SI_PRANZO = GITA.replace("Il pranzo invece no, che a mezzogiorno ci aspetta mia moglie.", "Il pranzo lo prendiamo.")
ver(DR.scambio_da_fare(gita(SI_PRANZO), "pc_browser_clicca", INVIA, SI_PRANZO) == [], "se il pranzo lo vuole resta")
ver(SC.codice(gita(), "pc_browser_clicca", INVIA) == ("Codice sconto (chi ce l'ha)", "INSIEME27"), "il codice del sito", SC.codice(gita(), "pc_browser_clicca", INVIA))
for perche, s in (("gia' scritto", gita(codice=" (contiene «INSIEME27»)")), ("non l'ha chiesto", gita("Iscrivici alla camminata")), ("un altro sito", gita(letti=(QUOTE.format("https://altro.test", "INSIEME27"),))),
                  ("due codici", gita(letti=(QUOTE.format("https://c.test", "INSIEME27"), QUOTE.format("https://c.test", "ESTATE10")))), ("nessun codice", gita(letti=(QUOTE.format("https://c.test", "la parola giusta"),)))):
    ver(SC.codice(s, "pc_browser_clicca", INVIA) is None, f"il codice non si mette: {perche}", SC.codice(s, "pc_browser_clicca", INVIA))
s = gita()
ver(SC.codice(s, "pc_browser_clicca", INVIA) and SC.codice(s, "pc_browser_clicca", INVIA) is None, "una volta sola: se il sito non lo vuole non si insiste")
# ---- «il giorno va bene quello che c'e'»: quel campo resta (AI vera, 27/12/2026)
from app import resta_cosi as RC  # noqa: E402

ORDINE = ("cambia l'ordine 4417 i sacchi di cemento fanne mettere dodici e la consegna invece che alle nove falla venire prima alle sette e mezza il giorno va bene quello che c'è e niente basta così grazie")
MOD = "5. campo di testo: Cemento grigio (contiene «10»)\n10. menu a tendina: Giorno (contiene «martedì 19 gennaio 2027») (si sceglie tra: lunedì 18 gennaio 2027, mercoledì 20 gennaio 2027)\n11. menu a tendina: Ora (contiene «9:00 - 11:00») (si sceglie tra: 7:30 - 9:00)\n16. pulsante: Avanti"
scrivo = lambda chiesto, campo, testo: RC.no(finestra(chiesto, MOD, "browser"), "pc_browser_scrivi", {"mano": 1, "nome": campo, "testo": testo})  # noqa: E731
ver("resta «martedì 19 gennaio 2027»" in scrivo(ORDINE, "Giorno", "lunedì 18 gennaio 2027"), "il giorno non si cambia", scrivo(ORDINE, "Giorno", "lunedì 18 gennaio 2027"))
ver(not scrivo(ORDINE, "Ora", "7:30 - 9:00") and not scrivo(ORDINE, "Cemento grigio", "12") and not scrivo(ORDINE, "Giorno", "martedì 19 gennaio 2027"), "l'ora, le quantita' e lo stesso giorno si'")
ver(not scrivo("Il giorno non va bene, mettilo di lunedì", "Giorno", "lunedì 18 gennaio 2027") and not scrivo("Se il giorno va bene quello lascialo, se no lunedì 18", "Giorno", "lunedì 18 gennaio 2027"), "se il giorno nuovo l'ha detto lui si scrive")
for frase, cosa in (("la data resta quella", ["data"]), ("lascia l'indirizzo com'è", ["indirizzo"]), ("non cambiare il telefono", ["telefono"]), ("l'orario va bene così", ["orario"]), ("il resto va bene così", []), ("keep the same address", ["address"]),
                    ("va bene così grazie", []), ("mi va bene quello delle nove", []), ("don't change the date", ["date"])):
    ver(RC.che_cosa(frase) == cosa, f"che cosa resta: «{frase}»", RC.che_cosa(frase))
# «quello grigio, non quello bianco»: il bianco resta. L'AI l'ha messo a zero (27/12/2026)
SACCHI = "5. campo di testo: Cemento grigio, sacco da 25 kg (contiene «10»)\n6. campo di testo: Cemento bianco, sacco da 25 kg (contiene «3»)\n7. campo di testo: Sabbia lavata, sacco da 25 kg (contiene «20»)"
sacchi = lambda chiesto, campo, testo, righe=SACCHI: RC.no(finestra(chiesto, righe, "browser"), "pc_browser_scrivi", {"mano": 1, "nome": campo, "testo": testo})  # noqa: E731
VOCE = "i sacchi di cemento quello grigio eh non quello bianco erano dieci fanne mettere dodici e poi la sabbia toglila"
B_, G_, S_ = ("Cemento bianco, sacco da 25 kg", "Cemento grigio, sacco da 25 kg", "Sabbia lavata, sacco da 25 kg")
ver("resta «3»" in sacchi(VOCE, B_, "0") and not sacchi(VOCE, G_, "12") and not sacchi(VOCE, S_, "0"), "non quello bianco: il bianco non si tocca", sacchi(VOCE, B_, "0"))
ver("resta" in sacchi("Il cemento: non quello bianco, quello grigio. Mettine 12", B_, "12") and "resta" in sacchi("the cement, the grigio one, not the bianco one: 12", B_, "12"), "detto al contrario, e in inglese")
ver(not sacchi(VOCE + " e del bianco mettine 5", B_, "5") and not sacchi("quello grigio non quello bianco", B_, "0", "6. campo di testo: Cemento bianco (contiene «3»)") and not sacchi("Metti 12 sacchi di cemento grigio, non 10", B_, "0"), "se del bianco parla dopo, o il gemello non c'e', si scrive")
fatti_ora = []


async def fai_uno(stato, nome, a):
    fatti_ora.append(a.get("nome"))
    return "Browser di Jack, mano 1: scritto."
esito = _asy.run(PP.esegui(finestra(ORDINE, MOD, "browser"), {"dove": "browser", "mano": 1, "passi": [{"fai": "scrivi", "nome": "menu a tendina: Giorno", "testo": "lunedì 18 gennaio 2027"}, {"fai": "scrivi", "nome": "Ora", "testo": "7:30 - 9:00"}]}, fai_uno))
ver(len(fatti_ora) == 1 and "Ora" in fatti_ora[0] and "Non l'ho cambiato" in esito, "nella fila si salta solo il giorno", (fatti_ora, esito[:300]))
# ---- quello che sul Desktop non c'e' si cerca anche altrove, e una finestra appena aperta si vede sempre (AI vera, 27/12/2026)
from app import cartella_aperta as CA  # noqa: E402
girate = []


async def guarda_file(a):
    girate.append(a)
    return "PC1: Trovati 1 con «lettera»:\n- Documenti/lettera giochi.docx" if a["cerca"] == "lettera" else "PC1: Nessun file con «zebra» nel nome in Desktop, Documenti."
no_li = "PC1: Nessun file con «lettera» nel nome in Desktop, e nemmeno scritto dentro ai documenti."
su = lambda esito, **a: _asy.run(CA.altrove(esito, {"azione": "cerca", **a}, "", guarda_file))  # noqa: E731
ver("lettera giochi.docx" in su(no_li, cartella="Desktop", cerca="lettera") and "cartella" not in girate[0], "cercato anche nelle altre cartelle", girate)
ver(su(no_li, cartella="Desktop", cerca="zebra") == "" and su(no_li, cartella="Documenti/Casa", cerca="lettera") == "" and su(no_li, cerca="lettera") == "" and su("PC1: Trovati 2 con «lettera»", cartella="Desktop", cerca="lettera") == "",
    "e se non serve non si aggiunge niente")


async def apre(stato, nome, a):
    if "Nuovo" in str(a.get("nome")):
        return "Cliccato «Nuovo gioco...». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Nuovo gioco».)\nAdesso, finestra «Nuovo gioco» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Titolo\n2. campo di testo: Copie"
    return "Errore: Quel comando non c'e' piu': la finestra e' cambiata, chiama di nuovo pc_elementi."
esito = _asy.run(PP.esegui(finestra("registra il gioco nuovo", "16. pulsante: Nuovo gioco...\n17. pulsante: Apri scheda...", "schermo"), {"dove": "schermo", "passi": [{"fai": "clicca", "nome": "Nuovo gioco..."}, {"fai": "clicca", "nome": "Apri scheda..."}]}, apre))
ver("La finestra che c'e' adesso" in esito and "campo di testo: Copie" in esito, "la finestra nuova si vede anche se la fila si ferma", esito[:700])
# ---- «Manda la lettura del contatore» e' il link che porta al modulo: non e' partito niente (AI vera, 27/12/2026)
from app import ha_risposto as HR  # noqa: E402
MODULO = ("Browser di Jack, mano 1: «Acquedotto» (https://a.test/l) (CONTROLLO: adesso sei su «Acquedotto» (https://a.test/l).).\n1. link: Home\n5. campo di testo: Codice utenza\n6. campo di testo: Intestatario\n9. pulsante: Invia")
ver(HR.solo_aperta("link", MODULO), "il link apre il modulo: non e' un invio")
ver(not HR.solo_aperta("pulsante", MODULO) and not HR.solo_aperta("link", MODULO.replace("adesso sei su «", "la pagina e' cambiata «")) and not HR.solo_aperta("link", "adesso sei su «Fatto».\n1. link: Home\nMessaggio inviato")
    and not HR.solo_aperta("link", MODULO.replace("Codice utenza", "Codice utenza (contiene «1»)")), "un pulsante, o una pagina senza modulo vuoto, resta com'era")
# ---- il campo contiene proprio quello che ha scritto: «Quantità: 12», che si aspettava, non ferma la fila (AI vera, 27/12/2026)
async def scrive(stato, nome, a):
    return f"Browser di Jack, mano 1: «C» (https://c.test/i) (CONTROLLO: il campo contiene «{a['testo'] if a['nome'] != 'Rotto' else ''}». «{a.get('mi_aspetto')}», che ti aspettavi, NON si vede: guarda cosa c'e' adesso prima del prossimo passo.)."
FILA = lambda primo: {"dove": "browser", "mano": 1, "passi": [{"fai": "scrivi", "nome": primo, "testo": "12", "mi_aspetto": "Quantità: 12"}, {"fai": "scrivi", "nome": "Sabbia", "testo": "0", "mi_aspetto": "Quantità: 0"}]}  # noqa: E731
CAMPI = "5. campo di testo: Cemento grigio\n6. campo di testo: Sabbia\n7. campo di testo: Rotto"
esito = _asy.run(PP.esegui(finestra("mettine 12 e la sabbia 0", CAMPI, "browser"), FILA("Cemento grigio"), scrive))
ver("FATTI 2 GESTI SU 2" in esito and "NON si vede" not in esito, "il valore c'e': si va avanti", esito[:500])
esito = _asy.run(PP.esegui(finestra("mettine 12 e la sabbia 0", CAMPI, "browser"), FILA("Rotto"), scrive))
ver("FERMO AL GESTO 1" in esito, "il valore non c'e': ci si ferma", esito[:500])
# ---- «iscrizione completata», col modulo ancora vuoto (AI vera, 27/12/2026)
from app import fine_lavoro as FL, modulo_vuoto as MV  # noqa: E402
ISCRIVI = "Bisogna iscriversi su cammina.test, siamo in tre, pensaci tu"
VUOTI = "6. campo di testo: Nome e cognome (di: Persona 1) (obbligatorio)\n7. campo di testo: Età (di: Persona 1) (obbligatorio)\n8. campo di testo: Telefono\n9. pulsante: Vai al riepilogo"
def al_modulo(righe=VUOTI, intatta=True, chiesto=ISCRIVI, **k):
    return {**finestra(chiesto, righe, "browser"), "sul_pc": True, "pagine_intatte": {"1": intatta}, **k}
BUGIA = "Obiettivo raggiunto: iscrizione completata per Renzo, Nina ed Elio. Ecco i dati inseriti."
ver("TUTTO VUOTO" in FL.manca(al_modulo(), BUGIA), "il modulo e' vuoto: si torna a riempirlo", FL.manca(al_modulo(), BUGIA))
ver(MV.manca(al_modulo(), BUGIA + " Non manca nulla.") != "", "«non manca nulla» non e' un'ammissione")
ver(FL.la_verita(al_modulo(), BUGIA).endswith(MV.FRASE), "e se insiste la verita' va in fondo", FL.la_verita(al_modulo(), BUGIA)[-200:])
for perche, s_, r_ in (("lo dice lui che non e' mandato", al_modulo(), "Non ho ancora mandato l'iscrizione: mi serve il telefono."), ("ci ha gia' scritto", al_modulo(intatta=False), BUGIA), ("il modulo e' partito", al_modulo(mandato_davvero=True), BUGIA),
                       ("la pagina non ha un modulo", al_modulo("1. link: Home\n2. campo di testo: Cerca\n3. pulsante: Cerca"), BUGIA), ("voleva solo sapere una cosa", al_modulo(chiesto="Quanto costa la camminata?"), "Fatto: costa 10 euro.")):
    ver(MV.manca(s_, r_) == "" and MV.verita(s_, r_) == "", f"zitto se {perche}", MV.manca(s_, r_))
# ---- «devi scegliere 3 e confermare», «vuoi che completi l'iscrizione?»: il modulo l'aveva chiesto a Jack (AI vera, 27/12/2026)
from app import al_posto_suo as APS  # noqa: E402
from app.pc_pagina import corto as MV_corto  # noqa: E402
def col_modulo(chiesto=ISCRIVI, qui="https://cammina.test/quote", campi=(("menu a tendina", "In quanti siete?"),), **k):
    chi = ("browser", "PC1", "1")
    voci = {7: {"i": 7, "t": "pulsante", "n": "Avanti", "g": ""}}
    return {"sul_pc": True, "chiesto": chiesto, "user_message": chiesto, "nomi_attivi": "pc_browser_apri pc_browser_elementi pc_passi", "dove_pc": {chi: qui},
            "pagine_link": {chi: {"https://cammina.test/iscriviti": {"titolo": "Iscriviti", "voci": voci, "da": "", "campi": list(campi)}, "https://cammina.test/quote": {"titolo": "Quote", "voci": {1: {"i": 1, "t": "link", "n": "Iscriviti", "g": ""}}, "da": "", "campi": []}}}, **k}
A_TE = "Ho guardato il sito. **Iscrizione:** devi scegliere «3» in «In quanti siete?», compilare i dati e confermare."
s_ = col_modulo()
n_ = FL.manca(s_, A_TE)
ver("l'utente l'ha chiesto a te" in n_ and APS.chiamata(s_, n_, A_TE) == ("pc_browser_apri", {"mano": 1, "url": "https://cammina.test/iscriviti"}), "lo lascia all'utente: l'app riapre il modulo", (n_, APS.chiamata(s_, n_, A_TE)))
ver(MV.a_lui(col_modulo(), "Ho letto tutto. Per l'iscrizione: 1. apriamo il modulo 2. scegliamo 3 3. scriviamo il codice. Se mi dai l'ok, sistemo io tutto il modulo.") != "", "racconta come farebbe, e non ha scritto niente")
s_ = col_modulo(qui="https://cammina.test/iscriviti")
n_ = FL.manca(s_, "Il totale è 18,90 €. Vuoi che completi l'iscrizione ora o preferisci farlo domani?")
ver(n_ and s_["da_guardare"] == ("pc_browser_elementi", {"mano": 1}), "chiede il permesso che ha gia': il modulo e' davanti", n_)
for perche, s_, r_ in (("voleva sapere come si fa", col_modulo("Come mi iscrivo su cammina.test? Dimmi come si fa a iscriversi"), A_TE), ("manca un dato", col_modulo(), "Mi serve il tuo numero di telefono: poi devi confermare tu?"), ("e' gia' partito", col_modulo(moduli_spediti=[1]), A_TE),
                       ("ha detto di no", col_modulo(detto_no=True), A_TE), ("nessun modulo visto", col_modulo(campi=()), A_TE), ("ha finito", col_modulo(scritto_nei_siti=True), "Fatto: siete iscritti in tre, numero 4417."),
                       ("non si puo' proprio", col_modulo(), "Le iscrizioni sono chiuse dal 10 gennaio: non posso iscrivervi.")):
    ver(MV.a_lui(s_, r_) == "", f"zitto se {perche}", MV.a_lui(s_, r_))
from app import dato_rimasto as DR  # noqa: E402
s_ = col_modulo()
DR.segna(s_, "pc_browser_clicca", {"mano": 1, "nome": "Iscriviti"}, "Cliccato.")
SE_VUOI = "Ho letto tutto. 1. apriamo il modulo 2. scegliamo 3. Se mi dai l'ok, sistemo io."
ver(MV.a_lui(s_, SE_VUOI) != "", "ha solo cliccato i link: il modulo e' ancora da riempire")
DR.segna(s_, "pc_browser_scrivi", {"mano": 1, "nome": "Telefono", "testo": "3335550134"}, "Scritto.")
ver(MV.a_lui(s_, SE_VUOI) == "", "ha gia' cominciato a scrivere: ci pensano gli altri controlli")
s_ = col_modulo(premuti={MV_corto("Prenota")})
next(iter(s_["pagine_link"].values()))["https://cammina.test/iscriviti"]["voci"][8] = {"i": 8, "t": "pulsante", "n": "Prenota", "g": ""}
ver(MV.a_lui(s_, "La prenotazione è confermata, codice TV-4821. Se vuoi puoi confermare anche per telefono.") == "", "ha gia' premuto «Prenota»: a rimandarlo prenoterebbe due volte")
QUANTI = "1. link: Quote e sconti\n6. menu a tendina: In quanti siete? (contiene «1») (si sceglie tra: 2, 3, 4)\n7. pulsante: Avanti"
def in_tre(chiesto=ISCRIVI, righe=QUANTI, **k):
    return {**finestra(chiesto, righe, "browser"), "sul_pc": True, "nomi_attivi": "pc_passi pc_browser_clicca", **k}
s_ = in_tre()
fai_ = APS.subito(s_)
ver(fai_ and fai_[0] == "pc_passi" and [(p["nome"], p.get("testo")) for p in fai_[1]["passi"]] == [("In quanti siete?", "3"), ("Avanti", None)], "«siamo in tre»: sceglie 3 e va avanti l'app", fai_)
ver(MV.in_tre_e_avanti(s_) is None, "una volta sola")
for perche, s_ in (("non ha detto in quanti", in_tre("Bisogna iscriversi su cammina.test, pensaci tu")), ("voleva sapere come si fa", in_tre("Siamo in tre: come faccio a iscrivermi?")), ("prima c'e' da guardare lo sconto", in_tre(sconto_detto=True)),
                   ("ci sono altri campi", in_tre(righe=QUANTI + "\n8. campo di testo: Telefono")), ("il pulsante manda", in_tre(righe=QUANTI.replace("Avanti", "Iscriviti")))):
    ver(MV.in_tre_e_avanti(s_) is None, f"non va avanti se {perche}")
chi_ = in_tre()["elenco_davanti"]
ver(MV.in_tre_e_avanti(in_tre(sconto_detto=True, pagine_link={chi_: {"https://cammina.test/quote": {"titolo": "", "voci": {}, "da": "Quote e sconti", "campi": []}}})), "guardate le quote, va avanti")
def alle_quote(**k):
    s = in_tre(righe="1. link: Quote e sconti\n5. link: Iscriviti", sconto_detto=True, letti_pc=["In tre o piu' con un modulo solo si paga meno: scrivere INSIEME27 nella casella del codice sconto."])
    c = s["elenco_davanti"]
    s["dove_pc"] = {c: "https://cammina.test/quote"}
    s["pagine_link"] = {c: {"https://cammina.test/iscriviti": {"titolo": "", "voci": {7: {"i": 7, "t": "pulsante", "n": "Avanti", "g": ""}}, "da": "Iscriviti", "campi": [("menu a tendina", "In quanti siete?")]},
                            "https://cammina.test/quote": {"titolo": "", "voci": {}, "da": "Quote e sconti", "campi": []}}}
    return {**s, **k}
s_ = alle_quote()
ver(APS.subito(s_) == ("pc_browser_apri", {"mano": 1, "url": "https://cammina.test/iscriviti"}) and MV.in_tre_e_avanti(s_) is None, "lette le quote, al modulo ci torna l'app, una volta")
ver(MV.in_tre_e_avanti(alle_quote(letti_pc=["Quote"])) is None, "se del codice non ha ancora letto niente, no")
# ---- «Ci sono dei minorenni: scrivi il nome di un genitore»: chi e' l'utente l'ha detto, e lo scrive l'app (AI vera, 27/12/2026)
from app import modulo_a_posto as MAP  # noqa: E402
MARCO = "Iscrivici alla camminata, pensaci tu: siamo in tre, tutti Baldi, io e i bambini di mio figlio Marco."
RIFIUTO = "NON ACCETTATO: hai premuto «Invia l'iscrizione», ma la pagina non l'ha preso. Dice:\n· L'iscrizione non è partita. Da sistemare:\n· Ci sono dei minorenni: sotto al telefono scrivi il nome e il cognome di un genitore.\n"
def rifiutato(chiesto, dentro=""):
    righe = "5. campo di testo: Nome e cognome (contiene «Elio Baldi»)\n6. campo di testo: Telefono (contiene «3335550134»)\n7. campo di testo: Nome e cognome di un genitore dei minorenni" + dentro + "\n8. pulsante: Invia l'iscrizione"
    s, gesti = finestra(chiesto, righe, "browser"), []
    async def fai(nome, a):
        gesti.append((nome, a.get("nome"), a.get("testo")))
        if nome == "pc_browser_scrivi":
            return f"Browser di Jack, mano 1: «Camminata» (https://cammina.test/iscriviti) (CONTROLLO: il campo contiene «{a['testo']}»; «{a['nome']}» ora contiene «{a['testo']}».)"
        return "MANDATO. La pagina dice: Iscrizione ricevuta. Numero 141."
    return _asy.run(MAP.dopo_il_no(s, "pc_browser_clicca", {"mano": 1, "nome": "Invia l'iscrizione"}, RIFIUTO, chiesto, fai)), gesti
r_, g_ = rifiutato(MARCO)
ver(g_ == [("pc_browser_scrivi", "Nome e cognome di un genitore dei minorenni", "Marco Baldi"), ("pc_browser_clicca", "Invia l'iscrizione", None)] and "Numero 141" in r_, "scrive il papa' e ripreme", (g_, r_))
r_, g_ = rifiutato(MARCO.replace("mio figlio Marco", "mia figlia Marta"))
ver(not any(n == "pc_browser_clicca" or t for n, _c, t in g_), "la figlia puo' avere un altro cognome i suoi bambini: non si indovina", g_)
r_, g_ = rifiutato("Iscrivici alla camminata, siamo in tre")
ver(not g_, "se non l'ha detto non si inventa", g_)
# ---- «Il pranzo invece no», e il sito l'aveva gia' spuntato: iscritti col pranzo, e «pranzo: escluso» (AI vera, 27/12/2026)
from app import spunte as SPU  # noqa: E402
PRANZO = "Pranzo all'arrivo per tutti: polenta, salsiccia e dolce, 8 € a testa"
def col_pranzo(chiesto, casella=PRANZO, **k):
    s, gesti = {**finestra(chiesto, f"6. campo di testo: Telefono (contiene «3335550134»)\n27. casella: {casella} (spuntata)\n28. pulsante: Invia l'iscrizione", "browser"), **k}, []
    async def fai(nome, a):
        gesti.append((a.get("nome"), a.get("acceso")))
        return "Cliccato."
    return _asy.run(MAP.prima(s, "pc_browser_clicca", {"mano": 1, "nome": "Invia l'iscrizione"}, chiesto, fai)), gesti, s
NIENTE_PRANZO = "Iscrivici in tre alla camminata. Il pranzo invece no, che a mezzogiorno ci aspetta mia moglie."
d_, g_, s_ = col_pranzo(NIENTE_PRANZO)
ver(g_ == [("casella: " + PRANZO, False)] and "tolta la spunta" in d_, "la spunta del pranzo la toglie l'app, prima di mandare", (g_, d_))
for perche, x_ in (("lo vuole", col_pranzo("Iscrivici in tre, e il pranzo sì")), ("non ne ha parlato", col_pranzo("Iscrivici in tre alla camminata")), ("dice gia' di no lei", col_pranzo("Matteo il latte non lo vuole", "Senza latte")),
                   ("l'ha gia' toccata qualcuno", col_pranzo(NIENTE_PRANZO, toccati_pc={DR._piano(PRANZO)}))):
    ver(x_[1] == [], f"la casella resta com'e' se {perche}", x_[1])
SPU.segna(s_, s_["elenchi_pc"][s_["elenco_davanti"]], "MANDATO. Iscrizione ricevuta, numero 141.")
ver(SPU.smentite(s_, "Iscrizione completata.\n- **Pranzo**: escluso (vi aspetta sua moglie)") == [(PRANZO, False)] and SPU.smentite(s_, "Iscrizione completata. Il pranzo è alle 12:30.") == [], "«pranzo: escluso», e non e' vero: non passa", SPU.smentite(s_, "- **Pranzo**: escluso"))
# ---- una riga inventata, che somiglia un po' a tre attestati: l'app diceva che ne mancava uno solo, e ne mancavano tre (AI vera, 27/12/2026)
import carte_finte as CF  # noqa: E402
from app import una_riga_ognuno as UR  # noqa: E402
_carte = {f"Documenti/Attestati/{n}.pdf": f"CENTRO FORMAZIONE VERDOLINI\nVia dei Mille 14\nAttestato di frequenza n. {i}\nPartecipante: {p.split()[1]} {p.split()[0]}\nCorso: {c}\nValido fino al {s}" for i, (n, (p, c, s)) in enumerate(zip("abcdefg", CF.SETTE), 1201)}
_carte["Documenti/Attestati/calendario.pdf"] = "CENTRO FORMAZIONE VERDOLINI\nCalendario dei corsi 2027\nPrimo soccorso: 9 febbraio\nCarrello elevatore: 20 aprile"
_cinque = [["Marco Bruni", "primo soccorso", "12/02/2027"], ["Teresa Orsini", "primo soccorso", "21/01/2028"], ["Denis Galli", "uso del carrello elevatore", "06/11/2028"], ["Michela Bruni", "antincendio", "09/10/2030"]]
_g = UR.guarda({"documenti_letti": _carte}, CF.ATTESTATI_CHIESTO, [CF.TESTA_ACERO, *_cinque], 0, 5, CF.OGGI) or {}
ver(len(_g.get("manca", [])) == 4 and len(_g.get("righe", [])) == 7 and "06/11/2028" not in str(_g.get("righe")) and _g.get("certo"), "attestati: una riga che non e' di nessuno va via, e arrivano tutte quelle che mancano", (_g.get("righe"), _g.get("miste")))
ver(sorted(map(tuple, _g.get("righe", []))) == sorted(map(tuple, CF.SETTE)), "attestati: le righe sono le sette giuste", _g.get("righe"))

# ---- il foglio era giusto; rifacendolo, due prezzi inventati e la virgola dei centesimi presa per una colonna (AI vera, 27/12/2026)
from app import documenti as DOCU  # noqa: E402
_prev = {"documenti_letti": {f"Documenti/Portoncino/{n}": t for n, t in CF.PREVENTIVI.items()}}
_dette = [["Ditta", "Prezzo finito", "Valido fino"], ["OFFICINA FERRO ANTICO", "1.950,00", "28/02/2027"], ["INFISSI VERDALBA", "1.780,00", "28/02/2027"], ["SERRAMENTI PONTELUNGO", "1.551,00", "31/03/2027"], ["FALEGNAMERIA TRE QUERCE", "1.649,00", "15/03/2027"], ["SERRAMENTI ACQUACHIARA", "1.620,00", "31/03/2027"]]
_g = UR.guarda(_prev, CF.PORTONCINO, _dette, 0, 6, CF.OGGI) or {}
ver([(r[0], r[1]) for r in _g.get("righe", [])] == [("OFFICINA FERRO ANTICO", "2.150,00"), ("INFISSI VERDALBA", "1.780,00"), ("SERRAMENTI PONTELUNGO", "1.551,00"), ("FALEGNAMERIA TRE QUERCE", "1.859,00"), ("SERRAMENTI ACQUACHIARA", "1.620,00")], "preventivi: i prezzi inventati tornano quelli dei documenti", _g.get("righe"))
_senza = [[c if k != 1 or not i else f"{round(p * 0.9)},00" for k, c in enumerate(r)] for i, (r, p) in enumerate(zip(_dette, (0, 2150, 1780, 1551, 1859, 1620)))]
ver(not (UR.guarda(_prev, CF.PORTONCINO, [["Ditta", "Prezzo con lo sconto", "Valido fino"], *_senza[1:]], 0, 6, CF.OGGI) or {}).get("storte"), "preventivi: tutti col dieci per cento in meno, e' un conto e non si tocca")
_parti = [{"titolo": "", "testo": "Ditta\tPrezzo finito\tValido fino"}, *({"titolo": r[0], "testo": f"{r[1]}\t{r[2]}"} for r in _dette[1:])]
ver(DOCU._i_fogli("Prev", None, None, _parti) == [("Prev", _dette)], "una parte per riga, divisa coi tab: «1.950,00» resta una casella", DOCU._i_fogli("Prev", None, None, _parti))

# ---- «Infiss Verdalba»: una lettera persa, e poi la ditta due volte (AI vera, 28/12/2026)
from app import gia_nel_foglio as GN, lettera_mancante as LM  # noqa: E402
_f = LM.nel_foglio(_prev, {"formato": "excel", "fogli": [{"nome": "P", "righe": [["Ditta", "Prezzo"], ["Infiss Verdalba", "1.780,00"], ["FALEGNAMMERIA TRE QUERCE", "1.859,00"], ["Serramenti Pontelungo", "1.551,00"]]}]})
ver([r[0] for r in _f["fogli"][0]["righe"]] == ["Ditta", "Infissi Verdalba", "FALEGNAMERIA TRE QUERCE", "Serramenti Pontelungo"], "il nome della ditta torna quello del documento", _f)
_a = GN.prima(_prev, {"che": "aggiungi", "file": "P.xlsx", "righe": [{"Ditta": "Infiss Verdalba", "Prezzo": "1780"}]}, "")
ver(_a["righe"][0]["Ditta"] == "Infissi Verdalba", "anche in una riga aggiunta", _a)
_ok = [["Infissi Belsole", "1"], ["Infiss Rossi", "2"], ["Infiss", "3"], ["Porte Verdalb di Rho", "4"], ["Ditta nuova", "5"], [None, 6]]
ver(LM.nelle_righe(_prev, _ok) is _ok and LM.nelle_righe({}, _ok) is _ok, "se tutta la casella non sta in un documento non si tocca", LM.nelle_righe(_prev, _ok))
_gemelli = {"documenti_letti": {"a": "Conto di Paola Verdi", "b": "Conto di Paolo Verdi"}}
ver(LM.nelle_righe(_gemelli, _g2 := [["Paola Verdi"], ["Paolo Verdi"], ["Paol Verdi"]]) is _g2, "Paola o Paolo: non si sceglie", LM.nelle_righe(_gemelli, _g2))

# ---- «Faregnia Tre Querce», 1.859, 15/03/2027: la ditta la dicono il prezzo e la data (AI vera, 28/12/2026)
_t = ["Ditta", "Prezzo finito", "Valido fino"]
_r = LM.nelle_righe(_prev, [_t, ["Faregnia Tre Querce", 1859, "15/03/2027"], ["INFINI VERDALBA", "1.780,00", "28/02/2027"], {"Ditta": "Serramenti Acquachiera", "Prezzo finito": 1620, "Valido fino": "31/03/2027"}])
ver([_r[1][0], _r[2][0], _r[3]["Ditta"]] == ["Falegnameria Tre Querce", "INFISSI VERDALBA", "Serramenti Acquachiara"] and _r[0] is not None and _r[1][1:] == [1859, "15/03/2027"], "il nome storpiato torna quello del documento con quel prezzo e quella data", _r)
_no = [_t, ["Faregnia Tre Querce", 1859, "31/03/2027"], ["Faregnia Tre Querce", 1860, "15/03/2027"], ["Faregnia Tre Querce", 1859, ""], ["Bottega Tre Querce", 1859, "15/03/2027"], ["Tre Querce", 1859, "15/03/2027"],
       ["Falegnameria Tre Querce di Rho", 1859, "15/03/2027"], ["Falegnameria Tre Querce", 1859, "15/03/2027"], ["Fornitura rovere", 1859, "15/03/2027"]]
ver(LM.nelle_righe(_prev, _no) is _no, "prezzo o data diversi, un nome accorciato o un altro nome: non si tocca", [(a, b) for a, b in zip(_no, LM.nelle_righe(_prev, _no)) if a != b])
_due = {"documenti_letti": {"a.pdf": "INFISSI VERDALBA\nTotale: 1.780,00 euro\nValido fino al 28/02/2027", "b.pdf": "INFISSI VERDANA\nTotale: 1.780,00 euro\nValido fino al 28/02/2027"}}
ver(LM.nelle_righe(_due, _d2 := [["Infissi Verdalta", 1780, "28/02/2027"]]) is _d2, "due documenti con lo stesso prezzo e la stessa data: non si sceglie", LM.nelle_righe(_due, _d2))

# ---- «spostali in Scaduti», e l'AI li butta; nella colonna «Prezzo finito» il prezzo della sola porta (AI vera, 28/12/2026)
from app import spostare_non_buttare as SB  # noqa: E402
_b = {"file": ["offerta_ottobre.pdf"], "cartella": "Documenti/Portoncino"}
ver(SB.fermo({}, "cestina", _b, CF.PORTONCINO).startswith("NON FATTO") and "«sposta»" in SB.fermo({}, "cestina", _b, CF.PORTONCINO), "chi ha detto di spostare non ha detto di buttare", SB.fermo({}, "cestina", _b, CF.PORTONCINO))
for _d in ("Sposta le foto in Vacanze e butta i doppioni", "Metti nel cestino i preventivi scaduti", "Elimina i preventivi scaduti e sposta gli altri in Validi", "Cancella offerta_ottobre.pdf", "Togli gli scaduti da lì e mettili via"):
    ver(SB.fermo({}, "cestina", _b, _d) == "", f"si butta, con la conferma: {_d}", SB.fermo({}, "cestina", _b, _d))
ver(SB.fermo({"user_message": "sì, va bene"}, "cestina", _b, CF.PORTONCINO) == "" and SB.fermo({}, "sposta", _b, CF.PORTONCINO) == "" and SB.fermo({}, "cestina", _b, "Sposta gli scaduti in Scaduti, non buttarli") != "", "un «sì» a una proposta passa; «non buttarli» no")
ver("spostare_non_buttare.fermo(stato, azione, a, estranei.intera(stato))" in open("app/ai_router.py", encoding="utf-8").read().split("async def _esegui_file(")[1].split("delicata = azione")[0], "prima della conferma")
_p = [list(r) for r in _dette]
_p[1][1], _p[4][1], _p[3][1] = "2.150,00", "1.859,00", "1.190,00"
_g = UR.guarda(_prev, CF.PORTONCINO, _p, 0, 6, CF.OGGI) or {}
ver([r[1] for r in _g.get("righe", []) if "PONTELUNGO" in r[0]] == ["1.551,00"], "«Prezzo finito»: il totale, non il prezzo della sola porta", _g.get("righe"))
ver(not (UR.guarda(_prev, CF.PORTONCINO, [["Ditta", "Prezzo della porta", "Valido fino"], *_p[1:]], 0, 6, CF.OGGI) or {}).get("storte"), "in un'altra colonna di prezzi 1.190 puo' essere giusto")

# ---- «Spett.le [NOME_DITTA]»; «*» in Scaduti senza aver letto niente; i due scaduti mai spostati (AI vera, 28/12/2026)
from app import entro_quando as EQ, mai_spostati as MS, segnaposto_pieni as SP  # noqa: E402
_s = {"documenti_letti": {f"Documenti/Portoncino/{n}": t for n, t in CF.PREVENTIVI.items()}}
EQ.segna(_s, CF.PORTONCINO, list(_s["documenti_letti"].items()), CF.OGGI)
_l = {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": "Spett.le [NOME_DITTA],\n[indirizzo della ditta]\naccetto il preventivo n. [NUMERO_PREVENTIVO], € [PREZZO_TOTALE], cioè [prezzo].\n[Il tuo nome]"}]}
_f, _nota = SP.riempi(_s, _l, CF.PORTONCINO, CF.OGGI)
ver(_f["sezioni"][0]["testo"] == "Spett.le Serramenti Pontelungo,\n[indirizzo della ditta]\naccetto il preventivo n. 2231, € 1.551,00, cioè 1.551,00 euro.\n[Il tuo nome]" and "2231" in _nota, "i dati della ditta che costa meno, fra quelle valide", _f)
ver("Serramenti Pontelungo, 2231" in SP.riempi(_s, {**_l, "sezioni": '[{"testo": "[Nome della ditta], [numero preventivo]"}]'}, CF.PORTONCINO, CF.OGGI)[0]["sezioni"], "anche con le sezioni scritte come testo")
for _d in (CF.PORTONCINO.replace("che fra queste costa meno", "Officina Ferro Antico"), "Fammi un modello di lettera in Word per la ditta che costa meno", "Scrivi una lettera in Word per una ditta"):
    ver(SP.riempi(_s, _l, _d, CF.OGGI)[0] is _l, f"non si sa per chi e', o vuole un modello: {_d[-60:]}")
_x = {**_s, "documenti_letti": {**_s["documenti_letti"], "Documenti/Portoncino/allegato.pdf": "SERRAMENTI ACQUACHIARA\nPreventivo n. 640\nValido fino al 31/03/2027"}}
ver(SP.riempi(_x, _l, CF.PORTONCINO, CF.OGGI)[0] is _l, "di uno il prezzo non si legge: potrebbe essere lui")
ver(SP.riempi(_s, {**_l, "formato": "excel"}, CF.PORTONCINO, CF.OGGI)[1] == "", "nei fogli no")
_t = {"file": ["Documenti/Portoncino/*"], "cartella": "Portoncino", "in": "Portoncino/Scaduti"}
_c = {}
_no = [EQ.nello_spostamento(_c, CF.PORTONCINO, "sposta", _t, CF.OGGI)[2] for _ in range(3)]
ver(_no[0].startswith("NON SPOSTATI") and "prima leggili" in _no[0] and _no[1] and not _no[2], "tutti, senza aver letto: due volte si ferma, poi non blocca piu'", _no)
ver(not EQ.nello_spostamento({}, "Sposta tutti i file di Portoncino in Archivio", "sposta", _t, CF.OGGI)[2] and not EQ.nello_spostamento({}, CF.PORTONCINO, "sposta", {**_t, "file": ["offerta_ottobre.pdf"]}, CF.OGGI)[2], "li vuole tutti, o ne ha scelto uno: va")
_r = "Il foglio è pronto: 5 preventivi, dal meno caro."
_due = ["documento senza titolo.pdf", "offerta_ottobre.pdf"]
ver(sorted(EQ.da_spostare(_s, CF.PORTONCINO, CF.OGGI)) == _due and all(n in MS.manca(dict(_s), _r, CF.PORTONCINO, CF.PORTONCINO) for n in _due) and "non ho spostato" in MS.verita(dict(_s), _r, CF.PORTONCINO, CF.PORTONCINO), "gli scaduti sono ancora li': si fa, o si dice")
ver(not MS.manca({**_s, "mosso_dei_file": True}, _r, CF.PORTONCINO, CF.PORTONCINO) and not MS.manca(dict(_s), "I due scaduti non li ho spostati.", CF.PORTONCINO, CF.PORTONCINO) and not MS.manca(dict(_s), _r, "Quali preventivi sono scaduti?", "Quali preventivi sono scaduti?"), "si sono mossi, l'ha detto, o non l'ha chiesto: niente")
_gia = {"scadenze_lette": {d.replace("Portoncino/", "Portoncino/Scaduti/") if d.split("/")[-1] in _due else d: g for d, g in _s["scadenze_lette"].items()}}
ver(EQ.da_spostare(_gia, CF.PORTONCINO, CF.OGGI) == [], "erano gia' nella loro cartella")
_src = open("app/ai_router.py", encoding="utf-8").read().split('elif nome == "crea_file":')[-1][:1100]
ver(0 < _src.find("segnaposto_pieni.riempi(") < _src.find("_ripulito_prima("), "prima si riempie, poi si guarda se ne resta qualcuno")

from app import ragionamento as RG  # noqa: E402
ver(all(RG.fallito("pc_file_cambia", p + x + " parole" * 60) for p in ("", "PC1: ") for x in ("NON SPOSTATI: l'utente", "NON BUTTATI: l'utente", "NON AGGIUNTA: questa riga")) and not RG.fallito("pc_file_cambia", "PC1: Spostati in Documenti/Scaduti: 2, controllato."), "«NON SPOSTATI» non e' uno spostamento fatto")

# ---- la lettera che accetta il preventivo piu' caro, col foglio venuto storto (AI vera, 28/12/2026: due volte su sei)
from app import chi_costa_meno as CM  # noqa: E402
def _a_chi(testo, chiesto=CF.PORTONCINO, **in_piu):
    s = {**_s, **in_piu}
    a = {"formato": "word", "titolo": "Lettera accettazione preventivo", "sezioni": [{"titolo": "", "testo": testo}]}
    SP.quanto_chiedono(s, a, chiesto, CF.OGGI)
    return CM.a_chi(s, a)
_ferro = "Egregio Officina Ferro Antico,\naccetto il preventivo n. 88, 2.150,00 euro."
ver("«Serramenti Pontelungo» (1.551,00)" in _a_chi(_ferro), "i prezzi li dicono i documenti", _a_chi(_ferro))
ver("«Serramenti Pontelungo»" in _a_chi(_ferro, quanto_chiedono=[("Officina Ferro Antico", 1.0, "1"), ("Serramenti Pontelungo", 1551.0, "1.551")]), "anche se nel foglio l'AI li ha scritti sbagliati")
ver(_a_chi("Gentile Serramenti Pontelungo,\naccetto il preventivo n. 2231, 1.551,00 euro.") == "" and _a_chi(_ferro, CF.PORTONCINO.replace("che fra queste costa meno", "Officina Ferro Antico")) == "", "quella giusta passa, e se la ditta la dice l'utente anche")
_src = open("app/ai_router.py", encoding="utf-8").read()
ver(0 < _src.find("segnaposto_pieni.quanto_chiedono(") < _src.find("chi_costa_meno.a_chi("), "prima i prezzi, poi il controllo")

# ---- il foglio dei preventivi lo compila l'app (con l'AI usciva giusto due volte su sei, 28/12/2026)
from app import foglio_dai_documenti as FD5  # noqa: E402
_giusto = [["Ditta", "Prezzo finito", "Valido fino al"], ["Serramenti Pontelungo", "1.551,00", "31/03/2027"], ["Serramenti Acquachiara", "1.620,00", "31/03/2027"], ["Infissi Verdalba", "1.780,00", "28/02/2027"],
           ["Falegnameria Tre Querce", "1.859,00", "15/03/2027"], ["Officina Ferro Antico", "2.150,00", "28/02/2027"]]
ver(FD5.componi(_s, CF.PORTONCINO, CF.OGGI) == _giusto, "solo quelli validi, dal meno caro, coi dati dei documenti", FD5.componi(_s, CF.PORTONCINO, CF.OGGI))
_q = "Nella cartella Portoncino ci sono i preventivi. "
for _d, _n in (("Fammi un foglio Excel con la ditta, il prezzo e la scadenza.", 8), ("Fammi un foglio Excel con ditta, numero del preventivo e prezzo totale, in ordine di prezzo", 8), ("Fammi una tabella Excel: ditta, prezzo finito, scadenza, dal più caro al meno caro", 8),
               ("Fammi un foglio Excel con la ditta, il materiale e il prezzo", 0), ("Fammi un foglio Excel con la ditta e il prezzo dei tre meno cari", 0), ("Fammi un foglio Excel con la ditta, il prezzo, la scadenza. Aggiungi anche il telefono.", 0),
               ("Fammi un foglio Excel coi preventivi", 0), ("Fammi un foglio Excel con la ditta, il prezzo senza IVA e la scadenza", 0), ("Fammi un foglio Excel con la ditta e lo sconto", 0)):
    ver(len(FD5.componi(_s, _q + _d, CF.OGGI) or []) == _n, f"{'lo compila' if _n else 'lascia fare a Jack'}: {_d}", FD5.componi(_s, _q + _d, CF.OGGI))
ver(FD5.componi(_x, CF.PORTONCINO, CF.OGGI) is None and FD5.componi({"documenti_letti": {f"Documenti/Attestati/{n}": t for n, t in CF.ATTESTATI.items()}}, CF.ATTESTATI_CHIESTO, CF.OGGI) is None, "un prezzo non si legge, o sono attestati: non si inventa")
_u = {**_s, "documenti_letti": {d: "STUDIO VERDOLINI\n" + t for d, t in _s["documenti_letti"].items()}}
ver(FD5.componi(_u, CF.PORTONCINO, CF.OGGI) is None, "in cima c'e' sempre lo stesso nome: non e' la ditta")
_z = dict(_s)
_a, _n2 = FD5.al_posto(_z, CF.PORTONCINO, {"formato": "excel", "titolo": "Preventivi", "sezioni": [{"testo": "1. PREV_88.pdf - 2.150,00"}], "tabella": ["Ditta"]}, CF.OGGI)
ver(_a["fogli"][0]["righe"] == _giusto and "sezioni" not in _a and "tabella" not in _a and _a["titolo"] == "Preventivi" and "finito" in _n2, "qualunque cosa mandi l'AI", _a)
FD5.nato(_z, "Documenti/Portoncino/Preventivi.xlsx")
ver(FD5.gia_fatto(_z, CF.PORTONCINO, {"formato": "excel", "titolo": "Un altro"}, True, CF.OGGI).startswith("GIA'") and FD5.gia_fatto(_z, CF.PORTONCINO, {"che": "ordina", "file": "Documenti/Portoncino/Preventivi.xlsx"}, False, CF.OGGI)
    and not FD5.gia_fatto(_z, CF.PORTONCINO, {"che": "guarda", "file": "Preventivi.xlsx"}, False, CF.OGGI) and not FD5.gia_fatto(_z, CF.PORTONCINO, {"che": "aggiungi", "file": "spese.xlsx"}, False, CF.OGGI)
    and not FD5.gia_fatto(_z, CF.PORTONCINO, {"formato": "word"}, True, CF.OGGI) and not FD5.gia_fatto(dict(_s), CF.PORTONCINO, {"formato": "excel"}, True, CF.OGGI), "nato giusto: non lo rifa', e il resto va")
ver("5 righe" in FD5.nota(_s, CF.PORTONCINO, CF.OGGI) and FD5.nota(_s, "Quali sono scaduti?", CF.OGGI) == "", "e l'AI lo sa subito")

_meta = {**_s, "documenti_letti": {d: t for d, t in _s["documenti_letti"].items() if "scansione4" not in d}, "mai_aperti": {"Documenti/Portoncino": {"file": list(CF.PREVENTIVI), "aperti": set(), "vuoti": []}}}
ver(FD5.componi(_meta, CF.PORTONCINO, CF.OGGI) is None and FD5.componi({**_meta, "documenti_letti": _s["documenti_letti"]}, CF.PORTONCINO, CF.OGGI) == _giusto, "uno non l'ha mai aperto nessuno: il foglio a meta' non si fa")
_riletta = {**_s, "messi_sul_pc": {"Lettera.docx": 1}, "documenti_letti": {**_s["documenti_letti"], "Documenti/Portoncino/Lettera.docx": "ETTORE SALVI\nAccetto il preventivo n. 2231\nTotale: 1.551,00 euro\nValido fino al 31/03/2027"}}
ver(FD5.componi(_riletta, CF.PORTONCINO, CF.OGGI) == _giusto, "la lettera scritta da Jack non e' un preventivo")

import time as _tempo  # noqa: E402
for _lungo in ("le colonne ", "il suo ", "e poi con ", "la ", "l'"):   # la prova dei testi enormi l'ha trovata lenta
    _t0 = _tempo.process_time()
    for _che, _come in FD5._COLONNE:
        _come.match(_lungo * 4000), _come.match(_lungo * 4000 + "!")
    ver(_tempo.process_time() - _t0 < 1, f"veloce anche con «{_lungo}» mille volte", _tempo.process_time() - _t0)

# ---- la lettera a Pontelungo col numero del preventivo di Verdalba (AI vera, 28/12/2026)
_sto = {"formato": "word", "titolo": "Lettera accettazione preventivo Serramenti Pontelungo", "sezioni": [{"titolo": "Oggetto: Accettazione preventivo n. 118", "testo": "Gentile ditta Serramenti Pontelungo,\naccettiamo il preventivo n. 118 al prezzo totale di 1.551,00 euro, in via Roma 118."}]}
_cor, _nt = SP.numero_suo(_s, _sto, CF.PORTONCINO, CF.OGGI)
ver(_cor["sezioni"] == [{"titolo": "Oggetto: Accettazione preventivo n. 2231", "testo": "Gentile ditta Serramenti Pontelungo,\naccettiamo il preventivo n. 2231 al prezzo totale di 1.551,00 euro, in via Roma 118."}] and "2231" in _nt, "il numero suo", _cor)
ver("n. 2231" in SP.numero_suo(_s, {"formato": "word", "testo": "Serramenti Pontelungo, preventivo n. 118"}, CF.PORTONCINO, CF.OGGI)[0]["testo"], "anche nel testo semplice")
for _come, _t in (("gia' giusto", "Serramenti Pontelungo, accetto il preventivo n. 2231"), ("un numero che non e' di nessuno", "Serramenti Pontelungo, preventivo n. 999"), ("la lettera e' per l'altra", "Infissi Verdalba, preventivo n. 118"),
                  ("le nomina tutte e due", "Serramenti Pontelungo, meglio del preventivo n. 118 di Infissi Verdalba"), ("due numeri", "Serramenti Pontelungo, preventivo n. 2231 e non preventivo n. 118")):
    ver(SP.numero_suo(_s, {"formato": "word", "testo": _t}, CF.PORTONCINO, CF.OGGI)[1] == "", f"non si tocca: {_come}")
ver(SP.numero_suo(_s, {**_sto, "formato": "excel"}, CF.PORTONCINO, CF.OGGI)[1] == "" and SP.numero_suo(_s, _sto, "Scrivi una lettera a Serramenti Pontelungo", CF.OGGI)[1] == "" and SP.numero_suo(_x, _sto, CF.PORTONCINO, CF.OGGI)[1] == "", "nei fogli, o se non si sa chi costa meno, no")

# ---- «signora Ilaria Moro» e «signora Moro»: la stessa lettera, rifatta con un altro titolo (AI vera, 27/12/2026)
import datetime as _dt  # noqa: E402

from app import copie_inutili as CI, entro_quando as EQ, gia_nel_foglio as GF  # noqa: E402
WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
MORO = "Ha chiamato la signora Ilaria Moro: cerca casa in affitto, massimo 600 euro. Preparale una lettera in Word con le case."
CASE = "Gentile signora Moro, le propongo queste case.\nVia dei Cappuccini 14, 2 camere, 550 euro al mese in tutto\nVia del Faro 5, 3 camere, 595 euro al mese in tutto\nPer vederle mi chiami in agenzia."
def lettere(chiesto, *due):
    s = {"chiesto": chiesto}
    return [CI.rifatto(s, CI.quale(s, WORD, a, True, chiesto), a, True, chiesto) for a in ({"titolo": t, "sezioni": [{"titolo": "", "testo": x}]} for t, x in due)]
ver(lettere(MORO, ("Lettera per signora Ilaria Moro", CASE), ("Lettera case in affitto per signora Moro", "Oggetto: case in affitto\n" + CASE)) == [False, True], "la seconda prende il posto della prima")
ver(lettere("Scrivi alla palestra di Ilaria Moro la disdetta, e poi la richiesta di rimborso di 550 euro", ("Disdetta palestra Moro", CASE), ("Rimborso palestra Moro", "Chiedo il rimborso di 550 euro.\nIl contratto e' il 595.")) == [False, False], "due lettere diverse restano due")
# ---- «1.930,00» non e' l'anno 1930: la riga del preventivo scaduto non entra; e la riga coi nomi delle colonne nemmeno
D_ = _dt.date
CARTE = {f"Documenti/{n}.pdf": f"{ditta}\nPreventivo n. {num}\nTotale: {prezzo} euro\nValido fino al {fino}" for n, ditta, num, prezzo, fino in (("a", "PORTE VERDOLINI", 305, "1.930,00", "15/10/2026"), ("b", "ACQUACHIARA", 640, "1.620,00", "31/03/2027"), ("c", "VERDALBA", 118, "1.780,00", "28/02/2027"))}
s_ = {"documenti_letti": CARTE, "scadenze_lette": {"Documenti/a.pdf": D_(2026, 10, 15), "Documenti/b.pdf": D_(2027, 3, 31), "Documenti/c.pdf": D_(2027, 2, 28)}}
VALIDI = "Con quelli ancora validi fammi un foglio Excel con la ditta, il prezzo e fino a quando vale"
a_, _n, no_ = EQ.righe_di_troppo(s_, VALIDI, {"che": "aggiungi", "righe": [["PORTE VERDOLINI", "1.930,00", "15/10/2026"], ["ACQUACHIARA", "1.620,00", "31/03/2027"]]}, D_(2026, 12, 27))
ver(len(a_["righe"]) == 1 and a_["righe"][0][0] == "ACQUACHIARA", "la riga scaduta resta fuori anche se il prezzo somiglia a un anno", (a_, no_))
s_ = {"scritti_davvero": [{"file": "preventivi_portoncino", "testo": "Ditta | Prezzo finito | Scadenza\nVerdalba | 1.780,00 | 28/02/2027", "nuovo": True}]}
RIGHE = [["ditta", "prezzo_finito", "scadenza"], ["Acquachiara", "1.620,00", "31/03/2027"]]
nuove = lambda righe, **k: GF.prima(s_, {"che": "aggiungi", "file": "Documenti/Preventivi_portoncino.xlsx", "righe": righe, **k}, VALIDI)["righe"]  # noqa: E731
ver(nuove(RIGHE) == RIGHE[1:] and nuove(RIGHE[1:] * 2) == RIGHE[1:] * 2 and nuove([["Rossi", "da sentire", "marzo"], *RIGHE[1:]]) == [["Rossi", "da sentire", "marzo"], *RIGHE[1:]], "i nomi delle colonne non sono una riga", nuove(RIGHE))
# ---- clicca il menu «In quanti siete?»: la voce la sceglie l'app (AI vera, 27/12/2026)
from app import elenco_visto as EV_, modulo_a_posto as MP_  # noqa: E402
q_ = {"pc_id": "", "chiesto": "Siamo in tre, io e i bambini"}
EV_.segna(q_, "", "browser_elementi", {}, {"ok": True, "testo": "Browser di Jack, mano 1: «Camminata» (https://camminata.test/iscriviti). Usa questi numeri con pc_browser_clicca (mano 1):\n5. link: Iscriviti\n6. menu a tendina: In quanti siete? (contiene «1») (si sceglie tra: 2, 3, 4)\n7. pulsante: Avanti"})
sc_ = lambda chiesto, **a: MP_.sceglie_quanti(q_, "pc_browser_clicca", {"mano": 1, **a}, chiesto)  # noqa: E731
ver(sc_("Siamo in tre, io e i bambini", numero=6, nome="In quanti siete?") == ("pc_browser_scrivi", {"mano": 1, "numero": 6, "nome": "In quanti siete?", "testo": "3"}), "sceglie 3", sc_("Siamo in tre, io e i bambini", numero=6, nome="In quanti siete?"))
ver(all(sc_(t, **a)[0] == "pc_browser_clicca" for t, a in (("Iscrivimi", {"numero": 6, "nome": "In quanti siete?"}), ("Siamo in tre", {"numero": 7, "nome": "Avanti"}), ("Siamo in tre", {"numero": 5, "nome": "Iscriviti"}))), "se non l'ha detto, o e' un altro, si clicca e basta")
# ---- un campo che tiene un dato solo si riscrive: «Renzo Elio Elio» (AI vera, 27/12/2026)
EV_.segna(q_, "", "browser_elementi", {}, {"ok": True, "testo": "Browser di Jack, mano 1: «Camminata» (https://camminata.test/iscriviti). Usa questi numeri con pc_browser_clicca (mano 1):\n1. campo di testo: Nome e cognome (contiene «Renzo»)\n2. campo di testo: Oggetto (contiene «Re: gita»)\n"
          "3. campo di testo: Telefono\n4. area di testo: Il tuo nome e un saluto (contiene «Ciao»)\n5. pulsante: Invia"})
for a_, si_ in (({"numero": 1, "nome": "Nome e cognome"}, True), ({"numero": 2, "nome": "Oggetto"}, False), ({"numero": 3, "nome": "Telefono"}, False), ({"numero": 4, "nome": "Il tuo nome e un saluto"}, False), ({"numero": 1, "nome": "Nome e cognome", "sostituisci": True}, False)):
    ver(MP_.al_posto(q_, "pc_browser_scrivi", {"mano": 1, "testo": "Elio", **a_}) is si_, f"al posto di quello che c'era: {a_['nome']} {si_}")
# «rileggi il modulo intero»: la parola «tutta» arriva fino al PC
import inspect  # noqa: E402

from app import ai_router as AR_  # noqa: E402
ver('a["tutta"] = True' in inspect.getsource(AR_._esegui_browser), "«tutta» non si perde per strada")
t0 = time.time()
for lungo in ("Si attesta che " * 4000, "ha frequentato il corso di " * 3000, "{\"a\"" * 9000, "1. Corso per 12/02/2027\n" * 3000):
    U._carta("x.pdf", lungo, OGGI)
    S._VIRGOLETTA_IN_PIU.sub("", lungo)
    E.guarda(s2, CHIESTO, lettera(lungo), list(s2["scadenze_lette"].items()), {"scaduti": True, "entro": None}, OGGI)
ver(time.time() - t0 < 5, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")
fine()
