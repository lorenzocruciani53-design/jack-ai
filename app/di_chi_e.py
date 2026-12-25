"""Un dato detto accanto al nome di uno, ed e' di un altro (25/12/2026).

Sei curriculum letti, e nel racconto: «la lettera è per Sonia Ferri, che può cominciare il 07/01/2027». Il 7 gennaio era di un altro: nel suo c'era scritto 18 gennaio. Con la stessa svista, in un foglio
Excel una riga prende il telefono di quella sopra, e non se ne accorge nessuno. I documenti letti sono li' interi: il nome sta in uno solo, e i suoi giorni, i suoi telefoni e i suoi importi pure.

Parla solo quando e' sicuro: nella frase (o nella riga) c'e' un nome solo, il dato non sta nel suo documento, sta in quello di un altro, e non l'ha detto l'utente. Se quel dato e' un paragone («undici
giorni prima del 18 gennaio», «contro 1.790,00») o un conto («meta' subito, 610,00») sta zitto: sono frasi giuste. Solo regole, niente AI."""
from __future__ import annotations

import re

from . import quando_detto, tappe
from .quale_riga import liscio

QUANTI = 40
_FOGLI = (".xlsx", ".xlsm", ".xls", ".csv", ".ods")   # in un foglio ci stanno tutti: non e' di nessuno
_COPPIA = re.compile(r"(?<![\w'’])([A-ZÀ-Þ][\w'’]{2,24})[ \t]{1,3}([A-ZÀ-Þ][\w'’]{2,24})(?![\w'’])")
_TELEFONO = re.compile(r"(?<![\w.,/-])\+?\d(?:[\s./-]?\d){7,14}(?![\w/-])")
_IMPORTO = re.compile(r"(?<![\w.,/-])\d{1,3}(?:\.?\d{3})*,\d{2}(?![\w/-]|[.,]\d)")
_FRASE = re.compile(r"(?<=[.!?;])\s+")
# Parole che stanno in cima a tanti documenti e non sono il nome di nessuno: con «Curriculum Vitae» preso per un nome, ogni frase con «curriculum» diventava di quella persona.
_NON_NOMI = frozenset("""curriculum vitae cv scheda personale personali anagrafica cliente clienti fattura ricevuta preventivo contratto lettera documento ordine buono bolla
    numero data nome cognome spett spettabile gentile egregio egregia signor signora dott dottor avv ing dati contatti contatto profilo professionale informazioni formato europeo
    europass candidato candidata esperienza esperienze telefono cellulare indirizzo via viale piazza corso disponibile disponibilita lavoro paga lorda netta totale scadenza srl spa snc
    sas societa ditta azienda studio resume profile personal contact information invoice customer name phone address date lebenslauf rechnung kunde factura datos personales facture
    client dados fatura""".split())
# Il dato che viene subito dopo e' di qualcun altro, e la frase lo dice: «prima del 18 gennaio», «contro 1.790,00», «dopo chi comincia il 7», «non il 7 gennaio».
_CONFRONTO = re.compile(r"\b(?:prima d\w{1,4}|dopo|contro|rispetto|piu (?:di|del|dei|tardi|presto|basso|alto)|meno d\w{1,3}|invece|anziche|al posto|a differenza|non|chi|altr[oaie]|segu\w{1,4}|before"
                        r"|after|than|versus|vs|instead|not?|unlike|others?|"
                        r"antes|despues|contra|en lugar|otr[oa]s?|avant|apres|contre|au lieu|pas|autres?|vor|nach|gegen|als|statt|nicht|andere\w?|depois|em vez|nao|outr[oa]s?)\b")
_DURATA = re.compile(r"\b(?:giorn[oi]|settiman[ae]|mes[ei]|days?|weeks?|months?|dias?|semanas?|jours?|semaines?|mois|tage?n?|wochen?|monate?n?)\b")


def _telefoni(testo: str) -> dict[str, str]:
    return {re.sub(r"\D", "", m[0])[-9:]: m[0].strip() for m in _TELEFONO.finditer(testo) if not quando_detto.giorni(m[0])}


def _importi(testo: str) -> dict[str, str]:
    return {m[0].replace(".", ""): m[0] for m in _IMPORTO.finditer(testo)}


def _dati(testo: str) -> dict[tuple, str]:
    """I giorni, i telefoni e gli importi di quel testo: {(che cos'e', valore): com'e' scritto}."""
    return {("giorno", *k): v for k, v in quando_detto.giorni(testo).items()} | {("numero", k): v for k, v in _telefoni(testo).items()} | {("importo", k): v for k, v in _importi(testo).items()}


def _carte(stato: dict) -> list[dict]:
    """I documenti letti che parlano ognuno di uno solo, coi nomi che stanno soltanto li'."""
    letti = [(d, t) for d, t in (stato.get("documenti_letti") or {}).items() if t.strip() and not d.lower().endswith(_FOGLI)]
    if not 2 <= len(letti) <= QUANTI:
        return []
    chiave = tuple((d, len(t)) for d, t in letti)
    if (tenute := stato.get("carte_lette")) and tenute[0] == chiave:
        return tenute[1]
    parole = [set(re.findall(r"[^\W\d_]{3,}", liscio(t))) for _d, t in letti]
    carte = []
    for k, (dove, testo) in enumerate(letti):
        altre = set().union(*(p for i, p in enumerate(parole) if i != k))
        cima = "\n".join([r for r in testo.splitlines() if r.strip()][:4])   # il nome di chi e' sta in alto
        coppie = {(liscio(m[1]), liscio(m[2])) for r in testo.splitlines() for m in _COPPIA.finditer(r)}
        suoi = {c for c in coppie if c[0] not in altre and c[1] not in altre}
        # Sonia Ferri e Luca Ferri: il cognome sta in due documenti, ma nome e cognome insieme in uno solo. Da sola vale una parola che sta soltanto li'.
        capo = next((c for m in _COPPIA.finditer(cima) if not (c := (liscio(m[1]), liscio(m[2])))[0] in _NON_NOMI and c[1] not in _NON_NOMI
                     and not any(c[0] in p and c[1] in p for i, p in enumerate(parole) if i != k)), None)
        carte.append({"dove": dove, "nomi": suoi | ({capo} if capo else set()), "capo": capo, "sole": {p for p in capo or () if len(p) > 3 and p not in altre}, "dati": _dati(testo)})
    stato["carte_lette"] = (chiave, carte)
    return carte


def _di_quale(riga: str, carte: list[dict]) -> list[dict]:
    parole = set(re.findall(r"[^\W\d_]{3,}", liscio(riga)))
    return [c for c in carte if any(a in parole and b in parole for a, b in c["nomi"]) or c["sole"] & parole]


def _centesimi(come: str) -> int:
    return int(re.sub(r"\D", "", come))


def _un_conto(come: str, suoi: dict) -> bool:
    """Quell'importo si ricava dai suoi: la meta', una rata, una percentuale, l'IVA, la somma o la differenza di due."""
    vale, loro = _centesimi(come), [_centesimi(v) for k, v in suoi.items() if k[0] == "importo"][:60]
    return any(abs(x - vale) <= 1 for a in loro for x in (*(a / n for n in (*range(2, 13), 18, 24, 36)), *(a * p / 100 for p in (4, *range(5, 100, 5), 22, 33)), a * 1.22, a * 1.1, a * 1.04, a / 1.22)) \
        or any(vale in (a + b, a - b) for a in loro for b in loro if a != b)


def _altrui_apposta(che: tuple, come: str, riga: str, suoi: dict) -> bool:
    """Il dato e' di un altro e la frase va bene lo stesso: un paragone o un conto. In una tabella i paragoni non ci sono: li' resta solo il conto."""
    if che[0] == "importo" and _un_conto(come, suoi):
        return True
    if "|" in riga:
        return False
    prima = liscio(riga[:max(riga.find(come), 0)])[-70:]
    return (che[0] != "numero" and any(k in suoi and k[0] == che[0] for k in _dati(riga))   # accanto c'e' anche quello giusto
            or bool(_CONFRONTO.search(re.split(r"[,;:()]", prima)[-1])) or che[0] == "giorno" and bool(_DURATA.search(liscio(riga))))


def _righe(testo: str):
    """Le frasi e le righe, ognuna col nome di chi parla: i sottopunti sono di quello scritto sopra."""
    for riga in testo.split("\n")[:600]:
        if riga.strip():
            dentro = riga[:1].isspace()
            for pezzo in [riga] if "|" in riga else _FRASE.split(riga):
                yield pezzo.strip(), dentro


def di_un_altro(stato: dict, testo: str, chiesto: str) -> list[tuple[str, str, str, dict, dict]]:
    """[(che cos'e', com'e' scritto, la riga, di chi si parla, di chi e' davvero)]."""
    carte = _carte(stato)
    if not carte or not isinstance(testo, str):
        return []
    detti, sopra, fuori = _dati(chiesto[:6000]), None, []
    for riga, dentro in _righe(testo[:60_000]):
        di = _di_quale(riga, carte)
        if not di and dentro and sopra:
            di = [sopra]
        elif not dentro:
            sopra = di[0] if len(di) == 1 else None
        if len(di) != 1:
            continue
        for che, come in _dati(riga).items():
            if che not in di[0]["dati"] and che not in detti and (veri := [c for c in carte if c is not di[0] and che in c["dati"]]) and not _altrui_apposta(che, come, riga, di[0]["dati"]):
                fuori.append((che[0], come, riga, di[0], veri[0]))
    return fuori[:6]


def _chi(c: dict) -> str:
    return "«" + re.split(r"[\\/]", c["dove"])[-1] + "»"


def _detto(trovati: list[tuple]) -> str:
    voci = []
    for che, come, riga, suo, vero in trovati:
        stessi = list(dict.fromkeys(v for k, v in suo["dati"].items() if k[0] == che))
        voci.append(f"«{come}» in «{riga[:110]}»: in {_chi(suo)} non c'e'" + (f" (li' c'e' {', '.join(f'«{x}»' for x in stessi[:4])})" if stessi else "") + f", sta in {_chi(vero)}")
    return "; ".join(voci)


def nella_risposta(stato: dict, risposta: str, chiesto: str) -> str:
    """Prima di rispondere. "" = tutto suo."""
    trovati = di_un_altro(stato, tappe.di_questa(stato, risposta), chiesto)
    return f"Hai scambiato i dati di uno con quelli di un altro: {_detto(trovati)}. Rileggi i documenti qui sopra e correggi; se quel dato e' finito anche in un file, correggi pure il file." if trovati else ""


def _a_righe(dato, fondo: int = 0) -> list[str]:
    """Le righe di quello che sta per scrivere: una riga di tabella e' una riga sola."""
    if fondo > 5:
        return []
    if isinstance(dato, str):
        return dato.split("\n")
    if isinstance(dato, dict):
        semplici = [str(v) for v in dato.values() if isinstance(v, (str, int, float)) and "\n" not in str(v)]
        return [" | ".join(semplici), *(r for v in dato.values() if isinstance(v, (list, dict)) or isinstance(v, str) and "\n" in v for r in _a_righe(v, fondo + 1))]
    if isinstance(dato, list):
        if dato and all(isinstance(v, (str, int, float, type(None))) for v in dato):
            return [" | ".join(str(v) for v in dato if v is not None)]
        return [r for v in dato for r in _a_righe(v, fondo + 1)]
    return []


def nel_file(stato: dict, argomenti: dict, chiesto: str) -> str:
    """Prima di scrivere un documento o un foglio: la riga di uno col telefono di un altro. Una volta sola: se insiste, puo' aver ragione lei."""
    if stato.get("scambi_detti") or not _carte(stato):
        return ""
    corpo = [argomenti.get(k) for k in ("fogli", "tabella", "sezioni", "righe", "contenuto", "testo") if argomenti.get(k)]
    if not (trovati := di_un_altro(stato, "\n".join(_a_righe(corpo))[:60_000], chiesto)):
        return ""
    stato["scambi_detti"] = True
    return f"NON SCRITTO: hai scambiato i dati di uno con quelli di un altro. {_detto(trovati)}. Rifai la chiamata coi dati giusti."
