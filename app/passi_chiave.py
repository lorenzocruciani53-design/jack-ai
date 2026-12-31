"""«1 Copia → 2 Incolla → 3 Salva»: una chiave che passa da un sito a un altro (31/12/2026, Lorenzo: «mi dicevi copia questo, in enorme, e poi la schermata 2 in alto si chiamava 2 incolla»).

Il pannello del Browser fa vedere a che punto si e', e le due schede prendono il nome del loro passo (static/pannello-browser.js). Vale quando la chiave la passa Jack (pc_browser_copia e
pc_browser_incolla, da ai_router._esegui_browser) e quando la passa l'utente coi clic fatti vedere nella pagina (guida_chiave.py). Qui ci sono solo i nomi dei siti: la chiave il server non la vede mai."""
from __future__ import annotations

import json

from . import estranei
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
