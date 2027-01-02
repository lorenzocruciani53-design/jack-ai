"""«La classifica corretta è: 12 punti Officina Tozzi…», e il programma non l'aveva mai lanciato (1/1/2027).

Provando Jack Code con un'AI vera: il programma del torneo riscritto, e sotto una classifica inventata, con i punti sbagliati. Due cose che si vedono dal codice e dai passi, senza chiederle a un'AI:
- manca():   ha cambiato un programma che si lancia con un comando detto dall'utente (o scritto nel LEGGIMI), e dopo l'ultima modifica nessuno l'ha lanciato: una volta sola glielo si fa lanciare, prima di rispondere;
- chiave():  legge da una riga «gol_giocati», e in tutta la cartella quel campo non esiste: le altre chiavi della stessa riga sì.
Se l'utente il programma non lo vuole lanciato, se manda posta, cancella file, riscrive i dati che legge o non finisce da solo, se quel programma non l'ha letto, se non si capisce: niente. Solo regole, sta sul server."""
from __future__ import annotations

import ast
import itertools
import json
import re

from . import per_intero

_I = re.IGNORECASE
_NUMERI = re.compile(r"(?m)^ {0,8}\d{1,6}\| ?")
_ANDATA_MALE = re.compile(r"\s{0,3}(?:NON\b|Non |Errore|ERRORE|Il PC|Rifiutat|L'utente ha detto)")
# «si lancia con python classifica.py», «lo avvio con: node conta.js». Dopo il nome solo quello che e' un dato: di «python conta.py mi dà errore» il comando e' python conta.py
_COMANDO = re.compile(r"(?<![\w/.-])((?:python3?|py|node|ruby|php|lua|bash|go run)\s{1,2}(?:[\w./\\-]{1,80}[/\\])?([\w-]{1,60}\.(?:py|js|mjs|rb|php|lua|sh|go)))(?=((?:[ ]{1,2}[\w./=:-]{1,60}){0,8}))", _I)
_UN_DATO = re.compile(r"(?=[^\s]*[\d=/_])[\w./=:-]+|--?[a-z][\w=.-]*|[A-ZÀ-Ý]\w+|[\w-]+\.\w{2,4}")
# quello che fa qualcosa fuori dal computer, o ai file, o non finisce da solo: non si lancia per prova
_MEGLIO_DI_NO = re.compile(r"\bsmtplib\b|\byagmail\b|\bnodemailer\b|(?<![\w.$>])mail\s?\(|\b(?:requests|httpx|axios|session|sess|client|s)\.(?:post|put|delete|patch)\s?\(|\burlopen\s?\(|\bmethod\s?[:=]\s?[\"'](?:POST|PUT|DELETE|PATCH)\b|\bos\.(?:remove|unlink|rmdir|removedirs|system|kill|rename|renames|replace|startfile|popen)\b|\bshutil\.(?:rmtree|move)\b|"
                           r"\b(?:unlink|rm|rmdir|execFile|spawn)(?:Sync)?\s?\(|\brenameSync\b|\bexecSync\b|\bsubprocess\b|\bsend2trash\b|\bPath\([^()\n]{0,80}\)\.(?:rename|replace)\(|\bwebbrowser\b|\bpyautogui\b|\bpywhatkit\b|\bselenium\b|\bplaywright\b|\btwilio\b|\btelegram\b|\bwin32print\b|\bmsvcrt\b|\bgspread\b|\b(?:psycopg2?|pymysql|mysql|pymongo)\b|"
                           r"(?i:\b(?:delete from|drop table|truncate table|insert into|alter table)\b|\bupdate \w{1,40} set\b)|(?m:^[ \t]{0,8}(?:sudo )?(?:rm|mv|dd|shutdown|reboot|kill|curl|wget|ssh|scp|rsync) \S)|"
                           r"\bserve_forever\b|\bapp\.run\b|\bmainloop\b|\brun_pending\b|\b(?:tkinter|pygame|turtle|curses|flask|uvicorn|streamlit|gradio)\b|\blisten\s{0,3}\(|\bsetInterval\b")
_SENZA_FINE = re.compile(r"\bwhile\s?\(?\s?(?:True|true|1)\b|\bfor\s?\(\s?;\s?;")
_CHIEDE_DATI = re.compile(r"(?<![\w.])input\s?\(|\bsys\.stdin\b|\breadline\b|\bgets\b|\brl\.question\b")
# dove legge e dove scrive: se e' lo stesso posto, lanciarlo «per prova» cambia i dati veri («python noleggio.py rientro» segna un rientro che non c'e' stato)
_APRE = re.compile(r"\bopen\(\s?([^,()\n]{1,80}(?:\([^()\n]{0,40}\))?)\s?(?:,\s?(?:mode\s?=\s?)?[\"']([rwaxbt+]{1,3})[\"'])?")
_LEGGE_SCRIVE = re.compile(r"(?<![\w.])([\w.]{1,60})\.(read_text|read_bytes|write_text|write_bytes)\(|\b(load_workbook|read_csv|read_excel|read_json|readFileSync|writeFileSync|appendFileSync|readFile|writeFile|appendFile|to_csv|to_excel|to_json|save)\(\s?([^,()\n]{1,80})")
_NON_LANCIARLO = re.compile(r"\b(?:non|nicht|no lo|não)\s{1,3}(?:(?:l[oa]|devi|dovete|serve|voglio|che|tu|stare a)\s{1,3}){0,4}(?:lanci(?:ar\w*|are|a)?|esegu(?:ir\w*|i|a|ire)|avvi(?:ar\w*|a|are)?|prov(?:ar\w*|i)|far(?:lo|la)? (?:partire|girare)|starten)\b|\bsenza\s{1,3}(?:lanciar|eseguir|avviar|provar|farlo (?:partire|girare))\w*|"
                            r"\b(?:don['’]?t|do not|without)\s{1,3}(?:run|execut|launch|start|test)\w*|\b(?:l[oa]|poi)\s{1,3}(?:l[oa]\s{1,3})?(?:lancio|provo|avvio|eseguo|faccio(?:\s{1,3}(?:girare|partire))?)\s{1,3}io\b|\bci penso io a\s{1,3}(?:lanci|prov|esegu|avvi)\w*|\bse l[oa] (?:lanci|avvii|provi|esegui)\b", _I)
_PROGRAMMI = (".py", ".js", ".mjs", ".rb", ".php", ".lua", ".go", ".sh")


def _passi(stato: dict) -> list[tuple[str, dict, str]]:
    esiti = {m.get("tool_call_id"): str(per_intero.di(m.get("content")) or "") for m in stato.get("messages") or [] if m.get("role") == "tool"}
    fuori = []
    for m in stato.get("messages") or []:
        for c in m.get("tool_calls") or []:
            f = c.get("function") or {}
            if c.get("id") not in esiti:
                continue
            try:
                a = f.get("arguments")
                a = a if isinstance(a, dict) else json.loads(a or "{}")
            except (ValueError, TypeError, RecursionError):
                a = {}
            fuori.append((str(f.get("name") or ""), a if isinstance(a, dict) else {}, esiti[c["id"]]))
    return fuori


_A_META = re.compile(r"\A[^\n]{1,600}\), righe \d{1,9}-\d{1,9}:|\n… \((?:troppo lungo|file lungo)")


def _letti_a_meta(passi: list) -> set[str]:
    """I file di cui si e' visto solo un pezzo."""
    fuori: set[str] = set()
    for s, a, e in passi:
        p = str(a.get("percorso") or "").replace("\\", "/")
        if not p or _ANDATA_MALE.match(e):
            continue
        if s == "leggi_file" and _A_META.search(e):
            fuori.add(p)
        elif s == "scrivi_file" or s == "leggi_file" and "\n" in e.strip():   # «ce l'hai gia' qui sopra» non lo fa diventare intero
            fuori.discard(p)
    return fuori


def _testi(passi: list, com_erano: dict | None = None) -> dict[str, str]:
    """{percorso: l'ultimo testo che se ne sa}: letto per intero, scritto, o con la modifica dentro. com_erano: i file come stavano prima, per chi li cambia senza rileggerli."""
    fuori: dict[str, str] = {}
    for s, a, e in passi:
        p = str(a.get("percorso") or "").replace("\\", "/")
        if not p or _ANDATA_MALE.match(e):
            continue
        if s == "leggi_file" and p in fuori and "\n" not in e.strip():   # «ce l'hai gia' qui sopra»: il testo e' quello di prima, non vuoto (1/1/2027)
            continue
        if s == "leggi_file":
            letto = _NUMERI.sub("", e.partition("\n")[2])
            fuori[p] = fuori.get(p, "") + "\n" + letto if _A_META.search(e) else letto
        elif s == "scrivi_file":
            fuori[p] = str(a.get("contenuto") or "")
        elif s == "elimina_file":
            fuori.pop(p, None)
        elif s == "ripristina_file":
            if com_erano and p in com_erano:
                fuori[p] = com_erano[p]
            else:
                fuori.pop(p, None)
        elif s == "modifica_file":
            if p not in fuori and com_erano and p in com_erano:
                fuori[p] = com_erano[p]
            vecchio, nuovo = str(a.get("vecchio") or ""), str(a.get("nuovo") or "")
            fuori[p] = fuori[p].replace(vecchio, nuovo) if vecchio and vecchio in fuori.get(p, "") else fuori.get(p, "") + "\n" + nuovo
    return fuori


def _come(chiesto: str, testi: dict[str, str]) -> tuple[str, str]:
    """(il comando intero, il file) che ha detto l'utente, o che sta scritto nel LEGGIMI."""
    for t in (chiesto, *(t for p, t in testi.items() if re.search(r"(?i)(?:leggimi|readme)[^/]{0,12}$", p))):
        trovati: dict[str, tuple[str, str]] = {}
        for m in _COMANDO.finditer(t[:20_000]):
            dati = list(itertools.takewhile(_UN_DATO.fullmatch, m[3].split()))
            uno = (" ".join([*m[1].split(), *dati]).rstrip(".:-"), m[2])
            if len(uno[0]) >= len(trovati.get(m[2].lower(), ("", ""))[0]):
                trovati[m[2].lower()] = uno
        if len(trovati) == 1:
            return next(iter(trovati.values()))
        if trovati:
            return "", ""
    return "", ""


def _cambia_i_suoi_dati(programmi: list[str]) -> bool:
    """Scrive dove legge, o aggiunge in fondo a un file: un registro, un archivio. Lanciarlo per prova lo cambia davvero."""
    letti, scritti = set(), set()
    for t in programmi:
        for m in itertools.islice(_APRE.finditer(t[:200_000]), 400):
            modo, dove = m[2] or "r", re.sub(r"\s", "", m[1])
            if "a" in modo or "+" in modo:
                return True
            (scritti if "w" in modo or "x" in modo else letti).add(dove)
        for m in itertools.islice(_LEGGE_SCRIVE.finditer(t[:200_000]), 400):
            che, dove = m[2] or m[3], re.sub(r"\s", "", m[1] or m[4] or "")
            if che.startswith("append"):
                return True
            (letti if che.startswith(("read", "load")) else scritti).add(dove)
    return bool((letti & scritti) - {""})


def _chiavi(albero) -> dict[str, set[str]]:
    """{variabile: le chiavi che ne legge}: p["casa"], p.get("gol_casa")."""
    fuori: dict[str, set[str]] = {}
    for n in ast.walk(albero):
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str) and isinstance(n.ctx, ast.Load):
            fuori.setdefault(n.value.id, set()).add(n.slice.value)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get" and isinstance(n.func.value, ast.Name) and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str) and len(n.args) < 2:   # get("nota", ""): che possa mancare lo sa gia'
            fuori.setdefault(n.func.value.id, set()).add(n.args[0].value)
    return fuori


_DATI_DA_FUORI = re.compile(r"\bDictReader\b|\bjson\.loads?\b|\bread_(?:csv|excel|json)\b|\bload_workbook\b|\.json\(\)|\bsqlite3\b|\byaml\b|\btomllib\b")
_UN_FILE_DI_DATI = re.compile(r"[\"']([\w -]{1,80}\.(?:csv|json|xlsx|db|sqlite3?|ya?ml|toml))[\"']", _I)


def chiave(passi: list, chiesto: str = "") -> tuple[str, str, list[str]] | None:
    """(file, la chiave che non esiste, le altre della stessa riga). None = va bene, o non si sa."""
    testi = _testi(passi)
    letti, programmi = {q.rsplit("/", 1)[-1].lower() for q in testi}, [t[:200_000] for p, t in testi.items() if p.lower().endswith(_PROGRAMMI)]
    if _letti_a_meta(passi) or any(map(_DATI_DA_FUORI.search, programmi)) and any(d.lower() not in letti for t in programmi for d in _UN_FILE_DI_DATI.findall(t)):   # i nomi delle colonne stanno in un file che non ha letto, o non tutto
        return None
    cambiati = [str(a.get("percorso") or "").replace("\\", "/") for s, a, e in passi if s in ("scrivi_file", "modifica_file") and not _ANDATA_MALE.match(e)]
    for p in dict.fromkeys(reversed(cambiati)):
        if not p.lower().endswith(".py") or p not in testi:
            continue
        try:
            albero = ast.parse(testi[p])
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            continue
        altrove = "\n".join([t for q, t in testi.items() if q != p])
        scritte = {c.value for n in ast.walk(albero) if isinstance(n, ast.Dict) for c in n.keys if isinstance(c, ast.Constant) and isinstance(c.value, str)}
        scritte |= {n.slice.value for n in ast.walk(albero) if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str)}
        scritte |= {c.arg for n in ast.walk(albero) if isinstance(n, ast.Call) for c in n.keywords if c.arg}
        for _nome, chiavi in _chiavi(albero).items():
            note = {k for k in chiavi if k in scritte or re.search(rf"(?<!\w){re.escape(k)}(?!\w)", altrove)}
            mai = [k for k in sorted(chiavi - note) if re.fullmatch(r"\w{3,40}", k) and testi[p].count(k) == len(re.findall(rf"""(?:\[|get\()\s?["']{re.escape(k)}["']""", testi[p])) and not re.search(rf"(?<!\w){re.escape(k)}(?!\w)", chiesto)]
            if len(note) >= 2 and len(mai) == 1:
                return p, mai[0], sorted(note)
    return None


def manca(stato: dict, risposta) -> str:
    """Sta per rispondere, e il programma che ha cambiato non l'ha provato nessuno. "" = va bene, o non si sa."""
    if not isinstance(risposta, str) or not risposta.strip() or "esegui_comando" not in (stato.get("nomi_attivi") or ()) or stato.get("mai_provato_detto") and stato.get("chiave_detta"):
        return ""
    passi = _passi(stato)
    scritti = [(i, str(a.get("percorso") or "").replace("\\", "/")) for i, (s, a, e) in enumerate(passi) if s in ("scrivi_file", "modifica_file") and not _ANDATA_MALE.match(e) and str(a.get("percorso") or "").lower().endswith(_PROGRAMMI)]
    if not scritti:
        return ""
    from . import estranei
    chiesto = str(estranei.intera(stato) or stato.get("chiesto") or "")[:12_000]
    if not stato.get("chiave_detta") and (no := chiave(passi, chiesto)):
        stato["chiave_detta"] = True
        return (f"(Controllo automatico di Jack, non dell'utente) In «{no[0]}» leggi il campo «{no[1]}», ma in questa cartella non lo scrive nessuno: le righe hanno {', '.join(f'«{k}»' for k in no[2][:8])}. Cosi' e' sempre vuoto, e la condizione che lo usa non fa quello che "
                "credi. Guarda da dove arrivano quei dati (anche il file che li legge), correggi, poi lancia il programma e controlla il risultato coi dati veri. Rispondi solo dopo, raccontando tutto quello che hai fatto.")
    if stato.get("mai_provato_detto") or re.sub(r"(?s)```suggerimenti\b.*?(?:```|\Z)", "", risposta).rstrip(" *_)»\"\n").endswith("?") or "```scelta" in risposta or _NON_LANCIARLO.search(chiesto):
        return ""
    ultimo = scritti[-1][0]
    if any(s in ("esegui_comando", "pc_comando") for s, _a, _e in passi[ultimo + 1:]):
        return ""
    testi = _testi(passi)
    come, file = _come(chiesto, testi)
    if not come or not any(p.rsplit("/", 1)[-1].lower() == file.lower() for p in testi):   # che cosa fa quello che si lancia, non l'ha guardato
        return ""
    programmi = [t[:200_000] for p, t in testi.items() if p.lower().endswith(_PROGRAMMI)]
    if any(_MEGLIO_DI_NO.search(t) or _SENZA_FINE.search(t) and "break" not in t and "exit" not in t for t in programmi) or _cambia_i_suoi_dati(programmi):
        return ""
    chiede = "; quello che il programma chiede di scrivere passaglielo in «ingresso»" if any(map(_CHIEDE_DATI.search, programmi)) else ""
    stato["mai_provato_detto"] = True
    return (f"(Controllo automatico di Jack, non dell'utente) Hai cambiato «{scritti[-1][1]}» e dopo non l'hai lanciato: che cosa esce non lo sai. Lancialo adesso con esegui_comando: «{come}» (se dopo il nome ci vogliono altri dati, mettine di veri, presi da quelli che ci sono{chiede}), e confronta quello che esce coi dati e con quello che ha chiesto "
            "l'utente, una cosa per volta. Se qualcosa non torna correggi e rilancia. Nella risposta il risultato e' solo quello uscito davvero, copiato da li'; la risposta di prima l'utente non l'ha vista, quindi racconta tutto. Se qui non puo' partire (manca una libreria, internet, una chiave) non installare niente: di' che non l'hai potuto provare, e perche'.")
