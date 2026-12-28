"""La cosa non si vede nella finestra, e il programma ha la sua casella «Cerca»: ci scrive l'app (27/12/2026).

In un catalogo di giochi un'AI vera chiedeva a pc_elementi «Il Mulino Matto», leggeva «il programma ha la sua ricerca: scrivi li'», e spendeva un'altra domanda per scriverlo, o girava a vuoto. Cercare in un elenco non cambia niente:
lo fa l'app nello stesso giro, una volta per ogni cosa. Mai nei programmi dei messaggi (li' una ricerca puo' aprire la chat di qualcuno), mai per un comando («Salva», «Nuovo»), mai dentro una fila di gesti. Solo sul server."""
from __future__ import annotations

import re

from . import cerca_nel_sito, estranei, parole_pc
from .quale_riga import liscio

QUANTE = 12   # per lavoro
_LI = re.compile(r"^Errore: In «([^\n]{0,200}?)» non c'e' niente con «([^«»\n]{3,60})»[^\n]{0,200}?il programma ha la sua ricerca: pc_scrivi_testo con «nome» = «([^«»\n]{2,60})»")
_MESSAGGI = re.compile(r"(?i)whats\s?app|telegram|messenger|signal|discord|slack|\bteams\b|skype|gmail|outlook|thunderbird|posta|\bmail\b|instagram|facebook|linkedin|phone link|collegamento al telefono|wechat|viber|esplora|impostazioni|settings")
_UN_COMANDO = re.compile(r"\b(?:nuov[oaie]|apri|chiudi|ok|stamp\w*|file|strument\w*|opzion\w*|vista|aiuto|new|open|close|help|view|tools?|options?|neue?|nouveau|nuevo|novo|schede?|copie?|not[ae]|stat[oi]|titol[oi]|nom[ei]|cognom[ei])\b")


def che_cosa(stato: dict, nome: str, a: dict, esito: str) -> tuple[str, str] | None:
    """(la cosa, la casella), o None. Una parola sola conta se l'ha scritta l'utente; due o piu' («Il Mulino Matto») sono il nome di qualcosa, anche letto in un documento."""
    if nome != "pc_elementi" or not a.get("cerca") or a.get("serie") or not (m := _LI.match(str(esito or "")[:1500])):
        return None
    dove, cosa, casella = m[1], " ".join(m[2].split()), m[3]
    if _MESSAGGI.search(dove) or not parole_pc.di_ricerca(casella) or (liscio(dove), liscio(cosa)) in stato.get("cercati_nel_programma", ()):
        return None
    nomi = [p for p in _UN_COMANDO.sub(" ", cerca_nel_sito._UN_GESTO.sub(" ", cerca_nel_sito._NON_UNA_COSA.sub(" ", liscio(cosa)))).split() if len(p) > 1]
    if not nomi or len(nomi) < 2 and not re.search(rf"(?<!\w){re.escape(liscio(cosa))}(?!\w)", liscio(estranei.intera(stato) or "")):
        return None
    return cosa, casella


async def fai(stato: dict, nome: str, a: dict, esito: str, usa) -> str:
    """Quello che ha risposto il programma, o l'elenco dopo la ricerca. «usa(nome, argomenti)»: lo schermo del PC."""
    if not (trovato := che_cosa(stato, nome, a, esito)) or len(gia := stato.setdefault("cercati_nel_programma", set())) >= QUANTE:
        return esito
    cosa, casella = trovato
    gia.add((liscio(_LI.match(esito[:1500])[1]), liscio(cosa)))
    c_era, prima = "testo_scritto" in stato, stato.get("testo_scritto")
    try:
        vista = await usa("pc_scrivi_testo", {"nome": casella, "testo": cosa, "sostituisci": True, "invio": True, "spiegazione": f"Cerco «{cosa[:40]}»", **({"pc": a["pc"]} if a.get("pc") else {})})
    finally:
        if c_era:   # una ricerca non e' un messaggio da mandare
            stato["testo_scritto"] = prima
        else:
            stato.pop("testo_scritto", None)
    if vista.startswith("FERMATO"):
        return vista
    if vista.startswith(("Errore", "NON ", "L'utente NON", "PAUSA")):
        return esito
    c_e = any(liscio(cosa) in liscio(r) for r in re.findall(r"(?m)^\d{1,3}\. (?:voce di elenco|riga|voce|pulsante|link)[^\n]*", vista))
    return (f"(«{cosa}» non si vedeva: l'ho cercato io in «{casella}». " + ("Ecco le righe trovate" if c_e else "Fra le righe che si vedono adesso non c'e'") + f"; per rivedere tutto l'elenco svuota «{casella}».)\n{vista}")
