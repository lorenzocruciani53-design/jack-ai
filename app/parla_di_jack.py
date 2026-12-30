"""«Non riesco a entrare in Jack» parla di Jack; «Jack, come si toglie la ruggine?» lo chiama e basta (24/12/2026).

A una domanda su Jack rispondono la sua guida e le novita' (istruzioni.guida_jack), non le schede del manuale: «il codice di Jack e' scaduto» riceveva quelle dello SPID e
dell'account Google. A chi lo chiama per nome la guida non serve: «usa SOLO questo» toglieva posto e forza alla scheda giusta. Nel dubbio, tutt'e due."""
import re

from . import campi

_JACK = re.compile(r"\bjack\b")
# Un attore, lo spinotto delle cuffie, il cane: non e' lui.
_UN_ALTRO = re.compile(r"^ (?:russel\w*|nicholson|daniel\w*|london|sparrow|kerouac|black|white|frusciante|skellington|dawson|bauer|torrance|reacher|ryan|frost|lo squartatore|e il fagiolo|dorsey|ma(?: di alibaba\b| fondator\w*|(?= ?(?:[?!.]|$)))|"
                       r"audio|stereo|mono|femmina|maschio|delle cuffie|per (?:le )?cuffie|da \d|\d)")
_UNA_COSA = re.compile(r"(?:^|[ '])(?:il|un|al|del|dal|sul|nel|col|i|due|cavo|cavetto|presa|spina|spinotto|adattatore|connettore|ingresso|uscita|signor|mister|zio|nonno|amico|fratello|cugino|figlio|nipote|marito|si chiama|chiamato|chiamare)$")
_UN_ANIMALE = re.compile(r"\b(?:cagnolin\w+|cucciol\w+|(?:mio|nostro|il|un) (?:cane|gatto|gattino|micio)|crocc(?:hette|antini)|veterinari\w|guinzaglio|pulci|zecche|vermifugo)\b")
_COL_SUO_NOME = re.compile(r"^ (?:team|code|plus|pro|max|gratis|gratuito|premium)\b")
# «Jack non funziona il riscaldamento»: chi non funziona viene dopo. «Jack non funziona con la posta»: e' lui.
_UNO = r"(?:il|lo|la|i|gli|le|un|una|uno|mio|mia|questo|questa)\b|(?:l|un|quest)'"
_POI_ALTRO = (r"(?! (?:(?!(?:con|da|su|in|per|a|di|sul|sulla|nel|nella|dal|dalla|al|alla|quando|se|tutt[oa]|ma|e|o)\b)\w+ )?"
              rf"(?:{_UNO})(?! ?(?:sera|notte|mattina|pomeriggio|giorno|settimana|volta|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|tempo)\b))")
# «Jack mi chiede il padrone di casa due mesi in anticipo», «jack mi ha detto il medico»: parla qualcun altro.
_ALTRI = (r"(?:(?:il|lo|la|i|gli|le|un|una|mio|mia|miei|mie|nostr\w|quell\w)\s|l'|un'|quell'){1,2}(?:\w+ )?(?:padron|propriet|capo|datore|titolare|responsabil|dottor|medic|pediatr|dentist|farmacist|infermier|ospedal|prof|maestr|scuola|"
          r"banca|poste|inps|comune|agenzia|assicuraz|compagni|aziend|ditta|gestor|operator|fornitor|corrier|vicin|amministrator|condomini|inquilin|idraulic|elettricist|meccanic|murator|tecnic|avvocat|notaio|"
          r"commercialist|client|colleg[ah]|amic|figli|mogli|marit|mamma|madre|padre|papa|nonn|zi[oa]\b|suocer|cognat|fratell|sorell|ragazz|fidanzat|compagn|vigil|carabinier|polizi|palestr|hotel|alberg|ristorant|negozi|"
          r"televisor|tv\b|decoder|forno|frigo|lavatric|lavastovigli|caldai|macchin|automobil|navigator|termostat|contator|venditor|commess|signor|tip[oa]\b|giudic|president|segretari|postin|caf\b|patronat|asl\b|dottoress|veterinari|parrucchier|estetist|allenator|istruttor)")
_DETTO = rf"(?!.{{0,14}}\b{_ALTRI})"
_LO_USA = re.compile(
    r"(?:^|[\s(«\"'])(?:(?<!dai )su|di|in|con|da|a|ad|dentro|tra|fra|contro|senza|per|app|applicazione|account|profilo|abbonamento|assistente|programma|password|codic[ei]|versione|(?:il|un|al|del|col|quale|che|questo) piano|(?<!in )chat|chi e|cos'e|cosa e|che cos'e)$")
_FA_CON_LUI = re.compile(
    r"(?:^|[\s(«\"'])(?:us(?:o|a|i|are|ando|ato|avo|iamo|arlo)|apr(?:o|e|ire|endo)|aperto|chiu(?:do|de|dere|so)|(?:ri)?scaric(?:o|a|are|ato)|(?:dis|re)?install(?:o|a|are|ato)|aggiorn(?:o|a|are|ato)|(?:s|ri)?colleg(?:o|a|are|ato)|"
    r"cancell(?:o|a|are|ato)|elimin(?:o|a|are|ato)|togli(?:ere|amo)|tolgo|disd(?:ire|ico|etto|ice|icessi)|pag(?:o|a|are|ato|ando)|avere|prov(?:o|are|ato)|(?:dis)?attiv(?:o|a|are|ato)|speg(?:nere|ne)|spe(?:ngo|nto)|spost(?:are|ato)|"
    r"impost(?:o|a|are)|configur(?:o|a|are)|fare? (?:partire|funzionare|parlare|tacere|smettere)|esiste|c'e|trovo|raccoglie|"
    r"(?:come|quando|se|cosa|quanto|dove|perche) (?:non )?(?:mi |ti |ci |si )?(?:parla|risponde|funziona|scrive|lavora|dice|legge|costa|consuma|sente|ricorda|chiama|salva|tiene|vuole|fa|usa|vede)|(?:permessi|dati|autorizzazioni) (?:vuole|usa|chiede))$")
# «Si e' piantato Jack», «non si apre jack»: solo se la frase comincia da qui. In «il forno non si accende jack» no.
_NON_VA = re.compile(r"(?:^|[,.;:?!] ?|(?:^| )(?:che|perche|come mai|se|quando|ma|e|oggi|ieri|adesso|ora) )(?:non )?(?:mi )?(?:si )?(?:e )?(?:piantato|bloccato|impallato|chiuso|spento|scollegato|disconnesso|incantato|sparito|"
                     r"funziona|risponde|parte|va|apre|blocca|chiude|sente|collega|connette|carica|avvia)(?: piu| bene)?$")
_UNA_ALTRA = re.compile(rf" (?:{_UNO}|\w+[aei]re\b)")
# Fa qualcosa lui: solo dove comincia un pezzo di frase. In «l'ascensore jack e' fermo» chi e' fermo viene prima.
_COMINCIA = re.compile(r"(?:^|[,.;:?!()«\"-] ?|(?:^|[ '])(?:che|se|quando|perche|come mai|ma|e|o|allora|ciao|scusa\w{0,2}|senti|oggi|ieri|stamattina|stasera|stanotte|adesso|ora|sempre|anche|aiuto|solo|invece|pure|sera|notte|giorno|settimana|"
                       r"aggiornamento|infatti|quindi|poi|purtroppo)|(?:^| )(?:da|sul|nel|dal|al|col|sulla|nella) (?:mio |mia |nuovo |nuova )?\w+(?: (?:nuovo|nuova|vecchio|vecchia|sera|mattina|notte|fisso|portatile))?|(?:^| )(?:se|quando|appena|dopo che|una volta che) [^,.?!]{3,30})$")
_FA_JACK = r"(?:ri|dis|s|ri)?(?:legger|veder|sentir|ascoltar|scriver|mandar|chiamar|svegliar|accender|spegner|aprir|collegar|entrar|ricordar|cancellar|salvar|parlar|risponder|controllar|avvisar|registrar|disegnar)\w*\b"
_LO_FA_LUI = re.compile(
    rf"^(?: (?:sul|su|nel|dal|col) (?:mio |nuovo )?\w+)? (?:(?:non )?(?:mi|ti|ci|vi|lo|la|li|le|gli|ne|me l[oa]|ce l[oa]|si) |non |(?:dove|come|quando|quanto|perche|cosa|ogni quanto) (?:(?:mi|si) )?)(?:(?:dice|chiede|scrive|legge|vede|sente|manda|avvisa|chiama|sveglia|riconosce|accetta|mostra|"
    rf"segna|tiene|conserva|salva|capisce|ricorda|dimentica|parla|trova|cancella|invia|spedisce|registra|ascolta|traduce|fa (?:ancora |sempre |solo |piu )?(?:vedere|sentire|pagare|entrare|uscire|scrivere|mandare)|"
    rf"ha (?:mai |piu |gia |ancora )?(?:dett|chiest|mandat|scritt|lett|sentit|vist|chiamat|svegliat|avvisat|salvat|cancellat|scalat|addebitat|fatto (?:usc|pag|entr|suon|ved|sent|scriv|parl|perd|aspett|acced|arriv)|chius|buttat|disconness|rispost|riconosciut|dimenticat|capit|dato (?:errore|un errore)))\w*{_DETTO}|"
    rf"e (?:servito|piaciuto|utile|stato utile)\b{_POI_ALTRO}|(?:blocca|chiude|impalla|pianta|apre|spegne|scollega|disconnette|riavvia|aggiorna|carica|incanta|accende|collega|avvia|funziona|risponde|suona|parte|va|smette)\b{_POI_ALTRO})|"
    rf"^ (?:(?:legge|vede|scrive|sente|capisce|traduce|riconosce|tiene|dice|chiede|conserva(?! di\b)|memorizza|salva|registra|ascolta)\b{_DETTO}|(?:risponde|chiude|funziona|risulta|costa|consuma|occupa|esiste|smette)\b(?! \w+ \w+[aei]re\b){_POI_ALTRO}|"
    r"continua a \w+r(?:si|mi|ci|e)\b|(?:resta|rimane) (?:\w+ )?(?:bianc|bloccat|ferm|apert|acces|ner[oa]|mut[oa]|collegat|in sottofondo|in attesa)|"
    r"va (?:lent\w+|piano|a scatti|giu|in errore|in crash|in tilt|storto|scaricato|tenuto|aggiornato|(?:anche |pure )?(?:senza (?:internet|rete|connessione|wi-?fi|campo)|offline|su (?:android|iphone|mac|windows|pc|tablet)))\b|"
    r"fa (?:anche|errori|tutto|fatica|solo)\b|ha (?:smesso|perso|cancellato|sbagliato|accesso|dimenticato|un limite|un'app|una voce|dei limiti|problemi|funzionato)\b|per funzionare\b|"
    rf"(?:puo|riesce a|sa) (?:anche |davvero |solo |gia )?{_FA_JACK}|"
    rf"(?:sa|si ricorda|ricorda|conosce) (?:di (?:me|noi)|tutto|tutte|dove (?:sono|abito|vivo)|chi sono|le mie|i miei|la mia)\b|e (?:bloccato|lento|sparito|gratis|a pagamento|offline|giu|spento|in inglese|installato|collegato|affidabile|sicuro|gratuito|disponibile|compatibile|"
    rf"down|impallato|scomparso|cambiato|diventato|intelligente|italiano|un'app|un robot|una persona|aggiornato|morto|fermo)\b{_POI_ALTRO})")
# «Non voglio che Jack mi chiami di notte».
_CHE_LUI, _MI_FACCIA = re.compile(r"(?:^| )che$"), re.compile(r" (?:non )?(?:mi|ci) \w+[aei]\b(?<!serve)(?<!servono)(?<!sento)")
# Lo dice parlando con lui, col nome o senza: «quanto costa usarti?», «la tua app», «le chat che ho fatto con te».
_DI_TE = re.compile(
    r"\btua app(?:licazione)?\b|\bchi ti ha (?:creat|fatt|inventat|programmat|sviluppat|costruit)o\b|\bquest'? ?a? app\b|\b(?:mi|quanto) costi\b|\bsei (?:gratis|gratuito|a pagamento)\b|\bche voce hai\b|\bqui dentro\b|\b(?:chat|password|account|abbonamento|codice|impostazioni|crediti) di qui\b|"
    r"\b(?:perche|come mai) (?:oggi |adesso |ora |ogni volta )?(?:ti (?:blocchi|spegni|chiudi|impalli|pianti|scolleghi|disconnetti)|sei (?:cosi |tanto |molto |diventato )?(?:lento|bloccato|offline|spento)|non (?:mi )?(?:rispondi|parti|funzioni|senti))\b|"
    r"\b(?:cosa|quello che|tutto quello che|quanto) (?:ti ricordi|sai|hai memorizzato|ti sei segnato) (?:di|su) (?:me|noi)\b|\bfarti (?:smettere|dimenticare|parlare|funzionare|partire)\b|\bti (?:si )?(?:puo|posso|puoi) (?:mettere|collegare|usare|installare|tenere|spostare|"
    r"impostare|scaricare|spegnere|disattivare)\b|\bquanti (?:messaggi|crediti) (?:mi (?:restano|rimangono)|ho ancora)\b|\bhai (?:un |dei )?limit[ei] (?:di|al|ai|per)\b|(?:^|[,.;:?!] ?|\b(?:jack|tu|ma|e|o|non|mi|ci|che|se|quando|perche|come|dove|quanto|anche|pure|ancora|sempre|bene|meglio) )(?:lavori|funzioni) (?:anche |pure )?(?:senza|quando|su|con|in|se|di notte|offline)\b|"
    r"\b(?:usate|vendete|conservate|leggete|tenete|guardate) (?:i|le|quello)\b (?:\w+ ){0,3}?(?:dati|messaggi|chat|conversazioni|foto|vocali|scrivo)\b|\b(?:cose|messaggi|foto|vocali|dati) che ti (?:scrivo|mando|dico|racconto)\b|\b(?:il|al|del|un|col|dal) piano (?:gratis|gratuito|plus|pro|max|team)\b(?! (?:di|su|per) (?!jack)\w)|\b(?:us|scaric|install|disinstall|aggiorn|colleg|scolleg|disattiv|disdir|abbandon)(?:ar|er|ir|)ti\b|\babbonarmi (?:a te|qui|da te|con te|a questa)\b|"
    r"\b(?:conversazion[ei]|chat|messagg[io]|dat[oi]|account|abbonamento|piano|cronologia|password|promemoria|profilo) (?:\w+ ){0,5}?(?:con te|da te|su di te|qui dentro|qui da te|in quest'app|in questa app|su quest'app|su questa app|di quest'app|di questa app)\b|"
    r"\b(?:mio|questo|un|l'|all'|dall'|nell'|dell')\s?account qui\b|\bnostre (?:conversazioni|chat)\b|"
    r"\b(?:quello|cose|cio|tutto|messaggi|foto|vocali|dati|file) che ti (?:scrivo|dico|mando|racconto|ho (?:scritto|detto|mandato|raccontato))\b.{0,60}?\b(?:conserv|salv|tien|legg|usat|rest[ai]|finisc|cancell|vend|addestr|sicur|privat)\w*|"
    r"\b(?:conserv|salv|tien|legg|cancell|ricord)\w* (?:\w+ ){0,3}?(?:quello|tutto quello|le cose|cio|i messaggi|le foto) che ti (?:scrivo|dico|mando|racconto)\b|"
    r"\bperche non mi (?:fai|lasci) (?:piu )?(?:mandare|scrivere|chiedere|entrare|parlare)\b|\b(?:addebit|rinnov|abbonament)\w* (?:\w+ ){0,3}?(?:da voi|con voi|vostr[oaie])\b|\bvostr[oaie] (?:app|abbonament[oi]|pian[oi]|assistente|chat)\b")
# Lo sta solo chiamando: una virgola accanto, il nome in fondo, o in testa e poi una domanda, un ordine, il fatto suo («jack ho la caldaia che perde»).
_CHIAMATO = re.compile(r"(?:^|[,.;:?!] ?|(?:^| )(?:ciao|ehi|hey|ehila|senti|ascolta|scusa\w{0,2}|grazie|allora|ok|bene|buon ?giorno|buona ?sera|salve|per favore|aiuto|dai|caro|oh|no|si|te|aiutami|dimmi))$")
_E_POI = re.compile(r"^ ?(?:[,.:;!?]|(?:come|quanto|quant[iea]|quando|dove|perche|cosa|che|chi|qual\w*|mi (?:dici|sai|puoi|spieghi|aiuti|fai|dai|consigli|serv\w+|si|sono|hanno|fa|e)|ti|ho|hai|devo|posso|puoi|potresti|sai|vorrei|volevo|sto|sono|abbiamo|dobbiamo|"
                    r"possiamo|il|lo|la|i|gli|le|un|una|uno|in|a|al|per|con|da|dal|se|non (?:so|ho|riesco|trovo|capisco|mi)|dimmi|dammi|fammi|aiutami|spiegami|consigliami|scrivimi|trovami|cercami|secondo|mio|mia|oggi|domani|stasera|ieri|help|aiuto)\b|(?:l|un)')")
_CHI_LO_HA_FATTO = re.compile(r"\b(?:chi|da chi|quando) (?:ha|hanno|e(?: stato)?) (?:creat|fatt|inventat|programmat|sviluppat|costruit|ideat)[oi]$")   # «chi ha creato Jack?»
_IN_FONDO = re.compile(r"(?<!proprio)(?<! solo)(?<! anche)(?<! pure)(?<! e)(?<! o)(?<! fa)(?<! sa)(?<! fare)$")
# Il nome c'e', e una parola che puo' riguardare lui: potrebbe parlare di Jack e non si e' capito. Tutto resta com'e': la guida e le schede.
_FORSE_LUI = re.compile(
    r"\b(?:farti|parlarti|attivarti|spegnerti|pagarti|cancellarti|chiamarti|impostarti|mi (?:rispondi|senti|chiami|capisci|avvisi)|funzioni|costi|(?:da|con|su di|a|in) te\b|(?:la|le|il|i) tu[oaei]\w?\b|sei (?:lent|gratis|sicur|bloccat|a pagamento)|"
    r"app(?:licazione)?\b|account|profilo|pian[oi] (?:gratis|gratuit|plus|pro|max|team|a pagamento)|abbonament|crediti|codic[ei]\b|password|pin\b|notific|promemoria|chat\b|conversazion|vocal[ei]\b|microfono|(?:s|ri)?colleg(?!h)|pc\b|computer|privacy|"
    r"(?:miei|mie) (?:dati|messaggi|foto)|memoria|impostazion|aggiorna|scaric(?:o|a|are|ato)\b|install|internet|offline|accedere|accesso|iscri[vt]|registra(?:rmi|to|zione)|addebit|rimbors|disd(?:ir|ic|ett)|widget|tema scuro|permess[io]\b|posta\b|mail\b|email|whatsapp)")


def _quale(prima: str, dopo: str) -> str:
    """"lui" se si parla di Jack, "altro" se e' un altro Jack, "chiama" se lo sta solo chiamando, "" se non si capisce."""
    if _UN_ALTRO.search(dopo) or _UNA_COSA.search(prima):
        return "altro"
    if prima in ("per", "x", "a") and re.match(r" ?[:,-]", dopo):
        return "chiama"   # «Per Jack: quanto dura il latte aperto?»
    if _COL_SUO_NOME.search(dopo) or _LO_USA.search(prima) or _CHE_LUI.search(prima) and _MI_FACCIA.match(dopo) or (_FA_CON_LUI.search(prima) or _NON_VA.search(prima)) and not _UNA_ALTRA.match(dopo):
        return "lui"
    if _LO_FA_LUI.search(dopo) and _COMINCIA.search(prima):
        return "lui"
    if _CHI_LO_HA_FATTO.search(prima) and not re.search(r"\w", dopo):
        return "lui"
    in_fondo = not re.search(r"\w", dopo) and _IN_FONDO.search(prima)
    return "chiama" if in_fondo or dopo.startswith(",") or prima.endswith(",") or _CHIAMATO.search(prima) and _E_POI.match(dopo) else ""


def _volte(piatto: str) -> list[str]:
    return [_quale(piatto[max(0, m.start() - 40):m.start()].rstrip(" "), piatto[m.end():m.end() + 80]) for m in _JACK.finditer(piatto)]


def di_lui(messaggio) -> bool:
    """La domanda e' su Jack (l'app, l'account, i piani), di sicuro: lo dice per nome, o parlando con lui."""
    if not isinstance(messaggio, str) or len(messaggio) > 2000:
        return False
    piatto = campi._piatto(messaggio)
    return bool(_DI_TE.search(piatto)) or "lui" in _volte(piatto) and not _UN_ANIMALE.search(piatto)


def senza_chiamarlo(messaggio):
    """La domanda senza «Jack», se lo sta solo chiamando o se e' un altro Jack: per il resto dell'app e' la domanda di prima. Com'era, se parla di lui o potrebbe."""
    if not isinstance(messaggio, str) or len(messaggio) > 2000 or not re.search(r"(?i)\bjack\b", messaggio):
        return messaggio
    piatto = campi._piatto(messaggio)
    if di_lui(messaggio) or _FORSE_LUI.search(piatto) or "" in _volte(piatto):
        return messaggio
    return " ".join(re.sub(r"(?i)(?:, ?)?\bjack\b ?,?", " ", messaggio).split())
