"""Le schede col numero («Albero 4», «Numero 11: platano, alto 17 metri»), lette dall'app: ogni riga nuova del foglio prende i dati della sua (27/12/2026).

Provando Jack con un'AI vera: sette alberi da mettere in un foglio, e i dati dell'albero 4 sono finiti nella riga 10; il 4, il 7 e l'8 non c'erano. Un'altra volta le righe erano giuste, e una scritta male le ha perse
tutte. Quale scheda parla di quale numero, e quanto fa 2,18 m in centimetri, sono cose che non si indovinano: si leggono.

Solo regole, sul server. Una scheda di cui si capisce meno di due colonne non conta, e due schede che si contraddicono nemmeno: li' resta quello che ha scritto l'AI."""
from __future__ import annotations

import re

from .quale_riga import liscio

_TESTA = re.compile(r"(?i)^[ \t*#•-]{0,6}(?P<che>[^\W\d_]{1,16})?[ \t]{0,3}(?:(?:n|nr|num|numero|no)?[.°]?[ \t]{0,3})?[:=#]?[ \t]{0,3}(?P<n>\d{1,4})[ \t]{0,3}(?:[:.)–-][ \t]{1,3}(?P<resto>[^\n]{0,400}))?$")
_NUMERO = frozenset("n nr num numero no number nummer numéro".split())
_ETICHETTA = re.compile(r"([^\W\d_]{2,20}(?:[ '’][^\W\d_]{1,20}){1,4})\s{0,3}[:=]\s{0,3}")
_COLONNA = re.compile(r"([^()\[\]]{2,40}+)(?:[(\[]([^()\[\]]{1,16}+)[)\]])?")
_QUANTO = re.compile(r"(?<![\d.,])([1-9]\d{0,2}(?:\.\d{3})+(?:,\d{1,2})?|[1-9]\d{0,2}(?:,\d{3})+\.\d{1,2}|\d{1,7}(?:[.,]\d{1,3})?)(?![.,]?\d)\s{0,3}([^\W\d_]{0,12}|€|%)")
_MISURE = {"mm": ("l", 0.001), "millimetri": ("l", 0.001), "cm": ("l", 0.01), "centimetri": ("l", 0.01), "m": ("l", 1.0), "mt": ("l", 1.0), "metri": ("l", 1.0), "metro": ("l", 1.0), "km": ("l", 1000.0), "chilometri": ("l", 1000.0),
           "g": ("p", 0.001), "gr": ("p", 0.001), "grammi": ("p", 0.001), "kg": ("p", 1.0), "chili": ("p", 1.0), "chilo": ("p", 1.0), "q": ("p", 100.0), "quintali": ("p", 100.0)}
_UN_FOGLIO = re.compile(r"(?i)\.(?:xlsx?|xlsm|csv|ods)$")
_SOLO_ALCUNI = re.compile(r"(?i)\b(?:sol[oaie]|soltanto|solamente|only|tranne|tolt[oaie]|escluso|except)\b")


# «Modulo 3», «scheda 2», «foto 5»: e' il posto della carta nella pila, non il numero della cosa. Un foglio di soci con le tessere dal 31 in poi si riempiva di tessere 1, 2, 3 (31/12/2026)
_LA_CARTA = re.compile(r"(?:modul|sched|foto|pag|allegat|documen|file|scan|img|image|form|iscrizion|ricevut|scontrin|fattur|bollett|letter|mail|fogli|copia|page|doc|receipt|invoice|formular|blatt|seite|fiche|hoja|ficha)")
_NOME_DI_NUMERO = re.compile(r"(?:n|nr|no|num|numero|number|nummer|id|cod|codice|progr|progressivo|#)?[.°º#]*")


def _senza_punti(n: str) -> str:
    """«12.345,50» = 12345,50, e non 12 e 345 (31/12/2026, controllo del codice)."""
    if re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3})+(?:,\d{1,2})?", n):
        return n.replace(".", "")
    return n.replace(",", "").replace(".", ",") if re.fullmatch(r"[1-9]\d{0,2}(?:,\d{3})+\.\d{1,2}", n) else n


def _continuano(dai_nomi: set[int], c_e: dict) -> set[int]:
    """Il numero nel nome del file e' quello della riga solo se va avanti da dove il foglio e' arrivato: «visita 12» in un foglio di due righe e' il giorno della visita (31/12/2026, controllo del codice)."""
    fuori, fin_qui = set(), max(c_e, default=0)
    for n in sorted(dai_nomi):
        if n in c_e or n <= fin_qui + 3:
            fuori.add(n)
            fin_qui = max(fin_qui, n)
    return fuori


def _numerati_cosi(fuori: dict, chi: dict[int, str], k, c_e: dict, dai_nomi: set[int]) -> dict:
    """Solo le schede il cui numero e' davvero quello della riga: la colonna si chiama «N.» e la scheda e' della cosa («barca 4»), o tutte e due dicono «Posto», o quelle che nel foglio ci sono gia' dicono le stesse cose."""
    k = liscio(str(k)).strip()
    in_comune = [n for n in fuori if n in c_e]
    tornano = [n for n in in_comune if any(str(c_e[n].get(c) or "").strip() and _uguali(c_e[n][c], v) for c, v in fuori[n][0].items())]
    if in_comune and 2 * len(tornano) >= len(in_comune):
        return fuori
    vale = lambda parola: not parola or (parola[:4] == k[:4] or not _LA_CARTA.match(parola) and _NOME_DI_NUMERO.fullmatch(k.replace(" ", "")))  # noqa: E731
    avanti = _continuano({n for n in dai_nomi if n in fuori}, c_e)
    return {n: x for n, x in fuori.items() if vale(p := chi.get(n, "")) and (n not in dai_nomi or n in avanti or p and p[:4] == k[:4])}


def di_numeri(c_e: dict) -> frozenset:
    """Le colonne del foglio dove finora ci sono solo numeri."""
    scritti = {c: [str(r[c]) for r in c_e.values() if str(r.get(c) or "").strip()] for c in {c for r in c_e.values() for c in r}}
    return frozenset(c for c, vv in scritti.items() if vv and all(re.fullmatch(r"\s*\d{1,7}(?:[.,]\d{1,3})?\s*", v) for v in vv))


def _colonne(nomi, numeri=frozenset()) -> dict[str, tuple[str, str]]:
    """{colonna: (le prime tre lettere, l'unita')}. {} = due colonne cominciano uguale, e non si distinguono. numeri: le colonne di soli numeri; senza un'unita' nel nome vale «#»."""
    fuori = {}
    for c in nomi:
        m = _COLONNA.fullmatch(str(c)[:80].strip())
        if not m or len(radice := re.sub(r"[^a-z]", "", liscio(m[1]))[:3]) < 3 or any(radice == r for r, _u in fuori.values()):
            return {}
        fuori[str(c)] = (radice, liscio(m[2] or "").strip(". ") or ("#" if str(c) in numeri else ""))
    return fuori


_VA_AVANTI = re.compile(r"(?i)\s{0,3}(?:[^\W\d_]{1,12}\s{1,2}(?:e|ed)\s{1,2}(?:mezz|\d|un[ao]?\b|due|tre|quarant|cinquant|sessant|settant|ottant|novant)|(?:e|ed)\s{1,2}(?:mezz|\d|un|tre)|[:/+x×*–-]\s{0,2}\w|bis\b|ter\b|quater\b|\d)")


# quello che viene dopo il numero lo cambia: «5mila», «5 euro 50», «7 euro e venti», «3 metri più 2 di ingresso», «4 stelle su 5», «15 euro l'ora», «1° piano» (1/1/2027)
_UN_ALTRO_NUMERO = re.compile(r"(?i)\d|\b(?:mezz\w|quart[oi]|un[oa]?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici|tredici|quattordici|quindici|sedici|diciassette|diciotto|diciannove|vent\w*|trent\w*|quarant\w*|cinquant\w*|sessant\w*|settant\w*|ottant\w*|novant\w*|"
                              r"cent(?:o|inai\w|esim\w)?|mill[ei]|mila|milion[ei]|miliard[oi]|virgola|half|thousand|million)\b")
_LO_CAMBIA = re.compile(r"(?i)[+×*/%°ªº:²³]|\b(?:pi[uù]|meno|per|x|su|al|alla|allo|a|ogni|cadaun\w|cad|bis|ter|quater|plus|minus|per|each)\b|\b(?:l|all|un)['’]")
_UN_COMMENTO = re.compile(r"\s{0,3}[(\[]|\s[-–—]\s|[,;]\s")


def _altro_dopo(coda: str) -> bool:
    c = _UN_COMMENTO.search(coda)
    detto, commento = (coda[:c.start()], coda[c.start():]) if c else (coda, "")
    return bool(_UN_ALTRO_NUMERO.search(detto) or _LO_CAMBIA.search(detto) or _UN_ALTRO_NUMERO.search(commento))


def _valore(testo: str, unita: str) -> str:
    """«17 metri» in una colonna in metri = 17; «2,18 m» in una in centimetri = 218. "" = non c'e' un numero, o e' un'altra misura."""
    testo = testo.strip(" .:=")
    if not unita:
        return testo if 0 < len(testo) <= 60 else ""
    m = _QUANTO.search(testo)
    if not m or not re.fullmatch(r"(?i)(?:di|circa|è|e'|=|~)?\s*", testo[:m.start()]):
        return ""
    detta = liscio(m[2]).strip(". ")
    if _altro_dopo(testo[m.end(1):]) or not detta and re.fullmatch(r"\d{1,2}\.\d\d", m[1]):   # «18.30» puo' essere un'ora
        return ""
    if _VA_AVANTI.match(testo, m.end(1)):   # «7:30», «5 e mezza», «0773 555070», «12/B», «7 bis», «3 + 2 di ingresso»: preso solo il primo numero, il dato giusto dell'AI diventava sbagliato (31/12/2026, controllo del codice)
        return ""
    if not detta or unita in ("#", detta):
        return _senza_punti(m[1])
    (da, x), (a, y) = _MISURE.get(detta, ("", 1.0)), _MISURE.get(unita, ("?", 1.0))
    if da != a:
        return ""
    v = round(float(_senza_punti(m[1]).replace(",", ".")) * x / y, 3)
    return str(int(v)) if v == int(v) else str(v).replace(".", ",")


def _campi(testo: str, colonne: dict[str, tuple[str, str]]) -> dict[str, str]:
    """Una scheda, nelle colonne del foglio. Quello che non ha un nome davanti («platano») va nell'unica colonna di parole rimasta."""
    fuori, senza, a_meta, prima = {}, [], set(), ""
    for sep, pezzo in re.findall(r"(\n|;\s|,\s|^)((?:(?!\n|;\s|,\s).)*)", testo[:1500]):
        pezzo, prima, dopo_di = pezzo.strip(" \t.*•-"), "", prima
        m = re.match(r"([^\W\d_]{2,20})\s{0,3}[:=]?\s{0,3}", pezzo)
        c = next((c for c, (r, _u) in colonne.items() if m and liscio(m[1])[:3] == r), None)
        lunga = _ETICHETTA.match(pezzo) if c else None   # «Data di nascita: 12/05/1988»: l'etichetta e' tutta quella, e «di nascita» non e' la data (31/12/2026)
        if lunga and not {*liscio(lunga[1]).split()[1:]} <= {*re.findall(r"\w+", liscio(c))}:
            continue   # «Data di iscrizione» non e' la «Data di nascita»
        if c and re.search(r"\s(?:e|ed|and|und|et|y)\s|[/+&]", liscio(c)) and len(re.findall(r"\w+", liscio(lunga[1] if lunga else m[1]))) < 2:
            a_meta.add(c)
            continue   # «Cognome: Testa» e' mezza casella di «Cognome e nome»: resta quello che ha scritto l'AI
        m = lunga or m
        if c is None and sep.startswith(",") and dopo_di and pezzo and not lunga and not re.match(r"[^\n:=]{2,40}[:=]", pezzo):   # «Indirizzo: via Roma 12, Pisa»
            fuori[dopo_di] = f"{fuori[dopo_di]}, {pezzo}"[:120]
            prima = dopo_di
        elif c is None:
            senza += [pezzo] if pezzo else []
        elif c not in fuori:
            fuori[c] = _valore(pezzo[m.end():], colonne[c][1])
            prima = c if not colonne[c][1] and re.search(r"[^\W\d_]{2}\D*\d", fuori[c]) and re.search(r"[:=]\s*$", pezzo[:m.end()]) else ""
    mute = [c for c, (_r, u) in colonne.items() if not u and c not in fuori]
    senza = [x for x in senza if not _LA_CARTA.match(liscio(x))]   # «Modulo di iscrizione» non e' un nome
    if len(mute) == 1 and mute[0] not in a_meta and senza and re.fullmatch(r"[^\W\d_]+(?:[ '’][^\W\d_]+){0,2}", senza[0]):
        fuori[mute[0]] = senza[0]
    return {c: v for c, v in fuori.items() if v}


def schede(documenti: dict, colonne, chiesto, numeri=frozenset(), k=None, c_e: dict | None = None) -> dict[int, tuple[dict[str, str], str, str]]:
    """{numero: (i valori nelle colonne, il testo della scheda, il documento)}. colonne: quelle del foglio, senza il numero. k, c_e: la colonna del numero e quello che nel foglio c'e' gia'."""
    colonne, detto = _colonne(colonne, numeri), liscio(str(chiesto or "")[:6000])
    fuori: dict[int, tuple] = {}
    contese: set[int] = set()
    dai_nomi: set[int] = set()
    chi: dict[int, str] = {}   # di che cosa e' il numero: «barca», «modulo»
    if len(colonne) < 2:
        return {}
    for dove, testo in list((documenti or {}).items())[:80]:
        nome = re.split(r"[\\/]", str(dove))[-1]
        if _UN_FOGLIO.search(nome):
            continue
        pezzi: list[list] = []
        for riga in str(testo or "")[:20_000].splitlines():
            m = _TESTA.match(riga) if len(riga) < 460 else None
            che = liscio(m["che"] or "") if m else ""
            if m and (che in _NUMERO or not che or len(che) >= 4 and che[:-1] in detto + liscio(nome)) and not any(che[:3] == r for r, _u in colonne.values() if che):
                pezzi.append([int(m["n"]), [m["resto"] or ""], "" if che in _NUMERO else che])
            elif pezzi:
                pezzi[-1][1].append(riga)
        if not pezzi and len(nn := re.findall(r"\d+", nome.rpartition(".")[0])) == 1 and len(nn[0]) <= 4 and not 1900 <= int(nn[0]) <= 2100:   # «rilievo 2025» e' un anno
            dai_nomi.add(int(nn[0]))
            pezzi = [[int(nn[0]), str(testo or "").splitlines(), next(iter(re.findall(r"[^\W\d_]{2,}", liscio(nome.rpartition(".")[0]))), "")]]
        for n, righe, parola in pezzi:
            intero = "\n".join(righe)
            campi = _campi(intero, colonne)
            if len(campi) < 2:
                continue
            if n in fuori and fuori[n][0] != campi:
                contese.add(n)
            fuori.setdefault(n, (campi, intero, nome))
            chi.setdefault(n, parola)
    fuori = {n: x for n, x in fuori.items() if n not in contese}
    return fuori if k is None else _numerati_cosi(fuori, chi, k, c_e or {}, dai_nomi)


def _uguali(a, b) -> bool:
    x, y = (_senza_punti(re.sub(r"\s?(?:€|euro)$", "", liscio(str(v if v is not None else "")).strip(" ."))) for v in (a, b))
    try:
        return float(x.replace(",", ".")) == float(y.replace(",", "."))
    except ValueError:
        return x == y


def a_posto(righe: list[dict], k: str, numero, c_e: dict, documenti: dict, chiesto) -> tuple[list[dict], list[str]]:
    """(le righe nuove coi dati della loro scheda, che cosa e' cambiato). Le righe che nel foglio ci sono gia' non si toccano.
    numero: da «N. 4» a 4. c_e: {numero: {colonna: scritto}} di quello che nel foglio c'e' gia'."""
    colonne = list(dict.fromkeys([*(c for r in c_e.values() for c in r)]))
    lette = schede(documenti, colonne, chiesto, solo_numeri := di_numeri(c_e), k, c_e)
    if len([n for n in lette if n not in c_e]) < 2:
        return righe, []
    loro, misure = {c.strip().lower(): c for c in colonne}, {c for c, (_r, u) in _colonne(colonne, solo_numeri).items() if u}
    fuori, dette = [], []
    for r in righe:
        n, suoi = numero(r.get(k)), {str(c): v for c, v in r.items() if str(c) != k and str(v if v is not None else "").strip()}
        if n in c_e:
            fuori.append(r)
            continue
        if n not in lette:
            altra = next((m for m, (campi, _t, _d) in lette.items() if len(suoi) >= 2 and all(_uguali(v, campi.get(loro.get(c.strip().lower(), c), "\x00")) for c, v in suoi.items())), None)
            if altra is None:
                fuori.append(r)
            else:
                dette.append(f"la riga {n} aveva i dati della scheda {altra}: tolta")
            continue
        campi, testo, nome = lette[n]
        nuova, cambiate = dict(r), []
        for c in colonne:
            suo = next((x for x in r if str(x).strip().lower() == c.strip().lower()), c)
            v = str(r.get(suo) if r.get(suo) is not None else "").strip()
            if v and c in campi and c not in misure and liscio(v) in liscio(testo) and (liscio(v).startswith(liscio(campi[c])) or liscio(campi[c]).startswith(liscio(v))):   # «via Roma 12, Pisa»: tutta, o quanto basta
                continue
            if c in campi and not _uguali(v, campi[c]) and (not v or liscio(v) not in liscio(testo) or re.search(r"\d", campi[c])):
                nuova[suo] = campi[c]
                cambiate.append(f"«{c}» = {campi[c]}")
            elif c in misure and c not in campi and v and not re.search(r"\d", v):   # «non presa» sotto «Circonferenza (cm)»: la casella resta vuota, e finisce fra quelle da misurare
                nuova[suo] = ""
                cambiate.append(f"«{c}» vuota («{v[:30]}»)")
        fuori.append(nuova)
        if cambiate:
            dette.append(f"riga {n}, da «{nome}»: {', '.join(cambiate)}")
    ci_sono = {numero(r.get(k)) for r in fuori}
    if not _SOLO_ALCUNI.search(str(chiesto or "")[:6000]):
        for n in sorted(lette):
            if n not in c_e and n not in ci_sono:
                fuori.append({k: str(n), **{c: lette[n][0].get(c, "") for c in colonne}})
                dette.append(f"aggiunta la {n}, da «{lette[n][2]}»")
    return (sorted(fuori, key=lambda r: numero(r.get(k)) or 0), dette) if dette else (righe, [])


def inventati(righe: list[dict], k: str, numero, c_e: dict, documenti: dict, chiesto) -> tuple[list[dict], list[str]]:
    """(le righe senza quello che la loro scheda non dice, che cosa e' stato tolto). La circonferenza della 12 nessuno l'ha misurata, e un'AI ci ha messo il 127 della 9 (27/12/2026). Si guardano solo le righe del foglio con la
    loro scheda, le caselle ancora vuote e le misure; un numero detto dall'utente resta."""
    colonne = list(dict.fromkeys([*(c for r in c_e.values() for c in r)]))
    lette = schede(documenti, colonne, chiesto, solo_numeri := di_numeri(c_e), k, c_e)
    if len(lette) < 2:
        return righe, []
    loro, misure = {c.strip().lower(): c for c in colonne}, {c for c, (_r, u) in _colonne(colonne, solo_numeri).items() if u}
    fuori, tolte = [], []
    for r in righe:
        n, nuova = numero(r.get(k)), dict(r)
        for suo, v in r.items() if n in c_e and n in lette else ():
            c, scritto = loro.get(str(suo).strip().lower()), str(v if v is not None else "").strip()
            if str(suo) == k or c not in misure or not re.search(r"\d", scritto) or c in lette[n][0] or str(c_e[n].get(c) or "").strip():
                continue
            cifre = re.search(r"\d+", scritto)[0]
            if any(re.search(rf"(?<!\d){cifre}(?!\d)", str(t)) for t in (lette[n][1], chiesto or "")):
                continue
            nuova[suo] = ""
            tolte.append(f"«{c}» della {n}: in «{lette[n][2]}» non c'e', e {scritto[:20]} non e' suo")
        fuori.append(nuova)
    return (fuori, tolte) if tolte else (righe, [])


def diverse(c_e: dict, documenti: dict, chiesto) -> list[str]:
    """«Quelli che ci sono gia' non toccarli», e la scheda del 9 dice un'altra misura: si lascia, ma si dice."""
    colonne = list(dict.fromkeys(c for r in c_e.values() for c in r))
    return [f"{n}: nel foglio «{c}» e' {r[c]}, in «{x[2]}» e' {x[0][c]}" for n, x in sorted(schede(documenti, colonne, chiesto, di_numeri(c_e)).items()) if (r := c_e.get(n))
            for c in colonne if r.get(c) and x[0].get(c) and re.search(r"\d", x[0][c]) and not _uguali(r[c], x[0][c])][:6]
