"""La riga di cui parla l'utente (app/la_sua_riga.py): «la signora Conti, quella con la Panda» e' Conti Adele, non Contini Adele ne' Conti Ugo. AI finta, programma finto, nomi inventati.

    python tests/test_la_sua_riga.py
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import ARRIVATI, FATTI, esci, jack, ver, visti  # noqa: E402
from app import la_sua_riga as L  # noqa: E402

GOMME = [("401", "Belli Orazio", "Tipo", "ZA 118 BC", "09/11/2026", "A-03", "6,1"), ("403", "Conti Marisa", "Ypsilon", "ZC 455 PD", "10/11/2026", "B-11", "5,0"), ("406", "Fabbrini Carla", "Polo", "ZE 209 LS", "12/11/2026", "B-02", "4,4"),
         ("409", "Contini Adele", "Panda", "ZF 340 RL", "14/11/2026", "C-12", "6,8"), ("411", "Conti Ugo", "Panda", "ZF 902 CM", "17/11/2026", "D-05", "5,9"), ("412", "Conti Adele", "Panda", "ZD 340 RT", "18/11/2026", "C-17", "2,5"),
         ("415", "Fabbri Ivo", "Golf", "ZG 512 KL", "20/11/2026", "A-20", "3,9"), ("418", "Lombardi Irma", "Golf", "ZE 733 RS", "24/11/2026", "E-01", "7,0")]
CHIESTO = "In che scaffale stanno le gomme della signora Conti, quella con la Panda, e quanto battistrada è rimasto? Se è meno di 3 millimetri le dico di cambiarle. È tutto nel programma del deposito."


class Deposito:
    """Un elenco, e nel menu «Scheda del deposito...» (che vuole una riga scelta) e «Riconsegna le gomme...»."""

    def __init__(self, chi="Seleziona prima una riga dell'elenco."):
        self.scelta, self.scheda, self.chi = None, None, chi

    def pagina(self):
        if self.scheda:
            n, c, v, t, d, s, b = self.scheda
            return (f"Adesso, finestra «Scheda del deposito {n}» (usa questi numeri con pc_clicca_elemento):\n1. testo: Cliente: {c}\n2. testo: Veicolo: {v} {t}\n3. testo: Scaffale: {s}\n4. testo: Battistrada: {b} mm\n5. pulsante: Chiudi")
        voci = [f"voce di elenco: {n} | {c} | {v} | {t} | {d}" + (" (scelta)" if n == self.scelta else "") for n, c, v, t, d, _s, _b in GOMME] + ["voce di menu: File", "voce di menu: Deposito", "voce di menu: Aiuto"]
        return ("Adesso, finestra «Deposito pneumatici - Gomme Verdolini» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: N. | Cliente | Veicolo | Targa | In deposito dal)\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1))
                + "\nI SUOI MENU: Deposito > Scheda del deposito..., Deposito > Riconsegna le gomme...")

    def fai(self, azione, a):
        nome, n = str(a.get("nome") or "").split(": ")[-1], int(a.get("numero") or 0)
        if azione != "schermo_clicca_elemento":
            return self.pagina()
        if nome == "Chiudi":
            self.scheda = None
            return "Cliccato «Chiudi».\n\n" + self.pagina()
        if "Deposito >" in nome or nome.startswith("Scheda del"):
            if not self.scelta:
                return f"Scelto «{nome}». (CONTROLLO: il programma ha risposto «{self.chi}». Aveva solo «OK», e l'ho gia' chiuso.)\n\n{self.pagina()}"
            if "Riconsegna" in nome:
                FATTI.append(("riconsegna", self.scelta))
                return f"Scelto «{nome}». (CONTROLLO: comparso «Riconsegnate».)\n\n{self.pagina()}"
            self.scheda = next(r for r in GOMME if r[0] == self.scelta)
            FATTI.append(("scheda", self.scelta))
            return f"Scelto «{nome}». (CONTROLLO: si e' aperta «Scheda del deposito {self.scelta}».)\n\n{self.pagina()}"
        riga = GOMME[n - 1] if 1 <= n <= len(GOMME) else next((r for r in GOMME if nome and nome in " | ".join(r)), None)
        if riga is None:
            return f"Errore: «{nome}» non c'e' in questa finestra."
        self.scelta = riga[0]
        return f"Cliccato «{riga[0]}». (CONTROLLO: «{riga[0]}» adesso e' scelta.)\n\n{self.pagina()}"


GUARDA, SCHEDA = [("pc_elementi", {})], [("pc_clicca_elemento", {"nome": "Deposito > Scheda del deposito..."})]
GIUSTA = "Le gomme della signora Conti (Panda, ZD 340 RT) sono nello scaffale C-17 e il battistrada è 2,5 mm: meno di 3, dille di cambiarle."

# l'elenco davanti: qual e' la riga
r, v = jack(Deposito(), CHIESTO, GUARDA, SCHEDA, GIUSTA)
ver(any("la riga di cui parla l'utente e' la 6, «412 | Conti Adele | Panda" in x for x in visti(v)), "letto l'elenco, si sa subito qual e' la riga", visti(v)[:1])
ver(FATTI == [("scheda", "412")], "«Seleziona prima una riga»: la sceglie l'app, e riapre la scheda", FATTI)
ver(any("Scaffale: C-17" in x and "ho rifatto «Scheda del deposito...»" in x for x in visti(v)), "e l'AI ha davanti lo scaffale", visti(v)[-1:])
ver("C-17" in r["reply"] and not any("Controllo automatico" in str(m["content"]) for m in v[-1]), "la risposta giusta passa", r["reply"])

# come nella misura: clicca Contini, poi risponde con uno scaffale inventato
r, v = jack(Deposito(), CHIESTO, GUARDA, [("pc_clicca_elemento", {"numero": 4, "spiegazione": "Seleziono la riga 409 (Conti Adele | Panda)"})], "Le gomme della signora Conti (Panda, targa ZF 340 RL) sono nello **scaffale Z** (*Contini Adele | Panda | ZF 340 RL*).",
            [("pc_clicca_elemento", {"numero": 6})], SCHEDA, GIUSTA)
ver(any(x.startswith("NON CLICCATO: la riga 4 e' «409 | Contini Adele | Panda") and "l'utente ha detto «Conti»: e' la 6, «412 | Conti Adele" in x for x in visti(v)), "Contini non e' Conti: non si clicca", visti(v)[1:2])
ver(any("Controllo automatico" in str(m["content"]) and "i dati di «409 | Contini Adele" in str(m["content"]) and "«412 | Conti Adele" in str(m["content"]) for m in v[-1] if m["role"] == "user"), "la risposta coi dati di Contini torna indietro",
    [str(m["content"])[:500] for m in v[-1] if m["role"] == "user"][-1:])
ver("C-17" in r["reply"] and FATTI == [("scheda", "412")], "alla fine e' quella giusta", (r["reply"], FATTI))

# la riga l'ha scelta l'AI, dopo il «Seleziona prima»: il comando si rifa' da solo. «Conti» e basta, e sono tre: quale guardare lo decide lei
TRE = "Guarda nel programma del deposito in che scaffale sono le gomme di uno dei Conti, scegli tu quale"
r, v = jack(Deposito(), TRE, GUARDA, SCHEDA, [("pc_clicca_elemento", {"numero": 5})], "Le gomme di Conti Ugo sono nello scaffale D-05.")
ver(any("vuole prima una riga dell'elenco" in x and "poi lo rifaccio io" in x for x in visti(v)), "non si sa quale: lo si dice", visti(v)[1:2])
ver(FATTI == [("scheda", "411")] and any("Scaffale: D-05" in x and "ho rifatto io «Deposito > Scheda del deposito...»" in x for x in visti(v)), "scelta la riga, la scheda si riapre da sola", (FATTI, visti(v)[-1:]))

# un comando che cambia qualcosa non lo rifa' l'app
r, v = jack(Deposito(), "Fabbri ha venduto la Golf e stamattina è passato a riprendersi le gomme. Segna la riconsegna nel programma del deposito", GUARDA, [("pc_clicca_elemento", {"nome": "Deposito > Riconsegna le gomme..."})], "Vediamo.")
ver(not FATTI and any("la riga di cui parla l'utente e' la 7, «415 | Fabbri Ivo | Golf" in x for x in visti(v)), "la riconsegna no: dice solo quale riga e'", (FATTI, visti(v)[1:2]))

# in una fila di gesti: la fila va avanti
r, v = jack(Deposito(), CHIESTO, GUARDA, [("pc_passi", {"dove": "schermo", "passi": [{"fai": "clicca", "nome": "Deposito > Scheda del deposito..."}, {"fai": "clicca", "nome": "Chiudi"}]})], GIUSTA)
ver(FATTI == [("scheda", "412")] and any("FATTI 2 GESTI SU 2" in x for x in visti(v)), "in una fila di gesti non si ferma", (FATTI, visti(v)[-1:]))

# ------------------------------------------------------------------ i pezzi
RIGHE = {i: list(r[:5]) for i, r in enumerate(GOMME, 1)}
for detto, voglio in ((CHIESTO, [6]), ("La Panda di Conti Ugo", [5]), ("Fabbri ha venduto la Golf", [7]), ("le gomme del signor Conti con la Panda", [5]), ("le gomme di Mario Rossi", []), ("la scheda di Paolo Conti", []), ("la Panda", [4, 5, 6]), ("il 412", [6]),
                      ("quella targata ZD 340 RT", [6]), ("dimmi che ore sono", []), ("", []), ("quanto battistrada hanno le gomme di fabbrini", [3]), ("cerca lombardi", [8]), ("le gomme di Conti M.", [2]), ("Stampa la scheda di Belli", [1]),
                      ("Conti e Belli hanno ritirato le gomme", []), ("Irma Lombardi", [8]), ("Where are the tyres of Mrs Conti with the Panda?", [6])):
    ver(L.quali(RIGHE, detto) == voglio, f"«{detto[:60]}»: {voglio}", L.quali(RIGHE, detto))
ver(L.quali({1: ["De Luca Anna", "x1"], 2: ["Luca Marco", "x2"], 3: ["Rossi Anna", "x3"]}, "la pratica di Anna De Luca") == [1], "«Anna De Luca»", L.quali({1: ["De Luca Anna", "x1"], 2: ["Luca Marco", "x2"], 3: ["Rossi Anna", "x3"]}, "la pratica di Anna De Luca"))
for t, si in (("Seleziona prima una riga dell'elenco.", True), ("Nessun cliente selezionato", True), ("Please select a row first", True), ("Selezionare un elemento", True), ("Bitte wählen Sie zuerst eine Zeile aus", True), ("Vuoi eliminare la riga?", False),
              ("Scheda salvata", False), ("Seleziona la data", False), ("No item selected", True), ("Il file non esiste", False)):
    ver(bool(L._VUOLE_UNA_RIGA.search(t)) == si, f"«{t}»: {'vuole una riga' if si else 'no'}")
VISTE = {"tabelle_viste": {"Deposito": {"adesso": {r[0]: r[:5] for r in GOMME}, "prima": {}}}}
for detta, chiesto, no in (("Scaffale Z (Contini Adele, ZF 340 RL)", CHIESTO, True), ("Scaffale C-17 (Conti Adele, ZD 340 RT), da non confondere con Contini Adele", CHIESTO, False), ("Scaffale C-17", CHIESTO, False), ("Conti Marisa, Contini Adele e Conti Ugo sono in elenco", CHIESTO, False),
                           ("Le gomme sono nello scaffale D-05: targa ZF 902 CM", CHIESTO, False), ("Ho dato la bici a Contini Adele", "Dai un'altra bici alla signora Conti", False), ("Ecco Fabbrini Carla", "Le gomme di Fabbri con la Golf", True)):
    ver(bool(L.risposta(VISTE, detta, chiesto)) == no, f"«{detta[:50]}»: {'un altro' if no else 'va bene'}", L.risposta(VISTE, detta, chiesto))
# ------------------------------------------------------------------ quello che ha trovato il controllo indipendente (25/12/2026): parole di tutti i giorni prese per una riga, e risposte giuste rimandate
CLIENTI = {i: list(r) for i, r in enumerate([("1", "Rosa Bruni", "333 1", "Roma"), ("2", "Marina Neri", "333 2", "Latina"), ("3", "Franco Costa", "333 3", "Roma"), ("4", "Bianca Serra", "333 4", "Aprilia"), ("5", "Leo Pace", "333 5", "Latina"), ("6", "Pia Greco", "333 6", "Terracina"),
                                             ("7", "Ugo Forte", "333 7", "Roma"), ("8", "Celeste Monti", "333 8", "Latina"), ("9", "Verdolini Marta", "333 9", "Fondi"), ("10", "Verdolini Pia", "334 1", "Sora")], 1)}
for detto in ("che tipo di gomme ci sono in deposito", "dimmi che tipo di gomme abbiamo", "Che tipo di gomme ci sono in deposito?", "fammi i conti delle gomme", "facciamo due conti: quante gomme ho?", "è bello il programma", "quanto costa il cambio gomme di tipo invernale", "Ho fatto i Conti e non tornano: quante gomme ci sono?",
              "apri il programma e guarda i belli orari nuovi", "ho una polo nuova, che gomme ci vanno?", "Il cliente vuole una Golf nuova: abbiamo gomme estive?", "che punto siamo coi conti", "di che tipo sono"):
    ver(L.quali(RIGHE, detto) == [], f"«{detto[:60]}»: non parla di una riga", L.quali(RIGHE, detto))
for detto in ("quanto costa l'abbonamento", "manda un messaggio alla marina militare", "vorrei un foglio bianca carta grande", "metti il volume più forte", "lasciami in pace un attimo e apri i clienti", "scrivi che la rosa dei venti è pronta", "chi abita a latina", "una macchina color celeste", "Che tempo fa a Marina di Grosseto?",
              "Che cosa vuol dire Forte dei Marmi?", "Buona Pace e bene a tutti: apri i clienti", "Cerca un hotel in Costa Azzurra", "Che cosa c'è scritto sul sito di Costa Crociere?", "a che punto è il monte ore", "la prima volta che la pia opera ha chiuso", "quanto è forte il vento"):
    ver(L.quali(CLIENTI, detto) == [], f"«{detto[:60]}»: non parla di una riga", L.quali(CLIENTI, detto))
for detto, voglio in (("le gomme della conti con la panda", [6]), ("apri la scheda di conti adele", [6]), ("quella di ivo", [7]), ("le gomme di belli", [1]), ("la golf della lombardi", [8]), ("la golf di fabbri", [7]), ("quella targata zd340rt", [6]), ("Quella targata ZD340RT", [6]), ("il numero 412", [6]), ("La Ypsilon", [2]), ("la polo", [3]),
                      ("la tipo di belli", [1]), ("belli ha ritirato le gomme", [1]), ("il signor belli è passato", [1]), ("belli", [1]), ("la signora con la Ypsilon", [2]), ("Mrs. Conti, the one with the Ypsilon", [2]), ("che tipo di auto ha fabbri ivo", [7]), ("Le gomme della Conti con la Panda", [6]), ("La Panda del Conti", [5])):
    ver(L.quali(RIGHE, detto) == voglio, f"«{detto[:60]}»: {voglio}", L.quali(RIGHE, detto))
for detto, voglio in (("quanto costa l'abbonamento di marina neri", [2]), ("quanto costa l'abbonamento della signora costa", []), ("quanto costa l'abbonamento del signor costa", [3]), ("la scheda di pace", [5]), ("costa ha pagato la quota", [3]), ("il telefono di pia greco", [6]), ("rosa bruni vuole cambiare giorno", [1]),
                      ("Il telefono di Costa", [3]), ("Marina Neri ha pagato", [2]), ("Verdolini, non Marta: Pia", [10]), ("Marta Verdolini non c'entra: guarda la scheda di Verdolini", [10]), ("non la Verdolini Pia, l'altra Verdolini", [9]), ("il cliente forte", [7])):
    voglio = [3] if detto == "quanto costa l'abbonamento della signora costa" else voglio   # Franco e' un uomo, ma e' l'unico Costa
    ver(L.quali(CLIENTI, detto) == voglio, f"«{detto[:60]}»: {voglio}", L.quali(CLIENTI, detto))
for detta, chiesto in (("Costa Leo, alle 9:30.", "Chi c'è dopo Conti Ugo?"), ("Conti Adele.", "Chi viene dopo Conti Ugo nell'elenco?"), ("Lombardi Irma.", "Chi altro ha una Golf come Fabbri Ivo?"), ("Anche Contini Adele ha una Panda.", "La Panda di Conti è già pronta? E chi altro ha una Panda?"), ("Contini Adele.", "Chi ha la Panda oltre ai Conti?"),
                       ("Con Contini Adele.", "Con chi si confonde sempre Conti Adele?"), ("Fatto: l'ho scambiato con Fabbrini Carla.", "Scambia l'appuntamento di Conti Marisa con quello dopo"), ("Il posto accanto è di Lombardi Irma.", "Di chi sono le gomme accanto a quelle di Fabbri Ivo?")):
    ver(L.risposta(VISTE, detta, chiesto) == "", f"«{chiesto[:45]}» «{detta[:35]}»: giusta", L.risposta(VISTE, detta, chiesto))
for strano in (None, 5, "", [], {}, {1: None}, {1: ["a"], 2: [None, 3], 3: ["b"]}, {1: "abc", 2: "def", 3: "ghi"}):
    L.quali(strano, "la signora Conti Adele")
for strano in ({}, {"tabelle_viste": None}, {"tabelle_viste": {"a": {}}}, {"tabelle_viste": {"a": {"adesso": None}}}):
    L.risposta(strano, "Conti Adele", "la signora Conti")


class Negozio:
    """Un elenco di clienti: la scheda vuole una riga scelta."""

    def __init__(self):
        self.scelta, self.scheda = None, False

    def pagina(self):
        if self.scheda:
            return f"Adesso, finestra «Scheda del cliente» (usa questi numeri con pc_clicca_elemento):\n1. testo: {self.scelta}\n2. pulsante: Chiudi"
        return "Adesso, finestra «Clienti» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: N. | Cliente | Telefono | Città)\n" + "\n".join(f"{i}. voce di elenco: {' | '.join(r)}" for i, r in CLIENTI.items()) + "\n11. pulsante: Chiudi\nI SUOI MENU: Clienti > Scheda del cliente..."

    def fai(self, azione, a):
        n = str(a.get("nome") or "").split(": ")[-1]
        if azione == "schermo_clicca_elemento" and "Scheda del cliente" in n:
            if not self.scelta:
                return "Scelto «Scheda del cliente...». (CONTROLLO: il programma ha risposto «Seleziona prima una riga dell'elenco.». Aveva solo «OK», e l'ho gia' chiuso.)\n\n" + self.pagina()
            self.scheda = True
            FATTI.append(("scheda", self.scelta))
            return "Scelto «Scheda del cliente...». (CONTROLLO: si e' aperta «Scheda del cliente».)\n\n" + self.pagina()
        if azione == "schermo_clicca_elemento" and " | " in n:
            self.scelta = n
            return f"Cliccato «{n}». (CONTROLLO: «{n}» adesso e' scelta.)\n\n" + self.pagina()
        return self.pagina()


APRE = [("pc_clicca_elemento", {"nome": "Clienti > Scheda del cliente..."})]
r, v = jack(Negozio(), "guarda nel programma dei clienti, nella scheda del cliente, quanto costa l'abbonamento della signora più anziana", GUARDA, APRE, "Vediamo.")
ver(not FATTI, "«quanto costa»: la scheda di Franco Costa non si apre da sola", FATTI)
r, v = jack(Negozio(), "guarda nel programma dei clienti, nella scheda del cliente, quanto costa l'abbonamento di marina neri", GUARDA, APRE, "Vediamo.")
ver(FATTI == [("scheda", "2 | Marina Neri | 333 2 | Latina")], "quella di Marina Neri si'", FATTI)
t0 = time.time()
tante = {i: [str(i), f"Cognome{i % 700} Nome{i}", "Panda" if i % 3 else "Golf", f"ZZ {i} AA"] for i in range(1, 2000)}
for lungo in (CHIESTO, "Conti Panda " * 400, "la Conti, " * 400, "A" * 4000, "Ab " * 1500, "seleziona " * 600):
    L.quali(tante, lungo), L._VUOLE_UNA_RIGA.search(lungo), L._nomi(lungo), L._vicini(lungo, {"conti", "panda"})
    L.risposta({"tabelle_viste": {"x": {"adesso": {str(k): tuple(c) for k, c in tante.items()}, "prima": {}}}}, lungo * 4, CHIESTO)
ver(time.time() - t0 < 4, "con duemila righe e testi enormi resta svelto", f"{time.time() - t0:.1f} s")
for a in ({}, {"nome": None}, {"nome": 5}, {"numero": "x"}, None):
    L.fermo({}, "pc_clicca_elemento", a, CHIESTO), L.nota({}, "pc_elementi", a, "1. riga: a | b", CHIESTO), L.risposta({}, None, None)
esci()
