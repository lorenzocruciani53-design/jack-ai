"""«Mi fai lì dentro un grafico a colonne dei consumi?»: un grafico dentro a un Excel che c'e' gia', accanto ai suoi dati (1/1/2027).

L'ha chiesto un utente, e Jack non aveva modo di farlo: il grafico finiva in un altro file, o in chat. Qui si aggiungono al pacchetto i due pezzi che servono (il disegno e il grafico), i loro legami, e una riga
nel foglio. Le caselle, le formule, i colori, gli altri fogli, le immagini e le macro non si toccano: restano uguali byte per byte. Il grafico guarda le caselle, e quando cambiano cambia anche lui; accanto ha
i valori di adesso, calcolati da conti_foglio, che cosi' si vede anche in un'anteprima.

- fai(dati, nome, a): (il file nuovo, che cosa e' successo), come foglio.fai. «a»: {"foglio", "tipo": colonne | barre | linee | torta, "nomi": la colonna delle etichette, "valori": una o piu' colonne di numeri,
  "titolo", "cella" (o "accanto_a", "casella"): dove metterlo}. Serve solo «valori», e nemmeno quello se di numeri c'e' una colonna sola.
- racconto(r, dove, farei): com'e' andata, con le parole con cui lo si puo' dire all'utente.

Excel rifiuta un grafico con gli elementi in un ordine diverso da quello del suo schema: qui sono scritti tutti in quell'ordine, e chi ne aggiunge uno guardi dove va (tests/test_grafico_nel_foglio.py lo controlla).

Gira sul PC, da nel_foglio. Niente librerie in piu'."""
from __future__ import annotations

import datetime
import io
import posixpath
import re
import zipfile
import zlib
from xml.parsers import expat

from . import cambia_parole, foglio
from . import conti_foglio as conti
from .conti_foglio import COLONNE, RIGHE, lettera
from .foglio import Errore, GiaCosi, _attributi, _con, _elenco, _genere, _segno, _vera
from .foglio_nuovo import _ben_scritto, _prima_della_fine

_C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_XDR = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PACCO = "http://schemas.openxmlformats.org/package/2006/relationships"
_TIPO_GRAFICO, _TIPO_DISEGNO = "application/vnd.openxmlformats-officedocument.drawingml.chart+xml", "application/vnd.openxmlformats-officedocument.drawing+xml"
_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'

_CM, _PUNTO, _PIXEL = 360_000, 12_700, 9_525   # le misure dei disegni, in EMU
_UNO_SOLO = "1B64BE"   # una serie sola: un blu tranquillo
_COLORI = ("257DE0", "F47230", "00B894", "F2A600", "EE7FAC", "008A17", "6A4CE2", "EC4647")   # in quest'ordine si distinguono anche per chi vede male i colori
_INCHIOSTRO, _GRIGIO, _GRIGLIA = "404040", "595959", "D9D9D9"
_SERIE = len(_COLORI)
_COI_NUMERI = 15       # fino a quante colonne si scrive il valore sopra a ognuna
_PUNTI = 32_000        # di piu', un grafico di Excel non ne mostra
_NOTE = 8

E_UN_GRAFICO = re.compile(r"grafic|\bchart|_chart|diagramm|istogramm|histogram|\bplot\b|\bgraph\b", re.I)
_ALTRO = re.compile(r"togl|elimin|cancell|rimuov|delet|remov|cambi|modific|spost|guard|legg", re.I)
_TIPI = (("torta", r"tort|ciambell|\bpie|donut|doughnut|spicch|fette"), ("linee", r"\bline|andament|curv|trend|spezzat"), ("barre", r"orizzontal|horizontal|\bbarre\b(?! vertical)"), ("colonne", r"colonn|column|istogramm|histogram|vertical|\bbar"))
_COME = {"colonne": "a colonne", "barre": "a barre", "linee": "a linee", "torta": "a torta"}
_NON_DICE = re.compile(r"(?:un |il )?(?:grafic[oi]|diagramm[ai]|charts?|graph|plot|auto\w*|excel)?", re.I)
_NON_SONO_VALORI = re.compile(r"(?:n|nr|num|numero|id|cod|codice|anno|year|cap|telefono|tel|cell|cellulare|mese|giorno|settimana|riga)", re.I)   # colonne di numeri che non si mettono in un grafico da sole
_IN_FILA = re.compile(r"(?:anno|year|mese|month|giorno|day|settimana|week|trimestre|ora|n|nr|numero)", re.I)   # e che invece vanno bene sotto


# ------------------------------------------------------------------ che cosa vuole

def lo_vuole(che) -> bool:
    """«grafico», «chart», «istogramma», «aggiungi_grafico». «Togli il grafico» no: quello non lo sa fare, e ne avrebbe aggiunto un altro."""
    che = str(che or "")[:80]
    return bool(E_UN_GRAFICO.search(che)) and not _ALTRO.search(che)


def _il_tipo(a: dict) -> str:
    """colonne, barre, linee o torta; "" = non l'ha detto. Puo' stare anche in «che»: «istogramma», «grafico a torta»."""
    for v, detto in ((a.get("tipo"), True), (a.get("che"), False)):
        t = " ".join(cambia_parole._liscio(str(v or "")[:80]).replace("_", " ").split())
        if trovato := next((tipo for tipo, come in _TIPI if re.search(come, t)), ""):
            return trovato
        if detto and not _NON_DICE.fullmatch(t):
            raise Errore(f"un grafico «{str(v)[:40]}» non lo so fare: «tipo» dev'essere uno di questi: {', '.join(_COME)}")
    return ""


def _parole(v) -> list[str]:
    """«Entrate» → ["Entrate"]; anche una lista, o {"colonna": "Entrate"}."""
    if isinstance(v, dict):
        v = list(v.values())
    return [t for x in (v if isinstance(v, (list, tuple)) else [v]) if x is not None and not isinstance(x, (dict, list, tuple)) and (t := " ".join(str(x)[:400].split()))]


def _ce_l_ha(libro: foglio._Libro, nome: str) -> bool:
    for f in libro.fogli:
        for t in f.tabelle:
            try:
                return bool(foglio._quale_colonna(t, nome))
            except Errore:
                continue
    return False


def _in_pezzi(libro: foglio._Libro, v) -> list[str]:
    """I nomi delle colonne dette, uno per uno: «Entrate, Uscite» sono due, se una colonna che si chiama cosi' non c'e'; «C4:C16» e' la colonna C."""
    fuori = []
    for t in _parole(v):
        if m := re.fullmatch(r"=?(?:[^!]{1,80}!)?\$?([A-Za-z]{1,3})\$?\d{1,7}(?::\$?([A-Za-z]{1,3})\$?\d{1,7})?", t):
            da, a = conti.numero(m[1]), conti.numero(m[2] or m[1])
            fuori += [lettera(c) for c in range(min(da, a), max(da, a) + 1)][:_SERIE + 1]
        elif _ce_l_ha(libro, t) or not re.search(r"[,;|+]|\s(?:e|ed|and)\s", t):
            fuori.append(t)
        else:
            fuori += [p.strip(" «»\"'") for p in re.split(r"\s*[,;|+]\s*|\s+(?:e|ed|and)\s+", t) if p.strip(" «»\"'")]
    return list(dict.fromkeys(fuori))


# ------------------------------------------------------------------ quali righe, e che cosa c'e' dentro

def _numero(f: foglio._Foglio, r: int, c: int):
    """Il numero di quella casella; None = non c'e', o non e' un numero."""
    k = f.celle.get(r, {}).get(c, foglio._VUOTA)
    v = f.leggi_valore(k)
    return v if type(v) in (int, float) and foglio._specie(f, k) != "data" else None


def _di_numeri(f: foglio._Foglio, righe: list[int], c: int) -> bool:
    piene = [r for r in righe if f.piena(f.celle.get(r, {}).get(c, foglio._VUOTA)) and str(f.valore(r, c)).strip() and not re.match(r"#[A-Z]", str(f.valore(r, c)))]   # «#DIV/0!» in una colonna di numeri non la fa diventare di testo
    return bool(piene) and sum(1 for r in piene if _numero(f, r, c) is not None) * 2 > len(piene)


def _righe_dei_dati(t: foglio._Tabella) -> list[int]:
    """Le righe dei dati, senza i totali. In una tabella fatta tutta di formule «ultima» non arriva: lo sono tutte."""
    totali = set(t.totali)
    return [r for r in t.dati if r <= t.ultima and r not in totali] or [r for r in t.dati if r not in totali]


def _i_valori(f: foglio._Foglio, t: foglio._Tabella, righe: list[int], detti: list[str]) -> list[int]:
    """Le colonne dei numeri: quelle dette, o l'unica che c'e'."""
    numeri = [c for c in range(t.c1, t.c2 + 1) if _di_numeri(f, righe, c)]
    come = lambda cc: _elenco(f"«{t.nomi[c] or lettera(c)}»" for c in cc)  # noqa: E731
    if not detti:
        suoi = [c for c in numeri if not _NON_SONO_VALORI.fullmatch(foglio._nudo(t.nomi[c]))] or numeri
        if len(suoi) == 1:
            return suoi
        raise Errore(f"dimmi con «valori» quali numeri mettere nel grafico: nel foglio «{f.nome}» ci sono {come(suoi)}" if suoi else f"nel foglio «{f.nome}» non ci sono numeri da mettere in un grafico")
    fuori = list(dict.fromkeys(foglio._quale_colonna(t, n) for n in detti))
    if len(fuori) > _SERIE:
        raise Errore(f"{len(fuori)} colonne in un grafico solo non si leggono: al massimo {_SERIE}")
    for c in fuori:
        if c in numeri or any(_numero(f, r, c) is not None for r in righe):
            continue
        nome, scritti = t.nomi[c] or lettera(c), [str(v) for r in righe if (v := f.valore(r, c)) is not None and str(v).strip()]
        perche = ("e' vuota" if not scritti else "ha delle date, non dei numeri" if any(foglio._specie(f, f.celle[r].get(c, foglio._VUOTA)) == "data" for r in righe if r in f.celle) else
                  f"ha i numeri scritti come testo («{scritti[0][:30]}»), e in un grafico varrebbero zero: prima riscrivili come numeri, con che=\"compila\"" if foglio._numero_detto(scritti[0]) else f"non ha numeri («{scritti[0][:30]}»)")
        raise Errore(f"la colonna «{nome}» {perche}" + (f". I numeri stanno in {come(numeri)}" if numeri else ""))
    return fuori


def _le_etichette(f: foglio._Foglio, t: foglio._Tabella, righe: list[int], valori: list[int], detti: list[str]) -> int:
    """La colonna con i nomi da mettere sotto: quella detta, o la prima di testo o di date. 0 = non c'e', e sotto ci vanno 1, 2, 3."""
    if detti:
        c = foglio._quale_colonna(t, detti[0])
        return 0 if c in valori else c
    for c in range(t.c1, t.c2 + 1):
        specie = [s for r in righe if (s := foglio._specie(f, f.celle.get(r, {}).get(c, foglio._VUOTA)))]
        if c in valori or len(specie) * 2 <= len(righe):
            continue
        if sum(1 for s in specie if s in ("testo", "data", "ora")) * 2 > len(specie) or _IN_FILA.fullmatch(foglio._nudo(t.nomi[c])) or all(type(v := f.valore(r, c)) is int and 1900 <= v <= 2100 for r in righe):
            return c
    return 0


def _aree(righe: list[int], totali) -> list[tuple[int, int]]:
    """Da che riga a che riga: un pezzo solo, a meno che in mezzo non ci siano dei totali."""
    fuori = [[righe[0], righe[0]]]
    for r in righe[1:]:
        if any(fuori[-1][1] < q < r for q in totali):
            fuori.append([r, r])
        fuori[-1][1] = r
    return [tuple(x) for x in fuori]


def _nascoste(f: foglio._Foglio) -> set[int]:
    fuori = set()
    for m in _segno("col").finditer(f.testa):
        b = _attributi(m[2])
        if _vera(b.get("hidden")) and b.get("min", "").isdigit() and b.get("max", "").isdigit():
            fuori.update(range(int(b["min"]), min(int(b["max"]), COLONNE) + 1))
    return fuori


# ------------------------------------------------------------------ i nomi sotto: le date si leggono «gen 26», non «2026-01-31 00:00:00»

def _mese_solo(codice: str) -> bool:
    t = foglio._NON_CONTA.sub("", codice).lower()
    return _genere(codice) == "data" and "d" not in t and "m" in t


def _come_le_date(date: list[datetime.date], numeri: list[float], codici: set[str]) -> str:
    """Il formato per l'asse. Una lettura per mese, a fine mese o all'inizio (o sempre lo stesso giorno), si dice col mese; le altre col giorno, e l'anno solo se non e' sempre lo stesso."""
    mesi = {(d.year, d.month) for d in date}
    fine = lambda d: (d + datetime.timedelta(1)).day == 1  # noqa: E731
    if all(map(_mese_solo, codici)) or len(date) > 1 and len(mesi) == len(date) and (all(d.day == 1 or fine(d) for d in date) or len({d.day for d in date}) == 1):
        return "mmm yy"
    if len({d for d in date}) == 1 and any(n % 1 for n in numeri):
        return "h:mm"
    giorno = "dd/mm" if len({d.year for d in date}) == 1 else "dd/mm/yy"
    return f"{giorno} h:mm" if any(round(n % 1, 6) for n in numeri) else giorno


def _detta_la_data(n: float, d: datetime.date, formato: str) -> str:
    """Come la scrivera' Excel con quel formato."""
    minuti = round(n % 1 * 1440)
    ora = f"{minuti // 60 % 24}:{minuti % 60:02d}"
    if formato == "mmm yy":
        return f"{foglio._MESI[d.month - 1][:3]} {d.year % 100:02d}"
    giorno = f"{d.day:02d}/{d.month:02d}" + (f"/{d.year % 100:02d}" if "yy" in formato else "")
    return ora if formato == "h:mm" else f"{giorno} {ora}" if "h" in formato else giorno


class _Nomi:
    """Le etichette: di che genere sono, il formato, e come si legge ognuna. «colonna» 0 = non ce ne sono."""

    def __init__(self, f: foglio._Foglio, colonna: int, righe: list[int]):
        self.colonna, self.formato, self.genere, self.letti = colonna, "", "testo", {}
        if not colonna:
            self.letti = {r: f"riga {r}" for r in righe}
            return
        piene = [r for r in righe if f.valore(r, colonna) is not None]
        specie, valori = {foglio._specie(f, f.celle[r][colonna]) for r in piene}, {r: f.valore(r, colonna) for r in piene}
        self.letti = {r: " ".join(f.si_legge(r, colonna).split()) for r in righe}
        codici = {f.libro.stili.codice(f.celle[r][colonna][0]) for r in piene}
        if specie == {"data"} and all(type(v) in (int, float) for v in valori.values()):
            date = {r: conti.in_data(v, f.libro.dal_1904) for r, v in valori.items()}
            if all(date.values()):
                self.genere, self.formato = "date", _come_le_date(list(date.values()), list(valori.values()), codici)
                self.letti.update({r: _detta_la_data(valori[r], d, self.formato) for r, d in date.items()})
        elif specie and specie <= {"numero", "ora", "percento"} and all(type(v) in (int, float) for v in valori.values()):
            self.genere, self.formato = "numeri", next(iter(sorted(codici)), "General")


# ------------------------------------------------------------------ dove metterlo: accanto alla tabella, senza coprire niente

class _Misure:
    """Quanto e' larga ogni colonna e alta ogni riga, in EMU: un disegno dice da che casella a che casella sta."""

    def __init__(self, f: foglio._Foglio):
        self.f, a = f, foglio._primo(f.testa, "sheetFormatPr") or {}
        quanto = lambda t, se_no: float(t) if re.fullmatch(r"\d{1,4}(?:\.\d{1,20})?", t or "") else se_no  # noqa: E731
        self.larga, self.alta, self.colonne, self.righe = self._pixel(quanto(a.get("defaultColWidth"), 9.140625)), int(quanto(a.get("defaultRowHeight"), 15) * _PUNTO) or 15 * _PUNTO, [], {}
        for m in _segno("col").finditer(f.testa):
            b = _attributi(m[2])
            if b.get("min", "").isdigit() and b.get("max", "").isdigit():
                self.colonne.append((int(b["min"]), int(b["max"]), 0 if _vera(b.get("hidden")) else self._pixel(quanto(b.get("width"), 0)) or self.larga))
        for r, (_s, attr, _d) in f.righe.items():
            if "ht=" in attr or "hidden" in attr:
                b = _attributi(attr)
                self.righe[r] = 0 if _vera(b.get("hidden")) else int(quanto(b.get("ht"), 0) * _PUNTO) or self.alta

    @staticmethod
    def _pixel(w: float) -> int:
        return int(w * 7 + 0.5) * _PIXEL

    def colonna(self, c: int) -> int:
        return next((w for a, b, w in self.colonne if a <= c <= b), self.larga)

    def riga(self, r: int) -> int:
        return self.righe.get(r, self.alta)

    @staticmethod
    def dopo(da: int, quanto: int, misura, ultima: int) -> tuple[int, int]:
        """Dove si arriva partendo dall'inizio di «da»: (la casella, quanto ci si entra)."""
        while da < ultima and quanto >= (m := misura(da)):
            quanto, da = quanto - m, da + 1
        return da, max(0, min(quanto, misura(da)))


def _occupati(libro: foglio._Libro, f: foglio._Foglio, m: _Misure) -> list[tuple[int, int, int, int]]:
    """Dove stanno gia' immagini, grafici e forme: (colonna, riga, colonna, riga)."""
    fuori = []
    for tipo, pezzo in libro.legami(f.pezzo).values():
        for q in re.finditer(r"<((?:[\w.-]++:)?+)(twoCellAnchor|oneCellAnchor|absoluteAnchor)\b.*?</\1\2\s*+>", libro.testo(pezzo) if tipo == "drawing" and pezzo else "", re.S):
            nn = [int(n) for n in re.findall(r"<(?:[\w.-]++:)?+(?:col|colOff|row|rowOff)>\s*+(-?\d{1,12})\s*+<", q[0])[:8]]
            largo, alto = (int(_attributi(e[2]).get(k, "0") or 0) for k in ("cx", "cy")) if (e := _segno("ext").search(q[0])) else (0, 0)
            if q[2] == "absoluteAnchor":
                p = foglio._primo(q[0], "pos") or {}
                c1, da_c = m.dopo(1, int(p.get("x", 0)), m.colonna, COLONNE)
                r1, da_r = m.dopo(1, int(p.get("y", 0)), m.riga, RIGHE)
            elif len(nn) >= 4:
                c1, da_c, r1, da_r = nn[0] + 1, nn[1], nn[2] + 1, nn[3]
            else:
                continue
            fuori.append((c1, r1, nn[4] + 1, nn[6] + 1) if len(nn) == 8 else (c1, r1, m.dopo(c1, da_c + largo, m.colonna, COLONNE)[0], m.dopo(r1, da_r + alto, m.riga, RIGHE)[0]))
    return fuori


def _ultima_piena(f: foglio._Foglio, r1: int, r2: int) -> int:
    """L'ultima colonna dove c'e' qualcosa, fra quelle righe: caselle scritte, unite, tabelle."""
    return max((*(max((c for c, k in cc.items() if f.piena(k)), default=0) for r, cc in f.celle.items() if r1 <= r <= r2), *(z[2] for z in (*f.unite(), *(o.zona for o in f.oggetti)) if z[1] <= r2 and z[3] >= r1)), default=0)


def _posto(libro: foglio._Libro, f: foglio._Foglio, t: foglio._Tabella, largo: int, alto: int, detta: str) -> tuple[tuple[int, int, int, int, int, int], str]:
    """((colonna, riga, colonna di fine, quanto ci entra, riga di fine, quanto ci entra), la casella chiesta se li' non ci stava)."""
    m, chiesta = _Misure(f), ""
    presi = _occupati(libro, f, m)

    def fin_dove(c: int, r: int) -> tuple[int, int, int, int, int, int]:
        return c, r, *m.dopo(c, largo, m.colonna, COLONNE), *m.dopo(r, alto, m.riga, RIGHE)

    def coperto(z) -> tuple | None:
        return next((q for q in presi if q[0] <= z[2] and q[2] >= z[0] and q[1] <= z[4] and q[3] >= z[1]), None)
    if qui := foglio._posto(detta.rpartition("!")[2]) if detta else None:
        z = fin_dove(qui[1], qui[0])
        if not coperto(z) and not any(z[0] <= c <= z[2] and f.piena(k) for r, cc in f.celle.items() if z[1] <= r <= z[4] for c, k in cc.items()) and not any(q[0] <= z[2] and q[2] >= z[0] and q[1] <= z[4] and q[3] >= z[1] for q in f.unite()):
            return z, ""
        chiesta = detta.rpartition("!")[2].upper().replace("$", "")
    r = t.testa or t.prima
    c = t.c2 + 2
    for _giro in range(300):
        z = fin_dove(c, r)
        if (ultima := _ultima_piena(f, z[1], z[4])) + 2 > c:
            c = ultima + 2
        elif q := coperto(z):   # un altro grafico: questo va sotto
            r = q[3] + 2
        else:
            break
    else:
        raise Errore(f"accanto alla tabella non c'e' posto per un grafico: {foglio._A_MANO}")
    if z[2] >= COLONNE or z[4] >= RIGHE:
        raise Errore(f"il foglio finisce prima, e il grafico non ci sta: {foglio._A_MANO}")
    return z, chiesta


# ------------------------------------------------------------------ il grafico, nell'ordine che vuole Excel

def _pulito(t) -> str:
    """Un testo dentro a un XML."""
    return cambia_parole._chiudi(re.sub(r"[\x7f\ud800-\udfff\ufffe\uffff]", "", str(t))).replace('"', "&quot;")


def _pieno(colore: str) -> str:
    return f'<a:solidFill><a:srgbClr val="{colore}"/></a:solidFill>'


def _linea(colore: str, spessa: int = 9525) -> str:
    return f'<a:ln w="{spessa}" cap="rnd">{_pieno(colore)}<a:round/></a:ln>' if colore else "<a:ln><a:noFill/></a:ln>"


def _lettere(grandi: int, colore: str = _GRIGIO) -> str:
    return f'<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="{grandi}" b="0">{_pieno(colore)}</a:defRPr></a:pPr><a:endParaRPr lang="it-IT"/></a:p></c:txPr>'


def _cache(che: str, voci: list, formato: str = "") -> str:
    """I valori di adesso: «None» = quella casella e' vuota."""
    return (f"<c:{che}>" + (f"<c:formatCode>{_pulito(formato)}</c:formatCode>" if formato else "") + f'<c:ptCount val="{len(voci)}"/>'
            + "".join(f'<c:pt idx="{i}"><c:v>{_pulito(v)}</c:v></c:pt>' for i, v in enumerate(voci) if v is not None) + f"</c:{che}>")


class _Serie:
    """Una colonna di numeri: come si chiama, dove sta, i valori e il loro formato."""

    def __init__(self, f: foglio._Foglio, t: foglio._Tabella, c: int, righe: list[int], viste: list[int], dove):
        self.c, self.nome, self.dove = c, t.nomi.get(c) or f"Colonna {lettera(c)}", dove(c)
        testa = f.celle.get(t.testa, {}).get(c) if t.testa else None
        self.suo_nome = dove(c, t.testa) if testa and f.piena(testa) and f.si_legge(t.testa, c).strip() else ""   # «Data» unita a quella di sopra: il nome non sta qui
        self.valori = {r: _numero(f, r, c) for r in dict.fromkeys((*righe, *viste))}
        self.numeri = [v for r in viste if (v := self.valori[r]) is not None]
        self.codice = next((f.libro.stili.codice(f.celle[r][c][0]) for r in viste if self.valori[r] is not None), "General")
        self.letti = {r: f.si_legge(r, c) for r in righe if self.valori[r] is not None}
        self.a_parole = any(type(f.valore(r, c)) is str for r in viste)   # anche «=SE(B9="";"";B9-B8)», nei mesi che devono ancora venire

    def formato(self) -> str:
        """Per i valori scritti sulle colonne: quello del foglio. Se li' non ce n'e' uno, al massimo due cifre dopo la virgola."""
        cifre = max((len(f"{round(v, 2):.2f}".rstrip("0").partition(".")[2]) for v in self.numeri), default=0)
        codice = self.codice if _genere(self.codice) else f"#,##0.{'0' * cifre}" if cifre else "0"
        return f"{codice};-{codice};;" if self.a_parole and len(foglio._sezioni(codice)) == 1 else codice   # una casella con delle parole Excel la conta zero: quello «0» sotto a dicembre non si scrive

    def sull_asse(self, alto: float) -> str:
        """Sull'asse bastano numeri tondi."""
        che = _genere(self.codice)
        if che == "percento":
            return "0%" if alto >= 0.05 else "0.0%"
        if che in ("ora", "durata"):
            return "[h]:mm"
        if foglio._MONETE.search(self.codice):
            return '#,##0\\ "€"' if "€" in self.codice and alto >= 20 else self.codice
        return "#,##0" if alto >= 1000 else "General"


def _una_serie(i: int, s: _Serie, tipo: str, colore: str, nomi: str, viste: list[int], coi_numeri: bool) -> str:
    """<c:ser>: idx, order, tx, spPr, invertIfNegative | marker, dPt, dLbls, cat, val, smooth."""
    nome = f"<c:tx><c:strRef><c:f>{_pulito(s.suo_nome)}</c:f>{_cache('strCache', [s.nome])}</c:strRef></c:tx>" if s.suo_nome else f"<c:tx><c:v>{_pulito(s.nome)}</c:v></c:tx>"
    valori = f"<c:val><c:numRef><c:f>{_pulito(s.dove)}</c:f>{_cache('numCache', [None if (v := s.valori[r]) is None else repr(v) for r in viste], s.codice)}</c:numRef></c:val>"
    capo = f'<c:ser><c:idx val="{i}"/><c:order val="{i}"/>{nome}'
    mostra = lambda valore, categoria, parte: f'<c:showLegendKey val="0"/><c:showVal val="{valore}"/><c:showCatName val="{categoria}"/><c:showSerName val="0"/><c:showPercent val="{parte}"/><c:showBubbleSize val="0"/>'  # noqa: E731
    vuoto = "<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>"
    if tipo == "linee":
        punti = (f'<c:marker><c:symbol val="circle"/><c:size val="6"/><c:spPr>{_pieno(colore)}{_linea("FFFFFF")}</c:spPr></c:marker>' if len(viste) <= 31 else '<c:marker><c:symbol val="none"/></c:marker>')
        return f'{capo}<c:spPr>{_linea(colore, 22225)}</c:spPr>{punti}{nomi}{valori}<c:smooth val="0"/></c:ser>'
    if tipo == "torta":
        fette = "".join(f'<c:dPt><c:idx val="{n}"/><c:bubble3D val="0"/><c:spPr>{_pieno(x)}{_linea("FFFFFF", 19050)}</c:spPr></c:dPt>' for n, x in enumerate(_COLORI[:len(viste)]))
        poche = len(viste) <= _SERIE   # di piu', i nomi accanto alle fette si accavallano: vanno nella legenda
        detti = (f'<c:dLbls><c:numFmt formatCode="0%" sourceLinked="0"/>{vuoto}{_lettere(900)}<c:dLblPos val="outEnd"/>{mostra(0, int(poche), 1)}' + ("<c:separator>\n</c:separator>" if poche else "") + '<c:showLeaderLines val="1"/></c:dLbls>')
        return f'{capo}<c:spPr>{_linea("FFFFFF", 19050)}</c:spPr>{fette}{detti}{nomi}{valori}</c:ser>'
    detti = f'<c:dLbls><c:numFmt formatCode="{_pulito(s.formato())}" sourceLinked="0"/>{vuoto}{_lettere(900)}<c:dLblPos val="outEnd"/>{mostra(1, 0, 0)}</c:dLbls>' if coi_numeri else ""
    return f'{capo}<c:spPr>{_pieno(colore)}</c:spPr><c:invertIfNegative val="0"/>{detti}{nomi}{valori}</c:ser>'


def _gli_assi(tipo: str, serie: list[_Serie], formato: str) -> str:
    """<c:catAx> e <c:valAx>. L'asse sotto e' di categorie anche con le date: con «auto» Excel ne farebbe uno di giorni, e le colonne di dodici mesi verrebbero sottili come fili."""
    tutti = [v for s in serie for v in s.numeri]
    alto, basso = max(tutti, default=0), min(tutti, default=0)
    largo, sdraiato = max(abs(alto), abs(basso)), tipo == "barre"
    da_zero = tipo != "linee" and (basso > 0 and alto - basso < alto / 4 or alto < 0 and alto - basso < -basso / 4)   # valori vicini: Excel farebbe partire le colonne a meta', e una piccola differenza sembrerebbe enorme
    limiti = ('<c:min val="0"/>' if basso > 0 else '<c:max val="0"/>') if da_zero else ""
    sotto = (f'<c:catAx><c:axId val="111111111"/><c:scaling><c:orientation val="{"maxMin" if sdraiato else "minMax"}"/></c:scaling><c:delete val="0"/><c:axPos val="{"l" if sdraiato else "b"}"/>'
             f'<c:numFmt formatCode="{_pulito(formato or "General")}" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="{"low" if basso < 0 else "nextTo"}"/>'
             f'<c:spPr>{_linea("BFBFBF")}</c:spPr>{_lettere(900)}<c:crossAx val="222222222"/><c:crosses val="autoZero"/><c:auto val="0"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/><c:noMultiLvlLbl val="1"/></c:catAx>')
    accanto = (f'<c:valAx><c:axId val="222222222"/><c:scaling><c:orientation val="minMax"/>{limiti}</c:scaling><c:delete val="0"/><c:axPos val="{"b" if sdraiato else "l"}"/><c:majorGridlines><c:spPr>{_linea(_GRIGLIA)}</c:spPr></c:majorGridlines>'
               f'<c:numFmt formatCode="{_pulito(serie[0].sull_asse(largo))}" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/><c:spPr>{_linea("")}</c:spPr>{_lettere(900)}'
               f'<c:crossAx val="111111111"/><c:crosses val="{"max" if sdraiato else "autoZero"}"/><c:crossBetween val="between"/></c:valAx>')   # a barre la prima riga sta in alto, e i numeri restano sotto
    return sotto + accanto


def _scritto(tipo: str, titolo: str, serie: list[_Serie], nomi: _Nomi, q: _Righe, coi_numeri: bool) -> str:
    """Il pezzo xl/charts/chartN.xml."""
    sotto, viste = "", q.viste
    if q.nomi and nomi.genere == "testo":
        sotto = f"<c:cat><c:strRef><c:f>{_pulito(q.dove(q.nomi))}</c:f>{_cache('strCache', [nomi.letti.get(r) or None for r in viste])}</c:strRef></c:cat>"
    elif q.nomi:
        sotto = f"<c:cat><c:numRef><c:f>{_pulito(q.dove(q.nomi))}</c:f>{_cache('numCache', [None if (v := q.f.valore(r, q.nomi)) is None else repr(v) for r in viste], nomi.formato)}</c:numRef></c:cat>"
    tutte = "".join(_una_serie(i, s, tipo, _UNO_SOLO if len(serie) == 1 else _COLORI[i], sotto, viste, coi_numeri) for i, s in enumerate(serie))
    assi = '<c:axId val="111111111"/><c:axId val="222222222"/>'
    if tipo == "torta":
        disegno = f'<c:pieChart><c:varyColors val="1"/>{tutte}<c:firstSliceAng val="0"/></c:pieChart>'
    elif tipo == "linee":
        disegno = f'<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>{tutte}<c:marker val="1"/>{assi}</c:lineChart>'
    else:
        disegno = (f'<c:barChart><c:barDir val="{"bar" if tipo == "barre" else "col"}"/><c:grouping val="clustered"/><c:varyColors val="0"/>{tutte}<c:gapWidth val="{60 if len(serie) == 1 else 80}"/>'
                   + ('<c:overlap val="-8"/>' if len(serie) > 1 else "") + f"{assi}</c:barChart>")
    assi = "" if tipo == "torta" else _gli_assi(tipo, serie, nomi.formato)
    legenda = (f'<c:legend><c:legendPos val="{"r" if tipo == "torta" else "b"}"/><c:overlay val="0"/>{_lettere(900)}</c:legend>' if len(serie) > 1 or tipo == "torta" and len(viste) > _SERIE else "")
    return (f'{_XML}<c:chartSpace xmlns:c="{_C}" xmlns:a="{_A}" xmlns:r="{_R}"><c:date1904 val="{int(q.f.libro.dal_1904)}"/><c:lang val="it-IT"/><c:roundedCorners val="0"/><c:chart>'
            f'<c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="1300" b="0">{_pieno(_INCHIOSTRO)}</a:defRPr></a:pPr><a:r><a:rPr lang="it-IT" sz="1300" b="0">{_pieno(_INCHIOSTRO)}</a:rPr><a:t>{_pulito(titolo)}</a:t></a:r></a:p></c:rich></c:tx>'
            f'<c:overlay val="0"/></c:title><c:autoTitleDeleted val="0"/><c:plotArea><c:layout/>{disegno}{assi}<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr></c:plotArea>{legenda}'
            f'<c:plotVisOnly val="{int(q.solo_viste)}"/><c:dispBlanksAs val="gap"/></c:chart><c:spPr>{_pieno("FFFFFF")}{_linea(_GRIGLIA)}</c:spPr>'
            '<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr/></a:pPr><a:endParaRPr lang="it-IT"/></a:p></c:txPr></c:chartSpace>')


def _riquadro(p: str, z: tuple[int, int, int, int, int, int], numero: int, nome: str, descritto: str, rid: str) -> str:
    """Il posto del grafico nel disegno: si sposta con le caselle, ma non si allarga con loro."""
    c1, r1, c2, dentro_c, r2, dentro_r = z
    return (f'<{p}twoCellAnchor editAs="oneCell"><{p}from><{p}col>{c1 - 1}</{p}col><{p}colOff>0</{p}colOff><{p}row>{r1 - 1}</{p}row><{p}rowOff>0</{p}rowOff></{p}from>'
            f'<{p}to><{p}col>{c2 - 1}</{p}col><{p}colOff>{dentro_c}</{p}colOff><{p}row>{r2 - 1}</{p}row><{p}rowOff>{dentro_r}</{p}rowOff></{p}to>'
            f'<{p}graphicFrame macro="" xmlns:a="{_A}"><{p}nvGraphicFramePr><{p}cNvPr id="{numero}" name="{_pulito(nome)}" descr="{_pulito(descritto)}"/><{p}cNvGraphicFramePr/></{p}nvGraphicFramePr><{p}xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></{p}xfrm>'
            f'<a:graphic><a:graphicData uri="{_C}"><c:chart xmlns:c="{_C}" xmlns:r="{_R}" r:id="{rid}"/></a:graphicData></a:graphic></{p}graphicFrame><{p}clientData/></{p}twoCellAnchor>')


# ------------------------------------------------------------------ dentro al pacchetto

# Quello che in un foglio sta dopo <drawing>: messo piu' in la', Excel dice che il file e' rovinato. «AlternateContent» e' la busta dei pulsanti.
_DOPO_IL_DISEGNO = frozenset(("legacyDrawing", "legacyDrawingHF", "drawingHF", "picture", "oleObjects", "controls", "webPublishItems", "tableParts", "extLst", "AlternateContent"))


def _figli(apre: str, coda: bytes) -> list[tuple[str, int]]:
    """Gli elementi dopo le righe del foglio, uno per uno, e dove cominciano; l'ultimo e' la chiusura del foglio («»). Non quelli dentro agli altri: un colore automatico ha un «extLst» suo."""
    davanti, fuori, dentro = apre.encode(), [], 0
    p = expat.ParserCreate()

    def inizia(nome: str, _a: dict) -> None:
        nonlocal dentro
        if dentro == 1:
            fuori.append((nome.rpartition(":")[2], p.CurrentByteIndex - len(davanti)))
        dentro += 1

    def finisce(_nome: str) -> None:
        nonlocal dentro
        dentro -= 1
        if not dentro:
            fuori.append(("", p.CurrentByteIndex - len(davanti)))
    p.StartElementHandler, p.EndElementHandler = inizia, finisce
    p.Parse(davanti + coda, True)
    return fuori


class _Pacco:
    """Quello che si aggiunge al file: i pezzi nuovi, e che cosa e' entrato in quelli che c'erano gia'."""

    def __init__(self, libro: foglio._Libro):
        self.libro, self.nuovi, self.entrati = libro, {}, {}
        self.strano = f"dentro e' fatto in un modo che non conosco: {foglio._A_MANO}"

    def libero(self, cartella: str, nome: str) -> str:
        """Il primo numero che non ha nessuno: «xl/charts/chart3.xml»."""
        suo = next(n for n in range(1, 100_000) if f"{cartella}{nome}{n}.xml".lower() not in self.libro.nomi and f"{cartella}_rels/{nome}{n}.xml.rels".lower() not in self.libro.nomi)
        return f"{cartella}{nome}{suo}.xml"

    def in_fondo(self, pezzo: str, elenco: str, che: str) -> None:
        """Una voce in piu' in fondo a un elenco dell'XML."""
        x = self.libro.testo(pezzo)
        if (m := _segno(elenco).search(x)) and m[3]:   # <Relationships/>: era vuoto
            x = f"{x[:m.start()]}<{m[1]}{elenco}{m[2]}></{m[1]}{elenco}>{x[m.end():]}"
        self._entra(pezzo, x, _prima_della_fine(x, elenco, che), che)

    def _entra(self, pezzo: str, era: str, nuovo: str, che: str) -> None:
        self.entrati.setdefault(pezzo, [era, []])[1].append(che)
        self.libro.metti(pezzo, nuovo)

    def lega(self, pezzo: str, tipo: str, meta: str) -> str:
        """Il legame da un pezzo a un altro: il suo «rId»."""
        cartella, _s, nome = pezzo.rpartition("/")
        dove = f"{cartella}/_rels/{nome}.rels".lstrip("/")
        voce = lambda p, rid: f'<{p}Relationship Id="{rid}" Type="{_R}/{tipo}" Target="{_pulito(posixpath.relpath("/" + meta, "/" + cartella))}"/>'  # noqa: E731
        if not (suo := self.libro.vero(dove)):
            self.nuovi[dove] = f'{_XML}<Relationships xmlns="{_PACCO}">{voce("", "rId1")}</Relationships>'
            return "rId1"
        x = self.libro.testo(suo)
        radice, visti = _segno("Relationships").search(x), {_attributi(m[2]).get("Id", "").lower() for m in _segno("Relationship").finditer(x)}
        if not radice:
            raise Errore(self.strano)
        rid = next(f"rId{k}" for k in range(len(visti) + 1, 100_000) if f"rid{k}" not in visti)
        self.in_fondo(suo, "Relationships", voce(radice[1], rid))
        return rid

    def dichiara(self, pezzo: str, tipo: str) -> None:
        tipi = self.libro.vero("[Content_Types].xml")
        if not tipi or not (radice := _segno("Types").search(self.libro.testo(tipi))):
            raise Errore(self.strano)
        self.in_fondo(tipi, "Types", f'<{radice[1]}Override PartName="{_pulito("/" + pezzo)}" ContentType="{tipo}"/>')

    def nel_foglio(self, f: foglio._Foglio, rid: str) -> None:
        """<drawing r:id="…"/>, al posto che gli tocca."""
        x = self.libro.testo(f.pezzo)
        radice, righe = _segno("worksheet").search(x), _segno("sheetData").search(x)
        fine = -1 if not radice or not righe else righe.end() if righe[3] else x.find(">", x.rfind(f"</{righe[1]}sheetData", righe.end())) + 1
        if fine < (righe.end() if righe else 0):
            raise Errore(self.strano)
        coda = x[fine:].encode()
        try:
            figli = _figli(radice[0], coda)
        except expat.ExpatError as exc:
            raise Errore(self.strano) from exc
        qui = next(dove for nome, dove in figli if not nome or nome in _DOPO_IL_DISEGNO)
        if any(nome not in _DOPO_IL_DISEGNO for nome, dove in figli if nome and dove > qui) or any(nome == "drawing" for nome, _d in figli):
            raise Errore(self.strano)
        r = next((k.partition(":")[2] for k, v in _attributi(radice[2]).items() if k.startswith("xmlns:") and v == _R), "")
        suo = f"{r}:id" if r else f'xmlns:r="{_R}" r:id'   # chi scrive fogli senza disegni non sempre dichiara quel prefisso in cima
        che = f'<{radice[1]}drawing {suo}="{rid}"/>'
        self._entra(f.pezzo, x, x[:fine] + coda[:qui].decode() + che + coda[qui:].decode(), che)

    def chiuso(self) -> bytes:
        fuori = io.BytesIO(self.libro.richiuso())
        with zipfile.ZipFile(fuori, "a", zipfile.ZIP_DEFLATED) as z:
            for nome, x in self.nuovi.items():
                z.writestr(nome, x.encode())
        return fuori.getvalue()


def _il_disegno(libro: foglio._Libro, f: foglio._Foglio) -> str:
    """Il pezzo coi disegni di questo foglio; "" = non ne ha."""
    f.celle   # noqa: B018 - lo legge
    m = _segno("drawing").search(f.coda)
    if not m:
        return ""
    tipo, pezzo = libro.legami(f.pezzo).get(foglio._suo(_attributi(m[2]), "id"), ("", ""))
    if tipo != "drawing" or not pezzo:
        raise Errore("e' rovinato, un disegno non si trova: aprilo col suo programma, che forse lo ripara")
    return pezzo


def _messo(libro: foglio._Libro, f: foglio._Foglio, grafico: str, z: tuple, descritto: str) -> bytes:
    """Il file col grafico in piu'."""
    if "purl.oclc.org/ooxml" in (_segno("workbook").search(libro.testo(libro.pezzo)) or [""])[0]:
        raise Errore(f"e' salvato nel formato «Strict Open XML», dove un grafico non lo so mettere: {foglio._A_MANO}")
    pacco, cartella, suo = _Pacco(libro), libro.pezzo.rpartition("/")[0], _il_disegno(libro, f)
    cartella = cartella + "/" * bool(cartella)
    pezzo, disegno = pacco.libero(f"{cartella}charts/", "chart"), suo or pacco.libero(f"{cartella}drawings/", "drawing")
    pacco.nuovi[pezzo] = grafico
    if suo:
        x = libro.testo(suo)
        radice = _segno("wsDr").search(x)
        if not radice:
            raise Errore(pacco.strano)
        numeri, quanti = [int(n) for m in _segno("cNvPr").finditer(x) if (n := _attributi(m[2]).get("id", "")).isdigit()], sum(1 for t, _p in libro.legami(suo).values() if t == "chart")
        pacco.in_fondo(suo, "wsDr", _riquadro(radice[1], z, max(numeri, default=1) + 1, f"Grafico {quanti + 1}", descritto, pacco.lega(suo, "chart", pezzo)))
    else:
        pacco.nuovi[disegno] = f'{_XML}<xdr:wsDr xmlns:xdr="{_XDR}" xmlns:a="{_A}">{_riquadro("xdr:", z, 2, "Grafico 1", descritto, pacco.lega(disegno, "chart", pezzo))}</xdr:wsDr>'
        pacco.nel_foglio(f, pacco.lega(f.pezzo, "drawing", disegno))
        pacco.dichiara(disegno, _TIPO_DISEGNO)
    pacco.dichiara(pezzo, _TIPO_GRAFICO)
    dati = pacco.chiuso()
    _riguardato(pacco, dati, f, disegno, pezzo)
    return dati


def _riguardato(pacco: _Pacco, dati: bytes, f: foglio._Foglio, disegno: str, pezzo: str) -> None:
    """Riaperto da zero: i pezzi di prima ci sono tutti e quelli non toccati sono uguali byte per byte; quelli toccati, tolto quello che e' entrato, sono quelli di prima; e dal foglio si arriva al grafico."""
    libro = pacco.libro
    try:
        dopo = foglio._Libro(dati)
        voci = {v.filename: v for v in dopo.voci}
        giusto = (list(voci) == [v.filename for v in libro.voci] + list(pacco.nuovi) and dopo.zip.testzip() is None
                  and all((voci[v.filename].CRC, voci[v.filename].file_size) == (v.CRC, v.file_size) for v in libro.voci if v.filename not in libro.nuovi)
                  and set(libro.nuovi) == set(pacco.entrati) and all(_ben_scritto(dopo.zip.read(n)) for n in (*pacco.entrati, *pacco.nuovi))
                  and all(_senza(dopo.testo(n), messi) == era for n, (era, messi) in pacco.entrati.items())
                  and [(g.nome, g.pezzo, g.nascosto) for g in dopo.fogli] == [(g.nome, g.pezzo, g.nascosto) for g in libro.fogli]
                  and _il_disegno(dopo, g := dopo.per_nome[f.chiave]) == disegno and ("drawing", disegno) in dopo.legami(g.pezzo).values() and ("chart", pezzo) in dopo.legami(disegno).values()
                  and dopo.tipi[disegno] == _TIPO_DISEGNO and dopo.tipi[pezzo] == _TIPO_GRAFICO)
    except (Errore, zipfile.BadZipFile, zlib.error, KeyError, ValueError) as exc:
        raise Errore(foglio._NON_TORNA.format("il grafico")) from exc
    if not giusto:
        raise Errore(foglio._NON_TORNA.format("il grafico"))


def _senza(x: str, messi: list[str]) -> str:
    for che in reversed(messi):
        x = "".join(x.rpartition(che)[::2])
    return x


def _c_e_gia(libro: foglio._Libro, f: foglio._Foglio, tipo: str, dove: list[str]) -> bool:
    """Un grafico dello stesso tipo, che guarda le stesse caselle: un'AI che ripete la chiamata ne farebbe due, uno sotto all'altro."""
    suo = _il_disegno(libro, f)
    come = {"torta": r"<(?:[\w.-]++:)?+pieChart>", "linee": r"<(?:[\w.-]++:)?+lineChart>", "barre": r"<(?:[\w.-]++:)?+barDir\s+val=\"bar\"", "colonne": r"<(?:[\w.-]++:)?+barDir\s+val=\"col\""}[tipo]
    for t, p in libro.legami(suo).values() if suo else ():
        if t == "chart" and p and re.search(come, x := libro.testo(p)):
            guarda = [q for m in foglio._elemento("(?:cat|val)").finditer(x) for q in re.findall(r"<(?:[\w.-]++:)?+f>([^<]*+)<", m[3] or "")]
            if {cambia_parole._apri(q).replace("'", "") for q in guarda} == {d.replace("'", "") for d in dove}:
                return True
    return False


# ------------------------------------------------------------------ una richiesta, dall'inizio alla fine

def _grande(tipo: str, serie: list[_Serie], punti: int, coi_numeri: bool) -> tuple[int, int]:
    """Quanto e' largo e alto: con tanti punti si allarga, e sopra a ogni colonna il suo valore ci deve stare."""
    lungo = max((len(x) for s in serie for x in s.letti.values()), default=1) if coi_numeri else 0
    if tipo == "torta":
        return int(14 * _CM), int(9 * _CM)
    if tipo == "barre":
        return 16 * _CM, int(min(28, max(8.5, 2.6 + punti * (0.3 + 0.35 * len(serie)))) * _CM)
    passo = 0.35 if tipo == "linee" else max(0.55 + 0.3 * len(serie), lungo * 0.19 + 0.2)
    return int(min(30, max(16, 2.5 + punti * passo)) * _CM), int(8.5 * _CM)


def _per_una_torta(serie: list[_Serie], nomi: _Nomi, viste: list[int]) -> None:
    if len(serie) > 1:
        raise Errore(f"una torta mostra una colonna sola, e qui sono {len(serie)}: dimmi quale con «valori», o usa tipo=\"colonne\"")
    if min(serie[0].numeri) < 0:
        raise Errore("in una torta i numeri sotto zero non si possono mettere (sembrerebbero fette come le altre): usa tipo=\"colonne\"")
    if sum(serie[0].numeri) <= 0:
        raise Errore("una torta di soli zeri sarebbe vuota")
    if doppie := _ripetuti(nomi, viste):
        raise Errore(f"in una torta ogni nome va una volta sola, e qui si ripetono ({_elenco(f'«{n}» {q} volte' for n, q in doppie[:5])}): prima serve una tabella con un totale per ognuno (che=\"foglio\", con =SOMMA.SE), e il grafico si fa su quella")


def _ripetuti(nomi: _Nomi, righe: list[int]) -> list[tuple[str, int]]:
    """I nomi scritti in piu' righe, e quante volte."""
    quante = {}
    for r in righe if nomi.colonna and nomi.genere == "testo" else ():
        if n := nomi.letti.get(r):
            quante[n] = quante.get(n, 0) + 1
    return sorted(((n, q) for n, q in quante.items() if q > 1), key=lambda x: -x[1])


class _Righe:
    """Le righe del grafico. «righe»: quelle dei dati; «fuori»: quelle in cima senza ancora un valore (la prima lettura del contatore non ha un consumo); «tutte»: anche quelle vuote in mezzo; «viste»: quelle che Excel mostra."""

    def __init__(self, f: foglio._Foglio, t: foglio._Tabella, valori: list[int], detti_nomi: list[str]):
        righe = _righe_dei_dati(t)
        c = _le_etichette(f, t, righe, valori, detti_nomi)
        while t.oggetto and len(righe) > 1 and c and foglio._TOTALE.match(f.si_legge(righe[-1], c)):   # «Totale» scritto a mano nell'ultima riga di una tabella di Excel
            righe.pop()
        prima = next((i for i, r in enumerate(righe) if any(_numero(f, r, v) is not None for v in valori)), None)
        if prima is None:
            raise Errore("nelle righe dei dati non c'e' nessun numero da mettere nel grafico")
        self.f, self.t, self.valori, self.fuori, self.coda, self.chi = f, t, valori, righe[:prima], [], "'" + f.nome.replace("'", "''") + "'!"
        self.nomi = _le_etichette(f, t, righe[prima:], valori, detti_nomi)   # la colonna delle etichette; 0 = non c'e'
        self._conta(righe[prima:])

    def _conta(self, righe: list[int]) -> None:
        self.righe, self.aree = righe, _aree(righe, self.t.totali)
        self.tutte = [r for r1, r2 in self.aree for r in range(r1, r2 + 1)]
        if len(self.tutte) > _PUNTI:
            raise Errore(f"{len(self.tutte)} righe in un grafico non ci stanno: al massimo {_PUNTI}. Serve prima una tabella piu' corta, per esempio un totale per mese")
        # Excel non mostra le righe e le colonne nascoste. Se e' nascosta proprio la colonna dei numeri il grafico sarebbe vuoto: allora si mostra tutto.
        via = set(foglio._Ambiente(self.f.libro).nascoste(self.f.chiave))
        self.solo_viste = not _nascoste(self.f) & {*self.valori, self.nomi} and any(r not in via for r in self.tutte)
        self.viste = [r for r in self.tutte if r not in via] if self.solo_viste else self.tutte

    def senza_coda(self, tipo: str) -> None:
        """I mesi in fondo che non hanno ancora un valore. In un grafico a colonne il loro posto resta, e si riempie da solo; una linea invece scenderebbe a zero (se li' c'e' una formula che da' un vuoto), e una torta avrebbe delle
        fette da 0%."""
        righe = list(self.righe)
        while len(righe) > 1 and all(_numero(self.f, righe[-1], c) is None and (tipo == "torta" or type(self.f.valore(righe[-1], c)) is str) for c in self.valori):
            self.coda = [righe.pop(), *self.coda]
        if self.coda:
            self._conta(righe)

    def dove(self, c: int, r: int = 0) -> str:
        """«'Contatore'!$C$5:$C$16»; con dei totali in mezzo, piu' pezzi fra parentesi."""
        pezzi = [f"{self.chi}${lettera(c)}${r1}" + (f":${lettera(c)}${r2}" if r2 > r1 else "") for r1, r2 in ([(r, r)] if r else self.aree)]
        return pezzi[0] if len(pezzi) == 1 else f"({','.join(pezzi)})"


def _quale_tabella(L: foglio._Lavoro, a: dict) -> tuple[foglio._Foglio, foglio._Tabella, list[str], list[str]]:
    """(il foglio, la tabella, le colonne di numeri dette, quella delle etichette)."""
    sotto, sopra = a.get("nomi") or a.get("etichette"), a.get("valori")
    if a.get("colonna"):   # detta cosi', e' quella dei numeri se non ce n'e' un'altra
        sotto, sopra = sotto or (a["colonna"] if sopra else None), sopra or a["colonna"]
    detti, detti_nomi = _in_pezzi(L.libro, sopra), _in_pezzi(L.libro, sotto)[:1]
    L.a = {"che": "grafico", "foglio": a.get("foglio"), "righe": [dict.fromkeys((*detti_nomi, *detti), "")]}
    f, t = L.scegli()
    if not t or not _righe_dei_dati(t):
        vuoto = not any(f.piena(k) for cc in f.celle.values() for k in cc.values())
        raise Errore(f"il foglio «{f.nome}» e' vuoto: prima ci vanno i dati" if vuoto else f"nel foglio «{f.nome}» non trovo una tabella coi dati da mettere nel grafico")
    return f, t, detti, detti_nomi


def _fatto(dati: bytes, a: dict) -> tuple[bytes, dict]:
    libro, tipo = foglio._Libro(dati), _il_tipo(a)
    f, t, detti, detti_nomi = _quale_tabella(foglio._Lavoro(libro, a), a)
    q = _Righe(f, t, _i_valori(f, t, _righe_dei_dati(t), detti), detti_nomi)
    tipo = tipo or ("linee" if len(q.viste) > 15 and _Nomi(f, q.nomi, q.viste).genere == "date" else "colonne")
    if tipo in ("linee", "torta"):
        q.senza_coda(tipo)
    if sum(len(q.dove(c)) for c in q.valori) > 8000:
        raise Errore(f"i dati sono divisi in troppi pezzi, coi totali in mezzo: {foglio._A_MANO}")
    nomi, serie = _Nomi(f, q.nomi, q.tutte), [_Serie(f, t, c, q.righe, q.viste, q.dove) for c in q.valori]
    if not any(s.numeri for s in serie):
        raise Errore("nelle righe che si vedono non c'e' nessun numero da mettere nel grafico: le altre sono nascoste, da un filtro o a mano")
    if tipo == "torta":
        _per_una_torta(serie, nomi, q.viste)
    if _c_e_gia(libro, f, tipo, [q.dove(c) for c in (*([q.nomi] if q.nomi else []), *q.valori)]):
        raise GiaCosi(f"nel foglio «{f.nome}» un grafico {_COME[tipo]} con quei dati c'e' gia', e segue le caselle da solo. Il titolo, i colori e il posto si cambiano in Excel; per rifarlo in un altro modo, prima azione «annulla»")
    titolo = " ".join(str(a.get("titolo") or "")[:250].split()) or " e ".join(x for x in (", ".join(s.nome for s in serie[:-1]), serie[-1].nome) if x)
    coi_numeri = tipo in ("colonne", "barre") and len(serie) * len(q.viste) <= _COI_NUMERI
    detta = next((str(v).strip() for k in ("cella", "casella", "accanto_a") if (v := a.get(k)) and foglio._posto(str(v).rpartition("!")[2])), "")
    z, non_li = _posto(libro, f, t, *_grande(tipo, serie, len(q.viste), coi_numeri), detta)
    nuovo = _messo(libro, f, _scritto(tipo, titolo, serie, nomi, q, coi_numeri), z, f"Grafico {_COME[tipo]}: {', '.join(s.nome for s in serie)}"[:250])
    return nuovo, {"foglio": f.nome, "righe": q.righe, "prima": [], "dopo": [], "nomi": [s.nome for s in serie], "grafico": {**_successo(f, tipo, nomi, serie, q), "casella": f"{lettera(z[0])}{z[1]}", "non_li": non_li, "dove": "" if detta and not non_li else "accanto" if z[1] == (t.testa or t.prima) else "sotto"}}


def _successo(f: foglio._Foglio, tipo: str, nomi: _Nomi, serie: list[_Serie], q: _Righe) -> dict:
    """Quello che serve per raccontarlo."""
    col_suo = lambda r: nomi.letti.get(r) or (" ".join(f.si_legge(r, q.nomi).split()) if q.nomi else "") or f"riga {r}"  # noqa: E731
    in_cima = lambda r: f"riga {r}" + (f" ({n})" if (n := col_suo(r)) != f"riga {r}" else "")  # noqa: E731
    alti, si_vede = [], set(q.viste)
    for s in serie:
        if s.numeri:
            alto = max(s.numeri)
            quali = [r for r in q.viste if s.valori.get(r) == alto]
            alti.append({"nome": s.nome, "dove": [col_suo(r) for r in quali], "quanto": s.letti.get(quali[0]) or str(alto), "parte": round(alto * 100 / sum(s.numeri)) if tipo == "torta" else 0})
    senza = [r for r in q.righe if r in si_vede and all(s.valori[r] is None for s in serie)]
    scritte = {r: next((x for s in serie if (x := f.si_legge(r, s.c).strip())), "") for r in senza}
    da_fare = {r for r in q.righe if any((k := f.celle.get(r, {}).get(s.c)) and k[3] is not None and k[2] is None for s in serie)}
    return {"tipo": tipo, "voci": [col_suo(r) for r in q.righe if r in si_vede], "genere": nomi.genere if q.nomi else "", "mesi": nomi.formato == "mmm yy", "alti": alti, "fuori": [in_cima(r) for r in q.fuori], "coda": [col_suo(r) for r in q.coda],
            "vuote": [col_suo(r) for r in senza if not scritte[r] and r not in da_fare], "parole": [f"{col_suo(r)} «{x[:30]}»" for r, x in scritte.items() if x], "da_fare": len(da_fare), "nascoste": len(q.tutte) - len(q.viste),
            "ripetuti": _ripetuti(nomi, q.viste) if tipo != "torta" else []}


def fai(dati: bytes, nome: str, a: dict) -> tuple[bytes, dict]:
    """Un grafico accanto alla tabella. Se non si puo' fare di sicuro, Errore: il file resta quello di prima."""
    if not nome.lower().endswith(foglio.TIPI):
        raise Errore("so cambiare solo i fogli .xlsx e .xlsm: un altro tipo aprilo col suo programma e salvalo come .xlsx")
    return foglio._al_sicuro(lambda: _fatto(dati, a))


# ------------------------------------------------------------------ com'e' andata

def _per_che_cosa(g: dict) -> str:
    """«per ognuno dei 12 mesi (da gen 26 a dic 26)», «per 4 voci: Affitto, Luce, Gas, Acqua»."""
    voci = g["voci"]
    if g["genere"] == "date" and len(voci) > 1:
        n = len(voci)
        di = "degli" if n in (8, 11) or 80 <= n < 90 or 800 <= n < 900 else "dei"
        return f"per ognuno {di} {n} {'mesi' if g['mesi'] else 'orari' if ':' in voci[0] else 'giorni' if len(set(voci)) == n else 'punti'} (da {voci[0]} a {voci[-1]})"
    return f"per {len(voci)} {'voce' if len(voci) == 1 else 'voci'}: {_elenco(voci, 12)}" if g["genere"] else f"per {len(voci)} {'riga' if len(voci) == 1 else 'righe'}"


def racconto(r: dict, dove: str, farei: bool = False) -> str:
    """Che grafico e', di che cosa, e quello che l'utente deve sapere: chi e' rimasto fuori, chi non ha un valore."""
    g = r["grafico"]
    testa = f"{dove}, foglio «{r['foglio']}»: {_COME[g['tipo']]}" if farei else f"Aggiunto un grafico {_COME[g['tipo']]} in {dove}, foglio «{r['foglio']}»"
    posto = {"accanto": "accanto alla tabella, ", "sotto": "sotto a quello che c'era gia' accanto alla tabella, "}.get(g["dove"], "") + f"dalla casella {g['casella']}"
    fuori = [f"{testa}, {posto}: {' e '.join(f'«{n}»' for n in r['nomi'])} {_per_che_cosa(g)}."]
    if g["tipo"] == "torta":
        fuori += [f"La fetta più grande: {' e '.join(x['dove'][:3])}, {x['quanto']} ({x['parte']}%)." for x in g["alti"]]
    else:
        fuori += [f"Il più alto{' di «' + x['nome'] + '»' if len(r['nomi']) > 1 else ''}: {' e '.join(x['dove'][:3])}{' e altri' if len(x['dove']) > 3 else ''}, {x['quanto']}." for x in g["alti"]]
    note = []
    if g["fuori"]:
        note.append(f"{'Rimasta' if len(g['fuori']) == 1 else 'Rimaste'} fuori, in cima, perche' non {'ha' if len(g['fuori']) == 1 else 'hanno'} un valore: {_elenco(g['fuori'], _NOTE)}.")
    if g["vuote"]:
        note.append(f"Ancora senza valore: {_elenco(g['vuote'], _NOTE)}. Quando c'e', il grafico si aggiorna da solo.")
    if g["coda"]:
        note.append(f"{'Rimasto' if len(g['coda']) == 1 else 'Rimasti'} fuori, in fondo, perche' ancora senza valore: {_elenco(g['coda'], _NOTE)}.")
    if g["parole"]:
        note.append(f"Non sono numeri, e {'Excel li conta come zero' if g['tipo'] == 'linee' else 'nel grafico non si vedono'}: {_elenco(g['parole'], _NOTE)}.")
    if g["da_fare"]:
        note.append(f"{g['da_fare']} {'valore lo' if g['da_fare'] == 1 else 'valori li'} calcola Excel quando si apre il file, e nel grafico si {'vede' if g['da_fare'] == 1 else 'vedono'} da li' in poi.")
    if g["nascoste"]:
        note.append(f"Le righe nascoste ({g['nascoste']}) nel grafico non si vedono, finche' restano nascoste.")
    if g["ripetuti"]:
        note.append(f"ATTENZIONE: ci sono nomi ripetuti ({_elenco(f'«{n}» {q} volte' for n, q in g['ripetuti'][:5])}), e il grafico ha un segno per ogni riga, non un totale per ognuno. Se l'utente voleva i totali: azione «annulla», poi una tabella coi totali (che=\"foglio\", =SOMMA.SE) e il grafico su quella.")
    if g["non_li"]:
        note.append(f"In {g['non_li']} avrebbe coperto qualcosa: {'va' if farei else "l'ho messo"} nel primo posto libero, {g['casella']}.")
    return " ".join(fuori) + "".join("\n" + x for x in note)
