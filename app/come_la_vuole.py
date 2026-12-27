"""«Il codice utenza deve avere 8 cifre»: il valore scritto come lo vuole la pagina lo calcola l'app (25/12/2026).

Provando Jack con un'AI vera: «Il codice deve avere 8 cifre, se e' piu' corto aggiungi degli zeri davanti», e nel campo c'era 55120. L'AI ha scritto 000055120: sono nove. La pagina l'ha rifiutato, e da li' ha
provato a cambiare il giorno, le note, tutto tranne quello: quattro invii a vuoto, e la richiesta mai partita.
Contare le cifre, togliere gli spazi, girare una data o mettere le maiuscole non e' un ragionamento: qui, dalle parole della pagina e dai campi com'erano, esce il valore giusto, gia' dentro alla chiamata.

solo_il_no: «I posti non sono ancora prenotati.» dice che non e' partito, non che manca un'altra cosa.
Niente AI, e in piu' lingue. Quando la regola non si capisce, o il valore non ci sta, non si propone niente."""
from __future__ import annotations

import datetime
import re

from . import date_campo, pc_pagina

_I = re.IGNORECASE
_NUMERI = {p: n for n, pp in enumerate(("", "", "due two zwei deux dos dois duas", "tre three drei trois tres", "quattro four vier quatre cuatro quatro", "cinque five funf cinq cinco", "sei six sechs seis", "sette seven sieben sept siete sete",
                                        "otto eight acht huit ocho oito", "nove nine neun neuf nueve", "dieci ten zehn dix diez dez", "undici eleven elf onze once", "dodici twelve zwolf douze doce doze", "tredici thirteen dreizehn treize trece treze",
                                        "quattordici fourteen vierzehn quatorze catorce catorze", "quindici fifteen funfzehn quinze quince", "sedici sixteen sechzehn seize")) for p in pp.split()}
_CIFRE = r"(?:cifre|digits?|ziffern|stellen|chiffres|d[ii]gitos|cijfers|cyfr|siffror|cifras)"
_QUANTE = re.compile(rf"\b(\d{{1,2}}|{'|'.join(_NUMERI)})(?:\s(?:sole|caratteri|numeri))?[\s-]{_CIFRE}\b")
_ZERI = re.compile(r"\bzer[oi]s?\b|\bzeroes\b|\bnull(?:en)?\b|\bceros?\b|\bnul(?:len)?\b")
_SOLO_CIFRE = re.compile(rf"\b(?:sol[eoai]|soltanto|solamente|only|just|nur|seulement|uniquement|apenas|somente|so)\s(?:(?:le|i|the|os|as|las|los|des|les|con|in|with|mit|em|en)\s){{0,2}}(?:{_CIFRE}|numeri|numbers|zahlen|numeros|nombres)\b|"
                         rf"\b(?:{_CIFRE}|numeri|numbers|zahlen|numeros)\s(?:only|soltanto|solamente|uniquement|apenas)\b")
_SENZA_SPAZI = re.compile(r"\b(?:senza|no|niente|togli\w*|without|remove|ohne|keine|sans|sin|sem|zonder)\s(?:\w{1,8}\s){0,2}(?:spazi\w*|punti|trattini|spaces?|dots|dashes|hyphens|leerzeichen|espaces?|points|tirets|espacios?|puntos|guiones|espacos?|pontos|hifens|spaties)\b")
_MAIUSCOLO = re.compile(r"\bmaiuscol[eoai]\b|\bupper[\s-]?case\b|\bcapital letters\b|\bgro(?:ss|ß)buchstaben\b|\bmajuscules?\b|\bmayusculas?\b|\bmaiusculas?\b")
_MINUSCOLO = re.compile(r"\bminuscol[eoai]\b|\blower[\s-]?case\b|\bkleinbuchstaben\b|\bminuscules?\b|\bminusculas?\b")
_LA_PRIMA = re.compile(r"\biniziale\b|\bprima lettera\b|\bfirst letter\b|\bersten? buchstabe|\bpremiere lettre\b|\bprimera letra\b|\bprimeira letra\b")
# gg/mm/aaaa, dd.mm.yyyy, TT.MM.JJJJ, jj/mm/aaaa, aaaa-mm-gg, mm/dd/yyyy
_DATA = re.compile(r"(?<![\w/.-])(?P<a>g{1,2}|d{1,2}|t{1,2}|j{1,2}|m{1,2}|a{2,4}|y{2,4}|j{4})(?P<s>[/.\- ])(?P<b>g{1,2}|d{1,2}|t{1,2}|m{1,2})(?P=s)(?P<c>a{2,4}|y{2,4}|j{2,4}|g{1,2}|d{1,2}|t{1,2})(?![\w/-])")
_COL_PUNTO = re.compile(r"\b(?:col|con il|usa il|usando il|with a|use a|mit|avec un|con un?|com)\s(?:punto|dot|period|point|ponto)\b|\bpunto (?:decimale|come separatore|e non la virgola)|\bdecimal point\b|\bpoint decimal\b|\bpunto decimal\b")
_CON_LA_VIRGOLA = re.compile(r"\b(?:con la|usa la|with a|use a|mit|avec une|con(?: la)?|com)\s(?:virgola|comma|komma|virgule|coma|virgula)\b|\bvirgola (?:decimale|come separatore|e non il punto)|\bdecimal comma\b|\bdezimalkomma\b")
_COMINCIA = re.compile(r"\b(?:cominci\w*|inizi\w*|start\w*|begin\w*|beginn\w*|commenc\w*|empez\w*|empiez\w*|comenz\w*|comienz\w*|come[cç]\w*)\s(?:con|per|with|mit|par|por|com)\s(?:le lettere |the letters |il prefisso |the prefix )?[«\"“'‘]?(\+?[A-Z0-9]{1,6})\b", _I)
_SI_SCRIVE = ("campo di testo", "area di testo")

# ---- «Il telefono va scritto con il prefisso dell'Italia davanti, cioè +39.» (26/12/2026, con un'AI vera, il sito del treno storico)
_DEL_TELEFONO = re.compile(r"\b(?:tele(?:fon|phon)\w{0,12}|cellular\w{0,3}|cell|tel|phone|mobile|handy(?:nummer)?|mobilnummer|rufnummer|movil|celular|portable|telemovel|recapito|whatsapp)\b")
_INTERNAZIONALE = (r"(?:prefisso (?:internazionale|nazionale|(?:dell.|della |del )?(?:italia|italiano|paese|nazione))|(?:country|international) (?:calling |dial(?:l?ing)? )?(?:code|prefix)|dial(?:l?ing)? code|(?:lander|landes)?vorwahl|indicatif|"
                   r"prefijo internacional|prefixo internacional|codigo (?:de |del |do )?pais)")
_FORMATO = r"(?:formato internazionale|international format|internationale[mnrs]? format|format international|formato internacional)"
# «+39» da solo, o in un esempio: «formato +39 333 1234567». «Scrivici al +39 06 5550100» invece e' il telefono di qualcuno
_ESEMPIO = r"(?:(?:formato|format|esempio|es\.?|e\.g\.,?|example|like|come|beispiel|z\.b\.|exemple|ejemplo|exemplo):?\s\(?(?:\+|00)\d)"
_PREFISSO = rf"(?:{_INTERNAZIONALE}|{_FORMATO}|prefiss[oi]|prefix|prefijo|prefixo|{_ESEMPIO}|(?:\+|\b00)\d{{1,3}}(?![\s.\-/()]{{0,2}}\d))"
_FRA = r"(?:[a-z]{1,14}[\s'’]){0,3}"
_NON = r"(?:non (?:e|sono|sara|va bene|vale|valgono|basta|accett\w{1,4})|(?:is |are )?(?:not|invalid)|(?:ist |sind )?(?:nicht|ungultig)|n.est pas|no (?:es|son|vale)|nao (?:e|sao))"
# «Il telefono senza prefisso non e' valido»: lo vuole
_NON_SENZA = re.compile(rf"\b(?:senza|without|ohne|sans|sin|sem)\s{_FRA}{_PREFISSO}\)?\s{_NON}\b|\b(?:non (?:puo|deve|possono|devono)|can ?not|can.t|must not|darf nicht|ne peut pas|no puede|nao pode)\s(?:[a-z]{{1,10}}\s)?(?:senza|without|ohne|sans|sin|sem)\s{_FRA}{_PREFISSO}")
_SENZA_PREFISSO = re.compile(rf"\b(?:senza|toglie\w{{1,6}}|togli|elimina\w{{0,3}}|rimuov\w{{1,4}}|non (?:mett|inseri|scriv|aggiung|includ|indica|usa)\w{{0,5}}|non (?:dev\w{{1,3}}|puo|possono) (?:conten|inclu|aver|compren|cominci|inizi)\w{{1,6}}|without|remove|omit|no|"
                             rf"(?:do not|don.?t|must not|should not|can ?not) (?:include|contain|have|start with|add|enter|use|write|put)|excluding|ohne|sans|sin|sem|zonder)\s{_FRA}{_PREFISSO}|"
                             rf"{_PREFISSO}\)?\s(?:non (?:va|vanno|deve|bisogna|si) (?:mess|scritt|inserit|indicat|metter|scriver|mett|scriv|aggiunt)\w{{0,3}}|(?:e |is |ist )?(?:gia|already|bereits) \w|viene (?:aggiunt|mess)\w|lo (?:mettiamo|aggiungiamo) noi)")
_MANCA_PREFISSO = re.compile(rf"\b(?:manca\w{{0,3}}|missing|fehlt|manque|falta|lacks?|(?:e|is|ist|est|esta) (?:senza|without|ohne|sans|sin|sem)|non (?:ha|contiene|include|comprende|c.e)|(?:does not|doesn.?t) (?:have|include|contain|start with)|has no|hat keine)\s{_FRA}{_PREFISSO}|"
                             rf"{_PREFISSO}\)?\s(?:is |e |est )?(?:manca\w{{0,3}}|missing|fehlt)\b")
_COL_PREFISSO = re.compile(rf"\b(?:con|col|compreso|incluso|complet[oi]|precedut[oi]|inclu\w{{1,6}}|compren\w{{1,5}}|contene\w{{1,4}}|inseri\w{{1,5}}|aggiung\w{{1,4}}|antepo\w{{1,5}}|mett\w{{1,4}}|scri\w{{1,6}}|serv\w{{1,4}}|occorre|richied\w{{1,4}}|cominci\w{{1,4}}|inizi\w{{1,4}}|"
                           rf"us[aie]\w{{0,4}}|indica\w{{0,4}}|specifica\w{{0,4}}|vuole|with|add|enter|needs?|requires?|must have|start\w{{0,3}}|begin\w{{0,3}}|mit|inklusive|avec|ajoutez?|llevar|lleva|anad\w{{1,3}}|com|ter|adicion\w{{1,3}})\s{_FRA}{_PREFISSO}|"
                           rf"{_PREFISSO}\)?\s(?:va |is |e |deve essere )?(?:davanti|compreso|incluso|obbligatorio|richiesto|necessario|required|included|first|vorne|voran\w{{0,7}}|angeben|devant|delante|na frente|all.inizio|in front)\b|{_FORMATO}|{_ESEMPIO}")
_NON_SERVE = re.compile(r"\b(?:facoltativ\w|opzional\w|optional|not (?:required|needed)|non (?:serv\w{1,3}|occorr\w{1,3}|e (?:necessari|obbligatori|richiest)\w)|nicht notig|facultatif|opcional)\b")
_PER_CHIAMARE = re.compile(r"\bchiam\w{1,8}|\btelefona(?:re|te|ci|teci)?\b|\bdall.estero\b|\bfrom abroad\b|\bto call\b|\bcall(?:ing)? us\b|\bcontatt(?:ac|at)\w{1,4}|\bassistenz\w|\bscrivic\w{1,3}|\bsupport\b|\bappel(?:ez|er)\b|\banrufen\b|\bllam(?:a|ar|e)\b")
_DEL_PAESE = re.compile(rf"{_INTERNAZIONALE}|{_FORMATO}|{_ESEMPIO}|(?:\+|\b00)\d{{1,3}}(?![\s.\-/()]{{0,2}}\d)")   # non «il prefisso IT»: quello di un telefono
_IL_SUO_CAMPO = re.compile(rf"^\W{{0,3}}(?:prefiss[oi]|prefix|{_INTERNAZIONALE}|prefijo|prefixo)\b")   # il prefisso sta in un campo a parte: nel numero non ci va
_ALTRI_CODICI = re.compile(r"\b(?:iva|iban|vat|fiscale|tax|targa|cap|zip|postal\w{0,2}|swift|bic|codice (?:cliente|utente|utenza|ordine))\b")

# «I posti non sono ancora prenotati.», «Ci sono 2 errori nel modulo»: dicono che non e' partito, non che cosa manca (26/12/2026: il telefono l'app l'aveva gia' corretto, e per quella riga non ripremeva).
_FATTO = r"(?:prenotat|inviat|registrat|salvat|confermat|spedit|mandat|completat|conclus|effettuat|trasmess|partit|andat)[oaie]"
_PAROLE = r"(?:[^\W\d_]{1,20}[\s'])"
_GLI_ERRORI = r"(?:error[ei]|problem[ai]|dat[oi] da (?:correggere|sistemare|controllare)|cose da (?:correggere|sistemare))"
_NON_PARTITO = re.compile("|".join((
    rf"{_PAROLE}{{0,6}}non (?:(?:e|sono|e'|ha|abbiamo|stat[oaie]|ancora|essere)\s){{0,5}}{_FATTO}(?:\s{_PAROLE}{{0,3}}(?:prenotazione|richiesta|iscrizione|domanda|modulo|ordine|modifiche|dati|segnalazione|lettura))?(?: (?:ancora|per ora|correttamente))?",
    rf"(?:ci sono|c'e|abbiamo trovato|il modulo (?:ha|contiene)|sono presenti)(?: ancora)?(?: (?:\d{{1,2}}|un|uno|alcuni|degli|dei|delle|alcune|piu|qualche))? {_GLI_ERRORI}(?: (?:nel modulo|nei (?:dati|campi)|da (?:correggere|sistemare)|qui sotto|in questa pagina))?",
    r"(?:correggi|controlla|ricontrolla|rivedi|verifica|sistema) (?:(?:i|gli|le|quello|tutti|tutto) ){0,2}(?:che )?(?:(?:campi|dati|errori|voci|parti|caselle) ?)?(?:(?:e |sono )?(?:segnat|evidenziat|indicat|marcat)[oaie] ?|in rosso ?|qui sotto ?|inseriti ?|seguenti ?|e ){0,3}(?:(?:manda|invia|prenota|riprova|premi|prova)(?: di nuovo)?(?: il modulo)?)?",
    r"attenzione|ops|oops|errore|error|fehler|erreur|erro|atencion|attention|achtung",
    rf"{_PAROLE}{{0,6}}(?:not|could not|couldn't|hasn't|haven't|wasn't)(?: (?:been|be|yet))*(?: (?:made|sent|submitted|saved|booked|completed|registered|placed))(?: yet)?",
    r"(?:please )?(?:correct|fix|check|review) the (?:(?:highlighted|marked|following) )?(?:errors?|fields?|problems?)(?: (?:below|above|highlighted|marked|in red|and try again))*|there (?:is|are|was|were) (?:\d{1,2} |some |an? )?(?:errors?|problems?)(?: (?:in|with|on) (?:the|your) \w{1,14})?",
    rf"{_PAROLE}{{0,6}}(?:wurde|konnte|ist|sind)(?: noch)? nicht (?:gesendet|gespeichert|gebucht|abgeschickt|ubermittelt)(?: werden)?|(?:bitte )?(?:korrigieren|uberprufen) sie die (?:markierten |roten )?(?:felder|fehler|angaben)",
    rf"{_PAROLE}{{0,6}}(?:n'a|n'est|n'ont|ne sont) pas (?:encore )?(?:ete )?(?:envoye|enregistre|reserve|confirme|valide)e?s?|(?:veuillez )?corrige[rz] les (?:erreurs|champs)(?: (?:indiques|en rouge|ci-dessous|signales))?",
    rf"{_PAROLE}{{0,6}}(?:no|nao)(?: (?:se|ha|han|foi|foram|sido|aun|ainda|esta|estan))* (?:enviad|guardad|reservad|registrad|realizad|confirmad|salv|feit|gravad)[oa]s?|(?:corrige|corrija|revisa|reveja) (?:los|os) (?:campos|errores|erros|datos|dados)(?: (?:marcados|indicados|assinalados|en rojo|a vermelho))?")))


def solo_il_no(riga) -> bool:
    """La riga dice soltanto che non e' partito, o che c'e' qualcosa da correggere: non che cosa."""
    frasi = [f.strip(" «»\"*-–·") for f in re.split(r"[.;:!?…]", pc_pagina.piano(str(riga or "")[:600]).replace("’", "'"))]
    return any(frasi) and all(_NON_PARTITO.fullmatch(f) for f in frasi if f)


def _numero_italiano(cifre: str) -> bool:
    return bool(re.fullmatch(r"3\d{8,9}|0[1-9]\d{4,9}", cifre))


def col_prefisso(valore: str, riga: str, nome: str = "") -> str | None:
    """Il telefono col prefisso, o senza, come lo vuole quella riga. "" = va gia' bene, o non si sa come. None = la riga non parla di questo, o qui non c'e' un numero di telefono."""
    v, r = " ".join(str(valore or "").split())[:40], pc_pagina.piano(riga)[:600]
    if not re.fullmatch(r"\+?[\d\s.\-/()]{6,30}", v) or re.fullmatch(r"\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4}", v) or not (_DEL_TELEFONO.search(r) or _DEL_TELEFONO.search(pc_pagina.piano(nome)[:200])):
        return None
    cifre = lambda t: re.sub(r"\D", "", t)  # noqa: E731
    gia, suo = "", v
    if not _numero_italiano(cifre(v)) and (m := re.fullmatch(r"(\+|00)?\s?39[\s.\-/]{0,2}([\d(].*)", v)) and _numero_italiano(cifre(m[2])):
        gia, suo = f"{m[1] or ''}39", m[2]
    italiano, estero = _numero_italiano(cifre(suo)), not gia and (v.startswith("+") or cifre(v).startswith("00"))
    if not 6 <= len(cifre(v)) <= 15:
        return None
    manca = _MANCA_PREFISSO.search(r) or _NON_SENZA.search(r)
    toglilo, colui = _SENZA_PREFISSO.search(r), _COL_PREFISSO.search(r)
    attaccato = bool(_SENZA_SPAZI.search(r) or _SOLO_CIFRE.search(r) or _QUANTE.search(r))
    if gia and (toglilo and not manca or (q := _QUANTE.search(r)) and (int(q[1]) if q[1].isdigit() else _NUMERI[q[1]]) == len(cifre(suo))):   # «deve avere 10 cifre», e col +39 sono dodici
        return cifre(suo) if attaccato else suo
    if not (toglilo or manca or colui) or _PER_CHIAMARE.search(r) or _NON_SERVE.search(r):
        return None
    detti = {m[2] or m[3]: m[1] for m in re.finditer(r"(\+|\b00)(?:(39)(?=\d{6,11}(?!\d))|(\d{1,3})(?!\d))", r)}
    if estero or len(detti) > 1 or toglilo and not manca or _SOLO_CIFRE.search(r):
        return ""
    quale = next(iter(detti), "39")
    if quale == "39" and not (italiano and (suo.lstrip("(")[0] == "3" or detti or "prefisso internazionale" in r or "italia" in r)) or quale != "39" and (italiano or suo.lstrip("(")[0] == "0"):
        return ""   # «079 555 01 42» e «mit Vorwahl»: di che Paese e' non lo dice nessuno
    davanti = detti.get(quale, "+") + quale
    if gia == davanti and not attaccato:
        return ""
    in_mezzo = "" if attaccato or cifre(suo) == suo or re.search(r"(?:\+|\b00)39\d{6}", r) else " "
    nuovo = davanti + in_mezzo + (suo if in_mezzo else cifre(suo))
    return nuovo if nuovo != v else ""


def _parole(nome: str) -> list[str]:
    """Le parole di un campo che lo fanno riconoscere: «Indirizzo (via e numero)» → indirizzo."""
    return [p for p in re.findall(r"[^\W\d_]{3,}", pc_pagina.piano(re.sub(r"\([^()]*\)", " ", nome))) if p not in ("del", "della", "dei", "the", "and", "tuo", "tua", "your", "der", "die", "das", "les", "des", "con", "per")]


def _parla_di(riga: str, nome: str) -> bool:
    pp = _parole(nome)
    return bool(pp) and all(re.search(rf"\b{re.escape(p[:max(4, len(p) - 1)])}", riga) for p in pp)


def _data(v: str, m: re.Match) -> str:
    """La stessa data, nell'ordine che dice la pagina."""
    iso, _nota = date_campo.nel_campo("date", v)
    if not iso:
        return ""
    g = datetime.date.fromisoformat(iso[:10])
    fuori = []
    for i, pezzo in enumerate((m["a"], m["b"], m["c"])):
        anno = pezzo[0] in "ay" or pezzo[0] == "j" and (len(pezzo) == 4 or i == 2)
        fuori.append((f"{g.year:04d}" if len(pezzo) > 2 else f"{g.year % 100:02d}") if anno else f"{g.month:02d}" if pezzo[0] == "m" else f"{g.day:02d}")
    return m["s"].join(fuori)


def scritto_bene(valore: str, riga: str, nome: str = "") -> str:
    """Il valore come lo vuole quella riga della pagina. "" = va gia' bene cosi', o non si sa. nome: di che campo."""
    v, r = " ".join(str(valore or "").split()), pc_pagina.piano(riga)[:600]
    if not v or len(v) > 200 or not r:
        return ""
    if (col := col_prefisso(v, riga, nome)) is not None:
        return col
    nudo = re.sub(r"[\s.\-/()]", "", v)
    if m := _DATA.search(r):
        nuovo = _data(v, m)
        return nuovo if nuovo and nuovo != v else ""
    if (q := _QUANTE.search(r)) and nudo.isdigit():
        n = int(q[1]) if q[1].isdigit() else _NUMERI[q[1]]
        if len(nudo) != n and _ZERI.search(r) and len(nudo.lstrip("0")) <= n:
            nudo = nudo.lstrip("0").zfill(n)
        return nudo if len(nudo) == n and nudo != v else ""
    if (_SOLO_CIFRE.search(r) or _SENZA_SPAZI.search(r)) and nudo.isdigit():
        return nudo if nudo != v else ""
    nuovo = v
    if _SENZA_SPAZI.search(r) and not v.isalpha() and "@" not in v:
        nuovo = re.sub(r"[\s.\-]", "", v) if re.fullmatch(r"[\w\s.\-]+", v) else re.sub(r"\s", "", v)
    if _LA_PRIMA.search(r) and _MAIUSCOLO.search(r):
        nuovo = " ".join(p[:1].upper() + p[1:] for p in nuovo.split(" "))
    elif _MAIUSCOLO.search(r):
        nuovo = nuovo.upper()
    elif _MINUSCOLO.search(r):
        nuovo = nuovo.lower()
    if re.fullmatch(r"[\d.]*\d,\d+", v) and _COL_PUNTO.search(r):
        nuovo = v.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d+\.\d{1,2}", v) and _CON_LA_VIRGOLA.search(r):
        nuovo = v.replace(".", ",")
    if (m := _COMINCIA.search(str(riga)[:600])) and (m[1].isupper() or not m[1].isalpha()) and not nuovo.upper().startswith(m[1].upper()):
        nuovo = m[1] + (nudo if m[1].startswith("+") and nudo.isdigit() else nuovo)
    return nuovo if nuovo != v else ""


def _quante_ne_ha(valore: str, riga: str) -> str:
    """Il conto che un'AI sbaglia: quante cifre ha adesso, e quante ne vuole."""
    q, nudo = _QUANTE.search(pc_pagina.piano(riga)[:600]), re.sub(r"\D", "", str(valore))
    if not q or not nudo:
        return ""
    n = int(q[1]) if q[1].isdigit() else _NUMERI[q[1]]
    return f"adesso ne ha {len(nudo)}, e ne vuole {n}" if len(nudo) != n else ""


def correzioni(righe: list[str], elenco: dict) -> tuple[list[dict], list[str]]:
    """([{"numero", "nome", "testo"}] dei campi da riscrivere, [che cosa non torna negli altri]) da quello che dice la pagina. elenco = {numero: (tipo, nome, che cosa contiene)}."""
    pieni = [(n, v[1], v[2]) for n, v in (elenco or {}).items() if v[0] in _SI_SCRIVE and v[1] and v[2] and v[2] != pc_pagina.NASCOSTO][:60]   # una carta o un codice: com'e' scritto qui non si sa
    da_fare, conti, visti = [], [], set()
    a_parte = any(_IL_SUO_CAMPO.search(pc_pagina.piano(v[1])[:200]) or v[0] not in _SI_SCRIVE and re.search(r"\(?\+\d{1,3}\)?(?!\d)", str(v[2])[:80]) for v in (elenco or {}).values())
    for riga in [str(r)[:600] for r in righe or []][:40]:
        r = pc_pagina.piano(riga)
        suoi = [p for p in pieni if _parla_di(r, p[1])] or (pieni if len(pieni) == 1 else [])
        if not suoi and len(tel := [p for p in pieni if _DEL_TELEFONO.search(pc_pagina.piano(p[1])[:200])]) == 1 and not _ALTRI_CODICI.search(r) and (_DEL_TELEFONO.search(r) or _DEL_PAESE.search(r)):
            suoi = tel   # «Phone with country code», e il campo si chiama «Telefono»
        for n, nome, valore in suoi[:4]:
            if n in visti or len(valore) >= 58:   # nell'elenco i testi lunghi sono tagliati
                continue
            if a_parte and col_prefisso(valore, riga, nome) and not _SENZA_PREFISSO.search(r):
                continue
            if giusto := scritto_bene(valore, riga, nome):
                da_fare.append({"numero": n, "nome": nome, "testo": giusto})
                visti.add(n)
            elif quante := _quante_ne_ha(valore, riga):
                conti.append(f"«{nome[:50]}»: {quante}")
                visti.add(n)
    return da_fare, conti
