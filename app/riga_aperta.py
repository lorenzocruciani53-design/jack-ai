"""Lo stesso numero in due righe: quella ancora aperta. E il nome di una riga del programma, che non e' un file (25/12/2026).

Provando Jack con un'AI vera. «Chi ce l'ha in giro la bici numero 7?»: nel programma la 7 c'era due volte, una gia' riportata alle 11:05 e una ancora fuori, e Jack le ha dette tutte e due
chiedendo «quale intende?». Lo dice la colonna «Riportata»: piena in una, vuota nell'altra.
Un'altra volta il nome di una riga della finestra davanti l'ha cercato fra i file, non l'ha trovato, e si e' fermato."""
from __future__ import annotations

import re

from . import quale_riga
from .quale_riga import liscio

_COLONNE = re.compile(r"(?m)^\s*\(Tabella, colonne: ([^\n]{1,600})\)\s*$")
_UNA_RIGA = re.compile(r"(?m)^\s*(\d+)\. (?:riga|voce di elenco|voce): ([^\n]{1,500})$")
# Le colonne che si riempiono quando una cosa e' finita.
_FINITA = re.compile(r"\b(?:riportat\w*|rientr\w*|restituit\w*|riconsegn\w*|res[oa]\b|ritirat\w*|consegnat\w*|pagat\w*|saldat\w*|incassat\w*|chius\w*|conclus\w*|evas\w*|spedit\w*|fine\b|finit\w*|uscit[oa] il|data uscita|"
                     r"dimess\w*|risolt\w*|completat\w*|archiviat\w*|returned|return date|paid|closed|delivered|completed|end(?:ed)?\b|resolved|checked out|zuruck\w*|bezahlt\w*|erledigt\w*|geliefert\w*|rendue?s?\b|paye[es]?\b|"
                     r"livre[es]?\b|devuelt\w*|pagad\w*|entregad\w*|devolvid\w*|pago em|pago il|pagato il)")
# «la bici 7», «il tavolo 4»: qui basta un numero qualunque, perche' conta solo se nella tabella c'e' due volte, e una sola e' ancora aperta.
_UN_NUMERO = re.compile(r"(?<![\w.,:/€$-])(\d{1,8})(?![\w:/%€$]|[.,]\d|\s?(?:euro|eur|€|%|giorn|or[ae]\b|minut|mes[ei]\b|ann[oi]\b|settiman|volt|km\b|kg\b|days?\b|hours?\b))", re.I)
_NON_ANCORA = re.compile(r"(?:|-+|—|–|no|n/d|n\.d\.|non ancora|not yet|nein|non|nao|da fare|in corso|open|aperta?)")

_ALTRE, _ALTRA = "Le altre sono", "L'altra e'"


def _righe(esito: str) -> tuple[list[str], list[tuple[int, list[str]]]]:
    m = _COLONNE.search(esito)
    if not m:
        return [], []
    colonne = [c.strip() for c in m[1].split("|")]
    dopo = esito[m.end():m.end() + 40_000]
    altra = _COLONNE.search(dopo)
    righe = []
    for r in _UNA_RIGA.finditer(dopo[:altra.start()] if altra else dopo):
        celle = [c.strip() for c in r[2].replace("[cursore qui]", "").split(" | ")]
        if len(celle) >= 2:
            righe.append((int(r[1]), celle + [""] * (len(colonne) - len(celle))))
    return colonne, righe


def nota(chiesto, esito) -> str:
    """Da aggiungere a un elenco con una tabella. "" = il numero detto c'e' una volta sola, o la tabella non dice quale e' finita."""
    if not isinstance(chiesto, str) or not isinstance(esito, str) or "(Tabella, colonne:" not in esito:
        return ""
    colonne, righe = _righe(esito)
    finite = [i for i, c in enumerate(colonne) if _FINITA.search(liscio(c))]
    if not righe or not finite:
        return ""
    note = []
    for codice in dict.fromkeys([*quale_riga.codici(chiesto), *_UN_NUMERO.findall(chiesto[:3000])[:8]]):
        sue = [(n, c) for n, c in righe if any(liscio(x) == liscio(codice) for x in c[:3])]
        if len(sue) < 2:
            continue
        for i in finite:
            aperte = [(n, c) for n, c in sue if i < len(c) and _NON_ANCORA.fullmatch(liscio(c[i]))]
            if len(aperte) == 1:
                (n, c), chiuse = aperte[0], [x for x in sue if x[0] != aperte[0][0]]
                note.append(f"«{codice}» c'e' in {len(sue)} righe. Quella ancora aperta, con «{colonne[i]}» vuota, e' una sola: la {n}, «{' | '.join(x for x in c if x)[:200]}». "
                            f"{_ALTRE if len(chiuse) > 1 else _ALTRA} gia' chius{'e' if len(chiuse) > 1 else 'a'} "
                            f"(«{' | '.join(x for x in chiuse[0][1] if x)[:120]}»): se l'utente chiede com'e' adesso, la risposta e' quella aperta, da sola, senza chiedergli quale.")
                break
    return "\n(Dall'app: " + " ".join(note[:2]) + ")" if note else ""


_NON_C_E = re.compile(r"(?i)\bnon (?:trovo|ho trovato|c['e]+ (?:nessun|niente|un file)|esiste)|\bnessun file\b|\bniente\b")


def _nudo(x) -> str:
    return " ".join(re.sub(r"[^\w]+", " ", liscio(x)).split())


def _cercati(a) -> list[str]:
    f = a.get("file") if isinstance(a, dict) else None
    return [x for x in ([f] if isinstance(f, str) else list(f or []) if isinstance(f, (list, tuple)) else []) + [a.get("cerca"), a.get("cartella")] if isinstance(x, str) and len(x.strip()) >= 3] if isinstance(a, dict) else []


def non_e_un_file(stato: dict, a: dict, esito, chiesto="") -> str:
    """Il nome cercato fra i file e' una riga (o un pulsante) della finestra davanti: si dice, col suo numero. "" = non c'entra.
    Se di righe cosi' ce n'e' piu' d'una, quella di cui parla l'utente: per «Senza uova» gli indicava la scheda di un'altra bambina (26/12/2026)."""
    if not isinstance(esito, str) or not _NON_C_E.search(esito[:400]) or not (detti := _cercati(a)):
        return ""
    chiave = stato.get("elenco_davanti")
    elenco = (stato.get("elenchi_pc") or {}).get(chiave) if chiave else None
    if not isinstance(elenco, dict):
        return ""
    for d in detti:
        voluto = _nudo(re.split(r"[\\/]", d.strip().strip("*"))[-1])
        if len(voluto) < 3:
            continue
        trovate = []
        for n, voce in elenco.items():
            parti = [_nudo(x) for x in (str(voce[1]), *str(voce[1]).split(" | "))]
            if voluto in parti or len(voluto) >= 6 and parti[0].startswith(voluto + " "):
                trovate.append(n)
        if not trovate:
            continue
        n, altre = trovate[0], ""
        if str(elenco[n][0]).startswith(("riga", "voce")):
            from . import la_sua_riga   # solo qui: si appoggia a questo
            sue = la_sua_riga.quali(la_sua_riga._tabella(elenco), chiesto)
            righe = [x for x in trovate if str(elenco[x][0]).startswith(("riga", "voce"))]
            if len(sue) == 1:
                n = sue[0]
            elif len(righe) > 1:
                altre = f" C'e' in {len(righe)} righe ({', '.join(f'{x} «{str(elenco[x][1])[:70]}»' for x in righe[:4])}): usa quella di cui parla l'utente."
        tipo, nome = str(elenco[n][0]), str(elenco[n][1])
        browser = chiave[0] == "browser"
        apri = "" if browser or not tipo.startswith(("riga", "voce")) else ", e «doppio»: true se si apre col doppio clic"
        che = f"non e' un file: e' {'la' if tipo.startswith(('riga', 'voce', 'scheda', 'casella')) else 'il'} {tipo} numero {n}" if n in trovate else f"non e' un file: sta in piu' righe, e quella di cui parla l'utente e' la {n},"
        return f"\n(«{d.strip()[:80]}» {che} della finestra che hai davanti, «{nome[:120]}». Si usa con {'pc_browser_clicca' if browser else 'pc_clicca_elemento'}, «numero»: {n}{apri}.{altre})"
    return ""


# Il titolo di questi e' il nome di un file, o di una pagina: li' cercarlo non e' uno sbaglio.
_APRE_DOCUMENTI = re.compile(r"(?i)\.\w{2,5}\b|\b(?:word|excel|powerpoint|libreoffice|openoffice|onlyoffice|writer|calc|impress|blocco note|notepad|textedit|pages|numbers|keynote|acrobat|reader|foto|photos|anteprima|preview|paint|gimp|krita|"
                             r"chrome|edge|firefox|safari|opera|brave|esplora file|esplora risorse|file explorer|finder|dolphin|nautilus|whatsapp|visual studio code)\b")


def e_il_programma(stato: dict, a: dict, esito) -> str:
    """Il «file» che cerca e' il titolo di una finestra aperta: quale. Con un'AI vera, «Mensa scolastica» cercato tre volte fra i file per cambiarci dentro una parola (26/12/2026). "" = no."""
    if not isinstance(esito, str) or not _NON_C_E.search(esito[:400]):
        return ""
    aperte = [str(f).lstrip("» ").strip() for f in (stato.get("finestra_vista"), *(stato.get("aperte_adesso") or ()), *(stato.get("aperte_prima") or ())) if f]
    for d in _cercati(a):
        voluto = _nudo(re.split(r"[\\/]", d.strip().strip("*"))[-1])
        for f in aperte:
            if len(voluto) >= 5 and not _APRE_DOCUMENTI.search(f) and (_nudo(f) == voluto or _nudo(f).startswith(voluto + " ") and (len(voluto.split()) >= 2 or _nudo(re.split(r"\s[-–—|:]\s", f)[0]) == voluto)):
                return f
    return ""
