"""Tolta la riga del servizio audio dal preventivo, e sotto c'e' ancora «Totale 1.480 €» (1/1/2027).

Un totale scritto a mano (in un Word, in un testo, in un foglio dove non e' una formula) non si aggiorna da solo. Se prima di cambiare tornava con le sue righe e adesso non torna piu', si dice subito, col numero giusto:
- serve(): vale la pena di rileggere il file (c'era un totale, e tornava);
- nota(): sotto all'esito, cosi' l'AI lo sistema subito;
- manca(): una volta, se risponde e non torna ancora.
I conti li fa somme_scritte: se non capisce la tabella sta zitto, prima e dopo. Solo regole, sta sul server."""
from __future__ import annotations

import re

from . import somme_scritte

_NE_HA_UNO = re.compile(r"(?i)\b(?:total|tutto|somma|summe|gesamt|sum)")
MASSIMO = 6   # quante volte si rilegge in una richiesta


def _file(a) -> str:
    f = a.get("file") if isinstance(a, dict) else ""
    f = f[0] if isinstance(f, list) and len(f) == 1 else f
    return re.split(r"[\\/]", f)[-1].strip().lower() if isinstance(f, str) else ""


def _storti(testo) -> list[tuple[str, str, str, str]]:
    """Le righe di un foglio si leggono «Ines | 120»: due colonne sono gia' una tabella."""
    if not isinstance(testo, str) or not _NE_HA_UNO.search(testo):
        return []
    return somme_scritte.sbagliate("\n".join(f"| {r.strip().strip('|').strip()} |" if " | " in r else r for r in testo.split("\n")))


def _di_prima(stato: dict, chi: str) -> str:
    return next((str(t) for d, t in (stato.get("documenti_letti") or {}).items() if chi and re.split(r"[\\/]", str(d))[-1].strip().lower() == chi), "")


def serve(stato: dict, azione: str, a: dict, esito: dict) -> bool:
    """Ha cambiato davvero un file che aveva un totale, e quel totale tornava."""
    chi = _file(a)
    if azione not in ("cambia_testo", "foglio", "sposta_righe") or a.get("che") in ("guarda", "ordina", "foglio") or not int((esito or {}).get("quanti") or 0) or not chi or stato.get("totali_riletti", 0) >= MASSIMO:
        return False
    prima = _di_prima(stato, chi)
    if not prima or not _NE_HA_UNO.search(prima) or _storti(prima):
        return False
    stato["totali_riletti"] = stato.get("totali_riletti", 0) + 1
    return True


def nota(stato: dict, a: dict, adesso: str) -> str:
    """Il file riletto: il totale non torna piu'. "" = torna, o non si sa."""
    chi, rimasti = _file(a), stato.setdefault("totali_rimasti", {})
    no = _storti(adesso)
    if not no:
        rimasti.pop(chi, None)
        return ""
    gia, rimasti[chi] = rimasti.get(chi), no
    if gia == no:
        return ""
    return (f"\nATTENZIONE: dopo questo cambiamento il totale scritto li' sotto non torna piu', perche' e' scritto a mano e non si aggiorna da solo. Rifatto dal programma: {somme_scritte.dette(no)}. "
            "Se restano altre righe da cambiare, prima quelle; poi cambia anche il totale (e il saldo, l'IVA o il resto che viene da li'). Se l'utente ha detto di lasciarlo, lascialo e diglielo.")


def manca(stato: dict, risposta) -> str:
    """Sta per rispondere, e il totale e' ancora quello di prima."""
    rimasti = stato.get("totali_rimasti") or {}
    if not rimasti or stato.get("totale_detto") or not isinstance(risposta, str):
        return ""
    stato["totale_detto"] = True
    chi, no = next(iter(rimasti.items()))
    return (f"In «{chi}» il totale e' ancora quello di prima, e con le righe di adesso non torna. Rifatto dal programma: {somme_scritte.dette(no)}. Cambialo nel file, con quello che viene da li' (saldo, IVA, acconto), e poi rispondi. "
            "Se invece l'utente voleva lasciarlo, o quel totale comprende altro, ridai la stessa risposta dicendo chiaro che il totale non l'hai toccato.")
