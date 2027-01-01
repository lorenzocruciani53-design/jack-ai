"""«Gli schemi, cioè i PDF, in Schemi, ma le cose da neonato in Neonato, che siano schemi o foto non importa»: ogni file nella sua cartella (26/12/2026).

Provando con un'AI vera: diciassette file di tre generi finiti tutti in «Schemi», e la lista che doveva restare li' spostata anche lei. Le regole prese dalle parole (in_ordine.py) bastano per «le foto in Foto»;
per «quelli sotto i 10 km in Facili», «una cartella per ogni operaio», «se riguarda tutto il palazzo in Comune» bisogna capire. Un'AI piccola, in mezzo a un lavoro lungo, si perde; alla stessa AI pero' si puo' fare
una domanda sola, con davanti i file e nient'altro: «di ognuno, in che cartella va?». Due volte, con la fila girata:
- vuole():     vuole tanti file divisi in piu' cartelle;
- domanda():   i messaggi per l'AI, con quello che si sa di ogni file (nome, peso, giorno, le prime parole);
- scelte():    la risposta riga per riga; un nome di cartella che non sta ne' nelle parole dell'utente, ne' nel file, ne' fra le cartelle che ci sono gia' non vale;
- d_accordo(): valgono le righe dette uguali tutte e due le volte. Le altre le decide chi fa il lavoro.
Gli spostamenti li scrive poi in_ordine.py, con le parole dell'utente per quello che non va toccato. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import asyncio
import re
import time

from . import cose_insieme, da_lasciare, di_che_parla, fatto_lingue, giorno_nel_nome, in_italiano, in_ordine, messaggi_lingue, nomi_da_esempio, vuole_fare
from .quale_riga import liscio

MASSIMO = 80       # di piu' non si chiede file per file
INSIEME = 40       # quanti in una domanda
A_GRUPPI = 14      # e quanti quando le cartelle le ha gia' nominate l'utente: con 24 file insieme un'AI piccola ne sbagliava tre (la mensa in «Casa»), e i nomi qui non possono venire diversi da un gruppo all'altro (27/12/2026)
TEMPO = 28
RESTA = "RESTA"
_NON_SO = "?"

_COSE = re.compile(r"\b(?:file|cartel\w|fot[oi]\w*|imagin\w|document\w|pdf|word|excel|scansion\w|modul[oi]|ricevut\w|scontrin\w|fat[ut]+r\w|contrat\w|bolet\w|video|audio|registrazion\w|spartit\w|verbal\w|disegn\w|relazion\w|tesi|curriculum|desktop|scaricat\w|download|"
                   r"scrivania|resocont\w|rendicont\w|sched[ae]|perizi\w|compit\w|ricet\w|map[ae]|model\w|schem\w|lavor\w|atestat\w|certificat\w|preventiv\w|leter\w|apunti|dispens\w|libr\w|ebok|brani|canzon\w|roba|carte|allegat\w|bol[ae]|esami|refert\w|ordini|pratiche|locandin\w|volantin\w|slide|present\w+|elaborat\w|progeti)\b")
_CRITERIO = r"(?:an[on]\w*|mes[ei]|stagion\w|tip[oi]|gener[ei]|client\w|fornitor\w|person\w|paes[ei]|cit\w*|class[ei]|clas[ei]|materi\w|argoment\w|autor\w|dat[ae]|giorn\w|progeto|progeti|cantier\w|categori\w|nome|cognome|famili\w|squadr\w|event\w|viagi\w|fase|fasi|formato|lingu\w|temi|tema|repart\w|allievo|alliev\w|alunn\w|corso|corsi|"
_CRITERIO += r"dipendent\w|operai\w|soci\w?|stanz\w|cas[ae]|condomin\w|animal\w|paziente|pazienti|artista|artisti|album|strument\w|colore|colori|misura|dimension\w|grandeza|spesa|spese|voce|voci|figli\w|citta)"
_CARTELLE_PER = re.compile(rf"\b(?:soto)?cartel\w,? (?:\w+ ){{0,3}}?(?:per|a) (?:ogni|ognun\w|ciascun\w|{_CRITERIO})\b|\b(?:una|uno) (?:cartela )?(?:divers\w |separat\w |nuov\w )?(?:per|a) (?:ogni|ognun\w|ciascun\w)\b|\bper (?:ogni|ciascun\w|ognun\w) (?:\w+ ){{1,3}}?(?:una|la sua|una sua) (?:soto)?cartela\b")
_TANTE_CARTELLE = re.compile(r"(?<!dele )(?<!nele )(?<!le )\b(?:due|tre|quatro|cinque|sei|sete|oto|\d{1,2}|piu'?|diverse) (?:soto)?cartele\b")
_CARTELLE_E = re.compile(r"(?i:(?<!delle )(?<!nelle )(?<!dalle )(?<!sulle )\bcartelle) ?:? (?:chiamate )?[«\"“]?[A-ZÀ-Ý][^.;:!?\n]{0,60}\b(?:e|o)\b")
# «Dividile in antipasti, primi, secondi e dolci»
_DIVISE_IN = re.compile(r"\b(?:divid\w*|sudivid\w*|separ\w*|smist\w*|ragrup\w*) (?:\w+ ){0,3}?(?:in|tra|fra) (?!(?:due|tre|quatro|parti|pagine|capitoli)\b)(?:\w+,? ){1,5}?(?:e|o) \w+")
# Dove stanno adesso, non dove vanno: «nella cartella Voli ci sono i biglietti», «che stanno in Vecchie», «rinomina Varie in Lettere».
_STA_LI_PRIMA = re.compile(r"\b(?:sta|stanno|stavano|sono|c'e'?|ci sono|c'era\w*|trov\w*|era|erano|guard\w*|legg\w*|prend\w*|cerc\w*|apr\w*|apri|spars\w|dic\w*|sembra|ho|hai|abbiamo|ha|hanno|avevo|rinomin\w*|chiam\w*|diventa\w*|traduc\w*|convert\w*|tutt[ei] insieme)\b[^,;:]*$")
_STA_LI_DOPO = re.compile(r"^[»\"”]?\s?,?\s?(?:ci (?:sono|stanno|sta|ho|tengo|abbiamo)|c'e'?|mescol\w*|stanno|sono|ho|(?:che|dove) (?:ho|abbiamo|tengo|sta|c'e'?|e'|si trova|trovi|vedi|uso))(?!\w)")
# «Sono tre anni che butto tutto nella cartella Uncinetto»: quello che si fa di solito, non quello che chiede adesso
_DI_SOLITO = re.compile(r"\b(?:butt[oa]|buttavo|buttiamo|metto|mettevo|mettiamo|salvo|salvavo|salviamo|scarico|scaricavo|tengo|tenevo|teniamo|accumul\w+|ammucchi\w+|(?:ho|abbiamo) (?:sempre )?(?:messo|buttato|salvato|infilato|lasciato|scaricato))\b[^,;:]*$")
# «In una cartella Da rifare»: una cartella che si chiama «Da» non c'e'
_A_META = re.compile(r"(?i)^(?:da|di|per|in|con|senza|non|gi[aà]|quasi|a|al|ai|alla|alle|dal|dalla|del|della)$")
_IL_SEGUITO = re.compile(r"[ \t]{1,3}((?:(?:il|lo|la|i|gli|le)[ \t]{1,3})?(?!(?:e|ed|o|che|anche|mentre|ma|però|perché|perche|quell\w|gli|le|i|la|il|lo)\b)[a-zà-ÿ]{2,}(?:[ \t]{1,3}(?!(?:e|ed|o|che|anche|mentre|ma|però|perché|perche|quell\w|gli|le|i|la|il|lo|se)\b)[a-zà-ÿ]{2,}){0,2})")
_DIVIDERE = re.compile(r"\b(?:divid\w*|suddivid\w*|sudivid\w*|separ\w*|smist\w*|ragrup\w*|organiz\w*|riorganiz\w*|catalog\w*|clasific\w*|distribu\w*|ordin\w*|riordin\w*|sistem\w*|met\w*|archivi\w*)\b")
_PER = re.compile(rf"(?<!giorno )(?<!uno )(?<!una )(?<!mese )(?<!ano )\b(?:per|in base al?\w{{0,2}}|secondo il|secondo la|a seconda del\w{{0,2}}) {_CRITERIO}\b")
# «Dividi il PDF in tre», «il capitolo 3 della tesi»: li' si divide un documento, non dei file in cartelle.
_UN_DOCUMENTO = re.compile(r"\b(?:divid\w*|separ\w*|spac\w*|spez\w*|tagli\w*) (?:\w+ ){0,2}?(?:il|lo|la|l'|questo|quel|un) ?(?:\w+ )?(?:pdf|documento|file|capitolo|tesi|relazione|libro|manuale|foglio|testo|tabela|video|audio|registrazione|fatura|bolet\w|conto|spesa|eredita)\b(?! (?:di|del\w{0,2}|dei) (?:foto|scansion|file))")
# «Ciascuna nella sua cartella», «se ogni gruppo avesse la sua cartellina», «i validi di qua e gli scaduti di là», «divise cliente per cliente», «una cartella per cantante»: la regola c'è, comunque si chiamino le cose
_LA_SUA = re.compile(r"\b(?:ciascun\w|ognun\w|ogni [a-z]{3,}(?: [a-z]{1,12}){0,3}?) (?:va |vada |vano |pero' |anche )?(?:nel\w{0,2}|in|con|ha|abia|avese|avra|ce l'ha|dentro|a|al\w{0,2})? ?(?:la |una |un )?(?:sua|propria|sua propria|cartel\w+ (?:sua|propria|a parte|divers\w)) ?(?:soto)?(?:cartel\w*)?")
_QUA_E_LA = re.compile(r"\b(?:di qua|da una parte|da un lato)\b[^.!?\n]{1,90}?\b(?:di la|dal'altra|da un'altra|dal'altro)\b")
_X_PER_X = re.compile(r"\b(?!(?:giorn|or[ae]|pas[oi]|poco|punt|rig|parol|pagin|capitol|fogli|volt|cas[ao]|minut|part)\w*\b)([a-z]{3,16}) per \1\b")
_SMISTA = re.compile(r"(?<!da )\b(?:ri)?smist\w+\b")
_NON_FILE = re.compile(r"\b(?:mail|e-mail|posta|mesag\w+|chat|notific\w+|chiamat\w+|abonament\w|apuntament\w)\b")
_PER_COSA = r"per (?!(?:favore|piacere|cortesia|m[ei]|t[ei]|lui|lei|noi|voi|loro|domani|ogi|staser\w|matin\w|sera|notte|sempre|ora|adeso|prim\w|esempi\w|caso|quant\w|quest\w|quel\w*|cui|non|via|finta|ben\w|forza|intant\w|scuola|lavoro|casa|natale|pasqua|tut\w|tant\w|molt\w|poch\w|un\w?|il|lo|la|i|gli|le|due|tre|quatro|cinque|cento)\b|[a-z]*[aei]r(?:e|l[aeio]|mi|ci|si)\b)[a-z]{4,}\b"
_DIVISE_PER = re.compile(rf"\b(?:divid\w*|divis[ie]|sudivid\w*|sudivis[ie]|separ\w*|ripart\w*|ragrup\w*|sistemat[ie]|ordinat[ie]|organiz\w*|clasific\w*|catalog\w*|distribu\w*) (?:\w+ ){{0,5}}?(?:{_PER_COSA}|per {_CRITERIO}\b)")
# Le stesse frasi nelle altre lingue, sempre con la parola «cartella» vicina
_ALTRE = re.compile(
    r"(?i)\b(?:(?:a|one|own|separate|new|different) (?:sub)?folder (?:each|for each|for every|per)|(?:sub)?folders (?:for each|for every|per|by)|(?:each|every) (?:\w+ ){1,4}?(?:in|into|to|gets?|has) (?:its|their|his|her) own (?:sub)?folder|(?:sort|split|divide|group|organi[sz]e|file|separate|arrange)\w* (?:\w+ ){1,7}?(?:by|into)|"
    r"(?:sous-)?dossier (?:chacun|par|pour chaque|différent)|chaque (?:\w+ ){1,4}?dans (?:son|un|le) (?:propre )?(?:sous-)?dossier|(?:rang|tri|class|regroup|répart|sépar|divis)\w* (?:\w+ ){0,7}?(?:par|en|dans) \w+|"
    r"(?:für jede\w*|pro) (?:\w+ ){1,3}?(?:ein\w* )?(?:eigene\w* )?(?:unter)?ordner|nach \w+ (?:\w+ ){0,2}?(?:aufteil|sortier|ordn|trenn|gruppier|aufgeteilt|sortiert|getrennt)\w*|jede\w* (?:\w+ ){1,4}?in (?:seinen|ihren|einen|den|das) (?:eigenen )?(?:unter)?ordner|"
    r"(?:sub)?carpeta (?:por|para cada|cada un[oa])|cada (?:\w+ ){1,4}?(?:a|en) (?:la|su) (?:propia )?carpeta|(?:orden|clasific|separ|divid|agrup|repart)\w* (?:\w+ ){0,7}?(?:por|en) \w+|"
    r"(?:sub)?pasta (?:por|para cada|cada)|cada (?:\w+ ){1,4}?(?:na|em) (?:sua )?(?:própria )?pasta|(?:organiz|separ|divid|agrup|arrum)\w* (?:\w+ ){0,7}?(?:por|em) \w+)\b")
_CARTELLA_ALTROVE = re.compile(r"(?i)\b(?:(?:sub)?folders?|(?:sous-)?dossiers?|(?:unter)?ordner\w?|(?:sub)?carpetas?|(?:sub)?pastas?)\b")
_UNA_PER = re.compile(rf"\b(?:una|la) (?:soto)?cartel\w+ {_PER_COSA}")
_ELENCO_DI_CARTELLE = re.compile(r"\b(?:due|tre|quatro|cinque|sei|sete|oto|\d{1,2}) (?:soto)?cartele ?: ?[a-z][^.;:!?\n]{1,40}(?:,| e )")


# «Crea una cartella per ogni mese», «mettimi nei Documenti una cartella per ogni anno», «set up folders for each month»: vuole solo le cartelle, e i file che ci sono li' non li deve toccare nessuno.
_FA_LE_CARTELLE = re.compile(r"(?i)\b(?:crea\w*|creami|fai|fam+i|fare|prepara\w*|apri\w*|voglio|vorrei|servono|servirebbero|met+imi|mettimi|aggiungi\w*|set up|create|make|add|mach\w*|erstell\w*|leg\w*|fais|crée\w*|prépare\w*|crea|haz\w*|cria\w*|faz\w*|faça)\b")
_LI_MUOVE = re.compile(r"(?i)\b(?:divi[ds]\w*|sud+ivi[ds]\w*|smist\w*|separ\w*|spost\w*|mett[aei]\w*|metici\w*|metterci|sistem\w*|(?:ri)?ordin\w*|(?:ri)?organi[zs]\w*|raggrup\w*|archivi\w*|butta\w*|infil\w*|ripart\w*|distribu\w*|classific\w*|catalog\w*|vann?o|dentro (?:le|i|gli|tutt\w)|raccogl\w*|"
                       # «vorrei che gli schemi andassero in Schemi», «le scarpine le voglio in una cartella Neonato»: non chiede solo le cartelle (26/12/2026)
                       r"(?:vadano|and(?:ass|rebb|rann)\w+|fini(?:scano|ssero|ranno)|st(?:iano|essero)|l[aeio] (?:voglio|vorrei|volevo)) (?:\w+ ){0,3}?(?:in|nell\w?|dentro)|"
                       r"sort\w*|split\w*|divide\w*|move\w*|put\w*|group\w*|arrang\w*|file (?:the|my|them|all|each)|aufteil\w*|sortier\w*|ordn\w*|verschieb\w*|leg \w+|trenn\w*|rang\w*|tri\w{1,4}|class\w*|déplac\w*|répart\w*|clasific\w*|muev\w*|pon\w*|reparte\w*|agrup\w*|mov\w*|arrum\w*|coloca\w*)\b")
_LI_COPIA = re.compile(r"(?i)\b(?:copi[ae]\w*|duplica\w*|copy\w*|kopier\w*|stamp\w*|print\w*)\b")


# «Tutti mischiati», «di qua… di là»: i file da dividere ci sono, anche se dice solo «fai due cartelle»
_MISCHIATI = re.compile(r"(?i)\b(?:mischiat\w|mescolat\w|insieme|mucchio|confusion\w|caos|macello|casino|disordine|rovesciat\w|spars\w|ammucchiat\w|alla rinfusa|di qua|da una parte|mixed|messy?|together|durcheinander|mélang\w+|mezclad\w+|revuelt\w+|misturad\w+)\b")
# «Per ogni opera fai un file di testo dentro Cartellini»: file nuovi, non quelli che ci sono
_UN_FILE_NUOVO = re.compile(r"(?i)\b(?:fai|fam+i|crea\w*|prepara\w*|scriv\w*) (?:\w+ ){0,3}?(?:un|uno|una) (?:file|document\w|fogli\w|lettera|testo|cartellin\w)\b")


# «Una cartella per ogni negozio, coi suoi resoconti»: non le vuole vuote (27/12/2026)
_COL_SUO_DENTRO = re.compile(r"(?i)\bcartell\w{1,5} (?:per|a) (?:ogni|ognun\w|ciascun\w)\b[^.;:!?\n]{0,60}?(?:\bco(?:i|n i|n le|n gli|lle|gli) (?:suoi|sue|propri|proprie)\b|\bcon (?:dentro|tutt[iaeo])\b)")
_LI_METTE_LUI = re.compile(r"(?i)\bl[ie] (?:metto|sposto|sistemo|divido|infilo) (?:poi |dopo )?(?:io|da sol[oa])\b")


def _solo_le_cartelle(chiesto: str) -> bool:
    if _LI_METTE_LUI.search(chiesto[:6000]) or _UN_FILE_NUOVO.search(chiesto[:6000]) and not _LI_MUOVE.search(chiesto[:6000]):
        return True
    if _MISCHIATI.search(chiesto[:6000]) or _COL_SUO_DENTRO.search(chiesto[:6000]):
        return False
    senza = re.sub(r"(?i)\bmett?i(?:mi|ci)? (?:dentro |(?:\w+ ){0,4}?(?<!\bin )(?<!\bdentro ))(?:una|un'altra|due|tre|\d{1,2}) (?:sotto)?cartell[ae]\b|"
                   r"\bmett?i(?:mi|ci)? (?:la|il|lo|un|una|quest[oa]|quel|quell[oa]) (?:\w+ ){1,2}?(?:in|dentro) (?:una|un'altra) (?:sotto)?cartella\b(?! (?:per|a) (?:ogni|ciascun|ognun))", " ", chiesto[:6000])
    # «mettimi nei Documenti una cartella per ogni anno»: solo le cartelle. «Metti le foto in una cartella per ogni cliente» le vuole spostate; «mettimi la fattura Bellini in una cartella Pagate» e' un file solo
    return bool((_FA_LE_CARTELLE.search(chiesto) or senza != chiesto[:6000]) and not _LI_MUOVE.search(senza))


def _una_regola(chiesto: str, t: str) -> bool:
    """La frase dice da sola che i file vanno divisi, senza nominare le cartelle una per una."""
    if _NON_FILE.search(t) and "cartel" not in t and " file" not in t:
        return False
    cose = [m[0] for m in _COSE.finditer(t) if not m[0].startswith("cartel")]
    if (m := _LA_SUA.search(t)) and "cartel" in m[0] or _QUA_E_LA.search(t) and (cose or "cartel" in t or _DIVIDERE.search(t) or "sta" in t):
        return True
    if _ELENCO_DI_CARTELLE.search(t) or _SMISTA.search(t) and (cose or "cartel" in t or t.count(",") >= 2):
        return True
    if _X_PER_X.search(t) and (re.search(r"\bdivi[ds]\w*|separ\w*|ragrup\w*|smist\w*", t) or "cartel" in t and _DIVIDERE.search(t)):
        return True
    if (m := _UNA_PER.search(t)) and cose and not re.search(rf"\b{re.escape(m[0].split()[-1][:4])}", " ".join(p for p in re.findall(r"[A-ZÀ-Ý]\w+", chiesto)).lower()):   # «una cartella per Marta» e' una sola
        return True
    return bool(_DIVISE_PER.search(t) and "cartel" in t)




def vuole(chiesto) -> bool:
    """Tanti file, in due o piu' cartelle, con una regola che ha detto lui."""
    if not isinstance(chiesto, str) or not chiesto.strip() or _solo_le_cartelle(chiesto) or _LI_COPIA.search(chiesto[:6000]) and not _LI_MUOVE.search(chiesto[:6000]):
        return False
    if fatto_lingue.lingua(chiesto) not in ("", "it"):
        if _CARTELLA_ALTROVE.search(chiesto[:6000]) and _ALTRE.search(" ".join(re.sub(r"[,;:]", " ", chiesto[:6000]).split())) and not re.match(r"(?i)\A\W*+(?:how|what|why|can i|should i|comment|pourquoi|quel|wie|warum|was|cómo|por qué|qué|como|por que|o que)\b", chiesto):
            return True
        chiesto = in_italiano.traduci(chiesto)
    t = vuole_fare._piatta(chiesto[:6000])
    if _UN_DOCUMENTO.search(t):
        return False
    if _una_regola(chiesto, t) and not vuole_fare.solo_sapere(chiesto):
        return True
    if not _COSE.search(t) or not vuole_fare.fare(chiesto):
        return False
    if _CARTELLE_PER.search(t) or _CARTELLE_E.search(chiesto[:6000]) or _DIVISE_IN.search(t) or _TANTE_CARTELLE.search(t) and (_DIVIDERE.search(t) or len(nomi(chiesto)) >= 2 or re.search(r"\b(?:fai|fami|crea\w*|voglio|vorei|prepar\w*|servono)\b", t)):
        return True
    if _DIVIDERE.search(t) and _PER.search(t):
        return "cartel" in t or not re.search(r"\b(?:per data di|foglio|excel|tabela|colon[ae]|righe|elenco|lista|\w+\.(?:xlsx?|csv|txt|docx?))\b|^\W*ordina\w* (?:i file|le foto|i document\w)", t)   # «ordina le foto per data» e' come si vedono
    return len(nomi(chiesto)) >= 2 and not re.search(r"\b(?:rinomin\w*|cambi\w*|sostitu\w*|coreg+\w*|scriv\w*|agiorn\w*|aggiorn\w*|traduc\w*)\b", t)


def nomi(chiesto) -> list[str]:
    """Le cartelle che nomina, dove dice di mettere qualcosa: «i moduli in Moduli, le foto in Foto». Non quelle dove le cose stanno adesso."""
    fuori, testo = [], str(chiesto or "")[:6000]
    insieme, posti = cose_insieme.spartite(testo), in_ordine.posti(testo)
    for m in in_ordine._DOVE.finditer(testo):
        if any(da <= m.end() and m.start() < a for da, a, *_x in insieme):   # «dividile in Belle e Brutte»: ci pensa l'elenco, qui sotto
            continue
        nome = " ".join((m["a"] or m["b"] or "").split()).strip(" .,'’")
        if m["b"] and _A_META.match(nome):
            if not (x := _IL_SEGUITO.match(testo, m.end())):
                continue
            nome = f"{nome} {x[1]}"
        prima = liscio(re.split(r"[.;:!?\n]", testo[max(0, m.start() - 160):m.start()])[-1])
        if in_ordine._CI_FA_LE_CARTELLE.search(prima) or _DI_SOLITO.search(prima) or nome in posti and in_ordine._QUELLA.match(m[0]):
            continue
        if re.search(r"\bcartella [\w'-]+(?: [\w'-]+)? (?:dentro|di|in|che sta in|nella|nel)?\s*$", prima) and fuori:   # «nella cartella Carte dentro Cantieri»: e' una sola
            continue
        ci_mette, dopo = re.search(r"\b(?:mett|spost|port|infil|rimett|vanno|va)\w*\b(?! (?:in ordine|a posto|un po' d'ordine))[^,;:]*$", prima), liscio(testo[m.end():m.end() + 40])
        if _STA_LI_PRIMA.search(prima) and not ci_mette or _STA_LI_DOPO.match(dopo) and not (ci_mette and re.match(r"^[»\"”]?\s?,?\s?(?:che|dove) ", dopo)):   # «metti le foto in Foto che sta sul desktop»: ci vanno
            continue
        if nome and not in_ordine._NON_CARTELLE.match(nome) and liscio(nome) not in {liscio(x) for x in fuori}:
            fuori.append(nome)
    return fuori + [n for n in cose_insieme.nomi(testo) if liscio(n) not in {liscio(x) for x in fuori}]


# ---- quello che si sa di ogni file

_RIGA = re.compile(r"(?m)^- (?P<n>[^\n]+?) — (?P<peso>[\d.,]{1,9} ?\w{1,6})(?:, (?P<quando>\d{1,2}/\d{1,2}/\d{4}))?")
_CARTELLA = re.compile(r"(?m)^- (?P<n>[^\n]+?)/(?: \(|\s*$)")
_NIENTE = re.compile(r"^(?:scan\w*|scansion\w*|img|image|immagine|dsc\w*|doc|docs|document\w*|file|files|foto|photo|pic|copia|copy|nuovo|nuova|new|untitled|senza|titolo|screenshot|whatsapp|pdf|word|allegato|allegati|attachment|download|definitiv\w*|finale|final|bis|ultim\w*|"
                     r"attestat\w*|certificat\w*|ricevut\w*|fattur\w*|scontrin\w*|modul\w*|contratt\w*|corso|corsi|bollett\w*|bolla|bolle|letter\w*|verbal\w*|stampa|prova|varie|pagina|page|mail|email)$")


def fatti(elenco: str) -> dict[str, tuple[str, str]]:
    """{nome: (peso, giorno)} dalle righe dell'elenco."""
    return {m["n"]: (m["peso"].strip(), m["quando"] or "") for m in _RIGA.finditer(str(elenco or ""))}


def cartelle_li(elenco: str) -> list[str]:
    return [m["n"] for m in _CARTELLA.finditer(str(elenco or ""))][:60]


def e_questa(chiesto, cartella: str) -> bool:
    """La cartella di cui parla: una sua parola sta nella richiesta («Uncinetto», «Scaricati» per Download). Se la richiesta non ne nomina nessuna, va bene quella che sta guardando.
    «La cartella Lana sul desktop»: il Desktop no. Si dividevano i file del Desktop, e quando arrivava la cartella giusta era troppo tardi (26/12/2026)."""
    from . import divisa_dall_app   # solo qui: si appoggia a questo
    ultima, detto = liscio(re.split(r"[\\/]", str(cartella or "").rstrip("\\/"))[-1]), liscio(chiesto)
    if ultima in divisa_dall_app.ferme(chiesto):
        return False
    if re.fullmatch(r"downloads?|scaricati|desktop|scrivania|documenti|documents", ultima):
        return not divisa_dall_app.ne_nomina_un_altra(chiesto) and bool(re.search(r"\b(?:download|scaricat|scaricament)" if ultima.startswith(("down", "scar")) else r"\b(?:desktop|scrivania)" if ultima.startswith(("desk", "scri")) else r"\bdocument", detto))
    parole = [p for p in re.findall(r"[^\W_]{3,}", ultima) if p not in ("cartella", "della", "delle", "dei", "del")]
    return any(p[:max(4, len(p) - 1)] in detto for p in parole) or not re.search(r"\bcartell[ae]\s+[«\"“]?(?-i:[A-ZÀ-Ý])", str(chiesto or ""))


def muti(file: list[str], leggibile) -> list[str]:
    """Quelli che dal nome non dicono niente («scan0021.pdf», «attestato (2).pdf»): si guarda dentro."""
    return [f for f in file if leggibile(f) and not any(len(p) >= 3 and not _NIENTE.match(p) for p in re.findall(r"[^\W\d_]+", liscio(f.rpartition(".")[0])))]


# ---- la domanda

_COSA_FARE = """L'utente vuole che i file di una cartella siano divisi in piu' cartelle. Il tuo compito e' uno solo: dire di OGNI file in che cartella va, seguendo le parole dell'utente.
Rispondi solo con una riga per file, nello stesso ordine, scritta cosi':
numero = nome della cartella
Regole:
- i nomi delle cartelle sono quelli che ha detto l'utente. Se ha chiesto «una cartella per ogni...», il nome e' quello della persona, dell'anno o della cosa di quel file, scritto sempre nello stesso modo;
- un'eccezione dell'utente vale piu' della regola generale («ma quelli di... vanno in...», «anche se...»);
- scrivi RESTA se l'utente ha detto di non toccarlo, di lasciarlo dov'e', o se non c'entra con nessuna cartella;
- scrivi ? se da quello che vedi non si puo' capire. Non tirare a indovinare.
Niente altro: ne' spiegazioni, ne' titoli."""


def _breve(t, n: int) -> str:
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else t[:n].rstrip() + "…"


def _breve_col_fondo(t, n: int) -> str:
    """Il principio e la fine: in una lettera chi scrive si firma in fondo. «Cara Livia, ecco com'e' andata… Un caro sal…»: di quale negozio fosse stava scritto due parole dopo (27/12/2026)."""
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else f"{t[:n - 90].rstrip()} … {t[-90:].lstrip()}"


def _dove_si_puo(chiesto, elenco: str) -> list[str]:
    """Le cartelle che ci sono gia' li' dentro, senza quelle che non vuole toccate: «la cartella Mercatino non toccarla» era fra quelle dove mettere i file (26/12/2026)."""
    from . import divisa_dall_app
    ferme = divisa_dall_app.ferme(chiesto)
    return [c for c in cartelle_li(elenco) if liscio(c) not in ferme]


def _dette(chiesto, cartella: str) -> list[str]:
    """Le cartelle dette dall'utente dove mettere le cose, senza quella che si divide."""
    ultima = liscio(re.split(r"[\\/]", cartella.rstrip("\\/"))[-1])
    tutte = [*nomi(chiesto), *(r["in"] for r in in_ordine.regole(chiesto))]
    return [n for i, n in enumerate(tutte) if liscio(n) != ultima and liscio(n) not in map(liscio, tutte[:i])][:12]


_DATA_INTERA = re.compile(r"(?<!\d)(?:\d{1,2}[/.-]\d{1,2}[/.-]((?:19|20)\d\d)|((?:19|20)\d\d)-\d\d-\d\d|\d{1,2}[°º]? (?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)[a-z]{0,7} ((?:19|20)\d\d))(?!\d)", re.I)


def anno_di(testo) -> str:
    """L'anno di un documento, dalle date intere che ci sono scritte: «Ricevuta del 03/12/2025». "" = non si vede, o sono di anni diversi. «Anno scolastico 2025/2026» non e' una data."""
    anni = {next(filter(None, m)) for m in _DATA_INTERA.findall(str(testo or "")[:6000])}
    return anni.pop() if len(anni) == 1 else ""


def _dell_anno(chiesto) -> tuple[str, set[str]] | None:
    """«Quelle del 2025 in Vecchie»: («Vecchie», {"2025"}). None = non c'e' una regola cosi', o ce n'e' piu' d'una."""
    regole = [(r["in"], anni) for r in in_ordine.regole(chiesto) if (anni := {x for x in r.get("stringe") or () if in_ordine._UN_ANNO.fullmatch(x)})]
    return regole[0] if len(regole) == 1 else None


def l_anno_decide(chiesto, no: dict[str, list[str]], testi: dict | None) -> dict[str, str]:
    """Una lettura dice «Vecchie» e l'altra «Salute», e il documento e' proprio del 2025: con l'anno scritto dentro i pareri per Vecchie sono due (27/12/2026, la fattura del dentista era finita in Salute)."""
    if not (d := _dell_anno(chiesto)):
        return {}
    return {f: d[0] for f, dette in no.items() if any(liscio(c) == liscio(d[0]) for c in dette) and anno_di((testi or {}).get(f)) in d[1]}


_INTESTATO = re.compile(r"(?im)\bintestat[oaie](?: a)?[ \t]{0,3}:[ \t]{0,4}([^\n]{2,80})")


def intestate(chiesto, file: list[str], testi: dict | None) -> dict[str, str]:
    """«Quelle intestate a mio marito in una cartella Tommaso», e dentro c'e' «Intestata a: Tommaso Rinaldi»: non c'e' niente da chiedere (27/12/2026, la gita del figlio pagata da lui era finita fra le cose dei ragazzi).
    Solo se il nome della cartella e' quello dell'intestatario, e «quelle» sono tutte. Se vale anche l'eccezione dell'anno non si sa quale vince: decide chi legge."""
    regole = in_ordine.regole(chiesto)
    sue = [r for r in regole if not r.get("tutto") and not r.get("resto") and any(p.startswith("intestat") for p in (*(r.get("parole") or ()), *(r.get("stringe") or ())))]
    if len(sue) != 1 or not (nome := set(_parole(sue[0]["in"]))):
        return {}
    r, anno, fuori = sue[0], _dell_anno(chiesto), {}
    altrui = {p for x in regole if x is not r for p in (*(x.get("parole") or ()), *(x.get("stringe") or ())) if len(p) > 2}
    solo = {p for p in (*(r.get("parole") or ()), *(r.get("stringe") or ())) if p in altrui and not p.startswith("intestat")}   # «le fatture in Fatture, quelle intestate a Marta in Marta»: sono fatture
    if len([x for x in regole if x is not r and not x.get("resto")]) >= 2 and re.match(r"\W{0,4}(?:per[oò]'?|ma|invece|tranne)\b", str(r["detto"]), re.I):   # «le spese in Salute, la scuola in Ragazzi. Però quelle intestate a…»: e' un'eccezione a tutte
        solo = set()
    for f in file:
        testo = str((testi or {}).get(f) or "")[:6000]
        chi = {tuple(_parole(x)) for x in _INTESTATO.findall(testo)}
        if len(chi) == 1 and nome <= set(chi.pop()) and not (anno and anno_di(testo) in anno[1]) and (not solo or any(p in liscio(f"{f} {testo}") for p in solo)):
            fuori[f] = r["in"]
    return fuori


def contro_l_anno(chiesto, dette: dict[str, str], testi: dict | None) -> dict[str, list[str]]:
    """«Quelle del 2025 in Vecchie»: un documento di un altro anno messo in Vecchie, o uno del 2025 messo altrove, si riguarda. {file: [le due cartelle fra cui scegliere]}. Non decide: l'eccezione potrebbe valere solo per alcune cose."""
    if not (d := _dell_anno(chiesto)):
        return {}
    (li, anni), fuori = d, {}
    for f, c in dette.items():
        anno = anno_di((testi or {}).get(f))
        if anno and c not in (RESTA, _NON_SO) and (anno in anni) != (liscio(c) == liscio(li)):
            fuori[f] = list(dict.fromkeys([c, li]))
    return fuori


def domanda(chiesto, cartella: str, file: list[str], elenco: str = "", testi: dict | None = None, fra: dict | None = None) -> list[dict]:
    """I messaggi per l'AI. fra: {file: [cartelle]} quando si tratta solo di scegliere fra due."""
    sa, testi, la, dette = fatti(elenco), testi or {}, _dove_si_puo(chiesto, elenco), _dette(chiesto, cartella)
    righe, con_l_anno = [], bool(in_ordine._UN_ANNO.search(str(chiesto or "")))
    con_il_giorno = giorno_nel_nome.serve(chiesto, *testi.values())   # le lezioni registrate, e l'orario della settimana (1/1/2027)
    for i, f in enumerate(file, 1):
        peso, quando = sa.get(f, ("", ""))
        if con_il_giorno and (giorno := giorno_nel_nome.quando(f)):   # la data del file e' quella in cui e' stato copiato: qui confonderebbe
            quando = giorno
        anno = anno_di(testi.get(f)) if con_l_anno else ""
        righe.append(f"{i}. {f}" + (f" ({', '.join(x for x in (peso, quando) if x)})" if peso or quando else "") + (f" — e' del {anno}" if anno else "") + (f" — dentro c'e' scritto: «{_breve_col_fondo(testi[f], 330)}»" if testi.get(f) else "")
                     + (f" — scegli fra: {' / '.join(fra[f])}" if fra and fra.get(f) else ""))
    spiega = "".join(f"\n\n«{f}», NOMINATO DALL'UTENTE, DICE:\n{_breve(t, 1500)}" for f, t in list(legenda(chiesto, testi).items())[:2] if f not in file)   # alla terza domanda l'orario non c'era piu'
    return [{"role": "system", "content": _COSA_FARE},
            {"role": "user", "content": f"L'UTENTE HA CHIESTO:\n{_breve(chiesto, 3000)}\n\nLA CARTELLA: {cartella}" + (f"\nCARTELLE CHE CI SONO GIA' LI' DENTRO: {', '.join(la)}" if la else "") + (f"\nCARTELLE CHE HA NOMINATO L'UTENTE: {', '.join(dette)}" if len(dette) > 1 else "") + spiega + f"\n\nI FILE ({len(file)}):\n" + "\n".join(righe)
             + f"\n\nAdesso le {len(file)} righe, «numero = cartella»:"}]


# ---- la risposta

_NUMERO = re.compile(r"[^\w\n]{0,6}+(\d{1,3})(?!\d)")
_UGUALE = re.compile(r"=>|->|[=→]")
_ORNAMENTI = re.compile(r"^[\s«\"“”'*`_/\\]+|[\s»\"“”'*`_./\\]+$")


def scelte(risposta, file: list[str]) -> dict[str, str]:
    """{file: cartella}, RESTA o «?». Un numero detto due volte in modo diverso non vale."""
    fuori: dict[str, str] = {}
    for riga in str(risposta or "")[:20000].splitlines()[:600]:
        if not (m := _NUMERO.match(riga[:400])) or not 1 <= (n := int(m[1])) <= len(file):
            continue
        resto = riga[m.end():400].strip()
        if u := _UGUALE.search(resto):
            detta = resto[u.end():]
        elif resto[:1] in tuple(":.)-") or resto[:3] == "**:":
            detta = resto.lstrip("*:.)- ")
        else:
            continue
        c = _ORNAMENTI.sub("", re.sub(r"(?i)^(?:nella |in )?cartella\s+", "", _ORNAMENTI.sub("", detta)))
        if not c:
            if "?" not in detta:
                continue
            c = _NON_SO
        f = file[n - 1]
        c = RESTA if liscio(c) in ("resta", "restano", "resta li", "resta dov'e", "non toccare", "nessuna", "lascia") else c
        fuori[f] = c if fuori.get(f, c) == c else _NON_SO
    return fuori


def _parole(t) -> list[str]:
    return re.findall(r"[^\W_]+", liscio(t))


_LEGANO = frozenset("di del della dello dei degli delle e ed a da in il lo la i gli le per con d l and of the".split())


def legenda(chiesto, testi: dict | None) -> dict[str, str]:
    """I file che l'utente ha nominato perche' dicono come dividere gli altri: «c'e' anche orario.txt con le lezioni», «l'elenco e' in clienti.xlsx» (1/1/2027)."""
    detto = f" {' '.join(_parole(str(chiesto or '')[:6000]))} "
    return {f: t for f, t in (testi or {}).items() if str(t or "").strip() and re.search(r"(?i)\.(?:txt|md|csv|docx?|odt|xlsx?|ods|pdf)$", f) and len(p := " ".join(_parole(f.rpartition(".")[0]))) >= 4 and f" {p} " in detto}


def _ammessa(nome: str, chiesto, f: str, testo: str, quando: str, esistono: list[str], spiega: frozenset = frozenset()) -> bool:
    """Un nome di cartella vero: ogni sua parola l'ha detta l'utente, o sta nel file, o nell'elenco che ha nominato lui (spiega), o e' una cartella che c'e' gia'."""
    if len(nome) > 80 or liscio(nome) in {liscio(x) for x in esistono}:
        return len(nome) <= 80
    parole, detto, suo = [p for p in _parole(nome) if p not in _LEGANO], _parole(chiesto), set(_parole(f)) | set(_parole(testo)) | set(re.findall(r"\d+", quando))
    if not parole:
        return False
    radici = {in_ordine._radice(p) for p in detto} | set(detto)
    numeri = {int(n) for n in [*quando.split("/")[1:2], *("".join(m) for m in _DATA_IN_CIFRE.findall(f"{f} {testo[:20000]}"))]}   # «14/01/2026» e' gennaio: «gennaio» non era ammesso, e la ricevuta restava senza cartella (26/12/2026)
    mesi = {liscio(m) for m, n in nomi_da_esempio._MESI.items() if n in numeri}
    return all(p in suo or p in mesi or p in spiega or in_ordine._radice(p) in radici or any(len(p) >= 4 and d.startswith(p[:max(4, len(p) - 2)]) for d in detto) or p.isdigit() and any(p in x for x in suo) for p in parole)


_DATA_IN_CIFRE = re.compile(r"(?<![\d./-])\d{1,2}[./-](\d{1,2})[./-](?:\d{4}|\d{2})(?!\d)|(?<!\d)(?:19|20)\d\d[-_./]?(0[1-9]|1[0-2])(?:[-_./]?(?:0[1-9]|[12]\d|3[01]))?(?!\d)|(?<![\d./-])(0?[1-9]|1[0-2])[-_./](?:19|20)\d\d(?!\d)")


def _da_li(c: str, elenco: str) -> str:
    """«Attestati/Marco Bruni», detto della cartella Attestati, e' «Marco Bruni»: contava come un altro posto, e sette attestati su otto restavano senza cartella (26/12/2026)."""
    if c in (RESTA, _NON_SO):
        return c
    dentro = [liscio(x) for x in re.split(r"[\\/]", nomi_da_esempio.nell_elenco(elenco)[0]) if x]
    pezzi = [x for x in re.split(r"[\\/]", c) if x.strip()]
    for k in range(len(pezzi), 0, -1):
        if [liscio(x) for x in pezzi[:k]] == dentro[-k:]:   # il nome della cartella e basta: «Universita'» per quattordici file di «Universita'» non era «restano li'», era non aver capito (26/12/2026)
            return "/".join(pezzi[k:]) or _NON_SO
    return "/".join(pezzi)


_PER_PERSONA = re.compile(r"\b(?:(?:ogni|ciascun\w|ognun\w|per|a|al\w{0,2}) (?:singol\w )?(?:person\w|operai\w|dipendent\w|alunn\w|allievo|alliev\w|student\w+|pazient\w|soci\w?|colleg\w+|colabor\w+|figli\w|ragaz\w|bambin\w|inquilin\w|condomin[oi]|candidat\w|volontari\w?|atlet\w|giocator\w)|nome e (?:il |col )?cognome|cognome e (?:il |col )?nome)\b")
_NOMI = messaggi_lingue.NOMI | frozenset("""denis omar elvira ivana leonardo viola mirco igor ezio assunta concetta antonino calogero nunzia immacolata luigina teresina graziella mariella wanda vanda irma ines norma olga nives loris
walter moreno ivano ivo fiorella fiorenza liliana lidia livia lina nella ada ida elda alda gilda iole ugo italo lino dino mino tullio remo romolo renzo lorenza oreste orlando orazio osvaldo oscar otello ottavio pierina pierluigi piergiorgio
gianni giancarlo gianfranco giampaolo giampiero gianpiero gianmarco gianluigi annamaria annarita mariarosa mariangela rosaria rosetta rossella rosella""".split())
_PRIMA_IL_COGNOME = re.compile(r"\bcognome e (?:il |col )?nome\b|\bprima il cognome\b|\bper cognome\b")


def _come_persona(parole: tuple, chiesto_piatto: str, modi: dict[str, int], per_persona: bool) -> str:
    """Fra «Bruni Marco» e «Marco Bruni»: prima il nome, o come ha detto l'utente. Se c'e' un modo solo, e non ha chiesto niente, resta quello."""
    scelto = max(modi, key=lambda x: (modi[x], x[:1].isupper(), x))
    parti = scelto.split()
    if "/" in scelto or not 2 <= len(parti) <= 3 or len(modi) < 2 and not (per_persona and "cognome" in chiesto_piatto):
        return scelto
    noti = [liscio(p) in _NOMI for p in parti]
    if noti[0] == noti[-1]:
        return scelto
    prima_il_cognome = bool(_PRIMA_IL_COGNOME.search(chiesto_piatto))
    return scelto if noti[0] != prima_il_cognome else " ".join([parti[-1], *parti[:-1]] if noti[-1] else [*parti[1:], parti[0]])


def una_per_persona(stato: dict, chiesto, a: dict) -> tuple[dict, str]:
    """(gli argomenti, la nota). «Bruni Marco» e «Marco Bruni», una cartella per ogni persona: sui documenti il nome era scritto in due modi, e le cartelle sono diventate sette invece di quattro (27/12/2026).
    Quello che poi va in quella tolta va nell'altra."""
    azione, stesse, chi = a.get("azione"), stato.setdefault("stessa_cartella", {}), lambda n: tuple(sorted(_parole(str(n))))
    if azione == "crea_cartella" and isinstance(a.get("nomi"), list) and 2 <= len(a["nomi"]) <= 200 and all(isinstance(n, str) for n in a["nomi"]):
        gruppi: dict[tuple, dict[str, int]] = {}
        for n in a["nomi"]:
            if 2 <= len(n.split()) <= 3 and "/" not in n and "\\" not in n:
                gruppi.setdefault(chi(n), {}).setdefault(" ".join(n.split()), 1)
        piatta, tolte = liscio(str(chiesto or "")[:6000]), []
        for k, modi in gruppi.items():
            if len(modi) > 1 and any(liscio(p) in _NOMI for p in k):
                resta = _come_persona(k, piatta, modi, True)
                tolte += [(n, resta) for n in modi if n != resta]
        if tolte:
            stesse.update({liscio(n): r for n, r in tolte})
            nuovi = list(dict.fromkeys(stesse.get(liscio(" ".join(n.split())), n) for n in a["nomi"]))
            return {**a, "nomi": nuovi}, " (" + "; ".join(f"«{n}» e «{r}» sono la stessa persona: ho fatto solo «{r}»" for n, r in tolte[:12]) + ". I suoi file vanno tutti li'.)"
    elif azione in ("sposta", "copia") and stesse and isinstance(a.get("in"), str):
        davanti, barra, ultima = a["in"].replace("\\", "/").rstrip("/").rpartition("/")
        if r := stesse.get(liscio(" ".join(ultima.split()))):
            return {**a, "in": davanti + barra + r}, ""
    return a, ""


def controllate(chiesto, dette: dict[str, str], elenco: str = "", testi: dict | None = None) -> dict[str, str]:
    """Le stesse, con i nomi che non si sa da dove vengono cambiati in «?», e lo stesso nome scritto sempre uguale («bruni marco» e «Marco Bruni»)."""
    from . import divisa_dall_app
    sa, testi, la, piatta = fatti(elenco), testi or {}, _dove_si_puo(chiesto, elenco), vuole_fare._piatta(str(chiesto or "")[:6000])
    ferme, solo_queste = divisa_dall_app.ferme(chiesto), cose_insieme.solo_queste(chiesto)
    spiega = frozenset(p for t in legenda(chiesto, testi).values() for p in _parole(t[:20000]) if not p.isdigit())
    dette_da_lui = {tuple(sorted(p for p in _parole(n) if p not in _LEGANO)): n for n in _dette(chiesto, "")} if solo_queste else {}

    def buona(c: str, f: str) -> bool:
        if liscio(re.split(r"[\\/]", c)[0]) in ferme or da_lasciare.solo_qui(chiesto, c):   # «i file della tesi lasciali lì»: una cartella «Tesi» non l'ha chiesta
            return False
        if solo_queste and tuple(sorted(p for p in _parole(c) if p not in _LEGANO)) not in dette_da_lui and not {p for p in _parole(c) if p not in _LEGANO} <= set(_parole(solo_queste)):
            return False   # «una per ogni materia, cioe' chimica e latino»: «Inglese» non l'ha chiesta nessuno
        return all(_ammessa(x, chiesto, f, testi.get(f, ""), sa.get(f, ("", ""))[1], la, spiega) for x in re.split(r"[\\/]", c))
    dette, per_persona = {f: _da_li(c, elenco) for f, c in dette.items()}, bool(_PER_PERSONA.search(piatta))
    if per_persona and any(set(_parole(c)) & _NOMI for c in dette.values()):   # «calendario corsi 2027.pdf» in «calendario corsi 2027»: non e' di nessuno, e resta li'
        dette = {f: RESTA if c not in (RESTA, _NON_SO) and not set(_parole(c)) & _NOMI and (re.search(r"\d", c) or liscio(c) == liscio(f.rpartition(".")[0])) and liscio(c) not in liscio(chiesto) else c for f, c in dette.items()}
    buone = {f: c if c in (RESTA, _NON_SO) or buona(c, f) else _NON_SO for f, c in dette.items()}
    modi: dict[tuple, dict[str, int]] = {}
    for c in buone.values():
        if c not in (RESTA, _NON_SO):
            modi.setdefault(tuple(sorted(_parole(c))), {}).setdefault(c, 0)
            modi[tuple(sorted(_parole(c)))][c] += 1
    come = {k: next((x for x in la if tuple(sorted(_parole(x))) == k), _come_persona(k, piatta, v, per_persona)) for k, v in modi.items()}   # noqa: B023
    return {f: c if c in (RESTA, _NON_SO) else come[tuple(sorted(_parole(c)))] for f, c in buone.items()}


def d_accordo(una: dict[str, str], altra: dict[str, str]) -> tuple[dict[str, str], dict[str, list[str]]]:
    """(quelli detti uguali, {file: [le due cartelle]} per gli altri). Chi in una non c'e', o e' «?», non e' d'accordo."""
    sicuri, no = {}, {}
    for f in {**una, **altra}:
        a, b = una.get(f, _NON_SO), altra.get(f, _NON_SO)
        if a != _NON_SO and sorted(_parole(a)) == sorted(_parole(b)):
            sicuri[f] = a
        else:
            no[f] = list(dict.fromkeys(x for x in (a, b) if x != _NON_SO))
    return sicuri, no


def col_nome_scritto(chiesto, no: dict[str, list[str]], testi: dict) -> dict[str, str]:
    """«Una cartella per ogni negozio»: una lettura dice «La Credenza di Ada», l'altra «Galleria Levante». Il nome della cartella viene da li' dentro: vale quello che c'e' scritto, se e' uno solo."""
    if not _PER_OGNI.search(vuole_fare._piatta(str(chiesto or "")[:6000])):
        return {}
    fuori = {}
    for f, dette in no.items():
        scritte = set(_parole(f"{f} {testi.get(f) or ''}"))
        ci_sono = [c for c in dette if c not in (RESTA, _NON_SO) and (sue := {p for p in _parole(c) if p not in _LEGANO}) and sue <= scritte]
        if testi.get(f) and len(ci_sono) == 1 and len(_parole(ci_sono[0])) >= 2:
            fuori[f] = ci_sono[0]
    return fuori


_NON_UN_NOME = re.compile(r"\b(?:fattur|ricevut|resocont|riepilog|riassunt|rendicont|estratt|document|elenc|list[ae]\b|nota\b|note\b|preventiv|bollett|scontrin|contratt|verbal|modul|registr|tabell|foglio|report|gentil|spett|egregi|oggetto|buongiorno|buonasera|salve|ciao|car[oaie]\b|"
                          r"invoice|receipt|statement|summary|dear|hello|rechnung|beleg|facture|re[cç]u|factura|recibo)", re.I)


def _in_cima(testo) -> str:
    """Come si chiama chi l'ha scritto, dalla prima riga: «CASA VERDOLINI - Oggetti per la casa»."""
    riga = next((r for x in str(testo or "")[:1500].splitlines() if (r := re.sub(r"^\[Foglio: [^\]]{1,60}\]", "", x).strip(" \t|*#"))), "")
    return " ".join(re.split(r"\s[-–—|·]\s|[,;(]", riga)[0].split())


def dalla_testa(chiesto, file: list[str], sicuri: dict[str, str], testi: dict) -> dict[str, str]:
    """«Una cartella per ogni negozio», e i nomi su cui le letture sono d'accordo stanno nella prima riga dei documenti: anche quello che manca e' scritto li' (27/12/2026: «La Credenza di Ada», in cima al suo foglio, e
    un'AI vera aveva detto «Tosi», che e' l'utente). Ci vogliono due nomi diversi trovati cosi', e una prima riga che sia un nome."""
    if not _PER_OGNI.search(vuole_fare._piatta(str(chiesto or "")[:6000])):
        return {}
    in_cima = {c for f, c in sicuri.items() if c not in (RESTA, _NON_SO) and _parole(c) and _parole(_in_cima(testi.get(f)))[:len(_parole(c))] == _parole(c)}
    if len({liscio(c) for c in in_cima}) < 2:
        return {}
    fuori = {}
    for f in file:
        nome = _in_cima(testi.get(f))
        if 2 <= len(nome.split()) <= 6 and len(nome) <= 50 and re.match(r"[^\W\d_]", nome) and not re.search(r"\d|[:.!?€@]", nome) and not _NON_UN_NOME.search(nome) and nome.split()[-1][:1].isupper():
            fuori[f] = next((c for c in sicuri.values() if _parole(c) == _parole(nome)), _voce(nome, False))
    return fuori


def gemelli(file: list[str], sicuri: dict[str, str], testi: dict) -> dict[str, str]:
    """«mensa febbraio.pdf» in Ragazzi, e di «mensa ottobre.pdf» le letture non sono d'accordo: stessa intestazione, stesso nome a parte il mese (27/12/2026: finita in Salute). Va dove stanno tutte le sue gemelle; se le
    gemelle stanno in posti diversi (una e' del 2025, una e' del marito) non si sa."""
    def chi(f):
        riga = next((r for x in str(testi.get(f) or "")[:1500].splitlines() if (r := " ".join(re.sub(r"^\[Foglio: [^\]]{1,60}\]|\d+", " ", x).strip(" \t|*#").lower().split()))), "")
        nome = next((p for p in re.findall(r"[^\W\d_]+", f.rpartition(".")[0].lower()) if len(p) > 3), "")
        return (riga, nome) if len(riga.split()) >= 2 and nome else None
    dove: dict = {}
    for f, c in sicuri.items():
        if k := chi(f):
            dove.setdefault(k, set()).add(c)
    return {f: next(iter(dove[k])) for f in file if (k := chi(f)) and len(dove.get(k, ())) == 1 and next(iter(dove[k])) not in (RESTA, _NON_SO)}


# ---- quando sta scritto dentro ai documenti, lo sa il codice

# «Partecipante: Galli Denis», «Cliente: Edil Nord srl»
_ETICHETTA = re.compile(r"(?m)^[ \t>*•-]{0,4}+([^\W\d_][^:\n]{1,40}?)[ \t]{0,3}:[ \t]{1,4}+([^\s:][^\n]{1,80})$")
_PER_OGNI = re.compile(r"\b(?:soto)?cartel\w{1,6}\b(?: (?!per\b|a\b|e\b|con\b)[\w']{1,20}){0,3}? (?:per|a) (?:(?:ogni|ciascun\w?|ognun\w) (?:singol\w )?)?([a-z]{4,20})\b|"
                       r"\bper (?:ogni|ciascun\w?) (?:singol\w )?([a-z]{4,20})\b(?: [\w']{1,20}){0,6}? (?:soto)?cartel\w{1,6}\b")
_PERSONE = re.compile(r"(?:person|operai|dipendent|lavorat|alun|aliev|student|pazient|soci|coleg|colaborat|figli|ragaz|bambin|inquilin|condomin|candidat|volontari|atlet|giocator|iscrit|corsist)\w{0,5}\Z")
# Di chi e' il documento: «Docente», «Responsabile» e «Firma» sono di un altro, e qui non ci sono apposta.
_DI_CHI = re.compile(r"(?:partecipant\w|corsist\w|nominativ\w|cognome e nome|nome e cognome|nome|lavorat\w{1,5}|dipendent\w|operai\w|intestat\w{1,5}(?: a)?|rilasciat\w a|asistit\w|pazient\w|alun\w|aliev\w|student\w{1,5}|iscrit\w|candidat\w|soci\w?|"
                     r"atlet\w|giocator\w|teserat\w|inquilin\w|condomin\w|beneficiari\w|proprietari\w|participant|student|patient|employee|name|full name)\Z")
_CONTORNO = frozenset("nome del dela delo del' di il la lo ragione sociale cognome e dati n".split())
_TITOLI = re.compile(r"(?i)\A(?:(?:sig|signora|signor|dott|dottor|dottoressa|dr|ing|geom|avv|arch|prof|spett|gent)(?:\.? ?(?:ra|na|ssa|mo|ma|le))?\.? {1,3}){1,2}+(?=[^\W\d_]{2})")
_DOPO_IL_NOME = re.compile(r" ?[,;(|]| [-–—] | (?:nat[oa]|cod(?:ice)?\.? fisc|c\.? ?f\.?|p\.? ?iva|tel)\b", re.I)


def _voce(v: str, persona: bool) -> str:
    """«Sig. GALLI DENIS, nato a Latina» -> «Galli Denis»: buono per il nome di una cartella."""
    v = " ".join(v.split())
    v = " ".join(re.sub(r'[\\/:*?"<>|]+', " ", _DOPO_IL_NOME.split(_TITOLI.sub("", v) if persona else v)[0]).split()).strip(" .")[:60]
    return v.title() if persona and v.isupper() else v


def _nome_e_cognome(v: str, chiesto_piatto: str, prima_il_cognome: bool) -> str:
    """«Galli Denis» -> «Denis Galli», o al contrario se l'ha detto l'utente. Se nessuno dei due e' un nome che si conosce, vale come sono scritti gli altri."""
    parti = v.split()
    noti = [liscio(p) in _NOMI for p in parti]
    cognome_prima = noti[-1] if noti[0] != noti[-1] else prima_il_cognome
    if "cognome" not in chiesto_piatto or not 2 <= len(parti) <= 3 or cognome_prima == bool(_PRIMA_IL_COGNOME.search(chiesto_piatto)):
        return v
    quanti = 2 if len(parti) == 3 and sum(noti) == 2 and noti[1] else 1   # «Rossi Maria Grazia»
    return " ".join([*parti[-quanti:], *parti[:-quanti]] if cognome_prima else [*parti[quanti:], *parti[:quanti]])


def uno_per_uno(chiesto) -> bool:
    """«Una cartella per ogni persona»: di chi e' un attestato lo dice il foglio, non il nome del file. Si aprono anche quando quel nome sembra dire qualcosa («corso.pdf»). L'anno, il mese e il tipo si vedono da fuori."""
    m = _PER_OGNI.search(vuole_fare._piatta(str(chiesto or "")[:6000]))
    return bool(m) and not re.match(r"ogni|ciascun|ognun|mes[ei]|giorn|setiman|stagion|tip[oi]|format|estension|data|date|dimension|grandez|lingu", m[1] or m[2])


def scritto_dentro(chiesto, file: list[str], testi: dict | None, elenco: str = "") -> dict[str, str]:
    """{file: cartella}, letta nei documenti: «una cartella per ogni operaio», e dentro c'e' «Partecipante: Galli Denis»; «una per cliente», e c'e' «Cliente: Edil Nord». Vuoto = non si vede con certezza.
    Provando con un'AI vera, sette attestati finiti in «Scarti», una cartella che nessuno aveva nominato (26/12/2026)."""
    piatta, testi = vuole_fare._piatta(str(chiesto or "")[:6000]), testi or {}
    m, letti = _PER_OGNI.search(piatta), [f for f in file if str(testi.get(f) or "").strip()]
    if not m or len(letti) < 2:
        return {}
    cosa = m[1] or m[2]
    persone, radice, voci = bool(_PERSONE.match(cosa)), in_ordine._radice(cosa), {}
    for f in letti:
        sue: dict[str, str] = {}
        for k, v in _ETICHETTA.findall(str(testi[f])[:6000]):
            sue.setdefault(" ".join(vuole_fare._piatta(k).replace("/", " e ").split()), v)
        if persone and sue.get("nome") and sue.get("cognome"):   # su due righe
            sue["nome"] = f"{sue['nome']} {sue.pop('cognome')}"
        for k, v in sue.items():
            if len(v := _voce(v, persone)) > 1:
                voci.setdefault(k, {})[f] = v
    buone = {}
    for k, v in voci.items():
        if len(v) * 10 < len(letti) * 4 or len({liscio(x) for x in v.values()}) < 2:   # in pochi documenti, o uguale dappertutto: non e' quella
            continue
        if [in_ordine._radice(p) for p in k.split() if p not in _CONTORNO] == [radice]:
            buone[k] = 2
        elif persone and _DI_CHI.match(k) and sum(2 <= len(x.split()) <= 4 and bool(set(_parole(x)) & _NOMI) for x in v.values()) * 10 >= len(v) * 6:
            buone[k] = 1
    if not buone:
        return {}
    meglio = max((p, len({liscio(x) for x in voci[k].values()})) for k, p in buone.items())
    quali = [k for k, p in buone.items() if (p, len({liscio(x) for x in voci[k].values()})) == meglio]
    if len(quali) != 1:
        return {}
    dette = voci[quali[0]]
    if persone:
        come = [[liscio(p) in _NOMI for p in v.split()] for v in dette.values()]
        prima_il_cognome = sum(x[-1] and not x[0] for x in come) > sum(x[0] and not x[-1] for x in come)
        dette = {f: _nome_e_cognome(v, piatta, prima_il_cognome) for f, v in dette.items()}
        for f in letti:   # «Si attesta che DENIS GALLI…»: e' uno di loro, e uno solo
            parole = set(_parole(testi[f]))
            if f not in dette and len(chi := {v for v in dette.values() if set(_parole(v)) <= parole}) == 1:
                dette[f] = chi.pop()
    return {f: c for f, c in controllate(chiesto, dette, elenco, testi).items() if c not in (RESTA, _NON_SO)}


# ---- dal principio alla fine

def d_arrivo(chiesto, ultima: str) -> bool:
    """«Foto», in «le foto in Foto, i PDF in Carte»: li' le cose ci vanno. «Butto tutto nella cartella Lana… fai le cartelle dentro Lana»: li' ci sono gia'."""
    tutte = [liscio(x) for x in nomi(chiesto)]
    if liscio(ultima) not in tutte:
        return False
    volte = len(re.findall(rf"(?<!\w){re.escape(liscio(ultima))}(?!\w)", re.sub(r"\s+", " ", liscio(chiesto))))
    return tutte[0] != liscio(ultima) or volte < 2 and not re.search(rf"\bcartella\s+[«\"“]?{re.escape(liscio(ultima))}\b", liscio(chiesto))


def serve(stato: dict, chiesto, elenco: str) -> bool:
    """Questa e' la cartella da dividere, e le regole prese dalle parole non bastano per tutti i suoi file."""
    from . import divisa_dall_app   # solo qui: si appoggia a questo
    cartella, file = nomi_da_esempio.nell_elenco(elenco)
    if not cartella or not 3 <= len(file) <= MASSIMO or "\n… altri " in str(elenco) or cartella in stato.setdefault("in_quale", []) or stato.get("dividi_a_vuoto", 0) >= 3 or not vuole(chiesto) or not e_questa(chiesto, cartella):
        return False
    if d_arrivo(chiesto, re.split(r"[\\/]", cartella.rstrip("\\/"))[-1]) or any(cartella.startswith(x.rstrip("\\/") + "/") for x in stato["in_quale"]):   # sta guardando una di quelle nuove
        return False
    if divisa_dall_app.le_divide_il_pc(stato, chiesto, cartella, file):   # «le foto per anno»: la data la legge il PC, e adesso le sposta l'app
        return False
    o = stato.get("in_ordine") or {}
    return not (o.get("cartella") == cartella and (o.get("decisa") or o.get("con_regole") and len(in_ordine.regole(chiesto)) >= 2 and set(file) <= {*o.get("sicuri", []), *o.get("fermi", []), *o.get("dove", {})}))


def _del_suo_tipo(chiesto, lette: dict[str, str], sue: dict[str, str]) -> dict[str, str]:
    """«borsa a rete appunti.txt» fra gli schemi, e «gli schemi, cioè i PDF»: in una cartella fatta per un tipo di file un altro tipo non ci va, e vale quello che dicono le parole dell'utente (l'ha sbagliato un'AI vera, 26/12/2026).
    «foto gita.pdf» in Foto resta, che si chiama foto; e se dice «Neonato», che e' detta a parole, vale lei. sue: {file: dove lo mettono le regole}."""
    if len(lette) >= 6 and len({liscio(c) for c in lette.values()}) < 2:   # tutti nello stesso posto: non ha capito, e non si aggiusta
        return lette
    per_tipo = {liscio(r["in"]): r for r in in_ordine.regole(chiesto) if r["tipo"] and not r["parole"] and not r["resto"]}

    def non_ci_va(f: str, c: str) -> bool:
        gambo, _punto, est = f.rpartition(".")
        intero, r = liscio(gambo or f), per_tipo[c]
        return est.lower() not in r["tipo"] and not any(in_ordine._ha(re.findall(r"[^\W\d_]+", intero), intero, p) for p in [*r["nome"], *map(in_ordine._radice, _parole(c))])
    return {f: sue[f] if f in sue and liscio(c) in per_tipo and non_ci_va(f, liscio(c)) else c for f, c in lette.items()}


async def dividi(stato: dict, chiesto, elenco: str, testi: dict, leggi, chiedi) -> tuple[dict[str, str], dict[str, list[str]]]:
    """({file: cartella o RESTA}, {file: [cartelle fra cui non si sa]}). leggi: apre dei file, e torna {nome: quello che c'e' scritto}. chiedi: la domanda all'AI (messaggi, quanto puo' scrivere, se la seconda volta).
    In stato["da_dividere"]["sicuri"] restano i file con due pareri uguali, o decisi da una regola o da un documento: quelli li sposta l'app (divisa_dall_app.py)."""
    cartella, file = nomi_da_esempio.nell_elenco(elenco)
    stato.setdefault("in_quale", []).append(cartella)
    stato["da_dividere"] = {"cartella": cartella, "file": file}   # se poi non se ne muove nessuno: mai_spostati.py

    async def di(quali: list[str], fra=None, altra: bool = False) -> dict[str, str]:
        detto = await chiedi(domanda(chiesto, cartella, quali, elenco, testi, fra), 400 + 18 * len(quali), altra)
        return _del_suo_tipo(chiesto, controllate(chiesto, scelte(detto, quali), elenco, testi), o.get("va_in") or {})

    o = stato.get("in_ordine") or {}
    o = o if o.get("cartella") == cartella and o.get("con_regole") else {}
    certe = {**{f: o["va_in"][f] for f in o.get("sicuri") or [] if f in o["va_in"]}, **{f: RESTA for f in o.get("fermi") or []}}   # «le foto in Foto»: di quelle non c'e' niente da chiedere
    una = {f: c for f, c in (o.get("va_in") or {}).items() if f not in (o.get("deboli") or ())}   # quello che si e' capito dalle parole e' gia' un parere
    scritte = {**{f: _da_li(m, elenco) for f, m in giorno_nel_nome.dall_orario(chiesto, file, testi).items()}, **scritto_dentro(chiesto, file, testi, elenco)}   # la lezione di lunedi' alle nove la dice l'orario (1/1/2027)
    sue = {**certe, **intestate(chiesto, [f for f in file if f not in certe], testi), **scritte, **in_ordine.davanti(chiesto, file)}   # «le scarpine in Neonato, che siano schemi o foto non importa»: queste non si chiedono (26/12/2026)
    chi_sa = in_ordine.forse_davanti(chiesto, file) | da_lasciare.incerti(da_lasciare.cose(chiesto), file)   # «quelli importanti lasciali lì»: due letture d'accordo non bastano
    file = [f for f in file if f not in sue]
    stato["da_dividere"]["sicuri"] = [f for f in sue if f in certe or f not in chi_sa]
    if not file:
        return sue, {}
    quanti = A_GRUPPI if len(_dette(chiesto, cartella)) >= 2 and not _PER_OGNI.search(vuole_fare._piatta(str(chiesto or "")[:6000])) else INSIEME
    quanti = -(-len(file) // -(-len(file) // quanti))   # 16 file: due domande da otto, non una da quattordici e una da due
    a_pezzi = lambda x: [x[i:i + quanti] for i in range(0, len(x), quanti)]  # noqa: E731
    domande = [(x, False) for x in a_pezzi(file)] + [(x[::-1], True) for x in a_pezzi([f for f in file if f not in una])]   # dove le parole dicono gia' la loro, basta un parere
    da_quando = time.monotonic()
    risposte = await asyncio.gather(*(di(x, altra=a) for x, a in domande))
    if any(risposte) and not all(risposte) and time.monotonic() - da_quando < TEMPO * 0.7:   # una delle due ha detto subito di no: si richiede, se no il parere resta uno solo
        mute = [i for i, r in enumerate(risposte) if not r]
        for i, r in zip(mute, await asyncio.gather(*(di(domande[i][0], altra=not domande[i][1]) for i in mute))):
            risposte[i] = r
    if not any(risposte) and scritte:
        return sue, {f: [] for f in file}
    if not any(risposte):   # nessuno ha risposto in tempo: alla prossima occhiata si richiede, invece di lasciar perdere (26/12/2026)
        stato["in_quale"].remove(cartella)
        stato["dividi_a_vuoto"] = stato.get("dividi_a_vuoto", 0) + 1
        return {}, {}
    prima = {f: c for r, (_x, a) in zip(risposte, domande) if not a for f, c in r.items()}
    seconda = {f: c for r, (_x, a) in zip(risposte, domande) if a for f, c in r.items()}
    un_parere = set()   # quelli con un parere solo
    for r, (x, a) in zip(risposte, domande):
        if not r and any(f in (prima if a else seconda) for f in x):   # a quella domanda non ha risposto nessuno: vale l'altra
            una_, altra = (seconda, prima) if a else (prima, seconda)
            un_parere |= {f for f in x if f in altra and f not in una_ and f not in una}
            una_.update({f: altra[f] for f in x if f in altra and f not in una})
    seconda.update({f: c for f, c in una.items() if f in file})
    sicuri, no = d_accordo(prima, seconda)
    for f, c in {**col_nome_scritto(chiesto, no, testi), **di_che_parla.corregge(chiesto, testi, sicuri, no), **l_anno_decide(chiesto, no, testi)}.items():   # «Corso di nuoto» fra le spese mediche: che il nuoto e' uno sport lo sa il codice
        sicuri[f] = c
        no.pop(f, None)
    for f, due in contro_l_anno(chiesto, sicuri, testi).items():   # erano d'accordo, ma l'anno scritto dentro dice un'altra cosa
        no[f] = due
        sicuri.pop(f)
    no = {f: c for f, c in no.items() if f in file} | {f: [] for f in file if f not in sicuri and f not in no}
    if no and sicuri:
        testi.update(await leggi([f for f in no if f not in testi]))
        for f, c in {**gemelli(list(no), sicuri, testi), **dalla_testa(chiesto, list(no), sicuri, testi)}.items():
            sicuri[f] = c
            no.pop(f)
    if no and sicuri and len(no) <= INSIEME:
        testi.update(await leggi([f for f in no if f not in testi]))
        nominate = _dette(chiesto, cartella)
        fra = {f: list({liscio(x): x for x in [*c, *nominate, RESTA]}.values()) for f, c in no.items()}   # «Inglese» o «Universita'», e quella giusta era «Esami dati»: tutte quelle che ha detto lui (26/12/2026)
        terza = await di(list(no), {f: x for f, x in fra.items() if len(x) > 1})
        for f, c in terza.items():
            if c != _NON_SO and (not no.get(f) or sorted(_parole(c)) in [sorted(_parole(x)) for x in fra[f]]):
                sicuri[f] = c
                if f not in una or sorted(_parole(c)) != sorted(_parole(una[f])):   # le altre due non erano d'accordo: e' un consiglio, e non lo sposta l'app da sola. A meno che non sia quello che dicono le parole dell'utente
                    un_parere.add(f)
                no.pop(f, None)
    dove = {tuple(_parole(c)) for c in (*sicuri.values(), *certe.values()) if c != RESTA}
    if not scritte and (len(dove) < 2 and len(file) >= 6 or not dove):   # tutti nello stesso posto: non ha capito
        return {}, {}
    if not in_ordine.eccezione_oscura(chiesto):   # se no due letture uguali possono sbagliare insieme: le scarpine da neonato con le altre foto (26/12/2026)
        stato["da_dividere"]["sicuri"] += [f for f in sicuri if f not in un_parere | chi_sa]
    return {**sicuri, **sue}, no
