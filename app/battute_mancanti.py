"""Il copione della recita, un foglio per bambino: nel foglio di Greta mancava «Anche la mia! Nel pollaio è buio come prima» (2/1/2027, con un'AI vera).

Le battute le ricopia l'AI, e qualcuna le scappa: un bambino sul palco zitto. Il copione l'app ce l'ha: si confronta scena per scena.
- fermo(): prima che il foglio nasca. Dice quali battute mancano e dopo quale vanno; la stessa chiamata ripetuta uguale passa.
Di chi sono le battute lo dice il foglio stesso: i personaggi nominati nelle righe che non sono battute (titolo, «Personaggio: VOLPE»), o quelli che ci parlano di piu'; «TUTTI» vale per tutti. Un personaggio che in una
scena c'e' poco e' li' solo per dare la battuta prima: di lui non si dice niente. Solo regole, sul server."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio

_BATTUTA = re.compile(r"^\s{0,8}(?:[-•*]\s)?(?P<chi>[A-ZÀ-Ý][A-ZÀ-Ý0-9'’. ]{1,28}[A-ZÀ-Ý0-9.])\s?(?:\([^()\n]{1,60}\)\s?)?:\s?(?P<che>\S[^\n]{0,1200})$")
_SCENA = re.compile(r"^\W{0,6}(?:scena|atto|quadro|scene|act|szene|sc[èe]ne|escena|cena)\b", re.I)
_TUTTI = frozenset("tutti tutte coro insieme all alle tous todos everyone".split())
_NON_E_UN_NOME = re.compile(r"^(?:cue|battuta prima|prima di te|nota|note|scena|atto|personaggio|vestito|data|ore|luogo|copione di|parte di|n\.?b\.?|p\.?s\.?|attenzione|totale|oggetto)\b")
_CHIEDE = re.compile(r"\b(?:battut\w+|copion\w+|part[ei]|ruol\w+|recit\w+|personagg\w+|lines|script|rolle\w*|r[ôo]le\w*|papel\w*)\b")


def _parole(t) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", liscio(str(t or ""))))


def copione(testo) -> list[tuple[int, str, str]]:
    """[(scena, chi, la battuta)], o niente se non e' un copione."""
    fuori, scena = [], 0
    for r in str(testo or "")[:400_000].splitlines()[:8000]:
        if _SCENA.match(r):
            scena += 1
        elif (m := _BATTUTA.match(r)) and not _NON_E_UN_NOME.match(liscio(m["chi"])) and re.search(r"[a-zà-ÿ]{2}", m["che"]):
            fuori.append((scena, _parole(m["chi"]), m["che"].strip()))
    return fuori if len(fuori) >= 8 and len({chi for _s, chi, _c in fuori}) >= 3 else []


def _testo(a) -> str:
    if not isinstance(a, dict):
        return ""
    s = a.get("sezioni")
    pezzi = [str(a.get("titolo") or "")] + [f"{x.get('titolo') or ''}\n{x.get('testo') or ''}" if isinstance(x, dict) else str(x or "") for x in (s if isinstance(s, list) else [s])[:80]] + [a["testo"] if isinstance(a.get("testo"), str) else ""]
    return "\n".join(pezzi)[:300_000]


def mancano(tutto: list, testo: str) -> list[tuple[str, str, str, str]]:
    """[(chi, la battuta, chi parla prima, la battuta prima)]"""
    righe, altro = {}, []
    for r in testo.splitlines()[:6000]:
        if (m := _BATTUTA.match(r)) and not _NON_E_UN_NOME.match(liscio(m["chi"])):
            righe.setdefault(_parole(m["chi"]), set()).add(_parole(m["che"]))
        elif not re.match(r"(?i)^\W{0,6}(?:cue|prima|battuta prima)\b", r):
            altro.append(r)
    nomi = {chi for _s, chi, _c in tutto}
    if sum(len(v) for k, v in righe.items() if k in nomi) < 2:
        return []
    fuori_dialogo = f" {_parole(chr(10).join(altro))[:20_000]} "
    c_e = lambda chi, che: (p := _parole(che)) in righe.get(chi, ()) or any(len(p) > 12 and (p in x or len(x) > 12 and x in p) for x in righe.get(chi, ()))  # noqa: E731
    per: dict[tuple, list] = {}
    for k, (scena, chi, che) in enumerate(tutto):
        per.setdefault((scena, chi), []).append((k, c_e(chi, che)))
    quante = {chi: sum(len(righe.get(chi, ())) for _ in (0,)) for chi in nomi}
    primo = max(quante, key=quante.get)
    suoi = {chi for chi in nomi if f" {chi} " in fuori_dialogo and quante[chi] or chi == primo}
    sue_scene = {s for (s, chi), v in per.items() if chi in suoi and sum(ok for _k, ok in v) * 2 >= len(v)}
    fuori = []
    for (scena, chi), v in per.items():
        ha = sum(ok for _k, ok in v)
        if ha == len(v) or chi in suoi and ha * 2 < len(v) or chi not in suoi and not (chi in _TUTTI and scena in sue_scene and quante[chi]):
            continue
        fuori += [(k, chi, tutto[k][2], *(tutto[k - 1][1:] if k else ("", ""))) for k, ok in v if not ok]
    return [x[1:] for x in sorted(fuori)]


def fermo(stato: dict, a, chiesto) -> str:
    if not _CHIEDE.search(liscio(str(chiesto or "")[:4000])) or not (testo := _testo(a)).strip():
        return ""
    firma = _parole(testo)[:20_000]
    dette = stato.setdefault("battute_mancanti", [])
    if firma in dette or len(dette) >= 12:
        return ""
    for doc in list((stato.get("documenti_letti") or {}).values())[:12]:
        if (tutto := copione(doc)) and (no := mancano(tutto, testo)) and len(no) <= 15:
            dette.append(firma)
            return ("NON CREATO ANCORA: in questo foglio mancano delle battute che nel copione ci sono:\n"
                    + "\n".join(f"- {chi.upper()}: {json.dumps(che, ensure_ascii=False)}" + (f" (subito dopo {prima.upper()}: {json.dumps(sua[:120], ensure_ascii=False)})" if prima else "") for chi, che, prima, sua in no)
                    + "\nMettile al loro posto, nella loro scena, con la battuta che viene prima se la vuole, e rimanda lo stesso foglio intero. Se non gli servono, rimandalo uguale.")
    return ""
