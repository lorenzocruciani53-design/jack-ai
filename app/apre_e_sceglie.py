"""«Clicca il menu Capo», e nella spiegazione: «Scegli Camicia dal menu Capo» (26/12/2026).

Provando Jack con un'AI vera: cinque capi da registrare nel programma di una lavanderia. L'AI apriva il menu a tendina, lo diceva nella spiegazione, e il gesto dopo scriveva gia' in un altro campo: «Capo» restava
vuoto, il programma rifiutava, e dopo 78 domande non c'era registrato niente. Che cosa vuole e' scritto li': la voce la sceglie l'app, con lo stesso gesto.
- strada(): (lo strumento, i suoi dati) come li intendeva. Quattro casi, tutti con l'elenco che ha davanti:
  - il clic su un menu a tendina, con la voce detta nella spiegazione («Scegliere il treno della mattina di Pasquetta»);
  - «3 camicie» scritto in un menu dove c'e' «Camicia»;
  - «a secco» scritto in «Trattamento», che non e' un campo: e' il titolo di tre scelte, e una si chiama cosi';
  - «menu a tendina Capo», col tipo davanti e senza i due punti.
Se le voci dette sono due, o non e' chiaro, resta tutto com'e'.
- altra(): la voce che sta scegliendo non e' quella che dicono le parole dell'utente («quello del pomeriggio»): una fermata sola, con la chiamata giusta.
Solo regole, niente AI; sta sul server."""
from __future__ import annotations

import json
import re

from . import elenco_visto, estranei, pc_pagina

_TIPO_DAVANTI = re.compile(r"(?i)^\s*(menu a tendina|campo di testo|area di testo|casella|scelta|pulsante|link|scheda|voce di elenco|voce di menu)\s+(?=\S)")
# «Apro il menu per vedere le voci»: guarda, e non sceglie
_GUARDA = re.compile(r"\b(?:ved(?:ere|o|iamo)|guard\w+|controll\w+|verific\w+|legg\w+|quali|che cosa c'e|cosa c'e|elenco delle|see|look|check|view|which|list|read|sehen|pruf\w+|schauen|voir|verifi\w+|lire|ver|comprob\w+|leer)\b")
_SCEGLIE = re.compile(r"\b(?:scegl\w+|scelg\w+|selezion\w+|mett\w+|impost\w+|prend\w+|cambi\w+|select\w*|choos\w+|chose|pick\w*|set|change\w*|wahl\w*|auswahl\w*|choisi\w*|selection\w*|elig\w+|elegir|escoger|seleccion\w+|escolh\w+)\b")
_DI_TUTTI = frozenset("menu tendina voce campo dal dalla del della dello delle degli nel nella per con che non una uno alla allo sul sulla scegli scegliere scelgo seleziono seleziona selezionare metto from the for with select choose option dropdown list".split())
_CON_UN_NUMERO = re.compile(r"\s*\d{1,3}\s?(?:x|per)?\s+(?=[^\W\d_]{3})")


def _pari(t) -> str:
    return re.sub(r"([a-z])\1", r"\1", pc_pagina.piano(t))


def _radice(p: str) -> str:
    """«camicie» e «camicia», «giacche» e «giacca», «shirts» e «shirt»."""
    p = pc_pagina.piano(p)
    p = re.sub(r"(?<=[cg])h(?=[ei]$)", "", p)
    return re.sub(r"(?:[aeio]{1,2}|s)$", "", p) if len(p) > 4 else p


def _un_nome(stato: dict, testo: str) -> bool:
    """«Rossi» non e' il plurale di «Rosso»: con la maiuscola, e mai visto scritto minuscolo, e' un nome."""
    if not testo[:1].isupper():
        return False
    visto = " ".join([str(estranei.intera(stato) or ""), *(str(t)[:20_000] for t in list((stato.get("documenti_letti") or {}).values())[-6:])])
    return not re.search(rf"(?<!\w){re.escape(testo.lower())}(?!\w)", visto)


def _con_le_doppie(stato: dict, testo: str, voci: list[str]) -> list[str]:
    """«Camiccia» e' «Camicia»: una doppia di troppo, o una di meno. Se pero' l'utente l'ha scritto proprio cosi' puo' essere un nome, e resta."""
    piatto = lambda t: re.sub(r"([^\W\d_])\1+", r"\1", pc_pagina.piano(t))  # noqa: E731
    if len(piatto(testo)) < 5 or pc_pagina.piano(testo) in pc_pagina.piano(estranei.intera(stato) or ""):
        return []
    return [v for v in dict.fromkeys(voci) if v and piatto(v) == piatto(testo)]


# «l'utente non ha la Carta», «dopo la Camicia di Wanda»: nominata, ma non e' quella che sceglie; e «l'ora per la visita del 12 gennaio» non e' «12» (26/12/2026)
_NON_QUELLA = re.compile(r"(?<!\w)(?:non|senza|dopo|prima|tranne|eccetto|invece|posto|not|without|after|before|except|instead|nicht|ohne|nach|statt|sans|apres|avant|sin|despues|sem|depois)(?!\w)[^,.;:]{0,24}$")
_UN_MESE = r"(?! ?(?:di |de |of )?(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic|jan|may|jun|jul|aug|sep|oct|okt|dec|dez|ene|abr|dici)[a-z]{0,7}(?!\w))"


_NON_VA = r"(?! (?:non|not|isn't|doesn't|is not|does not|nicht|passt nicht|ne|no|nao) )"
_DELLE_ORE = re.compile(r"(?<!\w)(?:ore|alle|dalle|h|at|um) $")
_CHIEDE_L_ORA = re.compile(r"(?<!\w)(?:or[ae]|orari\w?|turn[oi]|fasci[ae]|time|hour|slot|uhrzeit|stunde|heure|hora|horario)(?!\w)")


def _una_voce(testo: str, voci: list[str], menu: str = "") -> str:
    """La voce scritta uguale li' dentro, tutta intera; quella piu' lunga vince («Camicia da notte» su «Camicia»). «Il giorno per le ore 11» non e' il giorno 11, e «la 44 non va bene» non e' la 44."""
    t, ore = pc_pagina.piano(testo), bool(_CHIEDE_L_ORA.search(pc_pagina.piano(menu)))
    trovate = [v for v in voci if len(p := pc_pagina.piano(v)) > 1 and any(not _NON_QUELLA.search(t[:m.start()]) and (ore or not p.isdigit() or not _DELLE_ORE.search(t[:m.start()]))
                                                                             for m in re.finditer(rf"(?<![\w.,:/]){re.escape(p)}(?![\w]|[.,:/]\d)" + _NON_VA + (_UN_MESE if p.isdigit() else ""), t))]
    trovate = [v for v in trovate if not any(v != x and pc_pagina.piano(v) in pc_pagina.piano(x) for x in trovate)]
    return trovate[0] if len(trovate) == 1 else "" if not trovate else "?"


def _la_piu_detta(testo: str, voci: list[str]) -> str:
    """«il treno della matina di pasquetta» fra «lunedì 29 marzo (Pasquetta), mattina, ore 9:10» e «…, pomeriggio, ore 14:40»: quella che ha dentro tutto quello che si dice delle altre, e qualcosa in piu'."""
    dette = {_pari(p) for p in re.findall(r"[^\W\d_]{4,}", pc_pagina.piano(testo))} - _DI_TUTTI
    sue = {v: {_pari(p) for p in re.findall(r"[^\W\d_]{4,}", pc_pagina.piano(v))} & dette for v in voci}
    migliore = max(sue, key=lambda v: len(sue[v]), default="")
    return migliore if migliore and len(sue[migliore]) >= 2 and all(sue[v] < sue[migliore] for v in voci if v != migliore) else ""


def nella_spiegazione(spiegazione, menu: str, adesso: str, voci: list[str]) -> str:
    """La voce che sta per scegliere, "" = non si sa."""
    t = " ".join(str(spiegazione or "").split())[:300]
    if not t or len(voci) < 1 or _GUARDA.search(pc_pagina.piano(t)) and not _SCEGLIE.search(pc_pagina.piano(t)):
        return ""
    tutte = [v for v in dict.fromkeys([*voci, adesso]) if v]
    voce = _una_voce(re.sub(rf"(?i)(?<!\w){re.escape(menu)}(?!\w)", " ", t) if menu and not any(pc_pagina.piano(menu) in pc_pagina.piano(v) for v in tutte) else t, tutte, menu) or _la_piu_detta(t, tutte)
    return "" if voce in ("?", adesso) else voce


def strada(stato: dict, nome: str, a: dict) -> tuple[str, dict]:
    scrive = nome in elenco_visto._CLICCA.values()
    if not scrive and nome not in elenco_visto._CLICCA or not isinstance(a, dict) or a.get("x") or a.get("al_posto_di"):
        return nome, a
    elenco = elenco_visto._elenco(stato, nome, a)
    if not elenco:
        return nome, a
    # In una fila i numeri sono quelli di quando e' cominciata: dopo il primo gesto conta il nome.
    b = {k: v for k, v in a.items() if k != "numero" or not a.get("serie") or not str(a.get("nome") or "").strip()}
    numero, tipo, suo, dentro = elenco_visto._di_chi(elenco, b, scrive)
    if not tipo and (m := _TIPO_DAVANTI.match(str(a.get("nome") or ""))):
        c = {**b, "nome": str(a["nome"])[m.end():]}
        if (trovato := elenco_visto._di_chi(elenco, c, scrive))[1] == m[1].lower():
            numero, tipo, suo, dentro = trovato
            a = {**a, "numero": numero, "nome": suo}
    voci = elenco_visto.scelte(stato, nome, a).get(pc_pagina.piano(suo)) or [] if tipo == "menu a tendina" else []
    if not scrive:
        if tipo == "menu a tendina" and voci and not a.get("testo") and not a.get("voce") and not a.get("doppio") and (voce := nella_spiegazione(a.get("spiegazione"), suo, dentro, voci)):
            return elenco_visto._CLICCA[nome], {**{k: v for k, v in a.items() if k not in ("tasto", "acceso")}, "numero": numero, "nome": suo, "testo": voce}
        return nome, a
    testo = str(a.get("testo") or "").strip()
    if tipo == "menu a tendina" and voci and testo and pc_pagina.piano(testo) not in {pc_pagina.piano(v) for v in [*voci, dentro]}:
        senza = _CON_UN_NUMERO.sub("", testo, count=1)
        if len(giuste := [v for v in dict.fromkeys([*voci, dentro]) if v and _radice(v) == _radice(senza) and not _un_nome(stato, senza)] or _con_le_doppie(stato, senza, [*voci, dentro])) == 1:
            a = {**a, "testo": giuste[0]}
    elif not tipo and testo and str(a.get("nome") or "").strip():
        sue = [n for n, v in elenco.items() if v[0] == "scelta" and pc_pagina.piano(v[1]) == pc_pagina.piano(testo)]
        clicca = next(k for k, v in elenco_visto._CLICCA.items() if v == nome)
        if len(sue) == 1:
            return clicca, {**{k: v for k, v in a.items() if k not in ("testo", "invio", "sostituisci")}, "numero": sue[0], "nome": f"scelta: {elenco[sue[0]][1]}"}
    return nome, a


def altra(stato: dict, nome: str, a: dict, chiesto) -> str:
    """Sta scegliendo «Pasquetta, mattina», e l'utente ha detto «quello del pomeriggio»: una volta sola glielo si dice. "" = va bene, o dalle parole dell'utente non si capisce."""
    if nome not in elenco_visto._CLICCA.values() or not isinstance(a, dict) or not isinstance(chiesto, str) or not (testo := pc_pagina.piano(a.get("testo"))):
        return ""
    numero, tipo, suo, dentro = elenco_visto._di_chi(elenco_visto._elenco(stato, nome, a), a, True)
    voci = [v for v in dict.fromkeys([*(elenco_visto.scelte(stato, nome, a).get(pc_pagina.piano(suo)) or []), dentro]) if v] if tipo == "menu a tendina" else []
    sua = next((v for v in voci if pc_pagina.piano(v) == testo), "")
    giusta = _la_piu_detta(chiesto[:4000], voci) if sua and len(voci) <= 200 else ""
    if not giusta or giusta == sua or (chiave := (pc_pagina.piano(suo), sua)) in stato.setdefault("voci_ridette", set()):
        return ""
    stato["voci_ridette"].add(chiave)
    dette = [p for p in dict.fromkeys(re.findall(r"[^\W\d_]{4,}", giusta)) if _pari(p) in {_pari(x) for x in re.findall(r"[^\W\d_]{4,}", chiesto[:4000])}]
    pronta = json.dumps({**{k: a[k] for k in ("mano",) if a.get(k)}, "numero": numero, "nome": suo, "testo": giusta}, ensure_ascii=False)
    return (f"NON SCRITTO: in «{suo[:40]}» stavi scegliendo «{sua[:80]}», ma l'utente ha detto {', '.join(f'«{p}»' for p in dette[:5])}: e' «{giusta[:80]}». Rifai con {pronta}. "
            f"Se invece e' proprio «{sua[:80]}» (un'altra persona, un'altra riga), ripeti la stessa chiamata: questa volta passa.")
