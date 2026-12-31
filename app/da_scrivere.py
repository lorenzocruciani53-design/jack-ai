"""«Post per l'apertura della gelateria, domenica dalle 16…»: e' un testo da scrivere, anche se non dice «scrivi».

In 27 richieste su 50 Jack non ne era sicuro (30/12/2026): senza il modulo dei testi riassumeva i dati invece di scriverli, e i controlli sulle cose
inventate non partivano. Qui si guarda la richiesta intera: il nome del testo in testa coi suoi dati, «devo mandare…», «rispondi senza litigare», «cosi' la consegno»."""
from __future__ import annotations

import re

_TESTO = (r"(?:(?:un[ao']? ?|due |tre |quattro |cinque |qualche |dei |delle |mi serv\w+ (?:un[ao']? ?|il |la )?|vorrei (?:un[ao']? ?)?|voglio (?:un[ao']? ?)?|ci vuole (?:un[ao']? ?)?|bozza (?:di |per )?)?"
          r"(?:bell\w+ |brev\w+ |piccol\w+ |cort\w+ |semplic\w+ |simpatic\w+ )?"
          r"(?:letter[ae]|letterina|e-?mail|mail|pec|raccomandata|messaggi?\w*|annun?c\w{1,3}|sms|whatsapp|(?:bigliettin[oi]|biglietto|biglietti(?= (?:d'|di |per )?(?:auguri|invito|natale|ringraziament\w+|compleann\w|scuse|nozze|gli (?:ospit|invitat)\w|i (?:client|bambin|bombonier)\w+|le bombonier\w)| da (?:mettere|attaccare|lasciare|scrivere|dare)))(?! (?:aere\w|del|per (?:il |lo |la |l'|gli |le |i )?(?:tren\w|concert\w|vol\w|muse\w|mostr\w|partit\w|zoo|stadio|cinema|teatro|acquario|traghett\w|metro|parco|circo|opera|spettacol\w)|treno|autobus|bus|metro|cinema|teatro|zoo|museo|mostra|partita|stadio|concerto|acquario|traghetto|da visita))|dedica|post|storia (?:per|di)|didascali\w+|caption|annuncio|recensione|discorso|discorsetto|brindisi|slogan|"
          r"descrizione|presentazione|bio|avviso|cartello|circolare|comunicat\w|comunicazione|invit[oi]|partecipazion\w (?:di |al |per )?\w*|giustificazion\w|reclamo|disdetta|recesso|dimissioni|candidatura|autocandidatura|scusa|scuse|ringraziament\w+|"
          r"verbale|convocazione|delega|autodichiarazione|autocertificazione|preventivo|proposta|offerta|richiesta|sollecito|diffida|filastrocca|favola|fiaba|poesia|racconto|ricevuta|regolamento|menu|risposta|auguri|condoglianze|necrologio|epigrafe|appello|versi|strofa|etichett\w|didascalia|insegna|promo|promozione|segnalazione|permesso|saluto|messaggino|messaggione|testo|locandina|volantino))\b")
_INIZIO = r"^\W*(?:(?:ciao|ehi|jack|scusa|senti|ok|allora|per favore|perfavore|x favore|buongiorno|salve|aiuto|help|dunque|grazie)[ ,!.]+){0,3}"
_RE_TESTA = re.compile(_INIZIO + _TESTO)
_RE_TESTA_DOPO = re.compile(r"(?:un[ao']? ?|due |mi serv\w+ (?:un[ao']? ?)?|vorrei un[ao']? ?)" + _TESTO)
# Un testo che c'e' gia', o di cui si vuole sapere qualcosa.
_RE_GIA = re.compile(r"\b(?:dice|dell[ao] (?:banca|posta|poste)|dell'(?:inps|agenzia)|da(?:l|lla|ll')? (?:banca|posta|poste|inps|agenzia|comune|un numero)\w*|che (?:mi|ci|ho|hai|abbiamo)|ricevut[oaie]|arrivat[oaie]|mi (?:e' |e |ha |hanno )(?:arriv|mandat|scritt|chiest|dett|inviat)\w*|(?:ho|abbiamo|hanno|ha) (?:gia )?(?:mandat|inviat|spedit|consegnat|lett|firmat|trovat|vist|pagat|accettat)\w*|scadut[oaie]|perso|persa|non (?:si apre|funziona|parte|parton\w|arriva|va|capisco|ricordo|trovo)|"
                     r"(?:e' |e )?(?:obbligatori|valid|fals|gratis|legal|normal)\w*|entro quando|quanto (?:cost|temp|dur|vale)\w*|conviene|da (?:leggere|cucinare|controllare)|truff\w+|per (?:me )?capire|come (?:si |funzion)\w*)\b")
_RE_CHIEDE_ALTRO = re.compile(r"\b(?:che (?:faccio|devo|dite|dici|succede|rischi\w*|significa|vuol|vuole)|cosa (?:faccio|devo|rischi\w*|succede|significa|vuol|vuole|ne pensi|dite|dici|ci (?:metto|scrivo|va|vuole)|va|scrivo)|quanto|quanti|quante|quando|quale|quali|perche|posso|possono|puo|devo|bisogna|serve|si puo|e' vero|e vero|vero|giusto|"
                              r"mi conviene|conviene|dove|chi|ricord\w+|secondo te|e' una truffa|consigli\w*|rischi\w*|hai|sai|sapete|esiste|esistono|come (?:si|faccio|funziona|mai|posso|disdi\w+))\b")
_FAMMI = (r"(?:scriv(?:i|imi|ere|ermi|ila|ilo|imela|imelo|ici|iamo|igli|ile|i a|a)|(?:me |ce )?(?:la|lo|le|li) (?:scrivi|prepari|butti giu|sistemi|metti giu|fai)|butta(?:mi|melo|mela)? giu|buttar\w+ giu|preparar\w+|scriver\w+|farmi|prepara(?:mi|mela|melo|ci)?|preparare|fammi|fammela|fammelo|fai|mi fai|mi scrivi|mi prepari|mi butti giu|mi fate|"
          r"aiutami (?:a scriver\w+|con)|mi aiuti (?:a scriver\w+|con)|crea(?:mi)?|inventa(?:mi)?|componi|redigi|stendi|formula|dammi|mi serv\w+|ci serv\w+|vorrei|voglio|ho bisogno di|mi ci vuole|devo (?:scrivere|preparare|fare|mandare|consegnare|inviare|presentare))")
_RE_FAMMI_TESTO = re.compile(rf"\b{_FAMMI} (?:(?!per\b)\w+ ){{0,3}}?(?:il |la |l' ?|lo |i |le )?{_TESTO}")
_RE_ME_LA = re.compile(r"\b(?:me|ce) (?:la|lo|le|li|ne) (?:(?:puoi |potresti )?(?:scriv\w+|prepar\w+|sistem\w+|butt\w+|rifai|fai (?:piu|meglio|bene|per bene|elegante|carina))|metti (?:giu|bene|per bene))\b|\bscriv(?:imela|imelo|ila|ilo)\b(?! (?:in|nel|sul|su) (?:memoria|agenda|calendario))|"
                       r"\bcosi (?:la|lo|le|li) (?:consegn|mand|append|attacc|stamp|pubblic|firm|legg|metto)\w*|\b(?:continua|finisci|completa) tu\b|\bcon (?:tatto|garbo|parole (?:gentili|semplici))\b|\b(?:una riga|due righe|poche righe|tre righe)(?: e basta)?$|\bda (?:lasciar\w+ (?:a|al|alla|con|sul|sulla|sotto|nel|nella)|dare (?:a|ai|al|alla|agli|alle|all')|attaccare|appendere|mandare a|leggere (?:al|alla|in|davanti)|pubblicare|mettere (?:su|in|sul|sulla|nel|nella) \w+)|^firm(?:o|ato|a) |\bfirm(?:o|a|ato|ata) (?:io|solo|come)\b")
# «Devo dire a mia madre che non torno a cena, scrivi tu»: spiegava anche perche' il messaggio funziona (31/12/2026).
_RE_DEVE_DIRE = re.compile(r"\b(?:devo|dovrei|voglio|vorrei) (?:dire|far sapere|spiegare|comunicare) (?:a|al|alla|allo|all'|ai|agli|alle) ?\w[^?]{8,}\b(?:scrivi|fai|pensaci|scrivilo|fallo) tu\b")
_A_MOLTI = r"(?:(?:i |gli |le |tutti (?:i |gli )?|tutte (?:le )?)(?:genitor|client|condomin|inquilin|soci\b|iscritt|dipendent|collegh|colleg|alliev|student|atlet|fornitor|vicin|partecipant|invitat|ragazz|mamme|famigli|residenti|volontar)\w*)"
_RE_AVVISA = re.compile(_INIZIO + rf"(?:.{{0,60}}[,.] ?)?(?:avvis(?:a|are)|devo avvisare|dobbiamo avvisare|di' a|scrivi a|comunic(?:a|are) a|convoc(?:a|are)|invit(?:a|are)|ringrazi(?:a|are)) {_A_MOLTI}")
_RE_RISPONDI = re.compile(r"\b(?:rispond(?:i|igli|ile|iamo|ere|ergli|erle)|mi aiuti a rispondere|voglio rispondere|devo rispondere|risposta) (?!(?:solo|soltanto|si\b|no\b|in|con (?:una|un numero|si)|alla (?:mia )?domanda|alle (?:mie )?domande|brevemente|a questa domanda|velocemente|subito|sinceramente|per favore)\b)")
_RE_CITA = re.compile(r"[«\"“]|: ?\w|\b(?:recension\w+|stell[ae]|client\w|mi (?:ha|hanno) scritto|ci (?:ha|hanno) scritto|messaggio|mail|gli|le dico|dicendo|spiegando|ringraziando|senza (?:litigare|offend\w+|promett\w+|ammettere|essere))\b")
_RE_DEVO = re.compile(_INIZIO + r"(?:.{0,40}[,.] ?)?(?:devo|dobbiamo|dovrei|vorrei|voglio|mi tocca|mi serve|ho da) (?:scriver\w*|mandar\w*|inviar\w*|risponder\w*|consegnar\w*|presentar\w*|fare (?:un[ao']? ?)?(?:reclamo|disdetta|discorso|annuncio|post|sollecito|lettera|mail|segnalazione)|disdir\w+|sollecitar\w+|chieder\w* (?:per iscritto|scusa))\b")
# Un file, un'immagine, una traduzione, un riassunto, un programma, una cosa da fare davvero: non e' questo.
_RE_ALTRO_LAVORO = re.compile(r"\b(?:tradu\w+|traduzion\w+|riassum\w+|riassunt\w+|in (?:inglese|francese|spagnolo|tedesco|portoghese|arabo|cinese|rumeno)|immagin\w+|disegn\w+|logo|excel|powerpoint|slide|codice (?:python|html|javascript)|python|html|script|programma in|funzione|sito web|"
                              r"ricordami|promemoria|cerca(?:mi)? (?!(?:un[ao']? )?(?:casa|lavoro|apprendist\w|commess\w|babysitter|coinquilin\w|badante|stanza))|trovami|calcola|ricett\w+|cucin(?:o|are|iamo) |quiz|esercizi\w*|tema (?:di|su|sul)|saggio|articolo di legge|correggi\w*|password)\b")
# «La lettera di dimissioni va scritta a mano?», «mi conviene rispondere alla recensione?», «sono in ansia perche' devo mandare quella mail»: ne parla e basta.
_RE_NE_PARLA = re.compile(r"\b(?:mi conviene|ho (?:paura|ansia|il terrore)|in ansia|ansia|rimando da|non so se|non ho voglia|che palle|stress\w*|perche devo|mi (?:spaventa|agita|pesa))\b|\b(?:va|vanno|vale|valgono|ha|hanno|si (?:deve|devono|puo|possono|fa|manda|scrive|paga)|deve|devono|e'|bast\w+|scad\w+)\b[^?.]*\?")
# «Mail al comune mandata ieri, non rispondono», «sms dal corriere: paga 2 euro», «annuncio trovato online, mi chiedono…»: il testo c'e' gia'.
_RE_NON_E_DA_FARE = re.compile(r"\bcome faccio\b|\bbonario\b|^\S+(?: \S+){0,5} (?:mandat|inviat|spedit|ricevut|arrivat|trovat|vist|lett|scadut)[aoei]\b|\bnon (?:rispondon\w|arrivan\w|risponde|arriva|parton\w|mi (?:rispondon\w|fa))\b|\bmi (?:chiedon\w|chiede|dicon\w)\b|"
                               r"^\S+(?: \w+)? (?:dal|dalla|dallo|dai|dalle|da un|da una|entro|a un numero|che (?:non|mi|dice|chiede))\b")
# «Mi candido come magazziniere…, Omar Testa», «vendo la mia panda del 2014, 118mila km… 4.300 trattabili»: il testo e' tutto li', coi suoi dati (30/12/2026).
_RE_SI_CANDIDA = re.compile(_INIZIO + r"mi (?:candido|propongo) (?:come|per|a)\b")
_RE_METTE_IN_VENDITA = re.compile(_INIZIO + r"(?:vendo|vendesi|affitto|affittasi|regalo|cedo|scambio) (?:la |il |lo |l'|i |le |un[ao']? |mi[oa] |\w)")
_RE_DA_DIRE = re.compile(r"\b(?:due|quattro|poche) (?:parole|righe|frasi) da (?:dire|leggere|scrivere|mandare|mettere)\b|\bmessaggio da (?:zi[oa]|nonn[oa]|mamma|papa|amic[oa]|sorella|fratello)\b")
_RE_MENU_DI_LOCALE = re.compile(r"\b(?:trattori\w+|ristorant\w+|osteri\w+|pizzeri\w+|agriturism\w+|local[ei]\b|bar\b|mens\w+|sagra|euro|€|bevande|coperto|clienti)")


# «Whatsapp non si aggiorna più», «permesso per il funerale», «avviso di spedizione ferma»: cominciano col nome di un testo e basta (provate 25.000 frasi delle schede, 30/12/2026).
_RE_CHIESTO = re.compile(r"\b(?:un[ao']?|due|tre|quattro|cinque|qualche|dei|delle|mi serv\w+|vorrei|voglio|ci vuole|bozza)\b")
_RE_SEMPRE_DA_SCRIVERE = re.compile(r"\b(?:post|annuncio|didascali\w+|caption|slogan|discorso|discorsetto|brindisi|bigliett\w+|dedica|auguri|scuse|bio|volantino|locandina|cartello|letterina|giustificazion\w|candidatura|menu|necrologio|epigrafe|filastrocca|poesia|favola|invit[oi]|ringraziament\w+|lettera|mail|e-?mail|messaggi?\w*|avviso|circolare|convocazione|descrizione|presentazione)\b")
_RE_A_CHI = re.compile(r"^\W*(?:\w+ ){0,3}?(?:a|al|alla|allo|all'|ai|agli|alle|per) ?\w")


def _e_una_richiesta(testa: str, resto: str) -> bool:
    parole = len(resto.split())
    if re.match(r"\W*(?:\w+ )?(?:sconosciut|sospett|misterios|automatic|elettronic|digital|certificat|gratis|troppo|giall|ross[oa]\b|di (?:sicurezza|servizio|errore|recupero)|che (?:mi|la|il|non|vale)|vale|e'|e |mi )", resto):
        return False
    if _RE_CHIESTO.search(testa):
        return parole >= 3
    dati = bool(re.search(r"[,:;.\n]\s*\S+ \S+ ?\S*|\d", resto))
    if _RE_SEMPRE_DA_SCRIVERE.search(testa):
        return parole >= 6 and (dati or bool(_RE_A_CHI.match(resto))) or parole >= 9
    return parole >= 9 and dati


# A voce «scrivi a mia suocera che…» sembrava una cosa da mandare: due volte su due Jack diceva che non poteva, e il testo non c'era (30/12/2026).
A_VOCE = ("\n\n[Nota dell'app, da seguire senza citarla: vuole le parole da mandare o da dire, non che le mandi tu. Di' subito il testo intero, pronto, scritto come se parlasse lui, coi fatti che ha detto e nessun altro. Niente caselle fra parentesi quadre: se non sai un nome, saluta senza. "
          "Non dire che non puoi mandarlo o scriverlo, e non chiedere se lo vuole: e' gia' quello che ha chiesto.]")


# «Scrivi a Marco che ci vediamo alle otto», «manda un messaggio alla maestra che Tommaso ha la febbre»: sembrano azioni, ma chi non ha un'app collegata puo' avere solo il testo.
_RE_A_QUALCUNO = re.compile(_INIZIO + r"(?:puoi |potresti |mi |dovresti )?(?:scriv(?:i|ere|imi)|mand(?:a|are|ami)|invi(?:a|are)|rispond(?:i|ere)|di'|dire|avvis(?:a|are)|avvert(?:i|ire)|comunic(?:a|are)|fai sapere)"
                             r"(?: (?:un[ao']? ?|due |il |la )?(?:breve |bel |bella )?(?:messaggi\w*|mail|e-?mail|sms|whatsapp|righe|parole|bigliett\w+|lettera))?"
                             r" (?:a|al|alla|allo|all'|ai|agli|alle|il|la|i|gli|le|l') ?(?!(?:letto|capo|mente|memoria|mano|parte|casa|scuola|lista|calendario|agenda|promemoria|computer|pc|stampante|jack|me|te|fianco|lato|destra|sinistra|mezzogiorno)\b)(?:[\w'.]+ ){1,6}?(?:che|per|di|se|quando|come|dove)\b")


def a_qualcuno(piatto: str) -> bool:
    m = piatto.strip()
    return 6 <= len(m.split()) <= 200 and bool(_RE_A_QUALCUNO.match(m)) and not _RE_ALTRO_LAVORO.search(m) and not re.search(r"\b(?:lista|calendario|agenda|appunt\w+ (?:sul|nel)|ogni (?:giorno|mattina|sera|settimana|lunedi)|quando arriva|alle \d+ (?:manda|scrivi))\b", m)


DA_MANDARE = re.compile(r"(?i)\b(?:mand|invi(?!t)|spedi|inoltr|rispond)\w*")
TEMPO_CONTROLLO = 2.5   # chi ascolta sta aspettando: se il controllo tarda si dice com'e'
TEMPO_A_VOCE = 5   # secondi: di solito ne bastano due


def vuole_un_testo(piatto: str, piatti_prima: bool = False) -> bool:
    """piatto: il messaggio gia' in minuscolo e senza accenti (campi._piatto). True solo quando non ci sono dubbi."""
    m = piatto.strip()
    if len(m) < 20 or len(m) > 2500:
        return False
    citato = re.sub(r"[«\"“][^»\"”]{0,900}[»\"”]", " ", m)   # quello che ha scritto un altro non dice cosa vuole lui
    capo = citato[:700]
    if _RE_ALTRO_LAVORO.search(capo):
        return False
    if "?" not in capo and not _RE_CHIEDE_ALTRO.search(capo) and not _RE_NE_PARLA.search(capo) and len(m.split()) >= 10:
        if _RE_SI_CANDIDA.match(capo) or _RE_DA_DIRE.search(capo) or _RE_METTE_IN_VENDITA.match(capo) and capo.count(",") >= 2 and re.search(r"\d", capo) and not re.search(r"\b(?:ho vendut|ho affittat|casa per|tasse|plusvalenz|azion|quot[ea]\b|bitcoin|crypto)", capo):
            return True
    testa = _RE_TESTA.match(capo)
    if not testa:   # «Ho rotto il vaso della vicina. Un bigliettino di scuse da lasciare con una piantina»
        testa = next((t for f in re.finditer(r"(?<=[.;:!\n])\s+(?=[a-z])", capo) if (t := _RE_TESTA_DOPO.match(capo, f.end())) and "?" not in capo), None)
    if testa and re.search(r"\bmenu\b", testa[0]) and not _RE_MENU_DI_LOCALE.search(capo):
        return False
    comanda = _RE_FAMMI_TESTO.search(capo)
    if comanda and re.search(r"\bmenu\b", comanda[0]) and not _RE_MENU_DI_LOCALE.search(capo):
        return False
    if _RE_NE_PARLA.search(capo) and not (comanda and re.search(r"\b(?:scriv|prepar|fammi|mi fai|aiut|butta)", comanda[0])) and not _RE_ME_LA.search(capo):
        return False
    parole = len(m.split())
    # «Non voglio più ricevere messaggi», «posso scrivere una recensione negativa», «devo fare la richiesta online»: ne parla, non la vuole scritta.
    if comanda and (re.search(r"\b(?:non(?: \w+)?|posso|puo|basta|deve|devono|a|per|di|senza|sbagliat\w a) $", capo[:comanda.start()][-14:]) or parole < 9 and re.match(r"(?:voglio|vorrei|devo|scrivere|mandare)\b", comanda[0]) and not re.search(r"\b(?:scriv|prepar)\w+ (?:un|due|tre)", comanda[0])):
        comanda = None
    me_la = _RE_ME_LA.search(capo) or _RE_DEVE_DIRE.search(capo)
    if me_la and parole < 9 and not re.match(r"(?:me|ce) |scriv|con ", me_la[0]):
        me_la = None
    comanda = bool(comanda or me_la or _RE_RISPONDI.search(capo) and _RE_CITA.search(m))
    if comanda:
        # «Mi fai una mail? e poi quanto costa la raccomandata?»: il testo c'e' comunque. «Devo mandare la disdetta, entro quando?» no.
        return not re.search(r"\b(?:cosa ci (?:metto|scrivo|va)|entro quando|quanto cost\w+|devo (?:scriver|mandar|far|inviar|presentar|consegnar)\w*[^?]{0,90}(?:\bcome (?:si |faccio|funziona)|\bdove\b|\bquando\b|\bserve\b|\bposso\b|\bconviene\b)[^?]*\?)", capo)
    domanda = "?" in capo and any(_RE_CHIEDE_ALTRO.search(f) for f in re.findall(r"[^.!?:;\n]*\?", capo))
    if domanda or _RE_CHIEDE_ALTRO.match(capo) and not _RE_DEVO.match(capo) or _RE_NE_PARLA.search(capo):
        return False
    if _RE_AVVISA.match(capo):
        return len(m.split()) >= 7
    if _RE_DEVO.match(capo):
        return len(m.split()) >= 10 and not re.search(r"\bnon (?:(?:me l[oa]|mi|ci|si) (?:fa|lascia|riesc|apre|carica|sta)|riesco|parte|funziona)\b|\bcosa ci (?:metto|scrivo|va)\b", capo) and not _RE_CHIEDE_ALTRO.search(capo.split("?")[0][-1:] if "?" in capo else "")
    if not testa and "?" not in capo and (con_articolo := re.match(_INIZIO + r"(?:la |il |l' ?|lo )", capo)):   # «la mail al comune per il lampione spento davanti al civico 7»
        testa = re.compile(_TESTO).match(capo, con_articolo.end())
        if testa and (len(capo[testa.end():].split()) < 7 or re.match(r"\W*(?:e'|e|ha|dice|era|va|sta|viene|non|si)\b", capo[testa.end():]) or re.search(r"\b(?:ho|abbiamo|hanno) \w+(?:to|so|tto)\b", capo[testa.end():][:50])):
            testa = None
    if testa:
        resto = capo[testa.end():]
        if capo.rstrip().endswith("?") or re.search(r"\bquant'e|\bche ne (?:pensi|dici)\b", capo):   # «preventivo 1000 euro iva compresa. quant'è l'iva? 220?»
            return False
        if _RE_NON_E_DA_FARE.search(capo[testa.start():]) or "?" in re.split(r"[.!;\n]", capo)[0]:
            return False
        if _RE_GIA.match(resto.lstrip(" ,:")[:60].split(",")[0]) or _RE_GIA.search(" ".join(resto.split()[:6])):
            return False
        return len(resto.split()) >= 3 and _e_una_richiesta(capo[testa.start():testa.end()], resto)
    return False
