"""«La scuola e lo sport in Ragazzi, le spese mediche in Salute»: la ricevuta della piscina e' sport, quella della farmacia e' salute (27/12/2026).

Provando con un'AI vera: due letture d'accordo avevano messo il contributo scolastico fra le spese mediche, e il corso di nuoto pure. Per saperlo non serve un'AI: basta sapere che «nuoto» e' uno sport.
- voto():     la cartella che dicono le parole scritte dentro, quando ne indicano una sola;
- corregge(): fra due cartelle che si riconoscono cosi' vale il voto. Una cartella fatta per altro («quelle intestate a mio marito», «quelle del 2025») non la tocca: li' la merce non c'entra.
Solo regole, sul server: vale per ogni computer."""
from __future__ import annotations

import re

from . import in_ordine
from .quale_riga import liscio

# come lo dice l'utente, e che cosa c'e' scritto nei documenti di quel genere
_FAMIGLIE = {n: (re.compile(rf"\b(?:{a})"), re.compile(rf"\b(?:{b})")) for n, a, b in (
    ("salute", r"medic[ihoa]|salute\b|sanitari|visite\b|farmac|dottor|health|medical",
     r"farmaci|dentist|odontoiatr|ottica\b|oculist|optometr|laboratorio di analisi|analisi clinich|esami del sangue|poliambulator|ambulator|fisioterap|ospedal|visita (?:medic|specialist|oculist|cardiolog|dermatolog|ortoped)|ticket sanitar|medicinal|radiograf|"
     r"ecografi|pediatr|dermatolog|ortoped|cardiolog|psicolog|veterinari|lenti da vista"),
    ("scuola", r"scuol|scolastic|school|universit", r"scuola|scolastic|istituto comprensivo|liceo\b|asilo\b|universit|libri di testo|doposcuola|tasse universitarie"),
    ("sport", r"sport", r"piscina\b|nuoto\b|calcio\b|calcetto\b|palestra\b|basket\b|pallacanestro|pallavolo|volley|tennis\b|danza\b|judo\b|karate\b|atletica\b|ginnastica\b|rugby\b|scherma\b|associazione sportiva|a\.?s\.?d\.?(?= )|sportiv"),
    ("casa", r"mutu[oi]\b|affitt|ristruttur|condomin|lavori (?:del|di|in) (?:casa|bagno|cucina)|(?:spese|cose|lavori) (?:di|della|per la) casa", r"mutuo\b|canone di locazione|affitto\b|condomini|idraulic|idrotermic|ristrutturazion|edilizia|piastrelle|caldaia|serrament|infissi"),
    ("utenze", r"bollett|utenz", r"energia elettrica|k ?wh\b|gas naturale|\bsmc\b|acquedotto|servizio idrico|bolletta|telefonia|fibra ottica"),
    ("auto", r"macchin[ae]\b|automobil|\bauto\b", r"officina|autofficina|tagliando|bollo auto|revisione (?:auto|veicolo|periodica)|pneumatic|rc ?auto|r\.c\. auto|targa\b|carrozzeria|gommista"),
    ("viaggi", r"viagg|vacanz", r"hotel\b|albergo\b|carta d'imbarco|boarding|biglietto (?:aereo|ferroviario)|volo\b|b&b\b"),
)}


def _di_chi(chiesto) -> dict[str, str]:
    """{famiglia: la cartella}. Una famiglia detta per due cartelle non dice niente."""
    fuori: dict[str, set[str]] = {}
    for r in in_ordine.regole(str(chiesto or "")[:6000]):
        if r["tutto"] or r["resto"]:
            continue
        detto = liscio(re.split(r"[.;:!?]\s", r["detto"])[-1]).replace("’", "'")
        for n, (come, _dentro) in _FAMIGLIE.items():
            if come.search(detto):
                fuori.setdefault(n, set()).add(r["in"])
    return {n: c.pop() for n, c in fuori.items() if len(c) == 1}


def _voti(di_chi: dict[str, str], file: str, testo) -> set[str]:
    scritto = liscio(f"{file.rpartition('.')[0]} \n {str(testo or '')[:1500]}").replace("’", "'")
    return {c for n, c in di_chi.items() if _FAMIGLIE[n][1].search(scritto)}


def voto(chiesto, file: str, testo) -> str:
    v = _voti(_di_chi(chiesto), file, testo)
    return v.pop() if len(v) == 1 else ""


def corregge(chiesto, testi: dict, sicuri: dict[str, str], no: dict[str, list[str]]) -> dict[str, str]:
    """{file: cartella}, per quelli dove le due letture non erano d'accordo, o lo erano su una cartella di cui dentro non c'e' una parola."""
    di_chi = _di_chi(chiesto)
    sue, fuori = {liscio(c): c for c in di_chi.values()}, {}
    if len(sue) < 2:
        return {}
    for f, dette in (*((f, [c]) for f, c in sicuri.items()), *no.items()):
        if dette and all(liscio(c) in sue for c in dette) and len(v := _voti(di_chi, f, testi.get(f))) == 1 and [liscio(c) for c in dette] != [liscio(c := v.pop())]:
            fuori[f] = c
    return fuori
