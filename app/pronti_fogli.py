"""Un foglio Excel dell'utente che c'e' gia': righe, prezzi, colonne e caselle da riempire, senza aprirlo e senza rifarlo (25/12/2026).

Provando Jack con un'AI vera su lavori mai visti: «riporta nell'elenco il telefono di ogni bambino» diventava un «elenco gita (2).xlsx» nuovo, e quello dell'utente restava vuoto; «le torte
costano 2 euro in piu'» diventava un elenco dei prezzi vecchi. La strada giusta e' lo strumento pc_foglio (sul PC: nel_foglio.py e foglio.py). Qui c'e' quello che serve perche' la prenda anche
un'AI piccola, al primo colpo: com'e' fatto il foglio nominato, guardato prima di cominciare; la chiamata gia' scritta coi nomi veri delle colonne; gli argomenti detti male messi a posto; e
un foglio rifatto da capo con le stesse colonne, che diventa quello dell'utente, riempito."""
from __future__ import annotations

import json
import re

from . import colore_chiesto, da_un_file, lascia_scritte, pagina_uguale, scritta_chiesta, solo_il_conto
from .quale_riga import liscio

NOME = "pc_foglio"
TIPI = (".xlsx", ".xlsm")
CHE = ("guarda", "aggiungi", "compila", "scrivi", "togli", "colonna", "foglio", "ordina", "grafico", "scritta", "colora")
DATI = ("dove", "che", "foglio", "righe", "quale", "tranne", "colonna", "valore", "casella", "tutte", "nome_colonna", "valori", "al_contrario", "solo_vuote", "svuota", "anche_doppie", "chi_c_e", "in_fila",
        "uguale_a", "resta", "vuote", "tipo", "nomi", "titolo", "cella", "accanto_a", "colore")   # questi per il grafico
_I = re.IGNORECASE
_SI = ("true", "1", "si", "sì", "yes", "vero", "ja", "oui")

# ------------------------------------------------------------------ che cosa vuole farci

_AGGIUNGE = re.compile(r"\b(?:aggiung|inseri|segna\b|segna(?:mi|re|lo|la|li|le|ci)\b|annot|registr|accod|metti(?:ci|mi|lo|la|li|le)?\b|mettere\b|scrivi(?:ci|mi|lo|la|li|le)?\b|add\b|append|insert|log\b|record\b|enter\b|"
                       r"hinzuf|eintrag|trag\b|ajout|a[ñn]ad|agreg|anot|adicion|acrescent)", _I)
_RIEMPIE = re.compile(r"\b(?:compil|riemp|complet|riport|trascriv|fill\b|fill(?:ed|ing)?\b|populat|ausf[üu]ll|rempli|rellen|preench)", _I)
_TOGLIE = re.compile(r"\b(?:togli|tolg|elimin|cancell|rimuov|leva(?:mi|re|lo|la|li|le)?\b|delet|remov|drop\b|l[öo]sch|entfern|supprim|enl[èe]v|borr|quit[ae]|apag|remova)", _I)
_ORDINA = re.compile(r"\b(?:ordina(?:mi|re|lo|la|li|le|ndo)?\b|riordin|(?:in|per) ordine|alfabetic|sort|order (?:it|them|the|by)|sortier|tri(?:e|er|ez)\b|orden[ae])", _I)
_CAMBIA = re.compile(r"\b(?:cambi|modific|corregg|corrett|sostitu|rimpiazz|aggiorn|aument|alza(?:re|mi|lo|la|li|le)?\b|abbass|ribass|rincar|scont|port[ai]\b|portar|impost|costan?o?\b|costare|diventan?o?\b|segna\b|metti\b|scrivi\b|"
                     r"chang|updat|correct|replac|rais|increas|decreas|lower|reduc|[äa]nder|aktualis|ersetz|erh[öo]h|senk|modif|corrig|augment|baiss|sub[ei]|baj[ae]|actualiz|atualiz|alter[ae])", _I)
_COLONNA_NUOVA = re.compile(r"\b(?:aggiung|inseri|crea|metti|fa(?:i|mmi)?\b|add|insert|create|hinzuf|ajout|a[ñn]ad|agreg|adicion)\w*\s+(?:\w+\s+){0,3}?(?:colonn[ae]|column|spalte|colonne|columna|coluna)\b", _I)
_COLONNA = re.compile(r"\b(?:colonn[ae]|columns?|spalten?|columnas?|colunas?|caselle?|celle?|cells?|zellen?)\b", _I)
_NEL_FOGLIO = re.compile(r"\b(?:nel|nello|nella|nell['’]|sul|sullo|sulla|sull['’]|al|allo|alla|all['’]|in|del|dello|della|dell['’]|dal|dallo|dalla|dall['’]|(?:in|to|on|into|from) the|in(?:s| die| den)?|dans l[ea]|en (?:el|la))\s*(?:mio |mia |tuo |my )?"
                         r"(?:fogli\w*|excel|tabell\w*|elenc\w*|list[ao]\b|listin\w*|registr[oi]\b|prospett\w*|cassa\b|prima nota|inventari\w*|rubric\w*|calendari\w*|scadenzari\w*|sheet|spreadsheet|table|list\b|liste|feuille|hoja|planilha)", _I)
_DI_QUANTO = re.compile(r"(?P<prima>\b(?:pi[uù]|meno|more|less)\s+)?(?P<n>\d{1,6}(?:[.,]\d{1,2})?)\s?(?P<che>€|euro\b|eur\b|%|per ?cento\b|percent\b|centesimi\b|cent\b)(?P<dopo>\s+(?:in |di )?(?:pi[uù]|meno|more|less)\b)?", _I)
_IN_SU = re.compile(r"\b(?:aggiung\w{0,5} \d|aument|rincar|alza|salgon|sale\b|salire|crescon|in pi[uù]|di pi[uù]|pi[uù] \d|raise|increas|more\b|erh[öo]h|augment|sub[ei]n?\b)", _I)
_IN_GIU = re.compile(r"\b(?:togli\w{0,5} \d|abbass|ribass|diminu|scont|ridu|scendon|calan|cala\b|in meno|di meno|meno \d|lower|reduc|decreas|discount|less\b|senk|baiss|baj[ae])", _I)
_TRANNE = re.compile(r"[,;(]?\s*\b(?:tranne|eccetto|esclus[eioa]|ad eccezione d\w+|a parte|salvo|meno che|ma non|(?:e )?non (?=quell)|except(?: for)?|but not|excluding|au[ßs]er|sauf|excepto|menos|exceto)\s+"
                     r"(?:per\s+)?(?:quell[eiao]\s+|(?:le|i|gli|il|la|lo|the|those|die|les|las|los)\s+|l['’])?(?P<chi>[^.;:!?\n)]{2,80})", _I)
_CHI_PRIMA = re.compile(r"(?:^|[.;:,!?\n]\s*|\be\s+|\bpoi\s+)(?:tutt[eio]\s+)?(?:le|i|gli|il|la|lo|l['’])\s*(?P<chi>[^\W\d_][^.;:,!?\n]{2,60}?)\s+(?:adesso\s+|ora\s+|da\s+\w+\s+)?(?:costan?o|costa|aument\w+|vanno|va\b|salgono|sale\b|scendono|scende|"
                        r"diventano|rincar\w+)\b", _I)
# Si cerca nella frase senza il nome del file e senza «di 2 euro»: «Aumenta tutti i prezzi», «fai uno sconto sui biscotti», «metti alle torte intere».
_CHI_DOPO = re.compile(r"\b(?:aument|alza|rincar|abbass|ribass|ridu|scont|diminu|applic|metti|aggiung|togli)\w*\s+(?:(?:il prezzo|i prezzi|il costo|i costi|l'importo|gli importi)\s+)?"
                       r"(?:(?:prezz|cost|import)[oi]\s+)?(?:(?:di|del|dello|della|dei|degli|delle|a|al|allo|alla|ai|agli|alle|su|sul|sullo|sulla|sui|sugli|sulle|per)\s+|(?:dell|all|sull)'\s*){0,2}(?:(?:prezz|cost|import)[oi]\s+(?:di|del|dello|della|dei|degli|delle)\s+)?(?:tutt[eio]\s+)?(?:(?:le|i|gli|il|la|lo)\s+|l')?(?P<chi>[^\W\d_][^.;:,!?\n]{2,60}?)"
                       r"(?=\s+(?:tranne|eccetto|esclus|a parte|salvo|ma non|nel|in|sul|adesso|ora)\b|\s*[.;:,!?\n(]|\s*$)", _I)
_TUTTI = re.compile(r"\b(?:tutt[eio] (?:i|gli|le|il|la)|ogni prezzo|all (?:the |of the )?(?:prices|rows|items)|every (?:price|item|row)|alle preise|tous les|todos los|todas as|todos os)\b", _I)
_P = r"[^\s.;:,!?]++"   # una parola: contate a parole e non a lettere, le strade da provare restano poche anche con un testo storto (test_testi_ostili.py)
_CAMBIA_UNO = re.compile(rf"\b(?:cambi|modific|corregg|aggiorn|metti|imposta)\w*+\s++(?:(?:il|la|lo|i|le|gli)\s++|l'\s*+)(?P<che>{_P}(?: {_P}){{0,4}}?)\s++(?:(?:di|del|dello|della|dei|degli|delle|a|al|alla|per)\s++|dell'\s*+)(?P<chi>{_P}(?: {_P}){{0,7}}?)\s++"
                         rf"(?:da\s++{_P}(?: {_P}){{0,4}}?\s++a|in|a|con)\s++(?P<v>[^;!?\s]++(?: [^;!?\s]++){{0,9}}?)(?:[.;!?]?\s*+$|[;!?]\s|(?<=\.)\s)", _I)
_PER_OGNI = re.compile(r"\b(?:per|di|a|ad|accanto a|vicino a|for|to|of|next to) (?:ogni|ognun[oa]|ciascun\w*|tutt[ei]|each|every|all)\b", _I)
_LA_COLONNA = re.compile(r"\b(?:colonn[ae]|columns?|spalte|columnas?|colunas?)\s+(?:delle?\s+|dei\s+|del\s+)?[«\"“']?(?P<che>[^\W\d_][^.;:,!?\n]{1,60})", _I)
_GENERICO = re.compile(r"(?:tutt[eio]?|tutto quanto|prezz[oi]|cost[oi]|import[oi]|listino|foglio|file|\s|[ei]l|le|i|gli|di|del|in|mio|miei)+", _I)
_PREZZI = re.compile(r"prezz|cost|import|euro|tariff|canon|quot|listin|valor|spes|pric|amount|preis|betrag|prix|montant|preci|pre[çc]o", _I)
_NUOVO = re.compile(r"\b(?:crea|fa(?:i|mmi|nne|mmene)?|prepara|genera|costruisci|voglio|vorrei|mi serve|make|create|build|prepare)\w*\s+(?:mi\s+)?(?:un|uno|una|un['’]|a|an|another|new)\s*(?:\w+\s+){0,3}?(?:fogli[oa]|excel|tabella|file|elenco|copia|sheet|"
                    r"spreadsheet|table|list|copy)\b", _I)


def _testo(chiesto) -> str:
    return " ".join(chiesto[:3000].replace("’", "'").split()) if isinstance(chiesto, str) else ""


def nominati(chiesto) -> list[str]:
    """I fogli .xlsx che nomina, come si scrivono in una chiamata: «Desktop/listino.xlsx»; «*dicembre.xlsx» se il nome puo' cominciare prima («ordine dicembre.xlsx»)."""
    testo = str(chiesto or "")[:3000]
    if ".xls" not in testo.lower():
        return []
    fuori = []
    for nome, sicuro, inizio, fine in da_un_file.nomi(testo)[:12]:
        if nome.lower().endswith(TIPI):
            dove = "" if re.search(r"[\\/]", nome) else da_un_file._dove_sta(testo, inizio, fine)
            fuori.append(f"{dove}/{'' if sicuro else '*'}{nome}" if dove else nome if sicuro else f"*{nome}")
    return list(dict.fromkeys(fuori))[:3]


def vuole(chiesto) -> bool:
    """Nomina un foglio .xlsx e parla di cambiare, aggiungere, riempire: vale la pena guardare subito com'e' fatto."""
    t = _testo(chiesto)
    return bool(nominati(chiesto)) and any(r.search(t) for r in (_AGGIUNGE, _RIEMPIE, _TOGLIE, _ORDINA, _CAMBIA))


_FILE = r"(?<![^\s«»\"“”'’/\\(])[^\s«»\"“”*?<>|]{0,60}\.xls[xm]\b"   # il nome comincia dove comincia una parola
_VERBI = (r"(?:aggiung|inseri|segna|annot|registr|riport|metti|scriv|compil|riemp|complet|aggiorn|cambi|modific|corregg|ordina|riordin|togli|elimin|cancell|rimuov|aument|alza|abbass|scont|rincar|calcol|trascriv|"
          r"add|insert|fill|updat|chang|delet|remov|sort)")
_DENTRO = (  # il cambiamento va fatto li' dentro: «aggiungi a cassa.xlsx», «in soci.xlsx togli», «ordina elenco.xlsx», «compilami la colonna Arrivati», «riporta nell'elenco»
    re.compile(rf"\b(?:aggiung|inseri|segna|annot|registr|riport|metti|metter|scriv|compil|riemp|complet|aggiorn|cambi|modific|corregg|ordina|riordin|in ordine|togli|elimin|cancell|rimuov|aument|alza|abbass|scont|rincar|calcol|trascriv|"
               rf"add|insert|fill|updat|chang|delet|remov|sort|enter)\w*\b[^.;:!?\n]{{0,120}}?{_FILE}", _I),
    re.compile(rf"\b(?:nel|nello|nella|nell'|sul|sullo|sulla|in|al|allo|alla|a|del|dal|on|to)\s*(?:mio |file |foglio |excel |the )*[«\"“']?[^.;:!?\n]{{0,60}}?{_FILE}[»\"”']?[^.;!?\n]{{0,100}}?(?<=[ ,:])"
               r"(?:aggiung|inseri|segna|annot|registr|riport|metti|scriv|compil|riemp|complet|aggiorn|cambi|modific|corregg|ordina|riordin|togli|elimin|cancell|rimuov|aument|alza|abbass|scont|calcol|add|insert|fill|updat|chang|delet|remov|sort)", _I),
    re.compile(rf"^\s*(?:(?:il|nel|the|in) )?(?:file |foglio )?{_FILE}[^;!?\n]{{0,60}}?[:,.\-–]\s+(?:\w+\s+){{0,6}}?{_VERBI}", _I),   # «listino.xlsx: togli i mignon»
    re.compile(r"\b(?:compil|riemp|complet|aggiorn|aggiung|inseri|cambi|modific|corregg|togli|elimin|cancell|ordina|fill|updat|add|sort)\w*\s+(?:\w+\s+){0,4}?(?:colonn[ae]|rig(?:a|he)\b|caselle?|celle?|column|rows?|cells?)\b", _I),
    re.compile(rf"\b(?:riport|compil|complet|riemp|inseri|segna|aggiung|aggiorn|trascriv|metti|scriv|registr|annot|togli|elimin|cancell|ordina|correg|cambi|modific|fill|add|enter|updat)\w*\b[^.;:!?\n]{{0,80}}?{_NEL_FOGLIO.pattern}", _I),
    re.compile(rf"{_NEL_FOGLIO.pattern}[^.;:!?\n]{{0,60}}?[ ,:]\s*(?:\w+\s+){{0,3}}?(?:riport|compil|complet|riemp|inseri|segna|aggiung|aggiorn|trascriv|metti|scriv|registr|annot|togli|elimin|cancell|correg|cambi|modific|fill|add|enter|updat)\w*", _I))


# «Errore: Documenti/Preventivi.xlsx: la colonna «prezzo» non c'e'»: il file c'e' eccome. Fatto da capo con la riga nuova e basta, le altre se ne andavano (26/12/2026)
_NON_C_E = re.compile(r"\AErrore: (?![^\n«»]{1,300}\.[a-z]{2,5}: )[^\n]{0,300}\bnon (?:c'e'|esiste\b|lo trovo\b|trovo\b)", re.I)
_QUALUNQUE = frozenset("foglio fogli excel file elenco tabella lista dati nuovo nuova copia documento sheet list table data new copy".split())   # in un nome non dicono di che cosa e'


def _di_che(nome) -> set[str]:
    """Le parole e i numeri che dicono di che cosa e' un file: «elenco soci.xlsx» → soci. «Turni» e «turno» sono la stessa; «spese 2025» e «spese 2026» no."""
    return {p[:-1] if len(p) > 4 and not p.isdigit() else p for p in re.findall(r"\d+|[^\W\d_]{3,40}", liscio(str(nome)[:300])) if p not in _QUALUNQUE}


def _la_stessa_cosa(a: set[str], b: set[str]) -> bool:
    """«soci» e «Elenco soci 2026» si'; «spese 2025» e «spese 2026», «preventivo Rossetti» e «preventivo Bruni» no."""
    na, nb = ({p for p in x if p.isdigit()} for x in (a, b))
    return a - na == b - nb and (not na or not nb or na == nb) and bool(a - na or na)


def _uno_simile(esito: str, titolo: str, chiesto: str, visti) -> bool:
    """Il PC ha detto che cosa c'e' in quella cartella, e li' c'e' un foglio della stessa cosa: «elenco soci.xlsx», quando l'AI ha scritto «soci.xlsx». Uno che l'utente ha nominato, o gia' guardato in questa
    chat, non conta: e' quello da cui si prendono i dati per il foglio nuovo."""
    sue = _di_che(titolo)
    li = re.sub(r" e altri \d{1,6}\.?\s{0,9}\Z", "", esito[:4000].partition(" ci sono: ")[2].strip()).rstrip(".")
    noti = "\n".join(liscio(x) for x in (chiesto[:6000], *map(str, visti or ())))
    return bool(sue) and any(n.lower().endswith((*TIPI, ".xls", ".ods", ".csv")) and _la_stessa_cosa(sue, _di_che(n.rpartition(".")[0])) and liscio(n) not in noti for n in li.split(", "))


def tutto_nuovo(nome: str, a: dict, esito, chiesto, visti=()) -> dict | None:
    """Voleva aggiungere le righe a un foglio che non c'e' ancora, o l'ha scritto come testo: con le righe gia' in mano il foglio nuovo si fa subito, senza un altro giro (26/12/2026: tredici
    domande per arrivarci). Gli argomenti di crea_file. None = no, o le righe non sono complete. visti: i fogli dell'utente gia' guardati in questa chat."""
    from . import nella_cartella, tabelle_scritte   # solo qui: si appoggiano a questo
    chiesto, esito = str(chiesto or ""), str(esito or "")
    file = a.get("file")
    if nome == "pc_file_cambia" and isinstance(file, list) and len(file) > 1 and all(isinstance(r, list) for r in file) and isinstance(a.get("in"), str) and a["in"].lower().endswith(TIPI) and esito.startswith("Errore"):   # le righe al posto del nome, e il nome in «in» (1/1/2027)
        a, esito = {**a, "file": a["in"], "testo": file}, "NON SCRITTO: un foglio Excel non e' un file di testo"
        file = a["file"]
    file = str(file if isinstance(file, str) else next(iter(file or []), "")) if isinstance(file, (str, list)) else ""
    solo = re.split(r"[\\/]", file)[-1]
    titolo = re.sub(r"\.[A-Za-z]{2,5}\Z", "", solo).strip()
    if not titolo or not nella_cartella.da_creare(chiesto) or nella_cartella.formato(solo) not in ("excel", ""):
        return None
    # «soci.xlsx» sul desktop non c'e', ma l'utente ne ha uno nei Documenti, o li' accanto c'e' «elenco soci.xlsx»: un altro sarebbe un doppione, e le righe finirebbero li' (27/12/2026). L'AI vede l'errore del PC.
    un_altro = re.search(r"\b(?:un altro|un['’]altra|altra copia|another)\b", chiesto[:6000], re.I)
    if not un_altro and any(liscio(re.sub(r"\.[A-Za-z]{2,5}\Z", "", re.split(r"[\\/]", str(v))[-1]).strip()) == liscio(titolo) for v in visti or ()):
        return None
    if nome == NOME and _NON_C_E.match(esito) and a.get("che") in ("aggiungi", "compila", None, "") and isinstance(a.get("righe"), list):
        if not un_altro and liscio(solo) in liscio(chiesto) and not re.search(r"\bchiam\w*|\bnuov[oa]\s(?:foglio|file|excel|elenco|tabella|documento)\b|\b(?:foglio|file|excel|elenco|tabella|documento)\s(?:excel\s)?nuov[oa]\b|\bcall(?:ed)?\b|\bname\w*|\bnew\s(?:file|sheet|spreadsheet|excel|list|table)\b", chiesto, re.I) or not un_altro and _uno_simile(esito, titolo, chiesto, visti):   # «aggiungile a soci.xlsx», e soci.xlsx non si trova: non se ne inventa un altro
            return None
        righe = tabelle_scritte.righe(a["righe"])
    elif nome == "pc_file_cambia" and esito.startswith("NON SCRITTO: un foglio Excel non e' un file di testo"):
        righe = tabelle_scritte.righe(a.get("testo"))
    else:
        return None
    if len(righe) < 2 or any(re.search(r"\A\s*(?:…|\.\.\.)\s*\Z", str(c)) for r in righe for c in r):
        return None
    cartella = str(a.get("cartella") or "") or (re.sub(r"[\\/][^\\/]*\Z", "", file) if re.search(r"[\\/]", file) else "")
    # «Documenti» e basta e' quello che un'AI scrive quando non ci pensa: dove va lo dice la richiesta («sul desktop», accanto alle ricevute). «Documenti/Lettere» invece l'ha scelto.
    return {"formato": "excel", "titolo": titolo, **({"cartella": cartella} if re.search(r"[^\\/][\\/]+[^\\/]", cartella) else {}), "fogli": [{"nome": titolo[:31], "righe": righe}]}


def dentro(chiesto) -> bool:
    """Il cambiamento lo vuole dentro a quel foglio, non altrove: «con i prezzi di listino.xlsx compila il modulo del sito» no."""
    from . import dagli_appunti   # solo qui: si appoggia a questo
    t = _testo(chiesto)
    if dagli_appunti.e_la_fonte(chiesto) and len(nominati(chiesto)) <= 1:   # «i lavori sono in «novembre.xlsx»: inseriscili nel gestionale»: il foglio si legge e basta (26/12/2026)
        return False
    if solo_il_conto.e_un_conto(t) or solo_il_conto.un_messaggio(t):   # «quanto viene ogni articolo col 10 per cento di sconto?»
        return False
    return any(r.search(t) for r in _DENTRO) or bool(nominati(chiesto) and _di_quanto(t))


_LINGUETTA = r"(?:fogli[oa]|linguett[ae]|sched[ae]|pagin[ae]|tab|(?:work)?sheet|tabellenblatt|blatt|feuille|hoja|folha|aba)"
_FOGLIO_NUOVO = re.compile(rf"\b(?:nuov[oa]|altr[oa]|new|another|neu(?:es|en)?|nouvelle|otra|nueva|nova|outra)\s{{1,3}}{_LINGUETTA}\b|\b{_LINGUETTA}\s{{1,3}}(?:excel\s)?(?:nuov[oa]|in\s(?:pi[uù]|fondo)|a\sparte|chiamat[oa]|che\ssi\schiam\w+|nouvelle|nueva|nova)\b|"
                           rf"\b(?:aggiung\w+|cre[ai]\w*|fa(?:i|mmi|cci|re)?|add|create|make|insert)\s{{1,3}}(?:ci\s|mi\s)?(?:(?:anche|pure|l[iìà]|qui|dentro|l[iì] dentro|in fondo)\s{{1,3}}){{0,3}}(?:un[oa']?|a)\s{{1,3}}{_LINGUETTA}\b", _I)
# «C'e' un altro foglio con le uscite», «nel foglio nuovo che ho fatto ieri»: c'e' gia' (ricontrollo dell'1/1/2027: ne nasceva un terzo, e la riga finiva li')
_C_E_GIA_PRIMA = re.compile(r"(?:\bc['’]\s?(?:è|e['’]?)|\bho|\bha|\bhai|\besiste|\bsta|\btrovi|\bthere(?:['’]s| is))\s(?:gi[aà]\s|anche\s|pure\s)?(?:un[ao]?['’]?\s?)?\Z|\b(?:nell|all|dall|sull|dell|quell|l)['’]\s?\Z", _I)
_C_E_GIA_DOPO = re.compile(r"\s(?:excel\s)?(?:che|dove|with)\s(?:ho|hai|abbiamo|ha|avevo|c['’]|ci\s|esiste|sta\b|mi\shai|I\s)", _I)


def _quello_nuovo(t: str) -> re.Match | None:
    return next((m for m in _FOGLIO_NUOVO.finditer(t) if not _C_E_GIA_PRIMA.search(t[max(0, m.start() - 30):m.start()]) and not _C_E_GIA_DOPO.match(t[m.end():m.end() + 30])), None)


_DENTRO_LI = re.compile(r"\b(?:dentro|stess[oa]|nel\sfile|in\s(?:quel|questo)\s(?:file|excel)|nell['’]excel|accanto|insieme|linguett[ae]|inside|same|workbook|cartella\sdi\slavoro)\b", _I)
_UN_FILE_NUOVO = re.compile(r"\b(?:nuov[oa]\s(?:file|excel)|(?:file|excel)\snuov[oa]|altro\s(?:file|excel)|file\sa\sparte|new\s(?:file|workbook)|separate\sfile)\b", _I)
_SI_CHIAMA = re.compile(r"\b(?:chiam\w*|nome|intitol\w*|call(?:ed)?|named?)\b", _I)
_SUO_NOME = re.compile(r"\b(?:si\schiam\w{1,6}|chiam(?:at[oa]|al[oa])|(?:di|col|con\sil)\snome|intitolat[oa]|called|named)\s(?:di\s)?(?:[«\"“']([^»\"”'\n]{1,40})[»\"”']|([^\s,.;:!?()«»\"“”]{1,31}(?:\s(?:(?:di|del|della|dei|delle|e)\s)?[A-ZÀ-Ý0-9][^\s,.;:!?()«»\"“”]{0,20}){0,4}))")
_FOGLIO_NON_C_E = re.compile(r"[^\n]{0,400}?\bil foglio «([^»\n]{1,120})» non c'e'\. I fogli sono:")


def vuole_un_foglio(chiesto, file="") -> bool:
    """Una linguetta nuova dentro al file che c'e' gia', non un file nuovo."""
    t = _testo(chiesto)
    if not _quello_nuovo(t) or _UN_FILE_NUOVO.search(t):
        return False
    file = re.split(r"[\\/]", str((file or [""])[0] if isinstance(file, list) else file or ""))[-1].rpartition(".")[0]
    return bool(_DENTRO_LI.search(t) or file and liscio(file).strip() in liscio(t))


def come_si_chiama(chiesto) -> str:
    """Il nome che ha dato lui alla linguetta nuova. "" = non l'ha detto."""
    t = _testo(chiesto)
    m = _quello_nuovo(t)
    m = m and _SUO_NOME.search(t[m.start():m.end() + 80])
    return (m[1] or m[2]).strip() if m else ""


def foglio_nuovo(a: dict, esito, chiesto) -> dict | None:
    """«Mettimelo in un foglio nuovo li' dentro che si chiama Conti», e l'AI aggiunge le righe al foglio «Conti», che non c'e' ancora: la stessa chiamata, che prima lo crea (1/1/2027). None = l'errore era giusto."""
    t = _testo(chiesto)
    if a.get("che") not in ("aggiungi", "compila") or not a.get("righe") or not (m := _FOGLIO_NON_C_E.match(str(esito or ""))) or not vuole_un_foglio(chiesto, a.get("file")):
        return None
    if liscio(m[1]).strip() not in liscio(t) and _SI_CHIAMA.search(t):   # il nome l'ha detto lui, ed e' un altro
        return None
    return {**{k: v for k, v in a.items() if k not in ("solo_vuote", "anche_doppie", "chi_c_e", "in_fila", "quale")}, "che": "foglio"}


# «Il totale non mi torna: trovi che cosa c'è che non va e me lo sistemi?»: l'ha chiesto, e per due caselle Jack chiedeva due volte il permesso (1/1/2027)
_SISTEMA = re.compile(r"(?<!\bil )(?<!\bun )(?<!\bi )(?<!\bdi )(?<!\bdel )(?<!\bnel )(?<!\bal )(?<!\bdal )(?<!\bsul )(?<!\bdei )(?<!\bnei )(?<!\bcol )(?<!\bsuo )(?<!\bmio )(?<!\bquesto )(?<!\bquel )\b(?:sistem(?:a|i|are|arlo|arla|arli|arle|armelo|armela|ami|amelo|amela|alo|ala|ali|ale|iamo|eresti)|aggiust(?:a|i|are|arlo|arla|ami|amelo|alo|ala|ali|ale)|ripar(?:a|i|are|alo|ala)|(?:mett\w{1,6}|rimett\w{1,6}) a posto|fallo tornare|fix|repair)\b", _I)
_SENZA_TOCCARE = re.compile(r"(?<!cose )(?<!resto )(?<!altro )(?<!altre )(?<!altri )\bnon (?:toccar|cambiar|modificar|sistemar)\w{0,4}\b(?! (?:il resto|altro|nient|le altre|gli altri|l['’]altr|i dati))|\bsenza (?:toccar|cambiar|modificar)\w{0,4}\b(?! (?:il resto|altro|le altre|gli altri))|\b(?:dimmi|spiegami) (?:solo|soltanto|prima)\b|\bcome (?:si |lo |la |li |posso |devo |faccio a )?(?:sistem|aggiust|ripar)", _I)


_NIENTE = re.compile(r"\b(?:non|senza) (?:me lo |mi |ci )?(?:toccar|cambiar|modificar|tocc|cambi|modific)\w{0,4} (?:niente|nulla|il foglio|il file|l['’]excel)(?! (?:altro|di altro|d['’]altro))\b", _I)


def l_ha_chiesto(che: str, chiesto) -> bool:
    """Per farlo senza chiedere: questa cosa l'ha detta lui."""
    t = _testo(chiesto)
    if che == "foglio":
        return bool(_quello_nuovo(t) or _AGGIUNGE.search(t) or pagina_uguale.vuole(chiesto))
    if che == "grafico":
        return bool(re.search(r"grafic|istogramm|diagramm|\bchart|\btorta\b", t, _I))
    if che == "scritta":
        return scritta_chiesta.chiesta(chiesto) is not None
    if che == "colora":
        return colore_chiesto.chiesto(chiesto) is not None
    if che == "togli":
        return bool(_TOGLIE.search(t))
    if che == "ordina":
        return bool(_ORDINA.search(t) or re.search(r"\bdal(?:la|l['’])? (?:pi[uù]|A\b|primo|meno)", t, _I))
    if che == "aggiungi":
        return bool(_AGGIUNGE.search(t) or _RIEMPIE.search(t) or _CAMBIA.search(t))
    if che == "colonna":
        return bool(_COLONNA.search(t) or re.search(r"\bcalcol|\bcomput|\bberechn", t, _I) or _AGGIUNGE.search(t))
    if _NIENTE.search(t):
        return False
    return bool(_RIEMPIE.search(t) or _CAMBIA.search(t) or _AGGIUNGE.search(t) or _TOGLIE.search(t) or _di_quanto(t) or _SISTEMA.search(t) and not _SENZA_TOCCARE.search(t))


_DI_NUOVO = re.compile(r"\bun['’ ]?altr[ao]\b|\baltr[ie] (?:due|tre|\d)|\bdi nuovo\b|\bancora un|\banche se (?:c['’ ]?[eè]|ci sono) gi[aà]|(?<!in )\b(?:due|tre) volte\b|\bdoppi[oae]\b|\banother\b|\bone more\b|\bagain\b|\btwice\b|\bnoch (?:ein|mal)|"
                       r"\bencore un|\bune? autre\b|\botr[ao]\b|\boutr[ao]\b|\bde nuevo\b|\bde novo\b", _I)


_RIGA = re.compile(r"\brig(?:a|he)\b|\brows?\b|\blines?\b|\bzeilen?\b|\blignes?\b|\bfilas?\b|\blinhas?\b", _I)


def di_nuovo(chiesto) -> bool:
    """«Segna un altro caffe' nella cassa»: una riga uguale a quella che c'e' e' proprio quello che vuole."""
    return any(_DI_NUOVO.search(f) and (_AGGIUNGE.search(f) or _RIGA.search(f)) for f in re.split(r"[.;:!?](?:\s|$)", _testo(chiesto)))   # «me l'hanno consegnato in tre volte» non parla di righe


# ------------------------------------------------------------------ chi c'e' gia', e i numeri in fila (25/12/2026)

# «Da gennaio la piega la faccio pagare 22 euro, aggiornami il listino»: l'AI ha detto «aggiungi», e «Piega» nel listino c'era. «Chi nel foglio c'e' gia' lascialo com'e'»: ne ha aggiunti due che c'erano. Che cosa vuole l'utente si legge
# qui; quali righe ci sono gia' lo sa il PC (foglio._chi_c_e_gia).
_GIA_LI = re.compile(r"\bgi[aà]\b|\besist\w{1,6}\b|\bpresent[ei]\b|\bdoppi\w{1,5}\b|\bduplicat\w{0,3}\b|\balready\b|\bexisting\b|\bschon\b|\bd[ée]j[aà]\b|\bya est|\bj[aá] est", _I)
_LASCIALO = re.compile(r"\blasci(?:a|al[oaie]|are|arl[oaie]|ali)\b|\bsalt(?:a|al[oaie]|are|arl[oaie])\b|\bignor\w{1,6}\b|\b(?:non|senza|evit\w{1,5}|niente)\s{1,3}(?:l[oaie]\s|i\s|dei\s|far\w?\s|me l[oaie]\s)?(?:tocc|cambi|modific|aggiun|metter|mettere|riscriv|ripet|inseri|doppi|duplic)|"
                        r"\brest(?:a|ano|ino|i)\b|\brimang\w{1,4}\b|\b(?:skip|leave|ignore|keep)\b|\b(?:don't|do not|without|no|avoid)\s{1,3}(?:any\s)?(?:touch|chang|add|duplicat)|\bunchanged\b", _I)
_SOLO_NUOVI = re.compile(r"\bsol(?:o|tanto)\s{1,3}(?:(?:chi|quell[eia]|i|gli|le|la|l[oa])\s{1,3})?(?:(?:che\s)?(?:manca\w{0,3}|non (?:c'|ci ))|nuov[ieao]\b)|\bonly\s{1,3}(?:the\s)?(?:missing|new)\b", _I)
_AGGIORNA = re.compile(r"\b(?:aggiorn|corregg|modific|sostitu|rincar|ribass)\w{1,9}\b|\bcambi(?:a|al[oaie]|am[ei]|are|arl[oaie]|at[oaie]|o|ano)\b|\b(?:alza|abbassa|aumenta|sconta|porta|imposta)(?:l[oaie]|mi|re)?\b|\bl[oaie]\s{1,3}facci(?:o|amo)\b|\bpass(?:a|ano|iamo)\s{1,3}(?:a|da)\b|"
                       r"\bcost(?:a|ano|er[aà]|eranno)\b|"
                       r"\bnuov[oaie]\s{1,3}(?:numer|telefon|prezz|indirizz|e?-?mail|import|recapit|cellular|tariff)|\b(?:updat|chang|correct|replac|rais|lower)(?:e|es|ed|ing)?\b|\bnow\s{1,3}costs?\b|\b(?:aktualisier|[äa]nder|actualiz|atualiz|modifi)\w{0,5}\b", _I)


_DA_ADESSO = re.compile(r"\b(?:adesso|ora|d'ora in poi|da (?:oggi|domani|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre))\s[^.;!?\n]{0,80}\d", _I)   # «adesso il taglio 19 euro»; ma «aggiungi Rossi, ora alle 15» e' una riga nuova
_UNA_IN_PIU = re.compile(r"\b(?:aggiung|inseri|accod|prenot|add\b|insert|append)", _I)


def _aggiorna(f: str) -> bool:
    return bool(_AGGIORNA.search(f) or _DA_ADESSO.search(f) and not _UNA_IN_PIU.search(f))


def _pezzi(chiesto) -> list[str]:
    return [f for f in re.split(r"(?<=[.;!?])\s|\n", str(chiesto or "")[:6000].replace("’", "'")) if f.strip()] if isinstance(chiesto, str) else []


def chi_c_e_gia(chiesto) -> str:
    """Che cosa vuole per chi nel foglio c'e' gia': «lascia» (resta com'e'), «aggiorna» (si cambiano le sue caselle), "" = non l'ha detto."""
    pezzi = _pezzi(chiesto)
    if any(_SOLO_NUOVI.search(f) or _GIA_LI.search(f) and _LASCIALO.search(f) and not _aggiorna(re.sub(r"(?i)\b(?:non|senza|don't|do not|without)\s+(?:\w+\s+)?\w+", " ", f)) for f in pezzi):
        return "lascia"
    return "aggiorna" if any(map(_aggiorna, pezzi)) else ""


_RIGHE_NUOVE = re.compile(r"\b(?:aggiung|inseri|metti|registr|segna|annot|add|insert|append)\w{0,6}\s{1,3}(?:[^\W\d_]{1,12}\s{1,3}){0,4}?(?:person[ae]|client[ie]|soc[ie]\w?|iscritt[ioea]|contatt[oi]|nominativ[oi]|rig(?:a|he)|voc[ei]|prodott[oi]|articol[oi]|ospit[ei]|alunn[oiae]|student[ei]|pazient[ei]|"
                          r"fornitor[ei]|dipendent[ei]|volontar[io]\w?|partecipant[ei]|invitat[oi]|people|persons?|clients?|customers?|members?|rows?|entries|contacts?|guests?|students?)\b", _I)


# «Vanno riportate in presepi.xlsx: una riga per ognuno, sotto quelli che ci sono gia'»: «riportate» sembrava «riempi le caselle», e cinque persone non sono mai entrate nel foglio (26/12/2026).
_UNA_RIGA_OGNUNO = re.compile(r"\b(?:una|1)\s{1,3}(?:nuova\s{1,3})?riga\s{1,3}(?:nuova\s{1,3})?(?:per|a)\s{1,3}(?:ogni|ognun[oa]|ciascun\w{0,2}|tutt[ei]|person[ae]|domanda|modulo|client[ei]|file)\b|\b(?:one|a)\s{1,3}(?:new\s{1,3})?row\s{1,3}(?:for|per)\s{1,3}(?:each|every|person|form)\b|"
                              r"\beine\s{1,3}(?:neue\s{1,3})?zeile\s{1,3}(?:pro|f[üu]r\s{1,3}jede\w{0,2})\b|\bune\s{1,3}(?:nouvelle\s{1,3})?ligne\s{1,3}(?:par|pour\s{1,3}chac\w{1,4})\b|\buna\s{1,3}(?:nueva\s{1,3})?fila\s{1,3}(?:por|para\s{1,3}cada)\b|\buma\s{1,3}(?:nova\s{1,3})?linha\s{1,3}(?:por|para\s{1,3}cada)\b", _I)
_SOTTO_LE_ALTRE = re.compile(r"\b(?:sotto|dopo|in coda|di seguito)\s{1,3}(?:a\s{1,3})?(?:(?:quell[ieoa]|l[ae]|gli|i|le righe|i nomi)\s{1,3})(?:che\s{1,3}(?:ci\s{1,3}(?:sono|stanno)|c['’]\s?erano|hai|ho|abbiamo|sono)\b|altr[ie]\b|esistent[ie]\b|gi[aà]\s{1,3}present[ie]\b)|"
                             r"\b(?:sotto|dopo)\s{1,3}(?:l['’]\s?ultim[ao]|le\s{1,3}ultime)\b|\b(?:below|under|after)\s{1,3}the\s{1,3}(?:existing|ones?|last|others?|current)\b|\bunter\s{1,3}(?:den|die)\s{1,3}(?:vorhanden|bestehend|letzt|ander)\w{0,3}\b|"
                             r"\b(?:sous|apr[èe]s)\s{1,3}(?:celles?|ceux|les\s{1,3}autres|la\s{1,3}derni[èe]re)\b|\b(?:debajo|despu[ée]s)\s{1,3}de\s{1,3}(?:l[ao]s?\s{1,3}(?:que|dem[áa]s|[úu]ltim\w)|las\s{1,3}otras)\b|\b(?:abaixo|depois)\s{1,3}d[ao]s?\s{1,3}(?:que|outr[ao]s|[úu]ltim\w)\b", _I)


def in_piu(chiesto) -> bool:
    """Righe nuove sotto a quelle che ci sono, dette da lui: «aggiungi quelle persone», «una riga per ognuno, sotto le altre»."""
    pezzi = _pezzi(chiesto)
    return any(_RIGHE_NUOVE.search(f) or _SOTTO_LE_ALTRE.search(f) for f in pezzi) or any(_UNA_RIGA_OGNUNO.search(f) for f in pezzi) and not _NUOVO.search(_testo(chiesto))


def righe_nuove(chiesto) -> bool:
    """«Aggiungi quelle persone al foglio», «chi c'e' gia' lascialo com'e'»: righe nuove, non caselle da riempire in quelle che ci sono."""
    return chi_c_e_gia(chiesto) == "lascia" and in_piu(chiesto)


# ---- «compila», e nel foglio quelle righe non c'erano: il PC lo dice, e un'AI di fretta tirava dritto raccontando di averle messe (26/12/2026)

_UNA = r"«(?:[^«»\n]|«[^«»\n]{0,80}»){1,160}»"   # «Rossi», e anche «Rossi (c'e' solo in «Note», riga 5)»
_NON_C_ERANO = re.compile(rf"(?:\bnon trovo|NON TROVATE nel foglio, e quindi non scritte:) (?P<chi>{_UNA}(?:, {_UNA}){{0,19}})")
_ALTROVE = " (c'e' solo in "


def _breve(x) -> str:
    return liscio(str(x if x is not None else ""))[:50].strip()


def mai_scritte(esito) -> dict[str, tuple[str, bool]]:
    """Le righe che il PC non ha trovato nel foglio, e che quindi non ha scritto: {nome liscio: (il nome, se c'e' in un'altra colonna)}."""
    testo = str(esito or "")[:20_000]
    if "non c'era niente da cambiare" not in testo and "NON TROVATE nel foglio" not in testo or not (m := _NON_C_ERANO.search(testo)):
        return {}
    return {_breve(x[1:-1].partition(_ALTROVE)[0]): (x[1:-1].partition(_ALTROVE)[0], _ALTROVE in x) for x in re.findall(_UNA, m["chi"])}


def senza_mai_scritte(esito: str) -> str:
    """L'esito senza la riga «NON TROVATE…»: intanto sono state aggiunte."""
    return "\n".join(r for r in str(esito).splitlines() if not r.startswith("NON TROVATE nel foglio"))


def di_chi(riga) -> str:
    """La prima casella di una riga: di chi, o di che cosa parla."""
    return _breve(next(iter(riga.values()), "") if isinstance(riga, dict) and riga else riga[0] if isinstance(riga, list) and riga else "")


def da_aggiungere(nome: str, a: dict, esito, chiesto) -> dict | None:
    """Ha detto «compila», quelle righe nel foglio non ci sono, e l'utente ne vuole di nuove: la chiamata che le aggiunge. None = no."""
    if nome != NOME or a.get("prova") or not isinstance(a.get("righe"), list) or not (mancano := {k for k, (_n, altrove) in mai_scritte(esito).items() if not altrove}) or not in_piu(chiesto):
        return None
    nuove = [r for r in a["righe"] if isinstance(r, dict) and not any(str(k).strip().lower() == "quale" for k in r) and di_chi(r) in mancano and sum(bool(str(v if v is not None else "").strip()) for v in r.values()) > 1]
    return {**{k: v for k, v in a.items() if k not in ("solo_vuote", "tutte")}, "che": "aggiungi", "righe": nuove} if nuove else None


_LASCIATE = re.compile(r" ?\(Non ho messo nel foglio [^\n]{1,900}\)\Z")


def tutto_insieme(prima: str, dopo: str) -> str:
    """Quello che ha detto il PC le due volte, in uno: prima «non trovo…», dopo «aggiunte»."""
    lasciate = _LASCIATE.search(prima.rstrip())
    return (f"{dopo.rstrip()}\nQueste righe nel foglio non c'erano, e le ho aggiunte adesso: non rifarlo." + (lasciate[0] if lasciate else "")
            + ("" if "non c'era niente da cambiare" in prima else "\nPrima avevo riempito quelle che c'erano: " + senza_mai_scritte(prima[:lasciate.start()] if lasciate else prima)))


_COSA_IN_FILA = r"(?:numer[oi](?:\s(?:di|della|del)\s[^\W\d_]{3,20})?|n\.|tesser[ae]|codic[ei]|fattur[ae]|ricevut[ae]|protocoll[oi]|matricol[ae]|pratic[ah]e?|progressiv[oi]|numbers?|card numbers?|ids?|nummern?|num[ée]ros?|n[uú]meros?)"
_VIENE_DOPO = r"(?:success\w{1,5}|seguent[ei]|progressiv[oaie]|prossim[oaie]|consecutiv[oaie]|dopo\b|(?:che\s)?(?:viene|vengono|segue|seguono)(?:\ssubito)?(?:\sdopo)?\b|in fila|di seguito|a seguire|following|next|in sequence|consecutive|n[äa]chste\w?|suivante?s?|siguientes?|seguintes?)"
_IN_FILA = re.compile(rf"\b(?P<a>{_COSA_IN_FILA})\s{{1,3}}(?:[^\W\d_]{{2,12}}\s{{1,3}}){{0,2}}?{_VIENE_DOPO}|\b(?:prossim[oaie]|success\w{{1,5}}|next|following|n[äa]chste\w?|siguientes?|pr[oó]xim[oa]s?)\s{{1,3}}(?:available\s|free\s|liber[oaie]\s)?(?P<b>{_COSA_IN_FILA})\b|"
                      rf"\b(?:continua|prosegu|segu)\w{{0,5}}\s{{1,3}}(?:con\s)?(?:la\s|i\s|nella\s)?(?P<c>numerazione|numeri)\b|\bnumera(?:l[ei]|ndol[ei])\b(?P<d>)", _I)
_DA_UN_NUMERO = re.compile(r"\b(?:a partire da|partendo da|part(?:i|endo) dal|starting (?:at|from))\s{1,3}\w{0,12}\s{0,3}\d", _I)


def in_fila(chiesto) -> dict:
    """«Dando a ognuna il numero di tessera che viene dopo»: {"nome": «numero di tessera», "dette": [i numeri che ha scritto lui]}. Il numero giusto lo sa il foglio (foglio._in_fila)."""
    for f in _pezzi(chiesto):
        if (m := _IN_FILA.search(f)) and not _DA_UN_NUMERO.search(f):
            return {"nome": " ".join((m["a"] or m["b"] or m["c"] or "numero").split())[:40], "dette": sorted({int(n) for n in re.findall(r"(?<![\w/.,-])\d{1,9}(?![\w/]|[.,]\d)", str(chiesto)[:6000])})[:60]}
    return {}


def _di_numeri(v) -> bool:
    return bool(re.fullmatch(r"[\s€$£+-]*\d[\d.,'\s]*(?:€|euro|eur|%)?\s*", str(v if v is not None else "")[:200], _I))


def _insieme(righe):
    """Una riga scritta come tanti oggetti, uno per colonna: [{"Servizio": "Piega"}, {"Prezzo": "22,00 €"}] e' una riga sola. Due colonne tutte di numeri («Entrate», «Uscite») restano due righe, e due nomi due persone."""
    if isinstance(righe, list) and len(righe) > 1 and all(isinstance(r, list) and len(r) == 1 for r in righe):   # [["Piega"], ["22,00 €"]]
        gruppi = []
        for v in (r[0] for r in righe):
            if str(v if v is not None else "").strip() and not _di_numeri(v):
                gruppi.append([v])
            elif not gruppi:
                return righe
            else:
                gruppi[-1].append(v)
        return gruppi if all(any(_di_numeri(v) for v in g) for g in gruppi) else righe
    if not isinstance(righe, list) or len(righe) < 2 or not all(isinstance(r, dict) and r for r in righe):
        return righe
    if all(set(map(str, r)) <= {"colonna", "valore"} and len(r) == 2 for r in righe):   # {"colonna": "Prezzo", "valore": "22"}
        righe = [{str(r["colonna"]): r["valore"]} for r in righe]
    prima, gruppi = next(iter(righe[0])), []
    if any(len(r) != 1 for r in righe if prima in r) or all(prima in r for r in righe):
        return righe
    for r in righe:
        if prima in r:
            gruppi.append({})
        elif set(r) & set(gruppi[-1]):   # una colonna che torna, e non e' la prima: non si capisce dove finisce la riga
            return righe
        gruppi[-1].update(r)
    piu_d_una = any(len(r) != 1 for r in righe)   # {"Servizio": "Piega"}, {"Prezzo": "22", "Con la tessera": ""}
    if any(not str(g[prima] if g[prima] is not None else "").strip() or _di_numeri(g[prima]) and (piu_d_una or not any(str(v or "").strip() and not _di_numeri(v) for v in g.values())) for g in gruppi):
        return righe
    return gruppi


# ------------------------------------------------------------------ gli argomenti, come li vuole il PC

_DETTE = (("colora", r"evidenz|color|sfondo|highlight|background|grassett|\bbold|format(?!o_file)|fill_?colou?r|dipin"), ("scritta", r"^(?!.*(?:togl|elimin|cancell|rimuov|delet|remov)).*(?:scritta|titolo|title|intestazion|heading|header|caption|nota$|frase|banner)"), ("grafico", r"^(?!.*(?:togl|elimin|cancell|rimuov|delet|remov)).*(?:grafic|chart|diagramm|istogramm)"),
          ("foglio", r"^foglio$|(?:aggiung|nuov|add|new|cre)\w*_?(?:un[oa]?_?|a_)?(?:nuov[oa]_)?(?:fogli|linguett|sched|(?:work)?sheet|tab\b)|(?:fogli|linguett|sched|sheet|tab)\w*_?(?:nuov|new)"),
          ("colonna", r"^colonna$|(?:aggiung|nuov|add|new|cre|calcol)\w*_?(?:una_?)?(?:colonn|column)|(?:colonn|column)\w*_?(?:nuov|new)"), ("compila", r"compil|riemp|complet|riport|fill|popul|popola|trascriv"),
          ("aggiungi", r"aggiung|inser|append|add|accod|nuov[ae]_?rig|new_?row|registr|segna|annot"), ("togli", r"togl|elimin|cancell|rimuov|delet|remov|drop"), ("ordina", r"ordin|sort"),
          ("scrivi", r"scriv|cambi|modific|aggiorn|impost|set\b|set_|updat|corregg|sostitu|aument|abbass|diminu|edit|write|change|replace"), ("guarda", r"guard|legg|mostr|info|strutt|elenc|descri|read|get|list|show|view|look"))


def che_cosa(a: dict) -> str:
    """Quale di quelle cose, anche detta con un'altra parola, o non detta: allora lo dicono gli altri dati."""
    detta = str(a.get("che") or a.get("azione") or "").strip().lower().replace(" ", "_")
    if detta in CHE and (detta != "foglio" or a.get("foglio")):
        return detta
    if a.get("uguale_a") and a.get("foglio"):   # «copia», «duplica»: la pagina 2027 uguale a quella del 2026 (foglio_uguale.py)
        return "foglio"
    for che, come in _DETTE:
        if detta and detta != "foglio" and re.search(come, detta):
            return che
    if not detta and a.get("valori") and not a.get("nome_colonna") and (a.get("nomi") or a.get("grafico") or re.search(r"(?i)grafic|colonn|barr|line|tort|aree?\b|istogramm|chart|bar|pie|dispers", str(a.get("tipo") or ""))):   # {"grafico":"colonne","valori":["Consumo (kWh)"],"nomi":"Giorno"}, senza «che»: due AI su due (2/1/2027)
        return "grafico"
    if a.get("nome_colonna"):
        return "colonna"
    if isinstance(a.get("righe"), list) and a["righe"]:
        return "compila" if all(isinstance(r, dict) and "quale" in r for r in a["righe"]) else "aggiungi"
    if a.get("valore") is not None and (a.get("quale") or a.get("casella") or a.get("tutte")):
        return "scrivi"
    return "guarda"


def _vero(v) -> bool:
    return v is True or str(v).strip().lower() in _SI


def _a_parole(quale):
    """{"Giocatore": "Marco Grassi", "Ora": "17:00"} → «Giocatore: Marco Grassi | Ora: 17:00»; {"riga": 7} → «riga 7»."""
    if isinstance(quale, dict):
        return " | ".join(f"riga {v}" if str(n).strip().lower() in ("riga", "row", "numero di riga") else f"{n}: {v}" for n, v in quale.items() if str(v if v is not None else "").strip())
    return [_a_parole(q) for q in quale] if isinstance(quale, list) else quale


_GUARDA = re.compile(next(come for che, come in _DETTE if che == "guarda"))


_DI_CONTORNO = ("azione", "file", "pc", "cartella", "in", "spiegazione", "mi_aspetto", "perche", "motivo", "mano", "numero", "nome", "intervallo", "da", "a", "quante", "pagina", "foglio_nome", "lingua")


def non_si_sa(argomenti: dict) -> str:
    """«che: celle», con dentro i valori nuovi: una cosa che qui non c'e'. Prima guardava e basta, e valeva come un cambio fatto (1/1/2027). "" = si capisce."""
    detta = str(argomenti.get("che") or argomenti.get("azione") or "").strip().lower().replace(" ", "_")
    suoi = [k for k, v in argomenti.items() if k not in DATI and k not in _DI_CONTORNO and v not in (None, "", [], {}, False)]
    if che_cosa(argomenti) != "guarda" or not detta and not suoi or _GUARDA.search(detta) and not suoi:
        return ""
    return (f"NON CAMBIATO ANCORA: pc_foglio non conosce «{detta or suoi[0]}», e il foglio e' rimasto com'era. «che» e' uno di questi: scrivi (una casella: {{\"che\":\"scrivi\",\"casella\":\"B2\",\"valore\":33}}; le righe che dici tu: «quale» o «tutte», «colonna», «valore», anche \"+10%\"), "
            "scritta (una frase in cima o in fondo, fuori dalla tabella: {{\"che\":\"scritta\",\"valore\":\"…\",\"dove\":\"in cima\"}}); compila (tante righe insieme: «righe» con «quale» e le colonne coi valori), aggiungi (righe nuove), togli, colonna, foglio, ordina, grafico, colora (lo sfondo: «colore» e «quale», «colonna» o «casella»), guarda. Rifalla cosi'.")


def per_il_pc(argomenti: dict, visti=(), chiesto="") -> dict:
    """Gli argomenti di pc_foglio come li vuole l'azione «foglio» del PC."""
    a = {k: v for k, v in argomenti.items() if k in DATI and v not in (None, [], {})}
    for k in ("righe", "valori"):
        if isinstance(a.get(k), str) and a[k].lstrip()[:1] in "[{" and len(a[k]) < 200_000:
            try:
                a[k] = json.loads(a[k])
            except (ValueError, RecursionError):
                pass
    if isinstance(a.get("righe"), dict):
        a["righe"] = [a["righe"]]
    for k in ("quale", "tranne"):
        if k in a:
            a[k] = _a_parole(a[k])
    for k in ("tutte", "al_contrario", "solo_vuote", "svuota", "anche_doppie"):
        if k in a:
            a[k] = _vero(a[k])
    for k in ("chi_c_e", "in_fila"):   # li decide la richiesta dell'utente, non l'AI
        a.pop(k, None)
    if "foglio" not in a and (suo := next((str(argomenti[k]) for k in ("nome_foglio", "nuovo_foglio", "foglio_nuovo") if isinstance(argomenti.get(k), str) and argomenti[k].strip()), "")):
        a["foglio"] = suo
    a["che"] = che_cosa({**argomenti, **a})
    if a["che"] == "grafico" and not a.get("tipo") and re.search(r"colonn|barr|line|tort|column|bar|pie|istogramm", suo := str(argomenti.get("grafico") or "")[:40].lower()):   # {"grafico": "colonne"}
        a["tipo"] = suo
    if a["che"] == "scritta" and not str(a.get("valore") or "").strip() and (suo := next((argomenti[k] for k in ("testo", "frase", "titolo", "scritta", "nota") if isinstance(argomenti.get(k), str) and argomenti[k].strip()), "")):
        a["valore"] = suo
    if a["che"] == "colora" and not str(a.get("colore") or a.get("valore") or "").strip():   # «evidenzia la riga 7»
        a["colore"] = next((str(argomenti[k]) for k in ("sfondo", "color", "background", "colore_sfondo", "formato", "stile") if isinstance(argomenti.get(k), str) and argomenti[k].strip()), "") or (colore_chiesto.chiesto(chiesto) or {}).get("colore") or "giallo"
    a = scritta_chiesta.giusta(a, chiesto)   # la frase da mettere in cima finiva in A1, al posto del nome della colonna (1/1/2027)
    if a["che"] != "scritta":
        a.pop("dove", None)
    if a["che"] in ("aggiungi", "compila") and "righe" in a:
        a["righe"] = _insieme(a["righe"])
    nuove = a["che"] == "aggiungi" or (a["che"] == "compila" and isinstance(a.get("righe"), list) and all(isinstance(r, dict) and len(r) > 1 and not any(str(k).strip().lower() == "quale" for k in r) for r in a["righe"])
                                       and righe_nuove(chiesto))   # «compila» cambierebbe chi c'e' gia', e i nuovi non ci entrerebbero: ci pensa foglio.fai
    if nuove:
        a.update({k: v for k, v in (("chi_c_e", chi_c_e_gia(chiesto)), ("in_fila", in_fila(chiesto))) if v})
    if a["che"] == "scrivi" and "valore" not in a and isinstance(a.get("righe"), list):   # tante caselle insieme: e' l'altra
        a["che"] = "compila"
    if a["che"] == "scrivi" and a.get("valore") == "":   # una casella da svuotare: il vuoto per strada si perde
        a.pop("valore")
        a["svuota"] = True
    if a["che"] == "compila" and lascia_scritte.resta_com_e(chiesto):   # la chiamata pronta lo diceva, l'AI l'ha rifatta senza, e un'allergia alle noci e' diventata «nessuna» (25/12/2026): lo mette il codice
        a["solo_vuote"] = True
    if a["che"] == "colonna" and not a.get("nome_colonna") and a.get("colonna"):
        a["nome_colonna"] = a.pop("colonna")
    file = argomenti.get("file") or argomenti.get("percorso") or argomenti.get("nome_file")
    file = [file] if isinstance(file, str) else [str(x) for x in file or [] if str(x).strip()]
    if not file and len(visti := list(visti)) == 1:
        file = visti
    fuori = {k: v for k, v in a.items() if v != ""}
    return {**fuori, "azione": "foglio", "file": file, **{k: argomenti[k] for k in ("pc", "cartella", "spiegazione") if argomenti.get(k)}}


# ------------------------------------------------------------------ com'e' fatto, e la chiamata gia' scritta

_COLONNE = re.compile(r"\b([A-Z]{1,3}) «([^»\n]{1,60})»")


def colonne(com_e: str) -> dict[str, dict[str, str]]:
    """{foglio: {lettera: nome della colonna}}, dalle parole di foglio.racconta."""
    fuori = {}
    for riga in str(com_e or "").splitlines():
        for m in re.finditer(r"Foglio «([^»\n]{1,60})»(?: \(nascosto\))?: ([^\n]*)", riga):
            if testa := re.search(r"nomi delle colonne alla riga \d+: ([^;\n]*)", m[2]):
                fuori[m[1]] = {c: n for c, n in _COLONNE.findall(testa[1])}
    return fuori


def _calcolate(com_e: str) -> set[str]:
    return {c for pezzo in re.findall(r"si calcola da sola ([^;\n]*)", str(com_e or "")) for c in re.findall(r"\b([A-Z]{1,3}) \(=", pezzo)}


_CHI_E = re.compile(r"nome|cognome|codice|articol|prodott|bambin|alunn|client|soc[io]|targa|descri|person|partecip|student|name|code|item|product|customer|member", _I)


def _radici(x) -> set[str]:
    return {p[:5] for p in re.findall(r"[a-z0-9]{3,}", liscio(str(x)))}


def _nominate(nomi: list[str], t: str) -> list[str]:
    """Le colonne di cui parla: «il telefono del genitore e le allergie» → Telefono, Allergie; «la colonna Arrivati» → quella, e non anche «Ordinati» perche' parla di un ordine."""
    for m in _LA_COLONNA.finditer(t):
        dopo = liscio(m["che"])
        if chiare := [n for n in nomi if re.match(rf"{re.escape(liscio(n))}(?!\w)", dopo)] or [n for n in nomi if (r := _radici(n)) and r <= _radici(" ".join(dopo.split()[:3]))]:
            return chiare
    dette = _radici(t)
    return [n for n in nomi if (r := _radici(n)) and r <= dette]


def _di_quanto(t: str) -> str:
    """«2 euro in piu'» → «+2»; «sconto del 10%» → «-10%». "" = non parla di alzare o abbassare."""
    if solo_il_conto.e_un_conto(t):
        return ""
    for m in list(_DI_QUANTO.finditer(t))[:12]:
        fine = t.find(". ", m.end())
        frase = t[max(0, t.rfind(". ", 0, m.start()) + 1, m.start() - 200):min(m.end() + 200, fine if fine >= 0 else len(t))]
        attaccate = f"{m['prima'] or ''}{m['dopo'] or ''}".lower()
        su = "pi" in attaccate or "more" in attaccate or not attaccate and bool(_IN_SU.search(frase))
        giu = "meno" in attaccate or "less" in attaccate or not attaccate and bool(_IN_GIU.search(frase))
        if su == giu:
            continue
        n = m["n"]
        if m["che"].lower().startswith("cent"):
            n = f"{int(re.sub(r'[.,].*', '', n)) / 100:.2f}".replace(".", ",")
        return ("+" if su else "-") + n + ("%" if m["che"] == "%" or m["che"].lower().startswith("per") else "")
    return ""


def _json(d: dict) -> str:
    return f"{NOME} con " + json.dumps(d, ensure_ascii=False)


_NON_UGUALE_PER_TUTTI = re.compile(r"\barrotond|\b(?:resta|restano|rimane|rimangono|lascia\w*) (?:a|com)\b|\bround(?:ed|ing)?\b|\b(?:auf|ab)?rund\w*|\barrondi|\bredonde|\barredond", _I)


# «Alza i prezzi del 10% e scrivi in alto che valgono da febbraio»: l'altra cosa chiesta non e' il nome delle righe da cambiare (1/1/2027: la chiamata pronta diceva «quale: e scrivi»)
_UN_ALTRA_COSA = re.compile(r"(?:^|[\s,])(?:e|ed|and|ma|but)?\s?(?:(?:poi|dopo|then|anche)\s)?(?:(?:scriv|mett|cambi|color|evidenzi|arrotond|aggiung|cancell|elimin|rinomin|spost|stamp|salv|mand|invi|conver|ordin|apri|chiud|crea|prepar|lasci|togli|tien|control|guard|calcol)"
                            r"(?:[aei]|ati|imi|ami|ici|aci|ilo|alo|imelo|amelo|ila|ala|ile|ale|ili|ali|imeli|ameli|imela|amela)|dimmi|dammi|fammi|fanne|fa[i']|mi\s(?:dici|fai|mandi|scrivi|stampi|salvi)|add|write|put|save|print|send|tell|show|round|then)(?!\w).*$|\s(?:e|ma|and|but)\s(?:quell[eioa]|those|the ones)\s.*\b(?:lasci|rest|riman|non|leave|keep).*$", _I | re.S)


def _aumento(t: str, file: str, nomi: list[str]) -> str:
    quanto = _di_quanto(t)
    if not quanto or _NON_UGUALE_PER_TUTTI.search(t) or len({m["n"] + m["che"][:1].lower() for m in list(_DI_QUANTO.finditer(t))[:12]}) > 1:   # un «+5%» solo non basta (1/1/2027: «quale: arrotondando ai vicini»)
        return ""
    senza = " ".join(re.sub(r"\b(?:di|del|dell')\s*(?=·)", " ", _DI_QUANTO.sub("·", re.sub(rf"{_FILE}", " ", _TRANNE.sub(" ", t)))).replace("·", " ").split())
    m = _CHI_PRIMA.search(senza) or _CHI_DOPO.search(senza)
    chi = m["chi"].strip(" '\"") if m else ""
    intero, chi = chi, re.sub(r"^(?:su[il]?|sull[aeo]|sugli|dei|delle|degli|ai|alle)\s(?=(?:prezz|cost|import))", "", _UN_ALTRA_COSA.sub("", chi).strip(" ,'\""), flags=_I)
    generico = bool(_GENERICO.fullmatch(liscio(chi))) or bool(intero) and not chi if m else bool(_TUTTI.search(t))
    if not m and not generico:   # detto in un modo che qui non si riconosce: meglio un vuoto da riempire che tutto il listino cambiato
        chi = "<le parole delle righe da cambiare>"
    prezzi = [n for n in nomi if _PREZZI.search(n)]
    dette = [n for n in _nominate(nomi, t) if n in prezzi] or prezzi
    tranne = (m["chi"].strip(" '\"") if (m := _TRANNE.search(t)) else "")
    if len(voci := re.split(r"\s*,\s*(?:e\s+)?(?=(?:le|i|gli|il|la|lo)\s|l')|\s+(?:e|ed|and)\s+(?=(?:le|i|gli|il|la|lo|the)\s|l')", tranne)) > 1:   # «tranne la caprese e la millefoglie»: sono due
        tranne = [re.sub(r"^(?:(?:le|i|gli|il|la|lo|the)\s+|l')", "", v, flags=_I) for v in voci]
    return _json({"file": [file], "che": "scrivi", **({} if generico else {"quale": chi}), "tutte": True, **({"tranne": tranne} if tranne else {}),
                  "colonna": dette[0] if len(dette) == 1 else "<la colonna dei prezzi: " + ", ".join(dette or nomi) + ">", "valore": quanto})


def chiamate(chiesto, file: str, com_e: str) -> list[str]:
    """Le chiamate per quello che chiede; e, se vuole una frase in cima o in fondo, anche quella, per ultima."""
    if not (c := scritta_chiesta.chiesta(chiesto)) or not (fogli := colonne(com_e)):
        return _le_altre(chiesto, file, com_e)
    foglio = scritta_chiesta.quale_foglio(c, com_e, file)
    foglio = f"<quale foglio: {', '.join(fogli)}>" if foglio is None else foglio
    return [*(_le_altre(c["resto"], file, com_e) if len(c["resto"]) > 12 else []), _json({"file": [file], **({"foglio": foglio} if foglio else {}), "che": "scritta", "valore": c["frase"], "dove": c["dove"]})]


def _le_altre(chiesto, file: str, com_e: str) -> list[str]:
    """Le chiamate per quello che chiede, coi nomi veri delle colonne. Quello che non si sa resta coi puntini, da riempire."""
    t, fogli = _testo(chiesto), colonne(com_e)
    if not fogli:
        return []
    if (q := pagina_uguale.quale(chiesto, list(fogli))) and pagina_uguale.quanto_e_suo(chiesto, file):   # in quel file, se non ne ha nominato un altro; «la pagina 2027 uguale a quella del 2026, ma vuota» (1/1/2027)
        return [_json(pagina_uguale.pronta(file, q)[1]) + " (la copia Jack, con le voci e le formule: non riscriverla riga per riga)"]
    if vuole_un_foglio(chiesto, file) and liscio(come_si_chiama(chiesto)) not in {liscio(f) for f in fogli}:   # «in un foglio nuovo li' dentro»: non si aggiunge in fondo a quello che c'e' (1/1/2027)
        return [_json({"file": [file], "che": "foglio", "foglio": come_si_chiama(chiesto) or "<il nome del foglio nuovo>", "righe": [{"<prima colonna>": "…", "<seconda colonna>": "…"}]})
                + " (crea il foglio nuovo dentro a questo file, con le colonne che servono e una riga per ognuno, tutte in una chiamata; gli altri fogli restano com'erano)"]
    foglio = next((f for f in fogli if len(fogli) > 1 and re.search(rf"\b{re.escape(liscio(f))}\b", liscio(t))), next(iter(fogli)))
    nomi, da_sole = list(fogli[foglio].values()), _calcolate(com_e)
    scritte = [n for c, n in fogli[foglio].items() if c not in da_sole]
    quello = {"foglio": foglio} if len(fogli) > 1 else {}
    if not _COLONNA_NUOVA.search(t) and (aumento := _aumento(t, file, nomi)):
        return [aumento if not quello else aumento[:-1] + f', "foglio": {json.dumps(foglio, ensure_ascii=False)}}}']
    fuori = []
    if _COLONNA_NUOVA.search(t):
        fuori.append(_json({"file": [file], **quello, "che": "colonna", "nome_colonna": "…", "valori": "<una formula coi nomi delle colonne, per esempio =Quantità*Prezzo; o un valore per ogni riga>"}))
    elif (m := _CAMBIA_UNO.search(re.sub(rf"\b(?:nel|nello|nella|in|sul)\s+(?:file |foglio )?{_FILE}", " ", t))) and len(quale := _nominate(scritte, m["che"])) == 1 and not re.search(r",| e quell", m["v"]):
        fuori.append(_json({"file": [file], **quello, "che": "scrivi", "quale": m["chi"].strip(), "colonna": quale[0], "valore": m["v"].strip(" \"'«»")}))
    elif not righe_nuove(chiesto) and (_RIEMPIE.search(t) or _COLONNA.search(t) and re.search(r"\baggiorn|\binseri|\bmetti|\bscriv|\bsegna|\bupdat", t, _I) or _PER_OGNI.search(t) and _AGGIUNGE.search(t) and _nominate(scritte, t)):
        chi = next((n for n in scritte if _CHI_E.search(n)), scritte[0] if scritte else nomi[0])
        quali = [n for n in _nominate(scritte, t) if n != chi] or [n for n in scritte if n != chi]
        fuori.append(_json({"file": [file], **quello, "che": "compila", "righe": [{chi: "…", **{n: "…" for n in quali[:6]}}], **({"solo_vuote": True} if lascia_scritte.solo_vuote(chiesto) else {})})
                     + f" («righe» = tutte insieme, una per ognuna da riempire: «{chi}» com'e' scritto nel foglio, e solo le colonne che sai)")
    elif righe_nuove(chiesto) or _AGGIUNGE.search(t) and not _di_quanto(t):
        fuori.append(_json({"file": [file], **quello, "che": "aggiungi", "righe": [{n: "…" for n in scritte[:12]}]}) + " (una riga nuova per ogni cosa da aggiungere, tutte in una chiamata; i totali si aggiornano da soli)")
    if _TOGLIE.search(t) and not fuori:
        fuori.append(_json({"file": [file], **quello, "che": "togli", "quale": "<le parole della riga>"}))
    if _ORDINA.search(t):
        dette = _nominate(nomi, t)
        fuori.append(_json({"file": [file], **quello, "che": "ordina", "colonna": dette[0] if len(dette) == 1 else "<" + ", ".join(nomi[:12]) + ">"}))
    if not fuori and _CAMBIA.search(t):
        dette = _nominate(scritte, t)
        fuori.append(_json({"file": [file], **quello, "che": "scrivi", "quale": "<le parole della riga>", "colonna": dette[0] if len(dette) == 1 else "<" + ", ".join(scritte[:12]) + ">", "valore": "…"}))
    return fuori


_DI_UN_FOGLIO = re.compile(r"\b(?:fogli[oa]?\b|excel|xls|colonn|rig(?:a|he)\b|casell|tabell|sheet|spreadsheet|columns?\b|rows?\b|cells?\b|tabelle|spalte|zeile|feuille|lignes?\b|hoja|columna|filas?\b|planilha|coluna|linhas?\b)", _I)


def _ne_parla(chiesto: str, file: str) -> bool:
    """Una tappa puo' essere tutta un'altra cosa: «guarda nel programma chi ha la bici 7» cominciava dal foglio della tappa di prima (25/12/2026)."""
    sue = {p[:5] for p in re.findall(r"[^\W\d_]{4,}", re.split(r"[\\/]", file)[-1].rpartition(".")[0].lower())}
    return bool(_DI_UN_FOGLIO.search(chiesto)) or dentro(chiesto) or any(p[:5] in sue for p in re.findall(r"[^\W\d_]{4,}", chiesto.lower()))


RIGA_PER_RIGA = "\nSi riempie senza aprirlo e senza rifarlo:"   # accanto a com'e' fatto c'e' gia' la chiamata con tutte le righe da riempire (valori_mancanti.prima_occhiata)


def _le_sue(chiesto, file: str, com_e: str) -> list[str]:
    """Le chiamate per quel foglio: quella con tutte le righe, se c'e'."""
    righe = com_e.partition(RIGA_PER_RIGA)[2]
    return [r[2:] for r in righe.splitlines() if r.startswith("- ")] if righe else chiamate(chiesto, file, com_e)


def pronte(chiesto, fogli: dict | None) -> str:
    """In fondo alla sua richiesta: com'e' fatto il foglio di cui parla, e come si cambia. "" = non ne parla, o non c'e'."""
    if not fogli or not isinstance(chiesto, str):
        return ""
    pezzi = []
    for file, com_e in [x for x in fogli.items() if _ne_parla(chiesto[:6000], x[0])][:3]:
        pezzi.append(f"«{file}» c'e' gia', ed e' fatto cosi'. {com_e}")
        if "\nQUELLO CHE HA DETTO L'UTENTE" not in com_e and RIGA_PER_RIGA not in com_e and dentro(chiesto) and (cc := chiamate(chiesto, file, com_e)):   # le caselle dette ci sono gia', una per una (caselle_dette.py)
            pezzi.append("Si cambia senza aprirlo e senza rifarlo:\n" + "\n".join(f"- {c}" for c in cc))
    return "\n".join(pezzi)


def segna(stato: dict, dove: str, com_e: str) -> None:
    """Com'e' fatto un foglio dell'utente, detto dal PC."""
    if dove and com_e:
        visti = stato.setdefault("fogli_visti", {})
        visti.pop(dove, None)
        visti[dove] = com_e[:1600]
        while len(visti) > 4:
            visti.pop(next(iter(visti)))


# ------------------------------------------------------------------ rifatto da capo invece che riempito

E_IL_SUO = "NON HO FATTO UN FILE NUOVO: l'utente vuole riempito il foglio che c'e' gia', e questi dati li ho messi li' dentro. "


def al_suo_posto(chiesto, fogli_nuovi, visti: dict | None) -> dict | None:
    """Sta per creare un foglio con le stesse colonne di quello che l'utente vuole riempito: gli argomenti di pc_foglio per riempire il suo. None = e' un foglio nuovo davvero."""
    if not visti or not dentro(chiesto) or _NUOVO.search(_testo(chiesto)):
        return None
    for dove, com_e in visti.items():
        for foglio, cc in colonne(com_e).items():
            veri = {liscio(n): n for n in cc.values()}
            for f in fogli_nuovi if isinstance(fogli_nuovi, list) else []:
                righe = f.get("righe") if isinstance(f, dict) else None
                if not isinstance(righe, list) or len(righe) < 2 or not all(isinstance(r, list) for r in righe):
                    continue
                testa = [veri.get(liscio(str(c))) for c in righe[0]]
                if sum(map(bool, testa)) < 2 or sum(map(bool, testa)) * 10 < len(testa) * 6:
                    continue
                nuove = [{n: v for n, v in zip(testa, r) if n and str(v if v is not None else "").strip()} for r in righe[1:]]
                if nuove := [r for r in nuove if len(r) > 1]:
                    return {"file": [dove], "foglio": foglio, "che": "compila", "righe": nuove, "solo_vuote": lascia_scritte.solo_vuote(chiesto)}
    return None


# ------------------------------------------------------------------ prima di dire «fatto»

def manca(stato: dict, chiesto: str) -> str:
    """Voleva cambiato un foglio che c'e', e dentro non e' cambiato niente. Torna le chiamate pronte."""
    visti = stato.get("fogli_visti") or {}
    if not visti or not dentro(chiesto) or {"foglio", "cambia_testo", "sposta_righe", "scrivi", "annulla"} & set(stato.get("fatto_ai_file") or ()):
        return ""
    nomi = {re.split(r"[\\/]", n)[-1].lstrip("*").lower() for n in nominati(chiesto)}
    for file, com_e in visti.items():
        corto = re.split(r"[\\/]", file)[-1].lower()
        if (not nomi or any(corto.endswith(n) for n in nomi)) and (cc := _le_sue(chiesto, file, com_e)):
            return f"Il foglio «{file}» non e' cambiato: dentro e' ancora com'era. Adesso:\n" + "\n".join(cc) + "\nSe invece non si puo' fare, di' all'utente che il foglio non l'hai cambiato e perche'."
    return ""
