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

from . import conoscenti, tempo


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
        r"\btass[oi] (?:di interesse |d'interesse )?(?:dei mutui|sui mutui|(?:della )?bce|d(?:i |')(?:inflazione|disoccupazione))\b")),
    _Tipo("date", re.compile(_QUANDO + r" (?:non )?(?:\w+ ){0,2}?" + _FA_QUALCOSA + r"|\bwhen (?:is|are|does|do|will)\b"), anno=True),
    _Tipo("cariche", re.compile(
        r"\bchi (?:e|sono|sara) (?:adesso |ora |oggi |attualmente )?(?:il |lo |la |l'|i |gli |le )?(?:nuov\w+ |attual\w+ |prim\w+ )?" + _CARICHE +
        r"|\bchi (?:vince|guida|allena|governa|conduce|presenta)\b|\bwho is the (?:current |new )?(?:president|prime minister|ceo|mayor|king|pope|coach|manager)")),
    _Tipo("risultati", re.compile(
        r"\bcom'? ?e finit[ao]\b|\bcome (?:sono|e) (?:finit|andat)[oaie] (?:la partita|le partite|la gara|il gran premio|il derby|le elezioni|il referendum|il festival)|"
        r"\brisultat[oi] (?:di|del|dell[aeo']|dei|degli|delle)\b(?! ?[\d(])|\bchi (?:ha|hanno) vinto\b(?!.* guerra)|\bchi (?:ha|hanno) segnato\b|^(?:ma |e )?(?:ha|hanno) (?:vinto|perso|pareggiato) |\bclassific[ah]e? (?:di|dell?|dell[aeo']|serie|marcator|general|mondial|piloti)|"
        r"\bquanto (?:ha|hanno) fatto (?:la |il |l')?\w+|\bcapocannonier|\bwho won\b"), giorno=True),
    _Tipo("notizie", re.compile(
        r"\b(?:ultim[aeio]|recent[ei]) (?:notizi|novita|aggiornament|sviluppi)|\bnotizi[ae] (?:di|del|dell[aeo']|dei|su|sul|sull[aeo']|sui|sugli|dal|dall[aeo']|da)\b|"
        r"\bnovita (?:su|sul|sull[aeo']|sui|sugli|in|dal|dall[aeo'])\b|\b(?:cosa|che cosa|che) (?:e successo|sta succedendo|succede|e accaduto|sta accadendo) (?:a|al|all[aeo']|in|con|nel|nell[aeo']|tra|fra|ieri|oggi)\b|"
        r"\bc'e stat[oa] un[ao']? ?\w+ .*\b(?:oggi|ieri|stanotte|stamattina|stasera|poco fa)\b|\b(?:ha|hanno) (?:gia )?(?:annunciat|presentat|confermat)[oaie]\b.*\?|\blatest news\b"),
        giorno=True, recente=True, basta=True),
    _Tipo("in tv", re.compile(r"\b(?:cosa|che cosa|che film|quali film|che programmi) (?:c'e|ci sono|fanno|danno|trasmettono|esc\w+)\b.*\b(?:tv|televisione|cinema|netflix|prime video)\b|"
                              r"\bprogramm[ai] (?:tv|di (?:oggi|stasera|domani) in tv)\b|\bstasera in tv\b"), giorno=True, basta=True),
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
    _Tipo("regole", re.compile(r"(?:^|(?<=\n))(?=.*" + _REGOLE + r")(?=.*" + _CHIEDE_REGOLE + r")|^(?:il |la |i |le |gli |l')?" + _REGOLE + r"\w*(?: \w+'?){1,6}$"), anno=True),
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
    _Tipo("locali", re.compile(
        r"\b(?:consigli\w*|cerc\w+|trov\w+|sugger\w+|miglior[ei]|buon[aoie]?|conosci|vorrei|serve|servirebbe|elenco) (?:\w+ ){0,4}?" + _POSTI + r"\b.*\b(?:a|ad|in|al|vicino a|nei pressi di|zona|centro) \w{3,}")),
]
# «Cerca su internet...»: lo chiede lui, qualunque sia l'argomento.
_CERCA_TU = re.compile(r"\b(?:cerc|ricerc|controll|verific|guard|trov|vedi)\w*\b.*\b(?:su internet|in internet|sul web|online|in rete|su google)\b|"
                       r"\bcerc\w+ (?:informazioni|info|notizie|qualcosa|recensioni|dati) (?:su|sul|sull[aeo']|sui|sugli|di|del|dell[aeo'])\b|\b(?:search|look up)\b.*\b(?:online|web|internet)\b")

# ------------------------------------------------------------------------------------------------ cosa non si cerca
_SALUTO = r"^(?:(?:jack|ciao|ehi|hey|senti|ascolta|scusa\w*|per favore|allora|ok|bene|grazie|buon ?giorno|buona ?sera|perfetto)\b[\s,.!:]*)*"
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
    r"\b(?:mi[oae]|miei|nostr[oaie]|tu[oaei]|tuoi|vostr[oaie]|my|our|your)\b|"
    r"\b(?:quando|a che ora|dove|quant[oaie]|quale|quali|chi|cosa) (?:\w+ ){0,2}?(?:ho|abbiamo|avevo|avevamo|avro|avremo|eravamo|siamo|sono andat|ero)\b|"
    r"\bappuntament|\briunion|\bcompleann|\bonomastic|\banniversari|\bpromemori|\bcalendari|\bagenda\b|\bmail\b|\bemail\b|\bmessaggi|\bclient[ei]\b|\bfattur|\bpreventiv|\bmagazzin|"
    r"\bcolleg[ah]|\bpacc[oh]\b|\bfidanzat|\bcolloqui|\binterrogazion|\bcompito\b|\bcompiti\b|\besam[ei] (?!di stato|di maturita|di abilitazione|di ammissione|d'avvocato|per la patente)|"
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
_SULL_APP = re.compile(r"\b(?:notizi[ae]|novita|aggiornament[oi]|recension[ei]|informazioni|opinioni) (?:su|sul|da) " + _MESSAGGERIE)
_ALTRI_STRUMENTI = re.compile(  # meteo, borsa e cambi, ora: hanno uno strumento piu' preciso di una pagina web
    r"\bmeteo\b|\bche tempo (?:fa|fara)|\bpiov|\bpiogg|\bnevic|\bneve\b|\btemperatur|\bquanti gradi|\bprevisioni\b|\bweather\b|\brain\b|"
    r"\bbitcoin|\bbtc\b|\bethereum|\bcripto|\bcrypto|\bazion[ei] (?:di|del|dell[aeo'])|\bun'azione\b|\bin borsa\b|\bborsa\b|\betf\b|\bcambio (?:euro|dollar|valut)|"
    r"\bin (?:dollari|sterline|yen|franchi)\b|\bprezzo dell'oro\b|\bquotazion|(?<!\ba )\bche or[ae] (?:e|sono)\b|\bche giorno (?:della settimana|e oggi|e domani|era|siamo)\b")
# Su Jack stesso (piani, prezzi, novita', impostazioni) risponde Jack, non il web. Jack Nicholson invece si cerca.
_SU_JACK = re.compile(r"\bjack\b(?! (?!(?:team|code|plus|pro|max|gratis|sa|puo|fa|ha|costa|non|che|per|ai|app|con|su|di|in|a|e|mi|ti|si|al|da)\b)\w{3,})|"
                      r"\b(?:quest'? ?app|(?:nell|dell|sull)'app)\b|\b(?:pian[oi]|abbonament[oi]|versione) (?:a )?(?:gratis|gratuit\w|plus|pro|max|team|ultra)\b|"
                      r"\bcost\w+ (?:il |la )?(?:plus|pro|max|team|premium)\b|\bcrediti\b|\bconnettor|\bimpostazion")
_SENZA_POSTO = re.compile(r"\bvicin[oaie] (?:a me|a noi|a casa|qui|a qui)\b|\bqui (?:vicino|intorno|in zona)\b|\bin zona\b|\bnei dintorni\b|\bda queste parti\b|\bpiu vicin[oaie]\b|\bnear me\b|"
                          r"\ba quest'ora\b")
_DATI_PERSONALI = re.compile(r"(?i)[\w.+-]+@[\w-]+\.\w|(?<!\w)(?:\+?\d[\s./-]?){9,}(?!\w)|\b[A-Z]{2}\d{2}[A-Z0-9]{11,}\b|\b[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]\b")
_MISURA = re.compile(r"\d+(?:[.,]\d+)*\s*(?:€|euro\b|km\b|kg\b|grammi\b|g\b|litri\b|l\b|metri\b|m\b|cm\b|minuti\b|ore\b|h\b|%|persone\b|giorni\b|mesi\b)|€\s*\d")
_NUMERO = re.compile(r"(?<![\w.,])\d+(?:[.,:]\d+)*")
_DATA = re.compile(r"\b(?:19|20)\d\d\b|\b\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?\b|\b\d{1,2}(?:°|º)? (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b|"
                   r"\b(?:under|over|serie|gta|legge|modello|art\.?|articolo|numero|linea|euro) \d+\b")
_PROBLEMA = re.compile(r"\bse\b|\bdoppio\b|\btriplo\b|\bmeta\b|\binsieme\b|\bpercentuale\b|\bogni\b|\bal giorno\b|\bal mese\b|\bciascun|\bl'uno\b|\bl'una\b|\ba testa\b|\bscont|\bin tutto\b|\btotale\b|\brimang|\brest[ao]\b|\bquanto fa\b|\d ?(?:su|x|per|diviso|\+|-|\*|/) ?\d")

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
_RIMANDA = re.compile(r"\bquell[oaie]\b|\bquel\b|\bquest[oaie]\b(?! (?:weekend|fine|settimana|mese|sera|mattina|notte|pomeriggio|estate|inverno|primavera|autunno|anno|periodo|"
                      r"stagione|natale|capodanno|pasqua|ponte|sabato|domenica|luned|marted|mercoled|gioved|venerd|ann))|\blo stesso\b|\bla stessa\b|\bgli altri\b|\bl'altr[oa]\b|\bentrambi\b|\ball it\b|\bit\b")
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


def _pulita(testo: str) -> str:
    """La domanda senza «ciao Jack, mi sai dire per favore»: ai motori quelle parole tolgono spazio alle altre."""
    t = conoscenti.senza_chi_lo_dice(" ".join(testo.replace("’", "'").split()))
    t = re.sub(r"(?i)^(?:(?:jack|ciao|ehi|hey|senti|ascolta|scusa\w*|per favore|allora|ok|grazie|buon ?giorno|buona ?sera)\b[\s,.!:]*)+", "", t) or t
    t = re.sub(r"(?i)^(?:(?:mi |ci )?(?:sai|sapresti|puoi|potresti|riesci a|vorrei|volevo) ?(?:dir(?:e|mi)|saper(?:e)?|controllare|vedere|verificare|trovar(?:e|mi)|cercar(?:e|mi))\b|dimmi|"
               r"fammi sapere|(?:cerca|cercami|controlla|verifica|guarda|trova|trovami|fai una ricerca) (?:un attimo |un po' )?(?:su internet|in internet|sul web|online|in rete|su google))[\s,:]*", "", t) or t
    t = re.sub(r"(?i)^(?:cerca(?:mi)?|trova(?:mi)?|dammi|mostrami|elencami|fammi vedere|voglio sapere) (?:il |lo |la |i |gli |le |l'|un po' di )?(?=\w{3})", "", t) or t
    t = re.sub(r"(?i)[\s,]*\b(?:per favore|grazie(?: mille)?|per piacere|su internet|sul web|su google|jack)\b[\s!.?]*$", "", t) or t
    t = re.sub(r"\s*[?!.…]+(?=\s|$)", "", t).strip(" ,;:")
    return t


def _con_le_date(testo: str, adesso: datetime) -> str:
    def data(giorni: int) -> str:
        g = adesso + timedelta(days=giorni)
        return f"{g.day} {_MESI[g.month - 1]} {g.year}"
    for parole, giorni in ((r"dopodomani", 2), (r"domani(?: sera| mattina| pomeriggio)?", 1), (r"ieri(?: sera| notte| mattina| pomeriggio)?", -1),
                           (r"oggi|stasera|stamattina|stanotte|questa sera", 0)):
        testo = re.sub(rf"(?i)\b(?:{parole})\b", data(giorni), testo)
    return testo


_MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")


# Cose che ogni anno cadono nei primi mesi: chieste a novembre o dicembre, sono quelle dell'anno dopo.
_A_INIZIO_ANNO = re.compile(r"\bsald[io]\b(?! imu)|\bbefana\b|\bepifania\b|\bcarnevale\b|\bpasqu|\bquaresima\b|\bsanremo\b|\briapr\w+ (?:\w+ )?scuol|\brientro a scuola\b|\biscrizion\w+ (?:\w+ )?scuol|"
                            r"\bprimavera\b|\bestat|\bestiv|\b730\b|\bdichiarazione dei redditi\b|\bmaturita\b|\bferragosto\b")


def _anno(piatto: str, adesso: datetime) -> int:
    """L'anno da scrivere accanto alla domanda. «Quando riaprono le scuole a gennaio?», chiesto a dicembre, e' l'anno dopo."""
    mesi = [i + 1 for i, m in enumerate(_MESI) if re.search(rf"\b{m}\b", piatto)]
    dopo = ("anno prossimo" in piatto or "prossimo anno" in piatto or bool(mesi and max(mesi) < adesso.month - 1)
            or bool(not mesi and adesso.month >= 11 and _A_INIZIO_ANNO.search(piatto)))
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


def _tipo(testo: str, piatto: str) -> _Tipo | None:
    chiede = "?" in testo
    return next((t for t in _TIPI if (chiede or not t.chiede) and t.regola.search(piatto)), None)


def _fuori(testo: str, piatto: str) -> bool:
    """Le frasi su cui l'app non decide: lunghe, con dati personali o link, lavori di altro tipo, conti, cose dell'utente."""
    if not 6 <= len(piatto) <= LUNGA or testo.strip().count("\n") > 1 or "```" in testo or "http" in piatto or "www." in piatto:
        return True
    if _DATI_PERSONALI.search(testo) or any(_ALTRO_LAVORO.search(f) for f in re.split(r"[?!.;\n]+\s*", piatto)) or _SUE.search(piatto) or _ALTRI_STRUMENTI.search(piatto) or _SENZA_POSTO.search(piatto):
        return True
    if _TRA_PERSONE.search(_SULL_APP.sub(" ", piatto)) or conoscenti.parla_di_loro(piatto):
        return True
    if _SU_JACK.search(re.sub(r"\s*,\s*jack\b[\s?!.]*$", "", re.sub(_SALUTO, "", piatto))):
        return True
    if any(len(resto.strip()) > 80 for resto in re.split(r"[?:\n]", testo.strip(), maxsplit=1)[1:]):
        return True   # la richiesta e poi un testo incollato: le risposte sono li' dentro
    numeri = len(_NUMERO.findall(_DATA.sub(" ", piatto)))
    return len(_MISURA.findall(piatto)) >= 2 or numeri >= 3 or bool(numeri and _PROBLEMA.search(piatto))


def lo_chiede_lui(domanda) -> bool:
    """«Cerca su internet…»: l'ha chiesto con parole sue."""
    return isinstance(domanda, str) and bool(_CERCA_TU.search(_piatto(domanda)))


def cose_sue(domanda) -> bool:
    """Parla dei fatti dell'utente o di chi conosce, o e' un testo lungo: senza che lo chieda lui non si manda a un motore di ricerca."""
    if not isinstance(domanda, str) or len(domanda) > 2 * LUNGA:
        return isinstance(domanda, str)
    piatto = _piatto(domanda)
    return bool(not _CERCA_TU.search(piatto) and (_SUE.search(piatto) or _TRA_PERSONE.search(_SULL_APP.sub(" ", piatto)) or _DATI_PERSONALI.search(domanda)
                                                  or conoscenti.parla_di_loro(piatto)))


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


def _da_sola(testo: str, adesso: datetime) -> Ricerca | None:
    piatto = _piatto(testo)
    if _fuori(testo, piatto) or _SUO_ORARIO.search(piatto) and _A_CHE_ORA_IO.search(piatto) and (_UN_ORA.search(piatto) or not _UN_GIORNO.search(piatto)) and tempo.fatti(testo, adesso):
        return None
    lo_chiede = bool(_CERCA_TU.search(piatto))
    if _del_comune(testo, piatto):
        in_piu = "" if _ORDINANZA.search(piatto) else " calendario raccolta rifiuti" if _RIFIUTI.search(piatto) else " ordinanza comune"
        return Ricerca(_pulita(testo)[:_QUERY - 25] + in_piu, False, True)
    tipo = _tipo(testo, piatto)
    if not (tipo or lo_chiede) or not (_si_capisce(piatto) or tipo and tipo.basta):
        return None
    cerca = _pulita(testo)
    if tipo and tipo.giorno:
        cerca = _con_le_date(cerca, adesso)
    if tipo and tipo.anno and not re.search(r"\b(?:19|20)\d\d\b", cerca):
        cerca = f"{cerca[:_QUERY]} {_anno(piatto, adesso)}"
    return Ricerca(cerca[:_QUERY + 5].strip(), bool(tipo and tipo.recente), not tipo or tipo.cambia)


# «E quella di Arezzo?», «e a Savona?», «e Potenza?»: il nome nuovo prende il posto di quello di prima. Con tutti e due nella
# ricerca uscivano anche le pagine dell'altro (22/12/2026).
_PREP = r"(?:d(?:i|el|ella|ello|ei|egli|elle)|d?a|ad|d?a(?:l|lla|llo|i|gli|lle)|in|ne(?:l|lla|llo|i|gli|lle)|su(?:l|lla|llo|i|gli|lle)?|per) |(?:dell|all|nell|dall|sull)'"
_PAROLA = r"[A-ZÀ-Ý][\w'-]*"
_NOME = rf"{_PAROLA}(?: (?:(?:di|del|dei|della|sul|in) )?{_PAROLA})*"   # «Forte dei Marmi»
_POSTO = ("di ", "a ", "ad ", "in ")
_ALTRO_NOME = re.compile(rf"^(?:quell[oaie] )?(?P<prep>{_PREP})?(?P<nome>{_NOME})$")
_GIORNO = re.compile(r"(?i)^(?:natale|vigilia|santo stefano|capodanno|befana|epifania|carnevale|pasqu\w+|ferragosto|halloween|ognissanti|immacolata|luned|marted|mercoled|gioved|venerd|sabato|"
                     r"domenica|estate|inverno|primavera|autunno|" + "|".join(_MESI) + ")")


def _famiglia(prep: str) -> str:
    """«della», «dell'» e «di» sono la stessa preposizione; cosi' «al» e «a», «nel» e «in»."""
    return "di" if prep[:2] in ("di", "de") else "in" if prep[0] in "in" else prep[:2] if prep[0] in "dsp" else "a"


def _al_suo_posto(prima: str, adesso: str) -> str:
    """La ricerca di prima col nome nuovo al posto del vecchio, o '' se non e' chiaro quale cambiare: allora si mettono in fila."""
    if (anno := re.fullmatch(r"(?i)(?:(?:nel|del|in|quello del|quella del) )?((?:19|20)\d\d)", adesso)) and len(re.findall(r"\b(?:19|20)\d\d\b", prima)) == 1:
        return re.sub(r"\b(?:19|20)\d\d\b", anno[1], prima)   # «chi ha vinto Sanremo nel 2010?» «e nel 2011?»
    nuovo = _ALTRO_NOME.match(adesso)
    if not nuovo or _GIORNO.match(nuovo["nome"]):
        return ""
    prep = nuovo["prep"]
    trovati = [[v for v in re.finditer(rf"(?<!\w)(?P<prep>{_PREP})?(?P<nome>{nome})", prima) if v.start() and not _GIORNO.match(v["nome"])]
               for nome in (_NOME, rf"{_PAROLA}(?: {_PAROLA})*")]   # i nomi interi, poi «Pinacoteca di Brera» in due pezzi
    if prep:   # «e a Savona?» prende il posto di «a Genova»; se no «del Milan» quello di «della Juve»; se no «a Savona» quello di «di Genova»
        regole = (lambda p: p == prep, lambda p: _famiglia(p) == _famiglia(prep), lambda p: p in _POSTO and prep in _POSTO)
        scelti = next((s for regola in regole for vecchi in trovati if (s := [v for v in vecchi if v["prep"] and regola(v["prep"])])), [])
    else:
        scelti = trovati[0] if len(trovati[0]) == 1 and not re.search(r"(?i)\bvin(?:to|ce|se)\b", prima) else []
    if not scelti:
        return ""
    v = scelti[-1]
    return prima[:v.start("prep") if prep else v.start("nome")] + (prep or "") + nuovo["nome"] + prima[v.end():]


def _ricerca_di_prima(history, adesso: datetime, passi: int) -> Ricerca | None:
    """Cosa si cercava col messaggio di prima dell'utente, anche se pure quello continuava un altro."""
    storia = list(history or ())
    for i in range(len(storia) - 1, -1, -1):
        if storia[i].get("role") == "user" and isinstance(storia[i].get("content"), str):
            return cosa_cercare(storia[i]["content"], storia[:i] if passi else (), adesso, passi - 1)
    return None


def cosa_cercare(domanda, history=(), adesso: datetime | None = None, passi: int = 4) -> Ricerca | None:
    """Cosa cercare prima di rispondere, o None se decide l'AI. adesso: l'ora di chi scrive («domani» diventa una data)."""
    if not isinstance(domanda, str) or not domanda.strip() or len(domanda) <= LUNGA and _segue_una_sua(_piatto(domanda), history):
        return None
    if len(domanda) > 20 * LUNGA:   # un testo incollato: decide l'AI (vedi _fuori), senza nemmeno leggerlo tutto
        return None
    adesso = adesso or datetime.now()
    trovata = _da_sola(domanda, adesso)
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
    return Ricerca((_al_suo_posto(prima.testo, seguito) or f"{prima.testo[:_QUERY - 60]} {seguito}")[:_QUERY + 5], prima.recente, True)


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
_DOMANDA_VERA = re.compile(r"\?|" + _SALUTO + r"(?:(?:mi |ci )?(?:sai|sapresti|puoi|potresti) (?:dir\w+ )?|dimmi )?(?:chi|cosa|che|quando|quant[oaie]|qual[ei]?|dove|dov'e|in che|a che|da quando|ogni quanto|c'e|ci sono|e vero|"
                           r"come si|com'e|what|when|who|where|how)\b")
_A_JACK = re.compile(r"\b(?:sei|hai|puoi|sai|riesci|vuoi|potresti|pensi|preferisci|credi|ti)\b|\bsono (?:trist|stanc|felic|preoccupat|solo|sola|in ansia)")


def rinuncia(risposta) -> bool:
    """La risposta dice di non sapere, o manda l'utente a guardare altrove (nelle prime righe: in fondo a una risposta buona
    «controlla sul sito ufficiale» e' un consiglio giusto)."""
    if not isinstance(risposta, str) or not risposta.strip():
        return False
    testo = _piatto(risposta)
    inizio = testo[:350] if len(testo) > 500 else testo
    return bool(_NON_LO_SO.search(inizio)) and not _NON_DA_QUI.search(inizio)


def domanda_da_cercare(domanda, history=()) -> bool:
    """Una domanda su qualcosa del mondo (non un'azione, non su Jack, non sulle cose dell'utente): se Jack non sa rispondere,
    prima di dirlo deve cercare."""
    if not isinstance(domanda, str):
        return False
    piatto = _piatto(domanda)
    if _fuori(domanda, piatto) or not _DOMANDA_VERA.search(piatto) or _segue_una_sua(piatto, history):
        return False
    return bool(_tipo(domanda, piatto)) or not _A_JACK.search(piatto)


def ricerca_di_riserva(domanda, history=(), adesso: datetime | None = None) -> Ricerca | None:
    """Dopo un «non lo so»: cosa cercare, se la domanda si capisce da sola anche fuori dai tipi conosciuti."""
    trovata = cosa_cercare(domanda, history, adesso)
    if trovata or not domanda_da_cercare(domanda, history) or _SEGUITO.search(_piatto(domanda)):
        return trovata
    return Ricerca(_pulita(domanda)[:_QUERY]) if _si_capisce(_piatto(domanda)) else None
