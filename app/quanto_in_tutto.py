"""«In due, nove giorni, navetta compresa: con quale spendiamo meno?»: ogni prezzo ha la sua unita' (al giorno, a persona, a viaggio, una volta sola).

Provando Jack con un'AI vera (25/12/2026): quattro parcheggi letti bene, e la navetta «5,00 € a persona per ogni viaggio» moltiplicata anche per i nove giorni: 243 euro al posto di 83. Le quantita' le ha
dette l'utente, l'unita' sta accanto al prezzo: il prodotto lo fa il codice, voce per voce (`nota`), e all'AI resta da scegliere quali voci servono e sommarle. Alla fine si guarda che il totale detto
venga da li' (`non_torna`). Quello che non si capisce si dice, non si indovina."""
from __future__ import annotations

import re
from typing import NamedTuple

from . import conti_giusti, pc_pagina

_I = re.IGNORECASE
_NUMERI = {p: n for n, pp in enumerate(("un una uno one a an ein eine einen une uma", "due two zwei deux dos dois duas", "tre three drei trois tres", "quattro four vier quatre cuatro quatro", "cinque five funf cinq cinco", "sei six sechs seis",
                                        "sette seven sieben sept siete sete", "otto eight acht huit ocho oito", "nove nine neun neuf nueve", "dieci ten zehn dix diez dez", "undici eleven elf onze once", "dodici twelve zwolf douze doce doze",
                                        "tredici thirteen dreizehn treize trece treze", "quattordici fourteen vierzehn quatorze catorce catorze", "quindici fifteen funfzehn quinze quince"), 1) for p in pp.split()}
_NUMERI |= {"venti": 20, "twenty": 20, "zwanzig": 20, "vingt": 20, "veinte": 20, "vinte": 20, "trenta": 30, "thirty": 30, "dreissig": 30, "trente": 30, "treinta": 30, "trinta": 30}
_ORDINALI = {p: n for n, p in enumerate("primo secondo terzo quarto quinto sesto settimo ottavo nono decimo undicesimo dodicesimo tredicesimo quattordicesimo quindicesimo sedicesimo diciassettesimo diciottesimo diciannovesimo ventesimo "
                                       "ventunesimo ventiduesimo ventitreesimo ventiquattresimo venticinquesimo ventiseiesimo ventisettesimo ventottesimo ventinovesimo trentesimo".split(), 1)}
_ORDINALI |= {p[:-1] + "a": n for p, n in _ORDINALI.items()} | {p: n for n, p in enumerate("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth".split(), 1)}
_N = r"(?:\d{1,4}|" + "|".join(sorted(_NUMERI, key=len, reverse=True)) + r")"
_TEMPO = {"giorno": r"giorn[oi]|days?|tag(?:e[nrs]?)?|jours?|dias?", "notte": r"nott[ei]|nights?|nachte?n?|nuits?|noches?|noites?", "settimana": r"settiman[ae]|weeks?|wochen?|semaines?|semanas?",
          "mese": r"mes[ei]|months?|monat(?:e[ns]?|s)?|mois|mes(?:es)?", "anno": r"ann[oi]|years?|jahr(?:e[ns]?|s)?|ans?|anos?", "ora": r"or[ae]|hours?|stunden?|heures?|horas?"}
_COSE = {**_TEMPO, "persona": r"person[ae]|adult[oi]|ospit[ei]|people|persons?|adults?|guests?|personen|erwachsene[nr]?|personnes?|adultes?|personas?|adultos?|pessoas?",
         "viaggio": r"viagg[io]|tratt[ae]|cors[ae]|trips?|rides?|fahrt(?:en)?|trajets?|viajes?|trayectos?|viage(?:m|ns)|trajetos?", "km": r"km|chilometr[oi]|kilomet(?:er|re)s?|kilometern?|kilometros?|quilometros?"}
_AL_ = {"giorno": "al giorno", "notte": "a notte", "settimana": "a settimana", "mese": "al mese", "anno": "all'anno", "ora": "all'ora", "persona": "a persona", "viaggio": "a viaggio", "km": "al km"}
_PIU = {"giorno": "giorni", "notte": "notti", "settimana": "settimane", "mese": "mesi", "anno": "anni", "ora": "ore", "persona": "persone", "viaggio": "viaggi", "km": "km"}
# «tra due giorni», «entro tre giorni», «due giorni fa»: quando, non per quanto
_QUANDO_PRIMA = re.compile(r"\b(?:tra|fra|entro|ogni|within|every|in|vor|binnen|dans|d'ici|dentro de|cada|hace|ha|alle|tous les|toutes les|da|dopo|prima di|after|depuis|seit)\s(?:circa\s|almeno\s)?$")
_QUANDO_DOPO = re.compile(r"^\s(?:fa|ago|prima|dopo|scorsi|scorse|passati|before|after|earlier|later|vorher|spater|plus tard|avant|antes|despues|depois|atras)\b")
_IN_TANTI = re.compile(rf"\b(?:(?:siamo|saremo|eravamo|partiamo|andiamo|veniamo|viaggiamo|noi)\s(?:in\s)?|in\s|per\s|we are\s|there are\s|for\s|zu\s|wir sind\s|on est\s|nous sommes\s|a\s|pour\s|somos\s|para\s|em\s)(?P<n>{_N})(?:\sof us|\s?personen)?"
                       r"(?=\s*(?:[,.;:!?)]|$)|\s(?:e|ed|con|dal|dalla|dall|al|a|ma|per|che|and|with|from|to|und|mit|von|fur|et|avec|pour|du|y|del|por|para|com|do|o|or|oppure)\b)")
_IO_E = re.compile(r"\b(?:io (?:e|ed) (?:mi[ao]|il mio|la mia|un|una|[a-z]{3,})\b|(?:my|mein[e]?|ma|mon|mi|minha|meu) \w{2,12} (?:and|und|et|y|e) (?:i|me|ich|moi|yo|eu)\b|in coppia\b|coppia\b|as a couple\b|zu zweit\b|en couple\b|en pareja\b|em casal\b)")
_BAMBINI = re.compile(r"\b(?:bambin\w+|bimb\w+|figli\w*|neonat\w+|ragazz[oi] di \d|children|child|kids?|bab(?:y|ies)|kind(?:er)?|enfants?|bebes?|nin[oa]s?|criancas?|filhos?|hijos?)\b")
_ANDATA = re.compile(r"\b(?:andata (?:e|ed|\+|/) ?ritorno|a/r|round[- ]trip|there and back|both ways|return (?:trip|ticket)|hin[- ](?:und|&)[- ](?:zuruck|ruck\w*)|aller[- /]retour|ida y vuelta|ida e volta)\b|(?<=\s)a/r\b")
_COSTO = re.compile(r"\bquant[oaie]\b|\btotal\w*|\bin tutto\b|\bcomplessiv\w*|\bspen[ds]\w*|\bspes[ae]\b|\bcost[aoi]\w*|\bprezz\w*|\bconvien\w*|\bconvenient\w*|\beconom\w*|\bmeno car\w*|\bpag\w+|\bhow much\b|\bcheap\w*|\bprices?\b|\bcosts?\b|\bspend\w*|\bpay\b|"
                    r"\bwie ?viel\w*|\bgunstig\w*|\bbillig\w*|\bpreis\w*|\bkost\w*|\binsgesamt\b|\bcombien\b|\bmoins cher\w*|\bprix\b|\bcout\w*|\bcuanto\w*|\bbarat\w*|\bprecio\w*|\bcuest\w*|\bpreco\w*|\bcust\w*")
_SOLDI = re.compile(r"(?:(?P<p>€|\$|£|\b(?:eur|usd|chf|gbp)\b) ?(?P<a>\d{1,3}(?:[.\u202f ]\d{3})*(?:,\d{1,2})?|\d+(?:[.,]\d{1,2})?)(?![\d.,]*\d)|(?<![\d.,])(?P<b>\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,7}(?:[.,]\d{1,2})?) ?(?P<s>€|\$|£|\b(?:euro|eur|usd|chf|gbp)\b))", _I)
_AL = {"giorno": r"al (?:giorno|di)\b|a giornata\b|(?:/|per|ogni|ciascun) ?(?:ogni )?(?:giorno|gg?\b)|giornalier\w+|(?:per|a|each|/) ?day\b|daily\b|(?:pro|je|/) ?tag\b|(?:par|/) ?jour\b|al dia\b|(?:por|ao|/) ?dia\b",
       "notte": r"(?:a|per|la|/|ogni|per ogni) ?notte\b|(?:per|a|each|/) ?night\b|(?:pro|je|/) ?nacht\b|(?:par|la|/) ?nuit\b|(?:por|la|/) ?noche\b|(?:por|a|/) ?noite\b",
       "settimana": r"(?:a|alla|per|la|/|ogni|per ogni) ?settimana\b|settimanal\w+|(?:per|a|each|/) ?week\b|weekly\b|(?:pro|je|/) ?woche\b|(?:par|la|/) ?semaine\b|(?:por|a la|la|a|/) ?semana\b",
       "mese": r"(?:al|per|/|ogni|per ogni) ?mese\b|mensil\w+|(?:per|a|each|/) ?month\b|monthly\b|(?:pro|je|im|/) ?monat\b|monatlich\w*|(?:par|/) ?mois\b|mensuel\w*|(?:al|por|ao|/) ?mes\b|mensua\w+|mensal\w*",
       "anno": r"(?:all[' ]|per|/|ogni|per ogni) ?anno\b|annu[oaei]l?\w*|(?:per|a|each|/) ?year\b|yearly\b|(?:pro|je|im|/) ?jahr\b|jahrlich\w*|(?:par|l'|/) ?an\b|(?:al|por|ao|/) ?ano\b|anua\w+",
       "ora": r"(?:all[' ]|l'|per|/|ogni|per ogni) ?ora\b|orari[oa]\b|(?:per|an|each|/) ?hour\b|hourly\b|(?:pro|je|/) ?stunde\b|(?:par|l'|/) ?heure\b|(?:por|la|a|/) ?hora\b",
       "persona": r"(?:a|per|/|ogni|per ogni|ciascuna) ?(?:persona|testa|ospite|adulto)\b|(?:per|a|each|/) ?(?:person|guest|head|adult)\b|(?:pro|je|/) ?(?:person|kopf|gast)\b|(?:par|/) ?(?:personne|tete|adulte)\b|(?:por|/) ?(?:persona|pessoa|cabeza|cabeca|adulto)\b",
       "viaggio": r"(?:a|per|/|ogni|per ogni) ?(?:viaggio|tratta|corsa)\b|(?:per|a|each|/) ?(?:trip|ride|way|journey)\b|(?:pro|je|/) ?(?:fahrt|strecke)\b|(?:par|/) ?trajet\b|(?:por|/) ?(?:viaje|trayecto|viagem|trajeto)\b",
       "km": r"(?:al|a|per|/|ogni|per ogni) ?(?:km|chilometro)\b|(?:per|a|/) ?(?:km|kilomet(?:er|re))\b|(?:pro|je|/) ?(?:km|kilometer)\b|(?:par|/) ?(?:km|kilometre)\b|(?:por|al|/) ?(?:km|kilometro|quilometro)\b"}
_AL = {k: re.compile(v) for k, v in _AL.items()}
_UNA_VOLTA = re.compile(r"\buna tantum\b|\buna (?:sola )?volta\b|\bforfait\w*|\bfiss[oaie]\b|\bone[- ]?(?:off|time)\b|\bonce\b|\bflat\b|\beinmal\w*|\bpauschal\w*|\bune (?:seule )?fois\b|\buna sola vez\b|\bunica vez\b|\bpor (?:soggiorno|estancia|estadia)\b|\b(?:a|per|pro|par) (?:soggiorno|stay|aufenthalt|sejour)\b")
_A_SCELTA = re.compile(r"\bse (?:l[oaie] |vi |ti |si )?(?:vuoi|volete|vuole|serv\w+|desider\w+|quiser|desejar|preferi\w+)\b|\bfacoltativ\w+|\bopzional\w*|\ba scelta\b|\b(?:a|su) richiesta\b|\boptional\w*|\bif (?:you )?(?:want|like|need|required)\w*|\bon request\b|\bauf wunsch\b|\bwahlweise\b|"
                       r"\ben option\b|\bfacultati\w+|\bopciona\w+|\bsi (?:lo |la )?(?:quier\w+|dese\w+)\b")
_GRATIS = re.compile(r"\bgratis\b|\bgratuit\w*|\bcompres[oaie]\b|\binclus[oaie]\b|\bfree\b|\bincluded\b|\bkostenlos\w*|\binklusive\b|\binbegriffen\b|\bcompris\w*|\boffert\w*\b|\bincluid\w+|\binclui\w*")
_T = "|".join(f"(?P<{k}>{v})" for k, v in _TEMPO.items())
_IN_PIU = re.compile(rf"\b(?:(?:{_T})\s(?:in piu|aggiuntiv\w+|supplementar\w+|ulterior\w+|success?iv\w+|extra|supplementaires?|adicional\w*|suivant\w*)\b|(?:additional|extra|further|weitere[rn]?|zusatzliche[rn]?|autre)\s(?P<dopo>[a-z]{{3,10}}))")
_DAL = re.compile(rf"\b(?:dal|dalla|dall'|oltre il|oltre la|from the|ab dem|ab der|a partir d[eu]l?|desde (?:el|la)|dopo il|dopo la|after the)\s(?P<n>\d{{1,3}}(?:[°ºª^.]|st|nd|rd|th|esim[oa]|e|er)?|{'|'.join(_ORDINALI)})\s(?:{_T})\b")
_FASCIA = re.compile(rf"\b(?:da|from|von|de)?\s?(?P<da>\d{{1,3}})\s?(?:a|-|–|to|bis|à)\s?(?P<a>\d{{1,3}})\s(?:{_T})\b")
_BLOCCO = re.compile(rf"\b(?:(?:primi|prime|first|ersten?|premier(?:e?s)?|primer[oa]s|primeir[oa]s|fino a|up to|bis zu|jusqu'a|hasta|ate|pacchetto|package|paket|forfait)\s)?(?:da\s|di\s|de\s|of\s)?(?P<n>{_N})\s(?:{_T})\b")
_SETTIMANA_INTERA = re.compile(r"\b(?:settimana (?:intera|completa)|(?:whole|full) week|ganze woche|semaine (?:entiere|complete)|semana (?:entera|completa|inteira))\b")
# voci che non si sommano e basta: una cauzione torna indietro, uno sconto si toglie, un supplemento vale solo qualche volta
_NON_SI_SOMMA = re.compile(r"\b(?:cauzion\w*|deposit\w*|caparra|acconto|anticipo|penal[ei]|mult[ae]|scont\w*|risparmi\w*|rimbors\w*|supplement\w*|festiv\w*|weekend|sabat[oi]|domenic\w*|ridott[oaie]|under|over|anzian\w*|student\w*|soci[oe]?|convenzion\w*|da|minim[oa]|massim[oa]|oppure|"
                           r"discount\w*|refund\w*|fine|penalty|members?|seniors?|surcharge|holidays?|from|kaution|rabatt\w*|ermassigt\w*|zuschlag|ab|caution|remise|reduit\w*|partir|fianza|descuento\w*|reducid\w*|desconto\w*|desde)\b")
MASSIMO_VOCI, MASSIMO_POSTI = 12, 24


_DA = re.compile(r"(?i)\b(?:a partire )?(?:da|from|ab|desde|dès|à partir de) (?:€ ?)?\d")   # «da 7,00 € al giorno»


class Voce(NamedTuple):
    nome: str           # «Navetta»
    prezzo: float
    unita: tuple        # ("persona", "viaggio"); () = non lo dice
    genere: str         # "", "scelta", "una volta", "blocco", "oltre", "dal", "fascia"
    n: int = 0          # i giorni del blocco, o da quale giorno vale
    m: int = 0          # la fine della fascia
    base: str = ""      # l'unita' di blocco, oltre, dal, fascia


def _piano(x) -> str:
    return pc_pagina.piano(str(x or "")).replace("’", "'").replace("ß", "ss")


def _quanto(parola: str) -> int:
    return int(parola) if parola.isdigit() else _NUMERI.get(parola, 0)


def _quale(m: re.Match) -> str:
    return next((k for k in _TEMPO if m.groupdict().get(k)), "")


def quantita(chiesto) -> dict[str, int]:
    """«In due, nove giorni, andata e ritorno» -> {"persona": 2, "giorno": 9, "viaggio": 2}. Una quantita' detta in due modi diversi non si sa: resta fuori."""
    t = " ".join(_piano(str(chiesto or "")[:4000]).split())
    viste: dict[str, set[int]] = {}
    for che, forme in _COSE.items():
        for m in re.finditer(rf"(?<![\w.,/]){_N}\s(?:{forme})\b", t):
            if _QUANDO_PRIMA.search(t[max(0, m.start() - 24):m.start()]) and not re.match(r"una? (?:anno|mese|settimana)$", m[0]) or _QUANDO_DOPO.search(t[m.end():m.end() + 16]):
                continue
            prima = m[0].split()[0]
            if prima in ("a", "an", "un", "una", "uno", "ein", "eine", "einen", "une", "uma", "one") and che not in ("settimana", "mese", "anno"):   # «per una persona», «un giorno»: di solito non e' una quantita'
                continue
            viste.setdefault(che, set()).add(_quanto(prima))
    if _BAMBINI.search(t):
        viste.pop("persona", None)
    elif "persona" not in viste:
        if m := next((m for m in _IN_TANTI.finditer(t) if 1 < _quanto(m["n"]) <= 60), None):
            viste["persona"] = {_quanto(m["n"])}
        elif _IO_E.search(t):
            viste["persona"] = {2}
    if _ANDATA.search(t):
        viste["viaggio"] = {2}
    fuori = {k: next(iter(v)) for k, v in viste.items() if len(v) == 1 and next(iter(v)) > 0}
    if s := fuori.get("settimana"):
        fuori.setdefault("giorno", s * 7) if "notte" not in fuori else None
        fuori.setdefault("notte", s * 7) if "giorno" not in viste else None
    if a := fuori.get("anno"):
        fuori.setdefault("mese", a * 12)
    if "giorno" not in viste and "notte" in fuori:   # la colazione, il parcheggio dell'albergo: uno per ogni notte
        fuori.setdefault("giorno", fuori["notte"])
    return fuori


def voci(righe) -> list[Voce]:
    """I prezzi di una pagina o di un documento, ognuno con la sua unita': «Navetta | 5,00 € a persona per ogni viaggio»."""
    fuori: list[Voce] = []
    for riga in list(righe)[:400]:
        for pezzo in re.split(r"\n", str(riga)[:600]):
            soldi = list(_SOLDI.finditer(pezzo))[:6]
            for i, m in enumerate(soldi):
                prima = pezzo[soldi[i - 1].end() if i else 0:m.start()]
                dopo = pezzo[m.end():soldi[i + 1].start() if i + 1 < len(soldi) else len(pezzo)][:80]
                nome = " ".join(re.sub(r"^[\s|·•;,.)\-–:]+|[\s|·•(:\-–]+$", "", prima if i == 0 else re.split(r"[|;,.]\s|\be\s|\bpiù\s", prima)[-1]).split())[-90:]
                if i:   # «80 € a notte, pulizie 45 €»: l'unita' di prima sta fra i due prezzi, e il nome del secondo subito prima di lui
                    nome = re.sub(r"^(?:a|al|alla|per|ogni)\s\w+\s*", "", nome).strip() or nome
                taglio = re.search(r"[|;]|,\s|\.\s", dopo)
                fuori.append(_voce(nome, conti_giusti.numero(m["a"] or m["b"]), _piano(dopo[:taglio.start()] if taglio else dopo)))
                if len(fuori) >= 60:
                    return fuori
    return fuori


def _voce(nome: str, prezzo: float, dopo: str) -> Voce:
    n, insieme = _piano(nome), ""
    insieme = f"{n} | {dopo}"
    unita = tuple(k for k, r in _AL.items() if r.search(insieme))
    if not unita and (m := re.search(rf"^(?:(?:prezzo|costo|tariffa|quota|price|preis|prix|precio|preco)\s(?:per\s|di\s|for\s)?)?(?:1|un|una|one|ein|eine|une|uma|singol[oa]|ogni)\s(?:{_T})\s*$|^(?:prezzo\s)?(?:{_T.replace('?P<', '?P<z')})$", n)):   # «Un giorno | 7,00 €»
        unita = (next(k.removeprefix("z") for k, v in m.groupdict().items() if v),)
    nudo = nome[:90]
    if _A_SCELTA.search(insieme):
        return Voce(nudo, prezzo, unita, "scelta")
    if m := _DAL.search(insieme):
        da = _ORDINALI.get(m["n"]) or int(re.match(r"\d+", m["n"])[0])
        return Voce(nudo, prezzo, unita, "dal", da + (1 if re.match(r"(?:dopo|oltre|after)", m[0]) else 0), 0, _quale(m))
    if (m := _IN_PIU.search(insieme)) and not re.search(r"\bin piu (?:al|a|per|ogni)\b", dopo):
        quale = _quale(m) or next((k for k, r in _TEMPO.items() if re.fullmatch(r, m["dopo"] or "")), "")
        if quale:
            return Voce(nudo, prezzo, tuple(u for u in unita if u not in _TEMPO), "oltre", 0, 0, quale)   # «ogni giorno in più dopo la settimana»: la settimana non e' la sua unita'
    if m := _FASCIA.search(n):
        return Voce(nudo, prezzo, unita, "fascia", int(m["da"]), int(m["a"]), _quale(m))
    if not set(unita) & set(_TEMPO) and (m := _BLOCCO.search(n)) and _quanto(m["n"]) > 1:
        return Voce(nudo, prezzo, unita, "blocco", _quanto(m["n"]), 0, _quale(m))
    if not set(unita) & set(_TEMPO) and _SETTIMANA_INTERA.search(n):
        return Voce(nudo, prezzo, unita, "blocco", 7, 0, "giorno")
    if _UNA_VOLTA.search(insieme):
        return Voce(nudo, prezzo, tuple(u for u in unita if u == "persona"), "una volta")
    return Voce(nudo, prezzo, unita, "")


def _euro(x: float) -> str:
    intero, dec = f"{x:,.2f}".split(".")
    return intero.replace(",", ".") + "," + dec + " €"


def _per(prezzo: float, unita, q: dict, tempo: int | None = None, base: str = "") -> tuple[float | None, str]:
    """Il prodotto e come si scrive: (20.0, «5,00 € × 2 persone × 2 viaggi = 20,00 €»). None = una quantita' non l'ha detta."""
    fattori, manca = [], ""
    for u in unita:
        if u == base and tempo is not None:
            continue
        if u in q:
            fattori.append((q[u], _PIU[u] if q[u] != 1 else u))
        else:
            manca = u
    if tempo is not None:
        fattori.append((tempo, _PIU[base] if tempo != 1 else base))
    if manca:
        return None, f"{_euro(prezzo)} {_AL_[manca]}, e quant{'e' if manca in ('persona', 'notte', 'settimana', 'ora') else 'i'} {_PIU[manca]} non l'ha detto"
    if not fattori or all(n == 1 for n, _c in fattori):
        return prezzo, _euro(prezzo)
    fa = prezzo
    for n, _c in fattori:
        fa *= n
    return round(fa, 2), f"{_euro(prezzo)} × " + " × ".join(f"{n} {c}" for n, c in fattori) + f" = {_euro(round(fa, 2))}"


def conta(v: Voce, q: dict, tutte: list[Voce]) -> tuple[float | None, str]:
    """Quanto fa quella voce con le quantita' dell'utente, e come si dice. None = non si sa, o non lo riguarda."""
    nome = f"{v.nome}: " if v.nome else ""
    if v.genere == "scelta":
        fa, detto = _per(v.prezzo, v.unita, q)
        return fa, f"{nome}{detto} (SOLO se l'utente lo vuole)"
    if v.genere == "una volta":
        fa, detto = _per(v.prezzo, v.unita, q)
        return fa, f"{nome}{detto}, una volta sola"
    if v.genere in ("blocco", "oltre", "dal", "fascia"):
        ha = q.get(v.base)
        if ha is None:
            return None, f"{nome}{_euro(v.prezzo)}"
        if v.genere == "blocco":
            if not v.unita or set(v.unita) <= set(q):
                fa, detto = _per(v.prezzo, v.unita, q)
                return fa, f"{nome}{detto} per {v.n} {_PIU[v.base]}" + (f", e ne restano {ha - v.n}" if ha > v.n else "")
            return None, f"{nome}{_euro(v.prezzo)}"
        if v.genere == "oltre":
            blocco = next((b.n for b in tutte if b.genere == "blocco" and b.base == v.base), 0)
            if not blocco:
                return None, f"{nome}{_euro(v.prezzo)}"
            if ha <= blocco:
                return None, f"{nome}non serve, i {_PIU[v.base]} sono {ha}"
            fa, detto = _per(v.prezzo, v.unita, q, ha - blocco, v.base)
            return fa, f"{nome}{detto}"
        if v.genere == "dal":
            if ha < v.n:
                return None, f"{nome}non c'entra, i {_PIU[v.base]} sono {ha}"
            fa, detto = _per(v.prezzo, v.unita or (v.base,), q, ha - v.n + 1, v.base)
            return fa, f"{nome}{detto}, e solo quelli prima al prezzo pieno"
        if not v.n <= ha <= v.m:
            return None, f"{nome}non c'entra, i {_PIU[v.base]} sono {ha}"
        fa, detto = _per(v.prezzo, v.unita, q)
        return fa, f"{nome}{detto}" + ("" if v.unita else f" (non dice se al {v.base} o in tutto)")
    fa, detto = _per(v.prezzo, v.unita, q)
    return fa, f"{nome}{detto}" + ("" if v.unita else " (non dice ogni quanto: guarda se e' una volta sola)")


def _insieme(voci_: list[Voce], q: dict) -> tuple[float, str] | None:
    """«Settimana intera 45 €» + «ogni giorno in piu' 9,50 €»: quanto fanno insieme per i giorni dell'utente."""
    for b in (v for v in voci_ if v.genere == "blocco"):
        ha = q.get(b.base)
        if ha is None or ha <= b.n:
            continue
        for o in (v for v in voci_ if v.genere == "oltre" and v.base == b.base):
            x, y = _per(b.prezzo, b.unita, q)[0], _per(o.prezzo, o.unita, q, ha - b.n, o.base)[0]
            if x is not None and y is not None:
                return round(x + y, 2), f"{b.nome or 'il pacchetto'} + {ha - b.n} {_PIU[b.base] if ha - b.n != 1 else b.base} in più = {_euro(round(x + y, 2))}"
    return None


def totale(vv: list[Voce], q: dict) -> float | None:
    """Quanto viene in tutto, quando non c'e' niente da scegliere: una voce sola che va a tempo (o la strada che costa meno fra il prezzo al giorno e il pacchetto), piu' quelle a persona, a viaggio e una volta sola. None = lo decide l'AI."""
    a_tempo, blocchi, resto = [], False, 0.0
    for v in vv:
        if v.genere == "scelta":
            continue
        if _NON_SI_SOMMA.search(_piano(v.nome)) and v.genere not in ("dal", "oltre"):
            return None
        fa, _detto = conta(v, q, vv)
        if v.genere in ("dal", "fascia"):
            if fa is None and q.get(v.base) is not None:
                continue   # non lo riguarda
            return None
        if v.genere in ("blocco", "oltre"):
            blocchi = True
            if q.get(v.base) is None:
                return None
            continue
        if fa is None or v.genere == "" and not v.unita:
            return None
        if set(v.unita) & set(_TEMPO) and not (set(v.unita) - set(_TEMPO)) or v.genere == "" and set(v.unita) & set(_TEMPO) and not a_tempo:
            a_tempo.append((v, fa))
        else:
            resto += fa
    if blocchi:
        insieme = _insieme(vv, q)
        if not insieme or len(a_tempo) > 1:
            return None
        return round(min([insieme[0], *(fa for _v, fa in a_tempo)]) + resto, 2)
    if len(a_tempo) > 1 and len({(v.unita, _tipo_di_prezzo(v)) for v, _fa in a_tempo}) == 1:
        return None   # «posto scoperto 7 € al giorno», «posto coperto 9 € al giorno»: o l'uno o l'altro
    if any(_tipo_di_prezzo(v) == "posto" for v, _fa in a_tempo[1:]):
        return None
    return round(sum(fa for _v, fa in a_tempo) + resto, 2) if a_tempo or resto else None


def _tipo_di_prezzo(v: Voce) -> str:
    """Il posto dove si sta (una camera, un parcheggio, un noleggio) si sceglie; una tassa o un'assicurazione si aggiungono."""
    return "in piu'" if re.search(r"\b(?:tass[ae]|imposta|assicurazion\w*|pulizi\w*|navett\w*|colazion\w*|lenzuol\w*|biancheria|asciugaman\w*|servizi\w*|commission\w*|tax\w*|fees?|insurance|cleaning|shuttle|breakfast|linen|service|kurtaxe|steuer|versicherung|reinigung|"
                                  r"fruhstuck|taxe|assurance|menage|petit|impuesto|seguro|limpieza|desayuno|imposto|limpeza)\b", _piano(v.nome)) else "posto"


def _righe_di_tabella(righe: list[str]) -> dict[str, list[str]]:
    """«Struttura | A notte | Pulizie» e sotto una riga per ogni casa: i prezzi di ognuna, con la loro intestazione davanti."""
    fuori: dict[str, list[str]] = {}
    testa: list[str] = []
    for r in righe[:400]:
        celle = [c.strip() for c in str(r).split("|")]
        if len(celle) < 3:
            testa = []
        elif not any(_SOLDI.search(c) for c in celle) and all(0 < len(c) <= 60 for c in celle):
            testa = celle
        elif testa and len(testa) == len(celle) and celle[0] and not _SOLDI.search(celle[0]):
            messe = [f"{t} | {c}" for t, c in zip(testa[1:], celle[1:]) if _SOLDI.search(c)]
            if messe:
                fuori.setdefault(celle[0][:80], []).extend(messe)
    return fuori if len(fuori) >= 2 else {}


def _posti(pagine: dict) -> dict[str, list[Voce]]:
    fuori: dict[str, list[Voce]] = {}
    for nome, righe in list((pagine or {}).items())[:MASSIMO_POSTI]:
        per_riga = _righe_di_tabella(list(righe))
        for chi, rr in (per_riga or {str(nome): righe}).items():
            if vv := [v for v in voci(rr) if v.prezzo > 0]:
                fuori[chi] = vv[:MASSIMO_VOCI]
    return dict(list(fuori.items())[:MASSIMO_POSTI])


def _serve(chiesto, q: dict, posti: dict[str, list[Voce]]) -> bool:
    if not q or not posti or not _COSTO.search(_piano(str(chiesto or "")[:4000])):
        return False
    usate = [set(v.unita) | ({v.base} if v.base else set()) for vv in posti.values() for v in vv]
    return any(q.get(u, 1) > 1 for uu in usate for u in uu)


def nota(chiesto, pagine: dict) -> str:
    """I prezzi gia' moltiplicati per quello che ha detto l'utente, pagina per pagina. "" = non serve."""
    q = quantita(chiesto)
    posti = _posti(pagine) if q else {}
    if not _serve(chiesto, q, posti):
        return ""
    righe = []
    for nome, vv in posti.items():
        dette = [d for v in vv for _fa, d in [conta(v, q, vv)]]
        if due := _insieme(vv, q):
            dette.append(due[1])
        fa = totale(vv, q)
        righe.append(f"- {nome}: " + "; ".join(dette) + (f" → IN TUTTO {_euro(fa)}" + (" senza quello che e' a scelta" if any(v.genere == "scelta" for v in vv) else "") if fa is not None else ""))
    detto = ", ".join(f"{n} {_PIU[k] if n != 1 else k}" for k, n in q.items() if any(k in v.unita or k == v.base for vv in posti.values() for v in vv))
    return (f"\n\n(CONTI GIA' FATTI, coi prezzi letti e quello che ha detto l'utente ({detto}). Ogni prezzo ha la sua unita': quello a viaggio o una volta sola non si moltiplica per i giorni.\n" + "\n".join(righe)[:6000]
            + "\nPer ognuno somma soltanto le voci che servono, una sola fra quelle che si escludono, e di' il totale.)")


def aggiungi(stato: dict, chiesto, pagine: dict) -> str:
    """La nota coi conti sotto alle pagine appena lette; i prezzi si tengono per il controllo finale. Le stesse pagine una volta sola."""
    visti, nuove = stato.setdefault("prezzi_letti", {}), {str(n)[:120]: [str(r) for r in list(righe)[:200]] for n, righe in (pagine or {}).items()}
    if not nuove or all(visti.get(n) == r for n, r in nuove.items()) or not (testo := nota(chiesto, nuove)):
        return ""
    visti.update(nuove)
    stato["letti_pc"] = [*(stato.get("letti_pc") or [])[-60:], testo]   # sono numeri che ha davanti, non inventati
    return testo


_PAGINA = re.compile(r"^(?:Browser di Jack, mano|Mano) \d{1,3}: «([^»\n]{0,200})»", re.M)


def della_pagina(stato: dict, nome: str, esito) -> str:
    """Una pagina aperta da sola: gli stessi conti, sui suoi prezzi."""
    if nome not in ("pc_browser_leggi", "pc_browser_clicca", "pc_browser_apri") or not isinstance(esito, str) or "€" not in esito and not re.search(r"(?i)\beur|\$|£|\bchf\b", esito):
        return ""
    from . import estranei, per_ognuno
    righe = per_ognuno._righe_utili(esito[esito.index("Nella pagina si legge"):] if "Nella pagina si legge" in esito else esito if nome == "pc_browser_leggi" else "")
    chi = next((r for r in righe[:4] if 3 <= len(r) <= 80 and not _SOLDI.search(r) and "|" not in r and " " in r), "") or (m[1] if (m := _PAGINA.search(esito)) else "questa pagina")
    if sum(1 for r in righe if _DA.search(r)) >= 2:   # un elenco con «da 7,00 € al giorno»: i prezzi veri stanno nella pagina di ognuno
        return ""
    return aggiungi(stato, estranei.intera(stato), {chi: righe})


def _somme(numeri: list[float]) -> set[float]:
    fuori = {0.0}
    for n in numeri[:9]:
        fuori |= {round(x + n, 2) for x in fuori}
    return fuori - {0.0}


def _ammessi(vv: list[Voce], q: dict) -> set[float]:
    fatti = [fa for v in vv for fa, _d in [conta(v, q, vv)] if fa is not None]
    fatti += [v.prezzo * n for v in vv for u in v.unita if (n := q.get(u))]
    if due := _insieme(vv, q):
        fatti.append(due[0])
    return _somme(fatti) | {round(v.prezzo, 2) for v in vv}


def non_torna(chiesto, pagine: dict, risposta) -> str:
    """Il totale detto per uno di quei posti non viene da nessuna somma dei suoi prezzi: i conti giusti, detti a Jack. "" = torna, o non si puo' dire."""
    q = quantita(chiesto)
    posti = _posti(pagine) if q else {}
    if len(posti) < 1 or not _serve(chiesto, q, posti):
        return ""
    ammessi = {n: _ammessi(vv, q) for n, vv in posti.items()}
    tutti = set().union(*ammessi.values())
    larghi = tutti | {round(abs(a - b), 2) for a in list(tutti)[:120] for b in list(tutti)[:120]} | {round(a / n, 2) for a in tutti for n in q.values() if n}
    chiavi = {n: _chiave(n, posti) for n in posti}
    for riga in str(risposta or "")[:12_000].splitlines():
        piatta = _piano(riga)
        qui = [n for n, c in chiavi.items() if c and c in piatta]
        if len(qui) != 1 or any(fa is None and v.genere == "" for v in posti[qui[0]] for fa, _d in [conta(v, q, posti[qui[0]])]):
            continue
        for m in _SOLDI.finditer(riga):
            detto = round(conti_giusti.numero(m["a"] or m["b"]), 2)
            if detto and not any(abs(detto - x) < 0.02 for x in larghi) and not re.search(r"\b(?:circa|quasi|about|around|etwa|environ|unos)\s*$", _piano(riga[max(0, m.start() - 14):m.start()])):
                dette = "; ".join(d for v in posti[qui[0]] for _fa, d in [conta(v, q, posti[qui[0]])])
                return (f"Per «{qui[0][:60]}» hai scritto {_euro(detto)}, e con i suoi prezzi non viene in nessun modo. Con quello che ha detto l'utente i prezzi fanno: {dette[:900]}. "
                        "Quello che si paga a viaggio o una volta sola non si moltiplica per i giorni. Rifai il totale di ognuno con calcola, sommando solo le voci che servono, e guarda se quello che costa meno resta lo stesso.")
    return ""


def _chiave(nome: str, posti) -> str:
    """Le parole che distinguono un posto dagli altri: di «Parcheggio Cometa», «cometa»."""
    parole = _piano(nome).split()
    altre = [set(_piano(n).split()) for n in posti if n != nome]
    sue = [p for p in parole if len(p) >= 3 and not any(p in a for a in altre)]
    return " ".join(sue[:1]) if sue else _piano(nome) if altre else ""
