"""Le pagine di un PDF, un documento che diventa PDF, una riga in piu' in un Word: la chiamata gia' scritta (25/12/2026).

«Dividimi il contratto in pagine singole», «togli l'ultima pagina da scansione.pdf», «mandami solo dalla 3 alla 5», «il PDF pesa troppo per la mail», «mettimi la lettera in PDF»,
«aggiungi in fondo al diario.docx…»: si fanno sul computer con una chiamata sola (pagine_pdf.py, nel_documento.py), e un'AI piccola che non ha l'azione davanti agli occhi apre un programma e si perde,
o rifa' il documento da capo e ne cambia l'aspetto. Quello che non e' chiaro si lascia all'AI: qui non si indovina."""
from __future__ import annotations

import json
import re

from . import da_un_file, in_ordine, lavoro_pc, nella_cartella

_I = re.IGNORECASE
_DOC = ("docx", "docm", "doc", "odt", "rtf", "xlsx", "xlsm", "xls", "ods", "pptx", "ppt", "odp")
_PDF = re.compile(r"(?<!\w)pdfs?\b", _I)
_PAG = r"(?:pagin[ae]|pag\.|pages?|seiten?|p[áa]ginas?)"
_N = (r"(?:\d{1,4}|(?:prim|ultim|second|terz|quart|quint|sest)[ae]|first|last|second|third|fourth|fifth|primeras?|[úu]ltimas?|segunda|tercera|primeira|terceira|premi[èe]res?|derni[èe]res?|deuxi[èe]me|troisi[èe]me|"
      r"(?:erste|letzte|zweite|dritte)n?)")
_FRA = r"(?:\s?[-–,]\s?|\s(?:e|ed|and|a|alla|al|to|bis|et|und|y|fino alla|fino a|à|até|hasta)\s(?:l[ae]\s|the\s|pagina\s)?|\s?e\sl['’]|\sall['’])"
_FILA = rf"{_N}(?:{_FRA}{_N}){{0,12}}"
_QUALI = (re.compile(rf"\b{_PAG}\s(?:da(?:lla)?\s|from\s|numero\s|von\s)?(?P<x>{_FILA}(?:\sin poi)?)\b", _I),
          re.compile(rf"\b(?P<x>(?:ultim|prim)[ae]\s(?:\d{{1,3}}|due|tre|quattro|cinque)|(?:first|last)\s(?:\d{{1,3}}|two|three))\s{_PAG}", _I),
          re.compile(rf"\b(?P<x>{_FILA})\s{_PAG}", _I),
          re.compile(rf"\b(?:da(?:lla)?|from)\s(?:{_PAG}\s)?(?P<x>\d{{1,4}}\s(?:a|alla|to)\s(?:{_PAG}\s)?\d{{1,4}}|\d{{1,4}}\sin poi)\b", _I))
_NEGA = r"(?<!non )(?<!senza )(?<!not )(?<!don't )(?<!mai )"
_TOGLIE = re.compile(_NEGA + r"\b(?:togli|elimin|cancell|lev(?:a|am|are|al)|rimuov|scart|remov|delet|drop\b|entfern|l[öo]sch|supprim|enl[èe]v|quit(?:a|ar)\b|borr[ae]|apag)", _I)
_GIRA = re.compile(_NEGA + r"\b(?:gira(?:mi|lo|la|li|re|melo)?\b|ruot|raddrizz|capovolg|rotat|turn (?:it|the|this|my)\b|dreh|tourne|pivot|girar|rotar)|\b(?:storto|storta|sottosopra|capovolto|di traverso|sideways|upside down)\b", _I)
_DIVIDE = re.compile(_NEGA + r"\b(?:divi(?:d|s)|suddivi|separ|spezz|smembr|split|auf?teil|trenn|s[ée]par|spacch)", _I)
_ESTRAE = re.compile(_NEGA + r"\b(?:estra|prend|tien|tenere|mand|salv|copi|dammi|voglio|vorrei|mi serv|serv(?:e|ono)\b|ricav|isol|extract|keep|take|save|give|need|get|send|ausschneid|speicher|extra|gard|sac|guard|quiero|quero)", _I)
_ALLEGGERISCE = re.compile(_NEGA + r"\b(?:rimpiccol|rimpicciol|riduc|ridur|ridott|alleggeri|compr[ie]m|compress|schiacci|shrink|reduce|smaller|lighter|verkleiner|komprim|r[ée]dui|reduz|reduc)|\bpesa (?:troppo|meno|di meno)|\bpi[uù] legger|\btroppo (?:pesante|grande|grosso)|\btoo (?:big|large|heavy)", _I)
_PESO = re.compile(r"\b(\d{1,3})(?:[.,](\d))?\s?(?:mb|mega(?:byte)?s?)\b", _I)
_SINGOLE = re.compile(rf"\bpagin[ae] (?:singol|separat|divers|per pagin)|\bsingol[ea] {_PAG}|\bun (?:file|pdf|documento) (?:per|a|ogni) (?:ogni |ciascuna )?pagina|\buna per (?:una|file)\b|\b(?:ogni|ciascuna) pagina\b|"
                      rf"\bfile (?:separati|diversi|singoli)|\bone (?:file|pdf) (?:per|for each) page|\b(?:single|separate|individual) (?:pages|files|pdfs)|\bper pagin[ae]\b|\bin pagin[ae]\b|\binto (?:pages|separate)|\b(?:every|each) page\b", _I)
_OGNI = re.compile(r"\b(?:ogni|every|da|di|of)\s(\d{1,3}|due|tre|quattro|cinque)\s(?:pagine|pages)\b(?!\s(?:in poi|a\b))", _I)
_IN_PARTI = re.compile(r"\bin (?:due|tre|quattro|2|3|4|piu|più) (?:part|pezz|file|pdf|document)|\ba met[aà]\b|\bin half\b|\binto (?:two|2|three|3) ", _I)
_FOTO = re.compile(r"\bin (?:formato )?(jpe?g|png|webp|tiff?|immagin[ei]|foto(?:grafi[ae])?|images?|pictures?|photos?)\b|\b(?:to|into|as|als|en|em) (?:an? )?(jpe?g|png|webp|tiff?|images?|pictures?|photos?|bild(?:er)?|im[áa]gen(?:es)?|imagens?)\b", _I)
_DIVENTA = re.compile(r"\b(?:convert|trasform|cambi|fa(?:i|mm|nn|l|re|cci)|mett|salv|esport|crea|cre[aei]|turn|make|save|export|change|konvertier|umwandel|wandl|speicher|conviert|convertis|enregistr|guard|salv|pass[ai])", _I)
_IN_PDF = re.compile(r"\b(?:in|to|into|as|come|a|als|en|em|como|comme)\s(?:(?:un|formato|a|an|the|file|ein|einen)\s){0,2}pdf\b|\b(?:il|un|fa(?:mmi|i|nne) (?:il|un)|versione|the|a)\s(?:file\s)?pdf\s(?:di|del|dell|della|of|from|version)\b", _I)
_UNISCE = re.compile(r"\b(?:unis(?:c|si)|unir|accorp|fond[ie]|merg|combin|insieme|un(?:o|ico)? solo|zusammenf|verbind|fusion|junt)", _I)
_ZIP = re.compile(r"\bzip|\brar\b|\b7z\b|\barchivio\b", _I)
_PER_GRUPPI = re.compile(r"\bper (?:anno|mese|giorno|tipo|cliente|formato|data)\b|\bby (?:year|month|type|date)\b|\bcartell[ae] (?:per|diverse|separate)", _I)
_STAMPA = re.compile(r"\bstamp|\bprint|\bdruck|\bimprim", _I)
_CREA_NUOVO = re.compile(r"\b(?:scriv|prepar|compon|write|draft)\w{0,6}\s(?:un|una|a|an)\b", _I)
_AGGIUNGE = re.compile(_NEGA + r"\b(?:aggiung|inserisc|inserir|metti(?:ci)?\b|scrivi(?:ci)?\b|add\b|append|insert|hinzuf|f[üu]ge?\b|ajout|a[ñn]ad|agreg|acrescent|adicion)", _I)
_DOPO_CHE = re.compile(r"\b(?:sotto(?: a| alla| al)?|dopo(?: la riga| la voce| il titolo| il paragrafo)?|after|below|under|nach|unter|apr[èe]s|sous|despu[ée]s de|debajo de|depois de)\s[«\"“]([^«»\"“”\n]{2,80})[»\"”]", _I)
_IN_CIMA = re.compile(r"\b(?:in cima|all['’]inizio|in testa|at the (?:top|beginning|start)|come prima riga|ganz oben|au d[ée]but|al principio|no in[íi]cio)\b", _I)


# «Le foto sono in Immagini», «nella cartella Foto in Immagini»: e' un posto, non quello che deve diventare il PDF
_STANNO_LI = re.compile(r"\b(?:sono|stanno|sta|ho|trovi|trovate|messe|salvate|cartella(?:\s[^\s,.;]{1,30}){0,3})\s{1,3}in\s(?=(?:immagini|foto)\b)", _I)


def _testo(chiesto) -> str:
    return " ".join(chiesto[:3000].replace("’", "'").split()) if isinstance(chiesto, str) else ""


def _file(testo: str, tipi: tuple) -> list[str]:
    """I file di quel tipo nominati nella richiesta, col percorso se l'ha detto."""
    return list(dict.fromkeys(n for n, sicuro, _a, _b in da_un_file.nomi(testo) if n.rsplit(".", 1)[-1].lower() in tipi))[:12]


def _pagine(testo: str) -> str:
    """«dalla 3 alla 5», «l'ultima», «2 e 6», come l'ha detto: il PC lo capisce (pagine_pdf.pagine_dette)."""
    for come in _QUALI:
        if m := come.search(testo):
            return re.sub(r"\s(?:ed?|and)\sl['’]", ", ", " ".join(m["x"].split())).replace(" all'", " a ")
    return ""


def _meta(testo: str) -> dict:
    dove = lavoro_pc.cartella_chiesta(testo)
    return {"in": dove} if dove else {}


def chiamata(chiesto) -> tuple[dict, str] | None:
    """(gli argomenti di pc_file_cambia, una nota). None = non e' una di queste cose, o non e' chiara."""
    testo = _testo(chiesto)
    if nella_cartella.le_diapositive(chiesto):   # «le foto sono in Immagini, le regole in un PDF: mi prepari le diapositive?»: diventava «trasforma il PDF in immagini» (2/1/2027)
        return None
    if not testo or _PER_GRUPPI.search(testo) or _ZIP.search(testo) or _UNISCE.search(testo) or _CREA_NUOVO.search(testo):
        return None
    if len(in_ordine.regole(testo)) >= 2:   # «le foto in Foto, i PDF in Carte»: sono cartelle. Diventava «converti i PDF in foto», e a cartella divisa Jack diceva che non era ancora fatto (26/12/2026)
        return None
    pdf = _file(testo, ("pdf",))
    documenti = _file(testo, _DOC)
    fuori = {n for n, *_x in da_un_file.nomi(testo)} - set(pdf) - set(documenti)
    if _PDF.search(testo) and not documenti and not fuori:
        file, quali, col_nome = {"file": pdf or ["…"]}, _pagine(testo), "" if pdf else "«file» = il nome del PDF, si trova con pc_file_leggi azione «cerca»"
        nota = lambda *x: "; ".join(n for n in (*x, col_nome) if n)  # noqa: E731
        if _GIRA.search(testo) and not _DIVIDE.search(testo):
            verso = "270" if re.search(r"\bsinistr|\bantiorari|\bleft\b|\bcounter", testo, _I) else "180" if re.search(r"\bsottosopra|\bcapovol|\bupside|\b180\b|\btesta in gi", testo, _I) else "90"
            return {"azione": "dividi", **file, "gira": verso, **({"pagine": quali} if quali else {}), **_meta(testo)}, nota("90 = verso destra, 270 = verso sinistra, 180 = sottosopra")
        if _TOGLIE.search(testo) and quali:
            return {"azione": "dividi", **file, "pagine": quali, "togli": True, **_meta(testo)}, nota("ne fa uno nuovo senza quelle pagine, e l'originale resta intero")
        if _ALLEGGERISCE.search(testo) and not quali and not _FOTO.search(testo):
            peso = _PESO.search(testo)
            return {"azione": "converti", **file, "formato": "pdf", **({"peso": f"{peso[1]}{'.' + peso[2] if peso[2] else ''}"} if peso else {}), **_meta(testo)}, nota("lo stesso PDF piu' leggero, col suo nome e «(leggero)»")
        if (m := _FOTO.search(_STANNO_LI.sub(" nella cartella ", testo))) and _DIVENTA.search(testo) and not quali:
            tipo = (m[1] or m[2]).lower()
            return {"azione": "converti", **file, "formato": {"jpeg": "jpg", "tif": "tiff"}.get(tipo, tipo if tipo in ("jpg", "png", "webp", "tiff") else "jpg"), **_meta(testo)}, nota("una immagine per pagina")
        if _DIVIDE.search(testo) or _SINGOLE.search(testo) and _ESTRAE.search(testo):
            if ogni := _OGNI.search(testo):
                return {"azione": "dividi", **file, "pagine": f"ogni {({'due': '2', 'tre': '3', 'quattro': '4', 'cinque': '5'}).get(ogni[1].lower(), ogni[1])}", **_meta(testo)}, nota()
            if quali and not _SINGOLE.search(testo):
                return {"azione": "dividi", **file, "pagine": quali, **_meta(testo)}, nota("«1-3; 4-6» ne fa due file, «3-5» uno solo con quelle pagine")
            if _IN_PARTI.search(testo):
                return {"azione": "dividi", **file, "pagine": "…", **_meta(testo)}, nota("«pagine» = quali vanno in ogni file, es. «1-3; 4-6»: quante pagine ha lo dice pc_file_leggi")
            if _SINGOLE.search(testo) or re.search(_PAG, testo, _I):
                return {"azione": "dividi", **file, **_meta(testo)}, nota("senza «pagine» ne fa uno per ogni pagina")
            return None
        if quali and _ESTRAE.search(testo) and re.search(r"\b(?:solo|soltanto|solamente|estra\w+|only|just|extract\w*|ricav\w+|isol\w+|nur|seulement|s[oó]lo|somente|apenas)\b", testo, _I) and not _STAMPA.search(testo):
            return {"azione": "dividi", **file, "pagine": quali, **_meta(testo)}, nota("un PDF nuovo con solo quelle pagine, l'originale resta intero")
        return None
    if documenti and not pdf and not fuori:
        if _IN_PDF.search(testo) and _DIVENTA.search(testo) and not da_un_file._CAMBIA.search(testo) and not _AGGIUNGE.search(re.sub(r"(?i)\bmetti\w*", " ", testo)):
            return {"azione": "converti", "file": documenti, "formato": "pdf", **_meta(testo)}, "lo mette in PDF il programma con cui e' fatto, senza farsi vedere; l'originale resta"
        nel = [d for d in documenti if d.rsplit(".", 1)[-1].lower() in ("docx", "docm", "odt")]
        if len(nel) == len(documenti) == 1 and _AGGIUNGE.search(testo) and not da_un_file._CAMBIA.search(testo) and not re.search(r"\bfoto|\bimmagin|\blogo|\bfirma\b|\bpicture|\bimage", testo, _I):
            dopo, cima = _DOPO_CHE.search(testo), _IN_CIMA.search(testo)
            return ({"azione": "scrivi", "file": nel, **({"cerca": dopo[1].strip()} if dopo else {"in_cima": True} if cima else {"in_fondo": True}), "testo": "…"},
                    "«testo» = solo le righe nuove: prendono da sole l'aspetto di quelle accanto. In una tabella: i valori della riga separati da «;»" + ("" if dopo else ". Per metterle dopo un punto preciso: «cerca» = le parole di quella riga"))
    return None


def pronte(chiesto) -> str:
    if not (c := chiamata(chiesto)):
        return ""
    return f"si fa con una chiamata, senza aprire programmi: pc_file_cambia con {json.dumps(c[0], ensure_ascii=False)}" + (f" ({c[1]})" if c[1] else "") + "."


def manca(stato: dict, chiesto) -> str:
    """Sta per rispondere, e quel lavoro sul documento non l'ha fatto nessuno. "" = fatto, o non e' questo."""
    fatti = set(stato.get("fatto_ai_file") or ())
    if not (c := chiamata(chiesto)) or {c[0]["azione"], "annulla"} & fatti or c[0]["azione"] == "scrivi" and "cambia_testo" in fatti:
        return ""
    return f"Quel lavoro sul documento non e' ancora fatto. Adesso: pc_file_cambia con {json.dumps(c[0], ensure_ascii=False)}" + (f" ({c[1]})" if c[1] else "") + "."
