"""«Il foglio e i modelli lasciali come sono», e l'AI ci scriveva dentro (2/1/2027).

Provando Jack con un'AI vera: le lettere per chi non ha pagato, una mail che diceva «ho versato 30 euro», e lei provava a segnarlo nel foglio. L'utente aveva detto di non toccarlo, e nessuno la fermava.
- vietati():  di che cosa ha detto «non toccarlo», con le parole sue: il foglio, i modelli, il file delle rate, prezzi.xlsx;
- fermo():    questa chiamata cambierebbe proprio quello? Si ferma sempre: l'ha detto lui.
Se nella stessa richiesta chiede anche di scriverci («il foglio non toccarlo, aggiungi solo la riga di Ada nel foglio»), se e' un pezzo solo («non toccare le formule del foglio», «il resto lascialo com'e'»), o se dopo ha cambiato
idea, non si dice niente. Solo regole. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_FOGLI, _TESTI = (".xlsx", ".xlsm", ".xls", ".ods", ".csv", ".tsv"), (".docx", ".docm", ".doc", ".odt", ".rtf", ".txt", ".md")
_CHE = r"(?:fogli[oe]?(?: (?:di calcolo|excel))?|file(?: (?:excel|word))?|excel|word|tabell[ae]|document[oi]|modell[oi]|letter[ae]|original[ei]|registr[oi]|elenc(?:o|hi)|list[ae]|listin[oi]|preventiv[oi]|contratt[oi]|verbal[ei]|[\w' -]{1,40}\.(?:xlsx?|xlsm|ods|csv|tsv|docx?|odt|rtf|txt|md))"
_UN = r"(?:il |lo |la |i |gli |le |l'|quel |quell'|quella |quei |quelle |questo |questa |questi |queste |quest'|(?:il|la|i|le) mi[oae]i? |nessuno dei |nessun |tutti i |tutte le )"
_DI_CHE = r"(?: (?:de[il]|della|dello|dell'|delle|degli|con (?:le|i|gli|la|il)|di|che (?:ti )?ho (?:detto|dato|mandato)|che (?:c'e|ci sono|trovi)(?: li)?) ?[\w']{0,20}(?: [\w']{1,20})?)?"
_COSA = [rf"(?:{_UN}|(?=[\w'-]{{1,40}}(?: [\w'-]{{1,20}}){{0,3}}\.(?:xls|ods|csv|tsv|doc|odt|rtf|txt|md)))(?P<che{k}>{_CHE})(?P<di{k}>{_DI_CHE})" for k in range(3)]
_COSI = r"(?:stare|cosi(?: com'e| come (?:e|sono|sta|stanno))?|com'e|come (?:e|sono|sta|stanno|era|erano)|intatt[oaie]|in pace|perdere)"
_CAMBIARE = r"(?:tocc|cambi|modific|alter|ritocc|sovrascriv|aggiorn|corregg)\w{1,7}"
_RESTA = (rf"(?:lascial[oaie](?: (?:{_COSI}|li))?|lasciamel[oaie] {_COSI}|l[oaie] (?:lasci|lasciamo|lascerei) {_COSI}|l[oaie] voglio (?:lasciare )?{_COSI}|(?:resta|restano|rimane|rimangono|deve (?:restare|rimanere)|devono (?:restare|rimanere)|ha da restare) {_COSI}|"
          rf"non (?:me |ce )?(?:l[oaie] |l')?(?:(?:devi|dovete|voglio|vorrei|puoi) (?:che )?)?{_CAMBIARE}|non (?:va|vanno) (?:toccat|cambiat|modificat)[oaie]|non si tocca(?:no)?|non (?:devi|dovete) (?:toccarl|cambiarl|modificarl)[oaie])")
_PRIMA = re.compile(rf"(?:\A|[ ,:(]){_COSA[1]}(?: (?:e|ed|o|ne) {_COSA[2]})?,? (?:pero |invece |mi raccomando,? |tu )?{_RESTA}(?P<coda>[^.;!?\n]{{0,60}})")
_DOPO = re.compile(rf"\b(?:non (?:mi |me |devi |dovete |voglio (?:che tu )?)?{_CAMBIARE}|senza (?:mai )?{_CAMBIARE}|guai a (?:chi )?{_CAMBIARE}) (?:per (?:niente|nessun motivo) |mai |assolutamente |pero )?(?:(?:niente|nulla) (?:nel|nella|nei|nelle|nell'|dentro|del|della|dell'|in) ?)?(?:{_UN})?(?P<che1>{_CHE})(?P<di1>{_DI_CHE})(?: (?:e|ed|o|ne) {_COSA[2]})?(?P<coda>[^.;!?\n]{{0,60}})")
_LASCIA = re.compile(rf"\blascia(?:mi|te|temi)? (?:{_COSI} )?{_COSA[1]}(?: (?:e|ed) {_COSA[2]})? ?(?P<cosi>{_COSI})?(?P<coda>[^.;!?\n]{{0,60}})")
# un pezzo solo, o con un'eccezione
_MA = re.compile(r"\b(?:tranne|a parte|eccetto|salvo|fuorche|solo|soltanto|ma (?!non\b|mi raccomando)|pero (?!non\b)|se non|finche|prima di|fino a|quando|se )")
_ORDINE = re.compile(r"\b(?:aggiung|segn|scriv|compil|complet|aggiorn|corregg|sistem|inseri|mett|riemp|ordin|riordin|togli|cancell|elimin|cambi|modific|annot|registr|sostitu|riscriv|colora|evidenzi)\w{0,9}\b(?P<in_mezzo>[^.;!?\n]{0,70}?)\b(?:nel|nella|nello|nell'|nei|nelle|sul|sulla|al|alla|all'|dal|dalla|dall'|il|la|l'|i|le|quel|quello|questo) ?(?P<che>" + _CHE + r")\b")
_NO = re.compile(r"\b(?:non|senza|mai|guai|niente|nulla|evita\w*)\b[^,:]{0,40}\Z")
_NUOVO = re.compile(r"\b(?:nuov[oa]|altr[oa]|separat[oa]|a parte)\b")


def _frasi(detto: str) -> list[str]:
    return re.split(r"[;!?\n]|\.(?=\s|\Z)", detto)


def _di_che_tipo(che: str) -> str:
    """«fogli», «testi», «file» (qualunque), o il nome del file."""
    if re.search(r"\.[a-z]{2,4}\Z", che):
        return che
    return "fogli" if re.match(r"fogl|excel|tabell|file excel", che) else "testi" if re.match(r"word|document|file word", che) else "file" if re.match(r"file|original", che) else che[:6]


def _ci_scrive(detto: str, tipo: str) -> bool:
    """Nella stessa richiesta vuole che ci si scriva: allora non si sa."""
    for f in _frasi(detto):
        for m in list(_ORDINE.finditer(f))[:12]:
            suo = _di_che_tipo(m["che"])
            if (suo == tipo or tipo == "file" and suo in ("fogli", "testi")) and not _NO.search(f[:m.start()]) and not _NO.search(m["in_mezzo"]) and not _NUOVO.search(f[m.start():m.end() + 14]):
                return True
    return False


def vietati(chiesto) -> list[tuple[str, str, str]]:
    """[(che tipo di cosa, di che cosa parla: «delle rate», la frase)]."""
    detto = liscio(str(chiesto or "")[:8000]).replace("’", "'")
    detto, fuori = re.sub(r"[ \t\xa0]+", " ", detto), []
    for f in _frasi(detto)[:200]:
        for come in (_PRIMA, _DOPO, _LASCIA):
            for m in list(come.finditer(f[:1500]))[:4]:
                if come is _LASCIA and not (m["cosi"] or re.match(rf"lascia(?:mi|te|temi)? {_COSI} ", m[0])) or _MA.search(m["coda"]):
                    continue
                for k in ("1", "2"):
                    che = m.groupdict().get(f"che{k}")
                    if che and not _ci_scrive(detto, tipo := _di_che_tipo(che.strip())):
                        fuori.append((tipo, " ".join((m[f"di{k}"] or "").split()), " ".join(f.split())[:160]))
    return list(dict.fromkeys(fuori))[:8]


_SUE = frozenset("dei del della dello delle degli dell con che detto dato mandato sono trovi questo anno mese nuovo vecchio".split())


def _e_lui(file: str, tipo: str, di: str) -> bool:
    percorso = liscio(file)
    nome = re.split(r"[\\/]", percorso)[-1]
    come = "." + nome.rpartition(".")[2] if "." in nome else ""
    if "." in tipo:
        return nome == re.split(r"[\\/]", tipo)[-1].strip() or nome.endswith(" " + tipo.strip()) or tipo.strip().endswith(" " + nome)
    giusto = tipo == "file" or tipo == "fogli" and come in _FOGLI or tipo == "testi" and come in _TESTI or tipo not in ("file", "fogli", "testi") and any(p[:6] == tipo for p in re.findall(r"[a-z]{4,}", percorso))
    parole = [] if di.startswith("che ") else [p for p in re.findall(r"[a-z]{4,}", di) if p not in _SUE]
    return giusto and (not parole or any(p[:5] in percorso for p in parole))


_CAMBIA = ("cambia_testo", "correggi", "riscrivi", "traduci", "sposta_righe", "scrivi", "rinomina")


def fermo(stato: dict, azione: str, a: dict, intera) -> str:
    """Il rifiuto. "" = puo'."""
    if azione not in _CAMBIA and not (azione == "foglio" and a.get("che") not in (None, "", "guarda")) or a.get("nuovo_nome") and azione != "rinomina" or not (no := vietati(intera)):
        return ""
    nuovi = {liscio(re.split(r"[\\/]", str(x.get("file") or ""))[-1]) for x in stato.get("scritti_davvero") or () if isinstance(x, dict) and x.get("nuovo")}
    letti = {liscio(re.split(r"[\\/]", str(d))[-1]) for d in (stato.get("documenti_letti") or {})}
    for file in (a.get("file") if isinstance(a.get("file"), list) else [a.get("file")])[:40]:
        corto = liscio(re.split(r"[\\/]", str(file or ""))[-1])
        if not corto or corto in nuovi or azione == "scrivi" and corto not in letti:
            continue
        for tipo, di, frase in no:
            if _e_lui(next((str(d) for d in (stato.get("documenti_letti") or {}) if liscio(re.split(r"[\\/]", str(d))[-1]) == corto), str(file)), tipo, di):
                return (f"NON FATTO: l'utente ha detto di lasciare com'e' «{re.split(r'[\\/]', str(file))[-1]}» (le sue parole: «{frase}»). Non cambiarlo in nessun modo: il resto del lavoro si fa lo stesso. "
                        "Se li' dentro c'e' qualcosa di non aggiornato, diglielo nella risposta, e lo sistema lui.")
    return ""
