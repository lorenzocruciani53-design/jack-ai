"""«Per un bambino di 5 anni», e Jack consiglia il kit «da 6 anni»; «che arrivi entro tre giorni», e dice «arriva in tempo» senza averlo letto da nessuna parte (28/12/2026, con un'AI vera).

Quello che l'utente ha chiesto di preciso, davanti a quello che gli si sta per consigliare: l'eta', il prezzo massimo, la consegna, e che ce ne sia ancora («C'e' il concerto di Capodanno, ma e' esaurito», con altri due liberi
nella stessa pagina). Se qualcosa non torna la risposta torna indietro una volta sola, con tutti i motivi insieme; se poi «arriva in tempo» resta senza che nessuno l'abbia letto, l'utente lo sa (dillo). Solo regole."""
from __future__ import annotations

import re

from . import cerca_bene, da_cercare, lo_fa_jack, per_intero, tappe

_I = re.IGNORECASE
_liscio = lo_fa_jack._liscio
_NUMERI = {n: i for i, n in enumerate("uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici".split(), 1)} | {"un": 1}
_N = rf"(?:\d{{1,2}}|{'|'.join(_NUMERI)})"
_UN_BIMBO = re.compile(r"\b(?:bambin\w|bimb\w|nipot\w+|figli\w?|figliolett\w|ragazzin\w|neonat\w|fratellin\w|sorellin\w|regal\w+|giocattol\w|gioco|giochi|child|kid|son|daughter|boy|girl|toddler|gift|toy)\b|\b\d{1,2}enne\b", _I)
_ANNI_SUOI = re.compile(rf"\b(?P<a>{_N}) ?ann[oi]\b(?! (?:di garanzia|fa\b|di esperienza))|\b(?P<b>\d{{1,2}})enne\b|\b(?P<c>\d{{1,2}})[- ]years?[- ]old\b", _I)
# «Siamo sposati da 12 anni», «con garanzia di 2 anni»: non e' l'eta' di nessuno; e «in vendita da 6 anni», «6+ giocatori» non e' l'eta' di un gioco (30/12/2026).
_NON_E_UN_ETA = re.compile(rf"\b(?:garanzi\w|assicurazion\w|sposat\w|matrimoni\w|anniversari\w|fidanzat\w|insieme|contratt\w|vendita|mercato|attiv\w|azienda|leader|batteri[ae]|autonomia|esperienza|dura(?:ta)?|nat[oaie]|esiste) ?:?(?: (?:deve essere|di|da|per|sia|almeno|e|minima|minimo|con|del|la|fino|a|ben|oltre|piu|nostr[oa])){{0,4}} {_N} ann[oi]\b|"
                           rf"\b(?:d[ai] )?{_N} ann[oi] (?:sul mercato|nel settore|di (?:garanzia|matrimonio|esperienza|attivita|storia|vita|autonomia|durata)|insieme)\b|\b\d{{1,2}} ?\+ ?(?:giocator|pezz|recension|person|partecipant|gb\b|mb\b|tb\b|stell|opzion|modell|color|variant|livell|canzon|or[ae]\b|giorn|mes[ei]|euro|€|player|review|piece)\w*", _I)
_PIU_ETA = re.compile(rf"\b{_N}(?: ann[oi])? ?(?:,|e|ed|o|a|ai|agli|-|–|/|and|or|to) ?{_N} (?:ann[oi]|years?)\b", _I)   # «di 4 e 7 anni», «dai 4 ai 7»: uno solo non e'
# «Da 6 anni», «dai 6 anni in su», «6+», «eta' 3-5 anni», «ages 6 and up»: da che eta', e fino a quale.
_ETA_DEL_GIOCO = re.compile(rf"\b(?:d(?:a|ai|agli|all')|a partire da(?:i|gli)?|sopra i|oltre i|from|ages?|eta(?: consigliata| minima)?:?)\s?(?P<da>{_N})(?:\s?(?:-|–|a|ai|to)\s?(?P<a>\d{{1,2}}))?\s?(?:\+|ann[oi]\b|years?\b|in su\b|and up\b)|\b(?P<da2>\d{{1,2}})\s?(?:-|–|/)\s?(?P<a2>\d{{1,2}})\s?ann[oi]\b|"
                            r"(?<![\d.,€])\b(?P<da3>\d{1,2})\s?\+(?!\s?\d)|(?<![\d.,])\+\s?(?P<da4>\d{1,2})\s?ann[oi]\b", _I)
_PER_PICCOLI = re.compile(rf"\bfino a(?:i|gli)? (?P<fino>{_N}) ann[oi]\b|\b(?:non|sconsigliat\w|vietat\w)\b[^.;\n]{{0,40}}\b(?:sotto (?:i|gli|ai|agli)|inferiore a(?:i|gli)?|men[o]? di|minor[ei] di|al di sotto (?:dei|degli)) (?P<sotto>{_N}|36|24|18) (?P<cosa>ann[oi]|mesi)\b", _I)   # «fino a 3 anni»; «non adatto sotto i 3 anni»
_CON_UN_GRANDE = re.compile(r"\bcon (?:l'aiuto|un genitore|un adulto|un grande|mamma|papa|la mamma|il papa|i genitori|te accanto|qualcuno)\b", _I)
_PREZZO = re.compile(r"(?:€|\beur|\beuro)\s?(?P<a>\d[\d.]*(?:,\d\d?)?)|(?<![\d.,])(?P<b>\d[\d.]*(?:,\d\d?)?)\s?(?:€|euro?\b)", _I)
_AMMETTE = re.compile(r"\b(?:super\w+|oltre|sopra|piu di|in piu|fuori budget|fuori dal|poco piu|sfor\w+|eccede\w*|costa di piu|troppo car\w|over|above|more than|exceeds?|in totale|totale|spedizione|al mese|a testa|a persona|stimat\w+|circa|(?:il|la|i|le) (?:meno car|piu economic)\w+|piu car[oaie]|se (?:puoi|vuoi|riesci a) (?:spendere|salire|arrivare|alzare)|alzando|salendo|spendendo|(?:con|a|per) \d[\d.,]* ?(?:€|euro) invece)\b", _I)
# «Sotto i 100 euro non ho trovato niente di nuovo: questi sono i piu' vicini»: l'ha detto, e la risposta e' onesta (30/12/2026).
_NON_CE_N_E = r"non (?:ho trovato|ne ho trovat\w|c'e|ci sono|esist\w+|si trov\w+|trovo|ce n'e|ce ne sono)"
_LO_DICE = re.compile(rf"\b{_NON_CE_N_E}\b[^.\n]{{0,80}}\b(?:sotto|entro|cifra|budget|prezzo|meno di|massimo|eta|{_N} ann[oi])\b|\b(?:sotto|entro|cifra|budget|meno di|per (?:i )?{_N} ann[oi])\b[^.\n]{{0,60}}\b{_NON_CE_N_E}\b|\b(?:nothing|couldn't find)\b[^.\n]{{0,60}}\b(?:under|budget)\b", _I)
# «Massimo 100 euro a notte», e l'hotel costa «255 € per tre notti»: sono 85 a notte.
_L_UNO = re.compile(r"(?:€|\beuro\b|\d) (?:a|per|l'|al|alla) ?(?:nott[ei]|testa|persona|giorno|un[oa]|mese|pezzo|capo|night|person|each|day)\b|\b(?:l'un[oa]|ciascun[oa]|cadaun[oa]|each)\b", _I)
_PER_QUANTI = re.compile(rf"\b(?:per|in|x) (?P<n>{_N}) (?:nott[ei]|person[ae]|giorn[oi]|mes[ei]|pezz[oi]|adult[oi]|ospit[ei]|nights?|people|days?)\b|\b(?:per|in) (?P<m>due|tre|quattro|cinque|sei|\d{{1,2}})\b(?! ?(?:€|euro|/))", _I)
_IN_TEMPO = re.compile(r"\b(?:arriv\w+|consegn\w+|ricev\w+|spedi\w+|deliver\w*|get here)\b[^.?!\n]{0,40}\b(?:entro|domani|dopodomani|in (?:\w+ )?(?:giorn[oi]|ore|tempo|giornata)|per (?:il|sabato|domenica|lunedi|martedi|mercoledi|giovedi|venerdi|natale|domani|capodanno|la befana)|prima (?:di|del)|oggi|subito|by|before|within|tomorrow|today)\b|"
                       r"\bmi serve (?:entro|per (?:domani|sabato|domenica|lunedi|martedi|mercoledi|giovedi|venerdi))\b|\b(?:entro|within) \w+ (?:giorn[oi]|days?)\b", _I)
# «A che ora arriva domani il treno, e quanto costa?», «arrivo a Rimini domani, trovami un hotel»: arriva lui, o un treno, e non un pacco (30/12/2026).
_NON_UN_PACCO = re.compile(r"\b(?:tren[oi]|vol[oi]|aere[oi]|bus|autobus|pullman|corrier[ae]|traghett[oi]|nav[ei]|navett[ae]|taxi|metro|flixbus|hotel|albergh?[oi]|ostell[oi]|agriturism[oi]|b&b|camer[ae]|appartament[oi]|ristorant[ei]|pizzeri[ae]|trattori[ae]|tavol[oi] per|cinema|film|teatr[oi]|concert[oi]|muse[oi]|mostr[ae]|"
                           r"nolegg\w+|parchegg\w+|trains?|flights?|hotels?|rooms?|restaurants?)\b|\barriv(?:o|iamo|ate|ero|eremo)\b|\barriva(?:no)?\b[^.,;\n]{0,20}\b(?:ospit|amic|genitor|suocer|nonn|parent|figli|zi[oa]\b|cugin|mamma|papa|moglie|marito)\w*", _I)
_DICE_CHE_ARRIVA = re.compile(r"\b(?:arriva(?:no|ra|nno)?|consegna(?:t[oaie])?|lo ricevi|la ricevi|li ricevi|ti arriva\w*|arrives?|delivered|delivery)\b[^.?!\n]{0,30}\b(?:in tempo|entro|domani|dopodomani|in (?:\w+ )?(?:giorn[oi]|ore|giornata)|in time|by|within|tomorrow)\b", _I)
_NON_LO_SA = re.compile(r"\b(?:consegn\w+|arriv\w+|spedizion\w+|tempi|deliver\w*)\b[^.?!\n]{0,80}\bnon\b|\bnon\b[^.?!\n]{0,80}\b(?:consegn\w+|arriv\w+|spedizion\w+|tempi)\b", _I)
_CONSEGNA_LETTA = re.compile(r"\b(?:consegn\w+|arriva\w*|ricevil\w|spedi\w+|deliver\w*|get it)\b[^\n]{0,70}(?:\b\d{1,2}\s?(?:-|–|e|o)?\s?\d{0,2}\s?(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic|jan|may|jun|jul|aug|sep|oct|dec)\w*|\bdomani\b|\boggi\b|\btomorrow\b|\b(?:lun|mar|mer|gio|ven|sab|dom)\w{0,6}\b|"
                             r"\b\d{1,2}\s?(?:-|–|/|/ ?)?\s?\d{0,2}\s?(?:h\b|ore\b|giorn\w|days?\b|hours?\b))|\b(?:in|entro) \d{1,2}(?:\s?[-–/]\s?\d{1,2})? ?(?:h|ore|giorn\w|days?|hours?)\b", _I)
_ESAURITO = re.compile(r"\besaurit\w|\bsold ?out\b|\bal completo\b|\bnon (?:piu )?(?:e |sono )?(?:piu )?disponibil\w|\bnessun posto\b|\bposti finiti\b|\bout of stock\b|\bfully booked\b|\bunavailable\b", _I)
# «Quello a teatro è esaurito, ma c'è ancora posto a quello del 1 gennaio», «quello in piazza è gratuito»: un'altra scelta gliel'ha data.
_CE_N_E = re.compile(r"\b(?:c'e|ci sono|resta|restano|rimangono|trovi) (?:ancora |anche |pero |invece ){0,2}(?:post|bigliett|disponibil)|(?<!non )(?<!non e )(?<!non sono )(?<!piu )(?<!non piu )\bdisponibil\w|\b(?:gratuit\w|gratis|ingresso libero|still available)\b", _I)
_TUTTI = re.compile(r"\b(?:tutt[iae]|nessun\w*|ogni|gli altri|le altre|neanche|nemmeno|non (?:ci sono|ce n'e|ne (?:ho|restano|rimangono))|solo quest\w|unic\w|all|none|no other|only)\b", _I)
_UN_DATO = re.compile(r"\b\d{1,2}[:.]\d\d\b|\b\d{1,2}[/.]\d{1,2}\b|€|\beuro\b|\b\d{1,2} (?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)\w*", _I)
_DOMANDA_IN_FONDO = re.compile(r"\n+[^\n]{0,400}\?[\s*_]*(?:\n+[ \t]*```(?:scelta|suggerimenti).{0,2000})?\Z", re.S)
_TITOLO_IN_FONDO = re.compile(r"(?:^|\n)[ \t]*(?:#{1,6} [^\n]{1,120}|\*\*[^*\n]{1,80}\*\*:?)[ \t]*\Z")
_SOLO_PULSANTI = re.compile(r"\n+(?:[ \t]*[-*_]{3,}[ \t]*\n+)?[ \t]*```(?:scelta|suggerimenti)\b[^`]{0,2000}```\s*\Z")
_NOTA_CONSEGNA = "Attenzione: quando arriva non l'ho letto da nessuna parte. Controllalo prima di ordinare."


def sopra_la_domanda(risposta: str, nota: str) -> str:
    """La nota in fondo alla risposta, ma prima della domanda finale e dei suoi pulsanti: si legge prima di scegliere."""
    if _SOLO_PULSANTI.fullmatch("\n" + risposta.strip()):   # del resto non e' rimasto niente
        return nota + "\n\n" + risposta.strip()
    m = _DOMANDA_IN_FONDO.search(risposta) or _SOLO_PULSANTI.search(risposta)
    if m and (titolo := _TITOLO_IN_FONDO.search(sopra := risposta[:m.start()].rstrip())) and sopra[:titolo.start()].strip():   # «## Prossimo passo», e sotto i pulsanti: la nota ci finiva in mezzo (30/12/2026)
        return sopra[:titolo.start()].rstrip() + "\n\n" + nota + "\n\n" + risposta[titolo.start():].strip()
    return risposta[:m.start()].rstrip() + "\n\n" + nota + "\n\n" + risposta[m.start():].strip() if m and risposta[:m.start()].strip() else risposta.rstrip() + "\n\n" + nota


def _numero(x: str) -> int:
    return int(x) if x.isdigit() else _NUMERI.get(x.lower(), 0)


def _soldi(x: str) -> float:
    x = x.rstrip(".")
    return float(x.replace(".", "").replace(",", ".") if "," in x or re.fullmatch(r"\d{1,3}(?:\.\d{3})+", x) else x) if re.fullmatch(r"[\d.,]+", x) and x.count(".") + x.count(",") <= 3 else 0.0


def eta(chiesto: str) -> int:
    """Gli anni del bambino, se ne ha detto uno solo; 0 = non si sa."""
    piatto = _liscio(chiesto)
    piatto = _NON_E_UN_ETA.sub(" ", piatto)
    anni = {_numero(m["a"] or m["b"] or m["c"]) for m in _ANNI_SUOI.finditer(piatto)} if _UN_BIMBO.search(piatto) and not _PIU_ETA.search(piatto) else set()
    return anni.pop() if len(anni) == 1 and 0 < max(anni) <= 14 else 0


def _fuori_eta(testo: str, anni: int) -> str:
    """«da 6 anni», per un bambino di 5; "" = va bene, o non lo dice."""
    piatto = _NON_E_UN_ETA.sub(" ", _liscio(testo))
    for m in _PER_PICCOLI.finditer(piatto):
        if m["fino"] and 0 < _numero(m["fino"]) < anni or m["sotto"] and anni < (int(m["sotto"]) / 12 if m["cosa"] == "mesi" and m["sotto"].isdigit() else _numero(m["sotto"])):
            return " ".join(m[0].split())
    for m in _ETA_DEL_GIOCO.finditer(piatto):
        da, a = _numero(m["da"] or m["da2"] or m["da3"] or m["da4"]), int(m["a"] or m["a2"] or 99)
        if da <= 18 and (da > anni or a < anni) and a > da and not (da == anni + 1 and _CON_UN_GRANDE.search(piatto)):
            return " ".join(m[0].split())
    return ""


def _proposte(testo: str) -> list[str]:
    """Le cose che propone, con il loro prezzo: le righe di un elenco, o il capoverso; le righe sotto una voce («- Eta': da 6 anni») vanno con lei."""
    pezzi: list[str] = []
    for riga in testo.split("\n"):
        if riga.strip() and (_PREZZO.search(riga) or not pezzi):
            pezzi.append(riga)
        elif riga.strip():
            pezzi[-1] += "\n" + riga
    return [p for p in pezzi if _PREZZO.search(p)]


def _troppo_care(testo: str, massimo: float, chiesto: str = "") -> list[str]:
    care, l_uno = [], _L_UNO.search(_liscio(chiesto))
    for p in _proposte(testo):
        prezzi = [v for m in _PREZZO.finditer(p.split("\n")[0]) if (v := _soldi(m["a"] or m["b"]))]
        if prezzi and l_uno and (q := _PER_QUANTI.search(_liscio(p.split("\n")[0]))):
            prezzi.append(max(prezzi) / max(1, _numero(q["n"] or q["m"])))
        if prezzi and min(prezzi) > massimo and not _AMMETTE.search(_liscio(p.split("\n")[0])):
            care.append(" ".join(re.sub(r"[*_`]|^\s*[-•]\s*", "", p.split("\n")[0]).split())[:90])
    return care


def _letti(stato: dict) -> list[str]:
    return [str(t)[:40_000] for t in [*(stato.get("letti_pc") or [])[-10:], *[per_intero.di(m.get("content")) for m in (stato.get("messages") or [])[-40:] if isinstance(m, dict) and m.get("role") == "tool"][-8:]]]


def _arriva_ma_dove(stato: dict, chiesto: str, testo: str) -> str:
    """Voleva sapere se arriva in tempo: "dice" = lo dice e non l'ha letto, "tace" = non ne parla; "" = a posto."""
    piatto = _liscio(testo)
    if not _IN_TEMPO.search(_liscio(chiesto)) or _NON_UN_PACCO.search(_liscio(chiesto)) or not _PREZZO.search(testo) or _NON_LO_SA.search(piatto) or any(_CONSEGNA_LETTA.search(_liscio(t)) for t in _letti(stato)):
        return ""
    return "dice" if _DICE_CHE_ARRIVA.search(piatto) else "" if re.search(r"\b(?:consegn|arriv|spedi|deliver)\w+[^.?!\n]{0,60}\d", piatto) else "tace"


def _altri_liberi(stato: dict, testo: str) -> list[str]:
    """Quello che propone e' esaurito, e nella pagina che ha letto ci sono altre righe che non lo sono."""
    piatto = _liscio(testo)
    if not _ESAURITO.search(piatto) or _TUTTI.search(piatto) or _CE_N_E.search(piatto) or any(_UN_DATO.search(f) and not _ESAURITO.search(f) and not _ESAURITO.search(piatto[piatto.find(f) + len(f):][:60]) for f in re.split(r"(?<=[.!?])\s|\n", piatto) if f.strip()):
        return []
    libere: list[str] = []
    for t in _letti(stato):
        for riga in t.split("\n"):
            r = " ".join(re.sub(r"^\s*(?:·|[-*•]|\d{1,4}\.\s\w+:)\s*", "", riga).split())
            if 12 <= len(r) <= 200 and _UN_DATO.search(r) and re.search(r"[^\W\d_]{4}", r) and not _ESAURITO.search(_liscio(r)) and not r.startswith(("Browser", "Mano", "(")) and _liscio(r) not in piatto and r not in libere:
                libere.append(r)
    return libere[:4] if any(_ESAURITO.search(_liscio(t)) for t in _letti(stato)) else []


def _si_guarda(stato: dict, risposta) -> bool:
    from . import basta_cosi   # qui: usa lo_fa_jack anche lui
    return isinstance(risposta, str) and 30 <= len(risposta) <= 8000 and not tappe.attive(stato) and not stato.get("concluso") and not basta_cosi.c_e_un_testo(stato) and not lo_fa_jack._aspetta_lui(stato)


def _senza_il_trovato(stato: dict, risposta) -> str:
    """«Trova un ristorante a Monopoli e scrivi un messaggio per prenotare»: arrivava il messaggio, e il ristorante no (30/12/2026). Una volta sola."""
    if stato.get("solo_il_testo") or not isinstance(risposta, str) or "```testo" not in risposta or not da_cercare.cerca_e_scrive(chiesto := str(stato.get("chiesto") or "")):
        return ""
    if len(re.findall(r"[^\W\d_]{3,}", re.sub(r"```.*?(?:```|\Z)", " ", risposta, flags=re.S))) >= 4:
        return ""
    stato["solo_il_testo"] = True
    return (f"(Controllo automatico di Jack, non dell'utente) L'utente ha chiesto due cose: «{lo_fa_jack._detto(stato) or chiesto[:300]}». Nella risposta c'e' solo il messaggio. Scrivi prima che cosa hai trovato, con nome, indirizzo e telefono letti nelle pagine "
            "(se non li hai, cerca ancora), poi il messaggio, scritto a loro. Non parlare di questo controllo.")


def manca(stato: dict, risposta) -> str:
    """Prima di consigliarla: la nota con quello che non torna. "" = va bene."""
    if nota := _senza_il_trovato(stato, risposta):
        return nota
    if stato.get("come_lo_voleva") or not _si_guarda(stato, risposta):
        return ""
    chiesto, detta, motivi = lo_fa_jack.le_sue_parole(stato)[:2000], _DOMANDA_IN_FONDO.sub("", risposta), []
    ammesso = _LO_DICE.search(_liscio(detta))
    if (anni := eta(chiesto)) and not ammesso and (proposte := _proposte(detta) or [detta]) and all(_fuori_eta(p, anni) for p in proposte):
        motivi.append(f"lo voleva per {anni} ann{'o' if anni == 1 else 'i'}, e quello che proponi e' «{_fuori_eta(proposte[0], anni)}»: scegline uno adatto a quell'eta'")
    if (massimo := float(cerca_bene.capisci(chiesto[:600]).massimo or 0)) and not ammesso and (care := _troppo_care(detta, massimo, chiesto)):
        motivi.append(f"il massimo era {massimo:g} euro, e supera quella cifra: {'; '.join(care[:3])}. Toglilo, e metti solo quello che ci sta")
    if (arriva := _arriva_ma_dove(stato, chiesto, risposta)) and (stato.get("letti_pc") or any(m.get("role") == "tool" for m in stato.get("messages") or [])):
        motivi.append("vuole che arrivi in tempo, e " + ("tu dici che arriva, ma" if arriva == "dice" else "di quando arriva non dici niente:") + " in quello che hai letto la consegna non c'e'. Apri la pagina di quello che consigli e leggi la data di consegna; se non c'e' di' che non l'hai vista")
    if lo_fa_jack._cerca_e_basta(stato) and (libere := _altri_liberi(stato, detta)):
        motivi.append("quello che proponi e' esaurito, e nella stessa pagina ci sono anche: " + "; ".join(f"«{r[:140]}»" for r in libere) + ". Se fra questi c'e' quello che cerca, di' quello")
    if not motivi:
        return ""
    stato["come_lo_voleva"] = True
    return (f"(Controllo automatico di Jack, non dell'utente) L'utente ha chiesto: «{lo_fa_jack._detto(stato)}». Non torna: " + ". Poi: ".join(motivi) + ". Se fra quello che hai letto non c'e' niente che va bene, cerca ancora; se non lo trovi dillo. "
            "Poi ridai la risposta intera, senza parlare di questo controllo.")


def dillo(stato: dict, risposta):
    """La risposta finale: «arriva in tempo» rimasto senza che nessuno l'abbia letto."""
    if not stato.get("come_lo_voleva") or not _si_guarda(stato, risposta) or _arriva_ma_dove(stato, lo_fa_jack.le_sue_parole(stato)[:2000], risposta) != "dice" or _NOTA_CONSEGNA in risposta:
        return risposta
    return sopra_la_domanda(risposta, _NOTA_CONSEGNA)
