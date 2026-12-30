"""«Elenco noleggi» si guarda, «Azzera tutti i contatori» no (25/12/2026).

Quando l'AI risponde «qui non c'e'», l'app apre da sola la voce di menu dove puo' stare (app/al_posto_suo.py). Prima scartava le voci che cominciano con un verbo conosciuto («Elimina», «Stampa»…) e premeva le
altre: a «quanto ha consumato l'interno 4?» premeva «Contatori > Azzera tutti i contatori», a «quali fatture sono da mandare?» «Trasmetti fatture allo SDI». Un elenco di verbi non finisce mai: qui si fa il contrario,
e si apre solo quello che dal nome fa vedere qualcosa e basta. Se non si capisce non si preme: lo decide l'AI, con i controlli di sempre."""
from __future__ import annotations

import re

from . import chi_paga
from .quale_riga import liscio

_I = re.IGNORECASE
_ARTICOLO = re.compile(r"^(?:(?:il|lo|la|i|gli|le|the|der|die|das|les|el|los|las|os|as|tutt[ie]|all|alle|tous|toutes|todos|todas|mie[i]?|my|our) |l')+")
# Quello che si guarda: elenchi, registri, riepiloghi. Senza accenti: si confronta col nome lisciato.
_VISTA = re.compile(
    r"^(?:elenc(?:o|hi)|list[aeiy]?|listen|listado?s?|registr[oi]|storic[oih]\w*|cronologi[ae]|archivi[oi]?|archives?|archivo|riepilog(?:o|hi)|riassunt[oi]|situazion[ei]|scadenzari[oi]?|scadenz[ae]|calendari[oi]?|calendars?|calendrier|kalender|agend[ae]|"
    r"reports?|rapport[ios]?|resoconti?|statistic\w*|statistik\w*|statistiques|estadistic\w*|estatistic\w*|dettagl[io]|details?|detalles?|einzelheiten|sched[ae]|schedari[oi]?|anagrafic(?:a|he)|moviment[oi]|giacenz[ae]|estratt[oi]|prima nota|bilanc[io]|"
    r"listin[oi]|catalog(?:o|hi|ue|s)?|panoramic(?:a|he)|andament[oi]|grafic[oi]|rubric(?:a|he)|magazzin[oi]|inventari[oi]?|inventory|diari[oi]?|presenz[ae]|turn[oi]|prezz[oi]|tariff[ae]|orari[oi]?|visualizza(?:re)?|mostra(?:re|r)?|vedi|vedere|consulta(?:re|r)?|"
    r"sfoglia(?:re)?|history|overview|summary|stats|records?|logs?|schedule|ledger|balance|directory|dashboard|view|show|browse|see|verzeichnis|verlauf|archiv|ubersicht|zusammenfassung|berichte?|bestand|anzeigen|ansehen|zeigen|registre|historique|"
    r"apercu|resume|voir|afficher|consulter|historial|resumen|informes?|ver|relatorios?|historico|resumo|exibir)(?!\w)")
# Quello che fa qualcosa, ovunque stia scritto: «Riepilogo e azzeramento», «Report con invio».
_AGISCE = (r"(?:azzer|elimin|cancell|svuot|reset|reimpost|chiu[ds]|trasm|invi[aoi](?!t)|inoltr|mand[ai]|spedi|rinnov|stamp|termin[ai]|conclu|annull|storn|conferm|approv|accett|rifiut|sospen|blocc|sblocc|attiva(?:re)?\b|attivazion|disattiv|avvi[aoi]|ferma|"
           r"sincron|aggiorn|import|esport|scarica|carica(?:re)?\b|spost|copia|duplic|unisc|unir|divid|restitu|riconsegn|ritir[ao]|riapr|contabiliz|emett|emission|gener[ai]|calcol|crea(?:re)?\b|nuov|aggiun|inseri|registra(?:re)?\b|registrazion|modific|cambi[ao]|rinomin|salva|"
           r"paga(?:re)?\b|pagament|incassa(?:re)?\b|acquist|compra(?:re)?\b|vend(?:i|ere)\b|ordina(?:re)?\b|prenota(?:re)?\b|segna(?:re)?\b|assegn|disdi|disdet|disiscriv|iscriv|abbonati\b|installa|disinstalla|ripristin|backup|esci\b|uscire|disconn|scolleg|collega(?:re|ti)?\b|"
           r"firma(?:re)?\b|vers(?:a|are)\b|prelev|preleva|sostitu|corregg|scriv|togli|rimuov|rimozion|applic|esegu|lancia|attribu|impost|configur|"
           r"delet|remov|clear|empty|void|wipe|send|sent?\b|submit|transmit|renew|print|terminat|finish|close|end\b|cancel|confirm|approve|accept|reject|suspend|block|unblock|activate|deactivate|start|stop|sync|update|import|export|download|upload|move|merge|split|return\b|"
           r"issue|generat|calculat|create|new\b|add\b|insert|edit|change|rename|save|pay\b|charge|buy|purchase|sell|order now|book\b|mark|assign|unsubscrib|subscrib|sign|install|restore|log ?out|log ?in|exit|quit|refund|post\b|run\b|apply|"
           r"losch|entfern|leer|zuruck|schlie|beend|abbrech|bestatig|send|druck|erneuer|neu|hinzu|einfug|ander|umbenenn|speicher|bezahl|kauf|bestell|buch|abmeld|kundig|aktivier|start|stopp|"
           r"supprim|effac|vider|remett|ferm|quitt|envo|imprim|renouvel|nouve|ajout|inser|modifi|renomm|enregistr|pay|achet|command|reserv|confirm|valid|resili|activ|demarr|arret|"
           r"borr|vaciar|cerr|salir|envi|renov|nuev|anad|agreg|cambi|renombr|guard|compr|pedir|reserv|confirm|activ|inici|deten|"
           r"exclu|apag|limp|fech|sair|nov[oa]|adicion|alter|renome|salv|confirm|ativ|inici|par[ae]r?\b)")
_FA_ORA = re.compile(rf"(?<!\w){_AGISCE}")
# I pulsanti dei siti che lasciano qualcosa a suo nome: un patto, un'iscrizione, una richiesta, un messaggio, un voto. Li preme lui, o Jack quando gliel'ha chiesto con le sue parole («iscrivimi alla newsletter»).
A_SUO_NOME = re.compile(
    r"^(?:(?:si|ok|okay|yes)\W+)?(?:accett|acconsent|consent[io]\b|autorizz|approv|conferm|sottoscriv|firma(?:re)?\b|iscriv|abbonat|registrat[ie]\b|registrarsi|attiva(?:re|lo|la)?\b|disattiv|disdi|disiscriv|rinnov|candidat[ie]\b|candidarsi|richied|contatta(?:re|ci|lo|la)?\b|condivid|"
    r"complet|conclud|pubblica(?:re)?\b|dona(?:re)?\b|partecipa(?:re)?\b|segui(?:ci|re|lo|la)?\b|vota(?:re)?\b|commenta(?:re)?\b|rispond|segnala(?:re)?\b|scrivi(?:ci|gli|le)\b|chiama(?:ci|re|lo|la)?\b|unisciti|procedi\b|acquist|compra(?:re)?\b|ordina(?! per\b)(?:re)?\b|paga(?:re)?\b|"
    r"prenota(?:re|ti)?\b|invia(?:re)?\b|manda(?:re)?\b|elimin|cancell|prova (?:gratis|gratuit\w+|ora|subito|per \d+)|inizia (?:la |il |un |una )?(?:prova|periodo)|installa(?:re)?\b|aggiungi al carrello|vai (?:alla cassa|al pagamento)|consens[oi]\b|(?:nuovo )?ordine\b|"
    r"accept|agree|i agree|allow|consent|approve|authori[sz]e|confirm|subscribe|sign up|join|register|start (?:my |your |a |the )?(?:free )?trial|try (?:it )?(?:for )?(?:free|now)|activate|deactivate|unsubscribe|apply(?: now)?$|request|contact (?:us|the|seller|agent|host)|share\b|follow\b|like$|vote|comment|reply|"
    r"report (?:a|this|an)\b|donate|publish|post$|proceed|complete|check ?out|buy|purchase|order now|place order|pay\b|book(?: now)?$|send|submit|delete|cancel (?:my|your|the)|install|add to (?:cart|basket)|get (?:started|a quote|the app)|"
    r"aceptar|suscrib|registrarse|solicitar|enviar|comprar|pagar|accepter|s'abonner|s'inscrire|envoyer|acheter|payer|demander|akzeptieren|zustimmen|abonnieren|registrieren|anfordern|absenden|kaufen|bezahlen|aceitar|assinar|inscrever)")
_DA_FARE = re.compile(r"(?<!\w)(?:da|to be|to|zu|a|por|para)\s+(?:essere\s+)?\w+")   # «Fatture da inviare»: quelle da inviare, si guardano
_PLURALE = re.compile(r"^\w{3,20}[ie]\s+(?:(?:di\s+(?:oggi|ieri|domani|quest[ao]|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)|per\s+(?:data|nome|mese|anno|giorno|client[ei]|tipo)|del\s+(?:giorno|mese)|dell[ae'](?:\s+settimana|anno)?|in\s+(?:corso|scadenza|ritardo|arrivo)|da\s+\w+(?:are|ere|ire))\b|"
                      r"(?:libe|scadu|scop|aper|attiv[ie]\b|presen|mancan|previs|emess|ricevu|registra|iscrit|occupa|disponibil|arretra|recen|passa|futu|prossim|ultim|giornalier|mensil|settimanal|annual)\w*)")


def a_suo_nome(nome) -> bool:
    """«Accetto i termini», «Iscriviti alla newsletter», «Richiedi preventivo»: premerlo lascia qualcosa a nome dell'utente."""
    v = re.sub(r"\s+", " ", liscio(str(nome or "")[:120])).strip(" .…»>:«\"'!")
    return bool(A_SUO_NOME.match(v))


# Quello che impegna lui, e lo decide lui con una domanda sola. «Accetto» e basta di solito e' l'avviso dei cookie (a quello risponde di no il programma); ma se la pagina dice «accetta i termini» e' un patto anche quello.
# Valeva solo se il nome diceva «termini» o «prova»: «Ho letto e accetto», «Accetta e continua», «Attiva abbonamento», «Crea account» si premevano senza chiedere (30/12/2026).
_DICE_SI = r"(?:accett|acconsent|sottoscriv|approv|accept|agree|consent|akzeptier|zustimm|stimme|acept|aceit|concord)\w*"
_COL_PATTO = r"(?:termin[ie]|condizion[ei]|contratt[oi]|regolament[oi]|licenz[ae]|informativ[ae]|trattamento|clausol[ae]|terms|conditions|licen[cs]e|agreement|eula|contract|\w{0,20}bedingungen|agb|vertrag|terminos|condiciones|contrato|termos|condicoes|contrat)"
_SENZA_DIRLO = r"(?<!senza )(?<!non )(?<!without )(?<!not )(?<!ohne )(?<!nicht )(?<!sans )(?<!sin )(?<!sem )(?<!no )"
_IMPEGNA = {k: re.compile(v) for k, v in {
    "patto": rf"\b{_SENZA_DIRLO}{_DICE_SI}\b.{{0,40}}?\b{_COL_PATTO}\b|\b{_COL_PATTO}\s(?:\w+\s){{0,2}}(?:akzeptieren|zustimmen)\b|\b(?:ho (?:letto|preso visione)|i have read|i've read|ich habe|j'ai lu|he leido|li)\b.{{0,60}}?\b{_DICE_SI}\b|"
             rf"^(?:(?:si|ok|okay|yes|ja|oui)\W+)?(?:i |ich |je |j')?{_DICE_SI} ?(?:e|ed|and|&|und|et|y|\+) ?(?!chiud|close|schlie|ferm|cierr|cerr|fech)\w+|^\w+ (?:e|and|&|und|et|y) {_DICE_SI}$",
    "prova": r"^(?:attiva|inizia|avvia|comincia|prova|richiedi|ottieni|start|begin|try|get|activate)\w*\b.{0,25}?(?:\b(?:prova|periodo di prova|trial)\b.{0,20}|\bgratis (?:per )?\d+ (?:giorni|mes[ei])|\bfree (?:for )?\d+ (?:days|months?))|^(?:free )?trial\b|"
             r"^(?!.{0,60}\b(?:download|scaric\w*|preventiv\w*|quote|test(?!en\b|e\b)|quiz|gioc\w*|games?|online)\b)(?:prova(?:l[oa]|ci|re)?|inizia|comincia|attiva|try|start|get started|begin|teste?|essaye[rz]|essai|prueba|probar|empieza|iniciar|experimente|commencer)\b.{0,30}?\b(?:grat(?:is|uit\w*)|free)\b|"
             r"\b(?:kostenlos|gratis)\b.{0,20}?\btesten\b|\b(?:essai|prueba|teste) grat\w+|"
             r"^(?:attiva|sottoscrivi|inizia|avvia|conferma|rinnova|prendi|fai|start|activate|confirm|begin|renew|activer|activar|ativar)\w*\b.{0,25}?\b(?:abbonament[oi]|subscription|membership|abonnement|suscripcion|assinatura|premium)\b|^abbona(?:ti|rsi|mi)\b|"
             r"^(?:passa (?:a|al|alla)|upgrade to|go|get) (?:il |piano )?(?:premium|pro|plus|gold)\b|\babo (?:starten|abschlie\w+)\b",
    "iscrizione": r"^(?:jetzt |ora )?(?:crea(?:re)?|apri|create|open|creer|crear|criar|abrir|ouvrir)\b.{0,25}?\b(?:account|profilo|utenza|conto|compte|cuenta|conta)\b|\bkonto (?:erstellen|eroffnen|anlegen)\b|"
                  r"^(?:jetzt |ora |je m')?(?:registrati|registrarsi|registrieren|iscriviti|iscriversi|sign up|register|join(?= (?:now|us|free|today)|$)|s'inscrire|inscrivez|inscris|registrarse|registrate|inscrib\w+|cadastr\w+|inscrev\w+|subscribe|abonnieren|s'abonner|abonne|suscrib\w+|assin(?:ar|e)$)(?!\w)",
    "candidatura": r"^(?:jetzt |ora |je )?(?:candidati\b|candidarsi\b|apply (?:now|here|online|today|for)\b|easy apply\b|bewerben\b|bewirb dich|postul(?:er|e|ez|ar|arse|ate)\b|solicitar (?:empleo|trabajo|plaza)|candidat(?:ar|e)-se)",
    "firma": r"^(?:(?:firma|firmare|firmo)(?: (?:la|il|lo|questa|questo|ora|adesso|subito|anche|e|per)\b| l'|$)|sign (?:the|this|a|now|here|and|petition|document|contract)\b|je signe\b|signe[rz]\b|firmar\b|assinar (?:a|o|peticao|contrato)\b)|\b(?:unterschreiben|unterzeichnen)$",
}.items()}
_ACCETTA_E_BASTA = re.compile(rf"^(?:(?:si|ok|okay|yes|ja|oui)\W+)?(?:i |ich |je |j')?{_DICE_SI}$|^(?:sono |sind |ich bin )?(?:d'accordo|d'accord|de acuerdo|einverstanden)$")
# Come lo chiede lui. «Accettano i cani?», «quanto costa l'abbonamento?», «come ci si iscrive?» non sono ordini.
_L_HA_DETTO = {k: re.compile(v) for k, v in {
    "patto": rf"\b(?:accett(?:a|o|i|are|iamo)|accept|agree to|akzeptier\w*|acept\w*|aceit\w*)\s(?:[\w']+\s){{0,4}}?(?:\w+')?(?:{_COL_PATTO}|privacy|patti|tutto|quello|everything|alles|tout|todo|tudo)\b|\baccetta(?:l[ioae]\b| tu\b| pure\b|\W*$)|\baccept (?:it|them)\b",
    "prova": r"\b(?:attiv|inizi|avvi|cominci|prend|fa|fai|fammi|sottoscriv|rinnov|vogli|vorre|start|activate|get|begin|renew)\w*\s(?:[\w']+\s){0,4}?(?:\w+')?(?:prova|trial|abbonament[oi]|subscription|premium|periodo di prova)\b|\battiva(?:l[ao]|mel[ao])\b|\babbona(?:mi|rmi|ci|rci)\b|\bmi (?:voglio |vorrei )?abbon\w+|\bsubscribe me\b|"
             r"\b(?:usa|sfrutta) (?:la |il )?(?:prova|periodo) (?:di prova )?grat\w+",
    "iscrizione": r"\b(?:iscriv(?:i|imi|ici|ilo|ila|ili|ile|ermi|erci|erlo|erla|erli)|registra(?:mi|ci|lo|la|rmi|rci)|mi (?:iscriv|registr)\w+|(?:cre|apr|fa|fai|fammi|compil|complet|mand|invi|open|make|create)\w*\s(?:[\w']+\s){0,4}?(?:\w+')?(?:account|profilo|conto|iscrizion[ei]|registrazion[ei]|registration)|"
                  r"sign (?:me |us |him |her )?up|register (?:me|us)|subscribe|melde? mich an|registrier mich|inscri(?:s|vez)-moi|inscribeme|registrame|suscribeme|inscreva-me)\b",
    "candidatura": r"\b(?:candida(?:mi|rmi|ci|rci)|mi (?:voglio |vorrei )?candid\w+|(?:mand|invi|fa|fai|fammi|present|compil|send|submit)\w*\s(?:[\w']+\s){0,4}?(?:\w+')?(?:candidatur[ae]|curriculum|cv|resume|domanda|application)|apply (?:for|to)|bewirb mich|postule pour moi)\b",
    "firma": r"(?<!la )(?<!una )(?<!di )(?<!mia )\b(?:firm(?:a|ala|alo|ami|are|arla|arlo|iamo|ar)|sign(?:er|ez)?|unterschreib\w*|unterzeichn\w*)\b(?! (?:in|up|out)\b)",
}.items()}
_NON_LO_ORDINA = re.compile(r"\b(?:senza|non|mai|niente|nessun\w?|prima di|invece di|without|don't|do not|never|not|ohne|nicht|sans|sin|sem|quanto (?:costa|costerebbe|viene|e)|come (?:si fa|faccio|posso|funziona)|conviene)(?:\s[\w']+){0,3}\s{0,2}$")
_LO_VIETA = {k: re.compile(rf"\b(?:senza|non|mai|niente|nessun\w?|without|don't|do not|never|ohne|kein\w*|sans|sin|sem)\s(?:(?!vedo|trovo|riesco|so |c'e|capisco)[\w']+\s){{0,3}}?(?:\w+')?(?:{v})") for k, v in {
    "patto": r"accett|accept|agree|akzeptier|acept|aceit", "prova": r"abbon|prov[ae] grat|trial|subscri|abonn|suscri|assina", "iscrizione": r"iscriv(?!e\b|ono\b)|iscrizion|registra|account|sign(?:ing)? up|regist|konto|compte|cuenta",
    "candidatura": r"candidar|apply|bewerb|postul", "firma": r"firmar|firmi|sign(?:ing)?\b(?! (?:in|up|out))|unterschreib"}.items()}


def _nome(voce, fino: int = 160) -> str:
    return re.sub(r"\s+", " ", liscio(str(voce or "")[:fino])).strip(" .…»>:«\"'!")


def impegno(nome) -> str:
    """Che cosa lascia a nome dell'utente un pulsante che si chiama cosi': un «patto», una «prova» (e un abbonamento: poi si paga), un'«iscrizione», una «candidatura», una «firma». "" = niente, o i cookie."""
    v = _nome(nome)
    return "" if "cookie" in v else next((che for che, r in _IMPEGNA.items() if r.search(v)), "")


def _ordinato(che: str, chiesto) -> bool | None:
    """True: l'ha chiesto lui, con le sue parole (chi dice «iscrivimi» sa che ci sono dei termini da accettare; una prova che poi si paga la deve dire). False: ha scritto di non farlo. None: non ne ha parlato."""
    detto = liscio(re.sub(r"(?i)\b(?:è|sono) attiv\w+", " ", str(chiesto or "")[:6000]))
    l_ha_detto = lambda k: any(not _NON_LO_ORDINA.search(detto[max(0, m.start() - 60):m.start()]) for m in _L_HA_DETTO[k].finditer(detto))  # noqa: E731
    if any(l_ha_detto(k) for k in ((che, "prova") if che == "prova" else (che, *_IMPEGNA) if che == "patto" else (che, "prova"))):
        return True
    return False if _LO_VIETA[che].search(detto) else None


def l_ha_ordinato(stato: dict, che: str) -> bool | None:
    """Come _ordinato, per questa richiesta: con un «sì» sotto a «Vuoi che accetti i termini?» vale anche la domanda a cui ha risposto."""
    from . import dove_eravamo, estranei   # solo qui: si appoggiano a tante altre
    si = dove_eravamo._UN_SI.fullmatch(dove_eravamo._liscio(dove_eravamo._di_adesso(stato)))
    return _ordinato(che, estranei.detto_da_lui(stato) if si else estranei.chiesto_da_lui(stato))


def lo_decide_lui(nome, tipo="", chiesto="") -> bool:
    """«Accetto i termini di servizio», «Attiva la prova gratuita»: impegnano lui. Se non l'ha chiesto, prima di premerli glielo si domanda. Un link apre una pagina (tranne «Accetto…»), e una casella si vede nella conferma del modulo."""
    che = "" if tipo in ("casella", "scelta", "scheda", "campo di testo", "area di testo") else impegno(nome)
    return bool(che) and not (tipo == "link" and che != "patto") and not _ordinato(che, chiesto)


def che_impegna(stato: dict, chi, elenco: dict, trovato: tuple, nome) -> tuple[str, str]:
    """(il nome vero, che impegno e') di quello che si sta per premere, "" se non impegna. Il nome e' quello dell'elenco: l'AI scriveva «Accetto» per «Accetto i termini e le condizioni», «Inizia» per «Inizia la prova gratuita
    di 30 giorni», e si premeva senza chiedere (30/12/2026). trovato: elenco_visto._di_chi. Se il numero non torna, il programma cerca il nome anche dentro agli altri: valgono tutti quelli."""
    detto = _nome(nome)
    suoi = [trovato[1:3]] if trovato[0] else [v[:2] for v in elenco.values() if len(detto) > 2 and v[0] not in ("riga", "testo") and (detto in _nome(v[1]) or len(_nome(v[1])) > 2 and _nome(v[1]) in detto)]
    for tipo, vero in [*suoi, *([] if suoi and trovato[0] and suoi[0][0] != "pulsante" else [("", str(nome or ""))])]:
        if lo_decide_lui(vero, tipo):
            return vero, impegno(vero)
        if tipo in ("", "link", "pulsante") and _ACCETTA_E_BASTA.match(_nome(vero)):   # «Accetto», e sopra «per leggere accetta i termini»
            from . import ultimo_clic   # solo qui: si appoggia a tante altre
            scritte = [liscio(r[:400]) for r in ultimo_clic._scritte(stato, chi)]
            if any(_IMPEGNA["patto"].search(r) for r in scritte) and not any("cookie" in r for r in scritte):
                return vero, "patto"
    return "", ""


_NON_LO_MANDA = re.compile(r"^(?:mostra|nascondi|show|hide|anzeig|verberg|affich|masqu|ocult|genera|svuota|cancella|clear|x$)|^$")   # sta accanto al campo: l'occhio della password, la crocetta


def da_tastiera(stato: dict, chi, gesto: str, a: dict) -> dict:
    """Quello che si preme senza cliccarlo: con Invio o spazio il pulsante dov'e' arrivato il tab, con Invio in un campo il pulsante del suo modulo. «Accetto i termini» e «Crea account» cosi' passavano senza chiedere,
    e «tab fino a li', poi invio» lo consiglia il programma quando un clic va a vuoto (30/12/2026). {} = niente, o non si sa."""
    from . import elenco_visto, parole_pc, pc_pagina   # solo qui: si appoggiano a tante altre
    tasto = (pc_pagina.tasto(str(a.get("tasti") or "")) or {}).get("key") if gesto == "pc_browser_tasti" else "Enter" if gesto == "pc_browser_scrivi" and a.get("invio") else ""
    if tasto not in ("Enter", " "):
        return {}
    elenco, righe = (stato.get("elenchi_pc") or {}).get(chi) or {}, (stato.get("righe_pc") or {}).get(chi) or {}
    n = gesto == "pc_browser_scrivi" and elenco_visto._di_chi(elenco, a, True)[0] or next((k for k, r in righe.items() if "[cursore qui]" in r), 0)
    if dal_campo := n in elenco and elenco[n][0] in elenco_visto.SI_SCRIVE:
        if tasto != "Enter" or elenco[n][0] != "campo di testo" or parole_pc.di_ricerca(elenco[n][1]):
            return {}
        dopo = [k for k in list(elenco)[list(elenco).index(n) + 1:] if elenco[k][0] in ("pulsante", "link") and not _NON_LO_MANDA.search(_nome(elenco[k][1]))]
        n = next((k for k in dopo[:4] if elenco[k][0] == "pulsante"), 0)   # piu' in la' e' il pulsante di un'altra cosa: la newsletter in fondo alla pagina
    return {**{k: a[k] for k in ("mano", "spiegazione", "manda_a") if a.get(k)}, "numero": n, "nome": elenco[n][1], "dal_campo": dal_campo} if n in elenco else {}


def _parole(t) -> set[str]:
    return {p[:5] for p in re.findall(r"[^\W\d_]{4,}", liscio(t))}


def mostra(voce, del_menu="", chiesto="") -> bool:
    """La voce, dal nome, fa vedere qualcosa e basta. del_menu: il menu che la contiene («Noleggi»); chiesto: la richiesta dell'utente."""
    v = re.sub(r"\s+", " ", liscio(str(voce or "")[:120])).strip(" .…»>:")
    v = _ARTICOLO.sub("", v)
    if len(v) < 3 or _FA_ORA.search(_DA_FARE.sub(" ", v)):
        return False
    if _VISTA.match(v) or _PLURALE.match(v):
        return True
    prima = re.match(r"([^\W\d_]{4,}+)(?!\s+(?:tutt[oaie]|il|lo|la|i|gli|le|un[oa]?|all|the|alle|tous|toutes|todos|todas|les|los|las)\b)", v)   # «Fattura tutto» e' un ordine
    return bool(prima) and prima[0][:5] in (_parole(str(del_menu or "")[:200]) | _parole(str(chiesto or "")[:4000]))


def biglietteria(nome, tipo: str = "link", dove: str = "") -> bool:
    """«Compra i biglietti», «Acquista online»: il collegamento alla pagina dove si scelgono, coi prezzi. Aprirla non compra niente, e il prezzo sta li' (30/12/2026). Un pulsante, o una pagina dove si sta gia' pagando (dove: titolo e indirizzo), no."""
    return tipo == "link" and chi_paga.verso_la_biglietteria(nome, dove)


def innocuo(link) -> bool:
    """Un collegamento di un sito: di solito porta a una pagina, qualunque nome abbia. Restano fuori quelli che nel nome dicono di fare qualcosa («Disdici», «Acquista ora», «Esci»)."""
    v = re.sub(r"\s+", " ", liscio(str(link or "")[:120])).strip(" .…»>:")
    return len(v) >= 3 and not re.match(_AGISCE, _ARTICOLO.sub("", v)) and not a_suo_nome(v) and not impegno(v) and not re.search(r"\b(?:carrello|cart|checkout|warenkorb|panier|carrito|carrinho|logout)\b", v)
