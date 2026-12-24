"""Una libreria di Jack ha un difetto di sicurezza conosciuto? Una volta al giorno si chiede al registro pubblico delle falle.

Le versioni sono ferme (scripts/blocca_librerie.py), quindi una correzione non arriva da sola: qualcuno deve dire «questa va
cambiata», e lo dice la sentinella a chi gestisce Jack. Si chiede a osv.dev (gratis, senza chiave) col nome e la versione di ogni
libreria, cioe' con gli elenchi che chiunque legge su GitHub: dati delle persone, da qui, non ne escono.

Quando ne esce una: scripts/blocca_librerie.py --nuove, tutte le prove, e si pubblica. Se la parte difettosa Jack non la usa si
scrive in NON_CI_TOCCA, col perche'.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

import httpx

from .tentativi import Registro

RADICE = Path(__file__).resolve().parent.parent
REGISTRO = "https://api.osv.dev/v1"
ELENCHI = ("requirements.txt", "requirements_finestra.txt", "desktop/librerie.txt", "desktop/attrezzi.txt", "mobile/librerie.txt")
ANDROID = "mobile/package-lock.json"
OGNI = 24 * 3600           # si guarda una volta al giorno
DOPO_UN_ERRORE = 3600      # il registro non risponde: si riprova fra un'ora
SI_RIDICE = 7 * 86400      # la stessa cosa si ridice dopo una settimana, anche se intanto il server si riavvia
DETTAGLI = 60              # quante schede si leggono al massimo in un giro

_MAC_INTEL = ("sta solo nei Jack per i Mac con Intel (dalla 49 li' non c'e' piu'), che ci riconoscono la firma degli aggiornamenti e "
              "nient'altro: ne' certificati ne' messaggi cifrati")
# «libreria versione falla»: perche' Jack puo' stare tranquillo. Guardate una per una.
NON_CI_TOCCA = {
    "cryptography 48.0.1 CVE-2026-69247": _MAC_INTEL,
    "cryptography 48.0.1 CVE-2026-69248": _MAC_INTEL,
    "cryptography 48.0.1 CVE-2026-69249": _MAC_INTEL,
    "pillow 13.0.0 CVE-2026-137940": "riguarda ImageMath, che Jack non usa (e una versione corretta ancora non c'e')",
}

_dette = Registro("falle", tenuta=SI_RIDICE)
_stato = {"prossima": time.time() + 600, "vista": 0.0, "problema": ""}   # la prima volta con calma, a server ormai avviato


def librerie() -> list[tuple[str, str, str]]:
    """(registro, nome, versione) di tutto quello che gira sul server o arriva a chi usa Jack."""
    trovate = set()
    for nome in ELENCHI:
        file = RADICE / nome
        if file.is_file():
            for libreria, versione in re.findall(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s;\\]+)", file.read_text(encoding="utf-8"), re.M):
                trovate.add(("PyPI", libreria.lower(), versione))
    if (RADICE / ANDROID).is_file():
        for dove, pezzo in json.loads((RADICE / ANDROID).read_text(encoding="utf-8")).get("packages", {}).items():
            if dove and not pezzo.get("dev"):  # quelli «dev» servono solo a costruire l'app, e leggono solo file nostri
                trovate.add(("npm", dove.split("node_modules/")[-1], str(pezzo.get("version"))))
    return sorted(trovate)


def _nome(sigle: set[str]) -> str:
    """Di una falla con piu' sigle, quella che conoscono tutti."""
    return min(sigle, key=lambda s: (not s.startswith("CVE-"), not s.startswith("GHSA-"), s))


def cerca() -> list[str]:
    """Le falle che contano, come «libreria versione sigla». Se il registro non risponde solleva httpx.HTTPError o ValueError."""
    elenco = librerie()
    if not elenco:
        raise ValueError("nessun elenco di librerie")
    with httpx.Client(timeout=30) as rete:
        r = rete.post(f"{REGISTRO}/querybatch", json={"queries": [
            {"package": {"ecosystem": registro, "name": nome}, "version": versione} for registro, nome, versione in elenco]})
        r.raise_for_status()
        risposte = r.json()["results"]
        if len(risposte) != len(elenco):
            raise ValueError("risposta a meta'")
        schede: dict[str, dict] = {}
        fuori = []
        for (_registro, nome, versione), risposta in zip(elenco, risposte):
            gruppi: list[dict] = []  # la stessa falla arriva da piu' elenchi, con sigle diverse
            for voce in (risposta or {}).get("vulns") or []:
                sigla = str(voce["id"])
                if sigla not in schede and len(schede) < DETTAGLI:
                    s = rete.get(f"{REGISTRO}/vulns/{sigla}")
                    s.raise_for_status()
                    schede[sigla] = s.json()
                scheda = schede.get(sigla, {})
                if scheda.get("withdrawn"):
                    continue
                sigle = {sigla, *map(str, scheda.get("aliases") or [])}
                peso = str((scheda.get("database_specific") or {}).get("severity") or "").upper()
                stessi = [g for g in gruppi if g["sigle"] & sigle]
                gruppi = [g for g in gruppi if g not in stessi]
                gruppi.append({"sigle": sigle.union(*(g["sigle"] for g in stessi)), "pesi": {peso, *(p for g in stessi for p in g["pesi"])} - {""}})
            for g in gruppi:
                nota = any(f"{nome} {versione} {s}" in NON_CI_TOCCA for s in g["sigle"])
                if not nota and g["pesi"] != {"LOW"}:
                    fuori.append(f"{nome} {versione} {_nome(g['sigle'])}")
    return sorted(set(fuori))


def _frase(falle: list[str]) -> str:
    if not falle:
        return ""
    per_libreria: dict[str, list[str]] = {}
    for f in falle:
        libreria, _, sigla = f.rpartition(" ")
        per_libreria.setdefault(libreria, []).append(sigla)
    nomi = [f"{n} ({', '.join(s[:2])}{' e altri' if len(s) > 2 else ''})" for n, s in per_libreria.items()]
    altre = f" e altre {len(nomi) - 4}" if len(nomi) > 4 else ""
    return (("Una libreria usata da Jack ha un difetto di sicurezza conosciuto" if len(nomi) == 1
             else f"{len(nomi)} librerie usate da Jack hanno un difetto di sicurezza conosciuto")
            + f": {', '.join(nomi[:4])}{altre}. Va messa la versione corretta: chiedilo nella chat della sicurezza.")


def guarda(adesso: float | None = None) -> bool:
    """Se e' ora chiede al registro. True quando ha una risposta nuova (vedi problema())."""
    adesso = time.time() if adesso is None else adesso
    if adesso < _stato["prossima"]:
        return False
    _stato["prossima"] = adesso + DOPO_UN_ERRORE
    falle = cerca()
    _stato.update(prossima=adesso + OGNI, vista=adesso, problema=_frase(falle))
    return True


def problema() -> str:
    return _stato["problema"]


def da_dire(adesso: float | None = None) -> bool:
    """False se la stessa cosa e' gia' stata detta questa settimana: il server si riavvia spesso, l'avviso no."""
    adesso = time.time() if adesso is None else adesso
    if not _stato["problema"]:
        return False
    chiave = hashlib.sha256(_stato["problema"].encode()).hexdigest()[:24]
    if any(adesso - q < SI_RIDICE for q in _dette.get(chiave, ())):
        return False
    _dette[chiave] = [adesso]
    return True


def a_posto() -> str:
    """Per la pagina di gestione: niente «tutto a posto» se nessuno ha ancora guardato."""
    if not _stato["vista"]:
        return "Non ancora controllate da quando il server è acceso."
    ore = int((time.time() - _stato["vista"]) // 3600)
    quando = "poco fa" if ore < 1 else "un'ora fa" if ore == 1 else f"{ore} ore fa"
    return f"Controllate {quando}: nessuna ha difetti di sicurezza conosciuti che toccano Jack."


def azzera() -> None:
    """Per i test."""
    _dette.clear()
    _stato.update(prossima=0.0, vista=0.0, problema="")
