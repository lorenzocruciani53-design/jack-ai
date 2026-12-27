"""Cinque schede da registrare, tre registrate, e «Fatto, sono tutte inserite» (27/12/2026).

Con un'AI vera: il programma non ha accettato la quarta, l'app gliel'ha detto («Restano 2»), lei ha corretto un campo, non ha piu' premuto «Salva» e ha raccontato di averle messe tutte. Quante ne restano lo sa l'app, senza chiederlo
a nessuno: prima si rimanda indietro con la chiamata gia' pronta, e se insiste la verita' finisce in fondo alla risposta.
Solo codice, sul server."""
from __future__ import annotations

import json
import re

from . import pc_pagina
from .quale_riga import liscio

CHIAVE = "schede_che_restano"
_LO_AMMETTE = re.compile(r"\bnon (?:l'ho|le ho|li ho|ho|sono|e|sono stat\w|e stat\w)(?: \w{1,12}){0,3}? (?:registrat|inserit|aggiunt|mess|riuscit|salvat|accettat|pres)\w*|\bne? ?(?:mancan?o?|restan?o?|rimangono|rimane)\b|\bstill (?:missing|to do)\b|\b(?:couldn't|could not|didn't|did not) (?:register|add|save|enter)\b"
                         r"|\bnicht (?:eingetragen|gespeichert|hinzugefugt)\b|\bfehl(?:t|en)\b|\bpas (?:enregistre|ajoute|pu)\w*|\bfalta\w*\b|\bno (?:he|se han) (?:registrado|anadido|guardado)\b|\bnao (?:registei|adicionei|guardei|consegui)\b")


def _nome(r: dict) -> str:
    return " ".join(str(next((v for k, v in r.items() if k.lower() != "riga" and isinstance(v, str) and v.strip()), "")).split())[:80]


def segna(stato: dict, dove: str, pulsante: str, da_qui: list[dict]) -> None:
    """pc_ognuno si e' fermato: le righe da qui in poi non sono registrate."""
    if restano := [dict(r) for r in da_qui if len(_nome(r)) >= 2]:
        stato[CHIAVE] = {"dove": dove, "pulsante": pulsante, "righe": restano}


def registrata(stato: dict, r: dict) -> None:
    """Una riga e' andata: se era fra quelle che restavano, non resta piu'."""
    if resta := stato.get(CHIAVE):
        resta["righe"] = [x for x in resta["righe"] if liscio(_nome(x)) != liscio(_nome(r))]
        if not resta["righe"]:
            stato.pop(CHIAVE, None)


def premuto(stato: dict, nome: str, a: dict, esito) -> None:
    """Quella rimasta a meta' l'ha corretta a mano e ha premuto «Salva»: una in meno."""
    resta = stato.get(CHIAVE)
    if not resta or nome not in ("pc_clicca_elemento", "pc_browser_clicca", "pc_clicca") or not isinstance(esito, str) or esito.startswith(("NON ", "Errore", "FERMATO", "PAUSA", "SENZA EFFETTO")):
        return
    if pc_pagina.corto(pc_pagina.nome_pulito(str(a.get("nome") or ""))).endswith(pc_pagina.corto(resta["pulsante"])):
        registrata(stato, resta["righe"][0])


def restano(stato: dict) -> list[str]:
    """I nomi di quelle che non sono ne' registrate ne' in vista nell'elenco del programma."""
    resta = stato.get(CHIAVE)
    if not resta:
        return []
    viste = _in_vista(stato)
    return [n for n in map(_nome, resta["righe"]) if liscio(n).strip() not in viste]


def _in_vista(stato: dict) -> set[str]:
    righe = [t for tt in (stato.get("righe_delle_finestre") or {}).values() for t in tt] + [str(v[1]) for e in (stato.get("elenchi_pc") or {}).values() for v in e.values() if v[0] in ("voce di elenco", "riga")]
    return {liscio(c).strip() for t in righe for c in str(t).split("|")}


def mai_scritte(stato: dict) -> list[str]:
    """Le registra una per una, a mano: di cinque ne ha scritte quattro, e «la quinta e' salvata, e' l'elenco che non la mostra» (AI vera, 27/12/2026). Vale quando almeno una l'ha scritta: allora le sta registrando."""
    voluti = (stato.get("da_registrare") or ((), None))[0]
    if not voluti:
        return []
    scritti = {liscio(str(t)).strip() for t in stato.get("scritti_pc") or ()}
    viste = _in_vista(stato)
    fuori = [t for t in voluti if liscio(t).strip() not in scritti and liscio(t).strip() not in viste]
    return [] if len(fuori) == len(voluti) else fuori


def _tace(risposta: str, nomi: list[str]) -> bool:
    """Non dice che ne mancano. Conta solo la frase che parla di una di quelle, o di quante ne restano."""
    piatta = liscio(risposta[:20_000]).replace("’", "'")
    return not any(_LO_AMMETTE.search(p) and (re.search(r"\d|\baltr\w|\bquest\w|\b(?:due|tre|quattro|cinque)\b", p) or any(liscio(n) in p for n in nomi)) for p in re.split(r"[.!?\n;]", piatta) if p)


def nota(stato: dict, risposta) -> str:
    """Prima di rispondere, detto a Jack. "" = va bene."""
    nomi = restano(stato)
    if not nomi and isinstance(risposta, str) and (mai := mai_scritte(stato)) and _tace(risposta, mai):
        return (f"il lavoro non e' finito: {', '.join(f'«{n}»' for n in mai[:12])} non {'e' if len(mai) == 1 else 'sono'} registrat{'o' if len(mai) == 1 else 'i'}: nel programma non {'l' if len(mai) == 1 else 'li '}"
                f"{"'" if len(mai) == 1 else ''}hai mai scritt{'o' if len(mai) == 1 else 'i'}. Fallo adesso, coi dati del documento che hai letto: apri il modulo se non e' gia' aperto, e una chiamata sola di pc_ognuno con «fai»: «compila».")
    if not nomi or not isinstance(risposta, str) or not _tace(risposta, nomi):
        return ""
    resta = stato[CHIAVE]
    righe = [r for r in resta["righe"] if _nome(r) in nomi][:12]
    pronta = json.dumps({"dove": resta["dove"], "fai": "compila", "righe": righe, "pulsante": resta["pulsante"]}, ensure_ascii=False)[:5000]
    return (f"il lavoro non e' finito: {', '.join(f'«{n}»' for n in nomi[:12])} non {'e' if len(nomi) == 1 else 'sono'} registrat{'a' if len(nomi) == 1 else 'e'}, il programma si era fermato li'. Falle adesso, correggendo il dato che non accettava "
            f"(se il modulo a meta' e' ancora aperto chiudilo prima con «Annulla»): pc_ognuno con {pronta}")


def verita(stato: dict, risposta: str) -> str:
    """Quello che si aggiunge in fondo se insiste. "" = niente."""
    nomi = restano(stato) or mai_scritte(stato)
    if not nomi or not _tace(risposta, nomi):
        return ""
    return f"Attenzione: queste schede non le ho registrate: {', '.join(nomi[:12])}."
