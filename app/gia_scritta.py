"""La risposta che l'AI ha scritto insieme a «ricorda_informazione» (30/12/2026).

«Mi consigli un telefono sotto i 200 euro con una buona batteria»: quattro modelli in una tabella, e nello stesso messaggio la chiamata
per segnarsi che cerca un telefono. Quel testo, stando insieme a uno strumento, diventava un passaggio e spariva; poi l'AI, che la
risposta l'aveva gia' data, scriveva «Ho già risposto sopra con i tre modelli migliori», e in chat restava solo questo.

tieni(stato, messaggio)    da parte la risposta, se con lei ci sono solo strumenti della memoria
ridai(stato, risposta)     quella tenuta da parte, se la nuova rimanda a lei o dice soltanto di essersi segnato qualcosa"""
from __future__ import annotations

import re

MEMORIA = frozenset(("ricorda_informazione", "dimentica_informazione", "ricorda_cosa", "elenca_informazioni_salvate"))
_ALMENO = 160   # «Me lo segno.» non e' una risposta

_RIMANDA = re.compile(r"(?i)\b(?:(?:ho|hai|abbiamo|avevo)\s+gi[àa]\s+(?:rispost|scritt|dat|elencat|dett|indicat|trovat|fornit|spiegat)\w*|(?:qui\s+)?sopra\b|(?:risposta|messaggio|elenco|tabella|quello)\s+(?:precedente|di\s+prima|che\s+ho\s+(?:gi[àa]\s+)?scritto)|come\s+(?:detto|scritto|visto)|"
                      r"(?:already|previously)\s+(?:answered|replied|given|provided|listed|shared)|(?:see\s+)?above\b|(?:previous|earlier)\s+(?:answer|message|reply)|ya\s+(?:respond|contest|te\s+(?:di|he))\w*|arriba\b|déjà\s+(?:répondu|donné)|ci-dessus|bereits\s+(?:beantwortet|geantwortet)|oben\b)")
_SE_LO_SEGNA = re.compile(r"(?i)\A\W*(?:(?:fatto|ok|perfetto|bene|certo|ricevuto)\W+)?(?:(?:me\s+)?l['’]?\s*ho\s+|ho\s+|me\s+(?:lo|la|li)\s+(?:sono\s+)?)?(?:salvat|segnat|memorizzat|ricordat|annotat|appuntat|aggiornat|registrat|segno|ricordo|ricorder[òo])\w*\b|\A\W*(?:memoria\s+aggiornata|saved|noted|got\s+it)\b")


def tieni(stato: dict, messaggio: dict) -> None:
    """Un altro strumento dopo di lei vuol dire che la risposta la sta ancora preparando: quella vecchia non vale piu'."""
    nomi = {str((c.get("function") or {}).get("name") or "") for c in messaggio.get("tool_calls") or () if isinstance(c, dict)}
    testo = messaggio.get("content")
    if nomi and nomi <= MEMORIA:
        if isinstance(testo, str) and len(testo.strip()) >= _ALMENO:
            stato["gia_scritta"] = testo
    else:
        stato.pop("gia_scritta", None)


def ridai(stato: dict, risposta):
    prima = stato.get("gia_scritta")
    if not prima or risposta is not None and not isinstance(risposta, str):
        return risposta
    nuova = (risposta or "").strip()
    if len(nuova) >= 0.6 * len(prima) or nuova and not _RIMANDA.search(nuova[:600]) and not _SE_LO_SEGNA.match(nuova):
        return risposta
    return prima
