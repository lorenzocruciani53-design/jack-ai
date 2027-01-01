"""Nel curriculum c'era una riga che non aveva detto nessuno (1/1/2027).

Provando Jack con un'AI vera: «da novembre lavoro alla mensa come aiuto cuoca, scritto come gli altri». Le altre voci hanno una riga con le mansioni, e l'AI ne ha inventata una («preparazione e distribuzione pasti, pulizia
degli utensili…»). Ci sta, ma in un curriculum quello che c'è scritto lo firma lei, e la risposta non ne parlava. Qui l'app glielo dice, e le fa vedere la riga.
Solo nei documenti che parlano di una persona e valgono per altri (curriculum, referenze, attestati, dichiarazioni), e solo per una frase fatta quasi tutta di parole mai dette e mai lette. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from . import estranei, ragionamento
from .quale_riga import liscio

_CHE_DOCUMENTO = re.compile(r"\b(?:curricul\w*|cv|resume|lebenslauf|referenz\w*|attestat\w*|certificat\w*|dichiarazion\w*|autocertificazion\w*|lettera di presentazione)\b")
_INVENTA = re.compile(r"\b(?:inventa\w*|scrivi (?:tu|qualcosa)|di fantasia|d'esempio|pensaci tu|fai tu|come (?:vuoi|ti pare|credi)|invent|make (?:it )?up)\b")
_DETTO = re.compile(r"\b(?:(?:l'|le |li |la |lo )?ho (?:scritt\w|aggiunt\w|mess\w) (?:io|una (?:riga|frase|descrizion\w+))|mansion\w+|descrizion\w+|controlla (?:la|le|quell\w|se)|se (?:non va|vuoi) (?:bene|cambiar\w+)|non me l'(?:hai|avevi) dett\w)\b")


def _gambi(t: str) -> list[str]:
    return [p[:6] for p in re.findall(r"[^\W\d_]{4,}", liscio(t))]


def righe(stato: dict) -> list[str]:
    """Le frasi messe adesso in un documento cosi', che non vengono ne' dall'utente ne' da quello che ha letto."""
    chiesto = estranei.intera(stato)
    if _INVENTA.search(liscio(chiesto)[:20_000]):
        return []
    sapute = None
    fuori: list[str] = []
    for nome, a, esito in list(stato.get("fatti_pc") or [])[-60:]:
        if nome != "pc_file_cambia" or ragionamento.fallito(nome, str(esito)):
            continue
        try:
            a = json.loads(a) if isinstance(a, str) else a
        except ValueError:   # tagliata: i primi 400 caratteri
            a = {k: (json.loads(f'"{v}"') if "\\" in v else v) for k, v in re.findall(r'"(azione|file|cerca|testo)": ?"((?:[^"\\]|\\.)*)', str(a)) if not v.endswith("\\")}
        if not isinstance(a, dict) or a.get("azione") not in ("cambia_testo", "aggiungi", "aggiungi_testo"):
            continue
        if not _CHE_DOCUMENTO.search(liscio(f"{a.get('file')}".replace("_", " ")) + " " + (liscio(chiesto)[:4000] if len(liscio(chiesto)) < 4000 else "")):
            continue
        if sapute is None:
            sapute = set(_gambi(chiesto[:30_000])) | {g for v in (stato.get("documenti_letti") or {}).values() for g in _gambi(str(v)[:60_000])}
        c_era = liscio(str(a.get("cerca") or ""))
        for r in str(a.get("testo") or "").split("\n"):
            sue = _gambi(r)
            if len(sue) >= 4 and liscio(r) not in c_era and sum(g in sapute for g in sue) <= 0.5 * len(sue) and r.strip() not in fuori:
                fuori.append(r.strip())
    return fuori


def dillo(stato: dict, risposta):
    if not isinstance(risposta, str) or not (sue := righe(stato)):
        return risposta
    piano = liscio(risposta)
    sue = [r for r in sue if not (sum(g in piano for g in set(_gambi(r))) >= 0.6 * len(set(_gambi(r))) and _DETTO.search(piano))]
    if not sue:
        return risposta
    return risposta.rstrip() + "\n\n" + f"Questo non me l'avevi detto, l'ho scritto io: «{'» e «'.join(r[:160] for r in sue[:3])}». Controlla che sia giusto."
