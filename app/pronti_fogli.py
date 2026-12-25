"""Un foglio Excel dell'utente che c'e' gia': righe, prezzi, colonne e caselle da riempire, senza aprirlo e senza rifarlo (25/12/2026).

Provando Jack con un'AI vera su lavori mai visti: «riporta nell'elenco il telefono di ogni bambino» diventava un «elenco gita (2).xlsx» nuovo, e quello dell'utente restava vuoto; «le torte
costano 2 euro in piu'» diventava un elenco dei prezzi vecchi. La strada giusta e' lo strumento pc_foglio (sul PC: nel_foglio.py e foglio.py). Qui c'e' quello che serve perche' la prenda anche
un'AI piccola, al primo colpo: com'e' fatto il foglio nominato, guardato prima di cominciare; la chiamata gia' scritta coi nomi veri delle colonne; gli argomenti detti male messi a posto; e
un foglio rifatto da capo con le stesse colonne, che diventa quello dell'utente, riempito."""
from __future__ import annotations

import json
import re

from . import da_un_file
from .quale_riga import liscio

NOME = "pc_foglio"
TIPI = (".xlsx", ".xlsm")
CHE = ("guarda", "aggiungi", "compila", "scrivi", "togli", "colonna", "ordina")
DATI = ("che", "foglio", "righe", "quale", "tranne", "colonna", "valore", "casella", "tutte", "nome_colonna", "valori", "al_contrario", "solo_vuote", "svuota", "anche_doppie")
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
_NON_TOCCARE = re.compile(r"\bnon (?:toccar|modificar|cambiar|sovrascriv|cancellar)\w*|\b(?:gi[aà]|già) (?:scritt|compilat|mess|riempit)\w|\blasci\w* (?:com|cos[iì]|stare)|\bsolo (?:quell\w|le|i|dove|nelle|le caselle)\b[^.;\n]{0,30}\b(?:vuot|manc)|"
                          r"\bdove manca|\bdon['’]?t (?:touch|change|overwrite)|\bonly (?:the )?(?:empty|missing|blank)", _I)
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


def dentro(chiesto) -> bool:
    """Il cambiamento lo vuole dentro a quel foglio, non altrove: «con i prezzi di listino.xlsx compila il modulo del sito» no."""
    t = _testo(chiesto)
    return any(r.search(t) for r in _DENTRO) or bool(nominati(chiesto) and _di_quanto(t))


def l_ha_chiesto(che: str, chiesto) -> bool:
    """Per farlo senza chiedere: questa cosa l'ha detta lui."""
    t = _testo(chiesto)
    if che == "togli":
        return bool(_TOGLIE.search(t))
    if che == "ordina":
        return bool(_ORDINA.search(t) or re.search(r"\bdal(?:la|l['’])? (?:pi[uù]|A\b|primo|meno)", t, _I))
    if che == "aggiungi":
        return bool(_AGGIUNGE.search(t) or _RIEMPIE.search(t) or _CAMBIA.search(t))
    if che == "colonna":
        return bool(_COLONNA.search(t) or re.search(r"\bcalcol|\bcomput|\bberechn", t, _I) or _AGGIUNGE.search(t))
    return bool(_RIEMPIE.search(t) or _CAMBIA.search(t) or _AGGIUNGE.search(t) or _TOGLIE.search(t) or _di_quanto(t))


_DI_NUOVO = re.compile(r"\bun['’ ]?altr[ao]\b|\baltr[ie] (?:due|tre|\d)|\bdi nuovo\b|\bancora un|\banche se (?:c['’ ]?[eè]|ci sono) gi[aà]|(?<!in )\b(?:due|tre) volte\b|\bdoppi[oae]\b|\banother\b|\bone more\b|\bagain\b|\btwice\b|\bnoch (?:ein|mal)|"
                       r"\bencore un|\bune? autre\b|\botr[ao]\b|\boutr[ao]\b|\bde nuevo\b|\bde novo\b", _I)


_RIGA = re.compile(r"\brig(?:a|he)\b|\brows?\b|\blines?\b|\bzeilen?\b|\blignes?\b|\bfilas?\b|\blinhas?\b", _I)


def di_nuovo(chiesto) -> bool:
    """«Segna un altro caffe' nella cassa»: una riga uguale a quella che c'e' e' proprio quello che vuole."""
    return any(_DI_NUOVO.search(f) and (_AGGIUNGE.search(f) or _RIGA.search(f)) for f in re.split(r"[.;:!?](?:\s|$)", _testo(chiesto)))   # «me l'hanno consegnato in tre volte» non parla di righe


# ------------------------------------------------------------------ gli argomenti, come li vuole il PC

_DETTE = (("colonna", r"^colonna$|(?:aggiung|nuov|add|new|cre|calcol)\w*_?(?:una_?)?(?:colonn|column)|(?:colonn|column)\w*_?(?:nuov|new)"), ("compila", r"compil|riemp|complet|riport|fill|popul|popola|trascriv"),
          ("aggiungi", r"aggiung|inser|append|add|accod|nuov[ae]_?rig|new_?row|registr|segna|annot"), ("togli", r"togl|elimin|cancell|rimuov|delet|remov|drop"), ("ordina", r"ordin|sort"),
          ("scrivi", r"scriv|cambi|modific|aggiorn|impost|set\b|set_|updat|corregg|sostitu|aument|abbass|diminu|edit|write|change|replace"), ("guarda", r"guard|legg|mostr|info|strutt|elenc|descri|read|get|list|show|view|look"))


def che_cosa(a: dict) -> str:
    """Quale delle sette cose, anche detta con un'altra parola, o non detta: allora lo dicono gli altri dati."""
    detta = str(a.get("che") or a.get("azione") or "").strip().lower().replace(" ", "_")
    if detta in CHE:
        return detta
    for che, come in _DETTE:
        if detta and re.search(come, detta):
            return che
    if a.get("nome_colonna"):
        return "colonna"
    if isinstance(a.get("righe"), list) and a["righe"]:
        return "compila" if all(isinstance(r, dict) and "quale" in r for r in a["righe"]) else "aggiungi"
    if a.get("valore") is not None and (a.get("quale") or a.get("casella") or a.get("tutte")):
        return "scrivi"
    return "guarda"


def _vero(v) -> bool:
    return v is True or str(v).strip().lower() in _SI


# «Dove c'e' gia' scritto qualcosa non toccare»: la chiamata pronta diceva «solo_vuote», l'AI l'ha rifatta senza, e un'allergia alle noci e' diventata «nessuna» (25/12/2026). Lo mette il codice.
_GIA = r"\b(?:gi[aà]|già|already|schon|bereits|d[ée]j[aà]|já)\b"
_NON_SI_TOCCA = (r"(?:\bnon (?:l[oaie] |li |le |me l[oaie] |gliel[oaie] )?(?:tocc|cambi|modific|sovrascriv|cancell|riscriv|sostitu|scriv)\w*|(?<!non )\blasci\w*|\bsalta\w*|\b(?:don['’]?t|do not|never) (?:touch|change|overwrite|replace|modify|edit)|"
                 r"\b(?:leave|skip|keep)\b|\bnicht (?:[aä]nder|[uü]berschreib|anfass|ersetz)\w*|\blass\w*|\bne (?:touche|change|modifie|remplace|l['’][ée]crase)\w*|\blaisse\w*|\bno (?:l[oa]s? )?(?:toques|cambies|modifiques|sobrescribas|reemplaces)|"
                 r"\bdeja\w*|\bn[aã]o (?:toque|mexa|mude|altere|substitua|sobrescreva)|\bdeixe\w*)")
_RESTA_COM_E = re.compile(rf"{_GIA}[^.;:!?\n]{{0,60}}{_NON_SI_TOCCA}|{_NON_SI_TOCCA}[^.;:!?\n]{{0,60}}{_GIA}|\b(?:non|senza) sovrascriver\w*|\bwithout overwriting|\bohne [^.;\n]{{0,30}}[uü]berschreiben|\bsans [ée]craser|\bsin sobrescribir|"
                          r"\bsem sobrescrever|\bsol(?:o|tanto|amente) (?:(?:quell[eaio]|l[eao]|i|gli|dove|nelle|nei|alle|ai|a chi) )?(?:caselle |celle |righe |campi |posti )?(?:vuot|(?:ci |gli |le )?manc|bianc)|\bonly (?:the |fill )?(?:the )?(?:empty|blank|missing)|"
                          r"\bnur (?:die )?leere|\bseulement les (?:cases |cellules )?vides|\bsol[oa]mente las (?:celdas |casillas )?vac[ií]as|\bsolo las (?:celdas |casillas )?vac[ií]as|\bs[oó] as (?:c[ée]lulas )?vazias", _I)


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
    for k in ("tutte", "al_contrario", "solo_vuote", "svuota", "anche_doppie"):
        if k in a:
            a[k] = _vero(a[k])
    a["che"] = che_cosa({**argomenti, **a})
    if a["che"] == "scrivi" and "valore" not in a and isinstance(a.get("righe"), list):   # tante caselle insieme: e' l'altra
        a["che"] = "compila"
    if a["che"] == "scrivi" and a.get("valore") == "":   # una casella da svuotare: il vuoto per strada si perde
        a.pop("valore")
        a["svuota"] = True
    if a["che"] == "compila" and isinstance(chiesto, str) and _RESTA_COM_E.search(chiesto[:6000]):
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


def _aumento(t: str, file: str, nomi: list[str]) -> str:
    quanto = _di_quanto(t)
    if not quanto:
        return ""
    senza = " ".join(re.sub(r"\b(?:di|del|dell')\s*(?=·)", " ", _DI_QUANTO.sub("·", re.sub(rf"{_FILE}", " ", _TRANNE.sub(" ", t)))).replace("·", " ").split())
    m = _CHI_PRIMA.search(senza) or _CHI_DOPO.search(senza)
    chi = m["chi"].strip(" '\"") if m else ""
    generico = bool(_GENERICO.fullmatch(liscio(chi))) if m else bool(_TUTTI.search(t))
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
    """Le chiamate per quello che chiede, coi nomi veri delle colonne. Quello che non si sa resta coi puntini, da riempire."""
    t, fogli = _testo(chiesto), colonne(com_e)
    if not fogli:
        return []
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
    elif _RIEMPIE.search(t) or _COLONNA.search(t) and re.search(r"\baggiorn|\binseri|\bmetti|\bscriv|\bsegna|\bupdat", t, _I) or _PER_OGNI.search(t) and _AGGIUNGE.search(t) and _nominate(scritte, t):
        chi = next((n for n in scritte if _CHI_E.search(n)), scritte[0] if scritte else nomi[0])
        quali = [n for n in _nominate(scritte, t) if n != chi] or [n for n in scritte if n != chi]
        fuori.append(_json({"file": [file], **quello, "che": "compila", "righe": [{chi: "…", **{n: "…" for n in quali[:6]}}], **({} if re.search(r"\baggiorn|\bcorregg|\bcambi|\bsostitu", t, _I) and not _NON_TOCCARE.search(t) else {"solo_vuote": True})})
                     + f" («righe» = tutte insieme, una per ognuna da riempire: «{chi}» com'e' scritto nel foglio, e solo le colonne che sai)")
    elif _AGGIUNGE.search(t) and not _di_quanto(t):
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


def pronte(chiesto, fogli: dict | None) -> str:
    """In fondo alla sua richiesta: com'e' fatto il foglio di cui parla, e come si cambia. "" = non ne parla, o non c'e'."""
    if not fogli or not isinstance(chiesto, str):
        return ""
    pezzi = []
    for file, com_e in [x for x in fogli.items() if _ne_parla(chiesto[:6000], x[0])][:3]:
        pezzi.append(f"«{file}» c'e' gia', ed e' fatto cosi'. {com_e}")
        if dentro(chiesto) and (cc := chiamate(chiesto, file, com_e)):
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
                    return {"file": [dove], "foglio": foglio, "che": "compila", "righe": nuove, "solo_vuote": not re.search(r"\baggiorn|\bcorregg|\bcambi|\bsostitu", _testo(chiesto), _I) or bool(_NON_TOCCARE.search(_testo(chiesto)))}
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
        if (not nomi or any(corto.endswith(n) for n in nomi)) and (cc := chiamate(chiesto, file, com_e)):
            return f"Il foglio «{file}» non e' cambiato: dentro e' ancora com'era. Adesso:\n" + "\n".join(cc) + "\nSe invece non si puo' fare, di' all'utente che il foglio non l'hai cambiato e perche'."
    return ""
