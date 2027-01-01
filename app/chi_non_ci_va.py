"""«Quello di Elio Ferri non metterlo, che passa lui»: e nel file nuovo c'era (1/1/2027).

Chi non ci va l'ha detto l'utente, e se il suo nome sta per finire nel documento si vede prima di scriverlo. Vale per i nomi che ci sono anche in quello che Jack ha letto («tranne Ferri» in una frase che parla d'altro non conta).
- detti(chiesto):   i nomi da lasciare fuori;
- fermo(stato, a):  il file che sta per scrivere ne contiene uno. Una volta sola: se ci deve stare per un altro motivo, la stessa chiamata rimandata passa.
Togliere uno che ci andava e' peggio che lasciarne uno di troppo: «non metterla per ultima», «togli tutti tranne lei», «tranne lei che paga 10», «anzi no, mettila» non tolgono nessuno (ricontrollato l'1/1/2027).
Solo regole, sta sul server."""
from __future__ import annotations

import json
import re
import unicodedata

from .quale_riga import liscio

_UN_NOME = r"(?:[A-ZÀ-Ý][\w'’-]{0,30})(?:\s(?:d[aie]l?\s)?[A-ZÀ-Ý][\w'’-]{0,30}){0,2}"
_NOME = rf"(?P<n>{_UN_NOME})"
_ALTRI_NOMI = rf"(?P<altri>(?:(?:\s?,\s|\s(?i:e|ed|and|né|ne)\s)(?i:(?:quell[oaie]|l'ordine)\s(?:di|del|della)\s|(?:il|la|i|gli|le)\s)?{_UN_NOME}){{0,7}})"
_MINUSCOLO = r"(?P<n>[^\W\d_]{3,30}\s[^\W\d_]{3,30})"
_NON_CI_VA = (r"(?:non (?:ci va|ci vanno|metter\w+|l[oaie] mett\w+|(?:va|vanno) (?:mess|inserit|inclus|aggiunt|contat)\w|includer\w+|inserir\w+|contar\w+|aggiunger\w+|considerar\w+|serve|servono|ci deve\w* (?:essere|stare|andare)|deve\w* (?:esserci|starci|andarci))"
              r"|(?:lasci\w+|tien\w+) fuori|escludi\w*|salta(?:lo|la|li)|togli(?:lo|la|li|ete\w*)|toglil[oaie]|leave (?:him|her|it|them)? ?out|don't include)")
_PRIMA = tuple(re.compile(rf"\b(?i:quell[oaie]|l'ordine|la riga|il pacco|la parte|la scheda|la voce|il foglio|la spedizione)\s(?i:di|del|della|dell'|dei|per)\s?{n}\s?,?\s?(?:\w{{1,30}}\s){{0,2}}?(?P<v>(?i:{_NON_CI_VA}))") for n in (_NOME + _ALTRI_NOMI, _MINUSCOLO))
_NUDO = re.compile(rf"(?:(?<=[.;:!?\n,]\s)|(?<=^)|(?<=\b[eE]\s)|(?<=\b[mM]a\s)){_NOME}{_ALTRI_NOMI}\s?,?\s(?:\w{{1,30}}\s){{0,1}}?(?P<v>(?i:{_NON_CI_VA}))", re.M)
_TRANNE = re.compile(rf"\b(?P<v>(?i:tranne|trann[ea] che|eccetto|escluso|esclusa|esclusi|escluse|ad eccezione di|a parte|senza mettere|senza includere|senza|non mettere|non includere|lascia fuori|lasciami fuori|escludi|except(?: for)?|leave out|do(?:n't| not) (?:include|add|put)))\s"
                     rf"(?i:(?:l'ordine|quell[oaie]|la riga|i dati|il pacco|la spedizione)\s)?(?i:di\s|per\s|del\s|della\s|dell'|(?:i|gli|la signora|il signor)\s)?{_NOME}{_ALTRI_NOMI}")
_NON_NOMI = frozenset("word excel pdf natale pasqua capodanno ferragosto lunedi martedi mercoledi giovedi venerdi sabato domenica ah oh ehi allora senti inoltre gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre jack iva italia euro documenti download desktop whatsapp".split())

# dopo il nome (o dopo «non metterla») la frase e' finita, o dice perche', o in quale documento: tutto il resto («per ultima», «al tavolo 3», «vicino a», «che paga 10») dice come o dove metterlo, e non di lasciarlo fuori
_DOVE = r"(?:nell?'?\w{0,2}|dall?'?\w{0,2}|in|from|in the)\s?(?:elenco|lista|file|foglio|documento|tabella|totale|conto|list|document)\b(?!\s(?:\d|dell?[aeio']))"
_FINE = rf"\s?(?:{_DOVE})?\s?(?:$|[.!;:)?\n]|,(?!\s?(?:ma|solo|soltanto|scrivi|bensi|se|finche|prima|dopo|in fondo|in cima|per ultim\w|but)\b(?! (?:gli altri|le altre|tutti|tutte|the others)\b))|(?:-|—)\s|(?:e|ed|and|perche|siccome|visto|dato|tanto|quest'anno|stavolta|questa volta|per favore|grazie|please|because|since|this time)\b"
_CODA = re.compile(_FINE + r"|che\b)")
_CODA_TRANNE = re.compile(_FINE + r"|che (?:non\b|si (?:e|sono)\b|ha (?:gia|disdetto|annullato|rinunciato|detto)\b|passa\b|viene\b|ritira\b|(?:e|sono) (?:in ferie|gia|via|malat\w|assent\w|ammalat\w|partit\w|stat\w)|ci pensa\b|fa da\b|se l|l[oaie] |gli |glie|ormai\b))")
# nella stessa frase, prima: dice dove non va (e altrove si'), o che cosa si fa agli altri
_SOLO_LI = re.compile(r"\b(?:lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|mattin\w|pomerigg\w+|sera|notte|turno|tavolo|squadra|gruppo|camera|stanza|macchina|accanto|vicino|insieme|in fondo|in cima|all'inizio|alla fine|(?:il|dal|al) \d{1,2}|alle \d{1,2}|a tutti|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b")
_ALTRO_VERBO = re.compile(r"\b(?:togl\w+|tolg\w+|elimin\w+|cancell\w+|lev(?:a|are|ami|iamo)|rimuov\w+|butt\w+|cestin\w+|scart\w+|spost\w+|avvis\w+|avvert\w+|mand\w+|invi[aoi]\w*|telefon\w+|chiam\w+|invit\w+|scriv\w+ a|delet\w+|remov\w+|send\w*|tell)\b|(?<!che )(?<!chi )\b(?:pag\w+|cost\w+|sono|siamo|hanno|ha|era\w*|prend\w+|vengono|viene|lavor\w+|val\w+|fanno|are|have|pays?)\b|\d\s?(?:euro\b|eur\b|€|%)|\b(?:stess[oa]|uguale|intero)\b")
# «metti tutti in rosso tranne lei»: agli altri fa una cosa, e lei resta nel foglio com'e'
_TUTTI_COSI = re.compile(r"\b(?:tutt[aeio]|everyone|everybody|all)\s(?:in|a|al|ai|all[ae]|nel|nella|con|come|at|to|on|with)\s(?!(?:un[oa']?\s?|the\s|a\s)?(?:nuov\w\s|new\s)?(?:file|elenco|lista|tabella|foglio|excel|word|pdf|documento|list|sheet|table\b(?!\s\d)|document|doc)\b)|\b(?:everyone|everybody)\s[a-z]{2,20}s\b")
_QUELLI_CHE = re.compile(r"\b(?:chi|(?:quell[ie]|tutt[ie]|clienti|persone|soci|iscritti)\sche)\s(?:non\s)?(?:(?:hanno|ha|sono|e)\s)?\w{1,30}")
_LO_SCRIVE = re.compile(r"\b(?:mett\w+|includ\w+|inser\w+|elenc\w+|fai|fa'|fammi|facci\w*|far\w*|rifai\w*|prepar\w+|crea\w*|gener\w+|scriv\w+|compil\w+|copi\w+|list\w*|tabella|file|foglio|voglio|serv\w+|make|create|include|put|write)\b")
_CI_RIPENSA = re.compile(r"\b(?:anzi|aspetta|ripensandoci|ci ho ripensato|scusa|come non detto|cambiato idea|actually|wait)\b(?:[^.;\n]{0,60}?(?<!non )(?<!non la )(?<!non lo )\b(?:mett\w+|rimett\w+|inclu\w+|inser\w+|lascial[oaie](?! fuori)|tienil[oaie](?! fuori)|va bene|put|add)\b|,?\s(?:no|si)\s?(?:$|[.!,;\n])|\s?(?:$|[.!]\s?$))|(?:^|[.!?,;]\s?)(?:invece |si |pure )?(?:ri)?mettil[oaie]\b|\bcome non detto\b|\bcambiato idea\b")
_IN_TESTA = re.compile(r"^(?i:l'[a-zà-ÿ]{2,20}\sd\w{1,4}'?\s|quell[oaie] d\w{1,4}'?\s|(?:il|lo|la|i|gli|le|un|una|uno|the|quell[oaie]|quest[oaie]|signor\w?|sig\.?|anche|pure|poi|però|invece|ma|e|mentre|solo|allora|ok)\s)+")


def _piano(t: str) -> str:
    """Senza accenti e minuscolo, ogni lettera al suo posto."""
    return "".join(unicodedata.normalize("NFD", c)[0].lower()[:1] for c in t)


def _tutti_i_nomi(primo: str, altri) -> list[str]:
    return [primo, *(x for x in re.split(r"\s?,\s|\s(?i:e|ed|and|né|ne)\s", altri or "") if x)]


def detti(chiesto) -> list[str]:
    """I nomi che l'utente ha detto di lasciare fuori."""
    t = re.sub(r"[ \t]+", " ", str(chiesto or "")[:6000]).replace("’", "'")
    p, nomi = _piano(t), []
    for regola in (*_PRIMA, _NUDO, _TRANNE):
        for m in regola.finditer(t):
            verbo = p[m.start("v"):m.end("v")]
            prima = re.split(r"[.;:!?\n]", p[max(0, m.start() - 300):m.start()])[-1]
            dopo = p[m.end():m.end() + 200]
            if regola is _NUDO and re.search(r"[A-ZÀ-Ý][\w'-]{0,30}\s[eE]\s$", t[max(0, m.start() - 40):m.start()]):   # «il regalo di Lia e Tino non metterlo»: la «e» continua l'elenco di un'altra cosa
                continue
            if regola is _TRANNE:
                resto = re.split(r"[.;:!?\n]", dopo)[0]
                if not _CODA_TRANNE.match(dopo) or _SOLO_LI.search(prima) or re.search(r"\b(?:non|don't|do not)\s(?:\w{1,20}\s)?$", prima):   # «non lasciare fuori lei»
                    continue
                if not re.match(r"senza (?:mett|incl)|non|lascia|escludi|leave|do", verbo):   # «tranne», «a parte», «senza»: dipende da che cosa si fa agli altri
                    intorno = _QUELLI_CHE.sub(" ", prima if prima.strip() else resto)
                    if _TUTTI_COSI.search(intorno) or _ALTRO_VERBO.search(intorno) or len(intorno.split()) > 4 and not _LO_SCRIVE.search(intorno) or not prima.strip() and not _LO_SCRIVE.search(intorno):
                        continue
                    if verbo == "a parte" and not re.search(r"\b(?:tutt\w|altr\w)\b[^.]{0,30}$", prima) or verbo == "senza" and not _LO_SCRIVE.search(prima):   # «metti a parte Ugo Moro»: in un posto suo
                        continue
            elif not _CODA.match(dopo) or _SOLO_LI.search(prima) or re.match(r"non serv", verbo) and dopo.lstrip().startswith("che") or dopo.lstrip().startswith("?") and re.match(r"non (?:ci va|serv|va|deve|ci dev)", verbo):
                continue
            trovati = [_IN_TESTA.sub("", n) for n in _tutti_i_nomi(m["n"], m.groupdict().get("altri"))]
            if _CI_RIPENSA.search(p, m.end(), m.end() + 400):
                continue
            nomi += [n for n in trovati if not re.search(rf"\b(?<!non )(?:mett\w+|aggiung\w+|includ\w+|rimett\w+) (?:anche |pure |di nuovo |invece )?{re.escape(_piano(n))}\b|\b{re.escape(_piano(n))},? (?:invece |si |pure )?(?:ri)?mettil", p[m.end():])]
    buoni = []
    for n in nomi:
        if not n or all(q in _NON_NOMI for q in liscio(n).split()) or liscio(n) in map(liscio, buoni):
            continue
        buoni.append(n)
    return buoni[:12]


_UNA_STRADA = r"(?<!via )(?<!viale )(?<!piazza )(?<!corso )(?<!largo )(?<!scuola )(?<!istituto )(?<!liceo )"
# «Esclusi: Elio Ferri, passa lui»: il documento dice proprio che non c'e'
_DICE_CHE_NON_C_E = re.compile(r"\b(?:esclus\w+|tranne|eccetto|non (?:\w+ ){0,2}(?:compres\w+|inclus\w+|inserit\w+|mess\w+|spedi\w+|conteggiat\w+|contat\w+|c'e|ci sono|viene|vengono|partecip\w+)|lasciat\w fuori|rest\w+ fuori|ritir\w+|pass\w+ (?:lui|lei|di persona|a prender\w+)|excluded|except|not included)\b")


def _c_e(nome: str, testo: str) -> bool:
    """Il nome in una riga (col testo com'e' scritto): «Elio Ferri», «Ferri Elio», «Ferri | Elio»; non «Ugo Ferri, Elio Moro», ne' «prezzi bassi» per Bassi."""
    parti = [re.escape(q) for q in liscio(nome).split() if len(q) > 2]
    if not parti:
        return False
    if len(parti) == 1:   # Bassi, Conti, Riva sono anche parole: conta con la maiuscola, e non all'inizio di una frase («Conti del mese»)
        una = re.sub(r"\W", "", next(q for q in nome.split() if len(q) > 2))
        return bool(re.search(rf"(?<!\w)(?<!Via )(?<!via )(?<!Viale )(?<!Piazza )(?:{re.escape(una[:1].upper() + una[1:].lower())}|{re.escape(una.upper())})(?!\w)(?!(?<=^.{{{len(una)}}})\s[a-zà-ÿ])", testo))
    piano = liscio(testo)
    insieme = "|".join(r"\s{1,3}(?:\w\.?\s)?".join(x) for x in (parti, parti[::-1]))
    divisi = "|".join(r"\s*[|;,\t]\s*".join(x) for x in (parti, parti[::-1]))
    return bool(re.search(rf"(?<!\w){_UNA_STRADA}(?:{insieme})(?!\w)", piano) or re.search(rf"(?:^|[|;,\t])\s*(?:{divisi})\s*(?:$|[|;,\t])", piano))


def _pezzi(x, quanto: int = 0) -> list[str]:
    """Le righe di quello che sta per scrivere: ogni riga di testo, e ogni riga di tabella intera."""
    if quanto > 8:
        return []
    if isinstance(x, str):
        if x[:1] in "[{":
            try:
                return _pezzi(json.loads(x), quanto + 1)
            except (ValueError, RecursionError):
                pass
        return [r.replace('"', "") for r in x.split("\n")]
    if isinstance(x, dict):
        return [p for v in x.values() for p in _pezzi(v, quanto + 1)]
    if isinstance(x, (list, tuple)):
        if x and all(not isinstance(v, (list, dict, tuple)) for v in x):
            return [r for v in x for r in _pezzi(v, quanto + 1)] if all(isinstance(v, str) and len(v) > 60 for v in x) else [" | ".join("" if v is None else str(v).replace("\n", " ") for v in x)]
        return [p for v in x for p in _pezzi(v, quanto + 1)]
    return [] if x is None else [str(x)]


def _piu_d_uno(nome: str, letto: list[str]) -> bool:
    """«Elio non metterlo», e di Elio ce ne sono due: quale, lo sa solo l'utente."""
    if len([q for q in nome.split() if len(q) > 2]) != 1:
        return False
    accanto = set()
    for r in letto:
        for m in re.finditer(rf"(?:([A-ZÀ-Ý][\w'’-]{{1,30}})[ ])?(?<!\w){re.escape(nome)}(?!\w)(?:[ ]([A-ZÀ-Ý][\w'’-]{{1,30}}))?", r):
            accanto |= {x for x in (m[1], m[2]) if x}
    return len(accanto) > 1


def fermo(stato: dict, a, chiesto) -> str:
    """Nel documento che sta per scrivere c'e' uno che l'utente ha detto di lasciare fuori. "" = va bene."""
    if stato.get("non_ci_va") or not isinstance(a, dict) or not (nomi := detti(chiesto)):
        return ""
    dentro = _pezzi({k: a[k] for k in ("testo", "sezioni", "tabella", "tabelle", "fogli", "righe", "punti", "contenuto", "in_fondo", "in_cima") if a.get(k)})
    male = [n for n in nomi if not _c_e(n, f"{a.get('titolo') or ''}\t{a.get('cerca') or ''}") and any(_c_e(n, r) and not _DICE_CHE_NON_C_E.search(liscio(r)) for r in dentro)]   # «Lettera a Elio Ferri»: quel documento parla di lui; e dove cambia una riga sua, lui c'era gia'
    if not male:
        return ""
    letto = "\n".join(str(t)[:60_000] for t in list((stato.get("documenti_letti") or {}).values())[:20]) + "\n" + "\n".join(str(f[2])[:20_000] for f in (stato.get("fatti_pc") or [])[-30:])
    righe = [r.replace('"', "") for r in letto.split("\n")]
    male = [n for n in male if any(_c_e(n, r) for r in righe) and not _piu_d_uno(n, righe)]
    if not male:
        return ""
    stato["non_ci_va"] = True
    quali, c_e = ", ".join(f"«{n}»" for n in male), "ci sono" if len(male) > 1 else "c'e'"
    return (f"NON FATTO: l'utente ha detto che {quali} non ci {'vanno' if len(male) > 1 else 'va'}, e in quello che stai per scrivere {c_e}. Rifai questa stessa chiamata senza, e se ci sono dei totali rifalli. "
            "Se invece ci deve stare per un altro motivo detto dall'utente, rimanda questa stessa chiamata com'e': la prossima passa.")
