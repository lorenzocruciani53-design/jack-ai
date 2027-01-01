"""Cose piccole da stampare e ritagliare: buono regalo, flashcard fronte e retro, cartellini col prezzo, codici a barre veri, linea del tempo, programma della giornata (1/1/2027).

Partono da `fogli_da_scrivere`, che li prova per ultimi. I dati sono solo quelli scritti dall'utente: se ne manca uno, o se chiede un disegno o uno stile, risponde l'AI."""
from __future__ import annotations

import re

from . import da_stampare as S

_NO = re.compile(r"\b(?:color\w+|disegn\w+|foto\w*|immagin\w+|logo|tema|stile|elegant\w+|qr|animat\w+|online|excel|word|app|sito|html|come (?:si|faccio|posso)|regole|spieg\w+|idee|canva|scriv\w+)\b")
_CODA = r"(?:,? (?:da stampare|stampabil[ei]|in pdf|da ritagliare|per favore|grazie)){0,3}"
_FAI = S._FAI


# ------------------------------------------------------------------------------------------------ codici a barre
_L = "0001101 0011001 0010011 0111101 0100011 0110001 0101111 0111011 0110111 0001011".split()
_G = "0100111 0110011 0011011 0100001 0011101 0111001 0000101 0010001 0001001 0010111".split()
_PARI = "LLLLLL LLGLGG LLGGLG LLGGGL LGLLGG LGGLLG LGGGLL LGLGLG LGLGGL LGGLGL".split()
_C128 = ("212222 222122 222221 121223 121322 131222 122213 122312 132212 221213 221312 231212 112232 122132 122231 113222 123122 123221 223211 221132 221231 213212 223112 312131 311222 321122 321221 312212 322112 322211 212123 212321 232121 111323 131123 131321 "
         "112313 132113 132311 211313 231113 231311 112133 112331 132131 113123 113321 133121 313121 211331 231131 213113 213311 213131 311123 311321 331121 312113 312311 332111 314111 221411 431111 111224 111422 121124 121421 141122 141221 112214 112412 122114 "
         "122411 142112 142211 241211 221114 413111 241112 134111 111242 121142 121241 114212 124112 124211 411212 421112 421211 212141 214121 412121 111143 111341 131141 114113 114311 411113 411311 113141 114131 311141 411131 211412 211214 211232 2331112").split()


def controllo(cifre: str) -> int:
    """L'ultima cifra di un EAN, dalle altre."""
    return -sum(int(c) * (3 if i % 2 == 0 else 1) for i, c in enumerate(reversed(cifre))) % 10


def ean(cifre: str) -> str:
    """Le strisce di un EAN-13 o EAN-8: «1» nero, «0» bianco."""
    if len(cifre) == 8:
        destra = "".join(_L[int(c)].translate(str.maketrans("01", "10")) for c in cifre[4:])
        return "101" + "".join(_L[int(c)] for c in cifre[:4]) + "01010" + destra + "101"
    sinistra = "".join((_L if p == "L" else _G)[int(c)] for c, p in zip(cifre[1:7], _PARI[int(cifre[0])]))
    return "101" + sinistra + "01010" + "".join(_L[int(c)].translate(str.maketrans("01", "10")) for c in cifre[7:]) + "101"


def code128(t: str) -> str:
    """Code 128: a coppie di cifre se il testo e' fatto solo di un numero pari di cifre, se no lettera per lettera."""
    if t.isdigit() and len(t) % 2 == 0:
        valori = [105] + [int(t[i:i + 2]) for i in range(0, len(t), 2)]
    else:
        valori = [104] + [ord(c) - 32 for c in t]
    valori += [(valori[0] + sum(i * v for i, v in enumerate(valori[1:], 1))) % 103, 106]
    return "".join(("1" if k % 2 == 0 else "0") * int(n) for v in valori for k, n in enumerate(_C128[v]))


def _barre(c: dict):
    from PIL import Image, ImageDraw
    t, strisce = c["codice"], ean(c["codice"]) if c["ean"] else code128(c["codice"])
    u = max(3, min(8, 1400 // len(strisce)))
    im = Image.new("RGB", ((len(strisce) + 22) * u, 420 + 90), "white")
    d = ImageDraw.Draw(im)
    for i, s in enumerate(strisce):
        if s == "1":
            d.rectangle(((11 + i) * u, 40, (12 + i) * u - 1, 410), fill="black")
    S._centro(d, im.width / 2, 455, f"{t[0]} {t[1:7]} {t[7:]}" if len(t) == 13 and c["ean"] else f"{t[:4]} {t[4:]}" if c["ean"] else t, S._font(52, 500))
    return im


# ------------------------------------------------------------------------------------------------ gli altri
def _buono(c: dict):
    im, d = S._foglio()
    for y in (90, 90 + S.ALTO // 2):
        a = y + S.ALTO // 2 - 180
        d.rounded_rectangle((110, y, S.LARGO - 110, a), 40, outline=S.TINTE[0], width=10)
        d.rounded_rectangle((140, y + 30, S.LARGO - 140, a - 30), 28, outline=S.CHIARO, width=3)
        S._centro(d, S.LARGO / 2, y + 170, "BUONO REGALO", S._font(92, 700), S.TINTE[0])
        alto = 190
        while alto > 50 and d.textlength(c["vale"], font=S._font(alto, 700)) > S.LARGO - 420:
            alto -= 6
        S._centro(d, S.LARGO / 2, y + 400, c["vale"], S._font(alto, 700))
        for k, (che, detto) in enumerate((("Per", c.get("per", "")), ("Da", c.get("da", "")), ("Valido fino al", c.get("fino", "")))):
            yy = y + 590 + k * 95
            d.text((230, yy), che, font=S._font(38), fill=S.GRIGIO)
            d.line((520, yy + 50, S.LARGO - 230, yy + 50), fill=S.CHIARO, width=3)
            if detto:
                d.text((530, yy - 4), detto, font=S._font(46, 600), fill=S.NERO)
    d.line((60, S.ALTO // 2, S.LARGO - 60, S.ALTO // 2), fill=S.CHIARO, width=2)
    return im


def _carte(c: dict) -> S.Fogli:
    """Otto per foglio: una pagina coi fronti, la dopo coi retri messi a specchio, cosi' tornano stampando fronte e retro (lato lungo)."""
    fuori, coppie = S.Fogli(), c["coppie"]
    larga, alta = (S.LARGO - 120) / 2, (S.ALTO - 120) / 4
    for da in range(0, len(coppie), 8):
        for lato in (0, 1):
            im, d = S._foglio()
            for k, coppia in enumerate(coppie[da:da + 8]):
                colonna = k % 2 if not lato else 1 - k % 2
                x, y, alto = 60 + colonna * larga, 60 + k // 2 * alta, 84
                while alto > 20 and (len(righe := S._a_capo(d, coppia[lato], S._font(alto, 600), larga - 90)) > 4 or any(d.textlength(r, font=S._font(alto, 600)) > larga - 80 for r in righe)):
                    alto -= 4
                righe = S._a_capo(d, coppia[lato], S._font(alto, 600), larga - 90)
                d.rectangle((x, y, x + larga, y + alta), outline=S.CHIARO, width=2)
                for i, r in enumerate(righe):
                    S._centro(d, x + larga / 2, y + alta / 2 + (i - (len(righe) - 1) / 2) * alto * 1.25, r, S._font(alto, 600), S.NERO if not lato else S.TINTE[0])
            fuori.append(im)
    return fuori


def _prezzi(c: dict) -> S.Fogli:
    fuori = S.Fogli()
    larga, alta = (S.LARGO - 120) / 2, (S.ALTO - 120) / 5
    for da in range(0, len(c["voci"]), 10):
        im, d = S._foglio()
        for k, (nome, prezzo) in enumerate(c["voci"][da:da + 10]):
            x, y, alto = 60 + k % 2 * larga, 60 + k // 2 * alta, 66
            while alto > 24 and d.textlength(nome, font=S._font(alto, 600)) > larga - 80:
                alto -= 2
            d.rectangle((x, y, x + larga, y + alta), outline=S.CHIARO, width=2)
            S._centro(d, x + larga / 2, y + alta * .3, nome, S._font(alto, 600))
            S._centro(d, x + larga / 2, y + alta * .67, prezzo, S._font(120, 700), S.TINTE[0])
        fuori.append(im)
    return fuori


def _tappe(c: dict):
    """La linea del tempo e il programma della giornata: una riga per tappa, in ordine."""
    im, d = S._foglio()
    alto = 76
    while alto > 30 and d.textlength(c["titolo"], font=S._font(alto, 700)) > S.LARGO - 220:
        alto -= 4
    S._centro(d, S.LARGO / 2, 150, c["titolo"], S._font(alto, 700))
    n = len(c["tappe"])
    passo = min(230, (S.ALTO - 400) / n)
    x, y0 = 480, 330
    d.line((x, y0, x, y0 + passo * (n - 1)), fill=S.TINTE[0], width=8)
    for k, (quando, cosa) in enumerate(c["tappe"]):
        y = y0 + k * passo
        d.ellipse((x - 20, y - 20, x + 20, y + 20), fill="white", outline=S.TINTE[0], width=9)
        d.text((x - 60, y), quando, font=S._font(54 if len(quando) < 9 else 40, 700), fill=S.NERO, anchor="rm")
        grande = 48
        while grande > 24 and len(S._a_capo(d, cosa, S._font(grande), S.LARGO - x - 170)) * grande * 1.25 > passo - 16:
            grande -= 2
        righe = S._a_capo(d, cosa, S._font(grande), S.LARGO - x - 170)
        for i, r in enumerate(righe):
            d.text((x + 60, y + (i - (len(righe) - 1) / 2) * grande * 1.25), r, font=S._font(grande), fill=S.NERO, anchor="lm")
    return im


# ------------------------------------------------------------------------------------------------ che cosa chiede
def _soldi(x: str) -> str:
    interi, _, cent = x.replace(".", "").partition(",") if "," in x or re.fullmatch(r"\d{1,3}(?:\.\d{3})+", x) else x.partition(".")
    return f"{int(interi):,}".replace(",", ".") + f",{(cent + '00')[:2]} €"


def chiesto(testo: str) -> dict | None:
    if not isinstance(testo, str) or not 10 <= len(testo.strip()) <= 1500 or "/media/" in testo:
        return None
    uno = " ".join(testo.split()).strip(" .!?")
    t = S._piano(uno)
    f = lambda quale, **k: {"tipo": "foglio", "quale": quale, **k}  # noqa: E731
    if _NO.search(t.split(":")[0]):
        return None
    dopo = testo.split(":", 1)[1].strip(" .!?\n") if ":" in testo else ""
    if m := re.fullmatch(rf"(?:{_FAI} )?(?:(?:un|il) )?codice a barre(?: (?:da stampare|ean|ean ?13|ean ?8|code ?128))?(?: (?:di|per|con|del numero|con il numero|col numero))?(?: (?:il )?(?:numero|codice))? ?:? ?([a-z0-9][a-z0-9 .-]{{2,38}})", t):
        n = re.sub(r"[ .-]", "", m[1])
        if n.isdigit() and len(n) in (7, 8, 12, 13):
            if len(n) in (7, 12):
                return f("barre", codice=n + str(controllo(n)), ean=True, aggiunta=True)
            if int(n[-1]) == controllo(n[:-1]):
                return f("barre", codice=n, ean=True)
            return f("barre", codice=n, ean=False, sbagliata=controllo(n[:-1]))
        suo = re.search(r"(\S{3,30})$", uno)
        return f("barre", codice=suo[1].strip("«»\"“”"), ean=False) if suo and re.search(r"\d", suo[1]) and " " not in m[1].strip() and suo[1].isascii() else None
    if m := re.fullmatch(rf"(?i)(?:{_FAI} )?(?:un )?buono(?: regalo)?{_CODA} (?:da|di|per) (?:€ ?)?(\d{{1,3}}(?:\.\d{{3}})+|\d{{1,5}}(?:,\d{{2}})?) ?(?:€|euro)((?: (?:per|da|a|di|valido fino al|fino al|entro il|scade il) [^\d,.;:]{{2,40}}?| (?:valido )?(?:fino al|entro il) \d{{1,2}} \w{{4,9}}(?: \d{{4}})?)*){_CODA}", uno):
        if "regalo" not in t and "buono" not in t:
            return None
        pezzi = {k: v.strip() for k, v in re.findall(r"(?<!\S)(per|da|a)(?: parte di)? ((?:[A-ZÀ-Þ][\w'’]+ ?|(?:la |il )?(?:mia |mio )?(?:mamma|papà|nonna|nonno|zia|zio|moglie|marito|sorella|fratello|amica|amico) ?){1,3})", m[2] or "")}
        fino = re.search(r"(?i)(?:fino al|entro il) (\d{1,2} \w{4,9}(?: \d{4})?)", m[2] or "")
        avanza = re.sub(r"(?<!\S)(?:per|da|a)(?: parte di)? (?:(?:[A-ZÀ-Þ][\w'’]+ ?|(?:la |il )?(?:mia |mio )?(?:mamma|papà|nonna|nonno|zia|zio|moglie|marito|sorella|fratello|amica|amico) ?){1,3})|(?:valido )?(?:fino al|entro il) \d{1,2} \w{4,9}(?: \d{4})?|da stampare|in pdf", " ", (m[2] or "") + " ").strip()
        if avanza:
            return None
        return f("buono", vale=re.sub(r",00", "", _soldi(m[1])), per=pezzi.get("per") or pezzi.get("a") or "", da=pezzi.get("da", ""), fino=fino[1] if fino else "")
    if dopo and re.search(r"\b(?:flash ?card\w*|carte (?:per studiare|di studio|da studio)|cartoncini (?:per studiare|di studio))\b", t.split(":")[0]):
        voci = [x.strip(" .") for x in re.split(r"[;\n]" if re.search(r"[;\n]", dopo) else r",", dopo) if x.strip(" .")]
        coppie = [re.split(r"\s*(?:=|->|→|:| [-–] )\s*", v, maxsplit=1) for v in voci]
        if not all(len(p) == 2 and p[0] and p[1] for p in coppie):   # «cane dog»: due parole giuste
            coppie = [v.split() for v in voci]
        return f("carte", coppie=[(p[0].strip()[:160], p[1].strip()[:200]) for p in coppie]) if 2 <= len(coppie) <= 80 and all(len(p) == 2 for p in coppie) else None
    if dopo and re.search(r"\bcartellini\b.{0,30}\bprezz[oi]\b|\bprezzi\b.{0,20}\b(?:da esporre|per il banco)\b", t.split(":")[0]):
        voci = [re.fullmatch(r"(?:e )?([^\d:=€]{2,50}?)(?: ?[:=]| a)? ?(?:€ ?)?(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,5}(?:[,.]\d{1,2})?) ?(?:€|euro)?((?:/| al? | l['’]?)(?:kg|chilo|etto|pezzo|uno|una|litro|l|mazzo|pz))?", x.strip(" .")) for x in re.split(r"[;\n]|,\s|\se\s(?=[^\d]{2,40}\d)", dopo) if x.strip(" .")]
        if not 1 <= len(voci) <= 60 or not all(voci):
            return None
        return f("prezzi", voci=[(v[1].strip()[:1].upper() + v[1].strip()[1:], _soldi(v[2]) + (re.sub(r"^ ?(?:al? |/)", "/", v[3]).replace("/chilo", "/kg") if v[3] else "")) for v in voci])
    if dopo and (m := re.search(r"\b(linea del tempo|timeline|cronologia|programma (?:della|di) (?:giornata|gita|festa|evento|matrimonio)|scaletta(?: (?:della|di) \w+)?)\b", t.split(":")[0])):
        tempo = m[1] in ("linea del tempo", "timeline", "cronologia")
        if len(t.split(":")[0]) > 110 or not tempo and not re.search(rf"\b{_FAI}\b", t):
            return None
        q = r"(?:nel |dal |il |verso il )?(\d{1,4}(?: a\. ?C\.| d\. ?C\.)?(?:[-–/]\d{2,4})?|\d{1,2} \w{4,9} \d{4})" if tempo else r"(?:alle |ore |dalle |h )?(\d{1,2}(?:[:.]\d{2})?(?: ?[-–] ?\d{1,2}(?:[:.]\d{2})?)?)"
        voci = [x.strip(" .") for x in re.split(r"[;\n]|,\s+(?=(?:nel |dal |il |alle |ore |dalle )?\d)", dopo) if x.strip(" .")]
        trovate = [re.fullmatch(rf"(?i)(?:e |poi )?{q}\s*(?:[:=–-]|,)?\s+(.{{2,160}})", v) for v in voci]
        if not 2 <= len(trovate) <= 22 or not all(trovate):
            return None
        tappe = [((v[1] if tempo else re.sub(r"(?<=\d)\.(?=\d\d)", ":", v[1])), v[2][:1].upper() + v[2][1:]) for v in trovate]
        sue = re.search(r"(?i)(?:linea del tempo|timeline|cronologia)(?: da stampare)? (?:della|del|dell['’]|di|sulla|sul|sull['’]|dei|delle) ?([^:]{3,60}):", uno)
        if tempo:
            anno = lambda x: (-1 if re.search(r"a\. ?C", x) else 1) * int(re.search(r"\d{3,4}|\d{1,4}", x if not re.search(r"\w{4,9} \d{4}", x) else x[-4:])[0])  # noqa: E731
            tappe.sort(key=lambda p: anno(p[0]))
        titolo = (sue[1].strip()[:1].upper() + sue[1].strip()[1:]) if sue else "Linea del tempo" if tempo else m[1][:1].upper() + m[1][1:]
        return f("tappe", tappe=tappe, titolo=titolo, tempo=tempo)
    return None


def disegna(c: dict) -> tuple[S.Fogli, str, str] | None:
    q = c["quale"]
    if q == "barre":
        detto = f"Ecco il codice a barre {'EAN-' + str(len(c['codice'])) if c['ean'] else 'Code 128'} di **{c['codice']}**."
        if c.get("aggiunta"):
            detto += f" L'ultima cifra, {c['codice'][-1]}, è quella di controllo: l'ho calcolata io."
        if "sbagliata" in c:
            detto += f" Attento: come codice EAN l'ultima cifra dovrebbe essere {c['sbagliata']}, non {c['codice'][-1]}. Ricontrolla il numero; intanto l'ho fatto in un formato che lo legge com'è."
        im = _barre(c)
        foglio, _d = S._foglio()
        foglio.paste(im, ((S.LARGO - im.width) // 2, 200))
        fogli = S._uno(foglio)
        fogli.prima = im
        return fogli, f"Codice a barre {c['codice']}", detto
    if q == "buono":
        manca = [x for x, k in (("per chi è", "per"), ("da chi", "da"), ("la scadenza", "fino")) if not c.get(k)]
        return S._uno(_buono(c)), "Buono regalo", f"Ecco il buono da {c['vale']}: due copie in un foglio, da tagliare a metà." + (f" A penna scrivi {' e '.join([', '.join(manca[:-1]), manca[-1]] if len(manca) > 1 else manca)}." if manca else "")
    if q == "carte":
        return _carte(c), "Flashcard", f"Ecco {len(c['coppie'])} carte: una pagina coi fronti e una coi retri. Stampa fronte e retro girando sul lato lungo, poi ritaglia."
    if q == "prezzi":
        n = len(c["voci"])
        return _prezzi(c), "Cartellini dei prezzi", f"Ecco {n} cartellini coi prezzi, da ritagliare." if n > 1 else "Ecco il cartellino col prezzo, da ritagliare."
    if q == "tappe":
        return S._uno(_tappe(c)), c["titolo"], f"Ecco {'la linea del tempo' if c['tempo'] else 'il programma'}, con {len(c['tappe'])} tappe{' in ordine di data' if c['tempo'] else ''}."
    return None
