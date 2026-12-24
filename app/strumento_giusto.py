"""L'AI chiama uno strumento che non esiste, o gli da' un dato col nome sbagliato: si capisce cosa voleva (24/12/2026).

Provando Jack con un'AI vera: per mettere davanti una finestra ha chiamato «pc_porta_davanti», che non c'e' (e' un dato di pc_finestre). La risposta era
«di' all'utente che da qui non puoi farlo», e il lavoro finiva li'. Adesso il nome si corregge quando ce n'e' uno solo che va bene, se no Jack riceve i nomi
che gli somigliano e riprova. Cambia solo il nome: permessi, conferme e controlli arrivano dopo, sullo strumento vero, come sempre.
"""
from __future__ import annotations

import difflib
import re

_DI_TUTTI = {"spiegazione", "pensiero", "pc", "mi_aspetto", "manda_a"}   # ci sono ovunque: non dicono cosa vuole
_PREFISSI = re.compile(r"^(?:functions?|tools?|default_api|api|strument[oi])[.:/_-]+", re.I)


def _dati(t: dict) -> dict:
    return (t["function"].get("parameters") or {}).get("properties") or {}


def _obbligatori(t: dict) -> list[str]:
    return list((t["function"].get("parameters") or {}).get("required") or [])


def _pieno(v) -> bool:
    return v not in (None, "", [], {})


def argomenti(t: dict, a: dict) -> dict:
    """Gli stessi dati, con i nomi che lo strumento conosce: «nome» invece di «cosa» in pc_apri, «finestra» invece di «porta_davanti». Si tocca solo quando
    c'e' un dato solo che lo strumento non conosce e un posto solo dove puo' andare."""
    suoi = _dati(t)
    if not isinstance(a, dict) or not suoi:
        return a
    estranei = [k for k, v in a.items() if k not in suoi and k not in _DI_TUTTI and _pieno(v)]
    if len(estranei) != 1:
        return a
    mancano = [k for k in _obbligatori(t) if not _pieno(a.get(k))]
    posti = mancano or [k for k in suoi if k not in _DI_TUTTI and not _pieno(a.get(k))]
    if len(posti) != 1:
        return a
    valore, vuole = a[estranei[0]], suoi[posti[0]].get("type")
    if vuole == "string" and not isinstance(valore, (str, int, float)) or vuole in ("integer", "number") and not re.fullmatch(r"-?\d+(?:\.\d+)?", str(valore)) \
            or vuole in ("array", "object", "boolean"):
        return a
    return {**{k: v for k, v in a.items() if k != estranei[0]}, posti[0]: str(valore) if vuole == "string" else valore}


def con_i_nomi_giusti(nome: str, a: dict, tools: list[dict]) -> dict:
    t = next((t for t in tools if t["function"]["name"] == nome), None)
    return argomenti(t, a) if t else a


def correggi(nome: str, a: dict, tools: list[dict]) -> tuple[str, dict] | None:
    """(strumento vero, i suoi dati) se si capisce con certezza, se no None."""
    per_nome = {t["function"]["name"]: t for t in tools}
    if nome in per_nome:
        return None
    pulito = _PREFISSI.sub("", str(nome or "").strip()).replace("-", "_").replace(" ", "_").lower()
    if pulito in per_nome:
        return pulito, argomenti(per_nome[pulito], a)
    testa, _, resto = pulito.partition("_")
    famiglia = {n: t for n, t in per_nome.items() if n.startswith(testa + "_")}
    # Il nome di un dato usato come se fosse uno strumento: «pc_porta_davanti» e' pc_finestre con porta_davanti.
    con_quel_dato = [n for n, t in famiglia.items() if resto and resto in _dati(t) and resto not in _DI_TUTTI]
    if len(con_quel_dato) > 1 and "browser" not in pulito:  # «pc_tasti»: i tasti dello schermo, non quelli della finestra di Jack
        con_quel_dato = [n for n in con_quel_dato if "browser" not in n]
    if len(con_quel_dato) == 1:
        t = famiglia[con_quel_dato[0]]
        valori = [v for k, v in a.items() if k not in _DI_TUTTI and isinstance(v, (str, int, float)) and _pieno(v)]
        if _pieno(a.get(resto)) or len(valori) == 1:
            comuni = {k: v for k, v in a.items() if k in _DI_TUTTI and k in _dati(t) or k in _dati(t)}
            return con_quel_dato[0], {**comuni, resto: a.get(resto) or valori[0]}
    vicini = _vicini(pulito, famiglia or per_nome)
    if len(vicini) == 1:
        t = per_nome[vicini[0]]
        dati = argomenti(t, a)
        if all(_pieno(dati.get(k)) for k in _obbligatori(t)) and all(k in _dati(t) or k in _DI_TUTTI for k in dati):
            return vicini[0], dati
    return None


def _vicini(nome: str, tra) -> list[str]:
    """Quelli che si chiamano quasi cosi': «pc_scrivi» -> pc_scrivi_testo, «pc_apri_app» -> pc_apri."""
    dentro = [n for n in tra if n.startswith(nome + "_") or nome.startswith(n + "_")]
    if dentro:
        return dentro if len(dentro) == 1 else [max(dentro, key=len)] if all(nome.startswith(n + "_") for n in dentro) else dentro
    return difflib.get_close_matches(nome, list(tra), n=2, cutoff=0.82)


def simili(nome: str, tools: list[dict], quanti: int = 3) -> str:
    """Per la risposta quando non si capisce: gli strumenti che gli somigliano, con cosa fanno."""
    per_nome = {t["function"]["name"]: t for t in tools}
    pulito = _PREFISSI.sub("", str(nome or "")).replace("-", "_").lower()
    testa, _, resto = pulito.partition("_")
    famiglia = [n for n in per_nome if n.startswith(testa + "_")]
    pezzi = {p[:5] for p in resto.split("_") if len(p) > 3}
    voti = []
    for i, n in enumerate(famiglia):
        t = per_nome[n]
        testo = " ".join([n, *_dati(t), str(t["function"].get("description") or "")]).lower()
        voti.append((sum(p in n for p in pezzi) * 3 + sum(p in testo for p in pezzi) + difflib.SequenceMatcher(None, pulito, n).ratio(), -i, n))
    scelti = [n for v, _i, n in sorted(voti, reverse=True)[:quanti] if v >= 0.6]
    return "; ".join(f"{n} ({' '.join(str(per_nome[n]['function'].get('description') or '').split())[:150]})" for n in scelti)
