"""«Alle uova» non e' il tedesco «alle» (tutte), e «all'aglio» non e' l'inglese «all» (27/12/2026).

Le regole che capiscono sei lingue leggevano «non è allergico alle uova» come «tutte»: la guardia che non fa toccare le caselle non nominate si spegneva, e a un bambino hanno tolto «Senza frutta secca».
senza(): il testo con «alle» e «all'» ridotti a «al», se e' scritto in italiano. Da usare prima di cercarci «tutti» in piu' lingue."""
from __future__ import annotations

import re

_ITALIANO = re.compile(r"\b(?:il|gli|che|di|del|della|dei|delle|non|una|sono|ho|nel|nella|e'|è|ogni|quell[aoei]|quest[aoei]|le (?=\w+[ei]\b))\b|\b(?:l|un|dell|nell|c)['’]", re.IGNORECASE)
_TEDESCO = re.compile(r"\b(?:und|der|das|nicht|bitte|ist|mit|ich|wir|sind|auf)\b", re.IGNORECASE)
_ALLE = re.compile(r"\b(a)ll(?:e\b(?!\s{1,3}beide)|(?=['’]|\s[aeiouh]\w))['’]?", re.IGNORECASE)


def senza(testo) -> str:
    t = str(testo or "")
    return t if _TEDESCO.search(t[:6000]) or not _ITALIANO.search(t[:6000]) else _ALLE.sub(r"\1l ", t)
