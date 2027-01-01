"""Un lavoro sulle parole di un file («traducimi welcome.txt e salvalo sul desktop», «riassumi relazione.docx», «che cosa dice contratto.pdf»): quale file, se e' gia' stato aperto,
e la chiamata pronta per il passo che manca. Un'AI vera l'ha mandato in stampa, ne ha fatto uno zip, l'ha spostato, e poi ha raccontato la traduzione inventata di un file mai aperto,
«salvata» con un nome che non c'era (24/12/2026)."""
from __future__ import annotations

import json
import re

from . import lavoro_pc, per_intero, stesso_aspetto

_TIPI = "txt text md rtf doc docx odt pdf csv tsv xls xlsx ods ppt pptx odp htm html srt log eml pages".split()
_DI_TESTO = ("txt", "md", "csv", "tsv", "htm", "html", "srt", "log")   # quelli che «scrivi» sa fare
_PEZZO = re.compile(r"[^\s«»\"“”„*?<>|,;()`]+")
_FRA_VIRGOLETTE = re.compile(r"[«\"“„]([^«»\"“”„\n*?<>|]{1,160})[»\"”“]")
_ATTACCATO = re.compile(r"(?i)^(?:(?:de|ne|a|su|da)?ll?|un|d|quest|quell|c)['’](?=\w)")
_VERBO = re.compile(r"(?i)(?:tradu|riass(?!unt)|sint(?!es|om)|corr(?!ier|ispett|ent)|risc(?!ald|ont)|semp|legg|apr(?!ile)|mostr(?!a\b)|transl|summ|rewr|reph|proof|read|open|show|übers|uebers|zusamm|korrig|lies|öffne|resum|r[ée]sum|corrig|r[ée][ée]cr|lis(?!t)|ouvr|lee|abr|lei(?!st))")
_COL_NOME = re.compile(r"(?i)\b(?:as|come|als|comme|como|(?:col|con il|with the|mit dem|sous le|avec le|con el|com o) (?:nome|name|namen|nom|nombre)|chiama(?:lo|la)|call it|name it)(?: (?:di|del) file)?[ :]*[«\"“„]?$")
# Le parole che stanno davanti al nome di un file senza farne parte. Se ce n'e' un'altra («relazione finale.docx») il nome puo' cominciare prima: allora si cerca con l'asterisco.
_DAVANTI = set("""il lo la i gli le un uno una del dello della dei degli delle al allo alla nel nello nella nei sul sulla dal dalla di da in a su con per e o questo questa quel quello quella mio mia file
documento testo pdf word lettera chiama chiamato chiamata intitolato nome traduci traducimi traduzione riassumi riassumimi riassunto correggi correggimi riscrivi leggi leggimi apri dice contiene parla the a an my this that of from
in to called named translate summarize summarise summary rewrite read open proofread el los las mi del de en traduce resume lee abre le les mon ma du des dans traduis lis ouvre der die das den dem mein meine
datei übersetze lies aus von o os as meu minha no na traduza resuma leia abra""".split())
_CAMBIA = re.compile(r"\b(?:traduc|traduzion|tradurr|tradot|riassum|riassunt|sintetizz|riscriv|riscritt|correg|corrett|semplific|translat|summar|rewrit|rephras|proofread|tradui[rtst]|traduct|r[ée]sum|r[ée][ée]cri|corrig|"
                     r"[üu]e?bersetz|zusammenfass|umschreib|korrigier|traduz|tradu[cç]|reescr|corrij)\w{0,12}", re.I)
_DICE = re.compile(r"\b(?:legg(?:i|imi|ilo|ila|imel[oa]|ere)\b|(?:che|cosa|cos['’]) ?(?:cosa )?(?:dice|contiene|(?:c['’] ?)?[èe]['’]? (?:scritto|dentro))|di (?:che|cosa)(?: cosa)? parla|read\b|what does\b|what(?: is|['’]s) (?:written |inside |in\b)|"
                   r"vorles\w{0,3}|was steht\b|que dit\b|qu[ée] dice\b|o que diz\b)", re.I)
# «Traduci questa frase: il file relazione.pdf è pronto», «correggi il nome del file»: di quel file non c'e' niente da leggere.
_NON_IL_FILE = re.compile(r"\b(?:quest[aoe]|this|these|following|diese[nrsm]?|folgende[nrsm]?|cette|ces?|est[aeo]s?|ess[ae]s?|segg?uente|siguiente|suivante?) (?:frase|testo|messaggio|mail|email|e-mail|paragraf|parol|rig|sentence|text|message|"
                          r"paragraph|word|satz|nachricht|wört|phrase|mensaje|texto|mensagem)|\b(?:il|i|the|den|die|le|les|el|los|os?) (?:nom[ei]|names?|namen|noms?|nombres?|nomes?) (?:d|of|von|du)\w*", re.I)
_SALVA = re.compile(r"\b(?:salv|save\b|speicher|enregistr|guarda(?:lo|la|r)?\b|(?:cre\w{1,3}|fa(?:mmi|i|lo)?|make|create) (?:(?:un|a|il|the) )?(?:nuovo |new )?file\b)\w{0,8}", re.I)
_NON_C_E = re.compile(r"\bnon\b[^.!?\n]{0,70}\b(?:trov|esist|c['’][eè]|riesc|riusc|ho potuto|si (?:apre|legge))|\b(?:can(?:no|')t|could(?: not|n't)|not found|does(?: not|n't) exist)\b|\bquale\b[^.!?\n]{0,60}\?", re.I)
_LEGGONO = re.compile(r"^pc_file_\w+\([^\n]*\bazione=leggi\b|^pc_(?:leggi|guarda|foto|elementi|finestra_usa|browser_leggi|browser_elementi|comando)|^(?:leggi_|cerca_nei|esegui_comando)")
_SCRIVONO = re.compile(r"^pc_file_\w+\([^\n]*\bazione=scrivi\b|^pc_(?:scrivi_testo|comando|messaggio)|^(?:crea|scrivi|modifica)_(?:file|presentazione)|^esegui_comando")
# Il file dove mettere il lavoro, non quello da cui partire: «salvalo in saluti.txt», «crea un file note.txt con dentro la traduzione di…».
_E_LA_META = re.compile(r"(?i)\b(?:salv|mett|registr|esport|scrivi|save|store|put\b|write|speicher|schreib|enregistr|[ée]cri[st]|gu[áa]rda|escribe|salve|guarde)\w*\b(?:(?!c['’]|cos[ae]\b|what\b|contenut|\b(?:di|del|of|von|de)\b)[^.;:!?\n]){0,60}?"
                        r"\b(?:in|into|to|nel|nello|su|dans|en|em|unter|als|as|come|como|comme)\s+(?:(?:un|uno|il|a|an|the|ein|einer|un|una|um|le)\s+)?(?:(?:nuovo|new|neue[nr]?|nouveau|nuevo|novo)\s+)?(?:(?:file|documento|datei|fichier|archivo|arquivo)\s+)?"
                        r"(?:(?:chiamato|called|named|namens|appel[ée]|llamado|chamado)\s+)?[«\"“„]?$"
                        r"|\b(?:cre|fa(?:mmi|i)?\b|scrivi|make|create|write|erstell|cr[ée]e|cria)\w*\s+(?:(?:un|uno|a|an|the|eine?|une?|um)\s+)?(?:(?:nuovo|new|neue|nouveau|nuevo|novo)\s+)?(?:file|documento|datei|fichier|archivo|arquivo)\s+"
                        r"(?:(?:di testo|chiamato|col nome|called|named)\s+){0,2}[«\"“„]?$")


# «…di hotel.txt in albergo.txt»: il secondo e' quello nuovo.
_DA_UNO_ALL_ALTRO = re.compile(r"(?i)[»\"”]?\s{1,4}(?:in|into|to|nel|su|as|come|als|en|dans|em)(?:\s{1,4}(?:un|a|an|the|il))?(?:\s{1,4}(?:nuovo|new))?(?:\s{1,4}(?:file|documento))?\s{1,4}[«\"“„]?")


# «In giro di dicembre.txt c'e' quello che ha venduto ognuna»: una preposizione puo' stare dentro al nome, che allora comincia prima (26/12/2026: l'app cercava «dicembre.txt», e non c'era).
_IN_MEZZO = frozenset("di del dello della dei degli delle da per con of for von für pour de du des do dos das para".split())
# «I prezzi di listino.xlsx», «prendi i dati da ordine.csv», «riempilo con dicembre.txt»: qui il nome comincia dopo, come prima.
_NON_NEL_NOME = re.compile(r"(?i)(?:contenut[oi]|copi[ae]|rig(?:a|he)|colonn[ae]|casell[ae]|cell[ae]|prezz[oi]|valor[ei]|dat[aeio]|numer[oi]|nom[ei]|parol[ae]|pagin[ae]|titol[oi]|inizio|fine|fondo|cima|interno|dentro|fuori|prima|dopo|invece|posto|accanto|vicino|sotto|sopra|"
                           r"version[ei]|error[ei]|modific\w+|somm[ae]|total[ei]|medi[ae]|import[oi]|voc[ei]|tabell[ae]|fogli[oa]?|capitol[oi]|paragraf[oi]|punt[oi]|part[ei]|resto|sintesi|analisi|ultim[aeio]|prim[eio]|contents?|cop(?:y|ies)|rows?|columns?|cells?|prices?|values?|"
                           r"data|numbers?|names?|words?|pages?|titles?|top|bottom|end|start|inside|out|instead|version|errors?|sums?|totals?|average|items?|lines?|"
                           r"(?:prend|riemp|confront|part|us|import|compil|aggiorn|complet|riport|estra|scriv|sostitu|incroci|contin|inizi|cominci|take|copy|start|fill|compare)\w*|\w{2,}(?:ando|endo)|(?:pres|mess|scritt|lett|fatt|dett|vist|passat|estratt|copiat|riportat|indicat|elencat|salvat|trovat)[oaie])")


def _comincia_prima(parole: list[str]) -> bool:
    """«… giro di» davanti a «dicembre.txt»: forse si chiama «giro di dicembre.txt»."""
    if len(parole) < 2 or parole[-1].lower() not in _IN_MEZZO:
        return False
    prima = parole[-2].strip("'’")
    if re.fullmatch(r"(?i)list[aeo]?|letter[ae]", prima):   # «lista» comincia come «lis», e «lettera di natale.docx» si chiama proprio cosi'
        return True
    return len(prima) > 2 and "." not in prima and prima.lower() not in _DAVANTI and not _VERBO.match(prima) and not _NON_NEL_NOME.fullmatch(prima)


def nomi(testo) -> list[tuple[str, bool, int, int]]:
    """I file nominati, nell'ordine: (nome, e' sicuro?, dove comincia, dove finisce)."""
    testo, fuori = str(testo or "")[:6000], []
    for m in _FRA_VIRGOLETTE.finditer(testo):
        if m[1].strip().rsplit(".", 1)[-1].lower() in _TIPI and "." in m[1].strip()[1:]:
            fuori.append((m[1].strip(), True, m.start(), m.end()))
    for m in _PEZZO.finditer(testo):
        pezzo = m[0].strip(".:!?'’*_…")
        if pezzo.rsplit(".", 1)[-1].lower() not in _TIPI or "." not in pezzo[1:] or "://" in pezzo or "@" in pezzo or re.match(r"(?i)www\.", pezzo) or any(a <= m.start() < b for _n, _s, a, b in fuori):
            continue
        inizio = m.start() + m[0].index(pezzo)
        pezzo, fine, sicuro = _ATTACCATO.sub("", pezzo), inizio + len(pezzo), True
        prima = re.split(r"[«»\"“”„*?<>|,;:()`\n]|[.!?]\s", testo[max(0, inizio - 120):inizio])[-1]
        parole = prima.split()
        if parole and len(parole) < 6 and testo[inizio - len(prima) - 1:inizio - len(prima)] == "(" and testo[fine:fine + 1] == ")" and not re.search(r"[\\/]", pezzo) and not any(w.lower().strip("'’") in _DAVANTI for w in parole):
            pezzo, parole = f"{' '.join(parole)} {pezzo}", []   # «l'elenco dei bambini (elenco gita.xlsx)»: fra parentesi c'e' il nome, tutto
        while parole and not re.search(r"[\\/]", pezzo) and re.match(r"[A-ZÀ-Þ0-9]", parole[-1]) and parole[-1].lower() not in _DAVANTI and (len(parole) > 1 or not prima[:1].strip()):
            pezzo = f"{parole.pop()} {pezzo}"
        if parole and (parole[-1].lower().strip("'’") not in _DAVANTI or parole[-1].lower() == "lettera") and not re.search(r"['’]$", parole[-1]) and not re.search(r"[\\/]", pezzo) and not _VERBO.match(parole[-1]):
            sicuro = False
        elif not re.search(r"[\\/]", pezzo) and _comincia_prima(parole):
            sicuro = False
        fuori.append((pezzo, sicuro, inizio, fine))
    return sorted(fuori, key=lambda x: x[2])


# «In giro di dicembre.txt c'e' quello che ha venduto; in soldi.xlsx ci sono i soldi. Stanno tutti e due nei Documenti, cartella Macchinette.» (26/12/2026)
_TUTTI_E_DUE = r"(?:tutt[ie]|tutti e (?:due|tre|quattro)|entrambi|(?:i|questi|quei) (?:due |tre )?(?:file|fogli|documenti)|both(?: (?:files|of them))?|(?:the |these )?(?:two |three )?files|beide|(?:die )?(?:beiden )?dateien|(?:tous )?les (?:deux|trois)|(?:les )?fichiers|(?:los|ambos|los dos)(?: archivos)?|(?:os|ambos|os dois)(?: arquivos| ficheiros)?)"
_STANNO = re.compile(rf"^\W{{0,4}}(?:(?:e|ed|and|und|et|y) )?(?:{_TUTTI_E_DUE} )?(?:(?:stanno|sono|si trovano|li trovi|li trova|li ho (?:messi|salvati|lasciati)|li tengo|they are|they['’]re|are|you['’]ll find them|you can find them|they live|sie (?:sind|liegen|stehen)|sind|liegen|(?:ils|elles) (?:sont|se trouvent)|sont|se trouvent|"
                     rf"est[áa]n|se encuentran|est[ãa]o|ficam|se encontram)\b|(?<=\w )(?=(?:nei|nel|nella|sul|sulla|in|on|auf|im|dans|sur|en|nos?|na)\b))", re.I)
_STA = re.compile(r"^\W{0,4}(?:(?:e|ed|and|und|et|y) )?(?:(?:il|questo|the|this|das|die|le|el|o) (?:file|foglio|documento|document|datei|fichier|archivo|ficheiro) )?(?:sta|[èe]['’]?|si trova|lo trovi|lo trova|l['’]ho (?:messo|salvato|lasciato)|lo tengo|it['’]?s|it is|is|you['’]ll find it|you can find it|(?:er|sie|es) (?:ist|liegt|steht)|liegt|il est|se trouve|est[áa]|"
                  r"se encuentra|fica)(?= )", re.I)


_UN_FILE = re.compile(rf"[^\s«»\"“”„*?<>|,;()`\\/]{{1,80}}\.(?:{'|'.join(_TIPI)})\b", re.I)


def _nella_frase_dopo(chiesto: str, fine: int) -> str:
    """Il posto dei file appena nominati, detto dopo: «Stanno tutti e due nei Documenti», «Sta sul desktop». "" = quella frase parla d'altro («Le bolle stanno nei Download»)."""
    dopo = chiesto[fine:fine + 900]
    tagli = [m.end() for m in re.finditer(r"[.!?;](?=\s|$)|[\n(]", dopo)][:6]   # la frase del nome l'ha gia' guardata _dove_sta
    detti = [(m.start(), m[0].lower()) for m in _UN_FILE.finditer(chiesto[:fine + 900])] if tagli else []
    for da, a in zip(tagli, [*tagli[1:], len(dopo)]):
        pezzo = dopo[da:a]
        if not re.search(r"\w", pezzo) or not (_STANNO if len({n for dove, n in detti if dove < fine + da}) > 1 else _STA).match(pezzo):
            continue
        trovate = {n for n, come in lavoro_pc._CARTELLE if re.search(rf"\b(?:{come})\b", pezzo, re.I)}
        dove = trovate.pop() if len(trovate) == 1 and not re.search(r"(?i)\b(?:non|not|nicht|pas|n[ãa]o)\b", pezzo) else ""
        return "" if dove == lavoro_pc.cartella_chiesta(pezzo) else dove   # «Sono di fretta, mettili sul desktop»
    return ""


_CHE_STA = re.compile(r"(?i)[»\"”]?\s{0,3},?\s{0,3}(?:che|which|that|der|die|das|qui|que)\s{1,3}(?:sta|si trova|[èe]['’]?|ho (?:messo|salvato)|is|liegt|ist|est|se trouve|est[áa]|fica)\s")


def _dove_sta(chiesto: str, inizio: int, fine: int) -> str:
    """«Nei Download c'e' un file, welcome.txt: salvami la traduzione sul desktop»: sta in Download. "" = non l'ha detto."""
    dopo = re.sub(r"^[»\"”]?\s*,\s*(?=(?:che|quell[oaie]|which|that|der|die|das|qui|que|sta|si trova|nei|nel|nella|sul|on|in)\b)", " ", chiesto[fine:])   # «lettera affitto.txt, che sta nei Documenti, …»
    vicino = re.split(r"[.!?;\n]\s|:\s", chiesto[:inizio])[-1] + " · " + re.split(r"[.!?;:,\n]|\s(?:e|ed|and|und|et|y|poi|then)\s", dopo)[0]
    trovate = {n for n, come in lavoro_pc._CARTELLE if re.search(rf"\b(?:{come})\b", vicino, re.I)}
    if not trovate:
        return _nella_frase_dopo(chiesto, fine)
    if len(trovate) != 1:
        return ""
    dove = trovate.pop()
    if _CHE_STA.match(chiesto[fine:]):   # «Fammi il riepilogo di dicembre.txt, che sta nei Documenti»: li' c'e' gia', non e' dove metterlo
        return dove
    come = dict(lavoro_pc._CARTELLE)[dove]
    return "" if dove == lavoro_pc.cartella_chiesta(chiesto) and len(re.findall(rf"\b(?:{come})\b", chiesto, re.I)) < 2 else dove


def quale(chiesto) -> dict | None:
    """{"file": com'e' da scrivere nella chiamata, "nome", "cambia": serve un testo nuovo, "nuovo": il file da scrivere ("" = lo vuole nella risposta)}. None = non e' questo, o non e' chiaro."""
    if not isinstance(chiesto, str) or not (cambia := bool(_CAMBIA.search(chiesto[:3000]))) and not _DICE.search(chiesto[:3000]):
        return None
    if _NON_IL_FILE.search(chiesto[:3000]) or lavoro_pc._INDIRIZZO.search(chiesto[:3000]):   # «leggi robots.txt di verdolini.it» sta sul sito
        return None
    detti, chiamalo = nomi(chiesto), lavoro_pc.salva_come(chiesto)
    meta = next((x[0] for x in detti if (len(detti) > 1 and _COL_NOME.search(chiesto[max(0, x[2] - 40):x[2]])) or _E_LA_META.search(chiesto[max(0, x[2] - 140):x[2]])), "")   # «…and save it as brief.txt»
    meta = meta or next((b[0] for a, b in zip(detti, detti[1:]) if a[0].lower() != b[0].lower() and b[2] - a[3] <= 60 and _DA_UNO_ALL_ALTRO.fullmatch(chiesto[a[3]:b[2]])), "")
    chiamalo = chiamalo or meta
    detti = [x for x in detti if x[0].lower() not in (chiamalo.lower(), meta.lower())]
    if len({x[0].lower() for x in detti}) != 1:
        return None
    nome, sicuro, inizio, fine = detti[0]
    if any(m.start() < inizio and fine < m.end() and m[1].strip() != nome for m in re.finditer(r"[«\"“„]([^«»\"“”„\n]{1,600})[»\"”“]", chiesto[:6000])):
        return None   # sta dentro la frase da tradurre
    dove = "" if re.search(r"[\\/]", nome) else _dove_sta(chiesto, inizio, fine)
    solo = re.split(r"[\\/]", nome)[-1]
    file = f"{dove}/{'' if sicuro else '*'}{nome}" if dove else nome if sicuro else f"*{nome}"
    return {"file": file, "nome": solo, "cambia": cambia, "sopra": cambia and bool(lavoro_pc._SOSTITUISCI.search(chiesto)), "nuovo": _nuovo(chiesto, solo, chiamalo) if cambia else ""}


def _nuovo(chiesto: str, nome: str, chiamalo: str) -> str:
    dove = lavoro_pc.cartella_chiesta(chiesto)
    if not (dove or chiamalo or _SALVA.search(chiesto)) or lavoro_pc._SOSTITUISCI.search(chiesto):
        return ""
    if re.search(r"[\\/]", chiamalo):
        return chiamalo
    radice, tipo = nome.rsplit(".", 1)
    tipo = tipo.lower() if tipo.lower() in _DI_TESTO else "txt"
    come = chiamalo or f"{radice} (nuovo)"
    return f"{dove or 'Desktop'}/{come}" + ("" if re.search(r"\.[A-Za-z0-9]{1,5}$", come) else f".{tipo}")


# ------------------------------------------------------------------ rifarlo dentro allo stesso documento (stesso_aspetto.py)

_RIASSUME = re.compile(r"\b(?:riassum|riassunt|sintetizz|sintesi|summar|r[ée]sum|zusammenfass|resum)\w{0,10}", re.I)
_TRADURRE = re.compile(r"\b(?:tradu|translat|[üu]e?bersetz|tradui)\w{0,12}", re.I)
_CORREGGERE = re.compile(r"\b(?:corre(?:gg|tt)|proofread|corrig|korrigier|corrij|fix\b)\w{0,10}", re.I)
_CON_ASPETTO = ("docx", "docm", "pptx", "xlsx", "xlsm", "odt", "odp", "ods")
_CHE_COSA_DIRE = re.compile(r"(?:^|\n)[^\n]{1,200}\n[^\n]*\S", re.S)


def rifatto(chiesto, q: dict | None = None) -> dict | None:
    """La chiamata sola che rifa' le parole dentro allo stesso documento: {"azione", "file", "testo"}. None = e' un riassunto, o il testo nuovo lo vuole nella risposta."""
    q = q or quale(chiesto)
    if not q or not q["cambia"] or _RIASSUME.search(chiesto):
        return None
    tipo = q["nome"].rsplit(".", 1)[-1].lower()
    if tipo not in _CON_ASPETTO and not ((q["nuovo"] or q["sopra"]) and tipo in ("txt", "md", "srt", "pdf", "doc", "rtf")):
        return None
    if _TRADURRE.search(chiesto):
        detta = stesso_aspetto.lingua(chiesto)[0]
        return {"azione": "traduci", "file": [q["file"]], "testo": f"in {detta}" if detta else "in …"}
    if _CORREGGERE.search(chiesto):
        return {"azione": "correggi", "file": [q["file"]]}
    return {"azione": "riscrivi", "file": [q["file"]], "testo": "…"}


def _chiama_rifatto(r: dict) -> str:
    return "pc_file_cambia con " + json.dumps(r, ensure_ascii=False) + (
        " («testo» = come lo vuole l'utente, in poche parole)" if r.get("testo") == "…" else "") + ". Le parole nuove le mette l'app dentro al documento, che resta d'aspetto com'era; fa un file nuovo dove l'ha chiesto l'utente (se no accanto), e ti dice come si chiama"


def come_rifarlo(azione: str, a: dict, chiesto) -> str:
    """Quello che vuole, con poche parole. Un «testo» lungo o di piu' righe e' la traduzione fatta dall'AI: quella la rifa' l'app, sul documento vero."""
    detto = " ".join(str(a.get(k) or "") for k in ("lingua", "testo")).strip()
    detto = "" if len(detto) > 300 or _CHE_COSA_DIRE.search(detto) or detto in ("…", "...") else detto
    chiesto = str(chiesto or "")
    if azione == "traduci":
        lingua = stesso_aspetto.lingua(detto)[0] or stesso_aspetto.lingua(chiesto)[0]
        return f"traduci in {lingua}. {detto if len(detto.split()) > 4 else ''}".strip() if lingua else "traduci"
    if azione == "correggi":
        return f"correggi gli errori. {detto}".strip()
    return detto or chiesto[:300]


def posto_del_rifatto(a: dict, nome: str, dove: str, chiesto, proposto: str) -> dict:
    """Dove va il documento nuovo: dove l'ha detto l'utente, se no accanto all'originale. Al posto dell'originale solo se l'ha detto lui."""
    q, tipo = quale(chiesto) or {}, "." + proposto.rsplit(".", 1)[-1]
    if lavoro_pc._SOSTITUISCI.search(str(chiesto or "")) and (not q or q["sopra"]) and nome.lower().endswith(tipo):
        return {"file": [dove], "sostituisci": True}
    li, suoi = str(a.get("in") or "").strip().strip("\"'«»").rstrip("/\\"), a.get("nomi") or ""
    suo = str(suoi if isinstance(suoi, str) else suoi[0]).strip()
    if re.search(r"\.[A-Za-z]\w{1,4}$", li):
        *prima, ultimo = re.split(r"[\\/](?=[^\\/]*$)", li)
        li, suo = prima[0] if prima else "", suo or ultimo
    if q.get("nuovo"):
        *prima, ultimo = re.split(r"[\\/](?=[^\\/]*$)", q["nuovo"])
        if not re.search(r" \(nuovo\)\.\w+$", ultimo):
            suo = ultimo if lavoro_pc.salva_come(chiesto) or not suo else suo
        li = li or (prima[0] if prima else "")
    li = li or lavoro_pc.cartella_chiesta(chiesto) or (re.split(r"[\\/](?=[^\\/]*$)", dove)[0] if re.search(r"[\\/]", dove) else "")
    suo = re.sub(r"(?i)\.(?:docx?|docm|pdf|txt|md|rtf|odt|pptx?|xlsx?|xlsm|odp|ods)$", "", suo)
    finale = suo + tipo if suo and suo.lower() + tipo.lower() != nome.lower() else proposto
    return {"file": [f"{li}/{finale}" if li else finale]}


# ------------------------------------------------------------------ a che punto e'

def _passi(stato: dict) -> list:
    return stato["quaderno"].passi if stato.get("quaderno") else []


def _aperto(stato: dict, q: dict) -> bool:
    """L'ha aperto adesso, o il suo testo era gia' nella chat (allegato, o letto prima)."""
    if "leggi" in (stato.get("fatto_ai_file") or ()) or any(ok and _LEGGONO.search(d) for d, ok, _x in _passi(stato)):
        return True
    messaggi = stato.get("messages") or []
    ultima = next((i for i in range(len(messaggi) - 1, -1, -1) if messaggi[i].get("role") == "user" and str(q["nome"]).lower() in str(messaggi[i].get("content") or "").lower()), len(messaggi))
    return any(m.get("role") in ("tool", "assistant") and str(q["nome"]).lower() in str(m.get("content") or "").lower() for m in messaggi[:ultima]) \
        or bool(stato.get("con_allegati"))


_CORREGGE = re.compile(r"\b(?:correg|corrett|corrig|cambi|fix|korrig)\w*", re.I)
_LO_RIFA = re.compile(r"\b(?:traduc|traduzion|tradurr|tradot|riassum|riassunt|sintetizz|riscriv|riscritt|semplific|translat|summar|rewrit|rephras|tradui|traduct|r[ée]sum|[uü]bersetz|zusammenfass)\w*", re.I)


def _corretto(stato: dict, chiesto) -> bool:
    """«Si chiama Russo e non Rossi, correggilo»: cambiate le parole li' dentro, il file nuovo e' quello."""
    return "cambia_testo" in (stato.get("fatto_ai_file") or ()) and bool(_CORREGGE.search(str(chiesto)[:3000])) and not _LO_RIFA.search(str(chiesto)[:3000])


def _scritto(stato: dict) -> bool:
    return bool({"scrivi", "foglio"} & set(stato.get("fatto_ai_file") or ())) or any(ok and _SCRIVONO.search(d) for d, ok, _x in _passi(stato))   # «correggilo in pallavolo.xlsx»: cambiata la casella, e' scritto li' (1/1/2027)


def sul_computer(stato: dict) -> bool:
    """I file di cui parla sono i suoi, sul computer. In un progetto di codice, o in una cartella scelta per la sessione, «README.md» e' quello di li', e si legge in un altro modo.
    Ogni sessione di Jack Code su un PC ha ANCHE un «progetto_codice» (rotte_chat._dove_lavora): conta il tipo del luogo, e senza tipo e' una cartella scelta (collegamento_pc.tipo_code).
    Guardando solo il progetto, nel Jack vero questo non scattava mai (25/12/2026)."""
    luogo = stato.get("luogo_pc")
    return luogo.get("tipo") == "sessione" if luogo else not stato.get("progetto_codice")


def segna(stato: dict, azione: str, riuscito: bool, dove: str = "") -> None:
    """Che cosa e' riuscito davvero coi suoi file: «leggi», «scrivi»… (il quaderno scrive la chiamata com'era, non com'e' stata corretta), e dove sta quello che ha letto."""
    if riuscito:
        stato.setdefault("fatto_ai_file", set()).add(azione)
        if dove:
            stato.setdefault("letti_dove", {})[re.split(r"[\\/]", dove)[-1].lower()] = dove


def dov_era(stato: dict, a: dict) -> None:
    """«scrivi» col solo nome di un file che ha appena letto: e' quello, dove stava. Il permesso di cambiarlo si chiede come sempre."""
    file = [str(x) for x in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]
    if len(file) == 1 and not a.get("cartella") and not re.search(r"[\\/]", file[0]) and (li := (stato.get("letti_dove") or {}).get(file[0].strip().lower())):
        a["file"] = [li]


def _leggilo(q: dict) -> str:
    return "pc_file_leggi con " + json.dumps({"azione": "leggi", "file": [q["file"]]}, ensure_ascii=False)


def _scrivilo(q: dict) -> str:
    if q["sopra"]:
        return "pc_file_cambia con azione «scrivi», «file» = il percorso che ti ha detto quando l'hai letto, «testo» = il testo nuovo, tutto, fatto da te, e «sostituisci»: true"
    return "pc_file_cambia con " + json.dumps({"azione": "scrivi", "file": [q["nuovo"]], "testo": "…"}, ensure_ascii=False) + " («testo» = il testo nuovo, tutto, fatto da te)"


def pronte(chiesto) -> str:
    """Le chiamate per questo lavoro, gia' scritte, da dare insieme alla richiesta. "" = non e' uno di questi."""
    if not (q := quale(chiesto)):
        return aggiunta(chiesto)
    if not q["cambia"]:
        return f"che cosa c'e' scritto lo dice {_leggilo(q)}."
    if r := rifatto(chiesto, q):
        return f"si fa con una chiamata: {_chiama_rifatto(r)}." + ("" if q["sopra"] else " L'originale resta dov'e'.")
    return f"si fa cosi': 1. {_leggilo(q)}; 2. " + (f"{_scrivilo(q)}." + ("" if q["sopra"] else " L'originale resta dov'e'.") if q["nuovo"] or q["sopra"] else "il testo nuovo lo fai tu.")


def aggiunta(chiesto) -> str:
    """«Nel file diario.txt aggiungi in fondo la riga «…»»: una chiamata sola. L'AI metteva la riga in «in_fondo», e Jack rispondeva che mancava il testo: quattro giri (24/12/2026)."""
    if not isinstance(chiesto, str) or not lavoro_pc.da_aggiungere(chiesto):
        return ""
    detti, verbo = nomi(chiesto), lavoro_pc._AGGIUNGE.search(chiesto)
    # «Sotto «Dicembre» aggiungi…»: quella non e' la riga. La riga viene dopo il verbo, e non dice dove.
    righe = [m[1].strip() for m in _FRA_VIRGOLETTE.finditer(chiesto) if verbo and m.start() > verbo.end() and not re.search(
        r"(?i)\b(?:sotto|dopo|prima|sopra|under|below|after|before|above|nach|unter|vor|über|après|sous|avant|después|debajo|antes|depois)\b[^.;:!?\n]{0,30}$", chiesto[verbo.end():m.start()])]
    righe = [r for r in righe if r not in {x[0] for x in detti}]
    if len({x[0].lower() for x in detti}) != 1 or len(righe) != 1 or detti[0][0].rsplit(".", 1)[-1].lower() not in _DI_TESTO:
        return ""
    nome, sicuro, inizio, fine = detti[0]
    dove = "" if re.search(r"[\\/]", nome) else _dove_sta(chiesto, inizio, fine)
    file = f"{dove}/{nome}" if dove else nome
    return "si fa con una chiamata: pc_file_cambia con " + json.dumps({"azione": "scrivi", "file": [file], "in_fondo": True, "testo": righe[0]}, ensure_ascii=False) + ". Il resto del file non si tocca." if sicuro else ""


_DI_PARTENZA = re.compile(r"(?i)\b(?:da|dal|dallo|dalla|dai|dagli|dalle|di|del|dei|della|delle|from|von|vom|aus|desde|de|du|des|do|dos|das)\s+(?:(?:la|il|lo|the|my|mi[oa]|tu[oa]|cartella|folder|ordner|carpeta|dossier|pasta)\s+)*$")


_ARTICOLI = r"(?:(?:la|il|lo|i|le|gli|the|my|mi[oa]|mie[i]?|tu[oa]|tuoi|tue|mis?|mes|mon|meus?|minhas?|meine[mnr]?|den|dem|die|das|der|les|los|las|cartella|folder|ordner|carpeta|dossier|pasta)\s+)*[«\"“']?$"
_DI_ARRIVO = re.compile(r"(?i)\b(?:in|nel|nei|nello|nella|nelle|negli|dentro|su|sul|sullo|sulla|sui|sugli|sulle|al|allo|alla|ai|agli|alle|verso|to|into|onto|on|nach|auf|ins?|im|dans|sur|en|em|para|no|na|nos|nas)\s+" + _ARTICOLI)
_GIA_LI = re.compile(r"(?i)\b(?:ho|hai|abbiamo|sta|stanno|sono|[eè]|c['’][eè]|trov\w+|are|is|have|liegt|liegen|est|sont|est[áa]n?|est[ãa]o)\s+(?:gi[àa]\s+|salvat\w+\s+|mess\w+\s+)?(?:in|nel|nei|nella|nelle|su|sul|sulla|sui|on|auf|im|dans|sur|en|"
                     r"em|no|na|nos|nas)\s+" + _ARTICOLI)
_FUORI_DAL_PC = re.compile(r"(?i)\b(?:sul|sulla|su|nel|nella|in|al|alla|to|on|onto|into|auf|sur|en|para|no|na)\s+(?:(?:la|il|the|my|mi[oa]|una?|an?|una|mein\w*|den|die|mon|ma|le|el|o|a)\s+)*(?:chiavett|penn(?:a|ett)|pen ?drive|usb|hard ?dis[ck]|dis[ck]o\b|"
                           r"disk\b|drive\b|nas\b|scheda (?:sd|di memoria)|telefon|cellular|phone|usb-?stick|cl[ée] usb|[a-z]:)")


def _dove_vanno(a: dict, chiesto) -> None:
    """«sposta» con la cartella d'arrivo in «cartella», e niente in «in»: il 25/12/2026 un'AI l'ha rifatto uguale dodici volte. Dove vanno l'ha detto l'utente («mettilo nei Documenti»);
    e coi file scritti col loro percorso («Download/m-035.pdf») «cartella» puo' essere solo l'arrivo."""
    file, sua = a.get("file"), str(a.get("cartella") or "").strip()
    file = [str(f) for f in ([file] if isinstance(file, str) else file or [])]
    if lavoro_pc._ALTRA_CARTELLA.search(chiesto or "") or _FUORI_DAL_PC.search(chiesto or ""):   # «nella cartella Mare», «sulla chiavetta»: quale, lo dice l'AI
        dette = set()
    else:   # «copia i documenti …»: quelli sono i file, non la cartella «Documenti» dove metterli
        prima = [(n, chiesto[max(0, m.start() - 60):m.start()]) for n, come in lavoro_pc._CARTELLE for m in re.finditer(rf"(?i)(?<!\w)(?:{come})(?!\w)", str(chiesto or "")[:3000])]
        dette = {n for n, x in prima if _DI_ARRIVO.search(x) and not _DI_PARTENZA.search(x) and not _GIA_LI.search(x)}
    sua_e = next((n for n, come in lavoro_pc._CARTELLE if re.fullmatch(come, sua, re.I)), sua)
    altre = dette - {sua_e}
    if len(altre) == 1:
        a["in"] = altre.pop()
    elif sua and (lavoro_pc.cartella_chiesta(chiesto) == sua_e or file and all(re.search(r"[\\/]", f) for f in file)):
        a["in"] = a.pop("cartella")


_CESTINO = re.compile(r"(?i)^(?:il |lo |la |the |el |le )?(?:cestino|recycle bin|recycle|trash|bin|papierkorb|corbeille|papelera(?: de reciclaje)?|lixeira|reciclagem)$")


def _il_cestino(nome) -> bool:
    return bool(_CESTINO.match(str(nome or "").strip().strip("\"'«»/\\").strip()))


_UNA_CARTELLA_BIN = re.compile(r"(?i)\b(?:cartella|sottocartella|directory|folder|ordner|carpeta|dossier|pasta)\s+(?:(?:chiamata|di nome|called|named)\s+)?[«\"“']?bin\b|(?<!recycle )(?<!garbage )(?<!rubbish )\bbin (?:folder|directory)\b|[\\/]bin\b")


_DI_TUTTI = re.compile(r"(?i)(?:[a-z]:)?[\\/]*(?:users[\\/][^\\/]+[\\/]*)?(?:desktop|scrivania|escritorio|bureau|schreibtisch|download|downloads|scaricati|t[ée]l[ée]chargements|descargas|documenti|documents|"
                       r"documentos|dokumente|immagini|pictures|images|im[áa]genes|bilder|musica|music|video|videos|~|home)?[\\/]*")


def _nome_di_file(t) -> bool:
    ultimo = re.split(r"[\\/]", str(t or "").strip().rstrip("/\\"))[-1]
    return "." in ultimo[1:] and ultimo.rsplit(".", 1)[-1].lower() in (*_TIPI, "docm", "xlsm", "pptm")


def si_legge(t) -> bool:
    """Un file di cui si sanno tirare fuori le parole, dal nome."""
    return _nome_di_file(t)


def tentativi(a: dict, detto: dict) -> list[dict]:
    """Come si prova a leggere: prima come l'ha detto, poi le altre strade. «Leggi la cartella Moduli»: tutti i documenti insieme; se sono troppi, o sono foto, l'elenco di quelli che ci sono."""
    if a.get("azione") != "leggi" or not a.get("cartella") or detto.get("file"):
        return [a]
    senza = {k: v for k, v in a.items() if k != "file"}
    return [a, *([senza] if a.get("file") and not a.get("cerca") else []), {**{k: v for k, v in senza.items() if k != "cerca"}, "azione": "elenca"}]


_TROVATO = re.compile(r"Trovati 1 con «[^»]*» in [^\n]*:\n- (.+?) — ")


def trovato_uno(testo: str, detto: dict) -> str:
    """Voleva leggerlo, sapeva solo qualche parola del nome, e quello che c'e' e' uno solo: si legge subito."""
    m = _TROVATO.match(testo) if str(detto.get("azione") or "").strip().lower().startswith(("legg", "read", "apri")) else None
    return m[1] if m and _nome_di_file(m[1]) and "SCRITTO DENTRO" not in testo else ""


def di_tutti(cartella) -> bool:
    """Il Desktop, i Documenti, i Download: li' dentro c'e' di tutto."""
    return bool(_DI_TUTTI.fullmatch(str(cartella or "").strip()[:300]))


def tutti_insieme(testo: str) -> str:
    """Sotto l'elenco di una cartella con pochi documenti, la chiamata che li legge tutti: uno per volta erano nove domande, e a meta' si fermava (25/12/2026)."""
    dove, nomi_ = re.match(r"\A([^\n]{1,400}?) \([^\n]{0,200}\): ", testo), re.findall(r"(?m)^- ([^\n]+?) — ", testo)
    quanti = sum(1 for n in nomi_ if _nome_di_file(n))
    if not dove or _DI_TUTTI.fullmatch(dove[1]) or not 2 <= quanti <= 12:
        return ""
    return f"\nPer leggerli tutti in una volta: pc_file_leggi " + json.dumps({"azione": "leggi", "cartella": dove[1]}, ensure_ascii=False)


def al_posto_giusto(a: dict, chiesto) -> dict:
    """«leggi» col nome del file in «cerca», o senza: e' quello che ha nominato l'utente. «scrivi» con la riga da aggiungere in «in_fondo»: quello e' il testo."""
    a, azione = dict(a), str(a.get("azione") or "").strip().lower()
    if azione in ("sposta", "copia") and _UNA_CARTELLA_BIN.search(str(chiesto or "")):   # «nella cartella bin sul desktop»: quella e' una cartella, e i file finivano buttati (25/12/2026)
        if _il_cestino(a.get("in")) and str(a.get("cartella") or "").strip():
            a["in"] = f"{str(a['cartella']).rstrip('/' + chr(92))}/{str(a['in']).strip()}"
    elif azione in ("sposta", "copia"):   # il Cestino non e' una cartella come le altre: ci si butta e ci si riprende
        quali = [str(x) for x in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]
        if _il_cestino(a.get("in")):
            return {**{k: v for k, v in a.items() if k != "in"}, "azione": "cestina"}
        if _il_cestino(a.get("cartella")) or quali and all(_il_cestino(re.split(r"[\\/]", x)[0]) and re.search(r"[\\/]", x) for x in quali):
            return {**{k: v for k, v in a.items() if k != "cartella"}, "azione": "ripristina", "file": [re.split(r"[\\/]", x)[-1] for x in quali]}
    if azione in ("leggi", "elenca", "cerca") and not a.get("file") and _nome_di_file(a.get("cartella")):   # «cartella»: «Documenti/ordine dicembre.xlsx» (25/12/2026: diceva «non c'e'»)
        a["file"], a["azione"] = [str(a.pop("cartella")).strip().rstrip("/\\")], "leggi"
        return a
    if azione == "leggi" and not a.get("file"):
        cerca, detti = str(a.get("cerca") or "").strip(), list(dict.fromkeys(x[0] if x[1] else f"*{x[0]}" for x in nomi(chiesto)))
        if cerca.rsplit(".", 1)[-1].lower() in _TIPI and "." in cerca[1:]:
            a["file"] = [a.pop("cerca")]
        elif len(detti) == 1:
            a["file"] = detti
        elif cerca:   # parole al posto del nome: prima si cerca
            a["azione"] = "cerca"
        elif a.get("cartella") and _DI_TUTTI.fullmatch(str(a["cartella"]).strip()[:300]):   # i Documenti, il Desktop: prima si vede quali file sono. Di una cartella sua si leggono tutti i documenti
            a["azione"] = "elenca"
    if azione == "scrivi" and not str(a.get("testo") or "").strip():
        for k in ("in_fondo", "sostituisci"):
            if isinstance(a.get(k), str) and str(a[k]).strip().lower() not in ("si", "sì", "si'", "true", "vero", "yes", "1", "no", "false", "falso", "0", ""):
                a["testo"], a[k] = a[k], True
                break
    if azione in ("sposta", "copia") and not str(a.get("in") or "").strip() and not str(a.get("per") or "").strip():
        _dove_vanno(a, chiesto)
    elif azione in ("estrai", "comprimi", "converti", "unisci") and not str(a.get("in") or "").strip():
        _arrivo(a)
    return a


_UN_POSTO = re.compile(r"(?i)^(?:desktop|scrivania|downloads?|scaricati|documenti|documents|immagini|pictures|musica|music|videos?|[a-z]:|~)?[\\/]")


def _arrivo(a: dict) -> None:
    """«estrai» con «file»: «Download/foto-nonna.zip» e «cartella»: «Desktop/Nonna»: lo zip dice gia' dove sta, quella cartella e' dove aprirlo (25/12/2026: finiva nei Download)."""
    liscio = lambda t: re.sub(r"[\\/]+", "/", str(t)).strip("/").strip().lower()  # noqa: E731
    sua, file = liscio(a.get("cartella") or ""), [str(f) for f in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]
    if sua and file and all(_UN_POSTO.match(f.strip()) and not liscio(f).startswith(sua + "/") and liscio(f) != sua for f in file):
        a["in"] = a.pop("cartella")


def prima_questo(stato: dict, azione: str, chiesto) -> str:
    """Spostare, comprimere o rinominare il file da tradurre non serve: l'originale resta dov'e'. "" = si puo' fare (il testo nuovo c'e' gia', o l'ha chiesto)."""
    if azione not in ("sposta", "copia", "comprimi", "estrai", "converti", "stampa") or not sul_computer(stato) or not (q := quale(chiesto)) or not q["cambia"] or _scritto(stato):
        return ""
    if stato.get("prima_questo", 0) >= 3 or lavoro_pc._SPOSTA.search(chiesto) or lavoro_pc._ZIP.search(chiesto) or lavoro_pc.da_stampare(chiesto) or re.search(r"\brinomin|\brenam|\bcopi[ao]\b|\bcopy\b|\bcartell|\bfolder|\bcancell|\belimin|\bdelete", chiesto, re.I):
        return ""
    stato["prima_questo"] = stato.get("prima_questo", 0) + 1
    if r := rifatto(chiesto, q):
        return f"NON FATTO: l'utente vuole il testo nuovo di «{q['nome']}», e l'originale resta dov'e'. Adesso: {_chiama_rifatto(r)}."
    return f"NON FATTO: l'utente vuole il testo nuovo di «{q['nome']}», e l'originale resta dov'e'. " + (f"Adesso leggilo: {_leggilo(q)}." if not _aperto(stato, q) else f"Adesso scrivi quello nuovo: {_scrivilo(q)}." if q["nuovo"] or q["sopra"] else "L'hai gia' letto: rispondi col testo nuovo.")


# ------------------------------------------------------------------ quando sta per rispondere

def manca(stato: dict, risposta: str, chiesto) -> str:
    """Risponde su un file che non ha mai aperto, o dice salvato un testo che non ha scritto."""
    q = quale(chiesto) if sul_computer(stato) else None
    if not q or _NON_C_E.search(risposta):
        return ""
    if (r := rifatto(chiesto, q)) and not _scritto(stato) and not _corretto(stato, chiesto):
        return f"L'utente vuole «{q['nome']}» con le parole nuove, in un file, e quel file non c'e' ancora. Adesso: {_chiama_rifatto(r)}."
    if not _aperto(stato, q):
        return (f"«{q['nome']}» non l'hai mai aperto: che cosa c'e' scritto non lo sai, e non si inventa. Aprilo adesso: {_leggilo(q)}."
                + (f" Poi {_scrivilo(q)}." if q["nuovo"] or q["sopra"] else ""))
    if (q["nuovo"] or q["sopra"]) and not _scritto(stato) and not (q["sopra"] and _corretto(stato, chiesto)):
        return f"L'utente il testo nuovo lo vuole in un file, e quel file non c'e' ancora. Adesso: {_scrivilo(q)}."
    return ""


_NATO = re.compile(r"\b(?:cre|salv|scri|mess|gener|rinomin|convert|stamp|trasform|spost|copi|esport|scaric|sav|wr[io]t|mov|renam|export|download)\w{0,10}\b", re.I)


# «I file si chiamano Cognome Nome.pdf»: dice com'e' fatto il nome, non che ce n'e' uno cosi' (1/1/2027: sotto a sette PDF giusti c'era scritto «Cognome Nome.pdf non l'ho creato»)
_AL_POSTO_DI = re.compile(r"(?i)(?:cognom[ei]|nom[ei]|nominativo|data|anno|mese|giorno|numero|num|nr?|titolo|tipo|cliente|azienda|ditta|fornitore|oggetto|importo|codice|classe|a{2,4}|m{2}|g{2}|x{2,4}|y{2,4}|d{2}|surname|name|first|last|lastname|firstname|date|year|month|number|title|client|customer|"
                          r"nachname|vorname|datum|jahr|monat|nummer|kunde|prenom|prénom|annee|année|mois|numéro|apellidos?|nombre|fecha|ano|año|mes|número|sobrenome|data)")
_SI_CHIAMANO = re.compile(r"(?i)\b(?:si\schiam\w+|(?:per|a)\s(?:ogni|ciascun\w|ognun\w|testa)|ogni|ciascun\w|ognun\w|nominat[ie]|rinominat[ie]|col\snome|con\sil\snome|formato|schema|tipo|named|called|format|hei[sß]+en|nomm[ée]s|llaman|chamam)\b")


def _e_uno_schema(nome: str, frase: str) -> bool:
    parole = re.findall(r"[^\W\d_]+|\d+", nome.rsplit(".", 1)[0])
    return bool(parole) and all(_AL_POSTO_DI.fullmatch(p) for p in parole) and (bool(_SI_CHIAMANO.search(frase)) or len({p.lower() for p in parole} & {"cognome", "nome", "surname", "name", "lastname", "firstname"}) > 1)   # «Ho creato Codice cliente.xlsx» e' un file (ricontrollo del 1/1/2027)


def mai_nato(stato: dict, risposta: str, chiesto) -> str:
    """«L'ho creato sul desktop col nome benvenuto.txt»: un file che nessuno strumento ha mai nominato. "" = nessuno."""
    if not stato.get("file_provati"):   # ai file non ha messo mano
        return ""
    candidati = []
    for frase in re.split(r"(?<=[.!?])\s+|\n", str(risposta or "")[:20_000]):
        if _NATO.search(frase) and not re.search(r"(?i)\b(?:non|nessun\w*|senza|vuoi|posso|potrei|potresti|puoi|se|not|n't|can|could|would|if)\b", frase):
            candidati += [n for x in nomi(re.sub(r"[*`_]{1,3}(?=\S)|(?<=\S)[*`]{1,3}", " ", frase)) if not _e_uno_schema(n := re.split(r"[\\/]", x[0])[-1], frase)]
    if not candidati:
        return ""
    # Quello che dicono i file veri, e l'utente: il nome intero. Quello che ha scritto o letto in un programma anche senza il tipo: Word ci mette da solo «.docx».
    interi, altrove, di_chi = [str(chiesto or ""), *(str(t) for t in stato.get("letti_pc") or [])], [], {}
    for m in stato.get("messages") or []:
        for c in m.get("tool_calls") or []:
            f = c.get("function") or {}
            di_chi[c.get("id")] = str(f.get("name") or "")
            if not di_chi[c.get("id")].startswith("pc_file_"):
                altrove.append(str(f.get("arguments") or ""))
        if m.get("role") == "tool":
            (interi if di_chi.get(m.get("tool_call_id"), "").startswith("pc_file_") else altrove).append(str(per_intero.di(m.get("content")) or ""))
    altrove = "\n".join(altrove).lower()
    interi = "\n".join(interi).lower() + altrove
    c_e = lambda n: n in interi or n.split()[-1] in interi or len(n.rsplit(".", 1)[0]) > 2 and n.rsplit(".", 1)[0] in altrove  # noqa: E731
    return next((n for n in dict.fromkeys(candidati) if not c_e(n.lower())), "")
