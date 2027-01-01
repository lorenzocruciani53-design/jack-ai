"""Un messaggio corto che si capisce da solo e parla d'altro (1/1/2027).

«Aggiungi il sale alla lista», «Aggiunto», «dimmi una barzelletta»: fino a sei parole ogni messaggio valeva come il seguito di quello prima, e l'app pretendeva che il sale fosse aggiunto un'altra volta. La
barzelletta usciva con sotto «Ho solo guardato, sul computer non ho cambiato niente». Su 294 richieste normali messe in fila nella stessa chat ne rovinava una su dodici.

Resta un seguito tutto quello a cui manca un pezzo: «la seconda», «Milano», «e domani?», «togli il pane» (da dove?), «mettilo sul desktop», «fammi un riassunto» (di che cosa?), la risposta a una domanda di Jack. Nel
dubbio e' un seguito, com'era. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import re

from .quale_riga import liscio

_PAROLA = re.compile(r"[^\W\d_]{3,}")
# «Ok, dimmi una barzelletta», «grazie! che ore sono a Tokyo?»: il si' chiude la cosa di prima, e dopo comincia quella nuova.
_PRIMA = re.compile(r"\W*(?:(?:ok(?:ay)?|va bene|perfetto|grazie(?: mille| tante)?|bene|benissimo|ottimo|bravo|brava|ciao|jack|senti|scusa|ascolta|ora|adesso|allora|per favore|thanks|thank you|great|hey|please|now)\b\W*){1,4}")
# Quello che rimanda a cio' che si e' appena detto.
_RIMANDA = re.compile(
    r"^\W*(?:e|ed|o|ma|anzi|no|si|pero|invece|oppure|anche|pure|quindi|poi|and|but|or|also|und|aber|et|mais|y|pero|tipo|cioe)\b"
    r"|\b(?:quest[oaie]|quell[oaie]|quel|quei|quegli|stess[oaie]|altr[oaie]|altrettant\w*|ne|ce n'e'?|ci (?:sta|va|vuole|vogliono|metto|mette)|li' dentro|qui dentro|dentro|sopra|sotto|accanto|prim[oaie]|second[oaie]|terz[oaie]|ultim[oaie]|tutt[ie]|entramb[ie]|piu|meno|meglio|peggio|ancora|di nuovo|invece|anche|cosi|"
    r"rest[oa]|result\w*|risultat\w|rispost[ae]|this|that|these|those|it|them|same|other|another|again|more|less|first|second|last)\b"
    r"|\b(?:l[oaie]|gli|glie\w+) (?:hai|ho|ha|puoi|sai|vuoi|devi|faccio|fai|metto|metti|trovo|trovi|apro|apri|mando|mandi)\b|\b(?:ce|te|me|ve|se) l[oaie']"
    r"|(?:^\W*|[,;:]\s*|\b(?:e|poi|adesso|ora|puoi|ok|si|no|dai|allora|jack|favore)\s+)(?!parla\b|favola\b|scuola\b|sala\b|scala\b|dammi|dimmi|fammi)\w{2,}(?:a|i)(?:l[oaie]|ne|ci|gliel[oaie]|mel[oaie]|tel[oaie])\b"   # «mettilo», «cancellala», «dammene»: solo dove comincia un ordine («pagine» e «animale» finiscono uguale)
    r"|\b\w{2,}(?:ar|er|ir)(?:l[oaie]|ne|gliel[oaie]|mel[oaie]|tel[oaie])\b")
# «Fammi un riassunto», «fai una tabella»: di che cosa, l'aveva detto prima.
_DI_CHE = frozenset("riasunto sintesi tabela tabele elenco lista copia grafico pdf file word excel foglio fogli documento documenti traduzione confronto schema versione versioni esempio esempi titolo frase frasi testo pagina immagine foto "
                    "differenza differenze motivo significato prezo prezi costo orario orari indirizo numero telefono nome nomi data giorno giorni ora ore settimana mese anno parte parti cosa cose roba tutto niente posto punto punti modo "
                    "lunedi martedi mercoledi giovedi venerdi sabato domenica oggi domani ieri stasera matina mattina sera notte pomerigio gennaio febbraio marzo aprile maggio giugno luglio agosto setembre otobre novembre dicembre "
                    "desktop download computer schermo cartella cartelle programma sito totale soma media risultato conto conti lavoro problema errore".split())
_VUOTE = frozenset("due tre quattro quatro cinque sei sete sette otto nove dieci dodici venti trenta cento mille scrivi scrive scrivo scrivono scrivere scrivimi scritto scrito scritta scrita che chi cosa come dove quando quanto quanta quanti quante quale quali qual perche per con del dello della dei degli delle dal dalla nel nella nello nei nelle sul sulla sui sulle uno una gli mio mia miei mie tuo tua tuoi tue suo sua "
                   "sono stai stato stata hai hanno abbiamo ha ho fai fare fatto dimmi dici dire racontami spiegami scrivimi scrivi consigliami fami dami mostrami sai puoi vuoi devo devi posso serve servono vuole vogliono viene vengono costa costano "
                   "xlsx xls xlsm ods csv tsv docx doc odt rtf txt pdf pptx jpg jpeg png zip html www com "   # «in soci.xlsx quanti hanno pagato?» dopo «in spese.xlsx la benzina era 45»: in comune c'era solo «xlsx»
                   "chiama chiamano chiude chiudono apre aprono parte partono ariva arivano comincia inizia finisce scade scadono pesa dura funziona finito comincia serviva manca mancano aperto chiuso "   # «a che ora chiude», «quando scade»: di chi si parla l'aveva detto prima
                   "bene male molto poco tanto pochi tanti sempre mai non mi ti ci si vi c'e' piace sta stanno va vanno essere avere il lo la le un i e ed al allo alla ai agli alle "
                   "the what who when where why how much many is are was were do does did can could you your my me tell write make give for of in on at to from with a an".split())
# «Che cosa ho nei documenti?», «quanti file ci sono sul desktop?»: il posto l'ha detto.
_IN_UN_POSTO = re.compile(r"\b(?:ne[il]|nella|su[li]|sulla|in) (?:mi[oe]i? )?(?:documenti|download|desktop|scrivania|cartella \w{3,}|immagini|scaricati)\b")
_LI_DENTRO = re.compile(r"\b(?:nel|nella) (?:mi[oa] )?(?:lista|elenco|foglio|file|documento|tabella)\b")   # quale, l'aveva detto prima: e' una domanda nuova solo a lavoro finito
_UNA_CARTELLA = re.compile(r"\W*(?:mi )?(?:crea|fai|fam+i|crei|create|make)(?:mi)? (?:una|la|a) (?:nuova |new )?(?:cartella|folder) (?!con\b|per\b|di\b|dove\b|e\b|for\b|with\b)\W?[^\W\d_]{3,}")
_UN_CONTO = re.compile(r"\W*(?:quanto (?:fa(?:n+o)?|e'?|viene)|quant'e'?|how much is|what's|what is|(?:dividi|spartisci|moltiplica|som+a|sot+rai|togli|calcola|split|multiply)(?:mi|ci)?) (?:il |lo |la |l'|the |i )?\d")
_TOGLI_COSE = re.compile(r"\W*togli(?:mi|ci)? (?:il |lo |la |l'|i )?\d[\d.,]*(?!\d| ?(?:%|per ?cento\b|euro |€)? ?(?:a|da|dal|dai|dalla|al) (?:\w+ )?\d)")   # «togli 2 uova» parla della lista di prima; «togli 30 a 100» e «togli il 20% da 150» sono conti
# «Quanto costi?», «come ti chiami?»: due parole, e sono per Jack
_A_JACK = re.compile(r"\W*(?:(?:ma|e|scusa) )?(?:(?:tu )?quanto (?:costi|ti pago|sei costos\w)|chi sei|come (?:ti chiami|stai|funzioni)|(?:che(?: cosa)?|cosa) (?:sai|puoi|riesci a) fare|quanti anni hai|che (?:giorno|ora|ore|data) (?:e'?|sono)|(?:mi |sai |puoi |riesci a )?(?:fai|fare|farmi|fammi|facciamo) (?:un |una |un')(?:sito|app|gioco|giochino|logo|canzone|poesia|filastrocca|indovinello)|sei (?:meglio|piu \w+) (?:tu )?(?:o|di|che) [^?\n]{2,40}|sei (?:gratis|gratuito|un(?:a|')? ?(?:robot|ai|intelligenza\w*|person\w|uman\w))|chi ti ha (?:fatto|creato|inventato)|who are you|how much do you cost|what can you do)\b[^?\n]{0,40}\??\W*")
# «Nel curriculum togli la trattoria», «aggiungi mercoledi' al menu»: in quale documento, l'ha detto.
_IN_UN_DOCUMENTO = re.compile(r"\b(?:nel|nello|nella|nell'|dal|dallo|dalla|dall'|al|allo|alla|all'|sul|sullo|sulla|sull') ?(?:mi[oa] )?(?:curriculum|cv|menu|diario|agenda|calendario|registro|contratto|verbale|ricettario|listino|rubrica|preventivo|fattura|inventario|bilancio|avviso|volantino|statuto|regolamento|programma|foglio \w{4,}|file \w{4,}|documento \w{4,})\b")
_QUELLO_CHE_E_USCITO = re.compile(r"\b(?:scrivi|scrivici|segna|segnaci|met+i|met+ici|ag+iungi|inserisci)(?:mi)? (?:anche )?(?:chi|quant[oaie]|dove|quando|cosa|che cosa|come|quali?)\b")   # «nel verbale scrivi chi non ha pagato», dopo la domanda sui soci
_ORDINA = re.compile(r"(?<!non )\b(?:ag+iung|togli|tolg|leva|cambi|sostitu|met+[ie]|corre[gt]|sistema|scrivi|segna|cancel|elimin|inseris|ag+iorna|scambia|riscriv)\w*")
_CHIEDE = re.compile(r"\W*(?:(?:in|a|di|da|per|con|su|entro|fino a) )?(?:che|chi|come|com'|dove|dov'|quando|quant[oaie]|quant'|qual[ei]?|perche|cos'|cosa|c'e|ci sono|esist\w+|sai|conosci|what|who|when|where|why|how|which|is there|are there|do you know|was|wer|wann|wo|wie|quoi|qui|quand|combien|que|quien|cuando|donde|cuanto)\b")
# Quello a cui Jack risponde con le parole: la cosa e' tutta li'.
_A_PAROLE = re.compile(r"\W*(?:(?:mi|puoi|potresti|sai|vorrei che|voglio che|can you|could you) ){0,2}(?:di(?:m+i|rmi|ci)|rac+onta(?:mi)?|spiega(?:mi)?|consiglia(?:mi)?|suggeris\w+|inventa(?:mi)?|calcola(?:mi)?|converti(?:mi)? \d+|scrivi(?:mi)?|parlami|ricordami come|insegnami|da(?:m+i|rmi) (?:un|una|due|tre|qualche|dei|delle|il|la) |"
                       r"fam+i (?:un|una|due|tre|il|la) |tell me|explain|give me|suggest|write)\b")
_COL_SUO_FILE = re.compile(r"(?i)(?<![\w.])[^\s/\\:«»\"]{1,60}\.(?:xlsx?|xlsm|ods|csv|tsv|docx?|odt|rtf|txt|md|pdf|pptx?|jpe?g|png|zip|eml|html?|py|js|mp4|mov|avi|mkv|webm|mp3|wav|m4a|ogg|heic|webp|gif|srt|ics|vcf|json|xml)\b")
# «Aggiungi i video: mare.mp4, sole.mp4», dopo uno zip: a che cosa, l'aveva detto prima (ricontrollo dell'1/1/2027: lo zip nuovo si fermava, «l'utente non ha chiesto uno zip»)
_AGGIUNGE_E_BASTA = re.compile(r"\W*(?:ag+iungi(?:ci)?|includi|inserisci|metti(?:ci)?|togli|leva|add|include|remove)\b(?!.*\b(?:a|al|alla|ai|nel|nello|nella|nei|in|su|sul|sulla|da|dal|dalla|di|del|della|to|into|from|in)\b)")
# «Aggiungi le olive alla lista: pane, uova», «cambia le virgole in trattini: pane, uova»: la cosa da cambiare e' scritta li'. «Aggiungi alla lista: pane, uova» e «aggiungi due soci: Ada, Ugo» no, e' quello che ci va.
_COL_SUO_TESTO = re.compile(r"\W*(?:mi )?(?:ag+iungi|togli|leva|cambia|sostituisci|metti|correggi|ordina|riordina|traduci|riscrivi|conta|somma|cancella|elimina|converti|continua|finisci|completa|correggimi|accorcia|allunga)(?:mi)? (?:(?:dal|dallo|dalla|dai|dagli|dalle|nel|nella|in|al|alla) (?:mi[oa] )?\w{3,} )?"
                            r"(?:(?:il|lo|la|i|gli|le|l') ?(?!(?:prodot|cos[ae]|nom[ei]|voc[ei]|person|soc[io]|artico|spes[ae]|rig[ah]|ingredient|segu|quest|element|dat[oi]|amic|invitat|client|foto|video|file|immagin|document|canzon|bran[oi]|cartel)\w*)[^\W\d_]{3,}[^:\n.]{0,60}|(?:in|al) (?:ordine|maiuscol|minuscol|corsivo|inglese|italiano|francese|spagnolo|tedesco|present|passat|futur|plural|singolar|femminil|maschil)[^:\n.]{0,40}): ?\S[^\n]*?[,;\s]\S")
# «L'hai fatto?», «ci sei riuscito?», «a che punto sei?»: parla proprio di quello.
_DEL_LAVORO = re.compile(r"\b(?:hai (?:gia |poi )?(?:fat+o|finit|salvat|mes+|ag+iunt|tolt|scrit|cambiat|corret|mandat|creat|cancel|spostat|control)\w*|sei (?:riuscit|sicur|cert)\w*|a che punto|fat+o\??$|finito\??$|funziona\b|e' andat|com'e' andat|did you|are you sure)")


def _piano(t) -> str:
    return " ".join(liscio(str(t or "").replace("’", "'")).split())


def _di_che_parla(t: str) -> set[str]:
    """Le parole che dicono di che cosa si parla, a radici. Senza quelle che da sole non dicono niente."""
    return {p[:5] for p in _PAROLA.findall(t) if p not in _VUOTE and p not in _DI_CHE and _semplice(p) not in _DI_CHE and _semplice(p) not in _VUOTE}


def _semplice(p: str) -> str:
    return re.sub(r"(.)\1", r"\1", p)


def _pulito(detto) -> tuple[str, bool]:
    """Senza «ok», «grazie», «senti Jack» davanti; e se c'erano."""
    piano = _piano(detto)
    m = _PRIMA.match(piano)
    return (piano[m.end():], True) if m and m.end() < len(piano) else (piano, False)


# «Sistemami questa frase per il curriculum: ho lavorato in bar e facevo i caffè»: la frase e' li', non nel curriculum letto prima
_QUESTO_QUI_SOTTO = re.compile(r"\W*(?:\w+\W+){0,3}?(?:sistem|corregg|riscriv|traduc|ac+orc|al+ung|miglior|rias+um|control+|continu|complet|sintetiz|rend|trasform|convert|ordin|riordin|cont|spieg|analiz|fix|correct|rewrite|translat|shorten)\w* (?:meglio |bene )?quest[oaie] "
                               r"(?:\w+ )?(?:fras|test|paragraf|vers|mes+ag|titol|parol|list|numer|mail|an+unc|dat[ie]|nom[ie]|pez+|ap+unt|domand|poesi|codic|discors|biogra|descri)\w*[^:\n]{0,60}: ?\S+\s\S")
_DI_ITALIANO = re.compile(r"\W*(?:\w+\W+)?(?:come )?si (?:scrive|dice|pronuncia)\b.{2,80}?\bo\b.{1,80}\?")   # «si scrive un po' o un pò?»


def un_conto(detto) -> bool:
    """«Dividi 100 euro tra me, Ines e Ugo, ma Ugo ha già messo 10»: i numeri ci sono tutti."""
    return isinstance(detto, str) and len(detto) < 400 and bool(_UN_CONTO.match(p := _pulito(detto)[0])) and not _TOGLI_COSE.match(p)


def si_capisce(detto) -> str:
    """"domanda", "parole", "testo" (ce l'ha dietro), "posto" (nel curriculum, nel menu) o "file" se basta a se stesso; "" se gli manca un pezzo."""
    if not isinstance(detto, str) or not detto.strip() or len(detto) > 200:
        return ""
    piano, _c_era = _pulito(detto)
    if _DI_ITALIANO.match(piano) or _A_JACK.fullmatch(piano):
        return "domanda"
    if _QUESTO_QUI_SOTTO.match(piano) and not _COL_SUO_FILE.search(detto):
        return "testo"
    if _RIMANDA.search(piano) or _DEL_LAVORO.search(piano):
        return ""
    if _COL_SUO_TESTO.match(piano) and not _COL_SUO_FILE.search(detto) and not _IN_UN_POSTO.search(piano):
        return "testo"
    if _COL_SUO_FILE.search(detto) and _AGGIUNGE_E_BASTA.match(_COL_SUO_FILE.sub(" ", piano)):
        return ""
    if _COL_SUO_FILE.search(detto):
        return "domanda" if _CHIEDE.match(piano) or piano.endswith("?") else "file"
    if _UN_CONTO.match(piano):
        return "" if _TOGLI_COSE.match(piano) else "domanda"
    if _IN_UN_DOCUMENTO.search(piano) and _ORDINA.search(piano) and len(piano.split()) > 4 and not _QUELLO_CHE_E_USCITO.search(piano):
        return "posto"
    if _UNA_CARTELLA.match(piano):
        return "file"
    if len(piano.split()) < 3 or not _di_che_parla(piano) and not ((_IN_UN_POSTO.search(piano) or _LI_DENTRO.search(piano)) and _CHIEDE.match(piano)):
        return ""
    if _CHIEDE.match(piano) or "?" in piano and len(piano.split("?")[0].split()) > 3:
        return "domanda"
    return "parole" if _A_PAROLE.match(piano) else ""


# «Dimmi come lo chiamo.»: e' una domanda anche senza il punto, e «il nome giusto è Gaeta» risponde a quella
_CHIEDEVA_SENZA_PUNTO = re.compile(r"\b(?:dimmi|dammi|scrivimi|indicami|mandami|fammi sapere|mi (?:serve|servono|manca|mancano|occorre|dici|dai)|ho bisogno (?:di|che)|aspetto (?:il|la|che|una|un)|resta da (?:sapere|decidere)|let me know|tell me|i need)\b")


# «Se ti serve altro, dimmi pure.», «fammi sapere se va bene»: una cortesia, non una domanda (ricontrollo dell'1/1/2027: «no» detto alla domanda dopo diventava la risposta a un lavoro gia' finito)
_CORTESIA = re.compile(r"(?i)\b(?:se|per) [^.!?\n]{1,80}?\b(?:dimmi|dimmelo|fammi sapere|fammelo sapere|scrivimi|chiedi|chiedimi|sono qui|let me know)(?: pure)?\s{0,3}(?=[.!\n]|$)|\b(?:dimmi|fammi sapere|let me know|scrivimi)(?: pure)? (?:se|if) (?:va|vanno|vuoi|volevi|preferisci|ti|serv\w+|c'e|c'è|e'|è|hai bisogno|posso|devo|you|it|there)(?!\w)[^.!?\n]*|\b(?:dimmi|chiedi) pure\b[^.!?\n]{0,40}")


def racconta(detto, di_jack="") -> bool:
    """«Ho mal di testa da stamattina», e Jack prima non aveva chiesto niente: comincia un discorso suo. Di quello che c'era prima non si tiene niente."""
    piano, _c_era = _pulito(detto)
    from . import dopo_la_domanda, vuole_fare   # solo qui
    di_jack = _CORTESIA.sub(" ", str(di_jack)[-4000:])
    return len(piano.split()) >= 4 and "?" not in str(di_jack)[-400:] and not _CHIEDEVA_SENZA_PUNTO.search(liscio(str(di_jack)[-400:])) and not dopo_la_domanda._chiedeva(str(di_jack)) and not _RIMANDA.search(piano) and bool(_di_che_parla(piano)) and not vuole_fare.fare(str(detto))


# Un lavoro nel browser o in un programma resta aperto: «c'e' il parcheggio?», «quanto costa la doppia?» chiedono ancora di quella pagina.
_ANCORA_LI = re.compile(r"(?i)https?://|www\.|\b(?:sit[oi]|online|internet|browser|chrome|web|prenot\w*|compr(?:[aoi]|are|ato|ami|iamo|ar\w{2,4})|acquist\w*|book\w*|gestionale|programma(?! (?:d[ie]l?|dell[ao']|dei|degli|per|con)\b)|finestra|schermo|cerca(?:mi)?|trova(?:mi)?|treni?|vol[oi]|hotel|albergh?i?\w*|film|cinema)\b")


# «Non ho capito», «in che senso?», «bello!» dopo un lavoro finito: vuole due parole, non che si rifaccia. «Non funziona» e «non lo vedo» si'.
_DUE_PAROLE = re.compile(r"\W*(?:(?:scusa|ma|ah|eh|mah|jack)\W+){0,2}(?:non (?:ho|ti ho) (?:capito|seguito)(?: (?:bene|niente|nulla))?|(?:in che|nel) senso|che (?:vuoi dire|vuol dire|significa)|cio?e'?|perche|come mai|spiegati(?: meglio)?|spiega(?:mi)? meglio|(?:ah )?(?:ho )?capito|"
                         r"(?:perfetto|ottimo)(?:\W+(?:mille|tante|infinite|davvero|molto|sei|stat[oa]|un|una|di|a|te|del|dell|per|l|tutto|cuore|vero|grande|amico|aiuto|brav\w+|gentil\w+|fort\w+|mitico|genio|jack|lavoro|cosi|va|bene|grazie|perfetto)){0,8}|"
                         r"bell\w+|che bello|wow|ottimo(?: lavoro)?|bravo|brava|fantastico|grande|ahah\w*|(?:ti )?(?:ringrazio|adoro)|buon\w* (?:notte|serata|giornata|lavoro)|buonanotte|ciao|a (?:domani|dopo|presto)|come stai|tutto bene)\W*")


# «Ho litigato con mia sorella», dopo «chi c'e' al banco? sta in turni.xlsx»: parla di se', e del foglio non gli serve piu' niente. «Ho sbagliato, era Conti» invece si'.
_CHE_POSTO = re.compile(r"\b(?:curriculum|cv|menu|diario|agenda|registro|contratto|verbale|ricettario|listino|rubrica|preventivo|fattura|inventario|bilancio|avviso|volantino|statuto|regolamento)\b")
_IN_GENERALE = re.compile(r"\W*(?:come (?:si \w+|faccio|posso|\w{3,}o (?:un|una|uno|un'|due|tre|il|la|i|le|lo|l')\b)|(?:\w+ ){1,6}mi (?:consigli|suggerisci)\b|(?:consigliami|suggeriscimi) (?:un|una|qualche|dei|delle)\b)")   # «come cito un libro?»: non il libro che ha letto il 3 gennaio
_NEI_SUOI = re.compile(r"\b(?:ne[il]|su[li]|sulla|dal|dai|tra i|fra i) (?:mi[oe]i? )?(?:document[oi]|desktop|scrivania|download|scaricati|computer|pc|file)\b|\b(?:file|foglio|cartella) \w{3,}")


_DI_TUTTI = re.compile(r" ?(?:prezzi |ufficiale |di oggi )?(?:nazionale|comunale|regionale|europe\w|pubblic\w|collettivo|unico|professionale|del commercio|dei lavoratori|delle imprese|dello stato|del comune|della serie|della regione|dell'unione)\b")
_SUO = re.compile(r"\b(?:mi[oa]|nostr[oa]|che (?:ho|abbiamo) (?:scritto|fatto|preparato|salvato)) (?:curriculum|cv|menu|diario|agenda|calendario|registro|contratto|verbale|ricettario|listino|rubrica|preventivo|fattura|inventario|bilancio|avviso|volantino|statuto|regolamento|programma)\b")
_IN_RETE = re.compile(r"(?i)https?://|www\.|\b(?:sit[oi]|online|internet|browser|chrome|web|rete|prenot\w*|acquist\w*|gestionale|finestra|schermo|cerca(?:mi)?|trova(?:mi)?)\b")   # «pranzo da mamma e poi cinema», scritto nel diario, non e' una ricerca


def su_un_file(sua, proprio=False) -> bool:
    """Quello che aveva chiesto stava in un file suo, e non in rete: il seguito non si cerca sul web. proprio: «il listino della Panda», «il contratto nazionale del commercio» non sono file suoi; conta solo un nome di file, o il posto."""
    sua = str(sua)[:1500]
    if proprio:
        return not _IN_RETE.search(sua) and bool(_COL_SUO_FILE.search(sua) or _NEI_SUOI.search(_piano(sua)) or _SUO.search(_piano(sua)) or any(not _DI_TUTTI.match(_piano(sua)[m.end():]) for m in _IN_UN_DOCUMENTO.finditer(_piano(sua))))   # «nel verbale chi doveva chiamare?»
    return not _IN_RETE.search(sua) and bool(_COL_SUO_FILE.search(sua) or _NEI_SUOI.search(_piano(sua)) or _IN_UN_DOCUMENTO.search(_piano(sua)) or _CHE_POSTO.search(_piano(sua)))


_SALUTA = re.compile(r"\W*(?:(?:ciao|salve|ehi|ehila|hey|hi|hello|buon ?(?:giorno|di|pomeriggio|anno|natale)|buona?sera|buon\w+|ben ?trovat\w|rieccomi|eccomi|a te|jack|come va|come stai|tutto bene)\W*){1,4}"
                     r"|\W*(?:grazie|ti ringrazio|thanks|thank you)(?:\W+(?:mille|tante|infinite|davvero|molto|sei|stat[oa]|un|una|di|a|te|del|dell|per|l|tutto|cuore|vero|grande|amico|aiuto|brav\w+|gentil\w+|fort\w+|mitico|genio|jack|lavoro|cosi|va|bene|grazie|perfetto|ciao|a presto)){0,8}\W*"
                     r"|\W*(?:ma )?(?:(?:che |che cosa |cosa )hai (?:fatto|cambiat\w|tolt\w|aggiunt\w|mess\w|cancellat\w|creat\w)|hai \w+(?:to|so) (?:qualcosa|altro|qualcos'altro|nient'altro|anche altro))\W*")
_DI_SE = re.compile(r"\W*(?:(?:oggi|ieri|stamattina|stasera|stanotte|adesso|ultimamente|in questi giorni|senti|sai|jack)\W+){0,2}(?:(?:ho|abbiamo) (?!sbagli|dimentic|scord|ripens|cambiat|det+o|vist|let+o|capit|dat+o|gia|anche|mes+o|aggiunt|corret|cor+et|trovat|apert|controllat)|mi (?:sento|fa male|hanno|ha)\b|sono (?:trist|stanc|preoccupat|arrabbiat|stres+at|nervos|content|felic|giu\b|sol[oa]\b|in ansia)"
                    r"|(?:(?:il|la|i|le) )?(?:mi[oae]|miei|nostr\w) (?:figli|mogli|marit|madr|mamm|padr|papa|sorell|fratell|capo|gatt|can[ei]\b|amic|non+[oai]|zi[oa]|suocer|compagn|fidanzat|vicin|computer|telefon|cellular|stampant|pc\b|wifi|tv\b|lavatric|caldai)\w* (?:\w+ )?(?:non|mi|e'?|ha|hanno|fa|fanno|si|sta|sono|piang|dorm|mang|russ|perd|continu)\b)")
_DOMANDA_SECCA = re.compile(r"\b(?:quant[oaie]|chi|quando|dove|a che ora|qual e'?|quale|how (?:much|many)|when|where|who)\b")


def nuovo(detto, prima) -> bool:
    """Parla d'altro, o chiede una cosa nuova a lavoro finito? prima: [(chi, testo)], in fila."""
    if not prima or not isinstance(detto, str):
        return False
    from . import dopo_la_domanda, vuole_fare   # solo qui: si appoggiano a estranei
    di_jack = next((str(t) for chi, t in reversed(prima) if chi != "user"), "")
    sua = next((str(t) for chi, t in reversed(prima) if chi == "user"), "")
    if _DUE_PAROLE.fullmatch(_piano(detto)):
        return bool(di_jack) and "?" not in di_jack[-300:] and (bool(vuole_fare.fare(sua[:1500])) or len(di_jack) < 300 and bool(_DOMANDA_SECCA.search(_piano(sua[:1500]))))   # «non ho capito» dopo «18 €» lo si spiega a parole; dopo un riassunto serve il documento
    if _SALUTA.fullmatch(_piano(detto)):
        return "?" not in di_jack[-300:]
    if not (come := si_capisce(detto)):
        return bool(_DI_SE.match(_piano(detto)) and (su_un_file(sua) or not _IN_RETE.search(sua[:1500]) and _ORDINA.search(_piano(sua[:1500]))) and racconta(detto, di_jack) and not _di_che_parla(_pulito(detto)[0]) & _di_che_parla(_piano(f"{sua[-1500:]} {di_jack[-1500:]}")))
    if _A_JACK.fullmatch(_pulito(detto)[0]) or come == "domanda" and _COL_SUO_FILE.search(detto):
        return True
    if come == "domanda" and _ANCORA_LI.search(sua[:1500]) and not su_un_file(sua):   # «in soci.xlsx quanti hanno pagato?»: il film del diario non c'entra
        return False
    piano, dopo_un_ok = _pulito(detto)
    if (come != "domanda" or dopo_un_ok) and di_jack and dopo_la_domanda._chiedeva(di_jack):   # risponde a Jack: «Quale nome metto?», «scrivi Bianchi»
        return False
    di_che = _di_che_parla(piano)
    if not di_che and _LI_DENTRO.search(piano):
        return bool(vuole_fare.fare(sua[:1500]))
    if come == "posto" and not any(x in _piano(f"{sua[-1500:]} {di_jack[-1500:]}") for x in _CHE_POSTO.findall(piano)) or _IN_GENERALE.match(piano):   # «nel curriculum togli la trattoria», dopo un lavoro sui soci
        return True
    if come in ("file", "testo") or not di_che & _di_che_parla(_piano(f"{sua[-1500:]} {di_jack[-1500:]}")):
        return True
    return come == "domanda" and bool(vuole_fare.fare(sua[:1500]))   # «aggiungi il sale alla lista», «che cosa c'e' nella lista?»: il sale c'e' gia'


_SOLO_FILE = ("pc_file", "pc_foglio", "calcola", "crea_")


def in_corso(history) -> bool:
    """Un lavoro nel browser o in un programma, nelle ultime tre richieste. «Consigliami un film» con una risposta a parole non lo e' (1/1/2027: il prezzo delle fotocopie usciva con «3 non l'ho trovato scritto»)."""
    ultimi = [m for m in history[-8:] if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)][-6:]
    for i, m in enumerate(ultimi):
        if m["role"] != "user" or not _ANCORA_LI.search(m["content"][:1500]):
            continue
        azioni = next((x.get("azioni") for x in ultimi[i + 1:i + 2] if x["role"] == "assistant"), None)
        if not isinstance(azioni, list) or any(not str(a).startswith(_SOLO_FILE) for a in azioni):   # le chat vecchie non le hanno: nel dubbio, com'era
            return True
    return False


def fuori_dal_pc(chiesto, history, aperto: bool | None = None) -> bool:
    """«Se compro 3 magliette a 12 euro l'una quanto spendo?» dopo un lavoro su un file: i messaggi corti ereditavano «si lavora sul PC», e con lui tutti i controlli dei file («36 non c'e' in quello che hai letto»)."""
    prima = [(str(m.get("role")), m["content"]) for m in history[-8:] if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)]
    return bool(prima) and si_capisce(chiesto) not in ("file", "posto") and nuovo(chiesto, prima) and not (in_corso(history) if aperto is None else aperto)
