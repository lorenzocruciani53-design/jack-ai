"""Le mail salvate sul PC, lette da Jack: il testo, e quello che c'e' scritto negli allegati (1/1/2027). Come si aprono sta in mail_salvata.py; qui c'e' la parte del server:
- parole():  la mail in chiaro al posto del suo codice, con dentro le parole dei PDF, Word ed Excel allegati;
- nota():    «tirami fuori gli allegati»: la chiamata pronta, con tutte le mail e la cartella detta; se l'AI risponde senza farla, la fa l'app;
- fermo():   copiare le mail, o farne uno zip, non e' tirare fuori gli allegati."""
from __future__ import annotations

import json
import re

from . import mail_salvata
from .quale_riga import liscio

_TIRA = re.compile(r"\b(?:tir\w{1,6}|estra\w{1,8}|salv\w{1,6}|scaric\w{1,6}|stacc\w{1,6}|prend\w{1,6}|mett\w{1,6}|copi\w{1,6}|spost\w{1,6}|recuper\w{1,6}|separ\w{1,6}|port\w{1,6}|dammi|dai|voglio|vorrei|servono|extract|save|pull|download|get|take|put|detach)\b")
_ALLEGATI = re.compile(r"\ballegat[oi]\b|\battachments?\b")
_POSTI = {"Desktop": r"desktop|scrivania", "Documenti": r"documenti|documents", "Download": r"downloads?|scaricati", "Immagini": r"immagini|pictures"}
_POSTO = "|".join(_POSTI.values())
_NUOVA = re.compile(rf"(?i)\b(?:in|nella|nell'|dentro(?: a| alla| ad)?|into|in the)\s{{1,3}}(?:(?:una|un'altra|la|mia|a|the)\s{{1,3}}){{0,2}}(?:(?:cartella|cartellina|folder)\s{{1,3}})(?:(?:nuova|che si chiama|chiamata|di nome|called|named)\s{{1,3}}){{0,2}}"
                    rf"[«\"“']?([^\W_][^\n«»\"“”.,;:?!/\\]{{0,50}}?)[»\"”']?\s{{1,3}}(?:sul|sulla|nei|nel|dei|del|on the|in the|in my|in|on my)\s{{1,3}}(?:miei\s{{1,3}}|mio\s{{1,3}})?({_POSTO})\b")
_PERCORSO = re.compile(rf"(?i)(?<![\w/\\])({_POSTO})[/\\]([^\n«»\"“”.,;:?!]{{1,60}})")
_NUDO = re.compile(rf"(?i)\b(?:sul|sulla|nei|nel|on the|in the|in my|on my)\s{{1,3}}(?:miei\s{{1,3}}|mio\s{{1,3}})?({_POSTO})\b")
MASSIMO_TESTO = 30_000


def parole(dati: bytes, nome: str) -> tuple[str, str]:
    """(la mail in chiaro, nota), coi testi dei suoi allegati."""
    from . import attachments   # solo qui: e' lui che chiama questa
    try:
        m = mail_salvata.apri(dati, nome)
    except ValueError:
        return attachments.estrai_testo(dati, "text/plain")
    suoi = [x for x in m["allegati"] if not x["disegnino"]]
    fuori = ["MAIL SALVATA" + (" (una PEC)" if m["pec"] else ""), *(f"{che}: {m[k]}" for che, k in (("Da", "da"), ("A", "a"), ("Anche a", "cc"), ("Data", "data"), ("Oggetto", "oggetto")) if m[k]), "", m["testo"][:200_000] or "(Nel testo non c'e' scritto niente.)", "",
             f"ALLEGATI ({len(suoi)}): " + ", ".join(f"«{x['nome']}»" for x in suoi[:60]) if suoi else "Non ha allegati."]
    for x in suoi[:20]:
        try:
            testo = "" if mail_salvata.e_una_mail(x["nome"]) else attachments.parole_del_file(x["dati"], x["nome"])[0].strip()   # una mail nella mail: i suoi allegati sono gia' qui
        except attachments.AttachmentError as exc:
            fuori += ["", f"Allegato «{x['nome']}»: non letto, {exc}."]
            continue
        if testo:
            fuori += ["", f"ALLEGATO «{x['nome']}», c'e' scritto:", testo[:MASSIMO_TESTO] + ("\n(continua: questo e' solo l'inizio)" if len(testo) > MASSIMO_TESTO else "")]
    return "\n".join(fuori)[:400_000], ""


def vuole(chiesto) -> bool:
    """«Mi tiri fuori gli allegati», «salva gli allegati delle mail»."""
    t = liscio(str(chiesto or "")[:6000])
    return any(_TIRA.search(t[max(0, m.start() - 60):m.start()]) or re.match(r"[^.?!\n]{0,40}\b(?:mett\w+|salv\w+|copi\w+|tir\w+ fuori|estra\w+|spost\w+)\b", t[m.end():m.end() + 70]) for m in _ALLEGATI.finditer(t))


def dove(chiesto) -> str:
    """«in una cartella Allegati sul desktop» -> «Desktop/Allegati». "" = non l'ha detto."""
    t = str(chiesto or "")[:6000]
    i = next((m.start() for m in re.finditer(r"(?i)\ballegat[oi]\b|\battachments?\b", t) if _TIRA.search(liscio(t[max(0, m.start() - 60):m.start()]))), -1)
    if i < 0:
        return ""
    t = t[i:i + 400]
    quale = lambda p: next(n for n, r in _POSTI.items() if re.fullmatch(r, p, re.I))  # noqa: E731
    if m := _PERCORSO.search(t):
        return f"{quale(m[1])}/{re.split(r'(?i)\s+(?:e|ed|and|poi|then)\s', m[2])[0].strip(' /')}"
    if m := _NUOVA.search(t):
        return f"{quale(m[2])}/{m[1].strip()}"
    m = _NUDO.search(t)
    return quale(m[1]) if m and not re.search(r"(?i)\bcartell\w+|\bfolder", t[:m.end() + 40]) and not re.search(r"(?i)\b(?:mail|messagg\w+|che (?:sono|ho|stanno)|salvat\w+)\b[^.?!\n]{0,30}$", t[:m.start()]) else ""


def _sue(testi: dict[str, str]) -> list[str]:
    return [d for d, t in testi.items() if mail_salvata.e_una_mail(d) and "\nALLEGATI (" in str(t)]


def chiamata(file: list[str], arrivo: str) -> dict:
    return {"azione": "estrai", "file": file, **({"in": arrivo} if arrivo else {})}


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Sotto alle mail lette: la chiamata che tira fuori gli allegati. "" = non l'ha chiesto, o non ne hanno."""
    if stato.get("allegati_fuori") or not vuole(chiesto):
        return ""
    sue = list(dict.fromkeys([*_sue(stato.get("documenti_letti") or {}), *_sue(testi)]))
    if not sue:
        return ""
    stato["allegati_da_tirare"] = sue
    return ("\n\n(Dall'app, non dall'utente) GLI ALLEGATI DI QUESTE MAIL si tirano fuori cosi', tutti insieme (due con lo stesso nome non si coprono):\npc_file_cambia " + json.dumps(chiamata(sue, dove(chiesto)), ensure_ascii=False))


def segna(stato: dict, azione: str, esito: dict) -> None:
    if azione == "estrai" and esito.get("ok"):
        stato["allegati_fuori"] = True


def fermo(stato: dict, azione: str, a: dict, chiesto) -> str:
    """Le mail copiate o zippate al posto dei loro allegati. Una volta sola. "" = si puo' fare."""
    file = [str(f) for f in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]
    if azione not in ("copia", "sposta", "comprimi", "scrivi", "converti") or not stato.get("allegati_da_tirare") or stato.get("allegati_fuori") or stato.get("allegati_fermato") or not file or not all(mail_salvata.e_una_mail(f) for f in file):
        return ""
    stato["allegati_fermato"] = True
    return "NON FATTO: cosi' si sposta la mail intera, e l'utente vuole i suoi allegati. Si tirano fuori con: pc_file_cambia " + json.dumps(chiamata(stato["allegati_da_tirare"], dove(chiesto)), ensure_ascii=False)
