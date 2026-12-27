"""«Il giorno va bene quello che c'è»: quel campo non si cambia (AI vera, 27/12/2026).

Doveva anticipare l'ora di una consegna, e insieme all'ora ha scelto anche un altro giorno: l'ordine e' stato confermato per il lunedi' invece che per il martedi'. L'utente l'aveva detto.
Qui, prima di scrivere in un campo gia' pieno, si guarda se l'utente ha detto che quella cosa resta com'e'. Se il valore nuovo l'ha nominato lui, si scrive. Solo regole, sul server."""
from __future__ import annotations

import re

from . import elenco_visto, estranei, pc_pagina
from .quale_riga import liscio

# le parole con cui si dice la stessa cosa: come la chiama l'utente, e come si chiama il campo
_UGUALI = tuple(frozenset(x.split()) for x in ("giorno data date day tag datum jour dia fecha", "ora orario fascia time hour uhrzeit heure hora horario", "indirizzo via address adresse direccion endereco luogo",
                                                "telefono cellulare recapito phone mobile handy telephone telefone", "mail email posta e-mail", "nota note notes notizen", "nome nominativo name", "prezzo importo price preis prix precio preco",
                                                "quantita numero quantity menge quantite cantidad quantidade", "colore color colour farbe couleur cor", "taglia misura size grosse taille talla tamanho"))
_ART = r"(?:il|lo|la|i|gli|le|the|der|die|das|den|el|los|las|o|a|os|as|les)"
_COSA = r"([a-z][a-z-]{2,14})"
_RESTA = tuple(re.compile(p) for p in (
    rf"\b(?:{_ART} |l')?{_COSA} (?:(?:di|del|della|dell'|per)\s?[a-z]{{3,15}} )?(?:va|vanno) (?:bene|benissimo) (?:quell[oaie]|com'?\s?e'?|cosi|lo stess[oa]|l[ao] stess[oa])\b",
    rf"\b(?:{_ART} |l')?{_COSA} (?:(?:di|del|della|dell'|per)\s?[a-z]{{3,15}} )?(?:rest\w{{1,4}}|riman\w{{1,5}}) (?:quell[oaie]|com'?\s?e'?|cosi|ugual[ei]|l[oaie] stess[oaie]|invariat[oaie])\b",
    rf"\b(?:lascia|lasciami|lasciate|tieni|mantieni) (?:{_ART} |l'){_COSA} (?:quell[oaie]|com'?\s?(?:e'?|era|sono|erano)|cosi|ugual[ei]|stare|invariat[oaie])\b",
    rf"\bnon (?:mi )?(?:cambiare|cambiarmi|toccare|toccarmi|spostare|spostarmi|modificare) (?:{_ART} |l'){_COSA}\b",
    rf"\bkeep the (?:same )?{_COSA}\b", rf"\bthe {_COSA} (?:stays|remains) (?:the same|as it is)\b", rf"\bthe {_COSA} is (?:fine|ok) as it is\b", rf"\b(?:don't|do not) (?:change|touch|move) the {_COSA}\b"))
_VUOTE = frozenset("resto altro tutto cosa cose che quello quella tutti rest other same everything".split())
_MESI = frozenset("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre january february march april june july august september october november december".split())
_VUOTO = re.compile(r"(?i)^\W*(?:scegli\w*|seleziona\w*|select\w*|choose\w*|nessun\w*|none)\b.{0,30}$|^\W*$")


def _stessa(detta: str, campo: str) -> bool:
    parole = {p for p in re.findall(r"[a-z][a-z-]{2,}|ora|via", campo)}
    if detta in parole:
        return True
    return any(detta in g and parole & g for g in _UGUALI) or len(detta) >= 6 and any(p[:-1] == detta[:-1] for p in parole)


def che_cosa(chiesto) -> list[str]:
    """Le cose che l'utente vuole come sono: «il giorno va bene quello che c'e'» -> [giorno]."""
    testo = " ".join(liscio(str(chiesto or "")[:6000]).replace("’", "'").split())
    return [x for x in dict.fromkeys(m[1] for r in _RESTA for m in r.finditer(testo)) if x not in _VUOTE][:12]


# «quello grigio, eh, non quello bianco»: il bianco non si tocca. L'AI l'ha messo a zero (27/12/2026)
_NON_QUELLO = tuple(re.compile(p) for p in (
    r"\bquell[oaie] ([a-z]{3,15})[, ]{1,3}(?:(?:eh|mi raccomando|attenzione|attento|occhio|cioe|e|ma)[, ]{1,3}){0,2}non (?:quell[oaie]|il|la|lo|i|gli|le) ([a-z]{3,15})\b",
    r"\bnon quell[oaie] ([a-z]{3,15})[, ]{1,3}(?:ma )?quell[oaie] ([a-z]{3,15})\b",
    r"\bthe ([a-z]{3,15}) one[s]?[, ]{1,3}not the ([a-z]{3,15})(?: one[s]?)?\b"))


def l_altro(chiesto, campo: str, altri) -> str:
    """Quel campo e' proprio quello che l'utente ha escluso («bianco»), e fra gli altri c'e' il suo gemello («grigio»): la parola che lo dice. "" = no."""
    testo, suo = " ".join(liscio(str(chiesto or "")[:6000]).replace("’", "'").split()), set(re.findall(r"[a-z]{3,}", liscio(campo)))
    for k, r in enumerate(_NON_QUELLO):
        for m in r.finditer(testo):
            si, escluso = (m[2], m[1]) if k == 1 else (m[1], m[2])
            if escluso in suo and si not in suo and len(re.findall(rf"\b{re.escape(escluso)}\b", testo)) == 1 and any(
                    si in (p := set(re.findall(r"[a-z]{3,}", liscio(x)))) and len((p & suo) - {si, escluso}) >= 1 for x in altri):
                return escluso
    return ""


def no(stato: dict, nome: str, a: dict, chiesto=None) -> str:
    """Sta per scrivere altro in un campo che l'utente vuole com'e': quale campo, e che cosa ci resta. "" = si scrive."""
    if nome not in ("pc_browser_scrivi", "pc_scrivi_testo", "pc_browser_clicca", "pc_clicca_elemento") or not isinstance(a, dict) or not isinstance(a.get("testo"), str) or not a["testo"].strip():
        return ""
    chiesto = str(chiesto if chiesto is not None else estranei.intera(stato) or "")[:6000]
    if not (cose := che_cosa(chiesto)) and not re.search(r"(?i)\bnon quell|\bnot the\b|\bnon (?:il|la|lo|i|gli|le) ", chiesto):
        return ""
    elenco = elenco_visto._elenco(stato, nome, a)
    n, tipo, campo, dentro = elenco_visto._di_chi(elenco, a, nome in ("pc_browser_scrivi", "pc_scrivi_testo"))
    if tipo not in ("campo di testo", "area di testo", "menu a tendina") or not campo or _VUOTO.match(str(dentro or "")):
        return ""
    if pc_pagina.piano(dentro).strip() == pc_pagina.piano(a["testo"]).strip():
        return ""
    if escluso := l_altro(chiesto, campo, [v[1] for v in elenco.values() if v[1] != campo]):
        return f"«{campo[:60]}» resta «{str(dentro)[:60]}»: l'utente ha detto «non quello {escluso}», cioe' che di quello non parla"
    if not any(_stessa(c, liscio(campo)) for c in cose):
        return ""
    detto = liscio(chiesto)
    nuove = {p for p in re.findall(r"\d{1,6}|[a-z]{4,}", liscio(a["testo"])) if p not in _MESI} - set(re.findall(r"\d{1,6}|[a-z]{4,}", liscio(str(dentro))))
    if not nuove or any(re.search(rf"(?<!\w){re.escape(p)}(?!\w)", detto) for p in nuove):   # il valore nuovo l'ha detto lui
        return ""
    return f"«{campo[:60]}» resta «{str(dentro)[:60]}»: l'utente ha detto che va bene com'e'"
