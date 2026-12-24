"""Che cosa ha gia' funzionato in ogni programma e in ogni sito, su questo PC (23/12/2026).

Jack ricominciava da capo ogni volta: in un programma usato ieri rileggeva tutto e provava un gesto per volta. Adesso alla fine di una
richiesta il PC si segna la strada che ha funzionato («File > Esporta» → riempi «Nome file» → «Salva») e i gesti che li' non fanno niente;
la volta dopo, appena quel programma e' davanti, Jack la riceve insieme all'elenco dei pulsanti e la rifa' in un colpo solo (pc_passi).
E' un suggerimento, non un ordine: ogni gesto resta controllato, e una strada che non torna piu' si dimentica da sola.

Che cosa resta scritto: nomi di pulsanti, menu, schede e campi, in un file su questo PC, separato per account. Mai quello che si scrive
o si legge, le righe degli elenchi (chat, mail, file), i link, le password. Nei programmi e nei siti di messaggi, posta, banche e password, e
nelle finestre in incognito, non si segna niente.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from collections import OrderedDict
from urllib.parse import urlsplit

from . import insieme, pc_pagina

MASSIMO_PROGRAMMI, MASSIMO_STRADE, MASSIMO_PASSI, MASSIMO_VUOTI = 80, 6, 14, 8
DURATA = 200 * 86400   # secondi: quello che non si usa da mesi si butta
_CONTA = {"Button", "SplitButton", "MenuItem", "TabItem", "CheckBox", "RadioButton", "ComboBox", "Edit", "Document", "Slider",
          "pulsante", "scheda", "casella", "scelta", "menu a tendina", "campo di testo", "area di testo", "cursore", "voce di menu"}
_SCHEDE = {"TabItem", "scheda"}
_MAI = re.compile(r"(?i)whatsapp|telegram|signal|messenger|messag|instagram|facebook|linkedin|tinder|skype|teams|slack|discord|zoom|outlook|"
                  r"thunderbird|gmail|mail|posta|pec\.|bank|banca|intesasanpaolo|unicredit|fineco|bper|bnl\.|paypal|revolut|nexi|poste\.it|"
                  r"password|bitwarden|keepass|lastpass|keychain|portachiavi|^jack|jack-ai|^python")
_INCOGNITO = re.compile(r"(?i)inprivate|incognito|navigazione anonima|private browsing|navigazione privata")
_BROWSER = re.compile(r"(?i)^(chrome|msedge|firefox|brave|opera|vivaldi|arc|chromium|safari|google chrome|microsoft edge|google-chrome|brave browser)(\.exe)?$")
# Tanti programmi diversi girano con questi nomi (tutte le app dello Store di Windows, quelle in Java e in Python): li' conta quello scritto nel titolo.
_OSPITE = re.compile(r"(?i)^(applicationframehost|javaw?|python[\w.]*|electron|wine\S*|mmc|mshta|soffice(\.bin)?)(\.exe)?$")
_BARRA = re.compile(r"(?i)indirizz|address|cerca o digita|search or enter|url")
_ANNULLA = re.compile(r"(?i)^(esc|escape|ctrl\+z|cmd\+z|indietro|alt\+(sinistra|left)|back)$")
# «Compila questo campo», «Please fill out this field.»: il pulsante si e' premuto, ma la cosa non e' andata. Il 24/12/2026 la strada di una prenotazione mai partita era stata
# segnata fra quelle che «hanno gia' funzionato».
_RIFIUTATO = re.compile(r"(?i)\bcompila\w* (?:questo|quest[oi]|il|i|tutti)\b|\bobbligator|\bcamp[oi] (?:richiest|mancant|vuot)|\bnon (?:e'|è|sono) (?:valid|corrett)|\bnon valid|\bmancano?\b|"
                        r"seleziona un elemento|\bfill (?:out|in)\b|\brequired\b|\binvalid\b|\bis missing\b|\bplease (?:select|enter|choose|check|tick)|\bremplir\b|\bremplissez|\bobligatoire|"
                        r"\bcompleta este campo|\brellen[ae]|\bobligatori[oa]|\bpreencha|\bobrigat[oó]ri|\bausf(?:u|ü)llen|\bf(?:u|ü)llen sie|\bpflichtfeld|\berrore\b|\berror\b|\bfehler\b|\berreur\b")

_FILE_LOCK = threading.Lock()
_FATTI: OrderedDict[str, dict] = OrderedDict()   # per chat: {"passi": {programma: [passo]}, "vuoto": (programma, elemento, gesto)}
_DETTI: dict[str, set] = {}                      # per chat: i programmi di cui in questa richiesta Jack ha gia' avuto il ricordo


# ------------------------------------------------------------------ dove, e che cosa

def dove(dati: dict | None) -> str:
    """Di quale programma o sito e' quello che si e' appena letto: «excel.exe», «sito trenitalia.com». "" = li' non si ricorda niente."""
    if not dati or _INCOGNITO.search(str(dati.get("finestra") or "")):
        return ""
    indirizzo, programma = str(dati.get("url") or ""), str(dati.get("app") or "").strip().lower()
    if not indirizzo and _BROWSER.match(programma):  # il browser dell'utente: conta il sito che c'e' dentro
        indirizzo = next((str(e.get("v") or "") for e in dati.get("elementi") or [] if e.get("t") == "Edit" and _BARRA.search(str(e.get("n") or ""))), "")
        if not indirizzo:
            return ""
    if indirizzo:
        sito = (urlsplit(indirizzo if "://" in indirizzo else "https://" + indirizzo.split(" ")[0]).hostname or "").removeprefix("www.")
        programma = f"sito {sito}" if "." in sito or sito == "localhost" else ""
    elif _OSPITE.match(programma):
        pezzi = [p for p in re.split(r"\s+[-\u2013\u2014|]\s+", str(dati.get("finestra") or "").strip().lower()) if p and p != programma]
        if pezzi and 2 < len(pezzi[-1]) <= 40 and not re.search(r"@|\d|[\\/]", pezzi[-1]):
            programma = pezzi[-1]
    return "" if not programma or _MAI.search(programma.removeprefix("sito ")) else programma


def _nome(e: dict) -> str:
    """Il nome, se si puo' segnare: quello di un comando, non un contenuto."""
    n = pc_pagina.corto(e.get("n")) and " ".join(str(e.get("n") or "").split("\t")[0].split())
    return n if n and len(n) <= 60 and e.get("t") in _CONTA and not re.search(r"@|\d{4}|://", n) else ""


def _passo(gesto: str, a: dict, e: dict | None) -> dict | None:
    """Un gesto detto in breve, senza quello che ci si scrive. None = non dice niente a chi lo rilegge (un punto, uno scorrimento)."""
    if gesto in ("tasti", "premi_tasti"):
        tasti = re.sub(r"\s+", "", str(a.get("tasti") or "").lower())
        return {"k": "tasti", "d": f"tasti {tasti}", "n": tasti} if tasti else None
    if gesto == "menu":
        via = " > ".join(e["via"])
        return {"k": "menu", "d": f"«{via}»", "n": via}
    n = _nome(e or {})
    if not n:
        return None
    if gesto in ("scrivi", "scrivi_testo"):
        scelta = e["t"] in ("ComboBox", "menu a tendina")
        return {"k": "scegli" if scelta else "scrivi", "d": f"«{n}»", "n": n, "invio": bool(a.get("invio"))}
    destro = str(a.get("tasto") or "").lower().startswith("destr")
    return {"k": "doppio" if a.get("doppio") else "destro" if destro else "scheda" if e["t"] in _SCHEDE else "clicca", "d": f"«{n}»", "n": n}


_COME = {"clicca": "", "scheda": "", "menu": "", "tasti": "", "doppio": "doppio clic su ", "destro": "clic destro su ", "scegli": "scegli in ", "scrivi": "riempi "}


def _detto(passi: list[dict]) -> str:
    """«File > Esporta» → riempi «Nome file», «Cartella» → «Salva»."""
    pezzi, ultimo = [], ""
    for p in passi:
        if p["k"] == ultimo and p["k"] in ("scrivi", "scegli"):
            pezzi[-1] += ", " + p["d"]
        else:
            pezzi.append(_COME[p["k"]] + p["d"])
        ultimo = p["k"]
        if p.get("invio"):
            pezzi[-1] += " e invio"
            ultimo = ""
    return " → ".join(pezzi)


# ------------------------------------------------------------------ mentre si lavora

def _qui() -> dict:
    chat = insieme.chat_adesso() or ""
    if chat not in _FATTI:
        _FATTI[chat] = {"passi": {}, "vuoto": None, "vuoti": {}, "rifiutate": set()}
        while len(_FATTI) > 50:
            _DETTI.pop(_FATTI.popitem(last=False)[0], None)
    return _FATTI[chat]


def segna(gesto: str, a: dict, giudizio: dict, dati: dict | None) -> None:
    """Un gesto appena fatto e controllato («dati»: la finestra o la pagina com'era prima del gesto)."""
    try:
        chi, e = dove(dati), a.get("_elemento")
        if not chi or a.get("manda_a") or a.get("confermato"):
            return
        fatti, passo = _qui(), _passo("menu" if e and e.get("via") else gesto, a, e)
        if giudizio.get("a_vuoto"):
            fatti["vuoto"] = (chi, passo) if passo else None
            return
        if giudizio.get("effetto") != "cambiato" or giudizio.get("atteso") is False:
            return
        if _RIFIUTATO.search(str(giudizio.get("detto") or "")):
            fatti["rifiutate"].add(chi)   # finche' un altro pulsante non va bene, questa non e' una strada che funziona
            return
        if passo and passo["k"] not in ("scrivi", "scegli"):
            fatti["rifiutate"].discard(chi)
        passi = fatti["passi"].setdefault(chi, [])
        if passo is None:
            return
        era, fatti["vuoto"] = fatti["vuoto"], None
        if era and era[0] == chi and era[1]["d"] == passo["d"] and era[1]["k"] != passo["k"]:
            fatti["vuoti"].setdefault(chi, {})[_detto([era[1]])] = _detto([passo])
        if passo["k"] == "tasti" and _ANNULLA.match(passo["n"]):  # un passo tornato indietro non fa parte della strada
            if passi:
                passi.pop()
            return
        if passi and (passi[-1]["k"] == passo["k"] == "scheda" or passi[-1] == passo):
            passi.pop()  # due schede di fila: contava la seconda
        passi.append(passo)
        del passi[:-3 * MASSIMO_PASSI]
    except Exception:  # noqa: BLE001 - ricordare e' un di piu': non deve mai rovinare un gesto riuscito
        pass


def butta() -> None:
    """L'utente ha premuto «Ferma»: quella non era la strada giusta."""
    chat = insieme.chat_adesso() or ""
    _FATTI.pop(chat, None)
    _DETTI.pop(chat, None)


def finito() -> None:
    """La richiesta e' finita: le strade che hanno funzionato si scrivono."""
    chat = insieme.chat_adesso() or ""
    fatti = _FATTI.pop(chat, None)
    _DETTI.pop(chat, None)
    try:
        nuove = {chi: passi for chi, passi in (fatti or {"passi": {}})["passi"].items() if 2 <= len(passi) <= MASSIMO_PASSI * 2 and chi not in fatti["rifiutate"]}
        vuoti = (fatti or {}).get("vuoti") or {}
        if not nuove and not vuoti:
            return
        with _FILE_LOCK:
            tutto = _leggi()
            suoi, ora = tutto.setdefault(_conto(), {}), time.time()
            for chi in {*nuove, *vuoti}:
                r = suoi.setdefault(chi, {"strade": [], "vuoti": {}})
                r["quando"] = ora
                if chi in nuove:
                    detto = _detto(nuove[chi])
                    uguale = next((s for s in r["strade"] if s["detto"] == detto), None)
                    if uguale:
                        uguale.update(volte=uguale["volte"] + 1, quando=ora, mancata=0)
                    else:
                        r["strade"].append({"detto": detto, "nomi": [p["n"] for p in nuove[chi]], "volte": 1, "quando": ora, "mancata": 0})
                    r["strade"] = sorted(r["strade"], key=lambda s: (-min(s["volte"], 5), -s["quando"]))[:MASSIMO_STRADE]
                    if detto not in [s["detto"] for s in r["strade"]]:  # l'ultima imparata resta sempre
                        r["strade"][-1] = {"detto": detto, "nomi": [p["n"] for p in nuove[chi]], "volte": 1, "quando": ora, "mancata": 0}
                r["vuoti"] = dict(list({**r["vuoti"], **vuoti.get(chi, {})}.items())[-MASSIMO_VUOTI:])
            for chi in [c for c, r in suoi.items() if ora - r.get("quando", 0) > DURATA]:
                del suoi[chi]
            for chi in sorted(suoi, key=lambda c: suoi[c]["quando"])[:max(0, len(suoi) - MASSIMO_PROGRAMMI)]:
                del suoi[chi]
            _scrivi(tutto)
    except Exception:  # noqa: BLE001 - disco pieno, file rovinato: la prossima volta si rilegge tutto, come prima
        pass


def non_c_e(nome, dati: dict | None) -> None:
    """Un comando che non si trova piu': dopo due volte le strade che ci passavano si dimenticano."""
    try:
        chi, cercato = dove(dati), pc_pagina.corto(pc_pagina.nome_pulito(nome))
        if not chi or len(cercato) < 2:
            return
        with _FILE_LOCK:
            tutto = _leggi()
            r = tutto.get(_conto(), {}).get(chi)
            colpite = [s for s in (r or {}).get("strade", []) if cercato in map(pc_pagina.corto, s["nomi"])]
            for s in colpite:
                s["mancata"] = s.get("mancata", 0) + 1
            if colpite:
                r["strade"] = [s for s in r["strade"] if s["mancata"] < 2]
                _scrivi(tutto)
    except Exception:  # noqa: BLE001
        pass


# ------------------------------------------------------------------ raccontarlo a Jack

TESTA = "RICORDO"


def racconta(dati: dict | None) -> str:
    """Le strade gia' fatte nel programma o nel sito davanti, una volta sola per richiesta."""
    try:
        chi, chat = dove(dati), insieme.chat_adesso() or ""
        if not chi or chi in _DETTI.setdefault(chat, set()):
            return ""
        _DETTI[chat].add(chi)
        r = _leggi().get(_conto(), {}).get(chi)
        if not r or not (r["strade"] or r["vuoti"]):
            return ""
        righe = [f"- {s['detto']}" + (f" ({s['volte']} volte)" if s["volte"] > 1 else "") for s in r["strade"][:4]]
        righe += [f"- {era} qui non fa niente: funziona {ora}" for era, ora in list(r["vuoti"].items())[-3:]]
        return (f"\n\n{TESTA}: su questo PC, in «{chi.removeprefix('sito ').removesuffix('.exe')}», queste strade hanno gia' funzionato. Se una e' quella che ti serve "
                "falla tutta insieme con pc_passi (i nomi possono essere cambiati: ci si ferma da soli), se no ignorale:\n" + "\n".join(righe)[:900])
    except Exception:  # noqa: BLE001
        return ""


# ------------------------------------------------------------------ il file

def _file():
    from .pc_strumenti import cartella_dati
    return cartella_dati() / "programmi_ricordati.json"


def _leggi() -> dict:
    try:
        dati = json.loads(_file().read_text(encoding="utf-8"))
        return dati if isinstance(dati, dict) else {}
    except (OSError, ValueError):
        return {}


def _scrivi(tutto: dict) -> None:
    f = _file()
    f.parent.mkdir(parents=True, exist_ok=True)
    provvisorio = f.with_suffix(".nuovo")
    provvisorio.write_text(json.dumps(tutto, ensure_ascii=False), encoding="utf-8")
    provvisorio.replace(f)


def _impronta(utente: str) -> str:
    return hashlib.sha256(utente.encode()).hexdigest()[:16] if utente else "qui"


def _conto() -> str:
    """L'account a cui e' collegato il PC adesso: quello che impara Jack con uno non lo racconta a un altro."""
    from . import agente_pc
    try:
        return _impronta(agente_pc.utente_del_codice((agente_pc.leggi_config() or {}).get("codice") or ""))
    except Exception:  # noqa: BLE001 - non collegato (le prove): un posto solo
        return "qui"


def cancella(utente: str) -> None:
    """«Scollega per sempre»: quello che si era imparato con quell'account se ne va."""
    try:
        with _FILE_LOCK:
            tutto = _leggi()
            if tutto.pop(_impronta(utente), None) is not None:
                _scrivi(tutto)
    except OSError:
        pass
