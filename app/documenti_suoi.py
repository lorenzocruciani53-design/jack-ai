"""Un documento nuovo non si fa scrivendo sopra a uno dell'utente (25/12/2026).

«Poi mi servono due documenti, lasciali nella stessa cartella: uno col programma giorno per giorno e un altro con quello che dobbiamo ancora pagare»: l'AI ha cambiato il testo dentro a
«casa.docx», una prenotazione vera, e al suo posto c'era il programma. Il file di prima si riprende con «annulla», ma bisogna accorgersene.

Qui si ferma chi cambia un file dell'utente quando la richiesta e' di farne di nuovi, e si danno le chiamate giuste (crea_file), una per documento. Si cambia lo stesso se e' lui che l'ha
chiesto («nel file casa.docx correggi la data, poi fammi…»), o se quel file l'ha fatto Jack. Nel dubbio si fa come prima. Solo regole."""
from __future__ import annotations

import json
import re

from . import estranei, nella_cartella, riga_aperta
from .quale_riga import liscio

_I = re.IGNORECASE
_VUOLE = (r"(?:mi serv(?:e|ono|irebbe|irebbero|iranno|irà)|ci serv(?:e|ono|irebbero)|serv(?:e|ono) (?:anche|poi|inoltre)|ho bisogno di|avrei bisogno di|vorrei|voglio|dammi|fa(?:mmi|i|rmi|re|cci|mmene|nne|mmeli)|"
          r"mi (?:fai|prepari|scrivi|crei|faresti|prepareresti|butti gi[uù])|crea\w{0,5}|prepar\w{1,6}|scriv(?:i|imi|ere|ermi|imene)|gener\w{1,6}|butta(?:mi)? gi[uù]|"
          r"i need|we need|i want|i['’]d like|give me|make(?: me)?|create|write(?: me)?|draft|prepare|generate|"
          r"ich brauche|mach\w{0,2}|erstell\w{0,3}|schreib\w{0,2}|il me faut|j['’]ai besoin de|fais(?:-moi)?|cr[ée]e\w{0,2}|[ée]cri[st]|necesito|hazme|crea(?:me)?|escr[ií]be(?:me)?|preciso de|faz(?:-me)?|cria)")
_NUOVO = (r"(?:un(?:o|a|['’])?|due|tre|quattro|cinque|sei|\d{1,2}|dei|degli|delle|alcun[ie]|altr[ieoa]|nuov[oaie]|an?|two|three|four|five|some|another|new|ein(?:en?)?|zwei|drei|neue[sn]?|une?|deux|trois|des|dos|tres|unos|unas|dois|duas|uma?)")
_COSA = (r"(?:document[oi]?s?|dokumente?|documentos?|file|fogli(?:o|a|etto|etti)?|letter[ae]?s?|pdf|word|excel|riassunt[oi]|relazion[ei]|elenc(?:o|hi)|list[ae]?s?|tabell[ae]|programm[ai]|scalett[ae]|calendari[oi]?|verbal[ei]|"
         r"preventiv[oi]|schem[ai]|sched[ae]|promemoria|reports?|summar(?:y|ies)|sheets?|plans?|schedules?|pagin[ae]|briefe?|listen?|lettres?|cartas?)")
_FANNE = re.compile(rf"\b{_VUOLE}\b[^.!?\n]{{0,60}}?(?<!\w){_NUOVO}\s{{0,2}}(?:(?!{_COSA}\b)\w{{1,20}}\s{{1,3}}){{0,2}}{_COSA}\b", _I)

# Cambiare quello che c'e' scritto dentro. «Cambia i nomi», «togli il numero dal nome» parlano di come si chiamano i file.
_CAMBIA = re.compile(r"\b(?:(?:(?:mi|ci|l[oaie])\s{1,3}|l['’])cambi\b(?!\s{1,3}(?:(?:i|il|l[ae]|loro|tutti)\s{1,3}){0,2}(?:nom[ei]|cartell))|cambi(?:a|ami|are|ando|amo|ate|al[oaie])\b(?!\s{1,3}(?:(?:i|il|l[ae]|loro|tutti)\s{1,3}){0,2}(?:nom[ei]|cartell))|modific\w*|corregg\w*|corre(?:tto|tti|zion\w)\b|sostitu\w*|rimpiazz\w*|aggiorn\w*|aggiung\w*|inseri\w*|"
                     r"togli\w*(?!\s{1,3}(?:\w{1,20}\s{1,3}){0,4}(?:dal|dai)\s{1,3}nom)|cancell\w*|elimina\w*|complet(?:a|al[oaie]|are|ami)\b|compil\w*|riempi\w*|annot\w*|segna(?:l[oaie]|re|mi|ci)?\b|riscriv\w*|integra\w*|"
                     r"change\b(?!\s{1,3}(?:(?:the|their|all|its)\s{1,3}){0,2}(?:file\s{0,2})?names?)|edit|modify|correct|fix|replace|update|add|insert|remove|delete|complete|fill|rewrite|append|[äa]nder\w*|korrigier\w*|ersetz\w*|aktualisier\w*|erg[äa]nz\w*|modifi\w*|corrig\w*|remplac\w*|ajout\w*|"
                     r"reemplaz\w*|a[ñn]ad\w*|agreg\w*|actualiz\w*|substitu\w*|adicion\w*|atualiz\w*)", _I)
# «Fammi una lettera e aggiungi in fondo i saluti»: dopo un documento da fare, questi parlano di quello.
_ANCHE_NEL_NUOVO = re.compile(r"(?:aggiung|inseri|complet|integra|scriv|mett|add|insert|append|write|put|note|erg[äa]nz|ajout|a[ñn]ad|agreg|adicion)", _I)
_ADDOSSO = re.compile(r"\b(?:modifica|correggi|sostituisci|aggiorna|completa|compila|cambia|riempi|riscrivi|integra|sistema)l[oaie]\b|\b(?:change|edit|fix|correct|update|complete|rewrite)\s{1,3}(?:it|them)\b", _I)
_UN_DOC = r"(?:file|document\w{0,3}|dokument\w?|letter\w{0,2}|testo|testi|list[ae]?|elenc\w{1,3}|fogli?o?|not[ae]s?|appunti|diari\w{1,2}|registr\w{1,2}|contratt\w|modul\w{1,2}|verbal\w|tabell\w|ricett\w|relazion\w|programma|calendario|word|excel|sheet|brief)"
_GIA = (r"(?:nel(?:la|lo|le|l['’])?|nei|negli|al(?:la|lo|le|l['’])?|ai|agli|dal(?:la|lo|le|l['’])?|dai|dagli|il|lo|la|i|gli|le|l['’]|quel(?:lo|la|le|l['’])?|quei|quest[oaei]|tutt[ie] (?:i|gli|le)|ogni|the|this|that|these|those|my|den|das|die|"
        r"dem|le|les|el|los|las|o|os|as)")
_QUELLO = re.compile(rf"(?<!\w){_GIA}\s{{0,2}}(?:(?!{_UN_DOC}\b)\w{{1,20}}\s{{1,3}}){{0,1}}{_UN_DOC}\b", _I)
_IN_FONDO = re.compile(rf"\b(?:scriv\w{{0,4}}|mett\w{{0,6}}|metti|write|put|note)\b[^.!?\n]{{0,80}}\b(?:in fondo|in cima|sotto|dentro|nel(?:la|lo)?|at the (?:end|bottom|top)|into|in(?:side)? the)\b", _I)


# «Dovresti riportare nell'elenco, per ogni bambino, il telefono… e se a uno manca scrivimelo in un file a parte»: l'elenco si riempie, il file nuovo e' un altro.
_PORTA_DENTRO = re.compile(r"\b(?:riport|trascriv|ricopi|copi|mett|scriv|inser|segn|aggiung|port|compil|riemp|registr|put|writ|enter|copy|fill|transfer|eintrag|report|mets|pon|coloc)\w{0,8}\b[^.!?\n]{0,60}?\b(?:(?:nel|nella|nello|nei|nelle|negli|al|alla|into|in the|to the|in die|ins|dans|en el|en la)\b|nell['’]|all['’])"
                           r"(?!\s{0,2}(?:\w{1,12}\s{1,3})?(?:cartell|sottocartell|folder|desktop|documenti\b|documents\b))\s{0,2}(?P<x>\w{2,30}(?:\s{1,3}\w{1,30}){0,3})", _I)


# «Vanno riportate in presepi.xlsx, che sta nella cartella Presepi»: il file lo dice lui, col suo nome (26/12/2026: cinque volte gli si e' detto di no, e l'elenco e' rimasto vuoto).
_DENTRO_A = re.compile(r"\b(?:riport|trascriv|ricopi|copi|mett|scriv|inser|segn|aggiung|port|compil|riemp|registr|vann|va\b|vad|finisc|annot|aggiorn|put|writ|enter|copy|fill|goes|go\b|transfer|add|record|eintrag|trag|schreib|kommt|kommen|not[ei]|mets|[ée]cri|"
                       r"report|pon|anota|escrib|coloc|escrev)\w{0,8}\b(?P<fra>[^.!?\n]{0,80}?)\b(?:in|su|a|al|nel|sul|dentro(?: a)?|into|to|on|dans|en|em|auf)\s{1,3}[«\"“'‘]?(?P<x>[^\n«»\"“”;:]{1,60}?\.[A-Za-z]{2,5})\b", _I)
_LI_STANNO = re.compile(r"\b(?:che|quell[oaie]|trov\w+|stann?o?|sono|scritt[oaie]|elencat[oaie]|pres[oaie]|prend\w+|da|dal|dalla|dai|which|that|from|found|aus|von|der|die|qui|depuis|que|desde)\b", _I)


def _ci_va(chiesto: str, nome) -> bool:
    solo = liscio(re.split(r"[\\/]", str(nome or "").strip().strip("\"'«»"))[-1])
    return any(liscio(re.split(r"[\\/]", m["x"])[-1]) == solo or liscio(m["x"]).endswith(" " + solo) for m in _DENTRO_A.finditer(chiesto) if not _LI_STANNO.search(m["fra"]))


_LA_CARTELLA = re.compile(r"\b(?:sotto)?cartell[ae]\s{1,3}(?:[«\"“][^»\"”\n]{1,60}[»\"”]|\w{1,40})|\b\w{1,40}\s{1,3}folder\b|\bfolder\s{1,3}\w{1,40}", _I)   # «mettili nella cartella Casa» non parla di «casa.docx»


def _frasi(testo: str) -> list[str]:
    return [f for f in re.split(r"(?<=[.!?;])\s+|\n+|\bpoi\b|\bthen\b", testo) if f.strip()]


def _gambo(nome) -> str:
    return re.sub(r"\.[A-Za-z]{2,7}$", "", re.split(r"[\\/]", str(nome or "").strip().strip("\"'«»"))[-1])


def _radici(testo: str) -> set[str]:
    return {re.sub(r"[aeiou]+$", "", p) if len(p) > 4 else p for p in re.findall(r"[^\W\d_]{3,}", liscio(testo))}


def l_ha_chiesto(chiesto: str, nome) -> bool:
    """Ha chiesto lui di cambiare quello che c'e' scritto in un file, e puo' essere questo? Nel dubbio si'."""
    if _ci_va(chiesto, nome):
        return True
    sue, nuovo = _radici(_gambo(nome)), _FANNE.search(chiesto)
    da = nuovo.start() if nuovo else len(chiesto)
    if any(sue & _radici(m["x"]) or m.start() < da and re.match(rf"{_UN_DOC}\b", m["x"], _I) for m in _PORTA_DENTRO.finditer(chiesto)):
        return True
    for frase in _frasi(chiesto):
        dove = chiesto.find(frase)
        for m in (*_CAMBIA.finditer(frase), *_IN_FONDO.finditer(frase)):
            if dove + m.start() < da or not _ANCHE_NEL_NUOVO.match(m[0]):   # «segna che Conti ha pagato e fammi una lettera per gli altri»
                return True
            if _ADDOSSO.search(frase) or sue & _radici(_LA_CARTELLA.sub(" ", frase)) or any(dove + q.start() < da for q in _QUELLO.finditer(frase)):   # «fammi un documento, e nel documento metti anche gli orari»: e' quello nuovo
                return True
    return False


def nato(stato: dict, azione: str, esito: dict) -> None:
    """Un file che ha fatto Jack: quello si puo' cambiare quanto si vuole."""
    if azione in ("copia", "converti", "unisci", "dividi", "comprimi", "estrai") or azione == "scrivi" and str(esito.get("testo") or "").startswith("Scritto"):
        stato.setdefault("nati_qui", set()).update(re.split(r"[\\/]", str(n))[-1].strip().lower() for n in esito.get("file") or [] if n)


def _di_jack(stato: dict, nome: str) -> bool:
    """L'ha fatto Jack: in questa risposta, o prima nella chat («Ho creato «programma.docx»…»)."""
    solo = re.split(r"[\\/]", nome.strip())[-1].lower()
    if solo in (stato.get("nati_qui") or ()) or solo in (stato.get("messi_sul_pc") or {}):
        return True
    gambo = liscio(_gambo(solo))
    if len(gambo) < 3:
        return False
    for chi, testo in stato.get("detti_prima") or ():
        if chi == "assistant" and any(gambo in liscio(f) and re.search(r"\b(?:creat|scritt|salvat|preparat|mess[oa]\b|fatt[oa]\b|ecco|pront[oa]\b|created|wrote|written|saved|made|here)", f, _I) for f in _frasi(str(testo))):
            return True
    return False


def _del_pc(stato: dict, nome: str) -> str:
    """Il percorso vero di un file dell'utente che Jack ha gia' visto (letto, o in un elenco). "" = non l'ha visto."""
    solo = re.split(r"[\\/]", nome.strip().strip("\"'«»"))[-1].lower()
    for p in (*(stato.get("documenti_letti") or {}), *(stato.get("letti_dove") or {}).values(), *(stato.get("fogli_visti") or {})):
        if re.split(r"[\\/]", str(p))[-1].lower() == solo:
            return str(p)
    from . import nomi_da_esempio
    for testo in reversed(stato.get("letti_pc") or ()):
        cartella, file = nomi_da_esempio.nell_elenco(str(testo))
        if suo := next((f for f in file if f.lower() == solo), ""):
            return f"{cartella}/{suo}" if cartella else suo
    return ""


_DUE = re.compile(r"\b(?:un[oa]|il prim[oa]|la prima|one|the first|eine?s?|una?)\s{1,3}(?:con(?: dentro)?|col|coi|per|sul|su|di|with|for|about|mit|avec|con)\s{1,3}(?P<a>[^.!?\n]{3,120}?)\s{0,3}[,;]?\s{1,3}(?:e|ed|and|und|et|y)\s{1,3}"
                  r"(?:(?:un )?altr[oa]|un['’]altra|l['’]altr[oa]|un[oa]|il second[oa]|la seconda|another|the other|the second|one|eine?s?|otr[oa])\s{1,3}(?:con(?: dentro)?|col|coi|per|sul|su|di|with|for|about|mit|avec)\s{1,3}(?P<b>[^.!?\n;]{3,120})", _I)


def titoli(chiesto: str) -> list[str]:
    """«Uno col programma giorno per giorno e un altro con quello che dobbiamo ancora pagare» → i due titoli. [] = non li ha detti cosi'."""
    m = _DUE.search(chiesto)
    return [t[:1].upper() + t[1:] for t in (re.sub(r"\s+", " ", re.sub(r"^(?:il|lo|la|i|gli|le|l['’]|the)\s*", "", x.strip(), flags=_I)).strip(" ,:")[:80] for x in (m["a"], m["b"])) if t] if m else []


def chiamate(stato: dict, chiesto: str, cartella: str = "") -> list[str]:
    """crea_file, una per documento: il titolo e' quello che ha detto lui, il resto lo scrive l'AI."""
    nuovo = _FANNE.search(chiesto)
    frase = chiesto[nuovo.start():nuovo.end() + 60] if nuovo else ""
    che = "excel" if re.search(r"\bexcel\b|\bxlsx\b|foglio di calcolo|spreadsheet", frase, _I) else "pdf" if re.search(r"\bpdf\b", frase, _I) else "word"
    fuori = []
    for t in titoli(chiesto) or ["…"]:
        corpo = {"fogli": [{"nome": "…", "righe": [["…"], ["…"]]}]} if che == "excel" else {"sezioni": [{"titolo": "…", "testo": "…"}]}
        fuori.append("crea_file con " + json.dumps({"formato": che, "titolo": t, **corpo, **({"cartella": cartella} if cartella else {})}, ensure_ascii=False))
    return fuori


# «Nei Documenti c'è la lettera dove ha scritto le caratteristiche. Me li metti nel catalogo? È il programma che ho aperto»
_VA_NEL_PROGRAMMA = re.compile(r"\b(?:(?:nel|sul|[eè] il) (?:mio |nostro |suo )?(?:programma|gestionale|software|sito|portale)|nell['’]app(?:licazione)?|(?:programma|gestionale|finestra|pagina|sito|applicazione) (?:che|dove) (?:ho|abbiamo|[eè]|c['’][eè]|trovi|vedi)|"
                               r"(?:program|app|window|website) (?:i have|that is|that['’]s|which is) open|(?:in|into|on) (?:the|my|our) (?:program|app|software|website))\b(?! (?:di|del|della) (?:viaggio|gita|giornata|scuola|studio|lavoro)\b)", _I)


_E_IL_SITO = re.compile(r"\.(?:html?|css|scss|less|m?js|cjs|jsx|tsx?|php|vue|svelte|pyw?|java|cs|cpp|c|h|go|rb|rs|kt|swift|dart|lua|sql|json|ya?ml|toml|ini)\s*[\"'»]?\s*$", _I)


def _solo_da_leggere(stato: dict, azione: str, a: dict, chiesto: str) -> str:
    """Con un'AI vera, a meta' dei giochi da registrare ha scritto dentro alla lettera di chi li ha regalati (27/12/2026). "" = si puo' fare."""
    if azione not in ("cambia_testo", "sposta_righe") or not _VA_NEL_PROGRAMMA.search(chiesto):
        return ""
    for f in [a["file"]] if isinstance(a.get("file"), str) else [str(x) for x in a.get("file") or []]:
        if _E_IL_SITO.search(f):   # «me lo cambi nel sito?»: il sito sono quei file (31/12/2026: rifiutato quattro volte)
            continue
        if riga_aperta.e_il_programma(stato, {"file": [f]}, "non trovo"):   # «Mensa scolastica» e' il programma aperto: piu' avanti ci si va a scrivere davvero (27/12/2026)
            continue
        sue = _radici(_gambo(f))
        ci_va = _ci_va(chiesto, f) or any(_CAMBIA.search(x) or _IN_FONDO.search(x) and sue & _radici(x) for x in _frasi(chiesto)) or any(sue & _radici(m["x"]) or re.match(rf"{_UN_DOC}\b", m["x"], _I) for m in _PORTA_DENTRO.finditer(chiesto))
        if not _di_jack(stato, f) and not ci_va:   # «me li metti nel catalogo?» non parla della lettera
            nome = re.split(r"[\\/]", f)[-1]
            return (f"NON CAMBIATO: «{nome}» e' un documento dell'utente, serve solo per leggere i dati, e l'utente non ha chiesto di cambiarlo: resta com'e'. Quello che ha chiesto va scritto nel programma o nella pagina che ha davanti: "
                    "tante voci insieme con pc_ognuno («fai»: «compila», «righe» coi campi del modulo, «pulsante»), una sola coi suoi campi.")
    return ""


def fermo(stato: dict, azione: str, a: dict) -> str:
    """Il rifiuto, con le chiamate giuste. "" = si puo' fare."""
    chiesto = estranei.intera(stato)
    chiesto = nella_cartella.gli_esistenti(chiesto[:20_000]) if isinstance(chiesto, str) else chiesto
    if isinstance(chiesto, str) and not _FANNE.search(chiesto) and (no := _solo_da_leggere(stato, azione, a, chiesto)):
        return no
    if azione not in ("cambia_testo", "sposta_righe", "scrivi", "foglio") or azione == "foglio" and a.get("che") in ("guarda", "", None) or not isinstance(chiesto, str) or not (_FANNE.search(chiesto) or nella_cartella.da_creare(chiesto)):
        return ""
    vero = lambda k: str(a.get(k)).lower() in ("true", "si", "sì", "1")  # noqa: E731
    file = [a["file"]] if isinstance(a.get("file"), str) else [str(x) for x in a.get("file") or []]
    if azione == "foglio" and a.get("che") == "compila" and stato.get("suoi_detti", 0) and a.get("righe"):   # riempire le caselle vuote di un foglio suo non gli toglie niente: detto una volta, se l'AI insiste ha ragione lei (2/1/2027)
        return ""
    if not file or azione == "scrivi" and not (vero("in_fondo") or vero("in_cima") or vero("sostituisci") or a.get("cerca")):   # un file nuovo: quello che c'e' non si tocca mai
        return ""
    for f in file:
        suo = _del_pc(stato, f)
        if not suo and azione in ("scrivi", "foglio") or _di_jack(stato, f) or l_ha_chiesto(chiesto, f):
            continue
        gia, questa = stato.setdefault("suoi_ripetuti", {}), f"{azione} {json.dumps(a, sort_keys=True, ensure_ascii=False, default=str)[:4000]}"
        gia[questa] = gia.get(questa, 0) + 1
        if gia[questa] > 2:   # detto due volte, e insiste con la stessa chiamata: forse ha capito meglio lei, e con «annulla» si torna indietro
            continue
        nome, dove = re.split(r"[\\/]", f)[-1], re.sub(r"[\\/]?[^\\/]*$", "", suo or f) or str(a.get("cartella") or "")
        cc = chiamate(stato, chiesto, dove)
        stato["suoi_detti"] = stato.get("suoi_detti", 0) + 1
        return (f"NON CAMBIATO: «{nome}» e' un documento dell'utente, e l'utente non ha chiesto di cambiarlo: resta com'e'. "
                + ("Ha chiesto documenti NUOVI: si fanno con crea_file, una chiamata per ognuno, e l'app li" if len(cc) > 1 else "Ha chiesto un documento NUOVO: si fa con crea_file, e l'app lo") + " mette da sola nella cartella: " + "; ".join(cc) + ".")
    return ""
