"""«1 Copia → 2 Incolla → 3 Salva»: una chiave che passa da un sito a un altro (chiesto così il 31/12/2026: «mi dicevi copia questo, in enorme, e poi la schermata 2 in alto si chiamava 2 incolla»).

Il pannello del Browser fa vedere a che punto si e', e le due schede prendono il nome del loro passo (static/pannello-browser.js). Vale quando la chiave la passa Jack (pc_browser_copia e
pc_browser_incolla, da ai_router._esegui_browser) e quando la passa l'utente coi clic fatti vedere nella pagina (guida_chiave.py). Qui ci sono solo i nomi dei siti: la chiave il server non la vede mai."""
from __future__ import annotations

import json
import re

from . import elenco_visto, estranei
from . import guida_strade as strade
from . import rischi


def _casa(sito: str) -> str:
    sito = str(sito or "").strip()
    return rischi.casa(sito if "://" in sito else f"https://{sito}/") if sito else ""


def segna(stato: dict, fatti: int, da: str, a: str) -> None:
    """I passi li fa l'utente, e lo dice la guida (guida_chiave.py)."""
    _segna(stato, fatti, da, a)


def _segna(stato: dict, fatti: int, da: str = "", a: str = "", **altro) -> None:
    p = stato.setdefault("passi_chiave", {"da": "", "a": "", "fatti": -1})
    prima = dict(p)
    p.update(da=_casa(da) or p["da"], a=_casa(a) or p["a"], fatti=fatti)
    if p != prima or altro:
        _dillo(p, **altro)


def _dillo(p: dict, **altro) -> None:
    from . import ai_router
    ai_router._evento("passi", json.dumps({**p, **altro}) if p["da"] != p["a"] else "")   # da una pagina all'altra dello stesso sito non c'e' una seconda scheda da far vedere


def comincia(stato: dict) -> None:
    """Prima di aprire il primo sito. «Prendi la chiave da OpenRouter e mettila su Render»: i passi si sanno gia'."""
    if "passi_guardati" in stato:
        return
    stato["passi_guardati"] = True
    if "passi_chiave" not in stato and (due := strade.da_e_a(estranei.chiesto_da_lui(stato))):
        _segna(stato, 0, due[0][1], due[1][1])


def si_incolla(stato: dict, sito: str) -> None:
    """La chiave c'e', ed e' arrivata davanti al campo: adesso si chiede il si' all'utente."""
    if stato.get("chiave_copiata"):
        _segna(stato, 1, stato["chiave_copiata"].get("da") or "", sito)


def al_gesto(stato: dict, nome: str, sito: str, elemento: str) -> None:
    """Un gesto riuscito nel browser: copiare, incollare, e premere «Salva» in quel sito li'."""
    p = stato.get("passi_chiave") or {}
    if nome == "pc_browser_copia" and stato.get("chiave_copiata"):
        _segna(stato, 1, stato["chiave_copiata"].get("da") or "")
    elif nome == "pc_browser_incolla":
        _segna(stato, 2, a=sito)
    elif nome == "pc_browser_clicca" and p.get("fatti") == 2 and _casa(sito) == p["a"] and strade.la_salva([strade.piano(elemento)]):
        _segna(stato, 3)


# La chiave l'AI non l'ha mai vista: quando la «scrive», la inventa. Con un'AI vera, nel campo «value»: prima niente, poi «chiave-api-modelliverdolini», e sul server e' finita quella (31/12/2026).
_NE_PARLA = re.compile(r"\b(?:incoll\w*|past(?:e|ing|ed)|copiat\w*|copied|clipboard|chiav\w*|keys?|token|secret|segret\w*|credenzial\w*|api)\b", re.I)
_INCOLLA = re.compile(r"\b(?:incoll\w*|past(?:e|ing|ed)|copiat\w*|copied|clipboard)\b", re.I)
_E_LA_CHIAVE = re.compile(r"\b(?:value|valore|valor|wert|valeur|key|chiave|token|secret|segret\w*|password)\b", re.I)
_ALTRO_CAMPO = re.compile(r"\b(?:name|nome|nombre|nom|label|etichett\w*|title|titolo|descri\w*|not[ae]|comment\w*|search|cerca|e-?mail|user\w*|utente|url|host|project|progetto)\b", re.I)
_SEGNAPOSTO = re.compile(r"[\W_x•…]{3,}|sk-.*|[<\[{$].*", re.I | re.S)


def _piano(testo) -> str:
    return " ".join(re.sub(r"[_\-./]", " ", str(testo or "")).split())


def da_incollare(stato: dict, a: dict, sito: str) -> dict | None:
    """Sta per scrivere con le sue parole una chiave che ha copiato e non ancora incollato: si incolla quella vera. None = e' un altro campo, o lo ha detto l'utente."""
    copiata, campo, testo = stato.get("chiave_copiata"), _piano(elenco_visto._senza_tipo(a.get("nome"))), str(a.get("testo") or "").strip()
    if not copiata or (stato.get("passi_chiave") or {}).get("fatti") != 1 or not sito or _casa(sito) == _casa(copiata.get("da") or "") or a.get("file") or _ALTRO_CAMPO.search(campo):
        return None
    quella = {k: a[k] for k in ("mano", "nome", "numero", "spiegazione", "pc") if a.get(k)}
    vicini = [_piano(v[1]).lower() for v in elenco_visto._elenco(stato, "pc_browser_scrivi", a).values() if "testo" in str(v[0])]
    nome_e_valore = campo.lower() == "key" and any(re.fullmatch(r"value|valore?", v) for v in vicini)   # «Key» e «Value»: nel primo va il nome
    # «incolla il valore della chiave API copiata nel campo value», e nel testo il nome della variabile, scritto un momento prima nel campo accanto
    if _E_LA_CHIAVE.search(campo) and not nome_e_valore and (_INCOLLA.search(_piano(a.get("spiegazione"))) or testo and testo == (stato.get("browser_scritto") or {}).get(str(a.get("mano") or 1))):
        return quella
    if testo and (testo.lower() in estranei.intera(stato).lower() or re.fullmatch(r"[A-Z][A-Z0-9_]{2,60}", testo)):   # il nome della variabile
        return None
    if nome_e_valore:
        return None
    dice = bool(_NE_PARLA.search(_piano(a.get("spiegazione"))))
    if not (_E_LA_CHIAVE.search(campo) and (not testo or dice or _NE_PARLA.search(_piano(testo)) or _SEGNAPOSTO.fullmatch(testo)) or dice and (not testo or _NE_PARLA.search(_piano(testo)) or _SEGNAPOSTO.fullmatch(testo))):
        return None
    return quella


_DICE_MESSA = re.compile(r"\b(?:inserit|mess|incollat|aggiunt|impostat|salvat|configurat|aggiornat|collegat)[oaie]\b|(?:^|[\n.!]\s{0,3})(?:fatto|done)\b|\b(?:added|pasted|saved|updated|configured|set up)\b", re.I)
_DICE_DI_NO = re.compile(r"\b(?:non|manca|resta da|devi|not|n't|quando hai|scrivimi)\b", re.I)


def manca(stato: dict, risposta: str) -> str:
    """Dice che la chiave e' a posto, e l'ha soltanto copiata. "" = va bene."""
    p, copiata = stato.get("passi_chiave") or {}, stato.get("chiave_copiata")
    if not copiata or p.get("fatti") != 1 or not p.get("a") or p["a"] == p["da"] or not _DICE_MESSA.search(risposta) or _DICE_DI_NO.search(risposta):
        return ""
    return (f"La chiave l'hai copiata da {p['da']}, ma su {p['a']} non l'hai mai incollata: quello che c'e' la' non e' la chiave. Apri la pagina dove va messa, usa pc_browser_incolla nel campo giusto "
            "(non scriverla tu: non l'hai mai vista), poi salva.")


def resta(stato: dict) -> None:
    """La risposta finisce a meta' strada, con una pagina che aspetta l'utente: i passi restano da vedere finche' non torna."""
    if p := stato.get("passi_chiave"):
        _dillo(p, resta=True)


def da_salvare(stato: dict) -> dict:
    """Con «fatto» si riparte da li': la chiave e' ancora sul PC, e senza saperlo Jack tornava indietro a copiarla (tanti siti la fanno vedere una volta sola)."""
    return {k: stato[k] for k in ("chiave_copiata", "passi_chiave") if isinstance(stato.get(k), dict)}


def riprendi(stato: dict, salvati) -> None:
    salvati = salvati if isinstance(salvati, dict) else {}
    c, p = salvati.get("chiave_copiata"), salvati.get("passi_chiave")
    if isinstance(c, dict) and isinstance(c.get("da"), str) and isinstance(c.get("lungo"), int):
        stato["chiave_copiata"] = {"da": c["da"][:80], "lungo": c["lungo"]}
    if isinstance(p, dict) and isinstance(p.get("da"), str) and isinstance(p.get("a"), str) and p.get("fatti") in (0, 1, 2, 3):
        stato["passi_chiave"] = {"da": p["da"][:80], "a": p["a"][:80], "fatti": p["fatti"]}
        _dillo(stato["passi_chiave"])
