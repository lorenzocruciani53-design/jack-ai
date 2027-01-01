"""Un documento creato da Jack che va rifatto (1/1/2027).

Con un'AI vera, «fammi il preventivo in Word»: l'ha creato coi conti a mente, sbagliati. Rifatti i conti ha risposto «il Word e' gia' in Documenti, ma con dentro il vecchio totale: lo rifaccio?». E al «sì», accanto a
quello sbagliato e' nato «Preventivo (2).docx»: due preventivi, e da mandare al cliente ce n'era uno solo giusto.
- manca():    dice che quello che ha appena creato e' sbagliato, e chiede: si rifa' subito, il permesso c'e' gia';
- da_tenere(), di_prima(): nella richiesta dopo («sì, rifallo», «correggi la data») il documento rifatto prende il posto del suo. Solo se sul PC e' ancora come l'aveva lasciato Jack: se l'utente l'ha toccato restano
  tutti e due. Quello sostituito va nel Cestino, come sempre."""
from __future__ import annotations

import re

from . import copie_inutili, estranei

_I = re.IGNORECASE
_DOCUMENTO = r"(?:word|excel|pdf|documento|file|foglio|lettera|preventivo|fattura|ricevuta|tabella|volantino|relazione|contratto|elenco|sheet|document|letter|quote|invoice)"
_RIFA = re.compile(r"\b(?:rifacci\w{1,2}|rifar\w{1,3}|rifall[oa]|rif[aà]\b|corregg\w{1,5}|ricre\w{1,4}|rigener\w{1,4}|aggiorn\w{1,4}|sistem\w{1,4}|sostituisc\w{1,2}|redo|fix|regenerate|update)\b", _I)
_SBAGLIATO = re.compile(r"\b(?:vecchi[oaie]?\s{1,3}(?:total\w|cont[oi]|numer[oi]|import[oi]|prezz[oi]|cifr[ae]|dat[aeoi])|(?:total\w|cont[oi]|numer[oi]|import[oi]|prezz[oi]|cifr[ae]|dat[aeoi])\s{1,3}(?:vecchi[oaie]?|sbagliat[oaie]|errat[oaie]|giust[oaie]|corrett[oaie]|esatt[oaie])|"
                        r"sbagliat[oaie]|errat[oaie]|un\s{1,3}errore|degli\s{1,3}errori|non\s{1,3}(?:tornano|torna|[eè]\s{1,3}(?:giust|corrett)[oa])|wrong|mistake|(?:correct|right)\s{1,3}(?:total|numbers?|amounts?))\b", _I)
_GIA = re.compile(r"\b(?:l['’]ho|li\s{1,3}ho|le\s{1,3}ho|ho)\s{1,3}(?:gi[aà]\s{1,3}|appena\s{1,3}|anche\s{1,3})?(?:rifatt|corrett|aggiornat|sostituit|ricreat|sistemat)[oaie]\b(?!\s{1,3}(?:tutti\s{1,3})?(?:i|il)\s{1,3}(?:cont|calcol))|\b(?:i['’]ve|i have)\s{1,3}(?:fixed|updated|corrected|redone)\b", _I)
_DEL_SUO = re.compile(r"\b(?:tu[oaie]|tuoi|hai\s{1,3}(?:scritto|fatto|messo|mandato)|che\s{1,3}(?:hai|avevi)|originale|allegat[oi]|your)\b", _I)   # «nel tuo foglio il totale e' sbagliato, lo correggo?»: e' dell'utente


# «la lettera chiede di correggere l'importo sbagliato»: e' quello che c'e' scritto dentro, e lo deve correggere un altro
_LO_FA_UN_ALTRO = re.compile(r"\b(?:chied\w{1,5}|contest\w{1,5}|reclam\w{1,5}|sollecit\w{1,5}|segnal\w{1,5}|in cui|nell[ao] quale|deve|debba|devono|se|if|asks?|asking)\b", _I)


def _creati(stato: dict) -> list[str]:
    """I titoli dei documenti creati in questa richiesta."""
    return [k.split(" ", 1)[1] for k in stato.get("creati_qui") or {} if " " in k and k.split(" ", 1)[1] not in ("", "None")]


def manca(stato: dict, risposta) -> str:
    """Ha creato un documento, sa che dentro c'e' un errore, e invece di rifarlo lo chiede o lo promette. "" = no."""
    if not isinstance(risposta, str) or not (titoli := _creati(stato)) or _GIA.search(risposta):
        return ""
    for m in _RIFA.finditer(risposta[:20_000]):
        intorno = risposta[max(0, m.start() - 170):m.end() + 130]
        if _SBAGLIATO.search(intorno) and re.search(rf"\b{_DOCUMENTO}\b", intorno, _I) and not _DEL_SUO.search(intorno) and not _LO_FA_UN_ALTRO.search(re.split(r"[.!?:\n]", risposta[max(0, m.start() - 300):m.start()])[-1]) and not re.search(r"\b(?:se\s{1,3}(?:vuoi|preferisci|cambi)|if\s{1,3}you)\b", risposta[max(0, m.start() - 60):m.start()], _I):
            return (f"Il documento l'hai creato tu adesso («{titoli[-1][:120]}»), e hai appena scritto che dentro c'e' qualcosa di sbagliato: l'utente lo vuole giusto, e non serve chiederglielo. Rifallo subito con crea_file, con lo STESSO titolo e "
                    "tutto il contenuto, coi numeri giusti: prende il posto di quello di prima. Poi rispondi dicendo com'e' adesso, senza raccontare della versione sbagliata.")
    return ""


# ------------------------------------------------------------------ nella richiesta dopo

_NE_VUOLE_UN_ALTRO = re.compile(r"\b(?:un['’]?\s{0,3}altr[oa]|altr[ie]|nuov[oaie]|second[oaie]|copia|copie|version[ei]|anche\s{1,3}(?:un[oa]?|per|in)|tien[i]?\s{1,3}(?:anche|tutt)|tutt[ie]\s{1,3}e\s{1,3}due|lascia\w{0,2}|another|new|copy|version|second|otr[oa]|nuev[oa]|neue[srn]?|autre|nouve\w{1,3})\b", _I)
_CAMBIALO = re.compile(r"\b(?:corregg\w{1,5}|cambi\w{1,5}|rif(?:ai|all[oa]|arl[oa]|[aà])\b|aggiung\w{1,6}|tog\w{2,6}|lev\w{1,6}|mett\w{1,6}|sistem\w{1,5}|accorci\w{1,4}|allung\w{1,4}|modific\w{1,4}|aggiorn\w{1,4}|sostitu\w{1,5}|sbagliat\w|manca\w{0,2}|dimenticat\w|scriv\w{1,4}|"
                       r"fix|change|add|remove|update|correct|redo|shorten|wrong|missing)\b", _I)

# La stessa richiesta ripetuta intera («Scrivimi in Word la lettera di disdetta… Mettila nei Documenti»): «scrivimi» e «mettila» non correggono quella di prima, ne chiedono una. Se nomina una correzione vera vale la correzione.
_NE_CHIEDE_UNO = re.compile(rf"\b(?:scriv|fa|fam|prepar|cre|gener|compil|mi serv|write|make|create|prepare|draft)\w{{0,8}}\s(?:(?!\b(?:nel|nell|nella|nello|nei|sul|sulla|al|alla|in the|to the)\b)[^.!?\n]){{0,60}}?\b{_DOCUMENTO}\b", _I)
_CORREZIONE = re.compile(r"\b(?:corregg\w{1,5}|cambi\w{1,5}|rif(?:ai|all[oa]|arl[oa]|[aà])\b|sistem\w{1,5}|accorci\w{1,4}|allung\w{1,4}|modific\w{1,4}|aggiorn\w{1,4}|sostitu\w{1,5}|sbagliat\w|manca\w{0,2}|dimenticat\w|fix|change|update|correct|redo|shorten|wrong|missing)\b", _I)


def da_tenere(stato: dict) -> dict:
    """Quello che serve alla richiesta dopo: nome → (dove sta, quanto pesa, le sue righe)."""
    return {k: v for k, v in list((stato.get("pesi_sul_pc") or {}).items())[-6:]}


def di_prima(stato: dict, prima, nome: str, argomenti: dict, tipo: str) -> tuple[str, int] | None:
    """(dove sta, quanto pesava) il documento che questo sostituisce. prima: quello di da_tenere(), dalla richiesta di prima. None = e' un altro documento."""
    era = (prima or {}).get(nome.lower())
    if not era:
        return None
    from . import gia_concluso
    chiesto = str(estranei._richiesta(stato) or "")[:6000]   # le parole di adesso: «fammi un nuovo preventivo» era la richiesta di prima
    if _NE_VUOLE_UN_ALTRO.search(chiesto) or not (gia_concluso.solo_un_si(chiesto) or _CAMBIALO.search(chiesto)) or _NE_CHIEDE_UNO.search(chiesto) and not _CORREZIONE.search(chiesto):
        return None
    dove, peso, righe = era
    adesso = copie_inutili._dentro(argomenti)
    return (dove, peso) if copie_inutili._lo_stesso(stato, set(righe), adesso, any(x in tipo for x in copie_inutili._E_UN_FOGLIO), chiesto, True) else None


def scritto(stato: dict, nome: str, dove: str, peso: int, argomenti: dict) -> None:
    if dove:
        stato.setdefault("pesi_sul_pc", {})[nome.lower()] = (dove, peso, sorted(copie_inutili._dentro(argomenti))[:400])
