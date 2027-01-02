"""«Mi ci aggiungi la pagina 2027 uguale a quella del 2026, coi conti che si fanno da soli, ma con le caselle vuote?» (1/1/2027).

Un'AI vera ci ha provato trenta volte, riga per riga, e la pagina non c'era. Il PC la sa copiare da solo (foglio_uguale.py): qui si capisce quale pagina, da quale, e che cosa resta scritto.
- quali():   dalle sue parole e dai fogli che ci sono: [{foglio, uguale_a, resta}…], anche piu' d'una («i fogli da febbraio a dicembre uguali a gennaio»), o [] se non e' sicuro; quale(): la prima;
- quanto_e_suo(): se il file e' quello di cui parla;
- segna():   la chiamata gia' scritta; se l'AI risponde senza farla, la fa l'app;
- sue():     l'AI la pagina la sta facendo a modo suo, con le righe a mano o in un file a parte: si fanno quelle giuste, tutte insieme;
- nota(), dopo(): che cosa dirne all'AI, prima e quando ci sono.
«Non aggiungere la pagina…», «come si fa ad aggiungere…?», «aggiungi una colonna uguale a…»: non e' questo, e decide l'AI. Nel dubbio lo stesso: nel file di una persona non nasce una pagina che non ha chiesto.
Sta sul server. Vuole un Jack del PC che sappia copiare una pagina (DA_VERSIONE)."""
from __future__ import annotations

import json
import re
from typing import NamedTuple

from . import da_un_file, foglio, foglio_uguale
from .quale_riga import liscio

DA_VERSIONE = 29   # pc_strumenti.VERSIONE: da qui pc_foglio sa copiare una pagina
_PAROLA = re.compile(r"\d+|[^\W\d_]+")
_PAGINA = r"(?:pagin[ae]|fogli(?:o|etto)?|linguett[ae]|sched[ae]|tabs?|sheets?|worksheets?|pages?|blatt|tabellenblatt|feuilles?|onglets?|hojas?|pestanas?|folhas?|abas?)(?! (?:web|internet|html|word|excel|bianc\w|di (?:calcolo|lavoro|carta)|a4)\b)"
_FARE = re.compile(r"\b(?:aggiun\w{1,6}|cre[ai]\w{0,5}|fa(?:i|mmi|mmela|mmelo|mmene|cci|ccene|re|rmi|rmela|rmene)|prepar\w{1,6}|apri(?:mi)?|mett\w{1,6}|inserisc\w{1,3}|rif\w{2,6}|replic\w{1,5}|ricopi\w{1,5}|copia(?:mi|mela|melo|lo|la|re)?|duplic\w{1,6}|(?:mi )?serv(?:e|irebbe|ono)|vo(?:glio|rrei)|"
                   r"add|create|make|set up|need|want|copy|duplicate|erstell\w{0,2}|mach\w{0,2}|kopier\w{0,2}|ajoute\w{0,2}|cree\w{0,2}|copie\w{0,2}|anad\w{1,3}|agreg\w{1,3}|haz(?:me)?|adicion\w{1,3}|cri[ae])\b")
_COPIARE = re.compile(r"(?:ri)?copi|duplic|replic|copy|kopier")
# le altre cose che si aggiungono: «una colonna 2027 uguale a quella del 2026», «una mail: il foglio 2027 sara' uguale»
_ALTRA_COSA = (r"(?:colonn[ae]|righ[ei]|rig[ao]|tabell[ae]|tabellin[ae]|casell[ae]|cell[ae]|grafic[oi]|e-?mail|letter[ae]|messaggi[oi]?|document[oi]|file|excel|cartell[ae]|elenc(?:o|hi)|list[ae]|preventiv[oi]|relazion[ei]|formul[ae]|titol[oi]|total[ei]|somm[ae]|post|volantin[oi]|presentazion[ei]|"
               r"fogli(?:o|etto)? (?:excel|word|bianc\w|di (?:calcolo|lavoro|carta))|pagin[ae] (?:web|internet|html|word)|columns?|rows?|tables?|charts?|message|documents?|folder|title|totals?|workbook|spalten?|zeilen?|datei|colonnes?|lignes?|tableau|fichier|columnas?|filas?|tablas?|archivo|colunas?|linhas?|tabelas?|arquivo)")
_COSA = re.compile(rf"\b(?:(?P<pagina>{_PAGINA})|(?P<altra>{_ALTRA_COSA}))\b")
# «nel foglio 2026 aggiungi una colonna»: dice dove, non che cosa
_DENTRO = re.compile(r"(?:\b(?:ne|su|a|da|de)(?:l|lla|llo|i|lle|gli|gl)|\b(?:in|su|da|di|con|col|(?:in|to|on|of|from|inside) (?:the|my|our|this|that)|im|in (?:der|dem|questo|questa|quest|quel|quella|quell)|dans (?:le|la|mon|ma)|en (?:el|la|mi)|con (?:il|la|le|i)|na|no))\s{1,2}(?:(?:mi[oae]|nostr[oa]|stess[oa]|prim[oa]|ultim[oa]|nuov[oa]|vecchi[oa]|solit[oa]|first|last|old|(?:19|20)\d\d)\s)?$|(?:nel|sul|al|dal|del)l'$")
_NO, _CON_NO = {"non", "senza", "not", "never", "nicht", "kein", "keine", "ne", "no", "nao", "sans", "sin", "evita", "evitare", "mai", "invece", "anziche", "instead", "without", "don"}, {
    *"ti mi ci vi si la lo le li me te ce un una uno il i gli a ad da di the to you please ancora piu per ora adesso subito devi dovete deve voglio vorrei serve servono bisogna occorre chiedo chiedere bisogno c e necessario want need yet have t do that any ho pas una copia of".split()}
_COME_SI_FA = re.compile(r"\b(?:come (?:si |ci |lo |la |ti |mi |te |me |le |li )?(?:si |la |lo )?(?:fa|puo|possa|faccio|posso|potrei|devo|dovrei|potremmo|possiamo|fate|aggiung\w{1,4}|cre\w{1,3}|copi\w{1,3}|duplic\w{1,3}|inseri\w{1,4}|prepar\w{1,3})|(?:sapere|capire|spieg\w{1,5}|dimmi|dirmi|insegn\w{1,4}|know|tell me|explain) (?:come|se|if|how|whether)|conviene|converrebbe|ha senso|avrebbe senso|vale la pena|secondo te|e'? (?:meglio|possibile|giusto)|meglio|si puo|"
                         r"perche|cosa succede|che succede|how (?:do|can|would|should|to)|should i|is it (?:possible|better|worth|ok)|what (?:if|happens)|why|wie (?:kann|mache|erstelle|fuge)|comment|como (?:hago|puedo|se|faco|posso|crear|anadir|criar))\b")
_NON_FARE = re.compile(r"\s{1,2}(?:di |to )?(?:sapere|saperlo|capire|vedere|veder\w\w|know|see|understand|presente|notare|credere|pensare|paura|conto)\b")
_PARTICIPIO = re.compile(r"aggiunt[oaie]|(?:creat|preparat|copiat|ricopiat|duplicat|replicat)[oai]|(?:aggiung|prepar|mett|inserisc|duplic|replic|ricopi|rifacci)o")   # «l'ho aggiunta», «la aggiungo io»: non lo chiede a Jack
_ME_LA = re.compile(r"\b(?:me |te |ce )?(?:la|lo|ne) (?:puoi |potresti |riesci ad? |vorrei |devi )?$")   # «non ho la pagina 2027, me la aggiungi?»
_RIPENSA = re.compile(r"\b(?:anzi no|come non detto|ci ho ripensato|never mind|scherzavo)\b")
_UGUALE = re.compile(r"\b(?:ugual[ei]|identic[ahoe]|tale e quale|pari pari|(?:fatt[ao] )?come (?:quell[ao]|il|la|lo|l'|per|a|nel|nella|gli altri|le altre)\b|(?:con )?l[oae] stess[aoe] (?:voci|schema|struttura|colonne|impostazione|forma|modello|formato|tabella|cose)|sullo stesso (?:schema|modello)|sul modello|"
                     r"sulla falsariga|a partire da|partendo da|cop(?:ia|iat[ao]|iando|iami|iare)|ricopi\w{1,5}|replic\w{1,5}|duplic\w{1,6}|same (?:as|layout|structure|rows|format)|(?:just )?like|identical|based on|copy|duplicate|gleich\w{0,2}|genau wie|kopier\w{0,2}|(?:tout )?comme|identique|copie\w{0,2}|igual(?: que| a| ao)?|como|identic[ao])\b")
_NUOVO_PERIODO = re.compile(r"\b(?:ann[oi] (?:nuov[oi]|prossim[oi]|che viene|dopo)|nuovo anno|prossimo anno|mese (?:nuovo|prossimo|che viene|dopo)|(?:nuovo|prossimo) mese|settimana (?:nuova|prossima|che viene|dopo)|(?:nuova|prossima) settimana|next (?:year|month|week)|new (?:year|month)|nachste[sn]? (?:jahr|monat)|annee prochaine|mois prochain|proximo (?:ano|mes))\b")
_DI_PRIMA = re.compile(r"\b(?:ann[oi] (?:scors[oi]|passat[oi]|prima|precedente)|mese (?:scorso|passato|prima|precedente)|settimana (?:scorsa|passata|prima|precedente)|quest'anno|questo mese|(?:alle?|agli?|come (?:le|gli)) altr[ei]|all'ultim[ao]|(?:al|a quell[ao])(?: di)? prima|last (?:year|month|week|one)|previous|the others)\b")
_VUOTE = re.compile(r"\b(?:vuot\w{1,2}|svuot\w{1,6}|in bianco|da riempire|(?:riemp|compil)\w{1,4} (?:io|poi|dopo|man mano)|(?:poi|dopo) (?:\w+ ){0,3}(?:riemp|compil)\w{1,4}|senza (?:i |gli |le |nessun |tutti i )?(?:numer\w|import\w|dat[io]|valor\w|cifr\w|spes\w)|azzer\w{1,4}|da zero|pulit[ao]|empty|blank|clear(?:ed|ing)?|leer\w{0,2}|vides?|vaci[ao]s?|vazi[ao]s?)\b")
_NON_VUOTE = re.compile(r"\b(?:non|senza|mica|not|don't|without|nicht|sin|sans|nao) (?:\w{1,12} ){0,2}(?:vuot\w{1,2}|svuot\w{1,6}|azzer\w{1,4}|cancell\w{1,4}|togli\w{0,4}|empty\w{0,3}|blank|clear\w{0,3}|leer\w{0,2}|vides?|vaci[ao]s?)\b")
_COPIA = re.compile(r"\b(?:copi[ae]|copi(?:are|ami|amel[oa]|al[oa])|duplic\w{1,6}|ricopi\w{1,5}|clon\w{1,4}|(?:con|co[in]|compres[ei]) (?:tutti |anche |dentro )?(?:i |gli |le )?(?:stess[ie] )?(?:numeri|cifre|dati|importi|valori|spese)|(?:gli|le|i) stess[ie] (?:numeri|cifre|dati|importi|valori)|(?:numeri|cifre|importi|valori|dati) (?:che )?(?:poi )?l[ie] (?:corregg|cambi|aggiorn|sistem|modific|ritocc)\w{1,4}|"
                    r"(?:lasci|tien|mant)\w{1,5} (?:i|gli|le) (?:numeri|cifre|dati|importi|valori)|tale e quale|pari pari|copy|duplicate|same (?:numbers|figures|data|values|amounts)|kopi\w{1,5})\b")
_SENZA_NUMERI = re.compile(r"\b(?:non (?:mi |ci |ti )?(?:(?:copi|port|riport|mett|vogli|vorre|lasci|ten|serv|includ)\w{0,8} )?|tranne |eccetto |without |(?:don't|do not) (?:copy|keep|include|bring) )(?:i |gli |le |quei |the |any )?(?:numer[oi]|import[oi]|dat[io]|valor[ei]|cifr[ae]|numbers|amounts|figures|values|data)\b")   # «ma non copiare i numeri»
_RIGA_VUOTA = re.compile(r"\b(?:rig(?:a|he|o)|una colonna) (?:\w{1,12} )?(?:vuot\w{1,2}|in bianco)|\b(?:empty|blank) (?:row|line|column)s?\b")   # «e poi aggiungi una riga vuota»: non e' la pagina
_LO_SCHEMA = re.compile(r"\b(?:copi\w{0,5}|ricopi\w{1,5}|duplic\w{1,6}|copy) (?:solo |soltanto |solamente |just |only )?(?:di |of )?(?:lo |la |il |l'|le |the |i )?(?:struttura|schema|impostazione|modello|formato|forma|voci|formule|colonne|layout|structure|format|formulas|template)\b")
_SOLO_COLONNE = re.compile(r"\b(?:sol(?:o|tanto) (?:\w+ )?(?:le |i |gli )?(?:colonne|intestazion\w|titoli|nomi delle colonne)|senza (?:le )?(?:righe|voci)|only (?:the )?(?:headers?|columns?)|nur die spalten)\b")
_IN_UN_ALTRO = re.compile(r"\b(?:(?:file|excel) (?:nuovo|a parte|separato|diverso)|(?:nuovo|altro) (?:file|excel)|new (?:file|workbook)|separate (?:file|workbook)|neue datei|nouveau fichier|archivo nuevo|arquivo novo|word|pdf)\b")
_SI_CHIAMA = re.compile(r"(?P<come>si chiam\w{1,4}|chiamal[ao]|chiamat[ao]|di nome|col nome|con il nome|intitolat[ao]|called|named|name it|call it)\s{1,3}(?:[«\"“'](?P<fra>[^»\"”'\n]{1,31})[»\"”']|(?P<nudo>(?:19|20)\d\d(?:\s?[-/]\s?(?:20)?\d\d)?\b|[A-ZÀ-Ý][\w'-]{0,30}(?: (?:[A-ZÀ-Ý0-9][\w'-]{0,20}))?))")
_DOPO_PAGINA = re.compile(r"\b(?i:pagina|foglio|linguetta|scheda|sheet|tab) (?:(?:di|del|della|per|for) )?([A-ZÀ-Ý][\w'-]{1,30}(?: [A-ZÀ-Ý][\w'-]{1,20})?)")
_COL_SUO_ANNO = re.compile(r"\b([A-ZÀ-Ý][a-zà-ÿ]{3,20}) (?:19|20)\d\d\b")
_UN_ALTRO_FOGLIO = re.compile(rf"\b{_PAGINA} (?:(?:con|col|coi|di|del|dei|per|il|la|i|un|una|with|the|a) ){{0,3}}((?:confront|riepilog|riassunt|total|differenz|statistic|summar|compar)\w*)")   # «un foglio con il confronto fra 2026 e 2027»
_DI_TUTTI = {"anno", "pagina", "foglio", "scheda", "linguetta", "sheet", "page", "year", "excel", "file", "conti", "quello", "quella", "dell", "della", "dello", "delle", "come", "uguale", "nuova", "nuovo", "per", "dal", "del", "che", "con", "una", "non", "poi", "mio", "mia", "gli", "the", "and", "for"}
# da una pagina nuova all'altra: «marzo e aprile», «marzo, aprile e maggio», «da febbraio a dicembre»
_IN_MEZZO = re.compile(r"\b(?:il|la|lo|l|i|le|di|del|della|quell[oa]|per|fogli?[oa]?|pagin[ae]|the|for|of|anche|pure|poi|also|settiman[ae]|mes[ei])\b|'")
_E, _A = {",", "e", "ed", "and", "&", "/", "und", "et", "y", ",e", ",and", "+"}, {"a", "al", "alla", "fino a", "fino al", "fino alla", "sino a", "to", "through", "until", "-", "–", "bis"}
_DA = re.compile(r"\b(?:da|dal|dalla|dall'|from|von|de|desde|du)\s{1,2}(?:(?:il|la|settimana|mese di|mese)\s)?$")
QUANTE = 12   # pagine nuove in una volta: i mesi di un anno


def _forti(nome: str) -> set[str]:
    """Le parole che distinguono una pagina dall'altra: l'anno, il mese, il numero della settimana."""
    return {p.lower() for p in _PAROLA.findall(nome) if p.isdigit() or any(p.lower() in f for f in foglio_uguale._MESI)}


def _anni(x: set[str]) -> set[str]:
    return {p for p in x if foglio_uguale._ANNO.fullmatch(p)}


def _nominata(nome: str, t: str, parole: set[str]) -> bool:
    """Questa pagina la nomina? «quella del 2026», «gennaio», «Spese». Di «Gennaio 2026» l'anno puo' non dirlo."""
    forti = _forti(nome)
    if not forti:
        return bool(n := liscio(nome).strip()) and bool(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", t))
    senza_anno = forti - _anni(forti)
    return forti <= parole or bool(senza_anno) and senza_anno <= parole and not _anni(parole)


def _frasi(chiesto) -> list[str]:
    return [f for f in re.split(r"(?<=[.!?;])\s+|\n", str(chiesto or "")[:6000]) if f.strip()]


class _Richiesta(NamedTuple):
    frase: str      # com'e' scritta
    t: str          # la stessa, liscia
    verbo: int      # dove finisce «aggiungi»
    u1: int         # «uguale a»: dove comincia, e dove finisce
    u2: int
    tutto: str      # tutto il messaggio


def _comincia(t: str, qui: int) -> int:
    """Dove comincia il pezzo di frase in cui sta quel verbo: dopo i due punti, la virgola, la parentesi."""
    return max(t.rfind(c, 0, qui) for c in ",:;(") + 1


def _lo_chiede(t: str, m: re.Match, prima: str) -> bool:
    """Quel verbo chiede una pagina nuova? No: «non aggiungere», «come si fa ad aggiungere», «l'ho aggiunta», «aggiungi una colonna», «se aggiungi»."""
    if _PARTICIPIO.fullmatch(m[0]) or _NON_FARE.match(t, m.end()) or re.match(r" io\b", t[m.end():m.end() + 4]):
        return False
    davanti = t[max(_comincia(t, m.start()), m.start() - 200):m.start()]
    if _COME_SI_FA.search(davanti + m[0]) or re.search(r"\b(?:se|quando|if|when|wenn|si|cuando|che|dopo che) (?:(?:mi|ti|ci|ce|me|te|ne|la|lo|le|li|i|you|we) ){0,2}$", davanti) and not re.search(r"\b(?:voglio|vorrei|want) (?:che|si) ", davanti) and not m[0].startswith(("serv", "mi serv")):
        return False
    for p in reversed(re.findall(r"[^\W\d_]+", davanti)[-8:]):
        if p in _NO:
            return False
        if p not in _CON_NO and not _FARE.fullmatch(p):
            break
    copia, dopo = bool(_COPIARE.match(m[0])), t[m.end():m.end() + 240]
    fine, due_punti = len(dopo), re.match(r"(?! (?:una cosa|un favore|questo|questa|this|una sola cosa))[^:]{1,80}:", dopo)
    if due_punti:   # «preparami una mail: il foglio 2027 sara' uguale»
        fine = due_punti.end()
    for c in _COSA.finditer(dopo, 0, fine):
        sta_dentro = _DENTRO.search(dopo[max(0, c.start() - 40):c.start()])
        if c["pagina"] and (not sta_dentro or copia and re.match(r"(?:del|di|dal|of|from)", sta_dentro[0].strip()) or copia and re.search(r"\b(?:in|su) (?:un|una|due|tre|altr[io]|a|a new)\s(?:\w{4,8}\s)?$", dopo[:c.start()])):
            return True
        if c["altra"] and not sta_dentro:
            return False
    # «aggiungila», «fammene uno», «una copia per il 2027»: la pagina l'ha nominata prima
    if not (copia or _ME_LA.search(davanti) or re.search(r"(?:me|te|ce|gli|glie)?(?:ne|la|lo)$", m[0]) and len(m[0]) > 5 and not m[0].startswith("mett") or re.match(r"\s(?:un(?:o|a|'altr[ao]| altro)|one|another)\b", dopo)):
        return False
    nominate = list(_COSA.finditer(f"{prima} {t[:m.start()]}"))
    return bool(nominate and nominate[-1]["pagina"])


_IL_MESE = r"(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)(?: (?:19|20)\d\d)?"
_COME_IL = rf"(?:fatt[oa] )?(?:come|ugual[ei] a|identic[oa] a|tale e quale a|pari pari a|sull[oa] stess[oa] (?:stampo|modello|schema) di|sul modello di) (?P<m2>{_IL_MESE})\b(?! (?:scors|passat|e\b))"
# «aggiungi marzo uguale a febbraio», «manca marzo: fammelo come febbraio», «marzo fallo come febbraio»: la pagina non la nomina, il mese si' (2/1/2027)
_MESE_COME = (re.compile(rf"\b(?P<v>aggiung(?:i|imi|ere)|fa(?:i|mmi|re)|crea(?:mi|re)?|prepar(?:a|ami|are)|metti(?:mi)?|(?:mi |ci )?serv(?:e|irebbe)|vorrei|voglio) (?P<a>anche |pure )?(?P<m>{_IL_MESE})(?P<fra>,? (?!o |e )[^.!?;:\n]{{0,60}}?|,? ){_COME_IL}", re.I),
              re.compile(rf"\bmanca (?P<a>anche |pure |ancora )?(?P<m>{_IL_MESE})(?P<fra>[^.!?;:\n]{{0,30}}?)[:;,.]? (?:me lo |ce lo )?(?P<v>fammelo|fallo|aggiungilo|aggiungimelo|preparamelo|preparalo|crealo|fai|aggiungi|prepari) {_COME_IL}", re.I),
              re.compile(rf"(?:\A|(?<=[.,;:] )|(?<=\be ))(?P<a>anche |pure )?(?P<m>{_IL_MESE})(?P<fra>),? (?:me lo |ce lo )?(?P<v>fammelo|fallo|aggiungilo|aggiungimelo|preparamelo|preparalo|crealo|fai|aggiungi|prepari) {_COME_IL}", re.I))


def _col_mese(chiesto) -> str:
    """La stessa richiesta, con la pagina nominata. Se le pagine coi mesi nel foglio non ci sono, chi viene dopo non trova niente e tace."""
    testo = str(chiesto or "")[:6000]
    for come in _MESE_COME:
        testo = come.sub(lambda m: f"{'aggiungi' if m['v'].lower().startswith(('f', 'm', 'serv', 'vo', 'c')) else m['v']} {m['a'] or ''}la pagina {m['m']}{' ' + f if (f := ' '.join(m['fra'].strip(' ,').split())) else ''} uguale a quella di {m['m2']}", testo, count=1)
    return testo


def _la_richiesta(chiesto) -> _Richiesta | None:
    """La frase dove chiede una pagina come un'altra; o due, se la pagina l'ha nominata in quella prima: «c'e' il foglio Dicembre. Fammene uno per gennaio, uguale ma vuoto». None = non la chiede."""
    frasi = _frasi(_col_mese(chiesto))
    lisce = [liscio(f).replace("’", "'") for f in frasi]
    tutto = " ".join(lisce)
    if _RIPENSA.search(tutto):
        return None
    for i, t in enumerate(lisce):
        if not _UGUALE.search(t) or _IN_UN_ALTRO.search(t):
            continue
        for m in _FARE.finditer(t):
            if _lo_chiede(t, m, lisce[i - 1] if i else ""):
                frase, quanto = frasi[i], 0
                if i and not re.search(rf"\b{_PAGINA}\b", t):   # la pagina l'ha nominata nella frase prima
                    frase, quanto = f"{frasi[i - 1].strip()} {frase}", len(liscio(frasi[i - 1].strip())) + 1
                t = liscio(frase).replace("’", "'")
                u = _UGUALE.search(t, quanto + (m.start() if _COPIARE.match(m[0]) else m.end())) or _UGUALE.search(t)
                return _Richiesta(frase, t, quanto + m.end(), u.start(), u.end(), tutto)
    return None


def vuole(chiesto) -> bool:
    return bool(_la_richiesta(chiesto))


def _fila(p: str) -> tuple | None:
    return next((f for f in foglio_uguale._MESI if p in f), None)


def _dette(pezzo: str, che: str, come: str) -> list[tuple] | None:
    """Le pagine nuove nominate in quel pezzo di frase, una dopo l'altra, come (numero, anno detto o None). «marzo e aprile», «da febbraio a dicembre», «2027 e 2028». None = ne nomina piu' d'una, e non e' sicuro quali. «che»: «mese», «anno», «anni» (a cavallo), «numero»."""
    trovate = []   # (numero, anno, dove comincia, dove finisce)
    if che == "mese":
        for m in _PAROLA.finditer(pezzo):
            if (f := _fila(m[0])) and (len(m[0]) > 3 or _fila(next((p for p in _PAROLA.findall(liscio(come)) if _fila(p)), "")) == f):
                a = re.match(r"\s(?:del )?((?:19|20)\d\d)\b", pezzo[m.end():m.end() + 10])
                trovate.append((f.index(m[0]), int(a[1]) if a else None, m.start(), m.end() + (a.end() if a else 0)))
    elif che == "anni":
        for m in re.finditer(r"\b((?:19|20)?\d\d)\s?[-–/]\s?((?:19|20)?\d\d)\b", pezzo):
            a, b = int(m[1]) % 100, int(m[2]) % 100
            if b == (a + 1) % 100:
                trovate.append((int(m[1]) if len(m[1]) == 4 else 2000 + a, None, m.start(), m.end()))
    elif che == "anno":
        trovate = [(int(m[0]), None, m.start(), m.end()) for m in re.finditer(r"(?<![\d/.-])(?:19|20)\d\d(?![\d/]|[.-]\d)", pezzo)]
    else:
        sua = next((p[:5] for p in reversed(_PAROLA.findall(liscio(come))) if not p.isdecimal()), "")
        for m in re.finditer(r"(?<![\d/.,-])\d{1,3}(?![\d/.,%€-]\d|[%€])\b", pezzo):
            if trovate or sua and re.search(rf"\b{re.escape(sua)}\w{{0,6}}\s?(?:n\.?\s?)?$", pezzo[:m.start()]):   # «la settimana 4»; «2 fogli uguali» no
                trovate.append((int(m[0]), None, m.start(), m.end()))
    if len(trovate) < 2:
        return [x[:2] for x in trovate]
    fuori, modulo = [trovate[0][:2]], 12 if che == "mese" else 0
    for prima, poi in zip(trovate, trovate[1:]):
        in_mezzo = " ".join(_IN_MEZZO.sub(" ", pezzo[prima[3]:poi[2]]).split()).replace(" ,", ",").replace(", ", ",")
        grezzo = " ".join(pezzo[prima[3]:poi[2]].split())
        if in_mezzo in _E:
            fuori.append(poi[:2])
        elif (in_mezzo in _A or grezzo in _A) and len(trovate) == 2 and (_DA.search(pezzo[:prima[2]]) or grezzo in ("-", "–")):
            quante = (poi[0] - prima[0]) % modulo if modulo else poi[0] - prima[0]
            if not 0 < quante < 60:
                return None
            fuori += [((prima[0] + k) % modulo if modulo else prima[0] + k, poi[1] if k == quante else None) for k in range(1, quante + 1)]
        else:
            return None
    return fuori


def _che_cambia(come: str) -> str:
    """Di quella pagina, che cosa la distingue dalle altre: «mese», «anni» («2026-2027»), «anno», «numero». "" = niente."""
    parole, anni = [p.lower() for p in _PAROLA.findall(come)], foglio_uguale.gli_anni(come)
    mesi, numeri = [p for p in parole if _fila(p)], [p for p in parole if p.isdecimal() and p not in {a[0] for a in anni}]
    return "mese" if len(mesi) == 1 else "" if mesi else "numero" if len(numeri) == 1 and (not anni or any(p in foglio_uguale._UNITA for p in parole)) else "anni" if len(anni) == 2 else "anno" if anni else ""


def _nome(come: str, che: str, n: int, anno: int | None, prima: tuple) -> tuple[str, tuple]:
    """Il nome della pagina nuova, e dove si e' arrivati: (numero, anno). "" = non si sa."""
    pezzi, anni, cambi = list(_PAROLA.finditer(come)), foglio_uguale.gli_anni(come), {}
    if che == "mese":
        m = next(p for p in pezzi if _fila(p[0].lower()))
        cambi[m.start()] = foglio_uguale._come(_fila(m[0].lower())[n], m[0])
        avanti, quale = (n - prima[0]) % 12 or 12, prima[1]
        for p in pezzi:   # «01 Gennaio»
            if p[0].isdecimal() and p.start() not in {a.start() for a in anni}:
                if int(p[0]) != _fila(m[0].lower()).index(m[0].lower()) + 1:
                    return "", prima
                cambi[p.start()] = str(n + 1).zfill(len(p[0]))
        if anni:
            if len(anni) > 1:
                return ("", prima) if anno or (prima[0] < 8) != (n < 8) else (foglio_uguale._PAROLA.sub(lambda q: cambi.get(q.start(), q[0]), come), (n, None))
            if anno is None and n < prima[0]:   # «gennaio» dopo dicembre 2026: e' il 2027. Ma febbraio, da marzo 2026, puo' essere quello di prima
                if avanti > 3:
                    return "", prima
                quale += 1
            quale = anno or quale
            cambi[anni[0].start()] = str(quale)
        return foglio_uguale._PAROLA.sub(lambda q: cambi.get(q.start(), q[0]), come), (n, quale)
    if che == "anni":
        cambi = {anni[0].start(): str(n), anni[1].start(): str(n + 1)[-len(anni[1][0]):]}
    elif che == "anno":
        cambi = {anni[0].start(): str(n)}
    else:
        m = next(p for p in pezzi if p[0].isdecimal() and p.start() not in {a.start() for a in anni})
        cambi = {m.start(): str(n).zfill(len(m[0]))}
    return foglio_uguale._PAROLA.sub(lambda q: cambi.get(q.start(), q[0]), come), (n, None)


def _le_nuove(r: _Richiesta, come: str, ci_sono: set[str]) -> list[str]:
    """I nomi delle pagine nuove, per una copia di «come». [] = non si sa."""
    che, suo, poi = _che_cambia(come), [int(a[0]) for a in foglio_uguale.gli_anni(come)[:1]], foglio_uguale.dopo(come)
    if che == "mese":
        m = next(p for p in _PAROLA.findall(come.lower()) if _fila(p))
        partenza = (_fila(m).index(m), suo[0] if suo else None)
        quella = partenza[0]
    else:
        partenza, quella = (0, None), suo[0] if che in ("anno", "anni") else next((int(p) for p in _PAROLA.findall(come) if p.isdecimal() and int(p) not in suo), 0)
    # «i fogli marzo e aprile» uguali a…; …uguale a febbraio «per marzo»; «per il 2027» fammi…
    for k, pezzo in enumerate((r.t[r.verbo:max(r.verbo, r.u1)], r.t[max(r.verbo, r.u2):], r.t[:r.verbo]) if che else ()):
        if k or _dette(pezzo, che, come) is None:   # «copia il foglio Marzo in aprile e maggio», «rifammi marzo per aprile»: marzo e' quello da cui si copia
            for p in _forti(come):
                pezzo = re.sub(rf"(?<!\w){re.escape(liscio(p))}(?!\w)", "§", pezzo)
        if (dette := _dette(pezzo, che, come)) is None:
            return []
        if che == "mese" and suo and len(dette) == 1 and dette[0][0] == quella and not dette[0][1]:   # «gennaio, per il 2027», uguale a gennaio 2026
            dette = [(quella, x[0]) for x in _dette(pezzo, "anno", come) or ()][:1]
        dette = list(dict.fromkeys(x for x in dette if x[0] != quella or x[1] and suo and x[1] != suo[0]))
        if k == 2 and len(dette) > 1:
            dette = [x for x in dette if (n := _nome(come, che, *x, partenza)[0]) and n.lower() not in ci_sono]
            if len(dette) > 1:
                return []
        if not dette:
            continue
        if k == 0 and re.search(r"\b(?:anche|pure|also|poi)\b", r.t[r.u2:]) and any(x[0] not in (quella, *(n for n, _a in dette)) and _nome(come, che, *x, partenza)[0].lower() not in ci_sono for p in re.split(r"[,;]| e | and ", r.t[r.u2:]) for x in _dette(p, che, come) or ()):   # «marzo uguale a febbraio, e poi anche aprile»
            return []
        if dette[-1][1] and not any(a for _n, a in dette[:-1]) and all(a[0] < b[0] for a, b in zip(dette, dette[1:])):   # «gennaio e febbraio 2027»
            dette = [(n, dette[-1][1]) for n, _a in dette]
        fuori, qui = [], partenza
        for n, anno in dette:
            nome, qui = _nome(come, che, n, anno, qui)
            if not nome:
                return []
            fuori.append(nome)
        return fuori
    return [poi] if poi and _NUOVO_PERIODO.search(r.t) else []


def _col_nome(r: _Richiesta, dette: list[str], nomi: list[str]) -> str:
    """Il nome che ha detto lui: «e chiamalo Prova», «una pagina Spagna uguale a Francia». «Un Excel che si chiama Spese» e' il file."""
    for m in _SI_CHIAMA.finditer(r.frase):
        if not re.match(r"chiamal|name it|call it", m["come"]):
            davanti = liscio(r.frase[max(0, m.start() - 160):m.start()])
            cosa = list(_COSA.finditer(davanti))
            if not cosa or not cosa[-1]["pagina"] or not re.fullmatch(r"[^,;:.]*(?:, (?:e )?che )?", davanti[cosa[-1].end():]):
                continue
        return (m["fra"] or m["nudo"]).strip()
    if dette and not any(_forti(n) for n in dette) and (m := _DOPO_PAGINA.search(r.frase)) and not _nominata(m[1], liscio(" ".join(nomi)), set()):
        return m[1]
    return ""


def _parole_sue(nome: str) -> list[str]:
    return [p for p in _PAROLA.findall(liscio(nome)) if not p.isdecimal() and len(p) > 2 and not _fila(p) and p not in _DI_TUTTI]


def _la_piu_detta(r: _Richiesta, sicure: list[tuple[str, list[str]]]) -> tuple[str, list[str]] | None:
    """Fra «2026» e «Riepilogo 2026», fra «Ferie 2026» e «Spese 2026»: quella di cui ha detto tutte le parole. None = non si sa quale."""
    fine = re.search(r"[,;:.(]", r.t[r.u2:])
    for pezzo in (r.t[min(r.verbo, r.u1):r.u2 + fine.start() if fine else None], r.t):
        vicino, punti = set(_PAROLA.findall(pezzo)), {}
        for come, _nuove in sicure:
            dette = [p in vicino or len(p) > 5 and any(v[:5] == p[:5] for v in vicino) for p in _parole_sue(come)]
            punti[come] = (-dette.count(False), dette.count(True))
        meglio = [x for x in sicure if punti[x[0]] == max(punti.values())]
        if len(meglio) > 1 and len({foglio_uguale._ANNO.sub("#", come.lower()) for come, _n in meglio}) == 1:   # «Gennaio 2025» e «Gennaio 2026»: l'ultimo
            meglio = [max(meglio, key=lambda x: [int(a[0]) for a in foglio_uguale.gli_anni(x[0])[:1]])]
        if len(meglio) == 1:
            return meglio[0]
    return None


def _resta(r: _Richiesta, come: str = "", nuova: str = "") -> tuple[str, bool]:
    """Che cosa resta scritto, e se l'ha detto lui."""
    t, altre = r.t, [f for f in re.split(r"(?<=[.!?;])\s+", r.tutto) if f not in r.t and not any(c["altra"] and not c["altra"].startswith(("casell", "cell")) for c in _COSA.finditer(f))]   # «poi aggiungi una riga vuota» non parla della pagina
    senza_no = " ".join(_RIGA_VUOTA.sub(" ", _NON_VUOTE.sub(" ", f)) for f in (t, *altre))
    if _SOLO_COLONNE.search(t):
        return "nomi", True
    if _VUOTE.search(senza_no) or _LO_SCHEMA.search(t) or any(map(_SENZA_NUMERI.search, (t, *altre))):
        return "voci", True
    if _COPIA.search(t) or any(_NON_VUOTE.search(f) for f in (t, *altre)) or any(re.search(r"\b(?:numeri|cifre|importi|valori|dati) (?:che )?(?:poi )?l[ie] (?:corregg|cambi|aggiorn|sistem|modific|ritocc)", f) for f in altre):
        return "tutto", True
    return "tutto" if come and foglio_uguale.dopo(come).lower() != nuova.lower() and not _forti(nuova) else "voci", False


def quali(chiesto, nomi) -> list[dict]:
    """[{foglio, uguale_a, resta}…]: quali pagine, uguali a quale, e che cosa resta scritto, nell'ordine in cui si fanno. [] = non le chiede, o non e' sicuro."""
    r, nomi = _la_richiesta(chiesto), [str(n) for n in nomi or [] if str(n).strip()]
    if not r or not nomi:
        return []
    parole, ci_sono = set(_PAROLA.findall(r.t)), {n.strip().lower() for n in nomi}
    dette = [n for n in nomi if _nominata(n, r.t, parole)]
    prima = [n for n in dette if _nominata(n, r.t[r.u2:], set(_PAROLA.findall(r.t[r.u2:])))]   # «uguale a quella del 2026»: quella detta dopo
    col_nome, sicure = _col_nome(r, dette, nomi), []
    altrui = {p for m in _COL_SUO_ANNO.finditer(r.frase) if not _FARE.fullmatch(p := liscio(m[1])) and not re.fullmatch(_PAGINA, p)} - _DI_TUTTI - {p for f in foglio_uguale._MESI for p in f}   # «Ferie 2026», e qui c'e' solo «Spese 2026»
    if (m := _UN_ALTRO_FOGLIO.search(r.t, 0, max(r.verbo, r.u1))) and not any(p[:5] == m[1][:5] for n in nomi for p in _PAROLA.findall(liscio(n))):
        return []
    for come in prima or dette or ([n for n in nomi if foglio_uguale.dopo(n)] if _DI_PRIMA.search(r.t) or _NUOVO_PERIODO.search(r.t) else []):
        nuove = [col_nome] if col_nome else _le_nuove(r, come, ci_sono)
        if len(nuove) > 1 or not col_nome and nuove:
            nuove = [n for n in nuove if n.strip().lower() not in ci_sono]
        if nuove and len(nuove) <= QUANTE and not any(n.lower() in ci_sono or liscio(n) == liscio(come) for n in nuove) and (col_nome or not altrui or altrui & set(_PAROLA.findall(liscio(come)))):
            sicure.append((come, nuove))
    if not sicure or not (prima or dette) and len({n[0] for _c, n in sicure}) > 1:
        sicure = [x for x in sicure if foglio_uguale.dopo(x[0]).lower() == x[1][0].lower()][-1:]   # «come quella dell'anno scorso»: l'ultima
    elif not (prima or dette):
        sicure = [x for x in sicure if foglio_uguale.dopo(x[0]).lower() == x[1][0].lower()][-1:] or sicure
    if not (scelta := _la_piu_detta(r, sicure) if sicure else None):
        return []
    (come, nuove), fuori = scelta, []
    for nuova in nuove:
        resta = _resta(r, come, nuova)[0]
        da = fuori[-1]["foglio"] if fuori and resta != "tutto" and foglio_uguale.dopo(fuori[-1]["foglio"]).lower() == nuova.lower() else come   # aprile da marzo, appena fatto: «quello di prima», nelle formule, e' marzo
        fuori.append({"foglio": nuova[:31], "uguale_a": da, "resta": resta})
    return fuori


def quale(chiesto, nomi) -> dict | None:
    """La pagina nuova, o la prima: con la sua chiamata nascono anche le altre. None = non la chiede, o non e' sicuro."""
    return next(iter(quali(chiesto, nomi)), None)


_IN_COSA = r"(?:ne|su)(?:l|lla|llo|i|lle|gli|ll')\s?(?:(?:file|excel|foglio|mio|mia|miei|mie|nostro|nostra|delle|della|dei|degli|del)\s){0,3}([a-z]{3,20})"   # «poi nelle spese aggiungi», «aggiungi nelle spese»
_DAVANTI, _SUBITO = re.compile(rf"\b{_IN_COSA}(?: (?:mi|ci|mi ci|me|ce))?\s$"), re.compile(rf"\s{_IN_COSA}\b")
_QUI_DENTRO = re.compile(r"\b(?:in|su|a|al|nel|nello|nella|sul|dentro|into|to|of|del)\s(?:(?:mio|file|excel|the|my)\s){0,2}[«\"“']?$")
_LUOGHI = {"documenti", "documento", "desktop", "scrivania", "cartella", "download", "scaricati", "fondo", "cima", "file", "excel", "foglio", "fogli", "pagina", "pagine", "quello", "quella", "altro", "altra", "altri", "altre", "anno", "mese", "stesso", "stessa", "posto", "modo", "momento", "ultimo", "ultima", "mio", "mia"}


def quanto_e_suo(chiesto, doc) -> float:
    """Quanto e' sicuro che la pagina vada in quel file: 0 = ne ha nominato un altro; 1 = non si sa; di piu' = e' lui."""
    r = _la_richiesta(chiesto)
    if not r:
        return 0
    lui, testo = _solo(doc), str(chiesto or "")[:6000]
    qui = max(0, testo.find(r.frase[-60:]) + len(r.frase[-60:]) - len(r.frase))
    verbo, fine = qui + r.verbo, qui + len(r.frase)
    poi = re.search(r"(?i)[,;]? (?:e poi|poi|dopo|infine|then)\b", testo[verbo:fine])
    fine = verbo + poi.start() if poi else fine
    nominati = [(liscio(re.split(r"[\\/]", n)[-1]), sicuro, a) for n, sicuro, a, _b in da_un_file.nomi(testo) if n.lower().endswith((".xlsx", ".xlsm", ".xls"))]
    e_lui = lambda x: lui == x[0] or not x[1] and lui.endswith(" " + x[0])  # noqa: E731
    if nominati:
        dopo = [x for x in nominati if verbo <= x[2] < fine and _QUI_DENTRO.search(liscio(testo[max(0, x[2] - 30):x[2]]))][:1]   # «… in spese.xlsx»; non «… e manda fatture.xlsx»
        davanti = [x for x in nominati if x[2] < verbo][-1:]
        if dopo and davanti and not (e_lui(dopo[0]) and e_lui(davanti[0])):
            return 1 if e_lui(dopo[0]) or e_lui(davanti[0]) else 0
        return 3 if any(map(e_lui, dopo or davanti or nominati[:1])) else 0
    sue = {p[:5] for p in _parole_sue(lui.rpartition(".")[0])}
    nel_testo = {p[:5] for p in re.findall(r"[^\W\d_]{3,}", liscio(testo))}
    dentro = {m[1][:5] for m in (_DAVANTI.search(re.sub(r"\w+$", "", r.t[max(0, r.verbo - 90):r.verbo])), _SUBITO.match(r.t, r.verbo)) if m and m[1] not in _LUOGHI and not _fila(m[1])}
    if not sue & nel_testo or dentro and not dentro & sue:
        return 1
    return 1 + len(sue & nel_testo) / len(sue)


def in_ordine(chiesto, docs) -> list[str]:
    """I file letti, prima quello di cui parla."""
    return sorted(docs, key=lambda d: -quanto_e_suo(chiesto, d)) if len(docs) > 1 and vuole(chiesto) else list(docs)


def pronta(doc: str, q: dict) -> tuple[str, dict]:
    return "pc_foglio", {"file": doc, "che": "foglio", **q}


def _solo(x) -> str:
    x = x if isinstance(x, str) else next(iter(x or []), "") if isinstance(x, (list, tuple)) else ""
    return liscio(re.split(r"[\\/]", str(x))[-1]).strip()


def fogli(dati: bytes) -> list[str]:
    return [f.nome for f in foglio._Libro(dati).fogli]


def riga(dati: bytes, q: dict) -> dict:
    """Una riga della pagina nuova, coi nomi veri delle colonne da riempire: «{"Voce": "<la voce>", "Gennaio": "…"}». {} = non ha una tabella sola."""
    libro = foglio._Libro(dati)
    f = libro.per_nome.get(q["uguale_a"].lower())
    if not f or len(f.tabelle) != 1:
        return {}
    t = f.tabelle[0]
    voci = foglio_uguale._le_voci(t)
    c = foglio_uguale._Copia(libro, f, q["foglio"], q["resta"], [])
    vuote = {x for _r, x in foglio_uguale._da_vuotare(f, "voci", [])}
    return {c.colonna(n): "<com'e' scritta li'>" if x in voci else "…" for x, n in sorted(t.nomi.items()) if n and (x in voci or x in vuote)} if voci and vuote else {}


def da_guardare(stato: dict, chiesto, doc: str) -> bool:
    """Questo file e' ancora da guardare: la pagina la chiede, e il file puo' essere lui."""
    c = stato.get("pagina_uguale")
    if c and (c.get("sicura") or c.get("fatte") or _solo(c["doc"]) == _solo(doc)):
        return False
    return quanto_e_suo(chiesto, doc) > (1 if c else 0)


def segna(stato: dict, chiesto, doc: str, tutte: list[dict], sua_riga: dict) -> str:
    """Trovate: la chiamata pronta, e che cosa dirne all'AI. Se il file e' di sicuro lui, e l'AI risponde senza averla fatta, la fa l'app."""
    if not tutte:
        return ""
    r = _la_richiesta(chiesto)
    c = stato["pagina_uguale"] = {"doc": doc, "tutte": tutte, "riga": sua_riga, "fatte": [], "sicura": quanto_e_suo(chiesto, doc) > 1, "resta_detto": bool(r and _resta(r)[1])}
    if c["sicura"]:
        promessa(stato)
    return nota(c)


def promessa(stato: dict) -> None:
    """Se l'AI risponde senza averla fatta, la fa l'app: anche se in quel file ha gia' scritto dell'altro. Con una chiamata nascono tutte."""
    from . import al_posto_suo   # solo qui: si appoggia a tante altre
    c = stato["pagina_uguale"]
    al_posto_suo.promessa(stato, [chiamata := pronta(c["doc"], c["tutte"][0])])
    stato["manca_di_sicuro"] = [*(stato.get("manca_di_sicuro") or ()), chiamata]


def _ritira(stato: dict, c: dict) -> None:
    for k in ("da_fare_lei", "manca_di_sicuro", "date_pronte"):
        if stato.get(k):
            stato[k] = [x for x in stato[k] if x not in [pronta(c["doc"], q) for q in c["tutte"]]]


def _e_questa(a: dict, q: dict) -> bool:
    """La chiamata dell'AI e' per quella pagina? Anche se la chiama «Anno 2027», o se la stava rifacendo riga per riga."""
    suo, da = liscio(str(a.get("foglio") or "")).strip(), liscio(str(a.get("uguale_a") or "")).strip()
    if suo == liscio(q["foglio"]):
        return True
    return a["che"] == "foglio" and (not da or da == liscio(q["uguale_a"])) and bool(da and not _forti(suo) or _forti(suo) & _forti(q["foglio"]) - _forti(q["uguale_a"]))


def sue(c: dict | None, a: dict) -> list[dict]:
    """Le pagine nuove, con la chiamata pronta o a modo suo: gli argomenti giusti, uno per pagina. [] = e' un'altra cosa, o a modo nostro non si e' potuto."""
    if not c or c.get("fatte") or c.get("rinuncia") or a.get("che") not in ("foglio", "aggiungi", "compila", "scrivi") or _solo(a.get("file")) != _solo(c["doc"]) or not any(_e_questa(a, q) for q in c["tutte"]):
        return []
    resta = str(a.get("resta") or "").strip().lower()
    suo = {"resta": resta} if resta in foglio_uguale.RESTA and not c.get("resta_detto") else {}   # quello che ha detto l'utente vale di piu'; se non ha detto niente, sceglie l'AI
    c["resta"] = resta if suo else c["tutte"][0]["resta"]
    return [{**{k: v for k, v in a.items() if k in ("pc", "cartella", "spiegazione", "azione", "vuote")}, "file": [c["doc"]], "che": "foglio", **q, **suo} for q in c["tutte"]]


def gia_fatta(c: dict | None, a: dict) -> str:
    """La seconda chiamata, per una pagina che l'app ha appena aggiunto insieme alle altre. Si dice una volta; poi decide il PC."""
    nome = next((n for n in (c or {}).get("fatte") or () if len(c["tutte"]) > 1 and a.get("che") == "foglio" and liscio(str(a.get("foglio") or "")) == liscio(n) and _solo(a.get("file")) == _solo(c["doc"]) and n not in c.setdefault("dette", [])), "")
    if not nome:
        return ""
    c["dette"].append(nome)
    return f"Il foglio «{nome}» c'e' gia': e' stato aggiunto un attimo fa, insieme a {_elenco([n for n in c['fatte'] if n != nome])}."


def _elenco(nomi: list[str]) -> str:
    return "«" + "», «".join(nomi) + "»"


def nota(c: dict) -> str:
    q, tutte = c["tutte"][0], [x["foglio"] for x in c["tutte"]]
    come = {"voci": "stesse voci, colonne, colori e formule, con le caselle da riempire vuote", "nomi": "stesse colonne, colori e formule, senza le righe", "tutto": "una copia intera"}[q["resta"]]
    chiamata = f"pc_foglio {json.dumps(pronta(c['doc'], q)[1], ensure_ascii=False)}"
    davanti = (f"LA PAGINA «{q['foglio']}» SI FA CON UNA CHIAMATA SOLA: {chiamata}. La copia" if len(tutte) == 1 else
               f"LE PAGINE {_elenco(tutte)} SI FANNO CON UNA CHIAMATA SOLA: {chiamata}. Da quella nascono tutte e {len(tutte)}: non ripeterla per le altre. Le copia")
    return ("\n\n" + ("" if c.get("sicura") else "Se il file dove la vuole e' questo: ") + f"{davanti} Jack da «{q['uguale_a']}»: {come}; le formule passano da sole alla pagina nuova e «{q['uguale_a']}» non si tocca. "
            "Non riscriverla riga per riga. Dopo, quello che l'utente ha gia' detto di scriverci (un importo, un nome) si mette nella pagina nuova con che=\"compila\", tutto in una chiamata.\n")


def dopo(stato: dict, a: dict, esiti: list[str], fallita: bool) -> str:
    """Che cosa dire all'AI quando si e' provato: quello che c'e', e che cosa resta da fare. a: la sua chiamata; esiti: uno per pagina, fin dove si e' arrivati; fallita: l'ultimo non e' riuscito."""
    c = stato["pagina_uguale"]
    c["fatte"] = [q["foglio"] for q in c["tutte"][:len(esiti) - fallita]]
    c["rinuncia"] = fallita   # a modo nostro non si puo': dalla prossima si fa quello che dice lei
    _ritira(stato, c)
    if fallita and not c["fatte"]:
        return esiti[-1]
    mancano = [q["foglio"] for q in c["tutte"][len(c["fatte"]):]]
    altre = ["\n".join(n for i, n in enumerate(e.split("\n")) if i == 0 or n.startswith("Queste formule")) for e in esiti[1:len(c["fatte"])]]
    detto = "\n".join([esiti[0], *altre])
    if mancano:
        return f"NON FATTO TUTTO: {_elenco(c['fatte'])} c'e' gia', ma {_elenco(mancano)} no, e all'utente va detto se resta cosi'. Il motivo: {esiti[-1]}\n{detto}"
    nome = c["tutte"][0]["foglio"]
    come = json.dumps({"file": c["doc"], "che": "compila", "foglio": nome, "righe": [c["riga"]]}, ensure_ascii=False) if c.get("riga") else f"che=\"compila\", «foglio»: «{nome}»"
    return detto + ("\nLe righe che avevi scritto tu non le ho messe: le voci ci sono gia', copiate." if a.get("righe") else "") + (
        f"\nAdesso in «{nome}» scrivi solo quello che l'utente ha detto lui, tutto in una chiamata ({come}: una riga per ogni voce, e dentro solo le colonne che ha detto); se non ha detto niente, hai finito: non riempire le altre caselle." if c["resta"] != "tutto" else "")
