"""Un pezzo in piu' dentro a un testo che c'e' gia' si aggiunge, non si mette al posto di quello accanto (25/12/2026).

Provando Jack con un'AI vera. «Dall'ultima versione del discorso e' sparito il pezzo su come si sono conosciuti: rimettilo al suo posto». L'unica cosa che l'AI sapeva fare era «cambia queste parole con queste
altre»: scriveva il pezzo nuovo insieme alla frase che viene dopo, e l'app rispondeva di mettere solo quello che mancava. Allora ha messo solo quello, al posto della frase accanto, che e' sparita; poi un'altra.
Quarantatre domande, quattro conferme, e il discorso rovinato.

Qui il pezzo nuovo si riconosce da se': sono le righe che nel file non ci sono. Va vicino alla riga che l'AI ha riscritto insieme a lui, o dov'era nell'altra versione che ha letto. Il file lo cambia il PC, che
aggiunge e basta (nel_documento.py)."""
from __future__ import annotations

import difflib
import re

from .quale_riga import liscio

_I = re.IGNORECASE
_AGGIUNGE = re.compile(
    r"\b(?:rimett\w*|recuper\w*|ripristin\w*|reinseri\w*|riport\w*|aggiung\w*|inseris\w*|inserir\w*|manca\w*|sparit\w*|add|adding|insert\w*|restor\w*|recover\w*|missing|(?:put|bring)\b.{0,30}\bback|"
    r"einf[uü]g\w*|f[uü]g\w*|hinzu\w*|erg[aä]nz\w*|wiederherstell\w*|fehlt|ajout\w*|ins[eé]r\w*|r[eé]cup[eé]r\w*|remet\w*|manque|a[nñ]ad\w*|agreg\w*|vuelve a poner|falta\w*|adicion\w*|acrescent\w*|insir\w*|rep[oõ]\w*)\b", _I)
_TOGLIE = re.compile(
    r"\b(?:sostitu\w*|rimpiazz\w*|cancell(?:a|are|al[aoie]|ami|i)|elimin(?:a|are|al[aoie]|ami|i)|togli\w*|al posto d\w+|invece d\w+|riscriv\w*|corregg\w*|replac\w*|delete|remove|instead|rewrite|ersetz\w*|l[oö]sch\w*|statt|remplac\w*|supprim\w*|"
    r"reemplaz\w*|borra\w*|sustitu\w*|substitu\w*|apag\w*)\b", _I)


_DOCUMENTI = (".docx", ".docm", ".odt")
_IN_FONDO = re.compile(r"\b(?:in fondo|alla fine|in coda|at the (?:end|bottom)|am ende|ans ende|à la fin|a la fin|al final|no final|no fim)\b", _I)


def _chiave(r: str) -> str:
    return " ".join(re.sub(r"[^\w€$%]+", " ", liscio(r)).split())


def _la_sua(riga: str, sue: list[str], chiavi: dict) -> int:
    """Quale riga del file e' questa, anche se l'AI l'ha ricopiata un po' diversa. -1 = non c'e'."""
    k = _chiave(riga)
    if not k:
        return -1
    if k in chiavi:
        return chiavi[k]
    if len(k) < 20:
        return -1
    for i, s in enumerate(sue[:3000]):
        c = _chiave(s)
        if len(c) >= 20 and (c.startswith(k) or k.startswith(c)):
            return i
    simili = [(difflib.SequenceMatcher(None, _chiave(s), k).ratio(), i) for i, s in enumerate(sue[:800]) if abs(len(s) - len(riga)) < max(len(s), len(riga)) * 0.4]
    meglio = max(simili, default=(0, -1))
    return meglio[1] if meglio[0] >= 0.8 else -1


def _righe(testo) -> list[str]:
    return [r.strip() for r in str(testo or "").replace("\r", "").split("\n") if r.strip()]


_UN_DOCUMENTO = re.compile(r"(?m)^«([^«»\n]{1,300}\.\w{1,5})»(?: \[[^\]\n]{0,200}\])?$")


def _altri(stato: dict, dove: str) -> list[str]:
    """I testi degli altri documenti che ha letto, uno per uno, dall'ultimo."""
    fuori = []
    for letto in reversed((stato.get("letti_pc") or [])[-30:]):
        testo = str(letto)[:200_000]
        segni = list(_UN_DOCUMENTO.finditer(testo))
        for m, poi in zip(segni, [*(x.start() for x in segni[1:]), len(testo)]):
            if _nome(m[1]) != _nome(dove):
                fuori.append(testo[m.end():poi])
    return fuori


def _nome(dove) -> str:
    return liscio(re.split(r"[\\/]", str(dove or ""))[-1]).strip()


def _dov_era(stato: dict, dove: str, pezzo: list[str], sue: list[str], chiavi: dict) -> int | None:
    """Il posto del pezzo, da un'altra versione letta che ce l'ha ancora: dopo quale riga del file. -1 = in cima, None = non si sa."""
    for testo in _altri(stato, dove):
        righe = _righe(testo)
        qui = next((i for i, r in enumerate(righe) if _chiave(r) == _chiave(pezzo[0])), -1)
        if qui < 0:
            continue
        for i in range(qui - 1, -1, -1):
            if (li := _la_sua(righe[i], sue, chiavi)) >= 0:
                return li
        for r in righe[qui + len(pezzo):]:
            if (li := _la_sua(r, sue, chiavi)) >= 0:
                return li - 1
    return None


def serve(azione: str, a: dict, chiesto) -> bool:
    """Potrebbe essere un pezzo da aggiungere: allora si guarda com'e' il file adesso."""
    file = a.get("file")
    return (azione == "cambia_testo" and bool(file) and (isinstance(file, str) or len(file) == 1) and not re.search(r"[*?]", str(file)) and bool(str(a.get("testo") or "").strip()) and len(str(a["testo"])) <= 60_000 and not a.get("togli")
            and isinstance(chiesto, str) and bool(_AGGIUNGE.search(chiesto[:6000])) and not _TOGLIE.search(chiesto[:6000]))


def aggiusta(stato: dict, a: dict, chiesto: str, dove: str, testo: str) -> tuple[dict, str] | str | None:
    """La chiamata che aggiunge il pezzo al posto giusto, con la nota per l'AI; o perche' non si fa; None = non e' questo il caso. `dove`, `testo`: il file com'e' adesso."""
    nuovo, cerca = str(a.get("testo") or ""), str(a.get("cerca") or "")
    if not testo.strip():
        return None
    sue, righe = _righe(testo[:400_000]), _righe(nuovo)
    chiavi: dict = {}
    for i, s in enumerate(sue):
        chiavi.setdefault(_chiave(s), i)
    posti = [_la_sua(r, sue, chiavi) for r in righe]
    nuove = [i for i, d in enumerate(posti) if d < 0]
    if not nuove or nuove[-1] - nuove[0] != len(nuove) - 1:   # niente che manca, o due pezzi staccati
        return None
    pezzo, note, cercate = [righe[i] for i in nuove], [d for d in posti if d >= 0], _righe(cerca)
    in_un_documento = dove.lower().endswith(_DOCUMENTI)   # li' un a capo dentro alle parole cambiate resta nella stessa riga: due frasi diventavano una
    gia_giusta = cerca.strip() and _chiave(cerca) in _chiave(nuovo) and len(note) <= len(cercate) and not in_un_documento
    if gia_giusta or max(len(r) for r in pezzo) < 12:   # rimette la riga cercata e ci aggiunge la sua: va gia' bene cosi'
        return None
    if prima := [posti[i] for i in range(nuove[0]) if posti[i] >= 0]:
        dopo = prima[-1]
    elif poi := [posti[i] for i in range(nuove[-1] + 1, len(righe)) if posti[i] >= 0]:
        dopo = poi[0] - 1
    elif (era := _dov_era(stato, dove, pezzo, sue, chiavi)) is not None:
        dopo = era
    elif len(cercate) == 1 and len(cerca.strip()) >= 25 and (li := _la_sua(cerca, sue, chiavi)) >= 0 and difflib.SequenceMatcher(None, _chiave(cerca)[:600], _chiave(nuovo)[:600]).ratio() < 0.5 and _chiave(cerca)[:40] not in _chiave(chiesto):
        return (f"NON CAMBIATO: cosi' «{sue[li][:90]}» sparirebbe, e l'utente ha chiesto di aggiungere, non di togliere. Per AGGIUNGERE: pc_file_cambia con azione «scrivi», «file», «in_fondo»: true, «testo» = solo il pezzo nuovo, «cerca» = "
                "la riga dopo cui va (senza «cerca» finisce in fondo).")
    elif not cerca.strip() and _IN_FONDO.search(chiesto[:6000]):
        dopo = len(sue) - 1
    else:
        return None
    vuote = bool(re.search(r"\n[ \t]*\n", testo.strip()))
    giusta = {"azione": "scrivi", "file": [dove], "in_fondo": True, "testo": ("\n\n" if vuote else "\n").join(pezzo), **({} if dopo == len(sue) - 1 else {"cerca": sue[dopo]} if dopo >= 0 else {"in_cima": True})}
    return giusta, " (L'ho aggiunto senza togliere niente: le altre righe del file c'erano gia', e sono rimaste com'erano. Non rifarlo.)"
