"""«Un foglio con persona, corso e scadenza, in ordine di scadenza»: le righe in fila le mette il codice (26/12/2026).

Con un'AI vera le sette righe erano giuste e l'ordine no: a mente un elenco di date non lo mette in fila. Qui si guarda che ordine ha chiesto l'utente, qual e' la colonna, e si spostano le righe; la
riga del totale resta in fondo e i numeri progressivi restano 1, 2, 3. Se una data o un numero non si legge, o c'e' una formula in mezzo, non si tocca niente. Solo codice, sul server."""
from __future__ import annotations

import datetime
import re

from . import numeri_in_ordine
from .del_gruppo import _NOMI_MESI
from .quale_riga import liscio

_I = re.IGNORECASE
_ART = r"(?:(?:la|il|lo|le|i|gli|the|der|dem|den|el|los|las|o|a|os|as|sua|loro)\s|l['’]\s?|all['’]\s?|d['’]\s?)?"
_ORDINE = re.compile(
    rf"\b(?:(?:in|per)\s(?:ordine|fila)\s(?:(?:de)?crescente\s|inverso\s)?(?:di|per|d['’])\s?|ordin(?:a|ale|ali|alo|ala|ate|ato|ata|ati|are|arle|arli)\s(?:per|in base a(?:l|lla|gli|lle)?)\s|(?:sort(?:ed)?|order(?:ed)?)\sby\s|in\sorder\sof\s|"
    rf"(?:sortiert|geordnet)\snach\s|(?:tri[ée]\w{{0,3}}|class[ée]\w{{0,3}})\spar\s|par\sordre\sde\s|ordenad\w{{1,3}}\spor\s|por\s(?:orden|ordem)\sde\s){_ART}(?P<che>[^\W\d_]{{3,20}}(?:\s(?:di|del|della)\s[^\W\d_]{{3,20}})?)", _I)
_ALFABETICO = re.compile(rf"\b(?:ordine\s|in\s)?(?:alfabetic\w{{1,6}}|alphabetical\w{{0,2}}|alphabetisch\w{{0,2}}|alphab[ée]tique\w{{0,4}}|alfab[ée]tic\w{{1,6}})\b(?:\s(?:order\s)?(?:di|per|by|nach|par|por)\s{_ART}(?P<che>[^\W\d_]{{3,20}}))?", _I)
_CRONOLOGICO = re.compile(r"\bcronologic\w{1,6}\b|\bcronistoria\b|\b(?:i|dei|tutti i) fatti (?:\w{1,12} ){0,3}?(?:in (?:fila|ordine)|uno dopo l['’]altro)\b|\bchronological\w{0,2}\b|\bchronologisch\w{0,2}\b|\bchronologique\w{0,4}\b|\bcronol[óo]gic\w{1,6}\b", _I)
_DAL_AL = re.compile(r"\bdal(?:la|le|l['’])?\s(?:\w{3,14}\s)?(?:più|piu['’]?|meno)\s(?P<come>\w{3,14})\s(?:\w{3,14}\s)?(?:al|alla|alle|all['’])\b", _I)
# «Dalla prima vendita all'ultima»: le righe del file scaricato erano alla rinfusa, e cosi' sono rimaste, con la risposta che diceva «dalla piu' vecchia» (1/1/2027)
_PRIMA_ULTIMA = re.compile(r"\bdal(?:la|l['’])?\sprim[oa]\s(?!(?:rig|colonn|pagin|casell|letter|parol|fogli|cartell|file|cap))(?:[^\W\d_]{3,20}\s)?(?:all['’]\s?|al(?:la|lo)?\s)ultim[oa]\b(?!\s(?:rig|colonn|pagin|casell|letter|parol|fogli|cartell|file|cap))|\bfrom\s(?:the\s)?first\s(?:\w{3,20}\s)?to\s(?:the\s)?last\b(?!\s(?:row|column|page|cell|sheet))", _I)
_ULTIMA_PRIMA = re.compile(r"\bdal(?:la|l['’])\s?ultim[oa]\s(?!(?:rig|colonn|pagin|casell|letter|parol|fogli|cartell|file|cap))(?:[^\W\d_]{3,20}\s)?al(?:la)?\sprim[oa]\b(?!\s(?:rig|colonn|pagin|casell|letter|parol|fogli|cartell|file|cap))", _I)
# «la classifica dalla prima all'ultima», «dal primo piano all'ultimo»: l'ordine non e' quello dei giorni (il quinto ricontrollo, 1/1/2027)
_HA_UN_GIORNO = re.compile(r"\b(?:fatt[oi]\b|avveniment|accadut|storia\b|cronistoria|episod|vendit|ordin[ei]\b|fattur|pagament|visit|spes[ae]|acquist|bollett|ricevut|scontrin|prenotazion|appuntament|moviment|operazion|scadenz|consegn|chiamat|telefonat|riunion|intervent|noleggi|versament|incass|rimbors|prestit|bonific|preliev|"
                           r"partit[ae]|viaggi|eventi?\b|messagg|e-?mail|mail|foto|riparazion|turn[io]\b|allenament|rat[ae]\b|gar[ae]\b|compleann|donazion|sales?\b|orders?\b|invoice|payment|purchase|expense|booking|visits?\b|deliver)", _I)
_HA_UN_POSTO = re.compile(r"\b(?:classific|pian[oi]\b|banco\b|lezion|capitol|puntat|posizion|post[oi]\b|squadr|(?<!in )fil[ae]\b|livell|tapp[ae]|rank|floor|chapter|lesson)", _I)
# «Gli ordini del secondo piano, dal primo all'ultimo» sono in ordine di giorno; «i clienti per acquisti», «chi ha speso di più» no: e' una classifica (il sesto ricontrollo, 1/1/2027)
_DI_UN_POSTO = re.compile(r"\b(?:del|dello|della|al|nel|sul)\s(?:\w{3,14}\s)?(?:piano|banco|livello|posto)\b", _I)
_A_QUANTITA = re.compile(r"\bper\s(?:numero|acquist|vendit|fatturat|import|spes[ae]|incass|quantit|prezz|punt)|\bpi[uù]\b|\bquant[eio]\b|\bmeno\b|\bby\s(?:sales|amount|revenue)", _I)
_DATE_SI = re.compile(r"vecchi|recent|antic|vicin|lontan|prossim", _I)
_SOLDI_SI = re.compile(r"car[oaie]\b|cari\b|costos|econom|alt[oaie]\b|bass[oaie]\b|grand|piccol|pesant|legger", _I)
# «Per primo metti quello che costa meno», «il piu' caro in cima»: tre preventivi, e il secondo PDF era in disordine con la risposta che diceva «dal piu' economico» (1/1/2027)
_POCO = r"(?:(?:cost\w{1,3}|chied\w{1,3}|spend\w{1,4}|pag\w{1,5})\s(?:di\s)?meno\b|(?:più|piu['’]?)\s(?:economic|convenient)\w{1,2}\b|meno\s(?:car|costos)\w\b|prezzo\s(?:più|piu['’]?)\sbasso\b|cheapest\b(?:\sone\b)?|least\sexpensive\b(?:\sone\b)?)"
_TANTO = r"(?:(?:cost\w{1,3}|chied\w{1,3}|spend\w{1,4}|pag\w{1,5})\s(?:di\s)?(?:più|piu['’]?)(?!\w)|(?:più|piu['’]?)\s(?:car|costos)\w\b|meno\seconomic\w\b|prezzo\s(?:più|piu['’]?)\salto\b|most\sexpensive\b(?:\sone\b)?|dearest\b(?:\sone\b)?)"
_IN_CIMA = r"(?:per\sprim[oaie]\b|come\sprim[oa]\b|in\s(?:cima|testa|alto)\b|all['’]inizio\b|first\b|(?:at|on)\s(?:the\s)?top\b)"
_CHI_IN_CIMA = re.compile(rf"(?<!\w){_IN_CIMA},?\s(?:(?:mi|ci|vorrei|voglio)\s){{0,2}}(?:(?:mett\w{{1,6}}|put|va|vada|ci\sva|vorrei|voglio|vedere|avere)\s){{1,2}}(?P<quale>[^.,;:!?\n]{{0,40}}?)(?:(?P<poco>{_POCO})|(?P<tanto>{_TANTO}))", _I)
_METTI_IN_CIMA = re.compile(rf"(?<!\w)(?:mett\w{{1,6}}|put|vedere|avere|voglio|vorrei)\s{_IN_CIMA}\s(?P<quale>(?:(?:quell[oaie]|quel|chi|che|il|la|i|le|lo|the|one|preventiv\w|offert\w|ditt\w|modell\w|prodott\w|vol[oi]|col|con)\s){{0,4}})(?:(?P<poco>{_POCO})|(?P<tanto>{_TANTO}))", _I)
_IN_CIMA_CHI = re.compile(rf"(?P<prima>[^.,;:!?\n]{{0,50}})\b(?:(?P<poco>{_POCO})|(?P<tanto>{_TANTO}))(?:\s(?:di\stutti|di\stutte|va|vada|ci\sva|messo|messa|sempre)){{0,2}}\s{_IN_CIMA}", _I)
_LO_METTE = re.compile(r"(?:^|\b(?:mett\w{1,6}|ordin\w{1,6}|elenc\w{1,6}|sistem\w{1,6}|dispo\w{1,6}|vorrei|voglio|put|list|sort|with|con|col|e|ma)\b)\s{0,2}(?:(?:quell[oaie]|quel|chi|che|il|lo|la|i|le|col|con|the|one|preventiv\w|offert\w|ditt\w|modell\w|prodott\w|vol[oi])\s{1,2}){0,5}\Z", _I)
_UN_TOTALE = re.compile(r"\b(?:total|in tutto|complessiv|tutto compreso|tutto incluso|finale|ivato|iva (?:compres|inclus)|con (?:l')?iva|coi? .{1,20}\be (?:l')?iva)")
_DI_SOLDI = re.compile(r"\b(?:prezz|cost|total|import|spes|spend|quota|tariff|canon|preventiv|euro\b|price|cost|amount|fee\b)|€")
_NON_IL_PREZZO = re.compile(r"\b(?:accont|caparr|anticip|scont|risparmi|differen|cauzion|deposit)")
_NON_SONO_SOLDI = re.compile(r"\b(?:giorn|or[ae]\b|durat|temp|minut|quant|pezz|telefon|cell|ann[oi]|eta|vot[oi]|punt|stell|dist|km\b|mq\b|metr|pes[oi]|numer|n\b|cap\b|days|hours|rating|stars|phone)")
_SOLO_IVA = re.compile(r"\biva\b(?! (?:compres|inclus))")
_QUANTO_E = re.compile(r"(?<![\w.,])(?:(?:€|euro)\s?(\d{1,3}(?:[.' ]\d{3})+(?:,\d{1,2})?|\d{1,9}(?:[.,]\d{1,2})?)|(\d{1,3}(?:[.' ]\d{3})+(?:,\d{1,2})?|\d{1,9}(?:[.,]\d{1,2})?)\s?(?:€|euro\b))(?![\d/])", _I)
_INDIETRO = re.compile(r"\bdecrescent|\bdiscendent|\bdescending\b|\babsteigend|\bdécroissant|\bdescendente|\bordine inverso|\bal contrario\b|"
                       r"\b(?:prima|per prim[ie])\s(?:(?:i|le|gli|quell[ie]|quella|quello)\s)?(?:più|piu['’]?)\s(?:recent|nuov|car|costos|alt|grand|lontan)", _I)
# «e poi gli orari in ordine», «il programma in ordine di orario»: l'ora non e' un giorno ne' un numero, e «8:30» viene prima di «10:00» (26/12/2026)
_DI_ORA = re.compile(r"(?:orar\w{1,3}|or[ae]|inizio|times?|uhrzeit\w{0,2}|zeit\w{0,2}|heures?|horaires?|horas?|hor[aá]rios?)\Z", _I)
_ORARI = re.compile(r"\b(?:orari?o?|appuntamenti|scaletta|times|schedule|uhrzeiten|horaires|horarios|hor[aá]rios)\b[^.;:!?\n]{0,25}\b(?:in|per|en|em)\s(?:ordine|fila|order|ordre|orden|ordem)\b(?!\s(?:di|d['’]|alfab|alphab|of|by|de)\b)", _I)
_ORA_SOLA = re.compile(r"\s{0,3}(?:dalle?\s(?:ore\s)?|alle?\s(?:ore\s)?|ore\s|from\s|h\s?)?([01]?\d|2[0-4])[:.]([0-5]\d)(?!\d|[./]\d)(?:\s?([ap])\.?m\b\.?)?", _I)
_FINO_A = re.compile(r"\s{0,2}(?:(?:-|–|—|/|alle|fino alle|to|bis|à)\s{0,2}(?:[01]?\d|2[0-4])[:.][0-5]\d(?:\s?[ap]\.?m\b\.?)?)?\s{0,3}", _I)
_SEGNO = re.compile(r"(\s{0,8}(?:[-•*–·▪]\s{0,3}(?!\*)|\d{1,2}[.)]\s{1,3})?(?:\*\*|__)?)")
_NON_ORA = re.compile(r"\s?(?:€|\$|%|euro?\b|kg\b|km\b|cm\b|m\b|mq\b)", _I)
_DI_DATA = re.compile(r"(?:dat[ae]|giorn[oi]|tempo|quando|date[ns]?|days?|datum|tag|jours?|fechas?|d[ií]as?)\Z", _I)
_IN_FONDO = re.compile(r"(?i)\s{0,4}(?:total|somma|media\b|gesamt|summe|suma\b|average|sum\b)")
_SU_TUTTE = re.compile(r"=[A-Za-z.]{2,12}\([A-Z]{1,3}\d{1,5}:[A-Z]{1,3}\d{1,5}\)\s*\Z")
_NUMERO = re.compile(r"\s{0,4}[€$£]?\s?(-?\d{1,3}(?:[.' ]\d{3})+(?:,\d{1,4})?|-?\d{1,12}(?:[.,]\d{1,4})?)\s?(?:€|\$|£|euro?|kg|g|km|cm|mm|m|mq|l|litri|ore|h|min|minuti|%|pz|pezzi)?\s{0,4}", _I)
_PERSONE = re.compile(r"(?:cognom|nom[ei]\b|nominativ|person|client|allievo|alliev|alunn|iscritt|soci|titol|name|kunde|nombre|apellido|surname|customer|client)", _I)
_ORA = re.compile(r"(?<!\d)([01]?\d|2[0-3])[:.]([0-5]\d)(?!\d|[./]\d)")


def _vuoto(v) -> bool:
    return v is None or isinstance(v, str) and not v.strip()


def _giorno(v):
    if isinstance(v, datetime.datetime):
        return v
    if isinstance(v, datetime.date):
        return datetime.datetime(v.year, v.month, v.day)
    t = str(v)[:80]
    date = {g for _da, g, _f in numeri_in_ordine._date(t, datetime.date.today())}
    if len(date) != 1 or not re.search(r"\b20\d\d\b|[/.-]\d\d\b(?!\s*:)", t) or isinstance(v, (int, float)):   # senza l'anno non si sa se e' quello passato o quello che viene
        return None
    g, ora = date.pop(), _ORA.search(re.sub(r"\d{1,4}[/.-]\d{1,2}[/.-]\d{2,4}", " ", t))
    return datetime.datetime(g.year, g.month, g.day, *(int(x) for x in ora.groups())) if ora else datetime.datetime(g.year, g.month, g.day)


def _orario(v):
    """I minuti dalla mezzanotte: «8:30», «ore 10.00», «10:00 - 11:30» (conta quando comincia)."""
    if isinstance(v, datetime.time):
        return v.hour * 60 + v.minute
    m = _ORA_SOLA.match(t := str(v)[:60]) if isinstance(v, str) else None
    return _minuti(m) if m and _FINO_A.fullmatch(t[m.end():]) else None


def _minuti(m) -> int:
    ore = int(m[1])
    return ((ore % 12 + (12 if m[3].lower() == "p" else 0)) if m[3] else ore) * 60 + int(m[2])


def _notte(valori: list[int]) -> list[int]:
    """«22:00, 23:30, 00:30»: mezzanotte e mezza viene dopo, non prima."""
    return [v + 1440 if v < 300 and max(valori) >= 1200 and min((x for x in valori if x >= 300), default=0) >= 720 else v for v in valori]


def _riga_con_ora(riga) -> tuple[str, str, int] | None:
    """«- 11:30 Volo degli aquiloni» -> (il segno, il resto, i minuti)."""
    if not isinstance(riga, str):
        return None
    segno = _SEGNO.match(riga)[1]
    m = _ORA_SOLA.match(resto := riga[len(segno):])
    return (segno, resto, _minuti(m)) if m and not _NON_ORA.match(resto[m.end():m.end() + 8]) and resto[m.end():].strip() else None


def _orari_in_fila(righe: list, leggi=_riga_con_ora, indietro: bool = False) -> bool:
    """Le righe che cominciano con un'ora, una sotto l'altra: in fila, nella lista che riceve. Il segno davanti («-», «1.») resta al suo posto."""
    fatto, i = False, 0
    while i < len(righe):
        gruppo, j = [], i
        while j < len(righe) and ((letta := leggi(righe[j])) or gruppo and isinstance(righe[j], str) and not righe[j].strip()):
            if letta:
                gruppo.append((j, *letta))
            j += 1
        if len(gruppo) >= 2:
            minuti = _notte([g[3] for g in gruppo])
            fila = [g for _m, g in sorted(zip(minuti, gruppo), key=lambda x: x[0], reverse=indietro)]
            if [g[0] for g in fila] != [g[0] for g in gruppo]:
                nuove = [(posto[1] + g[2]) if isinstance(righe[g[0]], str) else righe[g[0]] for posto, g in zip(gruppo, fila)]
                for posto, nuova in zip(gruppo, nuove):
                    righe[posto[0]] = nuova
                fatto = True
        i = max(j, i + 1)
    return fatto


def _nel_testo(dato, indietro: bool, fondo: int = 0):
    """(lo stesso contenuto con gli orari in fila, se ha spostato qualcosa): testi a righe, elenchi puntati, sezioni col titolo «14:30 Gara»."""
    if isinstance(dato, str) and "\n" in dato:
        righe = dato.split("\n")
        return ("\n".join(righe), True) if _orari_in_fila(righe, indietro=indietro) else (dato, False)
    if isinstance(dato, dict) and fondo < 5:
        nuovi = {k: _nel_testo(v, indietro, fondo + 1) for k, v in dato.items()}
        return ({k: v for k, (v, _s) in nuovi.items()}, True) if any(s for _v, s in nuovi.values()) else (dato, False)
    if isinstance(dato, list) and fondo < 5:
        nuovi = [_nel_testo(v, indietro, fondo + 1) for v in dato]
        lista = [v for v, _s in nuovi]
        titoli = lambda x: _riga_con_ora(f"{x['titolo']} .") if isinstance(x, dict) and isinstance(x.get("titolo"), str) else _riga_con_ora(x)  # noqa: E731
        mosse = _orari_in_fila(lista, titoli, indietro) if not all(isinstance(v, list) for v in lista) else False
        return (lista, True) if mosse or any(s for _v, s in nuovi) else (dato, False)
    return dato, False


# Mesi, giorni, priorita', taglie, piani: hanno un ordine loro, che non e' quello dell'alfabeto («Aprile, Febbraio, Gennaio», 26/12/2026)
_SCALE = tuple({p: n for n, pp in enumerate(x.split("|")) for p in pp.split(",")} for x in (
    "|".join(",".join(sorted({p for p in mese if len(p) > 2} | {p[:3] for p in mese if len(p) > 3})) for mese in _NOMI_MESI),
    "lunedi,lun,monday,mon,montag,mo,lundi,lunes,segunda,segunda-feira|martedi,mar,tuesday,tue,dienstag,di,mardi,martes,terca,terca-feira|mercoledi,mer,wednesday,wed,mittwoch,mi,mercredi,miercoles,quarta,quarta-feira|"
    "giovedi,gio,thursday,thu,donnerstag,do,jeudi,jueves,quinta,quinta-feira|venerdi,ven,friday,fri,freitag,fr,vendredi,viernes,sexta,sexta-feira|sabato,sab,saturday,sat,samstag,sa,samedi|domenica,dom,sunday,sun,sonntag,so,dimanche,domingo",
    "xxs|xs|s|m|l|xl|xxl,2xl|xxxl,3xl|4xl|5xl", "piccola,piccolo,small,klein|media,medio,medium,mittel|grande,large,gross"))
_PRIORITA = {p: n for n, pp in enumerate((
    "urgentissima,urgentissimo,massima,critica,critico,critical", "urgente,urgent,dringend", "alta,alto,high,hoch,haute,elevee,elevata,elevato", "media,medio,normale,medium,normal,mittel,moyenne,normale", "bassa,basso,low,niedrig,basse,baja,baixa",
    "minima,nessuna,nessuno,none,keine,aucune,ninguna,nenhuma")) for p in pp.split(",")}
_LIVELLI = {p: -n for p, n in _PRIORITA.items()}
_CONTATI = {p: n for n, pp in enumerate(("terra,piano terra,pt,ground,erdgeschoss,eg,rez-de-chaussee", "primo,prima,first", "secondo,seconda,second", "terzo,terza,third", "quarto,quarta,fourth", "quinto,quinta,fifth", "sesto,sesta,sixth", "settimo,settima,seventh",
                                         "ottavo,ottava,eighth", "nono,nona,ninth", "decimo,decima,tenth")) for p in pp.split(",")} | {"interrato": -2, "seminterrato": -1, "rialzato": 0.5, "piano rialzato": 0.5, "ultimo": 999}


def _chiave_naturale(v) -> list:
    """«Tavolo 2» viene prima di «Tavolo 10»."""
    return [(0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.split(r"(\d{1,15})", " ".join(liscio(v).split())) if x.strip()]


def _in_giro(posti: list[int], quanti: int) -> int:
    """Da dove si comincia a contare: «novembre, dicembre, gennaio» e «sabato, domenica, lunedì» sono gia' in fila."""
    diversi = sorted(set(posti))
    if len(diversi) == quanti:   # ci sono tutti: se sono gia' in fila da settembre ad agosto restano cosi'
        return posti[0] if sum(b < a for a, b in zip(posti, posti[1:])) == 1 and posti[-1] <= posti[0] else 0
    salti = [b for a, b in zip(diversi, diversi[1:]) if b - a > 1]
    return salti[0] if len(salti) == 1 and diversi[0] == 0 and diversi[-1] == quanti - 1 else 0


def _del_calendario(pieni: list) -> bool:
    """Tutti mesi, o tutti giorni della settimana, detti a parole."""
    return bool(pieni) and any(all(isinstance(v, str) and liscio(v).strip(" .") in scala for v in pieni) for scala in _SCALE[:2])


def _in_scala(pieni: list, o: dict):
    """Come si mettono in ordine questi valori, se hanno un ordine loro. None = no."""
    if _del_calendario(pieni) and o["tipo"] in ("", "data"):
        scala, quanti = next((s, q) for s, q in zip(_SCALE, (12, 7)) if all(liscio(v).strip(" .") in s for v in pieni))
        posto = lambda v: scala[liscio(v).strip(" .")]  # noqa: E731
        inizio = _in_giro([posto(v) for v in pieni], quanti)
        return lambda v: (posto(v) - inizio) % quanti
    if o["tipo"] or not all(isinstance(v, (str, int)) and not isinstance(v, bool) for v in pieni):
        return None
    pulito = lambda v: re.sub(r"^(?:piano|livello|priorita'?|taglia|size|floor|stock|etage)\s(?!terra|rialzato)|\s(?:piano|livello|priorita'?|floor|stock|etage)$", "", " ".join(liscio(v).split()).strip(" .°ªº"))  # noqa: E731
    for scala in (_PRIORITA if re.match(r"priori|urgen|importan|dringlich|wichtig", o["che"]) else _LIVELLI, *_SCALE):
        if all(pulito(v) in scala for v in pieni):
            return lambda v, s=scala: s[pulito(v)]
    contato = lambda v: _CONTATI[p] if (p := pulito(v)) in _CONTATI else int(m[1]) if (m := re.fullmatch(r"(\d{1,4})\s?(?:°|º|ª|st|nd|rd|th|\.|o|a)?", p)) else None  # noqa: E731
    return contato if all(contato(v) is not None for v in pieni) and any(pulito(v) in _CONTATI for v in pieni) else None


def _numero(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = _NUMERO.fullmatch(str(v)[:60])
    if not m:
        return None
    t = m[1].replace(" ", "").replace("'", "")
    segno, t = (-1, t[1:]) if t.startswith("-") else (1, t)
    return segno * numeri_in_ordine._valore(t)


def _prezzo(v):
    """«1.920 euro (IVA compresa)»: la sola cifra in euro della casella."""
    if (n := _numero(v)) is not None:
        return n
    cifre = [a or b for a, b in _QUANTO_E.findall(str(v)[:200])]
    return numeri_in_ordine._valore(cifre[0].replace(" ", "").replace("'", "")) if len(cifre) == 1 else None


def _chi_in_cima(testo: str) -> dict | None:
    """«Per primo metti quello che costa meno». None = non l'ha detto, o vuole un'altra cosa («per primo chiama quello che costa meno»)."""
    for come in (_CHI_IN_CIMA, _METTI_IN_CIMA, _IN_CIMA_CHI):
        for m in come.finditer(testo):
            if come is _IN_CIMA_CHI and not _LO_METTE.search(m["prima"]) or come is _CHI_IN_CIMA and re.search(r"\b(?:e|ed|poi|titol\w|nom[ei]|logo|data|foto|scritt\w|riga|frase|and|then)\b", m["quale"], _I) or re.search(r"\bnon\b", testo[max(0, m.start() - 12):m.start()] + m[0], _I):
                continue
            return {"che": "", "tipo": "numero", "soldi": True, "da": m.start(), "a": m.end(), "indietro": bool(m["tanto"])}
    return None


def voluti(chiesto) -> list[dict]:
    """Gli ordini detti dall'utente: {"che": «scadenza», "tipo": data | numero | testo | "", "indietro": bool}. «soldi»: si guarda la colonna del prezzo."""
    fuori, testo = [], str(chiesto or "")[:6000]
    for m in _ORDINE.finditer(testo):
        che = liscio(m["che"])
        tipo = "data" if _DI_DATA.match(che) else "ora" if _DI_ORA.match(che) else ""
        fuori.append({"che": "" if tipo == "data" else che, "tipo": tipo, "da": m.start(), "a": m.end()})
    for m in _ALFABETICO.finditer(testo):
        fuori.append({"che": liscio(m["che"] or ""), "tipo": "testo", "da": m.start(), "a": m.end()})
    for m in _ORARI.finditer(testo):
        fuori.append({"che": "", "tipo": "ora", "da": m.start(), "a": m.end()})
    for m in _CRONOLOGICO.finditer(testo):
        fuori.append({"che": "", "tipo": "data", "da": m.start(), "a": m.end()})
    if not fuori and (m := _DAL_AL.search(testo)) and (tipo := "data" if _DATE_SI.match(m["come"]) else "numero" if _SOLDI_SI.match(m["come"]) else ""):
        fuori.append({"che": "", "tipo": tipo, "da": m.start(), "a": m.end(), **({"soldi": True} if re.match(r"car[oaie]\b|costos|econom", m["come"], _I) else {})})
    if not fuori and (o := _chi_in_cima(testo)):
        return [o]
    if not fuori and (m := _PRIMA_ULTIMA.search(testo) or _ULTIMA_PRIMA.search(testo)) and (_HA_UN_GIORNO.search(m[0]) or _HA_UN_GIORNO.search(testo[max(0, m.start() - 80):m.start()])) \
            and not _HA_UN_POSTO.search(_DI_UN_POSTO.sub(" ", testo[max(0, m.start() - 80):m.start()]) + m[0]) and not _A_QUANTITA.search(testo[max(0, m.start() - 80):m.end()]):
        return [{"che": "", "tipo": "data", "da": m.start(), "a": m.end(), "indietro": m.re is _ULTIMA_PRIMA}]
    from . import ordine_doppio
    for o in fuori:
        o["dopo"] = lambda testa, corpo, i, o=o: ordine_doppio.seconda(testo, o, testa, corpo, i)
        vicino = testo[max(0, o["da"] - 30):o["a"] + (90 if not ordine_doppio._DENTRO.match(liscio(testo[o["a"]:o["a"] + 90])) else 0)]   # «e per ogni cliente dal più recente»: al contrario va solo il secondo
        o["indietro"] = bool(numeri_in_ordine._ALL_INDIETRO.search(vicino) or _INDIETRO.search(vicino))
    return fuori


def _colonna(testa: list, corpo: list[list], o: dict) -> int | None:
    nomi = [liscio(x) for x in testa]
    piene = lambda i: [r[i] for r in corpo if i < len(r) and not _vuoto(r[i])]  # noqa: E731
    di_tipo = {"data": _giorno, "numero": _numero}.get(o["tipo"])
    if o["che"]:
        uguali = [i for i, n in enumerate(nomi) if n == o["che"]]
        parole = [p[:5] for p in o["che"].split() if len(p) > 3]
        simili = uguali or [i for i, n in enumerate(nomi) if parole and all(any(q.startswith(p) for q in n.split()) for p in parole)]
        if len(simili) == 1:
            return simili[0]
        if o["tipo"] not in ("testo", "ora"):
            return None
    if o["tipo"] == "data" and not any((v := piene(i)) and all(_giorno(x) is not None for x in v) for i in range(len(nomi))) and len(soli := [i for i in range(len(nomi)) if _del_calendario(piene(i))]) == 1:   # «in ordine di giorno»: lunedì, martedì
        return soli[0]
    if o["tipo"] == "ora" or o["tipo"] == "data" and not any((v := piene(i)) and all(_giorno(x) is not None for x in v) for i in range(len(nomi))):   # «in ordine cronologico», e ci sono solo le ore
        ore = [i for i in range(len(nomi)) if (v := piene(i)) and all(_orario(x) is not None for x in v)]
        return next((i for i in ore if any(_DI_ORA.match(p) for p in nomi[i].split())), next((i for i in ore if all(isinstance(x, datetime.time) or ":" in str(x) for x in piene(i))), None))
    if o.get("soldi"):
        buone = [i for i in range(len(nomi)) if (v := piene(i)) and len(v) == len(corpo) and all(_prezzo(x) is not None for x in v) and not _NON_IL_PREZZO.search(nomi[i]) and (_UN_TOTALE.search(nomi[i]) or not _SOLO_IVA.search(nomi[i]))
                 and (_DI_SOLDI.search(nomi[i]) or _UN_TOTALE.search(nomi[i]) or all(re.search(r"€|euro\b", str(x), _I) for x in v))]
        buone = buone if len(buone) < 2 else [i for i in buone if _UN_TOTALE.search(nomi[i])]
        if len(buone) == 1:
            return buone[0]
        if any(_DI_SOLDI.search(n) or _UN_TOTALE.search(n) or any(re.search(r"€|euro\b", str(x), _I) for x in piene(i)) for i, n in enumerate(nomi)):
            return None   # il prezzo c'e', e non si legge: i giorni non sono il prezzo
    if di_tipo:
        buone = [i for i in range(len(nomi)) if (v := piene(i)) and all(di_tipo(x) is not None for x in v) and not (o["tipo"] == "numero" and [_numero(x) for x in v] == list(range(1, len(v) + 1)))
                 and not (o.get("soldi") and _NON_SONO_SOLDI.search(nomi[i]))]
        return buone[0] if len(buone) == 1 else None
    testi = [i for i in range(len(nomi)) if (v := piene(i)) and all(isinstance(x, str) and _giorno(x) is None and _numero(x) is None for x in v)]
    return next((i for i in testi if _PERSONE.match(nomi[i])), testi[0] if testi else None)


def in_fila(righe, ordini: list[dict]) -> str:
    """Mette in ordine le righe sotto la prima (che sono i nomi delle colonne), dentro alla lista che riceve. "" = non c'era da spostare niente, o non si puo' dire con certezza."""
    if not isinstance(righe, list) or len(righe) < 3 or not all(isinstance(r, list) for r in righe) or not all(isinstance(x, str) and x.strip() for x in righe[0]):
        return ""
    testa, fine = righe[0], len(righe)
    while fine > 1 and (not any(not _vuoto(x) for x in righe[fine - 1]) or any(_IN_FONDO.match(str(x)) or _SU_TUTTE.match(str(x)) for x in righe[fine - 1] if isinstance(x, str))):
        fine -= 1
    if any(str(x).startswith("=") and not _SU_TUTTE.match(str(x)) for r in righe[fine:] for x in r):
        return ""   # «=C2*2»: parla di una riga sola, e quella si sposterebbe
    corpo = righe[1:fine]
    if len(corpo) < 2 or any(sum(not _vuoto(x) for x in r) < 2 or any(str(x).startswith("=") for x in r) for r in corpo):
        return ""   # titoletti in mezzo, o formule che parlano di altre righe
    for o in ordini:
        i = _colonna(testa, corpo, o)
        if i is None:
            continue
        valori = [r[i] if i < len(r) else None for r in corpo]
        pieni = [v for v in valori if not _vuoto(v)]
        come = next((f for f in ((_giorno, _numero, _orario) if not o["tipo"] else {"data": (_giorno, _orario), "numero": (_numero, _prezzo) if o.get("soldi") else (_numero,), "ora": (_orario, _giorno)}.get(o["tipo"], ())) if pieni and all(f(v) is not None for v in pieni)), None)
        come = come or pieni and _in_scala(pieni, o) or None
        if come is None:
            if o["tipo"] in ("data", "numero", "ora") or any(_giorno(v) is not None or _numero(v) is not None for v in pieni):
                continue   # qualcuna si legge e qualcuna no
            come = _chiave_naturale
        ora = [r for r, v in zip(corpo, valori) if not _vuoto(v)]
        if dopo := o.get("dopo") and o["dopo"](testa, corpo, i):   # «e per ogni cantante dal più vecchio»: a parita' restano in quest'ordine (2/1/2027)
            ora = _a_parita(ora, *dopo)
        chiavi = _notte([_orario(r[i]) for r in ora]) if come is _orario else [come(r[i]) for r in ora]
        fila = [r for _k, r in sorted(zip(chiavi, ora), key=lambda x: x[0], reverse=o["indietro"])] + [r for r, v in zip(corpo, valori) if _vuoto(v)]
        if fila == corpo:
            return ""
        contate = [n for n in range(len(testa)) if n != i and [_numero(r[n]) if n < len(r) else None for r in corpo] == list(range(1, len(corpo) + 1))]
        fila = [[(corpo[k][n] if n in contate else x) for n, x in enumerate(r)] for k, r in enumerate(fila)]
        righe[1:fine] = fila
        return str(testa[i]).strip()[:60]
    return ""


def _a_parita(righe: list[list], i: int, indietro: bool) -> list[list]:
    """Le righe in ordine della seconda colonna; se non si legge tutta, come stavano."""
    valori = [r[i] if i < len(r) else None for r in righe]
    pieni = [v for v in valori if not _vuoto(v)]
    come = next((f for f in (_giorno, _numero, _orario) if pieni and all(f(v) is not None for v in pieni)), None) or (None if any(_giorno(v) is not None or _numero(v) is not None for v in pieni) else _chiave_naturale)
    if not come:
        return righe
    fila = sorted((r for r, v in zip(righe, valori) if not _vuoto(v)), key=lambda r: come(r[i]), reverse=indietro)
    return fila + [r for r, v in zip(righe, valori) if _vuoto(v)]


def nel_documento(argomenti: dict, chiesto) -> str:
    """Per crea_file: tutte le tabelle che ci sono dentro. Torna che cosa dire all'AI, "" = niente."""
    if not (ordini := voluti(chiesto)):
        return ""
    lista = lambda x: x if isinstance(x, list) else []  # noqa: E731
    tabelle = [f.get("righe") for f in lista(argomenti.get("fogli")) if isinstance(f, dict)] + [argomenti.get("tabella")]
    tabelle += [s.get("tabella") for s in lista(argomenti.get("sezioni")) if isinstance(s, dict)]
    fatte = list(dict.fromkeys(x for t in tabelle if (x := in_fila(t, ordini))))
    if o := next((o for o in ordini if o["tipo"] == "ora" or o["tipo"] == "data" and not o["che"]), None):
        for k in ("sezioni", "testo", "contenuto"):
            nuovo, spostate = _nel_testo(argomenti.get(k), o["indietro"])
            if spostate:
                argomenti[k] = nuovo
                fatte.append("ora")
        fatte = list(dict.fromkeys(fatte))
    return f" Le righe le ho messe io in ordine di {', '.join(f'«{x}»' for x in fatte)}, come ha chiesto l'utente: non rifare il file per quello." if fatte else ""
