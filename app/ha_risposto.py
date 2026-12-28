"""Che cosa hanno risposto la pagina o il programma al pulsante finale (25/12/2026).

Provando Jack con un'AI vera: «Invia la richiesta», e la pagina diceva «La richiesta non è stata inviata. Correggi e premi di nuovo», con sotto ogni campo che cosa non andava (il codice
utenza vuole otto cifre). Jack scriveva «MANDATO», l'AI non vedeva il perche', e all'utente arrivava «richiesta completata con successo». Lo stesso in un programma: «I metri cubi si
scrivono solo in cifre», e la risposta era «letture inserite e salvate».
Qui, senza AI e in qualunque lingua:
- le righe che nella pagina prima del clic non c'erano sono la sua risposta, e si danno tutte;
- «non è stata inviata» non e' «inviata»;
- il modulo e' ancora li' coi suoi dati e nessuno dice che e' partito: non lo si da' per fatto;
- un modulo riempito e mai salvato non si lascia: prima si preme il suo pulsante;
- «Salva» in una pagina dove non si e' cambiato niente non salva niente di nuovo: prima si scrive;
- all'utente si mostra tutto quello che parte, e il suo «si'» vale anche quando si corregge solo come e' scritto un dato.
Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

from . import come_la_vuole, date_campo, elenco_visto, pc_pagina

_NEGA = re.compile(r"(?i)\b(?:non|nessun\w?|no|not|never|cannot|nicht|kein\w{0,2}|nie|ne|pas|sin|n[aã]o|nunca|jamais|senza|niente|nulla|nothing|nichts|impossibile|unable|failed|errore|error|fehler)\b|n['’]t\b|\bn['’]")
# «Prenotazione effettuata», «Il tuo tavolo è riservato», «Numero prenotazione: 5521»: non erano una conferma, e a «Rigenera» il tavolo veniva prenotato un'altra volta (27/12/2026). Solo parole legate alla
# cosa fatta: «Area riservata», «Questo tavolo è riservato», «Inserisci il numero di prenotazione» e «Ti aspettiamo in negozio» stanno anche nelle pagine che non confermano niente.
_COSA_FATTA = (r"(?:prenotazione|iscrizione|registrazione|richiesta|domanda|candidatura|adesione|operazione)\s(?:(?:è|e['’])\sstata\s)?(?:effettuat|eseguit|presentat|inoltrat|trasmess)a\b|appuntamento\s(?:(?:è|e['’])\sstato\s)?fissato\b|"
               r"(?:(?:ti|vi)\s)?(?:sei|siete)\s(?:ora\s|adesso\s|già\s)?iscritt[oaie]\b|(?:tu[oae]|tuoi|vostr[oaie])\s(?:post[oi]|tavol[oi]|camer[ae])\s(?:è|e['’]|sono)\s(?:assicurat|garantit)[oaie]\b|pratica\s(?:n\.?\s?|nr\.?\s?|numero\s)?[\w/-]{1,20}\spresentata\b|"
               r"(?:tu[oae]|tuoi|vostr[oaie]|su[oae]|suoi)\s(?:tavol[oi]|post[oi]|camer[ae]|camp[oi]|stanz[ae]|ombrellon[ei])\s(?:è|e['’]|sono)\s(?:stat[oaie]\s)?riservat[oaie]\b|your\s(?:table|room|seat|spot|place)s?\s(?:is|are|has\sbeen|have\sbeen)\sreserved\b|"
               r"(?:(?:numero|codice|n\.|nr\.?|n°|riferimento)\s(?:di\s|della\s|d['’])?(?:prenotazione|ordine|pratica|richiesta|iscrizione|conferma)\s?:?|(?:booking|reservation|confirmation)\s(?:number|reference|code)\s?:?|(?:prenotazione|pratica|richiesta|iscrizione)\s(?:n\.?|nr\.?|n°|numero))"
               r"\s?#?(?=[a-z-]{0,8}\d)[\w/-]{1,20}(?=\s{0,2}(?:[.!·|,;()–—\n-]|$))")
_ACCETTATO = re.compile(r"(?i)\b(?:salvat|registrat|inviat|confermat|completat|ricevut|aggiunt|prenotat|spedit|inserit|aggiornat|modificat|grazie|a buon fine|riuscit|success|saved|sent|thank|received|confirmed|added|submitted|registered|"
                        r"booked|updated|completed|gespeichert|gesendet|danke|erhalten|erfolgreich|guardad|enviad|gracias|recibid|enregistr|envoy|merci|reçu|salv[ao]\b|obrigad|recebid|" + _COSA_FATTA + ")")
# «Non abbiamo cambiato niente: ne hai segnati 8» (25/12/2026): non l'ha preso, e Jack andava avanti.
_SI_LAMENTA = re.compile(r"(?i)\b(?:non|niente|nessun\w?|nulla|nothing|not)\b[^.!?\n«»]{0,25}\b(?:cambiat|modificat|salvat|registrat|changed|saved)\w*|\b(?:hai|avete|è stato) superat|\bal massimo \d|\btropp[eiao]\b|\btoo (?:many|long|short)\b|obbligator|\bmancant|\bmanca(?:no)?\b|non (?:è |e' |sono )?(?:valid|corrett|riconosciut|trovat)|\berrore\b|\berrat[oaie]\b|dev(?:e|ono) (?:essere|avere|contenere|cominciare|iniziare)|"
                         r"\bdevi (?:inserire|scegliere|selezionare|compilare|accettare|scrivere)|\bcorregg|\bcontrolla (?:i|il|la|le|lo|che|di)\b|\briprova\b|\brequired\b|\bmissing\b|\binvalid\b|must (?:be|have|contain)|"
                         r"please (?:enter|select|fill|choose|accept|correct|check)|\berror\b|pflichtfeld|ungültig|\bfehlt\b|obligatori|inv[aá]lid|obligatoire|manquant|obrigat[oó]ri|corrig|korrigier")
# «Conti Silvia ha già una guida alle 9:00», «esiste già un cliente con questo nome», «orario già occupato»: non l'ha preso. «Hai già un account?» e' una domanda della pagina, e non c'entra (26/12/2026).
C_E_GIA = re.compile(
    r"(?i)(?:\b(?:esist(?:e|ono)|c['’]?(?:è|e['’]|era)|ci sono|ha|hai|hanno|è|e['’]|sono|risulta\w*|era|erano)\s(?:stat[oaie]\s)?gi[àa]['’`]?\s(?:stat[oaie]\s)?(?:un['’oa]?\s?|l['’]|il\s|la\s|quest\w\s|un\s?altr\w\s|occupat|pres[oaie]\b|prenotat|assegnat|"
    r"registrat|iscritt|present|usat|utilizzat|in uso|vendut|riservat|impegnat|esistent|inserit)|\bgi[àa]['’`]? (?:esistent|presente|in uso|occupat|prenotat|pres[oa]\b|assegnat|iscritt)|"
    r"\balready (?:taken|booked|exists?|registered|in use|used|reserved|occupied|has an?|have an?|signed up|assigned|been (?:taken|booked|registered|used|reserved))|\b(?:has|have) already (?:an?|been (?:taken|booked|registered|used|reserved))|"
    r"\b(?:bereits|schon) (?:vergeben|belegt|vorhanden|registriert|gebucht|besetzt|verwendet|reserviert|angemeldet|eine?n?\b)|\bexistiert (?:bereits|schon)|"
    r"\bd[ée]j[àa] (?:pris|occup|r[ée]serv|enregistr|utilis|inscrit|une?\b)|\bexiste d[ée]j[àa]|"
    r"\bya (?:existe|est[áa] (?:ocupad|reservad|registrad|en uso|inscrit)|tiene un|hay un|ha sido (?:reservad|usad))|\bj[áa] (?:existe|est[áa] (?:ocupad|reservad|regist|em uso|inscrit)|tem um|h[áa] um|foi (?:reservad|usad)))(?![^.!?\n]{0,80}\?)")
_CHIEDE_PRIMA = re.compile(r"(?i)^\W*(?:scriv(?:i|ere|ete)\b|digit(?:a|are|ate)\b|mett(?:i|ere|ete)\b|write|type|selezion(?:a|are|ate|i)|inserisc[ia]\w*|inserire|scegli\w*|compila\w*|indica(?:re)?|specifica(?:re)?|completa(?:re)? (?:il|la|i|le|tutt\w)|(?:registrati|accedi|iscriviti|entra) per (?:complet|conferm|conclud|continu|proced|prenot|termin)\w{1,8}|bisogna|occorre|prima (?:devi|bisogna|di)|nessun\w* .{1,40}selezionat\w*|"
                           r"please|select|enter|choose|fill|specify|you (?:must|need)|no .{1,40} selected|bitte|wählen|veuillez|sélectionnez|choisissez|seleccion\w+|elija|introduzca|selecione|escolha|informe)\b")
# «Riserva il tavolo», «Completa la prenotazione», «Fissa appuntamento», «Inoltra la domanda», «Chiedi preventivo»: mandano via il lavoro come «Prenota» e «Invia», e la risposta della pagina non veniva letta (27/12/2026).
# Solo col nome intero: «Completa il profilo», «Riserva naturale» e «Fissa in alto» no, e «Completa l'ordine» paga. Le stesse parole le legge mai_salvato._PARTE: l'app non li preme mai senza il si' dell'utente
# (ultimo_clic.fa_partire); per questo con una parola da filtro nel nome («… di ricerca»), che li' vale come un filtro da premere e basta, restano com'erano.
PARTONO_ANCHE = (r"(?:riserva(?:re)?\s(?:(?:ora|adesso|subito|qui|online|il|lo|la|i|gli|le|un|uno|una)\b|(?:l|un)['’])|fiss(?:a|are|iamo)\s(?:(?:il|lo|la|un|uno|una)\s|(?:l|un)['’]\s?)?(?:appuntament|visit|incontr|colloqui|consulenz|sopralluog)|"
                 r"(?:(?:complet|finalizz)(?:a|are|iamo)|conclud(?:i|ere|iamo))\s(?:(?:la|il)\s|l['’]\s?)?(?:(?:tua|mia|sua)\s)?(?:prenotazion|iscrizion|richiest|domand|candidatur|adesion)|"
                 r"(?:inoltr(?:a|are|iamo)|present(?:a|are|iamo)|trasmett(?:i|ere|iamo)|spedi(?:sci|re|amo))\s(?:(?:la|il|una|un)\s|l['’]\s?)?(?:(?:tua|mia|sua)\s)?(?:domand|richiest|candidatur|pratic|istanz|segnalazion|modul|reclam)|"
                 r"chied(?:i|ere|iamo)\s(?:(?:il|un|una)\s|(?:l|un)['’]\s?)?(?:preventiv|appuntament|sopralluog|consulenz)|mi\siscrivo\b|candidati(?:\s(?:ora|adesso|subito|qui))?\Z|partecip(?:a|are|o)(?:\s(?:ora|adesso|subito|all['’]\w{1,20}|al\s\w{1,20}))?\Z|complete\s(?:the\s|your\s|my\s)?(?:booking|reservation)|jetzt\s(?:buchen|reservieren))"
                 r"(?!.{0,200}\b(?:price|range|filt(?:er|r)\w{0,6}|search|results|sort|ricerca|risultati)\b)")
_FINALE = re.compile(r"(?i)^(?:" + PARTONO_ANCHE + r"|prend(?:i|ere|iamo)\s(?:(?:il|la|quest[oa]|un|una)\s|l['’]|quest['’]|un['’])?(?:appuntament|prenotazion|post[oi]\b|turn[oi]\b|bigliett)|prenot(?!azioni\b)|conferm|invi|mand(?!at)|registr(?!i\b|o\b)|salv|iscriv|ordin(?!a\sper\b|a\sdal|at)|richied|aggiung|procedi|inseris|aggiorn|applica|book|reserv|confirm|submit|send|save|register|sign up|order|request|add|update|apply|envi|"
                     r"guard(?!(?:a|i|o|are|iamo|ate)\b)|solicit|pedir|réserv|envoy|enregistr|valid|buch|bestät|absend|send|speicher|bestell|reservier)")
_CERCA = re.compile(r"(?i)^(?:cerca|trova|vai|filtra|search|find|go|filter|suchen|finden|buscar|rechercher|chercher|pesquisar)\b")
_CAMPI = ("campo di testo", "area di testo")
_SI_SCEGLIE = ("casella", "scelta", "menu a tendina")
_NON_ANDATA = ("Errore", "NON ", "FERMATO", "PAUSA", "SENZA EFFETTO", "L'utente NON")
_AVVISA = re.compile(r"la pagina avvisa: ((?:«[^«»\n]{1,400}»(?:, )?)+)")
_MASSIMO = 900   # lettere delle righe nuove che si danno a Jack


_GIA = re.compile(r"(?i)\b(?:gi[aà]|already|bereits|schon|d[eé]j[aà]|j[aá])\b")   # «questo codice è già registrato»: non l'ha preso
_NON_UN_MODULO = re.compile(r"(?i)carrello|\bcart\b|basket|warenkorb|panier|carrito|cesta|carrinho|newsletter|iscriviti|subscribe")   # il negozio e l'iscrizione alle offerte non sono il lavoro lasciato a meta'


def _frase(testo: str, dove: int) -> str:
    """Le parole di quella frase prima di «dove»."""
    return re.split(r"[.!?;:\n«»]", testo[max(0, dove - 60):dove])[-1]


# «Spiacenti, per la data inserita non ci sono posti disponibili», «Grazie, ma per questa data siamo al completo», «Posti esauriti», «Prenotazione rifiutata»: e' un no, senza la parola «errore» e anche con
# una parola buona nella stessa frase: passavano per accettate, e a chi riprovava si rispondeva «è già fatto» (27/12/2026). «Lo staff al completo vi aspetta» e «posti quasi esauriti» non lo sono, e
# «non è disponibile» conta solo detto di un tavolo, di un posto, di una data: sotto «Messaggio inviato», «Marta non è disponibile fino a lunedì» non e' un no.
_DICE_DI_NO = re.compile(
    r"(?i)\b(?:siamo|è|e['’]|sono|risulta|tutto)\s(?:gi[àa]\s|ormai\s|tutto\s)?al\scompleto\b|(?<!quasi\s)\b(?:esaurit[oaie]|sold\sout|fully\sbooked|ausgebucht)\b|"
    r"\bnon\s(?:ci\ssono|c['’]\s?(?:è|e['’])|abbiamo|restano|sono\srimast[ie])\s(?:pi(?:ù|u['’]?)\s|altr[ie]\s)?(?:post[oi]|tavol[oi]|camer[ae]|stanz[ae]|bigliett[oi]|turn[oi]|orari|date|disponibilit[àa])\b|"
    r"\b(?:prenotazioni|iscrizioni|domande|registrazioni|candidature|vendite)\s(?:\w{1,12}\s){0,2}?(?:sono\s)?(?:gi[àa]\s|ormai\s|momentaneamente\s)?(?:chius|terminat|sospes)e\b|\b(?:verr|sar)(?:à|a['’]?)\s(?:confermat|registrat|completat)[oa]\s(?:solo|soltanto|quando|dopo|se|al\sricevimento)\b|"
    r"\bnessun[oa]?\s(?:disponibilit[àa]|(?:post[oi]|tavol[oi]|camer[ae]|stanz[ae]|bigliett[oi]|turn[oi]|orari[o]?|dat[ae])\s(?:\w{1,12}\s){0,2}?(?:liber[oaie]|disponibil[ei]))\b|"
    r"\b(?:tavol[oi]|post[oi]|camer[ae]|camp[oi]|stanz[ae]|sal[ae]|dat[ae]|orari[oi]?|turn[oi]|giorn[oi]|appuntament[oi]|prenotazion[ei])\s(?:\w{1,14}\s){0,3}?non\s(?:(?:è|e['’]|sono|risulta(?:no)?)\s)?(?:pi(?:ù|u['’]?)\s|al\smomento\s)?disponibil[ei]\b|"
    r"(?<!hai\s)(?<!ho\s)(?<!ha\s)\b(?:rifiutat|respint)[oa]\b|\bno\s(?:availability|(?:tables?|seats?|rooms?|slots?|places?)\s(?:available|left))\b|"
    r"\b(?:tables?|rooms?|seats?|slots?|dates?|times?|bookings?|reservations?|appointments?)\s(?:\w{1,14}\s){0,2}?(?:is|are)\s(?:not|no\slonger)\savailable\b|\b(?:tisch|zimmer|platz|plätze|termin|datum)\w{0,2}\s(?:\w{1,14}\s){0,2}?nicht\s(?:mehr\s)?verfügbar\b")
_SE = re.compile(r"(?i)\b(?:se|qualora|quando|finch[eé]|(?:nel|in)\scaso|if|when|unless|in\scase|falls|wenn)\b")   # «Richiesta inviata. Se la data non è disponibile ti proponiamo un'altra»: e' un'ipotesi, non un no
_INVITA = re.compile(r"(?i)registrati\s(?:per|o|oppure|qui|ora|adesso|subito|gratis|gratuitamente)\b")   # «Registrati per completare la prenotazione»: e' un invito, non «dati registrati»


def _no_detti(t: str) -> list[int]:
    """Dove quel testo dice di no davvero."""
    return [m.start() for m in _DICE_DI_NO.finditer(t) if not _SE.search(_frase(t, m.start()))]


def dice_di_no(testo) -> bool:
    """«Posti esauriti», «Siamo al completo», «Nessun tavolo libero», «Prenotazione rifiutata»: la pagina dice che non si puo'."""
    return bool(_no_detti(str(testo or "")[:4000]))


# «Prenotazione n. 5521» da sola e' una conferma. «Inserisci il codice prenotazione QX4», «Modifica prenotazione n. 104» e l'elenco con la 104 e la 110 no (27/12/2026, dai lavori gia' provati)
_COL_NUMERO = re.compile(r"(?i)\b(?:prenotazione|pratica|richiesta|iscrizione|ordine|conferma|booking|reservation|confirmation)\b[^\n]{0,14}?(?:n\.?|nr\.?|n°|numero|number|code|reference|:)?\s?:?\s?(?P<n>(?=[A-Z\d-]{0,12}\d)[A-Z\d][A-Z\d-]{1,14})\b")
_SE_NE_PARLA = re.compile(r"(?i)\b(?:inser|scriv|digit|modific|cerc|annull|cancell|disdi|disdett|vedi|apri|dettagl|gestis|cambi|enter|edit|search|cancel|view|open|manage|type)\w*[^\n]{0,40}\Z")


def _solo_un_numero(t: str, m: re.Match) -> bool:
    """La «conferma» trovata e' soltanto un codice, e intorno si capisce che e' un campo o un elenco."""
    if not re.search(r"(?i)\b(?:numero|codice|n\.|nr|n°|riferimento|number|reference|code)|\bn\b", m[0]) or re.search(r"(?i)(?:effettuat|eseguit|presentat|inoltrat|trasmess|fissat)", m[0]):
        return False
    riga = t[t.rfind("\n", 0, m.start()) + 1:m.start()]
    return bool(_SE_NE_PARLA.search(riga)) or len({x["n"].upper() for x in _COL_NUMERO.finditer(t)}) > 1


def accettato(testo) -> bool:
    """«Richiesta inviata», «saved»: si'. «Non è stata inviata», «was not sent»: no. E nemmeno «Richiesta ricevuta, ma il tavolo non è disponibile», «Grazie per la richiesta. Purtroppo siamo al completo» (un no
    li' accanto) o l'invito «Registrati per completare la prenotazione»."""
    t = str(testo or "")[:4000]
    buone = [m for m, p in ((m, _frase(t, m.start())) for m in _ACCETTATO.finditer(t)) if not _NEGA.search(p) and not _GIA.search(p) and not (not p.strip() and _INVITA.match(t, m.start())) and not _solo_un_numero(t, m)]
    if not buone:
        return False
    no = _no_detti(t)
    return any(not any(m.start() - 80 <= dove <= m.end() + 200 for dove in no) for m in buone)


def si_lamenta(testo) -> bool:
    t = str(testo or "")[:4000]
    return bool(_SI_LAMENTA.search(t) or _CHIEDE_PRIMA.match(t) or C_E_GIA.search(t)) or any(_NEGA.search(p) or _GIA.search(p) for p in (_frase(t, m.start()) for m in _ACCETTATO.finditer(t)))


def finale(nome) -> bool:
    """Il pulsante che manda via il lavoro: «Invia la richiesta», «Salva», «Registra lettura»."""
    n = pc_pagina.nome_pulito(elenco_visto._senza_tipo(str(nome or "")))   # «pulsante: Salva il giorno», come glielo scrive l'app: senza, dopo averlo premuto risultava ancora da salvare (26/12/2026)
    return bool(_FINALE.search(n)) and not _CERCA.match(n) and not elenco_visto.si_spunta(nome)


_SI_PREME = ("pulsante", "link", "voce di menu", "scheda")
_BUTTA = re.compile(r"(?i)^(?:elimin|cancell|rimuov|togli|annull|esci\b|chiud|svuot|scart|pag(?:a|amento)\b|acquist|compra|delet|remov|cancel|discard|clos|exit|clear|empty|pay|buy|purchase|lösch|entfern|abbrech|supprim|annul|elimin|borr|exclu)")


def sul_pulsante(stato: dict, nome: str, a: dict) -> tuple[str, dict] | str | None:
    """«Scrivi «» in «Prenota»» voleva dire premerlo, e il PC lo premeva senza i controlli di chi preme: prenotato un altro giorno (26/12/2026). Senza testo diventa il clic che e', e passa da tutti i controlli.
    Con un testo, su quello che manda via il lavoro o butta qualcosa, non si preme niente: l'AI ha sbagliato numero, e qui ci sono i campi. None = va avanti com'e'."""
    if nome not in elenco_visto._CLICCA.values() or not isinstance(a, dict) or a.get("file") or a.get("al_posto_di"):
        return None
    elenco = elenco_visto._elenco(stato, nome, a)
    numero, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, True)
    if tipo not in _SI_PREME:
        return None
    clic, testo = next(k for k, v in elenco_visto._CLICCA.items() if v == nome), str(a.get("testo") or "").strip()
    if not testo and not a.get("sostituisci"):
        return clic, {**{k: v for k, v in a.items() if k in ("mano", "pc", "spiegazione", "mi_aspetto", "serie")}, "numero": numero, "nome": suo}
    if tipo != "link" and not finale(suo) and not _BUTTA.match(suo):
        return None   # «Cerca», «Scrivi un commento»: a volte il campo compare dopo il clic
    campi = [f"{n}. «{v[1][:40]}»" for n, v in elenco.items() if v[0] in elenco_visto.SI_SCRIVE and v[1]][:10]
    return (f"NON SCRITTO: «{suo[:60]}» (numero {numero}) e' un {tipo}, non un campo: non ho scritto e non ho premuto niente." + (f" Dove si scrive: {', '.join(campi)}." if campi else "")
            + f" Per premerlo: {clic}, numero {numero}.")


def righe(testo) -> list[str]:
    """Le righe di una pagina letta con pc_browser_leggi, senza la prima (di che pagina si tratta)."""
    return [r for r in (" ".join(x.split()) for x in str(testo or "").split("\n")[1:]) if r]


def _pieni(elenco: dict) -> dict:
    return {v[1]: v[2] for v in elenco.values() if v[0] in _CAMPI and v[1] and v[2]}


def _ancora_li(bottone: str, prima: dict, dopo: dict) -> int:
    """Quanti campi di testo pieni ci sono ancora, con lo stesso pulsante sotto. 0 = il modulo se n'e' andato, o si e' svuotato."""
    voluto = pc_pagina.corto(bottone)
    if not any(v[0] in ("pulsante", "link") and pc_pagina.corto(v[1]) == voluto for v in dopo.values()):
        return 0
    p, d = _pieni(prima), _pieni(dopo)
    return sum(1 for n, v in p.items() if d.get(n) == v)


def della_pagina(bottone: str, esito: str, prima: list[str], dopo: list[str], elenco_prima: dict, elenco_dopo: dict, gia_dette: list[str] | tuple = ()) -> tuple[str, list[str]]:
    """("no" | "forse" | "", le parole della pagina). "" = niente da dire: e' andata, o non e' un modulo. gia_dette: di che cosa si lamentava l'altra volta."""
    avvisi, c_era = [a for m in _AVVISA.finditer(esito) for a in re.findall(r"«([^«»\n]{1,400})»", m[1])], set(prima)
    nuove = [r for r in dopo if r not in c_era and len(r) > 2]
    restano = _ancora_li(bottone, elenco_prima, elenco_dopo)
    dette = [*(a for a in avvisi if not any(a[:40] in r for r in nuove)), *nuove]
    presa = any(accettato(r) for r in dette)   # con una conferma accanto, «20:30 | Esaurita» e' l'elenco degli orari e non la risposta
    lamenti = [r for r in dette if si_lamenta(r) or not presa and dice_di_no(r) or restano and come_la_vuole.correzioni([r], elenco_dopo)[0]]   # «La targa va scritta tutta attaccata», e li' ci sono gli spazi: e' un no anche senza la parola «errore» (26/12/2026)
    if presa and not (restano and lamenti):
        return "", []
    ancora = [r for r in gia_dette if r in dopo and r not in dette]   # e' ancora scritto li': «il codice deve avere 8 cifre» non era piu' una riga nuova, e Jack non lo rileggeva (25/12/2026)
    if lamenti and (restano or not nuove or len(lamenti) * 2 >= len(nuove)):
        return "no", dette + ancora
    if restano and (vecchi := [r for r in dopo if len(r) < 200 and any(_NEGA.search(_frase(r, m.start())) for m in _ACCETTATO.finditer(r))]):
        return "no", vecchi + [r for r in ancora if r not in vecchi]   # premuto un'altra volta senza correggere: la pagina dice ancora la stessa cosa
    if restano and any(si_lamenta(r) or come_la_vuole.correzioni([r], elenco_dopo)[0] for r in ancora):   # «Manca il numero civico.» era gia' scritto li', e «la domanda non è partita» non c'e' da nessuna parte: diceva «non si vede una conferma», tre volte di fila (26/12/2026)
        return "no", dette + ancora
    return ("forse", dette) if restano >= 2 else ("", [])


def _taglia(dette: list[str]) -> str:
    fuori, quanto = [], 0
    for r in dict.fromkeys(dette):
        if quanto > _MASSIMO:
            break
        fuori.append(f"· {r[:300]}")
        quanto += len(r[:300])
    return "\n".join(fuori)


def racconta(come: str, bottone: str, dette: list[str], esito: str, elenco: dict | None = None, mano=1) -> str:
    """Quello che ha risposto la pagina, davanti a tutto il resto. Dove si capisce come lo vuole, il valore giusto e' gia' nella chiamata."""
    if come == "no":
        da_fare, conti = come_la_vuole.correzioni(dette, elenco or {})
        if da_fare:
            passi = [{"fai": "scrivi", **d, "sostituisci": True} for d in da_fare] + [{"fai": "clicca", "nome": bottone[:60]}]
            come_si_fa = ("Scritti come li vuole la pagina, contati dall'app: " + ", ".join(f"«{d['testo']}» in «{d['nome'][:50]}»" for d in da_fare) + (". Da correggere a mano: " + "; ".join(conti) if conti else "")
                          + ". Gli altri dati lasciali come li ha detti l'utente. La chiamata pronta: pc_passi " + json.dumps({"dove": "browser", "mano": mano, "passi": passi}, ensure_ascii=False) + ".")
        else:
            come_si_fa = ("Correggi solo i campi di cui parla (tutti insieme: pc_passi con dove = browser, uno «scrivi» per campo, con "
                          f"«sostituisci») e premi di nuovo «{bottone[:60]}»" + (f" ({'; '.join(conti)})" if conti else "") + ". Gli altri lasciali come li ha detti l'utente.")
        return f"NON ACCETTATO: hai premuto «{bottone[:60]}», ma la pagina non l'ha preso. Dice:\n{_taglia(dette)}\n{come_si_fa} Finche' non c'e' una conferma non e' fatto: non dirlo.\n{esito}"
    return (f"PREMUTO «{bottone[:60]}», MA NON SI VEDE UNA CONFERMA: il modulo e' ancora li', coi campi pieni." + (f" Nella pagina adesso c'e' scritto:\n{_taglia(dette)}" if dette else " Nella pagina non e' cambiato niente.")
            + f"\nGuarda che cosa manca (pc_browser_leggi) prima di dire che e' fatto; se non c'e' una conferma, dillo.\n{esito}")


# ---- nei programmi del computer

def _uguali(prima: dict, dopo: dict) -> bool:
    """Righe, campi e caselle sono rimasti com'erano (il cursore non conta)."""
    cose = lambda e: [(v[0], v[1], v[2]) for v in e.values() if v[0] != "pulsante"]  # noqa: E731
    return bool(prima) and cose(prima) == cose(dopo)


def _risposte(esito: str) -> list[str]:
    nota = " ".join(re.findall(r"\(CONTROLLO: ([^\n]{0,900}?)\.\)", esito))
    return re.findall(r"«([^«»\n]{3,400})»", nota.partition("il programma ha risposto ")[2].partition(". Aveva solo «")[0])


def del_programma(stato: dict, nome: str, a: dict, esito: str) -> str:
    """Quello che ha risposto un programma a «Registra»: se non l'ha preso lo si dice subito, con le sue parole. Ritorna l'esito, con la nota in cima quando serve."""
    bottone = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    if nome != "pc_clicca_elemento" or esito.startswith(_NON_ANDATA) or not finale(bottone) or not (dette := _risposte(esito)) or any(accettato(d) for d in dette):
        return esito
    chi, prima = stato.get("elenco_prima") or (None, {})
    dopo = (stato.get("elenchi_pc") or {}).get(chi) or {}
    if not (any(si_lamenta(d) for d in dette) or _uguali(prima, dopo)):
        return esito
    parole = " ".join(dette)[:300]
    stato["rifiutato"] = (bottone, parole[:160])
    vuoti = [v[1] for v in dopo.values() if v[0] in elenco_visto.SI_SCRIVE and v[1] and not v[2]]
    parlati = [c for c in vuoti if (pp := re.findall(r"\w{3,}", pc_pagina.piano(c))) and all(re.search(rf"\b{p[:max(3, len(p) - 1)]}", pc_pagina.piano(parole)) for p in pp)] or (vuoti if len(vuoti) == 1 else [])
    if parlati and (come := elenco_visto.si_riempie(stato, nome, a, parlati)):
        parole_sue = f" E' ancora vuoto «{'», «'.join(parlati[:3])}», e si riempie li', non cliccando altrove: {come}."
    else:
        parole_sue = ""
    return (f"NON ACCETTATO: hai premuto «{bottone[:60]}», ma il programma ha risposto «{parole}», e nella finestra non e' stato registrato niente.{parole_sue} Correggi quello che chiede e premi di nuovo «{bottone[:60]}»: finche' non "
            f"lo accetta non e' salvato, e non dirlo.\n{esito}")


# ---- un modulo riempito e mai salvato

NON_VIA = "NON HO CAMBIATO PAGINA: prima salva."


_VUOLE_ISCRIVERE = re.compile(r"(?i)\b(?:iscriv|iscrizion|segna(?:mi|ci)\b|segna(?:lo|la|li)\s{1,3}(?:al|alla|all['’]|per)\s?(?:il\s|la\s|l['’])?(?:cors|gar|lezion|gita|gite|visit|camminat|escursion|torne|iscri|laborator|event|incontr)|sign (?:me|us|him|her|them|my \w+) up|enrol|register (?:me|us|him|her|them|my)\b|subscribe|anmeld|inscri|ap[uú]nta(?:me|nos))")


def di_contorno(stato: dict, nome: str) -> bool:
    """«Aggiungi al carrello» e «Iscriviti» alle offerte non sono il lavoro lasciato a meta'. Per chi ha detto «iscrivimi alla gara» invece «Iscriviti» e' proprio il suo pulsante (26/12/2026)."""
    from . import estranei   # solo qui: chi usa questo dal computer dell'utente non ne ha bisogno
    sue = {m[0].lower() for m in _NON_UN_MODULO.finditer(nome)}
    if not sue:
        return False
    chiesto = str(estranei.intera(stato) or "")[:6000]
    return bool(sue - {"iscriviti", "subscribe", "newsletter"}) or "newsletter" in sue and "newsletter" not in chiesto.lower() or not _VUOLE_ISCRIVERE.search(chiesto)


def _bottone_finale(stato: dict, elenco: dict) -> str:
    return next((v[1] for v in elenco.values() if v[0] == "pulsante" and finale(v[1]) and not di_contorno(stato, v[1])), "")


def _e_un_filtro(nome: str) -> bool:
    from . import dato_rimasto, parole_pc   # solo qui: il primo passa da fine_lavoro, che usa questo
    return parole_pc.di_ricerca(nome) or bool(dato_rimasto._DI_SERVIZIO.search(nome) or dato_rimasto._DELLA_PAGINA.search(nome))


def segna_modulo(stato: dict, nome: str, a: dict, esito: str) -> None:
    """Dopo ogni gesto nel browser di Jack: che cosa ha messo in un modulo, finche' non lo manda."""
    if not nome.startswith("pc_browser_") or esito.startswith(_NON_ANDATA):
        return
    tutti, mano, intatte = stato.setdefault("moduli_a_meta", {}), str(a.get("mano") or 1), stato.setdefault("pagine_intatte", {})
    dove, qui = stato.setdefault("pagina_di", {}), re.search(r"Browser di Jack, mano \d+: «[^»\n]{0,300}» \((https?://[^\s)]{1,400})\)", esito[:3000])
    if nome in ("pc_browser_apri", "pc_browser_chiudi") or "adesso sei su «" in esito[:1200]:
        scritti, era = (stato.get("scritto_nei_campi") or {}).pop(mano, None), dove.get(mano, "")
        if scritti and era and not (nome == "pc_browser_clicca" and finale(a.get("nome"))) and mano in tutti | {m: 1 for m in stato.get("lascia_a_meta") or ()} and (not qui or qui[1] != era):   # se ne va senza averlo mandato: se torna, lo rimette modulo_a_posto.rimetti
            stato.setdefault("lasciati", {})[(mano, era)] = dict(scritti)
        elif nome == "pc_browser_clicca" and finale(a.get("nome")):
            (stato.get("lasciati") or {}).pop((mano, era), None)
        (stato.get("lascia_a_meta") or set()).discard(mano)
        dove[mano] = qui[1] if qui else ""
        tutti.pop(mano, None)
        intatte[mano] = True
        return
    if qui:
        dove[mano] = qui[1]
    elenco = elenco_visto._elenco(stato, nome, a)
    if nome in ("pc_browser_clicca", "pc_browser_scrivi", "pc_browser_tasti"):
        intatte[mano] = False
    _n, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, nome == "pc_browser_scrivi")
    if nome == "pc_browser_scrivi" and suo and a.get("testo"):
        stato.setdefault("scritto_nei_campi", {}).setdefault(mano, {})[suo] = str(a["testo"])[:20_000]   # nell'elenco i testi lunghi sono tagliati
    if nome == "pc_browser_clicca" and finale(a.get("nome")) or a.get("invio") and "non e' cambiato niente" not in esito[:1500]:   # un Invio che non ha fatto niente non l'ha mandato
        tutti.pop(mano, None)
    elif (nome == "pc_browser_scrivi" and tipo in (*_CAMPI, "menu a tendina") or nome == "pc_browser_clicca" and tipo in _SI_SCEGLIE) and suo and not _e_un_filtro(suo) and (bottone := _bottone_finale(stato, elenco)):
        messo = str(a.get("testo") or "")[:60] or ("la scelta" if tipo == "scelta" else "la spunta")
        tutti.setdefault(mano, {"bottone": bottone, "messi": {}})["messi"][suo] = messo


def lascia_il_modulo(stato: dict, nome: str, a: dict) -> str:
    """Sta per aprire un'altra pagina con un modulo riempito e non salvato davanti (25/12/2026: la data nuova dei fiori scelta e persa, e detto fatto). "" = puo' andare. Una volta sola."""
    mano = str(a.get("mano") or 1)
    modulo = (stato.get("moduli_a_meta") or {}).get(mano)
    if not modulo or nome not in ("pc_browser_apri", "pc_browser_clicca"):
        return ""
    if nome == "pc_browser_clicca":
        elenco = elenco_visto._elenco(stato, nome, a)
        tipo, detto = elenco_visto._di_chi(elenco, a, False)[1], pc_pagina.corto(elenco_visto._senza_tipo(a.get("nome")))
        if tipo not in ("link", "") or finale(a.get("nome")) or not detto:
            return ""
        if not tipo and any(v[0] != "link" and detto in pc_pagina.corto(v[1]) for v in elenco.values()):   # «area di testo: Note», che li' si chiama «Note (facoltative)»: non porta via da nessuna parte
            return ""
    stato["moduli_a_meta"].pop(mano, None)   # la seconda volta va: l'ha voluto lui
    stato.setdefault("lascia_a_meta", set()).add(mano)
    messi = ", ".join(f"«{v}» in «{n[:50]}»" for n, v in list(modulo["messi"].items())[-6:] if n)
    return (f"{NON_VIA} In questa pagina hai messo {messi or 'dei dati'}, e «{modulo['bottone'][:60]}» non l'hai premuto: andando via si perde tutto. Premi prima «{modulo['bottone'][:60]}»; se invece quello che hai "
            "messo non serve piu', o prima devi guardare un'altra pagina, rifai questa stessa chiamata: questa volta parte, e quando torni qui i campi li riempio di nuovo io.")


# ---- «Salva», e non e' cambiato niente

_SALVA = re.compile(r"(?i)^(?:salva|aggiorna|applica|conferma (?:le )?modific|registra (?:le )?modific|save|update|apply|speicher|[aä]nderungen? (?:speicher|übernehm)|aktualisier|enregistr|mettre [aà] jour|modifier|guard(?!(?:a|i|o|are|iamo|ate)\b)|actualiz|gravar|atualiz)")
SENZA_CAMBIARE = "NON PREMUTO:"


def salva_senza_cambiare(stato: dict, nome: str, a: dict) -> str:
    """«Salva il biglietto» premuto in una pagina appena aperta, col testo vecchio ancora dentro (25/12/2026: salvato com'era, e detto cambiato). "" = si preme. Una volta sola."""
    mano, bottone = str(a.get("mano") or 1), pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    if nome != "pc_browser_clicca" or not (stato.get("pagine_intatte") or {}).get(mano) or not _SALVA.match(bottone):
        return ""
    elenco = elenco_visto._elenco(stato, nome, a)
    campi = [(n, v) for n, v in elenco.items() if v[0] in (*_CAMPI, "menu a tendina") and v[1] and not _e_un_filtro(v[1])]
    if not campi or not any(v[0] == "pulsante" and pc_pagina.corto(v[1]) == pc_pagina.corto(bottone) for v in elenco.values()):
        return ""
    stato["pagine_intatte"][mano] = False
    dentro = "; ".join(f"«{v[1][:50]}» " + (f"contiene ancora «{v[2][:60]}»" if v[2] else "e' vuoto") for _n, v in campi[:6])
    return (f"{SENZA_CAMBIARE} da quando questa pagina si e' aperta non ci hai cambiato niente, e «{bottone[:60]}» la salverebbe com'era. {dentro}. Prima scrivi quello che ha chiesto l'utente (pc_browser_scrivi con numero, nome, testo e "
            f"«sostituisci»: true), poi premi «{bottone[:60]}». Se qui non c'e' davvero niente da cambiare, rifai questa stessa chiamata: questa volta parte.")


# ---- che cosa parte, e il «si'» dell'utente

def da_mandare(stato: dict, elenco: dict, mano) -> dict:
    """{campo: valore} di quello che c'e' nel modulo, come lo vede chi lo manda: i campi pieni, le voci scelte, le caselle con la spunta."""
    scritti, fuori = (stato.get("scritto_nei_campi") or {}).get(str(mano or 1)) or {}, {}
    for tipo, nome, dentro in elenco.values():
        if not nome or _e_un_filtro(nome):
            continue
        if tipo in _CAMPI and dentro:
            intero = scritti.get(nome) or ""
            fuori[nome] = intero if " ".join(intero.split())[:50] == " ".join(dentro.split())[:50] else dentro
        elif tipo == "menu a tendina" and dentro and not re.match(r"(?i)\A(?:\s*+--|\W*+(?:scegli|selezion|select|choose|w[aä]hl|bitte|choisi|s[eé]lect|elig|elij|escolh))", dentro):
            fuori[nome] = dentro
        elif tipo in ("casella", "scelta") and dentro in ("spuntata", "scelta"):
            fuori[nome] = "✓"
    return fuori


def in_chiaro(modulo: dict) -> str:
    """Il modulo da far vedere all'utente prima che parta, una riga per dato. "" = un campo solo: si mostra quello che c'e' scritto, come sempre. Una casella sola, o una riga sola del riepilogo, si fa vedere."""
    if len(modulo) < 2 and "✓" not in modulo.values() and "" not in modulo.values():
        return ""
    return "\n".join(f"✓ {n}" if v == "✓" else f"{n}: {v}" if v else n for n, v in list(modulo.items())[:40])


def _nudo(v: str) -> str:
    """Lo stesso dato scritto in un altro modo e' lo stesso dato: 333 5550118, 3335550118 e +39 333 5550118, 55120 e 00055120, 9/1/2027 e 2027-01-09."""
    v = re.sub(r"^(?:\+|00)39[\s.-]?(?=[03][\d\s.-]{7,14}$)", "", " ".join(str(v or "").split()))
    if re.search(r"\d", v) and len(v) < 40 and (iso := date_campo.nel_campo("date", v)[0]) and re.search(r"\d{4}|[^\W\d_]{3}", v):
        return iso
    cifre = re.sub(r"\D", "", v)
    return cifre.lstrip("0") if len(cifre) >= 3 and not re.search(r"[^\W\d_]", v) else re.sub(r"[\W_]+", "", pc_pagina.piano(v))


def gia_confermato(stato: dict, mano, sito: str, bottone: str, modulo: dict, chiesto) -> bool:
    """L'utente ha gia' detto si' a questo modulo, la pagina non l'ha preso, e da allora e' cambiato solo come sono scritti i dati, o si e' riempito un campo con parole sue."""
    prima = (stato.get("moduli_confermati") or {}).get(str(mano or 1))
    if not prima or not modulo or prima[:2] != (sito, pc_pagina.corto(bottone)):
        return False
    detto = re.sub(r"[\W_]+", "", pc_pagina.piano(chiesto if isinstance(chiesto, str) else ""))
    return all(_nudo(prima[2][n]) == _nudo(v) if n in prima[2] else v != "✓" and len(_nudo(v)) >= 3 and _nudo(v) in detto for n, v in modulo.items())


def in_fila(stato: dict, mano, bottone: str, modulo: dict) -> dict | None:
    """Tante righe da mandare una dopo l'altra (pc_ognuno): l'utente le vede tutte insieme, e il «si'» vale per quelle, com'erano scritte. None = questo modulo non e' una di quelle righe, e si chiede come sempre."""
    fila = stato.get("fila_da_mandare")
    if not fila or not modulo or fila["mano"] != str(mano or 1) or fila["bottone"] != pc_pagina.corto(bottone):
        return None
    campi = {n for r in fila["righe"] for n in r}
    if not any(all(_nudo(modulo.get(n, "")) == _nudo(r.get(n, "")) for n in campi) for r in fila["righe"]):
        return None
    altro = {n: v for n, v in modulo.items() if n not in campi}   # quello che nel modulo c'e' gia', uguale per tutte: si fa vedere, e se poi cambia si richiede
    if fila["si"] is not None and fila["altro"] != altro:
        return None
    return {**fila, "altro": altro}


def tutta_la_fila(fila: dict) -> str:
    """Una riga per ognuna, com'e' scritta nel modulo."""
    una = lambda r: " · ".join(f"✓ {n}" if v == "✓" else f"{n}: {' '.join(str(v).split())[:120]}" for n, v in {**r, **fila["altro"]}.items() if v)  # noqa: E731
    return "\n".join(f"{i}. {una(r)}" for i, r in enumerate(fila["righe"], 1))


def si_alla_fila(stato: dict, fila: dict) -> None:
    stato["fila_da_mandare"].update(si=True, altro=fila["altro"])


_PAGINA_NUOVA = re.compile(r"adesso sei su «")
_CAMPO_VUOTO = re.compile(r"(?m)^\s{0,3}\d{1,4}\. (?:campo di testo|area di testo|menu a tendina): (?![^\n]{0,300}\(contiene «)[^\n]{1,300}$")


def solo_aperta(tipo: str, esito: str) -> bool:
    """Premuto un link, e adesso c'e' un'altra pagina con un modulo ancora vuoto: si e' solo aperta, non e' stato mandato niente (AI vera, 27/12/2026)."""
    e = str(esito or "")[:40_000]
    return tipo == "link" and bool(_PAGINA_NUOVA.search(e[:2000])) and len(_CAMPO_VUOTO.findall(e)) >= 2


def segna_conferma(stato: dict, mano, sito: str, bottone: str, modulo: dict | None) -> None:
    """Dopo il «si'» dell'utente; None = e' partito, e il prossimo si chiede da capo."""
    tutti = stato.setdefault("moduli_confermati", {})
    if modulo:
        tutti[str(mano or 1)] = (sito, pc_pagina.corto(bottone), dict(modulo))
    else:
        tutti.pop(str(mano or 1), None)
