"""Lavori lettera per lettera e piccoli elenchi: sillabe, morse da leggere e da scrivere, alfabeto farfallino, sigle, elenco puntato, tabella da «Ada 20, Leo 30», ordine dal piu' grande, colori,
frazioni a confronto, quante volte c'e' una lettera in una frase (1/1/2027). Un'AI legge le parole a pezzi, non a lettere: qui sbaglia spesso. "" se la richiesta non e' proprio questa."""
from __future__ import annotations

import math
import re
from fractions import Fraction

from .conti_detti import scritto
from .elenchi_piccoli import _MORSE, _senza_accenti
from .testi_piccoli import _blocco

_DAL_MORSE = {v: k for k, v in _MORSE.items()}
_V = "aeiouàèéìíòóùú"
_FORTI = "aeoàèéòó"
_INIZI = {"bl", "br", "cl", "cr", "dr", "fl", "fr", "gl", "gr", "pl", "pr", "tr", "vr", "ch", "gh", "gn", "qu", "th", "ph", "chr", "chl", "ghr", "ghl", "tl"}
# La «i» o la «u» qui si sente da sola: la regola dei dittonghi non basta.
_A_PARTE = {"paura": "pa-u-ra", "baule": "ba-u-le", "viale": "vi-a-le", "viaggio": "viag-gio", "via": "vi-a", "zio": "zi-o", "zia": "zi-a", "mio": "mi-o", "mia": "mi-a", "tuo": "tu-o", "tua": "tu-a", "suo": "su-o", "sua": "su-a", "due": "du-e", "dio": "di-o",
            "io": "i-o", "pio": "pi-o", "pia": "pi-a", "maria": "ma-ri-a", "farmacia": "far-ma-ci-a", "bugia": "bu-gi-a", "energia": "e-ner-gi-a", "magia": "ma-gi-a", "allegria": "al-le-gri-a", "poesia": "po-e-si-a", "zii": "zi-i", "addio": "ad-di-o",
            "leggio": "leg-gi-o", "brusio": "bru-si-o", "fruscio": "fru-sci-o", "ruggito": "rug-gi-to", "maestro": "ma-e-stro", "maestra": "ma-e-stra", "polizia": "po-li-zi-a", "pizzeria": "piz-ze-ri-a", "gelateria": "ge-la-te-ri-a", "democrazia": "de-mo-cra-zi-a",
            "biologia": "bio-lo-gi-a", "geografia": "ge-o-gra-fi-a", "fotografia": "fo-to-gra-fi-a", "follia": "fol-li-a", "compagnia": "com-pa-gni-a", "galleria": "gal-le-ri-a", "bue": "bu-e", "riunione": "riu-nio-ne", "triangolo": "tri-an-go-lo", "aiuola": "a-iuo-la", "aiuto": "a-iu-to", "aiutare": "a-iu-ta-re", "più": "più", "giù": "giù", "ciò": "ciò", "può": "può", "libreria": "li-bre-ri-a", "aria": "a-ria", "storia": "sto-ria", "memoria": "me-mo-ria", "italia": "i-ta-lia"}


def sillabe(parola: str) -> str:
    """«a-qui-lo-ne», o "" quando la divisione non si vede dalle lettere («aria» e «allegria» si scrivono uguali)."""
    p = parola.lower()
    if p in _A_PARTE:
        return _A_PARTE[p]
    if not re.fullmatch(rf"[a-z{_V}]{{2,30}}", p) or not re.search(f"[{_V}]", p) or re.search(r"[jkwxy]", p):
        return ""
    if re.search(rf"[^{_V}cgqn][iu][aeo]$", p) and not re.search(r"[aeiou][rntlmsvbdp]i[aeo]$|nz?i[aeo]$|zi[aeo]$|gli[aeo]$", p) or re.search(r"(?:gi|ci|si|ri|fi|ni|li|ti|di|zi|mi|vi|pi|bi)a$", p) and not p.endswith("glia") or re.search(r"(?:ii|[aeo][iu][aeo]?[iu]|aù|uì)", p):
        return ""   # l'accento decide, e non e' scritto
    # 1. i nuclei: vocali vicine che si dicono insieme.
    pezzi, i = [], 0
    while i < len(p):
        if p[i] not in _V:
            j = i
            while j < len(p) and p[j] not in _V:
                j += 1
            pezzi.append(("c", p[i:j]))
            i = j
            continue
        j = i
        while j < len(p) and p[j] in _V:
            j += 1
        v, nuclei, ora = p[i:j], [], ""
        for k, x in enumerate(v):
            if ora and (x in _FORTI and ora[-1] in _FORTI or x in "iu" and ora[-1] in _FORTI and k + 1 < len(v) and v[k + 1] in _V or x in "ìùíú" and ora[-1] in _V):
                nuclei.append(ora)
                ora = ""
            ora += x
        nuclei.append(ora)
        if i and p[i - 1] == "q" and len(nuclei) > 1 and nuclei[0] == "u":
            nuclei[:2] = [nuclei[0] + nuclei[1]]
        pezzi += [("v", n) for n in nuclei]
        i = j
    # 2. le consonanti in mezzo: «s» piu' consonante e i gruppi che possono cominciare una parola vanno avanti, il resto si divide.
    fuori, ora = [], ""
    for k, (tipo, x) in enumerate(pezzi):
        if tipo == "v":
            if ora and any(c in _V for c in ora):
                fuori.append(ora)
                ora = ""
            ora += x
        elif k == 0:
            ora = x
        elif k == len(pezzi) - 1:
            ora += x
        else:
            q = next((q for q in range(len(x)) if len(x[q:]) == 1 or x[q:] in _INIZI or x[q] == "s" and len(x[q:]) > 1 and x[q + 1] != "s" and (len(x[q + 1:]) == 1 or x[q + 1:] in _INIZI)), len(x) - 1)
            fuori.append(ora + x[:q])
            ora = x[q:]
    return "-".join([*fuori, ora])


_NOMI_LETTERE = {"erre": "r", "esse": "s", "emme": "m", "enne": "n", "elle": "l", "effe": "f", "acca": "h", "zeta": "z", "doppie": "", "ti": "t", "pi": "p", "bi": "b", "di": "d", "vu": "v", "cu": "q"}
_COLORI = {"rosso": "FF0000", "verde": "008000", "blu": "0000FF", "giallo": "FFFF00", "nero": "000000", "bianco": "FFFFFF", "arancione": "FFA500", "viola": "800080", "rosa": "FFC0CB", "marrone": "8B4513", "grigio": "808080", "azzurro": "007FFF", "celeste": "87CEEB", "turchese": "40E0D0", "oro": "FFD700",
           "argento": "C0C0C0", "bordeaux": "800020", "beige": "F5F5DC", "fucsia": "FF00FF", "lilla": "C8A2C8", "verde acqua": "00FFBF", "blu notte": "191970", "rosso scuro": "8B0000", "verde scuro": "006400", "verde chiaro": "90EE90"}


def _rgb(h: str) -> str:
    return ", ".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def _numero(x: str) -> float | None:
    x = re.sub(r"[€%\s]", "", x)
    if not re.fullmatch(r"-?(?:\d{1,3}(?:\.\d{3})+|\d{1,12})(?:,\d+)?|-?\d{1,12}\.\d{1,2}", x):
        return None
    return float(x.replace(".", "").replace(",", ".") if "," in x or re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", x) else x)


def _pezzi(t: str) -> list[str]:
    return [x for x in (re.sub(r"^(?:[-•*]|\d{1,3}[.)]) {0,3}", "", p.strip()).strip(" .;") for p in (t.split("\n") if "\n" in t else re.split(r"; ?|, |,(?=\D)", t))) if x]


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 6 <= len(testo) <= 3000 or "```" in testo:
        return ""
    t = testo.replace("’", "'").strip()
    if (m := re.fullmatch(r"(?i)(?:traduci|decifra|leggi|cosa (?:vuol dire|significa|dice|c'è scritto)|che (?:vuol dire|significa)|converti|decodifica)?(?: (?:dal|il|questo|in|messaggio|codice))*(?: morse)?(?: in italiano| in lettere)? ?:? ?([.\-·−–—/| ]{3,600}?)(?: (?:in italiano|dal (?:codice )?morse))?\??", t)) \
            and re.search(r"[.·]", m[1]) and re.search(r"[-−–—]", m[1]) and (len(t) > len(m[1]) + 3 or " " in m[1].strip()):
        parole = [p.split() for p in re.split(r" ?[/|] ?| {3,}", re.sub(r"[−–—]", "-", m[1].replace("·", ".")).strip())]
        lette = [[_DAL_MORSE.get(c, "") for c in p] for p in parole if p]
        return f"C'è scritto **{' '.join(''.join(p) for p in lette).upper()}**." if lette and all(all(p) for p in lette) else ""
    t = t.rstrip(" ?.!")
    t = re.sub(r"(?i)\A(?:(?:ehi|ciao|ok|scusa|senti|jack|per favore|mi|puoi) ){1,4}|,? (?:per favore|grazie)\Z", "", t)
    if m := re.fullmatch(r"(?is)(?:scrivi(?:mi)?|traduci|metti) (?:in|con il|col|con l')(?: ?codice| ?alfabeto)? ?morse ?:? ?[«\"“']?([^\n«»\"“”]{1,120}?)[»\"”']?", t):
        if re.search(r"(?i)^(?:una?|il|la|qualcosa|quest\w+|che|come)\b", m[1]):
            return ""
        parole = _senza_accenti(m[1]).split()
        if not parole or not all(c in _MORSE or c in ",.!?'" for p in parole for c in p):
            return ""
        return f"```testo\n{' / '.join(' '.join(_MORSE[c] for c in p if c in _MORSE) for p in parole)}\n```" + ("\nLa barra divide le parole." if len(parole) > 1 else "")
    if m := re.fullmatch(r"(?i)(?:scrivi(?:mi)?|traduci|metti|come si dice|di) (?:(?:con l'|in |nell')(?:alfabeto )?farfallino:? [«\"“']?([^\n«»\"“”:]{1,200}?)|[«\"“']?([^\n«»\"“”:]{1,200}?)[»\"”']? (?:in|con l'|nell')(?: ?alfabeto)? ?farfallino)[»\"”']?", t):
        base = {"à": "a", "è": "e", "é": "e", "ì": "i", "ò": "o", "ù": "u"}
        return "**" + re.sub(r"(?i)[aeiouàèéìòù]", lambda v: v[0] + "f" + base.get(v[0].lower(), v[0].lower()), m[1] or m[2]) + "**"
    if m := re.fullmatch(rf"(?i)(?:(quante) sillabe (?:ha|ci sono in|ci sono nella parola|contiene)(?: la parola| il nome)?|(?:dividi|dividimi|scrivi|divisione|separa)(?: la parola| il nome)? in sillabe(?: la parola| il nome| di)? ?:?|come si divide in sillabe(?: la parola| il nome)?) ?[«\"“']?([a-z{_V} ,]{{2,200}}?)[»\"”']?", t) \
            or re.fullmatch(rf"(?i)(?:()dividi|()come si divide|()sillabe di)(?: la parola)? [«\"“']?([a-z{_V}]{{2,30}})[»\"”']?(?: in sillabe)?", t):
        quali = [w for w in re.split(r"[ ,]+", m[m.lastindex]) if w]
        if "sillab" not in t.lower() or re.match(r"(?i)(?:una?|la|le|quest\w+|parol\w+|metric\w+|graf\w+)$", quali[0]) or not 1 <= len(quali) <= 20 or len(quali) > 1 and m[1]:
            return ""
        divise = [sillabe(w) for w in quali]
        if not all(divise):
            return ""
        if m[1]:
            n = divise[0].count("-") + 1
            return f"**{n} sillab{'a' if n == 1 else 'e'}**: {divise[0]}."
        return f"**{divise[0]}**" if len(divise) == 1 else "\n".join(f"- {d}" for d in divise) if "," in m[m.lastindex] else " / ".join(divise)
    if m := re.fullmatch(r"(?i)(?:conta )?quante volte (?:c'è|compare|appare|si ripete|trovi)(?: la lettera)? [«\"“']?([a-zà-ÿ])[»\"”']? (?:nella|in questa|in|nel|in questo) (?:frase|testo|parola) ?:? ?[«\"“']?([^\n]{1,1500}?)[»\"”']?|quante (?:volte )?(?:lettere |volte la lettera )?[«\"“']?([a-zà-ÿ])[»\"”']? (?:ci sono|ha) (?:nella|in questa|nel|in questo|la) (?:frase|testo) ?:? ?[«\"“']?([^\n]{1,1500}?)[»\"”']?", t):
        lettera, dove = (m[1] or m[3]).lower(), m[2] or m[4]
        nudo = lettera in "aeiou"
        conto = [(_senza_accenti(w) if nudo else w.lower()).count(lettera) for w in dove.split()]
        n = sum(conto)
        dentro = ", ".join(f"{w.strip('.,;:!?')} ({c})" for w, c in zip(dove.split(), conto) if c)
        return (f"La «{lettera}» c'è **{n} volt{'a' if n == 1 else 'e'}**" + (f": {dentro}" if 0 < n and len(dentro) <= 260 else "") + ".") if n else f"La «{lettera}» non c'è."
    if (m := re.fullmatch(rf"(?i)quant[ei] ({'|'.join(_NOMI_LETTERE)})(?: ci sono| si trovano| ha| contiene)? ?(?:in|nella parola|nel nome|la parola)? [«\"“']?([a-zà-ÿ]{{3,40}})[»\"”']?(?: ci sono)?", t)) and (c := _NOMI_LETTERE[m[1].lower()]):
        n = _senza_accenti(m[2]).count(c)
        return f"Nella parola «{m[2].lower()}» la «{c}» c'è **{n} volt{'a' if n == 1 else 'e'}**: {'-'.join(m[2].lower())}."
    if m := re.fullmatch(r"(?i)(?:ordina|metti|disponi)(?:mi)?(?: (?:queste|questi|le|i)(?: (?:cose|parole|nomi|voci))?)? in ordine alfabetico ([a-zà-ÿ' ]{8,300})", t):   # a voce i due punti non ci sono
        voci = m[1].split()
        if 3 <= len(voci) <= 30 and not any(re.fullmatch(r"(?i)(?:il|lo|la|i|gli|le|l|un|una|di|del|della|dei|delle|e|con|per|nel|che|da|mi[eoa]i?|quest\w+|nomi|parole|cose|tutt\w+|file|cartell\w+|contatti|canzoni)", v) for v in voci):
            return _blocco(", ".join(sorted(voci, key=lambda v: _senza_accenti(v))))
    if m := re.fullmatch(r"(?i)(?:fa(?:mmi|i)?|qual è|dammi|crea(?:mi)?|scrivi(?:mi)?) (?:l'|la |le |una |un )?(?:acronimo|sigla|iniziali) (?:di|del nome|per) ?:? ?[«\"“']?([^\n«»\"“”:,]{5,120}?)[»\"”']?", t):
        parole = [w for w in m[1].split() if not re.fullmatch(r"(?i)(?:di|del|della|dei|delle|degli|e|ed|a|al|alla|per|in|il|la|lo|i|gli|le|da|con|su|un|una|d|l)", w)]
        parole = [re.sub(r"(?i)^(?:l|d|dell|all|nell|un)'", "", w) for w in parole]
        if not 2 <= len(parole) <= 10 or not all(w[:1].isalpha() for w in parole) or re.search(r"(?i)\b(?:quest\w+|qualcosa|associazione che|azienda che)\b", m[1]) or sum(w[:1].isupper() for w in parole) < 2:
            return ""
        return f"**{''.join(w[0] for w in parole).upper()}**"
    if m := re.fullmatch(r"(?is)(?:trasforma(?:lo|li|le)?|metti(?:li|le|mi)?|scrivi(?:li|le|mi)?|fa(?:i|mmi))(?: (?:queste cose|questo|questi|queste|tutto))? (?:in |come )?(?:un )?elenco (puntato|numerato) ?:\s*(.{5,2500})", t):
        voci = _pezzi(m[2])
        if not 2 <= len(voci) <= 80 or any(len(v) > 200 or re.search(r"[.!?] ", v) for v in voci):
            return ""
        return "\n".join(f"{f'{i}.' if m[1].lower() == 'numerato' else '-'} {v[:1].upper() + v[1:]}" for i, v in enumerate(voci, 1))
    if m := re.fullmatch(r"(?i)(?:metti|scrivi|fai)(?: con)? (?:la |le |l')?(?:prima lettera|iniziale|iniziali|prime lettere)(?: in)? maiuscol[ae] ?:\s*([^\n]{2,300})", t):
        voci = m[1].split()
        if len(voci) > 6:
            return ""
        return _blocco(" ".join(re.sub(r"(^|['-])([^\W\d_])", lambda x: x[1] + x[2].upper(), w) for w in voci))
    if m := re.fullmatch(r"(?is)(?:ordina|metti in ordine|disponi)(?:li|mi)?(?: (?:questi numeri|i numeri|questi))?,? (?:(dal|in ordine|in modo) )(?:(?:numero )?(più grande|maggiore|più alto|decrescente)|(?:numero )?(più piccolo|minore|più basso|crescente))(?: (?:al più (?:piccolo|grande)|al (?:minore|maggiore)))? ?:\s*([-\d.,;€%\s]{3,1500}|.{5,2500})", t):
        giu, voci = bool(m[2]), [v.strip(" .") for v in re.split(r"[;\n]|,\s|,(?=\d+(?:,\d+){2})|(?<=\d),(?=\d{1,12},)" if re.search(r"[;\n]|, ", m[4]) else r",", m[4]) if v.strip(" .")]
        if not 2 <= len(voci) <= 200:
            return ""
        numeri = [_numero(v) for v in voci]
        if all(n is not None for n in numeri):
            return _blocco(", ".join(v for _, v in sorted(zip(numeri, voci), key=lambda x: x[0], reverse=giu)))
        coppie = [re.fullmatch(r"([^\d:=]{1,60}?) ?[:=]? ?(-?\d[\d.,]{0,14}) ?(?:€|%|euro|punti|kg|km|anni)?", v) for v in voci]
        if all(coppie) and all((k := _numero(c[2])) is not None for c in coppie):
            return "\n".join(f"{i}. {v}" for i, (_, v) in enumerate(sorted(((_numero(c[2]), v) for c, v in zip(coppie, voci)), key=lambda x: x[0], reverse=giu), 1))
        return ""
    if m := re.fullmatch(r"(?is)(?:fa(?:mmi|i)|crea(?:mi)?|metti(?:mi|li)?|scrivi(?:mi)?|prepara(?:mi)?) (?:una |in una |in )?tabella(?: (?:con|di|da))?(?: (?:questi|questi dati|i dati))? ?:?\s*([^:\n]{0,40}\d[^|]{3,2000}|[^\d\n]{1,40}[:=]? ?\d[^|]{3,2000})", t):
        voci = [re.fullmatch(r"(?:con |e )?([^\d:=]{1,40}?) ?[:=]? ?(\d[\d.,]{0,14}) ?(€|%|euro|punti|kg|anni)?", v.strip(" .,")) for v in re.split(r", |; ?|\n| e (?=[^\d,;]{1,40}\d)", m[1]) if v.strip(" .,")]
        if not 2 <= len(voci) <= 60 or not all(voci) or any(len(v[1].split()) > 4 or re.match(r"(?i)(?:righe|colonne|dal|da|di|primi|almeno|un|una)\b", v[1]) for v in voci):
            return ""
        unita = {(v[3] or "").replace("euro", "€") for v in voci}
        if len(unita) > 1:
            return ""
        u = unita.pop()
        tot = [_numero(v[2]) for v in voci]
        if None in tot:
            return ""
        return f"| Nome | {'Euro' if u == '€' else u.capitalize() if u and u != '%' else 'Percentuale' if u else 'Valore'} |\n|---|---:|\n" + "\n".join(f"| {v[1].strip()[:1].upper() + v[1].strip()[1:]} | {v[2]} |" for v in voci) + (f"\n| **Totale** | **{scritto(sum(tot))}** |" if u not in ("%", "anni") else "")
    if m := re.fullmatch(r"(?i)(?:qual è |quale è |chi è |è )?(?:la (?:frazione )?)?(?:il )?(più grande|maggiore|più piccola|più piccolo|minore) (?:tra |fra )?(\d{1,6})/(\d{1,6}) (?:e|o) (\d{1,6})/(\d{1,6})|(?:confronta )(?:le frazioni )?()(\d{1,6})/(\d{1,6}) (?:e|con) (\d{1,6})/(\d{1,6})", t):
        n = [int(x) for x in m.groups() if x and x.isdigit()]
        if not n[1] or not n[3]:
            return ""
        a, b = Fraction(n[0], n[1]), Fraction(n[2], n[3])
        sa, sb = f"{n[0]}/{n[1]}", f"{n[2]}/{n[3]}"
        if a == b:
            return f"Sono **uguali**: {sa} = {sb}."
        piccola = bool(m[1]) and m[1].lower() in ("più piccola", "più piccolo", "minore")
        vince, perde, x, y = (sa, sb, a, b) if (a > b) != piccola else (sb, sa, b, a)
        comune = math.lcm(n[1], n[3])
        su = lambda f: f"{f.numerator * (comune // f.denominator)}/{comune}"
        return f"**{vince}** è più {'piccola' if piccola else 'grande'}: con lo stesso denominatore sono {su(x)} e {su(y)}."
    if m := re.fullmatch(r"(?i)(?:(?:converti|trasforma|quanto (?:fa|è)|che colore è|dammi) )?#?([0-9a-f]{6}|[0-9a-f]{3})(?: (?:in|a) rgb)?", t):
        if "rgb" not in t.lower() or not ("#" in t or re.search(r"(?i)[a-f]", m[1]) and re.search(r"\d", m[1])):
            return ""
        h = (m[1] if len(m[1]) == 6 else "".join(c * 2 for c in m[1])).upper()
        return f"**rgb({_rgb(h)})**"
    if m := re.fullmatch(r"(?i)(?:(?:converti|trasforma|quanto (?:fa|è)) )?(?:rgb ?\(?)? ?(\d{1,3}) ?[,; ] ?(\d{1,3}) ?[,; ] ?(\d{1,3}) ?\)?(?: (?:da )?rgb)? (?:in|a) (?:hex|esadecimale|codice html|html)", t):
        n = [int(x) for x in m.groups()]
        return f"**#{''.join(f'{x:02X}' for x in n)}**" if max(n) < 256 and ("rgb" in t.lower() or "hex" in t.lower() or "html" in t.lower()) else ""
    if m := re.fullmatch(r"(?i)(?:qual è |dammi |dimmi |che )?(?:il )?codice (?:(?:hex|html|esadecimale|rgb|colore|del colore|di colore|per il|del|hex del|html del|rgb del) ){1,3}(?:colore )?([a-z ]{3,14})", t):
        if h := _COLORI.get(m[1].lower().strip()):
            return f"**#{h}**, cioè rgb({_rgb(h)})." + (" È una tonalità comune: ne esistono altre." if m[1].lower() not in ("rosso", "blu", "giallo", "nero", "bianco") else "")
    return ""
