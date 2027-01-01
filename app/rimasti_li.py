"""«Me le dividi in cartelle come dice lei?»: dodici foto divise, e la tredicesima, che nel biglietto non c'era, e' rimasta dov'era senza che nessuno lo dicesse (1/1/2027).

Chi ha chiesto di dividere una cartella crede che sia stato diviso tutto. Quali file sono rimasti li' lo sa l'app: c'erano nell'elenco, e nessuno li ha spostati.
- quali(): i nomi rimasti nella cartella divisa, dello stesso tipo di quelli spostati. [] = nessuno, o non si sa di sicuro;
- dillo(): la risposta non ne parla: si aggiunge una riga, nella lingua dell'utente, senza un altro giro.
Solo regole. Sta sul server."""
from __future__ import annotations

import json
import re

from . import estranei, fatto_lingue, per_intero

_DIVIDERE = re.compile(r"(?i)\b(?:divid|divis|suddivi|smist|organizz|ordin|riordin|sistem|separ|raggrupp|una cartella per|in cartelle|nelle cartelle|sort|split|organi[sz]e|group|aufteil|sortier|trie[rz]?\b|range|separa|clasific|organiza)")
_ELENCO = re.compile(r"\A(?:[^\n:]{1,40}: )?[^\n]{1,400}: (?:\d{1,5} cartell[ae], )(\d{1,5}) file\.?\s*$", re.M)
_VOCE = re.compile(r"(?m)^- ([^\n/]{1,200}?\.[A-Za-z0-9]{1,5}) — ")
_SPOSTATI = re.compile(r"\A(?:[^\n:]{1,40}: )?(?:Spostat[oi]|Copiat[oi]) in ")
_NEL_CESTINO = re.compile(r"\A(?:[^\n:]{1,40}: )?Nel cestino")
_DICE = {"it": ("«{}» non l'ho messo in nessuna cartella: è rimasto dov'era.", "{} non li ho messi in nessuna cartella: sono rimasti dov'erano."), "en": ("I didn't put “{}” in any folder: it's still where it was.", "I didn't put {} in any folder: they're still where they were."),
         "de": ("«{}» habe ich in keinen Ordner gelegt: Die Datei ist noch dort, wo sie war.", "{} habe ich in keinen Ordner gelegt: Sie sind noch dort, wo sie waren."), "fr": ("Je n'ai rangé «{}» dans aucun dossier : il est resté à sa place.", "Je n'ai rangé {} dans aucun dossier : ils sont restés à leur place."),
         "es": ("No he puesto «{}» en ninguna carpeta: sigue donde estaba.", "No he puesto {} en ninguna carpeta: siguen donde estaban."), "pt": ("Não pus «{}» em nenhuma pasta: continua onde estava.", "Não pus {} em nenhuma pasta: continuam onde estavam.")}
_CHIEDE_IN_FONDO = re.compile(r"(?<=[.!:\n])[^.!?\n]{1,300}\?\Z")
_TANTI = 6


def _corto(x) -> str:
    return re.split(r"[\\/]+", str(x or "").strip().rstrip("\\/"))[-1].lower()


def _passi(stato: dict) -> list[tuple[str, dict, str]]:
    esiti = {m.get("tool_call_id"): str(per_intero.di(m.get("content")) or "") for m in stato.get("messages") or [] if m.get("role") == "tool"}
    fuori = []
    for m in stato.get("messages") or []:
        for c in m.get("tool_calls") or []:
            f = c.get("function") or {}
            if c.get("id") not in esiti or not str(f.get("name") or "").startswith("pc_file"):
                continue
            try:
                a = json.loads(f.get("arguments") or "{}")
            except (ValueError, TypeError, RecursionError):
                continue
            if isinstance(a, dict):
                fuori.append((str(a.get("azione") or ""), a, esiti[c["id"]]))
    return fuori


def quali(stato: dict) -> list[str]:
    if not _DIVIDERE.search(str(estranei.intera(stato) or "")[:4000]):
        return []
    elenchi, via, dove = {}, {}, {}
    for azione, a, esito in _passi(stato):
        cartella = _corto(a.get("cartella"))
        if azione == "elenca" and not a.get("cerca") and cartella not in elenchi and (m := _ELENCO.search(esito[:1200])):
            nomi = _VOCE.findall(esito)
            if len(nomi) == int(m[1]):   # un elenco a meta' non dice chi manca
                elenchi[cartella] = nomi
        elif _SPOSTATI.match(esito) or _NEL_CESTINO.match(esito):
            file = a.get("file")
            file = file if isinstance(file, list) else [file]
            if not cartella and len(case := {_corto(re.split(r"[\\/][^\\/]*$", str(f))[0]) for f in file if re.search(r"[\\/]", str(f))}) == 1:
                cartella = case.pop()
            if any(not isinstance(f, str) or re.search(r"[*?]", f) for f in file):
                return []   # «*.jpg»: quali erano lo sa il computer
            via.setdefault(cartella, set()).update(_corto(f) for f in file)
            if _SPOSTATI.match(esito):
                dove.setdefault(cartella, {}).setdefault(_corto(a.get("in")), []).extend(file)
        elif azione not in ("elenca", "leggi", "cerca") and not re.match(r"\s*(?:Errore|NON |FERMATO)", esito):
            return []   # rinominati, zippati, annullati: i nomi di prima non valgono piu'
    if len(dove) != 1:
        return []
    cartella, gruppi = next(iter(dove.items()))
    spostati = [f for g in gruppi.values() for f in g]
    if len(gruppi) < 2 or len(spostati) < 4 or cartella not in elenchi or cartella in gruppi:
        return []
    tipi = {f.rsplit(".", 1)[-1].lower() for f in spostati if "." in str(f)}
    return [n for n in elenchi[cartella] if n.lower() not in via[cartella] and n.rsplit(".", 1)[-1].lower() in tipi]


def dillo(stato: dict, risposta):
    if not isinstance(risposta, str) or len(risposta) < 20 or stato.get("detto_no"):
        return risposta
    muti = [n for n in quali(stato) if not re.search(rf"(?i)(?<!\w){re.escape(n.rsplit('.', 1)[0])}(?!\w)", risposta)]
    lingua = fatto_lingue.lingua(estranei.intera(stato)) if muti else ""
    if not muti or len(muti) > _TANTI or lingua not in _DICE:
        return risposta
    uno, tanti = _DICE[lingua]
    riga = uno.format(muti[0]) if len(muti) == 1 else tanti.format(", ".join(f"«{n}»" for n in muti))
    prima, chiede = risposta.rstrip(), ""
    if (m := _CHIEDE_IN_FONDO.search(prima)) and m.start():
        prima, chiede = prima[:m.start()].rstrip(), "\n\n" + m[0].strip()
    return prima + "\n\n" + riga + chiede
