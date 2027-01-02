"""«Solo foto fatte da voi, quelle prese da internet non le voglio»: nella cartella c'era anche un biglietto, «veduta dall'alto e stemma: trovate su internet», e Jack metteva la veduta dall'alto e diceva «sono foto tue» (2/1/2027, con un'AI vera).

fermo(): prima di creare un documento o una presentazione con le foto. Serve che le due cose siano scritte tutte e due: un divieto (nella richiesta, o in un foglio che Jack ha letto) e, in un foglio letto, da dove viene QUELLA foto.
Una volta sola; la stessa chiamata ripetuta passa. Nel dubbio sta zitto. Solo regole, sul server."""
from __future__ import annotations

import json
import re

from . import dentro_i_documenti, foto_nei_documenti
from .quale_riga import liscio

_FOTO = r"(?:foto\w*|immagin\w+|figure)"
_RETE = r"(?:internet|web|google(?! (?:foto|photos|drive))|pinterest|wikipedia|instagram|facebook|rete|siti|on ?line)"
_UN_SITO = r"(?:dal|dai|da un|da una|su un|sul|dalla) (?:sit[oi]|pagina (?:web|facebook|internet))\b"
_PRESA = r"(?:pres|trovat|scaricat|copiat|tirat|cercat)[aeio](?: giu)?"
_DI_RETE = rf"(?:{_PRESA}\s(?:\w{{1,12}}\s){{0,2}}?(?:(?:da|dal|dalla|su|sul|sulla|in|con)\s?{_RETE}\b|{_UN_SITO})|(?:viene|vengono|arriva|arrivano|salvat[aeio])\s(?:\w{{1,12}}\s)?(?:da|dal|dalla)\s?{_RETE}\b|\b(?:da|di|dal) (?:internet|web|google(?! (?:foto|photos|drive))|pinterest|wikipedia)\b)"
_MIE = r"(?:fatt[ae] (?:da (?:voi|te|noi|me|loro)|con le (?:vostre|nostre|tue) mani)|scattat[ae] da (?:voi|te|noi|me|loro)|vostre|nostre|(?:le )?(?:mie|tue)|original[ei])"
_SOLO = r"(?<!non )\b(?:solo|soltanto|solamente|unicamente|esclusivamente)"
_NON_LE_VUOLE = (r"(?:no\b(?! e)|non (?:le |la |si |ne )?(?:voglio|vogliamo|vuole|metto|mettere|metterle|metterla|metterne|mettiamo|metta|usare|usarle|usarla|usi|uso|accetto|accettiamo|accettano|accetta|possono|valgono|contano|ammett\w+)\b|non (?:sono|vanno|verranno|saranno|vengono) (?:ammess|accettat|permess|valid|mess|usat|bene|considerat|consentit)\w*"
                 r"|(?:sono|e'|saranno|vengono) (?:vietat|esclus|proibit|scartat)\w*|restano fuori|vanno (?:tolte|escluse|scartate|evitate)|lasciale (?:fuori|stare|perdere)|toglile|escludile|evitale|scartale)")
_VIETATO = (re.compile(rf"{_SOLO}\s(?:\w{{1,12}}\s){{0,2}}?{_FOTO}\s(?:\w{{1,12}}\s){{0,2}}?{_MIE}\b"), re.compile(rf"{_SOLO}\s(?:\w{{1,12}}\s){{0,2}}?(?:vostre|nostre|mie|tue) {_FOTO}"), re.compile(rf"{_SOLO}\s(?:\w{{1,12}}\s){{0,2}}?{_FOTO} che (?:\w{{1,12}}\s){{1,2}}?(?:fatto|scattato)(?: (?:noi|voi|io|tu))?\b"),
            re.compile(rf"\b{_FOTO}\s(?:\w{{1,12}}\s){{0,3}}?(?<!non )(?:solo|soltanto|solamente|tutte)\s(?:\w{{1,12}}\s){{0,2}}?{_MIE}\b(?! anche)"),
            re.compile(rf"\b(?:(?:niente|nessuna|mai) (?:piu )?|non (?:\w{{1,3}} )?(?:voglio|vogliamo|metter\w{{0,3}}|usar\w{{0,2}}|usate|mettete|ci devono essere|sono ammesse|accett\w+|valgono) )(?:\w{{1,6}}\s){{0,2}}?(?:{_FOTO}|quelle|roba)\s(?:\w{{1,12}}\s){{0,3}}?(?:{_DI_RETE})"),
            re.compile(rf"\b(?:quelle|{_FOTO})\s(?:\w{{1,12}}\s){{0,2}}?(?:{_DI_RETE}),? (?:per favore,? |grazie,? )?(?:\w{{1,12}}\s){{0,2}}?{_NON_LE_VUOLE}"))
_PERO_SI = re.compile(rf"\b(?:usale|mettile|vanno bene|va bene) (?:lo stesso|comunque|uguale)|\blo stesso\b|\b(?:poi|anche|pure) (?:\w{{1,8}} )?(?:quelle|{_FOTO}) (?:{_DI_RETE})|\b(?:prima|seconda|ultima) (?:diapositiva|pagina|slide)\b|\b(?:non|nessuna|niente)\b[^,;]{{0,40}}\bmigliori\b")
_E_SUA = re.compile(r"\b(?:fatt[aeio]|scattat[aeio]) (?:da |dal |dalla |dallo )?(?:io|me|noi|lei|lui|mio|mia|zi[ao]|nonn[ao]|papa|mamma)\b|\b(?:le ho|l'ho|le abbiamo|l'abbiamo) (?:fatt[aeio]|scattat[aeio])\b|\bsono (?:mie|nostre)\b")
_NON_FATTA = re.compile(r"\bnon (?:le ho|l'ho|le abbiamo|l'abbiamo|sono|e') (?:fatt[aeio] (?:io|noi)|mi[aeo]|nostr[aeo])\b")
_VIENE_DA = re.compile(_DI_RETE)
_DICE_NO = re.compile(r"\b(?:non|nessuna|nessuno|niente|mai|ne)\b")
# «la descrizione e' copiata da Wikipedia»: quella viene da internet, la foto no
_ALTRO_CHE_LA_FOTO = re.compile(r"\b(?:test[oi]|dat[oi]|data|date|notizi\w|informazion\w|descrizion\w|stori\w|ricett\w|didascali\w|parol\w|titol[oi]|frase|frasi|spiegazion\w|leggend\w|nome|nomi|misur\w|altezza)\b")
# quello che puo' venire subito dopo al nome di una foto: se c'e' un'altra parola, «torre vecchia», e' un'altra foto
_DOPO_IL_NOME = re.compile(rf"(?:\.\w{{2,5}})?(?:\s?(?:[:;,.|()=–»\"-]|\Z)|\s(?:e|ed|o|sono|e'|era|erano|l'ho|l'abbiamo|le|non|{_PRESA}|salvat[aeio]|fatt[aeio]|scattat[aeio]|viene|vengono|arriva|arrivano|da|dal|dalla|di {_RETE})(?!\w))")
_COMINCIA_COL_VERBO = re.compile(rf"(?:e |ma |pero |anche |tutt[aeio] |sono |e' |l'ho |le ho |l'abbiamo |le abbiamo |foto |immagine ){{0,3}}(?:{_DI_RETE}|{_RETE}\W*\Z)")


_ADESSO = re.compile(r"\b(?:adesso|ora|poi|invece|dopo)\b")


def _come_e_scritta(riga: str) -> str:
    """Il segno davanti a una riga di un elenco: «-», «1» per tutti i numeri, "" se non c'e'."""
    m = re.match(r"\s*(?:([-–•*·])\s|(\d{1,2})[.)]\s)", riga)
    return "" if not m else "-" if m[1] else "1"


def _piano(t) -> str:
    return re.sub(r"[ \t\xa0]++", " ", liscio(str(t or "")).replace("’", "'"))


# «solo foto nostre; se non bastano usa quelle di internet»: quelle di internet vanno bene, quando mancano
_SE_MANCANO = re.compile(rf"\b(?:se (?:non (?:bastano|ci sono|ce ne sono|ne (?:hai|trovi|abbiamo|ho))|mancano|ne mancano|manca|servono altre)|al limite|altrimenti|senno)\b[^.!?\n]{{0,60}}\b(?:di|da|su|in|dal|sul) {_RETE}\b|\b{_DI_RETE}[^.!?\n]{{0,30}}\bse (?:mancano|non bastano|ne mancano)\b")
# «il sito del paese ha solo foto nostre»: racconta com'e' un'altra cosa, non dice come la vuole
_RACCONTA = re.compile(rf"\b(?:sit[oi]|pagina|album|profilo|gruppo|calendario|libro|blog|giornalino) (?:\w{{1,12}} ){{0,3}}?(?:ha|hanno|aveva|avevano|contiene|ci sono|c'erano) {_SOLO}")


def _vietate(chiesto, testi: dict) -> bool:
    chiesto = str(chiesto or "")[:6000]
    for m in _SE_MANCANO.finditer(_piano(chiesto)):
        intero = m.string
        sua = re.split(r"[.!?;\n]", intero[:m.start()])[-1] * bool(re.match(_DI_RETE, m[0])) + re.sub(r"\bse non (?:bastano|ci sono|ce ne sono|ne (?:hai|trovi|abbiamo|ho))\b", " ", m[0]) + re.split(r"[.!?;\n]", intero[m.end():])[0]
        if not re.search(r"\b(?:non|niente|nessuna|mai|senza|vuoto|chiedimel\w)\b", sua):   # «se non bastano lascia vuoto, non prenderne da internet» e' un divieto
            return False
    for t in (chiesto, *(str(x)[:20_000] for x in list(testi.values())[:20])):
        for r in re.split(r"\n|(?<=[a-z)»\"][.!?;]) ", _piano(t)):
            if r.rstrip().endswith("?") and re.match(r"\W*(?:ci sono|c'e|sono|avete|hai|hanno|hai usato)\b", r):   # «ci sono solo foto nostre?»: lo chiede
                continue
            if t is chiesto:   # racconta com'e' il sito vecchio; quello che dice dopo vale
                r = _RACCONTA.sub(" ", r)
            if len(r) < 600 and any(come.search(r) for come in _VIETATO) and not _PERO_SI.search(r):
                return True
    return False


def _della_foto(pezzo: str) -> bool:
    """In queste parole c'e' scritto che la foto viene da internet? Non «la descrizione copiata da Wikipedia», non «non viene da internet»."""
    m = _VIENE_DA.search(pezzo)
    return bool(m) and not _ALTRO_CHE_LA_FOTO.search(pezzo[:m.start()]) and not _DICE_NO.search(pezzo[:m.start()][-40:])


def _di_rete(nome: str, testi: dict) -> str:
    """La riga di un foglio che dice che quella foto viene da internet; "" se non lo dice nessuno, o se un altro punto dice il contrario."""
    chi = re.sub(r"\.\w{2,5}$", "", re.split(r"[\\/]", _piano(nome))[-1]).strip()
    if len(chi) < 3 or not re.search(r"[a-z]{3}", chi):
        return ""
    io = re.compile(r"(?<!\w)" + r"[ _-]{1,3}".join(re.escape(x) for x in re.split(r"[ _-]+", chi) if x) + r"(?!\w)")
    trovata = ""
    for t in list(testi.values())[:30]:
        sopra, segno = "", None   # «Prese da internet:», e sotto l'elenco: finisce al primo titolo, o alla prima frase (il revisore, 2/1/2027)
        for riga in str(t)[:40_000].split("\n"):
            r = _piano(riga)[:600]
            if not r.strip() and sopra and segno is None:   # «## Prese da internet», una riga vuota, e poi l'elenco
                segno = "vuota"
                continue
            if segno == "vuota":
                segno = None
                if not _come_e_scritta(riga):
                    sopra = ""
            if not r.strip() or r.rstrip(" *_").endswith(":") or re.match(r" {0,3}#{1,6} |\s{0,3}\*\*[^*]{3,80}\*\*\s*\Z", r):
                sopra, segno = r if r.strip() else "", None
                continue
            segno = _come_e_scritta(riga) if segno is None else segno
            if sopra and (_come_e_scritta(riga) != segno or not segno and len(re.findall(r"[^\W_]+", r)) > 9):
                sopra = ""
            mio = next((m for m in io.finditer(r) if _DOPO_IL_NOME.match(r, m.end())), None)
            if not mio:
                continue
            prima, dopo = r[:mio.start()], re.sub(r"\A((?:\.\w{2,5})?)\. (?=(?:pres|trovat|scaricat|copiat|fatt|scattat)[aeio]\b(?!(?:(?! perche\b)[^.,]){0,40} (?:e'?|sono|era|erano) ))", r"\1 ", r[mio.end():])   # «torre. Presa da internet.»
            if sopra and len(r) < 120 and not _VIENE_DA.search(r) and not _E_SUA.search(r) and _della_foto(sopra):
                trovata = trovata or f"{sopra.strip()} {riga.strip()}"[:200]
                continue
            if re.search(r"\b(?:prima|all'inizio|una volta) (?:era|erano|l'avevo|le avevo)\b", dopo) and re.search(_ADESSO, dopo):   # «prima era presa da internet, adesso e' di Ada», «prima era nostra, adesso e' presa da internet»
                if not _della_foto(re.sub(r"\bne (?=(?:ho|abbiamo|hanno|ha)\b)", "", dopo[_ADESSO.search(dopo).end():])):
                    return ""
                trovata = trovata or riga.strip()[:200]
                continue
            # «prese da internet: stemma, veduta»: vale per tutto l'elenco
            if (testa := re.search(r"(?:\A|[;.|] ?)([^;.|:]{3,120}): ?[^;.:|]{0,300}\Z", prima)) and not re.match(r"\s?(?:\.\w{2,5})?\s?[:(]", dopo) and _della_foto(testa[1]):
                trovata = trovata or riga.strip()[:200]
                continue
            if "|" in r:   # una tabella: la casella che dice solo da dove viene
                caselle = [x.strip() for x in r.split("|")]
                dove = next((i for i, x in enumerate(caselle) if io.search(x)), 0)
                if sua := next((x for x in caselle[dove + 1:] if _COMINCIA_COL_VERBO.match(x) or _E_SUA.search(x) or re.fullmatch(r"(?:la |le |e' |foto )?(?:mi[ae]|nostr[ae]|su[ae])", x)), ""):   # «torre | nostra | stemma | internet»: vale quella accanto al suo nome
                    caselle = [sua]
                    if not _COMINCIA_COL_VERBO.match(sua):
                        return ""
                if any(_COMINCIA_COL_VERBO.match(x) for x in caselle):
                    trovata = trovata or riga.strip()[:200]
                elif any(_E_SUA.search(x) for x in caselle):
                    return ""
                continue
            if (fra := re.match(r"(?:\.\w{2,5})?\s?\(([^()]{3,120})\)", dopo)) and re.match(rf"{_DI_RETE}|(?:internet|web)\Z", fra[1]):   # «stemma (da internet)»
                trovata = trovata or riga.strip()[:200]
                continue
            suo = re.split(r"[;.](?= )|, (?:invece|mentre|ma) |[()]", dopo)[0]   # «torre: mia; stemma: presa da internet»
            pezzi = suo.split(", ")   # «torre scattata dalla zia Ada, veduta trovata su internet»: la virgola comincia un'altra foto, se non comincia col verbo
            suo = pezzi[0]
            for p in pezzi[1:]:
                if ":" in suo and re.match(r"(?:e )?(?:la |lo |il |l')?[\w' ]{2,40}: ?", p):   # «torre: presa da Ada, stemma: presa da internet»
                    break
                if not _COMINCIA_COL_VERBO.match(p) and not re.match(r"(?:e )?[\w' ]{2,40}: ?", p):
                    if _VIENE_DA.search(p) or _E_SUA.search(p):
                        if not (_VIENE_DA.search(suo) or _E_SUA.search(suo) or re.search(r"[:]|fatt|scattat", suo)):   # «torre, piazza e stemma: prese da internet»
                            suo += ", " + p
                        break
                suo += ", " + p
            if re.search(r"(?<!\w)(?:lo|la|il|l') ?[a-z]{3,} (?:e'|sono|viene|vengono) ", suo) and not re.match(r"[\s:]*(?:la|una) foto\b", suo):   # «torre, lo stemma e' preso da internet»
                suo = re.split(r"(?<!\w)(?:lo|la|il|l') ?[a-z]{3,} (?:e'|sono|viene|vengono) ", suo)[0]
            if _E_SUA.search(suo) and not _NON_FATTA.search(suo):
                return ""
            if _della_foto(suo) or _NON_FATTA.search(suo):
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
