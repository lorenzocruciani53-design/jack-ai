"""«Solo foto fatte da voi, quelle prese da internet non le voglio»: nella cartella c'era anche un biglietto, «veduta dall'alto e stemma: trovate su internet», e Jack metteva la veduta dall'alto e diceva «sono foto tue» (2/1/2027, con un'AI vera).

fermo(): prima di creare un documento o una presentazione con le foto. Serve che le due cose siano scritte tutte e due: un divieto (nella richiesta, o in un foglio che Jack ha letto) e, in un foglio letto, da dove viene QUELLA foto.
Una volta sola; la stessa chiamata ripetuta passa. Nel dubbio sta zitto. Solo regole, sul server."""
from __future__ import annotations

import json
import re

from . import dentro_i_documenti, foto_nei_documenti
from .quale_riga import liscio

_FOTO = r"(?:foto\w*|immagin\w+|figure)"
_RETE = r"(?:internet|web|google|pinterest|wikipedia|instagram|facebook|rete|siti|un sito|on ?line)"
_DI_RETE = rf"(?:pres[ae]|trovat[ae]|scaricat[ae]|copiat[ae]|tirat[ae] giu|cercat[ae]|salvat[ae]|vengono|viene)\s(?:\w{{1,12}}\s){{0,2}}?(?:da|dal|dalla|su|sul|sulla|in|con|di)\s?{_RETE}\b|\bda (?:internet|google|pinterest|wikipedia)\b"
_MIE = r"(?:fatt[ae] (?:da (?:voi|te|noi|me|loro)|con le (?:vostre|nostre|tue) mani)|scattat[ae] da (?:voi|te|noi|me|loro)|vostre|nostre|(?:le )?(?:mie|tue)|original[ei])"
_VIETATO = (re.compile(rf"\b(?:solo|soltanto|solamente|unicamente|esclusivamente)\s(?:\w{{1,12}}\s){{0,2}}?{_FOTO}\s(?:\w{{1,12}}\s){{0,2}}?{_MIE}\b"), re.compile(rf"\b{_FOTO}\s(?:\w{{1,12}}\s){{0,3}}?(?:solo|soltanto|solamente)\s(?:\w{{1,12}}\s){{0,2}}?{_MIE}\b"),
            re.compile(rf"\b(?:niente|nessuna|mai|non (?:voglio|metter\w{{0,3}}|usar\w{{0,2}}|ci devono essere|sono ammesse|accetto|valgono|vanno))\s(?:\w{{1,12}}\s){{0,3}}?{_FOTO}?\s?(?:\w{{1,12}}\s){{0,3}}?(?:{_DI_RETE})"),
            re.compile(rf"\b(?:quelle|{_FOTO})\s(?:\w{{1,12}}\s){{0,2}}?(?:{_DI_RETE}) (?:\w{{1,12}}\s){{0,2}}?(?:no\b|non\b|sono vietate|sono escluse|restano fuori|vanno tolte|lasciale)"))
_VIENE_DA = re.compile(rf"\b(?:{_DI_RETE})|\bnon (?:le ho|l'ho|le abbiamo|sono|e') (?:fatt[ae] (?:io|noi)|mi[ae]|nostr[ae])\b")
_E_SUA = re.compile(r"\b(?:fatt[ae]|scattat[ae]) (?:da )?(?:io|me|noi|lei|lui|mio|mia)\b|\b(?:le ho|l'ho|le abbiamo|l'abbiamo) (?:fatt[ae]|scattat[ae])\b|\bsono (?:mie|nostre)\b")


def _piano(t) -> str:
    return re.sub(r"[ \t\xa0]++", " ", liscio(str(t or "")).replace("’", "'"))


def _vietate(chiesto, testi: dict) -> bool:
    for t in (str(chiesto or "")[:6000], *(str(x)[:20_000] for x in list(testi.values())[:20])):
        if any(come.search(r) for r in re.split(r"\n|(?<=[a-z)»\"][.!?]) ", _piano(t)) if len(r) < 600 for come in _VIETATO):
            return True
    return False


def _di_rete(nome: str, testi: dict) -> str:
    """La riga di un foglio che dice che quella foto viene da internet; "" se non lo dice nessuno, o se un altro punto dice il contrario."""
    chi = re.sub(r"\.\w{2,5}$", "", re.split(r"[\\/]", _piano(nome))[-1]).strip()
    if len(chi) < 3 or not re.search(r"[a-z]{3}", chi):
        return ""
    io = re.compile(rf"(?<!\w){re.escape(chi)}(?!\w)")
    trovata = ""
    for t in list(testi.values())[:30]:
        for riga in str(t)[:40_000].split("\n"):
            r = _piano(riga)[:600]
            if not io.search(r):
                continue
            for pezzo in re.split(r"[;.](?= )|, (?:invece|mentre|ma) ", r):   # «torre: mia; stemma: presa da internet»
                if io.search(pezzo):
                    if _E_SUA.search(pezzo) and not re.search(r"\bnon (?:le|l'|sono)", pezzo):
                        return ""
                    if _VIENE_DA.search(pezzo):
                        trovata = trovata or riga.strip()[:200]
    return trovata


def fermo(stato: dict, a, chiesto) -> str:
    if not isinstance(a, dict) or stato.get("foto_di_chi"):
        return ""
    nomi: list[str] = []
    for d in a.get("diapositive") if isinstance(a.get("diapositive"), list) else []:
        if isinstance(d, dict) and d.get("foto"):
            nomi += [str(f) for f in ([d["foto"]] if isinstance(d["foto"], str) else d["foto"] if isinstance(d["foto"], list) else [])]
    foto_nei_documenti._dappertutto({k: a[k] for k in ("sezioni", "tabella", "diapositive") if a.get(k)}, lambda x: nomi.extend(foto_nei_documenti._le_foto(x)) or x)
    nomi = list(dict.fromkeys(nomi))[:80]
    testi = dentro_i_documenti.interi(stato) if nomi else {}
    if not testi or not _vietate(chiesto, testi) or not (no := {n: r for n in nomi if (r := _di_rete(n, testi))}):
        return ""
    stato["foto_di_chi"] = json.dumps(sorted(no), ensure_ascii=False)
    return ("NON CREATO ANCORA: le foto prese da internet qui non vanno messe, e questa lo e': " if len(no) == 1 else "NON CREATO ANCORA: le foto prese da internet qui non vanno messe, e queste lo sono: ") + "; ".join(f"«{n}» (c'e' scritto: «{r}»)" for n, r in list(no.items())[:6]) \
        + ". Toglile, metti al loro posto una di quelle che vanno bene se ce n'e' una adatta, e ripeti la chiamata intera. Nella risposta di' quali hai lasciato fuori e perche'."
