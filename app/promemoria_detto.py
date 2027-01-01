"""«Ricordami di chiamare Ada domani alle 9», «svegliami alle 6 e mezza», «che promemoria ho?»: lo fa il programma, al giorno e all'ora detti (1/1/2027).

Un'AI veloce ogni tanto sbaglia il giorno, e un promemoria al giorno sbagliato non serve. Qui si agisce solo se giorno e ora sono scritti e uno solo e' il modo di leggerli: «la riunione di
domani alle 15» (avvisare quando?), «alle 5» (di mattina?), «lunedì» senza un'ora restano all'AI, che puo' chiedere.

Il caso piu' semplice («ricordami domani alle 9 di chiamare Ada») lo prende prima subito.promemoria; da qui passano le sveglie, «fra due ore», «ogni lunedì», l'elenco e il togliere."""
from __future__ import annotations

import calendar
import re
from datetime import date, datetime, timedelta

from . import tempo

_N = tempo._N
_MESI = tempo.MESI
_GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
_PREGO = r"(?:(?:ciao|ehi|hey|ok|allora|senti|jack|per favore|puoi|potresti|mi puoi|riesci a|vorrei che|devi) ?,? ?){0,3}"
_CHIEDE = re.compile(rf"(?i)\A{_PREGO}(?:(?P<sveglia>svegliami|sveglia(?= (?:alle|ore|domani|per|tra|fra|all'))|(?:metti|mettimi|imposta|impostami|punta|puntami|fissa|crea|attiva)(?: (?:la|una))? sveglia)|ricordami|ricordarmi|mi ricordi|avvisami|promemoria|(?:metti|mettimi|imposta|impostami|crea|creami|fissa|aggiungi|segna|segnami|fammi|salva)(?: (?:un|il))? (?:promemoria|memo))\b ?[:,]? ?")
_PARTE = r"di mattina|del mattino|della mattina|di sera|della sera|di notte|del pomeriggio|di pomeriggio"
_ORA = re.compile(rf"(?i)(?<![\wà-ÿ])(?:alle(?: ore)?|all'|(?:a )?ore|a(?= mezz)|(?<=domani )(?=\d{{1,2}}[:.][0-5]\d)|(?<=oggi )(?=\d{{1,2}}[:.][0-5]\d)) ?(?:(?P<mezzo>mezzogiorno|mezzanotte)|(?P<h>{_N})(?:[:.](?P<m>[0-5]\d))?)(?P<f> e (?:mezz[ao]|un quarto|tre quarti|(?:{_N})(?! [a-zà-ÿ]*(?:or[ae]|minut|giorn))))?(?P<meno> meno (?:un quarto|{_N}))?(?: in punto)?(?: (?P<parte>{_PARTE}))?(?![\wà-ÿ:.]\w|[\wà-ÿ])")
_FRA = re.compile(rf"(?i)(?<![\wà-ÿ])(?:tra|fra) (?:(?P<mezz>mezz'?ora|mezzora|mezz'oretta)|(?P<quarti>un quarto d'ora|tre quarti d'ora)|(?P<n>un'|{_N}) ?(?P<u>or[ae]|minut[oi]|min|giorn[oi]|settiman[ae])(?P<e> e (?:mezz[ao]|un quarto|(?P<n2>{_N}) minuti))?)(?![\wà-ÿ])")
_GIORNO = re.compile(rf"(?i)(?<![\wà-ÿ])(?:(?P<vicino>oggi|stasera|stamattina|oggi pomeriggio|domani mattina|domani pomeriggio|domani sera|domattina|domani|dopodomani(?: mattina| pomeriggio| sera)?)|(?P<ogni>ogni (?:giorno|mattina|sera|pomeriggio|giorno feriale|{'|'.join(_GIORNI)})|tutti i giorni(?: feriali| lavorativi)?|tutte le (?:mattine|sere)|dal lunedì al venerdì|tutti i (?:lunedì|martedì|mercoledì|giovedì|venerdì|sabati)|tutte le domeniche|ogni (?:mese il|(?=\d{{1,2}} del mese)) ?(?P<dm>\d{{1,2}})(?: del mese)?)"
                     rf"|(?:(?:il|l'|lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica) ?)(?P<g>\d{{1,2}}|{_N}|primo|1°) (?P<mese>{'|'.join(_MESI)})(?: (?:del )?(?P<a>20\d\d))?|(?:il ?)(?P<g2>\d{{1,2}})[/.-](?P<m2>\d{{1,2}})(?:[/.-](?P<a2>20\d\d))?|(?P<sett>{'|'.join(_GIORNI)})(?: prossimo)?(?: (?P<sp>mattina|pomeriggio|sera))?)(?![\wà-ÿ/])")
# Prima del giorno o dell'ora: allora non e' quando avvisare, e' quando succede la cosa.
_E_DELLA_COSA = re.compile(r"(?i)\b(?:di|del|dello|della|dell'|delle|entro|prima|dopo|fino|fino a|per|da|dal|dalla|dalle|verso|circa|che|ho|c'è|parte|arriva|inizia|comincia)\s*\Z")
_NO = re.compile(r"(?i)\?|\bchiam(?:ami|armi)\b|\b(?:un'ora|ore|minuti|giorn[oi]|settimana|poco) prima\b|\bprima (?:di|che|del)\b|\bse\b|…|\b(?:oppure|o alle|o domani|non ricordo|circa|verso le|più o meno)\b|\b(?:cosa|come|quando|quanto|perché|dove|chi) (?:abbiamo|avevo|avevamo|ho|si|è|mi|ti)\b"
                 r"|[,;.] ?(?:poi|inoltre)\b|\b(?:e|ed|poi|anche) (?:poi )?(?:scriv[ie]|manda|dimmi|fammi|cerca|trova|prenota|calcola|ricordami|metti|aggiungi|apri|leggi|rispondi|mostrami|crea|avvisami|svegliami|salva|spiega\w*|prepara(?:mi)?)\b")
_ATTIVITA = re.compile(r"(?i)\A(?:(?:di )?(?:fammi|mandami|dimmi|leggimi|controlla(?:mi)?|cerca(?:mi)?|preparami)|(?:quando|se|appena|che cosa|cosa)\b)")


def _num(x: str) -> int:
    x = x.lower()
    return 1 if x in ("primo", "1°") else int(tempo._numero(x))


def _a_che_ora(m: re.Match) -> tuple[int, int, bool] | None:
    """(ore, minuti, sicura). Sicura = non puo' essere quella dopo dodici ore."""
    parte = (m["parte"] or "").lower()
    if m["mezzo"]:
        h, mm = (12, 0) if m["mezzo"].lower() == "mezzogiorno" else (0, 0)
        sicura = True
    else:
        h, mm = _num(m["h"]), int(m["m"] or 0)
        sicura = h > 12 or h == 0 or bool(parte)
        if h > 24 or h == 24 and mm:
            return None
    f = (m["f"] or "").lower().removeprefix(" e ")
    if f:
        mm = 30 if f.startswith("mezz") else 15 if f == "un quarto" else 45 if f == "tre quarti" else _num(f)
    if meno := (m["meno"] or "").lower().removeprefix(" meno "):
        mm -= 15 if meno == "un quarto" else _num(meno)
    if not -59 <= mm <= 59 or (m["m"] and (f or meno)):
        return None
    if ("sera" in parte or "pomeriggio" in parte) and h < 12:
        h += 12
    if "notte" in parte and 9 <= h < 12:
        h += 12
    tot = (h * 60 + mm) % 1440
    return tot // 60, tot % 60, sicura


def chiesto(testo, adesso: datetime) -> dict | None:
    """{"quando": datetime, "testo", "ripeti", "sveglia"} o None (non e' un promemoria, o non e' chiaro quando)."""
    if not isinstance(testo, str) or not 10 <= len(testo) <= 200 or "\n" in testo.strip():
        return None
    t = " ".join(testo.replace("’", "'").split()).rstrip(" .!")
    t = re.sub(r"(?i),? (?:per favore|grazie|per piacere)\Z", "", t)
    domanda = t.endswith("?")
    t = t.rstrip(" ?")
    if not (c := _CHIEDE.match(t)):   # «domani alle 9 ricordami di chiamare Ada»: prima il quando
        dentro = re.search(r"(?i)[ ,]((?:ricordami|svegliami|avvisami|mi ricordi)\b.*)\Z", t)
        prima = t[:dentro.start()].strip(" ,") if dentro else ""
        if not prima or len(prima) > 60 or re.sub(r"[ ,]", "", _ORA.sub("", _GIORNO.sub("", _FRA.sub("", prima)))):
            return None
        t = f"{dentro[1]} {prima}"
        c = _CHIEDE.match(t)
    if not c or _NO.search(t) or domanda and not re.match(r"(?i)\W*(?:\w+,? ){0,2}?(?:mi ricordi|puoi|potresti|mi puoi|riesci)\b", t):
        return None
    resto, sveglia = t[c.end():], bool(c["sveglia"])
    fra, ore, giorni = list(_FRA.finditer(resto)), list(_ORA.finditer(resto)), list(_GIORNO.finditer(resto))
    if len(fra) > 1 or len(ore) > 1 or len(giorni) > 1:
        return None
    presi = fra + ore + giorni
    for m in presi:
        prima = resto[:m.start()]
        if _E_DELLA_COSA.search(prima) and not (sveglia or re.fullmatch(r"(?i)\s*per(?: le)?\s*", prima)):
            return None
    ripeti, parte, giorno, quando = "", "", None, None
    if fra:
        f = fra[0]
        if f["mezz"] or f["quarti"] or f["u"][:3].lower() in ("ora", "ore", "min"):
            if ore or giorni:
                return None
            n = 30 if f["mezz"] else (15 if f["quarti"].lower().startswith("un ") else 45) if f["quarti"] else float(tempo._numero(f["n"].lower())) * (60 if f["u"].lower().startswith("or") else 1)
            if e := (f["e"] or "").lower():
                if not f["u"].lower().startswith("or"):
                    return None
                n += 30 if "mezz" in e else 15 if "quarto" in e else _num(f["n2"])
            if not 1 <= n <= 60 * 24 * 31:
                return None
            quando = (adesso + timedelta(minutes=n)).replace(microsecond=0)
        else:
            if giorni or f["e"]:
                return None
            giorno = adesso.date() + timedelta(days=_num(f["n"]) * (7 if f["u"].lower().startswith("sett") else 1))
    if quando is None:
        if not ore or not (o := _a_che_ora(ore[0])):
            return None
        h, mm, sicura = o
        if giorni:
            g = giorni[0]
            vicino, ogni = (g["vicino"] or "").lower(), (g["ogni"] or "").lower()
            parte = next((p for p in ("mattin", "pomeriggio", "sera") if p in vicino + ogni + (g["sp"] or "").lower()), "")
            try:
                if vicino:
                    giorno = adesso.date() + timedelta(days=2 if "dopodomani" in vicino else 1 if "doma" in vicino else 0)
                elif g["sett"]:
                    giorno = adesso.date() + timedelta(days=(_GIORNI.index(g["sett"].lower()) - adesso.weekday()) % 7 or 7)
                elif g["g"] or g["g2"]:
                    mese = _MESI.index(g["mese"].lower()) + 1 if g["g"] else int(g["m2"])
                    anno = int(g["a"] or g["a2"] or adesso.year)
                    giorno = date(anno, mese, _num(g["g"]) if g["g"] else int(g["g2"]))
                    if giorno < adesso.date():
                        if g["a"] or g["a2"]:
                            return None
                        giorno = date(anno + 1, mese, giorno.day)
                else:
                    ripeti = "mese" if g["dm"] else "lavorativi" if re.search(r"ferial|lavorativ|al venerdì", ogni) else "settimana" if any(x[:5] in ogni for x in _GIORNI) else "giorno"
            except ValueError:   # il 31 febbraio
                return None
        if parte == "mattin" and h > 12 or parte in ("sera", "pomeriggio") and 0 < h < 12 and ore[0]["parte"] and "mattin" in ore[0]["parte"].lower():
            return None
        if parte in ("sera", "pomeriggio") and 1 <= h < 12:
            h, sicura = h + 12, True
        sicura = sicura or parte == "mattin" or sveglia and 3 <= h <= 11
        ora = lambda g: datetime(g.year, g.month, g.day, h, mm, tzinfo=adesso.tzinfo)   # noqa: E731
        if ripeti:
            if not sicura and not 7 <= h <= 12:
                return None
            if ripeti == "mese":
                n = int(giorni[0]["dm"])
                if not 1 <= n <= 28:
                    return None
                giorno = adesso.date().replace(day=n)
                if ora(giorno) <= adesso:
                    giorno = (giorno.replace(day=1) + timedelta(days=calendar.monthrange(giorno.year, giorno.month)[1])).replace(day=n)
            else:
                giorno = adesso.date()
                while ora(giorno) <= adesso or ripeti == "lavorativi" and giorno.weekday() > 4 or ripeti == "settimana" and not _GIORNI[giorno.weekday()][:5] in giorni[0]["ogni"].lower():
                    giorno += timedelta(days=1)
        elif giorno is None:
            giorno = adesso.date()
            if ora(giorno) <= adesso:
                if not sicura:   # «alle 8», detto alle nove di mattina: stasera o domani?
                    return None
                giorno += timedelta(days=1)
            elif not sicura and h < 7:
                return None
        elif not sicura and not 7 <= h <= 12:
            return None
        quando = ora(giorno)
        if quando <= adesso:
            return None
    cosa = resto
    for m in sorted(presi, key=lambda m: -m.start()):
        cosa = cosa[:m.start()] + " " + cosa[m.end():]
    cosa = re.sub(r"\s+", " ", cosa).strip(" ,.:;")
    cosa = re.sub(r"(?i)\A(?:di|d'|per|con scritto|che dice|della?|che devo|:)\s+", "", re.sub(r"(?i)\A(?:per le|per)\Z", "", cosa)).strip(" ,.:;")
    if sveglia:
        if cosa and not re.fullmatch(r"(?i)[\wà-ÿ' ]{3,60}", cosa):
            return None
    elif len(cosa) < 3 or re.fullmatch(r"(?i)[a-zà-ÿ]+(?:l[oaie]|ne)|pagare|prendere|portare|chiamare|comprare|fare|finire|telefonare|controllare", cosa) or _ATTIVITA.match(cosa) or re.search(r"(?i)\b(?:tra|fra|ogni|alle|dalle|domani|stasera|oggi|entro)\b|\d{1,2}[:.]\d\d|\b(?:di|per|a|e|il|la|del|della|con|che)\Z", cosa):   # e' rimasto un altro «quando», o una frase a meta'
        return None
    if re.search(r"(?i)\b(?:compleanno|onomastico|anniversario)\b", cosa) and giorni and not ripeti:   # ogni anno, o il giorno prima? lo chiede l'AI
        return None
    return {"quando": quando, "testo": cosa[:1].upper() + cosa[1:] if cosa else "Sveglia", "ripeti": ripeti, "sveglia": sveglia}


def _giorno_detto(quando: datetime, adesso: datetime) -> str:
    n = (quando.date() - adesso.date()).days
    vicino = {0: "oggi", 1: "domani", 2: "dopodomani"}.get(n, "")
    data = f"{_GIORNI[quando.weekday()]} {quando.day} {_MESI[quando.month - 1]}" + (f" {quando.year}" if quando.year != adesso.year else "")
    return vicino if n == 0 else f"{vicino}, {data}," if vicino else data


_OGNI = {"giorno": "ogni giorno", "lavorativi": "dal lunedì al venerdì", "mese": "ogni mese"}


def da_creare(testo, adesso: datetime) -> dict | None:
    """Gli argomenti di crea_promemoria (subito.da_segnare). Le chiavi con «_» servono a dirlo."""
    from . import quotidiano
    if not (p := chiesto(testo, adesso)):
        return None
    quando = p["quando"]
    suona = quotidiano.PREFISSO_CHIAMATA if p["sveglia"] else ""   # una sveglia squilla come una telefonata
    args = {"testo": suona + ("È ora di alzarsi" if p["testo"] == "Sveglia" else p["testo"]), "quando": f"{quando:%Y-%m-%dT%H:%M}" + (f":{quando:%S}" if quando.second else "")}
    if p["ripeti"]:
        args["ripeti"] = p["ripeti"]
    ora = f"alle {quando:%H:%M}"
    if p["ripeti"]:
        quali = f"ogni {_GIORNI[quando.weekday()]}" if p["ripeti"] == "settimana" else _OGNI[p["ripeti"]] + (f" il {quando.day}" if p["ripeti"] == "mese" else "")
        quali = f"{quali} {ora}, da {_giorno_detto(quando, adesso).rstrip(',')}"
    else:
        quali = f"{_giorno_detto(quando, adesso)} {ora}"
    if p["testo"] == "Sveglia":
        return args | {"_detto": f"sveglia {quali}."}
    cosa = p["testo"][:1].lower() + p["testo"][1:]
    return args | {"_detto": f"{quali} ti ricordo di {cosa}." if re.match(r"(?i)\w+(?:[aei]r(?:e|mi|ti|ci|vi|si|lo|la|li|le|gli|ne)|rre)\b", cosa) else f"{quali} ti avviso: {p['testo']}."}


def detto(a: dict, esito: str) -> str:
    spente = " Le notifiche sono spente: l'avviso lo vedrai quando apri Jack. Le accendi in Impostazioni › Notifiche." if "Le notifiche non sono attive" in esito else ""
    if esito.startswith("Promemoria creato"):
        return f"Va bene: {a['_detto']}{spente}"
    return f"Questo promemoria c'era già: {a['_detto']}{spente}" if esito.startswith("C'era gia'") else ""


_QUALI = re.compile(rf"(?i)\A{_PREGO}(?:(?:che|quali|quanti) (?:promemoria|sveglie) (?:ho|ci sono|hai|mi hai messo)(?: (?:attivi|attive|in attesa|impostati|segnati))?|(?:mostrami|elencami|dimmi|fammi vedere|leggimi|elenca) (?:i miei|i|tutti i(?: miei)?) promemoria|i miei promemoria|(?:ho|ci sono) (?:dei )?promemoria)\Z")
_TOGLI = re.compile(rf"(?i)\A{_PREGO}(?:annulla|cancella|elimina|togli|rimuovi|disattiva)(?:mi)? (?:il promemoria|la sveglia|il memo|il timer)(?: (?P<cosa>(?:di|del|dello|della|dell'|delle|dei|per|su|sul|sulla|alle|con scritto) ?.{{2,80}}))?\Z")


def gestisce(testo) -> tuple[str, str] | None:
    """("quali", "") o ("togli", di che cosa)."""
    if not isinstance(testo, str) or not 8 <= len(testo) <= 140 or "\n" in testo.strip():
        return None
    t = " ".join(testo.replace("’", "'").split()).strip(" .!?")
    if _QUALI.match(t):
        return "quali", ""
    m = _TOGLI.match(t)
    return ("togli", t) if m and not re.search(r"(?i)\b(?:e|poi|dal telefono|di google|calendario|dell'iphone|tutt[ie])\b", m["cosa"] or "") else None


_COMUNI = frozenset("del dei per sul sui che una uno gli non annulla cancella elimina togli rimuovi disattiva promemoria sveglia memo timer della dello delle degli alle dalle sulla sullo con scritto per favore jack puoi potresti domani oggi".split())


def _radici(t: str) -> set[str]:
    return {w[:5] for w in re.findall(r"[a-zà-ÿ]{3,}|\d{1,2}[:.]\d\d", t.lower()) if w not in _COMUNI}


def gestisci(username: str, cosa: tuple[str, str], adesso: datetime) -> str:
    """La risposta; "" se non e' chiaro di quale parla (ci pensa l'AI)."""
    from . import promemoria, quotidiano
    tutti = sorted((p for p in promemoria.elenca(username) if datetime.fromisoformat(p["quando"]) > adesso or promemoria.ripetizione(p)), key=lambda p: p["quando"])

    def riga(p):
        q = datetime.fromisoformat(p["quando"]).astimezone(adesso.tzinfo)
        ogni = promemoria.ripetizione(p)
        quando = f"ogni {_GIORNI[q.weekday()]}" if ogni == "settimana" else "ogni anno" if ogni == "anno" else _OGNI.get(ogni, "") or _giorno_detto(q, adesso).rstrip(",")
        testo = promemoria.testo_chiaro(p)
        return f"{quando[:1].upper() + quando[1:]} alle {q:%H:%M}", ("sveglia" if testo.endswith("È ora di alzarsi") else testo.removeprefix(quotidiano.PREFISSO_CHIAMATA)) if testo.startswith(quotidiano.PREFISSO_CHIAMATA) else testo
    if cosa[0] == "quali":
        if not tutti:
            return "Non hai promemoria in attesa."
        if any(promemoria.da_eseguire(p) for p in tutti) or len(tutti) > 20:
            return ""
        return (f"Hai **{len(tutti)} promemoria**:\n\n" if len(tutti) > 1 else "Hai **un promemoria**:\n\n") + "\n".join(f"- **{a}**: {b}" for a, b in map(riga, tutti))
    if not tutti:
        return "Non hai promemoria in attesa: non c'è niente da togliere."
    parole = _radici(cosa[1])
    if re.search(r"(?i)\bla sveglia\b", cosa[1]):
        tutti = [p for p in tutti if promemoria.testo_chiaro(p).startswith(quotidiano.PREFISSO_CHIAMATA)]
        if not tutti:
            return "Non hai sveglie messe con Jack: non c'è niente da togliere."
    detti = [p for p in tutti if not promemoria.da_eseguire(p) and parole and parole <= _radici(promemoria.testo_chiaro(p) + " " + riga(p)[0])]
    if not parole and len(tutti) == 1 and not promemoria.da_eseguire(tutti[0]):
        detti = tutti
    if len(detti) != 1:
        return ""
    quando, testo = riga(detti[0])
    if not promemoria.elimina(username, str(detti[0]["id"])) or any(str(x["id"]) == str(detti[0]["id"]) for x in promemoria.elenca(username)):
        return ""
    return f"Tolto: «{testo}», {quando[:1].lower() + quando[1:]}."
