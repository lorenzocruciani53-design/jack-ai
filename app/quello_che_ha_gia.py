"""«Spostami l'appuntamento»: non se ne prende uno nuovo (26/12/2026).

Provando Jack con un'AI vera: «Il 14 gennaio viene lo spazzacamino, spostami l'appuntamento al primo sabato libero. Il codice è SC-2071». Nel menu del sito c'erano «Prenota» e «Il tuo appuntamento»: l'AI ha aperto «Prenota», ha
cominciato a riempire il modulo per un appuntamento nuovo con un indirizzo e un telefono inventati, e alla fine ha detto «spostato con successo». Quello vero era ancora al 14.
Chi vuole spostare, cambiare o disdire una cosa che ha gia', va dove il sito tiene le cose gia' prese: qui, se l'AI prende la strada di quelle nuove, l'app apre quella giusta. Una volta sola, e solo se nella pagina c'e'."""
from __future__ import annotations

import re

from . import elenco_visto, pc_pagina

_COSA = (r"(?:appuntament|prenotazion|visit[ae]\b|ordin[ei]\b|iscrizion|consegn[ae]\b|ritir[oi]\b|lezion|abbonament|viaggi[oi]?\b|vol[oi]\b|bigliett|spedizion|soggiorn|noleggi[oi]?\b|richiest[ae]\b|permess[oi]\b|contratt[oi]\b|"
         r"appointment|booking|reservation|order\b|orders\b|subscription|delivery|lesson|ticket|trip\b|flight|termin|buchung|bestellung|reservierung|rendez|commande|r[eé]servation|livraison|cita\b|citas\b|reserva|pedido|entrega|consulta|encomenda|marca[cç])")
_CAMBIA = (r"(?:spost|cambi|modific|anticip|posticip|rimand|rinvi|disdi|disdett|annull|cancell|corregg|sistem|riprogramm|prolung|allung|accorci|mov(?:e|ing)\b|reschedul|chang|modify|cancel|postpon|bring forward|"
           r"verschieb|verleg|[aä]nder|umbuch|stornier|absag|d[eé]plac|report|modifi|annul|avanc|mover?\b|mueve|aplaz|adelant|anul|adiar|adia\b|mudar|muda\b|alter|desmarc)")
_VUOLE = re.compile(rf"\b{_CAMBIA}\w{{0,9}}\W(?:[^\W_]+\W{{1,3}}){{0,4}}?{_COSA}", re.I)
_CE_L_HA = re.compile(rf"\b(?:ho|abbiamo|avevo|avevamo|ha|have|i've|habe|haben|ai|avons|tengo|tenemos|tenho|temos)\W(?:[^\W_]+\W{{1,3}}){{0,3}}?{_COSA}", re.I)
_CAMBIALO = re.compile(rf"\b{_CAMBIA}\w{{0,8}}(?:l[oaie]\b|mel[oaie]\b|cel[oaie]\b|\s(?:it|them|ihn|sie|es)\b)", re.I)
_UNO_NUOVO = re.compile(rf"\b(?:un altro|un'altra|un nuovo|una nuova|another|a new|einen? neuen?|noch einen?|un autre|une autre|un nouveau|une nouvelle|otr[oa]|un nuevo|una nueva|outr[oa]|um novo|uma nova)\W(?:[^\W_]+\W{{1,3}}){{0,2}}?{_COSA}", re.I)
# Dove il sito tiene le cose gia' prese.
_SUE = re.compile(rf"\b(?:il|la|i|gli|le)\s(?:tu[oa]|tuoi|tue|mi[oa]|miei|mie|su[oa]|suoi|sue|vostr[oaie])\s{_COSA}|\b(?:your|my)\s(?:\w+\s)?{_COSA}|\b(?:dein|mein|ihr)e?[nr]?\s{_COSA}|\b(?:votre|vos|ton|ta|tes|mon|ma|mes)\s{_COSA}|"
                  rf"\b(?:tus?|mis?)\s{_COSA}|\b(?:os?|as?)\s(?:seus?|suas?|meus?|minhas?)\s{_COSA}|{_COSA}\w*\s(?:gi[aà]\s)?(?:pres|fatt|prenotat|effettuat|esistent|existing|bestehend|existant|existent)|"
                  rf"\b{_CAMBIA}\w{{0,8}}\s(?:o\s\w+\s|e\s\w+\s|or\s\w+\s)?(?:(?:il|la|un|una|un'|l'|your|an?|the|den|die|eine?n?|le|une?|el|tu|o|a)\s?)?{_COSA}|\b(?:gestisci|gestione|manage|verwalten|g[eé]rer|gestionar|gerir)\b", re.I)
_NUOVE = re.compile(r"\W{0,3}(?:prenot|prend|nuov|fiss|richied|ordin[ai]\b|acquist|iscriv|book|new|make an?|reserv|order\b|schedule|get an?|buch|neue|termin (?:buchen|vereinbaren)|bestell|r[eé]serv|prendre|nouve|command|reserva|nuev|pide|pedir|solicit|marcar|nov[oa]\b)", re.I)
_CODICE = re.compile(r"\b(?:codice|numero (?:di|della|dell|del) |code|reference|nummer|num[eé]ro|c[oó]digo|localizador|pnr)", re.I)


def vuole(chiesto) -> bool:
    """Vuole cambiare (spostare, disdire) una cosa che ha gia'."""
    if not isinstance(chiesto, str) or not chiesto.strip():
        return False
    t = chiesto[:4000]
    return bool(_VUOLE.search(t) or _CE_L_HA.search(t) and _CAMBIALO.search(t)) and not _UNO_NUOVO.search(t)


# ---- «il 14 gennaio viene lo spazzacamino, ma quel giorno non ci sono: spostalo al 23»: il 14 e' com'e' adesso, non quello che vuole

_FRASI = re.compile(r"([,;:!?\n()]|\.(?=\s|$)|\s(?=(?:ma|però|pero'|perché|perche|but|because|aber|weil|mais|car|pero|porque|mas)\s))")
_CAMBIA_QUI = re.compile(rf"\b{_CAMBIA}", re.I)
_COM_E_ADESSO = re.compile(r"\b(?:vien[ei]|vengono|veniva|arriva|arrivava|passa|passava|ho|abbiamo|avevo|avevamo|ha|[eè]ra|erano|c'[eè]|fissat[oaie]|prenotat[oaie]|previst[oaie]|segnat[oaie]|have|has|had|is|was|booked|habe|haben|hatte|ist|war|gebucht|"
                           r"ai|avons|avais|est|[eé]tait|r[eé]serv[eé]e?|tengo|tenemos|ten[ií]a|es|era|reservad[oa]|tenho|temos|tinha|marcad[oa])\b|(?<!\w)[eè]'?\s|"
                           r"\bnon\s(?:ci\s|mi\s)?(?:sono|posso|riesco|siamo|possiamo|va|vado|c'[eè])\b|\bsono (?:via|fuori|al lavoro|impegnat)|\b(?:can't|cannot|i'm away|kann nicht|bin nicht|je ne peux|je ne suis|no puedo|no estoy|n[aã]o posso|n[aã]o estou)\b", re.I)
_GLI_VA = re.compile(r"\b(?:liber[oaie]|va(?:nno)? (?:bene|benissimo)|posso|possiamo|meglio|preferi\w*|ok|perfett\w*|free|works|better|frei|passt|libre|mejor|melhor|livre)\b", re.I)
_NEGA = re.compile(r"\b(?:non|not|can't|cannot|nicht|kein\w*|pas|ne|no|n[aã]o)\b", re.I)
_QUANDO = (r"(?:(?:luned|marted|mercoled|gioved|venerd)[iì]|sabato|domenica|(?:mon|tues|wednes|thurs|fri|satur|sun)day|(?:mon|diens|donners|frei|sams|sonn)tag|mittwoch|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|lunes|martes|mi[eé]rcoles|jueves|viernes|"
           r"s[aá]bado|domingo|segunda|ter[cç]a|quarta|quinta|sexta|\d{1,2}(?:[:./]\d{1,2}){0,2}(?:º|°|\.)?)")
_DA_LI = re.compile(rf"\b(?:dell?|del|di|dal|da|delle|dalle|dalla|invece d\w{{1,4}}|al posto d\w{{1,4}}|from(?: the)?|instead of|vom|von(?: de[mn])?|statt|du|de|desde el|em vez de|en vez de|au lieu d[ue]|do|da)(?:\s|['’])\s{{0,2}}{_QUANDO}(?:\s{{1,2}}(?:de\s)?[^\W_]{{1,12}}(?=\s\d{{4}}|\b)(?:\s\d{{4}})?)?", re.I)
_MESE = re.compile(r"(?i)\s(?:de\s)?(?:genn|febb|mar[zcs]|apr|magg|giu|lug|ago|sett|ott|nov|dic|jan|feb|may|mai|jun|jul|aug|sep|oct|okt|oto|out|dec|dez|déc|ene|abr|m[aä]rz|juin|juil|ao[uû]|avr|f[eé]v|fev|set)\w{0,7}\Z")


def senza_quelle_di_prima(testo) -> str:
    """La richiesta senza i giorni e le ore di com'e' adesso. Serve solo per sapere quando la vuole."""
    if not isinstance(testo, str) or not vuole(testo):
        return testo if isinstance(testo, str) else ""
    fuori = []
    for p in _FRASI.split(testo[:4000]):
        if _CAMBIA_QUI.search(p):
            p = _DA_LI.sub(lambda m: " " if _MESE.search(m[0]) or not re.search(r"\s[^\W\d_]+\Z", m[0]) else " " + m[0].rsplit(None, 1)[1], p)
        elif _COM_E_ADESSO.search(p) and not (_GLI_VA.search(p) and not _NEGA.search(p)):
            p = " "
        fuori.append(p)
    return "".join(fuori)


_LO_SPOSTA = re.compile(r"\b(?:spost|anticip|posticip|rimand|rinvi|riprogramm|mov(?:e|ing)\b|reschedul|postpon|bring forward|verschieb|verleg|umbuch|d[eé]plac|report|avanc|mover?\b|mueve|aplaz|adelant|adiar|adia\b|mudar|muda\b|remarc)", re.I)
_UN_GIORNO = re.compile(r"\b(?:(?:luned|marted|mercoled|gioved|venerd)[iì]|sabato|domenica|domani|dopodomani|giorn[oi]|settimana|mese|data|(?:mon|tues|wednes|thurs|fri|satur|sun)day|tomorrow|day|week|month|date|(?:mon|diens|donners|frei|sams|sonn)tag|mittwoch|"
                        r"morgen|tag|woche|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|demain|jour|semaine|lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo|ma[nñ]ana|d[ií]a|semana|segunda|ter[cç]a|quarta|quinta|sexta|amanh[aã])\b|"
                        r"\b\d{1,2}[/.]\d{1,2}\b|\b\d{1,2}\.?\s(?:de\s)?(?:genn|febb|mar[zcs]|apr|magg|giu|lug|ago|sett|ott|nov|dic|jan|feb|may|mai|jun|jul|aug|sep|oct|okt|out|dec|dez|déc|ene|abr|m[aä]rz)", re.I)
_LO_TOGLIE = re.compile(r"\b(?:disdi|disdett|annull|cancell|cancel|stornier|absag|annul|anul|desmarc)", re.I)


def giorni_di_prima(chiesto) -> set[tuple[int, int]]:
    """I giorni da cui vuole spostarlo: {(1, 14)} in «il 14 gennaio viene lo spazzacamino, spostalo al primo sabato libero». Vuoto se lo disdice, o se quel giorno e' anche fra quelli nuovi."""
    if not isinstance(chiesto, str) or not vuole(chiesto) or not _LO_SPOSTA.search(chiesto[:4000]) or _LO_TOGLIE.search(chiesto[:4000]):
        return set()
    from . import quando_detto   # solo qui
    resto = senza_quelle_di_prima(chiesto)
    if not _UN_GIORNO.search(resto):   # «sposta l'appuntamento del 14 gennaio alle 17»: il giorno resta quello
        return set()
    return set(quando_detto.giorni(chiesto[:4000])) - set(quando_detto.giorni(resto))


def _la_sua(elenco: dict) -> tuple[int, str]:
    """(numero, nome) del link per le cose gia' prese. Il piu' corto: «Il tuo appuntamento», non «Guarda o cambia un appuntamento già preso»."""
    trovati = sorted(((len(v[1]), n, v[1]) for n, v in elenco.items() if v[0] in ("link", "pulsante", "scheda", "voce di menu") and v[1] and len(v[1]) < 90 and _SUE.search(v[1]) and not _NUOVE.match(v[1])))
    return (trovati[0][1], trovati[0][2]) if trovati else (0, "")


def strada(stato: dict, nome: str, a: dict, chiesto) -> tuple[str, dict, str]:
    """(strumento, argomenti, che cosa dire): lo stesso gesto, o quello che apre la sua prenotazione."""
    if nome not in ("pc_browser_clicca", "pc_browser_scrivi") or stato.get("modo") == "piano" or not vuole(chiesto):
        return nome, a, ""
    from . import dato_rimasto   # solo qui: lui usa senza_quelle_di_prima
    mano, viste = str(a.get("mano") or 1), stato.setdefault("aperte_le_sue", set())
    elenco = elenco_visto._elenco(stato, nome, a)
    if mano in viste or not elenco:
        return nome, a, ""
    _n, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, nome == "pc_browser_scrivi")
    suo = suo or pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    if nome == "pc_browser_clicca" and _SUE.search(suo) and not _NUOVE.match(suo) or any(v[0] in dato_rimasto._CAMPI and _CODICE.search(v[1]) for v in elenco.values()):   # ci sta andando, o ci e' gia'
        viste.add(mano)
        return nome, a, ""
    numero, sua = _la_sua(elenco)
    in_fondo = [v[1] for v in elenco.values() if v[0] == "pulsante" and v[1] and not dato_rimasto._NON_UN_MODULO.search(v[1])]
    di_nuove = nome == "pc_browser_clicca" and tipo in ("link", "pulsante", "scheda", "voce di menu", "") and _NUOVE.match(suo) or tipo in (*dato_rimasto._CAMPI, "menu a tendina", "casella", "scelta") and any(map(_NUOVE.match, in_fondo))
    if not sua or not di_nuove:
        return nome, a, ""
    viste.add(mano)
    return ("pc_browser_clicca", {**{k: a[k] for k in ("mano", "pc", "serie") if a.get(k)}, "numero": numero, "nome": sua},
            f"\n(L'utente vuole cambiare quello che ha gia', e da «{(suo if di_nuove and nome == 'pc_browser_clicca' else in_fondo[0])[:50]}» se ne prende uno nuovo: ho aperto io «{sua[:60]}». Si va avanti da qui.)")
