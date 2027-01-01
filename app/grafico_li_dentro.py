"""«E mi fai lì dentro un grafico a colonne dei consumi?» (1/1/2027).

Provando Jack con un'AI vera: il foglio della luce, la colonna dei consumi giusta, e poi il grafico disegnato in chat con disegna_grafico. Nel file non c'era. Lo strumento per metterlo nel foglio adesso c'e' («grafico», in
pc_foglio), ma l'altro l'AI lo conosce da prima e ci ricasca: qui la chiamata si gira.
- al_suo_posto(): disegna_grafico diventa pc_foglio, quando l'utente lo vuole nel file e si sa quale file e' e quale colonna. None = va bene in chat;
- manca():        sta per rispondere, e nel file il grafico non c'e'. Una volta.
Solo regole. Sta sul server."""
from __future__ import annotations

import json
import re

from . import estranei
from .quale_riga import liscio

DA_VERSIONE = 28   # pc_strumenti.VERSIONE: da qui pc_foglio sa fare «grafico»
_GRAFICO = re.compile(r"\b(?:grafic[oi]|istogramm\w|diagramm\w (?:a|con)|charts?|graph)\b")
_DENTRO = re.compile(r"\b(?:li|la|qui|ci) dentro\b|\bdentro (?:al|allo|all'|nel|nello|nell'|a quel|in quel|a questo|in questo|lo stesso)|\b(?:nel|nello|in quel|in questo|sul|sullo|al|allo|a quel|a questo) (?:stesso |suo |mio )?(?:file|foglio|excel)\b|\bnell'excel\b|\ball'excel\b"
                     r"|\baccanto (?:ai|alla|alle|a quest\w|a quei|ci)\b|\b(?:in|into|inside|to) (?:the|that|this) (?:same )?(?:file|sheet|workbook|spreadsheet|excel)\b")
_IN_QUEL_FILE = re.compile(_GRAFICO.pattern + r"[^.?!;\n]{0,80}\b(?:nel|in|a|al|su|dentro) (?:file |foglio )?[\w' ]{1,60}\.xls[xm]\b")   # «In spese.xlsx ci sono i conti: fammi vedere un grafico» no: il file viene prima
_ALTROVE = re.compile(r"\b(?:in chat|qui in chat|a parte|(?:un|in un) (?:altro|nuovo) (?:file|foglio|excel)|(?:file|excel) (?:a parte|nuovo)|immagine|png|jpg|power ?point|presentazione|slide|word|pdf|whatsapp)\b")


def lo_vuole(chiesto) -> bool:
    """Nella stessa frase il grafico e il file. «Fammi un grafico delle spese» resta in chat."""
    return any((_GRAFICO.search(p) and _DENTRO.search(p) or _IN_QUEL_FILE.search(p)) and not _ALTROVE.search(p) for p in re.split(r"[?!;\n]|\.(?!xls|\d)", liscio(chiesto)[:20_000]))


def _nome(a) -> str:
    f = a.get("file")
    return str(f[0] if isinstance(f, list) and f else f or "")


def _fatti(stato: dict) -> list[tuple[str, dict, str]]:
    fuori = []
    for nome, a, esito in list(stato.get("fatti_pc") or [])[-80:]:
        try:
            a = json.loads(a) if isinstance(a, str) else a
        except ValueError:   # accorciata: il nome del file sta all'inizio
            a = {"file": m[1], **({"che": c[1]} if (c := re.search(r'"che": ?"(\w+)"', a)) else {})} if (m := re.search(r'"file": ?\[?"([^"]{1,300})"', a)) else {}
        fuori.append((nome, a if isinstance(a, dict) else {}, str(esito)))
    return fuori


def quale(stato: dict) -> str:
    """Il foglio di cui si parla: uno solo, letto o cambiato in questa richiesta. "" = non si sa."""
    from .ragionamento import fallito   # solo qui
    corto = lambda p: re.split(r"[\\/]", p)[-1].lower()  # noqa: E731
    visti = [_nome(a) for nome, a, esito in _fatti(stato) if nome in ("pc_foglio", "pc_file_leggi") and not fallito(nome, esito) and _nome(a).lower().endswith((".xlsx", ".xlsm"))]
    visti += [str(d) for d in stato.get("documenti_letti") or {} if str(d).lower().endswith((".xlsx", ".xlsm"))]
    detti = [v for v in visti if corto(v) in liscio(estranei.intera(stato)) or corto(v).rsplit(".", 1)[0] in liscio(estranei.intera(stato))]
    for elenco in (detti, visti):
        if len({corto(v) for v in elenco}) == 1:
            return max(elenco, key=len)   # «Documenti/luce bar.xlsx» dice di piu' di «luce bar.xlsx»
    return ""


def _gia_messo(stato: dict) -> bool:
    from .ragionamento import fallito
    return any(nome == "pc_foglio" and "grafic" in str(a.get("che") or "").lower() and not fallito(nome, esito) for nome, a, esito in _fatti(stato))


def _numero(v) -> float | None:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    t = re.sub(r"[^\d.,\-]", "", str(v or ""))
    if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+(?:,\d+)?", t):
        t = t.replace(".", "")
    try:
        return float(t.replace(",", "."))
    except ValueError:
        return None


def _colonna(testo: str, voci) -> tuple[str, str]:
    """(il foglio, il nome della colonna) dove stanno i numeri che l'AI voleva disegnare. ("", "") = non ci sono ancora."""
    numeri = [n for v in voci if isinstance(v, (dict, list, tuple)) and (n := _numero(v.get("valore") if isinstance(v, dict) else v[-1] if v else None)) is not None]
    if len(numeri) < 2:
        return "", ""
    meglio, foglio, testa, trovati = (0, "", ""), "", [], {}
    for riga in [*testo.splitlines()[:5000], "[Foglio: ]"]:
        if m := re.match(r"\[Foglio: ?(.*)\]\s*\Z", riga.strip()):
            for i, visti in trovati.items():
                quanti = sum(any(abs(n - x) < .006 for x in visti) for n in numeri)
                if i < len(testa) and testa[i] and quanti >= max(2, .6 * len(numeri)) and quanti > meglio[0]:
                    meglio = (quanti, foglio, testa[i])
            foglio, testa, trovati = m[1].strip(), [], {}
            continue
        campi = [c.strip() for c in riga.split(" | ")]
        if len(campi) < 2:
            continue
        if not testa:
            if sum(bool(re.search(r"[^\W\d_]{2}", c)) for c in campi) >= 2 and not any(re.fullmatch(r"-?[\d.,]+", c) for c in campi):
                testa = campi
            continue
        for i, c in enumerate(campi):
            if (n := _numero(c) if re.fullmatch(r"-?[\d.,]+(?: ?(?:€|euro|%))?", c) else None) is not None:
                trovati.setdefault(i, []).append(n)
    return meglio[1], meglio[2]


def al_suo_posto(stato: dict, a: dict, testo: str, file: str) -> dict | None:
    """La chiamata a pc_foglio da fare al posto di disegna_grafico. testo: il foglio riletto adesso."""
    foglio, colonna = _colonna(testo, a.get("voci") or [])
    if not colonna:
        return None
    tipo = str(a.get("tipo") or "").lower()
    vuole = next((t for t in ("torta", "linee") if t in tipo or t in liscio(estranei.intera(stato))), "barre" if re.search(r"\ba barre\b|\borizzontal", liscio(estranei.intera(stato))) else "colonne")
    return {"file": file, "che": "grafico", "tipo": vuole, "valori": colonna, **({"foglio": foglio} if foglio else {}), **({"titolo": str(a["titolo"])[:120]} if a.get("titolo") else {})}


def serve(stato: dict) -> str:
    """Il file in cui va messo, se lo vuole li' e non c'e' ancora. "" = no."""
    return quale(stato) if stato.get("sul_pc") and lo_vuole(estranei.intera(stato)) and not _gia_messo(stato) else ""


def non_in_chat(file: str) -> str:
    return (f"NON FATTO: l'utente il grafico lo vuole dentro a «{file}», non in chat. Si fa con pc_foglio: {{\"file\": \"{file}\", \"che\": \"grafico\", \"tipo\": \"colonne\", \"valori\": \"il nome della colonna dei numeri\"}}. "
            "Se quei numeri nel foglio non ci sono ancora, prima aggiungi la colonna («che»: «colonna»).")


def manca(stato: dict, risposta) -> str:
    """Detto a Jack, una volta."""
    if stato.get("grafico_detto") or not isinstance(risposta, str) or "pc_foglio" not in (stato.get("nomi_attivi") or ()) or not (file := serve(stato)):
        return ""
    stato["grafico_detto"] = True
    return f"Il grafico dentro a «{file}» non c'e' ancora. " + non_in_chat(file).split(": ", 1)[1] + " Poi rispondi."
