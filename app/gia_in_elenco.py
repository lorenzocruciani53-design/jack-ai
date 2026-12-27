"""Prima di registrare tante schede in un programma (27/12/2026).

Cinque giochi da mettere in un catalogo, «uno mi sa che ce l'avevamo già»: un'AI vera li ha registrati tutti e cinque, e «Pirati a merenda» nell'elenco c'era, in vista. Nella stessa risposta ha scritto nelle note «manca un gufo blu», e alla
casella «Mancano dei pezzi» ha detto no. Sono due cose che si vedono senza un'AI:
- c_e_gia(): quello che ha gia' la sua riga nell'elenco davanti non si registra un'altra volta, se l'utente ha avvisato;
- manca():   la casella che dice se manca qualcosa segue le note della stessa scheda.

Solo codice, sul server."""
from __future__ import annotations

import json
import re

from . import elenco_visto, estranei, pc_pagina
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


def manca_nel_documento(righe: list[dict], documenti: dict) -> list[str]:
    """«La Torre dei Gufi. […] Manca un gufo blu», e alla casella «Mancano dei pezzi» sta per dire no: lo dice la riga della lettera che parla di quel titolo."""
    fatte = []
    for r in righe:
        nome = liscio(str(next((v for k, v in r.items() if k.lower() != "riga" and isinstance(v, str) and v.strip()), ""))).strip()
        k = next((k for k, v in r.items() if _CASELLA.search(liscio(k)[:80]) and (v if isinstance(v, bool) else pc_pagina.si_o_no(v)) is False and str(v).strip()), None)
        if k is None or len(nome) < 4:
            continue
        for riga in [x for t in list((documenti or {}).values())[:60] for x in str(t or "")[:40_000].splitlines() if len(x) < 1500 and liscio(x).lstrip(" -•*0123456789.)").startswith(nome)]:
            if detto := next((p.strip() for p in re.split(r"[.;!?]", riga) if _MANCA.search(liscio(p)) and not _NIENTE.search(liscio(p))), ""):
                r[k] = "sì"
                fatte.append(f"«{k[:40]}» = sì per «{nome[:50]}»: nel documento c'e' scritto «{detto[:90]}»")
                break
    return fatte


def c_e_gia(stato: dict, elenco: dict, righe: list[dict]) -> list[tuple[dict, str]]:
    """[(riga, com'e' nell'elenco)] delle schede col nome di una riga che si vede. Solo se l'utente ha detto che qualcuna c'era; di ognuna lo si dice una volta: se la rimanda, vuol dire che la vuole."""
    if not righe or not _AVVISA.search(liscio(estranei.intera(stato) or "")[:6000]):
        return []
    viste: dict[str, list[str]] = {}
    righe_viste = [str(v[1]) for v in elenco.values() if v[0] in ("voce di elenco", "riga")]
    dietro = [r for t in (stato.get("righe_delle_finestre") or {}).values() for r in t]   # il modulo era gia' aperto, e l'elenco stava nella finestra dietro: li ha registrati tutti e cinque (27/12/2026)
    for riga in dict.fromkeys([*righe_viste, *dietro]):
        if "|" in riga:
            for cella in riga.split("|")[:3]:
                viste.setdefault(liscio(cella).strip(), []).append(" ".join(riga.split()))
    gia, fuori = stato.setdefault("dette_gia_in_elenco", set()), []   # chi non arriva a dirlo lo disdice con non_detto()
    for r in righe:
        nome = liscio(str(next((v for k, v in r.items() if k.lower() != "riga" and isinstance(v, str) and v.strip()), ""))).strip()
        if len(re.findall(r"[a-z]", nome)) >= 4 and len(trovate := viste.get(nome, [])) == 1 and nome not in gia:
            gia.add(nome)
            fuori.append((r, trovate[0]))
    return fuori


def non_detto(stato: dict, gia: list[tuple[dict, str]]) -> None:
    """La chiamata e' tornata indietro per un altro motivo, e che quella scheda c'era gia' l'AI non l'ha letto: la prossima volta si dice ancora (27/12/2026: «Pirati a merenda» registrato doppio)."""
    for r, _riga in gia:
        stato.get("dette_gia_in_elenco", set()).discard(liscio(str(next((v for k, v in r.items() if k.lower() != "riga" and isinstance(v, str) and v.strip()), ""))).strip())


_APRE_LA_SCHEDA = re.compile(r"(?:apri|modifica|dettagli|scheda|edit|open|details?|bearbeiten|offnen|modifier|ouvrir|editar|abrir)\b(?!.*\b(?:nuov\w*|file|new|neu\w*|nouv\w*|nuev\w*|nov\w*)\b)")


def per_cambiarla(elenco: dict, riga: str, dove: str = "schermo") -> str:
    """La fila pronta per aprire la scheda di quella riga: sceglierla, e il pulsante che la apre. "" = quel pulsante non si vede."""
    piatta = " ".join(str(riga).split())
    n = next((n for n, v in elenco.items() if v[0] in ("voce di elenco", "riga") and " ".join(str(v[1]).split()) == piatta), None)
    bottoni = [(b, v[1]) for b, v in elenco.items() if v[0] == "pulsante" and _APRE_LA_SCHEDA.match(liscio(str(v[1])).strip())]
    if n is None or dove != "schermo" or len(bottoni) != 1:
        return ""
    return 'pc_passi con ' + json.dumps({"dove": dove, "passi": [{"fai": "clicca", "numero": n, "nome": piatta[:80]}, {"fai": "clicca", "numero": bottoni[0][0], "nome": bottoni[0][1]}]}, ensure_ascii=False)


def detto(gia: list[tuple[dict, str]], nome, elenco: dict | None = None, dove: str = "schermo") -> str:
    fuori = ""
    for r, riga in gia:
        pronta = per_cambiarla(elenco or {}, riga, dove)
        fuori += (f"\n- NON registrata: «{nome(r)[:120]}», perche' nell'elenco c'e' gia': «{riga[:160]}». Apri quella riga{f' ({pronta})' if pronta else ''}, leggi la sua scheda e cambia solo quello che cambia "
                  "(se si contano le copie o i pezzi: quelli che c'erano piu' questi), poi salva.")
    return fuori


def come_si_cambia(stato: dict, nome: str, a: dict, esito) -> str:
    """Un clic sulla riga di un elenco per cambiarne un pezzo («Copie»), e non succede niente: le righe non si scrivono, si aprono. Una volta sola."""
    if nome != "pc_clicca_elemento" or "SENZA EFFETTO" not in str(esito)[:400] or stato.get("detto_come_si_cambia"):
        return ""
    elenco = elenco_visto._elenco(stato, nome, a)
    n = a.get("numero")
    tipo, riga = elenco[n][:2] if isinstance(n, int) and n in elenco else ("", "")
    if tipo not in ("voce di elenco", "riga") or "|" not in str(riga) or not (pronta := per_cambiarla(elenco, riga)):
        return ""
    stato["detto_come_si_cambia"] = True
    return f"\n(In un elenco non si scrive: per cambiare quella riga si apre la sua scheda. Gia' pronto: {pronta}; poi cambia il campo e salva.)"
