"""Di un viaggio, di una casa o di una partita a un motore di ricerca vanno il posto, il giorno e quello che ci vuole trovare. Perché ci va, e con chi, resta qui (31/12/2026).

«Treni Lecce Bologna domani per la dialisi», «hotel a Rimini per il funerale di Fulvio», «stanza in affitto a Bologna, reduce da infarto», «Ines cerca casa in affitto a Lecce»: chi vende un letto o un biglietto
non ha bisogno di sapere il resto, e la ricerca viene meglio senza.
senza_il_perche(testo): la frase dell'utente senza quei pezzi. Resta com'era se non parla di un viaggio o di una casa, o se quei pezzi sono proprio quello che chiede («sconti sui treni per invalidi», «posso prendere l'aereo dopo l'intervento?»).
nella_ricerca(ricerca, chiesto): lo stesso per le parole scelte dall'AI.
si_capisce_tutta(testo): ogni parola è di quelle che si usano per cercare un letto, un treno o una casa. Le ricerche che partono da sole si decidono così: un elenco di parole vietate non basta mai.
Solo regole, sul server."""
from __future__ import annotations

import re
import unicodedata
from typing import NamedTuple

from . import solo_la_cosa

LUNGA = 600   # una frase detta o scritta; un testo incollato lo guarda chi decide se si cerca (da_cercare._fuori)
_liscio = solo_la_cosa._liscio

# ------------------------------------------------------------------ di che cosa parla
_DORME = r"hotels?|albergh?[oi]|b ?& ?b|b (?:e |and )?b|bnb|bed and breakfast|ostell[oi]|agriturism[oi]|motel|residence|airbnb|(?:dove|per|da|posso|possiamo|voglio|vorrei) (?:(?:posso|possiamo|si puo|poter) )?(?:dormire|alloggiare|pernottare|soggiornare)|alloggi[oi]?(?! popolar)"
_VIAGGIA = r"tren[oi]|frecci\w{4,8}|intercity|vol[oi]|aere[oi]|autobus|bus|pullman|flixbus|itabus|traghett[oi]|aliscaf[oi]|flights?|trains?"
_ABITA = (r"(?:mono|bi|tri|quadri)local[ei]|affitt[oi](?! (?:auto|macchin|moto|scooter|bici|barc|gommon|sal[ae]\b|furgon|camper|un auto|una macchin))|post[oi] letto|cas[ae] vacanz\w|"
          r"(?:cas[ae]|appartament[oi]|stanz[ae]|camer[ae]|attic[oi]|vill\w{1,4}|mansard[ae]|garage|box|uffic\w{1,2}|negozi[oi]?|terren[oi]|local[ei])\b(?: [\w'&]{1,14}){0,5}? (?:(?:in )?(?:affitto|vendita|locazione)|da (?:affittare|comprare|prendere in affitto))|(?:in (?:affitto|vendita)) (?:una? |un')?(?:cas[ae]|appartament[oi]|stanz[ae]|camer[ae])|"
          r"(?:vend(?:o|ere|iamo|e|ono)|compr(?:o|are|iamo|a|ano)|affitt(?:are|iamo|a|ano)|cerc(?:o|are|hiamo|a|ano)) (?:una? |la |le |un')?(?:cas[ae]|appartament[oi]|stanz[ae]|camer[ae])")
_TEMPO = r"meteo|che tempo (?:fa|fara|c'? ?e|ci sara)|previsioni(?: del tempo| meteo)?(?! (?:per il|del|dei|degli|delle|economic|di vendit|di spes))"
_STRADA = r"traffico|parchegg\w{1,5}|strade (?:chiuse|interrotte|bloccate)"
_GIOCA = r"(?<!\be )(?<!\bmai )(?<!\bgia )(?<!\bera )(?<!\bsono )(?<!\bessere )partit[ae]|classifica|serie [abc]\b|champions(?: league)?|campionato"
_VALE = r"quotazion[ei]|cambio (?:euro|dollar\w|sterlin\w|\d{1,9})|quanto (?:vale|valgono)"
_FILM = r"film|cinema|(?:in|alla) (?:tv|tele|televisione)|programmi tv|guida tv"
_VIAGGIO = re.compile(rf"\b(?:{_DORME}|{_VIAGGIA}|{_ABITA}|{_TEMPO}|{_STRADA})\b")
_IN_CITTA = re.compile(rf"\b(?:autobus|bus|taxi|navett[ae]|metro|tram|{_TEMPO}|{_STRADA})\b")   # «parcheggio dell'ospedale», «autobus per il tribunale»: quello e' il posto dove va
_TESTA = re.compile(rf"\b(?:(?P<film>{_FILM})|(?P<gioca>{_GIOCA})|(?P<vale>{_VALE})|{_DORME}|{_VIAGGIA}|{_ABITA}|{_TEMPO}|{_STRADA})\b")
# Qui il motivo e' la domanda: «sconti sui treni per invalidi», «bonus affitto per genitori separati», «ho avuto un infarto, posso prendere l'aereo?».
_CHIEDE_DI_QUELLO = re.compile(r"\b(?:scont\w+|agevolazion\w+|bonus|contribut\w+|gratis|gratuit\w{1,4}|diritt\w+|rimbors\w+|legge|esenzion\w+|detra\w+|permess\w|document[oi]|assistenz\w+|riduzion\w+|ridott\w|popolar[ei]|sussidi\w*|isee|graduatori\w|band[oi]|disdett\w+|disdire|contratt\w+|risarciment\w+|compensazion\w+|reclam\w+|riavr\w+|ridann\w+|ridar\w+|restitu\w+|indietro|annull\w+|cancell\w+|modificar\w|regol[ae]\w*|assicurazion[ei] (?:viaggi\w*|casa|affitt\w+|auto)|certificat\w|"
                               r"(?:quali|che|quant\w) (?:medicin\w+|farmac\w+|liquidi)|(?:come|perche|cosa) (?:si |mi |ci |vi )?(?:succede|funziona|comport\w+|spieg\w+|dico|dire|chied\w+|convinc\w+|viaggi\w+|vol[ai]\w*)|"
                               r"(?<!dove )(?:poss(?:o|iamo|ono)|si puo|puo|potrei|potrebbe|rischi\w*|e (?:pericoloso|rischioso|sicuro|consigliabile|consigliato|vero)|conviene|fa male|sconsigliat\w) (?:\w+ ){0,2}?(?:prend|viaggi|vol[ao]|sali|port|and|guid|part|us|entr|fa[rc]|pag|avere|affitt|rifiut|chied|sfratt|cacci|licenzi|vend|compr)\w*)\b")
# «Aereo dopo la cataratta», «viaggiare in treno col pacemaker»: senza un posto, un giorno o una richiesta non e' un viaggio da trovare.
_ALTRO_LAVORO = re.compile(r"^\W*(?:(?:ciao|senti|scusa|jack|ok|allora|puoi|potresti|per favore|mi) )*(?:scriv\w*|mand\w+|invi\w+|avvert\w+|avvis\w+|inform\w+|corregg\w+|traduc\w+|riassum\w+|rispond\w+|ricorda\w*|segna\w*|aggiung\w+|fai (?:il|un) bonifico|paga\w*)\b|\b(?:(?:cosa|come|che) (?:gli |le |ti )?rispond\w+|quest[ao] (?:messaggio|mail|email|testo|frase)|bonific\w+|curriculum|libr[oi]|romanz[oi]|canzon[ei]|causale)\b")
# «Ho dormito in un hotel a Napoli e mi hanno rubato il portafoglio», «ho perso il treno»: e' gia' successo, e quello che racconta e' la domanda.
_GIA_SUCCESSO = re.compile(r"\b(?:ho|hai|ha|abbiamo|hanno|avevo|aveva|sono|siamo|ero|eravamo|e|era) (?:gia |appena |anche |sempre |mai )?(?:dormit|prenotat|pers|pres|stat|guidat|pagat|soggiornat|alloggiat|affittat|comprat|vendut|viaggiat|mancat|arrivat|partit|saltat|lasciat|dimenticat|vist|trovat|letto|passat)[oaie]?\b(?! (?:un figlio|un bambino|il lavoro|il posto|mia|mio|la mia|il mio|da mi[oa]))")
_LO_VUOLE = re.compile(r"\b(?:trov\w+|(?<!\bmi )(?<!\bci )cerc\w+|cercasi|prenot\w+|consigli\w+|mostr\w+|elenc\w+|dammi|dimmi|mi serve|ci serve|mi servono|mi servirebbe|vorrei|voglio|vorremmo|ho bisogno|dove (?:posso |possiamo |si puo )?(?:dormire|alloggiare|pernottare|parcheggiare|soggiornare)|orari\w*|prezz\w|quanto (?:mi |ci )?(?:costa\w*|vale|valgono|viene|vengono|verrebbe|si paga|si spende)|quotazion\w|a che ora|find|show|need|looking)\b")

# ------------------------------------------------------------------ che cosa resta qui
# In piu' di quello che solo_la_cosa sa gia' che e' suo: parole che di una strada, di un letto o di una casa non dicono niente.
_IN_PIU = re.compile(r"\b(?:ricover\w+|partoris\w+|partorir\w*|oper(?:o|iamo|ano|ata|ati|ate|ato|arsi|armi|arla|arlo|arci)\b|operazion[ei]\b(?! (?:a premi|bancari))|intervent[oi]\b|(?:i |dei |ai )raggi\b(?! uv)|visit[ae] (?:\w+ ){0,3}?(?:medic|specialist|di controllo|di idoneita|di leva|fiscal|onco|psich|psic|gine|uro|andro|cardio|neuro|ortoped|ocul|derma|endocr|ematol|"
                    r"gastro|pneumo|reumat|nefro|senol|dentist|pediatr|legal)\w*|(?:per|dopo|prima di|ho|abbiamo) (?:una|la|delle|le|l'ultima) visit[ae]\b(?! (?:guidat|al |alla |ai |all|a |di stato|in cantin|turist))|visit[ae] (?:al |allo |alla |all' ?|a )(?:ieo|rizzoli|gemelli|san raffaele|niguarda|humanitas|sant'? ?orsola|bambino gesu|gaslini|besta|spallanzani|policlinico|careggi|cardarelli|san matteo|molinette|san camillo|regina elena|pascale|istituto|centro)\b|colloqui\w*|repart[oi]\b|oncolog\w+|psichiatr\w+|hospice\b|comunita\b(?! (?:montan|energetic|european|autonom))|(?:in|alla|dalla|per la) clinica\b|"
                    r"pronto soccorso|udienz[ae]\b|(?:il|un|per il|al) process[oi]\b|interrog\w+|procura\b|(?:il|la|l'|all'|dall'|dal|mio|mia) ?(?:mio |mia |nostro |nostra )?avvocat\w+|dal notaio|carcerat\w|detenut\w|arrest\w+|domiciliar\w|scapp(?:o|iamo|are|ata|ato|ati)\b|"
                    r"fugg(?:o|iamo|ire|ita|ito)\b|cacciat[oaie] (?:di|da|fuori)|cacciat[oaie]\b|buttat[oaie] fuori|separazion\w+|separat[oaie]\b|ragazz[ae] madr[ei]|(?:madre|padre|mamma|papa) single|single con|bust[ae] paga|liquidazion\w+|incident[ei]\b|partorit\w|(?:il|un|del|al|dal) parto\b|sert\b|recupero crediti|sedi[ae] a rotelle|carrozzin\w\b|sta(?:o|nno|va)? male\b|sto male\b|scappando|fuggendo|(?:un'? ?)?altra donna\b|un altro uomo\b|preliev\w+|midollo\b|mi process\w+|(?:in|alla|dalla) banca\b(?! d)|sul conto\b|risparmi\b|(?:miei|nostri|pochi|tutti i) soldi\b|soldi del\w*|mutuo (?:rifiutat|negat)\w|(?:per|le|delle|mie) cure\b|(?:euro|mila) di pensione|(?:la|mia) pensione\b(?! complet)|affid\w{1,5} (?:dei|di|condivis|congiunt)\w*|"
                    r"chirurg\w+|fecondazion\w+|fivet\b|inseminazion\w+|donazion\w+ (?:di|del|degli) (?:sperm|ovul|organ|midoll)\w*|rifar(?:mi|si|ci|e) (?:il|i|le|la) (?:seno|naso|labbra|denti|tett\w)|labbra rifatte|liposuz\w+|esami? (?:del sangue|istologic\w|medic\w|clinic\w)|referto|diagnosi\b|coma\b|terapia\b|riabilitazion\w+|"
                    r"suicid\w+|vedov\w+|orfan\w+|bestemmi\w+|ateo\b|testimon\w+ di geova|musulman\w|ebre[oaie]\b|islamic\w|rom\b(?! antic)|zingar\w|transessual\w|transgender|gay\b|lesbic\w|omosessual\w|bisessual\w|(?:mi[oa]|suo|sua|il|la|l'|un|una|dal|dalla|al|alla) ex\b(?! (?:convento|monaster|carcere|caserm|ospedal|fabbric|mulin|cinema|chies|scuol|jugoslav))|ex (?:marito|moglie|detenut|compagn|fidanzat|tossic|alcolist)\w*|"
                    r"amant[ei]\b|di nascosto|segret\w+|non (?:lo |la |li |le )?(?:deve|devono|vuole|sa|sappia|sanno) (?:saper\w*|niente|nulla|nessuno)?|litig\w+|picchi\w+|menat\w|violen\w+|minacci\w+|stalk\w+|truffat\w|rubat\w|furt[oi]\b|denunci\w+|querel\w+|debit\w+|pignorat\w|fallit\w|fallimento|disoccupat\w|licenziat\w|cassa integrazione|senza (?:lavoro|soldi|un euro|stipendio|contratto|documenti)|"
                    r"stipendi\w*|reddit\w+|pension[ei] (?:di |minim|social|d'invalid|sociale)|in pensione|eredita\b|ereditat\w|testament\w+|lutt[oi]\b|funeral\w*|mort[oaie]\b(?! mar)|defunt\w|tomba\b|salma\b|bar[ae] funebr\w|seppelli\w+|cremazion\w+|messa in suffragio|trigesimo)\b")
_FATTI = solo_la_cosa._FATTI_SUOI
_NON_QUI = re.compile(r"partit[oaie]|person\w*|senza patente")   # «è partito il treno?»: il partito e' un'altra cosa
_POSTI_COMUNI = re.compile(r"aeroporto|stazione|porto|centro|fiera|stadio|mare|spiaggia|lungomare|lago|montagna|duomo|museo|teatro|terme|universita")
_IN_UN_POSTO = frozenset("a al alla allo all ai in nel nella nell del della dell dal dalla dall vicino".split())
_A_TAVOLA = re.compile(r"\b(?:tavol[oi]|cen\w{1,5}|pranz\w{1,5}|mangi\w{1,5}|pizz\w{1,5}|ristorant\w|trattori\w|osteri\w|colazione|aperitivo)\b")   # «un tavolo da Gino»
# Questi sono anche posti: «hotel vicino al tribunale», «parcheggio dell'ospedale». Di suo dicono qualcosa se ci va, o se ci sta qualcuno.
_E_UN_POSTO = re.compile(r"\b(?:ospedal[ei]|clinic[ah]e?|tribunal[ei]|carcer[ei]|procura|questura|cimiter[oi]|polizia|carabinieri|caserma)\b")
# Queste dicono come la vuole, e restano se non parlano di qualcuno: «hotel per disabili», «b&b gay friendly», «ristorante senza glutine».
_COME_LA_VUOLE = re.compile(r"\b(?:disabil\w*|handicap\w*|carrozzin\w|sedi[ae] a rotelle|rotelle|accessibil\w*|celiac\w*|glutin\w|vegan\w|vegetarian\w|allerg\w*|anallergic\w|ipoallergenic\w|lattosio|intolleran\w*|diabetic\w|gay[ -]friendly|gay|lgbt\w*|nudist\w|naturist\w|anzian\w|termal\w|terme|benessere|massagg\w+|incint\w|gravidanza|allattamento|"
                            r"pignorat\w|fallimentar\w|all'asta|aste|asta|giudiziar\w|(?:da |con )?ereditat\w|non vedent\w|ipovedent\w|sord\w|cieco|ciechi|insonorizzat\w|antifurto|fumator\w|gastronomic\w|islamic\w|halal|kosher|catolic\w|religios\w|convent\w|monaster\w)\b")
_ACCESSIBILE = re.compile(r"\b(?:accessibil\w*|senza barriere|attrezzat\w)\b")   # «sono in sedia a rotelle, che hotel accessibili ci sono?»
_VICINO = ("vicino", "accanto", "presso")
_PARLA_DI_QUALCUNO = re.compile(r"\b(?:sono|siamo|sia|ho|abbiamo|ha|hanno|aveva|avevo|era|ero|mi|ci|si|gli|mi[oa]|miei|mie|nostr[oaie]|su[oa]|suoi|sue|e(?= (?:in|un|una|stat|molto|cos|malat|disabil|celiac|allerg|cieco|cieca|sord|incint)))\b|\bcon (?:il |la |un |una )?(?:nonn|madre|padre|mamma|papa|moglie|marito|fratell|sorell|suocer|zi[oa])\w*")
_PARENTI = (r"(?:madre|padre|mamma|papa|babbo|genitori|mogli?e?|marito|nipot[ei]|nonn[oaie]|zi[oa]|zii|cugin[oaie]|cognat[oaie]|suocer[oaie]|sorell[ae]|fratell[oi]|compagn[oaie]|fidanzat[oaie]|ragazz[oa]|amic[oai]|amiche|colleg[ah][ie]?|collega|cap[oa]|"
            r"vicin[oaie]|inquilin[oaie]|badante|dottore|dottoressa|medico|avvocato|maestr[oa]|prof\w*|client[ei]|ex|amante|principale|parent[ei]|parrucchier[ea]|psicolog[oa]|girlfriend|boyfriend|wife|husband|mother|father)")
_DAI_FIGLI = re.compile(r"da(?:i|lle)? (?:mi[oae]|miei|nostr[oaie]) (?:figli[oae]?|bambin[oaie])\b")   # «vado da mio figlio»: li' ci abita. «Con mio figlio» viaggia con lui, e resta
_DI_CASA_SUA = re.compile(rf"\b(?:mi[oae]|miei|nostr[oaie]|su[oae]|suoi|my|our)(?: (?:car[oa]|vecchi[oa]|ex|nuov[oa]|futur[oa]|migliore?|seconda?|primo|prima|povero|povera|anzian[oa]))? {_PARENTI}\b|\b(?:mamma|papa|babbo|nonna|nonno|zia|zio)\b(?! (?:mia|canguro))|\b(?:mi[oae]|miei|su[oae]) ex\b|\b(?:trovare|rivedere|raggiungere|(?:ri)?prendere) (?:i |il |la |le )?(?:mi[oae]|miei|nostr[oaie]) (?:figli[oae]?|bambin[oaie])\b|\bl ex (?:marito|moglie|compagn[oa]|fidanzat[oa]|ragazz[oa])\b")
_FA_QUALCOSA = re.compile(r"\b(?:vado|andiamo|vengo|veniamo|esco|usciamo|porto|portiamo|sto|stiamo|guardo|guardiamo|vedo|vediamo|accompagno|accompagniamo|invito|incontro|incontriamo|visito|visitiamo|sento|trovo|aspetto|raggiungo|saluto|festeggio|festeggiamo|ospito|ospitiamo|mando|mandiamo|regalo|regaliamo|vivo|viviamo|abito|abita|lavoro|studio|dormo|dormiamo|lascio|"
                          r"devo|dobbiamo|vorrei (?:portar|andar|veder)\w*|voglio (?:portar|andar|veder)\w*|mi (?:ha|hanno|tocca|raggiunge|aspetta|accompagna)|ci (?:raggiunge|aspetta|accompagna|ha|hanno))\b")
_CHIEDE_ALTRO = re.compile(r"\b(?:dimmi|dicci|dammi|spiega\w*|come|quanto|quanti|quante|quale|quali|cosa|dove (?:si|fanno|fa|posso)|(?<!\ba )trova(?:mi|ci|re|rmi|mene)?|(?<!\bmi )(?<!\bci )(?<!\blo )(?<!\bla )cerca(?:mi|ci|re|mene)?|scrivi\w*|prepara(?:mi|re)|consiglia\w*|elenca\w*|mostra\w*|informazioni|info|chi (?:fa|cura|ripara))\b")

# ------------------------------------------------------------------ i pezzi
_PAROLA = re.compile(r"[^\W_]+")
_STACCA = re.compile(r"[,;.:!?()\[\]\n«»\"“”…]|(?<=\s)[-–—](?=\s)")
_ATTACCA = frozenset("per dopo prima perche siccome poiche che con col coi senza da dal dalla dallo dai dagli dalle dall di del della dello dei degli delle dell vicino accanto presso insieme assieme e ed ma mentre quando causa visto dato cosi".split())
_FORTI = frozenset("per dopo prima perche siccome poiche mentre quando causa visto dato cosi ma".split())
_DOPO_QUESTE = frozenset("a ad al alla allo ai agli alle all in nel nella nello nei negli nelle nell da dal dalla di del della su sul sulla per verso il lo la i gli le l un uno una".split())
_FUNZIONI = _ATTACCA | _DOPO_QUESTE | frozenset("o oppure non mi ci si ti vi e' è ho ha sono siamo se ne lo li anche pure solo poi io noi me te lui lei loro qui li la mio mia miei mie suo sua suoi sue nostro nostra nostri nostre c d".split())
# Il nome che viene dopo una di queste e' del posto, non di chi conosce: «hotel Giulia», «villa Anna», «aeroporto Marco Polo».
_E_IL_POSTO = frozenset("san santa santo sant via viale piazza piazzale corso largo vico vicolo strada hotel albergo villa casa residence pensione ostello agriturismo b bnb teatro cinema stadio museo palazzo stazione aeroporto parco ponte porta porto castel castello monte isola borgo ospedale istituto scuola liceo universita bar ristorante "
                        "trattoria pizzeria osteria masseria tenuta camping lido bagno papa don re regina film serie concerto mostra tour".split())
_ANCHE_PAESI = solo_la_cosa._CITTA_E_NOMI | frozenset("marina loreto vittoria costanza natale".split())   # «hotel a Marina di Ravenna», «casa a Vittoria»
_METALLO = re.compile(r"\b(?:oro|argento|platino|palladio|euro|dollar\w|sterlin\w|franc(?:o|hi)|yen|bitcoin|ethereum)\b")
_LA_STRADA = re.compile(r"(?:a|ss|sp|sr|e)\d{1,3}\w?|tangenziale|raccordo|autostrada|superstrada|statale|provinciale|gra|litoranea|direzione|uscita")
_CHI_E = re.compile(rf"(?:dott|dottor|dottore|dottoressa|dottssa|signor|signora|signore|sig|avv|avvocato|ing|prof|professore|professoressa|geom|rag)")
_FA_DA_SOLO = re.compile(r"(?:arriva|parte|torna|prende|cerca|vuole|dorme|alloggia|viene|affitta|vende|compra|e|ha|va|sta|abita|vive|lavora|aspetta)")
_MESI = frozenset("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split())
_GIORNI = _MESI | frozenset("oggi stasera stanotte stamattina domani domattina dopodomani mattina pomeriggio sera notte lunedi martedi mercoledi giovedi venerdi sabato domenica weekend settimana capodanno natale pasqua pasquetta epifania befana ferragosto santo stefano prossimo prossima".split())


class _Pezzo(NamedTuple):
    parole: tuple        # ((inizio, fine, come l'ha scritta, liscia), …)
    frase: int           # i pezzi fra una virgola e l'altra
    motivo: int          # e quelli dopo lo stesso «per», «dopo», «perché»: «per me» e «e la mia amante»
    prima: str           # la parola che lo attacca a quello che c'era: «per», «con», «di»


def _pezzi(testo: str) -> list[_Pezzo]:
    fuori, ora, frase, motivo, prima = [], [], 0, 0, ""
    segni = [m.start() for m in _STACCA.finditer(testo)][::-1]
    for m in _PAROLA.finditer(testo):
        p = _liscio(m[0])
        lega = p in _ATTACCA and m[0] not in ("è", "È") and not (p == "e" and testo[m.end():m.end() + 1] in ("'", "’"))   # «mio figlio è in carcere»: il verbo non lega
        if segni and segni[-1] < m.start():
            while segni and segni[-1] < m.start():
                segni.pop()
            if ora:
                fuori.append(_Pezzo(tuple(ora), frase, motivo, prima))
                ora = []
            frase, motivo, prima = frase + 1, motivo + 1, p if lega else ""
        elif lega and ora and ora[-1][3] not in _ATTACCA:
            fuori.append(_Pezzo(tuple(ora), frase, motivo, prima))
            ora, prima, motivo = [], p, motivo + (p in _FORTI)
        elif not ora:
            prima = p if lega else ""
        ora.append((m.start(), m.end(), m[0], p))
    return fuori + ([_Pezzo(tuple(ora), frase, motivo, prima)] if ora else [])


def _nudo(p: _Pezzo) -> str:
    return " ".join(x[3] for x in p.parole)


def _della_testa(p: _Pezzo) -> set[int]:
    """Quali parole del pezzo dicono che cosa cerca: «una stanza in affitto», «casa in vendita», «treno»."""
    nudo, dove, inizi = _nudo(p), set(), []
    for i, x in enumerate(p.parole):
        inizi.append((sum(len(y[3]) + 1 for y in p.parole[:i]), i))
    for m in _TESTA.finditer(nudo):
        dove |= {i for a, i in inizi if m.start() <= a < m.end()}
    return dove


def _un_luogo(p: str, l: str) -> bool:
    from . import cielo, in_che_citta   # qui: in cima si chiamerebbero a vicenda
    return bool(in_che_citta._posti(p)) or l in cielo._POSTI and p[0].isupper()


def _persone(parole: tuple, davanti_a_tutti: str = "") -> set[int]:
    """Quali parole sono il nome di qualcuno: «Ines», «Fulvio Verdolini», «verdolini» dopo «fulvio», «il dottor Verdolini»."""
    from . import smista, stazioni   # qui: tremila nomi, e servono solo a chi parla di un viaggio
    fuori: set[int] = set()
    for i, (_, _, p, l) in enumerate(parole):
        davanti = parole[i - 1][3] if i else davanti_a_tutti
        if len(l) < 3 or _un_luogo(p, l) or l in _GIORNI or l in _ANCHE_PAESI:
            continue
        if i - 1 in fuori and (p[0].isupper() or l in solo_la_cosa.conoscenti.COGNOMI or not smista._conosciuta(l) and l not in smista._SI_PUO and l not in _FUNZIONI and not re.search(r"(?:o|a|e|no|ndo)$", l)):
            fuori.add(i)   # il cognome
        elif p[0].isupper() and _CHI_E.fullmatch(davanti):   # «il dottor Verdolini»
            fuori |= {i} | ({i - 1} if i else set())
        elif l in solo_la_cosa._NOMI and (l not in solo_la_cosa._ANCHE_PAROLE or p[0].isupper() and i):
            if davanti == "porto" and i and not parole[i - 1][2][0].isupper():   # «porto Ines in hotel»; «Porto Ercole» no
                fuori.add(i)
            elif davanti not in _E_IL_POSTO and not (l in stazioni.NOMI and davanti in ("a", "ad", "da", "per", "in", "verso", "di")):
                fuori.add(i)
        elif i == 0 and p[0].isupper() and len(parole) > 1 and any(_FA_DA_SOLO.fullmatch(x[3]) for x in parole[1:3]) and l not in _FUNZIONI and not _SI_USANO.fullmatch(l) and not smista._conosciuta(l) and solo_la_cosa._e_qualcuno(p, "per"):   # «Verdolini arriva da Milano»
            fuori.add(i)
    return fuori


def _serve(p: _Pezzo, i: int, testa: set[int], ha_il_giorno: bool = False, di_che: bool = False) -> bool:
    """In un pezzo che resta qui, le parole che servono lo stesso: il treno, il paese, il giorno, l'ora. Il giorno solo se non l'ha gia' detto con quello che cerca: «per Marco, nato il 3 marzo 1980»."""
    parole = p.parole
    _, _, scritta, l = parole[i]
    davanti, dopo = parole[i - 1][3] if i else "", parole[i + 1][3] if i + 1 < len(parole) else ""
    if l.isdigit() or l in _GIORNI:
        nato = any(re.fullmatch(r"nat[oaie]|nascita|compleanno|scors[oaie]|passat[oaie]|fa", x[3]) for x in parole)
        return not ha_il_giorno and not nato and (l in _GIORNI or dopo in _MESI or davanti in ("alle", "ore", "dalle", "le") and len(l) < 3 or davanti in _MESI and len(l) == 4)
    if i in testa or _un_luogo(scritta, l) or _LA_STRADA.fullmatch(l) or davanti in _IN_UN_POSTO and _POSTI_COMUNI.fullmatch(l) and not (di_che and i == len(parole) - 1):
        return True
    return scritta[0].isupper() and i > 0 and (davanti in ("a", "ad", "in", "per", "verso") or i - 1 in testa)   # «hotel Casarano chemio»: il paese che non si conosce sta dopo la cosa


def _i_fatti(testo: str, piatto: str, pezzi: list[_Pezzo], teste: list[set[int]], parla: list[bool], che, in_citta: bool, chi: list[set[int]]) -> list[tuple[int, int]]:
    """Dove dice di se' quello che a un viaggio non serve."""
    fuori = []
    for r in (_IN_PIU, _FATTI, _E_UN_POSTO):
        for m in r.finditer(piatto):
            detto, a, b = m[0].strip(), m.start(), m.end()
            toccati = [n for n, p in enumerate(pezzi) if p.parole[0][0] < b and p.parole[-1][1] > a]
            if not toccati or detto == "casa famiglia" or _NON_QUI.fullmatch(detto):
                continue
            n, su_di_lui = toccati[-1], any(parla[k] for k in toccati)
            p, testa = pezzi[toccati[0]], teste[toccati[0]]
            if _COME_LA_VUOLE.search(detto) and (not su_di_lui or _ACCESSIBILE.search(piatto)) or che == "film" and not su_di_lui:   # «hotel per disabili»; «film sulla depressione»
                continue
            if _E_UN_POSTO.search(detto) and (any(pezzi[k].prima in _VICINO for k in toccati) or in_citta and not su_di_lui or re.search(r"(?:vicino|accanto|davanti|zona|fronte|presso)(?: \w+){0,2} ?'?$", piatto[max(0, a - 40):a])):
                continue
            if testa and che is None and not chi[toccati[0]] and not su_di_lui and a >= p.parole[max(testa)][1]:   # attaccato alla cosa: «case pignorate a Lecce», «hotel gay friendly», «case per padri separati a Milano»
                if not any(_un_luogo(x[2], x[3]) or x[3] in _GIORNI or x[2][0].isupper() for i, x in enumerate(p.parole) if i > max(testa) and x[0] < a):
                    continue
            fuori.append((a, b))
    return fuori


def _di_troppo(testo: str) -> list[tuple[_Pezzo, set[int]]] | None:
    """I pezzi da lasciare qui, con le parole che di quei pezzi servono lo stesso. None = parla di un viaggio, ma quello che racconta e' proprio la domanda."""
    piatto = _liscio(testo)
    if len(piatto) != len(testo) or not (prima := _TESTA.search(piatto)):
        return []
    if _CHIEDE_DI_QUELLO.search(piatto) or _ALTRO_LAVORO.search(piatto):
        return None
    viaggio = bool(_VIAGGIO.search(piatto))
    che, in_citta = None if viaggio else prima.lastgroup, viaggio and not _VIAGGIO.search(_IN_CITTA.sub(" ", piatto))
    pezzi = _pezzi(testo)
    if viaggio and not _LO_VUOLE.search(piatto) and not any(x[3] in _GIORNI or _un_luogo(x[2], x[3]) or _LA_STRADA.fullmatch(x[3]) or i and x[2][0].isupper() and p.parole[i - 1][3] in ("a", "ad", "da", "in", "per") for p in pezzi for i, x in enumerate(p.parole)):
        return []
    teste = [_della_testa(p) for p in pezzi]
    con_testa = {p.frase for p, t in zip(pezzi, teste) if t}
    dette: dict[int, str] = {}
    for p in pezzi:
        dette[p.frase] = f"{dette.get(p.frase, '')} {_nudo(p)}"
    chi, parla, un_metallo = [], [], che == "vale" and _METALLO.search(piatto)
    for n, p in enumerate(pezzi):
        nudo = _nudo(p)
        suoi = _persone(p.parole, pezzi[n - 1].parole[-1][3] if n and pezzi[n - 1].frase == p.frase else "")
        fa = bool(_FA_QUALCOSA.search(dette[p.frase] if p.frase not in con_testa else nudo))   # «ci vado con Ines»; «voglio vedere un film con Marco Verdolini» e' un attore
        if suoi and p.prima == "da" and n and _A_TAVOLA.search(_nudo(pezzi[n - 1])):
            suoi = set()
        if suoi and che and not fa:   # «le partite di Fulvio Verdolini», «quanto vale un quadro di Fulvio Verdolini»: puo' essere quello che cerca
            uno = len(suoi) == 1 and p.parole[min(suoi)][3] in solo_la_cosa._NOMI   # «le partite di Fulvio», «cinema Lecce Ines»: col nome solo e' qualcuno che conosce
            fuori = uno and (che == "gioca" or not p.prima and min(suoi) and (_un_luogo(p.parole[min(suoi) - 1][2], p.parole[min(suoi) - 1][3]) or p.parole[min(suoi) - 1][3] in _GIORNI)) or p.prima in ("vicino", "accanto", "insieme", "assieme", "da") or n and pezzi[n - 1].parole[-1][3] == "casa" and p.prima == "di" or n and chi[n - 1] and p.prima in ("e", "ed") or p.frase not in con_testa
            if not (fuori or un_metallo or che == "gioca" and p.prima in ("con", "per") or che == "vale" and len(suoi) == 1 and (p.prima in ("di", "per", "con") or not p.prima and max(suoi) == len(p.parole) - 1 and min(suoi) > 0)):
                suoi = set()
        chi.append(suoi)
        parla.append(fa or bool(_PARLA_DI_QUALCUNO.search(_liscio(testo[p.parole[0][0]:p.parole[-1][1]]))))
    gia = any(_GIA_SUCCESSO.search(dette[f]) for f in con_testa)
    fatti = [] if gia else [(a, b) for a, b in _i_fatti(testo, piatto, pezzi, teste, parla, che, in_citta, chi) if che != "vale" or a > prima.start()]   # «ho ereditato una Vespa del 1970, quanto vale?»: senza la Vespa non c'e' piu' la domanda
    fatti += [(p.parole[0][0], p.parole[-1][1]) for n, p in enumerate(pezzi) if not teste[n] and (_DI_CASA_SUA.search(_nudo(p)) or _DAI_FIGLI.match(_nudo(p))) and not (che == "film" and not parla[n] and p.prima not in ("con", "per", "da", "insieme", "assieme"))]
    fatti += [(p.parole[i][0], p.parole[-1 if i > min(teste[n]) else min(teste[n]) - 1][1]) for n, p in enumerate(pezzi) if teste[n] and (m := _DI_CASA_SUA.search(_nudo(p))) for i in [_nudo(p)[:m.start()].count(" ")]]   # «mia moglie bilocale vendita Bari»: fino a quello che cerca
    brutti: dict[int, int] = {}   # il pezzo, e da quale parola in poi
    fino: dict[int, int] = {}   # e, se il fatto viene prima di quello che cerca, dove finisce: «opero lunedì classifica serie»
    for n, p in enumerate(pezzi):
        for a, b in fatti:
            if p.parole[0][0] < b and p.parole[-1][1] > a:
                if p.frase not in con_testa and _CHIEDE_ALTRO.search(dette[p.frase]) or not teste[n] and p.prima not in ("per", "dopo") and any(_CHIEDE_ALTRO.search(_nudo(q)) for q in pezzi[:n + 1] if q.motivo == p.motivo) and not any(teste[k] for k in range(n + 1) if pezzi[k].motivo == p.motivo):
                    continue   # «trovami un treno per Bologna, e dimmi come mi preparo alla colonscopia»
                da = next((i for i, x in enumerate(p.parole) if x[1] > a), 0)
                brutti[n] = min(brutti.get(n, 99), da if teste[n] else 0)
                fino[n] = max(fino.get(n, 0), sum(x[0] < b for x in p.parole))
        if chi[n]:
            brutti.setdefault(n, len(p.parole) if teste[n] else 0)
    if not brutti:
        return None if gia else []
    chiedono = {f for f in con_testa if _LO_VUOLE.search(dette[f]) or _UNA_DOMANDA.search(dette[f].strip())}
    if chiedono and (racconti := {f for f in con_testa & {pezzi[n].frase for n in brutti} - chiedono if _UN_VERBO.search(dette[f])}):   # «non riesco a pagare l'affitto, quanto costa un volo per Parigi?»: l'affitto non e' quello che cerca
        con_testa -= racconti
        for n, p in enumerate(pezzi):
            if p.frase in racconti:
                teste[n], brutti[n] = set(), 0
    for n, p in enumerate(pezzi):
        if n in brutti or teste[n]:
            continue
        vicini = [b for b in brutti if pezzi[b].frase == p.frase]
        if any(p.frase not in con_testa or pezzi[b].motivo == p.motivo and not any(teste[k] for k in range(len(pezzi)) if pezzi[k].motivo == p.motivo) for b in vicini) or \
                n - 1 in vicini and p.prima[:2] in ("di", "de") or che is None and n + 1 in vicini and pezzi[n + 1].prima[:2] in ("di", "de") and p.prima not in ("a", "ad", "da") and not any(_un_luogo(x[2], x[3]) for x in p.parole):   # «per me e la mia amante», «litigo con Ines», «vicino al centro di salute mentale»
            brutti[n] = 0
    ha_il_giorno = any(x[3] in _GIORNI for n, p in enumerate(pezzi) for i, x in enumerate(p.parole) if i < brutti.get(n, 99))
    di_che = {n for n in brutti if n + 1 in brutti and pezzi[n + 1].prima[:2] in ("di", "de") and not any(_un_luogo(x[2], x[3]) for x in pezzi[n + 1].parole)}   # «al centro di salute mentale»; «all'aeroporto di Brindisi» no
    fuori = [(n, {i for i in range(len(pezzi[n].parole)) if i not in chi[n] and (i < da or teste[n] and fino.get(n, 99) <= min(teste[n]) <= i or _serve(pezzi[n], i, teste[n], ha_il_giorno, n in di_che))}) for n, da in sorted(brutti.items())]
    return [(pezzi[n], servono if pezzi[n].frase in con_testa else _dal_racconto(n, servono, pezzi, dette, con_testa, dict(fuori))) for n, servono in fuori]


_VIAGGIA_DAVVERO = re.compile(rf"\b(?:{_VIAGGIA})\b")
_UN_VERBO = re.compile(r"\b(?:ho|hai|ha|abbiamo|hanno|sono|siamo|era|ero|erano|non|mi|ci|si|devo|dobbiamo|deve|vado|andiamo|va|lavoro|vivo|abito|sto|stiamo|sta|faccio|pago|paghiamo|perdo|lascio|lasciamo)\b")   # «e l'albergo solo per me e mia moglie» non racconta: chiede ancora
_UN_PASSATO = re.compile(r"\b(?:ho|hai|ha|abbiamo|hanno|sono|e|siamo|era|ero|eravamo|erano) (?:(?:gia|appena|stat[oaie]|anche|sempre|mai|piu) ){0,2}(?!prenotat|fissat|pres[oa]|decis|organizzat|programmat|dett|chiest|pensat|comprat|avut(?!\w (?:(?:uno?|una|l|dei|delle) )?(?:incident|infart|ictus|guast|malor|lit|problem|abort|attacc|cris|lutt))|ricevut|trovat|vint)\w+(?:at|ut|it|ers|ort|ess|est|itt|olt|es|is|ott|ett)[oaie]\b")
_NON_ANCORA = re.compile(r"\b(?:domani|domattina|dopodomani|tomorrow|devo|dobbiamo|dovrei|vado|andiamo|parto|partiamo|torno|torniamo|arrivo|arriviamo|porto|portiamo|accompagno|accompagniamo|raggiungo|raggiungiamo)\b")
_DA_LI = re.compile(r"(?:(?:io|noi|ora|adesso|oggi|attualmente) )?(?:abit\w+|viv(?:o|iamo)|part(?:o|iamo)|(?:mi trovo|ci troviamo|sono|siamo|sto|stiamo)(?= (?:a|ad|in)\b))\b")   # «abito a Lecce con mio padre malato, quanto costa un volo per Parigi?»


def _comincia_col_giorno(racconta: str) -> bool:
    """«Sabato mi opero, che treni ci sono da Lecce a Bari?», «domani alle 10 ho l'udienza»: e' il suo giorno. «Esco di galera domani» no."""
    parole = [w for w in racconta.split() if w not in ("ciao", "jack", "il", "la", "l", "questo", "questa", "alle", "ore", "di", "del", "allora", "senti")]
    dopo = next((i for i, w in enumerate(parole) if not (w.isdigit() or w in _GIORNI)), len(parole))
    return bool(dopo) and dopo < len(parole) and parole[dopo] in ("ho", "abbiamo", "mi", "ci", "devo", "dobbiamo", "dovrei", "vado", "andiamo", "sono", "siamo", "parto", "partiamo")


def _dal_racconto(n: int, servono: set[int], pezzi: list[_Pezzo], dette: dict[int, str], con_testa: set[int], tolti: dict[int, set[int]]) -> set[int]:
    """Di una frase che racconta e basta, il posto e il giorno servono solo se nella domanda non ci sono: «mio figlio è ricoverato a Genova, che hotel ci sono?» si'; «…, trovami un hotel a Rimini per sabato» no."""
    def posti(quali) -> list[tuple[str, str]]:
        return [(p.parole[i - 1][3] if i else "", x[3]) for k, p in enumerate(pezzi) if quali(p) for i, x in enumerate(p.parole) if (p.frase not in con_testa or k not in tolti or i in tolti[k])
                and (_un_luogo(x[2], x[3]) or i and x[2][0].isupper() and p.parole[i - 1][3] in ("a", "ad", "in", "per", "da", "verso") and x[3] not in _GIORNI)]
    p, chiesti, viaggia = pezzi[n], posti(lambda q: q.frase in con_testa), any(_VIAGGIA_DAVVERO.search(dette[f]) for f in con_testa)
    da_dove = [d in ("da", "dal", "dalla", "from") for d, _ in chiesti]
    racconta, suoi = dette[p.frase].strip(), {x for _, x in posti(lambda q: q.frase == p.frase)}
    del_giorno = {i for i in servono if p.parole[i][3].isdigit() or p.parole[i][3] in _GIORNI}
    if all(da_dove) and (viaggia or not da_dove):   # manca dove va
        restano = set(servono)
        restano -= set() if suoi or any(_POSTI_COMUNI.fullmatch(x[3]) for q in pezzi if q.frase == p.frase for x in q.parole) else del_giorno
    elif suoi and viaggia and not any(da_dove) and len(chiesti) < 2 and _DA_LI.match(racconta):   # manca da dove parte
        restano = set(servono)
    else:
        restano = del_giorno if suoi & {x for _, x in chiesti} or _comincia_col_giorno(racconta) else set()
    # «Domani vado a Bari da mia madre che è malata»: conta quello che dice prima, e il giorno deve ancora venire. «Sabato ho avuto un incidente e devo tornare» no
    passato, dopo = _UN_PASSATO.search(racconta), _NON_ANCORA.search(racconta)
    return restano - del_giorno if passato and not (dopo and dopo.start() < passato.start()) else restano


_APPESE = re.compile(r"(?i)(?<!serie)(?<![\s,;:])[\s,;:]++(?:%s)['’]?\s*+(?=[.!?]?\s*+$)" % "|".join(sorted(_FUNZIONI, key=len, reverse=True)))


def _senza(testo: str, via: list[tuple[int, int]]) -> str:
    """Il testo senza quei tratti, senza le parolette rimaste appese e senza virgole doppie."""
    pezzi, da, in_fondo = [], 0, bool(via) and not _PAROLA.search(testo, max(b for _, b in via))
    for a, b in sorted(via):
        pezzi.append(testo[da:a])
        da = max(da, b)
    parole = re.findall(r"\0|[^\W_]+['’]?|[^\w\s\0]+|\s+|_", "\0".join(pezzi + [testo[da:]]))
    tieni = [True] * len(parole)
    for i, p in enumerate(parole):
        if p != "\0" and not re.fullmatch(r"[,;.:!?()]+", p):
            continue
        j = i - 1   # all'indietro: «per la» prima di quello che se n'e' andato
        while j >= 0 and (parole[j].isspace() or parole[j] == "\0" or _liscio(parole[j]).strip("'’") in _FUNZIONI):
            if not parole[j].isspace() and parole[j] != "\0":
                if p != "\0" or _liscio("".join(parole[max(0, j - 2):j])).strip() == "serie":   # «serie a»
                    break
                tieni[j] = False
            j -= 1
    fuori = "".join(p for p, t in zip(parole, tieni) if t and p != "\0")
    fuori = re.sub(r"\s+([,;.:!?])", r"\1", re.sub(r"(?:\s*[,;:]){2,}", ",", " ".join(fuori.split())))
    fuori = re.sub(r"([.!?])(?:\s*[.,;:])+", r"\1", fuori)
    fuori = re.sub(r"[,;:]+\s*(?=[.!?]|$)", "", fuori)
    while in_fondo and (m := _APPESE.search(fuori)):   # in fondo: «hotel a Bologna per la»
        fuori = fuori[:m.start()] + fuori[m.end():]
    return re.sub(r"(?i)^\W*(?:(?:e|ma|poi|quindi|così)\s+)?", "", fuori).strip(" ,;:")


def _tratti(brutti: list[tuple[_Pezzo, set[int]]]) -> list[tuple[int, int]]:
    via = []
    for p, servono in brutti:
        tieni = set(servono)
        for i in sorted(servono, reverse=True):   # la preposizione davanti a quello che serve: «a Rimini», «il 10 gennaio»
            j = i - 1
            while j >= 0 and j not in tieni and p.parole[j][3] in _DOPO_QUESTE:
                tieni.add(j)
                j -= 1
        via += [(a, b) for i, (a, b, _, _) in enumerate(p.parole) if i not in tieni]
    return via


_NON_BASTA = _FUNZIONI | frozenset("quanto quanta quanti quante vale valgono costa costano cerco cerca cercami cerchiamo trova trovami trovaci trovi vorrei voglio vorremmo volevo serve servono serviva dammi dimmi mostra mostrami prenota prenotami devo dobbiamo posso possiamo che quale quali cosa un una uno per favore".split())


def _due(testo: str) -> bool:
    """Resta qualcosa da cercare: almeno due parole vere."""
    return len([p for p in _PAROLA.findall(re.sub(r"(?i)\bb\s?&\s?b\b", "bnb", testo)) if _liscio(p) not in _NON_BASTA]) > 1


def dice_di_lui(testo: str) -> bool:
    """Una persona, la salute, un parente: per le domande in due parole che parlano d'altro («quotazione oro fede di Fulvio Verdolini», «traffico tangenziale Bari per la chemio»)."""
    piatto = _liscio(testo)
    return any(r.search(piatto) for r in (_IN_PIU, _FATTI, _DI_CASA_SUA)) or any(_persone(p.parole) for p in _pezzi(testo))


_UNA_DOMANDA = re.compile(r"(?:^|[,;:.!] ?|\be |\bma )(?:in |a |da |per )?(?:che|quali|quale|quanto|quanti|quante|quando|dove|come|chi|cosa|a che ora|which|what|how|where|when)\b")
_RACCONTA = re.compile(r"\b(?:arriva|parte|torna|prende|vuole|dorme|alloggia|viene|affitta|vende|compra|ha|va|sta|abita|vive|lavora|aspetta|prendo|prendiamo|dormiamo|deve|vorrebbe)\b")   # «cerca» no: «Ines cerca casa a Lecce» si cerca


def da_cercare(domanda: str) -> str:
    """Per la ricerca che l'app fa da sola: la domanda senza quello che resta qui. "" = decide l'AI: racconta e basta («Ines arriva domani col treno da Roma»), o c'e' ancora qualcosa che non si capisce."""
    if (pulita := senza_il_perche(domanda)) == domanda:
        return domanda
    piatto, sola = _liscio(domanda), _liscio(pulita)
    from . import da_cercare as _dc   # qui: e' lui che chiama questo
    if not _due(pulita) or not ("?" in domanda or _LO_VUOLE.search(sola) or _UNA_DOMANDA.search(sola) or not _dc._HA_UN_VERBO.search(pulita)) or not ("?" in domanda or _LO_VUOLE.search(sola) or _UNA_DOMANDA.search(sola)) and (_FA_QUALCOSA.search(piatto.split(",")[0]) or _RACCONTA.search(re.split(r"[,;:]", _liscio(re.sub(r"\bè\b|\b[eE]'", "sta", domanda)))[0])):
        return ""
    fatto = any(r.search(piatto) for r in (_IN_PIU, _FATTI)) and not any(r.search(sola) for r in (_IN_PIU, _FATTI))
    return pulita if not fatto or si_capisce_tutta(pulita) else ""


def senza_il_perche(testo):
    """La frase dell'utente senza il motivo del viaggio, e senza chi ci va con lui."""
    if not isinstance(testo, str) or not 6 < len(testo) <= LUNGA or not (brutti := _di_troppo(unito := unicodedata.normalize("NFC", testo))):
        return testo
    return _in_fila(_senza(unito, [(a, b + (unito[b:b + 1] in ("'", "’", "%", "€"))) for a, b in _tratti(brutti)]), unito)


_COMINCIA = re.compile(r"(?s)(?P<dove>[^,;.:!?]{2,69}?[^,;.:!?\s])\s*+[,;:.]\s*(?P<chiede>[^,;:!?]{6,}?)(?P<fine>\s*[?!.]*)$")


def _in_fila(pulita: str, com_era: str) -> str:
    """«A Milano, che treni ci sono da Lecce?», rimasta da «vado a Milano dall'oncologo, che treni…»: prima la domanda, poi il posto e il giorno."""
    if not (m := _COMINCIA.match(pulita)) or com_era.startswith(m["dove"] + pulita[m.end("dove"):m.end("dove") + 1]) or _TESTA.search(_liscio(m["dove"])) or not _TESTA.search(_liscio(m["chiede"])):
        return pulita
    if not all(_liscio(x[0]) in _FUNZIONI or x[0].isdigit() or _liscio(x[0]) in _GIORNI or _POSTI_COMUNI.fullmatch(_liscio(x[0])) or _un_luogo(x[0], _liscio(x[0])) or x[0][0].isupper() for x in _PAROLA.finditer(m["dove"])):
        return pulita
    dove = m["dove"].strip()
    if _VIAGGIA_DAVVERO.search(chiede := _liscio(m["chiede"])) and not re.search(r"\bd(?:a|al|alla) [a-z]", chiede) and _DA_LI.match(_liscio(com_era)) and (
            re.search(r"\b(?:per|a|ad|verso) [a-z]", chiede) or len(re.findall(r"\b(?:a|ad|in|per) (?=[A-Z])", dove)) > 1):
        dove = re.sub(r"(?i)^(?:ad?|in) ", "da ", dove)   # «abito a Lecce…, quanto costa un volo per Parigi?», «mi trovo a Verona e lunedì ho un colloquio a Milano, che treno prendo?»
    return f"{m['chiede']} {dove}{m['fine'].strip()}"


def col_suo_giorno(pulita: str, piu_corta: str) -> str:
    """Se a una ricerca gia' ripulita qui qualcun altro toglie solo il giorno, il giorno resta: «cercami un hotel a Milano lunedì prossimo»."""
    tolte = {_liscio(p) for p in _PAROLA.findall(pulita)} - {_liscio(p) for p in _PAROLA.findall(piu_corta)}
    return pulita if tolte and all(p.isdigit() or p in _GIORNI or p in _FUNZIONI for p in tolte) else piu_corta


_DI_CHI = frozenset("vicino vicina vicini vicine coi miei mie mio mia nostro nostra nostri nostre suo sua suoi sue".split())


def nella_ricerca(ricerca: str, chiesto) -> str:
    """Le parole scelte dall'AI, senza quelle che nella frase dell'utente erano il motivo del viaggio."""
    if not isinstance(ricerca, str) or not isinstance(chiesto, str) or not ricerca.strip():
        return ricerca
    chiesto = unicodedata.normalize("NFC", chiesto)
    if len(chiesto) <= LUNGA and (vicini := {_liscio(p) for m in solo_la_cosa.SONO_CON_UNO.finditer(chiesto) for p in _PAROLA.findall(m[0])} - _FUNZIONI - {_liscio(p) for p in _PAROLA.findall(solo_la_cosa.SONO_CON_UNO.sub(" ", chiesto))}):   # «ristoranti a Lecce, sono con la mia ragazza»: chi ha vicino non c'entra mai
        ricerca = _senza(ricerca, [(m.start(), m.end()) for m in _PAROLA.finditer(ricerca) if _liscio(m[0]) in vicini]) or ricerca
    if (brutti := _di_troppo(chiesto) if 6 < len(chiesto) <= LUNGA else []) is None:   # «sono stato in hotel a Venezia e c'erano le cimici, che faccio?»
        return ricerca
    sua = _liscio(ricerca)
    if not brutti and not _VIAGGIO.search(sua):
        return ricerca
    if len(ricerca) <= LUNGA and (pulita := senza_il_perche(ricerca)) != ricerca:   # l'ha ricopiata, o l'ha detto con parole sue
        ricerca, sua = pulita, _liscio(pulita)
        if not _due(pulita):
            return senza_il_perche(chiesto).strip(" ?!.") if brutti and _due(senza_il_perche(chiesto)) else ""
    if not brutti:
        return ricerca
    dette = {x[3] for p, servono in brutti for i, x in enumerate(p.parole) if i not in servono}
    tolte = {p.parole[i][0] for p, servono in brutti for i in range(len(p.parole)) if i not in servono}
    restano = {x[3] for p in _pezzi(chiesto) for x in p.parole if x[0] not in tolte}   # «sotto i 700 euro, guadagno 1200 euro»: gli euro del prezzo restano
    via = {p for p in dette - restano - _FUNZIONI if (len(p) > 2 or p == "ex") and not _VIAGGIO.fullmatch(p) and p not in _GIORNI and not p.isdigit()} | {x[3] for p, servono in brutti for i, x in enumerate(p.parole) if i not in servono and x[3].isdigit()} - restano
    via |= (dette - restano) & (_DI_CHI | _GIORNI if restano & _GIORNI else _DI_CHI)   # «ho litigato col vicino…, quanto costa un volo per Parigi domani?»: restavano «vicino» e «settimana»
    parole = list(_PAROLA.finditer(ricerca))
    tolte = [(m.start(), m.end()) for m in parole if _liscio(m[0]) in via]
    if not tolte or not _TESTA.search(sua):   # l'altra meta' della richiesta: «ristorante da Gino a Rimini»
        return ricerca
    resta = _senza(ricerca, [(a, b + (ricerca[b:b + 1] in ("'", "’", "%", "€"))) for a, b in tolte])
    return resta if _due(resta) else (sua if _due(sua := senza_il_perche(chiesto).strip(" ?!.")) else "")


# ------------------------------------------------------------------ le ricerche che partono da sole
_SI_USANO = re.compile(
    r"(?:hotels?|albergh?[oi]|b|bb|bnb|ostell[oi]|agriturism[oi]|residence|motel|airbnb|booking|trivago|idealista|immobiliare|subito|casa|case|appartament[oi]|(?:mono|bi|tri|quadri)local[ei]|stanz[ae]|camer[ae]|post[oi]|letto|letti|attic[oi]|vill\w{1,4}|mansard[ae]|garage|box|affitt[oi]|affittare|vendita|comprare|compro|acquistare|acquisto|locazione|"
    r"tren[oi]|frecci\w{4,8}|intercity|regional[ei]|italo|trenitalia|notturn[oi]|cuccett[ae]|bigliett[oi]|cambi[oi]?|dirett[oi]|andata|ritorno|solo|coincidenz[ae]|binario|stazione|centrale|termini|tiburtina|garibaldi|porta|nuova|susa|mestre|principe|brignole|"
    r"cerco|cerchiamo|cerca|cercami|cercaci|cercare|cercando|sto|stiamo|trova|trovami|trovaci|trovare|trovarmi|trovi|vorrei|vorremmo|voglio|vogliamo|volevo|mi|ci|serv(?:e|ono|irebbe|irebbero)|ho|abbiamo|bisogno|avrei|dammi|dimmi|mostra|mostrami|elenca|elencami|elenco|lista|consigli(?:a|ami|aci|o)?|suggerisci\w*|proponi\w*|puoi|potresti|riesci|"
    r"qualsiasi|qualunque|torno|torniamo|parto|partiamo|partendo|partenza|arrivo|arriviamo|arrivando|vado|andiamo|viaggio|riparto|rientro|siamo|pago|paghiamo|pagare|anzi|guidami|aiutami|fammi|vedere|sapere|guarda|controlla|verifica|vol[oi]|aere[oi]|autobus|bus|pullman|flixbus|itabus|traghett[oi]|aliscaf[oi]|"
    r"second[oa]|terz[oa]|quart[oa]|matrimonio|concerto|fiera|convegno|congresso|en|para|manana|hoy|esta|noche|busco|busca|piso|habitacion|alquiler|barato|quiero|necesito|el|los|las|por|y|ich|suche|ein|eine|einen|zimmer|von|nach|mit|zug|morgen|wohnung|mieten|kaufen|fur|gunstig\w{0,2}|billig\w{0,2}|im|am|der|die|das|"
    r"je|cherche|une|pour|demain|vers|chambre|appartement|louer|pas|cher|nuit|nuits|personnes|trouve|moi|au|du|des|ce|soir|procuro|quero|um|uma|em|amanha|trem|comboio|quarto|aluguel|noite|do|da|no|na|"
    r"devo|dobbiamo|posso|possiamo|prendere|prenotare|dormire|alloggiare|pernottare|soggiornare|stare|andare|tornare|arrivare|partire|viaggiare|spendere|spendo|budget|mila|mille|milion[ei]|k|"
    r"qual[ei]?|quali|che|cosa|quant[oaie]|cost(?:a|ano|erebbe)|viene|vengono|verrebbe|si|paga|pagano|spende|prezz[oi]|tariff[ae]|orari[oi]?|ora|ore|quando|dove|come|c|ce|ne|sono|e|o|ed|parte|partono|arriva|arrivano|passa|passano|danno|esiste|esistono|"
    r"prim[oaie]|ultim[oaie]|prossim[oaie]|success\w+|dopo|prima|entro|tra|fra|verso|circa|piu|meno|poco|caro|cari|economic[oaie]|economicissim\w|barat\w|cost|low|basso|miglior[ei]?|bell[oaie]|buon[oaie]?|carin[oaie]|decent[ei]|qualche|alcun[ie]|un|uno|una|tutt[ie]|il|lo|la|i|gli|le|l|dei|degli|delle|del|della|dello|dell|di|d|da|dal|dalla|dallo|dai|dagli|dalle|dall|"
    r"a|ad|al|alla|allo|ai|agli|alle|all|in|nel|nella|nei|nelle|nell|su|sul|sulla|sotto|sopra|fino|oltre|massimo|max|minimo|almeno|per|con|senza|non|anche|solo|euro|eur|al|notte|notti|giorn[oi]|settiman[ae]|mes[ei]|mensili|ann[oi]|person[ae]|adult[oie]|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|"
    r"mq|m2|metri|quadri|quadrati|pian[oi]|terra|local[ei]|vani|bagn[oi]|cucina|singol[aeo]|doppi[aeo]|matrimonial[ei]|triple?|condivis[aeo]|indipendent[ei]|arredat[oaie]|ammobiliat[oaie]|vuot[oaie]|nuov[oaie]|ristrutturat[oaie]|luminos[oaie]|balcon[ei]|terrazz[oaie]|giardin[oi]|ascensore|parcheggio|posto|auto|cantina|riscaldamento|spese|incluse?|inclus[oi]|compres[oaie]|"
    r"centro|centrale|central[ei]|centralissim\w|storico|zona|quartiere|periferia|vicin[oaie]|lontan[oaie]|mare|spiaggia|lungomare|lago|montagna|aeroporto|fiera|universita|studentesc\w|student[ei]|studentess[ae]|lavorator[ei]|trasfertist[ai]|famigli[ae]|coppi[ae]|bambin[oi]|cane|cani|gatt[oi]|animal[ei]|ammessi|friendly|pet|"
    r"piscina|spa|colazione|wifi|wi|fi|aria|condizionata|vista|jacuzzi|idromassaggio|vasca|palestra|ristorante|mezza|pensione|completa|stell[ae]|"
    r"oggi|domani|dopodomani|stasera|stanotte|stamattina|mattin[ao]|mattinata|pomeriggio|sera|serata|adesso|subito|presto|tardi|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|weekend|fine|inizio|meta|prossimi|questo|questa|questi|queste|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|"
    r"capodanno|natale|pasqua|pasquetta|epifania|befana|ferragosto|immacolata|ognissanti|vacanz[ae]|estate|primavera|autunno|inverno|estiv[oaie]|invernal[ei]|"
    r"ciao|jack|salve|senti|scusa|grazie|favore|piacere|allora|ok|ehi|please|"
    r"morning|evening|afternoon|monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|june|july|august|september|october|november|december|price|prices|fare|fares|schedule|timetable|guide|help|have|wedding|concert|conference|buy|book|"
    r"find|me|look|looking|for|the|an|to|from|of|on|at|near|close|cheap|cheapest|best|good|nice|train|trains|room|rooms|flat|flats|apartment|apartments|house|rent|sale|night|nights|tomorrow|tonight|today|under|euros|two|people|next|last|first|need|want|want|show|is|there|are|what|which|how|much|and|with)")


_IN_DUE_PAROLE = re.compile(r"reggio (?:nell['’] ?)?emilia|reggio (?:di )?calabria|ascoli piceno|(?:la )?spezia|(?:san|santa|santo|sant['’]?) ?\w+(?: (?:di|del|della|dei|al|in) \w+)?|\w+ (?:terme|marittima|ligure|marche|del garda|dei marmi|del tronto|di savoia|di puglia|fontana)")
_DI_NUMERI = re.compile(r"\d+(?:mila|k|mq|e|euro|gg)?")
_IN_STAZIONE = re.compile(r"(?i)\b(?:santa maria novella|s\.? ?m\.? ?n\.?|santa lucia|piazza principe|porta (?:nuova|susa|garibaldi|genova|principe|romana|vescovo)|campo (?:di )?marte|rifredi|lambrate|rogoredo|brignole|ostiense|trastevere|campi flegrei|afragola|mergellina|cadorna|medio ?padana|scalo)\b")


def si_capisce_tutta(testo) -> bool:
    """Ogni parola e' di quelle che si usano per cercare un letto, un treno o una casa, o e' un posto vero."""
    from . import cerca_bene, stazioni
    if not isinstance(testo, str) or not testo.strip():
        return False
    v = cerca_bene.capisci(testo)
    posti = {p for t in (v.da, v.dove) if t and ("_".join(re.findall(r"[^\W_]+", _liscio(t))) in stazioni.NOMI or _IN_DUE_PAROLE.fullmatch(_liscio(t))) for p in re.findall(r"[^\W_]+", _liscio(t))}   # «Reggio Emilia»
    return all(_DI_NUMERI.fullmatch(p) or _SI_USANO.fullmatch(p) or p in posti or _un_luogo(m[0], p) for m in _PAROLA.finditer(_IN_STAZIONE.sub(" ", testo)) for p in (_liscio(m[0]),))
