"""Le persone che l'utente conosce e quello che si dicono: riconoscerle in una domanda, perche' non esca da Jack.

«Cosa mi ha scritto Brambilla?», «chi mi ha chiamato?», «quando passa l'idraulico?»: sul web non c'e', e la frase porta i nomi di
chi conosce lui. Il 22/12/2026 finiva intera in un motore di ricerca, e la risposta diventava «ho cercato ma non ho trovato niente».

Due livelli, perche' sbagliare non costa uguale:
- parla_di_loro(): l'app non cerca da sola (da_cercare.py). L'AI puo' ancora farlo, con parole sue: qui nel dubbio si dice di si'.
- chiede_di_loro(): non si cerca proprio, nemmeno se lo chiede l'AI (ai_router._esegui_chiamata), e accanto alla domanda si scrive
  dove si guarda davvero. Solo senza dubbi: «mi ha scritto l'INPS, cosa vuol dire?» si deve poter cercare.

Le frasi arrivano gia' semplificate da da_cercare._piatto: minuscole, senza accenti, con gli apostrofi dritti. Per un caso nuovo:
prima la frase in tests/test_conoscenti.py, poi la regola. Le altre lingue stanno in conoscenti_lingue.py.
"""
from __future__ import annotations

import re

from . import conoscenti_lingue

# ------------------------------------------------------------------------------------------------ di chi si parla
NOMI = frozenset("""marco luca giulia anna andrea matteo francesco francesca alessandro alessandra davide simone sara laura chiara martina paolo giovanni giuseppe
antonio mario maria roberto roberta stefano stefania elena valentina federico federica lorenzo riccardo giorgio giorgia silvia michele nicola claudia claudio daniele
daniela fabio enrico alberto alice sofia aurora emma tommaso gabriele filippo pietro carlo carla luisa franco franca gianluca gianni sergio mamma papa nonna nonno zia zio
babbo adele adriana agnese alessia alessio alfredo aldo angela angelo anita antonella antonello arianna armando barbara beatrice benedetta beppe bruno camilla carlotta
carmela carmelo carmen carmine carolina caterina cecilia christian cinzia ciro clara corrado cosimo cristian cristiano cristina damiano danilo dario debora denise diego
domenico donatella donato edoardo eleonora elia elisa elisabetta emanuela emanuele emiliano emilio enzo erica erika ester ettore eugenio eva fabiana fabrizio fausto
filomena flavia flavio gabriella gaetano gaia gennaro giacomo giada giancarlo gianfranco gianluigi gianna gianmarco gigi ginevra gino giovanna giuliana giuliano giulio
giuseppina graziano greta guido ilaria irene isabella ivan ivano jacopo jessica katia kevin lara lia lidia liliana lina lisa livia livio loredana lorena luana lucia
luciana luciano lucio lucrezia luigi manuel manuela marcello marianna marika marisa marta martino marzia massimiliano massimo matilde mattia maurizio mauro melissa
michela milena mirella miriam mirko monica nadia nicole nicoletta nicolo nina nino noemi ornella pamela paola pasquale patrizia patrizio piera piero pierluigi raffaele
raffaella rebecca renata renato renzo rita rocco romina rosalba rosanna rosaria rosario rossella ruggero sabina sabrina salvatore samantha samuele sandra sandro sebastiano
serena silvana silvano silvio simona sonia susanna tania teresa tiziana tiziano tonino ugo umberto valeria valerio vanessa veronica vincenzo vito vittorio viviana walter""".split())
# I cognomi piu' comuni in Italia, soprattutto quelli che sono anche una parola: «il mio capo rossi» e «gli occhi rossi».
COGNOMI = frozenset("""rossi russo ferrari esposito bianchi romano colombo ricci marino greco bruno gallo conti mancini costa giordano rizzo lombardi moretti barbieri
fontana santoro mariani rinaldi caruso ferrara galli martini leone longo gentile martinelli vitale lombardo serra coppola marchetti parisi villa conte ferraro ferri
fabbri bianco marini grasso valentini messina sala gatti pellegrini palumbo sanna farina rizzi monti cattaneo morelli amato silvestri mazza testa grassi pellegrino
carbone giuliani benedetti barone rossetti caputo montanari guerra palmieri bernardi martino fiore ferretti bellini basile riva donati piras vitali battaglia sartori
neri costantini milani pagano ruggiero sorrentino orlando negri verdi bruni brambilla fumagalli galimberti basso forte volpe pace valle ponte porta chiesa castelli
palma pozzi boschi prati campi rocca torre sacchi ferro marchi cocco pepe sarti magri mori vacca zanetti zanella bruno pinna melis lai meloni murgia""".split())
_MESTIERI = (r"(?:suocer|cognat|cugin|nipot|fratell|sorell|marit|mogli|figli|idraulic|elettricist|commercialist|avvocat|notai|dentist|dottor|medic|meccanic|geometr|"
             r"architett|murator|tecnic|corrier|postin|padron|inquilin|vicin|colleg|cap[oa]\b|prof|maestr|insegnant|segretari|badant|babysitter|baby sitter|parrucchier|"
             r"estetist|ragazz|signor)")
_TITOLI = r"(?:signor[ae]?|sig|dottor(?:e|essa)?|dott|prof\w*|ingegner\w*|geometra|architett[oa]|avvocat[oa]|notai[oa]|maestr[oa])"
_ORA = r"(?:oggi|ieri|domani|domattina|dopodomani|stasera|stamattina|stamani|stanotte|adesso|ora|sabato|domenica|lunedi|martedi|mercoledi|giovedi|venerdi)"
_VERBI = (r"(?:dic(?:e|ono)|scriv(?:e|ono)|rispond(?:e|ono)|vuole|vogliono|voleva|viene|vengono|verra|arriva|passa|torna|sta|fa|compie|sposa|pensa|prende|abita|vive|"
          r"lavora|studia|esce|parte|mangia|dorme|preferisce|deve|puo)")
# Dopo un nome da solo c'e' una di queste parole, o niente. Se no quella dopo e' il cognome: «Marco Mengoni», «zio Paperone», «Lorenzo il Magnifico».
_DOPO = (r"(?! (?!(?:di|del|della|dei|a|ad|al|alla|in|su|sul|sulla|con|per|e|o|ma|se|che|chi|cosa|ha|hanno|aveva|non|mi|ci|ti|si|gia|ancora|poi|mai|quando|quest[ao]|alle|"
         r"verso|prima|dopo|" + _ORA + "|" + _VERBI + r")\b)[\w§])")
_UN_NOME = r"(?:" + "|".join(sorted(NOMI - {"papa"})) + r")"
_NOME_DA_SOLO = re.compile(  # «papà» e «il Papa» senza accenti sono uguali: li distingue l'articolo
    r"(?:(?:\b(?:il|la) |\bl')?\b" + _UN_NOME + r"(?: " + _UN_NOME + r")*|(?<!il )(?<!un )(?<!al )(?<!dal )(?<!del )(?<!sul )(?<!col )(?<!nel )\bpapa)\b" + _DOPO
    + r"(?! di (?!" + _UN_NOME + r"\b)\w)")
_CON_TITOLO = re.compile(r"(?:\b(?:il|la) |\bl')?\b" + _TITOLI + r" (?:§|(?!" + _ORA + r"\b|(?:di|del|della|dei|a|al|in|su|con|per|e|ha|hanno|mi|ci|non|si|che|gia)\b)\w+)")
_UN_MESTIERE = re.compile(  # «la prof di matematica», «il vicino del terzo piano»; non «l'avvocato del diavolo», «il medico di Ronaldo»
    r"(?:\b(?:il|lo|la|i|gli|le) |\bl')" + _MESTIERI + r"\w*\b(?! de(?:l|lla|i|gli|lle)\b(?! \w+ piano))(?! dell')(?! di (?!§|(?:casa|classe|base|famiglia|fiducia|sopra|sotto|"
    r"matematica|italiano|inglese|scienze|storia|ginnastica|sostegno)\b))" + _DOPO)


def _segna(piatto: str) -> str:
    """La frase con § dove c'e' un nome da solo («Marco», «la Giulia», «zia Carla», «papà») e ¤ dove c'e' uno di cui si dice solo il
    mestiere o il titolo («l'idraulico», «la maestra di Tommaso», «il signor Rossi»). I personaggi restano come sono."""
    return _UN_MESTIERE.sub("¤", _CON_TITOLO.sub("¤", _NOME_DA_SOLO.sub("§", piatto)))


# ------------------------------------------------------------------------------------------------ cosa si dicono
_SENTITI = r"(?:(?:ri)?(?:scritt|rispost|chiamat|telefonat|mandat|girat|cercat)|inviat|inoltrat|contattat|confermat|avvisat|visualizzat)[oaie]"
_DETTO = (r"(?:" + _SENTITI + r"|(?:(?:ri)?(?:dett|chiest)|promess|avvertit|consigliat|propost|riferit|raccontat|spiegat|prestat|invitat|regalat|portat|restituit)[oaie]|"
          r"dato (?:buca|retta|il|la|un|una|appuntamento)|fatto (?:sapere|avere|vedere|gli auguri|un regalo|una sorpresa))\b")
_MI_HA = r"\b(?:mi|ci|[mc]e l[oaie]|[mc]e ne|[mc]e l'|[mc]') ?(?:ha|hanno|aveva|avevano|avra|avranno) (?:\w+ ){0,2}?"
_POCO = r"(?:gia |ancora |poi |mai |" + _ORA + r" )?"
_AIUTI = r"(?:(?:non|mi|ci|ti|si|gia|ancora|poi|mai|ha|hanno|aveva|e|deve|vuole|" + _ORA + r") ){0,4}"
_DICE = r"(?:" + _DETTO + r"|\b(?:dic(?:e|ono)|scriv(?:e|ono)|rispond(?:e|ono)|vuole|vogliono|voleva|viene|vengono|verra|arriva|passa|torna|passat[oa]|arrivat[oa]|disdett[oa]|disdire|offes[oa]|arrabbiat[oa]|lamentat[oa])\b)"
_FA = r"\b(?:" + _VERBI + r"|fatto|ha|aveva|nat[oa]|chi e)\b"
_FATTO_VIVO = r"(?:(?:ri)?(?:scritto|risposto|chiamato|telefonato)|avvisato|confermato|disdetto|accettato)"

_PARLA = re.compile(
    _MI_HA + _DETTO + r"|"
    r"\bmi (?:vuole|vogliono|voleva|volevano|rispond(?:e|ono)|scriv(?:e|ono)|mandano|chiamano|dev(?:e|ono)|dic(?:e|ono)\b(?! (?:a che|che|chi|cosa|come|dove|quando|quant\w|qual\w?|se|il|lo|la|i|gli|le|un|una)\b))\b|"
    r"\b(?:mi|ci) sta(?:nno)? (?:scrivendo|cercando|chiamando|rispondendo|aspettando)\b|\bchi (?:mi|ci) (?:cerca|chiama|scrive|vuole)\b|\b(?:da|di|con) me\b|"
    r"\b(?:ho|abbiamo|avevo) (?:\w+ )?(?:scritto|risposto|detto|chiesto|mandato|inviato|chiamato|telefonato|prestato|promesso) (?:a|ad|al|allo|alla|all')\b|"
    # Soldi, impegni e appuntamenti fra loro.
    r"\bquanto (?:gli |le )?devo (?:ancora )?(?:(?:ri)?dare |restituire )?(?:a|ad|al|allo|alla|all'|ai|agli|alle)\b|\b(?:vederci|incontrarci|sentirci|incontrarmi|aspettarmi|richiamarmi)\b|"
    r"\b(?:a|con) chi (?:devo|dovevo|dobbiamo) (?:rispond|scriv|telefon|richiam|veder|incontr|parl)|\bcosa (?:devo|dovevo|dobbiamo) fare " + _ORA + r"\W*$|\b[mc]e l[oaie']? ?(?:ho|abbiamo|avevo)\b|"
    # Uno che conosce: «cosa ha detto mamma?», «Marco viene stasera?», «ha chiamato l'avvocato?», «niente da Federica?»
    r"(?:" + _DICE + "|" + _FA + ") " + _POCO + r"(?:a |con |di )?§|§ " + _AIUTI + "(?:" + _DICE + "|" + _FA + ")|" + _DICE + " " + _POCO + "¤|¤ " + _AIUTI + _DICE + r"|§ (?:e|ha) .{2,40}\b(?:ha|e) " + _FATTO_VIVO +
    r"|\b(?:niente|nulla|notizie|novita|rispost[ae]|posta|sentit[oaie]) (?:da|di|con|per)(?: ?[§¤]|(?:l|lla|ll') ?" + _MESTIERI + r")|"
    # «Rossi ha scritto?», «ha risposto Brambilla?»: se si e' fatto vivo, senza dire altro. «Il Gattopardo chi l'ha scritto?» no.
    r"(?<!')\b(?:ha|hanno) " + _POCO + _FATTO_VIVO + r"\W*$|^(?:(?:e|ma|poi|allora|quindi) )?(?:ha|hanno) " + _POCO + _FATTO_VIVO + r" \w+\W*$|"
    # Le sue chat e i suoi fogli.
    r"\bchat non lett|\bha (?:gia )?visualizzat|\bstato (?:di|su) whatsapp\b|\bnell[ae] foto\W*$|"
    r"\b(?:scritt[oaie]|c'e) (?:nel|nella|nell'|sul|sulla) (?:contratto|documento|file|pdf|foglio|referto|verbale|cartella)\b(?! collettiv| nazional)|"
    r"\bwho (?:texted|called|messaged|wrote|emailed|phoned|rang) (?:to )?me\b|\b(?:tell|told|text(?:ed)?|call(?:ed)?|wr[io]te|written|messaged?|answer(?:ed)?|owes?|sen[dt]|ask(?:ed)?|to) me\b|"
    r"\b(?:did|has) \w+(?: \w+)? (?:repl(?:y|ied)|text(?:ed)?|call(?:ed)?|answer(?:ed)?)\b")

# Il livello senza dubbi. Con una di queste parole la risposta puo' stare sul web: «cosa rischio se mi hanno mandato un virus?», «e' una truffa?»
_SERVE_ALTRO = re.compile(r"\b(?:rischi\w*|faccio|posso|devo|puo|vuol|signific\w+|succede|truff\w+|virus|reato|legale|denunci\w+|rimbors\w+|reclamo|multa)\b")
_IN_MEZZO = r"(?:(?!(?:se|quando|che|perche|come|devo|posso|fare|faccio|succede|rischi\w*|vuol|signific\w+|e|ma)\b)[\w'§¤]+ ){0,4}?"
_A_ME = (r"(?:\b(?:mi|me l[oaie]|me ne|me l'|m') ?(?:ha|hanno|aveva|avevano) (?:\w+ ){0,2}?" + _DETTO + r"|\b(?:ci|ce l[oaie]|ce l') ?(?:ha|hanno|aveva|avevano) (?:\w+ )?"
         r"(?:(?:ri)?(?:scritt|rispost|mandat|chiamat|telefonat|girat)|inviat|inoltrat)[oaie]\b)")
_MI_HA_CERCATO = r"\b(?:mi|ci|me l[oaie]|me l') ?(?:ha|hanno) (?:gia |ancora |poi |mai |piu )?" + _SENTITI + r"\b"
_NIENT_ALTRO = r"(?![^?]*\b(?:che|cosa|come|quando|quant[oaie]|qual[ei]?|perche|dove|chi|e vero|posso|devo|puo|se|ma)\b)[^,;:?]{0,60}"
_SE = r"(?:(?:dimmi|dirmi|controlla|guarda|verifica|vedi|sai|sapere|vedere|controllare) se )"
_IL_GRUPPO = (r"\b(?:nel|nei|dal|sul|nella|nelle|dalla|sulla) (?:grupp[oi]|chat)(?: (?:whatsapp|di whatsapp))?(?: (?:di |del |della |dei |delle |degli )?(?:§|calcetto|calcio|famiglia|class[ei]|"
              r"amic\w+|genitori|mamme|condominio|colleg\w+|palestra|squadra|lavoro|ufficio|scuola|asilo|fantacalcio|parenti|cugin\w+)\b[^?]{0,30}|\W*$|\?)")
_CHIEDE = re.compile(
    r"\b(?:cosa|chi|quando|a che ora|quante volte|dove|qual[ei]|quant[ie])\b " + _IN_MEZZO + _A_ME + r"|^(?:[\w§¤]+ )?che (?:\w+ )?" + _A_ME + r"|"
    r"\bultim[aoei] (?:\w+ )?che " + _A_ME + r"|"
    r"^(?:[\w'§¤]+ ){0,4}?(?:" + _SE + r"(?:[\w'§¤]+ ){0,2}?)" + _MI_HA_CERCATO + _NIENT_ALTRO + r"(?:\?|$)|"
    r"^(?:(?!(?:se|quando|che|perche|come|cosa|chi|dove)\b)[\w'§¤]+ ){0,3}?" + _MI_HA_CERCATO + r"(?:" + _NIENT_ALTRO + r"\?| qualcuno\b[^,;:?]{0,40}$)|\bqualcuno " + _MI_HA_CERCATO + r"|"
    r"(?<!chi )(?<!')\b(?:ha|hanno) " + _POCO + _SENTITI + r" [§¤]" + _NIENT_ALTRO + r"(?:\?|$)|[§¤] " + _AIUTI + _SENTITI + r"\b" + _NIENT_ALTRO + r"\?|"
    r"\bcosa (?:ti |gli |le |vi )?(?:ha|hanno) " + _DETTO + r" [§¤](?: " + _ORA + r")?\W*$|"
    r"\b(?:scritt|(?<!si )scriv|rispost|rispond|dett|dice|dicono|mandat|parla|novita|di nuovo|decis)\w*\b[^?.!]*" + _IL_GRUPPO + r"|"
    r"\b(?:ha|hanno) (?:\w+ )?(?:scritto|risposto|mandato|inviato|inoltrato|girato)\b[^?.!]*\b(?:su|da|in) whatsapp\b(?! business)|"
    r"\bwho (?:texted|called|messaged|wrote|emailed|phoned|rang) (?:to )?me\b|\bwhat did [\w§¤]+(?: \w+)? (?:say to|tell|text|write(?: to)?|send|message|ask) me\b")

# «Mi hanno detto che il bonus finisce a dicembre, è vero?»: la domanda e' sul bonus. Chi l'ha detto non serve a cercare.
_CHI_LO_DICE = re.compile(r"(?i)^(?:(?!(?:cosa|che|chi|quando|dove|come|perch.|quant.|qual.?|e|ma)\b)[\w'.]+ ){0,5}?(?:mi|ci) (?:ha|hanno|aveva|avevano) (?:gi. )?"
                          r"(?:detto|scritto|raccontato|spiegato|assicurato|confermato|riferito) che (?=\w)")


def senza_chi_lo_dice(testo: str) -> str:
    return _CHI_LO_DICE.sub("", testo)


def parla_di_loro(piatto: str) -> bool:
    """Riguarda persone che conosce lui, o cose fra loro: l'app non la cerca da sola."""
    return _PARLA.search(_segna(senza_chi_lo_dice(piatto))) is not None or conoscenti_lingue.parla(piatto)


def chiede_di_loro(piatto: str) -> bool:
    """Chiede proprio chi l'ha cercato, o cosa gli hanno scritto o detto: sul web non si cerca."""
    return not _SERVE_ALTRO.search(piatto) and (_CHIEDE.search(_segna(senza_chi_lo_dice(piatto))) is not None or conoscenti_lingue.chiede(piatto))


# Accanto alla domanda. Senza, a «cosa mi ha risposto Marco?» l'AI non sapeva dove si guarda: le istruzioni su WhatsApp non c'erano.
DOVE_SI_GUARDA = ("\n\n[Nota automatica, non dell'utente: chiede di messaggi, chiamate o cose dette fra lui e chi conosce. Sul web non ci sono: non cercarle "
                  "li'. Guarda con gli strumenti che hai, se servono: memoria, conversazioni passate, posta se e' collegata. WhatsApp, Telegram e le altre "
                  "chat da qui non le vedi: se la risposta sta li' dillo in una frase, e di' che le leggi da Jack Code (dal piano Plus) con Jack acceso su "
                  "un suo PC. Gli SMS e le chiamate del telefono non li vedi mai. Non dire di aver guardato dove non hai guardato.]")
# Al posto dei risultati, quando e' l'AI a chiederli.
NON_SI_CERCA = ("NON CERCATO: e' una domanda su messaggi, chiamate o cose dette fra l'utente e chi conosce. Sul web la risposta non c'e', e la frase non "
                "deve uscire da Jack. Rispondi con quello che sai, o guarda con gli altri strumenti che hai; se non la trovi dillo, senza dire di aver "
                "cercato sul web.")
