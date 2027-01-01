"""Mediana e moda, fattoriale e combinazioni, seno e logaritmo, volumi, frazioni e decimali, paga a ore: li fa il programma (1/1/2027). Solo se la domanda e' tutta li'."""
from __future__ import annotations

import math
import re
from collections import Counter
from fractions import Fraction

_Q = r"(\d{1,9}(?:\.\d{3})*(?:[.,]\d{1,6})?)"
_AVVIO = r"(?:(?:quanto (?:fa|vale|è)|quant'è|qual è|quale è|calcola(?:mi)?|calcolami|trova(?:mi)?|dimmi|mi calcoli|fammi|che cos'è) )?(?:il |lo |la |l'|i |le )?"


def _num(x: str) -> float:
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", x):
        return float(x.replace(".", ""))
    return float((x.replace(".", "") if "," in x else x).replace(",", "."))


def _s(x: float, cifre: int = 2) -> str:
    """12,5 · 1.024 · 0,8660"""
    x = round(x, cifre) + 0.0
    t = f"{x:,.{cifre}f}".replace(",", "·").replace(".", ",").replace("·", ".")
    return (t.rstrip("0").rstrip(",") if "," in t else t)


def _circa(x: float, cifre: int = 2) -> str:
    return ("" if abs(x - round(x, cifre)) < 1e-9 else "circa ") + f"**{_s(x, cifre)}**"


def _elenco(t: str) -> list[float]:
    """I numeri di un elenco, [] se c'e' altro. Con la virgola che separa («3, 5, 7») o che fa i decimali («3,5 7,2»)."""
    t = re.sub(r" e ", " ", t.strip())
    if re.fullmatch(r"\d+(?:\.\d+)?(?:\s*[,;]\s*\d+(?:\.\d+)?)+", t) and not re.fullmatch(r"\d+,\d+", t):
        pezzi = re.split(r"\s*[,;]\s*", t)
    else:
        pezzi = [p.strip(",;") for p in t.split()]
    return [_num(p) for p in pezzi] if 2 <= len(pezzi) <= 200 and all(re.fullmatch(_Q, p) for p in pezzi) else []


def _statistica(t: str) -> str:
    m = re.fullmatch(rf"(?i){_AVVIO}(mediana|moda|varianza|deviazione standard|scarto quadratico medio|media e (?:la )?mediana|media,? (?:la )?mediana e (?:la )?moda) (?:di|dei numeri|di questi numeri|tra|fra|dei seguenti numeri|dei voti|dei dati)? ?:? ?([\d.,; e]{{3,600}})", t)
    if not m or not (v := _elenco(m[2])):
        return ""
    che, v, n = m[1].lower(), sorted(v), len(v)
    media = math.fsum(v) / n
    mediana = (v[(n - 1) // 2] + v[n // 2]) / 2
    conta = Counter(v)
    alto = max(conta.values())
    mode = [k for k, q in conta.items() if q == alto]
    fuori = []
    if "media" in che.replace("mediana", ""):
        if "scarto" not in che:
            fuori.append(f"La media è {_circa(media)}.")
    if "mediana" in che:
        fila = " · ".join(_s(x, 6) for x in v) if n <= 30 else ""
        fuori.append(f"La mediana è **{_s(mediana, 6)}**" + (f": in ordine sono {fila}, e {'al centro c’è ' + _s(mediana, 6) if n % 2 else 'al centro ci sono ' + _s(v[n // 2 - 1], 6) + ' e ' + _s(v[n // 2], 6) + ', di cui si fa la media'}." if fila else "."))
    if "moda" in che:
        fuori.append("La moda non c'è: nessun numero si ripete." if alto == 1 else f"La moda è **{' e '.join(_s(x, 6) for x in mode)}**: compare {alto} volte." if len(mode) == 1 else f"Le mode sono **{' e '.join(_s(x, 6) for x in mode)}**: compaiono {alto} volte ciascuna." if len(mode) <= 4 else "Troppi numeri compaiono lo stesso numero di volte: non c'è una moda sola.")
    if "varianza" in che or "deviazione" in che or "scarto" in che:
        q = math.fsum((x - media) ** 2 for x in v)
        a, b = (q / n, q / (n - 1)) if "varianza" in che else (math.sqrt(q / n), math.sqrt(q / (n - 1)))
        fuori.append(f"{'La varianza' if 'varianza' in che else 'La deviazione standard' if 'dev' in che else 'Lo scarto quadratico medio'} è {_circa(a, 4)} (media {_s(media, 4)}).\n\nSe questi numeri sono solo un campione, e si divide per {n - 1} invece che per {n}, è {_circa(b, 4)}.")
    return " ".join(fuori)


def _conteggi(t: str) -> str:
    if m := re.fullmatch(rf"(?i){_AVVIO}(?:fattoriale di (\d{{1,3}})|(\d{{1,3}}) fattoriale|(\d{{1,3}})!)", t):
        n = int(m[1] or m[2] or m[3])
        if n <= 20:
            return f"{n}! = " + (" × ".join(str(x) for x in range(n, 0, -1)) + " = " if 2 <= n <= 8 else "") + f"**{math.factorial(n):,}**.".replace(",", ".")
        return f"{n}! ha {len(str(math.factorial(n)))} cifre: circa **{_s(math.factorial(n) / 10 ** (len(str(math.factorial(n))) - 1), 4)} × 10^{len(str(math.factorial(n))) - 1}**." if n <= 170 else ""
    if m := re.fullmatch(r"(?i)(?:quante sono le |calcola le |quante )?(combinazioni|disposizioni)(?: semplici| possibili| ci sono)? (?:di|con) (\d{1,3}) (?:elementi |oggetti |numeri |persone )?(?:presi |prese )?(?:a|in gruppi (?:di|da)) (?:gruppi di )?(\d{1,2})(?: a \d{1,2})?", t):
        n, k = int(m[2]), int(m[3])
        if k > n or not k:
            return ""
        c = m[1].lower() == "combinazioni"
        return f"**{math.comb(n, k) if c else math.perm(n, k):,}** {m[1].lower()} ({'l’ordine non conta' if c else 'l’ordine conta'}).".replace(",", ".", 9)
    if m := re.fullmatch(r"(?i)(?:in quanti modi (?:si |posso |possono )?(?:possono |può )?(?:sedersi|mettersi in fila|ordinare|disporre|mettere in fila)(?: in fila)?|permutazioni (?:di|con)) (\d{1,2}) ?(?:persone|libri|oggetti|elementi|amici|lettere)?(?: in fila)?", t):
        n = int(m[1])
        return f"In **{math.factorial(n):,}** modi: {n}!".replace(",", ".") + (f" = {' × '.join(str(x) for x in range(n, 0, -1))}." if n <= 8 else ".") if 2 <= n <= 20 else ""
    if m := re.fullmatch(r"(?i)(?:(?:quali sono|dimmi|elenca(?:mi)?|scrivi(?:mi)?|fammi|dammi|trova) )?(?:l'elenco dei |la lista dei |tutti )?(?:i )?numeri primi (?:fino a|minori di|sotto (?:il |i )?|da 1 a|entro) ?(\d{1,4})", t):
        n = int(m[1]) - ("minori" in t.lower() or "sotto" in t.lower())
        primi = [x for x in range(2, n + 1) if all(x % d for d in range(2, math.isqrt(x) + 1))]
        return f"Sono **{len(primi)}**: {', '.join(map(str, primi))}." if 2 <= n <= 1000 and len(primi) > 1 else ""
    return ""


_SPECIALI = {(0.5, 2): "1/2", (round(math.sqrt(2) / 2, 9), 9): "√2/2", (round(math.sqrt(3) / 2, 9), 9): "√3/2", (round(math.sqrt(3), 9), 9): "√3", (round(math.sqrt(3) / 3, 9), 9): "√3/3"}


def _funzioni(t: str) -> str:
    if m := re.fullmatch(rf"(?i){_AVVIO}(seno|sen|sin|coseno|cos|tangente|tan|tg)(?: di| dell'angolo di)? ?\(?{_Q} ?(?:°|gradi)\)?", t):
        g, che = _num(m[2]), {"s": "seno", "c": "coseno", "t": "tangente"}[m[1][0].lower()]
        if che == "tangente" and g % 180 == 90:
            return f"La tangente di {_s(g, 4)}° non esiste: lì il coseno è zero."
        r = math.radians(g)
        v = {"seno": math.sin, "coseno": math.cos, "tangente": math.tan}[che](r)
        v = 0.0 if abs(v) < 1e-12 else v
        nome = next((n for (x, _c), n in _SPECIALI.items() if abs(abs(v) - x) < 1e-8), "")
        segno = "−" if v < 0 else ""
        return f"{'La' if che == 'tangente' else 'Il'} {che} di {_s(g, 4)}° è " + (f"**{segno}{nome}**" + (f", circa {segno}{_s(abs(v), 4)}." if "√" in nome else f", cioè {segno}0,5.") if nome else f"{'circa ' if abs(v - round(v, 4)) > 1e-9 else ''}**{segno}{_s(abs(v), 4)}**.")
    if m := re.fullmatch(rf"(?i){_AVVIO}(?:log(?:aritmo)?(?:(?: in)? base (\d{{1,4}}))?(?: di)?|(ln|logaritmo naturale)(?: di)?) ?\(?{_Q}\)?(?: in base (\d{{1,4}}))?", t):
        x, base = _num(m[3]), m[1] or m[4]
        if not x or base in ("0", "1") or m[1] and m[4] or m[2] and base:
            return ""
        if not m[2] and not base:
            return f"In base 10 è {_circa(math.log10(x), 4)}; il logaritmo naturale, in base e, è {_circa(math.log(x), 4)}."
        v = math.log(x) if m[2] else math.log(x) / math.log(int(base))
        v = round(v) if abs(v - round(v)) < 1e-10 else v
        return f"Il logaritmo {'naturale' if m[2] else 'in base ' + base} di {_s(x, 6)} è {_circa(v, 4)}" + (f", perché {base} alla {v} fa {_s(x, 6)}." if base and v == round(v) and v > 0 else ".")
    return ""


def _frazioni(t: str) -> str:
    if (m := re.fullmatch(rf"(?i){_AVVIO}(\d{{1,6}}) ?/ ?(\d{{1,6}}) (?:in (?:numeri? )?(?:decimal[ei]|numero con la virgola|percentuale)|come (?:numero )?(?:decimale|percentuale))", t)) and int(m[2]):
        a, b = int(m[1]), int(m[2])
        if "percentuale" in t.lower():
            return f"{a}/{b} è {_circa(a / b * 100)}%.".replace("**%", "%**")
        intero, resto = divmod(a, b)
        cifre, visti = [], {}
        while resto and resto not in visti and len(cifre) < 40:
            visti[resto] = len(cifre)
            c, resto = divmod(resto * 10, b)
            cifre.append(str(c))
        if not cifre:
            return f"{a}/{b} = **{intero}**."
        if resto and len(cifre) < 40:
            i = visti[resto]
            return f"{a}/{b} = **{intero},{''.join(cifre[:i])}{(''.join(cifre[i:]) * 3)[:max(3, len(cifre) - i)]}…**: {'la cifra' if len(cifre) - i == 1 else 'le cifre'} {''.join(cifre[i:])} si ripet{'e' if len(cifre) - i == 1 else 'ono'} all'infinito." if len(cifre) - i <= 12 else f"{a}/{b} è circa **{_s(a / b, 6)}**."
        return f"{a}/{b} = **{intero},{''.join(cifre)}**." if not resto else f"{a}/{b} è circa **{_s(a / b, 6)}**."
    if m := re.fullmatch(rf"(?i){_AVVIO}(?:trasforma |converti |scrivi )?(\d{{1,4}})[.,](\d{{1,6}}) (?:in|sotto forma di|come) frazione", t):
        f = Fraction(int(m[1] + m[2]), 10 ** len(m[2]))
        return f"{m[1]},{m[2]} = **{f.numerator}/{f.denominator}**" + (f", cioè {int(m[1] + m[2])}/{10 ** len(m[2])} semplificata." if f.denominator != 10 ** len(m[2]) else ".") if f.denominator > 1 else ""
    return ""


_L = rf"{_Q} ?(mm|cm|m|metri|metro|centimetri|dm)?"
_METRI = {"mm": .001, "cm": .01, "centimetri": .01, "dm": .1, "m": 1, "metri": 1, "metro": 1}


def _volumi(t: str) -> str:
    def detto(v: float, u: str, conto: str) -> str:
        if not u:
            return f"{conto} = {_circa(v)}."
        k = _METRI[u]
        nome = {.001: "mm³", .01: "cm³", .1: "dm³", 1: "m³"}[k]
        litri = v * k ** 3 * 1000
        return f"{conto} = {_circa(v)} {nome}" + (f", cioè {_s(litri, 2 if litri < 100 else 0)} litri." if litri >= .01 else ".")
    if m := re.fullmatch(rf"(?i){_AVVIO}(?:volume|capienza|quanti litri (?:tiene|contiene|ha|ci stanno in)) ?(?:di |della |del |in )?(?:una |un |la |il )?(piscina|vasca|scatola|stanza|cubo|parallelepipedo|cisterna|buca|cassone) (?:di |da )?{_L} ?(?:x|per) ?{_L}(?:,? (?:x|per|e )?(?:profond[ao]|alt[ao]|con profondità(?: di)?|altezza)? ?{_L})", t):
        unita = {u.lower() for u in (m[3], m[5], m[7]) if u}
        casa = m[1].lower() in ("piscina", "stanza", "cisterna", "buca", "cassone")
        if len({_METRI[u] for u in unita}) > 1:
            return ""
        u = next(iter(unita), "m" if casa and max(_num(m[2]), _num(m[4])) <= 60 else "")
        a, b, c = _num(m[2]), _num(m[4]), _num(m[6])
        return detto(a * b * c, u, f"{_s(a, 4)} × {_s(b, 4)} × {_s(c, 4)}")
    if m := re.fullmatch(rf"(?i){_AVVIO}volume (?:di |del |della )?(?:una |un |il |la )?(cubo|sfera) (?:di |con |da )?(?:il )?(?:(lato|raggio|diametro|spigolo) )?(?:di )?{_L}", t):
        x, u = _num(m[3]), (m[4] or "").lower()
        if m[1].lower() == "cubo":
            return detto(x ** 3, u, f"{_s(x, 4)}³") if (m[2] or "lato").lower() in ("lato", "spigolo") else ""
        if (m[2] or "").lower() not in ("raggio", "diametro"):
            return ""
        r = x / 2 if m[2].lower() == "diametro" else x
        return detto(4 / 3 * math.pi * r ** 3, u, f"4/3 × π × {_s(r, 4)}³")
    if m := re.fullmatch(rf"(?i){_AVVIO}volume (?:di |del |della )?(?:un |il )?(cilindro|cono) (?:di |con |da )?(?:il )?(raggio|diametro) (?:di )?{_L},? (?:e |ed )?(?:di |con |l')?altezza (?:di )?{_L}", t):
        u1, u2 = (m[4] or "").lower(), (m[6] or "").lower()
        if u1 and u2 and _METRI[u1] != _METRI[u2]:
            return ""
        r = _num(m[3]) / (2 if m[2].lower() == "diametro" else 1)
        h, terzo = _num(m[5]), m[1].lower() == "cono"
        return detto(math.pi * r * r * h / (3 if terzo else 1), u1 or u2, f"π × {_s(r, 4)}² × {_s(h, 4)}" + (" : 3" if terzo else ""))
    return ""


def _paga(t: str) -> str:
    m = re.fullmatch(rf"(?i)(?:(?:se lavoro|lavoro|ho lavorato|faccio) )?{_Q} ore al giorno (?:per|x) (\d{{1,3}}) giorni,? (?:a|per|pagat[oae] a?) ?{_Q} ?(?:€|euro) ?(?:all'ora|l'ora|ad ora|ogni ora)?(?:,? quanto (?:prendo|guadagno|fa|viene|mi devono|ho guadagnato))?", t)
    if not m:
        return ""
    o, g, e = _num(m[1]), int(m[2]), _num(m[3])
    if not 0 < o <= 24 or not re.search(r"ora\b", t[m.start(3):]):
        return ""
    euro = lambda x: f"{x:,.2f}".replace(",", "·").replace(".", ",").replace("·", ".").removesuffix(",00")   # noqa: E731
    return f"{_s(o)} × {g} = {_s(o * g)} ore; × {euro(e)} € = **{euro(o * g * e)} €**."


_AIUTO = {"carabinieri": "112", "polizia": "112", "ambulanza": "112", "pronto soccorso": "112", "emergenza": "112", "emergenze": "112", "soccorso": "112", "vigili del fuoco": "112", "pompieri": "112", "croce rossa": "112"}
_SUBITO = {"vigili del fuoco": "115", "pompieri": "115", "ambulanza": "118", "pronto soccorso": "118", "polizia": "113"}


def _emergenze(t: str) -> str:
    m = re.fullmatch(r"(?i)(?:qual è il |che |il |dimmi il |mi dai il )?numero (?:ha |hanno |di telefono )?(?:per chiamare )?(?:dei |della |dell'|di |del |delle |l'|i |la |il )?(carabinieri|polizia|ambulanza|emergenza|emergenze|vigili del fuoco|pompieri|antiviolenza|antiveleni|telefono azzurro|soccorso stradale|guardia costiera|capitaneria di porto)", t)
    if not m:
        return ""
    chi = m[1].lower()
    altri = {"antiviolenza": "**1522**: gratuito, attivo giorno e notte, anche in modo anonimo e in chat su 1522.eu. Se sei in pericolo adesso chiama il **112**.", "telefono azzurro": "**19696**: gratuito, per bambini e ragazzi. Se c'è un pericolo adesso chiama il **112**.",
             "guardia costiera": "**1530** per le emergenze in mare: gratuito, attivo giorno e notte.", "capitaneria di porto": "**1530** per le emergenze in mare: gratuito, attivo giorno e notte."}
    if chi in altri:
        return altri[chi]
    if chi not in _AIUTO:   # i centri antiveleni sono piu' d'uno, il soccorso stradale dipende da chi
        return ""
    return f"**112**: è il numero unico per tutte le emergenze, gratuito, anche senza credito." + (f" Dove non è ancora attivo il numero unico c'è il **{_SUBITO[chi]}**." if chi in _SUBITO else "")


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 2 <= len(testo) <= 700 or "\n" in testo.strip():
        return ""
    t = " ".join(testo.replace("’", "'").split()).rstrip(" ?.").strip()
    if not re.fullmatch(r"\d+!", t):
        t = t.rstrip("!").rstrip()
    try:
        return _statistica(t) or _conteggi(t) or _funzioni(t) or _frazioni(t) or _volumi(t) or _paga(t) or _emergenze(t)
    except (ValueError, OverflowError, ZeroDivisionError):
        return ""
