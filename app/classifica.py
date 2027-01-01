"""«Mi fai le classifiche in un foglio nuovo, una per categoria, con posto, nome e tempo?» (1/1/2027).

Provando Jack con un'AI vera: diciotto bambini, i tempi in un foglio e le fasce d'eta' in un altro. L'AI le ha scritte a occhio: due bambini nella categoria sbagliata, e 1:08,05 davanti a 1:03,90. Qui la classifica la fa un
programma, dalla tabella letta: il nome, il tempo o i punti, la categoria (una colonna, o una tabellina di fasce «nati dal / al», «eta' da / a», anche in un altro foglio o scritta nella richiesta). Chi e' ritirato, squalificato
o non ha un tempo resta senza posto; a pari merito lo stesso posto, e quello dopo si salta. Nei tempi vince il piu' piccolo, nei punti il piu' grande.
- nota(stato, chiesto, testi): la classifica pronta, riga per riga, e la chiamata per scriverla nel foglio nuovo;
- fermo(stato, a) per il foglio, passa(stato, a) per i documenti: sta per scrivere posti, ordine o gruppi diversi. E anche quando la classifica non l'ha fatta il programma: 1, 2, 3, e accanto i tempi non sono in ordine;
- manca(stato, risposta): lo stesso nella risposta, e chi e' senza posto va detto.

Si tace se le colonne possibili sono due, se un valore non si capisce, se ci sono penalita', spareggi o prove da sommare, se l'utente ha detto di cambiare qualcosa a qualcuno, se le fasce si accavallano. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re
from collections import Counter

from . import pronti_fogli, tabelle_scritte
from .programmino import numero
from .quale_riga import liscio

RIGHE, LETTERE, PRONTE = 600, 400_000, 200
_parole = lambda t: re.findall(r"[a-z]+|\d+", liscio(str(t or "")[:400]))  # noqa: E731

_VUOLE = re.compile(r"\bclassific(?:a|he)\b|\bgraduatori[ae]\b|\bpodio\b|\b(?:ranking|leaderboard|standings?)\b|\bordine (?:di |d')arrivo\b|\bchi (?:ha|hanno) vinto\b|\bchi (?:vince|e arrivat\w (?:prim|second|terz)\w)\b|\b(?:il|col|con il|i|in che) post[oi] (?:di ognuno|di ciascuno|di tutti|e il (?:nome|tempo)|e arrivat\w)|\b(?:il|col|con il) posto, ")
_E_UN_VERBO = re.compile(r"\bclassifica(?:mi|li|le)?\s(?:tutt[ie]\s)?(?:questi|queste|i|le|gli|ogni)\s(?:mie[i]?\s)?(?:file|document|foto|immagin|mail|email|messagg|spes|moviment|fattur|scontrin|client|recension|rispost|test[oi]\b)")
_DI_SQUADRA = re.compile(r"\b(?:a|per|delle|di|tra le|fra le|tra|fra) (?:squadr|societ|club|team\b|scuol|contrad|nazion|quartier)")
_CONTI = re.compile(r"\bsomm\w+|\bmedia\b|\bmiglior\w? (?:temp|tentat|prov|risultat|salt|lanc|punteg|di (?:due|tre))|\bscart(?:a|ando|are|ate)\b|\bhandicap|\bcoefficient|\bpenali|\babbuon|\bspareggi|\bbonus\b|\ba parita d\w+ [^.;\n]{0,60}\b(?:vince|davanti|prima|conta|guard|precede|piu)\b|\bdal (?:piu lento|peggior\w|meno|ultimo)\b|\bal contrario\b|\bvince (?:chi|quell\w|il) [^.;\n]{0,40}\b(?:meno|minor|maggior|piu (?:bass|alt|lung|tempo|a lungo|piccol))|\bchi (?:ha|fa|ne ha|ne fa) (?:meno|il minor)")
# Chi vince qui non e' il piu' veloce, ne' chi ha piu' punti: l'apnea, il golf, «chi ha resistito di piu'», «dal piu' basso». E le classifiche che non vuole: «non mi serve la classifica», «l'ho gia' fatta»
_AL_ROVESCIO = re.compile(r"\bapnea\b|\bplank\b|\bresist\w+|\bdur(?:a|ano|ato|ata|ati) di (?:piu|meno)\b|\b(?:mini)?golf\b|\bramino\b|\bscala (?:40|quaranta)\b|\bregat\w+|\bfreccette\b|\b(?:dei|delle|i|le|dal|dai) (?:\w+ )?peggior\w|\bvinc\w+ (?:chi|quell\w)\b|\bchi (?:\w+ ){1,3}?(?:di )?meno\b|\bdal(?:la)? (?:\w+ ){0,2}?piu (?:giovan|vecchi|anzian|piccol)\w"
                          r"|\bdoppi[oa]\b|\b(?:togli|aggiung|somm|moltiplic|dimezz|raddoppi)(?:endo|ando)\b|\b(?:un|mezzo|due|tre|\d{1,3}) (?:punt[oi]|second[oi]) (?:in (?:piu|meno)|di (?:penal|vantaggi|abbuon)\w+|a tutti|a chi)\b")
_NEI_TEMPI, _NEI_PUNTI = re.compile(r"\bpiu (?:tempo|a lungo|ore|minuti)\b|(?<!\bal )(?<!\bai )(?<!alla )(?<!alle )\bpiu lent\w|\btemp[oi] (?:piu (?:lung|alt)|maggior)\w|\bdal(?: \w+)? piu (?:alt|lung|lent)\w|\bdecrescente\b"), re.compile(r"\bdal(?:la)? (?:\w+ ){0,2}?piu (?:bass|scars|lent)\w|(?<!de)crescente\b|\bpunteggi\w? piu bass\w")
_NON_LA_VUOLE = re.compile(r"\b(?:non|senza) (?:\w+ ){0,3}?(?:classific|graduatori)\w*|\b(?:classific\w|graduatori\w)[^.;!?\n]{0,30}? (?:l'ho|ce l'ho|c'e|l'abbiamo|e) gia\b|\bgia fatt[ae]\b")
_UNO_IN_PIU = re.compile(r"\b(?:aggiung|inser|manc|mett\w* anche|c'era anche|ci sono anche|c'e anche)\w{0,6} [^.;!?\n]{0,60}?(?:\d{1,3}[:,.]\d|\d (?:punt|gol|met|sec|vot)|\bha (?:fatto|preso)\b|\b(?:col|con un|con il) (?:temp|punteg))|\b(?:ha|hanno) (?:fatto|preso|segnato|totalizzato) \d")   # «aggiungi anche Gino, che ha fatto 15 punti»: nella tabella non c'e'
_NOTE = frozenset("note nota stato esito osservazioni osservazione annotazioni risultato status notes remarks arrivo arrivi situazione commenti commento altro".split())
_TOGLIE = re.compile(r"\bsqualific|\besclu|\bnon (?:cont|mett|consider|va mess|vale)|\btranne\b|\bfuori gara\b|\bpenali|\bsecond[oi] in piu\b|\bbonus\b|\btogli|\bsbagliat|\bcorregg|\bin realta\b|\binvece\b|\bera (?:il|la)?\b|\britirat")
_TAGLIA = re.compile(r"\b(?:sol[oaie]|soltanto|only) (?:i|le|gli|chi|quelli|quelle|la|dei|delle|degli|per|the)\b|\b(?:tranne|esclus\w+|a parte|senza contare)\b")   # un pezzo della tabella: i posti si rifanno fra quelli
_PRIMI = re.compile(r"\bprim[ie] (?:tre|due|cinque|dieci|\d+)\b|\bpodio\b|\btop\b")
_UNA_DOMANDA = re.compile(r"\b(?:in )?(?:che|quale) post|\bchi (?:ha|hanno) vinto\b|\bchi (?:vince|e arrivat\w|e (?:prim|second|terz|ultim)\w)\b|\bquant[ioae]\b|\bwho won\b")   # «chi ha vinto?»: dei ritirati non gliene importa
_IN_FILA = re.compile(r"\bsenza (?:saltare|saltarne|salti|buchi)\b|\bnon (?:si |va )?salt\w+|\b(?:quello|il posto|chi viene|chi e) dopo (?:e il|prende il|ha il) (?:posto )?(?:successiv|subito)")
_GRUPPI = re.compile(r"\bcategori|\bfasc(?:ia|e)\b|\bclassifiche\b|\bgraduatorie\b|\buna per\b|\bper (?:ogni|ciascun\w*|classe|gruppo|eta|anno|sesso|livello|specialita|gara|distanza)\b|\bogni (?:class|grupp|ann|eta)|\bdivis[aeio]\b|\bseparat[aeio]\b|\bsuddivis\w\b|\bby (?:age|category|class|group)\b")
_PER_SESSO = re.compile(r"\bmaschi\w* e (?:le |per )?femmin|\bfemmin\w* e (?:i |per )?masch|\b(?:uomini|ragazzi|bambini) e (?:le )?(?:donne|ragazze|bambine) (?:separat|a parte|divis)|\bdonne e uomini\b|\buomini e donne\b|\b(?:per|by) (?:sesso|gender|sex)\b")

# ---- le colonne

_PERSONE = frozenset("nome nominativo nominativi atleta atleti bambino bambina bambini ragazzo ragazza concorrente concorrenti partecipante partecipanti giocatore giocatrice corridore nuotatore nuotatrice alunno alunna studente iscritto iscritti candidato candidata coppia sciatore ciclista pilota cantante venditore venditrice autore name player athlete runner student competitor participant".split())
_SQUADRE = frozenset("squadra squadre societa club team scuola contrada equipe".split())
_TEMPO = frozenset("tempo tempi crono cronometro time times".split())
_PUNTI = frozenset("punti punto punteggio punteggi punt pt pti pts score scores points media voto voti votes preferenze gol goal goals reti metri misura lunghezza salto lancio totale km chilometri vendite venduti venduto incasso fatturato copie".split())
_NO_VALORE = frozenset("limite partenza iscrizione iscrizioni intermedio passaggio parziale parziali scadenza consegna subiti subite persi perse errori distanza vasca bersaglio pallino ora orario data prezzo costo prenotazione turno squadra precedente scorso 2025 personale record".split())
_ROVINA = frozenset("penalita penalty penalties abbuono abbuoni bonus malus handicap coefficiente spareggio".split())
_CATEGORIE = frozenset("categoria categorie cat classe gruppo fascia sezione livello divisione division category class group sesso genere specialita gara distanza stile percorso".split())
_GARE = frozenset("specialita gara distanza stile percorso disciplina prova".split())
_SESSO = frozenset("sesso genere sex gender".split())
_NASCITA, _ETA = frozenset("nascita nato nata nati annata anno born birth year".split()), frozenset("eta anni age".split())
_E_POSTO = re.compile(r"(?:posto|posizione|pos|piazzamento|classifica|rank|place|position|arrivo)")
_A_TAVOLA = re.compile(r"\b(?:auto|macchin\w|garage|tavol\w|fila|file|targa|sedi[ae]|sedut\w|camper|barc\w|turn[oi]|ospit\w|invitat\w|passegger\w|post[oi] letto|parchegg\w+|ormegg\w*|piazzol\w|prenot\w+|palco|platea|cabin\w|armadiett\w|scaffal\w|magazzin\w)\b")
_COSE = frozenset("canzone brano titolo prodotto articolo tappa film libro piatto ricetta via citta luogo file capitolo esercizio attivita gioco".split())
_testa = lambda c: set(_parole(c))  # noqa: E731
_e_posto = lambda c: bool(_E_POSTO.fullmatch(" ".join(_parole(c))))  # noqa: E731

_FUORI_CHIARO = r"ritirat\w|ritiro|rit|squalificat\w|squalifica|squal|assente|non (?:partit\w|arrivat\w|classificat\w|finit\w|e partit\w|e arrivat\w|ha finito|ha partecipato|pervenut\w)|fuori (?:gara|classifica|tempo massimo|tempo)|dnf|dns|dsq|withdrawn|disqualified|absent|retired|abbandon\w+"
_FUORI, _FUORI_ACCANTO = re.compile(rf"(?:si e )?(?:{_FUORI_CHIARO}|sq|ass|abs|dq|nc|np|na|nd|nt|n d|n p|n c)(?:\s[a-z ]{{0,60}})?"), re.compile(rf"(?:si e )?(?:{_FUORI_CHIARO})(?: (?:per|al|alla|in|a) [a-z ]{{0,60}})?")


def _fuori(cella, accanto: bool = False) -> bool:
    t = " ".join(re.findall(r"[a-z0-9]+", liscio(str(cella or "")[:90]).replace(".", "")))
    return bool((_FUORI_ACCANTO if accanto else _FUORI).fullmatch(t))


_vuota = lambda x: not str(x or "").strip(" -–—/_.?")  # noqa: E731

# ---- i valori

_ORE = re.compile(r"(\d{1,2}):(\d{2}):(\d{2})(?:[.,](\d{1,6}))?")
_MINUTI = (re.compile(r"(\d{1,3}) ?[:'] ?(\d{1,2})(?: ?[.,:'\"] ?(\d{1,3}))? ?\"?"), re.compile(r"(\d{1,2})\.(\d{2})[.,](\d{1,3})"), re.compile(r"(\d{1,3}) ?(?:m|min|minuti|minuto|')\.? ?(?:e )?(?:(\d{1,2})(?:[.,](\d{1,3}))? ?(?:s|sec|secondi)?\.?)?"))
_SECONDI, _NUMERI = re.compile(r"(\d{1,3}) ?\" ?(\d{1,3})?"), re.compile(r"(\d{1,4})(?:[.,](\d{1,3}))? ?(?:s|sec|secondi)?\.?")
_UNITA = re.compile(r" ?(?:punti|punto|pti|pts|pt|metri|mt|m|cm|km|kg|voti|gol|goal|euro|€|copie|pezzi|points?)\.?$", re.IGNORECASE)


def _tempo(x) -> tuple[float, str] | None:
    """(i secondi, com'e' scritto). «1:02,40», «44,25», «59"8», «1'02"40», «2:15:30», «3 min 20 s»."""
    t = liscio(" ".join(str(x or "")[:40].split())).replace("’", "'").replace("′", "'").replace("''", '"').replace("″", '"').replace("”", '"').replace("“", '"')
    dopo = lambda c: float(f"0.{c}") if c else 0.0  # noqa: E731
    if m := _ORE.fullmatch(t):
        return (int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) + dopo(m[4]), "excel" if len(m[1]) == 2 and m[1][0] == "0" else "ore") if int(m[2]) < 60 and int(m[3]) < 60 else None
    for come in _MINUTI:
        if m := come.fullmatch(t):
            return (int(m[1]) * 60 + int(m[2] or 0) + dopo(m[3]), "minuti") if int(m[2] or 0) < 60 else None
    if m := _SECONDI.fullmatch(t):
        return int(m[1]) + dopo(m[2]), "secondi"
    return (int(m[1]) + dopo(m[2]), "numeri") if (m := _NUMERI.fullmatch(t)) else None


def _tempi(celle: list[str]) -> list[float | None] | None:
    """I secondi di una colonna (None = vuota o fuori gara). None = qualcuno non si capisce, o sono scritti in modi che insieme non si confrontano."""
    letti = [None if _vuota(c) or _fuori(c) else _tempo(c) or () for c in celle]
    if () in letti:
        return None
    veri, modi = [t[0] for t in letti if t], {t[1] for t in letti if t}
    if not veri or min(veri) <= 0 or modi & {"ore", "excel"} and modi & {"numeri", "secondi"} or "excel" in modi and len(modi) > 1 or modi == {"numeri"} and max(veri) > 10 * min(veri):   # «1.02» e «59.80»: uno e' in minuti
        return None
    return [t[0] if t else None for t in letti]


def _punti(celle: list[str]) -> list[float | None] | None:
    """I numeri di una colonna. None = qualcuno non si capisce: «7+», «9 su 10»."""
    nude = ["" if _vuota(c) or _fuori(c) else _UNITA.sub("", str(c).strip()) for c in celle]
    col_punto = any(re.search(r"\.\d{1,2}$", c) for c in nude)   # «8.5», da Excel: allora 8.125 e' otto virgola qualcosa
    nn = [None if not c else () if re.search(r"[+-]$|[a-zA-Z:/]", c) or (n := numero(c, col_punto)) is None else n for c in nude]
    return None if () in nn or all(n is None for n in nn) else nn


def _come_si_scrive(celle: list[str], tempi: bool) -> list[str]:
    """Come lo leggerebbe lui: dentro a Excel 1:02,40 arriva come «00:01:02.400000», e 44,25 come «44.25»."""
    tutti_tondi = all(m[3] == "00" and not m[4] for c in celle if (m := _ORE.fullmatch(c.strip())))
    fuori = []
    for c in celle:
        c = " ".join(c.split())
        if tempi and (m := _ORE.fullmatch(c)) and len(m[1]) == 2 and m[1][0] == "0":
            dopo = "," + m[4].rstrip("0").ljust(2, "0") if m[4] else ""
            c = f"{int(m[2])}:{m[3]}{dopo}" if m[1] == "00" else f"{int(m[1])}:{m[2]}" if tutti_tondi else f"{int(m[1])}:{m[2]}:{m[3]}"
        fuori.append(re.sub(r"^(\d+)\.(\d{1,2})$", r"\1,\2", c))
    return fuori


# ---- le tabelle lette

def _tabelle(testo, nome: str) -> list[tuple[str, list[str], list[list[str]]]]:
    """[(il foglio, le colonne, le righe)]: ogni gruppo di righe a caselle, la prima coi nomi. Se dopo un titoletto le righe vanno avanti senza i nomi, di quel foglio non ci si fida: ne mancherebbe un pezzo."""
    fuori = []
    for pezzo in re.split(r"(?m)^\[Foglio: ", str(testo or "")[:LETTERE])[:30]:
        foglio, chiusa, corpo = pezzo.partition("]\n")
        foglio, corpo = (foglio, corpo) if chiusa and "\n" not in foglio else ("", pezzo)
        if str(nome).lower().endswith((".csv", ".tsv")):
            gruppi = [[[str("" if c is None else c).strip() for c in r] for r in tabelle_scritte.dal_testo(corpo) or []]]
        else:
            gruppi = [[]]
            for r in corpo.splitlines()[:5000]:
                if " | " in r:
                    gruppi[-1].append(["" if c.strip() == "(vuota)" else c.strip() for c in r.split(" | ")])
                elif r.strip() and gruppi[-1]:
                    gruppi.append([])
        sue, larghe = [], set()
        for righe in gruppi[:40]:
            if not righe:
                continue
            testa, dati = righe[0], [r for r in righe[1:] if any(r)]
            if not (sum(bool(c) for c in testa) >= 2 and all(not c or re.search(r"[^\W\d_]", c) and len(c) <= 60 and not _NUMERO_SOLO.search(c) for c in testa) and len(set(filter(None, testa))) == sum(bool(c) for c in testa)):
                if len(testa) in larghe:
                    sue = []
                    break
                continue
            larghe.add(len(testa))
            if 2 <= len(dati) <= RIGHE and all(len(r) == len(testa) for r in dati):
                sue.append((foglio, testa, dati))
        fuori += sue
    return fuori


_NUMERO_SOLO = re.compile(r"^\d+(?:[.,:]\d+)*$|\d[:'\"]\d")


def _di_chi(testa: list[str], righe: list[list[str]]) -> list[int]:
    """Le colonne del nome: «Cognome» e «Nome», «Atleta», o la sola di parole tutte diverse."""
    tt = [_testa(c) for c in testa]
    if (cognome := [i for i, t in enumerate(tt) if "cognome" in t and "nome" not in t]) and (nome := [i for i, t in enumerate(tt) if "nome" in t and "cognome" not in t]):
        return sorted((cognome[0], nome[0]))
    for quali in (_PERSONE | {"cognome"}, _SQUADRE):
        if sue := [i for i, t in enumerate(tt) if t & quali and not t & _CATEGORIE]:
            return sue[:1]
    sue = [i for i, t in enumerate(tt) if not t & (_CATEGORIE | _TEMPO | _PUNTI) and all(re.search(r"[^\W\d_]{2}", r[i]) for r in righe) and len({liscio(r[i]) for r in righe}) == len(righe)]
    return sue if len(sue) == 1 else []


def _valore(testa: list[str], righe: list[list[str]], piano: str, nome: list[int]) -> tuple[int, bool, list] | None:
    """(la colonna, se sono tempi, i valori). None = ce n'e' piu' di una, o non si capisce."""
    trovate = []
    for i, c in enumerate(testa):
        t, celle = _testa(c), [r[i] for r in righe]
        if i in nome or t & (_NO_VALORE | _CATEGORIE - _GARE | _NASCITA | _ETA) or _e_posto(c):
            continue
        if t & _TEMPO or not t & _PUNTI and any(re.fullmatch(r"\d{1,2}[:'’]\d{2}(?:[.,\"”]\d{1,3}\"?)?", x) for x in celle) and not t & _GARE - {"gara", "prova"}:
            if not (vv := _tempi(celle)) and t & _TEMPO:
                return None
            if vv:
                trovate.append((i, True, vv))
        elif t & _PUNTI:
            if not (vv := _punti(celle)):
                return None
            trovate.append((i, False, vv))
    if len(trovate) > 1:
        dette = [x for x in trovate if any(len(p) > 2 and re.search(rf"\b{p}\b", piano) for p in _testa(testa[x[0]]))]
        finali = [x for x in trovate if _testa(testa[x[0]]) & {"totale", "finale", "definitivo", "ufficiale"}]
        trovate = dette if len(dette) == 1 else finali
    return trovate[0] if len(trovate) == 1 and sum(v is not None for v in trovate[0][2]) >= 3 else None


# ---- le fasce

_DATA = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].*)?|(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})")


def _giorno(x, fine: bool = False) -> tuple[int, int, int] | None:
    """«2014», «14/03/2014»: l'anno da solo e' dal primo o all'ultimo giorno."""
    t = str(x or "").strip()[:40]
    if re.fullmatch(r"(?:19|20)\d{2}(?:\.0)?", t):
        return (int(t[:4]), 12, 31) if fine else (int(t[:4]), 1, 1)
    m = _DATA.fullmatch(t)
    return None if not m else (int(m[1]), int(m[2]), int(m[3])) if m[1] else (int(m[6]), int(m[5]), int(m[4]))


_TRATTO = re.compile(r"(?:(?:i |le |gli )?nat[ioae] )?(?:(?:nel|dal|dai|da|del|dei|tra il|tra i|fra il|fra i|tra|fra|from|anni|eta) )?(\d{1,4}) ?(?:-|–|—|/|e il|e i|e nel|e|ed|ai|agli|al|a|fino al|fino ai|to|and) ?(\d{1,4})(?: anni| compresi)?")
_APERTO = ((re.compile(r"(?:(?:i |le )?nat[ioae] )?(?:fino (?:a|ai|al|agli)|entro (?:i|il)|under|sotto (?:i|gli)|max|massimo) ?(\d{1,4})(?: anni)?|(\d{1,4}) e (?:precedenti|prima|meno)"), "fino"),
           (re.compile(r"(?:(?:i |le )?nat[ioae] )?(?:oltre (?:i|gli)?|over|dal|dai|da|sopra (?:i|gli)) ?(\d{1,4})(?: anni)?(?: in (?:poi|su|avanti))?|(\d{1,4}) e (?:oltre|successivi|dopo|piu)|(\d{1,4}) ?\+"), "da"), (re.compile(r"(?:(?:i |le )?nat[ioae] )?(?:nel )?(\d{1,4})(?: anni)?"), "uno"))


def _fascia(x) -> tuple[int, int] | None:
    """«2014-2015», «6-8 anni», «fino a 10», «over 60», «2013 e precedenti». «under 12» a seconda delle gare e' fino a 11: se due fasce si toccano, si tace."""
    t = " ".join(liscio(str(x or "")[:60]).split())
    if m := _TRATTO.fullmatch(t):
        a, b = sorted((int(m[1]), int(m[2])))
        return a, b
    for come, che in _APERTO:
        if m := come.fullmatch(t):
            n = int(next(g for g in m.groups() if g))
            return (0, n) if che == "fino" else (n, 9999) if che == "da" else (n, n)
    return None


_anni = lambda a, b: all(x in (0, 9999) or 1900 <= x <= 2100 for x in (a, b))  # noqa: E731


def _fasce(testa: list[str], righe: list[list[str]]) -> list[dict]:
    """Una tabellina di categorie: [{nome, da, a, di: "anno" o "eta", sesso}]. [] = non lo e'."""
    tt, fuori = [_testa(c) for c in testa], []
    if not 2 <= len(righe) <= 40:
        return []
    da = [i for i, t in enumerate(tt) if t & {"dal", "da", "min", "minima", "minimo", "from", "inizio"} and not t & {"al", "a", "fino"}]
    al = [i for i, t in enumerate(tt) if t & {"al", "a", "max", "massima", "massimo", "fino", "to", "fine"} and i not in da]
    sesso = next((i for i, t in enumerate(tt) if t & _SESSO), None)
    uno = [i for i in range(len(testa)) if all(_fascia(r[i]) for r in righe) and sum(len(set(_fascia(r[i]))) == 2 for r in righe) * 2 >= len(righe)] if not (len(da) == len(al) == 1) else []
    if not (len(da) == len(al) == 1) and len(uno) != 1:
        return []
    nome = next((i for i, t in enumerate(tt) if t & _CATEGORIE - _SESSO - _GARE), next((i for i in range(len(testa)) if i not in (*da, *al, *uno, sesso) and all(re.search(r"[^\W\d_]", r[i]) for r in righe)), None))
    if nome is None or nome in uno:
        return []
    for r in righe:
        if uno:
            a, b = _fascia(r[uno[0]])
            di = "anno" if _anni(a, b) else "eta" if all(x in (0, 9999) or x <= 120 for x in (a, b)) else ""
            a, b = ((a, 1, 1), (b, 12, 31)) if di == "anno" else (a, b)
        elif all(_vuota(r[i]) or re.fullmatch(r"\d{1,3}", r[i].strip()) for i in (da[0], al[0])):
            a, b, di = int(r[da[0]]) if not _vuota(r[da[0]]) else 0, int(r[al[0]]) if not _vuota(r[al[0]]) else 999, "eta"
        else:
            a, b, di = (0, 1, 1) if _vuota(r[da[0]]) else _giorno(r[da[0]]), (9999, 12, 31) if _vuota(r[al[0]]) else _giorno(r[al[0]], True), "anno"
        if not di or a is None or b is None or not r[nome]:
            return []
        fuori.append({"nome": " ".join(r[nome].split()), "da": min(a, b), "a": max(a, b), "di": di, "sesso": _sesso(r[sesso]) if sesso is not None else ""})
    return fuori if len({f["di"] for f in fuori}) == 1 and not _accavallate(fuori) else []


def _accavallate(ff: list[dict]) -> bool:
    return any(x["da"] <= y["a"] and y["da"] <= x["a"] and (not x["sesso"] or not y["sesso"] or x["sesso"] == y["sesso"]) for i, x in enumerate(ff) for y in ff[i + 1:])


_sesso = lambda x: "m" if re.match(r"(?:m$|masch|uomin|uomo|ragazzi$|boys?|male|men)", t := liscio(str(x or "")).strip()) else "f" if re.match(r"(?:f$|femmin|donn|ragazze$|girls?|female|women)", t) else ""  # noqa: E731
_DETTA = re.compile(r"(?:^|(?<=[,;:.\n(]))\s{0,3}(?:e |poi |i |gli |le )?([a-z][a-z' ]{1,30}?(?: [abcd123])?)[ :=(]{1,3}(?:(?:sono |va |vanno )?(?:(?:i |quelli |chi e )?nat[ioae] )?(?:(?:nel|dal|dai|da|del|negli anni|tra il|fra il) )?)(\d{1,4}) ?(?:-|–|/|e il|e nel|e|ai|al|a) ?(\d{1,4})\b")


def _fasce_dette(chiesto) -> list[dict]:
    """«Esordienti A 2014-2015, Esordienti B 2016-2017», scritte nella richiesta."""
    fuori = []
    testo = str(chiesto or "")[:6000]
    for m in _DETTA.finditer(liscio(testo)):
        a, b = sorted((int(m[2]), int(m[3])))
        nome = re.sub(r"\b(?:sono|nati|nate|dal|dai|nel|i|gli|le|categorie?|fasce?)\b", " ", m[1]).strip()
        if not nome or not (1900 <= a <= b <= 2100 or 1 <= a <= b <= 120):
            return []
        anno = a >= 1900
        vero = re.search(re.escape(nome).replace(r"\ ", r"\s{1,3}"), testo, re.IGNORECASE)   # come l'ha scritto lui
        fuori.append({"nome": " ".join((vero[0] if vero else nome).split()), "da": (a, 1, 1) if anno else a, "a": (b, 12, 31) if anno else b, "di": "anno" if anno else "eta", "sesso": ""})
    return fuori if len(fuori) >= 2 and len({f["di"] for f in fuori}) == 1 and not _accavallate(fuori) else []


# ---- la classifica

def _posti(persone: list[dict], salta: bool = True) -> list[tuple[int, dict]]:
    """[(il posto, chi)] dal primo all'ultimo: stesso valore, stesso posto."""
    fuori, diversi = [], 0
    for i, p in enumerate(sorted(persone, key=lambda p: p["ordine"])):
        pari = bool(fuori) and fuori[-1][1]["ordine"] == p["ordine"]
        diversi += not pari
        fuori.append((fuori[-1][0] if pari else i + 1 if salta else diversi, p))
    return fuori


def fai(chiesto, testi: dict) -> dict | None:
    """La classifica di quella tabella. None = non la chiede, o qualcosa non e' chiaro."""
    piano = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    if not _VUOLE.search(piano) or _E_UN_VERBO.search(piano) or _NON_LA_VUOLE.search(piano) or _UNO_IN_PIU.search(piano):
        return None
    tutte = [(str(d), *t) for d, testo in list(testi.items())[-12:] if isinstance(testo, str) and len(testo) <= LETTERE for t in _tabelle(testo, str(d))]
    buone, fasce = [], []
    for d, foglio, testa, righe in tutte:
        if ff := _fasce(testa, righe):
            fasce.append(ff)
        elif not any(_e_posto(c) and sum(bool(r[i]) for r in righe) * 2 > len(righe) for i, c in enumerate(testa)) and (chi := _di_chi(testa, righe)) and (v := _valore(testa, righe, piano, chi)):
            buone.append((d, foglio, testa, righe, chi, v))
    intorno = "\n".join(r for d, t in list(testi.items())[-12:] for r in str(t)[:LETTERE].splitlines()[:3000] if " | " not in r and len(r) < 400)
    if len(buone) != 1 or len(fasce) > 1 or re.search(r"\ba parita d|\bpenali|\babbuon|\bspareggi|\bhandicap|\bcoefficient|\bsecond[oi] in piu\b", liscio(intorno[:20_000])):
        return None
    dove, foglio, testa, righe, chi, (iv, tempi, valori) = buone[0]
    tt = [_testa(c) for c in testa]
    if any(m[0][:4] not in liscio(testa[iv]) and not (m[0].startswith("somm") and "totale" in tt[iv]) for m in _CONTI.finditer(piano)):   # «per media», e la colonna «Media» c'e'
        return None
    if _AL_ROVESCIO.search(f"{piano} ; {liscio(re.split(r'[/]', dove)[-1])} ; {liscio(foglio)} ; {liscio(intorno[:20_000])}") or (_NEI_TEMPI if tempi else _NEI_PUNTI).search(piano) or _un_altra_colonna(piano, tt, righe, {*chi, iv}, iv):
        return None
    if any(t & _ROVINA for t in tt) or _DI_SQUADRA.search(piano) and not tt[chi[0]] & _SQUADRE:
        return None
    nomi = [" ".join(" ".join(r[i] for i in chi).split()) for r in righe]
    if len({frozenset(_parole(n)) for n in nomi if n}) != sum(bool(n) for n in nomi):   # due volte lo stesso: piu' prove da mettere insieme, o due che si chiamano uguale
        return None
    for frase in re.split(r"[.;!?\n]", piano):   # «a Neri toglietegli un secondo», «Conti e' squalificato»: lo sa lui
        if (_TOGLIE.search(frase) or not _UNA_DOMANDA.search(frase) or re.search(r"\bsenza\b|\bpero\b", frase)) and any(n and ({p for p in _parole(n) if len(p) > 2} & set(_parole_lunghe(frase))) for n in nomi):
            return None
    if any(_fuori(r[k], True) for r in righe for k in range(len(r)) if k not in (*chi, iv) and tt[k] and not tt[k] & _NOTE):   # «Certificato: assente», «Medaglia: ritirata»: in gara c'era
        return None
    gruppo = _gruppi(piano, chiesto, testa, righe, fasce[0] if fasce else [], {*chi, iv})
    if gruppo is None:
        return None
    di_chi, ordine_gruppi, come_gruppi = gruppo
    if not come_gruppi and _solo_alcuni(piano, tt, righe, {*chi, iv}):
        return None
    scritti, persone, fuori = _come_si_scrive([r[iv] for r in righe], tempi), [], []
    chieste = m[0] if (m := re.search(r"\bcon (?:il |la |i )?(?:post|nom|cognom)[^.;?!\n]{0,120}", piano)) else ""   # «con posto, nome, squadra e tempo»
    altre = [k for k, t in enumerate(tt) if k not in (*chi, iv) and not t & (_CATEGORIE - _SESSO) and any(len(p) > 3 and re.search(rf"\b{p}\b", chieste) for p in t)]
    for i, r in enumerate(righe):
        if not nomi[i] or re.fullmatch(r"(?:total[ei]|media|somma|record|tempo (?:massimo|limite|medio))(?: .{0,40})?", liscio(nomi[i])):
            if valori[i] is not None and not nomi[i]:
                return None
            continue
        perche = next((r[k] for k in range(len(r)) if k not in (*chi, iv) and _fuori(r[k], True) and (not tt[k] or tt[k] & _NOTE)), "") or (r[iv] if valori[i] is None and not _vuota(r[iv]) else f"senza {testa[iv].lower()}" if valori[i] is None else "")
        p = {"nome": nomi[i], "valore": scritti[i], "ordine": valori[i] if tempi or valori[i] is None else -valori[i], "gruppo": di_chi[i], "parole": frozenset(_parole(nomi[i])), "riga": i, "altre": {testa[k]: r[k] for k in altre}}
        (fuori if perche else persone).append({**p, "perche": perche.lower()} if perche else p)
    if len(persone) < 3:
        return None
    salta = not _IN_FILA.search(piano)
    c = {"dove": dove, "foglio": foglio, "colonna": testa[iv], "chi": " ".join(testa[i] for i in chi), "tempi": tempi, "come": come_gruppi, "salta": salta, "taglia": bool(_TAGLIA.search(piano)), "primi": bool(_PRIMI.search(piano)), "intera": not _UNA_DOMANDA.search(piano), "righe": len(righe),
         "gruppi": {g: _posti([p for p in persone if p["gruppo"] == g], salta) for g in ordine_gruppi}, "tutti": _posti(persone, salta), "fuori": fuori, "senza": [p for p in persone if come_gruppi and not p["gruppo"]]}
    c["gruppi"] = {g: pp for g, pp in c["gruppi"].items() if pp or any(p["gruppo"] == g for p in fuori)}
    return c


def _un_altra_colonna(piano: str, tt: list[set], righe: list[list[str]], usate: set[int], iv: int) -> bool:
    """«La classifica delle presenze», «in base all'eta'»: i posti si danno con un'altra colonna, o non si sa con quale."""
    detta = lambda t, prima="": any(re.search(rf"{prima}\b{re.escape(p[:max(3, len(p) - 1)])}\w{{0,2}}\b", piano) for p in t if len(p) > 2 and p not in ("anno", "numero", "data"))  # noqa: E731
    for k, t in enumerate(tt):
        if k in usate or not t or t & (_CATEGORIE | _SQUADRE) or sum(numero(r[k]) is not None for r in righe if r[k]) * 2 < len(righe):
            continue
        if t & (_NASCITA | _ETA) and _GRUPPI.search(piano):
            continue
        if detta(t) and not detta(tt[iv]) or detta(t, r"\b(?:classific\w|graduatori\w|in base|vince|vinto) (?:\w+ ){0,2}?(?:per|di|dei|delle|degli|a|al|alla|alle|agli|ai|all'|nei|negli) ?(?:numero di )?"):
            return True
    return False


_SOLO_LORO = re.compile(r"\bnat[ioae] (?:nel|dal|prima|dopo|fra|tra|fino|entro)\b|\b(?:under|over|sotto i|sopra i|fino a(?:i|gli)?) ?\d")
_UN_SESSO = re.compile(r"\b(?:donne|femmine|ragazze|bambine|femminile|maschi|uomini|maschile|women|girls|men|boys)\b")


def _solo_alcuni(piano: str, tt: list[set], righe: list[list[str]], usate: set[int]) -> bool:
    """«La classifica delle donne», «dei nati nel 2014», «di quelli di Bari»: i posti si danno solo fra quelli, e qui si darebbero fra tutti."""
    if _SOLO_LORO.search(piano) or any(t & _SESSO for t in tt) and _UN_SESSO.search(piano):
        return True
    for k in range(len(tt)):
        diversi = {" ".join(_parole(r[k])) for r in righe} if k not in usate else set()
        if 2 <= len(diversi) < len(righe) and any(len(x) > 1 and not x.isdigit() and re.search(rf"\b{re.escape(x).replace(chr(92) + ' ', '.{0,2}')}\b", piano) for x in diversi):
            return True
    return False


_parole_lunghe = lambda t: [p for p in _parole_tutte(t) if len(p) > 2]  # noqa: E731
_parole_tutte = lambda t: re.findall(r"[a-z]+", t[:6000])  # noqa: E731


def _gruppi(piano: str, chiesto, testa: list[str], righe: list[list[str]], fasce: list[dict], usate: set[int]) -> tuple[list[str], list[str], str] | None:
    """(il gruppo di ogni riga, i gruppi in ordine, da dove vengono). None = li vuole e non si sa quali, o ci sono e non ha detto niente."""
    tt, nessuno = [_testa(c) for c in testa], ([""] * len(righe), [""], "")
    sesso = next((i for i, t in enumerate(tt) if t & _SESSO), None)
    per_sesso, voluti = bool(_PER_SESSO.search(piano)), bool(_GRUPPI.search(piano))
    if per_sesso and (sesso is None or not all(_sesso(r[sesso]) for r in righe)):
        return None
    fasce = fasce or _fasce_dette(chiesto)
    diversi = lambda i: {liscio(r[i]).strip() for r in righe if r[i]}  # noqa: E731
    adatte = [i for i, t in enumerate(tt) if i not in usate and i != sesso and t & _CATEGORIE - _SESSO and len(diversi(i)) >= 2]
    dette = [i for i, t in enumerate(tt) if i not in usate and i != sesso and any(len(p) > 3 and re.search(rf"\b(?:per|ogni|una per|by|di ogni|per ogni) (?:la |il |l')?{p[:5]}", piano) for p in t)]
    gare = [i for i in adatte if tt[i] & _GARE]
    suoi, ordine, come = None, [], ""
    if fasce and (voluti or not adatte):
        if not voluti:
            return None
        di = fasce[0]["di"]
        quale = [i for i, t in enumerate(tt) if i not in usate and (t & _NASCITA if di == "anno" else t & _ETA) or di == "anno" and t == {"classe"} and all(_giorno(r[i]) for r in righe)]
        if len(quale) != 1 or any(f["sesso"] for f in fasce) and sesso is None:
            return None
        suoi = []
        for r in righe:
            x = r[quale[0]].strip()
            n = _giorno(x) if di == "anno" else int(m[1]) if (m := re.fullmatch(r"(\d{1,3})(?: anni)?(?:\.0)?", x)) else None
            if n is None and x:
                return None
            if di == "anno" and n and re.fullmatch(r"\d{4}(?:\.0)?", x) and any(f["da"][1:] != (1, 1) or f["a"][1:] != (12, 31) for f in fasce):   # le fasce tagliano a meta' l'anno, e di lui c'e' solo l'anno
                return None
            suoi.append(next((f["nome"] for f in fasce if n is not None and f["da"] <= n <= f["a"] and (not f["sesso"] or f["sesso"] == _sesso(r[sesso]))), ""))
        ordine, come = [f["nome"] for f in fasce], f"le categorie dalle fasce, guardando «{testa[quale[0]]}»"
        scritte = [i for i in adatte if tt[i] & {"categoria", "categorie", "cat", "fascia"}]
        if any(r[i] and liscio(r[i]).strip() != liscio(s).strip() for i in scritte for r, s in zip(righe, suoi)) or any(i not in scritte and i in gare for i in adatte):   # nella tabella ce n'e' scritta un'altra
            return None
    elif voluti or per_sesso:
        sole = dette if len(dette) == 1 else [i for i in adatte if i not in gare] if not dette else []
        sole = sole or ([i for i in gare] if not dette else [])
        if len(sole) == 1 and not any(i != sole[0] for i in gare):
            modo: dict[str, str] = {}
            suoi = [modo.setdefault(liscio(r[sole[0]]).strip(), " ".join(r[sole[0]].split())) if r[sole[0]] else "" for r in righe]
            ordine, come = [x for x in dict.fromkeys(suoi) if x], f"i gruppi dalla colonna «{testa[sole[0]]}»"
            ordine = sorted(ordine, key=lambda x: (len(x), x)) if all(re.fullmatch(r"\d{1,4}", x) for x in ordine) else ordine
            if len(ordine) > max(2, len(righe) // 2) or sum(not x for x in suoi) * 4 > len(suoi):
                return None
        elif not per_sesso or adatte:
            return None
    elif adatte:   # c'e' una colonna «Categoria» e lui non ne ha parlato
        return None
    if per_sesso:
        m_f = [{"m": "Maschi", "f": "Femmine"}[_sesso(r[sesso])] for r in righe]
        ordine = [f"{g} {s}".strip() for g in (ordine or [""]) for s in ("Femmine", "Maschi")]
        suoi = [f"{g} {s}".strip() if g or not come else "" for g, s in zip(suoi or [""] * len(righe), m_f)]
        come = f"{come}, divisi per «{testa[sesso]}»" if come else f"divisi per «{testa[sesso]}»"
    return (suoi, ordine, come) if suoi else nessuno


# ---- quello che riceve l'AI

def _scritta(c: dict, quali=None) -> str:
    fuori = []
    for g, pp in c["gruppi"].items():
        if quali is None or g in quali:
            fuori += [f"{g or 'Classifica'}:", *(f"{n} | {p['nome']} | {p['valore']}" for n, p in pp), *(f"senza posto | {p['nome']} | {p['perche']}" for p in c["fuori"] if p["gruppo"] == g)]
    return "\n".join(fuori[:PRONTE * 2])


def _righe(c: dict, g: str, col_gruppo: bool) -> list[dict]:
    """Le righe per il foglio: chi non ha un posto sta in fondo al suo gruppo, con scritto perche'."""
    suo = {"Categoria": g} if col_gruppo else {}
    nome, valore = (c["chi"] if len(c["chi"]) <= 30 else "Nome"), c["colonna"]
    return [{**suo, "Posto": n, nome: p["nome"], **p["altre"], valore: p["valore"]} for n, p in c["gruppi"][g]] + [{**suo, nome: p["nome"], **p["altre"], valore: p["perche"]} for p in c["fuori"] if p["gruppo"] == g]


_UNO_PER_UNO = re.compile(r"\bun (?:foglio|fogli\w|scheda) (?:nuov\w )?(?:diverso |a parte )?(?:per|a) (?:ogni|ciascun\w*|ognuna?|categoria|gruppo|classe)|\bfogli (?:nuovi|separati|diversi)\b|\b(?:ogni|ciascuna) (?:categoria|classe|gruppo|classifica) (?:in|su|nel|con) (?:un |il )(?:suo )?foglio")


def chiamate(c: dict, chiesto, testo) -> list[tuple[str, dict]]:
    """«In un foglio nuovo dello stesso file»: le chiamate gia' scritte. [] = non lo vuole li', o il nome c'e' gia'."""
    if not c["dove"].lower().endswith((".xlsx", ".xlsm")) or not pronti_fogli.vuole_un_foglio(chiesto, c["dove"]) or c["taglia"] or c["primi"] or len(c["tutti"]) + len(c["fuori"]) > PRONTE or c["senza"]:
        return []
    gruppi = list(c["gruppi"])
    if len(gruppi) > 1 and _UNO_PER_UNO.search(liscio(str(chiesto or "")[:6000])):
        fogli = [(re.sub(r"[\[\]:*?/\\]", " ", g)[:31].strip(), _righe(c, g, False)) for g in gruppi[:12]] if len(gruppi) <= 12 else []
    else:
        fogli = [(pronti_fogli.come_si_chiama(chiesto) or ("Classifiche" if len(gruppi) > 1 else "Classifica"), [r for g in gruppi for r in _righe(c, g, len(gruppi) > 1)])]
    ci_sono = {liscio(x) for x in re.findall(r"(?m)^\[Foglio: ([^\]\n]{1,60})\]$", str(testo or "")[:LETTERE])}
    return [] if any(liscio(n) in ci_sono for n, _r in fogli) else [("pc_foglio", {"file": [c["dove"]], "che": "foglio", "foglio": n, "righe": rr}) for n, rr in fogli]


def nota(stato: dict, chiesto, testi: dict) -> str:
    """Sotto alla tabella letta. "" = non serve, o non e' chiara."""
    from . import al_posto_suo   # solo qui: si appoggia a tanti altri
    tutti = {**{str(d): t for d, t in (stato.get("documenti_letti") or {}).items()}, **{str(d): t for d, t in testi.items()}}
    c = fai(chiesto, tutti)
    if not c:
        stato.pop("classifica", None)
        return ""
    gia = stato.get("classifica")
    stato["classifica"] = c
    if gia and _scritta(gia) == _scritta(c) or len(c["tutti"]) > PRONTE:   # cinquecento righe in piu' da leggere: resta il controllo su quello che scrive
        return ""
    regola = f"{'tempi: vince il piu\' piccolo' if c['tempi'] else 'punti: vince il piu\' grande'}; a pari merito lo stesso posto" + (", e quello dopo si salta" if c["salta"] else ", e quello dopo viene subito") + (f"; {c['come']}" if c["come"] else "")
    fuori = (f"\n(Dall'app, non dall'utente) LA CLASSIFICA l'ha fatta un programma da «{c['dove']}», «{c['colonna']}» ({regola}). Scrivila com'e', senza rifarla a occhio:\n{_scritta(c)}")
    if c["senza"]:
        fuori += f"\nNon stanno in nessuna categoria: {', '.join(p['nome'] for p in c['senza'][:20])}. Non metterceli tu: dillo all'utente."
    if c["taglia"]:
        fuori += "\nQui ci sono tutti: se ne vuole solo una parte, tieni quelli e riconta i posti fra loro."
    if c["fuori"]:
        fuori += "\nChi e' senza posto resta in fondo, senza numero, col perche'; nella risposta di' chi sono."
    if re.search(r"\bcolonn|\baccanto\b|\bdi fianco\b|\baffianco\b", liscio(str(chiesto or "")[:6000])):
        fuori += f"\nSe vuole il posto in una colonna della tabella com'e' adesso, riga per riga: {json.dumps(_in_fila(c), ensure_ascii=False)}"
    if pronte := chiamate(c, chiesto, tutti.get(c["dove"])):
        al_posto_suo.promessa(stato, pronte)
        fuori += "\nPer il foglio nuovo la chiamata e' pronta, falla cosi': " + "\n".join(f"{n} con {json.dumps(a, ensure_ascii=False)}" for n, a in pronte)
    return fuori


def _in_fila(c: dict) -> list:
    """Il posto di ogni riga della tabella, nell'ordine in cui sono. "" = senza posto."""
    suoi = {p["riga"]: n for pp in c["gruppi"].values() for n, p in pp}
    return [suoi.get(i, "") for i in range(c["righe"])]


# ---- quello che sta per scrivere

_NUMERO_POSTO = re.compile(r"(\d{1,3}) ?(?:°|º|ª|\^|o|a|\.|\)|esimo|st|nd|rd|th)?")
_IN_ELENCO = re.compile(r"(?:^|(?<=[·;|•,:]))[ \t*_•·>-]{0,8}(?:(\d{1,3}) ?([°ºª^])|(\d{1,3}) ?[.)](?=[ *_]))[*_:. –—-]{0,6}(?=[^\W\d_])")


def _posto_di(x) -> int | None:
    m = _NUMERO_POSTO.fullmatch(liscio(str(x if x is not None else "")).strip(" *_")) or re.fullmatch(r"(\d{1,3})\.0", str(x))
    return int(m[1]) if m else None


def _blocchi(a: dict) -> list[dict]:
    """[{titolo, testa, righe: [{posto, celle, gruppo}]}]: le tabelle e gli elenchi numerati che sta per scrivere, comunque li abbia messi."""
    fuori: list[dict] = []

    def nuovo(titolo, testa=None):
        fuori.append({"titolo": str(titolo or "")[:200], "testa": testa, "righe": []})

    def tabella(titolo, righe):
        nuovo(titolo)
        for r in righe[:2000]:
            r = [str("" if x is None else x)[:200].strip() for x in r]
            piene = [x for x in r if x]
            if len(piene) <= 1:
                if piene or fuori[-1]["righe"]:
                    nuovo(piene[0] if piene else titolo)
                continue
            if any(_e_posto(x) or _testa(x) & (_PERSONE | _TEMPO) and not re.search(r"\d", x) for x in r) and not any(_posto_di(x) is not None for x in r):
                if fuori[-1]["righe"]:
                    nuovo(fuori[-1]["titolo"])
                fuori[-1]["testa"] = r
                continue
            fuori[-1]["righe"].append({"celle": r, "posto": None, "gruppo": ""})

    def testo(titolo, t):
        nuovo(titolo)
        in_tabella: list[list[str]] = []
        for riga in [*str(t)[:200_000].splitlines()[:5000], ""]:
            if riga.count("|") >= 2 and not _IN_ELENCO.search(riga):
                celle = [x.strip(" *_") for x in riga.strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?|", x) for x in celle):
                    in_tabella.append(celle)
                continue
            if in_tabella:
                tabella(fuori[-1]["titolo"], in_tabella)
                in_tabella = []
            voci = [(m.end(), int(m[1] or m[3]), m.start(), bool(m[1])) for m in _IN_ELENCO.finditer(riga[:3000])]
            if voci:
                davanti = riga[:voci[0][2]].strip(" *_:•-–")
                if re.search(r"[^\W\d_]{2}", davanti):   # «Esordienti A: 1° Anna 41,05 · 2° …»
                    nuovo(davanti)
                for k, (da, n, _inizio, sicuro) in enumerate(voci):
                    fuori[-1]["righe"].append({"celle": [riga[da:voci[k + 1][2] if k + 1 < len(voci) else 3000]], "posto": n, "gruppo": "", "sicuro": sicuro})
            elif riga.strip():
                if fuori[-1]["righe"] or len(riga) < 120:
                    nuovo(riga.strip(" #*_:"))

    def gira(x, titolo="", quanto=0):
        if quanto > 6 or not x:
            return
        if isinstance(x, str):
            if x[:1] in "[{":
                try:
                    return gira(json.loads(x), titolo, quanto + 1)
                except (ValueError, RecursionError):
                    pass
            testo(titolo, x)
        elif isinstance(x, dict):
            suo = next((str(x[k]) for k in ("titolo", "nome", "foglio") if isinstance(x.get(k), str) and x[k]), "") or titolo
            testa = x.get("intestazioni") or x.get("colonne")
            if isinstance(testa, list) and isinstance(x.get("righe"), list):
                righe = [list(r.values()) if isinstance(r, dict) else r for r in x["righe"] if isinstance(r, (list, dict))]
                tabella(suo, [testa, *righe])
                return
            for k, v in x.items():
                if k not in ("titolo", "nome", "foglio", "formato", "file", "cartella", "spiegazione", "in", "pc", "che", "azione"):
                    gira(v, suo, quanto + 1)
        elif isinstance(x, list):
            if all(isinstance(r, dict) for r in x) and not any(isinstance(v, (list, dict)) for r in x for v in r.values()) and any(len(r) >= 2 for r in x) and not any({"titolo", "testo"} <= set(r) for r in x):
                testa = list(dict.fromkeys(k for r in x for k in r))
                tabella(titolo, [testa, *([r.get(k) for k in testa] for r in x)])
            elif all(isinstance(r, list) for r in x):
                tabella(titolo, x)
            elif all(isinstance(r, (str, int, float)) for r in x):
                testo(titolo, "\n".join(map(str, x)))
            else:
                for r in x:
                    gira(r, titolo, quanto + 1)

    gira({k: v for k, v in a.items() if k in ("foglio", "titolo", "nome", "righe", "testo", "sezioni", "tabella", "tabelle", "fogli", "punti", "contenuto", "intestazioni", "colonne")})
    for b in fuori:
        testa = b["testa"] or []
        ip, ig = next((i for i, x in enumerate(testa) if _e_posto(x)), None), next((i for i, x in enumerate(testa) if _testa(x) & _CATEGORIE - _GARE - _SESSO), None)
        for r in b["righe"]:
            r["posto"] = _posto_di(r["celle"][ip]) if ip is not None and ip < len(r["celle"]) else r["posto"]
            r["gruppo"] = r["celle"][ig] if ig is not None and ig < len(r["celle"]) else ""
    return [b for b in fuori if b["righe"]]


def _che_gruppo(c: dict, detto) -> str | None:
    """Il gruppo di cui parla un titolo o una casella. None = nessuno, o due."""
    pp = _parole(detto)
    unito = f" {' '.join(pp)} "
    sue = [g for g in c["gruppi"] if g and f" {' '.join(_parole(g))} " in unito]
    sue = [g for g in sue if not any(g != x and set(_parole(g)) < set(_parole(x)) for x in sue)]
    return sue[0] if len(sue) == 1 else None


_UN_ALTRA = re.compile(r"\b(?:scors\w|vecchi\w|precedent\w|sbagliat\w|last year|previous)\b")
_DI_ALCUNI = re.compile(r"\b(?:nat[ioae]|donne|femmin\w+|ragazze|bambine|maschi\w*|uomini|under|over|sotto|sopra|fino|class[ei]|squadr\w|women|men|girls|boys|(?:19|20)\d\d)\b")


def _storte(c: dict, blocchi: list[dict]) -> tuple[list[str], set[str]]:
    """(le righe sbagliate, a parole; i gruppi da riguardare)."""
    tutte, male, dove = [p for _n, p in c["tutti"]] + c["fuori"], [], set()
    fuori = {p["nome"] for p in c["fuori"]}
    nei_gruppi = {p["nome"]: (g, n) for g, pp in c["gruppi"].items() for n, p in pp}
    for b in blocchi:
        del_titolo, visti, citati = _che_gruppo(c, b["titolo"]), [], set()
        di_classifica = bool(re.search(r"classific|graduatori|podio|ranking", liscio(b["titolo"])))
        for r in b["righe"][:RIGHE]:
            parole = set(_parole(" ".join(r["celle"])))
            sue = [p for p in tutte if p["parole"] and p["parole"] <= parole]
            sue = [p for p in sue if not any(p["parole"] < q["parole"] for q in sue)]
            citati |= {p["nome"] for p in sue}
            if len(sue) == 1 and (b["testa"] or di_classifica or del_titolo or r.get("sicuro") or sue[0]["valore"] and sue[0]["valore"] in r["celle"][0]):   # «1. Anna: chiamarla per i regionali» non e' un posto
                visti.append((r, sue[0], _che_gruppo(c, r["gruppo"]) or del_titolo))
        coi_posti = sum(r["posto"] is not None for r, _p, _g in visti)
        if len(visti) < 2 or all(p["nome"] in fuori for _r, p, _g in visti) or not coi_posti and not (b["testa"] and (di_classifica or del_titolo or any(_e_posto(x) for x in b["testa"]))):
            continue
        if not del_titolo and (_UN_ALTRA.search(titolo := liscio(b["titolo"])) or _DI_ALCUNI.search(titolo) and [r["posto"] for r, p, _g in visti if p["nome"] not in fuori] == [dict((p["nome"], n) for n, p in _posti([p for _r, p, _g in visti if p["nome"] not in fuori], c["salta"]))[p["nome"]] for _r, p, _g in visti if p["nome"] not in fuori]):
            continue   # «L'anno scorso», o «Femminile: 1° Ada, 2° Viola»: un'altra classifica, coi posti contati fra loro
        veri = {p["gruppo"] for _r, p, _g in visti}
        soli = next(iter(veri)) if len(veri) == 1 and next(iter(veri)) in c["gruppi"] else None
        for g in dict.fromkeys(x[2] for x in visti):
            suoi, quale = [(r, p) for r, p, x in visti if x == g], g if g is not None else soli
            attesi = {p["nome"]: n for n, p in (c["gruppi"][quale] if quale is not None else c["tutti"])}
            if c["taglia"]:
                attesi = {p["nome"]: n for n, p in _posti([p for _r, p in suoi if p["nome"] not in fuori and (quale is None or p["gruppo"] == quale)], c["salta"])}
            del_gruppo = len(male)
            for r, p in suoi:
                if quale is not None and p["gruppo"] != quale:
                    male.append(f"{p['nome']} sta in «{p['gruppo']}», non in «{quale}»" if p["gruppo"] else f"{p['nome']} non sta in nessuna categoria")
                    dove |= {p["gruppo"], quale}
                elif p["nome"] in fuori and r["posto"] is not None:
                    male.append(f"{p['nome']} non ha un posto: {next(x['perche'] for x in c['fuori'] if x['nome'] == p['nome'])}")
                elif r["posto"] is not None and (giusto := attesi.get(p["nome"])) is not None and giusto != r["posto"]:
                    male.append(f"{p['nome']} ({p['valore']}) e' {giusto}°, non {r['posto']}°")
            in_gara = [attesi[p["nome"]] for _r, p in suoi if p["nome"] in attesi]
            if len(male) == del_gruppo and in_gara != sorted(in_gara) and in_gara != sorted(in_gara, reverse=True):
                male.append(f"{'in «' + quale + '» ' if quale else ''}le righe non vanno dal primo all'ultimo")
            if coi_posti and in_gara and not c["taglia"] and len(visti) == len(b["righe"]):
                male += [f"manca {x}, che e' {n}°" for x, n in attesi.items() if x not in citati and n <= max(in_gara)]
            if len(male) > del_gruppo:
                dove |= {quale} if quale is not None else set(c["gruppi"])
                dove |= {nei_gruppi[p["nome"]][0] for _r, p in suoi if p["nome"] in nei_gruppi and quale is None}
    return list(dict.fromkeys(male)), dove


def _da_sola(stato: dict, blocchi: list[dict]) -> str:
    """Una colonna «Posto» 1, 2, 3, e accanto tempi o punti che non sono in ordine: senza sapere da dove vengono."""
    for b in blocchi:
        testa = b["testa"] or []
        if not any(_e_posto(x) for x in testa) or _A_TAVOLA.search(liscio(" ; ".join([b["titolo"], *testa]))) or any(_testa(x) & _ROVINA for x in testa):
            continue
        if not re.search(r"classific|graduatori|podio|ranking", liscio(b["titolo"])) and not any(_testa(x) & (_PERSONE | _SQUADRE) and not _testa(x) & _COSE for x in testa) or re.search(r"\b(?:partenz\w|chiamat\w|attesa|scalett\w|apparizion\w|convocat\w)\b", liscio(b["titolo"])):
            continue   # la scaletta di un concerto, le tappe di un viaggio: quei posti li ha scelti qualcuno
        colonne = [i for i, x in enumerate(testa) if not _e_posto(x) and not _testa(x) & _NO_VALORE and _testa(x) & (_TEMPO | _PUNTI)]
        gruppi: dict[str, list] = {}
        for r in b["righe"]:
            gruppi.setdefault(liscio(r["gruppo"]).strip(), []).append(r)
        for g, righe in gruppi.items():
            righe = [r for r in righe if r["posto"] is not None and len(r["celle"]) == len(testa)]
            posti = [r["posto"] for r in righe]
            if len(righe) < 3 or not colonne or sorted(posti)[0] != 1 or max(posti) > len(righe) or max(Counter(posti).values()) > max(2, len(posti) // 2):
                continue
            righe.sort(key=lambda r: r["posto"])
            storte = []
            for i in colonne:
                celle = [r["celle"][i] for r in righe]
                vv = _tempi(celle) if _testa(testa[i]) & _TEMPO else _punti(celle)
                if not vv or None in vv:
                    storte = []
                    break
                su, giu = [k for k in range(1, len(vv)) if vv[k] < vv[k - 1]], [k for k in range(1, len(vv)) if vv[k] > vv[k - 1]]
                if not su or not giu:   # una delle colonne e' in ordine: e' quella che conta
                    storte = []
                    break
                storte.append((testa[i], min((su, giu) if _testa(testa[i]) & _TEMPO else (giu, su), key=len)[0]))
            if storte:
                if any(_e_posto(x) for t in (stato.get("documenti_letti") or {}).values() for _f, teste, _r in _tabelle(t, "") for x in teste):   # i posti erano gia' scritti in un documento
                    return ""
                nome, k = storte[0]
                detto = lambda r: " | ".join(x for x in r["celle"] if x)[:120]  # noqa: E731
                return f"{'in «' + b['titolo'] + '» ' if b['titolo'] else ''}{'(' + righe[0]['gruppo'] + ') ' if g else ''}i posti non vanno d'accordo con «{nome}»: «{detto(righe[k - 1])}» sta davanti a «{detto(righe[k])}»"
    return ""


def _ferma(stato: dict, a: dict, davanti: str) -> str:
    """Il rifiuto: una volta per la stessa chiamata, due per lo stesso foglio, cinque in tutto (le classifiche possono essere tante, una per foglio)."""
    if not isinstance(a, dict):
        return ""
    c, dette = stato.get("classifica"), stato.setdefault("classifica_dette", [])
    suo = liscio(str(a.get("foglio") or a.get("nome") or a.get("in") or ""))[:80]
    if len(dette) >= 5 or sum(x[0] == suo for x in dette) >= 2:
        return ""
    male, dove, da_sola = [], set(), ""
    if c and a.get("che") == "colonna" and _e_posto(a.get("nome_colonna")) and isinstance(a.get("valori"), list) and len(a["valori"]) == c["righe"]:
        if any(_posto_di(x) != (n or None) for x, n in zip(a["valori"], _in_fila(c))):
            male = [f"i posti riga per riga sono {json.dumps(_in_fila(c), ensure_ascii=False)}"]
    elif blocchi := _blocchi(a):
        if c:
            male, dove = _storte(c, blocchi)
        else:
            da_sola = _da_sola(stato, blocchi)
    firma = json.dumps({k: v for k, v in a.items() if k != "spiegazione"}, ensure_ascii=False, sort_keys=True, default=str)[:20_000]
    if not (male or da_sola) or any(x[1] == firma for x in dette):
        return ""
    dette.append((suo, firma))
    if da_sola:
        return f"{davanti}: {da_sola}. Rimetti in fila le righe guardando quei valori, e rifai la chiamata. Se l'ordine giusto e' questo per un altro motivo, rimandala uguale."
    return (f"{davanti}: la classifica l'ha fatta un programma, e qui ci sono righe diverse: {'; '.join(male[:10])}." + (f" Quella giusta, da ricopiare com'e':\n{_scritta(c, dove or None)}\n" if a.get("che") != "colonna" else " ") + "Rifai la stessa chiamata con queste.")


def fermo(stato: dict, a: dict) -> str:
    """Prima di scrivere nel foglio di calcolo."""
    return _ferma(stato, a, "NON SCRITTO ANCORA") if a.get("che") in ("foglio", "aggiungi", "compila", "colonna") and (a.get("righe") or a.get("valori")) else ""


def passa(stato: dict, a: dict) -> tuple[dict, str, str]:
    """Prima di fare un documento, o un foglio da zero."""
    return a, "", _ferma(stato, a, "NON CREATO ANCORA")


def manca(stato: dict, risposta) -> str:
    """La risposta da' posti diversi, o non dice chi e' rimasto senza. Una volta sola."""
    c = stato.get("classifica")
    if not c or stato.get("classifica_detta") or not isinstance(risposta, str) or not risposta.strip():
        return ""
    male, dove = _storte(c, _blocchi({"testo": risposta[:60_000]}))
    if male:
        stato["classifica_detta"] = True
        return f"nella risposta la classifica e' diversa da quella fatta dal programma: {'; '.join(male[:10])}. Quella giusta:\n{_scritta(c, dove or None)}\nRidai la risposta per intero con questa"
    dette = set(_parole_tutte(liscio(risposta[:60_000])))
    zitti = [p for p in c["fuori"] if not {x for x in p["parole"] if len(x) > 2} <= dette]
    if zitti and c["intera"] and not c["taglia"] and not c["primi"] and len(c["fuori"]) <= 12 and not re.search(r"\b(?:ritirat|squalificat|assent|senza (?:temp|punt|post)|non (?:hanno|ha) (?:finit|un))\w*", liscio(risposta[:60_000])):
        stato["classifica_detta"] = True
        return f"non dici chi e' rimasto senza posto: {', '.join(p['nome'] + ' (' + p['perche'] + ')' for p in c['fuori'])}. Ridai la risposta per intero, con una riga che lo dice"
    return ""
