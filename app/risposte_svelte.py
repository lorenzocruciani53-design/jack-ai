"""Domande corte con una risposta sola che prima aspettavano l'AI: «quanti giorni ha il 2028?», «lunedì prossimo che giorno è?», «quanti ml sono due cucchiai?», «scomponi 360», «1011 binario in decimale», «quanto consuma un forno da 2000 watt?» (1/1/2027).

Ognuna e' riconosciuta tutta intera: se nella frase c'e' una parola in piu' si tace e risponde l'AI."""
from __future__ import annotations

import math
import re
from datetime import date, datetime, timedelta

from .conti_piccoli import fattori
from .da_stampare import _MESI as MESI, pasqua
from .tempo import anni_in_cifre

GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
_G = "|".join(g.replace("ì", "[iì]'?") for g in GIORNI)
_M = "|".join(MESI)
_N = r"(\d{1,3}(?:\.\d{3})+(?:,\d{1,4})?|\d{1,9}(?:[.,]\d{1,4})?)"
_PAROLE = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "dodici": 12, "quindici": 15, "venti": 20, "mezzo": .5, "mezza": .5}
_Q = rf"({'|'.join(_PAROLE)}|{_N[1:-1]})"


def _num(x: str) -> float:
    x = x.lower()
    if x in _PAROLE:
        return _PAROLE[x]
    return float((x.replace(".", "") if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", x) else x).replace(",", "."))


def _detto(n: float, cifre: int = 2) -> str:
    n = round(n, cifre)
    t = f"{n:,.{cifre}f}".rstrip("0").rstrip(".") if n != int(n) else f"{int(n):,}"
    return t.translate(str.maketrans(",.", ".,"))


def _soldi(n: float) -> str:
    return f"{n:,.2f}".translate(str.maketrans(",.", ".,")) + " €"


def _data(d: date, oggi: date) -> str:
    return f"{GIORNI[d.weekday()]} {d.day}{'°' if d.day == 1 else ''} {MESI[d.month - 1]}" + (f" {d.year}" if d.year != oggi.year else "")


def _bis(a: int) -> bool:
    return a % 4 == 0 and (a % 100 != 0 or a % 400 == 0)


def _ultima_domenica(a: int, mese: int) -> date:
    return max(date(a, mese, g) for g in range(25, 32) if date(a, mese, g).weekday() == 6)


_FASI = {"mezza": 30, "mezzo": 30, "un quarto": 15, "1 quarto": 15, "tre quarti": 45, "3 quarti": 45}


def _orologio(t: str, adesso: datetime) -> str:
    """«Quanto manca alle cinque e mezza?» alle 9 di mattina sono le 17:30; «fra tre ore che ore sono?»."""
    if m := re.fullmatch(r"(?i)(?:quanto|quante ore|quanto tempo) (?:manca|mancano) (?:ancora )?(?:per le |alle |all'|a )(mezzogiorno|mezzanotte|\d{1,2}|una)(?:[:.](\d{2})| e (mezz[ao]|un quarto|1 quarto|tre quarti|3 quarti|\d{1,2})| meno (un quarto|1 quarto|\d{1,2}))?(?: (di mattina|del mattino|di notte|del pomeriggio|di sera|di stasera|di stamattina))?", t):
        h = {"mezzogiorno": 12, "mezzanotte": 0, "una": 1}.get(m[1].lower(), int(m[1]) if m[1].isdigit() else 0)
        mm = int(m[2]) if m[2] else (_FASI.get(m[3].lower()) or int(m[3])) if m[3] else -(15 if "quarto" in m[4].lower() else int(m[4])) if m[4] else 0
        if h > 24 or abs(mm) > 59:
            return ""
        quando, parte = h % 24 * 60 + mm, (m[5] or "").lower()
        ora = adesso.hour * 60 + adesso.minute
        if re.search(r"pomeriggio|sera", parte) and quando < 720:
            quando += 720
        giro = 720 if not parte and m[1].isalpha() - (m[1].lower() == "una") == 0 and 1 <= h <= 12 else 1440   # «alle 5» e' la prima volta che la lancetta ci passa
        n = (quando - ora) % giro or giro
        arriva = (ora + n) % 1440
        ore, minuti = divmod(n, 60)
        quanto = " e ".join(x for x in (f"{ore} or{'a' if ore == 1 else 'e'}" if ore else "", f"{minuti} minut{'o' if minuti == 1 else 'i'}" if minuti else "") if x)
        return f"{'Manca' if n in (1, 60) else 'Mancano'} **{quanto}** alle {arriva // 60:02d}:{arriva % 60:02d}{' di domani' if ora + n >= 1440 and arriva else ''}."
    if m := re.fullmatch(rf"(?i)(?:(?:che|quali) ore? (?:sono|saranno|è|sarà) )?(?:fra|tra) {_Q} (or[ae]|minuti)(?: e (?:(mezz[ao])|(un quarto|1 quarto)|{_Q}(?: minuti)?))?(?:,? che or[ae] (?:sono|saranno|è|sarà|fa|fanno))?", t):
        if not re.search(r"(?i)\bche or|\bquali or", t):
            return ""
        n = _num(m[1]) * (60 if m[2].lower().startswith("or") else 1) + (30 if m[3] else 15 if m[4] else _num(m[5]) if m[5] else 0)
        if not 0 < n <= 2880:
            return ""
        poi = adesso + timedelta(minutes=n)
        return f"Saranno le **{poi:%H:%M}**" + (" di domani" if poi.date() == adesso.date() + timedelta(1) else f" di {GIORNI[poi.weekday()]}" if poi.date() != adesso.date() else "") + "."
    if m := re.fullmatch(r"(?i)quanti anni (?:ha|avrà|compie|dovrebbe avere) (?:uno|una|chi è|una persona|qualcuno|un ragazzo|un uomo|una donna) (?:nat[oa] )?(?:del|nel) ((?:19|20)\d\d)", t):
        n = adesso.year - int(m[1])
        return f"**{n}** se quest'anno li ha già compiuti, altrimenti **{n - 1}**." if 0 < n < 125 else ""
    return ""


_STAGIONI = {"primavera": (3, 20), "estate": (6, 21), "autunno": (9, 23), "inverno": (12, 21)}


def _calendario(t: str, adesso: datetime) -> str:
    oggi = adesso.date()
    if m := re.fullmatch(rf"(?i)(?:che (?:giorno|data) (?:è|cade|sarà|viene) )?({_G}) prossimo(?:,? (?:che (?:giorno|data) (?:è|cade|sarà|ne abbiamo)|quanti? ne abbiamo))?|(?:che (?:giorno|data) (?:è|cade|sarà) )(?:il )?prossimo ({_G})", t):
        if not re.search(r"(?i)\b(?:che|quanti?)\b", t):
            return ""
        g = (m[1] or m[2]).lower()
        k = next(i for i, x in enumerate(GIORNI) if x[:3] == g[:3])
        d = oggi + timedelta(days=(k - oggi.weekday() - 1) % 7 + 1)
        lontano = (d - oggi).days
        poi = f" Se intendi quello della settimana dopo, è il {(d + timedelta(7)).day} {MESI[(d + timedelta(7)).month - 1]}." if d.isocalendar()[1] == oggi.isocalendar()[1] else ""
        return f"È **{_data(d, oggi)}**, {'domani' if lontano == 1 else f'fra {lontano} giorni'}.{poi}"
    if m := re.fullmatch(rf"(?i)quanti giorni (?:ha|ci sono(?: (?:nel|in|a))?|sono(?: nel)?|dura) (?:il |l'anno |l'(?=anno)|un |il mese di |nel )?(?:({_M})(?: (?:del )?(\d{{4}}))?|(\d{{4}})|(anno|mese)|(quest'anno))", t):
        if m[1]:
            mese, anno = MESI.index(m[1].lower()) + 1, int(m[2] or oggi.year)
            n = 31 if mese in (1, 3, 5, 7, 8, 10, 12) else 30 if mese != 2 else 29 if _bis(anno) else 28
            return f"**{n} giorni**" + (f" nel {anno}; {'28 negli anni normali' if n == 29 else '29 negli anni bisestili'}." if mese == 2 else ".")
        if m[4]:
            return "**365 giorni**, 366 se è bisestile." if m[4].lower() == "anno" else "**30 o 31 giorni**; febbraio ne ha 28, o 29 negli anni bisestili."
        a = int(m[3] or oggi.year)
        return f"Il {a} ha **{366 if _bis(a) else 365} giorni**: {'è' if _bis(a) else 'non è'} bisestile."
    if m := re.fullmatch(r"(?i)(?:in che (?:giorno|data)|quando|che giorno) (cade|è|finisce|inizia|comincia|torna|termina|scatta) (?:la )?(pasqua|pasquetta|carnevale|l'ora (?:legale|solare))(?: (?:nel|del|di|quest'anno)? ?(\d{4})?)?", t):
        a, che = int(m[3]) if m[3] else oggi.year, m[2].lower()
        if not 1900 <= a <= 2100:
            return ""
        if "ora" in che and che.startswith("l'ora"):
            if m[1].lower() in ("cade", "è"):
                return ""
            finisce, legale = m[1].lower() in ("finisce", "termina"), "legale" in che
            mese = 10 if legale == finisce else 3
            d = _ultima_domenica(a, mese)
            if not m[3] and d < oggi:
                d = _ultima_domenica(a + 1, mese)
            return f"Nella notte fra sabato e **domenica {d.day} {MESI[mese - 1]} {d.year}**: {'alle 3 si torna alle 2, e si dorme un’ora in più' if mese == 10 else 'alle 2 si passa alle 3, e si dorme un’ora in meno'}.".replace("’", "'")
        if m[1].lower() not in ("cade", "è"):
            return ""
        salto = {"pasqua": 0, "pasquetta": 1, "carnevale": -47}[che]
        d = pasqua(a) + timedelta(salto)
        if not m[3] and d < oggi:
            d = pasqua(a + 1) + timedelta(salto)
        return f"{che.capitalize()} {'è stat' + ('o' if che == 'carnevale' else 'a') if d < oggi else 'cade'} **{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]} {d.year}**" + (" (il martedì grasso)." if che == "carnevale" else ".")
    if m := re.fullmatch(r"(?i)(?:quant[oi]|quante) (giorni |settimane |mesi )?(?:manca|mancano) (?:a |al |alla |all'|a l'|per l'|per la |per il )(primavera|estate|autunno|inverno|ferragosto|natale|capodanno|pasqua)", t.replace("all' ", "all'")):
        che = m[2].lower()
        fai = (lambda a: pasqua(a)) if che == "pasqua" else lambda a: date(a, *{**_STAGIONI, "ferragosto": (8, 15), "natale": (12, 25), "capodanno": (1, 1)}[che])
        d = fai(oggi.year)
        d = d if d > oggi else fai(oggi.year + 1)
        n = (d - oggi).days
        sett = f"{n // 7} settimane" + (f" e {n % 7} giorn{'o' if n % 7 == 1 else 'i'}" if n % 7 else "")
        prima = f"**{sett}** ({n} giorni)" if (m[1] or "").strip().lower() == "settimane" and n >= 14 else f"**{n} giorn{'o' if n == 1 else 'i'}**" + (f" ({sett})" if n >= 14 else "")
        quale = "l'" + che + " comincia" if che in ("estate", "autunno", "inverno") else "la primavera comincia" if che == "primavera" else che.capitalize() + " è"
        return f"{'Manca' if n == 1 else 'Mancano'} {prima}: {quale} {_data(d, oggi)}{' circa' if che in _STAGIONI else ''}."
    return ""


_DURATE = {"second": 1, "minut": 60, "or": 3600, "giorn": 86400, "settiman": 604800, "mes": 86400 * 365.25 / 12, "ann": 86400 * 365.25}
_U = r"(second[oi]|minut[oi]|or[ae]|giorn[oi]|giornat[ae]|settiman[ae]|mes[ei]|ann[oi])"


def _unita(x: str) -> str:
    return "giorn" if x.lower().startswith("giorn") else next(k for k in _DURATE if x.lower().startswith(k))


def _durate(t: str) -> str:
    m = re.fullmatch(rf"(?i)quant[iea] {_U} (?:ci sono in|sono|fanno|ci stanno in|dura|ha) {_Q} {_U}", t) or (
        (x := re.fullmatch(rf"(?i){_Q} {_U} (?:quant[iea]|in quant[iea]) {_U} (?:sono|fanno)", t)) and [None, x[3], x[1], x[2]])
    if not m:
        return ""
    a, n, da = _unita(m[1]), _num(m[2]), _unita(m[3])
    if a == da:
        return ""
    r = n * _DURATE[da] / _DURATE[a]
    if a == "or" and da == "minut" and n == int(n) and n > 60 and n % 60:
        h, mm = divmod(int(n), 60)
        return f"**{h} or{'a' if h == 1 else 'e'} e {mm} minut{'o' if mm == 1 else 'i'}**."
    circa = bool({a, da} & {"mes", "ann"}) and not ({a, da} == {"mes", "ann"}) or abs(r - round(r, 2)) > 1e-9
    if a == "giorn" and da == "ann" and n == 1:
        return "**365 giorni**, 366 se l'anno è bisestile."
    if da == "ann" and a in ("or", "minut", "second"):
        r = n * 365 * 86400 / _DURATE[a]
        return f"**{_detto(r)}**, contando anni di 365 giorni."
    extra = ""
    if a == "mes" and da in ("settiman", "giorn") and r > 1:
        giorni = round(n * _DURATE[da] / 86400)
        mesi = int(giorni / 30.4375)
        extra = f": {mesi} mes{'e' if mesi == 1 else 'i'} e una {'ventina' if 15 < giorni - mesi * 30.4375 <= 24 else 'decina'} di giorni" if 6 < giorni - mesi * 30.4375 <= 24 else ""
    nome = {"second": ("secondo", "secondi"), "minut": ("minuto", "minuti"), "or": ("ora", "ore"), "giorn": ("giorno", "giorni"), "settiman": ("settimana", "settimane"), "mes": ("mese", "mesi"), "ann": ("anno", "anni")}[a]
    detta = _detto(r, 1 if circa else 2)
    return f"{'Circa ' if circa else ''}**{detta} {nome[0] if detta == '1' else nome[1]}**{extra}."


_CUCINA = {"cucchiai": (10, "un cucchiaio da tavola raso"), "cucchiaini": (5, "un cucchiaino da tè raso"), "tazze": (240, "una tazza americana"), "tazzine": (50, "una tazzina da caffè"), "bicchieri": (200, "un bicchiere da acqua")}


def _cucina(t: str) -> str:
    if m := re.fullmatch(rf"(?i)quanti (ml|millilitri|cl|centilitri) (?:sono|fanno|contengono|ci sono in|ha|tiene) {_Q} (cucchiai|cucchiaio|cucchiaini|cucchiaino|tazze|tazza|tazzine|tazzina|bicchieri|bicchiere)(?: (?:di )?(?:acqua|latte|olio|brodo|vino|da tavola|da te|da tè))?", t):
        k = {"cucchiaio": "cucchiai", "cucchiaino": "cucchiaini", "tazza": "tazze", "tazzina": "tazzine", "bicchiere": "bicchieri"}.get(m[3].lower(), m[3].lower())
        ml, come = _CUCINA[k]
        r = _num(m[2]) * ml
        cl = m[1].lower().startswith("c")
        return f"Circa **{_detto(r / 10 if cl else r)} {'cl' if cl else 'ml'}**: {come} ne tiene {_detto(ml / 10 if cl else ml)}{' (nelle ricette straniere e coi misurini ' + ('1,5' if cl else '15') + ')' if k == 'cucchiai' else ''}."
    if m := re.fullmatch(rf"(?i)(?:ho |con )?(?:(\d)/(\d{{1,2}}) (?:di )?|(mezzo|un|uno|{_N[1:-1]}) )litr[oi](?: di \w+)?,? quanti bicchieri da (\d{{1,3}}) ?(cl|ml) (?:riempio|faccio|posso riempire|vengono|ci vengono|escono|ci faccio)", t):
        litri = int(m[1]) / int(m[2]) if m[1] and int(m[2]) else _num(m[3]) if m[3] else 0
        uno = int(m[4]) * (10 if m[5].lower() == "cl" else 1)
        if not litri or not uno:
            return ""
        n = litri * 1000 / uno
        if abs(n - round(n)) < 1e-9:
            return f"**{round(n)} bicchieri** giusti: {_detto(litri * 1000)} ml diviso {uno}."
        return f"**{int(n)} bicchieri** pieni, e avanzano {_detto(litri * 1000 - int(n) * uno)} ml: {_detto(litri * 1000)} ml diviso {uno}."
    if m := re.fullmatch(rf"(?i)(?:se )?(?:ho comprato |compro |ho pagato |pago |prendo )?{_Q} (\w{{3,20}}) (?:a|per|costano|costa|li pago|le pago|pagat[ie]|ho speso|ho pagato) (?:€ ?)?{_N} ?(?:€|euro)?,? (?:quanto|a quanto) (?:costa|viene|vengono|mi costa|l'ho pagat[oa]|sta|esce)(?: (?:l'un[oa]|un[oa]?'? ?(\w{{3,20}})|ogni (\w{{3,20}})|ciascun[oa]?|al pezzo|cadaun[oa]))", t):
        n, tot = _num(m[1]), _num(m[3])
        if n < 2 or m[2].lower() in ("kg", "chili", "grammi", "litri", "euro", "ore", "giorni", "metri", "mesi") or (x := m[4] or m[5]) and x.lower()[:max(2, len(x) - 2)] != m[2].lower()[:max(2, len(x) - 2)] and {x.lower(), m[2].lower()} != {"uovo", "uova"}:
            return ""
        uno = tot / n
        return f"{'' if abs(round(uno, 2) - uno) < 1e-9 else 'Circa '}**{_soldi(uno)}** {'ciascuna' if m[2].lower().endswith('e') else 'l’uno'}: {_soldi(tot)} diviso {_detto(n)}.".replace("’", "'")
    return ""


_APPARECCHI = {"forno": "Di solito meno: arrivato a temperatura si accende e si spegne.", "forno elettrico": "Di solito meno: arrivato a temperatura si accende e si spegne.", "stufa": "Se ha il termostato, meno: si spegne quando è caldo.",
               "stufetta": "Se ha il termostato, meno: si spegne quando è caldo.", "condizionatore": "Di solito meno: raggiunta la temperatura va al minimo.", "frigorifero": "Molto meno nella realtà: il motore lavora a intervalli."}


def _corrente(t: str) -> str:
    m = re.fullmatch(rf"(?i)quant[oa] (?:corrente |energia |elettricità )?consuma (?:un |una |un'|il |la |lo |l')?([a-zà-ù ]{{3,25}}?) da {_N} ?(watt|w|kw|kilowatt)(?: (?:acces[oa]|in funzione|usat[oa]))?(?: (?:per |in )?{_Q} (or[ae]|minuti))?(?: al giorno)?", t)
    if not m:
        return ""
    kw = _num(m[2]) * (1 if m[3].lower().startswith("k") else .001)
    ore = (_num(m[4]) if m[4] else 1) / (60 if (m[5] or "").lower() == "minuti" else 1)
    if not 0 < kw <= 30 or not 0 < ore <= 1000:
        return ""
    kwh = kw * ore
    quando = f"{_detto(_num(m[4]))} {m[5].lower()}" if m[4] else "un'ora"
    return f"Al massimo **{_detto(kwh)} kWh** in {quando}. A 0,30 € al kWh sono circa {_soldi(kwh * .3)}: il prezzo giusto è sulla tua bolletta. {_APPARECCHI.get(m[1].strip().lower(), '')}".strip()


def _numeri(t: str) -> str:
    if m := re.fullmatch(r"(?i)(?:(?:fammi|dammi|scrivi(?:mi)?|dimmi|elenca(?:mi)?|quali sono) )?(?:(?:l'|un )?elenco (?:dei |di )|(?:la )?lista (?:dei |di )|(?:tutti )?i |)multipli (?:di|del) (\d{1,4}) (?:fino a|entro|minori di|sotto (?:il |a )?) ?(\d{1,5})", t):
        k, fine = int(m[1]), int(m[2])
        return ", ".join(str(x) for x in range(k, fine + 1, k)) + "." if k and 2 <= fine // k <= 200 else ""
    if m := re.fullmatch(r"(?i)(?:scomponi|scomposizione|fattorizza|scomporre|scomponimi)(?: in)?(?: fattori(?: primi)?)?(?: (?:di|il numero|il))? (\d{1,12})(?: in fattori(?: primi)?)?", t):
        n = int(m[1])
        if n < 2:
            return ""
        f = fattori(n)
        if f == {n: 1}:
            return f"**{_detto(n)} è un numero primo**: non si scompone."
        alti = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
        return f"{_detto(n)} = **{' × '.join(str(p) + (str(e).translate(alti) if e > 1 else '') for p, e in f.items())}**"
    if m := re.fullmatch(r"(?i)(?:(?:converti|trasforma|quanto (?:fa|vale)|scrivi|che numero è) )?(?:il numero |il )?(?:binario )?([01]{2,40}) (?:binario |dal binario |da binario |in base 2 )?(?:in|a|al) (?:decimale|base 10|base dieci)", t):
        return f"{m[1]} in decimale è **{int(m[1], 2)}**."
    if m := re.fullmatch(r"(?i)(?:(?:converti|trasforma|quanto (?:fa|vale)|scrivi|che numero è) )?(?:il numero |il )?(?:esadecimale )?(?:0x|#)?([0-9a-f]{1,12}) (?:esadecimale |da esadecimale |dall'esadecimale |in base 16 )?(?:in|a|al) (?:decimale|base 10)", t):
        return f"{m[1].upper()} in decimale è **{_detto(int(m[1], 16))}**." if re.search(r"(?i)esadecimal|0x|base 16|[a-f]", t[:t.lower().rfind(" in ")].replace(t.split()[0], "", 1)) and re.search(r"(?i)[a-f]|esadec|0x|base 16", m[1] + t) else ""
    if m := re.fullmatch(rf"(?i)(?:quant'è |quanto (?:è|misura|fa|vale) |calcola |trova )?(?:l'|la misura dell')?ipotenusa (?:di un triangolo (?:rettangolo )?)?(?:con |se |di |coi |con i |dei )+(?:i )?(?:cateti|cateto)(?: (?:sono|misurano|di|da|lunghi))? {_N}(?: ?(cm|m|metri|centimetri))?,? (?:e|x) {_N}(?: ?(?:cm|m|metri|centimetri))?", t):
        a, b = _num(m[1]), _num(m[3])
        c = math.hypot(a, b)
        giusto = abs(c - round(c, 2)) < 1e-9
        return f"L'ipotenusa è {'' if giusto else 'circa '}**{_detto(c)}{' ' + m[2] if m[2] else ''}**: la radice di {_detto(a)}² + {_detto(b)}² = {_detto(a * a + b * b, 4)}."
    if m := re.fullmatch(r"(?i)(?:inverti|scrivi al contrario|rovescia|leggi al contrario|scrivimi al contrario)(?: (?:la parola|le lettere di|il nome|la frase|il testo))?:? [«\"“]?([^«»\"“”]{2,80}?)[»\"”]?(?: al contrario)?|come si (?:scrive|legge|dice) [«\"“]?([^«»\"“”]{2,80}?)[»\"”]? al contrario", t):
        p = (m[1] or m[2]).strip()
        if re.search(r"(?i)\b(?:ordine|elenco|lista|numeri|colori|colonne|righe|frazione|polarità|marcia|pagine|foto)\b", p) or " " in p and not re.search(r"(?i)\b(?:parola|lettere|nome|frase|testo|contrario)\b", t):
            return ""
        r = p[::-1].lower()
        nudo = re.sub(r"\W", "", p.lower())
        return f"**{r}**" + (": è uguale anche al contrario, è un palindromo." if nudo == nudo[::-1] else ".")
    return ""


def risposta(testo, adesso: datetime) -> str:
    """La risposta, o "". adesso: l'ora di chi scrive, col suo fuso."""
    if not isinstance(testo, str) or not 6 <= len(testo) <= 170 or "\n" in testo.strip():
        return ""
    t = re.sub(r"\s+", " ", testo.replace("’", "'")).strip(" ?!.,;")
    t = re.sub(r"(?i)\A(?:(?:ehi|ciao|ok|scusa|senti|jack|per favore|mi dici|sai dirmi|dimmi|mi sai dire|ma|e)[ ,]+)+|[ ,]+(?:per favore|grazie)\Z", "", t).strip(" ?!.,;")
    t = anni_in_cifre(t)
    try:
        return _orologio(t, adesso) or _calendario(t, adesso) or _durate(t) or _cucina(t) or _corrente(t) or _numeri(t)
    except (ValueError, OverflowError, ZeroDivisionError):
        return ""
