"""«E se siamo in 8?», «e del 50%?», «e a Tokyo?»: la domanda intera, ripresa da quella di prima (1/1/2027).

I conti li fa il programma, ma solo se la domanda e' tutta li': al secondo messaggio su venti diciotto tornavano a farli le AI a mente.
Qui si rimette insieme la frase cambiando una cosa sola. Se non e' chiaro quale, si tace: ci pensa l'AI come prima. Solo regole, niente AI."""
from __future__ import annotations

import re

from .conti_detti import _parola, cifre

LUNGA = 70   # una domanda di seguito e' corta: piu' lunga dice gia' tutto
_ATTACCO = re.compile(r"(?i)\A(?:ok|bene|grazie|perfetto|ah|scusa|allora|jack)?[, ]{0,3}(?:e|ed|ma|invece|e invece|o)\b[, ]{0,2}(?:(?:invece|allora|poi|adesso|ora)\b[, ]{0,2})?")
_SE = re.compile(r"(?i)\A(?:se|qualora|mettiamo che|facciamo|per|con)\b")
_ANCORA = re.compile(r"(?i)\A(?:di nuovo|ancora(?: una(?: volta)?| uno)?|un altro|un'altra(?: volta)?|rifai|rifallo|rilancia|ritira|dammene un altr[oa]|dimmene un altro|un altro numero)\Z")
_A_SORTE = re.compile(r"(?i)\b(?:genera|fa|crea|dammi)\w* (?:una )?password\b|\btesta o croce\b|\ba caso\b|\bdad[oi]\b|\bestrai\b|\bsorteggi\w*|\bmonetina\b|\bpesca una carta\b")
_NUMERO = re.compile(r"(?<![\d.,/:])\d{1,3}(?:\.\d{3})+(?:,\d+)?(?![\d/:])|(?<![\d.,/:])\d+(?:[.,]\d+)?(?![\d/:]|[.,]\d)")
_MESI = "gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre"
_GIORNO = re.compile(rf"(?i)\b(?:il |l')?(?:\d{{1,2}}|primo)°? (?:{_MESI})(?: \d{{4}})?\b")
_FESTE = r"natale|pasqua|pasquetta|capodanno|ferragosto|epifania|befana|carnevale|san valentino|halloween|santo stefano|ognissanti|san silvestro"
_STESSA_COSA = (   # le misure che vogliono dire lo stesso
    ("%", "per cento", "percento"), ("€", "euro"), ("km", "chilometri", "chilometro"), ("kg", "chili", "chilo"), ("g", "grammi", "grammo"), ("litri", "litro", "l"), ("anni", "anno"), ("mesi", "mese"), ("giorni", "giorno"),
    ("ore", "ora"), ("minuti", "minuto"), ("rate", "rata"), ("persone", "persona", "amici"), ("metri", "metro", "m"), ("cm", "centimetri"), ("pagine", "pagina"), ("gradi", "grado"), ("pezzi", "pezzo"), ("fette", "fetta"))
_FAMIGLIA = {n: gruppo[0] for gruppo in _STESSA_COSA for n in gruppo}
_VUOTE = frozenset("e se il lo la i gli le un una di da a in con su per che ne ci si mi ma del della al alla invece fosse fossero sono era ho ha o".split())


def _piano(testo: str) -> str:
    return re.sub(r"\s+", " ", testo.replace("’", "'")).strip().rstrip(" ?!.,")


def _misura(t: str, fine: int) -> str:
    m = re.match(r"\s?(%|€|[a-zà-ù]+)", t[fine:].lower())
    return _FAMIGLIA.get(m[1], "") if m else ""


def _prima_parola(t: str, inizio: int) -> str:
    m = re.search(r"([a-zà-ù']+) ?\Z", t[:inizio].lower())
    return m[1] if m else ""


def _vicine(t: str, inizio: int) -> set[str]:
    """Le radici delle parole piene appena prima del numero, nello stesso pezzo di frase: «siamo in 8» -> {siam}."""
    pezzo = re.split(r"[,.;?!]|\d", t[:inizio].lower())[-1]
    return {p[:4] for p in re.findall(r"[a-zà-ù]+", pezzo)[-3:] if p not in _VUOTE and len(p) > 3}


def _cambia_numero(seguito: str, prima: str) -> str:
    nuovi, vecchi = list(_NUMERO.finditer(seguito)), list(_NUMERO.finditer(prima))
    if len(nuovi) != 1 or not vecchi:
        return ""
    n = nuovi[0]
    resto = re.findall(r"[a-zà-ù]+", (seguito[:n.start()] + " " + seguito[n.end():]).lower())
    misura, radici = _misura(seguito, n.end()), _vicine(seguito, n.start())
    strane = [p for p in resto if p not in _VUOTE and p not in _FAMIGLIA and p[:4] not in prima.lower() and not (p in ("mezza", "mezzo", "quarto") and re.search(r"(?i)\balle\b", prima))]
    if strane:   # parla di una cosa che prima non c'era
        return ""
    if misura:
        buoni = [v for v in vecchi if _misura(prima, v.end()) == misura]
    else:
        buoni = [v for v in vecchi if radici and radici & _vicine(prima, v.start())]
        if not buoni and not radici:
            p = _prima_parola(seguito, n.start())
            buoni = [v for v in vecchi if p in ("di", "alla", "per", "in", "a", "da") and _prima_parola(prima, v.start()) == p] or (vecchi if len(vecchi) == 1 else [])
    if len(buoni) != 1 and (ogni := re.match(r" ?(?:€|euro)? ?((?:al|alla|ogni) \w+|all'anno)", seguito[n.end():].lower())):   # «e 10 al giorno?», «e se fosse 79 all'anno?»
        buoni = [v for v in vecchi if re.match(rf"(?: ?(?:€|euro|[a-zà-ù]{{3,12}}))? ?{re.escape(ogni[1])}\b", prima[v.end():].lower())]
    if len(buoni) != 1 and _prima_parola(seguito, n.start()) == "per":   # «per 4 con 320 g, per 7 quanta?», «e per 9?»
        buoni = [v for v in vecchi if re.search(r"(?i)\bper \Z", prima[:v.start()]) and re.match(r"(?i)(?: persone)?,? quant", prima[v.end():])]
    if len(buoni) != 1:
        return ""
    v = buoni[0]
    coda = prima[v.end():]
    if re.search(r"\b(?:alle|dalle|all'|ore)\s?\Z", prima[:v.start()].lower()):   # «alle 5 e mezza», «e alle otto?»: la mezza era dell'altra ora
        coda = re.sub(r"(?i)\A (?:e (?:mezz[ao]|un quarto|tre quarti|[1-5]?\d)|meno (?:un quarto|[1-5]?\d))\b(?! (?:ore|minuti))", "", coda)
        if q := re.match(r"(?i) (?:e mezz[ao]|e un quarto|e tre quarti|meno un quarto)\b", seguito[n.end():]):
            coda = q[0] + coda
    suo, di_prima = re.match(r"\s?([a-zà-ù]{4,})", seguito[n.end():].lower()), re.match(r"\s?([a-zà-ù]{4,})", coda.lower())
    if suo and di_prima and suo[1] not in prima.lower().split() and suo[1][:-1] != di_prima[1][:-1]:   # «2 cucchiai», «e due cucchiaini?»: cambia anche la cosa contata
        if suo[1][:4] != di_prima[1][:4]:
            return ""
        coda = coda[:di_prima.start(1)] + suo[1] + coda[di_prima.end(1):]
    return prima[:v.start()] + n[0] + coda


_GIORNI = "lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica"
# Le richieste in cui la cosa su cui lavorare e' l'ultima parola: «dividi in sillabe: aquilone», «e farfalla?»
_ULTIMA = re.compile(r"(?i)\A((?:(?:dividi|come si divide)(?:mi)? in sillabe|quante sillabe ha|scrivi(?:mi)? (?:in |col )?(?:codice |alfabeto )?(?:morse|farfallino)|inverti la parola|quant[ei] \w{2,9}(?: ci sono| ha| contiene)? (?:in|nella parola|la parola)|quante (?:lettere|vocali|consonanti) ha|scomponi|come si scrive|lo spelling di|fammi lo spelling di|converti)"
                     r"(?: la parola)?:?) [«\"]?(#?[\wà-ÿ']{2,40})[»\"]?((?: (?:in rgb|al contrario|in sillabe|in morse|in numeri romani))?)\Z")


def _cambia_ora(corpo: str, prima: str) -> str:
    """«E se mi sveglio alle 7:30?»: l'ora con davanti la stessa parola."""
    nuove, vecchie = list(re.finditer(r"(?<!\d)\d{1,2}[:.]\d\d(?!\d)", corpo)), list(re.finditer(r"(?<![\d:.,])\d{1,2}(?:[:.]\d\d)?(?![\d:.,%€]|\s?(?:%|€|euro|ore|minuti|km|kg))", prima))
    if len(nuove) != 1 or len(re.findall(r"\d+", corpo)) != 2:
        return ""
    radici = _vicine(corpo, nuove[0].start()) - {"alle", "dall"}
    buone = [v for v in vecchie if re.search(r"(?i)\b(?:alle|dalle|all'|ore)\s?\Z", prima[:v.start()]) and (not radici or radici & _vicine(prima, v.start()))]
    return prima[:buone[0].start()] + nuove[0][0] + prima[buone[0].end():] if len(buone) == 1 else ""


def _cambia_parola(corpo: str, prima: str) -> str:
    """«e farfalla?», «e venerdì?», «e #00ff00?»."""
    if g := re.fullmatch(rf"(?i)(?:il |la |di |per )?({_GIORNI})(?: prossimo)?", corpo):
        detti = list(re.finditer(rf"(?i)\b(?:{_GIORNI})\b", prima))
        return prima[:detti[0].start()] + g[1] + prima[detti[0].end():] if len(detti) == 1 else ""
    m, p = _ULTIMA.match(prima), re.fullmatch(r"(?i)(?:in |la parola |di |con )?[«\"]?(#?[\wà-ÿ']{2,40})[»\"]?", corpo)
    return f"{m[1]} {p[1]}{m[3]}" if m and p else ""


_OPERAZIONE = re.compile(r"(?i)\A(più|piu|meno|per|diviso(?: per| in)?|[+x×*:/-]) ?(\d[\d.,]*)\Z")


def _una(seguito: str, prima: str) -> str:
    """La domanda intera da una di seguito e quella di prima (gia' intera), "" se non si capisce."""
    t = _piano(seguito)
    if not t or len(t) > LUNGA or "\n" in seguito:
        return ""
    if "password" in prima.lower() and re.fullmatch(r"(?i)(?:falla |ancora |molto |un po' )?più (?:lung[ao]|cort[ao]|sicura|robusta)", t) and (v := re.search(r"\d{1,2}", p := cifre(prima))):
        return p[:v.start()] + str(max(8, min(60, int(v[0]) + (-4 if "cort" in t.lower() else 8)))) + p[v.end():]
    if _ANCORA.match(t):
        return prima if _A_SORTE.search(prima) else ""
    m = _ATTACCO.match(t)
    corpo = t[m.end():].strip() if m else t if _SE.match(t) else ""
    if not corpo or len(corpo) < 1:
        return ""
    corpo, sotto = cifre(corpo), cifre(_piano(prima))
    # «e a Tokyo?», «e a Pasqua?», «e marzo?», «e il 15 aprile?»
    if g := re.fullmatch(_GIORNO.pattern, re.sub(r"(?i)\A(?:al|all'|fino al|per il) ", "", corpo), re.I):
        detti = list(_GIORNO.finditer(sotto))
        return sotto[:detti[0].start()] + ("il " if detti[0][0].lower().startswith("il ") and not g[0].lower().startswith("il ") else "") + g[0] + sotto[detti[0].end():] if len(detti) == 1 else ""
    if re.fullmatch(rf"(?i)(?:a |in |di |quanti ne ha )?(?:{_MESI})(?: \d{{4}})?", corpo) and not _GIORNO.search(sotto):
        detti = list(re.finditer(rf"(?i)\b(?:{_MESI})(?: \d{{4}})?\b", sotto))
        nuovo = re.search(rf"(?i)(?:{_MESI})(?: \d{{4}})?", corpo)[0]
        return sotto[:detti[0].start()] + nuovo + sotto[detti[0].end():] if len(detti) == 1 else ""
    if f := re.fullmatch(rf"(?i)(?:a |al |per )?({_FESTE})", corpo):
        detti = list(re.finditer(rf"(?i)\b(?:{_FESTE})\b", sotto))
        return sotto[:detti[0].start()] + f[1] + sotto[detti[0].end():] if len(detti) == 1 else ""
    if (c := re.fullmatch(r"(?i)(?:a|ad|in) ([a-zà-ù' ]{3,25})", corpo)) and (ora := re.fullmatch(r"(?i)((?:che or[ae] (?:sono|è|sarà|fa)|che fuso orario c'è)(?: adesso| ora)?) (?:a|ad|in) [a-zà-ù' ]{3,25}", sotto)):
        return f"{ora[1]} {corpo.split()[0]} {c[1]}"
    return _cambia_ora(corpo, sotto) or _cambia_numero(corpo, sotto) or _cambia_parola(corpo, _piano(prima))


def _le_domande(history) -> list[str]:
    """Le ultime, intere; "" al posto di quelle lunghe o con un allegato, che non si possono riprendere."""
    return [c if isinstance(c := m.get("content"), str) and len(c) <= 600 and "/media/" not in c else "" for m in list(history or ())[-12:] if m.get("role") == "user"]


def intera(chiesto, history) -> str:
    """«e se siamo in 8?» dopo «siamo in 6 e il conto è 90 euro» -> «siamo in 8 e il conto è 90 euro». "" se non e' di seguito o non e' chiaro."""
    if not isinstance(chiesto, str) or len(chiesto) > LUNGA + 20 or not (dette := _le_domande(history)):
        return ""
    if not (_ATTACCO.match(chiesto.strip()) or _SE.match(chiesto.strip()) or "password" in dette[-1].lower() or _ANCORA.match(_piano(chiesto))):
        return ""
    base = ""
    for d in dette[-4:]:   # «20% di 150», «e di 300?», «e il 30%?»: si riparte dall'ultima intera
        base = (_una(d, base) if base else "") or d
    return _una(chiesto, base)


def conto(chiesto, history) -> str:
    """La domanda su cui fare i conti: quella ricomposta, o com'e'."""
    from . import timer_detto
    nuova = intera(chiesto, history) or operazione(chiesto, history) or foglio(chiesto, history)
    return chiesto if not nuova or timer_detto.chiesto(nuova) else nuova   # «e 10 minuti?» dopo un timer non ne fa partire un altro


def operazione(chiesto, history) -> str:
    """«e diviso 2?» dopo un conto: l'operazione sul risultato appena dato. Il numero e' quello in grassetto nell'ultima risposta di Jack."""
    if not isinstance(chiesto, str) or len(chiesto) > 40:
        return ""
    t = _piano(chiesto)
    m = _ATTACCO.match(t)
    op = _OPERAZIONE.match(cifre(t[m.end():].strip() if m else t))
    ultima = next((x for x in reversed(list(history or ())) if x.get("role") == "assistant"), {}).get("content")
    if not op or not isinstance(ultima, str) or len(ultima) > 200:
        return ""
    grassetti = re.findall(r"\*\*(−|-)?(\d{1,3}(?:\.\d{3})*(?:,\d+)?|\d+(?:,\d+)?)\*\*", ultima)
    if len(grassetti) != 1 or grassetti[0][0] or "circa" in ultima:
        return ""
    return f"quanto fa {grassetti[0][1]} {op[1]} {op[2]}"


_ANCORA_UNO = re.compile(r"(?i)\A(?:ora |adesso |e |ok |grazie |bello |perfetto |poi )*(?:(?:(?:me ne |mi )?(?:fai|dai|prepari|fanne|fammene|dammene|preparane|stampane|ne voglio|ne vorrei)(?: ancora)? )?(?:un altro|un'altra|ancora uno|ancora una|altri|altre)(?: uguale| simile| così| diverso| diversa)?|rifallo|rifalla|ancora)\Z")
_LIVELLO = re.compile(r"(?i)\b(?:più |molto |meno )?(?:difficil[ei]|facil[ei]|medi[oa]|semplic[ei]|tost[oa])\b")
_FALLO = r"(?i)\A(?:(?:e|no|ora|adesso|ok|anzi|scusa|e invece|invece)[, ]{1,2}){0,2}(?:(?:fa(?:llo|lla|nne|mmelo|mmela|mmene|i)|fanne uno|fanne una|lo voglio|la voglio|ne voglio|lo vorrei|mettine|con|facciamo|uno|una|mettilo|mettila) ?){0,2}"


def foglio(chiesto, history) -> str:
    """Dopo un foglio da stampare: «un altro», «uno più difficile», «fanne 30», «a righe», «sui fiori», «da 100 euro». La richiesta intera, solo se ne viene fuori un foglio vero."""
    from . import da_stampare
    if not isinstance(chiesto, str) or len(chiesto) > LUNGA or not (dette := _le_domande(history)) or not dette[-1]:
        return ""
    t = _piano(chiesto)
    prima = ""
    for d in reversed(dette[-4:]):   # «un sudoku», «uno difficile», «un altro»
        if d and (c := da_stampare.chiesto(d)):
            prima = _piano(d)
            break
        if not d or len(d) > LUNGA:
            return ""
    if not prima or c["tipo"] in ("grafico", "dettato"):
        return ""
    dopo = dette[dette.index(next(d for d in reversed(dette) if d and _piano(d) == prima)) + 1:]
    for passo in [*map(_piano, dopo), t]:
        nuova = _ritoccata(passo, prima, c)
        if not nuova:
            return ""   # in mezzo ha chiesto altro: «un altro» non e' piu' un foglio
        prima, c = nuova, da_stampare.chiesto(nuova) or c
    return prima


def _ritoccata(t: str, prima: str, c: dict) -> str:
    from . import da_stampare
    if _ANCORA_UNO.match(t):
        return prima
    resto = re.sub(_FALLO, "", t).strip()
    if not resto or len(resto.split()) > 6 or re.search(r"(?i)\b(?:come|perché|quanto|dove|chi|che|cosa|grazie|color\w+|disegn\w+|foto)\b", resto):
        return ""
    prove = []
    if _LIVELLO.fullmatch(resto):
        duro = bool(re.search(r"(?i)difficil|tost", resto)) != bool(re.search(r"(?i)\bmeno\b", resto))
        prove.append(re.sub(r"\s{2,}", " ", _LIVELLO.sub("", prima)).strip() + (" medio" if re.search(r"(?i)medi", resto) else " difficile" if duro else " facile"))
    if m := re.fullmatch(r"(?i)(?:a |da |di )?(righe|quadretti|puntini|quadri)", resto):
        prove.append(re.sub(r"(?i)\ba (?:righe|quadretti|puntini|quadri)\b(?: (?:da|di) [\w ]{1,12}(?:mm|cm|millimetri|centimetro))?", f"a {m[1]}", prima))
    if re.fullmatch(r"(?i)(?:da|di|a) (?:\d{1,2} ?(?:mm|millimetri)|(?:1|un) ?(?:cm|centimetro)|mezzo centimetro)", resto) and "quadrett" in prima.lower():
        prove.append(re.sub(r"(?i)\b(a quadretti)(?: (?:da|di) (?:\d{1,2} ?(?:mm|cm|millimetri)|un centimetro|mezzo centimetro))?", rf"\1 {resto}", prima))
    if m := re.fullmatch(r"(?i)(?:con |le |solo |di )*(addizioni|sottrazioni|moltiplicazioni|divisioni)", resto):
        prove.append(re.sub(r"(?i)\b(?:addizioni|sottrazioni|moltiplicazioni|divisioni)\b", m[1], prima, count=1))
    if m := re.fullmatch(r"(?i)(?:da |di )?(\d{1,3})(?: (?:euro|€|esercizi|operazioni|parole|etichette|cartelle|fogli|domande|ore|copie))?", cifre(resto)):
        detti = list(_NUMERO.finditer(prima))
        if len(detti) == 1:
            prove.append(prima[:detti[0].start()] + m[1] + prima[detti[0].end():])
        elif c.get("quale") == "esercizi" and detti:
            prove.append(prima[:detti[0].start()] + m[1] + prima[detti[0].end():])
    if (m := re.fullmatch(r"(?i)(?:sui|sugli|sulle|sulla|sul|sull'|a tema|per) ?[\wà-ÿ' ]{3,40}", resto)) and len(resto.split()) <= 4 and not re.search(r"(?i)\b(?:sei|è|e|sono|ho|hai|brav\w+|bell\w+)\b", resto) and c["tipo"] in ("cruciverba", "nascoste"):
        senza = re.sub(r"(?i) (?:sui|sugli|sulle|sulla|sul|sull'|a tema) ?[\wà-ÿ' ]{3,40}\Z", "", prima)
        prove.append(f"{senza} {m[0]}")
    for nuova in prove:
        if (n := da_stampare.chiesto(nuova)) and n["tipo"] == c["tipo"] and n != c:
            return nuova
    return ""
