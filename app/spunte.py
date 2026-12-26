"""Le caselle da spuntare: quelle che ha chiesto l'utente, e quelle che Jack dice di aver spuntato (26/12/2026).

Con un'AI vera, nel programma di una mensa: «non è allergico alle uova, è il latte che non può prendere». Ha tolto «Senza uova», «Senza latte» non l'ha mai toccata, ha salvato, e ha risposto «spuntata Senza latte».
- «Senza latte» si vuole quando del latte si dice di no: prima «il latte che non può» passava per un «no, grazie» alla casella;
- com'erano le caselle quando ha salvato si sa: se la risposta dice un'altra cosa si ferma, con la chiamata che le mette a posto; se la ripete uguale, la verita' va in fondo.
Solo regole: le caselle le legge il PC."""
from __future__ import annotations

import json
import re

from . import pc_pagina

_DICE_DI_NO = re.compile(r"^(?:senza|niente|no|without|sin|sans|ohne|sem)\s+(?P<x>[^\n]{3,60})$")
_LIBERO = re.compile(r"^(?P<x>[^\n]{3,40}?)[ -]?(?:free|frei)$")
_PEZZI = re.compile(r"[.;:!?\n()«»\"]+|,|\b(?:ma|pero|invece|mentre|bensi|but|instead|aber|sondern|mais|sino)\b")
# «Non è allergico alle uova», «le uova le può mangiare»: la casella «Senza uova» non serve.
_PUO = re.compile(r"\bnon (?:e|sono|ha|risulta) (?:\w+ ){0,2}?(?:allergi|intolleran|celiac)\w*|\bnon (?:ha|gli da|le da) (?:\w+ ){0,2}?(?:problem|fastidi)\w*|(?<!non )(?<!non lo )(?<!non la )(?<!non li )(?<!non le )\b(?:puo|possono|posso)\b|\bva(?:nno)? bene\b|"
                  r"\b(?:not|isn't|isnt|no longer) (?:\w+ )?allergic\b|\bcan (?:have|eat|drink|take)\b|\bnicht (?:\w+ )?allergisch\b|\bpas (?:\w+ )?allergique\b|\bno es (?:\w+ )?alergic\w*|\bnao e (?:\w+ )?alergic\w*")
_NON_PUO = re.compile(r"\bnon (?:(?:lo|la|li|le|ne|gli|ci|si|mi|vi|piu) ){0,2}(?:puo|possono|posso|possiamo|deve|devono|devo|mangi\w*|bev\w*|prend\w*|toller\w*|sopport\w*|diger\w*|vuole|vogliono|voglio|vuol|gradi\w*|piac\w*|mett\w*|assum\w*|va|vanno)\b|"
                      r"\b(?:allergi|intolleran|celiac|alergic|allergisch)\w*|\b(?:senza|niente|nessun\w*|via|vietat\w*|proibit\w*|without|avoid\w*|sin|sans|ohne|sem|no|kein\w*)\b|\b(?:togli|leva|evita|elimin|sostitui)\w*|\bfa(?:nno)? male\b|\bal posto de\w*|"
                      r"\b(?:cannot|can't|cant|can not|doesn't|don't) (?:\w+ )?(?:have|eat|drink|take)?\b")
_RIPRENDE = re.compile(r"^\W*(?:non|no|niente|mai|quell\w*|\w+ )?\s*(?:lo|la|li|le|ne|l'|quell\w*|it|them)\b")


def _radici(cosa: str) -> list[str]:
    return [p if len(p) < 4 else p[:-1] for p in re.findall(r"[^\W\d_]{3,}", cosa) if p not in ("del", "della", "dei", "delle", "con", "per", "the", "and", "und")]


def di_che(nome) -> str:
    """«Senza latte» -> «latte», «Gluten free» -> «gluten». "" = una casella come le altre."""
    n = pc_pagina.piano(nome).strip(" .:*")
    m = _DICE_DI_NO.match(n) or _LIBERO.match(n)
    return m["x"].strip() if m else ""


def _che_dice(frase: str) -> bool | None:
    """Della cosa di cui parla: True = non la puo' avere, False = si', None = non lo dice."""
    return False if _PUO.search(frase) else True if _NON_PUO.search(frase) else None


def la_vuole(nome, detto) -> bool | None:
    """Una casella che dice di no a qualcosa: True = va spuntata, False = va tolta. None = e' una casella come le altre, o l'utente non ne ha parlato."""
    radici = _radici(di_che(nome))
    if not radici or not isinstance(detto, str):
        return None
    pezzi, trovato, prima = [p.strip() for p in _PEZZI.split(pc_pagina.piano(detto[:4000])) if p and p.strip()], None, None
    for i, p in enumerate(pezzi):
        qui = _che_dice(p)
        if all(re.search(rf"(?<!\w){re.escape(r)}", p) for r in radici):
            if qui is None and i + 1 < len(pezzi) and _RIPRENDE.match(pezzi[i + 1]):   # «il latte, non lo può prendere»
                qui = _che_dice(pezzi[i + 1])
            if qui is None and len(p.split()) <= 5:   # «non può mangiare uova, latte e noci»
                qui = prima
            trovato = trovato if qui is None else qui
        prima = qui if qui is not None else prima if len(p.split()) <= 5 else None
    return trovato


_TOGLILA = re.compile(r"\b(?:togli\w*|leva\w*|rimuov\w*|elimin\w*|disattiv\w*|deselezion\w*|non (?:(?:lo|la|li|le|ne|gli|ci|si|mi) ){0,2}(?:vuole|vogliono|voglio|vuol|serve|servono|interessa)(?: piu)?|niente|senza|remove|untick|uncheck|"
                      r"doesn't want|don't want|no longer)\b[^.;:!?\n]{0,30}$")


def non_la_vuole(nome, detto) -> bool:
    """«Il trasporto non lo vuole più», «togli la newsletter»: la casella «Trasporto» va tolta."""
    if di_che(nome):
        return la_vuole(nome, detto) is False
    radici = _radici(pc_pagina.piano(nome))
    if not radici or not isinstance(detto, str) or not any(len(r) >= 4 for r in radici):
        return False
    for p in (p.strip() for p in _PEZZI.split(pc_pagina.piano(detto[:4000])) if p):
        posti = [m.start() for r in radici for m in [re.search(rf"(?<!\w){re.escape(r)}", p)] if m]
        if len(posti) == len(radici) and (_TOGLILA.search(p[:min(posti)]) or re.search(r"^\w*\s(?:\w+\s)?non (?:(?:lo|la|li|le|ne) )(?:vuole|vogliono|voglio|vuol)\b", p[max(posti):])):
            return True
    return False


# ---- quello che sta per dire

_SPUNTATA = re.compile(r"\b(?:spuntat|selezionat|attivat|aggiunt|mess[oaie]|impostat|segnat|inserit|registrat|marcat|sceltt?|ticked|checked|selected|enabled|added|turned on|angekreuzt|aktiviert|ausgewahlt|marcad|activad|anadid|cochee?|selectionnee?|activee?|ajoutee?|ativad|adicionad)\w*")
_TOLTA = re.compile(r"\b(?:tolt|rimoss|levat|eliminat|deselezionat|disattivat|cancellat|al posto d|invece d|unticked|unchecked|deselected|disabled|removed|instead of|turned off|entfernt|abgewahlt|deaktiviert|quitad|desmarcad|desactivad|retiree?|decochee?|desactivee?|removid|desativad)\w*")
_NON_FATTA = re.compile(r"\bnon (?:l'ho|ho|le ho|li ho|sono|e|era|risult\w*|riesc\w*|c'e)\b|\bmanca\w*\b|\brest[ao]\w* da\b|\bda (?:spuntare|togliere|mettere|salvare)\b|\bdev[ei]\b|\bdovr\w*|\bvuoi\b|\bpuoi\b|\bpotre\w*|\bposso\b|\bprima\b|"
                        r"\b(?:not|haven't|didn't|wasn't|still need|should|would you|before)\b")
_CAMBIATA = re.compile(r"\b(?:cambiat|modificat|passat|diventat|aggiornat|corrett|changed|updated|switched|geandert|modifiee?|cambiad|alterad)\w*")
_E_BASTA = re.compile(r"\A[\s,]{0,4}+(?:(?:e|ed|and|und|et|y|o)\s{1,3}+)?(?:la |le |il |lo |also |anche )?\Z")
_GENERICI = frozenset("altro altri attivo attiva tutti tutte tutto nessuno nessuna privacy consenso other none all active".split())


def _caselle(elenco: dict) -> dict[str, tuple[str, bool]]:
    return {pc_pagina.piano(v[1]).strip(): (v[1], not str(v[2]).startswith("non ")) for v in elenco.values() if v[0] in ("casella", "scelta") and v[1] and v[2]}


def segna(stato: dict, elenco: dict, esito) -> None:
    """Ha premuto «Salva», e il programma l'ha preso: com'erano le caselle un momento prima. Una scheda dopo l'altra: si tengono tutte."""
    if (caselle := _caselle(elenco or {})) and not str(esito).startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")):
        stato["spunte_salvate"] = [*(stato.get("spunte_salvate") or []), caselle][-30:]


def dette(risposta, nomi) -> dict[str, bool]:
    """{casella: spuntata o tolta}, come lo dice la risposta. Quelle di cui non si capisce non ci sono."""
    testo = pc_pagina.piano(re.sub(r"[*_`«»\"“”]+", " ", str(risposta or "")[:8000]))
    nomi, fuori = sorted((n for n in nomi if len(n) >= 5 and n not in _GENERICI), key=len, reverse=True), {}
    for frase in re.split(r"[.;!?\n]+", testo):
        posti: list[tuple[int, int, str]] = []
        for n in nomi:
            posti += [(m.start(), m.end(), n) for m in re.finditer(rf"(?<!\w){re.escape(n)}(?!\w)", frase) if not any(da < m.end() and m.start() < a for da, a, _n in posti)]
        if not posti or _NON_FATTA.search(frase):
            continue
        posti.sort()
        ultima = None
        for i, (da, a, n) in enumerate(posti):
            prima, dopo = frase[posti[i - 1][1] if i else 0:da], frase[a:posti[i + 1][0] if i + 1 < len(posti) else len(frase)][:30]
            si, no = max((m.start() for m in _SPUNTATA.finditer(prima)), default=-1), max((m.start() for m in _TOLTA.finditer(prima)), default=-1)
            if si >= 0 or no >= 0:
                come = si > no
            elif re.search(r"\b(?:da|dal|dalla|from)\s*(?:la |il )?$", prima) or i and ultima is None and _E_BASTA.match(prima):
                come = None   # «cambiata da X, Y a Z»: X e Y sono com'era
            elif _CAMBIATA.search(frase[:da]) and re.search(r"\b(?:a|in|to|con)\s*$", prima):
                come = True
            elif i and _E_BASTA.match(prima):
                come = ultima
            else:
                m = re.match(r"\s{0,3}+[:(=>-]{0,3}+\s{0,3}+(?:ora |adesso |e |now |is )?(?:(si|on|spuntat\w*|attiv[ao]|attivat\w*|selezionat\w*|messa)|(no|off|tolt\w*|disattivat\w*|rimoss\w*|deselezionat\w*))\b", dopo)
                come = None if not m else bool(m[1])
            ultima = come
            if come is not None:
                fuori[n] = come
    return fuori


def smentite(stato: dict, risposta) -> list[tuple[str, bool]]:
    """[(casella, come dice che e')] di quelle che non sono mai state cosi' in nessuna scheda che ha salvato (o, se non ha salvato, in quella che ha davanti)."""
    davanti = _caselle((stato.get("elenchi_pc") or {}).get(stato.get("elenco_davanti")) or {})
    viste = stato.get("spunte_salvate") or ([davanti] if davanti else [])
    if not viste or not isinstance(risposta, str):
        return []
    nomi = {n: v[0] for c in viste for n, v in c.items()}
    return [(nomi[n], come) for n, come in dette(risposta, nomi).items() if not any(c[n][1] == come for c in viste if n in c)]


def rimettile(stato: dict, quali: list[tuple[str, bool]]) -> dict | None:
    """La fila che le mette come vanno e salva, se la scheda e' ancora davanti."""
    chi = stato.get("elenco_davanti") or ("", "", "")
    elenco = (stato.get("elenchi_pc") or {}).get(chi) or {}
    from . import mai_salvato   # solo qui: si appoggia a questo
    caselle, bottone = _caselle(elenco), mai_salvato._bottone(elenco)
    storte = [n for n, come in quali if (c := caselle.get(pc_pagina.piano(n).strip())) and c[1] != come]
    if not bottone or not storte or len(storte) != len(quali):
        return None
    tipi = {v[1]: v[0] for v in elenco.values() if v[0] in ("casella", "scelta")}
    return {"dove": "browser" if chi[0] == "browser" else "schermo", **({"mano": int(chi[2])} if chi[0] == "browser" and str(chi[2]).isdigit() else {}),
            "passi": [*({"fai": "clicca", "nome": f"{tipi.get(n, 'casella')}: {n}"} for n in storte), {"fai": "clicca", "nome": f"pulsante: {bottone}"}]}


def manca(stato: dict, risposta, chiesto) -> str:
    """Prima di rispondere: dice di aver spuntato (o tolto) una casella, e non e' cosi'. "" = e' vero, o non se ne parla."""
    if not (no := smentite(stato, risposta)[:4]):
        return ""
    storie = ", ".join(f"«{n[:50]}» " + ("non e' spuntata, e tu stai per dire che lo e'" if come else "e' ancora spuntata, e tu stai per dire di averla tolta") for n, come in no)
    a = rimettile(stato, no)
    if a and all((la_vuole(n, chiesto) if di_che(n) else None) in (None, come) for n, come in no):
        if all(la_vuole(n, chiesto) is come for n, come in no):   # l'ha chiesto lui, proprio cosi': se l'AI non lo fa, lo fa l'app
            from . import al_posto_suo   # solo qui: si appoggia a questo
            al_posto_suo.promessa(stato, [("pc_passi", a)], righe=True)
        return f"NON E' VERO, l'ho riletto adesso: {storie}. Mettila a posto ora: pc_passi con {json.dumps(a, ensure_ascii=False)}. Se l'utente non l'ha chiesto, lasciala com'e' e di' com'e' davvero."
    return f"NON E' VERO, l'ho riletto adesso: {storie}. Se l'utente la vuole cosi' riapri quella scheda, mettila a posto e salva; se no di' com'e' davvero."


def verita(stato: dict, risposta) -> str:
    """Gliel'ha detto il controllo, e lo ripete: com'e' davvero."""
    no = smentite(stato, risposta)[:3]
    return "Attenzione: " + ", ".join(f"«{n}» " + ("non è spuntata" if come else "è ancora spuntata") for n, come in no) + "." if no else ""


# ---- la fila pronta per quello che resta fuori prima di «Salva»

def pronta(chi: tuple, elenco: dict, bottone: str, caselle, tendine) -> str:
    """Quando si sa che cosa manca: le caselle da cliccare, le voci da scegliere e il pulsante, in una chiamata sola."""
    tipi = {v[1]: v[0] for v in elenco.values() if v[0] in ("casella", "scelta")}
    passi = [*({"fai": "clicca", "nome": f"{tipi.get(n, 'casella')}: {n}"} for n in caselle), *({"fai": "scrivi", "nome": f"menu a tendina: {n}", "testo": voce} for n, voce in tendine)]
    if not passi or not bottone:
        return ""
    return "pc_passi con " + json.dumps({"dove": "browser" if chi[0] == "browser" else "schermo", **({"mano": int(chi[2])} if chi[0] == "browser" and str(chi[2]).isdigit() else {}),
                                         "passi": [*passi, {"fai": "clicca", "nome": f"pulsante: {bottone}"}]}, ensure_ascii=False)
