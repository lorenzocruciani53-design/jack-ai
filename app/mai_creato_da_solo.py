"""«Aggiornami le giacenze: … e 6 del CT-350», e nel programma il CT-350 non c'è (1/1/2027).

Provando Jack con un'AI vera: cercava il codice, il programma rispondeva «Nessun articolo con il codice CT-350», e lei ha premuto «Nuovo articolo» e l'ha creato, chiamandolo «(inserire nome)». Una persona si sarebbe
fermata: di solito è un codice sbagliato, e un articolo senza nome in magazzino è un guaio. Due regole, senza AI:
- un segnaposto («(inserire nome)», «da definire», «XXX») non si scrive in un programma o in un sito;
- se l'ultima cosa che il programma ha detto è che quella voce non c'è, e l'utente non ha chiesto di crearne una, «Nuovo…» non si preme: si finisce il resto e glielo si dice.
Una volta sola per pulsante: se l'AI insiste, vuol dire che lo sa. Sta sul server."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio

_I = re.IGNORECASE
_SCRIVONO = ("pc_scrivi_testo", "pc_browser_scrivi")
_CLICCANO = ("pc_clicca_elemento", "pc_browser_clicca")
_IN_FILA = ("pc_passi", "pc_browser_passi", "pc_browser_compila", "pc_compila")
_SEGNAPOSTO = re.compile(
    r"\s{0,3}(?:[(\[<{]\s{0,2}(?:da\s)?(?:inserir\w*|inserisc\w*|metter\w*|scriver\w*|completar\w*|compilar\w*|definir\w*|specificar\w*|nome|descrizione|titolo|codice|prezzo|insert|enter|add|your|name|description|tbd|todo|placeholder|eintragen|[àa]\scompl[eé]ter|nombre|nome)\b[^)\]>}\n]{0,50}[)\]>}]"
    r"|(?:nome\s(?:articolo\s|prodotto\s|cliente\s)?)?(?:da\s(?:inserire|definire|completare|compilare|specificare|aggiornare)|placeholder|segnaposto|lorem ipsum|to be (?:defined|completed)|tbd)|x{3,10}|\?{2,10})\s{0,3}", _I)
_NUOVO = re.compile(r"(?:crea(?:re)?\s|aggiungi\s|inserisci\s)?(?:nuov[oaie]\b|new\b|neue?[rsn]?\b|nouvel\w*|nuev[oa]\b|nov[oa]\b)|(?:aggiungi|crea|inserisci|add|create|hinzuf\w+|ajouter|a[ñn]adir|agregar|adicionar|criar)\b", _I)
_NON_C_E = re.compile(r"\b(?:ness?un[oa']?\s?[^.\n»]{0,40}?(?:con\b|trovat|corrisp|risultat|element)|non\s(?:\w+\s)?(?:trovat|esist|c['’]\s?[eè]|presente)|(?:0|zero)\srisultati|trovat[iea]:?\s0\b|no\s(?:\w+\s){1,3}(?:found|with|match)|not\sfound|does\snot\sexist|nicht\sgefunden|kein\w*\s[^.\n»]{0,30}gefunden|"
                      r"aucun\w*\s[^.\n»]{0,30}|introuvable|no\sencontrad\w|ning[uú]n\w*\s|n[aã]o\sencontrad\w|nenhum\w?\s)", _I)
_VUOLE_CREARE = re.compile(r"\b(?:aggiung\w*|aggiunt\w*|cre[ao]\w*|cre(?:i|are)\b|nuov[oaie]\b|inserisc\w*|inserir\w*|inseriscil\w|registr\w*|iscriv\w*|segna(?:mi|re)?\b|mett\w*|carica(?:re|lo|la|li|le|mi)?\b|scrivi(?:mi|lo|la)?\b|apri(?:mi|re)?\s(?:una|un)\s(?:scheda|pratica)|fiss\w*|compil(?:a|ami|ala|alo|are|iamo)\b|gener(?:a|ami|are|iamo)\b|prenot\w*|(?:programm|organizz)(?:a|ami|are|iamo)\b\s(?:un[oa]?\b|un['’])|blocca(?:mi|re)?\s(?:luned|marted|mercoled|gioved|venerd|sabat|domenic|domani|il\s\d)\w{0,2}|emett\w*|fattura(?:re|gli|le)?\s(?:a|al|alla|ai)\b|compr(?:a|ami|are|iamo)\b|acquist\w*|se\snon\s(?:c['’]\s?[eè]|esiste|ci\ssono)|"
                           r"add|create|new|insert|register|anleg\w*|hinzuf\w*|neue?[rsn]?|ajout\w*|cr[eé]e\w*|nouve\w*|a[ñn]ad\w*|agreg\w*|nuev\w|adicion\w*|cri[ae]\w*|nov[oa]s?)\b", _I)


# «Fai la fattura a Bassi», «dammi un appuntamento»: il pulsante crea proprio quello. Nel carrello e fra i preferiti non si crea niente.
# Attaccati: «fammi vedere la fattura», «dammi il prezzo dell'articolo», «apri il cliente Bassi» non creano niente (il sesto ricontrollo, 1/1/2027)
_FAI_UN = (r"(?:\b(?:fai|fammi|fagli|falle|fare|faccio|facciamo|facci|prepar\w*|ordin(?:a|ami|are)|stil\w*|emett\w*|book|make|prepare|schedule)\s(?:a\s\w{2,20}\s)?(?:un[oa]?\s|un['’]\s?|il\s|la\s|lo\s|l['’]\s?|i\s|le\s|gli\s|\d{1,4}\s|an?\s|the\s)?|"
           r"\b(?:prend\w*|dai|dammi|dagli|dalle|dare|apr\w{1,4}|vogli(?:o|amo)|vorre\w{1,3}|serv(?:e|ono|irebbe))\s(?:un[oa]?\s|un['’]\s?|\d{1,4}\s)|\b(?:vuole|vogliono)\s(?:la|una|un|il)\s|\bmand\w*\s(?:a\s\w{2,20}\s)?(?:la|una|un|il)\s(?=\w+\s(?:da|di|per)\s\d))")
_NON_CREA = re.compile(r"^\W*(?:nuov[oa]|new)\s(?:scheda|finestra|chat|messaggio|ricerca|conversazione|tab|window|message|search)\W*$|\b(?:carrello|preferit\w|lista dei desideri|cart|basket|wish ?list|warenkorb|panier|carrito|carrinho)\b", _I)


def _ha_chiesto_quello(pulsante: str, chiesto: str) -> bool:
    nomi = [p for p in re.findall(r"[^\W\d_]{4,}", liscio(_NUOVO.sub(" ", pulsante)))]
    detto = liscio(chiesto)
    # «appuntamento per Ada giovedì alle 10», «fattura 300 euro a Bassi», «ordina 3 toner»: il nome del pulsante in cima, o fatto verbo
    return any(re.search(_FAI_UN + re.escape(p[:-1]), detto, _I) or re.search(rf"(?:^|[.;\n]\s{{0,3}}|^[^.;\n]{{2,24}},\s)(?:un[oa]?\s)?{re.escape(p[:-1])}\w{{0,2}}\s(?:per|a|da|di|con|\d)[^?]*$", detto)
               or re.search(rf"(?<!la )(?<!le )(?<!una )(?<!della )(?<!il )(?<!un )(?<!gli )\b{re.escape(p[:-1])}(?:a|ami|agli|ale|are|iamo)\s(?:i\s|a\s)?(?:\d|[a-z]+\s\d)", detto) for p in nomi[:3])


def _scritti(nome: str, a: dict) -> list[str]:
    """Quello che sta per scrivere, anche dentro a una fila di gesti."""
    if nome in _SCRIVONO:
        return [str(a.get("testo") or "")]
    if nome not in _IN_FILA:
        return []
    passi = a.get("passi") or a.get("campi") or []
    if isinstance(passi, str):
        try:
            passi = json.loads(passi)
        except ValueError:
            return []
    return [str(p.get("testo") or p.get("valore") or "") for p in passi if isinstance(p, dict)] if isinstance(passi, list) else []


def _premuti(nome: str, a: dict) -> list[str]:
    if nome in _CLICCANO:
        return [str(a.get("nome") or "")]
    if nome not in _IN_FILA or not isinstance(a.get("passi"), list):
        return []
    return [str(p.get("nome") or "") for p in a["passi"] if isinstance(p, dict) and str(p.get("fai") or "").startswith(("clicca", "premi"))]


def _detto_dal_programma(stato: dict) -> str:
    """Le scritte dell'ultima schermata letta: «3. testo: Nessun articolo con il codice CT-350.»"""
    ultima = str((stato.get("letti_pc") or [""])[-1])[-20_000:]
    for riga in ultima.splitlines():
        if (m := re.match(r"\s{0,4}\d{1,4}\.\s(?:testo|scritta|avviso|messaggio):\s(.{3,200})", riga)) and _NON_C_E.search(m[1]):
            return " ".join(m[1].split())[:120]
    m = re.search(r"(?:comparsi|il programma ha risposto|il sito ha risposto)\s«([^»\n]{3,160})»", ultima)
    return " ".join(m[1].split())[:120] if m and _NON_C_E.search(m[1]) else ""


def fermo(stato: dict, nome: str, a: dict, chiesto) -> str:
    """Il motivo per non farlo, o ""."""
    if not isinstance(a, dict) or nome not in (*_SCRIVONO, *_CLICCANO, *_IN_FILA):
        return ""
    chiesto = str(chiesto or "")[:6000]
    detto = liscio(chiesto)
    for testo in _scritti(nome, a):
        if len(testo) <= 70 and _SEGNAPOSTO.fullmatch(testo) and liscio(testo).strip(" ()[]<>{}") not in detto:
            return (f"NON FATTO: «{testo.strip()}» e' un segnaposto, non un dato: in un programma resterebbe scritto cosi'. Se quel dato non lo sai e non e' obbligatorio lascia il campo vuoto; se serve, non salvare questa voce, "
                    "finisci il resto e di' all'utente che cosa manca.")
    for pulsante in _premuti(nome, a):
        if not _NUOVO.match(pulsante.strip()) or _VUOLE_CREARE.search(chiesto) or _NON_CREA.search(pulsante) or _ha_chiesto_quello(pulsante, chiesto) or not (risposta := _detto_dal_programma(stato)):
            continue
        if (chiave := liscio(pulsante)) in stato.setdefault("nuovi_fermati", set()):
            continue
        stato["nuovi_fermati"].add(chiave)
        return (f"NON FATTO: il programma ha appena detto «{risposta}», e l'utente non ha chiesto di crearne uno: puo' essere un codice o un nome sbagliato. Non crearlo tu: finisci quello che resta, e alla fine digli "
                f"che quello non c'e' e che non l'hai creato. Se invece l'ha chiesto lui, rifai questa stessa chiamata.")
    return ""
