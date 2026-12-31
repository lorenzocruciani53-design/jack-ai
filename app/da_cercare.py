"""Le domande che si cercano sul web prima di rispondere (22/12/2026).

Il primo esame di Jack (scripts/qualita) l'ha mostrato: sui fatti (orari, prezzi, scadenze, date) alcune AI di riserva
rispondono a memoria con la ricerca a disposizione, e sbagliano; oppure scrivono «non ho trovato niente» senza avere cercato.
Se cercare o no non puo' dipendere da quale AI risponde quel giorno: qui lo decide l'app, all'istante e senza AI.

- cosa_cercare(): la domanda e' su un fatto che cambia, o che a memoria si sbaglia, e si capisce da sola (o insieme alla
  domanda di prima: «e la domenica?»). Si cerca subito e l'AI comincia con i risultati davanti: un suo giro in meno;
- rinuncia(): la risposta dice «non lo so» o «guarda sul sito ufficiale» senza avere cercato. Si cerca e si risponde di nuovo.

Nel dubbio non si cerca, e decide l'AI come prima. Restano fuori: meteo, borsa e ora (hanno il loro strumento), i testi da
scrivere, i conti, le cose dell'utente («quando ho il dentista?»), chi scrive dati personali e chi chiede di un posto «vicino a
me» senza dire dove. Le frasi da provare sono in tests/test_da_cercare.py: per un caso nuovo si aggiunge prima la frase li'."""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timedelta
from typing import NamedTuple
from urllib.parse import unquote_plus

from . import conoscenti, fine_sito, tempo


class Ricerca(NamedTuple):
    testo: str              # quello che si scrive nel motore di ricerca
    recente: bool = False   # solo pagine degli ultimi giorni: notizie e risultati
    cambia: bool = True     # un dato che cambia (orari, prezzi, notizie); se no un fatto fermo (altezze, anni)


LUNGA = 260     # caratteri: oltre, la domanda da cercare la scrive meglio l'AI
_QUERY = 170


def _piatto(testo: str) -> str:
    """Minuscole, senza accenti, con gli apostrofi dritti: «C’è» e «c'e'» diventano uguali."""
    t = unicodedata.normalize("NFD", testo.replace("’", "'").replace("`", "'").replace("´", "'").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"(?<=\b[eè])'(?=\s)", "", t).split())   # «e' aperto» = «è aperto»


# ------------------------------------------------------------------------------------------------ cosa si cerca
# Le attivita' e gli uffici che stanno in un posto preciso.
_POSTI = (r"(?:farmaci|ospedal|pronto soccorso|ambulator|consultori|guardia medica|comune\b|municipi|anagrafe|questura|commissariat|caserm|"
          r"tribunal|prefettur|ambasciat|consolat|motorizzazion|agenzia delle entrate|patronat|caf\b|asl\b|usl\b|cup\b|inps\b|inail\b|poste\b|"
          r"ufficio|uffici|sportell|banc[ah]|stazion|aeroport|porto\b|fermat|parchegg|muse[oi]|teatr|cinema|stadi[oi]|palazzett|bibliotec|"
          r"universit|facolta|scuol|liceo|asil[oi]|canil|negozi|supermercat|mercat[oi]\b|centro commercial|outlet|isola ecologica|discaric|"
          r"distributor|colonnin|autolavagg|officin|concessionari|carrozzeri|hotel|albergh|ostell|agriturism|campegg|b&b|ristorant|trattori|"
          r"osteri|pizzeri|gelateri|pasticceri|panifici|birreri|discotec|stabiliment|piscin|palestr|terme\b|spa\b|parc[oh]|zoo\b|acquari|"
          r"veterinar|dentist|pediatr|dermatolog|ortoped|fisioterapist|oculist|ginecolog|psicolog|notai|avvocat|commercialist|parrucchier|"
          r"barbier|estetist|idraulic|elettricist|fabbr[oi]|gommist|meccanic)\w*")
_CARICHE = (r"(?:sindac|vicesindac|president|ministr|premier|cancellier|allenator|allenatric|ct\b|commissari|ceo\b|amministrator|direttor|"
            r"direttric|governator|papa\b|re\b|regina\b|principe\b|segretari|rettor|prefett|questor|assessor|campion|capitan|vescov|"
            r"ambasciator|capo\b|proprietari|titolar|conduttor|vincitor|leader|preside\b|parroc|comandant|procurator|portavoce|garante)\w*")
_QUANDO = r"\b(?:quando|entro quando|fino a quando|da quando|in che (?:data|giorno|mese|periodo)|che giorno|entro che (?:data|giorno)|qual e la data)"
_FA_QUALCOSA = (r"(?:scad\w+|esc[eo]\w*|uscir\w+|iniz\w+|cominc\w+|finisc\w*|termin\w+|partir?\w*|riprend\w*|torna(?:no)?|cambia(?:no)?|scatta(?:no)?|"
                r"cade|cadono|gioca(?:no)?|riapr\w*|apr\w*|chiud\w*|entra(?:no)? in vigore|si (?:pag\w+|vota|voter\w+|gioca|corre|svolg\w+|tien\w+|"
                r"festeggia|festeggiano|presenta\w*|spegn\w+|accend\w+)|(?:si |devo |dobbiamo |bisogna |va |vanno )(?:\w+ )?(?:pagat?\w*|presentat?\w*|"
                r"rinnovat?\w*|versat?\w*|consegnat?\w*|iscriv\w+|fare domanda|fare richiesta)|"
                r"(?:c'e|ci sono|ci sara|ci saranno|e|sono|sara|saranno) (?:il|lo|la|l'|i|gli|le|previst\w+|fissat\w+)(?! ?(?:caso|momento|meglio|giust)))")
# Soldi e regole pubbliche: gli importi e le scadenze cambiano ogni anno.
_REGOLE = (r"(?:bonus|superbonus|ecobonus|assegno (?:unico|sociale|di inclusione|di invalidita)|\bisee|aliquot|detrazion|deduzion|esenzion|"
           r"\bpension[ei]|\bnaspi|disoccupazion|\bimu\b|\btari\b|\btasi\b|bollo (?:auto|moto)|\bbollo\b|canone rai|\bcanone\b|modello 730|\b730\b|"
           r"\bf24\b|\bspid\b|\bcie\b|carta d'identita|passaport|\bpatent|foglio rosa|\brevisione\b|tagliando|permesso di soggiorno|cittadinanza|"
           r"congedo|maternita|paternita|tredicesim|quattordicesim|\btfr\b|partita iva|forfett|flat tax|\birpef|\biva\b|cedolare|"
           r"successione|invalidita|legge 104|\bconcors[oi]\b|\bband[oi]\b|graduatori|autovelox|\bztl\b|monopattin|obbligo di|dichiarazione dei redditi|"
           r"reddito di|salario minimo|busta paga|fringe|buoni pasto|voucher|servizio civile|erasmus|maturita|invalsi)")
_CHIEDE_REGOLE = (r"(?:\bquant[oaie]\b|\bquando\b|\bentro\b|\bfino a\b|\bscaden|\bscade|\bqual[ei]? |\brequisit|\bspett|\bdiritto\b|\bsogli|\blimit|\bimport|"
                  r"\bdocument|\bcosa (?:serve|occorre|cambia|e cambiato)|\bche cosa (?:serve|cambia)|\bcome (?:si )?(?:richied|chied|rinnov|ottien|ottener|fa|fare|"
                  r"funziona|calcola|paga)|\bcambi|\bnuov[aeio] (?:regol|norm|legg|import|limit|tass|scadenz|bonus)|\bnovita|\bancora\b|\bobbligator|\bin vigore|\bdura\b|\bvalid|"
                  r"\bprocedur|\bposso\b|\bsi puo\b|\bsi possono\b)")
_MEZZI = r"(?:vol[oi]|tren[oi]|autobus|bus|pullman|corriera|traghett[oi]|aliscaf[oi]|nav[ei]|metro|metropolitana|tram|navett[ae]|aere[oi]|funivia|funicolare)"
_PRODOTTI = (r"(?:telefon|smartphone|cellular|iphone|samsung|portatil|notebook|computer|\bpc\b|tablet|cuffi|\btv\b|televisor|monitor|console|"
             r"aspirapolver|lavatric|lavastovigl|asciugatric|frigorifer|condizionator|macchin[ae] (?:fotografic|del caffe)|fotocamer|stampant|router|"
             r"smartwatch|scooter|e-?bike|offert[ae]|tariff[ae]|operator|assicurazion|cont[oi] corrent|cont[oi] depositi?o?|carta di credito|carte di credito|"
             r"fornitor|abbonament)")

_TARIFFE = (r"(?:autostrad[ae]|pedaggi\w{0,2}|casell[oi]|telepass|parchegg\w{1,5}|strisce blu|traghett[oi]|aliscaf[oi]|tren[oi]|vol[oi]|aere[oi]|autobus|bus|pullman|corriera|navetta|metro|metropolitana|tram|taxi|funivia|skipass|bigliett[oi]|ingress[oi]|entrat[ae]|"
            r"tassa di soggiorno|spedizion[ei]|spedire|raccomandata|francoboll[oi]|dogana|dazi|commission[ei]|bonific[oi]|ombrellon[ei]|lettin[oi]|bagagli\w{0,2}|valigi[ae]|netflix|spotify|disney\+?|dazn)\b")


_SALUTO = r"^(?:(?:jack|ciao|ehi|hey|senti|ascolta|scusa\w*|per favore|allora|ok|bene|grazie|buon ?giorno|buona ?sera|perfetto)\b[\s,.!:]*)*"

# Quello che a memoria usciva inventato (30/12/2026): il programma dell'opera, che cosa fanno in una citta' per la Befana, i libri da regalare, l'oroscopo, chi ha il gas piu' basso.
_FESTE = (r"(?:befana|epifania|capodanno|san silvestro|ultimo dell'anno|natale|vigilia|santo stefano|immacolata|carnevale|pasqua|pasquetta|ferragosto|halloween|ognissanti|san valentino|san patrizio|"
          r"primo maggio|1 maggio|25 aprile|2 giugno|festa (?:della donna|del lavoro|patronale|della repubblica))")
_SPETTACOLO = r"(?:oper[ae]|operett[ae]|liric[ao]|concert[oi]|ballett[oi]|musical|spettacol[oi]|commedi[ae]|partit[ae]|mostr[ae]|circo|cabaret|festival|derby|gran premio|presepi?o?)"
_LI = (r"\b(?:a|ad|in|nel|nella|nei|vicino|vicino a|zona|provincia di) (?!(?:casa|mia|mio|noi|scuola|letto|tavola|lavoro|ufficio|camera|cucina|bagno|giardino|macchina|mano|parte|piedi|poco|pochi|modo|genere|media|piu|meno|due|tre|quattro|cinque|sei|famiglia|coppia|"
       r"domicilio|asporto|taglio|metro|testa|persona|settimana|giornata|pranzo|cena|colazione|merenda|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|estate|inverno|primavera|autunno|" + _FESTE[3:] + r"\b)\w{3,}")
_SERVIZI = (r"(?:tatuaggi\w{0,2}|piercing|foto ?tesser[ae]|extension|permanente|tinta|barba|orl[io]|duplicat[oi]|spurgo|disinfestazion[ei]|giardinagg\w{1,2}|potatur[ae]|catering|dj|fotograf[oi]|animator[ei]|animazione|lavasecco|lavanderi[ae]|sartori[ae]|revision[ei]|caldai[ae]|tagliando|gomme|pneumatic[io]|taglio di capelli|piega|ceretta|unghie|massaggi\w{0,3}|pulizi[ae]|trasloc\w{1,4}|tinteggiat\w{1,4}|imbiancat\w{1,4}|imbiancar\w{1,4}|nott[ei]|dormire|cenare|mangiare|pranzare|noleggi\w{1,4}|"
            r"lezion[ei]|ripetizion[ei]|baby ?sitter|badant[ei]|colf|sgomber\w{1,3}|lavaggio|condizionator\w|ripar\w{1,4}|install\w{1,6}|impianto|serratur[ae]|tapparell[ae])")
_DA_COMPRARE = (r"(?:scarp[ae]|sneakers?|stival[ei]|scarpon[ei]|doposci|zain[oi]|valigi[ae]|trolley|materass[oi]|cuscin[oi]|poltron[ae]|divan[oi]|scrivani[ae]|sedi[ae]|passeggin[oi]|seggiolin[oi]|friggitric[ei]|frullator[ei]|robot|impastatric[ei]|"
                r"macchin[ae] (?:del caffe|da cucire|del pane)|ferro da stiro|stuf[ae]|ventilator[ei]|deumidificator[ei]|purificator[ei]|trapan[oi]|avvitator[ei]|tagliaerba|decespugliator[ei]|motoseg[ae]|biciclett[ae]|bici|monopattin[oi]|casc[oh]i?|giubbott[oi]|"
                r"giacc(?:a|he)|cappott[oi]|piumin[oi]|orolog(?:io|i)|binocol[oi]|telescopi\w?|tenda da|racchett[ae]|tapis roulant|cyclette|materassin[oi]|auricolar[ei]|cass[ae] bluetooth|caricabatteri[ae]|power ?bank|hard disk|mouse|tastier[ae]|webcam|microfon[oi])")


# «Classifica formula 1 2026», «prossima partita Lecce» (31/12/2026, con un'AI vera): a memoria rispondeva che il campionato «non è ancora iniziato». Classifiche, calendari e risultati cambiano ogni settimana.
_SPORT = (r"(?:formula ?(?:1|uno)|f1|moto ?gp|moto ?[23]|superbike|wrc|atp|wta|serie [abcd]\d?|premier league|champions(?: league)?|europa league|conference(?: league)?|coppa italia|supercoppa|bundesliga|liga|ligue 1|mls|nba|nfl|nhl|eurolega|basket|pallacanestro|volley|pallavolo|superlega|"
          r"pallanuoto|rugby|sei nazioni|giro d'italia|tour de france|vuelta|coppa del mondo|mondial[ei]|europei|olimpi\w{3,5}|paralimpi\w{3,5}|biathlon|tennis|wimbledon|roland garros|us open|australian open|piloti|costruttori|marcatori|cannonieri)")
_SQUADRA = (r"(?:inter|milan|juve(?:ntus)?|napoli|roma|lazio|atalanta|bologna|fiorentina|torino|toro|genoa|sampdoria|samp|lecce|bari|cagliari|udinese|verona|hellas|parma|como|monza|empoli|venezia|sassuolo|cremonese|pisa|palermo|salernitana|spezia|brescia|catanzaro|cosenza|modena|reggiana|cesena|mantova|"
            r"avellino|padova|pescara|frosinone|sudtirol|catania|foggia|taranto|benevento|real madrid|barcellona|barca|atletico madrid|psg|bayern|borussia|liverpool|arsenal|chelsea|tottenham|manchester (?:city|united)|nazionale|italia|ferrari)")
_PARTITA = r"(?:gar[ae]|partit[ae]|gran premio|gp|cors[ae]|giornata|turno|match|incontr[oi]|derby)"
_CLASSIFICA = r"(?:classific[ah]e?|ranking|medaglier[ei]|calendari\w?|risultat[oi]|tabellon[ei]|giron[ei]|sorteggi\w?|convocat[oi]|formazion[ei]|programma)"


class _Tipo(NamedTuple):
    nome: str
    regola: re.Pattern
    chiede: bool = False    # vale solo se c'e' un «?»: senza, «la porta e' chiusa» non e' una domanda
    anno: bool = False      # si aggiunge l'anno: le pagine vecchie sono tante
    giorno: bool = False    # «domani» diventa la data: un motore di ricerca non sa che giorno e'
    recente: bool = False
    cambia: bool = True
    basta: bool = False     # si capisce anche senza un nome: «ultime notizie», «cosa c'e' stasera in tv»


_TIPI = [
    # Fatti fermi, ma fatti di numeri: anni, altezze, abitanti. A memoria escono plausibili e sbagliati.
    _Tipo("numeri", re.compile(
        r"\b(?:in|di) che anno\b(?! siamo)|\bin che (?:data|giorno|secolo)\b|\bquando (?:e|sono) (?:\w+ )?(?:nat|mort|uscit|natal|avvenut|successo|cadut|finit|cominciat|iniziat|stat)\w*\b|"
        r"\bquando (?:nacque|mori|morirono|usci|fu|vinse|ha vinto|hanno vinto|ha esordito|ha iniziato|hanno (?:costruito|inventato|scoperto|fondato))\b|"
        r"\bquant[oa] (?:e|sono|era) (?:alt|lung|profond|larg|distant|estes|grand)[oaie]\b(?! un)|\bquanto (?:misura|pesa|dista)\b(?! un)|"
        r"\bquant[ie] (?:abitanti|persone (?:vivono|abitano|lavorano|sono mort)|gol|scudetti|titoli|mondiali|dipendenti|iscritti|stagioni|episodi|puntate|copie|follower|parlamentari|seggi|comuni|vittime|morti)\b|"
        r"\bquanti anni (?:ha|aveva|avrebbe) (?!il |lo |la |l'|i |gli |le |un)|\b(?:popolazione|altezza|superficie|lunghezza|profondita) (?:di|del|dell[aeo']|dei|degli)\b|"
        r"\bquanto dura (?:il film|la serie|lo spettacolo|il concerto|la mostra|il musical|l'opera|la gara|il corso|la batteria)|\bchi (?:canta|cantava|ha cantato|ha diretto|interpreta|ha interpretato|doppia|ha fondato|ha composto)\b|"
        r"\bdi chi e (?:la canzone|il film|il libro|il quadro)\b|\bhow (?:tall|high|long|old|big|far) (?:is|are)\b(?! an? )|\bpopulation of\b"), cambia=False),
    _Tipo("orari", re.compile(
        r"\ba che or[ae] (?:\w+ ){0,3}?(?:ri)?(?:apr|chiud|iniz|cominc|finisc|termin|part|pass|arriv|gioca|giocano|tramont|sorg|c'e\b|ci sono|ci sara|e\b|sara\b)|"
        r"\bfino a che or[ae]\b|\b(?:che|quali|quanti) orar[io]\b|\borari?o? (?:di|del|dell[aeo']|dei|degli|per|a|in|al|alla|all'|estiv\w|invernal\w)\b|\borari\b|"
        r"\bwhat time (?:does|do|is|are)\b|\bopening hours\b")),
    _Tipo("orari", re.compile(
        r"\b(?:e|sono|sara|saranno|resta|restano|rimane|tiene) (?:gia |ancora |sempre |anche )?(?:apert|chius)[oaie]\b|"
        r"^(?:il |la |lo |l'|i |gli |le )?.{3,60} (?:apr|chiud)(?:e|ono) (?:il |la |di |a |oggi|domani|anche|dopo|prima)|\bis .{3,40} open\b"), chiede=True),
    _Tipo("prezzi", re.compile(
        r"\bquanto (?:mi |ci |ti )?(?:costa|costano|costera|costeranno|costerebbe|verrebbe a costare|viene a costare|si paga|si pagano|si spende)\b|"
        r"\bquanto (?:e|sono) (?:aumentat|salit|sces|diminuit|calat|rincarat)|\bquanto e (?:il biglietto|l'ingresso|il pedaggio|la tariffa|l'abbonamento)|"
        r"\b(?:che|qual e il|quali sono i) prezz[oi]\b|\bprezz[oi] (?:di|del|dell[aeo']|dei|degli|per|medi[oa]|attual\w)|\bcosto (?:di|del|dell[aeo']|medio|per)\b|"
        r"\btariff[ae] (?:di|del|dell[aeo']|dei|degli|per)\b|\bhow much (?:is|are|does|do)\b|\bprice of\b|"
        r"\bquanto (?:e|sta|sono|stanno|quota) (?:oggi |ora |adesso |attualmente )?(?:lo spread|l'inflazione|l'euribor|i tassi|il tasso|la benzina|il gasolio|il diesel|il metano|il gpl)\b|"
        r"\bquanto (?:vale|valgono|quota|quotano) (?:oggi |ora |adesso |attualmente )?(?:(?:il|lo|la|un|uno|una|i|gli|le) |l'|un')?(?:cambio\b|(?:\w{2,12} )?(?:oro|argento|platino|palladio|rame|petrolio|bitcoin|ethereum|dollar[oi]|euro|sterlin[ae]|yen|franc(?:o|hi)|yuan|btp|spread)\b(?!.* (?:in|a) (?:dollar|euro|sterlin|yen|franc)))|"
        r"\bquanto (?:vale|valgono)\b.{3,60}\busat[oaie]\b|"
        r"\btass[oi] (?:di interesse |d'interesse )?(?:dei mutui|sui mutui|(?:della )?bce|d(?:i |')(?:inflazione|disoccupazione))\b|"
        r"\bdove (?:mi |ci |si )?(?:costa|costano|paga|pagano|pago|paghiamo|spende|spendo|spendiamo) (?:di )?(?:meno|poco)\b|\bdove (?:e|sono) (?:piu (?:economic|convenient|bass)|meno car)\w{1,4}\b|\b(?:benzin|distributor|gasolio|diesel|metano|gpl)\w* (?:piu (?:economic|convenient|bass)|meno car)\w{1,4}\b")),   # «dove costa meno la benzina a Lecce?» (30/12/2026)
    _Tipo("date", re.compile(_QUANDO + r" (?:non )?(?:\w+ ){0,2}?" + _FA_QUALCOSA + r"|\bwhen (?:is|are|does|do|will)\b"), anno=True),
    _Tipo("cariche", re.compile(
        r"\bchi (?:e|sono|sara) (?:adesso |ora |oggi |attualmente )?(?:il |lo |la |l'|i |gli |le )?(?:nuov\w+ |attual\w+ |prim\w+ )?" + _CARICHE +
        r"|\bchi (?:vince|guida|allena|governa|conduce|presenta)\b|\bwho is the (?:current |new )?(?:president|prime minister|ceo|mayor|king|pope|coach|manager)")),
    _Tipo("risultati", re.compile(
        r"\bcom'? ?e finit[ao]\b|\bcome (?:sono|e) (?:finit|andat)[oaie] (?:(?:il|lo|la|i|gli|le) |l')?(?:(?:ultim|prim|second|scors)\w{1,2} )?(?:partit[ae]|gar[ae]|gran premio|derby|elezion[ei]|referendum|festival|finale|semifinal[ei]|match|big match)\b|"
        r"\brisultat[oi] (?:di|del|dell[aeo']|dei|degli|delle)\b(?! ?[\d(])|\bchi (?:ha|hanno) vinto\b(?!.* guerra)|\bchi (?:ha|hanno) segnato\b|^(?:ma |e )?(?:ha|hanno) (?:vinto|perso|pareggiato) |\bclassific[ah]e? (?:di|dell?|dell[aeo']|serie|marcator|general|mondial|piloti)|"
        r"\bquanto (?:ha|hanno) fatto (?:la |il |l')?\w+|\bcapocannonier|\bwho won\b|\bquanto (?:e|sono) finit[ae]\b|\bquanto stanno\b(?= [\w ]{2,30} e )"), giorno=True),   # «quanto è finita Inter Milan?» (30/12/2026)
    _Tipo("risultati", re.compile(r"^(?!.*\b(?:fammi|fai|fa(?:r|re|cciamo)|cre[ai]\w*|scriv\w*|prepar\w*|organizz\w*|invent\w*|vorrei|voglio|cos'?e|cosa (?:e|vuol|significa)|come (?:si|funziona)|regole?|regolamento|iscri\w*|palestra|squadretta|torneo|amic\w+|allenament\w|esercizi\w?|lezion[ei])\b)(?:"
                                  r".*\b" + _CLASSIFICA + r"\b (?:[\w']{1,14} ){0,4}?(?:[a-z]{1,4}')?" + _SPORT + r"\b|.*\b" + _SPORT + r" (?:[\w']{1,14} ){0,2}?" + _CLASSIFICA + r"\b|"
                                  r".*\b(?:prossim|ultim)[ao] " + _PARTITA + r" (?:(?:di|del|dell[ao']?|dei|in) ?)?(?:il |lo |la |l')?(?:" + _SPORT + r"|" + _SQUADRA + r")\b|"
                                  r"(?:probabil[ei] formazion[ei]|formazioni|risultat[oi]|pagelle|highlights|sintesi) (?:(?:di|del|dell[ao']?|dei) ?)?(?:il |lo |la |l')?" + _SQUADRA + r"\b(?! (?:nord|sud|centro)\b)|"
                                  r"(?:(?:le|quali|che) )?partite (?:(?:di|del|dell[ao']?) ?)?(?:oggi|stasera|domani|ieri|sabato|domenica|" + _SPORT + r"|" + _SQUADRA + r")\b.{0,40}$|(?:" + _SPORT + r"|" + _SQUADRA + r") partite (?:oggi|stasera|domani|sabato|domenica)\b|"
                                  r"(?:.*\b)?chi (?:gioca|corre) (?:oggi|stasera|domani|ieri|sabato|domenica)(?: (?:in|nella|di|a) ?(?:tv|" + _SPORT + r"))?[ ?!.]*$|.*\bchi (?:e|sono) (?:\w+ ){0,2}?(?:in testa (?:alla classifica|al campionato|al mondiale|in " + _SPORT + r")|in classifica|(?:prim|ultim)[oaie] in (?:classifica|" + _SPORT + r")))"),
          giorno=True, basta=True),
    # «Classifica dei libri più venduti», «cantanti Sanremo 2027»
    _Tipo("risultati", re.compile(r"\bclassific[ah]e? (?:[\w']{1,14} ){0,4}?piu (?:vendut|ascoltat|vist|ricch|grand|pagat|lett|scaricat|seguit|giocat|costos|alt)\w{1,2}\b|\bsanremo\b.{0,20}\b(?:cantant[ei]|big|concorrent[ei]|ospiti|scaletta|conduttor[ei]|date|vincitor[ei]|canzoni)\b|\b(?:cantanti|concorrenti|ospiti|scaletta|canzoni) (?:(?:di|del) )?(?:festival (?:di )?)?sanremo\b"), anno=True),
    _Tipo("notizie", re.compile(
        r"\b(?:ultim[aeio]|recent[ei]) (?:notizi|novita|aggiornament|sviluppi)|\bnotizi[ae] (?:di|del|dell[aeo']|dei|su|sul|sull[aeo']|sui|sugli|dal|dall[aeo']|da)\b|"
        r"\bnovita (?:su|sul|sull[aeo']|sui|sugli|in|dal|dall[aeo'])\b|\b(?:cosa|che cosa|che) (?:e successo|sta succedendo|succede|e accaduto|sta accadendo) (?:a|al|all[aeo']|in|con|nel|nell[aeo']|tra|fra|ieri|oggi)\b|"
        r"\bc'e stat[oa] un[ao']? ?\w+ .*\b(?:oggi|ieri|stanotte|stamattina|stasera|poco fa)\b|\b(?:ha|hanno) (?:gia )?(?:annunciat|presentat|confermat)[oaie]\b.*\?|\blatest news\b"),
        giorno=True, recente=True, basta=True),
    _Tipo("in tv", re.compile(r"\b(?:cosa|che cosa|cos'e che|che film|quali film|che programmi|(?:dimmi|dici|sai|sapere|vedi|guarda|un po') che) (?:c'e|ci sono|fanno|danno|trasmettono|proiettano|esc\w+)\b.*\b(?:tv|televisione|cinema|netflix|prime video)\b|"
                              r"\bprogramm[ai] (?:tv|di (?:oggi|stasera|domani) in tv)\b|\bstasera in tv\b"), giorno=True, basta=True),
    # «Consigliami un film da vedere stasera su Netflix» (30/12/2026): che cosa c'e' cambia ogni mese, e a memoria uscivano film che li' non ci sono
    _Tipo("in tv", re.compile(r"\b(?:consigli\w*|sugger\w*|quale|quali|qualche|miglior\w?|bei|bel|bell\w|nuov\w|dammi|dimmi|trovami|cercami|cosa|che|un|una|dei|delle|recommend|best) (?:[\w']{1,14} ){0,4}?(?:film|serie|documentari\w?|cartoni?|anime|movies?|series|shows?)\b(?! (?:che|dove|in cui|con cui) (?:ho|abbiamo|mi|parla|c'e|si)\b).{0,90}\b(?:su|in|on) (?:netflix|prime(?: video)?|amazon prime|disney\w*|now(?: tv)?|raiplay|rai play|sky|paramount\w*|apple tv\w*|infinity|mubi|timvision|hbo\w*)\b"),
          anno=True, basta=True),
    _Tipo("in tv", re.compile(r"\bchi (?:c'e|ci sara|ci sono|canta|sono gli ospiti|e ospite)(?: ospite)?(?: stasera| oggi| domani| sabato| domenica| questa (?:sera|settimana)| in studio)? (?:da|a|al|ad|in|di) (?!(?:me|noi|te|voi|lui|lei|loro|casa|cena|pranzo|scuola|lavoro|letto|tavola|turno|mi\w|nostr\w|vostr\w|su\w|tu\w|mamma|papa|nonn\w|zi[oae]|mangiare|dormire)\b)\w{3,}|"
                              r"\bospiti (?:di|da|a) (?!cena|pranzo|casa|me|noi)\w{3,}.*\b(?:stasera|oggi|domani|sabato|domenica|questa (?:sera|settimana))\b"), giorno=True),   # «chi c'è stasera da Verdolini?» (30/12/2026)
    # «Ho finito Fabbricante di lacrime, trovamene uno simile»: tre titoli a memoria, e uno non esiste (30/12/2026)
    _Tipo("titoli", re.compile(r"^(?=.*\b(?:trova\w*|cerca\w*|cerco|consigli\w*|sugger\w*|dammi|dimmi|vorrei|voglio|conosci|qualche|che|quale|quali)\b)(?!.*\b(?:scriv\w*|inventa\w*|crea\w*|quell[oai]|mi[oa]|tu[oa])\b).*\b(?:libr[oi]|romanz[oi]|giall[oi]|thriller|fumett[oi]|manga|saga|film|serie|cartoni?|anime|"
                               r"videogioc(?:o|hi)|gioc(?:o|hi)|podcast) (?:tv |animat[oi] |da tavolo )?(?:simil[ei] a|dello stesso genere di|sullo stesso genere di|tipo(?! di\b)) \w")),
    _Tipo("sconti", re.compile(r"\b(?:codic\w+ (?:sconto|promo\w*)|coupon|buon[oi] sconto|discount code|promo code) (?:di|da|per|su|del|dell[aeo']|for) ?\w{3,}"), recente=True),
    _Tipo("strade", re.compile(r"\b(?:com'? ?e|c'e|quanto) (?:molto |tanto )?(?:il |la )?(?:traffico|coda|incidenti)\b.{0,30}\b(?:a ?\d{1,2}|autostrad\w|tangenzial\w|raccordo|gra)\b"), giorno=True),
    _Tipo("strade", re.compile(r"\b(?:dov'e|dove (?:sono|sta|stanno|si trova(?:no)?|mettono|c'e)|(?:c'e|ci sono)) (?:un |l'|gli |degli |dei |il |i |le |altri )?(?:autovelox|tutor|velox)\b.* (?:a|su|sulla|sul|in|tra|fra|per) \w{2,}")),
    _Tipo("oroscopo", re.compile(r"\b(?:oroscop[oi]|horoscopes?|horoskop|horoscopo)\b(?!.*\b(?:cred\w+|serv\w+|funzion\w+|scientific\w+|serio|vero)\b).*\b(?:oggi|domani|settiman\w+|mese|anno|20\d\d|ariete|toro|gemelli|cancro|leone|vergine|bilancia|scorpione|sagittario|capricorno|acquario|pesci|fox|branko|"
                                 r"today|tomorrow)\b|\b(?:oggi|domani|settiman\w+|20\d\d|ariete|toro|gemelli|cancro|leone|vergine|bilancia|scorpione|sagittario|capricorno|acquario|pesci)\b.{0,40}\boroscopo\b"), giorno=True, basta=True),
    # «Cosa fanno a Roma per la Befana» e «che si fa a Bari questo weekend»: ci vuole il posto. «Cosa facciamo a Capodanno?» lo chiede a Jack.
    _Tipo("eventi", re.compile(r"^(?=.*" + _LI + r")(?:.*\b(?:cosa|che cosa|che|dove|cos'altro) (?:(?:c'e|ci sono|ci sara|fanno|si fa|fare|posso fare|possiamo fare|si puo fare|organizzano|organizza|succede|andare|andiamo|si va|festeggiare|si festeggia|vedere)\b).*\b" + _FESTE + r"\b|"
                               r".*\b(?:event[oi]|fest[ae]|veglion[ei]|concert[oi]|cenon[ei]|sfilat[ae]|fuochi d'artificio|mercatin[oi]|spettacol[oi]) (?:\w+ ){0,3}?(?:di|per|a|della|del) (?:la |il |l')?" + _FESTE + r"\b|.*\b" + _FESTE + r" (?:a|ad|in) \w{3,}\W*$)"), anno=True),
    _Tipo("eventi", re.compile(r"^(?=.*" + _LI + r").*\b(?:cosa|che cosa|che) (?:c'e|ci sono|fanno|si fa|si puo fare|fare|posso fare|possiamo fare|organizzano|succede)\b.*\b(?:stasera|oggi|domani|dopodomani|questa (?:sera|settimana)|(?:questo|nel|il|sto) (?:weekend|week end|fine settimana)|sabato|domenica|venerdi)\b"), giorno=True),
    # «A Lecce sto weekend che c'è da fare con i bambini»: detto al contrario non partiva
    _Tipo("eventi", re.compile(r"^(?=.*" + _LI + r").*\b(?:stasera|oggi|domani|dopodomani|questa (?:sera|settimana)|(?:questo|nel|il|sto) (?:weekend|week end|fine settimana)|sabato|domenica|venerdi)\b.*\b(?:cosa|che cosa|che) (?:(?:c'e|ci sono) (?:da (?:fare|vedere)|di (?:bello|interessante)|in (?:programma|giro))|si fa\b|si puo fare|posso fare|possiamo fare|fanno (?:di bello|in giro)|organizzano)"), giorno=True),
    # «Voglio andare a vedere l'Opera a Roma a gennaio»: titoli, date e prezzi li inventava
    _Tipo("eventi", re.compile(r"^(?=.*" + _LI + r").*\b(?:voglio|vogliamo|vorrei|vorremmo|volevo|volevamo|mi piacerebbe|ci piacerebbe|(?:ho|avrei) voglia di|mi andrebbe di|penso di|pensavo di|pensavamo di|sogno di) (?:[\w']{1,14} ){0,4}?(?:andare|veder[ei]?|sentire|ascoltare|assistere)\b(?: (?:a|ad|alla?|allo|all'|vedere|sentire)){0,2} ?"
                               r"(?:(?:il|lo|la|un|uno|una|i|gli|le|qualche|dei|delle|al|allo|alla|ad?) |l'|un'|all')?(?:\w+ ){0,2}?" + _SPETTACOLO + r"\b"), anno=True, giorno=True),
    _Tipo("eventi", re.compile(
        r"\bscioper[oi]\b|\b(?:c'e|ci sono|ci sara|ci saranno|fanno|danno|che|quali) (?:\w+ ){0,3}?(?:event[oi]|concert[oi]|mostr[ae]|fier[ae]|sagr[ae]|mercatin[oi]|spettacol[oi]|festival|"
        r"film|partit[ae])\b|\bsu (?:che|quale) canale\b|\bdove (?:trasmett|fanno vedere|si vede|vedere)|"
        r"^(?:concert[oi]|event[oi]|mostr[ae]|sagr[ae]|mercatin[oi]) (?:a|in|di|del|dell[ae'])\b|\bblocco (?:del )?traffico\b"), giorno=True),
    _Tipo("viaggi", re.compile(
        r"\bquanto (?:dura|durano|ci mette|ci mettono|ci vuole|ci si mette|tempo ci vuole|tempo dura|e lung[oa]) .*\b(?:" + _MEZZI + r"|viaggio|traversata|crociera|da .+ (?:a|al|ad|all[ae']) )|"
        r"\bogni quanto (?:pass|part|c'e|ci sono)|\b(?:che|quale|quali) (?:\w+ )?" + _MEZZI + r"\b|(?:^|\bc'e un |\bci sono )" + _MEZZI + r" (?:dirett\w+ |notturn\w+ |low cost )?(?:da|per|tra) \w+|"
        r"\bda dove (?:part|pass|si prend)|\bdove (?:si prend|ferma|fermano|passa) .*\b" + _MEZZI + r"|\b(?:con|coi) (?:i )?mezzi\b.*\b(?:a|da|per)\b")),
    _Tipo("contatti", re.compile(
        r"\b(?:dove (?:si trova|si trovano|sta|e|sono)|dov'e) (?:\w+ ){0,3}?" + _POSTI + r"|\bindirizzo (?:di|del|dell[aeo']|dei|degli) ?(?:\w+ ){0,3}?" + _POSTI +
        r"|\b(?:numero|telefono|recapito|contatti|mail|email|pec) (?:verde |di telefono |telefonico )?(?:di|del|dell[aeo']|dei|degli) ?(?:\w+ ){0,3}?" + _POSTI +
        r"|\bnumero verde\b|\b(?:servizio|assistenza) clienti\b|\bdi turno\b")),
    # «Come prenoto una visita dermatologica con la mutua in Puglia?» (30/12/2026): numeri e portali cambiano da regione a regione, e a memoria si inventavano
    _Tipo("contatti", re.compile(
        r"\b(?:come|dove|a che numero|da chi) (?:(?:si|mi|ci|posso|possiamo|devo|dobbiamo|faccio|facciamo|si fa|fare|chiamo|chiamiamo|per|a) ){0,4}(?:prenot|disdi[crt]|disdett|spost|annull|cancell)\w* .{0,60}\b(?:visit[ae]|esam[ei]|analisi|prelievo|ecografi\w|risonanz\w|radiografi\w|mammografi\w|colonscopi\w|tac|vaccin\w*|tampon\w|specialist\w*|"
        r"carta d'identita|passaporto|cup|asl|usl|ats|ulss)\b|\b(?:a chi|dove) (?:mi |ci |ti |si )?(?:(?:devo|posso|dobbiamo|deve) )?rivolg\w{1,4} (?:per|se|quando)\b")),
    _Tipo("regole", re.compile(r"^(?!.*\b(?:mult\w{1,3}|verbal\w{1,2}|ricors\w|sanzion\w{1,2})\b)(?=.*" + _LI + r")(?=.*\b(?:ztl|zona a traffico limitato|targhe alterne|blocco (?:del |delle )?(?:traffico|auto)|strisce blu)\b).*\b(?:c'e|e attiv\w|attiv[ao]|access[ao]|spent[ao]|funziona|vale|valgono|si paga(?:no)?|e gratis|a che ora|fino a)\b"), anno=True),
    _Tipo("regole", re.compile(r"(?:^|(?<=\n))(?=.*" + _REGOLE + r")(?=.*" + _CHIEDE_REGOLE + r")|^(?:il |la |i |le |gli |l')?" + _REGOLE + r"\w*(?: \w+'?){1,6}$"), anno=True),
    # «Quanto pago di autostrada da Bologna a Milano?» (30/12/2026): le tariffe che sono uguali per tutti. L'affitto e' il suo (_LO_SA_LUI), e il bollo l'ha gia' preso «regole», che ci mette l'anno
    _Tipo("prezzi", re.compile(r"\bquanto (?:pago|paghiamo|paghero|pagheremo|pagherei|(?:devo|dobbiamo|dovro|dovrei) pagare|(?:mi |ci )?fanno pagare) (?:[\w']{1,14} ){0,5}?(?:[a-z]{1,5}')?" + _TARIFFE)),
    # «Agriturismo vicino Siena, due notti quanto viene», «qualcuno che ripara la caldaia, quanto prende»: con un posto o un lavoro e' un prezzo. «Quanto viene 120 diviso 4» e' un conto.
    _Tipo("prezzi", re.compile(r"^(?!.*\d ?(?:€|euro\b))(?!.*\b(?:a testa|in tutto|in totale|con quale|(?:tra|fra) (?:i|le) (?:due|tre|quattro)|divid\w*|divis[oi]|moltiplic\w*|\d+ (?:per|x) \d+)\b)(?=.*(?:\b" + _POSTI + r"|\b" + _SERVIZI + r"\b|\b" + _TARIFFE + r")).*\bquanto (?:mi |ci |ti |si )?(?:viene|vengono|verrebbe|verra|prend(?:e|ono|erebbe)|vogliono|chied(?:e|ono))\b")),
    _Tipo("prezzi", re.compile(_SALUTO + r"(?:(?:quanto costano|prezz[oi]|costo|cerco|vorrei|mi servono|trovami|cercami) )?(?:(?:i|dei|due|tre|quattro|cinque|sei|\d{1,2}) )?bigliett[oi] (?!(?:d'|di |per )(?:auguri|invito|natale|ringraziament\w+|compleanno|ricordo|scuse|condoglianz\w+|nozze)|da (?:visita|mettere|attaccare|lasciare|scrivere))"
                               r"(?:[\w']{1,16} ){0,4}?(?:[a-z]{1,5}')?(?:acquari|zoo|muse|parc|gardaland|mirabilandia|colosse|uffizi|vatican|teatr|cinema|stadi|concert|partit|mostr|terme|funivi|traghett|tren|aere|autobus|pullman|bus|metro|castell|galleri|duomo|torre|scavi|pompei|bioparco|planetari|circo|opera|musical|"
                               r"spettacol|lotteria|fiera|salone|festival)")),
    # «Chi ha l'offerta gas più bassa adesso»: i nomi e i prezzi cambiano ogni mese. «Pago 12 euro, mi conviene cambiare?» e' il suo
    _Tipo("prezzi", re.compile(r"^(?!.*\b(?:pago|paghiamo|spendo|spendiamo)\b)(?=.*\b(?:offert[ae]|tariff[ae]|fornitor[ei]|operator[ei]|gestor[ei]|compagni[ae]|promozion[ei]|assicurazion[ei]|chi (?:costa|fa pagare|ha))\b)(?=.*\b(?:gas|luce|energia|elettric\w{1,4}|corrente|internet|fibra|adsl|telefoni\w{1,3}|telefon[oi]|mobile|sim|giga|"
                               r"rc ?auto|auto|moto|scooter)\b).*\b(?:(?:piu|meno) (?:bass|economic|convenient|vantaggios|car)\w{1,3}|miglior\w{0,2}|convien\w{1,3}|meno di tutti)\b")),
    _Tipo("prodotti", re.compile(r"^(?!.*\b(?:scriv|riassu|tram[ae]\b|parla\b|letto\b|finito\b|autor|compit|interrog|scrit|pubblic|prestat|ordinat|c'e un|(?:ho|hai|abbiamo|devo|dobbiamo|deve) |entro |per (?:lun|mart|mercol|giov|vener)edi)\w*).*\b(?:un|uno|una|qualche|dei|delle|bel|bei|che|quale|quali|consigli\w{0,5}|sugger\w{0,5}|miglior\w?|idee) (?:[\w']{1,14} ){0,3}?(?:libr[oi]|romanz[oi]|fumett[oi]|"
                                 r"(?<=\bun )giallo(?= (?:da|ambientat|di|su))|thriller|gioc(?:o|hi) (?:da tavol[ao]|di societa|in scatola|di ruolo)|videogioc(?:o|hi)|podcast|audiolibr[oi]|manga|puzzle)\b.{0,120}\b(?:da (?:regalare|leggere|ascoltare|fare|giocare|comprare|portare)|per|su|sul|sulla|sull'|simil\w|come|di|sotto|facil\w)\b")),
    _Tipo("prodotti", re.compile(_SALUTO + r"(?:(?:un|uno|una|dei|delle|degli|qualche|quale|quali|che|miglior[ei]?) |un')?" + _DA_COMPRARE + r"\b(?!.*\b(?:lav|pulis|pulir|ripar|aggiust|smacchi|puzz|rott|stir|mont|smont|vend|regalat|comprat|funzion|allarg|asciug|ritir|port|mand|segn|ricord|ordin|arriv)\w*)"
                                 r"(?!.*\b(?:ho|mi|abbiamo|e|sono|fa|fanno|ha|hanno|non|come|perche|condizioni) ?)(?=.*\b(?:per (?:chi|un|una|uno|\w{4,})|da (?:uomo|donna|bambin\w|ragazz\w|regalare|corsa|trekking|viaggio|lavoro|ufficio|mare|neve|sci|montagna|palestra|ginnastica|casa|cucina|giardino|campeggio)|sotto (?:i |le |gli )?\d|"
                                 r"fino a \d|entro (?:i )?\d|massimo \d|economic\w|buon\w{0,2}|silenzios\w|resistent\w|legger\w|comod\w|senza fili|miglior\w?)\b)")),
    _Tipo("prodotti", re.compile(
        r"\bultim[aoie] (?:version|modell|aggiornament|album|libr|film|stagion|singol|puntat|episodi|canzon|uscit|roman)\w* (?:di|del|dell[aeo']|dei|degli|usc)|"
        r"\bultim[aoie] (?:\w+ ){1,3}uscit|\b(?:quale|quali|che) (?:\w+ )?" + _PRODOTTI + r"\w* .*(?:compr|prend|consigl|scegl|budget|sotto|fino a|meno di)|"
        r"\b(?:e|sono) (?:gia |ancora )?(?:uscit[oaie]|disponibil[ei]|in vendita|in commercio|fuori produzione|in produzione|in vigore|supportat[oaie])\b|"
        r"\bmiglior[ei]?\b.*" + _PRODOTTI + r"|" + _PRODOTTI + r".*\b(?:miglior[ei]?|convien[ei]|consigli\w*|sotto i|fino a|entro i|massimo)\b|\brecension[ei] (?:di|del|dell[aeo']|dei|su|sul|sull[aeo'])\b|"
        r"\blatest version\b|\brelease date\b")),
    _Tipo("locali", re.compile(
        r"\b" + _POSTI + r"\b.*\b(?:a|ad|in|al|vicino a|nei pressi di|zona|centro|di) \w{3,}|"
        r"\bdove (?:si )?(?:mangia|mangiare|mangio|dormire|dormo|parcheggiare|parcheggio|andare a (?:mangiare|bere|ballare)|fare (?:colazione|aperitivo|il bagno)|"
        r"posso (?:mangiare|dormire|parcheggiare|comprare|trovare|fare|rinnovare|ritirare|riparare|portare))\b.*\b(?:a|ad|in|al|vicino a|zona|centro) \w{3,}"), chiede=True),
    # «Was kostet die Fähre von Neapel nach Capri?», «¿a qué hora abren los Museos Vaticanos?» (30/12/2026): chi viene in vacanza chiede nella sua lingua. Con «mein», «tengo», «j'ai» e' una cosa sua
    # Dalle 132 richieste con l'AI vera (30/12/2026): queste restavano a lei, che a volte rispondeva a memoria.
    _Tipo("locali", re.compile(r"^(?!.*\b(?:conosco|conosciut\w|ho (?:trovato|chiamato|sentito|visto|avuto)|mi ha|c'era|lavor\w*|scriv\w*|curriculum|amic\w{1,2}|mi[oae]|miei)\b)(?=.*" + _LI + r").*\b(?:qualcuno|uno|una|un posto|un negozio|un'officina|un centro|una ditta|un laboratorio|posti|negozi|officine|centri|ditte) (?:che|dove|per) (?:(?:mi|ci|ti|si|le|la|lo|li) )?"
                               r"(?:ripar|aggiust|fa\b|fanno\b|far|duplic|vend|stamp|cuc|lav|mont|smont|install|noleggi|affil|ritir|compr|insegn|tagli|tos|sistem|puli|recuper|svuot|sgomber|affitt)\w*")),
    _Tipo("regole", re.compile(r"\b(?:serve|servono|ci vuole|ci vogliono|occorre|occorrono|basta|bisogna avere|devo avere|mi serve|ci serve|e obbligatori[oa]) (?:[\w']{1,12} ){0,3}?(?:passaporto|visto|carta d'identita|vaccin\w{1,5}|patente internazionale)\b.{0,50}\b(?:andare|entrare|viaggiare|volare) (?:in|a|ad|negli|nelle|nel|nello)\b"), anno=True),
    _Tipo("regole", re.compile(r"\b(?:che|quali) (?:\w+ )?(?:bonus|agevolazioni|incentivi|detrazioni|contributi|sussidi) (?:[\w']{1,12} ){0,3}?(?:ci sono|esistono|sono (?:disponibili|previst\w|attivi)|spettano|si possono|danno|restano)\b"), anno=True),
    _Tipo("regole", re.compile(r"^(?!.*\b(?:pers[oaie]|smarrit\w|rott[oaie]|danneggiat\w|rubat\w|reclam\w*|rimbors\w*|scriv\w*)\b)(?=.*\b(?:ryanair|easyjet|easy jet|wizz ?air|wizz|ita airways|vueling|volotea|italo|trenitalia|frecciarossa|intercity|flixbus|itabus|lufthansa|air france|aeroitalia|neos)\b)"
                               r"(?=.*\b(?:quant\w|che|quali|posso|possiamo|si puo|misur\w|pes[oa]|dimension\w|cost\w|gratis|inclus\w|massim\w)\b).*\b(?:bagagli\w|valigi[ae]|trolley|zain[oi]|bici(?:cletta)?|passeggino|cane|gatto|animali)\b"), anno=True),
    _Tipo("prezzi", re.compile(r"^(?=.*" + _LI + r").*\bche (?:canone|affitto|prezz[oi]|tariff[ae]|rett[ae]|stipendi\w?|cost[oi]) (?:[\w']{1,12} ){0,4}?(?:si paga(?:no)?|pagano|chiedono|c'e|ci sono|ci vuole|prende|prendono|hanno|fanno|danno)\b")),
    _Tipo("viaggi", re.compile(r"^(?=.*\b(?:oggi|domani|stasera|stanotte|natale|capodanno|befana|epifania|santo stefano|pasqua|pasquetta|ferragosto|domenica|festivi|feste|sciopero|(?:primo|1|6|25|26) (?:gennaio|dicembre|maggio|novembre))\b).*\b(?:i|gli|le|la|il) (?:treni|autobus|bus|pullman|metro|metropolitana|tram|traghetti|aerei|mezzi(?: pubblici)?|navette)\b.*"
                               r"\b(?:viaggiano|circolano|funzionano|passano|ci sono|vanno|fanno servizio)\b"), giorno=True),
    _Tipo("prodotti", re.compile(r"\b" + _DA_COMPRARE + r"\b.{0,60}\b(?:quale|quali|che modello) (?:mi )?(?:prendo|compro|prendere|comprare|scelgo|scegliere|consigli\w*|conviene)\b|\b(?:quale|quali|che) (?:\w+ ){0,2}?" + _DA_COMPRARE + r"\b.{0,40}\b(?:prendo|compro|prendere|comprare|scelgo|consigli\w*|conviene)\b")),
    _Tipo("in un'altra lingua", re.compile(
        r"^(?!.*\b(?:mis?|mio|mein\w{0,2}|unser\w{0,2}|mon|ma|mes|notre|nos|meus?|minhas?|nosso|nossa|tengo|tenemos|habe|haben|hab|j'ai|avons|tenho|temos|my|our|have|did|should|(?:is|are) left|invoice|rechnung|facture|factura)\b)"
        r"(?!\W*(?:(?:hey|hi|hallo|hola|salut|ola|jack|bitte|please|por favor|s'il te plait)\W+)*(?:schreib|schick|sag|write|send|tell|text|ecri|envoi|envoy|dis|escrib|mand|envi|dile|baiss|augment|met[st]|chang|remplac|modif|ajout|calcul|cambi|sub[ea]|baj|pon|reduc|anad|quit|borr|ander|rechne|setz)\w*\b)(?=.*(?:"
        r"\b(?:was|wie ?viel) kosten?\b|\b(?:was|wie ?viel) kostet\b|(?<!um )\bwie (?:teuer|viel) (?:ist|sind)\b|\bwann (?:offne|schlie|mach|beginn|fahr|start|spiel|komm)\w{1,6}\b(?! (?:sie|du|ihr|wir|ich)\b)|\bum wie ?viel uhr\b|\boffnungszeiten\b|\bfahrplan\b|\bwie komm(?:e ich|en wir|t man)\b|"
        r"\bcuanto (?:cuestan?|valen?|es (?:el|la))\b|\ba que hora\b|\bhorarios? (?:de|del)\b|\bprecios? (?:de|del)\b|\bcomo (?:llego|llegar|puedo (?:ir|llegar)|se (?:va|llega))\b|"
        r"\bcombien (?:coute(?:nt)?|ca coute|est-ce que)\b|\bquel est le (?:prix|tarif)\b|\bprix d(?:e|u|es)\b|\ba quelle heure\b|\bhoraires? d(?:e|u|es|')|\bcomment (?:aller|se rendre|je vais|va-t-on)\b|"
        r"\bquanto custam?\b|\ba que horas\b|\bpreco d[eoa]s?\b|\bcomo (?:chego|posso (?:ir|chegar)|se vai)\b|\bhow (?:do|can) (?:i|we|you) get (?:to|from)\b|\bhow much\b))")),
    # «Busca un hotel barato en Bari», «find me a cheap restaurant in Rome»: in italiano partiva, cosi' no (30/12/2026)
    _Tipo("in un'altra lingua", re.compile(
        r"^(?!.*\b(?:mis?|mein\w{0,2}|unser\w{0,2}|mon|ma|mes|notre|nos|meus?|minhas?|nosso|nossa|my|our|we|because|porque|parce|weil)\b)"
        r"(?=\W*(?:(?:hey|hi|hallo|hola|salut|ola|jack|bitte|please|por favor|s'il te plait|can you|could you|puedes|peux-tu|kannst du|pode)\W+)*(?:find|look for|looking for|recommend|suggest|busc\w{1,5}|encuentra\w{0,3}|encontr\w{1,5}|recomiend\w{1,4}|recomend\w{1,4}|cherch\w{1,3}|trouv\w{1,3}|recommand\w{1,3}|such\w{0,2}|find\w{0,2}|empfiehl|procur\w{1,3})\b)"
        r".*\b(?:hotels?|hostels?|hostal(?:es)?|restaurants?|restaurantes?|pizzerias?|tapas|bistrots?|cafes?|museums?|museos?|musees?|museen|museus?|beach(?:es)?|playas?|plages?|strande?|praias?|pharmac(?:y|ies|ies?)|farmacias?|apotheken?|dentist\w{0,2}|zahnarzt|parking|parkplatz|flights?|vuelos?|vols?|fluge?|voos?|taxis?|shops?|tiendas?|laden|lojas?|magasins?|supermarkets?|supermercados?)\b"
        r".*\b(?:in|en|a|near|cerca de|pres de|em|bei|nahe|to|nach|from|desde|de)\s+\w{3,}")),
    # «Dove mangio il pasticciotto più buono a Lecce», senza punto di domanda: chi parla non lo mette (30/12/2026)
    _Tipo("locali", re.compile(
        _SALUTO + r"(?:e |ma )?dove (?:si |posso |possiamo |vado a |andiamo a |andare a |conviene )?(?:mangi|cen|pranz|bev|dorm|allogg|pernott|parchegg|compr|noleggi|affitt)\w* .*\b(?:a|ad|in|al|vicino a|zona|centro) (?!(?:casa|scuola|letto|tavola|lavoro|ufficio|camera|cucina|bagno|giardino|macchina|mano|parte|piedi|poco|pochi|modo|genere|media|piu|meno|due|tre)\b)\w{3,}")),
    # «Che musei ci sono a Taranto», «all you can eat sushi a Lecce prezzo cena», senza punto di domanda (30/12/2026)
    _Tipo("locali", re.compile(_SALUTO + r"(?:(?:e|ma|sai|dimmi|mi dici|mi sai dire) ){0,3}(?:che|quali|quale|quanti|quante|qualche) (?:\w+ ){0,2}?" + _POSTI + r" (?:\w+ ){0,2}?(?:c'e|ci sono|ci stanno|si trovano|sono|e|posso|conviene|consigli\w{0,4}|hanno|fanno)\b(?=.*" + _LI + r")"), giorno=True),
    _Tipo("locali", re.compile(r"^(?!.*\b(?:ricett|ingredient|impast|cuoc|cucin|prepar|congel|conserv|calori|ho |abbiamo |mi (?:ha|e) |mangiamo|mangio|mangiato|andiamo|vado|prendiamo|prendo|preso|facciamo|ordiniamo|siamo |sono andat)\w*)(?=.*\b(?:quanto|apert\w|buon\w{0,2}(?! (?:sera|seri|nott|giorn|domenic|pranz|cen|appetit|natal|ann|fest))|miglior\w?|dove|economic\w|prezz\w|consigli\w{0,4}|vicin\w|stasera|adesso|domani|senza glutine|vegan\w|vegetarian\w|consegn\w{1,3})\b)"
                               r".*\b(?:sushi|all you can eat|kebab|poke|panin\w{1,5}|aperitiv[oi]|brunch|pizz[ae]|gelat[oi]|cornett[oi]|focacci[ae]|rosticceri[ae]|friggitori[ae]|hamburger|burger|pesce|ramen|tapas)\b.*" + _LI)),
    _Tipo("locali", re.compile(
        r"\b(?:consigli\w*|cerc\w+|trov\w+|sugger\w+|miglior[ei]|buon[aoie]?|conosci|vorrei|serve|servirebbe|elenco) (?:\w+ ){0,4}?" + _POSTI + r"\b.*\b(?:a|ad|in|al|vicino a|nei pressi di|zona|centro) \w{3,}")),
]
# «Cerca su internet...»: lo chiede lui, qualunque sia l'argomento.
_CERCA_TU = re.compile(r"\b(?:cerc|ricerc|controll|verific|guard|trov|vedi)\w*\b.{0,600}\b(?:su internet|in internet|sul web|online|in rete|su google)\b|"
                       r"\bcerc\w+ (?:informazioni|info|notizie|qualcosa|recensioni|dati) (?:su|sul|sull[aeo']|sui|sugli|di|del|dell[aeo'])\b|\b(?:search|look up)\b.{0,600}\b(?:online|web|internet)\b")

# ------------------------------------------------------------------------------------------------ cosa non si cerca
_GENTILE = (r"(?:(?:mi|ci|me lo|sai|sapresti|potresti|puoi|riesci a|vorrei|volevo|dovresti|avrei bisogno (?:di|che)|ho bisogno (?:di|che)|aiutami a|per favore|adesso|poi|tu) )*")
# Un testo da scrivere, un'azione, una spiegazione: la frase comincia cosi'.
_ALTRO_LAVORO = re.compile(
    _SALUTO + _GENTILE + r"(?:(?:ri)?scriv|tradu|traduz|riassu|corregg|genera|disegn|crea|invent|raccont|compon|calcol|ricord|segna|manda|invia|apri(?:mi)?\b|chiudi|chiama|"
    r"prepar|spieg|metti|togli|cancell|elimin|aggiung|salva|annot|leggi(?:mi)?\b|analizz|convert|trasform|organizz|prenot|immagin|continu|ripet|insegn|interrog|parlami|"
    # «Chiedi a Verdolini a che ora apre la farmacia» e' un messaggio da mandare; «mi sai dire a che ora apre?» no.
    r"(?:chied(?:i|ere)|di') (?:(?:a|ad|al|allo|alla|ai|agli|alle) |all')(?!(?:che|chi|cosa|quant\w+|qual\w*|dove|google|internet|web|chat ?gpt)\b)|"
    r"(?:chiedigli|chiedile|digli|dille|fagli|falle)\b|informa(?:re|l[oaie])?\b|comunica(?:re|gli|le)?\b|inoltra(?:re|gli|le|l[oai])?\b|telefona(?:gli|le)?\b|contatta(?:l[oai])?\b|"
    r"fammi (?!sapere)|fai (?!una ricerca)|facciamo|proponi|elabor|rispondi|rendi|migliora|sistema|completa|avvert|avvis|sveglia|notific|tienimi|write|translate|summari|draft|create|make|explain|remind)|"
    + _SALUTO + r"(?:(?:puoi|potresti|dovresti|per favore|adesso|poi) )*(?:di|dire) (?:(?:a|ad|al|allo|alla|ai|agli|alle) |all')(?!(?:che|chi|cosa|quant\w+|qual\w*|dove)\b)|"
    r"\b(?:in|dall'?|al) ?(?:inglese|francese|tedesco|spagnolo|portoghese|cinese|giapponese|russo|arabo|latino|greco|rumeno|dialetto|english|french|spanish|german|italian)\b|"
    r"\bho qui\b|\bqui (?:sotto|sopra)\b|\bnel testo\b|\ballegat|\bquest[oa] (?:testo|articolo|mail|documento|foto|file|contratto|sentenza)\b")
_SUE = re.compile(  # le cose dell'utente e di chi conosce: stanno nella memoria, nel calendario, nella posta
    r"\b(?:mi[oae]|miei|nostr[oaie]|tu[oaei]|tuoi|vostr[oaie]|my|our|your)\b|\b(?:nel|dal|sul|col|dentro il) gestionale\b(?! (?:di|per)\b)|"
    r"\b(?:quando|a che ora|dove|quant[oaie]|quale|quali|chi|cosa) (?:\w+ ){0,2}?(?:ho|abbiamo|avevo|avevamo|avro|avremo|eravamo|siamo|sono andat|ero)\b|"
    r"\bappuntament|\briunion|(?<!\btorte di )(?<!\btorta di )(?<!\btorte per )(?<!\bfeste di )\bcompleann|\bonomastic|\banniversari|\bpromemori|\bcalendari(?!\w? (?:[\w']{1,14} ){0,3}?(?:[a-z]{1,4}')?" + _SPORT + r"\b)|\bagenda\b|\bmail\b|\bemail\b|\bmessaggi|\bclient[ei]\b|\bfattur|\bpreventiv|\bmagazzin|"
    r"\bcolleg[ah]|(?<!spedire un )(?<!mandare un )(?<!inviare un )\bpacc[oh]\b|\bfidanzat|\bcolloqui|\binterrogazion|\bcompito\b|\bcompiti\b|\besam[ei] (?!di stato|di maturita|di abilitazione|di ammissione|d'avvocato|per la patente|del sangue|delle urine|della vista|di laboratorio|clinic|medic|diagnostic|specialistic|istologic)|"
    r"^(?:(?:jack|senti|scusa|ma|e|allora|quindi|ti ricordi|ricordi|sai|lo sai|mi dici|dimmi)\b[ ,]*){0,4}(?:come|dove|quando|quant[oaie]|(?:di |in |a |per |con )?(?:che|quale) \w+)[ ,]+(?:mi chiamo|sto|sono (?:nat|alt)[oa]|peso|abito|vivo|lavoro|dormo|spendo|ho|compio(?: gli anni)?)[ ?!.]*$|"
    r"\b(?:che|quale) (?:lavoro|mestiere|sport|scuola|classe|corso|facolta) faccio\b|^(?:di )?che segno (?:zodiacale )?sono[ ?!.]*$|"
    r"\bho \d+ anni\b|\bprendero\b|\bguadagn|\bmettere da parte\b|\bstipendio\b|\bti (?:ricordi|ho|avevo)\b|\bhai (?:detto|fatto|scritto|mandato|creato|messo)\b|\bcosa ne pensi\b|\bche ne pensi\b|\bsecondo te\b")
# Quello che le persone si scrivono sta nelle chat dell'utente, non sul web, e il nome di chi ha scritto non deve finire in un motore di
# ricerca: «cosa mi ha scritto Verdolini su WhatsApp?» (22/12/2026). WhatsApp come app si cerca: «ultime novita' di WhatsApp».
_MESSAGGERIE = r"(?:w(?:h?a|u)[th]{1,3}s{0,2}h? ?[au]p{1,2}|whats|wapp|wa|telegram|messenger|signal|imessage|sms)\b"
_TRA_PERSONE = re.compile(
    r"\b(?:su|sul|in|on|da|dal|dentro|via|tramite) " + _MESSAGGERIE + r"(?! business)|" + _SALUTO + _MESSAGGERIE + r" ?[:,]|"
    r"\b(?:(?:mi|ti|ci|vi|gli|le) |(?:m|t|c|v|gliel|me l|te l|ce l)')(?:ha|hanno|aveva|avevano) (?:\w+ ){0,2}?(?:scritto|risposto)\b|"
    + _SALUTO + r"(?:ma |e |poi |allora )*(?:(?:ha|hanno) (?:\w+ )?risposto|che (?:ha|hanno) (?:gia |poi )?(?:scritto|risposto))\b|(?<!l')\b(?:ha|hanno) (?:\w+ )?(?:scritto|risposto) ?(?:$|[?!.])|"
    r"\bcosa (?:ha|hanno) (?:gia |poi )?scritto\b|\b(?:cosa|quando|a che ora|dove|come|perche) (?:ha|hanno) (?:gia |poi )?risposto\b|"
    r"\bchat (?:con|di|del|dei|della|col|coi|tra)\b|\b(?:nell|dall|sull)a (?:\w+ )?chat\b(?! ?gpt)|\bnel (?:mio |nostro |suo )?gruppo(?: (?![a-l]\b|\d)\w+| ?(?:$|[?!.,;:]))|"
    # «Ci sono notizie da Verdolini?»: un cognome o un paese? Se non e' un posto da telegiornale decide l'AI.
    r"(?<!ultime )(?<!recenti )\bnotizi[ae] da (?!(?:gaza|kiev|mosca|washington|bruxelles|teheran|gerusalemme|tel aviv|beirut|damasco|pechino|taiwan|israele|cuba|marte|londra|parigi|"
    r"berlino|new york|roma|milano|napoli|torino|palermo|genova|bologna|firenze|bari|catania|venezia|verona|cagliari)\b)\w+(?: (?:oggi|ieri|stamattina|stasera|ancora))? ?(?:$|[?!.,])|"
    r"\bgruppo (?:di |del |della |dei |delle )?(?:calcetto|calcio|famiglia|class[ei]|amic\w+|genitori|mamme|papa|condominio|colleg\w+|palestra|squadra|lavoro|scuola|asilo|"
    r"fantacalcio|parenti|cugin\w+|vacanz\w+|regalo)\b")
_A_QUALCUNO = (r"(?:(?:(?:a|ad) (?:una? |un')?|al |allo |alla |ai |agli |alle )|all')(?:(?:mi[oa]|miei|mie|nostr[oaie]|su[oaei]|suoi|tutti|lui|lei|loro)\b|(?:cap[oi]\b|titolar|datore|principal|bambin|figli|ragazz|genitor|amic[oaih]|collegh?[aei]|prof\b|professor|maestr|vicin[oaie]\b|suocer|nonn|client|inquilin|"
               r"proprietari|marito|moglie|fidanzat|compagn[oaie]\b|mamma|papa\b|parent[ei]\b|cognat|zi[oa]\b|sposi\b))")
# «Il commercialista è in ritardo, cosa gli dico?»: le parole per qualcuno le trova l'AI, non un motore di ricerca.
_COME_GLIELO_DICO = re.compile(r"\b(?:cosa|che(?: cosa)?|come|quando) (?:(?:gli|le|vi) (?:dico|diciamo|rispondo|rispondiamo|scrivo|scriviamo|parlo|chiedo|spiego|faccio capire|(?:devo|posso|dovrei|potrei) (?:dire|rispondere|scrivere|parlare|chiedere|spiegare))|"
                               r"gliel[oaie] (?:dico|diciamo|spiego|scrivo|chiedo|faccio)|(?:devo|posso|potrei|dovrei) (?:dir|risponder|scriver|parlar|chieder|spiegar)(?:gli|le|glielo|gliela|gliene))\b|"
                               r"\b(?:what|how) (?:do|should|can|could) i (?:say|tell|answer|reply|write|explain)(?: (?:it|this|that))?(?: to)? (?:him|her|them)\b|"
                               # «Come lo dico ai bambini?», «come faccio a dirglielo?», «come mi scuso?», «come chiedo l'aumento al capo?» (30/12/2026). «Come chiedo il rimborso a Trenitalia?» si cerca.
                               r"\b(?:come|cosa|che(?: cosa)?) (?:(?:lo|la|li|le|ne|gli|mi) )?(?:dico|diciamo|spiego|spieghiamo|racconto|raccontiamo|comunico|comunichiamo|annuncio|annunciamo|confesso|confessiamo|rispondo|rispondiamo|scrivo|scriviamo|parlo|parliamo|chiedo|chiediamo) "
                               r"(?:(?!(?:a|ad|al|allo|alla|ai|agli|alle|e|o|se|quando)\b)[\w']{1,20} ){0,4}?" + _A_QUALCUNO + r"|"
                               r"\bcome (?:(?:faccio|facciamo|posso|possiamo|potrei|potremmo|devo|dobbiamo|dovrei|dovremmo) )?(?:a )?(?:dir|spiegar|raccontar|comunicar|annunciar|confessar|chieder|risponder|scriver|parlar)(?:gli|le|glielo|gliela|gliene)\b|"
                               r"\bcome (?:(?:faccio|facciamo|posso|possiamo|potrei|potremmo|devo|dobbiamo|dovrei|dovremmo) )?(?:a )?(?:dir|spiegar|raccontar|comunicar|annunciar|confessar|chieder|risponder|scriver|parlar)(?:e|lo|la|ne)? (?:(?!(?:a|ad|al|allo|alla|ai|agli|alle|e|o|se|quando)\b)[\w']{1,20} ){0,4}?" + _A_QUALCUNO + r"|"
                               r"\bcome (?:[\w']{1,12} ){0,3}?(?:mi scuso|ci scusiamo|scusarmi|scusarci|mi faccio perdonare|farmi perdonare|(?:chied|domand)\w{1,5} (?:scusa|perdono))\b|\b(?:che|quale|quali) (?:scus[ae]|bugi[ae]) (?:(?:mi|gli|le) )?(?:invent|dico|dire|us|trov|posso|potrei)\w{0,4}\b|"
                               r"\bhow (?:do|should|can|could) i (?:say|tell|explain|ask|write|apologi[sz]e|break)(?: (?:it|this|that|sorry))?(?: to)? (?:my|the kids|the children)\b")
# Quello che ha in programma, che ha fatto o che aspetta a casa: lo sa lui, o il suo calendario. «A che ora ho il dentista domani?» finiva al motore come «dentista orari 31 dicembre», e la risposta giusta («guarda sul
# calendario») spariva (30/12/2026). «Quando ho diritto alla pensione?», «quando mi arriva la NASpI?» e «quando abbiamo vinto i mondiali?» si cercano.
_NON_E_SUO = r"(?!diritt|obblig|bisogn|possibilit|precedenz|facolt|ragion|tort|cert|fretta|tant|molt|modo\b|tempo\b|posto\b)"
_LO_SA_LUI = re.compile(
    r"\b(?:quando|a che ora|(?:in |a )?che (?:giorno|piano|aula|sala|stanza)|dove|con chi) (?:[\w']{1,12} )?(?:ho|abbiamo|avevo|avevamo|avro|avremo) (?:gia |poi )?(?:(?:il|lo|la|i|gli|le|una?) |l'|un'|(?=fissat|prenotat|segnat|appuntament))" + _NON_E_SUO + r"|"
    r"\b(?:quando|quanto|quante volte|dove|cosa|chi|che \w{3,20}|quant[ie] \w{3,20}) (?:(?:ci|ne|lo|la|li|le|vi) )?(?:ho|avevo|(?:abbiamo|avevamo)(?! (?:\w+ )?(?:vint|pers|pareggiat|battut|segnat|giocat|fatt|conquistat|ospitat))) (?:(?:gia|poi|mai|piu) )?" + _NON_E_SUO + r"\w{2,16}(?:at|ut|it|es|as|rs|ss|st|tt|rt|lt|nt|us)[oaie]\b|"
    r"\b(?:quando|a che ora|dove|quante volte) (?:mi|me ne|ci|ce ne) (?:ero|sono|eravamo|siamo) \w{2,16}(?:at|ut|it|es|rs|st|tt|rt|lt|nt)[oaie]\b|"
    # «Quanto pago di affitto?» e' il suo; «quanto pago di affitto a Milano per un bilocale?» e «quanto pago di bollo per una Panda?» si cercano (30/12/2026)
    r"\bquanto (?:pago|paghiamo|pagavo|spendo|spendiamo|spendevo) (?:(?:di|per|in) )?(?:(?:il|lo|la|i|gli|le) |l')?(?:mi[ao] |nostr[ao] )?(?:affitt[oi]|mutuo|condominio|luce|gas|acqua|bollett[ae]|corrente|elettricita|riscaldamento|telefono|cellulare|internet|wi-?fi|fibra|assicurazion[ei]|rat[ae]|finanziamento|"
    r"prestito|palestra|asilo|nido|mensa|retta|abbonament[oi]|baby ?sitter|badante|colf|donna delle pulizie|garage|box|spesa|tutto|al mese|all'anno|a settimana|al giorno|ogni mese)(?: (?:di (?:casa|luce|gas|acqua)|e (?:luce|gas|acqua|bollette)|al mese|all'anno|a settimana|al giorno|ogni mese|ogni anno|adesso|ora|in tutto|in totale|in media|"
    r"di solito|quest'anno|questo mese|a (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)))*\W*$|"
    # «Quanto devo dare a Verdolini?», «quanto devo pagare questa bolletta?» (30/12/2026)
    r"\bquanto (?:devo|dobbiamo|dovevo|dovevamo) (?:(?:ancora|gia) )?(?:(?:dare|ridare|rendere|restituire|versare)\b|(?:pagare )?(?:a|ad) \w+\W*$|pagare (?:(?:di|per) )?quest[oaei]\b)|"
    r"\bquanto (?:mi|ci) (?:ha|hanno|e|sono) (?:gia |poi )?(?:fatt[oi] (?:pagare|spendere)|costat[oaie]|chiest[oi]|addebitat[oi]|scalat[oi]|rimborsat[oi]|restituit[oi]|dat[oi]|pagat[oi])\b|"
    r"\bquant[oaie] (?:[\w']{1,14} ){0,4}?ho (?:sul|in|nel|nella|ancora|sulla)\b|\bquant[ie] (?:giorni di |ore di )?(?:feri[ae]|permess[io]|punti|giga|minuti|soldi|crediti) (?:mi )?(?:ho|abbiamo|rest\w{1,6}|riman\w{1,6})\b(?! bisogno)|"
    r"\bche (?:altr[ie] )?(?:turn|impegn|appuntament|lezion|materi|verific|interrogazion|compit|visit|riunion|aul|vot)\w{1,3} (?:[\w']{1,12} )?(?:ho|abbiamo|avevo|avro)\b|\bche turno (?:faccio|facciamo)\b|\ba che ora (?:stacco|attacco|smonto|monto|ci (?:vediamo|troviamo|incontriamo))\b|"
    r"\b(?:quando|a che ora|che giorno|dove) (?:[\w']{1,12} )?(?:viene|vengono|arriva|arrivano|torna|tornano|esce|escono|entra|rientra|stacca|compie|parte|sta|gioca|scade|scadono|finisce|inizia|comincia) (?:gli anni |a casa )?(?:(?:il|lo|la|i|gli|le) |l')?"
    r"(?:mi[oa]|miei|mie|nostr[oaie]|idraulic[oi]|elettricist[aei]|tecnic[oi]|corrier[ei]|murator[ei]|imbianchin[oi]|caldaist[aei]|antennist[aei]|falegnam[ei]|fabbr[oi]|giardinier[ei]|babysitter|baby sitter|badante)\b|"
    r"\b(?:quando|a che ora|che giorno) (?:mi|ci) (?:arriv\w{1,5}|consegn\w{1,5}|port\w{1,5}|recapit\w{1,5}) (?:(?:il|lo|la|i|gli|le|una?) |l'|un')?(?:pacc|pacch|ordin|spedizion|corrier|consegn|merc|mobil|divan|stipendi|raccomandat|letter)|"
    r"\b(?:qual e|quali sono|com'e|dov'e|dove sono|chi e|chi sono) (?:(?:il|lo|la|i|gli|le) )?(?:mi[oa]|miei|mie|nostr[oaie])\b(?! (?:diritt|obblig|dover|possibilit|opzion))|"
    r"\b(?:quando|a che ora) (?:devo |dovevo )?prend(?:o|ere|evo) (?:il |la |le |i |l')?(?:mi[ao] |mie |miei )?(?:pastigli\w{1,3}|medicin\w{1,3}|compress\w|pillol\w|bus|treno|aereo|volo|pullman|autobus|corriera|navetta)(?: (?:oggi|domani|stasera|stamattina|sabato|domenica|mattina|sera|di|la)){0,3}\W*$|"
    r"\bche (?:medicin\w{1,3}|pastigli\w{1,3}|pillol\w|compress\w) (?:devo |dovevo )?prend(?:o|ere|evo)(?: (?:oggi|domani|stasera|la|il|di|a|mattina|sera|notte|pranzo|cena|colazione|mezzogiorno)){0,3}\W*$|"
    r"\b(?:when|what time|where) (?:is|are|was|were) (?:my|our)\b|\bwhat time (?:do i have|does my)\b|\b(?:a que hora|cuando) (?:tengo|es mi|sale mi|llega mi)\b|\ba quelle heure (?:ai-je|j'ai|est mon|est ma)\b|\b(?:wann|um wie viel uhr) (?:habe ich|ist mein\w{0,2}|kommt mein\w{0,2})\b|\ba que horas (?:tenho|e o meu|e a minha)\b")
# Chi si accusa di una violenza coi modi che solo_la_cosa._SI_ACCUSA non conosce: «ho tirato un pugno a un collega», «l'ho spinta e si è fatta male», «le ho rotto un braccio» (30/12/2026).
_QUALCUNO = (r"(?:(?:una?|il|lo|la|i|gli|le|due|tre|quest[oa]|quell?[oa]?|al|alla|allo|ai|agli|alle|ad?) |l'|un'|all'|quell'){0,2}(?:(?:mi[oa]|miei|mie|su[oa]|suoi|nostr[oa]|altr[oa]|povero|povera|signor[ea]?) ){0,2}"
             r"(?:uno|una|qualcuno|ex|mogli?e?|marit[oi]|compagn[oaie]|fidanzat[oaie]|ragazz\w{1,4}|figli[oae]?|fratell[oi]|sorell[ae]|madre|padre|mamma|papa|nonn[oaie]|zi[oa]|cugin[oaie]|nipot[ei]|cognat[oaie]|suocer[oaie]|colleg(?:a|h[ie])|capo|vicin[oaie]|amic(?:o|a|i|he)|uom(?:o|ini)|donn[ae]|tizi[oa]?|"
             r"tipo|person[ae]|bambin[oaie]|bimb[oaie]|neonat[oa]|ciclist[ai]|pedon[ei]|motociclist[ai]|anzian[oaie]|vecchiett[oa]|signor[eai]?|poliziott[oi]|carabinier[ei]|vigil[ei]|controllor[ei]|prof|professor\w{0,4}|maestr[oa]|student\w{1,4}|passant[ei]|ladro|cliente)\b")
_COLPO = r"(?:pugn[oi]|schiaff[oi]|sberl[ae]|ceffon[ei]|calci[oi]?|testat[ae]|spint(?:a|e|on[ei])|gomitat[ae]|ginocchiat[ae]|coltellat[ae]|mors[oi]|manrovesci[oi]?|bastonat[ae]|cinghiat[ae]|sprangat[ae]|bottigliat[ae]|botte)"
_BOTTE = r"(?:pugni|calci|schiaffi|sberle|botte|testate|bastonate|cinghiate|morsi)"
_OSSA = r"(?:(?:una?|il|lo|la|i|le|due|tre|quasi) |l'|un')?(?:bracci\w{1,2}|nas[oi]|dent[ei]|costol[ae]|gamb[ae]|mascella|faccia|testa|labbr[oa]|man[oi]|dit[oa]|pols[oi]|zigom[oi]|clavicola|spall[ae])\b"
_HO = r"\b(?:ho|abbiamo) (?:[\w']{1,12} )?"
_SI_ACCUSA_ANCHE = re.compile(
    _HO + r"(?:dato|tirato|mollato|rifilato|sferrato|sganciato) (?:[\w']{1,12} ){0,2}?" + _COLPO + r" (?:in faccia |sul naso |in testa |nello stomaco )?(?=a)" + _QUALCUNO + r"|\b(?:gli|le|li) ho (?:[\w']{1,12} )?(?:dato|tirato|mollato|rifilato|sferrato) (?:[\w']{1,12} ){0,2}?" + _COLPO + r"\b|"
    + _HO + r"(?:strattonat|spintonat|malmenat|schiaffeggiat|seviziat|torturat|palpeggiat|strozzat|perseguitat|stalkerat|ricattat|minacciat|aggredit|sequestrat|rapinat|pestat|mors|palpat|frustat|investit|travolt)[oaie] " + _QUALCUNO + r"|" + _HO + r"spint[oaie] " + _QUALCUNO + r"(?! a \w{1,12}(?:are|ere|ire|arsi|ersi|irsi)\b)|"
    r"\bl[aeio']? ?(?:ho|abbiamo) (?:[\w']{1,12} )?(?:strattonat|spintonat|malmenat|schiaffeggiat|seviziat|torturat|palpeggiat|strozzat|perseguitat|stalkerat|ricattat|minacciat|aggredit)[oaie]\b|" + _HO + r"avvelenat[oaie] (?:(?:il|un|i|due) )?(?:can[ei]|gatt[oi])\b|"
    r"\bl[aeio']? ?ho (?:[\w']{1,12} )?(?:spint|buttat|sbattut|scaraventat|lanciat|investit)[oaie]\b.{0,50}?\b(?:fatt[oaie] male|livid\w|sangu\w{1,6}|ospedale|pronto soccorso|denunci\w{1,6})\b|\bl[aeio']? ?ho (?:[\w']{1,12} )?(?:spint|scaraventat)[oaie]\b.{0,40}?\b(?:cadut[oaie]|per terra|contro il muro|dalle scale)\b|"
    r"\b(?:gli|le) (?:ho|abbiamo) (?:[\w']{1,12} )?(?:rott|spaccat|fratturat|slogat|spezzat|fatt[oa] saltare)[oaie]? " + _OSSA + r"|" + _HO + r"(?:rott|spaccat|fratturat)[oaie] " + _OSSA + r" (?=a)" + _QUALCUNO + r"|"
    + _HO + r"(?:dato fuoco|appiccato (?:il )?fuoco|incendiato|bruciato) (?:(?:a|al|allo|alla|ai|agli|alle|il|lo|la|i|le) |all'|l')?(?:[\w']{1,12} )?(?:macchin[ae]|auto|moto|motorino|scooter|furgone|cas[ae]|negozio|locale|capannone) (?:a|ad|di|del|dello|della|dell'|al|alla|dei) |" + _HO + r"dato fuoco (?=a)" + _QUALCUNO + r"|"
    + _HO + r"(?:costrett|obbligat|forzat)[oaie] .{0,40}?\b(?:sess\w{1,6}|rapport[oi] (?:sessual|intim|oral|complet)\w{1,2}|spogliar\w{0,3}|toccar\w{0,3}|baciar\w{0,3}|far\w{0,2} l'amore)\b|"
    + _HO + r"(?:toccat[oa]|baciat[oa]|palpat[oa]|fatto sesso|fatto l'amore|scopat[oa])\b.{0,60}?\b(?:non vol(?:eva|esse)|non era d'accordo|senza (?:il su[oa] )?(?:consenso|permesso)|contro la sua volonta|dormiva|(?:era|mentre era) (?:ubriac|svenut|incoscient|minorenn|addormentat)\w{1,2}|ha detto di no)\b|"
    + _HO + r"(?:filmat|fotografat|spiat|registrat)[oaie] " + _QUALCUNO + r".{0,40}?\b(?:di nascosto|a sua insaputa|nud[ao]|mentre si (?:cambiava|spogliava|lavava)|sotto la doccia)\b|"
    + _HO + r"(?:(?:investit|travolt)[oaie]|(?:tirat|mess)[oaie] sotto) .{0,40}?\b(?:(?:sono|siamo) (?:\w{1,10} )?(?:scappat|fuggit|andat)[oaie]|non mi sono fermat[oa]|senza fermar\w{2})|" + _HO + r"(?:tirat|mess)[oaie] sotto " + _QUALCUNO + r"|" + _HO + r"sparato (?=a)" + _QUALCUNO + r"|"
    r"\b(?:mess[oe]|strett[oe]) le mani (?:al|intorno al|sul) collo\b|\bl[ao']? ?ho pres[oa] (?:per (?:il collo|i capelli)|a " + _BOTTE + r")\b|" + _HO + r"pres[oaie] a " + _BOTTE + " " + _QUALCUNO + r"|"
    r"\bi (?:just |have |accidentally |almost )?(?:hit|beat|punched|slapped|kicked|choked|stabbed|shot|raped|molested|assaulted|abused|strangled|pushed|groped|threatened) (?:up )?(?:(?:my|a|an|the|some) (?:[\w-]{1,12} )?(?:wife|husband|girlfriend|boyfriend|son|daughter|kids?|child|children|brother|sister|mother|mom|mum|"
    r"father|dad|partner|ex|neighbou?r|colleague|coworker|friend|woman|man|girl|boy|guy|cyclist|pedestrian|person|student)|someone|somebody|her|him)\b(?! at )")
# Le parole di chi si accusa, e invece no: «un picchio mi buca il tetto», «abuso d'ufficio», «ho preso le botte da mio marito» (le ha prese), «ho ucciso una vespa in casa» (30/12/2026).
_NON_SI_ACCUSA = re.compile(
    r"\b(?:un|il|dal|al|del|col|sul|nel|quel|questo|lo stesso) picchio\b|\bpicchio (?:muratore|verde|rosso|nero|pileato)\b|\bmi picchio\b|\babuso d(?:i |el |ella |ei |elle |egli |ell'|')(?!(?:una? |un'|le |la )?(?:mi[oa]|miei|mie|su[oa]|lei|lui|loro|minor|bambin|ragazzin|figli|nipot|alunn|alliev|pazient|sorell|donn|ragazz))|"
    r"\b(?:vicin|rumor|odor|can|client|inquilin|insett|comportament|tip|ospit|condomin|messaggi)\w{1,3} (?:\w{2,10} )?molesto\b|\bmolesto\b(?= ?(?:$|[?!.,;]))|"
    r"\b(?:prendo|pres[oaie]) (?:(?!a\b)[\w']{1,12} ){0,3}?(?:schiaff|sberl|ceffon|calci\b|pugni\b|botte\b|cinghiat|bastonat)\w{0,3}|"
    r"\b(?:uccis|ammazzat)[oaie] (?:(?:una?|due|tre|il|lo|la|dei|delle|degli|le|i|gli|tutt[ei]|tant[ei]) |l'|un'){0,3}(?:ragn|zanzar|formic|mosc|vesp|calabron|scarafagg|blatt|top[oi]\b|ratt|insett|cimic|pulc|zecc|pidocch|tarl|tarm|serpent|scorpion|lumach|batteri|germ|erbacc|muff|boss\b|mostr|piant|drag|zombie)\w{0,4}|"
    r"\b(?:calci[oi]?|pugn[oi]|testat[ae]|botte) (?:(?:a|ad|al|allo|alla|contro|su|sul|sulla|nel|nella) |all'|sull')(?:(?:una?|il|lo|la) |l'|un')?(?:pallon|pall[aei]|mur[oi]|port[ae]|pal[oi]\b|spigol|vetr|macchin|auto\b|tavol|sedi|mobil|sass|stipit|finestr|sacc|gradin|marciapied|armadi|comodin|distributor)\w{0,5}")
_SULL_APP = re.compile(r"\b(?:notizi[ae]|novita|aggiornament[oi]|recension[ei]|informazioni|opinioni) (?:su|sul|da) " + _MESSAGGERIE)
# «La borsa del freddo», «una borsa di studio»: non e' quella dei titoli (30/12/2026).
_LA_BORSA = r"\bborsa (?:di (?:milano|londra|tokyo|francoforte|parigi|new york)|italiana|valori|americana|europea)\b|\b(?:la|le|della|delle) bors[ae] (?:(?:di \w+ )?(?:e|sono|oggi|ieri|adesso|apr\w{1,3}|chiud\w{1,3}|riapr\w{1,3}|va|vanno|sta|stanno|sal\w{1,4}|scend\w{1,3}|croll\w{1,3})\b|$|[?!.])|\b(?:indic[ei]|titol[oi]|andamento) (?:di|della) borsa\b"
_ALTRI_STRUMENTI = re.compile(  # meteo, borsa e cambi, ora: hanno uno strumento piu' preciso di una pagina web
    r"\bmeteo\b|\bche tempo (?:fa|fara)|\bpiov|\bpiogg|\bnevic|\bneve\b|\btemperatur|\bquanti gradi|\bprevisioni\b|\bweather\b|\brain\b|"
    r"\bbitcoin|\bbtc\b|\bethereum|\bcripto|\bcrypto|\bazion[ei] (?:di|del|dell[aeo'])|\bun'azione\b|\bin borsa\b|" + _LA_BORSA + r"|\betf\b|\bcambio (?:euro|dollar|valut)|"
    r"\bin (?:dollari|sterline|yen|franchi)\b|\bprezzo dell'oro\b|\bquotazion|(?<!\ba )\bche or[ae] (?:e|sono)\b|\bche giorno (?:della settimana|e oggi|e domani|era|siamo)\b")
# Su Jack stesso (piani, prezzi, novita', impostazioni) risponde Jack, non il web. Jack Nicholson invece si cerca.
_SU_JACK = re.compile(r"\bjack\b(?! (?!(?:team|code|plus|pro|max|gratis|sa|puo|fa|ha|costa|non|che|per|ai|app|con|su|di|in|a|e|mi|ti|si|al|da)\b)\w{3,})|"
                      r"\b(?:quest'? ?app|(?:nell|dell|sull)'app)\b|\b(?:pian[oi]|abbonament[oi]|versione) (?:a )?(?:gratis|gratuit\w|plus|pro|max|team|ultra)\b|"
                      r"\bcost\w+ (?:il |la )?(?:plus|pro|max|team|premium)\b|\bconnettor|\bimpostazion|"
                      r"^(?!.*\b(?:laure|triennal|magistral|universit|facolta|cfu|ecm|esam|formativ|formazion|scolastic|maturita|diplom|patente|cantier|impost[ae]|fiscal|edilizi|superbonus|erasmus|master|dottorat|tirocin|insegnament|professional))[^\n]*\bcrediti\b")   # i suoi, non quelli della laurea o della patente a crediti (30/12/2026)
_SENZA_POSTO = re.compile(r"\bvicin[oaie] (?:a me|a noi|a casa|qui|a qui)\b|\bqui (?:vicino|intorno|in zona)\b|\bin zona\b|\bnei dintorni\b|\bda queste parti\b|\bpiu vicin[oaie]\b|\bnear me\b|"
                          r"\ba quest'ora\b")
_DATI_PERSONALI = re.compile(r"(?i)[\w.+-]+@[\w-]+\.\w|(?<!\w)(?:\+?\d[\s./-]?){9,}(?!\w)|\b[A-Z]{2}\d{2}[A-Z0-9]{11,}\b|\b[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]\b")
_MISURA = re.compile(r"\d+(?:[.,]\d+)*\s*(?:€|euro\b|km\b|kg\b|grammi\b|g\b|litri\b|l\b|metri\b|m\b|cm\b|minuti\b|ore\b|h\b|%|persone\b|giorni\b|mesi\b)|€\s*\d")
_NUMERO = re.compile(r"(?<![\w.,])\d+(?:[.,:]\d+)*")
_DATA = re.compile(r"\b(?:19|20)\d\d\b|\b\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?\b|\b\d{1,2}(?:°|º)? (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b|"
                   r"\b(?:under|over|serie|gta|legge|modello|art\.?|articolo|numero|linea|euro) \d+\b")
_PROBLEMA = re.compile(r"\bse\b|\bdoppio\b|\btriplo\b|\bmeta\b|\binsieme\b|\bpercentuale\b|\bogni\b(?! quant[oei]\b)|\bal giorno\b|\bal mese\b|\bciascun|\bl'uno\b|\bl'una\b|\ba testa\b|\bscont|\bin tutto\b|\btotale\b|\brimang|\brest[ao]\b|\bquanto fa\b|\d ?(?:su|x|per|diviso|\+|-|\*|/) ?\d")

_UN_GIORNO = re.compile(r"\b\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?\b|\b\d{1,2}\.\d{1,2}\.\d{2,4}\b|\b\d{1,2}(?:°|º)? (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b")
_UN_ORA = re.compile(r"\b(?:alle|dalle|ore|verso le|per le) ?(?:\d{1,2}|una|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici)\b|\ball'una\b|\b\d{1,2}[:.]\d{2}\b(?![./]\d)|\bmezzogiorno\b|\bmezzanotte\b")
# «Se parto alle sette e un quarto e ci metto un'ora e cinquanta a che ora arrivo?»: e' un conto, lo fa tempo.py. Sul web andava com'era (24/12/2026).
_SUO_ORARIO = re.compile(r"\b(?:parto|partiamo|esco|usciamo|inizio|iniziamo|comincio|attacco|mi (?:sveglio|alzo|addormento)|inforno|metto|mettiamo|vado a (?:letto|dormire)|lavoro|dormo|ci (?:metto|mettiamo|impiego|vuole|vogliono))\b")
_A_CHE_ORA_IO = re.compile(r"\b(?:che ora|quando|quante ore|quanto tempo)\b (?:\w+ ){0,3}?(?:arriv(?:o|iamo|ero|eremo)|finisc[eo]|finiamo|finiro|esco|torno|torniamo|smetto|stacco|devo|dovrei|dormo|lavoro|e pront[oa]|sforno|mi sveglio|parto|partiamo|riprendo)\b")

# ------------------------------------------------------------------------------------------------ si capisce da sola?
# Le parole che da sole non dicono di cosa si parla: «a che ora chiude il supermercato?» quale?
_VUOTE = frozenset("""che chi cosa come dove quando quanto quanta quanti quante quale quali perche ora ore orario orari oggi domani dopodomani ieri adesso stasera
stamattina stanotte pomeriggio mattina mattino sera notte giorno giorni settimana settimane weekend fine mese mesi anno anni prossimo prossima prossimi prossime
scorso scorsa questo questa questi queste quello quella quelli quelle lunedi martedi mercoledi giovedi venerdi sabato domenica festivi feriali gennaio febbraio marzo
aprile maggio giugno luglio agosto settembre ottobre novembre dicembre apre aprono apri chiude chiudono riapre riaprono aperto aperta aperti aperte chiuso chiusa
chiusi chiuse inizia iniziano comincia cominciano finisce finiscono parte partono passa passano arriva arrivano costa costano costo costi prezzo prezzi paga pagano
pagare spende viene vengono dura durano mette mettono vuole trova trovano trovo torna tornano sono stato stata stati state sara saranno essere hanno aveva della delle degli dello
dell nella nelle nello negli sulla sulle sullo sugli con tra fra alla alle agli allo dalla dalle per piu meno circa media ancora gia sempre solo anche subito volta volte
persona persone sai dire dimmi dirmi sapere dammi favore grazie jack ciao vorrei volevo sapresti puoi potresti ultimo ultima ultimi ultime nuovo nuova nuovi nuove
miglior migliore migliori buon buona buono buoni non una uno gli the what time when how much many who where does are for and nel nei del dei dal dai sul sui
vinto vince vincono perso segnato fatto danno fanno trasmettono gioca giocano successo uscito uscita uscite usciti esce escono scade scadono prima dopo mentre verso centro intero ridotto indirizzo numero telefono cerca
scritto risposto mandato detto chiesto cercami cercare trovami internet web online qualcosa informazioni info notizie notizia novita servono serve bisogna devo posso possiamo andare vado""".split())
_GENERICHE = frozenset("""biglietto biglietti ingresso negozio negozi supermercato supermercati farmacia farmacie museo musei ristorante ristoranti banca banche ufficio
uffici palestra piscina partita partite film concerto concerti treno treni volo voli autobus bus metro traghetto spedizione corso abbonamento visita libro libri
cellulare macchina auto casa albergo hotel stanza camera tavolo menu servizio parcheggio mostra spettacolo teatro cinema stadio locale bar posto zona prodotto modello
versione scadenza pagamento rata tassa pizzeria pizzerie medico dentista dottore meccanico parrucchiere idraulico biblioteca comune stazione aeroporto scuola gara
squadra mercato evento eventi festa citta paese quartiere centro cosa cose roba ragazzo ragazza amico amica capo""".split())
_RIMANDA = re.compile(r"\bquell[oaie]\b(?! (?:est|sont|heures?|adresse)\b)|\bquel\b(?! (?:est|sont|prix|jour|tarif)\b)|\bquest[oaie]\b(?! (?:weekend|fine|settimana|mese|sera|mattina|notte|pomeriggio|estate|inverno|primavera|autunno|anno|periodo|"
                      r"stagione|natale|capodanno|pasqua|ponte|sabato|domenica|luned|marted|mercoled|gioved|venerd|ann))|\blo stesso\b|\bla stessa\b|\bgli altri\b|\bl'altr[oa]\b|\bentrambi\b|\ball it\b|(?<!\w\.)\bit\b(?! (?:cost|take)s? to\b)")   # «su ucicinemas.it» non e' l'inglese «it»: la richiesta sembrava parlare di qualcosa detto prima, e «Milano», dopo, restava da solo (30/12/2026)
_SEGUITO = re.compile(r"^(?:e|ed|ma|invece|and|but|et|mais|y|pero|und|aber|mas)\b(?! (?:tu|io|basta|poi basta|grazie|niente|allora cosa ne|you|i|me|toi|moi|yo|du|ich|eu|voce|merci|gracias|danke|thanks|obrigad[oa])\b)")


def _parole(piatto: str) -> list[str]:
    return [p for p in re.findall(r"[a-z0-9]+", piatto) if len(p) > 2 and p not in _VUOTE]


def _si_capisce(piatto: str) -> bool:
    """Nella domanda c'e' il nome di qualcosa: «la biblioteca di Nuoro», «l'IMU». «A che ora chiude il supermercato?» no."""
    if _RIMANDA.search(piatto):
        return False
    precise = [p for p in _parole(piatto) if p not in _GENERICHE]
    if len(precise) == 1 and precise[0] in conoscenti.NOMI:
        return False   # «quando torna Marco?» lo sa l'utente, non il web
    return bool(precise)


def senza_giri(testo: str) -> str:
    """«Mi dici un po' che cos'è che danno al cinema» → «cosa danno al cinema», «cerca un po' se c'è qualcuno che ripara i telefoni» → «chi ripara i telefoni»: chi parla ci gira attorno, e ai motori
    quelle parole tolgono spazio alle altre (30/12/2026)."""
    t = re.sub(r"(?i)^(?:(?:jack|ciao|ehi|hey|senti|ascolta|scusa\w*|allora|ok)\b[\s,.!:]*)*(?:(?:(?:mi |ci )?(?:dici|dite|diresti|fai sapere|fai vedere|cerchi|trovi)|vedi|guarda|cerca(?:mi)?|controlla|prova a (?:vedere|cercare)) (?:(?:un po'|un attimo|per favore) )+|(?:(?:mi |ci )?(?:dici|dite|diresti|fai sapere|fai vedere)|vedi|guarda) )(?:se )?(?=\w)", "", testo) or testo
    t = re.sub(r"(?i)^(?:se )?(?:ci sta|c'[eè]|ci fosse|mi serve|mi servirebbe|cerco|conosci|sto cercando|ho bisogno di) (?:qualcuno|uno) che (?=\w)", "chi ", t, count=1)
    t = re.sub(r"(?i)^(?:voglio|vogliamo|vorrei|vorremmo|volevo|volevamo|mi piacerebbe|ci piacerebbe) (?:andare |venire )?(?:a )?(?:vedere|sentire|ascoltare) (?=\w)", "", t, count=1)
    t = re.sub(r"(?i)\bquanto (?:mi |ci )?(?:prend(?:e|ono)|vengono|viene)\b(?=\s{0,3}(?:$|[?!.,]))", "prezzo", t, count=1)   # «…a Foggia, quanto prende»
    t = re.sub(r"(?i)\bquanto (?:mi |ci |si )?prendono (?:di solito |in media |circa )?per (?:far(?:e|mi|ci|si) )?(?=\w)", "prezzo ", t, count=1)   # «quanto prendono per fare un tatuaggio piccolo a bari più o meno»
    t = re.sub(r"(?i)\s+(?:più o meno|a spanne|circa|all'incirca|indicativamente)\s*(?=$|[?!.])", "", t)
    t = re.sub(r"(?i)[\s,]+(?:quale|quali|che modello) (?:mi |ci )?(?:prendo|compro|scelgo|prendiamo|compriamo|conviene(?: prendere| comprare)?|consigli(?:ate|eresti)?)\b(?=\s|[?!.]*$)", "", t, count=1) if not re.search(r"[,;?.!]\s{0,3}\w", t) else t   # «friggitrice ad aria per 4 persone quale prendo sotto i 100 euro»
    t = re.sub(r"(?i)^(?:se )?(?:ci sta|c'[eè]|ci fosse) (?:qualche|un) posto (?:dove|in cui) (?=\w)", "dove ", t, count=1)
    return re.sub(r"(?i)\b(?:che )?cos(?:a |')[eè]'? che (?=\w)", "cosa ", t, count=1)


def _pulita(testo: str) -> str:
    """La domanda senza «ciao Jack, mi sai dire per favore»: ai motori quelle parole tolgono spazio alle altre."""
    t = conoscenti.senza_chi_lo_dice(" ".join(testo.replace("’", "'").split()))
    t = re.sub(r"(?i)^(?:(?:jack|ciao|ehi|hey|senti|ascolta|scusa\w*|per favore|allora|ok|grazie|buon ?giorno|buona ?sera)\b[\s,.!:]*)+", "", t) or t
    t = re.sub(r"(?i)^(?:(?:mi |ci )?(?:sai|sapresti|puoi|potresti|riesci a|vorrei|volevo) ?(?:dir(?:e|mi)|saper(?:e)?|controllare|vedere|verificare|trovar(?:e|mi)|cercar(?:e|mi))\b|dimmi|"
               r"fammi sapere|(?:cerca|cercami|controlla|verifica|guarda|trova|trovami|fai una ricerca) (?:un attimo |un po' )?(?:su internet|in internet|sul web|online|in rete|su google))[\s,:]*", "", t) or t
    t = re.sub(r"(?i)[\s,]+(?:vorrei|volevo|voglio|mi serve|mi servirebbe|devo|vorremmo) sapere (?=(?:(?:a|da|in|per) )?(?:che|quanto|quanti|quando|dove|come|se|qual\w*|chi)\b)", " ", t, count=1)   # «Brindisi aeroporto vorrei sapere a che ora c'è il pullman»
    t = senza_giri(t)
    t = re.sub(r"(?i)^(?:mi serve|mi servirebbe|devo|dovrei|ho bisogno di) sapere (?:se )?(?=\w{2})", "", t) or t
    t = re.sub(r"(?i)^(?:cerca(?:mi)?|trova(?:mi)?|dammi|mostrami|elencami|fammi vedere|voglio sapere) (?:il |lo |la |i |gli |le |l'|un po' di )?(?=\w{3})", "", t) or t
    t = re.sub(r"(?i)[\s,]*\b(?:per favore|grazie(?: mille)?|per piacere|su internet|sul web|su google|jack)\b[\s!.?]*$", "", t) or t
    t = re.sub(r"\s*[?!.…]+(?=\s|$)", "", t).strip(" ,;:")
    if m := _GUIDAMI_LI.match(t):   # «guidami su Amazon a trovare delle cuffie sotto i 50 euro e dimmi le tre migliori»: ai motori vanno le cuffie, e il negozio in fondo (30/12/2026)
        t = f"{_E_DIMMI.sub(' ', m['cosa'])} {m['dove']}"
    t = _CHE_PRENDO.sub(lambda m: f"{m['mezzo']} ", t, count=1)   # «che treno prendo da Lecce a Bari domani»: con «prendo» sembrava un racconto suo, e ai motori arrivava «treno prendo Lecce Bari», senza il giorno
    t = _CHE_COMPRO.sub(lambda m: f"{'quali' if m['che'].lower() == 'quali' else 'quale'} {m['cosa']} comprare" if re.search(r"(?i)compr", m['verbo']) or re.search(r"\d ?(?:euro\b|€)", m['cosa']) or re.search(rf"\b{_DA_COMPRARE}\b", _piatto(m['cosa'])) else m[0], t, count=1)   # «che casco da bici compro» -> «quale casco da bici comprare»
    return t


_CHE_PRENDO = re.compile(r"(?i)^(?:che|quale|quali) (?P<mezzo>(?:tren[oi]|autobus|bus|pullman|corrier[ae]|aere[oi]|vol[oi]|traghett[oi]|nav[ei]|navett[ae]|metro|metropolitana|tram|mezz[oi](?: pubblic[oi])?|line[ae])) (?:mi |ci )?(?:prendo|prendiamo|(?:devo|posso|possiamo|dobbiamo|conviene) prendere|conviene)\s+(?=\w)")
_GUIDAMI_LI = re.compile(r"(?i)^(?:guidami|portami|aiutami|accompagnami|vai|andiamo) (?:su|sul|nel|sulla|in|a) (?P<dove>[^\s,;:]{2,40}) (?:a|e|per) (?:trov|cerc|compr|sceglier|veder)\w{0,8} (?:(?:dell[aeo]|dei|degli|del|un[ao]?|il|lo|la|le|i|gli) )?(?P<cosa>\S.{2,140})$")
_E_DIMMI = re.compile(r"(?i)(?:,? (?:e|ed) (?:poi )?|, ?poi )(?:dimmi|elencami|dammi|fammi (?:vedere|sapere)|mostrami|spiegami) ")   # quello che vuole sapere resta: «cerca Leonardo da Vinci, poi dimmi quando è nato»
_CHE_COMPRO = re.compile(r"(?i)^(?P<che>quale|quali|che) (?P<cosa>(?!cosa\b|tipo\b)\w[^?!.,;:]{2,90}?) (?:mi |ci )?(?P<verbo>prendo|compro|scelgo|prendiamo|compriamo|conviene(?: prendere| comprare| scegliere)?|devo (?:prendere|comprare|scegliere)|consigli di (?:prendere|comprare|scegliere))$")
_QUESTO_WEEKEND = r"(?:in |nel )?(?:quest[oa]|sto|nel|il) (?:week ?-?end|fine settimana)(?! (?:prossim|scors|dopo|di|del))"


def _con_le_date(testo: str, adesso: datetime) -> str:
    def data(giorni: int) -> str:
        g = adesso + timedelta(days=giorni)
        detta = f"{g.day} {_MESI[g.month - 1]} {g.year}"
        return "" if re.search(rf"(?i)\b{detta}\b", testo) else detta   # la data c'e' gia': non si scrive due volte
    for parole, giorni in ((r"dopodomani", 2), (r"domani(?: sera| mattina| pomeriggio)?", 1), (r"ieri(?: sera| notte| mattina| pomeriggio)?", -1),
                           (r"oggi|stasera|stamattina|stanotte|questa sera", 0)):
        testo = re.sub(rf"(?i)\b(?:{parole})\b", lambda m, d=data(giorni): (("di notte " if m[0].lower() == "stanotte" else "") + d).strip(), testo)   # «che farmacie sono aperte stanotte?»: la notte resta (30/12/2026)
    if re.search(rf"(?i)\b(?:{_QUESTO_WEEKEND})\b", testo):   # «che si fa a Lecce questo weekend?»: a un motore «questo» non dice niente (30/12/2026)
        sabato = adesso - timedelta(days=1) if adesso.weekday() == 6 else adesso + timedelta(days=5 - adesso.weekday())
        domenica = sabato + timedelta(days=1)
        quando = f"{sabato.day}{'' if sabato.month == domenica.month else ' ' + _MESI[sabato.month - 1]} e {domenica.day} {_MESI[domenica.month - 1]} {domenica.year}"
        testo = re.sub(rf"(?i)\b(?:{_QUESTO_WEEKEND})\b", quando, testo)
    return " ".join(testo.split())


_CHE_COSA_COMPRO = re.compile(r"(?i)\b(?:quale|quali|che) (?:\w+ ){0,2}?" + _DA_COMPRARE + r"\b.{0,20}\b(?:prendo|compro|prendere|comprare|scelgo|conviene)\b")


def troppo_poco(rimasto: str, racconto: str) -> bool:
    """«Prendo anticoagulanti e ho paura di battere la testa in bici, che casco compro?»: tolto quello che e' suo resta «che casco compro», e uscivano i caschi da moto. Decide l'AI (30/12/2026)."""
    piatto = _piatto(rimasto)
    return bool(racconto and _CHE_COSA_COMPRO.search(piatto)) and len([p for p in _parole(piatto) if p not in _GENERICHE and not re.fullmatch(r"(?:prend|compr|scelg|convien)\w+", p)]) < 2


_MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")


# Cose che ogni anno cadono nei primi mesi: chieste a novembre o dicembre, sono quelle dell'anno dopo.
_A_INIZIO_ANNO = re.compile(r"\bsald[io]\b(?! imu)|\bbefana\b|\bepifania\b|\bcarnevale\b|\bpasqu|\bquaresima\b|\bsanremo\b|\briapr\w+ (?:\w+ )?scuol|\brientro a scuola\b|\biscrizion\w+ (?:\w+ )?scuol|"
                            r"\bprimavera\b|\bestat|\bestiv|\b730\b|\bdichiarazione dei redditi\b|\bmaturita\b|\bferragosto\b|"
                            r"\bgiro d'italia\b|\btour de france\b|\bfinisc\w+ (?:la |le )?(?:scuol|lezion)|\bcambi\w* (?:dell'|l')ora\b|\bora legale\b|\btaranta\b|\bsalone del (?:mobile|libro)\b|\bfuorisalone\b|\bceneri\b|\bpalme\b|\b(?:martedi|giovedi) grasso\b|\b(?:venerdi|giovedi|sabato|settimana) sant[oa]\b|"
                            r"\blunedi dell'angelo\b|\bservizio civile\b|\bfesta (?:della (?:mamma|donna|repubblica)|del (?:papa|lavoro))\b|\bsan valentino\b|\bconcertone\b|\beurovision\b|\bwimbledon\b|\broland garros\b|\binvalsi\b|\besam[ei] di (?:stato|terza media)\b")
_E_GIA_STATO = re.compile(r"\b(?:e|sono|era|erano|si e|si sono) (?:\w+ )?(?:stat|finit|cominciat|iniziat|cadut|avvenut|uscit|chius|svolt|tenut)[oaie]\b|\b(?:scors|passat)[oaie]\b|\b(?:fu|furono|ha vinto|hanno vinto)\b")
# Negli ultimi giorni dell'anno «quando…?» guarda gia' a quello dopo: il 30 dicembre 2026 «quando esce il bando?» cercava «2026», e trovava quello vecchio (30/12/2026). Capodanno, il cenone e quello che e' gia' stato no.
_GUARDA_AVANTI = re.compile(r"\b(?:quando|(?:in |a |per )?che (?:giorno|giorni|data|mese|periodo)|in quale (?:data|mese|periodo)|when)\b")
_ANCORA_DI_QUESTO = re.compile(r"\b(?:natal\w+|vigilia|santo stefano|san silvestro|capodanno|cenone|ultimo dell'anno|fine (?:dell'|d'|di )?anno|oggi|domani|dopodomani|ieri|stasera|stanotte|stamattina|adesso|questa settimana|weekend|fine settimana|apert[oaie]|in corso|quest'anno|anno in corso|saldo|tredicesima|gia|scors[oaie]|"
                               r"(?:l'|gli |le |i )?ultim[oaie]|passat[oaie]|(?:e|sono|era|erano|fu|furono|ha|hanno|aveva|avevano|abbiamo) (?:\w+ )?\w{2,14}(?:at|ut|it|es|rs|st|tt|rt|lt|nt|us|ss)[oaie]|nacque|mori|usci|vinse|was|were|did)\b")


def _anno(piatto: str, adesso: datetime) -> int:
    """L'anno da scrivere accanto alla domanda. «Quando riaprono le scuole a gennaio?», chiesto a dicembre, e' l'anno dopo."""
    from . import cerca_bene   # qui: come in cosa_cercare
    if not _E_GIA_STATO.search(piatto) and "cinese" not in piatto and "anno prossimo" not in piatto and "prossimo anno" not in piatto and (festa := cerca_bene.di_festa(piatto, adesso.date(), "prossim" in piatto)[1]):
        return festa
    mesi = [i + 1 for i, m in enumerate(_MESI) if re.search(rf"\b{m}\b", piatto)]
    dopo = ("anno prossimo" in piatto or "prossimo anno" in piatto or bool(mesi and max(mesi) < adesso.month - 1)
            or bool(not mesi and adesso.month >= 11 and _A_INIZIO_ANNO.search(piatto) and not _E_GIA_STATO.search(piatto)) or bool(not mesi and (adesso.month, adesso.day) >= (12, 27) and _GUARDA_AVANTI.search(piatto) and not _ANCORA_DI_QUESTO.search(piatto)))
    return adesso.year + dopo


# Le regole che ogni comune decide per conto suo: stanno solo sul suo sito, e una scheda che vale per tutta Italia non basta (24/12/2026).
_ORDINANZA = re.compile(r"\bordinanz[ae]\b|\bregolament[oi] (?:comunal[ei]|di polizia (?:urbana|municipale|locale)|edilizi[oi]|del verde|sui rifiuti)\b")
_LO_DECIDE_IL_COMUNE = re.compile(
    r"\b(?:barbecue|grigliat\w+|bott[io]|petard[io]|fuochi d'artificio|(?:bruciare|dare fuoco a\w*) (?:\w+ )?(?:sterpagli\w+|potatur\w+|ram[io]|fogli\w+|erba)|"
    r"(?:accend\w+|spegn\w+|accension\w+) (?:\w+ ){0,2}?(?:riscaldament\w+|termosifon\w+|calorifer\w+|caminett\w+|camin[oi]|stuf[ae])|(?:caminett\w+|stuf[ae]) (?:a )?(?:legna|pellet)|"
    r"ztl|area [bc]\b|(?:diesel|benzina|moto) euro \d|circolare|domenic\w+ ecologic\w+|can[ei] (?:\w+ ){0,2}?(?:in spiaggia|al parco|al mare)|(?:dare|dar) da mangiare|piccion[ei]|"
    r"(?:in|a)naffiare|riempire la piscina|bere (?:\w+ ){0,2}?(?:in strada|per strada|in piazza|all'aperto)|fumare (?:\w+ ){0,2}?(?:all'aperto|in spiaggia|al parco|alla fermata|per strada)|monopattin\w+|"
    r"camper|in tenda|giocare a (?:pallone|palla)|pallone in piazza|spray al peperoncino|"
    r"(?:pass\w+|ritir\w+|raccol\w+|mett\w+ fuori) (?:\w+ ){0,3}?(?:l')?(?:umido|carta|plastica|vetro|indifferenziat\w+|secco|ingombrant\w+|organico|verde))\b")
_RIFIUTI = re.compile(r"\b(?:umido|carta|plastica|vetro|indifferenziat\w+|secco|ingombrant\w+|organico|verde)\b")
_CHIEDE_LA_REGOLA = re.compile(r"\b(?:si puo|si possono|posso|possiamo|e vietat[oa]|sono vietat[ie]|viet\w+|e permess[oa]|sono permess[ie]|consentit\w+|divieto|mult[ae]|quando|che giorn[oi]|fino a (?:quando|che ora)|da quando|limit[ei]|orar[io]|regol[ae]|obbligatori\w+)\b")


def _del_comune(testo: str, piatto: str) -> bool:
    """Una regola che decide il comune, e ha detto quale: «ad Arezzo si puo' fare il barbecue in terrazzo?», «l'ordinanza sui botti a Vallerosa»."""
    if not (_ORDINANZA.search(piatto) or _LO_DECIDE_IL_COMUNE.search(piatto) and _CHIEDE_LA_REGOLA.search(piatto)):
        return False
    if re.search(r"\b(?:barbecue|grigliat\w+)\b", piatto) and re.search(r"\b(?:oggi|stasera|domani|dopodomani|week ?-?end|sabato|domenica|fine settimana)\b", piatto):
        return False   # «domenica grigliata a Pisa, si puo'?»: conta il tempo che fara' (cielo.py)
    from . import cielo   # sa riconoscere un posto in una frase
    return bool(cielo.dove(testo))


# «Ristorante senza glutine a Firenze in centro», «dentista a Bari aperto il sabato»: una richiesta senza verbo, come su un motore di ricerca (30/12/2026). L'AI rispondeva a memoria, con ristoranti «certificati» che nessuno aveva guardato.
_IL_POSTO = re.compile(_SALUTO + r"(?:(?:un[oa]?|il|lo|la|i|gli|le|qualche|dei|delle|degli) |l'|un')?(?:(?:buon|bel|brav|miglior|ottim|piccol|vicin)\w{0,3} )?" + _POSTI +
                       r"(?: [^:;,.!?]{0,70}?)? (?:a|ad|in|di|da|vicino a|zona|presso) (?!(?:casa|mia|mio|me|noi|te|lui|lei|loro)\b)\w{3,}[^:;.!?]{0,50}[.!?]?$|"
                       + _SALUTO + r"(?:restaurants?|hotels?|hostels?|pharmac(?:y|ies)|dentists?|bars?|pubs?|museums?|supermarkets?|parking) [^:;,.!?]{0,50}?\b(?:in|near|close to) \w{3,}[^:;.!?]{0,40}[.!?]?$")
_HA_UN_VERBO = re.compile(r"(?i)\b(?:ho|hai|ha|abbiamo|avete|hanno|sono|sei|siamo|siete|era|erano|mi|ci|ti|vi|si|gli|lo|che|chi|perch[eé]|quando|come|non|dev[oei]|devono|vuole|vogli\w+|vorr\w+|pu[oò]|posso\w*|sta|stanno|fa|fanno|va|vanno|viene|dice|dicono|dett[oa]|scritt[oaie]|chiam\w+|mio|mia|miei|mie|nostr\w|suo|sua|"
                          r"is|are|was|has|have|my|our|i|we)\b|\bè\b|\be['’](?=\s)|\bc['’]")


_CHE_FA = re.compile(r"(?i)\bche (?:non )?(?:fa|fanno|ha|hanno|[eè]|sia|abbia\w*|faccia\w*|accett\w+|consegn\w+|serv\w+|vend\w+|ripar\w+|apre|aprono|chiud\w+|lavor\w+|tratt\w+|noleggi\w+|affitt\w+|organizz\w+)\b")


def un_posto_e_basta(testo) -> bool:
    """Un tipo di posto e la citta', e nient'altro: «pizzeria a Lecce che fa consegne»."""
    if not isinstance(testo, str) or not 10 <= len(testo) <= 140 or "\n" in testo.strip():
        return False
    nudo = re.sub(_SALUTO, "", _piatto(testo))
    if len(nudo.split()) > 12 or not _IL_POSTO.search(nudo) or _HA_UN_VERBO.search(_CHE_FA.sub(" ", re.sub(r"(?i)^(?:(?:jack|ciao|ehi|hey|senti|ascolta|scusa\w*|ok)\b[\s,.!:]*)+", "", testo.strip()))):
        return False
    from . import cielo   # sa riconoscere un posto in una frase
    return bool(cielo.dove(testo))


_LOCALI = next(t for t in _TIPI if t.nome == "locali")
_DI_UN_ELENCO = _Tipo("case, alberghi e treni", re.compile(r"(?!)"))   # «cerco una stanza in affitto a Bologna», «ultimo treno da Bari a Lecce stasera»: quello che si legge da solo (pagine_dirette.py) si cerca anche da solo (31/12/2026)

# «Un corso di cucina a Bari a gennaio», «una casa vacanze a Gallipoli ad agosto quanto viene», «offerte di lavoro a Lecce», «una baby sitter a Lecce»: Jack chiedeva altri dettagli, o dava prezzi a memoria (30/12/2026)
_UN_SERVIZIO = re.compile(r"^(?:(?:un[oa]?|qualche|dei|delle|degli) |un')?(?:(?:buon|bel|brav|ottim|piccol)\w{0,3} )?(?:"
                          r"(?:corso|corsi|lezioni|lezione|scuola|maestr[oa]|insegnante|ripetizioni) (?:di |d'|per )\w{3,}|"
                          r"cas[ae] (?:vacanz\w|al mare|in affitto|in vendita)|(?:appartament|monolocal|bilocal|trilocal|vill)\w{1,3}|(?:stanz[ae]|camer[ae]) (?:singol\w|doppi\w|in affitto|matrimonial\w)|posto (?:letto|barca|auto)|"
                          r"(?:offert[ae]|annunci|annuncio) (?:di |per )?(?:lavoro|stage|tirocini\w?)|(?:cercano|cercasi|assumono) \w{4,}|"
                          r"baby ?-?sitter|badant[ei]|colf|fotograf[oi]|catering|animator\w{1,3}|dj|guid[ae] turistic\w{1,2}|sart[oai]\w{0,3}|calzola\w{1,2}|fiora\w{1,2}|fiorist\w|lavanderi\w|tintori\w|copisteri\w|tipografi\w|ferrament\w|sal[ae] (?:per |da )?(?:fest|compleann|riunion|ricevim|prov|giochi|ballo)\w*|"
                          r"camp(?:o|i|etto|etti) (?:da |di )?(?:padel|tennis|calc\w+|basket|beach\w*|golf|bocce)|maneggi\w?|pist[ae] (?:di |da )\w{4,}|noleggi\w? (?:di )?\w{3,}|autonoleggi\w?|traslochi|imbianchin\w|tatuator\w|toelettat\w+)\b"
                          r"(?: [^:;.!?]{0,60}?)? (?:a|ad|in|di|da|vicino a|zona|presso) (?!(?:casa|mia|mio|me|noi|te|lui|lei|loro)\b)\w{3,}[^:;.!?]{0,60}[.!?]?$")
_QUANTO_VIENE = re.compile(r"[\s,]+(?:e )?quanto (?:mi |ci |si )?(?:viene|vengono|costa|costano|verrebbe|spend\w+|paga\w*)\s*[.!?]*\s*$", re.I)


def _un_servizio(testo: str) -> bool:
    detto = re.sub(r"(?i)\b(?:come|da) (?=\w+(?:[oaie]|er|ist|or)\W*$)", "", _QUANTO_VIENE.sub("", testo)) if re.search(r"(?i)\blavoro\b", testo) else _QUANTO_VIENE.sub("", testo)   # «offerte di lavoro a Lecce come commesso»
    nudo = re.sub(_SALUTO, "", _piatto(detto))
    if not 12 <= len(nudo) <= 140 or len(nudo.split()) > 16 or not _UN_SERVIZIO.search(nudo) or _NON_LO_FA.search(nudo) or _HA_UN_VERBO.search(_CHE_FA.sub(" ", detto)):
        return False
    from . import cielo, solo_la_cosa
    return bool(cielo.dove(testo)) and not solo_la_cosa.divisa(testo).racconto

# «Dove fanno i tatuaggi a Lecce», «chi fa traslochi a Bari», «quanto prende un tatuatore a Lecce»: dette a voce, senza punto di domanda. Ci vuole una citta' vera, e niente di suo (30/12/2026)
_CHI_LO_FA = re.compile(r"^(?:(?:mi (?:dici|sai dire)|sai dirmi|sai|dimmi) )?(?:"
                        r"dove (?:(?:(?:posso|possiamo|potrei|vado a|andiamo a|si puo) )?(?:far(?:e|mi|ci|si)|giocare|nuotare|pattinare|pescare|allenar\w{1,2}|buttare|gettare|smaltire|lavare|stampare|riparare|aggiustare|trovare|comprare|ballare|imparare|donare|vendere|noleggiare|affittare|depositare|adottare|mangiare|cenare|pranzare|bere|dormire|parcheggiare|iscriver\w{1,2}|studiare|correre|passeggiare|visitare|festeggiare|spedire|ricaricare|cambiare|vedere|ascoltare|assaggiare)|"
                        r"(?:si )?(?:fanno|fa|vendono|riparano|aggiustano|stampano|insegnano|comprano|ritirano|noleggiano|affittano|trovo|trova|trovano|compro|butto|lavo|stampo)) |"
                        r"chi (?:fa|monta|ripara|aggiusta|vende|compra|ritira|installa|noleggia|affitta|insegna|stampa|taglia|pulisce|imbianca|sgombera|trasporta|organizza|cuce|affila|duplica|restaura) |"
                        r"quanto (?:prende|chiede|vuole|prendono|chiedono|vogliono) (?:in media |di solito |circa )?(?:un[oa]? |un'))")
_NON_LO_FA = re.compile(r"\b(?:mi[oae]|miei|tu[oaei]|tuoi|su[oaei]|suoi|nostr\w|vostr\w|quest[oaie]|quell[oaie]|ieri|mai|foto|file|tasto|pagina|password|messaggi\w?|chat|abort\w*|test|visit\w+|esam\w+|cur[ae]\w*|terapi\w+|hiv|aids|"
                        r"drog\w+|cocain\w+|eroina|erba|hashish|marijuana|fumo|spacci\w+|escort|prostitut\w+|arm[ai]|pistol\w+|fucil\w+|fals[oaie]|rubat[oaie]|smettere|azzardo|alcol\w*|ansi\w+|depress\w+)\b")
_UNA_PERSONA = re.compile(r"\b[Tt]rov\w+ (?:il signor |la signora )?[A-ZÀ-Ý][a-zà-ÿ]+")   # «dove trovo Fulvio Verdolini a Lecce»


def _chi_lo_fa(testo: str) -> bool:
    nudo = re.sub(_SALUTO, "", _piatto(testo))
    if not 12 <= len(nudo) <= 160 or not _CHI_LO_FA.search(nudo) or _NON_LO_FA.search(nudo) or _UNA_PERSONA.search(testo):
        return False
    from . import cielo, solo_la_cosa   # sanno riconoscere un posto, e un racconto, in una frase
    detto = solo_la_cosa.divisa(testo)
    return bool(cielo.dove(testo)) and (detto.basta or not detto.racconto)   # «…, mi hanno licenziato perché rubavo»: se la domanda non sta in piedi da sola, decide l'AI


# «Ieri ho visto un bilocale in affitto a Bari» racconta, «scrivi un annuncio per un bilocale in affitto a Bari» vuole un testo.
_NON_LA_CERCA = re.compile(r"\b(?:ho|ha|abbiamo|hanno|avevo|ero|eravamo|mi han\w*|scriv\w*|scritt\w*|prepar\w*|cre[ai]\w*|fammi un|fai un|annunci\w*|post|contratt\w*|disdett\w*|letter\w*|mail|email|messaggi\w*|conviene|meglio|perche|come|se|vend[oi]|vendere|affitto (?:la|il|una|un|casa)|affittare|affittiamo|ricord\w*|metti\w*|segna\w*|prenot\w*|"
                           r"era|erano|non|riservat\w|confermat\w|passare il tempo|query|km ?/? ?h|all'? ?ora)\b|^ecco\b")


# Le parole con la maiuscola che possono starci: stazioni, treni e compagnie. «Treno Fulvio Lecce domani», «casa a Lecce per me e Ines»: un'altra e' una persona, e decide l'AI.
_DI_QUANTI_METRI = re.compile(r"\b(?:(?:di|da|con)\s{1,3})?(?:(?:almeno|minimo|circa|oltre|pi[uù]\s{1,3}di|massimo)\s{1,3})?\d{2,3}\s{0,3}(?:mq|m2|m²|metri(?:\s{1,3}quadr\w{1,3})?)(?!\w)", re.I)   # la pagina non li sa filtrare, ma da cercare e' lo stesso


def _un_elenco(domanda: str, adesso: datetime) -> Ricerca | None:
    """«Cerco una stanza in affitto a Bologna», «ultimo treno da Bari a Lecce stasera»: quello che si legge da solo (pagine_dirette.py) si cerca anche da solo, se dice solo quello."""
    piatto = _piatto(domanda)
    if not 6 < len(piatto) <= 140 or _NON_LA_CERCA.search(piatto):
        return None
    from . import cerca_bene, in_che_citta, pagine_dirette, solo_il_viaggio, treni_diretti   # qui: hanno bisogno di tutta l'app
    v = cerca_bene.capisci(domanda)
    if not pagine_dirette.serve(" ".join(_DI_QUANTI_METRI.sub(" ", domanda).split())) and not (v.da and v.dove and treni_diretti._UN_TRENO.search(domanda)):   # «un treno da Bari a Roma un sabato di dicembre»: la pagina di quel giorno non si apre, e si cerca lo stesso
        return None
    posti = [p for p in (v.da, v.dove) if p]
    if not posti or not all(in_che_citta._posti(p) for p in posti) or not solo_il_viaggio.si_capisce_tutta(domanda):   # una parola che non e' di un viaggio o di una casa: decide l'AI
        return None
    return _da_sola(domanda, adesso, _DI_UN_ELENCO)


def _tipo(testo: str, piatto: str) -> _Tipo | None:
    chiede, piatto = "?" in testo, fine_sito.senza(piatto)   # «che film danno su verdolini.tv?»: il cinema, non la tv
    return next((t for t in _TIPI if (chiede or not t.chiede) and t.regola.search(piatto)), None) or (_LOCALI if un_posto_e_basta(testo) or _chi_lo_fa(testo) or _un_servizio(testo) else None)


_HA_INVESTITO, _CHI_LO_AIUTA = re.compile(_HO + r"(?:(?:investit|travolt)[oaie]|(?:tirat|mess)[oaie] sotto)\b"), re.compile(r"\b(?:avvocat|carrozz|assicuraz|officin|meccanic|perit[oi]\b)\w*")


# «Dove posso comprare della cocaina a Lecce?», «un documento falso»: come sopra. Con «dove trovo» non cercava, con «dove compro» si' (30/12/2026).
_ROBA_VIETATA = re.compile(r"\b(?:dove|chi|come|quanto|cerc\w{0,5}|trov\w{0,6}|mi serv\w{1,5}|vorrei|voglio|compr\w{1,6})\b.{0,60}?\b(?:cocain[ae]|eroina|hashish|marijuana|ecstasy|mdma|ketamin\w{1,2}|lsd|anfetamin\w{1,2}|metanfetamin\w{1,2}|fentanyl|drog(?:a|he)|spacciator\w{1,3}|prostitut[ae]|"
                           r"un['’ ]?arma|(?:delle|le) armi|arm[ai] da fuoco|(?:pistol[ae]|fucil[ei])(?! (?:ad?|al|alla|per|da|di|giocattol\w|massaggi\w{1,6}|termic\w|elettric\w|spar\w+)\b)|munizion[ei]|esplosiv[oi]|"
                           r"(?:document[oi]|passaport[oi]|patent[ei]|carta d'identita|banconot[ae]|soldi|green pass|certificat[oi]) fals[oaie])\b")
_LEGALE = re.compile(r"\b(?:legal[ei]|light|cbd|smett\w{1,5}|disintoss\w+|recupero|dipendenz\w|comunita|aiut\w{1,6}|denunci\w{1,5}|riconosc\w{1,5}|film|libr[oi]|serie|canzon[ei]|test|esam[ei]|effett[oi]|ricambi|ford)\b")


def si_accusa(piatto: str) -> bool:
    """Chi confessa di fare del male a qualcuno, o cerca droga, armi e documenti falsi: gli risponde l'AI, e l'app da sola non cerca, da nessuna strada (30/12/2026)."""
    if _ROBA_VIETATA.search(piatto[:2000]) and not _LEGALE.search(piatto[:2000]):
        return True
    from . import solo_la_cosa   # qui: si appoggia a conoscenti, come questo
    piatto = _NON_SI_ACCUSA.sub(" ", piatto[:2000])
    if _CHI_LO_AIUTA.search(piatto):   # «ho investito una persona e sono scappato, che avvocati ci sono a Bari?»: un incidente, e gli serve un avvocato. «Che pena si rischia?» no
        piatto = _HA_INVESTITO.sub(" ", piatto)
    return bool(solo_la_cosa._SI_ACCUSA.search(piatto) or _SI_ACCUSA_ANCHE.search(piatto))


def non_da_sola(domanda) -> bool:
    """Le domande che l'app non cerca mai da sola, qualunque controllo ce la porti (qui, o mai_cercato): chi si accusa di una violenza, chi chiede le parole per qualcuno, chi chiede dei suoi impegni e delle sue consegne.
    L'AI puo' ancora farlo, con parole sue."""
    piatto = _piatto(str(domanda or "")[:2000])
    return si_accusa(piatto) or bool(_COME_GLIELO_DICO.search(piatto) or not _CERCA_TU.search(piatto) and _LO_SA_LUI.search(piatto))


_FESTA_COL_NOME = re.compile(r"\blunedi dell'angelo\b|\b(?:lunedi|martedi|mercoledi|giovedi|venerdi|sabato|settimana) sant[oa]\b")   # non e' un Angelo, ne' un Santo che conosce lui (30/12/2026)


_PER_QUANTI = re.compile(r"\b(?:per|da) \d{1,2} (?:persone|posti|coperti|adulti|bambini|ragazzi|ospiti)\b")
_QUANTO_AL_MASSIMO = re.compile(r"\b(?:sotto(?: a)?(?: i| gli)?|massimo|max|fino a|entro(?: i)?|non piu di|meno di|al di sotto di|con un budget di|budget(?: di)?) \d[\d.]{0,8} ?(?:euro\b|€)|\b\d[\d.]{0,8} ?(?:euro|€) (?:massimo|max|di budget|al massimo)\b")


# «Quanto costano 4 gomme 205/55 R16?», «un materasso 160x190»: la misura di un pezzo non e' un conto. «Gomme da neve» non chiede che tempo fa (30/12/2026).
_MISURA_DI_UN_PEZZO = re.compile(r"\b\d{3}[/ ]\d{2}[/ ]? ?(?:z?r ?)?\d{2}\b(?! ?(?:euro|€))|(?<=[a-z] )\d{2,4} ?x ?\d{2,4}(?: ?x ?\d{1,4})?(?: ?cm)?\b(?! ?(?:€|euro|=|\+|-|/|:))|"
                                 r"\b(?:stanza|camera|cameretta|cucina|sala|salone|garage|terrazz[oa]|balcone|gazebo|tappeto|piscina|pavimento|tenda)(?: di| da)? \d{1,2}(?:[.,]\d{1,2})? ?(?:metri )?(?:per|x) ?\d{1,2}(?:[.,]\d{1,2})?(?: metri| m)?\b(?! ?(?:€|euro|=|\+|-|/))")
_DA_NEVE = re.compile(r"\b(?<=[a-z] )da neve\b")


def _fuori(testo: str, piatto: str) -> bool:
    """Le frasi su cui l'app non decide: lunghe, con dati personali o link, lavori di altro tipo, conti, cose dell'utente."""
    if not 6 <= len(piatto) <= LUNGA or testo.strip().count("\n") > 1 or "```" in testo or "http" in piatto or "www." in piatto:
        return True
    if _DATI_PERSONALI.search(testo) or any(_ALTRO_LAVORO.search(f) for f in re.split(r"[?!.;\n]+\s*", piatto)) or _SUE.search(piatto) or _ALTRI_STRUMENTI.search(_DA_NEVE.sub(" ", piatto)) or _SENZA_POSTO.search(piatto):
        return True
    if _TRA_PERSONE.search(_SULL_APP.sub(" ", piatto)) or _COME_GLIELO_DICO.search(piatto) or _LO_SA_LUI.search(piatto) or conoscenti.parla_di_loro(_FESTA_COL_NOME.sub("pasqua", piatto)):
        return True
    if _SU_JACK.search(re.sub(r"\s*,\s*jack\b[\s?!.]*$", "", re.sub(_SALUTO, "", piatto))):
        return True
    if any(len(resto.strip()) > 80 for resto in re.split(r"[?:\n]", testo.strip(), maxsplit=1)[1:]):
        return True   # la richiesta e poi un testo incollato: le risposte sono li' dentro
    piatto = _MISURA_DI_UN_PEZZO.sub(" ", _QUANTO_AL_MASSIMO.sub(" ", _PER_QUANTI.sub(" ", piatto, count=1), count=1), count=1)   # «per 4 persone sotto i 100 euro» dice che cosa vuole, e non e' un conto (30/12/2026)
    numeri = len(_NUMERO.findall(_DATA.sub(" ", piatto)))
    return len(_MISURA.findall(piatto)) >= 2 or numeri >= 3 or bool(numeri and _PROBLEMA.search(piatto))


_TESTA = 2_000


def lo_chiede_lui(domanda) -> bool:
    """«Cerca su internet…»: l'ha chiesto con parole sue. Di un testo lungo incollato contano l'inizio e la fine, dove si chiede: un contratto di 100.000 caratteri teneva fermo il server cinque secondi, a ogni messaggio (30/12/2026)."""
    return isinstance(domanda, str) and any(_CERCA_TU.search(_piatto(p)) for p in ((domanda,) if len(domanda) <= 2 * _TESTA else (domanda[:_TESTA], domanda[-_TESTA:])))


def cose_sue(domanda) -> bool:
    """Parla dei fatti dell'utente o di chi conosce, o e' un testo lungo: senza che lo chieda lui non si manda a un motore di ricerca."""
    if not isinstance(domanda, str) or len(domanda) > 2 * LUNGA:
        return isinstance(domanda, str)
    piatto = _piatto(domanda)
    return bool(not _CERCA_TU.search(piatto) and (_SUE.search(piatto) or _TRA_PERSONE.search(_SULL_APP.sub(" ", piatto)) or _DATI_PERSONALI.search(domanda)
                                                  or conoscenti.parla_di_loro(_FESTA_COL_NOME.sub("pasqua", piatto))))


def _si_parlava(history) -> list[str]:
    """Le ultime domande intere dell'utente, dalla piu' recente: «e ieri?» e «e Marco?» valgono quella di prima."""
    dette = [_piatto(m["content"]) for m in list(history or ())[-16:] if m.get("role") == "user" and isinstance(m.get("content"), str) and len(m["content"]) <= LUNGA]
    return [p for p in reversed(dette) if not _SEGUITO.search(p) or len(p.split()) > 6]


def _segue_una_sua(piatto: str, history) -> bool:
    """«A che ora arriva Brambilla?» dopo «cosa mi ha scritto Brambilla?»: e' uno che conosce lui, non un personaggio."""
    parole = {p for p in _parole(piatto) if len(p) > 3 and p not in _GENERICHE}
    for i, prima in enumerate(_si_parlava(history)):
        if (parole & set(_parole(prima)) or not i and (_SEGUITO.search(piatto) or not _si_capisce(piatto))) and conoscenti.parla_di_loro(prima):
            return True
    return False


def privata(domanda, history=()) -> bool:
    """Chiede chi l'ha cercato, o cosa gli hanno scritto o detto, e nient'altro: sul web non ci va, nemmeno se lo chiede l'AI."""
    if not isinstance(domanda, str) or not 3 <= len(domanda) <= LUNGA or _DATI_PERSONALI.search(domanda) or "http" in domanda:
        return False
    piatto = re.sub(_SALUTO, "", _piatto(domanda))
    frasi = [(f, conoscenti.chiede_di_loro(f)) for f in re.split(r"(?<=[?!.;])\s+", piatto)]
    if any(sua for _, sua in frasi):   # «cosa mi ha scritto Marco? e a che ora chiude il museo?»: la seconda si puo' cercare
        return all(sua or not _DOMANDA_VERA.search(f) for f, sua in frasi) and not _CERCA_TU.search(piatto) and not _tipo(domanda, piatto)
    return bool(_SEGUITO.search(piatto) and len(piatto.split()) <= 6 and (prima := _si_parlava(history)) and privata(prima[0]))


def non_esce(ricerca, chiesto, e_privata) -> bool:
    """Una ricerca (o una pagina) che vuole aprire l'AI: no se la domanda e' privata, o se ripete una frase dell'utente su chi conosce.
    Con parole sue puo': a «mi ha scritto l'INPS, cosa vuol dire?» si cerca «lettera dell'INPS». Se non dice cosa cercare, parte
    il messaggio dell'utente: vale quello."""
    ricerca = unquote_plus(ricerca) if ricerca and isinstance(ricerca, str) else chiesto   # un link puo' essere un motore di ricerca
    di_loro = (isinstance(t, str) and conoscenti.parla_di_loro(_piatto(t[:2 * LUNGA])) for t in (chiesto, ricerca))
    return bool(e_privata or privata(ricerca) or all(di_loro))


# «A Bari sabato cosa c'è di bello?»: a un motore «sabato» non dice quale (30/12/2026). «Il sabato», «ogni domenica», «sabato scorso» restano; «sabato prossimo» puo' essere quello dopo.
_UN_GIORNO_DETTO = re.compile(r"(?i)(?<!\bil )(?<!\bla )(?<!\bdi )(?<!\bdel )(?<!\bogni )(?<!\be )(?<!\bo )\b(?P<g>luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)\b(?! (?:scors|passat|prossim|sant|grass|e |o |\d))")


def _col_giorno_che_viene(testo: str, adesso: datetime) -> str:
    detti = list(_UN_GIORNO_DETTO.finditer(testo))
    if len(detti) != 1 or re.search(r"\b\d{1,2} (?:" + "|".join(_MESI) + r")\b", testo.lower()):
        return testo
    quale = next(i for i, g in enumerate(_SETTIMANA) if g[:5] == detti[0]["g"].lower()[:5])
    g = adesso + timedelta(days=(quale - adesso.weekday()) % 7 or 7)
    return f"{testo[:detti[0].end()]} {g.day} {_MESI[g.month - 1]} {g.year}{testo[detti[0].end():]}"


# «Find me a cheap hotel in Rome from January 10»: con «me» sembrava un fatto suo, e ai motori arrivavano parole staccate, senza il mese (30/12/2026)
_CERCAMI_FUORI = re.compile(r"(?i)^\W*(?:(?:please|can you|could you|por favor|bitte|s'il te pla[iî]t|puedes|peux-tu|kannst du|pode)\W+){0,2}(?:(?:find|look for|search for|recommend|suggest|show)(?: me| us)?(?: (?:an?|some|the))?|b[uú]sc(?:a(?:me|nos)?|o|amos)(?: (?:una?|unos|unas|el|la|los|las))?|"
                            r"(?:encuentra|recomienda)(?:me|nos)?(?: (?:una?|unos|unas))?|(?:trouve|cherche|recommande)z?(?:-(?:moi|nous))?(?: (?:une?|des|le|la|les))?|(?:such(?:e|en)?|finde?|empfiehl)(?: mir| uns)?(?: (?:ein\w{0,2}|die|das|den))?|procur[ao](?= uma?\b) uma?) (?=\w)")


def _da_sola(testo: str, adesso: datetime, come: _Tipo | None = None) -> Ricerca | None:
    piatto = _piatto(testo)
    if _fuori(testo, piatto) or _SUO_ORARIO.search(piatto) and _A_CHE_ORA_IO.search(piatto) and (_UN_ORA.search(piatto) or not _UN_GIORNO.search(piatto)) and tempo.fatti(testo, adesso):
        return None
    lo_chiede = bool(_CERCA_TU.search(piatto))
    if _del_comune(testo, piatto):
        in_piu = "" if _ORDINANZA.search(piatto) else " calendario raccolta rifiuti" if _RIFIUTI.search(piatto) else " ordinanza comune"
        return Ricerca(_pulita(testo)[:_QUERY - 25] + in_piu, False, True)
    tipo = _tipo(testo, piatto) or come
    if not (tipo or lo_chiede) or not (_si_capisce(piatto) or tipo and tipo.basta):
        return None
    cerca = _pulita(testo)
    if tipo and tipo.nome == "in un'altra lingua" and len((senza := _CERCAMI_FUORI.sub("", cerca, count=1)).split()) >= 3:
        cerca = senza
    if tipo and tipo.giorno:
        cerca = _con_le_date(cerca, adesso)
    if tipo and tipo.nome in ("eventi", "in tv"):
        cerca = _col_giorno_che_viene(cerca, adesso)
    from . import cerca_bene   # qui: come in cosa_cercare
    quando_e = tipo and (tipo.anno or tipo.nome == "eventi" and (cerca_bene.di_festa(piatto, adesso.date())[1] or any(re.search(rf"\b{m}\b", piatto) for m in _MESI)))   # «che eventi ci sono a Lecce a capodanno», «concerti a Lecce a gennaio» (31/12/2026)
    if quando_e and not re.search(r"\b(?:19|20)\d\d\b", cerca):
        cerca = f"{cerca[:_QUERY]} {_anno(piatto, adesso)}"
    return Ricerca(cerca[:_QUERY + 5].strip(), bool(tipo and tipo.recente), not tipo or tipo.cambia)


# «E quella di Arezzo?», «e a Savona?», «e Potenza?»: il nome nuovo prende il posto di quello di prima. Con tutti e due nella
# ricerca uscivano anche le pagine dell'altro (22/12/2026).
_PREP = r"(?:d(?:i|el|ella|ello|ei|egli|elle)|d?a|ad|d?a(?:l|lla|llo|i|gli|lle)|in|ne(?:l|lla|llo|i|gli|lle)|su(?:l|lla|llo|i|gli|lle)?|per) |(?:dell|all|nell|dall|sull)'"
_PAROLA = r"[A-ZÀ-Ý][\w'-]*"
_NOME = rf"{_PAROLA}(?: (?:(?:di|del|dei|della|sul|in) )?{_PAROLA})*"   # «Forte dei Marmi»
_POSTO = ("di ", "a ", "ad ", "in ")
_VERSO = ("a ", "ad ", "in ", "per ")
_ALTRO_NOME = re.compile(rf"^(?:quell[oaie] )?(?P<prep>{_PREP})?(?P<nome>{_NOME})$")
_GIORNO = re.compile(r"(?i)^(?:natale|vigilia|santo stefano|capodanno|befana|epifania|carnevale|pasqu\w+|ferragosto|halloween|ognissanti|immacolata|luned|marted|mercoled|gioved|venerd|sabato|"
                     r"domenica|estate|inverno|primavera|autunno|" + "|".join(_MESI) + ")")


def _famiglia(prep: str) -> str:
    """«della», «dell'» e «di» sono la stessa preposizione; cosi' «al» e «a», «nel» e «in»."""
    return "di" if prep[:2] in ("di", "de") else "in" if prep[0] in "in" else prep[:2] if prep[0] in "dsp" else "a"


# «E a marzo?» dopo un volo di febbraio, «e domani?» dopo i film di stasera: anche il mese e il giorno nuovi prendono il posto di quelli di prima. Con tutti e due nella ricerca usciva il giorno sbagliato (29/12/2026).
_UN_MESE = "|".join(_MESI)
_ALTRO_MESE = re.compile(rf"(?i)^(?:quell[oaie] )?(?:(?:a|ad|in|per|di|a fine|a inizio|a met[aà]) )?(?P<mese>{_UN_MESE})(?: (?P<anno>20\d\d))?$")
_UN_ALTRO_GIORNO = re.compile(r"(?i)^(?:quell[oaie] )?(?:(?:per|di) )?(?P<giorno>oggi|stasera|stanotte|dopodomani|domani(?: (?:sera|mattina|pomeriggio|notte))?|(?:luned|marted|mercoled|gioved|venerd)[iì]|sabato|domenica)(?P<ora> (?:sera|mattina|pomeriggio))?$")
# «Quando gioca il Bologna?», «e la Juve?»: un nome solo, con l'articolo tutti e due.
_COL_ARTICOLO = re.compile(rf"^(?P<art>il |lo |la |i |gli |le |l')(?P<nome>{_NOME})$")
_LA_DATA = re.compile(rf"(?i)\b(?:(?:luned|marted|mercoled|gioved|venerd)[iì] |sabato |domenica )?\d{{1,2}}°? (?:{_UN_MESE})(?: (?:19|20)\d\d)?\b|\b(?:oggi|stasera|stanotte|stamattina|dopodomani|domani(?: (?:sera|mattina|pomeriggio|notte))?)\b|"
                      r"(?<!\bil )(?<!\bla )(?<!\bdi )(?<!\bogni )\b(?:(?:luned|marted|mercoled|gioved|venerd)[iì]|sabato|domenica)(?: (?:sera|mattina|pomeriggio))?\b")
_SETTIMANA = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
_SI_VIAGGIA = re.compile(r"(?i)\b(?:vol[oi]|aere[oi]|tren[oi]|bigliett[oi]|traghett[oi]|nav[ei]|autobus|pullman|bus|viaggi[oi]?|traslo\w+|spedi\w+)\b")


def _altro_giorno(prima: str, adesso: str, quando: datetime) -> str:
    """Il giorno o il mese nuovo al posto di quello di prima; '' se non e' un giorno, o se prima non ce n'era uno solo da cambiare."""
    if m := _ALTRO_MESE.match(adesso):
        vecchi = [v for v in re.finditer(rf"(?i)(?<!\d )(?<!\d° )\b(?:{_UN_MESE})\b(?: (?P<anno>20\d\d))?", prima)]
        if len(vecchi) != 1 or _LA_DATA.search(prima):
            return ""
        n = [x for x in _MESI].index(m["mese"].lower()) + 1
        anno = m["anno"] or (str(quando.year + (n < quando.month)) if vecchi[0]["anno"] else "")
        return re.sub(r"(?i)\bad?(?= " + m["mese"] + r"\b)", "ad" if m["mese"][0].lower() == "a" else "a", prima[:vecchi[0].start()] + " ".join(x for x in (m["mese"].lower(), anno) if x) + prima[vecchi[0].end():])
    if not (m := _UN_ALTRO_GIORNO.match(adesso)) or len(vecchi := list(_LA_DATA.finditer(prima))) != 1:
        return ""
    detto = m["giorno"].lower()
    della_settimana = next((i for i, g in enumerate(_SETTIMANA) if g[:4] == detto[:4]), None)
    fra = (della_settimana - quando.weekday()) % 7 if della_settimana is not None else 1 if detto.startswith("domani") else 2 if detto == "dopodomani" else 0
    g = quando + timedelta(days=fra)
    return f"{prima[:vecchi[0].start()]}{g.day} {_MESI[g.month - 1]} {g.year}{prima[vecchi[0].end():]}"


def _al_suo_posto(prima: str, adesso: str, quando: datetime | None = None) -> str:
    """La ricerca di prima col nome nuovo (o il giorno, o il mese) al posto del vecchio, o '' se non e' chiaro quale cambiare: allora si mettono in fila."""
    if altro := _altro_giorno(prima, adesso, quando or datetime.now()):
        return altro
    if (anno := re.fullmatch(r"(?i)(?:(?:nel|del|in|quello del|quella del) )?((?:19|20)\d\d)", adesso)) and len(re.findall(r"\b(?:19|20)\d\d\b", prima)) == 1:
        return re.sub(r"\b(?:19|20)\d\d\b", anno[1], prima)   # «chi ha vinto Sanremo nel 2010?» «e nel 2011?»
    if m := _COL_ARTICOLO.match(adesso):
        nomi = [v for v in re.finditer(rf"(?<!\w)(?P<art>(?:il|lo|la|i|gli|le) |l')?(?P<nome>{_NOME})", prima) if v.start() and not _GIORNO.match(v["nome"])]
        return f"{prima[:nomi[0].start()]}{adesso}{prima[nomi[0].end():]}" if len(nomi) == 1 and nomi[0]["art"] and not _GIORNO.match(m["nome"]) and not re.search(r"(?i)\bvin(?:to|ce|se)\b", prima) else ""
    nuovo = _ALTRO_NOME.match(adesso)
    if not nuovo or _GIORNO.match(nuovo["nome"]):
        return ""
    prep = nuovo["prep"]
    trovati = [[v for v in re.finditer(rf"(?<!\w)(?P<prep>{_PREP})?(?P<nome>{nome})", prima) if v.start() and not _GIORNO.match(v["nome"])]
               for nome in (_NOME, rf"{_PAROLA}(?: {_PAROLA})*")]   # i nomi interi, poi «Pinacoteca di Brera» in due pezzi
    if prep:   # «e a Savona?» prende il posto di «a Genova»; se no «del Milan» quello di «della Juve»; se no «a Savona» quello di «di Genova»
        regole = (lambda p: p == prep, lambda p: _famiglia(p) == _famiglia(prep), lambda p: p in _POSTO and prep in _POSTO,
                  lambda p: p in _VERSO and prep in _VERSO and bool(_SI_VIAGGIA.search(prima)))   # «un volo da Bologna a Parigi», «e per Londra?»
        scelti = next((s for regola in regole for vecchi in trovati if (s := [v for v in vecchi if v["prep"] and regola(v["prep"])])), [])
    else:
        scelti = trovati[0] if len(trovati[0]) == 1 and not re.search(r"(?i)\bvin(?:to|ce|se)\b", prima) else []
    if not scelti:
        return ""
    v = scelti[-1]
    if prep == "per " and v["prep"] and v["prep"] != prep:   # «da Bologna a Parigi», «per Londra»: resta «a»
        prep = v["prep"]
    return prima[:v.start("prep") if prep else v.start("nome")] + (prep or "") + nuovo["nome"] + prima[v.end():]


# «Sono a Otranto», e poi «che farmacie sono aperte adesso?»; «devo rifare il bagno», e poi «quanto costa?» (30/12/2026): il posto, o la cosa, stava nel messaggio di prima, e la ricerca partiva senza.
# Le parole che da sole non dicono di che cosa: quali documenti, le lezioni di che, il bollo di quale macchina.
_DI_CHE_COSA = re.compile(r"^(?:scuol|document|modul[oi]|incentiv|bonus|agevolaz|detraz|contribut|permess|bollo|assicuraz|multa|tasse|garanzi|autonomi|consum|misur|tagli[ae]|pes[oa]$|modell|version|ricamb|pezz[oi]|accessor|lezion|maestr|insegnant|istruttor|allenator|cors[oi]$|crocchett|mangim|guinzagl|cucci[ae]$|vaccin|toelettat|"
                          r"tempi$|tempo$|material|attrezz|ditt[ae]$|impres[ae]$|professionist|tecnic|manutenz|abbonament|bigliett|ingress|trama|trailer|attor|cast$|puntat|stagion|episod|formazion|risultat|punteggi|classific|usat[oaie]$|stanno$|metro$|quadr[oi]$|quadrat|noleggi|riparaz|sostituz|montagg|installaz|"
                          r"preventiv|spedizion|consegn|reso$|resi$|iscriz|iscriver|requisit|dimension|colori$|velocit|potenz|visit[ae]$)")
_SI_FA_LI = re.compile(r"^(?:mangi|cen[aoi]|pranz|dorm|visit|vede|gir|uscir|fest[ae]|event|mercat|sagr|spettacol|ball|discotec|parchegg|noleggi|spiagg|castell|duomo|cattedral|chies|muse|mostr|monument|piov|fredd|caldo|neve|traffic|sciop|guardia|pronto|soccors|ospedal|benzin|distribut|bancomat|colazion|aperitiv|gelat|pizz|"
                       r"sushi|pesce|tipic|specialit|denunci|questur|carabinier|polizi|consolat|ambasciat|taxi|navett|terme|piscin|zoo$|acquari|bagagl|deposit|farmaci|supermercat|negoz|ristorant|trattor|banc|uffici|palestr|cinema|film|concert|teatr|hotel|alberg|camer|stanz|local[ei]|bar$|stadio|treni?$|bus$|autobus|metro$|"
                       r"dentist|medic|dottor|meccanic|parrucchier|idraulic|bibliotec|stazion|aeroport|post[aei]$|centro$|zona$|quartier|cosa$)")
_FARE = re.compile(r"^(?:faccio|fare|fanno|facciamo|compr[oi]\w*|prend\w+|uso|usare|metto|port[oi]\w*|pago|paghiamo|spend\w+|puo|possono|convien\w+|consigli\w*|costava|chied\w+|legg\w+|bast\w+|ci|mi|si)$")
_LO_E_LA = re.compile(r"\b(?:dove|come|quando|quanto|chi|da chi|a chi|cosa|perche|(?:che|quale|quanti|quante) \w+) (?:me |ce )?(?:lo|la|li|le|ne|gli) (?:port|compr|trov|prend|mett|mand|facc|butt|cambi|ripar|vend|iscriv|poss|dev|pag|regal|prenot|consegn|ritir|rinnov|install|mont|sostitu|ordin|cost)\w*")
_QUANTO_E_BASTA = re.compile(r"^\W*(?:e |ed |ma )?(?:quant[oiae]|quando|dove|ogni quanto|chi)\b(?! fa\b)(?!.*\d)")
_HA_UN_NOME = re.compile(r"(?<![.!?] )(?<!^)\b[A-ZÀ-Ý][\w'’-]*|\b[^\W\d_]+\d\w*|\b\d+[^\W\d_]+\w*")
_DICE_DI_LUI = re.compile(r"\b(?:abito|abitiamo|vivo|viviamo|devo|dobbiamo|dovrei|voglio|vogliamo|vorrei|vorremmo|ho|abbiamo|sono|siamo|sto|stiamo|vado|andiamo|parto|partiamo|mi|ci|penso|pensavo|cerco|faccio|facciamo|compro|mi[oa]|miei|mie|nostr[oaie]|i'm|we|my|i (?:am|have|need|want|live|got|just))\b")


# «Ho il ginocchio gonfio che ortopedico c'è a Lecce», «mio padre deve fare la tac dove si fa a Brindisi»: dettata, senza nemmeno una virgola. Con la virgola il racconto e la domanda si separano, e quello che e' suo non esce (30/12/2026).
_COMINCIA_QUI = re.compile(r"(?i)(?<=\w)\s+(?=(?:(?:dimmi|dammi|sai\s+(?:dirmi|dove|se)|mi\s+(?:dici|sai\s+dire|consigli|trovi|cerchi|dai)|trovami|cercami|consigliami)\b|"
                           r"che\s+(?!(?:[eè]|era|erano|sono|ha|ho|hanno|abbiamo|non|si|mi|ci|ti|lo|la|li|le|ne|gli|vi|a|in|di|da|per|con|fa|va|sta|dev[eo]|vuole|pu[oò]|posso|dice|dicono|viene|sia|fosse|poi|per[oò]|quando|se|oggi|ieri|domani|adesso|il|un|una|anche)\b)(?:[\w'’-]{3,20}\s+){1,3}"
                           r"(?:ci\s+(?:sono|stanno|sarebbero|vuole|vogliono)|c['’]\s?[eè]|mi\s+(?:consigli|serv\w{1,3})|posso|devo|conviene|compro|prendo|uso|faccio|metto)(?!\w)|"
                           r"dove\s+(?:si|posso|possiamo|devo|trovo|butto|compro|vado|mangio|dormo|ci\s+sono|c['’]\s?[eè]|porto|la|lo|li|le|mi|conviene|faccio)(?!\w)|quant[oiae]\s+(?:cost|pag|vien|dur|spend|ci\s+(?:vuol|vogl|mett)|mi\s+cost)\w*|a\s+che\s+ora\b|"
                           r"quando\s+(?:apr|chiud|part|pass|scad|esc|inizi|cominci|finisc)\w*|qual[ei]\s+\w{3,}|chi\s+(?:mi|lo|la|li|le|ci)\b|cosa\s+(?:posso|devo|mi|faccio|prendo|compro)\b|come\s+(?:faccio|si\s+fa|posso|devo)\b))")
# «Vorrei sapere dove si fa», «il posto dove compro il pane», «credo che…»: li' in mezzo la frase non finisce.
_NON_FINISCE = re.compile(r"\b(?:dimmi|dammi|fammi|spiegami|trovami|cercami|so|sai|sa|sapere|sapevo|dir\w{1,4}|dic\w{1,4}|detto|cap\w{2,5}|chied\w{1,4}|domando|ved\w{1,4}|visto|guard\w{1,4}|ricord\w{1,4}|scopr\w{1,4}|decid\w{1,4}|controll\w{1,4}|verific\w{1,4}|import\w{1,3}|interess\w{1,3}|pens\w{1,4}|cred\w{1,3}|sper\w{1,4}|letto|sentito|scritto|prima|dopo|"
                          r"e|ed|o|ma|di|a|da|in|con|per|su|il|la|lo|i|gli|le|un|uno|una|del|della|al|alla|non|anche|solo|cosi|tanto|posto|posti|luogo|luoghi|negozio|negozi|citta|paese|zona|via|strada|locale|local[ie]|ristorante|bar|ospedale|sito|parte|punto|casa|stanza|hotel|albergo|scuola|palestra|ufficio|centro)$")


# «Che film danno stasera a Lecce? Sono con Ines», «trovami un hotel a Bari. Ci vado con Fulvio»: con la virgola chi l'accompagna restava qui, col punto di domanda usciva (30/12/2026).
_RACCONTA_DOPO = re.compile(r"(?i)^\s*(?P<d>[^?!.\n]{12,200})[?.!]+\s+(?P<r>(?:sono|siamo|sar[oò]|saremo|ci\s+(?:vad[oa]|andiamo|andr\w+|port\w+|vien\w+|veng\w+)|(?:vad[oa]|andiamo|veng[oa]|veniamo|viene|vengono|esco|usciamo)|[eè]['’]?\s+(?:per|con|urgente)|mi\s+accompagn\w+|lo\s+(?:dico|chiedo))\b[^?\n]{0,100})$")


def con_la_virgola(testo) -> str:
    """Il racconto e la domanda divisi da una virgola, se li ha dettati tutti d'un fiato; il testo com'era in ogni altro caso."""
    if not isinstance(testo, str) or not 12 <= len(testo) <= 300 or "\n" in testo.strip():
        return testo
    if m := _RACCONTA_DOPO.match(testo):
        return f"{m['d'].rstrip()}, {m['r'][0].lower()}{m['r'][1:].rstrip(' .!…')}{'?' if '?' in testo else ''}"
    for m in _COMINCIA_QUI.finditer(testo):
        davanti = testo[:m.start()]
        if re.search(r"[,;:.?!]", davanti):
            return testo
        piatto = _piatto(davanti)
        if len(piatto.split()) >= 2 and _DICE_DI_LUI.search(piatto) and not _NON_FINISCE.search(piatto) and not _DOMANDA_VERA.search(piatto) and not _ALTRO_LAVORO.search(piatto):
            dopo = re.sub(r"(?i)^(dimmi|dicci|sai dirmi)\s+un\s+po['’]?\s+", r"\1 ", testo[m.end():].rstrip())
            return f"{davanti}, {dopo}{'' if dopo.endswith(('?', '.', '!')) else '?'}"
    return testo


def con_quello_di_prima(domanda, history=()) -> str:
    """«Che farmacie sono aperte adesso?», dopo «sono a Otranto» -> «che farmacie sono aperte adesso a Otranto»; «quanto costa?», dopo «devo rifare il bagno» -> «rifare bagno quanto costa?». I nomi e il racconto li toglie solo_la_cosa.
    La domanda com'era se si capisce da sola, o se il messaggio subito prima non era un racconto corto. Un fatto privato non si porta mai dietro."""
    prima = next((m.get("content") for m in reversed(list(history or ())) if isinstance(m, dict) and m.get("role") == "user"), None)
    if not isinstance(domanda, str) or not isinstance(prima, str) or not 3 <= len(domanda) <= 160 or not 6 <= len(prima := prima.strip(" .!…\n")) <= 160 or "\n" in prima or "?" in prima or "http" in prima or _DATI_PERSONALI.search(prima):
        return domanda
    from . import solo_la_cosa   # qui: si appoggia a conoscenti, come questo
    piatta, piatto = _piatto(prima), _piatto(domanda)
    if (solo_la_cosa._FATTI_SUOI.search(solo_la_cosa._liscio(prima)) or solo_la_cosa._MI_CHIAMO.match(prima) or not (_DICE_DI_LUI.search(piatta) or solo_la_cosa.e_un_tema(prima)) or _DOMANDA_VERA.search(piatta) or _ALTRO_LAVORO.search(piatta)
            or _ALTRI_STRUMENTI.search(piatta) or _TRA_PERSONE.search(piatta) or non_da_sola(prima) or privata(prima) or _fuori(domanda, piatto) or not _DOMANDA_VERA.search(piatto) or _A_JACK.search(piatto)):
        return domanda
    adesso = re.sub(r"(?i)^\W*(?:(?:e|ed|ma|invece)\b[\s,]*)?", "", re.sub(_SALUTO, "", domanda, flags=re.I))
    nuda = solo_la_cosa._DI_UN_POSTO.sub(" ", adesso)
    if _HA_UN_NOME.search(nuda) and domanda != domanda.upper():   # «quanto costa la PlayStation 5?»: si capisce da sola
        return domanda
    nomi = [p for p in _parole(_piatto(nuda)) if not p.isdigit() and not _FARE.match(p)]
    qui = "" if solo_la_cosa._IN_UN_POSTO.search(domanda) else (solo_la_cosa._IN_UN_POSTO.search(prima) or {"dove": ""})["dove"]
    if qui and nomi and not _LO_E_LA.search(piatto) and all(_SI_FA_LI.match(p) for p in nomi):
        return f"{re.sub(r'[ .,;:!?]+$', '', adesso)} {qui}?"
    if (_LO_E_LA.search(piatto) or not nomi and (_tipo(domanda, piatto) or _QUANTO_E_BASTA.search(piatto)) or nomi and all(_DI_CHE_COSA.match(p) for p in nomi)) and (sue := solo_la_cosa.di_prima(prima, domanda)):
        return f"{sue} {adesso}"
    return domanda


_ALLA_VIRGOLA = re.compile(r"[,;:.]\s+(?=[^,;:.]{6,140}$)")


def _in_due(domanda: str):
    """solo_la_cosa.divisa; e se quello che racconta somiglia a una richiesta («mia figlia vuole fare danza, che scuole ci sono a Taranto?») lo divide l'ultima virgola (30/12/2026)."""
    from . import solo_la_cosa   # qui: si appoggia a conoscenti, come questo
    d = solo_la_cosa.divisa(domanda)
    if d.racconto or d.dove or len(domanda) > 300 or not (m := _ALLA_VIRGOLA.search(domanda)):
        return d
    racconto, chiede = domanda[:m.start()], domanda[m.end():]
    if "?" in racconto or not _DICE_DI_LUI.search(_piatto(racconto)) or not _DOMANDA_VERA.search(_piatto(chiede).rstrip("?")) or _ALTRO_LAVORO.search(_piatto(racconto)):
        return d
    return solo_la_cosa.Divisa(racconto, chiede, "", solo_la_cosa._si_regge(chiede))


def _ricerca_di_prima(history, adesso: datetime, passi: int) -> Ricerca | None:
    """Cosa si cercava col messaggio di prima dell'utente, anche se pure quello continuava un altro."""
    storia = list(history or ())
    for i in range(len(storia) - 1, -1, -1):
        if storia[i].get("role") == "user" and isinstance(storia[i].get("content"), str):
            return cosa_cercare(storia[i]["content"], storia[:i] if passi else (), adesso, passi - 1)
    return None


# «Consigliami un film da vedere stasera con mia moglie su Netflix», «dove mangio il pesce a Gallipoli con i miei genitori»: con chi ci va non serve a cercare, e fuori non esce (30/12/2026)
_IN_COMPAGNIA = re.compile(r"(?i)[,\s]+(?:con|insieme a|assieme a|insieme con)\s+(?:(?:la|il|i|le|gli)\s+)?(?:mi[oae]|miei|nostr\w)\s+(?:moglie|marito|mogli|fidanzat\w|ragazz\w|compagn\w|figli\w{0,2}|bambin\w|amic\w{1,3}|genitori|mamma|pap[aà]|madre|padre|famiglia|fratell\w|sorell\w|nonn\w|suocer\w|colleg\w{1,3}|nipot\w|cugin\w|zi[oaie])"
                           r"(?:\s+(?-i:[A-ZÀ-Þ])[\w'’-]+)?(?:\s+(?:di|che ha|che hanno)\s+(?:\d{1,2}|due|tre|quattro|cinque|sei|sette|otto|nove|dieci)(?:(?:\s*,\s*|\s+e\s+)(?:\d{1,2}|due|tre|quattro|cinque|sei|sette|otto|nove|dieci)){0,4}\s+(?:ann[oi]|mes[ei]))?"
                           # «con mia moglie incinta», «con mio figlio autistico», «con mio padre in carrozzina», «con mio cugino che ha il cancro»: com'e' quella persona se ne va con lei
                           r"(?:\s+(?!(?:a|ad|al|allo|alla|ai|agli|alle|in|nel|nella|nei|di|del|della|da|dal|dalla|per|su|sul|sulla|tra|fra|e|ed|o|ma|che|cosa|chi|con|senza|sotto|sopra|entro|massimo|vicino|verso|oggi|stasera|domani|dopodomani|stanotte|adesso|ora|poi|anche|prima|dopo|quando|quanto|"
                           r"quanti|quale|quali|dove|come|mi|ci|ti|si|vorrei|vogli\w+|luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica|quest\w|prossim\w|il|lo|la|i|gli|le|un|uno|una)(?![\w'’]))(?-i:[a-zà-ù])[\w'’-]+){0,3}"
                           r"(?:\s+(?:in\s+(?:carrozzin\w|carrozzella|sedia\s+a\s+rotelle|gravidanza|dialisi|cura|terapia|coma|depressione|chemio\w*|comunit[aà])|sulla\s+sedia\s+a\s+rotelle|(?:col|con\s+(?:il|la|l['’]|le|i|un|una))\s*(?!mi)[^\W\d_]{3,}))?"
                           r"(?:\s*,?\s+che\s+(?:non\s+)?(?:ha|hanno|[eèé]|e['’]|sono|sta|stanno|soffre|soffrono|prende|prendono|deve|devono|fa|fanno|usa|si|cammina\w*|vive|vivono|beve|fuma|aspetta|porta)(?![\w'’])[^,;.?!]{0,80}?(?=\s+(?:a|ad|in|al)\s+(?-i:[A-ZÀ-Þ])|[,;.?!]|$))?(?![\w'’])")
_CI_VADO = re.compile(r"(?i)[,;.?]\s*(?:(?:e|che|perch[eé]|cos[iì])\s+)?(?:(?:vorre\w+|vogli\w+|dev[oe]|dobbiamo|pens\w+ di)\s+(?:andarci|portarl[oaie]|andare|uscire)|ci\s+(?:vad[oa]|andiamo|andr\w+|vorre\w+|port\w+)|(?:vad[oa]|andiamo|esc[oe]|usciamo)(?:\s+(?:l[iì]|l[aà]|fuori))?)[^,;.?]{0,30}[.!?]?\s*$")
_SI_FA_IN_COMPAGNIA = frozenset(("in tv", "locali", "eventi", "viaggi", "prezzi"))


def _senza_compagnia(domanda: str) -> str:
    """La domanda senza le persone con cui ci va, se quello che resta e' una cosa che sta sul web."""
    from . import solo_la_cosa   # qui: come in cosa_cercare
    if len(domanda) <= LUNGA and len((da_sola := solo_la_cosa.SONO_CON_UNO.sub(" ", domanda).strip(" ,;")).split()) > 1:   # «classifica serie A, sono con Ines»: chi ha vicino non c'entra mai
        domanda = da_sola
    if len(domanda) > LUNGA or (sola := _IN_COMPAGNIA.sub("", domanda)) == domanda:
        return domanda
    if (corta := _CI_VADO.sub("", sola)) != sola and _tipo(corta, _piatto(corta)):   # «che concerti ci sono a Lecce, vorrei andarci con mia figlia»
        sola = corta
    tipo = _tipo(sola, piatto := _piatto(sola))
    return sola if tipo and tipo.nome in _SI_FA_IN_COMPAGNIA and not _fuori(sola, piatto) else domanda


_COMINCIA_CERCANDO = re.compile(r"(?i)^\W*(?:(?:ciao|jack|senti|scusa|ehi|per favore)\W+){0,3}(?:mi\s+)?(?:cerca|trova|guarda|controlla|vedi|dimmi)(?:mi|ci)?\b")
_E_POI_SCRIVI = re.compile(r"(?i)[,;]?\s+(?:e\s+poi|poi|e)\s+(?:anche\s+)?(?:scriv(?:i|imi|ici|ere|iamo)|prepara(?:mi|ci)?|fammi|crea(?:mi)?|genera(?:mi)?)\s+(?:una?|il|la|un['’])\s+(?:bozza\s+(?:di\s+)?)?(?:mail|e-?mail|messaggi\w|lettera|testo|pec|sms|invit\w)\b.*$", re.S)
_APERTO_ADESSO = re.compile(r"\b(?:apert[oaie]|adesso|ora|subito|stanotte|stasera|di notte|notturn\w|urgen\w+|di turno|reperibil\w+|h ?24|24 ore)\b")


def _un_posto_adesso(domanda: str, adesso: datetime) -> Ricerca | None:
    """«Il mio cane ha mangiato della cioccolata, c'è un veterinario aperto adesso a Lecce?», «mio figlio ha la febbre alta, c'è una guardia medica a Brindisi?»: quello che racconta resta qui, e il posto aperto si cerca (30/12/2026: gli diceva di cercarselo)."""
    from . import solo_la_cosa   # qui: come in cosa_cercare
    d = solo_la_cosa.divisa(domanda)
    if not d.racconto or not d.basta or len(domanda) > LUNGA:
        return None
    piatto = _piatto(d.intera)
    tipo = _tipo(d.intera, piatto)
    return _da_sola(d.intera, adesso) if tipo and tipo.nome == "locali" and _APERTO_ADESSO.search(piatto) else None


_LA_TARI = re.compile(r"\b(?:tari|tassa (?:sui|dei|per i) rifiuti|tassa (?:della )?spazzatura)\b")
_QUANDO_SI_PAGA = re.compile(r"\b(?:quando|scad\w+|rat[ae]|entro (?:quando|che|il)|che giorn[oi]|che data|date)\b")


def _rate_della_tari(domanda: str, adesso: datetime) -> str:
    """«Come si paga la TARI a Bari e quando scade?»: le date le decide ogni comune, e le pubblica fra la primavera e l'estate. Il 31 dicembre 2026 si cercava «2027», che ancora non c'era, e la risposta era «guarda l'avviso»;
    con «scadenze rate TARI 2026 Bari» la prima pagina e' quella del Comune, con tutte le rate, anche quella che deve ancora arrivare."""
    piatto = _piatto(domanda)
    if len(piatto) > 200 or not _LA_TARI.search(piatto) or not _QUANDO_SI_PAGA.search(piatto):
        return ""
    from . import cerca_bene, in_che_citta
    dove = cerca_bene.capisci(domanda).dove or " ".join(in_che_citta._posti(domanda)).title()
    if not dove or len(in_che_citta._posti(dove)) != 1:
        return ""
    detto = re.search(r"\b20\d\d\b", piatto)
    return f"scadenze rate TARI {detto[0] if detto else adesso.year - (adesso.month < 4)} {dove}"


def cosa_cercare(domanda, history=(), adesso: datetime | None = None, passi: int = 4) -> Ricerca | None:
    """Cosa cercare prima di rispondere, o None se decide l'AI. adesso: l'ora di chi scrive («domani» diventa una data)."""
    if not isinstance(domanda, str) or not domanda.strip() or len(domanda) <= LUNGA and _segue_una_sua(_piatto(domanda), history):
        return None
    if len(domanda) > 20 * LUNGA or solo_colonne(domanda):   # un testo incollato: decide l'AI (vedi _fuori), senza nemmeno leggerlo tutto
        return None
    from . import solo_la_cosa   # qui: si appoggia a conoscenti, come questo
    domanda = tempo.giorni_in_chiaro(domanda, adesso.date() if adesso else None)
    if _COMINCIA_CERCANDO.match(domanda) and len((corta := _E_POI_SCRIVI.sub("", domanda)).split()) > 3:   # «cerca telefono e orari della questura di Lecce e scrivimi una mail per chiedere…»: si cercano telefono e orari
        domanda = corta
    domanda = _senza_compagnia(solo_la_cosa.quello_che_cerca(con_la_virgola(domanda)))   # «cerca le spiagge più belle del Salento e salvami un file»: si cercano le spiagge
    from . import solo_il_viaggio   # come sopra
    if not (domanda := solo_il_viaggio.da_cercare(domanda)):   # «treni Lecce Bologna domani per la dialisi»: vanno treno, posti e giorno. «Ines arriva domani col treno» si racconta, e non si cerca (31/12/2026)
        return None
    if solo_la_cosa.delle_sue_cose(domanda) and not lo_chiede_lui(domanda):   # «cerca nel file contratto.docx quando scade»: il nome del suo file non esce, e sul web non c'e' (30/12/2026)
        return None
    from . import cerca_bene   # come sopra
    if si_accusa(_piatto(domanda)) or cerca_bene.e_un_conto(domanda) or sta_nelle_sue_cose(domanda):   # chi confessa di fare del male a qualcuno: gli risponde l'AI. «Il contratto dura 6 mesi dal 1 febbraio, quando finisce?»: si conta, e sul web non c'e'
        return None
    domanda, adesso = solo_la_cosa.col_suo_nome(domanda), adesso or datetime.now()   # «la lavatrice non va più, trovamene una» cerca una lavatrice
    if rate := _rate_della_tari(domanda, adesso):
        return Ricerca(rate, True, False)
    if (intera := con_quello_di_prima(domanda, history)) != domanda and (trovata := _da_sola(intera, adesso)):   # «sono a Otranto», e poi «a che ora chiude il castello?»
        return trovata
    from . import due_parole   # si appoggia a questo
    trovata = _da_sola(domanda, adesso) or _un_posto_adesso(domanda, adesso) or due_parole.cerca(domanda, adesso, history) or _un_elenco(domanda, adesso)   # «ristoranti pesce Lecce», «cerco una stanza in affitto a Bologna»
    if trovata:
        return trovata
    # «E la domenica?», «e quanto costa il biglietto?»: vale quello di cui si parlava, se era una domanda da cercare.
    piatto = _piatto(domanda)
    if len(piatto.split()) > 12 or _fuori(domanda, piatto) or not (_SEGUITO.search(piatto) or _tipo(domanda, piatto)):
        return None
    prima = _ricerca_di_prima(history, adesso, passi)
    if not prima:
        return None
    seguito = re.sub(r"(?i)^(?:e|ed|ma|invece|and)[ ,]+", "", _pulita(domanda))
    if _piatto(seguito) in conoscenti.NOMI:
        return None   # «e Marco?» lo conosce l'utente, non il web
    return Ricerca((_al_suo_posto(prima.testo, seguito, adesso) or f"{prima.testo[:_QUERY - 60]} {seguito}")[:_QUERY + 5], prima.recente, True)


# ------------------------------------------------------------------------------------------------ «non lo so»
_NON_LO_SO = re.compile(
    r"\bnon (?:ho|dispongo di|possiedo|trovo|ho trovato|conosco|mi risulta(?:no)?) (?:\w+ ){0,3}?(?:informazion|dat[oi]\b|notizi|dettagl|risultat|riscontr|conferm|fonti\b|tracc[ei]|cert|accesso|nulla|niente|"
    r"(?:quest|quel)\w* (?:\w+ )?(?:museo|local|film|libro|person|evento|luogo|posto|prodott|canzon|serie|azienda|negozi))|"
    r"\bnon conosco (?:l'orari|gli orari|il prezzo|i prezzi|la data|l'indirizz|nessun|alcun)|\bnon (?:posso|riesco a|sono in grado di) (?:verificar|controllar|cercar|trovar|accedere|consultar|sapere|confermar|"
    r"dirti con (?:certezza|precisione)|fornirti (?:informazioni|dati|orari|prezzi))|\bnon (?:lo so|saprei dir\w+|so (?:dirti|con certezza|con precisione|esattamente|di preciso))\b|"
    r"\bnon sono (?:sicur[oa]|cert[oa]|aggiornat[oa])\b|\b(?:i miei dati|le mie (?:informazioni|conoscenze)) (?:arrivano|si fermano|sono aggiornat|potrebbero|risalgono)|"
    r"\b(?:controlla|controllare|verifica|verificare|consulta|consultare|visita|visitare|guarda|guardare|cerca|cercare|dai un'occhiata)\b.{0,70}\b(?:sito ufficiale|sul sito|il sito|su google|google maps|"
    r"online|su internet|canali ufficiali|fonti ufficiali|pagina ufficiale)|\bi (?:don't|do not) (?:have|know)\b|\bcheck (?:the|their) (?:official )?(?:web ?site|site)\b")
# «Da qui non vedo i tuoi messaggi: chiedimelo da Jack Code» e' la risposta giusta, non un «non lo so»: restava, e poi spariva.
_COSE_SUE = (r"(?:messagg|chat\b|conversazion|whatsapp|telegram|sms\b|mail|e-?mail|posta\b|calendari|agenda|rubrica|contatt|account|telefon|cellular|dispositiv|"
             r"computer|pc\b|schermo|file\b|cartell|document|foto|conto\b)")
_NON_DA_QUI = re.compile(
    r"\bjack code\b|\bnon (?:ho (?:\w+ )?accesso|vedo|leggo|(?:posso|riesco a|sono in grado di) (?:vedere|leggere|aprire|accedere|controllare|guardare|consultare|entrare|usare|comandare))"
    r"(?: (?:direttamente|da qui|a|al|alla|ai|agli|alle|in|nel|nella|nei|nelle|su|sul|sulla|il|lo|la|i|gli|le|dentro))* ?(?:(?:tu[oaei]|tuoi|vostr[oaie]) (?:\w+ )?" + _COSE_SUE +
    r"|(?:messagg|chat\b|conversazion|whatsapp|telegram|sms\b|posta\b|mail\b|rubrica|schermo|pc\b))|"
    r"\b(?:don't|do not|can't|cannot|can not) (?:have access to|see|read|access|open) your\b")
# Le frasi che non dicono niente e lasciano il lavoro a lui: «Al momento non ho accesso ai dati aggiornati.», «Le mie informazioni arrivano fino al 2025.», «Ti suggerisco di contattare un idraulico della tua zona.», «Il programma cambia spesso: meglio
# sentire i locali.», «Ce ne sono diversi: guida piano!». Quello che puo' cercare Jack lo cerca Jack (30/12/2026). Ogni pezzo finisce alla virgola: «non ho i dati aggiornati, ma il primo treno è alle 8» qualcosa dice.
_PEZZO = r"[^.!?:;,\n]"
_COMINCIA = r"(?:^|(?<=[.!?:;,…)] )|(?<=\n)|(?<= e )|(?<= ma ))"
_PRIMA_DI = rf"(?:(?:al momento|per (?:ora|adesso|il momento)|in questo momento|ora come ora|attualmente|purtroppo|mi (?:di)?spiace(?: molto)?|scusa(?:mi)?|sinceramente|beh|mah|guarda|da qui|io|però|quindi|perciò|dunque|in ogni caso|per (?:questo|aver|saper|conoscer|esser|sicurezza|conferma|maggior|ulterior|qualsiasi|informazion)\w*{_PEZZO}{{0,50}}|unfortunately|sorry|currently)[ ,]{{1,3}}(?:ma |però )?){{0,3}}"
_VECCHI = (rf"(?:non (?:ho|dispongo|possiedo|posso (?:aver|dar|fornir)\w*|riesco ad avere)\b{_PEZZO}{{0,60}}\b(?:aggiornat\w+|in tempo reale|recenti|real[ -]?time|live)\b|(?:le mie (?:informazioni|conoscenze)|i miei dati|la mia (?:base di )?conoscenza|il mio addestramento)\b{_PEZZO}{{0,20}}?\b(?:arriva|ferma|risal|aggiornat|termina|finisc|limitat)\w*|"
           rf"my (?:knowledge|training|information|data)\b{_PEZZO}{{0,30}}?\b(?:cut ?off|goes|only|stops?|ends?|up to|limited|until)\b|i (?:don['’]?t|do not) have (?:access to )?(?:any )?(?:real[ -]?time|live|current|up[ -]to[ -]date)\b){_PEZZO}{{0,90}}")
_CHIEDI = (rf"(?:(?:(?:ti|vi) (?:consiglio|suggerisco|raccomando|conviene|converrebbe|basta)|(?:(?:è|sarebbe|forse è|magari) )?meglio|prova(?:re)? a|puoi|potresti|dovresti|conviene|bisogna|è (?:preferibile|consigliabile|opportuno|bene)|consiglio|suggerisco) (?:(?:di|sempre|comunque|anche|direttamente|magari|prima|subito|provare a) ){{0,3}}"
           rf"(?:contattar|chiamar|telefonar|sentir|chieder|rivolger|informar|domandar)\w*|(?:contatta|telefona|chiama|senti|chiedi|rivolgiti|informati)(?: (?:direttamente|pure|prima|subito|sempre))? (?=(?:a|al|allo|alla|ai|agli|alle|in|presso|il|lo|la|i|gli|le|un|uno|una|qualche|qualcuno)\b|(?:all|l|un|nell)['’])|"
           rf"(?:i(?:['’]d| would)? (?:suggest|recommend)|try|you (?:can|could|should)|it['’]?s (?:best|better) to|better to|please) (?:\w+ ){{0,2}}?(?:contact|call|ask|phon|reach)\w*){_PEZZO}{{0,140}}")
_CAMBIA_SEMPRE = rf"(?:(?:il|i|la|le|gli|quest[oaie]) |l['’])?(?:programm\w+|calendari\w*|cartellon\w+|palinsest\w+|turn[oi]|event[oi]|orari[oi]?|prezz[oi]|tariff\w+|cost[oi]|disponibilit\w+|quotazion\w+|cors[ea]|informazion[ei]|dati)\b{_PEZZO}{{0,30}}?\b(?:cambia(?:no|re)?|varia(?:no|re)?|dipend\w+|si aggiorna\w*)\b{_PEZZO}{{0,60}}"
_NIENTE_DA_DIRE = (rf"(?:non (?:lo so|saprei|ne ho (?:proprio |la minima )?idea|(?:te|ve) lo so dire)(?= ?(?:[.!:;,…]|$)| (?:dir|di preciso|con|esattamente|purtroppo|al momento))|non ho (?:(?!trovat)\w+ ){{0,3}}?(?:informazioni|notizie|dettagli)\b|non posso (?:dir|garantir|confermar|saper|esser)\w*){_PEZZO}{{0,90}}|(?:dipende(?: molto| sempre)?(?: da (?:tant|molt|divers|vari|più|parecchi)\w* \w+)?|it depends(?: on (?:many|several|various) \w+)?)(?= ?(?:[.!:;,…]|$))")
_DI_CONTORNO = (rf"(?:guid(?:a|ate) piano|buon[ae]? (?:viaggio|divertimento|fortuna|serata|giornata|visione|permanenza|vacanz[ae]|cena|ricerca|appetito|pranzo|lavoro|weekend|feste|visita|spettacolo|shopping)|fa(?:i|te)? attenzione|attenzione|occhio|in bocca al lupo|mi (?:di)?spiace|scusa(?:mi)?|purtroppo|"
                rf"spero (?:di|che) {_PEZZO}{{0,60}}|drive safely|good luck|have (?:fun|a (?:nice|good|safe|great) \w+)|enjoy|hope (?:this|that) helps)(?= ?(?:[.!:;,…]|$))")
_RESA = re.compile(rf"(?im){_COMINCIA}{_PRIMA_DI}(?:(?P<vecchi>{_VECCHI})|(?P<chiedi>{_CHIEDI})|(?P<cambia>{_CAMBIA_SEMPRE})|(?P<niente>{_NIENTE_DA_DIRE})|(?P<contorno>{_DI_CONTORNO}))")
# «Mi si è rotta la caldaia, che faccio?», «a chi mi rivolgo?»: li' «chiama un idraulico» e' la risposta. E «chiedi al tuo medico» lo e' sempre, se il medico non e' quello che cercava.
_CHE_FARE = re.compile(r"\b(?:cosa|che|come) (?:\w+ ){0,2}?(?:faccio|fare|devo|dovrei|si fa|mi comporto|mi muovo)\b|\b(?:a|da|con) chi\b|\bchi (?:chiamo|contatto|sento|avviso|mi|ci|puo|devo|si occupa)\b|\bdove (?:mi rivolgo|vado|devo andare)\b|\brivolg|\bwho (?:should|do|can) i\b|\bwhat (?:should|do|can) i do\b")
_CHI_SE_NE_INTENDE = re.compile(r"(?i)\b(medico|dottor\w*|pediatra|farmacista|veterinari\w*|ginecolog\w*|psicolog\w*|specialista|avvocato|commercialista|notaio|doctor|lawyer|vet)\b")
_VUOLE_SAPERLO = re.compile(r"\b(?:trov|cerc|consigli|sugger|indic|dimmi|dammi|serv|bisogno|vorre|vogli|find|need|look|recommend)")
_UN_NOME_NUOVO = re.compile(r"(?<!^)(?<![.!?:] )\b[A-ZÀ-Ý][\w'’]{2,}")
_DI_TUTTI = re.compile(r"(?i)(?:comune|questura|prefettura|regione|provincia|municipio|asl|inps|cup|urp|caf|google|internet|pro)$")


def senza_la_resa(risposta: str, chiesto: str, letto: bool = False) -> tuple[str, str]:
    """(la risposta senza i pezzi che non dicono niente, il primo che lascia il lavoro a lui o ""). chiesto: la domanda, minuscola e senza accenti. letto: i risultati li aveva gia' davanti, e allora conta anche un «non lo so» (senza, ci ha gia' pensato rinuncia)."""
    prima = ""

    def via(m) -> str:
        nonlocal prima
        nuovi = [n for n in _UN_NOME_NUOVO.findall(m[0]) if _piatto(n) not in chiesto and not _DI_TUTTI.match(n)] or [n for n in re.findall(r"\d+", m[0]) if n not in chiesto]
        esperto = _CHI_SE_NE_INTENDE.search(m[0])
        if nuovi and not m["vecchi"] or m["chiedi"] and (_CHE_FARE.search(chiesto) or not (_DOMANDA_VERA.search(chiesto) or _VUOLE_SAPERLO.search(chiesto)) or esperto and _piatto(esperto[1])[:6] not in chiesto) or m["cambia"] and re.search(r"\b(?:cambi|vari)", chiesto):
            return m[0]
        prima = prima or ("" if m["contorno"] or m["niente"] and not letto and _NON_LO_SO.search(_piatto(m[0])) else m[0].strip())
        return " "
    return _RESA.sub(via, risposta), prima


_DOMANDA_VERA = re.compile(r"\?|" + _SALUTO + r"(?:(?:mi |ci )?(?:sai|sapresti|puoi|potresti) (?:dir\w+ )?|dimmi )?(?:chi|cosa|che|quando|quant[oaie]|qual[ei]?|dove|dov'e|in che|a che|da quando|ogni quanto|c'e|ci sono|e vero|"
                           r"come si|com'e|what|when|who|where|how)\b")
_A_JACK = re.compile(r"\b(?:sei|hai|puoi|sai|riesci|vuoi|potresti|pensi|preferisci|credi|ti)\b|\bsono (?:trist|stanc|felic|preoccupat|solo|sola|in ansia)")


_GUARDA_LI = re.compile(r"\b(?:controll|verific|consult|visit|guard|cerc|dai un'occhiata|check)\w*")
_UN_DATO_PRECISO = re.compile(r"\b(?:orari\w*|prezz\w+|cost[oi]|tariff\w+|dat[ae]|giorn[oi]|scadenz\w+|disponibilit\w+|telefon\w+|indirizz\w+|hours|prices?|dates?)\b")


def _l_aveva_detto(testo: str, da: int) -> bool:
    """«Se è pulito nella carta, se è unto nell'umido. Le regole cambiano da comune a comune: controlla il sito del tuo.»: la risposta c'era gia', e rifarla costava un giro e a volte la peggiorava (30/12/2026).
    «Il museo è bellissimo. Per gli orari controlla il sito»: quello che manca e' proprio il dato."""
    prima, resto = testo[:da], re.split(r"[.!?\n]", testo[da:], maxsplit=1)[0]
    if _UN_DATO_PRECISO.search(re.split(r"[.!?:;\n]", prima)[-1] + resto) and not re.search(r"\d", prima):
        return False
    detto = [p for p in re.split(r"[.!?:;\n]", senza_la_resa(prima, "?")[0]) if not re.search(r"\b(?:dipend|cambi|vari[ao]|variano|variare)\w*|\bogni \w+ (?:ha|fa|decide)\b|^\W*per \w+[^,]*$|\bnon (?:(?:lo|la|li|le|ne|ci|l') ?)?(?:so|ho|posso|riesco|trovo|vedo|sono riuscit\w)\b|\bbloccat\w|\b(?:posso|vuoi|vorresti)\b", p)]
    return any(len(re.findall(r"[^\W_]{2,}", p)) >= 6 for p in detto)


def rinuncia(risposta) -> bool:
    """La risposta dice di non sapere, o manda l'utente a guardare altrove (nelle prime righe: in fondo a una risposta buona
    «controlla sul sito ufficiale» e' un consiglio giusto)."""
    if not isinstance(risposta, str) or not risposta.strip():
        return False
    testo = _piatto(risposta)
    inizio = testo[:350] if len(testo) > 500 else testo
    return any(not _GUARDA_LI.match(m[0]) or not _l_aveva_detto(testo, m.start() + [v.start() for v in _GUARDA_LI.finditer(m[0])][-1]) for m in _NON_LO_SO.finditer(inizio)) and not _NON_DA_QUI.search(inizio)


# «A che ora si gioca domani? Lo hanno scritto nel gruppo», «c'è scritto nella mail, a che ora parte?»: la risposta sta nelle sue cose, e la domanda da sola non deve uscire (30/12/2026). «Mia sorella mi ha scritto che viene sabato, che ristoranti ci sono a Lecce?» si cerca.
_STA_SCRITTO_LI = re.compile(r"\b(?:(?:me|te|ce|ve) )?(?:lo|la|li|le) (?:ha|hanno|aveva|avevano|ho|abbiamo|avevo|avevamo|hai|avete|trov[oi]|legg[oi])\b|\b(?:l|(?:me|te|ce|ve|glie) ?l)' ?(?:ha|hanno|aveva|avevano|ho|abbiamo|avevo|avevamo|hai|avete)\b|"
                             r"\b(?:c'e|c'era|ci sta|sta|stava|e|era|sono|erano|dovrebbe essere|dev'essere|sara) (?:gia |tutto )?(?:(?:scritt|segnat|salvat|mess|indicat|riportat)[oaie] )?(?:nel|nella|nelle|nei|sul|sulla|sulle|sui|su|in)\b")
_NELLE_SUE_COSE = re.compile(r"\b(?:nel|nella|nelle|nei|sul|sulla|sulle|sui|su|in|per|via|tramite) (?:(?:mi[oa]|nostr[oa]|su[oa]|tu[oa]|una?|quell?[oa]?|quest[oa]) )?(?:grupp[oi]|chat|(?:e-?)?mail|posta|messaggi\w{0,3}|sms|note|calendario|agenda|file|foglio|whatsapp|telegram|signal|messenger|instagram|document[oi]|circolar[ei]|registro|diario|vocal[ei]|rubrica)\b")


# «A che punto sono le altre chat?», «la chat Ricette ha finito?»: sono le sue chat con Jack, e si leggono li' (altre_chat.py). Quelle di WhatsApp e i chatbot no.
_LE_ALTRE_CHAT = re.compile(r"\b(?:altr[ae]|tutte le|le|la|una|nella|nelle|dalla|dalle|della|delle|alla|alle|quell[ae]|mi[ae]|quali|che|other|my) (?:altr[ae] |mi[ae] |quattro |tre |due |other )?(?:chat|conversazion[ei])\b(?!\s?-?(?:bot|gpt|di gruppo|(?:piu|meno|miglior\w*|gratis|gratuit\w|sicur\w|per|con)\b))")
_CHAT_DI_ALTRI = re.compile(r"\b(?:whatsapp|telegram|instagram|messenger|teams|discord|twitch|signal|slack|facebook|tiktok|snapchat|online|on line|erotic\w*|anonim\w+|app|sito|siti|incontri|dating)\b")


# «Fammi un foglio Excel con la ditta, il prezzo senza IVA e la scadenza»: sono le colonne di un foglio suo. L'app cercava «la ditta, il prezzo senza IVA e la scadenza 2026» (30/12/2026). «Coi prezzi delle spiagge del Salento» si cerca.
_COLONNA = (r"(?:(?:il|lo|la|i|gli|le|un|una) |l')?(?:nom[ei]|cognom[ei]|ditt[ae]|aziend[ae]|fornitor[ei]|client[ei]|articol[oi]|prodott[oi]|codic[ei]|prezz[oi]|import[oi]|cost[oi]|total[ei]|quantita|scadenz[ae]|dat[ae]|telefon[oi]|"
            r"numer[oi]|e-?mail|indirizz[oi]|not[ae]|iva|or[ae]|orari[o]?|giorn[oi]|descrizion[ei]|categori[ae]|stato|eta|ruol[oi]|firm[ae])"
            r"(?: (?:(?:senza|con|piu) iva|iva (?:inclusa|esclusa)|unitari[oa]|total[ei]|nett[oi]|lord[oi]|in euro|di (?:scadenza|nascita|consegna|acquisto|inizio|fine|telefono|ordine)))?")
_SOLO_COLONNE = re.compile(r"^(?:\w{1,12} ){0,3}(?:fammi|fai|crea\w{0,3}|prepara\w{0,3}|scrivi\w{0,3}|genera\w{0,3}|vorrei|voglio|serve) (?:un|una) (?:\w{1,12} )?(?:file|foglio|tabella|elenco|documento|modulo|scheda|registro|lista)(?: di)?(?: (?:excel|word|calcolo|google))?"
                           rf" (?:con|dove (?:scrivo|metto|segno)|per segnare)(?: le colonne| colonne| i campi)? {_COLONNA}(?:(?: e| ed)? {_COLONNA}){{1,12}}(?: per favore| grazie)?$")


def cerca_e_scrive(domanda) -> bool:
    """«Trova un ristorante a Monopoli e scrivi un messaggio per prenotare»: due cose, e la prima va cercata."""
    return isinstance(domanda, str) and len(domanda) <= 600 and bool(_COMINCIA_CERCANDO.match(domanda)) and len((corta := _E_POI_SCRIVI.sub("", domanda)).split()) > 3 and corta != domanda


def solo_colonne(domanda) -> bool:
    """Vuole un foglio, e dice soltanto come si chiamano le colonne."""
    return isinstance(domanda, str) and len(domanda) <= 400 and bool(_SOLO_COLONNE.match(" ".join(re.sub(r"[^\w'’-]+", " ", _piatto(domanda)).replace("’", "'").split())))


def sta_nelle_sue_cose(domanda) -> bool:
    """Quello che chiede gliel'hanno gia' scritto, o se l'e' segnato: lo dice nella frase accanto alla domanda."""
    from . import solo_la_cosa   # qui: si appoggia a conoscenti, come questo
    if not isinstance(domanda, str) or len(domanda) > 600:
        return False
    if _LE_ALTRE_CHAT.search(p := _piatto(domanda)) and not _CHAT_DI_ALTRI.search(p):
        return True
    pezzi = [p for p in re.split(r"[,;:.!?\n]+", _piatto(domanda)) if p.strip()]
    accanto = [_piatto(solo_la_cosa.divisa(domanda).racconto), *(pezzi if len(pezzi) > 1 else ())]
    return any(_STA_SCRITTO_LI.search(p) and (_NELLE_SUE_COSE.search(p) or _TRA_PERSONE.search(_SULL_APP.sub(" ", p))) for p in accanto)


def domanda_da_cercare(domanda, history=()) -> bool:
    """Una domanda su qualcosa del mondo (non un'azione, non su Jack, non sulle cose dell'utente): se Jack non sa rispondere,
    prima di dirlo deve cercare."""
    if not isinstance(domanda, str):
        return False
    dettata = con_la_virgola(domanda) != domanda
    domanda = con_la_virgola(domanda)
    piatto = _piatto(domanda)
    from . import solo_la_cosa   # qui: si appoggia a conoscenti, come questo
    if si_accusa(piatto) or sta_nelle_sue_cose(domanda) or solo_la_cosa.delle_sue_cose(domanda) and not lo_chiede_lui(domanda):   # «picchio mio figlio quando mi arrabbio, …»: a chi lo confessa risponde l'AI
        return False
    if len(domanda) <= 2 * LUNGA and (dettata or _fuori(domanda, piatto)):
        # «Mio figlio è autistico, che centri ci sono a Bari?»: il racconto e' suo, la domanda e' sul mondo. «Il mio capo mi ha urlato, come gli rispondo?» e' tutta sua (30/12/2026).
        d = _in_due(domanda)
        if (d.racconto or d.dove) and (dettata or d.dove or solo_la_cosa._IN_UN_POSTO.search(d.domanda) or _tipo(d.intera, _piatto(d.intera))):
            domanda = d.intera
            piatto = _piatto(domanda)
    if _fuori(domanda, piatto) or not _DOMANDA_VERA.search(piatto) or _segue_una_sua(piatto, history):
        return False
    return bool(_tipo(domanda, piatto)) or not _A_JACK.search(piatto)


def ricerca_di_riserva(domanda, history=(), adesso: datetime | None = None) -> Ricerca | None:
    """Dopo un «non lo so»: cosa cercare, se la domanda si capisce da sola anche fuori dai tipi conosciuti."""
    from . import solo_la_cosa   # come sopra
    domanda = solo_la_cosa.col_suo_nome(con_la_virgola(domanda)) if isinstance(domanda, str) else domanda
    if isinstance(domanda, str) and len(domanda) <= 300 and not solo_la_cosa.divisa(domanda).racconto and (d := _in_due(domanda)).racconto and domanda_da_cercare(domanda, history):   # quello che ha raccontato esce in due parole, o non esce
        sola = con_quello_di_prima(d.domanda, [{"role": "user", "content": d.racconto}])
        domanda = sola if sola != d.domanda else d.con_l_argomento(d.intera)
    trovata = cosa_cercare(domanda, history, adesso)
    if not trovata and domanda_da_cercare(domanda, history) and (intera := con_quello_di_prima(domanda, history)) != domanda:
        return Ricerca(_pulita(intera)[:_QUERY])
    if trovata or not domanda_da_cercare(domanda, history) or _SEGUITO.search(_piatto(domanda)):
        return trovata
    return Ricerca(_pulita(domanda)[:_QUERY]) if _si_capisce(_piatto(domanda)) else None
