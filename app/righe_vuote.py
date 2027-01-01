"""«Le schede degli altri sono li' accanto: mettili nel foglio» (27/12/2026).

Provando Jack con un'AI vera: aveva guardato solo il foglio, e ci ha aggiunto dieci righe col numero e nient'altro. Le schede da cui prendere i dati erano nella stessa cartella, mai aperte. Righe quasi vuote e documenti mai
aperti vuol dire che non li ha cercati: prima di scrivere li apre l'app, e glieli mette davanti. Una volta sola: se dentro non c'e' niente, le righe restano vuote come vuole lui.
Solo regole, sul server: vale per ogni computer."""
from __future__ import annotations

import re

from . import mai_aperti, mai_letti
from .quale_riga import liscio

CHIAVE = "righe_vuote"
_NIENTE = re.compile(r"\W*(?:n ?/? ?[ad]|da (?:compilare|completare|misurare|definire|inserire|verificare|scrivere)|mancante|non (?:so|disponibile|noto)|tbd|to do|unknown|unbekannt)?\W*", re.I)
_LE_VUOLE_VUOTE = re.compile(r"\brig\w{1,2} (?:\w{1,12} ){0,2}?(?:vuot|bianc)\w|\b(?:lascia\w{0,4}|tieni\w{0,4}) (?:\w{1,12} ){0,3}?(?:vuot|bianc)\w|\b(?:empty|blank) (?:rows?|lines?|cells?)\b|\bleere\w? zeile|\blignes? vides?\b|\b(?:filas?|linhas?) (?:vac|vaz)i\w", re.I)


def _vuota(v) -> bool:
    return v is None or isinstance(v, str) and bool(_NIENTE.fullmatch(v[:60]))


def _quasi_vuota(riga) -> bool:
    celle = list(riga.values()) if isinstance(riga, dict) else list(riga) if isinstance(riga, (list, tuple)) else []
    return len(celle) >= 3 and sum(map(_vuota, celle)) * 2 > len(celle)


def _foglio(a: dict) -> tuple[str, str]:
    f = a.get("file")
    f = str(f[0] if isinstance(f, list) and f else f or "").replace("\\", "/")
    li, _, nome = f.rpartition("/")
    return li or str(a.get("cartella") or "").replace("\\", "/"), nome


def _inventate(stato: dict, a: dict, chiesto) -> bool:
    """Righe piene di misure che nessuno ha detto e Jack non ha letto (27/12/2026: altezze e circonferenze di nove alberi, con le schede accanto ancora chiuse)."""
    numeri = mai_letti._da_scrivere("pc_foglio", a)
    if len(numeri) < 3:
        return False
    saputi = mai_letti._saputi(stato, str(chiesto or ""))
    return sum(not n & saputi for n in numeri) * 2 >= len(numeri)


def dove(stato: dict, nome: str, a: dict, chiesto, inventate: bool = False) -> str:
    """La cartella coi documenti da aprire prima di scrivere queste righe. "" = si scrive."""
    righe = a.get("righe")
    if nome != "pc_foglio" or a.get("che") not in ("aggiungi", "compila", "foglio") or not isinstance(righe, list) or len(righe) < 2:
        return ""
    vuote = sum(map(_quasi_vuota, righe[:200])) * 2 > len(righe[:200]) and not _LE_VUOLE_VUOTE.search(liscio(str(chiesto or "")[:6000]))
    if not mai_aperti.contano_tutti(chiesto) or not (_inventate(stato, a, chiesto) if inventate else vuote):
        return ""
    li, suo = _foglio(a)
    if not li or li in stato.setdefault(CHIAVE, []) or any(liscio(d.replace("\\", "/")).rpartition("/")[0] == liscio(li) and liscio(mai_aperti._nome(d)) != liscio(suo) for d in stato.get("documenti_letti") or ()):
        return ""
    stato[CHIAVE].append(li)
    return li


_UNA_CARTELLA = re.compile(r"(?m)^- ([^\n/]{1,80})/(?! \(vuota\))")


def dentro(li: str, testo: str, chiesto) -> str:
    """«Le schede degli altri sono li' accanto, in Schede»: accanto al foglio c'e' solo la cartella. Quella che ha detto lui; se non ne ha detta nessuna, l'unica. "" = non si sa quale."""
    tutte, detto = _UNA_CARTELLA.findall(str(testo or "")[:20_000])[:200], liscio(str(chiesto or "")[:6000])
    sue = [c for c in tutte if re.search(rf"(?<!\w){re.escape(liscio(c))}(?!\w)", detto)]
    return f"{li}/{(sue or tutte)[0]}" if len(sue or tutte) == 1 else ""


def quali(stato: dict, li: str, a: dict) -> list[str]:
    suo = liscio(_foglio(a)[1])
    c = stato[mai_aperti.CHIAVE][li]
    c["file"] = [f for f in c["file"] if liscio(f) != suo]
    c["giri"] = max(1, c["giri"])
    return mai_aperti._restano(stato, li)[:mai_aperti.QUANTI]


def fermo(li: str, letti: str, nota: str, a: dict | None = None) -> str:
    righe = [r for r in (a or {}).get("righe") or [] if isinstance(r, (dict, list, tuple))][:200]
    perche = "quei numeri non te li ha detti l'utente e non li hai letti da nessuna parte, e non si inventano" if righe and sum(map(_quasi_vuota, righe)) * 2 <= len(righe) else "quelle righe sono quasi vuote"
    return (f"NON SCRITTO ANCORA: {perche}; in «{li}» ci sono documenti che non avevi mai aperto. Li ho aperti io:\n\n{letti}\n{nota}\n"
            "Adesso rifai la chiamata, con dentro i dati che servono di questi. Quello che non sta scritto da nessuna parte lascialo vuoto, e dillo all'utente: non aggiungere righe per cose che nei documenti non ci sono, se non le ha chieste.")
