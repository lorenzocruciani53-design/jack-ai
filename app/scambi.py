"""«Al posto dei finocchi le arance», «arriva giovedì ma giovedì non c'è nessuno, falla arrivare sabato» (26/12/2026).

Provando Jack con un'AI vera, nel sito di una cassetta di verdura. L'utente nomina tutte e due le cose, quella di adesso e quella che vuole: Jack ha lasciato «giovedì», ha premuto «Salva il giorno», il sito ha risposto
«cambiato», e la consegna e' rimasta il giorno in cui in casa non c'e' nessuno. Il controllo prima di «Salva» taceva: «giovedì» l'utente l'aveva detto.
- ruoli(): fra i nomi delle scelte (o delle caselle, o delle voci di un menu), quelle che vuole adesso e quelle che non vuole piu'.

Nel dubbio nessuna delle due: chi lo usa resta zitto. Solo regole, in sei lingue. Sta sul server."""
from __future__ import annotations

import re

from . import ora_giusta, pc_pagina
from . import spunte as le_spunte

_GIORNI = ("lunedi|monday|montag|lundi|lunes|segunda-feira", "martedi|tuesday|dienstag|mardi|martes|terca-feira", "mercoledi|wednesday|mittwoch|mercredi|miercoles|quarta-feira", "giovedi|thursday|donnerstag|jeudi|jueves|quinta-feira",
           "venerdi|friday|freitag|vendredi|viernes|sexta-feira", "sabato|saturday|samstag|sonnabend|samedi|sabado", "domenica|sunday|sonntag|dimanche|domingo")
_CORTI = ("lun|mon|mo", "mar|tue|di", "mer|wed|mi", "gio|thu|do|jeu|jue", "ven|fri|fr|vie", "sab|sat|sa|sam", "dom|sun|so|dim")   # solo nei nomi delle scelte: «gio 7 gen»
_MESI = ("gennaio|january|januar|janvier|enero|janeiro", "febbraio|february|februar|fevrier|febrero|fevereiro", "marzo|march|marz|mars|marco", "aprile|april|avril|abril", "maggio|may|mai|mayo|maio", "giugno|june|juni|juin|junio|junho",
         "luglio|july|juli|juillet|julio|julho", "agosto|august|aout", "settembre|september|septembre|septiembre|setembro", "ottobre|october|oktober|octobre|octubre|outubro", "novembre|november|noviembre|novembro",
         "dicembre|december|dezember|decembre|diciembre|dezembro")
_PICCOLE = frozenset("di del della dei delle degli dello da al alla con per il la lo le gli un una the of and with for der die das und mit les des et el los las y os as em".split())
# le paroline fra il verbo e la cosa: «sposta la consegna a quella di», «fammi mettere le»
_POI = (r"(?:(?:il|lo|la|i|gli|le|un|una|uno|di|del|dello|della|dei|degli|delle|al|allo|alla|ai|agli|alle|per|con|in|su|sul|sulla|nel|nella|da|quell[aoie]|sede|giorno|piano|taglia|colore|"
        r"the|of|on|for|to|at|with|der|die|das|den|dem|des|am|zum|zur|von|vom|fur|auf|mit|les|au|aux|du|de|en|el|los|las|o|a|os|as|do|dos|das|ao|em|no|na|para|por) |(?:l|d|dell|all|dall|nell|sull)'){0,4}$")
_CAMBIA = (r"(?:spost\w*|anticip\w*|posticip\w*|rimand\w*|rinvi\w*|trasfer\w*|pass(?:a|are|ami|alo|ala|iamo)|cambi\w*|sostitu\w*|move|shift|postpone|reschedule|change|switch|push|verschieb\w*|verleg\w*|wechs\w*|ander[en]\w*|deplac\w*|report[ez]\w*|decal\w*|"
           r"mov\w*|muev\w*|adi[ae]\w*|mud[ae]\w*|troqu\w*|troc\w*)")
# «Invece di giovedì» sì, «invece giovedì va bene» no: ci vuole il «di»
_AL_POSTO = (r"(?:(?:al posto|invece|in luogo|instead|in place|anstelle|au lieu|a la place|en lugar|en vez|em vez|no lugar) (?=(?:di|del|dello|della|dei|degli|delle|of|von|der|des|de|du|do|da|dos|das) |(?:d|dell)')|"
             r"(?:anziche|(?:invece|al posto) che(?: di| a| da)?|piuttosto che|rather than|anstatt|statt|plutot que) )")
_RIMPIAZZA = r"(?:sostitu\w*|cambi\w*|rimpiazz\w*|scambi\w*|replace|swap|change|ersetz\w*|tausch\w*|remplac\w*|reemplaz\w*|cambi\w*|substitu\w*|troqu\w*|troc\w*)"
_CON = re.compile(r"^[^.;!?]{0,30}?\b(?:con|with|for|to|durch|gegen|mit|in|auf|par|contre|por)\b")
_SE = re.compile(r"\b(?:se|if|wenn|falls|nel caso|in caso|qualora)\b|^ ?si (?:le|el|la|no|on|nous|je|hay)\b")
# ---- non la vuole (piu')
_VIA_PRIMA = re.compile("|".join((
    rf"\b{_AL_POSTO}{_POI}", rf"\b(?:non|not|nicht|pas|nao|mica|no|niente|basta|basta con)(?: piu| mehr| plus| mas| mais)? {_POI}",
    rf"\bnon (?:(?:lo|la|li|le|ne|ci|mi|gli|si|ce) )?(?:vogl\w*|vuol\w*|serv\w*|mett\w*|prend\w*|poss\w*|va|vanno|piac\w*|mangi\w*|us[aio]\w*)(?: piu| bene)? {_POI}",
    rf"\b(?:don't|do not|doesn't|does not|no longer|can't|cannot|won't) (?:want|need|like|eat|use|put|do|make)(?: it)? {_POI}", rf"\b(?:kein\w{{0,2}}|ohne|plus de|pas de|sans|sin|sem|ya no|without|senza) {_POI}",
    rf"\b(?:no quier\w+|nao quer\w*|ne veu\w+ p(?:as|lus)|will nicht) {_POI}",
    rf"\b(?:togli\w{{0,5}}|leva\w{{0,5}}|elimin\w{{0,5}}|rimuov\w{{0,5}}|cancell\w{{0,5}}|remove|drop|take (?:off|out)|entfern\w*|enlev\w*|retir\w*|quit[ae]\w*|remov\w*) {_POI}")))
_VIA_DOPO = re.compile(
    r"^,? ?(?:(?:qui|li|la|a casa|in casa|proprio|purtroppo|pero|invece|io|noi|da noi) ){0,2}(?:"
    r"non (?:(?:lo|la|li|le|ne|ci|mi|gli|si|ce) )?(?:vogl|vuol|piac|mangi|bev|poss|riesc|serv|interess|us[aio]|van?n?o? (?:bene|piu)|entr|calz|st(?:a|anno|ava)\b|diger|toller|c'e (?:nessun|mai|piu)|ci (?:sono|siamo|sto|sta)\b|sono (?:a|in) casa|siamo (?:a|in) casa|ho tempo|abbiamo tempo)|"
    r"(?:no|nein|nao)\b(?! (?:problem|lo |hay problema))|(?:(?:i|we|it|that|he|she|they) )?(?:can't|cannot|doesn't work|does not work|won't work|doesn't suit|is no good|isn't good|am not|are not|aren't)\b|(?:nobody|no one|there is nobody|there's nobody|nadie|ninguem|personne|niemand)\b|"
    r"(?:geht|passt|kann|konnen|ist|sind|haben|essen|mogen) (?:\w+ ){0,3}(?:nicht|niemand|keiner)\b|(?:je|on|nous|ca|il|elle|ils) (?:ne |n')\w+ (?:\w+ )?(?:pas|plus|personne)\b|(?:non|pas)$)")
_NON_E_UN_NO = re.compile(r"^[^.;!?]{0,20}\b(?:problem\w*|dimentic\w*|scord\w*|mancar\w*|forget|vergiss|vergess\w*|oubli\w*|olvid\w*|esque[cç]\w*)\b")
_STATO = re.compile(r"\b(?:arriv[ao]\w*|er[ao]|erano|e|sono|sta|c'e|ce l'ho|abbiamo|ho|avevo|avevamo|fissat\w|prenotat\w|previst\w|programmat\w|segnat\w|adesso|ora|attualmente|is|was|are|it's|arrives|booked|scheduled|currently|now|ist|war|kommt|"
                    r"derzeit|jetzt|est|etait|prevue?|es|era|llega|esta|chega|marcad\w) " + _POI)
_MA = re.compile(r"^[^.;!?]{0,30}?\b(?:ma|pero|but|aber|mais|mas|solo che|peccato)\b")
_DA = re.compile(rf"\b{_CAMBIA}\b[^.;!?]{{0,60}}\b(?:da|dal|dallo|dalla|dai|dagli|dalle|from|von|vom|de|du|del|desde|do|dos) ?{_POI}|\b{_CAMBIA}\b[^.;!?]{{0,60}}\bdall'{_POI}")
# ---- la vuole
_SI_CAMBIO = re.compile(rf"\b(?<!non )(?<!n't )(?<! not )(?<!no )(?<!nao )(?<!non la )(?<!non lo )(?<!non mi )(?<!non ci ){_CAMBIA}\b[^.;!?]{{0,60}}?(?:\b(?:a|al|allo|alla|ai|agli|alle|in|con|per|to|for|on|with|auf|zu|zum|zur|nach|mit|au|aux|en|par|pour|para|ao|aos|por|pelo|pela) |\ball'){_POI}")
_SI_FALLA = re.compile(rf"\b(?:fall[aoie]|farl[aoie]|fatel[aoie]|fammi|fammel[aoie]|facci|fateci|fatemi|fai|fare|far|have it|get it|lass\w* (?:sie|es|ihn)|faites|fais|haz(?:la|lo)?|faca) (?:\w+ ){{1,3}}{_POI}")
_SI_PRIMA = re.compile(rf"\b(?:mett\w*|aggiung\w*|vorre\w*|vogl\w*|vuole|pref[ei]\w*|scegl\w*|prend\w*|prenot(?:a|ami|are|ala|alo|ale|ali|iamo)|facciamo|meglio|piuttosto|anzi|put|add|want|would like|choose|pick|make it|take|book|nimm|nehm\w*|mocht\w*|"
                       rf"lieber|mets|mettez|veux|voudr\w*|ajout\w*|choisi\w*|pon(?:me|er|ga)?|quier\w*|anad\w*|elig\w*|mejor|ponh\w*|quero|queremos|adicion\w*|escolh\w*|melhor) (?:\w+ )?{_POI}")
_SI_DOPO = re.compile(rf"^,? ?(?:{_AL_POSTO}|(?:e non|and not|und nicht|et pas|y no|e nao)\b|(?:va|vanno|andrebbe) (?:bene|benissimo|meglio)\b|(?:works|is fine|is good|passt|geht)\b|(?:si|yes|ja|oui|sim|ok)(?=$|[,.;!]| (?:e|ma|pero|y|et|und|and|mas)\b))")
_OPPURE = re.compile(rf"\b(?:o|od|oppure|or|oder|ou) {_POI}")
_UN_INIZIO = re.compile(r"\b(?:da|dal|dallo|dalla|dai|dalle|from|von|vom|du|del|desde|do|fino a|entro|prima (?:di|del)|dopo(?: il| la)?|by|before|after|until|bis|vor|nach|avant|apres|antes de|despues de) ?$|\bdall'$")
_E_NON = re.compile(rf"^,? ?(?:(?:e|and|und|et|y) )?(?:non|not|nicht|pas|no|nao|mica)(?: piu| mehr| plus| mas| mais)? {_POI}")
_SI_MA = re.compile(rf"\b(?:ma|bensi|but|sondern|mais|sino|mas) {_POI}")
_SUBITO_DOPO = re.compile(rf"^[ ,]{{0,2}}{_POI}")


_TOLTO = re.compile(rf"\b{_RIMPIAZZA} {_POI}")   # «sostituisci le mele con le pere»


def _radice(p: str) -> str:
    return re.escape(p[:-1]) + "[a-z]{0,2}" if len(p) >= 5 else re.escape(p[:-1]) + "[a-z]" if len(p) == 4 and p[-1] in "aeio" else re.escape(p)


def _chiavi(nome: str) -> list[str]:
    """Come lo direbbe l'utente: «sabato 9 gennaio» -> col giorno del mese, o col giorno della settimana; «Finocchi» -> finocchio."""
    n = pc_pagina.piano(nome).strip(" .:*")
    if not n or le_spunte.di_che(n):   # «Senza latte»: ci pensa spunte.py
        return []
    chiavi = [rf"(?:(?<=\bil )|(?<=\bal )|(?<=\bdal )|(?<=\bthe )|(?<=\bam )|(?<=\ble )|(?<=\bel )|(?<=\bdia )){g}(?:st|nd|rd|th|°)?(?![\w:.,/-]?\d|\w| ?(?:euro|€|%|person))|(?<![\w:.,/-]){g}(?:st|nd|rd|th|\.)? (?:di |of |de )?(?:{_MESI[m - 1]})\b|(?<![\d/]){g:0>1}/0?{m}(?![\d])"
              for m, g in list(ora_giusta.giorni_detti(nome))[:1]]
    for i, tutti in enumerate(_GIORNI):
        if re.search(rf"\b(?:{tutti})\b", n) or re.match(rf"(?:{_CORTI[i]})\.? ?\d", n):
            chiavi.append(rf"(?<!\w)(?:{tutti})(?!\w)")
            break
    if chiavi:
        return chiavi
    parole = [p for p in re.findall(r"[^\W_]{2,}", re.split(r" [-–—(]|[:,(]", n)[0]) if p not in _PICCOLE][:5]
    if not any(len(p) >= 4 and not p.isdigit() for p in parole):
        return []
    return [r"(?<!\w)" + r" (?:\w{1,3} |\w{1,4}')?".join(map(_radice, parole)) + r"(?!\w)"]


# «Il pirata da 8 anni non gli entra più: cambialo con quello da 10»: fra «8 anni», «10 anni», «12 anni» il numero basta, se e' detto come si dice una misura. Un numero solo e nudo no: «tre costumi», «ho 10 euro».
_MISURA = re.compile(r"(?:taglia |misura |numero |n\.? |size |taille |talla |tamanho |grosse )?(\d{1,4}(?:[.,]\d{1,2})?)(?: ?([a-z]{1,12}\b|\"|°))?(?=$|[^\w.,:/]|[.,:](?!\d))")
_LETTERA = re.compile(r"(?i)(?:taglia |size |taille |talla |tamanho |grösse |größe )?([2-5]?x{0,3}[sl]|m|medium|small|large)(?=$|[^\w.,:/'’])")
_LETTERE = re.compile(r"(?<![\w'’.])([2-5]?X{0,3}[SL]|M)(?![\w'’]|\.\w)")   # «da M a L»: solo maiuscole, se no «la l» e' un errore di battitura
_COME_UNA_MISURA = (r"(?<![\w'])(?:(?:quell[oaie]|(?:the )?one|das|die|der|den|celui|celle|el|la|o|a|un[ao]?|il) (?:da|di|del|della|for|size|in|fur|in grosse|en|de|talla|taille) |(?:da|di) |"
                    r"(?:taglia|misura|numero|formato|size|grosse|nummer|taille|pointure|talla|numero|tamanho)(?: (?:e|di|da|del|della|la|il|de))? ")
_CON_L_ARTICOLO = "|".join(rf"(?<=\b{p} )" for p in "il al a dal da del un uno col the to das die den auf zu le au el o ao".split())


def _misure(nomi: list[str]) -> dict[str, str]:
    """{«10 anni»: come lo direbbe l'utente col solo numero}, quando le scelte sono tutte misure della stessa cosa."""
    lette = {n: m for n in nomi if (m := _MISURA.match(pc_pagina.piano(n).strip(" .:*")))}
    if len(lette) < 2 or len({m[2] or "" for m in lette.values()}) > 1 or len({m[1] for m in lette.values()}) < len(lette) or len(lette) < len(nomi):
        return {}
    unita = next(iter(lette.values()))[2] or ""
    dopo, non = rf"(?: ?{re.escape(unita)})?" if unita else "", r"(?![\w°%]|[.,:/-]\d| ?(?:€|\$|£|euro|minut|or[ae]\b|giorn|person|volt|pezz)" + rf"| (?:{'|'.join(_MESI)})\b)"
    if len(unita) > 1 and re.fullmatch("|".join(_MESI), unita) or unita in ("gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic", "jan", "may", "jun", "jul", "aug", "sep", "oct", "dec"):
        return {}   # «3 febbraio», «4 febbraio»: sono giorni
    return {n: rf"{_COME_UNA_MISURA}{'|' + _CON_L_ARTICOLO if not unita and float(m[1].replace(',', '.')) > 31 else ''}){re.escape(m[1])}{dopo}{non}" + (rf"|(?<![\w.,:/-]){re.escape(m[1])} ?{re.escape(unita)}(?!\w)" if unita else "") for n, m in lette.items()}


def _posti(t: str, nomi: list[str]) -> list[tuple[int, int, str]]:
    """Dove l'utente li ha nominati. Se una parola vale per due («sabato», e ci sono due sabati) non si sa di quale parla."""
    trovati: dict[tuple[int, int], list[str]] = {}
    misure = _misure(nomi)
    for nome in nomi:
        for chiave in [misure[nome]] if nome in misure else _chiavi(nome):
            if posti := [m.span() for m in list(re.finditer(chiave, t))[:12]]:
                for p in posti:
                    trovati.setdefault(p, []).append(nome)
                break   # «il 9»: e' piu' preciso di «sabato»
    lunghi = sorted(trovati, key=lambda p: (p[0], -p[1]))
    return [(da, a, trovati[da, a][0]) for da, a in lunghi if len(set(trovati[da, a])) == 1 and not any(x <= da and a <= y and (x, y) != (da, a) for x, y in lunghi)]


def _frase(t: str, da: int, a: int) -> tuple[str, str]:
    inizio = max((t.rfind(c, 0, da) for c in ".;!?"), default=-1) + 1
    fine = min((k for c in ".;!?" if (k := t.find(c, a)) >= 0), default=len(t))
    return t[max(inizio, da - 110):da], t[a:min(fine, a + 70)]


def _a_lettere(detto: str, nomi: list[str]) -> tuple[str, dict[str, str]]:
    """«S», «M», «L»: nel testo si riconoscono finche' sono maiuscole, e poi diventano parole che non si confondono. ({} = non sono taglie)."""
    taglie = {n: m[1].lower() for n in nomi if (m := _LETTERA.match(n.strip()))}
    if len(taglie) < 2 or len(taglie) != len(nomi):
        return detto, {}
    return _LETTERE.sub(lambda m: f"tg{m[1].lower()}tg", detto[:4000]), {f"tg{t[:1] if len(t) > 4 else t}tg": n for n, t in taglie.items()}


def _chi(nomi) -> list[str]:
    return [n for n in dict.fromkeys(str(x) for x in nomi or [] if x) if len(n) <= 120][:150]


def _pari(detto: str) -> str:
    return pc_pagina.piano(re.sub(r"\s*\n\s*", ". ", detto[:4000])).replace("’", "'").replace("pero'", "pero")


def nominate(detto, nomi) -> list[str]:
    """Quelle che l'utente ha detto, per dire di si', di no o cosi' per dire."""
    if not isinstance(detto, str) or not detto.strip():
        return []
    detto, chiaro = _a_lettere(detto, nomi := _chi(nomi))
    return [chiaro.get(n, n) for n in dict.fromkeys(n for _da, _a, n in _posti(_pari(detto), list(chiaro) or nomi))]


def ruoli(detto, nomi) -> tuple[list[str], list[str]]:
    """(quelli che vuole adesso, quelli che non vuole piu'), fra i nomi che ha davanti. Uno di cui non si capisce non sta in nessuna delle due."""
    if not isinstance(detto, str) or not detto.strip():
        return [], []
    detto, chiaro = _a_lettere(detto, nomi := _chi(nomi))
    if chiaro:
        vuole, via = ruoli(detto, list(chiaro))
        return [chiaro[n] for n in vuole], [chiaro[n] for n in via]
    t = _pari(detto)
    posti = _posti(t, nomi)
    if not posti:
        return [], []
    come: dict[str, set] = {}
    prima_via = -1   # dove finisce l'ultima che non vuole, nella stessa frase
    for i, (da, a, nome) in enumerate(posti):
        prima, dopo = _frase(t, da, a)
        mezzo = t[a:posti[i + 1][0]] if i + 1 < len(posti) else ""
        da_via = t[prima_via:da] if prima_via >= 0 and not re.search(r"[.;!?]", t[prima_via:da]) else None
        poi = t[a:posti[i + 1][0]] if i + 1 < len(posti) else dopo
        if _SE.search(prima):   # «se giovedì non va bene, mettila sabato»: dipende
            ruolo = ""
        elif _VIA_PRIMA.search(prima) or _TOLTO.search(prima) and _CON.search(poi) or _VIA_DOPO.search(dopo) and not _NON_E_UN_NO.search(dopo) or _DA.search(prima) and not _SI_CAMBIO.search(prima[prima.rfind(" da"):]) or _STATO.search(prima) and _MA.search(dopo):
            ruolo = "via"
        elif _SI_FALLA.search(prima) or _SI_CAMBIO.search(prima):
            ruolo = "cambio"
        elif _SI_PRIMA.search(prima) and not _UN_INIZIO.search(prima) or not _OPPURE.search(prima) and _SI_DOPO.search(dopo) or mezzo and _E_NON.search(mezzo) or da_via is not None and (_SI_MA.search(da_via) or _SUBITO_DOPO.search(da_via)):
            ruolo = "si"
        else:
            ruolo = "stato" if _STATO.search(prima) else ""
        if ruolo == "via":
            prima_via = a
        come.setdefault(nome, set()).add(ruolo)
    cambia = any("cambio" in r for r in come.values())
    vuole, via = [], []
    for nome, r in come.items():
        si, no = bool(r & {"si", "cambio"}), "via" in r or "stato" in r and cambia
        if si != no:
            (vuole if si else via).append(nome)
    return vuole, via
