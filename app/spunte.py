"""Le caselle da spuntare: quelle che ha chiesto l'utente, e quelle che Jack dice di aver spuntato (26/12/2026).

Con un'AI vera, nel programma di una mensa: «non è allergico alle uova, è il latte che non può prendere». Ha tolto «Senza uova», «Senza latte» non l'ha mai toccata, ha salvato, e ha risposto «spuntata Senza latte».
- «Senza latte» si vuole quando del latte si dice di no: prima «il latte che non può» passava per un «no, grazie» alla casella;
- com'erano le caselle quando ha salvato si sa: se la risposta dice un'altra cosa si ferma, con la chiamata che le mette a posto; se la ripete uguale, la verita' va in fondo.
Solo regole: le caselle le legge il PC."""
from __future__ import annotations

import json
import re

from . import alle_italiano, pc_pagina, si_puo_avere

_DICE_DI_NO = re.compile(r"^(?:senza|niente|no|without|sin|sans|ohne|sem)\s+(?P<x>[^\n]{3,60})$")
_LIBERO = re.compile(r"^(?P<x>[^\n]{3,40}?)[ -]?(?:free|frei)$")
_PEZZI = re.compile(r"[.;:!?\n()«»\"]+|,|\b(?:ma|pero|invece|mentre|bensi|but|instead|aber|sondern|mais|sino)\b")


def _radici(cosa: str) -> list[str]:
    return [p if len(p) < 4 else p[:-1] for p in re.findall(r"[^\W\d_]{3,}", cosa) if p not in ("del", "della", "dei", "delle", "con", "per", "the", "and", "und")]


def di_che(nome) -> str:
    """«Senza latte» -> «latte», «Gluten free» -> «gluten». "" = una casella come le altre."""
    n = pc_pagina.piano(nome).strip(" .:*")
    m = _DICE_DI_NO.match(n) or _LIBERO.match(n)
    return m["x"].strip() if m else ""


def la_vuole(nome, detto) -> bool | None:
    """Una casella che dice di no a qualcosa: True = va spuntata, False = va tolta. None = e' una casella come le altre, o l'utente non ne ha parlato."""
    return si_puo_avere.non_puo_averla(cosa, detto) if (cosa := di_che(nome)) else None


_TOGLILA = re.compile(r"\b(?:togli\w*|leva\w*|rimuov\w*|elimin\w*|disattiv\w*|deselezion\w*|non (?:(?:lo|la|li|le|ne|gli|ci|si|mi) ){0,2}(?:vuole|vogliono|voglio|vuol|serve|servono|interessa)(?: piu)?|niente|senza|remove|untick|uncheck|"
                      r"doesn't want|don't want|no longer)\b(?P<mezzo>[^.;:!?\n]{0,42})$")


# «Niente pubblicità», e nel modulo c'e' gia' spuntata «Voglio ricevere le offerte dei negozi del centro»: e' la stessa cosa detta con altre parole (26/12/2026).
_DI_PUBBLICITA = r"(?:pubblicit|reclam|offert|newsletter|promozion|promo\b|sconti\b|marketing|spam\b|commercial|advertis|ads\b|offers?\b|deals\b|werb(?:ung|e)|angebot|publicit|offres?\b|publicidad|ofertas?\b|promoc)"
_CASELLA_DI_PUBBLICITA = re.compile(rf"\b{_DI_PUBBLICITA}|\bnovita\b|\b(?:latest|our) news\b|\bneuigkeiten\b|\bnovedades\b|\bnouveautes\b|\bnovidades\b|\btenetemi aggiornat|\bkeep me (?:updated|posted|informed)\b")
_LA_MANDANO = re.compile(r"\b(?:ricev\w*|iscriv\w*|voglio|vorrei|desider\w*|acconsent\w*|autorizz\w*|accett\w*|consens\w*|invi\w*|mandat\w*|mail|sms|aggiornat\w*|informat\w*|newsletter|receive|subscribe|sign me up|send me|agree|consent|want|keep me|"
                         r"erhalten|abonnier\w*|zusend\w*|mochte|einverstanden|recevoir|abonn\w*|accept\w*|souhait\w*|recibir|suscrib\w*|quiero|acept\w*|receber|subscrev\w*|quero|aceit\w*)\b")
_QUELLA = rf"(?:{_DI_PUBBLICITA}|novita\b|news\b|updates\b|mailing|neuigkeiten|novedades|nouveautes|novidades)"   # come la chiama chi scrive
_PRONOMI = r"(?:(?:me|te|ce|lo|la|li|le|ne|ci|si|mi|gli) ){0,2}"
_NIENTE_PUBBLICITA = re.compile(rf"\b(?:nient\w*|nessun\w*|no|senza|basta|evit\w*|togli\w*|leva\w*|lascia\w* (?:perdere|stare)|non {_PRONOMI}(?:voglio|vuole|vogliamo|vogliono|interessa\w*|serv\w*|mand\w*|invi\w*|iscriv\w*|dev\w* arrivare)|without|don't (?:want|send|need|sign)|do not (?:want|send|need|sign)|"
                                rf"not? (?:any )?|keine?\w*|ohne|pas de|sans|sin|nada de|sem)\s(?:[^\W\d_]{{1,12}}\s){{0,3}}{_QUELLA}|"
                                # «le novità non mandarmele, per carità», «la newsletter anche no» (26/12/2026)
                                rf"\b{_QUELLA}\w{{0,8}}(?:\s[^\W\d_]{{1,12}}){{0,3}}?[,:]?\s(?:anche |grazie |direi |proprio ){{0,2}}(?:no\b(?! problem)|niente\b|non {_PRONOMI}(?:vogli\w*|vuol\w*|vorre\w*|interess\w*|serv\w*|mand\w*|invi\w*|spedi\w*|far\w*|import\w*)|"
                                r"don't|do not|not (?:wanted|needed|interested)|faccio (?:volentieri )?a meno|nein\b)|"
                                r"\bnon (?:mi |ci |lo |la )?iscriv\w* (?:a|ad|in) (?:niente|nulla|nessun\w*)\b|\b(?:don't|do not) sign (?:me|us) up (?:for|to) anything\b")
_LA_VUOLE_PUBBLICITA = re.compile(rf"\b(?:si|iscriv\w*|voglio|vorrei|vuole|mand\w*|mi interess\w*|ok (?:al|al)la|subscribe|sign me up)\s(?:[^\W\d_]{{1,12}}\s){{0,3}}{_QUELLA}|\b{_QUELLA}\w{{0,8}}\s(?:si\b|(?:le |la |mi |ci )(?:voglio|interess\w*))")


def di_pubblicita(nome, detto) -> bool:
    """Una casella che fa arrivare pubblicita', e l'utente ha detto che non ne vuole."""
    d = pc_pagina.piano(detto[:4000]) if isinstance(detto, str) else ""
    return _fa_arrivare_pubblicita(nome) and bool(_NIENTE_PUBBLICITA.search(d)) and not _LA_VUOLE_PUBBLICITA.search(_NIENTE_PUBBLICITA.sub(" ", d))


def _fa_arrivare_pubblicita(nome) -> bool:
    n = pc_pagina.piano(nome)
    return bool(_CASELLA_DI_PUBBLICITA.search(n) and _LA_MANDANO.search(n)) and not re.search(r"\b(?:non|niente|senza|no|not|don't|nicht|keine?|pas|sin|nao|sem)\b", n)


def pubblicita_non_chiesta(nome, detto) -> bool:
    """Quella casella non va proposta: ha detto di no, o non ne ha parlato proprio. «Mandatemi le novità del treno storico» e «prenota il treno storico» hanno in comune solo il treno (26/12/2026)."""
    return _fa_arrivare_pubblicita(nome) and (di_pubblicita(nome, detto) or not re.search(rf"\b{_QUELLA}|\biscriv|\bsubscrib|\bsign me up", pc_pagina.piano(detto[:4000]) if isinstance(detto, str) else ""))


_APRE = re.compile(r"\b(?:e|ed|poi|and|then|con|with|aggiung\w{0,6}|mett(?:i|ici|imi|ila|ilo|ere)|tien\w{0,4}|lascia\w{0,4}|includi|inserisci|add|keep)\b")
_SOLO_IL_SUO_NOME = re.compile(r"\s{0,3}(?:(?:e|ed|and|anche|pure|poi|il|lo|la|i|gli|le|l'|un|una|uno|the|any|a|also|dell[aeo]?|del|dei|di|quella|quello|casella|voce|opzione|servizio)\b['’]?\s{0,3}){0,4}\Z")
_ANCHE_NO = re.compile(r"\b(?:non|no|not|ne|nemmeno|neanche|neppure|nor|senza|without|niente|fuori|via|perdere|stare|togl\w*|lev\w*|rimuov\w*|elimin\w*|remove\w*|con (?:lei|lui|essa|esso|loro)|with (?:it|them)|insieme|che)\b")


def _comincia_un_altra(mezzo: str, nome: str) -> bool:
    """Fra «togli» e il nome della casella c'e' gia' un'altra cosa, e poi «e dammi», «con», «e in piu'»: questa la vuole. «Togli la colazione e la culla», «senza colazione e parcheggio» no: sono tutt'e due da togliere."""
    m = None
    for m in _APRE.finditer(mezzo):
        pass
    if m is None or not re.search(r"[a-z]{4}", _SOLO_IL_SUO_NOME.sub("", mezzo[:m.start()]) if m.start() else ""):
        return False
    if _ANCHE_NO.search(mezzo) or re.match(r"\s{0,3}(?:it\s)?(?:con|with)\b", mezzo) or len(re.findall(r"\b(?:con|with)\b", mezzo)) > 1:   # «non la voglio con funghi e con olive»: tutt'e due no
        return False
    return not _SOLO_IL_SUO_NOME.match(mezzo[m.start():]) or bool(re.search(r"\b(?:e|ed|poi|and|then)\s\Z", mezzo) and re.match(r"(?:aggiung|mett|tien|inclu|inseri|conferm|attiv|accett|iscriv|riserv|add\b|keep|include|confirm)", nome))   # la casella si chiama «Aggiungi la culla»: il verbo ce l'ha nel nome


_INVECE_NO = re.compile(r"\w{0,3},? (?:(?:invece|pero|proprio|quello|quella|stavolta|stanotte|stasera|per ora|grazie) ){0,2}no\b(?=\W*\Z|,| grazie| che | perche | quest)")


def _invece_no(nome, detto) -> bool:
    """«Il pranzo invece no, che a casa ci aspetta mia moglie», e la casella «Pranzo all'arrivo per tutti: polenta, 8 €» il sito l'ha gia' spuntata (AI vera, 27/12/2026: iscritti in tre, col pranzo)."""
    testa = re.match(r"\W*(\w{5,20})", pc_pagina.piano(nome)) if isinstance(nome, str) else None
    if not testa or not isinstance(detto, str):
        return False
    return any(_INVECE_NO.match(p, m.end()) for p in re.split(r"[.;:!?\n]", pc_pagina.piano(detto[:4000])) if p for m in re.finditer(rf"(?<!\w){re.escape(testa[1][:-1])}", p))


def non_la_vuole(nome, detto) -> bool:
    """«Il trasporto non lo vuole più», «togli la newsletter»: la casella «Trasporto» va tolta."""
    if _invece_no(nome, detto):
        return True
    if di_che(nome):
        return la_vuole(nome, detto) is False
    if di_pubblicita(nome, detto):
        return True
    radici = _radici(pc_pagina.piano(nome))
    if not radici or not isinstance(detto, str) or not any(len(r) >= 4 for r in radici):
        return False
    for p in (p.strip() for p in _PEZZI.split(pc_pagina.piano(detto[:4000])) if p):
        posti = [m.start() for r in radici for m in [re.search(rf"(?<!\w){re.escape(r)}", p)] if m]
        if len(posti) == len(radici) and re.match(r"\w*\s(?:si|yes)\b(?!\s(?:toglie|leva|puo))", p[max(posti):]):   # «togli la colazione e la culla sì»
            continue
        if len(posti) == len(radici) and ((m := _TOGLILA.search(p[:min(posti)])) and not _comincia_un_altra(m["mezzo"], p[min(posti):]) or re.search(r"^\w*\s(?:\w+\s)?non (?:(?:lo|la|li|le|ne|mi|ci|gli) ){0,2}(?:vuole|vogliono|voglio|vuol|serve|servono|interessa)\b", p[max(posti):])):
            return True
    return False


# ---- quello che sta per dire

_SPUNTATA = re.compile(r"\b(?:spuntat|selezionat|attivat|aggiunt|mess[oaie]|impostat|segnat|inserit|registrat|marcat|sceltt?|ticked|checked|selected|enabled|added|turned on|angekreuzt|aktiviert|ausgewahlt|marcad|activad|anadid|cochee?|selectionnee?|activee?|ajoutee?|ativad|adicionad)\w*")
_TOLTA = re.compile(r"\b(?:tolt|rimoss|levat|eliminat|deselezionat|disattivat|cancellat|esclus|al posto d|invece d|unticked|unchecked|deselected|disabled|removed|instead of|turned off|entfernt|abgewahlt|deaktiviert|quitad|desmarcad|desactivad|retiree?|decochee?|desactivee?|removid|desativad)\w*")
_NON_FATTA = re.compile(r"\bnon (?:l'ho|ho|le ho|li ho|sono|e|era|risult\w*|riesc\w*|c'e)\b|\bmanca\w*\b|\brest[ao]\w* da\b|\bda (?:spuntare|togliere|mettere|salvare)\b|\bdev[ei]\b|\bdovr\w*|\bvuoi\b|\bpuoi\b|\bpotre\w*|\bposso\b|\bprima\b|"
                        r"\b(?:not|haven't|didn't|wasn't|still need|should|would you|before)\b")
_CAMBIATA = re.compile(r"\b(?:cambiat|modificat|passat|diventat|aggiornat|corrett|changed|updated|switched|geandert|modifiee?|cambiad|alterad)\w*")
_E_BASTA = re.compile(r"\A[\s,]{0,4}+(?:(?:e|ed|and|und|et|y|o)\s{1,3}+)?(?:la |le |il |lo |also |anche )?\Z")
_COM_E = re.compile(rf"\s{{0,3}}+[:(=>,-]{{0,3}}+\s{{0,3}}+(?:(?:ora|adesso|e'?|risulta|resta|rimane|now|is|ist|jetzt|est|esta)\s{{1,3}}+){{0,3}}+(?P<non>(?:non|not|nicht|pas|no|nao)\s{{1,3}}+(?:piu\s{{1,3}}+)?)?(?:(?P<si>{_SPUNTATA.pattern[2:]})|{_TOLTA.pattern[2:]})")
_E_POI = re.compile(r"\s{0,4}+(?:(?:anche|pure|la|il|lo|le|i|gli|also|the|casella|caselle|voce)\s{1,3}+){0,3}+\Z")   # «tolto X e spuntato Y»: «spuntato» e' di Y
_NON_PRIMA = re.compile(r"\b(?:non|not|nicht|pas|no|nao)\s{1,3}(?:piu\s{1,3})?\Z")
_GENERICI = frozenset("altro altri attivo attiva tutti tutte tutto nessuno nessuna privacy consenso other none all active".split())


def _caselle(elenco: dict) -> dict[str, tuple[str, bool]]:
    return {pc_pagina.piano(v[1]).strip(): (v[1], not str(v[2]).startswith("non ")) for v in elenco.values() if v[0] in ("casella", "scelta") and v[1] and v[2]}


def segna(stato: dict, elenco: dict, esito) -> None:
    """Ha premuto «Salva», e il programma l'ha preso: com'erano le caselle un momento prima. Una scheda dopo l'altra: si tengono tutte."""
    if (caselle := _caselle(elenco or {})) and not _senza_risposta(esito):
        stato["spunte_salvate"] = [*(stato.get("spunte_salvate") or []), caselle][-30:]


# ---- quelle che nessuno ha nominato

# «Tutte tranne le mail», «solo le arance», «scegli tu»: li' cambiano anche quelle che non ha detto
_TANTE = re.compile(r"\b(?:tutt[eaio]|ogni|ognun[ao]|qualsiasi|qualunque|qualcosa|qualcun\w*|tranne|eccetto|salvo|esclus[oaie]|a parte|sol[oaie]|soltanto|solamente|unicamente|nient[e']? ?altro|nessun[ao']? ?altr\w*|a caso|a piacere|a scelta|a sorpresa|(?:scegli\w*|decidi|fai|vedi|pensaci|metti) tu|"
                    r"come (?:vuoi|ti pare|preferisci)|quell[eoi] che (?:vuoi|preferisci|ti|trovi|hai|c'e|sono)|all|every\w*|any (?:of|other)|anything|something|each|except|only|just the|nothing else|random|you (?:choose|pick|decide)|your choice|alle[sn]?|jede\w*|nur|au(?:ss|ß)er|etwas|sonst nichts|such dir|"
                    r"tous|toutes?|chaque|sauf|seulement|uniquement|quelque chose|rien d'autre|tod[oa]s?|cada|excepto|algo|nada mas|a tu gusto|apenas|exceto|mais nada)\b")
_UGUALE = re.compile(r"\b(?:tutt[oaie] )?(?:il |lo |la |le |gli |i )?(?:resto|altr[eoia]|rimanent[ei]|rest|others?|other ones|andere\w*|ubrige\w*|reste|autres?|demas|otr[oa]s)\b[^.;!?]{0,30}?\b(?:va|vanno|com'e|come (?:e|sono|sta|stanno|prima)|ugual\w*|cosi|lasci\w*|non (?:l[oaie] )?(?:tocc|cambi)\w*|"
                     r"fine|same|as (?:is|it is|they are)|alone|unchanged|unverandert|so lassen|bleib\w*|pareil|tel quel|comme|igual\w*)\b")
# senza queste non si va avanti, e le mette chi compila; la pubblicita' no
_CONSENSO = re.compile(r"\b(?:privacy|termini|condizioni|regolament\w*|informativa|dichiar\w*|accett\w*|acconsent\w*|autorizz\w*|consenso|ho letto|presa visione|maggiorenne|terms|conditions|agree|accept|consent|gdpr|policy|datenschutz|agb|akzeptier\w*|conditions generales|"
                       r"j'accepte|acepto|terminos|aceito|termos|non sono un robot|ricordami|remember me|resta connesso)\b")
_PUBBLICITA = re.compile(r"\b(?:newsletter|offert\w*|promo\w*|marketing|commercial\w*|pubblicit\w*|sconti|novita|offers?|partner\w*|werbung|publicit\w*)\b")


def _senza_risposta(esito) -> bool:
    return str(esito).startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON"))


def com_erano(stato: dict, chi: tuple, a: dict, prima: dict, adesso: dict, esito) -> None:
    """Com'erano le caselle quando la scheda si e' aperta. Cambiano da sole quando se ne apre un'altra, o quando «Salva» e' andato bene; un clic su una casella non conta: quello l'ha fatto Jack."""
    ora, erano = _caselle(adesso or {}), stato.setdefault("caselle_com_erano", {})
    vecchie = erano.get(chi)
    if _senza_risposta(esito):
        return
    if not ora:
        erano.pop(chi, None)
        return
    toccata, numero = pc_pagina.piano(pc_pagina.nome_pulito(re.sub(r"^\s*[a-z' ]{3,24}:\s", "", str(a.get("nome") or "")))), str(a.get("numero") or "")
    voce = next((v for v in (prima or {}).values() if toccata and v[1] and pc_pagina.piano(v[1]) == toccata), None) or ((prima or {}).get(int(numero)) if numero.isdigit() else None)
    stessa = vecchie is not None and set(vecchie) == set(ora)
    if stessa and (voce is None or voce[0] not in ("riga", "voce di elenco", "voce", "scheda", "link", "pulsante", "voce di menu")):   # una casella, un campo, un tasto, uno sguardo
        # Quelle che si sono mosse senza che nessuno le toccasse le ha mosse il programma: una riga scelta con un nome scritto un po' diverso, una casella che ne accende un'altra.
        sua, c = pc_pagina.piano(voce[1]) if voce else toccata, _caselle(prima)
        mosse = [n for n in ora if n in c and c[n][1] != ora[n][1] and n != sua]
        if mosse and (len(mosse) > 1 or not a.get("tasti")):
            vecchie.update({n: ora[n][1] for n in mosse})
        return
    if voce is not None and voce[0] in ("casella", "scelta") and not stessa and (c := _caselle(prima)):   # la prima volta che la si vede cosi'
        if set(c) == set(ora):
            erano[chi] = {n: v[1] for n, v in c.items()}
            return
    erano[chi] = {n: v[1] for n, v in ora.items()}


def cambiate(stato: dict, chi: tuple, elenco: dict, detto, nominate) -> list[str]:
    """Le caselle che non sono piu' com'erano, e di cui l'utente non ha parlato: provando a farne tornare sette Jack ha tolto la zucca e messo i broccoli (26/12/2026).
    [] = tutto come prima, o la richiesta riguarda anche le altre («tutte tranne…», «scegli tu»), o di caselle non parla per niente."""
    erano = (stato.get("caselle_com_erano") or {}).get(chi) or {}
    if not erano or not isinstance(detto, str) or not nominate or _TANTE.search(alle_italiano.senza(_UGUALE.sub(" ", detto))):
        return []
    fuori = []
    for n, (nome, si) in _caselle(elenco).items():
        if erano.get(n) in (None, si) or nome in nominate or any(v[0] == "scelta" and v[1] == nome for v in elenco.values()) or _CONSENSO.search(n) and not _PUBBLICITA.search(n):
            continue
        fuori.append(nome)
    return fuori


_AL_POSTO = re.compile(r"\b(?:invece (?:di|del\w{0,2}|che)|al posto (?:di|del\w{0,2})|prima (?:era\w*|c'era\w*|aveva)|instead of|rather than|statt|anstatt|anstelle|au lieu d\w{0,2}|en (?:vez|lugar) de|em vez d\w)\b[^()\n]{0,200}")


_AL_POSTO_DI = re.compile(r"\s{0,3}[(,:-]{0,2}\s{0,3}(?:al posto d|invece d|instead of\b|anstelle\b|statt\b|anstatt\b|au lieu d|en (?:vez|lugar) de|em vez d)")


def _com_era(frase: str, posti: list) -> list:
    """«Senza latte, Senza frutta secca (invece di Senza uova, Senza frutta secca)»: la seconda «Senza frutta secca» racconta com'era, e la frutta secca c'e' ancora. Presa per tolta, l'app l'ha fatta togliere davvero (AI vera, 27/12/2026)."""
    vecchi = [m.span() for m in _AL_POSTO.finditer(frase)]
    era = [p for p in posti if any(da <= p[0] < a for da, a in vecchi)]
    return [p for p in posti if p not in era or not any(q[2] == p[2] and q not in era for q in posti)] if era else posti


def dette(risposta, nomi) -> dict[str, bool]:
    """{casella: spuntata o tolta}, come lo dice la risposta. Quelle di cui non si capisce non ci sono."""
    testo = pc_pagina.piano(re.sub(r"[*_`«»\"“”]+", " ", str(risposta or "")[:8000]))
    nomi, fuori = sorted((n for n in nomi if len(n) >= 5 and n not in _GENERICI), key=len, reverse=True), {}
    for frase in re.split(r"[.;!?\n]+", testo):
        posti: list[tuple[int, int, str]] = []
        for n in nomi:
            posti += [(m.start(), m.end(), n) for m in re.finditer(rf"(?<!\w){re.escape(n)}(?!\w)", frase) if not any(da < m.end() and m.start() < a for da, a, _n in posti)]
        if not posti or _NON_FATTA.search(frase):
            continue
        posti = _com_era(frase, sorted(posti))
        ultima, usato = None, 0
        for i, (da, a, n) in enumerate(posti):
            prima, dopo = frase[max(usato, posti[i - 1][1] if i else 0):da], frase[a:posti[i + 1][0] if i + 1 < len(posti) else len(frase)]
            if _AL_POSTO_DI.match(dopo):   # «Senza latte (al posto di Senza uova)»: c'e' lei
                fuori[n] = ultima = True
                continue
            if (m := _COM_E.match(dopo)) and not (i + 1 < len(posti) and _E_POI.match(dopo[m.end():])):   # «Senza latte spuntata e Senza uova non spuntata»: lo dice subito dopo il nome
                fuori[n] = ultima = bool(m["si"]) != bool(m["non"])
                usato = a + m.end()
                continue
            si = max((m.start() for m in _SPUNTATA.finditer(prima) if not _NON_PRIMA.search(prima[:m.start()])), default=-1)
            no = max((m.start() for e in (_TOLTA, _SPUNTATA) for m in e.finditer(prima) if (e is _TOLTA) != bool(_NON_PRIMA.search(prima[:m.start()]))), default=-1)
            if si >= 0 or no >= 0:
                come = si > no
            elif re.search(r"\b(?:da|dal|dalla|from)\s*(?:la |il )?$", prima) or i and ultima is None and _E_BASTA.match(prima):
                come = None   # «cambiata da X, Y a Z»: X e Y sono com'era
            elif _CAMBIATA.search(frase[:da]) and re.search(r"\b(?:a|in|to|con)\s*$", prima):
                come = True
            elif i and _E_BASTA.match(prima):
                come = ultima
            else:
                m = re.match(r"\s{0,3}+[:(=>-]{0,3}+\s{0,3}+(?:ora |adesso |e |now |is )?(?:(si|on|spuntat\w*|attiv[ao]|attivat\w*|selezionat\w*|messa)|(no|off|tolt\w*|disattivat\w*|rimoss\w*|deselezionat\w*))\b", dopo)
                come = None if not m else bool(m[1])
            ultima = come
            if come is not None:
                fuori[n] = come
    return fuori


def smentite(stato: dict, risposta) -> list[tuple[str, bool]]:
    """[(casella, come dice che e')] di quelle che non sono mai state cosi' in nessuna scheda che ha salvato (o, se non ha salvato, in quella che ha davanti)."""
    davanti = _caselle((stato.get("elenchi_pc") or {}).get(stato.get("elenco_davanti")) or {})
    viste = stato.get("spunte_salvate") or ([davanti] if davanti else [])
    if not viste or not isinstance(risposta, str):
        return []
    nomi = {n: v[0] for c in viste for n, v in c.items()}
    fuori = [(nomi[n], come) for n, come in dette(risposta, nomi).items() if not any(c[n][1] == come for c in viste if n in c)]
    # «Pranzo: escluso», e «Pranzo all'arrivo per tutti: polenta, salsiccia e dolce, 8 € a testa» era ancora spuntato: chi scrive la chiama con la prima parola (27/12/2026)
    teste: dict[str, list[str]] = {}
    for n in nomi:
        if len(parole := re.findall(r"[^\W\d_]+", n)) >= 3 and len(parole[0]) >= 5 and parole[0] not in _GENERICI:
            teste.setdefault(parole[0], []).append(n)
    corte = {t: ns[0] for t, ns in teste.items() if len(ns) == 1 and t not in nomi and sum(t in n for n in nomi) == 1}
    gia = {n for n, _come in fuori}
    return fuori + [(nomi[corte[t]], False) for t, come in dette(risposta, corte).items() if come is False and nomi[corte[t]] not in gia and not any(c[corte[t]][1] is False for c in viste if corte[t] in c)]


def rimettile(stato: dict, quali: list[tuple[str, bool]]) -> dict | None:
    """La fila che le mette come vanno e salva, se la scheda e' ancora davanti."""
    chi = stato.get("elenco_davanti") or ("", "", "")
    elenco = (stato.get("elenchi_pc") or {}).get(chi) or {}
    from . import mai_salvato   # solo qui: si appoggia a questo
    caselle, bottone = _caselle(elenco), mai_salvato._bottone(elenco)
    storte = [n for n, come in quali if (c := caselle.get(pc_pagina.piano(n).strip())) and c[1] != come]
    if not bottone or not storte or len(storte) != len(quali):
        return None
    tipi = {v[1]: v[0] for v in elenco.values() if v[0] in ("casella", "scelta")}
    return {"dove": "browser" if chi[0] == "browser" else "schermo", **({"mano": int(chi[2])} if chi[0] == "browser" and str(chi[2]).isdigit() else {}),
            "passi": [*({"fai": "clicca", "nome": f"{tipi.get(n, 'casella')}: {n}"} for n in storte), {"fai": "clicca", "nome": f"pulsante: {bottone}"}]}


def _ne_ha_parlato(nome, chiesto) -> bool:
    from . import dato_rimasto   # solo qui: si appoggia a questo
    detto = pc_pagina.piano(chiesto[:6000]) if isinstance(chiesto, str) else ""
    return dato_rimasto._nominata(nome, detto) or di_pubblicita(nome, detto) or la_vuole(nome, chiesto) is not None


def manca(stato: dict, risposta, chiesto) -> str:
    """Prima di rispondere: dice di aver spuntato (o tolto) una casella, e non e' cosi'. "" = e' vero, o non se ne parla."""
    if not (no := smentite(stato, risposta)[:4]):
        return ""
    storie = ", ".join(f"«{n[:50]}» " + ("non e' spuntata, e tu stai per dire che lo e'" if come else "e' ancora spuntata, e tu stai per dire di averla tolta") for n, come in no)
    sue = [(n, come) for n, come in no if _ne_ha_parlato(n, chiesto)]
    if not sue:   # nessuno gliel'ha chiesto: la chiamata pronta la farebbe cambiare davvero
        return f"NON E' VERO, l'ho riletto adesso: {storie}. L'utente di questo non ha parlato: NON cambiarla, lasciala com'e'. Rispondi di nuovo, dicendo com'e' davvero."
    a = rimettile(stato, sue)
    if a and all((la_vuole(n, chiesto) if di_che(n) else None) in (None, come) for n, come in sue):
        if all(la_vuole(n, chiesto) is come for n, come in sue):   # l'ha chiesto lui, proprio cosi': se l'AI non lo fa, lo fa l'app
            from . import al_posto_suo   # solo qui: si appoggia a questo
            al_posto_suo.promessa(stato, [("pc_passi", a)], righe=True)
        return f"NON E' VERO, l'ho riletto adesso: {storie}. Mettila a posto ora: pc_passi con {json.dumps(a, ensure_ascii=False)}. Se l'utente non l'ha chiesto, lasciala com'e' e di' com'e' davvero."
    return f"NON E' VERO, l'ho riletto adesso: {storie}. Se l'utente la vuole cosi' riapri quella scheda, mettila a posto e salva; se no di' com'e' davvero."


def verita(stato: dict, risposta) -> str:
    """Gliel'ha detto il controllo, e lo ripete: com'e' davvero."""
    no = smentite(stato, risposta)[:3]
    return "Attenzione: " + ", ".join(f"«{n}» " + ("non è spuntata" if come else "è ancora spuntata") for n, come in no) + "." if no else ""


# ---- la fila pronta per quello che resta fuori prima di «Salva»

def pronta(chi: tuple, elenco: dict, bottone: str, caselle, tendine) -> str:
    """Quando si sa che cosa manca: le caselle da cliccare, le voci da scegliere e il pulsante, in una chiamata sola."""
    tipi = {v[1]: v[0] for v in elenco.values() if v[0] in ("casella", "scelta")}
    def quali(nome: str, tipo: tuple) -> list[dict]:   # «Giro corto» c'e' tre volte, una per persona: senza il numero cliccava quello della prima, che era gia' a posto (27/12/2026)
        nn = [n for n, v in elenco.items() if v[1] == nome and v[0] in tipo]
        if len(nn) < 2 or tipo != ("scelta",):
            return [{}]
        return [{"numero": n} for n in nn if not str(elenco[n][2]).startswith("scelta")][:8] or [{}]
    passi = [*({"fai": "clicca", **q, "nome": f"{tipi.get(n, 'casella')}: {n}"} for n in caselle for q in quali(n, (tipi.get(n, "casella"),))), *({"fai": "scrivi", "nome": f"menu a tendina: {n}", "testo": voce} for n, voce in tendine)]
    if not passi or not bottone:
        return ""
    return "pc_passi con " + json.dumps({"dove": "browser" if chi[0] == "browser" else "schermo", **({"mano": int(chi[2])} if chi[0] == "browser" and str(chi[2]).isdigit() else {}),
                                         "passi": [*passi, {"fai": "clicca", "nome": f"pulsante: {bottone}"}]}, ensure_ascii=False)
