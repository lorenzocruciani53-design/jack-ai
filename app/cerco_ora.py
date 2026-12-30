"""«Cerco ora.», e poi niente (28/12/2026).

Provando con un'AI vera: «che farmacia di turno c'è stanotte a Bologna?» -> «Le farmacie di turno le dice Federfarma. Cerco ora.», e la risposta finiva li'. Di quarantatre' modi di dirlo l'app se ne
accorgeva in diciannove; e nella chat normale, dopo aver gia' letto qualcosa, in nessuno. Chi legge aspetta, e non sta succedendo niente: quello che dice di fare lo deve fare.
- dice():        dove, in fondo alla risposta, promette di cercare, guardare o controllare e si ferma. None se non e' cosi', o se sta aspettando qualcosa dall'utente («Dimmi la citta' e cerco»);
- domanda():     la richiesta e' una cosa da sapere o da trovare: li' «Lo cerco.» e' una promessa. In una traduzione o in un testo da scrivere sono le parole chieste;
- soltanto():    tutta la risposta e' quella promessa: all'utente non serve a niente.
Solo regole, nelle lingue in cui Jack risponde piu' spesso."""
from __future__ import annotations

import re

_UN_ATTIMO = (r"(?:(?:solo |ancora |just )?(?:un|una|a|one|un petit) (?:attim\w{1,3}|moment\w{0,3}|second\w{0,3}|minut\w{0,3}|istante|instant\w?|sec)|(?:dammi|mi dai|datemi|give me|donne-moi|dame|gib mir) (?:solo |just )?(?:un|qualche|a|einen) \w{3,9}|"
              r"attendi|aspetta(?:mi)?|resta in (?:attesa|linea)|ci vuole poco|hang on|hold on|einen (?:moment|augenblick)|um momento)")
_PRIMA = (r"(?:ok|okay|va bene|certo|certamente|perfetto|bene|benissimo|d['’]accordo|ecco|eccomi|s[iì]['’]?|capito|volentieri|allora|quindi|ora|adesso|poi|intanto|subito|prima|per prima cosa|per (?:risponderti|dirtelo|saperlo|trovarla|trovarlo|essere sicuro|sicurezza)|a questo punto|per favore|per cortesia|please|"
          r"sure|of course|now|so|great|alright|d['’]accord|bien s[uû]r|claro|vale|gut|natürlich|gerne)")
_A_CHI = r"(?:(?:te|me|ve|ce) l[oaie] |(?:ti|vi|ci|ne|l[oaie]|gli|io) |l['’])?"
_SUBITO = r"(?:subito|ora|adesso|io|direttamente|velocemente|un attimo|anche|meglio|prima)"
_ARTICOLO = r"(?:un |una |uno |il |lo |la |i |gli |le |l['’]|dell[ae] |de[il] |degli |qualche |quest[aoei] )"
_ANDARE = r"(?:vado|passo|provo|inizio|comincio|mi metto|procedo|torno)"
# Nomi e verbi insieme («controllo», «verifica», «ricerca»): contano solo con dietro qualcosa che fa capire che e' un verbo. «5. Controllo qualita'» e' una voce di un elenco.
_ANCHE_NOME = rf"(?:(?:ri)?controllo|verifico|procedo)(?=\s*[.!…:]|\s*$|,? (?:{_SUBITO}|e (?:ti|poi|vedo)|se|che|cosa|quali?|quanto|quando|dove|chi|con (?:la|una|il|un)|sul|sull[ao]|sull['’]|nel|nell[ao]|nell['’]|su|in|al)\b|,? {_ARTICOLO.strip()})"
_IO = (rf"(?:(?:(?:ri)?cerco|(?:ri)?guardo|consulto|leggo|(?:ri)?apro|recupero|raccolgo|navigo|visito|esploro|esamino|riprovo|{_ANCHE_NOME})\b|"
       rf"(?:do|d[oò]['’]?) (?:subito |ora |adesso )?un['’]\s?occhiata\b|faccio (?:{_SUBITO} )?{_ARTICOLO}(?:\w{{3,12}} )?(?:ricerc|verific|controll|giro|prova)\w*|"
       rf"mi informo\b|(?:avvio|lancio|eseguo|faccio partire|inizio|comincio) (?:{_SUBITO} )?{_ARTICOLO}(?:\w{{3,12}} )?(?:ricerc|verific|controll)\w*|(?:ricerca|verifica|consultazione)(?: (?:web|online))? in corso\b|"
       rf"sto (?:gi[aà]['’]? |ora |adesso )?(?:cercando|controllando|verificando|guardando|consultando|aprendo|leggendo|recuperando|raccogliendo|navigando|andando a|facendo {_ARTICOLO}?(?:ricerc|verific|controll)\w*)\b|"
       rf"{_ANDARE} (?:{_SUBITO} )?(?:a|ad|con) (?:{_ARTICOLO})?(?:cerc|guard|controll|verific|consult|legg|apr|veder|recuper|prend|ricerc|esamin|dare un)\w*|(?:fammi|fatemi|lasciami|permettimi di) (?:{_SUBITO} )?(?:dare un|(?:ri)?(?:cerc|guard|controll|verific|consult|recuper)are?)\w*|trovo (?:{_SUBITO}|{_ARTICOLO.strip()})\b|"
       r"(?:cercher|controller|verificher|guarder|aprir|legger|consulter|prover|recuperer|far)[oò]['’]?(?=\W))")
# «Ho bisogno di cercare.», «Dovrei fare una ricerca sul web.», «Lasciami controllare.», «Serve una ricerca aggiornata.»: dice che cosa ci vuole, e non lo fa. Ventuno modi su trentacinque passavano com'erano (30/12/2026).
_FARE = r"(?:(?:fare|effettuare|eseguire|svolgere) )?"
_DA_CERCARE = r"(?:cercar|ricerc|verificar|controllar|consultar|approfondir|recuperar|navigar|guardar|legger|aprir|informar|dare un['’]\s?occhiat|(?:verific|controll|consultazion)[aeo]\b)\w*"
_SUL_WEB = r"(?:online|sul web|sulla rete|in rete|su internet|da internet|dal web|in internet|web|sui siti|sul sito)"
_SERVE = (rf"(?:(?:(?:ho|avrei|c['’]\s?[eè]['’]?) (?:prima |ancora )?bisogno di|devo|dovrei|dovr[oò]['’]?|mi (?:serve|servirebbe|occorre|tocca)|(?:lascia|fa|consenti|permetti)(?:mi|m)(?:mi)?(?: di)?) (?:(?:{_SUBITO}|solo|soltanto|per[oò]) ){{0,2}}{_FARE}(?:{_ARTICOLO})?(?:\w{{3,12}} )?{_DA_CERCARE}|"
          rf"(?:mi )?(?:(?:ho|avrei) bisogno di|serve|servono|servirebbe|servirebbero|occorre|occorrono|occorrerebbe|ci vuole|ci vorrebbe|bisogna|bisognerebbe|richiede|[eè]['’]? necessari[oa]|sarebbe necessari[oa]) {_FARE}(?:(?:un['’]\s?|{_ARTICOLO})?(?:\w{{3,12}} )?ricerca\b(?: (?:aggiornata|mirata|veloce|rapida|{_SUL_WEB}))*(?=\s*(?:[.!…*_]|\Z)| per | su)|"
          rf"(?:qualche |altre |pi[uù] )?(?:informazion[ei]|dati)(?: (?:in pi[uù]|aggiornat[aei]|recenti))* {_SUL_WEB}|cercar\w* {_SUL_WEB}|(?:verificar|controllar|consultar)\w* (?:\w+ ){{0,3}}{_SUL_WEB}))")
_IN_INGLESE = (r"(?:(?:let me|i['’]?ll|i will|i['’]?m going to|i am going to|i(?:['’]?d| would)? (?:need|have) to|i should|i must) (?:now |just |quickly |first |go (?:and )?|try to )?(?:search|look|check|find|open|browse|fetch|get|see|read|verify|navigate|visit|pull|gather|do)\b|(?:this|that|it) (?:needs|requires) a (?:quick |web |online )?search\b|"
               r"i['’]?(?: a)?m (?:now |just |currently )?(?:looking (?:it|that|this|them|into|for|up)|searching|checking|fetching|browsing)\b|"
               # «Opening hours: 9 am - 6 pm.», «Checking the blades takes five minutes.», «Looking forward to it» sono risposte (29/12/2026)
               r"(?:searching|looking(?! forward)|checking|opening|fetching|browsing)\b(?=\s{0,3}(?:\Z|[.!…:*_]|(?:now|for|up|into|that|it|this|at|on|online|your|you)\b|the (?:web|internet|site|website|page|browser|official|latest|current)\b|[^.!?…\n]{1,90}(?:…|\.\.\.|\bnow\b))))")
_ALTRE = (r"(?:(?:voy a|d[eé]jame|perm[ií]teme|vou|deixa-me|je vais|laisse-moi|ich werde) (?:\w{1,6} )?(?:busc|mir|ver\b|consult|verific|v[ée]rifi|abr|procur|pesquis|cherch|regard|ouvr|lire|le[er]|such|schau|pr[üu]f|nachs)\w*|(?:estoy|estou|je suis en train de) (?:busc|procur|pesquis|consult|cherch)\w*|"
          r"(?:necesito|tengo que|debo|preciso(?: de)?|tenho (?:de|que)|devo) (?:\w{1,8} )?(?:busc|consult|verific|comprob|mirar|pesquis|procur)\w*|(?:je dois|j['’]ai besoin de|il me faut|il faut que je|il faut) (?:faire une |effectuer une )?(?:\w{1,8} )?(?:recherch|cherch|v[ée]rifi|consult|regard)\w*|"
          r"ich (?:muss|m[uü]sste|sollte) (?:\w{2,9} ){0,4}(?:nachschlagen|nachsehen|nachschauen|suchen|recherchieren|pr[üu]fen)\b|(?:lo |la )?busco (?:ahora|ya)|je (?:cherche|v[ée]rifie|regarde|consulte)\b|ich (?:suche|schaue|pr[üu]fe|sehe) (?:jetzt|gleich|mal|nach|kurz|sofort|das|die|den)\b)")
# «Vediamo un po' cosa c'è in giro.», «Ci penso io!», «Mi metto all'opera.», «Sure, I'm on it!»: nemmeno li' e' successo qualcosa (30/12/2026).
_ALL_OPERA = (r"(?:(?:vediamo|vedo)(?: (?:un po['’]|subito|insieme|allora|ora|adesso|intanto)){0,2} (?:(?:che )?cosa|che|quali?|quanti?|se) (?:\w{2,12} )?(?:c['’]\s?[eè]|ci sono|offr\w+|trov\w+|si trova\w*|esce|escono|salta fuori|riesco|propon\w+)(?!\w)|"
              r"(?:ci penso|me ne occupo|provvedo|faccio)(?: (?:subito|tutto))? io\b|lascia(?:mi)? fare a me\b|(?:provvedo|mi attivo)(?: subito)?(?=\s{0,3}(?:[.!…,]|\Z))|mi (?:metto|rimetto)(?: subito| ora| adesso)? (?:all['’]opera|al lavoro|a lavoro|in moto|alla ricerca)\b|"
              r"i['’]?(?: a)?m (?:already )?on it\b|on it(?=\s{0,3}(?:[.!…]|\Z))|i['’]?ll (?:take care of (?:it|that|this)|get (?:right |straight )?(?:on|to) (?:it|that|this|work))\b|let['’]?s (?:see|find out|take a look|have a look) (?:what|if|who|which|how)\b|right away(?=\s{0,3}(?:[.!…]|\Z))|leave it (?:to|with) me\b|"
              r"me pongo (?:a ello|manos a la obra)|me encargo(?: yo)?\b|vamos a ver (?:qu[eé]|si)\b|je m['’]en occupe\b|voyons (?:ce qu|si|voir)|ich k[üu]mmere mich (?:sofort |gleich )?(?:darum|drum)\b|mal (?:sehen|schauen),? was\b|deixa comigo\b)(?![^.!?\n]{0,80}:\s{0,3}[\w*«\"-])")   # «Vediamo cosa c'è: il B&B Verdolini costa 60 €» e' la risposta
# Dopo la promessa puo' esserci solo la frase di chi aspetta: «Un attimo.», «Ti dico tra poco.»
_CODA = rf"(?:\s{{0,6}}(?:{_UN_ATTIMO}|(?:e )?(?:ti|te l[oaie]) (?:aggiorno|dico|faccio sapere|rispondo|avviso|porto|scrivo)|torno (?:subito|da te|tra)|arrivo|a tra poco|be right back)\b[^.!?\n]{{0,80}}[.!…]*)"
_DICE = re.compile(rf"(?i)(?:\A|\n\s{{0,6}}|(?<!\d)[.!;…]\s{{1,4}}|[—–]\s{{1,4}})[*_]{{0,2}}(?:{_PRIMA}\b[\s,.:;!…-]{{1,4}}){{0,3}}(?:{_UN_ATTIMO}\b[\s,.:;!…-]{{1,5}}(?:che )?)?(?:{_PRIMA}\b[\s,.:;!…-]{{1,4}})?(?:per (?:questo|risponder|dar|dir|aver|trovar|saper|aiutar|far)\w*\b[^.!?\n:;]{{0,60}}?[\s,:;]{{1,4}})?(?P<passo>{_A_CHI}(?:{_IO}|{_SERVE}|{_IN_INGLESE}|{_ALTRE}|{_ALL_OPERA})[^.!?\n]{{0,160}})"
                   rf"[.!…:*_]*{_CODA}{{0,2}}[\s\W]{{0,8}}\Z")
# «Un attimo e ti dico.», e basta: non dice nemmeno che cosa fa. «Un minuto.» da solo puo' essere la risposta.
_ASPETTA = re.compile(rf"(?i)(?:\A|\n\s{{0,6}}|(?<!\d)[.!;…]\s{{1,4}})[*_]{{0,2}}(?:{_PRIMA}\b[\s,.:;!…-]{{1,4}}){{0,3}}(?P<passo>(?:(?:solo |ancora |just )?(?:un (?:attim\w{{1,3}}|moment\w{{0,3}})|(?:a|one) moment|einen (?:moment|augenblick)|um momento|un moment)|(?:dammi|datemi|give me) (?:solo |just )?(?:un|a) \w{{3,9}}|hang on|hold on|"
                      rf"(?:attendi|aspetta(?:mi)?|resta in (?:attesa|linea)|un (?:second\w{{0,3}}|minut\w{{0,3}}|sec))(?=,? (?:un|e|che|solo|please|per favore)\b))(?:,? (?:solo|ancora|per favore|please|bitte|un (?:attimo|momento|secondo|minuto)))?"
                      rf"(?:,? (?:e|che|and) (?:poi )?(?:(?:ti|te l[oaie]|te ne|vi) (?:dico|aggiorno|faccio sapere|rispondo|avviso|porto|scrivo|mando|do)|arrivo|torno|ci sono|sono da te|i'll \w+)\b[^.!?\n]{{0,60}})?)[.!…*_]*{_CODA}{{0,2}}[\s\W]{{0,8}}\Z")
# Aspetta una risposta: li' non si e' fermato, tocca all'utente.
_TOCCA_A_LUI = re.compile(r"(?i)\?|```scelta|\b(?:dimmi|indicami|scrivimi|mandami|inviami|fammi sapere|scegli|conferm\w+|mi (?:dici|scrivi|mandi|serv(?:e|ono)\b(?! (?:subito |prima )?(?:cercar|(?:fare |effettuare )?una (?:\w+ )?ricerca|(?:qualche |altre )?(?:informazion|dat)\w+ (?:\w+ ){0,2}(?:dal web|da internet|online))))|ho bisogno (?:di sapere|che tu)|quale preferisci|se (?:vuoi|preferisci|mi dici)|(?:appena|quando) (?:mi|me|hai|sei|vuoi)|tell me|let me know|which|if you)\b")
_LUNGA = 700


# «Leggo PDF, Word e foto.» a chi chiede che cosa sa leggere, «Leggo un libro.» a chi chiede come si dice, «Li cerco sui siti dei negozi, sul momento.» a chi chiede dove prende i prezzi: un presente e basta, senza «ora» ne' «un
# attimo», li' e' la risposta. Sedici risposte brevi e giuste, dodici rimandate indietro (29/12/2026).
_PRESENTE = re.compile(rf"(?i){_A_CHI}(?:(?:ri)?(?:cerco|guardo|apro|controllo)|consulto|leggo|recupero|raccolgo|navigo|visito|esploro|esamino|riprovo|verifico|procedo|trovo)\b(?P<che>[^\n]{{0,200}})")
_FRETTA = re.compile(rf"(?i)\b(?:subito|ora|adesso|immediatamente|al volo|velocemente|direttamente|now)\b|{_UN_ATTIMO}|\b(?:ti|te l[oaie]) (?:aggiorno|dico|faccio sapere|rispondo|avviso|porto)\b|…|\.\.\.")
_DI_PAROLE = re.compile(r"(?i)\bcome si (?:dice|scrive|traduce|pronuncia|legge)\b|\b(?:che|cosa) (?:cosa )?(?:vuol|significa|vuole dire)\b|\bsignifica\w*|\b(?:prima|seconda|terza) persona\b|\bparticipio\b|\bverb[oi]\b|\bconiug\w+|\bsinonim\w+|\btraduzion\w+|\bwhat does\b[^\n]{0,60}\bmean|"
                        r"\bhow do (?:you|i) say\b|\bin (?:italiano|inglese|francese|spagnolo|tedesco|portoghese|italian|english|french|spanish|german)\b")
_DI_LUI = re.compile(r"(?i)\b(?:che|cosa|qual[ei]?|come|dove|quando|perch[eé]|quant\w)\b[^?\n]{0,40}\b(?:riesci|puoi|sai|trovi|prendi|cerchi|leggi|guardi|controlli|fai|funzioni|usi|lavori|apri|vedi|scegli|verifichi)\b|\b(?:sei|saresti) (?:in grado|capace)\b|\bwhat (?:can|do) you\b|\bhow do you\b")
_DEL_MONDO = re.compile(r"\b(?i:stasera|stanotte|stamattina|oggi|domani|dopodomani|weekend|(?:lune|marte|mercole|giove|vener)d[iì]|sabato|domenica|mi|\w+(?:ar|er|ir|r)mi)\b|(?<=[a-zà-ù,] )[A-ZÀ-Ý][a-zà-ÿ]{2,}|\d{1,2}[:/.]\d{2}")
_DESCRIVE = re.compile(r"(?i):\s{0,3}\w|(?:,[^,\n]{1,60}){2}|\b(?:solo|soltanto|sempre|di solito|ogni|quando) ")


_FRASE_DI_CHI_CERCA = re.compile(r"(?i)(?:[«\"“]|(?<!\w)')[^«»\"“”\n]{0,60}\b(?:cerc|guard|controll|verific|attimo|moment|search|look|check|busc|cherch|such)\w*[^«»\"“”\n]{0,60}(?:[»\"”]|'(?!\w))")


def _risponde(chiesto: str, m: re.Match) -> bool:
    """Quella frase non promette niente: e' la risposta alla domanda."""
    if _DI_PAROLE.search(chiesto) and (_FRASE_DI_CHI_CERCA.search(chiesto) or not _FRETTA.search(m[0])):   # «che vuol dire «sto cercando»?» → «I'm searching.»; «che vuol dire «gattopardesco»?» → «Lo cerco subito.» e' una promessa
        return True
    if not chiesto.strip() or not (p := _PRESENTE.match(m["passo"])) or _FRETTA.search(m[0]):
        return False
    return bool(_DI_PAROLE.search(chiesto) or _DI_LUI.search(chiesto) and not _DEL_MONDO.search(chiesto) or _DESCRIVE.search(p["che"] + testo_dopo(m)))


def testo_dopo(m: re.Match) -> str:
    return m.string[m.end("passo"):m.end()]


def dice(testo, chiesto: str = ""):
    """Il punto in cui promette e si ferma (re.Match, con «passo»), o None. chiesto: la domanda dell'utente, per non prendere per una promessa la risposta."""
    if not isinstance(testo, str) or not testo.strip():
        return None
    fine = testo.rstrip()
    da = max(0, len(fine) - _LUNGA)
    coda = fine[da:]
    if da and (a_capo := re.search(r"\n|[.!?…]\s", coda)):   # mai a meta' di una frase: «…che ora / cerco» non e' un inizio
        coda = coda[a_capo.end():]
    m = _DICE.search(coda) or (None if _DI_PAROLE.search(chiesto) else _ASPETTA.search(coda))
    return m if m and not _TOCCA_A_LUI.search(coda) and not _risponde(chiesto, m) else None


def _chiesto(stato: dict) -> str:
    from . import estranei   # qui: i due si servono a vicenda, passando da verita.py
    return estranei.chiesto(stato) if stato.get("messages") is not None else str(stato.get("chiesto") or "")


def dove(testo, stato: dict | None = None) -> tuple[int, str] | None:
    """Da che punto del testo, e che cosa promette."""
    m = dice(testo, _chiesto(stato) if stato else "")
    return (testo.rindex(m["passo"]), m["passo"]) if m else None


def _un_testo(chiesto: str) -> bool:
    """Ha chiesto delle parole: una traduzione, un annuncio, una storia. Quelle dentro la risposta non sono di Jack."""
    from . import testo_in_chat   # qui: verita.py usa questo, e loro usano mezzo programma
    return bool(_DA_SCRIVERE.search(chiesto) or testo_in_chat.vuole_un_testo(chiesto))


def domanda(stato: dict) -> bool:
    """Una cosa da sapere o da trovare, e Jack puo' cercare."""
    from . import da_cercare
    chiesto = str(stato.get("chiesto") or "")
    if "ricerca_web" not in str(stato.get("nomi_attivi") or "") or not chiesto.strip() or _un_testo(chiesto):
        return False
    return bool(da_cercare.domanda_da_cercare(chiesto, ()) or da_cercare.lo_chiede_lui(chiesto) or _DA_TROVARE.match(chiesto))


_DA_SCRIVERE = re.compile(r"(?i)\b(?:tradu\w+|translat\w+|scriv\w+|riscriv\w+|corregg\w+|riassum\w+|inventa\w*|racconta(?:mi)?|poesia|storia|barzelletta|dialogo|frase|frasi|testo|messaggio|mail|email|lettera|annuncio|recita|coniuga\w*|write|poem|story)\b")
_DA_TROVARE = re.compile(r"(?i)\s{0,9}(?:jack[\s,]{1,4})?(?:per favore[\s,]{1,4})?(?:mi (?:trovi|cerchi|dici|guardi|controlli)|(?:trova|cerca|guarda|controlla|verifica|vedi|dimmi|sai|find|search|look up|check)(?:mi|melo|mela)?|guidami|quant\w+|qual\w*|che|chi|dove|quando|come|cosa|a che ora|c['’][eè]|ci sono|"
                         r"what|when|where|who|how|which|is there|b[uú]sca(?:me)?|encuentra(?:me)?|d[oó]nde|cu[aá]nt[oa]s?|qu[eé]|trouve(?:-moi)?|cherche(?:-moi)?|o[uù]|combien|quel(?:le)?s?|such(?:e)?|finde?|wo|wann|welche\w*|procura|encontra|onde|quanto)\b")


def soltanto(stato: dict, testo) -> bool:
    """Tutta la risposta e' la promessa, o poco piu': «Le farmacie di turno le dice Federfarma. Cerco ora.» E chi l'ha chiesta voleva una cosa da sapere, o un lavoro fatto."""
    if not isinstance(testo, str) or len(testo := testo.strip()) >= 320:   # senza i bordi: sedicimila a capo in fondo a una riga costavano sette secondi (29/12/2026)
        return False
    return not re.search(r"\n\s*(?:[-*•|]|\d+[.)])\s", testo) and dice(testo, _chiesto(stato)) is not None and (bool(stato.get("sul_pc")) and not _un_testo(str(stato.get("chiesto") or "")) or domanda(stato))
