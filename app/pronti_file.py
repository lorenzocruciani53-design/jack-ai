"""Tre lavori sui file che un'AI piccola sbaglia, e che il computer fa da solo in una chiamata (24/12/2026, lavori mai visti prima, con un'AI vera):

- «In lettera affitto.txt cambia 480 euro in 510»: ne ha fatto due zip, poi ha riscritto la lettera sul Desktop, e quella nei Documenti e' rimasta com'era. → «cambia_testo»
- «metti nel cestino i doppioni»: ha guardato i nomi, e ha buttato anche una foto unica che si chiamava «… (1)». → «cestina» con «doppioni»
- «una cartella per ogni anno»: ha messo le foto di tre anni nella stessa cartella, e ha detto fatto. → «sposta» con «per»

Qui, sul server, si riconosce la richiesta: pronte() da' la chiamata gia' scritta insieme alla domanda, sistema() la rimette giusta quando l'AI ne fa un'altra, manca() se ne accorge
quando sta per dire «fatto». Quello che non e' chiaro si lascia all'AI: qui non si indovina."""
from __future__ import annotations

import json
import re

from . import da_un_file, lavoro_pc, stesse_cartelle

_I = re.IGNORECASE


def _detto(chi: str) -> str:
    """Una delle due cose: fra virgolette, o fino alla parola che chiude."""
    return "(?:" + lavoro_pc._FRA_VIRGOLETTE.format(chi) + rf"|(?P<{chi}e>[^\s,;:!?«»\"“”„](?:[^,;:!?«»\"“”„\n]|(?<=\d)[,:](?=\d)){{0,80}}?))"


# ------------------------------------------------------------------ una parola dentro a un file
_NEL = r"(?:(?:in|nel|nello|nella|nell'|dal|del|dans|en|im|em|no|na|from|of)\s+(?:(?:the|il|lo|la|file|documento|mio|mia|my|dem|der|le|el|o|a)\s+){0,3}·\s{0,2},?\s{0,2}(?:(?:che|which)\s[^,·]{0,40},\s{0,2})?)"   # «·» = il nome del file
_STOP = (r"(?=\s*(?:[;!?\n]|[,:](?!\d)|\.(?:\s|$)|$|\s(?:dappertutto|ovunque|dovunque|in tutt[oaie]|(?:tutte le|ogni) volt[ae]|everywhere|throughout|all over|[üu]berall|partout|(?:en|por) todas partes|em todo lado|"
         r"e|ed|ma|poi|senza|lascia\w*|nel|nella|nello|nei|dentro|and|but|then|without|leav\w+|in the|und|aber|dann|ohne|im|et|mais|puis|sans|dans|y|pero|luego|sin|mas|"
         r"depois|sem|no|na)\b|\s?" + _NEL + "))")
# «La parola urgente», «il numero 480»; ma «il numero di telefono» e' come lo chiama lui: cercando «di telefono» un curriculum e' diventato «Numero 333 1234567: 328 5550101» (25/12/2026).
_LA_PAROLA = (r"(?:(?:la parola|la frase|la scritta|the words?|the phrase|the text)\s+(?!(?:di|d['’]|de[il]|dell\w*|su|sul\w*|in|nel\w*|che|con|of|in|on|at|that|with|iniziale|finale)\b)|"
              r"(?:il numero|l['’]importo|la cifra|the number|the amount)\s+(?=[€$£]?\s?\d))?")
# «cambia A in B», «sostituisci A con B», «al posto di A metti B», «da A a B». Il verbo dice quale parolina sta in mezzo.
_CAMBIA_IN = re.compile(r"\b(?:cambia(?:mi)?|modifica(?:mi)?|correggi(?:mi)?|trasforma|aggiorna|change|correct|update|[äa]nd(?:e?r|re)e?|modifie|corrige|muda|altera)\s+" + _NEL + "?" + _LA_PAROLA
                        + _detto("x") + r"\s+(?:in|con|a|to|into|with|zu|en|par|por|para|em)\s+" + _detto("y") + _STOP, _I)
_SOSTITUISCI_CON = re.compile(r"\b(?:sostituisci|rimpiazza|scambia|replace|substitute|ersetze?|tausche|remplace|reemplaza|sustituye|substitui|substitua|troca|troque)\s+" + _NEL + "?" + _LA_PAROLA
                              + _detto("x") + r"\s+(?:con|with|by|durch|gegen|par|por|pelo|pela)\s+" + _detto("y") + _STOP, _I)
_AL_POSTO = re.compile(r"\b(?:al posto di|invece di|dove (?:c['’]\s?[eè]|dice)(?: scritto)?|instead of|where it says|statt|anstelle von|[àa] la place de|au lieu de|en lugar de|em vez de)\s+" + _detto("x")
                       + r",?\s+(?:metti(?:ci)?|scrivi(?:ci)?|ci va|put|write|setze?|schreibe?|mets|[ée]cris|pon|escribe|p[õo]e|escreve)\s+" + _detto("y") + _STOP, _I)
# «Metti Russo al posto di Rossi»: prima quella nuova (25/12/2026).
_METTI_AL_POSTO = re.compile(r"\b(?:metti(?:ci)?|scrivi(?:ci)?|usa|inserisci|mettere|scrivere|put|write|use|setze?|schreibe?|mets|[ée]cris|pon|escribe|p[õo]e|escreve)\s+" + _NEL + "?" + _LA_PAROLA + _detto("y")
                             + r"\s+(?:al posto di|invece di(?!\s+(?-i:[a-zà-ù]{2,}[aei]r(?:e|[tmscv]i|l[aeio]|ne)\b))|instead of|in place of|statt|anstelle von|[àa] la place de|au lieu de|en lugar de|em vez de|no lugar de)\s+" + _LA_PAROLA + _detto("x") + _STOP, _I)
_DA_A = re.compile(r"\b(?:da|from|von|de)\s+(?P<xe>[€$£]?\s?\d[\w.,€$£%/:-]{0,20}(?: (?:euro|eur|dollari|€))?)\s+(?:a|to|auf|à|para)\s+(?P<ye>[€$£]?\s?\d[\w.,€$£%/:-]{0,20}?(?: (?:euro|eur|dollari|€))?)" + _STOP, _I)
_VERBO = re.compile(r"\b(?:cambi|modific|corregg|sostitu|rimpiazz|scambi|trasform|aggiorn|port[ai]\b|aument|abbass|change|correct|updat|replac|substitut|rais|lower|[äa]nder|ersetz|tausch|modif|corrig|remplac|reemplaz|sustitu|substitu|troc|troq|"
                    r"mud[ae]|alter)\w{0,10}", _I)
_IN_FILA = re.compile(r"\b(?:righ[ea]|pagin[ea]|numeri|colonn[ea]|cell[ea]|punti|capitoli|giorni|articoli|voci|rows?|lines?|pages?|columns?|cells?|numbers?|zeilen?|seiten?|spalten?|zahlen|lignes?|colonnes?|filas?|p[áa]ginas?|columnas?|linhas?|"
                      r"colunas?)\s*$", _I)   # «le righe da 1 a 10»
# Il nome, il formato, il colore, lo stile di un documento non sono parole scritte dentro.
_NON_DENTRO = re.compile(r"\b(?:nom[ei]|formato|estensione|cartella|color[ei]|carattere|caratteri|font|dimension\w+|grandezza|sfond[oi]|tema|layout|orientamento|margin[ei]|stile|grassetto|corsivo|sottolineat\w+|maiuscol\w+|minuscol\w+|rinomin\w+|"
                         r"lingua|names?|format|folder|colou?rs?|size|background|theme|style|bold|italics?|uppercase|lowercase|language|dateiname\w*|ordner|farbe|hintergrund|fett|sprache|nombres?|carpeta|idioma|fondo|estilo|noms?|dossier|"
                         r"couleur|fond|langue|pasta|cor|fundo|foto|fotografi[ae]|immagin[ei]|logo|figur[ae]|grafic[oi]|tono|photos?|pictures?|images?|tone|bild(?:er)?|imagen(?:es)?|ordine (?:de\w*|alfabetic\w+|cronologic\w+|crescente|decrescente)|"
                         r"(?:alphabetical|sort) order)\b", _I)
_UNA_LINGUA_O_UN_TIPO = re.compile(r"(?:pdf|docx?|xlsx?|pptx?|txt|png|jpe?g|odt|csv|word|excel|(?:italian|ingles|frances|spagnol|tedesc|portoghes|cines|giappones|russ|arab)[oie]|english|italian|french|spanish|german|portuguese|chinese|japanese|"
                                   r"englisch|deutsch|italienisch|anglais|fran[cç]ais|italien|allemand|ingl[ée]s|espa[nñ]ol|italiano|alem[áa]n|portugu[êe]s)", _I)
# «Cambia la data in 15 gennaio»: «la data» e' come la chiama lui, nel file c'e' scritto altro.
_DESCRITTA = re.compile(r"(?:(?:il|lo|la|i|gli|le|un|uno|una|the|an?|der|die|das|den|dem|eine?|el|los|las|les|une?|os?|as|mi[oa]|su[oa]|my|his|her|quest[oaei]|quell[oaei]|ogni|tutt[ieoa]|all|every)\s|l['’])", _I)
# «Cambia numero di telefono in 333 1234567», «cambia titolo in Relazione finale»: anche senza «il» e' il nome del dato.
_UN_DATO = re.compile(r"[€$£+(]{0,2}\s?\d|[^\s@]+@[^\s@]+$")
_UN_CAMPO = re.compile(r"(?:titolo|oggetto|destinatario|mittente|intestazione|firma|indirizzo|data|telefono|cellulare|numero|e-?mail|mail|stato|orario|title|subject|recipient|sender|signature|address|date|phone|status|titel|betreff|anschrift|"
                       r"datum|titre|objet|adresse|t[íi]tulo|asunto|direcci[óo]n|fecha|assunto|endere[çc]o)\b", _I)


def _in_una_lingua(trovato: re.Match, cerca: str, nuovo: str) -> bool:
    """«Cambia la lettera in inglese», «trasformala in pdf»: non sono parole da scrivere. Ma «Russo al posto di Rossi» si': e' un cognome (25/12/2026)."""
    if not _UNA_LINGUA_O_UN_TIPO.fullmatch(nuovo) or trovato.re in (_AL_POSTO, _METTI_AL_POSTO, _SOSTITUISCI_CON):
        return False
    return not (cerca[:1].isupper() and re.fullmatch(r"[A-Z][a-z]+[oie]", nuovo))


def _come_la_chiama(cerca: str, nuovo: str) -> bool:
    """«cerca» e' il nome di quello che c'e' da cambiare, non quello che c'e' scritto?"""
    return bool(_DESCRITTA.match(cerca)) or not re.search(r"\d", cerca) and "@" not in cerca and bool(_UN_DATO.match(nuovo)) or bool(_UN_CAMPO.match(cerca)) and cerca[:1].islower() and nuovo[:1].isupper()


_UNA_COPIA = re.compile(r"\b(?:salva\w*|esporta\w*|crea\w*|(?:una?|fa\w*|come) copia|save|export|copy|speicher\w*|kopie\w*|enregistr\w*|copie|gu[áa]rda\w*|c[óo]pia)\b", _I)
_TIPI = ("txt", "text", "md", "csv", "tsv", "log", "srt", "htm", "html", "docx", "pptx", "xlsx", "odt", "odp")

# ------------------------------------------------------------------ i doppioni, e una cartella per ogni anno
_FOTO, _VIDEO, _MUSICA = r"foto|fotografie|immagini|photos?|pictures|images|bilder|fotos|imágenes|imagens", r"video|filmati|videos|vídeos", r"musica|canzoni|brani|songs|music|musik|lieder|canciones|chansons|músicas"
_TUTTI = r"files?|documenti|documents?|dokumente|dateien|documentos|fichiers|archivos|arquivos|ficheiros|downloads?|scaricati|descargas|t[ée]l[ée]chargements|roba|contenuto"
_COSE = re.compile(rf"\b(?:(?P<foto>{_FOTO})|(?P<video>{_VIDEO})|(?P<musica>{_MUSICA})|(?P<pdf>pdf)|(?P<tutti>{_TUTTI}))\b", _I)
_DOPPI = re.compile(rf"\b(?:doppion[ei]|duplicat[oiae]|(?:{_FOTO}|{_VIDEO}|{_MUSICA}|{_TUTTI}|pdf|quell[ei])\s+(?:che (?:sono|ci sono)\s+)?(?:doppi[eo]?|uguali|identic(?:i|he)|ripetut[ei])|copie (?:identiche|uguali|doppie|in pi[uù])|"
                    r"duplicates?|duplicated|identical (?:files|photos|pictures)|doppelte\w{0,2}|duplikate|doublons?|en double|duplicad[oa]s?|repetid[ao]s?)\b", _I)
_BUTTA = re.compile(r"(?<!\w)(?P<no>(?:non|senza|mai|don['’]t|do not|not|without|nicht|ohne|sans|pas|sin|sem|no|não)\s+(?:\w+\s+)?)?(?:butt|cestin|elimin|cancell|togli|toglier|rimuov|lev[ai]|svuot|pulisci|pulir|puliz|delet|remov|trash|clean|l[öo]sch|"
                    r"entfern|supprim|efface|jet(?:te|er)|borr|quita|apag|remov|limp)\w{0,8}", _I)
_NON_FILE = re.compile(r"\b(?:righ[ea]|elenco|lista|tabella|foglio|contatt[oi]|rubrica|colonn[ea]|cell[ea]|event[oi]|calendario|playlist|mail|email|messagg[io]\w?|sched[ae]|rows?|lines?|list|table|sheet|contacts?|columns?|cells?|events?|calendar|"
                       r"messages?|tabs?|zeilen?|liste|tabelle|kontakte?|spalten?|lignes?|filas?|contactos?|tabla|linhas?|contatos?|tabela)\b", _I)

_CHE_PER = (r"(?P<per>ann[oi]|mes[ei]|giorn[oi]|tip[oi]|format[oi]|estension[ei]|iniziale|years?|months?|days?|types?|kinds?|formats?|extensions?|jahr|monat|tag|typ|dateityp|ann[ée]es?|mois|jours?|a[ñn]os?|mes(?:es)?|d[íi]as?|tipos?|m[êe]s|"
            r"meses)")
_UNA_PER = re.compile(r"\b(?:una (?:cartella|sottocartella)(?: diversa| separata| nuova)?|cartelle(?: diverse| separate)?|(?:a|an|one|separate|different) (?:sub)?folders?|folders|(?:ein(?:en)? |je )?ordner|un dossier|dossiers|una carpeta|carpetas|"
                      r"uma pasta|pastas)\s+(?:per|for|by|pro|f[üu]r|nach|par|pour|por|para)\s+(?:(?:ogni|ciascun\w*|each|every|jede[sn]?|chaque|cada)\s+)?" + _CHE_PER + r"\b", _I)
_DIVIDI = re.compile(r"\b(?:divid|separ|smist|raggrupp|riordin|organizz|sistem|suddivid|catalog|split|group|organi[sz]|sort|auf?teil|teil|sortier|ordne|tri[ea]|class|regroup|agrup|organiz|orden)(?!\w{0,6}(?:at[aeio]|is[aeio]|it[aeio])\b)\w{0,8}\b"
                     r"(?P<cosa>[^.;:!?\n]{0,80}?)\b(?:per|by|nach|par|por)\s+" + _CHE_PER + r"\b", _I)
_IN_CARTELLE = re.compile(r"\bcartell|\bsottocartell|\bfolder|\bordner\b|\bdossier|\bcarpeta|\bpastas?\b", _I)
_METTE = re.compile(r"\b(?:mett|spost|copi|copy|kopier|divid|separ|smist|raggrupp|riordin|ordin|organizz|sistem|suddivid|catalog|raccogli|archivi|move|put|split|group|organi[sz]|sort|tidy|verschieb|sortier|teil|ordne|leg(?:e|en)?\b|mets|mettre|d[ée]plac|tri[ea]|class|"
                    r"rang|regroup|muev|mover|pon|agrup|orden|coloc|separ|mov[ae]|arrum)\w{0,8}", _I)
_DA_CREARE_VUOTE = re.compile(r"\bdell['’]anno|\bof the year\b|\bdes jahres\b|\bde l['’]ann[ée]e\b|\bdel a[ñn]o\b|\bdo ano\b|\bvuot[aeo]|\bempty\b|\bleere|\bvides?\b|\bvac[íi]a|\bvazia|\b(?:da|dal|from|von|de|depuis|desde)\s+(?:gennaio|january|januar|"
                              r"janvier|enero|janeiro|(?:19|20)\d\d)\s+(?:a|al|to|bis|[àa]|até|hasta)\b", _I)
_A_MODO_SUO = re.compile(r":\s*[^.!?\n]{0,200}\b(?:in|nel|nella|nei|nelle|su|sul|into|to|on|nach|dans|en|em)\s", _I)   # «per tipo: i PDF nei Documenti e le foto in Immagini»
_PER = {"ann": "anno", "yea": "anno", "jah": "anno", "año": "anno", "ano": "anno", "mes": "mese", "mês": "mese", "mon": "mese", "moi": "mese", "gio": "giorno", "day": "giorno", "tag": "giorno", "jou": "giorno", "día": "giorno",
        "dia": "giorno", "tip": "tipo", "typ": "tipo", "dat": "tipo", "kin": "tipo", "for": "formato", "est": "formato", "ext": "formato", "ini": "iniziale"}


def vuole_togliere(chiesto) -> bool:
    """«Togli la parola urgente dappertutto»: li' la parola nuova e' vuota apposta."""
    return any(not m["no"] for m in _BUTTA.finditer(_testo(chiesto)))


def _testo(chiesto) -> str:
    return " ".join(chiesto[:3000].split()) if isinstance(chiesto, str) else ""


def _uno(m: re.Match, chi: str) -> tuple[str, bool]:
    """-> (le parole, erano fra virgolette?)"""
    return next(((m.group(chi + c).strip(" .'’"), c != "e") for c in "abcde" if chi + c in m.re.groupindex and m.group(chi + c)), ("", False))


# «… tranne nella firma», «solo nella prima riga», «nel titolo cambia…», «e viceversa»: non dappertutto. Quelle parole finivano dentro al testo («Luca Russo tranne»), e la firma cambiava lo stesso (25/12/2026).
_NON_OVUNQUE = re.compile(
    r"(?i:\b(?:tranne|eccetto|fuorch[eé]|esclus[oaie]|a parte|una volta sola|viceversa|except(?:ing)?|apart from|vice ?versa|au[ßs]er|nur|sauf|seulement|uniquement|excepto|exceto|somente|apenas|solamente|ma non (?:ne[il]|nell\w*|in|dove|quell\w*|sul\w*|al|l)|"
    r"lascia(?:re|ndo|te)?\s+(?:stare\s+|cos[iì]\s+)?(?!(?:stare|cos[iì]|tutto|tutt[ie]|il resto|gli altr|le altr|altro|com|la formattaz|l['’]altr)\b|(?:gli|le) altr)(?:[«\"“]|\w+)|but not (?:in|on|at|the|where)|(?:la |l['’])(?:prima|seconda|terza|ultima) volta|(?:the )?(?:first|second|last) (?:time|occurrence))\b)|\bsalvo\b(?= (?:che|ne[il]|nell|quell|dove|il|la|i|le|per)\b)|"
    r"(?<!ambia )(?<!ostituisci )(?<!odifica )(?<!orreggi )(?<!etti )(?i:\b(?:solo|soltanto|solamente|unicamente|s[oó]lo|only)\b)(?! (?:la parola|quella parola|quelle parole|quello|questo|this|that|the word))|"
    r"(?i:\b(?:ne[il]|nell[aoe]|nell['’]|in|in the|al|alla)\s{0,3}(?:(?:prim|second|terz|quart|quint|ultim)[oa]|stess[oa]|first|second|third|last)?\s{0,3}(?:rig[ao]|fras[ei]|paragraf[oi]|titolo|firma|intestazione|oggetto|articolo \d+|punto \d+|capitolo \d+|colonna|"
    r"sezione|first line|line \d+|last line|title|heading|header|signature|subject|paragraph|section)\b)")
_NEGATO = re.compile(r"\b(?:non|senza|don['’]?t|do not|never|nicht|no)\s+(?:(?:devi|dovevi|deve|voglio|volevo|vorrei|bisogna|serve|serviva|va|vanno|to|want|you)\s+){0,2}$", _I)   # «ho sbagliato: non devi mettere Russo al posto di Rossi»
_COME_SI_FA = re.compile(r"\b(?:come (?:si fa|faccio|posso|potrei|devo fare)|che succede se|cosa succede se|how (?:do|can|would) i|what happens if)\b", _I)   # vuole sapere come, non che lo faccia Jack
_SOLO_QUELLA = re.compile(r"\b(cambia(?:mi)?|modifica|correggi|sostituisci|rimpiazza|metti|change|replace)\s+(?:solo|soltanto|solamente|unicamente|only|just)\b", _I)   # «cambia solo Rossi in Russo»: solo quella parola, dappertutto
_TRA_VIRGOLETTE = re.compile(r"«[^»\n]{0,200}»|\"[^\"\n]{0,200}\"|“[^”\n]{0,200}”|„[^“\n]{0,200}“")
_PRIMA_DEL_LIMITE = re.compile(r"(?i)(?<!\s)\s{1,4}+(?:tranne|eccetto|salvo|fuorch[eé]|esclus[oaie]|solo|soltanto|solamente|a parte|except|only|au[ßs]er|nur|sauf|seulement|excepto|s[oó]lo|exceto|somente|apenas|(?:la |l['’])(?:prima|seconda|terza|ultima) volta|nella|nel|nell|in)\b.*$")
_ANCHE = re.compile(r"^\s{0,3}(?:,\s{0,3}(?:e|ed|and)?|(?:e|ed|and|und|et|y|poi)\b)\s{0,3}(?:poi\s{1,3}|anche\s{1,3}|then\s{1,3}|also\s{1,3}|cambia\s{1,3}|sostituisci\s{1,3}|change\s{1,3}|replace\s{1,3})?(?!(?:salv|spost|mett|copi|stamp|mand|invi|crea|chiud|apr|fa[imt]|tog|lasci|aggiung|save|print|send|"
                    r"close|open|move|copy|make|put|keep|leave|convert|trasform|traduc)\w*\s)" + _LA_PAROLA + _detto("x") + r"\s{1,3}(?:in|con|to|into|with|durch|zu|en|par|por|para|em)\s{1,3}" + _detto("y") + _STOP, _I)
_ANCHE_AL_POSTO = re.compile(r"^\s{0,3}(?:,\s{0,3}(?:e|ed|and)?|(?:e|ed|and|und|et|y|poi)\b)\s{0,3}(?:poi\s{1,3}|anche\s{1,3}|then\s{1,3}|also\s{1,3}|metti\s{1,3}|put\s{1,3})?" + _LA_PAROLA + _detto("y") + r"\s{1,3}(?:al posto di|invece di|instead of|in place of|statt|[àa] la place de|au lieu de|en lugar de|"
                             r"em vez de|no lugar de)\s{1,3}" + _LA_PAROLA + _detto("x") + _STOP, _I)


def limite(testo: str) -> str:
    """Le parole con cui dice che non va cambiata dappertutto: «tranne nella firma». "" = dappertutto. Fra virgolette non conta: li' e' testo da cambiare."""
    m = _NON_OVUNQUE.search(_TRA_VIRGOLETTE.sub(lambda v: "·" * len(v[0]), testo))
    return re.split(r"[.;!?\n·]|\s(?:cambia|sostituisci|modifica|correggi|metti|change|replace)\b|\sdi\s·", testo[m.start():])[0].strip()[:80] if m else ""


def solo_li(stato: dict, chiesto, cerca) -> str:
    """Sta per cambiare la parola dappertutto nel testo aperto, e l'utente ha detto «tranne nella firma». Una volta sola."""
    testo = _testo(chiesto)
    if "limite" in stato.setdefault("pronti_file", []) or len(str(cerca or "").split()) > 1 or not (solo := limite(testo)) or not (_AL_POSTO.search(testo) or _METTI_AL_POSTO.search(testo) or _VERBO.search(testo)):
        return ""
    stato["pronti_file"].append("limite")
    return (f"NON CAMBIATO: cosi' «{cerca}» cambia dappertutto, e l'utente ha detto «{solo}». Leggi il testo con pc_finestra_leggi (o pc_elementi), poi ripeti una volta per ogni punto da cambiare: in «al_posto_di» "
            "la frase intera, in «testo» la stessa frase con la parola nuova.")


def _altri_cambi(testo: str, da: re.Match) -> list[tuple[str, str]]:
    """«cambia Rossi in Russo e Bianchi in Neri»: anche il secondo (e il terzo). Il primo da solo passava per tutto (25/12/2026)."""
    fuori, resto = [], testo[da.end():]
    while len(fuori) < 8 and (m := (_ANCHE_AL_POSTO if da.re in (_METTI_AL_POSTO, _AL_POSTO) else _ANCHE).match(resto)):
        (cerca, fra), (nuovo, _f) = _uno(m, "x"), _uno(m, "y")
        if not cerca or not nuovo or "·" in cerca + nuovo or not fra and (_NON_DENTRO.search(m[0]) or _UNA_LINGUA_O_UN_TIPO.fullmatch(nuovo) and not cerca[:1].isupper() or _come_la_chiama(cerca, nuovo)):
            break
        fuori.append((cerca, nuovo))
        resto = resto[m.end():]
    return fuori


def cambio(chiesto) -> dict | None:
    """{"file": dove, "nome", "cerca": com'e' adesso, "testo": come deve diventare, "resto": che altro ha chiesto, "limite": dove non va cambiata, "anche": gli altri cambi}. «cerca» e «testo»
    vuoti = il file si sa, le parole le trova l'AI. None = non e' questo."""
    testo = _SOLO_QUELLA.sub(r"\1 ", _testo(chiesto))
    if not testo or lavoro_pc.da_aggiungere(testo) or lavoro_pc._INDIRIZZO.search(testo):
        return None
    detti = {x[0].lower(): x for x in da_un_file.nomi(testo)}
    if len(detti) != 1:
        return None
    nome, sicuro, inizio, fine = next(iter(detti.values()))
    if nome.rsplit(".", 1)[-1].lower() not in _TIPI:
        return None
    senza = testo[:inizio] + "·" + testo[fine:]   # «cambia in lettera.txt 480 in 510»: il nome del file non e' una delle due cose
    trovato = _AL_POSTO.search(senza) or _METTI_AL_POSTO.search(senza)
    if not trovato and _VERBO.search(senza):
        trovato = _SOSTITUISCI_CON.search(senza) or _CAMBIA_IN.search(senza)
        if numeri := _DA_A.search(senza):   # «cambia il canone da 480 a 510 euro»: i due numeri dicono di piu' di «il canone»
            prima = re.split(r"[.!?;,]\s", senza[:numeri.start()])[-1]
            trovato = None if _IN_FILA.search(prima) or _NON_DENTRO.search(prima) else numeri
    if not trovato or _NEGATO.search(senza[:trovato.start()]) or _COME_SI_FA.search(testo):
        return None
    (cerca, fra), (nuovo, _f) = _uno(trovato, "x"), _uno(trovato, "y")
    if not nuovo or "·" in nuovo or _in_una_lingua(trovato, cerca, nuovo) or not fra and _NON_DENTRO.search(trovato[0]):
        return None
    resto = senza[:trovato.start()] + " " + senza[trovato.end():]
    if _UNA_COPIA.search(_E_SALVA.sub(" ", resto)):   # «… e salvala sul desktop»: ne vuole un'altra, questa resta com'e'
        return None
    if not cerca or "·" in cerca or not fra and _come_la_chiama(cerca, nuovo):
        cerca = ""
    dove, solo = "" if re.search(r"[\\/]", nome) else da_un_file._dove_sta(testo, inizio, fine), limite(senza)
    if solo:   # «Russo tranne»: la parola nuova e' «Russo»
        cerca, nuovo = (_PRIMA_DEL_LIMITE.sub("", x) if limite(f" {x} ") or _PRIMA_DEL_LIMITE.search(x) and not fra else x for x in (cerca, nuovo))
    return {"file": (f"{dove}/{nome}" if dove else nome) if sicuro else (f"{dove}/*{nome}" if dove else f"*{nome}"), "nome": re.split(r"[\\/]", nome)[-1], "cerca": cerca, "testo": nuovo if cerca or _UN_DATO.match(nuovo) else "", "resto": resto,
            "limite": solo, "anche": [] if solo else _altri_cambi(senza, trovato)}


_E_POI_BASTA = r"(?=\s{0,3}(?:[.,;!?]|$)|\s{1,3}(?:e|ed|poi|and|then)\s{1,3}(?:poi\s)?(?:chiud|esc[io]|dimmi|fammi|avvis|stamp|mostr|close|exit|quit|tell|print|show|let\sme))"   # «salva e chiudi»
_E_SALVA = re.compile(rf"\bsalva(?:l[oaie]|re|ndol[oaie])?(?: (?:il file|tutto|le modifiche|cos[iì]))?{_E_POI_BASTA}|\bsave(?: (?:it|the file|the changes))?{_E_POI_BASTA}", _I)   # «… e salva», senza dire dove ne' come: e' quel file, non una copia
VUOLE_SALVARE = re.compile(r"(?<!non )(?<!senza )(?<!not )\b(?:salva(?:l[oaie]|re|ndol[oaie])?|registra(?:l[oa])|save|speicher\w*|enregistr\w*|gu[áa]rdal[oa]|guarda los cambios|salve)\b", _I)
_SUL_TESTO_APERTO = re.compile(r"\b(?:blocco note|blocco appunti|notepad\w*|text ?edit\w*|editor|gedit|kate|mousepad|testo aperto|testo che ho (?:aperto|davanti)|(?:ho|c['’]e'|c['’]è) (?:gi[aà] )?(?:aperto|davanti)|(?:finestra|file|testo|documento|"
                               r"lista|elenco|lettera|nota) apert[oa]|in quest[oa] (?:testo|finestra|lista|elenco|lettera|nota)|open (?:file|window|text|note)|have open|ge[öo]ffnet\w*|ouvert\w*|abiert\w*|abert\w*)\b", _I)


def nel_testo_aperto(chiesto, aperte=()) -> str:
    """«Nel blocco note ho aperto la lista: metti Russo al posto di Rossi dappertutto e salva»: la chiamata gia' scritta, se quella finestra c'e' ed e' una sola. "" = non e' questo (25/12/2026)."""
    from . import programmi
    testo = _SOLO_QUELLA.sub(r"\1 ", _testo(chiesto))
    if not testo or not _SUL_TESTO_APERTO.search(testo) or da_un_file.nomi(testo) or lavoro_pc._INDIRIZZO.search(testo):
        return ""
    trovato = _AL_POSTO.search(testo) or _METTI_AL_POSTO.search(testo) or _VERBO.search(testo) and (_SOSTITUISCI_CON.search(testo) or _CAMBIA_IN.search(testo))
    if not trovato or _NEGATO.search(testo[:trovato.start()]) or _COME_SI_FA.search(testo):
        return ""
    (cerca, fra), (nuovo, _f) = _uno(trovato, "x"), _uno(trovato, "y")
    if not cerca or not nuovo or _in_una_lingua(trovato, cerca, nuovo) or not fra and (_NON_DENTRO.search(trovato[0]) or _come_la_chiama(cerca, nuovo)):
        return ""
    cerca, nuovo = cerca.strip(" .,;:"), nuovo.strip(" .,;:")
    finestre = [str(f).lstrip("» ").strip() for f in aperte or ()]
    note = [f for f in finestre if programmi.genere(re.split(r"\s+[-–—|·•]\s+", f)[-1]) == "blocco note" or re.search(r"(?i)\b(?:notepad|text ?edit(?:or)?|editor di testo|gedit|kate|mousepad)\b", f)]
    if len(note) > 1:   # due aperte: quella che ha nominato
        parole = {p for p in re.findall(r"[^\W\d_]{4,}", testo.lower())} - {"blocco", "note", "notepad", "editor"}
        quante = [sum(p in f.lower() for p in parole) for f in note]
        note = [f for f, n in zip(note, quante) if n and n == max(quante)]
    if len(note) != 1 or not cerca or not nuovo or cerca == nuovo:
        return ""
    a = {"finestra": note[0].lstrip("*• "), "al_posto_di": cerca, "testo": nuovo, **({"salva": True} if VUOLE_SALVARE.search(testo) else {})}
    if solo := limite(testo):
        cerca, nuovo = _PRIMA_DEL_LIMITE.sub("", cerca), _PRIMA_DEL_LIMITE.sub("", nuovo)
        a |= {"al_posto_di": f"la frase intera dove c'e' {cerca}", "testo": f"la stessa frase con {nuovo}"}
        return (f"l'utente ha detto «{solo}», quindi non dappertutto: 1. leggi il testo con pc_finestra_leggi (o pc_elementi); 2. pc_scrivi_testo con {json.dumps(a, ensure_ascii=False)}, una chiamata per ogni punto da "
                "cambiare. Con la parola da sola in «al_posto_di» cambierebbe dappertutto.")
    if altri := _altri_cambi(testo, trovato):
        salva = a.pop("salva", False)
        fila = [a, *({**a, "al_posto_di": x, "testo": y} for x, y in altri)]
        fila[-1] = {**fila[-1], **({"salva": True} if salva else {})}
        return "si fa con pc_scrivi_testo, una chiamata per ogni cambio: " + "; poi ".join(json.dumps(x, ensure_ascii=False) for x in fila) + ". Non usare i file: la finestra resterebbe com'era."
    return (f"si fa con una chiamata: pc_scrivi_testo con {json.dumps(a, ensure_ascii=False)}. Le cambia tutte lui nel testo aperto, solo la parola intera, e rilegge; non usare i file: la finestra "
            "resterebbe com'era.")


_NOME = r"(?:«([^»\n]{1,60})»|\"([^\"\n]{1,60})\"|“([^”\n]{1,60})”|([A-ZÀ-Þ0-9][\w'’-]*(?:\s+(?:[a-zà-ÿ]{2,14}(?=\s+(?:de[il]|dell[aeo]|ne[il]|nell[aeo]|su[il]|in|e|ci|c['’]))|[A-ZÀ-Þ0-9][\w'’-]*)){0,3}))"
_CARTELLA_DETTA = re.compile(r"\b(?i:cartella|sottocartella|folder|ordner|carpeta|dossier|pasta)\s+(?:(?i:(?:condivisa|nuova|mia|shared)\s+)?(?i:(?:che (?:ho chiamato|si chiama|abbiamo chiamato)|chiamata|di nome|called|named)\s+)?)?" + _NOME)
_CARTELLA_PRIMA = re.compile(r"\b((?:[A-Z][\w'’-]*\s+){1,4})(?i:folder|ordner)\b")   # «my Vacation folder»
_CARTELLA_MINUSCOLA = re.compile(r"\b(?i:cartella|sottocartella|carpeta|dossier|pasta)\s+(?!(?:per|di|de[il]?|dell\w*|da|dal\w*|in|su|sul\w*|nel\w*|con|che|e|o|ed|dove|nuova|diversa|separata|unica|sola|c['’]|ci|qui|para|por|pour|par|del|en|sur|dans|na|no|em)\b)"
                                 r"([a-zà-ÿ]\w*)|\b(?!(?:the|my|a|an|this|that|each|every|one|new|same|separate|different|sub)\b)([a-z]\w*)\s+(?i:folder)\b")


def _cartella(chiesto: str) -> str:
    """La cartella di cui parla, se e' una sola: «nella cartella Vacanze delle Immagini» → «Immagini/Vacanze». "" = non e' chiaro: la scrive l'AI."""
    sua = _CARTELLA_DETTA.search(chiesto) or _CARTELLA_PRIMA.search(chiesto)
    fuori = chiesto if not sua else chiesto[:sua.start()] + " · " + chiesto[sua.end():]
    note = {n for n, come in lavoro_pc._CARTELLE if re.search(rf"\b(?:{come})\b", fuori, _I)}
    nome = next((g for g in sua.groups() if g), "").strip() if sua else ""
    if nome and (conosciuta := next((n for n, come in lavoro_pc._CARTELLE if re.fullmatch(come, nome, _I)), "")):
        return conosciuta
    if len(note) > 1 or not nome and (m := _CARTELLA_MINUSCOLA.search(fuori)) and not any(re.fullmatch(come, m[1] or m[2], _I) for _n, come in lavoro_pc._CARTELLE):
        return ""
    return "/".join(x for x in (next(iter(note), ""), nome) if x)


def _quali(testo: str) -> list[str] | None:
    """Di che file parla: ["foto"], [] = tutti quelli che ci sono, None = non lo dice."""
    detti = {next(k for k, v in m.groupdict().items() if v) for m in _COSE.finditer(re.sub(r"\b(?i:dell[ae]|nell[ae]|sull[ae]|in|the|my|cartella)\s+(?:Immagini|Pictures|Musica|Music|Video|Videos)\b", " · ", testo))}
    precisi = detti - {"tutti"}
    return sorted(precisi) if len(precisi) == 1 else [] if detti else None


def _dove_i_gruppi(testo: str) -> re.Match | None:
    return _UNA_PER.search(testo) or _DIVIDI.search(testo)


_POI = re.compile(r"[.;!?]\s{1,4}|,?(?<!\s)\s{1,4}+(?:e(?:d)?\s+)?(?:poi|dopo|quindi|infine|inoltre|anche|then|after that|also|danach|dann|auch|puis|ensuite|aussi|luego|despu[ée]s|tambi[ée]n|depois|tamb[ée]m)\s+(?:anche\s+)?|,?(?<!\s)\s{1,4}+(?:ed?|and|und|et|y)\s+"
                  r"(?=(?:copi|spost|mett|butt|cestin|elimin|cancell|togli|rinomin|stamp|comprim|salv|copy|move|put|delet|remov|renam|print|zip|save|kopier|verschieb|l[öo]sch|supprim|d[ée]plac|muev|borr|apag)\w*)", _I)
_COME_SI_DICE = (("jpg jpeg png heic heif gif webp bmp tif tiff raw cr2 nef dng", _FOTO), ("mp4 mov avi mkv m4v wmv 3gp webm", _VIDEO), ("mp3 wav flac m4a aac ogg wma", _MUSICA), ("pdf", "pdf"),
                 ("doc docx odt rtf", r"word|documenti|documents?|dokumente|documentos|lettere"), ("xls xlsx ods csv", r"excel|fogli\w*|tabelle|spreadsheets?"), ("ppt pptx odp", r"powerpoint|presentazion\w+|presentations?"),
                 ("txt md", r"testi|note|appunti|txt|text files?"), ("zip rar 7z", r"zip|archivi|archives?"), ("exe msi dmg pkg deb", r"programm\w+|installa\w+|install\w*|setup|exe"))


def _pezzi(testo: str) -> list[str]:
    """Le cose dette una dopo l'altra: «elimina le foto doppie nelle Immagini», «butta la cartella Temp del desktop»."""
    fuori, da = [], 0
    for m in _POI.finditer(testo):
        fuori.append(testo[da:m.start()])
        da = m.end()
    return [*fuori, testo[da:]]


def _suo(testo: str, qui: re.Match) -> int:
    """In quale pezzo sta «qui»."""
    return sum(1 for m in _POI.finditer(testo) if m.end() <= qui.start())


def _altro_lavoro(testo: str, qui: re.Match | None, a: dict) -> bool:
    """La chiamata serve a un'altra cosa detta nella stessa richiesta? «Elimina le foto doppie nelle Immagini, e poi butta la cartella Temp del desktop»: «Temp» sta nel secondo pezzo, e anche lei diventava
    «doppioni»; «… poi sposta i PDF nei Documenti»: finivano divisi per anno anche i PDF (25/12/2026). A pari merito, e' il lavoro di cui si occupa questo file."""
    pezzi = _pezzi(testo)
    if len(pezzi) < 2 or not qui:
        return False
    file = [str(x) for x in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]
    cerca = [(2, r"(?<!\w)" + re.escape(n) + r"(?!\w)") for f in file for n in [re.split(r"[\\/]", f.strip().strip("*"))[-1].strip(" *.")] if len(n) > 2]
    tipi = {f.rsplit(".", 1)[-1].lower().strip(" *") for f in file if "." in f}
    cerca += [(2, rf"\b(?:{come})\b") for quali, come in _COME_SI_DICE if tipi & set(quali.split())]
    for dove in (a.get("cartella"), a.get("in")):
        ultima = next((x.strip() for x in reversed(re.split(r"[\\/]", str(dove or ""))) if x.strip()), "")
        if ultima and not _UN_GRUPPO.fullmatch(ultima) or any(re.fullmatch(come, ultima, _I) for _n, come in lavoro_pc._CARTELLE):
            cerca.append((1, next((rf"\b(?:{come})\b" for _n, come in lavoro_pc._CARTELLE if re.fullmatch(come, ultima, _I)), r"(?<!\w)" + re.escape(ultima) + r"(?!\w)")))
    voti = [sum(quanto for quanto, come in cerca if re.search(come, p, _I)) for p in pezzi]
    return max(voti) > voti[_suo(testo, qui)]


def gruppi(chiesto) -> dict | None:
    """{"per": "anno", "cartella": "Immagini/Da ordinare", "file": ["foto"]}: ogni file nella cartella del suo anno. None = non l'ha chiesto, o vuole altro (dodici cartelle vuote, una tabella divisa per mese)."""
    testo = _testo(chiesto)
    qui = _dove_i_gruppi(testo)
    pezzo = _pezzi(testo)[_suo(testo, qui)] if qui else testo   # «dividi le foto…, poi sposta i PDF…»: da dividere sono le foto
    quali = _quali(pezzo) if _quali(pezzo) is not None else _quali(testo)
    m = _UNA_PER.search(testo)
    if m and not (_METTE.search(testo) and (quali is not None or re.search(r"(?i)\b(?:mett|spost|divid|smist|separ)i?l[ei]\b", testo)) and not _DA_CREARE_VUOTE.search(testo)):
        m = None
    if not m and (m := _DIVIDI.search(testo)) and not (_IN_CARTELLE.search(testo) or _COSE.search(m["cosa"])):
        m = None
    if not m or lavoro_pc._RINOMINA.search(testo) or lavoro_pc._ZIP.search(testo) or da_un_file.nomi(testo) or _A_MODO_SUO.search(testo, m.end()) or not (per := _PER.get(m["per"].lower()[:3])):
        return None
    g = {"per": per, "cartella": _cartella(pezzo) or _cartella(testo), "file": quali}
    return {**g, "azione": "copia"} if re.match(r"(?:copi|copy|kopier)", next((v[0] for v in _METTE.finditer(pezzo)), ""), _I) else g   # «copia le foto sulla chiavetta, una cartella per anno»: dov'erano restano


_SI_CHIAMA_DOPPIONI = re.compile(r"\b(?:cartell[ae]|sottocartell[ae]|folder|ordner|carpeta|dossier|pasta)\s+(?:(?:chiamat[ae]|di nome|called|named|con i|con le|dei|delle|coi|di|the)\s+)?[«\"“']?"
                                 r"(?:(?!(?:i|le|gli|tutt[ie]|the|all|die|les|los|las|os|as|e|che|con|ci|sono|senza)\s)[\w'’-]+\s+)?(?:" + _DOPPI.pattern + r"|\bcopie\b)[»\"”']?|(?:" + _DOPPI.pattern + r"|\bcop(?:ie|ies)\b)[»\"”']?\s+(?:folder|ordner)\b", _I)


def _dove_i_doppi(testo: str) -> re.Match | None:
    """Dove parla dei file doppi. «Butta la cartella Doppioni» non ne parla: quella e' una cartella (25/12/2026)."""
    nomi = [m.span() for m in _SI_CHIAMA_DOPPIONI.finditer(testo)]
    return next((m for m in _DOPPI.finditer(testo) if not any(a <= m.start() < b for a, b in nomi)), None)


# «Mettili in una cartella Da buttare»: la parola e' il nome della cartella, e non un ordine. Con «butta» finivano nel Cestino (1/1/2027)
_IN_QUELLA_DA_BUTTARE = re.compile(r"\b(?:in|dentro|nella|nelle|into) (?:\w+ ){0,2}(?:cartell[ae]|sottocartell[ae]|folder)(?: nuova| a parte)?(?: (?:chiamata|che si chiama|di nome|called|named))? [«\"“']?(?:da |delle cose da |roba da |to )(?:buttar\w*|eliminar\w*|cancellar\w*|toglier\w*|cestinar\w*|delete|trash|remove)\b", _I)


def doppi(chiesto) -> dict | None:
    """{"cartella": …}: vuole buttare i file doppi. None = no, o vuole solo sapere quali sono, o sono le righe di una tabella."""
    testo = _IN_QUELLA_DA_BUTTARE.sub(" da parte ", _testo(chiesto))
    if not _dove_i_doppi(testo) or not any(not m["no"] for m in _BUTTA.finditer(testo)) or _NON_FILE.search(testo) or da_un_file.nomi(testo) or not (_COSE.search(testo) or _IN_CARTELLE.search(testo)):
        return None
    return {"cartella": _cartella(_pezzi(testo)[_suo(testo, _dove_i_doppi(testo))]) or _cartella(testo)}


DA_VERSIONE = 28   # pc_strumenti.VERSIONE: «doppioni» con «in»
_DA_PARTE = re.compile(r"\b(?:met+i|met+er|spost|raccogl|sposter|tien|lasci|move|put)\w*\b[^.;!?\n]{0,40}?\b(?:in|dentro|nella|into|in the) (?:una |un'|la |a |the )?(?:nuova |altra |new )?(?:cartella|sottocartella|folder)(?: nuova| a parte)? (?:(?:chiamata|che si chiama|di nome|dal nome|called|named) )?[«\"“']?"
                       r"(?P<nome>(?:(?<=[«\"“'])|(?!(?:sul|sulla|nel|nella|nei|di|dei|a|da(?! (?:buttar|eliminar|cancellar|controllar|guardar|rivedere|toglier)\w*)|che|con|dove|per|on|in)\b))[^\W_][\w'’ -]{0,40}?)[»\"”']?(?=\s+(?:sul|sulla|nel|nella|nei|dentro|che|così|cosi|perch[ée]|e|ma|poi|on|in|so)\b|[.,;:!?]|$)(?:\s+(?:sul|sulla|nel|nella|nei|on the|in the|on my|in my)\s+(?:mi[oe]i?\s+)?(?P<dove>\w+))?", _I)
_A_FONDO = re.compile(r"\bsottocartell|\bsparsi\b|\b(?:nelle|dentro (?:al)?le|in tutte le|in) cartelle\b|\bdappertutto\b|\bovunque\b|\bsubfolders?\b|\beverywhere\b", _I)


def da_parte(chiesto) -> dict | None:
    """«Le copie in più non cancellarle, mettile in una cartella Doppioni sul desktop»: {"cartella", "in", "anche_dentro"}. L'AI guardava i nomi, e spostava anche un file unico che si chiamava «lettura (1)» (1/1/2027)."""
    testo = _testo(chiesto)
    doppi_qui = next(iter(_DOPPI.finditer(testo)), None)
    if not doppi_qui or _NON_FILE.search(re.sub(r"(?i)\bsched[ae]\b", "", testo)) or da_un_file.nomi(testo) or not (_COSE.search(testo) or _IN_CARTELLE.search(testo)):
        return None
    m = next((m for m in _DA_PARTE.finditer(testo) if m.start() > doppi_qui.start() and (re.search(r"(?i)(?:l[eoai]|l[eoai] copie|copi(?:a|e)\b.{0,25}|doppion\w+|duplicat\w|them|cop(?:y|ies)\b.{0,25})\s(?:in|dentro|nella|into)\b", m[0]) or re.search(r"(?i)\b(?:copie|doppion\w|duplicat\w)\b[^.;!?]{0,60}$", testo[:m.start()]))), None)
    if not m:
        return None
    sta = _cartella(_DA_PARTE.sub(" · ", testo[:m.start()]) + " · " + _DA_PARTE.sub(" · ", testo[m.end():]))   # «le foto di Parigi in una cartella Parigi, e i doppioni in Doppioni»: i doppioni si cercano dove stanno adesso
    posto = next((n for n, come in lavoro_pc._CARTELLE if m["dove"] and re.fullmatch(come, m["dove"], _I)), "") if m["dove"] else ""
    nome = m["nome"].strip()
    if not sta or not nome or m["dove"] and not posto:
        return None
    return {"cartella": sta, "in": f"{posto or sta}/{nome}", "anche_dentro": bool(_A_FONDO.search(testo))}


def _chiama_da_parte(d: dict) -> str:
    return "pc_file_cambia con " + _json({"azione": "sposta", "cartella": d["cartella"], "file": ["doppioni"], "in": d["in"], **({"anche_dentro": True} if d["anche_dentro"] else {})})


# ------------------------------------------------------------------ la chiamata gia' scritta
def _json(d: dict) -> str:
    return json.dumps({k: v for k, v in d.items() if v not in ("", None, [])}, ensure_ascii=False)


def _chiama_cambio(c: dict) -> str:
    if c["limite"]:
        return ("1. pc_file_leggi con " + _json({"azione": "leggi", "file": [c["file"]]}) + "; 2. pc_file_cambia con " + _json({"azione": "cambia_testo", "file": [c["file"]], "cerca": f"la frase intera dove c'e' {c['cerca'] or 'la parola'}", "testo": f"la stessa frase con {c['testo'] or 'quella nuova'}"})
                + f", una chiamata per ogni punto da cambiare. L'utente ha detto «{c['limite']}»: con la parola da sola in «cerca» cambierebbe dappertutto")
    if c["anche"]:
        return "pc_file_cambia, una chiamata per ogni cambio: " + "; poi ".join(_json({"azione": "cambia_testo", "file": [c["file"]], "cerca": x, "testo": y}) for x, y in [(c["cerca"] or "…", c["testo"] or "…"), *c["anche"]])
    return "pc_file_cambia con " + _json({"azione": "cambia_testo", "file": [c["file"]], "cerca": c["cerca"] or "…", "testo": c["testo"] or "…"}) + (
        "" if c["cerca"] else " («cerca» = " + ("quello che c'e' scritto adesso al suo posto, solo quello, e lo trovi con pc_file_leggi)" if c["testo"] else "le parole come sono scritte adesso, le trovi con pc_file_leggi; «testo» = come devono diventare)"))


def _chiama_gruppi(g: dict) -> str:
    note = [x for x in ("" if g["cartella"] else "«cartella» = dove stanno adesso", "" if g["file"] is not None else "«file» = quali: i nomi, o un pezzo di nome fra asterischi") if x]
    return "pc_file_cambia con " + _json({"azione": g.get("azione") or "sposta", "cartella": g["cartella"] or "…", "file": ["…"] if g["file"] is None else g["file"], "per": g["per"]}) + (f" ({'; '.join(note)})" if note else "")


def _chiama_doppi(d: dict) -> str:
    return "pc_file_cambia con " + _json({"azione": "cestina", "cartella": d["cartella"] or "…", "file": ["doppioni"]}) + ("" if d["cartella"] else " («cartella» = dove stanno)")


# «Ho buttato per sbaglio la ricetta delle lasagne: rimettila al suo posto», «recupera dal cestino il contratto»
_FINO = r"(?=\s*(?:[.,;:!?\n]|$|\s(?:e|ed|ma|che|dal|dalla|dallo|sul|nel|nella|per sbaglio|per errore|stamattina|ieri|oggi|prima|poco fa|un attimo fa|adesso|and|but|by mistake|from|yesterday|earlier|today)\b))"
_IL = r"(?:(?:il|lo|la|i|gli|le|un|una|the|my|mi[oa]|quel(?:la|lo)?)\s+|l['’]\s?){0,3}(?:(?:file|documento|foto|cartella|folder|document)\s+(?:di\s+|del\w*\s+|chiamat[oa]\s+|called\s+)?)?"
_BUTTATO = re.compile(r"\b(?:ho|abbiamo|avevo|i(?:['’]ve)?|we)\s+(?:(?:per (?:sbaglio|errore)|gi[aà]|accidentally|mistakenly)\s+)?(?:buttat[oaie](?: via)?|cancellat[oaie]|eliminat[oaie]|cestinat[oaie]|deleted|trashed|threw away|thrown away)\s+"
                      r"(?:(?:per (?:sbaglio|errore)|senza volere|by (?:mistake|accident)|accidentally)\s+)?" + _IL + r"[«\"“]?(?P<chi>[^\W_][^.,;:!?«»\"“”\n]{1,70}?)[»\"”]?" + _FINO, _I)
_DAL_CESTINO = re.compile(r"\b(?:rimett\w+|ripristin\w+|recuper\w+|riprend\w+|ripesc\w+|riport\w+|tira(?:mi)? fuori|restore|recover|get|bring|take)\s+(?:(?:dal cestino|from the (?:trash|recycle bin|bin))\s+)?(?!dal\b|from\b)" + _IL
                          + r"[«\"“]?(?P<chi>[^\W_][^.,;:!?«»\"“”\n]{1,70}?)[»\"”]?(?:" + _FINO + r"|\s+(?:dal cestino|from the (?:trash|recycle bin|bin))\b)", _I)
_CHE_HO_BUTTATO = re.compile(r"\b(?:rimett\w+|ripristin\w+|recuper\w+|riprend\w+|ripesc\w+|riport\w+|restore|recover|put back|bring back)\s+(?:(?:a posto|al (?:suo )?posto|dov['’]era|sul desktop|nei documenti)\s+)?" + _IL
                             + r"[«\"“]?(?P<chi>[^\W_][^.,;:!?«»\"“”\n]{1,70}?)[»\"”]?\s+(?:che (?:ho|avevo|abbiamo)|(?:that )?(?:i|we)(?:['’]ve| have)?)\s+(?:(?:per (?:sbaglio|errore)|gi[aà]|accidentally)\s+)?(?:buttat|cancellat|eliminat|cestinat|deleted|trashed|threw)", _I)
_NEL_CESTINO = re.compile(r"\bcestino\b|\btrash\b|\brecycle bin\b|\bpapierkorb\b|\bcorbeille\b|\bpapelera\b|\blixeira\b", _I)
_RIVUOLE = re.compile(r"\brimett|\bripristin|\brecuper|\briprend|\bripesc|\briport|\btira(?:re|mel\w+)? fuori|\brivoglio|\brestor|\brecover|\b(?:put|bring|get) (?:\w+ ){0,3}back\b|\bcom['’]?\s?era\b", _I)
_NON_DAL_CESTINO = re.compile(r"\b(?:foto dal telefono|telefono|iphone|whatsapp|chat|conversazion\w+|promemoria|progett\w+|app(?:licazione)?|programma|phone|account|profilo|password|messagg\w+|calendario|abbonament\w+|post|svuot\w+)\b", _I)


# «Ho cancellato dei capitoli senza accorgermene e poi ho salvato»: nel Cestino non c'e' niente, mancano dentro al documento (26/12/2026: l'app glieli faceva cercare nel Cestino).
_DENTRO_UN_TESTO = re.compile(r"(?i)^(?:(?:dei|degli|delle|dell['’]|del|della|alcun[ie]|qualche|un|un['’]|una|uno|il|lo|la|i|gli|le|due|tre|mezz[oa]|tutt[oaie]|some|a|an|the|two|three|half(?: of)?)\s?){0,3}(?:capitol[oi]|paragraf[oi]|righ?[ae]|righe|fras[ei]|parol[ae]|pezz[oi]|"
                              r"part[ei]|sezion[ei]|pagin[ae]|colonn[ae]|cell[ae]|testo|chapters?|paragraphs?|lines?|rows?|sentences?|words?|parts?|sections?|pages?|columns?|cells?|text)\b")


def ripresa(chiesto) -> list[str]:
    """Quello che ha buttato e rivuole: le parole del nome. [] = non e' questo."""
    from . import quale_versione   # solo qui: serve soltanto a questa
    testo = _testo(chiesto)
    if not testo or len(testo) > 600 or not _RIVUOLE.search(testo) or _NON_FILE.search(testo) or _NON_DAL_CESTINO.search(testo):
        return []
    m = _CHE_HO_BUTTATO.search(testo) or _BUTTATO.search(testo) or (_DAL_CESTINO.search(testo) if _NEL_CESTINO.search(testo) else None)
    chi = m["chi"].strip(" '’") if m else ""
    if not _NEL_CESTINO.search(testo) and (_DENTRO_UN_TESTO.match(chi) or quale_versione.vuole(testo) or quale_versione.una(testo)):   # si riprende da una copia, non dal Cestino
        return []
    return [chi] if chi and len(chi.split()) <= 9 and not re.fullmatch(r"(?i)(?:(?:il|lo|la|the|un|uno|una) )?(?:lo|la|li|le|tutto|tutti|tutte|quello|quella|quelli|qualcosa|cose|roba|file|documento|foto|cartella|cestino|prima|ieri|oggi|stamattina|adesso|ora|poco fa|it|them|everything|that|this|trash|bin|stuff|things?|earlier|yesterday|today|now)", chi) else []


def pronte(chiesto) -> str:
    """La chiamata gia' scritta, da dare insieme alla richiesta. "" = non e' uno di questi."""
    if r := ripresa(chiesto):
        chiama = json.dumps({"azione": "ripristina", "file": r}, ensure_ascii=False)
        return f"si fa con una chiamata: pc_file_cambia con {chiama}. Lo cerca lui nel Cestino e lo rimette dov'era, col suo nome; quello che nel Cestino non c'entra resta li'."
    if c := cambio(chiesto):
        return f"si fa {'cosi' + chr(39) if c['limite'] or c['anche'] else 'con una chiamata'}: {_chiama_cambio(c)}. Cambia solo quelle parole dentro al file, li' dove sta: niente copie, niente zip, il resto non si tocca."
    if due := stesse_cartelle.pronta(chiesto):
        return due
    if g := gruppi(chiesto):
        return f"si fa con una chiamata: {_chiama_gruppi(g)}. Crea lui una cartella per ogni {g['per']}, con le date e i tipi veri dei file: non creare tu altre cartelle."
    if d := da_parte(chiesto):
        return f"si fa con una chiamata: {_chiama_da_parte(d)}. Quali sono doppi lo decide il contenuto, non il nome: di ogni gruppo ne resta uno, le copie in piu' vanno li', e quelli diversi non si toccano."
    if d := doppi(chiesto):
        return f"si fa con una chiamata: {_chiama_doppi(d)}. Quali sono doppi lo decide il contenuto, non il nome: di ogni gruppo ne resta uno, e quelli diversi non si toccano."
    return ""


# ------------------------------------------------------------------ quando l'AI ne fa un'altra
_UN_GRUPPO = re.compile(r"(?:19|20)\d\d(?:[-_. ]?\d\d){0,2}|(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|may|june|july|august|september|october|november|december)\b.{0,6}|"
                        r"foto|video|musica|pdf|word|excel|powerpoint|zip|testi|programmi|altro|documenti|immagini|photos?|videos?|music|documents|images|[a-z0-9]{2,5}", _I)
_FERMA = ("scrivi", "sposta", "copia", "comprimi", "estrai", "rinomina", "converti", "stampa", "cestina", "crea_cartella", "unisci")


def _metti_per(a: dict, g: dict, testo: str) -> None:
    """La divisione la fa il PC, che le date le legge: «in» resta solo se quella cartella l'ha nominata l'utente. «2023», scelta dall'AI, e «Anni», inventata, no: le cartelle nascono li' dove sono i file."""
    a["per"] = g["per"]
    a.pop("nomi", None)
    if g["file"] and not a.get("file"):
        a["file"] = list(g["file"])
    pezzi = [x for x in re.split(r"[\\/]", str(a.get("in") or "")) if x.strip()]
    while pezzi and _UN_GRUPPO.fullmatch(pezzi[-1].strip()) and not any(re.fullmatch(come, pezzi[-1].strip(), _I) for _n, come in lavoro_pc._CARTELLE):
        pezzi.pop()
    dove, sta = "/".join(pezzi).lower(), "/".join(x for x in re.split(r"[\\/]", str(a.get("cartella") or g["cartella"])) if x.strip()).lower()
    if pezzi and not (sta + "/").startswith(dove + "/") and re.search(rf"(?<!\w){re.escape(pezzi[-1].strip().lower())}(?!\w)", testo.lower()):
        a["in"] = "/".join(pezzi) if not str(a["in"]).startswith("/") else "/" + "/".join(pezzi)
    elif pezzi and re.match(r"[A-Za-z]:|[\\/]", str(a["in"]).strip()):   # «E:/»: e' la chiavetta, e l'ha chiesta lui; con «in» tolto non ci arrivava niente
        a["in"] = ("/" if str(a["in"]).strip()[0] in "\\/" else "") + "/".join(pezzi) + ("/" if len(pezzi) == 1 and pezzi[0].endswith(":") else "")
    else:
        a.pop("in", None)


def _gia_partito(stato: dict, che: str, azioni: set) -> bool:
    """La divisione (o i doppioni) l'ha gia' fatta: una chiamata dopo e' per un'altra cosa."""
    return che in (stato.get("pronti_partiti") or ()) and bool(azioni & set(stato.get("fatto_ai_file") or ()))


def _non_sono_i_doppioni(testo: str, a: dict, d: dict) -> bool:
    """«Le foto di Parigi in una cartella Parigi, e i doppioni in Doppioni»: lo spostamento delle foto di Parigi e' un altro lavoro (1/1/2027)."""
    ultima = lambda x: re.split(r"[\\/]", str(x or "").strip("\\/ "))[-1].strip().lower()  # noqa: E731
    file = [str(x) for x in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]
    arriva = ultima(a.get("in"))
    if arriva == ultima(d["in"]) or a.get("doppioni") or any(_DOPPI.fullmatch(x.strip()) for x in file):
        return False
    sua = arriva and not any(re.fullmatch(come, arriva, _I) for _n, come in lavoro_pc._CARTELLE) and re.search(rf"(?i)\bcartella\b[^.;!?\n]{{0,30}}(?<!\w){re.escape(arriva)}(?!\w)", testo)   # una cartella che ha detto lui, e non e' quella dei doppioni
    return bool(sua) or _altro_lavoro(testo, _dove_i_doppi(testo), a)


def sistema(stato: dict, azione: str, a: dict, chiesto, vecchio: bool = False) -> str:
    """La chiamata sbagliata per uno di questi tre lavori: quello che si risponde. "" = va bene, e «a» puo' essere stato completato."""
    if not da_un_file.sul_computer(stato):
        return ""
    fatti, volte, testo = stato.get("fatto_ai_file") or (), stato.setdefault("pronti_file", []), _testo(chiesto)
    if azione in ("sposta", "copia", "cestina") and not vecchio and "da_parte" not in (stato.get("pronti_partiti") or ()) and (d := da_parte(chiesto)) and not _non_sono_i_doppioni(testo, a, d):
        stato.setdefault("pronti_partiti", set()).add("da_parte")
        if azione == "cestina":
            stato["pronti_partiti"].discard("da_parte")
            return f"NON FATTO: l'utente le copie non le vuole nel cestino, le vuole da parte. Adesso: {_chiama_da_parte(d)}." if "da_parte" not in volte and not volte.append("da_parte") else ""
        for k in ("nomi", "per", "cerca"):
            a.pop(k, None)
        a.update(azione="sposta", cartella=d["cartella"], file=["doppioni"], doppioni=True, **{"in": d["in"]}, **({"anche_dentro": True} if d["anche_dentro"] else {}))   # l'elenco fatto guardando i nomi non conta
        return ""
    if azione == "cestina" and (d := doppi(chiesto)) and not da_parte(chiesto):
        file = [str(x) for x in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]
        suoi = any(_DOPPI.fullmatch(x.strip()) for x in file)   # «doppioni», come gliel'abbiamo scritto
        if not suoi and (_altro_lavoro(testo, _dove_i_doppi(testo), a) or _gia_partito(stato, "doppi", {"cestina"}) and _POI.search(testo)):
            return ""
        if dove := str(a.get("cartella") or "") or d["cartella"] or next((re.split(r"[\\/](?=[^\\/]*$)", x)[0] for x in file if re.search(r"[\\/]", x)), ""):
            a.update(cartella=dove, file=["doppioni"], doppioni=True)   # l'elenco fatto guardando i nomi non conta. «doppioni»: anche se li' c'e' una cartella che si chiama cosi'
            stato.setdefault("pronti_partiti", set()).add("doppi")
        return ""
    g = gruppi(chiesto)
    if g and azione in ("sposta", "copia"):
        if not a.get("per"):
            if _altro_lavoro(testo, _dove_i_gruppi(testo), a) or _gia_partito(stato, "gruppi", {"sposta", "copia"}):
                return ""
            if (stato.get("in_ordine") or {}).get("decisa"):   # dove va ognuno e' gia' deciso, e «in giugno» va bene: con «per» al posto suo ogni spostamento tornava indietro, e non si muoveva niente (26/12/2026)
                stato.setdefault("pronti_partiti", set()).add("gruppi")
                return ""
            _metti_per(a, g, testo)
        stato.setdefault("pronti_partiti", set()).add("gruppi")
        return ""
    no = ""
    if g and azione == "crea_cartella" and not {"sposta", "copia"} & set(fatti):
        no = f"NON FATTO: le cartelle le crea da solo il comando che divide i file, una per ogni {g['per']}. Adesso: {_chiama_gruppi(g)}."
    elif azione == "cambia_testo" and "limite" not in volte and (c := cambio(chiesto)) and c["limite"] and c["cerca"] and " ".join(str(a.get("cerca") or "").split()).lower() == c["cerca"].lower():
        volte.append("limite")
        return f"NON FATTO: cosi' «{c['cerca']}» cambia dappertutto, e l'utente ha detto «{c['limite']}». Si fa cosi': {_chiama_cambio(c)}."
    elif azione in _FERMA and "cambia_testo" not in fatti and (c := cambio(chiesto)):
        if azione == "scrivi" and (azione in volte or c["limite"]) or azione in ("sposta", "copia") and lavoro_pc._SPOSTA.search(c["resto"]) or azione == "rinomina" and lavoro_pc._RINOMINA.search(c["resto"]):
            return ""   # l'ha chiesto anche quello; o ci riprova, e allora si chiede all'utente come sempre
        no = f"NON FATTO: l'utente vuole prima di tutto che dentro «{c['nome']}» cambino solo quelle parole, e che il file resti dov'e'. Adesso: {_chiama_cambio(c)}."
    if not no or len(volte) >= 3:
        return ""
    volte.append(azione)
    return no


def a_posto(a: dict) -> bool:
    """Divisi lo erano gia', o di doppioni non ce n'erano: guardato, e non c'era niente da fare."""
    return bool(a.get("per")) or a.get("file") == ["doppioni"]


def manca(stato: dict, chiesto) -> str:
    """Sta per rispondere, e il cambio dentro al file (o la divisione, o i doppioni) non l'ha fatto nessuno. "" = fatto, o non e' questo."""
    fatti = set(stato.get("fatto_ai_file") or ())
    if not da_un_file.sul_computer(stato) or "annulla" in fatti:
        return ""
    if not {"cambia_testo", "scrivi"} & fatti and (c := cambio(chiesto)):
        return f"Dentro «{c['nome']}» non e' ancora cambiato niente. Adesso: {_chiama_cambio(c)}."
    if "scrivi" not in fatti and (c := cambio(chiesto)) and c["anche"]:   # «Rossi in Russo e Bianchi in Neri»: il secondo l'ha fatto?
        fatte = [str(x).lower() for x in stato.get("parole_cambiate") or ()]
        if resta := [(x, y) for x, y in [(c["cerca"], c["testo"]), *c["anche"]] if x and not any(x.lower() in f for f in fatte)]:
            return f"Dentro «{c['nome']}» manca ancora «{resta[0][0]}» → «{resta[0][1]}». Adesso: {_chiama_cambio({**c, 'cerca': resta[0][0], 'testo': resta[0][1], 'anche': resta[1:]})}."
    if not ({"sposta", "copia"} & fatti and "gruppi" in (stato.get("pronti_partiti") or ())) and (g := gruppi(chiesto)):
        return f"I file non sono ancora divisi per {g['per']}. Adesso: {_chiama_gruppi(g)}."
    if (d := da_parte(chiesto)) and not stato.get("doppi_vecchio"):
        return "" if "sposta" in fatti and "da_parte" in (stato.get("pronti_partiti") or ()) else f"I doppioni sono ancora li'. Adesso: {_chiama_da_parte(d)}."
    if not ("cestina" in fatti and "doppi" in (stato.get("pronti_partiti") or ())) and (d := doppi(chiesto)) and not da_parte(chiesto):
        return f"I doppioni sono ancora li'. Adesso: {_chiama_doppi(d)}."
    return ""
