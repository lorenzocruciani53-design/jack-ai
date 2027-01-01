"""Un foglio con le righe numerate: niente numeri doppi, niente righe col numero e basta, e che cosa manca lo conta l'app (27/12/2026).

Provando Jack con un'AI vera: «16 alberi, sei li ho gia' messi io, aggiungi gli altri dalle schede, e dimmi che cosa resta da misurare». Le sette righe nuove erano giuste, e insieme ha aggiunto un'altra volta quelle che
c'erano gia' e tre col numero e nient'altro; poi ha detto che «la colonna e' vuota per quasi tutti». Un numero che c'e' gia', una riga vuota e quali caselle mancano sono conti.
- guarda(): prima di «aggiungi». dopo(): l'elenco di che cosa manca, quando ha scritto. nella_risposta(), verita(): la risposta finale.
Solo regole, sul server: vale per ogni computer. Quando non e' sicuro che quella colonna sia il numero della riga, non dice niente."""
from __future__ import annotations

import contextlib
import re

from . import argini, righe_vuote, schede_numerate, valori_mancanti

_ALTRO = re.compile(r"(?i)giorn|data\b|\bor[ae]\b|ann[oi]|mes[ei]\b|quant|et[aà]\b|prezz|import|total|punt|scort|pezz|day|date|year|month|qty|amount|price|age\b|score|"
                    r"metr[oi]\b|litr|\bkg\b|chil[oi]|peso|altezz|larghezz|lunghezz|misur|euro|€|cost|spes|telef|cellul|person|copert|ospit|taglia|cap\b|quot|sald|km\b|weight|height|phone|people|seats")
_NUMERO = re.compile(r"\s*(?:n(?:[.°]|r\.?|o\.)?\s*)?(\d{1,5})(?:[.,]0)?\s*", re.I)
_DAL_AL = re.compile(r"(?i)\b(?:dall?['’]?\s?|da |from )(\d{1,4}) (?:al?l?['’]?\s?|to )(\d{1,4})\b")
_CHE_MANCA = re.compile(r"(?i)\b(?:che (?:cosa )?|cosa |quali? |quant[ie] |chi )(?:\w{1,12} ){0,2}?(?:manc|rest|riman)\w{1,5}\b|\b(?:what|which|who)\b[^.?!\n]{0,30}\b(?:missing|left|remain)")
_DOPPI = re.compile(r"(?i)\banche se (?:ci sono|c['’]è) già\b|\bdoppi[ei]?\b|\bduplica")
MASSIMO = 40


def _n(v) -> int | None:
    m = _NUMERO.fullmatch(str(v if v is not None else "")[:20])
    return int(m[1]) if m else None


def _chiavi(righe) -> list[str]:
    """Le colonne che potrebbero essere il numero della riga: un numero diverso in ognuna. Qual e' lo dice il foglio (_foglio): un'AI mette i dati nell'ordine che le viene, e «Metri» era la prima (31/12/2026)."""
    if not isinstance(righe, list) or not righe or not all(isinstance(r, dict) and len(r) >= 2 for r in righe):
        return []
    nn = {str(k): [_n(r.get(k)) for r in righe] for k in righe[0]}
    return [k for k, v in nn.items() if not _ALTRO.search(k) and None not in v and len(set(v)) == len(v)]


_SI_CHIAMA_NUMERO = re.compile(r"(?i)\s*(?:n(?:[.°º]|r\.?|o\.?|um\.?)?|num(?:ero|ber|mer)?|id|#|cod(?:ice)?\.?|progr?(?:essivo)?\.?)\s*")   # il nome secco: «Numero figli» e «Numero civico» contano altro, e la famiglia con 3 figli non entrava mai


def _foglio(dati: bytes, a: dict, chiavi: list[str]) -> tuple[str, dict] | None:
    """(la colonna, {numero: {colonna: scritto}}) di quello che c'e' gia'. None = nessuna di quelle e' il numero della riga: sta nella prima colonna, o si chiama «Numero». «3» sotto a «Metri» non dice che Elena c'e' gia'
    (31/12/2026: la sua riga non e' mai entrata nel foglio)."""
    _libro, f, t = valori_mancanti._apri(dati, a)
    prima = min((c for c, n in t.nomi.items() if str(n or "").strip()), default=None)
    uguale = lambda n, k: str(n).strip().lower() == k.strip().lower()  # noqa: E731
    trovate = [(c, k) for c, n in sorted(t.nomi.items()) for k in chiavi if uguale(n, k) and (c == prima or _SI_CHIAMA_NUMERO.fullmatch(k))]
    if not trovate:
        return None
    c, k = trovate[0]
    fuori: dict[int, dict] = {}
    for r in t.dati:
        if r > t.ultima or not any(f.si_legge(r, x).strip() for x in t.nomi):
            continue
        n = _n(f.si_legge(r, c))
        if n is None or n in fuori:
            return None
        fuori[n] = {str(nome): f.si_legge(r, x).strip() for x, nome in t.nomi.items() if nome and x != c}
    return (k, fuori) if len(fuori) >= 2 else None


def _nei_letti(stato: dict, n: int, k: str) -> tuple[str, str]:
    """Il documento gia' letto che parla proprio di quel numero: «albero 12.txt»."""
    for dove, testo in (stato.get("documenti_letti") or {}).items():
        nome = re.split(r"[\\/]", str(dove))[-1]
        if re.search(r"\.(?:xlsx?|xlsm|csv|ods)$", nome, re.I):
            continue
        if re.findall(r"\d+", nome.rpartition(".")[0]) == [str(n)] and len(str(testo).strip()) > 12:
            return nome, " · ".join(x.strip() for x in str(testo).splitlines() if x.strip())[:300]
    return "", ""


def _riempi(stato: dict, righe: list, k: str) -> tuple[list, list[str]]:
    """«12 | platano | (vuoto) | (vuoto) | buono», e in «albero 12.txt» c'e' «altezza 15 m»: la casella col suo numero la riempie l'app (27/12/2026, un'AI vera aveva lasciato vuota anche quella, insieme alla circonferenza che
    davvero non c'era). Solo un numero, sotto lo stesso nome e con la stessa unita', scritto una volta sola nel documento di quella riga."""
    fuori, dette = [], []
    for r in righe:
        nuova = dict(r)
        if any(righe_vuote._vuota(v) for c, v in r.items() if str(c) != k) and any(not righe_vuote._vuota(v) for c, v in r.items() if str(c) != k):
            nome, testo = _nei_letti(stato, _n(r[k]), k)
            for c, v in r.items() if nome else ():
                m = re.fullmatch(r"([^()\[\]]{3,40}?) ?(?:[(\[] ?([^()\[\]]{1,8}?) ?[)\]])?", " ".join(str(c)[:400].split()))
                if str(c) == k or not righe_vuote._vuota(v) or not m:
                    continue
                trovati = {x["v"] for x in re.finditer(rf"(?i)(?:^| · ){re.escape(m[1])}\s{{0,3}}[:=]?\s{{0,3}}(?P<v>\d{{1,7}}(?:[.,]\d{{1,3}})?)\s{{0,3}}(?P<u>[^\s·]{{0,8}})(?= · |$)", testo) if x["u"].lower().strip(".") == (m[2] or "").lower().strip(".")}
                if len(trovati) == 1:
                    nuova[c] = trovati.pop()
                    dette.append(f"«{c}» della {_n(r[k])} = {nuova[c]}, da «{nome}»")
        fuori.append(nuova)
    return fuori, dette


_DALLE_SCHEDE = "\n(Le righe le ho controllate io, una per una, con la scheda del loro numero"


def dalle_schede(nota: str) -> bool:
    return nota.startswith(_DALLE_SCHEDE)


_PERSONA = re.compile(r"\s*[A-ZÀ-Ý][a-zà-ÿ'’]{1,20}(?:\s[A-ZÀ-Ý][a-zà-ÿ'’]{1,20}){1,3}\s*")


def _di_un_altra_persona(riga: dict, k: str, sua: dict) -> tuple[str, str] | None:
    """(chi ci vuole mettere, chi c'e' gia') con quel numero: due persone diverse nella stessa colonna, senza neanche una parola in comune."""
    for c, v in riga.items():
        li = next((x for n, x in sua.items() if n.strip().lower() == str(c).strip().lower()), "") if str(c) != k else ""
        if isinstance(v, str) and li and _PERSONA.fullmatch(v) and _PERSONA.fullmatch(li):
            return None if set(v.lower().split()) & set(li.lower().split()) else (v.strip(), li.strip())
    return None


def _di_un_altra_cosa(riga: dict, k: str, sua: dict) -> tuple[str, str] | None:
    """Lo stesso, per qualunque cosa: nella riga con quel numero non c'e' neanche una casella uguale. «3 | sega», e il 3 e' il martello: «c'era gia'» non e' vero."""
    if persona := _di_un_altra_persona(riga, k, sua):
        return persona
    liscia, insieme = lambda v: " ".join(re.findall(r"\w+", str(v).casefold())), []  # noqa: E731
    for c, v in riga.items():
        li = next((x for n, x in sua.items() if n.strip().lower() == str(c).strip().lower()), "") if str(c) != k else ""
        if li and not righe_vuote._vuota(v):
            if set(liscia(v).split()) & set(liscia(li).split()):
                return None
            insieme.append((str(v).strip()[:60], li.strip()[:60]))
    return next(((v, li) for v, li in insieme if re.search(r"[^\W\d_]{2}", v)), None) if len(insieme) >= 2 or len(sua) == 1 else None


async def guarda(stato: dict, a: dict, chiesto, chiedi) -> tuple[dict, str, str]:
    """(la chiamata da fare, una riga per l'esito, perche' non si scrive)."""
    stato.pop("numerate_in_attesa", None)
    righe, chiesto = a.get("righe"), str(chiesto or "")[:6000]
    if a.get("che") not in ("aggiungi", "compila") or a.get("anche_doppie") or a.get("chi_c_e") == "aggiorna" or not (chiavi := _chiavi(righe)):
        return a, "", ""
    dati, nome = await valori_mancanti._letto(a, chiedi)
    c_e = None
    if dati:
        with contextlib.suppress(Exception):   # un foglio che non si capisce: lo dice il PC
            c_e = await argini.in_corsia("documenti", _foglio, dati, a, chiavi)
    if not c_e:
        return a, "", ""
    k, c_e = c_e
    letti = stato.get("documenti_letti") or {}
    if a["che"] == "compila":   # «compila» con dieci righe che nel foglio non ci sono ancora: se le schede col loro numero le ha gia' lette, si aggiungono (27/12/2026)
        nuove = [r for r in righe if _n(r[k]) not in c_e or not all(righe_vuote._vuota(v) for c, v in r.items() if str(c) != k)]
        righe, tolte = schede_numerate.inventati(righe, k, _n, c_e, letti, chiesto)
        if tolte:
            detto = f"{'; '.join(tolte[:MASSIMO])}. Quella casella resta vuota: e' da misurare, e all'utente si dice cosi'."
            if all(righe_vuote._vuota(v) or str(c_e.get(_n(r[k]), {}).get(str(c)) or "").strip() for r in righe for c, v in r.items() if str(c) != k):
                return a, "", f"NON SCRITTO: {detto} Nel foglio non c'e' altro da riempire: rispondi all'utente."
            return {**a, "righe": righe}, f"\n(Non ho scritto {detto})", ""
        if any(_n(r[k]) in c_e for r in nuove) or not nuove or not schede_numerate.a_posto(nuove, k, _n, c_e, letti, chiesto)[1]:
            return a, "", ""
        righe, a = nuove, {**{c: v for c, v in a.items() if c != "solo_vuote"}, "che": "aggiungi", "righe": nuove}
    righe, dalle_schede = schede_numerate.a_posto(righe, k, _n, c_e, letti, chiesto)   # i dati dell'albero 4 nella riga 10, e il 4 da nessuna parte (27/12/2026)
    righe, messe = _riempi(stato, righe, k)
    if messe or dalle_schede:
        a = {**a, "righe": righe}
    piene, doppie, vuote = [], [], []
    for r in righe:
        solo = all(righe_vuote._vuota(v) for c, v in r.items() if str(c) != k)
        (doppie if _n(r[k]) in c_e and not _DOPPI.search(chiesto) else vuote if solo and not righe_vuote._LE_VUOLE_VUOTE.search(chiesto) else piene).append(r)
    altri = [(_n(r[k]), *x) for r in doppie if (x := _di_un_altra_cosa(r, k, c_e[_n(r[k])]))]
    if altri and not stato.get("numeri_di_altri"):   # «Ivo Conti, 5», e il 5 e' di Piero Pace: non c'e' gia', ha preso il numero di un altro. Prima la riga si buttava via senza dirlo (31/12/2026)
        stato["numeri_di_altri"], libero = True, max([*c_e, *(_n(r[k]) for r in piene)]) + 1
        return a, "", ("NON SCRITTO ANCORA: " + " ".join(f"nel foglio il {n} e' di «{li}», e tu ci metti «{chi}», che e' un'altra cosa." for n, chi, li in altri[:8])
                       + f" Rifai la stessa chiamata con tutte le righe, e a quell{'e' if len(altri) > 1 else 'a'} da' i primi numeri liberi, dal {libero} in poi. Se invece l'utente ha detto che quel numero adesso e' suo, cambia quella riga con «che»: «scrivi».")
    if altri:   # gliel'ha gia' detto, e insiste: si scrive, e non si perde
        nuove = [r for r in doppie if _di_un_altra_cosa(r, k, c_e[_n(r[k])])]
        doppie, piene = [r for r in doppie if not any(r is x for x in nuove)], [*piene, *nuove]
    if vuote and not stato.get("numerate_dette"):
        suoi = [(_n(r[k]), *x) for r in vuote if (x := _nei_letti(stato, _n(r[k]), k))[0]]
        if suoi:
            stato["numerate_dette"] = True
            return a, "", ("NON SCRITTO ANCORA: hai lasciato vuote delle righe che un documento ce l'hanno. " + " ".join(f"La {n} sta in «{f}»: {t}." for n, f, t in suoi[:6])
                           + f" Rifai la stessa chiamata, con {'queste righe riempite' if len(suoi) > 1 else 'quella riga riempita'}: vuota resta solo la casella che nel documento non c'e'.")
    if not piene:
        if not doppie:
            return a, "", ""   # tutte vuote: ci pensa righe_vuote.py, o le vuole cosi'
        return a, "", (f"NON SCRITTO: in «{nome}» {', '.join(str(_n(r[k])) for r in doppie[:MASSIMO])} ci sono gia'" + (f", e di {', '.join(str(_n(r[k])) for r in vuote[:MASSIMO])} non c'e' nessun dato" if vuote else "")
                       + ". Non c'e' altro da aggiungere: vai avanti, e nella risposta di' come sta il foglio." + _elenco(_manca(nome, c_e, [], k, chiesto)))
    nota = f"{_DALLE_SCHEDE}: {'; '.join(dalle_schede[:MASSIMO])}.)" if dalle_schede else ""
    nota += f"\n(Ho messo io, letto nei documenti: {'; '.join(messe[:MASSIMO])}.)" if messe else ""
    if dalle_schede and (altre := schede_numerate.diverse(c_e, letti, chiesto)):
        nota += f"\n(Nel foglio c'erano gia' e non le ho toccate, ma la scheda dice un'altra cosa: {'; '.join(altre)}. Dillo all'utente.)"
    if doppie:
        nota += f"\n(Non ho riaggiunto {', '.join(str(_n(r[k])) for r in doppie[:MASSIMO])}: c'erano gia', e sono rimasti com'erano.)"
    if vuote:
        nota += f"\n(Non ho aggiunto {', '.join(str(_n(r[k])) for r in vuote[:MASSIMO])}: c'era solo il numero, nessun dato.)"
    stato["numerate_in_attesa"] = _manca(nome, c_e, piene, k, chiesto)
    return ({**a, "righe": piene} if nota else a), nota, ""


def _manca(nome: str, c_e: dict, nuove: list, k: str, chiesto: str) -> dict:
    """{"file", "numeri": quelli che nel foglio non ci sono, "vuote": {colonna: numeri}}."""
    tutti = dict(c_e)
    colonne = list(dict.fromkeys(c for r in c_e.values() for c in r))
    for r in nuove:
        dette = {str(c).strip().lower(): v for c, v in r.items()}
        tutti[_n(r[k])] = {c: "" if righe_vuote._vuota(v := dette.get(c.strip().lower())) else str(v) for c in colonne}
    da, a = min(tutti), max(tutti)
    for m in _DAL_AL.finditer(chiesto):
        x, y = int(m[1]), int(m[2])
        if x <= da and y >= a and y - x <= 500:
            da, a = x, y
    numeri = [n for n in range(da, a + 1) if n not in tutti]
    vuote = {c: v for c in colonne if (v := sorted(n for n, r in tutti.items() if not r.get(c)))}
    return {"file": nome, "numeri": numeri if len(numeri) <= min(MASSIMO, len(tutti)) else [], "vuote": {c: v for c, v in vuote.items() if len(v) * 2 <= len(tutti) and len(v) <= MASSIMO}}


def _in_fila(nn: list[int]) -> str:
    return ", ".join(map(str, nn))


def _elenco(m: dict) -> str:
    pezzi = ([f"non ci sono i numeri {_in_fila(m['numeri'])}"] if m["numeri"] else []) + [f"«{c}» e' vuota nella riga {_in_fila(v)}" for c, v in m["vuote"].items()]
    return f"\nChe cosa manca adesso nel foglio, contato dall'app: {'; '.join(pezzi)}. Se l'utente chiede che cosa resta da fare, e' questo." if pezzi else "\nNel foglio adesso non manca niente: tutti i numeri, e tutte le caselle piene."


def dopo(stato: dict, esito: str) -> str:
    """Ha scritto davvero: da qui in poi si sa che cosa manca."""
    m = stato.pop("numerate_in_attesa", None)
    if not m or re.match(r"\s*(?:NON |Errore|FERMATO|PAUSA|L'utente NON)", str(esito)):
        return esito
    stato["numerate"] = m
    return esito + _elenco(m)


def _non_dette(stato: dict, risposta, chiesto) -> dict | None:
    m = stato.get("numerate")
    if not m or not (m["numeri"] or m["vuote"]) or not _CHE_MANCA.search(str(chiesto or "")[:6000]):
        return None
    detti = {int(x) for x in re.findall(r"(?<![\d.,/])\d{1,5}(?![\d/]|[.,]\d)", str(risposta or "")[:20_000])}
    for x, y in re.findall(r"(?i)\bdal?l?['’]?\s?(\d{1,4}) al?l?['’]?\s?(\d{1,4})\b", str(risposta or "")[:20_000]):
        detti |= set(range(int(x), min(int(y), int(x) + 500) + 1))
    return None if {*m["numeri"], *(n for v in m["vuote"].values() for n in v)} <= detti else m


def nella_risposta(stato: dict, risposta: str, chiesto) -> str:
    """Ha chiesto che cosa manca, e la risposta non lo dice, o lo dice a caso."""
    m = _non_dette(stato, risposta, chiesto)
    return "L'utente ha chiesto che cosa manca, e la risposta non lo dice giusto." + _elenco(m) + " Riscrivi la risposta con questo elenco, breve, senza dire altro che manchi." if m else ""


def verita(stato: dict, risposta, chiesto) -> str:
    m = _non_dette(stato, risposta, chiesto)
    if not m:
        return ""
    nome = m["file"].rpartition(".")[0] or m["file"]
    return "\n\n".join([*([f"Attenzione: nel foglio «{nome}» non ci sono ancora questi numeri: {_in_fila(m['numeri'])}."] if m["numeri"] else []),
                        *([f"Attenzione: nel foglio «{nome}» queste caselle sono ancora vuote: {'; '.join(f'{c} ({_in_fila(v)})' for c, v in m['vuote'].items())}."] if m["vuote"] else [])])
