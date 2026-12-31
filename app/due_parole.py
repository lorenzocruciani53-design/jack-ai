"""«Ristoranti pesce Lecce», «gommista Lecce», «mostre Lecce»: chi scrive a Jack come in un motore di ricerca (31/12/2026).

Detta per intero, «ristoranti di pesce a Lecce» la cerca l'app prima ancora dell'AI, e i controlli sulla risposta sanno che cosa voleva. Scritta cosi' no: di ventotto richieste vere due hanno avuto indietro cinque domande invece
dei risultati («in quale zona? che budget?»), e quattro una lista di siti da guardarsi da soli.
per_intero(): la stessa cosa in una frase che le altre regole sanno leggere, con le sue parole: «trovami ristoranti pesce a Lecce», «che mostre ci sono a Lecce», «quanto costa iphone 17», e per i film anche quando la frase
e' intera ma detta a modo suo: «stasera al cinema a Lecce cosa c'è?». "" = si capisce gia', o non si capisce che cosa vuole («fattura Lecce», «logo pizzeria Lecce»), e resta com'e'.
Solo regole, sul server. All'AI arriva quello che ha scritto lui."""
from __future__ import annotations

import re

from . import da_cercare, in_che_citta

_I = re.IGNORECASE
PAROLE, LUNGA = 9, 90
_PRIMA_DEL_POSTO = re.compile(r"(?:^|[\s'’])(?:a|ad|in|en|em|à|nach|im|von|di|da|dal|dalla|del|della|dell|dello|dei|nel|nella|nello|al|alla|all|allo|per|su|sul|sulla|verso|vicino|zona|centro|provincia|dintorni|presso|tra|fra|e|o|con|contro|vs|via|piazza|corso|viale|to|from|in|at|near|the)['’]?\s{0,2}\Z|[-/–:,.]\s{0,2}\Z", _I)
# «Recensioni hotel Milano», «telefono ristorante Roma»: puo' essere il suo nome. All'inizio no: «hotel Rimini 2 gennaio».
_FORSE_IL_SUO_NOME = re.compile(r"\S\s(?:hotel|albergo|ristorante|trattoria|osteria|pizzeria|bar|caff[eè]|cinema|teatro|villa|palazzo|stadio)\s\Z", _I)
# Fra due posti ci si va: «treni Lecce Roma domani». «Como Lecce» e' una partita.
_CI_SI_VA = re.compile(r"\b(?:tren[oi]|vol[oi]|aere[oi]|autobus|bus|pullman|corrier[ae]|traghett[oi]|aliscaf[oi]|flixbus|navett[ae])\b", _I)
_REGIONI = re.compile(r"(?:abruzzo|basilicata|calabria|campania|emilia|friuli|lazio|liguria|lombardia|molise|piemonte|puglia|sardegna|sicilia|toscana|trentino|umbria|veneto|salento|italia|svizzera|francia|spagna|germania|grecia|croazia|albania|austria)\b", _I)
_QUANTO_COSTA = re.compile(r"(?:prezz[oi]|cost[oi])\s+(?:d(?:i|el|ella|ello|ei|egli|elle)\s+|dell['’]\s?)?(?P<dopo>.+)|(?P<prima>\S.{0,88}?)\s(?:prezz[oi]|cost[oi])(?P<resto>(?:\s(?:oggi|adesso|2\d{3}))?)", _I)
# Il prezzo di una cosa che si riconosce: ha una sigla («iphone 17»), o sta fra quelle che si comprano. «Prezzo corretto», «costo lavoro» no.
_UNA_COSA = re.compile(rf"\d|\b(?:{da_cercare._PRODOTTI}|{da_cercare._DA_COMPRARE}|{da_cercare._TARIFFE}|{da_cercare._SERVIZI}|{da_cercare._POSTI}|benzina|gasolio|diesel|metano|gpl|pellet|luce|gas|oro|argento|rame|sigarette|farina|latte|olio|pane|caff[eè]|abbonament\w|bigliett\w|bollo|passaporto|patente|revisione|tagliando|vaccin\w)", _I)
_CHIEDE_A_LUI = re.compile(r"(?:\w{2,12}(?:mi|melo|mela|meli|mele|ci|celo)|fai|scrivi|crea|calcola|ordina\w*|confronta\w*|aggiungi|metti|apri|cerca|trova|mostra(?=\s+(?:i|gli|le|la|il|lo|un|una|uno|tutt\w|quant\w)\b|\s+l['’])|elenca|traduci|correggi|leggi|guarda|controlla|togli|cambia)\b|.*(?:%|\be\s+\w{3,}(?:ali|ale|ali|alo|ili|ila)\b)", _I)   # «fammi qualche esempio di hotel col prezzo» diventava «quanto costa fammi…»
_VALE = re.compile(r"(?:la\s+)?quotazion[ei]\s+(?:d(?:i|el|ella|ello|ei|egli|elle)\s+|dell['’]\s?)?(?P<cosa>\S.{2,60})|(?P<cambio>(?:tasso\s+di\s+)?cambio\s+.{0,20}?\b(?:euro|dollar[oi]|sterlin[ae]|yen|franc(?:o|hi)|yuan|lira|lire|rubl[oi]|coron[ae])\b.{0,30})", _I)
_CAMPIONATO = r"(?:serie\s+[abc]\d?|champions(?:\s+league)?|europa\s+league|conference\s+league|coppa\s+italia|premier\s+league|liga|bundesliga|ligue\s+1|mondial[ei]|europe[oi])"
_GARE = re.compile(rf"(?:calendario|partit[ae]|programma|anticip[oi]|posticip[oi]|giornata)\b.{{0,40}}\b{_CAMPIONATO}\b.{{0,40}}|{_CAMPIONATO}\b.{{0,40}}\b(?:calendario|partit[ae]|giornata|turno)\b.{{0,30}}", _I)
_MONETE = re.compile(r"(?:tasso|di|cambio|il|lo|la|del|della|dell['’]?euro|tra|fra|da|a|ad|in|con|contro|vs|e|euro|eur|usd|gbp|chf|dollar[oi]|sterlin[ae]|yen|franc(?:o|hi)|svizzer[oi]|yuan|lir[ae]|turc[ah]e?|rubl[oi]|coron[ae]|danes[ei]|svedes[ei]|norveges[ei]|cec(?:a|he)|american[oi]|canades[ei]|australian[oi]|ingles[ei]|"
                     r"oggi|adesso|ora|ieri|attuale|ufficiale|tempo|reale|bce|storico|grafico|andamento|20\d\d|\d[\d.,]*|€|\$|£)", _I)
_TRAFFICO = re.compile(r"(?:situazione\s+|info\s?)?(?:traffico|code)\s+(?:su(?:lla|ll['’])?\s*|in\s+)?(?P<dove>(?:autostrad[ae]\s+)?(?:a\s?\d{1,2}\b(?!\s*(?:giga|gb|mega|mb|euro|€|ore\b|minut|km|person))|tangenzial\w|raccordo|gra\b|autostrad\w).{0,40})", _I)
_E_SUO = re.compile(r"\b(?:letter[ae]|e-?mail|mail|pec|messaggi?\w?|appuntament\w|visit[ae]|promemoria|ricord\w*|volantin\w|logo|loghi|slogan|nom[ei]|curriculum|cv|sit[oi]|contratt\w|preventiv\w|fattur\w|ricevut\w|scontrin\w|modul\w|test[oi]|post|insegna|annunci\w?|foto|immagin\w|disegn\w|video|presentazion\w|tema|"
                    r"riassunt\w|storia|poesia|canzon\w|business|pian[oi]|progett\w|elench?\w?|elenco|list[ae]|listin\w|tabell\w|file|fogli\w?|document\w|cartell\w|excel|word|pdf|client\w|fornitor\w|dipendent\w|colleg\w|riunion\w|lavoro\s+(?:mio|nostro)|compleann\w|cena|pranzo|turn[oi](?!\s*$)|incass\w|margin\w|"
                    r"ricaric\w|fiss[oi]|variabil\w|personale|calcol\w{1,4}|formula|traduzion\w|codice|script|gioco|quiz|ricett\w|menu|menù|ok|grazie|ciao)\b", _I)
# La salute, chi sta male, chi e' in famiglia, e quello che l'app da sola non cerca: decide l'AI, come prima.
_DELICATA = re.compile(r"\b(?:abort\w*|gravidanz\w*|incint\w|fertilit\w|hiv|aids|sifilide|gonorrea|clamidia|herpes|tumor\w|cancro|leucemi\w|depress\w+|ansia|panico|suicid\w*|autolesion\w*|anoressi\w|bulimi\w|dipendenz\w|tossic\w+|alcolist\w|ludopat\w+|metadone|epatit\w|schizofreni\w|bipolar\w|autis\w+|disabil\w+|"
                       r"impotenz\w|eiaculaz\w+|erezion\w|viagra|violenz\w|violent\w|stupr\w|molest\w+|abus\w|stalking|usura\w*|debit[oi]|pignorament\w|escort|a\s+ore|erotic\w|sexy|porn\w*|drog\w+|cocain\w|eroina|hashish|marijuana|pistol\w|fucil\w|arm[ai]|esplosiv\w|fals[oaie]|contraffatt\w|rubat\w|"
                       r"mamma|pap[aà]|babbo|nonn[oaie]|figli\w?|marito|moglie|fidanzat\w|compagn[oa]|ex|suocer\w|nipot\w|zi[oae]|cugin\w|amic\w|vicin[oaie])\b", _I)
_IN_TV = re.compile(r"(?:guida|programmi|programma|palinsesto|film)\s+(?:in\s+)?tv\b\s*(?P<quando>.{0,30})", _I)
_ESTRATTI = re.compile(r"(?:ultim[aei]\s+)?(?:estrazion[ei]|numeri\s+(?:estratti|vincenti|usciti))\s+(?:d(?:el|i)\s+)?(?P<gioco>lotto|superenalotto|super\s?enalotto|10\s?e\s?lotto|simbolotto|million\s?day|eurojackpot)\b(?P<quando>.{0,20})", _I)
_EVENTI = re.compile(r"(?P<che>(?:event[oi]|concert[oi]|mostr[ae]|fier[ae]|sagr[ae]|mercatin[oi]|spettacol[oi]|festival)\b[^,]{0,30}?)\s+(?P<dove>(?:a|in)\s+\S.*)", _I)
_DI_CHE = re.compile(r"\b(corso|corsi|lezioni?|ripetizioni|insegnante|maestr[oa]|scuola(?=\s+(?:danza|ballo|musica|nuoto|lingue|inglese|cucina|teatro|canto|sci|surf|equitazione|recitazione|disegno)\b))\s+(?=[^\W\d_]{3,})(?!(?:di|d|per|a|ad|in|online|serali?|privat\w|estiv\w|gratis|gratuit\w)\b)", _I)
_SI_MANGIA = re.compile(r"(?:(?:la|il|una?|buon[ao]?)\s+)?(?:sushi|kebab|hamburger|poke|pizza|gelato|brunch|ramen|paella|tacos|piadin[ae]|panin[oi]|focaccia|pucci[ae]|pasticciott[oi]|cucina\s+\w{4,}|street\s+food|colazione|aperitivo|apericena)\b", _I)
_LAVORO = re.compile(r"(?:offert[ae]\s+)?(?:lavoro|lavori|stage|tirocini?o)\s+(?=.*\b(?:camerier\w|barist\w|commess\w|cuoc\w|aiuto\s+cuoco|pizzaiol\w|autist\w|corriere|magazzinier\w|opera[ii]\w?|impiegat\w|segretari\w|receptionist|infermier\w|oss|badant\w|colf|muratore|muratori|elettricist\w|idraulic\w|"
                     r"meccanic\w|saldator\w|programmator\w|contabil\w|parrucchier\w|estetist\w|educator\w|insegnant\w|marketing|part[\s-]?time|full[\s-]?time|stagional\w|estiv\w|notturn\w|weekend|da\s+casa|smart\s+working|senza\s+esperienza)\b)", _I)
_A_QUANDO = re.compile(r"(?<=[^\W\d_]\s)(?<!\ba\s)(?<!\bper\s)(?<!\bdi\s)(?<!\bprimo\s)(?<!\bfine\s)(?<!\binizio\s)(?=(?:capodanno|natale|pasqua|pasquetta|ferragosto|halloween|carnevale|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b)", _I)


def _coi_posti(t: str) -> str:
    """«ristoranti pesce Lecce» -> «ristoranti pesce a Lecce», «treni Lecce Roma» -> «treni da Lecce a Roma». "" = il posto non c'e', ce n'e' piu' d'uno, o la preposizione ce l'ha gia' messa lui."""
    if m := re.search(r"(?i)\bl['’]\s?aquila\b", t):   # «trovami un hotel a L'a Aquila»
        return "" if m.start() == 0 or _PRIMA_DEL_POSTO.search(t[:m.start()]) or _FORSE_IL_SUO_NOME.search(t[:m.start()]) else f"{t[:m.start()]}a {t[m.start():]}"
    dove = [m for m in in_che_citta._PAROLA.finditer(t) if in_che_citta._posti(m[0]) or _REGIONI.fullmatch(m[0])]
    if not dove or any(m.start() == 0 or _PRIMA_DEL_POSTO.search(t[:m.start()]) or _FORSE_IL_SUO_NOME.search(t[:m.start()]) for m in dove):
        return ""
    if len(dove) == 2 and _CI_SI_VA.search(t[:dove[0].start()]) and not t[dove[0].end():dove[1].start()].strip():
        return f"{t[:dove[0].start()]}da {dove[0][0]} a {t[dove[1].start():]}"
    return f"{t[:dove[0].start()]}{'in' if _REGIONI.fullmatch(dove[0][0]) else 'a'} {t[dove[0].start():]}" if len(dove) == 1 else ""


def _un_nome(t: str) -> bool:
    """«Dentista Verdolini Lecce»: chi sia lo sa lui, e decide l'AI come prima."""
    t = re.sub(r"(?i)\bl['’]\s?aquila\b", " ", t)
    return any(p[0].isupper() and not in_che_citta._posti(p) and not _REGIONI.fullmatch(p) for p in re.findall(r"[^\W\d_]{3,}", t)[1:])


def _risponde_a_jack(history) -> bool:
    """Jack gli aveva appena chiesto una cosa: «comune Lecce», «hotel Rimini» sono la risposta, non una ricerca nuova."""
    from . import azioni_pc, in_due_volte   # qui: stanno piu' in alto di questo
    ultima = next((m for m in reversed(list(history or ())) if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)), None)
    if not ultima or ultima["role"] != "assistant":
        return False
    return bool(azioni_pc.domanda_vera(ultima["content"]) or azioni_pc.chiede_un_dato(ultima["content"]) or in_due_volte._CHIEDE.search(in_due_volte._coda(ultima["content"])))


def _sui_film(t: str) -> str:
    """«che film danno a Lecce stasera», comunque l'abbia detto; "" se non chiede i film di una citta'."""
    from . import cerca_bene   # qui: si appoggia a mezzo programma
    if not (film := cerca_bene.che_danno(t)):
        return ""
    quando = re.search(r"(?i)\b(?:stasera|stanotte|oggi|domani(?:\s+sera)?|dopodomani|sabato|domenica|(?:luned|marted|mercoled|gioved|venerd)[iì])\b", t)
    return f"{film} {quando[0]}" if quando else film


def _la_frase(testo) -> str:
    """Quello che ha scritto in due parole, detto per intero. "" = non e' scritto cosi'."""
    if not isinstance(testo, str) or "\n" in (t := testo.strip()) or not 6 <= len(t) <= LUNGA:
        return ""
    t = " ".join(t.rstrip(" ?!.").split())
    if not 2 <= len(t.split()) <= PAROLE or da_cercare._HA_UN_VERBO.search(t) or re.search(r"[:;\"«»@/\\]|\d{5}", t) or _E_SUO.search(t) or _DELICATA.search(t):
        return ""
    if m := _IN_TV.fullmatch(t):
        return f"che cosa danno in tv {m['quando'] or 'stasera'}".strip()
    if m := _ESTRATTI.fullmatch(t):
        return f"che numeri sono usciti al {m['gioco'].lower()}{m['quando'] or ''}"
    from . import solo_il_viaggio   # qui: si appoggia a mezzo programma
    if (_VALE.fullmatch(t) or _GARE.fullmatch(t) or _TRAFFICO.fullmatch(t)) and solo_il_viaggio.dice_di_lui(t):   # «quotazione oro fede di Fulvio Verdolini», «traffico tangenziale Bari per la chemio»
        return ""
    if (m := _VALE.fullmatch(t)) and (m["cosa"] or all(_MONETE.fullmatch(p) for p in t.split())):   # «cambio residenza 16 euro», «cambio gomme invernali 40 euro»: non sono monete
        return f"quanto vale {m['cosa']}" if m["cosa"] and _UNA_COSA.search(da_cercare._piatto(m["cosa"])) else f"quanto vale il {m['cambio']}" if m["cambio"] else ""
    if _GARE.fullmatch(t) and not re.search(r"(?i)\bgiornat[ae]\s+(?:mondial|europe)", t):   # «giornata mondiale della terra»
        return f"che {t}" if t[:7].lower() == "partite" else f"che partite ci sono, {t}"
    if m := _TRAFFICO.fullmatch(t):
        return f"com'è il traffico {m['dove']}"
    con = _DI_CHE.sub(r"\1 di ", _coi_posti(t))
    if (m := _QUANTO_COSTA.fullmatch(con or t)) and not _CHIEDE_A_LUI.match(t):
        cosa = m["dopo"] or f"{m['prima']}{m['resto'] or ''}"
        cosa = re.sub(r"(?i)\b(spedi|invia|manda)(re|zione)\s+(?=pacc[oh])", lambda x: f"{x[0].rstrip()} {'di ' if x[2].lower() == 'zione' else ''}{'un ' if cosa[x.end():x.end() + 5].lower() == 'pacco' else ''}", cosa)   # «il pacco» e' il suo, «un pacco» uno qualunque
        return f"quanto costa {cosa}" if _UNA_COSA.search(da_cercare._piatto(cosa)) else ""
    if not con or _un_nome(t):
        return ""
    con = _A_QUANDO.sub("a ", con)
    if m := _EVENTI.fullmatch(con):
        return f"che {m['che']} ci sono {m['dove']}"
    if _SI_MANGIA.match(con):   # «sushi Milano», «pizza Lecce»
        return f"dove {'fare' if re.match(r'(?i)(?:colazione|aperitivo|apericena|brunch)', con) else 'mangiare'} {con}"
    if m := _LAVORO.match(con):   # «lavoro cameriere Lecce»
        return f"trovami offerte di {m[0] if m[0].lower().startswith(('stage', 'tiroc')) else 'lavoro '}{con[m.end():]}"
    if m := re.fullmatch(r"(?i)affitti\s+(?P<dove>(?:a|in)\s+\S+)", con):
        return f"trovami case in affitto {m['dove']}"
    forme = [con]
    if m := re.fullmatch(r"(\S.*?)\s+((?:a|in)\s+\S+)\s+(\S.*)", con):   # «affitto a Lecce bilocale» -> «affitto bilocale a Lecce»
        forme += [f"{m[1]} {m[3]} {m[2]}", f"{m[3]} {m[1]} {m[2]}"]
    return next((f"trovami {f}" for f in forme if any(da_cercare._tipo(x, da_cercare._piatto(x)) for x in (f, f"trovami {f}"))), "")


_GIA_CHIARA = re.compile(r"(?i)\b(?:che|quali|what|which)\s+(?:film|movies?)\b")


def per_intero(testo, history=()) -> str:
    """Per i controlli sulla risposta e per il PC (estranei._richiesta): tutto quello che ha scritto, piu' le parole che mancano."""
    if not isinstance(testo, str) or _risponde_a_jack(history):
        return ""
    t = " ".join(testo.split())
    if film := "" if _GIA_CHIARA.search(t) else _sui_film(t):
        from . import note_tradotte   # qui: come sopra
        dove = film.removeprefix("che film danno ")
        return (f"what movies are playing in {re.sub(r'^(?:a|in) ', '', dove)}? {t}" if note_tradotte._che_lingua(t) == "en" else f"{film}? {t}")
    return _la_frase(testo)


def accanto(frase: str) -> str:
    """In Jack Code: accanto alle due parole, che cosa vogliono dire. Un'AI piccola a «hotel Rimini 2 gennaio» rispondeva «la cartella della sessione si chiama cosi': cosa ti serve?» (31/12/2026)."""
    return f"\n\n(Scritto come in un motore di ricerca. Vuol dire: «{frase}». Cercalo tu adesso, e digli che cosa hai trovato.)"


def cerca(testo, adesso, history=()) -> "da_cercare.Ricerca | None":
    """Quello che si cerca prima dell'AI, coi divieti di sempre (da_cercare._da_sola). None = non e' scritta cosi', o decide l'AI."""
    if not isinstance(testo, str) or len(testo) > 140 or _risponde_a_jack(history):
        return None
    frase = _sui_film(" ".join(testo.split())) or _la_frase(testo)
    return da_cercare._da_sola(frase, adesso) or da_cercare._da_sola(frase.removeprefix("trovami "), adesso) if frase else None
