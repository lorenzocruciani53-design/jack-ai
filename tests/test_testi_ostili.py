"""Nessun testo deve poter fermare Jack. Una ricerca nel testo («re») tiene occupato tutto il server finche' non ha finito, e se due
suoi pezzi vicini accettano lo stesso carattere un testo storto la fa girare per ore. Qui si prova:
1. ogni ricerca dell'app (piu' di 1.500), col testo peggiore costruito guardando com'e' scritta;
2. tutta la chat, con messaggi lunghi e strani e un'AI finta che li ripete nella risposta;
3. i lavori fuori dalla chat (le risposte a fondo, i siti, le app), con un'AI finta che scrive solo quello.
Si misura il tempo di processore, che non cambia se il computer e' occupato. Una ricerca bloccata non si puo' fermare da dentro:
per questo lavorano altri processi, che si chiudono da soli.

Se una ricerca nuova non passa: di solito basta «\\s*+» al posto di «\\s*», «[^\\S\\n]*» dopo l'inizio di una riga, o un massimo
(«{0,40}»)."""
import ast
import faulthandler
import importlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from re import _parser

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from esegui_tutti import CHIAVI_VUOTE  # noqa: E402

os.environ.update({k: "" for k in (*CHIAVI_VUOTE, "DATI_LOCALI", "RENDER_EXTERNAL_URL", "SITE_URL", "AMMINISTRATORI")})
os.environ["SECRET_KEY"] = "t"

CORTO, SOSPETTA = 400, 0.008           # ogni ricerca con un testo corto: caratteri e secondi. Poi, solo quelle che ci mettono di piu':
LUNGO, SECONDI = 2_500, 2.0            # caratteri, e secondi di processore (le peggiori di oggi: meno di uno)
LUNGO_CHAT, SECONDI_CHAT = 12_000, 6.0  # un messaggio e la domanda dopo (oggi: meno di due)
BLOCCATA = 30                          # secondi veri, poi il processo si chiude


def _uno_spazio(testo: str) -> str:
    return " ".join(testo.split())


# Queste ricevono solo testi gia' ripuliti (e i comandi veloci al massimo 110 caratteri), o scritti da noi: si provano con quelli.
PULITE = {"_VELOCE_": lambda t: _uno_spazio(t)[:110], "_CHAT": _uno_spazio, "_TERMINE": _uno_spazio, "_VIA_CAP_COMUNE": _uno_spazio,
          "_RE_TITOLO_NOVITA": lambda t: ""}


# ------------------------------------------------------------------ tutte le ricerche dell'app

def raccogli() -> list[tuple[str, int, str]]:
    """[(ricerca, modi, dove sta)], sempre nello stesso ordine: quelle dei moduli e quelle scritte dentro le funzioni."""
    trovate: dict[tuple[str, int], str] = {}

    def metti(rx, dove):
        if isinstance(rx.pattern, str):
            chiave = rx.pattern, int(rx.flags)
            trovate[chiave] = min(trovate.get(chiave, dove), dove)

    def scava(v, dove, livello=0):
        if isinstance(v, re.Pattern):
            metti(v, dove)
        elif livello < 4 and isinstance(v, dict):
            scava((*v.keys(), *v.values()), dove, livello + 1)
        elif livello < 4 and isinstance(v, (list, tuple, set, frozenset)):
            for x in v:
                scava(x, dove, livello + 1)

    for file in sorted((RADICE / "app").glob("*.py")):
        try:
            modulo = importlib.import_module(f"app.{file.stem}")
        except Exception:  # noqa: BLE001 - i pezzi per Windows o Mac, dall'altra parte
            continue
        for nome, valore in list(vars(modulo).items()):
            scava(valore, f"{file.stem}.{nome}")
        for n in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id in ("re", "_re")
                    and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
                modi = 0
                for x in ast.walk(n):
                    if isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name) and x.value.id in ("re", "_re") and isinstance(getattr(re, x.attr, None), re.RegexFlag):   # «parole.L» non e' un modo
                        modi |= getattr(re, x.attr)
                try:
                    metti(re.compile(n.args[0].value, modi), f"{file.stem}:{n.lineno}")
                except re.error:
                    pass  # «.split» e simili, con un testo che non e' una ricerca
    return sorted((p, b, dove) for (p, b), dove in trovate.items())


# ------------------------------------------------------------------ il testo peggiore

_CLASSI = {"CATEGORY_SPACE": " \t", "CATEGORY_DIGIT": "1", "CATEGORY_WORD": "a_1", "CATEGORY_NOT_SPACE": "a*'",
           "CATEGORY_NOT_WORD": " *'.-", "CATEGORY_NOT_DIGIT": "a *'"}
_RIPETUTI = ("MAX_REPEAT", "MIN_REPEAT", "POSSESSIVE_REPEAT")


def _accettati(gruppo) -> str:
    """I caratteri da provare per un [...]."""
    if str(gruppo[0][0]) == "NEGATE":
        no = {chr(v) for o, v in gruppo[1:] if str(o) == "LITERAL"}
        return "".join(c for c in "x *'1-.,_(\"q\n" if c not in no)[:8]
    si = ""
    for o, v in gruppo:
        si += chr(v) if str(o) == "LITERAL" else chr(v[0]) if str(o) == "RANGE" else _CLASSI.get(str(v), "a")
    return "".join(dict.fromkeys(si))[:8]


def esempio(albero, scelta: int = 0, volte: int = 1) -> str:
    """Un testo che la ricerca accetta; delle alternative prende la numero «scelta»."""
    s = ""
    for op, av in albero:
        op = str(op)
        if op == "LITERAL":
            s += chr(av)
        elif op in ("ANY", "NOT_LITERAL"):
            s += "x" if av != ord("x") else "y"
        elif op == "IN":
            s += _accettati(av)[:1]
        elif op in _RIPETUTI:
            minimo, massimo, dentro = av
            s += esempio(dentro, scelta, volte) * max(minimo, min(volte, int(massimo)))
        elif op == "SUBPATTERN":
            s += esempio(av[-1], scelta, volte)
        elif op == "ATOMIC_GROUP":
            s += esempio(av, scelta, volte)
        elif op == "BRANCH":
            s += esempio(av[1][scelta % len(av[1])], scelta, volte)
    return s


def _riempitivi(dentro) -> list[str]:
    """Con che cosa si puo' riempire un pezzo che si ripete."""
    if len(dentro) == 1:
        op, av = dentro[0]
        if str(op) in ("ANY", "NOT_LITERAL"):
            return list("x *'1-.")
        if str(op) == "IN":
            return list(_accettati(av))
    return list(dict.fromkeys(e for scelta in range(4) for volte in (1, 2) if (e := esempio(dentro, scelta, volte))))[:8]


def ripetizioni(albero, prima: str = ""):
    """(quello che viene prima, il pezzo da ripetere) per ogni ripetizione lunga, anche dentro gruppi e alternative."""
    for op, av in albero:
        nome = str(op)
        if nome in _RIPETUTI:
            if int(av[1]) >= 30:
                for pezzo in _riempitivi(av[2]):
                    yield prima, pezzo
            yield from ripetizioni(av[2], prima)
        elif nome == "SUBPATTERN":
            yield from ripetizioni(av[-1], prima)
        elif nome == "ATOMIC_GROUP":
            yield from ripetizioni(av, prima)
        elif nome == "BRANCH":
            for ramo in av[1][:12]:
                yield from ripetizioni(ramo, prima)
        elif nome in ("ASSERT", "ASSERT_NOT"):
            yield from ripetizioni(av[1], prima)
        prima += esempio([(op, av)])


def testo_peggiore(prima: str, pezzo: str, tutto: bool, lungo: int) -> str:
    """Il pezzo ripetuto tante volte (o tutto, anche quello che viene prima) e un segno che non va bene: la ricerca le prova tutte."""
    if tutto:
        return ((prima + pezzo) * (lungo // len(prima + pezzo) + 1))[:lungo] + "\x01"
    return prima + pezzo * (lungo // len(pezzo)) + "\x01"


# ------------------------------------------------------------------ chi lavora (altri processi)

def _prova_ricerche(parte, quanti, gia_fatte, segna):
    for i, (ricerca, modi, dove) in enumerate(raccogli()):
        if i % quanti != parte or i <= gia_fatte:
            continue
        rx, pulisci = re.compile(ricerca, modi), next((f for inizio, f in PULITE.items() if dove.split(".")[-1].startswith(inizio)), None)
        segna("ora", i, dove, "")

        def tempo(testo, orologio):
            testo = pulisci(testo) if pulisci else testo
            faulthandler.dump_traceback_later(BLOCCATA, exit=True, file=_NIENTE)
            t = orologio()
            rx.match(testo)
            rx.search(testo)
            t = orologio() - t
            faulthandler.cancel_dump_traceback_later()
            return t
        modi_di_riempire = [(prima, pezzo, tutto) for prima, pezzo in dict.fromkeys(ripetizioni(_parser.parse(ricerca, modi))) for tutto in (False, True)]
        corti = sorted(((tempo(testo_peggiore(*come, CORTO), time.perf_counter), come) for come in modi_di_riempire), reverse=True)
        for t, come in corti[:3]:
            if t > SOSPETTA and (t := tempo(testo_peggiore(*come, LUNGO), time.process_time)) > SECONDI:
                segna("lenta", i, dove, f"{t:.1f} s con {come[0][-40:]!r} poi {come[1]!r}")
        segna("fatta", i, dove, "")


STRANI = ["Ieri sono andato al mercato con Anna, poi abbiamo comprato 3 mele. Quanto ho speso? ", "\n", ".\n", "a\n", "- a\n", "| a | b |\n", "```\n",
          " ", "a ", "a", "'", "l'", "*", "1", "1,", "“", "«a» ", "a@", "a-", "http://a.it ", "ho ", "di ", "scrivi a ", "alle 3 ", "è ",
          "l'ho chiuso. ", "ho scritto a Marco. ", "ti avviso quando. ", "ordina l'l'l'", "\u200b"]
COL_PC = ["\n", "a\n", "a ", "*", "1,", "ok\n\n", "l'ho chiuso. ", "apri ", "è "]


def _prova_chat(parte, quanti, gia_fatte, segna):
    from fastapi.testclient import TestClient
    from app import ai_router, main, manuale
    manuale.prepara()   # come fa il sito quando si accende: se no i secondi per leggerlo finiscono tutti sul primo messaggio
    risposta = [""]

    async def ai_finta(messages, model, tools):
        return {"choices": [{"message": {"role": "assistant", "content": risposta[0] or "Va bene."}}], "usage": {"prompt_tokens": 1000, "completion_tokens": 80}}
    ai_router._chiama_modello, ai_router.config.OPENROUTER_API_KEY = ai_finta, "finta"
    senza_pc = ai_router._pc_dell_utente
    c = TestClient(main.app, base_url="https://testserver")
    c.post("/registrati", data={"accetto": "1", "email": "prova@esempio.it", "password": "password-lunga"})
    c.post("/api/chat", data={"message": "ciao"})
    prove = [(p, "x", "x", False) for p in STRANI] + [(p, "Chiudi WhatsApp e scrivi a Marco che arrivo tardi: ", "Fatto! Ho chiuso WhatsApp. ", True) for p in COL_PC]
    for i, (pezzo, chiede, dice, col_pc) in enumerate(prove):
        if i % quanti != parte or i <= gia_fatte:
            continue
        dove = f"messaggio di {pezzo[:30]!r}{' col PC acceso' if col_pc else ''}"
        segna("ora", i, dove, "")
        ai_router._pc_dell_utente = (lambda *a, **k: [{"id": "pc1", "nome": "PC di prova", "acceso": True, "accesso": False, "sistema": "windows",
                                                       "visto": time.time()}]) if col_pc else senza_pc
        lungo = (pezzo * LUNGO_CHAT)[:LUNGO_CHAT]
        risposta[0] = dice + lungo + "x"
        faulthandler.dump_traceback_later(BLOCCATA * 2, exit=True, file=_NIENTE)
        t = time.process_time()
        r = c.post("/api/chat", data={"message": chiede + lungo + "x"})
        r2 = c.post("/api/chat", data={"message": "e quindi?", "conversation_id": r.json().get("conversation_id", "")})
        t = time.process_time() - t
        faulthandler.cancel_dump_traceback_later()
        if t > SECONDI_CHAT or r.status_code != 200 or r2.status_code != 200:
            segna("lenta", i, dove, f"{t:.1f} s, risposte {r.status_code} e {r2.status_code}")
        segna("fatta", i, dove, "")


def _prova_lavori(parte, quanti, gia_fatte, segna):
    import asyncio
    from app import a_fondo, ai_router, opere, siti
    scritto = [""]

    async def gara(messaggi, campo, evita=()):
        return scritto[0], ""
    ai_router.testo_in_gara = gara
    fonti = [{"titolo": f"Pagina {i}", "url": f"https://sito{i}.example/a", "passi": ["Costa 1.250 € al mese", "il 26% di tasse", "dal 12.05.2026, versione 3.5.1"]} for i in range(8)]
    lavoro = {"chiesto": "Conviene comprare o affittare casa a Pescara?", "nome": "Conviene comprare", "id": "a" * 12}
    materiale = "La domanda dell'utente: conviene comprare casa? " + " ".join(f"{n} euro" for n in range(2000, 3000))

    async def a_fondo_intero():
        try:
            testo = await a_fondo._scrivi_e_controlla("Scrivi", "Controlla", materiale, fonti, materiale)
            return a_fondo._pronta(testo, lavoro, fonti, testo)
        except (ValueError, OverflowError) as exc:   # non e' una stesura da scartare: e' un controllo che si rompe, e tutto il lavoro va perso
            raise AssertionError(f"un controllo si rompe: {type(exc).__name__}: {exc}") from exc

    def prova_tutto(testo):
        for f in (lambda: asyncio.run(a_fondo_intero()), lambda: a_fondo.merita(testo), lambda: opere._leggi_json(testo), lambda: opere._leggi_json('{"titolo": "' + testo),
                  lambda: opere._CAMBIA.search(testo[:3000]), lambda: opere.riconosci(testo[:1800]), lambda: siti.pezzi_app(testo), lambda: siti.pezzi_app(f"<main>{testo}</main><script>x</script>")):
            try:
                f()
            except (a_fondo.NonRiuscita, ValueError, OverflowError):
                pass   # non riuscita: si dice, e non si paga
    pezzi = [*STRANI, "{", "}", "{{1+1", "{{1}}", "1€ ", "1 €. A", "[1] ", "[", "# a\n", "\nFonti\na", "a-", "a.", "<style>", "<script>", "<main>", "<header><h1>", "<", "```opera\n", "( [", '"titolo": "', '{"t": ',
             "| x [1] | 3 € |\n", None]
    for i, pezzo in enumerate(pezzi):
        if i % quanti != parte or i <= gia_fatte:
            continue
        dove = f"un lavoro fatto di {(pezzo or 'cifre diverse')[:30]!r}"
        segna("ora", i, dove, "")
        lungo = (pezzo * LUNGO_CHAT)[:LUNGO_CHAT] if pezzo else " ".join(f"{n} €" for n in range(1, LUNGO_CHAT // 5))[:LUNGO_CHAT]
        faulthandler.dump_traceback_later(BLOCCATA * 2, exit=True, file=_NIENTE)
        t = time.process_time()
        # Intera, dentro una risposta normale, e il pezzo piu' lungo che i controlli lasciano passare.
        for scritto[0] in (lungo + "x", "Conviene affittare. " * 30 + lungo + ".\n\n# Fine", "Conviene affittare. " * 30 + lungo[:1500]):
            prova_tutto(scritto[0])
        t = time.process_time() - t
        faulthandler.cancel_dump_traceback_later()
        if t > SECONDI_CHAT:
            segna("lenta", i, dove, f"{t:.1f} s")
        segna("fatta", i, dove, "")


if len(sys.argv) == 5:
    _NIENTE = open(os.devnull, "w")
    esiti = open(sys.argv[4], "a+", encoding="utf-8")
    esiti.seek(0)
    ultima = max((json.loads(r)[1] for r in esiti if r.strip()), default=-1)

    def segna(*cosa):
        esiti.write(json.dumps(cosa) + "\n")
        esiti.flush()
    {"ricerche": _prova_ricerche, "chat": _prova_chat, "lavori": _prova_lavori}[sys.argv[1]](int(sys.argv[2]), int(sys.argv[3]), ultima, segna)
    segna("finita", 10**9, "", "")
    os._exit(0)  # senza aspettare i lavori in sottofondo dell'app


# ------------------------------------------------------------------ la prova

ok = True


def chk(nome, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:1500])
    ok &= bool(c)


def gira(cosa: str, parte: int, quanti: int, cartella: str) -> tuple[list[str], int]:
    """(le lente e le bloccate, quante prove fatte). Se un processo si blocca, si segna dov'era e si riparte da quella dopo."""
    file, guai, errore = pathlib.Path(cartella) / f"{cosa}{parte}.txt", [], ""
    for _ in range(5):
        r = subprocess.run([sys.executable, __file__, cosa, str(parte), str(quanti), str(file)], capture_output=True, timeout=500)
        righe = [json.loads(x) for x in file.read_text(encoding="utf-8").splitlines()] if file.exists() else []
        if not righe or righe[-1][0] == "finita":
            errore = r.stderr.decode("utf-8", "replace")[-600:] if not righe else ""
            break
        guai.append(f"BLOCCATA {righe[-1][2]}")
    return [*guai, *(f"{x[2]}: {x[3]}" for x in righe if x[0] == "lenta"), *([errore] if errore else [])], sum(x[0] == "fatta" for x in righe)


with tempfile.TemporaryDirectory() as cartella, ThreadPoolExecutor(4) as gruppo:
    lavori = {(cosa, parte): gruppo.submit(gira, cosa, parte, 2, cartella) for cosa in ("ricerche", "chat", "lavori") for parte in (0, 1)}
    for cosa, minimo, nome in (("ricerche", 1000, "ogni ricerca dell'app regge il testo peggiore"),
                               ("lavori", len(STRANI) + 20, "nessun lavoro scritto male ferma Jack"),
                               ("chat", len(STRANI) + len(COL_PC), "nessun messaggio lungo e strano ferma la chat")):
        esiti = [lavori[cosa, parte].result() for parte in (0, 1)]
        guai, fatte = [g for e in esiti for g in e[0]], sum(e[1] for e in esiti)
        chk(f"{nome} ({fatte} prove)", not guai and fatte >= minimo, guai or f"solo {fatte} prove")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
