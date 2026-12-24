"""Gli errori sicuri di un testo da correggere: li trova un programma.

«Volevo sapere se c'è l'ho fatta a superare l'esame» un'AI gratuita l'ha corretto in «volevo sapere se l'ho fatta e se ho superato l'esame»: un errore solo, e la
frase non era piu' la sua (24/12/2026). Quelli che si riconoscono senza capire la frase («c'è l'ho», «qual'è», «un pò», «ha ritirare», «non o capito») li trova il
programma. nota() li dice all'AI prima che scriva, correggi() controlla che nel testo corretto non ce ne siano piu'.

Solo i casi in cui la forma scritta e' sempre sbagliata: «se potrei», «pero» dopo un articolo o «avvolte in una coperta» restano a chi capisce la frase.
"""
from __future__ import annotations

import re

_FATTO = (r"(?:fatt[oaie]|dett[oaie]|dat[oaie]|stat[oaie]|vist[oaie]|pres[oaie]|mess[oaie]|pers[oaie]|rott[oaie]|scritt[oaie]|lett[oaie]|chiest[oaie]|rispost[oaie]|apert[oaie]|chius[oaie]|"
          r"vint[oaie]|offert[oaie]|decis[oaie]|spes[oaie]|scelt[oaie]|mort[oaie]|rimast[oaie]|success[oaie]|corrett[oaie]|promess[oaie]|\w{2,}(?:at|ut|it)[oaie])")
_FATTO_O = _FATTO.replace("[oaie]", "o")   # «che ai dati» e' giusto, «che ai dato» no
_FATTO_AEI = _FATTO.replace("[oaie]", "[aei]")
_PICCOLO = r"(?-i:(?!sabato)(?=[a-zà-ù]))"   # «io o Renato» no
_GIA = r"(?:(?:già|gia'?|mai|ancora|sempre|appena|anche|solo|proprio|quasi|pure|subito|poi|tutto|più|piu'?) )?"   # «gli o già detto»
_COL_APOSTROFO = r"(?-i:(?!i[aeou])[aeiouàèéìòù][a-zàèéìòù]{2,}|h(?:otel|obby|amburger|andicap)\b)"
_FARE = (r"(?:far|dir|dar|star|andar|veder|mangiar|ber|prender|ritirar|comprar|pagar|chiamar|parlar|lavorar|studiar|dormir|giocar|trovar|cercar|portar|lasciar|metter|legger|scriver|aprir|chiuder|uscir|entrar|venir|tornar|partir|arrivar|aspettar|chieder|risponder|pulir|cucinar|correr|guidar|aiutar|finir|iniziar|cominciar|spedir|mandar|inviar|consegnar|firmar|cambiar|provar|imparar|capir|sentir|ascoltar|guardar|cenar|pranzar|viver|abitar|superar|passar|restar|rimaner|scender|salir|preparar)"   # l'infinito, e con un pronome attaccato: «vado ha prenderlo»; «ha diversi amici» no
         r"(?:e|mi|ti|ci|vi|lo|la|li|le|gli|ne|si)")
_SOSTANTIVI_CON_UN = r"(?:altro|uomo|amico|anno|esame|albergo|aereo|ufficio|errore|appuntamento|amore|esempio|incontro|orario|ospite|animale|albero|evento|indirizzo|invito|articolo|accordo|aiuto|affare|abbonamento|annuncio|incidente|impiegato|operaio|attimo|ordine)"
_SOSTANTIVI_CON_UNA = (r"(?:altra|amica|idea|ora|auto|email|offerta|opera|agenzia|azienda|assicurazione|occasione|esperienza|estate|isola|arancia|infermiera|operazione|informazione|emergenza|applicazione|"
                       r"opportunità|attività|università|insalata|aranciata|uscita|entrata|iniziativa|impresa|intervista|ipotesi|immagine|influenza|etichetta|eccezione|escursione|anima|ombra|onda|aula|"
                       r"indicazione|indagine|esigenza|automobile|analisi|alternativa|assenza|attesa)")
_CONGIUNTIVI = {"avrei": "avessi", "avresti": "avessi", "avrebbe": "avesse", "avremmo": "avessimo", "avreste": "aveste", "avrebbero": "avessero",
                "sarei": "fossi", "saresti": "fossi", "sarebbe": "fosse", "saremmo": "fossimo", "sareste": "foste", "sarebbero": "fossero",
                "potrei": "potessi", "potresti": "potessi", "potrebbe": "potesse", "potremmo": "potessimo", "potreste": "poteste", "potrebbero": "potessero",
                "vorrei": "volessi", "vorresti": "volessi", "vorrebbe": "volesse", "saprei": "sapessi", "sapresti": "sapessi", "dovrei": "dovessi", "dovresti": "dovessi", "dovrebbe": "dovesse",
                "verrei": "venissi", "verresti": "venissi", "verrebbe": "venisse", "farei": "facessi", "faresti": "facessi", "farebbe": "facesse", "andrei": "andassi", "andresti": "andassi", "andrebbe": "andasse"}
_PAROLE = {   # scritte cosi' sono sbagliate sempre
    "pultroppo": "purtroppo", "purtoppo": "purtroppo", "propio": "proprio", "propia": "propria", "propri'o": "proprio", "propiamente": "propriamente", "propietario": "proprietario", "propietà": "proprietà",
    "daccordo": "d'accordo", "sopratutto": "soprattutto", "sopprattutto": "soprattutto", "sopprattuto": "soprattutto", "aereoporto": "aeroporto", "areoporto": "aeroporto", "metereologico": "meteorologico", "metereologia": "meteorologia",
    "metereologiche": "meteorologiche", "eccezzionale": "eccezionale", "eccezzionali": "eccezionali", "eccezzione": "eccezione", "efficente": "efficiente", "efficenti": "efficienti", "efficenza": "efficienza",
    "sufficente": "sufficiente", "sufficenti": "sufficienti", "sufficenza": "sufficienza", "insufficente": "insufficiente", "deficente": "deficiente", "coscenza": "coscienza", "conoscienza": "conoscenza",
    "conoscienze": "conoscenze", "scenza": "scienza", "scenze": "scienze", "ingegniere": "ingegnere", "ingegnieri": "ingegneri", "igene": "igiene", "igenico": "igienico", "esterefatto": "esterrefatto",
    "beneficienza": "beneficenza", "entusiasto": "entusiasta", "altretanto": "altrettanto", "abastanza": "abbastanza", "arriverderci": "arrivederci", "accellerare": "accelerare", "accellera": "accelera",
    "accelleratore": "acceleratore", "qualcun'altro": "qualcun altro", "nessun'altro": "nessun altro", "ciascun'altro": "ciascun altro", "tutt'ora": "tuttora", "dasse": "desse", "stasse": "stesse", "dassi": "dessi",
    "stassi": "stessi", "vadi": "vada", "venghi": "venga", "venghino": "vengano", "vadino": "vadano", "possino": "possano", "xké": "perché", "xkè": "perché", "xche": "perché", "xché": "perché", "xchè": "perché", "perke": "perché", "perké": "perché",
    "nn": "non", "cmq": "comunque", "sò": "so", "stò": "sto", "stà": "sta", "fà": "fa", "và": "va", "sà": "sa", "quì": "qui", "quà": "qua", "blù": "blu", "trè": "tre", "sè": "sé", "nè": "né", "perche": "perché", "perchè": "perché",
    "poiche": "poiché", "poichè": "poiché", "finche": "finché", "finchè": "finché", "affinche": "affinché", "affinchè": "affinché", "benche": "benché", "benchè": "benché", "anziche": "anziché", "anzichè": "anziché", "macche": "macché", "macchè": "macché", "nonche": "nonché", "nonchè": "nonché",
    "piu": "più", "gia": "già", "puo": "può", "cio": "ciò", "cioe": "cioè", "cosi": "così", "citta": "città", "qualita": "qualità", "verita": "verità", "novita": "novità", "realta": "realtà", "societa": "società", "attivita": "attività",
    "possibilita": "possibilità", "liberta": "libertà", "universita": "università", "difficolta": "difficoltà", "felicita": "felicità", "lunedi": "lunedì", "martedi": "martedì", "mercoledi": "mercoledì", "giovedi": "giovedì", "venerdi": "venerdì", "caffe": "caffè",
    "ogniuno": "ognuno", "ogn'uno": "ognuno", "vabbene": "va bene", "apparte": "a parte", "daltronde": "d'altronde", "daltra": "d'altra", "innanzittutto": "innanzitutto", "inanzitutto": "innanzitutto", "eccettera": "eccetera",
    "approposito": "a proposito", "appropposito": "a proposito", "adirittura": "addirittura", "addiritura": "addirittura", "bisognia": "bisogna", "montagnia": "montagna", "socquadro": "soqquadro", "squola": "scuola", "subbito": "subito",
    "sabbato": "sabato", "raggione": "ragione", "staggione": "stagione", "immaggine": "immagine", "dificile": "difficile", "diferenza": "differenza", "uficio": "ufficio", "afitto": "affitto", "apartamento": "appartamento",
    "apuntamento": "appuntamento", "atenzione": "attenzione", "acordo": "accordo", "necesario": "necessario", "posibile": "possibile", "imposibile": "impossibile", "ocasione": "occasione", "sucesso": "successo",
    "cè": "c'è", "hò": "ho", "hà": "ha", "hai'": "hai", "fù": "fu", "nò": "no", "ventitre": "ventitré", "trentatre": "trentatré",
    "bensi": "bensì", "potra": "potrà", "verra": "verrà", "avra": "avrà", "dovra": "dovrà"}

_REGOLE: list[tuple[re.Pattern, str]] = [(re.compile(r"(?i)" + r), s) for r, s in (
    (r"\bc\s?['’]\s?[eèé]['’]?\s+l\s?['’]\s?(?=(?:ho|hai|ha|abbiamo|avete|hanno|avev\w+|avr\w+|avess\w+)\b)", "ce l'"),
    (r"\bce lo (?=fatt[ao]\b)", "ce l'ho "),
    (r"\bc\s?['’]\s?[eèé]['’]? (?=ne\b)(?!ne [^.!?\n]{2,40}\bne\b)", "ce "),   # «non c'è ne pane ne latte» e' «né… né»
    (r"\bc\s?['’]\s?[eèé]['’]? la (?=(?:faccio|fai|fa|facciamo|fate|fanno|farò|farai|farà|faremo|farete|faranno|feci|facevo|faceva|posso fare|puoi fare|può fare)\b)", "ce la "),
    (r"\bce n[èé]\b", "ce n'è"),
    (r"\ba mezzo giorno\b(?! (?:di|dal|dalla|da qui|e mezzo|al(?:la)?|a|ogni)\b)", "a mezzogiorno"),
    (r"\ba mezza notte\b", "a mezzanotte"),
    (r"\bfin['’] ?ora\b", "finora"),
    (r"\bsta (sera|mattina|notte)\b(?! e )", r"sta\1"),
    (r"\bal meno (?=(?:\d|un[oa]?|due|tre|quattro|cinque|sei|dieci|venti|che|fino|per|mi|ci|dimmi|fammi)\b)", "almeno "),
    (r"(?:^|(?<=[.!?,;:\n] )|(?<=\n)|(?<=\bnon )|(?<=\be )|(?<=\bche )|(?<=\bdove )|(?<=\bquando )|(?<=\bieri )|(?<=\bpoi )|(?<=\bma )|(?<=\bse )|(?<=\bgià )|(?<=\bperché ))cera (?=(?:una volta|tanta|molta|troppa|poca|gente|nessuno|qualcuno|qualcosa|niente|anche)\b)", "c'era "),
    (r"\bchiaccher(?=\w)", "chiacchier"),
    (r"\b(\w+)zzion(?=(?:[ei]|al[ei]|are|at[oaie]|arsi)\b)", r"\1zion"),
    (r"\b(\w*[aeiou])bbil(?=(?:[ei]|ità|mente)\b)", r"\1bil"),
    (r"\b(?!sci|risci|cuci|scuci|ricuci)(\w+[cg])ier(?=(?:ò|à|ai|emo|ete|anno|ei|ebbe|esti|emmo|este|ebbero)\b)", r"\1er"),
    (r"(?-i:\baqu(?=ist|a\b|azzon|edott))", "acqu"),
    (r"\bce (?=(?:un[oa]?|un['’]\w+|il|qualcuno|qualcosa|nessuno|niente|nulla|stat[oa]|tant[oa]|molt[oa]|poc[oa]|sempre|ancora|bisogno|da)\b)", "c'è "),
    (r"\b(qualcos|dov|com|cos) ?['’] ?[eé]['’]?(?=[\s?.,;:!»\"]|$)", r"\1'è"),
    (r"\bqual ?['’] ?[eé]['’]?(?=[\s?.,;:!»\"]|$)", "qual è"),
    (r"\bqual['’] ?(è|era|erano)\b", r"qual \1"),
    (r"\bun p[oò](?![\w'’])", "un po'"),
    (r"(?<![\w'’])e['’](?=\s)", "è"),
    (rf"\bha (?={_FARE}\b)", "a "),
    (r"(\b(?:and|vad|ven|torn|vien|arriv|rest|rimas|port)\w+) ha (?=(?:casa|scuola|lavoro|letto|pranzo|cena|teatro|tavola|piedi|messa)\b)", r"\1 a "),
    (rf"(\b(?:mi|ti|ci|vi|gli) )a (?={_GIA}{_PICCOLO}{_FATTO}\b)", r"\1ha "),
    (rf"(\b(?:si|non|ne) )a (?!letto(?: (?:con|presto|tardi|alle|da|senza|prima)\b|[.,;!?]|$))(?={_GIA}{_PICCOLO}{_FATTO_O}\b)", r"\1ha "),
    (rf"(\b(?:mi|ci|gli|non|ne|tu|che) )ai (?={_GIA}{_PICCOLO}{_FATTO_O}\b)", r"\1hai "),
    (rf"\bl['’] ?a (?={_FATTO}\b)", "l'ha "),
    (rf"(\b(?:mi|ti|ci|vi|gli|le|non|ne|che|io) )o (?={_GIA}{_PICCOLO}{_FATTO}\b)", r"\1ho "),
    (rf"(\b(?:e|ma|poi|quando|se|perch[eéè]|cosa|quindi|allora|dove|ieri|oggi|stamattina|stasera) )o (?={_GIA}{_PICCOLO}{_FATTO_O}\b)", r"\1ho "),
    (rf"\bl['’] ?o (?={_FATTO}\b)", "l'ho "),
    (rf"(\b(?:mi|ti|ci|vi|gli|non|ne|si) )anno (?={_GIA}{_PICCOLO}{_FATTO}\b)", r"\1hanno "),
    (rf"(?<!ora )(?<!ore )(?<!volta )(?<!volte )(?<!giorni )(?<!mesi )(?<!euro )(?<!settimane )(?<!kwh )(?<!litri )(?<!chili )(?<!metri )(?<!mila )(?<!milioni )(?<!persone )(?<![\d€%] )\bl['’]anno (?!passat|scors|trascors|finit|iniziat|cominciat|dedicat|appena)(?={_FATTO_AEI}\b)", "l'hanno "),
    (rf"(?<!ora )(?<!ore )(?<!volta )(?<!volte )(?<!giorni )(?<!mesi )(?<!euro )(?<!settimane )(?<!kwh )(?<!litri )(?<!chili )(?<!metri )(?<!mila )(?<!milioni )(?<!persone )(?<![\d€%] )(?:(?<=\bche )|(?<=\bnon )|(?<=\bme )|(?<=\bte )|(?<=\bce )|(?<=\bve )|(?<=\bse )|(?<=\bchi )|(?<=\bgià )|(?<=\btutti )|(?<=\bloro ))l['’]anno (?!passat|scors|trascors|finit|iniziat|cominciat|dedicat|appena)(?={_FATTO_O}\b)", "l'hanno "),
    (r"\b(te|ve) lo (?=(?:detto|dato|fatto|mandato|scritto|portato|chiesto|spiegato|ripetuto|promesso|prestato|regalato|comprato)\b)", r"\1 l'ho "),
    (r"\bglielo (?=(?:detto|dato|fatto|mandato|scritto|portato|chiesto|spiegato|ripetuto|promesso|prestato|regalato|comprato)\b)", "gliel'ho "),
    (rf"\bun['’] ?(?={_SOSTANTIVI_CON_UN}\b)", "un "),
    (rf"\bun (?={_SOSTANTIVI_CON_UNA}\b)|\buna (?!email){_PICCOLO}(?={_SOSTANTIVI_CON_UNA}\b)", "un'"),
    (rf"\b(de|ne|su|a|da)l (?={_COL_APOSTROFO})", r"\1ll'"),
    (rf"\b(que|be)l (?={_COL_APOSTROFO})", r"\1ll'"),
    (rf"\bil (?={_COL_APOSTROFO})", "l'"),
    (r"(?<!\bgli )(?<!\bi )(?<!\bai )(?<!\bdei )(?<!\bsui )(?<!\bquei )(?<!\btuoi )(?<!\bsuoi )(?<!\bmiei )(?<!\bmolti )(?<!\balcuni )\b(de|ne|su)i (?=(?-i:(?!i[aeou])[aeiou][a-zàèéìòù]*(?<![zsg]ion)i)\b)", r"\1gli "),
    (r"\b((?:miei|tuoi|suoi|nostri|vostri|ex) )collegi\b", r"\1colleghi"),
    (r"\bd['’]avanti\b", "davanti"),
    (r"(\b(?:tutto|sono|siamo|sei|è|siete) )apposto\b", r"\1a posto"),
    (r"\bavvolte\b(?= (?:mi|ti|ci|vi|si|gli|le|lo|la|non|capita|succede|penso|vado|faccio|sono|è|ho|mangio|dormo)\b)", "a volte"),
    (r"(\b(?:non|che|cosa|cosa mi|cosa ci) )centr(?=(?:a|o|i|ano|ava|avano)\b\s*(?:niente|nulla|con|molto|poco|qualcosa|proprio|assolutamente|[?.,!;»]|$))", r"\1c'entr"),
)]
_RE_PAROLA = re.compile(r"(?<![\w'’@./#-])(?:" + "|".join(sorted((re.escape(p).replace("'", "['’]") for p in _PAROLE), key=len, reverse=True)) + r")(?![\w'’@/]|\.\w|\s?(?:[=<>_]|(?-i:IS|IN|LIKE)\b))", re.IGNORECASE)   # «WHERE citta = 'Pisa'» e' codice
_RE_PERO = re.compile(r"(?i)(?<!\bun )(?<!\bil )(?<!\bdel )(?<!\bal )(?<!\bsul )(?<!\bdal )(?<!\bdi )\bpero\b(?= )")
_RE_SE_AVREI = re.compile(r"(?i)\bse ((?:\w+ ){0,3}?)(" + "|".join(_CONGIUNTIVI) + r")\b(?=[^.!?\n]{3,120}\b\w+(?:rei|resti|rebbe|remmo|reste|rebbero)\b)")
_RE_CHIEDE_SE = re.compile(r"(?i)\b(?:so|sai|sa|sapere|sapevo|chied\w+|domand\w+|dimmi|dirmi|ved\w+|cap\w+|anche|come|decid\w+|dic\w+|conferm\w+|ricord\w+|sicur\w+|chiar\w+|verific\w+|controll\w+|valut\w+|pens\w+|inform\w+|spieg\w+|dubbi\w*|import\w*|indic\w+|scriv\w+|comunic\w+|fa\w* sapere)\s*$")


# In spagnolo «del amor» e «pero» sono giusti, in francese «il avait».
_RE_ALTRA_LINGUA = re.compile(r"(?i)\b(?:el|los|las|que|por|para|muy|está|hola|gracias|est|et|les|des|une|pas|je|vous|nous|dans|pour|avec|the|and|is|you|for|with|this|that|um|uma|não|você|und|der|die|das|ist|nicht)\b")


_RE_SPAGNOLO = re.compile(r"(?i)\b(?:el|los|las|que|por|para|muy|es|yo|puedo|puede|quiero|tengo|tiene|está|estoy|perro)\b")


def altra_lingua(testo: str) -> bool:
    return len(_RE_ALTRA_LINGUA.findall(testo)) >= max(3, len(testo) // 80)


def _come(prima: str, dopo: str) -> str:
    """Con la maiuscola di prima."""
    return dopo[:1].upper() + dopo[1:] if prima[:1].isupper() else dopo


def _cambi(testo: str) -> list[tuple[int, int, str]]:
    """(da, a, giusto), dal primo all'ultimo, senza sovrapposizioni."""
    if altra_lingua(testo):
        return []
    fuori = []
    for regola, giusto in _REGOLE:
        fuori += [(m.start(), m.end(), _come(m[0], m.expand(giusto))) for m in regola.finditer(testo)]
    fuori += [(m.start(), m.end(), _come(m[0], _PAROLE[m[0].lower().replace("’", "'")])) for m in _RE_PAROLA.finditer(testo)]
    fuori += [(m.start(), m.end(), _come(m[0], "però")) for m in _RE_PERO.finditer(testo) if not _RE_SPAGNOLO.search(testo)]
    for m in _RE_SE_AVREI.finditer(testo):
        if not _RE_CHIEDE_SE.search(testo[max(0, m.start() - 30):m.start()]):
            fuori.append((m.start(2), m.end(2), _CONGIUNTIVI[m[2].lower()]))
    tenuti, fine = [], -1
    for da, a, giusto in sorted(fuori, key=lambda c: (c[0], -c[1])):
        if da >= fine and testo[da:a] != giusto:
            tenuti.append((da, a, giusto))
            fine = a
    return tenuti


def correggi(testo: str) -> str:
    """Il testo senza gli errori sicuri."""
    for da, a, giusto in reversed(_cambi(testo[:8000])):
        testo = testo[:da] + giusto + testo[a:]
    return testo


def nota(testo: str) -> str:
    """Quelli trovati, con la parola che segue, da mettere accanto alla domanda. "" se non ce ne sono."""
    trovati = {}
    for da, a, giusto in _cambi((testo or "")[:8000]):
        fine = a + re.match(r"\s*[\w'’]*" if testo[a - 1] in " '’" or a - da < 3 else r"[\w'’]*", testo[a:]).end()
        trovati.setdefault(testo[da:fine], giusto + testo[a:fine])
    if not trovati:
        return ""
    return ("\n\n[Nota dell'app, da seguire senza citarla. Errori sicuri del testo, trovati da un programma: " + "; ".join(f"«{p}» → «{d}»" for p, d in list(trovati.items())[:12])
            + ". Correggili così, cerca gli altri, e il resto lascialo parola per parola com'è.]")
