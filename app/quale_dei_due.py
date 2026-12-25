"""«Segna che Conti ha pagato», e di Conti ce ne sono due (25/12/2026).

Provando Jack con un'AI vera: nel programma del condominio c'erano Conti Sara, interno 3, e Conti Paolo, interno 11. L'AI ha preso la prima, ha risposto «Yes» alla finestra di conferma e ha
detto fatto: aveva pagato Paolo. Una persona avrebbe chiesto. Qui a chiedere e' l'app, prima del gesto e senza AI, e solo quando non c'e' altro modo di saperlo:

- nella riga (o nella voce del menu, o accanto al pulsante) c'e' un nome detto dall'utente, e ce n'e' un'altra con quel nome e niente di diverso fra quello che ha detto lui;
- le parole che le distinguono («Paolo», «11») non stanno ne' nella richiesta, ne' in quello che ha scritto prima nella chat, ne' in un'altra cosa che Jack ha letto;
- vuole cambiare qualcosa: per guardare si guardano tutte e due;
- lo stato non basta a capirlo (una e' gia' «Pagata»), e non ha detto «tutti», «le fatture di», «l'ultima».

Se non ha ancora cambiato niente la domanda la scrive l'app e la richiesta finisce li'; se no la dice all'AI, che racconta anche quello che ha gia' fatto."""
from __future__ import annotations

import re

from . import controllo_finale, elenco_visto, pc_pagina
from .quale_riga import liscio

_I = re.IGNORECASE
_RIGHE = ("riga", "voce di elenco", "voce", "scelta")
_CLICCA = ("pc_clicca_elemento", "pc_browser_clicca")
_SCRIVE = ("pc_scrivi_testo", "pc_browser_scrivi")
_PEZZO = re.compile(r"[^\W\d_]{2,}|\d+")
# Parole che non dicono chi e': stanno nelle richieste e nelle caselle di tutti.
_COMUNI = frozenset("""il lo la gli le un uno una di del dello della dei degli delle da dal dalla dai in nel nella nei nelle su sul sulla sui con per tra fra che chi non anche come piu ed ma se al alla ai alle allo mi ti ci vi
                    signor signora signori sig dott dottor dottoressa avv ing prof ditta societa srl spa snc sas azienda cliente clienti fornitore paziente socio socia condomino inquilino famiglia euro eur numero num nome cognome
                    ha hanno ho e sono sta stato stata fatto fatta oggi ieri domani adesso ora poi via piazza viale corso piano interno scala camera tavolo posto programma sito pagina elenco lista tabella riga scheda gestionale
                    mr mrs ms miss the of to in on at for and has have is are was his her their this that with from paid customer client name number der die das den dem des ein eine und hat ist fur von mit herr frau le les des du
                    et a est pour avec monsieur madame el los las y ha han es para con senor senora o os as em um uma e tem senhor senhora""".split())
_TUTTI = re.compile(r"\b(?:tutt[iea]|entramb[ie]|ogni|ognun[oa]|ciascun[oa]?|qualunque|qualsiasi|both|all|every|each|beide[ns]?|jede[nrs]?|tous|toutes|chaque|les deux|tod[oa]s|amb[oa]s|cada)\b", _I)
_QUALE_LO_DICE = re.compile(r"\b(?:prim[oa]|ultim[oaie]|penultim[oa]|second[oa]|terz[oa]|quart[oa]|recent\w*|nuov[oa]|vecchi[oa]|precedent\w*|successiv[oa]|prossim[oa]|quell[oa] (?:di|del|della|con|da|in|al|che|sopra|sotto|a destra|a sinistra)|"
                            r"piu'? (?:alt|bass|car|economic|grand|piccol|giovan|anzian|vecchi|nuov|recent|lont|vicin)\w*|un[oa] (?:qualsiasi|qualunque|a caso)|a caso|first|last|latest|second|newest|oldest|recent|next|previous|any|"
                            r"erste[nrs]?|letzte[nrs]?|neueste[nrs]?|n[aä]chste[nrs]?|premi[eè]re?|derni[eè]re?|prochaine?|primer[oa]?|[uú]ltim[oa]|pr[oó]xim[oa]|primeir[oa])\b", _I)
MASSIMO = 6   # oltre, un nome cosi' non dice quasi niente: e' una parola qualunque della tabella


def _parole(t) -> set[str]:
    return {str(int(p)) if p.isdigit() and len(p) < 16 else p for p in _PEZZO.findall(liscio(str(t or ""))[:6000])}


def _radice(p: str) -> str:
    """«pagato» e «Pagata», «consegnato» e «consegnati»."""
    return p[:max(5, len(p) - 1)] if len(p) >= 6 else p


def _di_tutti(righe: dict[int, list[str]]) -> set[str]:
    """Le caselle che si ripetono in mezza tabella («Da pagare», «Attivo»): dicono com'e', non chi e'."""
    volte: dict[str, int] = {}
    for celle in righe.values():
        for c in {liscio(c) for c in celle if c}:
            volte[c] = volte.get(c, 0) + 1
    return {c for c, n in volte.items() if n >= max(3, len(righe) * 0.34)}


def _lo_sa(stato: dict, solo_sue: set[str], degli_altri: list[set[str]], nome: set[str]) -> bool:
    """Quello che distingue questa riga («Paolo», «11») l'ha detto prima l'utente, o sta in qualcos'altro che Jack ha letto insieme a quel nome, e quello delle altre no."""
    testi = [m["content"] for m in (stato.get("messages") or [])[-60:] if isinstance(m, dict) and m.get("role") == "user" and isinstance(m.get("content"), str) and not m["content"].lstrip().startswith("(")]
    testi += [str(t) for t in (stato.get("documenti_letti") or {}).values()] + [str(t) for t in (stato.get("letti_pc") or [])[-30:]]
    for t in testi:
        for r in str(t)[:20_000].splitlines():
            pp = _parole(r) if len(r) < 1500 else set()
            if nome <= pp and pp & solo_sue and not any(pp & a for a in degli_altri) and not elenco_visto._RIGA.match(r):
                return True
    return False


def _uguali(stato: dict, righe: dict[int, list[str]], numero: int, chiesto: str) -> list[int]:
    """Le righe che, per quello che ha detto l'utente, vanno bene quanto questa. [] = nessun dubbio."""
    dette = {p for p in _parole(chiesto) if p not in _COMUNI and (len(p) >= 3 or p.isdigit())}
    tutti, mia = _di_tutti(righe), righe[numero]
    chi = lambda celle: set().union(*(_parole(c) for c in celle if liscio(c) not in tutti), set())  # noqa: E731
    nome = {p for p in dette & chi(mia) if not p.isdigit()}
    di_chi = {n: chi(c) for n, c in righe.items()}
    nome = {p for p in nome if sum(p in pp for pp in di_chi.values()) <= MASSIMO}
    if not nome:
        return []
    altre = [n for n, pp in di_chi.items() if n != numero and nome <= pp and dette & pp == dette & di_chi[numero]]
    if not altre or not all(righe[n] != mia for n in altre):
        return []
    # Lo stato le distingue («Pagata», «Da pagare»), e lui ne ha parlato: ci ha gia' pensato chi sceglie.
    stati = {n: {_radice(p) for c in righe[n] if liscio(c) in tutti for p in _parole(c)} for n in (numero, *altre)}
    lui = {_radice(p) for p in dette}
    if any(stati[n] & lui != stati[numero] & lui for n in altre):
        altre = [n for n in altre if stati[n] & lui == stati[numero] & lui]
        if not altre:
            return []
    stessa_casella = all(any(liscio(a) == liscio(b) and nome <= _parole(a) for a in mia for b in righe[n]) for n in altre)
    if stessa_casella and re.search(r"\b(?:gli|i|le|dei|degli|delle|the|die|les|los|las|os|as)\s{1,3}\w{3,20}(?:\s{1,3}\w{3,20}){0,2}\s{1,3}(?:di|del|della|dei|of|von|vom|de|do|da)\b", chiesto, _I):
        return []   # «segna consegnati gli ordini di Rossi»: tutti
    solo_mie = di_chi[numero] - set().union(*(di_chi[n] for n in altre))
    if solo_mie and _lo_sa(stato, solo_mie, [di_chi[n] - di_chi[numero] for n in altre], nome):
        return []
    return altre


def _accanto(stato: dict, a: dict) -> tuple[dict[int, list[str]], int]:
    """In una pagina: «7. pulsante: Elimina (di: Conti Sara)», «9. pulsante: Elimina (di: Conti Paolo)». ({numero: [di chi e']}, quale sta per premere)."""
    testo = str((stato.get("letti_pc") or [""])[-1])
    trovate = [(int(m[1]), pc_pagina.nome_pulito(m[3]), g[1]) for m in elenco_visto._RIGA.finditer(testo[-60_000:]) if m[2] in ("pulsante", "link", "casella") and (g := re.search(r" \(di: ([^()\n]{3,200})", m[3]))]
    try:
        numero = int(a.get("numero") or 0)
    except (TypeError, ValueError):
        numero = 0
    mio = next((x for x in trovate if x[0] == numero), None)
    if not mio:
        return {}, 0
    return {n: [di] for n, nome, di in trovate if nome == mio[1]}, numero


def _descritta(celle: list[str], altre: list[list[str]], titoli: list[str], nome: set[str]) -> str:
    """«Conti Paolo (interno 11, 70,00 euro)»."""
    chi = next((c for c in celle if nome <= _parole(c)), "") or next((c for c in celle if nome & _parole(c)), celle[0])
    diverse = [i for i, c in enumerate(celle) if c and c != chi and any(i >= len(b) or liscio(b[i]) != liscio(c) for b in altre)]
    in_piu = [f"{titoli[i].lower()} {celle[i]}" if i < len(titoli) and titoli[i] and re.fullmatch(r"[\d.,/ -]{1,12}", celle[i]) else celle[i] for i in diverse]
    return " ".join(chi.split())[:70] + (f" ({', '.join(x[:40] for x in in_piu[:2])})" if in_piu else "")


_NUMERI = ("", "", "due", "tre", "quattro", "cinque", "sei")


def fermo(stato: dict, nome: str, a: dict, chiesto, tutto=None) -> str:
    """Il motivo per non fare questo gesto, o "". Lascia in stato["domanda_pronta"] la domanda da fare all'utente, se non ha ancora cambiato niente."""
    if nome not in (*_CLICCA, *_SCRIVE) or not isinstance(a, dict) or not isinstance(chiesto, str) or not isinstance(tutto := tutto if isinstance(tutto, str) and tutto.strip() else chiesto, str):
        return ""
    if _TUTTI.search(chiesto[:4000]) or _QUALE_LO_DICE.search(chiesto[:4000]) or not controllo_finale.da_fare(chiesto):
        return ""
    elenco = elenco_visto._elenco(stato, nome, a) or {}
    numero, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, bool(a.get("testo"))) if elenco else (0, "", "", "")
    titoli: list[str] = []
    if tipo == "menu a tendina":
        voci = [v for v in elenco_visto.scelte(stato, nome, a).get(pc_pagina.piano(suo)) or [] if v]
        scelta = pc_pagina.piano(a.get("testo") or a.get("voce") or "")
        righe = {k: [v] for k, v in enumerate(voci, 1)}
        numero = next((k for k, v in righe.items() if scelta and pc_pagina.piano(v[0]) == scelta), 0)
    elif a.get("testo") or nome in _SCRIVE:
        return ""
    elif tipo in _RIGHE:
        righe = {n: [c for c in (x.strip() for x in v[1].split("|"))] for n, v in elenco.items() if v[0] == tipo and v[1].strip()}
        if m := list(re.finditer(r"\(Tabella, colonne: ([^\n]{1,600})\)", str((stato.get("letti_pc") or [""])[-1])[-60_000:])):
            titoli = [t.strip() for t in m[-1][1].split("|")]
    else:
        righe, numero = _accanto(stato, a)
    if numero not in righe or len(righe) < 2 or len(righe) > 400:
        return ""
    altre = _uguali(stato, righe, numero, tutto)
    if not altre or len(altre) > MASSIMO - 1:
        return ""
    chi = {p for p in _parole(tutto) if p not in _COMUNI and not p.isdigit() and len(p) >= 3 and p in _parole(" ".join(righe[numero])) and all(p in _parole(" ".join(righe[n])) for n in altre)}
    quali = sorted([numero, *altre])
    if not chi or (chiave := frozenset(" | ".join(righe[n]) for n in quali)) in stato.setdefault("chiesto_quale", set()):
        return ""   # gliel'ho gia' chiesto, o detto: adesso decide lui
    stato["chiesto_quale"].add(chiave)
    detto = " ".join(dict.fromkeys(p for p in re.findall(r"[^\W\d_]{2,}", tutto) if liscio(p) in chi))[:60]
    belle = [_descritta(righe[n], [righe[x] for x in quali if x != n], titoli, chi) for n in quali]
    quanti = _NUMERI[len(quali)]
    from . import quale_fatto, verita   # solo qui: si appoggiano a tante altre
    if not verita._cambiano(stato) and not (stato.get("fatte_prima") or stato.get("detto_no")) and quale_fatto._in_italiano(tutto[:3000]):   # in un'altra lingua la domanda la scrive l'AI
        stato["domanda_pronta"] = (detto, quanti, belle)
    return (f"NON FATTO: l'utente ha detto solo «{detto}», e qui ce ne sono {quanti}: {'; '.join(f'«{b}»' for b in belle)}. Non scegliere tu: finisci quello che non dipende da questo, poi chiedigli quale, con queste scelte.")


def domanda(stato: dict, a_tappe: bool = False) -> str:
    """La domanda gia' scritta, da mandare all'utente al posto di un altro giro. "" = non c'e'."""
    pronta = stato.pop("domanda_pronta", None)
    if not pronta:
        return ""
    detto, quanti, belle = pronta
    testo = f"Di «{detto}» ce ne sono {quanti}, e non voglio cambiare {'quello sbagliato' if len(belle) == 2 else 'quelli sbagliati'}: per ora non ho toccato niente."
    if a_tappe:
        return f"{testo} Sono {', '.join(belle[:-1])} e {belle[-1]}. Quale intendi?"
    return f"{testo}\n\n```scelta\nQuale intendi?\n" + "\n".join(f"- {b}" for b in belle[:5]) + "\n```"
