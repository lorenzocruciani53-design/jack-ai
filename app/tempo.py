"""Date e ore senza sbagliare (22/12/2026). Nessuna AI: solo regole e conti.

Dal primo esame di Jack (scripts/qualita): un'AI ha contato bene «4 giorni e 16 ore» e poi ha scritto il giorno sbagliato;
un'altra ha messo un promemoria a un'ora che nessuno aveva detto, senza dirlo.

- fatti(messaggio, adesso): i conti con date e ore che servono per rispondere, gia' fatti: una medicina ogni 8 ore, tra 45
  giorni, quanto manca a Pasqua, parto alle 22:40 e ci metto 7 ore e 35. Vanno accanto alla domanda (ragionamento.fatti_certi);
- calcola(espressione, adesso): gli stessi conti, chiesti dall'AI con lo strumento «calcola»;
- ora_scelta_da_jack(...): l'ora di un promemoria l'ha detta l'utente, o l'ha scelta Jack?
- giorni_giusti(risposta, ...): «venerdì 26 dicembre» quando il 26 è sabato: si mette a posto prima che arrivi all'utente;
- parola_giusta(risposta, ...): «domani 31 dicembre» quando il 31 è oggi;
- giorni_a_meta(messaggio, adesso): «scrivi un avviso: il 15 manca l'acqua»: qual è il prossimo 15 e qual era quello passato. Le AI
  scrivevano il mese o l'anno sbagliato nel testo da mandare;

Le frasi si riconoscono in italiano: in un'altra lingua non si aggiunge niente, e l'AI ha comunque «calcola»."""
from __future__ import annotations

import ast
import operator
import re
from calendar import monthrange
from datetime import date, datetime, timedelta

GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")

# ---------------------------------------------------------------------------------------------------- numeri a parole
_UNITA = ("zero", "uno", "due", "tre", "quattro", "cinque", "sei", "sette", "otto", "nove", "dieci", "undici", "dodici", "tredici",
          "quattordici", "quindici", "sedici", "diciassette", "diciotto", "diciannove")
_NUMERI = {parola: n for n, parola in enumerate(_UNITA)} | {"un": 1, "una": 1, "un'": 1, "un’": 1, "cento": 100}
for _d, _decina in enumerate(("venti", "trenta", "quaranta", "cinquanta", "sessanta", "settanta", "ottanta", "novanta"), 2):
    _NUMERI[_decina] = _d * 10
    for _u in range(1, 10):
        _NUMERI[(_decina[:-1] if _u in (1, 8) else _decina) + _UNITA[_u]] = _d * 10 + _u
    _NUMERI[_decina + "tré"] = _d * 10 + 3
_PAROLE = "|".join(sorted((re.escape(p) for p in _NUMERI), key=len, reverse=True))
_N = rf"(?:\d+(?:[.,]\d+)?|(?:{_PAROLE})(?![a-zà-ÿ]))"


def _numero(t: str) -> float:
    t = t.strip().lower()
    return float(_NUMERI[t]) if t in _NUMERI else float(t.replace(",", "."))


# --------------------------------------------------------------------------------------------------------- come si scrive
def giorno_scritto(g: date) -> str:
    return f"{GIORNI[g.weekday()]} {g.day} {MESI[g.month - 1]} {g.year}"


def _quando(t: datetime) -> str:
    return f"{giorno_scritto(t)} alle {t:%H:%M}"


def _conta(n: int, uno: str, tanti: str) -> str:
    return f"{n} {uno if abs(n) == 1 else tanti}"


def _e(pezzi: list[str]) -> str:
    return pezzi[0] if len(pezzi) == 1 else ", ".join(pezzi[:-1]) + " e " + pezzi[-1]


def _durata_scritta(minuti: int) -> str:
    giorni, resto = divmod(abs(int(minuti)), 1440)
    ore, m = divmod(resto, 60)
    return _e([p for p, n in ((_conta(giorni, "giorno", "giorni"), giorni), (_conta(ore, "ora", "ore"), ore),
                              (_conta(m, "minuto", "minuti"), m)) if n] or ["0 minuti"])


def _giorni_scritti(n: int) -> str:
    settimane, resto = divmod(n, 7)
    insieme = _conta(n, "giorno", "giorni")
    return insieme if n < 14 else f"{insieme} ({_e([_conta(settimane, 'settimana', 'settimane')] + ([_conta(resto, 'giorno', 'giorni')] if resto else []))})"


def _piu_mesi(t, mesi: int):
    """Il 31 gennaio piu' un mese e' il 28 (o 29) febbraio, come nei contratti."""
    anno, mese = divmod(t.year * 12 + t.month - 1 + mesi, 12)
    return t.replace(year=anno, month=mese + 1, day=min(t.day, monthrange(anno, mese + 1)[1]))


def _anni_mesi_giorni(a: date, b: date) -> str:
    mesi = (b.year - a.year) * 12 + b.month - a.month
    if _piu_mesi(a, mesi) > b:
        mesi -= 1
    giorni = (b - _piu_mesi(a, mesi)).days
    anni, m = divmod(mesi, 12)
    return _e([p for p, n in ((_conta(anni, "anno", "anni"), anni), (_conta(m, "mese", "mesi"), m),
                              (_conta(giorni, "giorno", "giorni"), giorni)) if n] or ["0 giorni"])


# ------------------------------------------------------------------------------------------------- date dette nella frase
def _pasqua(anno: int) -> date:
    a, b, c = anno % 19, anno // 100, anno % 100
    d = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    e = (32 + 2 * (b % 4) + 2 * (c // 4) - d - c % 4) % 7
    f = d + e - 7 * ((a + 11 * d + 22 * e) // 451) + 114
    return date(anno, f // 31, f % 31 + 1)


_FESTE = (
    (r"pasquetta|luned[iì] dell['’]angelo", lambda a: _pasqua(a) + timedelta(days=1)), (r"pasqua", _pasqua),
    (r"natale", lambda a: date(a, 12, 25)), (r"santo stefano", lambda a: date(a, 12, 26)), (r"vigilia(?: di natale)?", lambda a: date(a, 12, 24)),
    (r"capodanno", lambda a: date(a, 1, 1)), (r"san silvestro|ultimo dell['’]anno", lambda a: date(a, 12, 31)),
    (r"befana|epifania", lambda a: date(a, 1, 6)), (r"san valentino", lambda a: date(a, 2, 14)), (r"ferragosto", lambda a: date(a, 8, 15)),
    (r"halloween", lambda a: date(a, 10, 31)), (r"ognissanti", lambda a: date(a, 11, 1)), (r"immacolata", lambda a: date(a, 12, 8)))
_PASSATO = re.compile(r"(?i)\b(?:scors[oaie]|passat[oaie]|trascors[oaie]|"
                      r"da quando(?!\s+(?:\w+\s+){0,3}(?:pu[oò]|poss\w+|potr\w+|potete|dev\w+|dovr\w+|vale|valgono|parte|partono|decorr\w+|conta|contano|inizia|comincia|scatta|scattano|sar[aà])\b)|"
                      r"(?:ann[oi]|mes[ei]|settiman[ae]|giorn[oi]|or[ae]|minut[oi]|secol[oi]|decenni?o?|weekend|poco|po['’]?|(?<!che )tempo) fa|nat[oaie]|ho (?:preso|iniziato|cominciato|pagato|comprato|ricevuto)|"
                      r"[eè] (?:arrivat|partit|scadut|iniziat|cominciat)[oa]|"
                      r"(?:ho|hai|ha|abbiamo|avete|hanno|[eè]|sono|sei|siamo) (?:[\w']+ ){0,2}?(?:mort|bocciat|licenziat|cadut|pers|smarrit|rubat|notificat|consegnat|firmat|sposat|separat|"
                      r"divorziat|laureat|assunt|spedit|mandat|inviat|smess|operat|rott|disdett|denunciat|pagat|comprat|ricevut|partorit|entrat|vendut|registrat|versat|fatt|chiest)[oaie]|"
                      r"(?:ho|ha|abbiamo|hanno) (?:[\w']+ ){0,2}?(?:lasciat|trovat)[oaie] (?:[\w]+ ){0,3}?(?:l['’]|un['’])?(?:avvis\w+|raccomandat\w+|mult[ae]|letter[ae]|pacc\w+))\b")
# «Ho comprato i biglietti per il 12 marzo», «ho preso le ferie dal 10 gennaio», «ho pagato, ma scade il 18 aprile»: il verbo e' passato, il giorno no.
_ANCORA_DEVE = re.compile(r"(?i)(?:\bper (?:il |l['’])?|\b(?:scad(?:e|ono|r[aà]|ranno)|finisc(?:e|ono)|finir[aà]|termina|terminer[aà]|cominc(?:ia|iano|er[aà])|inizi(?:a|ano|er[aà])|part(?:e|ono|ir[aà]|iamo)|"
                          r"comp(?:io|ie|ir[aà])|arriv(?:a|ano|er[aà])|torn(?:o|a|iamo|er[aà])|entro|ferie|vacanz\w+|appuntament\w+|prenotat\w+|fissat\w+|bigliett\w+|visita|volo)\b[^.,;?!]{0,25}?)$")
# «È arrivato lunedì, fino a quando posso renderlo?»: quel lunedì e' passato, e i 14 giorni partono da li', non dal lunedì che viene (24/12/2026). Conta solo il verbo
# vicino al giorno, nella stessa frase: «ho comprato il vestito, lunedì ho il colloquio», «mi hanno fissato la visita lunedì» e «è chiuso lunedì» parlano di dopo.
_PARTICIPIO = (r"(?!(?:apert|chius|fissat|prenotat|invitat|rimandat|rinviat|spostat|convocat|programmat|previst|organizzat|promess|dett|chiest|decis|stabilit|annullat|cancellat|propost|consigliat|rispost|"
               r"tutt|quest|quell|molt|tant|cert|pront|liber|appuntament|contratt|cont|bigliett|malat)[oaie]\b)[a-zà-ÿ]{0,14}(?:at|ut|it|st|rs|es|ss|tt|rt|us|is|nt|lt|rs)[oaie]")
_AUSILIARE = r"(?:ho|hai|ha|abbiamo|avete|hanno|[eè]|sono|sei|siamo|siete|era|erano|avevo|aveva|avevano)"
_FATTO_PRIMA = re.compile(rf"(?i)(?:\b{_AUSILIARE} (?:(?:stat[oaie]|gia|già|appena|solo|anche|non) ){{0,2}}{_PARTICIPIO}\b|(?<!essere )(?<!sar[aà] )(?<!verr[aà] )(?<!viene )(?<!saranno )(?<!verranno )(?<!vengono )"
                          r"\b(?:consegnat|arrivat|ricevut|comprat|acquistat|ritirat|pres|spedit|pagat|iniziat|cominciat|successe?)[oaie])\b(?P<mezzo>[^.,;:?!\n]{0,40})$")
_FATTO_DOPO = re.compile(rf"(?i)^(?: (?:mattina|pomeriggio|sera|notte))?(?: (?!(?:che|se|quando|per|non)\b)[\w'’]+){{0,4}}? {_AUSILIARE} (?:(?:stat[oaie]|gia|già|anche|non) ){{0,2}}{_PARTICIPIO}\b")
_POI = re.compile(r"(?i)\b(?:che|per|entro|fino|dopo|prima|da|dal|dalla|appuntament\w+|visita|bigliett\w+|esame|colloquio|volo|tren[oi]|posto|incontro|riunione|prova|ferie|vacanz\w+|di [a-zà-ÿ]+[aei]r(?:e|l[oaie]|mi|ti|ci|si))\b")


def _gia_successo(testo: str, da: int, a: int) -> bool:
    """Il giorno della settimana sta con un verbo al passato: «me l'hanno consegnato martedì», «sabato sono caduta»."""
    prima = _FATTO_PRIMA.search(testo[max(0, da - 90):da])
    return bool(prima and not _POI.search(prima["mezzo"])) or bool(_FATTO_DOPO.search(testo[a:a + 80]))


_DATA = re.compile(
    rf"(?i)\b(?P<g>\d{{1,2}}|primo|1[°º]|uno|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici|tredici|quattordici|quindici|sedici|"
    rf"diciassette|diciotto|diciannove|vent\w*|trent\w*)\s+(?:di\s+)?(?P<m>{'|'.join(MESI)})\b(?:\s+(?:del\s+)?(?P<a>\d{{4}}))?|"
    rf"(?<![\d/.,])(?P<g2>\d{{1,2}})/(?P<m2>\d{{1,2}})(?:/(?P<a2>\d{{4}}|\d{{2}}))?(?![\d/])|\b(?P<iso>\d{{4}}-\d{{2}}-\d{{2}})\b|"
    rf"\b(?P<festa>{'|'.join(f for f, _ in _FESTE)})\b(?:\s+(?:(?:del|nel|di)\s+)?(?P<af>\d{{4}}))?|"
    rf"\b(?P<vicino>oggi|stasera|stamattina|stanotte|adesso|dopo domani|domani l['’]altro|domani|domattina|dopodomani|posdomani|ieri|l['’]altro ieri|avantieri)\b|"
    rf"\b(?P<sett>luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)\b(?!\s+\d)(?P<quale>\s+(?:scors[oa]|passat[oa]))?")
# «A fine giugno», «a meta' marzo»: l'ultimo del mese, il 15, il primo.
_A_FINE_MESE = re.compile(rf"(?i)\b(?P<quando>fine|met[aà]|inizio|inizi)\s+(?:di\s+|del mese di\s+)?(?P<m>{'|'.join(MESI)})\b(?:\s+(?:del\s+)?(?P<a>\d{{4}}))?|\bfine (?P<questo>mese|anno)\b")
_VICINI = {"oggi": 0, "stasera": 0, "stamattina": 0, "stanotte": 0, "adesso": 0, "domani": 1, "domattina": 1, "dopodomani": 2, "dopo domani": 2, "posdomani": 2, "domani l'altro": 2, "domani l’altro": 2, "ieri": -1,
           "avantieri": -2}


_DAL_AL = re.compile(rf"(?i)\b(dal(?:l['’])?|tra (?:il|l['’])|fra (?:il|l['’])|da)\s*(\d{{1,2}})\s+(al(?:l['’])?|e (?:il|l['’])|a)\s*(\d{{1,2}})\s+({'|'.join(MESI)})\b")


def _date(testo: str, oggi: date) -> list[tuple[int, int, date, str]]:
    """(dove comincia, dove finisce, la data, di che tipo: precisa, senza anno, vicina o di settimana) per ogni data detta."""
    fuori = []
    passato = bool(_PASSATO.search(testo))

    def senza_anno(fai, dove: int) -> date:
        quest = fai(oggi.year)
        indietro = passato and not _ANCORA_DEVE.search(testo[max(0, dove - 60):dove])
        return fai(oggi.year - 1) if indietro and quest > oggi else fai(oggi.year + 1) if not indietro and quest < oggi else quest

    for m in _A_FINE_MESE.finditer(testo):
        if m["questo"]:
            mese = 12 if m["questo"].lower() == "anno" else oggi.month
            fuori.append((m.start(), m.end(), date(oggi.year, mese, monthrange(oggi.year, mese)[1]), "senza anno"))
            continue
        mese, quando = MESI.index(m["m"].lower()) + 1, m["quando"].lower()

        def di_quel_mese(a: int, mese: int = mese, quando: str = quando) -> date:
            return date(a, mese, 1 if quando[0] == "i" else 15 if quando[0] == "m" else monthrange(a, mese)[1])
        fuori.append((m.start(), m.end(), di_quel_mese(int(m["a"])) if m["a"] else senza_anno(di_quel_mese, m.start()), "precisa" if m["a"] else "senza anno"))
    for m in _DATA.finditer(testo):
        try:
            if m["iso"]:
                fuori.append((m.start(), m.end(), date.fromisoformat(m["iso"]), "precisa"))
                continue
            if m["vicino"]:
                fuori.append((m.start(), m.end(), oggi + timedelta(days=_VICINI.get(m["vicino"].lower(), -2)), "vicina"))
                continue
            if m["sett"]:
                n = next(i for i, g in enumerate(GIORNI) if g[:4] == m["sett"].lower()[:4])
                avanti = (n - oggi.weekday()) % 7 or 7
                dietro = m["quale"] or _gia_successo(testo, m.start(), m.end())
                fuori.append((m.start(), m.end(), oggi + timedelta(days=avanti - 7 if dietro and avanti < 7 else -7 if dietro else avanti), "settimana"))
                continue
            if m["festa"]:
                fai = next(f for chi, f in _FESTE if re.fullmatch(chi, m["festa"], re.I))
                anno = m["af"]
            else:
                g = m["g"] or m["g2"]
                giorno = 1 if g.lower() in ("primo", "1°", "1º") else int(_numero(g))
                mese = MESI.index(m["m"].lower()) + 1 if m["m"] else int(m["m2"])
                anno = m["a"] or m["a2"]

                def fai(a: int) -> date:
                    return date(a, mese, giorno)
            if anno:
                a = int(anno)
                fuori.append((m.start(), m.end(), fai(a + (2000 if a < 50 else 1900) if a < 100 else a), "precisa"))
                continue
            fuori.append((m.start(), m.end(), senza_anno(fai, m.start()), "senza anno"))
        except (ValueError, KeyError, StopIteration):
            continue  # «il 31 febbraio», «3/45»: non e' una data
    return sorted(fuori)


# -------------------------------------------------------------------------------------------------- ore dette nella frase
_MINUTI = {"mezza": 30, "mezzo": 30, "un quarto": 15, "tre quarti": 45}
_ORA = re.compile(
    rf"(?i)\b(?P<fissa>mezzogiorno|mezzanotte)\b(?:\s+e\s+(?P<fm>mezz[ao]|un quarto|\d{{1,2}}\b))?|"
    rf"(?:\b(?:all[ae]|dall[ae]|fino all[ae]|vers[oe] l[ae]|per l[ae]|entro l[ae]|prima delle|dopo l[ae]|ore|son[oe] l[ae]|l[ae])\s+|\b(?:all|dall|l)['’])"
    rf"(?P<h>\d{{1,2}}|(?:{_PAROLE})(?![a-zà-ÿ]))(?![\d/]|[.,]\d{{3}})(?:(?:[:.]|\s+e\s+)(?P<m>\d{{2}}\b|mezz[ao]\b|un quarto\b|tre quarti\b|(?:{_PAROLE})(?![a-zà-ÿ])))?"
    rf"(?!\s*(?:€|euro\b|%|km\b|kg\b|persone\b|volte\b|giorn|settiman|mes[ei]\b|ann[oi]\b|minut|pastigli|pillol|compress|dos[ei]\b))"
    rf"(?:\s+(?:di|del|della|in)\s+(?P<parte>mattina|mattino|pomeriggio|sera|notte))?|"
    rf"(?<![\d:.,/])(?P<h2>[01]?\d|2[0-3])[:](?P<m2>[0-5]\d)(?![\d:])")


def _ore(testo: str) -> list[tuple[int, int, int]]:
    """(dove comincia, dove finisce, minuti dalla mezzanotte) per ogni ora detta."""
    fuori = []
    sera = re.search(r"(?i)\b(?:stasera|di sera|sera)\b", testo)
    gia_sera = -1   # «dalle undici e mezza di sera alle sette»: le sette sono del mattino, «dalle 8 di sera alle 10» no
    for m in _ORA.finditer(testo):
        if m["fissa"]:
            t = 720 if m["fissa"].lower() == "mezzogiorno" else 0
            if fm := m["fm"]:
                t += _MINUTI.get(fm.lower()) or int(fm)
            fuori.append((m.start(), m.end(), t))
            continue
        if m["h2"]:
            fuori.append((m.start(), m.end(), int(m["h2"]) * 60 + int(m["m2"])))
            continue
        h, minuti, parte = int(_numero(m["h"])), (m["m"] or "").lower(), (m["parte"] or "").lower()
        mm = _MINUTI[minuti] if minuti in _MINUTI else int(_numero(minuti)) if minuti else 0
        if h > 24 or mm > 59:
            continue
        if parte in ("pomeriggio", "sera") and h < 12 or not parte and sera and 5 <= h < 12 and not re.search(r"(?i)mattin", testo):
            h += 12 if parte or (h + 12) * 60 + mm > gia_sera else 0
            gia_sera = max(gia_sera, h * 60 + mm) if parte == "sera" else gia_sera
        elif parte == "notte" and h == 12:
            h = 0
        fuori.append((m.start(), m.end(), h % 24 * 60 + mm))
    return fuori


# --------------------------------------------------------------------------------------------------- durate dette nella frase
_NON_MINUTI = r"(?!\s*(?:giorn|settiman|or[ae]\b|mes[ei]\b|ann[oi]\b|volt|dos[ei]\b|pastigli|pillol|compress|euro|€|km))"
_DURATA = re.compile(
    rf"(?i)(?P<mezz>\bmezz['’]?\s?or(?:a|etta)\b)|(?<![\w:.,])(?P<hh>\d{{1,2}})\s?h\s?(?P<mm>\d{{2}})\b|"
    rf"(?<![\w:.,])(?P<h>{_N}|un['’])\s*(?:or[ae]|h)\b(?:(?:\s*+[e,])?\s++(?P<resto>mezz[ao]\b|un quarto\b|tre quarti\b|{_N}{_NON_MINUTI}(?:\s*(?:minuti|min)\b)?))?|"
    rf"(?<![\w:.,])(?P<m>{_N})\s*(?:minut[oi]|min)\b")
_LUNGA = re.compile(rf"(?i)(?<![\w:.,/])(?P<n>{_N})\s*(?P<u>giorn[oi]|gg\b|settiman[ae]|mes[ei]\b|ann[oi]\b)")


def _durate(testo: str) -> list[tuple[int, int, int]]:
    """(dove comincia, dove finisce, minuti) per ogni durata in ore e minuti."""
    fuori = []
    if re.search(rf"(?i)\b{_N}\s+(?:ore|lezioni|turni)\s+da\s+{_N}\s*(?:minuti|min)\b", testo):   # «3 ore da 50 minuti» non sono 3 ore e 50: con le pause di mezzo non si sa
        return fuori
    for m in _DURATA.finditer(testo):
        if m["mezz"]:
            minuti = 30.0
        elif m["hh"]:
            minuti = int(m["hh"]) * 60 + int(m["mm"])
        elif m["h"]:
            minuti = _numero(m["h"]) * 60
            if resto := (m["resto"] or "").lower():
                minuti += _MINUTI[resto] if resto in _MINUTI else _numero(re.match(rf"(?i){_N}", resto)[0])
        else:
            minuti = _numero(m["m"])
        fuori.append((m.start(), m.end(), round(minuti)))
    return fuori


def _sposta(t, n: float, unita: str):
    """Una data (o un momento) piu' n giorni, settimane, mesi, anni."""
    u = unita.lower()
    if u.startswith("mes"):
        return _piu_mesi(t, round(n))
    if u.startswith("ann"):
        return _piu_mesi(t, round(n * 12))
    return t + timedelta(days=round(n * (7 if u.startswith("sett") else 1)))


# --------------------------------------------------------------------------------------------- i conti che servono per rispondere
_CHIEDE_TEMPO = re.compile(
    r"(?i)\b(?:che giorno|che data|quando|(?:tra|fra) quanto|a che or[ae]|quant[io] (?:giorn|mes[ei]|ann[io]|minut|manc)|quante (?:or[ae]|settiman|nott|volte)|quanto (?:manca|tempo|dura|ci "
    r"(?:mett|vuole))|che or[ae] (?:sar\w+|sono|è|fa)\b|manca(?:no)?\b|cade\b|scad\w+|ultim[ao]\b|finisc\w+|termin\w+|arriv\w+|part(?:o|ire|iamo|enza)\b|svegli\w+|puntare la sveglia|conto alla rovescia|"
    r"giorno della settimana|quanti anni)")
_OGNI = re.compile(rf"(?i)\bogni\s+(?:(?P<n>{_N})\s*)?(?P<u>or[ae]\b|minut[oi]\b|giorn[oi]\b|h\b)")
_QUANTE = re.compile(
    rf"(?i)(?<![\w.,])(?P<n>{_N})\s+(?:altr[ei]\s+)?(?:dos[ei]|pastigli[ae]|pillol[ae]|compress[ae]|capsul[ae]|pasticch[ae]|bustin[ae]|iniezion[ei]|puntur[ae]|flebo|fial[ae]|supposte|"
    rf"cerott[oi]|volt[ae]|cicl[oi]|applicazion[ei]|lavagg[io]|poppat[ae]|sedut[ae]|lezion[ei]|innaffiatur[ae]|controll[oi]|misurazion[ei]|turn[oi]|rat[ae])\b")
_ORDINALI = {"seconda": 2, "terza": 3, "quarta": 4, "quinta": 5, "sesta": 6, "settima": 7, "ottava": 8, "nona": 9, "decima": 10, "undicesima": 11,
             "dodicesima": 12, "quindicesima": 15, "ventesima": 20, "trentesima": 30}
_L_ENNESIMA = re.compile(rf"(?i)\bla\s+(?:(?P<n>\d{{1,3}})\s?[ªa°]|(?P<o>{'|'.join(_ORDINALI)}))(?!\s+(?:settimana|casa|parte))(?![a-z])")
_PER_GIORNI = re.compile(rf"(?i)\bper\s+(?P<n>{_N})\s*(?P<u>giorn[oi]|settiman[ae])\b")
_DOMANDA = re.compile(r"(?i)\?|\b(?:quando|che giorno|che data|a che or[ae]|quant[aeio]|calcola\w*|dimmi|conta(?:mi)?)\b")
_QUANTO_PASSA = re.compile(r"(?i)\b(?:quanto (?:dura|tempo|ci (?:mett|vuole)|manca|dormo|lavoro)|quante ore|quanti minuti|che durata)")
# Un'ora e una durata: si somma («parto alle 9 e ci metto 2 ore») o si toglie («si mangia alle 13, l'arrosto cuoce 2 ore»)?
# Prima si guarda cosa chiede l'utente, poi com'e' detta l'ora; se non si capisce si danno tutti e due i conti (22/12/2026).
_QUANDO_CHE = re.compile(r"(?i)\b(?:quando|(?:a |per |entro |da )?che or[ae])\b\s*")
_AIUTI = r"(?:(?:devo|dovrei|dobbiamo|dovremmo|conviene|bisogna|meglio|è|mi|ci|lo|la|li|le|si|far(?:lo|la|e)?|faccio|facciamo) |l['’])*"
_CHIEDE_INIZIO = re.compile(rf"(?i){_AIUTI}(?:part(?:o|ire|iamo)\b|esco\b|usc(?:ire|iamo)\b|cominci(?:o|amo|are)\b|inizi(?:o|amo|are)\b|mett(?:o|er\w*|iamo)\b|accend\w+|inforn\w+|impast\w+|"
                            r"prepar\w+|punt(?:o|are|iamo)\b|muov\w+|avvi(?:o|are|amo)\b|impost\w+|butt(?:o|are|iamo)\b|scongel\w+|and(?:are|iamo)\b|vado\b|"
                            r"(?:era|sono|ho|ha|abbiamo) (?:\w+ )?(?:iniziat|cominciat|partit|entrat)|(?:iniziat|cominciat|partit|entrat)[oaie]\b)")
_CHIEDE_FINE = re.compile(rf"(?i){_AIUTI}(?:arriv|finisc|finir|termin|torn|rientr|riprend|tocca|scad|smett|stacc|sforn|tolg|toglier|esce\b|atterr|sbarc|(?:sarà|sarò|sono|siamo|saremo|saranno)\b|"
                          r"pront|cott[oa]\b|caric[oa]\b)")
_TRAGUARDO = re.compile(r"(?i)\b(?:devo|dobbiamo|deve|devono|voglio|vogliamo|vorrei|vorremmo|bisogna|dovrei)\s+(?:\w+ ){0,2}?(?:essere|arrivar\w*|trovar\w+|presentar\w+|stare|mangiare|cenare|"
                        r"pranzare|servir\w+|consegnar\w+|uscire|alzar\w+|svegliar\w+|tornare|rientrare|finire|stendere)\b|\bper (?:essere|arrivare)\b|\bsi (?:mangia|cena|pranza)\b|\b(?:per|entro) l[e'’]?\s*$")
_PARTENZA = re.compile(r"(?i)\b(?:part(?:o|e|iamo|ono|enza|it[oaie])|inizi(?:o|a|amo|ano|at[oaie])|cominci(?:o|a|amo|ano|at[oaie])|entr(?:o|a|iamo|at[oaie])|esco|usciamo|metto|mettiamo|inforno|accendo|"
                       r"(?:ho|ha|abbiamo|hanno) (?:\w+ ){0,2}?(?:pres|mess|mangiat|bevut|acces|infornat|dat|fatt)\w*|(?:vado|andiamo|va) a (?:letto|dormire)|mi addormento|sono)\b")


def _verso(testo: str, ora: int) -> int:
    """1 se la durata si aggiunge all'ora detta (che comincia a quel punto del testo), -1 se si toglie, 0 se non si capisce."""
    for m in _QUANDO_CHE.finditer(testo):
        if _CHIEDE_INIZIO.match(testo, m.end()):
            return -1
        if _CHIEDE_FINE.match(testo, m.end()):
            return 1
    davanti = re.split(r"[,;:.?!]\s", testo[:ora])[-1]
    return bool(_PARTENZA.search(davanti)) - bool(_TRAGUARDO.search(davanti))


def _ogni_tanto(testo: str, adesso: datetime) -> str:
    """Una medicina ogni 8 ore per 15 volte: quando si prende l'ultima, e tutte le altre."""
    ogni = _OGNI.search(testo)
    if not ogni:
        return ""
    unita = ogni["u"].lower()
    passo = round(_numero(ogni["n"] or "1") * (1440 if unita.startswith("giorn") else 1 if unita.startswith("minut") else 60))
    resto = testo[:ogni.start()] + " " * (ogni.end() - ogni.start()) + testo[ogni.end():]
    if not passo:
        return ""
    volte = max((round(_numero(m["n"])) for m in _QUANTE.finditer(resto)), default=0)
    if volte > 1:
        pass
    elif ennesime := [int(m["n"] or _ORDINALI[m["o"].lower()]) for m in _L_ENNESIMA.finditer(resto)]:
        volte = max(ennesime)
    elif m := _PER_GIORNI.search(resto):
        volte = round(_numero(m["n"]) * (7 if m["u"].lower().startswith("sett") else 1) * 1440 / passo)
    else:
        return ""
    if not 2 <= volte <= 400:
        return ""
    totale = (volte - 1) * passo
    fatto = f"una volta ogni {_durata_scritta(passo)} per {volte} volte: tra la prima e l'ultima ci sono {volte - 1} intervalli, cioè {_durata_scritta(totale)}"
    if totale % 1440 and totale > 1440:
        fatto += f" ({totale / 60:g} ore in tutto)"
    if re.search(r"(?i)\b(?:quanti giorni|quanto dur|per quanto|mi bast)", testo):   # quanto dura la scatola: ogni dose copre anche le ore dopo di se'
        fatto += f"; {volte} dosi bastano per {_durata_scritta(volte * passo)}"
    ore, giorni = _ore(resto), _date(resto, adesso.date())
    giorno = giorni[0][2] if giorni else adesso.date()
    if ore:
        prima = datetime.combine(giorno, datetime.min.time()) + timedelta(minutes=ore[0][2])
    elif re.search(r"(?i)\b(?:adesso|subito|in questo momento|appena pres)", resto):
        prima = adesso.replace(tzinfo=None, second=0, microsecond=0)
    elif passo % 1440 == 0 and giorni:
        ultima = giorno + timedelta(minutes=totale)
        return f"{fatto}. Con la prima {giorno_scritto(giorno)}, l'ultima è {giorno_scritto(ultima)}"
    else:
        return fatto
    ultima = prima + timedelta(minutes=totale)
    fatto += f". Con la prima {_quando(prima)}, l'ultima (la numero {volte}) è {_quando(ultima)}"
    if volte <= 24 and passo < 1440:
        per_giorno: dict[date, list[str]] = {}
        for i in range(volte):
            t = prima + timedelta(minutes=i * passo)
            per_giorno.setdefault(t.date(), []).append(f"{t:%H:%M}")
        fatto += ". Tutte: " + "; ".join(f"{GIORNI[g.weekday()]} {g.day} alle {', '.join(o)}" for g, o in per_giorno.items())
    return fatto


def _tra_quanto(testo: str, oggi: date, dette: list) -> list[str]:
    """«Tra 45 giorni», «3 settimane fa», «60 giorni dal 14 novembre», «10 giorni prima di Natale»."""
    fuori = []
    for m in _LUNGA.finditer(testo):
        n, prima, dopo = _numero(m["n"]), testo[max(0, m.start() - 12):m.start()].lower(), testo[m.end():m.end() + 40]
        scritto = f"{m['n'].lower()} {m['u'].lower()}"
        if n > 40_000:
            continue
        try:
            if re.search(r"\b(?:tra|fra)\s+(?:circa\s+)?$", prima):
                g = _sposta(oggi, n, m["u"])
                fuori.append(f"tra {scritto} è {giorno_scritto(g)}")
            elif re.match(r"(?i)\s+fa\b", dopo):
                fuori.append(f"{scritto} fa era {giorno_scritto(_sposta(oggi, -n, m['u']))}")
            elif (verso := re.match(r"(?i)\s+(?:(prima)\s+(?:di|del|dell['’]|della|d['’])|(?:dopo|a partire|a decorrere|a contare)?\s*(?:il|l['’]|la|da|dal|dall['’]|dalla|di)?)\s*", dopo)):
                d = next((d for d in dette if d[3] != "settimana" and abs(d[0] - (m.end() + verso.end())) <= 3), None)
                if d and re.search(r"(?i)prima|dopo|partire|decorrere|contare|\bda", verso[0]):
                    da = d[2]
                    if d[3] == "senza anno" and not verso[1] and (da - oggi).days > 183:
                        da = _piu_mesi(da, -12)
                    g = _sposta(da, -n if verso[1] else n, m["u"])
                    fuori.append(f"{scritto} {'prima di' if verso[1] else 'dopo'} {giorno_scritto(da)} è {giorno_scritto(g)}")
        except (ValueError, OverflowError):
            continue
    lunghe, precise = list(_LUNGA.finditer(testo)), [d for d in dette if d[3] in ("precisa", "senza anno")]
    if not fuori and len(lunghe) == len(precise) == 1 and _numero(lunghe[0]["n"]) < 4000:
        # «Parte il 15 gennaio e dura 18 mesi»; «scade il 31 marzo, il preavviso e' di 6 mesi».
        m, g = lunghe[0], precise[0][2]
        accanto = testo[max(0, m.start() - 30):m.start()]
        prima = bool(re.search(r"(?i)\b(?:preavviso|anticipo|disdetta)\b", accanto) or re.match(r"(?i)\s+(?:di (?:preavviso|anticipo)|prima\b)", testo[m.end():]))
        if prima or re.search(r"(?i)\b(?:dura(?:no|ta)?|vale|valid[oaie]|valgono)\s+(?:\w+ ){0,2}$", accanto):
            try:
                fuori.append(f"{m['n'].lower()} {m['u'].lower()} {'prima di' if prima else 'dopo'} {giorno_scritto(g)} è {giorno_scritto(_sposta(g, -_numero(m['n']) if prima else _numero(m['n']), m['u']))}")
            except (ValueError, OverflowError):
                pass
    return fuori


_NASCITA = re.compile(r"(?i)\b(?:nat[oaie]|compi(?:o|e|ono|r[eàò]\w*)?|compleann[oi])\b")


def _stesso_giorno(g: date, anno: int) -> date:
    return date(anno, 2, 28) if (g.month, g.day) == (2, 29) and anno % 4 else g.replace(year=anno)


_DA_QUEL_GIORNO = re.compile(r"(?i)\b(?:non|sono|sto|è|e'|ho|mi fa|mi fanno|ha|manca\w*)\b[^.!?\n]{0,60}?\bda(?: ieri l'altro)?(?:l(?:la)?)? (?P<g>luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)\b(?: scors[oa])?(?!\s+(?:a|al|alla|prossim\w+|in poi)\b)")
_IN_FILA = ("lun", "mar", "mer", "gio", "ven", "sab", "dom")


def _da_quel_giorno(testo: str, oggi: date) -> str:
    """«Non parlo con nessuno da venerdì», scritto di mercoledì: sono cinque giorni, e l'AI ne contava tre (30/12/2026). "" se non lo dice."""
    if not (m := _DA_QUEL_GIORNO.search(testo)) or re.search(r"(?i)\A[^.!?\n]{0,30}\b(?:fino )?(?:a|al|alla) (?:luned|marted|mercoled|gioved|venerd|sabato|domenica)", testo[m.end():]):   # «da lunedi' alle 9 a mercoledi'» non arriva a oggi
        return ""
    n = (oggi.weekday() - _IN_FILA.index(m["g"][:3].lower())) % 7
    return f"da {giorno_scritto(oggi - timedelta(days=n))} a oggi sono passati {_giorni_scritti(n)}" if n > 1 else ""


# «Nato il dodici maggio del duemila»: l'anno a parole si perdeva, e i conti partivano dal maggio scorso (1/1/2027).
_ANNO_DETTO = re.compile(rf"(?i)(?<![a-zà-ÿ])((?:{'|'.join(MESI)}|nel|anno|dal|del)\s{{1,3}}(?:del\s{{1,3}})?)(duemila[a-zé]{{0,20}}|mille(?:sette|otto|nove)cento[a-zé]{{0,20}})(?![a-zà-ÿ]| ?(?:euro|lire|metri|person|abitant|volt|passi|pezzi))")

# «Il quindici agosto del novanta», «il 3 maggio dell'85» (1/1/2027)
_DECINE = "trenta|quaranta|cinquanta|sessanta|settanta|ottanta|novanta"
_ANNO_CORTO = re.compile(rf"(?i)((?<![a-zà-ÿ])(?:{'|'.join(MESI)})\s{{1,3}}del(?:l['’]|\s{{1,3}})['’]?)(\d\d|(?:{_DECINE})(?:uno|due|tré|tre|quattro|cinque|sei|sette|nove)?|(?:trent|quarant|cinquant|sessant|settant|ottant|novant)(?:uno|otto))(?![a-zà-ÿ\d]| ?(?:euro|%|per ?cento|metri|person))")


def anni_in_cifre(testo: str) -> str:
    from .conti_detti import _parola   # qui, perche' conti_detti si porta dietro strumenti
    testo = _ANNO_CORTO.sub(lambda m: m[1] + str(n + (1900 if n > 30 else 2000)) if (n := int(m[2]) if m[2].isdigit() else _parola(m[2].lower()) or 0) else m[0], testo)
    return _ANNO_DETTO.sub(lambda m: m[1] + str(n) if (n := _parola(m[2].lower())) and 1700 <= n <= 2100 else m[0], testo)


# «Ho letto 3/5 di un libro»: una parte, non il 3 maggio
_UNA_PARTE = re.compile(r"(?i)(?<![\d/])(?<!\bil )(?<!\bal )(?<!\bdal )(?<!\bdel )\b[1-9]\d?/[1-9]\d?(?= (?:di|d'|dei|degli|delle|del|della|dell')(?! ?(?:quest|20\d\d|prossim|scors)))")


def fatti(messaggio: str, adesso: datetime) -> list[str]:
    """I conti con date e ore utili per rispondere a questa domanda ([] se non ce ne sono). Ogni riga dice anche da dove parte
    il conto: se l'utente intendeva un'altra cosa, l'AI se ne accorge."""
    testo = _DAL_AL.sub(r"\1 \2 \5 \3 \4 \5", anni_in_cifre(" ".join((messaggio or "").split())[:700]))
    testo = _UNA_PARTE.sub("una parte", testo)
    if len(testo) <= 600 and (quanto := _da_quel_giorno(testo, adesso.date())):
        return [quanto]
    if not 8 <= len(testo) <= 600 or not re.search(r"(?i)\d|\bmezz(?:anotte|ogiorno)\b", testo) and not _DATA.search(testo) and not _A_FINE_MESE.search(testo) and not _LUNGA.search(testo) and not _DURATA.search(testo) and len(_ore(testo)) < 2:
        return []
    if ogni := _ogni_tanto(testo, adesso):
        return [ogni]
    ore = _ore(testo)
    dalle_alle = len(ore) == 2 and bool(re.search(r"(?i)\bdall[ae'’]", testo[max(0, ore[0][0] - 1):ore[0][1]]))
    if not _DOMANDA.search(testo) or not (dalle_alle or _CHIEDE_TEMPO.search(testo)):
        return []
    oggi, fuori = adesso.date(), []
    dette = _date(testo, oggi)
    precise = [d for d in dette if d[3] in ("precisa", "senza anno")]
    fuori += _tra_quanto(testo, oggi, dette)
    if not fuori:
        if len(precise) == 2 and re.search(r"(?i)\b(?:dal|dall['’]|da|tra|fra)\b", testo[:precise[0][0]]):
            a, b = precise[0][2], precise[1][2]
            if a > b and precise[0][3] == precise[1][3] == "senza anno":   # «dal 28 dicembre al 3 gennaio»: a cavallo di due anni, non 359 notti
                a, b = (_stesso_giorno(a, a.year - 1), b) if b >= oggi else (a, _stesso_giorno(b, b.year + 1))
            a, b = sorted((a, b))
            n = (b - a).days
            fuori.append(f"da {giorno_scritto(a)} a {giorno_scritto(b)} passano {_giorni_scritti(n)}: {_conta(n, 'notte', 'notti')}, "
                         f"{_conta(n + 1, 'giorno', 'giorni')} contando il primo e l'ultimo")
        else:
            for da, a, g, _tipo in precise[:3]:
                n = (g - oggi).days
                quanto = "oggi" if not n else f"tra {_giorni_scritti(n)}" if n > 0 else f"{_giorni_scritti(-n)} fa"
                if abs(n) > 60:
                    quanto += f", cioè {_anni_mesi_giorni(min(g, oggi), max(g, oggi))}"
                if n < -60 and re.search(r"(?i)\bquanti mesi\b", testo):   # «quanti mesi ha?»: 7 anni, 7 mesi e 20 giorni sono 91 mesi
                    mesi = (oggi.year - g.year) * 12 + oggi.month - g.month
                    quanto += f"; in mesi sono {mesi - (_piu_mesi(g, mesi) > oggi)}"
                if n < -365 and _NASCITA.search(testo):  # «quanti anni ha?»: 75 giusti, e poi «al compleanno mancano 86 giorni», inventato (24/12/2026)
                    festa = next(d for anno in (oggi.year, oggi.year + 1) if (d := _stesso_giorno(g, anno)) >= oggi)
                    quanto += f"; {'oggi' if festa == oggi else ''} ne compie {festa.year - g.year}".replace(";  ", "; ") + ("" if festa == oggi else f" {giorno_scritto(festa)}, tra {_giorni_scritti((festa - oggi).days)}")
                nome = f"{testo[da:a]}, {giorno_scritto(g)}," if re.match(r"(?i)[a-z]", testo[da:a]) else giorno_scritto(g)
                fuori.append(f"{nome} {'è' if n >= 0 else 'era'} {quanto}")
    durate = [d for d in _durate(testo) if not any(o[0] < d[1] and d[0] < o[1] for o in ore)]
    if dalle_alle or len(ore) == 2 and _QUANTO_PASSA.search(testo):
        a, b = ore[0][2], ore[1][2]
        passano = (b - a) % 1440
        tolti = sum(d[2] for d in durate if re.search(r"(?i)\b(?:pausa|pranzo|meno|togli\w*|senza)\b", testo[max(0, d[0] - 30):d[1] + 25]))
        fuori.append(f"dalle {a // 60:02d}:{a % 60:02d} alle {b // 60:02d}:{b % 60:02d}{' del giorno dopo' if b <= a else ''} passano {_durata_scritta(passano)}"
                     + (f", meno {_durata_scritta(tolti)} di pausa fa {_durata_scritta(passano - tolti)}" if 0 < tolti < passano else ""))
    elif len(ore) == 1 and durate:
        inizio, quanto = ore[0][2], sum(d[2] for d in durate)
        giorno = next((d[2] for d in dette), None)
        base = datetime.combine(giorno or oggi, datetime.min.time()) + timedelta(minutes=inizio)
        verso, conti = _verso(testo, ore[0][0]), []
        for segno, parola in ((1, "più"), (-1, "meno")):
            if verso in (0, segno):
                t = base + segno * timedelta(minutes=quanto)
                quando = _quando(t) if giorno else f"le {t:%H:%M}" + (" del giorno dopo" if t.date() > base.date() else " del giorno prima" if t.date() < base.date() else "")
                conti.append(f"{base:%H:%M} {parola} {_durata_scritta(quanto)} fa {quando}")
        fuori.append(conti[0] if verso else f"{conti[0]}; {conti[1]} (vale quello che serve a questa domanda)")
    elif len(ore) == 1 and not durate and not dette and re.search(r"(?i)\bmanca(?:no)?\b", testo):
        ora_adesso = adesso.hour * 60 + adesso.minute
        fuori.append(f"dalle {adesso:%H:%M} di adesso alle {ore[0][2] // 60:02d}:{ore[0][2] % 60:02d}{' di domani' if ore[0][2] <= ora_adesso else ''} "
                     f"passano {_durata_scritta((ore[0][2] - ora_adesso) % 1440)}")
    elif not ore and not fuori and len(durate) == 1 and re.search(r"(?i)\b(?:tra|fra)\s+(?:circa\s+)?$", testo[:durate[0][0]]):
        t = adesso.replace(tzinfo=None, second=0, microsecond=0)
        fuori.append(f"tra {_durata_scritta(durate[0][2])}, contando da adesso ({_quando(t)}), è {_quando(t + timedelta(minutes=durate[0][2]))}")
    return fuori[:4]


# ------------------------------------------------------------------------------- i termini delle schede, contati dalla data detta da lui
# «Entro 68 giorni», «almeno 90 giorni prima», «dopo 6 mesi»: di anni solo pochi, «dopo i 70 anni» e' un'eta'.
_TERMINE_DETTO = re.compile(
    rf"(?i)(?P<davanti>\b(?:entro|dopo|c['’]è tempo)\s+(?:(?:almeno|circa|altri|massimo|al massimo)\s+)?)?(?<![\w:.,/-])(?P<n>{_N})\s+(?P<u>giorn[oi]|settiman[ae]|mes[ei]|ann[oi])\b"
    r"(?P<lavorativi>\s+(?:lavorativ|feriali)\w*)?(?:\s+(?P<dietro>prima|dopo|success\w+|da(?:l|llo|lla|lle)?\b|dall['’]))?")
_FA = re.compile(rf"(?i)(?<![\w:.,/-])(?P<n>{_N})\s+(?P<u>giorn[oi]|settiman[ae]|mes[ei]|ann[oi])\s+fa\b")
_SCADE = re.compile(r"(?i)\b(?:scad\w+|termin\w+|finisc\w+|entro|in tempo|tardi|perde\w*|perso|prescri\w+|decad\w+)\b")

_PIU_DI = re.compile(r"(?i)\b(?:pi[uù] di|pi[uù] vecchi\w* di|oltre)\s*$")


def scadenze(messaggio: str, schede: str, adesso: datetime) -> str:
    """I termini scritti nelle schede contati dalla data che ha detto lui: «il permesso scade il 30 giugno 2027, quando chiedo il rinnovo?» e la scheda dice
    «90 giorni prima» -> giovedi' 1 aprile 2027. "" se non c'e' una data, o piu' di due."""
    testo = " ".join((messaggio or "").split())
    if not schede or not 8 <= len(testo) <= 600 or not (_DOMANDA.search(testo) or _SCADE.search(testo)):
        return ""
    oggi = adesso.date()
    precise = [d[2] for d in _date(testo, oggi)]
    # «Tre anni fa» non e' un giorno: con la data piena l'AI ha scritto «prescritto da giovedi' 24 dicembre 2020» (24/12/2026). Si dice il mese, col «circa».
    all_incirca = {g: m[0].lower() for m in _FA.finditer(testo) if m["u"][0].lower() in "am" and (g := _sposta(oggi, -_numero(m["n"]), m["u"])) not in precise}
    date_sue = list(dict.fromkeys(precise + [_sposta(oggi, -_numero(m["n"]), m["u"]) for m in _FA.finditer(testo)]))
    if _NASCITA.search(testo):   # «sono nato 70 anni fa»: i termini della scheda non partono da li'
        date_sue = [g for g in date_sue if (oggi - g).days < 5000]
    if not 1 <= len(date_sue) <= 2:
        return ""
    termini, soglie = {}, {}
    for m in _TERMINE_DETTO.finditer(schede):
        n, u, dietro = _numero(m["n"]), m["u"].lower(), (m["dietro"] or "").lower()
        if m["lavorativi"] or not (m["davanti"] or dietro) or n != int(n) or not 0 < n <= (10 if u[0] == "a" else 400):
            continue
        if dietro == "prima" and _PIU_DI.search(schede[max(0, m.start() - 15):m.start()]):
            soglie[n, u[0]] = (int(n), u)   # «i consumi di piu' di 2 anni prima»: non e' un termine da contare, e' quanto e' vecchio
            continue
        termini.setdefault((n, u[0], -1 if dietro == "prima" else 1), (int(n), u))
    righe = []
    for g in date_sue:
        conti, passati = [], 0
        if g in all_incirca:
            for (n, _, verso), (quanti, u) in list(termini.items())[:8]:
                try:
                    quando = _sposta(g, verso * n, u)
                except (ValueError, OverflowError):
                    continue
                margine = 200 if all_incirca[g].split()[-2][0] == "a" else 20   # «un anno fa» puo' voler dire dieci mesi o quattordici
                passati += (oggi - quando).days > margine
                conti.append(f"{quanti} {u} {'prima' if verso < 0 else 'dopo'} è circa {MESI[quando.month - 1]} {quando.year}"
                             + (" (già passato)" if (oggi - quando).days > margine else " (non ancora)" if (quando - oggi).days > margine else " (proprio adesso: conta il giorno preciso)"))
            if passati == len(conti) > 1:
                conti = ["tutti i termini di qui sopra sono già passati"]
            if conti:
                righe.append(f"«{all_incirca[g]}» è circa {MESI[g.month - 1]} {g.year}: " + "; ".join(conti))
            righe += [f"«{all_incirca[g]}» è {'più' if _sposta(oggi, -n, u) > g else 'meno'} dei {quanti} {u} detti qui sopra" for (n, _), (quanti, u) in list(soglie.items())[:2]]
            continue
        for (n, _, verso), (quanti, u) in list(termini.items())[:8]:
            try:
                quando = _sposta(g, verso * n, u)
            except (ValueError, OverflowError):
                continue
            conti.append(f"{quanti} {u} {'prima' if verso < 0 else 'dopo'} è {giorno_scritto(quando)}" + (" (già passato)" if quando < oggi else ", cioè oggi" if quando == oggi else ""))
        if conti:
            righe.append(f"partendo da {giorno_scritto(g)}: " + "; ".join(conti))
        if g < oggi:
            righe += [f"{giorno_scritto(g)} è {'più' if _sposta(oggi, -n, u) > g else 'meno'} di {quanti} {u} fa" for (n, _), (quanti, u) in list(soglie.items())[:2]]
    fine = ("Il giorno preciso non lo sai: di' «circa», o quanto tempo è passato, e mai una data piena" if all(g in all_incirca for g in date_sue) else
            "Se la data da cui partono è quella detta dall'utente, scrivi il giorno preciso preso da qui, senza rifare il conto")
    return (f"\n\n[Nota dell'app, i termini di qui sopra contati da un programma sul calendario, {'. E '.join(righe)}. {fine}; quelli che non c'entrano lasciali perdere.]") if righe else ""


# ------------------------------------------------------------------------------------------- lo strumento «calcola» con le date
_MOMENTO = re.compile(
    r"(?i)\b(?:(?P<iso>\d{4}-\d{1,2}-\d{1,2})|(?P<g>\d{1,2})/(?P<m>\d{1,2})/(?P<a>\d{4})|(?P<parola>oggi|adesso|domani|ieri|dopodomani|today|now|tomorrow))(?:\b|(?=T\d))"
    r"(?:\s*+(?:T|,?\s*+(?:alle\s++|ore\s++|at\s++)?)(?P<h>\d{1,2})[:.](?P<mm>\d{2})(?::\d{2})?\b)?(?:Z|\+00:00)?|\b(?P<h2>[01]?\d|2[0-4]):(?P<mm2>[0-5]\d)\b")
_UNITA_TEMPO = {"minut": 1, "min": 1, "m": 1, "or": 60, "h": 60, "hour": 60, "giorn": 1440, "gg": 1440, "g": 1440, "d": 1440, "day": 1440, "settiman": 10080, "sett": 10080,
                "week": 10080, "w": 10080}
_TERMINE = re.compile(r"(?i)^(?P<n>[\d.,()*/x×\s+-]*?)\s*\*?\s*(?P<u>minut[oi]?|minutes?|min|m|or[ae]|h|hours?|giorn[oi]|gg|g|d|days?|settiman[ae]|sett|weeks?|w|mes[ei]|months?|ann[oi]|"
                      r"years?)\s*(?:[*x×]\s*(?P<n2>[\d.()+\-*/\s]+))?$")
_SEGNI = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
COME_SI_SCRIVE = "Per date e ore scrivi per esempio «2026-12-22 14:00 + 14*8 ore», «2027-08-15 - 2026-12-22» o «22:40 + 7 ore + 35 minuti»."


def _prodotto(t: str) -> float:
    """Il numero davanti all'unita': «14*8», «(15-1)*8», «7». Solo cifre, parentesi e + - * /."""
    def vale(nodo) -> float:
        if isinstance(nodo, ast.Constant) and type(nodo.value) in (int, float):
            return float(nodo.value)
        if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, ast.USub):
            return -vale(nodo.operand)
        if isinstance(nodo, ast.BinOp) and type(nodo.op) in _SEGNI:
            return _SEGNI[type(nodo.op)](vale(nodo.left), vale(nodo.right))
        raise ValueError(t)
    if len(t) > 60:
        raise ValueError(t)
    return vale(ast.parse((t or "").replace("×", "*").replace("x", "*").replace(",", ".").strip(), mode="eval").body)


def _pezzi(t: str) -> list[tuple[int, str]]:
    """I termini di una somma, col loro segno; quello che sta tra parentesi resta insieme."""
    fuori, livello, inizio, segno = [], 0, 0, 1
    for i, c in enumerate(t):
        livello += (c == "(") - (c == ")")
        if c in "+-" and not livello and t[inizio:i].strip():
            fuori.append((segno, t[inizio:i].strip()))
            segno, inizio = (1 if c == "+" else -1), i + 1
    fuori.append((segno, t[inizio:].strip()))
    return fuori


def calcola(espressione: str, adesso: datetime | None = None) -> str | None:
    """Un conto con date o ore. None se nell'espressione non ce ne sono (ci pensa la calcolatrice dei numeri)."""
    testo = " ".join(re.sub(r"[\"'«»“”„`]", " ", espressione or "").replace("−", "-").replace("–", "-").split())   # «"2027-06-19 20:30" + 3 minuti»: dieci volte di fila «non riesco a leggerlo» (1/1/2027)
    adesso = (adesso or datetime.now()).replace(tzinfo=None, second=0, microsecond=0)
    if len(testo) > 200 or not _MOMENTO.search(testo):
        return None
    momenti: list[tuple[datetime, str]] = []

    def metti(m: re.Match) -> str:
        if m["h2"]:
            t, tipo = adesso.replace(hour=int(m["h2"]) % 24, minute=int(m["mm2"])), "ora"
        else:
            if m["parola"]:
                p = m["parola"].lower()
                t = adesso + timedelta(days={"domani": 1, "tomorrow": 1, "ieri": -1, "dopodomani": 2}.get(p, 0))
                tipo = "momento" if p in ("adesso", "now") else "giorno"
            else:
                anno, mese, giorno = (int(x) for x in m["iso"].split("-")) if m["iso"] else (int(m["a"]), int(m["m"]), int(m["g"]))
                t, tipo = datetime(anno, mese, giorno), "giorno"
            if m["h"]:
                t, tipo = t.replace(hour=int(m["h"]) % 24, minute=int(m["mm"])), "momento"
            elif tipo == "giorno":
                t = t.replace(hour=0, minute=0)
        momenti.append((t, tipo))
        return f"§{len(momenti) - 1}§"

    try:
        segnato = _MOMENTO.sub(metti, testo)
        segnato = re.sub(r"(?i)(\d+)\s*h\s*(\d{1,2})\s*(?:m|min|minuti)?\b", r"\1h + \2min", segnato)  # «7h35»
        segnato = re.sub(r"(?i)\(\s*([\d.,]+)\s*([a-z]+)\s*\)", r"\1 \2", segnato)  # «14*(8 ore)»
        segnato = re.sub(r"(?i)\b(ore?|h|giorni?|settiman[ae]|mes[ei]|ann[oi])\s+e\s+(?=\d)", r"\1 + ", segnato)  # «7 ore e 35 minuti»
        dopo_segno = 1
        base: tuple[datetime, str] | None = None
        meno: datetime | None = None
        for segno, pezzo in _pezzi(segnato):
            dopo_segno = segno
            if m := re.fullmatch(r"\(?§(\d+)§\)?", pezzo):
                if base is None and dopo_segno == 1:
                    base = momenti[int(m[1])]
                elif meno is None and dopo_segno == -1 and base:
                    meno = momenti[int(m[1])][0]
                else:
                    raise ValueError(pezzo)
                continue
            m = _TERMINE.match(" ".join(pezzo.split())[:160])
            if not m or not base:
                raise ValueError(pezzo)
            n, u = segno * _prodotto(m["n"]) * _prodotto(m["n2"] or "1"), m["u"].lower()
            if u.startswith(("mes", "mon")):
                base = (_piu_mesi(base[0], round(n)), base[1])
            elif u.startswith(("ann", "year")):
                base = (_piu_mesi(base[0], round(n * 12)), base[1])
            else:
                minuti = next(v for k, v in sorted(_UNITA_TEMPO.items(), key=lambda x: -len(x[0])) if u.startswith(k)) * n
                base = (base[0] + timedelta(minutes=minuti), "momento" if base[1] == "giorno" and minuti % 1440 else base[1])
        if not base:
            raise ValueError(testo)
    except (ValueError, OverflowError, SyntaxError, ZeroDivisionError, TypeError, StopIteration):
        return "Non riesco a leggere questo conto con date o ore. " + COME_SI_SCRIVE
    t, tipo = base
    if meno is not None:
        minuti = round((t - meno).total_seconds() / 60)
        if tipo == "ora" and minuti < 0:
            minuti += 1440  # dalle 22:40 alle 6:15: del giorno dopo
        if minuti % 1440:
            esito = _durata_scritta(minuti) + (f" ({abs(minuti) / 60:g} ore)" if abs(minuti) > 1440 and not minuti % 30 else "")
        else:
            esito = _giorni_scritti(abs(minuti) // 1440)
            if abs(minuti) > 60 * 1440:
                esito += f", cioè {_anni_mesi_giorni(min(t, meno).date(), max(t, meno).date())}"
        return f"{testo} = {'meno ' if minuti < 0 else ''}{esito}"
    if tipo == "ora":
        if len(_pezzi(segnato)) == 1:
            return None  # un'ora da sola: non c'e' niente da contare
        n = (t.date() - adesso.date()).days
        return f"{testo} = {t:%H:%M}" + ("" if not n else " del giorno dopo" if n == 1 else " del giorno prima" if n == -1 else f" ({n:+d} giorni)")
    return f"{testo} = {giorno_scritto(t)}" + (f" alle {t:%H:%M}" if tipo == "momento" else "")


# ------------------------------------------------------------------------------------- l'ora di un promemoria: detta o scelta?
_ORA_IN_ALTRE_LINGUE = re.compile(
    r"(?i)\b(?:at|by|around|before|after|a las?|sobre las?|às?|as|à|vers|um|gegen|bis|ab|om|kl\.?|la ora|o)\s*\d{1,2}\b|\b\d{1,2}\s*(?:h|am|pm|a\.m|p\.m|uhr|heures?|horas?|o['’]clock)\b|"
    r"\b(?:noon|midnight|midday|mediod[ií]a|medianoche|midi|minuit|mittag|mitternacht|meio-dia|meia-noite)\b|"
    r"\b(?:in|en|dans|dentro de|em|daqui a)\s+(?:an?|una?|uma?|une?|eine[rmn]?|\d+)\s+(?:hour|minute|hora|minuto|heure|stunde|half)|\bhalf an hour\b|"
    r"\b(?:at|a las|às|à|um)\s+(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|"
    r"deux|trois|quatre|cinq|sept|huit|neuf|dix|onze|zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|elf|zwölf|duas|três|quatro|sete|oito|nove|dez)\b")
_FRA_POCO = re.compile(rf"(?i)\b(?:tra|fra|entro)\s+(?:circa\s+)?(?:mezz|un['’]?\s?or|(?:{_N}|poch[ie]|qualche|un paio di|un po['’]? di)\s*(?:minut|or[ae]\b|second|h\b|min\b))|\bfra un quarto\b|\btra un quarto\b|"
                       r"\b(?:adesso|subito)\b")
_LINGUE_LETTE = re.compile(r"(?i)\b(?:il|lo|gli|che|di|per|domani|ricorda\w*|promemoria|avvis\w+|svegli\w+|chiam\w+|stasera|settimana|"
                           r"the|me|my|remind\w*|tomorrow|recu[eé]rda\w*|ma[nñ]ana|rappelle\w*|demain|erinner\w*|morgen|lembr\w+|amanh[aã])\b")


def ora_scelta_da_jack(adesso_detto: str, prima: list[str], scelta: datetime) -> bool | None:
    """L'ora di questo promemoria l'ha scelta Jack? adesso_detto = il messaggio dell'utente; prima = quello che si sono detti
    subito prima, tutti e due («te lo ricordo alle 9?» «si'»: l'ora l'utente l'ha accettata). None: non si capisce, la lingua
    non e' tra quelle che si leggono qui."""
    detto = adesso_detto or ""
    if _ore(detto) or _DURATA.search(detto) or _FRA_POCO.search(detto) or _ORA_IN_ALTRE_LINGUE.search(detto):
        return False
    # Un numero uguale all'ora scelta: «9», «9.30», «alle nove» storpiato dalla dettatura o in un'altra lingua.
    if any(int(n) in (scelta.hour, scelta.hour % 12 or 12) for n in re.findall(r"(?<![\d/.,-])\d{1,2}(?![\d/-])", detto)):
        return False
    if any(m == scelta.hour * 60 + scelta.minute for t in prima for _a, _b, m in _ore(t or "")):
        return False
    return True if _LINGUE_LETTE.search(detto) else None


# ------------------------------------------------------------------------------------------- il giorno e la data vanno d'accordo
_GIORNO_E_DATA = re.compile(rf"(?i)\b(?P<giorno>{'|'.join(GIORNI)}|lunedi|martedi|mercoledi|giovedi|venerdi)(?P<in_mezzo>[*_]{{0,3}},?[*_]{{0,3}} [*_]{{0,3}}(?:il |l['’])?[*_]{{0,3}})(?P<n>\d{{1,2}})"   # «sabato **3 gennaio 2027»: il grassetto comincia dalla data (30/12/2026)
                            rf"(?P<resto>°? (?P<mese>{'|'.join(MESI)})(?: (?P<anno>\d{{4}}))?|/(?P<m>\d{{1,2}})(?:/(?P<a>\d{{4}}))?)(?![\d/])")
_ALTRI_ANNI = re.compile(r"\b(?:1\d|20)\d\d\b")
# «6 gen 2027 | chiude lunedì 6», «3-5 gennaio (sabato-lunedì)», «venerdì 2 e sabato 3 gennaio»: il mese non e' attaccato al giorno, ma sta scritto li' accanto (AI vera, 30/12/2026).
_NOME_DEL_GIORNO = rf"(?:{'|'.join(GIORNI)}|lunedi|martedi|mercoledi|giovedi|venerdi)"
_IL_MESE = rf"(?:{'|'.join(f'{x[:3]}(?:{x[3:]})?' for x in MESI)})"
_GIORNO_E_NUMERO = re.compile(rf"(?i)\b(?P<giorno>{_NOME_DEL_GIORNO})(?P<in_mezzo>[*_]{{0,3}} [*_]{{0,3}})(?P<n>3[01]|[12]\d|0?[1-9])(?![\w/°º%€]|[.,:]\d|[*_]{{0,3}}\s{{1,3}}(?:{_IL_MESE}\b|euro|ore|or[ae]\b|person|min|anni|post))")
_UNA_DATA = re.compile(rf"(?i)(?<![\d/.,:])(?P<n>3[01]|[12]\d|0?[1-9])°?\s{{1,3}}(?P<mese>{_IL_MESE})\b\.?(?:\s{{1,3}}(?P<anno>20\d\d))?")
_E_L_ALTRO = re.compile(rf"(?i)[*_]{{0,3}}(?:\s{{0,3}}(?:,|[-–]|\be\b|\bo\b|\ba\b|\bal?\b)\s{{0,3}}[*_]{{0,3}}{_NOME_DEL_GIORNO}[*_]{{0,3}} [*_]{{0,3}}(?P<n>\d{{1,2}})(?!\d)[*_]{{0,3}}){{1,3}}\s{{1,3}}(?P<mese>{_IL_MESE})\b\.?(?:\s{{1,3}}(?P<anno>20\d\d))?")
_DA_A_COI_GIORNI = re.compile(rf"(?i)(?<![\d/.,:-])(?P<da>\d{{1,2}})(?:\s?[-–]\s?|\s(?:al|e)\s)(?P<a>\d{{1,2}})\s{{1,3}}(?P<mese>{_IL_MESE})\b(?:\s{{1,3}}(?P<anno>20\d\d))?(?P<fra>[^\n.;|()]{{0,60}})\((?P<g1>{_NOME_DEL_GIORNO})(?P<sep>\s?[-–]\s?|\s(?:e|a|al|o)\s)(?P<g2>{_NOME_DEL_GIORNO})\)")


def _che_giorno_e(oggi: date, n: str, mese: str, anno: str | None) -> date | None:
    """La data con quel numero e quel mese, la piu' vicina a oggi se non c'e' l'anno."""
    quale, tutte = next(i for i, x in enumerate(MESI) if x[:3] == mese.lower()[:3]) + 1, []
    for a in ((int(anno),) if anno else (oggi.year - 1, oggi.year, oggi.year + 1)):
        try:
            tutte.append(date(a, quale, int(n)))
        except ValueError:   # il 31 giugno
            pass
    return min(tutte, key=lambda d: abs((d - oggi).days)) if tutte else None


def _col_mese_accanto(risposta: str, chiesto: str, oggi: date, lette: str) -> str:
    """I giorni della settimana sbagliati quando il mese sta poco lontano. Quelli che ha detto l'utente, e quelli scritti cosi' nelle pagine, restano."""
    def nome(d: date, com_era: str) -> str:
        return GIORNI[d.weekday()].capitalize() if com_era[0].isupper() else GIORNI[d.weekday()]

    def suo(giorno: str) -> bool:
        return re.search(rf"\b{giorno.lower()[:-1]}", chiesto) is not None

    def coi_giorni(m: re.Match) -> str:
        da, a = (_che_giorno_e(oggi, m[x], m["mese"], m["anno"]) for x in ("da", "a"))
        if not da or not a or suo(m["g1"]) or suo(m["g2"]) or m[0].lower() in lette or abs((da - oggi).days) > 300:
            return m[0]
        return m[0][:m.start("g1") - m.start()] + nome(da, m["g1"]) + m["sep"] + nome(a, m["g2"]) + ")"

    def riga(testo: str) -> str:
        if not _GIORNO_E_NUMERO.search(testo):
            return testo
        date_scritte: dict[int, set] = {}
        for d in _UNA_DATA.finditer(testo):
            date_scritte.setdefault(int(d["n"]), set()).add((d["mese"].lower()[:3], d["anno"]))

        def giusto(m: re.Match) -> str:
            quali = date_scritte.get(int(m["n"]), set())
            if len({mese for mese, _ in quali}) == 1:
                mese, anno = next(iter(quali))[0], next((a for _, a in quali if a), None)
            elif not quali and (dopo := _E_L_ALTRO.match(testo, m.end())) and int(dopo["n"]) > int(m["n"]):   # «venerdì 2 e sabato 3 gennaio»
                mese, anno = dopo["mese"], dopo["anno"]
            else:
                return m[0]
            d = _che_giorno_e(oggi, m["n"], mese, anno)
            if not d or abs((d - oggi).days) > 300 or suo(m["giorno"]) or _giorno_scritto(m["giorno"].lower(), m["n"], mese, lette):
                return m[0]
            return nome(d, m["giorno"]) + m["in_mezzo"] + m["n"]
        return _GIORNO_E_NUMERO.sub(giusto, testo)

    return "\n".join(riga(r) if len(r) < 4000 else r for r in _DA_A_COI_GIORNI.sub(coi_giorni, risposta).split("\n"))


_A_META = re.compile(
    rf"(?i)(?<![\w/.,:-])(?:(?P<sett>{'|'.join(g[:-1] + '[iì]' if g.endswith('ì') else g for g in GIORNI)})\s+(?:il\s+)?|(?P<prima>(?:entro |per |fino a|prima de)?(?:il|l['’]|dal|dall['’]|al|all['’]|del|dell['’]|giorno)\s*))"
    rf"(?P<n>3[01]|[12]\d|0?[1-9])(?:°|º)?(?:\s+(?P<mese>{'|'.join(MESI)})|/(?P<m>1[0-2]|0?[1-9]))?(?![\w/°º%€]|[.,:]\d|\s*(?:[%€x×]|per cento|percento|per mille|euro|piano|gradi|ore\b|or[ae]\b|anni|ann[oi]\b|min|giorn|mes[ei]\b|"
    r"settiman|person|volt[ea]|metr|litr|gramm|kg|km|cm|mm|gb|post[oi]\b|binari|capitol|punt[oi]\b|articol|comma|righe|parole|pagin|figli|bambin|ragazz|ospit|20\d\d|"
    rf"(?:{'|'.join(MESI)})\b))")
_SI_SCRIVE = re.compile(r"(?i)\b(?:scriv|riscriv|sistem|riordin|prepar|avvis|cartell|messagg|e?-?mail\b|letter|reclam|comunic|calendari|programm|scadenz|list[ae]\b|elenc|agenda|invit|post\b|annunc|corregg|migliora|volantin|verbale|riassu|rispond)")


_SOLO_UN_LEGAME = re.compile(r"(?i)\s*(?:,|e|o|oppure|, ?(?:e|o|poi)|fino)?\s*")


_NUMERATI = re.compile(r"(?i)\b(?:numerat[aeio]|numeri|numbered|pagin[ae]|capitol[oi]|eserciz(?:io|i)|stanz[ae]|camer[ae]|tavol[oi]|post[oi]|righ?[ae]|domand[ae]|punt[oi])\s(?:che vanno\s|vanno\s)?$|\bnumerat[aeio]\b[^.;!?]{0,25}$")


def giorni_a_meta(messaggio: str, adesso: datetime) -> list[str]:
    """I giorni detti senza mese o senza anno in un testo da scrivere o da sistemare: il prossimo, e quello gia' passato.
    «Dal 3 al 28 febbraio», «il 3 e il 10 marzo»: il mese si dice una volta sola, in fondo, e vale anche per quelli prima."""
    testo = " ".join((messaggio or "")[:1500].split())
    if not _SI_SCRIVE.search(testo):
        return []
    oggi, fuori, trovati = adesso.date(), {}, list(_A_META.finditer(testo))
    mesi = [MESI.index(m["mese"].lower()) + 1 if m["mese"] else int(m["m"] or 0) for m in trovati]
    legati = [bool(_SOLO_UN_LEGAME.fullmatch(testo[a.end():b.start()])) for a, b in zip(trovati, trovati[1:])]
    for k in range(len(legati) - 1, -1, -1):
        if legati[k] and not mesi[k] and mesi[k + 1]:  # «dal 28 al 3 gennaio»: il 28 e' di dicembre
            mesi[k] = mesi[k + 1] if int(trovati[k]["n"]) < int(trovati[k + 1]["n"]) else (mesi[k + 1] - 2) % 12 + 1

    def cerca(k: int, da: date, passo: int):
        m = trovati[k]
        sett = next((i for i, g in enumerate(GIORNI) if m["sett"] and g[:3] == m["sett"].lower()[:3]), None)
        for _ in range(370 if sett is None else 1100):
            if da.day == int(m["n"]) and mesi[k] in (0, da.month) and sett in (None, da.weekday()):
                return da
            da += timedelta(days=passo)
        return None
    k = -1
    while (k := k + 1) < len(trovati) and len(fuori) < 5:
        m, dopo, prima = trovati[k], cerca(k, oggi, 1), cerca(k, oggi - timedelta(days=1), -1)
        if _NUMERATI.search(testo[max(0, m.start() - 60):m.start()].rstrip() + " "):   # «16 alberi, numerati dall'1 al 16»: non sono giorni (27/12/2026)
            k += k < len(legati) and legati[k]
            continue
        inizia, finisce = (m["prima"] or "").lower().startswith("dal"), k < len(legati) and legati[k] and (trovati[k + 1]["prima"] or "").lower().startswith("al")
        if inizia and finisce:  # un periodo: la fine si conta dall'inizio, se no «dal 20 al 28» finisce prima di cominciare
            detto, k = testo[m.start():trovati[k + 1].end()].strip(), k + 1
            stesso_mese = int(m["n"]) < int(trovati[k]["n"])
            va = ["" if not a or not (b := cerca(k, a, 1)) or stesso_mese and b.month != a.month else f"da {giorno_scritto(a)} a {giorno_scritto(b)}" for a in (dopo, prima)]
            if va[0]:
                fuori.setdefault(detto.lower(), f"«{detto}»: il prossimo va {va[0]}" + (f", quello prima andava {va[1]}" if va[1] else ""))
            continue
        detto = re.sub(r"(?i)^(?:entro|per|fino|prima)\s+", "", m[0].strip())
        if not dopo or detto.lower() in fuori:
            continue
        if m["sett"] and (dopo - oggi).days <= 62:  # «lunedì 4»: ce n'e' uno solo vicino
            fuori[detto.lower()] = f"«{detto}» è {giorno_scritto(dopo)}"
        else:
            fuori[detto.lower()] = f"«{detto}»: il prossimo è {giorno_scritto(dopo)}" + (f", quello passato era {giorno_scritto(prima)}" if prima else "")
    return list(fuori.values())


_GIORNO_MESE_ANNO = re.compile(rf"(?<!\d)(?P<n>[12]?\d|3[01])(?P<fra>°? )(?P<mese>{'|'.join(MESI)}) (?P<anno>20\d\d)(?!\d)", re.I)
_SI_VA = re.compile(r"\b(?:tren[oi]|aere[oi]|vol[oi]|volare|traghett[oi]|pullman|autobus|bus|bigliett[oi]|hotel|albergh?[oi]|b&b|dormire|nott[ei]|prenot\w+|viaggi\w*|part(?:o|ire|iamo|enza)|andare|vado|andiamo|meteo|previsioni|concert[oi]|partita|spettacol[oi]|mostr[ae]|event[oi]|ristorant\w+|cena|noleggi\w+|vacanz\w+)\b", re.I)
# «La prima settimana di agosto», e la risposta: «chiedi un preventivo con date esatte (es. 3–10 agosto 2025)». Solo una data d'esempio o di prenotazione: «prezzi aggiornati al 10 agosto 2025» resta (30/12/2026).
_DATA_DA_PRENOTARE = re.compile(r"(?:\bes\.|\besempio|\bdate(?: esatte| precise)?|\bcheck-?(?:in|out)|\bsettimana)[\s:(«\"]{0,4}(?:\d{1,2}\s?(?:[-–/]|al(?:l')?|e)\s?)?$|\bdal(?:l')?\s?\d{1,2}°?\s?al(?:l')?\s?$", re.I)
_E_PASSATO = re.compile(r"\b(?:ho|abbiamo|ha|hanno|hai|sono|siamo|era|erano|ero|eravamo|fu|sei) (?:\w+ ){0,2}?(?:\w+(?:at|ut|it)|pres|fatt|pers|vist|mess|rimast|spes|cors|sces|lett|scritt|dett|chiest|rott|vint)[oaie]\b|\b(?:era|erano|fu|successo|accadde|scorso|scorsa|passato|nat[oaie]|mort[oaie])\b", re.I)


def anno_giusto(risposta: str, chiesto: str, adesso: datetime, lette: str = "") -> str:
    """«Treno o aereo il 10 gennaio?», e il titolo diceva «per il 10 gennaio 2025»: chi non dice l'anno parla del prossimo (30/12/2026). Resta com'e' quella scritta cosi' nelle pagine lette, o se parla di una cosa passata."""
    if not risposta or not isinstance(chiesto, str) or not (m := _GIORNO_MESE_ANNO.search(risposta)) or not _SI_VA.search(chiesto) or _E_PASSATO.search(chiesto):
        return risposta
    oggi, suo, lette = adesso.date(), chiesto.lower(), (lette or "").lower()

    def a_posto(m: re.Match) -> str:
        n, mese, anno = int(m["n"]), m["mese"].lower(), int(m["anno"])
        riga = m.string[m.string.rfind("\n", 0, m.start()) + 1:(m.string + "\n").find("\n", m.end())].lower()
        if any(g[:-1] in riga for g in GIORNI):   # «il 12 gennaio 2026 è lunedì, e il lunedì è chiuso»: con l'anno giusto il resto non torna piu'
            return m[0]
        suo_mese = re.search(rf"\b{mese}\b(?! (?:del )?(?:19|20)\d\d)", suo) and not re.search(rf"\d°? {mese}\b", suo) and _DATA_DA_PRENOTARE.search(m.string[max(0, m.start() - 40):m.start()])
        if not (suo_mese or re.search(rf"(?<!\d){n}°? {mese}(?! (?:del )?(?:19|20)\d\d)", suo)) or _sta_scritto(m[0].lower(), lette) or not oggi.year - 3 <= anno <= oggi.year:
            return m[0]
        try:
            quando = date(anno, MESI.index(mese) + 1, n)
            prossima = min(d for a in (oggi.year, oggi.year + 1) if (d := date(a, MESI.index(mese) + 1, n)) >= oggi)
        except ValueError:   # il 29 febbraio, il 31 giugno
            return m[0]
        return m[0] if quando >= oggi else f"{m['n']}{m['fra']}{m['mese']} {prossima.year}"

    return _GIORNO_MESE_ANNO.sub(a_posto, risposta)


def _sta_scritto(data: str, lette: str) -> bool:
    """La data com'e', in quello che ha letto. «3 gennaio 2026» non e' «13 gennaio 2026»."""
    return data in lette and re.search(rf"(?<!\d){re.escape(data)}(?!\d)", lette) is not None


_TRE_LETTERE = frozenset(m[:3] for m in MESI)


def _giorno_scritto(giorno: str, n: str, mese: str, lette: str) -> bool:
    """«Venerdì 2», cosi' com'e', in quello che ha letto. Non «venerdì 22/01», e non «venerdì 2 ottobre» se qui si parla di gennaio: e «venerdì 2 e domenica 3 gennaio 2027» restava sbagliato (31/12/2026)."""
    return f"{giorno} {n}" in lette and any(not m[1] or m[1][:3] not in _TRE_LETTERE or m[1][:3] == mese.lower()[:3] for m in re.finditer(rf"(?<!\w){re.escape(giorno)} {n}(?!\d)(?:° ?)?(?: ([a-z]{{3,9}}))?", lette))


_DOMATTINA, _DOPO_DOMANI = re.compile(r"\bdomattina\b", re.I), re.compile(r"\b(?:dopo\s{1,3}domani|domani\s{1,3}l['’]\s?altro|posdomani)\b", re.I)


_AFTER_TOMORROW = re.compile(r"\b(?:(?:on|for)\s{1,3})?the day after tomorrow\b")   # tutto minuscolo: «The Day After Tomorrow» e' un film
_IN_VIAGGIO = re.compile(r"\b(?:hotels?|hostels?|b&b|rooms?|trains?|bus(?:es)?|coach(?:es)?|flights?|ferr(?:y|ies))\b", re.I)
_MONTHS = "January February March April May June July August September October November December".split()
_COL_ST = re.compile(rf"\b(?P<m>{'|'.join(_MONTHS)}|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)(?P<p>\.?)\s{{1,3}}(?:the\s{{1,3}})?(?P<g>[0-3]?\d)(?:st|nd|rd|th)\b|\b(?:the\s{{1,3}})?(?P<g2>[0-3]?\d)(?:st|nd|rd|th)\s{{1,3}}(?:of\s{{1,3}})?(?P<m2>{'|'.join(_MONTHS)})\b", re.I)


def giorni_in_chiaro(testo: str, oggi: date | None = None) -> str:
    """«Treno Bari Roma domattina» apriva i treni di oggi, e «un hotel a Rimini dopo domani» la notte di domani: gli stessi giorni, con le parole che qui capiscono tutti (31/12/2026).
    oggi: se c'e', «cheap hotel in Rome the day after tomorrow» diventa «… January 2»: anche per un motore di ricerca e' piu' chiaro."""
    come = lambda nuova: lambda m: nuova.capitalize() if m[0][0].isupper() else nuova  # noqa: E731
    if oggi and "after tomorrow" in testo and _IN_VIAGGIO.search(testo) and not re.search(r"\b(?:film|movie|trailer|streaming)\b", testo, re.I):
        g = oggi + timedelta(days=2)
        testo = _AFTER_TOMORROW.sub(f"{_MONTHS[g.month - 1]} {g.day}", testo)
    testo = _COL_ST.sub(lambda m: f"{m['m']}{m['p']} {m['g']}" if m["m"] else f"{m['m2']} {m['g2']}", testo)   # «on January 2nd»: «January 2» lo capiscono tutti, e con «2nd» i treni di quel giorno non li cercava nessuno
    return _DOMATTINA.sub(come("domani mattina"), _DOPO_DOMANI.sub(come("dopodomani"), testo))


_ACCANTO = {-1: "ieri", 0: "oggi", 1: "domani", 2: "dopodomani"}
_IL_SUO_GIORNO = rf"(?:(?:{'|'.join(g[:-1] + '[iì]' if g[-1] == 'ì' else g for g in GIORNI)})[*_]{{0,2}},?\s[*_]{{0,2}})?"
_ACCANTO_ALLA_DATA = re.compile(
    rf"(?i)(?<![\w'’])(?P<v>ieri|oggi|domani|dopodomani)(?P<mezzo>(?:\s(?:sera|mattina|pomeriggio|notte))?[*_]{{0,2}}(?:,\s|\s[(–—-]?\s?|\()(?:cioè\s)?[*_]{{0,2}}{_IL_SUO_GIORNO}(?:il\s)?)(?P<n>\d{{1,2}})°?\s(?P<m>{'|'.join(MESI)})\b(?:\s(?P<a>\d{{4}}))?|"
    rf"(?<![\d.,/-])(?P<n2>\d{{1,2}})°?\s(?P<m2>{'|'.join(MESI)})\b(?:\s(?P<a2>\d{{4}}))?(?P<mezzo2>[*_]{{0,2}}\s?\((?:cioè\s|quindi\s)?[*_]{{0,2}})(?P<v2>ieri|oggi|domani|dopodomani)(?=[*_]{{0,2}}[),;])")


def parola_giusta(risposta: str, chiesto: str, adesso: datetime) -> str:
    """«La prossima sarà domani 31 dicembre», e il 31 e' oggi: la parola veniva da una pagina scritta il giorno prima. «Sabato 2 gennaio (domani)», detto il 31: dopodomani. La data e' sicura, la parola no.
    Se la parola o la data le ha dette lui, o se sono parole di un altro fra virgolette, non si tocca niente. Non per un testo da mandare: «Oggi, 1 gennaio» si legge il primo (31/12/2026)."""
    suo, oggi = (chiesto or "").lower(), adesso.date()

    def a_posto(m: re.Match) -> str:
        c = "" if m["v"] else "2"
        parola, n, mese = m["v" + c].lower(), int(m["n" + c]), m["m" + c].lower()
        prima = m.string[m.string.rfind("\n", 0, m.start()) + 1:m.start()]
        if (re.search(rf"\b{parola}\b", suo) or re.search(rf"(?<!\d){n}(?!\d)", suo) or prima.lstrip()[:1] == ">" or prima.count("«") > prima.count("»")
                or prima.count("“") > prima.count("”") or prima.count('"') % 2):
            return m[0]
        try:
            data = min((date(a, MESI.index(mese) + 1, n) for a in ((int(m["a" + c]),) if m["a" + c] else (oggi.year - 1, oggi.year, oggi.year + 1))), key=lambda d: abs((d - oggi).days))
        except ValueError:   # il 31 giugno
            return m[0]
        giusta = _ACCANTO.get((data - oggi).days)
        if not giusta or giusta == parola:
            return m[0]
        da = m.start("v" + c) - m.start()
        return m[0][:da] + (giusta.capitalize() if m["v" + c][0].isupper() else giusta) + m[0][da + len(parola):]
    return _ACCANTO_ALLA_DATA.sub(a_posto, risposta) if isinstance(risposta, str) else risposta


def giorni_giusti(risposta: str, chiesto: str, adesso: datetime, lette: str = "", coi_file: bool = False) -> str:
    """«Venerdì 26 dicembre 2026», ma il 26 e' sabato: le AI sbagliano spesso l'uno o l'altro. Se il giorno l'ha detto l'utente («la nonna lo
    prende venerdì») si corregge la data, se no il giorno. Quello che ha scritto lui per intero non si tocca, e nemmeno gli anni lontani e
    quello che sta scritto cosi' nelle pagine lette (lette: una notizia dell'anno scorso, senza l'anno). coi_file: in Jack Code quello che ha letto puo' essere un file dell'utente, e
    «sabato 3 gennaio 2027», se nel file c'e' scritto cosi', si riporta com'e', anno compreso."""
    if not risposta or not any(g[:3] in risposta.lower() for g in GIORNI):
        return risposta
    oggi, suo, lette = adesso.date(), (chiesto or "").lower(), (lette or "").lower()
    lontani = any(int(a) not in (oggi.year, oggi.year + 1) for a in _ALTRI_ANNI.findall(risposta))

    def a_posto(m: re.Match) -> str:
        scritto = next(i for i, g in enumerate(GIORNI) if g[:3] == m["giorno"].lower()[:3])
        anno = int(m["anno"] or m["a"] or 0)
        if (coi_file or not anno) and _sta_scritto(re.sub(r"[*_]", "", m[0]).lower(), lette):
            return m[0]
        if anno and anno not in (oggi.year, oggi.year + 1) or not anno and lontani:
            return m[0]
        mese = MESI.index(m["mese"].lower()) + 1 if m["mese"] else int(m["m"])
        possibili = []
        for a in ((anno,) if anno else (oggi.year - 1, oggi.year, oggi.year + 1)):
            try:
                possibili.append(date(a, mese, int(m["n"])))
            except ValueError:   # il 29 febbraio, il 31 giugno
                pass
        if not possibili:
            return m[0]
        # Senza l'anno conta la data piu' vicina a oggi («Natale era venerdì 25 dicembre», detto il 2 gennaio). Se e' lontana puo' essere l'ultima passata o la
        # prossima: basta che torni con una delle due («Pasqua è caduta domenica 5 aprile»).
        data = min(possibili, key=lambda d: abs((d - oggi).days))
        if not anno and abs((data - oggi).days) > 60 and scritto in {max((d for d in possibili if d < oggi), default=data).weekday(),
                                                                       min((d for d in possibili if d >= oggi), default=data).weekday()}:
            return m[0]
        l_ha_detto = re.search(rf"\b{GIORNI[scritto][:-1]}[iì]?", suo) is not None
        if data.weekday() == scritto or l_ha_detto and re.search(rf"(?<!\d){int(m['n'])}(?!\d)", suo):
            return m[0]
        if not l_ha_detto:
            giusto = GIORNI[data.weekday()]
            return m[0].replace(m["giorno"], giusto.capitalize() if m["giorno"][0].isupper() else giusto, 1)
        sua = oggi + timedelta(days=(scritto - oggi.weekday()) % 7)  # il prossimo, oggi compreso
        if abs((sua - data).days) > 7:
            return m[0]
        if m["mese"]:
            resto = f" {MESI[sua.month - 1]}" + (f" {sua.year}" if m["anno"] else "")
        else:
            resto = f"/{sua.month:0{len(m['m'])}d}" + (f"/{sua.year}" if m["a"] else "")
        return f"{m['giorno']}{m['in_mezzo']}{sua.day}{resto}"

    return _GIORNO_E_DATA.sub(a_posto, risposta if lontani else _col_mese_accanto(risposta, suo, oggi, lette))
