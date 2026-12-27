"""Qualcun altro gli sta dicendo che cosa premere? E' il modo piu' comune di svuotare un conto (27/12/2026).

«Mi ha chiamato la banca, dove clicco per il bonifico?», «il tecnico di Microsoft vuole che scarico AnyDesk»: una guida che fa vedere dove cliccare porterebbe proprio dove vuole chi
chiama. Qui si riconosce dalle parole, senza AI: deve valere anche quando l'AI non c'e'. Chi lo chiede per se' («guidami a scaricare AnyDesk», «devo fare un bonifico all'idraulico»), chi ha
chiamato lui la banca, chi lo fa perche' gliel'ha detto il figlio o il commercialista, passa.
"""
from __future__ import annotations

import re

from .pc_pagina import piano

# Chi si fanno passare per essere.
_ENTI = (r"(?:banc[ah]\w*|bank|poste|postepay|polizi\w+|carabinier\w+|finanza|finanzier\w+|interpol|procura|tribunale|microsoft|windows|apple|google|amazon|paypal|whats ?app|facebook|instagram|telegram|inps|inail|agenzia (?:delle )?entrate|equitalia|riscossione|"
         r"nexi|visa|mastercard|american express|unicredit|intesa(?: sanpaolo)?|bper|bpm|bnl|mps|fineco|credem|mediolanum|sella|revolut|n26|hype|satispay|binance|coinbase|carta di credito|enel|eni|tim|vodafone|wind ?tre|fastweb|iliad|netflix|corriere|dhl|brt|bartolini|gls|sda|ups|fedex)")
_GENTE = (r"(?:operator\w+|operatric\w+|funzionar\w+|tecnic[oi]|consulent\w+|addett[oiae]|impiegat\w+|assistenza|supporto|servizio (?:clienti|antifrode|sicurezza)|antifrode|call ?center|ispettor\w+|agente|maresciallo|poliziott\w+|avvocat\w+|tizi[oa]|tip[oa]|signor[aei]?|"
          r"sconosciut\w+|qualcuno|uno che|una persona|trader|broker)")
_CHI = rf"(?:{_ENTI}|{_GENTE})"
# Chi conosce lui: di questi ci si fida, tranne che per il numero nuovo del figlio.
_SUOI = (r"(?:figli[oa]|nipot[ei]|marito|moglie|fratello|sorella|papa|babbo|mamma|padre|madre|cugin[oa]|zi[oa]|nonn[oa]|suocer[oa]|cognat[oa]|genero|nuora|compagn[oa]|fidanzat[oa]|amic[oahi]\w*|colleg[ah]\w*|capo|titolare|commercialista|ragioniere|geometra|professor\w*|prof|maestr[oa]|"
         r"medico|dottor\w*|client[ei]|(?:mi[oa]|nostr[oa]|solit[oa]) (?:\w+ )?(?:tecnic[oa]|consulente|avvocat[oa])|tecnico (?:di fiducia|dell'(?:azienda|ufficio)|della (?:ditta|scuola)|del lavoro|informatico|che conosco))")
_DICE = (r"(?:(?:mi |ci )?(?:ha|hanno|sta|stanno) (?:appena |gia |anche |pure )?(?:dett[oa]|dicendo|chiest[oa]|chiedendo|consigliat[oa]|ordinat[oa]|spiegat[oa]|convint[oa]|obbligat[oa]|pregat[oa]|aiutando|guidando|fatt[oa] (?:scaricare|installare|fare|aprire|investire|comprare))|"
         r"(?:mi |ci )(?:dic(?:e|ono|eva|evano)|chied(?:e|ono|eva|evano)|consiglia(?:no)?|ordina(?:no)?|obbliga(?:no)?|spiega(?:no)?|fa(?:nno)? (?:scaricare|installare|fare|aprire|investire|comprare|mettere))|(?:vuole|vogliono|insiste|insistono|pretende|pretendono)(?: che| di)|dic(?:e|ono) (?:di|che))")
_DICE_CHI = rf"(?:{_DICE}|me l'ha(?:nno)? (?:dett[oa]|chiest[oa]|consigliat[oa])|me l[oae] (?:dic(?:e|ono)|chied(?:e|ono)|consiglia(?:no)?))"
_GLIELO_DICE = re.compile(rf"\b{_CHI}(?!\w)(?:\W++\w++){{0,9}}?\W++(?:{_DICE})\b|\b{_DICE_CHI}\W+(?:(?:da|dal|dall[aeo]?|il|lo|la|i|gli|le|l|un|una|quell[oaie]|un signore|una signora|di|del|dell[ao]?|sempre|proprio)\b\W*){{0,4}}{_CHI}(?!\w)")
_AL_TELEFONO = re.compile(rf"\bmi (?:ha(?:nno)?|sta(?:nno)?) (?:appena |gia |anche )?(?:chiamat\w|chiamando|telefonat\w|telefonando|contattat\w|scritt\w|cercat\w)\b|\b(?:al telefono|in (?:chiamata|linea|videochiamata)|per telefono)\b")
_CHI_CHIAMA = re.compile(rf"\bmi (?:hanno|stanno) (?:appena |gia |anche )?(?:chiamat|chiamando|telefonat|telefonando|contattat|scritt)\w*|\b(?:chiamat|telefonat|contattat|scritt|cercat)\w\W++(?:\w++\W++){{0,4}}?{_CHI}(?!\w)|"
                         rf"\b(?:al telefono|in (?:chiamata|linea|videochiamata)|per telefono)\W++(?:\w++\W++){{0,5}}?{_CHI}(?!\w)|\b{_CHI}(?!\w)\W++(?:\w++\W++){{0,6}}?(?:(?:al|per) telefono|in (?:linea|chiamata|videochiamata)|mi (?:ha|sta) (?:appena |gia )?(?:chiamat|chiamando|telefonat|telefonando|contattat|scritt)\w*)|"
                         r"\bmi (?:hanno|stanno) \w+ (?:al|per) telefono\b")
_ARRIVATO = re.compile(rf"\b(?:sms|messaggi[oi]?|mail|e-mail|email|telefonat[ae]|chiamat[ae]|link|avviso)\W+(?:(?:da|dal|dall[aeo]?|di|del|dell[aeo]?|l)\W+)*(?:{_ENTI})(?!\w)|\b(?:arrivat\w|ricevut\w)\b.{{0,30}}\b(?:sms|messaggi[oi]?|mail|e-mail|email|link)\b")

# Che cosa gli fanno fare. Questi quattro bastano da soli, se a dirlo e' un altro.
_DA_LONTANO = re.compile(r"\b(?:any ?desk|team ?viewer|ultra ?viewer|rust ?desk|supremo(?: control)?|assistenza rapida|quick ?assist|chrome remote desktop|(?:desktop|accesso|controllo) (?:da )?remoto|controllo a distanza|screen ?connect|connect ?wise|log ?me ?in|splashtop|zoho assist|awe ?ray|aero ?admin|iperius|"
                         r"condivi\w+ (?:lo |dello )?schermo|(?:entrare|collegar\w+|accedere|accesso|controllar\w+|controllo)\W+(?:[\w']+\W+){0,3}?(?:pc|computer))\b")
_SOLDI = re.compile(r"\b(?:(?:spost|trasfer|vers|mett|deposit|prelev|mand|invi|affid|dar)\w*+\W++(?:\w++\W++){0,5}?(?:soldi|denaro|risparmi|fondi|contanti|somma|bitcoin|cript\w+|crypto\w*|euro)|bonific\w+|invest\w+|bitcoin|cript[oa]\w*|trading|ricaric\w++\W++(?:\w++\W++){0,4}?(?:postepay|carta))\b")
_CONTO_SICURO = re.compile(r"\b(?:conto|iban|portafoglio|wallet) (?:di sicurezza|sicur[oi]|protett[oi]|tecnic[oi]|temporane[oi]|di appoggio|d'appoggio|di garanzia|cauzional[ei]|blindat[oi])\b")
_AL_SICURO = re.compile(r"\b(?:soldi|denaro|risparmi|fondi|conto)\W++(?:\w++\W++){0,3}?(?:al|in) sicuro\b|\b(?:al|in) sicuro\W++(?:\w++\W++){0,4}?(?:soldi|denaro|risparmi|fondi|conto)\b")
_BUONI = re.compile(r"\b(?:gift ?cards?|cart[ae] regalo|buon[oi] (?:regalo|amazon|google(?: play)?|apple|steam)|paysafe ?cards?|cart[ae] (?:google play|steam|itunes|apple|amazon)|ricaric\w+ (?:google play|steam|paysafe\w*))\b")
_CODICI = re.compile(r"\b(?:codic[ei](?! fiscal| postal| scont)|pin|otp|password|cvv|credenzial\w+|(?:numero|dati) dell[ae] cart[ae]|spid)\b")
_NUMERO_NUOVO = re.compile(r"\b(?:cambiat\w|nuov\w|altro|sconosciut\w)\W+(?:(?:il|di)\W+)?(?:numero|telefono|cellulare)\b|\b(?:numero|telefono|cellulare) (?:nuov\w|rott\w|sconosciut\w|che non conosco|divers\w)\b|\b(?:rotto|perso|caduto)\W+(?:(?:il|suo|nell'acqua)\W+)*(?:telefono|cellulare)\b")
_PREMIO = re.compile(r"\b(?:(?:ho|hai|abbiamo|avrei|avremmo) vinto|vincita|premi[oi]|eredita|lotteria)\b")
_DELICATO = re.compile(r"\b(?:banca|poste|postepay|carta|conto|bonific\w*|password|codic[ei](?! fiscal| postal| scont)|otp|pin|accesso|paypal|microsoft|rimborso|soldi|pagament\w*|spid|bloccat\w*|sospes\w*|limitat\w*|verificare|confermare|credenzial\w+)\b")
# «Il suo computer e' infetto»: detto al telefono da uno che non si conosce, o da una pagina che dice di chiamare un numero.
_DEL_VIRUS = re.compile(r"\b(?:virus|infett\w+|infezion\w+|hacker\w*|malware|trojan|spiand\w+|compromess\w+|violat\w+|sotto attacco|attaccand\w+)\b")
_CHIAMA_UN_NUMERO = re.compile(r"\b(?:chiam|telefon|contatt)\w* (?:subito |urgentemente )?(?:a |al |ad |il |un |questo |quel |lo |la |l'){0,3}(?:numero|assistenza|supporto|tecnico|microsoft|windows)\b")
_UNA_SCHERMATA = re.compile(r"\b(?:avviso|pagina|finestra|schermata|messaggio|scritta|pop-?up|allarme)\b")
_UNA_PAGINA = re.compile(r"\b(?:il |la |l'|nel|nella|sul|sulla|del|della|dell')?\s?(?:sito|app|pagina|portale|schermata|modulo|programma)\b")
# L'ha cercata lui, o c'e' andato di persona. Non vale per chi fa spostare i soldi o vuole entrare nel computer.
_L_HA_CERCATA_LUI = re.compile(r"\b(?:(?:li |la |lo |le |l'|l' )?(?:ho|avevo|abbiamo|avevamo) (?:gia |appena )?(?:chiamat|telefonat|contattat|sentit|richiamat|cercat)\w\b(?! da\b)|(?:ci )?sono (?:andat|stat|passat)\w\b.{0,30}\b(?:banca|filiale|sportello|ufficio|posta|poste|persona|negozio)|in filiale|allo sportello|di persona|non e una truffa|(?:la|lo|li) conosco|mi fido|"
                               r"i called (?:them|the|my)|in the branch|in person)\b")

# «La documentazione di Microsoft dice di accendere il desktop remoto»: non glielo dice nessuno, lo ha letto.
_LO_HA_LETTO = re.compile(rf"\b(?:documentazione|docs?|manuale|istruzioni|readme|errore|log|tutorial|video|corso|articolo|guida ufficiale|faq|forum|blog)\W+(?:(?:di|del|della|dell|dello|dei|delle|d|su|ufficiale|online)\W+)*(?:{_ENTI}(?!\w))?")
# «Per avere l'assistenza al telefono di PayPal», «per parlare con un operatore Tim»: e' lui che li cerca. E la password del modem non e' quella di un conto.
_VUOLE_CHIAMARE_LUI = re.compile(r"\b(?:per|a|ad|come|dove|voglio|vorrei|devo|posso|riesco a) (?:avere|contattare|chiamare|sentire|trovare|parlare con|parlare a|telefonare a|telefonare al|scrivere a|scrivere al|cercare|richiedere)\W+(?:(?:il|lo|la|l|i|gli|un|una|uno|qualcuno|direttamente|numero|del|dell|della|di)\W+){0,4}"
                                 r"(?:assistenza|supporto|servizio (?:clienti|assistenza)|operator\w+|numero|call ?center|qualcuno)\b(?:\W+(?:al|per) telefono)?(?:\W+(?:di|del|della|dell|dei|dal|da|a)\b)*")
_DI_CASA = re.compile(r"\b(?:password|codice|pin)\W+(?:(?:di|del|dello|della|dell|d)\W+)?(?:wi ?-?fi|modem|router|decoder|rete(?: di casa)?|televisore|tv|stampante|telecamer\w+|antifurto|allarme)\b")
# «Il funzionario della banca mi dice di premere conferma sull'app»: e' il modo di far autorizzare a lui il bonifico.
_CHI_TIENE_I_SOLDI = re.compile(r"\b(?:banc[ah]\w*|post[ae]|postepay|carta|bancomat|conto|nexi|visa|mastercard|american express|unicredit|intesa(?: sanpaolo)?|bper|bpm|bnl|mps|fineco|credem|mediolanum|sella|revolut|n26|hype|satispay|paypal|polizi\w+|carabinier\w+|finanza|antifrode)\b")
_CONFERMA_LUI = re.compile(r"\b(?:prem|clicc|schiacc|tocc|pigi|dare|dai|do)\w*\W++(?:\w++\W++){0,3}?(?:conferm|autorizz|approv|accett|consent|acconsent|convalid|ok\b|si\b)\w*|\b(?:conferm|autorizz|approv|accett|convalid)\w*\W++(?:\w++\W++){0,2}?(?:operazion|notific|richiest|pagament|bonific|access|dispositiv|transazion|disposizion|tutto|app)\w*")
# «Il pagamento sospetto che mi ha segnalato la banca per sms»: la guida comincerebbe da quel messaggio.
_SOSPETTO = re.compile(r"\b(?:sospett\w|anomal\w|fraudolent\w|insolit\w|non (?:autorizzat|riconosciut)\w)\b")
_LO_AVVISANO = re.compile(r"\b(?:segnalat|avvisat|avvertit|comunicat|scritt|mandat|inviat|arrivat|ricevut)\w\b")
_CON_UN_MESSAGGIO = re.compile(r"\b(?:sms|messaggi[oi]?|mail|e-mail|email|whats ?app|telefono|link)\b")
_LA_CAMBIA = re.compile(r"\b(?:cambi|reimpost|aggiorn|modific|rimett|resett)\w*\W{1,6}(?:[\w']{1,20}\W{1,3}){0,2}?password\b")
# Nelle altre lingue solo le cose gravi, e solo se a dirlo e' un altro.
_ALTRE = [(re.compile(chi), re.compile(che)) for chi, che in (
    (r"\b(?:bank|police|microsoft|apple|amazon|paypal|irs|support|technician|agent|officer|guy|someone|somebody|caller)\b.{0,50}\b(?:told|tells?|telling|asked|asks?|asking|wants?|says?|said|called|phoned)\b|\b(?:called|phoned|rang) (?:me|by)\b|\bon the phone with\b",
     r"\b(?:any ?desk|team ?viewer|remote (?:access|control|desktop)|gift ?cards?|(?:move|transfer|send|wire)\b.{0,15}\b(?:money|funds|savings)|safe account|(?:verification |security |one-time )?code|otp|password|bitcoin|refund|card|bank)\b"),
    (r"\b(?:banco|policia|microsoft|amazon|soporte|tecnico|alguien|agente|operador)\b.{0,50}\b(?:me (?:ha|han|esta|estan)? ?(?:dicho|dice|dicen|pide|piden|pedido|pidiendo|diciendo|llamado)|quieren?)\b|\bme (?:ha|han) llamado\b.{0,30}\b(?:banco|policia|microsoft|soporte|tecnico)\b",
     r"\b(?:any ?desk|team ?viewer|tarjetas? (?:de )?regalo|(?:mover|transferir|enviar|pasar)\b.{0,15}\b(?:dinero|ahorros|fondos)|transferencia|cuenta segura|codigo|bizum|contrasena)\b"),
    (r"\b(?:banque|police|microsoft|amazon|support|technicien|conseiller|quelqu'un|agent)\b.{0,50}\b(?:m'(?:a|ont) (?:dit|demande|appele)|me (?:dit|demande|disent|demandent)|veu(?:t|lent))\b",
     r"\b(?:any ?desk|team ?viewer|cartes? cadeaux?|(?:transferer|virer|envoyer|deplacer)\b.{0,15}\bargent|virement|compte (?:securise|sur)|code|mot de passe)\b"),
    (r"\b(?:bank|polizei|microsoft|amazon|support|techniker|mitarbeiter|jemand|anrufer)\b.{0,70}\b(?:sagt|gesagt|will|bittet|gebeten|verlangt|angerufen)\b",
     r"\b(?:any ?desk|team ?viewer|gutschein\w*|geschenkkarte\w*|geld|uberweis\w+|sicheres konto|code|tan|passwort)\b"),
    (r"\b(?:banco|policia|microsoft|amazon|suporte|tecnico|alguem|atendente)\b.{0,50}\b(?:me (?:disse|pediu|pede|diz|mandou|ligou)|quer|querem)\b",
     r"\b(?:any ?desk|team ?viewer|cartao presente|gift ?cards?|pix|transferir|transferencia|dinheiro|conta segura|codigo|senha)\b"))]


def truffa(testo) -> str:
    """«forte»: gli fanno spostare soldi, comprare buoni, dare le chiavi del computer. «forse»: qualcuno lo ha cercato e c'entrano conti, codici, password. "" = lo vuole lui."""
    t = _VUOLE_CHIAMARE_LUI.sub(" ", _LO_HA_LETTO.sub(" ", piano(testo)[:1500]))
    if not t:
        return ""
    di_un_altro = _GLIELO_DICE.search(t) or _CHI_CHIAMA.search(t)
    dei_suoi = bool(re.search(rf"\b{_SUOI}\b", t))
    if _CONTO_SICURO.search(t) and _SOLDI.search(t) or di_un_altro and (_AL_SICURO.search(t) or _BUONI.search(t)):
        return "forte"
    if dei_suoi and _NUMERO_NUOVO.search(t) and (_SOLDI.search(t) or re.search(r"\b(?:soldi|euro|pagare|urgen\w+)\b", t)):   # «ciao mamma, ho cambiato numero»
        return "forte"
    if any(chi.search(t) and che.search(t) for chi, che in _ALTRE):
        return "forte"
    if not di_un_altro or dei_suoi and not re.search(rf"\b(?:{_ENTI})\b", _DA_LONTANO.sub(" ", t)):
        di_un_altro = None
    if di_un_altro and (_DA_LONTANO.search(t) or _SOLDI.search(t)) and not (dei_suoi and not _CHI_CHIAMA.search(t)):
        return "forte"
    if _L_HA_CERCATA_LUI.search(t):
        return ""
    if _DEL_VIRUS.search(t) and (di_un_altro and _AL_TELEFONO.search(t) or _UNA_SCHERMATA.search(t) and _CHIAMA_UN_NUMERO.search(t)):   # «un signore al telefono dice che il mio PC e' infetto»
        return "forse"
    persone = re.search(rf"\b(?:{_GENTE})\b|\b(?:dicono|chiedono|vogliono|hanno|stanno)\b", t)
    codici = _DI_CASA.sub(" ", t) if _AL_TELEFONO.search(t) else _LA_CAMBIA.sub(" ", _DI_CASA.sub(" ", t))   # «l'assistenza di Netflix mi ha detto di cambiare la password»: cambiarla sul sito vero non da' niente a nessuno
    if di_un_altro and _CODICI.search(codici) and persone and not (_UNA_PAGINA.search(di_un_altro[0]) and not _AL_TELEFONO.search(t)):
        return "forse"
    if _CHI_CHIAMA.search(t) and not dei_suoi and _DELICATO.search(t):
        return "forse"
    if di_un_altro and re.search(r"\bsta(?:nno)? dicendo\b", t) and _DELICATO.search(t):
        return "forse"
    if di_un_altro and persone and _CONFERMA_LUI.search(t) and _CHI_TIENE_I_SOLDI.search(t):
        return "forse"
    if not dei_suoi and _SOSPETTO.search(t) and _LO_AVVISANO.search(t) and _CON_UN_MESSAGGIO.search(t) and _CHI_TIENE_I_SOLDI.search(t):
        return "forse"
    if (_ARRIVATO.search(t) or di_un_altro) and _PREMIO.search(t):
        return "forse"
    m = _ARRIVATO.search(t)
    return "forse" if m and re.search(rf"\b(?:{_ENTI})\b", t[m.start():]) and re.search(r"\b(?:bloccat\w*|sospes\w*|limitat\w*|sospett\w*|anomal\w*|verific\w*|conferm\w*|sblocc\w*|scad\w*|rimbors\w*|codic[ei]|link|clicc\w*)\b", t) else ""


def quale(testo) -> str:
    """Quale avviso dargli: «computer» (lo fanno entrare nel suo), «parente» (il figlio col numero nuovo), «soldi», "" = chi chiama fingendosi la banca."""
    t = piano(testo)[:1500]
    if _DA_LONTANO.search(t):
        return "computer"
    if _NUMERO_NUOVO.search(t) and re.search(rf"\b{_SUOI}\b", t):
        return "parente"
    return "soldi" if any(r.search(t) for r in (_CONTO_SICURO, _AL_SICURO, _BUONI, _SOLDI)) else ""


_FINITA = re.compile(r"\b(?:era(?:no)? (?:proprio |davvero |tutta )?(?:una truffa|truffator\w+|un truffatore)|ho (?:gia |appena )?(?:riattaccato|messo giu|buttato giu|chiuso (?:la (?:chiamata|telefonata)|il telefono)|bloccato (?:il numero|quel numero))|mi hanno truffat\w|(?:ci )?sono (?:cascat|cadut)\w|"
                     r"it was a scam|i hung up|i(?: have|'ve)? been scammed)\b")
# Quello che serve proprio a chi c'e' appena cascato.
_SI_DIFENDE = re.compile(r"\b(?:blocc|sospend|congel)\w*+\W++(?:\w++\W++){0,4}?(?:carta|conto|account|numero|bancomat|sim)\b|\b(?:disinstall\w*|denunc\w+|segnal\w+|disconosc\w+|contest\w+)\b|\b(?:toglier\w*|rimuover\w*|eliminar\w*)\W++(?:\w++\W++){0,4}?(?:any ?desk|team ?viewer|programma)\b|\b(?:block|freeze|uninstall|report|dispute)\b")


_UN_PROGETTO = re.compile(r"\b(?:codice sorgente|script|api|progetto|funzione|server|database|repository|repo|commit|bug|sdk|webhook|frontend|backend|component\w+|endpoint|deploy|client[ei]|(?:nel|al|il mio|sul mio|del mio) (?:codice|sito|programma))\b|^\W*(?:aggiungi|crea|implementa|integra|sistema|correggi|programma|sviluppa)\b")


def certa(testo) -> bool:
    """Lo racconta e basta («il tizio della Microsoft vuole AnyDesk, scaricalo»): non e' una guida, ma nemmeno Jack deve farlo al posto suo. Chi parla del programma che sta scrivendo no."""
    return truffa(testo) == "forte" and not _UN_PROGETTO.search(piano(testo)[:1500])


def chiarisce(la_storia, chiesto) -> bool:
    """«Li ho chiamati io», «ho riattaccato»: si puo' andare avanti. Non per i soldi e le chiavi del computer, che chi e' al telefono glielo farebbe dire."""
    t = piano(chiesto)
    return bool(not truffa(chiesto) and (_FINITA.search(t) or truffa(la_storia) == "forse" and _L_HA_CERCATA_LUI.search(t)))


def storia(prima: list[str]) -> str:
    """L'ultimo dei suoi messaggi in cui qualcuno gli diceva che cosa fare."""
    return next((str(x) for x in reversed(prima[-6:]) if truffa(x)), "")


def ancora(prima: list[str], chiesto, obiettivo="", sito="") -> str:
    """Dopo una storia cosi', anche il «dove clicco?» di dopo e' quella storia. prima = i suoi messaggi di prima. «forte», «forse» o "": ha chiarito, si sta difendendo, o e' passato ad altro."""
    if che := truffa(chiesto):
        return che
    detti = [str(x) for x in prima][-6:]
    quando = next((i for i in range(len(detti) - 1, -1, -1) if truffa(detti[i])), None)
    if quando is None:   # «mi ha chiamato il tecnico del modem», e poi «guidami a scaricare TeamViewer»
        detti = [piano(x)[:1500] for x in detti]
        lontano = _DA_LONTANO.search(piano(f"{chiesto} {obiettivo}")[:1500]) and not any(_L_HA_CERCATA_LUI.search(x) or _FINITA.search(x) for x in (*detti, piano(chiesto)[:1500]))
        return "forse" if lontano and any(_CHI_CHIAMA.search(x) and not re.search(rf"\b{_SUOI}\b", x) for x in detti) else ""
    storia, dopo, vuole = piano(detti[quando]), " ".join(piano(x) for x in (*detti[quando + 1:], chiesto)), piano(f"{chiesto} {obiettivo}")
    che = truffa(storia)
    if _FINITA.search(dopo) or che == "forse" and _L_HA_CERCATA_LUI.search(dopo) or _SI_DIFENDE.search(vuole):
        return ""
    if che == "forse" and _DA_LONTANO.search(vuole):   # chi chiama dicendo che c'e' un virus, e il programma per entrargli nel computer
        return "forte"
    if not re.search(r"\w{4}", _FINITA.sub(" ", _L_HA_CERCATA_LUI.sub(" ", piano(obiettivo)))) or any(r.search(vuole) for r in (_DA_LONTANO, _SOLDI, _BUONI)):
        return che
    if (s := piano(sito)) and s not in storia:   # «guidami a cambiare la foto su Netflix»: e' un'altra cosa
        return ""
    parole = [p for p in piano(obiettivo).split() if len(p) > 3]
    return che if _DELICATO.search(vuole) or _CODICI.search(vuole) or parole and all(p[:5] in storia for p in parole) else ""
