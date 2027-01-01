"""«Il nonno si chiama Ottorino con due t»: e «L'otorino mi disse» e' il dottore, non il nonno (1/1/2027).

Cambiando un nome in un testo il PC avvisa: «c'e' ancora «otorino», scritto in un altro modo: se va cambiato anche quello, ripeti». Un'AI piccola ripete sempre. Ma un nome si scrive con la maiuscola: con la minuscola di solito e' un'altra parola.
- nota():   al posto di quell'avviso, le righe dove sta, e che cosa sembra;
- fermo():  chi lo cambia lo stesso si ferma una volta.
Se l'utente ha scritto tutto minuscolo (dettando), non si dice niente. Solo regole, sta sul server."""
from __future__ import annotations

import re

_ANCORA = re.compile(r"C'e' ancora «([^»\n]{3,60})», scritto in un altro modo, e non l'ho toccato: se va cambiato anche quello, ripeti con «(?:cerca|al_posto_di)» scritto cosi'; se no dillo all'utente\.")


def _un_nome(cerca: str, nuovo: str, chiesto) -> bool:
    """Una parola sola con la maiuscola, cambiata in un'altra con la maiuscola, che l'utente ha scritto cosi'."""
    detto = str(chiesto or "")[:6000]
    return (bool(re.fullmatch(r"[A-ZÀ-Ý][a-zà-ÿ']{2,}", cerca) and re.fullmatch(r"[A-ZÀ-Ý][a-zà-ÿ']{2,}", nuovo)) and bool(re.search(rf"(?<!\w){re.escape(nuovo)}(?!\w)", detto))
            and not re.search(rf"(?<!\w)(?:{re.escape(nuovo.lower())}|{re.escape(cerca.lower())})(?!\w)", detto))


def _righe(parola: str, stato: dict) -> list[str]:
    come = re.compile(rf"(?<!\w){re.escape(parola)}(?!\w)")
    return list(dict.fromkeys(" ".join(r.split())[:140] for t in (stato.get("documenti_letti") or {}).values() for r in str(t or "")[:400_000].split("\n") if come.search(r)))[:4]


def nota(stato: dict, a: dict, testo, chiesto) -> str:
    """La risposta del PC, con l'avviso giusto."""
    testo, cerca, nuovo = str(testo or ""), str(a.get("cerca") or "").strip(), str(a.get("testo") or "").strip()
    m = _ANCORA.search(testo)
    if not m or m[1] != cerca.lower() or not _un_nome(cerca, nuovo, chiesto):
        return testo
    stato.setdefault("nomi_minuscoli", {})[m[1]] = nuovo.lower()
    dove = _righe(m[1], stato)
    return (testo[:m.start()] + f"«{m[1]}» con la minuscola c'e' ancora" + (f", qui: «{'»; «'.join(dove)}»" if dove else "") + f". Non l'ho toccato: un nome ha la maiuscola, e li' sembra un'altra parola. Lascialo com'e'; cambialo solo se, leggendo la frase, e' proprio {nuovo}." + testo[m.end():])


def fermo(stato: dict, azione: str, a: dict, chiesto) -> str:
    """Una volta per parola. "" = si puo'."""
    cerca, nuovo = str(a.get("cerca") or "").strip(), str(a.get("testo") or "").strip()
    if azione != "cambia_testo" or (stato.get("nomi_minuscoli") or {}).get(cerca) != nuovo.lower() or not nuovo or cerca != cerca.lower() or cerca in stato.get("minuscole_dette", ()):
        return ""
    stato.setdefault("minuscole_dette", []).append(cerca)
    dove = _righe(cerca, stato)
    return f"NON CAMBIATO ANCORA: «{cerca}» con la minuscola non sembra il nome, ma un'altra parola" + (f": «{'»; «'.join(dove)}»" if dove else "") + f". L'utente ha detto di correggere il nome, e quello e' gia' a posto. Se leggendo la frase e' proprio {nuovo.capitalize()}, ripeti la stessa chiamata; se no lascialo, e vai avanti."
