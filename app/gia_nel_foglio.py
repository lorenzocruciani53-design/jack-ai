"""«Questa riga c'e' gia' nel foglio» e' una risposta, non un problema (26/12/2026).

Con un'AI vera: sette righe giuste in un foglio appena fatto, e l'AI ci riaggiungeva una riga che c'era. Il PC diceva di no, l'app ci metteva sotto «PROBLEMA… non arrenderti», e al quinto giro la riga e'
entrata lo stesso, con «anche_doppie»: un foglio giusto, rovinato alla fine.
- prima(): una riga che Jack ha gia' scritto in questa richiesta non entra due volte, salvo che l'utente la voglia doppia o che in un suo documento ci sia scritta due volte. Se nel foglio c'era da prima
  («segna un caffe'», e un caffe' uguale c'e' gia') decide l'AI, come sempre;
- detto(): il no del PC diventa «c'e' gia', va bene cosi'»: niente «riprova», e senza il modo di metterla doppia quando non serve.
Solo regole, sul server."""
from __future__ import annotations

import re

from . import lettera_mancante, pronti_fogli
from .quale_riga import liscio

_I = re.IGNORECASE
_DUE_VOLTE = re.compile(r"\b(?:duplic\w{1,6}|ripet\w{1,6}|identic\w{1,3}|repeat\w{0,3}|copi(?:a|are|al[oa]|ami)\s(?:la|le|una|quella|quelle)\srig\w{1,2}|copy\s(?:the|that|this|these)\s(?:row|line)s?|ogni\s(?:mese|settimana|giorno|anno)|every\s(?:month|week|day|year))\b|"
                        r"\bugual[ei]\s(?:a\s|al\b|alla\b|alle\b|ai\b|all['’])", _I)
_NO_DEL_PC = re.compile(r"\AErrore: (?P<file>[^\n]{1,400}?): (?P<una>questa riga c'e'|queste righe ci sono) gia' nel foglio: (?P<chi>[^\n]{1,4000}?)(?P<compila>\. Per scrivere nelle loro caselle [^\n]{1,160}?«righe»)?\. Solo se l'utente le vuole davvero due volte, ripeti con «anche_doppie»: true")


def _corto(f) -> str:
    """Il nome senza la cartella e senza «.xlsx», come lo tiene nessuno_fuori.segna."""
    return re.sub(r"\.\w{2,5}\Z", "", re.split(r"[\\/]", str(f or ""))[-1].strip())


def _file(a: dict) -> str:
    f = a.get("file")
    return liscio(_corto(f[0] if isinstance(f, list) and f else f))


def _valori(riga) -> list[str]:
    """Quello che c'e' scritto nella riga, senza le caselle vuote e senza le lettere sole."""
    celle = riga.values() if isinstance(riga, dict) else riga if isinstance(riga, (list, tuple)) else ()
    return [v for c in celle if c is not None and not isinstance(c, (bool, dict, list)) and len(v := liscio(str(c)[:200]).strip()) > 1]


def _messa_da_jack(stato: dict, riga, file: str) -> bool:
    """In questa richiesta quella riga l'ha gia' scritta lui, in quel foglio: i primi valori della riga stanno insieme in quello che ha scritto. Le colonne aggiunte dopo («Stato: in scadenza») non contano."""
    voluti = _valori(riga)
    if len(voluti) < 2:
        return False
    for f in stato.get("scritti_davvero") or ():
        if file and f.get("file") and _corto(f["file"]) != file and not f.get("nuovo"):
            continue
        testo = liscio(str(f.get("testo") or "")[:200_000])
        if all(v in testo for v in voluti[:3]):
            return True
    return False


def _scritta_due_volte(stato: dict, riga, file: str) -> bool:
    """In un documento dell'utente quella riga c'e' due volte («caffe' 1,20» e sotto ancora «caffe' 1,20»): allora due volte va nel foglio."""
    voluti = _valori(riga)
    if not voluti:
        return False
    testi = [(d, t) for d, t in (stato.get("documenti_letti") or {}).items() if liscio(_corto(d)) != file] + [("", stato.get("richiesta_intera") or stato.get("chiesto") or "")]
    return any(sum(all(v in r for v in voluti[:3]) for r in liscio(str(t)[:60_000]).split("\n")[:3000]) > 1 for _d, t in testi)


def _scritte(f: dict) -> list[list[str]]:
    """Le righe che Jack ha messo in quel foglio."""
    return f.get("righe") or [[c.strip() for c in r.split("|")] for r in str(f.get("testo") or "")[:60_000].split("\n")[:400] if "|" in r]


def senza_intestazione(stato: dict, a: dict) -> dict:
    """[["ditta", "prezzo_finito", "scadenza"], ["Acquachiara", …]] aggiunto a un foglio che i nomi delle colonne li ha gia': la prima riga diventava una riga di dati (AI vera, 27/12/2026)."""
    righe = a.get("righe")
    if a.get("che") != "aggiungi" or not isinstance(righe, list) or len(righe) < 2 or not isinstance(righe[0], list) or not all(isinstance(r, list) for r in righe) or not 2 <= len(righe[0]) <= 40:
        return a
    nudo = lambda c: " ".join(re.findall(r"[^\W_]+", liscio(str(c or "")[:120])))  # noqa: E731
    prima_riga, file = [nudo(c) for c in righe[0]], _file(a)
    if any(re.search(r"\d", c) for c in prima_riga) or not all(prima_riga):
        return a
    for f in stato.get("scritti_davvero") or ():
        if not file or not f.get("file") or nudo(_corto(f["file"])) == nudo(file):
            if [nudo(c) for c in (_scritte(f) or [[]])[0]] == prima_riga:
                return {**a, "righe": righe[1:]}
    return a


def nomi_interi(stato: dict, a: dict) -> dict:
    """«Serramenti Acquachi», 1.620,00, 31/03/2027: e' la riga di «Serramenti Acquachiara», scritta prima, col nome tagliato. Rimesso intero, il PC vede da solo che c'e' gia' (AI vera, 27/12/2026: era entrata una seconda volta)."""
    righe, file = a.get("righe"), _file(a)
    if a.get("che") != "aggiungi" or not isinstance(righe, list) or not file:
        return a
    nudo = lambda c: " ".join(re.sub(r"(?<=\d)[.,]00?(?!\d)|(?<=\d)\.(?=\d{3}(?!\d))", "", liscio(str("" if c is None else c)[:200])).split())  # noqa: E731
    scritte = [s for f in (stato.get("scritti_davvero") or ())[-12:] if f.get("file") and liscio(_corto(f["file"])) == file for s in _scritte(f)]
    nuove = []
    for r in righe[:200]:
        chiavi = list(r) if isinstance(r, dict) else list(range(len(r))) if isinstance(r, list) else []
        celle = [nudo(r[k]) for k in chiavi]
        for s in scritte if len(celle) >= 3 else ():
            if len(s) != len(celle):
                continue
            diverse = [i for i, c in enumerate(celle) if c != nudo(s[i])]
            if len(diverse) == 1 and len(celle[i := diverse[0]]) >= 8 and not re.search(r"\d", celle[i]) and nudo(s[i]).startswith(celle[i]) and nudo(s[i])[len(celle[i])].isalpha() and sum(bool(c) for c in celle) >= 3:
                r = {**r, chiavi[i]: s[i]} if isinstance(r, dict) else [s[i] if n == i else c for n, c in enumerate(r)]
                break
        nuove.append(r)
    return {**a, "righe": nuove + righe[200:]}


def prima(stato: dict, a: dict, chiesto) -> dict:
    a = nomi_interi(stato, senza_intestazione(stato, a))
    if a.get("che") == "aggiungi" and (righe := lettera_mancante.nelle_righe(stato, a.get("righe"))) is not a.get("righe"):
        a = {**a, "righe": righe}
    return _senza_doppie(stato, a, chiesto)


def _senza_doppie(stato: dict, a: dict, chiesto) -> dict:
    """Gli argomenti di pc_foglio (gia' passati da pronti_fogli.per_il_pc), senza «anche_doppie» se nessuno vuole la riga doppia."""
    if a.get("che") != "aggiungi" or a.get("anche_doppie") is not True or not isinstance(a.get("righe"), list) or pronti_fogli.di_nuovo(chiesto) or _DUE_VOLTE.search(str(chiesto or "")[:6000]):
        return a
    file = _file(a)
    if not any(_messa_da_jack(stato, r, file) and not _scritta_due_volte(stato, r, file) for r in a["righe"][:60]):
        return a
    return {k: v for k, v in a.items() if k != "anche_doppie"}


def detto(stato: dict, a: dict, esito):
    """Il no del PC, detto in modo che nessuno insista. Le righe nuove in mezzo a quelle gia' scritte restano come le dice il PC: quelle sono da aggiungere davvero."""
    if a.get("che") != "aggiungi" or not isinstance(esito, str) or not (m := _NO_DEL_PC.match(esito)):
        return esito
    sue = isinstance(a.get("righe"), list) and any(_messa_da_jack(stato, r, _file(a)) and not _scritta_due_volte(stato, r, _file(a)) for r in a["righe"][:60])
    una = m["una"].startswith("questa")
    fine = esito[m.end():].lstrip(".").lstrip()
    if m["compila"]:   # la riga c'e', ma con altro dentro: non si aggiunge, si completa
        come = f" Se {'le' if una else 'gli'} manca qualcosa non si aggiunge: ripeti con «che»: «compila» e le stesse «righe»."
    else:
        come = f" {'Non riaggiungerla' if una else 'Non riaggiungerle'}, nemmeno con altre parole o altre colonne." + ("" if sue else " (Solo se l'utente la vuole davvero due volte: «anche_doppie»: true.)")
    return (f"NON CAMBIATO: {m['una']} gia' nel foglio, e va bene cosi': {m['chi']}.{come} Se anche il resto e' fatto rispondi adesso all'utente; se no fai quello che manca."
            + (f"\n{fine}" if fine else ""))
