"""Prima di registrare tante schede in un programma (27/12/2026).

Cinque giochi da mettere in un catalogo, «uno mi sa che ce l'avevamo già»: un'AI vera li ha registrati tutti e cinque, e «Pirati a merenda» nell'elenco c'era, in vista. Nella stessa risposta ha scritto nelle note «manca un gufo blu», e alla
casella «Mancano dei pezzi» ha detto no. Sono due cose che si vedono senza un'AI:
- c_e_gia(): quello che ha gia' la sua riga nell'elenco davanti non si registra un'altra volta, se l'utente ha avvisato;
- manca():   la casella che dice se manca qualcosa segue le note della stessa scheda.

Solo codice, sul server."""
from __future__ import annotations

import re

from . import estranei, pc_pagina
from .quale_riga import liscio

_AVVISA = re.compile(r"\bgia\b|\bdoppi\w*|\bdoppion\w*|\bdue volte\b|\balready\b|\btwice\b|\bduplicat\w*|\bschon\b|\bdoppelt\w*|\bdeja\b|\bya (?:esta|lo|la|tenemos|hay)\b|\bduplicad\w*|\bja (?:esta|temos|existe|tinhamos)\b")
_CASELLA = re.compile(r"\b(?:manc\w+|incomplet\w*|missing|incomplete|fehl\w*|unvollstandig\w*|manqu\w+|falta\w*|faltan\w*)\b")
_MANCA = re.compile(r"\b(?:manca|mancano|mancante|mancanti|missing|fehlt|fehlen|manque|manquent|falta|faltan|faltam)\b")
_NIENTE = re.compile(r"\b(?:non|niente|nulla|nessun\w*|not|nothing|none|no|nicht|nichts|kein\w*|rien|ne|nada|nao)\b")


def manca(righe: list[dict]) -> list[str]:
    """Mette «sì» alla casella «Mancano dei pezzi» dove le note della stessa riga dicono che cosa manca. Torna quelle cambiate."""
    fatte = []
    for r in righe:
        for k, v in r.items():
            if not _CASELLA.search(liscio(k)[:80]) or (v if isinstance(v, bool) else pc_pagina.si_o_no(v)) is not False or str(v).strip() == "":
                continue
            for k2, nota in r.items():
                if k2 == k or not isinstance(nota, str) or len(nota.split()) < 2:
                    continue
                if any(_MANCA.search(p) and not _NIENTE.search(p) for p in re.split(r"[.;,!?\n]| ma | but | aber | mais | pero ", liscio(nota)[:600].replace("'", " "))):
                    r[k] = "sì"
                    fatte.append(f"«{k[:40]}» = sì per «{str(next(iter(r.values())))[:50]}»: nella stessa scheda c'e' scritto «{nota.strip()[:90]}»")
                    break
    return fatte


def c_e_gia(stato: dict, elenco: dict, righe: list[dict]) -> list[tuple[dict, str]]:
    """[(riga, com'e' nell'elenco)] delle schede col nome di una riga che si vede. Solo se l'utente ha detto che qualcuna c'era; di ognuna lo si dice una volta: se la rimanda, vuol dire che la vuole."""
    if not righe or not _AVVISA.search(liscio(estranei.intera(stato) or "")[:6000]):
        return []
    viste: dict[str, list[str]] = {}
    tutti = [elenco, *(e for chi, e in (stato.get("elenchi_pc") or {}).items() if e is not elenco and chi and chi[0] in ("schermo", "browser"))]   # il modulo era gia' aperto, e l'elenco stava nella finestra dietro: li ha registrati tutti e cinque (27/12/2026)
    viste_gia = set()
    for v in [v for e in tutti for v in e.values()]:
        if str(v[1]) in viste_gia:
            continue
        viste_gia.add(str(v[1]))
        if v[0] in ("voce di elenco", "riga") and "|" in str(v[1] or ""):
            for cella in str(v[1]).split("|")[:3]:
                viste.setdefault(liscio(cella).strip(), []).append(" ".join(str(v[1]).split()))
    gia, fuori = stato.setdefault("dette_gia_in_elenco", set()), []
    for r in righe:
        nome = liscio(str(next((v for k, v in r.items() if k.lower() != "riga" and isinstance(v, str) and v.strip()), ""))).strip()
        if len(re.findall(r"[a-z]", nome)) >= 4 and len(trovate := viste.get(nome, [])) == 1 and nome not in gia:
            gia.add(nome)
            fuori.append((r, trovate[0]))
    return fuori


def detto(gia: list[tuple[dict, str]], nome) -> str:
    return "".join(f"\n- NON registrata: «{nome(r)[:120]}», perche' nell'elenco c'e' gia': «{riga[:160]}». Apri quella riga, leggi la sua scheda e cambia solo quello che cambia (se si contano le copie o i pezzi: quelli che c'erano piu' questi)." for r, riga in gia)
