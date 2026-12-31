"""«Fammi una guida in PDF»: se l'AI scrive la guida nella chat e il file non lo crea, il file lo fa il programma con quelle parole (25/12/2026).

Succedeva con le AI gratuite: «Ecco la guida…», tutta scritta e giusta, e sotto nessun PDF da scaricare. Qui si decide solo se il file manca davvero e se nella
risposta c'e' un documento; a scriverlo ci pensa documenti.crea. Mai un file con dentro una domanda, un rifiuto o due righe di chiacchiera."""
from __future__ import annotations

import json
import re

from . import documenti, nella_cartella, tabelle_scritte

_I = re.IGNORECASE
_FORMATI = (("pdf", re.compile(r"\bpdf\b", _I)), ("word", re.compile(r"\bword\b|\bdocx?\b", _I)), ("excel", re.compile(r"\bexcel\b|\bxlsx?\b|\bfoglio di calcolo\b", _I)))
_CARTE = r"guida|manuale|contratto|lettera|modulo|regolamento|verbale|offerta|preventivo|listino|delega|diffida|informativa|checklist|elenco|tabella|registro|menu|menù|relazione|ordine|proposta|ricevuta|quietanza|circolare|comunicazione|scheda|dichiarazione|disdetta|capitolato|privacy|volantino"
_FALLO = re.compile(r"\b(?:fa(?:i|mmi|cci|mmelo|mmela|re|rmi)|crea\w*|scriv(?:i|imi|ere|ermi)|prepar\w+|gener\w+|compil\w+|butta(?:mi)? gi[uù]|mi serve|mi servirebbe|ho bisogno di|vorrei|voglio|dammi|"
                    r"make|create|write|draft|prepare|generate)\b|^\W*(?:(?:una?|il|la|lo) )?(?:" + _CARTE + r")\b", _I)   # anche «Verbale di assemblea in Word: …», senza verbo
# Si parla di un file che c'e' gia', o si chiede come si fa.
_ALTRO = re.compile(r"\b(?:riassum|traduc|legg|apri|analizz|spiegam|controll|convert|trasform|cerca|trova|un[ie]sc|firm)\w*\b[^.!?\n]{0,40}\b(?:pdf|word|excel|file)\b|\bcome (?:si|posso|faccio|fa)\b|\b(?:questo|quel|nel|dal|del|sul) (?:file |foglio |documento )?"
                    r"(?:pdf|word|excel)\b|\bformul[ae]\b|\bmacro\b", _I)
_ANTEFATTO = re.compile(r"^(?:ecco|certo|va bene|perfetto|d'accordo|volentieri|ho (?:preparato|scritto|creato)|creo|preparo|qui sotto|di seguito|here)\b[^\n]*$", _I)
_ECCO_IL_TESTO = re.compile(r"\b(?:ecco|di seguito|qui sotto|sotto trovi)\b[^\n]{0,120}:$", _I)
_CODA = re.compile(r"^(?:\*\*)?(?:se vuoi|vuoi|posso|fammi sapere|dimmi|ti serve|se ti serve|quando vuoi|puoi copiar\w*|copia)\b", _I)
_NON_PUO = re.compile(r"[^.!?\n]*\bnon (?:posso|riesco|sono in grado|ho modo)\b[^.!?\n]{0,60}\b(?:pdf|word|excel|file|allegat\w+|document\w+)\b[^.!?\n]*[.!?]?\s*", _I)
_TABELLA = re.compile(r"(?:^[ \t]*\|.+\|[ \t]*\n){2,}(?:^[ \t]*\|.+\|[ \t]*$)?", re.M)
_MINIMO = 450
# Parla del documento invece di scriverlo: «Conferma che vuoi che generi il file», «Scarica il file e consegnalo».
# Una ricevuta o un cartello sono corti: bastano poche righe, se stanno nel loro riquadro (31/12/2026).
_CORTE = re.compile(r"\b(?:ricevut\w+|quietanz\w+|deleg\w+|dichiarazion\w+|autocertificazion\w+|cartell[oi]|avvis[oi]|invit[oi]|attestat[oi]|disdett\w+|biglietti?n?i?|letter\w+)\b", _I)
_NE_PARLA = re.compile(r"\bconferma (?:che|se)\b[^.\n]{0,40}\b(?:file|word|pdf|excel|genero|generi)\b|\b(?:vuoi|confermi) che (?:generi|crei|prepari|scriva)\b|\bti (?:preparo|creo|genero) (?:il|la|un|una) (?:documento|file|word|pdf|lettera|guida|contratto)\b|"
                        r"\bnon ti scrivo\b|\b(?:scarica|apri) il file\b|\bprocedo (?:con|a) (?:la )?(?:crea|gener|scriv)", _I)
_DICE_FATTO = re.compile(r"\bscaricarl[oa]\b|\b(?:ho (?:gi[aà] )?(?:preparat|creat|scritt|generat|compilat)[oa]|(?:e|è) pront[oa])\b[^.\n]{0,90}\b(?:pdf|word|excel|file)\b", _I)
NON_FATTO = "Questa volta il file non sono riuscito a crearlo. Chiedimelo di nuovo: ci riprovo subito."
RISCRIVI = ("Il documento non c'è ancora. Scrivilo adesso, qui, intero e pronto da usare: solo il testo del documento, dalla prima riga all'ultima, senza domande, senza dire cosa farai "
            "e senza spiegazioni. Usa i dati che hai; quello che manca lascialo tra parentesi quadre, senza inventarlo: ore, nomi, voti, luoghi.")
_COMINCIA = re.compile(rf"^[#* ]*(?:{_CARTE.upper()})\b[^\n.a-z]{{0,110}}$", re.M)


def formato_chiesto(chiesto) -> str:
    """«pdf», «word», «excel»: il file nuovo che ha chiesto. "" = non ne ha chiesto uno."""
    testo = chiesto[:1500] if isinstance(chiesto, str) else ""
    if not testo or _ALTRO.search(testo) or nella_cartella._NEL_PROGRAMMA.search(testo) or not _FALLO.search(testo):
        return ""
    detti = [f for f, come in _FORMATI if come.search(testo)]
    return detti[0] if len(detti) == 1 else ""


_COLONNE = re.compile(r"\b(?:colonne|le colonne|con dentro)\s*(?:sono|per)?\s*:?\s*([^.!?\n:]{8,300})", _I)


def foglio_vuoto(chiesto) -> tuple[str, bytes, str, str] | None:
    """«Un Excel con le colonne data, campo, dose»: senza righe da metterci resta un foglio da riempire, con quelle colonne in cima."""
    m = _COLONNE.search(chiesto) if formato_chiesto(chiesto) == "excel" else None
    colonne = [c.strip(" .;«»\"'") for c in re.split(r",|;|\s+e\s+", m[1])] if m else []
    colonne = [c[0].upper() + c[1:] for c in colonne if c]
    if len(colonne) < 2 or any(len(c) > 40 for c in colonne):
        return None
    tipo, dati, che = documenti.crea("excel", "", fogli=[{"nome": "Foglio 1", "righe": [colonne] + [[""] * len(colonne)]}])
    return tipo, dati, che, "Ecco il foglio, con le colonne già pronte da riempire: " + ", ".join(colonne) + "."


def ne_parla_e_basta(chiesto, risposta) -> bool:
    """Ha chiesto un file e la risposta racconta che lo fara', senza scriverlo: si richiede una volta (RISCRIVI)."""
    if not formato_chiesto(chiesto) or not isinstance(risposta, str):
        return False
    # «L'offerta è di 420 euro al mese», e basta: niente file e niente domande. Se invece gli chiede un dato che manca, si aspetta la sua risposta.
    return bool(_NE_PARLA.search(risposta)) or (bool(_DICE_FATTO.search(risposta)) or "?" not in risposta) and dal_testo(chiesto, risposta) is None


def bugia(risposta) -> bool:
    """Dice che il file c'e'."""
    return bool(_DICE_FATTO.search(str(risposta)))


def riscrivi(chiesto) -> str:
    return RISCRIVI + (" Mettilo tutto in una tabella con le barre «|», la prima riga coi nomi delle colonne." if formato_chiesto(chiesto) == "excel" else "")


def _il_documento(risposta: str, chiesto="") -> str:
    """Il documento dentro alla risposta: senza «Ecco la guida» sopra e «Vuoi che…» sotto."""
    riquadri = [r for r in re.findall(r"```[a-z]*\n(.*?)```", risposta, re.S) if len(r) > _MINIMO or len(r) > 150 and nella_cartella.e_una_lettera([r])]
    if not riquadri and _CORTE.search(str(chiesto or "")):
        riquadri = [r for r in re.findall(r"```testo\n(.*?)```", risposta, re.S) if len(r.strip()) > 80]
    if riquadri:
        return max(riquadri, key=len).strip()
    parti = [p for p in re.split(r"\n\s*\n", re.sub(r"```.*?(?:```|\Z)", "", _NON_PUO.sub("", risposta), flags=re.S)) if p.strip() and not re.fullmatch(r"\s*[-*_]{3,}\s*", p)]
    ecco = next((i for i, p in enumerate(parti[:4]) if _ECCO_IL_TESTO.search(p.strip()) and sum(map(len, parti[:i + 1])) < 700), -1)
    if ecco >= 0:   # «Non ho i turni… Ecco il testo completo:»: il documento comincia dopo
        parti = parti[ecco + 1:]
    if (primo := next((i for i, p in enumerate(parti) if p.lstrip().startswith(("#", "**"))), 0)) and sum(map(len, parti[:primo])) < 350:
        parti = parti[primo:]   # quello che dice prima del primo titolo non e' nel documento
    while parti and (_ANTEFATTO.match(parti[0].strip()) or parti[0].strip().endswith(":") and "\n" not in parti[0].strip() and not parti[0].lstrip().startswith(("#", "*"))):
        parti.pop(0)
    while parti and (_CODA.match(parti[-1].strip()) or parti[-1].strip().endswith("?")):
        parti.pop()
    testo = "\n\n".join(parti).strip()
    # Prima del contratto ne riassume i punti («Importo…, Inizio…»): il foglio comincia dalla riga che dice che carta e'.
    if (m := _COMINCIA.search(testo[:1500])) and m.start() and len(testo) - m.start() > _MINIMO:
        testo = testo[m.start():]
    return testo


def _titolo(testo: str, chiesto: str) -> tuple[str, str]:
    """(titolo, il resto): la prima riga se e' un titolo, se no quello che ha chiesto."""
    prima, _, resto = testo.partition("\n")
    nudo = prima.strip().strip("#*_ ").strip()
    if nudo and len(nudo) <= 90 and nudo[-1] not in ".;:," and (prima.lstrip().startswith(("#", "**")) or not resto.strip() or resto.startswith("\n")) and not re.match(r"[-•|]|\d+[.)]", nudo) and not nella_cartella._LETTERA.search(nudo):
        return nudo, resto.strip()
    m = re.search(rf"\b({_CARTE})\b", chiesto, _I)
    return (m[1].capitalize() if m else "Documento"), testo


_IN_CODICE = re.compile(r"```[a-z_]*[ \t]*\n?\s*(\{.*?\})\s*(?:```|\Z)", re.S)


def _chiamata_scritta(risposta: str, formato: str, chiesto="") -> tuple[str, bytes, str, str] | None:
    """La chiamata a crea_file scritta nella risposta come codice, invece che fatta: il file e' quello."""
    for m in _IN_CODICE.finditer(risposta):
        try:
            a = json.loads(re.sub(r'"(?:texto|text|content|contenuto)"\s*:', '"testo":', m[1]), strict=False)
            if not isinstance(a, dict) or not any(a.get(k) for k in ("sezioni", "fogli", "tabella")):
                continue
            a = tabelle_scritte.sistemati(tabelle_scritte.elenchi_in_fila(a, chiesto), formato == "excel")
            tipo, dati, che = documenti.crea(formato, str(a.get("titolo") or ""), a.get("sezioni"), a.get("fogli"), a.get("tabella"))
        except (ValueError, TypeError, AttributeError):
            continue
        resto = re.sub(r"\n{3,}", "\n\n", risposta[:m.start()] + risposta[m.end():]).strip()
        return tipo, dati, che, resto or "Ecco il file."
    return None


def nome_di(risposta, chiesto) -> str:
    """Come si chiama il documento preso dalla risposta: il suo titolo."""
    titolo = _titolo(_il_documento(str(risposta or ""), chiesto), str(chiesto or ""))[0]
    return "" if titolo == "Documento" else titolo


def dal_testo(chiesto, risposta) -> tuple[str, bytes, str, str] | None:
    """(tipo, dati, descrizione, la risposta senza «non posso creare file»). None = non serve, o nella risposta un documento non c'e'."""
    formato = formato_chiesto(chiesto)
    if not formato or not isinstance(risposta, str):
        return None
    if scritta := _chiamata_scritta(risposta, formato, chiesto):
        return scritta
    testo = _il_documento(risposta, chiesto)
    corta = _CORTE.search(chiesto) and f"```testo\n{testo}" in risposta.replace("```testo\n\n", "```testo\n")
    if _NE_PARLA.search(testo):
        return None
    tabelle = [r for m in _TABELLA.finditer(testo + "\n") if (r := tabelle_scritte.dal_testo(m[0]))]
    tabelle = [[[str(c).replace("**", "").strip() for c in riga] for riga in t] for t in tabelle]
    if formato == "excel":
        if not tabelle:
            return None
    elif len(testo) < _MINIMO and not corta and not (len(testo) > 150 and nella_cartella.e_una_lettera([testo])) and not (tabelle and len(tabelle[0]) > 2):
        return None
    titolo, corpo = _titolo(testo, chiesto)
    if nella_cartella.e_una_lettera([testo]):   # in cima a una lettera non ci va «Lettera»
        titolo, corpo = "", re.sub(r"^#+\s*", "", testo, flags=re.M)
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
