"""«Dal meno caro al più caro, poi scrivimi la lettera per la ditta che costa meno» (27/12/2026, con un'AI vera).

Il foglio era giusto e in fila, e la lettera pure. Poi l'AI ha rimesso il foglio in ordine alfabetico, e ha scritto un'altra lettera d'accettazione alla ditta piu' cara di tutte.
- segna():       il foglio appena creato: la colonna su cui sta in fila, e quanto chiede ognuno;
- non_riordina(): quel foglio e' gia' nell'ordine detto dall'utente, e sta per metterlo in un altro;
- a_chi():       una lettera per un'altra ditta, quando l'utente la vuole per quella che costa meno.
Solo regole, sul server. Se i prezzi non si leggono, sono pari, o l'utente non l'ha detto cosi', non si dice niente."""
from __future__ import annotations

import json
import re

from . import ordine_chiesto
from .quale_riga import liscio

_CHI = r"(?:ditta|impresa|azienda|societa'?|fornitore|negozio|officina|artigiano|albergo|hotel|agenzia|compagnia|palestra|scuola|campeggio|banca|offerta|preventivo|quell[oa]|firm|company|supplier|shop|quote|offer|one|hotel|firma|anbieter|entreprise|devis|empresa|proveedor|fornecedor)"
_COSTA_MENO = re.compile(rf"\b{_CHI}\b[^.;!?\n]{{0,60}}?\b(?:che|who|that|which|die|qui|que)\s(?:[^\W\d_]{{1,12}}\s){{0,4}}?(?:costa(?:no)? (?:di )?meno|chiede (?:di )?meno|spend\w{{2,6}} (?:di )?meno|costs? (?:the )?least|is (?:the )?cheapest|am wenigsten kostet|coute le moins|cuesta menos|custa menos)\b|"
                         rf"\b{_CHI} (?:piu economic\w|meno car\w|piu a buon mercato|col prezzo piu basso|con il prezzo piu basso|moins ch\w{{2,4}}|mas barat\w|mais barat\w)\b|\b(?:cheapest|least expensive|billigsten?|gunstigsten?) {_CHI}\b")
_LETTERA = re.compile(r"\b(?:letter[ae]|mail|email|e-mail|messaggio|risposta|accettazione|conferma|letter|message|brief|lettre|carta|scriv\w{1,5}|write)\b")
_IL_PREZZO = re.compile(r"\b(?:prezz|cost|total|import|price|amount|preis|prix|prec|euro)")


def _nudo(t) -> str:
    return " ".join(liscio(str(t)).replace("'", " ").split())


def _la_vuole_per_lui(chiesto) -> bool:
    """La lettera e «la ditta che costa meno» nella stessa frase."""
    return any(_LETTERA.search(f) and _COSTA_MENO.search(f) for f in re.split(r"[.;!?\n]", _nudo(str(chiesto or "")[:6000].replace("\n", " . ").replace(". ", " . "))))


def _tavole(argomenti: dict) -> list[list]:
    lista = lambda x: x if isinstance(x, list) else []  # noqa: E731
    return [t for t in [*(f.get("righe") for f in lista(argomenti.get("fogli")) if isinstance(f, dict)), argomenti.get("tabella")]
            if isinstance(t, list) and len(t) > 2 and all(isinstance(r, list) and len(r) == len(t[0]) for r in t)]


def _excel(stato: dict) -> list[str]:
    return [n for n in stato.get("messi_sul_pc") or {} if str(n).lower().endswith((".xlsx", ".xls"))]


def segna(stato: dict, argomenti: dict, chiesto) -> None:
    """Un foglio Excel appena creato."""
    tavole = _tavole(argomenti) if isinstance(argomenti, dict) else []
    if len(tavole) != 1:
        return
    testa, corpo = tavole[0][0], [r for r in tavole[0][1:] if not any(isinstance(c, str) and ordine_chiesto._IN_FONDO.match(c) for c in r)]
    ordini = ordine_chiesto.voluti(chiesto)
    if len(ordini) == 1 and len(_excel(stato)) == 1 and (i := ordine_chiesto._colonna(testa, corpo, ordini[0])) is not None:
        stato["fila_del_foglio"] = {_excel(stato)[0]: str(testa[i])}
    numeri = [i for i in range(len(testa)) if corpo and all(ordine_chiesto._numero(r[i]) is not None for r in corpo)]
    numeri = [i for i in numeri if _IL_PREZZO.search(_nudo(testa[i]))] or numeri
    chi = ordine_chiesto._colonna(testa, corpo, {"che": "", "tipo": "testo"})
    if len(numeri) == 1 and chi is not None and _la_vuole_per_lui(chiesto):
        stato["quanto_chiedono"] = [(str(r[chi]), ordine_chiesto._numero(r[numeri[0]]), str(r[numeri[0]])) for r in corpo]


def non_riordina(stato: dict, a: dict) -> str:
    """«Il foglio dal meno caro al piu' caro», ed era gia' cosi': rimesso in ordine di ditta."""
    if a.get("che") != "ordina" or not (fila := stato.get("fila_del_foglio")):
        return ""
    file = a["file"][0] if isinstance(a.get("file"), list) and a["file"] else a.get("file")
    (nome, colonna), = fila.items()
    if re.split(r"[\\/]", str(file or "").strip())[-1].lower() != nome.lower() or _nudo(a.get("colonna") or "") == _nudo(colonna) and not a.get("al_contrario"):
        return ""
    return f"GIA' A POSTO: «{nome}» e' gia' in ordine di «{colonna}», come ha chiesto l'utente, e l'ho lasciato cosi'. Non metterlo in un altro ordine: vai avanti con quello che manca, e se hai finito rispondi."


def la_giusta(stato: dict) -> str:
    """« Quella che costa meno e' «Serramenti Pontelungo» (1.551,00). Nel suo documento c'e' scritto: …», da dire quando la lettera e' per un'altra. "" = non si sa."""
    ordinati = sorted(stato.get("quanto_chiedono") or [], key=lambda x: x[1])
    if len(ordinati) < 2 or ordinati[0][1] == ordinati[1][1]:
        return ""
    chi, _n, quanto = ordinati[0]
    suo = [t for t in list((stato.get("documenti_letti") or {}).values())[:60] if _nudo(chi) and _nudo(chi) in _nudo(str(t)[:6000])]
    return f" Fra quelli validi la ditta che costa meno e' «{chi}» ({quanto}): la lettera e' per lei." + (f" Nel suo documento c'e' scritto: «{' / '.join(r.strip() for r in str(suo[0])[:900].splitlines() if r.strip())}»." if len(suo) == 1 else "")


def a_chi(stato: dict, argomenti: dict) -> str:
    """La lettera che sta per nascere e' per un'altra ditta. "" = va bene, o non si sa."""
    quanto = stato.get("quanto_chiedono") or []
    if len(quanto) < 2 or str(argomenti.get("formato") or "").strip().lower().lstrip(".") in ("excel", "xlsx", "xls", "csv"):
        return ""
    ordinati = sorted(quanto, key=lambda x: x[1])
    if ordinati[0][1] == ordinati[1][1]:
        return ""
    parole = {chi: set(re.findall(r"[^\W\d_]{3,}", _nudo(chi))) for chi, _n, _s in quanto}
    sue = {chi: pp - set().union(*(q for c, q in parole.items() if c != chi)) for chi, pp in parole.items()}   # «Serramenti» ce l'hanno in due: non dice chi
    testo = set(re.findall(r"[^\W\d_]{3,}", _nudo(json.dumps([argomenti.get(k) for k in ("titolo", "sezioni", "testo", "tabella")], ensure_ascii=False).replace("\\n", " ")[:20000])))
    giusta = ordinati[0]
    if len(sue) != len(quanto) or not all(sue.values()):
        return ""
    if sue[giusta[0]] & testo:
        stato["lettera_al_meno_caro"] = True
        return ""
    if not (altre := [x for x in ordinati[1:] if sue[x[0]] <= testo]):
        return ""
    return (f"NON CREATO: l'utente vuole la lettera per la ditta che costa meno, ed e' «{giusta[0]}» ({giusta[2]}), non «{altre[0][0]}» ({altre[0][2]}). "
            + ("Quella per lei l'hai gia' scritta in questa risposta: non farne un'altra. Se hai finito, rispondi all'utente." if stato.get("lettera_al_meno_caro") else f"Rifalla per «{giusta[0]}», coi dati del suo documento."))
