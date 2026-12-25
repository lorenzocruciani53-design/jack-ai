"""«Sposta Rosa dai Verdi ai Gialli e Bruno nei Blu»: chi va dove lo capisce il codice, con davanti il file appena letto (25/12/2026).

L'AI vera ha letto il file delle squadre, e poi ha cambiato «Rosa» in «Rosa», ha aggiunto «Rosa» in fondo e ha detto che non si poteva. Chi sono i gruppi e chi ci sta dentro lo dice il file, chi va dove
lo dice la richiesta: messi insieme danno la chiamata intera, «sposta_righe» (righe_intere.py). Si scrive solo quando ogni nome detto sta in un gruppo solo e ha una destinazione; se no decide l'AI.
- nota():  sotto al file appena letto, la chiamata pronta;
- prima(): sta per scrivere o cambiare parole in quel file, e le righe da spostare sono ancora al loro posto.

Gira sul server."""
from __future__ import annotations

import json
import re

from . import al_posto_suo, righe_intere
from .quale_riga import liscio

_I = re.IGNORECASE
_SPOSTA = re.compile(r"\b(?:spost\w*|trasfer\w*|passa(?:no|re|lo|la|li|le)?|passi|passino|mett(?:i|ere|iamo|ila|ilo|ili|ile)|va(?:nno|da|dano)?|mand(?:a|ala|alo|are)|cambia(?:no|re)?\s+(?:di\s+)?(?:squadra|gruppo|tavol\w*|posto|turno|class\w|camera|stanza|"
                     r"sezione|lista|colonna)|gioca(?:no)?|move[sd]?|transfer\w*|put|shift\w*|goes|go|verschieb\w*|setz\w*|wechsel\w*|kommt|d[eé]plac\w*|met[st]|mettre|passe\w*|muev\w*|mover?|pasa\w*|pon(?:er)?|coloca\w*|mova\w*|passar?)\b", _I)
_SICURO = re.compile(r"\b(?:spost\w*|trasfer\w*|passa\w*|passi\w*|cambia\w*|move[sd]?|transfer\w*|shift\w*|verschieb\w*|wechsel\w*|d[eé]plac\w*|muev\w*|mover?|pasa\w*|mova\w*)\b", _I)
_NON_SPOSTA = re.compile(r"\b(?:copi(?:a|are|ali|ale|alo|ala|ami)|duplic\w+|anche (?:a|ai|al|alla|alle|nei|nel|nella|nelle|negli|fra|tra|sotto|coi)|aggiung\w+|also (?:to|in|under)|copy|add|kopier\w*|hinzu\w*|copie[rz]?|ajout\w*|cop[ií]a\w*|agreg\w*|a[nñ]ad\w*|adicion\w*)\b", _I)
_GENERICHE = {"squadra", "squadre", "gruppo", "gruppi", "tavolo", "tavola", "lista", "elenco", "sezione", "team", "turno", "classe", "camera", "stanza", "group", "table", "list", "section", "gruppe", "tisch", "liste", "groupe", "equipe", "equipo", "mesa", "grupo"}
# «Rosa va nella squadra gialla», e fra i giocatori c'e' una Nella.
_PAROLINE = set("a ai al alla alle allo agli da dal dai dalla dalle dallo dagli di del dei della delle dello degli in nel nei nella nelle nello negli su sul sui sulla sulle con per tra fra e ed o ma poi il lo la i gli le un una uno "
                "the and of to from in into with an der die das den dem des und zu les des du de et aux en el los las y com os as um uma para mit von".split())
_ART = r"(?:\s+(?:il|lo|la|i|gli|le|the|der|die|das|den|dem|les?|los|las|el|os?|as?|quell[aeio]|squadr[ae]|grupp[oi]|team|tavolo|lista|elenco|sezione|group|table|list|section|gruppe|groupe|equipo|grupo|mesa|dei|degli|delle|del|della|di|of)){0,3}"
_DA = re.compile(rf"\b(?:da|dal|dallo|dalla|dai|dagli|dalle|dall|from|von|vom|aus|de|du|des|del|desde|do|dos|das|dentre|levandol[aoie]|togliendol[aoie])['’]?{_ART}\s*[«\"“']?$", _I)
_A = re.compile(rf"(?:\b(?:a|al|allo|alla|ai|agli|alle|all|in|nel|nello|nella|nei|negli|nelle|nell|con|col|coi|sotto|tra|fra|verso|to|into|under|with|in|zu|zum|zur|nach|unter|ins?|au|aux|dans|sous|en|para|pra|no|na|nos|nas|ao|aos)['’]?|[:=>→])"
                rf"{_ART}\s*[«\"“']?$", _I)
_TRA_NOMI = re.compile(r"^[\s,;]*(?:(?:e|ed|and|und|et|y|&|con|insieme a|anche)\s+)?(?:(?:il|lo|la|i|gli|le|the)\s+)?[\s«»\"“”']*$", _I)


def _corpo(testo) -> str:
    """Il testo del file, senza la riga che dice come si chiama e senza la nota in fondo."""
    righe = str(testo or "").replace("\r\n", "\n").split("\n")
    if righe and re.match(r"\s*«[^»]{1,300}»", righe[0]):
        righe = righe[1:]
    t = "\n".join(righe)
    return re.split(r"\n\s*\((?:Testo scritto da altri|Uguale a prima)", t)[0].strip("\n")


def _radice(t: str) -> str:
    return " ".join(p[:-1] if len(p) > 3 and p[-1] in "aeiou" else p for p in liscio(t).split())


def _nudo(t: str) -> str:
    return righe_intere._nudo(re.sub(r"^#{1,6}\s+", "", t))


def _gruppi(testo: str) -> dict[str, list[str]]:
    """{titolo: [quello che c'e' sotto]}, come sta scritto nel file."""
    carta, fuori = righe_intere._Carta(testo, "testo"), {}
    if len(carta.b) > 4000:
        return {}
    for i, g in enumerate(carta.generi):
        if g and (voci := carta.sotto(i)) and len(carta.b[i].testo.strip()) <= 80:
            fuori.setdefault(carta.b[i].testo.strip(), []).extend(righe_intere._spoglia(carta.b[k].testo) for k in voci)
    for b in carta.b:
        if f := righe_intere._fila(b.testo):
            fuori.setdefault(f[0].strip(" :*-–•·"), []).extend(f[1])
    return {t: v for t, v in fuori.items() if _nudo(t)}


def _menzioni(chiesto: str, gruppi: dict[str, list[str]]) -> list[tuple[int, int, str, str]]:
    """[(da, a, "nome" | "gruppo", com'e' scritto nel file)], nell'ordine in cui li dice. Vince il piu' lungo."""
    t, trovate = liscio(chiesto), []
    if len(t) != len(chiesto):   # una lettera che senza accento diventa due: i posti non tornano piu'
        chiesto = t
    primi: dict[str, set[str]] = {}
    for voci in gruppi.values():
        for v in voci:
            if (corto := _nudo(re.split(r"[(,;:–—]|\s-\s|\s\d", v)[0])) and corto != _nudo(v):
                primi.setdefault(corto, set()).add(v)
    cerca = [(_nudo(v), "nome", v) for voci in gruppi.values() for v in voci] + [(c, "nome", next(iter(vv))) for c, vv in primi.items() if len(vv) == 1]
    for g in gruppi:
        n = _nudo(g)
        cerca += [(n, "gruppo", g)] + ([(" ".join(p), "gruppo", g)] if (p := [x for x in n.split() if x not in _GENERICHE]) and " ".join(p) != n else [])
    for parole, che, vero in dict.fromkeys(cerca):
        if len(parole) < 2 or len(parole) > 80:
            continue
        for m in re.finditer(rf"(?<!\w){re.escape(parole)}(?!\w)", t):
            if parole not in _PAROLINE or chiesto[m.start()].isupper() and m.start():
                trovate.append((m.start(), m.end(), che, vero))
    radici = {}
    for g in gruppi:
        radici.setdefault(_radice(" ".join(x for x in _nudo(g).split() if x not in _GENERICHE)), []).append(g)
    for m in re.finditer(r"(?<!\w)[^\W\d_]{4,}(?!\w)", t):   # «nei gialli», e nel file «Squadra gialla»
        if len(gg := radici.get(_radice(m[0])) or []) == 1 and not any(a <= m.start() < b for a, b, _c, _v in trovate):
            trovate.append((m.start(), m.end(), "gruppo", gg[0]))
    fuori: list = []
    for x in sorted(trovate, key=lambda x: (x[0], -x[1])):
        if not fuori or x[0] >= fuori[-1][1]:
            fuori.append(x)
        elif x[:2] == fuori[-1][:2] and x[2:] != fuori[-1][2:]:   # le stesse parole sono due cose diverse: non si sa
            return []
    return fuori


def mosse(chiesto, testo) -> tuple[list[dict], bool, list[str]]:
    """([{"riga", "sotto"}], l'ha detto con «sposta», i nomi detti che nel file non ci sono). ([], False, []) = non e' questo, o non si capisce."""
    niente: tuple = ([], False, [])
    chiesto = " ".join(str(chiesto or "").split())
    if not chiesto or len(chiesto) > 3000 or not _SPOSTA.search(chiesto):
        return niente
    fuori: list[dict] = []
    sicure, mancano = True, []
    gruppi = _gruppi(_corpo(testo))
    if len(gruppi) < 2:
        return niente
    for frase in re.split(r"(?<=[.!?;])\s+", chiesto):
        if not _SPOSTA.search(frase) or _NON_SPOSTA.search(frase):
            continue
        viste = _menzioni(frase, gruppi)
        if not any(v[2] == "nome" for v in viste) or not any(v[2] == "gruppo" for v in viste):
            continue
        liscia, squadre = liscio(frase), []   # [[nomi], da, a]
        eventi, prima = [], 0
        for da, a, che, vero in viste:
            verso = "" if che == "nome" else "da" if _DA.search(liscia[:da]) else "a" if _A.search(liscia[:da]) else "?"
            if verso == "?":
                return niente
            eventi.append((da, a, che, vero, verso))
        dopo = eventi[0][2] == "gruppo" and eventi[-1][2] == "nome"   # «nei Gialli metti Rosa, nei Blu Bruno»
        da_dove = a_dove = ultimo = ""
        for da, a, che, vero, verso in eventi:
            if che == "gruppo":
                if verso == "da":
                    da_dove = vero
                else:
                    a_dove = vero
                if not dopo and squadre:
                    squadre[-1][1 if verso == "da" else 2] = vero
            elif squadre and ultimo == "nome" and _TRA_NOMI.match(liscia[prima:da]):
                squadre[-1][0].append(vero)
            else:
                squadre.append([[vero], da_dove if dopo else "", a_dove if dopo else ""])
            prima, ultimo = a, che
        for nomi, da, a in squadre:
            if not a:
                return niente
            for n in nomi:
                dove = [g for g, voci in gruppi.items() if n in voci]
                if a in dove and len(dove) == 1:
                    continue   # ci sta gia'
                if da and da not in dove or not da and len([g for g in dove if g != a]) != 1:
                    return niente
                fuori.append({"riga": n, "sotto": a, **({"da": da} if da and len(dove) > 1 else {})})
        sicure = sicure and bool(_SICURO.search(frase))
        tra = frase[min(e[0] for e in eventi):max(e[1] for e in eventi)] if len(liscia) == len(frase) else ""
        coperti = [(e[0] - min(x[0] for x in eventi), e[1] - min(x[0] for x in eventi)) for e in eventi]
        mancano += [m[0] for m in re.finditer(r"(?<![\w.])[A-ZÀ-Ý][a-zà-ÿ]{2,}(?!\w)", tra) if not any(x <= m.start() < y for x, y in coperti)]
    return (fuori, sicure, list(dict.fromkeys(mancano))[:5]) if fuori else niente


def _json(a: dict) -> str:
    return json.dumps(a, ensure_ascii=False)


def nota(stato: dict, dove, testo, chiesto) -> str:
    """Sotto a un file appena letto: le righe da spostare, con la chiamata intera."""
    dove = str(dove or "")
    if not dove.lower().endswith(righe_intere.TIPI) or "sposta_righe" in (stato.get("fatto_ai_file") or ()) or not isinstance(chiesto, str):
        return ""
    try:
        fa, sicure, mancano = mosse(chiesto, testo)
    except (righe_intere.Errore, RecursionError):
        return ""
    if not fa:
        return ""
    a = {"azione": "sposta_righe", "file": [dove], "righe": fa}
    stato["righe_da_spostare"] = {"dove": re.split(r"[\\/]", dove)[-1].lower(), "chiamata": a, "detta": 0}
    if sicure and not mancano:
        al_posto_suo.promessa(stato, [("pc_file_cambia", a)])
    return (f"\n\n(Dall'app, la chiamata pronta per spostare le righe che ha chiesto, tutte insieme: pc_file_cambia {_json(a)}. Ogni riga si toglie da dov'e' e va in fondo al suo gruppo; il resto non si tocca."
            + (f" Nel file {'non c’e’' if len(mancano) == 1 else 'non ci sono'}: {', '.join(f'«{m}»' for m in mancano)}. Diglielo." if mancano else "") + ")").replace("’", "'")


def prima(stato: dict, azione: str, a: dict) -> str:
    """Sta per scrivere in quel file un'altra cosa, e le righe sono ancora da spostare. "" = va bene."""
    c = stato.get("righe_da_spostare")
    file = a.get("file")
    file = [file] if isinstance(file, str) else list(file or [])
    if not c or azione not in ("cambia_testo", "scrivi", "sposta", "copia") or c["detta"] >= 2 or "sposta_righe" in (stato.get("fatto_ai_file") or ()) \
            or len(file) != 1 or re.split(r"[\\/]", str(file[0]))[-1].strip().lower() != c["dove"]:
        return ""
    c["detta"] += 1
    return f"NON FATTO: cosi' le righe non cambiano posto. Una riga si sposta intera, e tutte in una volta: pc_file_cambia {_json(c['chiamata'])}"
