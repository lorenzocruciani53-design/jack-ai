"""Lo stesso comando, prima e dopo una correzione: in ogni riga manca qualcosa che c'era (2/1/2027).

Provando Jack Code con un'AI vera: le barche ritirate andavano messe in fondo «senza posizione e senza punti». L'AI le ha messe in fondo, e ha tolto la posizione e i punti anche a tutte le altre; poi ha rilanciato
novembre, che andava bene, e ha scritto «confermata, stessa cosa di prima».
L'app tiene l'uscita di ogni comando andato bene. Quando lo stesso comando gira di nuovo, le righe si riconoscono dalle parole («Tre Mozzi»), e si guarda se a tutte manca un pezzo che prima avevano. Se cambiano i valori va
bene: e' quello che si stava correggendo. Solo regole, sta sul server."""
from __future__ import annotations

import collections
import re

from .quale_riga import liscio

_PEZZO = re.compile(r"\d++(?:[.,:/-]\d++)*+(?![^\W\d_])|[^\W_]++|[€$%]")   # «10 euro», «10€», «ada;10;euro»: come sono attaccati non conta
_PAROLA = re.compile(r"[^\W\d_]{3,}|(?=[^\W_]*\d)(?=[^\W_]*[^\W\d_])[^\W_]{3,}")   # un nome, o una sigla: «Ada», «SC01»
_BUONA = re.compile(r"Codice di uscita 0\b[^\n]*\n?")
# Ha chiesto lui di togliere, di accorciare, di cambiare come si presenta
_TOGLIERE = re.compile(r"\b(?:togli\w*|tolg\w+|elimin(?:a|are|ami|i|iamo)|rimuov\w+|leva(?:re|mi|lo|la|li|le)?|nascond\w+|semplific\w+|accorci\w+|(?:cambia\w*|altro|nuovo|in) (?:il |un |altro )?formato|non (?:(?:mi|ci) )?(?:mostr|stamp|scriv|far veder|serv|interess|vogli)\w*|"
                       r"(?:bast|serv|interess)(?:a|ano|e|ono) (?:il|lo|la|i|gli|le|l'|solo)|(?:solo|soltanto|solamente) (?:il|lo|la|i|gli|le|l'|nom[ei]|total[ei]|quell[oaie]) ?(?!file|programm|error|funzion|cas[oi])|(?:stamp|mostr|ved|vogli|vorre|scriv|lasci|tien|dammi|fammi|mett)\w* (?:\w+ ){0,5}?(?:solo|soltanto|solamente|senza)|"
                       r"niente (?!di |altro|da |che |e |piu)\w{3,}|via (?:il|lo|la|i|gli|le)|piu (?:cort|semplic|pulit)\w+|remove|hide)\b")
# Quello che spunta per sbaglio in ogni riga: toglierlo era la correzione
_SPORCO = frozenset("none nan null undefined decimal datetime true false 00:00:00 00:00 error errore errori warning attenzione mancante mancanti sconosciuto invalid nat inf object".split())
# «Su ogni riga esce errore prezzo mancante», «dice che sono in ritardo»: quello che esce, e non dovrebbe. «Le ritirate senza punti» no: gli altri i punti li avevano
_ESCE = re.compile(r"\b(?:esc(?:e|ono)|dic(?:e|ono)|scriv(?:e|ono)|compar(?:e|ono|isce|iscono)|appar(?:e|ono)|mostra(?:no)?|stampa(?:no)?|mett(?:e|ono)|aggiung(?:e|ono)|spunta(?:no)?|ripet(?:e|ono)|vien(?:e|gono)|c'e scritt\w)\b([^.:;\n]{1,160})")
RIGHE, TIENI, VOLTE, PEZZI = 400, 12, 2, 80


def _righe(uscita) -> list[tuple[str, list[str]]]:
    return [(r, _PEZZO.findall(r[:2000])[:PEZZI]) for r in _BUONA.sub("", str(uscita or "")[:60_000], count=1).split("\n")[:RIGHE] if r.strip()]


def _chi(pezzi: list[str]) -> frozenset:
    return frozenset(liscio(p) for r in pezzi for p in _PAROLA.findall(r))


def _attaccati(pezzi: list[str]) -> str:
    return re.sub(r"\W", "", "".join(pezzi)).lower()


def _via(vecchia: tuple, nuova: tuple, chiesto: frozenset) -> tuple[str, ...]:
    """I pezzi che in quella riga non ci sono piu'. () = nessuno, o sono solo cambiati."""
    if sum(vecchia[0].count(c) for c in "{}[]'\"") - sum(nuova[0].count(c) for c in "{}[]'\"") >= 4:   # era un dizionario stampato com'e'
        return ()
    ci_sono = {p.lower() for p in nuova[1]}
    via = [p for p in vecchia[1] if p.lower() not in ci_sono and p.lower() not in _SPORCO and p not in "€$%"]   # «Ada Rossi Ada Rossi», «1. 1.»: una volta c'e' ancora
    c_erano = {p.lower() for p in vecchia[1]}
    resta = [p for p in nuova[1] if p.lower() not in c_erano]
    if len(via) <= len(resta) or _attaccati(via) == _attaccati(resta) or "€" in ci_sono and all(liscio(p) in ("euro", "eur") for p in via):
        return ()
    return () if any(liscio(p) in chiesto for p in via if re.search(r"[^\W\d_]{3}", p)) else tuple(via)   # ne ha parlato lui


def persi(prima: str, adesso: str, chiesto: str = "") -> tuple[str, str, str] | None:
    """(la riga di prima, la stessa adesso, che cosa manca) se alle righe riconosciute manca lo stesso pezzo. None = no, o non si sa."""
    vecchie, nuove = _righe(prima), _righe(adesso)
    if len(vecchie) < 3 or len(nuove) < 3:
        return None
    quante = collections.Counter(p for _r, v in vecchie for p in _chi(v))
    da_tutte = {p for p, n in quante.items() if n >= max(3, 0.6 * len(vecchie))}   # «punti»: sta in quasi ogni riga, non dice di chi e'
    nomi = [_chi(v) - da_tutte for _r, v in vecchie]
    uguali, dove = collections.defaultdict(list), collections.defaultdict(list)
    for i, x in enumerate(nomi):
        uguali[x].append(i)
        for parola in x:
            dove[parola].append(i)
    detto, coppie = _chi(_ESCE.findall(liscio(str(chiesto or "")[:6000]).replace("’", "'"))), []
    for n in nuove:
        suoi = _chi(n[1]) - da_tutte
        if not suoi:
            continue
        stesse = uguali.get(suoi) or sorted(set.intersection(*(set(dove.get(p, ())) for p in suoi)))   # «Ada Milano 10» diventa «Ada 10»: e' sempre Ada
        if len(stesse) == 1 and any(c.isdigit() for c in vecchie[stesse[0]][0]):   # un titolo senza numeri non conta
            coppie.append((vecchie[stesse[0]], n))
    if len(coppie) < 3:
        return None
    mancano = [_via(v, n, detto) for v, n in coppie]
    forme = collections.Counter(re.sub(r"\d+", "9", " ".join(m)) if all(any(c.isdigit() for c in p) or p in da_tutte or liscio(p) in da_tutte for p in m) else f"{len(m)} parole" for m in mancano if m)
    if not forme or forme.most_common(1)[0][1] < max(3, 0.6 * len(coppie)):
        return None
    k = next(i for i, m in enumerate(mancano) if m)
    return " ".join(coppie[k][0][0].split()), " ".join(coppie[k][1][0].split()), " ".join(mancano[k])


def _chiave(comando) -> str:
    c = re.sub(r"(?<![\w.])\.[\\/]", "", " ".join(str(comando or "").replace('"', "").replace("'", "").split()))
    return re.sub(r"\A(?:python3?|py(?: -3)?)(?:\.exe)? ", "python ", c)


def _si_guarda(chiesto: str) -> bool:
    return not _TOGLIERE.search(" ".join(liscio(str(chiesto or "")[:6000]).replace("’", "'").split()))


def dopo(stato: dict, comando: str, uscita: str, chiesto: str) -> str:
    """Da aggiungere al risultato del comando. Si confronta con la prima volta che e' andato bene in questa richiesta."""
    if not isinstance(uscita, str) or not _BUONA.match(uscita) or not (c := _chiave(comando)) or len(uscita) > 60_000:
        return ""
    viste, perse = stato.setdefault("uscite_di", {}), stato.setdefault("colonne_perse", {})
    if c not in viste:
        if len(viste) < TIENI:
            viste[c] = uscita
        return ""
    if not _si_guarda(chiesto) or not (p := persi(viste[c], uscita, chiesto)):
        perse.pop(c, None)
        return ""
    nuovo = c not in perse
    perse[c] = [p[0][:160], p[1][:160], p[2][:80]]
    if not nuovo or stato.get("colonne_dette", 0) >= VOLTE:
        return ""
    stato["colonne_dette"] = stato.get("colonne_dette", 0) + 1
    return f"\n\n(Controllo fatto da Jack: lo stesso comando, prima e adesso) {_detto(perse[c])} Se non andava tolto, rimettilo per tutte le righe che ce l'avevano."


def _detto(p) -> str:
    return f"In ogni riga manca qualcosa che prima c'era. Prima: «{p[0]}». Adesso: «{p[1]}». Manca: «{p[2]}»."


def manca(stato: dict, passi=()) -> str:
    """Sta per dire che va bene, e manca ancora. Una volta sola. passi: [(strumento, argomenti, esito)]: se dopo quel comando ha cambiato ancora un file, non si sa piu'."""
    if not (perse := stato.get("colonne_perse")) or stato.get("colonne_alla_fine") or stato.get("detto_no"):
        return ""
    ultimo = {}
    for i, (s, a, _e) in enumerate(passi):
        if s == "esegui_comando":
            ultimo[_chiave(a.get("comando"))] = i
    cambiato = max((i for i, (s, _a, _e) in enumerate(passi) if s.startswith(("scrivi_file", "modifica_file", "ripristina_file"))), default=-1)
    ancora = [(c, p) for c, p in perse.items() if ultimo.get(c, len(passi)) > cambiato]
    if not ancora:
        return ""
    stato["colonne_alla_fine"] = True
    c, p = ancora[0]
    return (f"(Controllo automatico di Jack, non dell'utente) Con «{c[:120]}» l'uscita non è più quella di prima. {_detto(p)} Guarda la richiesta: se non c'entra con quello che l'utente voleva, rimettilo per tutte le righe che ce l'avevano, lasciando a "
            "posto quello che hai corretto, rilancia e guarda. Se invece andava tolto, lascia così e diglielo in una riga. La risposta di prima l'utente non l'ha vista, e di questo controllo non parlare.")
