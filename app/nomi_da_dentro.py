"""«Rinominali con cognome, nome e classe: li hanno scritti all'inizio del tema»: i nomi nuovi li compone il codice, con quello che c'e' scritto DENTRO a ogni documento (26/12/2026).

Provando Jack con un'AI vera: dieci temi, e l'AI ha messo il nome prima del cognome, ha dato lo stesso nome ai due temi della stessa ragazza, si e' incartata, e uno e' finito «Elenco temi». Adesso i nomi
nuovi l'AI non li scrive piu':
- forma():    dalla richiesta (e dall'esempio, se c'e') quali pezzi ci vanno, in che ordine e con che segni in mezzo: cognome, nome, classe, data, anno e mese, numero, importo, titolo, tipo di documento, e
              ogni altra cosa che nei documenti ha la sua etichetta (cliente, fornitore, esame, targa, comune…);
- campi():    quei pezzi, trovati in un documento: prima dalle etichette («Cognome e nome:», «Svolto da», «Fattura n.», «Periodo di paga:»), poi dalle prime righe;
- componi():  i nomi di tutta la cartella, e i doppioni con la regola dell'utente («a quello con la data piu' recente aggiungi bis»), decisa con le date dei documenti;
- pronta():   la chiamata gia' fatta, da mettere sotto l'elenco della cartella e sotto i documenti letti;
- sistema():  nella «rinomina» dell'AI i nomi giusti al posto dei suoi, o il rifiuto con la chiamata pronta.
Un file a cui manca un pezzo, o di cui non si sa qual e' il cognome, resta col suo nome, e si dice. Solo quando le regole non bastano si fa all'AI una domanda chiusa (domanda, risposte): due volte, e vale
solo una parola che sta in quel documento. Vengono prima l'esempio «X deve diventare Y» (nomi_da_esempio.py), i nomi da pulire (nomi_puliti.py) e i numeri in fila (numeri_in_ordine.py). Sta sul server."""
from __future__ import annotations

import asyncio
import collections
import datetime
import functools
import itertools
import fnmatch
import json
import re

from . import altro_sui_nomi, da_un_file, dentro_i_documenti, estranei, nomi_da_esempio, nomi_inventati, nomi_puliti, numeri_in_ordine
from .in_quale_cartella import _DOPO_IL_NOME, _NOMI, _TITOLI, e_questa
from .quale_riga import liscio
from .si_corregge import _N_MESE

_I = re.IGNORECASE
MASSIMO = 48         # documenti di una cartella
_TESTA = 8           # le prime righe, dove uno scrive chi e'

# ---- che nomi vuole: i pezzi, l'ordine, i segni

_ART = r"(?:(?:il|lo|la|i|gli|le|un|una|the|a|an|al|allo|alla|ai|der|die|das|den|dem|les|el|los|las|os|as|o|suo|sua|loro|their|its|his|her|prima|poi|anche|solo|soltanto|first|then|also|only|zuerst|d['’]abord)\s{1,3}|(?:l|all)['’]\s?)"
_DI = r"(?:d(?:el(?:l['’]\s?|l[aeo]\s{1,3}|\s{1,3})|ei\s{1,3}|egli\s{1,3}|i\s{1,3}|['’]\s?|es?\s{1,3}(?:la\s{1,3}|l['’]\s?)?|u\s{1,3}|er\s{1,3}|o\s{1,3}|a\s{1,3})|of\s{1,3}(?:the\s{1,3})?|von\s{1,3}|vom\s{1,3})"
_CAMPO = re.compile(
    r"(?<![^\W_])(?:(?P<tipo>(?:tip[oi]|tipologi[ae]|genere)\s{1,3}(?:d(?:i|el|ei)\s{1,3}|de\s{1,3})?(?:document[oi]|files?|carta)|document types?|types? of documents?|type de document|dokument(?:en)?typ|art des dokuments)|(?P<cognome>cognom[ei]|surnames?|(?:last|family)[ -]?names?|nachnamen?|familiennamen?|noms? de famille|apellidos?|sobrenomes?|apelidos?)|(?P<persona>nom[ei] complet[oi]|nominativ[oi]|full names?|vollständige[rn]? namen?|noms? complets?|nombres? completos?)|"
    r"(?P<nome>nom[ei](?: di battesimo| propri[oi])?|(?:first |given |fore)?names?|(?:vor)?namen?|(?:pré)?noms?|nombres?)|(?P<classe>class[ei]|klassen?|clases?|class(?:es)?|turmas?)|(?P<data>dat[ae]|giorn[oi]|dates?|datum|jours?|fechas?)|"
    r"(?P<anno>ann[oi]|years?|jahre?n?|ann[ée]es?|años?|anos?)|(?P<mese>mes[ei]|months?|monate?n?|mois|mes(?:es)?|m[eê]s)|(?P<numero>numer[oi]|numbers?|nummern?|num[ée]ros?|números?)|"
    r"(?P<importo>import[oi]|total[ei]|prezz[oi]|cifr[ae]|amounts?|totals?|prices?|betr[aä]ge?|summen?|montants?|importes?|precios?)|(?P<titolo>titol[oi]|titles?|titel|titres?|títulos?)|"
    r"(?P<voce>client[ei]|fornitor[ei]|pazient[ei]|intestatari[oa]?|inquilin[oaie]|conduttor[ei]|locator[ei]|dipendent[ei]|candidat[oaie]|alunn[oaie]|student[ei]|mittent[ei]|destinatari[oa]?|ditt[ae]|aziend[ae]|societ[àa]|compagni[ae]|banc(?:a|he)|esam[ei]|tip[oi](?=\s{1,3}d[i'’]|\s{0,3}(?:[,.;:!?)_-]|$)|\s{1,3}ed?\b)|oggett[oi]|argoment[oi]|"
    r"materi[ae]|autor[ei]|indirizz[oi]|comun[ei]|citt[àa]|luog(?:o|hi)|targ(?:a|he)|modell[oi]|marc(?:a|he)|codic[ei]|matricol[ae]|protocoll[oi]|pratic(?:a|he)|polizz[ae]|scadenz[ae]|progett[oi]|cantier[ei]|cors[oi]|negozi[oa]?|propriet[àa]ri[oa]?|assistit[oaie]|soci[oa]?|"
    r"customers?|clients?|suppliers?|vendors?|patients?|tenants?|employees?|students?|compan(?:y|ies)|types?|subjects?|authors?|address(?:es)?|cit(?:y|ies)|plates?|codes?|kunden?|lieferant(?:en)?|patienten?|mieter|firma|firmen|betreff|"
    r"fournisseurs?|locataires?|entreprises?|objets?|auteurs?|villes?|proveedor(?:es)?|pacientes?|inquilinos?|empresas?|asunto|autor(?:es)?|ciudad(?:es)?|fornecedor(?:es)?|clientes?))(?![^\W_])", _I)
_QUAL = re.compile(rf"\s{{1,3}}{_DI}(?!(?:chi|ognun\w|ciascun\w|tutt\w)\b)(?P<di>[^\W\d_][^\W\d_'’]{{2,23}})(?:\s{{1,3}}{_DI}(?P<di2>[^\W\d_]{{4,23}}))?", _I)
_FRA_VIRGOLETTE = re.compile(r"[«\"“„](?P<x>[^«»\"“”„\n]{1,40})[»\"”“]")
_LA_PAROLA = re.compile(r"(?:la|una|le|the|das|le|la)\s{1,3}(?:parol[ae]|scritt[ae]|dicitur[ae]|sigl[ae]|words?|wort|mot|palabra|palavra)\s{1,3}[«\"“]?(?P<x>[^\s«»\"“”,.;:]{2,30})[»\"”]?", _I)
_SEGNO = re.compile(r"\s{0,3},\s{0,3}(?:(?:e|ed|and|und|et|y|poi|infine|then|con|dann|puis|luego)\s{1,3}){0,3}|\s{1,3}(?:(?:e|ed|and|und|et|y|poi|dopo|infine|then|con|with|mit|avec|dann|puis|luego|depois|più|plus)\s{1,3}){1,3}|\s{1,3}seguit[oaie]\s{1,3}d(?:a(?:l(?:l[ao])?|i)?\s{1,3}|all['’])|\s{1,3}followed by\s{1,3}|"
                    r"(?P<s>\s{0,3}(?:[_+/&]|[-–—])\s{0,3})", _I)
_ALTRA = re.compile(r"(?P<x>[^\W\d_]{4,20})(?=\s{0,3}(?:[,.;:!?()\n_/+&–—-]|$)|\s{1,3}(?:e|ed|and|und|et|y|poi|per esempio|ad esempio|es\.|tipo|come|cos[iì]|for|like)\b)", _I)
_NON_E_UN_PEZZO = re.compile(r"(?i)(?:\w{2,20}(?:[aei]r?(?:l[aeio]|mi|ci|gli|ne|mel[aeio])|[aei]re|[ae]ndo\w{0,3}|ing)|basta|grazie|dopo|infine|quindi|allora|invece|tutto|tutti|tutte|altro|cos[iì]|sempre|subito|adesso|ora|magari|ecco|please|thanks|thank|danke|merci|gracias|obrigado|"
                             r"eccetera|stop|fine|via|salva|sposta|metti|manda|scrivi|apri|crea|lascia|dimmi|togli|stampa|also|then|move|save|send|cartella|cartelle|file|files|folder|nome|nomi|estensione)\Z")
# dopo la lista: se viene un aggettivo («con un nome piu' chiaro», «con la data giusta») non era una lista di pezzi
_FINE_LISTA = re.compile(r"\s{0,3}(?:$|[,.;:!?()\n«»\"“”\[\]=→–—-]|(?:per|tipo|come|cos[iì]|in|nel|nell['’]|nella|nei|dentro|che|scritt\w+|pres[aoie]|presi|trovat\w+|separat\w+|divis\w+|tutt\w+|ad|ecc|eccetera|es|al posto|for|from|that|which|like|such|as|inside|e\.g|using|separated|"
                         r"wie|zum|aus|comme|como|por|dans|legg\w+|quando|se|e|ed|o|oppure|and|or|und|et|y|con|senza|invece|ognun\w|a|le|li|lo|la|si|um|di (?:chi|ognun\w|ciascun\w|tutt\w))\b)", _I)
# aggiungere un pezzo al nome che c'e' gia' («metti la data davanti») e' un'altra cosa
_AL_NOME_DI_PRIMA = re.compile(r"\b(?:davanti|all['’]inizio|in testa|prima del nome|dopo il nome|in fondo|alla fine|in front|at the (?:start|beginning|end|front)|prefix|suffix|voran|vorne|devant|delante|na frente)\b", _I)
_PRIMA = re.compile(r"(?:^|[:(]|\b(?:con|col|coi|cogli|usando|mett\w{1,9}|scriv\w{1,9}|indic\w{1,8}|usa\w{0,3}|secondo|base|essere|esserci|avere|contenere|abbiano?|va|vanno|vuole|vogliono|voglio|vorrei|sia|siano|diventin?o?|come|cio[eè]['’]?|in|file|files|nom[ei]|"
                    r"d[ai][ei]?|dagli|chiam(?:\w{1,6}[ei]?l[aei]|i|ino|asse|assero|arsi|er[àa]|eranno)|(?:rinomin|ribattezz)\w{1,7}l[aei]|(?:ogni|ciascun[oa]?|each|every)\s{1,3}\w{3,20}|to|with|using|by|as|be|contain|include|use|put|them|mit|nach|zu|avec|par|en|por|com|para)\b)"
                    rf"[«\"“]?\s{{0,3}}{_ART}{{0,3}}\Z", _I)
_FORTE = re.compile(r"\b(?:cambia(?:re|mi)?\s{1,3}(?:il\s{1,3}|i\s{1,3})?nom[ei]\s{1,3}(?:a|ai|al|agli|alle|alla|ad|all['’])\s{0,3}(?=[^\s:]{3,20}[^.!?\n:]{0,40}:)|rinomin\w{1,9}|ribattezz\w{1,6}|renam(?:e|ing)\b|umbenenn\w{0,3}|benenn\w{0,3}|renomm\w{1,4}|renombr\w{1,6}|renome\w{1,4})", _I)
_DEBOLE = re.compile(r"\b(?:chiama(?:l[aei]|mel[aei]|rl[aei]|re)\b|chiama(?:mi)? (?:ogni|ciascun\w?|tutti i|i) (?:singol\w )?(?:file|document\w|pdf|word|scansion\w)\b|(?<!come )(?<!come si )(?:si|vi) chiam(?:i|ino|asse|assero|er[àa]|eranno)\b|chiamarsi\b|nom[ei] (?:d[ei]i |del |di (?:ogni|ciascun\w?) |a(?:i|l|d ogni) )(?:loro |singol\w )?(?:file|document\w)|come nome\b|nel nome\b|nei nomi\b|"
                     r"nom[ei] (?:nuov[oi] )?(?:dev\w{1,3}|dev['’]|dovr\w{1,5}|sar(?:à|anno)|sian?o?)\b|(?:a|ad) (?:ogni|ciascun\w?) (?:file|document\w)|l[aei] (?:vorrei|voglio) chiamat[aei]\b|(?:call|name) (?:them|each|every|the files?)\b|file ?names?\b|as (?:the )?names?\b)", _I)
_SEGUE = re.compile(r"\s{0,3}(?:mett\w{1,6}|ci (?:va|vanno|vuole|vogliono|voglio)|voglio|vorrei|usa\w{0,3}|prima|cos[iì]|use|put|first)\b", _I)
_ALTRE_COSE = re.compile(r"\b(?:rinomin\w{1,9}|chiama\w{2,4}|renam\w{1,4}|umbenenn\w{0,3}|renomm\w{1,4}|renombr\w{1,6}|renome\w{1,4}|nom[ei] d[ei]ll?[aeio]?)\s{1,3}(?:(?:le|la|il|lo|i|gli|un|una|ogni|tutt[ie]|quest[aei]|quell[ae]|the|all|each|die|der|das|les|las|los|as|os|sue|mie|due|tre)\s{1,3}){0,3}"
                         r"(?:colonn[ae]|fogl[io]{1,2}|sched[ae]|linguett[ae]|cell[ae]|(?:sotto)?cartell[ae]|contatt[oi]|chat|grupp[oi]|variabil[ei]|campi|livell[oi]|tavol[ieao]|canal[ei]|stampant[ei]|account|folders?|columns?|sheets?|tabs?|contacts?|groups?|layers?|ordner|spalten?|dossiers?|colonnes?|carpetas?|columnas?|pastas?|colunas?)\b", _I)
_SI_CHIAMANO_ALTRI = re.compile(r"\b(?:colonn[ae]|fogl[io]{1,2}|sched[ae]|linguett[ae]|(?:sotto)?cartell[ae]|grupp[oi]|campi|chat)\b(?:\s{1,3}\w{1,12}){0,3}?\s{1,3}(?:si|vi)\s{1,3}chiam|\bnom[ei]\s{1,3}(?:a|ai|al|agli|alle|alla)\s{1,3}(?:colonn|fogl|sched|linguett|(?:sotto)?cartell|grupp|camp|chat)", _I)   # «vorrei che le colonne si chiamassero anno, mese, fornitore» (2/1/2027)
_CREA = re.compile(r"\b(?:fa(?:i|mmi|cci|re|rmi)|crea\w*|prepar\w*|scriv\w*|compil\w*|gener\w*|salva\w*|esport\w*|write|create|make|save|export|schreib\w*|erstell\w*|[ée]cri\w*|cr[ée]e\w*|escrib\w*|escrev\w*|cria\w*)\b", _I)   # «per ogni opera fai un file, col titolo come nome»: nasce adesso, non cambia nome
_NO_PRIMA = re.compile(r"\b(?:non|senza|don['’]?t|do not|never|nicht|ohne|sans|sin|sem|mai|invece di|anzich[eé]|come (?:faccio|si fa|posso|potrei) a?)\s{1,3}(?:\w{1,12}\s{1,3}){0,2}\Z", _I)
_SOLO = re.compile(r"\b(?:solo|soltanto|solamente|only|nur|seulement|s[oó]lo|apenas)\s{1,3}(?:i|gli|le|la|il|quell\w|the|those|die|les|los|las|os|as)\b|(?<!\ba )(?<!\bper )(?<!\bsu )\bquell[ie]\s{1,3}(?:d\w{1,4}|con|che)\b", _I)   # «a quelli che scadono a gennaio metti URGENTE»: i nomi li vuole per tutti
_ALTRO_GESTO = re.compile(r"\b(?:sposta|copia|manda|invia|cancella|elimina|butta|stampa|archivia|dividi|crea|porta|salva|mett(?:i|ere|er|ete))(?:l[aeio]|ne|mi|ci|mel[aeio]|gliel[aeio])?\b|\b(?:move|copy|send|delete|print|put|verschiebe?|kopiere?|déplace|copie|mueve|copia)\b", _I)   # quello che viene dopo e' un altro lavoro
_IL_VECCHIO = re.compile(r"(?i)\b(?:original\w|attual\w|vecchi\w|precedent\w|current|old)\b")
_DI_LUI_NO = frozenset("file files documento documenti cartella folder folders computer prima adesso ora oggi modifica creazione salvataggio scatto today heute".split())


def _frasi(c: str) -> list[str]:
    """Le frasi, senza spezzare «n. 3» e senza perdere quello che viene dopo i due punti."""
    return [f for f in re.split(r"(?<!\bn)(?<!\bes)(?<!\bnr)[.!?;](?=\s|$)|(?<![:\s])\s{0,3}\n", c) if f.strip()][:60]


def _un_pezzo(t: str, p: int, gia: bool) -> tuple[dict, int] | None:
    """(il pezzo che comincia li', dove finisce)."""
    if m := _FRA_VIRGOLETTE.match(t, p) or _LA_PAROLA.match(t, p):
        return {"che": "fisso", "testo": " ".join(m["x"].split()), "di": [], "detto": m["x"]}, m.end()
    if m := _CAMPO.match(t, p):
        che, fine, di = m.lastgroup, m.end(), []
        if q := _QUAL.match(t, fine):
            di, fine = [liscio(x) for x in (q["di"], q["di2"]) if x], q.end()
        if che == "voce":
            return {"che": che, "di": [liscio(m[0]), *di], "detto": t[p:fine]}, fine
        return {"che": che, "di": di, "detto": t[p:fine]}, fine
    if gia and (m := _ALTRA.match(t, p)) and not _NON_E_UN_PEZZO.match(m["x"]):
        return {"che": "voce", "di": [liscio(m["x"])], "detto": m["x"], "forse": True}, m.end()
    return None


_ARTICOLI, _SPAZIO, _SEGNO_CON = re.compile(rf"{_ART}{{0,3}}", _I), re.compile(r"\s{1,3}"), re.compile(r"\b(?:più|plus|con|with|mit|avec)\b", _I)


def _lista(t: str, p: int) -> tuple[list[dict], list[str], list[int]]:
    """«cognome, nome e classe» -> i pezzi, i segni in mezzo («_», « - », o "" se ha messo virgole e «e»), dove finisce ognuno."""
    pezzi, segni, fini = [], [], []
    while len(pezzi) < 7 and (uno := _un_pezzo(t, p, bool(pezzi))):
        pezzi.append(uno[0])
        fini.append(fine := uno[1])
        if s := _SEGNO.match(t, fine):
            if _SEGNO_CON.search(s[0]) and not _CAMPO.match(t, _ARTICOLI.match(t, s.end()).end()):   # «con un nome piu' chiaro»
                break
            segno = (s["s"] or "").replace("–", "-").replace("—", "-")
            segno = " " if segno.strip() in ("/", "&", "+") else f" {segno.strip()} " if segno != segno.strip() else segno
        elif (s := _SPAZIO.match(t, fine)) and (m := _CAMPO.match(t, s.end())) and m.lastgroup != "voce" and not uno[0]["di"]:   # «si chiamasse cognome nome classe»
            segno = " "
        else:
            break
        p = s.end() if _LA_PAROLA.match(t, s.end()) else _ARTICOLI.match(t, s.end()).end()
        segni.append(segno)
    return pezzi, segni[:max(0, len(pezzi) - 1)], fini


def _di_troppo(x: dict, prima: list[dict], come: str) -> bool:
    """La lista era finita prima: «con data e fornitore, la data scritta come 14-03-2026», «…, prima l'anno», «cognome e nome, soltanto i temi», «…, lowercase»."""
    if x["che"] == "fisso" or not prima:
        return False
    return (any(x["che"] == y["che"] and x["di"] == y["di"] or x["che"] in ("anno", "mese") and y["che"] == "data" and not re.match(r"(?i)giorn|jour", y["detto"]) for y in prima)
            or bool(x.get("forse")) and bool(altro_sui_nomi.NON_PEZZO.match(x["detto"]) or altro_sui_nomi.SOLO_QUESTI.search(come)))


def _la_lista(c: str) -> tuple[list[dict], list[str], str, str, str] | None:
    """(i pezzi, i segni, la frase, quello che viene dopo la lista, quello che nella frase viene prima)."""
    prima_forte = False
    for frase in _frasi(c):
        forte, debole = next((m for m in _FORTE.finditer(frase) if not _NO_PRIMA.search(frase[:m.start()][-60:])), None), _DEBOLE.search(frase)
        if not (forte or debole and not _CREA.search(frase) or prima_forte and _SEGUE.match(frase)) or _ALTRE_COSE.search(frase) or _SI_CHIAMANO_ALTRI.search(frase):
            prima_forte = False
            continue
        da = forte.end() if forte else debole.end() if debole and re.match(r"(?i)chiam|si |vi |call|name ", debole[0]) else 0
        inizi = [m.start() for m in _CAMPO.finditer(frase) if m.start() >= da] + [m.start() for m in _FRA_VIRGOLETTE.finditer(frase) if m.start() >= da]
        for p in sorted(inizi)[:12]:
            if not _PRIMA.search(frase[max(0, p - 70):p]):
                continue
            pezzi, segni, fini = _lista(frase, p)
            quanti = next((i for i, x in enumerate(pezzi) if _di_troppo(x, pezzi[:i], frase[fini[i - 1]:fini[i]] if i else "")), len(pezzi))
            pezzi, segni, fini = pezzi[:quanti], segni[:max(0, quanti - 1)], fini[:quanti]
            if pezzi and not _FINE_LISTA.match(frase, fini[-1]):   # «cognome e nome chiaro»: l'ultimo non era un pezzo
                pezzi, segni, fini = pezzi[:-1], segni[:-1], fini[:-1]
            if any(x["che"] not in ("fisso", "voce") or x["che"] == "voce" and not x.get("forse") for x in pezzi):
                resto = frase[fini[-1]:]
                if _AL_NOME_DI_PRIMA.search(frase[da:p][-40:]) or (x := _AL_NOME_DI_PRIMA.match(resto.lstrip(" ,")[:40])) and not (len(pezzi) > 1 and "," in resto[:3] and re.match(r"(?i)\s{1,3}(?:ci\s|mett|scriv|aggiung|con\s|l[ao]\s|l['’]|il\s|una?\s|put|add|the\s)", resto.lstrip(" ,")[x.end():])):   # «con cognome e nome, davanti ci va l'anno» si'
                    return None
                return pezzi, segni, frase, resto, frase[:p]
        prima_forte = bool(forte)
    return None


def _insieme(pezzi: list[dict], segni: list[str]) -> tuple[list[dict], list[str]]:
    """«anno e mese» e' una cosa sola, «classe e sezione» pure; «nome del cliente» e' il cliente."""
    fuori, fra = [], []
    for i, x in enumerate(pezzi):
        x, prima = dict(x), fuori[-1]["che"] if fuori else ""
        if x["che"] == "voce" and x["di"][0].startswith("scadenz"):
            x["che"] = "data"
        elif x["che"] == "voce" and x["di"] in (["tipo"], ["tipi"], ["type"], ["types"]):
            x["che"] = "tipo"
        coppia = {("anno", "mese"): "anno_mese", ("mese", "anno"): "mese_anno", ("anno_mese", "data"): "data", ("data", "mese_anno"): "data"}.get((prima, x["che"]))
        if coppia:
            fuori[-1] = {**fuori[-1], "che": coppia, "di": fuori[-1]["di"] or x["di"], "detto": f"{fuori[-1]['detto']} e {x['detto']}"}
            continue
        if prima == "classe" and x["che"] == "voce" and x["di"][0].startswith("sezion"):
            continue
        if x["che"] == "nome" and x["di"] and not any(y["che"] == "cognome" for y in pezzi):   # «il nome del cliente»
            x["che"], x["nomi"] = "voce", True
        elif x["che"] == "nome" and not any(y["che"] == "cognome" for y in pezzi):
            x["che"] = "persona"
        if fuori:
            fra.append(segni[i - 1] if i - 1 < len(segni) else "")
        fuori.append(x)
    return fuori, fra


# «per esempio Rossi Anna 2B»; «come» e «tipo» valgono solo subito dopo i pezzi: «con il titolo come nome del file» non e' un esempio
_X = r"\s{0,3}[:,]?\s{0,3}[«\"“„]?(?P<x>[^\s«»\"“”„\n;:!?][^«»\"“”„\n;:!?]{1,80})"
_DOPO_ESEMPIO = re.compile(r"\b(?:per esempio|ad esempio|(?:per )?es\.|esempio|for example|for instance|e\.g\.|zum beispiel|z\.\s?b\.|par exemple|p\. ?ex\.|por ejemplo|por exemplo)" + _X, _I)
_SUBITO_DOPO = re.compile(r"\s{0,3}[,(:=–—-]?\s{0,3}(?:tipo|come(?: ad esempio)?|cos[iì]|cio[eè]['’]?|ossia|such as|like|wie|comme|como|so)\b(?! nom[ei]\b)" + _X, _I)
_ESEMPIO_CHIARO = re.compile(r"\s{0,3}[,(]?\s{0,3}(?:per esempio|ad esempio|(?:per )?es\.|for example|for instance|e\.g\.|zum beispiel|z\.\s?b\.|par exemple|por ejemplo|por exemplo)", _I)
_UNA_PAROLA = r"[^\W\d_][^\W\d_'’]*(?:['’-][^\W\d_]+)*['’]?"
_UN_COGNOME = rf"(?:(?:de|di|del|della|dello|dei|degli|lo|la|li|da|dal|van|von|mc|san)[ '’_])?{_UNA_PAROLA}"
_COME_SI_SCRIVE = {"cognome": _UN_COGNOME, "nome": _UNA_PAROLA, "persona": rf"{_UNA_PAROLA}(?: {_UNA_PAROLA}){{1,3}}", "classe": r"(?:[1-8]|IV|V|I{1,3})[ ^ª°º]{0,2}[A-Za-z]{1,3}", "data": "\0", "anno_mese": "\0", "mese_anno": "\0", "anno": r"(?:19|20)\d\d",
                   "mese": _UNA_PAROLA, "numero": r"[^\W\d_]{0,5}[-/]?\d[\w/-]*", "importo": r"(?:€ ?|euro )?\d[\d.,]*\d?(?: ?(?:€|euro|eur))?", "titolo": r"[^\W_].{0,58}?", "voce": r"[^\W_].{0,58}?", "tipo": r"[^\W\d_][^\d\n]{0,38}?"}


def _dall_esempio(ex: str, pezzi: list[dict]) -> tuple[list[dict], list[str]] | None:
    """(i pezzi come nell'esempio, ognuno con «stile»; i segni in mezzo). None = l'esempio non e' fatto di quei pezzi."""
    ex = re.sub(r"(?i)\.(?:docx?|pdf|txt|odt|rtf|xlsx?|jpe?g|png)$", "", ex.strip(" ,.)(")).strip()
    quando = [i for i, x in enumerate(pezzi) if x["che"] in ("data", "mese", "anno_mese", "mese_anno")]
    d = nomi_da_esempio._data(ex) if quando else None
    if d and len(quando) == 1:   # «fornitore e mese, per esempio Enel 2026-03»: ci vuole anche l'anno
        pezzi = [{**x, "che": "data" if d[2][2] else "anno_mese" if x["che"] in ("data", "mese") else x["che"]} if i == quando[0] else x for i, x in enumerate(pezzi)]
    con_la_data = [i for i, x in enumerate(pezzi) if x["che"] in ("data", "anno_mese", "mese_anno")]
    if con_la_data and (len(con_la_data) > 1 or not d or pezzi[con_la_data[0]]["che"] == "data" and not d[2][2]):
        return None
    piatto = ex[:d[0]] + "\0" + ex[d[1]:] if d else ex
    for fila in itertools.islice(itertools.permutations(range(len(pezzi))), 120 if len(pezzi) <= 5 else 1):
        come = r"([\s_.,+–—-]{1,3})".join(f"(?P<p{i}>{re.escape(pezzi[i]['testo']) if pezzi[i]['che'] == 'fisso' else _COME_SI_SCRIVE[pezzi[i]['che']]})" for i in fila)
        if not (m := re.fullmatch(come, piatto, _I)):
            continue
        nuovi = [{**pezzi[i], "stile": m[f"p{i}"] if m[f"p{i}"] != "\0" else altro_sui_nomi.due_cifre(d[3])} for i in fila]
        dove = {x["che"]: k for k, x in enumerate(nuovi)}
        if "cognome" in dove and "nome" in dove:   # «nome e cognome, per esempio Rossi Anna»: vale l'esempio, se si vede qual e' il nome
            c, n = nuovi[dove["cognome"]], nuovi[dove["nome"]]
            if liscio(c["stile"]) in _NOMI and liscio(n["stile"]) not in _NOMI:
                nuovi[dove["cognome"]], nuovi[dove["nome"]] = {**n, "stile": c["stile"]}, {**c, "stile": n["stile"]}
        segni = [s for k, s in enumerate(m.groups()) if s is not None and not any(m.span(k + 1) == m.span(f"p{i}") for i in fila)]
        return nuovi, segni
    if len(pezzi) == 1 and pezzi[0]["che"] in ("data", "anno_mese", "mese_anno", "classe", "numero") and d:   # «con anno e mese, per esempio busta paga 2026-03»: le altre parole ci vanno sempre
        resto = [x for x in (piatto.partition("\0")[0], piatto.partition("\0")[2])]
        fissi = [{"che": "fisso", "testo": x.strip(" _.,+-–—"), "di": [], "detto": x.strip()} if x.strip(" _.,+-–—") else None for x in resto]
        if sum(map(bool, fissi)) == 1:
            suo = {**pezzi[0], "stile": d[3]}
            segno = re.search(r"[\s_.,+–—-]{1,3}\Z", resto[0]) if fissi[0] else re.match(r"[\s_.,+–—-]{1,3}", resto[1])
            return ([fissi[0], suo] if fissi[0] else [suo, fissi[1]]), [segno[0] if segno else " "]
    return None


# «La tredicesima chiamala 2025-13 busta paga»
_ECCEZIONE = re.compile(r"(?:\b(?:la|il|lo|le|gli|i|the|quell\w(?: \w{2,5})?)\s{1,3}|\bl['’])(?P<cosa>[^\W\d_]{4,20}(?: [^\W\d_]{2,20}){0,2}?)\s{0,3},?\s{1,3}(?:invece\s{1,3})?(?:chiamal[aoei]|rinominal[aoei](?: in)?|(?:la|lo|le|li) chiam[ia]|(?:va|vanno) chiamat[aoei]|(?:call|name) (?:it|them))\s{1,3}(?:invece\s{1,3})?"
                        r"[«\"“]?(?P<nome>[^\s«»\"“”\n;:!?][^«»\"“”\n;:!?]{1,60}?)[»\"”]?(?=\s{0,3}(?:[,;:!?\n»\"”]|\.\s|\.?\s{0,3}$))", _I)

# «a quello con la data piu' recente aggiungi bis»
_UNA = r"(?:(?:il|la|lo|al|alla|allo|del|della|sul|sulla|quell[oa]|the|der|die|das|dem|le|el|o|a) )"
_RECENTE = re.compile(rf"\b(?:pi[uù]['’]?\s{{1,3}}(?:recent[ei]|nuov[oaie])|l['’]?\s?ultim[oaie]|all['’]\s?ultim[oaie]|{_UNA}second[oa]?|most recent|newe(?:st|r)|late(?:st|r)|neuer\w{{0,2}}|neueste\w?|{_UNA}zweite\w?|plus récente?|dernière?|deuxième|m[áa]s (?:reciente|nuev[oa])|mais (?:recente|nov[oa])|segund[oa])\b", _I)
_VECCHIO = re.compile(rf"\b(?:pi[uù]['’]?\s{{1,3}}(?:vecchi[oa]?|antic[oa]|datat[oa])|{_UNA}prim[oa]|oldest|older|earli(?:est|er)|{_UNA}first|älte(?:r|st)\w{{0,2}}|{_UNA}erste\w?|plus ancien(?:ne)?|premi(?:er|ère)|m[áa]s (?:antigu[oa]|viej[oa])|mais (?:antig[oa]|velh[oa])|primer[oa]?|primeir[oa])\b", _I)
_AGGIUNGI = re.compile(r"\b(?:aggiung\w{1,8}|mett(?!il|erl)\w{1,8}|scriv\w{1,8}|ci (?:va|vuole|voglio)|con|add|append|put|with|ajoute\w{0,2}|avec|a[nñ]ad\w{1,4}|agrega\w{0,2}|adicion\w{1,4})\s{1,3}(?:(?:in fondo|alla fine|davanti|dopo|in coda|all['’]inizio|anche|solo|scritt[oa]|(?:la |una |il |un |the |a )?(?:word|parol[ae]|scritt[ae]|sigl[ae]|numero|suffisso))\s{1,3}){0,4}"
                       r"(?:[«\"“'‘](?P<a>[^«»\"“”'’\n]{1,20})[»\"”'’]|(?P<b>\(?[^\s,.;:!?«»\"“”()]{1,15}\)?))(?=[\s,.;:!?)]|$)", _I)
_NON_E_LA_SCRITTA = re.compile(r"(?i)(?:in|nel|nell\w|nei|nelle|negli|sul|sull\w|su|dentro|tra|fra|da|dal|dall\w|fondo|alla|fine|davanti|il|lo|la|i|gli|le|un|una|uno|nome|nomi|cognome|data|date|classe|numero|quell\w|quest\w|a|al|all\w*|ai|dopo|prima|pi[uù]['’]?|anche|solo|the|to|of|on|at|beim|zum|am|im|"
                              r"dem|der|die|das|suo|sua|loro|tutt\w|ordine|cartella|file|che|per|con|e|ed|mano|posto|stess\w|du[ei])\Z")
_DOPPI = re.compile(r"\b(?:du[ei]|tre|pi[uù] (?:di uno|di una|temi|file|volte)|doppi\w{0,3}|ugual[ei]|stess[oaie]|omonim\w|ripetut\w|twice|same|duplicates?|two|doppelt\w{0,2}|gleich\w{0,2}|deux|même|dos|mism[oa]s?|dois|mesm[oa]s?)\b", _I)
_UNO_DUE = re.compile(r"(?P<n>\(1\)\s?(?:,|e|and|und|et|y)\s?\(2\)|(?<![\d/.-])1\s?(?:,|e|and|und|et|y)\s?2(?![\d/.])|\bA\s?(?:,|e|and|und|et|y)\s?B\b|\bnumeral[ie]\b|\bnumera(?:ndol[ie])?\b)")


# «Se qualcuno me l'ha mandata due volte vale l'ultima, la vecchia lasciala li' dov'e'» (1/1/2027: nessuna delle due prendeva il nome)
_VALE_L_ULTIMA = re.compile(r"\b(?:val[eg]\w{0,2}|cont[ai]|tien[ie]|prend[iae]|us[ai]|consider[ai]|guard[ai]|fa fede|keep|use|take)\b(?:\s{1,3}(?:solo|soltanto|sempre|buona|only|just)){0,2}\s{1,3}(?:l['’]\s?|la\s{1,3}|il\s{1,3}|quell[ao]\s{1,3}|the\s{1,3}){1,2}(?:(?:versione|file|copia|consegna|più|piu|most)\s{1,3}){0,2}(?:ultim[ao]|recent[ei]|nuov[ao]|latest|last|newest)\b", _I)
_DUE_VOLTE = re.compile(r"\b(?:du[ei]|tre|più|piu|doppi\w{0,3}|twice|two|several|altr[ao])\b", _I)


# «se in una bolletta ci sono due date usa l'ultima», «se i cognomi sono due»: due cose dentro al documento, non due file
_DUE_DENTRO = re.compile(r"\b(?:du[ei]|tre|più|piu|doppi\w{0,3}|two|several) (?:dat[ae]|firm[ae]|pagin[ae]|cognom[ei]|nom[ei]|import[oi]|numer[oi]|indirizz[oi]|vot[oi]|righ[ae]|rig[ao]|cifr[ae]|dates?|names?|pages?)\b|\b(?:dat[ae]|firm[ae]|pagin[ae]|cognom[ei]|nom[ei]|import[oi]|numer[oi]|indirizz[oi]|vot[oi]) (?:sono|ce ne sono|fossero) (?:du[ei]|tre|più|piu)\b", _I)


def _dei_doppi(c: str) -> dict | None:
    """{"a": "recente" | "vecchio" | "tutti" | "ultimo", "scritta": "bis", "davanti": …}: che cosa mettere quando due file prenderebbero lo stesso nome. «ultimo»: il nome ce l'ha il piu' recente, gli altri restano com'erano."""
    for frase in _frasi(c):
        if _DUE_VOLTE.search(frase) and _VALE_L_ULTIMA.search(frase) and not _AGGIUNGI.search(frase) and not _DUE_DENTRO.search(frase):
            return {"a": "ultimo", "scritta": "", "davanti": False}
        if _DOPPI.search(frase) and (m := _UNO_DUE.search(frase)):
            return {"a": "tutti", "scritta": "(1)" if "(" in m["n"] else "A" if m["n"].startswith("A") else "1", "davanti": False}
        for pezzo in re.split(r"(?<=[^\d]),|:", frase) if len(frase) > 60 else [frase]:
            r, v = _RECENTE.search(pezzo), _VECCHIO.search(pezzo)
            if bool(r) == bool(v):   # nessuno dei due, o tutti e due: non si capisce
                continue
            for m in _AGGIUNGI.finditer(pezzo):
                scritta = (m["a"] or m["b"] or "").strip()
                if scritta and not _NON_E_LA_SCRITTA.match(scritta) and not _CAMPO.fullmatch(scritta) and not _RECENTE.fullmatch(scritta) and not _VECCHIO.fullmatch(scritta):
                    return {"a": "recente" if r else "vecchio", "scritta": scritta, "davanti": bool(re.search(r"(?i)\bdavanti\b|\ball['’]inizio\b|\bin front\b", pezzo))}
    return None


_VIA = re.compile(r"\b(?:togli|leva|elimin|cancell|rimuov|remov|delet|strip|drop|entfern|enl[eè]v|supprim|quita|elimina|retir)\w{0,5}\b", _I)


def _fin_dove(x: str) -> str:
    """L'esempio finisce alla virgola, al punto o alla parentesi."""
    return re.split(r"\.\s|,(?!\d)|\.\Z| \(", x)[0]


# «A ogni file dai come nome cognome e nome del ragazzo»: il primo «nome» e' quello del file (1/1/2027: usciva «Nora Amati Nora»)
_COME_NOME = re.compile(rf"\bcome\s{{1,3}}(?:nuovo\s{{1,3}})?nome(?:\s{{1,3}}nuovo)?\s{{0,3}}[:,]?\s{{1,3}}(?={_ART}{{0,2}}(?:{_CAMPO.pattern.replace('?P<', '?P<_')}))", _I)


# come si dice a voce: «numero fattura e fornitore», «nome ditta», «anno-mese fornitore importo» (2/1/2027)
_ATTACCATI = re.compile(r"\b(?P<a>numer[oi]|dat[ae]|import[oi]|total[ei]|nom[ei]|codic[ei])\s{1,3}(?P<b>(?P<f>fattur[ae]|bolla|bolletta|ricevuta|polizza|pratica|ditta|azienda|offerta|consegna)|fornitore|cliente|ordine|preventivo|contratto|documento|paziente|inquilino|dipendente|protocollo)\b(?!\s{1,3}(?-i:[A-ZÀ-Ý\d]))", _I)
_IN_FILA = re.compile(r"\b(?:(?:anno|mese|data|cognome|nome|fornitore|cliente|importo|totale|classe|ditta|azienda|oggetto|numero|paziente|inquilino)(?:\s{1,2}|\s?[-–_/]\s?)){2,6}(?:anno|mese|data|cognome|nome|fornitore|cliente|importo|totale|classe|ditta|azienda|oggetto|numero|paziente|inquilino)\b(?=\s{0,2}(?:[.,;:!?)\n]|$))", _I)


def _come_a_voce(c: str) -> str:
    c = _ATTACCATI.sub(lambda m: f"{m['a']} {'della' if m['f'] else 'del'} {m['b']}" if m["b"].lower() not in ("offerta", "ordine", "inquilino", "azienda") else f"{m['a']} dell'{m['b']}", c)
    return _IN_FILA.sub(lambda m: re.sub(r"(?<=\w)\s{1,2}(?=\w)", ", ", m[0]), c)


@functools.lru_cache(maxsize=64)
def _forma(c: str) -> dict | None:
    c = _come_a_voce(_COME_NOME.sub("come nome del file ", c))
    puliti = nomi_puliti.regole(c)   # «tutto in maiuscolo» e «con le lineette», insieme alla lista dei pezzi, dicono come scriverli
    if nomi_da_esempio.esempio(c) or puliti and _VIA.search(c) and any(puliti[k] for k in ("numero", "data", "copia", "parentesi", "parole")) or numeri_in_ordine.vuole(c) or not (trovata := _la_lista(c)):
        return None
    pezzi, segni, frase, dopo, testa = trovata
    if any(set(x["di"]) & _DI_LUI_NO for x in pezzi) or _IL_VECCHIO.search(" ".join(x["detto"] for x in pezzi)):   # «con la data di oggi», «col nome della cartella»: non sta scritto dentro
        return None
    pezzi, segni = _insieme(pezzi, segni)
    if (ancora := altro_sui_nomi.leggi(c, frase, dopo, pezzi, testa)) is None:   # «cognome e iniziale del nome», «e un numero progressivo»: dice dell'altro sui nomi, e non si e' capito
        return None
    stesso = lambda x, y: x["che"] == y["che"] and x["di"] == y["di"] and x.get("testo") == y.get("testo")  # noqa: E731
    davanti, fondo = [x for x in ancora["davanti"] if not stesso(x, pezzi[0])], [x for x in ancora["fondo"] if not stesso(x, pezzi[-1])]   # «cognome, nome e data, la data in fondo»: c'e' gia'
    nuovi = [*davanti, *fondo]
    if any(stesso(x, y) for x in nuovi for y in pezzi):   # «con nome e data, la data davanti»: e' gia' nella lista, e l'ordine non e' quello
        return None
    di_piu = [*davanti, *pezzi, *fondo]
    fatta, ex = None, ""
    di_la = c[c.find(frase) + len(frase):] if frase and frase in c and not dopo.strip(" ,.)") else ""   # «…e la data della fattura? tipo Rossi 28-11-2026.»: l'esempio e' la frase dopo
    di_la = _frasi(di_la.lstrip(" .!?;\n"))[:1]
    for m in (*((s,) if (s := _SUBITO_DOPO.match(dopo) or di_la and _SUBITO_DOPO.match(di_la[0])) else ()), *_DOPO_ESEMPIO.finditer(c)):
        x = _fin_dove(m["x"]).strip()
        if x and re.search(r"[A-ZÀ-Ý\d]", x) and (fatta := _dall_esempio(x, di_piu)):
            ex = x
            break
        if nuovi and x and _dall_esempio(x, pezzi):   # la parola in piu' nell'esempio non c'e': quale delle due vale?
            return None
    if not fatta and _ESEMPIO_CHIARO.match(dopo):   # l'esempio c'e', e non e' fatto cosi': non si e' capito che cosa vuole
        return None
    if not fatta and len(di_piu) == 1 and pezzi[0]["che"] in ("data", "anno", "mese", "anno_mese", "mese_anno", "numero", "importo", "persona", "nome", "classe", "tipo", "fisso"):
        return None
    if not fatta:
        segni = [ancora["segno"]] * (len(di_piu) - 1) if ancora["segno"] else [s or (" - " if segni and any(x.strip() == "-" for x in segni) else " ") for s in (*[""] * len(davanti), *segni, *[""] * len(fondo))]
        fatta = [{**x, **({"stile": ancora["data"]} if x["che"] == "data" and ancora["data"] else {"stile": "XX" if ancora["lettere"]["cognome"] == "su" else "xx"} if x["che"] == "cognome" and "cognome" in ancora["lettere"] else {})} for x in di_piu], segni
    return {"lettere": ancora["lettere"].get("tutto", ""), "ovunque": ancora["segno"] if ancora["ovunque"] else "", "da_vedere": ancora["da_vedere"], "se_manca": ancora["se_manca"], "prima": altro_sui_nomi.prima_vederli(c), "pezzi": fatta[0], "segni": fatta[1], "esempio": ex, "doppi": _dei_doppi(c), "solo": bool(_SOLO.search(frase[:len(frase) - len(dopo)] + _ALTRO_GESTO.split(dopo)[0])), "frase": frase[:-len(dopo)] if dopo else frase,
            "eccezioni": [{"cosa": [p for p in re.findall(r"[^\W\d_]{4,}", liscio(m["cosa"]))], "nome": " ".join(m["nome"].split()).strip(" ,.")} for m in _ECCEZIONE.finditer(c)
                          if not re.match(r"(?i)file|document|altr|cartell|foglio", m["cosa"]) and not re.match(r"(?i)(?:con|col|coi|come|così|per|in|usando|mettendo|secondo|tutt\w|prima|with|as|by|using)\b", m["nome"]) and not _CAMPO.match(m["nome"])][:4]}


def forma(chiesto) -> dict | None:
    """{"pezzi": [{"che", "di", "stile"}], "segni": […], "esempio", "doppi", "eccezioni", "solo", "frase"}: come sono fatti i nomi che vuole. None = non vuole nomi presi da dentro ai documenti."""
    return _forma(str(chiesto or "")[:6000])


def in_breve(f: dict) -> str:
    return ", ".join(f"«{x['testo']}»" if x["che"] == "fisso" else liscio(x["detto"]) for x in f["pezzi"]) + (f", come «{f['esempio']}»" if f["esempio"] else "")


# ---- quei pezzi, dentro a un documento

_RIGA = re.compile(r"[\s>*•·–—-]{0,6}(?P<k>[^\W\d_][^:=|\t\n]{0,44}?)\s{0,3}[:=]\s{0,6}(?P<v>[^\s:=][^\n]{0,159})\Z")
_ALTRA_ETICHETTA = re.compile(r"(?<=\S)\s{1,8}(?=(?:cognome|nome|classe|sezione|data|nat[oa]|numero|telefono|tel|indirizzo|importo|totale|scuola|alunn[oa]|periodo|mese|anno|surname|name|class|date)\b[^:\n]{0,20}:)", _I)
_PARTICELLE = frozenset("de di del della dello dei degli delle da dal dalla d lo la li van von der den dos das do el al ben bin mac mc san santa sant".split())
_NOME_DI_PERSONA = r"[^\W\d_]+(?:['’`.-][^\W\d_]*)*"
_DA_QUI_ALTRO = re.compile(r"\s{1,8}(?:classe|cl\.|class|sezione|sez\.|anni|matricola|data|tel|cell|residente|nat[oa])\b.{0,200}\Z", _I | re.S)
_ETI_PERSONA = re.compile(r"(?:(?:nome|cognome)\b.{0,30}|nominativo.{0,20}|(?:alunn|alliev|scolar|candidat|iscritt|assistit|corsist|inquilin|lavorator|pazient|partecipant|dipendent|operai|intestatari|soci|conduttor|autor)\w{0,2}(?:/\w{1,5}|\(\w{1,5}\)|/ ?\w{1,8})?|student\w{0,6}(?:/\w{1,8})?|"
                          r"(?:tema|compito|elaborato|lavoro) (?:di|svolto da)|(?:svolto|scritto|fatto|consegnato|compilato|redatto) da|di|a cura di|(?:full |first |last )?name.{0,20}|pupil|patient\w{0,2}|employee|candidate|tenant|author|(?:written )?by|schuler\w{0,3}|eleve|alumn[oa]|paciente|aluno)\Z")
_NON_LUI = re.compile(r"\b(?:docent|prof|insegnant|maestr|teacher|medic|dott|responsabil|firma|referent|datore|ditta|aziend|scuola|istitut|genitor|padre|madre|tutor|preside|dirigent|legale|oggetto|titolo|file|prodott|esame|corso|materia|utente|banca|via\b|school|company)\w*")
_CHI_E = re.compile(r"(?:(?:tema|compito|elaborato|lavoro|relazione|ricerca|verifica|curriculum(?: vitae)?|cv|resume|essay)(?: (?:in classe|svolto|scritto|di italiano))?(?:\s{1,3}(?:di|da|del(?:l['’]alunn[oa])?|by)\s{1,3}|\s{0,3}[–—:-]\s{0,3})|(?:svolto|scritto|fatto|consegnato|redatto|compilato|written) (?:da|by)(?:l(?:l['’]alunn[oa])?)?\s{1,3}|"
                    r"(?:mi chiamo|io sono|sono|my name is|i am|i['’]m|ich heiße|je m['’]appelle|me llamo|meu nome é)\s{1,3}|(?:(?:il|la|io) )?sottoscritt[oa],?\s{1,3}|by\s{1,3}|di\s{1,3}(?=[A-ZÀ-Ý])|alunn[oa]\s{1,3}|(?:cognome e nome|nome e cognome|nome)\s{1,3}(?=[A-ZÀ-Ý]))", _I)
_OVUNQUE = re.compile(r"\b(?i:mi chiamo|sottoscritt[oa],?|my name is|ich heiße|je m['’]appelle|me llamo)\s{1,3}(?P<n>[A-ZÀ-Ý][^\W\d_]{1,20}(?:['’][^\W\d_]{2,20})?(?: [A-ZÀ-Ý][^\W\d_]{1,20}(?:['’][^\W\d_]{2,20})?){1,3})")
_A_PEZZI = re.compile(r"\s{0,3}(?:[,;|\t(]|\s[–—-]\s|\s{3,9})\s{0,3}|\s{1,3}(?=(?:classe|cl\.|class|anni|nat[oa]|tel)\b)|\s{1,3}(?=[1-8]\s?[\^ª°º]?\s?(?-i:[A-Z]{1,3})(?![^\W_]))", _I)
_ANNI = {"prima": 1, "seconda": 2, "terza": 3, "quarta": 4, "quinta": 5, "i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5}
_CLASSE = re.compile(r"(?P<n>[1-8]|IV|V|I{1,3}|(?i:prima|seconda|terza|quarta|quinta))(?P<s>\s?(?:[\^ª°º]|a(?=\s))?\s?[-.]?\s?)(?P<l>[A-Z]{1,4}|[a-z]{1,2})(?![^\W_])")
_DOPO_CLASSE = re.compile(r"(?i:\b(?:classe|class|cl\.|klasse|clase|turma))\s{0,3}:?\s{0,3}(?=[1-8IVpstq])")
# le etichette che vogliono dire la stessa cosa
_UGUALI = {"inquilin": "conduttor locatari", "client": "intestat committent spett spettabil acquirent kund destinatari", "customer": "client bill intestat", "fornitor": "venditor mittent ditta emittent", "supplier": "vendor from seller fornitor venditor", "vendor": "supplier from fornitor", "ditt": "aziend fornitor impres", "aziend": "ditta impres societa",
           "pazient": "assistit", "patient": "name", "alunn": "student alliev", "student": "alunn alliev", "negozi": "esercent punto", "esam": "prestazion indagin accertament", "compagni": "assicurator societa", "comun": "comune", "autor": "autore musica compositor", "oggett": "oggetto", "targ": "targa", "titol": "titolo", "protocoll": "prot",
           "luog": "localita sede", "cantier": "cantiere lavori", "polizz": "polizza", "modell": "modello veicolo", "impres": "ditta aziend"}


def _radice(p: str) -> str:
    p = liscio(p)
    return p if len(p) < 5 else re.sub(r"(?:hi|he|[aeiou])\Z", "", p)


_SOLA = re.compile(r"[\s>*•·–—-]{0,6}(?:[^\W\d_][^:\n]{0,44}\s?:|(?:spett|gent|egr)\.?\s?(?:le|li|mo|ma|mi|abile|ilissim[oa])?\.?(?: (?:sig|dott)\.?(?:ra|ssa)?\.?)?|bill to|sold to)\s{0,3}", _I)


def _righe(testo) -> list[str]:
    """Le righe del documento. «Nome: Viola Marchesi  Classe: 2B» sono due, e una tabella diventa «etichetta: valore»."""
    fuori, sopra = [], []
    for r in str(testo or "")[:20_000].splitlines()[:400]:
        r = r[:400].strip()
        if "|" in r or "\t" in r:
            celle = [c.strip(" :*") for c in re.split(r"[|\t]", r) if c.strip(" :*-")][:12]
            capi = [bool(_CAMPO.match(c)) and len(c) < 40 for c in celle]
            if len(celle) > 1 and len(celle) % 2 == 0 and all(capi[::2]) and not any(capi[1::2]):   # Nome | Viola Marchesi | Classe | 2B
                fuori += [f"{k}: {v}" for k, v in zip(celle[::2], celle[1::2])]
                continue
            if sopra and len(celle) == len(sopra) and not any(capi):
                fuori += [f"{k}: {v}" for k, v in zip(sopra, celle)]
                continue
            sopra = celle if len(celle) > 1 and all(capi) else []
        if r and fuori and len(fuori[-1]) < 60 and _SOLA.fullmatch(fuori[-1]) and not _RIGA.match(r):   # «Cliente:», e il nome sotto; «Spett.le», e sotto a chi
            fuori[-1] = f"{fuori[-1].rstrip(' :')}: {r}"
            continue
        if r:
            prima = r.find(":")
            fuori += [x.strip() for x in ([r] if prima < 0 else [y if n else r[:prima + 1] + y for n, y in enumerate(_ALTRA_ETICHETTA.split(r[prima + 1:]))]) if x.strip()]
    return fuori[:400]


def _etichette(righe: list[str]) -> list[tuple[str, str]]:
    return [(" ".join(liscio(m["k"]).split()), m["v"].strip(" .,;*_|")) for r in righe if (m := _RIGA.match(r)) and m["v"].strip(" .,;*_|")]


_NON_PERSONA = re.compile(r"(?i)\A(?:san|santa|santo|sant['’])[\s'’]|\b(?:srl|s\.r\.l|spa|s\.p\.a|snc|sas|ditta|studio|comune|scuola|istituto|liceo|universit\w+|via|viale|corso|piazza|largo|ospedale|clinica|azienda|societ\w+|associazion\w+|officina|farmacia|ristorante|bar|hotel|albergo|banca|curriculum|vitae|europass|"
                          r"relazione|tema|verifica|compito|fattura|ricevuta|preventivo|contratto|oggetto|spett\w*|gentil\w+|egregi\w+|car[oaie]|ciao|dear|hello|parrocchia|asl|inps|agenzia|centro|laboratorio|poliambulatorio|dott\w*|prof\w*|classe|anno|scolastico|capitolo|parte|"
                          r"ltd|inc|gmbh|llc|school|university|college|street|company|street|the|and|della|delle|dei|degli)\b")


def _di_persona(v: str, sciolto: bool = False) -> str:
    """«Sig. ANNA ROSSI, nata a…» -> «ANNA ROSSI». "" = non e' un nome e un cognome. sciolto: vale anche tutto minuscolo."""
    v = _DA_QUI_ALTRO.sub("", _DOPO_IL_NOME.split(_TITOLI.sub("", " ".join(v[:120].strip(" .:,;–—*_\t-").split())))[0]).strip(" .:,;–—-")
    parti = v.split()
    if not 2 <= len(parti) <= 6 or not all(re.fullmatch(_NOME_DI_PERSONA, p) and len(p) < 25 for p in parti):
        return ""
    return " ".join(parti) if v.isupper() or v.islower() and sciolto or all(p[0].isupper() or liscio(p).strip("'") in _PARTICELLE or p[:2] in ("d'", "d’") for p in parti) else ""


# nomi di battesimo che nell'elenco di in_quale_cartella.py non ci sono
_ALTRI_NOMI = frozenset("""grazia pia luce letizia virginia vittoria azzurra asia rachele margherita lucilla ludovica lavinia benedetto bernardo battista cesare egidio emanuel ernesto erminia eugenia fabiola felice ferdinando flora fulvio fulvia gaspare
germana gilberto gioele gioia giordano giulietta guglielmo iolanda jolanda katiuscia lamberto leandro leone leopoldo lorella loretta ludovico maddalena manfredi marcella mariano marilena marisol melania milo nerina ofelia olimpia onofrio ortensia
palmiro pasqualina pio primo raimondo rina rino romeo romano rolando rosalia rosalinda ruben salvo samanta santa santo santina saverio savino selene severino silvestro simonetta sveva tecla teodoro tobia tosca ubaldo ulisse urbano valentino vincenza
virgilio vitale zaira zeno alma amedeo ambra anastasia ariella attilio bartolomeo biagio bianca brando brunella carola cataldo celeste clelia clemente costantino damiana delia desiree diletta domenica donatello edda efrem elettra elio eliana
emma ennio ermanno ester eva fedele fiammetta filiberto fiorenzo gabriela gemma gennara gerardo geronimo giacinto gilda ginetta gino giosue greta guerrino ilenia ileana ivonne laila leila licia livio lorena luisella manila manlio marinella
marta mariagrazia mariateresa marialuisa mariachiara martino matia melissa micaela milva morena nadir natale natalina nazareno neva nicla nico noemi olivia omero ottavia palmira paride pasquale patrizio penelope perla piergiuseppe quinto
raissa renzo riccarda roberto rocco rosy rudi sabatino samira samuel sante serafino sergio sibilla silvana stelvio tamara tatiana teo tina tommasa vera vilma vinicio violante yuri zita
ahmed ali amir amina andrei andreea aziz bogdan dmitri emir fatma fatou florin hamza hassan hussein ibrahim ilir ionut irina jamal karim khadija layla mahmoud malik maryam mehdi mei mihai mirela muhammad mustafa nabil natasha nour olena oksana
cloe iris angelica morgana enea achille michelangelo gregorio bryan alexandru rayan agata alba allegra annalisa antonietta aurelio bruna costanza cristiana dora dorotea doriana egle enrica esmeralda fausta gianpaolo giusy mara margareta
marica marino moira nunzio oriana orietta pierpaolo pietra pina regina rodolfo rossana siria tommy yara zaccaria dorothy freddie yassin ionela mihaela elisabeta dmytro oleksandr yulia naoki yuki aki hiroki kazuki daiki satoshi takeshi kenji
koji hiroshi misaki kimi hadi jordi rishi shivani rani devi lakshmi swati siti dewi putri andi nikki vicki lexi terri kerri brandi steffi lili miki niki
pavel rachid radu rania rashid razvan salma samir sergiu svetlana tariq vasile viktor vladimir youssef yusuf zahra xhoana erjon arben dritan elira besnik abdul moussa mamadou aminata fatoumata wei jing yan mehmet ayse emine""".split())
# quelli che sono anche cognomi: da soli non dicono qual e' il cognome («Bruno Leone», «Ahmed Khalil»)
_ANCHE_COGNOMI = frozenset("""viola bruno leone rosa franco martino marino santo santa romano valentino vitale angelo dino natale pasquale felice fiore gioia giordano mariano elia mattia simone luca marco nicola lorenzo andrea alessandro adriano fabiano giuliano
silvestro orlando rocco gentile donato diana tommaso raimondo ruggero lino mino gino remo renzo aldo guido ugo carlo alberto bernardo battista benedetto benedetta biagio stella perla bianca costantino clemente cataldo ferdinando gaspare luciano
gregorio costanza zaccaria alba pina regina pietra achille agata aurelio fausta
massimo paolo pietro primo quinto severino salvo stefano urbano vito zeno celeste chiara marina serena palmiro sabatino oliva olivia lucia grazia pia luce salvatore domenico antonio giovanni michele damiano agnese tosca saverio savino leon
thomas james henry george martin paul simon scott ryan kelly morgan lewis jordan taylor allen dean grant howard oliver owen philip robin ross ralph rose grace ruth claude vincent bernard florence gerard laurent marcel olivier pascal
ali ahmed hassan hussein ibrahim malik mahmoud mohamed mohammed muhammad karim omar mustafa rashid tariq wei jing yan mei costa lima cruz ramon alonso santiago ernst werner otto friedrich walter hermann franz""".split())
_COGNOMI = frozenset("""russo bianco esposito colombo costa greco gallo conte mancuso rizzo lombardo fontana santoro caruso ferrara longo serra coppola villa ferraro grasso messina sala palumbo sanna farina cattaneo testa pellegrino carbone barone caputo guerra
fiore riva piras battaglia pagano ruggiero sorrentino damico bruni pozzo verdolini marchese basile fabbro ferro moro piazza bosco monaco napolitano siciliano calabrese pugliese milanese toscano veronese abate cirillo cosentino damato deluca
smith jones brown johnson williams miller davis wilson clark walker müller schmidt schneider fischer weber meyer wagner becker hoffmann dubois durand moreau garcia martinez rodriguez lopez gonzalez perez sanchez silva santos ferreira pereira oliveira""".split())
_IN_I = frozenset("giovanni luigi gianni toni gigi noemi naomi rudi yuri ali demi sami omri heidi levi teri vanni nanni".split())


def _conosciuto(p: str) -> bool:
    """«Maria», «Anna-Maria»: e' un nome di battesimo. «D'Angelo», «De Luca» no."""
    return " " not in p and not re.match(r"(?i)[dlo]['’]", p) and all(liscio(x) in _NOMI or liscio(x) in _ALTRI_NOMI for x in re.split(r"[-.]", p.strip("'’.")) if x)


def _che_e(p: str) -> str:
    """«n» un nome di battesimo, «c» un cognome, «a» puo' essere tutti e due (Viola, Bruno), «i» finisce in i come tanti cognomi (Bonetti), «?» non si sa."""
    l = liscio(p).strip("'.")
    if " " in p or re.match(r"(?i)[dlo]['’]\w", p):
        return "c"
    if _conosciuto(p):
        return "a" if l in _ANCHE_COGNOMI else "n"
    return "c" if l in _COGNOMI or len(l) > 6 and re.search(r"(?:[aeio]tti|[ei]lli|[aeiou]cci|[aiou]zzi)\Z", l) else "i" if len(l) > 3 and l.endswith("i") and l not in _IN_I else "?"


def in_due(v: str, ordine: str = "") -> list[tuple[str, str]]:
    """[(cognome, nome)]: uno solo = e' sicuro; di piu' = non si sa qual e' il cognome; nessuno = non sono un nome e un cognome. ordine: «cognome» o «nome», quello che l'etichetta dice di mettere prima."""
    grezze, parti = v.split(), []
    while grezze:
        p = grezze.pop(0)
        while grezze and liscio(p.split()[-1]).strip("'") in _PARTICELLE:   # «De Luca», «Di Bella»
            p += " " + grezze.pop(0)
        parti.append(p)
    n = len(parti)
    if not 2 <= n <= 5:
        return []
    su = [p.isupper() and len(p) > 1 for p in parti]
    if any(su) and not all(su) and su in (sorted(su), sorted(su, reverse=True)):   # «ROSSI Anna»
        return [(" ".join(p for p, x in zip(parti, su) if x), " ".join(p for p, x in zip(parti, su) if not x))]
    che, buoni = [_che_e(p) for p in parti], []
    che = [("c" if {"n", "a"} & {*che} else "?") if x == "i" else x for x in che]   # «Bonetti Elia» si', «Naoki Tanaka» no
    for prima in ("nome", "cognome"):
        for k in range(1, n):
            nomi, cognomi = (range(k), range(k, n)) if prima == "nome" else (range(k, n), range(k))
            if len(cognomi) < 4 and not any(che[i] == "c" for i in nomi) and not any(che[i] == "n" for i in cognomi):
                buoni.append((prima, (" ".join(parti[i] for i in cognomi), " ".join(parti[i] for i in nomi)), any(che[i] == "a" for i in cognomi)))
    if n > 2 and "n" in che and len(soli := [b for b in buoni if not b[2]]) == 1:   # «Maria Grazia De Luca»: Grazia sta con Maria
        buoni = soli
    if not buoni:   # «Andrea Matteo», «Rossi Bianchi»: si va con l'etichetta, se c'e'
        buoni = [("nome", (parti[-1], " ".join(parti[:-1])), False), ("cognome", (parti[0], " ".join(parti[1:])), False)]
    return [y[1] for y in ([y for y in buoni if y[0] == ordine] or buoni if ordine else buoni)]


def _bel_nome(v: str, stile: str = "") -> str:
    """«MARCHETTI» -> «Marchetti», «D'ANGELO» -> «D'Angelo», «NICOLO'» -> «Nicolò»; tutto maiuscolo o minuscolo se l'esempio era cosi'."""
    v = v.replace("’", "'").replace("`", "'")
    v = re.sub(r"(?i)([aeiou])'(?=\s|$)", lambda m: {"a": "à", "e": "è", "i": "ì", "o": "ò", "u": "ù"}[m[1].lower()] if m[1].islower() else {"A": "À", "E": "È", "I": "Ì", "O": "Ò", "U": "Ù"}[m[1]], v)
    v = v.title() if v.isupper() or v.islower() else v
    return v.upper() if stile and stile.isupper() and len(stile) > 1 else v.lower() if stile and stile.islower() else v


_DUE_PARTI = ("inquilin", "conduttor", "locat", "client", "fornitor", "acquirent", "venditor", "mittent", "destinatar", "tenant", "customer", "supplier", "vendor", "buyer", "seller", "kund", "mieter", "locataire", "beneficiar", "propriet", "intestatar")


def _se_ne_parla(chi: str, testo: str) -> bool:
    """«Giuseppe Garibaldi», e piu' sotto «Garibaldi nacque a Nizza»: e' il titolo, non chi l'ha scritto."""
    parti = chi.split()
    if re.search(rf"(?<!\w){re.escape(chi)} {{1,3}}[a-zàèéìòù]", testo):
        return True
    for p in parti:
        if len(p) > 3 and not _conosciuto(p):
            for m in itertools.islice(re.finditer(rf"(?<![\w@.]){re.escape(p)}(?![\w@])", testo), 40):
                vicini = (testo[max(0, m.start() - 30):m.start()].split() or [""])[-1], (testo[m.end():m.end() + 30].split() or [""])[0]
                if not any(liscio(x).strip(",.;:()") == liscio(q) for x in vicini for q in parti if q != p):
                    return True
    return False


# «Si certifica che il sig. …»: quel foglio parla di lui, e il nome scritto in cima e' di chi lo firma (27/12/2026: tre certificati medici rinominati col nome del medico)
_CON_LA_MAIUSCOLA = r"(?:[A-ZÀ-Ý][^\W\d_]{1,20}(?:['’][^\W\d_]{2,20})?|[A-ZÀ-Ý]['’][^\W\d_]{2,20})"
_CERTIFICA = re.compile(r"\b(?i:(?P<v>(?:si\s{1,3})?(?:certific(?:a|o|ano|hiamo|asi)|attest(?:a|o|ano|iamo|asi))|si\s{1,3}dichiara)\s{1,3}che\s{1,3}(?:(?:il|la|lo)[\s/]{1,3}|l['’]\s{0,2}){0,2})"
                        r"(?P<t>(?i:(?:sig\.?(?:ra|na)?\.?|signor[ae]?|signorina|dott(?:or(?:e|essa))?\.?(?:ssa)?\.?|prof(?:essor(?:e|essa))?\.?(?:ssa)?\.?|dr\.?|ing\.?|avv\.?|geom\.?|rag\.?|arch\.?|paziente|dipendente|lavorat(?:ore|rice)|alunn[oa]|student(?:e|essa)|minore|bambin[oa])[\s/]{1,3}){0,2})"
                        rf"(?P<n>{_CON_LA_MAIUSCOLA}(?: (?:(?:de|di|del|della|dello|dei|degli|lo|la|li|da|dal) )?{_CON_LA_MAIUSCOLA}){{0,3}})")
_DA_SE = re.compile(r"(?i)si\s.{1,14}|certific(?:o|hiamo|asi)|attest(?:o|iamo|asi)")   # «si certifica che», «certifico che»: «un documento attesta che Carlo Magno…» lo scrive anche un ragazzo in un tema
_CHI_FIRMA = re.compile(r"\b(?:medic|dott|doctor|docent|prof|insegnant|maestr|teacher|responsabil|firma|referent|datore|preside|dirigent|legale|specialist|pediatr|dentist|notai|avvocat)")   # «col cognome del medico»: vuole proprio quello in cima


def _certificato(testo) -> str:
    """«Si certifica che la sig.ra Ada Neri, nata a…»: di chi parla quel certificato. "" = non lo dice. Senza «sig.» davanti vale solo un nome e un cognome, con un nome di battesimo."""
    for m in itertools.islice(_CERTIFICA.finditer(str(testo or "")[:20_000]), 8):
        chi = _di_persona(m["n"]) or ("" if " " in m["n"] else m["n"])
        if chi and (m["t"] or " " in chi and _DA_SE.fullmatch(m["v"]) and not _NON_PERSONA.search(chi) and any(map(_conosciuto, chi.split()))):
            return chi
    return ""


# Lo stesso, detto in tutti gli altri modi: «Certifico di aver visitato il sig. …», «l'atleta …», «il paz. …», «Si rilascia al sig. …». In un certificato la persona col «sig.» davanti che non e' quella in cima e' quella di cui parla
_E_UN_CERTIFICATO = re.compile(r"(?im)^[^\w\n]{0,6}(?:certificat[oi]|certificazione|attestat[oi]|attestazione)\b|\b(?:si\s{1,3}(?:certifica|attesta)|certific[oa]|attesto|certifichiamo|attestiamo|visitat[oa]|certify)\b")
_TESTIMONIA_DI_SE = re.compile(r"(?im)^[^\w\n]{0,6}(?:auto)?(?:dichiarazione|certificazione sostitutiva)\b|\bcontratt[oi]\b")   # chi dichiara di se', o due che firmano: chi vuole lui non si sa
_COL_TITOLO = re.compile(r"\b(?i:(?P<t>sig\.?(?:ra|na|a)?\.?|signor[ae]?|signorina|paz(?:iente|\.)|dipendente|lavorat(?:ore|rice)|atleta|assistit[oa]|alunn[oa]|student(?:e|essa)|alliev[oa]|minore|bambin[oa]|mr\.?|mrs\.?|ms\.?)[\s/]{1,4}(?:(?:sig\.?(?:ra|na|a)?\.?|signor[ae]?)[\s/]{1,4})?)"
                          rf"(?P<n>(?:[A-Z]\.\s?|{_CON_LA_MAIUSCOLA} ?)(?:(?:de|di|del|della|dello|dei|degli|lo|la|li|da|dal) )?(?:{_CON_LA_MAIUSCOLA} ?){{0,3}})")
_NOME_FINITO = re.compile(r"\s(?:NECESSITA|RISULTA|HA|E'|È|NAT[OA]|RESIDENTE|CODICE|FISCALE|DEVE|PRESENTA|AFFETT[OA]|FREQUENTA|SI|IN|PER|CHE|Codice|Fiscale|CF|C\.F)(?!\w).{0,80}\Z")   # «UGO BRUNI NECESSITA DI»
_DI_CUI_SI_PARLA = re.compile(r"\b(?:pazient|dipendent|lavorator|lavoratric|atlet|alunn|student|alliev|assistit|minore|bambin|interessat|person|nominativ|figli)")


_NATO = re.compile(rf"\bche\s{{1,3}}(?P<n>{_CON_LA_MAIUSCOLA}(?: {_CON_LA_MAIUSCOLA}){{1,3}}),?\s{{1,3}}nat[oa]\b")   # «Si certifica che Wladimir Kowalski, nato a Varsavia»
_L_HA_FIRMATO = re.compile(r"\bchi\s(?:l['’]\s?|li\s)?(?:h?a\s|hanno\s)?(?:firm|rilasci|scritt|scriv|compil)", _I)


def _di_cui_parla(testo, ruolo: list[str], in_cima: list[str]) -> tuple[str, bool]:
    """In un certificato, la persona che non e' quella scritta in cima: (nome, e' di sicuro quella che vuole lui). ("", False) = non lo dice."""
    testo = str(testo or "")[:20_000].replace("\r\n", "\n")
    if not _E_UN_CERTIFICATO.search(testo):
        chi = _NOME_FINITO.sub("", _certificato(testo)).strip()
        return ("" if any(_lo_stesso(chi, x) for x in in_cima) else chi), False
    trovati, come = [], ""
    for m in itertools.islice(_COL_TITOLO.finditer(testo), 20):
        crudo = _NOME_FINITO.sub("", m["n"].strip()).strip()
        chi = _di_persona(crudo) or crudo
        if chi and not _NON_PERSONA.search(chi) and not any(_lo_stesso(chi, x) for x in (*in_cima, *trovati)):
            trovati.append(chi)
            come = come or liscio(m["t"])
    if not trovati:
        chi = _certificato(testo) or (m["n"] if (m := _NATO.search(testo)) else "")
        chi = _NOME_FINITO.sub("", chi).strip()
        return ("" if any(_lo_stesso(chi, x) for x in in_cima) else chi), False
    detto = " ".join(ruolo)
    return trovati[0], len(trovati) == 1 and all(_lo_stesso(in_cima[0], x) for x in in_cima) and "." not in trovati[0] and len(trovati[0].split()[0]) > 1 and bool(_di_persona(trovati[0])) and " " in trovati[0] and not _TESTIMONIA_DI_SE.search(testo) and (not detto or bool(_DI_CUI_SI_PARLA.search(detto)))


def _lo_stesso(a: str, b: str) -> bool:
    """«Ada Neri» e «NERI ADA MARIA» sono la stessa persona."""
    una, altra = set(liscio(a).split()), set(liscio(b).split())
    return una <= altra or altra <= una


def _persone(testo, ruolo: list[str]) -> list[dict]:
    """Di chi e' quel documento: [{"nome", "ordine", "punti"}], il primo e' quello che si vede meglio."""
    righe, fuori = _righe(testo), []
    etichette = _etichette(righe)
    sole = {k: v for k, v in reversed(etichette) if k in ("cognome", "nome", "surname", "last name", "first name", "nachname", "vorname", "name", "nom", "prenom")}
    c, n = next((sole[k] for k in ("cognome", "surname", "last name", "nachname", "nom") if k in sole), ""), next((sole[k] for k in ("nome", "first name", "vorname", "prenom", "name") if k in sole), "")
    if c and n and all(re.fullmatch(_NOME_DI_PERSONA, p) for p in (c + " " + n).split()) and len((c + n).split()) <= 5 and liscio(c) not in liscio(n):
        fuori.append({"nome": f"{c} {n}", "due": (c, n), "ordine": "cognome", "punti": 6})
    radici = {y for x in ruolo for y in (_radice(x), *_UGUALI.get(_radice(x), "").split())}
    for k, v in etichette:
        suo = bool(radici) and any(p.startswith(r) for p in k.split() for r in radici)
        ordine = "cognome" if re.match(r"cognome\W{0,3}(?:e\W{0,2})?nome|last name,? first|nachname,? vorname", k) else "nome" if re.match(r"nome\W{0,3}(?:e\W{0,2})?cognome|first (?:and|&) last|vorname,? nachname", k) else ""
        if (suo or _ETI_PERSONA.match(k) and not _NON_LUI.search(k)) and sum(bool(_di_persona(p) and any(map(_conosciuto, p.split()))) for p in re.split(r"[,;/&]|\s(?:e|and|und|et|y)\s", v[:300])) > 1:
            return []   # «Alunni: Ada Neri, Ugo Bruni»: un lavoro di gruppo
        if (suo or _ETI_PERSONA.match(k) and not _NON_LUI.search(k)) and (chi := _di_persona(v, True)):
            fuori.append({"nome": chi, "ordine": ordine, "punti": 5 if suo else 4 if ordine else 3})
    for r in righe[:_TESTA]:
        if _RIGA.match(r) and not _CHI_E.match(r):
            continue
        resto = r[m.end():] if (m := _CHI_E.match(r)) else r
        pezzi = [p for p in _A_PEZZI.split(resto[:200]) if p and p.strip()]
        if not pezzi:
            continue
        if len(pezzi) > 1 and "," in resto[:60] and len(pezzi[0].split()) == 1 and _conosciuto(pezzi[1].strip()) and re.fullmatch(_NOME_DI_PERSONA, pezzi[0].strip()) and not _conosciuto(pezzi[0].strip()):   # «Rossi, Anna»
            fuori.append({"nome": f"{pezzi[0].strip()} {pezzi[1].strip()}", "ordine": "cognome", "punti": 2})
            continue
        chi = "" if _NON_PERSONA.search(pezzi[0]) else _di_persona(pezzi[0])
        dopo = resto[resto.find(pezzi[0]) + len(pezzi[0]):][:160]
        altro = bool(m) or any(_CLASSE.fullmatch(p.strip()) or _DOPO_CLASSE.match(p.strip()) for p in pezzi[1:]) or bool(re.search(r"\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|\b\d{1,2}\s{1,2}(?:anni|years)\b|\d{6,}|\bnat[oa]\b|\b(?:tel|cell)\b", dopo))
        if chi and (altro or any(map(_conosciuto, chi.split())) and len(pezzi) == 1 and not _se_ne_parla(chi, str(testo or "")[:20_000])):
            fuori.append({"nome": chi, "ordine": "", "punti": 2 if altro else 1})
    if not fuori:
        fuori = [{"nome": m["n"], "ordine": "", "punti": 2} for m in _OVUNQUE.finditer(str(testo or "")[:20_000])][:3]
    if len(fuori) > 2 and all(x["punti"] == 1 for x in fuori):   # un elenco di persone
        return []
    if radici and not any(x["punti"] == 5 for x in fuori) and any(r.startswith(_DUE_PARTI) for r in radici):   # «il cognome dell'inquilino», e li' dentro c'e' solo il padrone di casa
        return []
    if fuori and (meglio := max(x["punti"] for x in fuori)) < 3 and not _CHI_FIRMA.search(" ".join(ruolo)) and (lui := _di_cui_parla(testo, ruolo, [x["nome"] for x in fuori if x["punti"] == meglio]))[0]:
        fuori.append({"nome": lui[0], "ordine": "", "punti": 3 if lui[1] else meglio})   # «certificato medico … il sig. Ugo Bruni»: e' il suo. Se non e' sicuro: in cima chi firma, e sotto «si certifica che il sig. …»: sono due, e quale vuole l'utente non lo dice un'etichetta. «Il cognome del medico» resta quello in cima
    visti = {}
    for x in sorted(fuori, key=lambda x: -x["punti"]):   # la stessa persona, scritta nei due modi: vale l'etichetta che dice l'ordine
        chiave = tuple(sorted(liscio(x["nome"]).split()))
        visti.setdefault(chiave, x)
    return list(visti.values())


def _classe_di(righe: list[str]) -> list[str]:
    """Le classi scritte in cima, o dove dice «classe»: [«2B»]."""
    dette, sole = [], []
    for r in righe[:40]:
        for m in _DOPO_CLASSE.finditer(r[:300]):
            if x := _CLASSE.match(r, m.end()):
                dette.append(x)
    for r in righe[:_TESTA]:
        for p in _A_PEZZI.split(r[:200]):
            if p and (x := _CLASSE.fullmatch(p.strip(" .()"))) and x["n"][0].isdigit() and x["l"].isupper():
                sole.append(x)
    return list(dict.fromkeys(f"{_ANNI.get(x['n'].lower(), x['n'])}{x['l'].upper()}" for x in dette or sole))


def _bella_classe(v: str, stile: str = "") -> str:
    m = _CLASSE.fullmatch(stile.strip()) if stile else None
    if not m or not re.fullmatch(r"\d[A-Z]{1,4}", v):
        return v
    n = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V"}.get(int(v[0]), v[0]) if m["n"].isupper() and m["n"].isalpha() else v[0]
    return n + m["s"] + (v[1:].lower() if m["l"].islower() else v[1:])


_CON_L_ANNO = re.compile(r"(?<!\d)(?:19|20)\d\d(?!\d)|\d{1,2}[/.-]\d{1,2}[/.-]\d\d(?!\d)")
_QUALE_DATA = {"nascita": r"nat[oa]\b|nascit", "scadenza": r"scad|valid|entro il|fino al", "emissione": r"emess|emission|rilasciat", "consegna": r"consegn", "firma": r"firm|sottoscri", "visita": r"visit|controll", "esame": r"esame|esami|referto|esegui|prelievo", "fattura": r"fattur|emess|\bdel\b", "preventivo": r"preventiv|\bdel\b",
               "birth": r"birth|born", "expiry": r"expir|valid", "invoice": r"invoice|issued"}


# la data di un documento, dalla piu' sicura: «Data: », «Fattura n. 12 del»; «emessa il», «consegnato il»; «Fondi, li' 3 aprile 2026», da sola su una riga
_LA_SUA = re.compile(r"(?:\A|[\s,;(|])(?:data|date|datum|fecha)\b(?![^\d\n]{0,24}\b(?:nascit|scad|pagament|valut|inizi|fine|ritir|birth|due|start|end|geburt|naissance|nacimiento))[^\d\n]{0,30}\Z|"
                     r"\b(?:fattur|ricevut|scontrin|preventiv|verbal|contratt|ordin|bolla|ddt|relazion|document|tem[ai]\b|compit|verific|invoice|receipt|rechnung|factur)[^\n]{0,40}\b(?:del|dell['’]|di|of|vom|du)\s{0,3}\Z", _I)
_FATTO_IL = re.compile(r"\b(?:emess\w|emission\w|rilasciat\w|redatt\w|consegnat\w|eseguit\w|effettuat\w|svolt\w|scritt\w|compilat\w|datat\w|stipulat\w|issued|dated|written|submitted|ausgestellt|émise?)\b[^\d\n]{0,16}\Z", _I)
_UN_POSTO = re.compile(r"(?:(?-i:[A-ZÀ-Ý])[^\W\d_]{0,24}(?:[ '’.-]{1,2}(?:(?:di|del|della|dei|in|sul|nell|a|da)[ '’])?(?-i:[A-ZÀ-Ý])[^\W\d_]{0,24}){0,3}\s{0,2},?\s{1,2})?(?:(?:l[iìí]|add[iìí])['’]?\s{1,2}|(?:il|on|den|le|el)\s{1,2})?(?:(?:luned|marted|mercoled|gioved|venerd)[iìí]['’]?,?\s{1,2}|(?:sabato|domenica),?\s{1,2})?", _I)
_STACCATA = re.compile(r"[^\n]{1,60}[,;|(–—-]\s{0,3}")   # «Samuele Ricci - 2B - 14/12/2026», «2A, 14 dicembre 2026»
_MAI_LEI = re.compile(r"\b(?:nat[oaie]\b|nascit|scad|entro\b|valid|fino al?\b|iscritt|assunt|born\b|birth|due\b|expir|until\b|geboren|fällig)[^\n]{0,40}\Z", _I)
_SE_NON_C_E_ALTRO = re.compile(r"\b(?:pagat|pagament|saldat|valuta|stampat|bonific|paid\b|printed|bezahlt|payé)[^\n]{0,30}\Z", _I)


def date_di(testo, di: list[str] = ()) -> tuple[datetime.date | None, list[datetime.date]]:
    """(la data del documento, quelle fra cui non si sa scegliere). di: «data di nascita» -> [«nascita»]. numeri_in_ordine.data_di guarda i viaggi («dal 3 agosto»): qui conta il giorno del documento."""
    oggi, righe = datetime.date.today(), [(n, r) for n, r in enumerate(_righe(testo)) if _CON_L_ANNO.search(r)]
    date = [(n, r, da, g) for n, r in righe[:80] for da, g, _fine in numeri_in_ordine._date(r, oggi)]
    sola = lambda n, r, da: (_UN_POSTO.fullmatch(r[:da]) or _STACCATA.fullmatch(r[:da])) and len(r) - da < 22 and sum(x[0] == n for x in date) == 1  # noqa: E731
    for x in di:
        come = re.compile(_QUALE_DATA.get(x, re.escape(_radice(x))), _I)
        if sue := sorted({g for _n, r, da, g in date if come.search(liscio(r[max(0, da - 80):da]))}):
            return (sue[0] if len(sue) == 1 else None), sue
        if x in ("nascita", "scadenza", "birth", "expiry"):   # non c'e' scritta: un'altra data non va bene
            return None, []
    date = [(n, r, da, g) for n, r, da, g in date if not _MAI_LEI.search(r[max(0, da - 60):da])]
    buone = [x for x in date if not _SE_NON_C_E_ALTRO.search(x[1][max(0, x[2] - 60):x[2]])] or date
    for scelte in ([g for _n, r, da, g in buone if _LA_SUA.search(r[max(0, da - 80):da])], [g for _n, r, da, g in buone if _FATTO_IL.search(r[max(0, da - 60):da])],
                   [g for n, r, da, g in buone if sola(n, r, da)], [g for n, _r, _da, g in buone if n < _TESTA] if len({g for *_x, g in buone}) > 1 else [], [g for *_x, g in buone]):
        if scelte:
            return (scelte[0] if len({*scelte}) == 1 else None), sorted({*scelte}) if len({*scelte}) > 1 else []
    return None, []


_IL_PERIODO = re.compile(r"\b(?:period|mes[ei]\b|mensilit|competenz|cedolin|bust[ae] paga|retribuzion|month|pay period|abrechnung|monat|mois|riferiment|consum|bolletta d|fattura d)", _I)
_NON_E_IL_PERIODO = re.compile(r"\b(?:pagat|pagament|pagare|scad|emess|emission|stampat|valuta|nat[oa]\b|nascita|assunt|bonific|accredit|paid|due\b|issued|printed|born|bezahlt|payé)", _I)


def mese_di(testo) -> tuple[tuple[int, int] | None, list[tuple[int, int]]]:
    """((anno, mese) di cui parla il documento, quelli fra cui non si sa scegliere). «Periodo di paga: ottobre 2025» vale piu' di «Pagata il 10/11/2025»."""
    del_periodo, libere = [], []
    for r in _righe(testo):
        if coppie := nomi_inventati._coppie(r[:200]):
            davanti = r[:m.start()] if (m := re.search(r"\d|" + "|".join(x for x in _N_MESE if len(x) > 4), liscio(r))) else r
            mesi = {_N_MESE[p] for p in re.findall(r"[a-z]{4,12}", liscio(r)) if p in _N_MESE and p != "marco"}
            if _IL_PERIODO.search(davanti) and not _NON_E_IL_PERIODO.search(davanti):
                del_periodo += sorted(coppie | {(min(coppie)[0], x) for x in mesi})   # «settembre-ottobre 2025»: sono due
            elif not _NON_E_IL_PERIODO.search(davanti):
                libere += sorted(coppie)
    for quali in (del_periodo, libere):
        if quali:
            return (quali[0] if len(set(quali)) == 1 else None), sorted(set(quali)) if len(set(quali)) > 1 else []
    return None, []


_COL_NUMERO = r"(?:n\s?[.°º]{1,2}|nr\.?|num\.|numero|no\.|#|number|nummer)"
_UN_NUMERO = r"(?P<n>[^\W\d_]{0,4}[-/]?\d[\w/.-]{0,17})"
_ALTRI_NUMERI = re.compile(r"telefon|cellular|\btel|\bcell|\bfax|civic|iban|conto|pagin|partita iva|p\.? ?iva|codice fisc|\bcap\b|colli|pezzi|ore\b|giorni|phone|page|account|vat", _I)


def _numero_di(testo, di: list[str]) -> list[str]:
    """I numeri del documento: «Fattura n. 12/2026», «Protocollo: 455». Il telefono no."""
    righe = _righe(testo)
    cosa = [_radice(x) for x in di] or "fattur ricevut preventiv contratt verbal document ordin bolla ddt protocoll pratic polizz invoice receipt rechnung factur scontrin nota".split()
    fuori = []
    for r in righe[:80]:
        for m in re.finditer(rf"\b(?:{'|'.join(map(re.escape, cosa))})\w{{0,8}}\b[^\n\d:]{{0,25}}?(?:{_COL_NUMERO}|:)\s{{0,3}}:?\s{{0,2}}{_UN_NUMERO}", liscio(r), _I):
            fuori.append(r[m.start("n"):m.end("n")] if len(liscio(r)) == len(r) else m["n"])
    if not fuori:
        fuori = [m["n"] for k, v in _etichette(righe) if re.match(r"(?:n\.?|nr\.?|num\.?|numero|number|nummer)\b", k) and not _ALTRI_NUMERI.search(k) and (not di or any(x in k for x in cosa)) and (m := re.match(_UN_NUMERO, v))]
    return list(dict.fromkeys(x.strip("./-") for x in fuori if not re.fullmatch(r"\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}", x)))


_E_UNA_DITTA = re.compile(r"\b(?:s\.?\s?r\.?\s?l\.?\s?s?|s\.?\s?p\.?\s?a|s\.?\s?n\.?\s?c|s\.?\s?a\.?\s?s|soc\.? coop\w*|gmbh|ltd|inc|llc|sarl|s\.?l|lda|& figli|f\.?lli|ditta|studio|officina|farmacia|ferramenta)\b\.?", _I)
_A_CHI = re.compile(r"(?:spett(?:\.?\s?(?:le|li|abile))?|gent(?:\.?\s?(?:mo|ma|le|ilissim\w))?|egr(?:\.|egi\w)?|alla cortese attenzione di|to|bill to|an)\s{0,3}[:.]?\s{1,3}(?=[A-ZÀ-Ý])", _I)


def _voci_di(testo, di: list[str]) -> list[str]:
    """Quello che c'e' scritto accanto all'etichetta con quella parola: «cliente» -> «Edil Nord srl»."""
    righe = _righe(testo)
    trovate, radici = [], [_radice(x) for x in di]
    simili = [y for r in radici for y in _UGUALI.get(r, "").split()]
    for k, v in _etichette(righe):
        parole = [p for p in re.findall(r"[^\W\d_]{3,}", k)]
        proprio, quasi = all(any(p.startswith(r) for p in parole) for r in radici), any(p.startswith(r) for p in parole for r in (*radici[-1:], *simili))
        if (proprio or quasi) and not (re.search(r"\b(?:numero|codice|data|telefono|tel|indirizzo|mail|partita|firma|via|cod)\b", k) and not proprio):
            trovate.append((3 if proprio and len(parole) == len(radici) else 2 if proprio else 1, v))
    if not trovate and any(r in ("client", "destinatari", "customer", "kunde") for r in radici):
        trovate = [(1, r[m.end():]) for r in righe[:20] if (m := _A_CHI.match(r))]
    if not trovate and len(radici) == 1:   # «Comune di Fondi», «Foglio 9, particella 101», «Targa AB123CD»
        come = re.compile(rf"(?<!\w){re.escape(radici[0])}\w{{0,3}}\s{{1,3}}(?:di\s{{1,3}}|del\s{{1,3}}|n\.?\s{{0,2}}|n°\s{{0,2}})?(?P<v>(?-i:[A-ZÀ-Ý])[\w'’&.-]{{1,30}}(?:\s(?-i:[A-ZÀ-Ý])[\w'’&.-]{{0,30}}){{0,4}}|\d[\w/-]{{0,12}})", _I)
        trovate = [(1, m["v"]) for r in righe[:40] for m in [come.search(r)] if m and not _CAMPO.fullmatch(m["v"])]
    if not trovate and any(r in ("fornitor", "ditt", "aziend", "negozi", "supplier", "vendor", "societa", "impres") for r in radici):   # l'intestazione, in cima
        trovate = [(1, r) for r in righe[:4] if _E_UNA_DITTA.search(r) and not _A_CHI.match(r) and not _RIGA.match(r)][:1]
    meglio = max((p for p, _v in trovate), default=0)
    fuori = [" ".join(re.split(r"\s{0,3}(?:[;|(\t]|,(?!\d)|\s[–—-]\s)\s{0,3}", v)[0].split()).strip(" .,:") for p, v in trovate if p == meglio]
    return list({liscio(x): x for x in reversed(fuori) if (len(x) > 1 or x.isdigit()) and len(x) <= 70}.values())[::-1]


# che documento e': la parola con cui comincia una delle prime righe
_GENERE = re.compile(r"[^\w\n]{0,6}(?:(?:oggetto|subject|betreff|objet|asunto)\s{0,2}:\s{0,3})?(?P<g>nota di (?:credito|debito)|nota spese|not[ae] di spesa|fattura|ricevuta|scontrino|preventivo|contratto|verbale|bolletta|bolla|ddt|documento di trasporto|referto|ricetta|certificat[oa]|certificazione unica|attestato|"
                     r"diploma|busta paga|cedolino|estratto conto|polizza|lettera|ordine|offerta|relazione|curriculum|perizia|delega|disdetta|domanda|modulo|autocertificazione|dichiarazione|planimetria|visura|quietanza|comunicazione|circolare|avviso|sollecito|diffida|procura|mandato|garanzia|"
                     r"bilancio|rendiconto|convocazione|autorizzazione|licenza|libretto|passaporto|invoice|credit note|receipt|quotation|quote|contract|agreement|letter|report|certificate|payslip|statement|minutes|rechnung|quittung|vertrag|angebot|brief|bescheinigung|facture|re[cç]u|devis|contrat|"
                     r"attestation|factura|recibo|contrato|presupuesto|fatura|or[cç]amento)(?![^\W_])")


def _tipo_di(testo) -> list[str]:
    """«FATTURA N. 12 DEL…» -> «Fattura»; prima l'etichetta «Tipo documento:». Due diversi fra le prime righe: non si sa."""
    righe = _righe(testo)
    if detti := [v for k, v in _etichette(righe) if re.fullmatch(r"tip(?:o|ologia)(?: (?:di |del )?documento)?|(?:document )?type|dokumenttyp|type de document", k) and len(v) < 40]:
        return list(dict.fromkeys(detti))[:3]
    trovati = [(n, m["g"]) for n, r in enumerate(righe[:_TESTA]) if (m := _GENERE.match(liscio(r)))]
    if trovati and trovati[0][0] < 2:
        trovati = trovati[:1]
    return list(dict.fromkeys(g.upper() if g == "ddt" else g.capitalize() for _n, g in trovati))


def _titolo_di(testo) -> list[str]:
    """Il titolo: dove c'e' scritto «Titolo:», o la prima riga che non e' un nome, una classe o una data."""
    righe = _righe(testo)
    if detti := [v for k, v in _etichette(righe) if re.fullmatch(r"titolo.{0,12}|title|titel|titre", k)]:
        return list(dict.fromkeys(detti))
    for r in righe[:_TESTA]:
        if _RIGA.match(r) or _CHI_E.match(r) or _DOPO_CLASSE.match(r) or _CLASSE.match(r) or _CON_L_ANNO.search(r) or _di_persona(_A_PEZZI.split(r)[0]) and any(map(_conosciuto, r.split()[:3])):
            continue
        return [r.strip(" .«»\"“”")] if len(r) <= 90 and len(r.split()) <= 12 else []
    return []


_SENZA_EURO = re.compile(r"(?im)^[^\w\n]{0,6}(?:total[ei]|importo totale|importo|total amount|total|gesamtbetrag|montant total|importe total)\s{0,3}:\s{0,3}(?P<v>\d{1,3}(?:[.' ]\d{3}){1,3},\d\d|\d{1,7}[.,]\d\d)\s{0,3}$")


def campi(testo, f: dict) -> list[dict]:
    """Per ogni pezzo del nome: {"v": il valore, "fra": [quelli fra cui non si sa scegliere]}. Senza «v» e senza «fra» = in quel documento non c'e'."""
    righe, fuori, ruolo = _righe(testo), [], [y for x in f["pezzi"] if x["che"] in ("cognome", "nome", "persona") for y in x["di"]]
    chi = _persone(testo, ruolo) if any(x["che"] in ("cognome", "nome", "persona") for x in f["pezzi"]) else []
    primi = [x for x in chi if x["punti"] == chi[0]["punti"]] if chi else []
    for x in f["pezzi"]:
        che, uno = x["che"], {}
        if che == "fisso":
            uno = {"v": x["testo"]}
        elif che in ("cognome", "nome", "persona"):
            uno = {"persona": primi[0]} if len(primi) == 1 else {"fra": [y["nome"] for y in primi], "di_chi": True} if primi else {}
        elif che == "classe":
            tutte = _classe_di(righe)
            uno = {"v": tutte[0]} if len(tutte) == 1 else {"fra": tutte} if tutte else {}
        elif che in ("data", "anno"):
            quando, altre = date_di(testo, x["di"])
            anni = {g.year for g in altre}
            uno = {"v": quando} if quando else {"v": altre[0]} if che == "anno" and len(anni) == 1 else {"fra": altre} if altre else {}
        elif che in ("mese", "anno_mese", "mese_anno"):
            quando, altre = mese_di(testo)
            uno = {"v": quando} if quando else {"fra": altre} if altre else {}
        elif che == "importo":
            totale, tutti = numeri_in_ordine.importo_di(testo)
            if not tutti and (senza := {numeri_in_ordine._valore(m["v"]) for m in _SENZA_EURO.finditer(str(testo)[:20_000])}):   # «Totale: 120,50», senza «€»
                totale, tutti = max(senza), sorted(senza)
            uno = {"v": totale} if totale is not None else {"fra": tutti} if tutti else {}
        else:
            tutte = _numero_di(testo, x["di"]) if che == "numero" else _titolo_di(testo) if che == "titolo" else _tipo_di(testo) if che == "tipo" else _voci_di(testo, x["di"])
            uno = {"v": tutte[0]} if len(tutte) == 1 else {"fra": tutte[:6]} if tutte else {}
        fuori.append(uno)
    return fuori


# ---- i nomi di tutta la cartella

_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
# un preventivo in mezzo alle fatture: si riconosce da come comincia, e se l'utente ha detto «le fatture» resta com'e'
_FAMIGLIE = (("fattura", r"fattur(?!azion)\w+|ricevut\w+|scontrin\w+|bollett[ae]\b|boll[ae]\b|ddt\b|invoices?\b|receipts?\b|bills?\b|rechnung\w*|quittung\w*|factur\w*|recib\w*"), ("preventivo", r"preventiv\w+|quotes?\b|quotation|kostenvoranschl\w*|devis\b|presupuest\w*"),
             ("contratto", r"contratt\w*|contracts?\b|vertr[aä]g\w*|contrats?\b"), ("verbale", r"verbal[ei]\b|minutes\b"), ("curriculum", r"curricul\w*|cv\b|resumes?\b|lebensl\w+"), ("busta paga", r"bust[ae] paga|cedolin\w*|payslips?\b|lohnabrechnung\w*"),
             ("certificazione", r"certificazion[ei]\b|attestat\w*|diplom\w*"), ("polizza", r"polizz[ae]\b"), ("tema", r"tem[ai]\b|essays?\b"))
_COMINCIA = re.compile(r"(?m)\A[^\w\n]{0,6}(?:" + "|".join(f"(?P<f{i}>{r})" for i, (_n, r) in enumerate(_FAMIGLIE)) + ")")
# un listino in mezzo alle fatture: una famiglia sua non ce l'ha, ma in cima dice da se' che cos'e' (27/12/2026: rinominato «Edil Nord srl 2026-01-02» come una fattura). Parole poche: un «Avviso di pagamento» e' una bolletta, una «Lettera di assunzione» un contratto
_ALTRA_COSA = re.compile(r"[^\w\n]{0,6}(?P<g>listin[oi]|tariffari[oi]|prezziari[oi]|prezzi(?= (?:20\d\d|di |per |in vigore|validi))|appunt[oi]|note(?= (?:dell|di |sull|per ))|riunione|catalog(?:o|hi)|elenc(?:o|hi)|estratt[oi] conto|circolar[ei]|manual[ei]|istruzioni|"
                         r"offert[ae](?= (?:commercial|n\b|per |di |economic|speciale))|conferm[ae] d['’ ]\s?ordine|ordin[ei](?= (?:di acquist|d['’]acquist|n\b|fornitor))|sched[ae] (?:tecnic|prodott|di sicurezza)\w*|relazion[ei]|sollecit[oi]|riepilog(?:o|hi)|inventari[oi]|rubric(?:a|he)|comput[oi] metric[oi]|"
                         r"informativ[ae]|depliant|brochure|volantin[oi]|garanzi[ae]|price list|promemoria(?! di pagamento))(?![^\W_])(?! (?:per (?:il|la) (?:pagament|lettura)|esperienz))")
_COSA_DI_SICURO = re.compile(r"[^\w\n]{0,6}(?:listin[oi] prezz|elenc(?:o|hi) (?:client|fornitor|material|prodott)|catalog(?:o|hi) prodott|manual[ei] d['’ ])")   # «Listino prezzi 2026 Edil Nord srl» e' un listino; «Listino Bar srl» e' una ditta
_SOLLECITO = re.compile(r"[^\w\n]{0,6}sollecit")
_TITOLO_LIBERO = {i for i, (n, _r) in enumerate(_FAMIGLIE) if n in ("tema", "verbale")}   # un tema puo' intitolarsi «Elenco delle cose che amo», e un verbale «Appunti della riunione»
_LASCIA = re.compile(r"\b(?:tranne|eccetto|esclus[oaie]|a parte|all['’]infuori|non (?:toccare|rinominare|cambiare)|lascia(?:re)?(?: stare| perdere| com['’]\S{1,3})?|senza (?:toccare|rinominare|cambiare)|except|but not|leave|außer|sauf|excepto|menos|exceto)\b(?:[^.;:!?\n]|\.(?=\w)){0,80}|"
                     r"(?:[^.;:!?,\n]|\.(?=\w)){1,60}\s(?:lascial[aeio]|lasciamel[aeio]|non (?:toccarl|rinominarl|cambiarl)[aeio])\b", _I)


def _corto(f) -> str:
    return re.split(r"[\\/]", str(f))[-1].strip()


def _gambo(f) -> tuple[str, str]:
    """(il nome, «.docx»)."""
    m = re.search(r"\.[A-Za-z]\w{1,4}\Z", corto := _corto(f))
    return (corto[:m.start()], m[0]) if m else (corto, "")


def _parole_di(testo) -> set[str]:
    return {str(int(x)) if x.isdigit() and len(x) < 5 else x for x in re.findall(r"[^\W_]+", liscio(str(testo)).replace("'", ""))}


def _parole_del_nome(n) -> set[str]:
    """Le parole e i numeri di un nome, senza badare all'ordine: «Greta_Sorrentino 2A» = «Sorrentino Greta 2A»."""
    return _parole_di(_gambo(n)[0])


def _famiglie(c: str) -> set[int]:
    return {i for i, (_n, r) in enumerate(_FAMIGLIE) if re.search(rf"\b(?:{r})", c)}


def _lasciati(chiesto: str, file: list[str]) -> tuple[set[str], set[int]]:
    """(i file che ha detto di lasciare, i generi di documento da lasciare)."""
    pezzi = " · ".join(liscio(m[0]) for m in _LASCIA.finditer(chiesto))
    return {f for f in file if pezzi and (liscio(f) in pezzi or len(re.findall(r"[^\W_]+", _gambo(f)[0])) > 1 and re.search(rf"(?<!\w){re.escape(liscio(_gambo(f)[0]))}(?!\w)", pezzi))}, _famiglie(pezzi) if pezzi else set()


@functools.lru_cache(maxsize=8)
def _senza_i_lasciati(chiesto: str) -> str:
    """La richiesta senza «tranne i listini» e «i contratti lasciali»: quello che resta e' cio' che vuole rinominare. Si rifa' per ogni file: una volta sola."""
    return liscio(re.sub(r"\b(?:il|lo|la|i|gli|le)\s\w{3,20}\s(?:no|not)\b", " ", _LASCIA.sub(" ", re.sub(r"\bcartell[ae]\s[«\"“]?\w{3,30}[»\"”]?|\bti elenc\w{1,3}|\bappunto\b", " ", chiesto[:2000], flags=re.I)), flags=re.I) + chiesto[2000:])


def _dice_di_essere(testo: str, volute: set[int]) -> bool:
    """Da qualche parte quel foglio dice proprio di essere quello che l'utente ha chiesto: «FATTURA N. 5» a capo, «Documento: Fattura». «Fatturazione minima», o la fattura nominata in una frase, no."""
    parole = "|".join(r for i, (_n, r) in enumerate(_FAMIGLIE) if i in volute)
    nomi = {_FAMIGLIE[i][0] for i in volute}
    for r in _righe(testo)[:60]:
        r = liscio(r)[:200]
        if parole and re.search(rf"(?:\A[^\w\n]{{0,6}}|[:/]\s{{0,3}}|\b(?:e|o|ed)\s)(?!fatturazion|fatturat)(?:{parole})", r) or "certificazione" in nomi and re.search(r"\bsi (?:attesta|certifica)\b", r) or "busta paga" in nomi and "periodo di paga" in r:
            return True
    return False


def _un_altro_genere(chiesto: str, da_lasciare: set[int], testo: str) -> str:
    """«Preventivo n. 12», e l'utente ha detto «le fatture»: la riga che lo dice. Anche «Listino prezzi» e «Appunti della riunione», che in cima dicono da se' di essere un'altra cosa."""
    volute, altro = _famiglie(liscio(chiesto)) - da_lasciare, ""
    for n, r in enumerate(_righe(testo)[:6]):
        if n < 4 and (m := _COMINCIA.match(liscio(r))):
            suo = next(int(k[1:]) for k, v in m.groupdict().items() if v)
            return "" if suo in volute or not volute and suo not in da_lasciare else r[:80]
        if not altro and volute and not volute & _TITOLO_LIBERO and (m := _ALTRA_COSA.match(liscio(r))) and (_COSA_DI_SICURO.match(liscio(r)) or not _RIGA.match(r) and not r.rstrip().endswith((":", ",", ";")) and not _E_UNA_DITTA.search(r)):
            if not re.search(rf"\b{m['g'][:5]}", _senza_i_lasciati(chiesto)) and (_SOLLECITO.match(liscio(r)) or not _dice_di_essere(testo, volute)):
                altro = r[:80]   # un titolo, non «Elenco dei lavori:» in mezzo a una fattura. E se i listini li nomina anche lui («fatture e listini») qui non si decide niente: «tranne i listini» invece li lascia
    return altro   # «Fattura n. 5» una riga sotto vince: li' «Catalogo Verde» e' il nome di chi la manda


def _pulito(v: str) -> str:
    """Quello che in un nome di file ci puo' stare."""
    v = re.sub(r"\s{0,3}[\\/|]\s{0,3}", "-", re.sub(r"[<>\"?*\x00-\x1f]", " ", v))
    return " ".join(re.sub(r"\s{0,3}:\s{0,3}", " - ", v).split())[:70].strip(" .-_,;")


def _soldi(v: float, stile: str) -> str:
    segno = "." if re.search(r"\d\.\d\d(?!\d)", stile) else ","
    cifra = f"{v:.0f}" if v == int(v) and (stile and not re.search(r"[.,]\d\d(?!\d)", stile)) else f"{v:.2f}".replace(".", segno)
    davanti, dietro = re.match(r"\D*", stile)[0], re.search(r"\D*\Z", stile)[0]
    return f"{davanti}{cifra}{dietro}"


def _mese_scritto(quando: tuple[int, int], pezzo: dict, con_l_anno: bool) -> str:
    anno, mese = quando
    stile = pezzo.get("stile")
    if isinstance(stile, tuple):
        return nomi_da_esempio._scrivi((anno, mese, 0), stile)
    if pezzo["che"] == "mese" and (con_l_anno or isinstance(stile, str)):   # «con anno, cliente e mese»: l'anno c'e' gia'
        return _MESI[mese - 1].capitalize() if isinstance(stile, str) and stile[:1].isupper() else _MESI[mese - 1]
    return f"{_MESI[mese - 1]} {anno}" if pezzo["che"] == "mese_anno" else f"{anno}-{mese:02d}"


def _scritto(x: dict, c: dict, due: tuple[str, str] | None, con_l_anno: bool) -> str:
    """Quel pezzo, come va scritto nel nome."""
    che, stile = x["che"], x.get("stile")
    if che in ("cognome", "nome"):
        return _pulito(_bel_nome(due[0 if che == "cognome" else 1], stile or ""))
    if che == "persona":
        tutto = _bel_nome(c["persona"]["nome"])
        if stile and due and len(suo := in_due(stile)) == 1:   # «nome e classe, per esempio Rossi Anna 2B»
            tutto = " ".join(map(_bel_nome, due if liscio(stile).startswith(liscio(suo[0][0])) else due[::-1]))
        return _pulito(tutto)
    if che == "data":
        g = c["v"]
        return nomi_da_esempio._scrivi((g.year, g.month, g.day), stile) if isinstance(stile, tuple) else f"{g:%Y-%m-%d}"
    if che == "anno":
        return str(c["v"].year)
    if che in ("mese", "anno_mese", "mese_anno"):
        return _mese_scritto(c["v"], x, con_l_anno)
    if che == "importo":
        return _soldi(c["v"], stile or "")
    if che == "classe":
        return _bella_classe(c["v"], stile or "")
    v = str(c["v"])
    if che == "tipo":
        return _pulito(v.upper() if stile and len(stile) > 3 and stile.isupper() else v.lower() if stile and stile.islower() else v)
    if che in ("voce", "titolo") and x.get("nomi") and (chi := _di_persona(v, True)) or che == "voce" and v.isupper() and len(v) > 5 and not re.search(r"\d", v) and not (stile and str(stile).isupper()):
        v = _bel_nome(chi) if x.get("nomi") and chi else v.title() if x.get("nomi") or len(v.split()) < 3 else v.capitalize()
    return _pulito(v)


_COSA = {"cognome": "il cognome", "nome": "il nome", "persona": "il nome", "classe": "la classe", "data": "la data", "anno": "l'anno", "mese": "il mese", "anno_mese": "il mese", "mese_anno": "il mese", "numero": "il numero", "importo": "l'importo", "titolo": "il titolo", "tipo": "il tipo di documento"}


def _citato(t) -> str:
    """Parole prese da un documento, dentro a una nota per l'AI."""
    return re.sub(r"[«»\n\r]", '"', str(t))


def _bella(v) -> str:
    return f"{v:%d/%m/%Y}" if isinstance(v, datetime.date) else f"{_MESI[v[1] - 1]} {v[0]}" if isinstance(v, tuple) else f"{v:.2f}".replace(".", ",") if isinstance(v, float) else _citato(v)


_LA_SUA_RIGA = {"cognome": ("cognome", "surname", "last name", "nachname"), "nome": ("nome", "first name", "vorname", "prenom")}


def _c_e_solo(testo: str) -> set[str]:
    """«Cognome: Leoni», e il nome non c'e' da nessuna parte: manca solo quello."""
    ci_sono = {che for k, v in _etichette(_righe(testo)) for che, suoi in _LA_SUA_RIGA.items() if k in suoi and re.fullmatch(rf"{_NOME_DI_PERSONA}(?: {_NOME_DI_PERSONA}){{0,2}}", v)}
    return ci_sono if len(ci_sono) == 1 else set()


def _di_uno(f: dict, testo: str, scelte: dict) -> tuple[str, list[str], list[tuple[str, list]]]:
    """(il nome senza estensione, che cosa manca, [(quale domanda, fra che cosa)]) di un documento."""
    trovati, pezzi, mancano, dubbi, due = campi(testo, f), [], [], [], None
    con_l_anno = any(x["che"] in ("anno", "data") for x in f["pezzi"])
    chi = next((c for x, c in zip(f["pezzi"], trovati) if x["che"] in ("cognome", "nome", "persona")), None)
    if chi and chi.get("fra"):
        if scelte.get("di chi") in chi["fra"]:
            chi = {"persona": {"nome": scelte["di chi"], "ordine": ""}}
        else:
            dubbi.append(("di chi", chi["fra"][:6]))
    if chi and chi.get("persona"):
        modi = in_due(chi["persona"]["nome"], chi["persona"]["ordine"])
        due = modi[0] if len(modi) == 1 else next((m for m in modi if m[0] == scelte.get("cognome")), None)
        if len(modi) > 1 and not due and any(x["che"] in ("cognome", "nome") for x in f["pezzi"]):
            dubbi.append(("cognome", [m[0] for m in modi][:5]))
    a_meta = _c_e_solo(testo) if not (chi or {}).get("persona") and {"cognome", "nome"} <= {x["che"] for x in f["pezzi"]} else set()
    for x, c in zip(f["pezzi"], trovati):
        if x["che"] in ("cognome", "nome", "persona"):
            c = chi if chi and chi.get("persona") else c
            if c.get("persona") and (due or x["che"] == "persona"):
                pezzi.append(_scritto(x, c, due, con_l_anno))
            elif x["che"] not in a_meta and not any(q in ("di chi", "cognome") for q, _fra in dubbi):
                mancano.append(_COSA[x["che"]] + (f" ({x['di'][0]})" if x["di"] else ""))
            continue
        quale = _COSA.get(x["che"]) or liscio(x["detto"])
        if "v" not in c and c.get("fra"):
            if scelte.get(quale) in c["fra"]:
                c = {"v": scelte[quale]}
            else:
                dubbi.append((quale, c["fra"][:6]))
                continue
        if "v" not in c or not (scritto := _scritto(x, c, due, con_l_anno)):
            mancano.append(quale)
            continue
        pezzi.append(scritto)
    if mancano or dubbi:
        return "", mancano, dubbi
    nome = pezzi[0]
    for segno, pezzo in zip([*f["segni"], *[" "] * len(pezzi)], pezzi[1:]):
        nome += (segno or " ") + pezzo
    if f["segni"] and all(s == "_" for s in f["segni"]) or f["ovunque"]:   # «cognome_nome_classe», «i trattini al posto degli spazi»
        nome = nome.replace(" ", f["ovunque"] or "_")
    return _lettere(f, nome).strip(" ."), [], []


def _lettere(f: dict, nome: str) -> str:
    return nome.upper() if f["lettere"] == "su" else nome.lower() if f["lettere"] == "giu" else nome   # «tutto in maiuscolo»


def _eccezione(f: dict, testo: str, senza_nome: bool) -> str:
    """«La tredicesima chiamala 2025-13 busta paga»: vale dove il mese e' «tredicesima», non dove c'e' una riga «Rateo tredicesima»."""
    for e in f["eccezioni"]:
        if not e["cosa"] or not all(_radice(p) in liscio(testo) for p in e["cosa"]):
            continue
        righe = [r for n, r in enumerate(_righe(testo)) if all(_radice(p) in liscio(r) for p in e["cosa"]) and (n < 4 or _IL_PERIODO.search(r))]
        anni, suoi = set(re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", e["nome"])), set(re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", "\n".join(righe) or testo))
        if (righe or senza_nome) and (not anni or not suoi or anni & suoi):
            return e["nome"]
    return ""


# «Solo quelle che mi arrivano, quelle che faccio io lasciale stare» (27/12/2026): in una fattura elettronica si legge chi l'ha fatta, e l'utente e' il cliente di quasi tutte le altre
_LE_MIE_NO = re.compile(r"\b(?:quelle|fatture|solo|soltanto)\b[^.;!?\n]{0,30}\bche (?:mi (?:arriv|mand|fann|invi)\w{1,5}|ricev\w{1,4}|ci (?:arriv|mand)\w{1,5})\b|\bnon (?:toccare |rinominare |cambiare )?(?:quelle|le fatture) (?:che (?:faccio|emetto|mando|ho fatto)|mie|emesse)\b|"
                        r"\b(?:quelle|fatture) (?:che (?:faccio|emetto|mando|ho (?:fatto|emesso))(?: io)?|emesse da me|mie)\b[^.;!?\n]{0,20}\b(?:lascia\w{0,4}|no\b|non )", _I)
_CHI_FA, _CHI_RICEVE = (re.compile(rf"(?m)^{k} \([^)\n]{{1,30}}\): (?P<n>[^\n]{{1,300}})$") for k in ("Fornitore", "Cliente"))
_IL_SUO_NUMERO = re.compile(r"(?m)^[^\n|]{3,60} n\. (?P<n>[^\n]{1,40}?) del \d\d/\d\d/\d{4}$")


def _fatte_da_lui(chiesto: str, testi: dict[str, str]) -> set[str]:
    """Le fatture elettroniche che ha fatto l'utente, quando ha detto di lasciarle stare. Vuoto = non si capisce chi e' lui."""
    if not _LE_MIE_NO.search(chiesto.replace("’", "'")):
        return set()
    chi = lambda m: liscio(p[0]) if m and (p := re.findall(r"P\. IVA \w+|C\.F\. \w+", m["n"])) else liscio(m["n"].split(" - ")[0]) if m else ""  # noqa: E731
    due = {x: (chi(_CHI_FA.search(t[:2000])), chi(_CHI_RICEVE.search(t[:2000]))) for x, t in testi.items() if t.startswith("Fattura elettronica\n")}
    clienti = collections.Counter(c for _f, c in due.values() if c)
    lui, quante = clienti.most_common(1)[0] if clienti else ("", 0)
    return {x for x, (f, _c) in due.items() if f == lui} if quante >= 2 and quante * 2 > len(due) else set()


def _col_suo_numero(f: dict, gruppo: list[str], testi: dict, nome: str) -> dict[str, str]:
    """Due fatture dello stesso fornitore e dello stesso giorno: ognuna col suo numero, che sta scritto dentro."""
    numeri = {x: _pulito(m["n"]) for x in gruppo if testi[x].startswith("Fattura elettronica\n") and len(m_ := list(_IL_SUO_NUMERO.finditer(testi[x][:4000]))) == 1 and (m := m_[0])}
    segno = f["segni"][-1] if f["segni"] and f["segni"][-1].strip() in ("_", "-") and " " not in f["segni"][-1] else " "
    return {x: _lettere(f, f"{nome}{segno}n. {n}" if segno == " " else f"{nome}{segno}n{n}") for x, n in numeri.items()} if len({liscio(n) for n in numeri.values()}) == len(gruppo) else {}


def componi(f: dict, file: list[str], testi: dict[str, str], chiesto="", scelte: dict | None = None) -> dict:
    """{"nomi": {file: nuovo}, "gia": [file che si chiamano gia' cosi'], "restano": {file: (perche', detto)}, "dubbi": [{"file", "quale", "fra"}], "vale": si e' capita almeno meta' dei documenti}."""
    chiesto, scelte = str(chiesto or "")[:6000], scelte or {}
    if _L_HA_FIRMATO.search(chiesto):   # «col cognome di chi ha firmato»: quello in cima, non quello di cui parla
        f = {**f, "pezzi": [{**x, "di": [*x["di"], "firma"]} if x["che"] in ("cognome", "nome", "persona") else x for x in f["pezzi"]]}
    (da_lasciare, generi), senza_esempio = _lasciati(chiesto, file), chiesto
    for parola in (f["esempio"], *(x["testo"] for x in f["pezzi"] if x["che"] == "fisso")):   # «es. FATTURA 2026-03-14 Verdolini», «la parola preventivo» non vogliono dire «le fatture», «i preventivi»
        senza_esempio = senza_esempio.replace(parola, " ") if parola else senza_esempio
    gambi, restano, dubbi, incerti, aggiunte = {}, {}, [], {}, {}
    da_lasciare = da_lasciare | _fatte_da_lui(chiesto, {x: str(testi[x]) for x in file if x in testi})
    for x in file:
        if x in da_lasciare:
            restano[x] = ("detto", "l'ha detto l'utente")
        elif x not in testi:
            if dentro_i_documenti.leggibile(x):
                restano[x] = ("illeggibile", "non si e' potuto leggere")
        elif suo := _un_altro_genere(senza_esempio, generi, testi[x]):
            restano[x] = ("altro", f"e' un'altra cosa: «{_citato(suo)}»")
        else:
            sue = {k[1]: v for k, v in scelte.items() if k[0] == x}
            nome, mancano, forse = _di_uno(f, testi[x], sue)
            if nome and f["da_vedere"]:   # «a quelli firmati aggiungi FIRMATO»
                valgono = [(d, None if not d["pezzi"] else altro_sui_nomi.vale_per(d, testi[x]) if _VALE + f"«{d['frase']}»" not in sue else sue[_VALE + f"«{d['frase']}»"] == "si'") for d in f["da_vedere"]]
                if si := [d for d, v in valgono if v]:
                    aggiunte[x] = si
                    nome, mancano, forse = _di_uno(_con_le_aggiunte(f, si), testi[x], sue)
                if da_chiedere := [(_VALE + f"«{d['frase']}»", d) for d, v in valgono if v is None]:
                    incerti[x] = [q for q, _d in da_chiedere]
                    dubbi += [{"file": x, "quale": q, "fra": ["si'", "no"]} for q, d in da_chiedere if d["pezzi"]]
            if speciale := _eccezione(f, testi[x], not nome):
                gambi[x] = speciale
            elif nome:
                gambi[x] = nome
            elif mancano:
                restano[x] = ("manca", "dentro non c'e' scritto " + ", ".join(dict.fromkeys(mancano)))
            else:
                restano[x] = ("dubbio", "; ".join(f"non si capisce {'di chi e' + chr(39) if q == 'di chi' else 'qual e' + chr(39) + ' il cognome' if q == 'cognome' else 'qual e' + chr(39) + ' ' + q} fra {', '.join('«' + _bella(v) + '»' for v in fra)}" for q, fra in forse))
                dubbi += [{"file": x, "quale": q, "fra": fra} for q, fra in forse]
    letti = [x for x in file if x in testi and restano.get(x, ("",))[0] not in ("detto", "altro")]
    # due temi della stessa ragazza
    uguali: dict[tuple, list[str]] = {}
    for x, g in gambi.items():
        uguali.setdefault((liscio(g), _gambo(x)[1].lower()), []).append(x)
    for gruppo in [g for g in uguali.values() if len(g) > 1]:
        fatti, perche, chiedere = _distinti(f, gruppo, testi, gambi[gruppo[0]], scelte)
        dubbi += chiedere
        for x in gruppo:
            if x in fatti:
                gambi[x] = fatti[x]
            else:
                gambi.pop(x)
                restano[x] = ("vecchio" if fatti and f["doppi"] and f["doppi"]["a"] == "ultimo" else "doppione", perche)
    if incerti and len(incerti) * 2 <= len(gambi):   # di quasi tutti si sa: gli altri si chiedono all'utente
        for x, quali in incerti.items():
            if gambi.pop(x, None):
                aggiunte.pop(x, None)
                restano[x] = ("dubbio", f"non si capisce {quali[0]}")
        incerti = {}
    nomi = {x: g + _gambo(x)[1] for x, g in gambi.items()}
    fermi = {x.lower() for x in file if x not in nomi or nomi[x] == x}
    for x, n in list(nomi.items()):
        if n != x and n.lower() in fermi and n.lower() != x.lower():
            nomi.pop(x)
            restano[x] = ("occupato", f"c'e' gia' un file che si chiama «{n}»")
    gia = [x for x, n in nomi.items() if n == x]
    return {"nomi": {x: n for x, n in nomi.items() if n != x}, "gia": gia, "restano": restano, "dubbi": dubbi, "vale": bool(nomi) and (len(nomi) + sum(k in ("doppione", "occupato", "dubbio", "vecchio") for k, _p in restano.values())) * 2 >= len(letti), "forma": f,
            "da_vedere": [d["frase"] for d in f["da_vedere"]] if incerti else [], "aggiunte": aggiunte}


def _con_le_aggiunte(f: dict, si: list[dict]) -> dict:
    """La forma con in piu' FIRMATO, davanti o in fondo."""
    davanti, fondo = [y for d in si if d["davanti"] for y in d["pezzi"]], [y for d in si if not d["davanti"] for y in d["pezzi"]]
    segno = f["segni"][-1] if f["segni"] and len(set(f["segni"])) == 1 else " "
    return {**f, "pezzi": [*davanti, *f["pezzi"], *fondo], "segni": [segno] * len(davanti) + [*f["segni"]] + [segno] * len(fondo)}


def _in_piu(si: list[dict]) -> set[str]:
    return {p for d in si for y in d["pezzi"] if y["che"] == "fisso" for p in _parole_di(y["testo"])}


def _distinti(f: dict, gruppo: list[str], testi: dict, nome: str, scelte: dict) -> tuple[dict[str, str], str, list[dict]]:
    """({file: nome} con la scritta dell'utente, perche' no, che cosa chiedere): «a quello con la data piu' recente aggiungi bis»."""
    elenco, regola = ", ".join(f"«{x}»" for x in gruppo), f["doppi"]
    if not regola and (coi_numeri := _col_suo_numero(f, gruppo, testi, nome)):
        return coi_numeri, "", []
    if not regola:
        return {}, f"{elenco} prenderebbero lo stesso nome, «{nome}», e l'utente non ha detto come distinguerli", []
    date, chiedere = {}, []
    for x in gruppo:
        quando, altre = date_di(testi[x])
        if not quando and scelte.get((x, "la data del documento")) in altre:
            quando = scelte[(x, "la data del documento")]
        if quando:
            date[x] = quando
        elif altre:
            chiedere.append({"file": x, "quale": "la data del documento", "fra": altre[:6]})
    fila = sorted(date, key=date.get)
    if len(date) < len(gruppo) or len(set(date.values())) < len(date):
        senza = [x for x in gruppo if x not in date]
        if regola["a"] == "ultimo" and (coi_numeri := _col_suo_numero(f, gruppo, testi, nome)):
            return coi_numeri, "", []
        return {}, f"{elenco} prenderebbero lo stesso nome, «{nome}», e " + (f"di {', '.join(f'«{x}»' for x in senza)} non si sa la data" if senza else "hanno la stessa data"), chiedere
    segno = f["segni"][-1] if f["segni"] and f["segni"][-1].strip() in ("_", "-") and " " not in f["segni"][-1] else " "
    con = lambda s: _lettere(f, f"{s}{segno}{nome}" if regola["davanti"] else f"{nome}{segno}{s}")  # noqa: E731
    if regola["a"] == "ultimo":
        return {fila[-1]: nome}, f"e' di prima: l'ultimo e' «{fila[-1]}», del {date[fila[-1]]:%d/%m/%Y}, e vale quello. Questo resta dov'e', col suo nome", []
    if regola["a"] == "tutti":
        s = regola["scritta"]
        return {x: con(f"({n})" if s == "(1)" else chr(64 + n) if s == "A" else str(n)) for n, x in enumerate(fila, 1)}, "", []
    if len(gruppo) > 2:
        return {}, f"{elenco} prenderebbero lo stesso nome, «{nome}»: sono {len(gruppo)}, e l'utente ha detto come distinguerne due", []
    return {fila[0]: nome, fila[1]: con(regola["scritta"])} if regola["a"] == "recente" else {fila[0]: con(regola["scritta"]), fila[1]: nome}, "", []


# ---- quello che le regole non decidono: una domanda chiusa, due volte

_DOMANDA = """Ti do dei documenti, e per ognuno una domanda con le risposte possibili: serve per dare un nome ai file. Scegli guardando solo quello che c'e' scritto.
Se non si capisce scegli «non si capisce»: una risposta sbagliata e' peggio di nessuna. Rispondi con una riga per ogni domanda, «numero: lettera», senza altro."""
# «a quelli firmati aggiungi FIRMATO»: sempre «A) si'  B) no», e al contrario vanno solo i documenti. Con «A) no  B) si'» l'AI rispondeva A lo stesso, per dire si' (otto volte su otto); senza lettere diceva «no» quasi a tutti (26/12/2026)
_VALE = "se vale "   # davanti alla frase dell'utente
_CHE_COSA = {"di chi": "Di chi e' questo documento: chi l'ha scritto, o a chi e' intestato?", "cognome": "Qual e' il cognome?", "la data": "Qual e' la data del documento? (non una scadenza, non il giorno di un altro fatto)",
             "la data del documento": "Qual e' la data del documento? (non una scadenza, non il giorno di un altro fatto)"}


def domanda(dubbi: list[dict], testi: dict[str, str], giro: int = 0) -> list[dict]:
    """Un documento per riga, con le risposte contate. giro 1: le stesse domande al contrario."""
    righe = []
    for n, d in _in_fila(dubbi, giro):
        frase = d["quale"].removeprefix(_VALE) if d["quale"].startswith(_VALE) else ""
        fra = [*(d["fra"][::-1] if giro and not frase else d["fra"])]
        scritto, chiede = (" / ".join(_righe_per(testi.get(d["file"]), frase))[:700], f"L'utente ha detto: {frase}. Questo documento e' uno di quelli?") if frase else (" / ".join(_righe(testi.get(d["file"]))[:9])[:420], _CHE_COSA.get(d["quale"]) or f"Quale va bene per «{d['quale']}»?")
        righe.append(f"{n}. C'e' scritto: «{_citato(scritto)}»\n{chiede} "
                     + "  ".join(f"{chr(65 + i)}) {_bella(v)}" for i, v in enumerate([*fra, "non si capisce"])))
    return [{"role": "system", "content": _DOMANDA}, {"role": "user", "content": "\n\n".join(righe) + f"\n\nAdesso le {len(righe)} righe, «numero: lettera»:"}]


def _righe_per(testo, frase: str) -> list[str]:
    """Le righe che servono per dire se quella frase vale: le prime, le ultime, quelle con una data o con una sua parola («firmati»: «Firma: ____»)."""
    righe, radici = _righe(testo), {_radice(p)[:5] for p in re.findall(r"[^\W\d_]{4,}", liscio(frase))}
    servono = [n for n, r in enumerate(righe) if any(x in liscio(r) for x in radici) or re.search(r"\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4}", r)][:8]
    return [r[:160] for n, r in enumerate(righe) if n < 4 or n in servono or n >= len(righe) - 2]


def _in_fila(dubbi: list[dict], giro: int) -> list[tuple[int, dict]]:
    return list(enumerate(dubbi[::-1] if giro else dubbi, 1))


def risposte(detto, dubbi: list[dict], giro: int = 0) -> dict[tuple[str, str], object]:
    """{(file, quale domanda): la scelta}. Una lettera che non c'e', «non si capisce», o due risposte diverse alla stessa domanda non valgono."""
    fuori, fila = {}, dict(_in_fila(dubbi, giro))
    for r in str(detto or "")[:6000].splitlines()[:200]:
        if (m := re.match(r"[^\w\n]{0,6}(\d{1,2})[^\w\n]{1,6}([A-Ha-h])(?![^\W_])", r)) and (d := fila.get(int(m[1]))):
            fra, n, chiave = [*(d["fra"][::-1] if giro and not d["quale"].startswith(_VALE) else d["fra"])], ord(m[2].upper()) - 65, (d["file"], d["quale"])
            fuori[chiave] = fra[n] if n < len(fra) and fuori.get(chiave, fra[n]) == fra[n] else None
    return {k: v for k, v in fuori.items() if v is not None}


_IL_COGNOME_E = re.compile(r"\bcognome\s{1,3}(?:è|e['’]|sarebbe|=)\s{0,3}[«\"“]?(?P<a>[^\W\d_][\w'’]{1,24}(?: [A-ZÀ-Ý][\w'’]{1,24})?)|(?P<b>[^\W\d_][\w'’]{1,24})[»\"”]?\s{1,3}(?:è|e['’])\s{1,3}il\s{1,3}cognome\b", _I)


def _dall_elenco(stato: dict, dubbi: list[dict]) -> dict:
    """Il cognome sta nell'elenco della classe, gia' letto (1/1/2027)."""
    from . import appello
    fuori = {}
    for d in dubbi:
        if d["quale"] == "cognome" and (suo := appello.il_cognome(stato, d["fra"])) and (v := [x for x in d["fra"] if liscio(str(x)).strip() == suo]):
            fuori[(d["file"], "cognome")] = v[0]
    return fuori


def _dette_da_lui(chiesto: str, dubbi: list[dict]) -> dict:
    """«Il cognome e' Khalil»: l'ha detto l'utente."""
    detti = {liscio(m["a"] or m["b"]) for m in _IL_COGNOME_E.finditer(chiesto)}
    return {(d["file"], "cognome"): suoi[0] for d in dubbi if d["quale"] == "cognome" and len(suoi := [x for x in d["fra"] if any(liscio(x) == y or liscio(x) in y.split() for y in detti)]) == 1}


# ---- la cartella

def dove(esito: dict) -> str:
    """La cartella dei documenti appena letti. "" = sono di piu' cartelle."""
    posti = {str(d.get("dove") or "").replace("\\", "/").rpartition("/")[0] for d in esito.get("documenti") or [] if isinstance(d, dict)}
    return posti.pop() if len(posti) == 1 else ""


def e_solo_questo(chiesto) -> bool:
    """Vuole i nomi, e non anche le cartelle: «classe» per in_ordine.py e' il francese «classer», e i documenti si leggevano a vuoto (26/12/2026)."""
    from . import in_ordine, in_quale_cartella
    c = str(chiesto or "")[:6000]
    return bool(forma(c)) and not in_quale_cartella.vuole(c) and not in_ordine.vuole(re.sub(r"(?i)\bclass[ei]\b", " ", c))


def _li(cartella) -> str:
    return str(cartella or "").replace("\\", "/").strip("/ ").lower()


def _testo(stato: dict, cartella: str, f: str) -> str | None:
    """Che cosa c'e' scritto in quel file di quella cartella: «tema.docx» ci puo' essere in due posti."""
    fine = f"{_li(cartella).rpartition('/')[2]}/{f.lower()}"
    return next((x for d, x in reversed((stato.get("documenti_letti") or {}).items()) if d.replace("\\", "/").lower().endswith(fine)), None)


def i_documenti(stato: dict, chiesto, cartella: str, file: list[str]) -> list[str]:
    """I file di quella cartella che possono prendere il nome da quello che c'e' scritto dentro. Sul Desktop e nei Download, dove c'e' di tutto, solo quelli che si chiamano come una parola della richiesta."""
    foto = dentro_i_documenti.le_foto(stato, chiesto, file)
    if da_un_file.di_tutti(cartella):
        return dentro_i_documenti.quali(chiesto, cartella, file, True, foto)
    doc = [x for x in file if dentro_i_documenti.leggibile(x, foto)]
    return doc if len(doc) <= MASSIMO else []


def da_leggere(stato: dict, chiesto, cartella: str, file: list[str]) -> list[str]:
    return [x for x in i_documenti(stato, chiesto, cartella, file) if _testo(stato, cartella, x) is None]


async def prepara(stato: dict, chiesto, cartella: str, file: list[str], chiedi) -> tuple[str, list]:
    """(la nota con la chiamata pronta, le chiamate da promettere). I documenti sono gia' letti; chiedi(messaggi, gettoni): un'AI svelta, solo per i dubbi."""
    chiesto = str(chiesto or "")[:6000]
    if not (f := forma(chiesto)) or not cartella:
        return "", []
    doc = i_documenti(stato, chiesto, cartella, file)
    testi = {x: t for x in doc if (t := _testo(stato, cartella, x)) is not None}
    scelte, chieste = stato.setdefault("nomi_scelti", {}).setdefault(_li(cartella), {}), stato.setdefault("nomi_chiesti", set())
    fatto = componi(f, file, testi, chiesto, scelte)
    for _giro in range(2):   # di chi e', e poi qual e' il cognome
        scelte.update(_dall_elenco(stato, fatto["dubbi"]))
        scelte.update(_dette_da_lui(chiesto, fatto["dubbi"]))
        nuovi = [d for d in fatto["dubbi"] if (d["file"], d["quale"]) not in scelte and (_li(cartella), d["file"], d["quale"]) not in chieste]
        nuovi = [d for d in nuovi if not (d["quale"] == "di chi" and _E_UN_CERTIFICATO.search(str(testi.get(d["file"]) or "")[:20_000]))]   # in un certificato chi l'ha scritto e a chi e' intestato sono due persone, e la domanda chiede proprio quello: un'AI svelta direbbe il medico. Si chiede all'utente
        vale = [d for d in nuovi if d["quale"].startswith(_VALE)]
        gruppi = [g for g in ([d for d in nuovi if d not in vale][:20], *(vale[i:i + 8] for i in range(0, len(vale) if len(vale) <= 24 else 0, 8))) if g]
        nuovi = [d for g in gruppi for d in g]
        capiti = len(fatto["nomi"]) + len(fatto["gia"]) + len({d["file"] for d in fatto["dubbi"]})
        if nuovi and capiti * 2 >= len(testi):
            chieste |= {(_li(cartella), d["file"], d["quale"]) for d in nuovi}
            dette = await asyncio.gather(*(chiedi(domanda(g, testi, n), 60 + 10 * len(g)) for g in gruppi for n in (0, 1)))
            for g, una, altra in zip(gruppi, dette[::2], dette[1::2]):
                una, altra = risposte(una, g, 0), risposte(altra, g, 1)
                scelte.update({k: v for k, v in una.items() if altra.get(k) == v})
        prima, fatto = fatto, componi(f, file, testi, chiesto, scelte)
        if fatto["dubbi"] == prima["dubbi"]:
            break
    fatto |= {"cartella": cartella, "file": file, "solo": f["solo"] or _solo_alcuni(chiesto, f, fatto, testi), "prima": f["prima"] if f["prima"] and altro_sui_nomi.prima_vederli(estranei._richiesta(stato)) else ""}   # nel «sì, vai» di dopo no
    stato.setdefault("nomi_di_dentro", {})[_li(cartella)] = fatto
    if le_vecchie_restano(chiesto) and (vecchi := {x: p for x, (k, p) in fatto["restano"].items() if k == "vecchio"}):
        stato.setdefault("versioni_vecchie", {})[_li(cartella)] = vecchi
    return pronta(fatto), promesse(fatto) if _e_questa(chiesto, cartella, f) else []


_QUELLA_VECCHIA = re.compile(r"\b(?:vecchi\w{0,2}|altr[aie]|preceden\w{1,3}|doppion\w{1,2}|superat[aoie]|prim[ao] (?:versione|copia|consegna)|old|older|others?|previous)\b|\bpi[uù] (?:vecchi|antic)\w", _I)
_PORTALA_VIA = re.compile(r"\b(?:spost\w{1,8}|mett\w{1,8}|archivi\w{1,6}|port\w{1,6}|butt\w{1,6}|cancell\w{1,6}|elimin\w{1,6}|move|put)\b", _I)


def le_vecchie_restano(chiesto: str) -> bool:
    """«la vecchia lasciala lì dov'è», «le altre non toccarle». Non «i vecchi in Archivio, le foto lasciale dove sono» (1/1/2027)."""
    for frase in _frasi(chiesto):
        pezzi = [x for x in re.split(r"[,:;]|\b(?:e|ma|mentre|and|but)\b", frase) if x.strip()]
        if any(_QUELLA_VECCHIA.search(x) and _PORTALA_VIA.search(re.sub(_LASCIALA_LI, " ", x)) for x in pezzi):
            continue
        if any(_LASCIALA_LI.search(x) and _QUELLA_VECCHIA.search(x) for x in pezzi) or _LASCIALA_LI.search(frase) and _QUELLA_VECCHIA.search(frase) and not _PORTALA_VIA.search(re.sub(_LASCIALA_LI, " ", frase)):
            return True
    return False


# «la vecchia lasciala lì dov'è», «le altre non toccarle»
_LASCIALA_LI = re.compile(r"\b(?:lasci\w{1,9}|rest\w{1,4}|riman\w{1,4})\b[^.;\n]{0,24}\b(?:l[iì]|dov['’]|dove|com['’]|come|stare|ferm\w)|\bnon (?:(?:la|le|li|lo) )?(?:tocc|spost|muov)\w{1,8}|\bleave (?:it|them|the old)\b", _I)


def senza_le_vecchie(stato: dict, a: dict) -> tuple[dict, str, str]:
    """(lo spostamento senza le versioni vecchie, che cosa si e' tolto, il no se erano solo quelle)."""
    vecchie = (stato.get("versioni_vecchie") or {}).get(_li(nomi_da_esempio.cartella(a))) or {}
    file = _lista_di(a.get("file"))
    if vecchie and any("*" in x for x in file):   # «*.docx»: tutti quelli che ci sono, e fra quelli c'e' la vecchia
        ci_sono = (stato.get("nomi_di_dentro") or {}).get(_li(nomi_da_esempio.cartella(a)), {}).get("file") or []
        file = list(dict.fromkeys(y for x in file for y in ([f for f in ci_sono if fnmatch.fnmatch(f.lower(), _corto(x).lower())] or [x] if "*" in x else [x])))
        a = {**a, "file": file} if any(_corto(x).lower() in {v.lower() for v in vecchie} for x in file) else a
    via = [x for x in file if _corto(x).lower() in {v.lower() for v in vecchie}]
    if not via:
        return a, "", ""
    detto = ", ".join(f"«{_corto(x)}»" for x in via) + ": c'e' una versione piu' nuova, e l'utente ha detto di lasciare quella vecchia dov'e'"
    if len(via) == len(file):
        return a, "", f"NON SPOSTATO: {detto}. Vai avanti col resto."
    tenuti = [i for i, x in enumerate(file) if x not in via]
    nomi = _lista_di(a.get("nomi"))
    return {**a, "file": [file[i] for i in tenuti], **({"nomi": [nomi[i] for i in tenuti]} if len(nomi) == len(file) else {})}, f"\n(Non ho spostato {detto}.)", ""


def promesse(fatto: dict) -> list[tuple[str, dict]]:
    """La chiamata che, se non la fa l'AI, la fa l'app. Data intera, e non cercata nel testo: li' in mezzo ci sono parole dei documenti."""
    return [("pc_file_cambia", _chiamata(fatto))] if fatto["vale"] and fatto["nomi"] and not (fatto["solo"] or fatto["da_vedere"] or fatto.get("prima")) else []


_UN_ALTRO_LAVORO = re.compile(r"\b(?:copi[ae]\w{0,3}|duplica\w{0,3}|original[ei]|backup|cop(?:y|ies)|kopie\w?)\b", _I)


def adesso(stato: dict) -> tuple[str, dict] | None:
    """La cartella e' letta e i nomi sono composti: li mette l'app, senza richiederlo all'AI. Provando con un'AI vera (27/12/2026): ha scritto «ecco i nuovi nomi che ho dato», e non aveva rinominato niente."""
    from . import la_vuole_adesso   # solo qui: si appoggia a in_ordine, come questo
    chiesto, detto = estranei.chiesto_da_lui(stato), estranei._richiesta(stato)
    if "pc_file_cambia" not in str(stato.get("nomi_attivi") or "") or not stato.get("nomi_di_dentro") or "rinomina" in (stato.get("fatto_ai_file") or ()) or not forma(chiesto) or not e_solo_questo(chiesto) or _UN_ALTRO_LAVORO.search(chiesto):
        return None
    if estranei.solo_leggere(stato) or la_vuole_adesso.aspetta(stato) or not stato.get("richiesta_intera") and estranei._continua(stato, detto) and not forma(detto) and not la_vuole_adesso._VIA_LIBERA.match(liscio(detto)):
        return None
    for fatto in stato["nomi_di_dentro"].values():
        if (fai := promesse(fatto)) and _e_questa(chiesto, fatto["cartella"], fatto["forma"]) and not fatto.get("messi"):
            fatto["messi"] = True
            return fai[0]
    return None


_DELLA = re.compile(r"\s(?:(?:d(?:i|el|ella|ello|ei|egli|elle|al|alla)|of|from|vom?|der|du|des?)\s{1,3}|dell['’]\s{0,2})(?:(?:classe|mese|anno|ditta|cliente|class|month|year|klasse)\s{1,3}(?:d(?:i|el)\s{1,3})?)?(?P<x>[^\W_][^\s,.;:!?()«»\"]{1,24})", _I)


def _solo_alcuni(chiesto: str, f: dict, fatto: dict, testi: dict) -> bool:
    """«Rinomina i temi della 2B»: ce ne sono anche della 2A, e quali prendere non lo decide questa regola."""
    frase = f["frase"]
    verbo = _FORTE.search(frase)
    pezzo = frase[verbo.end():] if verbo else frase
    primo = min((m.start() for x in f["pezzi"] if x["detto"] and (m := re.search(re.escape(x["detto"]), pezzo))), default=len(pezzo))
    for m in _DELLA.finditer(" " + pezzo[:primo]):
        x, mese = liscio(m["x"]), ""
        if x in _MESI:   # «le fatture di marzo»: dentro c'e' scritto «14/03/2026»
            mese = rf"|\d[/.-]0?{_MESI.index(x) + 1}[/.-](?:\d\d){{1,2}}(?!\d)|\d{{4}}-0?{_MESI.index(x) + 1}(?!\d)"
        quanti = sum(bool(re.search(rf"(?<!\w){re.escape(x)}(?!\w){mese}", liscio(testi.get(n, "") + " " + n))) for n in fatto["nomi"])
        if (0 if mese or re.fullmatch(r"(?:19|20)\d\d", x) else 1) <= quanti < len(fatto["nomi"]):
            return True
    return False


_UNA_CARTELLA = re.compile(r"\b(?:cartell[ae]|folders?|ordner|dossiers?|carpetas?|pastas?)\b[ ,]{1,3}(?:chiamat\w |dei |delle |del |della |degli |di )?[«\"“]?(?P<n>[^\W_][^\s,.;:!?«»\"“”]{1,30}(?: [A-ZÀ-Ý0-9][^\s,.;:!?«»\"“”]{0,30}){0,3})", _I)


def _e_questa(chiesto: str, cartella: str, f: dict) -> bool:
    """E' la cartella dei file da rinominare, e non un'altra che la richiesta nomina per un altro lavoro."""
    if not e_questa(chiesto, cartella):
        return False
    chiesto = _come_a_voce(_COME_NOME.sub("come nome del file ", chiesto))   # la frase e' stata letta cosi'
    nominate, fine = [(m.start(), liscio(m["n"])) for m in _UNA_CARTELLA.finditer(chiesto)], chiesto.find(f["frase"]) + len(f["frase"])
    if len({n for _p, n in nominate}) < 2:
        return True
    ultima = liscio(re.split(r"[\\/]", cartella.rstrip("\\/"))[-1])
    vicina = max((x for x in nominate if x[0] <= fine), default=min(nominate))[1]
    return any(p in ultima for p in re.findall(r"[^\W_]{3,}", vicina))


def _chiamata(fatto: dict, solo: list[str] | None = None) -> dict:
    nomi = {x: n for x, n in fatto["nomi"].items() if solo is None or x in solo}
    return {"azione": "rinomina", "cartella": fatto["cartella"], "file": list(nomi), "nomi": list(nomi.values())}


def _chi_resta(fatto: dict, fatti=()) -> str:
    """Quelli che non cambiano nome, e perche': i dubbi si chiedono all'utente. fatti: quelli che un nome adesso ce l'hanno."""
    fuori, detti = "", []
    restano = {x: v for x, v in fatto["restano"].items() if x not in fatti}
    da_dire = [f"«{x}» ({p})" for x, (k, p) in restano.items() if k not in ("dubbio", "doppione")]
    if da_dire:
        fuori += " Restano col loro nome: " + "; ".join(da_dire[:8]) + (f"; e altri {len(da_dire) - 8}" if len(da_dire) > 8 else "") + "."
    for x, (k, p) in restano.items():
        if k in ("dubbio", "doppione") and (detto := p if k == "doppione" else f"di «{x}» {p}") not in detti:
            detti.append(detto)
    if fatto["forma"]["se_manca"] and any(k == "manca" for k, _p in restano.values()):
        fuori += f" L'utente ha detto «{_citato(fatto['forma']['se_manca'])}»: per quelli a cui manca qualcosa fai cosi', se sono fra quelli che vuole."
    if detti:
        fuori += " Questi non li ho rinominati, e nella risposta chiedi all'utente come li vuole: " + "; ".join(detti[:6]) + "."
    return fuori


def _anche(fatto: dict) -> str:
    """«A quelli firmati aggiungi FIRMATO»: a quali e' andato. Se non si e' riusciti a sapere quali sono, lo vede chi legge."""
    if frasi := [f"«{_citato(x)}»" for x in fatto["da_vedere"][:4]]:
        return f" MA l'utente ha detto anche {', '.join(frasi)}: prima di fare la chiamata aggiungilo tu nei nomi dove va, e il resto del nome lascialo cosi'."
    fuori = []
    for d in fatto["forma"]["da_vedere"][:4]:
        suoi = [f"«{_citato(x)}»" for x, si in fatto["aggiunte"].items() if d in si]
        fuori.append(f"«{_citato(d['frase'])}»: " + (f"l'app l'ha messo a {', '.join(suoi[:12])}" + (f" e altri {len(suoi) - 12}" if len(suoi) > 12 else "") if suoi else "non risulta nessuno"))
    return f" {'; '.join(fuori)}. Dillo all'utente, cosi' controlla." if fuori else ""


def _da_mostrare(fatto: dict) -> str:
    """«Fammi prima vedere come verrebbero»."""
    return (f"L'utente ha detto «{_citato(fatto['prima'])}»: non rinominare adesso. Scrivigli questi, uno per riga, e chiedigli se vanno bene:" + "".join(f"\n- {_citato(x)} → {_citato(n)}" for x, n in fatto["nomi"].items())
            + _anche(fatto).replace("prima di fare la chiamata aggiungilo", "aggiungilo") + _chi_resta(fatto))


def pronta(fatto: dict) -> str:
    """La chiamata coi nomi gia' composti. "" = non si e' capito abbastanza, e si va avanti come prima; o si chiamano gia' cosi'."""
    if not fatto["vale"] or not fatto["nomi"]:
        return ""
    if fatto.get("prima"):
        return f"\n\nI NOMI NUOVI li ha gia' composti l'app, con quello che c'e' scritto dentro a ogni documento ({in_breve(fatto['forma'])}). {_da_mostrare(fatto)}"
    return (f"\n\nI NOMI NUOVI li ha gia' composti l'app, con quello che c'e' scritto dentro a ogni documento ({in_breve(fatto['forma'])}): non cambiarli.{_chi_resta(fatto)}"
            + (" L'utente parla solo di alcuni: togli gli altri." if fatto["solo"] else "") + _anche(fatto) + "\nUna chiamata sola: pc_file_cambia " + json.dumps(_chiamata(fatto), ensure_ascii=False))


# ---- la «rinomina» dell'AI

_UN_INTRUSO = re.compile(r"\b(?:lascial[oaei]|lasciate|non (?:toccar|rinominar|cambiar)l[oaei]|col suo nome|coi loro nomi|non (?:è|e['’]|sono) (?:un['’ao]?|dei|delle|degli)\b|leave (?:it|that|them)|not an? )", _I)


def _lista_di(v) -> list[str]:
    return [str(x) for x in ([v] if isinstance(v, str) else v if isinstance(v, (list, tuple)) else [])]


def serve(stato: dict, a: dict, chiesto) -> str:
    """La cartella di cui bisogna ancora comporre i nomi. "" = gia' fatto, o non e' un lavoro di questi."""
    li = nomi_da_esempio.cartella(a)
    fatto = (stato.get("nomi_di_dentro") or {}).get(_li(li))
    return li if li and forma(chiesto) and (not fatto or bool(_dall_elenco(stato, fatto["dubbi"]))) else ""   # l'elenco coi cognomi l'ha letto dopo


def sistema(stato: dict, a: dict, chiesto="") -> tuple[dict, str, str]:
    """(la chiamata coi nomi dell'app, che cosa si e' fatto, il rifiuto con la chiamata pronta: da promettere con promesse_di)."""
    fatto = (stato.get("nomi_di_dentro") or {}).get(_li(nomi_da_esempio.cartella(a)))
    if not fatto or not (fatto["vale"] or fatto["gia"]) or not forma(chiesto):
        return a, "", ""
    if fatto.get("prima") and fatto["nomi"]:
        return a, "", "NON RINOMINATO: " + _da_mostrare(fatto)
    veri = {liscio(x): x for x in fatto["file"]} | {g: x for x in fatto["file"] if sum(liscio(_gambo(y)[0]) == (g := liscio(_gambo(x)[0])) for y in fatto["file"]) == 1}
    file, nomi = [veri.get(liscio(_corto(x)), _corto(x)) for x in _lista_di(a.get("file"))], _lista_di(a.get("nomi"))
    nostri = {*fatto["nomi"], *fatto["gia"], *fatto["restano"]}
    if file and not any(x in nostri or "*" in x for x in file):
        return a, "", ""
    tutti = not file or any("*" in x for x in file)
    if tutti or len(file) != len(nomi):
        return a, "", _rifiuto(stato, fatto, [], "i nomi devono essere uno per ogni file") if fatto["nomi"] else ""
    sue_parole = {p for frase in (*(d["frase"] for d in fatto["forma"]["da_vedere"]), fatto["forma"]["se_manca"]) for p in _parole_di(frase) if len(p) > 1}
    dette, storti, suoi, tolti = dentro_i_documenti.parole_dette(chiesto) | (sue_parole - dentro_i_documenti._NON_SONO_PAROLE_SUE), [], {}, []
    if fatto["da_vedere"] and fatto["nomi"] and not any(_parole_del_nome(n) & sue_parole - _parole_del_nome(fatto["nomi"].get(x, "")) for x, n in zip(file, nomi)) and "da vedere" not in stato.setdefault("nomi_ripensati", set()):
        stato["nomi_ripensati"].add("da vedere")
        return a, "", (f"NON RINOMINATO ANCORA: i nomi giusti sono questi.{_anche(fatto)} Se non va a nessuno, rifai questa cosi' com'e': pc_file_cambia " + json.dumps(_chiamata(fatto), ensure_ascii=False))
    for x, n in zip(file, nomi):
        giusto, testo = fatto["nomi"].get(x) or (x if x in fatto["gia"] else ""), (_testo(stato, fatto["cartella"], x) or "")
        dentro, sue = _parole_di(testo[:6000]) | _parole_del_nome(x), _parole_del_nome(n)
        in_piu = sue - _parole_del_nome(giusto) if giusto else sue - dentro
        if x not in nostri or giusto and in_piu and in_piu <= dette and any(len(p) > 1 for p in in_piu):   # «quello chiamalo … recupero»: l'ha detto l'utente
            suoi[x] = _con_la_sua(giusto, n, in_piu) if giusto and _parole_del_nome(giusto) <= sue else n
            if fatto["forma"]["da_vedere"] and not fatto["da_vedere"] and in_piu <= _in_piu(fatto["forma"]["da_vedere"]):   # FIRMATO dove non c'e' la firma
                storti.append((x, n))
        elif giusto:
            if not _parole_del_nome(_senza_scritta(giusto, fatto)) - _in_piu(fatto["aggiunte"].get(x, [])) <= sue:
                storti.append((x, n))
            if x not in fatto["gia"]:
                suoi[x] = giusto
        elif in_piu and in_piu <= dette or fatto["restano"][x][0] in ("manca", "illeggibile") and not in_piu and (bool(fatto["forma"]["se_manca"]) or len(sue) >= sum(p["che"] != "fisso" for p in fatto["forma"]["pezzi"]) and not _UN_INTRUSO.search(str(chiesto or ""))):
            suoi[x] = n   # le regole non l'hanno trovato, lei si', e sono parole che li' dentro ci sono
        else:
            tolti.append(x)
    esempio = {p for p in _parole_del_nome(fatto["forma"]["esempio"]) if not p.isdigit()} - {p for n in fatto["nomi"].values() for p in _parole_del_nome(n)} if fatto["forma"]["esempio"] else set()
    if esempio and len(storti) > 1 and len(storti) == sum(x in fatto["nomi"] for x in file) and all(esempio & _parole_del_nome(n) and x in fatto["nomi"] for x, n in storti):   # «tipo Rossi 28-11-2026», e ha scritto Rossi su tutte (27/12/2026): i nomi giusti ci sono gia', non serve rifare la domanda
        storti = []
    chiave = json.dumps(storti, ensure_ascii=False)
    if storti and chiave not in stato.setdefault("nomi_ripensati", set()):
        stato["nomi_ripensati"].add(chiave)
        return a, "", _rifiuto(stato, fatto, storti, "questi non sono i nomi che ci sono scritti dentro ai file")
    if not fatto["solo"]:
        suoi = {**{x: n for x, n in fatto["nomi"].items() if x not in suoi}, **suoi}
    suoi = {x: n for x, n in suoi.items() if x != n}
    if not suoi:
        return a, "", ("NON RINOMINATO: " + ("si chiamano gia' come ha chiesto l'utente." if not tolti else "questi restano col loro nome.") + _chi_resta(fatto) + " Rispondi all'utente.")
    nuova = {**{k: v for k, v in a.items() if k not in ("ordina", "file", "nomi")}, "cartella": fatto["cartella"], "file": list(suoi), "nomi": list(suoi.values())}
    if all(fatto["nomi"].get(x) == n for x, n in suoi.items()):
        stato["nomi_dell_app"] = nuova["nomi"]
    return nuova, f" (I nomi li ha composti l'app con quello che c'e' scritto dentro a ogni file: nella risposta usa questi.{_chi_resta(fatto, suoi)})", ""


def _con_la_sua(giusto: str, n: str, in_piu: set[str]) -> str:
    """«2026-03-14 Edil Nord srl FIRMATO» -> «Edil Nord srl 2026-03-14 FIRMATO»: la parola dell'utente dov'e', e il resto nell'ordine giusto."""
    (gambo, tipo), parti = _gambo(giusto), re.split(r"[\s_-]{1,3}", _gambo(n)[0].strip())
    testa = [*itertools.takewhile(lambda p: _parole_di(p) <= in_piu, parti)]
    coda = [*itertools.takewhile(lambda p: _parole_di(p) <= in_piu, reversed(parti[len(testa):]))][::-1]
    return ("_" if "_" in gambo and " " not in gambo else " ").join([*testa, gambo, *coda]) + tipo if (testa or coda) and _parole_di(" ".join([*testa, *coda])) == in_piu else n


def _senza_scritta(nome: str, fatto: dict) -> str:
    """Il nome senza «bis»: se l'AI non ce l'ha messo e' lo stesso nome, e ce lo mette l'app."""
    regola = fatto["forma"]["doppi"]
    return re.sub(rf"(?i)[\s_-]{{0,3}}{re.escape(regola['scritta'])}(?=\.\w{{2,5}}\Z|\Z)|\A{re.escape(regola['scritta'])}[\s_-]{{1,3}}", "", nome) if regola and regola["scritta"] and regola["a"] != "tutti" else nome


def _rifiuto(stato: dict, fatto: dict, storti: list[tuple[str, str]], perche: str) -> str:
    dentro = lambda x: _citato(" / ".join(_righe(_testo(stato, fatto["cartella"], x))[:4])[:260])  # noqa: E731
    return (f"NON RINOMINATO: {perche}." + "".join(f"\n- «{x}» → «{n}»? Dentro c'e' scritto: «{dentro(x)}»" for x, n in storti[:12])
            + (f"\nI nomi giusti li ha gia' composti l'app ({in_breve(fatto['forma'])}).{_chi_resta(fatto)}{_anche(fatto)}\nFai questa{'' if fatto['da_vedere'] else ", cosi' com'e'"}: pc_file_cambia " + json.dumps(_chiamata(fatto), ensure_ascii=False) if fatto["nomi"]
               else f"\nQuei file si chiamano gia' come ha chiesto l'utente ({in_breve(fatto['forma'])}).{_chi_resta(fatto)} Rispondi all'utente."))


def promesse_di(stato: dict, a: dict) -> list[tuple[str, dict]]:
    return promesse(fatto) if (fatto := (stato.get("nomi_di_dentro") or {}).get(_li(nomi_da_esempio.cartella(a)))) else []


def suoi(stato: dict, a: dict) -> bool:
    """I nomi di quella chiamata li ha composti l'app: le altre guardie non hanno niente da dire."""
    return bool(a.get("nomi")) and a.get("nomi") == stato.get("nomi_dell_app")


def segna(stato: dict, azione: str, esito) -> None:
    """Rinominati, spostati: l'elenco di quella cartella non e' piu' quello."""
    if azione not in ("elenca", "leggi", "cerca") and isinstance(esito, dict) and int(esito.get("quanti") or 0):
        stato.pop("nomi_di_dentro", None)


# ---- l'estensione scritta senza il punto

_UGUALI_DI_TIPO = ({"jpg", "jpeg"}, {"tif", "tiff"}, {"htm", "html"}, {"mpg", "mpeg"})


_ALTRO_TIPO = re.compile(r"\b(?:(?:divent\w+|essere|sia|punto)\s(?:un\s|in\s)?(?:pdf|word|excel|txt|csv|jpe?g|png|docx|xlsx)|estension\w+|formato|convert\w+|trasform\w+|extension|format|umwandel\w*|konvert\w*|in (?:un )?(?:pdf|word|excel|txt|csv|jpe?g|png|docx|xlsx)|to (?:pdf|word|excel|txt|csv|jpe?g|png|docx|xlsx))\b", re.I)
_TIPI_VERI = frozenset("pdf doc docx odt rtf txt md csv xls xlsx xlsm ods ppt pptx jpg jpeg png gif webp heic tif tiff bmp mp3 wav m4a mp4 mov avi mkv zip rar 7z eml msg html htm xml json".split())


def del_suo_tipo(a: dict, chiesto) -> tuple[dict, str]:
    """(la chiamata, la nota). «da pagare.txt» diventava «2026-11-19 - Vetreria Neri - 212,30.pdf»: un testo che si chiama PDF non si apre piu' (1/1/2027). Cambiare nome non cambia il tipo, se l'utente non lo chiede."""
    file, nomi = _lista_di(a.get("file")), _lista_di(a.get("nomi"))
    if a.get("azione") != "rinomina" or len(file) != len(nomi) or not nomi or _ALTRO_TIPO.search(str(chiesto or "")[:6000]):
        return a, ""
    fuori, rimessi, detto = [], [], " ".join(liscio(str(chiesto or "")[:6000]).split())
    for f, n in zip(file, nomi):
        tipo, suo = _gambo(f)[1], re.search(r"\.([A-Za-z0-9]{2,5})\s*\Z", n)
        if tipo[1:].lower() in _TIPI_VERI and suo and suo[1].lower() in _TIPI_VERI and suo[1].lower() != tipo[1:].lower() and not any({suo[1].lower(), tipo[1:].lower()} <= x for x in _UGUALI_DI_TIPO) and " ".join(liscio(n).split()) not in detto and not re.search(rf"\b(?:in|come|divent\w*|mett\w*|to|as)\s[^.\n]{{0,20}}\.{re.escape(suo[1].lower())}\b", detto):   # «rinomina clienti.txt in clienti.csv» (il quinto ricontrollo)
            n = n[:suo.start()].rstrip() + tipo
            rimessi.append(n)
        fuori.append(n)
    return ({**a, "nomi": fuori}, f" (Ho lasciato a ogni file il suo tipo: {', '.join(f'«{x}»' for x in rimessi[:4])}.)") if rimessi else (a, "")


def col_punto(a: dict) -> dict:
    """«Sorrentino Greta 2A docx» su un .docx: il punto s'e' perso, e il file diventava «…2A docx.docx» (26/12/2026). «Guida pdf» su un Word e' un nome."""
    file, nomi = _lista_di(a.get("file")), _lista_di(a.get("nomi"))
    if a.get("azione") != "rinomina" or len(file) != len(nomi) or not nomi:
        return a
    fuori = []
    for f, n in zip(file, nomi):
        gambo, tipo = _gambo(f)
        corti = next((x for x in _UGUALI_DI_TIPO if tipo[1:].lower() in x), {tipo[1:].lower()})
        m = re.search(r"[\s_.-]{1,3}([A-Za-z]\w{1,4})(?:\.\w{2,5})?\s*\Z", n[-40:]) if tipo else None
        if m and m[1].lower() in corti and (m.end(1) == len(n[-40:].rstrip()) or n.rstrip().rpartition(".")[2].lower() in corti) and n[:len(n) - len(n[-40:]) + m.start()].strip() \
                and liscio(re.sub(r"[\s_.-]", " ", gambo)[-len(m[1]) - 1:]) != liscio(" " + m[1]):
            n = n[:len(n) - len(n[-40:]) + m.start()].rstrip() + tipo
        fuori.append(n)
    return {**a, "nomi": fuori} if fuori != nomi else a
