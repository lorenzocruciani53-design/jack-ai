"""«Mettimi in ordine la cartella: i certificati in Certificati, le ricevute in Ricevute…»: ogni file al posto suo, e nessuno dimenticato (25/12/2026).

Provando Jack con un'AI vera: ventinove file da dividere in cinque cartelle. «scan0031.pdf» era un certificato, e restava fuori perche' dal nome non si capisce; le foto del torneo finivano in Foto,
e lui aveva detto «tutto quello che riguarda il torneo, di qualsiasi tipo, insieme»; e alla fine «non c'e' altro da spostare», con sei file ancora li'.
Qui, senza AI:
- le regole si prendono dalle parole dell'utente (che cosa, in che cartella, che cosa non va toccato), in sei lingue;
- di ogni file si guarda il nome, il tipo e, se non basta, quello che c'e' scritto dentro;
- sotto l'elenco della cartella ci sono le chiamate gia' pronte, e quello che resta fuori con il perche';
- prima di dire «fatto» si confronta con quello che e' stato spostato davvero.
Se l'utente non ha dato regole le decide l'AI: qui si guarda solo che alla fine non resti fuori niente senza dirlo. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import bisect
import fnmatch
import functools
import json
import re

from . import nomi_da_esempio, numeri_in_ordine, scritte_foto, venduti_a_prezzo
from .quale_riga import liscio

_RIORDINA = re.compile(
    r"(?i)\b(?:(?:ri)?mett\w*(?: \w+){0,5} (?:in ordine|a posto)|(?:un po['’ ]+)?d['’]ordine|riordin\w+|ordina(?:re|mi|mel[aioe]|l[aioe])?\b|sistem(?:a|are|ami|al[aioe]|amel[aioe])\b|organizz\w+|smist\w+|raggrupp\w+|suddivid\w+|divid\w+|"
    r"separa\w*|archivi(?:a|are|ami|al[aioe])\b|tidy|sort\b|organi[sz]e|clean up|declutter|aufräum\w*|räum\w*|ordne\w*|sortier\w*|orden(?:a|ar|ame|e)\b|organiza\w*|range[rz]?\b|trie[rz]?\b|classe[rz]?\b|arrum\w+|spost\w+|move\b|verschieb\w*|"
    r"déplace\w*|mueve\w*|mova\w*|mett\w+|put\b)")
_IN = r"(?:in|nella|nel|nell['’]|dentro(?: (?:a|la|alla))?|into|inside|to|en|dans|em|na|no|nach|auf|→|->|=>)"
_ART = r"(?:(?:una|un['’]?|la|l['’]|a|an|the|une?|le|eine[rnm]?|de[nrm]|die|das|el|uma|sua|its|own|their|propria|apposita|nuova|altra|new|separate|neue[nr]?|nouveau|nouvelle|nueva|nova)\s*)"
_CARTELLA = r"(?:cartella|sottocartella|cartelletta|directory|folder|subfolder|ordner|unterordner|dossier|sous-dossier|carpeta|subcarpeta|pasta|subpasta)"
_CHIAMATA = r"(?:chiamat[ao]|che si chiam[ai]|di nome|called|named|namens|appel[ée]e?|nomm[ée]e?|llamada|de nombre|chamada)"
# «In corso», «Da pagare», «Non ancora letti»: la parola che viene dopo fa parte del nome. Prima nasceva una cartella «In» (26/12/2026).
_NON_NEL_NOME = (r"(?:e|ed|o|od|che|anche|mentre|ma|però|pero|perch[ée]|quell\w|quest\w|gli|le|i|la|il|lo|se|su|sul|sull\w|sui|nel|nell\w|nei|dentro|con|dal|dall\w|poi|invece|insieme|tutt\w|cos[iì]|grazie|and|the|on|then|while|"
                 r"mett\w+|spost\w+|lasci\w+|qualunque|qualsiasi|comunque|indipendentemente|(?:di|a|in)[ \t]{1,3}(?:qualunque|qualsiasi|prescindere|ogni)|cio[eè]|ossia|ovvero|sempre|senza|regardless|whatever|no|even|whether)\b")
_IN_CORSO = (rf"(?-i:(?:In|Da|Per|Con|Senza|Non|Gi[aà]|Quasi|Al|Alla|Dal|Dalla|Di|To|For|Zu|Im|À|En|Por|Para|Sin)[ \t]{{1,3}}(?!{_NON_NEL_NOME})[a-zà-ÿ]{{2,}}(?:[ \t]{{1,3}}(?!{_NON_NEL_NOME}|(?:d[aeiou]|de[li]|dell[aeo]|degli|of|des|do|da|dos|das|von|sull?|sull[ao]|nell?|nell[ao])[ \t]{{1,3}}[^a-zà-ÿ])[a-zà-ÿ]{{2,}}){{0,2}})")   # «la cartella Da ordinare delle Immagini»: «Da ordinare»
# «In Foto subito», «in Carte grazie»: non fanno parte del nome della cartella
_DOPO_IL_NOME = frozenset("""anche ancora assieme insieme invece mentre oppure però pero poi quindi senza sopra sotto dentro dove tranne eccetto salvo sulla sullo sugli sulle ordine base modo maniera adesso domani oggi nella nello nelle negli dalla dalle
della delle dello degli dagli alla alle allo agli quelle quelli quello quella quando perché perche come così cosi grazie tutto tutta tutti tutte intanto dopo prima oltre infine altrimenti fino già gia solo soltanto pure visto dato
siccome qualunque qualsiasi ogni siano fossero cioe cioè ossia ovvero comunque indipendentemente compreso compresa compresi comprese vanno metti mettici mettile mettili metterei voglio vorrei devono deve sono stanno resta restano
lascia questo questa questi queste folder folders directory subfolder cartella cartelle sottocartella ordner dossier carpeta pasta and then with without that which where while when also instead except please thanks from under
inside whatever everything anything they them the plus regardless whichever even whether though anyway egal unabhängig auch selbst quel quels quelles peu même aunque sean independientemente mesmo seja sejam independentemente und
dann mit ohne aber wenn avec sans puis mais aussi dans pour y con para luego subito ora stasera stamattina stanotte appena capito chiaro giusto vero esatto perfetto okay vediamo spero credo penso direi basta funziona dai forza boh
ecco insomma bene meglio magari almeno finché finche purché purche uno una due tre quattro ordinate ordinati divise divisi separate separati raggruppate raggruppati rinominate rinominati sistemate sistemati suddivise suddivisi
incluse inclusi escluse esclusi mescolate mescolati mischiate mischiati sparse sparsi ammucchiate ammucchiati intere interi volta volte nuovamente gli contiene contengono pesa serve servono stesso stessa stessi stesse raccomando
raccomandiamo now today tomorrow thank first too asap right away soon properly together separately sorted dividi dividimi suddividi separa separami smista smistami sistema sistemami ordina ordinami riordina organizza raggruppa crea creami prepara cerca trova guarda controlla leggi apri rinomina cancella elimina copia puoi potresti
bisogna segna scrivi registra tieni aggiungi piove nevica sort split move divide leggere scrivere non nicht not pas nao não column row field sheet bitte jetzt sofort gleich heute morgen danke rein hinein ablegen ein ab an um sind liegen legen verschieben speichern kopieren sortieren maintenant merci demain vite ahora gracias hoy mañana agora
obrigado obrigada hoje amanhã""".split())
_NON_E_DEL_NOME = rf"(?:{'|'.join(sorted(_DOPO_IL_NOME))}|[a-zà-ÿ]{{2,}}mente|[a-zà-ÿ]{{2,}}[ae]ndo[a-z]{{0,4}}|[a-zà-ÿ]{{2,}}iamo)(?!\w)"
# «Esami dati», «Buste paga», «Spese mediche»: la seconda parola e' minuscola, e si leggeva «Esami», «Buste», «Spese» (26/12/2026). Fa parte del nome solo se dopo si cambia discorso.
_POI_ALTRO = (r"[ \t]{0,3}(?:\Z|[.,;:!?()\n»\"”]|(?:e|ed|o|and|und|et|y)[ \t]{1,3}(?:(?:il|lo|la|i|gli|le|un|una|dei|delle|the|those|all|die|der|das|les|las|los|el|as|os|o|in|nel|nella)(?!\w)|l['’]|(?:quell|quest|tutt|mett|spost|lasci)\w)|"
              r"(?:ma|mentre|perch[ée]|però|pero|poi|invece|sul|sulla|sui|nel|nella|nei|nelle|dentro|così|cosi|quando|anche|qualunque|qualsiasi|but|if|because|on|inside|while|aber|wenn|mais|si|mas)(?!\w))")
_ANCORA_UNA = rf"(?:(?<![\d ]) (?!{_NON_NEL_NOME}|{_NON_E_DEL_NOME})(?-i:[a-zà-ÿ]{{3,}}+)(?!['’])(?={_POI_ALTRO}))?"
_DENTRO_A_QUELLA = r"(?:[\\/](?!(?:excel|pdfs?|word|powerpoint|zips?|dwg|csv|jpe?gs?|photos?)\b)(?-i:[A-ZÀ-Ý][\w'’&-]{2,30})(?:\s(?-i:[A-ZÀ-Ý0-9][\w'’&-]{0,30})){0,3}){0,3}"   # «nella cartella Temi/Vecchi»: finivano in «Temi» (1/1/2027)
_NOME = rf"(?:{_IN_CORSO}|" + r"(?-i:[A-ZÀ-Ý0-9][\w'’&.-]*[\w])(?:\s+(?:(?:di|del|della|dei|delle|e|of|the|de|du|des|do|da|and|und|y|et)\s+)?(?!(?:excel|pdfs?|word|powerpoint|zips?|dwg|csv|jpe?gs?|photos?|foto)\b)(?-i:[A-ZÀ-Ý0-9][\w'’&-]*)){0,4}" + _DENTRO_A_QUELLA + _ANCORA_UNA + ")"
_DOVE = re.compile(rf"(?i)(?<![\w/\\]){_IN}\s+(?:{_ART}{{0,3}}(?:{_CARTELLA}\s+)?(?:{_CHIAMATA}\s+)?)(?:[«\"“„]\s*+(?P<a>[^\s»\"”“][^»\"”“\n]{{0,59}}?)\s*+[»\"”“]|(?P<b>{_NOME}))")
_NON_CARTELLE = re.compile(r"(?i)^(?:desktop|scrivania|escritorio|bureau|schreibtisch|download|downloads|scaricati|documenti|documents|pdf|word|excel|powerpoint|jpe?g|png|zip|italia\w*|ingles\w*|english|gennaio|febbraio|marzo|aprile|maggio|"
                           r"giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|june|july|august|september|october|november|december|\d{1,4}|"
                           r"internet|whatsapp|google|chrome|ordine|posto)$")
_RIGUARDA = re.compile(r"(?i)\b(?:riguard\w*|c['’]entra\w*|parl(?:a|ano|i|ino)\b(?: di)?|relativ\w*|(?:ha|hanno) (?:a che fare|a che vedere)(?: con)?|about|relat(?:ed|es|ing)(?: to)?|concern(?:s|ing)?|regarding|(?:has|have|is|are)? ?to do with|"
                       r"betr[ei]ff\w*|(?:zu )?tun hat|concerne\w*|parle\w*(?: de)?|sobre|acerca de|relacionad\w*(?: con)?|relacionad\w*(?: com)?|tiene\w* que ver(?: con)?)\b|\b(?:quello|quelli|ciò|cio['’]|everything|anything)\s{1,3}(?:che (?:è|e['’]|sono)\s{1,3}|that is\s{1,3})?(?:di|del|della|dell['’]|from|of)\s{1,3}(?-i:(?=[A-ZÀ-Ý]))")
_TUTTO = re.compile(r"(?i)\btutt[oaie]\b|\bqualsiasi\b|\bqualunque\b|\bogni\b|\beverything\b|\banything\b|\bwhatever\b|\ball\b|\balles\b|\balle\b|\btout\w*\b|\btod[oa]s?\b|\btudo\b")
_IL_RESTO = re.compile(r"(?i)\b(?:(?:tutto )?il resto|gli altri|le altre|tutti gli altri|everything else|the rest|the others|alles andere|den rest|le reste|les autres|lo dem[aá]s|el resto|o resto|l[oa]s otr[oa]s|[oa]s outr[oa]s|the other|die ander(?:en|n))\b")
_VUOTE = frozenset(liscio("""
il lo la i gli le un uno una dei degli delle del dello della al allo alla ai agli alle nel nella con per tra fra che chi cui non come anche invece pero poi mentre insieme tutto tutta tutti tutte quello quella quelli
quelle questo questa questi queste ogni qualsiasi qualunque tipo cosa cose file files documento documenti roba li mettile mettili mettimi mettila mettilo metti mettere vanno va voglio vorrei sposta spostali spostale spostami spostare dividi
dividili ordine posto cartella cartelle sono stanno sta sia sul sulla suo sua suoi sue mio mia miei mie nostro nostri era the my our all any that which into put move goes want them they please folder folders and everything anything type kind
alle die der das den mir meine meinen alles leg verschiebe ordner und les des mes tous toutes mets deplace dossier los las mis todos todas pon mueve carpeta os as meus minhas todos coloca move pasta mi me ma ed solo proprio direttamente ci gia
que qui dont whose which who vont van vao kommen gehen goes should separa separami smista smistami suddividi suddividimi raggruppa raggruppami archivia archiviami infila ordina ordinami sort split divide separate group organize
cosas coisas choses sachen dinge things stuff altri altre altro altra other others otra otras otro otros outro outra outros outras autres andere anderen
quanto riguarda relativi relative dentro ecco allora ok grazie favore piacere scarica scaricati desktop scrivania nei nello negli nelle dal dallo dalla dai dagli dalle sui sullo sugli sulle coi col mettimeli mettimele sistema sistemami riordina riordinami organizza raccogli raccogliere vorrei fammi crea creami cui document documents dokument dokumente documentos these those ones ceux celles from
puoi potresti potete devi dovresti riesci riusciresti adesso ora intanto subito gentilmente cortesemente ciao salve buongiorno buonasera senti scusa scusami mettessi spostassi""").split())   # «Le foto le puoi mettere in Foto»: si cercavano le foto con scritto «puoi» (27/12/2026)
_TIPI = (
    (r"foto|fotograf|immagin|photo|pictur|imag|bild|screenshot|schermat|scatt", "jpg jpeg png heic heif gif bmp tif tiff webp raw cr2 nef dng"),
    (r"video|filmat|film|movie|clip", "mp4 mov avi mkv wmv webm m4v mpg mpeg 3gp"),
    (r"music|canzon|audio|bran|song|lied|chanson|cancion|registrazion", "mp3 wav m4a flac ogg aac wma opus"),
    (r"pdf", "pdf"), (r"word", "doc docx docm odt rtf"), (r"excel|spreadsheet|fogl|sheets?$|workbook", "xls xlsx xlsm ods csv"), (r"powerpoint|presentazion|slide|diaposit|present", "ppt pptx pps ppsx odp key"),
    (r"zip|compress", "zip rar 7z tar gz"), (r"programm|installat|installer|setup|eseguibil", "exe msi msix dmg pkg deb rpm appimage"),
    (r"(?:dwg|dxf|cad|autocad)$", "dwg dxf dwt dgn"),
)
# Detti con la loro estensione: «i dwg», «gli stl», «i file .psd» (25/12/2026: i disegni di un geometra restavano fuori).
_ESTENSIONI = frozenset("stl obj skp rvt ifc psd indd svg eps gcode epub mobi azw srt ics vcf eml msg xml json html htm mp3 mp4 wav avi mov mkv jpg jpeg png gif heic tif tiff raw txt rtf odt ods csv xls xlsx doc docx ppt pptx rar iso apk exe msi dmg torrent ttf otf p7m".split())
_NOMI_DEI_DISEGNI = re.compile(r"(?:disegn|planimetr|tavol|piant|prospett|elaborat|progett|drawing|zeichnung|plan|dessin|dibuj|desenh)")
_TENERE = re.compile(r"(?i)\b(?:non|senza|don['’]?t|do not|not|nicht|ne|no|n[ãa]o)\b[^.;\n]{0,60}?\b(?:spost\w*|tocc\w*|muov\w*|move|touch|verschieb\w*|anfass\w*|berühr\w*|d[ée]plac\w*|touch\w*|muev\w*|toc\w+|toques|mex\w+|mov\w+)|\blasci(?:a|ali|ale|ala|alo|arli|arle)\b|"
                     r"\btranne\b|\beccetto\b|\ba parte\b|\bescluso\b|\bexcept\b|\bleave\b|\baußer\b|\blass\w*\b|\bsauf\b|\blaisse\w*\b|\bexcepto\b|\bdeja\w*\b|\bexceto\b|\bdeixa\w*\b")
_COMINCIA = re.compile(r"(?i)\b(?:cominci\w*|inizi\w*|start\w*|begin\w*|anfang\w*|beginn\w*|commenc\w*|empiez\w*|come[cç]\w*)\s++(?:(?:con|per|da|with|mit|par|por|com)\b\s*+)?(?:le parole |la parola |the word )?[«\"“]?(?P<x>[\w.-]{1,40})")
_CON_SCRITTO = re.compile(r"(?i)\b(?:con (?:scritto|dentro|nel nome)|che (?:hanno|contengono)|named|called|containing|with)\s+[«\"“](?P<x>[^»\"”\n]{1,40})")
_CON_PAROLE = ("txt md rtf doc docx docm odt pdf csv xls xlsx xlsm ods ppt pptx odp htm html eml").split()
QUANTI_LEGGERE = 24


def _radice(parola: str) -> str:
    """«certificati» e «certificato», «ricevute» e «ricevuta», «invoices» e «invoice»: la stessa cosa."""
    p = liscio(parola)
    if len(p) >= 5:
        p = re.sub(r"(?:hes|ies|he|hi|es|en|s|[aeiou]{1,2})$", "", p) if len(re.sub(r"(?:hes|ies|he|hi|es|en|s|[aeiou]{1,2})$", "", p)) >= 4 else p
    return p


# «mettimi le foto in Foto»: «mettimi» non e' una parola da cercare nei nomi dei file.
_ORDINE = re.compile(r"(?:mett|spost|infil|raccogl|sistem|ordin|riordin|divid|smist|separ|organizz|archivi|raggrupp)[aei](?:mi|ti|ci|li|le|lo|la|me[lnt][aeio]|ce[lnt][aeio]|gli[aeo]?)")


def _parole(testo: str) -> list[str]:
    return [p for p in re.findall(r"[^\W\d_]{2,}", liscio(testo).replace("'", " ")) if p not in _VUOTE and len(p) >= 3 and not _ORDINE.fullmatch(p)]


def _tipo(parole) -> set[str]:
    return {e for p in parole for come, quali in _TIPI if re.match(rf"(?:{come})", p) for e in quali.split()} | {p for p in parole if p in _ESTENSIONI}


def _di_un_tipo(p: str) -> bool:
    return bool(_tipo([p]))


# «in Foto, che c'è già,»: non e' una cosa da mettere da nessuna parte.
_GIA_C_E = re.compile(r"(?i)[,(]?\s?\b(?:che (?:gi[aà] )?(?:c['’](?:è|e['’]?)|esiste|ho|abbiamo|trovi)(?: gi[aà])?(?!\s{1,3}(?:scritt|la parola|la scritta))|gi[aà] (?:esistente|pronta|fatta)|(?:that|which) (?:already )?(?:exists?|is there|I have)(?: already)?|(?:die )?(?:es )?schon gibt|qui existe déjà|que ya existe|que já existe)(?!\w)\)?,?")
_CREA_CON = re.compile(rf"(?i)\b{_CARTELLA}\s{{1,3}}(?:{_CHIAMATA}\s{{1,3}})?(?:[«\"“„]\s*+(?P<a>[^\s»\"”“][^»\"”“\n]{{0,59}}?)\s*+[»\"”“]|(?P<b>{_NOME})),?\s{{1,3}}(?:con(?: dentro)?|per|dove (?:ci )?(?:mett\w+|va|vanno)|in cui (?:mett\w+|va|vanno)|ci (?:va|vanno|metti)|with|for|where)\s{{1,3}}(?P<che>[^\s.;:!?][^.;:!?\n]{{2,160}})")
_DOCUMENTI = re.compile(r"(?i)(?<!\bnei )(?<!\bnei miei )(?<!\bdai )(?<!\bdai miei )(?<!\bcartella )(?<!\bin )(?<!\bin my )(?<!\bin den )(?<!\bdans )(?<!\bdans mes )(?<!\ben )(?<!\ben mis )\b(?:documenti|documents|dokumente|documentos)\b")   # «che sta nei Documenti» e' un posto
_DICE_DOVE = re.compile(r"(?i)(?<!\w)(?:è|e['’]|sta|stanno|sono|si trova(?:no)?|c['’]è|is|are)\s(?:nei|nel|nell[ao]|sul|sull[ao]|dentro|in|on)\s[\w'’]++(?:\s[\w'’]++)?,?\s*$")


# «Per ogni opera fai un file di testo dentro la cartella Cartellini», «scrivi che cosa manca in mancanti.txt, nella cartella Mostra»: li' ci va una cosa da scrivere, non quelle che ci sono gia'. L'app proponeva di
# spostarci l'elenco delle opere, e poi si opponeva a chi rimetteva i file al loro posto (26/12/2026).
_SCRIVE = re.compile(r"(?i)\b(?:scriv\w*|fa(?:i|mmi|cci|re|rmi|cciamo)|crea\w*|prepar\w*|compil\w*|gener\w*|butta giù|esport\w*|salva\w*|writ\w+|create|make|prepare|schreib\w*|erstell\w*|mach|[ée]cri\w*|cr[ée]e\w*|fais|escrib\w*|haz|escrev\w*|cria\w*|fa[zç]\w*)\b"
                     r"(?:(?!\b(?:spost\w*|mett\w*|divid\w*|smist\w*|sort|move|put|verschieb\w*|d[ée]plac\w*|muev\w*|mov\w*)\b)[^.;!?\n]){0,140}?"
                     r"(?:\b(?:un|uno|una|a|an|ein\w{0,2}|une|um|uma|il|lo|la|the)\s{1,3}(?:\w{3,12}\s{1,3})?(?:file|document\w{1,2}|dokument|fichier|archivo|arquivo|ficheiro|foglio|tabella|elenco|lista|list|lettera|letter|riassunto|summary|relazione|report|testo|text)\b|[\w-]{1,60}\.(?:txt|docx?|xlsx?|pdf|md|csv)\b)")


# «L'elenco è opere.xlsx, nella cartella Mostra»: dice dov'e' un file, non dove metterlo.
# «È nei Documenti, in Fatture», «Sta sul desktop, in Varie»: dice dove sono, e li' non ci va niente. Con «la fattura Bellini mettila in Pagate» faceva due cartelle, la richiesta diventava «metti in ordine», e l'app
# spostava da sola tutte e tre le fatture (26/12/2026).
_E_LI = re.compile(r"(?i)^\W{0,4}(?:(?:l[oaie]|ce\s(?:l['’]|l[ie]\s)?)\s?)?(?:è|e['’]|sta|stanno|sono|si trova(?:no)?|trovi|ho|abbiamo|it['’]?s|it is|they(?: are|['’]re)|is|are|ist|sind|liegt|liegen|est|sont|c['’]est|está|están|estão|fica|ficam)(?!\w)")
_SI_MUOVE = re.compile(r"(?i)\b(?:va|vanno|vad\w+|andr\w+|(?:ri)?mett\w*|spost\w*|infil\w*|finis\w*|archivi\w*|raccogl\w*|raggrupp\w*|sistem\w*|divid\w*|separ\w*|smist\w*|da\s(?:tenere|buttare)|move|put|goes?)\b")
_STA_LI = re.compile(r"(?i)(?<!\w)(?:è|e['’]|sta|stanno|sono|si trova(?:no)?|c['’]è|trovi|is|are|ist|sind|est|sont|está|están|estão)(?!\w)(?:(?!\b(?:va\b|vanno|spost\w*|mett\w*|move|put)\b)[^;!?\n]){0,80}\.(?:txt|docx?|xlsx?|pdf|md|csv|ods|odt|pptx?|jpe?g|png|zip)\b")


# «Mettimi la fattura Bellini in Pagate. È nei Documenti, in Fatture»: dove sta adesso. Diventava «nei Documenti» in Fatture, e un file solo sembrava una cartella da dividere (26/12/2026)
_NEL = r"(?:nei|nel|nell[ao]|nelle|negli|sul|sull[ao]|dentro|in|on|inside)\s(?:(?:i|il|la|my|the|miei|mio|mia)\s)?"
_DOVE_SONO = re.compile(rf"(?i)^\W{{0,6}}(?:(?:(?:adesso|ora|per ora|now)\s)?(?:è|e['’]|sta|stanno|sono|si trova(?:no)?|c['’]è|ci sono|l['’]ho|l[aei] ho|l[aeio] trovi|it['’]?s|it is|they are|they['’]re)\s(?:tutt\w\s)?"
                        rf"(?:{_NEL}(?:[\w'’-]++\s?){{1,3}}?(?:,\s?(?:(?:nella|la|dentro la|in)\s)?(?:cartella|folder)\s[\w'’-]++(?:\s[\w'’-]++)?){{0,2}})?,?|{_NEL}(?:cartella\s)?[\w'’-]++,)\s*$")   # e «Nei Documenti, in Clienti, …»
# «I temi sono nella cartella Temi, nei Download»: dove stanno, non dove vanno. La versione vecchia da spostare in «Temi/Vecchi» veniva rifiutata: «va in Temi» (1/1/2027)
_STANNO_LI = re.compile(r"(?i)^\W{0,6}(?:[\w'’-]{1,30}\s){1,7}(?:(?:ce )?l[ei] (?:ho|tengo|trovi)|sono|stanno|si trova(?:no)?)(?:\stutt\w)?\s*$")
# «Le cartelle nuove falle dentro Uncinetto»: li' ci vanno le cartelle, non i file
_CI_FA_LE_CARTELLE = re.compile(r"\bcartelle\b(?: \w+){0,3}? (?:falle|fai|fare|farle|crea\w*|mettile|metti|vanno|vorrei|voglio|stiano|stanno)\b[^,;:]*$|\b(?:fai|fam+i|fare|crea\w*|metti|mettimi|voglio|vorrei) (?:\w+ ){0,3}?cartelle\b[^,;:]*$|\b(?:falle|farle|creale|crearle)\b[^,;:]*$")


_QUELLA = re.compile(rf"(?i)(?:nella|dentro(?: a)?(?: la| alla)?|inside(?: the| my)?|in (?:the|my)|im|in (?:der|dem|meinem)|dans (?:le|mon)|en (?:la|mi)|na)\s{{1,3}}(?:{_CARTELLA}\s)?")


def e_un_posto(testo: str, da: int, m: re.Match) -> bool:
    """«Le foto in Foto e i PDF in Carte, nella cartella Clienti sul desktop»: Clienti e' dove stanno, e non ci va niente. da: dove finisce la cartella detta prima (26/12/2026)."""
    dopo = testo[m.end():m.end() + 60]
    return bool(_QUELLA.match(m[0]) and (re.search(rf"(?i)\b{_CARTELLA}\b|^dentro|^inside", m[0]) or re.match(r"(?i)\s{0,3}(?:folder|directory|ordner)\b", dopo)) and not re.search(r"\w", testo[da:m.start()])
                and not re.match(r"(?i)[»\"”]?\s{1,3}(?:il|lo|la|i|gli|le|l['’]|quell\w|tutt\w|the|all|die|les|los|las|os|as)(?!\w)", dopo))   # «…in Bollette, nella cartella Casa le ricevute»: li' ci vanno


def _vera(m: re.Match) -> bool:
    """«In Documenti, nella cartella Scuola»: e' un posto solo, e quella dove metterli e' Scuola."""
    return not _NON_CARTELLE.match(" ".join((m["a"] or m["b"] or "").split()).strip(" .,'’"))


def posti(chiesto) -> list[str]:
    """I nomi di quelle dove le cose stanno, o dove vanno fatte le cartelle nuove."""
    testo, fuori = str(chiesto or "")[:6000], []
    from . import cose_insieme
    gia, fine = [a for _da, a, *_x in cose_insieme.spartite(testo)], -1
    for m in _DOVE.finditer(testo):
        finite, fine = [*(x for x in gia if x <= m.start()), *([fine] if fine >= 0 else [])], m.end() if _vera(m) else -1
        if finite and e_un_posto(testo, max(finite), m):
            fuori.append(" ".join((m["a"] or m["b"] or "").split()).strip(" .,'’"))
    return fuori


_RIPRENDE = re.compile(r"(?i)\s{0,3}(?:(?:quell[ei]|tutt[ei]|quindi|allora|poi)\s{1,3}){0,2}(?:(?:mett|spost|infil|port|raccogl|archivi)[ei]l[ei]|l[ei] (?:metti|sposti|voglio|vorrei|puoi mettere)|vanno|vann?o tutt[ei])(?:\s{1,3}(?:tutt[ei]|insieme|pure|anche|poi)){0,3}\s{0,3}\Z")
_CREA_QUESTE = re.compile(r"(?i)\b(?:fai|fammi|fare|crea\w*|prepar\w*|voglio|vorrei|metti|mettimi) (?:\w+ ){0,3}?cartelle(?-i:[ ,:]{1,3}(?:e |ed |o )?[«\"“]?[A-ZÀ-Ý][\w'’]*+[»\"”]?)++[ ,]{0,3}$")   # «crea le cartelle Foto, Carte e Conti dentro Cantiere»
# «Metti i PDF in PDF e le foto in Foto»: «PDF» di solito non e' una cartella («salvalo in PDF»), e i PDF scivolavano nella regola dopo: finivano in Foto con le foto (27/12/2026)
_COME_UN_TIPO = re.compile(r"(?i)^(?:pdf|word|excel|powerpoint|jpe?g|png|zip)$")
_FORSE_UNA_CARTELLA = re.compile(r"(?i)^(?:pdf|word|excel|powerpoint|jpe?g|png|zip|whatsapp|(?:19|20)\d\d|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|"
                                 r"january|february|march|april|june|july|august|september|october|november|december)$")
_CAMBIA_FORMATO = re.compile(r"(?i)(?<!\w)(?:convert|trasform|salv|esport|stamp|unisc|comprim|scansion|scriv|prepar|crea|compil|gener|redig|fa(?:i|mmi|cci|re|rmi|tt[oaie])(?!\w)|export|save|print|merge|write|make|create)")   # «fammi una lettera in Word»


def _col_suo_tipo(nome: str, che: str) -> bool:
    """«I PDF in PDF», «i documenti Word in Word»: la cartella si chiama come il tipo dei file che ci vanno. Non «converti i documenti Word in PDF», «un documento in PDF», ne' «le foto in JPG»."""
    coda = re.split(r",|\s(?:e|ed|poi|and)\s", che)[-1]
    return bool(_COME_UN_TIPO.match(nome) and re.search(rf"(?i)(?<!\w)(?:i|gli|le|the|all)\s{{1,3}}(?:[^\W\d_]{{2,20}}\s{{1,3}}){{0,2}}?{re.escape(nome)}s?\s{{0,3}}$", coda)) and not _CAMBIA_FORMATO.search(coda)


def _forse_cartella(nome: str, che: str, poi: str | None) -> bool:
    """«Le fatture del 2024 in 2024 e le foto in Foto», «le immagini di WhatsApp in WhatsApp»: qui e' una cartella, e con quel nome non si sa leggerla. poi: quello che c'e' fino alla cartella dopo, None se non ce n'e' un'altra."""
    if not _FORSE_UNA_CARTELLA.match(nome) or _CAMBIA_FORMATO.search(che) or not _parole(che):
        return False
    coda = che.rsplit(",", 1)[-1]
    return liscio(nome) in _parole(coda) or nome in re.findall(r"\d{4}", coda) or poi is not None and bool(re.match(r"(?i)\s{0,3}(?:[,;]|(?:e|ed|poi|and)\s)", poi) and _parole(poi)) and not _RIPRENDE.match(poi.lstrip(" ,"))   # «le foto in PNG che ho ritoccato mettile in Grafica»: li' e' il formato, e la cosa continua


def regole(chiesto) -> list[dict]:
    """[{in, parole, tutte, tipo, tutto, resto}] nell'ordine in cui le ha dette: «i verbali in Verbali», «tutto quello che riguarda il torneo di Fondi in Torneo Fondi»."""
    return [dict(r) for r in _regole(str(chiesto or "")[:6000])]


@functools.lru_cache(maxsize=32)   # per una richiesta si rileggono una decina di volte
def _regole(chiesto: str) -> tuple[dict, ...]:
    from . import cose_insieme, passa_davanti, solo_quelle   # solo qui: si appoggiano a questo
    testo, detto_anche = passa_davanti.tolti(chiesto)
    testo, fuori, fine = _GIA_C_E.sub(lambda m: " " * len(m[0]), testo), [], 0
    intero, gia = testo, [a for _da, a, *_x in cose_insieme.spartite(testo)]
    for da, a, *_x in cose_insieme.spartite(testo):   # «dividi le foto in Belle e Brutte»: sono due cartelle, e ci pensa l'elenco qui sotto (26/12/2026)
        testo = testo[:da] + " " * (a - da) + testo[a:]
    trovati, avanzo, di_che, del_tipo = list(_DOVE.finditer(testo)), "", None, set()
    for i, m in enumerate(trovati):
        nome = " ".join((m["a"] or m["b"] or "").split()).strip(" .,'’")
        prima = testo[fine:m.start()]
        che = re.split(r"[;:!?\n]|\.(?=\s|$)", prima)[-1]
        if _E_LI.match(che) and not _SI_MUOVE.search(che):
            continue
        if _RIPRENDE.match(che) and (x := re.search(r"([^;:!?\n.]{3,200}):[^:]*$", prima)):   # «italiano e storia le ho finite: mettile in Finite»
            che = x[1]
        if nome and _NON_CARTELLE.match(nome) and _col_suo_tipo(nome, che):
            del_tipo.add(i)
        elif not nome or _NON_CARTELLE.match(nome):
            if nome and _forse_cartella(nome, che, testo[m.end():trovati[i + 1].start()] if i + 1 < len(trovati) else None):   # quello che c'e' prima non e' roba della cartella dopo
                fine = m.end()
            continue
        if (finite := [*(x for x in gia if x <= m.start()), *([trovati[i - 1].end()] if i and (_vera(trovati[i - 1]) or i - 1 in del_tipo) else [])]) and e_un_posto(testo, max(finite), m):
            fine = m.end()
            continue
        dietro, segue = testo[m.end():trovati[i + 1].start() if i + 1 < len(trovati) else m.end() + 260], (trovati[i + 1]["a"] or trovati[i + 1]["b"]) if i + 1 < len(trovati) else ""
        if _al_contrario(testo, trovati, i):   # «in Foto le foto, in Disegni i dwg»: che cosa ci va sta dopo
            dietro, segue = "", ""
            che = re.split(r"[.;:!?\n]", testo[m.end():trovati[i + 1].start() if i + 1 < len(trovati) else m.end() + 200])[0]
            if avanzo and not che.strip(" ,"):   # «…in Carte i pdf, e tutto quello di Nocera in Nocera»: l'ultima l'ha detta nell'altro verso
                che, avanzo = avanzo, ""
            elif (x := _MISTA.search(che)) and che[:x.start()].strip():
                che, avanzo = che[:x.start()], che[x.start():]
            prima = che
        if not _parole(che) and not i:   # «Nella cartella Cantieri mettimi le foto in Foto»: Cantieri e' quella da dividere, e non e' una parola da cercare nei nomi (26/12/2026)
            fine = m.end()
        if not che.strip() or _SCRIVE.search(che) or _STA_LI.search(che) or _DOVE_SONO.search(che) or _STANNO_LI.search(che) and not _SI_MUOVE.search(che):
            continue
        if fine and che == testo[fine:m.start()]:   # segue la cartella di prima, senza un punto in mezzo
            che = cose_insieme.senza_la_coda(che)
        fine = m.end()
        if _CI_FA_LE_CARTELLE.search(liscio(che)) or _CREA_QUESTE.search(che):   # li' ci vanno le cartelle. «Schema nuovo.pdf» diventava roba da mettere in Lana, cioe' dov'era gia', e nelle chiamate non c'era (26/12/2026)
            continue
        if r := _regola(nome, che, prima, " ".join([testo[m.end():m.end() + 60].split(".")[0], *(x for a, x in detto_anche if m.start() - len(che) <= a <= m.end() + 60)])):
            poi = solo_quelle.dopo(dietro, segue, che, r) or ((x := re.search(r"\w[^,(]{0,200}[,(]", che)) and solo_quelle.dopo(che[x.end():], "", che[:x.end()], r)) or {}   # «…in Fatture, ma solo quelle del 2025» (27/12/2026)
            detto_di = solo_quelle.di_che(che, prima[:len(prima) - len(che)] if prima.endswith(che) else "", di_che, r)
            di_che = solo_quelle.la_testa(che) or detto_di.pop("di_che", None) or di_che
            fuori.append({**r, **poi, **detto_di, "stringe": list(dict.fromkeys([*r["stringe"], *poi.get("stringe", ()), *detto_di.get("stringe", ())]))})
    for m in _CREA_CON.finditer(testo):   # «crea una cartella Nocera con tutto quello che riguarda Nocera»
        nome = " ".join((m["a"] or m["b"] or "").split()).strip(" .,'’")
        che = m["che"][:d.start()] if (d := _DOVE.search(m["che"])) else m["che"]
        if nome and not _NON_CARTELLE.match(nome) and nome not in [r["in"] for r in fuori] and (r := _regola(nome, che, che, "")):
            fuori.append(r)
    for nome, voci in cose_insieme.una_per_ognuna(intero).items():   # «una cartella per ogni cliente: Verdolini, Orsini e Bassetti» (26/12/2026)
        if liscio(nome) not in [liscio(r["in"]) for r in fuori]:
            fuori.append({"in": nome, "parole": voci[0]["parole"], "nome": [], "tipo": voci[0]["tipo"], "tutto": False, "resto": False, "detto": nome, "stringe": [], "insieme": voci})
    cose_insieme.gli_altri(fuori)
    return tuple(fuori)


# «Gli schemi, cioè i PDF», «gli appunti, che sono i file di testo e quelli di Word»: la spiegazione e' la regola, e «borsa a rete.pdf» la parola «schema» nel nome puo' non averla. «Le cose da neonato, cioè le scarpine»: nel nome
# c'e' «scarpine», e finivano con le foto (26/12/2026).
_CIOE = re.compile(r"(?i)\b(?:cio[èe]['’]?|ossia|ovvero|vale a dire|che s(?:ono|arebbero)|that is|i\.e\.|meaning|(?:which|that) are|d\. ?h\.|das hei[sß]{1,2}t|das sind|c['’]est[- ][àa][- ]dire|qui sont|es decir|o sea|que s(?:on|[ãa]o)|ou seja|isto [ée])\s(?P<x>[^,;.:!?\n]{2,120})")
_DI_TESTO = re.compile(r"(?i)\b(?:file|files|documenti|quelli) di testo\b|\btext ?files?\b|\btextdatei\w*|\bfichiers? (?:de )?texte\b|\barchivos de texto\b|\b(?:ficheiros|arquivos) de texto\b")


def _spiegata(che: str) -> tuple[set[str], list[str]]:
    """(i tipi, le parole) detti con «cioè». (set(), []) = non lo spiega."""
    if not (m := _CIOE.search(che)):
        return set(), []
    parole = _parole(_DI_TESTO.sub(" ", m["x"]))
    return _tipo(parole) | ({"txt", "md", "rtf"} if _DI_TESTO.search(m["x"]) else set()), [_radice(p) for p in parole if not _di_un_tipo(p)]


# «Ho fatture, contratti e foto dappertutto, metti le bollette in Bollette»: le foto non c'entrano
_RACCONTA = re.compile(r"(?i)^\W{0,4}(?:(?:qui|qua|lì|li|dentro|allora|poi)\s)?(?:(?:ci|ne|io|noi|i)\s)?(?:ho|abbiamo|c['’]è|c['’]erano|sono|stanno|tengo|teniamo|butto|buttiamo|trovi|trova|have|there are|there is)\b[^;:]{0,200},\s{0,3}(?=(?:mett|spost|infil|port|raccogl|put|move)\w*\s)")


# «Vorrei che le foto andassero in Foto»: si cercavano le foto con scritto «andassero» (26/12/2026)
_VERSO = re.compile(r"and(?:ass|rebb|ran)\w+|finis[sc]\w+|finir\w+|vad(?:a|ano)|stiano|stessero|venis\w+|fossero|dov(?:rebb|ran)\w+|dev(?:e|ono)")


# «Quando hai tempo metti le foto in Foto», «Jack, potresti spostare i PDF in Carte?»: quello che sta prima del verbo non e' la cosa da mettere. Si cercavano le foto con scritto «quando», e finiva tutto nel resto (27/12/2026)
_DAVANTI = re.compile(r"(?i)^(?P<pre>[^;:!?\n]{0,120}?)(?<!\w)(?:mett(?:i|imi|ici|a|iamo|er(?:e|mi|ci|est[ie])|ess[ie])|spost(?:a|ami|i|iamo|ar(?:e|mi|ci)|erest[ie]|ass[ie])|(?:sistem|infil|archivi|separ|smist|raggrupp|(?:ri)?ordin|organizz)(?:a|ami|ar(?:e|mi))|"
                      r"raccogli(?:mi|ere)?|(?:sud)?divid(?:i|imi|er(?:e|mi))|put|move)\s{1,3}(?=(?:il|lo|la|i|gli|le|tutt[oaie]|quell[aeio]|quest[aeio]|the|all|my)\s|l['’])")
_UNA_COSA = re.compile(r"(?i)(?<!\w)(?:(?:il|lo|la|i|gli|le|un|uno|una|quell\w{1,2}|quest\w{1,2}|tutt[oaie]|ogni|del|dello|della|dei|degli|delle|the|all|my|every)(?!\w)|(?:l|un|dell|quell|quest)['’])")


_CON_COMODO = re.compile(r"(?i)^\W{0,3}(?:se|quando|appena|when|if|once)\s{1,3}(?:riesci|puoi|vuoi|ti\s{1,3}va|hai\s{1,3}(?:tempo|modo|voglia|un\s{1,3}(?:attimo|minuto|momento|secondo))|you\s{1,3}(?:can|have\s{1,3}(?:time|a\s{1,3}(?:minute|moment|second))))\W{0,3}$")
_SE = re.compile(r"(?i)^\W{0,3}(?:se|qualora|nel\s{1,3}caso|if|in\s{1,3}case)(?!\w)")


def _senza_preambolo(che: str) -> str:
    """«Quando hai tempo metti le foto» -> «le foto». Resta com'e' se prima del verbo c'e' gia' una cosa («le foto del mare puoi metterle…», «fatture e contratti metti tutto…»), una condizione
    («se trovi dei doppioni sposta le foto…»), o non c'e' niente da togliere."""
    m = _DAVANTI.match(che)
    if not m or not _parole(che[:m.end()]):
        return che
    pre, resto = m["pre"], che[m.end():]
    if _CON_COMODO.match(pre):
        return resto
    return che if _UNA_COSA.search(pre) or _tipo(_parole(pre)) or _SE.match(pre) or not _parole(resto) else resto


def _regola(nome: str, che: str, prima: str, dopo: str) -> dict | None:
    """Una regola: in quella cartella, che cosa ci va. None = non si capisce."""
    che = _senza_preambolo(_RACCONTA.sub("", che))
    tutto = bool(_TUTTO.search(che + " " + dopo) and (r := _RIGUARDA.search(che)))   # «quello che riguarda Nocera va in Nocera, di qualunque tipo sia»
    if tutto:
        che = che[r.end():].split(",")[0]
    from . import cose_insieme, passa_davanti
    insieme = [] if tutto or _CIOE.search(che) else cose_insieme.voci(che)
    che = che if tutto or insieme else cose_insieme.solo_la_cosa(che) or che
    nomi_propri = {_radice(p) for p in re.findall(r"(?<=[^\W_]\s)[A-ZÀ-Ý][\w'’]{2,}|(?<=^\s)[A-ZÀ-Ý][\w'’]{2,}", " " + che) if liscio(p) not in _VUOTE}
    parole, del_nome = [p for p in _parole(che) if not _VERSO.fullmatch(p)], _parole(nome)
    if _IL_RESTO.search(che):
        quali, di_prima = cose_insieme.quali_altri(che)
        if not quali:
            return {"in": nome, "parole": [], "nome": [], "tutte": False, "tipo": set(), "tutto": False, "resto": True, "stringe": [], "detto": prima.strip(" ,"), "quali": di_prima}
        return {**(_regola(nome, quali, prima, dopo) or {}), "altri": True}   # «le altre foto in Foto»: le foto, e non anche i PDF (26/12/2026)
    if not parole and not _DOCUMENTI.search(che) and (not del_nome or _DICE_DOVE.search(che)):   # «i documenti in Documenti scaricati». «Nel file, che sta nei Documenti dentro Nonno, ho cancellato…»: li' non ci va niente
        return None
    detti_col_nome = {} if tutto else passa_davanti.col_nome(che)
    if detti_col_nome:   # «quelli con scritto bozza»: cercava la parola «scritto» nei nomi dei file (26/12/2026)
        return {"in": nome, "nome": [], "tutto": False, "resto": False, "detto": " ".join(prima.split()).strip(" ,.")[-160:], **detti_col_nome}
    if insieme:   # «le bollette e le ricevute in Casa»: contava solo la prima, e le ricevute restavano fuori (26/12/2026)
        return {"in": nome, "parole": list(dict.fromkeys(p for v in insieme for p in v["parole"])), "nome": [_radice(p) for p in del_nome if not _di_un_tipo(p)], "tipo": set(), "tutto": False, "resto": False,
                "detto": " ".join(prima.split()).strip(" ,.")[-160:], "stringe": [], "insieme": insieme}
    tipo, altre = _tipo(parole), [_radice(p) for p in parole if not _di_un_tipo(p)]
    if m := _DI_TESTO.search(che):   # «i file di testo in Carte»: sono i txt, e la parola «testo» nel nome non ce l'hanno (27/12/2026)
        tipo, altre = tipo | {"txt", "md", "rtf"}, [p for p in altre if p not in {_radice(x) for x in _parole(m[0])}]
    if not parole and _DOCUMENTI.search(che):   # «i documenti in Carte»
        tipo = set("pdf doc docx docm odt rtf txt md".split())
    if tipo & {"dwg", "dxf"}:   # «i disegni dwg»: i dwg sono i disegni, e «pianta piano terra.dwg» la parola «disegni» nel nome non ce l'ha
        altre = [p for p in altre if not _NOMI_DEI_DISEGNI.match(p)]
    comuni = [p for p in altre if p.rstrip("h") in {_radice(x).rstrip("h") for x in del_nome}]   # «vecchio», e la cartella Vecchi
    scelte = altre if tutto else comuni or altre[:1]
    spiegati, sue = _spiegata(che) if not tutto else (set(), [])
    if spiegati and not sue:
        tipo, scelte = spiegati, []
    elif sue and not spiegati:
        tipo, scelte = set(), [*scelte, *sue]
    if tutto and comuni and set(comuni) <= nomi_propri and len(comuni) == len(set(map(_radice, del_nome))):   # «la casa di Nocera» in «Nocera»: basta Nocera, «contratto NOCERA.pdf» la parola «casa» non ce l'ha
        scelte = comuni
    if not scelte and not tipo and not spiegati:
        scelte = [_radice(p) for p in del_nome if not _di_un_tipo(p)]
    stringe = [] if tutto or spiegati or sue else _che_stringe(che, scelte)
    if not del_nome and _DI_CHI & set(liscio(nome).split()) & set(re.findall(r"[^\W\d_]+", liscio(che))):   # «le mie fatture in Mie»: quali sono le sue dal nome non si vede
        stringe.append(_MAI)
    return {"in": nome, "parole": list(dict.fromkeys(scelte)), "nome": [_radice(p) for p in del_nome if not _di_un_tipo(p)], "tipo": tipo, "tutto": tutto, "resto": False, "detto": " ".join(prima.split()).strip(" ,.")[-160:],
            "stringe": stringe, **({} if tutto or spiegati or sue else _solo_quella(che, scelte, stringe))}


# «La fattura Bellini in Pagate» e' una sola, e «le fatture Bellini» sono quelle col suo nome: di «fattura Marchetti febbraio.txt» non ha detto niente, e finiva nelle Pagate anche lei (26/12/2026)
_UNA_SOLA = re.compile(r"(?i)(?<!\w)(?:(?:la|il|lo|quest[oa]|quel|quell[oa])\s|(?:l|quest|quell|dell|all)['’]\s?)(?P<x>[^\W\d_]{3,})")


# «matrimonio 3.jpg» puo' essere del matrimonio di Elena, «fattura Marchetti.pdf» non e' di Bellini: quello che nel nome non dice di chi e'
_NON_DICE = frozenset("copia nuovo nuova nuove nuovi vecchio vecchia ultimo ultima finale definitivo definitiva versione bozza scan scansione firmato firmata pagato pagata originale prova varie vari pagina parte numero anno mese copy final version draft signed paid scanned page part number".split()) | {liscio(m) for m in nomi_da_esempio._MESI}


# «La musica», «la posta Verdolini»: sono tante
_TANTE_COSE = frozenset("music post corrispondenz contabilit documentazion modulistic pubblicit grafic merc spes burocrazi amministrazion bibliografi rassegn part seri raccolt material".split())
_ALTRO_DISCORSO = re.compile(r"(?i)[,;:(]|(?<!\w)(?:e|ed|che|and|which|that)(?!\w)")


def _solo_quella(che: str, scelte: list[str], stringe: list[str]) -> dict:
    """{"solo_di": le parole che deve avere, nel nome o scritte dentro, "una": e' una sola}. {} = una regola per tutte."""
    for m in _UNA_SOLA.finditer(che):
        chi = liscio(m["x"])
        if (_radice(chi) in scelte or not scelte and _di_un_tipo(chi)) and _radice(chi) not in _TANTE_COSE:
            coda = _IL_VERBO.sub(" ", _ALTRO_DISCORSO.split(che[m.end():], maxsplit=1)[0])   # «la fattura Bellini», e non «che ho pagato ieri»
            di = [*(_radice(p) for p in _parole(coda) if not _di_un_tipo(p)), *re.findall(r"(?<![\w.,/-])\d{1,6}(?![\w])", coda)]
            if di:
                return {"solo_di": list(dict.fromkeys(di)), "una": True}
    propri = {_radice(liscio(p)) for p in re.findall(r"(?<=[^\W_]\s)[A-ZÀ-Ý][\w'’]{2,}", che.strip())} - {"jack"}   # non la prima parola: li' la maiuscola non dice niente
    di = [p for p in stringe if p in propri] if _MAI not in stringe else []
    return {"solo_di": di, "una": False} if di else {}


@functools.lru_cache(maxsize=1024)   # con tante regole e tanti file si rifaceva migliaia di volte lo stesso conto
def _pezzi(nome: str) -> tuple[str, tuple[str, ...]]:
    """«Fattura 12_Bellini.pdf» -> («fattura 12_bellini», (fattura, bellini))."""
    intero = liscio(nome.rpartition(".")[0] or nome)
    return intero, tuple(re.findall(r"[^\W\d_]+", intero))


def _proprio_quella(regola: dict, nome: str, testo: str) -> bool:
    (intero, pezzi), scritte = _pezzi(nome), re.findall(r"[^\W_]+", liscio(testo)[:3000])
    numeri = {n.lstrip("0") for n in [*re.findall(r"\d+", intero), *scritte]}
    return all(q.lstrip("0") in numeri if q.isdigit() else _ha(pezzi, intero, q) or any(s.startswith(q) for s in scritte) for q in regola["solo_di"])


def _di_un_altro(regola: dict, nome: str) -> bool:
    sue = (*regola["parole"], *regola["nome"], *regola["stringe"])
    return any(p not in _NON_DICE and not _di_un_tipo(p) and not any(p.startswith(r) for r in sue) for p in re.findall(r"[^\W\d_]{4,}", liscio(nome.rpartition(".")[0] or nome)))


def _non_quelle(regole_: list[dict], file: list[str], testi: dict, cartella: set[str]) -> tuple[dict[int, set[str]], dict[int, set[str]]]:
    """Per ogni regola che dice di chi: (i file di cui non parla, quelli che non si sa se sono loro). cartella: le parole di quella da dividere, «le foto della cartella Mare»."""
    no, forse = {}, {}
    for i, r in enumerate(regole_):
        if di := [q for q in r.get("solo_di") or () if q not in cartella]:
            simili = [f for f in file if _livello(r, f, str(testi.get(f) or ""))]
            sue = [f for f in simili if _proprio_quella({**r, "solo_di": di}, f, str(testi.get(f) or ""))]
            if not r["una"]:
                no[i] = {f for f in simili if f not in sue and _di_un_altro(r, f)}
            else:
                no[i] = {f for f in simili if f not in sue} if sue else set()
                forse[i] = set(simili) if not sue else set(sue) if len({liscio(f.rpartition(".")[0]) for f in sue}) > 1 else set()   # «la fattura Bellini», e ce ne sono due
        if (suoi := {q for q in r["stringe"] if _UN_ANNO.fullmatch(q)}) and _MAI not in r["stringe"] and not suoi <= cartella:   # «le fatture del 2025»: «fattura 2024 Orsini.pdf» no
            no[i] = no.get(i, set()) | {f for f in file if (a := _anni(liscio(f.rpartition(".")[0]))) and not a & suoi}
    return no, forse


# Quello che sta prima di «le bolle», in «mi servirebbe che le bolle finissero in Bolle»
_METTERE = (r"(?:vorre\w+|vogli\w+|serv\w+|piacer\w+|dovr\w+|potre\w+|puoi|può|puo|che|dove|(?:ri)?mett\w*|spost\w+|divid\w+|suddivid\w+|separ\w+|smist\w+|sistem\w+|(?:ri)?ordin\w+|organizz\w+|raggrupp\w+|raccogl\w+|archiv\w+|infil\w+|port\w+|fa(?:i|mmi|re)?|crea\w*|"
            r"and\w{3,}|va|vanno|vad\w+|finis\w+|dev\w+|st(?:iano|essero)|put|move|sort|split|leg\w*|mets|pon|coloca)")
_PREAMBOLO, _IL_VERBO = re.compile(rf"(?i)^.*\b{_METTERE}\b"), re.compile(rf"(?i)\b{_METTERE}\b")


_LO_METTE = re.compile(r"(?i)\b(?:(?:ri)?mett(?:i|er)?(?:l[aeio]|mel[aeio]|cel[aeio])\w{0,2}|(?:spost|infil|port|archiv|sistem|raccogl|butt|trasfer|lasci)\w*l[aeio]|va|vanno|vada|vadano|and(?:ass|rebb|r)\w+|finis\w+|st(?:iano|essero)|l[aeio] (?:voglio|vorrei|volevo|vogliamo|metti|sposti|puoi)|dev(?:e|ono)|dovr\w+)\b")
# «Le fatture non pagate», «senza data», «una fattura», «qualche foto»: quali sono dal nome non si vede mai
_MAI = "?"
_AL_CONTRARIO = re.compile(r"(?i)(?<!\w)(?:non|senza|mai|not|without|never|un(?:paid|signed|read|used)|nicht|ohne|nie|pas|sans|jamais|no|sin|nunca|n[ãa]o|sem|ancora da|still to)(?!\w)(?! (?:ti|le|vi|mi|ci) (?:dispiac|scoccia|spiac|serv|va)| (?:e['’]|è) un problema| sono in ordine| si (?:cap|trov)| ci (?:cap|trov)| (?:trov|riesc|so)\w*(?! (?:di chi|cosa|che)))")
_QUALCUNA = frozenset("un uno una qualche alcuni alcune certi certe qualcuno qualcuna meta mezza mezzo parte a an one some few several half ein eine einen einige quelques certains certaines algunos algunas unos unas alguns algumas uns umas".split())
_DI_CHI = frozenset("mio mia miei mie tuo tua tuoi tue suo sua suoi sue nostro nostra nostri nostre vostro vostra vostri vostre my mine our ours meine unsere mes nos mis meus minhas".split())
_ARTICOLO = frozenset("i gli le the les die los las os as dei degli delle tutti tutte all".split())


def _numeri_detti(pezzo: str) -> list[str]:
    """«Le fatture del 2025», «la bolla 12». Non «le 12 fatture»: e' quante sono."""
    parole = re.findall(r"[^\W_]+(?:[./-]\d+)*", liscio(pezzo))
    return [p for i, p in enumerate(parole) if re.fullmatch(r"\d{1,6}", p) and (re.fullmatch(r"(?:19|20)\d\d", p) or not i or parole[i - 1] not in _ARTICOLO)]


# «Le foto con me», «dove ci sono i bambini», «di prima del 2020», «dal 2019 al 2021»: neanche queste (27/12/2026)
_CHI_SA = re.compile(r"(?i)(?<!\w)(?:(?:con|with|mit|avec|com) (?:me|te|noi|voi|lui|lei|loro|us|him|her|them|mir|uns|moi|nous)|conmigo|comigo|connosco|(?:dove|in cui|(?:nelle|nei|sulle|sui) quali|where) (?:ci |si |mi |c['’]|there |i )(?:sono|[èe]['’]?|siamo|ved\w+|are|am)"
                     r"|(?:prima|dopo|fino|oltre|entro|successiv\w|precedent\w|antecedent\w|posterior\w|before|after|since|until|older|newer|vor|nach|bis|seit|avant|apr[èe]s|depuis|jusqu|antes|despu[ée]s|depois|hasta|at[ée]|desde|tra|fra|between|zwischen|entre|dal|dall['’])[^,;:\d]{1,20}\d{1,4})(?!\w)")
_UN_ANNO = re.compile(r"(?:19|20)\d\d")


@functools.lru_cache(maxsize=1024)
def _anni(testo: str) -> frozenset[str]:
    """Anche in «IMG_20240811.jpg» e in «202403 luce.pdf»."""
    return frozenset(re.findall(r"(?<!\d)(?:19|20)\d\d(?=\d{4}(?!\d)|\d\d(?!\d)|(?!\d))", testo))


def _non_si_vede(pezzo: str) -> bool:
    return bool(_AL_CONTRARIO.search(pezzo) or _CHI_SA.search(pezzo))


def _che_stringe(che: str, scelte: list[str]) -> list[str]:
    """«I contratti firmati in Archivio»: «firmati». Se nel nome del file non c'e', quel contratto puo' anche non esserlo, e non si sposta senza averlo guardato (26/12/2026)."""
    fuori, la_cosa = [], lambda p: _radice(p) in scelte or _di_un_tipo(p)
    for pezzo in re.split(r",|\b(?:e|ed|o|oppure|and|or|und|oder|et|ou|y)\b", che):
        dopo = _PREAMBOLO.sub(" ", pezzo)   # «mi servirebbe che le bolle finissero», «la fattura Bellini mettila», «le fatture che mi hai fatto vedere»: tolto il verbo la cosa deve restare. «Bellini» si perdeva, e tutte le fatture sembravano sicure (26/12/2026)
        if not any(map(la_cosa, _parole(dopo))):   # «le scarpine le voglio per conto loro»: quello che viene dopo dice come, non quali
            dopo = _IL_VERBO.sub(" ", next((p for p in (pezzo[:m.start()] for m in _LO_METTE.finditer(pezzo)) if any(map(la_cosa, _parole(p)))), pezzo))
        parole = _parole(dopo)
        radici = [_radice(p) for p in parole if not _di_un_tipo(p)]
        if set(radici) & set(scelte) or len(radici) < len(parole):
            tutte = re.findall(r"[^\W_]+", liscio(dopo))
            fuori += [*(r for r in radici if r not in scelte), *_numeri_detti(dopo)]
            fuori += [_MAI] if _non_si_vede(dopo) or any(p in _QUALCUNA and any(map(la_cosa, tutte[i + 1:i + 3])) for i, p in enumerate(tutte)) else []
    fuori += sorted(_anni(che)) if any(map(_UN_ANNO.fullmatch, fuori)) else []   # «del 2024 e del 2025»: va bene uno dei due
    return list(dict.fromkeys(fuori))


def _ha_numero(intero: str, n: str) -> bool:
    """«2025» in «fattura 2025 Orsini», e in «IMG_20250811»."""
    return any(x.lstrip("0") == n.lstrip("0") or len(n) == 4 and len(x) in (6, 8) and x.startswith(n) for x in re.findall(r"\d+", intero))


_MISTA = re.compile(r"(?i)\s?,?\s{1,3}(?:(?:e|ed|ma|mentre|and|but|while)\s{1,3})?(?=(?:tutt[oiae]\s|quello che|ciò che|everything|anything|il resto|the rest))")


def _al_contrario(testo: str, trovati: list, i: int) -> bool:
    """«In Foto le foto, in Disegni i dwg, in Carte i PDF»: nella frase, prima della prima cartella non c'e' niente da metterci."""
    qui = max((testo.rfind(x, 0, trovati[i].start()) for x in ".;:!?\n"), default=-1) + 1
    fine = re.search(r"[.;:!?\n]|$", testo[trovati[i].end():]).start() + trovati[i].end()
    primo, dopo = (bisect.bisect_left(trovati, x, key=lambda t: t.start()) for x in (qui, fine))   # la prima cartella della frase, e quante ce ne sono
    subito = re.split(r"[.;:!?\n]", testo[trovati[primo].end():trovati[primo].end() + 200])[0]
    if _parole(_VERBI.sub(" ", testo[qui:trovati[primo].start()])) or subito.lstrip()[:1] in ("", ",") or not (_parole(subito) or _DOCUMENTI.search(subito) or _IL_RESTO.search(subito)):
        return False   # «Nella cartella Cantieri, sul desktop, ci butto di tutto»: quella e' la cartella da dividere
    if dopo - primo > 1:   # «Nella cartella Scan metti le ricevute in Ricevute e i temi in Scuola»: dopo l'ultima non c'e' piu' niente da metterci, e la prima e' quella da dividere (26/12/2026)
        coda = re.split(r"[.;:!?\n]", testo[trovati[dopo - 1].end():trovati[dopo - 1].end() + 200])[0]
        fra = testo[trovati[dopo - 2].end():trovati[dopo - 1].start()]
        if not _parole(_VERBI.sub(" ", coda)) and not _DOCUMENTI.search(coda) and not _IL_RESTO.search(coda) and _parole(_VERBI.sub(" ", fra)) and not _MISTA.search(fra):
            return False
    return dopo - primo > 1 or bool(_TUTTO.search(subito) and _RIGUARDA.search(subito))


_VERBI = re.compile(r"(?i)\b(?:mett|spost|port|infil|va\b|vanno|finisc|raccogl|crea|fa(?:i|mmi)|put|move|goes?|leg|mets|pon|coloc)\w*")


_CONTINUA = re.compile(r"[ \t]{1,3}(?:(?:d[aie]|del|dell[aeo]|dei|degli|in|of|du|des|von|do|dos)[ \t]{1,3})?([a-zà-ÿ]{4,})")


def nome_a_meta(testo: str, m: re.Match) -> bool:
    """«In Spese di casa»: il nome della cartella e' piu' lungo, e non si sa quanto."""
    return bool(m["b"] and (x := _CONTINUA.match(testo, m.end())) and not re.fullmatch(_NON_E_DEL_NOME, x[1].lower()))


def davanti(chiesto, file: list[str]) -> dict[str, str]:
    """{file: cartella} per quelli che l'utente ha messo davanti alle altre regole: «se nel nome c'e' scritto vecchio va in Vecchi, di qualunque materia sia». Sta in passa_davanti.py (26/12/2026)."""
    from . import passa_davanti   # solo qui: si appoggia a questo
    return passa_davanti.davanti(chiesto, file)


def forse_davanti(chiesto, file: list[str]) -> set[str]:
    """Quelli che una regola messa davanti alle altre potrebbe prendersi, e dal nome non si vede bene."""
    from . import passa_davanti
    return passa_davanti.forse(chiesto, file)


def eccezione_oscura(chiesto) -> bool:
    """C'e' una regola che passa davanti alle altre, e dal nome non si vede quali file riguarda."""
    from . import passa_davanti
    return passa_davanti.oscura(chiesto)


# ---- quello che non si e' capito fino in fondo: l'app non sposta niente da sola, non prepara chiamate e non ferma l'AI (27/12/2026)

# «Le foto in Foto, anzi no, in Immagini»: finivano in Foto, e l'AI che le metteva in Immagini veniva fermata
_SI_CORREGGE = re.compile(r"(?i)(?<![\w'’])(?:anzi|no,?\s{1,3}(?:aspetta|scusa(?:mi)?)|(?:aspetta|scusa(?:mi)?),?\s{1,3}no|volevo dire|intendevo|ho sbagliato|mi sono sbagliat[oa]|mi correggo|ripensandoci|come non detto|or rather|i meant?|scratch that)(?![\w'’])")
# Una cosa da lasciare, detta in un modo che qui non si sa leggere: «le fatture però no», «ma senza le fatture», «le fatture lasciamole lì», «escludi le fatture». L'app le spostava con le altre.
# Quelle che si capiscono («tranne le fatture», «lasciale lì», «non toccarle») le leggono da_lasciare.py e _fermi_per_tipo: qui non ci sono.
_NON_UN_NOME = r"(?:ho|hai|ha|so|trov\w{1,6}|ved\w{1,6}|dev\w{1,6}|vogl\w{1,6}|vorr\w{1,6}|poss\w{1,6}|serv\w{1,6}|far\w{0,4}|facc\w{1,6}|us[io]|guard\w{1,6}|\w{2,12}[aei]r(?:e|l[aeio]))(?!\w)"   # «ma non le rinominare», «ma non le ho ancora viste»
_FORSE_NO = re.compile(
    r"(?i)(?<![\w'’])(?:(?:per[òo]|pero['’]|invece|ma|per ora|per adesso|per il momento|ancora)\s{1,3}no(?!\w)|(?<=[^\W\d_]{3}\s)no\s{0,3}(?=[,.;:!?\n)]|\Z)"
    rf"|(?:ma|per[òo]|pero['’]|e)\s{{1,3}}non\s{{1,3}}(?:il|lo|la|i|gli|le)\s{{1,3}}(?!{_NON_UN_NOME})(?=[^\W\d_]{{3}})"
    r"|senza\s{1,3}(?:(?:il|lo|la|i|gli|le|quell[aeio])\s|l['’])|(?:tien\w{0,6}|tener(?:e|l[aeio])|tenut[aeio])\s{1,3}(?:[^\s,.;:!?]{1,20}\s{1,3}){0,3}?(?:fuori|da parte|l[iì]|dove)(?!\w)|esclud\w{1,8}"
    r"|salta(?:l[aeio]|rl[aeio])(?!\w)|salta(?:re)?\s{1,3}(?:(?:il|lo|la|i|gli|le|quell[aeio])\s|l['’])|lasci(?:amo(?:l[aeio])?|ano)?(?!\w)|lascer\w{1,5}"
    r"|serv(?:ono|e)\s{1,3}(?:ancora\s{1,3})?(?:l[iì]|qui|qua|dove|fuori|sul|sulla)(?!\w)|(?:restare|rimanere|restano|rimangono)\s{1,3}(?:su|sul|sull[aoe]|sull['’]|nel|nell[aoe]|nell['’])(?!\w)"
    r"|non\s{1,3}(?:(?:le|li|lo|la)\s{1,3})?(?:ri)?metter(?:e|l[aeio]|ci|cel[aeio])(?!\w))")
# «Quelli da rifare per conto loro», «a parte», «tienili separati», e non dice in che cartella: finivano con gli altri
_FORSE_A_PARTE = re.compile(r"(?i)(?<![\w'’])(?:per conto (?:loro|suo|proprio)|a parte|da parte(?!\s{1,3}(?:di|del|dell\w|dei|degli|mia|tua|sua|nostra|loro)(?!\w))|(?:quell[aeio]|tien\w{0,6}|tenere)(?!\w)[^,.;:!?\n]{0,60}?(?<!\w)separat[aeio]"
                            r"|da un['’]\s?altra parte|altrove)(?!\w)")


def _due_posti(testo: str) -> bool:
    """«Le foto del viaggio in Giappone in Viaggi», «le foto che ho fatto in Grecia mettile in Vacanze»: il primo e' il posto di cui parla, e nasceva la cartella Giappone. Non «in Conti, sempre dentro Falegnameria»."""
    trovati = list(_DOVE.finditer(testo))
    for i, (a, b) in enumerate(zip(trovati, trovati[1:])):
        fra = testo[a.end():b.start()]
        if (not fra.strip() or _RIPRENDE.match(fra)) and re.match(r"(?i)in\s", b[0]) and not _QUELLA.match(b[0]) and _vera(a) and _vera(b):
            che = re.split(r"[.;:!?\n]", testo[max(trovati[i - 1].end() if i else 0, a.start() - 200):a.start()])[-1]
            if _parole(_VERBI.sub(" ", che)):   # prima del primo c'e' gia' la cosa
                return True
    return False


def _cartella_a_meta(testo: str) -> bool:
    """«Le fatture del 2024 in 2024 e le foto in Foto»: una cartella col nome di un anno, di un mese o di un tipo di file, che fra le regole non c'e'."""
    trovati, fine, sue = list(_DOVE.finditer(testo)), 0, {liscio(r["in"]) for r in regole(testo)}
    for i, m in enumerate(trovati):
        nome, prima, fine = " ".join((m["a"] or m["b"] or "").split()).strip(" .,'’"), testo[fine:m.start()], m.end()
        if liscio(nome) not in sue and _forse_cartella(nome, re.split(r"[;:!?\n]|\.(?=\s|$)", prima)[-1], testo[m.end():trovati[i + 1].start()] if i + 1 < len(trovati) else None):
            return True
    return False


_DA_SOLO = re.compile(r"(?i)(?<!\w)(?:fa|fanno|faccio|facciamo|vive|vivono|sta|lavora|lavorano|va|vanno|paga|pagano|fatt[oa]|gestisc\w{1,4})\s{1,3}(?:gi[aà]\s{1,3}|sempre\s{1,3}|tutto\s{1,3})?$")
_QUELLE_METTILE = re.compile(r"(?i)(?<!\w)quell[eio]\s{1,3}(?:(?:l[ei]\s{1,3})?(?:mett|spost|infil)\w{1,6}|vanno|va|voglio|vorrei)(?:\s{1,3}(?:tutt[aeio]|insieme|pure|anche|sempre)){0,3}\s{0,3}$")


def _non_coperta(testo: str) -> bool:
    """C'e' una cosa da lasciare, o da tenere per conto suo, detta in un modo che non si sa leggere, e nessuna regola capita la copre."""
    sue = regole(testo)
    if all(r.get("incerta") for r in sue):   # nessuna regola, o nessuna che l'app fa da sola
        return False
    from . import da_lasciare   # solo qui: si appoggia a questo
    capite_ = [(set(v["parole"]), set(v["tipo"])) for v in da_lasciare.cose(testo)] + [(set(pp), set(tt)) for tt, pp in _fermi_per_tipo(testo)] + [({_radice(x)}, set()) for _come, x in _non_toccare(testo)]
    capite_ += [({*r["parole"], *r["nome"]}, set(r["tipo"])) for r in sue if r.get("incerta")]   # «…e le foto in Foto, ma non le foto del mare»: quella regola l'app non la fa da sola
    scorsa = ""
    for f in re.finditer(r"(?:[^.;!?\n]|\.(?=\w))+", testo):
        frase, di_prima, scorsa = f[0], scorsa, f[0]
        segni = [(m, False) for m in _FORSE_NO.finditer(frase)] + [(m, True) for m in _FORSE_A_PARTE.finditer(frase)]
        if not segni:
            continue
        from . import la_vuole_adesso   # solo qui, e solo se serve: si appoggia a questo
        if la_vuole_adesso.vuole_vederla_prima(frase):
            continue
        dove = list(_DOVE.finditer(frase))
        for m, a_parte in segni:
            poi = next((d for d in dove if d.start() >= m.start()), None)
            if a_parte and _DA_SOLO.search(frase[:m.start()]):   # «che lui il 730 se lo fa per conto suo»: non parla dei file
                continue
            if poi and _QUELLE_METTILE.search(frase[m.end():poi.start()]):   # «le voglio per conto loro, perche' mia nipote…: quelle mettile tutte in una cartella Neonato»
                continue
            if poi and (poi.start() < m.end() or not _parole(_VERBI.sub(" ", frase[m.end():poi.start()]))):   # «le voglio per conto loro in Neonato», «le fatture però no: quelle in Fatture»: dove vanno l'ha detto
                continue
            if a_parte and not re.match(r"(?i)quell|tien|tenere", m[0]) and any(d.end() <= m.start() and not re.search(r"\w", frase[d.end():m.start()]) for d in dove):   # «in Neonato, per conto loro»
                continue
            da = max([0, *(d.end() for d in dove if d.end() <= m.start()), *(x.end() for x in re.finditer(r"[,:(]", frase[:m.start()]))])
            a = min([len(frase), *(d.start() for d in dove if d.start() >= m.end()), *(m.end() + x.start() for x in [re.search(r"[,:)]|\s(?:e|ed|ma|per[òo]|mentre)\s", frase[m.end():])] if x)])
            for senza, pezzo in ((frase[da:m.start()] + " " + frase[m.end():a], frase[da:a]), (frase[:m.start()] + " " + frase[m.end():], frase), (di_prima, di_prima)):   # la cosa sta li' accanto; se c'e' solo «tienile», nella frase o in quella prima
                detta = _parole(senza)
                if any({_radice(p) for p in detta} & parole or _tipo(detta) & tipi for parole, tipi in capite_):
                    break
                if (suoi := _tipo(detta)) and not any(r["resto"] or r["tutto"] or r["parole"] or r["tipo"] & suoi for r in sue if not r.get("incerta")):   # «lasciamo perdere le foto, voglio i PDF in Carte»: nessuna regola le sposta
                    break
                if _UNA_COSA.search(pezzo):
                    return True
            else:
                return True
    return False


@functools.lru_cache(maxsize=32)   # per una richiesta si chiede una decina di volte
def _non_capita(testo: str) -> bool:
    return bool(_SI_CORREGGE.search(testo)) or _due_posti(testo) or _cartella_a_meta(testo) or _non_coperta(testo)


def capite(chiesto) -> bool:
    """Le regole si sono capite tutte? «Tutto quello che riguarda…» senza sapere in che cartella: meglio nessuna chiamata pronta che una divisione sbagliata (25/12/2026).
    False anche quando l'utente si corregge («anzi no, in Immagini»), dice due posti di fila («in Giappone in Viaggi»), o c'e' una cosa da lasciare o da tenere a parte che nessuna regola copre (27/12/2026)."""
    testo = str(chiesto or "")[:6000]
    if eccezione_oscura(testo) or _non_capita(testo):
        return False
    if any(nome_a_meta(testo, m) for m in _DOVE.finditer(testo)):   # «le immagini in Immagini scaricate»: il nome della cartella e' piu' lungo
        return False
    frasi = [f for f in re.split(r"[.;!?\n]", testo) if _RIGUARDA.search(f) and _TUTTO.search(f) and not _TENERE.search(f)]
    return len(frasi) <= sum(r["tutto"] for r in regole(testo))


def _fermi_per_tipo(chiesto) -> list[tuple[frozenset, tuple]]:
    """«Gli zip non toccarli», «lascia stare le foto del matrimonio»: [(estensioni, parole che deve avere nel nome)]."""
    fuori = []
    for frase in re.split(r"[;\n]|\.(?=\s|$)|(?<=[,)])\s+(?=(?:ma|però|pero'|mentre|but|und|aber|mais|pero|mas)\b)", str(chiesto or "")[:6000]):
        if not _TENERE.search(frase):
            continue
        for pezzo in re.split(r"[,:]|\b(?:e|ed|né|ma|and|or|nor|but|und|et|y)\b", re.sub(r"[«\"“][^»\"”\n]{1,60}[»\"”]", " ", frase)):
            if _DOVE.search(pezzo) and not _TENERE.search(pezzo):   # «i PDF in Carte»: questa e' una regola
                continue
            parole = [p for p in _parole(re.sub(_TENERE.pattern.replace("(?i)", "(?i:", 1) + ")", " ", _DOVE.sub(" ", pezzo))) if p not in _RESTANO]
            if tipo := _tipo(parole):
                fuori.append((frozenset(tipo), tuple(_radice(p) for p in parole if not _di_un_tipo(p))))
    return fuori


_RESTANO = frozenset("restano resta restare rimangono rimane rimanere stare dove com era erano fuori adesso sono vanno toccarli toccarle toccarlo toccarla spostarli spostarle toccare spostare stay alone where untouched touch move them they are".split())


def _frasi_ferme(chiesto) -> str:
    """Le frasi di «non toccare», senza virgolette: un file col nome detto cosi' com'e' («il file leggere prima lascialo dov'e'»)."""
    return " | ".join(" ".join(re.findall(r"\w+", liscio(f))) for f in re.split(r"[;\n]|\.(?=\s|$)", str(chiesto or "")[:6000]) if _TENERE.search(f) and not _DOVE.search(f))


def _fermo(nome: str, no: list, tipi: list, frasi: str, lasciare=()) -> bool:
    from . import da_lasciare   # solo qui: si appoggia a questo
    if _vietato(nome, no) or lasciare and da_lasciare.e_una(lasciare, nome):   # «i file della tesi lasciali lì» (26/12/2026)
        return True
    gambo, _p, est = nome.rpartition(".")
    intero, detto = liscio(gambo or nome), " ".join(re.findall(r"\w+", liscio(gambo or nome)))
    pezzi = re.findall(r"[^\W\d_]+", intero)
    if any(est.lower() in quali and (not parole or any(_ha(pezzi, intero, p) for p in parole)) for quali, parole in tipi):
        return True
    # «la lista dei gomitoli lasciala dov'è»: e' «lista gomitoli.txt» (26/12/2026)
    if len(detto) < 6 or " " not in detto or not all(p in frasi for p in detto.split()[:12]):   # tremila file: la ricerca si prepara solo per quelli nominati
        return False
    return re.search(rf"(?<!\w){_FRA.join(map(re.escape, detto.split()[:12]))}(?!\w)", frasi) is not None


_FRA = r"(?: (?:di|d|del|dell|dello|della|dei|degli|delle|da|dal|dalla|per|al|alla|con|of|the|for|from|with|der|die|das|den|des|von|vom|mit|f[uü]r|de|du|la|le|les|pour|el|los|las|para|do|dos|das|com)){0,2} "


def _non_toccare(chiesto) -> list[tuple[str, str]]:
    """[("comincia"|"dentro", parola)]: «i file che cominciano con 2027 non spostarli»."""
    fuori = []
    for frase in re.split(r"[;\n]|\.(?=\s|$)|(?<=[,)])\s+(?=(?:e|ma|però|pero'|mentre|and|but|und|aber|et|mais|y|pero|mas)\b)", str(chiesto or "")[:6000]):
        if not _TENERE.search(frase):
            continue
        fuori += [("comincia", liscio(m["x"])) for m in _COMINCIA.finditer(frase)] + [("dentro", liscio(m["x"])) for m in _CON_SCRITTO.finditer(frase)]
        fuori += [("dentro", liscio(m[1])) for m in re.finditer(r"([^\s,;:«»\"“”]{1,80}\.[a-z]\w{1,4})(?!\w)", frase)]
        fuori += [("dentro", liscio(x)) for x in re.findall(r"[«\"“]([^»\"”\n]{2,60})[»\"”]", frase)]
    return list(dict.fromkeys(f for f in fuori if len(f[1]) >= 2))


def _vietato(nome: str, no: list[tuple[str, str]]) -> bool:
    n = liscio(nome)
    return any(n.startswith(x) if come == "comincia" else x in n for come, x in no)


def _quasi(p: str, radice: str) -> bool:
    return len(p) == len(radice) == 4 and p[:3] == radice[:3] and p[3] in "aeio" and radice[3] in "aeio"


def _ha(pezzi: list[str], intero: str, radice: str) -> bool:
    """C'e' quella parola? Anche abbreviata col punto: «ric. 118 Leone.pdf», «cert. medico». E «rosa», quando ha detto «le rose»."""
    return any(p.startswith(radice) or _quasi(p, radice) for p in pezzi) or any(len(x) >= 3 and radice.startswith(x) for x in (re.findall(r"(?<!\w)([^\W\d_]{3,6})\.(?=\s)", intero) if "." in intero else ()))


def _livello(regola: dict, nome: str, testo: str) -> int:
    """Quanto quel file e' di quella cartella: 4 = «tutto quello che riguarda…», 3 = dal nome, 2 = dal tipo, 1 = da quello che c'e' scritto, 0 = no."""
    (intero, pezzi), est, dentro = _pezzi(nome), nome.rpartition(".")[2], liscio(testo)
    scritte = re.findall(r"[^\W\d_]+", dentro[:900])
    parole, tipo_giusto = regola["parole"], est.lower() in regola["tipo"]
    if regola["tutto"]:
        if est.lower() in ("xls", "xlsx", "xlsm", "ods", "csv"):   # le ore di tutti i cantieri, con una riga anche per Nocera, non sono «di Nocera»: conta come comincia
            scritte = re.findall(r"[^\W\d_]+", dentro[:120])
        return 4 if parole and (all(_ha(pezzi, intero, p) for p in parole) or all(any(s.startswith(p) for s in scritte) for p in parole)) else 0
    if regola.get("nel_nome"):
        from . import passa_davanti
        return 3 if (tipo_giusto or not regola["tipo"]) and any(passa_davanti.nome_con(d, intero, pezzi) for d in regola["nel_nome"]) else 0
    if regola.get("insieme"):
        from . import cose_insieme
        inizio = re.findall(r"[^\W\d_]+", dentro[:260])
        return cose_insieme.quanto(regola["insieme"], est, pezzi, intero) or int(any(v["parole"] and not v["tipo"] and all(any(s.startswith(p) for s in inizio) for p in v["parole"]) for v in regola["insieme"]))
    if regola["tipo"]:
        if not tipo_giusto:
            return 0
        return 2 if not parole else 3 if any(_ha(pezzi, intero, p) for p in parole) else 0
    if parole and any(_ha(pezzi, intero, p) for p in parole) or regola["nome"] and all(_ha(pezzi, intero, p) for p in regola["nome"]):
        return 3
    inizio = re.findall(r"[^\W\d_]+", dentro[:260])
    return 1 if any(s.startswith(p) for p in parole for s in inizio) else 0


def _giusta(regola: dict, nome: str, cartella: set[str]) -> bool:
    """La parola c'e' davvero, e non e' solo l'inizio di un'altra: «i conti in Conti», e «contratto Verdolini.pdf». E c'e' tutto quello che ha detto: «i contratti firmati». cartella: le parole di quella da dividere, «le foto del cantiere» in Cantiere."""
    intero, pezzi = _pezzi(nome)
    if regola.get("incerta") or regola.get("come") and nome.rpartition(".")[2].lower() not in regola["come"] or (suoi := _anni(intero)) and (di_lei := _anni(regola["in"])) and not suoi & di_lei:   # «le fatture in Fatture 2025», e «fattura 2024 Orsini.pdf»
        return False
    if regola.get("insieme"):
        from . import cose_insieme
        return cose_insieme.di_sicuro(regola["insieme"], pezzi, intero)
    quali = () if regola.get("nel_nome") else (*regola["parole"], *regola["nome"])
    return (not any(p.startswith(r) for r in quali for p in pezzi) or any(p.startswith(r) and len(p) - len(r) <= 3 for r in quali for p in pezzi)) and all(
        r in cartella or (any(_ha_numero(intero, q) for q in (regola["stringe"] if _UN_ANNO.fullmatch(r) else [r]) if q.isdigit() and (len(q) == 4) == (len(r) == 4)) if r.isdigit() else r != _MAI and _ha(pezzi, intero, r)) for r in regola["stringe"])


def _nel_resto(resto: dict, nome: str) -> bool:
    """«Le altre in Varie» sono le altre bollette, se parlava di bollette: questa lo e'?"""
    from . import cose_insieme
    senza, _punto, est = nome.rpartition(".")
    intero = liscio(senza or nome)
    return resto["solo"] is None or bool(cose_insieme.quanto(resto["solo"], est, re.findall(r"[^\W\d_]+", intero), intero))


def _nominato(nome: str, a_parte: list[set[str]]) -> bool:
    sue = {_radice(p) for p in _parole(nome.rpartition(".")[0] or nome) if len(p) >= 4 and not _di_un_tipo(p)} if a_parte else set()
    return bool(sue) and any(sue <= parole or len(sue & parole) > 1 for parole in a_parte)


def _detti_a_parte(chiesto, cartella: str) -> list[set[str]]:
    """Le parole delle frasi che parlano di qualcosa senza dire in che cartella va: «la lista dei gomitoli mi serve a portata di mano» non e' una regola, ma di «lista gomitoli.txt» ha detto qualcosa."""
    from . import cose_insieme
    sua = {_radice(p) for p in _parole(re.sub(r"[\\/]", " ", cartella))}
    return [parole for f in re.split(r"[;!?\n]|\.(?=\s|$)", cose_insieme.senza_l_elenco(chiesto)) if not _DOVE.search(f) and not _CREA_CON.search(f) and (parole := {_radice(p) for p in _parole(f) if not _di_un_tipo(p)} - sua)][:60]


def dividi(chiesto, file: list[str], testi: dict | None = None, cartella: str = "") -> dict:
    """{"piano": {cartella: [file]}, "fermi": quelli che non vuole toccati, "dubbi": {file: [cartelle]}, "fuori": che non c'entrano con niente, "sicuri": quelli che vanno bene per una cartella sola, "deboli": nel piano ci sono, ma la
    regola dice anche qualcosa che dal nome non si vede}. cartella: quella da dividere, che fra quelle dove mettere le cose non c'e' («le ho salvate nella cartella Lisbona»)."""
    testi, no, regole_ = testi or {}, _non_toccare(chiesto), [r for r in regole(chiesto) if not (cartella and _e_questa(chiesto, cartella, r["in"]))]
    from . import da_lasciare, passa_davanti
    eccezioni = {liscio(e["in"]) for e in passa_davanti.eccezioni(chiesto) if e["in"]} if any(r.get("per") for r in regole_) else ()
    regole_ = [{**r, "incerta": False} if r.get("per") and liscio(r["per"]) in eccezioni else r for r in regole_]   # «quelle del furgone tutte in Furgone, qualsiasi cosa siano»: quali sono lo sa gia' passa_davanti.py
    tipi, frasi, lasciare = _fermi_per_tipo(chiesto), _frasi_ferme(chiesto), da_lasciare.cose(chiesto)
    piano, fermi, dubbi, fuori, sicuri, dal_tipo = {r["in"]: [] for r in regole_}, [], {}, [], [], []
    a_parte, sue = _detti_a_parte(chiesto, cartella) if cartella else [], {_radice(p) for p in _parole(re.sub(r"[\\/]", " ", cartella))} | set(re.findall(r"\d+", cartella))
    regole_ = [{**r, "parole": []} if r["tipo"] and not r["tutto"] and set(r["parole"]) <= sue else r for r in regole_]   # «le foto del cantiere in Foto», nella cartella Cantiere: tutte, e non quelle con scritto «cantiere»
    resto, prima_di_tutte = next((r for r in regole_ if r["resto"]), None), {f: c for f, c in davanti(chiesto, file).items() if not (cartella and _e_questa(chiesto, cartella, c))}
    contesi, forse, altri = forse_davanti(chiesto, file) | da_lasciare.incerti(lasciare, file), [], {r["in"]: r["si_vede"] for r in regole_ if r.get("altri")}
    non_lei, chissa = _non_quelle(regole_, file, testi, sue)
    for f in file:
        if _fermo(f, no, tipi, frasi, lasciare):
            fermi.append(f)
            continue
        if f in prima_di_tutte:
            piano.setdefault(prima_di_tutte[f], []).append(f)
            sicuri.append(f)
            continue
        voti: dict[str, int] = {}
        for i, r in enumerate(regole_):   # due regole per la stessa cartella: conta la migliore
            if not r["resto"] and f not in non_lei.get(i, ()):
                voti[r["in"]] = max(voti.get(r["in"], 0), _livello(r, f, str(testi.get(f) or "")))
        meglio = max(voti.values(), default=0)
        dove = [c for c, v in voti.items() if v == meglio] if meglio else []
        if len(dove) == 1 and any(r["in"] == dove[0] and f in chissa.get(i, ()) for i, r in enumerate(regole_)):
            dubbi[f] = dove
        elif len(dove) == 1:
            piano[dove[0]].append(f)
            if dove[0] in altri:   # «le altre foto in Foto», dopo «quelle di Anna in Anna»: «IMG_2.jpg» potrebbe essere di Anna
                sicuri += [f] if altri[dove[0]] and not _nominato(f, a_parte) else []
            elif meglio == 4 or sum(v > 1 for c, v in voti.items() if c not in altri) == 1 and any(r["in"] == dove[0] and _giusta(r, f, sue) for r in regole_) and not _nominato(f, a_parte):
                sicuri.append(f)
            dal_tipo += [f] if meglio == 2 else []
        elif dove:
            dubbi[f] = dove
        elif resto:   # e' sicuro solo quando si vede da fuori: «le foto in Foto, il resto in Varie». «Le fatture in Fatture, il resto in Varie», e «scan0021.pdf» puo' essere una fattura (26/12/2026)
            piano[resto["in"]].append(f)
            suo = _nel_resto(resto, f)
            sicuri += [f] if suo and resto["si_vede"] and not _nominato(f, a_parte) else []
            forse += [] if suo else [f]
        else:
            fuori.append(f)
    a_parole = [r["tipo"] for r in regole_ if r["parole"] and not r["tutto"] and not r.get("proprio")]   # «gli attestati in Attestati, i PDF in Carte»: potrebbe essere un attestato anche «corso.pdf». «Le cose da neonato in Neonato, le foto in Foto»: e «scarpine.jpg»?
    da_vedere = {f for r in regole_ if r.get("incerta") for f in piano[r["in"]]}   # «le foto in Foto, quelle sfocate buttale»
    sicuri = [f for f in sicuri if f not in contesi and f not in da_vedere and not (f in dal_tipo and any(not t or f.rpartition(".")[2].lower() in t for t in a_parole))]
    deboli = [f for c, ff in piano.items() for f in ff if f not in sicuri and (f in dal_tipo or f in forse or not any(r["in"] == c and _giusta(r, f, sue) for r in regole_) or _nominato(f, a_parte))]
    return {"piano": {c: ff for c, ff in piano.items() if ff}, "fermi": fermi, "dubbi": dubbi, "fuori": fuori, "sicuri": sicuri, "deboli": deboli}


def vuole(chiesto) -> bool:
    """Vuole mettere in ordine una cartella (con o senza regole)."""
    t = str(chiesto or "")[:6000]
    if not _RIORDINA.search(t) or len(regole(t)) < 2 and numeri_in_ordine.vuole(t):   # «rinominale mettendo davanti un numero, in ordine di data»: restano dove sono, cambia solo il nome (26/12/2026)
        return False
    return (len(regole(t)) >= 2 or bool(re.search(r"(?i)\b(?:in ordine|d['’]ordine|riordin\w+|organi[zs]z?\w*|smist\w+|raggrupp\w+|suddivid\w+|divid\w+|tidy|sort\b|clean up|aufräum\w*|sortier\w*|ordena\w*|range[rz]?|trie[rz]?|classe[rz]?|arrum\w+|sistem\w+)\b", t)
                                          and re.search(r"(?i)\b(?:cartell\w*|file\w*|desktop|scrivania|download\w*|scaricat\w*|documenti|documents|folder\w*|ordner|dossier|carpeta|pasta|foto|macello|casino|mess)\b", t)))


def da_leggere(chiesto, file: list[str], foto: bool = False) -> list[str]:
    """I documenti che dal nome non si capisce che cosa sono: quelli vanno aperti. foto: quel PC legge anche le parole di una foto."""
    d, tutto = dividi(chiesto, file), [r for r in regole(chiesto) if r["tutto"]]
    quali = [*d["fuori"], *d["dubbi"]]
    if tutto:   # «quello che riguarda la casa di Nocera, di qualunque tipo»: puo' starci scritto dentro, anche in un PDF che dal tipo andrebbe in Carte
        quali += [f for c, ff in d["piano"].items() if c not in [r["in"] for r in tutto] for f in ff]
    foto = foto and sum(map(scritte_foto.e_foto, quali)) <= scritte_foto.FOTO_INSIEME
    return [f for f in quali if f.rpartition(".")[2].lower() in _CON_PAROLE or foto and scritte_foto.e_foto(f)][:QUANTI_LEGGERE] if regole(chiesto) and capite(chiesto) else []


# ---- quello che si dice a Jack

def _arrivo(chiesto, cartella: str, dove: str) -> str:
    li, parti = _posto(chiesto, dove), re.split(r"[\\/]", dove)
    if len(parti) > 1 and not li:   # «Temi/Vecchi», e i file stanno in «Download/Temi»; «Documenti/Contratti», e stanno nei Download
        if re.fullmatch(r"desktop|scrivania|document[is]|downloads?|scaricati|immagini|pictures", liscio(parti[0])):
            return "/".join([{"scrivania": "Desktop", "scaricati": "Download"}.get(liscio(parti[0]), parti[0]), *parti[1:]])
        if liscio(parti[0]) == _ultima(cartella):
            dove = "/".join(parti[1:])
    return f"{li or cartella.rstrip(chr(92) + '/')}/{dove}"


def _e_questa(chiesto, cartella: str, dove: str) -> bool:
    return liscio(re.split(r"[\\/]", cartella.rstrip("\\/"))[-1]) == liscio(dove) and not _posto(chiesto, dove)


def mossa(chiesto, cartella: str, dove: str, file: list[str], nomi: dict | None = None) -> dict:
    """nomi: come si chiamera' ognuno, se l'utente ha chiesto anche di rinominarli (a_intervalli.py)."""
    return {"azione": "sposta", "cartella": cartella, "file": file, "in": _arrivo(chiesto, cartella, dove), **({"nomi": [nomi[f] for f in file]} if nomi and all(f in nomi for f in file) else {})}


def _chiamata(chiesto, cartella: str, dove: str, file: list[str], nomi: dict | None = None) -> str:
    return "pc_file_cambia " + json.dumps(mossa(chiesto, cartella, dove, file, nomi), ensure_ascii=False)


def _posto(chiesto, dove: str) -> str:
    """«in una cartella Fatture nei Documenti»: la cartella sta la', non dove sono adesso i file."""
    m = re.search(rf"(?i)(?-i:{re.escape(dove)})[»\"”]?\s*,?\s+(?:(?:che (?:sta|c['’]è|ho)|dentro|a?i|nei|nelle|sul|sulla|in|on|inside|under|im|auf|dans|sur|en|nos|nas)\s+)+(?:(?:i|il|la|the|my|dem|mes|le|mis|los|meus|mio|miei)\s+)*(?P<x>desktop|scrivania|"
                  r"documenti|documents|dokumente|documentos|downloads?|scaricati|immagini|pictures)\b", str(chiesto or ""))
    x = liscio(m["x"]) if m else ""
    return "Desktop" if x in ("desktop", "scrivania") else "Download" if x.startswith(("download", "scaric")) else "Immagini" if x.startswith(("immag", "pict")) else "Documenti" if x else ""


def _inizio(testo) -> str:
    return " ".join(str(testo or "").split())[:110]


def _virgolette(file, quanti: int = 25) -> str:
    file = list(file)
    return ", ".join(f"«{f}»" for f in file[:quanti]) + (f" e altri {len(file) - quanti}" if len(file) > quanti else "")


def _non_questa(chiesto, cartella: str) -> bool:
    """«La cartella Lana che ho sul desktop», e davanti c'e' il Desktop: i file da dividere non sono questi. O e' quella che non vuole toccata (26/12/2026)."""
    from . import divisa_dall_app   # solo qui: si appoggia a questo
    ultima = liscio(re.split(r"[\\/]", cartella.rstrip("\\/"))[-1])
    return ultima in divisa_dall_app.ferme(chiesto) or any(re.fullmatch(r, ultima) for r in divisa_dall_app._POSTI.values()) and divisa_dall_app.ne_nomina_un_altra(chiesto)


def sotto_l_elenco(stato: dict, chiesto, testo: str, testi: dict) -> str:
    """Le chiamate gia' pronte, sotto l'elenco della cartella. "" = l'utente non ha dato regole, o qui non c'e' niente da dividere."""
    cartella, file = nomi_da_esempio.nell_elenco(testo)
    prima = stato.get("in_ordine") or {}
    if not cartella or prima and prima["cartella"] != cartella and (prima["dove"] or not file):   # sta guardando com'e' venuta una delle cartelle nuove
        return ""
    if _non_questa(chiesto, cartella):
        return ""
    from . import rimasta_vuota
    rimasta_vuota.segna(stato, cartella, testo)
    prima = prima if prima.get("cartella") == cartella else {}
    if prima.get("decisa"):   # divisa file per file: riguardandola si vede solo che cosa resta. Prima si rifaceva il conto con le sole parole, e «restano» si perdeva (26/12/2026)
        prima["file"] = file
        mancano = fuori_posto(stato)[0]
        return "\n\nRestano da spostare, da quello che ha detto l'utente:\n" + "\n".join(_chiamata(chiesto, cartella, c, ff, prima.get("nomi")) for c, ff in mancano.items()) if mancano else ""
    d = dividi(chiesto, file, testi, cartella)   # senza quella stessa: «le ho salvate nella cartella Lisbona» e' dove sono gia'
    bene = bool(regole(chiesto)) and capite(chiesto)
    stato["in_ordine"] = {"cartella": cartella, "chiesto": str(chiesto or ""), "file": file, "va_in": {**prima.get("va_in", {}), **{f: c for c, ff in d["piano"].items() for f in ff}}, "fermi": sorted({*prima.get("fermi", []), *d["fermi"]}),
                          "dove": prima.get("dove", {}), "con_regole": bene, "sicuri": sorted({*prima.get("sicuri", []), *d["sicuri"]}) if bene and "\n… altri " not in str(testo) else [], "provati": prima.get("provati", []),
                          "dubbi": d["dubbi"], "fuori": d["fuori"], "deboli": d["deboli"]}
    if not d["piano"] or not capite(chiesto):
        return ""
    lette = [f for f in file if testi.get(f)]
    return ("\n\nDIVISI DALL'APP con le regole dell'utente" + (f" (di {_virgolette(lette, 6)} il nome non dice niente: ho guardato dentro)" if lette else "") + ". Se vanno bene falle tutte insieme, cosi' come sono:\n"
            + "\n".join(_chiamata(chiesto, cartella, c, ff) for c, ff in d["piano"].items())
            + (f"\nNon si toccano, l'ha detto l'utente: {_virgolette(d['fermi'])}." if d["fermi"] else "")
            + (f"\nPossono andare in due posti, decidi tu da quello che ha detto: {'; '.join(f'«{f}» ({' o '.join(c)})' for f, c in list(d['dubbi'].items())[:10])}." if d["dubbi"] else "")
            + (f"\nNon sono niente di quello che ha detto: {'; '.join(f'«{f}»' + (f' (dentro: «{_inizio(testi[f])}»)' if testi.get(f) else ' (dentro non ci sono parole: e una scansione, per capirla guardala con pc_apri)' if f in testi else '') for f in d['fuori'][:15])}. Restano dove sono, e alla fine dillo." if d["fuori"] else ""))


def con_queste(stato: dict, chiesto, testo: str, va_in: dict[str, str], dubbi: dict[str, list[str]], testi: dict) -> str:
    """Come sotto_l_elenco(), ma dove va ognuno l'ha detto un'AI a cui si e' chiesto solo quello (in_quale_cartella.py). Quello che l'utente non vuole toccato resta fermo in ogni caso."""
    cartella, file = nomi_da_esempio.nell_elenco(testo)
    from . import da_lasciare
    no, tipi, frasi, lasciare = _non_toccare(chiesto), _fermi_per_tipo(chiesto), _frasi_ferme(chiesto), da_lasciare.cose(chiesto)
    fermi = [f for f in file if _fermo(f, no, tipi, frasi, lasciare)]
    dove = {f: c for f, c in va_in.items() if c != "RESTA" and f not in fermi and f in file}
    piano: dict[str, list[str]] = {}
    for f in file:
        if f in dove and not _e_questa(chiesto, cartella, dove[f]):
            piano.setdefault(dove[f], []).append(f)
    restano, non_so = [f for f in file if va_in.get(f) == "RESTA" and f not in fermi], {f: c for f, c in dubbi.items() if f not in fermi and f in file}
    questa, prima = stato.get("da_dividere") or {}, stato.get("in_ordine") or {}
    stato["in_ordine"] = {"cartella": cartella, "chiesto": str(chiesto or ""), "file": file, "va_in": {f: c for c, ff in piano.items() for f in ff}, "fermi": fermi, "restano": restano, "dove": prima.get("dove", {}) if prima.get("cartella") == cartella else {},
                          "con_regole": True, "decisa": True, "dubbi": non_so, "sicuri": [f for f in questa.get("sicuri") or () if f in dove] if questa.get("cartella") == cartella else [], "provati": prima.get("provati", []) if prima.get("cartella") == cartella else []}
    if not piano:
        return ""
    restano = [*fermi, *restano]
    return ("\n\nDIVISI DALL'APP, file per file, con le parole dell'utente. Falle tutte insieme, cosi' come sono:\n" + "\n".join(_chiamata(chiesto, cartella, c, ff) for c, ff in piano.items())
            + (f"\nRestano dove sono, da quello che ha detto: {_virgolette(restano)}." if restano else "")
            + venduti_a_prezzo.per_cartella(piano, testi, chiesto)
            + (f"\nDi questi non si capisce dove vanno: {'; '.join(f'«{f}»' + (f' ({' o '.join(c)})' if c else '') + (f' (dentro: «{_inizio(testi[f])}»)' if testi.get(f) else '') for f, c in list(non_so.items())[:12])}. "
               "Se non lo capisci nemmeno tu lasciali li', e alla fine dillo." if non_so else ""))


def da_elencare(stato: dict, a: dict, chiesto) -> str:
    """Comincia a spostare senza aver guardato che cosa c'e' nella cartella: quella da elencare. "" = gia' vista, o non e' una divisione con le sue regole."""
    from . import in_quale_cartella   # solo qui: si appoggia a questo
    if stato.get("in_ordine") or not in_quale_cartella.vuole(chiesto) and (not vuole(chiesto) or len(regole(chiesto)) < 2 or not capite(chiesto)):
        return ""
    posti = {re.sub(r"[\\/]?[^\\/]*$", "", f) for f in _file(a) if re.search(r"[\\/]", f)}
    cartella = str(a.get("cartella") or "").strip() or (posti.pop() if len(posti) == 1 else "")
    ultima = re.split(r"[\\/]", cartella.rstrip("\\/"))[-1]
    return "" if liscio(ultima) in {liscio(r["in"]) for r in regole(chiesto)} and (not in_quale_cartella.vuole(chiesto) or in_quale_cartella.d_arrivo(chiesto, ultima)) else cartella   # quella e' gia' una di arrivo


def _file(a: dict) -> list[str]:
    f = a.get("file")
    return [str(x).strip() for x in (f if isinstance(f, (list, tuple)) else [f] if f else []) if str(x).strip()]


def _mossi(o: dict, a: dict) -> list[str]:
    """I file di quella cartella che questa chiamata sposterebbe, col loro nome vero: anche «*.pdf», «foto», o il nome senza estensione."""
    fuori, altra = [], str(a.get("cartella") or "").strip()
    if altra and _ultima(altra) != _ultima(o["cartella"]):
        return []
    for t in _file(a) or (["*"] if altra or a.get("per") else []):
        posto, nome = re.sub(r"[\\/]?[^\\/]*$", "", t), re.split(r"[\\/]", t)[-1]
        if posto and _ultima(posto) != _ultima(o["cartella"]):
            continue
        for pezzo in nome.split(";"):
            n = liscio(pezzo.strip())
            fuori += [f for f in o["file"] if (fnmatch.fnmatch(liscio(f), n) if any(c in n for c in "*?") else n in (liscio(f), liscio(f.rpartition(".")[0])))]
    return list(dict.fromkeys(fuori))


def _del_tipo(o: dict, a: dict) -> list[str]:
    """«foto», per mese: il PC le prende tutte, anche quella che l'utente ha detto di lasciare li' (26/12/2026)."""
    tipi = {e for t in _file(a) for r, ee in _TIPI if re.match(r, liscio(t)) for e in ee.split()}
    return [f for f in _mossi(o, {**a, "file": ["*"]}) if f.rpartition(".")[2].lower() in tipi] if tipi else []


def con_l_arrivo(stato: dict, azione: str, a: dict) -> dict:
    """«sposta» le foto, con la sola «cartella»: Foto. Quei file li ha visti nella cartella di sopra: Foto e' dove devono andare, non dove stanno (la stessa chiamata sbagliata quattro volte, 24/12/2026)."""
    detti, sua = _file(a), str(a.get("cartella") or "").strip()
    if azione not in ("sposta", "copia") or not sua or not detti or str(a.get("in") or "").strip() or a.get("per") or any(re.search(r"[\\/*?]", d) for d in detti):
        return a
    intera = lambda t: [liscio(p) for p in _PARTI.split(t) if p]  # noqa: E731
    for n, _x, e in reversed([*(stato.get("fatti_prima") or []), *(stato.get("fatti_pc") or [])]):
        dove, file = nomi_da_esempio.nell_elenco(str(e)) if n == "pc_file_leggi" else ("", [])
        if dove and {liscio(d) for d in detti} <= {liscio(f.rstrip("/")) for f in file}:
            return a if intera(dove)[-len(intera(sua)):] == intera(sua) else {**a, "in": sua, "cartella": dove}
    return a


def la_stessa(stato: dict, azione: str, a: dict) -> dict:
    """«Bruni Michela», e la cartella decisa si chiama «Michela Bruni»: sono le stesse parole, ed e' la stessa cartella. Prima il gesto era rifiutato, oppure restavano tutte e due, una vuota (26/12/2026)."""
    o, arrivo = stato.get("in_ordine") or {}, str(a.get("in") or "").rstrip("/\\ ")
    if azione not in ("sposta", "copia", "crea_cartella") or not o.get("va_in") or not arrivo:
        return a
    ultimo = re.split(r"[\\/]", arrivo)[-1]
    parole = lambda t: sorted(re.findall(r"[^\W_]+", liscio(t)))  # noqa: E731
    sue = parole(ultimo)
    nomi = {re.split(r"[\\/]", c.rstrip("/\\"))[-1] for c in o["va_in"].values()}
    vere = [c for c in nomi if len(sue) > 1 and parole(c) == sue]
    return {**a, "in": arrivo[:len(arrivo) - len(ultimo)] + vere[0]} if len(vere) == 1 and vere[0] != ultimo and ultimo not in nomi else a


def prima(stato: dict, a: dict) -> str:
    """Sta per metterne uno nella cartella sbagliata: «contratto NOCERA.pdf» fra i PDF, e l'utente voleva insieme tutto quello che riguarda Nocera. O sposta quello che non andava toccato (25/12/2026).
    Rifatta uguale passa: ci ha pensato."""
    o = stato.get("in_ordine")
    if not o or not o.get("con_regole") or not o.get("va_in"):
        return ""
    mossi, arrivo = _mossi(o, a), _ultima(str(a.get("in") or ""))
    presi = mossi or _del_tipo(o, a)
    storti = {f: o["va_in"][f] for f in [*mossi, *_ripresi(o, a)] if f in o["va_in"] and (a.get("per") or _ultima(o["va_in"][f]) != arrivo)}
    fermi, firma = [f for f in presi if f in o["fermi"] or f in o.get("restano", ())], json.dumps([sorted(presi or storti), arrivo], ensure_ascii=False)
    if not (storti or fermi) or firma in o.setdefault("ripensati", []):
        return ""
    o["ripensati"].append(firma)
    mancano = fuori_posto(stato)[0]
    if storti and not fermi and all(_ultima(o["dove"].get(f, "")) == _ultima(c) for f, c in storti.items()):   # li ha appena spostati l'app, e l'AI li vuole mettere altrove
        return f"NON SPOSTATO: questi sono gia' al loro posto, da quello che ha detto l'utente: {'; '.join(f'«{f}» in «{c}»' for f, c in list(storti.items())[:12])}. " + (
            "Mancano solo questi:\n" + "\n".join(_chiamata(o["chiesto"], o["cartella"], c, ff, o.get("nomi")) for c, ff in mancano.items()) if mancano else "Non c'e' altro da spostare: rispondi all'utente.")
    dove: dict[str, list[str]] = {}
    for f, c in storti.items():
        dove.setdefault(c, []).append(f)
    detti, dubbi = [f for f in fermi if f in o["fermi"]], [f for f in fermi if f not in o["fermi"]]   # «riepilogo (3).xlsx»: l'utente non ne aveva detto niente, era Jack a non sapere dove andasse (27/12/2026)
    return ("NON SPOSTATO: " + (f"questi l'utente non li vuole toccati: {_virgolette(detti, 8)}. " if detti else "") + (f"di questi, da quello che ha detto l'utente, non e' chiaro dove vanno: {_virgolette(dubbi, 8)}. Aprili con pc_file_leggi: se c'e' scritto, spostali uno per uno; se no chiediglielo. " if dubbi else "")
            + ("da quello che ha detto l'utente " + "; ".join(f"{_virgolette(ff, 8)} va in «{c}»" for c, ff in dove.items()) + ". " if dove else "")
            + ("Le chiamate giuste, tutte insieme:\n" + "\n".join(_chiamata(o["chiesto"], o["cartella"], c, ff, o.get("nomi")) for c, ff in mancano.items()) if mancano else "Gli altri sono gia' al loro posto."))


_CREATA = re.compile(r"Creata la cartella ([^,\n]{1,300}), controllato|Spostati in ([^:\n]{1,300}): [^\n]*\(cartella creata adesso\)")
_PARTI = re.compile(r"[\\/]+")


_UNA_CARTELLA = re.compile(r"\b(?:cartell[ae]|sottocartell[ae]|folders?|subfolders?|director(?:y|ies)|ordner|dossiers?|carpetas?|pastas?)\b")


def con_l_asterisco(stato: dict, a: dict, chiesto) -> str:
    """«*» da Uncinetto a Schemi, poi «*» a Foto, poi «*» ad Appunti: con «tutto» si porta via anche le cartelle appena fatte, una dentro l'altra, e quella che l'utente voleva lasciare li' (26/12/2026). "" = si puo'."""
    from . import da_lasciare
    file = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    stella = next((str(f).strip() for f in file if f and _PARTI.split(str(f).strip())[-1] == "*"), "")
    if not stella or a.get("per"):
        return ""
    da = [p.lower() for p in _PARTI.split(str(a.get("cartella") or "").strip()) if p] + [p.lower() for p in _PARTI.split(stella)[:-1] if p]
    va = [p.lower() for p in _PARTI.split(str(a.get("in") or "").strip()) if p]
    li, detti = [], [str(e) for _n, _a, e in [*(stato.get("fatti_prima") or []), *(stato.get("fatti_pc") or [])]]
    for m in (m for e in detti for m in _CREATA.finditer(e)):
        pezzi = [p for p in _PARTI.split((m[1] or m[2]).strip()) if p]
        if len(pezzi) > 1 and (not da or pezzi[-2].lower() == da[-1]) and pezzi[-1].lower() != (va[-1] if va else ""):
            li.append(pezzi[-1])
    lasciare = not (stato.get("in_ordine") or {}).get("con_regole") and (_non_toccare(chiesto) or da_lasciare.cose(chiesto) or _UNA_CARTELLA.search(_frasi_ferme(chiesto)))   # «la cartella Mercatino non toccarla»
    if not li and not lasciare:
        return ""
    return (f"NON SPOSTATO: «*» vuol dire proprio tutto, e si porterebbe via anche " + (f"le cartelle appena fatte li' dentro ({_virgolette(list(dict.fromkeys(li)), 8)})" if li else "quello che l'utente ha detto di lasciare dov'e'")
            + ". Scrivi in «file» i nomi di quelli da spostare, uno per uno, o «*.pdf» se sono tutti dello stesso tipo.")


def gia_visti(stato: dict, azione: str, a: dict) -> bool:
    """Questi file li ha gia' letti, o li manda li' la regola dell'utente: un nome che «non sembra dello stesso tipo» non dice piu' niente. Dopo aver letto gli attestati, «corso.pdf» era rifiutato
    perche' l'utente aveva detto «attestati» (26/12/2026)."""
    nome = lambda f: re.split(r"[\\/]", str(f))[-1].lower()  # noqa: E731
    file = a.get("file")
    suoi = [nome(f) for f in (file if isinstance(file, list) else [file]) if f]
    letti = {nome(d) for d in stato.get("documenti_letti") or ()} | {nome(f) for f in (stato.get("in_ordine") or {}).get("va_in") or ()}
    letti |= {nome(f) for v in (stato.get("ultime_versioni") or {}).values() for f, _quando in v}   # «l'ultima versione di ogni capitolo»: «cap 3.docx» e' un capitolo (1/1/2027)
    return azione in ("sposta", "copia") and bool(suoi) and all(f in letti for f in suoi)


def segna(stato: dict, azione: str, a: dict, esito: dict) -> None:
    """Dove sono finiti davvero, detto dal PC."""
    o = stato.get("in_ordine")
    if not o:
        return
    if azione == "annulla":
        o["dove"], o["nuovo_nome"] = {}, {}
    elif azione == "sposta" and a.get("per") and int(esito.get("quanti") or 0):   # divisi dal PC, uno per uno: dire «sono nella cartella sbagliata» faceva spostare di nuovo le foto, e diventavano «DSC_0412 (2).jpg» (26/12/2026)
        stato.pop("in_ordine", None)
    elif azione == "sposta" and int(esito.get("quanti") or 0):
        nomi, nuovi, li = _com_erano(esito), o.setdefault("nuovo_nome", {}), str(esito.get("in") or "")
        torna = {n: f for f, n in nuovi.items()}   # gia' spostata una volta, e li' le era toccato un nome nuovo
        for prima, adesso in nomi:
            f = prima if prima in o["file"] and prima not in o["dove"] else torna.get(prima, prima)
            o["dove"][f] = li
            nuovi.pop(f, None)
            if adesso != f:
                nuovi[f] = adesso
    elif azione in ("rinomina", "cestina", "comprimi"):   # i nomi non sono piu' quelli: il confronto non vale
        stato.pop("in_ordine", None)


_CAMBIA_NOME = re.compile(r"«([^«»]{1,200})» c'era gia': il nuovo si chiama «([^«»]{1,200})»")


def _com_erano(esito: dict) -> list[tuple[str, str]]:
    """[(come si chiamava, come si chiama adesso)] di quelli spostati. Dove c'era gia' un file con quel nome il nuovo ne prende un altro: «IMG_2031.jpg» era in Foto come «IMG_2031 (2).jpg», e in fondo a un
    lavoro riuscito c'era scritto che restava da spostare (26/12/2026)."""
    adesso, prima = [str(f) for f in esito.get("file") or []], esito.get("erano")
    if isinstance(prima, list) and len(prima) == len(adesso):
        return list(zip(map(str, prima), adesso))
    dal = {b: a for a, b in _CAMBIA_NOME.findall(str(esito.get("testo") or ""))}   # il programma del PC di prima della 21 lo dice solo a parole
    return [(dal.get(f, f), f) for f in adesso]


def _ultima(dove: str) -> str:
    return liscio(re.split(r"[\\/]", dove.rstrip("\\/"))[-1])


def _ripresi(o: dict, a: dict) -> list[str]:
    """Quelli al loro posto che questa chiamata porterebbe via: «vecchio statistica.pdf» da Vecchi a Statistica (26/12/2026). In una sottocartella si': «le foto in Foto, e li' dentro per anno»."""
    da, verso, fuori = str(a.get("cartella") or "").strip(), [liscio(p) for p in _PARTI.split(str(a.get("in") or "")) if p], []
    if a.get("per"):
        return []
    for t in _file(a) or (["*"] if da else []):
        posto, n = re.sub(r"[\\/]?[^\\/]*$", "", t) or da, liscio(re.split(r"[\\/]", t)[-1])
        if not posto or _ultima(posto) in verso[:-1] and _ultima(posto) != _ultima(o["cartella"]):
            continue
        fuori += [f for f, li in o["dove"].items() if f in (o.get("sicuri") or ()) and f in o["va_in"] and _ultima(li) == _ultima(posto) == _ultima(o["va_in"][f]) and fnmatch.fnmatch(liscio((o.get("nuovo_nome") or {}).get(f, f)), n)]
    return list(dict.fromkeys(fuori))


def _sta_in(o: dict, li: str, c: str) -> bool:
    """E' in quella cartella, o in una sottocartella sua."""
    parti, qui = [liscio(p) for p in _PARTI.split(li) if p], _ultima(o["cartella"])
    return _ultima(c) in (parti[len(parti) - parti[::-1].index(qui):] if qui in parti[:-1] else parti[-1:])


def _forse_ha_ragione(o: dict) -> set[str]:
    """Quelli di cui l'app non era sicura, e che l'AI ha messo in un'altra delle cartelle dette dall'utente: «corso.pdf» in Attestati invece che in Carte. All'AI si chiede, ma all'utente non si dice che e' uno sbaglio (26/12/2026)."""
    from . import in_quale_cartella
    dette = {liscio(n) for n in in_quale_cartella._dette(o["chiesto"], "")}
    return {f"{li}/{(o.get('nuovo_nome') or {}).get(f, f)}" for f, li in o["dove"].items() if f not in (o.get("sicuri") or ()) and _ultima(li) in dette}


def da_rimettere(stato: dict) -> list[tuple[str, dict]]:
    """Quello che puo' fare l'app quando l'AI sta per chiudere: i file rimasti fuori, quelli che l'utente non voleva toccati, e quelli finiti nella cartella sbagliata. Questi solo se la cartella giusta l'ha nominata l'utente ed e' sicura,
    e se quella sbagliata e' accanto: quello che e' andato sulla chiavetta forse ci doveva andare (26/12/2026). «vecchio programma diritto.pdf» era in «Diritto privato», e l'app lo scriveva soltanto in fondo alla risposta."""
    from . import in_quale_cartella
    o = stato.get("in_ordine") or {}
    mancano, _altrove, toccati = fuori_posto(stato)
    if not o:
        return []
    if not o.get("con_regole"):   # le regole non si sono capite tutte: quelli rimasti fuori non li sposta l'app (27/12/2026)
        mancano = {}
    dette, adesso, per = {liscio(n) for n in in_quale_cartella._dette(o["chiesto"], "")}, o.get("nuovo_nome") or {}, {}
    for f, c in o["va_in"].items():
        li = o["dove"].get(f)
        if li and not _sta_in(o, li, c) and f in (o.get("sicuri") or ()) and _ultima(c) in dette and [liscio(p) for p in _PARTI.split(li) if p][-2:-1] in ([_ultima(o["cartella"])], [_ultima(_arrivo(o["chiesto"], o["cartella"], c).rpartition("/")[0])]):
            per.setdefault(c, []).append(f"{li}/{adesso.get(f, f)}")
    return [("pc_file_cambia", a) for a in [*(mossa(o["chiesto"], o["cartella"], c, ff, o.get("nomi")) for c, ff in mancano.items()), *({"azione": "sposta", "file": ff, "in": _arrivo(o["chiesto"], o["cartella"], c)} for c, ff in per.items()),
                                            *([{"azione": "sposta", "file": toccati, "in": o["cartella"]}] if toccati else [])]]


def fuori_posto(stato: dict) -> tuple[dict, dict, list[str]]:
    """({cartella: ancora da spostare}, {cartella: messi in un altro posto}, spostati anche se non voleva)."""
    o = stato.get("in_ordine") or {}
    dove, mancano, altrove = o.get("dove") or {}, {}, {}
    adesso = lambda f: (o.get("nuovo_nome") or {}).get(f, f)  # noqa: E731 - per andare a riprenderlo serve il nome che ha li'
    for f, c in (o.get("va_in") or {}).items():
        if c in o["file"] or c == f:   # «da spostare in …/calendario corsi.pdf»: quello e' un file, non una cartella (27/12/2026)
            continue
        if f in dove:
            if not _sta_in(o, dove[f], c):
                altrove.setdefault(c, []).append(f"{dove[f]}/{adesso(f)}")
        elif f in o["file"]:
            mancano.setdefault(c, []).append(f)
    return mancano, altrove, [f"{dove[f]}/{adesso(f)}" for f in o.get("fermi") or [] if f in dove]


_LO_DICE = re.compile(r"(?i)\b(?:rest(?:a|ano|ati|ate|ato)|rimast\w*|rimang\w*|ho lasciat\w*|lasciat\w*|non ho (?:toccat|spostat)\w*|left|remain\w*|übrig|geblieben|rest(?:e|ent|és|ées)|quedan?|qued[oó]|ficaram|ficou)\b")


def manca(stato: dict, risposta: str, chiesto="") -> str:
    """Sta per dire «fatto»: quelli rimasti fuori o finiti nella cartella sbagliata, con le chiamate per rimediare. "" = tutto a posto."""
    o = stato.get("in_ordine")
    if not o or not o["dove"]:
        return ""
    if not o["con_regole"]:   # le cartelle le ha decise l'AI: basta che quello che resta fuori lo dica
        restano = [f for f in o["file"] if f not in o["dove"]]
        if len(o["dove"]) < 3 or not restano or _LO_DICE.search(risposta) or any(liscio(f.rpartition(".")[0]) in liscio(risposta) for f in restano if len(f) > 6):
            return ""
        return (f"In «{o['cartella']}» restano fuori {len(restano)} file, e non ne hai parlato: {_virgolette(restano, 20)}. Se vanno in una delle cartelle che hai fatto spostali adesso; se no lasciali li', e nella risposta di' quali sono "
                "rimasti e perche'.")
    mancano, altrove, toccati = fuori_posto(stato)
    if not (mancano or altrove or toccati):
        from . import rimasta_vuota   # solo qui: si appoggia a questo
        return rimasta_vuota.manca(stato, risposta)
    chiamate = [_chiamata(o["chiesto"], o["cartella"], c, ff, o.get("nomi")) for c, ff in mancano.items()]
    chiamate += ["pc_file_cambia " + json.dumps({"azione": "sposta", "file": ff, "in": _arrivo(o["chiesto"], o["cartella"], c)}, ensure_ascii=False) for c, ff in altrove.items()]
    chiamate += ["pc_file_cambia " + json.dumps({"azione": "sposta", "file": toccati, "in": o["cartella"]}, ensure_ascii=False)] if toccati else []
    quanti, forse = sum(map(len, mancano.values())), _forse_ha_ragione(o)
    storti, dubbi = [f for ff in altrove.values() for f in ff if f not in forse], [f for ff in altrove.values() for f in ff if f in forse]
    return ("Non e' ancora in ordine. " + (f"Restano fuori {quanti} file: {_virgolette((f for ff in mancano.values() for f in ff), 12)}. " if quanti else "")
            + (f"Sono nella cartella sbagliata, da quello che ha detto l'utente: {_virgolette(storti, 12)}. " if storti else "") + (f"Questi li avrei messi altrove, ma non e' sicuro: {_virgolette(dubbi, 12)}. Se ci hai guardato dentro e vanno bene dove sono, lasciali li'. " if dubbi else "") + (f"Questi non li voleva toccati: {_virgolette(toccati, 8)}. " if toccati else "")
            + "Fai adesso queste chiamate, tutte insieme:\n" + "\n".join(chiamate) + "\nPoi racconta com'e' andata, con i numeri veri.")


def verita(stato: dict, risposta="") -> str:
    """Se dopo il richiamo e' ancora cosi', lo dice il codice."""
    o = stato.get("in_ordine") or {}
    mancano, altrove, toccati = fuori_posto(stato) if o.get("dove") and o.get("con_regole") else ({}, {}, [])
    altrove = {c: buoni for c, ff in altrove.items() if (buoni := [f for f in ff if f not in _forse_ha_ragione(o)])}
    pezzi = [f"restano da spostare in «{c}»: {_virgolette(ff, 8)}" for c, ff in mancano.items()] + [f"sarebbero da mettere in «{c}»: {_virgolette((f.rsplit('/', 1)[-1] for f in ff), 8)}" for c, ff in altrove.items()]
    pezzi += [f"ho spostato anche {_virgolette((f.rsplit('/', 1)[-1] for f in toccati), 8)}, che non volevi toccati"] if toccati else []
    if not pezzi and risposta:   # «2 file in Neonato», e in Neonato non c'e' niente
        from . import rimasta_vuota
        pezzi = [v] if (v := rimasta_vuota.verita(stato, risposta)) else []
    return "Attenzione: " + "; ".join(pezzi) + "." if pezzi else ""
