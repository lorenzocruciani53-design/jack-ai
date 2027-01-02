"""Raccoglie le frasi italiane che l'utente vede (pagine, script dell'interfaccia, messaggi d'errore del server) e le
scrive in static/lingue/_frasi.json: e' l'elenco da tradurre con scripts/traduci_lingue.py.

Le parti che cambiano (${...} nei template, {x} nelle f-string) diventano «{}»: in app la frase si riconosce lo
stesso («300 crediti a settimana» -> «{} crediti a settimana»). Le frasi con HTML dentro si spezzano nei pezzi di
testo, perche' sullo schermo diventano nodi di testo separati. Contano anche gli script scritti dentro le pagine: fino al
22/12/2026 si saltavano, e le istruzioni della pagina Scarica restavano in italiano in tutte le lingue.

Uso:  python scripts/estrai_frasi.py
"""
from __future__ import annotations

import html
import json
import pathlib
import re

RADICE = pathlib.Path(__file__).resolve().parent.parent
STATIC = RADICE / "static"
USCITA = STATIC / "lingue" / "_frasi.json"
SALTA_JS = {"sw.js", "markdown.js", "lingua.js"}

_LETTERE = re.compile(r"[A-Za-zÀ-ÿ]{2}")
_IDENTIFICATORE = re.compile(r"^[a-z0-9_\-.:/@#\[\]=*>+~,()|^$?!%&]+$")  # classi, chiavi, selettori, percorsi
_CODICE = re.compile(r"(=>|\bfunction\b|querySelector|getElementById|\breturn\b|;\s*$|^\s*(?!\{\}(?: ·|[%:,])? ?[A-Za-zÀ-ÿ])[{}\[\]]|(?<!\()\.(js|css|png|svg|mp3|json)\b|^\w+\(|^--|^@|^\$)")
# Parole dopo cui «/» apre un'espressione regolare e non e' una divisione.
_PRIMA_DI_REGEX = {"return", "typeof", "instanceof", "in", "of", "new", "delete", "void", "throw", "case", "do",
                   "else", "yield", "await"}
_NOME_JS = re.compile(r"[A-Za-z_$][\w$]*")
_NUMERO_JS = re.compile(r"\d[\w.]*")
# Un selettore CSS: «.riga.utente:last-of-type .msg», «#lista > li», «input[type=file]».
_SELETTORE = re.compile(r"^(?:[>+~,*]|[.#]?[a-zA-Z][\w-]*(?:[.#:][\w()-]+|\[[^\]]*\]|\))*|[.#:][\w()-]+(?:[.#:][\w()-]+|\[[^\]]*\])*|\[[^\]]*\])$")
# «li, tr, blockquote»: elementi della pagina elencati per nome.
_ELEMENTI = re.compile(r"^(?:a|b|i|p|td|th|tr|li|ul|ol|pre|div|img|svg|span|code|video|audio|input|button|textarea|iframe|blockquote|h[1-6])$")
_ATTR = re.compile(r'(?:placeholder|aria-label|title|alt|data-tip)\s*=\s*"([^"]*)"')
# Altri pezzi di codice con gli spazi, come una frase: «(min-height: 480px)», «margin:0 2px;color:red», «b span+span», «Europe/Rome».
_ALTRO_CODICE = re.compile(r"^\((?:min|max|prefers|hover|pointer|any)[\w-]*: |^[a-z-]+:[^\s/][^;]*;[a-z-]+:|^[a-z0-9 ]+[+>~][a-z0-9 +>~]+$|^Europe/|^<!DOCTYPE|"
                           # le parole che dicono «la frase e' rimasta a meta'» (ascolto.js): un elenco, non una frase
                           r"^(?:e ed o od oppure|il lo gli le un|and or but the of) ")
# Le risposte del PC che legge solo il modello («Non l'ho riscritto: ... rifai con modifica_file») o solo il server: non si traducono.
_AL_MODELLO = re.compile(r"^Non (l'ho (riscritto|scritto|eliminato)|ho annullato niente):|^\{\}: se uno di questi|^NON FATTO:|"
                         r"^NON CARICATO: quel file|^ho cliccato nel riquadro|^Nel browser di Jack si aprono solo siti|^Quella cartella e' su un computer|^troppi pezzi$|^troppo profondo$|"
                         r"^Non aperto: |^NON CLICCATO: sopra |^e' una foto, non un testo$|^«\{\}» non e' in questa pagina: |"
                         r"^nessun elenco di librerie$|^risposta a meta'$|^In un elenco cosi' lungo|^Le righe di un elenco lungo|^per trascinare o disegnare servono|^stato \{\}$|^\{\}: questo lo |^«trascina» si fa|"
                         r"^«\{\}» (?:adesso e' spento|e' il nome di una colonna|e' un campo data|e' \{\}, non un campo|non ha preso \{\}|vuole \{\}|è un link)|^Non ho scritto niente: |^l'ho appena provato$|"
                         r"^NON PREMUTO: invece di fare |^Non riesco ad aprire «\{\}»: su questo PC|^La casella «\{\}» era vuota: ")


def stringhe_js(src: str) -> list[tuple[str, str]]:
    """Le stringhe di un file JavaScript, lette come le legge il browser: [(apice, contenuto)], con l'apice
    («'», «"» o «`»). Salta commenti (anche in coda alla riga) ed espressioni regolari, cosi' un apice o una
    «/*» dentro una di loro non fa perdere il conto. Nei template le parti ${...} diventano «{}», e le stringhe
    scritte dentro ${...} si raccolgono anche loro."""
    trovate: list[tuple[str, str]] = []
    n = len(src)

    def stringa(i: int) -> int:
        apice, j = src[i], i + 1
        while j < n and src[j] != apice and src[j] != "\n":
            j += 2 if src[j] == "\\" else 1
        trovate.append((apice, src[i + 1:min(j, n)]))
        return j + 1 if j < n and src[j] == apice else j  # non chiusa: si ferma a fine riga

    def regex(i: int) -> int | None:
        """Dove finisce l'espressione regolare che parte da i (con le lettere dopo), o None se non lo e'."""
        j, classe = i + 1, False
        while j < n and src[j] != "\n":
            c = src[j]
            if c == "\\":
                j += 2
                continue
            if c == "[":
                classe = True
            elif c == "]":
                classe = False
            elif c == "/" and not classe:
                j += 1
                while j < n and (src[j].isalnum() or src[j] == "_"):
                    j += 1
                return j
            j += 1
        return None

    def template(i: int) -> int:
        j, testo = i + 1, []
        while j < n:
            c = src[j]
            if c == "\\":
                testo.append(src[j:j + 2])
                j += 2
            elif c == "`":
                j += 1
                break
            elif c == "$" and src.startswith("{", j + 1):
                j = codice(j + 2, dentro=True)
                testo.append("{}")
            else:
                testo.append(c)
                j += 1
        trovate.append(("`", "".join(testo)))
        return j

    def codice(i: int, dentro: bool = False) -> int:
        ultimo, parola, prof = "", "", 0  # ultimo: "" (inizio), "id", "valore", "segno"
        while i < n:
            c = src[i]
            if c in " \t\r\n":
                i += 1
            elif src.startswith("//", i):
                k = src.find("\n", i)
                i = n if k < 0 else k
            elif src.startswith("/*", i):
                k = src.find("*/", i + 2)
                i = n if k < 0 else k + 2
            elif c in "'\"":
                i, ultimo = stringa(i), "valore"
            elif c == "`":
                i, ultimo = template(i), "valore"
            elif c == "/":
                fine = regex(i) if ultimo in ("", "segno") or (ultimo == "id" and parola in _PRIMA_DI_REGEX) else None
                i, ultimo = (fine, "valore") if fine else (i + 1, "segno")
            elif c == "{":
                prof, ultimo, i = prof + 1, "segno", i + 1
            elif c == "}":
                if dentro and prof == 0:
                    return i + 1
                prof, ultimo, i = prof - 1, "valore", i + 1
            elif c in ")]":
                ultimo, i = "valore", i + 1
            elif m := _NOME_JS.match(src, i):
                ultimo, parola, i = "id", m.group(0), m.end()
            elif m := _NUMERO_JS.match(src, i):
                ultimo, i = "valore", m.end()
            else:
                ultimo, i = "segno", i + 1
        return i

    codice(0)
    return trovate


def _pulita(s: str) -> str:
    s = s.replace("\\n", " ").replace('\\"', '"').replace("\\'", "'").replace("\\\\", "\\")
    return " ".join(html.unescape(s).split())  # «l&#x27;uso»: sulla pagina e' «l'uso»


def _buona(s: str) -> bool:
    if len(s) < 2 or len(s) > 1500 or not _LETTERE.search(s) or _AL_MODELLO.match(s):
        return False
    senza = s.replace("{}", "").strip(" .,:;!?·…–-()«»\"'")
    if not _LETTERE.search(senza):
        return False
    if _IDENTIFICATORE.match(s) or _CODICE.search(s) or _ALTRO_CODICE.search(s) or s == "accedi registrati":
        return False
    if s != "Jack" and re.fullmatch(r"[^A-Za-zÀ-ÿ]*Jack[^A-Za-zÀ-ÿ]*", s):
        return False  # «© 2026 Jack ·»: solo il nome
    piena = s.replace("{}", "x")
    if re.search(r"(?:^|\s)[.#][a-zA-Z]|\w:[a-z]|\[", piena) and all(_SELETTORE.match(w.rstrip(",")) for w in piena.split()):
        return False  # selettore CSS: «.riga.utente:last-of-type .msg» (una frase vera ha parole senza punti davanti)
    if all(_ELEMENTI.match(w) for w in s.split(", ")) or re.match(r"^[a-z]+(?:-[a-z]+)+\(", s):
        return False  # «li, tr, blockquote»; «cubic-bezier(0.2, 0.8, 0.2, 1)»
    if " " not in s and not (s[:1].isupper() or re.search(r"[À-ÿ«»…]", s)):
        return False  # una parola minuscola senza spazi: quasi sempre un nome nel codice
    parole = s.split()
    if all(re.match(r"^[a-z0-9_{}-]+$", w) for w in parole) and any("-" in w for w in parole):
        return False  # «imp-riga imp-tocca»: classi CSS
    if (" " not in s and re.match(r"^[A-Z][a-z]+[A-Z]", s)) or re.match(r"^[A-Z_]{3,}(?:-\d+)?$", s):
        return False  # camelCase, COSTANTI, «SHA-256» («WhatsApp, i tuoi file…» invece e' una frase)
    if re.match(r"^[\w.-]+\.(?:exe|apk|zip|pdf|docx|xlsx|pptx)$", s):
        return False  # il nome di un file
    if re.search(r"\b(px|rem|em|rgba?|var\(--)\b", s) and ":" in s or "sans-serif" in s:
        return False  # stile
    return True


def _pezzi(s: str) -> list[str]:
    """Le parti di testo visibili di una stringa (che puo' contenere HTML)."""
    if "<" in s and re.search(r"</?[a-zA-Z][^>]*>", s):
        attr = _ATTR.findall(s)
        testo = re.split(r"<[^>]*>", s)
        return [_pulita(t) for t in testo + attr]
    return [_pulita(s)]


# I loro errori non arrivano mai sullo schermo: dicono al server perche' si chiude un filo, all'AI che cosa non va in un file o in una finestra (e lei lo racconta nella lingua di chi scrive).
DICONO_ALL_AI = ("argini.py", "file_pc.py", "stampa.py", "converti.py", "cambia_parole.py", "parole_aperte.py", "disegno_a_forme.py",
                 "foglio.py", "foglio_nuovo.py", "foglio_uguale.py", "scritta_nel_foglio.py", "colori_nel_foglio.py", "foto_per_documento.py", "mail_salvata.py", "grafico_nel_foglio.py", "conti_foglio.py", "nel_foglio.py", "nel_documento.py", "pagine_pdf.py", "due_cartelle.py", "righe_intere.py", "stesso_aspetto.py",
                 "date_web.py", "campi_data_mac.py", "campi_data_linux.py", "finestra_file_mac.py", "finestra_file_linux.py", "senza_mouse.py", "senza_mouse_mac.py", "senza_mouse_linux.py",
                 "disegno_ovunque.py", "foglio_da_disegno.py", "linux_kde.py", "onde_wayland.py",
                 "da_stampare.py", "file_allegati.py", "file_per_app.py", "codice_fiscale.py", "timer_detto.py", "abilita.py",
                 "programmino.py", "da_modello.py", "righe_da_riempire.py", "senza_nomi.py", "revisioni_word.py")   # fogli, allegati e abilita' in chat: l'AI legge l'errore e lo spiega


def frasi() -> list[str]:
    trovate: set[str] = set()

    def aggiungi(s: str) -> None:
        for p in _pezzi(s):
            if _buona(p):
                trovate.add(p)

    for f in sorted(STATIC.glob("*.js")):
        if f.name in SALTA_JS:
            continue
        for _apice, s in stringhe_js(f.read_text(encoding="utf-8")):
            aggiungi(s)  # nei template le parti ${...} sono gia' «{}»
    for f in sorted(STATIC.glob("*.html")):
        pagina = f.read_text(encoding="utf-8")
        for attributi, codice in re.findall(r"<script\b([^>]*)>(.*?)</script>", pagina, flags=re.S):
            for _apice, s in stringhe_js(codice) if "json" not in attributi else ():
                aggiungi(s)
        t = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", "", pagina, flags=re.S)
        # Una frase con dei link dentro (data-frase, in login.html) e' una sola, coi link tra «».
        for _tag, dentro in re.findall(r"<(\w+)[^>]*\bdata-frase\b[^>]*>(.*?)</\1>", t, flags=re.S):
            aggiungi(re.sub(r"<a\b[^>]*>(.*?)</a>", r"«\1»", dentro))
        t = re.sub(r"(<(\w+)[^>]*\bdata-frase\b[^>]*>).*?(</\2>)", r"\1\3", t, flags=re.S)
        for s in re.findall(r">([^<>]+)<", t) + _ATTR.findall(t):
            aggiungi(s)
        aggiungi((re.search(r"<title>([^<]*)</title>", t) or [None, ""])[1])
    # Messaggi del server che finiscono sullo schermo (errori, passi «sto facendo…»).
    srv = re.compile(r'(?:"error"\s*:\s*|Error\(\s*|Errore\w*\(\s*|\bTroppoGrande\(\s*|_passo\(\s*\w+\s*,\s*|"messaggio"\s*:\s*|\btr\(\s*\w+\s*,\s*)f?"((?:[^"\\\n]|\\.)*)"')
    aggiungi(_tabella("ufficio.py", "_ENORME"))
    aggiungi(_tabella("media.py", "_PIENO"))
    for s in re.findall(r'\bTroppoGrande\("([^"]+)"', (RADICE / "app/argini.py").read_text(encoding="utf-8")):
        aggiungi(s)
    for f in sorted((RADICE / "app").glob("*.py")):
        if f.name in DICONO_ALL_AI:
            continue
        for s in srv.findall(f.read_text(encoding="utf-8")):
            aggiungi(re.sub(r"\{[^{}]*\}", "{}", s))
        for s in _stati(f.read_text(encoding="utf-8")):
            aggiungi(s)
        for s in re.findall(r"""["']spiegazione["']\s*:\s*(?:"([^"\n{}]{4,80})"|'([^'\n{}]{4,80})')""", f.read_text(encoding="utf-8")):   # che cosa fa l'app da sola: «Apro i risultati», «Cerco i voli»
            aggiungi(s[0] or s[1])
    for s in _domande((RADICE / "app/disegni_chat.py").read_text(encoding="utf-8")):
        aggiungi(s)
    # Cosa legge chi ha Gratis quando il limite si avvicina o finisce: lo scrive il server, lo traduce la pagina.
    for s in [*_tabella("crediti.py", "FRASI_GRATIS").values(), *_tabella("crediti.py", "FRASI_FINITI").values()]:
        aggiungi(s)
    # I lavori (siti, app e giochi) e il credito: cosa risponde Jack nella chat, i nomi degli stili e dei gruppi di spesa.
    for s in [*_tabella("opere.py", "DICE").values(), *_tabella("credito.py", "GRUPPI").values(),
              *_tabella("credito.py", "NOTE").values(), _tabella("credito.py", "SITI"), *(v[0] for v in _tabella("siti.py", "STILI").values())]:
        aggiungi(s)
    # Le domande di Jack prima di fare una cosa («Aggiorno {} su {}?») coi loro pulsanti, le stesse dette mentre la fa e che cosa si rischia.
    for s in [*(p for v in _tabella("domande.py", "FRASI").values() for p in v), *_tabella("domande.py", "BREVI").values(),
              *_tabella("domande.py", "RISCHI").values(), _tabella("domande.py", "PERICOLOSO")]:
        aggiungi(s)
    # Il sito finche' Jack non e' aperto.
    for s in [_tabella("sito_chiuso.py", "NON_ANCORA"), _tabella("sito_chiuso.py", "INTANTO"), *_tabella("sito_chiuso.py", "AVVISAMI")]:
        aggiungi(s)
    # Quello che si legge sullo schermo del PC mentre Jack lo usa (app/cornice.py).
    for s in _tabella("cornice.py", "FRASI"):
        aggiungi(s)
    # Gli avvisi scritti sulle schede dal codice.
    for s in _tabella("attese.py", "_CORPI").values():   # la notifica «Jack ha bisogno di te»
        aggiungi(s)
    for s in [_tabella("estranei.py", "PERCHE"), _tabella("connettori_strumenti.py", "_ALTROVE"), _tabella("permessi_pc.py", "_FUORI"), _tabella("play_store.py", "NON_SI_COMPRA")]:
        aggiungi(s)
    # «Tema: scuro» in una scheda di permesso: intera, se no il valore restava in italiano.
    for s in ("Tema: scuro", "Tema: chiaro", "Spegnimento dello schermo: mai", "Sospensione: mai"):
        aggiungi(s)
    # Gli errori e gli avvisi della pagina d'accesso: fino al 24/12/2026 restavano in italiano in tutte le lingue.
    for s in [*_tabella("rotte_accesso.py", "_MESSAGGI_ACCESSO").values(), *_tabella("rotte_accesso.py", "_AVVISI_OK").values(),
              *_tabella("rotte_accesso.py", "_TROPPI"), _tabella("email_temporanee.py", "MESSAGGIO"), *_accesso((RADICE / "app/rotte_accesso.py").read_text(encoding="utf-8"))]:
        aggiungi(s)
    # Chi deve ancora toccare «Sì, sono io» nell'email (sono_io.py), e il codice via email per i cambi importanti (conferme.py).
    for s in [*_tabella("sono_io.py", "FRASI").values(), *_tabella("conferme.py", "MESSAGGI").values(), _tabella("conferme.py", "TROPPO_PRESTO")]:
        aggiungi(s)
    # Le pagine piccole scritte dal server («Ci sei quasi», «Jack funziona.», «Non collegato»): titolo e testo.
    for f in sorted((RADICE / "app").glob("rotte_*.py")) + [RADICE / "app/main.py", RADICE / "app/alexa.py"]:
        for s in _pagine_piccole(f.read_text(encoding="utf-8")):
            aggiungi(s)
    for s in [*(v[1] for v in _tabella("rotte_gestione.py", "_STATO_PUBBLICO")), "Funziona"]:
        aggiungi(s)
    # L'elenco delle app da collegare: fino al 25/12/2026 descrizioni e categorie restavano in italiano in tutte le lingue.
    app, categorie = catalogo_app()
    for s in [*(x for _, frasi in app for x in frasi), *(x for c in categorie for x in c[:2])]:
        aggiungi(s)
    # I nomi delle due chat che ogni Team ha da subito: li scrive il server (app/team_chat.py).
    for s in ("Tutto il Team", "Bacheca"):
        aggiungi(s)
    # La guida che mostra dove cliccare: le nuvolette nei siti e che cosa dice Jack in chat (guida.py), le icone (guida_strade.py), i posti di Jack (guida_pulsanti.py).
    for s in _guida():
        aggiungi(s)
    # Le risposte del PC che nominano uno strumento («usa pc_finestre») le legge solo il modello, mai l'utente.
    return sorted(s for s in trovate if not re.search(r"\bpc_[a-z]+|\besegui_comando\b", s))


def catalogo_app() -> tuple[list[tuple[str, list[str]]], list[tuple[str, str]]]:
    """L'elenco dei Connettori: [(app, [descrizione, cosa sa fare...])] e [(titolo, linguetta)], scritti come li manda connettori.catalogo()."""
    import ast
    app, categorie = [], []
    for f in ("connettori.py", "catalogo_app.py"):
        for n in ast.walk(ast.parse((RADICE / "app" / f).read_text(encoding="utf-8"))):
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "CATEGORIE":
                categorie = [(t.replace("'", "’"), b) for t, b, _ in ast.literal_eval(n.value)]
            if isinstance(n, ast.Dict):
                d = {k.value: v for k, v in zip(n.keys, n.values) if isinstance(k, ast.Constant) and k.value in ("nome", "descr", "sa")}
                if "nome" in d and isinstance(d.get("descr"), ast.Constant):
                    frasi = [ast.literal_eval(d["descr"]), *(ast.literal_eval(d["sa"]) if "sa" in d else [])]
                    app.append((ast.literal_eval(d["nome"]), [x.replace("'", "’") for x in frasi]))
    if len(app) < 200 or not categorie:
        raise SystemExit("L'elenco dei Connettori non si legge piu': aggiorna catalogo_app() in scripts/estrai_frasi.py")
    return app, categorie


def _accesso(codice: str) -> set[str]:
    """Le frasi scritte dentro _pagina_accesso(modo, "errore", ..., ok="avviso"), anche quando ne sceglie una tra due."""
    import ast
    fuori: set[str] = set()
    for n in ast.walk(ast.parse(codice)):
        if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_pagina_accesso":
            for a in [*n.args[1:], *(k.value for k in n.keywords if k.arg in ("errore", "ok"))]:
                for v in (a.body, a.orelse) if isinstance(a, ast.IfExp) else (a,):
                    if isinstance(v, ast.JoinedStr):
                        fuori.add("".join(x.value if isinstance(x, ast.Constant) else "{}" for x in v.values))
                    elif isinstance(v, ast.Constant) and isinstance(v.value, str):
                        fuori.add(v.value)
    return fuori


def _pagine_piccole(codice: str) -> set[str]:
    """I testi delle funzioni che chiamano pagina_piccola(titolo, corpo): i pezzi fra un tag e l'altro, con {} dove il server mette un valore."""
    import ast
    fuori: set[str] = set()
    for funzione in ast.walk(ast.parse(codice)):
        if not isinstance(funzione, (ast.FunctionDef, ast.AsyncFunctionDef)) or not any(
                isinstance(n, ast.Call) and getattr(n.func, "id", "") == "pagina_piccola" for n in ast.walk(funzione)):
            continue
        interi, dentro = [], set()
        for n in ast.walk(funzione):
            if isinstance(n, ast.JoinedStr):
                interi.append("".join(v.value if isinstance(v, ast.Constant) else "{}" for v in n.values))
                dentro |= {id(v) for v in n.values}
        interi += [n.value for n in ast.walk(funzione) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in dentro
                   and n.value != ast.get_docstring(funzione, clean=False)]
        for testo in interi:
            fuori |= {p.strip() for p in re.split(r"<[^>]*>", testo) if " " in p.strip()}
    return {s for s in fuori if not re.search(r"[<>=]|Internal Server", s)}


def _guida() -> set[str]:
    import ast
    fuori = {*_tabella("guida.py", "FRASI").values(), *_tabella("guida.py", "DICE").values(), *(_tabella("guida.py", n) for n in ("MOSTRAMI", "RIPRENDI", "NON_ORA", "NESSUNA"))}
    fuori |= {x for coppia in _tabella("guida.py", "IN_CHAT").values() for x in coppia}
    fuori |= {*_tabella("tocca_a_te.py", "_DA_DIRE").values(), *(_tabella("tocca_a_te.py", n) for n in ("FATTO", "NON_ADESSO", "ANCORA", "_ALTRO_DA_DIRE", "_E_POI", "_E_POI_AL_PC", "ASPETTO", "NELLA_PAGINA"))}
    fuori |= {v[1] for v in _tabella("guida_strade.py", "ICONE")}
    fuori |= {*_tabella("guida_pulsanti.py", "PAROLE").values(), *_tabella("guida_pulsanti.py", "ALTRIMENTI").values(), _tabella("guida_pulsanti.py", "SEGUI"), _tabella("guida_pulsanti.py", "VUOI"), "Si cambia da qui"}
    albero = ast.parse((RADICE / "app/guida_pulsanti.py").read_text(encoding="utf-8"))
    fisse = {n.targets[0].id: n.value.value for n in albero.body if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and isinstance(n.targets[0], ast.Name)}

    def testo(n) -> str:   # "…" oppure _SUE + "…"
        if isinstance(n, ast.BinOp):
            return testo(n.left) + testo(n.right)
        return fisse.get(n.id, "") if isinstance(n, ast.Name) else n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else ""
    quali = {"Posto": (2,), "Passo": (1, 2), "_in": (1, 2), "_riga": (1, 2), "_gruppo": (1,), "_azione": ()}
    for n in ast.walk(albero):
        if isinstance(n, ast.Call) and (posti := quali.get(getattr(n.func, "id", ""))) is not None:
            fuori |= {testo(a) for i, a in enumerate(n.args) if i in posti} | {testo(k.value) for k in n.keywords if k.arg in ("testo", "perche", "dice")}
    return {s for s in fuori if s}


def _domande(codice: str) -> set[str]:
    """Le domande coi pulsanti che Jack fa mentre lavora (attese.py: la qualita' di un disegno): titolo, nota e risposte."""
    import ast
    fuori: set[str] = set()
    for n in ast.walk(ast.parse(codice)):
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "_OPZIONI":
            for voce in ast.literal_eval(n.value):
                fuori.update(voce[1:])  # la prima e' il valore («alto»), non si legge
        elif isinstance(n, ast.Dict):
            fuori.update(v.value for k, v in zip(n.keys, n.values) if isinstance(k, ast.Constant) and k.value in ("titolo", "nota")
                         and isinstance(v, ast.Constant) and isinstance(v.value, str))
    return fuori


def _tabella(file: str, nome: str) -> dict:
    """Una tabella di frasi scritta in un file dell'app (nome = {...}), letta senza avviare l'app."""
    import ast
    for n in ast.parse((RADICE / "app" / file).read_text(encoding="utf-8")).body:
        if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == nome for t in n.targets):
            return ast.literal_eval(n.value)
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Tuple) and nome in (insieme := [getattr(x, "id", "") for t in n.targets if isinstance(t, ast.Tuple) for x in t.elts]):   # A, B = "…", "…"
            return ast.literal_eval(n.value.elts[insieme.index(nome)])
    raise SystemExit(f"{nome} non c'e' piu' in app/{file}: aggiorna scripts/estrai_frasi.py")


def _stati(codice: str) -> set[str]:
    """Quello che Jack scrive mentre lavora («Cerco sul web…», «Apro Paint»): prima non si traduceva mai. Sono gli
    _evento("stato", …), quello che dice avanza(…), i testi di etichetta_passo e le tabelle che usa. (Un nome in fondo tra
    virgolette, «Preparo il percorso «stazione»», non serve qui: lo stacca lingua.js.)"""
    import ast
    fuori: set[str] = set()

    def testo(n) -> str | None:
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            return n.value
        if isinstance(n, ast.JoinedStr):
            return "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in n.values)
        return None

    def prendi(n) -> None:
        """I testi interi che possono uscire da qui, non i pezzi (chiavi, nomi degli argomenti)."""
        t = testo(n)
        if t is not None:
            if re.match(r"[A-ZÀ-Ý]", t) and not re.fullmatch(r"\W*\{\}\W*", t):
                fuori.add(t)
        elif isinstance(n, ast.IfExp):
            prendi(n.body), prendi(n.orelse)
        elif isinstance(n, ast.Dict):
            for v in n.values:
                prendi(v)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get":
            prendi(n.func.value)
            for v in n.args[1:]:
                prendi(v)
        elif isinstance(n, ast.BoolOp):
            for v in n.values:
                prendi(v)
        elif isinstance(n, ast.BinOp):
            prendi(n.left)
            coda = testo(n.right.body) if isinstance(n.right, ast.IfExp) else testo(n.right)  # «Eseguo {}» + « su {}»
            if testo(n.left) and coda:
                fuori.add(testo(n.left) + coda)

    for n in ast.walk(ast.parse(codice)):
        if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) == "_evento" and len(n.args) > 1 \
                and testo(n.args[0]) == "stato":
            prendi(n.args[1])
        elif isinstance(n, ast.Call) and getattr(n.func, "id", "") == "avanza" and len(n.args) == 1:
            prendi(n.args[0])  # a che punto e' un lavoro lungo sul PC (collegamento_pc.py, disegno.py)
        elif isinstance(n, ast.FunctionDef) and n.name.endswith("etichetta_passo"):
            for r in ast.walk(n):
                if isinstance(r, ast.Return) and r.value is not None:
                    prendi(r.value)
        elif isinstance(n, (ast.Assign, ast.AnnAssign)) and isinstance(n.value, ast.Dict):
            nome = getattr(n.targets[0] if isinstance(n, ast.Assign) else n.target, "id", "")
            if nome in ("_STATO_STRUMENTI", "_COSE_SISTEMA", "_ETICHETTE"):
                prendi(n.value)
                if nome == "_COSE_SISTEMA":  # «Volume su PC1: 30»
                    fuori.update(testo(v) + coda for v in n.value.values if testo(v) for coda in (": {}", " su {}"))
            elif nome == "_ETICHETTE_CODICE":  # «Modifico» + il nome del file
                fuori.update(f"{testo(v)} {{}}" for v in n.value.values if testo(v))
    return fuori


if __name__ == "__main__":
    elenco = frasi()
    USCITA.parent.mkdir(exist_ok=True)
    USCITA.write_text(json.dumps(elenco, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"{len(elenco)} frasi, {sum(map(len, elenco))} caratteri -> {USCITA.relative_to(RADICE)}")
