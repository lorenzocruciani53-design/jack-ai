"""Le abilita' che Jack si costruisce da solo (1/1/2027, idea di Lorenzo: «si adatta a qualsiasi cosa e piano piano le acquisisce»).

Davanti a una cosa che nessuno strumento sa fare, l'AI scrive un programma Python e una prova che ne controlla il risultato (fai_programma).
Il programma gira nel browser di chi ha scritto il messaggio (static/abilita.js), in una cornice isolata e senza rete: il server non lo
esegue mai. Se sbaglia, all'AI torna l'errore e lo corregge; se la prova passa, resta nella libreria di quella persona e la volta dopo
si parte da li'. Una versione nuova prende il posto di quella di prima solo quando la prova e' passata.

La libreria e' di chi l'ha fatta: nessun altro la vede. Nelle chat temporanee e in quelle col PIN non si conserva niente."""
from __future__ import annotations

import ast
import asyncio
import base64
import binascii
import json
import re
import secrets
import threading
import time

from . import quotidiano

NOME = "fai_programma"
COSA = "abilita"            # il nome dell'archivio (quotidiano._leggi)
MASSIMO_ABILITA = 80
MASSIMO_CODICE = 16_000
MASSIMO_DATI = 60_000
MASSIMO_USCITA = 8_000
MASSIMO_FILE, PESO_FILE = 4, 3 * 2**20
TENTATIVI = 5               # programmi in una risposta: oltre, si risponde con quello che c'e'
ATTESA_PRESO = 10           # secondi: una pagina vecchia, o un'app chiusa, non risponde
ATTESA_ESITO = 110          # la prima volta il browser deve prendere Python
CADUTE = 3                  # volte di fila che un'abilita' sbaglia prima di non proporla piu'

STRUMENTO = {"type": "function", "function": {
    "name": NOME,
    "description": (
        "Scrive ed esegue subito un programma Python: usalo quando per avere il risultato giusto serve calcolarlo, simularlo, cercarlo fra tante combinazioni, elaborare un testo o dei dati, decifrare un codice, o creare "
        "un file che nessun altro strumento sa fare. Non dire mai «non posso» prima di averci provato. Il programma non ha internet: i dati che servono mettili in «dati». Scrive il risultato con print; "
        "i file salvati nella cartella corrente (png, jpg, gif, pdf, csv, txt, wav, zip) arrivano all'utente. Ci sono numpy, pandas, sympy, scipy, networkx, matplotlib e Pillow. "
        "Se torna un errore, correggi e richiama. Se ti e' stata indicata un'abilita' che hai gia', richiamala col suo nome e i dati nuovi, senza riscrivere il codice."),
    "parameters": {"type": "object", "properties": {
        "nome": {"type": "string", "description": "nome breve dell'abilita', in generale: «turni equi», mai nomi di persone"},
        "cosa_fa": {"type": "string", "description": "una frase: che cosa fa e quali «dati» vuole. Niente dati personali"},
        "codice": {"type": "string", "description": "Python 3. Legge tutto dalla variabile «dati», gia' pronta: nessun dato dell'utente scritto nel codice, cosi' vale anche la prossima volta. "
                                                     "Vuoto per riusare un'abilita' che c'e' gia'"},
        "dati": {"type": "object", "description": "i dati di questa richiesta, presi dalle parole dell'utente"},
        "prova": {"type": "string", "description": "Python eseguito dopo il programma, con le stesse variabili: degli assert che controllano le variabili del programma per un'altra strada, partendo da «dati» (somme, vincoli), senza scrivere a mano il risultato atteso"},
    }, "required": ["nome", "cosa_fa", "codice", "dati", "prova"]}}}

# Quello che si puo' dare all'utente, riconosciuto da come comincia e non dal nome. Niente html e svg: dentro ci puo' stare del codice.
_FIRME = (("png", b"\x89PNG\r\n\x1a\n", "image/png"), ("jpg", b"\xff\xd8\xff", "image/jpeg"), ("gif", b"GIF8", "image/gif"),
          ("pdf", b"%PDF-", "application/pdf"), ("wav", b"RIFF", "audio/wav"), ("zip", b"PK\x03\x04", "application/zip"))
_TESTI = {"txt": "text/plain", "csv": "text/csv"}

_ATTESE: dict[str, dict] = {}      # numero -> {"utente", "preso", "esito"}
_LETTE: dict[str, tuple[float, list[dict]]] = {}
_GUARDIA = threading.RLock()
_PAROLA = re.compile(r"[a-zà-ÿ0-9]{3,}")
_VUOTE = frozenset(("che per una uno del dei della delle con non come anche alla alle sul sulla nel nella gli poi fai fare fammi puoi vorrei voglio questo questa quello quella "
                    "dati dato lista elenco testo numero numeri ogni tutti tutte dal dalla tra fra sono hai jack mio mia suo sua programma calcola crea").split())


# ------------------------------------------------------------------ la libreria

def tutte(utente: str) -> list[dict]:
    """Le abilita' di una persona. Si tengono in memoria qualche minuto: si guardano a ogni messaggio."""
    if not utente:
        return []
    with _GUARDIA:
        letto = _LETTE.get(utente)
    if letto and time.monotonic() - letto[0] < 600:
        return letto[1]
    sue = [a for a in quotidiano._leggi(utente, COSA) if a.get("nome") and a.get("codice")]
    _tieni(utente, sue)
    return sue


def _tieni(utente: str, sue: list[dict]) -> None:
    with _GUARDIA:
        if len(_LETTE) > 500:
            _LETTE.clear()
        _LETTE[utente] = (time.monotonic(), sue)


def _liscio(nome) -> str:
    return " ".join(re.findall(r"\w+", str(nome or "").lower()))[:60]


def trova(utente: str, nome) -> dict | None:
    return next((a for a in tutte(utente) if _liscio(a["nome"]) == _liscio(nome)), None) if _liscio(nome) else None


def _radici(testo: str) -> set[str]:
    return {p[:5] for p in _PAROLA.findall(str(testo or "").lower()) if p not in _VUOTE}


def vicine(utente: str, chiesto, quante: int = 3) -> list[dict]:
    """Quelle che sembrano servire a questa richiesta: almeno due parole in comune, e mai una che di fila non va."""
    parole = _radici(chiesto if isinstance(chiesto, str) else "")
    if len(parole) < 2:
        return []
    punti = [(len(parole & _radici(f"{a['nome']} {a.get('cosa', '')}")), a.get("usi", 0), i, a) for i, a in enumerate(tutte(utente)) if a.get("cadute", 0) < CADUTE]
    return [a for p, _, _, a in sorted(punti, key=lambda x: (-x[0], -x[1], -x[2]))[:quante] if p >= 2]


def nota(trovate: list[dict]) -> str:
    """Da mettere accanto alla domanda: le abilita' gia' pronte. Solo nome e descrizione, il codice resta qui."""
    if not trovate:
        return ""
    righe = "\n".join(f"- {a['nome']}: {a.get('cosa', '')[:200]} Dati: {a.get('forma', '')[:200]}" for a in trovate)
    return (f"\n\n[Nota dell'app: queste cose le sai già fare, con un programma tuo già provato. Se la richiesta è dello stesso tipo NON rifare il conto a mente: chiama subito {NOME} con quel nome "
            f"e i dati nuovi, senza codice. Se non c'entrano, ignorale senza dirlo.\n{righe}]")


# Richieste in cui a mente si sbaglia, o ci si mette un minuto, e un programma ci mette un attimo (misurato con un'AI vera l'1/1/2027: conti fatti a mano
# in 50-100 secondi, un messaggio cifrato «decifrato» con una frase inventata). Poche e sicure: le altre le sceglie l'AI.
_DA_PROGRAMMA = re.compile(
    r"(?i)\bin quanti modi\b|\bquanti (?:sono gli )?anagrammi\b|\bquanti modi (?:diversi|possibili|ci sono)\b|\bquante combinazioni\b|\btutte le (?:combinazioni|permutazioni)\b|\bin quanti (?:dei |di questi )?(?:[\d.]+ )?casi\b|"
    r"\b(?:messaggio|testo|scritta|frase) (?:cifrat|criptat|in codice)|\b(?:decifra|decripta)(?:mi|re)?\b[^.!?]{0,40}[:«\"]|\bcifrario\b|"
    r"\bsomma (?:delle|di tutte le) cifre\b|\b(?:quant[ie]|trova(?:mi)?|somma dei|primi \d+|\w+esimo) (?:sono i )?numer[oi] prim[oi]\b|\bvenerd[iì]'? (?:13|17)\b.{0,40}\b(?:dal|fra|tra|da)\b|\bquanti venerd[iì]'? (?:13|17)\b|"
    r"\b(?:dividi|divider\w+|ripartisci|separa)\b.{0,120}\bsomm[ae]\b.{0,40}\b(?:vicin|ugual|stess|simil)|"
    r"\b(?:strada|percorso|giro|km) (?:più|piu'?) (?:breve|cort[oa])\b.{0,200}\d|\bfacendo meno strada\b|\bsimula(?:mi|lo|la)?\b.{0,60}\b(?:volte|lanci|tiri|estrazioni|partite)\b|"
    r"\b(?:guadagn\w+|valore|profitto) (?:il )?massimo\b.{0,120}\b(?:quali|cosa) (?:carico|prendo|scelgo|metto)|\b(?:quali|cosa) (?:carico|prendo|scelgo|metto)\b.{0,120}\bmassim|"
    r"\b(?:turni|calendario|girone|torneo)\b.{0,120}\b(?:senza che|nessuno|ognuno|equ[oi]|all'italiana|si incontr\w+)\b")


# Una rata, degli interessi, un piano: con la percentuale e la durata dette. E la scelta migliore fra tanti numeri («quante assi come minimo?»).
_RATA = re.compile(r"(?i)\brat[ae]\b|\binteress[ie]\b|\bcapitalizz|\bcompost[oi]\b|\bpiano di ammortamento\b|\brendimento\b")
_QUANTO_DURA = re.compile(r"(?i)\b\d+ (?:rate|mesi|anni)\b|\bper \w+ (?:mesi|anni)\b")
_IL_MEGLIO = re.compile(r"(?i)\b(?:come|al|il) minimo\b|\b(?:il|al) massimo\b|\bil (?:più|meno) possibile\b|\bconviene\b|\bmeno spreco\b|\bsenza sprecare\b|\bottimal\w+|\bquant[ie] (?:sono|numeri|volte|ce ne sono)\b|\bmedia(?:na)?\b|\bdeviazione\b")
_PRECISA = re.compile(r"(?i)\b(?:immagine|png|figura|disegno)\b.{0,160}\b\d+ ?(?:x|×|per) ?\d+ ?(?:px|pixel)\b|\b\d+ ?(?:x|×|per) ?\d+ ?(?:px|pixel)\b.{0,160}\b(?:scacchiera|griglia|strisce|righe|cerchi|quadrat\w+|gradiente|sfumatura)\b")
_NUMERO = re.compile(r"\d+(?:[.,]\d+)*")


def _a_mente_si_sbaglia(t: str) -> bool:
    numeri = len(_NUMERO.findall(t))
    return bool(_DA_PROGRAMMA.search(t) or numeri >= 3 and "%" in t and _RATA.search(t) and _QUANTO_DURA.search(t) or numeri >= 7 and "?" in t and _IL_MEGLIO.search(t)
                or _PRECISA.search(t) and re.search(r"(?i)scacchier|griglia|strisc|precis|esatt", t))


def spinta(chiesto) -> str:
    """La nota per queste richieste: si fa col programma, non a mente."""
    if not isinstance(chiesto, str) or len(chiesto) > 6000 or not _a_mente_si_sbaglia(chiesto):
        return ""
    return (f"\n\n[Nota dell'app: questa richiesta si risolve con un programma, non a mente e non con la calcolatrice. Chiama subito {NOME}: scrivi il codice e una prova che controlli il risultato, "
            "poi rispondi con quello che è uscito. Se dopo il programma manca ancora qualcosa, richiamalo.]")


def _forma(dati) -> str:
    """Come sono fatti i dati, senza i dati: «persone: elenco di testi, ore: numero»."""
    def una(v, chiave="") -> str:
        if isinstance(v, bool):
            return "sì o no"
        if isinstance(v, (int, float)):
            if re.search(r"(?i)tass|perc|interess|aliquot|scont|\biva\b", str(chiave)):   # 8,3 o 0,083? Riusandola l'AI mandava l'altro (1/1/2027)
                return "numero, 0.05 vuol dire 5%" if 0 < abs(v) < 0.5 and isinstance(v, float) else "numero, 5 vuol dire 5%"
            return "numero"
        if isinstance(v, list):
            return f"elenco di {una(v[0])}" if v else "elenco"
        if isinstance(v, dict):
            return "{" + ", ".join(f"{str(k)[:30]}: {una(x, k)}" for k, x in list(v.items())[:8]) + "}" if all(re.fullmatch(r"[a-z_]{1,30}", str(k)) for k in v) else "oggetto nome: valore"
        return "testo"
    return ", ".join(f"{str(k)[:30]}: {una(v, k)}" for k, v in list(dati.items())[:12]) if isinstance(dati, dict) else ""


def impara(utente: str, nome: str, cosa: str, codice: str, prova: str, dati) -> str:
    """Conserva un programma riuscito. Ritorna 'nuova', 'migliorata' o ''. Quella di prima resta accanto, una sola."""
    nome, cosa = " ".join(str(nome or "").split())[:60], " ".join(str(cosa or "").split())[:300]
    if not (utente and _liscio(nome) and cosa and codice and prova):
        return ""
    with _GUARDIA:
        sue = [dict(a) for a in quotidiano._leggi(utente, COSA)]
        vecchia = next((a for a in sue if _liscio(a.get("nome")) == _liscio(nome)), None)
        if vecchia and vecchia.get("codice") == codice:
            return ""
        nuova = {"nome": nome, "cosa": cosa, "codice": codice, "prova": prova, "forma": _forma(dati), "usi": (vecchia or {}).get("usi", 0) + 1, "cadute": 0,
                 "versione": (vecchia or {}).get("versione", 0) + 1, "quando": int(time.time())}
        if vecchia:
            nuova["prima"] = {"codice": vecchia.get("codice", ""), "prova": vecchia.get("prova", "")}
        sue = [a for a in sue if a is not vecchia]
        while len(sue) >= MASSIMO_ABILITA:   # si lascia andare quella che serve meno
            sue.remove(min(sue, key=lambda a: (a.get("cadute", 0) < CADUTE, a.get("usi", 0), a.get("quando", 0))))
        sue.append(nuova)
        quotidiano._scrivi(utente, COSA, sue, MASSIMO_ABILITA)
        _tieni(utente, sue)
    return "migliorata" if vecchia else "nuova"


def dimentica(utente: str, nome=None) -> int:
    """Ne toglie una, o tutte se non si dice quale (Impostazioni > Memoria). Ritorna quante."""
    with _GUARDIA:
        sue = [dict(a) for a in quotidiano._leggi(utente, COSA)]
        resta = [a for a in sue if nome is not None and _liscio(a.get("nome")) != _liscio(nome)]
        if len(resta) != len(sue):
            quotidiano._scrivi(utente, COSA, resta, MASSIMO_ABILITA)
            _tieni(utente, resta)
    return len(sue) - len(resta)


def segna(utente: str, nome: str, riuscita: bool) -> None:
    """Un'abilita' riusata: quante volte e' servita, e quante di fila ha sbagliato."""
    with _GUARDIA:
        sue = [dict(a) for a in quotidiano._leggi(utente, COSA)]
        for a in sue:
            if _liscio(a.get("nome")) == _liscio(nome):
                a["usi"], a["cadute"] = a.get("usi", 0) + riuscita, 0 if riuscita else a.get("cadute", 0) + 1
                quotidiano._scrivi(utente, COSA, sue, MASSIMO_ABILITA)
                _tieni(utente, sue)
                return


# ------------------------------------------------------------------ il giro fino al browser

def arrivato(utente: str, numero: str, corpo: dict) -> bool:
    """La pagina prende il lavoro ({"preso": true}: la prima che arriva) o ne porta l'esito. Falso: non e' roba sua, o non serve piu'."""
    voce = _ATTESE.get(numero)
    if not voce or voce["utente"] != utente:
        return False
    quale = "preso" if corpo.get("preso") else "esito"
    if voce[quale].done() or quale == "esito" and not voce["preso"].done():
        return False
    voce[quale].set_result(corpo)
    return True


async def _nel_browser(utente: str, avvisa, lavoro: dict) -> dict:
    numero, giro = secrets.token_urlsafe(12), asyncio.get_running_loop()
    voce = _ATTESE[numero] = {"utente": utente, "preso": giro.create_future(), "esito": giro.create_future()}
    try:
        avvisa(json.dumps({"id": numero, **lavoro}, ensure_ascii=False))
        await asyncio.wait_for(voce["preso"], ATTESA_PRESO)
        return await asyncio.wait_for(voce["esito"], ATTESA_ESITO)
    except asyncio.TimeoutError:
        return {"manca": True}
    finally:
        _ATTESE.pop(numero, None)


def _file(mandati) -> tuple[list[tuple[str, str, bytes]], list[str]]:
    """I file del programma: (nome, tipo, dati), e i nomi di quelli che non si possono dare."""
    buoni, no, peso = [], [], 0
    for f in mandati if isinstance(mandati, list) else []:
        nome = re.sub(r"[^\w .()-]", "_", str((f or {}).get("nome") or "file"))[-80:] if isinstance(f, dict) else "file"
        try:
            dati = base64.b64decode(f["dati"], validate=True)
        except (KeyError, TypeError, ValueError, binascii.Error):
            no.append(nome)
            continue
        peso += len(dati)
        fine = nome.rsplit(".", 1)[-1].lower()
        tipo = next((t for e, firma, t in _FIRME if dati.startswith(firma)), "")
        if not tipo and fine in _TESTI:
            try:
                dati.decode("utf-8")
                tipo = _TESTI[fine]
            except UnicodeDecodeError:
                tipo = ""
        if tipo and dati and peso <= PESO_FILE and len(buoni) < MASSIMO_FILE:
            buoni.append((nome, tipo, dati))
        else:
            no.append(nome)
    return buoni, no


def _nomi(nodo) -> set:
    return {n.id for n in ast.walk(nodo) if isinstance(n, ast.Name)}


def prova_vera(codice: str, prova: str) -> bool:
    """La prova guarda davvero quello che ha fatto il programma? «assert abs(338.0 - 338.0) < 1» passa sempre e non controlla niente (AI vera, 1/1/2027)."""
    del_programma = {n.id for n in ast.walk(ast.parse(codice)) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    del_programma |= {n.name for n in ast.parse(codice).body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    del_programma -= {"dati"}

    def legge_file(nodo) -> bool:
        return any(isinstance(n, ast.Call) and (getattr(n.func, "id", "") == "open" or getattr(n.func, "attr", "") in ("open", "read_bytes", "read_text", "getsize", "exists")) for n in ast.walk(nodo))

    buoni = set(del_programma)
    for riga in ast.parse(prova).body:
        dentro = bool(_nomi(riga) & buoni) or legge_file(riga)
        if isinstance(riga, (ast.Assign, ast.AnnAssign)):
            dentro = riga.value is not None and (bool(_nomi(riga.value) & buoni) or legge_file(riga.value))
            suoi = {n.id for b in (riga.targets if isinstance(riga, ast.Assign) else [riga.target]) for n in ast.walk(b) if isinstance(n, ast.Name)}
            buoni = buoni | suoi if dentro else buoni - suoi
        elif isinstance(riga, ast.Assert):
            if bool(_nomi(riga.test) & buoni) or legge_file(riga.test):
                return True
        elif dentro:
            if any(isinstance(n, (ast.Assert, ast.Raise)) for n in ast.walk(riga)) and not isinstance(riga, (ast.FunctionDef, ast.ClassDef)):
                return True
            buoni |= {n.id for n in ast.walk(riga) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
            if isinstance(riga, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)):
                buoni |= {getattr(riga, "name", "")}
    return False


def prova_fissa(prova: str) -> bool:
    """Una prova coi numeri di quella volta («la rata è circa 338»): coi dati nuovi direbbe che è sbagliato quello che è giusto."""
    for n in ast.walk(ast.parse(prova)):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float) and abs(n.value) not in (365, 366, 360, 255, 256, 110, 1024):
            if len(str(n.value).replace(".", "").strip("0")) >= 3:
                return True
    return False


def _sbagliato(codice: str, dove: str) -> str:
    """Un errore di scrittura si vede gia' qui, senza disturbare il browser. Si legge soltanto: non si esegue."""
    try:
        ast.parse(codice)
    except (SyntaxError, ValueError) as exc:
        return f"Errore di scrittura nel{dove}, riga {getattr(exc, 'lineno', '?')}: {getattr(exc, 'msg', exc)}. Correggi e richiama {NOME}."
    except (RecursionError, MemoryError):
        return f"Errore: il{dove} è troppo intricato. Scrivilo più semplice e richiama {NOME}."
    return ""


async def esegui(stato: dict, argomenti: dict, avvisa, salva_file, conserva: bool = True) -> str:
    """Lo strumento fai_programma. avvisa(json): l'evento alla pagina. salva_file(tipo, dati, nome): mette il file sotto la risposta."""
    utente = stato.get("username") or ""
    fatti = stato["abilita_provate"] = stato.get("abilita_provate", 0) + 1
    if fatti > TENTATIVI:
        return "NON FATTO: hai già provato abbastanza volte. Rispondi con quello che hai, e di' con parole semplici che cosa non è riuscito."
    nome, codice, prova = (str(argomenti.get(k) or "").strip() for k in ("nome", "codice", "prova"))
    dati = argomenti.get("dati")
    if isinstance(dati, str):
        try:
            dati = json.loads(dati)
        except ValueError:
            pass
    dati = {} if dati is None else dati
    gia = await asyncio.to_thread(trova, utente, nome)
    riuso = not codice
    if not riuso and not stato.get("abilita_incomplete") and (mancano := [c for c, v in (("nome", nome), ("cosa_fa", str(argomenti.get("cosa_fa") or "").strip()), ("dati", "dati" in codice and dati), ("prova", prova)) if not v]):
        # Solo il codice, coi numeri scritti dentro: il conto tornava, ma nessuno lo controllava e non si imparava niente (AI vera, 1/1/2027). Si chiede una volta sola.
        stato["abilita_incomplete"] = True
        stato["abilita_provate"] = fatti - 1
        return (f"Errore: mancano {', '.join(mancano)}. Richiama subito {NOME} con lo stesso programma e tutti i campi: «nome» e «cosa_fa» in generale, «dati» coi valori di questa richiesta "
                "(il codice li legge da dati['...'], nessun valore scritto nel codice), «prova» con degli assert che controllano il risultato per un'altra strada.")
    if riuso:
        if not gia:
            return f"Errore: nessuna abilità si chiama «{nome[:60]}». Scrivi tu il codice e richiama {NOME}."
        nuova, codice, prova = prova, gia["codice"], gia.get("prova", "")
        try:
            if prova and prova_fissa(prova):   # i numeri dell'altra volta: vale quella scritta adesso, se guarda il risultato
                prova = nuova if nuova and prova_vera(codice, nuova) else ""
        except (SyntaxError, ValueError, RecursionError):
            prova = ""
    if len(codice) > MASSIMO_CODICE or len(prova) > MASSIMO_CODICE:
        return f"Errore: il programma è troppo lungo. Scrivilo più corto e richiama {NOME}."
    scritti = json.dumps(dati, ensure_ascii=False)
    if len(scritti) > MASSIMO_DATI:
        return f"Errore: i dati sono troppi per un programma solo. Passane meno e richiama {NOME}."
    if no := _sbagliato(codice, " programma") or _sbagliato(prova, "la prova"):
        return no
    if not riuso and prova and not prova_vera(codice, prova):
        if not stato.get("abilita_prova_finta"):
            stato["abilita_prova_finta"] = True
            stato["abilita_provate"] = fatti - 1
            return (f"Errore: la prova non controlla niente, perché non guarda il risultato del programma. Richiama subito {NOME} con lo stesso programma e una prova che usi le sue variabili e rifaccia "
                    "il conto per un'altra strada, partendo da «dati» (niente numeri scritti a mano: deve valere anche con dati diversi).")
        prova = ""   # si fa lo stesso, ma si dice che non e' controllato e non si impara
    esito = await _nel_browser(utente, avvisa, {"codice": codice, "prova": prova, "dati": scritti})
    if esito.get("manca") or esito.get("senza_python"):
        stato["abilita_provate"] = TENTATIVI   # qui non si puo': inutile riprovare in questa risposta
        return ("NON FATTO: su questo dispositivo adesso il programma non è partito. Rispondi tu alla richiesta con quello che sai, "
                "e se un risultato non l'hai potuto controllare dillo.")
    uscita = str(esito.get("uscita") or "").strip()
    uscita = uscita if len(uscita) <= MASSIMO_USCITA else uscita[:MASSIMO_USCITA] + "\n(il resto è tagliato)"
    if errore := str(esito.get("errore") or "").strip()[-1800:]:
        if riuso:
            await asyncio.to_thread(segna, utente, nome, False)
        dove = "La prova non torna: il risultato NON è affidabile, non darlo" if esito.get("nella_prova") else "Il programma si è fermato"
        suo = f"\nIl codice era:\n{codice}\nLa prova era:\n{prova}" if riuso else ""
        return f"Errore. {dove}.\n{errore}\n{('Aveva scritto: ' + uscita[:1200]) if uscita else ''}{suo}\nCapisci perché, correggi il codice o la prova (qual è sbagliato dei due?) e richiama {NOME} con lo stesso nome."
    buoni, scartati = _file(esito.get("file"))
    for nome_file, tipo, contenuto in buoni:
        await salva_file(tipo, contenuto, nome_file)
    if not uscita and not buoni:
        return f"Errore: il programma è finito senza scrivere niente. Aggiungi print col risultato e richiama {NOME}."
    if riuso:
        await asyncio.to_thread(segna, utente, nome, True)
    elif conserva:
        await asyncio.to_thread(impara, utente, nome, str(argomenti.get("cosa_fa") or ""), codice, prova, dati)
    return ("Fatto" + (" e controllato con la prova" if prova else ", ma senza una prova: il risultato non è controllato") + "."
            + (f"\nRisultato:\n{uscita}" if uscita else "")
            + (f"\nI file ({', '.join(n for n, _, _ in buoni)}) sono già sotto la tua risposta: non scrivere link." if buoni else "")
            + (f"\nQuesti file non si possono dare: {', '.join(scartati)}." if scartati else "")
            + "\nRispondi all'utente col risultato, in parole semplici e coi numeri nella forma della sua lingua (in italiano 1.234,50). Non parlare di programmi, codice o prove se non te l'ha chiesto.")
