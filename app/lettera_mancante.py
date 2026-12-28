"""«Infiss Verdalba» per «Infissi Verdalba»: un nome copiato male nelle righe di un foglio (AI vera, 28/12/2026).

Il foglio era giusto, tranne una lettera. L'AI ha poi riaggiunto la ditta col nome vero, e di «Infissi Verdalba» ce n'erano due. Il nome giusto sta nei documenti appena letti:
- la casella, com'e' scritta, non c'e' in nessun documento ne' nella richiesta;
- una sola parola non esiste da nessuna parte, e una sola parola dei documenti e' lei con una lettera in piu' o in meno;
- con quella parola al suo posto, tutta la casella e' scritta tale e quale in un documento.
Se manca una di queste cose non si tocca niente.

«Faregnia Tre Querce» per «Falegnameria Tre Querce» (28/12/2026) e' storpiato di piu': li' la ditta la dicono il prezzo e la data della riga (_dal_documento). Solo regole, sul server."""
from __future__ import annotations

import datetime
import difflib
import re

from . import estranei
from .quale_riga import liscio

_PAROLA = re.compile(r"[^\W\d_]{4,30}")


def _nudo(testo) -> str:
    return " ".join(liscio(str(testo or "")).split())


def _una_in_meno(corta: str, lunga: str) -> bool:
    """La stessa parola con una lettera in meno, in un punto qualunque."""
    if len(lunga) != len(corta) + 1:
        return False
    i = next((n for n, c in enumerate(corta) if c != lunga[n]), len(corta))
    return corta[i:] == lunga[i + 1:]


def _giusta(cella: str, tutto: str, vocabolario: set[str]) -> str:
    """La casella col nome giusto, o "" se non c'e' niente da correggere."""
    suo = _nudo(cella)
    if not 8 <= len(cella) <= 80 or "\n" in cella or re.search(r"\d", cella) or len(suo.split()) < 2 or suo in tutto:
        return ""
    ignote = [m for m in _PAROLA.finditer(cella) if _nudo(m[0]) not in vocabolario]
    if len(ignote) != 1:
        return ""
    m, sua = ignote[0], _nudo(ignote[0][0])
    vere = [p for p in vocabolario if len(p) >= 5 and (_una_in_meno(sua, p) or _una_in_meno(p, sua))]
    if len(vere) != 1 or not re.search(rf"(?<!\w){re.escape(' '.join(_nudo(cella[:m.start()] + vere[0] + cella[m.end():]).split()))}(?!\w)", tutto):
        return ""
    nuova = vere[0].upper() if m[0].isupper() else vere[0].capitalize() if m[0][0].isupper() else vere[0]
    return cella[:m.start()] + nuova + cella[m.end():]


def _come_scritta(parola: str, com_era: str) -> str:
    return parola.upper() if com_era.isupper() and len(com_era) > 1 else parola.capitalize() if com_era[:1].isupper() else parola


def _dal_documento(celle: list, tutto: str, carte: list) -> dict[int, str]:
    """{posto: il nome giusto}. La riga e' di un documento solo, perche' tutti i suoi numeri e tutte le sue date stanno li' e in nessun altro; il nome ha una parola sola che non esiste da nessuna parte, e una riga di
    quel documento e' uguale tranne quella parola, che comincia con la stessa lettera e le somiglia."""
    from . import una_riga_ognuno as uro   # solo qui: serve soltanto adesso
    lette = [uro._casella(c) for c in celle]
    fermi = [c for c in lette if c[0] in ("giorno", "numero")]
    if not {"giorno", "numero"} <= {c[0] for c in fermi} or not any(c[0] == "numero" and abs(c[1]) >= 10 for c in fermi):
        return {}
    suoi = [(testo, carta) for testo, carta in carte if all(uro._ci_sta(c, carta) for c in fermi)]
    if len(suoi) != 1:
        return {}
    fuori = {}
    for n, c in enumerate(celle):
        if not isinstance(c, str) or not 8 <= len(c) <= 80 or "\n" in c or re.search(r"\d", c) or (nudo := _nudo(c)) in tutto:
            continue
        sue, parole = nudo.split(), c.split()
        if not 2 <= len(sue) <= 6 or len(sue) != len(parole):
            continue
        buone = set()
        for riga in suoi[0][0].splitlines()[:80]:
            vere = _nudo(riga[:200]).split()
            if len(vere) != len(sue):
                continue
            diverse = [i for i, (a, b) in enumerate(zip(sue, vere)) if a != b]
            if len(diverse) == 1 and re.fullmatch(r"[^\W\d_]{4,30}", vere[i := diverse[0]]) and len(sue[i]) >= 4 and not re.search(rf"(?<!\w){re.escape(sue[i])}(?!\w)", tutto) and sue[i][0] == vere[i][0] \
                    and difflib.SequenceMatcher(None, sue[i], vere[i], autojunk=False).ratio() >= 0.6:
                buone.add((i, vere[i]))
        if len(buone) == 1:
            i, vera = next(iter(buone))
            fuori[n] = " ".join([*parole[:i], _come_scritta(vera, parole[i]), *parole[i + 1:]])
    return fuori


def nelle_righe(stato: dict, righe):
    """Le stesse righe, coi nomi com'erano nei documenti. Lo stesso oggetto se non cambia niente."""
    letti = list((stato.get("documenti_letti") or {}).values())[:60]
    if not letti or not isinstance(righe, list):
        return righe
    tutto = _nudo("\n".join(str(t or "")[:40_000] for t in letti) + "\n" + str(estranei.intera(stato) or "")[:6000])
    vocabolario, fatte = set(_PAROLA.findall(tutto)), {}

    def una(c):
        if not isinstance(c, str):
            return c
        if c not in fatte:
            fatte[c] = _giusta(c, tutto, vocabolario) or c
        return fatte[c]

    nuove = [{k: una(v) for k, v in r.items()} if isinstance(r, dict) else [una(c) for c in r] if isinstance(r, list) else r for r in righe[:400]] + righe[400:]
    from . import una_riga_ognuno
    carte = [(str(t or "")[:20_000], una_riga_ognuno._carta(d, str(t or ""), datetime.date.today())) for d, t in una_riga_ognuno._letti(stato)]
    for n, r in enumerate(nuove[:400]):
        chiavi = list(r) if isinstance(r, dict) else list(range(len(r))) if isinstance(r, list) else []
        if 3 <= len(chiavi) <= 20 and (giusti := _dal_documento([r[k] for k in chiavi], tutto, carte)):
            nuove[n] = {**r, **{chiavi[i]: v for i, v in giusti.items()}} if isinstance(r, dict) else [giusti.get(i, c) for i, c in enumerate(r)]
    return nuove if nuove != righe else righe


def nel_foglio(stato: dict, argomenti: dict) -> dict:
    """Prima di creare un Excel: «fogli» e «tabella»."""
    a = argomenti
    if isinstance(a.get("fogli"), list):
        fogli = [{**f, "righe": nelle_righe(stato, f["righe"])} if isinstance(f, dict) and isinstance(f.get("righe"), list) else f for f in a["fogli"]]
        a = {**a, "fogli": fogli} if fogli != a["fogli"] else a
    if isinstance(a.get("tabella"), list) and (sua := nelle_righe(stato, a["tabella"])) is not a["tabella"]:
        a = {**a, "tabella": sua}
    return a
