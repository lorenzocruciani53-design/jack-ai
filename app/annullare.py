"""«Annulla» disfa l'ultima cosa riuscita, non l'ultimo tentativo andato male (25/12/2026).

L'AI aveva aggiunto sei righe a un foglio; poi una crea_cartella senza nome non e' riuscita, e ha chiamato «annulla» («annullo l'errore del tentativo di crea_cartella»). Cosi' ha disfatto le sei
righe, che andavano bene, e nella risposta le ha dette fatte.
- a_sproposito: l'utente non l'ha chiesto, e l'ultima cosa provata non e' riuscita (o in questa richiesta non e' cambiato ancora niente): non si disfa niente, e si dice qual e' l'ultima cosa fatta;
- disfatto: dopo un «annulla» riuscito, quello che e' tornato com'era non conta piu' fra le cose fatte: ne' per i controlli, ne' per il quaderno, ne' per le ricevute sotto la risposta.
Se l'ha chiesto lui («rimettili com'erano»), «annulla» e' il lavoro da fare, e si fa come sempre. Solo regole."""
from __future__ import annotations

import re

from . import controllo_finale, estranei

_I = re.IGNORECASE
_INDIETRO = re.compile(
    r"\bannull(?:a|are|i|iamo|al[aoie]|arl[aoie]|ami|armi)\b|\bdisf(?:ai|are|a|al[aoie]|arl[aoie])\b|\bindietro\b|\bcom['’]?\s?er(?:a|ano)\b|\bcome\s{1,3}(?:prima|stava|stavano|all'inizio)\b|\b(?:rimett|ripristin)\w*|"
    r"\briport\w*\s{1,3}(?:[\w'’]{1,15}\s{1,3}){0,5}(?:al (?:suo|loro) posto|dov['’]?\s?er|allo stato|nella cartella di prima)|"
    r"\bundo\b|\brevert\b|\brestore\b|\broll\s?back\b|\b(?:put|change|move|bring|take|set)\s{1,3}(?:[\w'’]{1,15}\s{1,3}){0,5}back\b|\bback to (?:how|what|where|the way|normal)\b|\b(?:as|like) (?:it|they) (?:was|were)\b|"
    r"r[üu]ckg[äa]ngig|\bzur[üu]ck\b|\bwie vorher\b|\bannule[rz]?\b|\bremets\b|\bcomme avant\b|\bdeshac\w*|\bdeshaz\b|\bcomo (?:antes|estaba)|\bdesfa[zç]\w*|\bcomo estava", _I)
# «Togli l'ultima modifica», «cancella quello che hai appena scritto», «Ctrl+Z»: e' «annulla» detto in un altro modo (non «cancella l'ultima riga»: quello e' un lavoro nel foglio).
_L_ULTIMA = re.compile(
    r"\b(?:togl|lev|cancell|elimin|remov|delet|cancel|drop|take|enl[eè]v|supprim|borr|quit|mach|nimm|l[öo]sch)\w{0,6}\s{1,3}(?:[\w'’]{1,15}\s{1,3}){0,4}"
    r"(?:(?:l['’])?ultim[aoei]s?\s{1,3}(?:modific|cambi|cos[ae]\b|mess[ae]\b|aggiunt|operazion|azion|spostament)|hai\s{1,3}(?:appena\s{1,3})?(?:fatto|cambiato|aggiunto|messo|scritto|spostato|creato)\b|"
    r"last\s{1,3}(?:change|edit|move|thing|action|addition)|you\s{1,3}(?:just\s{1,3})?(?:did|changed|added|moved|wrote|made)\b|derni[eè]re\s{1,3}(?:modif|chose|action)|[úu]ltim[ao]\s{1,3}(?:cambio|modificaci|acci)|letzten?\s{1,3}(?:[äa]nderung|aktion))|"
    r"\bctrl\s?[+-]?\s?z\b|\btorn\w{1,4}\s{1,3}(?:alla|allo)\s{1,3}(?:versione|stato|situazione)\b|\bback\s{1,3}to\s{1,3}the\s{1,3}(?:previous|old|original)\b", _I)
# Jack parla 49 lingue: chi lo chiede in una di queste non si sente dire che non l'ha chiesto.
_ALTRE_LINGUE = re.compile(r"\banul(?:eaz|ez|a[țt]i|uj|o\b)|\bcofn|\bprzywr[óo]|\bongedaan|\bterug|отмен|верни|скасу|поверн|върн|врати|поништи|\bgeri\s?al|تراجع|ألغ|برگرد|撤[销銷]|恢[复復]|还原|還原|元に戻|取り消|되돌|취소|"
                           r"\b[åa]ngra|\bfortryd|\bangre\b|\bkumoa|\bzp[ěe]t|\bvr[áa][ťt]|\bvissza|αναίρεσ|επαναφ|ακύρωσ|\bzhb[ëe]|वापस|पूर्ववत|בטל|החזר|\bho[àa]n t[áa]c|\bbatalkan|\bkembalikan|\bponi[sš]ti|\bvrati|\brazveljavi|เลิกทำ", _I)
# Si lamenta, o parla di com'era prima: quando in questa richiesta non e' ancora cambiato niente puo' voler dire «torna indietro» anche con altre parole.
_PROTESTA = re.compile(r"\bsbagliat\w*|\berror[ei]\b|\bnon\s{1,3}(?:dovevi|volevo|vogliamo|voglio|era|erano|[eè]|cos[iì]|andava|andavano|quell|quest|ti avevo|te l)|^\W*no\b|\bprima\b|\bdov['’]?\s?er|\bvecchi\w?\b|\boriginal\w*|\bdi nuovo\b|\brecuper\w*|\bperch[eé] hai\b|\briport\w*|"
                       r"\bcambiato\s{1,3}idea\b|\bripens(?:ato|andoci)\b|\bcome\s{1,3}non\s{1,3}detto\b|\bprecedent[ei]\b|\bchanged\s{1,3}my\s{1,3}mind\b|\bnever\s?mind\b|\bwrong\b|\bmistake|\bbefore\b|\bold\b|\bprevious|\bagain\b|\bshouldn['’]?t\b|\bnot what\b|\bfalsch|\bfehler|\bvorher|\berreur|\bavant\b|\bantes\b|\berrad|\bequivoc", _I)
_CAMBIANO = {"sposta", "copia", "rinomina", "cestina", "scrivi", "cambia_testo", "sposta_righe", "crea_cartella", "foglio", "converti", "unisci", "dividi", "comprimi", "estrai"}
_AZIONE = re.compile(r'"(?:azione|che)"\s*:\s*"(\w+)"')


def l_ha_chiesto(stato: dict) -> bool:
    c = str(estranei.intera(stato) or "")[:6000]
    return bool(_INDIETRO.search(c) or _L_ULTIMA.search(c) or _ALTRE_LINGUE.search(c))


def _azione(fatto: tuple) -> str:
    m = _AZIONE.search(fatto[1])
    return "foglio" if fatto[0] == "pc_foglio" else "scrivi" if fatto[0] == "crea_file" else m[1] if m else ""


def _mosse(stato: dict, dove: str = "fatti_pc") -> list[tuple]:
    """Quello che ha provato a cambiare nei file, riuscito o no. Gli «annulla» non contano: quelli riusciti hanno gia' tolto quello che hanno disfatto."""
    return [f for f in stato.get(dove) or () if f[0] in ("pc_file_cambia", "crea_file") or f[0] == "pc_foglio" and _AZIONE.search(f[1]) and '"guarda"' not in f[1] if _azione(f) != "annulla"]


def _detto(fatto: tuple, n: int = 170) -> str:
    """Le parole del computer, senza il suo nome davanti."""
    testo = " ".join(re.sub(r"^[^:\n]{1,40}: ", "", fatto[2], count=1).split())
    return (testo if len(testo) <= n else testo[:n - 1] + "…").replace("«", "'").replace("»", "'")


def a_sproposito(stato: dict, azione: str) -> str:
    """Un «annulla» che disferebbe il lavoro buono. "" = si annulla."""
    if azione != "annulla" or l_ha_chiesto(stato):
        return ""
    ultimo = next(iter([f for f in stato.get("fatti_pc") or () if f[0] in ("pc_file_cambia", "pc_foglio", "crea_file")][-1:]), None)
    if ultimo and "NON ancora com'era" in ultimo[2][:80]:   # a meta': va ripetuto
        return ""
    mosse = _mosse(stato)
    if mosse and controllo_finale._ha_cambiato(*mosse[-1]):   # l'ultima cosa e' riuscita, e ci ripensa: disfa quella
        return ""
    if not mosse and _CAMBIANO & set(stato.get("fatto_ai_file") or ()):   # qualcosa ha cambiato, e che cosa ha provato dopo non si sa
        return ""
    fatta = next((f for f in reversed([*_mosse(stato, "fatti_prima"), *mosse]) if controllo_finale._ha_cambiato(*f)), None)
    if not mosse and not fatta and _PROTESTA.search(str(estranei.intera(stato) or "")[:6000]):
        return ""
    if not mosse:
        return ("NON FATTO: non c'e' niente da annullare. Adesso non hai ancora cambiato niente, e «annulla» disferebbe un lavoro di prima, che l'utente non ha chiesto di toccare"
                + (f": «{_detto(fatta)}»" if fatta else "") + ". Vai avanti con quello che ha chiesto.")
    return (f"NON FATTO: non c'e' niente da annullare. L'ultima cosa che hai provato ({_azione(mosse[-1]) or 'quella di prima'}) non e' riuscita, quindi non ha cambiato niente: il PC ha risposto «{_detto(mosse[-1])}». "
            + (f"«Annulla» disferebbe invece l'ultima cosa fatta davvero, che va bene e resta: «{_detto(fatta)}». " if fatta else "Prima non avevi cambiato altro. ")
            + "Se quella non riuscita serve, rifai la stessa chiamata coi dati giusti; se non serve, rispondi all'utente.")


def _parole(testo: str) -> set[str]:
    return {p for p in re.findall(r"[\w.-]{4,}", testo.lower()) if p not in ("tornato", "com", "file", "rimessi", "desktop", "documenti", "download")}


def disfatto(stato: dict, azione: str, argomenti: dict, esito: dict) -> str:
    """Dopo un «annulla» riuscito: la cosa che e' tornata com'era si toglie da quelle fatte. Torna quello che deve sapere l'AI quando l'idea e' stata sua; "" = resta il testo del computer."""
    testo = str(esito.get("testo") or "")
    if azione != "annulla" or testo.startswith("NON ancora") or not (int(esito.get("quanti") or 0) or testo.startswith("Tornato")):
        return ""
    buoni, sue = [f for f in _mosse(stato) if controllo_finale._ha_cambiato(*f) and not (_azione(f) == "stampa" and "pdf" not in f[1].lower())], _parole(testo)
    via = next((f for f in reversed(buoni) if _parole(f"{f[1]} {f[2][:600]}") & sue), buoni[-1] if buoni else None)
    chiesto, fatti = l_ha_chiesto(stato), stato.get("fatti_pc") or []
    if not via and (via := next((f for f in reversed(_mosse(stato, "fatti_prima")) if controllo_finale._ha_cambiato(*f) and _parole(f"{f[1]} {f[2][:600]}") & sue), None)):   # l'aveva fatta in una tappa di prima
        fatti = stato["fatti_prima"]
    if via:
        fatti.pop(next(i for i in range(len(fatti) - 1, -1, -1) if fatti[i] is via))
        che = _azione(via)
        if che not in {_azione(f) for f in buoni if f is not via}:
            (stato.get("fatto_ai_file") or set()).discard(che)
        from . import fine_lavoro
        if che in fine_lavoro._CI_METTONO and stato.get("messi_in"):
            stato["messi_in"].pop()
        if che == "cambia_testo" and stato.get("parole_cambiate"):
            stato["parole_cambiate"].pop()
        passi = getattr(stato.get("quaderno"), "passi", None) or []
        for i in range(len(passi) - 1, -1, -1):
            if passi[i][1] and passi[i][0].startswith(via[0] + "(") and (via[0] != "pc_file_cambia" or che in passi[i][0]):
                passi[i] = (passi[i][0], False, "poi annullato: non c'e' piu'")
                break
        for nome, dove in list((stato.get("messi_sul_pc") or {}).items()):
            if re.split(r"[\\/]", str(dove))[-1].lower() in testo.lower():
                stato["messi_sul_pc"].pop(nome)
    if chiesto:
        return ""
    (stato.get("fatto_ai_file") or set()).discard("annulla")
    if via and stato.get("ricevute"):   # quella sotto la risposta: non e' successo piu' niente
        i = next((i for i in range(len(stato["ricevute"]) - 1, -1, -1) if _parole(stato["ricevute"][i]["testo"]) & _parole(f"{testo} {via[2][:600]}")), None)
        if i is not None:
            stato["ricevute"].pop(i)
    if str(argomenti.get("azione") or "").strip().lower() != "annulla":   # l'ha deciso l'app: un cambio al contrario
        return ""
    return (f"Niente di fatto: con «annulla» hai disfatto l'ultima cosa che avevi fatto, e adesso non c'e' piu'. {testo} Se l'utente l'aveva chiesta rifalla subito, giusta; se no vai avanti. "
            "Nella risposta non dire che e' fatta.")
