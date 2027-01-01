"""Vuole che si faccia qualcosa, o vuole solo sapere? (26/12/2026)

Le regole di prima cercavano un verbo di cambiamento in qualunque punto: «dimmi quali sono doppi, tu non cancellare nulla» sembrava una richiesta di cancellare, e «i moduli firmati vanno in Moduli»,
«il cornetto passa a 1,40», «fattura per Bassi, 300 euro» non sembravano niente. Qui ogni frase si guarda per come e' fatta:
- fare():        la frase che chiede di cambiare, creare o spostare qualcosa: un ordine («spostala», «mi fai»), un desiderio («ne vorrei una per ogni anno»), come deve essere («vanno in», «passa a»,
                 «da oggi si chiama»), o solo nomi («word in pdf», «verbale di ieri, una pagina»). "" = nessuna;
- solo_sapere(): nessuna frase chiede di fare, e almeno una chiede di sapere: una domanda, «dimmi», «guarda se».
Quando non e' ne' l'una ne' l'altra non lo dice. Un ordine negato («non toccare»), dentro a una citazione o a un «se» non conta. Solo regole, sta sul server: vale per ogni computer."""
from __future__ import annotations

import re

from . import fine_sito, per_favore
from .quale_riga import liscio


def _s(t: str) -> str:
    """Senza doppie: «abassa», «anulla», «agiungi» si scrivono cosi' di fretta."""
    return re.sub(r"([a-z])\1", r"\1", t)


_L = r"(?:gliel[aeio]|gliene|mel[aeio]|mene|cel[aeio]|cene|tel[aeio]|vel[aeio]|l[aeio]|mi|ci|ne|gli)"
_ARE = _s("spost port riport tir salv risalv rinomin chiam cre copi ricopi incoll cambi modific aggiorn sistem risistem ordin riordin prepar stamp ristamp mand rimand invi compil segn registr prenot annull cancell elimin cestin butt caric scaric alleg trascin numer rinumer "
          "raggrupp separ smist archivi organizz riorganizz trasform adatt accorci allung tagli ritagli ruot gir raddrizz abbass alz rialz aument dimezz raddoppi scal lev impost attiv riattiv disattiv colleg scolleg install disinstall aggiust complet rinnov prorog fattur intest "
          "evidenzi color disegn scambi uniform impagin formatt duplic us post pubblic avvi riavvi lanci ferm blocc sblocc sincronizz conferm ricav acquist compr annot svuot liber proiett zipp firm assegn alline centr scont rincar arrotond ripristin recuper impacchett etichett programm "
          "pianific fiss rifiss anticip posticip rinvi ricalcol rielabor schiar unific concaten disinfett sbroglis sfoltis metta ingross restaur cataloga catalog detagli elabor abbon iscriv racchiud reimpost ripul semplific traslad affianc allarg stacc attacc inoltr replic abilit disabilit accoppi "
          "sospend congel tolla classific esport import mascher oscur nomin denomin perfezion simul decor illustr ricre rifinis storn accredit addebit denunc contrassegn depenn spunt").split()
_ERE = _s("mett rimett permett scriv riscriv trascriv iscriv corregg ricorregg aggiung raggiung divid suddivid chiud richiud accend riaccend rispond riduc produc riproduc traduc introduc rimuov muov comprim sopprim estend disting stend raccogl togl sciogl spegn string restring sospend deduc convinc append includ esclud concedi "
          "distruggi racchiud rend provved riassum predispon dispon ricompon").split()
_IRE = _s("riemp convert invert esegu cuc spedisc serv copr scopr ricopr").split()
_IMPERATIVO = re.compile(
    r"\b(?:(?P<are>" + "|".join(sorted(set(_ARE), key=len, reverse=True)) + rf")(?:a(?P<l1>{_L})?|i(?P<lei>)(?:no)?|ate(?P<l4>{_L})?)"
    r"|(?P<ere>" + "|".join(sorted(set(_ERE), key=len, reverse=True)) + rf")(?:i(?P<l2>{_L})?|a(?P<lei2>)(?:no)?|ete(?P<l5>{_L})?)"
    r"|(?P<ire>" + "|".join(sorted(set(_IRE), key=len, reverse=True)) + rf")(?:i(?P<l3>{_L})?|a(?P<lei3>)(?:no)?|ite(?P<l6>{_L})?)"
    rf"|(?!(?:cap|prefer|sugger|chiar|fin|r[ei]|percep|garant|impaz)isci\b)[a-z]{{2,12}}isc(?:i(?P<l7>{_L})?|a(?P<lei7>))"
    rf"|(?:ri)?(?:fai|fa'|fac?i(?:l[aeio]|mi)?|fal[aeio]|fane|famel[aeio]|facel[aeio]|fagliel[aeio]|fami|fate(?:l[aeio]|mi|ne)?)(?P<fare>)|(?:ri)?facia(?:no)?(?P<lei8>)"
    rf"|disdici(?P<d>{_L})?|disdica|estrai(?P<e>{_L})?|estraga|togliete|tolga(?P<lei9>)|spenga(?P<lei10>))\b")
# «Spostamela», «mandagliele»
_CON_DUE = re.compile(r"\b(?!(?:di|leg{1,2}[ie]|spieg[ah]i?|mostr[ai]|trov[ai]|rac{1,2}ont[ai]|ricord[ai]|fid[ai]|cerc[ah]i?|control{1,2}[ai]|guard[ai]|cont[ai]|calcol[ai]|elenc[ah]i?|indic[ah]i?|conferm[ai]|consigli?a?|rias{1,2}um[ie]|promet{1,2}i)[mtcg])[a-z]{2,12}[aei](?:[mtc]el[aeio]|gliel[aeio]|gliene|mene|cene)\b(?!\')")
_INFINITO = re.compile(r"\b(?:(?:" + "|".join(sorted(set(_ARE), key=len, reverse=True)) + rf")ar(?:e|si|{_L})|(?:" + "|".join(sorted(set(_ERE), key=len, reverse=True)) + rf")er(?:e|si|{_L})|(?:" + "|".join(sorted(set(_IRE), key=len, reverse=True)) + rf")ir(?:e|si|{_L})"
                       rf"|[a-z]{{2,12}}ir(?:l[aeio]|mel[aeio])|(?:un|inser|sostitu|restitu|pul|costru|distribu|ripart|ingrand|rimpicol|defin|sped|riun|trasfer|amorbid|arich|chiar|schiar|forn|agred|abel)ire|(?:ri)?far(?:e|{_L})|disdir(?:e|{_L})|(?:tradu|ridu|produ|riprodu)r(?:e|{_L})|estrar(?:e|{_L})|toglier(?:e|{_L})|meter(?:e|{_L})|retificar(?:e|{_L}))\b")
# «Apri il gestionale» e' guardare; «apri una scheda nuova», «apri una segnalazione» no.
_APRI_NUOVO = re.compile(r"\b(?:apri(?:mi)?|apra|aprire|aprirmi|aprimi) (?:(?:un|una|un'|anche|sub\w+|due|tre) ?)*(?:nuov\w \w+|\w+ nuov\w|scheda (?:per|a nome|cliente|nuova|intestata)|pratic\w|segnalazion\w|ticket|richiest\w|posizion\w|contestazion\w|reclam\w|sinistr\w|vertenza)\b")
# «Il segnale piu' forte», «le mandi»: con un articolo davanti e' un nome.
_ARTICOLO = re.compile(r"(?:^|\b)(?:il|lo|la|i|gli|le|l'|un|uno|una|un'|del\w{0,2}|al\w{0,2}|dal\w{0,2}|nel\w{0,2}|sul\w{0,2}|dei|degli|nei|negli|sui|sugli|di|con|ogni|quel\w{0,2}|quei|quest\w|mi[oae]|tu[oae]|su[oae]|piu'?|molt\w|alcun\w)$")
# Dopo queste un infinito e' una richiesta.
_CHIEDE_DI = re.compile(r"(?:\b(?:puoi|potresti|potete|potreste|puo|potrebbe|riesci a|riusciresti a|devi|dovresti|deve|dovrebbe|bisogna|bisognerebbe|ocore|ocorerebe|c'e da|ci sono da|ci sarebbe da|ho bisogno di|avrei bisogno di|abbiamo bisogno di|vorei|voglio|vogliamo|voremo|volevo|volevamo|dovrei|devo|dobbiamo|dobiamo|"
                        r"ti chiedo di|le chiedo di|vi chiedo di|chiedo di|chiederei di|provvedi a|ricordati di|prova a|basta|mi piacerebbe|sarebbe da|e da|sono da|cortesia di|gentilezza di|favore di|piacere di|serve|servirebbe|tocca|toca)(?: (?:un po|solo|anche|poi|subito|adesso|ora|gentilmente|per favore|per piacere|pure|proprio|quindi|prima|a|di))*"
                        r"(?: (?:mi|me|ce|ci|lo|la|li|le|ne|gli|glielo|gliela))*|(?:^|[,;:.(]) ?(?:\d{1,2}[.)] ?)?(?:e |poi |e poi |infine |anche )?)\s?$")
_DEVO = re.compile(r"\b(?:devo|dovrei|dobiamo|voglio|volevo)\b")
# «non prenotare», «prima di», «se sposto», «chi ha», «che sposta»: non e' un ordine
_NEGATO = re.compile(r"\b(?:non|senza|mai|nemmeno|neanche|neppure|ne|evita di|prima di|invece di|dopo|dopo aver|appena|piu che|oltre a|per)(?: (?:me|te|ce|se|gli|mi|la|lo|le|li|ci|si|vi|ne|ancora|piu|stare a|dover|poter)){0,3} $")
_DIPENDE = re.compile(r"\b(?:se|che|chi|quando|come|dove|dov'|quant\w|qual\w?|perche|cosa|cos'|mentre|finche|apena|cui|ogni volta|sempre)\b")
# «Per ogni ospite che arriva questo fine settimana scrivi…»: quel «che» e' gia' finito
_CHE_FINITO = re.compile(r"\b(?:che|chi|dove|quando) (?:\w+ ){1,4}?(?:(?:quest\w|il|la|ogni|ogi|di) )?(?:fine setimana|setimana|mese|ano|ogi|domani|ieri|sera|matina|notte|note|sotto|sopra|prima|dopo|soli|sole|cosi)$|"
                          # «nell'agenda di gennaio che sta sul desktop sposta Marini alle 17»: dice dove sta, e poi l'ordine (26/12/2026)
                          r"\bche (?:sta|stano|si trova(?:no)?|e'?|sono|ho|hai|abiamo|c'e'?|ci sono|trovi|vedi|(?:ho|hai|abiamo) (?:meso|salvato|lasciato)) (?:gia'? )?(?:sul|sula|nel|nela|nei|nele|in|dentro)'? ?(?:il |la |i |le )?"
                          r"(?:mio |mia |miei )?(?:desktop|scrivania|documenti|download|scaricati|computer|pc|cartela(?: (?!sposta|meti|cambia|cancela|togli|scrivi|copia)\w+){0,2})$")
_TAGLIO = re.compile(r"[,;:!?()\n–—]|\.(?!\w)| - |\b(?:e|ed|poi|ma|pero|quindi|alora|anzi|o|opure|inoltre|infine|dopodiche|grazie|cosi)\b")
_COMPLEMENTO = re.compile(r"^(?:n?el\w{0,2}|n?eg\w+|nei|in|su|sul\w{0,2}|sui|sugli|da|dal\w{0,2}|dai|dagli|del\w{0,2}|dei|degli|di|a|al\w{0,2}|ai|agli|con|col|per|tra|fra|dentro|sopra|soto|dopo|entro|oltre|davanti|dietro|acanto|vicino|fuori|prima|in fondo|in cima|fino|al posto|quel\w{0,3}|quest\w|tut\w)\b")
_PRIMA_DI_UN_ORDINE = re.compile(r"(?:^|\b)(?:tu|per favore|per piacere|per cortesia|cortesemente|gentilmente|adesso|ora|subito|dopo|anche|eco|scusa|scusami|senti|jack|ciao|ok|alora|dai|domani|ogi|stasera|intanto|prima|inoltre|di qua|di la|pure|bene|buongiorno|buonasera|salve|si'|no|bravo)$")
_PRONOME = re.compile(r"(?:^|\b)(?:mi|me|ce|ci|gli|lo|la|li|le|ne|glielo|gliela|gliene)$")
# «Domani Carla porta i dolci»: il nome davanti e' chi lo fa. «Nella cartella Cresime sposta»: no
_CHE_COSA_E = re.compile(r"(?i)^(?:cartell\w|sottocartell\w|file|foglio|documento|programma|gestionale|sito|app|scheda|sezione|colonna|riga|in|da|su|a|di|ne[lgi]\w*|da[lgi]\w*|su[lgi]\w*|de[lgi]\w*|tra|fra)$|[»\"”]$|\.\w{2,4}$")
_SUOI = re.compile(r"^(?:il|lo|la|l'|i|gli|le|un|una|uno|un'|mi[aeo]|miei|tu[aeo]|su[aeo]|nostr\w|lor\w|mio|lui|lei|loro|noi|voi|io|ogn\w+|nesun\w?|qualcun\w?|qualche|alcun\w|molt\w|tant\w|poch\w)\b")
_INFO_FARE = re.compile(r"^(?:fami|fai|fac\w*|farmi|fane|fate\w*) (?:un po |anche |solo |subito )?(?:veder|saper|capir|l'esempi|un esempi|qualche esempi|un'idea|il cont|i cont|la soma|il calcol|due cont|un cont|un favor|un piacer|la cortesia|presto|con calma|pure|atenzion|caso|come se|finta|bene|bravo|vedere)")
_COME_NOMI = re.compile(r"^(?:copia|modifica|stampa|segni|registri|cambi|sistema|archivi|carica|butti|segna|prova|porta|scala|lista|usa|usi|taglia|tagli|post|posta|gira|giri|firma|leva|programma|programmi|centro|centri|numeri|numera|salvi|colora|colori|disegni|disegna|scarica|scarichi|conferma|conferme|aperta|apra|mandi|manda|crea|libera|liberi|"
                        r"fisa|intesta|ferma|fermi|blochi|bloca|sconti|sconta|importa|importi|cataloga|cataloghi|spunta|spunti|nomina|nomini|nomi|scambi|scambia|invii|invia|inviti|invita|riga|righe|copie|alza|cancela|cancelo|cancelli|ordini|ordina|asegna|asegni|serva|servi|copra|copri|cuci|cucia|alega|alegati|metta|raduna|mota|unifica|avvii|avii|"
                        r"prepara|prepari|compra|compri|rinvia|rinvii|riduci|meta|racolta|scelta|legga|leghi)$")

# ---- come deve essere
_FILE = re.compile(r"\b(?:file|cartel\w|fot[oi]\w*|imagin\w|document\w|pdf|word|excel|scansion\w|modul[oi]|ricevut\w|scontrin\w|fatur\w|contrat\w|bolet\w|video|audio|registrazion\w|spartit\w|verbal\w|disegn\w|relazion\w|tesi|curriculum|desktop|scaricat\w|download|scrivania|\w+\.(?:docx?|xlsx?|pdf|txt|jpe?g|png|csv|zip|mp[34]))\b")
_PARTICIPIO = r"[a-z]{2,14}(?:at|ut|it|es|ot|et|ert|unt|int|ost|ols|olt|ort)[aeio]"
_DEVE_ESSERE = re.compile(
    rf"\b(?:va|van?no|vano|andrebbe|andrebe|andrebbero|andreb\w+) (?:anche |poi |solo |tut\w |subito |prima |ancora |pure )?(?!(?:bene|via|bne|avanti|d'acordo|fatto notare)\b)(?:{_PARTICIPIO})\b(?! bene)"
    r"|\b(?:ci |ne )?dev(?:e|ono|on) (?:esser\w*|star(?:e|ci)|finir(?:e|ci)|andar(?:e|ci)|diventar\w*|chiamarsi|aver(?:e|ci)|contener\w*|pasar\w*|tornar\w*|comparir\w*|aparir\w*|entrar\w*|intitolar\w*|scender\w*|salir\w*|restar\w*|rimaner\w*|aumentar\w*|diminuir\w*|cambiar\w*|sparir\w*|aprirsi|chiudersi|spegnersi|acendersi|suonar\w*|risultar\w*|leger(?:si|e)|figurar\w*|ariv\w* (?:al?|in|via|da|al\w{0,2}|presso|alle))\b"
    r"|\bda (?:ogi|ora|adeso|domani|ieri|lunedi|gena\w+|febra\w+|mar[zt]\w+|april\w|magi\w|giugn\w|lugli\w|agost\w|setembr\w|otobr\w|novembr\w|dicembr\w|quest'ano|quest\w (?:mese|setimana)|ora in poi|adeso in poi) (?:in poi )?(?:si chiam\w+|e'?|sono|cost\w+|divent\w+|non e'?|pag\w+|ha|ci lavora|sta|stano)\b"
    r"|\bpas(?:a|ano|erebe|erebero) (?:a|al|ale|ai|da|dal|dale) (?:\w+ ){0,3}?(?:\d|€|un[oa]? |due |tre |quatro |cinque )"
    r"|\bnon (?:e'?|sono|era|erano|si chiama|si chiamano|c'e'?|ci sono) (?:piu'? )?[^.;!?]{1,50}?(?:,| ma | bensi | e invece | invece )"
    r"|\bnon (?:e'?|sono|c'e'?|ci sono|viene|vengono|lavora|abita) piu\b"
    r"|\bnon [a-z]{3,20} ma [a-z]{3,20}\b"
    r"|\b(?:e'|sono) (?:stat\w |gia'? stat\w )?(?:rinviat|spostat|anticipat|posticipat|rimandat|slitat|cambiat|diventat|salit|sces|pasat)\w (?:d?al\w{0,2}|da|a|in|di) (?:\w+ ){0,2}?\w*"
    r"|\b(?:una|un'altra|due|tre|quatro|cinque|sei|\d{1,2}) (?:soto)?cartel\w,? (?:\w+ ){0,2}?(?:per|a) (?:ogni|ognun\w|ciascun\w|clas\w|an[oi]|mes[ei]|client\w|tipo|\w+)\b")
_IN_CARTELLA = re.compile(r"\b(?:va|van?no|vano|van|devono|deve) (?:tut\w (?:quant\w |e (?:due|tre) )?|anche |poi |mes\w |pure )?(?:in|nel\w{0,2}|nei|negli|dentro|soto|sopra|al|ala|ale|a|su|sul\w{0,2}|insieme|qui|li)\b")
_VUOLE = re.compile(r"\b(?:vorei|voremo|voglio|vogliamo|volevo|volevamo|mi serv\w{1,6}|ci serv\w{1,6}|serve|servono|servirebe\w{0,3}|ci vuole|ci vogliono|ci vorebe\w{0,3}|mi ocor\w{1,5}|ho bisogno|avrei bisogno|abiamo bisogno|mi piacerebe|manca|mancano)\b(?P<dopo>[^.;!?\n]{0,80})")
_VUOLE_SAPERE = re.compile(r"^(?: \w+){0,2}? (?:saper|farci un|capir|veder|farmi un|conoscer|un'idea|un consigli|un parer|un'informazion|chi\b|che cosa|cosa\b|quant|quand|dove\b|se\b|il numer|la risposta|la riga|la data|solo la|solo il|solo un|un aiut|una mano|dirt|chieder|dormir|andar|mangiar|vender|comprar|far capir|lavorar|imparar|una spiegaz)")
_SBAGLIATO = re.compile(r"\b(?:e'|sono|era|erano|hano|ha|c'e'|ci sono|ho mes[oa]|ho scrit[oa]) (?:\w+ ){0,5}?sbagliat\w\b|\b(?:ho|abiamo|ha|hano|avevo) sbagliato (?:a scriver\w*|a meter\w*|il|lo|la|l'|i|gli|le|un|una|cartel\w|nome|data|giorno)\b|"
                         r"\bc'e' (?:scrito|meso|segnato) [^.;!?\n]{1,40}? (?:ed?|ma|e invece|invece|mentre) (?:e'|era|sono|dovrebe|va|devono)(?!\w)")
_DA_FINIRE = re.compile(r"\b(?:ho|abiamo|c'e'|ci sono|ci sarebe\w{0,3}|avrei|resta|restano|rimane|rimangono) (?:\w+ ){1,4}?da $")
# «Non voglio più che si apra da solo», «non deve più suonare»; «non voglio che tocchi niente» invece e' un divieto
_NON_PIU = re.compile(r"\bnon (?:voglio|vogliamo|vorei|voremo|deve|devono|mi serve|ci serve|si deve|dovrebe) piu'?\b|\bnon (?:voglio|vogliamo|vorei|voremo) che (?!(?:tu|toc|cambi|spost|cancel|modific|scriv|mand|lo sapia|si sapia)\w*)\w+")
_LEI_VUOLE = re.compile(r"\bvuole (?:un\w? )?(?:\w+ )?(?:pagin\w+|fogli\w+|elenc\w|list\w|tabel\w+|leter\w+|relazion\w|copi\w|schem\w|riasunt\w|calendari\w|documento|presentazion\w|preventiv\w)\b|\bvuole che\b")

# «Riesci ad accorciare…», «la pregherei di redigere…», «avrebbe la cortesia di ricollocare…»: chi chiede così vuole che sia fatto, qualunque verbo ci sia, tranne quelli che si accontentano di una risposta
_A_TE = re.compile(r"(?:\b(?:puoi|potresti|potete|potreste|riesci ad?|riusciresti ad?|riesce ad?|riuscirebe ad?|ti chiedo di|le chiedo di|vi chiedo di|(?:le |ti |vi )?chiederei di|(?:la|ti|vi) prego di|(?:la|ti|vi) pregherei di|si prega di|(?:cortesia|gentileza|bonta) di|(?:mi )?fa(?:i|resti|rebe) (?:il|un) (?:favore|piacere) di|"
                   r"sarebe posibile|sarebe il caso di|sarebe da|ti dispiace|le dispiace|le dispiacerebe|ti dispiacerebe|dovresti)|(?:^|[,;:.!?] ?|\b(?:lei|gentile \w+|buongiorno|buonasera|salve|jack) )(?:potrebe|dovrebe))"
                   r"(?: (?:un po'?|solo|anche|poi|subito|adeso|ora|gentilmente|cortesemente|per favore|per piacere|per cortesia|pure|proprio|quindi|prima|mi|me|ce|ci|lo|la|li|le|ne|gli|glielo|gliela))* (?P<verbo>[a-z]{2,16}[aeiou]r(?:e|l[aeio]|mi|ci|ne|gli|si|mel[aeio]|gliel[aeio]|cel[aeio])|[a-z]{2,10}ur(?:re|e))\b")
_NON_E_FARE = re.compile(r"^(?:dir|spiegar|saper|mostrar|leger|rileger|trovar|cercar|controlar|verificar|guardar|veder|riveder|consigliar|sugerir|indicar|elencar|contar|calcolar|aiutar|ricordar|confermar|confrontar|racontar|parlar|capir|imaginar|pensar|creder|eser|aver|star|andar|venir|tornar|fidar|dar|chiarir|ilustrar|descriver|"
                         r"insegnar|informar|avisar|stimar|valutar|giudicar|riconoscer|tradur|piover|nevicar|succeder|capitar|servir|durar|costar|bastar|dipender|continuar|provar|aspetar|scusar|perdonar|far|recitar|cantar|giocar|dormir|uscir|partir|mangiar|bever|rilasar|stupir|ignorar|evitar|contener|contenere)")
# «Gli zii preferirebbero…» no; «i link preferirei si aprissero con l'altro browser» sì
_PREFERISCE = re.compile(r"\b(?:preferirei|gradirei|mi farebe comodo|mi farebero comodo|farebe comodo|sarebe comod[oa]|sarebe pi?u comod[oa]) (?:che|si|se|avere|averl[aeio]|aver|un|una|fos\w+|trovare|trovarl[aeio])\b")
_HA_BISOGNO = re.compile(r"\b(?:ha|hano|avrebe|avrebero) bisogno d(?:i|el\w{0,2}|ei|egli) (?:\w+ )?(?:nom[ei]|titol[oi]|numer[oi] di pagina|indice|copertina|firm\w|dat[ae]|intestazion\w|ritoc\w+|revision\w|corezion\w|sistemata|ordine|aggiornament\w|agiornament\w|pas\w{2}word|colon[ae]|ripasat\w)\b")

# ---- solo nomi
_DOCUMENTO = (r"(?:leter(?:a|ina)|verific[ah]e?|sched\w|schedin\w|scalet\w|preventiv\w|fatur\w|ricevut\w|relazion\w|calendari\w|tabel(?:a|e|ina)|elenc\w|list\w|volantin\w|locandin\w|bigliet\w+|invit[oi]|menu|verbal\w|disdet\w|reclam\w|contrat\w|curriculum|cv|discors\w|cartel(?:o|i|lone)|etichet\w|"
              r"presentazion\w|slide\w?|riasunt\w|quiz|eserciz\w|cruciverba|cacia al tesoro|modul[oi]|atestat\w|diplom\w|map[ae]|orari\w?|turni|inventari\w|catalog\w|glosari\w|questionari\w|comunicat\w|convocazion\w|avis[oi]|manifest\w|pieghevol\w|brochure|segnaposto|tesera|tesere|pergamen\w|foglio (?:firm|present|turn)\w*|"
              r"registr[oi]|prospet\w|promemoria|biglietin\w|cartolin\w|letera|sommario|scritta|poesi\w|filastroc\w|raconto|storiel\w|piano|programma di|libreto|manual\w|istruzion\w)")
_SOLO_NOMI = re.compile(rf"^\W*(?:(?:buongiorno|buonasera|ciao|salve|jack|alora|per favore|urgente|senti)\W+)*(?:(?:un|una|uno|un'|il|la|lo|le|i|gli|due|tre|quatro|cinque|\d{{1,3}}|nuov\w|bel\w?|sempli\w+|mini)\W+){{0,3}}{_DOCUMENTO}\b(?P<dopo>.*)$", re.S)
# «Il contratto è contratto.txt nei Documenti», «la scheda sta sul desktop»: dice qual e' e dove sta, non che ne vuole uno (1/1/2027)
_QUAL_E_DOVE = re.compile(rf"^\W*(?:(?:il|la|lo|l'|le|i|gli) ?)(?:\w+ ){{0,1}}{_DOCUMENTO}(?: \w+){{0,4}}? (?:e'|sta|stano|sono|si trova|si chiama|ce l'ho|l'ho)(?: \w+)? ?(?:nei|nel|nela|nele|sul|sula|in|su|[«\"]?[\w' -]{{1,60}}\.\w{{2,5}})(?:\b|$)"
                          r"|^\W*[\w' -]{1,60}\.(?:docx?|xlsx?|xlsm|pdf|txt|csv|odt|ods|rtf|md|pptx?)\b[»\"]?(?:,? (?:nei|nel|nela|nele|sul|sula|in|tra i|fra i) [\w ]{1,40})?\W*$")
_HA_UN_VERBO = re.compile(r"^(?:\W*+\w++){0,7}?\W*+(?:e'|era|erano|sono|sara|ha|hano|aveva\w*|ci sono|dice|dicono|scade|scadono|sta|stano|non|mi|ci|gli|si|vi|ti|risulta\w*|dove|quando|quanto|costa\w*|parla\w*|manca\w*|viene|vengono|arriva\w*|ariva\w*|funziona\w*|serve|piace\w*)\b")
_FORMATI = r"(?:word|docx?|pdf|jpe?g|jpg|png|excel|xlsx?|csv|mp3|mp4|wav|odt|ods|pptx?|power ?point|heic|tif\w*|gif|txt|webp|avi|mov|epub)"
# Un messaggio senza verbi che dice com'e' il risultato: «quattro copie della locandina», «le tesine in pdf, tutte e nove», «logo nuovo sulla carta intestata al posto del vecchio», «spartiti dal desktop alla cartella Coro»
_UN_VERBO = re.compile(r"\b(?:e'|era|erano|sono|sei|siamo|siete|sara|sarano|fosi?e?|ha|ho|hai|abiamo|avete|hano|aveva\w*|ci sono|c'e'?|dice|dicono|dico|scade|scadono|sta|sto|stai|stiamo|stano|mi|ti|si|vi|risulta\w*|dove|quando|quant\w|chi|perche|come mai|cost[ai]\w{0,3}|parl[aoi]\w{0,3}|manca\w{0,2}|viene|vengono|ariv[aoi]\w{0,2}|funziona\w{0,2}|"
                       r"serve|piace\w*|poso|puo|posono|deve|devo|devono|voglio|vorei|vuole|fa|facio|fano|va|vado|vano|penso|credo|so|sai|capisco|ricordo|conviene|bisogna|leg[eo]|scrivo|trovo|vedo|uso)\b")
_QUANTI = r"(?:un|una|un'|due|tre|quatro|cinque|sei|sete|oto|nove|dieci|venti|cento|\d{1,3})"
_COM_E_FATTO = re.compile(rf"\b{_QUANTI} copi[ae] (?:\w+ )?(?:di|del\w{{0,2}}|dei|degli|a colori|in)\b|\bin (?:formato )?\.?{_FORMATI}\b|\bal posto (?:del\w{{0,2}}|di|dei|degli)\b|\bin (?:corpo|grasetto|graseto|neretto|nereto|corsivo|maiuscol\w|minuscol\w|stampatel\w|bianco e nero|orizontale|verticale)\b|\bnel cestino\b|"
                          rf"\bda(?:l|la|le|i|gli|l')? [^.,;:!?\n]{{2,50}}? (?:a|ala|al|ale|ai|in|nela|nel|nele|nei) (?:cartel\w|[^.,;:!?\n]{{2,40}})\b")
_CONVERSIONE = re.compile(rf"\b\.?{_FORMATI}\b(?: \w+)? (?:in|a) \.?{_FORMATI}\b")
_DA_A = re.compile(r"^\W*da(?:l\w{0,2}|i|gli)? [^.,;:!?\n]{2,60}? (?:a|in|al\w{0,2}|nel\w{0,2}) [^.;:!?\n]{2,60}")
_IN_MAIUSCOLO = re.compile(r"(?:^|[,;:.!?]\s|\b[eE]\s)(?:[^\s,;:.!?]+\s){1,16}?in\s(?=[A-ZÀ-Ý])")

# ---- sapere
_INFO = re.compile(r"\b(?:dim[ei]|dimelo|dici|dica|diteci|dirmi|dirlo|dirci|mi sai dire|mi dici|leg[ig](?:mi|melo|ermi)?|legermi|mostra\w{0,4}|trova(?:mi|melo|mela|la|lo|li|le)?|trovarmi|cerca(?:mi|lo|la|li|le)?|cerchi|cercarmi|controla(?:mi|re|lo|la)?|verifica|guarda(?:mi|re|ci)?|vedi|veda|spiega(?:mi|re|melo)?|elenca(?:mi)?|conta(?:mi|re|li|le)?|calcola(?:mi|re)?|confronta(?:mi|li|le)?|ricordami|"
                   r"consigliami|consigli|sugerisci\w*|indicami|informami|(?:fami|fai|farmi) (?:un po )?(?:veder\w*|saper\w*|capir\w*|un'idea)|(?:vorei|voglio|devo|volevo|voremo|vogliamo|mi serve|mi basta|mi interesa|mi interesa\w*|bisogno di|per|solo|giusto per|avrei bisogno di) (?:solo |proprio |anche )?(?:capir\w*|saper\w*|veder\w*|farmi un'idea|conoscer\w*)|"
                   r"mi basta|mi interesa\w*|una (?:domanda|informazione|curiosita)|un'informazione|secondo te|curiosita)\b")
_DOMANDA = re.compile(r"^\W*(?:(?:e|ma|senti|alora|scusa|ciao|no|eco|poi|jack|ascolta|sai|mi sai dire|dimi|buongiorno|buonasera|salve|scusi|ehi|oh|quindi)\W+){0,3}(?:chi|cosa|cos'|che cosa|che (?:ora|giorno|tipo|diferenza|ano|mese|numero|prezo)|qual\w?|quando(?! (?!(?:poso|devo)\b)(?:\w{2,14}o|hai|sei|si \w+|il \w+ si)\b)|quant\w|dove|dov'|come|perche|c'e|ci sono|e vero|si puo|esiste|in (?:che|qual\w)|a (?:che|chi|qual\w)|di (?:chi|che|quant\w)|"
                      r"da (?:quando|quant\w|dove|chi)|per quant\w|con chi|conviene|e meglio|meglio|vale la pena|poso|posono|posiamo)\b")
_CITATO = re.compile(r"«[^»\n]{0,300}»|“[^”\n]{0,300}”|\"[^\"\n]{0,300}\"")


# ---- «nomi dei file: niente spazi, tutto minuscolo», «fatture dei fornitori: pagate di qua, da pagare di la'»
_TITOLO_E_REGOLA = re.compile(r"^\W*(?:(?:buongiorno|buonasera|ciao|salve|jack|alora|per favore|senti)\W+)*(?:(?:i|gli|le|il|la|lo|l'|tut\w|quest\w|quel\w{0,2}|dei|delle) )*(?:nom[ei]|titol[oi]|file|foto|cartel\w|document[oi]|fatur\w|fatutre|scansion\w|pdf|video|ricevut\w|scontrin\w|bolet\w|"
                             r"map[ae]|modul[oi]|contrat[oi]|colon[ae]|prez[oi]|listin[oi]|download|scaricat[oi]|desktop)\b[^:.!?]{0,70}: ?(?=\w)(?P<regola>.*)$", re.S)
# Un ordine che si puo' accontentare scrivendo la risposta in chat, se non dice dove metterla.
_SCRIVE = re.compile(r"^(?:ri)?(?:scriv|fa|fac|prepar|cre|elabor|compon|riasum|asum|redig|redat|predispon|predispor|stil|aboz|stend|formul|ide|traduc|tradu|disegn|trascriv|ricav|calcol|tir|invent|dam|dat)")
_DA_QUALCHE_PARTE = re.compile(r"\b(?:salv\w{1,6}|stamp\w{1,6}|chiamal[oaie])\b|\b(?:in|nel\w{0,2}|nei|sul\w{0,2}|su|dentro|come|a) (?:(?!di |del|da |dal)\w+ ){0,3}?(?:cartel\w|sotocartel\w|desktop|scrivania|file|fogli[oa]|excel|word|pdf|power ?point|csv|programma|gestionale|sito|registro|calendario|agenda|modulo|quaderno|elenco|tabela|document[oi]|"
                              r"pendrive|chiaveta|disco|[\w-]{1,60}\.(?:docx?|xlsx?|pdf|txt|csv|odt|pptx?|jpe?g|png|test|it|com))\b|\b(?:un|una|un'|due|tre|quatro|cinque|\d{1,2}|il|la) ?(?:\w+ )?(?:file|fogli[oa]|document[oi]|excel|word|pdf|cartel\w|modul[oi])\b(?! (?:di|del\w{0,2}|che) )")
# «In Archivio storico», «in Musica/Da studiare», «dal programma delle fatture»
_IN_UN_POSTO = re.compile(r"\b(?:[Ii]n|[Nn]ella|[Nn]el|[Dd]entro|[Aa]) (?:[A-ZÀ-Ý]\w+|\w+)/\w|\b(?:[Ii]n|[Nn]ella|[Nn]el|[Dd]entro) [A-ZÀ-Ý][a-zà-ù]\w+|\b(?:da|con) il (?:programma|gestionale)\b|\bda(?:l|lla|ll')\s?(?:programma|gestionale|app|sito)\b|\bnom[ei] de(?:i|lle|l|lla) (?:file|cartell\w|foto|document\w)\b")
# Una finestra davanti alle altre: non cambia niente.
_SOLO_DAVANTI = re.compile(r"\b(?:davanti|in primo piano|a (?:tuto|pieno) schermo|a schermo intero|a sinistra|a destra|di fianco|acanto)\W*$")


_PORTA_DAVANTI = re.compile(r"\b(?:port|met)\w{1,8} (?:davanti|in primo piano|avanti|qui) (?:a tute |a tuti )?(?:il|la|lo|l'|i|gli|le|quel\w*|quest\w*|word|excel)\b(?!.{0,80}\b(?:cartela|desktop|cestino)\b)")


def _frasi(chiesto: str) -> list[str]:
    tutte = []
    for f in re.split(r"(?<=[.!?;])\s+|\n+", chiesto[:6000]):
        if f.rstrip("»”\")' ").endswith("?") and ": " in f:   # «Manda un messaggio al gruppo: a che ora ci vediamo?»: la domanda e' il messaggio
            prima, _due, f = f.partition(": ")
            tutte.append(prima)
        tutte.append(f)
    return [f for f in tutte if f.strip()]


def _piatta(frase: str) -> str:
    """Minuscola, senza accenti e senza doppie; «è» resta «e'», «sì» resta «si'». Tante parole quante erano."""
    frase = re.sub(r"\b[eE][`´’](?!\w)|\b[èéÈÉ](?!\w)", "e'", re.sub(r"\b([sS])[ìí](?!\w)", r"\1i'", frase))
    return " ".join(_s(liscio(frase).replace("’", "'")).split())


def _parola_prima(scritta: str, t: str, dove: int) -> tuple[str, str]:
    """Le due parole scritte davanti a quel punto, con le loro maiuscole."""
    k, parole = t.count(" ", 0, dove), scritta.split()
    return (parole[k - 2] if 2 <= k <= len(parole) else ""), (parole[k - 1] if 1 <= k <= len(parole) else "")


_DOPO_NEL = re.compile(r"\b(?:nel\w{0,2}|al\w{0,2}|dal\w{0,2}|del\w{0,2}|sul\w{0,2}|nei|negli|ai|agli|dai|dagli|dei|degli|sui|sugli|col|di|da)$")


def _un_ordine(t: str, scritta: str) -> str:
    """Il verbo di un ordine vero: non negato, non dopo «se» o «chi», non «il comune segna». "" = nessuno."""
    for m in list(_CON_DUE.finditer(senza := " ".join(liscio(scritta).split())))[:6]:
        if not _NEGATO.search(senza[:m.start()]):
            return m[0]
    for m in list(_IMPERATIVO.finditer(t))[:40]:
        prima, gruppi = t[:m.start()], m.groupdict()
        if _NEGATO.search(prima) or _INFO_FARE.match(t[m.start():]) or m[0].startswith("riasum") and not _IN_UN_FILE.search(t):   # «riassumi il file clienti.txt nei Documenti»: basta dirglielo
            continue
        tagli = list(_TAGLIO.finditer(prima))
        pezzo = prima[tagli[-1].end():].strip() if tagli else prima.strip()
        if any(gruppi.get(k) for k in ("l1", "l2", "l3", "l4", "l5", "l6", "l7", "d", "e")):   # «spostala», «mettimi»; «il segnale» no
            if _ARTICOLO.search(pezzo):
                continue
            return m[0]
        if m["fare"] is not None:
            if re.search(r"\b(?:se|come|chi|quando|che|perche) (?:\w+ )?$", pezzo + " "):
                continue
            return m[0]
        if _DIPENDE.search(pezzo) and not _CHE_FINITO.search(pezzo):
            continue
        nome = bool(_COME_NOMI.match(m[0]))
        if nome and re.match(r" (?:e'|era|erano|sono|ha|hano|del\w{0,2}(?! \d)|di|dei|degli|non)\b", t[m.end():]):   # «copia di», «la stampa e'»; «alza del 4%» no
            continue
        nome = nome and not re.match(r" (?:il|lo|la|l'|i|gli|le|un|una|un'|quest\w|quel\w{0,2}|tut\w) ?\w", t[m.end():])   # «gli usi» no, «usi la stampante del secondo» si'
        lei = any(gruppi.get(k) is not None for k in ("lei", "lei2", "lei3", "lei7", "lei8", "lei9", "lei10"))
        if _PRONOME.search(pezzo):   # «la togli», «mi sposti»; ma «lo porta mio fratello» no
            if m["are"] is None or lei:
                return m[0]
            continue
        if _DOPO_NEL.search(pezzo):   # «nel programma della palestra», «dalla stampa»: e' un nome
            continue
        if lei and not (not nome and (not pezzo or _COMPLEMENTO.match(pezzo) and not _FINITO.search(pezzo) or _PRIMA_DI_UN_ORDINE.search(pezzo) and not _SUOI.match(pezzo))):   # «Metta»; «segni», «cambi» sono anche nomi. «Nella scheda del gatto Briciola aggiunga…» si'
            continue
        if not pezzo or _PRIMA_DI_UN_ORDINE.search(pezzo) and not _SUOI.match(pezzo):
            return m[0]
        if m["are"] is None and not lei:   # «metti», «togli», «apri»: a chi parla, sempre («il logo metti in alto»)
            return m[0]
        if _COMPLEMENTO.match(pezzo) and not re.search(r"\b(?:il|lo|la|i|gli|le|l'|un|una|uno|del\w{0,2}|di|dei|mia|mio|sua|suo|ogni|con|quel\w{0,2}|quest\w)$", pezzo):
            due, una = _parola_prima(scritta, t, m.start())
            if m["are"] is None or not una[:1].isupper() or una.isupper() or _CHE_COSA_E.search(una) or _CHE_COSA_E.search(due) or lei:
                return m[0]
        if not nome and not lei and _FINITO.search(pezzo) and not _SUOI.match(" ".join(pezzo.split()[-2:])) and re.match(r" (?:il|lo|la|l'|i|gli|le|un|una|un'|tut\w|quest\w|quel\w{0,2}) ?\w", t[m.end():]):   # «siamo in undici aggiusta le dosi»: di fretta, senza virgole
            return m[0]
    return ""


_IN_UN_FILE = re.compile(r"\bin (?:un\w? )?(?:\w+ )?(?:word|pdf|docx?|odt|excel|power ?point|documento|file|foglio|pagin\w+ word)\b|\b(?:salva|met|scriv|stampa)\w*l[oa]\b")
_FINITO = re.compile(r"\b(?:e'|sono|siamo|siete|ha|hano|ho|abiamo|c'e'|ci sono|mancano|manca|serve|vengono|viene|vano|va|devono|deve)\b")


def _riferito(t: str) -> bool:
    """«Nella mail il geometra mi scrive sposta il confine di due metri»: l'ordine l'ha dato un altro, a lui."""
    return bool(_ALTRI_DICONO.search(t))


_ALTRI_DICONO = re.compile(r"\b(?:mi|ci|gli|le) (?:scriv\w{1,4}|ha scrito|dice|dicono|ha deto|hano deto|risponde|ripete) (?!di\b|che\b)(?:solo |sempre |soltanto )?\w+[ai] (?:il|lo|la|l'|i|gli|le|un|una|tut\w)\b")
_LO_FA_LUI = re.compile(r"\b(?:mi|ci) toc\w{1,5} $|\b(?:a|di|per|da|ad) \w{3,14}[aei]re (?:[^.;:!?]{0,40}?[,] ?|[^.;:!?]{0,60}? (?:e|o) )$|\b(?:lavoro|lavora|faccio|facio|sono pagat\w|passo (?:le|la|il|i) \w+) [^.;!?]{0,80}$")


def _quale(frase: str) -> str:
    """"" = questa frase non chiede di fare niente. Se no il verbo dell'ordine, «come deve essere», «vorrei» o «nomi»."""
    scritta = _CITATO.sub("«…»", frase)
    t = _piatta(scritta)
    a_te = next((m for m in _A_TE.finditer(t) if not _NON_E_FARE.match(m["verbo"]) and not re.search(r"\bcome $|\bnon $", t[:m.start()])), None)
    if scritta.rstrip("»”\")' ").endswith("?"):
        if _SI_PUO_FARE.search(t):   # «Il doppio clic non mi riesce. Non si può fare che mi aspetta un po' di più?»
            return "vorrei"
        if _RIESCI.search(t):   # «I certificati scaduti da una parte e quelli validi dall'altra, riesci?»
            return "chiede"
        if a_te and not _DOMANDA.match(t[:max(0, a_te.start())] + " "):
            return a_te["verbo"]
        if _riferito(t):
            return ""
        if (m := _E_POI_LO_SISTEMI.search(t)) and not _SE_LO_FAI.search(t[:m.start()]):
            return m["verbo"] or m["da_fare"]
        if _INFO.search(t) or _INFO_ANCHE.search(t):
            return ""
        if not _DOMANDA.match(t) and (verbo := _un_ordine(t, scritta)):   # «Sposta la riunione a domani, va bene?», «scrivi a Verdolini a che ora arriva?»
            return verbo
        m = re.search(r"\b(?:me|ce) l[aeio] ([a-z]{3,14}i)\b|\b(?:mi|ci) ((?:fai|fate|faresti|prepari|scrivi|meti|stampi|sistemi|rimpicolisci|ingrandisci|traduci|crei|sposti|rinomini|compili|corregi|agiungi|divid\w|coloris\w*))\b", t)
        return "chiede" if per_favore.chiede_di_fare(scritta) or m and not _DOMANDA.match(t) else ""
    if a_te:
        return a_te["verbo"]
    if _riferito(t):
        return ""
    if verbo := _un_ordine(t, scritta):
        return verbo
    if _QUANTO_COSTA.search(t):   # «stampare trecento volantini a colori quanto mi verrebbe»
        return ""
    for m in list(_INFINITO.finditer(t))[:20]:
        prima = t[:m.start()]
        if (_CHIEDE_DI.search(prima) or _DA_FINIRE.search(prima)) and not _LO_FA_LUI.search(prima) and not _NEGATO.search(prima) and not _INFO_FARE.match(t[m.start():]) and not _SE_PRIMA.search(prima) and not (_DEVO.search(prima[-40:]) and re.search(r"\bche (?:\w+ ){0,4}$", prima)):
            return m[0]
    if (m := _APRI_NUOVO.search(t)) and not _NEGATO.search(t[:m.start()]):
        return m[0]
    if _DOMANDA_IN_MEZZO.search(t):   # «dopo quanti anni va in prescrizione una cartella», «dovrebbe esserci scritto per quanti anni…»
        return ""
    if _DEVE_ESSERE.search(t) and not _DOMANDA.match(t) or _IN_CARTELLA.search(t) and (_FILE.search(t) or _IN_CARTELLA_MAIUSCOLA.search(scritta)):
        return "come deve essere"
    if _PREFERISCE.search(t) or _HA_BISOGNO.search(t):
        return "vorrei"
    if (m := _VUOLE.search(t)) and (not _VUOLE_SAPERE.search(m["dopo"]) or _DOVE_LO_VUOLE.search(t)) and not re.search(r"\b(?:non|se|che|chi|quando|quant\w|come) (?:\w+ ){0,2}$", t[:m.start()]) or _LEI_VUOLE.search(t) or _NON_PIU.search(t):
        return "serve" if m and _BISOGNO.match(m[0]) and not _NON_PIU.search(t) and not re.search(rf"\b{_DOCUMENTO}\b", m["dopo"]) and not _FILE.search(m["dopo"]) and not _LEI_VUOLE.search(t) else "vorrei"
    if (m := _SOLO_NOMI.match(t)) and not _QUAL_E_DOVE.match(t) and not _HA_UN_VERBO.match(m["dopo"]) and not re.match(r" (?:se|che|quant\w|qual\w?|chi|dove|quando|come)\b", m["dopo"]):
        return "nomi"
    if _DOMANDA.match(t) or _INFO.search(t):
        return ""
    if _CONVERSIONE.search(t) or _SBAGLIATO.search(t) or (m := _TITOLO_E_REGOLA.match(t)) and not _HA_UN_VERBO.match(m["regola"]):
        return "come deve essere"
    if len(t) < 260 and _COM_E_FATTO.search(t) and not _UN_VERBO.search(re.sub(r"\btut\w quant\w\b| si'", " ", t)):
        return "come deve essere"
    if _DA_A.match(t) is not None and not _HA_UN_VERBO.match(t) and _FILE.search(t) or len(_IN_MAIUSCOLO.findall(scritta)) >= 2 and not _HA_UN_VERBO.match(t):
        return "come deve essere"
    return ""


# «Mi trovi che cosa non va nel foglio e me lo sistemi?»: cominciava da «mi trovi», passava per una cosa solo da sapere, e «Ho sistemato il foglio» detto senza aver cambiato niente non lo fermava nessuno (1/1/2027).
# Solo i verbi che cambiano una cosa: «mi trovi il file e me lo leggi?», «mi cerchi la ricetta e me la scrivi?» restano domande
_SISTEMI = r"(?:sistemi|coregi|agiusti|cambi|modifichi|ripari|agiorni|rifai|(?:ri)?met[ia] (?:a posto|in ordine|giust\w|ben\w|a norma|in pari)|fai tornare|sistema|agiusta|cambia|ripara|modifica)"
_E_POI_LO_SISTEMI = re.compile(rf"(?:,| e| poi| ed) (?:(?:poi|anche|magari|dopo|subito|intanto|gia'?) ){{0,2}}(?:se (?:\w+[ ']{{1,2}}){{1,6}},? ?)?(?:(?:mi |ci )?(?:(?:me |ce )?l[aeio]|mi|ci) (?P<verbo>{_SISTEMI})"
                               r"|(?:a )?(?P<da_fare>(?:sistemar|coreger|agiustar|cambiar|modificar|riparar|agiornar|(?:ri)?meter)(?:me|ce)?l[aeio]))\b(?! se (?:sbaglio|dico|scrivo))")
_SE_LO_FAI = re.compile(r"\b(?:come|quando|se) (?:(?:me|mi|lo|la|li|le|ci|ne) ){0,2}(?!mai\b|ci\b|mi\b|li\b)\w{2,}i$|\b(?:come|quando|se) (?:(?:me|mi|lo|la|li|le|ci|ne) ){0,2}(?!mai\b|ci\b|mi\b|li\b)\w{2,}i ")


# «Mi serve un furgone da 12 metri cubi. Guarda su quel sito e dimmi quale costa meno»: il furgone non lo fa Jack, vuole saperlo
_BISOGNO = re.compile(r"(?:mi|ci) (?:serv|ocor)|serv|ci (?:vuole|vogliono|vorebe)|(?:ho|avrei|abiamo) bisogno|manca")


def _solo_un_bisogno(frasi: list[str]) -> bool:
    """Dice che gli serve una cosa, e l'unica che chiede a Jack e' di guardare e dirgli."""
    return any(_INFO.search(t := _piatta(_CITATO.sub("«…»", f))) and not _VUOLE.search(t) for f in frasi)


# «Devo comprare l'armadio. Mi dici qual e' quello che costa meno?»: l'armadio lo compra lui, e a Jack chiede solo quale (1/1/2027: «Attenzione: ho solo guardato», e la risposta giusta tornava indietro)
_DEVE_LUI = re.compile(r"^\W*(?:(?:ciao|alora|jack|senti|scusa|buongiorno|ehi|oggi|domani|stasera|sabato|domenica|questa setimana|io|noi|poi|e) ?,? ?){0,3}(?:devo|dobiamo|dovrei|dovremo|dovrem?mo) (?!(?:dir|chieder|sap|cap|ved|aver|eser)\w*)\w{3,}")
_TOCCA_A_TE = re.compile(r"\b(?:pensaci|pensateci|ci pensi|fal[aeio]|fam?mel[aeio]|facel[aeio]|ocupat\w*|lo fai|la fai|li fai|le fai|farlo tu|farla tu|al posto mio|per conto mio|per me)\b")


# «Devo cambiare il prezzo del cornetto a 1,40 nel listino. Quanto ci guadagno?»: quello che cambia e' scritto da qualche parte, e allora e' un ordine (1/1/2027)
_COSA_SCRITTA = re.compile(r"\b(?:cambiar|modificar|coreger|agiornar|agiunger|inserir|scriver|segnar|metter|meter|toglier|levar|canc?elar|eliminar|corregger|alzar|abasar|sostituir|rinominar|spostar|ordinar)\w{0,4}\b[^.?!]{0,80}?"
                           r"\b(?:listin\w|iscrit\w|prez[oi]|tarif\w|orari?o?|turni|turno|registr\w|tabel\w|righ?[ae]|colon\w|casel\w|menu'?|volantin\w|cartel[oi]|preventiv\w|fatur\w|contrat\w|inventari\w|giacenz\w|rubric\w|lista|prima nota|regolament\w|verbal\w|letera|testo|titolo|scheda|anagrafic\w)\b")


def _premessa(frase: str, frasi: list[str]) -> bool:
    if _COSA_SCRITTA.search(_piatta(frase)):
        return False
    if not _DEVE_LUI.search(t := _piatta(frase)) or _FILE.search(t) or re.search(rf"\b{_DOCUMENTO}\b|\b(?:foto|rubrica|elenco|agenda|calendario|nota|note|carteli?a|computer|pc|desktop)\b", t) or any(_TOCCA_A_TE.search(_piatta(f)) or _RIESCI.search(_piatta(f)) for f in frasi):
        return False
    return any(f is not frase and not _quale(f) and (f.rstrip("»”\")' ").endswith("?") and not per_favore.chiede_di_fare(f) or _INFO.search(a := _piatta(_CITATO.sub("«…»", f))) or _INFO_ANCHE.search(a)) for f in frasi)


_SI_PUO_FARE = re.compile(r"\bsi pu?o'? far(?:e)? (?:che|in modo|si' che)\b|\bfare in modo (?:che|di)\b")
# «Falla arrivare sabato», «fammi mettere le arance», «fai in modo che non si spenga»: scriverlo in chat non basta
_FA_FARE = re.compile(r"\b(?:ri)?(?:fai|fa'|facia|fal[aeio]|fami|famel[aeio]|facel[aeio]|fagli\w{0,5}|fate\w{0,2}) (?!saper|veder|capir|aver|pensar|provar|dir|leger|sentir)\w{2,14}(?:are|ere|ire|r(?:l[aeio]|si))\b|\bfa(?:i|cia)? in modo (?:che|di)\b|\bfa(?:i)? si' che\b")
# «Del Morellino mi restano 4 bottiglie, non 6. Il resto non toccarlo.»: nessun ordine, ma qualcosa da cambiare c'e'
_IL_RESTO = re.compile(r"\b(?:il|tuto il|al) resto,? (?:non (?:toc|cambi|modific)\w*|va bene|andava bene|lascia\w*|resta|rimane|e' giusto|com'e'|uguale|tuto uguale|e' a posto)|\blascia(?:re|te)? (?:stare |cosi' |com'e' )?(?:tuto )?il resto\b|\bnon toc\w+ (?:tuto )?il resto\b|"
                       r"\b(?:gli|tuti gli|le|tute le) altr[ie],? (?:non toc\w*|lascial[ie]|restano|vano bene|sono giust[ie])")


_RIESCI = re.compile(r"\w[,;.]? (?:ci |ce )?(?:riesci|la fai|pensi tu|penseresti tu|lo faresti|lo fai|puoi pensare tu|puoi pensarci tu)(?: tu)?(?: per favore| per me)? ?\?")
_QUANTO_COSTA = re.compile(r"\bquanto (?:mi |ci |ti |vi )?(?:vereb\w+|viene|vengono|costa\w*|costereb\w+|spend\w+|chied\w+|ci vuole|ci si mete|ci mete\w*)\b")
_DOMANDA_IN_MEZZO = re.compile(r"\b(?:dopo|per|in|entro|da|tra|fra|a|di) (?:quant\w|quale?i?|che) (?:\w+ ){0,2}?(?:va|vano|si|sono|e'|devono|deve|scade|scadono|vale|valgono|bisogna|dura)\b|\b(?:dovrebe|deve|dovrebero) eser(?:ci)? (?:scrit|spiegat|indicat|segnat|riportat)\w\b")
_DOVE_LO_VUOLE = re.compile(r"\b(?:davanti|acanto|in cima|in fondo|nel nome|nel titolo|al nome|ai nomi|a destra|a sinistra|soto|sopra) (?:al?|al\w{0,2}|ai|agli|del\w{0,2}|di|il|la|le|i|ogni|\w+)\b")
_SE_PRIMA = re.compile(r"\b(?:come|chi|quando|dove|quanto|quale|che cosa|cosa|non) (?:\w+ ){0,4}$|\bse (?!(?:puoi|puo|potete|riesci|potresti|ti va|posibile)\b)(?:\w+ ){0,8}$")
_INFO_ANCHE = re.compile(r"\b(?:me|ce) l[aeio] (?:trovi|dici|legi|mostri|cerchi|spieghi|controli|guardi|ricordi|confermi)\b|\bmi (?:dici|dai|trovi|cerchi|controli|leggi|legi|mostri|spieghi|ricordi|confermi|guardi|aiuti|consigli)\b")
_IN_CARTELLA_MAIUSCOLA = re.compile(r"\bva(?:nno)? (?:tutt\w |anche |poi )?(?:in|nella|nel|dentro) [A-ZÀ-Ý«\"]")


def _davanti(quale: str, frase: str) -> bool:
    """«Portami davanti il gestionale» si'; «… e registra il pagamento di Conti» no."""
    if quale[:3] not in ("met", "por") or not (_SOLO_DAVANTI.search(t := _piatta(frase)) or _PORTA_DAVANTI.search(t)):
        return False
    return not any(_quale(p) for p in re.split(r"[,;]| (?:e|ed|poi) ", frase)[1:] if p.strip())


# «Guidami a trovare un volo da Bologna a Parigi», «guidami su Booking a trovare un hotel»: vuole trovare, e sul computer non c'e' niente da cambiare (28/12/2026).
_GUIDAMI_A_TROVARE = re.compile(r"(?i)^(\W*)(?:guid|accompagn|aiut|port)(?:ami|aci)\b(?:\s+(?:su|sul|sulla|in|nel|nella)\s+(?:sito\s+(?:di\s+|del\s+)?)?[^\s,]{1,60})?,?\s+ad?\s+(?:trovar|cercar|veder|guardar|scoprir|saper|capir|legger|confrontar)\w{0,5}\b")


def senza_guidami(chiesto):
    return _GUIDAMI_A_TROVARE.sub(r"\1trovami", chiesto, count=1) if isinstance(chiesto, str) else chiesto


def fare(chiesto, anche_davanti: bool = True) -> str:
    """La frase che chiede di fare qualcosa. "" = nessuna. anche_davanti: conta anche «portami davanti il gestionale», che non cambia niente."""
    if not isinstance(chiesto, str):
        return ""
    frasi, serve = list(_frasi(chiesto)), ""
    for f in frasi:
        if not (q := _quale(f)) or not anche_davanti and _davanti(q, f) or _premessa(f, frasi):
            continue
        if q != "serve":
            return " ".join(f.split())
        serve = serve or " ".join(f.split())
    return "" if serve and _solo_un_bisogno(frasi) else serve or _detto_e_basta(frasi)


def _detto_e_basta(frasi: list[str]) -> str:
    """«In cantina.xlsx del Morellino mi restano 4 bottiglie, non 6. Il resto non toccarlo.»: l'ha detto come un fatto, e «il resto» vuol dire che quello va cambiato."""
    if len(frasi) < 2 or not any(_IL_RESTO.search(_piatta(f)) for f in frasi) or any(_INFO.search(_piatta(f)) or f.rstrip("»”\")' ").endswith("?") for f in frasi):
        return ""
    return next((" ".join(f.split()) for f in frasi if not _IL_RESTO.search(_piatta(f)) and len(f.split()) > 3), "")


# «Fammi un elenco dei file nella cartella Foto», «vai sul sito e fammi un riassunto», «leggi il documento e fammi tre domande»: li' dice dove stanno le cose, non dove mettere il risultato, e l'elenco in chat e' quello che voleva
# (29/12/2026). «…in un file Word», «…e salvalo nella cartella Coro» restano lavori.
_FINO_A = r"(?=[,;:!?\n]|\.(?:\s|$)|\se\s(?!d(?:i|el?\w*|egli)\b)|\spoi\s|\s(?:in|su)\s(?:un\w?|word|excel|pdf|formato|power\s?point)\b|\s?$)"
_DOVE_GUARDARE = re.compile(rf"(?i)\b(?:vai|va'|entra|apri\w{{0,2}}|leg+i\w{{0,2}}|guarda\w{{0,2}}|control+a\w{{0,2}}|cerca\w{{0,2}}|consulta|prendi|usa|partendo|parti)\b[^.,;:!?\n]{{1,90}}(?:\.(?:it|com|org|net|eu|xlsx?|docx?|pdf|txt|csv|od[ts]|pptx?|jpe?g|png)\b[^.,;:!?\n]{{0,60}})?(?=,?\se\s(?:poi\s)?(?:fa|dam+i|prepar|scriv|elabor|calcol|rias+u))")
_IN_CHAT = re.compile(rf"(?i)(?<=\b)(?P<che>(?:fam+i|fam+ene|fai|farmi|fate|fatemi|dam+i|dam+ene|preparami|scrivimi|elaborami|calcolami)\s(?:\w{{1,12}}['’]?\s?){{0,3}}?(?:elenc\w|list\w|rias+unt\w|riepilog\w+|sintesi|confront\w|cont(?:o|eggio)|som+a|total\w|media|domand[ae]|tabel+\w|spiegazion\w|analisi|control+o|schem\w|resoconto|clas+ific\w|"
                      rf"traduzion\w|punti|quadro|descrizion\w))\s(?:\w{{1,14}}\s)?(?:de[il]|degli|del+[aeo]|di|del+['’]|d['’]|che|fra|tra)\b[^,;:!?\n]{{0,160}}?{_FINO_A}")


# «Entra in verdolini.it, trova le offerte e fammi una tabella»: li' si guarda, la tabella la vuole in chat (30/12/2026).
_SUL_SITO = re.compile(rf"(?i)\b(?:su(?:l|lla)?|(?:entra|entrare|entri|vai|andare|vada|collegati|accedi)\s(?:in|su|sul|nel|al|a))\s(?:sito\s|pagina\s)?(?:di\s|del\s|della\s)?(?:[\w-]{{2,40}}\.){{1,5}}(?:{fine_sito.FINI})\b(?!\.\w)")
_CI_SCRIVE = re.compile(r"(?i)\b(?:pubblic|mett|metti|caric|inser|scriv|post[ai]|compil|registr|iscriv|prenot|aggiung|modific|cambi|aggiorn|elimin|cancell|togl|rispond)\w*")


# «Nei documenti c'è spese.xlsx: fammi il totale», «dal verbale nei documenti fammi la lista», «traducimi la lettera che ho sul desktop»: dove sta il file da leggere (1/1/2027). «…e salvala sul desktop» resta un lavoro.
_POSTO = r"(?:nei (?:miei )?(?:documenti|download|scaricati)|nella (?:mia )?cartella (?:documenti|download|scaricati)|sul (?:mio )?(?:desktop|computer|pc)|sulla (?:mia )?scrivania|in documenti)"
_STA_LI = re.compile(rf"(?i)\b{_POSTO}\s(?:\w{{1,9}}\s)?(?:c['’]\s?[eè]['’]?|ci sono|ho|abbiamo|trovi|sta|stanno|vedi)(?!\w)(?:[^.,;:!?\n]|\.(?=\w)){{1,120}}(?=[,;:!?\n]|\.(?:\s|$)|\se\s|$)|"
                     rf"\b(?:che|quell[oaei] che)\s(?:\w{{1,6}}\s)?(?:ho|abbiamo|c['’]\s?[eè]['’]?|ci sono|sta|stanno|trovi|[eè]|sono)\s(?:\w{{1,12}}\s){{0,2}}?{_POSTO}\b|"
                     rf"\bda(?:l|llo|lla|i|gli|lle|ll['’])?\s?(?:(?!\se\s)[^.,;:!?\n]|\.(?=\w)){{1,70}}?\s{_POSTO}\b|"
                     rf"(?<=\b)(?P<cosa>(?:traduc|rias+um|calcol|ricav|tir)\w*\s(?:[^.,;:!?\n]|\.(?=\w)){{0,40}}?\b(?:il|lo|la|i|gli|le|l['’]|quest\w|quel\w*))\s?(?:(?!\se\s)[^.,;:!?\n]|\.(?=\w)){{1,60}}?\s{_POSTO}(?=\s?(?:[.,;:!?\n]|$))")
# «Raddoppiami le dosi della torta»: le vuole lette, non riscritte nella ricetta
_LE_DOSI = re.compile(r"^(?:radop|dimez|triplic|moltiplic|divid)\w*$")


def _senza_dove_guardare(testo: str) -> str:
    testo = _STA_LI.sub(lambda m: m["cosa"] or " ", testo)
    testo = _IN_CHAT.sub(lambda m: m["che"], _DOVE_GUARDARE.sub(" ", testo))
    return testo if _CI_SCRIVE.search(testo) else _SUL_SITO.sub(" ", testo)


# «Mi calcoli quanto devo pagare? contratto.txt nei Documenti», «mi confronti le due offerte?»: basta la risposta (1/1/2027: «Attenzione: ho solo guardato»). «… e mettilo nel foglio» no
_BASTA_RISPONDERE = re.compile(r"\b(?:mi|ci|me l[aeio]|ce l[aeio]) (?:confronti|paragoni|calcoli|conti|somi|stimi|dici|spieghi|legi|controli|verifichi|guardi|cerchi|trovi|consigli|indichi|confronteresti|calcoleresti|diresti|spiegheresti)\b(?!.{0,200}\b(?:e|poi|e poi|e anche|,) (?:\w+ )?"
                               r"(?:met\w*|scriv\w*|salv\w*|segn\w*|agiung\w*|cambi\w*|corregg\w*|corregi\w*|agiorn\w*|fa(?:i|m+i|llo|lo|melo)|prepar\w*|cre[ai]\w*|mand\w*|stamp\w*|compil\w*|riempi\w*|tog\w*|spost\w*|rinomin\w*|divid\w*|evidenzi\w*|colora\w*)\b)")


# «Mi conti le risposte? … scrivimelo qui che stasera lo leggo»: qui in chat, non nel computer (AI vera, 1/1/2027). «Scrivimelo qui e poi salvalo nei Documenti», «scrivilo qui sotto nel foglio» no
_SCRITTO_QUI = re.compile(r"\b(?:scriv|met|elenc|riport)\w{1,10} (?:tuto |solo |pure |anche )?(?:qui|qua)\b(?! (?:soto |sopra |dentro )?(?:nel|nela|nelo|nei|nele|sul|sula|in un|al) )(?!.{0,200}\b(?:salv\w*|stamp\w*|mand\w*|cre[ai]\w*|agiung\w*|spost\w*|copi\w*|(?:met|scriv|segn|inser)\w*) )")


def cambiare(chiesto) -> str:
    """Come fare(), ma non basta scrivere la risposta: «fammi un riassunto» si accontenta in chat, «fammi un riassunto e salvalo nella cartella Coro» no."""
    if not isinstance(chiesto, str):
        return ""
    da_qualche_parte, frasi = None, list(_frasi(chiesto))
    for f in frasi:
        if quale := _quale(f):
            if _davanti(quale, f) or _premessa(f, frasi) or quale == "serve" and _solo_un_bisogno(frasi) or quale == "chiede" and _BASTA_RISPONDERE.search(_piatta(f)) or _SCRIVE.match(quale) and _SCRITTO_QUI.search(_piatta(f)):
                continue
            if (quale in ("vorrei", "serve", "nomi", "chiede") or _SCRIVE.match(quale) or _LE_DOSI.match(quale) and re.search(r"\b(?:dos[ei]|ingredient[ei])\b", _piatta(f))) and not _FA_FARE.search(_piatta(f)):
                if da_qualche_parte is None:
                    da_qualche_parte = bool(_DA_QUALCHE_PARTE.search(_piatta(_senza_dove_guardare(chiesto[:6000]))) or _IN_UN_POSTO.search(_senza_dove_guardare(chiesto[:6000])))
                if not da_qualche_parte:
                    continue
            return " ".join(f.split())
    return _detto_e_basta(frasi)


def solo_sapere(chiesto) -> bool:
    """Vuole un'informazione, o chiacchiera: nessuna frase chiede di fare, e almeno una e' una domanda o un «dimmi»."""
    if not isinstance(chiesto, str) or not chiesto.strip() or fare(chiesto):
        return False
    return any(f.rstrip("»”\")' ").endswith("?") and not per_favore.chiede_di_fare(f) or _DOMANDA.match(t := _piatta(_CITATO.sub("«…»", f))) or _INFO.search(t) for f in _frasi(chiesto))
