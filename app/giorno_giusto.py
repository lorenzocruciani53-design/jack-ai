"""«Domani, lunedì 29 dicembre 2026» era un martedì (28/12/2026).

Un'AI vera ha letto gli orari di una biblioteca, tutti giusti, e ha risposto con quelli del lunedì: il giorno della settimana l'aveva preso dal calendario dell'anno prima. Una data col suo giorno si
controlla senza chiedere a nessuno: se non vanno d'accordo la risposta torna indietro, perche' con il giorno sbagliato sono sbagliati anche l'orario, il prezzo e il treno."""
from __future__ import annotations

import datetime
import re

from . import cerca_bene, date_campo, estranei, pc_pagina

GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
_NOMI = tuple(re.compile(x) for x in (r"luned|monday|montag|lundi|lunes|segunda", r"marted|tuesday|dienstag|mardi|martes|terca", r"mercoled|wednesday|mittwoch|mercredi|miercoles|quarta", r"gioved|thursday|donnerstag|jeudi|jueves|quinta",
                                      r"venerd|friday|freitag|vendredi|viernes|sexta", r"sabato|saturday|samstag|samedi|sabado", r"domenica|sunday|sonntag|dimanche|domingo"))
_G = r"(?P<g>(?:luned|marted|mercoled|gioved|venerd)i|sabato|domenica|(?:mon|tues|wednes|thurs|fri|satur|sun)day|(?:mon|diens|donners|frei|sams|sonn)tag|mittwoch|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|lunes|martes|miercoles|jueves|viernes|sabado|domingo|(?:segunda|terca|quarta|quinta|sexta)(?:-feira)?)"
_DATA = re.compile(rf"\b{_G}\b[\s,]{{0,3}}(?:(?:il|the|le|el|den|dem|der|dia|giorno)\s+)?(?:(?P<n>\d{{1,2}})(?:st|nd|rd|th|°|º|\.)?\s+(?:di\s+|de\s+|of\s+)?(?P<m>[a-z]{{3,12}})|(?P<m2>[a-z]{{3,12}})\s+(?P<n2>\d{{1,2}})(?:st|nd|rd|th)?(?!\d))(?:[\s,]{{0,2}}(?:de\s+|del\s+)?(?P<a>(?:19|20)\d\d)\b)?")
_QUANDO = {"ieri": -1, "oggi": 0, "stasera": 0, "domani": 1, "dopodomani": 2, "yesterday": -1, "today": 0, "tomorrow": 1}
_DOMANI = re.compile(rf"\b(?P<q>ieri|oggi|stasera|domani|dopodomani|yesterday|today|tomorrow)\b\s?[,(]?\s?{_G}\b(?!\s+(?:e|o|and|or)\b)")


def _piano(testo) -> str:
    return pc_pagina.senza_accenti(str(testo or "")).lower()


def _che_giorno(nome: str) -> int:
    return next(i for i, r in enumerate(_NOMI) if r.match(nome))


def _data(n: int, mese: str, anno: str | None, oggi: datetime.date) -> datetime.date | None:
    """Senza l'anno vale quello piu' vicino a oggi; se e' lontano da tutti e due i lati non si sa, e non si dice niente."""
    if mese not in _MESI_INTERI:
        return None
    m, provate = _MESI_INTERI[mese], []
    for a in ([int(anno)] if anno else (oggi.year - 1, oggi.year, oggi.year + 1)):
        try:
            provate.append(datetime.date(a, m, n))
        except ValueError:
            continue
    if not provate:
        return None
    vicina = min(provate, key=lambda g: abs((g - oggi).days))
    return vicina if anno or abs((vicina - oggi).days) <= 120 else None


_MESI_INTERI = {p: i for i, nomi in enumerate(date_campo._INTERI, 1) for p in nomi if len(p) > 2}


def dice(g: datetime.date) -> str:
    return f"{GIORNI[g.weekday()]} {g.day} {MESI[g.month - 1]} {g.year}"


_DI_STASERA = re.compile(r"(?i)\b(?:stasera|stanotte|quest[ao] (?:sera|notte))\b")
_IERI_SERA = re.compile(r"(?P<prima>\A\W{0,4}(?:(?:Ecco|Allora|Bene|Certo)\b[^.:\n]{0,60}?)?)\b(?P<i>[Ii])eri\s+(?P<q>sera|notte)\b(?P<dopo>(?:(?!\b(?:ha|hanno|era|erano|stat[oaie]|avev\w+)\b)[^.:!?\n]){0,90}?\b(?:proiettan\w|proietta|dann?o|fann?o|passano|ci sono|c['’]è|sono in (?:programma|sala|cartellone)|trovi|puoi|si può|si può)\b)")


def stasera(chiesto, testo):
    """«Ieri sera, a Pescara, proiettano: …», coi film di oggi, a chi ha chiesto di stasera (28/12/2026, un'AI vera). Solo se parla al presente: «ieri sera hanno annullato lo spettacolo» resta com'e'."""
    if not isinstance(testo, str) or not isinstance(chiesto, str) or not _DI_STASERA.search(chiesto) or re.search(r"(?i)\bieri\b", chiesto):
        return testo
    return _IERI_SERA.sub(lambda m: m["prima"] + ("S" if m["i"] == "I" else "s") + ("tasera" if m["q"] == "sera" else "tanotte") + m["dopo"], testo, count=1)


_DI_PRIMA = re.compile(r"\b(?:fattur|bollett|ricevut|scontrin|estratt|bonific|scors|passat|file|document|cartell|foto|mail|messagg|verbal|invoice|receipt|last|folder|photo)\w*")


def nota(testo) -> str:
    """Le date della richiesta con l'anno e il giorno della settimana: per «il 12 gennaio» un'AI vera guardava il calendario dell'anno prima, e diceva che il museo era chiuso (28/12/2026). "" = non ce ne sono,
    o e' una cosa di prima («la fattura del 3 marzo»)."""
    if not isinstance(testo, str) or not testo.strip() or len(testo) > 600 or _DI_PRIMA.search(_piano(testo)):
        return ""
    if not (giorni := (v := cerca_bene.capisci(testo)).giorni[:3]):   # «a giugno», detto a dicembre, e' quello dell'anno dopo
        return f"Oggi e' {dice(cerca_bene.oggi_da_lui())}. {MESI[v.mese.month - 1].capitalize()}, nella richiesta, e' {MESI[v.mese.month - 1]} {v.mese.year}." if v.mese and v.mese.year != cerca_bene.oggi_da_lui().year else ""
    return f"Oggi e' {dice(cerca_bene.oggi_da_lui())}. {'Il giorno della richiesta' if len(giorni) == 1 else 'I giorni della richiesta'}: {', '.join(dice(g) for g in giorni)}."


_GIA_STATO = re.compile(r"\b(?:e'?|era|erano|sono|c'era|c'erano|ha|hanno|avev\w+|fu)\s+(?:gia\s+)?(?:stat[oaie]|success\w+|vint\w+|fatt\w+|uscit\w+|mort\w+|nat[oaie])\b|\b(?:era|erano|c'era|c'erano|fu|furono|quell'anno|anno scorso|storia|storic\w+|di prima)\b")
_MESE_E_ANNO = re.compile(rf"\b(?P<m>{'|'.join(MESI)}|january|february|march|april|may|june|july|august|september|october|november|december)\s+(?P<a>20\d\d)\b", re.I)


def anno_giusto(cerca, chiesto, oggi: datetime.date | None = None) -> str:
    """«Weekend al mare giugno 2026», cercato il 28 dicembre 2026 per chi ha detto «a giugno»: quelle offerte sono di sei mesi fa. L'anno che non ha detto lui e che e' gia' passato diventa quello che viene."""
    oggi, detto = oggi or cerca_bene.oggi_da_lui(), _piano(chiesto)
    if not isinstance(cerca, str) or not detto or len(cerca) > 400 or re.search(r"\b20\d\d\b", detto) or _GIA_STATO.search(detto) or _DI_PRIMA.search(detto):
        return cerca

    def giusto(m: re.Match) -> str:
        mese, anno = cerca_bene._I_MESI[m["m"].lower()], int(m["a"])
        if (anno, mese) >= (oggi.year, oggi.month) or anno < oggi.year - 1 or not any(p == mese for nome, p in cerca_bene._I_MESI.items() if re.search(rf"\b{nome}\b", detto)):
            return m[0]
        return f"{m['m']} {oggi.year + (mese < oggi.month)}"
    return _MESE_E_ANNO.sub(giusto, cerca)


def sbagliati(testo, oggi: datetime.date | None = None, sicuri: bool = False) -> list[tuple[str, datetime.date]]:
    """[(com'e' scritto, la data)]: i giorni della settimana che non vanno d'accordo con la loro data. «sicuri»: solo dove l'anno c'e' («domenica 4 dicembre», in un racconto, puo' essere di un altro anno)."""
    oggi, t, fuori = oggi or cerca_bene.oggi_da_lui(), " ".join(_piano(testo).split())[:20_000], []
    for m in _DATA.finditer(t):
        if sicuri and not m["a"]:
            continue
        g = _data(int(m["n"] or m["n2"]), m["m"] or m["m2"], m["a"], oggi)
        if g and g.weekday() != _che_giorno(m["g"]):
            fuori.append((m[0].strip(" ,"), g))
    for m in _DOMANI.finditer(t):
        g = oggi + datetime.timedelta(_QUANDO[m["q"]])
        if g.weekday() != _che_giorno(m["g"]) and not any(g == x for _c, x in fuori):
            fuori.append((m[0].strip(" ,("), g))
    return fuori


# «La prossima partita del Bologna è domenica 20 dicembre», detto il 28: la pagina era vecchia (28/12/2026, con un'AI vera). Quello che deve ancora venire non puo' avere una data gia' passata. Solo se e' lui che chiede il
# prossimo, o quando: nel riassunto di una mail di dicembre «la prossima riunione è il 20 dicembre» resta com'e'.
_CHIEDE_IL_PROSSIMO = re.compile(r"\b(?:prossim[ao]|next|upcoming|quando|a che ora|when|what time|proxim[ao]|cuando|quand|prochaine?|wann|nachste\w?|quando)\b")
_LA_PROSSIMA = re.compile(r"\b(?:prossim[ao]|next|upcoming|proxim[ao]|prochaine?|nachste[rnms]?)\b(?P<poi>[^.!?\n]{0,180})")
_UNA_DATA = re.compile(r"(?<![\d/.,:€])(?P<n>\d{1,2})(?:°|º)?\s{1,3}(?:di\s|de\s|of\s)?(?P<m>[a-z]{3,12})\b(?:\s{1,3}(?:de\s|del\s)?(?P<a>(?:19|20)\d\d)\b)?")
_DOPO_QUELLA = re.compile(r"\b(?:dopo|ultim[aoie]|scors[aoie]|passat[aoie]|precedent\w+|era|erano|stat[aoie]|giocat\w+|after|last|previous|was|were|since|dal|dall|from)\b")


def passata(stato: dict, risposta, oggi: datetime.date | None = None) -> str:
    """La data, com'e' scritta, che la risposta da' per «la prossima» ed e' gia' passata; "" se non ce n'e'."""
    chiesto = _piano(estranei.chiesto_da_lui(stato))[:2000]
    if not isinstance(risposta, str) or not _CHIEDE_IL_PROSSIMO.search(chiesto) or _DI_PRIMA.search(chiesto) or _UNA_DATA.search(chiesto):
        return ""
    oggi = oggi or cerca_bene.oggi_da_lui()
    for m in _LA_PROSSIMA.finditer(_piano(risposta[:6000]).replace("*", "").replace("_", " ")):
        date = [(d, g) for d in _UNA_DATA.finditer(m["poi"]) if (g := _data(int(d["n"]), d["m"], d["a"], oggi))]
        if date and all(g < oggi for _d, g in date) and not _DOPO_QUELLA.search(m["poi"][:date[0][0].start()]):
            return " ".join(date[0][0][0].split())
    return ""


def _mese_utile(oggi: datetime.date) -> str:
    dopo = oggi + datetime.timedelta(10)
    return f"{MESI[dopo.month - 1]} {dopo.year}"


def cerca_la_prossima(stato: dict, risposta) -> str:
    """Una volta: la nota per cercare quella dopo oggi."""
    if stato.get("gia_passata") or not (quale := passata(stato, risposta)):
        return ""
    stato["gia_passata"], oggi = True, cerca_bene.oggi_da_lui()
    return (f"(Controllo automatico di Jack, non dell'utente) Oggi è {dice(oggi)}: il {quale} è già passato, quindi quella non è la prossima. Quello che hai letto è vecchio. Cerca adesso la prima dopo oggi: ricerca_web con il mese e "
            f"l'anno giusti ({_mese_utile(oggi)}), oppure apri il calendario e leggi la riga giusta. Poi ridai la risposta intera, corretta, senza parlare di questo controllo. Se dopo oggi non trovi niente dillo così: l'ultima data che "
            f"hai trovato è il {quale}, già passata, e la prossima non l'hai trovata.")


_IN_CODA = re.compile(r"\s*(?:\n[ \t]*```(?:scelta|suggerimenti)\b[^`]{0,2000}```\s*)?\Z")


def lo_dice(stato: dict, testo):
    """Se la data passata e' rimasta anche dopo il controllo, l'utente almeno lo sa."""
    if not isinstance(testo, str) or not stato.get("gia_passata") or not (quale := passata(stato, testo)) or re.search(r"(?i)già passat|gia' passat|already past", testo):
        return testo
    riga = f"\n\nAttenzione: il {quale} è già passato, oggi è {dice(cerca_bene.oggi_da_lui())}. Una data più avanti non l'ho trovata."
    m = _IN_CODA.search(testo, max(0, len(testo) - 2200))
    return testo[:m.start()].rstrip() + riga + ("\n\n" + m[0].strip() if m[0].strip() else "")


def manca(stato: dict, risposta) -> str:
    """Prima di dare la risposta: la nota per rifarla col giorno giusto. "" = va bene. Quello che ha scritto cosi' l'utente, o la pagina letta, resta com'e'."""
    if vecchia := cerca_la_prossima(stato, risposta):
        return vecchia
    if not isinstance(risposta, str) or stato.get("giorno_giusto") or not (trovati := sbagliati(risposta, sicuri=not stato.get("sul_pc"))):
        return ""
    detto_da_altri = " ".join(_piano(" ".join([estranei.intera(stato) or "", *(str(m.get("content") or "") for m in stato.get("messages") or [] if m.get("role") == "tool")])).split())
    trovati = [(come, g) for come, g in trovati if come not in detto_da_altri]
    if not trovati:
        return ""
    stato["giorno_giusto"] = True
    detti = "; ".join(f"hai scritto «{come}», ma il {g.day} {MESI[g.month - 1]} {g.year} è {GIORNI[g.weekday()]}" for come, g in dict(trovati).items())
    return (f"(Controllo automatico di Jack, non dell'utente) Il giorno non torna: {detti} (oggi è {dice(cerca_bene.oggi_da_lui())}). Riguarda in quello che hai letto la riga del giorno giusto: orari, prezzi e posti cambiano "
            "da un giorno all'altro. Poi ridai la risposta intera, corretta, senza parlare di questa correzione.")
