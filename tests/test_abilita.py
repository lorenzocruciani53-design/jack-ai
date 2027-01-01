"""Le abilita' che Jack si costruisce (app/abilita.py): scrive, prova, corregge, conserva, riusa, migliora. Al posto del browser c'e' una
pagina finta che fa girare davvero il Python, qui. Nessuna rete, nessuna AI."""
import asyncio, base64, contextlib, io, json, os, pathlib, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
for riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else []:
    if "=" in riga and not riga.lstrip().startswith("#"):
        os.environ[riga.split("=", 1)[0].strip()] = ""
os.environ.setdefault("SECRET_KEY", "prova")
from app import config
assert not config.SUPABASE_URL
from app import abilita as A, ai_router, chiamate_scritte, dieta, quotidiano

ok = True


def chk(n, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


DB = {}
quotidiano._leggi = lambda u, c: json.loads(json.dumps(DB.get((u, c), [])))
quotidiano._scrivi = lambda u, c, d, m: DB.__setitem__((u, c), json.loads(json.dumps(d[-m:])))


def python_vero(lavoro):
    """Quello che fa static/abilita.js, con il Python di qui."""
    spazio, uscita, prova = {"__name__": "__main__", "dati": json.loads(lavoro["dati"])}, io.StringIO(), False
    prima = os.getcwd()
    with tempfile.TemporaryDirectory() as qui:
        os.chdir(qui)
        try:
            with contextlib.redirect_stdout(uscita):
                exec(lavoro["codice"], spazio)
                prova = True
                exec(lavoro["prova"], spazio)
            return {"uscita": uscita.getvalue(), "file": [{"nome": f.name, "dati": base64.b64encode(f.read_bytes()).decode()} for f in pathlib.Path(qui).iterdir()]}
        except Exception as exc:  # noqa: BLE001
            return {"uscita": uscita.getvalue(), "errore": f"{type(exc).__name__}: {exc}", "nella_prova": prova}
        finally:
            os.chdir(prima)


def pagina(utente, presenti=True, visti=None):
    def avvisa(testo):
        lavoro = json.loads(testo)
        if visti is not None:
            visti.append(lavoro)
        if presenti:
            async def poi():
                assert A.arrivato(utente, lavoro["id"], {"preso": True})
                assert A.arrivato(utente, lavoro["id"], python_vero(lavoro))
            asyncio.get_running_loop().create_task(poi())
    return avvisa


FILE = []


async def salva(tipo, dati, nome):
    FILE.append((tipo, nome, dati))


def fai(stato, a, **k):
    return asyncio.run(A.esegui(stato, a, k.pop("avvisa", None) or pagina(stato["username"], visti=k.pop("visti", None)), salva, **k))


TURNI = {"nome": "turni equi", "cosa_fa": "Divide i turni del mese fra le persone in modo equo.", "dati": {"persone": ["Ada", "Bruno", "Carla"], "giorni": 9},
         "codice": "conta = {p: 0 for p in dati['persone']}\nfor g in range(dati['giorni']):\n    conta[dati['persone'][g % len(conta)]] += 1\nprint(conta)",
         "prova": "assert sum(conta.values()) == dati['giorni']\nassert max(conta.values()) - min(conta.values()) <= 1"}
st = {"username": "ada"}
rotto = {**TURNI, "codice": TURNI["codice"].replace("+= 1", "+= 2")}
r = fai(st, rotto)
chk("una prova che non torna: errore, e non si conserva", r.startswith("Errore") and "NON è affidabile" in r and not A.tutte("ada"), r)
r = fai(st, TURNI)
chk("corretto: il risultato arriva", r.startswith("Fatto e controllato") and "'Ada': 3" in r, r)
chk("e l'abilità resta", [a["nome"] for a in A.tutte("ada")] == ["turni equi"] and "Ada" not in json.dumps({k: v for k, v in A.tutte("ada")[0].items()}), A.tutte("ada"))
chk("com'erano fatti i dati, senza i dati", A.tutte("ada")[0]["forma"] == "persone: elenco di testo, giorni: numero", A.tutte("ada")[0]["forma"])
chk("è solo sua", not A.tutte("bruno") and A.trova("bruno", "turni equi") is None)
v = A.vicine("ada", "mi dividi i turni del mese fra cinque persone?")
chk("la volta dopo si propone", [a["nome"] for a in v] == ["turni equi"] and A.NOME in A.nota(v) and "conta" not in A.nota(v), A.nota(v))
chk("se non c'entra no", A.vicine("ada", "che tempo fa domani a Lecce?") == [] and A.nota([]) == "")
r = fai({"username": "ada"}, {"nome": "Turni equi", "dati": {"persone": ["Dario", "Elsa"], "giorni": 4}})
chk("riusata senza riscriverla", "'Dario': 2" in r and A.tutte("ada")[0]["usi"] == 2, r)
meglio = {**TURNI, "codice": TURNI["codice"] + "\nprint('totale', sum(conta.values()))"}
fai({"username": "ada"}, meglio)
a = A.tutte("ada")[0]
chk("migliorata: versione 2, e quella di prima resta accanto", a["versione"] == 2 and "totale" in a["codice"] and "totale" not in a["prima"]["codice"] and len(A.tutte("ada")) == 1, a)
fai({"username": "ada"}, {**meglio, "codice": "print(1/0)"})
chk("una versione che sbaglia non prende il posto di quella buona", A.tutte("ada")[0]["versione"] == 2)
for _ in range(3):
    r = fai({"username": "ada"}, {"nome": "turni equi", "dati": {"gente": []}})
chk("se sbaglia riusandola, all'AI torna il suo codice", "Il codice era" in r and "KeyError" in r, r)
chk("tre volte di fila: non si propone più, ma c'è ancora", A.vicine("ada", "dividi i turni del mese") == [] and A.trova("ada", "turni equi"))

r = fai({"username": "ada"}, {**TURNI, "nome": "altra"}, conserva=False)
chk("chat temporanea o col PIN: risponde e non conserva", r.startswith("Fatto") and not A.trova("ada", "altra"))
r = fai({"username": "ada", "abilita_incomplete": True}, {**TURNI, "nome": "senza prova", "prova": ""})
chk("senza prova: lo dice e non conserva", "non è controllato" in r and not A.trova("ada", "senza prova"), r)

visti, s = [], {"username": "ada"}
r = fai(s, {"codice": "print(23400 * 2)"}, visti=visti)
chk("solo il codice: si chiede una volta il resto, senza farlo girare", r.startswith("Errore: mancano nome, cosa_fa, dati, prova") and not visti, r)
r = fai(s, {"codice": "print(23400 * 2)"}, visti=visti)
chk("la seconda volta si fa lo stesso: meglio un risultato che niente", "46800" in r and len(visti) == 1, r)
fai_subito, fai = fai, lambda stato, a, **k: fai_subito(stato if stato.setdefault("abilita_incomplete", True) else stato, a, **k)

RATA = "c, t, n = dati['c'], dati['t'] / 1200, dati['n']\nrata = c * t / (1 - (1 + t) ** -n)\nprint(round(rata, 2))"
GIUSTA = "resto = dati['c']\nfor _ in range(dati['n']):\n    resto = resto * (1 + t) - rata\nassert abs(resto) < 0.01"
for p, vera in ((GIUSTA, True), ("assert abs(338.0 - 338.0) < 1", False), ("rata = 338.0\nassert abs(rata - 338.0) < 1", False), ("atteso = 338\nassert atteso > 0", False), ("x = rata * 2\nassert x > 0", True),
                ("import os\nassert os.path.getsize('a.png') > 0", True), ("for v in [1, 2]:\n    assert v > 0", False), ("print(rata)", False), ("assert dati['c'] > 0", False), ("def giusto():\n    return rata > 0\nassert giusto()", True)):
    chk(f"prova {'vera' if vera else 'finta'}: {p[:45]!r}", A.prova_vera(RATA, p) is vera)
chk("prova coi numeri di quella volta", A.prova_fissa("assert abs(rata - 338.0) < 1") and not A.prova_fissa(GIUSTA) and not A.prova_fissa("assert somma % 10 == 0 and g <= 366"))
chk("il tasso: si dice se 5 o 0.05", "0.05 vuol dire 5%" in A._forma({"tasso_annuo": 0.057}) and "5 vuol dire 5%" in A._forma({"tasso_annuo": 5.7}) and A._forma({"ore": 0.2}) == "ore: numero")
uno = {"nome": "rata prestito", "cosa_fa": "rata di un prestito", "codice": RATA, "dati": {"c": 23400, "t": 5.7, "n": 84}}
visti, s = [], {"username": "rita"}
r = fai(s, {**uno, "prova": "assert abs(338.0 - 338.0) < 1"}, visti=visti)
chk("prova finta: si chiede quella vera, senza far girare niente", r.startswith("Errore: la prova non controlla niente") and not visti, r)
r = fai(s, {**uno, "prova": "assert 1 == 1"}, visti=visti)
chk("ancora finta: il risultato si da', detto non controllato, e non si impara", "338.48" in r and "non è controllato" in r and not A.trova("rita", "rata prestito"), r)
r = fai({"username": "rita"}, {**uno, "prova": "assert abs(rata - 338.0) < 1"})
chk("imparata con una prova coi numeri suoi", "controllato con la prova" in r and A.trova("rita", "rata prestito"), r)
due = {"nome": "rata prestito", "dati": {"c": 9650, "t": 8.3, "n": 48}}
r = fai({"username": "rita"}, due)
chk("coi dati nuovi la prova vecchia non la boccia", "236.95" in r and "non è controllato" in r, r)
r = fai({"username": "rita"}, {**due, "prova": GIUSTA})
chk("... e vale quella nuova", "236.95" in r and "controllato con la prova" in r, r)

A.ATTESA_PRESO = 0.2
s = {"username": "ada"}
r = fai(s, TURNI, avvisa=pagina("ada", presenti=False))
chk("una pagina che non c'è: si risponde lo stesso, senza riprovare", r.startswith("NON FATTO") and fai(s, TURNI).startswith("NON FATTO"), r)
chk("e niente resta in attesa", not A._ATTESE)
visti = []
r = fai({"username": "ada"}, {**TURNI, "codice": "print('ciao'"}, visti=visti)
chk("un errore di scrittura non arriva nemmeno al browser", r.startswith("Errore di scrittura") and not visti, r)
chk("nessun codice e nessuna abilità con quel nome", "nessuna abilità" in fai({"username": "ada"}, {"nome": "mai vista", "dati": {}}))
chk("un programma muto", "senza scrivere niente" in fai({"username": "ada"}, {"nome": "x", "dati": {}, "codice": "a = 1"}))
chk("troppo lungo, troppi dati", "troppo lungo" in fai({"username": "ada"}, {"nome": "x", "dati": {}, "codice": "#" * 20000}) and "troppi" in fai({"username": "ada"}, {"nome": "x", "dati": {"a": "b" * 70000}, "codice": "print(1)"}))
s = {"username": "ada"}
esiti = [fai(s, {"nome": "x", "dati": {}, "codice": "print(1/0)"}) for _ in range(6)]
chk("non prova all'infinito", esiti[4].startswith("Errore") and esiti[5].startswith("NON FATTO"), esiti[4:])
chk("i dati scritti come testo si leggono", "7" in fai({"username": "ada"}, {"nome": "x", "dati": '{"n": 7}', "codice": "print(dati['n'])"}))

FILE.clear()
r = fai({"username": "ada"}, {"nome": "file", "dati": {}, "codice": "open('a.csv','w').write('a;b')\nopen('pagina.html','w').write('<script>')\nopen('finta.png','wb').write(b'MZ')\nopen('vera.png','wb').write(b'\\x89PNG\\r\\n\\x1a\\n1')"})
chk("i file buoni arrivano, una pagina o una foto finta no", sorted((t, n) for t, n, _ in FILE) == [("image/png", "vera.png"), ("text/csv", "a.csv")] and "pagina.html" in r and "finta.png" in r, (FILE, r))


async def altri():
    lavoro = {}
    compito = asyncio.create_task(A._nel_browser("ada", lambda t: lavoro.update(json.loads(t)), {"codice": ""}))
    await asyncio.sleep(0)
    n = lavoro["id"]
    return (A.arrivato("bruno", n, {"preso": True}), A.arrivato("ada", n, {"uscita": "1"}), A.arrivato("ada", n, {"preso": True}), A.arrivato("ada", n, {"preso": True}),
            A.arrivato("ada", n, {"uscita": "1"}), A.arrivato("ada", n, {"uscita": "2"}), await compito, A.arrivato("ada", n, {"uscita": "3"}))
e = asyncio.run(altri())
chk("un altro account, un'altra pagina, un esito doppio: no", e == (False, False, True, False, True, False, {"uscita": "1"}, False), e)

for i in range(A.MASSIMO_ABILITA + 5):
    A.impara("colma", f"numero {i}", "Fa una cosa.", f"print({i})", "assert True", {})
chk("la libreria ha un tetto", len(A.tutte("colma")) == A.MASSIMO_ABILITA and A.trova("colma", f"numero {A.MASSIMO_ABILITA + 4}"))

chk("lo strumento è conosciuto ovunque", A.NOME in chiamate_scritte.NOMI and A.NOME in dieta.IN_BREVE and A.NOME in ai_router._STATO_STRUMENTI)
for frase in ("in quanti modi posso sedere 6 persone a un tavolo? simulalo", "ordina questa lista e togli i doppioni", "fammi i turni per 5 persone", "generami una sequenza di accordi"):
    chk(f"«{frase}» lo richiama", A.NOME in dieta.per_la_domanda(frase, [A.NOME]))
s = {"messages": [], "username": "ada", "prefs": {}, "user_message": "turni", "chiesto": "turni", "media": [], "passi": [], "fonti": [], "nomi_attivi": {A.NOME}, "tools": [A.STRUMENTO]}


async def dalla_chat():
    arrivati = []
    def evento(tipo, dato=""):
        arrivati.append(tipo)
        if tipo == "programma":
            pagina("ada")(dato)
    segno = ai_router._EVENTI.set(evento)
    try:
        await ai_router._esegui_chiamata(s, {"id": "c", "function": {"name": A.NOME, "arguments": json.dumps({**TURNI, "nome": "dalla chat"})}})
    finally:
        ai_router._EVENTI.reset(segno)
    return arrivati
arrivati = asyncio.run(dalla_chat())
chk("dalla chat: l'evento parte e il risultato torna", "programma" in arrivati and "'Ada': 3" in s["messages"][-1]["content"] and A.trova("ada", "dalla chat"), (arrivati, s["messages"]))

from app import a_caso, film_in_chat  # noqa: F401
chk("nessun altro usa lo stesso cassetto", 'stato["programmi"]' not in (RADICE / "app/abilita.py").read_text(encoding="utf-8") and "programmi" not in s, [k for k in s])
chk("numeri da dividere con un criterio: non è un sorteggio", not a_caso.risposta("dividi questi numeri in 2 gruppi con la somma più vicina: 37, 82, 15, 64") and not a_caso.risposta("dividi in 2 gruppi: 37, 82, 15, 64"))
chk("le persone sì", "Gruppo 1" in a_caso.risposta("dividi in 2 gruppi: Ada, Bruno, Carla, Dario"))
for frase in ("in quanti modi diversi posso fare 3 euro con le monete?", "quanti venerdì 13 ci sono dal 2027 al 2040?", "mi ha lasciato un messaggio cifrato spostando le lettere: «sh jophcl»", "dividi questi numeri in due gruppi con la somma più vicina possibile: 3, 9, 12",
              "fammi i turni di 5 persone per un mese senza che nessuno faccia due notti di fila", "qual è la somma delle cifre di 2 alla 300?", "qual è il millesimo numero primo?", "quanti anagrammi ha la parola CARTONE?", "un prestito di 18500 euro al 6,4% annuo in 60 rate mensili: quanto è la rata?", "pezzi da 120, 95, 80, 75, 60, 60, 45 cm: quante assi da 200 mi servono come minimo?", "creami un'immagine png con una scacchiera precisa, 800x800 pixel", "deciframi questo: uryyb"):
    chk(f"spinta: «{frase[:50]}»", A.NOME in A.spinta(frase))
for frase in ("in che modo posso risparmiare?", "che turni fa la farmacia stasera?", "come si dice grazie in russo?", "calendario partite Juventus", "quanto fa 15% di 230?", "strada più breve per Lecce", "ho perso il codice fiscale", "la nonna ha riempito il form con il codice segreto", "google lens per decifrare il codice sul cartello", "uno è un numero primo", "che interessi hai?", "quanto costa un mutuo?", "mi fai un'immagine 1080x1920 pixel di un tramonto?", "x" * 7000):
    chk(f"niente spinta: «{frase[:40]}»", not A.spinta(frase))
from app import istruzioni
base = next(v for v in vars(istruzioni).values() if isinstance(v, str) and "costruirti da solo" in v)
chk("le istruzioni della chat lo sanno e non dicono il contrario, quelle di Jack Code non lo nominano", A.NOME in base and "non esegui codice" not in base and A.NOME not in ai_router._prompt_per_code(base), ai_router._prompt_per_code(base)[:0])
js = (RADICE / "static/abilita.js").read_text(encoding="utf-8")
chk("lo stesso Python di Jack Code", 'const PYTHON = "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/"' in js and '"https://cdn.jsdelivr.net/pyodide/v0.27.2/full/"' in (RADICE / "static/code.js").read_text(encoding="utf-8"))
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
