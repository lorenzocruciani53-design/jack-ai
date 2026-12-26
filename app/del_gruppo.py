"""Di tutte le schede lette in fila, quali sono quelle che ha chiesto lui (25/12/2026).

«Fammi un file coi rifugi della Val Serena: quanto costa la mezza pensione a inizio luglio, e quelli chiusi lasciali fuori». Provando Jack con un'AI vera: tredici schede lette bene, e nel file il prezzo di
giugno al posto di quello di luglio, un rifugio della Val Bruna, uno della Val Serenella, e uno della Val Serena mancava. Sono confronti, non ragionamenti: li fa il codice.
- con_le_colonne(): «Mezza pensione | 55 € | 63 €» diventa «55 € (Bassa stagione) | 63 € (Alta stagione)»: l'intestazione e' uguale in tutte le schede, e tolta da li' non si sapeva piu' di che cosa erano i numeri;
- aggiungi(): sotto alle schede si dice quali parlano di quel nome («Val Serena», che non e' «Val Serenella»), quali sono aperte nel periodo che ha detto, e quale colonna vale in quel periodo;
- nel_file(), nella_risposta(): nell'elenco c'e' uno che non e' del gruppo, o ne manca uno.

Quello che non si capisce non si dice. Solo regole, niente AI."""
from __future__ import annotations

import re
import unicodedata

from . import di_chi_e, quando_detto
from .quale_riga import liscio

_NOMI_MESI = tuple(frozenset(x.split()) for x in (
    "gennaio january januar janvier enero janeiro", "febbraio february februar fevrier febrero fevereiro", "marzo march marz mars", "aprile april avril abril", "maggio may mai mayo maio",
    "giugno june juni juin junio junho", "luglio july juli juillet julio julho", "agosto august aout", "settembre september septembre septiembre setembro", "ottobre october oktober octobre octubre outubro",
    "novembre november noviembre novembro", "dicembre december dezember decembre diciembre dezembro"))
_MESE = {p: n for n, pp in enumerate(_NOMI_MESI, 1) for p in pp}
# Sono anche altre parole («you may», «non lo dico mai»): valgono solo coi segnali della loro lingua. «Marco» non c'e': e' un nome, e «março» si riconosce dalla cediglia.
_DUBBI = {"may": r"(?:in|of|early|late|mid|during|from|until|by)[ -]", "march": r"(?:in|of|early|late|mid|during|from|until|by)[ -]", "mars": r"(?:en|debut|fin|mi|de|du|au|jusqu'en)[ -]",
          "mai": r"(?:(?:im|anfang|mitte|ende|ab|bis|von|seit|en|debut|em|de|ate) |(?:mi|fin)-|fin )"}
_MESE_SICURO = re.compile(r"\b(?:in|im|en|em|early|late|mid|during|since|until|anfang|mitte|ende|debut|inizio|fine|meta|primi di|ultimi di|mese di|mesi di|month of|mois de|mes de|principios de"
                          r"|finales de|inicio de|fim de|entro|durante)[ -]$")
_ANCHE_NOMI = frozenset("april june august avril abril julio may march".split())   # April, June, Julio: con la maiuscola e senza «in» sono persone
_TITOLO = re.compile(r"\b(?:sig|signor[ae]?|signorina|dott|dottor|dottoressa|avv|avvocato|ing|prof|professor\w*|geom|mr|mrs|ms|miss|herrn?|frau|monsieur|madame|senora?|don|donna|zi[oa]|nonn[oa]"
                     r"|famiglia|ditta|studio|family|familie)\.? ?$")
_PAROLINE = frozenset("""a ad in per entro da dal di del nel tra fra dopo prima verso fino durante inizio fine meta tutto ogni quando se e ed o ma anche solo quanto quale quali
    cosa i il lo la le gli the for from early late mid during since until by to and or im ab bis anfang mitte ende en debut fin au em de les los pour para por""".split())
_PEZZO_DEL_MESE = (("inizio primi early beginning anfang debut principios principio inicio comeco".split(), 1, 10), ("meta mid middle mitte milieu mediados meados".split(), 10, 20), ("fine late ende fin finales final fim ultimi".split(), 20, 31))
_ALTRI = re.compile(r"\b(?:tutti gli altri|gli altri mesi|altri mesi|resto dell'anno|altri periodi|(?:all )?other months|rest of the year|ubrige\w*|restliche\w*|autres mois|reste de l'annee|(?:los )?demas meses|resto del ano|(?:os )?(?:outros|demais) meses|resto do ano)\b")
_SEMPRE = re.compile(r"\b(?:tutto l'anno|sempre apert\w+|all year(?: round)?|year[- ]round|ganzjahrig|das ganze jahr|toute l'annee|todo el ano|(?:o )?ano todo|todo o ano)\b")
_CHIUSO = re.compile(r"\b(?:chius[oaie]|non apre|closed|geschlossen|ferme|cerrado|fechado)\b")
_APERTURA = re.compile(r"^(?:periodo di |periodi di |date di |opening |stagione di )?(?:apertura|aperture|apert[oaie]|open(?![ -]?air)|opening|season|geoffnet|offnungszeit\w*|saison|ouvert\w*"
                       r"|abiert[oa]s?|abert[oa]s?|abertura|temporada|stagione)\b")
_CHIUSURA = re.compile(r"^(?:periodo di )?(?:chiusura|chiusure|closing|closure|schliesszeit\w*|fermeture|cierre|encerramento)\b")
# La piscina, la sauna, la reception: aprono e chiudono per conto loro, e il rifugio resta aperto.
_ALTRA_COSA = re.compile(r"\b(?:piscin\w*|sauna|spa|benessere|reception|ristorant\w*|cucina|bar|"
                         r"deposit\w*|parchegg\w*|garage|impiant\w*|seggiovi\w*|funivi\w*|uffici\w*|segreteria|negozi\w*|"
                         r"spiaggia|palestra|campo|sentier\w*|strad\w*|pool|restaurant|kitchen|desk|office|parking|road|trail|schwimmbad|kuche|piscine|cuisine|cocina|cozinha)\b")
_CHIUSO_LUI = re.compile(r"^(?:(?:attenzione|avviso|nota|importante|notice|attention|achtung)\W{1,3})?(?:(?:il |la |lo |l'|the |das |die |der |le |el |o )?(?P<chi>[a-z][a-z' ]{1,60}?)\s(?:e'?|is|resta"
                         r"|rimane|sara|rimarra|ist|bleibt|est|esta|restera)\s)?"
                         r"(?:(?:attualmente|temporaneamente|momentaneamente|currently|temporarily|derzeit|vorubergehend|actuellement|temporairement|actualmente|temporalmente"
                         r"|atualmente)\s)?(?P<da>chius[oaie]|non apre|closed|geschlossen|ferme|cerrado|fechado)\b")
_UN_POSTO = re.compile(r"(?:rifugio|struttura|hotel|albergo|agriturismo|campeggio|locanda|pensione|b&b|malga|baita|bivacco|ostello|residence|casa|museo|locale|hut|hostel|campsite|hutte|haus|refuge"
                       r"|auberge|refugio|albergue|pousada)")
_CHIUSO_E_BASTA = re.compile(r"\W*(?:chius[oaie]|non apre|closed|geschlossen|ferme|cerrado|fechado)(?:\s(?:per|for|wegen|pour|por|para)\s(?:lavori|ristrutturazione|restauro|manutenzione|renovation"
                             r"|works?|maintenance|umbau|renovierung|travaux|obras|reformas?)"
                             r"|\s(?:definitivamente|temporaneamente|permanently|temporarily|dauerhaft|definitivement|quest'anno|this year|dieses jahr|cette annee|este ano)){0,2}\W*")
_VUOLE_APERTI = re.compile(r"\b(?:apert[oaie]|chius[oaie]|aprono|open|closed|geoffnet|geschlossen|ouvert\w*|ferme\w*|abiert\w+|cerrad\w+|abert\w+|fechad\w+)\b")
_NOME_PROPRIO = re.compile(r"(?<![\w.@/-])[A-ZÀ-Þ][\w'’-]{1,24}(?:\s(?:(?:di|del|della|dei|degli|delle|dello|dell['’]|da|d['’]|of|the|von|der|du|des|de|la|le|el|do|dos)\s?){0,2}[A-ZÀ-Þ0-9][\w'’-]{0,24}){0,4}(?![\w@]|\.\w)")
_NON_UN_GRUPPO = frozenset("pdf excel word paint windows mac linux whatsapp gmail documenti documents download downloads scaricati immagini pictures desktop scrivania chrome edge firefox google jack internet wifi euro iva".split())
_A_CHI = re.compile(r"\b(?:mand|invi|scriv|prepar|inoltr|chied|spedi|rispond|send|write|tell|ask|forward|schick|envi|escrib|escrev)\w{0,8}\s(?:[\w']{1,12}\s){0,2}(?:a|ad|al|alla|to|an"
                    r"|para)\s(?:signora?\s)?$")   # «manda a Marco l'elenco»: non e' una zona
_PIU_STRETTO = re.compile(r"\b(?:sopra|sotto|oltre|almeno|meno di|piu di|al massimo|massimo|under|over|above|below|at least|less than|more than|unter|uber|mindestens|moins de|plus de|menos de|mas de"
                          r"|mais de) (?:i |le |gli |the |di )?\d")
_ALCUNI = re.compile(r"\b(?:i|gli|le|coi|dei|delle|the|die|les|los|las|os|as|\d{1,2}|due|tre|quattro|cinque|two|three|four|five|zwei|drei|deux|trois|dos|tres) (?:[a-z]{2,14} ){0,2}(?:piu|meno|migliori"
                     r"|prim[ie](?! (?:di|del|giorn|settiman|[a-z]+ (?:giorn|settiman)))|cheapest|best|top|nearest|"
                     r"gunstigsten|besten|moins|plus|meilleurs?|mejores|mas|melhores|mais)\b|\b(?:qualche|un paio|top \d|alcun[ie]|a few|some of|ein paar|quelques"
                     r"|algun[oa]s)\b")   # «i due rifugi piu' economici»: gli altri non mancano
_UNO_SOLO = re.compile(r"\b(?:quale|qual e|il piu|la piu|quello che costa meno|which|cheapest|the best|welche[rs]?|lequel|laquelle|cual|qual)\b")


# ---- le colonne

def _celle(r: str) -> list[str]:
    return [c.strip() for c in r.strip().strip("|").split("|")]


def _testata(r: str) -> list[str] | None:
    c = _celle(r) if "|" in r else []
    return c if len(c) >= 2 and all(c) and not any(re.search(r"\d+[.,]\d|[€$£]|\d{3}", x) for x in c) and all(len(x) <= 60 for x in c) else None


def con_le_colonne(righe: list[str], usate: set | None = None) -> list[str]:
    """Ogni valore col nome della sua colonna accanto, nelle tabelle con almeno due colonne di numeri. «usate»: ci si mettono i nomi delle colonne."""
    fuori, testa = [], None
    for r in righe:
        if "|" not in r:
            fuori.append(r)
            continue
        c = _celle(r)
        nomi = testa if testa and len(testa) == len(c) - 1 else testa[1:] if testa and len(testa) == len(c) else None
        if nomi and len(nomi) >= 2 and sum(bool(re.search(r"\d", x)) for x in c[1:]) >= 2:
            if usate is not None:
                usate.update(nomi)
            fuori.append(" | ".join([c[0], *(f"{x} ({n})" if x and n and liscio(n) not in liscio(x) else x for x, n in zip(c[1:], nomi))]))
            continue
        testa = _testata(r)
        fuori.append(r)
    return fuori


# ---- quando

def _come_scritto(testo) -> str:
    """Il testo com'e', un carattere per lettera: cosi' le posizioni sono le stesse di «liscio». «Março» diventa «marzo»: senza la cediglia sarebbe Marco."""
    return re.sub(r"\b([Mm])ar[çÇ]o\b", r"\1arzo", unicodedata.normalize("NFC", str(testo or "")).replace("’", "'"))


def _un_nome(g: str, t: str, a: int, b: int) -> bool:
    """Quel mese e' il nome di qualcuno? «Maggio Paola», «Agosto Verdolini», «il signor Marzo», «scrivi a April». «A Maggio», «im Juli», «per Luglio» restano mesi."""
    prima, dopo = t[max(0, a - 24):a], g[b:b + 30]
    if _TITOLO.search(prima):
        return True
    if not g[a].isupper() or _MESE_SICURO.search(prima) or re.search(r"\d(?:°|º|\.|st|nd|rd|th)? ?(?:di |de |of )?$", prima) or re.match(r" \d", dopo):
        return False
    if t[a:b] in _ANCHE_NOMI and not (re.match(r" ?(?:-|–|/|to|and|or|bis|und|a|e|y) ?(?:" + "|".join(_MESE) + r")\b", t[b:b + 24]) or re.search(r"\b(?:" + "|".join(_MESE) + r") ?(?:-|–|/|to|and|or"
            r"|bis|und|a|e|y) ?$", prima)):
        return True
    vicino = re.match(r" ([A-ZÀ-Þ][\w'-]+)", dopo)
    accanto = re.search(r"(?<![\w'])([A-ZÀ-Þ][\w'-]+) $", g[max(0, a - 24):a])
    return any(m and liscio(m[1]) not in _PAROLINE and liscio(m[1]) not in _MESE for m in (vicino, accanto))


def _mesi_in(testo) -> list[tuple[int, int]]:
    """I mesi detti dall'utente, col punto dove stanno. Un mese che e' il nome di qualcuno non conta (25/12/2026: «prepara a Marco un elenco dei rifugi aperti» cercava quelli aperti a marzo)."""
    g = _come_scritto(testo)
    t = liscio(g)
    if len(g) != len(t):
        g = t
    return [(n, m.start()) for m in re.finditer(r"[^\W\d_]{3,}", t) if (n := _MESE.get(m[0])) and not _un_nome(g, t, m.start(), m.end())
            and (m[0] not in _DUBBI or re.search(rf"\b{_DUBBI[m[0]]}$|\d\s?$", t[max(0, m.start() - 16):m.start()]) or re.match(r"\s?\d", t[m.end():m.end() + 2]))]


def periodo(chiesto) -> tuple[tuple[int, int], tuple[int, int], str] | None:
    """(dal, al, com'e' detto): «a inizio luglio» e' dal primo al dieci luglio. None = non l'ha detto, o ne ha detti piu' d'uno e non si sa quale vale."""
    t = liscio(_come_scritto(str(chiesto or "")[:6000]))
    date = list(quando_detto.giorni(str(chiesto or "")[:6000]).items())
    if 1 <= len(date) <= 2:
        g = sorted(d for d, _ in date)
        return (g[0], g[-1], " - ".join(v for _d, v in date)) if g[-1][0] - g[0][0] <= 6 else None
    mesi = _mesi_in(str(chiesto or "")[:6000])
    if date or not mesi or len({n for n, _ in mesi}) != 1:
        return None
    n, dove = mesi[0]
    prima = re.findall(r"[a-z]+", t[max(0, dove - 24):dove])[-3:]
    parola = next((p for p, *_ in [(pp, a, b) for pp, a, b in _PEZZO_DEL_MESE] if set(p) & set(prima)), None)
    a, b = next(((a, b) for pp, a, b in _PEZZO_DEL_MESE if pp is parola), (1, 31))
    fine = re.match(r"[a-z]+", t[dove:])
    return (n, a), (n, b), " ".join(x for x in (next((x for x in prima if parola and x in parola), ""), fine[0] if fine else "") if x)


# Un punto dell'anno: «20 giugno», «June 20», «20/06», «dal 10 al 20 agosto», «fine giugno», «settembre», «Pasqua».
_M = "|".join(sorted({*_MESE, "marco"}, key=len, reverse=True))
_FETTE = {p: (a, b) for pp, a, b in _PEZZO_DEL_MESE for p in pp for a, b in [(1, 10) if a == 1 else (11, 20) if a == 10 else (21, 31)]} | {"mi": (11, 20)}
_FESTE = {**dict.fromkeys("pasqua easter ostern paques pascua pascoa".split(), ((3, 22), (4, 25))), **dict.fromkeys("natale christmas weihnachten noel navidad natal".split(), ((12, 24), (12, 26))),
          "epifania": ((1, 6), (1, 6)),
          "ferragosto": ((8, 15), (8, 15)), "immacolata": ((12, 8), (12, 8)), "ognissanti": ((11, 1), (11, 1)), "pentecoste": ((5, 10), (6, 13))}
_PUNTO = re.compile(rf"\b(?:(?P<g1>\d{{1,2}})[°º]?\s?(?:al|a|-|–|to|bis|au)\s?(?P<g2>\d{{1,2}})[°º.]?\s(?:di |de |of )?(?P<m1>{_M})"
                    rf"|(?P<g3>\d{{1,2}}|primo|first|ersten?|premier|primero)(?:°|º|\.|st|nd|rd|th|er)?\s(?:di |de |of )?(?P<m2>{_M})"
                    rf"|(?P<m3>{_M})\s(?P<g4>\d{{1,2}})(?:st|nd|rd|th)?(?![\d/.:])"
                    rf"|(?P<g5>\d{{1,2}})[/-](?P<m4>[01]\d)(?:[/-](?:20)?\d\d)?(?![\d/:.])|(?P<g6>\d{{1,2}})\.(?P<m5>\d{{1,2}})\.(?:(?:20)?\d\d)?(?!\d)"
                    rf"|(?:(?P<fetta>{'|'.join(_FETTE)})(?:\s(?:giorni |settimana |days |week )?(?:di|de|of|del mese di)\s|[ -]))?(?P<m6>{_M})|(?P<festa>{'|'.join(_FESTE)}))\b")
_FINO = re.compile(r"\s?(?:(?:fino|sino) (?:a|al|all'|alla|ai|agli|ad)|a|al|all'|allo|alla|ai|agli|ad|to|until|till|through|bis(?: zum| zu)?|au|aux|jusqu'(?:a|au|aux|en)|hasta(?: el)?|ate(?: o| a)?|ao"
                   r"|aos|[-–—])\s?(?:il |l'|the |den |el |le )?")
_FRA = re.compile(r"\b(?:tra|fra|between|zwischen|entre)\s(?:il |the |dem |le |el |o )?$")
_SENZA_FINE = re.compile(r"\b(?:da|dal|dall'|dalla|dai|dagli|from|since|ab|von|vom|seit|de|du|des|depuis|desde|desde el|(?:fino|sino) a\w{0,3}|until|till|bis|bis zum|hasta|hasta el|ate|ate o"
                         r"|jusqu'\w+)\s?(?:il |the |el )?$")
_GIORNO = (r"(?:luned\w*|marted\w*|mercoled\w*|gioved\w*|venerd\w*|sabat[oi]|domenic\w*|"
           r"(?:mon|tues|wednes|thurs|fri|satur|sun)days?|montags?|dienstags?|mittwochs?|donnerstags?|freitags?|samstags?|sonntags?|"
           r"lundis?|mardis?|mercredis?|jeudis?|vendredis?|samedis?|dimanches?|lunes|martes|miercoles|jueves|viernes|sabados?|domingos?)")
# Le parole che non cambiano il periodo. Se ne resta una che non e' qui («prossima», «soci», «estate»), quel testo non e' capito e «chiuso» non si dice.
_SETTIMANALE = re.compile(rf"\b(?:chius\w+|closed|geschlossen|ferme|cerrado|fechado|riposo)\s(?:il |la |di |on |am |le |el |tutti i |ogni )?(?:settimanale )?{_GIORNO}(?:\s(?:e|and|und|et|y)\s(?:il "
                          rf"|la )?{_GIORNO})?(?:\s(?:sera|mattina|pomeriggio))?\b")
_INNOCUE = re.compile(r"\b(?:dalle|alle|ore|h|orario|von|bis|um)?\s?\d{1,2}[:.h]\d\d\b|\bdalle (?:ore )?\d{1,2} alle (?:ore )?\d{1,2}\b"
                      r"|\bh ?24\b|\b24 ?/ ?24\b|\b24 ore su 24\b|\b7 ?/ ?7\b|\b7 giorni su 7\b|\b(?:meteo|tempo|neve|weather) (?:permettendo|permitting)\b"
                      r"|\b(?:tutti i|ogni|tutto il) giorn[oi]\b|\b(?:daily|every day|taglich|tous les jours|todos los dias|todos os dias)\b"
                      r"|\b(?:apert\w*|apre|aprono|apriamo|siamo|open\w*|season|geoffnet|offnungszeit\w*|saison|ouvert\w*|abiert\w*|abert\w*|"
                      r"temporada|stagion\w*|estiv[ao]|invernal[ei]|period[oi]|dat[ae]|rifugio|struttura|hotel|albergo|campeggio|compres[oiae]|inclus[oiae]|circa|indicativamente|di solito|mesi|mese|months?"
                      r"|il|lo|la|i|gli|le|l|un|una|di|de|del|della|dei|nel|nella|nei|in|a|ad|da|dal|dalla|al|alla|ai|e|ed|o|"
                      r"anche|sempre|solo|soltanto|only|nur|the|of|and|from|to|for|im|am|und|den|dem|von|en|et|du|des|au|les|el|los|y|do|no|na|os|as|em|on|tra|fra|between|zwischen|entre)\b")
_IN_FORSE = re.compile(r"\b(?:solo|soltanto|solamente|only|nur|seulement|weekend|week-end|fine settimana|sabat[oi]|domenic\w*|wochenende|fin de semana|prenotazione|richiesta|request|appointment"
                       r"|anfrage|gruppi|parzial\w*|ridott\w*)\b")
_TOLTO = re.compile(r"\b(?:tranne|eccetto|esclus[oaie]|salvo|except|excluding|ausser|sauf|excepto|exceto)\b")
_NEGA = re.compile(r"\b(?:non|not|nicht|pas|nao|nunca|never|nie)\b")
_PEZZO = re.compile(r"[;()|\n]|\.\s|,\s(?=(?:solo|soltanto|only|nur|seulement|chius|closed|geschlossen|ferme|cerrad|fechad))"
                    r"|\s(?=(?:tranne|eccetto|esclus[oaie]|salvo|except|excluding|ausser|sauf|excepto|exceto|chius[oaie] (?:a|ad|in|nel|da|dal|dall'|per)|closed (?:in|from)|geschlossen (?:im|von|vom))\b)")


def _punto(m: re.Match) -> tuple | None:
    """((mese, giorno), (mese, giorno), e' a spanne): il primo e l'ultimo giorno di quel punto."""
    g = m.groupdict()
    if g["festa"]:
        a, b = _FESTE[g["festa"]]
        return a, b, a != b
    nome = next((g[k] for k in ("m1", "m2", "m3", "m6") if g[k]), "")
    mese = int(g["m4"] or g["m5"]) if g["m4"] or g["m5"] else _MESE.get(nome, 0)   # «marco» senza cediglia: non si sa
    if not 1 <= mese <= 12:
        return None
    if nome and g["m6"]:
        a, b = _FETTE.get(g["fetta"] or "", (1, 31))
        return (mese, a), (mese, b), bool(g["fetta"])
    giorni = [int(x) if x.isdigit() else 1 for x in (g["g1"], g["g2"], g["g3"], g["g4"], g["g5"], g["g6"]) if x]
    return ((mese, giorni[0]), (mese, giorni[-1]), False) if giorni and all(1 <= x <= 31 for x in giorni) else None


def _periodi(testo) -> tuple[list, list, list, list, bool]:
    """(aperto di sicuro, aperto forse, chiuso di sicuro, chiuso forse, si e' capito tutto) di
    «da giugno a settembre; a maggio e ottobre solo nel weekend», «tutto l'anno tranne novembre», «da fine giugno ai primi di ottobre»."""
    t, tutto = _SETTIMANALE.sub(" ", " ".join(re.sub(r"(?<![\d/.-])20\d\d\b(?![/-])", " ", liscio(_come_scritto(str(testo or "")[:400]))).split())), True
    certi, forse, chiusi, chiusi_forse = [], [], [], []
    if "mai" in t and re.search(r"\bmai\b", t) and not re.search(rf"\b(?:{_DUBBI['mai']})mai\b|\bmai (?:bis|a|au|und|et|e|ate)\b", t):
        tutto = False   # «non chiude mai»: in italiano e' un'altra parola
        t = re.sub(r"\bmai\b", " ", t)
    for pezzo in _PEZZO.split(t):
        chiuso, a_volte, resto = bool(_TOLTO.search(pezzo) or _CHIUSO.search(pezzo)), bool(_IN_FORSE.search(pezzo)), pezzo
        if _NEGA.search(pezzo):
            return [], [], [], [], False
        si, ma = (chiusi, chiusi_forse) if chiuso else (certi, forse)
        if m := _SEMPRE.search(pezzo):
            si.append(((1, 1), (12, 31)))
            ma.append(((1, 1), (12, 31)))
            resto = resto.replace(m[0], " ")
        punti = [(m, p) for m in _PUNTO.finditer(pezzo) if (p := _punto(m))]
        i = 0
        while i < len(punti):
            m, (a, b, spanne) = punti[i]
            prima, tra = pezzo[max(0, m.start() - 24):m.start()], pezzo[m.end():punti[i + 1][0].start()] if i + 1 < len(punti) else ""
            if tra and (_FINO.fullmatch(tra) or _FRA.search(prima) and re.fullmatch(r"\s(?:e|ed|and|und|et|y)\s(?:il |the |dem |le |el |o )?", tra)):
                _m, (c, d, spanne2) = punti[i + 1]
                largo, stretto = (a, d), (b if spanne else a, c if spanne2 else d)
                ma.append(largo)
                if not a_volte and (stretto[0] <= stretto[1] or largo[0] > largo[1]):
                    si.append(stretto)
                i += 2
                continue
            if tra.strip() == "/" and punti[i + 1][1][0][0] - a[0] not in (1, -11):   # «giugno/settembre»: in mezzo non si sa
                ma.append((a, punti[i + 1][1][1]))
            if not m["g1"] and _SENZA_FINE.search(prima):   # «da giugno» e basta: fin quando non lo dice
                tutto = False
            else:
                ma.append((a, b))
                if not a_volte and not spanne:
                    si.append((a, b))
            i += 1
        resto = _INNOCUE.sub(" ", _TOLTO.sub(" ", _IN_FORSE.sub(" ", _CHIUSO.sub(" ", _PUNTO.sub(lambda m: " " if _punto(m) else m[0], resto)))) if not chiuso or punti else resto)
        tutto = tutto and not re.search(r"\w", re.sub(r"\b(?:fino|sino|until|till|through|bis|zum|aux|hasta|ate|ao|sera|mattina|ultimi|giorni)\b", " ", resto))
    return certi, forse, chiusi, chiusi_forse, tutto


def _quando_aperto(p, testo) -> str:
    """"si", "in parte", "no", o "" quando da quel testo non si capisce: allora non si dice."""
    if _CHIUSO_E_BASTA.fullmatch(liscio(_come_scritto(testo)[:200])):
        return "no"
    certi, forse, chiusi, chiusi_forse, tutto = _periodi(testo)
    if _dentro(p, chiusi_forse) != "no":
        return "no" if tutto and _dentro(p, chiusi) == "si" else "in parte" if tutto and _dentro(p, chiusi) == "in parte" else ""
    if _dentro(p, certi) == "si":
        return "si"
    if not tutto or not forse:
        return ""
    dentro = _dentro(p, forse)
    return dentro if dentro != "si" else ""   # «giugno/settembre» ad agosto: forse si', forse no


def _dentro(p, tratti: list) -> str:
    """"si", "in parte" o "no": il periodo p sta in quei tratti? I tratti possono passare per capodanno."""
    pezzi = [x for a, b in tratti for x in ([(a, b)] if a <= b else [(a, (12, 31)), ((1, 1), b)])]
    pezzi.sort()
    uniti = []
    for a, b in pezzi:
        if uniti and (a <= uniti[-1][1] or uniti[-1][1][1] >= 28 and a == (uniti[-1][1][0] + 1, 1)):   # luglio e agosto sono attaccati
            uniti[-1] = (uniti[-1][0], max(b, uniti[-1][1]))
        else:
            uniti.append((a, b))
    if any(a <= p[0] and p[1] <= b for a, b in uniti):
        return "si"
    return "in parte" if any(a <= p[1] and p[0] <= b for a, b in uniti) else "no"


def quale_colonna(quando, pagine: dict[str, list[str]]) -> str:
    """«Alta stagione: luglio e agosto»: a inizio luglio vale quella colonna."""
    nomi: set[str] = set()
    for righe in list(pagine.values())[:3]:
        con_le_colonne(righe, nomi)
    testo = " \n ".join(dict.fromkeys(r for righe in list(pagine.values())[:3] for r in righe))[:20_000]
    piano, dette = liscio(testo), {}
    for n in nomi:
        if _PUNTO.search(liscio(_come_scritto(n))):
            dette[n] = (_quando_aperto(quando, n), "")
        elif m := re.search(rf"(?<!\w){re.escape(liscio(n))}\s?[:(=–-]\s?([^.;|)\n]{{3,140}})", piano):
            dette[n] = (_quando_aperto(quando, m[1]) if not _ALTRI.search(m[1]) else None, " ".join(m[0].split()))
    if not dette:
        return ""
    buone = [n for n, (c, _) in dette.items() if c == "si"]
    altre = [n for n, (c, _) in dette.items() if c is None]
    if not buone and len(altre) == 1 and all(c in (None, "no") for c, _ in dette.values()):
        buone = altre
    if len(buone) != 1:
        return ""
    perche = dette[buone[0]][1]
    return f"Per {quando[2]} vale la colonna «{buone[0]}»" + (f" (nella pagina: «{perche}»)" if perche else "") + "."


def _apertura(righe: list[str], nome: str = "") -> str:
    """Quello che la scheda dice di quando e' aperta: la riga «Apertura», o una che dice che il posto e' chiuso. «Sauna chiusa per lavori» e «Deposito bici al chiuso» parlano d'altro."""
    for r in righe:
        c = _celle(_come_scritto(r))
        testa, t = liscio(c[0]), liscio(_come_scritto(r))
        if len(r) > 400 or re.search(r"[€$£]", r) or _ALTRA_COSA.search(testa) or not (_PUNTO.search(t) or _SEMPRE.search(t) or _CHIUSO.search(t)):
            continue
        if _APERTURA.match(testa):
            return " ".join(c[1:]) or r
        if _CHIUSURA.match(testa):
            return "chiuso " + (" ".join(c[1:]) or c[0].partition(":")[2])
    suoi = {p for p in re.findall(r"[a-z]{4,}", liscio(nome))}
    for r in righe:
        if len(r) < 200 and (m := _CHIUSO_LUI.match(liscio(_come_scritto(r)))) and (not m["chi"] or not _ALTRA_COSA.search(m["chi"]) and (_UN_POSTO.match(m["chi"]) or suoi & set(m["chi"].split()))):
            return _come_scritto(r)[m.start("da"):]
    return ""


# ---- chi e' del gruppo

def _frasi(chiesto: str, pagine: dict) -> list[str]:
    """I nomi propri della richiesta che possono dire quali schede servono: non i nomi delle schede stesse."""
    fuori, nomi = [], {liscio(n) for n in pagine}
    for m in _NOME_PROPRIO.finditer(chiesto[:6000]):
        f = m[0].strip(" '’-")
        if m.start() == 0 or chiesto[:m.start()].rstrip(" «\"'(").endswith((".", "!", "?", ":", "\n")):   # la prima parola della frase ha la maiuscola comunque
            f = f.partition(" ")[2]
            f = f if re.match(r"[A-ZÀ-Þ]", f) else ""
        if len(f) >= 3 and not _A_CHI.search(liscio(chiesto[max(0, m.start() - 40):m.start()])) and liscio(f) not in nomi and liscio(f) not in _MESE and f.lower() not in _NON_UN_GRUPPO and f not in fuori:
            fuori.append(f)
    return fuori[:12]


_DINTORNI = re.compile(r"^(?:come (?:arrivare|si arriva|raggiunger\w+)|accesso|dintorni|nei dintorni|vicino\w*|escursion\w*|itinerari\w*|traversat\w*|collegament\w*|distanz\w*|da vedere|cosa vedere"
                       r"|tappe|sentier\w*|getting (?:here|there)|nearby|access|around|anfahrt|umgebung|wanderungen|acces|alentours|como llegar|alrededores|como chegar|arredores)\b")
_NON_LI = re.compile(r"\b(?:da|dal|dalla|dall'|dallo|verso|vicin[oa] a\w{0,3}|fino a\w{0,3}|oltre|lontan\w+ d\w{1,4}|collegat\w+ \w{1,4}|confina con|from|to|towards?|near|via|von|vom|nach|nahe|depuis|vers|"
                     r"pres d\w{1,2}|desde|hacia|cerca de|perto d\w)\s?(?:la |il |l'|lo |le |the |der |dem |el )?$")


def _etichetta(riga: str) -> str:
    return re.split(r"[|:—]", riga.strip(" |"))[0].strip()


def _dove_sta(f: str, riga: str) -> str:
    """"testa": quel nome apre la riga o la casella, o e' una voce del suo elenco («Zona | Passo Lungo, Val Serena»). "mezzo": sta in una frase, e non si sa. "altrove": e' da dove si arriva
    («anche dalla Val Serena»). "" = non c'e'."""
    trovati = list(re.finditer(rf"(?<!\w){f}(?!\w)", riga))
    if not trovati:
        return ""
    if not _DINTORNI.search(_etichetta(riga)):
        caselle = [v for c in riga.split("|")[1:] for v in re.split(r"\s?[,;/&()]\s?|\s(?:e|ed|and|und|et|y|-|–)\s", c.strip(" .")) if len(c) <= 120]
        if re.search(rf"(?:^|\| ?|— ?|: ?){f}(?!\w)", riga) or any(re.fullmatch(f, v.strip()) for v in caselle):
            return "testa"
    return "altrove" if all(_NON_LI.search(riga[max(0, m.start() - 24):m.start()]) for m in trovati) else "mezzo"


def _chi_lo_dice(frase: str, pagine: dict[str, list[str]]) -> tuple[list[str], list[str], bool]:
    """(le schede di quel nome, quelle che ne parlano e non si sa, e' una loro casella). Se in qualcuna apre una riga o sta in una casella, contano quelle: «dalla Val Serena ci si arriva in un'ora» ne parla,
    ma non e' li'. Chi nella stessa casella («Zona») ha scritto un altro nome non e' di quel nome, anche se piu' sotto ne parla."""
    f = re.escape(liscio(frase))
    piane = {n: [liscio(r) for r in righe] for n, righe in pagine.items()}
    dove = {n: {r: _dove_sta(f, r) for r in righe} for n, righe in piane.items()}
    testa = [n for n, d in dove.items() if "testa" in d.values()]
    if not testa:
        return [n for n, d in dove.items() if any(d.values())], [], False
    etichette = {_etichetta(r) for n in testa for r, come in dove[n].items() if come == "testa" and re.search(r"[|:]", r) and not re.search(f, _etichetta(r))}
    sue = {n: [come for r, come in d.items() if _etichetta(r) in etichette] for n, d in dove.items()}   # la sua casella «Zona»: con «alta Val Serena» non si sa, con «Val Bruna» no
    chissa = [n for n, d in dove.items() if n not in testa and "mezzo" in (sue[n] or d.values())]
    return testa, chissa, len(testa) >= 2


def aggiungi(stato: dict, chiesto, pagine: dict[str, list[str]]) -> str:
    """La nota sotto alle schede appena lette. "" = non c'e' niente di sicuro da dire."""
    chiesto = str(chiesto or "")
    if len(pagine) < 3:
        return ""
    righe, si, no, sicuro, in_dubbio, forse = [], None, {}, True, [], []
    comuni = set.intersection(*(set(r) for r in pagine.values()))
    for f in _frasi(chiesto, pagine):
        if any(re.search(rf"(?<!\w){re.escape(liscio(f))}(?!\w)", liscio(r)) for r in comuni):
            continue
        dicono, chissa, casella = _chi_lo_dice(f, pagine)
        if not 0 < len(dicono) < len(pagine) or si is not None and not set(dicono) & set(si):
            continue
        righe.append(f"Con scritto proprio «{f}» ce ne sono {len(dicono)} su {len(pagine)}: {', '.join(dicono)}."
                     + (f" Ne parla{'no' if len(chissa) > 1 else ''} anche {', '.join(chissa[:8])}, in mezzo ad altre parole: guarda tu se e' li'." if chissa else " Gli altri no."))
        si = [n for n in pagine if n in dicono and (si is None or n in si)]
        no |= {n: f"non e' di «{f}»" for n in pagine if n not in dicono and n not in chissa}
        forse += chissa
        sicuro = sicuro and casella
    if quando := periodo(chiesto):
        if colonna := quale_colonna(quando, pagine):
            righe.append(colonna)
        aperture = {n: a for n, r in pagine.items() if (a := _apertura(r, n))}
        if len(aperture) * 2 >= len(pagine):
            come = {n: _quando_aperto(quando, a) for n, a in aperture.items()}
            fuori = {n: aperture[n] for n, c in come.items() if c in ("no", "in parte")}
            guardo = [n for n in fuori if si is None or n in si]
            if guardo:
                righe.append(f"Per {quando[2]} NON sono aperti, o solo in parte: " + "; ".join(f"{n} («{fuori[n][:80]}»)" for n in guardo[:12]) + ".")
            elif all(come.get(n) == "si" for n in (pagine if si is None else si)):
                righe.append(f"Per {quando[2]} sono tutti aperti" + ("" if si is None else ", quelli che servono") + ".")
            if _VUOLE_APERTI.search(liscio(chiesto)):
                no |= {n: f"per {quando[2]} non e' aperto («{a[:60]}»)" for n, a in fuori.items() if come[n] == "no" and n not in no}
                in_dubbio = [n for n in (si if si is not None else pagine) if come.get(n, "") not in ("si", "no")]   # chi non si sa se e' aperto non «manca» e non e' «di troppo»
                si = [n for n in (si if si is not None else pagine) if come.get(n) == "si"]
    if si is not None and 0 < len(si) < len(pagine):
        if len(righe) > 1 and any(n in no and "aperto" in no[n] for n in pagine):
            righe.append(f"Mettendo insieme: {', '.join(si)}." + (f" Di {', '.join(in_dubbio[:8])} guarda tu quando apre." if in_dubbio else ""))
        if sicuro:   # un nome detto per caso («abito a Sabaudia») si racconta, ma non decide che cosa va nel file
            forse = [n for n in pagine if n in {*forse, *in_dubbio} and n not in si and n not in no]
            stato["gruppo_letto"] = {"si": si, "no": no} | ({"forse": forse} if forse else {})
    return "\n\nGIA' GUARDATO DALL'APP, scheda per scheda:\n" + "\n".join(f"- {r}" for r in righe) if righe else ""


# ---- quello che scrive e che risponde

def _corti(nomi) -> dict[str, str]:
    """I nomi senza la parola che hanno tutti: «Rifugio Corno Storto» -> «corno storto»."""
    pezzi = {n: liscio(n).split() for n in nomi}
    comuni = set.intersection(*map(set, pezzi.values())) if len(pezzi) > 1 else set()
    return {n: " ".join(p for p in pp if p not in comuni) or " ".join(pp) for n, pp in pezzi.items()}


_SCARTATO = re.compile(r"\b(?:esclus\w+|escludo|lasciat\w+ fuori|non|tranne|chius\w+|fuori|scartat\w+|except|excluded?|not|closed|ohne|nicht|geschlossen|sauf|pas|ferme\w*|salvo|cerrad\w+|fechad\w+|nao)\b")


def _sbagliati(stato: dict, righe: list[str], chiesto: str) -> str:
    g = stato.get("gruppo_letto") or {}
    if not g or len(g["si"]) + len(g["no"]) < 3 or _UNO_SOLO.search(liscio(chiesto)) or _ALCUNI.search(liscio(chiesto)):
        return ""
    corti = _corti([*g["si"], *g["no"]])
    nominati, messi = set(), set()   # «Corno Storto | 63 € | non accetta carte»: c'e'. «Malga Pierina: chiusa, esclusa»: e' nominata, ma non e' stata messa
    for v in (liscio(r) for r in righe if r.strip()):
        qui = set()
        for n, c in sorted(corti.items(), key=lambda x: -len(x[1])):   # prima i nomi lunghi: «Alpe Nera» non e' «Alpe»
            v, volte = re.subn(rf"(?<!\w){re.escape(c)}(?!\w)", " ", v)
            qui |= {n} if volte else set()
        nominati |= qui
        messi |= qui if not _SCARTATO.search(v) else set()
    if len(nominati) < 2 or not nominati & set(g["si"]):
        return ""
    di_troppo = [n for n in corti if n in messi and n in g["no"]]
    mancano = [n for n in g["si"] if n not in nominati] if not _PIU_STRETTO.search(liscio(chiesto)) else []
    pezzi = ([f"non c'entrano {'; '.join(f'«{n}» ({g['no'][n]})' for n in di_troppo[:6])}"] if di_troppo else [])
    pezzi += ([f"manca{'no' if len(mancano) > 1 else ''} {', '.join(f'«{n}»' for n in mancano[:8])}"] if mancano else [])
    return "; ".join(pezzi) and f"nell'elenco {'; '.join(pezzi)}. Quelli giusti, letti scheda per scheda, sono: {', '.join(g['si'])}" + (
        f"; di {', '.join(g['forse'][:8])} dalla scheda non si capisce, guarda tu" if g.get("forse") else "")


def nel_file(stato: dict, argomenti: dict, chiesto: str) -> str:
    """Prima di scrivere l'elenco in un file. Una volta sola."""
    if stato.get("gruppo_detto") or not stato.get("gruppo_letto"):
        return ""
    corpo = [argomenti.get(k) for k in ("fogli", "tabella", "sezioni", "righe", "contenuto", "testo") if argomenti.get(k)]
    if not (cosa := _sbagliati(stato, di_chi_e._a_righe(corpo), chiesto)):
        return ""
    stato["gruppo_detto"] = True
    return f"NON SCRITTO: {cosa}. Rifai la chiamata con quelli. Se invece l'utente li vuole anche gli altri, ripeti la stessa chiamata: questa volta passa."


def nella_risposta(stato: dict, risposta: str, chiesto: str) -> str:
    voci = [r for r in str(risposta or "").splitlines() if re.match(r"\s*(?:[-•*|]|\d{1,2}[.)])", r)]
    cosa = _sbagliati(stato, voci, chiesto)
    return f"{cosa[0].upper()}{cosa[1:]}. Correggi la risposta e, se l'hai gia' scritto, anche il file." if cosa else ""
