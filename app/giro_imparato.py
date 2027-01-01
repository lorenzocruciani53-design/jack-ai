"""Il secondo giro uguale al primo lo fa l'app (1/1/2027).

Provando Jack con un'AI vera: quattro articoli da aggiornare in un programma di magazzino, e per ognuno gli stessi sei gesti (codice, Cerca, la riga, Apri scheda, la quantita', Salva), ognuno con una domanda all'AI: 45 in tutto.
Del primo giro si sa gia' tutto: dopo il codice sono venuti «Cerca», la riga e «Apri scheda». Quando l'AI scrive il codice del secondo nello stesso campo, quei gesti li fa l'app di seguito, e si ferma davanti alla scheda
aperta: che cosa scriverci e quando salvare lo decide l'AI.
- fila(): gli argomenti di pc_passi, o None. Solo dopo un giro finito bene (salvato), solo clic che cercano, scelgono e aprono: mai uno che salva, manda o toglie;
- nota(): che cosa e' stato fatto in piu', detto all'AI.
Ogni gesto passa dai controlli di sempre (passi_pc.py): al primo che non torna ci si ferma. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from . import elenco_visto, ha_risposto, pc_pagina, per_intero
from .quale_riga import liscio

_SCRIVE, _CLICCA = {"pc_scrivi_testo": "schermo", "pc_browser_scrivi": "browser"}, {"pc_clicca_elemento": "schermo", "pc_browser_clicca": "browser"}
_TASTI, _INVIO = {"pc_premi_tasti": "schermo", "pc_browser_tasti": "browser"}, re.compile(r"(?i)^\s*(?:invio|enter|return)\s*$")
_NON_ANDATA = ("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON", "FERMO", "Hai ")
_NIENTE = re.compile(r"(?i)non e' cambiato niente|SENZA EFFETTO|nessun(?:o|a)?\s(?:\w+\s)?(?:trovat|risultat|corrisp)|il programma ha risposto «")
_CERCA_E_APRE = re.compile(r"(?i)^(?:cerc|trov|filtr|vai$|mostr|vedi|visualizz|apri|dettagl|scheda|modifica(?: scheda)?$|find|search|open|show|view|details|edit$|suche|öffne|chercher|ouvrir|buscar|abrir)")
_CLICCATO = re.compile(r"\ACliccat[oa] (?:due volte )?«([^»\n]{1,160})»")
_MASSIMO = 4


def _gesti(stato: dict) -> list[dict]:
    """I gesti riusciti di questa richiesta, in fila: {"fa": scrive | clicca, "dove", "nome", "testo", "a"}."""
    esiti = {m.get("tool_call_id"): str(per_intero.di(m.get("content")) or "") for m in stato.get("messages") or [] if m.get("role") == "tool"}
    fuori = []

    def uno(nome, a, esito):
        if not isinstance(a, dict) or esito.startswith(_NON_ANDATA):
            return
        if nome in _TASTI and _INVIO.match(str(a.get("tasti") or "")):   # cerca con Invio, al posto di «Cerca»
            fuori.append({"fa": "invio", "dove": _TASTI[nome], "nome": "Invio", "testo": "", "a": a, "niente": bool(_NIENTE.search(esito[:900]))})
        if nome not in _SCRIVE and nome not in _CLICCA:
            return
        scrive = nome in _SCRIVE
        suo = str(a.get("nome") or "")
        if not scrive and (m := _CLICCATO.match(esito)):   # «1» era la prima riga: il PC dice quale ha cliccato
            suo = m[1]
        fuori.append({"fa": "scrive" if scrive else "clicca", "dove": (_SCRIVE if scrive else _CLICCA)[nome], "nome": pc_pagina.nome_pulito(suo), "testo": str(a.get("testo") or ""), "a": a, "niente": bool(_NIENTE.search(esito[:900]))})
    for m in stato.get("messages") or []:
        for c in m.get("tool_calls") or []:
            f = c.get("function") or {}
            if c.get("id") not in esiti:
                continue
            try:
                a = json.loads(f.get("arguments") or "{}")
            except (ValueError, TypeError, RecursionError):
                continue
            esito = esiti[c["id"]]
            if f.get("name") != "pc_passi":
                uno(f.get("name"), a, esito)
                continue
            passi = a.get("passi") if isinstance(a, dict) else None
            fatti = re.match(r"FATTI (\d+) GESTI SU (\d+)\.", esito) or re.match(r"FERMO AL GESTO (\d+) DI (\d+)", esito)
            if not isinstance(passi, list) or not fatti:
                continue
            quanti = int(fatti[1]) - (0 if esito.startswith("FATTI") else 1)
            for p in passi[:quanti]:
                if isinstance(p, dict) and p.get("fai") == "tasti":
                    uno("pc_browser_tasti" if a.get("dove") == "browser" else "pc_premi_tasti", p, "ok")
                elif isinstance(p, dict) and p.get("fai") in ("scrivi", "clicca"):
                    uno(("pc_browser_" if a.get("dove") == "browser" else "pc_") + ("scrivi" if p["fai"] == "scrivi" else "clicca") + ("" if a.get("dove") == "browser" else "_testo" if p["fai"] == "scrivi" else "_elemento"), p, "ok")
    return fuori


def fila(stato: dict, nome: str, a: dict) -> dict | None:
    """Sta scrivendo il secondo codice nello stesso campo: quel gesto, piu' quelli che la prima volta sono venuti subito dopo."""
    if nome not in _SCRIVE or not isinstance(a, dict) or a.get("serie") or a.get("al_posto_di") or stato.get("nel_giro") or not isinstance(a.get("nome"), str) or not isinstance(a.get("testo"), str):
        return None
    campo, nuovo = pc_pagina.piano(pc_pagina.nome_pulito(a["nome"])), " ".join(a["testo"].split())
    if not campo or not 2 <= len(nuovo) <= 60 or a.get("mano") not in (None, 1):
        return None
    gesti = [g for g in _gesti(stato) if g["dove"] == _SCRIVE[nome]]
    prima = [i for i, g in enumerate(gesti) if g["fa"] == "scrive" and pc_pagina.piano(g["nome"]) == campo and g["testo"].strip()]
    if not prima or any(liscio(gesti[i]["testo"]) == liscio(nuovo) for i in prima):   # questo l'ha gia' cercato: lo sta riguardando
        return None
    for i in reversed(prima):
        vecchio, passi, aperta, j = " ".join(gesti[i]["testo"].split()), [], False, i + 1
        while j < len(gesti) and gesti[j]["fa"] in ("clicca", "invio") and len(passi) < _MASSIMO:
            g, suo = gesti[j], gesti[j]["nome"]
            if g["fa"] == "invio":
                if passi or g["niente"]:   # solo subito dopo il codice: e' la ricerca
                    break
                passi.append({"fai": "tasti", "tasti": "enter"})
                j += 1
                continue
            della_riga = liscio(vecchio) and re.search(rf"(?<!\w){re.escape(liscio(vecchio))}(?!\w)", liscio(suo))
            if g["niente"] or not suo or ha_risposto.finale(suo) or not della_riga and not _CERCA_E_APRE.match(suo):
                break
            passi.append({"fai": "clicca", "nome": nuovo if della_riga else suo, **({"doppio": True} if g["a"].get("doppio") else {})})
            j += 1
        if not passi or j >= len(gesti) or gesti[j]["fa"] != "scrive" or pc_pagina.piano(gesti[j]["nome"]) == campo:   # dopo averla aperta ci ha scritto qualcosa
            continue
        aperta = any(g["fa"] == "clicca" and ha_risposto.finale(g["nome"]) and not g["niente"] for g in gesti[j:])
        if not aperta:   # il primo giro non e' ancora finito: non si sa se andava bene cosi'
            continue
        elenco = elenco_visto._elenco(stato, nome, a)
        if not any(v[0].startswith(("campo", "area")) and pc_pagina.piano(v[1]) == campo for v in elenco.values()):   # quel campo adesso non c'e': e' ancora nella scheda di prima
            return None
        primo = {"fai": "scrivi", **{k: a[k] for k in ("nome", "testo") if a.get(k)}, **({"invio": True} if a.get("invio") or gesti[i]["a"].get("invio") else {}), "sostituisci": True}
        stato["giro_imparato"] = stato.get("giro_imparato", 0) + 1
        return {"dove": _SCRIVE[nome], "passi": [primo, *passi], **{k: a[k] for k in ("pc", "mano", "spiegazione") if a.get(k)}, "come_prima": vecchio}
    return None


def nota(argomenti: dict) -> str:
    """Che cosa ha fatto l'app di seguito."""
    return (f"\n\n(Dall'app: per «{argomenti['passi'][0]['testo'][:60]}» ho fatto di seguito gli stessi gesti di «{argomenti['come_prima'][:60]}»: {', '.join(f'«{(p.get("nome") or "Invio")[:40]}»' for p in argomenti['passi'][1:])}. "
            "Non rifarli: parti da quello che c'e' adesso qui sopra.)")
