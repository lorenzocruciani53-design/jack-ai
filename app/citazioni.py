"""Le parole degli altri dentro una risposta di Jack.

I controlli sulla verita' (ai_router: «ho mandato», «ho comprato», «ti avviso domani» senza uno strumento dietro) leggono
la risposta come se parlasse sempre Jack. Quando invece riferisce un messaggio («Mamma ha scritto: «ho comprato i
biglietti»») quella frase e' di Mamma: prima (fino al 22/12/2026) il controllo la prendeva per una bugia, rimandava Jack
indietro e la risposta giusta si perdeva («Ho solo letto il messaggio, non ne ho mandato nessuno»). Nei test notturni
succedeva in un errore di lettura su sei.

senza_citazioni() sostituisce le parole riferite con spazi, tanti quante erano (applicata due volte da' lo stesso
risultato): le posizioni nel testo non cambiano e
quello che Jack dice di suo, prima e dopo la citazione, resta da controllare."""
from __future__ import annotations

import re

_TRA_VIRGOLETTE = re.compile(r"«[^«»\n]{1,1500}»|“[^“”\n]{1,1500}”|(?<![\w\"])\"[^\"\n]{1,1500}\"(?!\w)")
_APERTA_E_BASTA = re.compile(r"[«“][^»”\n]{1,1500}$", re.MULTILINE)  # tagliata: «la nonna ha fatto le l
# «Mamma ha scritto: ...», «Nico dice: ...», «il messaggio di Babbo e': ...»: quello che segue, fino a fine riga. Solo in
# terza persona: «ho scritto a Marco: ...» e' Jack che racconta cosa ha fatto.
_HA_DETTO = re.compile(
    r"(?i)(?<!\bnon )\b(?:ha|hanno|aveva)\s+(?:appena\s+|gia'\s+|già\s+|poi\s+|anche\s+)?(?:scritto|risposto|detto|mandato|"
    r"inviato|aggiunto|chiesto)\b[^:\n]{0,70}:(?=\s|\*|$)|"
    r"\b(?:dice|scrive|risponde|chiede)\b[^:\n]{0,50}:(?=\s|\*|$)|"
    r"\b(?:messaggio|messaggi|risposta)\s+(?:di|da|del|della)\s+[^:\n]{1,50}:(?=\s|\*|$)")
# «- **Nico** (20:30): ...», «1. Luca, 20:00: ...»: una riga di conversazione riportata.
_CHI_E_ORA = re.compile(r"(?m)^\W*(?:\d+[.)]\s*)?[*_]*[A-ZÀ-Ý][\w .'’&-]{0,40}?[*_]*\s*[,(–—-]*\s*[*_]*\(?[^()\n:]{0,20}?"
                        r"\d{1,2}[:.]\d{2}[^:\n]{0,12}:(?=\s|\*)")


# «Ti ha scritto oggi: oggetto «Documenti». Gli ho risposto che passi giovedì»: chiuse le virgolette parla di nuovo Jack.
_POI_VIRGOLETTE = re.compile(r"(?i)[\s*_]*(?:(?:l['’])?oggetto[\s*_:]+(?:è\s+)?)?[«“\"]")


def _spazi(m: re.Match) -> str:
    """Restano le virgolette e il punto finale: si vede ancora dove comincia e finisce la citazione."""
    t = m.group(0)
    chiusa = t[-1] in "»”\"" and len(t) > 2
    dentro = t[1:-1] if chiusa else t[1:]
    punto = dentro[-1] if dentro and dentro[-1] in ".!?…" else ""
    return t[0] + " " * (len(dentro) - len(punto)) + punto + (t[-1] if chiusa else "")


def senza_citazioni(testo: str) -> str:
    """Il testo con le parole riferite di altri al posto di spazi (stessa lunghezza, stessi a capo)."""
    if not isinstance(testo, str) or not testo:
        return ""
    testo = _TRA_VIRGOLETTE.sub(_spazi, testo)
    testo = _APERTA_E_BASTA.sub(_spazi, testo)
    righe = testo.split("\n")
    prima = ""        # l'ultima riga con qualcosa dentro
    citando = False   # dentro un blocco «> ...» che riporta un messaggio
    for i, riga in enumerate(righe):
        if riga.lstrip().startswith(">"):
            # Un blocco citato vale come parole d'altri solo se la riga sopra lo presenta («Mamma ha scritto:»).
            citando = citando or prima.rstrip(" *_").endswith(":")
            if citando:
                righe[i] = " " * len(riga)
                continue
        elif riga.strip():
            citando = False
        fine = [m.end() for r in (_HA_DETTO, _CHI_E_ORA) for m in [r.search(riga)] if m]
        if riga.strip():
            prima = riga
        # Dopo i due punti c'e' il messaggio senza virgolette: fino a fine riga. Con le virgolette e' gia' tolto, e quello
        # che viene dopo lo dice Jack («Mamma ha scritto: «va bene». Ho mandato la mail»).
        if fine and not _POI_VIRGOLETTE.match(riga, min(fine)):
            f = min(fine)
            righe[i] = riga[:f] + " " * (len(riga) - f)
    return "\n".join(righe)
