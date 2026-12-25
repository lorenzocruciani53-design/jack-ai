"""Una chat letta all'indietro in una chiamata sola (25/12/2026).

Quello che c'e' scritto dentro una chat il programma non lo dice: si legge dall'immagine, e solo la parte che si vede. A «cosa mi ha scritto Marta la settimana scorsa?» l'AI doveva scorrere e
rileggere un pezzo alla volta, coi messaggi doppi, e di solito rispondeva con quello che aveva davanti. Qui lo fa il codice: scorre in su, riconosce le righe che aveva gia' letto, le unisce alle nuove,
si ferma dove serve (un giorno, un numero di messaggi, delle parole, il tempo) e torna in fondo.

Sta sul server e usa due azioni che il programma sul PC conosce da sempre (leggere le scritte, girare la rotella): vale anche per chi non l'ha ancora aggiornato. Un programma nuovo dice anche quanto e'
larga ogni scritta, e con quella chi ha scritto si capisce meglio. WhatsApp e' il caso guardato meglio; va con ogni chat dove l'ora sta in fondo al messaggio, i tuoi a destra e quelli degli altri a
sinistra. Un messaggio non si perde mai per strada in silenzio: dove l'ora non si legge si dice, e se si e' saltato un pezzo si dice."""
from __future__ import annotations

import asyncio
import re
import time
import unicodedata
from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, timedelta
from difflib import SequenceMatcher
from statistics import median

from . import date_campo, estranei, parole_pc, whatsapp_vista
from .tempo import GIORNI

SECONDI = 60       # quanto si va indietro al massimo; poi si torna in fondo
PAGINE = 45
MESSAGGI = 30      # se non e' detto fino a dove
SPAZIO = 9000      # quante lettere si danno all'AI
PAUSA = 1.0        # i messaggi piu' vecchi compaiono dopo un attimo: prima di dire che la chat comincia qui si aspetta
LARGO = 1280       # lo schermo nelle coordinate di Jack
CONTORNO = 4       # quanti messaggi attorno a uno trovato

# ------------------------------------------------------------------ fino a dove

_LINGUE = frozenset(("it", "en", "es", "fr", "de", "pt"))
_MESE = {n: i for i, nomi in enumerate(
    "gennaio january enero janvier januar janeiro|febbraio february febrero février fevrier februar fevereiro|marzo march mars märz maerz março|aprile april abril avril|maggio may mayo mai maio|"
    "giugno june junio juin juni junho|luglio july julio juillet juli julho|agosto august août aout|settembre september septiembre septembre setembro|ottobre october octubre octobre oktober outubro|"
    "novembre november noviembre novembro|dicembre december diciembre décembre decembre dezember dezembro".split("|"), 1) for n in nomi.split()}
_SETTIMANA = r"(?:settiman[ae]|weeks?|semanas?|semaines?|wochen?)"
_MESI = r"(?:mes[ei]|months?|mes(?:es)?|mois|monat(?:e|en|s)?)"
_GIORNI = r"(?:giorn[oi]|days?|d[ií]as?|jours?|tagen?|tage?)"
_ANNI = r"(?:ann[oi]|years?|a[nñ]os?|ans?|ann[ée]es?|jahre?n?)"
_SCORSO = r"(?:scors[oaie]|passat[oaie]|altra|last|previous|pasad[oa]s?|derni[eè]re?|letzte[nrsm]?|vorige[nrsm]?|vergangene[nrsm]?|passad[oa]s?)"
_QUESTO = r"(?:quest[oa]|this|est[ea]|cette|ce|diese[nrsm]?)"
_NUMERI = {p: n for n, parole in ((1, "un una uno un' a an one une ein eine einen einem einer um uma"), (2, "due two dos deux zwei dois duas"), (3, "tre three tres trois drei três"),
                                   (4, "quattro four cuatro quatre vier quatro"), (5, "cinque five cinco cinq fünf qualche alcuni pochi few unos quelques paar alguns"), (6, "sei six seis sechs"),
                                   (7, "sette seven siete sept sieben sete"), (8, "otto eight ocho huit acht oito"), (9, "nove nine nueve neuf neun"), (10, "dieci ten diez dix zehn dez"),
                                   (15, "quindici fifteen quince quinze fünfzehn"), (20, "venti twenty veinte vingt zwanzig vinte"), (30, "trenta thirty treinta trente dreißig trinta"),
                                   (50, "cinquanta fifty cincuenta cinquante fünfzig cinquenta"), (100, "cento hundred cien cent hundert cem")) for p in parole.split()}
_ULTIMI = r"(?:ultim[aei]|last|[uú]ltim[oa]s|derni[eè]re?s?|letzten?)"
_DA = re.compile(r"^(?:a partire )?(?:da|dal|dallo|dalla|dall['’]|dai|since|from|desde|depuis|seit|ab|a partir|fino a|until|till|up to|back to|hasta|jusqu|bis|at[eé])\b|\b(?:in poi|onwards?|en adelante|em diante)$")
_FINO = r"(?:fino a|almeno|up to|at least|hasta|al menos|jusqu'?[àa]|au moins|bis zu|mindestens|at[ée]|pelo menos|circa|about|pi[uù] di) "
_DI_OGGI = re.compile(r"\b(?:stamattina|stamani|stasera|stanotte|this (?:morning|afternoon|evening)|tonight|esta (?:mañana|tarde|noche|manhã|noite)|ce (?:matin|soir))\b")
_IERI_L_ALTRO = re.compile(r"l['’ ]?altro ?ieri|\baltroieri\b|\bavantieri\b|day before yesterday|\banteayer\b|\bantes de ayer\b|avant[- ]hier|\bvorgestern\b|\banteontem\b|\bantes de ontem\b")
_UN_MESSAGGIO = r"(?:messag\w{1,4}|mensaj\w{1,2}|mensage\w{1,2}|nachricht\w{0,2}|sms|righe|chat|conversa\w{0,6}|discussion|unterhaltung)"
_QUANTI = re.compile(rf"^(?:{_FINO})?(?:(?:gli|i|le|the|los|las|les|die|os|as|{_ULTIMI}) ){{0,3}}(\d{{1,4}})(?: {_ULTIMI})?(?: {_UN_MESSAGGIO}(?: \S{{1,20}}){{0,4}})?$")
# «Gli ultimi messaggi di Marta», «older messages»: non dice fin dove, e non sono parole da cercare.
_SOLO_MESSAGGI = re.compile(rf"^(?:\w{{1,3}} ){{0,2}}(?:(?:{_ULTIMI}|vecchi|precedenti|prima|older|old|previous|earlier|antiguos|anteriores|viejos|anciens|pr[ée]c[ée]dents|alten?|fr[üu]heren?|antigas) ){{0,2}}{_UN_MESSAGGIO}"
                            r"(?: (?:vecchi|precedenti|prima|antiguos|anteriores|viejos|anciens|pr[ée]c[ée]dents|antigas))?(?: (?:di|del|della|con|from|with|by|de|du|von|mit|da|do|com)(?: \S{1,20}){1,3})?$|^(?:indietro|back|atr[aá]s|zur[üu]ck)$")
_ANNO = re.compile(r"^(?:(?:tutto|il|nel|in|the|all|el|en|im|em|no|o|dal|anno|a[nñ]o|jahr|année|l'année|de|of) ){0,3}(20\d\d)$")
_IL_TRE = re.compile(r"^(?:(?:il|giorno|the|el|d[ií]a|le|der|dem|den|am|o|no|on) ){1,3}(\d{1,2})(?:°|º|\.|er|st|nd|rd|th)?$")
_PRIMO = re.compile(rf"\b(?:primo|first|primero|premier|ersten?|primeiro) (?=(?:di |de |of )?(?:{'|'.join(_MESE)})\b)")
# «Quando mi ha mandato l'indirizzo»: da cercare c'e' solo l'indirizzo.
_DELLA_DOMANDA = frozenset("mandato mandata mandati mandò inviato inviata inviò scritto scritta scrisse detto dato parlato sent told gave wrote written said mentioned talked about send mandó mandado envió enviado dijo escribió escrito dio habló "
                           "envoyé dit écrit parlé donné geschickt gesagt geschrieben gesendet gegeben mandou mandado enviou disse escreveu falou parole parola words word palabras palabra mots mot wörter wort palavras palavra".split())
_TUTTO = re.compile(r"^(?:\w{1,6} ){0,2}(?:d?all'|l')?(?:tutt[oaie]|all|everything|todos?|todas?|tout|toute|tous|alles?|tudo|inizio|principio|beginning|start|comienzo|d[eé]but|anfang|in[ií]cio)(?: (?:la|the|le|a|die) (?:chat|conversazione|"
                    r"conversation|conversaci[oó]n|discussion|conversa))?$")
_DI_CONTORNO = frozenset("a al ai alla da dal dalla di del della il lo la l i gli le fino tutto tutta tutti messaggi chat mattina pomeriggio sera notte in poi of the from since on until to all messages morning evening night "
                         "de del desde hasta el los las todo mensajes noche tarde du des depuis jusqu au le les messages matin soir von vom ab seit bis am der die das nachrichten morgen abend do da desde até o os as "
                         "mensagens manhã noite na no nas nos em au im in en on fine metà inizio primi ultimi early late mid middle end beginning finales mediados principios fin mi milieu début ende mitte anfang final meados início".split())
_UN_MESE = "|".join(sorted({*_MESE, *(n[:3] for n in _MESE)}, key=len, reverse=True))
_DATA = re.compile(r"\b(?:(?P<a>\d{4})-(?P<m>\d{1,2})-(?P<g>\d{1,2})|(?P<g2>\d{1,2})[/.-](?P<m2>\d{1,2})(?:[/.-](?P<a2>\d{4}|\d{2}))?|"
                   rf"(?P<g3>\d{{1,2}})(?:°|º|\.|er|st|nd|rd|th)?\s(?:di\s|de\s|of\s)?(?P<m3>{_UN_MESE})\.?(?:,?\s(?:del?\s)?(?P<a3>\d{{4}}))?|"
                   rf"(?P<m4>{_UN_MESE})\.?\s(?P<g4>\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s(?P<a4>\d{{4}}))?)(?![\w:])")
_DUE_GIORNI = re.compile(r"\b(\d{1,2})(?:°|º|\.|st|nd|rd|th)?\s?(?:al|a|-|–|e|to|and|and the|y|au|et|bis|und|ao)\s?(?:the\s|il\s|el\s)?" rf"(?=\d{{1,2}}(?:°|º|\.|st|nd|rd|th)?\s(?:di\s|de\s|of\s)?(?:{_UN_MESE})\b)")


@dataclass
class Fin:
    """Fino a dove si va indietro, e che cosa si vuole."""
    quanti: int = 0
    dal: date | None = None
    al: date | None = None                                   # None = fino a oggi
    parole: list[list[str]] = field(default_factory=list)    # una qualunque di queste, con tutte le sue parole nello stesso messaggio
    dette: list[list[str]] = field(default_factory=list)     # le stesse, com'erano scritte


def _data(anno, mese, giorno) -> date | None:
    try:
        return date(int(anno), int(mese), int(giorno))
    except ValueError:
        return None


def _passata(anno, mese, giorno, oggi: date) -> date | None:
    """Un giorno di una chat e' sempre gia' passato: senza anno e' l'ultimo che c'e' stato."""
    if anno:
        anno = int(anno) + (2000 if int(anno) < 100 else 0)
        return _data(anno, mese, giorno)
    return next((d for a in (oggi.year, oggi.year - 1, oggi.year - 4) if (d := _data(a, mese, giorno)) and d <= oggi), None)


def _date(t: str, oggi: date) -> list[date]:
    fuori, prima = [], None
    if m := _DUE_GIORNI.search(t):   # «dal 14 al 20 dicembre»: il mese e' detto una volta sola
        prima, t = m[1], t[:m.start()] + t[m.end():]
    for m in _DATA.finditer(t):
        g = m["g"] or m["g2"] or m["g3"] or m["g4"]
        nome = m["m3"] or m["m4"] or ""
        mese = m["m"] or m["m2"] or _MESE.get(nome) or next(n for k, n in _MESE.items() if k.startswith(nome))
        anno = m["a"] or m["a2"] or m["a3"] or m["a4"]
        d = _passata(anno, mese, g, oggi) or (_passata(anno, g, mese, oggi) if m["g2"] else None)   # «12/24»: all'americana
        if d and prima and (inizio := _data(d.year, d.month, prima)):
            fuori.append(inizio)
        fuori += [d] if d else []
    return fuori


def _periodo(t: str, oggi: date) -> tuple[date, date | None] | None:
    """«settimana scorsa», «ieri», «lunedì», «3 giorni fa», «15 dicembre»: (dal, al), con None = fino a oggi. None se non dice un giorno."""
    da_li, lunedi, primo = bool(_DA.search(t)), oggi - timedelta(oggi.weekday()), oggi.replace(day=1)
    if m := re.search(rf"\b(\d{{1,3}}|{'|'.join(_NUMERI)})\s?(?:{_ULTIMI}\s)?(?:({_GIORNI})|({_SETTIMANA})|({_MESI})|{_ANNI})\b", t):
        return oggi - timedelta(_NUMERI.get(m[1]) or int(m[1])) * (1 if m[2] else 7 if m[3] else 30 if m[4] else 365), None
    if _DI_OGGI.search(t):
        return oggi, None
    if re.search(rf"\b{_SCORSO} {_SETTIMANA}\b|\b{_SETTIMANA} {_SCORSO}\b", t):
        return lunedi - timedelta(7), None if da_li else lunedi - timedelta(1)
    if re.search(rf"\b{_SCORSO} {_MESI}\b|\b{_MESI} {_SCORSO}\b", t):
        return (primo - timedelta(1)).replace(day=1), None if da_li else primo - timedelta(1)
    if (anno := re.search(rf"\b{_SCORSO} {_ANNI}\b|\b{_ANNI} {_SCORSO}\b", t)) or re.search(rf"\b{_QUESTO}['’ ]? ?{_ANNI}\b|\bquest'anno\b", t) or (m := _ANNO.match(t)):
        quale = int(m[1]) if not anno and (m := _ANNO.match(t)) else oggi.year - bool(anno)
        return date(quale, 1, 1), None if da_li or quale >= oggi.year else date(quale, 12, 31)
    if re.search(rf"\b{_QUESTO} {_SETTIMANA}\b", t):
        return lunedi, None
    if re.search(rf"\b{_QUESTO} {_MESI}\b", t):
        return primo, None
    if re.search(rf"\b(?:ultim[ao]|[uú]ltim[ao]) {_SETTIMANA}\b", t):
        return oggi - timedelta(7), None
    if date_ := _date(_PRIMO.sub("1 ", t), oggi):
        return min(date_), max(date_) if len(date_) > 1 else None
    if m := _IL_TRE.match(t):
        d = next((d for quando in (primo, primo - timedelta(1), (primo - timedelta(1)).replace(day=1) - timedelta(1)) if (d := _data(quando.year, quando.month, m[1])) and d <= oggi), None)
        return (d, None) if d else None
    if _IERI_L_ALTRO.search(t):
        d = oggi - timedelta(2)
        return d, None if da_li else d
    parole = re.findall(r"[^\W\d_]+(?:['’-][^\W\d_]+)*", t)
    if sum(p not in _DI_CONTORNO and not re.fullmatch(_SCORSO, p) for p in parole) > 1:   # «la cena di sabato»: parole da cercare
        return None
    for p in parole:
        n = whatsapp_vista.giorno(p, _LINGUE)
        n = whatsapp_vista.giorno(p + "-feira", _LINGUE) if n is None and p not in ("quarta", "quinta", "segunda") else n
        if n is not None:
            d = _nel_giorno(n, oggi)
            return d, None if da_li or not n else d
    for p in parole:
        if mese := _MESE.get(p):
            anno = next((int(a) for a in re.findall(r"\b(20\d\d)\b", t)), oggi.year if mese <= oggi.month else oggi.year - 1)
            fine = (date(anno, mese, 28) + timedelta(4)).replace(day=1) - timedelta(1)
            return date(anno, mese, 1), None if da_li or fine >= oggi else fine
    return None


def _nel_giorno(n: int, oggi: date) -> date:
    """0 oggi, 1 ieri, 2 lunedì … 8 domenica: l'ultimo che c'e' stato prima di oggi."""
    return oggi - timedelta(n if n < 2 else (oggi.weekday() - (n - 2)) % 7 or 7)


def fin_dove(indietro, cerca, oggi: date) -> Fin:
    detto = " ".join(str("" if indietro is None or isinstance(indietro, bool) else indietro).split())[:200]
    t, f = detto.lower().replace("’", "'").strip(" .!?«»\"'"), Fin()
    parole = " ".join(str(cerca or "").split())[:200]
    if (m := _QUANTI.match(t)) and not _ANNO.match(t) and not _IL_TRE.match(t):
        f.quanti = int(m[1]) or MESSAGGI
    elif m := _QUANTI_CHIESTI.search(t) or re.match(rf"({_N}) {_UN_MESSAGGIO}\b", t):   # «gli ultimi tre messaggi»
        n = next(x for x in m.groups() if x)
        f.quanti = int(_NUMERI.get(n, n)) or MESSAGGI
    elif t and not _TUTTO.match(t):
        if periodo := _periodo(t, oggi):
            f.dal, f.al = min(periodo[0], oggi), periodo[1]
        elif t not in ("si", "sì", "yes", "true", "vero") and not _SOLO_MESSAGGI.match(t):
            parole = f"{parole}, {detto}" if parole else detto
    for una in re.split(r"[,;|/]|\s(?:o|or|ou|oder)\s", re.sub(r"\b[^\W\d_]{1,5}['’](?=\w)", "", parole)):   # «sull'indirizzo»
        if pezzi := [p for p in re.findall(r"\w+", una) if p.lower() not in whatsapp_vista._NON_NOMI and p.lower() not in _DELLA_DOMANDA and (len(p) > 2 or p.isdigit() or not p.isascii())]:
            f.dette.append(pezzi)
            f.parole.append([liscio(p) for p in pezzi])
    if not (f.quanti or f.dal or f.parole or t and _TUTTO.match(t)):
        f.quanti = MESSAGGI
    return f


# «Cosa mi ha scritto Marta la settimana scorsa?»: nell'elenco delle chat si vede solo l'ultimo messaggio. Quello che va in «indietro» si trova gia' nella richiesta.
_N = r"(?:\d{1,3}|" + "|".join(k for k in _NUMERI if k.isalpha() and len(k) > 2 and _NUMERI[k] > 1) + ")"
_QUANTI_CHIESTI = re.compile(rf"\b(?:{_ULTIMI} ({_N}) {_UN_MESSAGGIO}|({_N}) {_ULTIMI} {_UN_MESSAGGIO}|(\d{{2,3}}) {_UN_MESSAGGIO})\b")
_UN_PERIODO = re.compile(rf"\b(?:{_ULTIMI} )?(?:{_N}|un[oa']?|an?|one|une?|eine[mnr]?) ?(?:{_ULTIMI} )?(?:{_GIORNI}|{_SETTIMANA}|{_MESI})\b|\b{_SCORSO} (?:{_SETTIMANA}|{_MESI}|{_ANNI})\b|\b(?:{_SETTIMANA}|{_MESI}|{_ANNI}) {_SCORSO}\b|"
                         rf"\b{_QUESTO} (?:{_SETTIMANA}|{_MESI})\b|{_IERI_L_ALTRO.pattern}|{_DATA.pattern}")
_NON_ANCORA = re.compile(r"\b(?:fra|tra|entro|ogni|per|in|within|every|for|next|dentro de|en|cada|dans|chaque|pendant|prochaine?|binnen|innerhalb|alle|f[üu]r|n[äa]chste[nrsm]?|daqui a|em|por|prossim[oa]|pr[oó]xim[oa]) (?:the |le |il |la |el )?$")
_POI = re.compile(r"^ (?:prossim[oa]|next|que viene|pr[oó]xim[oa]|que vem|prochaine?)\b")
CERCA_QUANDO = re.compile(r"(?i)\b(?:quando|when|cu[aá]ndo|quand|wann)\b[^.!?\n]{0,80}?\b(?:mandat[oaei]|mandò|scritt[oaei]|scrisse|dett[oaei]|disse|inviat[oaei]|dat[oaei]|chiest[oaei]|parlat[oaei]|sen[dt]|told?|tell|said|say|g[ai]ve|wrote|write|ask(?:ed)?|"
                     r"mand[oó]|envi[oó]|dijo|escribi[oó]|dio|pidi[oó]|habl[oó]|envoy[ée]e?s?|dite?s?|[ée]crite?s?|donn[ée]e?s?|demand[ée]e?s?|parl[ée]|geschickt|gesagt|geschrieben|gegeben|gefragt|mandou|enviou|disse|escreveu|deu|pediu|falou)\b")
_AIUTI = frozenset("mi ti ci vi ha hai hanno l' lo la le li gli io lui lei did does has have had he she they me us him them it is was the se nos le les lo ha han él ella a ont ai as est-ce que qu'il qu'elle il elle ils elles t-il t-elle hat haben "
                   "mir mich uns er sie es ihm ihr ele ela eles elas lhe jack per favore please favor bitte whatsapp chat".split())


def da_chiedere(richiesta, nome: str = "") -> str:
    """Quello che va in «indietro» per una richiesta: «settimana scorsa», «30», «indirizzo». "" se non chiede messaggi vecchi. «nome»: di chi e' la chat («Calcetto giovedì» non e' un giorno)."""
    t = " ".join(str(richiesta if isinstance(richiesta, str) else "")[:600].lower().replace("’", "'").split())
    del_nome = set(re.findall(r"\w+", nome.lower()))
    if m := _QUANTI_CHIESTI.search(t):
        n = m[1] or m[2] or m[3]
        return str(_NUMERI.get(n, n))
    for m in _UN_PERIODO.finditer(t):
        if not _NON_ANCORA.search(t[max(0, m.start() - 24):m.start()]) and not _POI.match(t[m.end():m.end() + 14]):
            return m.group().strip()
    for m in re.finditer(r"[^\W\d_]+(?:['-][^\W\d_]+)*", t):
        p = m.group().split("'")[-1]
        if whatsapp_vista.giorno(p, _LINGUE) is not None and len(p) > 3 and p not in del_nome and not _NON_ANCORA.search(t[max(0, m.start() - 24):m.start()]) and not _POI.match(t[m.end():m.end() + 14]):
            return p
    if m := CERCA_QUANDO.search(t):
        parole = [p for p in re.findall(r"\w+", re.sub(r"\b[^\W\d_]{1,5}'(?=\w)", "", re.split(r"[.!?\n]", t[m.start():])[0]))
                  if len(p) > 2 and p not in whatsapp_vista._NON_NOMI and p not in _DELLA_DOMANDA and p not in _AIUTI and p not in del_nome and not CERCA_QUANDO.fullmatch("quando " + p)]
        return " ".join(parole[:4])
    return ""


def senza_il_nome(f: Fin, nome: str) -> None:
    """«l'indirizzo di Marta», nella chat di Marta: il suo nome nei messaggi non c'e'."""
    suo = {liscio(p) for p in re.findall(r"\w+", nome)}
    for quale in (f.parole, f.dette):
        quale[:] = [[p for p in una if liscio(p) not in suo] or una for una in quale]


def _c_e(parole: list[list[str]], testo: str, almeno_una: bool = False) -> bool:
    """In quel messaggio c'e' una delle cose cercate? Tutte le sue parole, o tutte meno una se sono tante; quelle lunghe anche al plurale: «indirizzo» trova «indirizzi»."""
    dentro, attaccate = [liscio(p) for p in re.findall(r"\w+", testo)], liscio(testo)

    def ce(p: str) -> bool:   # il cinese e il giapponese non staccano le parole
        return any(d == p or len(p) > 3 and d.startswith(p if len(p) < 6 else p[:max(5, len(p) - 2)]) for d in dentro) or not p.isascii() and p in attaccate
    return any(sum(map(ce, una)) >= (1 if almeno_una else len(una) - (len(una) > 2)) for una in parole)


def _forse(parole: list[list[str]], attaccate: str) -> bool:
    """In quella riga c'e' l'inizio di una delle parole cercate? Senza guardare altro: per decidere se vale la pena."""
    return any(p[:max(5, len(p) - 2)] in attaccate for una in parole for p in una)


# ------------------------------------------------------------------ una pagina letta dal PC

_SCRITTA = re.compile(r"- \[(\d{1,5}),(\d{1,5})(?:,(\d{1,5}))?\] (.+)")
_FINESTRA = re.compile(r"finestra «(.{0,120}?)» \(\[")
_SI_CONFONDONO = str.maketrans("l1|!j05$", "iiiiioss")


def liscio(testo) -> str:
    """Per confrontare due letture della stessa riga: senza spazi, accenti e segni, e con uguali le lettere che il lettore scambia."""
    t = unicodedata.normalize("NFKD", str(testo or "").lower()).translate(_SI_CONFONDONO)
    return "".join(c for c in t if c.isalnum())


@dataclass
class Riga:
    testo: str
    x: float           # il centro
    y: float
    largo: float = 0   # 0 = il programma sul PC non lo dice
    l: str = ""
    giorni: tuple = () # una scritta che dice un giorno: quali puo' essere

    @property
    def sin(self) -> float:
        return self.x - self.largo / 2

    @property
    def des(self) -> float:
        return self.x + self.largo / 2


_STRETTE, _MEZZE, _LARGHE = set("ijlI.,:;'’|!()[] "), set("ftr-\""), set("mwMW@%")


def _in_lettere(testo: str) -> float:
    """Quanto e' larga una scritta, contando quanto sono alte le sue lettere (Segoe UI, Arial: sbaglia di un ventesimo)."""
    return sum(0.26 if c in _STRETTE else 0.35 if c in _MEZZE else 0.86 if c in _LARGHE else 0.65 if c.isupper() else 0.54 for c in testo)


def pagina(testo, oggi: date, lingue=frozenset()) -> list[Riga]:
    fuori = []
    for riga in str(testo or "").split("\n"):
        if m := _SCRITTA.fullmatch(riga.strip()):
            t = " ".join(m[4].split())
            fuori.append(Riga(t, int(m[1]), int(m[2]), int(m[3] or 0), liscio(t), _che_giorno(t, oggi, lingue)))
    return fuori


def _lingue_di(righe: list[Riga]) -> frozenset[str]:
    """In che lingua e' WhatsApp, dalle scritte delle sue caselle. Vuoto = non si capisce."""
    nomi = [r.testo for r in righe if parole_pc.a_chi_scrive(r.testo) is not None or parole_pc.cerca_una_chat(r.testo)]
    return frozenset(k for k, spia in whatsapp_vista._SPIE.items() if any(spia.search(n) for n in nomi))


_LETTI = {k: {liscio(p): n for p, n in giorni.items()} for k, giorni in whatsapp_vista._GIORNI.items()}
_TU = {liscio(p) for p in (*parole_pc.WA_TU, *whatsapp_vista._TU_DI_TUTTE)}


def _che_giorno(testo: str, oggi: date, lingue=frozenset()) -> tuple[date, ...]:
    """«Ieri», «MARTEDÌ», «12/12/2026», «December 12, 2026», come stanno in mezzo a una chat: i giorni che puo' voler dire, prima quello scritto all'europea."""
    if not 2 <= len(testo) <= 32:
        return ()
    l = liscio(testo)
    n = next((_LETTI[k][l] for k in (lingue or _LETTI) if l in _LETTI[k] and (lingue or len(l) > 3)), None)
    if n is not None:
        return (_nel_giorno(n, oggi),)
    if not re.search(r"\d", testo):
        return ()
    stretto = re.sub(r"(?<=[\d/.-])\s+(?=[\d/.-])", "", testo)
    if m := re.fullmatch(r"\W{0,2}(?:(\d{4})[/.-](\d{1,2})[/.-](\d{1,2})|(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2}))\W{0,2}", stretto):
        coppie = [(m[1], m[2], m[3])] if m[1] else [(m[6], m[5], m[4]), (m[6], m[4], m[5])]
    elif re.search(r"\d{4}", testo) and not re.search(r"\d[:.]\d\d\b", testo) and any(p in _MESE for p in re.findall(r"[^\W\d_]{3,}", testo.lower())):
        coppie = date_campo._giorni(testo, oggi)
    else:
        return ()
    giorni = [_passata(*c, oggi) for c in coppie if c[0]]
    return tuple(dict.fromkeys(g for g in giorni if g and g <= oggi))


def _uguali(a: str, b: str) -> bool:
    if a == b or min(len(a), len(b)) < 6:
        return a == b
    s = SequenceMatcher(None, a, b, autojunk=False)
    return s.real_quick_ratio() >= 0.8 and s.quick_ratio() >= 0.8 and s.ratio() >= 0.8


def _stesso_nome(a: str, b: str) -> bool:
    """«Marta» e «Morta»: anche un nome corto si puo' leggere con una lettera sbagliata."""
    return _uguali(a, b) or len(a) == len(b) > 3 and sum(x != y for x, y in zip(a, b)) == 1


def _stessa(a: Riga, b: Riga) -> bool:
    """La stessa scritta in due letture, anche se in una l'ora le e' rimasta attaccata («Arrivo», «Arrivo 17:33»)."""
    if abs(a.x - b.x) <= 6 and _uguali(a.l, b.l):
        return True
    corta, lunga = sorted((a.l, b.l), key=len)
    return abs(a.sin - b.sin) <= 5 and len(corta) > 3 and (lunga.startswith(corta) or len(corta) > 7 and _uguali(corta, lunga[:len(corta)]))


def _ferme(a: list[Riga], b: list[Riga]) -> list[Riga]:
    """Le righe di «a» che in «b» sono rimaste dov'erano."""
    return [r for r in a if any(abs(r.x - k.x) <= 4 and abs(r.y - k.y) <= 2 and _uguali(r.l, k.l) for k in b)]


def _discesa(a: list[Riga], b: list[Riga], alto: float, basso: float, atteso: float = 0) -> float:
    """Di quanto sono scesi i messaggi fra due letture («a» prima, «b» dopo). Le stesse parole tornano spesso, in una chat: quella giusta e' la discesa con cui si ritrovano quasi tutte le righe che si
    dovrebbero vedere ancora, non una sola. Quelle sopra «alto» non contano: li' il giorno copre un pezzo dei messaggi. 0 = non si capisce."""
    coppie = [(rb.y - ra.y, ra) for ra in a for rb in b if rb.y - ra.y > 2 and _stessa(ra, rb)]
    if not coppie:
        return 0
    peso = lambda r: min(len(r.l), 20) + 2  # noqa: E731
    migliore = (0.0, 0.0)
    for d in sorted({d for d, _ in coppie}):
        viste = {id(ra): ra for e, ra in coppie if abs(e - d) <= 2}
        attese = [r for r in a if r.y > alto and r.y + d < basso - 8]
        trovato, perso = sum(map(peso, viste.values())), sum(peso(r) for r in attese if id(r) not in viste)
        vicino = atteso and abs(d - atteso) <= max(6, atteso * 0.06)
        if trovato >= perso * 0.8 and (vicino or len(viste) > 2 or len(viste) > 1 and trovato >= 24 and not atteso):
            migliore = max(migliore, ((trovato - perso * 0.7) * (1.5 if vicino else 1), median(e for e, _ in coppie if abs(e - d) <= 2)))
    return migliore[1]


# ------------------------------------------------------------------ dalle righe ai messaggi

_C = r"[\dOolI|]"
_ORA = re.compile(rf"\W{{0,3}}({_C}(?:\s?{_C})?)\s?[:.,;•·h-]?\s?({_C}\s?{_C})(?:\s?([ap])\.?\s?m\b\.?)?(?:\s?[^\s\d]\S{{0,3}}){{0,2}}\W{{0,3}}", re.I)
# «午後9:42», «9:42 م», «9:42 μ.μ.»: mattina e sera dove non si scrivono am e pm.
_MATTINA = re.compile(r"上午|早上|凌晨|清晨|오전|午前|ص|π\.?\s?μ\b\.?|\bSA\b")
_SERA = re.compile(r"下午|中午|晚上|오후|午後|م|μ\.?\s?μ\b\.?|\bCH\b")
# «Modificato 21:40»: la parolina prima dell'ora la mette WhatsApp.
_MODIFICATO = re.compile(r"(?i)^(?:modificat[oa]|edited|editad[oa]|modifi[ée]e?|bearbeitet|bewerkt|redigerat?|editat|muokattu|edytowano|изменено|змінено|düzenlendi|diedit)\s+")
_UN_ORA_NEL_TESTO = re.compile(r"(?i)(?:\b(?:alle|ore|dalle|le|verso|at|by|from|to|until|las|à|às|a|vers|um|gegen|bis|ab|von)|[-–:])$")
_DURATA = re.compile(r"\W{0,3}\d{1,2}\s?[:.]\s?\d\s?\d\W{0,2}")
_MEZZA_ORA = re.compile(r"\W{0,2}\d{1,2}\s?[:.•·<]{1,2}\s?\w{0,2}\W{0,2}\w?")
_SBARRE = re.compile(r"(?=.{4})(?:[Il|i!1.,'’`•·_–-]{1,3}(?:\s|$)){2,80}")


def ora_di(testo: str) -> str:
    """«21:40», «1 9:55 w» (le due spunte), «1728» (i due punti non si sono letti), «9:40 PM»: l'ora di un messaggio. "" se la scritta non e' solo quella."""
    if len(testo) > 40 or not re.search(r"\d", testo):
        return ""
    testo = _MODIFICATO.sub("", testo)
    for regola, latino in ((_MATTINA, " am"), (_SERA, " pm")):
        if m := regola.search(testo):
            testo = f"{testo[:m.start()]}{testo[m.end():]}".strip() + latino
            break
    m = _ORA.fullmatch(testo)
    if not m:
        return ""
    ore, minuti = (int(re.sub(r"\s", "", re.sub(r"[lI|]", "1", re.sub(r"[Oo]", "0", x)))) for x in (m[1], m[2]))
    if m[3]:
        ore = ore % 12 + (12 if m[3].lower() == "p" else 0)
    return f"{ore:02d}:{minuti:02d}" if ore < 24 and minuti < 60 else ""


def _ora_attaccata(testo: str) -> tuple[str, str] | None:
    """«Ok 21:40»: ogni tanto il lettore attacca l'ora all'ultima parola. (il messaggio, l'ora)."""
    parole = testo.split(" ")
    for n in (1, 2, 3):
        if len(parole) > n and re.match(r"\d{1,2}[:.•·-]\d|\d{4}\W?$|\d$", parole[-n]) and (ora := ora_di(" ".join(parole[-n:]))):
            prima = " ".join(parole[:-n])
            return None if _UN_ORA_NEL_TESTO.search(prima) else (prima, ora)
    return None


def _vocale(durata: str) -> str:
    cifre = re.sub(r"\D", "", durata)
    return f"[vocale di {int(cifre[:-2])} minuti e {int(cifre[-2:])} secondi]" if int(cifre[:-2]) else f"[vocale di {int(cifre[-2:])} secondi]"


_FOTO = "[foto, video o adesivo]"


@dataclass
class Linea:
    """Le scritte alla stessa altezza dentro una chat, e l'ora se in fondo c'e'."""
    y: float
    righe: list[Riga]
    ora: str = ""
    k: Riga | None = None

    @property
    def sin(self) -> float:
        return min(r.sin for r in self.righe) if self.righe else self.k.sin

    def testo(self, con_l_ora: bool = False) -> str:
        return " ".join(r.testo for r in [*self.righe, *([self.k] if con_l_ora and self.k else [])])


@dataclass
class Messaggio:
    testo: str
    y: float
    ora: str = ""             # "" = non si e' letta
    mio: bool | None = None   # None = non si capisce di chi e'
    chi: str = ""             # nei gruppi
    cita: str = ""            # il messaggio a cui risponde
    giorno: date | None = None
    avviso: bool = False      # una scritta di WhatsApp in mezzo alla chat
    forse: str = ""           # l'ora era attaccata al testo: puo' essere del messaggio («ci vediamo alle 21:30»)


def _vicine(tutte: list, y: float, prima: float, dopo: float) -> list:
    """Quelle, in fila per altezza, che stanno fra «prima» sopra e «dopo» sotto."""
    return tutte[bisect_left(tutte, y - prima, key=lambda r: r.y):bisect_right(tutte, y + dopo, key=lambda r: r.y)]


def _linee(righe: list[Riga], alta: float) -> list[Linea]:
    righe = sorted(righe, key=lambda r: r.y)
    sbarre = [r for r in righe if _SBARRE.fullmatch(r.testo)]   # il disegno di un vocale
    via = {id(r) for r in sbarre}
    ore = {id(r): (r, o) for r in righe if id(r) not in via and not r.giorni and (o := ora_di(r.testo))}
    con_ora = [r for r, _o in ore.values()]
    # Due ore alla stessa altezza: quella a sinistra e' quanto dura un vocale, o un messaggio che e' solo un'ora. Una da sola, sotto l'inizio delle sbarre, e' ancora quanto dura.
    for r in con_ora:
        dopo = max((k.sin for k in _vicine(con_ora, r.y, alta * 0.45, alta * 0.45) if k.x > r.x), default=0)
        sotto = [k.sin for k in _vicine(sbarre, r.y, alta * 2.5, alta * 0.5)]
        if vocale := _DURATA.fullmatch(r.testo) and (dopo - r.des > alta * 4 or sotto and abs(r.sin - min(sotto)) < alta * 2.5):
            r.testo = _vocale(r.testo)
        if vocale or dopo:
            del ore[id(r)]
    linee: list[Linea] = []
    for r in righe:
        if id(r) in via or id(r) in ore:
            continue
        if linee and r.y - linee[-1].y <= alta * 0.3:
            linee[-1].righe.append(r)
            linee[-1].righe.sort(key=lambda r: r.x)
        else:
            linee.append(Linea(r.y, [r]))
    zero_davanti = any(re.match(r"\W{0,2}0\d\W", k.testo) for k, _ in ore.values())   # «09:28»: qui le ore hanno sempre due cifre
    da_sole: list[Linea] = []
    for k, o in ore.values():   # l'ora sta un filo piu' in basso dell'ultima riga, o da sola sotto
        sua = min((x for x in _vicine(linee, k.y, alta * 0.55, alta * 0.45) if not x.k), key=lambda x: abs(k.y - x.y), default=None)
        if zero_davanti and re.match(r"\W{0,2}\d[:.]", k.testo):   # «Arrivo 1» e «2:50»: erano «Arrivo» e «12:50»
            cifra = re.search(r"\s([012])$", sua.righe[-1].testo) if sua else None
            o = ora_di(cifra[1] + k.testo.lstrip(" .,:'")) if cifra else ""
            if o:
                sua.righe[-1].testo = sua.righe[-1].testo[:-2]
        if sua:
            sua.ora, sua.k = o, k
        else:
            da_sole.append(Linea(k.y, [], o, k))
    return sorted(linee + da_sole, key=lambda x: x.y)


def _quanto_e_grande(righe: list[Riga], attesa: float) -> float:
    """Quanto e' grande una lettera, se il programma sul PC non dice quanto sono larghe le scritte: quella con cui i messaggi degli altri cominciano tutti nello stesso punto."""
    corte = [(r.x, _in_lettere(r.testo) / 2) for r in righe if len(r.testo) > 5 and not r.giorni and not ora_di(r.testo) and not _ora_attaccata(r.testo) and _in_lettere(r.testo) < 25]

    def in_fila(lettera: float) -> float:
        punti = Counter(int((x - lettera * meta) // 4) for x, meta in corte)
        return max(punti[p] + punti[p + 1] for p in list(punti)) * (1.15 if abs(lettera / attesa - 1) < 0.08 else 1)
    if len(corte) < 8:
        return attesa
    quanti = {7 + n * 0.25: in_fila(7 + n * 0.25) for n in range(60)}
    return median(k for k, v in quanti.items() if v == max(quanti.values()))


def _il_centro(righe: list[Riga]) -> float:
    """La meta' del riquadro dei messaggi: li' stanno i giorni. 0 = non se ne vede nessuno."""
    x = [r.x for r in righe if r.giorni]
    migliore = max(x, key=lambda c: sum(abs(c - v) <= 6 for v in x), default=0)
    return median(v for v in x if abs(v - migliore) <= 6) if x else 0


def messaggi(righe: list[Riga], alta: float, nome: str = "", membri: tuple = (), gruppo: bool = False, bordo: float = 0) -> list[Messaggio]:
    """I messaggi che si leggono in quelle righe, dal piu' vecchio. Il giorno lo mette «coi_giorni». «bordo»: dove comincia la chat, se si sa."""
    centro = _il_centro(righe)
    righe = [r for r in righe if not (r.giorni and abs(r.x - centro) <= 8)]
    for r in righe:
        r.giorni = ()   # «Ieri» scritto da qualcuno
    linee = _linee(righe, alta)
    if not linee:
        return []
    sin = min(x.sin for x in linee)
    ore = [x.k.x for x in linee if x.k]
    mezzo = max(centro - sin, max(ore, default=0) - centro, (centro - bordo) * 0.8 if bordo > 0 else 0) if centro else max(1, (max(ore, default=LARGO) - sin) / 2)
    if centro:
        sin = min(sin, centro - mezzo)   # solo messaggi miei: quelli degli altri comincerebbero qui
    centro = centro or sin + mezzo
    di_lato = lambda x: (x.k.x > centro + mezzo * 0.78 if x.k else False if x.sin <= sin + 14 else True if x.sin > sin + 40 and max(r.des for r in x.righe) > centro else None)  # noqa: E731
    # In una finestra stretta anche un messaggio lungo sta nel mezzo: ma le sue righe cominciano tutte nello stesso punto, quelle di un avviso no.
    in_colonna = {id(x) for a, b in zip(linee, linee[1:]) if a.righe and b.righe and b.y - a.y < alta * 1.35 and abs(a.sin - b.sin) < abs(a.righe[-1].des - b.righe[-1].des) * 0.4 for x in (a, b)}
    al_centro = lambda x: not x.k and len(x.righe) == 1 and abs(x.righe[0].x - centro) <= 7 and x.sin > sin + 20 and id(x) not in in_colonna  # noqa: E731

    blocchi: list[list[Linea]] = []
    for i, x in enumerate(linee):
        prima = linee[i - 1] if i else None
        stacco = x.y - prima.y if prima else 0
        if not prima or stacco >= alta * (1.35 if prima.ora or prima.righe and _ora_attaccata(prima.righe[-1].testo) else 1.6) or stacco >= alta * 1.35 and al_centro(x) != all(map(al_centro, blocchi[-1])):
            blocchi.append([])   # fra un messaggio e l'altro c'e' quasi il doppio dello spazio che c'e' fra due righe
        blocchi[-1].append(x)
    fuori: list[Messaggio] = []
    sospeso: list[Linea] = []   # la citazione, o il nome sopra una foto: sta staccata dal messaggio di cui fa parte
    chi, fine = "", None
    solo_nome: Linea | None = None   # il nome sopra una foto o un vocale, che ha sotto tanto spazio

    def una_foto() -> None:
        """Di quella foto non si e' letta nemmeno l'ora: si sa solo chi l'ha mandata."""
        if solo_nome:
            fuori.append(Messaggio(_FOTO, solo_nome.y, mio=False, chi=chi))
    for b in blocchi:
        if all(al_centro(x) for x in b):
            una_foto()
            fuori.append(Messaggio(" ".join(x.testo() for x in b), b[-1].y, avviso=True))
            chi, sospeso, fine, solo_nome = "", [], b[-1].y, None
            continue
        while len(b) > 1 and not b[-1].k and b[-2].k and len(liscio(b[-1].testo())) < 3:   # la reazione attaccata sotto al messaggio
            b.pop()
        b, sospeso = sospeso + b, []
        vuoto = b[0].y - (solo_nome.y if solo_nome else b[0].y if fine is None else fine)
        if len(b) == 1 and not b[0].k and (_MEZZA_ORA.fullmatch(b[0].testo()) or vuoto > alta * 6 and re.fullmatch(r"\W{0,2}\d\W?\d[\W\d]{0,4}", b[0].testo())):   # l'ora sopra una foto, letta a meta'
            b = [Linea(b[0].y, [], "", b[0].righe[0])]
        mio = next((v for x in reversed(b) if (v := di_lato(x)) is not None), None)
        m = Messaggio("", (b[-1].k or b[-1]).y, b[-1].ora, mio)
        if not m.ora and b[-1].righe and (attaccata := _ora_attaccata(b[-1].righe[-1].testo)):
            r = b[-1].righe[-1]
            b[-1].righe[-1], m.ora, m.forse = Riga(attaccata[0], r.x, r.y, r.largo), attaccata[1], r.testo
        corpo = [x for x in b if x.righe]
        if not mio and gruppo and corpo:
            nome_qui = _chi_scrive(corpo, membri, fuori[-1] if fuori else None, bool(chi), b[-1]) if not _citate(corpo, alta, (nome, *membri)) or _citate(corpo[1:], alta, (nome, *membri)) else ""
            if nome_qui and vuoto > alta * 6:
                una_foto()
            chi = nome_qui or chi
            corpo = corpo[1:] if nome_qui else corpo
            if nome_qui and not corpo and not m.ora:
                solo_nome = b[0]
                continue
        elif mio and vuoto > alta * 6:
            una_foto()
        if solo_nome and not mio:
            mio = m.mio = False
        m.chi = chi = chi if mio is False else ""
        cita = _citate(corpo, alta, (nome, *membri))
        if cita == len(corpo) and corpo and not m.ora:
            sospeso = b
            continue
        m.cita = " ".join(x.testo() for x in corpo[1:cita])[:160] and corpo[0].testo() + ": " + " ".join(x.testo() for x in corpo[1:cita])[:160]
        m.testo = " ".join(t.strip() for x in corpo[cita:] if (t := x.testo(con_l_ora=x is not b[-1])))
        fine, gia = (b[-1].k or b[-1]).y, solo_nome and fuori and fuori[-1].y == solo_nome.y
        solo_nome = None
        if not m.testo:
            m.testo = _FOTO if vuoto > alta * 6 else "[non si legge: un'emoji, un vocale o una parola]"
        elif vuoto > alta * 6 and not gia:   # fra un messaggio e l'altro non c'e' mai tanto spazio
            fuori.append(Messaggio("[qui c'e' una foto o altro che non si legge]", b[0].y - alta, avviso=True))
        fuori.append(m)
    una_foto()
    nomi = Counter(m.chi for m in fuori if m.chi)
    for m in fuori:   # «Pier0», una volta su dieci: vale come lo si e' letto piu' spesso, o com'e' nell'elenco di chi c'e'
        if m.chi:
            m.chi = next((x for x in membri if _stesso_nome(liscio(x), liscio(m.chi))), max((x for x in nomi if _stesso_nome(liscio(x), liscio(m.chi))), key=nomi.get, default=m.chi))
    return fuori


def _chi_scrive(corpo: list[Linea], membri: tuple, prima: Messaggio | None, si_sa: bool, ultima: Linea) -> str:
    """Nei gruppi il nome sta sopra il primo messaggio di fila di ognuno, a volte col numero accanto."""
    r = corpo[0].righe[0]
    if corpo[0].k:   # con l'ora accanto e' un messaggio: «Marta», e basta
        return ""
    noto = r.l not in _TU and any(r.l and (_stesso_nome(r.l, liscio(m)) or len(r.l) > 3 and liscio(m).startswith(r.l)) for m in membri)
    accanto = len(corpo[0].righe) > 1 and re.match(r"[~+]", corpo[0].righe[1].testo)
    cambia = not si_sa or prima is None or prima.mio or prima.avviso
    return r.testo.lstrip("~ ") if noto or accanto or cambia and (len(corpo) > 1 or corpo[0] is not ultima) and len(r.testo) <= 30 else ""


def _citate(corpo: list[Linea], alta: float, nomi: tuple) -> int:
    """Quante righe in cima sono il messaggio a cui si risponde: rientrano un poco, o le stacca dalla risposta mezza riga di spazio; la prima e' il nome di chi l'aveva scritto."""
    if len(corpo) < 2:
        return 0
    margine = corpo[-1].sin
    n = next((i for i, x in enumerate(corpo) if x.sin < margine + 3.5), 0)
    if 1 < n <= 5 and len(corpo[0].testo()) <= 32 and all(x.sin <= margine + 20 for x in corpo[:n]):
        return n
    primo = liscio(corpo[0].testo())
    if primo not in _TU and not any(primo and (_stesso_nome(primo, liscio(x)) or len(primo) > 3 and liscio(x).startswith(primo)) for x in nomi):
        return 0
    return next((i for i in range(2, min(6, len(corpo))) if alta * 1.25 < corpo[i].y - corpo[i - 1].y < alta * 1.65), 0)


def coi_giorni(tutti: list[Messaggio], segni: list[tuple[float, tuple, bool]], oggi: date, mese_prima: bool = False) -> None:
    """Mette a ogni messaggio il suo giorno. «segni»: i giorni letti nella chat, (y, quali puo' essere, se stava in cima al riquadro). Quello in cima vale per i messaggi che ha sotto, ma puo'
    essere rimasto indietro di un giorno: se piu' in basso c'e' il suo posto vero, conta quello."""
    def scelti(quale: int) -> list[tuple[float, date, bool]]:
        return [(y, g[min(quale, len(g) - 1)], cima) for y, g, cima in sorted(segni, key=lambda s: s[0])]

    def storti(v) -> int:   # «12/10/2026» e' ottobre o dicembre? Quello con cui i giorni vanno in fila; e gli ultimi sei giorni WhatsApp li scrive col nome
        return sum(a[1] > b[1] for a, b in zip(v, v[1:])) + sum(len(s[1]) > 1 and g > oggi - timedelta(6) for s, (_y, g, _c) in zip(sorted(segni, key=lambda s: s[0]), v))

    v = min((scelti(1), scelti(0)) if mese_prima else (scelti(0), scelti(1)), key=storti)
    veri = {g: y for y, g, cima in v if not cima}
    v = [s for s in v if not (s[2] and s[1] in veri and s[0] < veri[s[1]] - 5)]
    lunga: list[list] = []   # un giorno letto male non deve trascinare gli altri: vale la fila piu' lunga che non torna mai indietro
    for i, s in enumerate(v):
        prima = max((lunga[k] for k in range(i) if v[k][1] <= s[1]), key=len, default=[])
        lunga.append([*prima, s])
    fila = max(lunga, key=len, default=[])
    for m in tutti:
        m.giorno = next((g for y, g, _ in reversed(fila) if y <= m.y), None)


def in_fila(tutti: list[Messaggio]) -> None:
    """In un giorno le ore vanno solo avanti: una che non ci sta e' stata letta male («02:50» per «12:50»), o era una parola del messaggio («ci vediamo 21:30»). Meglio dire che non si e' letta."""
    da_vedere = [m for m in tutti if m.ora]
    for giorno in dict.fromkeys(m.giorno for m in da_vedere):
        suoi = [m for m in da_vedere if m.giorno == giorno]
        lunghe: list[tuple[float, int]] = []   # la fila piu' lunga che non torna indietro; un'ora staccata dal testo vale di piu' di una attaccata
        for i, m in enumerate(suoi):
            prima = max(((lunghe[k][0], k) for k in range(i) if suoi[k].ora <= m.ora), default=(0, -1))
            lunghe.append((prima[0] + (0.9 if m.forse else 1), prima[1]))
        i, buone = max(range(len(suoi)), key=lambda i: lunghe[i][0]), set()
        while i >= 0:
            buone.add(id(suoi[i]))
            i = lunghe[i][1]
        for m in suoi:
            if id(m) not in buone:
                m.testo = f"{m.testo} {m.forse.split()[-1]}" if m.forse else m.testo
                m.ora = m.forse = ""


# ------------------------------------------------------------------ la lettura

_DA_DESTRA = re.compile(r"[\u0590-\u08ff]")   # l'arabo, l'ebraico, il persiano: si scrivono da destra


class Lettura:
    """La chat aperta, letta una pagina alla volta. «chiedi(azione, dati)» parla col programma sul PC e ritorna il suo esito."""

    def __init__(self, chiedi, oggi: date, nome: str = ""):
        self.chiedi, self.oggi, self.nome = chiedi, oggi, nome
        self.righe: list[Riga] = []      # le scritte dei messaggi; la y conta da dove si e' cominciato
        self.segni: list[tuple[float, tuple, bool]] = []
        self.buchi: list[float] = []     # dove puo' mancare qualcosa
        self.finestra = self.titolo = self.errore = self.sotto = self.mossa = ""
        self.gruppo = self.fermato = self.via = self.cima = self.in_fondo = self.larghe = self.specchio = self.altro = False
        self.lingue: frozenset = frozenset()
        self.lettera = self.per_tacca = self.scarto = 0.0
        self.sinistra: float | None = None
        self.destra = 9999.0
        self.alto, self.basso, self.su, self.pagine, self.ore = 0.0, 9999.0, 0, 0, 0
        self.casella: Riga | None = None
        self.punto = (0, 0)
        self.fondo: list[Riga] = []
        self.durata = 0.0

    def _niente(self, esito: dict) -> None:
        """Il PC non ha fatto il gesto: l'ha fermato l'utente, sta usando lui il mouse, davanti c'e' un'altra finestra. Da qui in poi non si tocca piu' niente."""
        self.via, self.fermato = True, bool(esito.get("fermato"))
        self.errore = " ".join(str(esito.get("errore") or esito.get("testo") or "il PC non ha risposto").split())[:300]

    async def guarda(self) -> list[Riga] | None:
        esito = await self.chiedi("schermo_testo", {"larghezze": True})
        if not esito.get("ok"):
            return self._niente(esito)
        testo = str(esito.get("testo") or "")
        m = _FINESTRA.search(testo)
        finestra = " ".join(re.sub(r"[\d()]", "", m[1]).split()) if m else self.finestra   # «(3) WhatsApp»: i non letti cambiano
        if self.pagine and finestra != self.finestra:
            return self._niente({"errore": f"davanti adesso c'e' un'altra finestra («{m[1][:60]}»)"})
        righe = pagina(testo, self.oggi, self.lingue)
        if not self.pagine:   # in arabo e in ebraico la finestra e' allo specchio: l'elenco a destra, i messaggi dell'utente a sinistra
            self.specchio = any(_DA_DESTRA.search(r.testo) for r in righe if parole_pc.a_chi_scrive(r.testo) is not None or parole_pc.cerca_una_chat(r.testo))
        for r in righe if self.specchio else ():
            r.x = LARGO - r.x
        self.finestra, self.titolo, self.pagine = finestra, m[1] if m else "", self.pagine + 1
        self.larghe = self.larghe or any(r.largo for r in righe)
        self._misura(righe)
        return righe

    def _misura(self, righe: list[Riga]) -> None:
        """Quanto e' grande una lettera, e quanto e' larga ogni scritta se il programma non lo dice."""
        da = min(LARGO * 0.35, self.casella.sin) if self.casella else LARGO * 0.35
        if self.larghe:
            lunghe = [r.largo / _in_lettere(r.testo) for r in righe if len(r.testo) >= 10 and r.x > da]
            self.lettera = self.lettera or (median(lunghe) if len(lunghe) > 2 else 0)
            return
        attesa = 0.142 * self.per_tacca   # una tacca della rotella di solito sono 100 punti, una lettera 14,2
        self.lettera = _quanto_e_grande([r for r in righe if r.x > da], attesa if 6.5 < attesa < 15.5 else 11.5)
        for r in righe:
            r.largo = self.lettera * _in_lettere(r.testo)

    async def rotella(self, verso: str, quante: int) -> bool:
        esito = await self.chiedi("schermo_scorri", {"direzione": verso, "quantita": quante, "x": LARGO - self.punto[0] if self.specchio else self.punto[0], "y": self.punto[1], "senza_elenco": True})
        if not esito.get("ok") or str(esito.get("testo") or "").startswith("PAUSA"):
            self._niente(esito)
            return False
        self.su += quante if verso == "su" else -quante
        self.mossa = str((esito.get("riscontro") or {}).get("effetto") or "")
        return True

    def _dove_scorrere(self, righe: list[Riga]) -> None:
        """Il mouse va sopra i messaggi: dove comincia la casella in cui si scrive, a meta' altezza."""
        self.lingue = _lingue_di(righe)
        self.casella = max((r for r in righe if parole_pc.a_chi_scrive(r.testo) is not None), key=lambda r: (r.x > LARGO * 0.2, r.y), default=None)   # a sinistra, solo se la finestra e' stretta
        x0, x1, y0, y1 = min(r.sin for r in righe), max(r.des for r in righe), min(r.y for r in righe), max(r.y for r in righe)
        self.punto = (round(self.casella.x), round((y0 + self.casella.y) / 2)) if self.casella else (round(x0 + (x1 - x0) * 0.62), round((y0 + y1) / 2))

    def _dentro(self, r: Riga, bordo: float | None = None) -> bool:
        """E' nel riquadro dei messaggi? Finche' non si sa dov'e', la parte che ci sta di sicuro."""
        if self.sinistra is not None:
            circa = 2 if self.larghe else 4 + r.largo * 0.05
            return self.sinistra - circa <= r.sin and r.des <= self.destra + circa and self.alto < r.y < self.basso
        bordo = (self.casella.sin if self.casella else self.punto[0]) - 5 * (self.lettera or 12) if bordo is None else bordo
        return r.sin >= bordo - 2 and self.punto[1] * 0.3 < r.y < (self.casella.y - 12 if self.casella else 9999)

    def _ferma(self, a: list[Riga], b: list[Riga]) -> bool:
        """Fra le due letture la chat non si e' mossa."""
        qui = [r for r in a if self._dentro(r) and not r.giorni] or [r for r in b if self._dentro(r) and not r.giorni]
        if not qui:   # solo foto, senza una scritta: se qualcosa si e' mosso lo dice il PC
            return self.mossa != "cambiato"
        altre = b if any(qui[0] is r for r in a) else a
        return sum(any(abs(r.x - k.x) <= 4 and abs(r.y - k.y) <= 2 and _uguali(r.l, k.l) for k in altre) for r in qui) >= 0.7 * len(qui)

    def _quanto(self, prima: list[Riga], ora: list[Riga], tacche: int) -> float:
        ferme = _ferme(prima, ora)
        qui = [r for r in prima if self._dentro(r, 0 if self.sinistra is None else None) and not any(r is k for k in ferme)]
        basso = self.basso if self.sinistra is not None else self.casella.y - 12 if self.casella else max(r.y for r in ora)
        return _discesa(qui, ora, self.alto + 3.5 * (self.lettera or 12), basso, self.per_tacca * tacche)

    def _riquadro(self, righe: list[Riga], mosse: list[Riga], ferme: list[Riga], discesa: float = 0, in_fondo: list[Riga] = ()) -> None:
        """Dove stanno i messaggi: le righe che si sono mosse insieme. Quello che e' rimasto fermo a sinistra e' l'elenco delle chat, sopra c'e' il nome, sotto la casella."""
        lettera = self.lettera or 12
        if mosse:
            y0, y1 = min(r.y for r in mosse) - discesa, max(r.y for r in mosse)
            in_fila_a_destra = lambda r: sum(abs(k.des - r.des) <= 8 for k in ferme) > 1  # noqa: E731 - «Ieri» accanto a una chat dell'elenco, e non quello che resta in cima ai messaggi
            lato = max((r.des for r in ferme if y0 - 5 <= r.y <= y1 + 5 and r.des < self.punto[0] and (self.casella or not r.giorni or in_fila_a_destra(r))), default=-3) + 3
            inizi = sorted(r.sin for r in mosse)
            self.sinistra = lato if inizi[len(inizi) // 5] >= lato else max(0, inizi[0] - 3)
            lato = [r.sin for r in ferme if y0 - 5 <= r.y <= y1 + 5 and r.sin > self.punto[0] and not r.giorni]   # le informazioni sul contatto, aperte a destra
            self.destra = max(max(r.des for r in mosse) + 3, min(lato, default=9999) - 3)
            sotto = [r.y - lettera * 0.6 for r in ferme if r.y > y1 + 4 and self.sinistra < r.sin < self.destra]
        else:   # una chat corta, che si vede tutta: sopra il suo primo giorno c'e' solo il nome
            self.sinistra = self.casella.sin - 5.5 * lettera if self.casella else self._fine_elenco(ferme)
            y0, sotto = min((r.y for r in ferme if r.giorni and r.sin > self.sinistra), default=9999), []
        if self.casella:
            sotto.append(self.casella.y - lettera)
        if not sotto:   # della casella non si vede niente: i messaggi arrivano dove stava l'ultimo quando la chat era in fondo
            sotto = [max((r.y for r in in_fondo if self.sinistra <= r.sin < self.destra and not any(abs(r.x - k.x) <= 4 and abs(r.y - k.y) <= 2 for k in ferme)), default=9999) + lettera * 1.3]
        self.basso = min(sotto)
        sopra = sorted((r for r in ferme if self.sinistra < r.sin < self.destra and r.y < min(y0, self.punto[1]) and not r.giorni), key=lambda r: r.y)
        atteso = liscio(self.nome)
        testa = next((r for r in sopra if atteso and (r.l == atteso or len(r.l) > 5 and atteso.startswith(r.l))), None)
        if not testa:   # il nome e sotto, alla stessa altezza a sinistra, «online» o i nomi del gruppo
            testa = next((r for r in reversed(sopra) if any(self._sotto(r, k) for k in ferme)), sopra[-1] if sopra and y0 < 9999 else None)
            self.nome = self.nome or (testa.testo if testa else "")
        if testa:
            self.alto = max(testa.y + 2.4 * lettera, max((r.y + 0.8 * lettera for r in sopra if r.y > testa.y + 2.4 * lettera and mosse), default=0))
            self.sotto = next((k.testo for k in righe if self._sotto(testa, k)), "")
        elif sopra:
            self.alto = sopra[-1].y + lettera

    def _fine_elenco(self, righe: list[Riga]) -> float:
        """Dove finisce l'elenco delle chat: le sue ore stanno in colonna, appoggiate a destra e tutte alla stessa distanza (tre «Ok» di fila no)."""
        ore = [r for r in righe if (r.giorni or ora_di(r.testo)) and r.des < self.punto[0]]
        for r in sorted(ore, key=lambda r: r.des):
            y = sorted(k.y for k in ore if abs(k.des - r.des) <= 8)
            if any(abs(c - 2 * b + a) <= 3 and b - a > 3.3 * (self.lettera or 12) for a, b, c in zip(y, y[1:], y[2:])):
                return r.des + 10
        return 0

    def _sotto(self, a: Riga, b: Riga) -> bool:
        """«b» e' la riga sotto «a», e comincia nello stesso punto."""
        lettera = self.lettera or 12
        return abs(a.sin - b.sin) <= (8 if self.larghe else 8 + max(a.largo, b.largo) * 0.1) and lettera * 0.9 < b.y - a.y < lettera * 2

    def _prendi(self, righe: list[Riga], fino: float | None = None) -> None:
        """Aggiunge le righe nuove, quelle sopra «fino» (nella pagina). Al loro posto se ne vanno quelle gia' lette li': la pagina nuova le vede intere, prima erano in cima al riquadro, tagliate o
        coperte dal giorno."""
        dentro = [Riga(r.testo, r.x, r.y + self.scarto, r.largo, r.l, r.giorni) for r in righe if self._dentro(r)]
        in_cima = self.alto + self.scarto + 3.5 * (self.lettera or 12)
        for r in dentro:   # da solo, senza un'ora o altre parole accanto: se no e' «Ieri» scritto da qualcuno
            if r.giorni and not any(k is not r and abs(k.y - r.y) <= 6 and max(k.sin - r.des, r.sin - k.des) < 3 * (self.lettera or 12) for k in dentro):
                self.segni.append((r.y, r.giorni, r.y < in_cima))
        self.ore += sum(1 for r in dentro if (fino is None or r.y < fino + self.scarto) and ora_di(r.testo) or _ora_attaccata(r.testo))
        if fino is None:
            self.righe = dentro
            return
        taglio = fino + self.scarto
        vecchie = [r for r in self.righe if r.y >= taglio]
        bordo = [r for r in vecchie if r.y < taglio + 7]
        self.righe = [r for r in dentro if r.y < taglio + 5 and not any(abs(r.y - k.y) <= 6 and abs(r.x - k.x) <= 8 for k in bordo)] + vecchie

    def _unisci(self, prima: list[Riga], ora: list[Riga], discesa: float, tacche: int) -> None:
        """Mette le righe nuove sopra a quelle gia' lette."""
        if not discesa:   # una foto grande, che non ha scritte: vale lo scorrimento di sempre. Se pero' le righe di prima dovevano vedersi ancora, si e' perso il filo
            discesa = self.per_tacca * tacche
            if sum(self._dentro(r) and r.y > self.alto + 40 and r.y + discesa < self.basso - 10 for r in prima) > 1:
                self.buchi.append(self.scarto + self.alto)
                discesa = max(discesa, min(self.basso, 760) - self.alto)
        self.scarto -= discesa
        self._prendi(ora, self.alto + 3.5 * (self.lettera or 12) + discesa)

    async def in_su(self, basta, secondi: float = SECONDI) -> None:
        """Legge da in fondo alla chat verso l'alto, finche' «basta()» non dice di si', la chat non comincia o non finisce il tempo."""
        inizio = time.monotonic()
        prima = await self.guarda()
        if not prima:
            return
        self._dove_scorrere(prima)
        if not self.casella and sum(bool(r.giorni or ora_di(r.testo)) and r.x > self.punto[0] - LARGO * 0.2 for r in prima) < 2:
            self.errore = "non vedo una chat aperta"
            return
        for _ in range(5):   # puo' essere rimasta piu' su, o essersi aperta sui messaggi non letti
            if not await self.rotella("giu", 30) or not (ora := await self.guarda()):
                return
            ferma, prima = self._ferma(prima, ora), ora
            if ferma:
                break
        self.fondo, self.su, tacche, fermi, prime = prima, 0, 1, 0, []
        while time.monotonic() - inizio < secondi and self.pagine < PAGINE and not (self.righe and await asyncio.to_thread(basta)):
            if not await self.rotella("su", tacche) or not (ora := await self.guarda()):
                break
            ferma = self._ferma(prima, ora)
            d = 0 if ferma else self._quanto(prima, ora, tacche)
            if ferma:
                fermi += 1
                if fermi > 2:
                    self.cima = True
                    break
                await asyncio.sleep(PAUSA)
                continue
            fermi = 0
            if not d and tacche > 1:   # si e' saltato troppo, e non c'e' niente in comune: si torna giu' di meta'
                if not await self.rotella("giu", max(1, tacche // 2)) or not (ora := await self.guarda()):
                    break
                tacche -= max(1, tacche // 2)
                d = self._quanto(prima, ora, tacche)
            if d:
                self.per_tacca = max(self.per_tacca, d / tacche)
            if self.sinistra is not None:
                self._unisci(prima, ora, d, tacche)
            else:
                prime.append((prima, ora, tacche))
                if not d and len(prime) > 3:   # non si sa nemmeno dove sono i messaggi
                    self.errore = "la chat scorre in un modo che non riesco a seguire"
                    break
                if not d:   # una foto grande, e fra le due pagine quasi niente in comune: di quanto scorre una tacca lo dice la prossima
                    prima = ora
                    continue
                for righe in (prime[0][0], *(o for _p, o, _n in prime)):
                    self._misura(righe)
                ferme = _ferme(ora, prima)
                self._riquadro(ora, [r for r in ora if not any(r is k for k in ferme) and any(abs(r.y - d - k.y) <= 2 and _stessa(r, k) for k in prima)], ferme, d, prime[0][0])
                self._prendi(prime[0][0])
                for p, o, n in prime:
                    self._unisci(p, o, self._quanto(p, o, n), n)
            alta = min(self.basso, 760) - self.alto
            tacche = max(1, min(30, tacche * 3, int(alta * 0.62 / self.per_tacca)))
            prima, self.durata = ora, time.monotonic() - inizio
        if self.sinistra is None and self.cima:   # si vede tutta senza scorrere
            self._riquadro(prima, [], [r for r in prima if any(r.l == k.l and abs(r.y - k.y) <= 2 and abs(r.x - k.x) <= 4 for k in self.fondo)])
            self._prendi(prima)

    async def in_giu(self) -> None:
        """Rimette la chat in fondo, com'era."""
        while self.su > 0 and not self.via:
            if not await self.rotella("giu", min(30, self.su + 3)):
                return
        prima = self.fondo
        for _ in range(5 if prima and not self.via else 0):
            if not (ora := await self.guarda()):
                return
            if self._ferma(prima, ora):
                self.in_fondo, self.altro = True, not self._ferma(self.fondo, ora)
                return
            prima = ora
            if not await self.rotella("giu", 30):
                return

    def messaggi(self) -> list[Messaggio]:
        if not self.righe:
            return []
        if self.larghe:   # le righe intere, senza un'ora piu' piccola in fondo
            intere = [r.largo / _in_lettere(r.testo) for r in self.righe if len(r.testo) >= 10 and not _ora_attaccata(r.testo) and not r.giorni]
            self.lettera = median(intere) if len(intere) > 2 else self.lettera or 12
        else:
            attesa = 0.142 * self.per_tacca
            self.lettera = _quanto_e_grande(self.righe, attesa if 6.5 < attesa < 15.5 else self.lettera or 11.5)
            for r in self.righe:
                r.largo = self.lettera * _in_lettere(r.testo)
        alta = 1.34 * self.lettera   # quanto dista una riga dall'altra, in WhatsApp e in quasi tutte le chat
        membri = tuple(x.strip() for x in re.split(r"[,،、]", self.sotto) if x.strip()) if self.sotto and not ora_di(self.sotto) else ()
        self.gruppo = len(membri) > 1
        tutti = messaggi([Riga(r.testo, r.x, r.y, r.largo, r.l, r.giorni) for r in self.righe], alta, self.nome, membri, self.gruppo, self.sinistra or 0)
        if tutti and not self.casella and self.basso > LARGO and not tutti[-1].ora and not tutti[-1].avviso:   # ogni messaggio ha la sua ora
            tutti[-1] = Messaggio(f"[in fondo, senza ora: forse e' nella casella e l'utente non l'ha ancora mandato] «{tutti[-1].testo[:300]}»", tutti[-1].y, avviso=True)
        for y in self.buchi:
            tutti.insert(next((i for i, m in enumerate(tutti) if m.y > y), len(tutti)), Messaggio("[qui puo' mancare qualche messaggio]", y, avviso=True))
        coi_giorni(tutti, self.segni, self.oggi, "en" in self.lingue and any(re.search(r"(?i)\d\s?[ap]\.?m", r.testo) for r in self.righe if ora_di(r.testo)))
        in_fila(tutti)
        return tutti if self.cima else tutti[1:]   # il primo in alto puo' essere tagliato


# ------------------------------------------------------------------ quello che arriva all'AI

def _basta(l: Lettura, f: Fin) -> bool:
    """E' gia' abbastanza in su?"""
    if not (f.dal and any(min(g) < f.dal for _y, g, _c in l.segni) or f.quanti and l.ore >= f.quanti * 0.7 or f.parole and any(_forse(f.parole, r.l) for r in l.righe)):
        return False   # si vede gia' dalle righe: ricomporre i messaggi a ogni pagina costa, e il server serve anche gli altri
    tutti = l.messaggi()
    if f.dal:
        return any(m.giorno and m.giorno < f.dal for m in tutti)
    if f.quanti:   # e di che giorno e' il primo: di solito lo dice la scritta in cima
        veri = [m for m in tutti if not m.avviso]
        return len(veri) >= f.quanti and (bool(veri[-f.quanti].giorno) or len(veri) > f.quanti + 15)
    return any(_c_e(f.parole, m.testo) for m in tutti[CONTORNO:] if not m.avviso)


def _bel_giorno(g: date | None, oggi: date) -> str:
    return "giorno non letto" if not g else f"{GIORNI[g.weekday()]} {date_campo.scritta(g)}" + {0: " (oggi)", 1: " (ieri)"}.get((oggi - g).days, "")


def _riga(m: Messaggio, nome: str) -> str:
    """«nome»: di chi e' la chat, "" in un gruppo."""
    if m.avviso:
        return m.testo if m.testo.startswith("[") else f"({m.testo[:120]})"
    chi = "L'utente" if m.mio else m.chi or nome or "?" if m.mio is False else "?"
    return f"{m.ora or '--:--'} {chi}{f' (risponde a «{m.cita}»)' if m.cita else ''}: {m.testo[:900]}{'…' if len(m.testo) > 900 else ''}"


def _quelli_che_ci_stanno(scelti: list[Messaggio], quali: list[int], nome: str, oggi: date, spazio: int, dai_vecchi: bool) -> tuple[list[str], list[int]]:
    """Le righe per l'AI, coi giorni sopra. Se sono troppe restano le prime, quando l'utente vuole un periodo, o le ultime."""
    tenuti, costo = [], 0
    for i in quali if dai_vecchi else reversed(quali):
        costo += len(_riga(scelti[i], nome)) + 1 + (30 if not tenuti or scelti[tenuti[-1]].giorno != scelti[i].giorno else 0)
        if costo > spazio:
            break
        tenuti.append(i)
    tenuti.sort()
    righe, giorno, prima = [], object(), None
    for i in tenuti:
        if prima is not None and i > prima + 1:
            righe.append("…")
        if scelti[i].giorno != giorno:
            giorno = scelti[i].giorno
            righe.append(f"\n{_bel_giorno(giorno, oggi)}")
        righe.append(_riga(scelti[i], nome))
        prima = i
    return righe, tenuti


def racconta(l: Lettura, f: Fin, spazio: int = SPAZIO) -> str:
    """Quello che si e' letto, per l'AI: di chi e' la chat, i messaggi che servono coi loro giorni, e fin dove si e' guardato davvero."""
    tutti, oggi = l.messaggi(), l.oggi
    veri = [m for m in tutti if not m.avviso]
    if not veri:
        perche = l.errore if l.errore != "non vedo una chat aperta" else ""
        if perche:
            return ("" if perche.startswith("FERMATO") else "Errore: ") + perche
        return (f"NON FATTO: nella finestra davanti{f' («{l.titolo[:60]}»)' if l.titolo else ''} non vedo i messaggi di una chat. Apri prima la chat giusta (clicca la sua riga nell'elenco), poi rifai questa stessa chiamata.")
    piu_vecchio = next((m.giorno for m in tutti if m.giorno), None)
    nome = l.nome.strip() or "l'altra persona"
    corto = "" if l.gruppo else nome.split()[0] if len(nome.split()[0]) > 2 and nome.split()[0].isalpha() else nome[:24]
    scelti, manca = tutti, ""
    if f.quanti and not f.dal:
        primo = [i for i, m in enumerate(tutti) if not m.avviso][-f.quanti:][0]
        scelti = tutti[primo:]
        manca = "" if len(veri) >= f.quanti else "gli altri"
    elif f.dal:
        fine = f.al or oggi
        noto = next((i for i, m in enumerate(tutti) if m.giorno), len(tutti))   # prima del primo giorno letto non si sa: se quel giorno e' dopo l'inizio del periodo, possono essere suoi
        scelti = [m for i, m in enumerate(tutti) if (f.dal <= m.giorno <= fine if m.giorno else i < noto and bool(piu_vecchio and piu_vecchio > f.dal))]
        manca = "" if l.cima or piu_vecchio and piu_vecchio < f.dal else "quelli prima"
    quali = list(range(len(scelti)))
    periodo = "" if not f.dal else f"di {_bel_giorno(f.dal, oggi)}" if f.dal == (f.al or oggi) else f"da {_bel_giorno(f.dal, oggi)} a {_bel_giorno(f.al or oggi, oggi)}"
    letti = f"{len(veri)} messaggi letti, fino a {_bel_giorno(piu_vecchio, oggi)}" if piu_vecchio else f"{len(veri)} messaggi letti"
    testa = f"CHAT «{nome}»{' (gruppo)' if l.gruppo else ''}, letta scorrendo indietro. E' letta dall'immagine: qualche lettera puo' essere sbagliata, emoji e foto non si leggono" \
            + (", «--:--» = l'ora non si legge" if any(not m.ora for m in veri) else "") + ". "
    if l.fermato:   # davanti a tutto: chi legge deve sapere prima di ogni altra cosa che non si tocca piu' niente
        testa = f"{l.errore} Prima di fermarti avevi letto questo.\n{testa}"
    if f.parole:
        cercate = " o ".join(f"«{' '.join(p)}»" for p in f.dette)
        trovati = [i for i, m in enumerate(scelti) if not m.avviso and _c_e(f.parole, m.testo)][-12:]
        if not trovati and (trovati := [i for i, m in enumerate(scelti) if not m.avviso and _c_e(f.parole, m.testo, True)][-6:]):
            testa += "Nessun messaggio ha tutte le parole cercate, questi ne hanno una. "
        quali = sorted({k for i in trovati for k in range(max(0, i - CONTORNO), min(len(scelti), i + CONTORNO + 2))})
        if not trovati:
            testa += (f"NON TROVATO: {cercate} non c'e' {'nei messaggi ' + periodo if periodo else 'in quello che ho letto'} ({letti}). Prova con altre parole che direbbe chi scrive, o piu' indietro; in tutta "
                      "la storia cerca la casella di ricerca dentro la chat (la lente in alto).")
        else:
            testa += f"TROVATO {cercate} in {len(trovati)} messaggi{' ' + periodo if periodo else ''}, con quelli attorno ({letti}):"
    elif f.dal and not any(not m.avviso for m in scelti):
        prima = next((m for m in reversed(veri) if m.giorno and m.giorno < f.dal), None)
        dopo = next((m for m in veri if m.giorno and f.al and m.giorno > f.al), None)
        testa += f"NESSUN MESSAGGIO {periodo}" + (f". L'ultimo prima: {_bel_giorno(prima.giorno, oggi)}, {_riga(prima, corto)[:300]}" if prima else "") \
                 + (f". Il primo dopo: {_bel_giorno(dopo.giorno, oggi)}, {_riga(dopo, corto)[:300]}" if dopo else "") + "."
        quali = []
    else:
        testa += (f"I messaggi {periodo}:" if periodo else f"Gli ultimi {sum(not m.avviso for m in scelti)} messaggi:")
    righe, tenuti = _quelli_che_ci_stanno(scelti, quali, corto, oggi, spazio - len(testa) - 900, bool(f.dal) and not f.parole)
    note = []
    if len(tenuti) < len(quali) and tenuti:
        if f.dal and not f.parole:
            qui = scelti[tenuti[-1]].giorno or f.dal
            note.append(f"NON CI STANNO TUTTI: qui sono {len(tenuti)} su {len(quali)}. Per gli altri rifai la chiamata con indietro = «{qui}/{f.al or oggi}»")
        else:
            qui = scelti[tenuti[0]].giorno
            note.append(f"NON CI STANNO TUTTI: qui sono gli ultimi {len(tenuti)} di {len(quali)}" + (f". Per quelli prima rifai la chiamata con indietro = «{piu_vecchio or qui}/{qui}»" if qui else ""))
    if l.cima:
        note.append("Piu' su di cosi' la chat non va: comincia qui, o il resto e' solo sul telefono" if not (f.quanti and not manca) else "")
    elif l.via or l.errore:
        note.append(f"Mi sono dovuto fermare prima{'' if l.fermato else ': ' + l.errore.rstrip('.')}. Di quello che c'e' piu' indietro non so niente")
    elif manca or not (f.dal or f.quanti or f.parole and quali):
        note.append(f"Dopo {round(l.durata)} secondi mi sono fermato: ho letto fino a {_bel_giorno(piu_vecchio, oggi)}, di quello che c'e' prima non so niente. Per una cosa piu' vecchia c'e' la ricerca dentro la "
                    "chat (la lente in alto), con una parola")
    if l.altro:
        note.append("Mentre leggevo in fondo e' cambiato qualcosa: puo' essere arrivato un messaggio, che qui sopra non c'e'")
    note.append("La chat e' di nuovo in fondo" if l.in_fondo else "La chat e' rimasta scorsa verso l'alto" if l.su > 0 or l.via else "")
    return testa + "\n".join(["", *righe]) + "\n\n" + ". ".join(n for n in note if n) + "." + estranei.RICORDA


async def leggi(chiedi, indietro, cerca="", oggi: date | None = None, spazio: int = SPAZIO, secondi: float = SECONDI) -> str:
    """La chat aperta sul PC, letta all'indietro fino a dove serve, e poi rimessa in fondo. «chiedi(azione, dati)» parla col programma sul PC."""
    l = Lettura(chiedi, oggi or date.today())
    f = fin_dove(indietro, cerca, l.oggi)

    def basta() -> bool:
        senza_il_nome(f, l.nome)
        return _basta(l, f)
    await l.in_su(basta, secondi)
    await l.in_giu()
    return await asyncio.to_thread(racconta, l, f, spazio)
