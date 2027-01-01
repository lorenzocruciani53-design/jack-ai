"""I problemi di scuola e di logica gia' risolti accanto alla domanda (1/1/2027): treni che s'incontrano, rubinetti insieme, eta', numero misterioso, galline e conigli, probabilita' coi dadi, partite di un torneo, lancette, perimetri e aree all'inverso.

Come gli altri: ogni regola conta i numeri, e se ne avanza uno tace. Accanto al risultato c'e' il passaggio, che l'AI spiega a parole sue."""
from __future__ import annotations

import math
import re
from fractions import Fraction

from .conti_detti import _N, _num, scritto
from .conti_pratici import _numeri, _un_solo

_PARTI = {"meta": Fraction(1, 2), "un terzo": Fraction(1, 3), "1 terzo": Fraction(1, 3), "un quarto": Fraction(1, 4), "1 quarto": Fraction(1, 4), "un quinto": Fraction(1, 5), "1 quinto": Fraction(1, 5), "un decimo": Fraction(1, 10), "2 terzi": Fraction(2, 3), "due terzi": Fraction(2, 3),
          "3 quarti": Fraction(3, 4), "tre quarti": Fraction(3, 4), "2 quinti": Fraction(2, 5), "3 quinti": Fraction(3, 5)}
_P = "|".join(_PARTI)
_VIA = r"mangio|mangi|mangia|spendo|spende|spendi|regalo|regala|perdo|perde|perdi|uso|usa|do|da via|vendo|vende|rompo|rompe|bevo|beve|presto|presta|tolgo|toglie|cede|consumo|consuma|scendono|escono"
_IN = r"vinco|vince|vinci|trovo|trova|ricevo|riceve|compro|compra|aggiungo|aggiunge|guadagno|guadagna|salgono|entrano|arrivano|ne ricevo|raccolgo|raccoglie"


def _sc(x) -> str:
    x = Fraction(x)
    return scritto(float(x)) if x.denominator != 1 else scritto(int(x))


def _prendo_e_lascio(t: str) -> list[str]:
    """«Ha 15 figurine, ne perde 4 e ne vince 7», «12 cioccolatini, ne mangio un terzo e poi 3», «60 euro, spendo meta' e poi un terzo di quello che resta»."""
    if not re.search(r"\bquant[oaie]\b", t) or "%" in t or re.search(r"\bogni\b|\bciascun\w*\b|\bal giorno\b|\ba testa\b|\bcostano?\b|\bognun\w+\b|\bda \d|\bal mese\b|\balla settimana\b|\ball'anno\b|\b(?:doppio|triplo)\b", t):
        return []
    t = re.sub(rf"\b((?:ne |si |me ne )?(?:{_VIA}|{_IN})) (?:una|uno)\b(?= e\b| ?[,.?]|$)", r"\1 1", t)
    a = re.search(rf"\b(?:ho|ha|hai|abbiamo|ci sono|c'erano|aveva|avevo|salgono|sono in) {_N}", t)
    if not a:
        return []
    resto = re.sub(r"\bquant[oaie]\b.*", "", t[a.end():])
    passi = list(re.finditer(rf"(?:\b(?:ne |si |me ne |gliene )?({_VIA}|{_IN})\b(?: via| a [a-z]+)? |\b(?:poi|e|e poi|e altri|e altre|e dopo) (?:ne |altri |altre )?)({_N[:0]}\d+|{_P})\b(?! ?(?:anni|ore|giorni|minuti))( (?:di quello che|di quelli che|di quelle che|del resto|di cio che|dei rimanenti|delle rimanenti|dei rimasti|delle rimaste)\b[^,.]*)?", resto))
    dette = len(re.findall(rf"\d+|{_P}", re.sub(r"\b[123] (?:terz|quart|quint)[oi]\b", "meta", resto)))
    if not passi or len(passi) != dette:
        return []
    tot = v = Fraction(str(_num(a[1]))); segno = 0; fatto = [_sc(v)]
    for m in passi:
        if m[1]:
            segno = -1 if re.fullmatch(_VIA, m[1]) else 1
        if not segno:
            return []
        if m[2] in _PARTI:
            q = (v if m[3] or v == tot else None)
            if q is None:
                return []   # un terzo di quello che c'era o di quello che resta? non lo dice
            q = q * _PARTI[m[2]]
        else:
            q = Fraction(m[2])
        v += segno * q
        fatto.append(("− " if segno < 0 else "+ ") + _sc(q))
    return [f"{' '.join(fatto)} = {_sc(v)}"] if v >= 0 and (len(passi) > 1 or "meta" not in t) else []


def _treni(t: str) -> list[str]:
    v = re.findall(rf"{_N} ?(?:km/h|km all'ora|chilometri all'ora|all'ora)", t)
    if len(v) == 1 and (due := re.search(rf"{_N} (?:e|e uno a|e l'altro a|e a) {_N} ?(?:km/h|km all'ora|chilometri all'ora)", t)):
        v = [due[1], due[2]]
    if len(v) != 2 or not re.search(r"\b(?:tren[oi]|aut[oe]|macchin[ae]|ciclist[ai]|biciclett[ae]|person[ae]|camion|moto|corridor[ei])\b", t):
        return []
    a, b = _num(v[0]), _num(v[1])
    if re.search(r"\bincontr\w+\b", t):
        d = _un_solo(rf"\b(?:a|distanti|distano|distanza di|lontani|da) {_N} ?(?:km|chilometri)\b(?!/h| all'ora)", t)
        if not d or _numeri(re.sub(r"\b2 (?=tren|aut|macch|cicl|bici|pers|camion|moto|corrid)", "", t)) != 3 or not re.search(r"\bquando\b|\bquanto tempo\b|\bdopo quanto\b", t):
            return []
        h = _num(d[1]) / (a + b)
        return [f"si avvicinano a {scritto(a)} + {scritto(b)} = {scritto(a + b)} km/h: {scritto(_num(d[1]))} diviso {scritto(a + b)} = {_tempo(h)}; il primo ha fatto {scritto(round(a * h, 1))} km"]
    if re.search(r"\braggiung\w+\b", t) and (o := re.findall(r"\balle (\d{1,2})(?:[:.](\d\d))?\b", t)) and len(o) == 2:
        if _numeri(t) != 4 or any(x[1] for x in o):
            return []
        prima, dopo = int(o[0][0]), int(o[1][0])
        if dopo <= prima or b <= a:
            return []
        vantaggio = a * (dopo - prima)
        h = vantaggio / (b - a)
        quando = dopo * 60 + round(h * 60)
        return [f"il primo ha {scritto(vantaggio)} km di vantaggio e il secondo ne recupera {scritto(b - a)} all'ora: lo raggiunge dopo {_tempo(h)}, alle {quando // 60 % 24}:{quando % 60:02d}, a {scritto(round(b * h, 1))} km dalla partenza"]
    return []


def _tempo(h: float) -> str:
    m = round(h * 60)
    o, r = divmod(m, 60)
    return " e ".join(x for x in (f"{o} {'ora' if o == 1 else 'ore'}" if o else "", f"{r} minuti" if r else "") if x) or "meno di un minuto"


def _rubinetti(t: str) -> list[str]:
    m = re.search(r"\bin (\d{1,3}) (minuti|ore|giorni)\b[^.?!\d]{0,40}?\b(?:l'altr[oa]|un altro|un'altra|il secondo|la seconda|un secondo)\b[^.?!\d]{0,30}?\bin (\d{1,3})\b", t)
    if not m or _numeri(t) != 2 or not re.search(r"\binsieme\b", t) or not re.search(r"\b(?:rubinett\w+|riempi\w+|tub[oi]|pomp[ae]|operai\w*|dipinge|finisce|lavor\w+|svuot\w+|fa|taglia)\b", t):
        return []
    a, b = int(m[1]), int(m[3])
    return [f"insieme: 1/{a} + 1/{b} ogni {m[2][:-1] + ('a' if m[2] == 'ore' else 'o')}, quindi {a} × {b} diviso ({a} + {b}) = {scritto(a * b / (a + b))} {m[2]}"] if a and b else []


def _eta_doppia(t: str) -> list[str]:
    e = re.findall(r"\b(?:ha|ho|ne ha|hai) (\d{1,3})(?: anni)?\b|\b(?:e|la mamma|il papa|il padre|la madre|mia madre|mio padre) (\d{1,3})(?: anni)?\b", t)
    e = [int(x or y) for x, y in e]
    k = re.search(r"\b(?:avra|avro|sara|avra il|avro il) ?(?:il |la )?(doppio|triplo|quadruplo|meta)\b", t)
    if len(e) != 2 or not k or _numeri(t) != 2 or not re.search(r"\b(?:tra|fra) quant[oi]\b|\bquando\b", t):
        return []
    grande, piccolo, n = max(e), min(e), {"doppio": 2, "triplo": 3, "quadruplo": 4, "meta": 2}[k[1]]
    v = Fraction(grande - n * piccolo, n - 1)
    if v == 0:
        return [f"adesso: {grande} è {n} volte {piccolo}"]
    if v < 0:
        return [f"è già successo, {_sc(-v)} anni fa: {_sc(grande + v)} e {_sc(piccolo + v)}"]
    return [f"tra {_sc(v)} anni: {_sc(grande + v)} e {_sc(piccolo + v)}, perché la differenza resta {grande - piccolo}"]


def _due_numeri(t: str) -> list[str]:
    if m := re.search(rf"\bsomma (?:di|fra|tra) (?:due|2) numeri (?:e|fa|vale) {_N} e (?:la loro |la )?differenza(?: e| fa| vale)? {_N}", t):
        if _numeri(t) != 2 + ("2 numeri" in t):
            return []
        s, d = Fraction(str(_num(m[1]))), Fraction(str(_num(m[2])))
        return [f"il più grande è ({_sc(s)} + {_sc(d)}) diviso 2 = {_sc((s + d) / 2)}, l'altro {_sc((s - d) / 2)}"]
    if m := re.search(r"\bsomma di (\d|due|tre|quattro|cinque) numeri (consecutivi|pari consecutivi|dispari consecutivi|interi consecutivi)\b (?:e|fa|vale|da) (\d{1,7})\b", t):
        n = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5}.get(m[1]) or int(m[1])
        passo = 2 if "pari" in m[2] else 1
        primo = Fraction(int(m[3]) - passo * n * (n - 1) // 2, n)
        if primo.denominator != 1 or passo == 2 and primo % 2 != (1 if "dispari" in m[2] else 0):
            return ["non esistono: la somma non si divide giusta"]
        voci = [str(int(primo) + passo * i) for i in range(n)]
        return [f"{' + '.join(voci)} = {m[3]}"]
    return []


def _numero_misterioso(t: str) -> list[str]:
    if "numero" not in t:
        return []
    if m := re.fullmatch(rf"(?:.{{0,25}}\b)?(il doppio|il triplo|il quadruplo|la meta|1 terzo|un terzo|1 quarto|un quarto) di un numero(?: (piu|meno|aumentat[oa] di|diminuit[oa] di) {_N})? (?:fa|e|da|e uguale a|vale|e pari a) {_N}\b.{{0,40}}", t):
        k = {"il doppio": Fraction(2), "il triplo": Fraction(3), "il quadruplo": Fraction(4), "la meta": Fraction(1, 2)}.get(m[1]) or _PARTI[m[1]]
        if _numeri(t) != 1 + bool(m[3]) + m[1][0].isdigit():
            return []
        piu = Fraction(str(_num(m[3]))) if m[3] else Fraction(0)
        piu = -piu if (m[2] or "").startswith(("meno", "dimin")) else piu
        x = (Fraction(str(_num(m[4]))) - piu) / k
        return [f"il numero è {_sc(x)}: {m[1].replace('meta', 'metà')} è {_sc(x * k)}" + (f", {'più' if piu > 0 else 'meno'} {_sc(abs(piu))} fa {_sc(x * k + piu)}" if piu else "")]
    if (m := re.search(rf"\b(?:il )?{_N}% di un numero (?:e|fa|vale|da) {_N}", t)) and _numeri(t) == 2 and _num(m[1]):
        return [f"{scritto(_num(m[2]))} diviso {scritto(_num(m[1]))} per 100 = {scritto(_num(m[2]) / _num(m[1]) * 100)}"]
    if (m := re.search(rf"\bnumero (?:aumentato|cresciuto|diminuito|ridotto|scontato) del {_N}% (?:da|fa|e|diventa) {_N}", t)) and _numeri(t) == 2:
        su = re.search(r"aumentat|cresciut", m[0])
        k = 100 + _num(m[1]) if su else 100 - _num(m[1])
        return [f"{scritto(_num(m[2]))} è il {scritto(k)}% del numero: {scritto(_num(m[2]))} diviso {scritto(k)} per 100 = {scritto(_num(m[2]) / k * 100)}"] if k > 0 else []
    return []


def _ho_speso_la_parte(t: str) -> list[str]:
    m = re.search(rf"\b(?:speso|usato|letto|pagato|perso|dato|mangiato|consumato|venduto) (?:gia )?(?:il |l')?{_N}% (?:di|dei|dei miei|delle|del|su) (?:\w+ )?{_N}", t)
    if not m or _numeri(t) != 2 or not re.search(r"\b(?:resta|restano|rimane|rimangono|manca|mancano|avanza|avanzano)\b", t) or _num(m[1]) > 100:
        return []
    a, b = _num(m[2]), _num(m[1])
    return [f"il {scritto(b)}% di {scritto(a)} è {scritto(a * b / 100)}: ne restano {scritto(a - a * b / 100)}"]


_ZAMPE = (("gallin", 2), ("poll", 2), ("anatr", 2), ("oche", 2), ("pulcin", 2), ("struzz", 2), ("conigl", 4), ("mucc", 4), ("pecor", 4), ("capr", 4), ("maial", 4), ("cavall", 4), ("can", 4), ("gatt", 4), ("moto", 2), ("bic", 2), ("auto", 4), ("macchin", 4), ("ragn", 8), ("insett", 6))


def _teste_e_zampe(t: str) -> list[str]:
    a = _un_solo(r"\b(\d{1,4}) (?:teste|animali|veicoli|mezzi|tra|fra)\b", t)
    b = _un_solo(r"\b(\d{1,5}) (?:zampe|ruote|gambe)\b", t)
    chi = []
    for radice, n in _ZAMPE:
        if m := re.search(rf"\b{radice}[a-z]*\b", t):
            chi.append((m.start(), m[0], n))
    if not a or not b or len(chi) != 2 or _numeri(t) != 2 or chi[0][2] == chi[1][2]:
        return []
    (_, x, p), (_, y, q) = sorted(chi, key=lambda c: c[2])
    teste, zampe = int(a[1]), int(b[1])
    ny = Fraction(zampe - p * teste, q - p)
    if ny.denominator != 1 or not 0 <= ny <= teste:
        return [f"con {teste} e {zampe} il conto non torna: nessuna divisione intera"]
    return [f"se fossero tutti {x} sarebbero {p * teste}: ne avanzano {zampe - p * teste}, diviso {q - p} = {ny} {y}; {x}: {teste - ny}"]


def _quanti_modi(t: str) -> list[str]:
    if (m := re.search(r"\bin quanti modi\b[^.?!\d]{0,40}\b(\d{1,2}) ([a-z]{3,12})\b[^.?!\d]{0,20}\b(?:in fila|in ordine|su uno scaffale|uno accanto all'altro|a sedere|sedere|sedersi)\b", t) or re.search(r"\bin quanti modi\b[^.?!\d]{0,25}\b(?:ordinare|mettere in fila|disporre|mettere in ordine) (\d{1,2}) ([a-z]{3,12})\b", t)) and _numeri(t) == 1 and 2 <= int(m[1]) <= 15 and not re.search(r"\btavolo (?:tondo|rotondo)\b|\bcerchio\b", t):
        n = int(m[1])
        return [f"{' × '.join(str(i) for i in range(n, 0, -1)) if n <= 7 else f'{n}! (da {n} moltiplicando fino a 1)'} = {scritto(math.factorial(n))} modi"]
    if re.search(r"\bstrett[ae] di mano\b", t) and (m := _un_solo(r"\b(\d{1,4})\b", t)) and re.search(r"\bquant\w+\b", t):
        n = int(m[1])
        return [f"ognuno la stringe agli altri {n - 1}, ma ogni stretta si conta una volta sola: {n} × {n - 1} diviso 2 = {scritto(n * (n - 1) // 2)}"]
    if re.search(r"\bquante partite\b", t) and (m := _un_solo(r"\b(\d{1,3}) (?:squadre|giocatori|partecipanti|persone|coppie)\b", t)) and _numeri(t) == 1:
        n = int(m[1])
        if re.search(r"\beliminazione\b|\btabellone\b|\bad eliminazione\b", t):
            return [f"ogni partita elimina una squadra e ne resta una: {n} − 1 = {n - 1} partite (senza finale per il terzo posto e senza ritorno)"]
        if re.search(r"\bitaliana\b|\btutti contro tutti\b|\bgirone\b", t):
            uno = n * (n - 1) // 2
            return [f"{n} × {n - 1} diviso 2 = {uno} partite in sola andata, {uno * 2} con il ritorno"]
    return []


def _probabilita(t: str) -> list[str]:
    if not re.search(r"\bprobabilit\w+\b|\bche possibilit\w+\b|\bche chance\b", t) or re.search(r"\bdopo\b|\bprossim\w+\b|\bdi nuovo\b|\britard\w+", t):
        return []
    f = lambda a, b: f"{Fraction(a, b)} = {scritto(float(Fraction(a, b)) * 100, 2)}%"   # noqa: E731
    dadi = 2 if re.search(r"\b(?:due|2) dadi\b", t) else 1 if re.search(r"\b(?:un|il|1) dado\b", t) else 0
    if m := re.search(r"\b(?:fare|ottenere|uscire|esca|esce|di|un|il) (?:un |il )?(\d{1,2})\b", t):
        n = int(m[1])
        if dadi == 1 and 1 <= n <= 6 and _numeri(t.replace("1 dado", "")) == 1 and not re.search(r"\bvolte\b|\balmeno\b", t):
            return [f"un caso su sei: {f(1, 6)}"]
        if dadi == 2 and 2 <= n <= 12 and _numeri(t.replace("2 dadi", "")) == 1 and not re.search(r"\balmeno\b|\bvolte\b|\bdoppio\b|\bdue \d\b", t):
            modi = 6 - abs(7 - n)
            return [f"{modi} {'modo' if modi == 1 else 'modi'} su 36: {f(modi, 36)}"]
    if (m := re.search(r"\b(\d{1,2}|due|tre|quattro|cinque) (?:volte )?(?:testa|croce|teste|croci)\b", t)) and not re.search(r"\balmeno\b|\bsu \d|\besattamente\b", t):
        n = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5}.get(m[1]) or int(m[1])
        return [f"{' × '.join(['1/2'] * n) if n <= 5 else f'1/2 per sé stesso {n} volte'} = {f(1, 2 ** n)}"] if 1 <= n <= 20 else []
    return []


def _fila_di_numeri(t: str) -> list[str]:
    m = re.search(r"\b(?:da|tra|fra|dall'|dal) (\d{1,6}) (?:a|e|al|ed|fino a) (\d{1,6})\b", t)
    if not m or not int(m[1]) < int(m[2]):
        return []
    a, b = int(m[1]), int(m[2])
    if re.search(r"\bsomm\w+ (?:di )?(?:tutti )?(?:i |dei )?numeri\b", t) and _numeri(t) == 2 and not re.search(r"\bpari\b|\bdispari\b|\bprimi\b", t):
        return [f"({a} + {b}) × {b - a + 1} diviso 2 = {scritto((a + b) * (b - a + 1) // 2)}"]
    if (k := re.search(r"\bquanti numeri (pari|dispari|primi)\b|\bquanti multipli di (\d{1,4})\b", t)) and b <= 200_000:
        if k[2]:
            n, cosa = b // int(k[2]) - (a - 1) // int(k[2]) if int(k[2]) else 0, f"multipli di {k[2]}"
        elif k[1] == "primi":
            s = bytearray([1]) * (b + 1); s[:2] = b"\0\0"
            for i in range(2, math.isqrt(b) + 1):
                if s[i]:
                    s[i * i::i] = bytes(len(range(i * i, b + 1, i)))
            n, cosa = sum(s[a:]), "numeri primi"
        else:
            n = b // 2 - (a - 1) // 2
            n, cosa = (n if k[1] == "pari" else b - a + 1 - n), f"numeri {k[1]}"
        return [f"da {a} a {scritto(b)}, estremi compresi, ci sono {scritto(n)} {cosa}"]
    if (k := re.search(r"\bcifra (\d)\b|\bil numero (\d)\b|\bil (\d)\b", t)) and re.search(r"\bquante volte\b", t) and b <= 200_000 and _numeri(t) == 3:
        c = next(g for g in k.groups() if g)
        return [f"da {a} a {scritto(b)} la cifra {c} si scrive {scritto(sum(str(n).count(c) for n in range(a, b + 1)))} volte"]
    return []


def _lancette(t: str) -> list[str]:
    m = re.search(r"\b(?:alle|le|sono le) (\d{1,2})(?:[:.](\d\d)| e (\d\d))?\b", t)
    if not m or not re.search(r"\blancett\w+\b", t) or not re.search(r"\bangol\w+\b", t) or int(m[1]) > 24:
        return []
    h, k = int(m[1]) % 12, int(m[2] or m[3] or 0)
    v = abs(30 * h + k / 2 - 6 * k)
    v = min(v, 360 - v)
    return [f"{scritto(v)} gradi: la lancetta delle ore è a {scritto(30 * h + k / 2)} (si sposta di mezzo grado al minuto), quella dei minuti a {scritto(6 * k)}"]


def _geometria(t: str) -> list[str]:
    u = r" ?(?:cm|m|metri|centimetri|km|mm)?"
    if (m := _un_solo(rf"\b(raggio|diametro)(?: di| e|:| =)? {_N}", t)) and _numeri(t) == 1 and not re.search(r"\bsfera\b|\bcilindr\w+\b|\bcono\b|\bpizz\w+\b", t) and re.search(r"\barea\b|\bcirconferenza\b|\bcerchio\b", t):
        r = _num(m[2]) / (2 if m[1] == "diametro" else 1)
        return [f"cerchio di raggio {scritto(r)}: area 3,1416 × {scritto(r)}² = {scritto(math.pi * r * r)}, circonferenza 2 × 3,1416 × {scritto(r)} = {scritto(2 * math.pi * r)}"]
    if re.search(r"\bscala\b", t) and (l := _un_solo(rf"\bscala (?:lunga |di |da )+{_N}{u}", t)) and (d := _un_solo(rf"\b(?:a|distanza di|piede a|distante|dista) {_N}{u} (?:dal|dalla) (?:muro|parete|casa|base)\b", t)) and _numeri(t) == 2 and re.search(r"\baltezz\w+\b|\balt[oa]\b|\barriv\w+\b", t):
        a, b = _num(l[1]), _num(d[1])
        return [f"√({scritto(a)}² − {scritto(b)}²) = √{scritto(a * a - b * b)} = {scritto(math.sqrt(a * a - b * b))} metri"] if a > b > 0 else []
    if (m := _un_solo(rf"\bquadrato\b[^.?!\d]{{0,20}}\b(perimetro|area)(?: di| e|:| =)? {_N}", t)) and _numeri(t) == 1:
        v = _num(m[2])
        lato = v / 4 if m[1] == "perimetro" else math.sqrt(v)
        return [f"lato {scritto(v)} diviso 4 = {scritto(lato)}, area {scritto(lato * lato)}" if m[1] == "perimetro" else f"lato √{scritto(v)} = {scritto(lato)}, perimetro {scritto(4 * lato)}"]
    if "rettangolo" in t and "triangolo" not in t and _numeri(t) == 2 and (m := _un_solo(rf"\b(area|perimetro)(?: di| e|:| =)? {_N}", t)) and (b := _un_solo(rf"\b(?:base|altezza|lato|larghezza|lunghezza)(?: di| e|:| =)? {_N}", t)) and _num(b[1]):
        v, x = _num(m[2]), _num(b[1])
        y = v / x if m[1] == "area" else v / 2 - x
        return [f"l'altro lato è {scritto(v)} diviso {scritto(x)} = {scritto(y)}; perimetro 2 × ({scritto(x)} + {scritto(y)}) = {scritto(2 * (x + y))}" if m[1] == "area" else f"l'altro lato è {scritto(v)} diviso 2 meno {scritto(x)} = {scritto(y)}; area {scritto(x * y)}"] if y > 0 else []
    return []


def _sulla_mappa(t: str) -> list[str]:
    s = _un_solo(r"\b1 ?: ?(\d[\d.]*)\b", t)
    d = _un_solo(rf"(?<![:\d.]){_N} ?(km|metri|m)\b", t)
    if not s or not d or not re.search(r"\bquant[io]\b[^.?!]{0,12}\b(?:cm|centimetri|mm)\b|\bsulla (?:mappa|carta|cartina)\b", t):
        return []
    k = int(s[1].replace(".", ""))
    if not k or len(re.findall(r"\d[\d.,]*", t.replace(s[0], " "))) != 1:
        return []
    return [f"{d[1]} {d[2]} veri sono {scritto(_num(d[1]) * (100000 if d[2] == 'km' else 100) / k)} cm sulla carta"]


_REGOLE = (_treni, _rubinetti, _eta_doppia, _due_numeri, _numero_misterioso, _ho_speso_la_parte, _teste_e_zampe, _quanti_modi, _probabilita, _fila_di_numeri, _lancette, _geometria, _sulla_mappa, _prendo_e_lascio)


def fatti(t: str) -> list[str]:
    for regola in _REGOLE:
        if note := regola(t):
            return note
    return []
