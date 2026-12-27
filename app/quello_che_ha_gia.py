"""«Spostami l'appuntamento»: non se ne prende uno nuovo (26/12/2026).

Provando Jack con un'AI vera: «Il 14 gennaio viene lo spazzacamino, spostami l'appuntamento al primo sabato libero. Il codice è SC-2071». Nel menu del sito c'erano «Prenota» e «Il tuo appuntamento»: l'AI ha aperto «Prenota», ha
cominciato a riempire il modulo per un appuntamento nuovo con un indirizzo e un telefono inventati, e alla fine ha detto «spostato con successo». Quello vero era ancora al 14.
Chi vuole spostare, cambiare o disdire una cosa che ha gia', va dove il sito tiene le cose gia' prese: qui, se l'AI prende la strada di quelle nuove, l'app apre quella giusta. Una volta sola, e solo se nella pagina c'e'.
Lo stesso nei programmi (la_sua(), una_in_piu()): «la signora Grassi si ferma tre notti, sistema la sua prenotazione», e l'AI ha premuto «Nuova prenotazione»; alla fine le Grassi erano due, e quella vera era com'era prima."""
from __future__ import annotations

import re

from . import elenco_visto, pc_pagina, si_corregge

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
    """La richiesta senza i giorni e le ore di com'e' adesso, e senza quelli che si e' rimangiato («giovedì 14, anzi no, venerdì 15»). Serve solo per sapere quando la vuole."""
    testo = si_corregge.con_l_ultima(testo)
    if not vuole(testo):
        return testo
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


# ---- nei programmi: la riga di cui parla l'utente e' li' davanti, e l'AI preme «Nuova prenotazione»

_CAMBIA_LEI = re.compile(rf"\b(?:{_CAMBIA}|elimin|aggiorn|togli(?:l[aioe]|ere)?\b|rettific|rimuov|correct|fix\b|updat|delet|remov|korrigier|aktualis|l[oö]sch|entfern|corrig|supprim|actualiz|borr[ae]|quita|atualiz|exclu)", re.I)
_NUOVA_DOPO = re.compile(rf"\b(?:{_COSA}|sched[ae]\b|rig[ah]\w?|client\w|soci\w|pazient\w|contatt\w)\w{{0,8}}\s(?:nuov[oaie]|nouveau|nouvelle|nuev[oa]|nov[oa])\b", re.I)   # «metti anche una prenotazione nuova»
_NE_FA_UNA = re.compile(r"\W{0,3}(?:nuov[oa]|aggiungi|inserisci|inserimento|crea|new|add|create|insert|neue?[nrs]?|hinzuf[uü]gen|anlegen|nouve(?:au|lle|l)|ajouter|cr[eé]er|nuev[oa]|a[ñn]adir|agregar|nov[oa]|adicionar|criar)\b|\W{0,3}\+\W{0,3}\Z", re.I)
_LA_APRE = re.compile(r"\W{0,3}(?:(?P<cambia>modifica|edit|bearbeiten|modifier|editar|cambia|correggi|change)|apri|dettagli[oa]?|scheda|visualizza|open|details?|view|[oö]ffnen|anzeigen|ouvrir|d[eé]tails?|voir|abrir|detalles?|ver|detalhes)\b(?!\W{0,3}(?:file|cartella|archivi|folder|"
                      r"database|datei|ordner|fichier|dossier|archivo|carpeta|arquivo|pasta))(?!\s?(?:\.\.\.|…)\s?\Z)", re.I)
_NON_ANDATO = ("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")
_NON_C_E = re.compile(r"Errore: «[^»\n]{1,120}» non c'e' in questa (?:finestra|pagina)")
_OGNI_COSA = re.compile(r"\W*(?:(?:la|il|lo|l['’]|the|die|der|das|le|les|el|los|las|a|o)\s?)?(?:sched\w*|dettagl\w*|rig[ah]\w*|voc[ei]|element\w*|record|card|entry|item|row|details?|selezionat\w*|selected|d[eé]tails?|fiche|ficha|detalles?|detalhes)?\W*(?:selezionat\w*)?\W*\Z", re.I)


def si_chiama(stato: dict, nome: str, a: dict, voluto) -> tuple[int, str]:
    """«Modifica prenotazione» qui non c'e', ma c'e' «Apri la scheda»: e' lo stesso mestiere. (numero, come si chiama qui); (0, "") = non si sa. «Modifica tessera» non e' «Modifica prezzo»."""
    voluto = pc_pagina.nome_pulito(elenco_visto._senza_tipo(voluto)).split(" > ")[-1].strip() if isinstance(voluto, str) else ""
    for mestiere in (_LA_APRE, _NE_FA_UNA):
        if len(voluto) > 60 or not (m := mestiere.match(voluto)):
            continue
        cosa = {pc_pagina.piano(p)[:5] for p in re.findall(r"[^\W\d_]{4,}", voluto[m.end():])}
        qui = [(n, v[1]) for n, v in (elenco_visto._elenco(stato, nome, a) or {}).items() if v[0] in ("pulsante", "link") and len(v[1]) < 40 and (k := mestiere.match(v[1])) and (
            _OGNI_COSA.match(v[1][k.end():]) or cosa & {pc_pagina.piano(p)[:5] for p in re.findall(r"[^\W\d_]{4,}", v[1][k.end():])})]
        if len(qui) == 1 and pc_pagina.piano(qui[0][1]) != pc_pagina.piano(voluto):
            return qui[0]
    return 0, ""


def con_altre_parole(stato: dict, nome: str, a: dict, esito) -> tuple[str, dict, str] | None:
    """Il gesto e' andato a vuoto perche' qui quel pulsante si chiama in un altro modo: (lo strumento, i suoi dati, che cosa dire). Apre e basta: non salva, non toglie e non manda niente."""
    if nome not in ("pc_clicca_elemento", "pc_browser_clicca") or not isinstance(a, dict) or a.get("testo") or stato.get("nel_giro") or not _NON_C_E.match(str(esito or "")):
        return None
    numero, qui = si_chiama(stato, nome, a, a.get("nome"))
    if not numero:
        return None
    return nome, {**{k: a[k] for k in ("pc", "mano", "serie") if a.get(k)}, "numero": numero, "nome": qui, "spiegazione": "Apro quella che c'è già"}, f"\n(«{str(a.get('nome'))[:50]}» qui si chiama «{qui}»: ho premuto io quello.)"


_LAVORO_FATTO = re.compile(r"\b(?:ho|ha|abbiamo|hanno|avevo)\s(?:gi[aà]\s|appena\s)?(?:cambiat|sistemat|spostat|corrett|rimandat|tolt|rimoss)\w*\b(?!\s(?:il\s|la\s|l['’])?(?:numero|telefono|indirizzo|mail|email|nome|casa|camera|idea))|"
                           r"\bcambio\s(?!(?:il|la|lo|l['’]|i|le|gli)\b)|\bdev\w{1,4}\scambiare\s(?!(?:la|il|l['’])\s?(?:su[ao]|prenotaz|appunt|sched))", re.I)
_NE_VUOLE_UNA = re.compile(r"\b(?:torna|tornano|ritorna|vien[ei] anche|vengono anche|anche per|pure per)\b|\b(?:prenot|prend|sistem|trov|riserv)\w{0,6}\s(?:un|una|la|il)\s(?:camer|tavol|post[oi]\b|appuntament|visit|lezion)|"
                           r"\b(?:registr|segn|annot)\w{0,4}\s(?:l['’]\s?|il\s|la\s|un\s|una\s|un['’]\s?)(?:intervent|lavor|pagament|incass|fattur|ricevut|visit|cambio)", re.I)


def cambia_la_sua(chiesto) -> bool:
    """Vuole cambiare o togliere una cosa che nell'elenco c'e' gia', e non parla di aggiungerne."""
    if not isinstance(chiesto, str) or not _CAMBIA_LEI.search(_LAVORO_FATTO.sub(" ", chiesto[:4000])) or _UNO_NUOVO.search(chiesto[:4000]) or _NE_VUOLE_UNA.search(chiesto[:4000]):
        return False
    from . import la_sua_riga   # solo qui: si appoggia a tanti altri
    return not la_sua_riga._UNA_NUOVA.search(chiesto[:3000]) and not la_sua_riga.quello_giusto._UN_ALTRO.search(chiesto[:4000]) and not _NUOVA_DOPO.search(chiesto[:4000])


async def la_sua(stato: dict, nome: str, a: dict, chiesto, gesto, perche: str = "") -> str:
    """Sta per farne una nuova, o per togliere quella (perche: il motivo per non farlo, mai_togliere.py), e quella di cui parla l'utente e' nell'elenco davanti: la apre l'app, e la fila di gesti si ferma li'
    (se no il modulo nuovo si riempirebbe sopra la scheda vera). Una volta sola. "" = vada pure."""
    if nome not in ("pc_clicca_elemento", "pc_browser_clicca") or not isinstance(a, dict) or a.get("testo") or stato.get("modo") == "piano" or stato.get("nel_giro") or stato.get("aperta_la_sua") or not cambia_la_sua(chiesto):
        return ""
    from . import la_sua_riga
    elenco, righe = la_sua_riga._davanti(stato, nome, a)
    _n, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, False) if len(righe) >= 2 else (0, "", "", "")
    suo = (suo or pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))).split(" > ")[-1]
    if tipo not in ("pulsante", "voce di menu", "link", "") or not (perche or _NE_FA_UNA.match(suo)) or not (numero := la_sua_riga.una(righe, chiesto)):
        return ""
    stato["aperta_la_sua"] = True
    sua, no = la_sua_riga._bella(righe[numero]), perche or f"NON PREMUTO: con «{suo[:50]}» se ne fa un'altra, e l'utente vuole cambiare quella che c'e' gia'"
    cambia = "togli quella" if _LO_TOGLIE.search(chiesto[:4000]) or re.search(r"(?i)\b(?:elimin|togli|rimuov|delet|remov|l[oö]sch|entfern|supprim|borr|exclu)", chiesto[:4000]) else "cambia solo quello che ha chiesto, lascia il resto com'e', e salva"
    if nome == "pc_browser_clicca" or elenco[numero][0] not in ("riga", "voce di elenco", "voce"):
        return f"{no}: e' la {numero}, «{sua}». Apri quella: {cambia}."
    di_chi = {k: a[k] for k in ("pc", "serie") if a.get(k)}
    esito = await gesto(nome, {"numero": numero, "nome": elenco[numero][1], "spiegazione": "Scelgo quella che c'è già", **di_chi})
    if esito.startswith(_NON_ANDATO):
        return f"{no}: e' la {numero}, «{sua}». Scegli quella, aprila, e {cambia}."
    dopo = elenco_visto._elenco(stato, nome, a) or {}
    apre = sorted((not m["cambia"], n) for n, v in dopo.items() if v[0] in ("pulsante", "link") and len(v[1]) < 40 and (m := _LA_APRE.match(v[1])))
    if cambia.startswith("togli") or not apre:
        return f"{no}. Ho scelto io la sua, «{sua}»" + (f": adesso {cambia}." if cambia.startswith("togli") else f": aprila (di solito con un doppio clic sulla riga), {cambia}.") + f"\n\n{_vista(esito)}"
    aperta = await gesto(nome, {"numero": apre[0][1], "nome": dopo[apre[0][1]][1], "spiegazione": "Apro quella che c'è già", **di_chi})
    if aperta.startswith(_NON_ANDATO):
        return f"{no}. Ho scelto io la sua, «{sua}»: aprila, {cambia}.\n\n{_vista(esito)}"
    return f"{no}. Ho aperto io la sua, «{sua}», con «{dopo[apre[0][1]][1]}»: {cambia}.\n\n{_vista(aperta)}"


def _vista(esito: str) -> str:
    """L'elenco di quello che ha davanti, senza il racconto del gesto."""
    k = esito.rfind("Adesso, finestra «")
    return esito[k:] if k >= 0 else esito


_STRADA_NUOVA = re.compile(r"(?m)^- «(?P<primo>[^»\n]{1,80})»[^\n]*\n?")


def senza_le_nuove(esito, chiesto) -> str:
    """«RICORDO: queste strade hanno gia' funzionato: «Nuova prenotazione» → riempi…», a chi vuole cambiare la sua: quella riga non si racconta."""
    if not isinstance(esito, str) or (k := esito.rfind("\n\nRICORDO: ")) < 0 or not cambia_la_sua(chiesto):
        return esito
    coda = _STRADA_NUOVA.sub(lambda m: "" if _NE_FA_UNA.match(m["primo"].split(" > ")[-1]) else m[0], esito[k:])
    fine = re.search(r"\n\n(?!RICORDO)", coda)
    pezzo, resto = (coda[:fine.start()], coda[fine.start():]) if fine else (coda, "")
    return esito[:k] + (pezzo if re.search(r"(?m)^- ", pezzo) else "") + resto


def _nate(prima, adesso) -> list:
    """Le righe che prima non c'erano: solo se tutte quelle di prima si vedono ancora, e ce n'e' una in piu' (se no ha scorso l'elenco, o tolto un filtro)."""
    nuove = [k for k in adesso if k not in prima]
    return nuove if len(prima) >= 2 and len(nuove) == 1 and all(k in adesso for k in prima) else []


def una_in_piu(stato: dict, chiesto) -> tuple[str, str]:
    """(la riga aggiunta, quella dell'utente rimasta com'era), se voleva cambiare quella. ("", "") = a posto."""
    if not cambia_la_sua(chiesto):
        return "", ""
    from . import la_sua_riga
    for t in list((stato.get("tabelle_viste") or {}).values())[:12]:
        nata, ora = (t.get("nata") if isinstance(t, dict) else None), t.get("ultima") if isinstance(t, dict) else None   # l'ultima volta che l'ha vista: se l'ha gia' tolta non c'e' piu'
        if not nata or not isinstance(ora, dict) or nata not in ora:
            continue
        altre = {k: v for k, v in ora.items() if k != nata}
        righe = dict(enumerate(map(list, altre.values()), 1))
        if (n := la_sua_riga.una(righe, chiesto)) and tuple((t.get("prima") or {}).get(list(altre)[n - 1], ())) == tuple(righe[n]):
            return la_sua_riga._bella(list(ora[nata])), la_sua_riga._bella(righe[n])
    return "", ""


def rimasta(stato: dict, chiesto) -> str:
    """Prima della risposta: ne ha fatta una nuova, e quella dell'utente e' com'era. "" = a posto."""
    nata, sua = una_in_piu(stato, chiesto)
    return (f"Nell'elenco adesso c'e' una riga in piu', «{nata}», e quella che voleva cambiare l'utente, «{sua}», e' ancora com'era. Cambia quella; poi togli la riga in piu', che hai aggiunto tu." if nata else "")


def verita(stato: dict, chiesto) -> str:
    nata, sua = una_in_piu(stato, chiesto)
    return f"Attenzione: ne ho aggiunta una nuova, «{nata}», ma quella che volevi cambiare è rimasta com'era: «{sua}»." if nata else ""


def _la_sua(elenco: dict, chiesto=None) -> tuple[int, str]:
    """(numero, nome) del link per le cose gia' prese. Il piu' corto: «Il tuo appuntamento», non «Guarda o cambia un appuntamento già preso»."""
    trovati = sorted(((len(v[1]), n, v[1]) for n, v in elenco.items() if v[0] in ("link", "pulsante", "scheda", "voce di menu") and v[1] and len(v[1]) < 90 and _SUE.search(v[1]) and not _NUOVE.match(v[1])
                      and (chiesto is None or _LO_TOGLIE.search(chiesto[:4000]) or not _LO_TOGLIE.search(v[1]) or _LO_SPOSTA.search(v[1]))))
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
    numero, sua = _la_sua(elenco, chiesto)
    in_fondo = [v[1] for v in elenco.values() if v[0] == "pulsante" and v[1] and not dato_rimasto._NON_UN_MODULO.search(v[1])]
    di_nuove = nome == "pc_browser_clicca" and tipo in ("link", "pulsante", "scheda", "voce di menu", "") and _NUOVE.match(suo) or tipo in (*dato_rimasto._CAMPI, "menu a tendina", "casella", "scelta") and any(map(_NUOVE.match, in_fondo))
    if not sua or not di_nuove:
        return nome, a, ""
    viste.add(mano)
    return ("pc_browser_clicca", {**{k: a[k] for k in ("mano", "pc", "serie") if a.get(k)}, "numero": numero, "nome": sua},
            f"\n(L'utente vuole cambiare quello che ha gia', e da «{(suo if di_nuove and nome == 'pc_browser_clicca' else in_fondo[0])[:50]}» se ne prende uno nuovo: ho aperto io «{sua[:60]}». Si va avanti da qui.)")
