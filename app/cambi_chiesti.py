"""«Il cemento fanne dodici, la sabbia toglila proprio, la consegna invece che alle nove alle sette e mezza» (27/12/2026).

Un'AI vera ha cambiato il cemento, ha premuto «Avanti» e «Conferma le modifiche», e la sabbia e l'ora sono rimaste com'erano: erano li' davanti, nel modulo e nel riepilogo. Due cose si vedono senza un'AI:
- quello che l'utente vuole togliere ha ancora la sua quantita';
- l'ora che ha detto c'e' nel menu, ed e' scelta un'altra.
Prima di andare avanti lo si dice, coi gesti gia' pronti. La stessa cosa una volta per pulsante. Solo codice, sul server."""
from __future__ import annotations

import json
import re

from . import conti_detti, elenco_visto, fine_lavoro, pc_pagina
from .quale_riga import liscio

_VIA = r"(?:togli|leva|elimina|rimuovi|cancella)"
_TOGLILA = re.compile(rf"\b(?:la|il|lo|le|i|gli|l')\s?([a-z]{{4,20}})((?: [a-z]{{1,14}}){{0,2}}?) (?:me )?{_VIA}(?:me|ce)?l[aoei]\b|\b{_VIA}(?:mi|ci)?(?: pure| anche| proprio)? (?:la|il|lo|le|i|gli|l')\s?([a-z]{{4,20}})()\b")
_NON_E_UNA_COSA = frozenset("roba cosa cose voce riga spunta ordine prenotazione consegna pagina finestra casella foto file cartella parte prima ultima seconda terza testo nome numero virgola punto".split())
_ORARIO = re.compile(r"(\b(?:invece (?:che |di |delle? )|non (?:piu )?|al posto delle? |era(?:no)? )?)(?:alle|all'|per le|dalle|at|a las|um) ?(\d{1,2})(?:[:.](\d{2})| e (mezza|mezzo|un quarto|tre quarti|\d{1,2})\b)?(?![\d,])")
_RANGE = re.compile(r"\s*(\d{1,2})[:.](\d{2})\s*(?:-|–|a|/)\s*(\d{1,2})[:.](\d{2})\s*")
_UN_ORARIO = re.compile(r"\s*(\d{1,2})[:.](\d{2})\s*")
_MANDA = re.compile(r"^\W*(?:avanti|continua|prosegui|next|continue|weiter|siguiente|suivant)\b")
_SOLO_UN_NUMERO = re.compile(r"\s*(\d{1,6})\s*")
_NELLA_RIGA = re.compile(r"\b(?:quantita|qta|q\.ta|pezzi|qty|quantity|menge|cantidad|quantite):? ?(\d{1,6})\b|(?:^|\|) ?(\d{1,5}) ?(?:\||$)")


def da_togliere(chiesto) -> list[str]:
    """Le cose che vuole togliere: «la sabbia toglila proprio», «togli il parcheggio»."""
    fuori = []
    for m in _TOGLILA.finditer(liscio(str(chiesto or "")[:6000]).replace("’", "'")):
        cosa = m[1] or m[3]
        if cosa and cosa not in _NON_E_UNA_COSA:
            fuori.append(cosa)
    return list(dict.fromkeys(fuori))


def ora_voluta(chiesto) -> tuple[int, int] | None:
    """L'ora nuova: «invece che alle nove falla venire alle sette e mezza» -> (7, 30). None se non ne ha detta una sola nuova, o se non c'e' un cambio."""
    vecchie, nuove = set(), set()
    for m in _ORARIO.finditer(liscio(conti_detti.cifre(str(chiesto or "")[:6000])).replace("’", "'")):
        h, minuti = int(m[2]), int(m[3]) if m[3] else {"mezza": 30, "mezzo": 30, "un quarto": 15, "tre quarti": 45}.get(m[4] or "", int(m[4]) if (m[4] or "").isdigit() else 0)
        if h < 24 and minuti < 60:
            (vecchie if m[1].strip() else nuove).add((h, minuti))
    return next(iter(nuove)) if vecchie and len(nuove) == 1 else None


def _comincia(voce: str) -> tuple[int, int] | None:
    m = _RANGE.fullmatch(voce) or _UN_ORARIO.fullmatch(voce)
    return (int(m[1]), int(m[2])) if m else None


_MANDA_AVANTI = re.compile(r"\b(?:salva\w*|conferm\w*|avanti|continua|prosegui|invia|manda|registra|aggiorna|modific\w*|cambia\w*|fatto|ok|save|confirm|next|continue|submit|send|update|done|speicher\w*|weiter|enregistr\w*|suivant|valider|guardar|siguiente|enviar)\b")
_NON_LUI = re.compile(r"\b(?:annulla|indietro|torna|elimina|cancella|esci|chiudi|togli|lascia|menu|cerca|cancel|back|delete|remove|close|abbrechen|zuruck|annuler|retour|volver|cancelar)\b")


def _i_pulsanti(elenco: dict) -> list[tuple[int, str]]:
    return [(n, v[1]) for n, v in elenco.items() if v[0] == "pulsante" and v[1] and not _NON_LUI.search(liscio(v[1]))]


def come_si_chiama(stato: dict, nome: str, a: dict, esito) -> str:
    """Cerca «Salva l'ordine», e li' il pulsante si chiama «Avanti»: quattro domande per scoprirlo (AI vera, 27/12/2026)."""
    detto = str(a.get("cerca") or "") if nome in ("pc_browser_elementi", "pc_elementi") else elenco_visto._senza_tipo(a.get("nome")) if nome in ("pc_browser_clicca", "pc_clicca_elemento") else ""
    if not detto or not _MANDA_AVANTI.search(liscio(detto)[:80]) or not re.search(r"(?i)non c['’]?(?:è|e['’]) (?:niente con )?«", str(esito)[:600]) or "Forse e' uno" in str(esito):
        return ""
    suoi = _i_pulsanti(elenco_visto._elenco(stato, nome, a))
    return f"\n(I pulsanti di questa pagina sono: {', '.join(f'{n}. «{p[:50]}»' for n, p in suoi)}.)" if 0 < len(suoi) <= 6 else ""


def fermo(stato: dict, nome: str, a: dict, chiesto) -> str:
    """"" = si preme."""
    if nome not in ("pc_browser_clicca", "pc_clicca_elemento") or not isinstance(chiesto, str):
        return ""
    bottone = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    if not (fine_lavoro._CHIUDE.search(bottone) or _MANDA.search(liscio(bottone))) or not ((via := da_togliere(chiesto)) or ora_voluta(chiesto)):
        return ""
    elenco = elenco_visto._elenco(stato, nome, a)
    if elenco_visto._di_chi(elenco, a, False)[1] == "link":
        return ""
    if not any(pc_pagina.corto(v[1]) == pc_pagina.corto(bottone) for v in elenco.values() if v[0] == "pulsante") and len(solo := _i_pulsanti(elenco)) == 1:   # «Salva l'ordine» non c'e': quello che c'e' e' «Avanti»
        bottone = solo[0][1]
    problemi, gesti = [], []
    for cosa in via:
        radice = rf"(?<!\w){re.escape(cosa[:-1])}"
        suoi = [(n, v) for n, v in elenco.items() if v[0] in ("campo di testo", "cursore") and re.search(radice, liscio(v[1])) and (q := _SOLO_UN_NUMERO.fullmatch(str(v[2]))) and int(q[1])]
        if len(suoi) == 1:
            n, v = suoi[0]
            problemi.append(f"«{v[1][:60]}» ha ancora {str(v[2]).strip()}, e l'utente la vuole togliere")
            gesti.append({"fai": "scrivi", "numero": n, "nome": v[1], "testo": "0", "sostituisci": True})
        elif not suoi and nome == "pc_browser_clicca":
            from . import ultimo_clic   # solo qui: si appoggia a tante altre
            righe = [r for r in ultimo_clic._scritte(stato, ("browser", str(stato.get("pc_id") or ""), str(a.get("mano") or 1))) if re.search(radice, liscio(r)[:80]) and (q := _NELLA_RIGA.search(liscio(r))) and int(q[1] or q[2])]
            if len(righe) == 1:
                problemi.append(f"nel riepilogo c'e' ancora «{righe[0][:120]}», e l'utente la vuole togliere")
    if voluta := ora_voluta(chiesto):
        voci = elenco_visto.scelte(stato, nome, a)
        for n, v in elenco.items():
            if v[0] != "menu a tendina" or not (adesso := _comincia(str(v[2]))) or adesso == voluta:
                continue
            giuste = [x for x in voci.get(pc_pagina.piano(v[1])) or [] if x and _comincia(x) == voluta]
            if len(giuste) == 1:
                problemi.append(f"in «{v[1][:40]}» c'e' ancora «{v[2]}», e l'utente ha detto {voluta[0]}:{voluta[1]:02d}")
                gesti.append({"fai": "scrivi", "numero": n, "nome": v[1], "testo": giuste[0]})
    detto, gia = "; ".join(problemi), stato.setdefault("cambi_detti", [])
    if not problemi or (chi := (pc_pagina.corto(bottone), detto)) in gia or len(gia) >= 4:
        return ""
    gia.append(chi)
    come = ("Gia' pronto: pc_passi con " + json.dumps({"dove": "browser" if nome == "pc_browser_clicca" else "schermo", **({"mano": a.get("mano") or 1} if nome == "pc_browser_clicca" else {}),
                                                       "passi": [*gesti, {"fai": "clicca", "nome": f"pulsante: {bottone}"}]}, ensure_ascii=False)) if gesti else "Torna indietro («Torna a cambiare», «Modifica») e sistemalo, poi conferma."
    return f"NON PREMUTO: prima controlla. «{bottone[:40]}» non e' ancora partito, perche' manca una parte di quello che ha chiesto: {detto}. {come}"
