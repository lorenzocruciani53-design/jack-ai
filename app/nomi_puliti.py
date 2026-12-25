"""«Togli il numero davanti, la scritta DEF in fondo e tutte quelle lineette basse»: i nomi nuovi li fa il codice (25/12/2026).

Provando Jack con un'AI vera: «01_la_sera_sul_lago_DEF.mp3» era diventato «la_sera_sul_lago.mp3», e la risposta diceva che le lineette basse erano sparite. Dalla richiesta si legge che cosa
deve sparire dai nomi (il numero davanti, la data, una parola, le lineette, «copia di», «(1)», gli spazi doppi, il tutto maiuscolo) e che cosa ci va al suo posto.
- pronta: sotto l'elenco della cartella, la chiamata coi nomi gia' fatti;
- sistema: nella chiamata dell'AI i nomi giusti al posto dei suoi, se nei suoi e' rimasto quello che andava tolto o manca un pezzo di titolo;
- manca: sta per dire che ha finito, e in quella cartella ci sono ancora nomi da pulire.
Il numero davanti si toglie una volta sola, e solo se e' quello della serie: «05_7_note_per_anna» diventa «7 note per anna», e «99 lanterne» resta com'e'. Se nella richiesta c'e' anche qualcosa
che qui non si capisce («e metti l'autore in fondo») i nomi li fa l'AI, e si controlla solo che non ci sia rimasto quello che andava tolto. Solo regole."""
from __future__ import annotations

import json
import re
from collections import Counter

from .nomi_da_esempio import _data, nell_elenco

_I = re.IGNORECASE
_DEI_NOMI = re.compile(r"\bnom[ei]\b|\brinomin|\btitol[oi]\b|\bsi chiam|\bfile ?names?\b|\bnames?\b|\brenam|\btitles?\b|\bnamen\b|\bumbenenn|\bnoms?\b|\brenomm|\bnombres?\b|\brenombr|\bnomes\b|\brenome", _I)
# «Non voglio piu' ne' il numero ne' DEF» toglie; «non voglio perdere la data» no.
_NON_VOGLIO = (r"(?:non\s{1,3}(?:voglio|vogliamo|vorrei|ci\s{1,3}dev\w{1,5}|mi\s{1,3}serv\w{1,3}|serv\w{1,3})\b(?!\s{1,3}(?:che\s{1,3})?(?:perd|tocc|cambi|modific|rovin|togl|tolg|tu\b|si\b|altro))|(?:don['’]?t|do\s{1,3}not)\s{1,3}(?:want|need)\b(?!\s{1,3}(?:to|you)\b))")
_TOGLI = re.compile(r"\b(?:" + _NON_VOGLIO + r"|togli\w*|toglier\w*|toglien\w*|leva(?:re|mi|ndo|l[oaie])?|elimin\w*|cancell\w*|rimuov\w*|via|senza(?!\s{1,3}(?:tocc|cambi|perd|modific|rovin|togli|elimin|cancell|spost))|niente|ripuli\w*|puli(?:sci|scimi|re|scil[ie]|ti)|sostitui\w*|rimpiazz\w*|al posto|invece|cambia(?:re|mi|ndo)?|"
                    r"remov\w*|strip\w*|delet\w*|drop|get(?:ting)? rid of|without(?!\s{1,3}(?:touch|chang|los|remov|mov))|no|take (?:out|off|away)|replac\w*|instead|clean\w*|entfern\w*|ohne|weg|ersetz\w*|enl[eè]v\w*|sans|remplac\w*|quit[ae]\w*|sin|reemplaz\w*|tir[ae]\w*|sem|retir\w*)\b", _I)
_BASSA = r"(?:(?:lineett|line|trattin|tratt|stanghett|barrett)\w{0,3}\s{1,3}(?:in\s)?bass\w{0,2}|under ?scores?|unterstrich\w*|sottolineatur\w|sottotratt\w*|tirets? bas|guion(?:es)? bajos?|guiones bajos|subrayados?|sublinhados?|[«\"“'’(]_+[»\"”'’)]|(?<!\w)_(?!\w))"
_SEGNI = (("_", re.compile(_BASSA, _I)), ("-", re.compile(r"\b(?:trattin\w|lineett\w|stanghett\w|dash(?:es)?|hyphens?|bindestrich\w*|tirets?|guion(?:es)?|h[ií]fen\w*)\b(?!\s{1,3}(?:in\s)?bass|\s{1,3}ba[sj])|[«\"“'’(]-[»\"”'’)]", _I)),
          (".", re.compile(r"\b(?:i|dei|quei|tutti i|the)\s{1,3}(?:punt(?:i|ini)|dots|periods)\b|[«\"“'’(]\.[»\"”'’)]", _I)), (" ", re.compile(r"(?:^\W{0,3}|\b(?:gli|degli|tutti gli|the|all)\s{1,3})(?:spazi|spaces)\b(?!\s{1,3}(?:doppi|di troppo|in pi|inutil))", _I)))
_UNO_SPAZIO = re.compile(r"\b(?:un[oa]?|gli|lo|degli|dei|con|with|a|einem?|un|une|um|by|in|to|mit)\s{1,3}(?:spazi\w?|spac\w+|leerzeichen|espac\w+|espa[cç]\w+)\b|\bspazi\b|\bspaces?\b", _I)
_DOPPI = re.compile(r"\b(?:spazi (?:doppi|di troppo|in pi[uù]|inutili)|doppi spazi|(?:double|extra) spaces?)\b", _I)
_NUMERO = re.compile(r"\b(?:numer(?:o|i|ett[oi]|in[oi]|azion[ei])|cifr[ae]|progressiv[oi]|(?:track )?numbers?|numbering|digits?|nummern?|ziffern?|num[ée]ros?|n[úu]meros?|chiffres?)\b(?!\s{1,3}(?:d[ei]\b|del|della|dell|of|di))", _I)
_FRA_PARENTESI = re.compile(r"\(\s?\d{1,2}\s?\)|\bparentes\w*|\bbrackets?\b|\bparenthes\w*|\bklammern?\b|\bpar[ée]nt[eh]\w*", _I)
_COPIA = re.compile(r"\bcopia di\b|\bcopy of\b|\bkopie von\b|\bcopie de\b|(?:scritta|parola|word)\s{1,3}[«\"“'’]?(?:copia|copy)\b|[«\"“'’]\s?-?\s?(?:copia|copy)[»\"”'’]", _I)
_LA_DATA = re.compile(r"\b(?:la|le|quella|quelle|della|the|die|das|una?|no|niente|senza|without)\s{1,3}(?:dat[ae]|dates?|datum|fechas?)\b", _I)
_DAVANTI = re.compile(r"\b(?:davanti|iniziale|inizial[ie]|all['’]?\s?inizio|in testa|prima del|leading|at the (?:start|beginning|front)|in front|am anfang|vorne|au d[ée]but|devant|al (?:principio|inicio)|delante|no in[ií]cio|track number)\b", _I)
_IN_FONDO = re.compile(r"\b(?:in fondo|final[ei]|alla fine|in coda|dopo il|trailing|at the (?:end|back)|am ende|hinten|[àa] la fin|al final|no f(?:im|inal))\b", _I)
_FRA_VIRGOLETTE = re.compile(r"[«\"“„]\s{0,2}([^«»\"“”„\n]{1,60}?)\s{0,2}[»\"”“]")
_SCRITTA = re.compile(r"\b(?:scritt[ae]|parol[ae]|dicitur[ae]|sigl[ae]|suffiss[oi]|prefiss[oi]|word|text|suffix|prefix|tag|wort|mot|palabra|palavra)\s{1,3}(?:the\s)?(?!(?:in|che|al|alla|davanti|finale|iniziale|di|del|at)\b)([^\s,;:.!?«»\"“”]{2,40})", _I)
_TUTTE_GRANDI = re.compile(r"(?<![^\W_])[A-ZÀ-Ý][A-ZÀ-Ý0-9]{1,14}_?(?![^\W])")
_NON_SCRITTE = {"PDF", "MP3", "WAV", "JPG", "JPEG", "PNG", "DOC", "DOCX", "XLS", "XLSX", "TXT", "ZIP", "PC", "USB", "CD", "MP4", "HEIC", "WORD", "EXCEL", "OK", "NO", "E", "ED", "TUTTI", "TUTTE", "TUTTO", "SOLO"}
_MAIUSCOLO = re.compile(r"\bmaiuscol\w*|\b(?:all )?caps\b|\bupper ?case\b|\bgro(?:ß|ss)buchstaben\b|\bmajuscul\w*|\bmay[úu]scul\w*|\bmai[úu]scul\w*", _I)
_MINUSCOLO = re.compile(r"\b(?:in|tutt[oiae]|al)\s{1,3}(?:(?:in|tutt[oi])\s{1,3})?minuscol\w*|\blower ?case\b|\bkleinbuchstaben\b|\bminuscul\w*|\bmin[úu]scul\w*", _I)
_INIZIALE = re.compile(r"\b(?:inizial\w|prima lettera|first letter)\s{1,3}(?:in\s|sia\s|is\s)?(?:maiuscol\w|capital\w*)|\bmaiuscol\w\s{1,3}(?:solo\s)?(?:all['’]\s?inizio|l['’]\s?inizial\w)|\bcapitali[sz]e\b", _I)
# Il resto della frase che non chiede niente di piu'.
_NON_CHIEDE = re.compile(r"\b(?:dev[eo]no?|devono|dovrebbe\w*|vorrei|voglio)\s{1,3}(?:che\s)?(?:resta\w*|rimane\w*|rimanga\w*|resti\w*|solo|soltanto)|\brest[ai]\w*\s{1,3}(?:solo|soltanto|il)|\bsolo (?:il|i|con il|col) (?:titol|nom)|\b(?:il|i|gli) (?:rest[oi]|altr[ie])\b|\bgrazie\b|\bper favore\b|\bpuliti?\b|"
                         r"\bleggibil\w*|\bin ordine\b|\bd(?:ai|al|ei|el) nom[ei]\b|\borrend\w*|\bbrutt\w*|\bonly the (?:title|name)|\bjust the (?:title|name)|\bplease\b|\bthanks\b|\bfrom the (?:file)?\s?names?\b|\bnot? touch|\bnon toccar\w*|\b(?:lascia|lasciali|lasciale)\b", _I)
_ALTRO_DA_FARE = re.compile(r"\b(?:aggiung\w*|mett\w*|scriv\w*|numera\w*|inseri\w*|chiama\w*|rinomin\w*\b[^.;,\n]{0,60}?\b(?:in(?!\s{1,3}(?:modo|(?:tutto\s{1,3})?minuscol|(?:tutto\s{1,3})?maiuscol))|come|con)|add|put|insert|append|prepend|call|name them|number them|f[üu]g\w*|ajout\w*|mets|a[ñn]ad\w*|pon\w*|adicion\w*)\b", _I)
_UNA_COSA = re.compile(r"\b(?:il|lo|la|i|gli|le|un[oa]?|quel\w{0,3}|quest\w|the|that|those|das|den|die|les?|el|los|las|os?|as)\s{1,3}(?!(?:nom[ei]\b(?!\s{1,3}(?:d[ei]l|dell|di)\b)|(?:file|titol[oi]|canzon\w|foto|names?|files?|titles?)\b))[^\W\d_]{3,}|\bl['’]\s?[^\W\d_]{3,}", _I)


# «…ma lascia il numero davanti», «tranne la data»: quello resta. «con la data davanti», «metti l'autore»: e' una cosa in piu', la fa l'AI.
_RESTA = re.compile(r"(?!" + _NON_VOGLIO + r")(?:(?:senza|without)\s{1,3}(?:tocc|cambi|perd|modific|rovin|touch|chang|los)\w*|lasci\w*|tien\w*|manten\w*|mantien\w*|non|keep|leave|tranne|eccetto|salvo|except|don['’]?t|behalt\w*|lass\w*|gard\w*|laiss\w*|dej\w*|deix\w*)\b|[^\n]{0,60}\b(?:lascial\w|tienil\w|mantienil\w|va bene|vanno bene)\b", _I)
_NON_TOGLIERE = re.compile(r"\b(?:non|don['’]?t|do not|never|nicht)\s{1,3}(?:(?:mi|gli|le|li|ci|va|vanno|devi|deve)\s{1,3}){0,2}(?:togl|tolt|lev|elimin|cancell|rimuov|tocc|cambi|perd|modific|remov|delet|strip|drop|touch|chang|entfern)\w*", _I)
# «i nomi hanno i punti al posto degli spazi: sistemali»: cosi' sono adesso, e li vuole al contrario.
_COM_E_ADESSO = re.compile(r"\b(?:hanno|ha|ci sono|c['’]\s?(?:è|e['’])|sono scritt[ie]|have|has|there (?:are|is))\b[^.!?\n]{0,60}$", _I)
_SENZA_SPAZI = re.compile(r"\b(?:senza|niente|no|via|togli\w*|lev\w*|without|remove|strip)\s{1,3}(?:gli\s{1,3}|the\s{1,3}|any\s{1,3}|all\s{1,3})?(?:spazi|spaces)\b(?!\s{1,3}(?:doppi|di troppo|in pi|inutil|davanti|in fondo))", _I)
_TUTTA_LA_PARENTESI = re.compile(r"\b(?:quello|quel che|tutto|ciò|everything|whatever|anything|text|testo)\b[^.!?\n]{0,30}\b(?:parentesi|brackets?|parenthes\w{1,3})\b|\bparentesi\b[^.!?\n]{0,30}\b(?:dentro|contenuto|tutto)\b", _I)
# «Finiscono tutti con _finale_v2: toglilo», «hanno davanti la scritta old: levala».
_FINISCONO = re.compile(r"\b(?:(?P<fine>finisc\w{1,4}|termin\w{1,4}|end)|cominci\w{1,4}|inizi\w{1,4}|start|begin|(?:hanno|have)\s{1,3}(?:tutt[ei]\s{1,3}|all\s{1,3})?(?:davanti|all['’]\s?inizio|(?P<fondo>in fondo|alla fine)))\s{1,3}(?:tutt[ei]\s{1,3}|all\s{1,3})?(?:(?:con|per|with)\s{1,3})?"
                        r"(?:(?:la|il|the)\s{1,3}(?:scritta|parola|prefisso|suffisso|word)\s{1,3})?[«\"“]?(?P<x>[^\s«»\"“”:;,]{2,40})", _I)
_TOGLILO = re.compile(r"(?:toglil|leval|eliminal|cancellal|rimuovil|remove (?:it|them|that)|delete (?:it|them|that)|drop (?:it|that))", _I)
_IN_PIU = re.compile(r"(?:con|with|mit|avec|mett\w*|aggiung\w*|add|put|insert|inseri\w*|scriv\w*)\b", _I)


def _pezzi(frase: str) -> list[str]:
    return [p.strip() for p in re.split(r"[,;:+]|\b(?:e|ed|and|und|et|y|o|n[eé]|poi|then|ma|per[oò]|but|aber|mais|pero)\b", frase) if re.search(r"\w|_|-|\(", p)]


def _dove(testo: str) -> str:
    return "davanti" if _DAVANTI.search(testo) else "fondo" if _IN_FONDO.search(testo) else ""


def regole(chiesto) -> dict | None:
    """Che cosa deve sparire dai nomi, letto dalla richiesta. «tutto»: non c'e' altro da farci. None = non parla di nomi da pulire."""
    testo = str(chiesto or "")[:6000]
    if not _DEI_NOMI.search(testo):
        return None
    lettere = re.findall(r"[^\W\d_]", testo)
    gridato = sum(x.isupper() for x in lettere) * 2 > len(lettere)   # tutta la richiesta in maiuscolo: «NUMERO» non e' una scritta da togliere
    r = {"numero": None, "data": False, "parole": [], "segni": {}, "copia": False, "parentesi": False, "lettere": "", "tutto": True}
    for frase in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý«\"])|\n+", testo):
        # «i file sono in un ordine che non si capisce niente»: quello non toglie niente
        m = next((x for x in _TOGLI.finditer(frase) if not (x[0].lower() in ("niente", "no", "via") and re.search(r"\b(?:non|andat\w|butt\w{1,5}|mand\w{1,4})\b[^.,;:]{0,40}$", frase[:x.start()], _I))), None)
        if not m and not (_MAIUSCOLO.search(frase) or _MINUSCOLO.search(frase)) or not m and not _DEI_NOMI.search(frase):
            continue
        # «gli spazi al posto delle lineette basse», «sostituisci gli underscore con uno spazio»: due segni, uno va via e l'altro prende il suo posto
        al_posto = re.search(r"\b(?:al posto|invece|instead|in place|statt|au lieu|en lugar|em vez)\b\s{0,3}(?:d\w{1,4}|of|the)?", frase, _I)
        con = re.search(r"\b(?:sostitui\w*|rimpiazz\w*|replac\w*|cambia\w*|ersetz\w*|remplac\w*|reemplaz\w*)\b(?P<a>[^.!?\n]{1,80}?)\b(?:con|in|with|by|to|durch|mit|par|por)\b(?P<b>[^,.;!?\n]{1,40})", frase, _I)
        via, resta = (frase[al_posto.end():al_posto.end() + 60], frase[:al_posto.start()] + " " + frase[al_posto.end() + 60:]) if al_posto else (con["a"], con["b"]) if con else ("", "")
        if al_posto and _COM_E_ADESSO.search(frase[:al_posto.start()]) and not _TOGLI.search(frase[:al_posto.start()]):
            via, resta = frase[:al_posto.start()][-80:], frase[al_posto.end():al_posto.end() + 60]
        cambio = {}
        if via:
            for segno, come in _SEGNI:
                if come.search(via):
                    altro = " " if _UNO_SPAZIO.search(resta) else next((s for s, c in _SEGNI if s != segno and c.search(resta)), None)
                    cambio[segno] = " " if altro is None else altro
                    break
        r["segni"].update(cambio)
        spiegati, resta_com_e, da = 0, False, m.start() if m else 0
        if (x := _NON_TOGLIERE.search(frase)) and x.start() < da < x.end():   # «non togliere il numero davanti, togli solo DEF»
            da = x.start()
        if m and _TOGLILO.match(frase, m.start()) and (x := _FINISCONO.search(frase[:m.start()][-160:])):
            r["parole"].append((x["x"].strip("_-. "), "fondo" if x["fine"] or x["fondo"] else "davanti"))
            spiegati += 1
        for pezzo in _pezzi(frase[da:]):
            capito = False
            if " " in r["segni"] and re.match(r"(?:con|with)\b", pezzo, _I) and (segno := next((s for s, c in _SEGNI[:2] if c.search(pezzo)), "")):   # «senza spazi, con i trattini bassi»
                r["segni"][" "] = segno
                r["tutto"] = r["tutto"] or r.pop("senza_segno", False)
                continue
            if _RESTA.match(pezzo) or resta_com_e and not _TOGLI.search(pezzo):
                resta_com_e = True
                continue
            resta_com_e = False
            if _IN_PIU.match(pezzo) and not (al_posto or _UNO_SPAZIO.search(pezzo) or _NON_CHIEDE.search(pezzo)):
                r["tutto"] = False
                continue
            if _DOPPI.search(pezzo):
                capito = True
            elif _SENZA_SPAZI.search(pezzo) and " " not in r["segni"] and not cambio:   # che cosa ci va al loro posto non l'ha detto: lo decide l'AI
                r["segni"][" "], capito = "_", True
                r["senza_segno"], r["tutto"] = r["tutto"], False
            for segno, come in _SEGNI[:3]:
                if come.search(pezzo):
                    capito = True
                    if segno not in r["segni"] and not (cambio and segno in cambio.values()):
                        r["segni"][segno] = " "
            if _TUTTA_LA_PARENTESI.search(pezzo):
                r["parentesi"], capito = "tutto", True
            elif _FRA_PARENTESI.search(pezzo):
                r["parentesi"] = capito = True
            elif _NUMERO.search(pezzo):
                r["numero"], capito = _dove(pezzo) or "davanti", True
            if (_LA_DATA.search(pezzo) and not _ALTRO_DA_FARE.search(pezzo)) or re.match(r"(?:le )?date?\b", pezzo, _I):
                r["data"] = capito = True
            if _COPIA.search(pezzo):
                r["copia"] = capito = True
            if _INIZIALE.search(pezzo):
                r["lettere"], capito = "iniziale", True
            elif _MINUSCOLO.search(pezzo):
                r["lettere"], capito = "basso", True
            elif _MAIUSCOLO.search(pezzo):
                r["lettere"], capito = r["lettere"] or "frase", True
            dette = [x for x in _FRA_VIRGOLETTE.findall(pezzo) if re.search(r"\w", x)] or [x for x in _SCRITTA.findall(pezzo) if not _COPIA.search(pezzo)] or ([] if gridato else [x for x in _TUTTE_GRANDI.findall(pezzo) if x.strip("_") not in _NON_SCRITTE])
            for x in dette:
                if not re.fullmatch(r"(?i)\s?-?\s?(?:copia|copy)(?: di| of)?|\(\d+\)", x) and not re.search(r"\.[a-z]\w{1,4}$", x):
                    r["parole"].append((x.strip().strip("_").strip(), _dove(pezzo)))
                    capito = True
            if capito:
                spiegati += 1
            elif _UNA_COSA.search(pezzo) and not _NON_CHIEDE.search(pezzo) and not (_UNO_SPAZIO.search(pezzo) and r["segni"]):
                r["tutto"] = False
        resto = re.sub(r"\bmett\w*\s{1,3}(?:ci\s)?(?:uno|gli|lo)\s{1,3}spazi\w*|\bput\w*\s{1,3}(?:an?\s)?spaces?", " ", frase, flags=_I) if r["segni"] else frase
        if spiegati and _ALTRO_DA_FARE.search(resto):
            r["tutto"] = False
    c_e = r["numero"] or r["data"] or r["parole"] or r["segni"] or r["copia"] or r["parentesi"] or r["lettere"]
    for frase in re.split(r"(?<=[.!?])\s+|\n+", testo) if c_e else ():   # un'altra frase, un altro cambio: «Poi mettici davanti l'anno»
        if not _TOGLI.search(frase) and _ALTRO_DA_FARE.search(frase) and re.search(r"\b(?:davanti|in fondo|nel nome|nei nomi|in front|at the (?:start|end))\b", frase, _I):
            r["tutto"] = False
    r.pop("senza_segno", None)
    return r if c_e else None


_FINALE = re.compile(r"\.[A-Za-z]\w{1,4}$")
_SERIE = re.compile(r"^\s*(?P<n>\d{1,4})(?P<s>\s?[-_.)\]]+\s?|\s+)(?=[^\W_]|[«(\"'])")


def _gambo(nome: str) -> str:
    return _FINALE.sub("", nome.strip())


def _senza_copia(gambo: str, r: dict) -> str:
    if r["parentesi"] == "tutto":
        gambo = re.sub(r"\s?[(\[][^()\[\]]{0,80}[)\]]", "", gambo)
    if r["copia"]:
        gambo = re.sub(r"(?i)^(?:(?:copia|copy|kopie|copie|c[oó]pia)(?:\s\(\d{1,3}\))?\s(?:di|of|von|de)\s){1,5}", "", gambo)
        gambo = re.sub(r"(?i)[\s_-]{0,4}(?<![^\W_])(?:copia|copy|kopie|copie|c[oó]pia)(?:\s?\(\d{1,3}\))?$", "", gambo)
    return re.sub(r"(?:\s?\(\d{1,3}\)){1,4}$", "", gambo) if r["parentesi"] or r["copia"] else gambo


def serie(file: list[str], r: dict) -> str:
    """Il segno dopo il numero della serie: «01_», «01 - ». Fra tanti file conta quello che hanno in tanti: «99 lanterne», da solo fra titoli senza numero, e' un titolo. "" = non c'e' una serie."""
    trovati = [(m["s"].strip() or " ", m["n"]) for f in file if (m := _SERIE.match(_senza_copia(_gambo(f), r))) and not (d := _data(_gambo(f))) or m and d and d[0] > m.end()]
    if not trovati:
        return ""
    segno, quanti = Counter(s for s, _n in trovati).most_common(1)[0]
    con_zero = any(n.startswith("0") for s, n in trovati if s == segno)
    return segno if len(file) == 1 or con_zero or quanti >= 2 and quanti * 2 >= len(file) else ""


def pulito(nome: str, r: dict, segno: str = "") -> str:
    """Il nome come lo vuole l'utente, col suo .mp3. Se non c'e' niente da togliere e' lo stesso. segno: quello della serie di tutti i file (serie)."""
    finale = m[0] if (m := _FINALE.search(nome)) else ""
    com_era = gambo = nome[:len(nome) - len(finale)] if finale else nome
    gambo = _senza_copia(gambo, r)
    if r["data"] and (d := _data(gambo)):
        gambo = f"{gambo[:d[0]].rstrip(' -_.,')}{'_' if '_' in gambo and ' ' not in gambo else ' '}{gambo[d[1]:].lstrip(' -_.,')}".strip(" -_.,")
    if r["numero"] == "davanti" and segno and (m := _SERIE.match(gambo)) and (m["s"].strip() or " ") == segno:
        gambo = gambo[m.end():]   # una volta sola: «05_7_note_per_anna» si chiama «7 note per anna»
    elif r["numero"] == "fondo" and (m := re.search(r"(?<=\w)[-_ (]{1,6}\d{1,4}\)?$", gambo)):
        gambo = gambo[:m.start()]
    for parola, dove in r["parole"]:
        come = r"(?<![^\W_])" + r"[\s_-]+".join(re.escape(x) for x in re.split(r"[\s_-]+", parola) if x) + r"(?![^\W_])"
        come = rf"[\s_.-]{{0,6}}{come}[\s_.-]{{0,6}}$" if dove == "fondo" else rf"^[\s_.-]{{0,6}}{come}[\s_.-]{{0,6}}" if dove == "davanti" else come
        gambo = re.sub(come, "" if dove else " ", gambo, flags=_I)
    segni = dict(r["segni"])
    if "-" in segni and "_" not in segni and "_" in gambo and "-" not in gambo:   # «le lineette», e sono tutte basse
        segni = {"_": segni["-"]}
    for via, al_posto in segni.items():
        gambo = gambo.replace(via, al_posto)
    if gambo != com_era:
        gambo = re.sub(r"\s{2,}", " ", gambo).strip(" ").strip("_").strip(" ")
        gambo = re.sub(r"^[\s.,_-]+(?=\w)|(?<=\w)[\s,_-]+$", "", gambo)
    if r["lettere"] == "basso":
        gambo = gambo.lower()
    elif r["lettere"] == "iniziale" or r["lettere"] == "frase" and gambo.isupper():
        gambo = (gambo.lower() if gambo.isupper() else gambo)
        gambo = gambo[:1].upper() + gambo[1:]
    return gambo + finale if re.search(r"[^\W_]", gambo) else nome


def _uguali(a: str, b: str) -> bool:
    """La stessa cosa, a parte le maiuscole: «La sera sul lago» va bene anche se di partenza era minuscolo."""
    return " ".join(a.split()).lower() == " ".join(b.split()).lower()


def in_breve(r: dict) -> str:
    """«via il numero davanti, via «DEF» in fondo, uno spazio al posto di «_»»."""
    dove = {"davanti": " davanti", "fondo": " in fondo", "": ""}
    pezzi = [f"via il numero{dove[r['numero']]}" if r["numero"] else "", "via la data" if r["data"] else "", *(f"via «{p}»{dove[d]}" for p, d in r["parole"]), "via «copia di»" if r["copia"] else "", "via quello fra parentesi" if r["parentesi"] == "tutto" else "via «(1)»" if r["parentesi"] else "",
             *(f"{ {' ': 'uno spazio', '': 'niente'}.get(b, f'«{b}»') } al posto di «{a}»" for a, b in r["segni"].items()), {"frase": "non piu' tutto maiuscolo", "basso": "tutto minuscolo", "iniziale": "l'iniziale maiuscola", "": ""}[r["lettere"]]]
    return ", ".join(p for p in pezzi if p)


def _nuovi(file: list[str], r: dict, gia=()) -> tuple[list[tuple[str, str]], list[str]]:
    """(le coppie da rinominare, i nomi che finirebbero uguali a un altro)."""
    segno = serie([f for f in file if f.lower() not in gia], r)
    coppie = [(f, n) for f in file if f.lower() not in gia and (n := pulito(f, r, segno)) != f]
    fissi = {f.lower() for f in file} - {f.lower() for f, _ in coppie}
    quanti = Counter(n.lower() for _, n in coppie)
    scontri = [n for _, n in coppie if quanti[n.lower()] > 1 or n.lower() in fissi]
    return [(f, n) for f, n in coppie if n not in scontri], list(dict.fromkeys(scontri))


# «Nel foglio soci togli i trattini dai nomi»: li' i nomi sono di persone, e i file non c'entrano.
_DENTRO_A_UNO = re.compile(r"\b(?:nel(?:la|l['’])?|dal(?:la|l['’])?|dentro(?: al| alla| il| la)?|in|in the|from the)\s{0,3}(?:foglio|colonna|documento|elenco|lista|testo|file|tabella|registro|rubrica|sheet|column|document|list|table|text)\b|\b\w{1,60}\.(?:xlsx?|csv|docx?|txt|ods|odt)\b", _I)
_NOMI_DI_FILE = re.compile(r"\bnom[ei]\b|\brinomin|\brenam|\bnames?\b|\bfile ?names?\b|\bumbenenn|\brenomm|\brenombr|\brenome|\btitol[oi]\b(?=[^.!?\n]{0,40}\b(?:file|foto|canzon|registrazion|mp3|brani|video|pdf))", _I)


# «Togli OLD_ dai nomi delle cartelle», «rinomina le cartelle dei clienti»: i file che ci sono in mezzo restano come sono.
_CARTELLE = re.compile(r"\bnom[ei]\s{1,3}(?:a |di )?(?:delle|alle|tutte le|di tutte le)\s{1,3}(?:sotto)?cartelle\b|(?<!elle )\b(?:sotto)?cartelle\b[^.!?\n:]{0,40}\b(?:si chiam|hanno (?:tutte )?(?:davanti|in fondo)|(?:nel nome|dal nome|dai nomi)\b(?!\s{1,3}d))|\brinomin\w{0,4}\s{1,3}(?:tutte\s)?le\s{1,3}(?:sotto)?cartelle\b|"
                       r"\b(?:sub)?folders?['’]? names?\b|\bnames? of (?:the|all|all the|my) (?:sub)?folders\b|\brename (?:all )?(?:the |my )?(?:sub)?folders\b|\bordnernamen\b|\bnoms? des dossiers\b|\bnombres? de las carpetas\b|\bnomes? das pastas\b", _I)


def _dell_elenco(testo_elenco: str, chiesto) -> tuple[str, list[str]]:
    """(la cartella, i nomi di cui parla la richiesta): i file, o le cartelle se parla di quelle."""
    cartella, file = nell_elenco(testo_elenco)
    if not _CARTELLE.search(str(chiesto or "")[:6000]):
        return cartella, file
    return cartella, re.findall(r"(?m)^- ([^\n/]{1,200})/(?: \(|$)", str(testo_elenco or ""))


def pronta(stato: dict, chiesto, testo_elenco: str) -> str:
    """Sotto l'elenco della cartella: la chiamata coi nomi nuovi gia' fatti. "" = non e' questo il caso."""
    r = regole(chiesto) if _NOMI_DI_FILE.search(str(chiesto or "")[:6000]) and not _DENTRO_A_UNO.search(str(chiesto or "")[:6000]) else None
    cartella, file = _dell_elenco(testo_elenco, chiesto)
    if not r or not cartella or not file:
        return ""
    stato["nomi_visti"] = {"cartella": cartella, "file": list(file)}
    coppie, scontri = _nuovi(file, r, stato.get("nomi_fatti") or ())
    if not coppie or not r["tutto"]:
        return ""
    return (f"\nI NOMI NUOVI li ha gia' fatti l'app, come li vuole l'utente ({in_breve(r)}): {len(coppie)} nomi, gli altri {len(file) - len(coppie)} restano come sono. Una chiamata sola: pc_file_cambia "
            + json.dumps({"azione": "rinomina", "cartella": cartella, "file": [f for f, _ in coppie], "nomi": [n for _, n in coppie]}, ensure_ascii=False)
            + (f"\nPiu' file finirebbero col nome {', '.join(f'«{n}»' for n in scontri[:4])}: per quelli chiedi all'utente come li vuole." if scontri else ""))


def _solo(f) -> str:
    return re.split(r"[\\/]", str(f))[-1]


_TUTTI = re.compile(r"\bnomi\b|\btutt[ie]\b|\bogni\b|\b(?:i|gli|le|dei|delle|ai) (?:file|foto|canzoni|registrazioni|documenti|brani|titoli|video|pdf)\b|\bnames\b|\ball\b|\bevery\b|\bthe (?:files|songs|photos|titles)\b|\bnamen\b|\bnoms\b|\bnombres\b|\bnomes\b", _I)


# «Togli i numeri vecchi e rinumerali 1, 2, 3»: il primo e' ancora l'1, e va bene cosi'.
_NUMERI_NUOVI = re.compile(r"\b(?:ri)?numera\w*|\bnuov\w{1,2}\s{1,3}numer|\bnumer\w{1,2}\s{1,3}nuov|\b0?1\s?,\s?0?2\s?,\s?0?3|\bin ordine\b|\b(?:re)?number (?:them|the)\b|\bnew numbers?\b|\bin order\b", _I)


def vuole_l_elenco(a: dict, chiesto) -> bool:
    """Per fare i nomi di tutti serve sapere che file ci sono: «*», nessun file, o solo qualcuno quando l'utente parlava di tutti."""
    r = regole(chiesto)
    file = [a["file"]] if isinstance(a.get("file"), str) else [str(x) for x in a.get("file") or []]
    return bool(r) and r["tutto"] and (not file or any(re.search(r"[*?]", f) for f in file) or bool(_TUTTI.search(str(chiesto))))


def sistema(stato: dict, chiesto, a: dict, elenco: str = "") -> tuple[dict, str, str]:
    """(la chiamata coi nomi giusti, la riga da aggiungere al risultato, il rifiuto)."""
    r = regole(chiesto)
    file = [a["file"]] if isinstance(a.get("file"), str) else [str(x) for x in a.get("file") or []]
    nomi = [a["nomi"]] if isinstance(a.get("nomi"), str) else [str(x) for x in a.get("nomi") or []]
    if not r:
        return a, "", ""
    cartella, qui = _dell_elenco(elenco, chiesto)
    gia, jolly = stato.get("nomi_fatti") or set(), not file or any(re.search(r"[*?]", f) for f in file)
    detti = {_solo(f).lower(): n for f, n in zip(file, nomi)} if len(file) == len(nomi) and not jolly else {}
    if r["tutto"]:
        tutti = qui if qui and (jolly or _TUTTI.search(str(chiesto)) and {_solo(f).lower() for f in file} & {f.lower() for f in qui}) else [] if jolly else [_solo(f) for f in file]
        coppie, scontri = _nuovi(tutti, r, gia)
        if not tutti or not coppie:
            return a, "", ""
        fatte = [(f, detti[f.lower()] + (_FINALE.search(n)[0] if _FINALE.search(n) and not _FINALE.search(detti[f.lower()]) else "") if f.lower() in detti and _uguali(_gambo(detti[f.lower()]), _gambo(n)) else n) for f, n in coppie]
        dove = {_solo(f).lower(): f for f in file} if not (cartella and tutti is qui) else {}
        nuova = {**{k: v for k, v in a.items() if k != "ordina"}, "file": [dove.get(f.lower(), f) for f, _ in fatte], "nomi": [n for _, n in fatte], **({"cartella": cartella} if cartella and tutti is qui else {})}
        cambiati = [n for f, n in fatte if f.lower() not in detti or not _uguali(_gambo(detti[f.lower()]), _gambo(n))]
        nota = (f"\n(I nomi li ha fatti l'app, come li vuole l'utente: {in_breve(r)}." + (f" I tuoi non andavano bene: per esempio «{cambiati[0]}»." if detti else "") + f" Sono tutti e {len(fatte)}: il lavoro dei nomi e' finito, non rifarlo.)") if cambiati else ""
        if scontri:
            nota += f"\n(Piu' file finirebbero col nome {', '.join(f'«{n}»' for n in scontri[:4])}: quelli li ho lasciati come sono. Chiedi all'utente come li vuole.)"
        return nuova, nota, ""
    restano = []   # c'e' anche altro da fare, e i nomi li fa l'AI: qui si guarda solo che non ci sia rimasto quello che andava tolto
    segno = serie(qui or [_solo(f) for f in file], r) if not jolly else ""
    for f, n in detti.items():
        base = pulito(next((x for x in (_solo(y) for y in file) if x.lower() == f), f), r, segno)
        ancora = [s for s in r["segni"] if s in _gambo(n) and s not in r["segni"].values() and not (s == "." and re.search(r"\d\.\d", n))]
        ancora += [p for p, _d in r["parole"] if re.search(rf"(?<![^\W_]){re.escape(p)}(?![^\W_])", _gambo(n), _I)]
        if segno and r["numero"] == "davanti" and not _NUMERI_NUOVI.search(str(chiesto)) and (vecchio := _SERIE.match(f)) and (nuovo := _SERIE.match(n)) and vecchio["n"] == nuovo["n"]:
            ancora.append(f"il numero {nuovo['n']} davanti")
        if ancora:
            restano.append(f"«{n}» ha ancora {', '.join('degli spazi' if x == ' ' else x if x.startswith('il ') else f'«{x}»' for x in dict.fromkeys(ancora))} (senza: «{base}»)")
    stato["nomi_fermati"] = stato.get("nomi_fermati", 0) + bool(restano)
    if not restano or stato["nomi_fermati"] > 2:   # gliel'abbiamo detto due volte: forse ha capito male il programma
        return a, "", ""
    return a, "", (f"NON RINOMINATO: nei nomi nuovi e' rimasto quello che l'utente vuole togliere ({in_breve(r)}): {'; '.join(restano[:8])}. Rifai la stessa chiamata coi nomi giusti: parti da quelli senza, e aggiungi il resto che ha chiesto.")


def segna(stato: dict, azione: str, a: dict, esito: dict) -> None:
    """I nomi di adesso, dopo una rinomina riuscita: quelli fatti qui non si puliscono due volte («7 note per anna» perderebbe il 7)."""
    if azione == "annulla":
        stato.pop("nomi_fatti", None), stato.pop("nomi_visti", None)
    visti = stato.get("nomi_visti")
    if azione != "rinomina" or not int(esito.get("quanti") or 0) or not isinstance(a.get("file"), list) or not isinstance(a.get("nomi"), list) or len(a["file"]) != len(a["nomi"]):
        return
    vecchi = {_solo(f).lower(): str(n) for f, n in zip(a["file"], a["nomi"])}
    fatti = [str(x) for x in esito.get("file") or []]
    stato.setdefault("nomi_fatti", set()).update(x.lower() for x in fatti)
    if visti:
        visti["file"] = [f for f in visti["file"] if f.lower() not in vecchi] + fatti


def manca(stato: dict, risposta, chiesto) -> str:
    """Sta per dire che ha finito, e nella cartella ci sono ancora nomi col numero, le lineette o la scritta che andavano tolti. "" = va bene."""
    visti, r = stato.get("nomi_visti"), regole(chiesto)
    if not visti or not r or not r["tutto"] or stato.get("nomi_detto", 0) >= 2 or not isinstance(risposta, str) or not risposta.strip():
        return ""
    coppie, _scontri = _nuovi(visti["file"], r, stato.get("nomi_fatti") or ())
    if not coppie:
        return ""
    stato["nomi_detto"] = stato.get("nomi_detto", 0) + 1
    return (f"(Controllo automatico di Jack, non dell'utente) In {visti['cartella']} {'c e ancora un nome' if len(coppie) == 1 else f'ci sono ancora {len(coppie)} nomi'} da pulire ({in_breve(r)}): ".replace("c e ancora", "c'e' ancora") + ", ".join(f"«{f}»" for f, _ in coppie[:6])
            + ". Falli adesso, in una chiamata: pc_file_cambia " + json.dumps({"azione": "rinomina", "cartella": visti["cartella"], "file": [f for f, _ in coppie], "nomi": [n for _, n in coppie]}, ensure_ascii=False)
            + ". Poi rispondi all'utente, senza nominare questo controllo.")
