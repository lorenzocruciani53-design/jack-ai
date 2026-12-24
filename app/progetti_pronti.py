"""Lavori gia' pronti (24/12/2026): accanto a un problema trovato in un progetto, il messaggio o il documento che lo risolve, da approvare.

Jack scrive e basta: non manda, non paga, non conferma niente. Una bozza arriva alla pagina solo se ogni cifra, data e indirizzo che contiene
sta gia' nel progetto (o esce dal conto rifatto dal codice): un messaggio con un numero sbagliato, mandato in fretta, fa piu' danni di nessun messaggio.
Si scrive una volta per avviso, dopo che la pagina ha gia' mostrato quello che Jack ha trovato."""
from __future__ import annotations

import re

from . import progetti_controllo as controllo, scelta_ai

QUANTE = 3        # bozze per controllo: una richiesta sola all'AI
LUNGA = 1_800

PREPARA = """Una persona ha dei problemi nel suo progetto. Per ognuno scrivi, se serve davvero, il testo già pronto che lo risolve: lei lo legge, lo cambia se vuole, e decide se usarlo.

Due generi:
- "messaggio": quando bisogna scrivere a qualcuno (una ditta, un ufficio, un collega). Scrivilo come lo scriverebbe lei: educato, breve, chiaro. Prima il fatto con i suoi numeri, poi la richiesta precisa. Dai del lei a ditte e uffici, del tu a colleghi e amici.
- "documento": quando basta correggere o preparare un testo suo (il programma con gli orari giusti, il piano con la parte che manca, l'elenco corretto). Scrivi il testo intero e corretto, riga per riga.

Regole:
- Usa solo nomi, cifre, date e indirizzi che sono nel materiale. Niente inventato: se un dato non c'è, scrivi la frase in modo che non serva. Mai parentesi quadre, puntini da riempire o «il tuo nome».
- Non accettare, confermare, disdire o promettere pagamenti a nome suo, e non dire che ha già fatto qualcosa: chiedi, proponi o fai notare.
- Non dire che c'è un allegato. Non firmare: chiudi con un saluto.
- Se il problema è «da verificare», chiedi conferma invece di contestare.
- Se per un problema non c'è niente di utile da scrivere, saltalo.
""" + controllo._REGOLE + """
Rispondi SOLO con {"bozze": [{"n": 1, "genere": "messaggio", "a": "a chi, col nome scritto nel materiale", "oggetto": "tre o sei parole", "testo": "..."}, ...]}."""

_DA_RIEMPIRE = re.compile(r"\[[^\]\n]*\]|_{3,}|\.{4,}|…{2,}|\bX{2,}\b|<[^>\n]+>")
_INDIRIZZO = re.compile(r"(?i)\bhttps?://\S+|\bwww\.\S+|[\w.+-]+@[\w-]+\.[\w.]+")
_IMPEGNO = re.compile(r"(?i)\b(?:ho (?:gi[aà] )?(?:pagato|versato|firmato|confermato|disdetto)|accetto (?:il|la|le|i|lo|gli|l['’])|provveder[oò] al (?:pagamento|saldo|bonifico)|(?:in )?allegat[oaie]\b|I (?:have )?(?:paid|signed|accept)\b|attached\b)")


def pulisci(b, avviso: dict, fonti: list) -> dict | None:
    """Una bozza controllata, o None."""
    if not isinstance(b, dict) or not isinstance(b.get("testo"), str) or b.get("genere") not in ("messaggio", "documento"):
        return None
    testo = re.sub(r"\n{3,}", "\n\n", re.sub(r"\*\*|`", "", b["testo"].replace("\r", ""))).strip()
    oggetto = controllo._righello(b.get("oggetto"), 80)
    if not 40 <= len(testo) <= LUNGA or _DA_RIEMPIRE.search(testo) or _IMPEGNO.search(testo):
        return None
    tutto = "\n".join(f.testo for f in fonti)
    conto = avviso.get("conto") or {}
    noti = set().union(controllo.numeri(tutto), *(controllo.numeri(str(conto.get(k) or "")) for k in ("scritto", "contro", "scarto")), controllo.numeri(f"{avviso['titolo']} {avviso.get('spiega') or ''}"))
    if {n for n in controllo.numeri(f"{oggetto} {testo}") if n > 31} - noti or controllo._tempo_inventato(f"{oggetto} {testo}", fonti):
        return None
    if any(i.rstrip(".,;)") not in tutto for i in _INDIRIZZO.findall(testo)):
        return None
    a = controllo._righello(b.get("a"), 60) if b["genere"] == "messaggio" else ""
    if a and not any(f.trova(a) or f.trova(a.split(",")[0]) for f in fonti):
        a = ""
    testo = re.sub(r"(\d) (?=[€$£%])", "\\1\u00a0", testo)  # «8.140 €» non va a capo in mezzo
    return {"genere": b["genere"], "a": a, "oggetto": oggetto, "testo": testo}


async def prepara(fonti: list, foglio: str, testa: str, avvisi: list[dict], riservato: bool = False, lingua: str = "it") -> dict[str, dict]:
    """{id dell'avviso: bozza} per i primi avvisi che non ne hanno ancora una."""
    da_fare = [a for a in avvisi if not a.get("pronto")][:QUANTE]
    if not da_fare:
        return {}
    d, _ = await controllo._chiedi(PREPARA, f"{testa}\n\nI problemi:\n{controllo._in_elenco([{**a, 'titolo': a['titolo'] + (' (da verificare)' if a['dubbio'] else '')} for a in da_fare])}\n\nIl materiale:\n{foglio}",
                                   scelta_ai.PROGETTO, riservato=riservato, lingua=lingua)
    fuori = {}
    for b in controllo._elenco(d, "bozze") or []:
        n = b.get("n") if isinstance(b, dict) else None
        if str(n).isdigit() and 1 <= int(n) <= len(da_fare) and (buona := pulisci(b, da_fare[int(n) - 1], fonti)):
            fuori.setdefault(da_fare[int(n) - 1]["id"], buona)
    return fuori
