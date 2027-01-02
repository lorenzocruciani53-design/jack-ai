"""Cinque fogli per cinque bambini, e si chiamavano tutti «Documento (2).docx», «Documento (3).docx» (2/1/2027, con un'AI vera): il titolo l'AI non l'aveva dato, o l'aveva messo come titolo della prima sezione,
percorso compreso («Documenti/parti/Elio.docx»), e finiva scritto in cima alla pagina.

- a_posto(): il percorso scritto come titolo di una sezione diventa il nome del file, e dalla pagina sparisce.
- nome(): se il titolo manca, come si chiama: il titolo della prima sezione, o la riga che dice di chi e' («COPIONE DI: Amina»), o la prima riga corta. Solo il nome del file: nella pagina non si aggiunge niente."""
from __future__ import annotations

import re

_FILE = re.compile(r"(?i)^[^\n]{1,200}\.(?:docx?|pdf|odt|xlsx?|txt|csv)$")
_DI_CHI = re.compile(r"^(?P<che>[A-Za-zÀ-ÿ' ]{2,30}?)\s?:\s(?P<chi>[A-ZÀ-Ý0-9][^:\n]{1,50})$")
_NON_DICE = re.compile(r"(?i)^(?:mittente|destinatario|da|a|al|alla|data|luogo|tel\w*|cell\w*|mail|email|e-mail|indirizzo|via|p\.? ?iva|c\.? ?f|codice fiscale|iban|prezzo|totale|importo|ore|ora|cap|sito|note?|pagina|versione)$")
_OGGETTO = re.compile(r"(?i)^(?:oggetto|titolo|subject|betreff|objet|asunto|assunto)$")


def _titolo(a: dict) -> str:
    t = a.get("titolo")
    return str(next(iter(t), "") if isinstance(t, (list, tuple)) else t or "").strip()


def a_posto(a) -> dict:
    if not isinstance(a, dict) or _titolo(a) or not isinstance(s := a.get("sezioni"), list) or not s or not isinstance(s[0], dict) or not _FILE.match(t := str(s[0].get("titolo") or "").strip()):
        return a
    return {**a, "titolo": t, "solo_nome": True, "sezioni": [{**s[0], "titolo": ""}, *s[1:]]}


def nome(a) -> str:
    if not isinstance(a, dict) or _titolo(a):
        return ""
    s = a.get("sezioni")
    s = s if isinstance(s, list) else [s]
    prima = next((x for x in s if x), "")
    if isinstance(prima, dict) and 1 < len(t := " ".join(str(prima.get("titolo") or "").split())) <= 80:
        return t.strip(" :.-")
    testo = str(prima.get("testo") or "") if isinstance(prima, dict) else str(prima)
    righe = [" ".join(re.sub(r"^[\s#*_>-]+|[\s*_]+$", "", r).split()) for r in testo[:3000].splitlines()]
    righe = [r for r in righe if re.search(r"[A-Za-zÀ-ÿ]{2}", r)][:5]
    dette = [(m["che"].strip(), m["chi"].strip()) for r in righe if (m := _DI_CHI.match(r))]
    detta = next((chi for che, chi in dette if _OGGETTO.match(che)), "") or next((f"{che.capitalize() if che.isupper() else che} {chi}" for che, chi in dette if not _NON_DICE.match(che)), "")
    return (detta or next((r for r in righe[:2] if len(r) <= 60 and not re.search(r"[.;,:?!]$", r) and not re.search(r"\d{1,2}[/ ]\w+[/ ]\d{4}", r)), "")).strip(" :.-")
