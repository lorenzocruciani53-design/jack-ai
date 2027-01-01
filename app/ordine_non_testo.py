"""«In cima, al posto di Caro Pietro, mettici Gentile dottor Salani»: e' un ordine, non una frase della lettera (1/1/2027).

Con un'AI vera la prima mossa e' stata aggiungere proprio quella frase in fondo alla lettera dell'utente, dopo la firma; poi la lettera e' stata sistemata bene, ma la frase c'era ancora. Qui si guarda il testo che sta per
finire in un file: se una riga e' una frase intera della richiesta, e quella frase chiede a Jack di fare qualcosa, ci si ferma una volta e si dice perche'. Quello che l'utente detta («scrivi negli appunti: metti il latte in frigo»,
«aggiungi la frase «metti in ordine»») non e' una frase intera della richiesta, e passa."""
import difflib
import re

from .quale_riga import liscio

_ORDINE = re.compile(r"\b(?:mett|cambi|sostitu|togl|aggiung|corregg|sistem|cancell|salv|lasc|spost|riscriv|inserisc|elimin|rinomin|accorc|allung|evidenzi|replace|change|remove|put|add|fix|delete|save)(?:i|a|isci|e)?(?:mel[aeio]|cel[aeio]|l[aeio]|mi|ci|ne)?\b")
_DETTATO = re.compile(r"[«»\"“”]|:\s*\S")


def _parole(t) -> list[str]:
    return re.findall(r"[^\W_]+", liscio(str(t or "")))


def _ordini(chiesto) -> list[list[str]]:
    """Le frasi intere della richiesta che dicono a Jack che cosa fare. Quelle con le virgolette o i due punti dentro possono essere dettate."""
    return [p for f in re.split(r"(?<=[.!?;])\s+|\n", str(chiesto or "")[:6000]) if not _DETTATO.search(f) and _ORDINE.search(liscio(f)) and 5 <= len(p := _parole(f)) <= 60]


def trovata(chiesto, testo) -> str:
    """La riga del testo che e' un ordine dell'utente. "" = nessuna."""
    righe = [r.strip() for r in re.split(r"(?<=[.!?;])\s+|\n", str(testo or "")[:20_000]) if 5 <= len(r.split()) <= 70]
    if not righe or not (ordini := _ordini(chiesto)):
        return ""
    for r in righe[:200]:
        p = _parole(r)
        if _ORDINE.search(liscio(r)) and any(abs(len(p) - len(o)) <= 3 and len(set(p) & set(o)) >= 0.75 * len(set(o)) and difflib.SequenceMatcher(None, p, o, autojunk=False).ratio() >= 0.85 for o in ordini):
            return r
    return ""


def fermo(stato: dict, chiesto, testi, rifai: str) -> str:
    """Una volta per richiesta: se la stessa chiamata torna uguale, l'utente lo voleva davvero."""
    if stato.get("ordine_non_testo"):
        return ""
    for t in testi:
        if isinstance(t, str) and (r := trovata(chiesto, t)):
            stato["ordine_non_testo"] = True
            return (f"NON SCRITTO ANCORA: «{r[:200]}» e' quello che l'utente ti chiede di fare, non una frase da mettere nel file. Il file e' rimasto com'era. Fai quello che dice: {rifai}"
                    " Solo se l'utente vuole proprio quelle parole scritte li' dentro, ripeti la stessa identica chiamata.")
    return ""
