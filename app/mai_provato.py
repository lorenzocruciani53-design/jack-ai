"""«La classifica corretta è: 12 punti Officina Tozzi…», e il programma non l'aveva mai lanciato (1/1/2027).

Provando Jack Code con un'AI vera: il programma del torneo riscritto, e sotto una classifica inventata, con i punti sbagliati. Due cose che si vedono dal codice e dai passi, senza chiederle a un'AI:
- manca():   ha cambiato un programma che si lancia con un comando detto dall'utente (o scritto nel LEGGIMI), e dopo l'ultima modifica nessuno l'ha lanciato: una volta sola glielo si fa lanciare, prima di rispondere;
- chiave():  legge da una riga «gol_giocati», e in tutta la cartella quel campo non esiste: le altre chiavi della stessa riga sì.
Se l'utente il programma non lo vuole lanciato, se manda posta o cancella file, se non si capisce: niente. Solo regole, sta sul server."""
from __future__ import annotations

import ast
import json
import re

from . import per_intero

_I = re.IGNORECASE
_NUMERI = re.compile(r"(?m)^ {0,8}\d{1,6}\| ?")
_ANDATA_MALE = re.compile(r"\s{0,3}(?:NON\b|Non |Errore|ERRORE|Il PC|Rifiutat|L'utente ha detto)")
# «si lancia con python classifica.py», «lo avvio con: node conta.js»
_COMANDO = re.compile(r"(?<![\w/.-])((?:python3?|py|node|ruby|php|lua|bash|go run)\s{1,2}(?:[\w./\\-]{1,80}[/\\])?([\w-]{1,60}\.(?:py|js|mjs|rb|php|lua|sh|go))(?:[ ]{1,2}(?!(?:ma|per|e|ed|che|pero|però|con|poi|and|but|se|quando|il|la|lo|cioè|cioe|oppure|ovvero|or|dalla|nella|ogni|dove|così|cosi|da|di|in|o)\b)[\w./=:-]{1,60}){0,8})", _I)
# quello che fa qualcosa fuori dal computer, o non finisce da solo: non si lancia per prova
_MEGLIO_DI_NO = re.compile(r"\bsmtplib\b|\brequests\.(?:post|put|delete|patch)\b|\bos\.(?:remove|unlink|rmdir|system|kill)\b|\bshutil\.(?:rmtree|move)\b|\bunlinkSync\b|\brmSync\b|\.unlink\(|\bwebbrowser\b|\bpyautogui\b|\btwilio\b|\btelegram\b|\bwin32print\b|"
                           r"\bserve_forever\b|\bapp\.run\b|\bmainloop\b|\b(?:tkinter|pygame|turtle|curses|flask|uvicorn|streamlit)\b|\blisten\s{0,3}\(|\bsetInterval\b")
_NON_LANCIARLO = re.compile(r"\b(?:non|senza|don['’]?t|do not|nicht|no lo|ne|não)\s{1,3}(?:\w{1,12}\s{1,3}){0,2}(?:lanci|esegu|avvi|far(?:lo|la)? partire|farl[oa] girare|prova(?:rl|re|l)|run\b|execut|starten|lance)\w*|\b(?:l[oa]|poi)\s{1,3}(?:l[oa]\s{1,3})?(?:lancio|provo|avvio|eseguo)\s{1,3}io\b", _I)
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


def _testi(passi: list) -> dict[str, str]:
    """{percorso: l'ultimo testo che se ne sa}: letto per intero, scritto, o con la modifica dentro."""
    fuori: dict[str, str] = {}
    for s, a, e in passi:
        p = str(a.get("percorso") or "").replace("\\", "/")
        if not p or _ANDATA_MALE.match(e):
            continue
        if s == "leggi_file":
            fuori[p] = _NUMERI.sub("", e.partition("\n")[2])
        elif s == "scrivi_file":
            fuori[p] = str(a.get("contenuto") or "")
        elif s == "modifica_file":
            vecchio, nuovo = str(a.get("vecchio") or ""), str(a.get("nuovo") or "")
            fuori[p] = fuori[p].replace(vecchio, nuovo) if vecchio and vecchio in fuori.get(p, "") else fuori.get(p, "") + "\n" + nuovo
    return fuori


def _come(chiesto: str, testi: dict[str, str]) -> tuple[str, str]:
    """(il comando intero, il file) che ha detto l'utente, o che sta scritto nel LEGGIMI."""
    for t in (chiesto, *(t for p, t in testi.items() if re.search(r"(?i)(?:leggimi|readme)[^/]{0,12}$", p))):
        trovati = {m[2].lower(): (" ".join(m[1].split()).rstrip(".:-"), m[2]) for m in _COMANDO.finditer(t[:20_000])}
        if len(trovati) == 1:
            return next(iter(trovati.values()))
        if trovati:
            return "", ""
    return "", ""


def _chiavi(albero) -> dict[str, set[str]]:
    """{variabile: le chiavi che ne legge}: p["casa"], p.get("gol_casa")."""
    fuori: dict[str, set[str]] = {}
    for n in ast.walk(albero):
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str) and isinstance(n.ctx, ast.Load):
            fuori.setdefault(n.value.id, set()).add(n.slice.value)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get" and isinstance(n.func.value, ast.Name) and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
            fuori.setdefault(n.func.value.id, set()).add(n.args[0].value)
    return fuori


def chiave(passi: list, chiesto: str = "") -> tuple[str, str, list[str]] | None:
    """(file, la chiave che non esiste, le altre della stessa riga). None = va bene, o non si sa."""
    testi = _testi(passi)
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
    if stato.get("mai_provato_detto") or risposta.rstrip(" *_)»\"").endswith("?") or _NON_LANCIARLO.search(chiesto):
        return ""
    ultimo = scritti[-1][0]
    if any(s in ("esegui_comando", "pc_comando") for s, _a, _e in passi[ultimo + 1:]):
        return ""
    testi = _testi(passi)
    come, _file = _come(chiesto, testi)
    if not come or any(_MEGLIO_DI_NO.search(t) for p, t in testi.items() if p.lower().endswith(_PROGRAMMI)):
        return ""
    stato["mai_provato_detto"] = True
    return (f"(Controllo automatico di Jack, non dell'utente) Hai cambiato «{scritti[-1][1]}» e dopo non l'hai lanciato: che cosa esce non lo sai. Lancialo adesso con esegui_comando: «{come}» (se dopo il nome ci vogliono altri dati, mettine di veri, presi da quelli che ci sono), e confronta quello che esce coi dati e con quello che ha chiesto "
            "l'utente, una cosa per volta. Se qualcosa non torna correggi e rilancia. Nella risposta il risultato e' solo quello uscito davvero, copiato da li'; la risposta di prima l'utente non l'ha vista, quindi racconta tutto.")
