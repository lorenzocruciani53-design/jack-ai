"""Un programma Python appena cambiato deve poter ancora partire (app/programma_intero.py, 31/12/2026). Il caso vero: il programma del noleggio, dove col pezzo sostituito spariva «stima». Le regole, e
richieste intere su una cartella vera con un'AI finta. Niente AI vere, niente rete."""
import subprocess
import sys

from casa_finta import BASE, fine, jack, ver

from app import programma_intero as P

# ---- che cosa non va in un programma
BUONI = ["print('ciao')", "import os\nprint(os.sep)", "from a import b as c\nc()", "def f(x, *y, z=1, **k):\n    return x, y, z, k\nf(1)", "for i, (a, b) in enumerate([]):\n    print(i, a, b)",
         "try:\n    pass\nexcept ValueError as e:\n    print(e)", "class A:\n    x = 1\n    def g(self):\n        return self.x, __class__\nA()", "print([q for q in range(3)], {k: v for k, v in {}.items()}, (lambda w: w)(1))",
         "with open('a') as f, open('b') as g:\n    f.read(), g.read()", "def f():\n    global n\n    n = 1\nf()\nprint(n)", "if (m := 3) > 2:\n    print(m)", "print(__file__, __name__)", "from tkinter import *\nTk()", "exec('a = 1')\nprint(a)",
         "try:\n    unicode\nexcept NameError:\n    unicode = str\nprint(unicode)", "match [1]:\n    case [a, *b]:\n        print(a, b)\n    case {'k': v, **r}:\n        print(v, r)", "x: int = 1\nprint(x)", "import a.b.c\na.b.c.f()",
         "def f():\n    return dopo()\ndef dopo():\n    return 1\nf()", "@staticmethod\ndef f():\n    pass", "", "# solo un commento"]
for t in BUONI:
    ver(P.rotto(t) == "", f"parte: {t[:60]!r}", P.rotto(t))
for t, nome in (("print(totale)", "totale"), ("import os\nx = json.loads('1')", "json"), ("def a():\n    return b()\na()", "b"), ("COMANDI = {'x': stima}", "stima"), ("class A(Base):\n    pass", "Base"), ("def f(x: List):\n    pass", "List")):
    ver(f"«{nome}»" in P.rotto(t), f"non parte: {t[:60]!r}", P.rotto(t))
ver("riga 2" in P.rotto("a = 1\ndef f(:\n    pass"), "la riga scritta male si dice", P.rotto("a = 1\ndef f(:\n    pass"))
ver("riga 2" in P.rotto("def f():\nreturn 1"), "e il rientro sbagliato", P.rotto("def f():\nreturn 1"))

# ---- il file com'e', da come lo si legge
T = "a.py (3 righe; i numeri a sinistra NON fanno parte del file):\n    1| def f():\n    2|     return 1\n    3| "
ver(P.senza_numeri(T) == "def f():\n    return 1\n", "si tolgono solo i numeri", P.senza_numeri(T))
for t in ("", "Errore: non c'e'", T.replace("file):", "file), righe 1-3:"), T + "\n… (troppo lungo: leggi il resto indicando le righe da/a)", "a.py\n    1| x"):
    ver(P.senza_numeri(t) is None, f"non c'e' tutto, e non si dice niente: {t[-40:]!r}")

# ---- quello che e' sparito
VECCHIO = 'def stima(tipo):\n    print(PREZZI[tipo])\n\n\nPREZZI = {\n    "sci": 1,\n}\n\n\n@cache\ndef altra():\n    return 1\n\n\nCOMANDI = {"stima": stima}'
ver(list(P._blocchi(VECCHIO)) == ["stima", "PREZZI", "altra", "COMANDI"] and P._blocchi(VECCHIO)["altra"].startswith("@cache") and P._blocchi(VECCHIO)["PREZZI"].endswith("}"), "i pezzi interi", P._blocchi(VECCHIO))
ver(P._blocchi("    return 1\n\n\ndef intera():\n    pass\n\n\ndef a_meta(") == {"intera": "def intera():\n    pass"}, "un pezzo tagliato a meta' non si rimette", P._blocchi("    return 1\n\n\ndef intera():\n    pass\n\n\ndef a_meta("))
ver(P.perse(VECCHIO, "", "def nuova():\n    return altra()") == {"altra": "@cache\ndef altra():\n    return 1"}, "solo quello che serve ancora")
ver(P.perse("def a():\n    pass", "def b():\n    pass", "def b():\n    pass\nb()") == {}, "cambiato nome dappertutto: non manca niente")

# ---- il caso vero, per intero
NOLEGGIO = '''import sys

PREZZI = {"sci": 22, "casco": 5}


def elenco():
    print("elenco:", ", ".join(PREZZI))


def stima(tipo, giorni):
    print(f"{giorni} giorni di {tipo}: {PREZZI[tipo] * int(giorni):.2f} euro")


COMANDI = {"elenco": elenco, "stima": stima}

if __name__ == "__main__":
    COMANDI[sys.argv[1]](*sys.argv[2:])
'''
FINALE = 'def stima(tipo, giorni):\n    print(f"{giorni} giorni di {tipo}: {PREZZI[tipo] * int(giorni):.2f} euro")\n\n\nCOMANDI = {"elenco": elenco, "stima": stima}'
RIENTRO = 'def rientro(codice, giorno):\n    print("rientrato", codice, giorno)\n\n\nCOMANDI = {"elenco": elenco, "stima": stima, "rientro": rientro}'
CHI = "Nel programma del noleggio sci mi manca la parte di quando la roba torna indietro: python noleggio.py rientro, il codice e la data."
n = [0]


def prova(testo, *mosse, prima=NOLEGGIO, nome="noleggio.py"):
    n[0] += 1
    qui = BASE / f"programma{n[0]}"
    qui.mkdir()
    (qui / nome).write_text(prima, encoding="utf-8")
    r, volte = jack(testo, [("leggi_file", {"percorso": nome})], *mosse, cartella=str(qui))
    detto = [str(m.get("content")) for v in volte for m in v if m.get("role") == "tool" or m.get("role") == "user" and m.get("content") != testo]
    return str(r.get("testo") or r.get("reply") or r), detto, qui / nome


def lancia(f, *cosa):
    p = subprocess.run([sys.executable, str(f), *cosa], capture_output=True, text=True, timeout=30)
    return p.stdout.strip() or p.stderr.strip()[-200:]


_t, detto, f = prova(CHI, [("modifica_file", {"percorso": "noleggio.py", "vecchio": FINALE, "nuovo": RIENTRO})], "Ho aggiunto il rientro al programma.")
ver(lancia(f, "stima", "sci", "3") == "3 giorni di sci: 66.00 euro" and lancia(f, "rientro", "SC01", "02/01/2027") == "rientrato SC01 02/01/2027" and lancia(f, "elenco") == "elenco: sci, casco", "la funzione sparita torna, e tutto parte",
    (lancia(f, "stima", "sci", "3"), f.read_text("utf-8")))
ver(any("«stima»" in d and "rimessa io" in d for d in detto) and not any("non parte" in d for d in detto), "e lo sa anche l'AI", [d[-300:] for d in detto[-3:]])
ver(f.read_text("utf-8").count("def stima") == 1, "una volta sola")

# quello che da solo non si puo' rimettere: l'AI lo sa subito, e non chiude finche' e' rotto
ROTTO = [("modifica_file", {"percorso": "noleggio.py", "vecchio": "PREZZI = {\"sci\": 22, \"casco\": 5}", "nuovo": "PREZZI = listino.prezzi()"})]
_t, detto, f = prova(CHI, ROTTO, "Ho aggiunto il rientro.", [("modifica_file", {"percorso": "noleggio.py", "vecchio": "import sys\n", "nuovo": "import sys\nPREZZI = {\"sci\": 22}\n"}),
                     ("modifica_file", {"percorso": "noleggio.py", "vecchio": "PREZZI = listino.prezzi()\n", "nuovo": ""})], "Adesso funziona.")
ver(any("ATTENZIONE" in d and "«listino»" in d for d in detto) and any("Il lavoro non e' finito" in d and "listino" in d for d in detto), "si dice nell'esito e prima di chiudere", [d[-300:] for d in detto[-6:]])
ver(lancia(f, "elenco") == "elenco: sci", "e alla fine il programma parte", lancia(f, "elenco"))
_t, detto, f = prova("scrivi conto.py che stampa 3", [("scrivi_file", {"percorso": "conto.py", "contenuto": "print(3"})], [("scrivi_file", {"percorso": "conto.py", "contenuto": "print(3)\n"})], "Ecco conto.py.")
ver(any("ATTENZIONE" in d and "riga 1" in d for d in detto) and not any("Il lavoro non e' finito: «conto" in d for d in detto), "anche un programma nuovo scritto male; corretto, non se ne parla piu'", [d[-200:] for d in detto[-4:]])
# ---- dal controllo del codice (31/12/2026)
for t in ('from __future__ import annotations\ndef f(x: List[int]) -> Optional[str]:\n    return "ok"', 'import sys\nif sys.version_info[0] >= 3:\n    testo = str\nelse:\n    testo = unicode', 'import gettext\ngettext.install("x")\nprint(_("ok"))',
          'def f():\n    x: Decimal = 1\n    return x', 'try:\n    leggi = raw_input\nexcept Exception:\n    leggi = input', '\ufeffprint("ok")'):
    ver(P.rotto(t) == "", f"parte davvero: {t[:50]!r}", P.rotto(t))
ver("«unicode»" in P.rotto("x = unicode") and "__future__" in P.rotto("x = 1\nfrom __future__ import annotations") and P.rotto("print(a)\nprint(b)", "print(a)") .count("«") == 1, "quello che mancava gia' non l'ha rotto lui", P.rotto("print(a)\nprint(b)", "print(a)"))
CARTELLA = 'import os\nimport json\n\nCARTELLA = os.getcwd()\n\n\ndef salva(x):\n    print(json.dumps(x))\n\n\ndef carica():\n    print(bool(CARTELLA))\n\n\ncarica()\n'
_t, detto, f = prova("Fai che salva scriva con i rientri", [("modifica_file", {"percorso": "noleggio.py", "vecchio": CARTELLA.partition("\n\n\ndef carica")[0], "nuovo": 'import os\nimport json\n\n\ndef salva(x):\n    print(json.dumps(x, indent=2))'})],
                     "Fatto.", [("ripristina_file", {"percorso": "noleggio.py"})], "Annullato.", prima=CARTELLA)
ver(lancia(f) == "True", "il valore torna sotto agli import, e il programma parte", (lancia(f), f.read_text("utf-8")))
FUTURO = '"""Il programma."""\nfrom __future__ import annotations\n\nSCONTO = 10\n\n\ndef prezzo(x: int) -> int:\n    return x - SCONTO\n\n\nprint(prezzo(50))\n'
_t, detto, f = prova("Cambia la descrizione in cima", [("modifica_file", {"percorso": "noleggio.py", "vecchio": FUTURO.partition("\n\n\n")[0], "nuovo": '"""Il programma dei prezzi."""\nfrom __future__ import annotations'})], "Fatto.", prima=FUTURO)
ver(lancia(f) == "40", "sotto a «from __future__», mai sopra", f.read_text("utf-8"))
_t, detto, f = prova(CHI, [("modifica_file", {"percorso": "noleggio.py", "vecchio": FINALE, "nuovo": RIENTRO})], [("ripristina_file", {"percorso": "noleggio.py"})], "Annullato.")
ver(f.read_text("utf-8") == NOLEGGIO, "un «annulla» solo torna a com'era davvero", f.read_text("utf-8"))
_t, detto, f = prova("Togli la funzione stima dal programma, non la voglio più", [("modifica_file", {"percorso": "noleggio.py", "vecchio": FINALE, "nuovo": 'COMANDI = {"elenco": elenco, "stima": stima}'})],
                     [("modifica_file", {"percorso": "noleggio.py", "vecchio": ', "stima": stima', "nuovo": ""})], "Tolta.")
ver("def stima" not in f.read_text("utf-8") and lancia(f, "elenco") == "elenco: sci, casco", "«togli stima» in due mosse: non si rimette", f.read_text("utf-8"))
_t, detto, f = prova("La stima la voglio col nome preventivo", [("modifica_file", {"percorso": "noleggio.py", "vecchio": FINALE.partition("\n\n\n")[0], "nuovo": FINALE.partition("\n\n\n")[0].replace("def stima", "def preventivo")})],
                     [("modifica_file", {"percorso": "noleggio.py", "vecchio": '"stima": stima', "nuovo": '"preventivo": preventivo'})], "Fatto.")
ver("def stima" not in f.read_text("utf-8") and lancia(f, "preventivo", "sci", "1") == "1 giorni di sci: 22.00 euro", "cambiata di nome: non ne restano due", f.read_text("utf-8"))
# quello che non e' affar suo
_t, detto, f = prova(CHI, [("modifica_file", {"percorso": "noleggio.py", "vecchio": "    print(\"elenco:\", \", \".join(PREZZI))", "nuovo": "    print(\"ci sono:\", \", \".join(PREZZI))"})], "Fatto.")
ver(not any("ATTENZIONE" in d or "rimess" in d for d in detto) and lancia(f, "elenco") == "ci sono: sci, casco", "una modifica giusta passa liscia")
_t, detto, f = prova("In pagina.js metti l'ora", [("modifica_file", {"percorso": "pagina.js", "vecchio": "let a = 1", "nuovo": "let a = ora()"})], "Fatto.", prima="let a = 1\n", nome="pagina.js")
ver(not any("ATTENZIONE" in d for d in detto), "gli altri linguaggi qui non si guardano")
_t, detto, f = prova(CHI, ROTTO, "Ho cambiato i prezzi.")
ver(sum("Il lavoro non e' finito" in d for d in dict.fromkeys(detto)) <= P.SPINTE, "non si insiste all'infinito")

# ---- dal secondo controllo del codice (31/12/2026)
CON_COMMENTO = "def stima(x):\n    y = x * 2\n##    y = x * 3\n    return y\n\n\ndef saluta():\n    print('ciao')\n\n\nsaluta()\nprint(stima(2))\n"
_t, detto, f = prova("Fai che saluta dica arrivederci", [("modifica_file", {"percorso": "noleggio.py", "vecchio": CON_COMMENTO.partition("\n\n\nsaluta()")[0], "nuovo": "def saluta():\n    print('arrivederci')"})], "Fatto.", prima=CON_COMMENTO)
ver(lancia(f) == "arrivederci\n4", "una riga commentata a inizio riga non taglia la funzione", (lancia(f), f.read_text("utf-8")))
LISTINO = "PREZZI = {}\nPREZZI['sci'] = 22\n\n\ndef prezzo(x):\n    return PREZZI.get(x, 0)\n\n\nprint(prezzo('sci'))\n"
_t, detto, f = prova("Fai lo sconto di un euro", [("modifica_file", {"percorso": "noleggio.py", "vecchio": LISTINO.partition("\n\n\nprint")[0], "nuovo": "def prezzo(x):\n    return PREZZI.get(x, 0) - 1"})], "Fatto.", prima=LISTINO)
ver("PREZZI = {}" not in f.read_text("utf-8") and any("ATTENZIONE" in d and "«PREZZI»" in d for d in detto), "un listino riempito piu' sotto non si rimette vuoto: si dice", f.read_text("utf-8"))
DUE = "def stima(x):\n    return x * 1.0\n\n\ndef fine():\n    print('fine')\n\n\nprint('ciao')\nprint(stima(100))\nfine()\n"
_t, detto, f = prova("La stima adesso fa il dieci per cento in meno", [("modifica_file", {"percorso": "noleggio.py", "vecchio": DUE.partition("\n\n\nprint")[0], "nuovo": "def fine():\n    print('fine')"}),
                     ("modifica_file", {"percorso": "noleggio.py", "vecchio": "def fine():\n", "nuovo": "def stima(x):\n    return x * 0.9\n\n\ndef fine():\n"})], "Fatto.", prima=DUE)
ver(lancia(f) == "ciao\n90.0\nfine" and f.read_text("utf-8").count("def stima") == 1, "l'aveva rimessa l'app, e poi l'AI scrive la sua: resta la sua, una volta sola", (lancia(f), f.read_text("utf-8")))
DECORATA = "REGISTRO = {}\n\n\ndef segna(nome):\n    def con(f):\n        REGISTRO[nome] = f\n        return f\n    return con\n\n\n@segna(\n    'stima'\n)\ndef stima():\n    return 22\n\n\ndef saluta():\n    print('ciao')\n\n\nsaluta()\nprint(stima(), list(REGISTRO))\n"
_t, detto, f = prova("Fai che saluta dica arrivederci", [("modifica_file", {"percorso": "noleggio.py", "vecchio": DECORATA[DECORATA.index("@segna("):DECORATA.index("\n\n\nsaluta()")], "nuovo": "def saluta():\n    print('arrivederci')"})], "Fatto.", prima=DECORATA)
ver(lancia(f) == "arrivederci\n22 ['stima']", "torna anche il suo decoratore su piu' righe", (lancia(f), f.read_text("utf-8")))
ver("«totale»" in P.rotto("def scontrino():\n    totale = 3\n    return totale\n\n\nprint(scontrino())\nprint(totale(1))"), "un «totale» dentro a una funzione non vale per le altre")
for t in ("class A:\n    n = __qualname__\nprint(A.n)", "from contextlib import suppress\nwith suppress(NameError):\n    print(foo)\nprint('ok')", "import sys\nsetattr(sys.modules[__name__], 'zeta', 3)\nprint(zeta)",
          "def f():\n    x = 0\n    def g():\n        nonlocal x\n        x += 1\n    g()\n    return x\nprint(f())", "def g[K](x: K) -> K:\n    return x\nprint(g(1))", "class A:\n    x = 1\n    y = [x for _ in range(2)]\n    def f(self, z=x):\n        return z\nprint(A().f())"):
    ver(P.rotto(t) == "", f"parte davvero: {t[:50]!r}", P.rotto(t))
ver("«x»" in P.rotto("class A:\n    x = 1\n    def f(self):\n        return x\nA().f()"), "i nomi di una classe non si vedono dentro alle sue funzioni")
ver(not P._VIA.search("Il programma si chiama noleggio.py: fai che saluta dica arrivederci") and P._VIA.search("Chiama la funzione totale invece di conto"), "«il programma si chiama…» non chiede di cambiare un nome")
_t, detto, f = prova("Cambia ciao in salve", [("modifica_file", {"percorso": "noleggio.py", "vecchio": "ciao", "nuovo": "salve", "tutte": True})], "Fatto.", prima="def mai():\n    return manca_da_prima\n\n\nprint('ciao ciao')\n")
ver(not any("ATTENZIONE" in d for d in detto) and lancia(f) == "salve salve", "quello che mancava gia' non l'ha rotto lui, neanche con «tutte»", [d[-200:] for d in detto])

fine()
