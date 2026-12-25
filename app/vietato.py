"""«Segna la riconsegna, ma la sua scheda cliente non cancellarla»: il programma ha chiesto «Vuoi cancellare anche la scheda cliente?», e Jack ha premuto «Yes» (25/12/2026).

Nella spiegazione aveva scritto «Scegliere No per non cancellare la scheda»: il dito e' andato sull'altro pulsante, e nella risposta la scheda c'era ancora. Qui si guarda, prima di premere:
- una domanda, o un pulsante, che fa proprio quello che l'utente ha detto di non fare: non si preme mai, nemmeno se l'AI insiste;
- «scelgo No» e il numero di «Si'» (o il contrario): si dice qual e' il numero giusto;
- una spunta che c'era gia', di cui l'utente non ha parlato, tolta insieme alle altre («Senza frutta secca», quando parlava di uova e latte);
- la spunta appena messa bene e subito tolta, perche' l'AI rifa' il gesto da capo.
Solo regole, niente AI. Sta sul server: vale per ogni computer, per i siti e per i programmi."""
from __future__ import annotations

import re

from . import elenco_visto, pc_pagina
from .quale_riga import liscio

_CLICCA = ("pc_clicca_elemento", "pc_browser_clicca")
SI = re.compile(r"(?i)^\W*(?:s[iì]|yes|ok|okay|ja|oui|sim|conferm\w*|confirm\w*|best[aä]tig\w*|proced\w*|continu\w*|weiter|avanti|accett\w*|accept)\b")
NO = re.compile(r"(?i)^\W*(?:no|nein|non(?! (?:ora|adesso))|n[aã]o|annulla\w*|cancel|abbrechen|annuler|cancelar)\b")
# i modi di dire la stessa azione, nella richiesta e nella finestra
_FARE = tuple(re.compile(rf"\b(?:{p})\w*") for p in (
    "cancell(?!at[oaie] (?:da|per) )|elimin|rimuov|rimoss|togli(?!att)|tolg|butt[aio]|cestin|delet|remov|eras|discard|losch|entfern|supprim|effac|retir|borr|apag|exclu",
    "sovrascriv|sostitu|rimpiazz|overwrit|replac|ersetz|uberschreib|remplac|ecras|sobrescrib|reemplaz|substitu",
    "mand|invi|sped(?:is|ir)|inoltr|pubblic|condivid|avvis|notific|send|sent\\b|forward|publish|share|notify|schick|sende|envoy|envi|compart",
    "chiud|chius|spegn|termin|clos|quit|shut|schliess|ferm(?:er|ez)|cerr|fech",
    "stamp|print|druck|imprim",
    "pag(?:a|h|o|are|amento)\\b|acquist|compr|ordin(?:a|are|e|ar)|pay|buy|purchas|order|bezahl|kauf|achet|pay",
    "prenot|riserv|book|reserv|buch",
    "spost|trasfer|mov|verschieb|deplac",
    "archivi|archiv",
    "disattiv|disabilit|sospend|disable|deactivat|suspend",
    "salv|save|speicher|enregistr|guard(?:a|ar|e)\\b",
    "scaric|install|download|telecharg|descarg|baix",
    "modific|cambi|tocc|aggiorn|chang|edit|modif|updat|touch|ander|bearbeit",
))
_NEGA = r"(?:non|senza|mai|nemmeno|neanche|don't|do not|dont|never|without|nicht|ohne|kein\w{0,2}|ne|sans|sin|nao|sem)"
_FRA = (r"(?:\s{1,3}(?:me|te|gli|le|la|lo|li|ne|ci|mi|ti|si|vi|glielo|gliela|voglio|vorrei|devi|deve|devono|dovete|puoi|serve|bisogna|che|far|fare|farla|farlo|venga|vengano|va|vanno|sia|siano|essere|assolutamente|per|favore|il|la|i|"
        r"to|have|want|you|the|be|must|should)){0,4}")
_VUOTE = frozenset("""il lo la gli le un uno una di del dello della dei degli delle da dal dalla dai in nel nella nei nelle su sul sulla sui con per tra fra che chi non anche come piu ed ma se al alla ai alle allo
    suo sua suoi sue mio mia miei mie tuo tua tuoi tue nostro nostra loro questo questa questi queste quello quella quelli quelle mai senza nemmeno neanche invece pero poi ancora tanto cosi subito adesso ora prima dopo tutto tutta tutti tutte
    niente nulla altro altra altri altre mi ti ci vi si ne me te assolutamente per favore grazie jack devi deve voglio vorrei serve bisogna fare farlo farla puoi potresti solo soltanto
    the and but not don do dont this that these those his her their its your our any all please ever never without with for from into onto also still just only""".split())
_PRONOME = re.compile(r"(?:l[oaie]|mel[oaie]|gliel[oaie])$")
_ARTICOLO = r"(?:il|lo|la|i|gli|le|l'|un|uno|una|un'|the|an?|suo|sua|suoi|sue|mio|mia|miei|mie|tuo|tua|tuoi|tue|quest[oaie]|quell[oaie]|del|dello|della|dei|degli|delle|al|alla|her|his|their|my|your)"
_FINISCE = re.compile(r"\b(?:e|ed|o|ma|pero|che|perche|se|quando|finche|poi|and|but|or|because|if|until)\b")   # dopo comincia un'altra cosa
_NIENTE = re.compile(r"\b(?:niente|nulla|nessun\w*|alcun\w*|nothing|anything|any)\b")
_TIENE = re.compile(r"\b(?:lasci(?:a|ala|alo|ali|ale|are|amo)|tien(?:i|ila|ilo|ili|ile)|tener(?:e|la|lo|li|le)|conserv\w*|manten\w*|mantien\w*|keep)\b")   # «la scheda lasciala»: non si cancella
_UNA_COSA_SOLA = frozenset(range(1, len(_FARE)))   # «non mandarla»: la cosa e' quella che ha davanti. Per cancellare invece deve dire che cosa
_DOMANDA = re.compile(r"[^.!?\n]{4,300}\?")


def _radice(p: str) -> str:
    return p[:5] if len(p) > 5 else p[:-1] if len(p) > 4 else p


def _cose(frase: str) -> set[str]:
    """Le parole che dicono di che cosa si parla: «ma la sua scheda cliente non cancellarla» -> {sched, clien}."""
    return {_radice(p) for p in re.findall(r"[a-z0-9]{3,}", frase) if p not in _VUOTE and not any(f.match(p) for f in _FARE)}


def _ultima(frase: str) -> set[str]:
    """L'ultima cosa nominata: «Segna la riconsegna e lascia la scheda del cliente» -> {sched, clien}."""
    inizio = [m.end() for m in re.finditer(rf"\b{_ARTICOLO}(?<!')\b|\b{_ARTICOLO}(?<=')", frase) if not re.match(r"(?:de[il]|del\w*|al|alla)$", m[0])]
    return next((c for k in reversed(inizio) if (c := _cose(frase[k:]))), set()) or _cose(frase)


def divieti(testo) -> list[tuple[int, set[str], str]]:
    """[(quale azione, di che cosa, com'e' detto)]: tutto quello che ha detto di non fare. Di che cosa: {"*"} = di qualunque cosa."""
    fuori, prima = [], ""
    for frase in re.split(r"[.;:!?\n]+|,|(?i:\b(?:ma|però|pero|but|aber|mais)\b)", str(testo or "")[:6000]):
        t = " ".join(liscio(frase).replace("’", "'").split())
        for i, f in enumerate(_FARE):
            if not (m := re.search(rf"\b{_NEGA}{_FRA}\s{{1,3}}(?=({f.pattern}))", t)):
                continue
            dopo = _FINISCE.split(t[m.end() + len(m[1]):])[0]
            if _NIENTE.search(dopo):
                di = {"*"}
            elif not (di := set() if _PRONOME.search(m[1]) else _cose(dopo)):   # «la sua scheda non cancellarla»; «c'e' anche la scheda del cliente: non cancellarla»
                di = _cose(_FINISCE.split(t[:m.start()])[-1]) or ({"*"} if i in _UNA_COSA_SOLA else _ultima(prima))
            fuori.append((i, di, " ".join(frase.split())[:140]))
        if (m := _TIENE.search(t)) and not re.search(rf"\b{_NEGA}\s{{1,3}}$", t[:m.start()]) and (di := _cose(_FINISCE.split(t[m.end():])[0]) or _ultima(t[:m.start()])):
            fuori.append((0, di, " ".join(frase.split())[:140]))
        prima = t if t.strip() else prima
    return fuori


def _vietata(testo: str, vietate: list) -> str:
    """Il divieto che quel testo («Vuoi cancellare anche la scheda cliente di Rossi?») fa proprio, con le sue parole. "" = nessuno."""
    t = liscio(testo).replace("’", "'")
    parole = {_radice(p) for p in re.findall(r"[a-z0-9]{3,}", t)}
    for i, di, detto in vietate:
        if di and (di <= parole or di == {"*"}) and _FARE[i].search(t) and not re.search(rf"\b{_NEGA}{_FRA}\s{{1,3}}(?=(?:{_FARE[i].pattern}))", t):
            return detto
    return ""


def _davanti(stato: dict, elenco: dict, web: bool) -> tuple[str, list[str]]:
    """(il titolo della finestra, le scritte che ha): poche, perche' e' una domanda e non una pagina."""
    scritte = [v[1] for v in elenco.values() if v[0] == "testo"]
    if web:
        scritte += [r.strip(" ·") for r in str((stato.get("letti_pc") or [""])[-1]).splitlines() if r.strip().startswith("·")]
    return str((stato.get("titoli_pc") or [""])[-1]), scritte[:80]


_SCEGLIE = r"(?:scegli\w*|scelgo|clicc\w*|prem\w*|rispond\w*|selezion\w*|choos\w*|click\w*|press\w*|select\w*|answer\w*|pick\w*)"
_DICE = re.compile(rf"(?i)\b{_SCEGLIE}\s{{1,3}}(?:(?:su|sul|sulla|di|il|con|pulsante|tasto|bottone|button|on|the|opzione)\s{{1,3}}){{0,3}}[«\"'“]?(?:(?P<no>no|annulla|cancel|nein)|(?P<si>s[iì]|yes))(?![\w'’])")


def _il_contrario(stato: dict, a: dict, elenco: dict, numero: int, suo: str) -> str:
    """«Scegliere No per non cancellare», e il numero e' quello di «Yes». "" = fa quello che dice."""
    m = _DICE.search(str(a.get("spiegazione") or a.get("perche") or ""))
    if not m or not (SI if m["no"] else NO).match(suo):
        return ""
    giusto = next((n for n, v in elenco.items() if v[0] in ("pulsante", "link") and (NO if m["no"] else SI).match(v[1])), 0)
    if not giusto or giusto == numero:
        return ""
    return f"NON PREMUTO: nella spiegazione scegli «{m['no'] or m['si']}», e il numero {numero} e' «{suo[:40]}». Quello giusto e' il numero {giusto}, «{elenco[giusto][1][:40]}»: premi quello."


_IL_RESTO = re.compile(r"\b(?:il resto|tutto il resto|le altre cose|gli altri|le altre|altro)\b[^.!?\n]{0,30}\b(?:va bene|resta|rest[ai]no|rimane|riman\w+|lasci\w+|non (?:tocc|cambi|modific)\w+|com'?e|uguale)|\bnon (?:tocc|cambi|modific)\w* (?:altro|il resto|nient'altro)|"
                       r"\blascia\w* (?:tutto )?(?:il resto|stare il resto|com'?e)|\bsolo (?:quell[oaie]|quest[oaie])\b|\b(?:everything else|the rest|nothing else)\b|\bleave the rest\b")


def _mai_nominata(stato: dict, nome: str, a: dict, elenco: dict, numero: int, suo: str, detto: str) -> str:
    """Una spunta che c'era gia', e che sta per togliere senza che l'utente ne abbia parlato. "" = l'ha detta, o non era cosi'."""
    if elenco[numero][0] != "casella" or elenco[numero][2] not in ("spuntata",) or not re.search(r"[^\W\d_]{4,}", suo):
        return ""
    parole = [_radice(p) for p in re.findall(r"[a-z]{4,}", liscio(suo)) if p not in _VUOTE]
    altre = [{_radice(p) for p in re.findall(r"[a-z]{4,}", liscio(v[1]))} for n, v in elenco.items() if n != numero and v[0] == "casella"]
    sue = [p for p in parole if not any(p in x for x in altre)] or parole   # «Senza» sta in tutte: conta «frutta secca»
    if not sue or any(re.search(rf"\b{re.escape(p)}", detto) for p in sue) or re.search(r"\b(?:tutt[eio]|nessun\w|all|none|every\w*)\b", detto) and not _IL_RESTO.search(detto):
        return ""
    messe = stato.get("spunte_mie") or set()
    if (pc_pagina.piano(suo)) in messe:   # l'ha messa lui poco fa
        return ""
    if len([v for v in elenco.values() if v[0] == "casella"]) < 2:
        return ""
    return f"NON CAMBIATA: «{suo[:60]}» era gia' spuntata, e l'utente non ne ha parlato: lasciala com'e' e vai avanti col resto" + (" (ha detto che il resto va bene cosi')." if _IL_RESTO.search(detto) else ".")


def segna(stato: dict, nome: str, a: dict, esito: str) -> None:
    """Le spunte messe o tolte da Jack in questa richiesta."""
    if nome not in _CLICCA or str(esito or "").startswith(("Errore", "NON ", "FERMATO", "PAUSA")):
        return
    for m in re.finditer(r"«([^«»\n]{2,120})» (?:adesso|ora) e' (non spuntata|spuntata)", str(esito or "")[:20_000]):   # «adesso» nei programmi, «ora» nelle pagine
        chi = pc_pagina.piano(m[1])
        (stato.setdefault("spunte_mie", set()).add if m[2] == "spuntata" else stato.setdefault("spunte_tolte", set()).add)(chi)


def _rimessa(stato: dict, elenco: dict, numero: int, suo: str, detto: str) -> str:
    """Ha tolto «Finocchi» come voleva l'utente, e il gesto dopo la rimette (o il contrario): di solito e' lo stesso gesto rifatto da capo. "" = va bene."""
    if elenco[numero][0] != "casella":
        return ""
    chi, com_e = pc_pagina.piano(suo), elenco[numero][2]
    tolta, messa = chi in (stato.get("spunte_tolte") or ()) and com_e.startswith("non "), chi in (stato.get("spunte_mie") or ()) and com_e == "spuntata"
    if not (tolta or messa) or not any(re.search(rf"\b{re.escape(_radice(p))}", detto) for p in re.findall(r"[a-z]{4,}", liscio(suo)) if p not in _VUOTE):
        return ""
    return f"NON CAMBIATA: «{suo[:60]}» l'hai gia' {'tolta' if tolta else 'spuntata'} tu poco fa, e cliccarla ancora la rimette com'era. E' a posto: vai avanti col gesto dopo. Se manca solo salvare, premi il pulsante che salva."


def fermo(stato: dict, nome: str, a: dict, chiesto, tutto=None) -> str:
    """Il motivo per non premere, o ""."""
    if nome not in _CLICCA or not isinstance(a, dict) or not isinstance(chiesto, str) or a.get("testo"):
        return ""
    tutto = tutto if isinstance(tutto, str) and tutto.strip() else chiesto
    elenco = elenco_visto._elenco(stato, nome, a) or {}
    numero, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, False) if elenco else (0, "", "", "")
    if not numero:
        return ""
    no = ""
    if tipo in ("pulsante", "link", "voce di menu"):
        if vietate := divieti(tutto):
            titolo, scritte = _davanti(stato, elenco, nome.startswith("pc_browser"))
            if SI.match(suo):
                chiede = next((d.strip() for s in scritte for d in _DOMANDA.findall(s) if _vietata(d, vietate)), "")
                if chiede:
                    no = next((n for n, v in elenco.items() if v[0] in ("pulsante", "link") and NO.match(v[1])), 0)
                    return (f"NON PREMUTO: qui chiede «{chiede[:160]}», e l'utente ha detto «{_vietata(chiede, vietate)}». "
                            + (f"Premi «{elenco[no][1][:30]}», il numero {no}." if no else "Chiudi questa finestra senza accettare."))
            elif not NO.match(suo) and len(suo) <= 80:
                gruppo = next((g[1] for m in elenco_visto._RIGA.finditer(str((stato.get("letti_pc") or [""])[-1])[-60_000:]) if int(m[1]) == numero and (g := re.search(r" \(di: ([^()\n]{1,200})", m[3]))), "")
                if any(f.match(liscio(suo)) for f in _FARE) and (detto := _vietata(f"{suo} {gruppo}", vietate)):
                    no = f"NON PREMUTO: «{suo[:60]}»{f' di «{gruppo[:60]}»' if gruppo else ''} fa proprio quello che l'utente ha detto di non fare: «{detto}». Lascialo stare e vai avanti col resto."
                    if tipo != "link":   # un link puo' portare solo a una pagina da leggere: li' lo si dice una volta
                        return no
        no = no or _il_contrario(stato, a, elenco, numero, suo)
    else:
        detto = liscio(tutto[:8000]).replace("’", "'")
        no = _mai_nominata(stato, nome, a, elenco, numero, suo, detto)
        if no and _IL_RESTO.search(detto):
            return no
        no = no or _rimessa(stato, elenco, numero, suo, detto)
    if not no:
        return ""
    gia = stato.setdefault("vietato_detto", set())
    if no in gia:
        return ""
    gia.add(no)
    return no
