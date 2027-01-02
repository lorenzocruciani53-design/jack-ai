"""«Paola Sarti» in una riga e «Sarti Paola» in un'altra: e' la stessa famiglia, e riceveva due lettere con mezzo debito per una (2/1/2027, con due AI vere su due).

- nota(): sotto ai fogli letti, quando nella stessa colonna un nome c'e' in tutti e due i modi, lo si dice prima che conti o scriva.
Solo nomi di due o tre parole, tutte lettere, le stesse parole in un altro ordine, e mai una via o una ditta. Solo regole, sta sul server."""
from __future__ import annotations

import re

from . import conti_a_programma
from .quale_riga import liscio

_NOME = re.compile(r"[A-ZÀ-Ý][A-Za-zÀ-ÿ'’]{1,24}(?: (?:[a-z]{2,3} )?[A-ZÀ-Ý][A-Za-zÀ-ÿ'’]{1,24}){1,2}")
_NON_PERSONE = re.compile(r"\b(?:via|viale|piazza|corso|largo|vicolo|strada|bar|pizzeria|ristorante|hotel|albergo|ditta|studio|srl|spa|snc|sas|scuola|comune|banca|farmacia|officina|negozio|edil\w*|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|"
                          r"lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|primo|secondo|terzo|torta|vino|pizza|maglia|corda)\b")


def coppie(testo) -> list[tuple[str, str]]:
    """[(come e' scritto prima, come e' scritto dopo)]"""
    fuori = []
    for righe in list(conti_a_programma.tabelle(testo).values())[:20]:
        if not 2 <= len(righe) <= 3000:
            continue
        for c in righe[0]:
            per: dict[tuple, dict] = {}
            for r in righe:
                v = " ".join(str(r.get(c) or "")[:80].split())
                if _NOME.fullmatch(v) and not _NON_PERSONE.search(p := liscio(v)):
                    parole = tuple(re.findall(r"[a-z]+", p.replace("'", "").replace("’", "")))
                    per.setdefault(tuple(sorted(parole)), {}).setdefault(parole, v)
            fuori += [tuple(modi.values())[:2] for chi, modi in per.items() if len(modi) > 1 and len(set(chi)) > 1]
    return list(dict.fromkeys(fuori))


def nota(stato: dict, testi: dict) -> str:
    dette, fuori = stato.setdefault("nomi_al_rovescio", []), []
    for dove, t in list((testi or {}).items())[:20]:
        if re.search(r"(?i)\.(?:xlsx|xlsm|xls|csv|ods|tsv)$", str(dove)) and len(str(t or "")) < 1_500_000:
            fuori += [f"- «{a}» e «{b}» ({re.split(r'[\\/]', str(dove))[-1]})" for a, b in coppie(t)[:10]]
    fuori = [f for f in dict.fromkeys(fuori) if f not in dette]
    dette += fuori
    return ("\n\nLA STESSA PERSONA, scritta una volta col nome davanti e una col cognome davanti:\n" + "\n".join(fuori)
            + "\nE' una sola: le sue righe vanno insieme, un totale solo, un documento o un messaggio solo. Nella risposta di' che le hai messe insieme per questo.") if fuori else ""
