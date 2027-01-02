"""L'attrezzo generale: quello che va contato, scelto o diviso lo trova un programma scritto dall'AI, due volte, e va nel file senza ricopiarlo (con_un_programma.py, 2/1/2027)."""
import asyncio
import datetime
import json
import re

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
                     ("import os\nrisultati = {'a': os.name}\n", "fuori dal recinto non si esce")):
    try:
        G.fai(prog, dd)
        ver(False, perche)
    except programmino.Fermo:
        ver(True, perche)
ver(programmino.esegui('a = uguale("VOLPE", "Volpe")\nb = uguale("Nicolò", "nicolo\'")\nc = uguale("Ada", "Ugo")\nd = uguale(3, 3)\n', {}) | {} == {"a": True, "b": True, "c": False, "d": True}, "lo stesso nome scritto in due modi")

ver("tutti identici" in G._tutti_uguali({"parti": {n: "TUTTI: la luna, la luna, anche noi vogliamo la luna stasera nel bosco!" for n in ("Ada", "Ugo", "Ivo")}}), "a tutti la stessa cosa: non ha trovato le parti di ognuno, o e' un invito uguale per tutti: si chiede una volta")

# ---- due programmi, scritti ognuno per conto suo
uno = lambda a, b, dd=dd: list(G.in_comune({"risultati": {"x": a}}, {"risultati": {"x": b}}, dd)) == ["x"]  # noqa: E731
for a, b in (([3, 11, 18], [18, 3, 11]), (15.98, 16.0), ("Ada Pace", "ada pace"), ([{"Nome": "Ada", "Totale": 41}, {"Nome": "Ugo", "Totale": 30}], [{"totale": 30.0, "nome": "UGO"}, {"totale": 41, "nome": "Ada", "Note": "prima"}]),
             ({"Ada": "sì", "Ugo": "no"}, {"ADA": True, "ugo": False}), (D(2026, 12, 5), "05/12/2026"), ("1.250,50 euro", 1250.5)):
    ver(uno(a, b), f"sono la stessa cosa: {a!r} e {b!r}")
for a, b in (([3, 11, 18], [3, 11]), (16, 16.4), (41, 42), ("Ada Pace", "Ugo Pace"), ([{"Nome": "Ada", "Totale": 41}], [{"Nome": "Ada", "Totale": 40}]), ({"Ada": "sì"}, {"Ada": "no"}), (True, False), ("Scheda 1", "Scheda 2"), ([], None)):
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
TAB = "| Posto | Nome | Tempo |\n| --- | --- | --- |\n| 1 | Ada / Bea | 39,80 |\n| 2 | Ugo | 1:01,20 |"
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
ver(not G.serve({"programma": {"volte": 1, "visti": G._impronta(SERVE)}}, "mi dici quali figurine mi mancano?", SERVE), "sugli stessi documenti una volta sola")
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

# ---- «un foglio per ogni bambino»: il titolo scritto piu' corto non e' una differenza, di ognuno vale quello che hanno detto in due, e il terzo sa dove guardare (AI vera, 2/1/2027)
COPIONE = "SCENA PRIMA - La piazza del bosco\nVOLPE: Signore e signori, oggi vendo la luna!\nORSO: Nel secchio? Ma ci sta tutta?\nTUTTI: Anche noi vogliamo la luna!\nSCENA SECONDA - La casa dell'Orso\nRICCIO: Forse ha paura di noi, poverina.\nORSO: Una luna paurosa? Mai sentita."
DC = G.dati({"Documenti/copione.docx": COPIONE})
SUE = G._righe_dei(DC)
lungo = "=== SCENA PRIMA - La piazza del bosco ===\nPrima di te: VOLPE: Signore e signori, oggi vendo la luna!\nORSO: Nel secchio? Ma ci sta tutta?\nTUTTI: Anche noi vogliamo la luna!"
corto = "SCENA PRIMA\nVOLPE: Signore e signori, oggi vendo la luna!\nORSO: Nel secchio? Ma ci sta tutta?\nTUTTI: Anche noi vogliamo la luna!"
ver(G._stesso(lungo, corto, SUE), "«SCENA PRIMA» e il titolo intero sono lo stesso titolo")
ver(not G._stesso(lungo, corto.replace("TUTTI: Anche noi vogliamo la luna!", "Fine"), SUE) and not G._stesso(lungo, corto + "\nRICCIO: Forse ha paura di noi, poverina.", SUE), "una battuta in meno o in più è una differenza")
ver(not G._stesso(lungo.replace("SCENA PRIMA - La piazza del bosco", "SCENA SECONDA - La casa dell'Orso"), lungo, SUE), "la scena sbagliata è una differenza")
p_ = lambda **v: {"risultati": {"fogli": v}, "note": []}  # noqa: E731
riccio = "SCENA SECONDA\nRICCIO: Forse ha paura di noi, poverina."
uno, due, tre = p_(Tobia=lungo, Elio=riccio), p_(Tobia=corto, Elio=corto), p_(Tobia=riccio, Elio=riccio)
ver(G._uno_per_uno([uno, due, tre], "fogli", DC) == {"Tobia": lungo, "Elio": riccio}, "di ognuno vale quello che hanno detto in due", G._uno_per_uno([uno, due, tre], "fogli", DC))
ver(G._uno_per_uno([uno, due], "fogli", DC) is None and G._uno_per_uno([uno, due, p_(Tobia=riccio, Elio="SCENA PRIMA\nORSO: Nel secchio? Ma ci sta tutta?")], "fogli", DC) is None and G._uno_per_uno([uno, due, p_(Tobia=lungo, Elio=riccio, Ugo=riccio)], "fogli", DC) is None,
    "se su uno non vanno d'accordo in due, niente")
ver(G._uno_per_uno([{"risultati": {"fogli": [1]}, "note": []}] * 3, "fogli", DC) is None, "solo per le cose divise per persona")
d_ = G._punti_diversi(uno, due, DC, ["fogli"])
ver("«Elio»: la riga «RICCIO: Forse ha paura di noi, poverina.» ci va o no?" in d_ and "Tobia" not in d_, "il terzo sa dove guardare, con la riga com'è scritta", d_)
t1, t2 = ({"risultati": {"voti": [{"Nome": "Ugo", "Voti": 5}, {"Nome": "Ada", "Voti": v}, *altre], "quanti": q}, "note": []} for v, q, altre in ((7, 3, []), (8, 4, [{"Nome": "Ivo", "Voti": 1}])))
d_ = G._punti_diversi(t1, t2, DC, ["voti", "quanti"])
ver("«Ada», colonna «Voti»" in d_ and "«Ivo» ci va o no?" in d_ and "quanti: quali righe contano" in d_ and not re.search(r"\b[78]\b", d_), "i punti, mai le risposte", d_)
ver(G._punti_diversi(t1, t1, DC, ["voti"]) == "" and G._punti_diversi({"risultati": {}}, t1, DC, ["voti"]) == "", "niente di diverso, niente da dire")

# ---- i venticinque errori trovati da chi l'ha riguardato da capo (2/1/2027)
es = lambda e, x=None: programmino.esegui("risultati = " + e, {"x": x})["risultati"]  # noqa: E731
for nome, elenco, atteso in (("interno 1", ["interno 10", "interno 2"], None), ("classe 1 A", ["classe 10 A", "classe 1 B"], None), ("tavolo 1", ["tavolo 14"], None), ("Interno 3", ["interno 2", "interno 3"], "interno 3"), ("Luca", ["Anna De Luca"], None),
                             ("De Luca", ["Anna De Luca"], "Anna De Luca"), ("Maria", ["Ugo Di Maria"], None), ("Angelo", ["Ivo D'Angelo"], None), ("D'Angelo", ["Ivo D\u2019Angelo"], "Ivo D\u2019Angelo"), ("Mario Rossi jr", ["Mario Rossi"], None),
                             ("Tozzi, Villa, Fonti", ["Tozzi", "Serra"], None), ("Ivo Tozzi, Renzo Villa", ["Tozzi"], None), ("Tozzi, Ivo", ["Tozzi"], "Tozzi"), ("latte", ["latte di mandorla"], None), ("farina integrale", ["farina"], None), ("la Volpe", ["Volpe", "Orso"], "Volpe"), ("La Rosa", ["Ugo La Rosa", "Rosa Neri"], "Ugo La Rosa"), ("M. Di Maria", ["Mario Di Maria", "Ugo Di Maria"], "Mario Di Maria"),
                             ("Moro Lidia (presidente)", ["Lidia Moro", "Ada Pace"], "Lidia Moro"), ("Rossi Anna", ["Rossi", "Neri"], "Rossi"), ("anna", ["anna de luca"], "anna de luca")):
    ver(es(f"trova({nome!r}, x)", elenco) == atteso, f"trova «{nome}» in {elenco}", es(f"trova({nome!r}, x)", elenco))
try:
    ver(False, "due persone diverse sullo stesso «Rossi»", es('[trova("Rossi Anna", x), trova("Rossi Marco", x)]', ["Rossi", "Neri"]))
except programmino.Fermo as exc:
    ver("Rossi Marco" in str(exc), "due persone diverse sullo stesso «Rossi»: si ferma e lo dice", exc)
for testo, atteso in (("+1.450,00 / \u221284,30 / -62,10", [1450, -84.3, -62.1]), ("mi mancano 3,7,12,15,20", [3, 7, 12, 15, 20]), ("101,102,205", [101, 102, 205]), ("n.5 sedie a €.12,50", [5, 12.5]), ("pag.12", [12]), ("0.500 kg", [.5]), ("km 49.214, 12 litri, 21,48 euro", [49214, 12, 21.48]),
                      ("-3 uova\n-12 mele\n-84,30", [3, 12, -84.3]), ("dal 5-10 al 2026-01-05", [5, 10, 2026, 1, 5]), ("1.234.567,89 e 1,234.50", [1234567.89, 1234.5]), ("(-30 €)", [-30])):
    ver(es("numeri(x)", testo) == atteso, f"i numeri di «{testo[:30]}»", es("numeri(x)", testo))
for testo, atteso in (("Ada;12,50;3", ["Ada", "12,50", "3"]), ("Ugo Neri,1980,347 1234567", ["Ugo Neri", "1980", "347 1234567"]), ("via Roma 12,20100 Milano", ["via Roma 12", "20100 Milano"]), ("12 litri, 21,48 euro", ["12 litri", "21,48 euro"]), ("farina 1,250 kg, uova 3", ["farina 1,250 kg", "uova 3"]), ("3,7,12", ["3", "7", "12"])):
    ver(es("pezzi(x)", testo) == atteso, f"i pezzi di «{testo}»", es("pezzi(x)", testo))
for a, b, si in (("Milano - Roma", "Roma - Milano", 0), ("Inter-Juve", "Juve-Inter", 0), ("0+", "0-", 0), ("C", "C++", 0), ("Ada batte Ugo", "Ugo batte Ada", 0), ("Conti, Dario", "dario conti", 1), ("Rossi Anna-Maria", "Anna-Maria Rossi", 1), ("A+", "a +", 1), ("De Luca Anna", "Anna De Luca", 1)):
    ver(es(f"uguale({a!r}, {b!r})") is bool(si), f"uguale({a}, {b})")
for x, atteso in (("3 maggio 2026", D(2026, 5, 3)), ("1° marzo 2027", D(2027, 3, 1)), ("lunedì 4 maggio 2026", D(2026, 5, 4)), ("martedì 5/5/2026", D(2026, 5, 5)), ("31 febbraio 2026", None), ("3 marmellate 2026", None)):
    ver(programmino.data(x) == atteso, f"la data «{x}»", programmino.data(x))

st_ = lambda a, b: (G._stesso(a, b, set()), G._stesso(b, a, set()))  # noqa: E731
for a, b in (("Ada Pace", "Ada Pace (Montalto)"), ("sì", True), ("X", True), ("5 ore", 5), ("5 ore", "5h"), ("€ 12,50", 12.5), (15.98, 16.0), ({"a": [], "b": [1]}, {"a": [], "b": [1]}), ({"Ada": 3, "Bea": 0}, {"Ada": 3}), ("a\n\nb c", "a\nb c"), ([{"N": "Ada", "Paga (euro)": 12.5}], [{"N": "Ada", "Paga": 12.5}]),
             ([{"Nome": "Ada", "Tot": 3}, {"Nome": "Ugo", "Tot": 4}], [{"Nome": "Ada", "Da dare": 3}, {"Nome": "Ugo", "Da dare": 4}]), ("3 maggio 2026", D(2026, 5, 3))):
    ver(st_(a, b) == (True, True), f"lo stesso risultato: {a} e {b}", st_(a, b))
for a, b in (("ha pagato tutto", "non ha pagato tutto"), ("Ada Pace", "Ada Pace, Ugo Neri"), ("Ada, Ugo", "Ada, Ugo, Ivo"), ("Ada Pace", "Ada Pace (non viene)"), ("X", 1), ("N", 0), ("S", "X"), ("A+", "A-"), ("6+", "6-"), ("2-1", "1-2"), ("5 ore", "5 euro"), ("5 €", "5 %"), (1250, 1249.95), (10, 10.05), ("-12", "12"),
             ({"Totale (euro)": 12.5}, {"Totale (euro)": 12.46}), ([{"N": "Ada", "Costo": 12.5}], [{"N": "Ada", "Costo": 12.46}]), ([], None), ("Rossi", "Rossi Anna")):
    ver(st_(a, b) == (False, False), f"due risultati diversi: {a} e {b}", st_(a, b))
DS = {"documenti": {"a.txt": "Ada: luce bimestre 42,00\nUgo: gas di marzo 30,00"}, "fogli": {}}
ic = lambda v, w, f="", ch="": G.in_comune({"risultati": {"k": v}}, {"risultati": {"k": w}}, DS, {"k": f} if f else None, ch).get("k", "no")  # noqa: E731
P_ = lambda *r: [{"Nome": n, "Punti": p} for n, p in r]  # noqa: E731
COL = 'tabella con le colonne "Nome", "Punti": la classifica'
ver(ic("luce bimestre 42,00\nDa pagare: 82,00", "luce bimestre 42,00\nDa pagare: 42,00") == "no", "il totale in fondo al foglietto, diverso")
ver(ic("luce bimestre 42,00\nDa pagare: 42,00", "luce bimestre 42,00") == "luce bimestre 42,00", "il totale messo da uno solo non passa")
ver(ic(["Ada", "Ivo", "Ugo"], ["Ada", "Ugo", "Ivo"], "elenco (parole): i corridori in ordine di arrivo") == "no" and ic(["Ada", "Ivo"], ["Ivo", "Ada"], "elenco: i corridori", "mettimeli in ordine di arrivo") == "no", "l'ordine di arrivo si guarda posto per posto")
ver(ic(["Ada", "Ivo", "Ugo"], ["Ada", "Ugo", "Ivo"], "elenco (parole): chi manca") == ["Ada", "Ivo", "Ugo"], "un elenco di chi manca va bene in ogni ordine")
ver(ic(P_(("Ada", 9), ("Ugo", 7), ("Ivo", 7)), P_(("Ada", 9), ("Ivo", 7), ("Ugo", 7)), COL) != "no" and ic(P_(("Ada", 9), ("Zoe", 3), ("Ugo", 7)), P_(("Ada", 9), ("Ugo", 7), ("Zoe", 3)), COL) == "no", "in classifica chi e' a pari puo' stare prima o dopo, gli altri no")
ver(ic([{"Nome": "Ada", "Ore": 3, "Paga": 30}], [{"Nome": "Ada", "Ore": 3}], 'tabella con le colonne "Nome", "Ore": x') == [{"Nome": "Ada", "Ore": 3}], "una colonna messa da uno solo non l'ha ricontrollata nessuno: resta fuori")
ver(ic([{"Nome": "Ada", "Ore": 3, "Paga": 30}], [{"Nome": "Ada", "Ore": 3}], 'tabella con le colonne "Nome", "Ore", "Paga": x') == "no", "e se era una di quelle chieste, non si e' d'accordo")
_punti = {"p": {"Ada": 70.5, "Ugo": 64}}
ver(G._forma_sbagliata({"p": "elenco: i punti"}, _punti) == "" and _punti == {"p": ["Ada: 70,5", "Ugo: 64"]} and "lista" in G._forma_sbagliata({"p": "elenco: i punti"}, {"p": {"Ada": [1]}}), "«nome: valore» e' gia' un elenco", _punti)
ver(ic(["Ada: 70,5", "Ugo: 64"], ["ADA: 70.5", "Ugo: 64.0"]) != "no" and ic(["Ada: 70,5", "Ugo: 64"], ["ADA: 71.5", "Ugo: 64.0"]) == "no" and ic(["Ada: 70,5"], ["Ivo: 70,5"]) == "no" and ic("Turno: 10", "Turno: no") == "no" and ic("Ada: viene", "Ada: non viene") == "no",
    "«Ada: 70,5» e «ADA: 70.5» sono la stessa cosa, «71.5» no")
ver(ic("Ada; Ugo; Ivo Neri", "Ivo Neri\nAda\nUgo") == "Ada; Ugo; Ivo Neri" and ic("Ada, Ugo", "Ada, Ugo, Ivo") == "no" and ic("Ada, Ugo", "Ugo, Ada", "testo: i nomi in ordine di arrivo") == "no" and ic("viene, paga", "paga, non viene") == "no" and ic("scena 1, scena 2", "scena 2, scena 1") == "no", "gli stessi nomi scritti in fila, con le virgole o uno per riga")
ver(ic([], []) == [] and ic([], ["Ada"]) == "no" and ic({}, {}) == {}, "nessuno, detto da tutti e due")
ver("mancano le colonne 'Paga (euro)'" in G._forma_sbagliata({"k": 'tabella con le colonne "Nome", "Paga (euro)": x'}, {"k": [{"Nome": "Ada", "Soldi": 3}]}) and not G._forma_sbagliata({"k": 'tabella con le colonne "Nome", "Paga (euro)": x'}, {"k": [{"Nome": "Ada", "Paga": 3}]}), "le colonne chieste devono esserci")
D3 = {"documenti": {"a.txt": "Ada 3\nUgo 5\nBea 7"}, "fogli": {}}
ver(G.fai('v=[1,2,3]\nx = 108\nassert round(x,2)==109.5, "no"\nassert x == 108 and sum(v) == 77, "che"\nrisultati={"x":x}', D3)["risultati"] == {"x": 108}, "via solo i confronti coi numeri fatti a mente")
for prog, frase, perche in (("v=[numeri(r)[0] for r in documenti['a.txt'].split('\\n')]\nrisultati={'x':sum(v[:2])}\nassert len(v[:2]) == 2, 'due'\nassert sum(v[:2]) <= 6, 'al massimo sei'", "somma, al massimo sei", "il limite detto a parole resta"),
                            ("g = data(2026, 5, 3)\nrisultati = {'x': g}\nassert g.weekday() < 5, 'mai di domenica'", "quando?", "il 5 di weekday() non e' un conto fatto a mente"),
                            ("x = 3.14159\ny = numeri(documenti['a.txt'])[0]\nrisultati = {'x': x}\nassert round(x, 2) == y, 'non torna'", "quanto?", "nemmeno il 2 di round(x, 2)")):
    try:
        ver(False, perche, G.fai(prog, D3, frase))
    except programmino.Fermo as exc:
        ver("AssertionError" in str(exc), perche, exc)

# nessuno, trovato davvero
SOCI_ = {"D/soci.txt": "\n".join(f"{n}: 20" for n in "Ada Ugo Bea Ivo Zoe Lia".split())}
p_zero = "risultati = {'chi_manca': [r for r in documenti['soci.txt'].split(chr(10)) if numeri(r)[0] < 20]}\nassert documenti, 'vuoto'"
chiedi, viste_ = ai(*[p_zero] * 4, che="chi_manca | elenco (parole) | chi non ha pagato")
stato = {}
detto_, _ch = asyncio.run(G.pronta(stato, "chi deve ancora pagare la quota?", SOCI_, OGGI, chiedi))
ver(stato["programma"].get("risultati") == {"chi_manca": []} and "nessuno" in detto_, "non manca nessuno: cercato due volte da tutti e due, e si dice", detto_[:300])
ver(G.nella_risposta(stato, "Devono pagare: {{chi_manca}}.") == "Devono pagare: nessuno.", "nessuno, nella risposta", G.nella_risposta(stato, "Devono pagare: {{chi_manca}}."))

# due classifiche dello stesso foglio restano due; la firma la mette lui
VEND = G.dati({"D/vendite.xlsx": "[Foglio: Gen]\nVenditore | Pezzi | Incasso | Firma\n" + "\n".join(f"V{i} | {i} | {i * 10} | (vuota)" for i in range(1, 7))})
due_c = {"per_pezzi": 'tabella con le colonne "Venditore", "Pezzi": classifica per pezzi', "per_incasso": 'tabella con le colonne "Venditore", "Incasso": classifica per incasso'}
ver(G._unite(due_c, VEND, "fammi due classifiche, una per pezzi e una per incasso") == due_c, "due classifiche restano due")
ORE_ = G.dati({"D/ore.xlsx": "[Foglio: Ore]\nNome | Ore | Totale | Firma\nAda | 3 | (vuota) | (vuota)\nUgo | 4 | (vuota) | (vuota)"})
PAGHE = {"paghe": 'tabella con le colonne "Nome", "Ore", "Totale": la paga'}
ver(G._unite(PAGHE, ORE_, "riempimi il totale, 9 euro l'ora") == PAGHE, "la colonna della firma non la riempie nessuno")
suo = G._nel_suo_foglio([{"Nome": "Ada", "Ore": 3, "Totale": 27}, {"Nome": "Ugo", "Ore": 4, "Totale": 36}], ORE_)
ver(suo and suo["riempite"] == [{"Nome": "Ada", "Totale": 27}, {"Nome": "Ugo", "Totale": 36}] and not suo["sopra"], "il suo foglio si riempie anche senza la colonna della firma", suo)
QUOTE = G.dati({"D/soci.xlsx": "[Foglio: Soci]\nNome | Quota | Versato\nAda | 20 | 20\nUgo | 20 | 5\nBea | 20 | 0"})
RESTO = {"risultati": {"resto": [{"Nome": "Ada", "Quota": 0, "Versato": 20}, {"Nome": "Ugo", "Quota": 15, "Versato": 5}, {"Nome": "Bea", "Quota": 20, "Versato": 0}]}, "note": []}
for frase, quante in (("fammi vedere quanto deve ancora ciascuno", 0), ("aggiorna il foglio con quello che resta", 1)):
    detto_, ch_ = G.nota({}, {**RESTO}, QUOTE, None, frase)
    ver(len(ch_) == quante, f"sopra a quello che c'e' scritto: «{frase}»", ch_)
import time  # noqa: E402
GRANDE = G.dati({"D/mille.xlsx": "[Foglio: A]\nCodice | Nome | Prezzo | Nuovo\n" + "\n".join(f"C{i} | articolo {i} | {i % 90},50 | (vuota)" for i in range(1000))})
righe_ = [{"Codice": f"C{i}", "Nome": f"articolo {i}", "Prezzo": i % 90 + .5, "Nuovo": round((i % 90 + .5) * 1.1, 2)} for i in range(999, -1, -1)]
da_ = time.perf_counter()
suo = G._nel_suo_foglio(righe_, GRANDE)
ver(suo and len(suo["riempite"]) == 1000 and time.perf_counter() - da_ < 6, "mille righe nel suo foglio, in un altro ordine, senza tenere fermo nessuno", time.perf_counter() - da_)

# due programmi con gli stessi numeri, e una colonna a parole detta in due modi
PRE = lambda quanto, *m: [{"Chi": n, "Totale": t, "Inizio": i, "Mobili": x} for (n, t, i), x in zip((("Alberti", 1920, "lunedì 1 febbraio 2027"), ("Nuova Tinta", quanto, "15/02/2027"), ("Sarti", 2040, "25/01/2027")), m)]  # noqa: E731
r_ = lambda v: {"risultati": {"t": v}, "note": []}  # noqa: E731
ver(G._per_colonne(r_(PRE(1969, "Sposta lui", "Tocca a noi", "lui")), r_([{**r, "Inizio": str(r["Inizio"]).replace("lunedì ", "")} for r in reversed(PRE(1969, "li sposta lui", "noi", "li sposta lui"))]), DS, "t") == ([{"Chi": n, "Totale": t, "Inizio": i} for n, t, i in (("Alberti", 1920, "lunedì 1 febbraio 2027"), ("Nuova Tinta", 1969, "15/02/2027"), ("Sarti", 2040, "25/01/2027"))], ["Mobili"]),
    "i prezzi restano, e la colonna a parole la legge l'AI", G._per_colonne(r_(PRE(1969, "Sposta lui", "Tocca a noi", "lui")), r_(PRE(1969, "li sposta lui", "noi", "li sposta lui")), DS, "t"))
ver(G._per_colonne(r_(PRE(1969, "a b", "c d", "e")), r_(PRE(1970, "f g", "h", "i")), DS, "t") is None and G._per_colonne(r_(PRE(1969, "a", "b", "c")), r_(PRE(1969, "a", "b", "c")[:2]), DS, "t") is None and G._per_colonne(r_(PRE(1969, "3", "4", "5")), r_(PRE(1969, "3", "4", "6")), DS, "t") is None, "un prezzo, una riga o un numero diverso: niente")
chiedi, viste_ = ai(*(f"risultati = {{'t': {PRE(1969, *m)!r}}}\nassert documenti, 'x'" for m in (("Sposta lui", "Tocca a noi", "lui"), ("li sposta lui", "noi", "li sposta lui"))), che='t | tabella ("Chi", "Totale", "Inizio", "Mobili") | i preventivi a confronto')
stato = {}
detto_, _ch = asyncio.run(G.pronta(stato, "confronta i tre preventivi: quanto si spende, e chi sposta i mobili?", SOCI_, OGGI, chiedi))
ver(len(viste_) == 3 and [*stato["programma"]["risultati"]["t"][0]] == ["Chi", "Totale", "Inizio"] and "mancano le colonne «Mobili»" in detto_, "basta in due, e si dice quale colonna leggere", detto_[:500])

# nei file
RIS = {"programma": {"risultati": {"totale": 126, "prezzo": 1250.5, "nomi": ["Ada", "Ugo"], "punti": [3, 5], "vuoto": [], "per_citta": {"Aci Trezza": {"voti": 3}}, "parti": {"D'Angelo Ivo": "ciao"}, "mancano": {"Ugo": []}, "classifica": [{"Nome": "Ada", "Tempo": "39,80"}, {"Nome": "Ugo; jr", "Tempo": "41,05"}], "conto": [{"Chi": "Ada", "Euro": 1250.5}, {"Chi": "Ugo", "Euro": 30.0}]}, "pezzi": {}}}
m_ = lambda a, s="crea_file": G.metti(json.loads(json.dumps(RIS)), s, a)  # noqa: E731
for a, atteso in (({"righe": [["Numero"], ["{{vuoto}}"]]}, {"righe": [["Numero"], ["nessuno"]]}), ({"testo": "Ugo, ti mancano: {{mancano.Ugo}}."}, {"testo": "Ugo, ti mancano: nessuno."}), ({"righe": [["Mancano", "{{nomi}}"]]}, {"righe": [["Mancano", "Ada, Ugo"]]}),
                  ({"righe": [{"Nome": "{{nomi}}", "Presente": ""}]}, {"righe": [{"Nome": "Ada", "Presente": ""}, {"Nome": "Ugo", "Presente": ""}]}), ({"righe": [{"Nome": "{{nomi}}", "Punti": "{{punti}}"}]}, {"righe": [{"Nome": "Ada", "Punti": 3}, {"Nome": "Ugo", "Punti": 5}]}),
                  ({"righe": [["Nome", "Firma"], ["{{nomi}}", ""]]}, {"righe": [["Nome", "Firma"], ["Ada", ""], ["Ugo", ""]]}), ({"testo": "{{parti['D'Angelo Ivo']}} {{per_citta.Aci Trezza.voti}}"}, {"testo": "ciao 3"}), ({"testo": "costa {{prezzo}} euro"}, {"testo": "costa 1.250,50 euro"}),
                  ({"valori": "{{classifica.Tempo}}"}, {"valori": ["39,80", "41,05"]})):
    ver(m_(a) == atteso, f"al suo posto: {str(a)[:60]}", m_(a))
ver(m_({"file": "Documenti/c.csv", "testo": "{{classifica}}"}, "pc_file_cambia")["testo"] == 'Nome;Tempo\nAda;39,80\n"Ugo; jr";41,05', "in un .csv coi punti e virgola", m_({"file": "Documenti/c.csv", "testo": "{{classifica}}"}, "pc_file_cambia"))
ver(json.loads(m_({"file": "c.json", "testo": '{"c": {{classifica}}, "t": {{totale}}, "n": "{{nomi}}"}'}, "pc_file_cambia")["testo"]) == {"c": RIS["programma"]["risultati"]["classifica"], "t": 126, "n": "Ada, Ugo"}, "in un .json un JSON che si legge")
ver(m_({"diapositive": [{"titolo": "C", "punti": ["{{classifica}}"]}, {"titolo": "N", "punti": "{{nomi}}"}]}, "crea_presentazione") == {"diapositive": [{"titolo": "C", "punti": ["Ada: 39,80", "Ugo; jr: 41,05"]}, {"titolo": "N", "punti": ["Ada", "Ugo"]}]}, "nelle diapositive un punto per riga")
for a in ({"file": "pagina.html", "testo": "<li v-for='n in nomi'>{{ nomi }}</li>"}, {"file": "lettera.tex", "testo": "{{totale}}"}, {"file": "a.html", "testo": "{% for n in nomi %}{{nomi}}{% endfor %}"}):
    ver(m_(a, "pc_file_cambia") == a and not G.rimasta(json.loads(json.dumps(RIS)), a), f"le doppie graffe di un suo modello restano sue: {a['file']}")
s_ = {}
G.nota(s_, {"risultati": {"nome": "Ada", "totale": 3}, "note": []}, {"documenti": {"modello.docx": "Gentile {{nome}},"}, "fogli": {}}, None, "quanto fa in tutto?")
ver(sorted(s_["programma"]["risultati"]) == ["nome_trovato", "totale"], "un nome che nel suo modello c'e' gia' fra le graffe, da noi si chiama in un altro modo", s_)
s_ = json.loads(json.dumps(RIS))
ver([bool(G.rimasta(s_, {"testo": "{{totale.altro}}"})) for _ in range(4)] == [True, True, False, False], "un nome sbagliato si rimanda due volte al massimo")

# gli allarmi falsi
REG = {"documenti": {"r.txt": "Ada: presenze 20, assenze 0\nUgo: presenze 19, assenze 0\nBea: presenze 18, assenze 0"}, "fogli": {}}
T0 = {"t": [{"Nome": n, "Presenze": p, "Assenze": 0} for n, p in (("Ada", 20), ("Ugo", 19), ("Bea", 18))]}
ver(not G._a_zero(T0, REG) and "tutta zero" in G._a_zero(T0, {"documenti": {"r.txt": "Ada: presenze 20, assenze 3"}, "fogli": {}}), "le assenze a zero ci sono davvero")
LIS = {"documenti": {"l.txt": "Primi: gnocchi 3,50\nPrimi: zuppa 4,80\nDolci: torta 21,48\nDolci: budino 7,48"}, "fogli": {}}
ver(not G._spezzati({"q": [{"Tipo": "Primi", "Piatti": 3}, {"Tipo": "Dolci", "Piatti": 4}]}, LIS) and G._spezzati({"q": [{"Tipo": "a", "Prezzo": 48}, {"Tipo": "b", "Prezzo": 21}]}, LIS), "quanti piatti non e' un prezzo spezzato")
def s_mente(t, ris=None):  # noqa: E302
    s = {"programma": {"risultati": ris or {"totale": 126}}, "testi_per_il_file": {"a": "Incasso 300\n45 | 80\nalle 20:45"}, "richiesta_intera": ""}
    return G._a_mente(s, {"testo": t})
for t in ("IVA 22%, totale {{totale}}", "art. 1136, totale {{totale}}", "Ore 20.45: {{totale}}", "45 e 80, {{totale}}", "via Roma 18: {{totale}}"):
    ver(not s_mente(t), f"un numero che si puo' dire: {t}", s_mente(t))
ver(not s_mente("in media 63 e -126 {{v}}", {"v": [126, 0]}) and s_mente("sono 777 {{totale}}"), "la media dei risultati si', un numero inventato no", s_mente("in media 63 e -126 {{v}}", {"v": [126, 0]}))
s_ = {"programma": {"risultati": {"totale": 126}}, "testi_per_il_file": {}}
G.metti(s_, "crea_file", {"testo": "sono 777 {{totale}}"})
G.metti(s_, "crea_file", {"testo": "tutto qui"})
ver(not s_["programma"].get("a_mente"), "quello trovato nella chiamata di prima non resta addosso a questa", s_)
V_ = {"programma": {"risultati": {"v": [1250, 300, 4500, 80, 75], "n": ["Ada", "Ugo", "Bea", "Ivo", "Zoe"]}}}
ver(not G.fermo(json.loads(json.dumps(V_)), {"testo": "1.250, 300, 4.500, 80 e 75"}) and not G.fermo(json.loads(json.dumps(V_)), {"testo": "I primi tre: Ada, Ugo, Bea"}) and G.fermo(json.loads(json.dumps(V_)), {"testo": "Ada, Ugo, Bea"}), "i numeri coi punti, e «i primi tre»")

# nella chat, mentre arriva
SC_ = {"programma": {"risultati": {"mancano": [3, 5], "voti": {"Ada": 3}, "prezzo": 1250.5, "t": [{"Chi": "a|b", "Euro": 30.0}, {"Chi": "c", "Euro": 2.5}]}, "pezzi": {}}}
for frase, atteso in (("{{mancano}} sono quelle che ti mancano.", "3, 5 sono quelle che ti mancano."), ("Ecco:\n{{mancano}}\nFine", "Ecco:\n- 3\n- 5\nFine"), ("Voti: {{voti}} in tutto", "Voti: Ada 3 in tutto"), ("Sono {{prezzo}} euro in tutto", "Sono 1.250,50 euro in tutto"), ("Sono {{prezzo}}", "Sono 1250,5"),
                      ("{{t}}", "| Chi | Euro |\n| --- | --- |\n| a/b | 30,00 |\n| c | 2,50 |")):
    ver(G.nella_risposta(SC_, frase) == atteso, f"in chat: {frase}", G.nella_risposta(SC_, frase))
    for quanto in (1, 2, 3, 7, 50):
        scorre = G.Scorre(SC_)
        arrivato = "".join(scorre.passa("testo", frase[i:i + quanto]) for i in range(0, len(frase), quanto)) + scorre.fine()
        ver(arrivato == atteso, f"a pezzi da {quanto}: {frase}", arrivato)

# quando parte, e quando i dati cambiano
ORE2 = {"D/ore.txt": "\n".join(f"{n}: {o} ore il {g}/12/2026" for n, o, g in (("Ada", 3, 1), ("Ugo", 5, 2), ("Bea", 4, 3), ("Ivo", 6, 4), ("Zoe", 2, 5), ("Lia", 7, 6), ("Olga", 1, 7), ("Dino", 8, 8)))}
for frase in ("fammi due squadre equilibrate", "fammi i gruppi da tre", "estrai a sorte tre nomi", "raddoppiami le dosi", "ci sono nomi ripetuti?", "mettimeli in ordine dal piu' alto al piu' basso", "qual e' la spesa piu' grossa?", "chi e' stato assente?", "controlla se i conti tornano", "a chi tocca domenica?", "mi bastano i soldi?", "quanti siamo?", "il totale?",
              "tira fuori quelli sopra le otto ore", "elencami quelli che hanno fatto piu' di 5 ore", "come verrebbero coi prezzi del dieci per cento in piu'?"):
    ver(G.serve({}, frase, ORE2), f"parte: {frase}")
for frase in ("riscrivi la lettera all'amministratore un po' piu' gentile, che sembra che lo sto sgridando, e aggiungi che vorrei una risposta entro la settimana", "rispondi a questa lettera dicendo che l'elettricista viene martedi' e che mi scuso per il disagio, firmata dall'amministratore Dario Conti",
              "scrivi un tema sulla luce partendo da questa lettera, di almeno due pagine, con parole tue, per la scuola media", "mi spieghi che cosa vuol dire, che non ho mai fatto una torta? dimmi dove si puo' sbagliare di piu'", "che giorno hanno fatto la riunione?", "quanto costa rifare le suole?", "metti in ordine alfabetico"):
    ver(not G.serve({}, frase, ORE2), f"non parte: {frase[:60]}")
s_ = {"programma": {"volte": 1, "visti": G._impronta(ORE2), "risultati": {"ore": 36}}}
ver(not G.serve(s_, "quante ore in tutto?", ORE2) and s_["programma"]["risultati"], "gli stessi documenti non si ricontano")
ver(G.serve(s_, "quante ore in tutto?", {"D/ore.txt": ORE2["D/ore.txt"] + "\nRita: 50 ore il 9/12/2026"}) and "risultati" not in s_["programma"], "il foglio e' cambiato: i risultati di prima non valgono piu'", s_["programma"])
s_ = {"programma": {"volte": 1, "visti": G._impronta(ORE2), "risultati": {"ore": 36}, "usati": ["Documenti/ore.txt"]}}
ver(not G.serve(s_, "quante ore in tutto?", {"D/ore.txt": ORE2["D/ore.txt"] + "\nTotale: 36"}) and s_["programma"]["risultati"] == {"ore": 36} and not G.serve(s_, "quante ore in tutto?", {"D/ore.txt": ORE2["D/ore.txt"] + "\nTotale: 36"}), "se i risultati ce li abbiamo scritti noi, non si rifa' tutto", s_["programma"])
# ---- i venti errori trovati da un secondo controllo (2/1/2027)
n_ = programmino.numeri
for testo, attesi in (("-20,00 luce", [-20.0]), ("-45,50 spesa\n+900,00 stipendio\n-60 benzina", [-45.5, 900.0, -60.0]), ("-3 uova\n-2 mele", [3.0, 2.0]), ("-1,50 l di latte", [1.5]), ("-1,5 kg farina", [1.5]), ("- 20,00 luce", [20.0]), ("-20,00 € luce", [-20.0])):
    ver(n_(testo) == attesi, f"il meno in cima alla riga: {testo!r}", n_(testo))
for nome, elenco, atteso in (("Ada Conti e Ugo Neri", ["Ada Conti", "Bea Pace"], None), ("Ada Conti / Ugo Neri", ["Ada Conti"], None), ("Ada Conti - Ugo Neri", ["Ada Conti"], None), ("Ada, Ugo", ["Ada", "Bea"], None), ("Via Roma", ["Via Roma 10"], None), ("via Roma 10", ["Via Roma 10"], "Via Roma 10"), ("Panificio Conti", ["Conti", "Neri"], None),
                            ("Juventus B", ["Juventus", "Inter"], None), ("Farina 00", ["farina"], None), ("pasta", ["pasta frolla"], None), ("Ada Conti 2", ["Ada Conti"], None), ("conti", ["Dario Conti"], "Dario Conti"), ("conti", ["dario conti", "ugo neri"], "dario conti"), ("Ada Conti - Presidente", ["Ada Conti"], "Ada Conti"),
                            ("stanza 2", ["Stanza 2 (mare)"], "Stanza 2 (mare)"), ("Bar Pane e Vino", ["Bar Pane e Vino"], "Bar Pane e Vino"), ("Bar Sport", ["Bar Sport", "Bar Roma"], "Bar Sport")):
    ver((r := programmino.esegui(f"risultati = {{'a': trova({nome!r}, {elenco!r})}}", {})["risultati"]["a"]) == atteso, f"due nomi, o un altro: «{nome}» in {elenco}", r)
ver(programmino.esegui("r = {'Data': '5/12', 'Km': None, 'Litri': 12.5}\nrisultati = {'a': 'tanica' in str(r).lower(), 'b': str(r), 'c': f\"{['Ada', 'Ugo']}\"}", {})["risultati"] == {"a": False, "b": "Data: 5/12, Km: , Litri: 12.5", "c": "Ada, Ugo"}, "una riga intera fatta testo: «'tanica' in str(riga)»")
rotto = "risultati = {\n    'a': 1,\n}\nnote = [\n    'L'assegnazione e' unica: l'aiuola 3 (mezz'ombra) prende i cavoli perché l'insalata e' vietata.',\n    'Nelle altre aiuole va bene',\n]\n"
ver((r := programmino.esegui(rotto, {}))["risultati"] == {"a": 1} and "l'aiuola 3 (mezz'ombra)" in str(r["note"]), "l'apostrofo italiano in un elenco su piu' righe", r)
for a, b in (({"Ada": 3, "Ugo": 0}, {"Ada": 3, "Bea": 0}), (["vinto", "perso"], ["perso", "vinto"]), ("Ada", "Ada (in ferie)"), ("quota", "quota (da pagare)"), ("Ugo", "Ugo (malato)"), ("Ivo", "Ivo (rinuncia)")):
    ver(st_(a, b) == (False, False), f"non sono uguali: {a} e {b}", st_(a, b))
ver(st_({"Ada": 3, "Ugo": 0}, {"Ada": 3}) == (True, True), "«Ugo: 0» e Ugo che non c'e' si'", st_({"Ada": 3, "Ugo": 0}, {"Ada": 3}))
DQ = {"documenti": {"q.txt": "Ada Pace: interno 1, quota 40 euro\nUgo Neri: interno 2, quota 50 euro"}, "fogli": {}}
for a, b in (("Ha gia' pagato.", "Deve ancora pagare."), ("Turno: lunedì", "Turno: martedì"), ("Tavolo 1", "Tavolo 2"), ("Squadra 1", "Squadra 2"), ("Parte da pagare: 40 euro", "Parte da pagare: 60 euro")):
    ver(not G._stesso(f"Ada Pace: interno 1, quota 40 euro\n{a}", f"Ada Pace: interno 1, quota 40 euro\n{b}", G._righe_dei(DQ)), f"la riga scritta dal programma conta: «{a}» e «{b}»")
ver(G._stesso("Ada Pace: interno 1, quota 40 euro\nGrazie", "Gentile condomino\nAda Pace: interno 1, quota 40 euro", G._righe_dei(DQ)), "i saluti no")
CL = lambda *v: [{"Nome": n, "Assenze": a, "Esito": e} for n, a, e in v]  # noqa: E731
ver(G._per_colonne(r_(CL(("Ada", 1, "promossa"), ("Ugo", 9, "bocciato"))), r_(CL(("Ada", 1, "bocciata"), ("Ugo", 9, "promosso"))), DS, "t", False, False) is None, "promosso e bocciato al contrario: non e' un modo di dire")
ver(G._per_colonne(r_(CL(("Ada", 1, "deve pagare"), ("Ugo", 9, "a posto"))), r_(CL(("Ada", 1, "a posto"), ("Ugo", 9, "deve pagare"))), DS, "t", False, False) is None, "chi deve pagare e chi e' a posto")
for ch in ("chi è arrivato primo, secondo e terzo?", "in che ordine cantano?", "prepara l'ordine di partenza", "mettili per età", "chi parte prima e chi dopo?", "in quale sequenza entrano?", "fammi il giro delle consegne"):
    ver(ic(["Ada", "Ugo", "Bea"], ["Ugo", "Ada", "Bea"], "elenco: i nomi", ch) == "no" and ic(["Ada", "Ugo"], ["Ada", "Ugo"], "elenco: i nomi", ch) == ["Ada", "Ugo"], f"qui l'ordine conta: {ch}")
PA = lambda *r: [{"Nome": n, "Presenze": p} for n, p in r]  # noqa: E731
ver(ic(PA(("Ada", 9), ("Ugo", 7), ("Bea", 7)), PA(("Ada", 9), ("Bea", 7), ("Ugo", 7)), 'tabella con le colonne "Nome", "Presenze": la graduatoria', "fai la graduatoria: a pari presenze passa il più giovane") == "no", "a pari merito c'e' una regola: l'ordine deve essere lo stesso")
ver(ic(PA(("Ada", 9), ("Ugo", 7), ("Bea", 7)), PA(("Ada", 9), ("Bea", 7), ("Ugo", 7)), 'tabella con le colonne "Nome", "Presenze": la graduatoria', "fai la graduatoria") != "no", "senza regola chi e' a pari puo' stare prima o dopo")
ver(ic(45.5, 45.46, "numero: quanto paga ognuno, in euro") == "no" and ic(45.5, 45.46, "numero: la temperatura media") == 45.5, "in euro 45,50 non e' 45,46, anche se il nome non lo dice")
TU = lambda **v: {"risultati": {"turni": v}, "note": []}  # noqa: E731
TRE = [TU(lun=["Ada Pace", "Ugo Neri", "Bea Lodi di Monte"], mar=["Ivo Sala"]), TU(lun=["Ada Pace", "Ugo Neri", "Bea Lodi di Monte"], mar=["Lia Moro"]), TU(lun=["Ivo Sala", "Lia Moro", "Ugo Neri di Valle"], mar=["Lia Moro"])]
TRE[0]["risultati"]["turni"]["mer"] = TRE[2]["risultati"]["turni"]["mer"] = ["Zoe Riva"]
TRE[1]["risultati"]["turni"]["mer"] = ["Ada Pace"]
ver(G._uno_per_uno(TRE, "turni", DC, "un elenco per ogni giorno: i turni") is None, "i turni non si cuciono da programmi diversi")
# uno solo ce l'ha fatta, e gli altri si sono rotti: vale, e si dice
chiedi, viste_ = ai("risultati = {'ore': 27}\nassert documenti, 'x'", "risultati = {", "risultati = {", "risultati = {", "risultati = {", "risultati = {", "risultati = {", che="ore | numero | le ore in tutto")
stato = {}
detto_, _ch = asyncio.run(G.pronta(stato, "quante ore sono in tutto?", ORE2, "Oggi e' sabato 2 gennaio 2027.", chiedi))
ver("{{ore}} = 27" in detto_ and "un programma solo" in detto_ and "merita un'occhiata" in detto_ and "hanno trovato le stesse cose" not in detto_, "un programma solo: lo dice", detto_[:600])
chiedi, viste_ = ai(*(f"risultati = {{'ore': {k}}}\nassert documenti, 'x'" for k in (27, 31, 44, 50, 61, 70)), che="ore | numero | le ore in tutto")
stato = {}
detto_, _ch = asyncio.run(G.pronta(stato, "quante ore sono in tutto?", ORE2, "Oggi e' sabato 2 gennaio 2027.", chiedi))
ver("27" not in detto_ and not (stato.get("programma") or {}).get("risultati"), "se non vanno d'accordo, niente", detto_[:300])
# il documento dove abbiamo scritto noi non si riconta; se poi ci si aggiunge una riga si'
s_ = {"programma": {"volte": 1, "visti": G._impronta(ORE2), "risultati": {"ore": 36}, "usati": ["Documenti/rapporto.txt"]}}
ver(G.serve(s_, "quante ore in tutto?", {"D/ore.txt": ORE2["D/ore.txt"] + "\nRita: 50 ore il 9/12/2026"}), "i risultati erano andati in un altro documento: questo e' cambiato davvero")
s_ = {"programma": {"volte": 1, "visti": G._impronta(ORE2), "risultati": {"ore": 36}, "pezzi": {}}}
G.metti(s_, "pc_file_cambia", {"azione": "aggiungi", "file": "D/ore.txt", "testo": "Totale: {{ore}}"})
ver(s_["programma"]["usati"] == ["D/ore.txt"], "dove sono andati i risultati", s_["programma"])
G.metti(s_, "pc_file_cambia", {"azione": "aggiungi", "file": "D/ore.txt", "testo": "Rita: 50 ore"})
ver(G.serve(s_, "quante ore in tutto?", {"D/ore.txt": ORE2["D/ore.txt"] + "\nRita: 50 ore il 9/12/2026"}), "una riga nuova nello stesso documento: si riconta")
for frase in ("chi ha vinto la gara di domenica, dei corridori del foglio?", "quali voci superano i 20 euro?", "abbina ogni bambino a un adulto", "dimmi i primi tre"):
    ver(G.serve({}, frase, ORE2), f"parte: {frase}")
for frase in ("leggimi il primo paragrafo", "cancella l'ultimo paragrafo", "com'e' l'ultimo capitolo?"):
    ver(not G.serve({}, frase, ORE2), f"non parte: {frase}")
fine()
