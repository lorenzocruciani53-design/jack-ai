"""L'attrezzo generale: quello che va contato, scelto o diviso lo trova un programma scritto dall'AI, due volte, e va nel file senza ricopiarlo (con_un_programma.py, 2/1/2027)."""
import asyncio
import datetime
import json

from casa_finta import CASA, DOC, RIGA, R, fine, jack, pulita, ver

from app import con_un_programma as G
from app import programmino

OGGI = "Oggi e' sabato 2 gennaio 2027."
D = datetime.date

# ---- le forme dei risultati
ver(G.che_cosa("NIENTE") == "" and G.che_cosa("**NIENTE**\n") == "", "«niente da contare» chiude subito")
ver(G.che_cosa("MANCA l'elenco dei soci").startswith("MANCA"), "manca un documento: si aspetta che venga letto")
c = G.che_cosa('nome_corto | che forma ha | che cosa dice\n1. Mancano | elenco (numeri): 3, 5, 8 | i numeri che mancano: 3, 5, 8\nvoti | tabella ("Nome", "Totale") | i voti di tutti; Ada 41\nparti | uno per ognuno | le battute di ciascuno\nforse non serve altro')
ver(list(c) == ["mancano", "voti", "parti"], "una riga per risultato, e il resto non conta", c)
ver("3, 5" not in str(c) and "41" not in str(c), "i risultati a mente della domanda corta non passano ai programmi", c)
ver('"Nome", "Totale"' in c["voti"], "le colonne si'", c)
ver(G.che_cosa("Ecco: bisogna contare le cose.") == {}, "un discorso non e' un elenco di risultati")

# ---- il programma
dd = G.dati({"Documenti/album.docx": "Le mie figurine\n" + "\n".join(f"pagina {i}: " + " ".join(str(n) for n in range(i * 10, i * 10 + 10) if n % 7) for i in range(1, 6)) + "\n\nCONTI GIA' FATTI da Jack: 12", "Documenti/soci.xlsx": "[Foglio: Soci]\nNome | Quota\nAda | 12\nUgo | 30"})
ver(list(dd["fogli"]) == ["soci.xlsx"] and "CONTI GIA'" not in dd["documenti"]["album.docx"], "i documenti come li vede il programma: i fogli in righe, e senza le aggiunte di Jack", dd)
BUONO = 'import re\n' * 0 + '''ci = [int(x) for r in documenti["album.docx"].split("\\n") if r.startswith("pagina") for x in r.split(":")[1].split()]
risultati = {"mancano": [n for n in range(10, 60) if n not in ci]}
assert len(ci) + len(risultati["mancano"]) == 50, "non tornano"
'''
f = G.fai(BUONO, dd, "mi mancano dalla 10 alla 59")
ver(f["risultati"]["mancano"] == [14, 21, 28, 35, 42, 49, 56], "il programma legge il documento vero", f)
f = G.fai(BUONO + 'assert len(risultati["mancano"]) == 9, "devono essere 9"\n', dd, "quali mancano?")
ver(len(f["risultati"]["mancano"]) == 7, "un controllo con un numero fatto a mente non ferma un programma giusto", f)
for prog, perche in ((BUONO + 'assert len(risultati["mancano"]) == 0, "zero"\n', "un controllo vero ferma"), ("x = 1\n", "senza «risultati» non va"),
                     ('risultati = {"parti": {n: "TUTTI: la luna, la luna, anche noi vogliamo la luna stasera nel bosco!" for n in ("Ada", "Ugo", "Ivo")}}\n', "a tutti la stessa cosa: non ha trovato le parti di ognuno"),
                     ("import os\nrisultati = {'a': os.name}\n", "fuori dal recinto non si esce")):
    try:
        G.fai(prog, dd)
        ver(False, perche)
    except programmino.Fermo:
        ver(True, perche)
ver(programmino.esegui('a = uguale("VOLPE", "Volpe")\nb = uguale("Nicolò", "nicolo\'")\nc = uguale("Ada", "Ugo")\nd = uguale(3, 3)\n', {}) | {} == {"a": True, "b": True, "c": False, "d": True}, "lo stesso nome scritto in due modi")

# ---- due programmi, scritti ognuno per conto suo
uno = lambda a, b, dd=dd: list(G.in_comune({"risultati": {"x": a}}, {"risultati": {"x": b}}, dd)) == ["x"]  # noqa: E731
for a, b in (([3, 11, 18], [18, 3, 11]), (15.98, 16.0), ("Ada Pace", "ada pace"), ([{"Nome": "Ada", "Totale": 41}, {"Nome": "Ugo", "Totale": 30}], [{"totale": 30.0, "nome": "UGO"}, {"totale": 41, "nome": "Ada", "Note": "prima"}]),
             ({"Ada": "sì", "Ugo": "no"}, {"ADA": True, "ugo": False}), (D(2026, 12, 5), "05/12/2026"), ("1.250,50 euro", 1250.5)):
    ver(uno(a, b), f"sono la stessa cosa: {a!r} e {b!r}")
for a, b in (([3, 11, 18], [3, 11]), (16, 16.4), (41, 42), ("Ada Pace", "Ugo Pace"), ([{"Nome": "Ada", "Totale": 41}], [{"Nome": "Ada", "Totale": 40}]), ({"Ada": "sì"}, {"Ada": "no"}), (True, False), ("Scheda 1", "Scheda 2"), ([], [])):
    ver(not uno(a, b), f"non sono la stessa cosa: {a!r} e {b!r}")
righe = G.dati({"copione.docx": "VOLPE: Signore e signori, oggi vendo la luna!\nORSO: Nel secchio? Ma ci sta tutta?\nVOLPE: Ci sta, ci sta, e' una luna pieghevole."})
ver(uno("SCENA 1\nPrima: niente\nVOLPE: Signore e signori, oggi vendo la luna!", "scena prima\nVOLPE: Signore e signori, oggi vendo la luna!", righe), "due testi con le stesse righe del copione, e i titoli scritti a modo loro")
ver(not uno("VOLPE: Signore e signori, oggi vendo la luna!\nVOLPE: Ci sta, ci sta, e' una luna pieghevole.", "VOLPE: Signore e signori, oggi vendo la luna!\n" + "-" * 30, righe), "a uno manca una battuta: non vanno d'accordo")


def ai(*programmi, che="mancano | elenco (numeri) | le figurine che mancano"):
    """L'AI finta: la domanda corta, poi un programma per volta."""
    coda, viste = list(programmi), []

    async def chiedi(m, calore=0, gettoni=0, pensa=0):
        viste.append(m)
        return che if gettoni == 500 else "```python\n" + coda.pop(0) + "\n```" if coda else None
    return chiedi, viste


SBAGLIATO = BUONO.replace("range(10, 60)", "range(10, 55)").replace("== 50", "<= 50")
TESTI = {"Documenti/album.docx": dd["documenti"]["album.docx"]}


def gira(*programmi, **k):
    stato = {}
    chiedi, viste = ai(*programmi, **k)
    detto, chiamate = asyncio.run(G.pronta(stato, "mi fai l'elenco delle figurine che mi mancano, dalla 10 alla 59?", dict(TESTI), OGGI, chiedi))
    return stato.get("programma") or {}, detto, viste


c, detto, viste = gira(BUONO, BUONO.replace("ci =", "ci  ="))
ver(c.get("risultati") == {"mancano": [14, 21, 28, 35, 42, 49, 56]} and "{{mancano}}" in detto and "14, 21, 28" in detto and len(viste) == 3, "due programmi d'accordo: il risultato si dice", detto)
c, detto, viste = gira(BUONO, SBAGLIATO, BUONO)
ver(c.get("risultati") == {"mancano": [14, 21, 28, 35, 42, 49, 56]} and len(viste) == 4, "due programmi diversi: decide il terzo", detto)
c, detto, viste = gira(BUONO, SBAGLIATO, BUONO.replace("range(10, 60)", "range(10, 30)").replace("== 50", "<= 50"))
ver(not detto and not c.get("risultati"), "tre programmi, tre risultati: non si dice niente", detto)
c, detto, viste = gira(che="NIENTE")
ver(not detto and len(viste) == 1, "niente da contare: una domanda corta, e basta")
c, detto, viste = gira("risultati = {", BUONO, BUONO, BUONO)
ver(c.get("risultati") and any("si e' fermato" in str(m) or "non si legge" in str(m) for m in viste), "un programma che non si legge si riscrive, sapendo perche'")

# le battute di TUTTI, che non finivano a nessuno in nessuno dei due programmi
COPIONE = {"Documenti/copione.txt": "\n".join(f"{chi}: battuta numero {n} di questa bella recita" for n, chi in enumerate(("VOLPE", "ORSO", "VOLPE", "TUTTI", "ORSO", "VOLPE", "ORSO", "TUTTI", "VOLPE", "ORSO")))}
SENZA = """parti = {}
for r in documenti["copione.txt"].split("\\n"):
    chi = r.split(":")[0]
    if chi in ("VOLPE", "ORSO"):
        parti[chi] = parti.get(chi, "") + r + "\\n"
risultati = {"parti": parti}
"""
CON = SENZA.replace("""    if chi in ("VOLPE", "ORSO"):
        parti[chi] = parti.get(chi, "") + r + "\\n"
""", """    for uno in (["VOLPE", "ORSO"] if chi == "TUTTI" else [chi]):
        parti[uno] = parti.get(uno, "") + r + "\\n"
""")
for programmi, tutti in (((SENZA, SENZA, CON, CON), True), ((SENZA, SENZA, SENZA, SENZA), False)):
    stato = {}
    chiedi, viste = ai(*programmi, che="parti | uno per ognuno | le battute di ciascuno")
    asyncio.run(G.pronta(stato, "mi fai un foglio per ogni bambino con le sue battute?", dict(COPIONE), OGGI, chiedi))
    parti = (stato["programma"].get("risultati") or {}).get("parti") or {}
    ver(len(parti) == 2 and all(("TUTTI" in x) is tutti for x in parti.values()) and any("non sono finite a nessuno" in str(m) for m in viste), "le righe rimaste a nessuno: glielo si dice una volta, " + ("e le mette" if tutti else "e se insiste va bene cosi'"), parti)

# di sorteggi giusti ce n'e' tanti: i due programmi ne trovano due diversi, e decide un controllore scritto a parte
FAM = {"Documenti/famiglia.txt": "Ugo\nAda\nIvo\nBea\nZoe", "Documenti/anno scorso.txt": "Ugo: Ada\nAda: Ivo\nIvo: Bea\nBea: Zoe\nZoe: Ugo"}
GIRO = """nomi = documenti["famiglia.txt"].split("\\n")
risultati = {"regali": [{"Chi": n, "A chi": nomi[(i + PASSO) % len(nomi)]} for i, n in enumerate(nomi)]}
"""
CONTROLLA = """prima = {r.split(": ")[0]: r.split(": ")[1] for r in documenti["anno scorso.txt"].split("\\n")}
assert all(r["Chi"] != r["A chi"] for r in proposta), "qualcuno fa il regalo a se stesso"
assert all(prima[r["Chi"]] != r["A chi"] for r in proposta), "come l'anno scorso"
assert len({r["A chi"] for r in proposta}) == len(prima), "uno ne riceve due"
risultati = {"va_bene": True}
"""
DICE_SI = "assert len(proposta) > 0, 'vuota'\nassert True, 'boh'\nrisultati = {'va_bene': True}\n"
for che_cosa, programmi, giusto in (("due sorteggi diversi e buoni: vale il primo che supera il controllo", ("2", "3", CONTROLLA), 2), ("il primo e' come l'anno scorso: vale l'altro", ("1", "3", CONTROLLA), 3),
                                    ("un controllore che dice sempre di si' non conta", ("2", "3", DICE_SI, DICE_SI, "4"), None)):
    stato = {}
    chiedi, viste = ai(*(GIRO.replace("PASSO", x) if len(x) == 1 else x for x in programmi), che='regali | disposizione ("Chi", "A chi") | a chi fa il regalo ognuno')
    asyncio.run(G.pronta(stato, "mi fai il sorteggio dei regali? nessuno a se stesso e nessuno come l'anno scorso", dict(FAM), OGGI, chiedi))
    fatti = (stato["programma"].get("risultati") or {}).get("regali")
    nomi = FAM["Documenti/famiglia.txt"].split("\n")
    ver(fatti == (None if giusto is None else [{"Chi": n, "A chi": nomi[(i + giusto) % 5]} for i, n in enumerate(nomi)]), che_cosa, (fatti, len(viste)))

# un programma tagliato a meta' dalla lunghezza
LUNGO = "```python\nx = 3\nrisultati = {'x': x}\nassert x == 3, 'no'\nassert x < 5 and (\n    x > 1 and f'{x"
ver(G.codice(LUNGO) == "x = 3\nrisultati = {'x': x}\nassert x == 3, 'no'", "tagliato nei controlli: si tiene fino all'ultima riga intera", G.codice(LUNGO))
ver(G.codice("```python\nx = 3\nassert x == 3\nrisultati = {'x': [x, 4") .endswith("[x, 4"), "tagliato prima della fine dei risultati: resta com'e', e si rifa'")
ver(G.codice("```python\nrisultati = {'x': 1}\n```") == "risultati = {'x': 1}", "un programma intero non si tocca")

# due programmi d'accordo sulla stessa svista: il seggio 2 tutto a zero, perche' li' il cognome viene prima
NOMI = ["Dario Conti", "Olga Fonti", "Lidia Moro", "Ada Pace", "Ivo Tozzi"]
SEGGI = {"Documenti/seggio 1.txt": "\n".join(f"{n} | {i + 5}" for i, n in enumerate(NOMI)), "Documenti/seggio 2.txt": "\n".join(f"{' '.join(reversed(n.split()))}: voti {i + 11}" for i, n in enumerate(NOMI))}
SPOGLIO = """voti = {}
for r in documenti["seggio 1.txt"].split("\\n"):
    voti[r.split(" | ")[0]] = int(r.split(" | ")[1])
secondo = {}
for r in documenti["seggio 2.txt"].split("\\n"):
    for n in voti:
        if CONFRONTO:
            secondo[n] = int(r.split("voti ")[1])
risultati = {"voti": [RIGA for n in voti]}
assert len(voti) == 5, "mancano candidati"
"""
COLONNE = '{"Candidato": n, "Seggio 1": voti[n], "Seggio 2": secondo.get(n, 0), "Totale": voti[n] + secondo.get(n, 0)}'
TOTALE = '{"Candidato": n, "Totale": voti[n] + secondo.get(n, 0)}'
svista, a_posto = 'r.startswith(n)', 'uguale(r.split(":")[0], n)'
for riga, quale in ((COLONNE, "tutta zero"), (TOTALE, "non cambia niente nei risultati")):
    fa = lambda come: SPOGLIO.replace("CONFRONTO", come).replace("RIGA", riga)  # noqa: E731
    stato = {}
    chiedi, viste = ai(fa(svista), fa(svista), fa(a_posto), fa(a_posto), che='voti | tabella ("Candidato", "Totale") | i voti di ognuno')
    asyncio.run(G.pronta(stato, "mi sommi i voti dei due seggi per ogni candidato?", dict(SEGGI), OGGI, chiedi))
    fatti = (stato["programma"].get("risultati") or {}).get("voti") or []
    ver([r["Totale"] for r in fatti] == [16, 18, 20, 22, 24] and any(quale in str(m) for m in viste), f"un documento che nessuno dei due ha letto si vede: «{quale}»", (fatti, len(viste)))
ver(not G._non_letto(SPOGLIO.replace("CONFRONTO", a_posto).replace("RIGA", TOTALE), G.dati(SEGGI)) and "seggio 2.txt" in G._non_letto(SPOGLIO.replace("CONFRONTO", svista).replace("RIGA", TOTALE), G.dati(SEGGI)), "chi li legge tutti e due non viene disturbato")
ver(programmino.esegui('risultati = [uguale("Conti Dario", "Dario Conti"), uguale("PACE Ada", "Ada Pace"), uguale("Ada Pace", "Ugo Pace"), uguale("da Roma a Milano", "da Milano a Roma"), uguale("sala 2 1", "sala 1 2"), uguale("Ada", "Ada Pace")]', {})["risultati"] == [True, True, False, False, False, False],
    "col cognome davanti e' la stessa persona")

# i numeri scritti all'italiana, e i controlli con un arrotondamento diverso
ver(programmino.esegui('risultati = [numeri("gio 17 dicembre, PIENO, 25 litri, 44,75 euro, km 49.470"), numeri("1.234.567,50 e 3"), numeri("niente"), numeri("il 12/01/2027 alle 16:30"), numeri("voti 13.")]', {})["risultati"] == [[17, 25, 44.75, 49470], [1234567.5, 3], [], [12, 1, 2027, 16, 30], [13]], "tutti i numeri di una riga")
for prova, va in (("round(500 / 30.5, 2) == 16.4", True), ("16.34 == 16.4", False), ("16.4 == 16", False), ("12.35 == 12.31", False), ("0.1 + 0.2 == 0.3", True), ("1624.999 == 1625", True), ("3 == 4", False), ("'a' == 'b'", False)):
    try:
        programmino.esegui(f"risultati = 1\nassert {prova}, 'no'", {})
        ver(va, f"assert {prova}: passa", "")
    except programmino.Fermo:
        ver(not va, f"assert {prova}: si ferma", "")

# gli apostrofi dell'italiano dentro alle virgolette semplici
for prog, atteso in (("x = {'Chi l'ha preso': 'Ada'}\nrisultati = x['Chi l'ha preso']", "Ada"), ("x = [1]\nassert len(x) > 0, 'non c'è nessun bambino'\nrisultati = len(x)", 1), ("n = 'Ada'\nrisultati = f'l'ultima è {n}'", "l'ultima è Ada"),
                     ("risultati = [p.strip() per p in 'a, b'.split(',')]", ["a", "b"]), ("risultati = 'un testo giusto' + \"c'è\"", "un testo giustoc'è")):
    try:
        ver(programmino.esegui(prog, {})["risultati"] == atteso, f"si legge lo stesso: {prog[:50]!r}")
    except programmino.Fermo as exc:
        ver(False, f"si legge lo stesso: {prog[:50]!r}", exc)

sorte = [programmino.esegui("x = list(range(30))\nrisultati = mescola(x)\nassert x == list(range(30))", {})["risultati"] for _ in range(3)]
ver(all(sorted(x) == list(range(30)) for x in sorte) and len({str(x) for x in sorte}) == 3, "a sorte: le stesse cose, ogni volta in un altro ordine")
ver(programmino.esegui("n = ['Ugo', 'Ada', 'Ivo', 'Bea', 'Zoe']\nt = turni(n, mescola(n), non_puo={x: [x] for x in n}, massimo=1)\nrisultati = [{'chi': t[x][0], 'a_chi': x} for x in n]\nassert all(r['chi'] != r['a_chi'] for r in risultati)", {})["risultati"][4]["a_chi"] == "Zoe", "un sorteggio con turni()")

# una domanda corta su un documento solo si legge e basta
UNO, DUE = {"Documenti/a.txt": "\n".join(f"voce {i}: {i * 3}" for i in range(12))}, {"Documenti/a.txt": "\n".join(f"voce {i}: {i * 3}" for i in range(12)), "Documenti/b.txt": "altre: 3\ne: 4"}
for frase, doc, va in (("aggiungi il sale alla lista.txt nei documenti", UNO, False), ("quanto costa rifare le suole? guarda listino.xlsx", UNO, False), ("chi c'e' al banco il 6 gennaio mattina? sta in turni.xlsx", UNO, False),
                       ("metti soci.xlsx in ordine alfabetico", UNO, False), ("quante ore ha fatto Ugo in ore.xlsx?", UNO, True), ("a chi manca il telefono in contatti.csv?", UNO, True), ("dividi le spese a testa", UNO, True),
                       ("quali stanno in tutti e due gli elenchi?", DUE, True)):
    ver(G.serve({}, frase, doc) is va, f"{'si' if va else 'no'}: {frase}")

# la persona giusta in un elenco
ELENCO = ["Dario Conti", "Ada Pace", "Ugo Pace", "Lidia Moro", "Nonna Ines", "Anna Maria Riva", "Zio Berto"]
for scritto, atteso in (("Conti Dario", "Dario Conti"), ("CONTI", "Dario Conti"), ("D. Conti", "Dario Conti"), ("Pace", None), ("Ugo Pace", "Ugo Pace"), ("U. Pace", "Ugo Pace"), ("sig.ra Moro", "Lidia Moro"), ("Moro Lidia (presidente)", "Lidia Moro"), ("Renzo", None),
                        ("ines", "Nonna Ines"), ("Riva Anna Maria", "Anna Maria Riva"), ("Anna Riva", "Anna Maria Riva"), ("A. Riva", "Anna Maria Riva"), ("Ada Conti", None), ("", None), ("A", None), ("13", None)):
    trovato = programmino.esegui("risultati = trova(nome, nomi)", {"nome": scritto, "nomi": list(ELENCO)})["risultati"]
    ver(trovato == atteso, f"«{scritto}» → {atteso}", trovato)
ver(programmino.esegui("risultati = [trova('ada', {'Ada': 1, 'Ugo': 2}), trova(None, ['Ada']), trova('Ada', [None, 3, 'ADA'])]", {})["risultati"] == ["Ada", None, "ADA"], "anche dalle chiavi di un dizionario")

ver(programmino.esegui("x = 3\nassert x == 3, 'il primo calcolo gia' scritto, e' dell'utente'\nrisultati = x", {})["risultati"] == 3, "anche gli accenti fatti con l'apostrofo")
# tre pezzi dello stesso foglio diventano il foglio
URNE = G.dati({"Documenti/candidati.xlsx": "[Foglio: Candidati]\nCandidato | Seggio 1 | Seggio 2 | Totale | Eletto\nAda Pace | (vuota) | (vuota) | (vuota) | (vuota)\nUgo Pace | (vuota) | (vuota) | (vuota) | (vuota)"})
PEZZI = G.che_cosa('voti_1 | tabella ("Candidato", "Seggio 1") | i voti\nvoti_2 | tabella ("Candidato", "Seggio 2") | i voti\nfuori | testo | chi resta fuori\neletti | tabella ("Candidato", "Eletto") | si o no\ndove | testo | percorso della cartella')
ver(G._unite(PEZZI, URNE) == {"tabella": 'tabella con le colonne "Candidato", "Seggio 1", "Seggio 2", "Totale", "Eletto": il foglio «Candidati» con le caselle vuote riempite', "fuori": "testo: chi resta fuori"}, "una tabella sola per il suo foglio", G._unite(PEZZI, URNE))
SOLA = G.che_cosa('voti | tabella ("Candidato", "Totale") | i voti\nsoldi | tabella ("Cassa", "Euro") | quanto')
ver(G._unite(SOLA, URNE) == SOLA, "due tabelle diverse restano due")

# i numeri spezzati alla virgola
BENZINA = G.dati({"Download/nuova.txt": "sab 5, km 49.214, 12 litri, 21,48 euro\ngio 17, 25 litri, 44,75 euro, km 49.470\nmer 30, km 49.950, 30 litri, 53,70 euro",
                  "Documenti/prima.xlsx": "[Foglio: A]\nKm | Litri | Euro\n47120 | 35,2 | 63,01\n47620 | 30,5 | 54,6"})
ver(programmino.esegui("risultati = [pezzi('sab 5, km 49.214, 12 litri, 21,48 euro'), pezzi('Ada,Ugo, Ivo'), pezzi('1, 2,5 e 3'), pezzi('')]", {})["risultati"] == [["sab 5", "km 49.214", "12 litri", "21,48 euro"], ["Ada", "Ugo", "Ivo"], ["1", "2,5 e 3"], []], "divisa alle virgole giuste")
for euro, km, male in (((48, 75, 70), (49214, 49470, 49950), True), ((21.48, 44.75, 53.7), (49, 49, 49), False), ((21.48, 44.75, 53.7), (214, 470, 950), True), ((21.48, 44.75, 53.7), (49214, 49470, 49950), False), ((17, 18, 19), (1, 2, 3), False)):
    tab = {"t": [{"Km": 47120, "Litri": 35.2, "Euro": 63.01}, *({"Km": k, "Litri": 12, "Euro": e} for e, k in zip(euro, km))]}
    ver(bool(G._spezzati(tab, BENZINA)) is male, f"{euro} {km}: {'un pezzo di numero' if male else 'a posto'}", G._spezzati(tab, BENZINA))

INSIEME = G.che_cosa('voti | tabella ("Candidato", "Seggio 1", "Seggio 2") | i voti\nfuori | testo | chi resta fuori')
ver('"Totale", "Eletto"' in G._unite(INSIEME, URNE).get("tabella", ""), "le altre colonne vuote del suo foglio si riempiono insieme", G._unite(INSIEME, URNE))

# il perche' a parole: coi numeri vale solo se lo dicono in due
for uno, due, atteso in (("Bea resta fuori con 35 voti", "fuori Bea (35 voti)", "Bea resta fuori con 35 voti"), ("Bea (9 voti)", "Bea, che ne aveva 35", None), ("19/11 - 17/12", "dal 19 novembre al 17 dicembre", "dal 19 novembre al 17 dicembre"), ("la frazione era gia' piena", "gia' due", "la frazione era gia' piena")):
    stato = {}
    chiedi, _v = ai(*(f"voti = [numero(r.split('|')[1]) for r in documenti['a.txt'].split(chr(10))]\nrisultati = {{'totale': sum(voti), 'perche': {x!r}}}\nassert len(voti) == 6, 'sei'" for x in (uno, due)), che="totale | numero | i voti in tutto\nperche | testo | perche' resta fuori")
    asyncio.run(G.pronta(stato, "quanti voti sono in tutto, e perche' Bea resta fuori?", {"Documenti/a.txt": "\n".join(f"n{i} | {i * 4 + 11}" for i in range(6))}, OGGI, chiedi))
    c_ = stato["programma"]
    ver((c_.get("risultati") or {}).get("totale") == 126 and c_["risultati"].get("perche") == atteso, f"«{uno}» e «{due}»", c_.get("risultati"))

for col, male in ((["39,80", "1:01,20"], False), ([39.8, "1:01,20"], True), ([39.8, 41.05], False), ([39.8, None, "assente"], False), ([8.5, "08:30"], True), ([3, "3 h"], False)):
    ver(bool(G._misti({"t": [{"Tempo": x} for x in col]})) is male, f"la colonna {col}", G._misti({"t": [{"Tempo": x} for x in col]}))

# ---- i numeri aggiunti a mente accanto ai risultati
ALBUM_ = "Le figurine\nI numeri che ho trovato\n37, 149, 135, 101\n82, 194, 34, 146\nKm 49.950 a dicembre"
for scritto, male in (("Trovate: 135. Mancano {{mancano}}", True), ("Mancano {{mancano}}, su 240", False), ("Mancano {{mancano}}: sono 31", False), ("Mancano {{mancano}}: sono 32", True), ("Al 15 dicembre 2026 mancano {{mancano}}", False), ("Il 15 mancano {{mancano}}", True), ("Km 49.950, mancano {{mancano}}", False),
                      ("Mancano {{mancano}}. Ne restano 3", False), ("Tel. 333 5550611, mancano {{mancano}}", True), ("In tutto 1.240,50 euro: {{mancano}}", True), ("In tutto 77 doppie fra {{mancano}}", False)):
    stato = {"chiesto": "l'album ha 240 figurine, quali mancano?", "testi_per_il_file": {"a": ALBUM_}, "programma": {"risultati": {"mancano": list(range(500, 531)), "doppie": [{"Chi": "Ugo", "Quante": 30}, {"Chi": "Bea", "Quante": 47}]}}}
    G.metti(stato, "pc_file_cambia", {"file": "x 9999.docx", "testo": scritto})
    no = G.fermo(stato, {"testo": "x"})
    ver(no.startswith("NON SCRITTO ANCORA: accanto") is male, f"«{scritto}»: {'un numero che non ha detto nessuno' if male else 'a posto'}", no)
    ver(not male or not G.fermo(stato, {"testo": "x"}), "lo si dice una volta sola")

# ---- nella risposta scritta
CON = {"programma": {"risultati": {"classifica": [{"Posto": 1, "Nome": "Ada | Bea", "Tempo": "39,80"}, {"Posto": 2, "Nome": "Ugo", "Tempo": "1:01,20"}], "mancano": [3, 7, 12], "totale": 126, "parti": {"Ivo": "due battute", "Olga": "una"}}}}
TAB = "| Posto | Nome | Tempo |\n| --- | --- | --- |\n| 1 | Ada \\| Bea | 39,80 |\n| 2 | Ugo | 1:01,20 |"
for scritto, atteso in (("Ecco:\n\n{{classifica}}\n\nFatto.", f"Ecco:\n\n{TAB}\n\nFatto."), ("I voti sono {{totale}} in tutto.", "I voti sono 126 in tutto."), ("Mancano {{ mancano }}.", "Mancano 3, 7, 12."), ("{{mancano}}", "- 3\n- 7\n- 12"),
                        ("La classifica: {{classifica}} ecco", f"La classifica: \n\n{TAB}\n\n ecco"), ("Caro {{nome}}, {{totale}}", "Caro {{nome}}, 126"), ("{{parti}}", "- **Ivo**: due battute\n- **Olga**: una"), ("{{parti.Ivo}}", "due battute"), ("niente { qui }", "niente { qui }")):
    ver(G.nella_risposta(CON, scritto) == atteso, f"nella risposta: {scritto[:30]!r}", G.nella_risposta(CON, scritto))
    for passo in (1, 2, 3, 7, 50):   # a pezzi, come arriva: si vede la stessa cosa, e le graffe mai
        s_, visto = G.Scorre(CON), ""
        for i in range(0, len(scritto), passo):
            visto += s_.passa("testo", scritto[i:i + passo])
            if "{{t" in visto or "{{c" in visto or "{{m" in visto or "{{ m" in visto:
                ver(False, "le graffe si sono viste", visto)
        visto += s_.fine()
        if "\n\n" not in atteso or passo == 50:
            ver(visto == atteso, f"a pezzi da {passo}: {scritto[:20]!r}", visto)
ver(G.nella_risposta({}, "{{totale}}") == "{{totale}}" and G.Scorre({}).passa("testo", "{{totale") == "{{totale" and G.Scorre(CON).passa("stato", "{{x") == "{{x", "senza risultati non tocca niente")

# ---- i risultati nei file
panda = {"Documenti/benzina.xlsx": "[Foglio: Benzina]\nData | Km | Litri | Pieno | Km con un litro\n2026-10-04 00:00:00 | 47120 | 35.2 | sì | (vuota)\n2026-10-17 00:00:00 | 47620 | 30.5 | sì | 16.4\n2026-11-05 00:00:00 | 48220 | 24 | sì | (vuota)"}
pp = G.dati(panda)
tab = [dict(r) for r in pp["fogli"]["benzina.xlsx"]["Benzina"]]
tab[2]["Km con un litro"] = 25.0
tab.append({"Data": D(2026, 12, 17), "Km": 49470, "Litri": 25, "Pieno": "sì", "Km con un litro": None})
st = {}
detto, chiamate = G.nota(st, {"risultati": {"tabella": tab, "media": 20.7, "mancano": [3, 11, 18, 26, 27], "parti": {"Amina": "SCENA 1\nVOLPE: ciao", "Elio": "ORSO: boh"}}, "note": [], "dubbi": ["peggio"]}, pp, {"benzina.xlsx": "Documenti/benzina.xlsx"})
ver([a["che"] for _n, a in chiamate] == ["aggiungi", "compila"] and all(a["file"] == "Documenti/benzina.xlsx" for _n, a in chiamate), "e' il suo foglio: la riga nuova e la casella da riempire, gia' pronte", chiamate)
m = G.metti(st, *chiamate[0])
ver(m["righe"] == [{"Data": "17/12/2026", "Km": 49470, "Litri": 25, "Pieno": "sì"}], "si aggiunge solo la riga nuova", m)
m = G.metti(st, *chiamate[1])
ver(m["righe"] == [{"Data": "05/11/2026", "Km con un litro": 25}], "si riempie solo la casella che manca", m)
m = G.metti(st, "crea_file", {"formato": "excel", "fogli": [{"nome": "a", "righe": "{{tabella}}"}, {"nome": "b", "righe": [["Data", "Km", "Litri", "Pieno", "Km con un litro"], ["{{tabella}}"]]}]})
ver(len(m["fogli"][0]["righe"]) == 5 and m["fogli"][1]["righe"] == m["fogli"][0]["righe"], "una tabella intera, con la testata una volta sola", m)
m = G.metti(st, "crea_file", {"formato": "word", "sezioni": [{"titolo": "Amina", "testo": "Oratorio\n{{parti.Amina}}\nfine"}, {"testo": "Mi mancano: {{ mancano }}."}]})
ver(m["sezioni"][0]["testo"] == "Oratorio\nSCENA 1\nVOLPE: ciao\nfine" and m["sezioni"][1]["testo"] == "Mi mancano: 3, 11, 18, 26, 27.", "dentro a un testo: la parte di uno, e un elenco in fila", m)
ver(G.metti(st, "crea_file", {"righe": [{"Numero": "{{mancano}}"}]})["righe"][1] == {"Numero": 11}, "un elenco sotto al nome della colonna")
ver(G.metti(st, "pc_foglio", {"che": "scrivi", "valore": "{{media}}"})["valore"] == 20.7, "un numero resta un numero")
mio = {"testo": "Gentile {{nome_cliente}}, {{data}}"}
ver(G.metti(st, "crea_file", mio) == mio and not G.rimasta(st, mio), "le doppie graffe di un modello dell'utente restano sue")
ver(G.rimasta(st, {"testo": "{{peggio}}"}).startswith("NON SCRITTO ANCORA") and G.rimasta(st, {"testo": "{{parti.Ugo}}"}), "un nome che non c'e' non finisce nel file")
ver("27" in G.fermo(st, {"testo": "Mancano 3, 11, 18 e 26"}), "l'elenco rifatto a mente, con una voce in meno: si dice quale")
ver(not G.fermo(st, {"testo": "Mancano 3, 11, 18 e 26"}), "una volta sola")
ver(not G.fermo({"programma": {"risultati": {"mancano": [3, 11, 18, 26, 27]}}}, {"testo": "Cara Ines, ci vediamo alle 11 del 3."}), "un altro testo, che per caso ha due di quei numeri, non si tocca")
ver(G.metti({}, "crea_file", mio) is mio and not G.rimasta({}, mio) and not G.fermo({}, mio), "senza risultati non cambia niente")

# ---- quando parte
SERVE = {"Documenti/album.docx": TESTI["Documenti/album.docx"]}
ver(G.serve({}, "mi dici quali figurine mi mancano?", SERVE), "c'e' da contare")
ver(not G.serve({"modo": "piano"}, "mi dici quali figurine mi mancano?", SERVE), "in Pianificazione no")
ver(not G.serve({}, "mi dici quali figurine mi mancano?", {"a.txt": "Ciao Ines"}), "non c'e' da dove contare")
ver(not G.serve({"programma": {"volte": 1, "visti": list(SERVE)}}, "mi dici quali figurine mi mancano?", SERVE), "sugli stessi documenti una volta sola")
ver(not G.serve({"programma": {"volte": 3}}, "mi dici quali figurine mi mancano?", SERVE), "tre domande corte al massimo")

# ---- in Jack, dall'inizio alla fine
pulita()
DOC.mkdir(parents=True, exist_ok=True)
(DOC / "album.txt").write_text(TESTI["Documenti/album.docx"], encoding="utf-8")
coda = [BUONO.replace("album.docx", "album.txt")] * 2
RIGA[0] = lambda messages, *a, **k: ("mancano | elenco (numeri) | le figurine che mancano" if "Decidi che risultati" in str(messages[0]) else f"```python\n{coda.pop(0)}\n```" if "programmini" in str(messages[0]) and coda else None)
r, volte = jack("le figurine che ho sono in album, nei Documenti. L'album va dalla 10 alla 59: fammi un file mancano.txt lì accanto con quelle che mi mancano",
                [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/album.txt"})], [("pc_file_cambia", {"azione": "scrivi", "file": "Documenti/mancano.txt", "testo": "Mi mancano: {{mancano}}"})], "Te ne mancano 7: le ho scritte in mancano.txt.")
RIGA[0] = None
scritto = (DOC / "mancano.txt").read_text(encoding="utf-8") if (DOC / "mancano.txt").exists() else ""
ver("14, 21, 28, 35, 42, 49, 56" in scritto, "Jack legge, il computer conta, e nel file ci sono i numeri veri", scritto or str(volte)[-1500:])
ver("TROVATI da Jack sui documenti" in str(volte), "l'AI che risponde li ha visti")

# due documenti: il conto su uno solo non si fa, e non ferma quello su tutti e due (lo spoglio con quattro fogli, 2/1/2027)
pulita()
DOC.mkdir(parents=True, exist_ok=True)
(DOC / "gennaio.csv").write_text("Cliente;Ore\n" + "\n".join(f"C{i};{i}" for i in range(1, 8)), encoding="utf-8")
(DOC / "febbraio.csv").write_text("Cliente;Ore\n" + "\n".join(f"C{i};{i * 2}" for i in range(1, 8)), encoding="utf-8")
fatte = []
def risponde(messages, *a, **k):
    chi = str(messages[0])
    fatte.append("quali" if "Decidi che risultati" in chi else "uno" if "fanno conti su dei dati" in chi else "insieme" if "programmini" in chi else "altro")
    if fatte[-1] == "quali":
        return "ore | numero | le ore in tutto"
    return "```python\nt = 0\nfor f in fogli:\n    for righe in fogli[f].values():\n        t = t + sum(numero(r['Ore']) for r in righe)\nassert t > 0\nrisultati = {'ore': t}\n```" if fatte[-1] == "insieme" else None
RIGA[0] = risponde
r, volte = jack("quante ore ho fatto in tutto fra gennaio.csv e febbraio.csv, nei Documenti? Fammi la somma dei due mesi", [("pc_file_leggi", {"azione": "leggi", "file": ["gennaio.csv", "febbraio.csv"], "cartella": "Documenti"})], "In tutto {{ore}} ore.")
RIGA[0] = None
ver("quali" in fatte and "uno" not in fatte, "li guarda tutti insieme, non uno per uno", fatte)
ver("84" in r["reply"], "e la somma e' quella dei due", r["reply"])

# e nella risposta: la tabella vera al posto delle graffe
pulita()
DOC.mkdir(parents=True, exist_ok=True)
(DOC / "album.txt").write_text(TESTI["Documenti/album.docx"], encoding="utf-8")
coda = [BUONO.replace("album.docx", "album.txt")] * 2
RIGA[0] = lambda messages, *a, **k: ("mancano | elenco (numeri) | le figurine che mancano" if "Decidi che risultati" in str(messages[0]) else f"```python\n{coda.pop(0)}\n```" if "programmini" in str(messages[0]) and coda else None)
r, volte = jack("le figurine che ho sono in album, nei Documenti. L'album va dalla 10 alla 59: quali mi mancano?",
                [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/album.txt"})], "Te ne mancano sette: {{mancano}}.")
RIGA[0] = None
ver("sette: 14, 21, 28, 35, 42, 49, 56." in r["reply"] and "{{" not in r["reply"], "nella risposta i numeri veri, mai le graffe", r["reply"])
fine()
