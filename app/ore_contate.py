"""«mar 7: dalle 16 alle 19»: le ore segnate a mano le conta il programma, mese per mese, e le confronta con un altro documento (26/12/2026).

Un'AI vera doveva fare un foglio con le ore della ragazza che tiene i bambini: quelle segnate da chi scrive (sei mesi di «dalle 16 alle 18:30») accanto a quelle del conto di lei. Le ha sommate a mente: luglio 27 invece di 12,
agosto 20 invece di 8 e mezza, tutti e sei i mesi sbagliati, e poi «non torna niente». Contava anche il giorno in cui c'era scritto «NON È VENUTA».
- nota():      le ore di un documento appena letto, gruppo per gruppo (i mesi, o i titoletti che ha), e quali righe non sono contate;
- insieme():   due documenti con gli stessi mesi: uno accanto all'altro, quali tornano e quali no, e le righe gia' pronte per un foglio;
- nel_foglio(): sta per scrivere un foglio con altre ore: una volta sola glielo si ridice;
- a_mente(), verita(): lo stesso, quando risponde (fine_lavoro.py).
Un numero sbagliato dato per certo e' peggio di nessun numero: se una riga non si capisce (due persone insieme, una pausa detta male, «dalle 18 alle 8») non si conta niente. Solo regole, in sei lingue. Sta sul server."""
from __future__ import annotations

import re
from collections import Counter

from .quale_riga import liscio

RIGHE, QUANTI = 3000, 6
_MESI = {"it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre", "en": "january february march april may june july august september october november december",
         "de": "januar februar marz april mai juni juli august september oktober november dezember", "fr": "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre",
         "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre", "pt": "janeiro fevereiro marzo abril maio junho julho agosto setembro outubro novembro dezembro"}
_QUALE_MESE: dict[str, int] = {}
for _nomi in _MESI.values():
    for _i, _m in enumerate(_nomi.split(), 1):
        _QUALE_MESE.setdefault(_m, _i)
for _nomi in _MESI.values():
    for _i, _m in enumerate(_nomi.split(), 1):
        if _QUALE_MESE.get(_m[:3], _i) == _i:   # «mar» e' marzo in italiano ed e' anche martedi': si guarda dove sta
            _QUALE_MESE.setdefault(_m[:3], _i)
_IL_MESE = "(?:" + "|".join(sorted(_QUALE_MESE, key=len, reverse=True)) + ")"
_GIORNI = (r"(?:lun\w{0,4}|mar(?:ted\w{1,2})?|mer(?:coled\w{1,2})?|gio(?:ved\w{1,2})?|ven(?:erd\w{1,2})?|sab(?:ato)?|dom(?:enica)?|mon(?:day)?|tue(?:s|sday)?|wed(?:nesday)?|thu(?:rs|rsday)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?|"
           r"montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag|m[oi]|d[io]|fr|sa|so|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|lunes|martes|miercoles|jueves|viernes|domingo|segunda|terca|quarta|quinta|sexta)")

# ---- le ore di una riga (il testo e' gia' senza accenti e minuscolo)
_ORA = r"(?:(?:le |ore |las? |as |h )?(?P<{0}o>[01]?\d|2[0-4])(?:(?:[:.]|h ?)(?P<{0}m>[0-5]\d))?(?: ?h(?![a-z])| ?uhr| ?heures?)?(?: e (?P<{0}q>mezza|mezzo|un quarto|tre quarti)| y (?P<{0}y>media|cuarto))?(?: ?(?P<{0}p>am|pm|a\.m\.|p\.m\.))?|(?P<{0}n>mezzanotte|mezzogiorno|l'una|una|midnight|noon|mitternacht|mittag|minuit|midi|medianoche|mediodia|meia-noite|meio-dia))"
_DA_A = re.compile(r"(?<![\w.,:/])(?:dalle?|dall'|dal|from|von|de|des|das|desde) (?:ore )?" + _ORA.format("a") + r"\s?(?:,? ?(?:fino |circa )?(?:alle?|all'|al|a|to|till?|until|bis|jusqu'a|hasta|ate|as)|-|–) ?(?:ore |zum? )?" + _ORA.format("b") + r"(?![\w:/]|[.,]\d)")
_TRATTO = re.compile(r"(?<![\w.,:/-])(?:h |ore |h\.)?" + _ORA.format("a") + r" ?(?:-|–|—|→|>|/) ?" + _ORA.format("b") + r"(?![\w:/-]|[.,]\d)")
_NUMERO = r"(?P<n>\d{1,3}(?:[.,]\d{1,2})?)"
_QUANTE = re.compile(r"(?<![\w.,:/])(?:" + _NUMERO + r" ?(?:ore|ora|h|hours?|hrs?|std\.?|stunden?|heures?|horas?)(?![a-z])\.?(?: ?(?:e |ed |and |und |et |y )?(?:(?P<m>[0-5]?\d)(?: ?(?:min\w*|m|'))?(?![\d:/]|[.,]\d)|(?P<q>mezz[oa]|a half|half|halb|demie?|media|meia|un quarto|tre quarti)))?"
                     r"|(?P<h>\d{1,3})h(?P<hm>[0-5]\d)|(?P<soli>\d{1,3}) ?(?:min(?:uti|uto|utes?|uten|utos?)?|')(?![a-z])|(?P<una>un'ora|an hour|eine stunde|une heure|una hora|uma hora)(?P<unam> e mezz[oa]| and a half)?|(?P<mez>mezz'ora|mezzora|half an hour|eine halbe stunde|une demi-heure|media hora|meia hora))")
_SOLDI = re.compile(r"(?:€|\beuro?\b|\beur\b|\$|£) ?\d{1,5}(?:[.,]\d{1,2})?|\d{1,5}(?:[.,]\d{1,2})? ?(?:€|euro?\b|eur\b|\$|£)(?: ?(?:/ ?(?:h|ora)|all'ora|l'ora|per hour|an hour)\b)?")
_PAUSA = re.compile(r"\b(?:paus[ae]|pranzo|break|lunch|mittagspause|dejeuner|descanso|almoco|almuerzo|comida)\b")
_NON_FATTO = re.compile(r"\bnon (?:ci |mi )?(?:(?:e'?|ha|ho|c'era|si e'?|sono|siamo|hanno|abbiamo) )?(?:mai )?(?:venut\w|lavorat\w|fatt\w|andat\w|stat\w|potut\w|presentat\w|c'era|fatta)\b|\bassente?\b|\bassenza\b|\bannullat\w\b|\bsaltat\w\b|\bdisdett\w\b|\bnon cont\w+\b|\bda non contare\b|\bbuca\b|"
                        r"\b(?:did not|didn't|didnt) (?:come|work|show|happen)\b|\bno.show\b|\babsent\b|\bcancell?ed\b|\bcalled off\b|\bnicht (?:gekommen|gearbeitet|da|gewesen)\b|\babgesagt\b|\bausgefallen\b|\bgefehlt\b|\b(?:pas|jamais) venue?\b|\bannulee?\b|\babsente?\b|\bpas travaille\b|"
                        r"\bno (?:vino|trabajo|ha venido|estuvo)\b|\bcancelad\w\b|\banulad\w\b|\bausente\b|\bfaltou\b|\bnao (?:veio|trabalhou|foi)\b")
_FORSE = re.compile(r"\bmalat\w\b|\bmalattia\b|\binfluenza\b|\bferie\b|\bpermesso\b|\bsciopero\b|\bfestivo\b|\bforse\b|\bcirca\b|\bda (?:confermare|verificare|recuperare|decidere)\b|\bsick\b|\bholiday\b|\bmaybe\b|\babout\b|\bkrank\b|\burlaub\b|\bvielleicht\b|\betwa\b|\bmalade\b|\bconge\b|\bpeut-etre\b|\benferm\w\b|"
                    r"\bvacaciones\b|\bquizas?\b|\bdoente\b|\bferias\b|\btalvez\b|\?")
_COMUNQUE = re.compile(r"\b(?:lo stesso|comunque|pero (?:poi )?e' venut\w|ma (?:poi )?e' venut\w|anyway|trotzdem|quand meme|igualmente|mesmo assim|recuperat\w)\b")
_TOTALE = re.compile(r"^\W*(?:in tutto|totale?\w{0,2}|total\w{0,3}|somma|complessiv\w*|sum|summe|insgesamt|gesamt|au total|en total|suma|soma|tot\.?)\b")
_DI_ORE = re.compile(r"(?<!alle )(?<!dalle )(?<!entro le )(?<!per le )(?<!dopo le )(?<!prima delle )(?<!24 )\bore\b(?! ?\d)|\bstraordinari\w?\b|\bquanto (?:tempo|(?:ha|ho|hanno|abbiamo) lavorato|lavor\w+)\b|(?<!opening )(?<!business )(?<!office )(?<!24 )\bhours\b|\btimesheets?\b|\bovertime\b|"
                     r"\bstunden\w{0,6}\b|\barbeitszeit\w*\b|\buberstunden\b|(?<!\d )\bheures\b(?! d'ouverture)|(?<!\d )\bhoras\b")
_DUE_COSE = re.compile(r"\b(?:confront\w*|torn\w*|coincid\w*|corrispond\w*|quadr\w*|combaci\w*|divers\w*|differen\w*|discrepan\w*|compar\w*|match\w*|differ\w*|vergleich\w*|stimm\w*|ubereinstimm\w*|abweich\w*|cuadr\w*|bat\w* certo|confer\w*|controll\w*|verific\w*|check\w*)\b")
_NON_TORNANO = re.compile(r"\b(?:non (?:\w+ )?(?:torn|coincid|corrispond|quadr|combaci)|divers|differ|discrepan|discord|sbagliat|mismatch|don't match|do not match|stimm\w* nicht|nicht uberein|abweich|ne correspond|no (?:coincid|cuadr)|nao (?:bat|confer|coincid))\w*")
_ETICHETTE = r"(?:mattin\w|pomeriggi\w|sera|notte|matt|pom|am|pm|ore|orario|turno|dalle?|alle?|e|ed|poi|piu|\+|morning|afternoon|evening|night|and|then|vormittags?|nachmittags?|abends?|und|matin|apres-midi|soir|et|manana|tarde|noche|y|manha|noite|del|di|il|the|den|am|le|el|o|dia|giorno|day|tag|h)"


_OROLOGIO = re.compile(r"(?<![\d.,:/])[0-2]?\d[:.][0-5]\d(?![\d:/])")
_INIZIO_FINE = re.compile(r"(?<![\d.,:/])(?P<ao>[0-2]?\d)[:.](?P<am>[0-5]\d)(?P<aq>)(?P<ay>)(?P<ap>)(?P<an>) ?\|? ?(?P<bo>[0-2]?\d)[:.](?P<bm>[0-5]\d)(?P<bq>)(?P<by>)(?P<bp>)(?P<bn>)(?![\d:/])")


# Accanto all'orario c'e' scritto com'e' andata davvero (1/1/2027, un'AI vera coi turni di un portiere di notte): «22-6, però sono andato via alle 7.15», «22-6 no, ho fatto cambio», «malato, sono rimasto a casa».
_A_CASA = re.compile(r"\b(?:malat\w|malattia|ferie|permesso|riposo|libero|sciopero|a casa|sick|holiday|day off|off|krank|urlaub|frei|malade|conge|repos|enferm\w|vacaciones|libre|doente|folga)\b")
_FINITO_ALLE = re.compile(r"\b(?P<che>andat\w via|venut\w via|uscit\w|finit\w|staccat\w|smontat\w|rimast\w|restat\w|left|finished|stayed|gegangen|parti\w?|sali|saiu)\b(?P<mezzo>(?: \w{2,8}){0,2}?) (?:fino )?(?:alle?|all'|at|till?|until|um|bis|a|as|las) ?" + _ORA.format("b") + r"(?![\w:/]|[.,]\d)")
_MA = re.compile(r"\b(?:cambio|cambiat\w|scambi\w*|sostituit\w|al (?:mio )?posto mio|al mio posto|l'ha fatt\w|prima del previsto|in anticipo|in ritardo|(?:finit|iniziat|cominciat|arrivat|uscit|staccat|andat|smess)\w(?: via)? (?:un po' |piu |molto )?(?:prima|dopo|tardi|presto)|swap\w*|(?:left|came) (?:late|early)|getauscht|echang\w*|troc\w*)\b|"
                 r"\b(?:pero|ma|invece|anzi|but|instead|aber|mais)\b[^.;]{0,60}?(?:\d|\b(?:ore|ora|orario|mezz'?ora|turno|straordinari\w|hours?|stunden?|heures?|horas?)\b)")   # «ma pioveva» non cambia niente
# fra l'orario e «andato via alle 17», e fra «andato via» e l'ora, non c'e' nessun altro: «uscita da scuola alle 16.30» e' della bambina (il quinto ricontrollo, 1/1/2027)
_SUE_PAROLE = re.compile(r"(?:\W|\d|\b(?:pero|ma|poi|e|ed|anzi|invece|sono|ero|son|mi|ho|che|solo|gia|prima|dopo|presto|tardi|circa|quasi|verso|a casa|casa|via|di la|dal lavoro|dal turno|in realta|ore|ora|mezz'?ora|pausa|pranzo|con|di|i|was|but|then|aber|dann|um|mais|suis|luego|turno|mattina|pomeriggio|sera|notte)\b)*")


# «15-20 no cena», «9-12 no km» (1/1/2027): manca la cena, il turno l'ha fatto. Non l'ha fatto se «no» sta da solo, o con una virgola, o se dopo c'e' il perche'. Prima toglieva due turni su quattro, e diceva «esatte»
_NO = re.compile(r"\W{0,3}(?P<no>no|nein|nao)\b(?P<poi>.*)", re.S)
_RESTA_FATTO = re.compile(r"\W{0,3}(?:straordinari|extra|overtime|uberstunden|buon[oi]|ticket|pranzo|paus|stop\b|mensa|lunch|break|problem|pagat|pagad|dubb)")   # «no straordinario», «non pagato»
_NO_PERCHE = re.compile(r"\s{1,20}(?:(?:perche|xche|xke|poiche|siccome|causa|ho|l'ho|ha|hanno|abbiamo|ero|era|erano|eravamo|stavo|avevo|dovevo|potevo|volevo|c'er\w+|sono|sto|sta|stat[oaie]|stanc[oaie]|non|mi|ci|si|io|lei|lui|loro|malat[oaie]|assent\w+|venut[oaie]|lavorat[oaie]|fatt[oaie]|andat[oaie]|potut[oaie]|presentat[oaie]|riuscit[oaie]|"
                        r"saltat[oaie]|annullat[oaie]|disdett[oaie]|rimandat[oaie]|rinviat[oaie]|spostat[oaie]|chius[oaie]|impegnat[oaie]|cont(?:are|at[oaie]|eggi\w+)|valid[oa]|festa|a casa|in (?:ferie|malattia|permesso)|di riposo|grazie|\w{2,12}(?:ava|eva)(?:no|mo)?|"
                        r"because|was|were|she|he|they|we|had|sick|ill|i (?:was|had|am|did\w*|could\w*)|weil|war|waren|ich|sie|krank|hatte|porque|estuv\w+|enferm[oa]|fue|fui|pud[eo]|hubo|habia|vine|tuv[eo]|pois|foi|fiz|tinha|consegui\w*|deu)\b"
                        r"|(?:e|s'e)' |(?:per|x) (?:malattia|ferie|sciopero|permesso|pioggia|neve|maltempo|influenza|febbre|motiv\w+|un)\b|(?:lavoro|turno|servizio|work|shift)\W*$)")
# «no ferie», «no turno di notte», «no il pomeriggio», «no ma…»: puo' voler dire tutte e due le cose, e lo guarda chi legge
_NO_FORSE = re.compile(r"\s{1,20}(?:\d|(?:il|lo|la|le|gli|i|un\w{0,2}|di|del\w*|da|dal\w*|con|in|a|al\w*|su|per|ma|pero|invece|poi|anzi|solo|oggi|quel\w*|quest\w|turno|servizio|lavoro|cambi\w*|scambi\w*|recuper\w*|ferie|permess[oi]|malattia|influenza|febbre|riposo|sciopero|visit[ae]|medic[oa]|dottor\w*|dentista|"
                       r"ospedale|funerale|matrimonio|lutto|vacanz[ae]|feste|pioggia|neve|maltempo|allerta|emergenza|and|but|the|one|holiday|vacation|leave|rain|snow|doctor|vacaciones|lluvia|clase)\b)")
_CON_UN_PERCHE = re.compile(r"\b(?:perche|xche|because|weil|porque|venut[oaie]|assent[ei])\b")


def _che_no(no: str, poi: str) -> str:
    """Che cosa vuol dire il «no» accanto a un orario: «no» = quel turno non l'ha fatto, "" = l'ha fatto e manca un'altra cosa, «?» = non si sa."""
    if _RESTA_FATTO.match(poi):
        return ""
    if re.match(r"\s?\?", poi):
        return "?"
    if not re.match(r"\s+\w", poi) or _NO_PERCHE.match(poi):
        return "no"
    return "?" if no != "no" or _NO_FORSE.match(poi) or _CON_UN_PERCHE.search(poi) or _A_CASA.search(poi) else ""   # «no Giulia, malata»


def _com_e_andata(resto: str, minuti: int) -> tuple[int, str]:
    """(minuti, che cosa ne dice il commento): "" = l'orario vale com'e', «no» = quel turno non l'ha fatto, «fino» = e' finito a un'altra ora, «?» = lo deve capire chi legge."""
    tratti = [*_DA_A.finditer(resto), *_TRATTO.finditer(_DA_A.sub(lambda m: " " * len(m[0]), resto))]
    dopo = resto[max((t.end() for t in tratti), default=0):]
    if len(tratti) != 1:
        return minuti, "?" if len(tratti) > 1 and _FINITO_ALLE.search(dopo) else ""
    if (m := _NO.match(dopo)) and (che := _che_no(m["no"], m["poi"])):
        return 0 if che == "no" else minuti, che
    if (m := _FINITO_ALLE.search(dopo)) and (fine := _minuti(m, "b")) and (scritta := _minuti(tratti[0], "b")):
        suo = (_SUE_PAROLE.fullmatch(dopo[:m.start()]) or re.search(r"\b(?:(?:mi )?(?:sono|ero|son)|ho|abbiamo|siamo|i|ich bin|je suis|he|estoy)(?: gia| poi)? $", dopo[:m.start()])) and _SUE_PAROLE.fullmatch(m["mezzo"]) and not (m["che"] == "uscita" and not re.search(r"\bsono $", dopo[:m.start()])) \
            and not (re.search(r"[ie](?: via)?$", m["che"]) and re.search(r"\bsono(?: gia| poi)? $", dopo[:m.start()]))   # «i bambini sono usciti alle 12»: loro, non lui
        quanti = minuti + (fine[0] - scritta[0] + 720) % 1440 - 720   # la pausa resta tolta
        return (quanti, "fino") if suo and 0 < quanti <= 960 and abs(quanti - minuti) <= 360 else (minuti, "?")
    return minuti, "?" if _MA.search(dopo) else ""


def _piatta(riga: str) -> str:
    return " ".join(liscio(re.sub(r"(?i)\bmar[çÇ]o\b", "marzo", re.sub(r"\b[eE][`´’'](?!\w)|\b[èéÈÉ](?!\w)", "e'", riga))).replace("’", "'").split())   # «Marco» e' una persona


def _minuti(m: re.Match, k: str) -> tuple[int, str] | None:
    """(minuti dalla mezzanotte, «am», «pm» o "") di un'ora scritta."""
    if nome := m[k + "n"]:
        return (24 * 60 if nome in ("mezzanotte", "midnight", "mitternacht", "minuit", "medianoche", "meia-noite") else 60 if nome in ("una", "l'una") else 12 * 60), ""
    ora, minuti = int(m[k + "o"]), int(m[k + "m"] or 0)
    minuti += {"mezza": 30, "mezzo": 30, "un quarto": 15, "tre quarti": 45, "media": 30, "cuarto": 15}.get(m[k + "q"] or m[k + "y"] or "", 0)
    p = (m[k + "p"] or "").replace(".", "")
    if p and ora > 12:
        return None
    if p:
        ora = ora % 12 + (12 if p == "pm" else 0)
    return ora * 60 + minuti, p


def _quanto(m: re.Match) -> int | None:
    """I minuti fra le due ore. «Dalle 11 alle 2» sono tre ore, «dalle 22 alle 6» otto; «dalle 18 alle 8» puo' essere tutte e due le cose: None."""
    a, b = _minuti(m, "a"), _minuti(m, "b")
    if not a or not b:
        return None
    (da, pa), (al, pb) = a, b
    if pb and not pa and da <= 12 * 60:   # «4-7pm»
        da = da % (12 * 60) + (12 * 60 if pb == "pm" and da % (12 * 60) < al - 12 * 60 else 0)
    if al > da:
        return al - da if al - da <= 16 * 60 else None
    if al == da:
        return None
    if pa or pb or da > 12 * 60 and al <= 12 * 60 and al + 12 * 60 <= da:   # di notte
        return al + 24 * 60 - da
    if da <= 12 * 60 and al <= 12 * 60:
        return al + 12 * 60 - da
    return None


def _durata(m: re.Match) -> int:
    if m["mez"]:
        return 30
    if m["una"]:
        return 60 + (30 if m["unam"] else 0)
    if m["soli"]:
        return int(m["soli"])
    if m["h"]:
        return int(m["h"]) * 60 + int(m["hm"])
    resto = {"un quarto": 15, "tre quarti": 45}.get(m["q"] or "", 30 if m["q"] else int(m["m"] or 0))
    return round(float(m["n"].replace(",", ".")) * 60) + resto


_DATA_DAVANTI = re.compile(
    rf"^\W*(?:il |giorno |on |am |le |el |dia |den )?(?P<w>{_GIORNI}(?![a-z])\.?,? ?)?(?:"
    rf"(?P<ia>20\d\d)-(?P<im>[01]?\d)-[0-3]?\d|(?P<sg>[0-3]?\d)/(?P<sm>[01]?\d)(?:/(?P<sa>20\d\d|\d\d))?|(?P<pg>[0-3]?\d)\.(?P<pm>[01]?\d)\.(?P<pa>20\d\d|\d\d)?|(?P<tg>[0-3]?\d)-(?P<tm>[01]?\d)-(?P<ta>20\d\d|\d\d)|"
    rf"(?P<ng>[0-3]?\d)[°.]? ?(?:di |de |of )?(?P<nm>{_IL_MESE})(?![a-z])\.?,?(?: ?(?:del |de )?(?P<na>20\d\d))?|(?!mar )(?P<em>{_IL_MESE})\.? (?P<eg>[0-3]?\d)(?:st|nd|rd|th)?(?:,? (?P<ea>20\d\d))?(?= ?[:|,–-]| [a-z(])|(?P<solo>[0-3]?\d)(?:°|st|nd|rd|th)?(?= ?[:)|]| (?:dalle?|dall'|ore|h ?\d|from|von|de|des|das|non|doveva|\d)))(?![\d/])")


def _data_davanti(t: str) -> tuple[tuple[int, int] | None, str, bool]:
    """(il mese, il resto della riga, se c'era una data o un giorno davanti)."""
    m = _DATA_DAVANTI.match(t)
    if not m:
        g = re.match(rf"^\W*{_GIORNI}(?![a-z])\.?:?", t)
        return None, t[g.end():] if g else t, bool(g)
    if m["solo"] and not m["w"] and not re.match(r" ?[:)|]", t[m.end():]) and not re.match(r" (?:dalle?|dall'|from|von|des|das|non|doveva)", t[m.end():]):   # «7 16-19»: il giorno, o un'ora?
        return None, t, False
    anno, mese = next(((m[a], m[k]) for a, k in (("ia", "im"), ("sa", "sm"), ("pa", "pm"), ("ta", "tm")) if m[k]), ("", ""))
    if m["nm"] or m["em"]:
        anno, mese = m["na"] or m["ea"] or "", str(_QUALE_MESE[m["nm"] or m["em"]])
    if mese and not 1 <= int(mese) <= 12:
        return None, t, False
    return ((int(anno or 0) + (2000 if len(anno or "") == 2 else 0), int(mese)) if mese else None), t[m.end():], True


def _della_riga(t: str) -> tuple[int, str] | None | bool:
    """(minuti, chi): le ore di una riga (senza la data), e il nome che c'e' scritto davanti. None = nella riga non ce ne sono. False = non si capisce."""
    tratti = [m for m in _DA_A.finditer(t)]
    resto = _DA_A.sub(" \x02 ", t)
    altri = [m for m in _TRATTO.finditer(resto)]
    if altri:
        tratti += altri
        resto = _TRATTO.sub(" \x02 ", resto)
    durate = [m for m in _QUANTE.finditer(resto)]
    if not tratti and not durate:
        orologi = _OROLOGIO.findall(resto)
        if len(orologi) == 2 and (due := _INIZIO_FINE.search(resto)) and not re.search(r"\d", resto[:due.start()] + resto[due.end():]):   # una tabella: «7/7 | 16:00 | 19:00»
            quanti = _quanto(due)
            return (quanti, " ".join(w for w in re.findall(r"[a-z]{2,}", resto[:due.start()]) if not re.fullmatch(_ETICHETTE, w))) if quanti else False
        return False if len(orologi) > 1 else None
    quanti = [_quanto(m) for m in tratti]
    if any(q is None for q in quanti):
        return False
    togli = 0
    if _PAUSA.search(resto):
        if len(durate) != 1 or not tratti:
            return False
        togli, durate = _durata(durate[0]), []
    if tratti and durate:   # «dalle 16 alle 19 (3 ore)»: devono dire la stessa cosa
        if len(durate) != 1 or _durata(durate[0]) != sum(quanti):
            return False
    if not tratti and (len(durate) != 1 or re.search(r"\d", _SOLDI.sub(" ", resto[:durate[0].start()] + " " + resto[durate[0].end():]))):   # «2 o 3 ore»
        orologi = _INIZIO_FINE.search(resto) if len(durate) == 1 and len(_OROLOGIO.findall(resto)) == 2 else None
        if not orologi or re.search(r"\d", re.sub(r"\s+", "", resto[:orologi.start()])) or _quanto(orologi) != _durata(durate[0]):   # «9:00 | 13:00 | 4h»: l'inizio, la fine e le ore, e tornano
            return False
    minuti = (sum(quanti) if tratti else _durata(durate[0])) - togli
    davanti = _QUANTE.sub(" \x02 ", resto).split("\x02")
    chi = " ".join(w for w in re.findall(r"[a-z]{2,}", re.sub(rf"\b(?:{_GIORNI}|{_IL_MESE})\b", " ", davanti[0])) if not re.fullmatch(_ETICHETTE, w))
    in_mezzo = " ".join(w for p in davanti[1:-1] for w in re.findall(r"[a-z]{3,}", p) if not re.fullmatch(_ETICHETTE, w))
    if in_mezzo and len(tratti) > 1:   # «Giulia 9-13, Marco 14-18»: di due persone
        return False
    return (minuti, chi) if 0 < minuti <= 24 * 60 or not tratti and minuti > 0 else False


# ---- di che mese e'
_TITOLETTO = re.compile(r"^[\W_]*(?P<n>[^\W\d_][^\n]{0,38}?)[\W_]*$")
_NON_UN_TITOLO = re.compile(r"\b(?:pagat\w|saldat\w|versat\w|dat[io]|bonific\w*|ricevut\w|not[ae]|ps|grazie|saluti|paid|thanks|bezahlt|danke|payee?|merci|pagad\w|gracias|pago|obrigad\w)\b")
_SETTIMANA = re.compile(r"\b(?:settimana|sett|week|woche|kw|semaine|semana)\b")
_COL_MESE = re.compile(rf"(?<![a-z\d])(?:\d{{1,2}}[°.]? ?(?:di |de |of )?)?(?P<m>{_IL_MESE})(?![a-z])\.?,? ?(?P<a>20\d\d)?")


def _mese_del_titolo(t: str) -> tuple[int, int] | None:
    """(anno o 0, mese) di un titoletto: «LUGLIO», «Luglio 2026», «Ore di luglio». Con due mesi no."""
    trovati = {(int(m["a"] or 0), _QUALE_MESE[m["m"]]) for m in _COL_MESE.finditer(t) if len(m["m"]) > 3 or re.fullmatch(rf"\W*{m['m']}\W*(?:20\d\d)?\W*", t)}
    return next(iter(trovati)) if len({x[1] for x in trovati}) == 1 else None


_MESE_E_BASTA = re.compile(rf"^\W*(?P<m>{'|'.join(m for m in _QUALE_MESE if len(m) > 3)}|(?:mai|may)(?= ?[:|]))(?![a-z])\W*(?P<a>20\d\d)?\W*")


def conta(testo) -> dict | None:
    """{"gruppi": {chiave: {"nome", "minuti", "volte", "fuori", "forse"}}, "totale": minuti, "scritto": minuti o None}. None = non e' un elenco di ore, o una riga non si capisce."""
    if not isinstance(testo, str) or len(testo) > 400_000:
        return None
    gruppi, titolo, chi_c_e, viste, scritto, vuota, usati, datate, dubbie = {}, ("", ""), Counter(), 0, None, True, [], 0, []
    for riga in testo.splitlines()[:RIGHE]:
        t = _piatta(riga[:400])
        if not t:
            vuota = True
            continue
        dopo_vuota, vuota = vuota, False
        no = _NON_FATTO.search(t)
        totale = _TOTALE.match(t)
        suo, resto, col_giorno = _data_davanti(t)
        if not col_giorno and (m := _MESE_E_BASTA.match(t)) and m.end() < len(t):   # «Luglio: 12 ore»
            suo, resto = (int(m["a"] or 0), _QUALE_MESE[m["m"]]), t[m.end():]
        ore, fino = _della_riga(resto if not totale else t), ""
        if ore is None and col_giorno and _A_CASA.search(resto):   # «gio 10  malato, sono rimasto a casa»: quel giorno zero ore
            ore, no = (0, ""), True
        if ore and not totale and not no:
            quanti, fino = _com_e_andata(resto, ore[0])
            if fino == "?":
                dubbie.append(" ".join(riga.split())[:140])
            ore, no = (quanti, ore[1]), fino == "no"
        if ore is None:
            if col_giorno and not no and (re.search(r"\d", resto) or not re.search(r"[a-z]{3}", resto)):   # «lun 9/12» e basta: una data, o tre ore?
                return None
            if not col_giorno and (m := _TITOLETTO.match(riga.strip())) and len(m["n"].split()) <= 5 and not re.search(r"[.!?;,]$", riga.strip()) and not _NON_UN_TITOLO.search(t):
                mese, sicuro = _mese_del_titolo(t), bool(dopo_vuota or riga.strip().endswith(":") or riga.strip()[:1] in "#*=-" or m["n"].isupper())
                if isinstance(titolo[0], tuple) and not mese:   # «Settimana 2», dentro a luglio
                    if not _SETTIMANA.search(t) and sicuro and viste:
                        titolo = (None, "")
                    continue
                if not mese and not sicuro:
                    titolo = (None, "")   # una nota, o un titolo? se sotto ci sono altre ore non si sa di chi sono
                    continue
                nuovo = (mese, m["n"].strip()) if mese else (liscio(m["n"].strip()), m["n"].strip())
                if nuovo[0] in usati and nuovo[0] != titolo[0]:   # «LUGLIO» un'altra volta: le ore di un'altra persona
                    return None
                titolo = nuovo
            continue
        if ore is False:
            if no and not _COMUNQUE.search(t):
                ore = (0, "")
            else:
                return None
        minuti, chi = ore
        if totale:
            scritto = minuti if scritto is None else -1
            continue
        if no and _COMUNQUE.search(t):
            return None
        viste += 1
        datate += bool(col_giorno or suo)
        chiave, nome = (suo, "") if suo else titolo
        if isinstance(titolo[0], tuple) and suo and titolo[0][1] == suo[1]:
            chiave, nome = titolo
        if chiave is None:
            return None
        if chiave == titolo[0] and chiave not in usati:
            usati.append(chiave)
        g = gruppi.setdefault(chiave, {"nome": nome, "minuti": 0, "volte": 0, "fuori": [], "forse": []})
        corta = " ".join(riga.split())[:120]
        if no:
            g["fuori"].append(corta)
            continue
        if chi:
            chi_c_e[chi.split()[0]] += 1
        g["minuti"] += minuti
        g["volte"] += 1
        if _FORSE.search(t) or fino in ("fino", "?"):
            g["forse"].append(corta)
    if viste < (2 if datate == viste else 3) or not gruppi or sum(g["volte"] for g in gruppi.values()) < 2:
        return None
    if len([c for c, n in chi_c_e.items() if n >= 2]) >= 2 or len(chi_c_e) >= 2 and sum(chi_c_e.values()) >= 0.6 * viste:   # «Giulia: 9-13», «Marco: 14-18»: le ore di piu' persone insieme
        return None
    anni = {k[0] for k in gruppi if isinstance(k, tuple)}
    if any(isinstance(k, tuple) for k in gruppi):
        if not all(isinstance(k, tuple) for k in gruppi):
            return None
        if len(anni - {0}) <= 1:   # un anno solo: non serve dirlo
            uniti = {}
            for (_a, m), g in gruppi.items():
                v = uniti.setdefault((0, m), {"nome": "", "minuti": 0, "volte": 0, "fuori": [], "forse": []})
                for k in ("minuti", "volte", "fuori", "forse"):
                    v[k] = v[k] + g[k]
            gruppi = uniti
        elif 0 in anni:
            return None
    totale = sum(g["minuti"] for g in gruppi.values())
    return {"gruppi": gruppi, "totale": totale, "scritto": scritto if scritto and scritto > 0 else None, "dubbie": dubbie}


# ---- come si dicono

def _ore(minuti: int) -> str:
    """12, 8,5, 7,25; i minuti che non fanno un numero tondo restano minuti: 7:20."""
    ore = minuti / 60
    return f"{ore:.2f}".rstrip("0").rstrip(".").replace(".", ",") if minuti % 15 == 0 else f"{minuti // 60}:{minuti % 60:02d}"


def _nome(chiave, g: dict) -> str:
    if isinstance(chiave, tuple):
        return _MESI["it"].split()[chiave[1] - 1].capitalize() + (f" {chiave[0]}" if chiave[0] else "")
    return g["nome"] or "Tutte"


def serve(chiesto) -> bool:
    return isinstance(chiesto, str) and bool(_DI_ORE.search(liscio(chiesto[:6000])))


def nota(stato: dict, chiesto, dove: str, testo, a_meta: bool = False) -> str:
    """Sotto a un documento appena letto. "" = l'utente non parla di ore, o non e' un elenco che si capisce."""
    if a_meta or not serve(chiesto) or not (c := conta(testo)):
        return ""
    letti = stato.setdefault("ore_lette", {})
    if len(letti) >= QUANTI and dove not in letti:
        return ""
    nuovo = dove not in letti
    if c["dubbie"]:   # il totale non e' certo: si dice com'e' stato contato, e non si corregge chi ne scrive un altro
        fuori, corrette = [x for g in c["gruppi"].values() for x in g["fuori"]], [x for g in c["gruppi"].values() for x in g["forse"] if x not in {d[:120] for d in c["dubbie"]}]
        mesi = "; ".join(f"{_nome(k, g)} {_ore(g['minuti'])}" for k, g in sorted(c["gruppi"].items(), key=lambda x: x[0] if isinstance(x[0], tuple) else (0, 0))) if len(c["gruppi"]) > 1 else ""
        return (f"\n\nLE ORE, contate da Jack coi soli orari: {_ore(c['totale'])} in tutto{f' ({mesi})' if mesi else ''}."
                + (f" Queste le ha gia' tolte: {'; '.join(f'«{x}»' for x in fuori[:6])}." if fuori else "") + (f" In queste ha gia' contato l'ora scritta accanto: {'; '.join(f'«{x}»' for x in corrette[:6])}." if corrette else "")
                + f" Ma accanto a {'queste righe' if len(c['dubbie']) > 1 else 'questa riga'} c'e' scritto anche altro: {'; '.join(f'«{x}»' for x in c['dubbie'][:6])}. "
                "Leggi tu quante ore sono davvero, togli o aggiungi la differenza con calcola, e di' all'utente come le hai contate.")
    letti[dove] = c
    if not nuovo:
        return ""
    righe = []
    for chiave, g in sorted(c["gruppi"].items(), key=lambda x: x[0] if isinstance(x[0], tuple) else (0, 0)):
        riga = f"- {_nome(chiave, g)}: {_ore(g['minuti'])} ore" + (f" ({g['volte']} volte)" if g["volte"] > 1 else "")
        righe.append(riga + "".join(f". NON contata: «{x}»" for x in g["fuori"][:4]) + "".join(f". Contata, ma guarda: «{x}»" for x in g["forse"][:3]))
    torna = "" if c["scritto"] is None else " (e' anche il totale scritto li')" if c["scritto"] == c["totale"] else f" (li' in fondo c'e' scritto {_ore(c['scritto'])}: il loro totale e' sbagliato, dillo)"
    return ("\n\nLE ORE, contate da Jack riga per riga, esatte: usa questi numeri, senza rifarli a mente.\n" + "\n".join(righe[:40])
            + (f"\nIn tutto {_ore(c['totale'])} ore{torna}." if len(righe) > 1 or torna else ""))


def _due(stato: dict) -> tuple[list[str], list] | None:
    """(i due documenti, le chiavi che hanno in comune): quando se ne sono letti due con gli stessi mesi."""
    letti = stato.get("ore_lette") or {}
    if len(letti) != 2:
        return None
    (a, x), (b, y) = letti.items()
    insieme_ = [k for k in x["gruppi"] if k in y["gruppi"]]
    return ([a, b], sorted(insieme_, key=lambda k: k if isinstance(k, tuple) else (0, 0))) if len(insieme_) >= 2 else None


def _corto(dove: str) -> str:
    return re.split(r"[\\/]", dove)[-1][:60]


def _diversi(stato: dict) -> tuple[list[str], list, list] | None:
    """(i due documenti, [(nome, ore dell'uno, ore dell'altro)], quelli diversi)."""
    if not (due := _due(stato)):
        return None
    documenti, chiavi = due
    x, y = (stato["ore_lette"][d]["gruppi"] for d in documenti)
    tutte = [(_nome(k, x[k]), x[k]["minuti"], y[k]["minuti"]) for k in chiavi]
    return documenti, tutte, [v for v in tutte if v[1] != v[2]]


def _quali(diversi: list, documenti: list[str]) -> str:
    """«settembre (9,5 in «ore Giada.txt» e 11,5 in «conto Giada.pdf»); novembre (15,5 e 13,5)»."""
    di = lambda i, q: f" in «{_corto(documenti[q])}»" if i == 0 else ""  # noqa: E731
    return "; ".join(f"{n.lower() if n.split()[0].lower() in _QUALE_MESE else n} ({_ore(a)}{di(i, 0)} e {_ore(b)}{di(i, 1)})" for i, (n, a, b) in enumerate(diversi))


def insieme(stato: dict, chiesto) -> str:
    """I due conti uno accanto all'altro, appena letto il secondo. "" = non ci sono, o l'ha gia' detto."""
    if stato.get("ore_confrontate") or not serve(chiesto) or not (d := _diversi(stato)):
        return ""
    stato["ore_confrontate"] = True
    (a, b), tutte, diversi = d
    x, y = (stato["ore_lette"][q]["gruppi"] for q in (a, b))
    soli = [f"{_nome(k, x[k])} c'e' solo in «{_corto(a)}»" for k in x if k not in y] + [f"{_nome(k, y[k])} c'e' solo in «{_corto(b)}»" for k in y if k not in x]
    righe = [["Mese" if all(isinstance(k, tuple) for k in x) else "Voce", f"Ore in {_corto(a).rsplit('.', 1)[0]}", f"Ore in {_corto(b).rsplit('.', 1)[0]}"], *([n, _numero(p), _numero(q)] for n, p, q in tutte)]
    import json
    return (f"\n\nLE ORE DEI DUE DOCUMENTI, una accanto all'altra («{_corto(a)}» e «{_corto(b)}»), confrontate da Jack:\n" + "\n".join(f"- {n}: {_ore(p)} e {_ore(q)}" + (", uguali" if p == q else f", DIVERSE ({_ore(abs(p - q))} di differenza)") for n, p, q in tutte)
            + "\n" + (f"Non tornano: {_quali(diversi, [a, b])}. " + ("Tutte le altre tornano." if len(diversi) < len(tutte) else "") if diversi else "Tornano tutte.") + (" " + "; ".join(soli[:6]) + "." if soli else "")
            + f"\nSe all'utente serve un foglio, le righe sono gia' pronte (i nomi delle colonne si possono cambiare, i numeri no): {json.dumps(righe, ensure_ascii=False)}")


def _numero(minuti: int):
    return minuti // 60 if minuti % 60 == 0 else round(minuti / 60, 2)


# ---- quando scrive o risponde

def _numeri(testo: str) -> list[int]:
    """I minuti di ogni numero scritto: 8,5 = 510, «8 ore e mezza» = 510, 8:30 = 510."""
    t = re.sub(rf"\b(?:il|l'|dell'?|del|giorno|the|am|le|el|{_GIORNI}) ?\d{{1,2}}\b(?![.,:]\d| ?(?:ore|h\b|hours?|stunden|heures|horas))|\b\d{{1,2}}/\d{{1,2}}(?:/\d{{2,4}})?\b|\b\d{{1,2}}[°.]? (?:di )?{_IL_MESE}\b|\b20\d\d\b", " ", _piatta(testo))
    fuori = [_durata(m) for m in _QUANTE.finditer(t)]
    t = _QUANTE.sub(" ", t)
    fuori += [int(m[1]) * 60 + int(m[2]) for m in re.finditer(r"(?<![\d.,:/])(\d{1,3}):([0-5]\d)(?![\d:/])", t)]
    t = re.sub(r"\d{1,3}:[0-5]\d", " ", t)
    return fuori + [round(float(m[0].replace(",", ".")) * 60) for m in re.finditer(r"(?<![\d.,:/-])\d{1,3}(?:[.,]\d{1,2})?(?![\d:/]|[.,]\d)", t)]


def _voluti(stato: dict) -> list[tuple[str, list[int]]]:
    """[(il mese, le ore che ci devono stare)]: di due documenti confrontati, o di uno solo."""
    if d := _diversi(stato):
        return [(n, [a, b]) for n, a, b in d[1]]
    letti = list((stato.get("ore_lette") or {}).values())
    return [(_nome(k, g), [g["minuti"]]) for k, g in letti[0]["gruppi"].items()] if len(letti) == 1 and len(letti[0]["gruppi"]) > 1 else []


def _e_quel_mese(testo: str, nome: str) -> bool:
    t, n = liscio(testo), liscio(nome).split()[0]
    return bool(re.search(rf"\b{re.escape(n)}\b", t) or n in _MESI["it"].split() and re.search(rf"\b{n[:3]}\b", t) and n[:3] != "mar")


def _riga_sbagliata(riga: str, voluti: list[int], stretta: bool) -> bool:
    """In una riga con quel mese ci sono dei numeri, e non le ore giuste. «stretta»: una riga di tabella, dove ci devono stare tutte e due."""
    numeri = Counter(_numeri(riga))
    if not numeri:
        return False
    if stretta and len(voluti) == 2 and sum(numeri.values()) >= 2:
        return bool(Counter(voluti) - numeri)
    return not any(v in numeri for v in [*voluti, *([abs(voluti[0] - voluti[1])] if len(voluti) == 2 else [])])


def _le_righe(x, quante: int = 0) -> list[str]:
    """Tutte le righe di tabella che ci sono la' dentro, «una | cella | dopo l'altra»: liste di valori, o testo con ; e tabulazioni."""
    if quante > 6:
        return []
    if isinstance(x, dict):
        return [r for v in list(x.values())[:60] for r in _le_righe(v, quante + 1)]
    if isinstance(x, list):
        if len(x) > 1 and all(isinstance(c, (str, int, float)) or c is None for c in x) and not any("\n" in c for c in x if isinstance(c, str)) and len(x) <= 30 and any(re.search(r"\d", str(c)) for c in x[1:]):
            return [" | ".join(str(c) for c in x)]
        return [r for v in x[:400] for r in _le_righe(v, quante + 1)]
    if isinstance(x, str) and len(x) < 200_000:
        if x.lstrip()[:1] in "[{":
            import json
            try:
                return _le_righe(json.loads(x), quante + 1)
            except (ValueError, RecursionError):
                pass
        return [re.sub(r"\s*(?:\||;|\t)\s*", " | ", r.strip(" |")) for r in x.splitlines()[:2000] if re.search(r"[|;\t]", r)]
    return []


def nel_foglio(stato: dict, chiesto, argomenti: dict) -> str:
    """Il foglio che sta per scrivere ha altre ore: le righe giuste, una volta sola. "" = va bene."""
    if stato.get("ore_ridette") or not serve(chiesto) or not (voluti := _voluti(stato)) or not isinstance(argomenti, dict):
        return ""
    righe = _le_righe({k: argomenti.get(k) for k in ("fogli", "righe", "tabella", "sezioni", "testo")})
    sbagliate = [n for n, v in voluti if any(_e_quel_mese(r.split(" | ")[0], n) and _riga_sbagliata(r.partition(" | ")[2], v, True) for r in righe)]
    if not sbagliate:
        return ""
    stato["ore_ridette"] = True
    return ("NON CREATO: le ore che hai scritto non sono quelle dei documenti. Jack le ha contate riga per riga: " + "; ".join(f"{n} {' e '.join(_ore(x) for x in v)}" for n, v in voluti[:24])
            + ". Rifai la stessa chiamata con questi numeri" + (" (prima quelle di «" + "», poi quelle di «".join(_corto(d) for d in _diversi(stato)[0]) + "»)" if _diversi(stato) else "") + ".")


def _sbagliata(stato: dict, chiesto, risposta) -> str:
    """Che cosa non va nella risposta, o ""."""
    if not serve(chiesto) or not isinstance(risposta, str) or not (voluti := _voluti(stato)):
        return ""
    for riga in (p for r in risposta.splitlines() for p in ([r] if "|" in r else re.split(r"(?<=[^\d\s][.;!?])\s+|(?<=[\d)][.;!?])\s+(?=[A-Z«*])", r))):
        nomi = [(n, v) for n, v in voluti if _e_quel_mese(riga, n)]
        if len(nomi) == 1 and _riga_sbagliata(re.sub(rf"(?i)\b{re.escape(nomi[0][0].split()[0])}\b(?: 20\d\d)?", " ", riga), nomi[0][1], "|" in riga):
            return nomi[0][0]
    if (d := _diversi(stato)) and _DUE_COSE.search(liscio(chiesto)):
        t = liscio(risposta)
        if any(not _e_quel_mese(risposta, n) for n, _a, _b in d[2]) or d[2] and re.search(r"\b(?:tutt[ie] (?:i mesi )?(?:tornano|coincidono|corrispondono|uguali)|torna(?:no)? tutt\w|nessuna differenza|all (?:months )?match|no differences?)\b", t):
            return "il confronto"
        if not d[2] and _NON_TORNANO.search(t) and not re.search(r"\bnessun\w*\b|\bnon ci sono\b|\btutt[ie]\b|\bno (?:difference|mismatch)", t):
            return "il confronto"
    return ""


def a_mente(stato: dict, chiesto, risposta) -> str:
    """Il numero (o il mese che non torna) che sta per dire non e' quello dei documenti."""
    if not _sbagliata(stato, chiesto, risposta):
        return ""
    return "Le ore contate dal programma, riga per riga, sono queste: " + "; ".join(f"{n} {' e '.join(_ore(x) for x in v)}" for n, v in _voluti(stato)[:24]) + ". " + (
        (f"Non tornano: {_quali(d[2], d[0])}; gli altri si'. " if d[2] else "Tornano tutte. ") if (d := _diversi(stato)) else "") + "Nella tua risposta sono diverse. Riscrivila con questi numeri, e se li hai scritti in un foglio correggi anche quello."


def verita(stato: dict, chiesto, risposta) -> str:
    """Lo ridice sbagliato: il conto giusto si mette in fondo."""
    if not _sbagliata(stato, chiesto, risposta):
        return ""
    d = _diversi(stato)
    return "Ho ricontato le ore riga per riga: " + "; ".join(f"{n.lower() if n.split()[0].lower() in _QUALE_MESE else n} {' e '.join(_ore(x) for x in v)}" for n, v in _voluti(stato)[:24]) + "." + (
        (f" Non tornano: {_quali(d[2], d[0])}." if d[2] else " Tornano tutte.") if d else "") + " Valgono questi numeri."
