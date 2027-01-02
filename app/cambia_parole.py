"""Cambia una parola, un importo o una frase dentro a un file dell'utente, e tutto il resto resta com'e' (24/12/2026).

«Nella lettera cambia 480 euro in 510 euro e lascia il resto com'e'»: un'AI vera ne ha fatto due zip, poi ha riscritto tutto il testo in un file nuovo sul Desktop, e quello giusto
e' rimasto com'era. E di un Word il testo non si puo' riscrivere senza perderne l'aspetto. Qui si cambiano solo quelle lettere: nei file di testo gli altri byte restano identici;
in Word, PowerPoint, LibreOffice ed Excel si toccano solo i pezzi che le contengono, coi loro caratteri e colori.

Gira sul PC, da file_pc. Niente librerie in piu'. Errore = (perche', com'e' scritto li' vicino); non e' stato toccato niente."""
from __future__ import annotations

import bisect
import difflib
import io
import json
import re
import unicodedata
import zipfile
import zlib
from decimal import Decimal
from functools import lru_cache
from xml.etree import ElementTree

MASSIMO = 80 * 1024 ** 2          # un documento piu' grande si apre col suo programma
_PEZZO_MASSIMO = 60 * 1024 ** 2   # un pezzo dentro al documento
# Il sito e i programmi dell'utente: «calcolo.js» restava col prezzo vecchio, e nessuno lo diceva (31/12/2026). Quelli che partono da soli con due clic (.bat, .ps1, .vbs) no.
# Si cambiano solo se il file e' detto per nome: «Rossi» → «De Rossi» in una cartella intera rompeva «const Rossi = 1».
PROGRAMMI = (".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".css", ".scss", ".less", ".py", ".pyw", ".php", ".svg", ".java", ".kt", ".c", ".h", ".cpp", ".hpp", ".cs", ".go", ".rb", ".rs", ".swift", ".dart", ".lua", ".sql", ".toml", ".ino")
TESTI = (".txt", ".md", ".csv", ".tsv", ".log", ".json", ".xml", ".html", ".htm", ".srt", ".ics", ".vcf", ".tex", ".ini", ".yaml", ".yml", *PROGRAMMI)
_WORD, _PAGINE, _FOGLI, _LIBRE = (".docx", ".docm", ".dotx", ".dotm"), (".pptx", ".pptm", ".potx"), (".xlsx", ".xlsm"), (".odt", ".ott", ".odp")
TIPI = (*TESTI, *_WORD, *_PAGINE, *_FOGLI, *_LIBRE)


class Errore(Exception):
    pass


class GiaCosi(Errore):
    """Dice gia' quello: non c'e' altro da cambiare."""


# ------------------------------------------------------------------ trovare le parole com'e' che stanno scritte

@lru_cache(maxsize=4096)
def _base(c: str) -> str:
    """La lettera senza accento e minuscola, se resta una sola: cosi' i posti non si spostano."""
    b = "".join(x for x in unicodedata.normalize("NFKD", c) if not unicodedata.combining(x)).lower()
    return b if len(b) == 1 else c.lower() if len(c.lower()) == 1 else c


def _liscio(t: str) -> str:
    return "".join(map(_base, t))


_UGUALI = {"'": "['’‘ʼ`´]", '"': '["“”„«»]', "-": "[-‐‑‒–—]"}
for _segni in list(_UGUALI.values()):
    for _c in _segni[1:-1]:
        _UGUALI[_c] = _segni


# «480» non e' quello di «480/2026» (il numero di una fattura), ne' il «5» di «5/12/2026», il «30» di «15:30».
_NON_PRIMA, _NON_DOPO = "(?<!\\d[.,/:\u00a0\u202f-])", "(?![.,/:\u00a0\u202f-]\\d)"
_LUNGO = re.compile(r"(?<![\w.,/:-])\d+(?: \d+){2,}(?!\w)")   # 333 480 1234


def _come(cerca: str) -> re.Pattern:
    """Quelle parole, con gli spazi, le virgolette e gli apostrofi come capita, e intere: «480» non e' quello di «1480» ne' di «480,50», «Rossi» non e' quello di «Rossini»."""
    parole = ["".join(_UGUALI.get(c, re.escape(c)) for c in w) for w in cerca.split()]
    prima = (r"(?<![^\W_])" + (_NON_PRIMA if cerca[0].isdigit() else "")) if cerca[0].isalnum() else ""
    dopo = (r"(?![^\W_])" + (_NON_DOPO if cerca[-1].isdigit() else "")) if cerca[-1].isalnum() else ""
    return re.compile(prima + r"\s+".join(parole) + dopo)


def _da_solo(g: str, a: int, b: int) -> bool:
    """Il «480» di «333 480 1234» e' un pezzo di un numero di telefono."""
    da = max(0, a - 40)
    return not any(m.start() + da <= a and b <= m.end() + da and m.end() - m.start() > b - a for m in _LUNGO.finditer(g[da:b + 40]))


def _posti(come: re.Pattern, dove: str, g: str):
    """Dove sta scritto in «g» («dove» e' «g», o «g» senza maiuscole e accenti). Un accento scritto a parte dopo la lettera (cosi' fa il Mac) va con lei."""
    for m in come.finditer(dove):
        a, b = m.span()
        while b < len(g) and unicodedata.combining(g[b]):
            b += 1
        if not (g[a].isdigit() or g[m.end() - 1].isdigit()) or _da_solo(g, a, b):
            yield a, b


_NUMERO = re.compile(r"(?<![\d.,])" + _NON_PRIMA + r"(?:\d{1,3}(?:\.\d{3}){1,4}(?:,\d{1,4})?|\d{1,12}(?:[.,]\d{1,4})?)(?![\d]|[.,]\d)" + _NON_DOPO)
_MONETA = re.compile(r"(?i)\s*(?:€|\$|£|\beuro?s?\b|\bdollar[oi]s?\b)\s*")


def _quanto(n: str) -> float:
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", n) or "," in n:
        n = n.replace(".", "").replace(",", ".")
    return float(n)


def _cifre(n: str) -> str:
    """Il numero come lo scrive un foglio di calcolo: col punto, e con tutte le sue cifre (393339876543 diventava 393339876500)."""
    return format(Decimal(repr(_quanto(n))).normalize(), "f")


def _solo_un_importo(t: str) -> str:
    """«480 euro», «€ 480», «480»: il numero. "" = c'e' anche altro."""
    n = _MONETA.sub("", t.strip())
    return n if _NUMERO.fullmatch(n) else ""


def _stessa_moneta(cerca: str, nuovo: str) -> str:
    """«480 euro» in «510»: il nuovo e' «510 euro», se no l'euro spariva. «1.200» in «1.350 euro»: il nuovo e' «1.350», l'euro nel testo c'e' gia'."""
    da, a = _solo_un_importo(cerca), _solo_un_importo(nuovo)
    if not da or not a or bool(_MONETA.search(cerca)) == bool(_MONETA.search(nuovo)):
        return nuovo
    return cerca.replace(da, a, 1) if _MONETA.search(cerca) else a


def _scritto_come(vecchio: str, nuovo: str) -> str:
    """Il numero nuovo scritto come il vecchio: «480,00» diventa «510,00», «1.200» diventa «1.350»."""
    v, decimali = _quanto(nuovo), len(m[1]) if (m := re.search(r",(\d+)$|(?<=\d)\.(?!\d{3}$)(\d+)$", vecchio)) and m[1] else len(m[2]) if m else 0
    if m := re.search(r",(\d+)$", nuovo):
        decimali = max(decimali, len(m[1]))
    intero, _p, resto = f"{v:.{decimali}f}".partition(".")
    if "." in re.sub(r"[.,]\d{1,2}$", "", vecchio) or "." in re.sub(r"[.,]\d{1,2}$", "", nuovo) or (len(vecchio.split(",")[0]) < 4 <= len(intero) and "," in vecchio):
        intero = f"{int(intero):,}".replace(",", ".")
    return intero + (("." if re.search(r"\.\d{1,2}$", vecchio) and "," not in vecchio else ",") + resto if resto else "")


def _con_le_maiuscole(trovato: str, cerca: str, nuovo: str) -> str:
    """Trovato «ROSSI» cercando «Rossi»: anche il nuovo va in maiuscolo. «Il canone» per «il canone»: la prima lettera grande."""
    if len([c for c in trovato if c.isalpha()]) > 1 and trovato.isupper() and not cerca.isupper():
        return nuovo.upper()
    if trovato[:1].isupper() and cerca[:1].islower() and nuovo[:1].islower():
        return nuovo[:1].upper() + nuovo[1:]
    if trovato[:1].islower() and cerca[:1].isupper() and cerca[1:2].islower() and nuovo[1:2].islower():   # «il canone» per «Canone»
        return nuovo[:1].lower() + nuovo[1:]
    return nuovo


def _un_altra_parola(trovato: str, cerca: str) -> bool:
    """In tanti file insieme «Rossi» e' un nome, e i «fiori rossi» di un'altra lettera no. La maiuscola all'inizio di una frase intera invece non dice niente."""
    c, t = cerca.split(), trovato.split()
    return len(c) == len(t) and any(x[:1].isupper() and x[1:2].islower() and y[:1].islower() for x, y in list(zip(c, t))[1 if len(c) > 1 else 0:])


def _importi(g: str, da: str, moneta: bool):
    """Dove c'e' lo stesso importo, scritto in qualunque modo."""
    for m in _NUMERO.finditer(g):
        accanto = g[max(0, m.start() - 6):m.start()] + " " + g[m.end():m.end() + 7]
        if abs(_quanto(m[0]) - _quanto(da)) < 1e-9 and (not moneta or _MONETA.search(accanto) or not re.search(r"[A-Za-z%°/]", accanto)) and _da_solo(g, *m.span()):
            yield m.span()


def _gia(g: str, a: int, b: int, nuovo: str) -> bool:
    """«Affitto» → «Affitto casa», e li' dice gia' «Affitto casa»: rifatta uguale scriveva «Affitto casa casa»."""
    k = _liscio(nuovo).find(_liscio(g[a:b]))
    return 0 <= k <= a and g[a - k:a - k + len(nuovo)] == nuovo


def _come_cercare(gruppi: list[str], cerca: str, nuovo: str, tanti: bool = False):
    """-> (come trovarle in un pezzo di testo) : prima scritte cosi', poi con altre maiuscole o accenti, poi, se e' un importo, il numero scritto in un altro modo («€ 480,00»)."""
    esatto, elastico = _come(cerca), _come(_liscio(cerca))
    da, a = _solo_un_importo(cerca), _solo_un_importo(nuovo)

    def cosi(g: str):
        return ((x, y, nuovo) for x, y in _posti(esatto, g, g))

    def quasi(g: str):
        return ((x, y, _con_le_maiuscole(g[x:y], cerca, nuovo)) for x, y in _posti(elastico, _liscio(g), g) if not tanti or not _un_altra_parola(g[x:y], cerca))

    def importi(g: str):
        return ((x, y, _scritto_come(g[x:y], a)) for x, y in _importi(g, da, bool(_MONETA.search(cerca))))
    for trova in (cosi, quasi, *([importi] if da and a else [])):
        if any(True for g in gruppi for _ in trova(g)):
            if all(_gia(g, *c) for g in gruppi for c in trova(g)):
                raise GiaCosi("GIA' COSI'")
            return lambda g: [c for c in trova(g) if not _gia(g, *c)]
    return None


_UN_VALORE = re.compile(r"[€$£+(]{0,2}\s?\d[\d\s.,/:()+-]{0,40}(?:€|\$|£|euro?|%)?|[^\s@]{1,60}@[^\s@]{1,60}\.\w{2,10}", re.I)
_IL_DATO_DOPO = re.compile(r"(?:\s{1,8}[^\W\d]{1,20}){0,3}[\"”»]?\s{0,8}[:=;|\t,]\s{0,8}[\"“«]?[€$£+]?\s?(?:\d|[^\s@]{1,60}@)|\s{1,8}(?:(?:è|e'|di|del|il|al|is|of|n\.|nr\.?|numero)\s{1,8}){0,3}[€$£+]?\s?\d", re.I)
_GIA_UN_NUMERO = re.compile(r"(?i)cent[oi]|mil[al]|(?:vent|trent|quarant|cinquant|sessant|settant|ottant|novant)|\b(?:un[oa]?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|zero)\b|aio\b|\bmarzo|\baprile|maggio|giugno|luglio|agosto|bre\b|"
                            r"euro|dollar|\bda (?:defini|compila|stabili|inseri|conferma|decide)|\bt\.?b\.?d\b|\bn\.?\s?d\b")


def _il_nome_del_dato(g: str, b: int, cerca: str, nuovo: str) -> bool:
    """«Numero di telefono» → «333 5550142», e la riga dice «Numero di telefono: 328 5550101»: quello e' il nome, e da cambiare e' il numero che viene dopo (25/12/2026)."""
    return cerca[:1].isalpha() and not re.search(r"\d", cerca) and bool(_UN_VALORE.fullmatch(nuovo.strip())) and not _GIA_UN_NUMERO.search(cerca) and bool(_IL_DATO_DOPO.match(g, b))


def _non_il_nome(g: str, cambi: list[tuple[int, int, str]], cerca: str, nuovo: str) -> None:
    if fuori := next((c for c in cambi if _il_nome_del_dato(g, c[1], cerca, nuovo)), None):
        a = g.rfind("\n", 0, fuori[0]) + 1
        raise Errore("SOLO IL NOME\n" + " ".join(g[max(a, fuori[0] - 60):fuori[1] + 80].split("\n")[0].split()))


def _vicine(gruppi: list[str], cerca: str, quante: int = 4) -> str:
    """Le righe che ne parlano, com'e' scritto davvero: chi ha sbagliato una parola la seconda volta la scrive giusta."""
    parole = {w for w in re.findall(r"\w{2,}", _liscio(cerca)) if len(w) > 3 or w.isdigit()} or set(re.findall(r"\w+", _liscio(cerca)))
    voti = []
    for g in gruppi:
        for r in g.split("\n"):
            if r.strip():
                n = sum(1 for w in parole if w in _liscio(r))
                if n:
                    voti.append((-n, len(voti), " ".join(r.split())[:200]))
    return "\n".join(f"- {r}" for _n, _i, r in sorted(voti)[:quante])


# ------------------------------------------------------------------ dentro ai documenti

_SEGNO = re.compile(r"&(#x[0-9A-Fa-f]{1,6}|#\d{1,7}|amp|lt|gt|quot|apos);")
_LETTERA = {"amp": "&", "lt": "<", "gt": ">", "quot": '"', "apos": "'"}


def _apri(x: str) -> str:
    def una(m: re.Match) -> str:
        if m[1] in _LETTERA:
            return _LETTERA[m[1]]
        n = int(m[1][2:], 16) if m[1][1] == "x" else int(m[1][1:])
        return chr(n) if 0 < n < 0x110000 else m[0]
    return _SEGNO.sub(una, x) if "&" in x else x


def _chiudi(t: str) -> str:
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# Per ogni famiglia: (quali pezzi del documento, come si scorre: una parola «<w:t>…</w:t>», o un confine fra un paragrafo e l'altro).
_DOVE = {
    "word": (re.compile(r"word/(?:document|header\d*|footer\d*|footnotes|endnotes)\.xml"),
             re.compile(r"(<w:t(?:\s[^<>]*)?>)([^<]*)</w:t>|<(/?)(mc:Fallback|w:p|w:tab|w:br|w:cr|w:noBreakHyphen|w:sym|w:fldChar)\b[^<>]*>")),
    "pagine": (re.compile(r"ppt/(?:slides|notesSlides)/[^/]+\.xml"), re.compile(r"(<a:t(?:\s[^<>]*)?>)([^<]*)</a:t>|<(/?)(mc:Fallback|a:p|a:br|a:fld)\b[^<>]*>")),
    "fogli": (re.compile(r"xl/sharedStrings\.xml|xl/worksheets/[^/]+\.xml"), re.compile(r"(<t(?:\s[^<>]*)?>)([^<]*)</t>|<(/?)(mc:Fallback|si|is|rPh)\b[^<>]*>")),
    "libre": (re.compile(r"(?:content|styles)\.xml"), re.compile(r"()(?<=>)([^<>]+)(?=<)|<(/?)(mc:Fallback|text:p|text:h|text:s|text:tab|text:line-break|office:annotation)\b[^<>]*>")),
}


class _Nodo:
    __slots__ = ("inizio", "fine", "segno", "testo", "cambi")

    def __init__(self, inizio: int, fine: int, segno: str, testo: str):
        self.inizio, self.fine, self.segno, self.testo, self.cambi = inizio, fine, segno, testo, []


def _gruppi(x: str, passo: re.Pattern) -> list[tuple[list[_Nodo], bool]]:
    """I paragrafi: ognuno e' l'elenco dei pezzi di testo che lo compongono (Word spezza «480 euro» in tre quando una lettera e' stata corretta), e se e' la copia di riserva."""
    fuori, adesso, riserva, libre, dentro = [], [], 0, "text:p" in passo.pattern, 0

    def chiudi():
        nonlocal adesso
        if adesso:
            fuori.append((adesso, riserva > 0))
        adesso = []
    for m in passo.finditer(x):
        if m[2] is not None:
            if not libre or dentro:
                adesso.append(_Nodo(m.start(2), m.end(2), m[1], _apri(m[2])))
            continue
        chiudi()
        if m[4] == "mc:Fallback":
            riserva += -1 if m[3] else 1
        elif m[4] in ("text:p", "text:h") and not m[0].endswith("/>"):
            dentro = max(0, dentro + (-1 if m[3] else 1))
    chiudi()
    return fuori


def _segna(nodi: list[_Nodo], cambi: list[tuple[int, int, str]]) -> None:
    da = 0
    for n in nodi:
        a = da + len(n.testo)
        for x, y, nuovo in cambi:
            if x < a and y > da:   # il testo nuovo va nel pezzo dove cominciava il vecchio, col suo carattere
                n.cambi.append((max(x, da) - da, min(y, a) - da, nuovo if x >= da else ""))
        da = a


_PEZZI = re.compile(r"\w+(?:[.,:/]\w+)*|\s+|[^\w\s]")   # «20.30» e «4,50» restano interi


@lru_cache(maxsize=2048)
def solo_il_diverso(v: str, n: str) -> list[tuple[int, int, str]]:
    """Una frase riscritta quasi uguale: cambiano solo le parole diverse. «Il biglietto costa 4 euro», col prezzo in grassetto, riscritta intera perdeva il grassetto (26/12/2026)."""
    pv, pn, tutta = _PEZZI.findall(v), _PEZZI.findall(n), [(0, len(v), n)]
    if not n or v == n or "".join(pv) != v or "".join(pn) != n or max(len(pv), len(pn)) > 600:
        return [] if v == n else tutta
    s = difflib.SequenceMatcher(None, pv, pn, autojunk=False)
    uguali = sum(1 for b in s.get_matching_blocks() for p in pv[b.a:b.a + b.size] if p.strip())
    if uguali * 2 < max(sum(1 for p in pv if p.strip()), sum(1 for p in pn if p.strip())):
        return tutta
    posti, fuori = [0], []
    for p in pv:
        posti.append(posti[-1] + len(p))
    for che, i1, i2, j1, j2 in s.get_opcodes():
        if che == "equal":
            continue
        if i1 == i2:   # una parola in piu': va insieme a quella che ha accanto, col suo carattere
            i1, j1, i2, j2 = (i1 - 1, j1 - 1, i2, j2) if i1 else (i1, j1, i2 + 1, j2 + 1)
        if fuori and posti[i1] < fuori[-1][1]:
            return tutta
        fuori.append((posti[i1], posti[i2], "".join(pn[j1:j2])))
    return fuori


# ---- una riga di tabella, com'e' scritta quando si legge: «18 febbraio | Due biglietti per Siena | 21.00»

_IN_TABELLA = {"word": ("w:tr", "w:tc"), "pagine": ("a:tr", "a:tc"), "libre": ("table:table-row", "table:table-cell")}


def caselle_di(riga: str) -> list[str]:
    cc = [" ".join(c.split()) for c in riga.split("|")]
    return cc[1 if cc and not cc[0] else 0:len(cc) - (1 if len(cc) > 1 and not cc[-1] else 0)]


def _che_forma(c: str) -> str:
    return re.sub(r"[^\W\d_]+", "a", re.sub(r"\d+", "9", c)).replace(":", ".")


def _tabelle(x: str, gg, famiglia: str) -> list[list[list[list[_Nodo]]]]:
    """Le righe di tutte le tabelle, ognuna con le sue caselle, e in ogni casella i suoi paragrafi. Una tabella dentro a un'altra conta per se'."""
    riga, casella = _IN_TABELLA[famiglia]
    righe, pila, dove, posti = [], [], [], []
    for m in re.finditer(rf"<(/?)({riga}|{casella})(?![\w-])[^<>]*?(/?)>", x):
        if m[2] == riga:
            if m[1]:
                del pila[-1:]
            elif not m[3]:
                righe.append([])
                pila.append([len(righe) - 1, -1])
        elif pila:
            if not m[1]:
                righe[pila[-1][0]].append([])
            pila[-1][1] = -1 if m[1] or m[3] else len(righe[pila[-1][0]]) - 1
        posti.append(m.end())
        dove.append(tuple(pila[-1]) if pila else (-1, -1))
    for nodi, _riserva in gg:
        k = bisect.bisect_right(posti, nodi[0].inizio) - 1
        if k >= 0 and dove[k][0] >= 0 and dove[k][1] >= 0:
            righe[dove[k][0]][dove[k][1]].append(nodi)
    return righe


def _in_una_riga(pezzi: dict, famiglia: str, cerca: str, nuovo: str) -> tuple[list[tuple[list[_Nodo], list]], list[tuple[str, str]]] | None:
    """«18 febbraio | Due biglietti per Siena | 21.00» → «… | 20.30»: cambiano solo le caselle diverse di quella riga. -> ([(i pezzi di quel paragrafo, i cambi)], [(com'era la riga, com'e')]). None = non e' una riga."""
    vv, nn = [r for r in cerca.split("\n") if r.strip()], [r for r in nuovo.split("\n") if r.strip()]
    if famiglia not in _IN_TABELLA or len(vv) != len(nn) or not any("|" in r for r in (*vv, *nn)):
        return None
    tabelle = [r for x, _c, gg in pezzi.values() for r in _tabelle(x, gg, famiglia)]
    scritte = _scritte(tabelle)
    cambi, dette, gia = [], [], 0
    for vecchia, nuova in zip(vv, nn):
        c, n = caselle_di(vecchia), caselle_di(nuova)
        if len(n) == 1 < len(c) and len(sua := [i for i, p in enumerate(c) if _che_forma(p) == _che_forma(n[0])]) == 1 and re.search(r"\d", n[0]):   # in «testo» c'e' solo l'ora nuova: va al posto dell'altra ora
            n = [n[0] if i == sua[0] else p for i, p in enumerate(c)]
        if c == n:
            continue
        lisce, come_nuova = [_liscio(p) for p in c], [_liscio(p) for p in n]
        # Con piu' caselle nella riga nuova: «Due biglietti per Siena» → «Due biglietti per Siena | 20.30» dice anche quella dopo.
        inizi = [j for j in range(len(n) - len(c) + 1) if [_liscio(p) for p in n[j:j + len(c)]] == lisce] if len(n) > len(c) else [0]
        trovate = [(k, i - j) for k, r in enumerate(scritte) for i in range(len(r) - len(c) + 1) if [_liscio(p) for p in r[i:i + len(c)]] == lisce for j in inizi if i - j >= 0 and i - j + len(n) <= len(r)]
        if not trovate:
            if any([_liscio(p) for p in r[i:i + len(n)]] == come_nuova for r in scritte for i in range(len(r) - len(n) + 1)):
                gia += 1
                continue
            if len(c) == 1 and any(_liscio(p) == lisce[0] for r in scritte for p in r):   # la casella c'e', ma non e' quella la riga: con « | » dentro a una casella la tabella si rompe
                raise Errore(f"«{vecchia[:60]}» sta in una tabella: metti in «cerca» la riga intera com'e' scritta, con le caselle divise da « | », e in «testo» la stessa riga con la casella cambiata")
            return None
        if len(n) < len(c):
            raise Errore(f"in quella riga le caselle sono {len(c)}, e in «testo» ce ne sono {len(n)}: scrivile tutte, divise da « | »")
        if len(n) > len(c) and len(trovate) > 1:
            raise Errore(f"«{vecchia[:60]}» c'e' in {len(trovate)} righe: metti in «cerca» la riga intera, com'e' scritta")
        for k, i in trovate:
            prima = list(scritte[k])
            if prima[i:i + len(n)] == n:
                gia += 1
                continue
            for j, voluto in enumerate(n):
                if prima[i + j] == voluto:
                    continue
                pp = [(nodi, "".join(x.testo for x in nodi)) for nodi in tabelle[k][i + j]]
                pp = [(nodi, t) for nodi, t in pp if t.strip()]
                if pp and not voluto.strip():   # «15:00 |  | Piazza»: quella casella si svuota
                    cambi += [(nodi, [(0, len(t), "")]) for nodi, t in pp]
                    scritte[k][i + j] = ""
                    continue
                if not pp:
                    raise Errore(f"in quella riga la casella dove va «{voluto[:60]}» e' vuota, e qui si cambiano solo parole che ci sono gia': aprilo col suo programma")
                a, b, resto = 0, len(pp), voluto   # piu' righe nella stessa casella: resta quella che cambia
                while a < b - 1 and _liscio(resto).startswith(_liscio(" ".join(pp[a][1].split())) + " "):
                    resto, a = resto[len(" ".join(pp[a][1].split())) + 1:], a + 1
                while a < b - 1 and _liscio(resto).endswith(" " + _liscio(" ".join(pp[b - 1][1].split()))):
                    resto, b = resto[:-len(" ".join(pp[b - 1][1].split())) - 1], b - 1
                if b - a > 1 or not resto.strip():
                    raise Errore(f"in quella casella ci sono {len(pp)} righe: metti in «cerca» solo quella da cambiare")
                nodi, t = pp[a]
                da = len(t) - len(t.lstrip())
                cambi.append((nodi, [(da + x, da + y, z) for x, y, z in solo_il_diverso(t.strip(), resto)]))
                scritte[k][i + j] = voluto
            dette.append((" | ".join(prima)[:200], " | ".join(scritte[k])[:200]))
    if gia and not cambi:
        raise GiaCosi("GIA' COSI'")
    return (cambi, dette) if cambi else None


_E_LA_TABELLA = {"word": "w:tbl", "pagine": "a:tbl", "libre": "table:table"}
_UNITE = re.compile(r"<w:vMerge\b|\srowSpan=\"|\svMerge=\"|\stable:number-rows-(?:spanned|repeated)=\"(?!1\")")
_COPPIE_DI_SEGNI = (("w:bookmarkStart", "w:bookmarkEnd"), ("w:commentRangeStart", "w:commentRangeEnd"), ("text:bookmark-start", "text:bookmark-end"), ("office:annotation", "office:annotation-end"))


def _coperta_da_sopra(riga: str) -> bool:
    """LibreOffice: in questa riga c'e' una casella nascosta che non e' coperta da una larga di qui: e' il seguito di una unita di sopra."""
    quante = lambda m: int(n[1]) if (n := re.search(r"\stable:number-columns-repeated=\"(\d{1,5})\"", m)) else 1  # noqa: E731
    larghe = sum(int(n) - 1 for n in re.findall(r"\stable:number-columns-spanned=\"(\d{1,5})\"", riga))
    return sum(map(quante, re.findall(r"<table:covered-table-cell\b[^<>]*>", riga))) > larghe


def _dove_sono_le_righe(x: str, famiglia: str) -> list[tuple[int, int, int]]:
    """(inizio, fine, quale tabella) di ogni riga, nello stesso ordine di _tabelle."""
    riga, tabella = _IN_TABELLA[famiglia][0], _E_LA_TABELLA[famiglia]
    fuori, righe, quali, n = [], [], [], 0
    for m in re.finditer(rf"<(/?)({riga}|{tabella})(?![\w-])[^<>]*?(/?)>", x):
        if m[3]:
            continue
        if m[2] == tabella:
            if m[1]:
                del quali[-1:]
            else:
                n += 1
                quali.append(n)
        elif m[1]:
            if righe:
                k = righe.pop()
                fuori[k] = (fuori[k][0], m.end(), fuori[k][2])
        else:
            righe.append(len(fuori))
            fuori.append((m.start(), 0, quali[-1] if quali else 0))
    return fuori


def senza_la_riga(dati: bytes, nome: str, cerca: str) -> tuple[bytes, str] | None:
    """«Togli la tombola della domenica»: la riga intera di una tabella se ne va, e non resta una riga vuota (1/1/2027: «15:00 | Tombola | Piazza» diceva sempre che non c'era, e le righe «che gli somigliano» erano quella).
    Anche piu' righe, una per linea. None = non e' una riga di tabella."""
    tipo = ("." + nome.rsplit(".", 1)[-1].lower()) if "." in nome else ""
    famiglia = next((f for f, tipi in (("word", _WORD), ("pagine", _PAGINE), ("libre", _LIBRE)) if tipo in tipi), None)
    volute = [[_liscio(p) for p in caselle_di(r)] for r in cerca.split("\n") if r.strip()]
    if famiglia not in _IN_TABELLA or not volute or len(dati) > MASSIMO:
        return None
    return _apri_documento(dati, lambda z: _via_le_righe(z, famiglia, volute, cerca))


def _via_le_righe(z: zipfile.ZipFile, famiglia: str, volute: list[list[str]], cerca: str) -> tuple[bytes, str] | None:
    with z:
        si_puo_toccare(z)
        pezzi = _pezzi(z, famiglia)
        trovate: list[tuple[str, int, list[str]]] = []
        posti = {n: _dove_sono_le_righe(x, famiglia) for n, (x, _c, _g) in pezzi.items()}
        tutte = [(n, k, r) for n, (x, _c, gg) in pezzi.items() for k, r in enumerate(_scritte(_tabelle(x, gg, famiglia)))]
        for v in volute:
            sue = [t for t in tutte if [_liscio(p) for p in t[2]] == v] if len(v) > 1 else []
            if not sue and len(volute) == 1 and len(v) == 1 and (di := [t for t in tutte if v[0] and any(_liscio(p) == v[0] for p in t[2]) and sum(bool(p.strip()) for p in t[2]) > 1]):
                righe = ", ".join(f"«{' | '.join(r)[:160]}»" for _n, _k, r in di[:6])
                raise Errore(f"«{cerca.strip()[:60]}» e' una casella di una tabella, e toglierla da sola lascerebbe il buco. Sta in {'questa riga' if len(di) == 1 else f'queste {len(di)} righe'}: {righe}. Per togliere una riga intera ripeti con «cerca» = tutta quella riga, "
                             "scritta come qui, e «togli»; per svuotare solo la casella «cerca» = la riga, e «testo» = la stessa riga con quella casella vuota")
            if not sue:
                return None
            if len(sue) > 1:
                raise Errore(f"«{' | '.join(sue[0][2])[:80]}» c'e' in {len(sue)} righe uguali, e non so quale togliere: chiedilo all'utente")
            trovate.append(sue[0])
        via: dict[str, list[int]] = {}
        for n, k, _r in trovate:
            via.setdefault(n, []).append(k)
        fatti = {}
        for n, kk in via.items():
            x, come, _g = pezzi[n]
            dove = posti[n]
            if len(dove) != sum(1 for t in tutte if t[0] == n) or any(not dove[k][1] for k in kk):
                return None
            dentro = {k for k in kk for j in kk if dove[j][0] < dove[k][0] and dove[k][1] <= dove[j][1]}   # la riga di una tabella dentro a una riga che se ne va: va via con lei. Tolta prima, spostava la fine dell'altra, che si mangiava le righe dopo (1/1/2027)
            for k in sorted(set(kk) - dentro, reverse=True):
                a, b, tab = dove[k]
                if _UNITE.search(x[a:b]) or famiglia == "libre" and _coperta_da_sopra(x[a:b]):
                    raise Errore("in quella riga ci sono caselle unite con quelle sopra o sotto, e togliendola la tabella si rompe: falla togliere all'utente, dal suo programma")
                if all(j in kk for j, d in enumerate(dove) if d[2] == tab):
                    raise Errore("quella e' l'unica riga della tabella: toglila dal suo programma, insieme alla tabella")
                if any(len(re.findall(rf"<{p}\b", x[a:b])) != len(re.findall(rf"<{q}\b", x[a:b])) for p, q in _COPPIE_DI_SEGNI):
                    raise Errore("su quella riga c'e' un segnalibro o un commento che comincia li' e finisce altrove: toglila dal suo programma")
                x = x[:a] + x[b:]
            fatti[n] = x.encode(come)
        fuori = io.BytesIO()
        with zipfile.ZipFile(fuori, "w") as w:
            for v in z.infolist():
                w.writestr(v, fatti.get(v.filename, z.read(v)), compress_type=v.compress_type)
    return fuori.getvalue(), "\n".join(" | ".join(r) for _n, _k, r in trovate)


def _scritte(tabelle) -> list[list[str]]:
    return [[" ".join(" ".join("".join(n.testo for n in nodi) for nodi in cas).split()) for cas in r] for r in tabelle]


def _riscritto(x: str, gruppi, capo: str) -> str:
    pezzi, da = [], 0
    for n in (n for nodi, _r in gruppi for n in nodi if n.cambi):
        t = n.testo
        for a, b, nuovo in sorted(n.cambi, reverse=True):
            t = t[:a] + nuovo + t[b:]
        segno = n.segno
        if segno and t != t.strip() and "xml:space" not in segno:
            segno = segno[:-1] + ' xml:space="preserve">'
        nuovo = _chiudi(t).replace("\n", capo)
        pezzi += [x[da:n.inizio - len(n.segno)], segno, nuovo]
        da = n.fine
    return "".join([*pezzi, x[da:]])


def _leggi_xml(b: bytes) -> tuple[str, str]:
    come = "utf-16" if b[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig" if b[:3] == b"\xef\xbb\xbf" else "utf-8"
    return b.decode(come), come


def _apri_documento(dati: bytes, che):
    """«che(lo zip)», e un documento rovinato lo dice invece di fermare tutto (e gli altri file con lui)."""
    try:
        z = zipfile.ZipFile(io.BytesIO(dati))
    except (zipfile.BadZipFile, NotImplementedError, EOFError, OSError, ValueError, OverflowError) as exc:   # anche l'indice guasto (2/1/2027)
        raise Errore("e' protetto da una password, o e' rovinato: aprilo col suo programma") from exc
    try:
        return che(z)
    except (zlib.error, zipfile.BadZipFile, EOFError, OSError, NotImplementedError, RuntimeError, UnicodeDecodeError) as exc:
        raise Errore("e' rovinato, un pezzo non si legge: aprilo col suo programma, che forse lo ripara") from exc


def _documento(dati: bytes, famiglia: str, cerca: str, nuovo: str, tanti: bool = False):
    return _apri_documento(dati, lambda z: _nel_documento(z, famiglia, cerca, nuovo, tanti))


def _pezzi(z: zipfile.ZipFile, famiglia: str) -> dict:
    quali, passo = _DOVE[famiglia]
    pezzi = {}
    for v in z.infolist():
        if quali.fullmatch(v.filename) and v.file_size <= _PEZZO_MASSIMO:
            x, come = _leggi_xml(z.read(v))
            pezzi[v.filename] = (x, come, _gruppi(x, passo))
    return pezzi


def si_puo_toccare(z: zipfile.ZipFile) -> None:
    """Firmato o chiuso da una password: si dice, e non si tocca."""
    voci = z.infolist()
    if any(v.filename.startswith("_xmlsignatures/") or v.filename == "META-INF/documentsignatures.xml" for v in voci):
        raise Errore("ha una firma digitale: cambiandolo la firma non varrebbe piu'. Serve l'originale, senza firma")
    if any(v.flag_bits & 1 for v in voci) or b"manifest:encryption-data" in (z.read("META-INF/manifest.xml") if "META-INF/manifest.xml" in z.namelist() else b""):
        raise Errore("e' protetto da una password: aprilo col suo programma")


_UNA_VOCE = re.compile(r"<si\b[^<>]*/>|<si\b[^<>]*>.*?</si>", re.S)
_COLONNA = re.compile(r"(<tableColumn\b(?:\s+(?!name=)[\w:]+=\"[^\"]*\")*\s+name=\")([^\"]*)(\")")


def _in_lettere(n: int) -> str:
    t = ""
    while n:
        n, r = divmod(n - 1, 26)
        t = chr(65 + r) + t
    return t


def _nel_conto(nome: str) -> str:
    """Come si scrive il nome di una colonna dentro a un conto: Tabella1[Prezzo]."""
    return "[" + _chiudi(re.sub(r"([\[\]#'])", r"'\1", nome)) + "]"


def tabelle_a_posto(z: zipfile.ZipFile, nuovi: dict[str, str]) -> dict[str, str]:
    """Una tabella di Excel tiene i nomi delle sue colonne anche in un pezzo suo, e i conti le chiamano per nome: se la casella dice «Price» e li' c'e' ancora «Prezzo», Excel apre il
    file dicendo che e' rovinato (25/12/2026). nuovi: {pezzo: testo gia' cambiato}. Torna i pezzi che vanno cambiati insieme a quelli."""
    nomi, fuori = z.namelist(), {}
    leggi = lambda n: fuori.get(n) or nuovi.get(n) or (_leggi_xml(z.read(n))[0] if n in nomi else "")  # noqa: E731
    voci = None
    for legami in [n for n in nomi if re.fullmatch(r"xl/worksheets/_rels/[^/]+\.rels", n)]:
        foglio = "xl/worksheets/" + legami.rsplit("/", 1)[-1][:-5]
        for tabella in re.findall(r"Target=\"(?:/xl/|\.\./)(tables/[^\"/]+\.xml)\"", leggi(legami)):
            t = leggi(tabella := "xl/" + tabella)
            dove = re.search(r"<table\b[^<>]*\sref=\"([A-Z]+)(\d+):", t)
            if not dove or re.search(r"<table\b[^<>]*\sheaderRowCount=\"0\"", t):
                continue
            x, prima = leggi(foglio), 0
            for c in dove[1]:
                prima = prima * 26 + ord(c) - 64
            if voci is None:
                voci = [m[0] for m in _UNA_VOCE.finditer(leggi("xl/sharedStrings.xml"))]
            scambi, usati = [], set()
            for k, m in enumerate(_COLONNA.finditer(t)):
                vecchio, casella = _apri(m[2]), re.search(rf'<c\b(?=[^<>]*\br="{_in_lettere(prima + k)}{dove[2]}")([^<>]*)(?:/>|>(.*?)</c>)', x, re.S)
                dentro = (casella[2] or "") if casella else ""
                if casella and re.search(r'\bt="s"', casella[1]) and (v := re.search(r"<v>(\d+)</v>", dentro)) and int(v[1]) < len(voci):
                    dentro = re.sub(r"<rPh\b.*?</rPh>", "", voci[int(v[1])], flags=re.S)
                detto = "".join(_apri(q) for q in re.findall(r"<t\b[^<>]*>([^<]*)</t>", dentro))
                nuovo = detto.replace("\n", "_x000a_") if detto.strip() else vecchio
                if nuovo.lower() in usati:   # due colonne con lo stesso nome: in una tabella non si puo', e il file risulterebbe rovinato
                    raise Errore(f"nella tabella del foglio due colonne si chiamerebbero tutt'e due «{detto}»: aprilo col suo programma, o scegli un altro nome")
                usati.add(nuovo.lower())
                scambi.append((vecchio, nuovo))
            if not (diversi := [(a, b) for a, b in scambi if a != b]):
                continue
            uno = iter([b for _a, b in scambi])
            fuori[tabella] = _COLONNA.sub(lambda m: m[1] + _chiudi(next(uno)).replace('"', "&quot;") + m[3], t)  # noqa: B023
            chiamata = re.search(r"<table\b[^<>]*\sdisplayName=\"([^\"]+)\"", t)
            if not chiamata:
                continue
            suoi = {_nel_conto(a): _nel_conto(b) for a, b in diversi}
            nel_conto = re.compile(rf"(?i)(?<![\w.])({re.escape(chiamata[1])}\[)((?:[^\[\]]|\[[^\[\]]*\])*)(\])")
            col_nome = re.compile("|".join(re.escape(a) for a in sorted(suoi, key=len, reverse=True)))
            rifa = lambda m: m[1] + (suoi["[" + m[2] + "]"][1:-1] if "[" + m[2] + "]" in suoi else col_nome.sub(lambda q: suoi[q[0]], m[2])) + m[3]  # noqa: E731, B023
            for n in [n for n in nomi if re.fullmatch(r"xl/(?:worksheets/[^/]+|tables/[^/]+|workbook)\.xml", n)]:
                if chiamata[1] + "[" in (y := leggi(n)) and (nuovo := nel_conto.sub(rifa, y)) != y:
                    fuori[n] = nuovo
    return fuori


def _nel_documento(z: zipfile.ZipFile, famiglia: str, cerca: str, nuovo: str, tanti: bool):
    with z:
        si_puo_toccare(z)
        voci = z.infolist()
        pezzi = _pezzi(z, famiglia)
        testi = ["".join(n.testo for n in nodi) for _x, _c, gg in pezzi.values() for nodi, _r in gg]
        celle = _celle(pezzi, cerca, nuovo) if famiglia == "fogli" else None
        in_riga = _in_una_riga(pezzi, famiglia, cerca, nuovo) if "|" in cerca or "|" in nuovo else None
        trova = _come_cercare(testi, cerca, nuovo, tanti) if in_riga is None else None
        if trova is None and not celle and in_riga is None:
            in_fila = [" | ".join(r) for x, _c, gg in pezzi.values() for r in _scritte(_tabelle(x, gg, famiglia))] if famiglia in _IN_TABELLA else []
            lisce = {_liscio(t) for t in (*in_fila, *testi)}
            if len(volute := [_liscio(" | ".join(caselle_di(r)) if "|" in r else r) for r in cerca.split("\n") if r.strip()]) > 1 and all(r in lisce for r in volute):   # le righe ci sono tutte: insieme no
                raise Errore("quelle righe ci sono, ma si cambiano una per volta. Ripeti con «cerca» = una riga sola, com'e' scritta li', e «testo» = come deve diventare; per toglierne una «testo» vuoto e «togli»: true; per aggiungerne una sotto, «testo» = quella riga e poi la nuova")
            raise Errore("NON C'E'\n" + _vicine([*in_fila, *testi], cerca))
        punti, righe = 0, []
        for nodi, cc in in_riga[0] if in_riga else ():
            _segna(nodi, cc)
            punti += 1
        righe += in_riga[1][:RIGHE] if in_riga else []
        for nome, (_x, _c, gg) in pezzi.items():
            for nodi, riserva in gg:
                t = "".join(n.testo for n in nodi)
                if trova and (cambi := trova(t)):
                    _non_il_nome(t, cambi, cerca, nuovo)
                    _segna(nodi, [(a + x, a + y, z) for a, b, n in cambi for x, y, z in (solo_il_diverso(t[a:b], n) if n else [(0, b - a, "")])])
                    if not riserva:
                        punti += len(cambi)
                        righe += _prima_e_dopo(t, cambi) if len(righe) < RIGHE else []
        capo = {"word": '</w:t><w:br/><w:t xml:space="preserve">', "fogli": "\n", "libre": "<text:line-break/>"}.get(famiglia, " ")
        fatti = {nome: _riscritto(x, gg, capo).encode(come) for nome, (x, come, gg) in pezzi.items() if any(n.cambi for nodi, _r in gg for n in nodi)}
        if celle:
            nome, a, b, valore, riga = celle
            x, come = _leggi_xml(fatti[nome]) if nome in fatti else pezzi[nome][:2]
            if nome in fatti:   # le parole sono cambiate, i posti si sono spostati
                raise Errore("quel numero c'e' sia in una casella sia dentro a delle parole: aprilo col suo programma e cambia quello giusto")
            fatti[nome] = (x[:a] + valore + x[b:]).encode(come)
            punti, righe = punti + 1, [*righe, riga]
        if famiglia == "fogli" and any(v.filename.startswith("xl/tables/") for v in voci):
            fatti.update({n: y.encode("utf-8") for n, y in tabelle_a_posto(z, {n: _leggi_xml(y)[0] for n, y in fatti.items()}).items()})
        fuori = io.BytesIO()
        with zipfile.ZipFile(fuori, "w") as w:   # tutto il resto cosi' com'e', nello stesso ordine
            for v in voci:
                w.writestr(v, fatti.get(v.filename, z.read(v)), compress_type=v.compress_type)
    return fuori.getvalue(), punti, righe


def _celle(pezzi: dict, cerca: str, nuovo: str):
    """Un importo in una casella di Excel: li' e' un numero, non una parola. Solo se e' uno solo, e se il foglio non ha conti da rifare."""
    da, a = _solo_un_importo(cerca), _solo_un_importo(nuovo)
    if not da or not a:
        return None
    trovate = []
    for nome, (x, _c, _g) in pezzi.items():
        for m in re.finditer(r"<c\b([^<>]*)>(<f\b[^<>]*(?:/>|>[^<]*</f>))?<v>([^<]*)</v></c>", x):
            if re.search(r'\bt="(?!n")', m[1]) or m[2] or not re.fullmatch(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", m[3]):
                continue
            if abs(float(m[3]) - _quanto(da)) < 1e-9:
                trovate.append((nome, m.start(3), m.end(3), _cifre(a), re.search(r'\br="([A-Z]+\d+)"', m[1])))
    dove = ", ".join(t[4][1] for t in trovate[:8] if t[4])
    if len(trovate) > 1:
        raise Errore(f"{da} c'e' in {len(trovate)} caselle ({dove}), e non so quale cambiare: aprilo col suo programma e cambia quella giusta")
    if trovate and any("<f" in x and re.search(r"<f\b", x) for x, _c, _g in pezzi.values()):
        raise Errore(f"{da} sta nella casella {dove}, e nel foglio ci sono dei conti che dipendono dai numeri: aprilo col suo programma e cambialo li', cosi' i totali si rifanno")
    if not trovate:
        return None
    nome, i, f, valore, _r = trovate[0]
    return nome, i, f, valore, (f"casella {dove}: {da}", f"casella {dove}: {a}")


# ------------------------------------------------------------------ un file qualunque

RIGHE = 8   # quante righe si fanno vedere: di sessantamila bastano le prime


def _prima_e_dopo(t: str, cambi: list[tuple[int, int, str]]) -> list[tuple[str, str]]:
    """Le prime righe com'erano e come sono adesso, corte: e' quello che si dice all'utente."""
    fuori, k = [], 0
    while k < len(cambi) and len(fuori) < RIGHE:
        a, b, _n = cambi[k]
        i, f = t.rfind("\n", 0, a) + 1, t.find("\n", b)
        f, qui = len(t) if f < 0 else f, []
        while k < len(cambi) and cambi[k][1] <= f and len(qui) < 200:
            qui.append((cambi[k][0] - i, cambi[k][1] - i, cambi[k][2]))
            k += 1
        prima = dopo = t[i:f]
        for x, y, n in sorted(qui, reverse=True):
            dopo = dopo[:x] + n + dopo[y:]
        x = max(0, a - i - 70)
        corta = lambda r: ("…" if x else "") + " ".join(r[x:x + 190].split()) + ("…" if len(r) > x + 190 else "")  # noqa: E731, B023
        fuori.append((corta(prima), corta(dopo)))
    return fuori


def _separatore(t: str, tipo: str) -> str:
    """Con che cosa sono divise le caselle di un CSV: quello che c'e' lo stesso numero di volte in piu' righe. "" = non si capisce."""
    if tipo != ".csv":
        return "\t" if tipo == ".tsv" else ""
    if m := re.match(r"(?i)\ufeff?\"?sep=([;,|\t])", t):
        return m[1]
    righe = [r for r in re.sub(r'"(?:[^"]|"")*+"', "", t[:20000]).split("\n")[:40] if r.strip()]
    voti = []
    for k, s in enumerate(";\t|,"):
        quante = [r.count(s) for r in righe if s in r]
        voti.append((max((quante.count(n) for n in set(quante)), default=0), -k, s))
    return max(voti)[2] if max(voti)[0] else ""


def _caselle(t: str, sep: str):
    """Le caselle di un CSV, una per una: (dove comincia, dove finisce, che cosa dice, e' la prima della riga?)."""
    s = re.escape(sep)
    passo = re.compile(rf'("(?:[^"]|"")*+"(?=[{s}\r\n]|\Z)|[^{s}\r\n]*)({s}|\r\n|\n|\r|\Z)')
    dove, prima = 0, True
    while dove < len(t):
        m = passo.match(t, dove)
        x = m[1]
        yield m.start(1), m.end(1), x[1:-1].replace('""', '"') if len(x) > 1 and x[0] == x[-1] == '"' else x, prima
        prima, dove = m[2] != sep, m.end()


def _in_tabella(t: str, sep: str, cerca: str, nuovo: str, tanti: bool) -> tuple[list[tuple[int, int, str]], int] | None:
    """In un CSV: ogni casella e' un testo suo, e resta una casella sola anche con «510,50» dentro (prima ne nasceva una in piu', e la riga si spostava)."""
    caselle = [c for c in _caselle(t, sep) if c[2]]
    trova = _come_cercare([c[2] for c in caselle], cerca, nuovo, tanti)
    if trova is None:
        return None
    fuori, punti = [], 0
    for a, b, dice, prima in caselle:
        if not (cambi := trova(dice)):
            continue
        if prima and cambi[-1][1] == len(dice):
            _non_il_nome(t, [(a, b, "")], cerca, nuovo)
        punti += len(cambi)
        adesso, da = [], 0
        for x, y, n in cambi:
            adesso += [dice[da:x], n]
            da = y
        dopo, fra = "".join([*adesso, dice[da:]]), t[a:a + 1] == '"' and b - a > 1
        if not dopo.strip():
            dopo = ""
        if not fra and sep == "," and dopo == nuovo and _solo_un_importo(nuovo) == nuovo and "," in nuovo and not re.search(r'"\d+,\d+"', t[:20000]):
            dopo = nuovo.replace(".", "").replace(",", ".")   # un file cosi' i numeri li scrive col punto
        fuori.append((a, b, '"' + dopo.replace('"', '""') + '"' if fra or any(c in dopo for c in (sep, '"', "\n", "\r")) else dopo))
    return fuori, punti


_SEGNI_SUOI = re.compile(r"<[A-Za-z/!][^<>]*>|&(?:#\d+|#x[0-9A-Fa-f]+|[A-Za-z]\w*);")


def _coi_segni_giusti(tipo: str, t: str, cambi: list[tuple[int, int, str]], cerca: str, nuovo: str) -> list[tuple[int, int, str]]:
    """«Rossi & Figli» dentro a un XML si scrive «Rossi &amp; Figli», e una virgoletta dentro a un JSON va segnata: se no il file non si apre piu'. Se l'AI cita il file com'e', coi suoi segni, vale quello."""
    if tipo in (".xml", ".html", ".htm") and not _SEGNI_SUOI.search(cerca) and not _SEGNI_SUOI.search(nuovo):
        return [(a, b, _chiudi(n).replace('"', "&quot;") if t.rfind("<", 0, a) > t.rfind(">", 0, a) else _chiudi(n)) for a, b, n in cambi]
    if tipo == ".json" and not re.search(r'["\\]', cerca):
        virgolette = [m.start() for m in re.finditer(r'\\.|"', t, re.S) if m[0] == '"']
        return [(a, b, json.dumps(n, ensure_ascii=False)[1:-1] if bisect.bisect_left(virgolette, a) % 2 else _cifre(n) if _solo_un_importo(n) == n != "" else n) for a, b, n in cambi]
    return cambi


def _si_legge(tipo: str, dati: bytes) -> bool:
    try:
        json.loads(dati) if tipo == ".json" else ElementTree.fromstring(dati)
        return True
    except (ValueError, ElementTree.ParseError, RecursionError, LookupError):
        return False


def righe_di(dati: bytes, nome: str) -> list[str]:
    """Che cosa c'e' scritto, riga per riga, in un file di testo o in un documento. [] = non si legge."""
    tipo = ("." + nome.rsplit(".", 1)[-1].lower()) if "." in nome else ""
    famiglia = next((f for f, tipi in (("word", _WORD), ("pagine", _PAGINE), ("fogli", _FOGLI), ("libre", _LIBRE)) if tipo in tipi), "")
    try:
        if famiglia:
            return _apri_documento(dati, lambda z: ["".join(n.testo for n in nodi) for _x, _c, gg in _pezzi(z, famiglia).values() for nodi, _r in gg])
        return _di_testo(dati, nome)[0].splitlines()
    except Exception:  # noqa: BLE001 - un file fatto male non dice niente
        return []


def rimaste(dati: bytes, nome: str, cerca: str, nuovo: str) -> list[str]:
    """Nel file gia' cambiato: le stesse parole scritte in un altro modo («ROSSI», «€ 480,00»), che sono rimaste com'erano. Senza guardare, «tutti quelli che c'erano» poteva non essere vero."""
    tipo = ("." + nome.rsplit(".", 1)[-1].lower()) if "." in nome else ""
    cerca, nuovo = _spoglia(cerca).replace("\r\n", "\n"), _spoglia(nuovo).replace("\r\n", "\n")
    try:
        famiglia = next((f for f, tipi in (("word", _WORD), ("pagine", _PAGINE), ("fogli", _FOGLI), ("libre", _LIBRE)) if tipo in tipi), "")
        testi = _apri_documento(dati, lambda z: ["".join(n.testo for n in nodi) for _x, _c, gg in _pezzi(z, famiglia).values() for nodi, r in gg if not r]) if famiglia else [_di_testo(dati, nome)[0].replace("\r\n", "\n")]   # con gli a capo di Windows una riga aggiunta sotto sembrava «ancora scritto in un altro modo» (1/1/2027)
    except Errore:
        return []
    if "\n" in nuovo and any(_liscio(r).strip() == _liscio(cerca).strip() for r in nuovo.split("\n")):
        return []   # la riga cercata e' rimasta apposta, con altre sotto: non e' «ancora da cambiare» (1/1/2027)
    elastico, importo, fuori = _come(_liscio(cerca)), _solo_un_importo(cerca), {}
    for g in testi:
        for a, b in [*_posti(elastico, _liscio(g), g), *(_importi(g, importo, bool(_MONETA.search(cerca))) if importo else ())]:
            k = _liscio(nuovo).find(_liscio(g[a:b]))
            if not (0 <= k <= a and _liscio(g[a - k:a - k + len(nuovo)]) == _liscio(nuovo)):
                fuori.setdefault(" ".join(g[a:b].split()))
        if len(fuori) >= 4:
            break
    return list(fuori)[:4]


def cambia(dati: bytes, nome: str, cerca: str, nuovo: str, tanti: bool = False) -> tuple[bytes, int, list[tuple[str, str]]]:
    """-> (il file nuovo, in quanti punti, [(com'era la riga, com'e' adesso)]). «nuovo» vuoto = tolta e basta. «tanti»: e' uno di tanti file, e li' una parola che si somiglia soltanto non basta."""
    tipo = ("." + nome.rsplit(".", 1)[-1].lower()) if "." in nome else ""
    cerca, nuovo = _spoglia(cerca), _spoglia(nuovo)
    if not cerca:
        raise Errore("manca che cosa cambiare")
    nuovo = _stessa_moneta(cerca, nuovo)
    if len(dati) > MASSIMO:
        raise Errore("e' troppo grande: aprilo col suo programma")
    for famiglia, tipi in (("word", _WORD), ("pagine", _PAGINE), ("fogli", _FOGLI), ("libre", _LIBRE)):
        if tipo in tipi:
            return _documento(dati, famiglia, cerca, nuovo, tanti)
    if tipo not in TESTI:
        raise Errore("un PDF non si cambia cosi': serve il documento da cui e' nato (un Word, di solito)" if tipo == ".pdf" else "e' un documento di un formato vecchio: aprilo col suo programma e usa «trova e sostituisci» (ctrl+h)"
                     if tipo in (".doc", ".xls", ".ppt", ".rtf", ".ods", ".pages", ".numbers", ".wps") else f"dentro a un file {tipo or 'cosi'} non si cambiano parole")
    prima, come = _di_testo(dati, nome)
    capo = "\r\n" if "\r\n" in prima else "\n"
    nuovo = nuovo.replace("\r\n", "\n").replace("\n", capo)
    sep = _separatore(prima, tipo)
    a_caselle = _in_tabella(prima, sep, cerca, nuovo, tanti) if sep and not any(c in cerca for c in (sep, '"', "\n")) else None
    if a_caselle:
        cambi, punti = a_caselle
    else:
        trova = _come_cercare([prima], cerca, nuovo, tanti)
        if trova is None and tipo in (".xml", ".html", ".htm", ".svg", ".vue") and (scritto := _chiudi(cerca)) != cerca and not _SEGNI_SUOI.search(cerca):
            trova = _come_cercare([prima], scritto, _chiudi(nuovo), tanti)   # «Rossi & Figli», e nel file e' «Rossi &amp; Figli»
        if trova is None and sep and "|" in cerca and "|" in nuovo and not any(c in cerca + nuovo for c in (sep, '"')):   # una riga di un CSV, scritta come quando si legge
            cerca, nuovo = (sep.join(caselle_di(r)) for r in (cerca, nuovo))
            trova = _come_cercare([prima], cerca, nuovo, tanti)
        if trova is None:
            raise Errore("NON C'E'\n" + _vicine([prima], cerca))
        cambi = trova(prima)
        _non_il_nome(prima, cambi, cerca, nuovo)
        cambi, punti = _coi_segni_giusti(tipo, prima, cambi, cerca, nuovo), len(cambi)
        if not nuovo:   # tolta una parola in mezzo restavano due spazi
            cambi = [(a, b + 1 if (a == 0 or prima[a - 1] in " \n") and prima[b:b + 1] == " " else b, "") for a, b, _n in cambi]
    dopo, da = [], 0
    for a, b, n in cambi:
        dopo += [prima[da:a], n]
        da = b
    testo = "".join([*dopo, prima[da:]])
    try:
        fuori = testo.encode(come)
    except UnicodeEncodeError:   # un file vecchio, e una lettera che il suo alfabeto non ha
        fuori = testo.encode("utf-8")
    if tipo in (".json", ".xml") and len(dati) < 20 * 1024 ** 2 and _si_legge(tipo, dati) and not _si_legge(tipo, fuori):
        raise Errore(f"cosi' non si leggerebbe piu': e' un file {tipo}, e quelle parole ne romperebbero la struttura")
    return fuori, punti, _prima_e_dopo(prima, cambi)


def _spoglia(t: str) -> str:
    """Senza le virgolette intorno: «480 euro» e' 480 euro."""
    t = str(t or "").strip("\r\n")
    m = re.fullmatch(r"\s*[«\"“„]([^«»\"“”„]*)[»\"”“]\s*", t)
    return m[1].strip() if m else t.strip(" ")


def _di_testo(dati: bytes, nome: str) -> tuple[str, str]:
    if dati[:2] in (b"\xff\xfe", b"\xfe\xff"):
        come = "utf-16-le" if dati[:2] == b"\xff\xfe" else "utf-16-be"
        return dati.decode(come, "surrogatepass"), come   # col suo segno davanti, che resta
    if b"\x00" in dati[:8000]:
        raise Errore(f"{nome} non e' un file di testo")
    for come in ("utf-8-sig" if dati.startswith(b"\xef\xbb\xbf") else "utf-8", "cp1252"):
        try:
            return dati.decode(come), come
        except UnicodeDecodeError:
            continue
    return dati.decode("latin-1"), "latin-1"
