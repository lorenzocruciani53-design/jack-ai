"""«La canzone e' troppo alta: me la abbassi di un tono?»: gli accordi sopra alle parole li sposta un programma (2/1/2027).

Con un'AI vera: da Re a Do, e tre accordi su trenta sbagliati (La/Do# era diventato Sol/Do, Mi- era diventato Fa-). Sul palco si sente. Le regole sono fisse:
- di_quanto(chiesto, testo):   i semitoni, e di quanti nomi di nota si scende: «un tono sotto», «mezzo tono su», «portala in Sol»;
- sposta(testo, di):           solo gli accordi, ognuno sopra alla sua sillaba. «Re senza trono», «La sera scende» sono parole, e restano;
- nota(stato, chiesto, testi): il file gia' pronto per l'AI, che lo scrive mettendo «FILE PREPARATO» al posto del testo (file_preparato.py);
- fermo(stato, a):             l'ha riscritto a mano, e un accordo non torna. Una volta sola.
Note italiane (Re, Fa#-, Sib7+) e inglesi (D, F#m, Bbmaj7). Solo un pezzo, il capotasto, due cose diverse: decide l'AI. Solo regole, sta sul server."""
from __future__ import annotations

import re

from . import revisioni_pronte
from .quale_riga import liscio

_ITA, _ING = ("Do", "Re", "Mi", "Fa", "Sol", "La", "Si"), ("C", "D", "E", "F", "G", "A", "B")
_NATURALI = (0, 2, 4, 5, 7, 9, 11)
_SEGNO = {"#": 1, "♯": 1, "b": -1, "♭": -1, "": 0, "diesis": 1, "bemolle": -1, "##": 2, "bb": -2}
_SCRITTO = {-1: "b", 0: "", 1: "#"}
_RESTO = r"(?:[Mm]aj|MAJ|min|dim|aug|sus|add|m|M|-|\+|°|ø|Δ|/?[#b♯♭]?\d{1,2}[b♭]?|\((?:(?:add|sus|maj)?[#b♯♭]?\d{1,2}[,/]?){1,3}\)){0,6}"
_UNO = {"ita": re.compile(rf"(Do|Re|Mi|Fa|Sol|La|Si|DO|RE|MI|FA|SOL|LA|SI)(##|bb|[#b♯♭])?({_RESTO})(?:(/)(Do|Re|Mi|Fa|Sol|La|Si|DO|RE|MI|FA|SOL|LA|SI|do|re|mi|fa|sol|la|si)([#b♯♭])?)?"),
        "ing": re.compile(rf"([A-G])(##|bb|[#b♯♭])?({_RESTO})(?:(/)([A-Ga-g])([#b♯♭])?)?")}
_FRA_DUE = {"ita": re.compile(r"([-–—/,>|]{1,3})(?=(?:Do|Re|Mi|Fa|Sol|La|Si|DO|RE|MI|FA|SOL|LA|SI))"), "ing": re.compile(r"([-–—/,>|]{1,3})(?=[A-G])")}   # «Re-Sol-La-Re», «Re/Sol/La»
_COME_SUONA = re.compile(r"(?:dim|aug|sus|add|maj|min|m)\d{0,2}", re.I)   # «Re dim7», staccato
_ALTRO = re.compile(r"[|/%:.,*~–—-]{1,4}|\(?[x×]\s?\d{1,2}\)?|\(?\d{1,2}\s?[x×]\)?|N\.?C\.?|\.{3}|…|->|→|\((?:\d{1,2}|due|tre|quattro|una|bis|rit|stop)\.?|(?:volt[ae]|times?|battut[ae])\)?|\(bis\)|\{[^{}\s]{1,20}\}", re.I)
_UNA_PAROLA = re.compile(r"\([^\W\d_]{2,12}\)")   # «Re (stop) Sol»
_A_LATO = re.compile(r"\s\([^()]{2,40}\)\s{0,8}$")   # «Re  Sol  (come strofa)»
_TONDE = re.compile(r"\(([^()\s]{1,12})\)")
_SEZIONE = re.compile(r"(?i)\s{0,12}(?:intro\w*|finale|assolo|solo|ponte|bridge|strof[ae]|ritornell[oi]|coda|outro|special|inciso|stacco|giro|accordi|riff|verse|chorus|ending|chitarra|parte|inizio|fine|tema|rit)\b")
_DI_CONTORNO = re.compile(r"(?i)[ex]|ed|poi|quindi|o|oppure|ripet\w+|volt[ae]|\w{2,20}[ae]ndo|come|strofa|ritornello|due|tre|quattro|bis|finale|fine|stop|piano|forte|tenuto|ad|libitum|fade|out|and|then|repeat|times|fino|alla|dopo|pausa|solo|chitarra|basso|prima|seconda|ecc|battut[ae]|misur[ae]|gir[oi]|[x×]?\d{1,2}[x×]?")
_ETICHETTA = re.compile(r"\s{0,12}[^\W\d_][\w '’./()-]{0,30}[:=]\s{0,8}(?=\S)")
_TONALITA = re.compile(r"(?i)^(\s{0,8}(?:\{\s{0,3}(?:meta\s{0,3}:\s{0,3})?)?(?:tonalit[aà]['’]?|tono|key|chiave|in)\s{0,3}[:=]?\s{0,3}(?:di |in |of )?)((?:do|re|mi|fa|sol|la|si|[A-G])(?:[#b♯♭])?m?-?)(?=(?:\s{1,3}(?:maggiore|minore|maj\w*|min\w*))?\s{0,4}(?:[,;.(|}].{0,80})?$)")
_PARENTESI = re.compile(r"\[([^\[\]\s]{1,16})\]")
_TABLATURA = re.compile(r"^\s{0,6}(?:[eEBGDAbgda]|Mi|Si|Sol|Re|La)?\s{0,2}\|[-\dhpbx/\\~|() ]{8,}|[\s:=(][xX0-9]{6}(?:\)|\s|$)")

_N = r"(mezzo tono|(?:un |mezzo |\d{1,2} |due |tre |quattro |cinque |sei )?semiton[oi]|(?:un|due|tre|1|2|3) ton[oi](?: e mezzo)?|(?:a |one |two |three |half a |a half |a whole |half |whole )?(?:half |whole )?(?:steps?|semitones?|tones?))"
_GIU = re.compile(rf"\b(?:abbass\w*|cal(?:a|i|o|are|ala|ami|amela|iamo|iamola)\b|scend(?!e\b|ono\b|a\b|ano\b|eva|ev)\w*|(?:port|tir|mett|trasport|spost)\w* (?:\w+ )?(?:piu )?(?:giu|sotto|in basso)|lower\w*|(?:bring|take|move|transpos)\w* (?:\w+ ){{0,3}}down)\b[^.!?\n]{{0,60}}?\b{_N}\b|\b{_N} (?:piu )?(?:sotto|bass[aoie]|giu|in giu|in meno|in basso|down|lower|below)\b")
_SU = re.compile(rf"\b(?:alz\w*|sal(?:i|ire|iamo|ila|ga)\b|(?:port|tir|mett|trasport|spost)\w* (?:\w+ )?(?:piu )?(?:su|sopra|in alto)|raise\w*|(?:bring|take|move|transpos)\w* (?:\w+ ){{0,3}}up)\b[^.!?\n]{{0,60}}?\b{_N}\b|\b{_N} (?:piu )?(?:sopra|alt[aoie]|su|in su|in piu|in alto|up|higher|above)\b")
_IN_NOTA = re.compile(r"\b(?:trasport\w*|traspon\w*|port\w*|mett\w*|cambi\w*|riscriv\w*|pass\w*|transpos\w*|vorrei|voglio|serve|far\w*)\b[^.!?\n]{0,60}?\b(?:in|nella tonalita di|to|a) (do|re|mi|fa|sol|la|si|[a-g])(#|b| diesis| bemolle| sharp| flat)?(?: (maggiore|minore|major|minor))?(?=\s?[.,;:!?\n]|$| (?:che|perche|cosi|con|e|per|invece|al posto)\b)")
_PARLA = re.compile(r"\b(?:accord[oi]|canzon[ei]|tonalita|chitarra|pianoforte|canto|voce|brano|brani|spartit\w+|chords?|songs?|transpos\w+|traspon\w+|strofa|ritornell\w+)\b")
_SOLO_UN_PEZZO = re.compile(r"\b(?:solo|soltanto|only) (?!(?:gli |i |le |the )?(?:accord|chord|not[ae]\b|quell|se\b|che\b|un |mezzo|due))|\b(?:dal(?:la|l'ultimo)?|from the) [^.!?\n]{1,30}\bin poi\b|\bcapotast\w*|\bcapo\b|\b(?:tranne|eccetto|except)\b")
_UNA_PARTE = r"(?:strof[ae]|ritornell[oi]|ponte|bridge|intro\w*|finale|assolo|coda|inciso|special|(?:prima|seconda|ultima|terza) parte|verses?|chorus|outro)"
_LASCIA_UNA_PARTE = re.compile(rf"\b(?:lasci|tien|mantien|conserv|non (?:toccar|cambiar|spostar)|senza (?:toccar|cambiar|spostar)|leave|keep)\w* (?:\w+ ){{0,3}}?(?:il |lo |la |le |gli |i |l'|the )?{_UNA_PARTE}\b|\b{_UNA_PARTE} (?:\w+ ){{0,2}}?(?:lascia|tieni|resta|rimane|non (?:toccar|cambiar|spostar))\w*")
_VERBI_CHE_MUOVONO = r"(?:abbass|alz|cal|scend|sal|port|trasport|traspon|traspost|spost|mess|mett|tir|sces|cambi|riscr|pass|low|rais|mov|transpos)"
# «Ho gia' abbassato la canzone di un tono, ora stampala», «non abbassarla», «se la abbasso di un tono che accordi vengono?»: nessuno ha chiesto di farlo (2/1/2027)
_NON_ADESSO = re.compile(r"\b(?:non|senza|mai|nemmeno|neanche|evita di|invece di|anziche|not|never|without|don'?t) (?:(?:la|lo|le|li|l'|me|mi|ti|ci|si|va|vanno|devi|voglio|vorrei|serve|bisogna|ancora|piu|farla|farlo|essere|che|sia|to|want) ?){0,3}$|\b(?:se|if) (?:(?:la|lo|l'|io|noi|tu|me|mi|ci|si|i|we|canzone|brano) ?){0,3}$")
_GIA_FATTO = re.compile(r"\b(?:ho|hai|ha|abbiamo|avete|hanno|avevo|aveva|avevamo|e'|e|era|erano|have|has|had|already|gia|been) (?:(?:\w+) ){0,3}?$")
_COM_E_ORA = re.compile(r"\b(?:e'|e|era|sta|suona|is|was) (?:\w+ ){0,1}?$")
_CHI_LO_FA = re.compile(r"\b(?:canzone|brano|pezzo|melodia|voce|musica|chitarra|basso|tonalita|che|si|song|it) $")
_SI_DOMANDA = re.compile(r"(?:^|[,:;] ?)(?:(?:ma|e|jack|scusa|senti|dimmi|allora|ciao),? )?(?:(?:come|quando|dove|chi|cosa|che (?:accord|not[ae]|tonalit|effett|succed|differenz|tast|cos)\w*|in che|quant\w|quale|quali|e' (?:giust|ver|normal|possibil|meglio)\w*|e (?:giusto|vero|normale|possibile|meglio)|conviene|serve|secondo te|what|which|when|does|is it)\b.*\?|(?:perche|come mai|why)\b)")
# «Un tono sotto» senza «abbassa»: e' una richiesta solo se la vuole («la vorrei un tono sotto») o se dice soltanto quello («la canzone un tono sotto, grazie»). «Quella un tono sotto che abbiamo fatto ieri», «la versione un tono sotto l'ho gia' stampata»,
# «Marco la canta un tono sopra» raccontano di un'altra (2/1/2027)
_LA_VUOLE = re.compile(r"\b(?:vogli\w+|vorre\w+|preferi(?:rei|sco|amo|remmo)|serv(?:e|ono|irebbe)|(?:ri)?fa(?:i|mm(?:i|el[aeoi])|ll[aeoi])|da(?:mm(?:i|el[aeoi])|i)|(?:prepara|metti|scrivi|riscrivi|trascrivi)(?:mi|mel[aeoi]|l[aeoi])?|(?:mi|me l[aeoi]|ce l[aeoi]|ci) (?:fai|dai|metti|prepari|scrivi|riscrivi|rifai|trascrivi|porti|passi)|bisogno|(?<!gia )(?:trasport|port|spost|pass|tir|cal|abbass|alz)(?:i|ami|al[aeoi]|amel[aeoi]|are|arl[aeoi]|armel[aeoi]|iamo|iamola)|trasporta|traspon(?:i|imi|ila|ere)|(?:va|vanno|andrebbe) \w+at[aeoi]|make|want|need|give|write)\b")
_CHE_C_E_GIA = re.compile(r"\b(?:quell[aeo]|che (?:ho|hai|abbiamo|ha|hanno|c'e|era|e)|dic[eo]|dicono|secondo|ieri|gia|canta|cantano|cantava|suona|suonano|fa la)\b")
_SOLO_QUESTO = re.compile(r"(?:(?:ciao|jack|ok|allora|senti|ecco|per favore|e|la|le|il|lo|gli|i|l'|mia|mio|di|tutt[aoi]|stess[ao]|canzon[ei]|accordi|brano|pezzo|melodia|tonalita|version[ei]|trasposta|spostat[aoi]|portat[aoi]|abbassat[aoi]|alzat[aoi]|the|song|chords) ?|[,:] ?)*")
_E_POI_BASTA = re.compile(r" ?(?:$|[.,;!?\n:)]|(?:e|ed|per|cosi|in|con|senza|rispetto|di|del|della|dell'|grazie|se|perche|che (?:non|cosi|poi)|ma|sul|sulla|and|please|so|for) ?)")
MASSIMO = 400_000


def _quanti(x: str) -> int:
    x = x.strip()
    if x in ("mezzo tono", "semitono", "un semitono", "mezzo semitono") or re.fullmatch(r"(?:a |one )?(?:half (?:a )?)(?:step|tone)|a half (?:step|tone)|(?:a |one )?semitone", x):
        return 1
    numero = next((n for p, n in (("quattro", 4), ("cinque", 5), ("sei", 6), ("due", 2), ("two", 2), ("tre", 3), ("three", 3)) if x.startswith(p)), int(m[0]) if (m := re.match(r"\d{1,2}", x)) else 1)
    return numero if "semiton" in x or "half" in x else numero * 2 + ("e mezzo" in x)


def _accordo(t: str, lingua: str) -> re.Match | None:
    return _UNO[lingua].fullmatch(t)


def _nudo(t: str) -> tuple[str, str, str]:
    """«(Re7)» → ( Re7 )"""
    m = re.fullmatch(r"(\(?)(.*?)([),;*.…]{0,3})", t)
    davanti, dentro, dietro = m[1], m[2], m[3]
    if dietro.startswith(")") and "(" in dentro and not davanti:   # «Re7(9)»
        return davanti, dentro + ")", dietro[1:]
    return davanti, dentro, dietro


def _leggi(t: str, lingua: str) -> list[re.Match]:
    """Gli accordi di un pezzo solo: «La4/7» uno, «Re-Sol-La-Re» quattro. [] = non sono accordi."""
    if a := _accordo(t, lingua):
        return [a]
    aa = [_accordo(x, lingua) for x in _FRA_DUE[lingua].split(t)[::2]]
    return aa if len(aa) > 1 and all(aa) else []


def _spostato(t: str, lingua: str, nuovo) -> str:
    """Lo stesso pezzo con gli accordi nuovi: fra l'uno e l'altro resta quello che c'era."""
    if a := _accordo(t, lingua):
        return nuovo(a)
    return "".join(x if n % 2 else nuovo(_accordo(x, lingua)) for n, x in enumerate(_FRA_DUE[lingua].split(t)))


def _pezzi(riga: str, lingua: str) -> list[tuple[int, str, list[re.Match]]] | None:
    """[(colonna, com'e' scritto, i suoi accordi)] se e' una riga di accordi, se no None."""
    if len(riga) > 400 or not riga.strip():
        return None
    da = m.end() if (m := _ETICHETTA.match(riga)) else 0
    lato = _A_LATO.search(riga, da)
    fine = lato.start() if lato and not _leggi(lato[0].strip()[1:-1], lingua) else len(riga)
    fuori, accordi, parole, punti = [(0, riga[:da].rstrip(), [])] if da else [], [], fine < len(riga), False
    for p in re.finditer(r"\S+", riga[da:fine]):
        aa = _leggi(_nudo(p[0])[1], lingua)
        if not aa and not _ALTRO.fullmatch(p[0]) and not (fuori and fuori[-1][2] and _COME_SUONA.fullmatch(p[0])):
            if not _UNA_PAROLA.fullmatch(p[0]):
                return None
            parole = True
        fuori.append((da + p.start(), p[0], aa))
        accordi += [a[0] for a in aa]
        punti = punti or bool(aa) and p[0][-1] in ".…"
    if not accordi:
        return None
    nomi = [x.capitalize() for x in accordi]
    nudi = not da and "   " not in riga.strip() and set(nomi) <= set(_ITA)   # solo «La», «Si», «Mi»: possono essere parole
    if nudi and (len(nomi) > 1 and len(set(nomi)) == 1 or len(nomi) > 2 and tuple(nomi) == _ITA[:len(nomi)] or punti):   # «La La La», «Do Re Mi Fa», «Si...»: si canta
        return None
    if set(nomi) <= {"La", "Si", "Mi"} and "   " not in riga.strip() and (da and not _SEZIONE.match(riga) or not da and "," in riga):   # «Mi disse: La Si», «Si, La»
        return None
    if parole and not da and len(set(accordi)) < 2:   # «La (notte)»
        return None
    if fine < len(riga):
        fuori.append((fine + 1, riga[fine + 1:].rstrip(), []))
    return fuori


def _non_letta(riga: str, lingua: str) -> bool:
    """Una riga che resta com'era, ma con dentro due accordi o piu': «Re, Sol e poi La», «Finale: Re Sol La x2 sfumando». Si dice, e non si tocca: «Si vola, Mi dici» sono parole (2/1/2027)."""
    if len(riga) > 400:
        return False
    da = m.end() if (m := _ETICHETTA.match(riga)) else 0
    pezzi = [p for p in riga[da:].split() if re.search(r"\w", p)]
    letti = [[a[0] for a in _leggi(_nudo(p)[1].rstrip(":"), lingua)] for p in pezzi]
    accordi = [x for aa in letti for x in aa]
    if len(set(accordi)) > 1:
        sicuri = [x for x in accordi if x.capitalize() not in _ITA and x not in _ING]
        if len(sicuri) > 1 or da and _SEZIONE.match(riga) and 2 * len(accordi) >= len(pezzi) or all(aa or _DI_CONTORNO.fullmatch(p.strip("().,;:!")) for p, aa in zip(pezzi, letti)):
            return True
    if len({x for x in _TONDE.findall(riga) if _leggi(x, lingua)}) > 1:   # «(Re)La sera (Sol)scende»
        return True
    altra = _pezzi(riga, "ing" if lingua == "ita" else "ita")   # una riga coi nomi inglesi in mezzo a una canzone coi nomi italiani
    return bool(altra) and len({a[0] for _c, _t, aa in altra for a in aa}) > 1 or "  " in riga.strip() and len(set(pezzi)) > 1 and all(p.islower() and _accordo(p.capitalize(), "ita") for p in pezzi)


def _che_lingua(righe: list[str]) -> str:
    conta = {k: sum(len(aa) for r in righe if (p := _pezzi(r, k)) for _c, _t, aa in p) + sum(len(_leggi(x, k)) for r in righe for x in _PARENTESI.findall(r)) for k in _UNO}
    vince = max(conta, key=lambda k: conta[k])
    return vince if conta[vince] >= 2 else ""


def _nota(nome: str, segno: str) -> tuple[int, int]:
    """(la lettera 0-6, i semitoni da Do)"""
    n = nome.capitalize()
    k = _ITA.index(n) if n in _ITA else _ING.index(nome.upper())
    return k, (_NATURALI[k] + _SEGNO.get((segno or "").strip(), 0)) % 12


def _scrivi(nome: str, segno: str, lettere: int, semi: int, diesis: bool) -> str:
    k, suono = _nota(nome, segno)
    nuovo, nota = (suono + semi) % 12, (k + lettere) % 7
    diff = (nuovo - _NATURALI[nota] + 6) % 12 - 6
    if abs(diff) > 1 or (nota, diff) in ((2, 1), (6, 1), (0, -1), (3, -1)):   # Mi#, Si#, Dob, Fab, e i doppi: col nome che si legge
        nota, diff = next((i, 0) for i in range(7) if _NATURALI[i] == nuovo) if nuovo in _NATURALI else next((i, 1) for i in range(7) if _NATURALI[i] + 1 == nuovo) if diesis else next((i, -1) for i in range(7) if (_NATURALI[i] - 1) % 12 == nuovo)
    nomi = _ITA if nome.capitalize() in _ITA else _ING
    return (nomi[nota].upper() if nome.isupper() and len(nome) > 1 else nomi[nota].lower() if nome.islower() else nomi[nota]) + _SCRITTO[diff].replace("#", "♯" if segno == "♯" else "#").replace("b", "♭" if segno == "♭" else "b")


_MAGGIORI, _MINORI = {0: 0, 1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3, 7: 4, 8: 5, 9: 5, 10: 6, 11: 6}, {0: 0, 1: 0, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3, 7: 4, 8: 4, 9: 5, 10: 6, 11: 6}   # come si chiama di solito la tonalita': Mib maggiore, ma Sol# minore


def _tonica(righe: list[str], lingua: str) -> tuple[str, str, bool] | None:
    """(la nota, il segno, minore): quella scritta, se no l'accordo con cui comincia o finisce."""
    for r in righe[:40]:
        if m := _TONALITA.match(r):
            if (a := _UNO["ita"].match(m[2].capitalize()) or _UNO["ing"].match(m[2][:1].upper() + m[2][1:])) and a[1]:
                return a[1], a[2] or "", bool(re.search(r"(?i)\bmin", r[m.end():]) or m[2][-1:] in "m-")
    tutti = [a for r in righe for _c, _t, aa in _pezzi(r, lingua) or [] for a in aa] + [a for r in righe for x in _PARENTESI.findall(r) for a in _leggi(x, lingua)]
    if not tutti:
        return None
    primo, ultimo = tutti[0], tutti[-1]
    a = ultimo if sum(x[1] == ultimo[1] and x[2] == ultimo[2] for x in tutti) >= sum(x[1] == primo[1] and x[2] == primo[2] for x in tutti) else primo
    return a[1], a[2] or "", bool(re.match(r"m(?!aj)|-|min", a[3] or ""))


def _solo_il_titolo(davanti: str) -> bool:
    """«La canzone barche un tono sotto»: davanti c'e' solo di che canzone si parla."""
    m = _SOLO_QUESTO.match(davanti)
    return len(davanti[m.end():].split()) <= (3 if re.search(r"\b(?:canzon[ei]|accordi|brano|pezzo|song|chords)\b", m[0]) and not re.search(r"(?:\b(?:la|lo|li|le|l'|mi|ti|si|ci) \w+|ndo|\b(?:ha|ho|e'|viene|va|sta|sembra|suona|canta|\w+ava|\w+eva))\b", davanti[m.end():]) else 0)


def _lo_chiede(piano: str, m: re.Match) -> bool | None:
    """Questo «abbassa di un tono» e' una richiesta? None = si', ma per un pezzo solo della canzone."""
    da, a = m.start(), m.end()
    prima, detto = piano[max(0, da - 80):da], m[0]
    inizio = max(prima.rfind(x) for x in ".!?\n")
    frase = prima[inizio + 1:].strip() + " " + detto + re.split(r"(?<=[.!?\n])", piano[a:a + 200], maxsplit=1)[0]
    fatto = re.match(rf"{_VERBI_CHE_MUOVONO}\w*(?:at|ut|it|es|ost|ess|ed)[oaie]?\b", detto)
    if _NON_ADESSO.search(prima) or fatto and _GIA_FATTO.search(prima) or not re.match(_VERBI_CHE_MUOVONO, detto) and _COM_E_ORA.search(prima) \
            or re.match(r"(?:cala|abbassa|alza|porta|sposta|trasporta|passa|cambia)\b", detto) and _CHI_LO_FA.search(prima) or _SI_DOMANDA.search(frase.strip()) \
            or fatto and re.match(r" (?:l'|la |le |li )?(?:ho|hai|ha|abbiamo|hanno|e'|era) ", piano[a:a + 20]):   # «la canzone abbassata di un tono l'ho buttata»
        return False
    if not re.match(_VERBI_CHE_MUOVONO, detto):
        davanti = re.split(r"[;:.!?\n]", prima)[-1]
        dietro = re.split(r"[;:.!?\n]", piano[a:a + 120])[0]
        if _CHE_C_E_GIA.search(davanti) or not (_E_POI_BASTA.match(piano[a:a + 40]) and (_LA_VUOLE.search(davanti) or _solo_il_titolo(davanti)) or re.search(r", (?:me la (?:fai|prepari|scrivi)|fammela|la vorrei|la voglio)\b", dietro)):
            return False
    vicino = re.split(r"[,;:.!?\n(]| (?:ma|pero|perche|cosi|siccome|visto|dato|tanto|e poi) ", prima)[-1] + detto + re.split(r"[,;:.!?\n(]| (?:ma|pero|perche|cosi|siccome|visto|dato|tanto|e poi) ", piano[a:a + 120], maxsplit=1)[0]
    return None if re.search(rf"\b{_UNA_PARTE}\b", vicino) else True


def di_quanto(chiesto, testo="") -> tuple[int, int] | None:
    """(i semitoni, di quante lettere si sposta il nome): «un tono sotto» da Re → (-2, -1). None = non si capisce, o non e' per tutta la canzone."""
    piano = re.sub(r"\s+", " ", liscio(str(chiesto or "")[:6000])).replace("piu'", "piu").replace("tonalita'", "tonalita").replace("giu'", "giu").replace("’", "'")
    righe = str(testo or "")[:MASSIMO].replace("\r\n", "\n").split("\n")
    if re.search(r"\b(?:alz|abbass|cal)\w+ di (?:mezzo|poco|un po'?)(?! ton| semi)(?!\w)", piano) or not _PARLA.search(piano) or _SOLO_UN_PEZZO.search(piano) or _LASCIA_UNA_PARTE.search(piano) or not (lingua := _che_lingua(righe)) or not (tonica := _tonica(righe, lingua)):
        return None
    lettera, suono = _nota(tonica[0], tonica[1])
    giu_, su_, in_ = ([(m, _lo_chiede(piano, m)) for m in cerca.finditer(piano)] for cerca in (_GIU, _SU, _IN_NOTA))
    if any(come is None for _m, come in giu_ + su_ + in_):
        return None
    trovati = {-_quanti(m[1] or m[2]) for m, come in giu_ if come} | {_quanti(m[1] or m[2]) for m, come in su_ if come}
    verso = {(_nota(m[1] if m[1] in ("do", "re", "mi", "fa", "sol", "la", "si") else m[1].upper(), (m[2] or "").strip().replace("sharp", "diesis").replace("flat", "bemolle"))) for m, come in in_ if come}
    if not trovati and len(verso) == 1:
        k, arrivo = verso.pop()
        di = (arrivo - suono + 6) % 12 - 6
        giu, su = bool(re.search(r"\b(?:troppo alt\w|abbass\w+|piu bass\w|giu)\b", piano)), bool(re.search(r"\b(?:troppo bass\w|alz\w+|piu alt\w)\b", piano))
        di = di - 12 if giu and not su and di > 0 else di + 12 if su and not giu and di < 0 else di
        return (di, (k - lettera) % 7) if di else None
    if len(trovati) != 1 or len(verso) > 1 or not 0 < abs(di := trovati.pop()) < 12:
        return None
    arrivo = (suono + di) % 12
    if verso and next(iter(verso))[1] != arrivo:
        return None
    return di, ((_MINORI if tonica[2] else _MAGGIORI)[arrivo] - lettera) % 7


def sposta(testo, di: tuple[int, int]) -> dict:
    """{"testo", "quanti", "tonalita": (prima, dopo), "a_mano": le righe che un programma non sa spostare}. {} = accordi non ce n'e'."""
    semi, lettere = di
    grezzo = str(testo or "")
    righe = grezzo.replace("\r\n", "\n").split("\n")
    if len(grezzo) > MASSIMO or not (lingua := _che_lingua(righe)) or not (tonica := _tonica(righe, lingua)):
        return {}
    arrivo = _scrivi(tonica[0], tonica[1], lettere, semi, True)
    diesis = arrivo[-1:] not in "b♭" and not (arrivo in ("Fa", "F") and not tonica[2] or arrivo in ("Re", "Sol", "Do", "Fa", "D", "G", "C", "F") and tonica[2])
    nuovo = lambda a: _scrivi(a[1], a[2] or "", lettere, semi, diesis) + a[3] + (f"/{_scrivi(a[5], a[6] or '', lettere, semi, diesis)}" if a[4] else "")  # noqa: E731
    fuori, quanti, a_mano = [], 0, []
    for r in righe:
        if m := _TONALITA.match(r):
            if a := _UNO["ita"].match(m[2].capitalize()) or _UNO["ing"].match(m[2][:1].upper() + m[2][1:]):
                fuori.append(r[:m.end(1)] + _scrivi(a[1], a[2] or "", lettere, semi, diesis) + m[2][len(a[1]) + len(a[2] or ""):] + r[m.end():])
                continue
        if _TABLATURA.search(r):
            a_mano.append(r.strip()[:60])
            fuori.append(r)
            continue
        if not (pezzi := _pezzi(r, lingua)):
            def dentro(m: re.Match) -> str:
                nonlocal quanti
                if not (aa := _leggi(m[1], lingua)):
                    return m[0]
                quanti += len(aa)
                return f"[{_spostato(m[1], lingua, nuovo)}]"
            fuori.append(_PARENTESI.sub(dentro, r))
            if fuori[-1] == r and _non_letta(r, lingua):
                a_mano.append(r.strip()[:60])
            continue
        riga, sta_a = "", 0
        for colonna, scritto, aa in pezzi:   # sotto a «Intro:» non si canta: li' restano gli spazi che c'erano
            if "\t" in r:   # coi TAB le colonne le fa chi lo apre: resta ogni spazio che c'era
                riga += r[sta_a:colonna]
            else:
                riga += " " * (max(1, colonna - sta_a) if not pezzi[0][2] and pezzi[0][1][-1:] in (":", "=") else max(1, colonna - len(riga))) if riga else " " * colonna
            sta_a = colonna + len(scritto)
            if aa:
                davanti, dentro_, dietro = _nudo(scritto)
                scritto, quanti = f"{davanti}{_spostato(dentro_, lingua, nuovo)}{dietro}", quanti + len(aa)
            riga += scritto
        fuori.append(riga)
    if not quanti:
        return {}
    minore = " minore" if tonica[2] else ""
    return {"testo": "\n".join(fuori), "quanti": quanti, "tonalita": (f"{tonica[0]}{tonica[1]}{minore}", f"{arrivo}{minore}"), "a_mano": a_mano}


def _accordi(testo) -> list[str]:
    righe = str(testo or "")[:MASSIMO].replace("\r\n", "\n").split("\n")
    lingua = _che_lingua(righe)
    return [a[0] for r in righe for _c, _t, aa in (_pezzi(r, lingua) or []) for a in aa] + [a[0] for r in righe for x in _PARENTESI.findall(r) for a in _leggi(x, lingua)] if lingua else []


def _come(di: int) -> str:
    n = abs(di)
    return ("mezzo tono" if n == 1 else "un tono" if n == 2 else "un tono e mezzo" if n == 3 else f"{n // 2} toni" + (" e mezzo" if n % 2 else "")) + (" sotto" if di < 0 else " sopra")


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """La canzone gia' pronta, e come si scrive. Una sola volta, e solo se di canzoni con gli accordi ne ha letta una."""
    if stato.get("file_preparato") or stato.get("tonalita_pronta") or not _PARLA.search(liscio(str(chiesto or "")[:6000])):
        return ""
    buoni = [(d, t, di) for d, letto in testi.items() if (t := str(letto or "").partition("\n\n(Testo scritto da altri")[0]) and (di := di_quanto(chiesto, t))]
    if len(buoni) != 1 or not (c := sposta(buoni[0][1], buoni[0][2])):
        return ""
    dove, _t, di = buoni[0]
    nome, _p, tipo = re.split(r"[\\/]", dove)[-1].rpartition(".")
    lo_stesso = revisioni_pronte._li_sopra(chiesto)   # solo con un ordine chiaro: «evita di sovrascriverla» scriveva sopra all'originale (2/1/2027)
    stato["tonalita_pronta"] = _accordi(c["testo"])
    stato["tonalita_di"] = {"nome": liscio(re.split(r"[\\/]", dove)[-1]).replace("_", " "), "capo": liscio(" ".join([r for r in _t[:2000].split("\n") if r.strip()][:5])), "testo": _t, "arrivo": c["tonalita"][1].split(" ")[0], "li_sopra": lo_stesso}
    testa = (f"\n\nCANZONE GIA' SPOSTATA da Jack con un programma: {dove}, {_come(di[0])} (da {c['tonalita'][0]} a {c['tonalita'][1]}), {c['quanti']} accordi uno per uno, ognuno sopra alla sua sillaba; le parole sono identiche. Gli accordi non rifarli tu."
             + (f" Queste righe invece un programma non le sa spostare (tablature, diteggiature, accordi in mezzo alle parole): sono rimaste com'erano, nella tonalita' di prima. Dillo all'utente: {'; '.join(c['a_mano'][:5])}{' …' if len(c['a_mano']) > 5 else ''}." if c["a_mano"] else ""))
    if tipo.lower() in ("txt", "md", "cho", "chordpro", "pro", "crd"):
        stato["file_preparato"] = {"testo": c["testo"], "righe": [], "campi": [], "segno": ";", "note": [], "saltate": []}
        scrive = dove if lo_stesso else f"{dove[:len(dove) - len(tipo) - 1]} - {_come(di[0])}.{tipo}"
        return (f"{testa} Scrivila con pc_file_cambia {{\"azione\": \"scrivi\", \"file\": [\"{scrive}\"], \"testo\": \"FILE PREPARATO\"{', \"sostituisci\": true' if lo_stesso else ''}}}: al posto di quelle due parole Jack mette tutta la canzone"
                + ("" if lo_stesso else ", e quella di prima resta com'e' (se l'utente ha detto un altro nome o un'altra cartella, metti quelli)") + f".\nComincia cosi':\n{c['testo'][:500]}")
    return f"{testa} Copiala com'e', riga per riga, con gli spazi davanti agli accordi (in un Word serve un carattere a larghezza fissa, se no gli accordi si spostano):\n{c['testo'][:12_000]}"


_DICE_SPOSTATA = re.compile(r"\b(?:ton[oi]|semiton[oi]|sotto|sopra|bass[aoe]|alt[aoe]|abbassat\w|alzat\w|trasport\w+|traspost\w|spostat\w|cal(?:ata|ato)|piu (?:giu|su)|lower|higher|down|up|transposed|in (?:do|re|mi|fa|sol|la|si|[a-g])(?:[#b]| diesis| bemolle| minore| maggiore|m)?)\b")
_DICE_DI_PRIMA = re.compile(r"\b(?:original\w*|di prima|vecchi[ao]|copia|backup|com'era)\b")


def _nomi_del_file(a: dict) -> list[str]:
    detti = [x for k in ("file", "nome", "titolo") for x in (a.get(k) if isinstance(a.get(k), list) else [a.get(k)]) if isinstance(x, str) and x.strip()]
    return [liscio(re.split(r"[\\/]", x.strip())[-1]).replace("_", " ") for x in detti]


def _si_dice_spostata(nomi: list[str], testo: str, di: dict) -> bool:
    """Il file dice di essere la versione spostata: nel nome («barche bassa», «un tono sotto»), nel titolo, nella tonalita' scritta, o perche' va al posto dell'originale che si doveva spostare."""
    suo = set(re.findall(r"\w+", di["nome"] + " " + di["capo"]))   # «Bassa marea»: quel «bassa» e' della canzone
    titolo = [liscio(r) for r in testo[:2000].split("\n") if r.strip()][:3]
    if any(_DICE_DI_PRIMA.search(x) for x in nomi):
        return False
    if di["li_sopra"] and di["nome"] in nomi:
        return True
    for x in [*nomi, *(t for t in titolo if len(t) < 80)]:
        x = re.sub(r"\.\w{2,8}$", "", x)
        if any(m[0] not in suo for m in _DICE_SPOSTATA.finditer(x)):
            return True
    m = next((m for r in testo[:4000].split("\n") if (m := _TONALITA.match(r))), None)
    return bool(m) and re.sub(r"[m-]$", "", liscio(m[2])) == liscio(di["arrivo"])

def fermo(stato: dict, a: dict) -> str:
    """Il file dice di essere la canzone spostata, e gli accordi sono ancora quelli vecchi, o uno non torna. La copia dell'originale, un ritornello in piu', il foglietto con gli accordi da sapere passano. Una volta sola per documento: la stessa chiamata ripetuta passa (2/1/2027)."""
    giusti, di = stato.get("tonalita_pronta"), stato.get("tonalita_di")
    if not giusti or not di or not isinstance(a, dict) or not isinstance(testo := a.get("testo"), str) or "FILE PREPARATO" in testo or len(suoi := _accordi(testo)) < 2 or suoi == giusti:
        return ""
    nomi, detti = _nomi_del_file(a), stato.setdefault("tonalita_detta", [])
    quale = nomi[0] if nomi else ""
    if quale in detti or not _si_dice_spostata(nomi, testo, di):
        return ""
    if len(suoi) == len(giusti):
        diversi = [f"«{s}» invece di «{g}»" for s, g in zip(suoi, giusti) if s != g][:4]
    elif not _ci_sono(giusti, suoi) and _ci_sono(_accordi(di["testo"]), suoi):
        diversi = ["sono ancora quelli di prima"]
    else:   # una strofa in meno, un ritornello in piu': lo ha chiesto l'utente
        return ""
    detti.append(quale)
    return ("NON SCRITTO ANCORA: gli accordi non sono quelli calcolati dal programma (" + "; ".join(diversi) + ")." + (" Rifai la stessa chiamata con \"testo\": \"FILE PREPARATO\": Jack ci mette tutta la canzone, con gli accordi giusti e al loro posto."
            if stato.get("file_preparato") else " Copiali da quelli gia' pronti.") + " Se l'utente ha chiesto proprio cosi', ripeti la chiamata com'era.")


def _ci_sono(quali: list[str], dove: list[str]) -> bool:
    """La stessa fila di accordi, dentro a una piu' lunga, o almeno i primi due terzi."""
    fila, n = "\0" + "\0".join(dove) + "\0", max(2, len(quali) * 2 // 3)
    return "\0" + "\0".join(quali[:n]) + "\0" in fila
