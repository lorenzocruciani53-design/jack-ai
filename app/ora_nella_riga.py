"""«Sposta Marini alle 17»: nell'agenda la riga giusta, con l'ora nuova al posto di quella di prima (26/12/2026).

Di Marini ce n'erano due: il dentista il 12 e il notaio il 21. L'AI ha chiesto quale, bene; alla risposta «quello dal notaio, il 21» ha detto «ho spostato», e non aveva toccato il file. Qui, appena il
documento e' davanti, si cerca la riga che ha dentro piu' parole dell'utente di tutte le altre, le si cambia solo l'ora, e il cambio e' gia' scritto: se l'AI non lo fa, lo fa l'app. Se le righe che gli
somigliano sono due non si cambia niente, e si dice quali sono. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

from . import conti_detti, fatto_lingue, in_italiano, quale_dei_due, si_corregge, vuole_fare
from .quale_riga import liscio

TIPI = (".txt", ".md", ".docx", ".docm", ".odt", ".rtf", ".csv", ".log")
MASSIMO = 3000
# Solo chi parla di una cosa che c'e' gia': «sposta», «è rinviata», «mettilo alle 9». «Segna la cena alle 20» e «metti la riunione alle 10» sono righe nuove: a cambiarne una vecchia si farebbe un danno.
_VERBO = r"(?:(?:ri)?(?:spost|anticip|posticip|rimand|rinvi|slitt)\w*|met{1,2}i(?:l[aeio]|mel[aeio])\b|port(?:al[aeio]|amel[aeio])\b|cambi\w* (?:l'ora|l'orario|orario|l'appuntamento)\b|diventa\w*|(?:adesso|ora|invece) e'|e' (?:stat\w )?(?:spostat|rinviat|anticipat|posticipat|rimandat)\w)"
# «Scrivi al dentista per spostare l'appuntamento», «di' a Marta che la riunione è spostata alle 15»: e' un messaggio.
_A_QUALCUNO = re.compile(r"\b(?:scriv\w+|mand\w+|avvis\w+|rispond\w+|telefon\w+|chiam\w+|di' (?:a|al|alla|ai) \w+|inform\w+|comunic\w+) (?:\w+ ){0,3}?(?:a|al|alla|all'|allo|ai|agli|alle|che|per)\b")
_A_PAROLE = {"una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "undici": 11, "dodici": 12, "tredici": 13, "quattordici": 14, "quindici": 15, "sedici": 16, "diciassette": 17,
             "diciotto": 18, "diciannove": 19, "venti": 20, "ventuno": 21, "ventidue": 22, "ventitre": 23}
_NUMERO = rf"(?P<o>[01]?\d|2[0-3])(?:\s?[:.,h]\s?(?P<m>[0-5]\d)(?!\d)|\s(?:e)\s(?P<e>mezza|mezzo|un quarto|tre quarti|[1-5]\d)\b)?(?![\d%]|[.,:/]\d|\s?(?:€|euro|kg|km|cm|person|post|ann|giorn|mes[ei]|volt|minut|copi|pezz))"
_ALLE = re.compile(rf"\b(?:alle|all'|all' |verso le|per le)\s?(?:ore )?{_NUMERO}")
_DALLE = re.compile(rf"\b(?:dalle|delle|dall'|dell'|quell[oaie] delle)\s?(?:ore )?{_NUMERO}")
_NON_PRECISO = re.compile(r"\b(?:verso|intorno|circa|dopo|prima|entro|fino|tra|fra|non)\b[^.;!?]{0,12}$")
_MEZZO = {"mezza": 30, "mezzo": 30, "un quarto": 15, "tre quarti": 45}
_UN_ORA = re.compile(r"(?<![\d.,:/€-])(?P<o>[01]?\d|2[0-3])(?P<s>[:.])(?P<m>[0-5]\d)(?![\d.,:/]\d|\d|\s?(?:€|euro|kg|km))")
_ORE_TONDE = re.compile(r"(?i)\b(?P<che>ore|alle|h\.?|dalle)\s?(?P<o>[01]?\d|2[0-3])(?![\d:.,/]*\d)")
_GIORNI = {"lun": "lunedi", "mar": "martedi", "mer": "mercoledi", "gio": "giovedi", "ven": "venerdi", "sab": "sabato", "dom": "domenica"}
_VUOTE = frozenset("alle ore dalle delle all dell dall questo questa quello quella quelli quelle sposta spostare spostalo spostala spostami metti mettilo mettila anticipa posticipa rimanda rinvia cambia appuntamento appuntamenti agenda calendario "
                   "documento documenti file foglio cartella desktop download scrivania nei nel nella nelle dal dalla con per che poi anche solo adesso ora favore grazie non piu era stato mattina pomeriggio sera anzi scusa invece jack ciao "
                   "riga righe scritto scritta programma puoi potresti vorrei devi deve essere mio mia suo sua".split())


def _le_ore(t: str, come: re.Pattern) -> list[tuple[int, int, int]]:
    """[(ora, minuti, dove comincia)]"""
    fuori = []
    for m in come.finditer(t):
        e = m["e"] or ""
        fuori.append((int(m["o"]), int(m["m"] or _MEZZO.get(e, 0) or (int(e) if e.isdigit() else 0)), m.start()))
    return fuori


def _piano(chiesto: str) -> str:
    t = conti_detti.cifre(chiesto[:3000]).lower()
    t = re.sub(r"\b(alle|dalle|delle|all'|dall'|dell'|le) ?(" + "|".join(sorted(_A_PAROLE, key=len, reverse=True)) + r")\b", lambda m: f"{m[1]} {_A_PAROLE[m[2]]}", t.replace("’", "'"))
    t = re.sub(r"\b(?:a|per) mezzogiorno\b", "alle 12", re.sub(r"\ba mezzanotte\b", "alle 0", t))
    return re.sub(r"\s+", " ", liscio(t))


def voluta(chiesto) -> tuple[int, int] | None:
    """(17, 0) in «sposta Marini alle 17». None = non chiede questo, o di ore nuove ne dice due."""
    if not isinstance(chiesto, str):
        return None
    c = chiesto if fatto_lingue.lingua(chiesto) in ("", "it") else in_italiano.traduci(chiesto)
    t = _piano(c)
    if not re.search(rf"\b{_VERBO}", t) or not vuole_fare.fare(c):
        return None
    ore = {}
    for o, m, dove in _le_ore(t, _ALLE):
        frase = re.split(r"[.;!?\n]", t[:dove])[-1]
        if re.search(rf"\b{_VERBO}", frase) and not _A_QUALCUNO.search(frase) and not _NON_PRECISO.search(t[max(0, dove - 30):dove]):
            ore[(o, m)] = dove
    if len(ore) > 1 and si_corregge.correzioni(chiesto):   # «alle 16, anzi alle 17»: vale l'ultima
        ore = {max(ore, key=ore.get): 0}
    return next(iter(ore)) if len(ore) == 1 else None


def _sue(testo: str, senza: frozenset = frozenset()) -> set[str]:
    """Le parole che dicono di quale riga si parla: «notaio», «21», «gio»."""
    fuori = set()
    for p in re.findall(r"[^\W_]+", liscio(testo)):
        if p.isdigit():
            fuori.add(p.lstrip("0") or "0")
        elif p in _GIORNI or p in _GIORNI.values():
            fuori.add(p[:3] + ".")
        elif len(p) >= 4 and p not in _VUOTE and p[:5] not in senza:
            fuori.add(p[:5] if len(p) > 5 else p[:4])
    return fuori


def _di_pomeriggio(ora: tuple[int, int], prima: int, chiesto: str) -> tuple[int, int]:
    """«All'una e mezza» per un pranzo che era alle 13, «alle 8» per una cena che era alle 20:30: come le dice la gente."""
    o, m = ora
    if not 1 <= o <= 11 or re.search(r"\b(?:di notte|di mattina|del mattino|mattin\w|all'alba|notte)\b", chiesto):
        return ora
    return (o + 12, m) if o <= 6 or prima >= 17 or prima >= 12 and o <= 7 else ora


def _nuova(riga: str, ora: tuple[int, int], vecchia: tuple[int, int] | None, chiesto: str = "") -> str:
    """La stessa riga con l'ora nuova, scritta come quella di prima. "" = di ore non ce n'e' una sola."""
    precise, tonde = list(_UN_ORA.finditer(riga)), [m for m in _ORE_TONDE.finditer(riga)]
    if len(precise) > 1 and vecchia:
        precise = [m for m in precise if (int(m["o"]), int(m["m"])) == vecchia]
    if len(precise) == 1:
        m = precise[0]
        ora = _di_pomeriggio(ora, int(m["o"]), chiesto)
        return riga[:m.start()] + (f"{ora[0]:02d}" if m["o"][0] == "0" or len(m["o"]) == 2 and ora[0] < 10 and re.match(r"0", m["o"]) else str(ora[0])) + m["s"] + f"{ora[1]:02d}" + riga[m.end():]
    if not precise and len(tonde) == 1:
        m = tonde[0]
        ora = _di_pomeriggio(ora, int(m["o"]), chiesto)
        return riga[:m.start("o")] + str(ora[0]) + (f":{ora[1]:02d}" if ora[1] else "") + riga[m.end():]
    return ""


def cambio(chiesto, nome: str, testo) -> tuple[str, str, list[str]]:
    """(la riga com'e', la riga come deve diventare, le righe fra cui non si sa). ("", "", []) = qui non c'entra."""
    ora = voluta(chiesto)
    if not ora or not isinstance(testo, str) or not testo.strip():
        return "", "", []
    righe = [r.strip() for r in testo.replace("\r", "").split("\n")[:MASSIMO]]
    c = chiesto if fatto_lingue.lingua(chiesto) in ("", "it") else in_italiano.traduci(chiesto) + " " + chiesto
    piano = _piano(c)
    dalle = [(o, m) for o, m, _d in _le_ore(piano, _DALLE)]
    vecchia = dalle[0] if len(set(dalle)) == 1 else None
    del_file = frozenset(p[:5] for p in re.findall(r"[^\W\d_]{4,}", liscio(nome)))
    senza_ore = _DALLE.sub(" ", _ALLE.sub(" ", piano))
    sue = _sue(senza_ore, del_file)
    if not sue and not vecchia:
        return "", "", []
    punti = {}
    for r in righe:
        if not 3 < len(r) <= 400 or not (_UN_ORA.search(r) or _ORE_TONDE.search(r)):
            continue
        ha = _sue(_UN_ORA.sub(" ", r))
        comuni = sue & ha
        di_quelle = vecchia is not None and any((int(m["o"]), int(m["m"])) == vecchia for m in _UN_ORA.finditer(r)) or vecchia is not None and any((int(m["o"]), 0) == vecchia for m in _ORE_TONDE.finditer(r))
        if vecchia is not None and not di_quelle:
            continue
        if parole := [p for p in comuni if not p.isdigit()]:
            punti[r] = 3 * len([p for p in parole if not p.endswith(".")]) + 2 * len([p for p in comuni if p.isdigit()]) + len([p for p in parole if p.endswith(".")])
        elif di_quelle or comuni:
            punti[r] = 2 * len(comuni)
        if di_quelle:   # «quello delle 15»: basta l'ora
            punti[r] = punti.get(r, 0) + 3
    if not punti:
        return "", "", []
    alto = max(punti.values())
    prime = [r for r, p in punti.items() if p == alto]
    if len(prime) > 1 or testo.count(prime[0]) != 1 or alto < 3:
        return "", "", prime[:6] if len(prime) > 1 and alto >= 3 else []
    nuova = _nuova(prime[0], ora, vecchia, piano)
    return (prime[0], nuova, []) if nuova and nuova != prime[0] else ("", "", [])


def _pezzo(vecchia: str, nuova: str, testo: str, intera=False) -> tuple[str, str]:
    """In una tabella di Word una riga e' fatta di tante caselle, e per i programmi vecchi «A | B» nel file non c'e': si cambia la casella, se quel testo e' solo li'. intera: quel PC la riga la sa cambiare (cambia_parole.py)."""
    if " | " not in vecchia or intera:
        return vecchia, nuova
    for a, b in zip(vecchia.split(" | "), nuova.split(" | ")):
        if a != b:
            return (a.strip(), b.strip()) if testo.count(a.strip()) == 1 else ("", "")
    return "", ""


_DEI_FILE = re.compile(r"\b(?:spost|met|copi|duplic|archivi|rinomin|chiam|crea|cestin|but|elimin|cancel|comprim|zip|salv|port)\w*")
_UN_FILE = re.compile(r"\b(?:file|cartel\w*|sottocartel\w*|document[oi]|foto\w*|im+agin\w*|pdf|al+egat\w*|scansion\w*|fattur\w*|ricevut\w*|desktop|scrivania|[\w-]+\.(?:docx?|xlsx?|pdf|txt|jpe?g|png|zip))\b")


def solo_la_riga(chiesto) -> bool:
    """«Sposta Marini alle 17»: da spostare c'e' una riga scritta dentro a un documento, e nessun file."""
    if not voluta(chiesto):
        return False
    t = _piano(chiesto if fatto_lingue.lingua(chiesto) in ("", "it") else in_italiano.traduci(chiesto))
    return not any(_UN_FILE.search(re.split(r"[.;!?\n]|\ball[e'] ?\d|\bpoi\b", t[m.end():m.end() + 160])[0]) for m in _DEI_FILE.finditer(t))


def fermo(stato: dict, azione: str, a: dict, chiesto="") -> str:
    """Sta per cambiare l'agenda, e non si sa ancora quale riga; o ne cambia una che con la richiesta non c'entra: «ore 9:30» degli occhiali, e l'utente parlava di Marini. "" = si puo'."""
    if azione in ("sposta", "copia", "rinomina", "crea_cartella", "comprimi", "cestina") and solo_la_riga(chiesto):   # «agenda gennaio.txt» finito in «Marini alle 17/» (26/12/2026)
        o, m = voluta(chiesto)
        return (f"NON SPOSTATO: i file e le cartelle restano dove sono. L'utente parla di una riga scritta dentro al documento, e le va cambiata solo l'ora: {o}:{m:02d}. Leggi il documento con pc_file_leggi, azione «leggi»; "
                "poi cambia quella riga con pc_file_cambia, azione «cambia_testo».")
    if not (visto := stato.get("ora_da_cambiare")) or azione not in ("cambia_testo", "sposta_righe", "scrivi") or not isinstance(a, dict):
        return ""
    dove, testo, vecchia, forse = visto
    solo = lambda f: re.split(r"[\\/]", str(f).strip())[-1].lower()  # noqa: E731
    file = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    if not any(f and solo(f).rsplit(".", 1)[0] == solo(dove).rsplit(".", 1)[0] for f in file) and not (azione == "cambia_testo" and any(f for f in file)):
        return ""
    if forse:
        return ("NON CAMBIATO: le righe di cui puo' parlare l'utente sono " + str(len(forse)) + ": " + "; ".join(f"«{r[:160]}»" for r in forse) + ". Non scegliere tu, e non cambiarle tutte: chiedigli quale, elencandole.")
    cerca = str(a.get("cerca") or "").strip()
    if azione != "cambia_testo" or not cerca or not vecchia:
        return ""
    sue = [r.strip() for r in testo.replace("\r", "").split("\n") if liscio(cerca) in liscio(r)]
    if not sue or vecchia in sue and (len(sue) == 1 or not a.get("tutte")) or (chiave := ("ora", cerca)) in stato.setdefault("ora_fermate", set()):
        return ""
    stato["ora_fermate"].add(chiave)
    return f"NON CAMBIATO: «{cerca[:80]}» sta in «{sue[0][:120]}», e la riga di cui parla l'utente e' «{vecchia[:160]}»: si cambia solo quella."


def nota(stato: dict, dove: list[str], chiesto) -> str:
    """Sotto ai documenti appena letti: il cambio gia' scritto, o le righe fra cui l'utente deve scegliere. Se piu' d'uno ha una riga cosi', non si sa quale: niente."""
    from . import al_posto_suo   # solo qui: si appoggia a tanti
    if "cambia_testo" in (stato.get("fatto_ai_file") or ()) or not voluta(chiesto) or quale_dei_due._TUTTI.search(str(chiesto)[:3000]):
        return ""
    letti = stato.get("documenti_letti") or {}
    trovati = [(d, letti[d], c) for d in dove if d in letti and d.lower().endswith(TIPI) and any(c := cambio(chiesto, re.split(r"[\\/]", d)[-1], letti[d]))]
    if len(trovati) != 1:
        return ""
    dove, testo, (vecchia, nuova, forse) = trovati[0]
    stato["ora_da_cambiare"] = (dove, testo, vecchia, forse)
    if forse:
        sue = [frozenset(liscio(p) for p in re.findall(r"[^\W\d_]{3,}", r)) for r in forse]
        chi = {p for p in re.findall(r"[^\W\d_]{3,}", liscio(chiesto)) if all(p in s for s in sue) and p not in quale_dei_due._COMUNI and p not in ("ore", "ora", "alle", "dalle")}
        if chi and len(forse) <= 5:
            quale_dei_due._chiedi(stato, str(chiesto), chi, [r[:160] for r in forse], ("ora", dove, *forse))   # la domanda la fa l'app: con «chiedigli quale» scritto qui, l'AI le ha cambiate tutte e due, e un'altra ancora (26/12/2026)
        return "\n\n(Dall'app: le righe di cui puo' parlare l'utente sono " + str(len(forse)) + ": " + "; ".join(f"«{r[:160]}»" for r in forse) + ". Non cambiare niente: chiedigli quale, elencandole.)"
    cerca, metti = _pezzo(vecchia, nuova, testo, bool(stato.get("legge_foto")))
    if not cerca:
        return f"\n\n(Dall'app: la riga di cui parla l'utente e' «{vecchia[:200]}», e deve diventare «{nuova[:200]}». Le altre non si toccano.)"
    a = {"azione": "cambia_testo", "file": [dove], "cerca": cerca, "testo": metti}
    al_posto_suo.promessa(stato, [("pc_file_cambia", a)])
    return f"\n\n(Dall'app, il cambio che ha chiesto, gia' pronto: pc_file_cambia {json.dumps(a, ensure_ascii=False)}. Le altre righe non si toccano.)"
