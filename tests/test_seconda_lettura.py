"""Corregge il primo errore che trova, e degli altri non si accorge: un'altra lettura, regola per regola (2/1/2027)."""
import asyncio
import json
import time

from casa_finta import DOC, RIGA, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import seconda_lettura as L

PAGINA = ('<form id="modulo"><input id="base"><input id="altezza"><button>Calcola</button></form>\n<p id="totale"></p>\n<ul>\n<li>Il vetro costa 60 centesimi al decimetro quadrato.</li>\n<li>Da 3 cornici uguali in su c\'è il 10% di sconto su tutto.</li>\n'
          '<li>La spedizione costa 7,50 euro. È gratis se le cornici, tolto lo sconto, arrivano a 120 euro.</li>\n<li>Le misure possono avere la virgola, per esempio 30,5.</li>\n</ul>\n<script src="preventivo.js"></script>\n')
JS = ('function numero(id) {\n  return parseFloat(document.getElementById(id).value);\n}\n\nfunction preventivo(base, altezza, vetro, quante) {\n  let prezzo = (2 * (base + altezza)) / 100 * 9 * quante;\n  if (vetro) {\n    prezzo += ((base * altezza) / 100) * 0.6;\n  }\n'
      '  let spedizione = prezzo >= 120 ? 0 : 7.5;\n  if (quante > 3) {\n    prezzo = prezzo * 0.9;\n  }\n  return prezzo + spedizione;\n}\n')
CHIEDE = "Nel mio sito c'è il modulo che fa il preventivo delle cornici, ma i conti non tornano: per due cornici 40 per 30 col vetro mi dà 29,90 e a me viene 47,10. Il conto giusto è quello spiegato nella pagina. Guarda che torni sempre, e correggilo."
VETRO = ("modifica_file", {"percorso": "preventivo.js", "vecchio": "* 0.6;", "nuovo": "* 0.6 * quante;"})
DETTO = "Ho corretto il vetro, adesso con due cornici viene 47,10. Vuoi che provi qualche altra misura per confermare che tornino tutte?"


def prova(regola, caso, esce, doveva, riga, giusto=False):
    return {"regola": regola, "caso": caso, "esce": esce, "doveva": doveva, "riga": riga, "giusto": giusto}


SCONTO = prova("Da 3 cornici uguali in su c'è il 10% di sconto su tutto.", "3 cornici", "nessuno sconto", "10% di sconto", "if (quante > 3) {")
VIRGOLA = prova("Le misure possono avere la virgola, per esempio 30,5.", "30,5", "30", "30.5", "return parseFloat(document.getElementById(id).value);")
DENTRO = lambda *p: "Ecco.\n" + json.dumps({"prove": list(p)}, ensure_ascii=False)  # noqa: E731


def stato(passi, chiesto=CHIEDE, **altro):
    """Uno stato di Jack Code con quei passi gia' fatti."""
    m = [{"role": "user", "content": chiesto}]
    for n, (nome, a, esito) in enumerate(passi):
        m += [{"role": "assistant", "content": "", "tool_calls": [{"id": f"c{n}", "type": "function", "function": {"name": nome, "arguments": json.dumps(a)}}]}, {"role": "tool", "tool_call_id": f"c{n}", "content": esito}]
    return {"messages": m, "nomi_attivi": {"leggi_file", "scrivi_file", "modifica_file"}, "luogo_pc": {"pc": "a", "cartella": "C:/x"}, "pc_utente": [{"id": "a", "acceso": True}], "richiesta": chiesto, "richiesta_intera": chiesto, "chiesto": chiesto, **altro}


def letto(nome, testo):
    return "leggi_file", {"percorso": nome}, f"{nome} ({len(testo.splitlines())} righe; i numeri a sinistra NON fanno parte del file):\n" + "\n".join(f"{n:5}| {r}" for n, r in enumerate(testo.split("\n"), 1))


LETTI = [letto("preventivo.html", PAGINA), letto("preventivo.js", JS)]
FATTO = (*VETRO, "Modificato preventivo.js (ora 17 righe, 1 sostituzioni).")
s = stato([*LETTI, FATTO], programmi_com_erano={"preventivo.js": JS})

# ---------------------------------------------------------------- quando si rilegge
ver(L.serve(s, DETTO), "ha cambiato il codice: si rilegge, anche se finisce con una domanda")
ver(not L.serve(stato(LETTI), DETTO), "ha solo letto, e chiede: no")
ver(not L.serve({**s, "modo": "piano"}, DETTO) and not L.serve({**s, "detto_no": True}, DETTO), "in Pianificazione, o dopo un no: no")
ver(not L.serve({**s, "luogo_pc": None}, DETTO) and not L.serve(s, ""), "fuori da Jack Code, o senza risposta: no")
for nome, file, prima, dopo, atteso in (("solo lo stile", "stile.css", "a { color: red; }", "a { color: blue; }", False), ("un testo", "LEGGIMI.txt", "ciao", "buongiorno", False), ("la scritta di una pagina", "chi.html", "<h1>Ciao</h1>", "<h1>Salve</h1>", False),
                                        ("un modulo in una pagina", "chi.html", "<h1>Ciao</h1>", "<h1>Ciao</h1><form><input></form>", True), ("un programma", "conta.py", "print(1)", "print(2)", True)):
    x = stato([letto(file, prima), ("modifica_file", {"percorso": file, "vecchio": prima, "nuovo": dopo}, f"Modificato {file}.")], "Cambialo per favore")
    ver(L.serve(x, "Fatto, l'ho cambiato.") is atteso, f"cambia {nome}", L._cambiati(x))
PERCHE = "La differenza sono le vendite della sala: il programma le ignora perché cerca solo banco e tavoli, quindi se ne perdono tre righe."
for chiesto, atteso in (("Il resoconto mi dà 4601,20 ma ne vengono 6827,70. Mi spieghi da dove viene la differenza?", True), ("Perché non salva le note?", True), ("Trovami l'errore in questo programma", True), ("Che cosa non va in conta.py?", True),
                        ("Che cosa fa questo programma?", False), ("Come lo lancio?", False), ("Traducimi il LEGGIMI in inglese", False)):
    ver(L.serve(stato([letto("conta.py", "print(1)")], chiesto), PERCHE) is atteso, f"solo spiegato: «{chiesto[:60]}»")
# «perché» che non chiede niente, e domande che non capiva (un revisore, 2/1/2027)
for chiesto, atteso in (("Spiegami che cosa fa questo programma, perché domani lo devo presentare a scuola", False), ("Quali librerie usa? Te lo chiedo perché devo installarle", False), ("Dove sbaglia?", True), ("C'è qualche errore?", True), ("Il totale è sbagliato, me lo spieghi?", True),
                        ("Controlla se le regole ci sono tutte", True), ("Vorrei capire perché esce 12", True), ("Il totale esce 12, perché?", True), ("perché non salva", True), ("Dimmi perché si ferma alla terza riga", True)):
    ver(L.serve(stato([letto("conta.py", "print(1)")], chiesto), PERCHE) is atteso, f"solo spiegato: «{chiesto[:60]}»")
for nome_, prima_, dopo_, atteso in (("a.py", "# uno\nprint(1)", "# due\n\nprint(1)", False), ("a.py", "# uno\nprint(1)", "# uno\nprint(2)", True), ("a.js", "// uno\nlet a = 1;", "/* altro\n detto */\nlet a = 1;", False)):
    x = stato([letto(nome_, prima_), ("modifica_file", {"percorso": nome_, "vecchio": prima_, "nuovo": dopo_}, f"Modificato {nome_}.")], "Cambialo per favore", programmi_com_erano={nome_: prima_})
    ver(L.serve(x, "Fatto, l'ho cambiato.") is atteso, f"cambia {'il codice' if atteso else 'solo un commento'}: {nome_}", L._cambiati(x))
ver(len(L._le_prove('{"prove": [{"regola": "a", "riga": "uno\n due", "giusto": false}]}')) == 1 and len(L._le_prove('Ecco: [{"regola": "a", "giusto": false}, {"regola": "b", "giusto": true}]')) == 2, "un a capo vero dentro, e l'elenco senza «prove»")
ver(not L.serve(stato([letto("note.txt", "ciao")], "Perché non torna?"), PERCHE), "nessun codice letto: no")

# ---------------------------------------------------------------- che cosa si chiede
d = L.domanda(s, DETTO)[1]["content"]
ver("* 0.6 * quante;" in d and "+    prezzo" in d and "-    prezzo" in d and "10% di sconto su tutto" in d and DETTO[:40] in d, "la richiesta, i file di adesso, che cosa ha cambiato e la risposta", d[:300])
ver("segretissimo" not in L.domanda(stato([*LETTI, letto(".env", "CHIAVE=segretissimo"), FATTO]), DETTO)[1]["content"], "il file delle chiavi non ci va mai")
ver(len(L.domanda(stato([*LETTI, letto("lungo.js", "let a = 1;\n" * 30_000), FATTO]), DETTO)[1]["content"]) < 60_000, "un file enorme si accorcia")

# ---------------------------------------------------------------- a che cosa si crede
ver([x["file"] for x in L.vere(DENTRO(SCONTO, VIRGOLA), s)] == ["preventivo.js", "preventivo.js"], "due errori veri")
for nome, p in (("la riga non c'e' nel codice", {**SCONTO, "riga": "if (quante >= 4) {"}), ("la regola non l'ha scritta nessuno", {**SCONTO, "regola": "Per ogni ordine serve il codice fiscale del cliente"}), ("esce quello che doveva", {**SCONTO, "esce": "10% di sconto."}),
                ("dice che va bene", {**SCONTO, "giusto": True}), ("e' solo un consiglio", {**SCONTO, "doveva": "sarebbe meglio una costante"}), ("senza la riga", {**SCONTO, "riga": ""}), ("senza il caso giusto", {**SCONTO, "doveva": ""})):
    ver(L.vere(DENTRO(p), s) == [], f"non ci crede: {nome}")
for nome, t in (("vuota", ""), ("a parole", "Va tutto bene."), ("rotta", '{"prove": [{"regola"'), ("un'altra forma", '{"prove": "nessuna"}'), ("un elenco di stringhe", '{"prove": ["a", 3, null]}'), ("niente", None)):
    ver(L.vere(t, s) == [], f"una risposta {nome} non fa niente")
ver(len(L.vere(DENTRO(SCONTO, SCONTO, SCONTO), s)) == 1, "la stessa detta tre volte è una")
ver(len(L.vere("<think>{\"prove\": 1}</think>" + DENTRO(SCONTO), s)) == 1, "quello che ha pensato non conta")


# ---------------------------------------------------------------- tutto il giro
def sempre(*risposte):
    viste = []

    async def chiedi(m):
        viste.append(m)
        r = risposte[min(len(viste), len(risposte)) - 1]
        if isinstance(r, Exception):
            raise r
        return r
    return chiedi, viste


x, (chiedi, viste) = stato([*LETTI, FATTO], programmi_com_erano={"preventivo.js": JS}), sempre(DENTRO(SCONTO), DENTRO(SCONTO, VIRGOLA), DENTRO())
n = asyncio.run(L.guarda(x, DETTO, chiedi))
ver("10% di sconto" in n and "if (quante > 3) {" in n and "modifica_file" in n and "Non chiedere all'utente se devi provare altro" in n, "la nota dice la regola, il caso e la riga", n)
ver(L.serve(x, "L'ho già provato e il conto torna.") and "rifai questi conti uno per uno" in (n := asyncio.run(L.guarda(x, "L'ho già provato e il conto torna.", chiedi))) and "if (quante > 3) {" in n and "nessuno strumento ha provato niente" in n and len(viste) == 1,
    "dopo la nota non ha cambiato niente, e dice d'averlo provato: una volta gli fa rifare i conti, senza un'altra domanda all'AI", n)
ver(not L.serve(x, DETTO) and asyncio.run(L.guarda(x, DETTO, chiedi)) == "" and len(viste) == 1, "poi basta")
x["messages"] += stato([("modifica_file", {"percorso": "preventivo.js", "vecchio": "quante > 3", "nuovo": "quante >= 3"}, "Modificato preventivo.js.")])["messages"][1:]
x["messages"][-1]["tool_call_id"] = x["messages"][-2]["tool_calls"][0]["id"] = "altra"
n = asyncio.run(L.guarda(x, "Ho corretto anche lo sconto.", chiedi))
ver("virgola" in n and "sconto" not in n.split("Rifai")[0] and len(viste) == 2, "corretto il primo, trova quello che resta, e non ripete quello di prima", n)
ver(asyncio.run(L.guarda(stato([*LETTI, FATTO]), DETTO, sempre(RuntimeError("piena"))[0])) == "", "l'AI che non risponde non ferma niente")
va = stato([*LETTI, FATTO])
ver(asyncio.run(L.guarda(va, DETTO, sempre(DENTRO())[0])) == "" and not L.serve({**va, "messages": x["messages"]}, DETTO), "va tutto bene: non si rilegge piu'")
sola = stato([letto("lettura.py", "def importo(testo):\n    return float(testo.replace(',', '.'))\n"), letto("dicembre.csv", "giorno;reparto;euro\n12/12;sala;1.180,00\n")], "Mi dà 4601,20 e ne vengono 6827,70. Non cambiare niente: mi spieghi da dove viene la differenza?")
n = asyncio.run(L.guarda(sola, PERCHE, sempre(DENTRO(prova("12/12;sala;1.180,00", "l'importo 1.180,00", "errore, quindi zero", "1180", "return float(testo.replace(',', '.'))")))[0]))
ver("la spiegazione che stavi per dare è sbagliata" in n and "I file non cambiarli" in n and "correggilo adesso" not in n, "una spiegazione si corregge senza toccare i file", n)

# ---------------------------------------------------------------- dentro a Jack
pulita()
qui = DOC / "sito delle cornici"
qui.mkdir(parents=True, exist_ok=True)
(qui / "preventivo.html").write_text(PAGINA, "utf-8")
(qui / "preventivo.js").write_text(JS, "utf-8")
chieste = []


def legge(messages, *a, **k):
    if "Controlli il lavoro di un programmatore prima" not in str(messages[0]["content"]):
        return ""
    chieste.append(messages)
    return DENTRO(SCONTO) if len(chieste) == 1 else DENTRO()


RIGA[0] = legge
try:
    r, volte = jack(CHIEDE, [("leggi_file", {"percorso": "preventivo.html"}), ("leggi_file", {"percorso": "preventivo.js"})], [VETRO], DETTO,
                    [("modifica_file", {"percorso": "preventivo.js", "vecchio": "quante > 3", "nuovo": "quante >= 3"})], "Ho corretto due cose: il vetro contato una volta sola, e lo sconto che partiva da 4 cornici invece che da 3.", cartella=str(qui))
finally:
    RIGA[0] = None
ver("quante >= 3" in (qui / "preventivo.js").read_text("utf-8") and "due cose" in r["reply"] and "Vuoi che provi" not in r["reply"] and len(chieste) == 2, "Jack corregge anche il secondo errore prima di rispondere", (r["reply"], len(chieste)))

# ---- «Sì, correggilo tu»: in questa richiesta ha riletto solo lo script. Le regole stanno nella pagina, i prezzi in un altro file (2/1/2027, AI vera)
def sito(file):
    """Un progetto finto: (elenca, leggi, che cosa e' stato letto)."""
    letti = []

    async def elenca(dove):
        qui_ = {p[len(dove):].lstrip("/") for p in file if p.startswith(f"{dove}/" if dove else "")}
        return f"Cartella {dove or '.'}:\n" + "\n".join(sorted({f"{x.split('/')[0]}/" if "/" in x else f"{x}  1 KB" for x in qui_}))

    async def leggi(quale):
        letti.append(quale)
        return file.get(quale, "")
    return elenca, leggi, letti


def vicini(cambiato, file, passi=None):
    st = stato(passi or [letto(cambiato, file[cambiato])], "Sì, correggilo tu.")
    e, l_, letti = sito(file)
    asyncio.run(L.leggi_i_vicini(st, cambiato, e, l_))
    asyncio.run(L.leggi_i_vicini(st, cambiato, e, l_))
    return sorted(st.get("file_vicini") or {}), letti, st


PREZZI = "const SCONTO_DA = 3;\nconst SPEDIZIONE = 7.5;\n"
DUE = PAGINA.replace('<script src="p', '<script src="prezzi.js"></script>\n<script src="https://fuori.it/a.js"></script>\n<script src="p')
SITO = {"index.html": "<h1>Ciao</h1>", "preventivo.html": DUE, "preventivo.js": JS, "prezzi.js": PREZZI, "foto/a.jpg": "x"}
nomi, letti, st = vicini("preventivo.js", SITO)
ver(nomi == ["preventivo.html", "prezzi.js"] and "index.html" not in nomi and len(letti) == len(set(letti)), "lo script cambiato: la pagina che lo usa e i prezzi, ognuno letto una volta", (nomi, letti))
ver("10% di sconto" in str(L.domanda(st, DETTO)) and "SCONTO_DA = 3" in str(L.domanda(st, DETTO)), "l'altra lettura li riceve")
ver(vicini("js/preventivo.js", {"preventivo.html": DUE.replace('src="p', 'src="js/p'), "js/preventivo.js": JS, "js/prezzi.js": PREZZI, "altra.html": "<script src='js/altro.js'></script>"})[0] == ["js/prezzi.js", "preventivo.html"], "gli script in una cartella, la pagina sopra")
ver(vicini("preventivo.html", SITO)[0] == ["preventivo.js", "prezzi.js"], "cambiata la pagina: i suoi script")
ver(vicini("cassa.py", {"cassa.py": "import csv\nfrom prezzi import LISTINO\nimport conti\n", "prezzi.py": "LISTINO = 1", "conti.py": "x = 2", "altro.py": "y", "LEGGIMI.txt": "Oltre 10 pezzi c'è lo sconto.", ".env": "CHIAVE=1"})[0] == ["LEGGIMI.txt", "conti.py", "prezzi.py"], "un programma: i moduli accanto e il LEGGIMI, mai le chiavi")
ver(vicini("note.txt", {"note.txt": "ciao", "LEGGIMI.txt": "x"})[0] == [] and vicini("a.js", {"a.js": "let a;"})[0] == [], "un testo, o uno script senza pagina: niente")
st = stato([letto("preventivo.html", DUE), letto("preventivo.js", JS)], CHIEDE); e_, l_, letti = sito(SITO)
asyncio.run(L.leggi_i_vicini(st, "preventivo.js", e_, l_))
ver(sorted(st["file_vicini"]) == ["prezzi.js"] and "preventivo.html" not in letti, "quello che ha gia' letto non si rilegge", letti)
# dentro a Jack
pulita(); qui.mkdir(parents=True, exist_ok=True); chieste.clear()
(qui / "preventivo.html").write_text(DUE, "utf-8"); (qui / "preventivo.js").write_text(JS, "utf-8"); (qui / "prezzi.js").write_text(PREZZI, "utf-8")
RIGA[0] = legge
try:
    r, volte = jack("Correggi il vetro in preventivo.js.", [("leggi_file", {"percorso": "preventivo.js"})], [VETRO], DETTO, [("modifica_file", {"percorso": "preventivo.js", "vecchio": "quante > 3", "nuovo": "quante >= 3"})], "Ho corretto il vetro e lo sconto.", cartella=str(qui))
finally:
    RIGA[0] = None
ver(chieste and "10% di sconto" in str(chieste[0]) and "SPEDIZIONE = 7.5" in str(chieste[0]) and "quante >= 3" in (qui / "preventivo.js").read_text("utf-8"), "in Jack: l'altra lettura ha la pagina e i prezzi, anche se l'AI ha letto solo lo script", str(chieste[:1])[:600])

# ---- il quarto revisore di questo pezzo (2/1/2027): cartelle piu' comuni, chiavi, file cancellati, testi enormi
SU = '<script src="%s"></script>'
for che, cambiato, file, attesi in (
        ("src con la barra davanti", "js/p.js", {"index.html": SU % "/js/p.js" + SU % "/js/prezzi.js", "js/p.js": JS, "js/prezzi.js": PREZZI}, ["index.html", "js/prezzi.js"]),
        ("due cartelle sotto", "assets/js/p.js", {"index.html": SU % "assets/js/p.js", "assets/js/p.js": JS}, ["index.html"]),
        ("la pagina in pagine/", "js/p.js", {"pagine/conto.html": SU % "../js/p.js" + SU % "../js/prezzi.js", "js/p.js": JS, "js/prezzi.js": PREZZI}, ["js/prezzi.js", "pagine/conto.html"]),
        ("il sito in sito/", "sito/js/p.js", {"sito/index.html": SU % "/js/p.js" + SU % "/js/prezzi.js", "sito/js/p.js": JS, "sito/js/prezzi.js": PREZZI, "LEGGIMI.txt": "Da 3 in su."}, ["LEGGIMI.txt", "sito/index.html", "sito/js/prezzi.js"]),
        ("gli spazi nel nome", "mio conto.js", {"a.html": SU % "mio%20conto.js" + SU % "i prezzi.js", "mio conto.js": JS, "i prezzi.js": PREZZI}, ["a.html", "i prezzi.js"]),
        ("import di javascript", "js/p.js", {"js/p.js": "import { A } from './prezzi.js';\nconst b = require('./conti');", "js/prezzi.js": PREZZI, "js/conti.js": "x", "js/altro.js": "y"}, ["js/conti.js", "js/prezzi.js"]),
        ("i moduli di Python", "cassa.py", {"cassa.py": "import csv, conti as c, sconti\nfrom negozio.prezzi import A\nfrom negozio import iva, B\nfrom . import date\n", "conti.py": "1", "sconti.py": "2", "date.py": "3", "negozio/prezzi.py": "4", "negozio/iva.py": "5", "negozio/altro.py": "6"},
         ["conti.py", "date.py", "negozio/iva.py", "negozio/prezzi.py", "sconti.py"]),
        ("le chiavi no, nemmeno coi nomi italiani", "cassa.py", {"cassa.py": "import credenziali, chiavi, password, segreti, token_bot, api_key, conti", "conti.py": "1", **{f"{x}.py": "K = 'finta'" for x in ("credenziali", "chiavi", "password", "segreti", "token_bot", "api_key")}}, ["conti.py"])):
    nomi, letti, st = vicini(cambiato, file)
    ver(nomi == sorted(attesi), f"i vicini: {che}", nomi)
ver(not any(x in str(letti) for x in ("credenziali", "chiavi", "password", "segreti", "token", "api_key")) and "finta" not in str(L.domanda(st, DETTO)), "non le legge nemmeno", letti)
e_, l_, letti = sito(SITO); volte_ = []
async def prima_niente(dove):
    volte_.append(dove)
    return await e_(dove) if len(volte_) > 1 else ""
st = stato([letto("preventivo.js", JS)], "Sì, correggilo tu.")
for _n in range(2):
    asyncio.run(L.leggi_i_vicini(st, "preventivo.js", prima_niente, l_))
ver(sorted(st["file_vicini"]) == ["preventivo.html", "prezzi.js"], "l'elenco non e' riuscito una volta: alla modifica dopo si riprova")
SOLO = ("modifica_file", {"percorso": "preventivo.js", "vecchio": "quante > 3", "nuovo": "quante >= 3"}, "Modificato preventivo.js.")
x = stato([SOLO], "Sì, correggilo tu", programmi_com_erano={"preventivo.js": JS})
ver("parseFloat(document" in L._file(x)["preventivo.js"] and "quante >= 3" in L._file(x)["preventivo.js"] and L.serve(x, DETTO), "ha cambiato senza rileggere: l'altra lettura ha tutto il file")
x = stato([("modifica_file", {"percorso": "prezzi.js", "vecchio": "= 3", "nuovo": "= 4"}, "Modificato prezzi.js.")], file_vicini={"prezzi.js": PREZZI})
ver(L._file(x)["prezzi.js"] == PREZZI.replace("= 3", "= 4"), "anche se era un vicino")
CREA = ("scrivi_file", {"percorso": "prova.py", "contenuto": "print(1)"}, "Scritto prova.py.")
ver(L._cambiati(stato([CREA])) == ["prova.py"] and not L._cambiati(stato([CREA, ("elimina_file", {"percorso": "prova.py"}, "Eliminato prova.py.")])), "scritto e poi cancellato: non c'e' piu' niente da rileggere")
ver(not L._cambiati(stato([LETTI[1], FATTO, ("ripristina_file", {"percorso": "preventivo.js"}, "Rimesso com'era.")], programmi_com_erano={"preventivo.js": JS})), "rimesso com'era: niente")
ver(not L.serve({**stato([CREA]), "luogo_pc": None, "progetto_codice": "x", "nomi_attivi": {"scrivi_file_progetto"}}, DETTO), "un progetto online: non si sanno i file, non si aspetta per niente")
# dopo la nota ha fatto qualcosa: non gli si dice «non hai cambiato niente»
for che, passo in (("corregge le regole in un altro file", ("modifica_file", {"percorso": "regole.json", "vecchio": "3", "nuovo": "4"}, "Modificato regole.json.")), ("lancia il conto e vede che torna", ("esegui_comando", {"comando": "node prova.js"}, "Codice di uscita 0 (0.1 s).\n27"))):
    x, (chiedi, viste) = stato([*LETTI, FATTO], programmi_com_erano={"preventivo.js": JS}), sempre(DENTRO(SCONTO))
    asyncio.run(L.guarda(x, DETTO, chiedi))
    dopo_ = stato([passo])["messages"][1:]
    dopo_[0]["tool_calls"][0]["id"] = dopo_[1]["tool_call_id"] = "dopo"
    x["messages"] += dopo_
    ver(not L.serve(x, "Ho rifatto il conto: torna."), f"dopo la nota {che}: basta cosi'")
for p_, prima_, dopo_, atteso in (("a.py", 'T = """\n# Prezzi 2026\n"""', 'T = """\n# Prezzi 2027\n"""', False), ("a.js", "let t = `\n// sconto 10%\n`;", "let t = `\n// sconto 20%\n`;", False), ("a.sh", "#!/bin/sh\nls", "#!/bin/bash\nls", False),
                                  ("a.html", "<!-- uno -->\n<p>a</p>", "<!-- due\n tre -->\n<p>a</p>", True), ("a.js", "let a = 1; /* uno */ let b = 2;", "let a = 1; /* uno */ let b = 3;", False), ("a.py", "x = 1  # uno", "x = 1  # due", True)):
    ver(L._solo_commenti(p_, prima_, dopo_) is atteso, f"solo un commento: {prima_[:30]!r}")
for brutto in ("<!--" * 75_000, "\n/*" * 100_000, "/* a\n" * 60_000, "`\n//" * 70_000):
    da_ = time.perf_counter()
    L._solo_commenti("a.js", brutto, brutto + "x")
    ver(time.perf_counter() - da_ < 1.5, f"testo enorme di {brutto[:4]!r}", time.perf_counter() - da_)
for chiesto, atteso in (("Com'è possibile che esca 12?", True), ("Da cosa dipende il totale sbagliato", True), ("A cosa è dovuta la differenza", True), ("Qual è la causa", True), ("Cosa c'è di sbagliato", True), ("Cosa non funziona qui", True), ("Che errore c'è?", True), ("Come si spiega questo numero", True),
                        ("Spiegami il motivo", True), ("Per quale ragione si ferma", True), ("Mi sai dire perché si ferma", True), ("Dimmi il perché", True), ("Che cosa fa conta.py?", False), ("Scrivimi un programma che conta le parole", False), ("Come si lancia?", False)):
    ver(L._chiede_perche(chiesto) is atteso, f"chiede perché: «{chiesto}»")

if __name__ == "__main__":
    fine()
