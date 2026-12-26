"""«Può mangiare le uova ma non il latte»: di una cosa l'utente dice che si può avere, o che no? (26/12/2026)

Serve alle caselle che dicono di no: «Senza latte», «No eggs», «Gluten free». La regola di prima guardava le parole a pezzi, e di «può mangiare le uova ma non il latte» consigliava di TOGLIERE «Senza latte».
Di allergie non si tira a indovinare: qui si legge chi regge che cosa («non è allergico al latte, è alle uova»), e nel dubbio non si dice niente.
Per una frase nuova: prima in tests/test_si_puo_avere.py, poi la regola. Solo regole, niente AI; i testi arrivano senza accenti e minuscoli (pc_pagina.piano)."""
from __future__ import annotations

import functools
import re

from . import pc_pagina

_CLIT = r"(?:lo|la|li|le|ne|gli|ci|si|mi|ti|vi|me|te|gliel[oaie]|gliene)"
_POI = r"(?:piu|assolutamente|proprio|mai|ancora|sempre|sicuramente|certo|neanche|nemmeno|nulla|niente)\b"
_MALATTIA = r"(?:allergi\w*|allergisch\w*|allergique\w*|alergi\w*|intolleran\w*|intoleran\w*|unvertraglich\w*)"
_MANGIA = r"(?:mangi\w*|bev\w*|bere\w*|berl\w*|prend\w*|assum\w*|toller\w*|sopport\w*|diger\w*)"
_SI = re.compile(
    rf"(?P<si>\b(?:non|nn|not|isn't|isnt|aren't|no longer|nicht mehr|nicht|n'est (?:pas|plus)|no|ya no|nao|ja nao|smesso di|finito di)(?: (?:e'?|es|sono|sia|siamo|era|erano|essere|esser|risulta\w*|ha|hanno|piu|affatto|mica|proprio|solo|nessun\w*|una|un|alcun\w*|molto|is|are|any|longer|mais|mas|gegen \w+)){{0,4}}? (?:l'|un'|la |una |le )?{_MALATTIA}"
    rf"|\b(?:nessun\w*|zero|niente|senza|no|tog(?:li|lie|liere|liete)\w*|leva\w*|elimin\w*|rimuov\w*|cancell\w*|remove) (?:(?:piu|altr\w*|l'|la|le|un'|una|the|egg|milk) ?){{0,2}}(?:{_MALATTIA}|problem\w*|fastidi\w*|reazion\w*)"
    rf"|\b(?:passat|finit|guarit|sparit|scompars|superat)\w* (?:l'|la |le )?{_MALATTIA}|\b(?:is|are) not a problem\b|\b(?:isn't|aren't) a problem\b|\bno problem\b"
    rf"|\bnon (?:(?:va|vanno|e'? da|deve essere|devono essere) (?:esclus|tolt|eliminat|evitat|escluder|toglier|eliminar|evitar)\w*|escluder\w*|toglier\w*|togliet\w*|elimin\w*)"
    rf"|\bnon (?:e'?|sono|era|erano|sia) (?:(?:piu|affatto|mica|stat[oaie]) ){{0,2}}(?:vietat|proibit|sconsigliat|pericolos|un problema)\w*"
    rf"|\bnon (?:{_CLIT} ){{0,2}}(?:ha|hanno|da|danno|fa|fanno|crea|creano|provoca|provocano)(?: \w+){{0,2}}? (?:problem|fastidi|male|disturb|reazion)\w*"
    rf"|\b(?:puoi|potete|possiamo) (?:dar|mangiar|prepararl|metterc|usarl)\w*|\bgliel[oaie] (?:puoi|potete|possiamo) dare\b"
    rf"|\b(?:va(?:nno)? (?:bene|benissimo)|permess[oaie]|consentit[oaie]|concess[oaie]|nessun problema|senza problemi|tranquillamente)\b"
    rf"|\b(?:puo|possono|posso|potra|potranno|continua(?:no)? a|riprend\w* a|torna(?:re|to|ta)? a|ricominci\w* a)\b"
    rf"|\b(?:{_CLIT} )?(?:mangia|mangiano|beve|bevono|tollera|digerisce)\b(?! male)"
    r"|\b(?:can(?!'t|not| not)|may|allowed|fine|okay|ok|eats|drinks)\b|\b(?:peut|mange|boit|puede|pueden|pode|podem|darf|durfen|isst|trinkt|vertragt)\b(?! (?:pas|nicht|keine?n?)\b))")
_NO = re.compile(
    rf"(?P<no>\bnon (?:e'?|sono|era|erano|sia|siano) (?:\w+ )?(?:ok|okay|adatt|indicat|permess|consentit|ammess|concess|tollerat)\w*|\b(?:(?:is|are) not|isn't|aren't|not) (?:ok|okay|fine|allowed|good)\b"
    rf"|\b(?:ha|hanno) (?:(?!non\b)\w+ ){{0,2}}?(?:problem|fastidi|reazion)\w*"
    rf"|\b(?:non|nn) (?:(?:{_CLIT}|{_POI}) ){{0,4}}(?:puo|possono|posso|possiamo|potra\w*|potete dar\w*|dev[eo]\w*|dovete|devi|dovrebbe\w*|va|vanno|{_MANGIA}|vuole|vogliono|voglio|vuol|gradi\w*|piac\w*|mettere|mettetegli\w*|metterl\w*|dar\w{{1,5}}|dat\w{{1,6}}|e adatt\w*|e indicat\w*)\b(?: {_POI})?(?: bene)?"
    rf"|\b{_MALATTIA}|\b(?:vietat|proibit|sconsigliat|tolt|esclus)[oaie]\b|\b(?:evit|esclud)\w*|\bsta(?:nno)? male\b|\bfa(?:nno)? (?:\w+ )?male\b|\b(?:da|danno|crea|creano|provoca|provocano)(?: \w+){{0,2}}? (?:problem|fastidi|disturb|reazion)\w*|\bvomit\w*"
    r"|\b(?:senza|niente|nessun[oa]?|without|sin|sans|ohne|sem|kein\w*)\b"
    r"|\b(?:can ?not|can't|cant|couldn't|mustn't|must not|shouldn't|should not|doesn't|does not|don't|do not|never|won't)(?: \w+){0,2}? (?:have|eat|drink|take|tolerate|like|want|get)\b|\b(?:cannot|can't)\b|\bavoid\w*|\bmakes? \w+ (?:sick|ill)\b"
    r"|\bne (?:\w+ )?(?:peut|mange|boit|supporte|tolere|doit|veut) pas\b|\b(?:no|nao) (?:(?:lo|la|los|las|le|se|o|os|as) )?(?:puede|pueden|come|toma|bebe|tolera|debe|pode|podem|deve)\b"
    r"|\b(?:darf|kann|vertragt|isst|trinkt)(?: \w+){0,3}? nicht\b)")
_EVENTI = re.compile(rf"{_NO.pattern}|{_SI.pattern}")
_SI_PRIMA = re.compile(_SI.pattern)
# un si' o un no che sta attaccato alla sua cosa, e non passa a quella dopo: «il latte va tolto, le uova rimesse»
_DEL_SOGGETTO = re.compile(r"\b(?:bene|benissimo|permess\w*|consentit\w*|concess\w*|vietat\w*|proibit\w*|sconsigliat\w*|pericolos\w*|tolt\w*|male|problem\w*|fastidi\w*|disturb\w*|reazion\w*|vomit\w*|fine|okay|ok|allowed|sick|ill|va|vanno|tranquillamente)\s*\Z")
_FA_MALE = re.compile(rf"{_MALATTIA}|\b(?:male|problem\w*|fastidi\w*|disturb\w*|reazion\w*|vomit\w*|sick|ill)\b")
# qui la frase parla della scheda, o di tutti gli altri: la capisce l'AI, non questa regola
_DIFFICILE = re.compile(r"\b(?:tutti|altri|altre|anziche|piuttosto|sostitui\w*|scambi\w*|cambi[aoi]\w*|corregg\w*|corrett\w*|fratell\w*|sorell\w*|gemell\w*|brother|sister|dice(?! che\b| di (?:si|no)\b)|c'e'? scritto|scritt[oaie]|risult\w*|segnat[oaie]|spuntat[oaie]|passa a|change\w*|replace\w*|everyone|others|says)\b")
_NON_SONO = re.compile(r"\b(?:non (?:e'?|sono|era|erano)|it's not|it isn't|no (?:es|son)|ce n'est pas|nicht)\s*\Z")
_FORSE = re.compile(r"\b(?:forse|magari|non (?:lo )?(?:so|sappiamo|si sa|sono sicur\w*|siamo sicur\w*|e sicur\w*|e chiar\w*|ricordo)|(?:chied|domand|verific|controll|dimmi|vedi|vediamo|senti|capire)\w*(?: \w+)? se|potrebbe\w*|mi sa che|credo|penso|sembra|pare|dubbi\w*|una volta|da piccol[oa]|in passato|used to|"
                    r"maybe|perhaps|might|not sure|don't know|i think|ask (?:\w+ )?(?:if|whether)|quizas?|talvez|peut-etre|vielleicht)\b")
_ARTICOLI = re.compile(r"(?:\b(?:al|allo|alla|ai|agli|alle|il|lo|la|i|gli|le|di|del|dello|della|dei|degli|delle|da|dal|dalla|un|una|uno|po'|piu|more|anche|pure|solo|soltanto|tutt[oiae]|the|to|any|of|a|some|only|also|even|el|los|las|les|du|des|de|aux|au|gegen|auf|die|das|der|den|dem|o|os|ao|aos|as|"
                       r"nur|auch|tipo|prodotti|derivati|contro)\s+|\b(?:all|dell|dall|l|un|d)')*\Z")
_TRANNE = re.compile(r"\b(?:tranne|eccetto|salvo|fuorche|a parte|esclus[oaie]|meno|except(?: for)?|apart from|but not|excepto|menos|sauf|hormis|au[sß]+er|exceto)\s*\Z")
_NON = re.compile(r"\b(?:non|not|nicht|nao|pas|no(?=\s*\Z))\s*\Z")
_BENSI = re.compile(r"\b(?:ma|bensi|but|sondern|sino|mas|mais|e invece|invece)(?:,)?(?: (?:e'|e|it's|es|c'est))?\s*\Z")
_NE = re.compile(r"\b(?:ne|nemmeno|neanche|neppure|nor|ni|nem|noch)\s*\Z")
_SECCO_NO = re.compile(r"\b(?:senza|niente|nessun[oa]?|without|no|sin|sans|ohne|sem|kein\w*|pas(?= de?\b))\s*\Z")
_SECCO_SI = re.compile(r"\b(?:si|yes|oui|ja|sim)\s*\Z")
_CON = re.compile(r"\b(?:con|with|avec|mit|com)\s*\Z")
_TOGLI = r"(?:tog(?:li|lie|liere|liete|lieres?t?i)\w*|leva\w*|elimin\w*|rimuov\w*|cancell\w*|deselezion\w*|disattiv\w*|spegn\w*|scart\w*|untick|uncheck|remove|deselect|disable|turn off)"
# la casella chiamata per nome, e che cosa ne vuole: «senza uova va tolto», «senza uova non ci va»
_NON_CI_VA = re.compile(r"\A(?: (?:e|che|pero|ma|invece|li|qui))?(?: (?:e'? )?(?:sbagliat|di troppo|un errore)\w*| non (?:ci |gli |le |c'entra ?)?(?:va|vanno|deve|dovrebbe|serve|servono|occorre|entra)\b| (?:va|vanno|andrebbe|e'? da|sono da|da) (?:tolt|toglier|spent|spegner|levat|levar|disattivat|rimoss|cancellat|eliminat|deselezionat)\w*)")
_CASELLA_VIA = re.compile(rf"\b(?:{_TOGLI}|(?:va|vanno|andrebbe|e'? da) (?:tolt|toglier|spent|levat|disattivat|rimoss|cancellat|eliminat)\w*|la spunta (?:da|a|di|su)|non (?:(?:{_CLIT}|{_POI}) ){{0,3}}(?:serv\w*|vuole|vogliono|voglio|vuol|mett\w*|occorr\w*|va|no longer needs?)(?: piu)?)(?: (?!mett|aggiung|spunt[aio]|segn|attiv|add\b|tick|put\b|check|(?:e|ed|and|ma|but|poi)\b)\w+){{0,4}}\s*\Z")
_AMBIGUO = re.compile(rf"\b(?:{_TOGLI}|mett\w*|aggiung\w*|add|put|al posto(?: d\w*)?|invece(?: d\w*)?|instead of|in place of)\s*\Z")
_DAL_MENU = re.compile(r"\A(?: \w+){0,2}? (?:dal menu|dalla dieta|dai? past[oi]|dal piatto|dall'alimentazione|dalla lista della spesa|from (?:the |his |her )?(?:menu|diet))\b")
_AL_POSTO = re.compile(r"\b(?:al posto(?: d\w*)?|invece d\w*|instead of|in place of)\s*\Z")
_A_QUALCOSA = re.compile(r"(?:al|allo|alla|all'|ai|agli|alle|to|aux?|a|aos?|zu)\b")
_DA_DARE = re.compile(r"\b(?:dat\w*|dagli|dalle|dare|dargli|darle|mangia\w*|beve|berra|prende|give|have|has)\b")
_SI_O_NO = r"(?P<che>no|mai|niente|nein|non(?=\W*\Z)|nao|never|si(?! (?:puo|possono|e'?|sente|tratta|sa|fa|mangi\w*|bev\w*|prend\w*|gonfi\w*|trov\w*|vede)\b)|yes|ja|oui|sim|okay|ok)\b"
_INTANTO = r"(?:(?:invece|proprio|assolutamente|adesso|ora|poi|per lui|per lei|ma|instead|now) )*"
# «latte no uova sì» e' del latte; «allergico al latte, no alle uova», «al latte: niente formaggi» no: dopo una virgola il «no» e' suo solo se la frase finisce li'
_CODA_SECCA = re.compile(rf"\A(?: {_INTANTO}|[ ]?[,:–—-]{{1,2}} ?{_INTANTO}(?=[a-z']+ ?(?:\Z|[,.;:!?]|\b(?:e|ed|ma|pero|grazie|mai|assolutamente|proprio|perche|and|but|please|thanks|y|et|und)\b))){_SI_O_NO}")
_CODA_PASSATA = re.compile(r"\A (?:(?:\w+ ){0,2}?(?:e'?|sono|ha|is|has) (?:\w+ )?)?(?:passat|finit|sparit|scompars|guarit|gone|superat)\w*")
_NON_PIU = re.compile(r"\A\W*(?:(?:ma|pero|but|adesso|ora|now) )*(?:not any ?more|no longer|non piu\Z|adesso non piu|ora non piu|adesso no\b|ora no\b|non lo e'? piu)")
_SMENTITA = re.compile(r"\A\W*(?:ma|pero|che|but|e) (?:e'? |c'e'? |is |it's )?(?:(?:un|uno|a|an|una) )?(?:errore|sbagli\w*|svista|mistake|wrong|non e vero|non (?:gli |le |ci )?serv\w*|non e (?:piu )?(?:cosi|vero|giust\w*))")
_RIPRESA = re.compile(r"\A\W*(?:(?:ma|pero|invece|e|adesso|ora|anzi|anche|poi|tanto|lui|lei|che|but|now|he|she|mais|aber|mas) )*")
_CON_LUI = re.compile(r"\b(?:lo|la|li|le|ne)\s(?!\w+\s*\Z)|\w{3,}(?:rl[oaie]|rne)\b|\b(?:it|them)\b")
_DIVIDE = re.compile(r"\s*(?:,|:|\b(?:ed?|o|oppure|and|or|y|et|ou|und|oder)\b)\s*")
_AVVERSO = re.compile(r"\b(?:ma|pero|mentre|invece|but|while|whereas|sino|sondern|aber|mais|mas)\b")
_PIENA = re.compile(r"[a-z][\w']{2,}")
_PICCOLE = frozenset("""del della dei degli delle dal dalla con per che non gli alle alla agli anche pure solo soltanto tutto tutti tutte tutta nessun nessuna neanche nemmeno altro altri altre qualsiasi tipo prodotti derivati come the any and for not des les aux
  los las gegen keine kein auch assolutamente proprio piu mai ancora sempre adesso ora some""".split())
_DI_ALTRO = re.compile(r"\A\w* (?:di (?:soia|mandorl\w*|riso|cocco|avena|capra|quaglia)|d'avena|vegetal\w*|vegan\w*|delattosat\w*|senza lattosio|finte?)\b")
_NON_E_VERO = re.compile(r"\bnon (?:e|era|e') (?:piu |affatto |mica )?(?:vero|detto|cosi) che(?: [\w']+){0,3}?\s*\Z")
_FRASE = re.compile(r"[.;!\n…]+|(?<=\?)")
_RISPOSTA = re.compile(r"\?\s+(?=(?:si|no|puo|non|mai|yes|can|cannot|certo|nein|ja)\b)")


def _cosa(nome: str) -> re.Pattern | None:
    """«frutta secca» → le parole come si possono scrivere: «frutta secca», «la frutta, quella secca»."""
    parole = [_forme(p) for p in re.findall(r"[^\W\d_]{2,}", nome) if p not in ("del", "della", "dei", "delle", "con", "per", "the", "and", "und", "di", "da", "al", "of")]
    return re.compile(r"(?<![\w'])(?:l'|d'|all'|dell')?(?P<cosa>" + r"\W{1,3}(?:\w+\W{1,3})?".join(parole) + r"(?!\w))") if parole else None


def _forme(p: str) -> str:
    """«uova» e «uovo», «noci» e «noce» ma non «nocciole», «pesce» e non «pesche», «sale» e non «sala»; «latte» e' anche «lattosio» e «latticini»."""
    if p in ("latte", "latticini"):
        return r"latt(?:e|osio|icin\w*)"
    if p in ("eggs", "egg", "nuts", "nut", "onions", "onion") or p.endswith("s") and len(p) > 3:
        return re.escape(p.rstrip("s")) + "s?"
    if len(p) < 4:
        return re.escape(p)
    if len(p) <= 5:
        return re.escape(p[:-1]) + "[" + "".join(x for x in "aeio" if p[:-1] + x not in ("sala", "agli")) + (re.escape(p[-1]) if p[-1] not in "aeio" else "") + "]"
    return re.escape(p[:-1]) + r"\w*"


# «il latte e' permesso»: senza accento «è» e «e» sono la stessa parola
_E_VERBO = re.compile(r"\be (?=(?:permess|consentit|concess|vietat|proibit|sconsigliat|allergi|intolleran|stat[oaie]\b|diventat|passat|finit|guarit|sparit|un errore|uno sbaglio|sbagliat|vero|ok\b|tutto ok\b|l'unic|l'ultim|la sola|il solo)|(?:il|lo|la|l'|le) ?\w+ che )")


def _piatta(testo) -> str:
    t = pc_pagina.piano(str(testo).replace("è", "e'").replace("È", "e'").replace("e''", "e'")).replace("’", "'").replace("œ", "oe").replace("ß", "ss")
    t = " ".join(re.sub(r"[«»\"“”*_()\[\]]+", " ", _RISPOSTA.sub(": ", t)).split())
    return _E_VERBO.sub("e' ", t)


@functools.lru_cache(maxsize=256)
def _in_frase(frase: str, cosa: str) -> tuple[bool | None, ...]:
    come, fuori = _cosa(cosa), []
    eventi = [(m.start(), m.end(), bool(m["no"]), m[0]) for m in _tutti(frase)]
    for m in come.finditer(frase):
        i, j = m.start("cosa"), m.end("cosa")
        if _DI_ALTRO.match(frase[j - 1:]):   # «latte di soia» non e' latte
            continue
        i = m.start()
        fuori.append(_di_questa(frase, i, j, eventi))
    return tuple(fuori)


def _tutti(frase: str) -> list[re.Match]:
    """Che cosa si puo' e che cosa no, nell'ordine in cui lo dice. «Non è allergico» viene prima di «allergico»."""
    trovati, qui = [], 0
    while qui < len(frase) and (m := min((x for x in (_SI_PRIMA.search(frase, qui), _NO.search(frase, qui)) if x), key=lambda x: (x.start(), -x.end()), default=None)):
        trovati.append(_Voce(m, "no" in m.re.groupindex))
        qui = max(m.end(), qui + 1)
    return trovati


class _Voce:
    """Un pezzo di frase che dice di si' o di no."""
    def __init__(self, m: re.Match, no: bool):
        self._m, self._no = m, no

    def start(self): return self._m.start()

    def end(self): return self._m.end()

    def __getitem__(self, k): return self._m[0] if k == 0 else (self._m[0] if self._no else None)


def _di_questa(frase: str, i: int, j: int, eventi: list[tuple[int, int, bool, str]]) -> bool | None:
    """True = questa cosa non la puo' avere, False = si', None = non si capisce."""
    prima = frase[:i]
    base = prima[:_ARTICOLI.search(prima).start()]
    dopo = frase[j:]
    dentro = next((e for e in eventi if e[0] < i and e[1] > j), None)   # «nicht gegen Eier allergisch»
    if dentro:
        return dentro[2]
    if _DIFFICILE.search(re.split(r"[,:]", prima)[-1] + " " + re.split(r"[,:]", dopo, maxsplit=1)[0]):
        return None
    regge, ultimo = _retta(frase, len(base), eventi), next((e for e in reversed(eventi) if e[1] <= len(base) + 1), None)
    if _CODA_PASSATA.match(dopo):
        return False
    if _NON_PIU.match(dopo):   # «era allergico alle uova, adesso no»; «mangiava le uova, adesso no»
        return not ultimo[2] if ultimo else True if re.search(r"\b(?:mangiav|bevev|prendev|potev)\w*", base) else None
    if re.match(r"[ -]?(?:free|frei)\b", dopo):   # «dairy free»
        return not re.search(r"\b(?:not|\w+n't|no need|non|nicht)\b[^,:]{0,30}\Z", prima)
    if ultimo and re.match(r" (?:compres|inclus|includ)\w*", dopo) and not _AVVERSO.search(frase[ultimo[1]:i]):   # «gli va bene tutto, pesce compreso»
        return ultimo[2]
    if re.search(r"\b(?:solo|soltanto|only|nur)\b", prima[len(base):]) and ultimo and ultimo[2] and _DIVIDE.search(frase[ultimo[1]:i]):   # «senza niente, solo il pomodoro»
        return None
    if ultimo and ultimo[1] >= len(base.rstrip()) and not _coda_del_verbo(dopo) and not _CODA_SECCA.match(dopo) and not re.search(r"(?:senza|niente|nessun\w*|without|\bno|sin|sans|ohne|sem|kein\w*)\Z", ultimo[3]):   # «il ne mange pas d'oeufs»: quel «pas» e' suo
        return regge
    coda, legato = _coda(dopo, ultimo), bool(_A_QUALCOSA.match(prima[len(base):]))   # «no alle uova»; in «latte no uova sì» quel «no» e' del latte
    if coda is not None and not legato and re.search(r"\b(?:no|si|yes|ja|oui|sim|nao|nein)\s*\Z", base):
        return coda
    if _NON_SONO.search(base):   # «non sono le uova che gli fanno male»
        return None if coda is None else not coda
    if _NE.search(base) and not ultimo and (poi := next((e for e in eventi if e[0] >= j), None)):   # «ne' uova ne' latte gli danno fastidio»
        return (poi[2] != bool(_FA_MALE.search(poi[3]))) if ":" not in frase[j:poi[0]] and "," not in frase[j:poi[0]] else True
    if _SECCO_NO.search(base) and re.search(r"\b(?:non|not|al posto di|invece di|instead of|in place of|da|from)\s*\Z", re.sub(r"\w+\s*\Z", "", base)):   # «senza latte, non senza uova»
        return False
    if _SECCO_NO.search(base) and not (re.search(r"\bno\s*\Z", base) and re.match(r"(?:a|al|el|la|los|las)\b", prima[len(base):]) and _retta(frase, len(base), eventi) is not None):
        if _CASELLA_VIA.search(re.sub(r"\w+\s*\Z", "", base)):   # «togli senza uova», «non serve piu' il pasto senza uova»
            return False
        return False if _NON_CI_VA.match(dopo) or _smentita(dopo) else True
    if _SECCO_SI.search(base):
        return False
    if _CON.search(base) and re.search(r"\b(?:senza|without|sin|sans|ohne|sem)\b", prima):   # «senza latte ma con le uova»
        return False
    if coda is not None:
        return coda
    if _AL_POSTO.search(base):
        return True if _DA_DARE.search(frase) and not re.search(r"\bmett", frase) else None
    if _AMBIGUO.search(base):   # «togli le uova»: dal piatto, o dalla scheda dove c'e' scritto «Senza uova»?
        return True if re.search(rf"\b{_TOGLI}\s*\Z", base) and _DAL_MENU.match(dopo) else None
    if _TRANNE.search(base):
        return True if regge is None else not regge
    if _NE.search(base):
        return True if regge is None else regge
    if _NON.search(base):
        return None if regge is None else not regge
    if m := _BENSI.search(base):   # «non e' allergico alle uova ma al latte»
        ultimo = [e for e in eventi if e[1] <= m.start() + 1]
        return None if regge is None or not ultimo or not re.match(r"(?:non|not|no|nao|nicht|n'|isn't|aren't|ya|ja|can't|cannot)\b", ultimo[-1][3]) else not regge
    if regge is not None and (nuova := _ripreso(dopo)) is not None:
        return nuova
    return regge if regge is not None else _ripreso(dopo)


def _coda_del_verbo(dopo: str) -> bool:
    """«gegen Milch allergisch, nicht gegen Eier»: il pezzo dopo dice ancora qualcosa di questa cosa?"""
    return bool(re.match(rf"\A {_MALATTIA}", dopo))


def _coda(dopo: str, ultimo: tuple | None = None) -> bool | None:
    """«…il latte no», «le uova le puo' mangiare», «il latte che non puo' prendere»: lo dice subito dopo."""
    if m := _CODA_SECCA.match(dopo):
        no = m["che"] in ("no", "mai", "niente", "nein", "non", "nao", "never")
        if ultimo and _FA_MALE.search(ultimo[3]):   # «solo il latte gli fa male, le uova no»: le uova no, non gli fanno male
            return None if ultimo[2] and not no else not no
        return no
    pezzo = re.split(r"[,:]|\s(?:ma|pero|mentre|perche|but|because|aber|mais|mas|e|ed|and|y|et|und|o|or)\s", dopo, maxsplit=1)[0]
    for m in _tutti(pezzo)[:1]:
        in_mezzo = [p for p in _PIENA.findall(pezzo[:m.start()]) if p not in _PICCOLE]
        if len(in_mezzo) <= 2:
            return bool(m["no"])
    return None


def _smentita(dopo: str) -> bool:
    """«C'è «Senza uova», ma può mangiarle», «… ma è un errore»."""
    return bool(_SMENTITA.match(dopo)) or _ripreso(dopo) is False


def _ripreso(dopo: str) -> bool | None:
    """«Il latte, non lo può prendere»: la frase dopo parla ancora di lui, con «lo», «le», «mangiarle»."""
    m = re.match(r"\A[^,:]{0,20}(?:,|:|\s(?=ma\b|pero\b|but\b))", dopo)
    if not m:
        return None
    seguito = dopo[m.end():]
    seguito = seguito[_RIPRESA.match(seguito).end():]
    for e in _tutti(seguito[:90])[:1]:
        if e.start() <= 4 and _CON_LUI.search(e[0] + " " + " ".join(re.findall(r"\w+", seguito[e.end():e.end() + 24])[:1])) and not _PIENA.match(re.sub(rf"\A{_CLIT} ", "", seguito[:e.start()])):
            return bool(e["no"])
    return None


def _retta(frase: str, i: int, eventi: list[tuple[int, int, bool, str]]) -> bool | None:
    """Quello che ha detto prima vale anche qui? «Non puo' mangiare uova, latte e noci»: si'. «… il latte, la mamma porta le uova»: no."""
    prima = [e for e in eventi if e[1] <= i + 1]
    if not prima:
        return None
    da, a, no, _detto = prima[-1]
    if _NON_E_VERO.search(frase[:da]):
        no = not no
    mezzo = re.sub(r"\b(?:tranne|eccetto|salvo|fuorche|a parte|esclus[oaie]|except(?: for)?|non|not|nicht|nao|no|pas|ma|bensi|but|sondern|sino|mas|mais|ne|ni|nem|nor|nemmeno|neanche|neppure|compres[oaie])\b", " ", frase[a:i])
    if _AVVERSO.search(frase[a:i]) and not re.search(r"\b(?:ma|but|mais|mas|pero|aber|sondern|sino|bensi)(?: (?:e'?|it's|c'est|es))?(?: (?:non|not|no|nao|pas|nicht|nemmeno|neanche))?\s*\Z", frase[a:i]):
        return None
    if _DEL_SOGGETTO.search(_detto) and _DIVIDE.search(frase[a:i]) and not re.search(r"\b(?:con|with)\b", frase[a:i]):
        return None
    pezzi = [[p for p in _PIENA.findall(x) if p not in _PICCOLE] for x in _DIVIDE.split(mezzo)]
    if len(pezzi) > 1 and re.search(r"\b(?:ha|hanno|ho|da|danno|fa|fanno|c'e|e')\b[^,:]*\Z", mezzo) or len(pezzi) > 1 and [p for p in pezzi[-1] if not re.fullmatch(_MANGIA + r"|comer|tomar|beber|manger|boire|prendre|eat|drink|have|trinken|essen", p)] or len(pezzi[-1]) > 4 or any(len(x) > 4 for x in pezzi[:-1]):
        return None
    return no


def non_puo_averla(cosa, detto) -> bool | None:
    """Di «latte» l'utente dice che non si puo' avere (True), che si puo' (False), o non si capisce (None). Vale l'ultima cosa che dice."""
    if not isinstance(detto, str) or not isinstance(cosa, str) or not _cosa(cosa := _piatta(cosa[:60]).strip()):
        return None
    testo, trovato = _piatta(detto[:4000]), None
    if cosa.startswith("latte"):   # «beve solo latte senza lattosio», «latte di soia»: e' un'altra cosa
        testo = re.sub(r"\blatte (?:senza lattosio|delattosat\w*|(?:di |d')(?:soia|mandorl\w*|riso|cocco|avena))", "altro", testo)
    if re.search(r"glutin|gluten", cosa):   # «e' celiaca»
        testo = re.sub(r"\b(?:celiac|coeliac|zoliakie)\w*", f"allergico al {cosa}", testo)
    for frase in _FRASE.split(testo):
        if frase.strip() and not _FORSE.search(frase) and not frase.endswith("?"):   # «puo' mangiare le noci?»: lo chiede
            for qui in _in_frase(frase[:1500], cosa):
                trovato = trovato if qui is None else qui
    return trovato
