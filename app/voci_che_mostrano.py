"""«Elenco noleggi» si guarda, «Azzera tutti i contatori» no (25/12/2026).

Quando l'AI risponde «qui non c'e'», l'app apre da sola la voce di menu dove puo' stare (app/al_posto_suo.py). Prima scartava le voci che cominciano con un verbo conosciuto («Elimina», «Stampa»…) e premeva le
altre: a «quanto ha consumato l'interno 4?» premeva «Contatori > Azzera tutti i contatori», a «quali fatture sono da mandare?» «Trasmetti fatture allo SDI». Un elenco di verbi non finisce mai: qui si fa il contrario,
e si apre solo quello che dal nome fa vedere qualcosa e basta. Se non si capisce non si preme: lo decide l'AI, con i controlli di sempre."""
from __future__ import annotations

import re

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
_DA_FARE = re.compile(r"(?<!\w)(?:da|to be|to|zu|a|por|para)\s+(?:essere\s+)?\w+")   # «Fatture da inviare»: quelle da inviare, si guardano
_PLURALE = re.compile(r"^\w{3,20}[ie]\s+(?:(?:di\s+(?:oggi|ieri|domani|quest[ao]|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)|per\s+(?:data|nome|mese|anno|giorno|client[ei]|tipo)|del\s+(?:giorno|mese)|dell[ae'](?:\s+settimana|anno)?|in\s+(?:corso|scadenza|ritardo|arrivo)|da\s+\w+(?:are|ere|ire))\b|"
                      r"(?:libe|scadu|scop|aper|attiv[ie]\b|presen|mancan|previs|emess|ricevu|registra|iscrit|occupa|disponibil|arretra|recen|passa|futu|prossim|ultim|giornalier|mensil|settimanal|annual)\w*)")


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


def innocuo(link) -> bool:
    """Un collegamento di un sito: di solito porta a una pagina, qualunque nome abbia. Restano fuori quelli che nel nome dicono di fare qualcosa («Disdici», «Acquista ora», «Esci»)."""
    v = re.sub(r"\s+", " ", liscio(str(link or "")[:120])).strip(" .…»>:")
    return len(v) >= 3 and not re.match(_AGISCE, _ARTICOLO.sub("", v)) and not re.search(r"\b(?:carrello|cart|checkout|warenkorb|panier|carrito|carrinho|logout)\b", v)
