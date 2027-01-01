"""«Il portone costa 2.340 e non 2.430, sistema anche quello che cambia di conseguenza» (1/1/2027).

Jack ha corretto il prezzo e la quota, e ha detto «acconto del 30%: era 729 euro, ora 702»: nel verbale c'era ancora scritto 729.
- nota():     un numero di un documento e' cambiato, e nello stesso documento ce n'e' un altro che viene da lui («il 30 per cento, cioè 729 euro», «fra le dodici famiglie: 202,50 euro»): quanto fa adesso;
- da_fare():  la risposta dice «era 729, ora 702», e nel documento il 729 c'e' ancora: la chiamata che lo cambia.
Il rapporto deve stare scritto nella stessa frase, e il conto di prima deve tornare. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio

_TIPI = (".docx", ".odt", ".txt", ".md", ".rtf")
_N = r"(?<![\d.,/:])(?:\d{1,3}(?:\.\d{3})+|\d{1,7})(?:,\d{1,2})?(?![\d/:]|[.,]\d)"
_NUMERO = re.compile(_N)
_PERCENTO = re.compile(r"(?<![\d.,])(\d{1,3}(?:,\d{1,2})?)\s?(?:%|per ?cento\b|percent\b)", re.I)
_PAROLE = {p: i for i, p in enumerate("due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti".split(), 2)} | {"meta": 2}
_VUOLE = re.compile(r"\b(?:di conseguenza|conseguen\w+|(?:anche|pure) (?:quello|quelli|tutto quello|il resto|i conti|i totali|il totale|le cifre|i numeri) (?:che )?|(?:rifa\w*|ricalcol\w+|aggiorn\w+|sistem\w+|corregg\w+) (?:anche |pure |tutti |poi )?(?:i conti|i totali|il totale|le cifre|le quote|il conto|dappertutto)|dappertutto|ovunque|accordingly|everything that depends)\b")


def _valore(t: str) -> float:
    return float(t.replace(".", "").replace(",", "."))


def _scritto(v: float, come: str) -> str:
    """Il numero nuovo, scritto come quello di prima."""
    if abs(v - round(v)) < .005:
        t = f"{round(v):,}" + (",00" if come.endswith(",00") else "")
    else:
        t = f"{v:,.2f}"
    t = t.replace(",", "§").replace(".", ",").replace("§", ".") if abs(v - round(v)) >= .005 else t.replace(",00", "@").replace(",", ".").replace("@", ",00")
    return t if "." in come or _valore(come) < 1000 else re.sub(r"\.(?=\d{3})", "", t)


def _il_cambio(cerca: str, testo: str) -> tuple[str, str] | None:
    """L'unico numero diverso fra prima e dopo."""
    a, b = _NUMERO.findall(cerca[:4000]), _NUMERO.findall(testo[:4000])
    diversi = [(x, y) for x, y in zip(a, b) if _valore(x) != _valore(y)] if len(a) == len(b) else []
    return diversi[0] if len({(_valore(x), _valore(y)) for x, y in diversi}) == 1 and _valore(diversi[0][0]) >= 10 else None


def _frasi(testo: str) -> list[str]:
    return [f for r in testo[:400_000].split("\n") for f in re.split(r"(?<=[.!?;])\s{1,3}(?=[A-ZÀ-Ý«])", r) if 8 < len(f) < 900]


def dipendono(testo, era: str, ora: str) -> list[tuple[str, str, str, str]]:
    """[(la frase, il numero che c'e', quanto fa adesso, perche')]."""
    a, b, fuori = _valore(era), _valore(ora), []
    for frase in _frasi(str(testo or "")):
        rapporti = [(float(m[1].replace(",", ".")) / 100, f"il {m[1]} per cento") for m in _PERCENTO.finditer(frase)]
        pct = [m.span(1) for m in _PERCENTO.finditer(frase)]
        quanti = {_PAROLE[p] for p in re.findall(r"[a-z]{3,}", liscio(frase)) if p in _PAROLE}
        numeri = [m for m in _NUMERO.finditer(frase) if m.span() not in pct and not any(s <= m.start() < e for s, e in pct)]
        quanti |= {int(_valore(m[0])) for m in numeri if re.fullmatch(r"\d{1,3}", m[0]) and 2 <= int(m[0]) <= 400}
        rapporti += [(1 / k, f"diviso {k}") for k in quanti] + [(k, f"per {k}") for k in quanti]
        for m in numeri:
            n = _valore(m[0])
            if n == a or n < 5:
                continue
            buoni = [(r, p) for r, p in rapporti if abs(a * r - n) < (.0051 if "," in m[0] else .0051 if abs(a * r - round(a * r)) < .005 else .5) and abs(r - 1) > 1e-9 and p != f"per {int(n)}" and p != f"diviso {int(n)}"]
            if len({round(b * r, 2) for r, _p in buoni}) == 1:
                nuovo = _scritto(b * buoni[0][0], m[0])
                if (frase, m[0], nuovo) not in [x[:3] for x in fuori] and nuovo != m[0]:
                    fuori.append((frase, m[0], nuovo, buoni[0][1]))
    return fuori[:6]


def _uno(a: dict) -> str:
    f = a.get("file")
    f = f[0] if isinstance(f, list) and len(f) == 1 else f
    return f if isinstance(f, str) else ""


def _testo_di(stato: dict, file: str) -> str:
    corto = re.split(r"[\\/]", file)[-1].lower()
    return next((str(t) for d, t in (stato.get("documenti_letti") or {}).items() if re.split(r"[\\/]", str(d))[-1].lower() == corto), "")


def nota(stato: dict, azione: str, a: dict, chiesto) -> str:
    """Sotto a «Cambiato «2.430» → «2.340»»."""
    file = _uno(a)
    if azione != "cambia_testo" or not file.lower().endswith(_TIPI) or not (c := _il_cambio(str(a.get("cerca") or ""), str(a.get("testo") or ""))):
        return ""
    stato.setdefault("numeri_cambiati", []).append((file, *c))
    dette = stato.setdefault("conseguenze_dette", [])
    nuove = [x for x in dipendono(_testo_di(stato, file), *c) if (x[1], x[2]) not in dette]
    if not nuove:
        return ""
    dette += [(x[1], x[2]) for x in nuove]
    righe = "\n".join(f"- «{f[:200]}»: {n} era {perche} di {c[0]}; adesso fa {ora}" for f, n, ora, perche in nuove)
    return (f"\n\nVIENE DA QUEL NUMERO, nello stesso documento:\n{righe}\n" + ("L'utente ha chiesto di sistemare anche questi: cambiali adesso, uno per volta, con cambia_testo." if _VUOLE.search(liscio(str(chiesto or "")[:6000])) else
            "L'utente non ha chiesto di cambiarli: non toccarli, ma nella risposta digli che ci sono e quanto farebbero adesso."))


# ------------------------------------------------------------------ «era 729 euro, ora 702», e nel documento c'e' ancora 729

_U = r"(?:\s?(?:€|euro|eur))?"
_COPPIE = (re.compile(rf"({_N}){_U}\s{{0,2}}(?:→|->|=>|⟶)\s{{0,2}}(?:€ ?)?({_N})"), re.compile(rf"\b(?:era(?:no)?|prima(?: era(?:no)?)?)\s(?:€ ?)?({_N}){_U},?\s(?:e )?(?:ora|adesso)(?: (?:è|e'|sono|fa|diventa))?\s(?:€ ?)?({_N})", re.I),
           re.compile(rf"\b(?:passat[oa]|cambiat[oa]|corrett[oa]|aggiornat[oa]|portat[oa]|passa)\sda\s(?:€ ?)?({_N}){_U}\sa\s(?:€ ?)?({_N})", re.I))
_ALLA_ROVESCIA = re.compile(rf"({_N}){_U}\s?(?:\((?:era(?:no)?|prima(?: era(?:no)?)?|invece di)\s(?:€ ?)?({_N}){_U}\)|(?:invece di|al posto di|anziché)\s(?:€ ?)?({_N}))", re.I)


def coppie(risposta) -> list[tuple[str, str]]:
    """[(com'era, com'e' adesso)] dette nella risposta. Solo numeri che si riconoscono: 729, 2.430, 202,50; non «6» o «2»."""
    t, fuori = re.sub(r"[*_`]", "", str(risposta or "")[:12_000]), []
    for forma in _COPPIE:
        fuori += [(m[1], m[2]) for m in forma.finditer(t)]
    fuori += [(m[2] or m[3], m[1]) for m in _ALLA_ROVESCIA.finditer(t)]
    return [(a, b) for a, b in dict.fromkeys(fuori) if _valore(a) != _valore(b) and (_valore(a) >= 100 or "," in a)]


def in_quale_file(stato: dict, risposta) -> str:
    """Il documento da rileggere: quello, uno solo, dove in questa richiesta e' cambiato un numero, e la risposta ne racconta. "" = niente da guardare."""
    file = {f for f, _a, _b in stato.get("numeri_cambiati") or []}
    return next(iter(file)) if len(file) == 1 and [c for c in coppie(risposta) if c not in stato.get("coppie_guardate", ())] else ""


_NON_L_HO_FATTO = re.compile(r"\b(?:non (?:l['’]?|lo |la |li |le )?(?:ho|abbiamo|ha) (?:\w+ )?(?:toccat|cambiat|modificat|aggiornat|corrett|scritt)\w|non (?:toccat|cambiat|modificat|aggiornat)\w|(?:l['’]?|li |le )ho lasciat\w|lasciat\w (?:com['’]?e|così|cosi|stare)|rest(?:a|ano|erebbe) (?:com['’]?e|da|quell)|se (?:vuoi|ti va|preferisci)|vuoi che|dimmi se|dovrebbe|sarebbe|farebbe\w*|andrebbe|potrei|posso (?:sistemar|cambiar|aggiornar)\w*|da (?:sistemare|aggiornare|cambiare|rivedere)|if you|not changed|want me)\b", re.I)


def _detto_come_fatto(risposta: str, era: str, ora: str) -> bool:
    """La frase che racconta quel cambio non dice che e' rimasto com'era, e non lo sta proponendo."""
    t = re.sub(r"[*_`]", "", str(risposta or "")[:12_000])
    for r in t.split("\n"):
        for m in re.finditer(re.escape(era), r):
            if ora in r[max(0, m.start() - 60):m.end() + 60] and _NON_L_HO_FATTO.search(r[max(0, m.start() - 160):m.end() + 200]):
                return False
    return True


def da_fare(stato: dict, risposta, file: str, testo: str, chiesto="") -> tuple[str, dict] | None:
    """La chiamata che scrive il primo numero detto e non scritto. Solo se nel documento quello vecchio c'e' una volta sola, e quello nuovo no."""
    for era, ora in coppie(risposta):
        if (era, ora) in stato.setdefault("coppie_guardate", []):
            continue
        stato["coppie_guardate"].append((era, ora))
        if not _VUOLE.search(liscio(str(chiesto or "")[:6000])) or not _detto_come_fatto(risposta, era, ora):   # «l'acconto non toccarlo»: la risposta lo racconta, e nel file resta com'e'
            continue
        posti = [m for m in _NUMERO.finditer(testo) if _valore(m[0]) == _valore(era)]
        if len(posti) != 1 or any(_valore(m[0]) == _valore(ora) for m in _NUMERO.finditer(testo)):
            continue
        m = posti[0]
        riga_da, riga_a = testo.rfind("\n", 0, m.start()) + 1, testo.find("\n", m.end())
        riga_a = len(testo) if riga_a < 0 else riga_a
        davanti = re.search(r"(?:[^\s|]+ ){0,3}$", testo[riga_da:m.start()])[0]
        dietro = re.match(r"(?: [^\s|]+){0,1}", testo[m.end():riga_a])[0]
        return "pc_file_cambia", {"azione": "cambia_testo", "file": [file], "cerca": davanti + m[0] + dietro, "testo": davanti + _scritto(_valore(ora), m[0]) + dietro}
    return None


def nota_dopo(c: dict) -> str:
    return (f"(Controllo automatico di Jack, non dell'utente) Nella risposta dicevi che quel numero era gia' cambiato, e nel documento c'era ancora quello di prima: l'ha appena scritto l'app ({json.dumps(c['cerca'], ensure_ascii=False)} → {json.dumps(c['testo'], ensure_ascii=False)}). "
            "Adesso ridai la risposta, con tutto quello che hai cambiato.")
