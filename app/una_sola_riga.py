"""«Quello del 18 febbraio comincia alle 20.30, non più alle 21»: nel programma «21.00» c'e' cinque volte, e ne cambia una (26/12/2026).

Un'AI vera ha cambiato «21.00» in «20.30»: sono cambiate tutte e cinque le serate, e a rimetterle a posto ha rotto la tabella. Le parole da cambiare stanno in piu' righe di un elenco o di una tabella, e
l'utente parla di una: qui la chiamata si stringe a quella riga, scritta intera. Di quale parla lo dicono il giorno, il numero o le parole che quella riga ha e le altre no, nella stessa frase dove l'utente
dice la cosa nuova o quella vecchia. Se dice «tutte», o le righe non si distinguono, resta com'era; se potrebbero essere due o tre, si ferma e le elenca, una volta.

Sta sul server: vale per ogni computer."""
from __future__ import annotations

import re

from . import cambia_parole, conoscenti, quale_dei_due
from .del_gruppo import _MESE
from .quale_riga import liscio

TIPI = (".txt", ".md", ".csv", ".docx", ".docm", ".odt", ".pptx")
_I_MESI = "|".join(sorted(_MESE, key=len, reverse=True))
_DATA = re.compile(rf"(?<![\d.,:/])(\d{{1,2}})(?:°|º|\.|st|nd|rd|th)?\s(?:de |of )?({_I_MESI})\b|(?<![\d.,:/])(\d{{1,2}})/(\d{{1,2}})(?:/\d{{2,4}})?(?![\d/])")
_GIORNO = re.compile(r"\b(?:il|del|dell'|al|all'|l'|nel|per il|the|on the|vom|am|le|du|el|dia|o|do)\s?(\d{1,2})(?:°|º|st|nd|rd|th)?(?![\d.,:/]*\d|\s?(?:€|euro|%|per cento|or[ae]\b|minut|pers|kg|km|cm|anni|mesi|giorni))")
_CON_NUMERO = re.compile(r"\b(?:camer|stanz|tavol|aul|rig[ah]|numer|turn|lott|intern|scal|pian|pratic|fattur|ordin|codic|artic|room|table|number|row|line|zimm|tisch|numm|zeil|chambr|ligne|habitaci|mesa|fila|quart|linh)\w*\.?\s(?:n\.? ?)?(\d{1,6})\b|\bn[.°]\s?(\d{1,6})\b")
_VOCE = re.compile(rf"^(?:[-*•–—]\s|\d{{1,4}}[.)°]?\s|\d{{1,2}}[/.-]\d{{1,2}}|\d{{1,2}}[:.]\d\d\b|(?:lun|mar|mer|gio|ven|sab|dom|mon|tue|wed|thu|fri|sat|sun)[a-z]{{0,6}}\b|(?:{_I_MESI})\b)")
# «Quello del 18 febbraio alle 20.30, e il biglietto adesso costa 5 euro»: sono due cose, e le parole della seconda non dicono niente della prima.
_CLAUSOLE = re.compile(r"[.;!?](?=\s|$)|\n|,\s(?=(?:e|ed|ma|poi|invece|mentre|and|but|then|while|und|aber|et|mais|puis|y|pero|luego|mas)\s)|\s(?=(?:invece|mentre|while|whereas)\s)")
_TRANNE = re.compile(r"\b(?:tranne|eccett[oa]|esclus[oaie]|a parte|fuorche|salvo|meno (?:quell|il |la |i |le )|non (?:quell[aeio]|il |la |i |le |gli |lo )|except|but not|excluding|apart from|ausser|nicht (?:der|die|das|den)|sauf|pas (?:le|la|les|celu|cell)|excepto|menos|exceto)")
_VUOTE = frozenset("alle dalle delle dopo prima adesso oggi domani invece anche ancora solo soltanto comincia inizia finisce parte costa costano diventa diventano cambia cambiare cambialo correggi metti scrivi segna sposta passa quello quella "
                   "quelli quelle questo questa queste questi euro numero prezzo orario orari documento file foglio lettera listino programma tabella riga righe colonna cartella desktop documenti download nuovo nuova vecchio vecchia "
                   "giorno giorni mese anno volta volte cosa cose resto lascia com'era come sono stato stata essere deve devono fammi favore grazie piu meno perche quando dove with from that this they them have change instead "
                   "nella nelle nello negli degli della dello dagli dalla sulla sulle per con che non gli dei del nel una uno the and for contratto contratti verbale preventivo elenco elenchi calendario regolamento volantino relazione "
                   "signor signora signore signori chiama chiamano realta sbagliato sbagliata".split())
# «Il signor Rossi in realtà si chiama Russo»: e' il nome di una persona, e vale dappertutto; cambiava solo il primo dei quattro punti del contratto (26/12/2026)
_SI_CHIAMA = re.compile(r"\bsi (?:chiama|scrive)\b|\bcognom\w|\b(?:il|suo|mio|del) nome\b|\bin realta\b|\bscritt[oa] (?:male|sbagliat)|\b(?:is|are) (?:called|named|spelled|spelt)\b|\b(?:sur)?name\b|\bhei(?:ss|ß)t\b|\bs'appelle\b|\bse llama\b|\bse chama\b")
# «…me l'ha detto Livio», «Livio dice che la mattina si attacca alle 8:30»: Livio l'ha solo detto
_LO_DICE = re.compile(r"(?i)\b(?:me|ce)\s(?:l['’]\s?|lo\s)(?:ha|hanno)?\s?(?:detto|scritto|confermato|chiesto|dice|scrive|conferma)\s(?-i:[A-ZÀ-Ý])\w+(?:\s(?-i:[A-ZÀ-Ý])\w+)?|"
                      r"(?-i:[A-ZÀ-Ý])\w+(?:\s(?-i:[A-ZÀ-Ý])\w+)?\s(?:mi\s|ci\s)?(?:ha\s)?(?:dice|detto|scritto|scrive|avvisa|avvisato|says|said|told me|wrote)\s(?:che|that)(?=[^.;!?\n]{0,40}\b(?:si|everyone|we)\s)|\b(?:secondo|according to)\s(?-i:[A-ZÀ-Ý])\w+")


def _numeri(t: str) -> set[str]:
    """«21.00», «21:00» e «alle 21» sono la stessa ora; «4 euro» e «4,00» lo stesso prezzo."""
    return {re.sub(r"[.,:]0{1,2}$", "", n).replace(":", ".").replace(",", ".") for n in re.findall(r"\d+(?:[.,:]\d+)*", t)}


def _segni(t: str, frase: bool) -> set[str]:
    """Che cosa dice di quale riga si parla: «g18/2», «g18», «n12», «sien». frase: e' l'utente che parla, e un numero conta solo se si sa che cos'e'."""
    t, fuori = " ".join(liscio(t).replace("’", "'").split()), set()
    for m in _DATA.finditer(t):
        g, mese = int(m[1] or m[3]), _MESE.get(m[2]) if m[2] else int(m[4])
        fuori |= {f"g{g}/{mese}"} | (set() if frase else {f"g{g}"})
    t = _DATA.sub(" ", t)
    if frase:
        fuori |= {f"g{int(m[1])}" for m in _GIORNO.finditer(t)} | {f"n{int(m[1] or m[2])}" for m in _CON_NUMERO.finditer(t)}
    else:
        fuori |= {f"n{int(c)}" for c in re.split(r"\s\|\s|[;\t]", t) if c.strip().isdigit() and len(c.strip()) < 7} | {f"n{int(m[1] or m[2])}" for m in _CON_NUMERO.finditer(t)}
    for p in re.findall(r"[^\W\d_]{4,}", t):
        if p not in _VUOTE and p not in _MESE:
            fuori.add(f"={p}" if p in conoscenti.NOMI else p[:5] if len(p) > 5 else p[:4])   # «Carla» non e' «Carlo»
    return fuori


def _parole_brevi(chiesto: str) -> set[str]:
    return {liscio(p) for p in re.findall(r"(?<![.!?\n] )(?<!^)\b[A-ZÀ-Ý][a-zà-ÿ]{1,2}\b", chiesto)}   # «Ida», «Ugo»


def _punti(r: str, cerca: str) -> list[tuple[int, int]]:
    piano = cambia_parole._liscio(cerca)
    return list(cambia_parole._posti(cambia_parole._come(piano), cambia_parole._liscio(r), r))


def righe(testo: str, cerca: str, nuovo: str, chiesto, documento: str = "") -> tuple[list[str], list[str]]:
    """-> (le righe di cui parla l'utente fra quelle che hanno «cerca», quelle fra cui non si sa). ([], []) = non parla di una riga: si cambia come sempre."""
    if not isinstance(chiesto, str) or not chiesto.strip() or not cerca.strip() or "\n" in cerca or "|" in cerca or quale_dei_due._TUTTI.search(chiesto[:4000]):
        return [], []
    con = [r.strip() for r in str(testo or "").replace("\r", "").split("\n")[:4000] if 2 < len(r) < 600 and _punti(r, cerca)]
    voci = [r for r in dict.fromkeys(con) if " | " in r or _VOCE.match(liscio(r))]
    if len(voci) < 2:
        return [], []
    chiesto = _LO_DICE.sub(" ", chiesto[:4000])
    parti = [p for p in _CLAUSOLE.split(chiesto) if p and p.strip()]
    if valori := _numeri(cerca) | _numeri(nuovo):
        sue = [p for p in parti if valori & _numeri(p)]
        # «Il pane di segale passa a 4,50, la focaccia a 5 e la torta di noci a 6»: conta il pezzo col prezzo nuovo, se li' si parla di una riga sola
        tutti = [x for p in sue for x in re.split(r",\s|\s(?:e|and|und|et|y)\s", p)]
        altri_numeri = lambda x: _numeri(_CON_NUMERO.sub(" ", _GIORNO.sub(" ", _DATA.sub(" ", " ".join(liscio(x).split()))))) - valori  # noqa: E731
        if (suoi := _numeri(nuovo)) and len(pezzi := [x for x in tutti if suoi & _numeri(x)]) == 1 and any(map(altri_numeri, tutti)):
            una = [r for r in voci if (_segni(pezzi[0], True) - _segni(f"{cerca} {nuovo}", False)) & (_segni(r, False) - set.intersection(*(_segni(v, False) for v in voci)))]
            if len(una) == 1:
                return una, []
    else:
        parole = {p for p in re.findall(r"[^\W_]{3,}", liscio(f"{cerca} {nuovo}"))}
        sue = [p for p in parti if parole & set(re.findall(r"[^\W_]{3,}", liscio(p)))]
    si, no = set(), set()
    for p in sue or parti:
        dice, _x, via = (p, "", "") if not (m := _TRANNE.search(liscio(p))) or len(liscio(p)) != len(p) else (p[:m.start()], m[0], p[m.end():])
        si, no = si | _segni(dice, True), no | _segni(via, True)
    if documento:   # «nel contratto»: e' dove, non quale riga
        si, no = ({s for s in x if re.match(r"[gn]\d", s) or s not in _segni(re.sub(r"[_.\d-]+", " ", documento), False)} for x in (si, no))
    if not valori and cerca[:1].isupper() and nuovo[:1].isupper() and _SI_CHIAMA.search(liscio(chiesto)):
        si, no = ({s for s in x if re.match(r"[gn]\d", s)} for x in (si, no))
    if not sue:   # non dice ne' il vecchio ne' il nuovo («mezz'ora prima»): valgono solo il giorno e il numero
        si, no = ({s for s in x if re.match(r"[gn]\d", s)} for x in (si, no))
    di_cerca = _segni(f"{cerca} {nuovo}", False)
    brevi = _parole_brevi(chiesto)
    ha = {r: (_segni(r, False) | (brevi & set(re.findall(r"[^\W\d_]{2,3}", liscio(r))))) - di_cerca for r in voci}
    comuni = set.intersection(*ha.values())
    voluti = (si | brevi) - comuni
    esclusi = [r for r in voci if (no - comuni) & ha[r] and not voluti & ha[r]]
    punti = {r: len(voluti & ha[r]) + 100 * len({s for s in voluti & ha[r] if re.match(r"[gn]\d", s)}) for r in voci}
    trovate = [r for r in voci if punti[r] >= 100] or [r for r in voci if punti[r]]
    if not trovate:
        return ([r for r in voci if r not in esclusi], []) if esclusi and len(esclusi) < len(voci) else ([], [])
    if len(trovate) == 1 or punti[trovate[0]] >= 100:
        return (trovate, []) if len(trovate) < len(voci) else ([], [])
    dette, piene = {r: voluti & ha[r] for r in trovate}, [r for r in trovate if ha[r] - comuni <= voluti]
    alto = max(len(d) for d in dette.values())
    prime = [r for r in trovate if len(dette[r]) == alto]
    una = prime[0] if len(prime) == 1 else next((r for r in prime if [r] == [x for x in prime if x in piene]), None)
    if una and all(dette[r] <= dette[una] and (r not in piene or r == una) for r in trovate):   # «il pane di segale», e c'e' anche il pane bianco; «la torta di mele», e c'e' anche quella di mele e noci
        return [una], []
    if len(prime) == len(trovate) and len({frozenset(d) for d in dette.values()}) == len(trovate):   # «il pane di segale e quello ai cereali»
        return (trovate, []) if len(trovate) < len(voci) else ([], [])
    if len({frozenset(d) for d in dette.values()}) > 1 or len(trovate) < len(voci) and any(s.startswith("=") for d in dette.values() for s in d):   # di «Carla» ce ne sono due: quale?
        return [], prime[:8] if len(prime) > 1 else trovate[:8]
    return [], []


def _nuova(r: str, cerca: str, nuovo: str) -> str:
    for a, b in sorted(_punti(r, cerca), reverse=True):
        r = r[:a] + cambia_parole._con_le_maiuscole(r[a:b], cerca, nuovo) + r[b:]
    return r


def _corto(d) -> str:
    return re.split(r"[\\/]", str(d))[-1].strip().lower()


def _testo(stato: dict, a: dict) -> tuple[str, str]:
    """(il nome corto, il testo com'era quando l'ha letto) del documento che sta per cambiare."""
    f = a.get("file")
    f = [f] if isinstance(f, str) else list(f or [])
    if len(f) != 1 or not (nome := _corto(f[0])).endswith(TIPI):
        return "", ""
    return nome, next((t for d, t in reversed((stato.get("documenti_letti") or {}).items()) if _corto(d) == nome), "")


def stringi(stato: dict, a: dict, chiesto, vecchio=False) -> tuple[dict, str, str]:
    """-> (gli argomenti, che cosa dire dopo, il rifiuto). vecchio: su quel PC una riga di tabella non si puo' ancora cambiare da sola."""
    cerca, nuovo = str(a.get("cerca") or "").strip(), str(a.get("testo") or "").strip()
    nome, testo = _testo(stato, a)
    if not testo or not cerca or not nuovo or "\n" in nuovo or "|" in nuovo or cambia_parole._liscio(cerca) == cambia_parole._liscio(nuovo):
        return a, "", ""
    cambi = (stato.get("righe_cambiate") or {}).get(nome) or []

    def adesso(t: str) -> str:
        for prima, dopo in cambi:
            t = t.replace(prima, dopo)
        return t
    visto = stato.get("ora_da_cambiare")
    if visto and visto[2] and _corto(visto[0]) == nome and _punti(visto[2], cerca) and visto[2] in testo:   # la riga dell'agenda, gia' trovata (ora_nella_riga.py)
        sue, forse = [visto[2]], []
    else:
        sue, forse = righe(testo, cerca, nuovo, chiesto, nome.rpartition(".")[0])
    di_adesso = adesso(testo)
    quante, erano = len({r.strip() for r in di_adesso.split("\n") if _punti(r, cerca)}), sue
    sue = [r for r in map(adesso, sue) if _punti(r, cerca)]
    if erano and not sue and quante:
        return a, "", ("E' gia' a posto: " + "; ".join(f"«{adesso(r)[:160]}»" for r in erano[:6]) + f". «{cerca[:60]}» c'e' ancora in {'un’altra riga' if quante == 1 else f'altre {quante} righe'}, "
                       "ma l'utente non ne ha parlato: resta com'era.")
    if forse and (chiave := (nome, liscio(cerca), liscio(nuovo))) not in stato.setdefault("righe_chieste", set()):
        stato["righe_chieste"].add(chiave)
        return a, "", (f"NON CAMBIATO: «{cerca[:60]}» c'e' in {quante} righe, e cosi' cambierebbero tutte. L'utente puo' parlare di: " + "; ".join(f"«{r[:160]}»" for r in forse)
                       + ". Ripeti una volta per ogni riga da cambiare: in «cerca» la riga intera, scritta uguale, in «testo» la stessa riga con la parte nuova.")
    if not sue or quante <= len(sue) or any(di_adesso.count(r) > 1 for r in sue):
        return a, "", ""
    tabella = all(" | " in r for r in sue)
    if tabella and vecchio or len(sue) > 1 and not (tabella and nome.endswith((".docx", ".docm", ".odt", ".pptx"))):
        return a, "", (f"NON CAMBIATO: «{cerca[:60]}» c'e' in {quante} righe, e l'utente parla solo di " + "; ".join(f"«{r[:160]}»" for r in sue[:8]) + ". "
                       + ("Con la versione di Jack che c'e' su quel computer una casella sola non si puo' cambiare: dillo all'utente, basta aggiornare Jack." if tabella and vecchio else
                          "Ripeti una volta per ognuna: in «cerca» la riga intera, in «testo» la stessa riga con la parte nuova."))
    nuove = [_nuova(r, cerca, nuovo) for r in sue]
    resto = quante - len(sue)
    detto = (f" (Solo li': «{cerca[:60]}» c'e' anche in {'un’altra riga, rimasta' if resto == 1 else f'altre {resto} righe, rimaste'} com'era{'' if resto == 1 else 'no'}, perche' l'utente ha parlato di "
             + ("questa" if len(sue) == 1 else "queste") + ".)")
    return {**a, "cerca": "\n".join(sue), "testo": "\n".join(nuove)}, detto, ""


def segna(stato: dict, azione: str, a: dict, esito: dict) -> None:
    """Dopo il cambio: com'e' adesso quella riga, per il prossimo cambio nello stesso documento."""
    if azione != "cambia_testo" or not int(esito.get("quanti") or 0) or not (nome := _testo(stato, a)[0]):
        return
    prima, dopo = str(a.get("cerca") or "").split("\n"), str(a.get("testo") or "").split("\n")
    if len(prima) == len(dopo):
        stato.setdefault("righe_cambiate", {}).setdefault(nome, []).extend((p.strip(), d.strip()) for p, d in zip(prima, dopo) if p.strip())
