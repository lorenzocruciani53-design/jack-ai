"""«Ho cercato: si parte da 19 €», «Ho cercato le farmacie di turno: …», e in questa richiesta non ha cercato niente (29/12/2026).

Con le AI gratuite succede, quasi sempre quando l'utente risponde a una domanda («solo andata, una persona»): dodici risposte vere su 489. Quello che c'e' scritto sotto e' a memoria, o inventato, e l'utente lo crede letto
adesso. Allora la ricerca la fa l'app, con tutti i controlli di sempre su quello che puo' uscire (ai_router._esegui_chiamata), e la risposta si riscrive con quello che si trova.
- dice():    la frase in cui lo dice; "" se non lo dice, o se e' vero;
- ricerca(): quella da fare; None se le parole giuste le sa solo l'AI, che ha letto tutta la chat («e il secondo?»);
- nota():    che cosa si dice all'AI, sotto ai risultati o al posto loro;
- nel_messaggio(): la cosa da guardare l'ha scritta l'utente, e «ho controllato la frase» e' vero."""
from __future__ import annotations

import functools
import re

from . import basta_cosi, cambia_discorso, campi, cerca_bene, cerco_ancora, da_cercare, dopo_la_domanda, estranei, giorno_giusto, giri_a_vuoto, guida_strade, in_due_volte, lavoro_pc, lo_fa_jack, recapiti_inventati, smista, solo_la_cosa

_I = re.IGNORECASE
_liscio = lo_fa_jack._liscio

_APPENA = r"(?:(?:gia|appena|anche|ora|adesso|subito|ancora|velocemente|prima|poi|io)\s+){0,2}"
# «Non l'ho verificato» e' onesto, e «ho cercato di spiegartelo» e' un'altra cosa.
_HA_CERCATO = re.compile(
    rf"(?<!\bnon )(?<!\bnon l')(?<!\bnon l[iaeo] )(?<!\bnon ne )(?<!\bnon ci )\b(?:ho|abbiamo)\s+{_APPENA}(?:cercato(?!\s+di\b(?!\s+nuovo))|cercat[aei]\b|ricercat\w+|(?:ri)?(?:controllat|verificat|guardat|consultat)\w+|visitat\w+|confrontat\w+|fatto (?:una|qualche|delle|la|le) (?:\w+ )?ricerc\w+|dato un'? ?occhiata|"
    r"(?:ri)?provato (?:di nuovo )?(?:a |con )?(?:(?:ri)?cercar\w*|(?:la |le |una |un'altra |altre )?ricerc\w+)|rifatto (?:la|le|una) ricerc\w+|"
    r"lett\w+ (?:su\b|sul|sulla|online|nel sito|la pagina|le pagine|il sito))|\b(?:la (?:mia )?ricerca|il motore(?: di ricerca)?|la ricerca (?:web|online))\b[^.!?\n]{0,30}\bnon (?:ha (?:dato|trovato|prodotto|restituito|risposto)|risponde|funziona|e disponibile|va)\b|\b(?:dalla|dalle|con la|secondo la|nella) (?:mia |mie )?ricerc(?:a|he)\b|\bi risultati (?:della|delle|di) ricerc\w+|"
    r"\b(?:i|we)(?:'ve| have)? (?:just |already |also )?(?:searched|looked (?:up|online|at|for)|checked|verified|browsed)\b|\bmy search\b|\bhe (?:buscado|verificado|consultado|comprobado|revisado)\b|\bj'ai (?:cherche|verifie|consulte|regarde)\b|"
    r"\bich habe\b[^.!?\n]{0,60}\b(?:gesucht|nachgesehen|gepruft|nachgeschaut|recherchiert)\b|\b(?:pesquisei|procurei|verifiquei|consultei)\b", _I)
# «Ho trovato tre idee» si dice anche senza aver cercato: conta solo se accanto c'e' un dato.
_HA_TROVATO = re.compile(rf"\b(?:ho|abbiamo)\s+{_APPENA}trovat\w+|\bche ho trovato\b|\b(?:i|we)(?:'ve| have)? (?:just |already |also )?found\b|\bhe encontrado\b|\bj'ai trouve\b|\bich habe\b[^.!?\n]{{0,60}}\bgefunden\b|\bencontrei\b", _I)
_UN_DATO = re.compile(r"\d ?(?:€|euro\b|\$|£|km\b|minuti\b|ore\b)|[€$£] ?\d|\b\d{1,2}[:.]\d{2}\b|\b\d{1,2}[/.]\d{1,2}(?:[/.]\d{2,4})?\b|\b0\d{1,3}[ ./-]?\d{5,8}\b|\b3\d{2}[ ./-]?\d{6,7}\b|https?://|\bwww\.|\b(?:via|viale|piazza|corso|largo) [A-Z]|"
                      r"\b(?:ore|alle|dalle) \d|\b\d{1,2}°? (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b", 0)
# Quello che ha guardato sta nel messaggio stesso, o in questa chat: «Ho controllato la tua frase», «Ho trovato tre errori», «Ho verificato il conto».
_QUI_DENTRO = re.compile(
    r"\b(?:fras[ei]|testo|test[oi] (?:che|sopra)|calcol\w+|cont[oi]\b|somm[ae]\b|error[ei]\b|refus[oi]|codice|bug|formul[ae]|foto|immagin[ei]|document[oi]|file|allegat\w+|messaggi\w*|mail|email|lettera|compit[oi]|esercizi\w*|traduzion\w+|grammatic\w+|ortografi\w+|punteggiatur\w+|"
    r"(?:la |questa |nostra )chat|conversazion\w+|(?:tua|vostra) (?:domanda|richiesta|ricetta|lista)|quello che (?:mi )?hai (?:scritt|mandat|incollat|dett)\w+|soluzion[ei]|sinonim\w*|parol[ae]\b|rim[ae]\b|sentences?|text|mistakes?|errors?|code|photo|image|document|attachment|calculation|solution|equation|words?)\b", _I)
# «Correggi: …», «traduci «…»»: il testo l'ha messo lui. «Controlla questo prezzo: …» no: quello si va a vedere.
_IL_SUO_TESTO = re.compile(
    r"\b(?:corregg|riscriv|tradu(?:c|rr)|riassum|parafras|accorci|allung|migliora|proofread|rewrite|rephrase|translate|summari[sz]e|corrige|reecri|traduce|ubersetz|korrigier)\w*\b[^\n]{0,80}?(?:[:\n]\s*\S.{7}|[«“\"][^»”\"\n]{8,})|"
    r"\b(?:come (?:si )?(?:dic|scriv|traduc|pronunci|chiam)\w+|(?:che )?cosa (?:vuol dire|significa)|che (?:vuol dire|significa)|how do (?:you|i) (?:say|spell|write)|what does|como se dice|comment (?:dit|ecrit)-?on|wie (?:sagt|schreibt) man)\b[^\n]{0,60}?[«“\"][^»”\"\n]{3,}|"
    r"\b(?:se |ci sono |c'e |trova(?:mi)? )(?:\w+ ){0,3}(?:error[ei]|refus[oi]|sbagli\w*|mistakes?|errors?)\b[^\n]{0,60}?(?:[:\n]\s*\S.{3}|[«“\"][^»”\"\n]{4,})|"
    r"\b(?:quest[oa]|la mia|il mio|this|my) (?:\w+ )?(?:frase|testo|paragrafo|periodo|poesia|codice|funzione|calcolo|sentence|text|code|paragraph)\b", _I | re.S)
_CONTINUA = re.compile(r"^\W*(?:e|ed|ma|invece|and|but|et|y|pero|und|aber|mas)\b", _I)
_SCELTA = re.compile(r"^\W*(?:(?:si|ok|va bene|prendo|scelgo|vada per|direi|e|ed|and)\W+){0,2}(?:il|la|lo|l'|quell[oa]|quest[oa]|the)\W*(?:prim|second|terz|quart|quint|ultim|first|last|third|che\b|li\b|piu\b|meno\b|\d)", _I)
# «Costa troppo, qualcosa di meno caro?», «guarda meglio», «sei sicuro?»: parla di quello che ha gia' trovato.
_RITOCCO = re.compile(r"\b(?:troppo|meno car\w+|piu (?:\w+)|altr[oaie]|divers[oaie]|meglio|sicur[oa]|invece|another|cheaper|other|sure)\b", _I)
# «Il numero del primo»: quale, lo sa chi ha letto l'elenco.
_QUALE_DEI = re.compile(r"\b(?:del(?:la|l'ultim\w)?|al(?:la)?|il|la|the) ?(?:prim|second|terz|quart|quint|ultim|first|last|third)[oa]?\b", _I)
# «Spiegami la fotosintesi», «grazie»: del volo non parla piu'.
_ALTRO_DISCORSO = re.compile(r"^\W*(?:grazie|ciao|buonanotte|scriv\w+ (?:una|un|il|la)|disegn\w+|tradu\w+|riassum\w+|spieg\w+|raccont\w+|calcol\w+|ricordami|che or[ae] (?:e|sono)|che giorno e|chi (?:sei|e|era)|cos'e|cosa e|che cos|come stai|thanks?|thank you|explain|tell me a)\b", _I)
# «Ciao Jack, quanto costa la PlayStation 5?», «grazie, e quanto costa l'Xbox?»: il saluto davanti spegneva il controllo, e il prezzo a memoria passava. «Cos'è la carta giovani e quanto costa?» vuole anche il prezzo (30/12/2026).
_IL_SALUTO = re.compile(r"^\W*(?:(?:ciao|salve|hey|ehi|hi|hello|hola|salut|hallo|ola|buon ?giorno|buon ?pomeriggio|buona ?sera|buona ?notte|buona giornata|grazie|ti ringrazio|thanks?|thank you|jack|scusa(?:mi)?|senti|ascolta|ok(?:ay)?|perfetto|ottimo|bene|va bene|mille|infinite|tante|tantissime|di tutto|di cuore|"
                        r"ancora|davvero|a te|anche a te|come stai|come va|tutto (?:bene|ok)|so much|a lot|very much|how are you|bella|caro|amico(?: mio)?)\b[\s,.!:;?-]*)+(?:(?:e|ed|ma|poi|adesso|ora|and|but)\b\s*)*", _I)
_CHIEDE_QUALCOSA = re.compile(r"^(?:quant|quand|quale|quali|qual e|dov|che |cosa |chi |come |a che|in che|c'e|ci sono|trov|cerc|dimmi|dammi|mi |ci |vorrei|voglio|volevo|devo|consigli|suggeri|sai |sapresti|puoi|potresti|riesci|find|how |what |where |when |which |who |is there|are there|can you|could you|i need|i'm looking)", _I)
_NE_CHIEDE_ANCHE = re.compile(r"\be(?: poi| anche)? (?:quant[oiae]|a che ora|quando|dove|che (?:orari|prezz|numero)|in che orari)\b|\band (?:how much|when|where|what time)\b|^\W*chi (?:e|sono) [^.?!\n]{0,60}\b(?:piu (?:economic|vicin|brav)\w{1,3}|miglior\w?|meno car\w)\b", _I)
_CHIEDEVA = re.compile(r"\?\W*$|\b(?:dimmi|fammi sapere|mi serve sapere|let me know|tell me)\b", _I)
# Quello che si chiede di un posto gia' trovato, oltre a prezzo, orari, telefono e indirizzo.
_ALTRI_DATI = ((re.compile(r"\bsito\b|\bwebsite\b", _I), "sito ufficiale"), (re.compile(r"\brecension\w+|\b(?:e|sono) brav\w\b|\bcom'e\b|\breviews?\b", _I), "recensioni"), (re.compile(r"\be?-?mail\b|\bcontatt\w+", _I), "contatti"), (re.compile(r"\bmen[uù]\b", _I), "menu"))
_CORREGGE = re.compile(r"(?i)^\W*(?:(?:no|scusa(?:mi)?|anzi|volevo dire|intendo|intendevo|dicevo|cio[eè]|e|ed|ma|invece|and|but|sorry|i mean|i meant)\b\W*)+")
# «Giorno qualsiasi», «fai tu», «va bene»: non e' una parola da cercare.
_INDIFFERENTE = re.compile(r"\b(?:(?:un[oa]?|giorn[oi]|dat[ae]|orari[oi]?|ora|period[oi]|post[oi]|marc[ah]e?|colore|zona|citta) )?(?:qualsiasi|qualunque|indifferente)(?: (?:giorno|data|orario|ora|posto|marca|colore|zona))?\b|\b(?:a caso|fai tu|scegli tu|decidi tu|come vuoi|va bene(?: tutto)?|non (?:lo )?(?:so|importa)|boh|"
                           r"ok(?:ay)?|s[iì]|certo|grazie|per favore|per piacere|jack|whatever|any(?:thing)?|you choose|doesn't matter)\b", _I)
_DEL_CALENDARIO = re.compile(r"\bche (?:giorno (?:e|era|sara|cade|cadra|cadeva|viene|siamo)|ora e|ore sono)\b|\bquant[oiea] (?:fa|fanno|giorni|settimane|mesi|manca|mancano)\b|\bwhat (?:day|time) is\b", _I)
_IL_TEMPO = re.compile(r"\b(?:piov\w+|piogg\w+|nevic\w+|neve|temporal\w+|che tempo|tempo (?:fa|fara)|temperatur\w+|soleggiat\w+|nuvolos\w+|rain\w*|snow\w*|weather|forecast)\b", _I)
_DI_NUOVO = re.compile(r"\b(?:ri)?(?:controll|guard|cerc|verific|legg|aggiorn|ved)\w*|\bdi nuovo\b|\bancora\b|\bagain\b|\bcheck\w*", _I)
VOLTE = 2

# «Mi serve un idraulico a Lecce», «ho bisogno di un dentista», «cerco un corso di nuoto», «consigliami una pizzeria»: qualcuno o un posto che si trova cercando, e a memoria si inventa (30/12/2026).
GLI_SERVE = (r"^\W*(?:(?:ciao|senti|scusa|jack|ehi|ok|e|per favore|please|allora|buongiorno|buonasera)\W+){0,4}(?:cerco|(?:sto|stiamo) cercando|cerchiamo|(?:mi|ci) serv\w{1,6}|(?:ho|abbiamo|avrei|avremmo|avrei proprio) (?:urgente |urgentemente )?bisogno|"
             r"(?:vorrei|voglio|vorremmo|vogliamo|dovrei|devo|dobbiamo) (?:trovar|cercar|comprar|acquistar|prendere|prenotar|noleggiar|affittar|chiamar|contattar)\w{0,4}|(?:(?:mi|ci|me|ce) (?:(?:ne|lo|la|li|le) )?|(?:mi |ci )?(?:potresti|puoi|sapresti|riesci a) )?"
             r"(?:trov(?:i(?! che\b)|ar\w{1,4})|cerc(?:hi|ar\w{1,4})|consigli(?:ar\w{1,4})?|suggeri(?:sci|r\w{1,4})|indic(?:hi|ar\w{1,4}))\b(?! (?:di|come|se)\b)|(?:consiglia|suggerisci|indica)(?:mi|ci|mene|cene)\b(?! (?:di|come|se)\b)|"
             r"(?:conosci|sai (?:dov'e|dove trovo|dove c'e|indicarmi)|(?:mi sai|sapresti) (?:dire|indicare)|(?:c'e|ci sono|ci sarebbe))(?= )|"
             r"(?:dove|in che negozio|su che sito|da chi) (?:(?:la|lo|li|le|ne|mi) )?(?:trovo|troviamo|compro|compriamo|prendo|posso (?:trovar|comprar|prender)\w{1,4}|si compra\w{0,3}|conviene (?:comprar|prender)\w{1,4})|"
             r"(?:i|we) (?:(?:urgently |really )?need|want|am looking for|are looking for|'m looking for)|i'm looking for|we're looking for|looking for|(?:can|could) you (?:recommend|suggest)|recommend(?: me)?|necesito|necesitamos|(?:estoy|estamos) buscando|busco|buscamos|"
             r"(?:je|nous) cherch\w{1,3}|(?:j'ai|nous avons) besoin|ich (?:suche|brauche)|wir (?:suchen|brauchen)|preciso|(?:estou|estamos) (?:a procurar|procurando)|procuro)\b")
_UN = (r"(?:\W{1,2}(?:di|d'|de|del|dell[oa']|degli|delle|dei|un[oa']?|il|lo|la|l'|i|gli|le|qualche|qualcuno|alcun[ie]|altr[oaie]|due|tre|numero|contatto|indirizzo|nome|a|an|the|some|any|good|une?|des|du|unos?|unas?|algun\w{0,2}|einen?|eine[mr]|um|uma)(?=\W)){0,4}"
       r"(?:\W{1,2}(?:buon|brav|bell|bel|bei|begl|piccol|grand|nuov|economic|car(?:in)?|ottim|miglior|vicin|apert|ver|second|urgent|nice|cheap|small|new|local|best|bon|bonne|petit|gut|gunstig|barat|buen|mejor|meilleur|melhor)\w{0,5}(?=\W)){0,2}\W{1,2}")
SERVIZI = (
    r"(?:idraulic[oi]|elettricist[aie]|fabbr[oi]|murator[ei]|imbianchin[oi]|falegnam[ei]|giardinier[ei]|antennist[ai]|caldaist[ai]|vetrai[oi]?|tappezzier[ei]|spazzacamin[oi]|traslocator[ei]|(?:ditta|impresa|azienda|agenzia|servizio|donna|signora|persona|ragazza)\W(?:di|d'|delle|per(?: le| i| il| la)?|"
    r"edile|funebre|immobiliare)\b|disinfestazion[ei]|meccanic[oi]|gommist[ai]|carrozzier[ei]|carrozzeri[ae]|elettraut[oi]|officin[ae]|autolavagg\w{1,2}|soccorso stradale|carro ?attrezzi|dentist[ai]|medic[oi]|dottor(?:e|i|essa|esse)|pediatr[ai]|dermatolog\w{1,3}|ortopedic[oi]|fisioterapist[ai]|"
    r"osteopat[ai]|oculist[ai]|ottic[oi]|ginecolog\w{1,3}|psicolog\w{1,3}|psicoterapeut\w{1,2}|psichiatr\w{1,2}|logopedist[ai]|nutrizionist[ai]|dietolog\w{1,3}|dietist[ai]|cardiolog\w{1,3}|neurolog\w{1,3}|urolog\w{1,3}|podolog\w{1,3}|otorin\w{1,14}|allergolog\w{1,3}|veterinari[oae]?|infermier[eai]|badant[ei]|"
    r"baby[ -]?sitter|tat[ae]|colf|dog[ -]?sitter|cat[ -]?sitter|pet[ -]?sitter|toelettator[ei]|toelettatur[ae]|avvocat[oiae]|avvocatess[ae]|nota(?:io|i|ia)|commercialist[ai]|geometr[ai]|architett[oiae]|ingegner[ei]|patronat[oi]|investigator[ei]|interpret[ei]|traduttor[ei]|traduttric[ei]|fotograf[oiae]|"
    r"catering|fiora(?:io|i|ia)|fiorist[ai]|parrucchier[eai]|barbier[ei]|estetist[ae]|centr[oi] estetic[oi]|tatuator[ei]|truccatric[ei]|massaggiator[ei]|massaggiatric[ei]|sart[oiae]|calzola(?:io|i)|ciabattin[oi]|lavanderi[ae]|tintori[ae]|copisteri[ae]|tipografi[ae]|ripetizioni|personal trainer|"
    r"autoscuol[ae]|doposcuol[ae]|palestr[ae]|piscin[ae]|camp[oi] da (?:tennis|calcio|calcetto|padel|golf|basket)|ristorant[ei]|pizzeri[ae]|trattori[ae]|osteri[ae]|enotec[ae]|gelateri[ae]|pasticceri[ae]|panifici?o?|rosticceri[ae]|paninotec[ae]|birreri[ae]|discotec[ae]|"
    r"hotel|albergh?[oi]|b ?& ?b|bed and breakfast|ostell[oi]|agriturism[oi]|campegg\w{1,2}|resort|cas[ae] vacanz[ae]|appartament[oi]|stanz[ae]|monolocal[ei]|bilocal[ei]|trilocal[ei]|garage|post[oi] auto|parchegg\w{1,2}|farmaci[ae]|parafarmaci[ae]|ospedal[ei]|clinic[ae]|ambulatori[o]?|"
    r"laboratori?o? (?:di )?analisi|pronto soccorso|guardia medica|supermercat[oi]|negoz\w{1,2}|ferrament[ae]|mercatin[oi]|libreri[ae]|bibliotec[ae]|edicol[ae]|tabacc\w{2,5}|bancomat|uffici?o? postal[ei]|distributor[ei]|benzina(?:io|i)|colonnin[ae]|noleggi?o?|autonoleggi?o?|taxi|ncc|"
    r"tren[oi]|vol[oi]|aere[oi]|autobus|pullman|traghett[oi]|corrier[ei]|consolat[oi]|ambasciat[ae]|canil[ei]|gattil[ei]|cinema|"
    r"plumbers?|electricians?|locksmiths?|carpenters?|gardeners?|mechanics?|dentists?|doctors?|vets?|lawyers?|accountants?|hairdressers?|barbers?|babysitters?|nann(?:y|ies)|cleaners?|tutors?|gyms?|swimming pools?|restaurants?|pubs?|baker(?:y|ies)|hostels?|apartments?|flats?|parking|pharmac(?:y|ies)|"
    r"drugstores?|hospitals?|clinics?|shops?|stores?|supermarkets?|bookstores?|flights?|trains?|ferr(?:y|ies)|cabs?|"
    r"plombiers?|electriciens?|serruriers?|dentistes?|medecins?|avocats?|coiffeurs?|nounous?|garagistes?|auberges?|appartements?|pharmacies?|hopital|hopitaux|magasins?|supermarches?|salles? de sport|vols?|"
    r"fontaner[oa]s?|electricistas?|cerrajer[oa]s?|dentistas?|medic[oa]s?|abogad[oa]s?|peluquer\w{1,4}|niner[oa]s?|restaurantes?|hoteles|hostal(?:es)?|apartamentos?|farmacias?|hospital(?:es)?|tiendas?|supermercados?|gimnasios?|vuelos?|tren(?:es)?|"
    r"klempner|elektriker|schlosser|zahnarzt|zahnarztin|arzt|arztin|anwalt|anwaltin|friseur\w{0,2}|werkstatt|wohnung|apotheke|krankenhaus|supermarkt|fitnessstudio|flug|fluge|"
    r"encanador|canalizador|eletricistas?|advogad[oa]s?|cabeleireir[oa]s?|restaurantes|hoteis|farmacias|lojas?|academia|voos?)")
# «Mi serve un corso di inglese», «una lezione su Dante», «un evento» li puo' preparare anche lui: conta se dice dove.
SE_DICE_DOVE = (r"(?:cors[oi]|lezion[ei]|scuol[ae]|asil[oi]|nid[oi]|maestr[oaie]|insegnant[ei]|professor\w{1,5}|istruttor[ei]|istruttric[ei]|allenator[ei]|centr[oi](?: estiv[oi])?|campus|bar|caffe|pub|local[ei]|post(?:o|i|icino|icini)|camer[ae]|cas[ae]|vill[ae]|villett[ae]|box|parc[oh]\w?|spiagg(?:ia|e)|lid[oi]|chies[ae]|muse[oi]|teatr[oi]|"
                r"concert[oi]|mostr[ae]|spettacol[oi]|event[oi]|sagr[ae]|fier[ae]|escursion[ei]|git[ae]|guid[ae] turistic\w{1,3}|tour|banc(?:a|he)|post[ae]|mercat[oi]|forn[oi]|lavor[oi]|impieg\w{1,2}|animator[ei]|maneggi?o?|dj|terme|spa|teachers?|class(?:es)?|courses?|lessons?|rooms?|bars?|cafes?|banks?|museums?|concerts?|"
                r"events?|jobs?|cours|ecoles?|piscines?|chambres?|musees?|cursos?|escuelas?|habitacion(?:es)?|museos?|conciertos?|kurs|schule|zimmer|konzert|quartos?|escolas?)")
_GLI_SERVE = re.compile(rf"{GLI_SERVE}{_UN}(?:{SERVIZI}|(?P<forse>{SE_DICE_DOVE}))(?!\w)", _I)
_VUOLE_UNA_COSA = re.compile(GLI_SERVE, _I)


def _parla_d_altro(f: str) -> bool:
    """«Grazie», «ciao, spiegami la fotosintesi»: di quello che c'era prima non parla piu', e sul web non c'e' niente da guardare. f: su _liscio."""
    resto = _IL_SALUTO.sub("", f, count=1)
    f = resto if len(resto.split()) >= 2 and _CHIEDE_QUALCOSA.search(resto) else f
    return bool(_ALTRO_DISCORSO.search(f)) and not _NE_CHIEDE_ANCHE.search(f)


_DOVE_SI_COMPRA = re.compile(r"^\W*(?:(?:ciao|senti|scusa|jack|ehi|ok|e)\W+){0,3}(?:dove|in che negozio|da chi) (?:(?:la|lo|li|le|ne|mi) )?(?:trovo|troviamo|compro|compriamo|prendo|posso (?:trovar|comprar|prender)\w{1,4}|si compra\w{0,3}|vendono|conviene (?:comprar|prender)\w{1,4})\b", _I)
_QUI_VICINO = re.compile(r"\b(?:qui vicino|vicin[oa] a|qui intorno|in zona|nei dintorni|dalle mie parti|vicin[oa] casa|near(?:by| me| here)|around here|pres d'ici|cerca de|in der nahe|perto)\b", _I)


def gli_serve(testo, dove_si_compra: bool = False) -> bool:
    """Gli serve qualcuno, o un posto: «mi serve un idraulico a Lecce» si', «mi serve un nome per la mia pizzeria a Napoli», «mi serve una lezione su Dante» no.
    dove_si_compra: anche una cosa da comprare, se si capisce dove o quanto vuole spendere («dove trovo un toner a Bologna?»)."""
    testo = str(testo or "")[:1500]
    f = _liscio(testo)
    dove = bool(solo_la_cosa._IN_UN_POSTO.search(testo) or _QUI_VICINO.search(f))
    if m := _GLI_SERVE.search(f):
        return bool(not m["forse"] or dove)
    return dove_si_compra and bool(_DOVE_SI_COMPRA.search(f) and dove or _VUOLE_UNA_COSA.search(f) and cerca_bene.da_dove(testo))


def _corto(testo: str) -> str:
    """Di un contratto incollato contano l'inizio e la fine, dove si chiede: leggerlo tutto a ogni controllo fermava il server (30/12/2026). Anche di «??????…»."""
    testo = re.sub(r"([?!.,;])\1{5,}", r"\1\1\1", testo.strip())
    return testo if len(testo) <= 6_000 else f"{testo[:4_000]}\n{testo[-2_000:]}"


def _messaggio(stato: dict) -> str:
    return _corto(estranei._richiesta(stato).split("\n\n[Nota automatica")[0].split("\n\n(Dal ")[0].split("\n\n(Dall'app")[0])


def _la_domanda(testo: str) -> str:
    """«Mio figlio ha 5 anni, trovami un corso di nuoto a Lecce» -> quello che chiede, senza quello che racconta prima (30/12/2026)."""
    t = solo_la_cosa.col_suo_nome(da_cercare.con_la_virgola(testo))
    d = solo_la_cosa.divisa(t)
    return d.intera if d.racconto and d.domanda else t


def _intera(testo: str) -> bool:
    """Una richiesta che si capisce da sola: «trovami un dentista a Lecce» si', «mi dai il numero?» e «solo andata, una persona» no. Un testo lungo incollato si guarda una volta: qui ci si passa venti volte a messaggio."""
    return _lunga_intera(testo) if len(testo) > 800 else _si_capisce_da_sola(testo)   # quelli corti no: «per domani» cambia col giorno


@functools.lru_cache(maxsize=64)
def _lunga_intera(testo: str) -> bool:
    return _si_capisce_da_sola(testo)


def _si_capisce_da_sola(testo: str) -> bool:
    testo = _la_domanda(testo)
    f, p = _liscio(testo), da_cercare._piatto(testo)
    if len(f.split()) < 3 or _CONTINUA.search(f) or _SCELTA.search(f) or _QUALE_DEI.search(f) or _RITOCCO.search(f) and len(f.split()) < 8:
        return False
    if lo_fa_jack._LO_VUOLE_TROVATO.search(f) or cerca_bene.da_dove(testo):   # «che materasso mi consigli? massimo 400 euro»
        return True
    precisa = len(f.split()) > 5 or bool(re.search(r"(?<!^)(?<![.!?] )\b[A-ZÀ-Ý]\w{2,}", testo.strip()))   # «quanto costa una pulizia?» e' la pulizia dal dentista di prima
    return precisa and da_cercare._si_capisce(p) and bool(lo_fa_jack._COSE_DEL_WEB.search(f) or da_cercare._DOMANDA_VERA.search(p))


_E_ANCHE = re.compile(r"[\s,]+(?:e|ed|poi|and|then)\s+(?:poi\s+|anche\s+)?(?:dimmi|dammi|fammi|mandami|mostrami|mi\s(?:dici|dai|serve)|dicci|quanto|quando|a\sche|tell\sme|give\sme|show\sme|how\smuch)\b", _I)


def _unisci(prima: str, adesso: str) -> tuple[str, bool]:
    """(la richiesta di prima con dentro quello che dice adesso, se e' sicuro che voleva dire quello): «e per Londra?», «no, a Milano», «solo andata, una persona»."""
    detto = re.sub(r"\s*[?!.…]+$", "", _CORREGGE.sub("", adesso)).strip()
    detto = cerca_bene._FAI_TU_IN_FONDO.sub("", cerca_bene._FAI_TU.sub("", detto, count=1))   # «matrimoniale, fai tu»
    if not detto or cerca_bene._SI_E_BASTA.fullmatch(detto):
        return prima, bool(detto)
    if al_posto := da_cercare._al_suo_posto(re.sub(r"\s*[?!.…]+$", "", prima), detto, cerca_bene.ADESSO.get()):
        return al_posto, True
    if len(detto.split()) > 6:   # «partenza la mattina, siamo in due adulti con un bambino di 4 anni»: chi sono non serve a cercare
        detto = solo_la_cosa.leggi(detto).tutto or detto
    resto = " ".join(re.sub(r"[^\w\s'’€.:/-]+", " ", _INDIFFERENTE.sub(" ", detto)).split()[:12])
    prima = re.sub(r"[\s?!.…]+$", "", prima)
    qui = m.start() if (m := _E_ANCHE.search(prima)) else len(prima)   # «trovami un concerto a Milano rock, e dimmi quanto costa»
    return f"{prima[:qui]} {resto}{prima[qui:]}".strip(), not (adesso.endswith("?") or _SCELTA.search(adesso) or _QUALE_DEI.search(adesso) or _RITOCCO.search(_liscio(adesso)))


def _richieste(stato: dict) -> tuple[str, str]:
    """(quello che dice adesso, la richiesta a cui si riferisce o ""): «solo andata, una persona» sta sotto al volo che cercava. Se in mezzo ha detto «e per Londra?», il volo e' gia' quello per Londra."""
    adesso = _messaggio(stato)
    if _intera(adesso) or stato.get("richiesta_intera") or _parla_d_altro(_liscio(adesso)):
        return adesso, ""
    if (cambia_discorso.si_capisce(adesso) not in ("", "domanda") or cambia_discorso.un_conto(adesso)) and cambia_discorso.nuovo(adesso, stato.get("detti_prima") or []):   # «aggiungi le olive alla lista: pane, uova» dopo «chi c'è al banco il 6 gennaio? sta in turni.xlsx»: cercava sul web chi c'era al banco (1/1/2027)
        return adesso, ""
    sue = [_corto(t.split("\n\n[Nota automatica")[0]) for chi, t in stato.get("detti_prima") or [] if chi == "user" and isinstance(t, str)]
    da = next((i for i in range(len(sue) - 1, -1, -1) if _intera(sue[i])), None)
    detti = [(chi, t) for chi, t in stato.get("detti_prima") or [] if isinstance(t, str)]
    vera, posto = in_due_volte.a_cui_risponde(adesso, detti)
    if vera and sum(chi == "user" for chi, _ in detti[:posto]) > (-1 if da is None else da) and in_due_volte.mancava(adesso, detti[-1][1]):   # «che film danno stasera?», «in quale città?», «Lecce»: non l'hotel di prima (30/12/2026)
        return adesso, vera[:1500]
    if da is None or len(sue) - da > 5:
        prima = dopo_la_domanda.aspettava(stato)
        return adesso, "" if _liscio(prima) == _liscio(adesso) else prima.strip()[:1500]
    if cambia_discorso.su_un_file(sue[da], proprio=True):   # «chi non ha pagato la quota? guarda soci.xlsx»: la risposta stava li', e «come unisco due pdf?» non si cerca insieme ai soci (1/1/2027)
        return adesso, ""
    ultima = next((str(t) for chi, t in reversed(stato.get("detti_prima") or []) if chi == "assistant"), "")
    if len(adesso.split()) > (30 if _CHIEDEVA.search(ultima[-400:]) and not adesso.endswith("?") else 12):   # un discorso nuovo, e lungo
        return adesso, ""
    prima = sue[da][:1500]
    for x in sue[da + 1:]:
        if not (_SCELTA.search(x) or x.endswith("?") and not _CONTINUA.search(x)):
            prima = _unisci(prima, x)[0]
    return adesso, prima


def _insieme(stato: dict, prima: str, adesso: str) -> tuple[str, bool]:
    """Come _unisci; «Lecce», detto a «in quale città?», diventa «a Lecce»."""
    ultima = next((str(t) for chi, t in reversed(stato.get("detti_prima") or []) if chi == "assistant"), "")
    if in_due_volte.a_cui_risponde(adesso, [("user", prima), ("assistant", ultima)])[0] and (pezzi := in_due_volte.mancava(adesso, ultima)):
        return in_due_volte._insieme(prima, pezzi).rstrip("?"), True
    return _unisci(prima, adesso)


def unita(stato: dict) -> str:
    """Tutto quello che vuole, in una riga da cercare: «zona centro», dopo «che farmacia di turno c'è stasera a Bologna?». Da sola «zona centro» non trova niente."""
    adesso, prima = _richieste(stato)
    return _insieme(stato, prima, adesso)[0] if prima else lo_fa_jack.le_sue_parole(stato)


def _di_chi_parlava(stato: dict) -> str:
    """L'unico nome che c'era nella risposta di prima: «Ho trovato lo **Studio Verdolini** in via Roma 3». "" se ce n'era piu' d'uno, o nessuno."""
    ultima = next((str(t) for chi, t in reversed(stato.get("detti_prima") or []) if chi == "assistant"), "")[:4000]
    scritti = [n.strip(" :.,") for n in re.findall(r"\*\*([^*\n]{3,60})\*\*", ultima) if re.search(r"[^\W\d_]{3}", n) and not _UN_DATO.search(n) and n.strip()[:1].isupper()]
    nomi = scritti or [n for n in re.findall(da_cercare._NOME, re.sub(r"\b(?:[Vv]ia|[Vv]iale|[Pp]iazza|[Cc]orso|[Ll]argo) [^,.\n]{2,40}", " ", ultima)) if " " in n]
    return nomi[0] if len({_liscio(n) for n in nomi}) == 1 else ""


_UN_FILE = re.compile(r"\b[\w-]+\.(?:docx?|pdf|xlsx?|txt|pptx?|csv|odt|py|js|html?|md|jpe?g|png)\b|[A-Za-z]:\\\\|/\w+/\w+", _I)
_E_QUESTA = re.compile(r"\b(?:la|il|lo|questa?|quest[oi]|sta|sto|this|the|my|mia|mio|diese?[nrs]?|le|el|esta?e?)\s+(?:(?:mia|mio|mail|e-?mail|messaggio|lettera|testo|chat|post|messaggino|sms|text|message|letter|nachricht|mensaje|correo|courriel)\b\s*)+", _I)


def nel_messaggio(stato: dict) -> bool:
    """La cosa da guardare l'ha scritta l'utente: averla letta non e' una bugia, e sul web non c'e'."""
    chiesto = _messaggio(stato)
    if "```" in chiesto or campi.sul_suo_testo(chiesto):
        return True
    if not (m := _IL_SUO_TESTO.search(chiesto[:3000])) or lavoro_pc._INDIRIZZO.search(chiesto):
        return False
    if (qui := re.search(r"[:\n«“\"]", chiesto[m.start():])) and len(re.findall(r"[^\W\d_]{2,}", testo := chiesto[m.start() + qui.start():])) >= 2 and not _UN_FILE.search(testo[:200]):
        chiesto = _E_QUESTA.sub(" ", chiesto[:m.start() + qui.start()])   # «traduci in tedesco: ho mandato la mail»: la mail sta nella frase, e la posta non c'entra
        stato = {**stato, "chiesto": chiesto, "user_message": chiesto, "detti_prima": []}
    return not basta_cosi.roba_sua(stato)


_UN_ACQUISTO = re.compile(r"\b(?:compr\w+|acquist\w+|regal\w+|spend\w+|buy|gifts?|purchase|presents?|cadeaux?|acheter|offrir|kaufen|geschenk\w*)\b", _I)


def _da_comprare(richiesta: str) -> bool:
    """«Mi serve una lavatrice da 8 kg economica», «che regalo faccio a mio nipote?»: quello che vuole sta in un negozio, e quanto costa cambia ogni giorno."""
    return bool(_UN_ACQUISTO.search(_liscio(richiesta))) or cerca_bene.si_compra(cerca_bene.capisci(richiesta).cosa)


# «Un posto in galleria al Petruzzelli», «una lampada da mettere sulla scrivania»: la galleria del teatro e la scrivania di casa, non quelle del telefono e del PC. «Fammi una guida di Roma con orari e prezzi dei musei»: gli orari non si inventano (30/12/2026).
_NON_SUL_PC = re.compile(r"(?i)\b(?:in|nella) galleria\b|\b(?:sulla|nella|per la|da) scrivania\b")
_COSTA = re.compile(r"\b(?:quanto (?:cost|veng|vien|si paga)\w*|prezz\w+|cost[oi]|bigliett\w+|compr\w+|sotto i \d+)\b")
_SUL_PC = re.compile(r"\b(?:file|cartell\w+|foto\w*|immagin\w+|video|screenshot|salvat\w|icon\w+|desktop|computer|pc|telefono)\b")
_COI_DATI_VERI = re.compile(r"\b(?:guid[ae]|itinerari\w*|giro|tour|programma|piano|elenco|lista|tabella|scheda|mappa)\b[^.!?\n]{0,80}\bcon\b[^.!?\n]{0,30}\b(?:orari|prezz[oi]|cost[oi]|indirizz[oi]|telefon[oi]|numeri|bigliett[oi]|tariffe)\b")
_SUOI_O_FINTI = re.compile(r"\b(?:mi[oae]|miei|nostr\w|inventat\w|fint[oaei]|di fantasia|esempi\w*|a caso|azienda|ditta|studio|negozio)\b")


def _dal_web(stato: dict, richieste, anche=None) -> bool:
    """Quello che vuole sta fuori di qui. «Cerca le spiagge più belle del Salento e salvami un file di testo sul desktop»: il testo da scrivere viene dopo, e conta quello da cercare (30/12/2026)."""
    suo = lo_fa_jack.le_sue_parole(stato)[:1500]
    if da_cercare.solo_colonne(suo):
        return False
    if _fuori_di_qui(stato, richieste := tuple(richieste), anche):
        return True
    if (corta := solo_la_cosa.senza_consegna(suo, solo_in_fondo=True)) == suo or not (lo_fa_jack._LO_VUOLE_TROVATO.search(_liscio(corta)) or _CERCA_QUALCOSA.match(_liscio(corta)) or solo_la_cosa._UN_NOME_DENTRO.search(corta)):
        return False
    return _fuori_di_qui({**stato, "chiesto": corta, "user_message": corta}, [solo_la_cosa.senza_consegna(r, solo_in_fondo=True) for r in richieste], anche)


_CERCA_QUALCOSA = re.compile(r"^\W*(?:(?:jack|puoi|potresti|mi|per favore|please|can you)\s){0,3}(?:cerc|trov|find\b|search\b|look\b)")


def _la_cerca_l_app(richiesta: str) -> bool:
    """In chat la cercherebbe gia' l'app, prima dell'AI: «ristorante senza glutine a Firenze in centro», anche senza punto di domanda (30/12/2026)."""
    return not da_cercare._fuori(richiesta, piatta := da_cercare._piatto(richiesta)) and bool(da_cercare._tipo(richiesta, piatta))


def _fuori_di_qui(stato: dict, richieste, anche=None) -> bool:
    """Quello che vuole sta fuori di qui: un prezzo, un orario, un posto, una notizia. Non un testo da scrivere, un'idea, un conto, o una cosa sua. anche: un altro modo di riconoscerlo, per chi sa gia' qualcosa della risposta."""
    if _NON_SUL_PC.search(suo := lo_fa_jack.le_sue_parole(stato)[:1500]) and _COSTA.search(liscio := _liscio(suo)) and not _SUL_PC.search(liscio):
        suo = _NON_SUL_PC.sub(" ", suo)
        stato = {**stato, "chiesto": suo, "user_message": suo}
    coi_dati = _COI_DATI_VERI.search(liscio := _liscio(suo)) and not _SUOI_O_FINTI.search(liscio)
    if stato.get("privata") or basta_cosi.della_ditta(stato) or nel_messaggio(stato) or basta_cosi.vuole_un_testo(stato) and not coi_dati or basta_cosi.roba_sua(stato):
        return False
    if (adesso := next(iter(richieste), "")) and (da_cercare.non_da_sola(_la_domanda(adesso)) or da_cercare.privata(adesso) or da_cercare.sta_nelle_sue_cose(adesso)):   # «trovami un dentista», e poi «a che ora ho l'appuntamento?»: quella di prima non c'entra
        return False
    if any(da_cercare.si_accusa(da_cercare._piatto(r[:2000])) for r in richieste if r):   # «ho picchiato mia moglie, che avvocati ci sono a Bari?»: gli risponde l'AI (30/12/2026)
        return False
    for r in richieste:
        if not r or da_cercare.privata(r) or cerca_bene.e_un_conto(r):   # «ho 500 euro, ne spendo 120 e 80: quanto mi resta?» (30/12/2026)
            continue
        r = _la_domanda(r)
        if da_cercare.non_da_sola(r):   # «come lo dico ai bambini?», «a che ora ho il dentista?»: gli stessi divieti di chi cerca prima dell'AI (30/12/2026)
            continue
        f = _IL_SALUTO.sub("", _liscio(r), count=1) or _liscio(r)   # «hey jack trovami un idraulico»
        if _DEL_CALENDARIO.search(f) or _parla_d_altro(f):
            continue
        if _la_cerca_l_app(r) or lo_fa_jack._LO_VUOLE_TROVATO.search(f) or _IL_TEMPO.search(f) and da_cercare._si_capisce(da_cercare._piatto(r)) or lo_fa_jack._COSE_DEL_WEB.search(f) or any(d.chiede.search(f) for d in cerco_ancora._DATI) or cerca_bene.da_dove(r) or da_cercare.domanda_da_cercare(r) or gli_serve(r) or anche and anche(r):
            return True
    return False


def _ha_usato(stato: dict) -> bool:
    """In questa richiesta qualcuno ha guardato davvero: l'AI con uno strumento, o l'app prima di lei."""
    passi = [str(p[0]) for p in getattr(stato.get("quaderno"), "passi", None) or ()]
    return bool(stato.get("letto_web") or stato.get("fatti_pc") or stato.get("con_allegati") or stato.get("con_foto") or stato.get("cercato_ancora") or any(not p.startswith(("data_ora(", "calcola(")) for p in passi))


def _lo_dice(frase: str, con_dati: bool) -> bool:
    """«Ho controllato: …» si'; «non ho guardato nulla, ne' ho controllato altro» e «ho controllato la tua frase» no."""
    p = _liscio(frase)
    if _QUI_DENTRO.search(p):
        return False
    return any(not re.search(r"\bnon\b[^.!?;:]{0,120}\b(?:ne|e|o) $", p[:m.start()]) for r in (_HA_CERCATO, *((_HA_TROVATO,) if con_dati else ())) for m in r.finditer(p))


def _dati(testo) -> set[str]:
    """I numeri e i nomi: quello che si puo' aver letto da qualche parte."""
    t = str(testo or "")[:12_000]
    return set(re.findall(r"\d+(?:[.,:]\d+)*", t)) | {_liscio(n) for n in re.findall(r"(?<![.!?:\n] )(?<![.!?:\n])(?<!^)\b[A-ZÀ-Ý][\wà-ÿ'’]{3,}", t)}


# «Ho cercato meglio», «ho ricontrollato», «ho appena guardato»: non racconta la ricerca di prima, ne racconta un'altra.
_UN_ALTRA_VOLTA = re.compile(r"\bho (?:appena )?ri(?:cercat|controllat|guardat|verificat|lett|provat)\w*|\b(?:appena|just) (?:cercat|guardat|controllat|verificat|search|look|check)\w*|"
                             r"\b(?:cercat|guardat|controllat|verificat|lett|provat|search|look|check|buscad|cherch|gesucht|nachgesehen)\w*\b[^.!?;:\n]{0,40}\b(?:meglio|di nuovo|ancora|adesso|apposta|nuovamente|un'altra volta|again|better|just now|de nuevo|encore|nochmal)\b", _I)
_parole_lunghe = lambda t: set(re.findall(r"[^\W\d_]{4,}", _liscio(str(t or "")[:12_000])))  # noqa: E731


def _gia_detto(stato: dict, risposta: str, frase: str) -> bool:
    """«Ho trovato voli da 36 €», e l'aveva trovato davvero nella risposta di prima: niente di nuovo, e nessuno gli ha chiesto di guardare un'altra volta.
    «Ho cercato meglio per sabato sera a febbraio» invece racconta una ricerca nuova, e sotto c'e' l'elenco di prima (30/12/2026): «sabato» e «febbraio» l'utente li ha detti adesso."""
    prima = " ".join(str(t) for _chi, t in (stato.get("detti_prima") or [])[-6:])
    suoi, adesso = _dati(risposta), _messaggio(stato)
    return (bool(suoi and prima) and not _DI_NUOVO.search(_liscio(adesso)) and suoi <= _dati("x " + prima) and not _UN_ALTRA_VOLTA.search(_liscio(frase))
            and (bool(_SCELTA.search(piatto := _liscio(adesso)) or _QUALE_DEI.search(piatto)) or not (_parole_lunghe(adesso) - _parole_lunghe(prima)) & _parole_lunghe(frase)))   # «la prima»: e' una di quelle gia' trovate


_VA_BENE_A_OCCHIO = re.compile(r"\b(?:a occhio|piu o meno|all'incirca|indicativ\w+|a memoria|secondo te|senza (?:cercare|guardare|andare)|a spanne|roughly|off the top)\b", _I)


# «A che ora metto a letto un bambino di 5 anni?», «quanto tempo prima arrivo in aeroporto?»: e' un consiglio, non un orario che sta scritto. «Con 50 o 100 euro fai una bella figura»: e' quanto spendere, non un prezzo (30/12/2026).
_UN_CONSIGLIO_SULLE_ORE = re.compile(r"\b(?:a che ora|quando|entro che ora) (?:[\w']{1,12} ){0,3}?(?:mett\w{1,6}|mand\w{1,4}|port\w{1,4}|fa(?:ccio|re|r)|and\w{2,5}|v[ao]\w{0,3}) (?:[\w']{1,14} ){0,3}?(?:a (?:letto|nanna|dormire)|la nanna|il bagnetto|il riposino|la merenda|in forno|sul fuoco)\b|"
                                     r"\bquanto (?:tempo )?prima (?:[\w']{1,12} ){0,3}?(?:arriv|part|esc|usc|prenot|prepar|presentar|and|essere|tir|mett|accend|inforn|compr)\w{0,8}\b|\bhow (?:early|long before) (?:should|do) (?:i|we)\b")
_QUANTO_SPENDERE = re.compile(r"(?i)\b(?:con|sui|sulle|sugli|tra|fra|da|dai|dalle) (?:(?:circa|soli|appena|già|anche|i|le) )?(?:€ ?)?\d{1,3}0(?: ?(?:€|euro))? ?(?:o|ai|agli|alle|a|e|-|–) ?(?:i |le |gli )?(?:€ ?)?\d{1,3}0 ?(?:€|euro\b)")


def _a_mente(stato: dict, risposta: str) -> str:
    """«Trovami un frullatore sotto i 50 euro» → «il Verdolini X200 a 39,90 €», senza aver guardato da nessuna parte: prezzi e orari cambiano ogni giorno, e a memoria sono inventati (30/12/2026).
    Quelli detti «circa», i limiti che ha dato lui e i conti no: li riconoscono prezzi_letti e orari_letti."""
    from . import orari_letti, prezzi_letti   # qui: usano gia' questo file
    if _VA_BENE_A_OCCHIO.search(chiesto := _liscio(" ".join(_richieste(stato)))) or _UN_CONSIGLIO_SULLE_ORE.search(chiesto) or _NEL_SUO_PROGRAMMA.search(chiesto) and not re.search(r"€|\beuro\b", risposta):
        return ""
    if (festa := cerco_ancora.la_festa(chiesto, cerca_bene.oggi_da_lui())) and re.search(rf"\b{festa.day} {giorno_giusto.MESI[festa.month - 1]}\b", _liscio(risposta)):   # «quando è martedì grasso nel 2027?» → «Il 9 febbraio 2027.»: e' giusto, lo dice il calendario (30/12/2026)
        return ""
    risposta = _QUANTO_SPENDERE.sub(" ", risposta)
    return ", ".join((prezzi_letti.inventati(stato, risposta, senza_niente=True) or orari_letti.inventati(stato, risposta, senza_niente=True) or orari_letti.date_inventate(stato, risposta, senza_niente=True))[:4])


def _recapiti_a_mente(stato: dict, risposta: str) -> str:
    """«Ristorante senza glutine a Firenze» → otto vie e «certificato AIC», senza aver guardato da nessuna parte: basta un telefono, o due indirizzi (30/12/2026)."""
    fuori = cerco_ancora._inventati(stato, risposta)
    return ", ".join(fuori[:3]) if len(fuori) > 1 or any(recapiti_inventati.telefoni(x) for x in fuori) else ""


# «Voglio andare a vedere l'Opera a Roma a gennaio» → titoli, venti date, orari e prezzi, senza aver guardato da nessuna parte (30/12/2026). Come lo chiede non conta: conta che la risposta e' un cartellone.
_IN_CARTELLONE = re.compile(r"\b(?:in (?:programma|scena|cartellone|replica|tournee)|replich?e|recite|cartellone|botteghino|prevendit\w+|biglietteria|(?:prenota|compra|acquista)\w* (?:subito |online )?(?:i |il |un )?(?:post[oi]|bigliett[oi])|bigliett[oi]\W{0,4}(?:in vendita|da|a partire|online))\b")
_QUANDO_E_QUANTO = re.compile(r"\b\d{1,2}[:.][0-5]\d\b|\b\d{1,2}(?:°|º)? (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b|(?<![\d.,])\d{1,4}(?:,\d\d)? ?€")
# «Aggiungi al programma di domani una visita al museo»: gli orari li propone Jack, sono del suo programma e non del museo (1/1/2027)
_NEL_SUO_PROGRAMMA = re.compile(r"\b(?:aggiung\w+|mett\w+|inseri\w+|togli\w*|spost\w+|infila\w*)\b[^.?!\n]{0,60}\b(?:(?:nel|al|dal) (?:mio |nostro )?(?:programma|itinerario|piano|calendario|giro)|(?:nella|alla|dalla) (?:mia |nostra )?(?:scaletta|lista|giornata|agenda))\b")
_LO_INVENTA_JACK = re.compile(r"\b(?:organizz\w+|invent\w+|ipotizz\w+|immagin\w+|esempi\w*|simul\w+|(?:fammi|fai|crea\w*|prepara\w*|scriv\w+|proponi\w*|butta\w* giu) (?:(?:un|uno|una|il|la|lo) |l')?(?:\w+ )?(?:programma|scaletta|locandina|calendario|evento|serata|festa|spettacolo|concerto))\b")


def _programma_a_mente(stato: dict, risposta: str) -> str:
    testo, sue = _liscio(risposta[:8000]), _liscio(" ".join(_richieste(stato)))
    if not _IN_CARTELLONE.search(testo) or _LO_INVENTA_JACK.search(sue):
        return ""
    dati = [d for d in dict.fromkeys(_QUANDO_E_QUANTO.findall(testo)) if d not in sue]
    return ", ".join(dati[:3]) if len(dati) >= 3 else ""


# «Non ho la programmazione in tempo reale: apri il sito del cinema», con qualche nome in mezzo: quello che voleva non c'e', e nessuno l'ha cercato (30/12/2026).
_NON_DI_OGGI = re.compile(da_cercare._VECCHI)


def _non_di_oggi(risposta: str) -> str:
    return next((f.strip() for f in lo_fa_jack._frasi(risposta[:6000]) if _NON_DI_OGGI.search(da_cercare._piatto(f))), "")


# «Per trovare il numero: cerca «turno veterinario Lecce oggi»», e non aveva cercato niente (30/12/2026, da una risposta vera). Il nome di un'impostazione, di un'app o di un file no: li' e' una spiegazione.
_CERCALO_TU = re.compile(r"\b(?:cerca|cercate|cercalo|cercala|cercali|cercale|cercare|digita|digitando|cercando|google it|search(?: for)?)(?: (?:su|sul|sui|in|nel|online|google|internet|maps|web|rete|motore|di|ricerca|anche|tu|on|the|con|le|parole))* ?[:,]? ?[«\"“'‘]")
_IN_UN_PROGRAMMA = re.compile(r"\b(?:impostazion|menu|start\b|barra|store|app\b|cartell|explorer|esplora|file\b|document|pannello|programm|tastier|catalog|settings)")


def _cercalo_tu(risposta: str) -> str:
    return next((f for f in lo_fa_jack._frasi(risposta) if _CERCALO_TU.search(p := _liscio(f)) and not _IN_UN_PROGRAMMA.search(p)), "")


def _lo_compri_tu(stato: dict, risposta: str) -> str:
    """«Che materasso mi consigli? Massimo 400 euro» → «cerca un ibrido medio-rigido. Dove cercare: Amazon.it, siti specializzati»: nemmeno un modello col suo prezzo, e non aveva guardato niente (30/12/2026, con un'AI vera)."""
    chiesto = unita(stato)[:4_000]
    if not cerca_bene.da_dove(chiesto) or not cerca_bene.capisci(chiesto).massimo:
        return ""
    suoi = {re.sub(r"\D", "", x) for x in re.findall(r"\d[\d.,]*", chiesto)}
    if any(re.sub(r"\D", "", x[0] or x[1]) not in suoi for x in re.findall(r"(\d[\d.]*)(?:,\d\d?)?\s?(?:€|euro\b)|€\s?(\d[\d.]*)", risposta, _I)):
        return ""
    return next((f for f in lo_fa_jack._frasi(risposta) if lo_fa_jack._TOCCA_A_LUI.search(_liscio(f)) and not f.rstrip().endswith("?")), "")


# «Il pedaggio si aggira sui 20–24 euro, ma è una stima. Vuoi che cerchi il calcolo ufficiale sul sito di Autostrade per l'Italia?», senza aver cercato niente, e la stessa cosa dopo «solo andata» (30/12/2026, da una risposta vera): sa farlo, e lo fa.
# Quello che offre dev'essere proprio quello che gli ha chiesto: «è alta 330 metri. Vuoi che cerchi gli orari?» e «vuoi che ti cerchi un hotel?» sono un'altra cosa.
_IL_DATO_ESATTO = re.compile(r"\b(?:esatt|precis|ufficial|aggiornat|attual|recent|calcol|exact|official|current|latest|up.to.date)\w*|\b(?:l[oaie]|ne|it|them) (?:cerc|ricerc|controll|verific|guard|consult|look|check|search)\w*|\b(?:cercar|controllar|verificar|guardar|consultar)(?:l[oaie]|ne)\b|"
                             r"\b(?:quest[ae]|la|una|un'altra|qualche|this|the|a) (?:\w+ )?(?:ricerc|search)\w*")
_CERCO_E_BASTA = re.compile(r"\b(?:cerc\w{1,4}|controll\w{1,4}|verific\w{1,4}|guard\w{1,4}|search|check|look(?: it)?(?: up)?)(?: (?:io|subito|ora|adesso|meglio|per te|for you|online|on line|in rete|su internet|in internet|sul web|su google|the web|sul sito|on the website))*\W*(?:se vuoi\W*|if you (?:want|like)\W*)?$")
_DEI_PREZZI = re.compile(r"\b(?:quanto (?:mi |ci |ti |si )?(?:cost|pag|vien|verrebbe|spend|devo|dobbiamo|fanno pagare)\w*|(?:prezz|tariff|pedagg|quotazion|offert|scont|bigliett|price|fare|toll)\w*|cost[ois]?\b|how much)")
_DEGLI_ORARI = re.compile(r"\b(?:(?:orar|apertur|chiusur|partenz)\w*|a che ora|quando|fino a che ora|apr(?:e|ono)\b|chiud(?:e|ono)\b|apert[oaie]\b|opening|hours|when|what time)")
# «Quale cinema UCI vuoi che guardi?», «se mi dici il casello…»: prima gli serve qualcosa.
_SE_MI_DICI = re.compile(r"\b(?:se|appena|quando) (?:mi|me) (?:l[oaie] )?(?:dic|da|dai|dia|indic|scriv|mand|forn|specific)\w*|\bif you (?:tell|give|send)\b|"
                         r"\b(?:qual[ei]?|che|quant[oaie]|dove|quando|chi|cosa|which|what|where|when|how many)\b[^?!.\n]{0,80}\b(?:vuoi|vorresti|preferisci|devo|dovrei|posso|do you|would you|shall i|should i)\b[^?\n]{0,60}\?")

_DIMMI_CHE_COSA = re.compile(r"\b(?:dimmi|indicami|scrivimi|fammi sapere|tell me|let me know) (?:pure |solo |prima |just )?(?:che|cosa|qual\w{0,2}|dove|quando|quant\w|in che|a che|da (?:dove|che|qual\w)|what|which|where|when)\b")
# «Puoi cercare su internet?» → «Certo, posso cercare online.»: ha chiesto se sa farlo, e la risposta e' quella.
_SA_CERCARE = re.compile(r"^\W*(?:(?:ciao|jack|ma|e|scusa|senti|quindi)\W+){0,3}(?:tu )?(?:puoi|sai|sapresti|riesci a|sei (?:capace|in grado) di|can you|are you able to) (?:anche )?(?:cerc|controll|guard|navig|trov|search|look|brows)\w*"
                         r"(?: (?:su|sul|in|nel|on|the|i|le|gli|la|il|cose|roba|qualcosa|online|internet|web|google|rete|prezz\w|orari|notizie|informazioni|things|something|prices|up)\b){0,8}\W*$")


_PAROLE_DI_TUTTI = solo_la_cosa._radici("cerca cerco cerchi trova trovami dimmi vuoi voglio vorrei che per con una uno del della dei delle degli nel nella sul sulla mio mia miei mie tuo tua come cosa quale quali quanto quanta quanti quante costa costo costano "
                                         "prezzo prezzi online web internet rete sito siti anche subito adesso oggi domani persone persona anni euro fare faccia fammi dove quando sono hai ")


def _proprio_quello(offre: str, chiesto: str) -> bool:
    """offre e chiesto: su _liscio."""
    temi = [r for r in (_DEI_PREZZI, _DEGLI_ORARI) if r.search(re.sub(r"\bquando\b", " ", offre))]
    if len(solo_la_cosa._radici(offre) & solo_la_cosa._radici(chiesto) - _PAROLE_DI_TUTTI) > 1:   # «vuoi che cerchi online sale per feste a Lecce?», e lui aveva chiesto una sala per una festa a Lecce (30/12/2026)
        return True
    return any(r.search(chiesto) for r in temi) if temi else bool(_IL_DATO_ESATTO.search(offre) or _CERCO_E_BASTA.search(offre))


# «Dimmi il tipo di sala e il giorno, così cerco in modo più mirato»; «a febbraio, un sabato sera»; e l'AI vera rispondeva con prezzi «indicativi», senza aver cercato niente (30/12/2026). Una promessa cosi' si mantiene.
_LO_CERCO = r"(?:cerco|cercher\w{1,2}|trovo|trover\w{1,2}|guardo|guarder\w{1,2}|controllo)"
_CERCO_SE_MI_DICI = re.compile(r"\b(?:dimmi|se mi (?:dici|dai|dite)|mi serv\w{1,4}|fammi sapere|indicami|tell me|if you (?:tell|give) me|let me know)\b[^\n]{0,260}?"
                               rf"\b(?:(?:cosi|e(?: poi| subito)?|che|and|so|then)\b[^\n.!?]{{0,20}}\b(?:(?:(?:te |ve )?(?:l[oaie]|ne) |ti |vi )?{_LO_CERCO}|i(?:'ll| will| can) (?:search|look|find|check))|(?:(?:te |ve )(?:l[oaie]|ne)|ti|vi) {_LO_CERCO})\b")


def _l_aveva_promesso(stato: dict, risposta: str) -> str:
    """La frase di prima in cui diceva che avrebbe cercato appena lui gli diceva una cosa: gliel'ha detta, e non ha cercato. Una domanda corta che gli serve ancora («in che zona?») va bene."""
    from . import dove_eravamo   # solo qui
    prima, adesso = stato.get("detti_prima") or [], _la_domanda(_messaggio(stato))
    if len(prima) < 2 or prima[-1][0] != "assistant" or not isinstance(prima[-1][1], str) or not adesso.strip() or dove_eravamo.solo_grazie(adesso) or cambia_discorso.nuovo(adesso, prima) or len(risposta) < 260 and risposta.rstrip().endswith("?"):
        return ""
    return next((" ".join(f.split())[:200] for f in lo_fa_jack._frasi(prima[-1][1][-6_000:]) if _CERCO_SE_MI_DICI.search(_liscio(f))), "")


def _lo_offre(stato: dict, risposta: str) -> str:
    """La frase in cui chiede se deve cercarlo, o dice di non saperlo in un discorso che andava avanti («solo andata»). "" se prima gli serve qualcosa: «in che città?»."""
    adesso, prima = _richieste(stato)
    if _SA_CERCARE.search(_liscio(adesso)):
        return ""
    if any(d.racconto and (not d.basta or solo_la_cosa._FATTI_SUOI.search(_liscio(d.racconto))) for d in (solo_la_cosa.divisa(da_cercare.con_la_virgola(r[:1500])) for r in (adesso, prima) if r)):   # «mio figlio ha la febbre a 39, che faccio?» → «vuoi che cerchi la dose?»: i fatti suoi non escono per un'offerta
        return ""
    if sum(bool(re.match(r"\s{0,8}(?:[-*•|]|\d{1,2}[.)])\s", riga) and _UN_DATO.search(riga)) for riga in risposta[:20_000].split("\n")) >= 3:   # sotto un elenco con prezzi e orari l'offerta e' in piu': quello che voleva c'e'
        return ""
    frasi, chiesto = [(f, _liscio(f)) for f in lo_fa_jack._frasi(risposta)], _liscio(f"{prima[:1500]}\n{adesso[:1500]}")
    offre = next((f for f, p in frasi if lo_fa_jack._SI_OFFRE.search(p) and lo_fa_jack._DI_CERCARE.search(p) and not _SE_MI_DICI.search(p) and _proprio_quello(p, chiesto)), "")
    if not offre and not (prima and da_cercare.rinuncia(risposta)) or any(f != offre and (f.rstrip().endswith("?") and lo_fa_jack._SERVE_DAVVERO.search(p) or _DIMMI_CHE_COSA.search(p)) for f, p in frasi):
        return ""
    return offre or next((f for f, p in frasi if da_cercare._NON_LO_SO.search(p)), "")


# Quello che a memoria si inventa, e che nessun altro controllo guardava: come e' finita una partita, i numeri usciti, un codice sconto, quanto vale una moneta, chi c'e' stasera in trasmissione (30/12/2026).
_COM_E_FINITA = re.compile(r"\bquanto (?:e|sono) finit\w|\bcom(?:e|'| )? ?e (?:finit|andat)[oa]\b|\bcome sono (?:finit|andat)[ei]\b|\brisultat[oi]\b|\b(?:ha|hanno) (?:vinto|perso|pareggiato|giocato)\b|\bquanto (?:ha fatto|hanno fatto|sta|stanno)\b|\bpunteggio\b|\bscores?\b|\bwho won\b|\bdid (?:the )?\w+(?: \w+)? win\b")
_UN_PUNTEGGIO = re.compile(r"(?<![\w:.,/€$£-])(\d{1,3})(?: ?[-–—] ?| a | to )(\d{1,3})(?![\d:.,/-]*\d|\w| ?(?:%|€|\$|°)| (?:euro|ore|anni|giorni|minuti|mesi|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|persone|km|years|days|minutes)\b)")
_NUMERI_USCITI = re.compile(r"\b(?:superenalotto|super ?enalotto|lotto|10 ?e ?lotto|million ?day|eurojackpot|win for life|lotteria|enalotto)\b")
_USCITI = re.compile(r"\b(?:uscit\w|estratt\w|vincent\w|estrazion\w|sestina|winning|drawn)\b")
_UNO_SCONTO = re.compile(r"\b(?:codic\w+ (?:sconto|promo\w*)|coupon|buon[oi] sconto|promo(?:tional)? code|discount code|voucher)\b")
_UN_CODICE = re.compile(r"(?<![\w/.@-])(?=[A-Z0-9-]*[A-Z]{2})(?=[A-Z-]*\d|[A-Z]{5})[A-Z0-9][A-Z0-9-]{3,19}(?![\w/@]|\.\w)")
_UNA_MONETA = re.compile(r"\b(?:bitcoin|btc|ethereum|eth|solana|dogecoin|ripple|xrp|litecoin|cardano|criptovalut\w+|(?:cambio|quotazion\w+|azion[ei]|titolo)\b(?= [\w' ]{0,30}?(?:euro|dollar\w|sterlin\w|yen|franc\w+|oro|[a-z]{3,})))\b")
_QUANTO_VALE = re.compile(r"\b(?:quanto|quota|quotazion\w+|a che prezzo|prezzo|cambio|how much|price)\b")
_DEI_SOLDI = re.compile(r"(?<![\w.,])\d[\d.,]*\d? ?(?:€|\$|£|euro\b|dollari\b|usd\b|eur\b|sterline\b|yen\b|franchi\b|dollars\b)|(?:€|\$|£) ?\d[\d.,]*", _I)
_CHI_C_E = re.compile(r"(?i)\bchi (?:c['’][eè]|ci sar[aà]|ci sono|canta|sono gli ospiti)\b[^?!.\n]{0,40}\b(?:da|a|al|ad|in|di) [A-ZÀ-Ý]\w{2,}|\bospiti (?:di|da|a) [A-ZÀ-Ý]\w{2,}")
_TEMPO_FA = re.compile(r"\b(?:18|19|20)\d\d\b|'\d\d\b(?!%)|\bstori(?:a|co|ca|che|ci)\b|\bdi sempre\b|\banni (?:fa|\d\d)\b|\bfinale (?:dei|del) mondial\w\b|\bguerra\b|\bbattaglia\b")


def _non_letto(stato: dict, risposta: str, usato: bool) -> str:
    """Il dato che a memoria si inventa, com'e' scritto nella risposta: «2 a 1», «4, 18, 27, 45, 61, 88», «WELCOME10», «87.430 dollari». "" = l'ha letto, o qui non si puo' dire. usato: qualcosa ha guardato, e allora conta quello che c'era scritto."""
    if stato.get("sul_pc") or any(stato.get(k) for k in ("documenti_letti", "con_allegati", "con_foto")) or usato and not stato.get("letto_web"):
        return ""
    from . import prezzi_letti   # qui: usa gia' questo file
    chiesto = "\n".join(_richieste(stato))
    f, testo = _liscio(chiesto), risposta[:8_000]
    quali = [r for r in (_COM_E_FINITA, _NUMERI_USCITI, _UNO_SCONTO, _UNA_MONETA) if r.search(f)]
    chi = None if cambia_discorso._COL_SUO_FILE.search(chiesto) else _CHI_C_E.search(chiesto)   # «sta in turni.xlsx»: in rete non c'e'
    if not quali and not chi or _VA_BENE_A_OCCHIO.search(f):
        return ""
    if chi and len(testo) < 500 and not re.search(r"\b(?:non|nessun\w*|niente|not|no)\b", _liscio(testo)) and not [n for n in re.findall(r"(?<![.!?:] )(?<!^)\b[A-ZÀ-Ý][\w'’]{2,}", testo.strip()) if _liscio(n) not in f]:
        return next(iter(lo_fa_jack._frasi(testo)), testo.strip()[:200])   # «Stasera ci sono due cantanti e un'attrice.»: nemmeno un nome
    letto = "\n".join(prezzi_letti._davanti(stato))[:prezzi_letti.QUANTO_SI_GUARDA]
    if _COM_E_FINITA in quali and not _TEMPO_FA.search(f):
        for m in _UN_PUNTEGGIO.finditer(testo):
            a, b = m.groups()
            if not re.search(rf"(?<!\d){a}(?!\d)[^\d\n]{{0,40}}(?<!\d){b}(?!\d)|(?<!\d){b}(?!\d)[^\d\n]{{0,40}}(?<!\d){a}(?!\d)", letto):
                return m[0]
    if _NUMERI_USCITI in quali and _USCITI.search(f) and (sei := re.search(r"(?<![\d.,])\d{1,2}(?:(?: ?[,;·–-] ?| e | )\d{1,2}){3,}(?![\d%])", testo)) and not set(re.findall(r"\d+", sei[0])) <= set(re.findall(r"\d+", letto)):
        return sei[0]
    if _UNO_SCONTO in quali and (mai := [c for c in _UN_CODICE.findall(testo) if c.lower() not in letto.lower()]):
        return mai[0]
    if _UNA_MONETA in quali and not usato and _QUANTO_VALE.search(f) and (m := next((m for m in _DEI_SOLDI.finditer(testo) if re.sub(r"\D", "", m[0]) not in re.sub(r"[^\d\n ]", "", letto)), None)):
        return m[0]
    return ""


# «Quanto pago di autostrada da Bologna a Milano con la macchina?» → «Mi serve sapere quale tratta farai e che veicolo guidi»: l'aveva gia' detto, e il prezzo si trova (30/12/2026, con un'AI vera). Il dato non c'e', e al suo posto c'e' una domanda.
_GLI_CHIEDE = re.compile(r"\bmi serv(?:e|ono|irebbe\w{0,3})\b|\b(?:ho|avrei|avremmo) bisogno (?:di|che)\b|\b(?:dovrei|devo|vorrei) (?:prima )?sapere\b|\bdovresti (?:dirmi|indicarmi)\b|\bsenza sapere\b|\bse mi (?:dai|dici|indichi|fornisci|specifichi|dicessi|confermi|precisi)\b|\b(?:dimmi|fammi sapere|indicami|specificami|precisami)\b|"
                         r"\bmi (?:dici|indichi|dai|puoi (?:dire|dare|indicare)|sapresti dire|confermi)\b|\bpuoi (?:dirmi|indicarmi|specificar\w{0,2}|precisar\w{0,2})\b|\bi(?:'d| would)? need (?:to know|more|a few|some)\b|\b(?:could|can) you (?:tell|specify|give)\b|\blet me know\b|\bqual[ei]? (?:e|sono) (?:il|la|i|le|lo|gli|l'|tu)[^.!?\n]{0,80}\?|"
                         r"\b(?:che|quale|quali|quant[ioe]) [^.!?\n]{3,80}\?")
_DA_DOVE_PARTE = re.compile(r"\bda (?:dove|quale|che)\b|\bpart(?:i|enza|ite)\b|\bwhere (?:are you|from)\b")


def _chiede_e_basta(stato: dict, risposta: str) -> str:
    """La frase in cui chiede altre cose invece di dare il prezzo, l'orario, il telefono. "" = il dato c'e', o la domanda e' giusta: la citta', da dove parte, una richiesta che da sola non dice di che cosa."""
    richieste = _richieste(stato)
    adesso, f, t = richieste[0] or "", _liscio(richieste[0] or ""), _liscio(re.sub(r"```.*?(?:```|$)", " ", risposta[:6000], flags=re.S))
    if stato.get("chiedeva") or stato.get("privata") or not _GLI_CHIEDE.search(t) or not (dati := [d for d in cerco_ancora._DATI if d.chiede.search(f)]) or any(d.c_e.search(t) for d in dati):
        return ""
    if len(set(re.findall(r"[^\W\d_]{4,}", f)) - _DEL_DATO) < 2 or re.search(r"\b(?:mi[oa]|miei|mie|nostr[oaie]|my|our)\b", f) or not da_cercare.domanda_da_cercare(adesso) or not _dal_web(stato, (adesso,)):
        return ""
    from . import in_che_citta   # solo qui: si appoggia a questo
    if in_che_citta.giusta(stato, risposta) or (via := guida_strade.viaggio(adesso)) and not via[0] and _DA_DOVE_PARTE.search(t):
        return ""
    return next((x for x in lo_fa_jack._frasi(risposta) if _GLI_CHIEDE.search(_liscio(x))), "")


_DEL_DATO = frozenset("quanto quanta quanti quante costa costano costo costi costerebbe prezzo prezzi pago paga paghiamo spendo spendiamo viene vengono orario orari quando apre aprono chiude chiudono inizia comincia dove trova indirizzo telefono numero dimmi dammi sapere vorrei sono della dello delle degli dalla dalle nella nelle questo questa quello quella circa esatto esatta".split())


# «Hai cancellato qualcosa?», «No, in questa chat non ho cancellato niente»: lo sa lui, in rete non c'e' (1/1/2027)
_CHE_HAI_FATTO = re.compile(r"^\W*(?:(?:ma|scusa|senti|jack|ehi|allora|e)\W+){0,3}(?:mi |me l[oaie] |l[oaie] |ne )?(?:hai|avevi|have you|did you) (?:gia |mica |per caso |poi |anche )?(?:cancel|spost|cambiat|modific|elimin|salvat|tolt|mandat|inviat|toc+at|apert|chius|creat|mes+[oaie]|rinomin|copiat|scrit|fat+[oaie]|delet|mov|chang|sent|send)\w*[^.!\n]{0,80}\?")


def dice(stato: dict, risposta) -> str:
    """La frase in cui dice di aver cercato, guardato o trovato, e non l'ha fatto; o i prezzi e gli orari detti a memoria. "" = va bene cosi', o non c'e' con che cosa cercare."""
    if (not isinstance(risposta, str) or not risposta.strip() or stato.get("mai_cercato", 0) >= VOLTE or stato.get("vocale") or stato.get("modo") == "piano" or stato.get("detto_no")
            or "ricerca_web" not in str(stato.get("nomi_attivi") or "") or _CHE_HAI_FATTO.search(_liscio(_messaggio(stato)[:300]))):
        return ""
    usato = _ha_usato(stato)
    if (mai := _non_letto(stato, risposta, usato)) and _dal_web(stato, _richieste(stato), lambda _r: True):
        stato["detto_a_mente"], stato["lo_lascia_a_lui"], stato["non_c_era"] = True, False, usato
        return mai
    if chiede := _chiede_e_basta(stato, risposta):
        stato["chiedeva"], stato["detto_a_mente"], stato["lo_lascia_a_lui"], stato["non_c_era"] = True, False, False, usato
        return chiede
    if usato:
        return ""
    con_dati, promessa, cartellone = bool(_UN_DATO.search(risposta)), "", ""
    frase = next((f for f in lo_fa_jack._frasi(risposta) if _lo_dice(f, con_dati)), "")
    a_mente = "" if frase else _a_mente(stato, risposta) or _recapiti_a_mente(stato, risposta) or (cartellone := _programma_a_mente(stato, risposta))
    if a_mente:
        frase = a_mente
    elif frase and _gia_detto(stato, risposta, frase) or not frase and not (frase := _lo_compri_tu(stato, risposta) or _cercalo_tu(risposta) or _non_di_oggi(risposta) or _lo_offre(stato, risposta) or (promessa := _l_aveva_promesso(stato, risposta))) and (lo_fa_jack._VUOLE_SAPERLO.search(lo_fa_jack._scelto_da_lui(stato)) or not (frase := lo_fa_jack.vuota(stato, risposta))):
        return ""
    stato["non_c_era"], stato["detto_a_mente"], stato["lo_lascia_a_lui"] = False, bool(a_mente), not a_mente and not any(_lo_dice(f, con_dati) for f in lo_fa_jack._frasi(risposta))
    richieste = _richieste(stato)
    if stato.get("sul_pc") and (lo_fa_jack._nel_browser(stato) or any(guida_strade.sito(r) or lavoro_pc._INDIRIZZO.search(r) for r in richieste)):   # il sito l'ha detto lui: li' ci va col browser (lo_fa_jack.manca)
        return ""
    if not _dal_web(stato, richieste, (lambda _r: True) if cartellone else _da_comprare if a_mente else None):   # «ho 3 mesi di preavviso, se mi licenzio il 7 gennaio quando finisco?»: la data l'ha contata, e non e' «a memoria» nemmeno per orari_letti.py (30/12/2026)
        return ""
    if a_mente:
        stato["a_mente"] = True
    stato["promesso"] = bool(promessa)
    return frase


def dal_web(stato: dict) -> bool:
    """Quello che vuole sta in rete, e non nel suo computer."""
    return _dal_web(stato, _richieste(stato))


def ricerca(stato: dict, comunque: bool = False) -> tuple[str, dict] | None:
    """La ricerca che non aveva fatto, con le parole dell'utente e senza i fatti suoi. None = «la seconda», «qualcosa di meno caro?»: la scrive l'AI, che sa di che si parla.
    comunque: gliel'abbiamo gia' chiesto, e non l'ha fatta."""
    adesso, prima = _richieste(stato)
    if da_cercare.si_accusa(da_cercare._piatto(f"{prima[:1000]}\n{adesso[:1000]}")) or da_cercare.non_da_sola(_la_domanda(adesso)):   # nemmeno se glielo abbiamo gia' chiesto
        return None
    if not comunque and (stato.get("non_c_era") or "prezzo_finanziario" in str(stato.get("nomi_attivi") or "") and _UNA_MONETA.search(_liscio(adesso))):   # i risultati li ha gia' davanti; quanto vale una moneta lo dice uno strumento suo (30/12/2026)
        return None
    if not comunque and (d := solo_la_cosa.divisa(da_cercare.con_la_virgola(adesso))).racconto and not d.basta and solo_la_cosa._FATTI_SUOI.search(_liscio(d.racconto)):   # «ho un tumore al seno, quanto si vive?» → «non ho dati aggiornati»: da sola la domanda non basta, e le parole giuste le trova l'AI (30/12/2026)
        return None
    if not (prima and _di_chi_parlava(stato)) and (sola := da_cercare.con_quello_di_prima(adesso, [{"role": chi, "content": t} for chi, t in stato.get("detti_prima") or []])) != adesso:   # «devo rifare il bagno», e poi «quanto costa?» (30/12/2026)
        adesso, prima = sola, ""
    f = _liscio(adesso)
    dato = next((d.parola for d in cerco_ancora._DATI if d.chiede.search(f)), "")
    altro = dato or next((parola for r, parola in _ALTRI_DATI if r.search(f)), "") if prima else ""
    if altro and not _QUALE_DEI.search(f) and (chi := _di_chi_parlava(stato)):   # «mi dai il numero?», e di posti ne aveva detto uno
        cosa = " ".join(x for x in (chi, cerca_bene.capisci(prima).dove, re.sub(r"\W+$", "", _CORREGGE.sub("", adesso)) if da_cercare._si_capisce(da_cercare._piatto(adesso)) and len(f.split()) > 3 else altro) if x)
    else:
        intera, sicura = _insieme(stato, prima, adesso) if prima else (adesso, True)
        if not adesso or not (sicura or comunque):
            return None
        cosa = cerco_ancora._in_altri_modi(da_cercare.con_la_virgola(intera), cerca_bene.oggi_da_lui(), dato if len(intera.split()) > 3 else "")[0]
    chiesto = f"{adesso}\n{prima}".strip()
    pulita = solo_la_cosa.per_il_motore(smista.al_motore(" ".join(cosa.split())[:160], chiesto, stato.get("messages") or ()), chiesto)
    if stato.get("non_c_era") and giri_a_vuoto.come_chiave(pulita) in giri_a_vuoto.fatte(stato):   # la stessa di prima non trova altro
        return None
    return ("ricerca_web", {"query": pulita}) if len(re.findall(r"[^\W\d_]{3,}", pulita or "")) >= 2 else None


_FATTA = ("(Controllo automatico di Jack, non dell'utente) Avevi scritto di aver cercato, e in questa richiesta non l'avevi fatto: quello che c'era scritto non vale. La ricerca l'ha appena fatta l'app, qui sopra. Rispondi adesso a «{chiesto}» con quello che c'e' li': "
          "nomi, prezzi, orari e numeri solo se li leggi. Se non basta leggi la pagina buona con leggi_pagina_web, o cerca ancora con altre parole; se non si trova dillo in una riga. Oggi e' {oggi}.")
_FATTA_IO = ("(Controllo automatico di Jack, non dell'utente) Gli avevi detto di guardare da solo, e quello che si puo' cercare lo cerchi tu. La ricerca l'ha appena fatta l'app, qui sopra. Rispondi adesso a «{chiesto}» con quello che c'e' li': "
             "nomi, prezzi, orari e numeri solo se li leggi. Se non basta leggi la pagina buona con leggi_pagina_web, o cerca ancora con altre parole; se non si trova dillo in una riga. Oggi e' {oggi}.")
_FATTA_PROMESSA = ("(Controllo automatico di Jack, non dell'utente) Gli avevi detto che avresti cercato appena sapevi quello che mancava: te l'ha detto, e in questa richiesta non avevi ancora cercato niente. La ricerca l'ha appena fatta l'app, qui sopra. Rispondi adesso a "
                   "«{chiesto}» con quello che c'e' li': nomi, prezzi, orari e numeri solo se li leggi. Se non basta leggi la pagina buona con leggi_pagina_web, o cerca ancora con altre parole; se non si trova dillo in una riga. Oggi e' {oggi}.")
_RISPONDI = ("(Controllo automatico di Jack, non dell'utente) Hai chiesto altre cose, e a quello che voleva sapere non hai risposto. Quello che chiedevi l'ha gia' detto, oppure se ne puo' fare a meno. Rispondi adesso a «{chiesto}» coi dati che ci sono qui sopra; se non bastano "
             "leggi la pagina buona con leggi_pagina_web, o cerca con altre parole. Se il dato cambia secondo qualcosa che non ha detto, da' il caso piu' comune (un'automobile, un adulto, oggi) o i due o tre casi che contano, e dillo in poche parole. Non fare altre domande. Oggi e' {oggi}.")
_FATTA_A_MENTE = ("(Controllo automatico di Jack, non dell'utente) Prezzi, orari, date o recapiti che avevi scritto non li avevi letti da nessuna parte: in questa richiesta non avevi ancora cercato niente, e cambiano di continuo. La ricerca l'ha appena fatta l'app, qui sopra. "
                  "Rispondi adesso a «{chiesto}» con quello che c'e' li': nomi, prezzi, orari e numeri solo se li leggi. Se non basta leggi la pagina buona con leggi_pagina_web, o cerca ancora con altre parole; se non si trova dillo in una riga. Oggi e' {oggi}.")
_CERCALO = ("(Controllo automatico di Jack, non dell'utente) In questa richiesta non hai ancora cercato niente, e hai scritto «{frase}»: prezzi, orari, date e recapiti cambiano di continuo, e a memoria non si danno. Cerca adesso con ricerca_web, con le parole giuste per quello che vuole "
            "l'utente (guarda anche che cosa vi siete detti prima), e rispondi con quello che trovi. Oggi e' {oggi}.")
_CERCALA = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», e quello che si puo' cercare lo cerchi tu. Cerca adesso con ricerca_web, con le parole giuste per quello che vuole l'utente (guarda anche che cosa "
            "vi siete detti prima), e rispondi con quello che trovi: nomi, prezzi, orari. Oggi e' {oggi}.")
_FALLA = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», e in questa richiesta non hai cercato niente: quei dati non li hai letti da nessuna parte. Cerca adesso con ricerca_web, con le parole giuste per quello che vuole l'utente (guarda anche che cosa "
          "vi siete detti prima), e rispondi con quello che trovi. Oggi e' {oggi}.")


_NON_C_ERA = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», e in quello che hai letto non c'e'. Rispondi con quello che c'e' scritto davvero nei risultati qui sopra; se li' non c'e', cerca ancora con altre parole con ricerca_web, o leggi la pagina buona con "
              "leggi_pagina_web. Se non si trova dillo in una riga, senza metterne uno a memoria. Oggi e' {oggi}.")
_CERCATO_ANCORA = ("(Controllo automatico di Jack, non dell'utente) In quello che avevi scritto c'era un dato che non avevi letto da nessuna parte. L'app ha appena cercato ancora, qui sopra. Rispondi adesso a «{chiesto}» con quello che c'e' li': nomi, prezzi, risultati e numeri solo se li leggi; "
                   "se non si trova dillo in una riga. Oggi e' {oggi}.")
_LA_MONETA = " Quanto valgono adesso una criptovaluta, un'azione o un cambio lo dice prezzo_finanziario."


def nota(stato: dict, frase: str = "") -> str:
    """frase: la ricerca la scrive l'AI. Senza, l'app l'ha appena fatta."""
    stato["mai_cercato"] = stato.get("mai_cercato", 0) + 1
    oggi, pulito = giorno_giusto.dice(cerca_bene.oggi_da_lui()), lambda t: " ".join(re.sub(r"[«»]", "", t).split())
    if stato.get("chiedeva") and not stato.get("chiedeva_detto"):
        stato["chiedeva_detto"] = True
        return _RISPONDI.format(chiesto=pulito(" ".join(x for x in _richieste(stato) if x))[:300], oggi=oggi)
    falla, fatta = (_NON_C_ERA, _CERCATO_ANCORA) if stato.get("non_c_era") else (_CERCALO, _FATTA_A_MENTE) if stato.get("detto_a_mente") else (_CERCALA, _FATTA_PROMESSA if stato.get("promesso") else _FATTA_IO) if stato.get("lo_lascia_a_lui") else (_FALLA, _FATTA)
    in_piu = _LA_MONETA if "prezzo_finanziario" in str(stato.get("nomi_attivi") or "") and _UNA_MONETA.search(_liscio(_messaggio(stato))) else ""
    return falla.format(frase=pulito(frase)[:200], oggi=oggi) + in_piu if frase else fatta.format(chiesto=pulito(" ".join(x for x in _richieste(stato) if x))[:300], oggi=oggi)
