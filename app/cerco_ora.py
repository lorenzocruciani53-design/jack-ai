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
_PRIMA = (r"(?:ok|okay|va bene|certo|certamente|perfetto|bene|benissimo|d['’]accordo|ecco|eccomi|s[iì]['’]?|capito|volentieri|allora|quindi|ora|adesso|poi|intanto|subito|prima|per prima cosa|per (?:risponderti|dirtelo|saperlo|trovarla|trovarlo|essere sicuro|sicurezza)|a questo punto|"
          r"sure|of course|now|so|great|alright|d['’]accord|bien s[uû]r|claro|vale|gut|natürlich|gerne)")
_A_CHI = r"(?:(?:te|me|ve|ce) l[oaie] |(?:ti|vi|ci|ne|l[oaie]|gli|io) |l['’])?"
_SUBITO = r"(?:subito|ora|adesso|io|direttamente|velocemente|un attimo|anche|meglio|prima)"
_ARTICOLO = r"(?:un |una |uno |il |lo |la |i |gli |le |l['’]|dell[ae] |de[il] |degli |qualche |quest[aoei] )"
_ANDARE = r"(?:vado|passo|provo|inizio|comincio|mi metto|procedo|torno)"
# Nomi e verbi insieme («controllo», «verifica», «ricerca»): contano solo con dietro qualcosa che fa capire che e' un verbo. «5. Controllo qualita'» e' una voce di un elenco.
_ANCHE_NOME = rf"(?:(?:ri)?controllo|verifico|procedo)(?=\s*[.!…:]|\s*$|,? (?:{_SUBITO}|e (?:ti|poi|vedo)|se|che|cosa|quali?|quanto|quando|dove|chi|con (?:la|una|il|un)|sul|sull[ao]|sull['’]|nel|nell[ao]|nell['’]|su|in|al)\b|,? {_ARTICOLO.strip()})"
_IO = (rf"(?:(?:(?:ri)?cerco|(?:ri)?guardo|consulto|leggo|(?:ri)?apro|recupero|raccolgo|navigo|visito|esploro|esamino|riprovo|{_ANCHE_NOME})\b|"
       rf"(?:do|d[oò]['’]?) (?:subito |ora |adesso )?un['’]\s?occhiata\b|faccio (?:{_SUBITO} )?{_ARTICOLO}(?:\w{{3,12}} )?(?:ricerc|verific|controll|giro|prova)\w*|"
       rf"sto (?:gi[aà]['’]? |ora |adesso )?(?:cercando|controllando|verificando|guardando|consultando|aprendo|leggendo|recuperando|raccogliendo|navigando|andando a|facendo {_ARTICOLO}?(?:ricerc|verific|controll)\w*)\b|"
       rf"{_ANDARE} (?:{_SUBITO} )?(?:a|ad|con) (?:{_ARTICOLO})?(?:cerc|guard|controll|verific|consult|legg|apr|veder|recuper|prend|ricerc|esamin|dare un)\w*|(?:fammi|fatemi|lasciami|permettimi di) (?:{_SUBITO} )?(?:dare un|(?:ri)?(?:cerc|guard|controll|verific|consult|recuper)are?)\w*|trovo (?:{_SUBITO}|{_ARTICOLO.strip()})\b|"
       r"(?:cercher|controller|verificher|guarder|aprir|legger|consulter|prover|recuperer|far)[oò]['’]?(?=\W))")
_IN_INGLESE = (r"(?:(?:let me|i['’]?ll|i will|i['’]?m going to|i am going to|i need to) (?:now |just |quickly |first |go (?:and )?|try to )?(?:search|look|check|find|open|browse|fetch|get|see|read|verify|navigate|visit|pull|gather|do)\b|"
               r"(?:searching|looking|checking|opening|fetching|browsing)\b)")
_ALTRE = (r"(?:(?:voy a|d[eé]jame|perm[ií]teme|vou|deixa-me|je vais|laisse-moi|ich werde) (?:\w{1,6} )?(?:busc|mir|ver\b|consult|verific|v[ée]rifi|abr|procur|pesquis|cherch|regard|ouvr|lire|le[er]|such|schau|pr[üu]f|nachs)\w*|(?:estoy|estou|je suis en train de) (?:busc|procur|pesquis|consult|cherch)\w*|"
          r"(?:lo |la )?busco (?:ahora|ya)|je (?:cherche|v[ée]rifie|regarde|consulte)\b|ich (?:suche|schaue|pr[üu]fe|sehe) (?:jetzt|gleich|mal|nach|kurz|sofort|das|die|den)\b)")
# Dopo la promessa puo' esserci solo la frase di chi aspetta: «Un attimo.», «Ti dico tra poco.»
_CODA = rf"(?:\s*(?:{_UN_ATTIMO}|(?:e )?(?:ti|te l[oaie]) (?:aggiorno|dico|faccio sapere|rispondo|avviso|porto|scrivo)|torno (?:subito|da te|tra)|arrivo|a tra poco|be right back)\b[^.!?\n]{{0,80}}[.!…]*)"
_DICE = re.compile(rf"(?i)(?:\A|\n\s{{0,6}}|(?<!\d)[.!;…]\s{{1,4}}|[—–]\s{{1,4}})[*_]{{0,2}}(?:{_PRIMA}\b[\s,.:;!…-]{{1,4}}){{0,3}}(?:{_UN_ATTIMO}\b[\s,.:;!…-]{{1,5}}(?:che )?)?(?:{_PRIMA}\b[\s,.:;!…-]{{1,4}})?(?P<passo>{_A_CHI}(?:{_IO}|{_IN_INGLESE}|{_ALTRE})[^.!?\n]{{0,160}})"
                   rf"[.!…:*_]*{_CODA}{{0,2}}[\s\W]{{0,8}}\Z")
# Aspetta una risposta: li' non si e' fermato, tocca all'utente.
_TOCCA_A_LUI = re.compile(r"(?i)\?|```scelta|\b(?:dimmi|indicami|scrivimi|mandami|inviami|fammi sapere|scegli|conferm\w+|mi (?:dici|serve|servono|scrivi|mandi)|ho bisogno (?:di sapere|che tu)|quale preferisci|se (?:vuoi|preferisci|mi dici)|(?:appena|quando) (?:mi|me|hai|sei|vuoi)|tell me|let me know|which|if you)\b")
_LUNGA = 700


def dice(testo):
    """Il punto in cui promette e si ferma (re.Match, con «passo»), o None."""
    if not isinstance(testo, str) or not testo.strip():
        return None
    fine = testo.rstrip()
    da = max(0, len(fine) - _LUNGA)
    coda = fine[da:]
    if da and (a_capo := re.search(r"\n|[.!?…]\s", coda)):   # mai a meta' di una frase: «…che ora / cerco» non e' un inizio
        coda = coda[a_capo.end():]
    m = _DICE.search(coda)
    return m if m and not _TOCCA_A_LUI.search(coda) else None


def dove(testo) -> tuple[int, str] | None:
    """Da che punto del testo, e che cosa promette."""
    m = dice(testo)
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
                         r"what|when|where|who|how|which|is there)\b")


def soltanto(stato: dict, testo) -> bool:
    """Tutta la risposta e' la promessa, o poco piu': «Le farmacie di turno le dice Federfarma. Cerco ora.» E chi l'ha chiesta voleva una cosa da sapere, o un lavoro fatto."""
    return isinstance(testo, str) and len(testo.strip()) < 320 and not re.search(r"\n\s*(?:[-*•|]|\d+[.)])\s", testo) and dice(testo) is not None and (bool(stato.get("sul_pc")) and not _un_testo(str(stato.get("chiesto") or "")) or domanda(stato))
