"""«Non trovo più il foglio delle misure: dimmi dov'è» (26/12/2026).

Provando Jack con un'AI vera il documento l'ha trovato, l'ha letto e ha detto tutte le misure giuste. Come si chiamasse e in che cartella fosse, che era la prima domanda, no: due volte su due.
Il programma lo sa: e' il documento che ha appena letto, o la riga della ricerca da cui vengono quei numeri. Se nella risposta manca, si aggiunge in cima, senza un altro giro.
Solo regole, e solo se il documento e' uno solo. Sta sul server.
"""
from __future__ import annotations

import re

from .quale_riga import liscio

_I = re.IGNORECASE
_CARTA = r"(?:foglio|foglietto|file|document\w*|appunt[io]|letter[ae]|fattur[ae]|ricevut[ae]|bollett[ae]|contratt[oi]|ricett[ae]|tabell[ae]|elenco|lista|pdf|scansion[ei]|verbal[ei]|relazion[ei]|testo|sheet|papers?|notes?|letters?|invoices?|list|datei|dokument|zettel|liste|fichier|feuille|facture|archivo|hoja|carta|factura|ficheiro|folha|fatura|spreadsheet)"
_PERSO = {
    "it": re.compile(rf"\bnon (?:lo |la |li |le |mi )?(?:trovo|ricordo|so|ricordavo)(?: più| piu'?)?\b[^.!?\n]{{0,60}}?\b(?:{_CARTA}\b|dove (?:l['’]|li |le |lo |la )?(?:ho|avevo|abbiamo) )|\bdove (?:l['’]|li |le )(?:ho|avevo|abbiamo) (?:mess|salvat|ficcat|lasciat)\w+|"
                     rf"\b(?:dimmi|dirmi|dimmelo|sai|sapere|capire) (?:anche )?(?:dov['’]\s?[eè]|dove (?:sta|si trova|sono|stanno|è)\b|in (?:che|quale) cartella)|\bin (?:che|quale) cartella (?:sta|è|si trova|l)|\bdov['’]\s?[eè] (?:finit[oaie] )?(?:il|la|lo|quel|quella|quello) {_CARTA}\b", _I),
    "en": re.compile(rf"\b(?:can(?:no|['’])?t|cannot) (?:find|remember)\b[^.!?\n]{{0,60}}?\b(?:{_CARTA}\b|where i (?:put|saved|left))|\bwhere (?:did i|have i|i) (?:put|sav|left|leav)\w*|\b(?:tell me|know) where (?:it|they|that|the \w+) (?:is|are)\b|\b(?:in )?(?:which|what) folder\b|\bwhere(?:['’]s| is| are) (?:the|my|that) (?:\w+ ){{0,3}}?{_CARTA}\b", _I),
    "de": re.compile(rf"\bfinde\b[^.!?\n]{{0,60}}?\b{_CARTA}\b[^.!?\n]{{0,20}}\bnicht\b|\bwo (?:ich|habe ich)\b[^.!?\n]{{0,40}}\b(?:gespeichert|abgelegt|hingetan)|\bin welchem ordner\b|\bsag\w* mir,? wo\b|\bwo (?:ist|liegt|sind) (?:der|die|das|mein\w*) (?:\w+ ){{0,3}}?{_CARTA}\b", _I),
    "fr": re.compile(rf"\bne (?:trouve|retrouve) (?:plus|pas)\b[^.!?\n]{{0,60}}?\b{_CARTA}\b|\bo[uù] (?:je l['’]ai|j['’]ai) (?:mis|enregistr|rang)\w*|\bdans quel dossier\b|\bdis[- ]moi o[uù]\b|\bo[uù] (?:est|se trouve|sont) (?:le|la|mon|ma|ce|cette) (?:\w+ ){{0,3}}?{_CARTA}\b", _I),
    "es": re.compile(rf"\bno encuentro\b[^.!?\n]{{0,60}}?\b{_CARTA}\b|\bd[oó]nde (?:lo |la )?(?:he puesto|puse|guard[eé]|he guardado)|\ben qu[eé] carpeta\b|\bdime d[oó]nde\b|\bd[oó]nde est[aá]n? (?:el|la|mi|ese|esa) (?:\w+ ){{0,3}}?{_CARTA}\b", _I),
    "pt": re.compile(rf"\bn[aã]o (?:encontro|acho)\b[^.!?\n]{{0,60}}?\b{_CARTA}\b|\bonde (?:o |a )?(?:pus|guardei|coloquei|salvei)\b|\bem que pasta\b|\b(?:diz-me|me diz|diga-me) onde\b|\bonde est[aá]o? (?:o|a|meu|minha|esse|essa) (?:\w+ ){{0,3}}?{_CARTA}\b", _I),
}
_DICE = {"it": "Il documento è «{0}» e sta in «{1}».", "en": "The document is “{0}”, in the folder “{1}”.", "de": "Das Dokument heißt „{0}“ und liegt in „{1}“.", "fr": "Le document s’appelle « {0} » et se trouve dans « {1} ».",
         "es": "El documento se llama «{0}» y está en «{1}».", "pt": "O documento chama-se «{0}» e está em «{1}»."}
_TROVATO = re.compile(r"^- ([^\n«»]{3,240}?\.\w{2,5}), \d{1,2}/\d{1,2}/\d{4} \d{1,2}:\d{2}(?: — «([^\n]{0,400}?)»)?$", re.M)


def _segni(testo) -> set[str]:
    return {p for p in re.findall(r"[a-z0-9]+", liscio(str(testo))) if len(p) > 4 or p.isdigit() and len(p) > 1}


def _in_lingua(chiesto: str) -> str:
    return next((lingua for lingua, r in _PERSO.items() if r.search(chiesto)), "")


def quale(stato: dict, risposta: str, chiesto: str) -> str:
    """Il documento da cui viene la risposta. "" = non si sa, o sono piu' d'uno."""
    cercato = [str(e) for _n, a, e in (*(stato.get("fatti_prima") or ()), *(stato.get("fatti_pc") or ())) if '"cerca"' in str(a) or '"elenca"' in str(a)]
    if not cercato:
        return ""
    posti = {m[1].strip(): m[2] or "" for e in cercato for m in _TROVATO.finditer(e[:20_000])}
    posti.update({d: str(t) for d, t in (stato.get("documenti_letti") or {}).items() if str(t).strip()})
    detti = _segni(risposta) - _segni(chiesto)
    voti = sorted(((len(detti & _segni(t)), d) for d, t in posti.items()), reverse=True)
    return voti[0][1] if voti and voti[0][0] and (len(voti) == 1 or voti[0][0] > voti[1][0]) else ""


def dillo(stato: dict, risposta: str, chiesto) -> str:
    """La risposta, con in cima dove sta il documento se l'utente l'aveva chiesto e lei non lo dice."""
    chiesto = str(chiesto or "")[:4000]
    if not isinstance(risposta, str) or not risposta.strip() or not (lingua := _in_lingua(chiesto)) or not (dove := quale(stato, risposta, chiesto)):
        return risposta
    *cartelle, nome = [p for p in re.split(r"[\\/]", dove) if p]
    corto, detta = re.sub(r"\.\w{2,5}\Z", "", nome), f" {liscio(risposta)} "
    if not cartelle or liscio(corto) in detta and liscio(cartelle[-1]) in detta:
        return risposta
    return _DICE[lingua].format(nome, " / ".join(cartelle)) + "\n\n" + risposta.lstrip()
