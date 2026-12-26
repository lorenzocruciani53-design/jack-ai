"""Le versioni dello stesso documento: quale ha ancora tutto, e come si rimette al posto di quello di adesso (25/12/2026).

«Nel file dei ricordi ho cancellato dei capitoli e poi ho salvato. Nella cartella Copie ci sono le versioni dei giorni scorsi: rimettimi l'ultima che ha ancora tutti e dieci i capitoli.»
Un'AI vera ha scelto quella del 20 dicembre, a cui ne mancava uno: la giusta era del 17. Poi «copia» l'ha messa accanto con un altro nome, e il testo l'ha riscritto a mano, male. Adesso:
- quando si leggono piu' versioni dello stesso documento il confronto lo fa il programma: quali titoli numerati ha ognuna (Capitolo 1-10, Articolo, Fattura n.…), quali mancano, qual e'
  l'ultima completa;
- se le deve rimettere e non le ha lette tutte, le legge l'app;
- la versione sbagliata non si mette, il testo non si riscrive a mano: c'e' «copia» con «sostituisci», che tiene da parte quello di prima.
Solo regole. Il contenuto lo mette il PC (file_pc._al_posto_di); la conferma resta quella di «sostituisci»."""
from __future__ import annotations

import datetime
import json
import re

from . import date_campo, nomi_da_esempio, numeri_in_ordine
from .quale_riga import liscio

_I = re.IGNORECASE
_UNITA = {p: n for n, voci in enumerate((
    "", "uno primo prima one first eins erste erstes un premier première premiere primero primeira primeiro i", "due secondo seconda two second zwei zweite zweites deux deuxième deuxieme dos segundo segunda dois ii",
    "tre terzo terza three third drei dritte drittes trois troisième troisieme tres tercero tercera três terceiro iii", "quattro quarto quarta four fourth vier vierte viertes quatre quatrième quatrieme cuatro cuarto quatro iv",
    "cinque quinto quinta five fifth fünf fünfte fünftes cinq cinquième cinquieme cinco v", "sei sesto sesta six sixth sechs sechste sixième sixieme seis sexto vi", "sette settimo settima seven seventh sieben siebte sept septième septieme siete séptimo sete sétimo vii",
    "otto ottavo ottava eight eighth acht achte huit huitième huitieme ocho octavo oito oitavo viii", "nove nono nona nine ninth neun neunte neuf neuvième neuvieme nueve noveno ix", "dieci decimo decima ten tenth zehn zehnte dix dixième dixieme diez décimo dez x",
    "undici undicesimo undicesima eleven eleventh elf elfte onze once xi", "dodici dodicesimo dodicesima twelve twelfth zwölf zwölfte douze doce doze xii", "tredici tredicesimo thirteen treize trece treze xiii", "quattordici quattordicesimo fourteen quatorze catorce xiv",
    "quindici quindicesimo fifteen quinze quince xv", "sedici sedicesimo sixteen seize dieciséis xvi", "diciassette diciassettesimo seventeen xvii", "diciotto diciottesimo eighteen xviii", "diciannove diciannovesimo nineteen xix", "venti ventesimo twenty vingt veinte vinte xx"))
    for p in voci.split()}
_NUMERO = r"(?:20\d\d[/-](?=\d))?(?P<n>\d{1,4}|[^\W\d_]{1,16})"
_TITOLO = re.compile(rf"(?m)^[ \t#>*_|•-]{{0,8}}(?P<p>[^\W\d_]{{3,20}}|§)\.?[ \t]{{1,3}}(?:(?:n[.°º]|nr\.?|no\.|num\.|numero|number|#)[ \t]{{0,2}})?{_NUMERO}(?![\w%€$])(?P<r>[^\n]{{0,100}})", _I)
_PUNTO = re.compile(r"(?m)^[ \t#*]{0,4}(?P<n>\d{1,3})[.)][ \t]{1,3}(?P<r>[^\s\d][^\n]{0,100})")
_DI_TITOLO = frozenset("capitolo cap articolo art punto parte sezione paragrafo lezione ricetta scheda tappa giorno allegato fattura verbale episodio puntata scena atto modulo canto "
                       "chapter article point part section lesson recipe step day appendix invoice episode scene act module kapitel artikel teil abschnitt rechnung chapitre partie leçon recette facture capítulo capitulo artículo sección lección receta factura artigo seção lição fatura §".split())
_NON_E_UN_TITOLO = frozenset("nel nello nella nei alle alla allo dal dalle dalla per con del della delle dei degli tra fra ore gli the and for from with within about after before since von vom mit nach bis seit les des dans avec pour los las desde hasta com desde "
                             "via viale piazza corso tel telefono cell telefax anno anni circa oltre quasi solo solo totale prezzo costo euro eur iva".split())
_SEGNI_DI_VERSIONE = re.compile(r"\b(?:copi[ae]|copy|kopie|c[oó]pia|di|of|von|de|backup|bak|bkp|old|vecchi[oa]|prima|dopo|nuov[oa]|new|neu|versione?|version|vers|ver|v|rev|bozza|draft|definitiv[oa]|def|finale?|final|ok|ore|salvat[oa]|saved|del|dell|le|the|a|at|al|h|"
                                r"luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b")
_VERSIONE = re.compile(r"\b(?:v|ver|vers|versione|version|rev|n)[ ._-]{0,2}(\d{1,3})\b|\((\d{1,3})\)|[ _-](\d{1,3})$", _I)

_RIMETTI = re.compile(r"\b(?:rimett|ripristin|recuper|riport|rest(?:or|aur)|remett|récupér|wiederherst|zurückh|zurücks|revert)\w*|\b(?:put|bring|get|roll|go)\b[^.!?\n]{0,40}?\bback\b|\btorn\w{1,6}\s{1,3}(?:a|al|alla|com|all['’])\b|\btorn\w{1,6}\s{1,3}all['’]|"
                      r"\b(?:sostitui|rimpiazz|replace|ersetz|remplac|reemplaz|substitu)\w*|\b(?:stell|hol)\w{0,3}\b[^.!?\n]{0,60}?\bwieder her\b", _I)
_INTERA = re.compile(r"\b(?:tutt[iaeo](?!\s{1,3}(?:le|i|gli)\s{1,3}(?:copi|version|file|document|backup|cartell))|complet[aoei]|inter[aoi]|non (?:gli |le |ci )?manca(?:va|no|vano)?|niente manc\w*|prima che (?:io )?(?:cancell|togli|tolg|elimin|perd|rovin|salva)\w*|prima di (?:cancell|togli|elimin|perd|rovin)\w*|"
                     r"all(?!\s{1,3}(?:the\s{1,3}|my\s{1,3})?(?:cop|version|file|document|backup|folder))|complete|full|whole|entire|nothing missing|before I|alle[ns]?|vollständig\w*|ganz\w*|komplett\w*|tous|toutes|entière?|complète?|tod[oa]s|enter[oa]|inteir[oa])\b", _I)


# «le versioni dei giorni scorsi», «l'ultima copia», «quella con tutti i capitoli»: non «rimetti tutto a posto» e non «copia tutto li'».
_VERSIONI = re.compile(r"\bversion[ei]?s?\b|\b(?:la|una|le|alla|alle|dalla|dalle|nella|nelle|delle|della|cartella|ultim[ae]|di)\s{1,3}copi[ae]\b|\b(?:the|a|my|latest|last|old|older|earlier|folder)\s{1,3}cop(?:y|ies)\b|\bbackups?\b|\bsalvataggi[o]?\b|\bversi[oó]n(?:es)?\b|\bvers[ãa]o\b|"
                       r"\bvers[õo]es\b|\bfassung(?:en)?\b|\bsicherung(?:en)?\b|\bsicherungskopie\w*|\bsauvegardes?\b|\bcopias? de seguridad\b|\bgiorni (?:scorsi|prima|fa)\b|"
                       r"\b(?:l['’]\s?ultim[ao]|quell[ao])\s{1,3}(?:che\s{1,3}(?:ha|aveva|contiene)|con|complet[ao]|inter[ao]|buon[ao])\b", _I)


# «Rimettimi il capitolo 7, prendilo dalla versione completa»: vuole quel pezzo, non tutto il documento.
_UN_PEZZO = re.compile(r"\b(?:rimett\w*|recuper\w*|riport\w*|ripristin\w*|restore|(?:bring|put|get) back)\s{1,3}(?:(?:solo|soltanto|only|just)\s{1,3})?(?:il|i|la|le|lo|gli|quel|quell[ao]|quei|un|una|dei|the|that|those)\s{1,3}"
                       r"(?:capitol\w|paragraf\w|part[ei]|pezz\w|fras[ei]|righ[ae]|sezion\w|tabell\w|chapters?|paragraphs?|parts?|sections?|lines?|tables?)\b", _I)
# «Mi e' sparito il pezzo su come si sono conosciuti: recuperalo dall'ultima versione».
_LO_RIMETTI = re.compile(r"\b(?:recuper|rimett|riport|ripristin)\w{0,5}(?:l[oaie]|mel[oaie]|cel[oaie])\b|\b(?:put|bring|get)\s{1,3}(?:it|them|that)\s{1,3}back\b", _I)
_IL_PEZZO = re.compile(r"\b(?:il|un|quel|quella|la|una|lo|dei|i|le|delle|alcun[ie]|the|a|that|some)\s{1,3}(?:\w{1,12}\s{1,3})?(?:pezz[oi]|paragraf[oi]|part[ei]|capitol[oi]|fras[ei]|bran[oi]|passaggi[o]?|sezion[ei]|righ?[ae]|tabell[ae]|piece|paragraphs?|parts?|chapters?|sentences?|section|passage|lines?)\b", _I)
_QUELLA_DI = re.compile(r"\bquell[ao]\s{1,3}(?:di|del|della|dell['’]|dello)\s{0,3}(?:ieri|altro|settimana|prima|scors|\d{1,2}|luned|marted|mercoled|gioved|venerd|sabato|domenica|mattin|stamattin)", _I)
_ACCANTO = re.compile(r"\b(?:accanto|di fianco|a fianco|insieme a|senza (?:tocc|sostitu|cancell|perd)\w*|anche quell[ao]|tutt[ei] e due|entramb[ei]|con un altro nome|next to|alongside|keep both|without (?:touch|replac)\w*|another name|daneben|al lado)\b", _I)


def _vuole_un_pezzo(c: str) -> bool:
    return bool(_UN_PEZZO.search(c) or _LO_RIMETTI.search(c) and _IL_PEZZO.search(c))


def vuole(chiesto) -> bool:
    """«Rimettimi l'ultima versione che ha ancora tutti i capitoli»."""
    c = str(chiesto or "")[:6000]
    return bool(_RIMETTI.search(c) and _INTERA.search(c) and _VERSIONI.search(c) and not _vuole_un_pezzo(c))


# Una sola, e del documento: «rimetti a posto le copie che ho spostato» e «rimetti la copia nella cartella Contratti» parlano di dove stanno i file.
_UNA_VERSIONE = re.compile(r"\bversion(?:e|s)?\b|\bversi[oó]n\b|\bvers[ãa]o\b|\bfassung\b|\bbackup\b|\bsicherung\b|\bsauvegarde\b|\b(?:la|una|alla|dalla|della|l['’]\s?ultima|all['’]\s?ultima|the|a|last|latest|previous|old|older|earlier)\s{1,3}(?:\w{1,12}\s{1,3})?cop(?:ia|y)\b", _I)
_SPOSTA_E_BASTA = re.compile(r"\brimett\w{0,8}\s{1,3}(?:a posto|in ordine)\b|\b(?:rimett|riport|put|bring)\w{0,8}\b(?P<x>[^.,;:!?\n]{0,60}?)\b(?:nell[ae]|dentro(?: la| alla)?|in(?:to)?(?: the| la)?)\s{1,3}(?:sotto)?(?:cartell|folder)", _I)


def una(chiesto) -> bool:
    """«Rimettimi la versione di ieri», «torna alla copia di lunedi'»: anche senza dire che cosa deve avere va al posto del file di adesso."""
    c = str(chiesto or "")[:6000]
    via = _SPOSTA_E_BASTA.search(c)
    if via and not (via["x"] and re.search(r"\b(?:sta|stanno|è|sono|che|trovi|is|are|that)\b", via["x"], _I)):
        return False
    return bool(_RIMETTI.search(c) and (_UNA_VERSIONE.search(c) or _QUELLA_DI.search(c)) and not _vuole_un_pezzo(c) and not _ACCANTO.search(c))


def _nominata(dove: str, chiesto) -> bool:
    """L'ha scelta l'utente: «rimettimi quella del 20 dicembre», «rimetti ricordi v2»."""
    c, d = str(chiesto or "")[:6000], _giorno(_corto(dove))
    if d and any((g.month, g.day) == d[1:] for riga in c.splitlines()[:40] for _da, g, _f in numeri_in_ordine._date(riga, datetime.date.today())):
        return True
    detto = " ".join(re.findall(r"\w+", liscio(_gambo(dove)[0])))
    return _segnata(_corto(dove)) and len(detto) > 5 and detto in " ".join(re.findall(r"\w+", liscio(c)))


def _corto(dove: str) -> str:
    return re.split(r"[\\/]", str(dove))[-1].strip()


def _cartella(dove: str) -> str:
    return re.sub(r"[\\/]?[^\\/]*$", "", str(dove))


def _gambo(nome: str) -> tuple[str, str]:
    gambo, _p, tipo = _corto(nome).rpartition(".")
    return (gambo, tipo.lower()) if gambo and len(tipo) <= 5 else (_corto(nome), "")


def _quanto(parola: str) -> int:
    return int(parola) if parola.isdigit() else _UNITA.get(parola.lower(), 0) or _UNITA.get(liscio(parola), 0)


def titoli(testo: str) -> dict[str, dict[int, tuple[str, int]]]:
    """{"capitolo": {1: ("La casa al mare", 1840), …}}: il titolo e quanto testo c'e' sotto. Solo le serie vere: almeno tre numeri, quasi di fila."""
    testo, serie, trovati, quanti, prossimo = str(testo or "")[:600_000], {}, [], {}, {}
    for m in _TITOLO.finditer(testo):
        parola, n = liscio(m["p"]) or m["p"], _quanto(m["n"])
        if 0 < n <= 500 and parola not in _NON_E_UN_TITOLO:
            parola = {"cap": "capitolo", "art": "articolo", "ch": "chapter"}.get(parola, parola)
            quanti.setdefault(parola, set()).add(n)
            trovati.append((m.start(), m.end(), parola, n, m["r"].strip(" \t.:-–—)|;#*")))
    trovati = [t for t in trovati if t[2] in _DI_TITOLO or len(quanti[t[2]]) >= 3][:4000]   # le mille righe di un estratto conto non sono titoli
    fino = []
    for da, _fine, parola, _n, _r in reversed(trovati):
        fino.append(prossimo.get(parola, len(testo)))
        prossimo[parola] = da
    for (_da, fine, parola, n, resto), dopo in zip(trovati, reversed(fino)):
        lungo = len(" ".join(testo[fine:min(dopo, fine + 20_000)].split()))
        prima = serie.setdefault(parola, {}).get(n)
        if prima is None or lungo > prima[1]:   # c'e' anche l'indice in cima: conta dove c'e' il testo
            serie[parola][n] = (resto or (prima or ("",))[0], lungo)
    if not any(p in _DI_TITOLO and len(v) >= 3 for p, v in serie.items()):
        punti = [(m.start(), m.end(), int(m["n"]), m["r"].strip()) for m in _PUNTO.finditer(testo)]
        numeri = [n for _d, _f, n, _r in punti]
        if len(numeri) >= 3 and numeri == sorted(set(numeri)):   # «1. … 2. … 3. …», una lista sola
            serie["punto"] = {n: (r, len(" ".join(testo[f:(punti[i + 1][0] if i + 1 < len(punti) else len(testo))].split()))) for i, (_d, f, n, r) in enumerate(punti)}
    return {p: v for p, v in serie.items() if len(v) >= 3 and max(v) - min(v) + 1 <= len(v) * 2 + 2 or p in _DI_TITOLO}


def _giorno(nome: str) -> tuple[int, int, int] | None:
    """La data nel nome: «ricordi 17 dicembre», «2026-12-17», «17-12». Senza anno: 0."""
    gambo = _gambo(nome)[0]
    if m := re.search(r"(?<!\d)(20\d\d)[-_. ]?(0[1-9]|1[0-2])[-_. ]?(0[1-9]|[12]\d|3[01])(?!\d)", gambo):
        return int(m[1]), int(m[2]), int(m[3])
    if (d := nomi_da_esempio._data(gambo)) and 1 <= d[2][1] <= 12 and d[2][2]:
        return d[2]
    for m in (*re.finditer(r"(?<!\d)(?P<g>\d{1,2})[ ._-]{0,3}(?:de |of |di )?(?P<m>[^\W\d_]{3,12})", gambo), *re.finditer(r"(?<![^\W\d_])(?P<m>[^\W\d_]{3,12})[ ._-]{1,3}(?P<g>\d{1,2})(?!\d)", gambo)):   # «17 dicembre», poi «Dec 17»
        mese, g = date_campo._che_mese(date_campo._piano(m["m"])), int(m["g"])
        if mese and 1 <= g <= 31:
            anno = re.search(r"(?<!\d)(20\d\d)(?!\d)", gambo)
            return int(anno[1]) if anno else 0, mese, g
    if (m := re.search(r"(?<!\d)([0-3]?\d)[-_.]([01]?\d)(?:[-_.](?:20)?(\d\d))?(?!\d)", gambo)) and 1 <= int(m[2]) <= 12 and 1 <= int(m[1]) <= 31:
        return 2000 + int(m[3]) if m[3] else 0, int(m[2]), int(m[1])
    return None


def _radice(nome: str) -> str:
    """«Copia di ricordi 17 dicembre (2).txt» -> «ricordi»."""
    gambo = re.sub(r"[_\W]+", " ", liscio(_gambo(nome)[0]))
    parole = [p for p in _SEGNI_DI_VERSIONE.sub(" ", gambo).split() if not any(c.isdigit() for c in p) and not date_campo._che_mese(p)]
    return " ".join(parole)


def _segnata(nome: str) -> bool:
    """Ha nel nome il segno di una versione (una data, «copia», «v2»): non e' il file di adesso."""
    gambo = liscio(_gambo(nome)[0])
    return bool(_giorno(nome) or _VERSIONE.search(_gambo(nome)[0]) or re.search(r"\b(?:copi[ae]|copy|kopie|backup|bak|old|vecchi[oa]|prima)\b", re.sub(r"[_\W]+", " ", gambo)))


# ---- quello che si e' letto

def segna(stato: dict, dove: str, testo, quando=None) -> None:
    """Un documento letto per intero: quali titoli ha, quanto e' lungo, di quando e'."""
    if not dove or not isinstance(testo, str) or not testo.strip():
        return
    lette = stato.setdefault("versioni", {})
    lette.pop(str(dove), None)
    lette[str(dove)] = {"titoli": titoli(testo), "parole": len(testo.split()), "quando": float(quando) if isinstance(quando, (int, float)) else 0.0}
    while len(lette) > 60:
        lette.pop(next(iter(lette)))


def visto(stato: dict, testo_elenco, detta: str = "") -> None:
    """I nomi di un elenco: il file di adesso sta spesso nella cartella sopra a quella delle copie, e nessuno lo legge. detta: come l'ha scritta l'AI."""
    cartella, file = nomi_da_esempio.nell_elenco(str(testo_elenco or ""))
    if cartella:
        stato.setdefault("versioni_viste", {})[cartella] = file[:400]
        if detta and _piano(detta) != _piano(cartella):
            stato.setdefault("versioni_dette", {})[_piano(detta)] = cartella


def _piano(cartella: str) -> str:
    return liscio(str(cartella).replace("\\", "/").rstrip("/"))


def _sorelle(uno: str, altri: dict, rimette: bool) -> list[str]:
    """Le versioni dello stesso documento, fra quelli letti: si chiamano uguale (tolte date e «copia»), o hanno gli stessi titoli. Se non ha chiesto di rimetterne una servono tutte e due le cose:
    «verbale marzo» e «verbale aprile» non sono versioni, e nemmeno due contratti fatti con lo stesso modello."""
    radice, tipo = _radice(uno), _gambo(uno)[1]
    stesse = []
    for d, v in altri.items():
        if _gambo(d)[1] != tipo:
            continue
        a, b = altri.get(uno, {}).get("titoli") or {}, v["titoli"]
        comuni = max(((sum(liscio(a[p][n][0]) == liscio(b[p][n][0]) for n in a[p].keys() & b[p].keys()), len(a[p].keys() & b[p].keys())) for p in a.keys() & b.keys()), default=(0, 0))
        si_chiama, ha_i_titoli = _radice(d) == radice and bool(radice or _cartella(d) == _cartella(uno)), comuni[0] >= 3 and comuni[0] * 2 > comuni[1]
        if d == uno or (si_chiama or ha_i_titoli if rimette else si_chiama and ha_i_titoli):
            stesse.append(d)
    return stesse


def _di_fila(numeri) -> str:
    """{1,2,3,5} -> «1-3 e 5»."""
    pezzi, numeri = [], sorted(numeri)
    for n in numeri:
        if pezzi and pezzi[-1][1] == n - 1:
            pezzi[-1][1] = n
        else:
            pezzi.append([n, n])
    detti = [str(a) if a == b else f"{a}-{b}" if b > a + 1 else f"{a}, {b}" for a, b in pezzi]
    return ", ".join(detti[:-1]) + (" e " if len(detti) > 1 else "") + detti[-1] if detti else "nessuno"


def confronto(stato: dict, chiesto, uno: str = "") -> dict | None:
    """Le versioni di quel documento messe a confronto: {"parola", "righe": [(dove, manca, vuoti)], "buona", "adesso"}. None = ce n'e' una sola, o non c'e' niente da contare."""
    lette = stato.get("versioni") or {}
    rimette = vuole(chiesto)
    gruppi = [_sorelle(d, lette, rimette) for d in ([uno] if uno in lette else lette)]
    insieme = max(gruppi, key=len, default=[])
    if len(insieme) < 2:
        return None
    parole: dict[str, int] = {}
    for d in insieme:
        for p, v in lette[d]["titoli"].items():
            parole[p] = max(parole.get(p, 0), len(v)) if len(v) >= 3 or p in parole else parole.get(p, 0)
    parole = {p: n for p, n in parole.items() if n >= 3}
    parola = max(parole, key=lambda p: (p in _DI_TITOLO, parole[p]), default="")
    ha = {d: lette[d]["titoli"].get(parola) or {} for d in insieme}
    tutti = {n for v in ha.values() for n in v}
    if detto := _quanti_detti(chiesto):
        tutti = set(range(1, detto + 1)) if tutti and tutti <= set(range(1, detto + 1)) and len(tutti) * 2 > detto else tutti
    adesso = _il_file_di_adesso(stato, insieme)
    ordine = _in_fila(lette, [d for d in insieme if d != adesso])
    righe = []
    for d in insieme:
        manca = {n for n in tutti if n not in ha[d]}
        # Il titolo c'e', il testo sotto no. Si guarda com'era PRIMA: un capitolo di due righe che poi e' diventato di dieci non e' vuoto, e' cresciuto (26/12/2026: «nessuna versione ha tutto»,
        # e quella giusta era li'). Senza un ordine, e contro quelle dopo, conta solo se e' rimasto quasi niente.
        di_prima = [x for x in ordine[:ordine.index(d)]] if d in ordine else ordine
        pieno = {n: max((ha[x][n][1] for x in di_prima if n in ha[x]), default=0) for n in tutti}
        massimo = {n: max((v[n][1] for v in ha.values() if n in v), default=0) for n in tutti}
        vuoti = {n for n in tutti - manca for quanto in [ha[d][n][1]] if quanto * 4 < pieno[n] and pieno[n] - quanto > 80 or quanto < 30 and quanto * 4 < massimo[n] and massimo[n] - quanto > 80}
        righe.append((d, manca, vuoti))
    righe.sort(key=lambda r: (r[0] == adesso, ordine.index(r[0]) if ordine and r[0] in ordine else 0))
    intere = [d for d, manca, vuoti in righe if not manca and not vuoti and d != adesso] if parola else []
    return {"forse": [] if adesso else [d for d in _senza_segni(stato, insieme[0]) if d not in insieme], "parola": parola, "righe": righe, "tutti": tutti, "intere": intere, "ordine": bool(ordine), "buona": intere[-1] if intere and (ordine or len(intere) == 1) else "", "adesso": adesso,
            "di_adesso_intero": any(d == adesso and not m and not v for d, m, v in righe) and bool(parola), "parole": {d: lette[d]["parole"] for d in insieme}}


def _quanti_detti(chiesto) -> int:
    """«tutti e dieci i capitoli», «all ten chapters», «i 12 articoli»."""
    c = str(chiesto or "")[:6000]
    for m in re.finditer(r"\b(?:tutt[iae]\s{1,3}(?:e\s{1,3}|gli\s{1,3}|i\s{1,3}|le\s{1,3})?|all\s{1,3}(?:the\s{1,3}|of the\s{1,3})?|alle\s{1,3}|tou(?:s|tes)\s{1,3}les\s{1,3}|tod[oa]s\s{1,3}(?:los|las|os|as)\s{1,3}|i\s{1,3}|gli\s{1,3}|the\s{1,3})(\d{1,3}|[^\W\d_]{2,14})\b", c, _I):
        if (n := _quanto(m[1])) >= 3 and (m[1].isdigit() or liscio(m[1]) not in ("i", "v", "x")):
            return n
    return 0


def _in_fila(lette: dict, quali: list[str]) -> list[str]:
    """Dalla piu' vecchia alla piu' nuova: la data nel nome se ce l'hanno tutte, se no «v1, v2», se no quella del file. [] = non si sa."""
    date = {d: _giorno(_corto(d)) for d in quali}
    if quali and all(date.values()):
        oggi = datetime.date.today()
        def chiave(d):
            a, m, g = date[d]
            return (a or (oggi.year if (m, g) <= (oggi.month, oggi.day) else oggi.year - 1), m, g, lette[d]["quando"], _corto(d))   # senza anno: l'ultimo «17 dicembre» che c'e' stato
        return sorted(quali, key=chiave)
    numeri = {d: next((int(x) for m in [_VERSIONE.search(_gambo(d)[0])] if m for x in m.groups() if x), None) for d in quali}
    if quali and all(n is not None for n in numeri.values()) and len(set(numeri.values())) == len(quali):
        return sorted(quali, key=lambda d: numeri[d])
    tempi = [lette[d]["quando"] for d in quali]
    return sorted(quali, key=lambda d: lette[d]["quando"]) if quali and all(tempi) and len({round(t) for t in tempi}) == len(tempi) else quali if len(quali) == 1 else []


def _il_file_di_adesso(stato: dict, insieme: list[str]) -> str:
    """Quello senza data ne' «copia» nel nome: letto, o visto in un elenco. "" = non si sa."""
    senza = [d for d in insieme if not _segnata(_corto(d))]
    if len(senza) == 1:
        return senza[0]
    if senza:
        return ""
    radice, tipo = _radice(insieme[0]), _gambo(insieme[0])[1]
    visti = [f"{c}/{f}" for c, file in (stato.get("versioni_viste") or {}).items() for f in file if not _segnata(f) and _radice(f) == radice and _gambo(f)[1] == tipo]
    if not visti:   # «tesi v3.docx», con le copie «tesi v3 17-12.docx»: e' quello che sta nella cartella sopra
        sopra = _cartella(_cartella(insieme[0]))
        visti = [f"{sopra}/{f}" for f in (stato.get("versioni_viste") or {}).get(sopra) or [] if _radice(f) == radice and _gambo(f)[1] == tipo]
    if not visti:   # «ricordi di nonno Aldo.txt», con le copie «ricordi 17 dicembre.txt»: il nome e' piu' lungo (26/12/2026: proposto un «ricordi.txt» che non c'era)
        mie = set(radice.split())
        visti = [d for d in _senza_segni(stato, insieme[0]) if mie and mie <= set(_radice(d).split())]
    return visti[0] if len(set(visti)) == 1 else ""


def _senza_segni(stato: dict, uno: str) -> list[str]:
    """I documenti dello stesso tipo, senza data ne' «copia» nel nome, nella cartella sopra alle copie; se non ce n'e', in quella delle copie."""
    qui, viste = _cartella(uno), stato.get("versioni_viste") or {}
    for cartella in (_cartella(qui), qui):
        if quali := [f"{cartella}/{f}" for f in viste.get(cartella) or [] if cartella and not _segnata(f) and _gambo(f)[1] == _gambo(uno)[1]]:
            return quali
    return []


def forse(stato: dict, chiesto, uno: str) -> dict | None:
    """Le cartelle si sono viste, e nessun file si chiama come le copie: quelli che potrebbero essere il documento di adesso, da leggere per riconoscerlo dai titoli."""
    c = confronto(stato, chiesto, uno)
    if not c or not c["parola"] or c["adesso"] and c["adesso"] in (stato.get("versioni") or {}):
        return None
    detto, mie = set(liscio(str(chiesto or "")[:6000]).split()), set(_radice(uno).split())
    quali = [c["adesso"]] if c["adesso"] else sorted((d for d in _senza_segni(stato, uno) if d not in (stato.get("versioni") or {})), key=lambda d: -len(set(_radice(d).split()) & (detto | mie)))[:3]
    return {"azione": "leggi", "cartella": _cartella(quali[0]), "file": [_corto(d) for d in quali]} if quali else None


def dove_sta_adesso(stato: dict, chiesto, uno: str) -> list[str]:
    """Le versioni si sono lette, il file di adesso non si e' ancora visto: le cartelle da guardare, quella delle copie e quella sopra."""
    c = confronto(stato, chiesto, uno)
    qui = _cartella(uno)
    return [] if not c or c["adesso"] else [x for x in dict.fromkeys((qui, _cartella(qui))) if x and x not in (stato.get("versioni_viste") or {})]


def _come_mancano(parola: str, manca: set, vuoti: set) -> str:
    return "; ".join(([f"MANCA {_di_fila(manca)}"] if manca else []) + ([f"{_di_fila(vuoti)}: c'e' il titolo ma il testo quasi no"] if vuoti else []))


def chiamata(c: dict) -> str:
    """La chiamata pronta. Il file di adesso non si sa qual e': i nomi veri fra cui scegliere, mai uno inventato."""
    if not c["adesso"] and c.get("forse"):
        return ("pc_file_cambia con «azione» = «copia», «file» = " + json.dumps([c["buona"]], ensure_ascii=False) + ", «sostituisci» = true, e in «in» il percorso del file di adesso: li' ci sono "
                + ", ".join(f"«{d}»" for d in c["forse"][:6]) + " (nel dubbio chiedi all'utente quale)")
    return "pc_file_cambia " + json.dumps({"azione": "copia", "file": [c["buona"]], "in": _al_posto_di(c), "sostituisci": True}, ensure_ascii=False)


def _al_posto_di(c: dict) -> str:
    """Il file di adesso; se non c'e' piu', come si chiamava: il nome delle copie senza la data, nella cartella sopra."""
    if c["adesso"]:
        return c["adesso"]
    nome, sopra = f"{_radice(c['buona']) or _gambo(c['buona'])[0]}.{_gambo(c['buona'])[1]}", _cartella(_cartella(c["buona"]))
    return f"{sopra}/{nome}" if sopra else nome


def nota(stato: dict, chiesto, uno: str = "") -> str:
    """Sotto ai documenti letti: il confronto fra le versioni, fatto dall'app."""
    c = confronto(stato, chiesto, uno)
    if not c:
        return ""
    if not c["parola"]:   # niente titoli numerati: almeno quanto e' lunga ognuna
        return ("\n(Dall'app: sono versioni dello stesso documento. Quanto e' lunga ognuna: " + "; ".join(f"«{_corto(d)}» {c['parole'][d]} parole" for d, _m, _v in c["righe"][:12]) + ".)") if len({*c["parole"].values()}) > 1 else ""
    parola = c["parola"].capitalize()
    righe = "\n".join(f"- «{_corto(d)}»{' (il file di adesso)' if d == c['adesso'] else ''}: {parola} {_di_fila(c['tutti'] - manca)}" + (f", {_come_mancano(parola, manca, vuoti)}" if manca or vuoti else ", c'e' tutto")
                      + (" <- L'ULTIMA COMPLETA" if d == c["buona"] else "") for d, manca, vuoti in c["righe"][:14])
    fine = ""
    if c["di_adesso_intero"]:
        fine = "\nIl file di adesso ha gia' tutto."
    elif c["buona"] and vuole(chiesto):
        fine = f"\nPer rimetterla al posto del file di adesso, senza riscrivere niente a mano (quello di prima resta da parte): {chiamata(c)}"
    elif not vuole(chiesto):
        fine = ""   # voleva solo sapere che differenza c'e'
    elif c["intere"] and not c["buona"]:
        fine = "\nPiu' d'una ha tutto, e dai nomi non si capisce qual e' la piu' nuova: chiedi all'utente."
    elif not c["intere"]:
        fine = "\nNessuna versione ha tutto: dillo all'utente, e di' che cosa manca a ognuna."
    che_ordine = ", dalla piu' vecchia" if c["ordine"] else ""
    return f"\n(Confronto fatto dall'app fra {len(c['righe'])} versioni dello stesso documento{che_ordine}. Fidati di questo:\n{righe}{fine})\n"


# ---- prima di metterne una al posto del file

def _file(a: dict) -> list[str]:
    f = a.get("file")
    return [str(x) for x in ([f] if isinstance(f, str) else f or [])]


def _intero(a: dict) -> str:
    """Il percorso del file scelto, com'e' scritto in quelli letti."""
    f, c = (_file(a) or [""])[0].replace("\\", "/"), str(a.get("cartella") or "").replace("\\", "/").rstrip("/")
    return f if "/" in f or not c else f"{c}/{f}"


def _fra_le_lette(stato: dict, a: dict) -> str:
    intero = liscio(_intero(a))
    lette = [d for d in stato.get("versioni") or {} if liscio(d.replace("\\", "/")) == intero] or [d for d in stato.get("versioni") or {} if liscio(_corto(d)) == liscio(_corto(intero))]
    return lette[0] if len(lette) == 1 else ""


def da_leggere(stato: dict, azione: str, a: dict, chiesto) -> dict | None:
    """Sta per rimetterne una, e le altre non le ha guardate: la cartella da leggere, tutta."""
    if azione not in ("copia", "sposta", "rinomina") or len(_file(a)) != 1 or any(c in _file(a)[0] for c in "*?") or not vuole(chiesto):
        return None
    cartella = _cartella(_intero(a))
    if not cartella or cartella in stato.setdefault("versioni_lette", set()):
        return None
    stato["versioni_lette"].add(cartella)
    c = confronto(stato, chiesto, _fra_le_lette(stato, a))
    return None if c and len(c["righe"]) >= len([f for f in (stato.get("versioni_viste") or {}).get(cartella) or [] if _radice(f) == _radice(_corto(_intero(a)))]) > 1 else {"azione": "leggi", "cartella": cartella}


def da_aprire(stato: dict, chiesto, testo_elenco) -> dict | None:
    """Sotto l'elenco della cartella con le copie: quali leggere, tutte insieme, per dire qual e' l'ultima completa."""
    if not vuole(chiesto):
        return None
    cartella, file = nomi_da_esempio.nell_elenco(str(testo_elenco or ""))
    gruppi: dict[tuple, list[str]] = {}
    for f in file:
        gruppi.setdefault((_radice(f), _gambo(f)[1]), []).append(f)
    quali = max((v for (_r, tipo), v in gruppi.items() if tipo in ("txt", "md", "rtf", "doc", "docx", "odt", "pdf", "csv", "xls", "xlsx", "ods", "html")), key=len, default=[])
    if not cartella or not 2 <= len(quali) <= 12 or cartella in stato.setdefault("versioni_lette", set()):
        return None
    stato["versioni_lette"].add(cartella)
    return {"azione": "leggi", "cartella": cartella, "file": quali}


def _dove_va(azione: str, a: dict) -> str:
    """La cartella dove dovrebbe esserci il file di adesso."""
    messa, uno = "" if azione == "rinomina" else str(a.get("in") or "").replace("\\", "/").strip().rstrip("/"), _intero(a)
    if not messa:
        return _cartella(_cartella(uno))
    return _cartella(messa) if _gambo(messa)[1] and _gambo(messa)[1] == _gambo(uno)[1] else messa


def _sembra_una_versione(nome: str) -> bool:
    """«ricordi 17 dicembre.txt», «ricordi (2).txt». «fattura 12 copia.pdf» no: quel 12 e' il numero della fattura, e «fattura.pdf» e' un'altra."""
    return _segnata(nome) and bool(_radice(nome)) and (bool(_giorno(nome)) or not re.search(r"\d", _VERSIONE.sub(" ", _gambo(nome)[0])))


def da_guardare(stato: dict, azione: str, a: dict, chiesto) -> str:
    """«Rimettimi la versione di ieri», e la sta copiando in una cartella che non si e' vista: li' c'e' il file di adesso? "" = gia' vista, o e' un'altra cosa."""
    if azione not in ("copia", "sposta", "rinomina") or len(_file(a)) != 1 or a.get("sostituisci") or vuole(chiesto) or not una(chiesto) or not _sembra_una_versione(_corto(_intero(a))):
        return ""
    dove = _dove_va(azione, a)
    return dove if dove and _piano(dove) not in {*map(_piano, stato.get("versioni_viste") or {}), *(stato.get("versioni_dette") or {})} else ""


def _al_suo_posto(stato: dict, azione: str, a: dict, chiesto) -> tuple[dict, str, str]:
    """Il cugino piu' semplice: «rimettimi la versione di ieri». Non accanto con un altro nome, e non riscritta a mano. Una volta sola: se l'utente ha detto di no, la seconda si fa come dice l'AI."""
    uno, girate = _intero(a), stato.setdefault("versioni_girate", set())
    if not una(chiesto) or a.get("in_fondo") or a.get("in_cima"):
        return a, "", ""
    if azione == "scrivi":
        lette = [d for d in stato.get("versioni") or {} if _sembra_una_versione(_corto(d)) and _radice(d) == _radice(uno) and _gambo(d)[1] == _gambo(uno)[1]]
        quella = [d for d in lette if _nominata(d, chiesto)] or lette
        if not a.get("sostituisci") or _segnata(_corto(uno)) or len(quella) != 1 or quella[0] in girate or not str(a.get("testo") or "").strip():
            return a, "", ""
        girate.add(quella[0])
        return a, "", f"NON SCRITTO: il testo non si riscrive a mano, si perderebbero dei pezzi. «{_corto(quella[0])}» si mette al suo posto cosi': {chiamata({'buona': quella[0], 'adesso': uno})}"
    if a.get("sostituisci") or not _sembra_una_versione(_corto(uno)) or uno in girate:
        return a, "", ""
    viste, dove = stato.get("versioni_viste") or {}, _piano(_dove_va(azione, a))
    cartella = next((c for c in viste if _piano(c) == dove), (stato.get("versioni_dette") or {}).get(dove, ""))
    stessi = [f for f in viste.get(cartella) or [] if not _segnata(f) and _radice(f) == _radice(uno) and _gambo(f)[1] == _gambo(uno)[1]]
    if len(stessi) != 1:
        return a, "", ""
    girate.add(uno)
    nuova = {**{k: v for k, v in a.items() if k not in ("nomi", "cartella", "in")}, "azione": "copia", "file": [uno], "in": f"{cartella}/{stessi[0]}", "sostituisci": True}
    return nuova, f" (Va al posto di «{stessi[0]}», non accanto: l'ho messa li'.)", ""


_METTE_IN_ORDINE = re.compile(r"\b(?:spost|rinomin|trasfer|archivi|riordin|metti in ordine|in una cartella|move|rename|organi[sz]|verschieb|umbenenn|deplac|renomm|mueve|mover|renombr)")


def sistema(stato: dict, azione: str, a: dict, chiesto) -> tuple[dict, str, str]:
    """(la chiamata, che cosa si e' cambiato, il rifiuto). La versione giusta va al posto del file di adesso, non accanto; quella sbagliata no; e il testo non si riscrive a mano."""
    if azione in ("sposta", "rinomina") and (len(_file(a)) > 1 or any(re.search(r"[*?]|(?:\A|[\\/])[^.\\/]+\Z", str(f)) for f in _file(a))) and vuole(chiesto) and not _METTE_IN_ORDINE.search(liscio(chiesto)):   # «sposto le copie nella cartella principale, per poterle confrontare» (26/12/2026)
        c = confronto(stato, chiesto)
        return a, "", ("NON FATTO: le copie restano dove sono, coi loro nomi. " + (f"L'ultima versione che ha tutto e' «{_corto(c['buona'])}», e si mette al suo posto cosi': {chiamata(c)}" if c and c["buona"] and not c["di_adesso_intero"]
                                                                                   else "Per confrontarle si leggono li': pc_file_leggi, azione «leggi», con la loro cartella e «file»: [\"*\"]."))
    if azione not in ("copia", "sposta", "rinomina", "scrivi") or len(_file(a)) != 1:
        return a, "", ""
    if not vuole(chiesto):
        return _al_suo_posto(stato, azione, a, chiesto)
    uno = _fra_le_lette(stato, a)
    c = confronto(stato, chiesto, uno)
    if not c or not c["parola"] or c["di_adesso_intero"]:
        return a, "", ""
    adesso, messa = c["adesso"], str(a.get("in") or "").replace("\\", "/").strip().rstrip("/")
    if azione == "scrivi":
        suo = adesso and liscio(_corto(_intero(a))) == liscio(_corto(adesso)) or _radice(_corto(_intero(a))) == _radice(c["righe"][0][0])
        if not suo or a.get("in_fondo") or a.get("in_cima") or not c["buona"] or not str(a.get("testo") or "").strip():
            return a, "", ""
        return a, "", f"NON SCRITTO: il testo non si riscrive a mano, si perderebbero dei pezzi. L'ultima versione che ha tutto e' «{_corto(c['buona'])}», e si mette al suo posto cosi': {chiamata(c)}"
    if not uno or uno == adesso:
        return a, "", ""
    nomi = a.get("nomi") if isinstance(a.get("nomi"), list) else [a["nomi"]] if a.get("nomi") else []
    al_suo_posto = bool(a.get("sostituisci")) or bool(adesso) and (liscio(messa) in (liscio(adesso.replace("\\", "/")), liscio(_cartella(adesso).replace("\\", "/"))) or liscio(_corto(messa)) == liscio(_corto(adesso))
                                                                   or any(liscio(_corto(str(n))) in (liscio(_corto(adesso)), liscio(_gambo(adesso)[0])) for n in nomi))
    if not al_suo_posto:   # la vuole altrove: e' un'altra cosa
        return a, "", ""
    if c["buona"] and uno != c["buona"] and not _nominata(uno, chiesto):
        manca, vuoti = next((m, v) for d, m, v in c["righe"] if d == uno)
        che = _come_mancano(c["parola"], manca, vuoti).replace("MANCA", "manca " + c["parola"].capitalize())
        perche = f"a «{_corto(uno)}» {che}" if manca or vuoti else f"«{_corto(uno)}» ha tutto, ma ce n'e' una piu' nuova"
        return a, "", f"NON FATTO: {perche}. L'ultima che ha tutto e' «{_corto(c['buona'])}»: {chiamata(c)}"
    if not c["buona"] or uno != c["buona"]:
        return a, "", ""
    if azione == "rinomina":   # la copia deve restare anche fra le copie
        return a, "", f"NON RINOMINATO: la versione giusta e' questa, ma va messa al posto del file di adesso, e la copia deve restare dov'e': {chiamata(c)}"
    if not a.get("sostituisci"):
        if uno in stato.setdefault("versioni_girate", set()):   # l'utente ha detto di no al posto di quella di adesso: si fa come dice l'AI
            return a, "", ""
        stato["versioni_girate"].add(uno)
    if not adesso and c["forse"] and liscio(messa) not in {liscio(d) for d in c["forse"]}:   # quel nome non c'e': nascerebbe un file in piu', e quello rovinato resterebbe com'e'
        return a, "", f"NON FATTO: «{messa or _corto(uno)}» non c'e'. La versione giusta e' «{_corto(uno)}», e va al posto del file di adesso: {chiamata(c)}"
    nuova = {**{k: v for k, v in a.items() if k not in ("nomi", "cartella", "in")}, "azione": "copia", "file": [uno], "in": adesso or (messa if c["forse"] else _al_posto_di(c)), "sostituisci": True}
    return nuova, "" if a.get("sostituisci") else f" (Va al posto di «{_corto(nuova['in'])}», non accanto: l'ho messa li'.)", ""


def rimessa(stato: dict, azione: str, a: dict, esito) -> None:
    """Quella giusta e' andata al suo posto (o ce l'ha rimessa indietro «annulla»)."""
    if azione == "annulla":
        stato.pop("versione_rimessa", None)
    elif azione in ("copia", "sposta") and isinstance(esito, dict) and esito.get("sostituito"):
        stato["versione_rimessa"] = [str(esito.get("sostituito")), _corto((_file(a) or [""])[0])]


def manca(stato: dict, risposta: str, chiesto) -> str:
    """Prima della risposta finale: ha chiesto di rimettere l'ultima versione completa, si sa qual e', e nel file di adesso non c'e'. "" = a posto, o non si puo' dire."""
    if stato.get("versione_rimessa") or stato.get("versione_detta") or not vuole(chiesto):
        return ""
    c = confronto(stato, chiesto)
    if not c or not c["buona"] or c["di_adesso_intero"] or re.search(r"\?\s*$", str(risposta or "")):
        return ""
    stato["versione_detta"] = True
    return f"NON E' FINITA: il file di adesso e' ancora quello di prima. L'ultima versione che ha tutto e' «{_corto(c['buona'])}»: mettila al suo posto con {chiamata(c)}. Se l'utente ha detto di no, dillo e basta."


def ricevuta(esito) -> str:
    """Quello che l'utente legge sotto la risposta."""
    return f"In «{_corto(esito['sostituito'])}» rimesso il contenuto di «{esito['da']}»" if isinstance(esito, dict) and esito.get("sostituito") and esito.get("da") else ""


def di_prima(a: dict, esito) -> str:
    """Un Jack di prima, sul PC, «sostituisci» con «copia» non lo sa: la mette accanto, col nome «(2)». Lo si dice com'e'."""
    if a.get("azione") not in ("copia", "sposta") or not a.get("sostituisci") or not isinstance(esito, dict) or esito.get("sostituito") or "c'era gia'" not in str(esito.get("testo") or "") or len(_file(a)) != 1:
        return ""
    return (" ATTENZIONE: NON e' andato al posto di quello che c'era, sta accanto con un altro nome. Per metterlo al suo posto: rinomina quello di adesso (per esempio «… prima.txt»), poi rinomina questo col nome giusto; "
            "nella risposta di' come stanno le cose.")
