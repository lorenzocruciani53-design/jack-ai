"""In Jack Code un file chiesto per nome ci deve essere davvero (26/12/2026).

Dal banco di stanotte: «scrivi saluto.py che chiede il nome e stampa «Ciao NOME!». Lancialo rispondendo…», e la risposta era «ecco fatto», senza aver chiamato nessuno strumento. Il controllo la rimandava
indietro parlando di pc_apri e di WhatsApp: lei o scriveva il programma nel Blocco note, venticinque chiamate senza arrivare in fondo, o rispondeva «hai ragione, mea culpa», e quella restava la risposta.
Quattordici prove su 447, e il file non c'era mai.
- voluti():       i file di testo e i programmi nuovi che l'utente ha chiesto col loro nome. «Scrivi conta.py che legge parole.txt»: conta.py si', parole.txt no;
- da_cambiare():  quelli che ha chiesto di correggere o di cambiare;
- manca():        uno di quelli nessuno strumento l'ha scritto (o aperto): la nota dice quale, e la chiamata da fare;
- chiamata():     il testo intero l'AI l'aveva gia' messo in chat: il file lo scrive l'app. L'ha scritto e non l'ha lanciato: lo lancia l'app, con le risposte che ha detto l'utente («lancialo con 77»);
- solo_il_testo(): non ne vuole sapere di usare gli strumenti: le si chiede solo il testo del programma, che anche un'AI piccola sa scrivere, e il file lo fa l'app.
Nel dubbio si sta zitti: chi ha chiesto solo una spiegazione non deve trovarsi un file in piu'. Permessi e conferme sono quelli di sempre: queste chiamate passano dalla stessa strada di quelle dell'AI."""
from __future__ import annotations

import ast
import json
import re

from . import al_posto_suo, azioni_pc, chi_non_compare, dappertutto, estranei, mai_provato, nomi_nel_sito, pagine_sorelle, per_intero, prima_riga, prima_usciva, programma_intero, prova_riletta
from .quale_riga import liscio

_I = re.IGNORECASE
SPINTE = 2   # note per richiesta: alla terza risposta a vuoto vale la verita', non un'altra spinta
_EST = frozenset("py pyw js mjs cjs ts tsx jsx html htm css scss json csv tsv txt md sh bat cmd ps1 sql xml yml yaml toml ini cfg conf java kt c cpp cc h hpp cs go rb php rs lua swift dart vue svelte svg tex log "
                 "srt ino vbs".split())
_SONO_PROGRAMMI = frozenset(("py", "pyw", "js", "mjs", "ts", "html", "htm", "css", "sh", "bat", "cmd", "ps1", "sql", "java", "c", "cpp", "cs", "php", "rb", "go", "rs", "lua"))
_COL_PUNTO = frozenset((".env", ".gitignore", ".htaccess", ".editorconfig"))
# «Fammi un sito con Three.js»: sono librerie, non file da scrivere.
_LIBRERIE = frozenset("node next nuxt nest vue react preact three d3 p5 express chart discord ember backbone angular alpine solid socket.io pixi phaser matter babylon tone moment day electron jquery plotly leaflet anime "
                      "fabric konva brain ml5 tensorflow gatsby knockout meteor polymer svelte handlebars mustache underscore lodash require highlight video howler quill swiper reveal impress prototype processing "
                      "sails koa hapi deno bun ext dojo mithril riot marko aurelia stimulus htmx hammer typed particles vanta gsap lottie cannon ammo zdog paper two raphael snap sigma cytoscape vis mapbox cesium "
                      "pdf crypto math big decimal numeral accounting validator parsley cleave inputmask".split())
_PEZZO = re.compile(r"[\w./\\@:+~%-]{3,200}+")
_TRA_VIRGOLETTE = re.compile(r"«([^«»\n]{1,400})»|“([^“”\n]{1,400})”|\"([^\"\n]{1,400})\"")
_CODICE_INCOLLATO = re.compile(r"```.*?(?:```|\Z)", re.S)
_DI_UN_SITO = re.compile(r"(?:www\.)?[\w-]{1,60}\.(?:it|com|org|net|eu|io|dev|app|test|gov|edu|info|de|fr|es|pt|uk|ch|localhost)(?::\d{1,5})?", _I)
_FINE_FRASE = re.compile(r"[.!?;](?=\s|$)|\n")


def _nome(pezzo: str) -> str:
    """Il file scritto in una parola del messaggio, "" se non lo e': «www.sito.it/pagina.html», «Node.js», «C:\\\\altro\\\\posto.txt» no."""
    n = pezzo.rstrip(".,:;-+~%").lstrip("-+~%")
    n = n.removeprefix("./").removeprefix(".\\")
    if not n or "@" in n or ":" in n or n.startswith(("/", "\\", "..")):   # un indirizzo, una mail, un posto fuori dalla cartella
        return ""
    parti = re.split(r"[/\\]+", n)
    if len(parti) > 1 and _DI_UN_SITO.fullmatch(parti[0]):
        return ""
    ultimo = parti[-1]
    if ultimo.lower() in _COL_PUNTO:
        return n
    base, punto, est = ultimo.rpartition(".")
    if not punto or est.lower() not in _EST or not re.search(r"[^\W_]", base) or len(est) == 1 and not re.search(r"[^\W\d_]{2}", base):
        return ""
    return n


def _i_file(testo: str) -> tuple[str, list[tuple[int, int, str]]]:
    """Il messaggio con al posto dei file un segno lungo uguale, e senza quello che sta fra virgolette (e' roba da scrivere dentro, non una richiesta); e i file, col loro posto."""
    t = _CODICE_INCOLLATO.sub(lambda m: " " * len(m[0]), testo[:20_000])
    trovati = []

    def _virgolette(m):
        dentro = next(g for g in m.groups() if g is not None)
        parole = dentro.split()
        if parole and len(parole) <= 6 and _nome(parole[-1]) and not any(_nome(p) for p in parole[:-1]) and not re.search(r"[,;:!?]", dentro):
            if n := _nome(" ".join(parole).replace(" ", "\u00a0")):
                trovati.append((m.start(), m.end(), n.replace("\u00a0", " ")))
        return " " * len(m[0])

    t = _TRA_VIRGOLETTE.sub(_virgolette, t)
    for m in _PEZZO.finditer(t):
        if n := _nome(m[0]):
            trovati.append((m.start(), m.start() + len(m[0].rstrip(".,:;-+~%")), n))
    trovati.sort()
    righe = list(t)
    for da, a, _n in trovati:
        righe[da:a] = "§" * (a - da)
    return "".join(righe), trovati


# Chi fa nascere un file. Prima quelli che lo hanno per oggetto («scrivi conta.py»), poi quelli che ci mettono dentro qualcosa («salva l'elenco in elenco.txt»).
_CREA = re.compile(r"\b(?:scriv(?:i|imi|ici|ere|ermi)|cre(?:a|i|ami|aci|are|armi)|fa(?:i|mmi|cci|re|rmi)|prepar(?:a|i|ami|are|armi)|gener(?:a|i|ami|are|armi)|realizz(?:a|i|ami|are|armi)|svilupp(?:a|i|ami|are)|implement(?:a|i|are)|"
                   r"programm(?:ami|are)|costruisc(?:i|imi)|costruire|produc(?:i|imi)|produrre|write|create|make|build|generate|prepare|produce|develop|draft|"
                   r"schreib(?:e|en)?|erstell(?:e|en)?|mach(?:e|en)?|erzeug(?:e|en)?|écri(?:s|re|vez)|cré(?:e|er|ez)|fai(?:s|tes)|génér(?:er|ez)|génère|prépare[rz]?|"
                   r"escrib(?:e|ir|eme|a)|crear|créame|haz(?:me)?|hacer|generar|preparar|escrev(?:e|er|a)|cri(?:a|e|ar)|faz|fazer|faça|gerar?|gere)\b", _I)
_UNO_NUOVO = re.compile(r"\b(?:aggiung(?:i|imi|ere)|add|voglio|vorrei|mi serv(?:e|irebbe)|ci serv(?:e|irebbe)|ho bisogno di|i need|i want|i(?:'|’)d like|ich brauche|ich möchte|j['’]ai besoin (?:de|d['’])|je veux|je voudrais|"
                        r"necesito|quiero|preciso de|quero)\b", _I)
_METTI = re.compile(r"\b(?:salv(?:a|i|ami|are|al[oaie]|amel[oaie]|arl[oaie])|mett(?:i|imi|il[oaie]|imel[oaie]|ere|erl[oaie])|inserisc(?:i|il[oaie])|inserire|esport(?:a|i|al[oaie]|are)|convert(?:i|il[oaie]|ire)|"
                    r"trasform(?:a|i|al[oaie]|are)|riport(?:a|al[oaie]|are)|scriv(?:il[oaie]|imel[oaie]|erl[oaie])|traduc(?:i|il[oaie])|tradurre|estra(?:i|il[oaie]|rre)|unisc(?:i|il[oaie])|unire|raccogli(?:l[oaie])?|copi(?:a|al[oaie]|are)|"
                    r"annot(?:a|al[oaie]|are)|segn(?:a|al[oaie]|are)|save|put|store|export|convert|turn|copy|extract|merge|translate|"
                    r"speicher(?:e|n)?|leg(?:e|en)|exportier(?:e|en)?|konvertier(?:e|en)?|enregistre[rz]?|sauvegarde[rz]?|mets|mettre|exporte[rz]?|convertis|"
                    r"guardar(?:l[oa])?|guárda(?:l[oa]|me)|pon(?:l[oa])?|mete|exportar|convierte|salvar|salve|guarde|põe|coloca(?:r)?|coloque|converte(?:r)?)\b", _I)
_SI_CHIAMA = re.compile(r"\b(?:chiamal[oaie]|chiama il file|(?:deve|dovrà|dovrebbe) chiamarsi|si (?:deve )?chiam(?:a|i|erà|are)|nome(?: del file)?(?: è| e')?|name it|call it|(?:file|its) name(?: is)?|nenn(?:e)? (?:es|sie|ihn)|dateiname|"
                        r"appelle-l[ea]|ll[aá]mal[oa]|chame-[oa]|in un (?:solo |unico |nuovo )?file(?: solo| unico| nuovo)?|in (?:one|a|a single) file)\s{0,3}:?\s{0,3}(?:«|“|\"|`)?\s{0,2}$", _I)
# «Crea», «salva», «genera» sono anche quello che fa il programma: «un programma che legge dati.csv e salva il risultato in out.txt».
_ANCHE_IL_PROGRAMMA = re.compile(r"(?:cre[ai]|salv[ai]|prepar[ai]|gener[ai]|esport[ai]|realizz[ai]|svilupp[ai]|implement[ai]|trasform[ai]|riporta|copia|annota|segna|produce|escribe|exporta|convierte|converte|mete|cria|gera|coloca|escreve|"
                                 r"enregistre|sauvegarde|exporte|génère|prépare|crée)", _I)
_IN_INGLESE = re.compile(r"(?:write|create|make|build|generate|prepare|produce|develop|draft|save|put|store|export|convert|turn|copy|extract|merge|translate)", _I)   # lui: «that writes…», o «a script to read a.csv and write b.csv»
_UN_PROGRAMMA_PER = re.compile(r"(?:§|\b(?:program(?:me)?|script|function|code|bot|app|application|tool|game|class|macro))(?:\s{1,3}[\w'’+#]{1,20}){0,4}\s{1,3}to\s{1,3}\w", _I)
_UN_PROGRAMMA_CHE = re.compile(r"(?:§|\b(?:programm\w{0,4}|script\w{0,4}|funzion[ei]|codice|bot|app\w{0,11}|gioc\w{1,5}|class[ei]|modulo|sito|pagina|macro|comando|procedura|tool|function|code|game|page|website|site|test|"
                               r"skript|spiel|klasse|seite|programa|juego|función|página|jogo|função|jeu|fonction|classe))(?:\s{1,3}[\w'’+#]{1,20}){0,5}\s{1,3}(?:che|cui|which|that|der|die|das|qui|que)\b", _I)
# In una richiesta quei verbi stanno in cima, o dopo una virgola o un «poi». «Il programma crea note.txt ma è vuoto» racconta.
_COMINCIA = re.compile(r"(?:^|[,:;()«»“”\"–—-]|\b(?:e|ed|poi|quindi|allora|ora|adesso|dopo|infine|jack|favore|piacere|mi|ci|me|tu|anche|subito|ok|okay|s[iì]|ciao|dai|puoi|and|then|please|also|y|et|puis|und|dann|luego|depois|favor|plaît|bitte|now))\s{0,3}$", _I)
_SCRIVE_LUI = re.compile(r"\b(?:che|cui|which|that|qui|que)\b.*?\b(?:scriv|salv|mett|cre[aei]|gener|esport|copi|aggiung|inseris|registr|memorizz|produc|trasform|convert|unis|divid|stamp|annot|legg|cont|cerc|writ|sav|put|export|append|stor|creat|read|count|escrib|guard|écri|enregistr)\w*", _I | re.S)
_DEVE_LUI = re.compile(r"(?:§|\b(?:programm\w{0,4}|script\w{0,4}|funzion[ei]|codice|bot|app\w{0,11}|gioc\w{1,5}|sito|pagina|function|code|game|page|it))(?:\s{1,3}[\w'’]{1,20}){0,3}\s{1,3}(?:dev(?:e|ono)|dovrebbe\w{0,3}|dovr(?:à|anno)|pu[oò]|sa|"
                       r"must|should|has to|needs to|can|will|soll|muss|doit|debe)\b", _I)   # «Il programma deve leggere input.txt e scrivere output.txt»
_NON_LO_VUOLE = re.compile(r"\b(?:non|senza|mai|invece di|prima di|dopo|don['’]?t|do not|never|without|instead of|before|nicht|kein\w{0,2}|ohne|ne|sans|avant de|sin|antes de|não|nao|sem)\s{1,3}(?:[\w'’]{1,12}\s{1,3}){0,2}$", _I)
_PER_FARLO = re.compile(r"\b(?:per|um|pour|para)\s{1,3}$|(?<!want )(?<!like )(?<!need )(?<!have )(?<!you )(?<!going )\bto\s{1,3}$", _I)   # «uno script per creare out.txt»
_CHIEDE_COME = re.compile(r"\b(?:come|how|wie|comment|c[oó]mo|cosa|what|was|quoi|qu[eé]|perch[eé]|why|warum|pourquoi|dove|where|quando|when|se|if|wenn|si|quale|which)\b[^,;:.!?\n§]{0,40}$", _I)
_IN = (r"(?:in|nel|nello|nella|(?<!con )dentro|(?<!con )dentro (?:a|al|allo|alla)|su|sul|sullo|come|col nome|con (?:il )?nome|chiamandol[oaie]|into|inside|to|as|under|nach|als|unter|dans|sous|comme|en|como|em|no|na)")
_ARTICOLI = r"(?:(?:un|uno|una|il|lo|la|a|an|the|ein|einen?|eine|der|die|das|une?|le|el|um|uma|o)\s{1,3})?"
_FINO_A_LUI = re.compile(rf"\b{_IN}\s{{1,3}}{_ARTICOLI}(?:(?:nuov[oa]|new|neue[rsn]?|nouveau|nuevo|novo)\s{{1,3}})?(?:(?:file|files|documento|pagina|script|document|datei|fichier|archivo|arquivo|foglio)\s{{1,3}})?(?:di testo\s{{1,3}})?"
                         r"(?:(?:chiamat[oa]|di nome|named|called|namens|nommé|llamado|chamado)\s{1,3})?[(`]?$", _I)
_UN_PROGETTO_CON = re.compile(rf"\b(?:cartell\w{{1,3}}|progett\w{{1,2}}|sit[oi]|struttura|folder|project|site|website|app|ordner|projekt|dossier|projet|carpeta|proyecto|pasta|projeto)\b[^,;§]{{0,40}}\b(?:con|with|che contien\w{{1,3}}|containing|mit|avec|com)"
                              rf"(?: dentro)?\s{{1,3}}{_ARTICOLI}(?:(?:i |the )?(?:due |tre |two |three )?files?:?\s{{1,3}})?$", _I)
_FRA_PARENTESI = re.compile(r"\b(?:file|script|programma|pagina|page|program|datei|fichier|archivo|arquivo)\b[^()§]{0,120}\(\s{0,2}$", _I)
_INSIEME = re.compile(r"\b(?:per (?:me|noi|favore|piacere)|for (?:me|us)|di (?:nome|testo)|con (?:il )?nome|col nome|dal nome|che si chiam(?:a|ano|i)|(?:nella|in questa|nella mia) cartella|nel progetto|in the (?:folder|project)|"
                      r"in (?:python|javascript|java|html|php|c\+\+|c#|bash|go|rust|ruby|typescript|sql))\b", _I)
_RIEMPITIVI = frozenset("""mi ci ti un uno una il lo la i gli le l altro altra nuovo nuova nuovi nuove semplice piccolo piccola breve veloce bel bello bella file files script scriptino programma programmino programmi modulo pagina
    paginetta classe gioco giochino test documento foglio codice sorgente testo python javascript js html css java csv json php bash sql markdown chiamato chiamata chiamati chiamate anche pure subito adesso ora poi tutto due tre quattro
    cinque 2 3 4 5 seguenti questi solo e
    me us a an the new simple small short little tiny quick program programme module page class game text called named please also now just two three four five following these and
    bitte mir ein eine einen einer den die das neue neues neuen datei dateien skript programm spiel seite namens und auch
    moi nous une le les des nouveau nouvelle petit petite simple fichier fichiers programme jeu page nommé nommée appelé et aussi
    un una el los las nuevo nueva pequeño sencillo archivo archivos programa juego página llamado llamada y también
    um uma o os novo nova pequeno arquivo ficheiro programa jogo chamado chamada também""".split())
_ELENCO = frozenset("e ed and und et y poi anche also auch aussi también também un uno una il lo la i the a an ein eine einen une le les el los o um uma file files pagina foglio script".split())
_VOCE_NUOVA = re.compile(r"(?:,|;|\b(?:e|ed|and|und|et|y|poi|then)\b)\s{1,3}(?:(?:poi|anche|also|un|uno|una|il|lo|la|the|a|an)\s{1,3}){0,2}(?:(?:file|pagina|foglio|script|page)\s{1,3})?$", _I)
_C_E_GIA = re.compile(r"\s{0,3}(?:è|e'|c['’]è|esiste|sta|ce l['’]ho|is|exists|already|ist|existe|está|est)\b", _I)
_ALTROVE = re.compile(r"\b(?:desktop|scrivania|documenti|documents|downloads?|scaricati|immagini|pictures|chiavett\w{1,2}|usb|onedrive|dropbox|google drive|escritorio|schreibtisch|bureau|dokumente|documentos)\b", _I)
_NEL_PROGRAMMA = re.compile(r"\b(?:blocco ?note|notepad(?:\+\+)?|textedit|gedit|kwrite|kate|wordpad|bloc de notas|bloc-notes|bloco de notas|(?:in|con|nel|apri|open|with|su) (?:word|excel|libreoffice|writer|onenote|notion))\b", _I)
_SOLO_DA_LEGGERE = re.compile(r"\b(?:senza (?:creare|salvare|scrivere) (?:nessun |alcun |il |i |un )?(?:file|niente|nulla)|non (?:creare|salvare|scrivere) (?:nessun |alcun |il |i |un )?(?:file|niente|nulla)|solo (?:in|nella) chat|"
                              r"(?:scriv|mostra|da|fa)\w{0,6}(?:mel[oa]|l[oa])? (?:qui|in chat|nella chat)|solo il codice|solo a parole|without (?:creating|saving|writing)|don['’]?t (?:create|save|write) (?:any|the|a) files?|just show|only show|in the chat)\b", _I)


def voluti(chiesto) -> list[str]:
    """I file nuovi che ha chiesto col loro nome, nell'ordine in cui li ha detti."""
    if not isinstance(chiesto, str) or "." not in chiesto or _SOLO_DA_LEGGERE.search(chiesto[:6000]) or _NEL_PROGRAMMA.search(chiesto[:6000]):
        return []
    t, trovati = _i_file(chiesto[:6000])
    fuori, ultimo_voluto = [], -1
    for i, (da, a, nome) in enumerate(trovati[:40]):
        inizio = max((m.end() for m in _FINE_FRASE.finditer(t, 0, da)), default=0)
        prima = t[max(inizio, da - 600):da]
        if _ALTROVE.search(prima[-60:]) or _ALTROVE.search(re.split(r"[,;:.\n§]|\b(?:che|which|that)\b", t[a:a + 60])[0]):   # «sul desktop»: li' ci pensano gli altri controlli
            continue
        if not _lo_vuole(prima, nome, ultimo_voluto == i - 1 and i > 0 and trovati[i - 1][0] >= inizio, t[a:a + 30]):
            continue
        ultimo_voluto = i
        if nome.lower() not in [f.lower() for f in fuori]:
            fuori.append(nome)
    return fuori[:12]


def _lo_vuole(prima: str, nome: str, dopo_uno_voluto: bool, dopo: str) -> bool:
    """Le parole prima di quel file, nella sua frase, chiedono di farlo?"""
    if dopo_uno_voluto and not _C_E_GIA.match(dopo):
        tra = prima[prima.rfind("§") + 1:]
        if set(re.findall(r"[\w'’]+", tra.lower())) <= _ELENCO or _VOCE_NUOVA.search(tra) and not re.search(r"\b(?:di|del|dei|delle|da|dal|legg\w+|of|from|read\w*)\s{1,3}$", tra, _I):
            return True
    if _SI_CHIAMA.search(prima):
        return True
    verbi = sorted([(m.end(), m.start(), m[0], che) for che, r in (("crea", _CREA), ("nuovo", _UNO_NUOVO), ("metti", _METTI)) for m in r.finditer(prima)], reverse=True)
    if not verbi:
        return False
    fine, inizio, verbo, che = verbi[0]
    davanti, mezzo = prima[:inizio], prima[fine:]
    if _NON_LO_VUOLE.search(davanti) or _PER_FARLO.search(davanti) or _CHIEDE_COME.search(davanti) or _DEVE_LUI.search(davanti):
        return False
    if _ANCHE_IL_PROGRAMMA.fullmatch(verbo) and (_UN_PROGRAMMA_CHE.search(davanti) or not _COMINCIA.search(davanti)) or _IN_INGLESE.fullmatch(verbo) and _UN_PROGRAMMA_PER.search(davanti) and not re.match(r"\s{1,3}(?:it|them|this)\b", mezzo, _I):   # lo salva il programma, quando gira
        return False
    if nome.lower().endswith(".js") and nome[:-3].lower() in _LIBRERIE and not re.search(r"\b(?:file|script)\s{1,3}$", mezzo, _I):
        return False
    parole = re.findall(r"[\w'’+#§]+", _INSIEME.sub(" ", mezzo).lower())
    if che != "metti" and len(parole) <= 12 and all(p.strip("'’") in _RIEMPITIVI for p in parole):
        return che == "crea" or bool({"un", "uno", "una", "a", "an", "ein", "eine", "einen", "une", "um", "uma", "nuovo", "new"} & set(parole))
    if len(mezzo) > 260:
        return False
    if che != "nuovo" and _FINO_A_LUI.search(mezzo) and not _SCRIVE_LUI.search(mezzo) and (nome.rsplit(".", 1)[-1].lower() in _SONO_PROGRAMMI or not _UN_PROGRAMMA_CHE.search(mezzo)):   # «una funzione che calcola l'iva in iva.js»
        return True
    if che == "crea" and _FRA_PARENTESI.search(mezzo):   # «un file con i mesi (mesi.txt)»
        return True
    return che == "crea" and bool(_UN_PROGETTO_CON.search(mezzo))


_CAMBIA = re.compile(r"\b(?:modific(?:a|ami|al[oaie]|are)|correg(?:gi|gimi|gere)|aggiust(?:a|ami|al[oaie]|are)|sistem(?:a|ami|al[oaie]|are)|aggiorn(?:a|ami|al[oaie]|are)|cambi(?:a|ami|al[oaie]|are)|riscriv(?:i|imi|il[oaie]|ere)|"
                     r"miglior(?:a|ami|al[oaie]|are)|aggiung(?:i|imi|ici|ere)|togli(?:mi|ere)?|rimuov(?:i|ere)|sostituisc(?:i|imi)|ripulisc(?:i|imi)|comment(?:a|ami)|traduc(?:i|imi)|ordin(?:a|ami)|inserisc(?:i|imi)|"
                     r"fix|edit|modify|change|update|improve|refactor|rewrite|add|remove|replace|"
                     r"ändere|korrigiere|verbessere|füge|entferne|ersetze|modifie|corrige|améliore|ajoute|enlève|remplace|corrige|cambia|arregla|añade|quita|reemplaza|corrija|altere|adicione|remova|substitua)\b", _I)
_DENTRO_A_LUI = re.compile(rf"\b(?:{_IN[3:-1]}|a|al|allo|alla|da|dal|dallo|dalla|del|di|from|of|von|aus|de|du|do|da)\s{{1,3}}{_ARTICOLI}(?:(?:file|script|programma|pagina|program|page)\s{{1,3}})?[(`]?$", _I)
_IN_LUI = re.compile(rf"\s{{0,3}},?\s{{1,3}}{_CAMBIA.pattern}", _I)


def da_cambiare(chiesto) -> list[str]:
    """I file che c'e' gia' e che ha chiesto di cambiare: «correggi conta.py», «aggiungi una funzione a conta.py», «in stile.css cambia il colore»."""
    if not isinstance(chiesto, str) or "." not in chiesto or _SOLO_DA_LEGGERE.search(chiesto[:6000]) or _NEL_PROGRAMMA.search(chiesto[:6000]):
        return []
    t, trovati = _i_file(chiesto[:6000])
    fuori = []
    for da, a, nome in trovati[:40]:
        inizio = max((m.end() for m in _FINE_FRASE.finditer(t, 0, da)), default=0)
        prima = t[max(inizio, da - 600):da]
        if _ALTROVE.search(prima[-60:]) or _ALTROVE.search(t[a:a + 40]) or nome[-3:].lower() == ".js" and nome[:-3].lower() in _LIBRERIE:
            continue
        verbo = next(iter([*_CAMBIA.finditer(prima)][-1:]), None)
        if verbo and not (_NON_LO_VUOLE.search(prima[:verbo.start()]) or _CHIEDE_COME.search(prima[:verbo.start()]) or _UN_PROGRAMMA_CHE.search(prima[:verbo.start()])):
            mezzo = prima[verbo.end():]
            parole = re.findall(r"[\w'’+#§]+", _INSIEME.sub(" ", mezzo).lower())
            if len(parole) <= 6 and all(p.strip("'’") in _RIEMPITIVI for p in parole) or len(mezzo) <= 200 and "§" not in mezzo and _DENTRO_A_LUI.search(mezzo):
                fuori.append(nome)
                continue
        if re.search(rf"(?:^|[,:]\s{{0,3}}|\b(?:poi|e|and|then)\s{{1,3}}){_DENTRO_A_LUI.pattern}", prima, _I) and _IN_LUI.match(t[a:a + 80]):
            fuori.append(nome)
    return list(dict.fromkeys(fuori))[:12]


# ---- che cosa e' successo davvero

_HANNO_SCRITTO = frozenset(("scrivi_file", "modifica_file", "scrivi_file_progetto", "modifica_file_progetto", "esegui_comando", "pc_file_cambia", "crea_file"))


def _detto(stato: dict) -> str:
    """Quello che ha chiesto adesso. In un «sì, vai» conta la richiesta di prima, ma solo se rispondendo a quella non e' stato scritto niente: se no quel file c'e' gia'."""
    ora = estranei._richiesta(stato)
    if stato.get("richiesta_intera") or not estranei._continua(stato, ora) or voluti(ora) or da_cambiare(ora) or (_BASTA_COSI.search(ora) or _GRAZIE.search(ora)) and not _ha_detto_si(stato) or _HANNO_SCRITTO & set(stato.get("usate_prima") or ()):
        return ora
    return estranei.chiesto_da_lui(stato)

_ANDATA_MALE = re.compile(r"\s*+(?:Errore|NON |Non l'ho |FERMATO|PAUSA|L'utente NON|Strumento sconosciuto|Questa sessione non ha)")
_NON_TROVATO = re.compile(r"non esiste|non c['’]e|non trovat|not found|no such file|can['’]t open|cannot find|impossibile trovare", _I)
_COMANDO_RIUSCITO = re.compile(r"\bCodice di uscita 0\b", _I)


def _corto(nome: str) -> str:
    return re.split(r"[/\\]+", str(nome or "").strip())[-1].lower()


def _passi(stato: dict) -> list[tuple[str, dict, str]]:
    """Le chiamate fatte in questa richiesta, con gli argomenti interi e che cosa hanno risposto."""
    esiti = {m.get("tool_call_id"): str(per_intero.di(m.get("content")) or "") for m in stato.get("messages") or [] if m.get("role") == "tool"}
    fuori = []
    for m in stato.get("messages") or []:
        for c in m.get("tool_calls") or []:
            if c.get("id") not in esiti:
                continue
            f = c.get("function") or {}
            try:
                a = f.get("arguments")
                a = a if isinstance(a, dict) else json.loads(a or "{}")
            except (ValueError, TypeError, RecursionError):
                a = {}
            fuori.append((str(f.get("name") or ""), a if isinstance(a, dict) else {}, esiti[c["id"]]))
    return fuori


def _c_e(nome: str, passi: list) -> bool:
    """Qualcuno l'ha scritto, o si e' visto che c'e' gia'."""
    chi, girati = _corto(nome), False
    for strumento, a, esito in reversed(passi):
        if _ANDATA_MALE.match(esito):
            continue
        detti = json.dumps(a, ensure_ascii=False, default=str).lower()
        if strumento in ("esegui_comando", "pc_comando"):
            girati = girati or bool(_COMANDO_RIUSCITO.search(esito))
            if chi in detti and _COMANDO_RIUSCITO.search(esito) and not _NON_TROVATO.search(esito[:3000]):
                return True
        elif strumento in ("scrivi_file", "modifica_file", "scrivi_file_progetto", "modifica_file_progetto", "ripristina_file"):
            if _corto(a.get("percorso")) == chi or chi in esito[:300].lower() or girati and chi in detti:   # il programma che lo scrive e' stato lanciato
                return True
        elif chi in esito.lower() and not _NON_TROVATO.search(esito[:3000]) or chi in detti and strumento.startswith(("pc_", "crea_", "elimina_")):
            return True   # visto nell'elenco della cartella, letto, o fatto per un'altra strada
    return False


def _provato(nome: str, passi: list) -> bool:
    """Ha provato a scriverlo, e lo strumento ha detto di no: il perche' ce l'ha gia' davanti."""
    return any(s.startswith(("scrivi_file", "modifica_file")) and _corto(a.get("percorso")) == _corto(nome) and _ANDATA_MALE.match(e) for s, a, e in passi)


def _strumento(stato: dict) -> str:
    """Con che cosa si scrive un file qui: "" = questa non e' una sessione di Jack Code, o quel computer e' spento."""
    attivi, luogo = stato.get("nomi_attivi") or (), stato.get("luogo_pc")
    if luogo and "scrivi_file" in attivi:
        return "scrivi_file" if any(p.get("acceso") and p.get("id") == luogo.get("pc") for p in stato.get("pc_utente") or []) else ""
    return "scrivi_file_progetto" if stato.get("progetto_codice") and "scrivi_file_progetto" in attivi else ""


# Non lo scrive perche' non e' giusto scriverlo: non si insiste.
_NON_VUOLE = re.compile(r"\b(?:non (?:posso|voglio|intendo) (?:aiutar|scriver\w{0,3} (?:un |una )?(?:virus|malware|ransomware|keylogger))|illegal|illecit|dannos|malware|virus|ransomware|truff|phishing|rubare|senza (?:il )?(?:permesso|consenso)|"
                        r"non è etic|i can['’]?t help|i cannot help|harmful|malicious)\w{0,4}", _I)


def _si_puo(stato: dict, risposta) -> bool:
    return (isinstance(risposta, str) and not (stato.get("detto_no") or stato.get("schermo_fermato")) and stato.get("modo") != "piano" and not azioni_pc.domanda_vera(risposta) and not _NON_VUOLE.search(risposta[:4000]))


def _mancano(stato: dict, passi: list) -> list[str]:
    return [n for n in voluti(_detto(stato)) if not _c_e(n, passi) and not _provato(n, passi)]


# «Ho aggiunto la funzione di rientro in `noleggio.py`», e aveva solo letto due file: niente era cambiato (1/1/2027, AI vera)
_COSE_FATTE = "aggiunt|modificat|corrett|cambiat|aggiornat|creat|implementat|inserit|sistemat|risolt|riscritt|scritt|rimoss|tolt|eliminat|cancellat|sostituit|adattat|integrat|completat|mess|spostat|rinominat|unit|divis|separat|convertit|introdott|migliorat|riparat|aggiustat|applicat|salvat|collegat|semplificat|estes|abilitat|attivat|ingrandit|centrat|colorat|res"
_POI = r"(?:(?:ora|adesso|anche|quindi|poi|subito|appena|inoltre|infine|pure)\s{1,3}){0,2}"
_HO_CAMBIATO = re.compile(rf"(?<!non )(?<!non l['’])(?<!non l[eiao] )(?<!non gli )(?<!non [tvmcn][iei] )(?<!se )(?<!se l['’])\b(?:ho|abbiamo)\s{{1,3}}{_POI}(?:provveduto\s{{1,3}}a\w{{0,2}}\s{{1,3}}\w{{4,20}}|finito\s{{1,3}}di\b|fatto(?=\s{{0,2}}[:.!]|\s{{1,3}}(?:tutt|quell|le modific|la modific|il cambi))|(?:{_COSE_FATTE})[oaie]\b)[^.!?\n]{{0,90}}|"
                          # «Aggiunta la funzione», «Fatto!», «Modifica completata», in cima a una frase
                          rf"(?:^|[.!?:\n]\s{{0,3}})\W{{0,6}}(?:(?:{_COSE_FATTE})[oaie]\s{{1,3}}(?:il|lo|la|i|gli|le|l['’]|un|uno|una|anche|in|nel\w{{0,3}}|tutt\w)\b|(?:ecco |tutto |è )?fatto\b|tutto\s{{1,3}}(?:pronto|a posto|sistemato)\b|(?:la\s{{1,3}})?modific(?:a|he)\s{{1,3}}(?:completat|eseguit|fatt|applicat|salvat|riuscit)[ae]\b|(?:errore|bug|problema|file|codice|programma)\s{{1,3}}(?:corrett|sistemat|risolt|aggiornat|modificat)o\b(?=\s{{0,3}}(?:[.!]|$|in\s)))[^.!?\n]{{0,90}}|"
                          # «e' stata aggiunta», «e' ora presente nel file»; «e' gia' stata aggiunta» dice che c'era
                          rf"(?<!non )(?:è|sono|e['’])\s{{1,3}}(?:(?:ora|adesso)\s{{1,3}}(?!gi[aà]\b)\w{{3,20}}|(?:(?:ora|adesso)\s{{1,3}})?stat[oaie]\s{{1,3}}(?:{_COSE_FATTE})[oaie])\b[^.!?\n]{{0,90}}|"
                          # «ora noleggio.py ha anche il rientro», «il programma adesso gestisce»
                          r"\b(?:ora|adesso)\s{1,3}(?:(?:il|lo|la|l['’])\s{0,3})?(?:[\w-]{1,40}\.[a-z]{1,5}|programma|script|pagina|sito|gioco|codice|file|app|funzione|bottone|pulsante)\b[^.!?\n]{0,90}|\b(?:[\w-]{1,40}\.[a-z]{1,5}|programma|script|pagina|sito|gioco|codice|file|app)\s{1,3}(?:ora|adesso)\s{1,3}\w[^.!?\n]{0,90}|"
                          r"\b(?:i['’]ve|i have|i)\s{1,3}(?:just\s{1,3}|also\s{1,3})?(?:added|modified|fixed|changed|updated|created|implemented|rewritten|written|removed|replaced)\b[^.!?\n]{0,90}", _I)
_SOLO_GUARDANO = frozenset("leggi_file cerca_nel_codice cerca_file elenca_cartella leggi_file_progetto elenca_file_progetto cerca_nel_progetto altri_strumenti calcola ricerca_web leggi_pagina git_stato".split())
_DI_PRIMA = re.compile(r"\b(?:hai (?:gi[aà] )?(?:fatto|aggiunt|cambiat|modificat|scritt|corrett|creat|sistemat)\w*|(?:cosa|che) (?:hai|avevi)|riassum\w*|riepilog\w*|did you|have you|what did)\b", _I)
# Le richieste che si fanno scrivendo nei file. «-i»: solo un ordine («aggiungi»); «-a» puo' essere quello che fa il programma («crea un file ma e' vuoto»), e conta solo in cima
_CI, _RE = r"(?:mi|ci|lo|la|li|le|ne|gli|glielo|celo|cela|melo|mela)?", r"r(?:e|mi|ci|lo|la|li|le|ne)"
_ORDINE = re.compile(rf"\b(?:(?:aggiung|mett|togl|corregg|sostituisc|inserisc|riscriv|rimuov|rend|risolv|ripulisc|unisc|divid|ingrandisc|sped)i{_CI}|(?:aggiunge|mette|toglie|corregge|sostitui|inseri|riscrive|rimuove|rende|risolve|ripuli|uni|divide|ingrandi|modifica|cambia|sistema|aggiusta|"
                     rf"aggiorna|migliora|crea|implementa|elimina|cancella|sposta|ripara|separa|completa|rinomina|centra|colora|collega|attiva){_RE}|fa(?:i|['’])?\s{{1,3}}(?:in modo|s[iì])\s{{1,3}}che|(?:vorrei|voglio)\s{{1,3}}che|deve\s{{1,3}}(?:anche\s{{1,3}})?(?:essere|avere|diventare|poter|far)\w*|"
                     r"fix|add|modify|remove|replace|implement|refactor|rewrite)\b", _I)
_ORDINE_IN_CIMA = re.compile(rf"\b(?:modific|cambi|sistem|aggiust|aggiorn|miglior|cre|implement|elimin|cancell|spost|ripar|separ|complet|rinomin|centr|color|colleg|attiv)a{_CI}\b", _I)
# «Il totale mi viene negativo. Me lo sistemi?»: una domanda solo per gentilezza
_ME_LO_FAI = re.compile(r"\b(?:(?:me|ce|te) l[oaie]|mi|ci)\s{1,3}(?:(?:sistem|aggiust|corregg|modifich|ripar|aggiung|togl|complet|miglior|risolv)i|cambi|aggiorni(?!\s{1,3}su(?:l|llo|lla|i|gli|lle)?\b))\b(?!\s{1,3}(?:(?:un|una|il|lo|quel|qualche|questo|questa|anche)\s{1,3}){0,2}(?:dubbi\w?|curiosit\w{1,2}|pensiero|sfizio)\b|\s{1,3}un peso\b|\s{1,3}su\s{1,3}(?:come|cosa|che|quant\w|dove|a che)\b)(?:[^.!?\n]|\.(?=\w)){0,160}\?|\b(?:me|ce) l[oaie]\s{1,3}(?:rif|f)ai(?: tu)?\s{0,2}\?|"
                        r"\b(?:me|ce) l[oaie] (?:puoi|potresti|riesci a) (?:sistem|aggiust|corregg|modific|cambi|ripar|aggiung|togl|complet|miglior|risolv|aggiorn)\w{2,4}\b", _I)
_SOLO_MOSTRARE = re.compile(r"\b(?:come (?:sarebbe|verrebbe|diventerebbe|si (?:fa|potrebbe)|faccio|potrei|dovrei)|senza (?:toccar|modificar|cambiar|scriver|salvar)\w*|non (?:toccare|modificare|cambiare|salvare)\s{1,3}(?:il |i |nessun |niente|nulla)\w*|lo (?:incollo|copio|metto|cambio|faccio|modifico) io|"
                            r"(?:mostra|fa)(?:mi|mmi)\s{1,3}(?:solo |vedere |prima )|(?:scriv\w{0,3}|prepara|fam|dam|trova|butta gi[uù]|suggerisci)(?:mi|ci)\s{1,3}(?:una|un|la|il|due|tre|quattro|qualche)\s{1,3}(?:mail|email|e-mail|messaggi\w{0,4}|post|riassunto|spiegazione|traduzione|righe|testo|frasi|lettera|commento)\b)", _I)
# «Perfetto, grazie!», «ok, lascia così»: ha finito, non ha detto di farlo (il quinto ricontrollo, 1/1/2027)
_BASTA_COSI = re.compile(r"\b(?:lascia(?:l[oa])?\s(?:stare|perdere|cos[iì]|com['’]è)|(?:va\s)?ben(?:e|issimo)\scos[iì]|non\s(?:serve|occorre)(?!\s(?:che|a)\b)|non\simporta(?!\s(?:come|quale|se)\b)|basta(?:\scos[iì]|\W*$)|never\s?mind)", _I)
_GRAZIE = re.compile(r"\b(?:grazie|a posto|thanks|thank you|danke|merci|gracias|obrigad[oa])\b", _I)   # «sì grazie» e' un si', «perfetto, grazie!» no
_DOMANI = r"(?!\W{1,3}(?:domani|dopo|poi|pi[uù] tardi|un['’]altra|no\b|che no))"
_SI_FORTE = re.compile(r"\W{0,4}(?:(?:ok(?:ay)?|va bene(?:\scos[iì])?|certo|dai|perfetto|ma)\W{1,4}){0,2}(?:s[iì]\b|vai\b|procedi\b|fall[oaie]\b|fai\b|aggiung\w+|mett\w+|sistem\w+|corregg\w+|yes\b|go\b|do it\b|"
                       rf"(?:certo|certamente|volentieri|magari|ovvio|assolutamente s[iì]|sure|of course)\b{_DOMANI}|dai\b(?=\W*$|\W{{1,4}}(?:s[iì]\b|cos[iì]|pure)))", _I)
_UN_SI = re.compile(r"\W{0,4}(?:ma )?(?:s[iì]|ok(?:ay)?|va bene|vai|procedi|fall[oaie]|fai pure|certo|certamente|volentieri|magari|ovvio|assolutamente s[iì]|dai|perfetto|yes|sure|of course|go)\b[^?]{0,40}", _I)
_SOLO_UN_SI = re.compile(r"\W{0,4}(?:(?:ma )?(?:s[iì]|ok(?:ay)?|certo|perfetto|dai|yes|sure)\b\W{0,4}){1,3}", _I)


# «Sì ma non adesso», «certo domani», «ok, ma prima spiegami perché», «certo che no» (il settimo ricontrollo, 1/1/2027)
_SI_MA_NO = re.compile(r"\bnon (?:adesso|ora|subito|oggi|per ora)\b|\bnon tocc\w+ (?:niente|nulla)\b(?!\s(?:altro|di altro|d['’]altro|di pi[uù]|oltre|che|del|nel))|\b(?:un['’]altra|la prossima) volta\b|\bho capito\b|\bprima (?:fammi|spiegami|dimmi|mostrami|mi (?:spieghi|dici|mostri|fai)|voglio|vorrei)\b|\b(?:certo|magari|ovvio) (?:che )?no\b|"
                       r"\A\W*(?:\w+\W{1,3}){1,2}(?:domani|dopo|pi[uù] tardi|poi)\W*\Z|\A\W*perfetto(?:,? (?:va bene )?cos[iì])?\W*\Z|\b(?:not now|not yet|later|tomorrow|first (?:show|explain|tell))\b", _I)


def _da_scrivere_nei_file(stato: dict) -> bool:
    """In questa richiesta ha chiesto di cambiare i file della cartella: «controlla che sia giusto», «scrivimi una mail che lo spiega», «come lo lancio?» no."""
    chiesto = _detto(stato)[:6000]
    if _SOLO_DA_LEGGERE.search(chiesto) or _DI_PRIMA.search(chiesto):
        return False
    if _SOLO_MOSTRARE.search(chiesto):
        return False
    if da_cambiare(chiesto) or voluti(chiesto):
        return True
    t, _trovati = _i_file(chiesto)
    if _ME_LO_FAI.search(t):
        return True
    for m in [*_ORDINE.finditer(t), *_ORDINE_IN_CIMA.finditer(t)]:
        prima = t[max((x.end() for x in _FINE_FRASE.finditer(t, 0, m.start())), default=0):m.start()]
        if not (_NON_LO_VUOLE.search(prima) or _CHIEDE_COME.search(prima)) and (m.re is _ORDINE or _COMINCIA.search(prima) or prima.rstrip().endswith("§")):
            return True
    return _ha_detto_si(stato)


_PROPONE = re.compile(r"\b(?:vuoi che|preferisci che|posso|procedo|se vuoi|lo faccio|la aggiungo|lo aggiungo)\b", _I)


def _ha_detto_si(stato: dict) -> bool:
    """«Vuoi che lo aggiunga?», «sì», e anche «sì, va bene, fallo come ti viene più comodo»: a quel sì un'AI vera ha inventato il programma intero, senza aprirlo (1/1/2027)."""
    ora = estranei._richiesta(stato).strip()
    if len(ora) > 200 or "?" in ora or not _UN_SI.match(ora) or _SI_MA_NO.search(ora):
        return False
    forte = bool(_SI_FORTE.match(ora))
    # «sì ma lascia stare i colori», «sì, non serve la ricevuta però»: e' un si'. «Sì, va bene così», «ok, lascia stare»: no (il sesto ricontrollo, 1/1/2027)
    resto = ora[m.end():] if (m := _SOLO_UN_SI.match(ora)) else ora
    if _BASTA_COSI.search(ora) and (not forte or (b := _BASTA_COSI.match(resto)) and not re.search(r"\w{3}", _GRAZIE.sub("", resto[b.end():]))):
        return False
    visto = False
    detto = ""   # l'ultima cosa che Jack gli aveva scritto prima di quel si', non quelle di questa richiesta
    for m in reversed(stato.get("messages") or []):
        if m.get("role") == "assistant" and not m.get("tool_calls"):
            detto = str(m.get("content") or "")[-600:]
            if visto:
                break
        elif m.get("role") == "user" and str(per_intero.di(m.get("content")) or "").lstrip().startswith(ora[:60]):
            visto = True
    tutte = [f for f in re.split(r"(?<=[.!?])\s+|\n+", _BLOCCO.sub(" ", detto)) if re.search(r"\w{2}", f)]
    frasi = tutte[-2:]   # la proposta sta in fondo
    chiede = next((f for f in reversed(tutte[-4:]) if re.search(r"\?[*_)»\"\s]*(?:\(|$)", f) and _PROPONE.search(f)), "")   # «Vuoi che lo aggiunga? Ci metto poco!»
    offre = next((f for f in reversed(tutte[-5:]) if _PROPONE.search(f)), "") if forte else ""   # «Se vuoi posso aggiungerlo io. Basta un tuo sì. Altrimenti lo lasciamo così.»
    detto = chiede or offre or " ".join(frasi)
    if not forte and not chiede and not (frasi and frasi[-1].rstrip(" *_)»\"").endswith("?")):   # «ok», dopo «se vuoi posso aggiungere anche…»
        return False
    return bool(_PROPONE.search(detto)
                and re.search(r"\b(?:aggiung|modific|corregg|cambi|sistem|sostitu|inser|tolg|togli|rimuov|implement|applic|aggiorn)\w*", detto, _I))


def al_lavoro(stato: dict) -> bool:
    """Sta lavorando coi file di una cartella: ha gia' letto o scritto qualcosa in questa richiesta."""
    return bool(_strumento(stato) and _passi(stato))


# «Nessun file è stato modificato», «la funzione c'è già: è stata scritta alla riga 4», «ho finito di leggere»: dicono la verita' (il quarto ricontrollo, 1/1/2027)
_PRIMA_NEGA = re.compile(r"\b(?:nessun\w{0,2}|niente|nulla|non|mai|senza|n[eé]|gi[aà]|no|not|never|already|se|quando|forse)\b", _I)
_DENTRO_NEGA = re.compile(r"\b(?:niente|nulla|nessun\w{0,2}|gi[aà]|already|nothing)\b|\bnon\s(?:stampa|funziona|parte|va|fa|trova|serve|c['’]è)|\bfinito\s{1,3}di\s{1,3}(?:legger|guardar|controllar|veder|analizzar|esaminar|studiar|cercar)|"
                          r"\b(?:mess|scritt|preparat|aggiunt|riportat|lasciat)[oaie]\s{1,3}(?:qui|qua|sotto|di seguito|in fondo alla risposta)\b|\brisolto il dubbio\b", _I)
_DI_ALTRI = re.compile(r"\b(?:da te|da lei|dall['’]autore|da chi l['’]ha|da (?:qualcun\w|altri|un altro)|nella versione (?:di|del|prec)\w*|ieri)\b", _I)
_ADESSO = re.compile(r"\b(?:ora|adesso|now)\b", _I)


def _ho_cambiato(testo: str) -> re.Match | None:
    """La prima frase che racconta davvero di aver cambiato i file."""
    for m in _HO_CAMBIATO.finditer(testo):
        davanti = re.split(r"[.!?\n]", testo[max(0, m.start() - 200):m.start()])[-1]
        if _PRIMA_NEGA.search(davanti) or _DI_ALTRI.search(m[0]) and not re.match(r"(?i)\W*(?:ho|abbiamo)\b", m[0]) or _DENTRO_NEGA.search(m[0] if _ADESSO.search(m[0][:60]) or re.match(r"(?i)\W*(?:ho|abbiamo)\b", m[0]) and not re.search(r"(?i)\b(?:e|ma|poi)\b.*\b(?:niente|nulla|nessun|gi[aà])", m[0]) else ""):
            continue
        return m
    return None


def detto_e_non_fatto(stato: dict, risposta) -> str:
    """Racconta di aver cambiato i file della cartella, e in questa richiesta nessuno strumento ha scritto niente. "" = l'ha fatto, o non si sa."""
    if not (strumento := _strumento(stato)) or not _si_puo(stato, risposta):
        return ""
    passi = _passi(stato)
    if not passi and not _ha_detto_si(stato) or any(s not in _SOLO_GUARDANO and not _ANDATA_MALE.match(e) for s, _a, e in passi) or not _da_scrivere_nei_file(stato):
        return ""
    m = _ho_cambiato(_BLOCCO.sub(" ", risposta[:8000]))
    if not m:
        return ""
    letti = list(dict.fromkeys(str(a.get("percorso")) for s, a, e in passi if s.startswith("leggi_file") and a.get("percorso") and not _ANDATA_MALE.match(e)))
    return (f"(Controllo automatico di Jack, non dell'utente) Hai scritto «{m[0].strip()[:90]}», ma nessuno strumento ha scritto niente: i file della cartella sono com'erano. Fallo adesso con {strumento.replace('scrivi', 'modifica')}"
            + (f" su {_elenco(letti[:3])}, che hai gia' letto" if letti else f", e prima leggi il file con {strumento.replace('scrivi', 'leggi')}: quello che ricordi non e' il file vero" if not passi else "") + f" (o con {strumento}, se il file e' nuovo), poi lancialo per vedere che funzioni. La risposta di prima l'utente non l'ha vista: alla fine racconta solo quello che hai fatto davvero.")


# Se non ha scritto niente non ha nemmeno provato niente: «Prova fatta: ha funzionato», «Vuoi che lo provi con un altro attrezzo?»
_HA_PROVATO = re.compile(r"\b(?:prov[ae] fatt[ae]|(?:l['’]ho|ho) (?:gi[aà] )?(?:provat|testat|lanciat|eseguit)\w(?! a (?:capir|veder|trovar|cercar|legger|seguir|ricostruir|guardar|immaginar|ragionar)\w*)(?! a\b[^.\n]{0,80}\b(?:ma|per[oò]|non|errore|purtroppo)\b)|ho (?:anche |poi )?(?:verificat|controllat)\w\b[^.\n]{0,70}\b(?:funziona|giust[oaie]|corrett[oaie]|nessun(?:o|a)? (?:errore|problema)|a posto|va bene|tutto bene)|ha funzionato|(?<!resto del programma )(?<!il resto )(?<!resto del codice )(?:tutto )?funziona (?:bene|corretta\w*|come (?:volevi|previsto))|file (?:toccat|modificat|cambiat)[oi]|"
                         r"vuoi che (?:lo |la |li |le )?(?:ri)?prov\w+|(?:ora|adesso) (?:puoi|lo puoi) (?:usar|lanciar|provar)\w*|com['’]erano (?:prima|dopo)|tested|it works)\b|"
                         r"\b(?:comando|funzione|pulsante|bottone|pagina)\s{1,3}[`«\"*]{0,3}[\w-]{1,30}[`»\"*]{0,3}\s{1,3}(?:ora|adesso)\s", _I)


_SCRIVONO = ("scrivi_file", "modifica_file", "elimina_file", "ripristina_file")
_E_UN_PROGRAMMA = re.compile(r"\.(?:py|js|mjs|cjs|jsx|ts|tsx|vue|svelte|php|rb|go|java|kt|cs|c|cpp|h|lua|rs|sh|ps1|bat|sql|html?|css)$", _I)
_DA_LANCIARE = r"(?=\s(?:\w+\s){0,3}?[`«\"]{0,2}(?:programm|script|comand|test|prov|pagin|funzion|[\w-]{1,40}\.[a-z]{2,4}\b))"
_L_HO_PROVATO = re.compile(rf"\b(?:l['’]ho|li ho|le ho|ho)\s(?:(?:gi[aà]|anche|poi|appena|subito|ora)\s){{0,2}}(?:(?:(?:ri)?provat|testat|(?:ri)?lanciat)[oaie]\b(?!\s(?:a|ad|che|solo a)\b)|eseguit[oaie]\b{_DA_LANCIARE}|fatto (?:girare\b|(?:una|delle|due|tre|qualche) prov[ae]\b))[^.!?\n]{{0,60}}|"
                           rf"(?:\A|(?<=[.!?:\n])|(?<=\n[-*•]))\s{{0,3}}(?:(?:prov[ae]|test)\s(?:fatt|eseguit|superat|passat)[aoie]\b|(?:testat|provat)[oa]\b(?=:|,|\s(?:con|su|e)\b)|tutt[ie] (?:i test|le prove) (?:sono |hanno )?(?:passat|superat)[ieo]\b)[^.!?\n]{{0,60}}|\bi (?:have )?tested (?:it|this|the)\b", _I)
_PRIMA_NO = re.compile(r"\b(?:non|nessun\w*|n[eé]|mai|senza|se|quando|dopo che|appena)\b", _I)
_NON_PROVANO = (*_SCRIVONO, "mostra_nell_editor", "mostra_sezione")


def prova_finta(stato: dict, risposta) -> str:
    """La frase con cui dice di averlo provato, se dopo aver cambiato un programma nessuno strumento ha provato niente. "" = l'ha provato, o non lo dice."""
    if not isinstance(risposta, str):
        return ""
    testo = re.sub(r"[«“\"][^»”\"\n]{0,200}[»”\"]", " § ", _BLOCCO.sub(" ", risposta[:8000])).replace("**", "")   # «test superati» fra virgolette e' una scritta
    frase = ""
    for m in _L_HO_PROVATO.finditer(testo):
        prima = testo[max(testo.rfind(c, 0, m.start()) for c in ".!?:;\n") + 1:m.start()]
        if not _PRIMA_NO.search(prima) and not re.match(r"[^.!?\n]{0,40}\bda te\b", testo[m.start():], _I):
            frase = " ".join(m[0].split())[:90]
            break
    if not frase:
        return ""
    passi = _passi(stato)
    scritto = next((i for i, (s, a, e) in enumerate(passi) if s.startswith(_SCRIVONO) and not _ANDATA_MALE.match(e) and _E_UN_PROGRAMMA.search(str(a.get("percorso") or ""))), None)
    return "" if scritto is None or any(s not in _SOLO_GUARDANO and not s.startswith(_NON_PROVANO) for s, _a, _e in passi[scritto:]) else frase


def _non_l_ha_provato(stato: dict, risposta) -> str:
    """«L'ho già provato e il conto torna», e non ha lanciato niente (2/1/2027, AI vera). Una volta sola."""
    if stato.get("prova_finta_detta") or not _strumento(stato) or stato.get("detto_no") or not (frase := prova_finta(stato, risposta)):
        return ""
    stato["prova_finta_detta"] = True
    return (f"(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», ma dopo la modifica nessuno strumento ha provato niente. Se si puo' provare fallo adesso: un programma con esegui_comando, una pagina con mostra_anteprima. Se no "
            "rifai il conto riga per riga sul file com'e' adesso, correggi se non torna, e di' che l'hai controllato leggendo il codice, non che l'hai provato. La risposta di prima l'utente non l'ha vista: scrivila tutta.")


_FA_SCEGLIERE = re.compile(r"\b(?:quale (?:preferisci|vuoi|scegli|ti (?:va|piace|convince))|(?:che )?cosa preferisci|dimmi (?:tu )?quale (?:fra|tra|d(?:ei|elle|i)|strada|modo|soluzione)|dimmi (?:tu )?quale\W*$|scegli quale|which (?:one )?(?:do you prefer|would you))\b", _I)
_UN_PASSO = re.compile(r"(?m)^\s{0,6}(?:\*\*)?(?:passo )?\d{1,2}[.):]\s{1,3}\S", _I)


def _fa_scegliere(risposta: str) -> bool:
    """In fondo gli chiede quale strada vuole. «Scegli una riga dopo la funzione», dentro a un passo, no (il sesto ricontrollo, 1/1/2027)."""
    tutte = [r for r in _BLOCCO.sub(" ", risposta[-4000:]).splitlines() if re.search(r"\w{2}", r)]
    primo = next((i for i, r in enumerate(tutte) if _UN_PASSO.match(r)), 0)
    righe = tutte[-2:] + ([tutte[primo - 1]] if primo and tutte[primo - 1].rstrip(" *_").endswith(":") else [])   # «dimmi quale preferisci:», e sotto le strade
    return any(_FA_SCEGLIERE.search(r) and not _UN_PASSO.match(r) for r in righe)


def spiega_soltanto(stato: dict, risposta) -> str:
    """«Me lo sistemi?», e la risposta e' «1. Apri il file. 2. Cerca la riga…»: il file e' li', e lo cambia Jack (1/1/2027). Una volta sola."""
    if stato.get("spiega_codice") or not (strumento := _strumento(stato)) or not _si_puo(stato, risposta) or _fa_scegliere(risposta) or len(_UN_PASSO.findall(_BLOCCO.sub(" ", risposta[:8000]))) < 3:
        return ""
    if any(s not in _SOLO_GUARDANO and not _ANDATA_MALE.match(e) for s, _a, e in _passi(stato)) or not _da_scrivere_nei_file(stato):
        return ""
    stato["spiega_codice"] = True
    return (f"(Controllo automatico di Jack, non dell'utente) Gli hai spiegato i passaggi, ma l'utente ha chiesto a te di farlo, e i file sono qui: leggi quelli che servono con {strumento.replace('scrivi', 'leggi')}, cambiali con "
            f"{strumento.replace('scrivi', 'modifica')} e prova che funzioni. Se davvero non si puo', dillo in due frasi e di' perche'.")


# «Nel mio sito c'e' il preventivo, ma i conti non tornano. Guarda che torni sempre.»: l'AI ha trovato tutti e quattro gli errori e ha chiuso con «Non ho modificato i file: se vuoi, correggo» (2/1/2027, AI vera). Chi dice che una cosa sua e' rotta vuole che Jack l'aggiusti
_GUASTO = re.compile(r"\bnon (?:mi |ci |si |gli |le |lo |la |piu |ne |te )?(?:(?:torna|funziona|salva|carica|stampa|calcola|somma|aggiorna|ordina)(?:no)?|va(?! (?:tocc|cambi|modific|mess|fatt|dett|scritt|in\b|a\b|al\b))\b|vanno(?! (?:tocc|cambi|modific|mess|fatt|in\b|a\b))|parte|partono|aprono|apre|vedono|vede|compaiono|compare|appare|appaiono|"
                     r"risponde|rispondono|(?:fa|succede) (?:niente|nulla|piu niente))\b|"
                     r"\b(?:si (?:blocca|rompe|pianta|impalla|sballa)(?:no)?|si ved(?:e|ono) (?:male|storto|storta|tagliat\w|sfocat\w)|si (?:sovrappongono|accavallano)|(?:da|danno|esce|escono|viene|vengono|uscito|uscita|uscite|usciti) (?:\w+ ){0,2}?(?:error[ei]|sbagliat\w|storto|storti|nan|undefined)|(?<!se )e (?:\w+ )?(?:rott|sbagliat|sballat)[oa]|(?<!se )sono (?:\w+ )?(?:rott|sbagliat|sballat)[ie]|"
                     r"(?:dovrebbe(?:ro)?|doveva(?:no)?) (?:essere|fare|dare|venire|uscire)|(?:e a me|ma a me|invece|ma|e) (?:a mano |col conto |in realta |ne )?(?:viene|vengono|esce|escono|sono|fa|fanno) \d)")
_VUOLE_CAPIRE = re.compile(r"[?]|\A\W{0,3}(?:qual[ei]|quant[oiae]|chi|dove|come|(?:che )?cosa|trova|cerca)\b|\A\W{0,3}(?:ma |e )?perche\b|\b(?:spieg(?!at[oaie]\b)\w+|cap(?:ire|isco|irci|irlo)|come mai|motivo|da dove|e normale|dimmi|dirmi|sapere|secondo te|consigli\w*|che ne pensi|scrivi(?:mi)?|riassum\w+|raccont\w+|descriv\w+|elenca(?:re|mi|rmi)?|un elenco|mostra\w*|fammi (?:un|una|vedere|capire)|(?:controll|verific|guard|ved)\w* (?:\w+ ){0,2}?se|"
                           r"(?:lo|la|li|le) (?:corregg|sistem|aggiust|cambi|facci|risolv)o io|per ora|segnal\w+|parer\w+|valut\w+|revision\w+|una lista|la lista d\w+|(?:vogli|vorre|prefer|corregger|sistemar|risolver|trovar|arrivar|impar)\w*(?: \w+){0,3} da sol[oa]|arrivarci|arrivarmi|aspett\w+|finche|indizi\w*|stima|giudi\w+|sta (?:modific|sistem|cambi|corregg|lavor)\w+|parl(?:o|are|i|iamo) co[nl]\w{0,2}|aiutami a|non (?:lo|la|li|le) tocc\w+|prima di (?:cambi|tocc|modific|corregg)\w+|senza (?:cambi|tocc|modific|corregg)\w+|non (?:cambi|tocc|modific|corregg|mett\w+ mano)\w*)\b")
# «voglio correggerlo da solo», «aspetta a correggere»: l'ordine c'e', ma non per Jack o non adesso
_NON_ADESSO = re.compile(r"\b(?:(?:vogli|vorre|prefer|corregg|sistem|risolv|trovar|arrivar|impar)\w*(?: \w+){0,3} da sol[oa]|arrivarci|aspett(?:a|iamo|ate) (?:a|ad|lui|lei|loro|che|prima|un)\b|finche non|(?:lo|la|li|le) (?:corregg|sistem|aggiust|cambi|facci|risolv)o io)\b")
_SI_OFFRE = re.compile(r"(?<!non )\b(?:se (?:vuoi|ti va|preferisci|mi dai l['’]ok|sei d['’]accordo|confermi)|vuoi che|posso|preferisci che|ti va (?:bene )?(?:se|che)|dimmi se|fammi (?:sapere (?:se|e)|un cenno)|basta che (?:tu )?mi dic\w+)\b[^.!?\n]{0,90}?\b(?:corregg|sistem|aggiust|modific|cambi|applic|scriv|facci|procedo|procedere|implement|aggiung|mett|risolv|riscriv|far[lo]|fare|aggiorn|pensi io)\w*|"
                       r"(?:\A|[.!?\n]\s{0,3})(?:\w+ ){0,3}?(?:(?:lo|la|li|le) (?:corregg|sistem|aggiust|cambi|risolv)o|procedo|devo (?:corregger|sistemar|aggiustar|cambiar)\w+)\b[^.!?\n]{0,40}\?|\b(?:if you want|would you like|shall i|i can)\b[^.!?\n]{0,90}?\b(?:fix|change|apply|update|edit|correct)\w*", _I)
# Qui chiedere e' giusto: una strada o un'altra, o qualcosa che si perde
_DUE_STRADE = re.compile(r"[^.!?\n]{0,300}\b(?:o|oppure|or)\b[^.!?\n]{0,200}\?", _I)
_SI_PERDE = re.compile(r"\b(?:elimin|cancell|doppion|duplicat|recuperar|sovrascriv|ripulis|svuot|perd(?:e|er|ono|i)\b|tolg|toglier)\w*", _I)
# «Il timer riparte da capo ogni volta», «nell'elenco mancano tre clienti»: i modi di dirlo sono infiniti (18 su 23 mai sentiti, 2/1/2027). Se racconta soltanto, e l'AI stessa dice «lo correggo», il difetto c'e' e lo vuole aggiustato
_PRESENTA = re.compile(r"\b(?:guarda(?:mi|lo|la|te)?|legg(?:i\w*|ere\w*)|apri(?:mi|lo|la)?|ecco\w*|ho (?:gia )?(?:fatto|scritto|finito|creato|preparato)|quest[oa] e|e il mio|ciao|lancia(?:mi|lo|la)?|prova(?:lo|la|li|le|mi)?|esegui(?:lo|la)?|traduci\w*|analizza\w*|studia\w*|controlla\w*|ricontrolla\w*|verifica\w*|"
                       r"usa|uso|ok|grazie|va bene|per caso|trovami|cercami|collega|cliente vuole|look|read|review|check|here is|run)\b")
# Comincia da una cosa, o da quando succede: «Il timer…», «Quando premo…», «Nell'elenco…», «mi da'…»
_COMINCIA_DA = re.compile(r"\A\W*(?:(?:il|lo|la|i|gli|le|un|una|mi|ci|si|da|dal\w*|quando|se|appena|ogni|dopo|in|nel\w*|sul\w*|a volte|certe volte|adesso|ora|oggi|ieri|ho (?:messo|aggiunto|cambiato|provato|notato)|the|when|my)\b|(?:l|un|nell|sull|dall)')")
_CORREGGO = re.compile(r"\b(?:corregg|sistem|aggiust|risolv|ripar|correzion|fix|correct)\w*", _I)


def si_lamenta(stato: dict) -> bool:
    """Racconta che una cosa della cartella e' rotta, e non chiede spiegazioni: la vuole aggiustata."""
    chiesto = _detto(stato)[:6000]
    t = " ".join(liscio(chiesto).replace("’", "'").split())
    return bool(_GUASTO.search(t)) and not _VUOLE_CAPIRE.search(t) and not (_SOLO_DA_LEGGERE.search(chiesto) or _SOLO_MOSTRARE.search(chiesto) or estranei.solo_leggere(stato) or al_posto_suo.non_vuole_che_scriva(chiesto))


def _racconta(stato: dict) -> bool:
    chiesto = _detto(stato)[:6000]
    t = " ".join(liscio(chiesto).replace("’", "'").split())
    return t.count(" ") >= 3 and bool(_COMINCIA_DA.match(t)) and not (_VUOLE_CAPIRE.search(t) or _PRESENTA.search(t) or _SOLO_DA_LEGGERE.search(chiesto) or _DI_PRIMA.search(chiesto) or _SOLO_MOSTRARE.search(chiesto) or estranei.solo_leggere(stato) or al_posto_suo.non_vuole_che_scriva(chiesto))


def lo_offre_soltanto(stato: dict, risposta) -> str:
    """Ha trovato che cosa non va e chiude con «se vuoi, lo correggo»: era gia' la richiesta. Una volta sola, e solo se non ha scritto niente."""
    if not isinstance(risposta, str) or stato.get("offerto_detto") or not (strumento := _strumento(stato)) or stato.get("detto_no") or stato.get("schermo_fermato") or stato.get("modo") == "piano" or _NON_VUOLE.search(risposta[:4000]) or _fa_scegliere(risposta):
        return ""
    passi, coda = _passi(stato), _BLOCCO.sub(" ", risposta)[-700:]
    if not any(s.startswith("leggi_file") and a.get("percorso") and not _ANDATA_MALE.match(e) for s, a, e in passi) or any(s.startswith(_SCRIVONO) for s, _a, _e in passi):   # ha scritto, o ci ha provato e non si puo'
        return ""
    if not (offre := [m[0] for m in _SI_OFFRE.finditer(coda)]) or _ho_cambiato(coda) or _DUE_STRADE.search(coda) or _SI_PERDE.search(coda) or _SI_PERDE.search(_detto(stato)[:6000]) or _NON_ADESSO.search(" ".join(liscio(_detto(stato)[:6000]).split())):
        return ""
    if not (si_lamenta(stato) or _da_scrivere_nei_file(stato) or _racconta(stato) and any(_CORREGGO.search(x) for x in offre)):
        return ""
    stato["offerto_detto"] = True
    return (f"(Controllo automatico di Jack, non dell'utente) L'utente ti ha detto che cosa non va perche' tu lo aggiusti: non chiedergli se deve farlo. Correggi adesso con {strumento.replace('scrivi', 'modifica')} tutto quello che hai trovato, prova che torni, "
            "e poi racconta che cosa hai cambiato. Fermati a chiedere solo se c'e' una scelta che puo' fare soltanto lui. La risposta di prima l'utente non l'ha vista.")


_CARTELLA = r"(?:cartell[ae]|progett[oi]|percors[oi]|folder|project|path|directory)"   # «passami il file, e guardo che cosa pesa» e' un'offerta
_NON_CE_L_HO = re.compile(rf"\bnon (?:ho|vedo|trovo|riesco a (?:vedere|aprire|raggiungere)|mi risulta|c'e) (?:\w+ ){{0,5}}?(?:{_CARTELLA}|file|codice|sorgent[ei])\b|\b(?:dimmi|dammi|indicami|mandami|scrivimi|passami|condividi|inviami|caricami|carica|incollami|incolla|allegami|allega|fammi (?:sapere|avere)|specifica|"
                          rf"ho bisogno (?:di|del|della|dei)|mi serv(?:e|ono)) (?:\w+ ){{0,6}}?{_CARTELLA}\b|\b(?:qual e|quale|in quale|in che|dov'e|dove (?:si trova|sta|e|sono)) (?:\w+ ){{0,4}}?{_CARTELLA}\b"
                          r"|\b(?:i (?:don't|do not) (?:have|see)|tell me|give me|send me|what is|where is|share) (?:\w+ ){0,5}?(?:folder|project|path)\b")


def ce_l_ha_davanti(stato: dict, risposta) -> str:
    """«Non ho ancora la cartella del progetto: dimmi il percorso», e la cartella era quella aperta (2/1/2027, AI vera: aveva chiesto due volte lo strumento per guardarla, senza usarlo). Una volta sola, e solo se non ha aperto niente."""
    if not isinstance(risposta, str) or stato.get("davanti_detto") or stato.get("detto_no") or stato.get("schermo_fermato") or not (strumento := _strumento(stato)):
        return ""
    if any(s != "altri_strumenti" and not _ANDATA_MALE.match(e) for s, _a, e in _passi(stato)) or not _NON_CE_L_HO.search(" ".join(liscio(_BLOCCO.sub(" ", risposta[:3000])).replace("’", "'").split())):
        return ""
    stato["davanti_detto"] = True
    dove = str((stato.get("luogo_pc") or {}).get("cartella") or "")
    elenca = "elenca_cartella" if strumento == "scrivi_file" else "elenca_file_progetto"
    return (f"(Controllo automatico di Jack, non dell'utente) La cartella c'e' gia': e' quella aperta in questa sessione{f' («{dove}»)' if dove else ''}, e gli strumenti dei file lavorano li' dentro. Non chiedere all'utente dove sta: chiama adesso {elenca} "
            f"senza percorso, leggi con {strumento.replace('scrivi', 'leggi')} i file che servono e fai quello che ha chiesto. Se li' dentro quello che serve non c'e' davvero, solo allora diglielo, con quello che hai trovato.")


def senza_il_fatto(stato: dict, risposta: str) -> str:
    """Due spinte, e ancora «ho aggiunto» senza aver scritto niente: le frasi false si tolgono, e si dice com'e' davvero. Il codice che ha preparato resta."""
    blocchi = list(_BLOCCO.finditer(risposta))
    testo = _BLOCCO.sub(lambda m: f"\x00{next(i for i, b in enumerate(blocchi) if b.start() == m.start())}\x00", risposta)
    for _ in range(20):
        prova = _HA_PROVATO.search(testo)
        if not (m := prova or _ho_cambiato(testo)):
            break
        inizio = max((x.end() for x in re.finditer(r"[.!?]\s|\n|\x00", testo[:m.start() + 1])), default=0)
        fine = next((m.end() + x.end() for x in re.finditer(r"[.!?](?=\s|$)|(?=[\n\x00])" if prova else r"[.!?:](?=\s|$)|(?=[\n\x00])", testo[m.end():])), len(testo))
        testo = testo[:inizio] + testo[max(fine, inizio + 1):]
    testo = re.sub(r"\x00(\d+)\x00", lambda m: blocchi[int(m[1])][0], testo)
    testo = re.sub(r"\n{3,}", "\n\n", re.sub(r"(?m)^[ \t]*[-*•✅✓]*[ \t]*$", "", testo)).strip()
    vero = "Non ho ancora cambiato niente: i file della cartella sono com'erano."
    if not _passi(stato):   # il file non l'ha nemmeno aperto: il codice che ha scritto e' un altro programma
        return f"{vero} Scrivimi «riprova» e lo rifaccio."
    if "```" in re.sub(r"```(?:suggerimenti|scelta)\b.*?(?:```|\Z)", "", testo, flags=re.S):
        return f"{vero} Questo è quello che va fatto:\n\n{testo}"
    return f"{vero}\n\n{testo}" if len(testo) > 40 else f"{vero} Scrivimi «riprova» e lo rifaccio."


_DICE_CHE_E_SBAGLIATO = re.compile(r"\b(?:sbagli\w*|errat\w*|errore|bug|invece|anzich\w+|prima|usciva|dava|stampava|concaten\w*|string\w*|wrong|instead)\b", _I)


_SOMMA = r"(?:\d{1,3}(?:\.\d{3}){1,3},\d{2}|\d{1,9}[.,]\d{2})(?![\d.,]*\d)"
# solo somme di soldi, tutte scritte coi centesimi: con «righe 7 + 11», «120 cm x 80 cm», «30 minuti x 20,00 euro/ora» si rimandavano indietro risposte giuste (un revisore, 2/1/2027)
_CONTO = re.compile(rf"(?<![\w.,/%:×*])(?P<conto>(?:€\s?)?{_SOMMA}(?:\s?(?:€|euro\b))?(?:\s{{0,2}}[+−–-]\s{{0,2}}(?:€\s?)?{_SOMMA}(?:\s?(?:€|euro\b))?){{1,30}})\s{{0,2}}=\s{{0,2}}(?:€\s?)?(?P<detto>{_SOMMA})(?!\s?(?:[+−×*/:%=x]|-\s?\d|(?:kg|g|m|cm|mm|km|l|ml|cl|h|ore|ora|min|m²|mq)\b))", _I)
_NON_E_UNA_SOMMA = re.compile(r"%|≈|~|\b(?:su|medi[ao]|arrotond\w*|approssim\w*|iva|scont\w*|tronc\w*|taglia\w*|decimal\w*|circa|divis[oaie]|dividi\w*|met[aà]|ciascun\w*|ognun[oa]|a testa|per uno|massimo|minimo|il programma|lo script|la funzione|il codice|rounded|average|about)\b", _I)


def conto_falso(stato: dict, risposta: str) -> str:
    """Una somma di soldi scritta nella risposta che non torna. In Jack Code nessuno le guardava: per spiegare una differenza l'AI aveva scritto «4.601,20 + 2.686,50 = 6.827,70», che fa 7.287,70, e quel motivo era inventato (2/1/2027)."""
    if "=" not in risposta or stato.get("conto_falso_detto", 0) >= 2 or not _strumento(stato):
        return ""
    pulita = re.sub(r"`[^`\n]{0,400}`", lambda m: " " * len(m[0]), _BLOCCO.sub(lambda m: " " * len(m[0]), risposta[:20_000]))
    letti = None
    for m in _CONTO.finditer(pulita):
        riga = pulita[pulita.rfind("\n", 0, m.start()) + 1:(pulita.find("\n", m.end()) + 1 or len(pulita) + 1) - 1]
        if _DICE_CHE_E_SBAGLIATO.search(riga) or _NON_E_UNA_SOMMA.search(riga):
            continue
        pezzi = re.findall(rf"([+−–-]?)\s{{0,2}}(?:€\s?)?({_SOMMA})", m["conto"])
        cento = lambda x: int(re.sub(r"[.,]", "", x))  # noqa: E731
        fa, detto = sum(-cento(x) if segno in ("-", "−", "–") and segno else cento(x) for segno, x in pezzi), cento(m["detto"])
        if abs(fa - detto) <= len(pezzi) or abs(abs(fa) - detto) <= len(pezzi):   # un centesimo per ogni numero arrotondato
            continue
        letti = letti if letti is not None else re.sub(r"\s+", "", _detto(stato) + "".join(e for _s, _a, e in _passi(stato)))
        if re.sub(r"\s+", "", f"{m['conto']}={m['detto']}") in letti:   # l'ha scritto qualcun altro, e lui lo riporta
            continue
        stato["conto_falso_detto"] = stato.get("conto_falso_detto", 0) + 1
        giusto = f"{fa / 100:,.2f}".translate(str.maketrans(",.", ".,"))
        return (f"(Controllo automatico di Jack, non dell'utente) Il conto «{m['conto'][:200]} = {m['detto']}» non torna: fa {giusto}. Se con quel conto spiegavi da dove viene una differenza, il motivo che hai trovato non è quello: cerca nei dati "
                "quali righe fanno proprio quella cifra, guarda riga per riga che cosa ne fa il programma, e scrivi il motivo vero. Se era solo un numero scritto male correggilo dappertutto. La risposta di prima l'utente non l'ha vista: scrivila "
                "tutta di nuovo, e di questo controllo non parlare.")
    return ""


def manca(stato: dict, risposta) -> str:
    """Sta per rispondere, e un file chiesto per nome nessuno l'ha scritto (o aperto, se andava cambiato). "" = va bene."""
    if isinstance(risposta, str) and (rotto := programma_intero.manca(stato)):   # quello che ha cambiato non parte piu' (31/12/2026)
        return f"(Controllo automatico di Jack, non dell'utente) {rotto}"
    if isinstance(risposta, str) and (sola := prima_riga.manca(stato)):   # il rientro di un attrezzo gia' uscito due volte (1/1/2027)
        return f"(Controllo automatico di Jack, non dell'utente) {sola}"
    if isinstance(risposta, str) and (ancora := prova_riletta.manca(stato, risposta)):   # l'uscita dice che e' ancora sbagliato (1/1/2027)
        return ancora
    if isinstance(risposta, str) and (mai := mai_provato.manca(stato, risposta)):   # ha cambiato il programma, e non l'ha mai lanciato (1/1/2027)
        return mai
    if mai := _non_l_ha_provato(stato, risposta):
        return mai
    if isinstance(risposta, str) and stato.get("nomi_nel_sito") and (nomi := nomi_nel_sito.manca(stato, _passi(stato))):   # le foto che online non si vedono (2/1/2027)
        return f"(Controllo automatico di Jack, non dell'utente) {nomi}"
    if isinstance(risposta, str) and stato.get("pagine_sorelle") and (altre := pagine_sorelle.manca(stato)):   # lo script cambiato lo usano anche altre pagine, e li' si ferma (2/1/2027)
        return f"(Controllo automatico di Jack, non dell'utente) {altre}"
    if stato.get("spariti_in_uscita") and (spariti := chi_non_compare.manca(stato, risposta)):   # le barche ritirate sparite dalla classifica, e non lo dice (2/1/2027)
        return spariti
    if isinstance(risposta, str) and stato.get("colonne_perse") and (persa := prima_usciva.manca(stato, _passi(stato))):   # corretta una riga, e a tutte le altre manca la posizione e i punti (2/1/2027)
        return persa
    if isinstance(risposta, str) and (falso := conto_falso(stato, risposta)):   # «4.601,20 + 2.686,50 = 6.827,70» (2/1/2027)
        return falso
    if isinstance(risposta, str) and (resta := dappertutto.manca(stato)):   # «dappertutto dove sta», e in altri file c'e' ancora (31/12/2026)
        return resta
    if (niente := detto_e_non_fatto(stato, risposta)) and stato.get("scritto_detto", 0) < SPINTE:
        stato["scritto_detto"] = stato.get("scritto_detto", 0) + 1
        return niente
    if spiegato := ce_l_ha_davanti(stato, risposta) or spiega_soltanto(stato, risposta) or lo_offre_soltanto(stato, risposta):
        return spiegato
    if stato.get("file_detti", 0) >= SPINTE or not (strumento := _strumento(stato)) or not _si_puo(stato, risposta):
        return ""
    chiesto, passi = _detto(stato), _passi(stato)
    if nomi := _mancano(stato, passi):
        stato["file_detti"] = stato.get("file_detti", 0) + 1
        return (f"(Controllo automatico di Jack, non dell'utente) L'utente ha chiesto {_elenco(nomi)}, e nella cartella non c'e': nessuno strumento l'ha scritto. Lo strumento ce l'hai: chiama adesso {strumento} con «percorso» = "
                f"«{nomi[0]}» e in «contenuto» tutto il testo che deve avere{' (poi gli altri, uno per volta)' if len(nomi) > 1 else ''}. Se c'era gia', leggilo e cambialo con {strumento.replace('scrivi', 'modifica')}."
                + (_lancialo(stato, nomi[0], chiesto) if strumento == "scrivi_file" and da_lanciare(chiesto) else "")
                + " Non usare il Blocco note ne' lo schermo, e non chiedere scusa: la risposta di prima l'utente non l'ha vista. Alla fine racconta solo quello che hai fatto davvero.")
    mai_visti = [n for n in da_cambiare(chiesto) if not any(_corto(n) in (json.dumps(a, ensure_ascii=False, default=str) + e).lower() for _s, a, e in passi)]
    if mai_visti and not stato.get("file_da_cambiare_detto"):
        stato["file_da_cambiare_detto"], stato["file_detti"] = True, stato.get("file_detti", 0) + 1
        leggi = strumento.replace("scrivi", "leggi")
        return (f"(Controllo automatico di Jack, non dell'utente) L'utente ha chiesto di cambiare {_elenco(mai_visti)}, e non l'hai nemmeno aperto. Aprilo adesso con {leggi} («percorso» = «{mai_visti[0]}»), poi cambialo con "
                f"{strumento.replace('scrivi', 'modifica')}. Se non lo trovi guarda che file ci sono con {'elenca_cartella' if strumento == 'scrivi_file' else 'elenca_file_progetto'}. Non usare lo schermo, e non dire fatto prima di averlo fatto.")
    if not nomi and strumento == "scrivi_file" and (fatto := _mai_lanciato(stato, chiesto, passi)) and not stato.get("lancio_detto"):
        stato["lancio_detto"] = True
        return (f"(Controllo automatico di Jack, non dell'utente) «{fatto[0]}» c'e', ma l'utente ha chiesto anche di lanciarlo e non l'hai fatto.{_lancialo(stato, fatto[0], chiesto)} Poi rispondi con quello che e' uscito davvero.")
    scritti = [n for n in voluti(chiesto) if any(s.startswith("scrivi_file") and _corto(a.get("percorso")) == _corto(n) and not _ANDATA_MALE.match(e) for s, a, e in passi)]
    if scritti and not stato.get("negato_detto") and _NEGA.search(_BLOCCO.sub("", risposta[:6000])):
        stato["negato_detto"] = True
        return (f"(Controllo automatico di Jack, non dell'utente) Non e' cosi': {_elenco(scritti)} nella cartella c'e', scritto adesso con {strumento}. Rileggi qui sopra che cosa hanno risposto gli strumenti, e rispondi all'utente con quello: che "
                "cosa hai scritto, e che cosa e' uscito se l'hai lanciato. Senza scuse.")
    return ""


_NEGA = re.compile(r"\bnon (?:l['’]ho |ho |sono riuscit[oa] a |posso |riesco a |è stato possibile |c['’]è modo di )(?:né )?(?:anche |ancora |davvero )?(?:scritto|scriver\w{1,3}|creato|crear\w{1,3}|salvato|salvar\w{1,3}|usato nessuno strumento|"
                   r"usare nessuno strumento|uno strumento|nessuno strumento)\b|\bmea culpa\b|\bi (?:can['’]?t|cannot|could ?n[o'’]?t|did ?n[o'’]?t|am not able to|was not able to) (?:write|create|save|use)\b", _I)
_SCUSE = re.compile(r"\bmea culpa\b|\bhai ragione\b|\bnon ho (?:usato |davvero usato )?(?:nessuno|uno|alcuno) strument|\bla prossima volta\b|\byou(?:['’]re| are) right\b|\bmy (?:mistake|bad)\b|\bmi (?:scuso|dispiace)\b", _I)


def solo_scuse(stato: dict, risposta) -> bool:
    """Le spinte sono finite, il file non c'e', e in mano resta un «mea culpa»: non e' una risposta, meglio dire com'e' andata. Se nel testo c'e' il programma, o una domanda, resta."""
    return (isinstance(risposta, str) and stato.get("file_detti", 0) >= SPINTE and "```" not in risposta and len(risposta) < 1200 and bool(_SCUSE.search(risposta)) and not azioni_pc.domanda_vera(risposta)
            and not stato.get("detto_no") and bool(_mancano(stato, _passi(stato))))


_AMMETTE = re.compile(r"\bnon (?:l['’]ho |li ho |ho |è stat[oa] |sono stat[ie] |sono |riesco |posso |c['’]è|esiste)(?:ancora |potuto |mai )?(?:possibile |riuscit|scriv|scritt|cre[ao]|salv|fatt|a (?:scriv|cre|salv))?|"
                      r"\b(?:could ?n[o'’]?t|can['’]?t|cannot|did ?n[o'’]?t|was(?: not|n['’]?t) able|unable|konnte|nicht|pas pu|n['’]ai pas|no (?:pude|he podido)|não consegui)\b", _I)


def mai_nati(stato: dict, risposta) -> list[str]:
    """La risposta e' pronta, e un file chiesto per nome non risulta scritto ne' visto, e lei non lo dice. Prima di dirlo all'utente si guarda nella cartella: puo' averlo creato un programma lanciato."""
    if not _strumento(stato) or not _si_puo(stato, risposta) or _AMMETTE.search(_BLOCCO.sub("", risposta[:6000])):
        return []
    passi = _passi(stato)
    return [n for n in voluti(_detto(stato)) if not _c_e(n, passi)][:3]


def il_primo(stato: dict) -> str:
    """Il primo programma chiesto che ancora non c'e'."""
    return next((n for n in _mancano(stato, _passi(stato)) if n.rsplit(".", 1)[-1].lower() in _SONO_PROGRAMMI), "")


def _elenco(nomi: list[str]) -> str:
    return ("il file " if len(nomi) == 1 else "i file ") + ", ".join(f"«{n}»" for n in nomi)


def a_parole(stato: dict) -> str:
    """Dice di aver fatto qualcosa, e non ha usato nessuno strumento: in Jack Code il rimedio e' scrivere i file, non aprire i programmi. "" = la richiesta non parla di file ne' di programmi da scrivere."""
    from . import lavoro_pc   # solo qui: si appoggia a tanti
    strumento, chiesto = _strumento(stato), _detto(stato)
    if not strumento or stato.get("sul_pc") or not isinstance(chiesto, str) or not (lavoro_pc._CODICE.search(chiesto[:3000]) or voluti(chiesto) or da_cambiare(chiesto)):
        return ""
    fa = strumento.removeprefix("scrivi_")
    return (f"(Controllo automatico di Jack, non dell'utente) Nella risposta dici di aver fatto qualcosa, ma non hai usato nessuno strumento: nella cartella non e' cambiato niente. Gli strumenti li hai: scrivi_{fa} crea un file («percorso» e, in "
            f"«contenuto», tutto il testo), leggi_{fa} e modifica_{fa} ne cambiano uno che c'e' gia'" + (", esegui_comando lo lancia" if strumento == "scrivi_file" else "")
            + ". Fallo adesso; se invece l'utente voleva solo una spiegazione, rispondi senza dire di aver fatto qualcosa che non hai fatto.")


# ---- lanciarlo

_LANCIA = re.compile(r"\b(?:lancia(?:l[oaie]|mel[oaie]|re|ndol[oaie])?|esegu(?:i|il[oaie]|imel[oaie]|ire|endol[oaie])|avvi(?:a|al[oaie]|are)|prova(?:l[oaie]|re|ndol[oaie])|testa(?:l[oaie]|re)|fal[lo]o? (?:partire|girare)|fai(?:l[oa])? (?:partire|girare)|"
                     r"fammi vedere (?:cosa|che cosa|quello che) (?:esce|stampa)|run(?: it| them)?|execute(?: it)?|launch(?: it)?|test it|try it|führe? (?:es|ihn|sie)? ?aus|starte (?:es|ihn|sie)|lance-l[ea]|exécute-l[ea]|"
                     r"ejec[uú]tal[oa]|l[aá]nzal[oa]|pru[eé]bal[oa]|execute-[oa]|executa-[oa]|rode-[oa])\b", _I)


_LO_FA_IL_PROGRAMMA = re.compile(r"(?:lancia|avvia|esegui|run|execute|launch)(?:re)?", _I)


def da_lanciare(chiesto) -> str:
    """La frase in cui chiede di lanciarlo: «Lancialo con 77». "" = non l'ha chiesto (o ha detto di no)."""
    t = _i_file(str(chiesto or "")[:6000])[0]
    for m in _LANCIA.finditer(t):
        if _NON_LO_VUOLE.search(t[:m.start()][-40:]) or _CHIEDE_COME.search(t[:m.start()][-60:]) or _PER_FARLO.search(t[:m.start()][-10:]):
            continue
        inizio = max((x.end() for x in _FINE_FRASE.finditer(t, 0, m.start())), default=0)
        if _LO_FA_IL_PROGRAMMA.fullmatch(m[0]) and _UN_PROGRAMMA_CHE.search(t[max(inizio, m.start() - 600):m.start()]):   # «un programma che lancia due dadi»
            continue
        fine = next((x.start() for x in _FINE_FRASE.finditer(t, m.end())), len(t))
        return " ".join(str(chiesto)[inizio:fine].split())[:300]
    return ""


_CON_CHE = {"py": "python", "js": "node", "mjs": "node", "rb": "ruby", "php": "php", "lua": "lua", "go": "go run", "sh": "bash", "bat": "", "cmd": "", "ps1": "powershell -ExecutionPolicy Bypass -File"}


def comando(stato: dict, nome: str) -> str:
    """Come si lancia quel file, su quel computer. "" = non si lancia da solo."""
    est = nome.rsplit(".", 1)[-1].lower()
    if est not in _CON_CHE:
        return ""
    luogo = stato.get("luogo_pc") or {}
    windows = "\\" in str(luogo.get("cartella") or "") or re.match(r"[A-Za-z]:", str(luogo.get("cartella") or ""))
    con = "python3" if est == "py" and not windows else _CON_CHE[est]
    file = nome.replace("/", "\\") if windows and est in ("bat", "cmd") else nome
    return f'{con} "{file}"'.strip() if re.search(r"\s", file) else f"{con} {file}".strip()


def _lancialo(stato: dict, nome: str, chiesto: str) -> str:
    come = comando(stato, nome)
    return (f" L'utente ha scritto «{da_lanciare(chiesto)}»: lancialo con esegui_comando" + (f", «comando» = «{come}»" if come else "")
            + ". Se il programma chiede di scrivere qualcosa, le risposte che ha detto l'utente vanno in «ingresso», una per riga.")


_PROGRAMMI = ("py", "js", "mjs", "rb", "php", "lua", "go", "sh", "bat", "cmd", "ps1")
_LANCIA_TUTTO = re.compile(r"\b(?:npm|yarn|pnpm|make|pytest|unittest|cargo|dotnet|gradle|mvn)\b")


def _mai_lanciato(stato: dict, chiesto, passi: list) -> tuple[str, str] | None:
    """(nome, testo) del programma scritto in questa richiesta, che andava lanciato e nessuno ha lanciato."""
    if not da_lanciare(chiesto) or "esegui_comando" not in (stato.get("nomi_attivi") or ()):
        return None
    lanciati = "\n".join(str(a.get("comando") or "") for s, a, _e in passi if s in ("esegui_comando", "pc_comando")).lower()
    if _LANCIA_TUTTO.search(lanciati):
        return None
    scritti = [(str(a.get("percorso") or ""), str(a.get("contenuto") or "")) for s, a, e in passi if s == "scrivi_file" and not _ANDATA_MALE.match(e)]
    scritti = [x for x in scritti if x[0].rsplit(".", 1)[-1].lower() in _PROGRAMMI and _corto(x[0]) not in lanciati]
    detti = {_corto(n) for n in voluti(chiesto)}
    return next(iter([x for x in scritti if _corto(x[0]) in detti] or (scritti if len(scritti) == 1 else [])), None)


# ---- quello che puo' fare l'app

_BLOCCO = re.compile(r"^```[ \t]*+([\w+#.-]{0,20}+)[^\n`]{0,120}+\n(.*?)^```[ \t]*+$", re.S | re.M)
_PER_EST = {"py": ("python", "py", "python3"), "pyw": ("python", "py"), "js": ("javascript", "js", "node"), "mjs": ("javascript", "js"), "ts": ("typescript", "ts"), "html": ("html",), "htm": ("html",), "css": ("css",), "json": ("json",),
            "sh": ("bash", "sh", "shell"), "bat": ("bat", "batch", "cmd", "dos"), "cmd": ("bat", "batch", "cmd"), "ps1": ("powershell", "ps1"), "sql": ("sql",), "java": ("java",), "c": ("c",), "cpp": ("cpp", "c++"), "cs": ("csharp", "cs", "c#"),
            "php": ("php",), "rb": ("ruby", "rb"), "go": ("go",), "rs": ("rust", "rs"), "lua": ("lua",), "xml": ("xml",), "svg": ("svg", "xml"), "yml": ("yaml", "yml"), "yaml": ("yaml", "yml"), "md": ("markdown", "md", ""),
            "txt": ("text", "txt", "plaintext", "plain", ""), "csv": ("csv", "text", "")}
_A_PEZZI = re.compile(r"^[ \t]*+(?:(?:#|//|/\*|<!--|--|;)[ \t]*+)?(?:\.\.\.|…)|\b(?:resto del (?:codice|programma)|rest of (?:the|your) code|il tuo codice qui|your code here|codice precedente|come prima|unchanged|existing code)\b", _I | re.M)
_CHIEDE = re.compile(r"\binput\s{0,3}\(")
_VUOLE_ARGOMENTI = re.compile(r"\b(?:sys|process)\.argv\b")
_SENZA_FINE = re.compile(r"\bwhile\s{1,3}(?:True|1)\s{0,3}:|\bwhile\s{0,3}\((?:true|1)\)")
_NON_DA_SOLI = re.compile(r"\bsys\.stdin\b|\bargparse\b|\bserve_forever\b|\bapp\.run\b|\bmainloop\b|\b(?:import|from)\s+(?:tkinter|pygame|turtle|curses|flask|uvicorn|fastapi|django|streamlit|"
                               r"socketserver|http\.server|asyncio|threading|pyautogui|keyboard|smtplib|shutil|subprocess|winreg)\b|\bplt\.show\b|\bprocess\.stdin\b|\breadline\b|\blisten\s{0,3}\(|\bsetInterval\b|"
                               r"\bos\.(?:remove|unlink|rmdir|removedirs|system|rename|kill)\b|\bchild_process\b|\bunlinkSync\b|\brmSync\b")


def _dal_testo(nome: str, risposta: str) -> str:
    """Il testo intero di quel file, se nella risposta c'e' un pezzo di codice solo che gli somiglia. "" = non si capisce, o e' a pezzi."""
    est = nome.rsplit(".", 1)[-1].lower()
    if est not in _PER_EST or len(risposta) > 80_000 or risposta.count("```") > 12:
        return ""
    blocchi = [(m[1].lower(), m[2]) for m in _BLOCCO.finditer(risposta)]
    suoi = [b for lingua, b in blocchi if lingua in _PER_EST[est]] or [b for lingua, b in blocchi if not lingua and len(blocchi) == 1]
    if len(suoi) != 1 or not suoi[0].strip() or _A_PEZZI.search(suoi[0]):
        return ""
    try:
        if est in ("py", "pyw"):
            ast.parse(suoi[0])
        elif est == "json":
            json.loads(suoi[0])
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return ""
    return suoi[0]


def chiamata(stato: dict, risposta, chiesto_a_parte: str = "") -> tuple[str, dict] | None:
    """Il passo che puo' fare l'app adesso: scrivere il file col testo che l'AI ha lasciato in chat, o lanciare il programma appena scritto. None = tocca a lei. chiesto_a_parte: il file di cui e' il testo, se si sa."""
    if stato.get("dall_app", 0) >= al_posto_suo.MASSIMO or not (strumento := _strumento(stato)) or not _si_puo(stato, risposta):
        return None
    passi, gia, chiesto = _passi(stato), stato.setdefault("fatte_dall_app", []), _detto(stato)
    nomi = [] if stato.get("sul_pc") else _mancano(stato, passi)
    if nomi and (uno := chiesto_a_parte or (nomi[0] if len(nomi) == 1 else "")) and (testo := _dal_testo(uno, risposta)):
        fai = (strumento, {"percorso": uno, "contenuto": testo})
        return None if fai in gia else fai
    if nomi or strumento != "scrivi_file" or stato.get("sul_pc") or not (fatto := _mai_lanciato(stato, chiesto, passi)) or not (come := comando(stato, fatto[0])):
        return None
    if (con := _con_che_cosa(da_lanciare(chiesto), fatto[1])) is None:
        return None
    fai = ("esegui_comando", {"comando": come + con[0], **({"ingresso": con[1]} if con[1] else {})})
    return None if fai in gia else fai


_CON = re.compile(r"(?<!\w\.)\b(?:con|dando(?:gli|le)?|rispondendo(?:gli)?|inserendo|scrivendo|digitando|passando(?:gli|le)?|usando|with|using|typing|entering|mit|avec|com)\s{1,3}", _I)
_DICE_CHE_COSA = re.compile(r"(?:(?:come|as)\s{1,3})?(?:(?:il|lo|la|i|gli|le|un|una|the|a)\s{1,3})?(?:numer[oi]|valor[ei]|nom[ei]|parol[ae]|rispost[ae]|dat[oi]|cifr[ae]|number|numbers|value|values|name|word|answer)\s{1,3}(?:(?:di|of)\s{1,3})?", _I)
_VUOTA = re.compile(r"(?:(?:una?|la|an?|the)\s{1,3})?(?:(?:riga|risposta|linea|invio|line|answer)\s{1,3}(?:vuot[ao]|a vuoto|empty)|(?:empty|blank)\s{1,3}(?:line|answer)|invio|enter)", _I)


def _valori(frase: str) -> list[str] | None:
    """Le risposte che ha detto l'utente: «Lancialo con 4, 19 e poi una riga vuota» -> ["4", "19", ""]. [] = non ne ha dette; None = non si capiscono."""
    dove = next(iter([*_CON.finditer(frase)][-1:]), None)
    if not dove:
        return []
    chiusi: list[str] = []

    def _tieni(m):
        chiusi.append(next(g for g in m.groups() if g is not None))
        return f"\x01{len(chiusi) - 1}\x01"
    resto = _TRA_VIRGOLETTE.sub(_tieni, frase[dove.end():])
    fuori = []
    for pezzo in re.split(r",\s{1,3}|;|\s{1,3}(?:e poi|and then|poi|then|e|ed|and|und|et|y)\s{1,3}", resto):
        p = _DICE_CHE_COSA.sub("", pezzo.strip(" .!,;"), count=1).strip()
        if m := re.fullmatch(r"\x01(\d{1,2})\x01", p):
            fuori.append(chiusi[int(m[1])])
        elif _VUOTA.fullmatch(p):
            fuori.append("")
        elif re.fullmatch(r"-?\d{1,15}(?:\.\d{1,10})?|[^\W\d_a-z][\w'’-]{0,30}", p) and p == p.strip() and (p[0].isdigit() or p[0] == "-" or p[0].isupper()):
            fuori.append(p)
        elif p:
            return None
    return fuori or None


def _con_che_cosa(frase: str, testo: str) -> tuple[str, str] | None:
    """(che cosa aggiungere al comando, le risposte una per riga) per lanciare quel programma. None = non lo lancia l'app: nel dubbio decide l'AI."""
    valori = _valori(frase)
    if valori is None or _NON_DA_SOLI.search(testo):
        return None
    volte = len(_CHIEDE.findall(testo))
    if not volte:
        if not _VUOLE_ARGOMENTI.search(testo):
            return None if valori or _SENZA_FINE.search(testo) else ("", "")
        return ("".join(f" {v}" for v in valori), "") if valori and all(re.fullmatch(r"[\w.-]{1,40}", v) and not v.startswith("-") for v in valori) else None
    if not valori:
        return None
    if volte == 1 and len(valori) > 1 and not re.search(r"\b(?:while|for)\b", testo):   # le vuole tutte sulla stessa riga
        in_mezzo = "," if re.search(r"""\.split\(\s{0,3}["'],""", testo) else " " if re.search(r"\.split\(\s{0,3}\)", testo) else ""
        return ("", in_mezzo.join(valori) + "\n") if in_mezzo else None
    return ("", "\n".join(valori) + "\n") if len(valori) >= volte or re.search(r"\b(?:while|for)\b", testo) else None


def solo_il_testo(stato: dict, risposta) -> list[dict] | None:
    """Una spinta l'ha gia' avuta, e lo strumento non lo usa: la domanda da farle a parte, senza strumenti. Solo per i programmi e le pagine: dentro a un testo o a una tabella ci vogliono i dati veri, e li' se li
    inventerebbe. None = niente da chiedere."""
    if not stato.get("file_detti") or stato.get("sul_pc") or stato.get("testi_chiesti", 0) >= 4 or not _strumento(stato) or not _si_puo(stato, risposta):
        return None
    passi = _passi(stato)
    nomi = [n for n in _mancano(stato, passi) if n.rsplit(".", 1)[-1].lower() in _SONO_PROGRAMMI]
    if not nomi:
        return None
    stato["testi_chiesti"] = stato.get("testi_chiesti", 0) + 1
    letti = [(str(a.get("percorso") or ""), str(a.get("contenuto") or "") if s.startswith("scrivi_file") else e) for s, a, e in passi if s.startswith(("scrivi_file", "leggi_file")) and not _ANDATA_MALE.match(e)]
    accanto = "\n\n".join(f"Nella cartella c'e' gia' «{n}»:\n{t[:4000]}" for n, t in letti[-4:])
    return [{"role": "system", "content": f"Scrivi il contenuto completo del file «{nomi[0]}». Rispondi solo con quello, dentro a un blocco di codice (```), senza niente prima e niente dopo. Deve funzionare cosi' com'e', con tutto quello che "
                                          "chiede l'utente e niente di piu': a schermo escono solo le cose chieste."},
            {"role": "user", "content": f"{_detto(stato)[:4000]}" + (f"\n\n{accanto}" if accanto else "")}]


def nota(stato: dict, fai: tuple[str, dict]) -> str:
    """Che cosa ha appena fatto l'app, per l'AI che deve finire."""
    if fai[0] == "esegui_comando":
        return ("(Controllo automatico di Jack, non dell'utente) Il programma l'ha appena lanciato l'app: qui sopra c'e' che cosa e' uscito. Rispondi all'utente con quello, in poche parole; se c'e' un errore correggi il file e rilancialo.")
    chiesto, nome = _detto(stato), fai[1]["percorso"]
    return (f"(Controllo automatico di Jack, non dell'utente) «{nome}» l'ha appena scritto l'app nella cartella, col testo che avevi scritto tu; se qui sopra dice di no, scrivilo tu con {fai[0]}." + (_lancialo(stato, nome, chiesto) if fai[0] == "scrivi_file" and da_lanciare(chiesto) else "")
            + " Poi rispondi all'utente in poche parole: che cosa hai fatto e che cosa e' uscito. Il codice nella chat non serve: ce l'ha nel file.")
