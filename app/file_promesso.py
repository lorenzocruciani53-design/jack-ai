"""«Fammi una guida in PDF»: se l'AI scrive la guida nella chat e il file non lo crea, il file lo fa il programma con quelle parole (25/12/2026).

Succedeva con le AI gratuite: «Ecco la guida…», tutta scritta e giusta, e sotto nessun PDF da scaricare. Qui si decide solo se il file manca davvero e se nella
risposta c'e' un documento; a scriverlo ci pensa documenti.crea. Mai un file con dentro una domanda, un rifiuto o due righe di chiacchiera."""
from __future__ import annotations

import re

from . import documenti, nella_cartella, tabelle_scritte

_I = re.IGNORECASE
_FORMATI = (("pdf", re.compile(r"\bpdf\b", _I)), ("word", re.compile(r"\bword\b|\bdocx?\b", _I)), ("excel", re.compile(r"\bexcel\b|\bxlsx?\b|\bfoglio di calcolo\b", _I)))
_FALLO = re.compile(r"\b(?:fa(?:i|mmi|cci|mmelo|mmela|re|rmi)|crea\w*|scriv(?:i|imi|ere|ermi)|prepar\w+|gener\w+|compil\w+|butta(?:mi)? gi[uù]|mi serve|mi servirebbe|ho bisogno di|vorrei|voglio|dammi|"
                    r"make|create|write|draft|prepare|generate)\b", _I)
# Si parla di un file che c'e' gia', o si chiede come si fa.
_ALTRO = re.compile(r"\b(?:riassum|traduc|legg|apri|analizz|spiegam|controll|convert|trasform|cerca|trova|un[ie]sc|firm)\w*\b[^.!?\n]{0,40}\b(?:pdf|word|excel|file)\b|\bcome (?:si|posso|faccio|fa)\b|\b(?:questo|quel|nel|dal|del|sul) (?:file |foglio |documento )?"
                    r"(?:pdf|word|excel)\b|\bformul[ae]\b|\bmacro\b", _I)
_ANTEFATTO = re.compile(r"^(?:ecco|certo|va bene|perfetto|d'accordo|volentieri|ho (?:preparato|scritto|creato)|qui sotto|di seguito|here)\b[^\n]*$", _I)
_CODA = re.compile(r"^(?:\*\*)?(?:se vuoi|vuoi|posso|fammi sapere|dimmi|ti serve|se ti serve|quando vuoi|puoi copiar\w*|copia)\b", _I)
_NON_PUO = re.compile(r"[^.!?\n]*\bnon (?:posso|riesco|sono in grado|ho modo)\b[^.!?\n]{0,60}\b(?:pdf|word|excel|file|allegat\w+|document\w+)\b[^.!?\n]*[.!?]?\s*", _I)
_TABELLA = re.compile(r"(?:^[ \t]*\|.+\|[ \t]*\n){2,}(?:^[ \t]*\|.+\|[ \t]*$)?", re.M)
_MINIMO = 450


def formato_chiesto(chiesto) -> str:
    """«pdf», «word», «excel»: il file nuovo che ha chiesto. "" = non ne ha chiesto uno."""
    testo = chiesto[:1500] if isinstance(chiesto, str) else ""
    if not testo or _ALTRO.search(testo) or nella_cartella._NEL_PROGRAMMA.search(testo) or not _FALLO.search(testo):
        return ""
    detti = [f for f, come in _FORMATI if come.search(testo)]
    return detti[0] if len(detti) == 1 else ""


def _il_documento(risposta: str) -> str:
    """Il documento dentro alla risposta: senza «Ecco la guida» sopra e «Vuoi che…» sotto."""
    riquadri = [r for r in re.findall(r"```[a-z]*\n(.*?)```", risposta, re.S) if len(r) > _MINIMO]
    if riquadri:
        return max(riquadri, key=len).strip()
    parti = [p for p in re.split(r"\n\s*\n", re.sub(r"```.*?(?:```|\Z)", "", _NON_PUO.sub("", risposta), flags=re.S)) if p.strip() and not re.fullmatch(r"\s*[-*_]{3,}\s*", p)]
    while parti and (_ANTEFATTO.match(parti[0].strip()) or parti[0].strip().endswith(":") and "\n" not in parti[0].strip() and not parti[0].lstrip().startswith(("#", "*"))):
        parti.pop(0)
    while parti and (_CODA.match(parti[-1].strip()) or parti[-1].strip().endswith("?")):
        parti.pop()
    return "\n\n".join(parti).strip()


def _titolo(testo: str, chiesto: str) -> tuple[str, str]:
    """(titolo, il resto): la prima riga se e' un titolo, se no quello che ha chiesto."""
    prima, _, resto = testo.partition("\n")
    nudo = prima.strip().strip("#*_ ").strip()
    if nudo and len(nudo) <= 90 and nudo[-1] not in ".;:," and (prima.lstrip().startswith(("#", "**")) or not resto.strip() or resto.startswith("\n")) and not re.match(r"[-•|]|\d+[.)]", nudo) and not nella_cartella._LETTERA.search(nudo):
        return nudo, resto.strip()
    m = re.search(r"\b(guida|manuale|contratto|lettera|modulo|regolamento|verbale|offerta|preventivo|listino|delega|diffida|informativa|checklist|elenco|tabella|registro|menu|menù)\b", chiesto, _I)
    return (m[1].capitalize() if m else "Documento"), testo


def dal_testo(chiesto, risposta) -> tuple[str, bytes, str, str] | None:
    """(tipo, dati, descrizione, la risposta senza «non posso creare file»). None = non serve, o nella risposta un documento non c'e'."""
    formato = formato_chiesto(chiesto)
    if not formato or not isinstance(risposta, str):
        return None
    testo = _il_documento(risposta)
    tabelle = [r for m in _TABELLA.finditer(testo + "\n") if (r := tabelle_scritte.dal_testo(m[0]))]
    tabelle = [[[str(c).replace("**", "").strip() for c in riga] for riga in t] for t in tabelle]
    if formato == "excel":
        if not tabelle:
            return None
    elif len(testo) < _MINIMO and not (tabelle and len(tabelle[0]) > 2):
        return None
    titolo, corpo = _titolo(testo, chiesto)
    try:
        if formato == "excel":
            tipo, dati, che = documenti.crea("excel", titolo, fogli=[{"nome": f"Foglio {i}", "righe": t} for i, t in enumerate(tabelle, 1)])
        else:
            if len(tabelle) == 1:
                corpo = _TABELLA.sub("", corpo + "\n", count=1).strip()
            corpo = re.sub(r"^\*\*([^*\n]{2,80}?):?\*\*:?[ \t]*$", r"## \1", corpo, flags=re.M)   # un titoletto scritto solo in grassetto
            corpo = re.sub(r"\*\*(.+?)\*\*", r"\1", re.sub(r"^#{5,}", "####", corpo, flags=re.M))
            tipo, dati, che = documenti.crea(formato, titolo, sezioni=nella_cartella.sezioni(corpo) or [{"titolo": "", "testo": " "}], tabella=tabelle[0] if len(tabelle) == 1 else None)
    except ValueError:   # un alfabeto che il PDF non sa scrivere: resta il testo nella chat
        return None
    return tipo, dati, che, re.sub(r"\n{3,}", "\n\n", _NON_PUO.sub("", risposta)).strip()
