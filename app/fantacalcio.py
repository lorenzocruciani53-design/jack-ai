"""«I conti della giornata dodici toccano a me: dimmi i punti di ogni squadra e aggiorna la classifica» (2/1/2027).

Le regole stanno in un Word, le formazioni in un testo, i voti in un CSV e la classifica in un Excel. Un'AI somma undici voti a mente e sbaglia, dalla panchina fa entrare anche chi il voto non ce l'ha, e a pari punti lascia l'ordine di prima. I conti li fa il programma, con le regole scritte nel loro file:
- regole(testo):              quanto vale ogni cosa, e "dette": quali erano scritte davvero. Le altre sono le solite, e si dice;
- formazioni(testo):          chi gioca contro chi, i titolari e la panchina in ordine;
- voti(testo), classifica(testo): le due tabelle, con le colonne in qualunque ordine e con qualunque nome;
- giornata(r, f, v):          punti, gol, cambi e risultati, e i "dubbi";
- aggiorna(c, partite, r):    le righe nuove della classifica, gia' in ordine;
- nota(testi, chiesto):       tutto il conto gia' fatto, per chi legge i documenti;
- tabella_nuova(testi, chiesto): la classifica intera, da scrivere nel file.
Quello che manca non si inventa: diventa un dubbio scritto. I punti sono Decimal: mezzo punto decide una partita. Solo regole, sta sul server."""
from __future__ import annotations

import csv
import difflib
import re
from decimal import Decimal, InvalidOperation

from .quale_riga import liscio

_D = Decimal
_UNITA = "zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove".split()
_DECINE = {20: "venti", 30: "trenta", 40: "quaranta", 50: "cinquanta", 60: "sessanta", 70: "settanta", 80: "ottanta", 90: "novanta"}


def _in_parole() -> dict[str, int]:
    fuori = {p: i for i, p in enumerate(_UNITA)}
    for d, p in _DECINE.items():
        fuori[p] = d
        for u in range(1, 10):
            fuori[(p[:-1] if u in (1, 8) else p) + _UNITA[u]] = d + u
    return fuori


_PAROLE = _in_parole()
_ORDINALI = {p: i for i, p in enumerate("prima seconda terza quarta quinta sesta settima ottava nona decima".split(), 1)} | {
    (p if p.endswith(("tre", "sei")) else p[:-1]) + "esima": n for p, n in _PAROLE.items() if 10 < n < 60}

# ---------------------------------------------------------------- che cosa chiede
_FANTA = re.compile(r"\bfanta(?:calcio|lega|campionato|squadr[ae]|punt[oi]|vot[oi])?\b")
_LEGA = re.compile(r"\b(?:lega|giornata)\b")
_SCHIERATI = re.compile(r"\b(?:formazion[ei]|vot[oi]|panchin[ae])\b")
_CHIEDE = re.compile(r"\bpunt(?:i|egg\w{1,3})\b|\brisultat[oi]\b|\bclassific\w{1,6}|\b(?:com'e'?|come (?:e'?|sono|siamo)) (?:finit|andat|mess)\w|\bchi (?:ha vinto|ha perso|vince|e'? (?:prim|in testa|davanti))|\bcont(?:i|eggi) (?:d\w{1,5} )?(?:giornata|fanta\w*|partite|lega|campionato|squadre)|\bcalcol(?:a|ami|are|i|ale)\b")
_FORTE = re.compile(r"\baggiorn\w{1,8}|\bcalcol(?:a|ami|are|i|ale)\b|\bquanti punti (?:ha|hanno|ho|abbiamo|fa|fanno)\b|\brisultat[oi]\b|\bfa(?:i|mmi|re) i conti\b|\b(?:com'e'?|come (?:e'?|sono)) finit\w")
# «chi mi consigli da schierare?» e' un consiglio, non un conto
_CONSIGLIO = re.compile(r"\bconsigl\w{1,8}|\bschier(?:o|are|erei|eresti|iamo)\b|\bchi (?:metto|compro|prendo|faccio giocare|mi conviene|gioca|tolgo)\b|\basta\b|\bquotazion\w|\bsvincolat\w|\bcome (?:funziona|si (?:gioca|calcola\w{0,2}|fa|fanno|conta\w{0,2}))\b")
_UN_APP = re.compile(r"\b(?:crea\w{0,4}|costrui\w{1,6}|fa(?:i|mmi|re)|scriv\w{1,5}|programma\w{0,4}|vorrei|voglio) (?:un |una |un'|il |la |l')?(?:app|applicazione|sito|gioco|programma|programmino|pagina web)\b")
_NON_E_LUI = re.compile(r"\belezion\w|\belettoral\w|\bseggi\w{0,2}\b|\bsondagg\w|\bpartiti\b|\bcandidat\w|\bscuola\b|\bscolastic\w|\bverific(?:a|he)\b|\balunn\w|\bcompit[oi]\b")


def _piano(t, quanti: int = 200_000) -> str:
    return re.sub(r"[ \t\xa0]+", " ", liscio(str(t or "")[:quanti])).replace("piu'", "piu")


def vuole(chiesto) -> bool:
    """Parla di fantacalcio, e vuole punti, risultati o classifica. «Chi mi consigli da schierare?» no."""
    p = _piano(chiesto, 6000)
    if not (_FANTA.search(p) or _LEGA.search(p) and _SCHIERATI.search(p) and not _NON_E_LUI.search(p)):
        return False
    if _UN_APP.search(p) or not _CHIEDE.search(p):
        return False
    return bool(_FORTE.search(p) or not _CONSIGLIO.search(p))


def _numero_giornata(t) -> int | None:
    """«giornata dodici», «12a giornata», «dodicesima giornata»."""
    p = _piano(t, 20_000)
    for m in re.finditer(r"\bgiornata (?:n\.? ?|numero )?(\d{1,2}|[a-z]{3,16})\b", p):
        if 0 < (n := int(m[1]) if m[1].isdigit() else _PAROLE.get(m[1], 0)) < 60:
            return n
    for m in re.finditer(r"\b(\d{1,2}) ?[a^ª°]? giornata\b|\b([a-z]{5,18}) giornata\b", p):
        if 0 < (n := int(m[1]) if m[1] else _ORDINALI.get(m[2], 0)) < 60:
            return n
    return None


# ---------------------------------------------------------------- le regole
_SOLITE = {"gol": _D(3), "gol_ruolo": {}, "gol_subito": _D(-1), "gol_subito_ogni": 1, "solo_espulsione": None, "assist": _D(1), "ammonizione": _D("-0.5"), "espulsione": _D(-1), "rigore_parato": _D(3), "rigore_sbagliato": _D(-3), "rigore_segnato": None, "autogol": _D(-2),
           "imbattuto": _D(0), "casa": _D(0), "fuori": _D(0), "soglia": _D(66), "passo": _D(6), "soglie": [_D(66)], "stretta": False, "cambi": 3, "panchina": "stesso ruolo", "voto_ufficio": None, "ufficio_ruolo": {},
           "ammonito_sv": None, "espulso_sv": None, "vittoria": _D(3), "pareggio": _D(1), "sconfitta": _D(0), "criterio": ["differenza", "gol_fatti"]}
_IN_MENO = ("gol_subito", "ammonizione", "espulsione", "rigore_sbagliato", "autogol")
_COSE = re.compile(
    r"(?P<imbattuto>\bport(?:iere|a) (?:imbattut|inviolat)\w|\bimbattibilita\b|\bclean sheet\b|\b(?:senza (?:subire|prendere)|non (?:subisce|prende|incassa)) (?:nessun |alcun )?gol\b)"
    r"|(?P<rigore_parato>\brigor[ei] (?:\w{1,8} )?parat\w|\bpara (?:un |il )?rigore)"
    r"|(?P<rigore_sbagliato>\brigor[ei] (?:\w{1,8} )?(?:sbagliat|fallit)\w|\b(?:sbaglia|fallisce) (?:un |il )?rigore)"
    r"|(?P<rigore_segnato>\bgol su rigore|\brigor[ei] (?:segnat|realizzat|trasformat)\w)"
    r"|(?P<gol_subito>\b(?:gol|goal|ret[ei]) (?:che )?(?:subi|pres|prend|incass)\w{1,6})"
    r"|(?P<autogol>\bauto ?-?(?:gol|goal|ret[ei])\b)"
    r"|(?P<altro>\bassist (?:da fermo|soft|gold|su palla ferma)|\b(?:gol|goal|rete)[ -](?:(?:(?:della|del|per la|per il|che (?:vale|decide|da) (?:la|il)) )?(?:vittoria|pareggio|partita|sorpasso)\b|decisiv\w)|\bdoppia ammonizione)"
    r"|(?P<assist>\bassist\b)"
    r"|(?P<espulsione>\bespul\w{2,6}|\b(?:cartellin[oi] )?ross[oi]\b)"
    r"|(?P<ammonizione>\bammoni\w{2,6}|\b(?:cartellin[oi] )?giall[oi]\b)"
    r"|(?P<fuori>\bfuori casa\b|\bin trasferta\b|\b(?:gioca|squadra) fuori\b|\bospiti\b)"
    r"|(?P<casa>\bfattore campo\b|\bcampo neutro\b|\bcasa\b(?! (?:di|mia|sua|nostra|loro|del|della|dello)\b)(?! d'))"
    r"|(?P<sconfitta>\bsconfitt[ae]\b|\b(?:chi|che|se|quando) (?:si )?perde\b(?! [1-9])|\bperdent[ei]\b|\b(?:partita|gara) persa\b)"
    r"|(?P<vittoria>\bvittori[ae]\b|\bvinc(?:e|ente|itore|itrice)\b|\b(?:partita|gara) vinta\b)"
    r"|(?P<pareggio>\bparegg\w{1,4}|(?<!a )(?<!di )\bpari\b(?! punti| merito))"
    r"|(?P<gol>\b(?:gol|goal)\b|\bret[ei]\b)"
    r"|(?P<P>\bportier[ei]\b)|(?P<D>\bdifensor[ei]\b)|(?P<C>\bcentrocampist[aie]\b)|(?P<A>\battaccant[ei]\b|\bpunt[ae]\b)"
    r"|(?P<niente>\b(?:niente|nulla|nessun punto)\b)"
    r"|(?<![\w.,/])(?P<segno>[+\-–−] ?|piu |meno )?(?P<n>\d{1,3}(?:\.\d{1,2})?)(?![\w/]|\.\d)")
# dopo un numero che vale dei punti: «5 euro», «2 caffe'», «3 cambi» non lo sono
_DOPO = re.compile(r"\s{0,2}(?:$|[^\w\s]|(?:punt|pt|ciascun|bonus|malus|difens|centrocamp|attacc|portier)|(?:a testa|a|ad|al|alla|ai|agli|per|in|e|ed|se|su|da|dal|di|il|la|lo|le|i|gli|l|ogni|un|una|chi|quando|mentre|invece|meno|piu|con|quell[oi])\b)")
_E_DELL_ALTRA = re.compile(r"\s{0,2}(?:(?:punt[oi]|pt\.?) ?)?(?:(?:in piu|in meno|di bonus|di malus) ?)?(?:per|a|al|alla|agli|ai|se|quando|ogni)\b")
_NON_VALE = re.compile(r"\bnon (?:si )?(?:cont|val|us|appl|gioc|e'? previst|sono previst|c'e'?|ce|esist|prevede|danno|da )|\b(?:niente|nessun\w?|senza|aboli\w{2,4})\b")
_SENZA_VOTO = re.compile(r"\bsenza voto\b|\bsv\b|\bnon (?:ha|prende|hanno) (?:il |preso il )?voto\b")
_PARI_PUNTI = re.compile(r"\b(?:a |di |in caso di )?parita(?: di punti)?\b|\b(?:a|in caso di) pari (?:punti|merito)\b|\bpari punti\b|\ba punti pari\b")
_CRITERI = re.compile(r"(?P<scontri>\bscontr[oi] dirett[oi]\b)|(?P<differenza>\bdifferenza (?:ret[ie]|gol|goal)\b|\bmiglior(?:e)? differenza\b)|(?P<totali>\bpunti totali\b|\btotale (?:dei )?punti\b|\bsomma (?:dei |totale dei )?(?:fanta)?punt\w{1,5}|\bpunteggi\w? total\w|\bfantapunti\b|\bpunti (?:fatti )?in tutto\b)|(?P<gol_fatti>\b(?:piu )?(?:gol|goal|reti) (?:fatt|segnat)\w|\bpiu (?:gol|goal|reti)\b)")
_NON_SO_FARLO = re.compile(r"\bmodificator\w|\bcapitan\w|\bpenal(?:ita|izza\w{1,6})\b|\britard\w{1,4}\b|\b(?:sei|6) politico\b|\brinviat\w|\bsospes\w|\bswitch\b|\bmantra\b|\bcambi\w{0,2} (?:di |il )?modulo\b|\bcambi\w? per (?:ruolo|reparto)\b|\b\w{2,4} per (?:ruolo|reparto)\b|\bvoto (?:piu alto|migliore)\b|\bpunti di scarto\b|\b(?:differenza|scarto)\b[^.;,]{0,40}\d"
                          r"|\balmeno \d{1,2}(?:\.\d)? punti in piu\b|\btriplett\w|\bdoppiett\w|\bsotto (?:i )?\d{2}\b[^.;]{0,30}\bauto ?-?(?:gol|ret)")
_COSA_STRANA = r"(?:modificator|capitan|penal|switch|triplett|doppiett|mantra|scart|rinvi|politic|ritard)"
_NEGA = re.compile(r"\b(?:niente|nessun\w?|senza|non (?:si|c'e'?|ce|abbiamo|usiamo|facciamo|e'?))\b[^.;,]{0,25}?\b" + _COSA_STRANA + r"|\b" + _COSA_STRANA + r"[^.;,]{0,25}\bnon (?:si|c'e'?|val|cont|e'? |lo|la)")
# 2/1/2027, tre regole scritte che non si applicavano senza dirlo: «Ogni due gol subiti il portiere perde un punto» ne toglieva due, «quello della vittoria 4» diventava quattro punti in classifica, e a chi era ammonito e poi espulso si toglieva tutto
_TOT = r"(?:[+\-–−] ?|meno |piu )?(\d(?:\.\d{1,2})?)(?![\w/]|\.\d)"
_OGNI_TOT_SUBITI = re.compile(rf"\b(?:per )?ogni (\d{{1,2}}) (?:gol|goal|ret[ei]) (?:che )?(?:subi|pres|prend|incass)\w{{1,6}}(?: (?!\d)[a-z']{{1,12}}){{0,6}}[ :=,]{{1,4}}{_TOT}(?: ?punt[oi])?(?: in meno| di malus)?|{_TOT}(?: ?punt[oi])?(?: in meno| di malus)?(?: al portiere)? (?:per )?ogni (\d{{1,2}}) (?:gol|goal|ret[ei]) (?:che )?(?:subi|pres|prend|incass)\w{{1,6}}")
_SUBITI_OGNI_TOT = re.compile(r"\b(?:gol|goal|ret[ei]) (?:subi|pres|incass)\w{1,6} ?[:=]? ?(?:[\-–−] ?|meno )?(\d(?:\.\d{1,2})?)(?: punt[oi])?,? ?\(?(?:per )?ogni (\d{1,2})\b(?: (?:gol|goal|ret[ei])\b(?: (?:subi|pres|incass)\w{1,6})?)?\)?")
_DA_UN_CERTO_GOL = re.compile(r"\b(?:gol|goal|ret[ei]) (?:subi|pres|incass)[^.;,]{0,40}?\b(?:oltre (?:il|al|i)|in poi|dopo il|a partire da)|\b(?:oltre (?:il|al)|dopo il|a partire dal|dal) (?:primo|secondo|terzo|quarto|quinto|\d) ?(?:gol|goal|rete) (?:subi|pres|incass)|\bsubisc\w{1,4} (?:almeno |piu di |oltre )?\d{1,2} (?:o piu )?(?:gol|goal|ret[ei])|\b(?:piu di|almeno|oltre) \d{1,2} (?:gol|goal|ret[ei]) (?:subi|pres|incass)|\b\d{1,2} o piu (?:gol|goal|ret[ei]) (?:subi|pres|incass)")
_OGNI_TOT = re.compile(r"\bogni \d{1,2} (?:gol|goal|ret[ei]|assist|ammoni|giall|ross|espuls|rigor|cartellin)")
_GIALLO_E_ROSSO = re.compile(r"\b(?:ammoni|giall[oi]\b)(?:[^.;]|\.(?=\d)){0,90}?\b(?:espul|ross[oi]\b)|\b(?:espul|ross[oi]\b)(?:[^.;]|\.(?=\d)){0,90}?\b(?:ammoni|giall[oi]\b)")
_SOLO_IL_ROSSO = re.compile(r"\b(?:solo|soltanto|unicamente|esclusivamente)\b[^.;,]{0,40}?\b(?:espuls|ross[oi]\b)|\b(?:espulsione|rosso)\b[^.;,]{0,20}\b(?:annulla|assorbe|sostituisce|cancella|ingloba|prevale)|\bnon (?:si |sono |vengono )?(?:somm|cumul)|\b(?:vale|conta|si conta|si applica)\b[^.;,]{0,30}\b(?:piu grave|peggiore|piu pesante)\b")
_TUTTI_E_DUE = re.compile(r"(?<!non si )(?<!non )(?<!non sono )(?<!non vengono )\b(?:si somm|sommat|sommano|cumulabil|si cumul|cumulan)|\b(?:contano|valgono|si contano|si tolgono) (?:tutt[ei] e (?:2|due)|entramb)")
_SOLO_TOT = re.compile(rf"\b(?:solo|soltanto) {_TOT}")
_UN_ALTRO = re.compile(r"\W{0,3}(?:(?:e|ma|mentre|invece|poi) )?quell[oaei] (?!d(?:i|el|ei|egli|a|'un)(?: un[oa]?)? ?(?:portier|difens|centroc|attacc|punt))")
_QUELLO = re.compile(r"\b(?:quell[oaei]|se e'?|se si tratta) (?=(?P<gol>(?:fatt\w |segnat\w )?su rigore|subit|pres[oi]\b|incassat|decisiv|(?:(?:della|del|per la|per il|che (?:vale|decide|da) (?:la|il)) )(?:vittoria|pareggio|partita|sorpasso))|(?P<rigore>parat|sbagliat|fallit|segnat|realizzat|trasformat)|(?P<assist>da fermo|soft|gold|su palla ferma))")
_CONDIZIONE = re.compile(r"\bnon (?:vale|valgono|si applica|conta|si conta|contano) (?:per|ne[il]|nell\w{0,2}|in|se|all\w{0,2}|a|ai|dopo|durante|quando|con)\b|\b(?:solo|soltanto|ma solo) (?:se|per|ne[il]|nell\w{0,2}|con|quando|dalla|dall|fino|in caso|a partire)\b|\b(?:almeno|minimo) \d{1,3} ?(?:minut|')|\b(?:tranne|eccetto|salvo|escluse?)\b")
_VECCHIO = re.compile(r"\b(?:anno scorso|stagione scorsa|una volta era|prima era|l'altr'anno)\b")


def _in_cifre(t: str) -> str:
    """«due punti e mezzo» → «2.5 punti», «sessantasei» → «66». «Un» resta com'e' se dopo non c'e' «punto»: e' un articolo."""
    def una(m):
        if m[0] == "sei" and not re.match(r" (?:punt|gol|camb|sostit|assist|in piu)|\s?[,.;:)]|\s?$|\n", t[m.end():m.end() + 12]):
            return m[0]   # «se sei in casa»
        return str(_PAROLE[m[0]]) if m[0] in _PAROLE else m[0]
    t = re.sub(r"(?<![\w'])[a-z]{3,16}(?!\w)", una, t)
    t = re.sub(r"\b(?:un|1) (?=punt[oi]\b)", "1 ", t)
    t = re.sub(r"(?<![\d.,])(\d{1,3}),(\d{1,2})(?!\d|,\d)", r"\1.\2", t)
    t = re.sub(r"(?<![\d,.])\d{2,3}(?:,\d{2,3}){2,9}(?![\d,])", lambda m: m[0].replace(",", ", "), t)
    t = re.sub(r"\b(\d{1,3}) (punt[oi] )?e mezz[oa]\b", lambda m: f"{m[1]}.5 {m[2] or ''}".rstrip(), t)
    return re.sub(r"(?<!\w)mezz[oa] (?=punto\b)|½ ?(?=punto\b)", "0.5 ", re.sub(r"(\d) ?½", r"\1.5", t))


def _frasi(testo) -> list[str]:
    t = re.sub(r"[*_#`>]+", "", _piano(testo).replace(" | ", " : "))
    t = re.sub(r"\b([snp])\.\s?([vgt])\.?(?!\w)", r"\1\2", t)   # «s.v.» non finisce la frase
    t = re.sub(r"\b(max|min|es|pt|pti|ecc|art|n)\.", r"\1", t)
    return [f.strip()[:1500] for f in re.split(r"(?<=[.;!?])\s+|\n", _in_cifre(t))[:6000] if f.strip()]


def _coppie(pezzi: list[tuple], attesa: list[str]) -> tuple[list[tuple], list[str]]:
    """I nomi e i numeri di un pezzo di frase, in fila: «ammonizione mezzo punto», «3 punti per ogni gol», «giallo e rosso: 0,5 e 1». attesa: i nomi rimasti senza numero nel pezzo prima."""
    fuori, file = [], []
    if pezzi and pezzi[0][0] == "n" and attesa and not pezzi[0][2]:   # «chi gioca in casa, cioe' la prima, ha 2 punti in piu' di chi gioca fuori»
        fuori += [(c, pezzi[0][1]) for c in attesa]
        pezzi, attesa = pezzi[1:], []
    for p in pezzi:
        if not file or file[-1][0] != p[0]:
            file.append((p[0], []))
        file[-1][1].append(p[1])
    i, sole = 0, []
    while i < len(file):
        if i + 1 == len(file):
            sole = file[i][1] if file[i][0] == "c" else []
            break
        prima, poi = file[i], file[i + 1]
        cose, numeri = (prima[1], poi[1]) if prima[0] == "c" else (poi[1], prima[1])
        if len(numeri) == 1:
            fuori += [(c, numeri[0]) for c in cose]
        elif len(numeri) >= len(cose):
            fuori += list(zip(cose, numeri))
            if prima[0] == "c" and len(numeri) > len(cose):
                file[i + 1] = ("n", numeri[len(cose):])
                i += 1
                continue
        i += 2
    return fuori, sole


def _pezzi(clausola: str, solo_punti: bool) -> list[tuple]:
    fuori = []
    for m in _COSE.finditer(clausola):
        if m["n"] is None:
            fuori.append(("n", _D(0), False, False) if m["niente"] else ("c", m.lastgroup))
            continue
        n, poi = _D(m["n"]), clausola[m.end():m.end() + 30]
        if n > 10 or not m["segno"] and not _DOPO.match(poi) or solo_punti and not m["segno"] and not re.match(r" ?punt", poi):
            continue
        fuori.append(("n", n, bool(_E_DELL_ALTRA.match(poi)), bool(m["segno"] or re.match(r" ?(?:punt|pt)", poi))))
    return fuori


def _soglie(frasi: list[str], r: dict, detta) -> None:
    """«Da 66 punti fa un gol, da 72 due, poi uno ogni 6»: le soglie scritte, e di quanto si va avanti."""
    viste, passo, stretta, larga = [], None, False, False
    for f in frasi:
        if not re.search(r"\b(?:gol|goal|ret[ei]|sogli\w|fasc\w|segna\w{0,2}|passo)\b", f) or re.search(r"\bauto ?-?(?:gol|ret)", f):
            continue
        senza = re.sub(r"(?<![\d.])(\d{2,3}(?:\.\d{1,2})?)( punti)? ?(?:-|–|a|ai|e|fino a) ?\d{2,3}(?:\.\d{1,2})?(?![\d.])", r"\1 ", f) if re.search(r"\d ?[-–] ?\d|\b(?:tra|fra|da|dai) (?:i )?\d{2,3}(?:\.\d{1,2})?(?: punti)? ?(?:a|ai|e|fino a) ?\d{2}", f) else f
        qui = [_D(x) for x in re.findall(r"(?<![\w./€])(?<!€ )\d{2,3}(?:\.\d{1,2})?(?![\w/°'%]|\.\d| ?(?:€|euro|credit|minut|giorn|partit|milion))", senza) if 40 <= _D(x) <= 150]
        viste += qui
        m = re.search(r"\bogni (?:altri |ulteriori |successivi )?(\d{1,2}(?:\.\d{1,2})?)\b(?! ?(?:gol|giornat|partit|assist|settiman|ann|mes|cambi))|\b(?:passo|step|intervallo|scaglion[ei]|fasc[ei]a?)(?: di| da)?:? ?(\d{1,2}(?:\.\d{1,2})?)\b(?!\d)|\b(\d{1,2}(?:\.\d)?) punti (?:in piu )?per (?:ogni )?(?:altro )?gol (?:in piu|successiv|ulterior)", f)
        if m and (qui or re.search(r"punt|poi|sogli|fasc|passo|success", f)) and 0 < (p := _D(m[1] or m[2] or m[3])) < 40:
            passo = passo or p
        if qui:
            stretta |= bool(re.search(r"\b(?:sopra|oltre|piu di|super\w{1,5})\b", f))
            larga |= bool(re.search(r"\b(?:da|dai|almeno|a|con|sotto|raggiun\w{1,5}) (?:i |quota )?\d{2}", f))
    if viste := sorted(set(viste)):
        salti = [b - a for a, b in zip(viste, viste[1:])]
        detta("soglia", viste[0])
        if passo or salti:
            detta("passo", passo or salti[-1])
        r["soglie"] = viste if salti and set(salti) != {r["passo"]} else viste[:1]
        r["stretta"] = stretta and not larga
    elif passo:
        detta("passo", passo)


def _detto_intero(f: str, prima: str) -> str:
    """«Il gol vale 3 punti, quello della vittoria 4»: «quello» e' il gol, e la vittoria in classifica non c'entra."""
    def una(m):
        nome = {"gol": "gol", "rigore": "rigore", "assist": "assist"}[m.lastgroup]
        return ("se " if m[0].startswith("se ") else "") + f"{nome} " if re.search({"gol": r"\b(?:gol|goal|ret[ei])\b", "rigore": r"\brigor[ei]\b", "assist": r"\bassist\b"}[nome], f"{prima[-200:]} {f[max(0, m.start() - 200):m.start()]}") else m[0]
    return re.sub(r"\bgol (?:fatt\w|segnat\w) su rigore", "gol su rigore", _QUELLO.sub(una, f))


def regole(testo, *, solo_punti: bool = False) -> dict:
    """Quanto vale ogni cosa. "dette": i campi trovati scritti; gli altri hanno il valore solito. "non_contate": le frasi che parlano di qualcosa che qui non si conta. solo_punti: un numero vale solo con «punti» o il segno accanto (le frasi dell'utente)."""
    r = {k: (v.copy() if isinstance(v, (dict, list)) else v) for k, v in _SOLITE.items()}
    dette, strane = [], []

    def detta(campo, valore):
        if campo in dette:
            if r[campo] != valore:
                strane.append(f"due valori diversi per «{campo.replace('_', ' ')}»: {_it(r[campo])} e {_it(valore)} (usato il primo)")
            return
        r[campo] = valore
        dette.append(campo)

    frasi = [f for f in _frasi(testo) if not _VECCHIO.search(f)]
    titolo, dopo_pari, prima, valeva, in_sospeso = "", 0, "", False, []
    for f in frasi:
        f, sopra, prima = _detto_intero(f, prima), prima, f
        f = _SUBITI_OGNI_TOT.sub(r" ogni \2 gol subiti -\1 punti ", re.sub(r"\bogni coppia di (?=gol|goal|ret[ei])", "ogni 2 ", f))
        if _DA_UN_CERTO_GOL.search(f) and re.search(r"\d", f):   # «ogni due gol subiti oltre il primo», «dal secondo gol subito in poi»: da dove si conta non lo so applicare
            strane.append(f"«{f.strip()[:160]}»")
            continue
        if m := _OGNI_TOT_SUBITI.search(f):
            ogni, n = int(m[1] or m[4]), _D(m[2] or m[3])
            if ogni:
                detta("gol_subito", -n)
                detta("gol_subito_ogni", ogni)
                f = f"{f[:m.start()]} ; {f[m.end():]}"
        elif _OGNI_TOT.search(f) and re.search(r"\bpunt[oi]\b|[+\-–−] ?\d|\bbonus\b|\bmalus\b", f) and not re.search(r"\d{2,3} punt", f):
            strane.append(f"«{f[:160]}»")
            continue
        if _GIALLO_E_ROSSO.search(f) or len(f) < 70 and re.search(r"\b(?:somm|cumul)[a-z]{2,8}\b", f) and _GIALLO_E_ROSSO.search(sopra):
            solo, tot = _SOLO_IL_ROSSO.search(f), _SOLO_TOT.search(f)
            if solo or _TUTTI_E_DUE.search(f):
                detta("solo_espulsione", bool(solo))
                if not re.search(r"\d", f):
                    continue
                if re.search(r"\b(?:poi|quindi|gia|successivamente)\b", f) and len(re.findall(r"\d(?:\.\d+)?", f)) == 1:   # «ammonito e poi espulso: conta solo l'espulsione, -1»: quel numero non e' dell'ammonizione
                    in_sospeso.append((f, _D(re.search(r"\d(?:\.\d+)?", f)[0])))
                    continue
            elif tot and re.search(r"\b(?:poi|quindi|gia|successivamente|insieme)\b", f):   # «ammonito e poi espulso prende solo -1»
                in_sospeso.append((f, _D(tot[1])))
                continue
            elif re.search(r"\b(?:ammonit\w|giallo) (?:e )?(?:poi|quindi|successivamente) (?:anche )?(?:espuls|ross)|\b(?:sia|gia)\b", f):
                strane.append(f"«{f[:160]}»")
                continue
        if _NON_SO_FARLO.search(f) and not _NEGA.search(f):
            strane.append(f"«{f[:160]}»")
            if re.search(r"\bpolitico\b|\brinviat|\bsospes|\bscarto\b|\bdifferenza\b|\britard|\bcapitan|\bmodificator|\balmeno \d|\btriplett|\bdoppiett|\bsotto (?:i )?\d", f):
                continue
        # a pari punti
        criteri = [m.lastgroup for m in _CRITERI.finditer(f)]
        if criteri and (_PARI_PUNTI.search(f) or dopo_pari and re.match(r"(?:poi|se|in caso|altrimenti|infine|quindi|e poi)\b", f)):
            if "criterio" not in dette:
                r["criterio"] = []
                dette.append("criterio")
            r["criterio"] += [c for c in dict.fromkeys(criteri) if c not in r["criterio"]]
            dopo_pari = 2
            continue
        dopo_pari = max(0, dopo_pari - 1)
        # i cambi, e come si entra
        if re.search(r"\bcambio?\b|\bsostituzion[ei]\b", f) and not re.search(r"(?<!ruolo )\bper (?:ruolo|reparto)\b", f):
            if re.search(r"\billimitat\w|\bsenza limit\w|\bnessun limite\b|\bnon c'e'? (?:un )?limite|\bquant[ie] (?:se ne vuole|ne servono|servono)\b|\bcambi liberi\b", f):
                detta("cambi", None)
            elif m := re.search(r"\b(\d{1,2}) (?:[a-z]{2,12} )?(?:cambi\b|cambio\b|sostituzion)|\b(?:cambi|sostituzioni)\b[^\d.;]{0,30}?\b(\d{1,2})\b|\b(un) (?:solo )?(?:cambio|sostituzione)\b|\b(un)a (?:sola )?sostituzione\b", f):
                detta("cambi", int(m[1] or m[2] or 1))
        if re.search(r"\bpanchina\b|\briserv[ae]\b|\bsostitu\w{1,8}|\bentra\b", f):
            if re.search(r"\b(?:qualsiasi|qualunque|altro|diverso) ruolo\b|\bruolo divers|\bindipendentemente dal ruolo\b", f) and not re.search(r"\bnon\b", f):
                detta("panchina", "qualsiasi ruolo")
            elif re.search(r"\b(?:stesso|pari|suo|medesimo) (?:ruolo|reparto)\b|\bruolo per ruolo\b", f):
                detta("panchina", "stesso ruolo")
        senza_voto = bool(_SENZA_VOTO.search(f))
        if re.search(r"\bd'? ?ufficio\b", f) and not re.search(r"\bammoni|\bespul", f):
            if (m := re.search(r"(?<![\w.,])(\d(?:\.\d{1,2})?)(?![\w/]|\.\d)(?! ?camb| ?sostit)", f)) and _D(m[1]) <= 6:
                if re.search(r"\bportier", f) and not re.search(r"\bgiocator|\bruol|\btutti\b|\bdifensor", f):
                    r["ufficio_ruolo"]["P"] = _D(m[1])
                    dette.append("ufficio_ruolo")
                else:
                    detta("voto_ufficio", _D(m[1]))
            continue
        if m := re.search(r"(?<![\w.-])(\d)(?: ?[-/] ?)(\d)(?: ?[-/] ?)(\d)(?![\w/]|[-.]\d)", f):   # «3-1-0»
            if re.search(r"\bvittori|\bclassific|\bpunti\b|\bvince", f) and _D(m[1]) >= _D(m[2]) >= _D(m[3]):
                for campo, x in zip(("vittoria", "pareggio", "sconfitta"), m.groups()):
                    detta(campo, _D(x))
                continue
        # quanto vale ogni cosa, un pezzo di frase alla volta
        attesa, contesto, vale = [], titolo, False
        titolo = ""
        for c in re.split(r",(?!\d)|[;()]|\.(?!\d)", f):
            if re.search(r"(?<![\w./])(?:[4-9]\d|1[0-4]\d)(?![\w/])", c) or re.search(r"\bogni (?:altri |ulteriori |successivi )?\d|\b(?:passo|step|sogli\w|fasc[ei]a?)\b|\bgol (?:in piu|successiv|ulterior)", c):
                continue   # le soglie dei gol, qui sotto
            if _UN_ALTRO.match(c) and re.search(r"\d", c):   # «la vittoria vale 3 punti, quella con piu' di tre gol 4»
                strane.append(f"«{c.strip()[:160]}»")
                attesa = []
                continue
            pezzi = _pezzi(c, solo_punti)
            cose = [p[1] for p in pezzi if p[0] == "c"]
            ruoli, altre = [x for x in cose if len(x) == 1], [x for x in cose if len(x) > 1]
            if ruoli and (set(altre) <= {"gol"}) and (altre or contesto == "gol"):   # «il gol di un difensore vale 4»
                pezzi = [("c", "gol:" + p[1]) if p[0] == "c" else p for p in pezzi if p != ("c", "gol")]
            else:
                pezzi = [p for p in pezzi if p[0] == "n" or len(p[1]) > 1]
            if altre:
                contesto = altre[-1]
            if senza_voto and not any(p[0] == "n" and p[1] < 3 for p in pezzi):   # «l'ammonito senza voto prende 5,5»
                trovate, attesa_poi = _coppie(pezzi, attesa)
                malus = bool(re.search(r"\bmalus\b|\bmeno\b|\bridott", f))
                for cosa, n in trovate:
                    if cosa in ("ammonizione", "espulsione"):
                        detta("ammonito_sv" if cosa == "ammonizione" else "espulso_sv", {"voto": n, "malus": malus})
                if re.search(r"\b(?:resta|viene sostituit|si sostituisce|non prende|non conta)", f):
                    for cosa in cose:
                        if cosa in ("ammonizione", "espulsione"):
                            detta("ammonito_sv" if cosa == "ammonizione" else "espulso_sv", None)
                attesa = attesa_poi or attesa
                continue
            trovate, sole = _coppie(pezzi, attesa)
            if sole and not any(p[0] == "n" for p in pezzi) and _NON_VALE.search(re.sub(_COSE, " ", c)) and not set(sole) & {"gol", "vittoria"}:
                trovate, sole = [(x, _D(0)) for x in sole], []
            elif "campo neutro" in c and not trovate:
                trovate, sole = [("casa", _D(0))], []
            if not trovate and not cose and not sole and any(p[0] == "n" and p[1] and (p[3] or vale and re.search(r"\b(?:se|quando|in caso)\b", c)) for p in pezzi) and not solo_punti:
                strane.append(f"«{c.strip()[:160]}»")   # dei punti per qualcosa che non conosco
            attesa = sole or ([] if trovate or cose else attesa)
            vale |= bool(trovate)
            for cosa, n in trovate:
                if not n and cosa in ("gol", "vittoria"):   # «chi non ci arriva, niente gol»
                    continue
                if cosa == "altro":
                    strane.append(f"«{(c if re.search(r'[a-z]{3}', c) else f).strip()[:160]}»")
                elif cosa.startswith("gol:"):
                    if r["gol_ruolo"].setdefault(cosa[4:], n) != n:
                        strane.append(f"due valori diversi per il gol di un {_RUOLO_DETTO[cosa[4:]]} (usato il primo)")
                    dette.append("gol_ruolo") if "gol_ruolo" not in dette else None
                else:
                    detta(cosa, -n if cosa in _IN_MENO and n else n)
        if not senza_voto and _CONDIZIONE.search(f) and (vale or valeva and re.match(r"\W{0,4}(?:(?:ma|pero|e|il bonus|il malus|questo) )?(?:non |solo |vale |valgono |conta |si applica )", f)):   # «Fattore campo: 2 punti (non vale nelle ultime tre giornate)»: il valore si usa, la condizione si dice
            strane.append(f"«{f.strip()[:160]}» (il valore l'ho usato, la condizione non la so controllare)")
        valeva = vale
        if f.rstrip().endswith(":") and contesto:
            titolo = contesto
        elif contesto == "gol" and re.fullmatch(r"(?:[-•] ?)?(?:portier|difensor|centrocampist|attaccant)[a-z]{1,2}\W{1,4}\S{1,5}(?: punt[oi])?\W?", f):
            titolo = "gol"   # «Gol:» e sotto un ruolo per riga
    if not r["vittoria"] >= r["pareggio"] >= r["sconfitta"]:   # letta male, o scritta male: meglio le solite e dirlo
        strane.append(f"vittoria {_it(r['vittoria'])}, pareggio {_it(r['pareggio'])}, sconfitta {_it(r['sconfitta'])}, che non torna (usato 3, 1, 0)")
        r.update(vittoria=_D(3), pareggio=_D(1), sconfitta=_D(0))
        dette = [x for x in dette if x not in ("vittoria", "pareggio", "sconfitta")]
    for f, n in in_sospeso:
        if n == abs(r["espulsione"]) or "espulsione" not in dette:
            detta("espulsione", -n)
            detta("solo_espulsione", True)
        else:
            strane.append(f"«{f[:160]}»")
    _soglie(frasi, r, detta)
    if "gol_ruolo" in dette and "gol" not in dette and len(r["gol_ruolo"]) == 4:
        dette.append("gol")
    r["dette"], r["non_contate"] = list(dict.fromkeys(dette)), list(dict.fromkeys(strane))[:8]
    return r


# ---------------------------------------------------------------- nomi e numeri
_RUOLO_DETTO = {"P": "portiere", "D": "difensore", "C": "centrocampista", "A": "attaccante"}
_RUOLI = {p: r for r, pp in {"P": "p por portiere portieri", "D": "d dif difensore difensori difesa", "C": "c cen cc centrocampista centrocampisti centrocampo", "A": "a att attaccante attaccanti attacco punta punte"}.items() for p in pp.split()}


def _chiave(nome) -> str:
    """«D’Alberti», «d'alberti» e «DALBERTI (Lecco)» sono la stessa persona."""
    t = re.sub(r"\([^()]{0,40}\)", " ", str(nome or "")[:120])
    return " ".join(re.findall(r"[a-z0-9]+", liscio(t).replace("'", "")))


def _it(n) -> str:
    if isinstance(n, Decimal):
        n = f"{n.normalize():f}"
    return str(n).replace(".", ",")


def _num(x) -> Decimal | None:
    t = re.sub(r"[\s°ªº€*]|\bpt\.?|\bpunti\b", "", str(x if x is not None else "").lower()).strip(".").replace("−", "-").replace("–", "-")
    if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?", t):
        t = t.replace(".", "")
    try:
        return _D(t.lstrip("+").replace(",", ".")) if re.fullmatch(r"[+-]?\d{1,7}(?:[.,]\d{1,3})?", t) else None
    except InvalidOperation:
        return None


# ---------------------------------------------------------------- le formazioni
_ETICHETTA = re.compile(r"(?<![^\s\-–—;,.(|/:])(portier[ei]|por|p|difensor[ei]|difesa|dif|d|centrocampist[aie]|centrocampo|cen|cc|c|attaccant[ei]|attacco|att|punt[ae]|a)\.? ?(?:\(\d{1,2}\) ?)?[:=](?!\d)", re.IGNORECASE)
_RUOLO_SOLO = re.compile(r"(portier[ei]|difensor[ei]|difesa|centrocampist[aie]|centrocampo|attaccant[ei]|attacco|punte)\s?(?:\(\d{1,2}\))?\s?[:.\-–]?", re.IGNORECASE)
_PANCHINA = re.compile(r"(?:in |la )?(?:panchina|panca|riserve|a disposizione|sostituti)\b", re.IGNORECASE)
_TITOLARI = re.compile(r"(?:i )?(?:titolari|formazione titolare|in campo|undici titolare|formazione)\s?[:\-–]?\s*", re.IGNORECASE)
_ATTRIBUTO = re.compile(r"(?:modulo|schema|allenat(?:ore|rice)|mister|presidente|di)\s?:\s*(.{0,60})|\(?\d(?: ?- ?\d){2,3}\)?", re.IGNORECASE)
_MODULO = re.compile(r"\(?(?<!\d)[3-5] ?- ?\d(?: ?- ?\d){1,2}(?!\d)\)?|(?<!\d)(?:343|352|433|442|451|532|541)(?!\d)")
_DAVANTI = re.compile(r"\(?(P|D|C|A|POR|DIF|CEN|ATT|Por|Dif|Cen|Att)\)?\s{0,3}[|)\-–.;,\t]?\s{1,3}(?=[^\W\d_])|(P|D|C|A)[;,|]\s{0,2}(?=[^\W\d_])")
_DIETRO = re.compile(r"(.{2,40}?)\s{0,3}[|(\-–;,\t ]\s{0,3}(P|D|C|A|POR|DIF|CEN|ATT|Por|Dif|Cen|Att)\)?\s?")
_CONTRO = re.compile(r"\s?(?:\([^()]{0,30}\))?\s?(?:[-–—/:|]|vs?\.?|contro|x|ospita|riceve|(?:gioca )?in casa con(?:tro)?|(?P<via>(?:gioca |va )?in (?:trasferta (?:con|contro|da|a)|casa (?:di|da))))\s?")


def _voci(t: str) -> list[str]:
    pezzi = re.split(r"[,;]", t) if re.search(r"[,;]", t) else re.split(r"\s[-–/]\s", t)
    return [v.strip(" .:-–\t") for p in pezzi for v in re.split(r"\s(?:e|ed)\s", p)]


def _giocatore(voce: str, ruolo: str, sciolti: bool) -> tuple[str, str] | None:
    v = re.sub(r"^\d{1,2}[.)]?\s", "", voce.strip())
    if m := re.search(r"\s?\((por|dif|cen|att|[pdca]|cap|cap\.|vice|k|vc)\)$", v, re.IGNORECASE):
        ruolo, v = ruolo or _RUOLI.get(m[1].lower(), ""), v[:m.start()]   # «(C)» con il ruolo gia' detto e' il capitano
    if sciolti and not ruolo:
        if m := _DAVANTI.match(v):
            ruolo, v = _RUOLI[(m[1] or m[2]).lower()], v[m.end():]
        elif m := _DIETRO.fullmatch(v):
            ruolo, v = _RUOLI[m[2].lower()], m[1]
    v = v.strip(" .:-–|;,\t")
    return (v, ruolo) if 1 < len(v) <= 40 and re.search(r"[^\W\d_]{2}", v) and len(v.split()) <= 5 else None


def _per_ruolo(t: str, sciolti: bool) -> list[tuple[str, str]]:
    """«P: Bellini - D: Travi, Lombi», o un elenco unico in ordine."""
    segni = list(_ETICHETTA.finditer(t))
    if not segni:
        return [g for v in _voci(t) if (g := _giocatore(v, "", sciolti))]
    fuori = []
    for i, m in enumerate(segni):
        dentro = t[m.end():segni[i + 1].start() if i + 1 < len(segni) else len(t)]
        fuori += [g for v in _voci(dentro) if (g := _giocatore(v, _RUOLI[m[1].lower()], False))]
    return fuori


def _nome_e_chi(riga: str) -> tuple[str, str]:
    """«ATLETICO COMODINO (Loretta) 4-4-2» → il nome, e di chi e'."""
    t = re.sub(r"^(?:squadra|team|formazione (?:di|della|del)|formazione)\s?:?\s", "", _MODULO.sub(" ", riga).strip(), flags=re.IGNORECASE)
    chi = ""
    if m := re.search(r"\(([^()]{1,40})\)", t):
        chi, t = m[1], t[:m.start()] + " " + t[m.end():]
    elif (m := re.search(r"\s[-–]\s([^-–]{2,40})$", t)) and m.start() > 1:
        chi, t = m[1], t[:m.start()]
    return re.sub(r"\s{2,}", " ", t).strip(" :-–."), re.sub(r"^(?:all(?:enatore|enatrice)?\.?|mister|di|pres\.?|presidente)\s?:?\s", "", chi.strip(), flags=re.IGNORECASE).strip(" :")


def _tabella_formazioni(testo: str) -> dict:
    """Squadra | Ruolo | Giocatore | Titolare o panchina."""
    squadre = {}
    for _f, righe in _tabelle(testo):
        capo = None
        for r in righe:
            nomi = [_pulito(c) for c in r]
            if capo is None:
                if "voto" not in nomi and any(n in _COLONNE["giocatore"] for n in nomi) and (s := next((i for i, n in enumerate(nomi) if n in ("squadra", "fantasquadra", "fanta squadra", "team")), None)) is not None:
                    capo = {"s": s, "g": next(i for i, n in enumerate(nomi) if n in _COLONNE["giocatore"]), "r": next((i for i, n in enumerate(nomi) if n in _COLONNE["ruolo"]), None),
                            "p": next((i for i, n in enumerate(nomi) if n in ("stato", "posizione", "titolare", "panchina", "dove", "formazione", "schierato")), None)}
                    del_no = nomi[capo["p"]] if capo["p"] is not None else ""
                continue
            if len(r) <= max(x for x in capo.values() if x is not None) or not r[capo["s"]].strip() or not r[capo["g"]].strip():
                continue
            s = squadre.setdefault(r[capo["s"]].strip(), {"di": "", "titolari": [], "panchina": []})
            dove = _pulito(r[capo["p"]]) if capo["p"] is not None else ""
            fuori = bool(re.match(r"panch|riserv|p\b", dove)) or del_no == "titolare" and dove in ("no", "n", "") or del_no == "panchina" and dove in ("si", "x", "s") or capo["p"] is None and len(s["titolari"]) >= 11
            s["panchina" if fuori else "titolari"].append((r[capo["g"]].strip(), _RUOLI.get(_pulito(r[capo["r"]]), "") if capo["r"] is not None else ""))
    return squadre


def formazioni(testo) -> dict:
    """{"partite": [(casa, fuori)], "squadre": {nome: {"di", "titolari": [(giocatore, ruolo)], "panchina": [...]}}, "giornata": il numero o None, "dubbi": [...]}"""
    testo = str(testo or "")[:200_000]
    testo = re.sub(r"[.;,)\-–]\s{0,3}(?:in )?(?:panchina|riserve)\b[^:\n]{0,30}:", lambda m: re.sub(r"^([)]?)[.;,\-–]?\s{0,3}", r"\1\n", m[0]), testo, flags=re.IGNORECASE)
    righe = []
    for r in testo.split("\n")[:6000]:
        r = re.sub(r"[*_#`>]+", "", r[:3000]).replace("\xa0", " ").strip()
        righe.append(re.sub(r"^(?:[•·\-–]\s{1,3}|\d{1,2}[.)]\s{0,3})", "", r))
    davanti, dietro = sum(bool(_DAVANTI.match(r)) and len(r) < 60 for r in righe), sum(bool(_DIETRO.fullmatch(r)) for r in righe if len(r) < 60)
    sciolti = max(davanti, dietro) >= 8

    def tipo(r: str) -> str:
        if not r:
            return ""
        if _PANCHINA.match(r):
            return "panchina"
        if (m := _ETICHETTA.search(r)) and m.start() == 0:
            return "ruoli"
        if _RUOLO_SOLO.fullmatch(r):
            return "ruolo"
        if m and len(_ETICHETTA.findall(r)) >= 3:
            return "squadra e ruoli"
        if _ATTRIBUTO.fullmatch(r):
            return "attributo"
        if (m := _TITOLARI.match(r)) and (m.end() == len(r) or ":" in m[0]):
            return "titolari"
        if (m := re.match(r"[^:,;]{2,60}:", r)) and len(re.findall(r"[,;]", r)) >= 9:
            return "squadra e nomi"
        if sciolti and len(r) < 60 and (_DAVANTI.match(r) if davanti >= dietro else _DIETRO.fullmatch(r)):
            return "giocatore"
        return "testo"

    tipi = [tipo(r) for r in righe]
    poi, prossimo = [None] * len(righe), None   # la prima riga piena dopo questa
    for i in range(len(righe) - 1, -1, -1):
        poi[i] = prossimo
        if tipi[i] not in ("", "attributo"):
            prossimo = i
    squadre, dubbi, resto, ora, dove, sezione, a_nomi, sciolte = {}, [], [], None, "titolari", "", False, set()

    def nuova(riga):
        nonlocal ora, dove, sezione, a_nomi
        nome, chi = _nome_e_chi(riga)
        if not nome:
            return
        while nome in squadre:
            dubbi.append(f"la squadra «{nome}» c'e' due volte")
            nome += " (bis)"
        ora, dove, sezione, a_nomi = squadre.setdefault(nome, {"di": chi, "titolari": [], "panchina": []}), "titolari", "", False

    for i, (r, t) in enumerate(zip(righe, tipi)):
        if t == "":
            if a_nomi == "pieno" and (sezione or dove == "panchina" or len(ora["titolari"]) >= 11):   # «Buona giornata a tutti» non gioca
                sezione, a_nomi = "", False
            continue
        if t == "testo":
            j = poi[i]
            segue = tipi[j] if j is not None else ""
            portiere = segue == "titolari" or segue in ("ruoli", "ruolo", "giocatore") and (_RUOLI.get(re.match(r"[^\W\d_]*", righe[j])[0].lower()) == "P" or segue == "giocatore" and (g := _giocatore(righe[j], "", True)) and g[1] == "P")
            if len(r) <= 80 and (portiere and not (dove == "panchina" and ora and not ora["panchina"]) or segue in ("ruoli", "ruolo", "giocatore") and ora is None):
                nuova(r)
            elif ora is not None and a_nomi and (g := _giocatore(r, sezione, sciolti)) and not re.search(r"\d|:", r):
                ora[dove].append(g)
                a_nomi = "pieno"
            else:
                resto.append(r)
            continue
        if t == "squadra e ruoli":
            m = _ETICHETTA.search(r)
            nuova(r[:m.start()])
            r, t = r[m.start():], "ruoli"
        elif t == "squadra e nomi":
            testa, _, r = r.partition(":")
            nuova(testa)
            if ora is not None:
                nomi = _per_ruolo(r, sciolti)
                ora["titolari"], ora["panchina"] = nomi[:11], nomi[11:]
            continue
        if ora is None:
            resto.append(r)
        elif t == "attributo":
            if (m := re.match(r"(?:allenat\w{3,5}|mister|presidente|di)\s?:\s*(.{1,60})", r, re.IGNORECASE)) and not ora["di"]:
                ora["di"] = m[1].strip()
        elif t in ("panchina", "titolari"):
            dove, sezione = t, ""
            m = _ETICHETTA.search(r)
            dentro = r[m.start():] if m else r.partition(":")[2]
            ora[dove] += _per_ruolo(dentro, sciolti)
            a_nomi = not dentro.strip()
        elif t == "ruoli":
            ora[dove] += _per_ruolo(r, sciolti)
            m = _ETICHETTA.search(r)
            a_nomi, sezione = (True, _RUOLI[m[1].lower()]) if not r[m.end():].strip() else (False, "")
        elif t == "ruolo":
            sezione, a_nomi = _RUOLI[re.match(r"[^\W\d_]+", r)[0].lower()], True
        elif t == "giocatore" and (g := _giocatore(r, "", True)):
            ora[dove].append(g)
            sciolte.add(id(ora))
    tante = max((len(v["titolari"]) for v in squadre.values()), default=0) >= 7
    squadre = {k: v for k, v in squadre.items() if len(v["titolari"]) > (3 if tante else 0)}
    if not squadre:
        squadre = _tabella_formazioni(testo)
    for nome, s in squadre.items():
        if not s["panchina"] and len(s["titolari"]) > 11:
            if id(s) in sciolte:   # un elenco unico, uno per riga: i primi undici giocano
                s["titolari"], s["panchina"] = s["titolari"][:11], s["titolari"][11:]
            else:
                s["incerta"] = True
                dubbi.append(f"{nome}: {len(s['titolari'])} nomi, e non c'e' scritto chi sta in panchina")
    partite, nomi = _partite(resto, squadre, dubbi)
    return {"partite": [(nomi.get(a, a), nomi.get(b, b)) for a, b in partite], "squadre": {nomi.get(k, k): v for k, v in squadre.items()}, "giornata": _numero_giornata(testo[:20_000]), "dubbi": dubbi}


def _partite(righe: list[str], squadre: dict, dubbi: list[str]) -> tuple[list[tuple[str, str]], dict[str, str]]:
    """Chi gioca contro chi, e i nomi com'e' meglio scriverli: «ATLETICO COMODINO» nella formazione, «Atletico Comodino» nella partita."""
    partite, nomi, gia = [], {}, {}
    for per_nome in (True, False):
        chi = {re.sub(r"\s+", " ", liscio(k if per_nome else v["di"])).strip(): k for k, v in squadre.items() if (k if per_nome else v["di"])}
        if not chi:
            continue
        cerca = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(x) for x in sorted(chi, key=len, reverse=True)[:60]) + r")(?!\w)")
        for r in righe[:3000]:
            if len(r) > 600:
                continue
            p = re.sub(r"\s+", " ", r)
            piano = liscio(p)
            trovate = list(cerca.finditer(piano))
            i = 0
            while i < len(trovate):
                a, b = trovate[i], trovate[i + 1] if i + 1 < len(trovate) else None
                m = _CONTRO.fullmatch(piano, a.end(), b.start()) if b else None
                if m and chi[a[0]] != chi[b[0]]:
                    coppia = (chi[a[0]], chi[b[0]]) if not m["via"] else (chi[b[0]], chi[a[0]])
                    if per_nome and len(piano) == len(p):
                        for x in (a, b):
                            if chi[x[0]].isupper() and not p[x.start():x.end()].isupper():
                                nomi.setdefault(chi[x[0]], p[x.start():x.end()])
                    if coppia not in partite:
                        if doppie := [x for x in coppia if x in gia]:
                            dubbi.append(f"{' e '.join(doppie)}: piu' di una partita scritta, ho preso la prima")
                        else:
                            partite.append(coppia)
                            gia.update(dict.fromkeys(coppia, True))
                    i += 2
                    continue
                if per_nome and len(trovate) == 1 and len(p) < 90 and (m := re.fullmatch(r"(?:[^:]{0,30}: ?)?(.{2,40}?) (?:[-–]|vs?\.?|contro) (.{2,40})", p)):   # l'altra la formazione non l'ha mandata
                    altra = m[2] if a[0] in liscio(m[1]) else m[1]
                    if a[0] in (liscio(m[1]).strip(), liscio(m[2]).strip()) and a[0] != liscio(altra).strip() and re.search(r"[^\W\d_]{3}", altra) and chi[a[0]] not in gia and liscio(altra).strip() != liscio(squadre[chi[a[0]]]["di"]):
                        partite.append((chi[a[0]], altra.strip()) if altra == m[2] else (altra.strip(), chi[a[0]]))
                        gia[chi[a[0]]] = True
                i += 1
        if partite:
            break
    return partite, nomi


# ---------------------------------------------------------------- le tabelle: voti e classifica
_COLONNE = {k: frozenset(v.split(",")) for k, v in {
    "giocatore": "giocatore,giocatori,calciatore,calciatori,nome,cognome,nominativo,nome giocatore,nome e cognome,cognome e nome",
    "ruolo": "ruolo,r,ruoli,pos,reparto", "squadra": "squadra,team,club,sq",
    "voto": "voto,voti,v,vt,voto base,voto puro,pagella,voto giornale,voto gazzetta,voto redazione", "fantavoto": "fm,fv,fantavoto,fanta voto,voto fanta,fantavoti,totale,voto finale,fantamedia",
    "gol": "gol,gf,g,goal,reti,gol fatti,gol fatto,gol segnati,reti fatte,reti segnate,goal fatti", "gol_subiti": "gs,gol subiti,gol subito,reti subite,gol presi,goal subiti,gol incassati",
    "assist": "assist,ass,as,assists", "ammonizioni": "amm,ammonizioni,ammonizione,ammonito,ammoniti,gialli,giallo,cartellini gialli,am", "espulsioni": "esp,espulsioni,espulsione,espulso,espulsi,rossi,rosso,cartellini rossi,es",
    "rigori_parati": "rp,rigori parati,rigore parato,rig parati,rig par,r par", "rigori_sbagliati": "rs,rigori sbagliati,rigore sbagliato,rig sbagliati,rig sb,rig sbag,r sb,rigori falliti",
    "rigori_segnati": "rf,rigori segnati,rigori fatti,rigore segnato,rig segnati,gol su rigore", "autogol": "au,aut,autogol,autogoal,autoreti,autorete,ag,auto"}.items()}
_CONTATI = ("gol", "gol_subiti", "assist", "ammonizioni", "espulsioni", "rigori_parati", "rigori_sbagliati", "rigori_segnati", "autogol")
_IN_CLASSIFICA = {k: frozenset(v.split(",")) for k, v in {
    "posto": "posto,pos,posizione,n,nr,num,rank,classifica,piazzamento,", "squadra": "squadra,squadre,team,fantasquadra,nome squadra,nome,fanta squadra,nome fantasquadra",
    "giocate": "giocate,g,pg,partite giocate,partite,gare,giornate,gioc,giornata,gio", "vinte": "vinte,v,vittorie,vittoria,vin,vitt", "pari": "pari,n,nulle,nulla,pareggi,pareggiate,pareggio,x,par,pareg", "perse": "perse,p,sconfitte,s,sconfitta,per,sconf",
    "gol_fatti": "gf,gol fatti,gol fatto,reti fatte,f,goal fatti,gol segnati,gol f,fatti", "gol_subiti": "gs,gol subiti,reti subite,goal subiti,gol presi,gol s,subiti", "differenza": "dr,diff,differenza,differenza reti,diff reti,dif,differenza gol,diff gol,d reti,dg",
    "punti": "punti,pt,pti,pts,p ti,punti classifica,punti in classifica,ptc", "totali": "punti totali,totale punti,somma punti,somma,totale,tot,tot punti,fantapunti,pt totali,pti totali,somma punteggi,punteggio totale,punti fatti,fp,pf,totale fantapunti,somma fantapunti,somma voti,pt tot,punti tot"}.items()}


def _pulito(c) -> str:
    t = liscio(str(c or "")[:60]).strip()
    return "differenza" if t in ("+/-", "+-", "±") else "posto" if t in ("#", "°", "n°", "nr.") else " ".join(re.findall(r"[a-z]+", t))


def _tabelle(testo) -> list[tuple[str, list[list[str]]]]:
    """[(foglio, righe di caselle)]. Non numero_detto.fogli: quella vuole una testata sola per foglio, e nei voti scaricati ce n'e' una per ogni squadra di Serie A."""
    t = str(testo or "")[:400_000].lstrip("\ufeff")
    teste = list(re.finditer(r"(?m)^\[Foglio: ([^\]\n]{0,100})\]$", t))
    pezzi = [(m[1], t[m.end():teste[i + 1].start() if i + 1 < len(teste) else len(t)]) for i, m in enumerate(teste)] or [("", t)]
    fuori = []
    for nome, dentro in pezzi[:40]:
        righe = [r.rstrip("\r") for r in dentro.split("\n")[:8000] if r.strip() and len(r) < 3000]
        conta = {s: sum(s in r for r in righe[:40]) for s in (" | ", ";", "\t", "|", ",")}
        segno = next((s for s in (" | ", ";", "\t", "|", ",") if conta[s] >= 2), None)
        if not segno:
            continue
        caselle = []
        for r in righe:
            if segno in (" | ", "|"):
                cc = (r.strip().removeprefix("|").removesuffix("|") if segno == "|" else r).split("|")
            elif '"' in r:
                try:
                    cc = next(csv.reader([r], delimiter=segno), [])
                except csv.Error:
                    cc = r.split(segno)
            else:
                cc = r.split(segno)
            caselle.append(["" if c.strip() == "(vuota)" else c.strip() for c in cc])
        fuori.append((nome, caselle))
    return fuori


def _testata(riga: list[str]) -> dict[str, int] | None:
    """Dove sta ogni colonna dei voti, o None se questa riga non e' una testata."""
    if len(riga) < 2 or any(c[:1].isdigit() for c in riga):
        return None
    nomi, fuori = [_pulito(c) for c in riga], {}
    for campo, possibili in _COLONNE.items():
        for i, n in enumerate(nomi):
            if n in possibili and i not in fuori.values():
                fuori[campo] = i
                break
    if "giocatore" not in fuori or "voto" not in fuori and "fantavoto" not in fuori:
        return None
    if nomi[fuori["giocatore"]] in ("nome", "cognome") and (altro := next((i for i, n in enumerate(nomi) if n in ("nome", "cognome") and i != fuori["giocatore"]), None)) is not None:
        fuori["anche"] = altro
    return fuori


def _voto(c: str) -> tuple[Decimal | None, bool]:
    """(il voto o None, se la casella e' strana). «s.v.», «-» e vuoto sono senza voto; «6*» non si sa che cosa voglia dire."""
    t = liscio(c).replace(" ", "")
    if t.strip(".-–_/") in ("", "sv", "s.v", "s,v", "senzavoto", "ng", "n.g", "nd", "n.d", "np", "n.p", "nc", "n.c"):
        return None, False
    t = re.sub(r"(?:½|1/2)$", ",5", t)
    if re.fullmatch(r"\d{1,2}[+-]", t):
        return _D(t[:-1]) + (_D("0.25") if t[-1] == "+" else _D("-0.25")), False
    n = _num(t) if "*" not in t else None
    return (n, False) if n is not None and -10 <= n <= 30 else (None, True)


def voti(testo) -> dict:
    """{giocatore: {"voto": Decimal o None, "gol", "gol_subiti", "assist", "ammonizioni", ...}}. In piu' "nome", "ruolo", "squadra", "gia_fatto" (c'era solo il fantavoto), "senza" (le colonne che non ci sono), "omonimi" e "strano"."""
    fuori = {}
    for _foglio, righe in _tabelle(testo):
        capo, squadra, senza = None, "", frozenset()
        for riga in righe:
            if nuovo := _testata(riga):
                capo, senza = nuovo, frozenset(k for k in _CONTATI if k not in nuovo)
                continue
            piene = [c for c in riga if c]
            if len(piene) == 1 and not piene[0][:1].isdigit():
                squadra = piene[0][:40]
                continue
            if not capo:
                continue
            nel_voto = capo.get("voto", capo.get("fantavoto"))
            if len(riga) == max(capo.values()) + 2 and nel_voto + 1 < len(riga) and re.fullmatch(r"\d{1,2}", riga[nel_voto]) and riga[nel_voto + 1] in ("5", "0", "25", "75", "50"):
                riga = [*riga[:nel_voto], f"{riga[nel_voto]},{riga[nel_voto + 1]}", *riga[nel_voto + 2:]]   # «Rossi,D,6,5,0»: la virgola del mezzo voto ha spezzato la casella

            def c(campo):
                return riga[capo[campo]] if campo in capo and capo[campo] < len(riga) else ""
            nome = " ".join(x for x in (c("anche"), c("giocatore")) if x)
            k = _chiave(nome)
            if not re.search(r"[a-z]{2}", k) or liscio(c("ruolo")) in ("all", "allenatore"):
                continue
            solo_fatto = "voto" not in capo
            v, strano = _voto(c("fantavoto") if solo_fatto else c("voto"))
            x = {"voto": v, "nome": nome, "ruolo": _RUOLI.get(_pulito(c("ruolo")), ""), "squadra": c("squadra") or squadra, "gia_fatto": solo_fatto, "fantavoto": _voto(c("fantavoto"))[0] if "fantavoto" in capo else None, "senza": senza}
            for campo in _CONTATI:
                t = c(campo).lower()
                n = _num(t)
                x[campo] = abs(int(n)) if n is not None else 1 if t in ("x", "si", "sì", "s") else 0
                strano = strano or n is None and t not in ("", "-", "–", "x", "si", "sì", "s", "no", "n")
            if strano:
                x["strano"] = " ".join(y for y in riga if y)[:80]
            if k not in fuori:
                fuori[k] = x
            elif any(fuori[k][z] != x[z] for z in ("voto", "ruolo", "squadra", "gol")):
                fuori[k].setdefault("omonimi", []).append(x)
    return fuori


def classifica(testo) -> dict | None:
    """{"foglio", "colonne": com'erano scritte, "campi": {campo: numero della colonna}, "righe": [{"squadra", "punti", ..., "celle"}]}. None = non e' una classifica."""
    for foglio, righe in _tabelle(testo):
        for t, riga in enumerate(righe[:15]):
            nomi, campi = [_pulito(c) for c in riga], {}
            if any(n in _COLONNE["voto"] - {"v"} or n in ("giocatore", "calciatore") for n in nomi):
                break
            for campo, possibili in _IN_CLASSIFICA.items():
                if (i := next((i for i, n in enumerate(nomi) if n in possibili and i not in campi.values() and (n or campo == "posto" and i == 0 and len(riga) > 2)), None)) is not None:
                    campi[campo] = i
            # «G V N P»: la P sono le perse. «G V P S»: la P sono i pari. «N» davanti alla squadra e' il posto, dopo sono i pari
            if "squadra" not in campi or "punti" not in campi and "totali" not in campi:
                continue
            if "posto" in campi and nomi[campi["posto"]] == "n" and campi["posto"] > campi["squadra"]:
                i = campi.pop("posto")
                if "pari" not in campi:
                    campi["pari"] = i
            if "pari" not in campi and "perse" in campi and nomi[campi["perse"]] == "p" and "s" in nomi:
                campi["pari"], campi["perse"] = campi["perse"], nomi.index("s")
            dentro = []
            for r in righe[t + 1:][:200]:
                r = (r + [""] * len(riga))[:len(riga)]
                nome = r[campi["squadra"]]
                if not re.search(r"[^\W\d_]", nome) or liscio(nome).startswith("total"):
                    continue
                x = {"squadra": nome, "celle": r, **{k: _num(r[i]) for k, i in campi.items() if k not in ("squadra",)}}
                if "punti" in campi and x["punti"] is None and liscio(r[campi["punti"]]).strip("()") in ("", "vuota", "vuoto") and x.get("vinte") is not None and x.get("pari") is not None:   # una formula mai aperta con Excel: il risultato nel file non c'e'
                    x["punti"] = 3 * x["vinte"] + x["pari"]
                if x.get("punti" if "punti" in campi else "totali") is not None:
                    dentro.append(x)
            if len(dentro) < 2:
                continue
            if "punti" in campi and "vinte" not in campi and "totali" not in campi and any(x["punti"] > max(3 * (x.get("giocate") or 38), 0) or x["punti"] % 1 for x in dentro):
                campi["totali"] = campi.pop("punti")   # una lega a somma di punti: 780,5 non sono punti di classifica
                for x in dentro:
                    x["totali"] = x.pop("punti")
            return {"foglio": foglio, "colonne": list(riga), "campi": campi, "righe": dentro}
    return None


# ---------------------------------------------------------------- la giornata
_CONTI = (("gol", "gol"), ("gol_subito", "gol_subiti"), ("assist", "assist"), ("ammonizione", "ammonizioni"), ("espulsione", "espulsioni"), ("rigore_parato", "rigori_parati"), ("rigore_sbagliato", "rigori_sbagliati"), ("autogol", "autogol"))
_DETTI = {"gol": "un gol", "gol_subito": "un gol subito", "assist": "un assist", "ammonizione": "un'ammonizione", "espulsione": "un'espulsione", "rigore_parato": "un rigore parato", "rigore_sbagliato": "un rigore sbagliato", "autogol": "un autogol"}


def _indice(tutti: dict) -> dict[str, list[str]]:
    fuori = {}
    for k in tutti:
        for p in k.split():
            fuori.setdefault(p, []).append(k)
    return fuori


def _compatibili(a: list[str], b: list[str]) -> bool:
    """«martinez l» e «martinez lautaro» si', «martinez l» e «martinez jo» no: ogni parola del piu' corto sta nell'altro, e una iniziale basta."""
    corto, lungo = sorted((a, b), key=len)
    resto = list(lungo)
    for p in sorted(corto, key=len, reverse=True):
        q = next((x for x in resto if x == p), None) or next((x for x in resto if min(len(x), len(p)) <= 3 and (x.startswith(p) or p.startswith(x))), None)
        if q is None:
            return False
        resto.remove(q)
    return True


def _trova(nome: str, ruolo: str, tutti: dict, indice: dict) -> tuple[dict | None, str]:
    """La sua riga nei voti, e il dubbio se ce n'e' uno."""
    k = _chiave(nome)
    if k in tutti:
        trovati = [tutti[k], *tutti[k].get("omonimi", [])]
    else:
        parole = k.split()
        lunga = max(parole, key=len, default="")
        trovati = [x for q in indice.get(lunga, [])[:50] if _compatibili(parole, q.split()) for x in (tutti[q], *tutti[q].get("omonimi", []))]
    if not trovati:
        simili = difflib.get_close_matches(k, [q for q in list(tutti)[:3000] if abs(len(q) - len(k)) < 3 and q[:1] == k[:1]], 1, .8)
        return None, f"{nome} nei voti non c'e': contato come senza voto" + (f" (forse e' «{tutti[simili[0]]['nome']}»? Va chiesto)" if simili else "")
    if len(trovati) == 1:
        x = trovati[0]
        return x, f"{nome}: nei voti e' {_RUOLO_DETTO[x['ruolo']]}, nella formazione {_RUOLO_DETTO[ruolo]}; ho usato quella riga, ma controlla che sia lui" if ruolo and x["ruolo"] and x["ruolo"] != ruolo else ""
    club = re.search(r"\(([^()]{2,30})\)", nome)
    quali = ", ".join(f"{x['nome']}" + (f" ({x['squadra']})" if x["squadra"] else "") + (f", {_RUOLO_DETTO[x['ruolo']]}" if x["ruolo"] else "") for x in trovati[:4])
    for buoni in ([x for x in trovati if club and liscio(x["squadra"])[:3] == liscio(club[1])[:3]], [x for x in trovati if ruolo and x["ruolo"] == ruolo]):
        if len(buoni) == 1:
            return buoni[0], f"nei voti ci sono {len(trovati)} «{nome}» ({quali}): ho preso " + (f"il {_RUOLO_DETTO[buoni[0]['ruolo']]}" if buoni[0]["ruolo"] else buoni[0]["nome"]) + (f" ({buoni[0]['squadra']})" if buoni[0]["squadra"] else "")
    return None, f"nei voti ci sono {len(trovati)} «{nome}» ({quali}) e non so qual e' il suo: contato come senza voto, va chiesto"


def _fantavoto(x: dict, nome: str, ruolo: str, r: dict, dubbi: list[str], usate: dict) -> Decimal | None:
    """Il voto coi bonus e i malus; None = senza voto. usate: le regole che il regolamento non dice, e che hanno contato."""
    dette = r.get("dette") or ()
    if x.get("strano"):
        dubbi.append(f"nei voti la riga di {nome} non e' chiara: «{x['strano']}»")
    if x["voto"] is None:
        for campo, colonna in (("espulso_sv", "espulsioni"), ("ammonito_sv", "ammonizioni")):
            if x.get(colonna):
                come = "espulso" if campo == "espulso_sv" else "ammonito"
                if regola := r.get(campo):
                    return regola["voto"] + (r["espulsione" if campo == "espulso_sv" else "ammonizione"] if regola["malus"] else 0)
                if campo not in dette:
                    dubbi.append(f"{nome} e' {come} ma senza voto, e il regolamento non dice che cosa si fa: contato come senza voto")
                break
        return None
    if x.get("gia_fatto"):
        return x["voto"]
    t = x["voto"]
    for campo, colonna in _CONTI:
        quanti = x.get(colonna) or 0
        if campo == "ammonizione" and r.get("solo_espulsione") and x.get("espulsioni"):
            continue
        if campo == "gol" and (x.get("rigori_segnati") or 0):
            if r.get("rigore_segnato") is not None or x["rigori_segnati"] > quanti:   # i rigori segnati hanno la loro colonna
                t += x["rigori_segnati"] * (r["rigore_segnato"] if r.get("rigore_segnato") is not None else r["gol_ruolo"].get(ruolo, r["gol"]))
            if quanti:
                dubbi.append(f"{nome} ha {quanti} gol e {x['rigori_segnati']} su rigore: non so se il rigore e' gia' dentro ai gol")
        if not quanti:
            continue
        if campo == "gol_subito" and ruolo not in ("P", ""):
            dubbi.append(f"{nome} non e' un portiere ma nei voti ha {quanti} gol subiti: non li ho tolti")
            continue
        vale = r["gol_ruolo"].get(ruolo, r["gol"]) if campo == "gol" else r[campo]
        t += (quanti // r.get("gol_subito_ogni", 1) if campo == "gol_subito" else quanti) * vale
        if campo not in dette and not (campo == "gol" and ruolo in r["gol_ruolo"]):
            usate.setdefault(campo, []).append(nome)
    if x.get("ammonizioni") and x.get("espulsioni") and r.get("solo_espulsione") is None:
        dubbi.append(f"{nome} ha sia l'ammonizione sia l'espulsione: ho tolto tutte e due")
    if ruolo == "P" and r["imbattuto"] and not x.get("gol_subiti"):
        if "gol_subiti" in x.get("senza", ()):
            dubbi.append(f"nei voti non c'e' la colonna dei gol subiti: non so se {nome} e' rimasto imbattuto")
        else:
            t += r["imbattuto"]
    if x.get("fantavoto") is not None and x["fantavoto"] != t:
        dubbi.append(f"{nome}: nel file dei voti il fantavoto e' {_it(x['fantavoto'])}, con le regole scritte viene {_it(t)} (usato questo)")
    return t


def _gol(punti: Decimal, r: dict) -> int:
    soglie = r.get("soglie") or [r["soglia"]]
    n = sum(punti >= s for s in soglie)
    return n + int((punti - soglie[-1]) // r["passo"]) if n == len(soglie) and r["passo"] > 0 else n


def _conta(nome: str, s: dict, r: dict, tutti: dict, indice: dict, dubbi: list[str], usate: dict) -> dict:
    """Una squadra: chi gioca, chi entra dalla panchina, e quanto fa, senza il fattore campo."""
    letti = {}

    def suo(g, ruolo):
        if (g, ruolo) not in letti:
            x, dubbio = _trova(g, ruolo, tutti, indice)
            if dubbio:
                dubbi.append(f"{nome}: {dubbio}")
            vero = ruolo or (x or {}).get("ruolo", "")
            letti[g, ruolo] = (_fantavoto(x, g, vero, r, dubbi, usate) if x else None, vero)
        return letti[g, ruolo]

    gioca, cambi, soli, dentro = [], [], [], set()
    for g, ruolo in s["titolari"]:
        f, ruolo_suo = suo(g, ruolo)
        if f is not None:
            gioca.append({"giocatore": g, "ruolo": ruolo_suo, "fantavoto": f})
            continue
        if r["cambi"] is not None and len(cambi) >= r["cambi"]:
            soli.append({"giocatore": g, "ruolo": ruolo_suo, "perche": f"finiti i cambi ({r['cambi']})"})
            continue
        saltati, entra = [], None
        for i, (p, suo_ruolo) in enumerate(s["panchina"]):
            if i in dentro:
                continue
            noto = suo_ruolo or (_trova(p, "", tutti, indice)[0] or {}).get("ruolo", "")
            if not ruolo_suo or not noto:
                dubbi.append(f"{nome}: non so il ruolo di {g if not ruolo_suo else p}, e quindi se {p} puo' entrare al posto di {g}")
                if not ruolo_suo:
                    break
                continue
            if noto != ruolo_suo and (r["panchina"] == "stesso ruolo" or "P" in (noto, ruolo_suo)):
                continue
            fp, _ = suo(p, suo_ruolo)
            if fp is None:
                saltati.append(p)
                continue
            entra = (i, p, noto, fp)
            break
        if entra:
            dentro.add(entra[0])
            gioca.append({"giocatore": entra[1], "ruolo": entra[2], "fantavoto": entra[3], "al_posto_di": g})
            perche = "" if not saltati else f": {saltati[0]} non ha il voto neanche lui" if len(saltati) == 1 else f": {', '.join(saltati)} non hanno il voto neanche loro"
            cambi.append({"fuori": g, "dentro": entra[1], "saltati": saltati, "detto": f"fuori {g} (senza voto), dentro {entra[1]}{perche}"})
            if entra[2] != ruolo_suo:
                dubbi.append(f"{nome}: {entra[1]} entra al posto di {g} con un altro ruolo: il modulo non l'ho controllato")
            continue
        ufficio = r["ufficio_ruolo"].get(ruolo_suo, r["voto_ufficio"])
        perche = "in panchina non c'e' nessuno del suo ruolo col voto" + (f" ({', '.join(saltati)}: senza voto)" if saltati else "")
        if ufficio is not None:
            gioca.append({"giocatore": g, "ruolo": ruolo_suo, "fantavoto": ufficio, "ufficio": True})
            perche += f": {_it(ufficio)} d'ufficio"
        soli.append({"giocatore": g, "ruolo": ruolo_suo, "perche": perche})
    if any(x["perche"].startswith("finiti") for x in soli):
        dubbi.append(f"{nome}: i senza voto sono piu' dei cambi; ho cambiato nell'ordine della formazione" + ("" if "cambi" in r["dette"] else f". Il regolamento non dice quanti cambi si fanno: ho usato {r['cambi']}, il solito"))
    if len(s["titolari"]) != 11:
        dubbi.append(f"{nome}: nella formazione leggo {len(s['titolari'])} titolari invece di 11")
    doppi = [g for g in dict.fromkeys(x[0] for x in s["titolari"] + s["panchina"]) if sum(_chiave(y[0]) == _chiave(g) for y in s["titolari"] + s["panchina"]) > 1]
    if doppi:
        dubbi.append(f"{nome}: {', '.join(doppi[:3])} e' scritto due volte nella formazione")
    return {"giocano": gioca, "cambi": cambi, "senza": soli, "somma": sum((x["fantavoto"] for x in gioca), _D(0))}


def giornata(regole: dict, formazioni: dict, voti: dict) -> dict:
    """{"squadre": {nome: {"di", "punti", "campo", "gol", "giocano", "cambi", "senza"}}, "partite": [{"casa", "fuori", "punti_casa", "punti_fuori", "gol_casa", "gol_fuori"}], "dubbi": [...]}. punti None = non si possono contare."""
    r, dubbi, usate, fuori, indice = regole, list(formazioni.get("dubbi") or []), {}, {}, _indice(voti)
    dette, in_casa, ospiti = r.get("dette") or (), {a for a, _ in formazioni["partite"]}, {b for _, b in formazioni["partite"]}
    for nome, s in list(formazioni["squadre"].items())[:40]:
        if s.get("incerta"):
            fuori[nome] = {"di": s["di"], "punti": None, "campo": _D(0), "gol": None, "giocano": [], "cambi": [], "senza": []}
            continue
        x = _conta(nome, s, r, voti, indice, dubbi, usate)
        campo = r["casa"] if nome in in_casa else r["fuori"] if nome in ospiti else _D(0)
        punti = x.pop("somma") + campo
        fuori[nome] = {"di": s["di"], "punti": punti, "campo": campo, "gol": _gol(punti, r), **x}
        if r.get("stretta") and punti in (r.get("soglie") or [r["soglia"]]):
            dubbi.append(f"{nome} ha fatto giusto {_it(punti)}: il regolamento dice «sopra», e non se a {_it(punti)} il gol c'e' gia'. L'ho contato")
        if len(r["soglie"]) > 1 and punti >= r["soglie"][-1] + r["passo"]:
            dubbi.append(f"{nome} va oltre l'ultima soglia scritta ({_it(r['soglie'][-1])}): ho continuato di {_it(r['passo'])} in {_it(r['passo'])}")
    partite = []
    for a, b in formazioni["partite"]:
        x, y = fuori.get(a), fuori.get(b)
        for n, z in ((a, x), (b, y)):
            if z is None:
                dubbi.append(f"{a} - {b}: la formazione di {n} non c'e', il risultato non si puo' dire")
        partite.append({"casa": a, "fuori": b, "punti_casa": x and x["punti"], "punti_fuori": y and y["punti"], "gol_casa": x["gol"] if x and y and y["gol"] is not None else None, "gol_fuori": y["gol"] if x and y and x["gol"] is not None else None})
    if not partite and len(fuori) > 1:
        dubbi.append("nelle formazioni non c'e' scritto chi gioca contro chi: i risultati non si possono dire" + (", e neanche chi ha i punti del fattore campo" if r["casa"] else ""))
    elif sole := [n for n in fuori if n not in in_casa | ospiti]:
        dubbi.append(f"{', '.join(sole[:6])}: nelle partite di questa giornata non c'e'")
    # le regole che nessuno ha scritto, e che qui hanno contato
    if dette:
        for campo, chi in usate.items():
            dubbi.append(f"il regolamento non dice quanto vale {_DETTI[campo]}: ho contato {_segno(r[campo])}, il solito ({', '.join(dict.fromkeys(chi))})"[:300])
        if "soglia" not in dette or "passo" not in dette and any((x["punti"] or 0) >= r["soglia"] for x in fuori.values()):
            dubbi.append(f"il regolamento non dice {'da quanti punti si segna' if 'soglia' not in dette else 'ogni quanti punti si fa un altro gol'}: ho usato {_it(r['soglia'])} e poi uno ogni {_it(r['passo'])}, il solito")
    else:
        dubbi.append("un regolamento non l'ho trovato: ho usato le regole solite, scritte qui sopra")
    un_voto = next(iter(voti.values()), {})
    manca = [_DETTI[c] for c, colonna in _CONTI if colonna in un_voto.get("senza", ()) and r[c] and (c in dette or c in ("gol", "gol_subito", "assist", "ammonizione", "espulsione"))]
    if un_voto.get("gia_fatto"):
        dubbi.append("nel file dei voti c'e' solo il fantavoto gia' fatto: l'ho usato cosi', senza rifare i bonus e i malus")
    elif manca:
        dubbi.append(f"nel file dei voti non c'e' la colonna per {', '.join(manca)}: non li ho contati")
    for f in r.get("non_contate") or []:
        dubbi.append(f"nel regolamento c'e' anche {f}" if f.startswith("due valori") else f"il regolamento dice anche {f}: questo il programma non lo conta, guarda se cambia qualcosa")
    for segno, unito in ((" nei voti non c'e': ", "{n} giocatori delle formazioni nei voti non ci sono ({chi}...): contati come senza voto. Forse e' il file di un'altra giornata"), (": nel file dei voti il fantavoto e' ", "per {n} giocatori il fantavoto gia' scritto nel file dei voti non e' quello che viene con le regole ({chi}...): ho usato le regole")):
        if len(tanti := [d for d in dict.fromkeys(dubbi) if segno in d]) > 5:   # cinque si leggono, quaranta no
            dubbi = [unito.format(n=len(tanti), chi=", ".join(d.split(segno)[0].split(": ")[-1] for d in tanti[:4])), *(d for d in dubbi if d not in tanti)]
    return {"squadre": fuori, "partite": partite, "dubbi": list(dict.fromkeys(dubbi))}


def _segno(n: Decimal) -> str:
    return ("+" if n > 0 else "") + _it(n)


# ---------------------------------------------------------------- la classifica nuova
def _stessa(nome: str, righe: list[dict]) -> dict | None:
    k = _chiave(nome)
    if x := next((x for x in righe if _chiave(x["squadra"]) == k), None):
        return x
    vicine = [x for x in righe if k and (q := _chiave(x["squadra"])) and _compatibili(k.split(), q.split())]   # «R. Cassapanca», «Cassapanca»
    return vicine[0] if len(vicine) == 1 else None


def _differenza(x: dict):
    return x["differenza"] if x.get("differenza") is not None else x["gol_fatti"] - x["gol_subiti"] if x.get("gol_fatti") is not None and x.get("gol_subiti") is not None else None


def _davanti(x: dict, campi, r: dict) -> tuple:
    """Quello che decide chi sta davanti: i punti, poi i criteri scritti, poi i soliti."""
    criteri = list(dict.fromkeys([*(r.get("criterio") or []), "differenza", "gol_fatti", "totali"]))
    valori = [_differenza(x) if c == "differenza" else x.get(c) for c in criteri if c != "scontri"]
    return tuple(-(v if v is not None else 0) for v in (x.get("punti") if "punti" in campi else x.get("totali"), *valori))


def _casella(n: Decimal | None):
    return "" if n is None else int(n) if n == n.to_integral_value() else float(n)


def aggiorna(classifica: dict, partite: list[dict], regole: dict | None = None, punti: dict | None = None) -> list[dict]:
    """Le righe nuove, in ordine e coi posti rinumerati. partite: quelle di giornata(). regole: quelle lette, per i 3/1/0 e per chi sta davanti a pari punti (se no le solite). punti: {squadra: punti} di chi non ha una partita, per le leghe a somma."""
    r, campi = {**_SOLITE, **(regole or {})}, classifica["campi"]
    righe = [{**x, "celle": list(x["celle"])} for x in classifica["righe"]]

    def piu(x, **quanto):
        for k, n in quanto.items():
            if x.get(k) is not None and n is not None:
                x[k] += n
    contati = set()
    for p in partite:
        if p["gol_casa"] is None or p["gol_fuori"] is None:
            continue
        for io, mio, suo, somma in ((p["casa"], p["gol_casa"], p["gol_fuori"], p["punti_casa"]), (p["fuori"], p["gol_fuori"], p["gol_casa"], p["punti_fuori"])):
            if (x := _stessa(io, righe)) is None:
                continue
            contati.add(id(x))
            come = "vinte" if mio > suo else "pari" if mio == suo else "perse"
            piu(x, giocate=1, gol_fatti=mio, gol_subiti=suo, differenza=mio - suo, totali=somma, punti=r[{"vinte": "vittoria", "pari": "pareggio", "perse": "sconfitta"}[come]], **{come: 1})
    for nome, n in (punti or {}).items():
        if (x := _stessa(nome, righe)) is not None and id(x) not in contati and "punti" not in campi:
            piu(x, giocate=1, totali=n)
    righe.sort(key=lambda x: _davanti(x, campi, r))
    for i, x in enumerate(righe, 1):
        coda = re.sub(r"^\s*\d+", "", x["celle"][campi["posto"]]) if "posto" in campi else ""
        x["posto"] = i
        for k, c in campi.items():
            if k == "posto":
                x["celle"][c] = f"{i}{coda}" if coda and len(coda) < 4 else i
            elif k != "squadra" and x.get(k) is not None:
                x["celle"][c] = _casella(x[k])
    return righe


# ---------------------------------------------------------------- tutto insieme
_NEL_NOME = re.compile(r"regol|statut")


def _del_nome(dove: str, testo: str, anche_solo: bool = True) -> int | None:
    """Di che giornata e' un file. anche_solo: basta il numero nel nome, «voti 12.csv»; in «formazione 2.txt», con una squadra sola, e' il numero del file."""
    if testo.startswith("[Foglio:") and (n := _numero_giornata(testo.split("\n", 1)[0])):   # un foglio per giornata: vale il suo nome, non quello del file
        return n
    nome = re.split(r"[\\/]", str(dove))[-1]
    nome = re.sub(r"[_\-.]+", " ", re.sub(r"\.\w{2,5}$", "", nome))
    if n := _numero_giornata(nome):
        return n
    if anche_solo and (m := re.search(r"(?<!\d)(?:g ?)?(\d{1,2})(?!\d)", liscio(nome))):
        return int(m[1]) if 0 < int(m[1]) < 60 and not re.search(r"\b20\d\d\b", nome) else None
    return _numero_giornata(testo[:600])


def _ogni_subiti(r: dict) -> str:
    return f"gol subito (portiere) {_segno(r['gol_subito'])}" + (f" ogni {r['gol_subito_ogni']}" if r["gol_subito_ogni"] > 1 else "")


def _dell_utente(r: dict, chiesto) -> list[str]:
    """«Da quest'anno chi gioca in casa ha tre punti in piu'»: quello che dice lui vale piu' del file, e si dice. Solo coi «punti» accanto al numero: il resto della frase parla d'altro."""
    piano = _piano(chiesto, 6000)
    if not re.search(r"\bval(?:e|gono|ga)\b|\btogli\w{0,3}\b|\btolgono\b|\bin (?:piu|meno)\b|\bregol[ae]\b|\bda noi\b|\bquest'anno\b|\bmassimo\b|\bcont(?:a|ano)\b", piano):
        return []
    sue, fuori = regole(piano, solo_punti=True), []
    if "gol_subito" in sue["dette"] and sue["gol_subito_ogni"] != r["gol_subito_ogni"]:
        fuori.append(f"nella richiesta l'utente dice {_ogni_subiti(sue)}" + (f", nel regolamento c'e' scritto {_ogni_subiti(r)}" if "gol_subito" in r["dette"] else "") + ": ho usato quello che dice lui")
        r.update(gol_subito=sue["gol_subito"], gol_subito_ogni=sue["gol_subito_ogni"])
        r["dette"] += [c for c in ("gol_subito", "gol_subito_ogni") if c not in r["dette"]]
    if "solo_espulsione" in sue["dette"] and sue["solo_espulsione"] != r["solo_espulsione"]:
        fuori.append("nella richiesta l'utente dice che a chi e' ammonito e poi espulso " + ("si toglie solo l'espulsione" if sue["solo_espulsione"] else "si toglie tutto") + ": ho usato quello che dice lui")
        r["solo_espulsione"] = sue["solo_espulsione"]
        r["dette"].append("solo_espulsione")
    for campo in sue["dette"]:
        if campo == "casa" and not re.search(r"\bgioca(?:no)? in casa\b|\bfattore campo\b|\b(?:chi|squadra) (?:e'? |sta |di |in )?(?:in )?casa\b", piano):
            continue   # «in casa aveva fatto due punti in meno» non e' una regola
        if campo in ("passo", "cambi") and sue[campo] != r[campo]:
            fuori.append("nella richiesta l'utente sembra dire " + (f"un gol ogni {_it(sue[campo])} punti" if campo == "passo" else f"{sue[campo] or 'quanti se ne vuole'} cambi") + ": ho usato " + ("quello del regolamento" if campo in r["dette"] else "il solito") + f" ({r[campo]}), va chiesto")
        if campo in ("gol", "assist", "ammonizione", "espulsione", "gol_subito", "rigore_parato", "rigore_sbagliato", "autogol", "imbattuto", "casa") and sue[campo] != r[campo]:
            fuori.append(f"nella richiesta l'utente dice {_NOMI[campo]} {_segno(sue[campo])}" + (f", nel regolamento c'e' scritto {_segno(r[campo])}" if campo in r["dette"] else "") + ": ho usato quello che dice lui")
            r[campo] = sue[campo]
            if campo not in r["dette"]:
                r["dette"].append(campo)
    return fuori


def _uniti(pezzi: list[tuple], dubbi: list[str], che: str, giorno: int | None) -> tuple[list, int | None]:
    """Solo quelli della giornata chiesta; se non l'ha detta, i piu' nuovi."""
    numeri = {p[2] for p in pezzi if p[2]}
    if giorno and giorno in numeri:
        return [p for p in pezzi if p[2] == giorno], giorno
    if giorno and numeri:
        senza = [p for p in pezzi if not p[2]]
        if not senza:
            dubbi.append(f"la giornata chiesta e' la {giorno}, ma {che} che trovo sono della {max(numeri)}")
            return [p for p in pezzi if p[2] == max(numeri)], max(numeri)
        return senza, None
    if len(numeri) > 1:
        dubbi.append(f"ci sono {che} di piu' giornate ({', '.join(map(str, sorted(numeri)))}): ho usato l'ultima")
        return [p for p in pezzi if p[2] == max(numeri)], max(numeri)
    return pezzi, next(iter(numeri), None)


_TESTATA = re.compile(r"\W{0,6}(?:(?:ecco|le|la|i|il|formazion[ei]|squadre|schierament[oi]|voti|pagelle|della|di|per|alla|lega|fantacalcio|risultati)\W{1,3}){0,6}(?:giornata\b|\w{1,18}\W{0,2} ?giornata\b)")


def _per_giornata(testo: str, leggi) -> list[tuple]:
    """[(quello che ci ha letto, il numero)], una per «GIORNATA n». [] = e' una sola, o non si capisce come dividerle. 2/1/2027: con la 6 sopra e la 7 sotto nello stesso file contava la 6, e la 7 diventava «ALFA (bis)»."""
    righe = testo.split("\n")[:6000]
    teste = [(i, n) for i, r in enumerate(righe) if len(r) < 90 and "giornata" in r.lower() and _TESTATA.match(_piano(r)) and (n := _numero_giornata(r))][:400]
    if len({n for _i, n in teste}) < 2:
        return []
    fine = [*(i for i, _n in teste[1:]), len(righe)]
    pezzi, da = {}, teste[0][0]
    if any(n == x and teste[k - 1][1] != n for k, (_i, n) in enumerate(teste) if k for _j, x in teste[:k - 1]) and all(teste[k][0] - teste[k - 1][0] > 3 for k in range(1, len(teste))):   # una squadra alla volta, ognuna con la sua 6 e la sua 7: il nome sta prima della 6
        capi = {i: max((j for j in range(max(0, i - 6), i) if righe[j].strip()), default=i) for i, n in teste if n == teste[0][1]}
        da, capo = capi[teste[0][0]], ""
        for (i, n), j in zip(teste, fine):
            capo = righe[capi[i]] if capi.get(i, i) != i else capo
            pezzi.setdefault(n, []).extend(["", capo, *righe[i + 1:capi.get(j, j)]])
    else:
        for (i, n), j in zip(teste, fine):
            pezzi.setdefault(n, []).extend(righe[i:j])
    davanti = righe[:da]
    senza = leggi("\n".join(davanti))
    fuori = [(x, n) for n, rr in pezzi.items() if (x := leggi("\n".join([*([] if senza else davanti[-30:]), *rr])))]
    if len(fuori) == 1 and not senza:   # le altre righe «Giornata n» sono il calendario. Se le formazioni vengono subito sotto, senza un titolo loro, il numero non si sa
        k = max(k for k, (_i, n) in enumerate(teste) if n == fuori[0][1])
        return [(leggi(testo), None) if k and teste[k][0] - teste[k - 1][0] < 3 else fuori[0]]
    chi = [set(x.get("squadre") or x) for x, _n in fuori]
    if len(fuori) < 2 or not any(a & b for i, a in enumerate(chi) for b in chi[:i][-3:]):   # due giornate senza nemmeno una squadra in comune: non sono due giornate
        return []
    return [*([(senza, None)] if senza else []), *fuori]


def _di_questa(testo: str, giorno: int | None) -> list[str]:
    """Le righe di un calendario che parlano di quella giornata: sotto a «Giornata 7», o con 7 nella colonna «Giornata»."""
    fuori, ora, colonna = [], None, None
    for riga in testo.split("\n")[:3000]:
        if len(riga) > 300:
            continue
        caselle = [x.strip() for x in re.split(r"[|;\t]", riga)]
        if "giornata" in (bassa := riga.lower()):
            if n := _numero_giornata(riga):
                ora = n
            elif len(caselle) > 1:
                colonna = next((i for i, x in enumerate(caselle) if x.lower().startswith("giornata")), None)
        elif colonna is not None and colonna < len(caselle) and (m := re.match(r"\d{1,2}(?!\d)", caselle[colonna])):
            ora = int(m[0])
        if (ora is None or not giorno or ora == giorno) and bassa.strip():
            fuori.append(riga)
    return fuori


def _tutto(testi: dict[str, str], chiesto) -> dict | None:
    """Trova quali documenti sono i quattro che servono, e fa il conto. None = non e' questa richiesta, o mancano le formazioni o i voti."""
    if not vuole(chiesto) or not testi:
        return None
    ff, vv, cc, altri, dubbi = [], [], [], [], []
    i_voti = lambda t: v if len(v := voti(t)) >= 5 else None  # noqa: E731
    le_squadre = lambda t: f if (f := formazioni(t)) and any(len(s["titolari"]) >= 7 for s in f["squadre"].values()) else None  # noqa: E731
    for dove, testo in list(testi.items())[:30]:
        testo = str(testo or "")
        teste = [m.start() for m in re.finditer(r"(?m)^\[Foglio: [^\]\n]{0,100}\]$", testo)]
        for a, b in list(zip([0, *teste], [*teste, len(testo)]))[:40]:   # un foglio alla volta: qualcuno tiene tutto in un Excel solo
            if not (pezzo := testo[a:b]).strip():
                continue
            if v := i_voti(pezzo):
                vv += [(dove, x, n) for x, n in _per_giornata(pezzo, i_voti)] or [(dove, v, _del_nome(dove, pezzo))]
            elif c := classifica(pezzo):
                cc.append((dove, c))
            elif f := le_squadre(pezzo):
                ff += [(dove, x, n, pezzo) for x, n in _per_giornata(pezzo, le_squadre)] or [(dove, f, _del_nome(dove, pezzo, len(f["squadre"]) > 1), pezzo)]
            else:
                altri.append((dove, pezzo))
    if not ff or not vv:
        return None
    ff, g_f = _uniti(ff, dubbi, "le formazioni", chiesta := _numero_giornata(chiesto))
    vv, g_v = _uniti(vv, dubbi, "i voti", chiesta or g_f)
    if g_f and g_v and g_f != g_v:
        dubbi.append(f"le formazioni sono della giornata {g_f} e i voti della {g_v}")
    forma = {"partite": [], "squadre": {}, "dubbi": []}
    for dove, f, *_ in ff:   # una formazione per file, mandate dagli amici una per una
        if doppie := [n for n in f["squadre"] if _chiave(n) in map(_chiave, forma["squadre"])]:
            dubbi.append(f"la formazione di {', '.join(doppie[:4])} c'e' anche in {re.split(r'[\\/]', dove)[-1]}: ho usato la prima")
        forma["squadre"].update({k: v for k, v in f["squadre"].items() if k not in doppie})
        forma["partite"] += [p for p in f["partite"] if p not in forma["partite"]]
        forma["dubbi"] += f["dubbi"]
    if not forma["partite"]:   # chi gioca contro chi sta scritto altrove: nel calendario, o nel messaggio di chi raccoglie
        storte = []
        forma["partite"], nomi = _partite([x for _d, t in altri for x in _di_questa(t, chiesta or g_f or g_v)], forma["squadre"], storte)
        forma.update(partite=[(nomi.get(a, a), nomi.get(b, b)) for a, b in forma["partite"]], squadre={nomi.get(k, k): v for k, v in forma["squadre"].items()})
        if storte:
            forma["partite"] = []
            dubbi.append("nel calendario ci sono piu' partite per la stessa squadra, e non so quali sono di questa giornata")
    tutti = {}
    for dove, v, _g in vv:
        if diversi := [x["nome"] for k, x in v.items() if k in tutti and (tutti[k]["voto"], tutti[k]["ruolo"]) != (x["voto"], x["ruolo"])]:
            dubbi.append(f"due file di voti non dicono lo stesso per {', '.join(diversi[:4])}: ho usato il primo")
        tutti = {**v, **tutti}
    col_nome = [t for d, t in altri if _NEL_NOME.search(liscio(re.split(r"[\\/]", d)[-1]))]
    lette = col_nome or [t for _d, t in altri if len(regole(t)["dette"]) >= 3] or [t for *_x, t in ff if len(regole(t)["dette"]) >= 3]
    r = regole("\n".join(lette))
    dubbi += _dell_utente(r, chiesto)
    g = giornata(r, forma, tutti)
    miste = bool(g_f and g_v and g_f != g_v)   # le formazioni di una giornata coi voti di un'altra: quei punti non vanno in nessuna classifica
    quale = None if miste else chiesta if chiesta and {g_f, g_v} <= {None, chiesta} else g_f or g_v
    fuori = {"regole": r, "giornata": g, "numero": quale, "classifica": None, "dove": "", "righe": None, "stato": "", "dubbi": dubbi}
    if cc:
        quante = [sum(_stessa(n, c["righe"]) is not None for n in g["squadre"]) for _d, c in cc]
        if max(quante):
            migliori = [x for x, q in zip(cc, quante) if q == max(quante)]
            if len(migliori) > 1:
                dubbi.append(f"le classifiche sono {len(migliori)} ({', '.join(dict.fromkeys(re.split(r'[\\/]', d)[-1] for d, _ in migliori))}): ho guardato la prima")
            fuori["dove"], fuori["classifica"] = migliori[0]
            if miste or chiesta and quale and quale != chiesta:   # chiesta la 8 e c'e' solo la 7: i punti della 7 si dicono, ma nella sua classifica non si scrivono
                fuori["stato"] = "ferma"
                dubbi.append("la classifica non l'ho aggiornata: " + ("formazioni e voti non sono della stessa giornata" if miste else f"la giornata {chiesta} nei documenti non c'e'"))
            else:
                _la_classifica(fuori)
        else:
            dubbi.append("nella classifica non trovo nessuna delle squadre delle formazioni: non l'ho aggiornata")
    fuori["dubbi"] = list(dict.fromkeys([*dubbi, *g["dubbi"]]))
    return fuori


def _la_classifica(t: dict) -> None:
    """stato: «nuova» (aggiornata), «gia» (la giornata c'era gia'), «ferma» (non si puo' dire)."""
    c, g, n, dubbi = t["classifica"], t["giornata"], t["numero"], t["dubbi"]
    campi, r = c["campi"], t["regole"]
    giocano = {id(x): nome for p in g["partite"] for nome in (p["casa"], p["fuori"]) if (x := _stessa(nome, c["righe"]))} if g["partite"] else {id(x): nome for nome in g["squadre"] if (x := _stessa(nome, c["righe"]))}
    dopo = [(x["squadra"], x["giocate"] if x.get("giocate") is not None else sum(x[k] for k in ("vinte", "pari", "perse")) if all(x.get(k) is not None for k in ("vinte", "pari", "perse")) else None) for x in c["righe"] if id(x) in giocano]
    storte = [x["squadra"] for x in c["righe"] if all(x.get(k) is not None for k in ("giocate", "vinte", "pari", "perse")) and x["giocate"] != x["vinte"] + x["pari"] + x["perse"]]
    if storte:
        dubbi.append(f"nella classifica del file le giocate di {', '.join(storte[:4])} non sono la somma di vinte, pari e perse")
    fatte = [s for s, q in dopo if q is not None and n and q >= n]
    if fatte:
        t["stato"] = "gia" if len(fatte) == len(dopo) and not storte else "ferma"
        if t["stato"] == "ferma":
            dubbi.append(f"la classifica sembra aggiornata a meta': {', '.join(f'{s} {_it(q)} giocate' for s, q in dopo if q is not None)}. Non l'ho toccata: va chiesto, o si riparte da quella di prima")
        else:
            t["righe"] = aggiorna(c, [], r)
        return
    mancano = [x for p in g["partite"] for x in (p["casa"], p["fuori"]) if p["gol_casa"] is None or _stessa(x, c["righe"]) is None] if g["partite"] or "punti" in campi else [x for x, y in g["squadre"].items() if y["punti"] is None or _stessa(x, c["righe"]) is None]
    ferme = [x for x in g["squadre"] if g["partite"] and not any(x in (p["casa"], p["fuori"]) for p in g["partite"])]
    mancano += ferme if len(ferme) > 1 else []   # una riposa, due no: la loro partita non l'ho letta
    if mancano or not g["partite"] and "punti" in campi:
        t["stato"] = "ferma"
        dubbi.append("la classifica non l'ho aggiornata: " + (f"per {', '.join(dict.fromkeys(mancano))} manca il risultato, o il nome nella classifica" if mancano else "non so chi ha giocato contro chi"))
        return
    if not n or all(q is None for _s, q in dopo):
        dubbi.append("non so se questa giornata nella classifica c'e' gia' (" + ("non trovo il numero della giornata" if not n else "non c'e' la colonna delle giocate") + "): l'ho aggiunta a quello che c'e'")
    elif prima := [f"{s} {_it(q)}" for s, q in dopo if q is not None and q != n - 1]:
        dubbi.append(f"prima della giornata {n} le giocate dovrebbero essere {n - 1}, nella classifica ci sono: {', '.join(prima[:6])}")
    if assenti := [x["squadra"] for x in c["righe"] if id(x) not in giocano]:
        dubbi.append(f"{', '.join(assenti[:6])}: in classifica ma senza una partita in questi documenti, la riga e' rimasta com'era")
    t["stato"], t["righe"] = "nuova", aggiorna(c, g["partite"], r, None if g["partite"] else {k: x["punti"] for k, x in g["squadre"].items()})
    for a, b in zip(t["righe"], t["righe"][1:]):
        uguali = (a.get("punti"), a.get("totali") if "punti" not in campi else 0) == (b.get("punti"), b.get("totali") if "punti" not in campi else 0)
        if uguali and "scontri" in r["criterio"] and all((_differenza(a) if k == "differenza" else a.get(k)) == (_differenza(b) if k == "differenza" else b.get(k)) for k in r["criterio"][:r["criterio"].index("scontri")]):
            dubbi.append(f"{a['squadra']} e {b['squadra']} sono a pari punti e decidono gli scontri diretti, che in questi documenti non ci sono: l'ordine fra loro va controllato")
        elif uguali and _davanti(a, campi, r) == _davanti(b, campi, r):
            dubbi.append(f"{a['squadra']} e {b['squadra']} sono pari in tutto: le ho lasciate nell'ordine di prima")
    if "totali" in campi and (r["casa"] or r["fuori"]):
        dubbi.append(f"nella colonna «{c['colonne'][campi['totali']]}» ho sommato i punti col fattore campo compreso")
    if altre := [x for i, x in enumerate(c["colonne"]) if i not in campi.values() and x]:
        if altre := [x for x in altre if _pulito(x) not in ("allenatore", "fantallenatore", "mister", "presidente", "manager", "di", "chi", "amico", "giocatore", "proprietario")]:
            dubbi.append(f"le colonne {', '.join(f'«{x}»' for x in altre[:5])} della classifica le ho lasciate com'erano")


_NOMI = {"gol": "gol", "gol_subito": "gol subito (portiere)", "assist": "assist", "ammonizione": "ammonizione", "espulsione": "espulsione", "rigore_parato": "rigore parato", "rigore_sbagliato": "rigore sbagliato", "autogol": "autogol", "imbattuto": "portiere imbattuto", "casa": "a chi gioca in casa", "fuori": "a chi gioca fuori"}
_CRITERI_DETTI = {"differenza": "differenza reti", "gol_fatti": "gol fatti", "totali": "punti totali", "scontri": "scontri diretti"}


def _regole_dette(r: dict) -> str:
    """Una riga: quelle scritte nel regolamento, e quelle solite che nessuno ha detto."""
    scritte, solite = [], []

    def metti(campi, testo):
        (scritte if any(c in r["dette"] for c in campi) else solite).append(testo)
    for k, nome in _NOMI.items():
        if k in r["dette"] or r[k]:
            metti([k], _ogni_subiti(r) if k == "gol_subito" else f"{nome} {_segno(r[k])}")
    if r["solo_espulsione"] is not None:
        metti(["solo_espulsione"], "a chi e' ammonito e poi espulso si toglie " + ("solo l'espulsione" if r["solo_espulsione"] else "tutto"))
    if r["gol_ruolo"]:
        metti(["gol_ruolo"], "gol di un " + ", di un ".join(f"{_RUOLO_DETTO[k]} {_segno(v)}" for k, v in r["gol_ruolo"].items()))
    if r["rigore_segnato"] is not None:
        metti(["rigore_segnato"], f"gol su rigore {_segno(r['rigore_segnato'])}")
    if not r["casa"] and "casa" not in r["dette"]:
        solite.append("niente in piu' a chi gioca in casa")
    metti(["soglia"], ("gol a " + ", ".join(map(_it, r["soglie"])) if len(r["soglie"]) > 1 else f"primo gol a {_it(r['soglia'])} punti"))
    metti(["passo"], f"poi uno ogni {_it(r['passo'])}")
    metti(["cambi"], f"al massimo {r['cambi']} cambi" if r["cambi"] is not None else "cambi senza limite")
    metti(["panchina"], "entra il primo della panchina " + ("dello stesso ruolo" if r["panchina"] == "stesso ruolo" else "di qualsiasi ruolo") + " che ha il voto")
    if r["voto_ufficio"] is not None or r["ufficio_ruolo"]:
        metti(["voto_ufficio", "ufficio_ruolo"], "se non c'e' nessuno, d'ufficio " + ", ".join([_it(r["voto_ufficio"])] if r["voto_ufficio"] is not None else [f"{_it(v)} al {_RUOLO_DETTO[k]}" for k, v in r["ufficio_ruolo"].items()]))
    for k, chi in (("ammonito_sv", "ammonito"), ("espulso_sv", "espulso")):
        if r[k]:
            metti([k], f"{chi} senza voto {_it(r[k]['voto'])}" + (" meno il cartellino" if r[k]["malus"] else ""))
    metti(["vittoria", "pareggio", "sconfitta"], f"vittoria {_it(r['vittoria'])}, pareggio {_it(r['pareggio'])}, sconfitta {_it(r['sconfitta'])}")
    metti(["criterio"], "a pari punti " + ", poi ".join(_CRITERI_DETTI[c] for c in r["criterio"]))
    return ("Regole scritte nei documenti: " + "; ".join(scritte) + ". " if scritte else "") + ("Solite, non dette nei documenti: " + "; ".join(solite) + "." if solite else "")


def nota(testi: dict[str, str], chiesto) -> str:
    """Il conto gia' fatto, per chi legge i documenti. "" = non e' questa richiesta, o mancano le formazioni o i voti."""
    if not (t := _tutto(testi, chiesto)):
        return ""
    g, righe = t["giornata"], []
    for nome, s in g["squadre"].items():
        chi = nome + (f" ({s['di']})" if s["di"] else "")
        if s["punti"] is None:
            righe.append(f"- {chi}: non si puo' contare, guarda i dubbi")
            continue
        campo = f" ({_it(s['punti'] - s['campo'])} {_segno(s['campo'])} del campo)" if s["campo"] else ""
        cambi = "; ".join(c["detto"] for c in s["cambi"]) or "nessuno"
        senza = "".join(f"; {x['giocatore']} senza sostituto: {x['perche']}" for x in s["senza"])
        righe.append(f"- {chi}: {_it(s['punti'])} punti{campo}, {s['gol']} gol. Cambi: {cambi}{senza}. Hanno giocato: " + ", ".join(f"{x['giocatore']} {_it(x['fantavoto'])}" for x in s["giocano"]))
    fuori = f"\n\nFANTACALCIO, gia' contato da un programma con le regole scritte nei documenti: usa questi, non rifare i conti.\n{_regole_dette(t['regole'])}\nPunti" + (f" della giornata {t['numero']}" if t["numero"] else "") + ":\n" + "\n".join(righe)
    if g["partite"]:
        fuori += "\nRisultati (in casa la prima):\n" + "\n".join(f"- {p['casa']} - {p['fuori']}: " + (f"{p['gol_casa']}-{p['gol_fuori']} ({_it(p['punti_casa'])} a {_it(p['punti_fuori'])})" if p["gol_casa"] is not None else "non si puo' dire") for p in g["partite"])
    if t["righe"]:
        c = t["classifica"]
        tabella = "\n".join(" | ".join(map(str, x)) for x in [c["colonne"], *([_it(v) if isinstance(v, float) else v for v in x["celle"]] for x in t["righe"])])
        if t["stato"] == "nuova":
            fuori += f"\nClassifica nuova, gia' aggiornata con questi risultati e gia' in ordine (da scrivere in {t['dove']}):\n{tabella}"
        else:
            a_posto = [x["squadra"] for x in t["righe"]] == [x["squadra"] for x in c["righe"]]
            fuori += f"\nLa classifica in {t['dove']} ha gia' {t['numero']} giocate: la giornata {t['numero']} c'e' gia', non aggiungerla un'altra volta. " + ("E' in ordine:" if a_posto else "L'ordine pero' non e' giusto, in ordine e' cosi':") + f"\n{tabella}"
    return fuori + ("\nDubbi, da dire all'utente:\n" + "\n".join(f"- {d}" for d in t["dubbi"][:25]) if t["dubbi"] else "")


def tabella_nuova(testi: dict[str, str], chiesto) -> dict | None:
    """{"dove", "foglio", "colonne", "righe"}: la classifica nuova intera, da scrivere nel file. None = non c'e' niente da scrivere (manca qualcosa, o la giornata c'era gia' ed e' in ordine)."""
    if not (t := _tutto(testi, chiesto)) or not t["righe"] or t["stato"] == "gia" and [x["squadra"] for x in t["righe"]] == [x["squadra"] for x in t["classifica"]["righe"]]:
        return None
    return {"dove": t["dove"], "foglio": t["classifica"]["foglio"], "colonne": list(t["classifica"]["colonne"]), "righe": [list(x["celle"]) for x in t["righe"]]}


_DA_SCRIVERE = re.compile(r"\b(?:aggiorn(?!at[oaie]\b)\w{1,8}|rifa(?:i|mmi|re|lla|mmela|rla)?|rimett\w{1,8}|sistem(?!at[oaie]\b)\w{1,8}|scriv\w{1,8}|mett\w{1,8}|complet(?!at[oaie]\b)\w{1,8}|segn(?!at[oaie]\b)\w{1,8}|compil(?!at[oaie]\b)\w{1,8}|update)\b[^.!?\n]{0,60}\b(?:classific\w|standings|excel|tabella)|\bclassific\w\b[^.!?\n]{0,60}\b(?:aggiorn(?!at[oaie]\b)\w{1,8}|aggiornata (?:nel|nell'|sull'|sul)\b|va aggiornat\w|da aggiornare|rimett\w{1,8})")


def da_scrivere(chiesto) -> bool:
    """«Aggiornami la classifica» si scrive; «dimmi la classifica aggiornata» no."""
    return vuole(chiesto) and bool(_DA_SCRIVERE.search(_piano(chiesto, 6000)))


def chiamate(t: dict | None, dati: bytes) -> list[tuple[str, dict]]:
    """La classifica nuova, come la vuole lo strumento dei fogli: riga per riga, al posto di quella che c'e'. Le colonne con una formula («Punti» = vinte per tre piu' pari) si calcolano da sole e non si toccano. [] = non si riesce."""
    if not t or not dati or not str(t["dove"]).lower().endswith((".xlsx", ".xlsm")):
        return []
    import io

    import openpyxl
    try:
        fogli = openpyxl.load_workbook(io.BytesIO(dati), read_only=False)
        g = fogli[t["foglio"]] if t["foglio"] in fogli.sheetnames else fogli.worksheets[0] if len(fogli.sheetnames) == 1 else None
    except Exception:  # noqa: BLE001 - un file rovinato: lo dice gia' chi lo legge
        return []
    nomi, righe = [str(c) for c in t["colonne"]], t["righe"]
    if g is None or not righe or len({liscio(n) for n in nomi}) != len(nomi) or any(len(r) != len(nomi) for r in righe):
        return []
    celle = [list(r) for r in g.iter_rows(min_row=1, max_row=min(g.max_row, 400), max_col=min(g.max_column, 60), values_only=True)]
    testa = next((i for i, r in enumerate(celle) if {liscio(n) for n in nomi} <= {liscio(str(c).strip()) for c in r if c is not None}), None)
    if testa is None:
        return []
    dove = {liscio(str(c).strip()): k for k, c in enumerate(celle[testa]) if c is not None}
    calcolate = {n for n in nomi if any(isinstance(r[dove[liscio(n)]], str) and r[dove[liscio(n)]].startswith("=") for r in celle[testa + 1:testa + 1 + len(righe)])}
    posto = next((k for k, n in enumerate(nomi) if n not in calcolate and [r[k] for r in righe] == list(range(1, len(righe) + 1))), None)
    squadra = next((k for k, n in enumerate(nomi) if n not in calcolate and all(isinstance(r[k], str) and re.search(r"[^\W\d_]", r[k]) for r in righe) and len({r[k] for r in righe}) == len(righe)), None)
    chiave = posto if posto is not None else squadra
    if chiave is None:
        return []
    base = {"file": t["dove"], "foglio": g.title}
    fuori = [("pc_foglio", {**base, "che": "compila", "righe": [{nomi[chiave]: r[chiave], **{n: v for k, (n, v) in enumerate(zip(nomi, r)) if k != chiave and n not in calcolate}} for r in righe]})]
    if posto is None and (punti := next((n for n in nomi if re.fullmatch(r"(?:punti|pt\.?|pti\.?|punteggio|totale)(?: in classifica| totali)?", liscio(n))), None)):
        fuori.append(("pc_foglio", {**base, "che": "ordina", "colonna": punti, "al_contrario": True}))
    return fuori
