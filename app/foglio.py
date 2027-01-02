"""Cambia un foglio Excel senza aprirlo, e tutto il resto resta com'e' (25/12/2026).

«Nel foglio Spese.xlsx aggiungi la riga di oggi: supermercato, 45,90»: Jack doveva aprire Excel e battere sui tasti, e sbagliava casella; dove Excel non c'e' non poteva. Le librerie che
scrivono gli .xlsx rifanno tutto il file da capo, e per strada perdono grafici, immagini e meta' dei colori. Qui si riscrivono solo le caselle che cambiano, dentro all'XML del file: gli altri
pezzi restano uguali byte per byte, e le righe non toccate lettera per lettera.

E' un file dell'utente, spesso l'unico: quando una cosa non si sa spostare con certezza si dice di no (Errore) e non si tocca niente; e prima di dare il file nuovo lo si riapre con un altro
lettore, e si guarda che sia cambiato solo quello che doveva.

- fai(dati, nome, a): aggiungi righe, scrivi in una casella, togli righe, una colonna nuova, metti in ordine;
- racconta(dati, nome, foglio): com'e' fatto, in poche righe, per chi deve scrivere la chiamata giusta;
- riempi_conti(dati): i risultati delle formule in un file appena fatto, che cosi' si leggono anche in un'anteprima.

I conti li fa conti_foglio.py. Gira sul PC, da file_pc. Niente librerie in piu'."""
from __future__ import annotations

import bisect
import collections
import copy
import datetime
import difflib
import io
import json
import math
import posixpath
import re
import struct
import time
import types
import urllib.parse
import zipfile
import zlib
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from xml.etree import ElementTree
from xml.parsers import expat

from . import cambia_parole
from . import conti_foglio as conti
from .conti_foglio import COLONNE, RIGHE, Malscritta, NonSo, Sbaglio, lettera

TIPI = (".xlsx", ".xlsm")
_APERTO = 60 * 1024 ** 2      # quanto puo' pesare, aperto, quello che si deve leggere
_PEZZI = 20_000               # quanti pezzi puo' avere lo zip
_SECONDI_DI_CONTI = 4.0       # oltre, i conti che restano li fa Excel
_ELENCO = 8                   # quante righe si fanno vedere
_LUNGA = 32_767               # le lettere che stanno in una casella
_A_MANO, _A_MANO_GRANDE = "aprilo col suo programma e fallo li'", "Aprilo col suo programma e fallo li'"
_I = re.IGNORECASE
_apri, _chiudi = cambia_parole._apri, cambia_parole._chiudi


class Errore(cambia_parole.Errore):
    """Non si e' toccato niente. Il messaggio dice perche', e come rifare la chiamata giusta."""


class GiaCosi(Errore, cambia_parole.GiaCosi):
    """Il foglio dice gia' quello: non c'e' altro da cambiare."""


# ------------------------------------------------------------------ l'XML, un segno alla volta

_ATTR = r"""(?:\s++[\w:.-]++\s*+=\s*+(?:"[^"<]*+"|'[^'<]*+'))*+"""
_UNO = re.compile(r"""\s++([\w:.-]++)\s*+=\s*+(?:"([^"<]*+)"|'([^'<]*+)')""")
_SEGRETO = re.compile(r"_x([0-9A-Fa-f]{4})_")   # cosi' Excel scrive le lettere che in un XML non ci stanno


def _attributi(t: str) -> dict[str, str]:
    return {m[1]: _apri(m[2] if m[2] is not None else m[3]) for m in _UNO.finditer(t.rstrip())}


def _con(attr: str, **nuovi) -> str:
    """Gli stessi attributi, con quelli detti cambiati o messi in fondo; None = tolto. «_» sta per «:»."""
    for nome, v in nuovi.items():
        nome, detto = nome.replace("_", ":"), "" if v is None else f' {nome.replace("_", ":")}="{_chiudi(str(v)).replace(chr(34), "&quot;")}"'
        m = next((m for m in _UNO.finditer(attr) if m[1] == nome), None)
        attr = attr[:m.start()] + detto + attr[m.end():] if m else attr + detto
    return attr


@lru_cache(maxsize=256)
def _elemento(nome: str, p: str | None = None) -> re.Pattern:
    """Un elemento intero: (prefisso, attributi, quello che c'e' dentro o None). «p»: il suo prefisso; None = uno qualunque."""
    davanti = r"((?:[\w.-]++:)?+)" if p is None else f"({re.escape(p)})"
    return re.compile(rf"<{davanti}{nome}({_ATTR})\s*+(?:/>|>(.*?)</\1{nome}\s*+>)", re.S)


@lru_cache(maxsize=256)
def _segno(nome: str) -> re.Pattern:
    """Solo il segno d'apertura: (prefisso, attributi, «/» se finisce li')."""
    return re.compile(rf"<((?:[\w.-]++:)?+){nome}({_ATTR})\s*+(/?)>")


def _primo(x: str, nome: str) -> dict[str, str] | None:
    m = _segno(nome).search(x)
    return _attributi(m[2]) if m else None


def _suo(attributi: dict[str, str], nome: str) -> str:
    """Un attributo con lo spazio dei nomi davanti («r:id», «ns2:id»)."""
    return next((v for k, v in attributi.items() if k.rpartition(":")[2] == nome and ":" in k), attributi.get(nome, ""))


def _vera(v: str | None) -> bool:
    return v in ("1", "true", "on")


def _leggibile(t: str) -> str:
    """Un testo del file, coi segni aperti."""
    t = _apri(t)
    return _SEGRETO.sub(lambda m: chr(int(m[1], 16)), t) if "_x" in t else t


def _scrivibile(t: str) -> str:
    """Un testo come va nel file: senza le lettere che un XML non ammette, e «_x0041_» scritto in modo che resti cosi'."""
    t = re.sub(r"[\ud800-\udfff\ufffe\uffff]", "", t.replace("\r\n", "\n").replace("\r", "\n"))
    return _chiudi(re.sub(r"_(?=x[0-9A-Fa-f]{4}_)", "_x005F_", t))


def _decifra(b: bytes) -> tuple[str, str]:
    """(il testo di un pezzo, com'era scritto)."""
    come = ("utf-16" if b[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig" if b[:3] == b"\xef\xbb\xbf" else "utf-16-le" if b[:2] == b"<\x00" else "utf-16-be" if b[:2] == b"\x00<" else
            m[1].decode().lower() if (m := re.match(rb"<\?xml[^<>]{0,60}encoding\s?=\s?[\"']([\w.-]{2,20})[\"']", b[:200])) else "utf-8")
    try:
        x = b.decode(come)
    except LookupError as exc:
        raise Errore(f"e' scritto con un alfabeto che non conosco ({come}): {_A_MANO}") from exc
    if "<!DOCTYPE" in x or "<!ENTITY" in x:
        raise Errore(f"contiene istruzioni che un foglio Excel non ha: {_A_MANO}")
    return x, come


def _senza_note(x: str) -> str:
    """I commenti dell'XML e i pezzi CDATA (li scrive qualche programma) confondono chi conta i segni: dicono la stessa cosa anche senza."""
    fuori, da = [], 0
    while (i := x.find("<!", da)) >= 0:
        note = x.startswith("<!--", i)
        fine = x.find("-->", i + 4) if note else x.find("]]>", i + 9) if x.startswith("<![CDATA[", i) else -1
        if fine < 0:
            break
        fuori += x[da:i], "" if note else _chiudi(x[i + 9:fine])
        da = fine + 3
    return "".join(fuori) + x[da:] if da else x


# ------------------------------------------------------------------ i formati dei numeri: che cos'e' una casella, e come si legge

_DI_SERIE = {0: "General", 1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00", 5: '#,##0\\ "€"', 6: '#,##0\\ "€"', 7: '#,##0.00\\ "€"', 8: '#,##0.00\\ "€"', 9: "0%", 10: "0.00%", 11: "0.00E+00", 12: "# ?/?", 13: "# ??/??", 14: "dd/mm/yyyy",
             15: "d-mmm-yy", 16: "d-mmm", 17: "mmm-yy", 18: "h:mm AM/PM", 19: "h:mm:ss AM/PM", 20: "h:mm", 21: "h:mm:ss", 22: "dd/mm/yyyy h:mm", 37: "#,##0", 38: "#,##0", 39: "#,##0.00", 40: "#,##0.00", 41: "#,##0", 42: '#,##0\\ "€"',
             43: "#,##0.00", 44: '#,##0.00\\ "€"', 45: "mm:ss", 46: "[h]:mm:ss", 47: "mm:ss.0", 48: "##0.0E+0", 49: "@", **dict.fromkeys((27, 28, 29, 30, 31, 34, 35, 36, 50, 51, 52, 53, 54, 57, 58), "dd/mm/yyyy"), **dict.fromkeys((32, 33, 55, 56), "h:mm")}
_NON_CONTA = re.compile(r'"[^"]*+"?|\\.|_.|\*.|\[(?!h+\]|m+\]|s+\])[^\]]*+\]?', _I)
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_GIORNI = "lunedì martedì mercoledì giovedì venerdì sabato domenica".split()
_IN_ITALIANO = {"#N/A": "#N/D", "#REF!": "#RIF!", "#VALUE!": "#VALORE!", "#NAME?": "#NOME?", "#NULL!": "#NULLO!"}


@lru_cache(maxsize=4096)
def _genere(codice: str) -> str:
    """Che cosa mostra un formato: «data», «ora», «data e ora», «durata», «percento», «testo», «numero»; "" = Generale, uno qualunque."""
    t = _NON_CONTA.sub("", codice.split(";")[0] if '"' not in codice else _sezioni(codice)[0]).lower().replace("general", "").replace("standard", "")
    if "@" in t:
        return "testo"
    if "[" in t:
        return "durata"
    giorno, ora = re.search(r"[dy]|mmm", t), re.search(r"[hs]", t)
    if giorno or ora or "m" in t:
        return "data e ora" if giorno and ora else "ora" if ora else "data"
    return "percento" if "%" in t else "numero" if re.search(r"[0#?]", t) else ""


def _sezioni(codice: str) -> list[str]:
    """Un formato puo' averne quattro: positivi, negativi, zero e testi, divisi dal punto e virgola."""
    fuori, qui = [], ""
    for m in re.finditer(r'"[^"]*+"?|\\.|\[[^\]]*+\]?|;|.', codice, re.S):
        if m[0] == ";":
            fuori.append(qui)
            qui = ""
        else:
            qui += m[0]
    return [*fuori, qui]


def _generale(n: float) -> str:
    if n == int(n) and abs(n) < 1e15:
        return str(int(n))
    return f"{n:.11g}".replace(".", ",")


def _migliaia(intero: str) -> str:
    return re.sub(r"(?<=\d)(?=(?:\d{3})+$)", ".", intero)


def _numero_scritto(n: float, codice: str) -> str:
    """45.9 col formato «#,##0.00 €» si legge «45,90 €»."""
    sezioni = _sezioni(codice)
    quale = sezioni[1] if n < 0 and len(sezioni) > 1 and re.search(r"[0#?]|general", _NON_CONTA.sub("", sezioni[1]), _I) else sezioni[0]
    segno = "-" if n < 0 else ""
    prima, dopo, cifre, dentro = "", "", "", False
    for m in re.finditer(r'"([^"]*+)"?|\\(.)|\[\$([^\]-]*+)[^\]]*+\]?|\[[^\]]*+\]?|_.|\*.|(general|standard)|([0#?.,]+)|(E[+-]|/)|(.)', quale, _I | re.S):
        if m[4]:
            return _con_segno(segno, prima, _generale(abs(n)), quale)
        if m[6]:
            return _generale(n)   # una frazione, un numero con l'esponente
        if m[5] and re.search(r"[0#?]", m[5]):
            cifre, dentro = cifre + m[5], True
            continue
        detto = next((x for x in (m[1], m[2], m[3], m[5], m[7]) if x), "")
        if dentro:
            dopo += detto
        else:
            prima += detto
    if not cifre:
        return _generale(n)
    n = abs(n) * (100 if "%" in dopo + prima else 1)
    intero, _punto, decimali = cifre.partition(".")
    while intero.endswith(",") and not _punto or decimali.endswith(","):
        intero, decimali, n = intero.rstrip(",") if not _punto else intero, decimali[:-1] if _punto else decimali, n / 1000
        if not _punto:
            break
    decimali = decimali.replace(",", "")
    scritto = format(Decimal(repr(conti.tondo(n))).quantize(Decimal(1).scaleb(-min(len(decimali), 15)), rounding=ROUND_HALF_UP), "f")
    a, _p, b = scritto.partition(".")
    b = b[:len(b) - (len(b) - len(b.rstrip("0")))].ljust(len(decimali.rstrip("#?")), "0") if decimali.endswith(("#", "?")) else b
    a = a.zfill(intero.count("0")) if intero.count("0") > 1 else a
    a = _migliaia(a) if "," in intero else a
    return _con_segno(segno if n else "", prima, a + ("," + b if b else ""), quale) + dopo.rstrip()


def _con_segno(segno: str, prima: str, numero: str, sezione: str) -> str:
    gia = segno and ("-" in _NON_CONTA.sub(lambda m: m[0][1:] if m[0][0] == "\\" else m[0], sezione) or "(" in sezione)
    return ("" if gia else segno) + prima.lstrip() + numero


def _data_scritta(n: float, codice: str, dal_1904: bool) -> str:
    """Una data si dice sempre intera, 25/12/2026: cosi' la riga si ritrova. Se il formato mostra solo il mese o l'ora, quelli."""
    che, t = _genere(codice), _NON_CONTA.sub("", codice).lower()
    if n < 0:
        return _generale(n)
    secondi = round((n if che == "durata" else n % 1) * 86400)
    ore, minuti = divmod(secondi // 60, 60)
    orario = f"{ore}:{minuti:02d}" + (f":{secondi % 60:02d}" if "s" in t else "") if che == "durata" else f"{ore % 24:02d}:{minuti:02d}" + (f":{secondi % 60:02d}" if "s" in t and secondi % 60 else "")
    if che in ("ora", "durata") and n < 1 or che == "durata":
        return orario
    g = conti.in_data(n + (secondi >= 86400 and che != "durata"), dal_1904)
    if g is None:
        return _generale(n)
    if che == "data" and "d" not in t:
        return f"{_MESI[g.month - 1]} {g.year}" if "y" in t else _MESI[g.month - 1]
    if che == "data" and "m" not in t and "y" not in t:
        return _GIORNI[g.weekday()] if "ddd" in t else str(g.day)
    return f"{g.day:02d}/{g.month:02d}/{g.year}" + (f" {orario}" if che in ("data e ora", "ora") and secondi else "")


def _come_si_legge(v, codice: str, dal_1904: bool = False) -> str:
    """Il valore di una casella come lo vede chi apre il foglio."""
    if v is None:
        return ""
    if type(v) is Sbaglio:
        return _IN_ITALIANO.get(v, str(v))
    if type(v) is str:
        return v
    if type(v) is bool:
        return "VERO" if v else "FALSO"
    if _genere(codice) in ("data", "ora", "data e ora", "durata"):
        return _data_scritta(v, codice, dal_1904)
    return _numero_scritto(v, codice)


class _Stili:
    """I formati delle caselle: ognuna dice solo il numero del suo. Uno nuovo si mette in fondo, copiando quello della casella e cambiando come si legge il numero."""

    def __init__(self, x: str):
        self.x, self.nuovi, self.altri = x, [], {}
        m = _elemento("numFmts").search(x)   # solo questi: i colori automatici hanno i loro, coi numeri per conto proprio
        self.scritti = {int(a["numFmtId"]): a.get("formatCode", "") for n in _segno("numFmt").finditer(m[3] or "") if (a := _attributi(n[2])).get("numFmtId", "").isdigit()} if m else {}
        m = _elemento("cellXfs").search(x)
        self.p, self.xf = (m[1], [(n[0], n[2]) for n in _elemento("xf").finditer(m[3] or "")]) if m else ("", [])
        self.formati = [int(_attributi(a).get("numFmtId") or 0) for _t, a in self.xf]
        self.grassetti = {i for i, n in enumerate(_elemento("font").finditer(_elemento("fonts").search(x)[3] or "")) if (b := _primo(n[3] or "", "b")) is not None and b.get("val", "1") in ("1", "true")} if _elemento("fonts").search(x) else set()

    def codice(self, s: int) -> str:
        n = self.formati[s] if s < len(self.formati) else 0
        return self.scritti.get(n) or _DI_SERIE.get(n, "General")

    def genere(self, s: int) -> str:
        return _genere(self.codice(s))

    def vistoso(self, s: int) -> bool:
        """In grassetto o colorato: una riga cosi' sopra a righe che non lo sono e' quella dei nomi."""
        a = _attributi(self.xf[s][1]) if s < len(self.xf) else {}
        return int(a.get("fontId") or 0) in self.grassetti or int(a.get("fillId") or 0) > 1

    def con(self, s: int, codice: str) -> int:
        """Lo stile «s», ma col formato «codice»."""
        if self.codice(s) == codice or not self.xf:
            return s
        numero = next((n for n, c in (*self.scritti.items(), *_DI_SERIE.items()) if c == codice and (n in self.scritti or n in (1, 2, 3, 4, 9, 10, 14, 20, 21, 22, 46, 49))), None)
        if numero is None:
            numero = max(163, *map(int, re.findall(r"""\snumFmtId\s?=\s?["'](\d{1,9})["']""", self.x)), *self.scritti) + 1
            self.scritti[numero] = codice
            self.nuovi.append(("numFmt", numero, codice))
        testo, attr = self.xf[s] if s < len(self.xf) else self.xf[0]
        i = _elemento("xf").match(testo).start(2)
        nuovo = testo[:i] + _con(attr, numFmtId=numero, applyNumberFormat=1) + testo[i + len(attr):]
        for i, (t, _a) in enumerate(self.xf):
            if t == nuovo:
                return i
        self.xf.append((nuovo, _elemento("xf").match(nuovo)[2]))
        self.formati.append(numero)
        self.nuovi.append(("xf", 0, nuovo))
        return len(self.xf) - 1

    def _fila(self, elenco: str, voce: str) -> list[str]:
        """Gli sfondi, o i caratteri, di questo file."""
        if elenco not in self.altri:
            m = _elemento(elenco).search(self.x)
            if not m or not m[3]:
                raise Errore("questo file non dice l'aspetto delle sue caselle, e da qui non si colora: aprilo col suo programma, salvalo e riprova")
            self.altri[elenco] = [n[0] for n in _elemento(voce).finditer(m[3])]
        return self.altri[elenco]

    def _in_elenco(self, elenco: str, voce: str, nuova: str) -> int:
        """Il posto di uno sfondo o di un carattere nel suo elenco: se c'e' gia' quello, se no in fondo."""
        fila = self._fila(elenco, voce)
        if nuova not in fila:
            fila.append(nuova)
            self.nuovi.append((voce, 0, nuova))
        return fila.index(nuova)

    def dipinto(self, s: int, fondo: str | None = None, penna: str | None = None, grosso: bool | None = None) -> int:
        """Lo stile «s», ma con quello sfondo («» = nessuno), quel colore delle scritte o il grassetto (colori_nel_foglio.py, 2/1/2027)."""
        if not self.xf:
            raise Errore("questo file non dice l'aspetto delle sue caselle, e da qui non si colora: aprilo col suo programma, salvalo e riprova")
        testo, attr = self.xf[s] if s < len(self.xf) else self.xf[0]
        suoi, p = _attributi(attr), self.p
        if fondo is not None:
            n = self._in_elenco("fills", "fill", f'<{p}fill><{p}patternFill patternType="solid"><{p}fgColor rgb="FF{fondo}"/><{p}bgColor indexed="64"/></{p}patternFill></{p}fill>') if fondo else 0
            if fondo or int(suoi.get("fillId") or 0):
                attr = _con(attr, fillId=n, applyFill=1)
        if penna is not None or grosso is not None:
            fila, n = self._fila("fonts", "font"), int(suoi.get("fontId") or 0)
            dentro = (_elemento("font").match(fila[n])[3] or "") if n < len(fila) else ""
            if penna is not None:
                dentro = _elemento("color").sub("", dentro)
                i = next((m.start() for m in _segno(r"(?:name|family|charset|scheme)").finditer(dentro)), len(dentro))
                dentro = f'{dentro[:i]}<{p}color rgb="FF{penna}"/>{dentro[i:]}'
            if grosso is not None:
                dentro = (f"<{p}b/>" if grosso else "") + _elemento("b").sub("", dentro)
            attr = _con(attr, fontId=self._in_elenco("fonts", "font", f"<{p}font>{dentro}</{p}font>"), applyFont=1)
        i = _elemento("xf").match(testo).start(2)
        nuovo = testo[:i] + attr + testo[i + len(_elemento("xf").match(testo)[2]):]
        for i, (t, _a) in enumerate(self.xf):
            if t == nuovo:
                return i
        self.xf.append((nuovo, _elemento("xf").match(nuovo)[2]))
        self.formati.append(self.formati[s] if s < len(self.formati) else 0)
        self.nuovi.append(("xf", 0, nuovo))
        return len(self.xf) - 1

    def scritto(self) -> str:
        """Il pezzo degli stili coi formati nuovi in fondo ai loro elenchi."""
        x = self.x
        for elenco, voce in (("fonts", "font"), ("fills", "fill")):
            if nuove := [t for che, _n, t in self.nuovi if che == voce]:
                m = _elemento(elenco).search(x)
                if m:
                    x = x[:m.start()] + _allungato(m, elenco, "".join(nuove), len(nuove)) + x[m.end():]
        formati = "".join(f'<{self.p}numFmt numFmtId="{n}" formatCode="{_chiudi(c).replace(chr(34), "&quot;")}"/>' for che, n, c in self.nuovi if che == "numFmt")
        if formati:
            m = _elemento("numFmts").search(x)
            if m:
                x = x[:m.start()] + _allungato(m, "numFmts", formati, formati.count("numFmtId=")) + x[m.end():]
            else:   # e' il primo: va all'inizio di tutto
                i = _segno("styleSheet").search(x).end()
                x = f'{x[:i]}<{self.p}numFmts count="{formati.count("numFmtId=")}">{formati}</{self.p}numFmts>{x[i:]}'
        xf = [t for che, _n, t in self.nuovi if che == "xf"]
        m = _elemento("cellXfs").search(x)
        return x[:m.start()] + _allungato(m, "cellXfs", "".join(xf), len(xf)) + x[m.end():] if xf else x


def _allungato(m: re.Match, nome: str, che: str, quanti: int) -> str:
    """Un elenco dell'XML con delle voci in piu' in fondo, e il suo conto giusto."""
    attr, quante = m[2], _attributi(m[2]).get("count", "")
    return f"<{m[1]}{nome}{_con(attr, count=int(quante) + quanti) if quante.isdigit() else attr}>{m[3] or ''}{che}</{m[1]}{nome}>"


# ------------------------------------------------------------------ il file: uno zip di pezzi

_VUOTA = (0, "n", None, None)   # una casella: (stile, tipo, quello che c'e' in <v>, la formula). Una formula matrice e' una terna («array», zona, testo)
_LETTERE_E_NUMERO = re.compile(r"\$?([A-Za-z]{1,3})\$?(\d{1,7})")


def _posto(t: str) -> tuple[int, int] | None:
    """«B7» → (7, 2): riga e colonna."""
    m = _LETTERE_E_NUMERO.fullmatch(t.strip())
    if not m or not 0 < int(m[2]) <= RIGHE or conti.numero(m[1]) > COLONNE:
        return None
    return int(m[2]), conti.numero(m[1])


def _zona(t: str) -> tuple[int, int, int, int] | None:
    """«A1:D13» → (1, 1, 4, 13): colonna, riga, colonna, riga. Vale anche per «A:C», «2:5» e «B7»."""
    try:
        r = conti.Rif("", t.strip())
    except TypeError:
        return None
    z = min(r.c1, r.c2), min(r.r1, r.r2), max(r.c1, r.c2), max(r.r1, r.r2)
    return z if 0 < z[0] and 0 < z[1] and z[2] <= COLONNE and z[3] <= RIGHE else None


def _detta(z: tuple[int, int, int, int], sola: bool = False) -> str:
    """(1, 1, 4, 13) → «A1:D13»; una casella sola «B7»."""
    c1, r1, c2, r2 = z
    if (r1, r2) == (1, RIGHE) and not sola:
        return f"{lettera(c1)}:{lettera(c2)}"
    if (c1, c2) == (1, COLONNE) and not sola:
        return f"{r1}:{r2}"
    return f"{lettera(c1)}{r1}" if (c1, r1) == (c2, r2) else f"{lettera(c1)}{r1}:{lettera(c2)}{r2}"


class _Libro:
    """Il file aperto. I pezzi si leggono quando servono; quelli cambiati stanno in «nuovi», e tutti gli altri si ricopiano come sono, senza nemmeno aprirli."""

    def __init__(self, dati: bytes):
        self.dati, self.vecchi, self.nuovi, self.tolti, self.come, self.letti, self._legami = dati, {}, {}, set(), {}, 0, {}
        if dati[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
            raise Errore("e' protetto da una password, o e' un foglio di un Excel vecchio (.xls) col nome cambiato: aprilo col suo programma e salvalo come .xlsx, senza password")
        try:
            self.zip = zipfile.ZipFile(io.BytesIO(dati))
        except (zipfile.BadZipFile, ValueError, OSError, NotImplementedError) as exc:
            raise Errore("non si apre, e' rovinato: aprilo col suo programma, che forse lo ripara") from exc
        self.voci = self.zip.infolist()
        self.nomi = {v.filename.lower(): v.filename for v in self.voci}
        if len(self.nomi) != len(self.voci) or len(self.voci) > _PEZZI:
            raise Errore(f"dentro e' fatto in un modo che non conosco: {_A_MANO}")
        cambia_parole.si_puo_toccare(self.zip)
        self.pezzo = next((p for t, p in self.legami("").values() if t == "officeDocument"), "")
        if not self.pezzo:
            raise Errore("non e' un foglio Excel, o e' rovinato: aprilo col suo programma")
        x = self.testo(self.pezzo)
        if (a := _primo(x, "fileSharing")) and (a.get("reservationPassword") or a.get("hashValue")):
            raise Errore("e' protetto: per cambiarlo serve la password di chi l'ha fatto")
        if any("/revisions/" in n for n in self.nomi):
            raise Errore(f"e' un foglio condiviso alla vecchia maniera, con la storia di chi ha cambiato che cosa: {_A_MANO}")
        self.dal_1904 = _vera((_primo(x, "workbookPr") or {}).get("date1904"))
        self.suoi = self.legami(self.pezzo)
        self.fogli = []
        for i, m in enumerate(_segno("sheet").finditer(x)):
            a = _attributi(m[2])
            tipo, pezzo = self.suoi.get(_suo(a, "id"), ("", ""))
            if tipo == "worksheet" and pezzo:
                self.fogli.append(_Foglio(self, a.get("name", ""), i, a.get("state", "visible") != "visible", pezzo))
        if not self.fogli:
            raise Errore("dentro non ci sono fogli con le caselle, o e' rovinato: aprilo col suo programma")
        self.tutti = [_attributi(m[2]).get("name", "").lower() for m in _segno("sheet").finditer(x)]   # anche quelli con solo un grafico: servono per «Gennaio:Marzo!»
        self.per_nome = {f.nome.lower(): f for f in self.fogli}
        self.dei_nomi = self.nomi_prima = _nomi(x)
        self._stili = self._voci = self._tipi = None
        self.pezzo_voci = next((p for t, p in self.suoi.values() if t == "sharedStrings" and p), "")

    # -------------------------------------------------- i pezzi

    def vero(self, nome: str) -> str:
        """Il nome del pezzo com'e' scritto nello zip; "" = non c'e'. Le maiuscole non contano."""
        nome = nome.lstrip("/")
        return self.nomi.get(nome.lower()) or self.nomi.get(re.sub(r"%([0-9A-Fa-f]{2})", lambda m: chr(int(m[1], 16)), nome).lower(), "")

    def testo(self, nome: str) -> str:
        """Un pezzo, come sta adesso."""
        if nome not in self.nuovi and nome not in self.vecchi:
            v = self.zip.getinfo(nome)
            self.letti += v.file_size
            if self.letti > _APERTO:
                raise Errore(f"e' troppo grande: {_A_MANO}")
            self.vecchi[nome], self.come[nome] = _decifra(self.zip.read(v))
        return self.nuovi.get(nome) or self.vecchi[nome]

    def metti(self, nome: str, x: str) -> None:
        if x != self.testo(nome):
            self.nuovi[nome] = x

    def legami(self, pezzo: str) -> dict[str, tuple[str, str]]:
        """A che cosa rimanda un pezzo: {id: (che cos'e', il nome del pezzo)}. Quello che sta fuori dal file ha il nome vuoto."""
        if pezzo not in self._legami:
            cartella, _s, nome = pezzo.rpartition("/")
            dove, fuori = self.vero(f"{cartella}/_rels/{nome}.rels"), {}
            for m in _segno("Relationship").finditer(self.testo(dove) if dove else ""):
                a = _attributi(m[2])
                meta = a.get("Target", "")
                percorso = meta if meta.startswith("/") else posixpath.normpath(posixpath.join(cartella, meta))
                fuori[a.get("Id", "")] = (a.get("Type", "").rpartition("/")[2], "" if a.get("TargetMode") == "External" else self.vero(percorso))
            self._legami[pezzo] = fuori
        return self._legami[pezzo]

    @property
    def tipi(self) -> dict[str, str]:
        """Che cos'e' ogni pezzo: {nome: tipo}, in minuscolo."""
        if self._tipi is None:
            x = self.testo(self.vero("[Content_Types].xml"))
            suoi = {self.vero(a.get("PartName", "")): a.get("ContentType", "").lower() for m in _segno("Override").finditer(x) if (a := _attributi(m[2]))}
            di_solito = {a.get("Extension", "").lower(): a.get("ContentType", "").lower() for m in _segno("Default").finditer(x) if (a := _attributi(m[2]))}
            self._tipi = {n: suoi.get(n) or di_solito.get(n.rpartition(".")[2].lower(), "") for n in self.nomi.values()}
        return self._tipi

    def togli(self, nome: str) -> None:
        """Via un pezzo, con la sua riga nell'elenco dei tipi e nei legami del libro."""
        self.tolti.add(nome)
        tipi = self.vero("[Content_Types].xml")
        self.metti(tipi, _segno("Override").sub(lambda m: "" if m[3] and self.vero(_attributi(m[2]).get("PartName", "")) == nome else m[0], self.testo(tipi)))
        cartella, _s, suo = self.pezzo.rpartition("/")
        dove, via = self.vero(f"{cartella}/_rels/{suo}.rels"), {i for i, (_t, p) in self.suoi.items() if p == nome}
        self.metti(dove, _segno("Relationship").sub(lambda m: "" if m[3] and _attributi(m[2]).get("Id") in via else m[0], self.testo(dove)))

    # -------------------------------------------------- i testi e i formati, che stanno in pezzi loro

    @property
    def stili(self) -> _Stili:
        if self._stili is None:
            pezzo = next((p for t, p in self.suoi.values() if t == "styles" and p), "")
            self.pezzo_stili, self._stili = pezzo, _Stili(self.testo(pezzo) if pezzo else "<styleSheet/>")
        return self._stili

    @property
    def voci_testo(self) -> list[str]:
        """I testi del libro: le caselle ne dicono solo il numero."""
        if self._voci is None:
            x = _senza_note(self.testo(self.pezzo_voci)) if self.pezzo_voci else ""
            self._voci, self._semplici = [], {}
            for m in re.finditer(r"<((?:[\w.-]++:)?+)si(?:\s[^<>]*+)?(?:/>|>(?:<(?:[\w.-]++:)?+t(?:\s[^<>]*+)?>([^<]*+)</(?:[\w.-]++:)?+t>\s*+</(?:[\w.-]++:)?+si>|(.*?)</(?:[\w.-]++:)?+si>))", x, re.S):
                t = _leggibile(m[2]) if m[2] is not None else _testo_ricco(m[3] or "")
                if m[2] is not None:
                    self._semplici.setdefault(t, len(self._voci))
                self._voci.append(t)
            self.nuove_voci = []
        return self._voci

    def stringa(self, n: str) -> str:
        voci = self.voci_testo
        i = int(n) if n.isdigit() else -1
        if not 0 <= i < len(voci):
            raise Errore("e' rovinato, un testo non si trova: aprilo col suo programma, che forse lo ripara")
        return voci[i]

    def casella_di_testo(self, s: int, testo: str) -> tuple:
        """Una casella che dice «testo». Se nel libro quel testo c'e' gia', si usa quello."""
        if len(testo) > _LUNGA:
            raise Errore(f"un testo di {len(testo)} lettere in una casella non ci sta: al massimo {_LUNGA}")
        testo = _leggibile(_scrivibile(testo))
        if not self.pezzo_voci:
            return s, "inlineStr", testo, None
        self.voci_testo   # noqa: B018 - le legge
        if testo not in self._semplici:
            self._semplici[testo] = len(self._voci)
            self._voci.append(testo)
            self.nuove_voci.append(testo)
        return s, "s", str(self._semplici[testo]), None

    def scrivi_voci(self, in_piu: int) -> None:
        """I testi nuovi in fondo all'elenco. «in_piu»: quante caselle in piu' (o in meno) dicono un testo dell'elenco."""
        if not self.pezzo_voci or not (self._voci and (self.nuove_voci or in_piu)):
            return
        x = self.testo(self.pezzo_voci)
        m = _segno("sst").search(x)
        attr, p = m[2], m[1]
        quante, uniche = (_attributi(attr).get(k, "") for k in ("count", "uniqueCount"))
        if quante.isdigit():
            attr = _con(attr, count=max(0, int(quante) + in_piu))
        if uniche.isdigit():
            attr = _con(attr, uniqueCount=int(uniche) + len(self.nuove_voci))
        nuove = "".join(f"<{p}si>{_segno_testo(p, t)}</{p}si>" for t in self.nuove_voci)
        if m[3]:   # <sst/>: era vuoto
            self.metti(self.pezzo_voci, f"{x[:m.start()]}<{p}sst{attr}>{nuove}</{p}sst>{x[m.end():]}")
            return
        fine = x.rindex(f"</{p}sst")
        dopo = _segno("extLst").search(x, m.end())   # le voci stanno prima di quello
        fine = dopo.start() if dopo and not _segno("si").search(x, dopo.start()) else fine
        self.metti(self.pezzo_voci, f"{x[:m.start()]}<{p}sst{attr}>{x[m.end():fine]}{nuove}{x[fine:]}")

    # -------------------------------------------------- di nuovo uno zip

    def richiuso(self) -> bytes:
        """Il file nuovo. I pezzi non toccati si copiano compressi com'erano; quelli cambiati prendono il loro posto, nello stesso ordine."""
        fuori, indice, dove = [], [], 0
        for v in self.voci:
            if v.filename in self.tolti:
                continue
            quanto, extra = struct.unpack_from("<HH", self.dati, v.header_offset + 26)
            inizio = v.header_offset + 30
            nome, inizio, segni, metodo, crc, aperto = self.dati[inizio:inizio + quanto], inizio + quanto + extra, v.flag_bits & 0x800, v.compress_type, v.CRC, v.file_size
            if v.filename in self.nuovi:
                x = self.nuovi[v.filename].encode(self.come[v.filename], "xmlcharrefreplace")   # «€» in un file scritto in latino
                metodo = 0 if metodo == 0 else 8
                chiuso, crc, aperto = _stretto(x) if metodo else x, zlib.crc32(x), len(x)
            else:
                chiuso = self.dati[inizio:inizio + v.compress_size]
                if len(chiuso) != v.compress_size:
                    raise Errore("e' rovinato, un pezzo e' a meta': aprilo col suo programma, che forse lo ripara")
            a, m, g, ora, minuti, secondi = v.date_time
            quando = (ora << 11 | minuti << 5 | secondi // 2, a - 1980 << 9 | m << 5 | g)
            comuni = struct.pack("<HHHHHLLLH", max(20, v.extract_version & 0xFF), segni, metodo, *quando, crc, len(chiuso), aperto, len(nome))
            fuori += [b"PK\x03\x04", comuni, b"\0\0", nome, chiuso]
            indice += [b"PK\x01\x02", struct.pack("<BB", 20, v.create_system), comuni, struct.pack("<HHHHLL", 0, 0, 0, v.internal_attr & 0xFFFF, v.external_attr, dove), nome]
            dove += 30 + len(nome) + len(chiuso)
        quante, lungo = len(indice) // 5, sum(map(len, indice))
        return b"".join([*fuori, *indice, b"PK\x05\x06", struct.pack("<HHHHLLH", 0, 0, quante, quante, lungo, dove, 0)])


def _stretto(x: bytes) -> bytes:
    c = zlib.compressobj(4, zlib.DEFLATED, -15)   # 4: quasi stretto come il 6, in meta' tempo
    return c.compress(x) + c.flush()


def _segno_testo(p: str, t: str) -> str:
    spazi = ' xml:space="preserve"' if t != t.strip() or "\n" in t or "  " in t else ""
    return f"<{p}t{spazi}>{_scrivibile(t)}</{p}t>"


def _testo_ricco(x: str) -> str:
    """Un testo a pezzi (meta' in grassetto): le lettere tutte insieme, senza quelle piccole che dicono come si pronuncia (il giapponese)."""
    x = re.sub(r"<((?:[\w.-]++:)?+)rPh\b[^<>]*+>.*?</\1rPh>", "", x, flags=re.S) if "rPh" in x else x
    return "".join(_leggibile(t) for t in re.findall(r"<(?:[\w.-]++:)?+t(?:\s[^<>]*+)?>([^<]*+)</", x))


class _Nome:
    """Un nome dato a una zona o a un conto (Formule, Gestione nomi). «foglio»: il numero del foglio dove vale; None = dappertutto."""
    __slots__ = ("nome", "foglio", "testo")

    def __init__(self, nome: str, foglio: int | None, testo: str):
        self.nome, self.foglio, self.testo = nome, foglio, testo


def _nomi(x: str) -> list[_Nome]:
    dentro = _elemento("definedNames").search(x)
    fuori = []
    for m in _elemento("definedName").finditer(dentro[3] or "") if dentro else ():
        a = _attributi(m[2])
        suo = a.get("localSheetId", "")
        fuori.append(_Nome(a.get("name", ""), int(suo) if suo.isdigit() else None, _apri(m[3] or "")))
    return fuori


# ------------------------------------------------------------------ un foglio: le sue righe e le sue caselle

class _Forme:
    """Come sono scritte le righe e le caselle in questo foglio: dipende dal prefisso («<c>» o «<x:c>»)."""

    def __init__(self, p: str):
        q, self.p, self.chiude = re.escape(p), p, f"</{p}row>"
        self.riga = re.compile(rf"(\s*+)<{q}row({_ATTR}\s*+)(/?)>")
        # Prima la forma di quasi tutte le caselle, poi una qualunque, poi quello che non ci dovrebbe essere.
        self.casella = re.compile(rf'<{q}c r="([A-Z]{{1,3}})(\d{{1,7}})"(?: s="(\d{{1,6}})")?+(?: t="(\w{{1,9}})")?+(?:/>|>(?:<{q}f>([^<]*+)</{q}f>|<{q}f t="shared" si="(\d{{1,9}})"/>)?+(?:<{q}v>([^<]*+)</{q}v>|<{q}is><{q}t>([^<]*+)</{q}t></{q}is>)?+</{q}c>)'
                                  rf'|<{q}c({_ATTR})\s*+(?:/>|>(.*?)</{q}c\s*+>)|(\S)', re.S)
        self.intera = re.compile(rf"<{q}c({_ATTR})\s*+(?:/>|>(.*?)</{q}c\s*+>)", re.S)
        self.sola = re.compile(rf"<{q}c{_ATTR}\s*+(?:/>|>.*?</{q}c\s*+>)", re.S)
        self.formula = re.compile(rf"<{q}f({_ATTR})\s*+(?:/>|>([^<]*+)</{q}f\s*+>)")
        self.valore = re.compile(rf"<{q}v(?:\s[^<>]*+)?>([^<]*+)</{q}v\s*+>")
        self.posto = re.compile(rf"""(<{q}c\s(?:[^<>]*?\s)?r=["'])([A-Za-z]{{1,3}})\d{{1,7}}(?=["'])""")

    def righe(self, t: str):
        """Le righe scritte in «t», una dopo l'altra: (numero, gli spazi davanti, attributi, quello che c'e' dentro; None = <row/>)."""
        ultima = 0
        for pezzo in t.split(self.chiude):
            dove = 0
            while r := self.riga.match(pezzo, dove):
                detta = _R.search(r[2])
                n = int(detta[1]) if detta else ultima + 1
                if not ultima < n <= RIGHE:
                    raise Errore(f"le righe non sono in ordine: {_A_MANO}")
                ultima, dove = n, r.end()
                if not r[3]:
                    yield n, r[1], r[2], pezzo[dove:]
                    dove = len(pezzo)
                    break
                yield n, r[1], r[2], None
            if pezzo[dove:].strip():
                raise Errore(f"le righe sono scritte in un modo che non conosco: {_A_MANO}")


_forme = lru_cache(maxsize=16)(_Forme)
_R = re.compile(r"""\sr\s*+=\s*+["'](\d{1,7})["']""")


class _Foglio:
    """Le caselle in un dizionario {riga: {colonna: (stile, tipo, valore, formula)}}, e accanto il testo di ogni riga com'era: una riga non toccata si riscrive con quello."""

    def __init__(self, libro: _Libro, nome: str, indice: int, nascosto: bool, pezzo: str):
        self.libro, self.nome, self.indice, self.nascosto, self.pezzo = libro, nome, indice, nascosto, pezzo
        self.chiave, self._celle, self._tabelle, self._oggetti, self._unite = nome.lower(), None, None, None, None
        self.prima, self.da_dove, self._mie = None, None, set()   # «prima»: le caselle prima della richiesta, coi conti gia' fatti; «da_dove»: {riga di adesso: riga di prima}, None = nessuna si e' mossa
        self.prestate = {}   # {riga: (la riga da cui viene quello che c'e' scritto, da che colonna, a che colonna)}: mettendo in ordine, ogni casella porta con se' tutto quello che aveva

    @property
    def celle(self) -> dict[int, dict[int, tuple]]:
        if self._celle is None:
            self._leggi()
        return self._celle

    def ha_formule(self) -> bool:
        """Senza leggere tutto il foglio: c'e' almeno un segno di formula?"""
        return re.search(r"<(?:[\w.-]++:)?+f[\s>/]", self.libro.testo(self.pezzo)) is not None

    def _leggi(self) -> None:
        x = _senza_note(self.libro.testo(self.pezzo))
        m = _segno("sheetData").search(x)
        if not m:
            raise Errore("e' rovinato, un foglio non ha le righe: aprilo col suo programma")
        self.forme = _forme(m[1])
        fine = m.end() if m[3] else x.find(f"</{m[1]}sheetData", m.end())
        if fine < 0:
            raise Errore("e' rovinato, un foglio e' a meta': aprilo col suo programma, che forse lo ripara")
        self.testa, self.coda = f"{x[:m.start()]}<{m[1]}sheetData{m[2]}>", x[fine:] if not m[3] else f"</{m[1]}sheetData>{x[fine:]}"
        self.righe, self._celle, self.capi, self.gregge, self.matrici, self.attributi = {}, {}, {}, {}, [], {}
        for n, spazio, attr, dentro in self.forme.righe("" if m[3] else x[m.end():fine]):
            self.righe[n] = spazio, attr, dentro
            if dentro is not None:
                self._celle[n] = self._caselle(dentro, n)
        self._sciogli()
        self.com_era, self.coda_era, self.testa_era = dict(self._celle), self.coda, self.testa

    def riga_mia(self, r: int) -> dict[int, tuple]:
        """La riga da cambiare. E' una copia: quella di prima serve ancora."""
        if r not in self._mie:
            self._mie.add(r)
            self.celle[r] = dict(self.celle.get(r, ()))
        return self.celle[r]

    def da_adesso(self) -> None:
        """Le caselle come stanno adesso sono «prima»: da qui in poi si cambia."""
        self.prima, self._mie = dict(self.celle), set()

    def _caselle(self, t: str, riga: int) -> dict[int, tuple]:
        fuori, ultima, detta, numero = {}, 0, str(riga), conti.numero
        for lettere, n, s, tipo, f, si, v, scritto, attr, dentro, altro in self.forme.casella.findall(t):
            if lettere:
                c = numero(lettere)
                if n != detta or c <= ultima:
                    raise Errore(f"le caselle della riga {riga} non sono in ordine: {_A_MANO}")
                if f:
                    f = _apri(f)
                elif si:
                    f = None
                    self.gregge.setdefault(si, []).append((riga, c))
                else:
                    f = None
                if tipo == "inlineStr":
                    v = _leggibile(scritto) or None
                elif v:
                    v = _leggibile(v) if tipo == "str" else v
                elif tipo != "str" or f is None and not si:
                    v = None
                fuori[c] = (int(s) if s else 0, tipo or "n", v, f)
            elif altro:
                raise Errore(f"nella riga {riga} c'e' qualcosa che non conosco: {_A_MANO}")
            else:
                c, fuori_c = self._una(attr, dentro, riga, ultima)
                fuori[c] = fuori_c
            ultima = c
        return fuori

    def _una(self, attr: str, dentro: str, riga: int, ultima: int) -> tuple[int, tuple]:
        """Una casella scritta in un modo meno comune: senza il suo posto, con una formula condivisa, col testo li' dentro."""
        a = _attributi(attr)
        posto = _posto(a["r"]) if "r" in a else (riga, ultima + 1)
        if not posto or posto[0] != riga or posto[1] <= ultima or posto[1] > COLONNE:
            raise Errore(f"le caselle della riga {riga} non sono in ordine: {_A_MANO}")
        c, tipo, f = posto[1], a.get("t", "n"), None
        m, v = self.forme.formula.search(dentro), self.forme.valore.search(dentro)
        if m:
            b = _attributi(m[1])
            f, che = _apri(m[2] or ""), b.get("t", "normal")
            if che == "shared":
                self.gregge.setdefault(b.get("si", ""), []).append((riga, c))
                if f:
                    self.capi[b.get("si", "")] = (riga, c, f, b.get("ref", ""))
                f = f or None
            elif che in ("array", "dataTable"):
                zona = _zona(b.get("ref", "")) or (c, riga, c, riga)
                self.matrici.append((zona, che, riga, c))
                f = (che, zona, f if che == "array" else " ".join(b[k] for k in ("r1", "r2") if b.get(k)))   # di una «tabella dati» contano le due caselle che prova a cambiare
            f = f or None
        if tipo == "inlineStr":
            v = _testo_ricco(dentro.partition("<")[1] + dentro.partition("<")[2]) if dentro else None
        elif v is not None:
            v = _leggibile(v[1]) if tipo == "str" else v[1].strip() or None
        if tipo == "str" and v == "" and f is None:
            v = None
        s = a.get("s", "0")
        return c, (int(s) if s.isdigit() else 0, tipo, v, f)

    def _sciogli(self) -> None:
        """Le formule condivise: nel file ne e' scritta una, e le altre dicono «come quella, ma qui». Ognuna prende la sua."""
        for si, posti in self.gregge.items():
            if si not in self.capi:
                raise Errore("e' rovinato, una formula non si trova: aprilo col suo programma, che forse lo ripara")
            r0, c0, testo, _ref = self.capi[si]
            copia = _copiatrice(testo)
            for r, c in posti:
                s, t, v, _f = self._celle[r][c]
                self._celle[r][c] = (s, t, v, copia(r - r0, c - c0))

    # -------------------------------------------------- che cosa dicono

    def valore(self, r: int, c: int):
        return self.leggi_valore(self.celle.get(r, {}).get(c, _VUOTA))

    def leggi_valore(self, casella: tuple):
        """Un numero, un testo, vero o falso, un errore; None = vuota, o una formula senza il suo risultato."""
        _s, t, v, _f = casella
        if v is None:
            return None
        try:
            if t == "n":
                n = float(v)
                if not math.isfinite(n):
                    raise ValueError
                return int(n) if n.is_integer() and abs(n) < 1e15 else n
            if t == "s":
                return self.libro.stringa(v)
            if t == "b":
                return v in ("1", "true")
            if t == "d":
                g = datetime.datetime.fromisoformat(v.rstrip("Z"))
                return conti.in_numero(g.date(), self.libro.dal_1904) + (g.hour * 3600 + g.minute * 60 + g.second) / 86400
        except (ValueError, OverflowError) as exc:
            raise Errore(f"e' rovinato, in una casella c'e' «{str(v)[:30]}» al posto di un numero: aprilo col suo programma, che forse lo ripara") from exc
        return Sbaglio(v) if t == "e" else v

    def si_legge(self, r: int, c: int) -> str:
        """La casella come la vede chi apre il foglio."""
        k = self.celle.get(r, {}).get(c, _VUOTA)
        return _come_si_legge(self.leggi_valore(k), self.libro.stili.codice(k[0]), self.libro.dal_1904)

    def piena(self, casella: tuple) -> bool:
        """C'e' scritto qualcosa? Una casella solo colorata, o con uno spazio, e' vuota."""
        _s, t, v, f = casella
        return f is not None or v is not None and (t in ("n", "b", "e") or bool((self.libro.stringa(v) if t == "s" else v).strip()))

    def fondo(self, r: int, c: int) -> int:
        """Lo stile di una casella che nel file non c'e': quello della sua riga, se ne ha uno, o della sua colonna."""
        o = self.da_dove.get(r) if self.da_dove is not None else r
        a = _attributi(self.righe[o][1]) if o in self.righe else {}
        if _vera(a.get("customFormat")) and a.get("s", "").isdigit():
            return int(a["s"])
        for m in _segno("col").finditer(self.testa):
            b = _attributi(m[2])
            if b.get("min", "").isdigit() and b.get("max", "").isdigit() and int(b["min"]) <= c <= int(b["max"]):
                return int(b["style"]) if b.get("style", "").isdigit() else 0
        return 0

    def unite(self) -> list[tuple[int, int, int, int]]:
        """Le caselle unite: (colonna, riga, colonna, riga)."""
        self.celle   # noqa: B018 - lo legge
        if self._unite is None or self._unite[0] is not self.coda:
            self._unite = self.coda, [z for m in _segno("mergeCell").finditer(self.coda) if (z := _zona(_attributi(m[2]).get("ref", "")))]
        return self._unite[1]

    @property
    def oggetti(self) -> list[_Oggetto]:
        """Le tabelle di Excel (Inserisci, Tabella) che stanno in questo foglio."""
        if self._oggetti is None:
            self._oggetti = [_Oggetto(self, p) for t, p in self.libro.legami(self.pezzo).values() if t == "table" and p]
        return self._oggetti

    @property
    def tabelle(self) -> list[_Tabella]:
        if self._tabelle is None:
            self._tabelle = _tabelle(self)
        return self._tabelle


def _copiatrice(formula: str):
    """La formula copiata piu' in basso o piu' a destra, tante volte: i pezzi si trovano una volta sola."""
    pezzi, dove = [], 0
    for m in conti._CON_RIF.finditer(formula):
        if m["rif"] is not None and (r := conti.Rif(m["dove"] or "", m["rif"])).c2 <= COLONNE:
            pezzi += [formula[dove:m.start()], r]
            dove = m.end()
    pezzi.append(formula[dove:])

    def copia(giu: int, destra: int) -> str:
        if not giu and not destra:
            return formula
        fuori = []
        for p in pezzi:
            if type(p) is str:
                fuori.append(p)
            elif p.tipo == "casella":
                r, c = p.r1 if p.fr1 else p.r1 + giu, p.c1 if p.fc1 else p.c1 + destra
                fuori.append(f"{p.dove}{p.fc1}{lettera(c)}{p.fr1}{r}" if 0 < r <= RIGHE and 0 < c <= COLONNE else p.dove + "#REF!")
            else:
                q = copy.copy(p)
                if q.tipo != "colonne":
                    q.r1, q.r2 = q.r1 if q.fr1 else q.r1 + giu, q.r2 if q.fr2 else q.r2 + giu
                if q.tipo != "righe":
                    q.c1, q.c2 = q.c1 if q.fc1 else q.c1 + destra, q.c2 if q.fc2 else q.c2 + destra
                fuori.append(str(q))
        return "".join(fuori)
    return copia


# ------------------------------------------------------------------ la tabella: dove stanno i nomi, i dati e i totali

_TOTALE = re.compile(r"\W{0,3}(?:sub[\s-]?)?(?:tot(?:ale|ali|ais|aux|al|als|ales)?\b\.?|gesamt\w{0,14}|summen?\b|sommes?\b|somma\b|sumas?\b|soma\b)", _I)
_AGGREGA = re.compile(r"\b(?:SUM|SUBTOTAL|AVERAGE|AGGREGATE|COUNTA?|MAX|MIN)\(", _I)
_NOTA = re.compile(r"\s{0,3}(?:[*(]|nota\b|note:|n\.?\s?b\.?\b|legenda|fonte|attenzione)", _I)
_TIPICI = frozenset("""nome cognome data descrizione importo prezzo quantita qta totale stato note nota categoria cliente telefono cellulare email mail indirizzo citta codice articolo prodotto negozio fornitore numero id name date amount price
quantity status type tipo scadenza pagato iva mese anno ora luogo persona attivita responsabile compito priorita voce costo spesa entrate uscite saldo reparto turno materia voto ore giorno settimana titolo autore marca modello colore taglia
azienda ditta contatto provincia cap paese referente fattura pagamento metodo causale dipendente ruolo squadra evento posto""".split())


def _nudo(t: str) -> str:
    """Le parole sole: «Importo (€)» → «importo», «Q.tà» → «qta»."""
    return " ".join(re.sub(r"[^\w\s]", " ", re.sub(r"(?<=\w)[.'’](?=\w)", "", cambia_parole._liscio(t))).split())


# ---- un foglio coi giorni in cima: «Nome | Reparto | 1 | 2 | … | 31 | Giorni di ferie» (1/1/2027)
# Provando Jack con un'AI vera: le ferie di gennaio. I giorni in cima sono numeri, e la riga dei nomi non si riconosceva: il 19 finiva nella diciannovesima colonna, che e' il 17.

_DI_CHI = _TIPICI | frozenset("""nominativo nominativi nomi dipendenti persone personale collaboratore collaboratrice collaboratori operatore operatrice operatori lavoratore lavoratrice addetto addetta addetti volontario volontari ospite ospiti
camera camere stanza alunno alunna alunni studente studenti bambino bambina bambini atleta atleti giocatore giocatori socio soci socia autista medico infermiere matricola reparti giorni mezzo mezzi macchina
employee employees staff person member room student name mitarbeiter zimmer employe chambre empleado habitacion funcionario""".split())
_GIORNO_SCRITTO = re.compile(r"(?:(?:lun|mar|mer|gio|ven|sab|dom|mon|tue|wed|thu|fri|sat|sun)[a-z']{0,7}\.?,?\s?|[lmgvsd]\.?\s)?(\d{1,2})(?:\s?[/.-]\s?(\d{1,2})|[\s-]([a-z]{3,10})\.?)?(?:[\s/.-](\d{4}))?(?:\s[lmgvsd]|\s(?:lun|mar|mer|gio|ven|sab|dom)[a-z']{0,7})?", _I)


def _giorno_di(v) -> tuple[int, int, int] | None:
    """Il giorno che dice una casella in cima a una colonna: (giorno, mese, anno), con 0 per quello che non dice. 19, «19», «mar 19», «19/1», una data vera."""
    if isinstance(v, datetime.date):
        return v.day, v.month, v.year
    if type(v) in (int, float):
        return (int(v), 0, 0) if 1 <= v <= 31 and v == int(v) else None
    if type(v) is not str or len(v) > 30 or not any(x.isdigit() for x in v) or not (m := _GIORNO_SCRITTO.fullmatch(" ".join(cambia_parole._liscio(v).split()))):
        return None
    mese = int(m[2]) if m[2] else _MESE.get(m[3].lower(), 99) if m[3] and m[3].lower() not in _SETTIMANA else 0
    return (int(m[1]), mese, int(m[4] or 0)) if 1 <= int(m[1]) <= 31 and mese <= 12 else None


def _dopo(a: tuple, b: tuple) -> bool:
    """Il giorno che viene dopo, anche saltando un sabato e una domenica."""
    return 1 <= b[0] - a[0] <= 3 and a[1] == b[1] or b[0] <= 3 and a[0] >= 26 and (b[1] == a[1] % 12 + 1 if a[1] else not b[1])


def giorni_in_fila(valori) -> tuple[int, list[tuple[int, int, int]]] | None:
    """(da che posto, i giorni) della fila piu' lunga di giorni, uno dopo l'altro: almeno sette."""
    migliore, da, fila = None, 0, []
    for i, v in enumerate([*valori, None]):
        g = _giorno_di(v)
        if g and fila and _dopo(fila[-1], g):
            fila.append(g)
            continue
        if len(fila) >= 7 and (not migliore or len(fila) > len(migliore[1])):
            migliore = da, fila
        da, fila = i, [g] if g else []
    return migliore


def giorni_in_cima(riga, sotto) -> tuple[int, list[tuple[int, int, int]]] | None:
    """Quella riga e' la cima di un foglio a giorni? Una riga di dati coi numeri in fila («Serie A | 1 | 2 | 3…») no: «sotto» sono le righe dopo."""
    if not (trovati := giorni_in_fila(riga)):
        return None
    da, giorni = trovati
    prima, fine = list(riga[:da]), da + len(giorni)
    if not da or any(v is not None and type(v) is not str for v in prima) or any(type(v) is str and len(v) > 60 for v in prima):
        return None
    sue = [_nudo(v) for v in prima if type(v) is str and v.strip()]
    sicura = any(p in _DI_CHI for v in sue for p in v.split()) or all(g[1] for g in giorni) or len(giorni) >= 28
    if not sicura and any(b[0] - a[0] != 1 and b[0] != 1 for a, b in zip(giorni, giorni[1:])):   # coi buchi in mezzo solo se il resto lo dice
        return None
    chi = [r for r in sotto if any(type(v) is str and v.strip() for v in r[:da])]
    if not sue and not (chi and len(chi) * 2 >= len([r for r in sotto if any(v is not None for v in r)]) - 1):
        return None
    if any((q := giorni_in_fila(r)) and (q[0] != da or q[1][0][0] != giorni[0][0]) for r in sotto):   # anche sotto i numeri vanno in fila: e' una tabella di numeri. Febbraio sotto a gennaio no: ricomincia dall'1
        return None
    dentro = [v for r in sotto for v in r[da:fine] if v is not None]
    if not sicura and (not sotto or sum(type(v) in (int, float) for v in dentro) * 2 > len(dentro) or not dentro):
        return None
    return trovati


def posti_in_cima(riga, sotto) -> list[int] | None:
    """I posti delle colonne numerate di una piantina: «Fila | 1 | 2 | … | 6 | corridoio | 7 | … | 12», e sotto, di ogni fila, chi c'e' seduto. Anche «Campo | 9 | 10 | 11 | 12», le ore. None = non lo e'.
    Senza, le caselle vuote sparivano, e «D | Tosi | Ughetti | Ughetti» non diceva in che posti sono (2/1/2027)."""
    numeri = [i for i, v in enumerate(riga) if type(v) is int]
    if len(numeri) < 4 or not numeri[0] or any(riga[b] - riga[a] != 1 for a, b in zip(numeri, numeri[1:])) or numeri[-1] - numeri[0] + 1 - len(numeri) > 4:
        return None
    if any(v is not None and (type(v) is not str or len(v) > 30) for i, v in enumerate(riga) if i not in numeri):
        return None
    pieni = [r for r in sotto if any(v is not None for v in r)]
    col_nome = [r for r in pieni if any(type(v) is str and 0 < len(v.strip()) <= 30 for v in r[:numeri[0]])]
    dentro = [v for r in col_nome for i in numeri if i < len(r) and (v := r[i]) is not None]
    if len(col_nome) < 2 or len(col_nome) * 10 < len(pieni) * 7 or sum(type(v) is str for v in dentro) * 10 < len(dentro) * 7 or not dentro and not any(type(v) is str for v in riga[:numeri[0]]):
        return None
    return numeri


_CHE_GIORNO = {n[:k]: {i} for nomi in ("lunedi martedi mercoledi giovedi venerdi sabato domenica", "monday tuesday wednesday thursday friday saturday sunday") for i, n in enumerate(nomi.split()) for k in (3, len(n))} | {
    "l": {0}, "m": {1, 2}, "g": {3}, "v": {4}, "s": {5}, "d": {6}}
_DEI_GIORNI = re.compile(r"gg|giorn[oi]|settimana|days?|weekdays?|tage?|jours?|dias?|20\d\d")


def le_iniziali(riga, da: int, quanti: int) -> bool:
    """La riga «v | s | d | l | m…» accanto a quella dei giorni: dice che giorno e', non e' una persona. «Ada Conti | Banco | M | S | M | M…» invece sono i turni di Ada, mattina e sera:
    a sinistra c'e' un nome, e le lettere non fanno il giro della settimana (1/1/2027: in un foglio di turni sparivano i nomi di tutti)."""
    dentro = riga[da:da + quanti]
    if sum(v is not None for v in dentro) * 10 < quanti * 8 or any(type(v) in (int, float) for v in riga[:da]) or not all(v is None or type(v) is str for v in dentro):
        return False
    dentro = [v and cambia_parole._liscio(v[:12]).strip(" .") for v in dentro]
    if not all(v is None or v in _CHE_GIORNO for v in dentro):
        return False
    if any(type(v) is str and (pp := _nudo(v).split()) and pp[0] not in _DI_CHI and not any(p in _MESE or _DEI_GIORNI.fullmatch(p) for p in pp) for v in riga[:da]):
        return False
    oggi, sviste = set(range(7)), 0
    for v in dentro:
        if v is not None and not (giusti := oggi & _CHE_GIORNO[v]):
            sviste, giusti = sviste + 1, _CHE_GIORNO[v]
        qui = oggi if v is None else giusti
        oggi = {(g + 1) % 7 for g in qui} | ({0} if qui & {4, 5} else set())   # dopo il venerdi' il sabato, o subito il lunedi'
    return sviste <= (quanti >= 14)   # una lettera sbagliata in un mese intero capita


_TITOLI_SOTTO = _DI_CHI | frozenset("""orario orari sigla significato legenda mail interno mansione qualifica contratto residuo residue residui maturate godute firma recapito recapiti phone role""".split())
_E_UN_NOME = re.compile(r"(?:nom[ei]|nominativ[oi]|cognom[ei]|names?|nombre|nom)(?: (?:e )?(?:nome|cognome))?")


def altri_titoli(celle) -> bool:
    """«Nome | Ruolo | Telefono»: la riga dei nomi di un'altra tabella, sotto a quella dei giorni, e non una persona."""
    pieni = [v for v in celle if v is not None and v != ""]
    if len(pieni) < 2 or any(type(v) is not str or len(v) > 40 for v in pieni) or not (primo := _nudo(pieni[0])) or not (nome := _E_UN_NOME.fullmatch(primo)) and primo.split()[0] not in _TITOLI_SOTTO:
        return False
    nudi = [_nudo(v) for v in pieni]
    quanti = sum(n.split()[0] in _TITOLI_SOTTO and len(n.split()) < 3 for n in nudi if n)
    return len(set(nudi)) == len(nudi) and not any(n.isdigit() or len(n) < 3 and n not in _TITOLI_SOTTO for n in nudi) and (bool(nome) or quanti > 1 and quanti * 2 >= len(nudi))   # «Operatore | Ada Conti» e' una persona


def nomi_dei_giorni(giorni) -> list[str]:
    """«19»; «19/1» se il mese c'e'."""
    return [f"{g}/{m}" if m else str(g) for g, m, _a in giorni]


class _Oggetto:
    """Una tabella di Excel (Inserisci, Tabella): sa da sola dove comincia, dove finisce e come si chiamano le sue colonne. Il suo pezzo si riscrive quando cambia."""

    def __init__(self, foglio: _Foglio, pezzo: str):
        self.foglio, self.pezzo = foglio, pezzo
        x = foglio.libro.testo(pezzo)
        a = _primo(x, "table") or {}
        self.zona = self.era = _zona(a.get("ref", ""))
        if not self.zona:
            raise Errore(f"una tabella e' scritta in un modo che non conosco: {_A_MANO}")
        self.nome, self.di_fuori = a.get("displayName") or a.get("name", ""), a.get("tableType", "worksheet") != "worksheet"
        self.nomi_in_cima, self.totali = int(a.get("headerRowCount", "1") or 0) > 0, int(a.get("totalsRowCount", "0") or 0)
        self.colonne = [_leggibile(b.get("name", "")) for m in _segno("tableColumn").finditer(x) if (b := _attributi(m[2])) is not None]


def _su_due_righe(f: _Foglio, r: int, c1: int, c2: int) -> dict[int, str]:
    """«Mattina | | Pomeriggio |» sopra a «Giorno | Alla guida | Soccorritore | Alla guida | Soccorritore»: {colonna: «Soccorritore Pomeriggio»}. {} = i nomi non si ripetono, o sopra non c'e' niente che li distingua
    (1/1/2027: i turni dell'ambulanza risultavano senza nomi, e un cambio del pomeriggio e' finito alla mattina)."""
    nomi = {c: t for c in range(c1, c2 + 1) if (t := " ".join(f.si_legge(r, c).split()))}
    if r < 2 or len(nomi) < 3 or len({t.lower() for t in nomi.values()}) == len(nomi):
        return {}
    sopra = {c: t for c in range(c1, c2 + 1) if (k := f.celle.get(r - 1, {}).get(c)) is not None and _specie(f, k) == "testo" and (t := " ".join(f.si_legge(r - 1, c).split()))}
    if not 2 <= len(sopra) < len(nomi) or len({t.lower() for t in sopra.values()}) < len(sopra) or any(len(t) > 40 for t in sopra.values()):
        return {}
    unite = {x1: x2 for x1, r1, x2, r2 in f.unite() if r1 == r - 1 == r2}
    inizi, gruppo, quanti = sorted(sopra), {}, collections.Counter(t.lower() for t in nomi.values())
    for i, c in enumerate(inizi):
        fine = unite.get(c) or (inizi[i + 1] - 1 if i + 1 < len(inizi) else c2)
        if c not in unite:   # nessuna casella unita: «Mattina» puo' essere stata messa a occhio in mezzo alle sue colonne. Vale solo se comincia dalla prima, e prende solo i nomi che si ripetono
            suoi = [nomi[k].lower() for k in range(c, fine + 1) if k in nomi and quanti[nomi[k].lower()] > 1]
            if nomi.get(c, "").lower() not in suoi or len(set(suoi)) < len(suoi):
                return {}
        corto = re.sub(r"\s{0,5}\([^()]{0,40}\)", "", sopra[c]).strip(" -:") or sopra[c]
        gruppo.update((k, corto) for k in range(c, fine + 1) if c in unite or quanti.get(nomi.get(k, "").lower(), 0) > 1)
    if any(quanti[t.lower()] > 1 and c not in gruppo for c, t in nomi.items()):   # un «Alla guida» resta senza il suo gruppo: non si sa di chi e'
        return {}
    interi = {c: f"{t} {gruppo[c]}" if gruppo.get(c) and gruppo[c].lower() != t.lower() else t for c, t in nomi.items()}
    return interi if len({t.lower() for t in interi.values()}) == len(interi) else {}


class _Tabella:
    """«testa»: la riga dei nomi (0 = non c'e'); «dati»: le righe dei dati; «ultima»: l'ultima dove c'e' scritto qualcosa; «fine»: fin dove e' gia' preparata (caselle bordate, formule pronte);
    «totali»: le righe dei totali; «gruppi»: se i dati sono a pezzi, ognuno col suo totale, (prima riga, ultima, la riga del suo totale)."""

    def __init__(self, foglio: _Foglio, c1: int, c2: int, testa: int, dati: list[int], totali: list[int], gruppi=(), oggetto: _Oggetto | None = None, titolo: str = ""):
        self.foglio, self.c1, self.c2, self.testa, self.dati, self.totali, self.gruppi, self.oggetto, self.titolo = foglio, c1, c2, testa, dati, totali, list(gruppi), oggetto, titolo
        self.prima = dati[0] if dati else testa + 1 if testa else 1
        self.ultima = self.fine = dati[-1] if dati else self.prima - 1
        self.cima, self.giorni = testa, {}   # l'ultima riga dei titoli; se in cima ci sono i giorni, {colonna: (giorno, mese, anno)}
        self.nomi = {c: self._nome(c) for c in range(c1, c2 + 1)} | (_su_due_righe(foglio, testa, c1, c2) if testa else {})

    def coi_giorni(self, da: int, giorni: list, cima: int) -> None:
        """In cima ci sono i giorni. I nomi che mancano stanno nella riga sopra («Nome | Reparto | v | s | d», e sotto i numeri)."""
        self.giorni = {da + i: g for i, g in enumerate(giorni)}
        if cima > self.cima:
            self.cima = cima
            if not self.dati:
                self.prima, self.ultima, self.fine = cima + 1, cima, cima
        detti = [self.nomi[c] for c in self.giorni]
        if len(set(detti)) < len(detti) or not all(re.search(r"\d", n) for n in detti) or any(len(n) > 8 for n in detti):
            self.nomi.update(zip(self.giorni, nomi_dei_giorni(giorni)))
        for c, n in self.nomi.items():
            if not n and self.testa > 1 and self.foglio.celle.get(self.testa - 1, {}).get(c):
                self.nomi[c] = " ".join(self.foglio.si_legge(self.testa - 1, c).split())[:60]

    def _nome(self, c: int) -> str:
        if not self.testa:
            return ""
        t = self.foglio.si_legge(self.testa, c).strip()
        if not t:   # «Data» unita a quella di sopra: il testo sta nella prima
            t = next((self.foglio.si_legge(r1, c1).strip() for c1, r1, c2, r2 in self.foglio.unite() if c1 <= c <= c2 and r1 < self.testa <= r2), "")
        return " ".join(t.split())

    def colonne(self) -> list[str]:
        """I nomi, e la lettera per quelle che non ce l'hanno."""
        return [n or lettera(c) for c, n in self.nomi.items()]

    def in_parole(self, r: int) -> str:
        """«Data: 25/12/2026 | Negozio: Conad | Importo: 45,90»."""
        pezzi = []
        for c in range(self.c1, self.c2 + 1):
            t = " ".join(self.foglio.si_legge(r, c).split())
            if t:
                pezzi.append(f"{self.nomi[c] or lettera(c)}: {t[:120]}")
        return (" | ".join(pezzi) or "vuota")[:600]


def _specie(f: _Foglio, k: tuple) -> str:
    """Che cosa c'e' in una casella: «testo», «numero», «data», «ora», «percento», «vero», «errore», «» = niente."""
    s, t, v, formula = k
    if v is None and formula is None:
        return ""
    if t in ("s", "str", "inlineStr"):
        return "testo"
    if t in ("b", "e"):
        return "vero" if t == "b" else "errore"
    g = f.libro.stili.genere(s)
    return {"data e ora": "data", "durata": "ora", "percento": "percento", "data": "data", "ora": "ora"}.get(g, "numero")


def _sembra_un_dato(t: str) -> bool:
    """Un telefono, un'email, un importo: in cima a una colonna non ci sono."""
    return len(t) > 80 or bool(re.search(r"@|\d{5}|\d{4}[ /.-]?\d|[€$£]\s?\d|\d[.,]\d", t))


def _somma_di_sopra(f: _Foglio, r: int, c: int, testa: int) -> tuple[int, int] | None:
    """La formula li' somma la sua stessa colonna, piu' in alto? (da che riga, a che riga)."""
    k = f.celle.get(r, {}).get(c, _VUOTA)[3]
    if type(k) is not str or not _AGGREGA.search(k):
        return None
    for q in conti.riferimenti(k):
        if q.foglio(f.nome) == f.chiave and min(q.c1, q.c2) <= c <= max(q.c1, q.c2) and testa <= q.r1 <= q.r2 < r and (q.r2 > q.r1 or q.r2 == r - 1) and q.tipo in ("zona", "casella"):
            return q.r1, q.r2
    return None


class _Cercatore:
    """Trova le tabelle in un gruppo di colonne vicine, dall'alto in basso."""

    def __init__(self, f: _Foglio, c1: int, c2: int, piene: dict[int, list[int]], filtro: tuple | None, forzata: int = 0):
        self.f, self.c1, self.c2, self.filtro, self.forzata = f, c1, c2, filtro, forzata
        self.piene = {r: qui for r, cc in piene.items() if (qui := [c for c in cc if c1 <= c <= c2])}
        self.righe = sorted(self.piene)
        self.larghe, self._a_giorni = {}, {}
        for x1, r1, x2, r2 in f.unite():
            if x2 > x1 and r2 - r1 < 50:
                for r in range(r1, r2 + 1):
                    self.larghe.setdefault(r, set()).add((x1, x2))

    def specie(self, r: int, c: int) -> str:
        return _specie(self.f, self.f.celle.get(r, {}).get(c, _VUOTA))

    def veri(self, r: int) -> list:
        """La riga coi valori al loro posto: le date sono date."""
        fuori = []
        for c in range(self.c1, self.c2 + 1):
            k = self.f.celle.get(r, {}).get(c, _VUOTA)
            v = self.f.leggi_valore(k)
            fuori.append(conti.in_data(int(v), self.f.libro.dal_1904) if type(v) in (int, float) and v > 31 and self.specie(r, c) == "data" else None if type(v) is str and not v.strip() else v)
        return fuori

    def di_giorni(self, r: int, sotto: list[int]) -> tuple[int, list] | None:
        """(la prima colonna, i giorni) se quella e' la riga dei giorni del mese."""
        if r not in self._a_giorni:
            pieni = self.piene[r]
            self._a_giorni[r] = None if len(pieni) < 7 else giorni_in_cima(self.veri(r), [v for q in sotto if not le_iniziali(v := self.veri(q), *self._fila(r))])
        trovati = self._a_giorni[r]
        return trovati and (self.c1 + trovati[0], trovati[1])

    def _fila(self, r: int) -> tuple[int, int]:
        return (q[0], len(q[1])) if (q := giorni_in_fila(self.veri(r))) else (0, 1000)

    def punti(self, r: int, sotto: list[int]) -> float:
        """Quanto somiglia alla riga dei nomi: da 1,5 in su lo e'."""
        if r == self.forzata:
            return 9
        if self.di_giorni(r, sotto):
            return 6
        if len(self.piene[r]) > 4 and posti_in_cima(self.veri(r), [self.veri(q) for q in sotto]):
            return 5
        cc, f = self.piene[r], self.f
        larga = {c for q in (r, *sotto) for c in self.piene[q]}
        if len(cc) < 0.6 * len(larga) or len(cc) == 1 < len(larga) or self.larghe.get(r, set()) - (self.larghe.get(sotto[0], set()) if sotto else set()):
            return 0
        specie, testi = [self.specie(r, c) for c in cc], [f.si_legge(r, c).strip() for c in cc]
        scritti = [t for t, s in zip(testi, specie) if s == "testo"]
        anni = all(s == "testo" or s == "data" or s == "numero" and re.fullmatch(r"(?:19|20)\d\d", t) for s, t in zip(specie, testi))
        if not anni or (specie[0] != "testo" and not (sotto and cc[0] > min(larga))) or any(map(_sembra_un_dato, scritti)) or _TOTALE.match(testi[0]) or len(set(map(str.lower, testi))) < 0.7 * len(testi) and not _su_due_righe(f, r, self.c1, self.c2):
            return 0
        punti = len(cc) / len(larga)
        diverse = [c for c, s in zip(cc, specie) if s == "testo" and sotto and sum(1 for q in sotto if self.specie(q, c) not in ("testo", "")) * 2 > sum(1 for q in sotto if self.specie(q, c))]
        stile = lambda q: sum(1 for c in cc if f.libro.stili.vistoso(f.celle.get(q, {}).get(c, _VUOTA)[0])) / len(cc)  # noqa: E731
        punti += (1 + len(diverse) / len(cc) if diverse else 0) + (0.8 if stile(r) > 0.5 and (not sotto or stile(sotto[0]) < 0.5) else 0) + (0.5 if any(_nudo(t).split(" ")[0] in _TIPICI for t in scritti) else 0)
        if self.filtro and self.filtro[1] == r and self.filtro[0] in range(self.c1, self.c2 + 1):
            punti += 3
        if len(cc) == 1:   # una colonna sola: «Spesa» e sotto le cose da comprare
            return punti - 0.5 if punti > 1.5 else 0
        ripetuti = sum(1 for c, t in zip(cc, testi) if any(f.si_legge(q, c).strip().lower() == t.lower() for q in sotto))
        return punti + 0.5 - 1.5 * bool(ripetuti)

    def totale(self, r: int, testa: int) -> bool:
        """E' una riga di totali: lo dice («Totale»), o somma la sua colonna. «Total | 25/12/2026 | 45,90» invece e' un distributore: ha la sua data."""
        cc = self.piene[r]
        kk = self.f.celle[r]
        for c in cc:
            if type(kk[c][3]) is str and _somma_di_sopra(self.f, r, c, testa):
                return True
        if self.specie(r, cc[0]) != "testo" or not _TOTALE.match(self.f.si_legge(r, cc[0])):
            return False
        return not any(self.specie(r, c) == "data" and kk[c][3] is None for c in cc[1:]) and sum(1 for c in cc[1:] if self.specie(r, c) == "testo") <= 1

    def testa(self, i: int) -> int | None:
        """Da «i» in giu', il posto della riga dei nomi del prossimo blocco (nelle prime righe). None = non ce n'e' una."""
        trovata, larga = None, 0
        for k in range(i, min(len(self.righe), i + 25)):
            r = self.righe[k]
            if trovata is not None and (k > trovata + 10 or r > self.righe[k - 1] + 2 or self.totale(r, self.righe[trovata])):
                break
            if len(self.piene[r]) <= larga:
                continue
            sotto = [q for q in self.righe[k + 1:k + 7]]
            if self.punti(r, sotto if sotto and sotto[0] <= r + 2 else []) >= (2 if larga else 1.5):   # «Cliente | Rossi» sta sopra a «Voce | Quantita' | Prezzo»: vale la piu' larga
                trovata, larga = k, len(self.piene[r])
        return trovata

    def simile(self, r: int, tipi: dict[int, str]) -> bool:
        """Somiglia alle righe dei dati: le stesse colonne, con dentro lo stesso tipo di cose."""
        cc = self.piene[r]
        vanno = sum(1 for c in cc if tipi.get(c) in ("", None, self.specie(r, c)))
        return len(cc) * 2 >= len(tipi) and vanno >= 0.6 * len(cc) and not self.larghe.get(r)

    def tipi(self, righe: list[int]) -> dict[int, str]:
        """Per ogni colonna, che cosa c'e' di solito."""
        fuori = {}
        for c in range(self.c1, self.c2 + 1):
            visti = [s for r in righe if (s := self.specie(r, c))]
            if visti:
                fuori[c] = max(set(visti), key=visti.count)
        return fuori

    def tutte(self) -> list[_Tabella]:
        fuori, i = [], 0
        while i < len(self.righe):
            k = self.testa(i)
            inizio = i if k is None else k + 1
            testa = 0 if k is None else self.righe[k]
            t, i = self._una(testa, inizio, i)
            if t:
                fuori.append(t)
        return fuori

    def _una(self, testa: int, i: int, da: int) -> tuple[_Tabella | None, int]:
        """Una tabella dalla riga dei nomi in giu', e dove riprende a guardare dopo."""
        righe, pezzi, tipi, cima = self.righe, [([], [])], {}, self.f.si_legge(testa, self.piene[testa][0]).strip().lower() if testa else ""
        prec = testa or righe[i] - 1
        giorni = self._a_giorni.get(testa)
        if giorni and i < len(righe) and le_iniziali(self.veri(righe[i]), giorni[0], len(giorni[1])):   # «v | s | d | l» sotto ai numeri
            prec, i = righe[i], i + 1
        sotto_i_nomi = prec
        while i < len(righe):
            r = righe[i]
            dati, totali = pezzi[-1]
            tot = bool(testa or dati) and self.totale(r, testa or (dati[0] if dati else r))
            if giorni and r > prec + 1 and dati and any(self.di_giorni(q, righe[j + 1:j + 7]) for j, q in enumerate(righe[i:i + 3], i)):   # «Febbraio», e sotto un'altra volta i giorni
                break
            if r > prec + 1 or totali:   # dopo una riga vuota, o dopo i totali: continua, o e' un'altra cosa?
                if not tot and (dati or totali):
                    sotto = [q for q in righe[i + 1:i + 7]] if i + 1 < len(righe) and righe[i + 1] <= r + 2 else []
                    if not self.simile(r, tipi) or self.punti(r, sotto) >= 1.5 and any(self.specie(r, c) == "testo" and tipi.get(c) not in ("testo", "", None) for c in self.piene[r]):
                        break
                    if not totali and not testa and r > prec + 1:
                        break   # senza nomi in cima, una riga vuota divide due cose diverse
                elif not tot and r > prec + 2:
                    break
            elif cima and dati and self.f.si_legge(r, self.piene[r][0]).strip().lower() == cima and self.punti(r, righe[i + 1:i + 7]) >= 1.5:
                break   # i nomi un'altra volta: qui comincia un'altra tabella
            if tot:
                totali.append(r)
            elif totali:
                pezzi.append(([r], []))
            else:
                dati.append(r)
                if len(dati) in (1, 5, 10):
                    tipi = self.tipi(dati)
            prec, i = r, i + 1
        while len(pezzi) > 1 and not pezzi[-1][1]:   # righe dopo i totali, senza un totale loro: non sono dati
            dopo = pezzi.pop()[0]
            i = righe.index(dopo[0])
            while i < len(righe) and righe[i] == pezzi[-1][1][-1] + 1:   # «IVA 22%», «Da pagare»: attaccate ai totali, vanno con loro
                pezzi[-1][1].append(righe[i])
                i += 1
        dati = pezzi[-1][0]
        if not pezzi[-1][1]:
            while len(dati) > 1 and self._nota(dati[-1]):
                dati.pop()
        tutti = [r for d, _t in pezzi for r in d]
        if not testa and (len(tutti) < 2 or not tutti):
            return None, max(i, da + 1)
        gruppi = [(d[0], d[-1], t[0]) for d, t in pezzi if d and t] if len(pezzi) > 1 else []
        titolo = next((self.f.si_legge(r, self.piene[r][0]).strip() for r in reversed(righe[max(0, da - 3):righe.index(testa)] if testa else []) if len(self.piene[r]) == 1), "")
        fatta = _Tabella(self.f, self.c1, self.c2, testa, tutti, [r for _d, t in pezzi for r in t], gruppi, None, titolo)
        if giorni:
            fatta.coi_giorni(self.c1 + giorni[0], giorni[1], sotto_i_nomi)
        return fatta, max(i, da + 1)

    def _nota(self, r: int) -> bool:
        cc = self.piene[r]
        t = self.f.si_legge(r, cc[0]) if len(cc) == 1 and self.specie(r, cc[0]) == "testo" else ""
        return bool(t) and self.c2 > self.c1 and (len(t) > 60 or bool(_NOTA.match(t)) or any(a <= cc[0] <= b for a, b in self.larghe.get(r, ())))


def _tabelle(f: _Foglio, forzata: int = 0) -> list[_Tabella]:
    """Le tabelle di un foglio, dall'alto in basso. «forzata»: una riga che si sa essere quella dei nomi."""
    piene = {r: qui for r, cc in f.celle.items() if (qui := sorted(c for c, k in cc.items() if f.piena(k)))}
    fuori = []
    for o in f.oggetti:
        fuori.append(_da_oggetto(f, o, piene))
        c1, r1, c2, _r2 = o.zona
        for r in [r for r in piene if r1 <= r <= max(o.zona[3], *fuori[-1].totali, 0)]:
            piene[r] = [c for c in piene[r] if not c1 <= c <= c2]
    m = next((z for m in _segno("autoFilter").finditer(f.coda) if (z := _zona(_attributi(m[2]).get("ref", "")))), None)
    colonne = sorted({c for cc in piene.values() for c in cc})
    gruppi = []
    for c in colonne:
        if gruppi and (c == gruppi[-1][1] + 1 or m and m[0] <= gruppi[-1][1] and c <= m[2]):
            gruppi[-1][1] = c
        else:
            gruppi.append([c, c])
    trovate = []
    for c1, c2 in gruppi:
        nuove = _Cercatore(f, c1, c2, piene, m, forzata).tutte()
        prima = trovate[-1] if trovate else None
        if len(nuove) == 1 and prima and prima.c2 == c1 - 2 and _stessa(prima, nuove[0]):   # una colonna vuota in mezzo, per bellezza
            nuove = _Cercatore(f, prima.c1, c2, piene, m, forzata).tutte()
            trovate.pop()
        trovate += nuove
    fuori += trovate
    for t in fuori:
        _preparate(t)
    return sorted(fuori, key=lambda t: (t.testa or t.prima, t.c1))


def _stessa(a: _Tabella, b: _Tabella) -> bool:
    """Due gruppi di colonne con una colonna vuota in mezzo sono una tabella sola se hanno le stesse righe e nomi tutti diversi."""
    righe_a, righe_b = set(a.dati), set(b.dati)
    return a.testa == b.testa and a.testa > 0 and len(righe_a & righe_b) >= 0.8 * len(righe_a | righe_b) and not set(map(str.lower, a.nomi.values())) & set(map(str.lower, b.nomi.values()))


def _da_oggetto(f: _Foglio, o: _Oggetto, piene: dict[int, list[int]]) -> _Tabella:
    """Una tabella di Excel: la zona la dice lei. I totali possono stare dentro (la sua riga dei totali) o subito sotto, scritti a mano."""
    c1, r1, c2, r2 = o.zona
    testa, fine = r1 if o.nomi_in_cima else 0, r2 - o.totali
    dati = list(range(r1 + o.nomi_in_cima, fine + 1))
    totali = [r2] if o.totali else []
    if not o.totali:
        for r in range(r2 + 1, r2 + 4):
            cc = [c for c in piene.get(r, ()) if c1 <= c <= c2]
            if cc and (_TOTALE.match(f.si_legge(r, cc[0])) or any(o.nome.lower() + "[" in str(f.celle[r][c][3] or "").lower() or _somma_di_sopra(f, r, c, r1) for c in cc)):
                totali.append(r)
    t = _Tabella(f, c1, c2, testa, dati, totali, (), o, o.nome)
    if o.colonne and len(o.colonne) == c2 - c1 + 1:
        t.nomi = {c1 + i: " ".join(n.split()) for i, n in enumerate(o.colonne)}
        if giorni := giorni_in_fila(o.colonne):
            t.giorni = {c1 + giorni[0] + i: g for i, g in enumerate(giorni[1])}
    return t


def _costanti(t: _Tabella, r: int) -> list[int]:
    """Le colonne dove in quella riga c'e' scritto qualcosa a mano (non una formula)."""
    cc = t.foglio.celle.get(r, {})
    return [c for c in range(t.c1, t.c2 + 1) if (k := cc.get(c)) and k[3] is None and t.foglio.piena(k)]


_SETTIMANA = frozenset("lunedi martedi mercoledi giovedi venerdi sabato domenica lun mar mer gio ven sab dom monday tuesday wednesday thursday friday saturday sunday mon tue wed thu fri sat sun l m g v s d".split())


def _solo_numerata(t: _Tabella, r: int, cc: list[int]) -> bool:
    """Una riga pronta da riempire: c'e' gia' il numero («1, 2, 3…») o il giorno («25/12, venerdi'»), e il resto e' vuoto."""
    if not cc:
        return True
    if len(cc) > 1 and len(cc) * 2 > t.c2 - t.c1 + 1:
        return False
    for c in cc:
        k, prima = (t.foglio.celle.get(q, {}).get(c, _VUOTA) for q in (r, r - 1))
        a, b = t.foglio.leggi_valore(k), t.foglio.leggi_valore(prima)
        if type(a) is str and len(cc) > 1 and cambia_parole._liscio(a).strip(" .") in _SETTIMANA:
            continue
        if type(a) not in (int, float) or type(b) not in (int, float) or a - b != 1:
            return False
    return t.c2 > t.c1


def _preparate(t: _Tabella) -> None:
    """Dove finiscono i dati veri («ultima») e dove finisce la parte gia' pronta («fine»): caselle bordate, formule gia' scritte, numeri di riga. Li' si scrive, senza spostare niente."""
    f = t.foglio
    if t.gruppi:
        return
    if not t.dati:
        t.ultima = t.fine = t.cima
    limite = min((r for r in t.totali if r > t.prima - 1), default=0)
    if t.oggetto:
        t.fine = t.oggetto.zona[3] - t.oggetto.totali
    elif limite:
        vuote = range(t.ultima + 1, limite)
        coperte = max((z[1] for c in range(t.c1, t.c2 + 1) if (z := _somma_di_sopra(f, limite, c, t.testa)) and z[1] < limite), default=0)
        pronte = [r for r in vuote if _come_i_dati(t, r)]
        if len(vuote) > 1 and (coperte - t.ultima > 1 or len(pronte) > 1):
            t.fine = max(min(coperte, limite - 1), max(pronte, default=0), t.ultima)
    ultima = next((r for r in reversed(t.dati) if _costanti(t, r)), t.prima - 1)
    while ultima >= t.prima + 1 and _solo_numerata(t, ultima, _costanti(t, ultima)) and any(not _solo_numerata(t, r, _costanti(t, r)) for r in (t.prima, ultima - 1)):
        ultima -= 1
    if ultima < t.prima and not t.testa:
        return
    t.ultima = max(ultima, t.prima - 1)
    t.fine = max(t.fine, t.ultima)


def _come_i_dati(t: _Tabella, r: int) -> bool:
    """Una riga vuota ma gia' vestita come quelle dei dati: bordi, colori, formato degli euro."""
    sopra, qui = (t.foglio.celle.get(q, {}) for q in (t.ultima, r))
    vestite = [c for c in range(t.c1, t.c2 + 1) if sopra.get(c, _VUOTA)[0]]
    return bool(vestite) and sum(1 for c in vestite if qui.get(c, _VUOTA)[0]) * 2 >= len(vestite)


# ------------------------------------------------------------------ i valori: «45,90» e' un numero, «0712345678» no

_MESE = {n[:k]: i for i, n in enumerate(_MESI, 1) for k in (3, len(n))} | {"sett": 9, **{n: i for i, nn in enumerate(("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"), 1) for n in (nn, nn[:3])}}
_DATA = re.compile(r"(\d{1,4})\s?([/.-])\s?(\d{1,2})(?:\s?\2\s?(\d{4}|\d{2}))?")
_DATA_A_PAROLE = re.compile(r"(?:(?:lun|mar|mer|gio|ven|sab|dom)[a-zìi']{0,6}\.?,?\s{1,3})?(?:(\d{1,2})[°ºª]?\s{0,3}(?:di\s{1,3})?)?([a-z]{3,10})\.?(?:\s{0,3},?\s{0,3}(?:del\s{1,3})?'?(\d{4}|\d{2}))?", _I)
_ORA = re.compile(r"(?:alle\s|ore\s|h\s?)?\s?(\d{1,3})(?:\s?[:.h]\s?([0-5]\d))?(?:\s?[:.m]\s?([0-5]\d))?\s?(am|pm|[ap]\.m\.|h|ore)?", _I)
_MONETE = re.compile(r"€|\$|£|\b(?:euro|eur|usd|dollar[oi]|chf|gbp)\b", _I)
_VICINI = {"oggi": 0, "ieri": -1, "domani": 1, "dopodomani": 2, "l'altro ieri": -2, "altroieri": -2}
_SI = frozenset("si sì vero true x ✓ ✔ ok fatto yes 1".split())
_NO = frozenset("no falso false 0".split()) | {"", "-"}
_FORMATO = {"data": "dd/mm/yyyy", "ora": "h:mm", "ore": "[h]:mm", "data e ora": "dd/mm/yyyy h:mm", "percento": "0%", "euro": '#,##0.00\\ "€"', "decimali": "#,##0.00"}


def _oggi() -> datetime.date:
    return datetime.date.today()


def _anno(t: str | None) -> int:
    """«26» e' il 2026, «85» il 1985; se non e' detto, quest'anno (come fa Excel)."""
    if not t:
        return _oggi().year
    n = int(t)
    return n if len(t) == 4 else 2000 + n if n <= _oggi().year % 100 + 20 else 1900 + n


def _data_detta(t: str) -> tuple[datetime.date, bool] | None:
    """«25/12/2026», «25-12-26», «2026-12-25», «25 dicembre 2026», «dicembre 2026»: (la data, il giorno era detto?). None = non e' una data; Errore = e' una data che non esiste."""
    t = " ".join(t.split())
    m, q = _DATA.fullmatch(t), None
    if m:
        a, b, c = m[1], int(m[3]), m[4]
        if len(a) > 2:
            if len(a) != 4 or not c or len(c) > 2:
                return None
            q = int(a), b, int(c)
        else:
            q = (_anno(c), b, int(a)) if b <= 12 or int(a) > 12 else (_anno(c), int(a), b)   # «12/25/2026» e' scritta all'americana: il mese 25 non c'e'
    elif (m := _DATA_A_PAROLE.fullmatch(cambia_parole._liscio(t))) and m[2] in _MESE and (m[1] or m[3]):
        q = _anno(m[3]), _MESE[m[2]], int(m[1] or 1)
    if not q:
        return None
    try:
        return datetime.date(*q), not (m.re is _DATA_A_PAROLE and not m[1])
    except ValueError as exc:
        raise Errore(f"«{t}» e' una data che non esiste") from exc


def _ora_detta(t: str) -> float | None:
    """«18:30», «18.30», «ore 9», «7:45 pm»: la parte di giorno. Anche le ore di lavoro, «120:30»."""
    m = _ORA.fullmatch(t.strip())
    if not m or not (m[2] or m[4] or t.strip().lower().startswith(("ore", "alle", "h"))):
        return None
    ore = int(m[1])
    if (m[4] or "").lower().startswith("p") and ore < 12:
        ore += 12
    elif (m[4] or "").lower().startswith("a") and ore == 12:
        ore = 0
    return (ore * 3600 + int(m[2] or 0) * 60 + int(m[3] or 0)) / 86400


def _momento(t: str) -> tuple[datetime.date, float | None, bool] | None:
    """Una data, con l'ora se c'e': «25/12/2026 18:30», «2026-12-25T18:30:00»."""
    t = t.strip()
    if t.lower() in _VICINI:
        return _oggi() + datetime.timedelta(_VICINI[t.lower()]), None, True
    if g := _data_detta(t):
        return g[0], None, g[1]
    m = re.fullmatch(r"(.{6,30}?)(?:T|,?\s{1,3}(?:alle\s|ore\s){0,2})(\d{1,2}[:.]\d{2}(?:[:.]\d{2})?)(?:\.\d{1,6})?(?:Z|\+00:00)?", t)
    if m and (g := _data_detta(m[1])) and (o := _ora_detta(m[2])) is not None:
        return g[0], o, g[1]
    return None


def _numero_detto(t: str) -> tuple[float, str] | None:
    """«45,90», «€ 1.234,50», «45.90», «(12,00)», «22%»: (il numero, «euro», «percento» o «»). None = non e' un numero: anche «00123», «0712345678» e «+39 333 1234567», che sono codici."""
    t = " ".join(t.replace("\u00a0", " ").replace("\u202f", " ").replace("−", "-").split())
    che = "percento" if t.endswith("%") else "euro" if _MONETE.search(t) else ""
    n = _MONETE.sub("", t.rstrip("% ") if che == "percento" else t).strip()
    meno = n.startswith(("-", "- ")) or n.endswith("-") or n[:1] + n[-1:] == "()"
    piu = n.startswith("+")
    n = n.strip("+-() ")
    if re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3}){1,4}(?:,\d{1,10})?", n):
        n = n.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(?:(?: \d{3}){1,4}|(?:['’]\d{3}){1,4})(?:[.,]\d{1,10})?", n) and (che or re.search(r"[.,]\d{1,2}$|['’]", n)):
        n = re.sub(r"[ '’]", "", n).replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(?:,\d{3}){1,4}\.\d{1,10}", n):   # 1,234.50: scritto all'inglese
        n = n.replace(",", "")
    elif re.fullmatch(r"\d{1,15}(?:[.,]\d{1,12})?", n):
        n = n.replace(",", ".")
    else:
        return None
    cifre = n.replace(".", "")
    if len(cifre) > 15 or re.match(r"0\d", n) or piu and len(cifre) > 7:
        return None
    v = -float(n) if meno else float(n)
    v = v / 100 if che == "percento" else v
    v = conti.tondo(v)
    return (int(v) if v.is_integer() else v), che


class _Colonna:
    """Che cosa c'e' di solito in una colonna, per scriverci una cosa nuova nello stesso modo. «che»: «testo», «numero», «data», «ora», «percento», «vero»; «» = un po' di tutto, o niente."""

    def __init__(self, t: _Tabella, c: int):
        f = self.foglio = t.foglio
        self.nome, self.lettera = t.nomi.get(c, "") or lettera(c), lettera(c)
        dati = [r for r in t.dati if r <= t.ultima]
        righe = [r for r in (dati if len(dati) <= 80 else dati[:20] + dati[-60:]) if f.celle.get(r, {}).get(c)]
        celle = [f.celle[r][c] for r in righe]
        specie = [s for k in celle if (s := _specie(f, k)) not in ("", "errore")]
        self.valori = [f.leggi_valore(k) for k in celle if f.piena(k)]
        self.testi = [v for v in self.valori if type(v) is str]
        che = max(sorted(set(specie)), key=specie.count) if specie else ""
        self.che = che if che and specie.count(che) >= 0.6 * len(specie) else ""
        self.mista = bool(specie) and not self.che
        self.con_testi = "testo" in specie
        self.stili = [k[0] for k in celle if _specie(f, k) == self.che] if self.che else []
        if not specie:   # vuota: forse il formato e' gia' pronto
            pronte = [f.celle.get(r, {}).get(c, _VUOTA)[0] for r in range(t.prima, min(t.fine, t.prima + 5) + 1)]
            self.che = {"data e ora": "data", "durata": "ora", "": ""}.get(g := next((g for s in pronte if (g := f.libro.stili.genere(s))), ""), g)

    @classmethod
    def sciolta(cls, f: _Foglio, r: int, c: int) -> _Colonna:
        """Una casella fuori dai dati (un titolo, un totale scritto a mano): vale quello che c'era li', o come e' scritto il valore."""
        q = cls.__new__(cls)
        q.foglio, q.nome, q.lettera, q.valori, q.testi, q.stili, q.con_testi, q.mista = f, f"{lettera(c)}{r}", lettera(c), [], [], [], True, False
        k = f.celle.get(r, {}).get(c, _VUOTA)
        q.che = s if (s := _specie(f, k)) in ("data", "ora", "percento") else {"data e ora": "data", "durata": "ora"}.get(g := f.libro.stili.genere(k[0]), g) if not s else ""
        return q

    def in_mezzo(self) -> bool:
        """Le percentuali scritte come 22 e non come 0,22."""
        nn = [abs(v) for v in self.valori if type(v) in (int, float)]
        return bool(nn) and sum(1 for v in nn if v >= 1) * 2 > len(nn)


class _Penna:
    """Fa di un valore detto la casella da scrivere: il tipo giusto, e lo stile giusto."""

    def __init__(self, libro: _Libro):
        self.libro = libro

    def numero(self, s: int, n: float) -> tuple:
        if not math.isfinite(n) or abs(n) > 1e300:
            raise Errore("e' un numero troppo grande")
        return s, "n", repr(int(n) if float(n).is_integer() and abs(n) < 1e15 else float(n)), None

    def col_formato(self, s: int, che: str, col: _Colonna) -> int:
        """Lo stile «s», se mostra gia' quel tipo di cosa; se no lo stesso col formato giusto: quello delle altre caselle, o uno di Excel."""
        g = self.libro.stili.genere(s)
        voluto = {"euro": "numero", "decimali": "numero"}.get(che, che)
        if g == voluto or voluto == "numero" and g in ("", "percento") and che not in ("euro", "decimali") or voluto == "ora" and g in ("durata", "data e ora") or voluto == "data" and g == "data e ora":
            return s
        simili = next((x for x in reversed(col.stili) if self.libro.stili.genere(x) == voluto), None)
        return self.libro.stili.con(s, self.libro.stili.codice(simili) if simili is not None else _FORMATO.get(che, "General"))

    def in_ore(self, s: int, n: float, col: _Colonna) -> tuple:
        """Le ore di lavoro passano il giorno: con «h:mm» 36 ore e un quarto si leggerebbero 12:15 (1/1/2027)."""
        s = self.col_formato(s, "ora", col)
        return self.numero(self.libro.stili.con(s, _FORMATO["ore"]) if abs(n) >= 1 and self.libro.stili.genere(s) in ("ora", "data e ora") else s, n)

    def casella(self, v, col: _Colonna, s: int, era: tuple | None = None) -> tuple | None:
        """«v» com'e' stato detto → la casella. «era»: quella di prima, se c'era. None = vuota."""
        if isinstance(v, datetime.datetime):
            v = v.isoformat(" ", "minutes")
        elif isinstance(v, datetime.date):
            v = v.isoformat()
        elif v is not None and not isinstance(v, (str, int, float)):
            raise Errore(f"«{str(v)[:60]}» non e' un valore da scrivere in una casella: ci va un testo, un numero o una data")
        if v is None or isinstance(v, str) and not v.strip():
            return None
        che = col.che
        if (col.mista or not che) and era and self.libro.stili.xf and (k := _specie(col.foglio, era)) in ("data", "ora", "percento", "numero"):
            che = k
        if self.libro.stili.genere(s) == "testo":
            che = "testo"
        if isinstance(v, str) and v.startswith("'") and len(v) > 1:   # l'apostrofo davanti: «questo e' un testo», come in Excel
            return self.libro.casella_di_testo(s, v[1:])
        if isinstance(v, bool):
            return self._si_o_no(v, col, s, che)
        return {"testo": self._testo, "data": self._data, "ora": self._ora, "percento": self._percento, "numero": self._numero, "vero": self._vero}.get(che, self._da_solo)(v, col, s)

    def _si_o_no(self, v: bool, col: _Colonna, s: int, che: str) -> tuple | None:
        if che == "vero":
            return s, "b", "1" if v else "0", None
        lisci = [cambia_parole._liscio(t) for t in col.testi]
        if lisci and all(t in ("x", "✓", "✔") for t in lisci):
            return self.libro.casella_di_testo(s, col.testi[-1]) if v else None
        if col.valori and not col.testi and set(col.valori) <= {0, 1}:
            return self.numero(s, int(v))
        return self.libro.casella_di_testo(s, self._come_c_e(col, "si" if v else "no") or ("Sì" if v else "No"))

    @staticmethod
    def _come_c_e(col: _Colonna, liscio: str) -> str:
        """La stessa parola com'e' gia' scritta nella colonna."""
        uguali = [t for t in col.testi if cambia_parole._liscio(t).strip() == liscio]
        return max(uguali, key=uguali.count) if uguali else ""

    def _testo(self, v, col: _Colonna, s: int) -> tuple:
        """In una colonna di testi resta un testo, scritto come gli altri: «45,90» accanto a «€ 12,00» diventa «€ 45,90», e una data prende la forma delle altre."""
        t = v if isinstance(v, str) else _generale(v)
        esempio = next((x for x in reversed(col.testi) if x.strip()), "")
        if (g := _data_o_niente(t)) and (come := _forma_di_data(col.testi)):
            t = come(g)
        elif (n := cambia_parole._solo_un_importo(t)) and (e := cambia_parole._solo_un_importo(esempio)) and all(map(cambia_parole._solo_un_importo, col.testi)) and (cambia_parole._MONETA.search(esempio) or "," in e) \
                and _che_moneta(t) in ("", _che_moneta(esempio)):
            t = esempio.replace(e, cambia_parole._scritto_come(e, n), 1)
        elif t == t.lower() and (gia := self._come_c_e(col, cambia_parole._liscio(t).strip())):
            t = gia
        return self.libro.casella_di_testo(s, t)

    def _data(self, v, col: _Colonna, s: int) -> tuple:
        if not isinstance(v, str):
            if 10_000 < v < 100_000:   # e' gia' il numero di una data
                return self.numero(self.col_formato(s, "data", col), v)
            raise Errore(f"nella colonna «{col.nome}» ci vanno le date, e «{_generale(v)}» non lo e': scrivila come 25/12/2026")
        codice = self.libro.stili.codice(col.stili[-1] if col.stili else s)
        senza_giorno = "d" not in _NON_CONTA.sub("", codice).lower() and _genere(codice) == "data"
        m = _momento(v)
        if not m or not m[2] and not senza_giorno:
            if m or re.search(r"\d", v):
                raise Errore(f"nella colonna «{col.nome}» ci vanno le date, e «{v.strip()[:60]}» non lo e': scrivila come 25/12/2026")
            return self.libro.casella_di_testo(s, v)
        n = conti.in_numero(m[0], self.libro.dal_1904)
        if n < 0:
            raise Errore(f"«{v.strip()[:60]}» e' troppo indietro nel tempo per una data di Excel: scrivila come testo, con un apostrofo davanti")
        con_l_ora = m[1] is not None and (_genere(codice) == "data e ora" or not col.stili)
        return self.numero(self.col_formato(s, "data e ora" if con_l_ora and not col.stili else "data", col), n + (m[1] if con_l_ora else 0))

    def _ora(self, v, col: _Colonna, s: int) -> tuple:
        if isinstance(v, str):
            n = _ora_detta(v)
            if n is None and (x := _numero_detto(v)):
                n = x[0] / 24 if x[0] >= 1 else x[0]   # «7,5» ore
            if n is None:
                if re.search(r"\d", v):
                    raise Errore(f"nella colonna «{col.nome}» ci vanno le ore, e «{v.strip()[:60]}» non lo e': scrivila come 18:30")
                return self.libro.casella_di_testo(s, v)
        else:
            n = v / 24 if v >= 1 else v
        return self.in_ore(s, n, col)

    def _percento(self, v, col: _Colonna, s: int) -> tuple:
        x = _numero_detto(v) if isinstance(v, str) else (v, "")
        if not x:
            return self._non_numero(v, col, s, "22%")
        n = x[0] / 100 if x[1] != "percento" and abs(x[0]) >= 1 else x[0]   # «22» in una colonna di percentuali e' 22%, come quando lo si batte in Excel
        return self.numero(self.col_formato(s, "percento", col), n)

    def _numero(self, v, col: _Colonna, s: int) -> tuple:
        x = _numero_detto(v) if isinstance(v, str) else (v, "")
        if not x:
            return self._non_numero(v, col, s, "45,90")
        n = x[0] * 100 if x[1] == "percento" and col.in_mezzo() else x[0]
        return self.numero(s, conti.tondo(n) if isinstance(n, float) else n)

    def _non_numero(self, v: str, col: _Colonna, s: int, esempio: str) -> tuple:
        """«n.d.» in mezzo agli importi va bene, e' un testo. «45,90 circa» no: resterebbe fuori dalla somma e nessuno se ne accorgerebbe."""
        cifre = re.sub(r"\D", "", v)
        if cifre and not col.con_testi and not re.fullmatch(r"\+?[\d\s/.-]+|[A-Za-z]{0,6}\d[\w/.-]{3,}", v.strip()):
            raise Errore(f"nella colonna «{col.nome}» ci vanno i numeri, e «{v.strip()[:60]}» non lo e': scrivi solo il numero, per esempio {esempio}")
        return self.libro.casella_di_testo(s, v)

    def _vero(self, v, col: _Colonna, s: int) -> tuple:
        t = cambia_parole._liscio(str(v)).strip()
        if t in _SI or t in _NO:
            return s, "b", "1" if t in _SI else "0", None
        return self.libro.casella_di_testo(s, str(v))

    def _da_solo(self, v, col: _Colonna, s: int) -> tuple:
        """La colonna non dice niente (e' vuota, o c'e' un po' di tutto): si decide da come e' scritto."""
        if not isinstance(v, str):
            return self.numero(s, v)
        t = v.strip()
        if re.search(r"\d{4}|\d[/.-]\d{1,2}[/.-]\d", t) and (m := _momento(t)) and m[2]:   # «73.00», «18.50», «40-42»: due pezzi soli qui non sono mai una data, e non si scriveva niente perche' «e' una data che non esiste» (26/12/2026)
            return self._data(v, col, s)
        if re.fullmatch(r"\d{1,3}:[0-5]\d(?::[0-5]\d)?", t):
            return self.in_ore(s, _ora_detta(t), col)
        x = _numero_detto(t)
        if not x or len(re.sub(r"\D", "", t)) > 8 and not re.search(r"[.,]", t):   # otto cifre e piu', tutte attaccate: un telefono, un codice
            return self.libro.casella_di_testo(s, v)
        che = x[1] or ("decimali" if re.search(r"[.,]\d\d$", t) else "")
        if che == "percento" and re.search(r"[.,]\d", t):
            return self.numero(self.libro.stili.con(s, "0.00%") if self.libro.stili.genere(s) != "percento" else s, x[0])
        return self.numero(self.col_formato(s, che, col) if che else s, x[0])


def _data_o_niente(t: str) -> datetime.date | None:
    try:
        g = _data_detta(t) if re.search(r"\d", t) and len(t) < 30 else None
    except Errore:
        return None
    return g[0] if g and g[1] else None


def _forma_di_data(testi: list[str]):
    """Se le altre caselle sono date scritte come testo, tutte nello stesso modo: come si scrive li' una data. None = no."""
    ultimi = [t.strip() for t in testi[-20:] if t.strip()]
    if not ultimi or not all(map(_data_o_niente, ultimi)):
        return None
    for forma in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y", "%Y-%m-%d", "%d/%m"):
        if all(re.fullmatch(re.sub("%Y", r"\\d{4}", re.sub("%[dmy]", r"\\d{2}", re.escape(forma).replace("\\%", "%").replace("%%", "%"))), t) for t in ultimi):
            return lambda g: g.strftime(forma)  # noqa: B023
    if all(re.fullmatch(r"\d{1,2} [a-zì]+ \d{4}", t) for t in ultimi):
        return lambda g: f"{g.day} {_MESI[g.month - 1]} {g.year}"
    return None


# ------------------------------------------------------------------ capire di che foglio, di che colonna e di che riga si parla

_IN_BREVE = {"qta": "quantita", "q": "quantita", "tel": "telefono", "cell": "cellulare", "num": "numero", "n": "numero", "nr": "numero", "imp": "importo", "cat": "categoria", "cod": "codice", "desc": "descrizione", "descr": "descrizione", "mail": "email",
             "cf": "codice fiscale", "dt": "data", "tot": "totale", "prov": "provincia", "ind": "indirizzo"}
_VUOTE = frozenset("il lo la i gli le l di del dello della dei degli delle d da dal in a al con per e ed riga righe quella quello dove c'e".split())


def _elenco(cose, quante: int = 30) -> str:
    cose = [str(c) for c in cose]
    return ", ".join(cose[:quante]) + (f" e altre {len(cose) - quante}" if len(cose) > quante else "")


def _radici(t: str) -> list[str]:
    """Le parole senza la fine e senza «di», «del»: «pagata» e «pagati» sono la stessa, «Importo €» e «importi» pure."""
    return [x[:-1] if len(x) > 4 and x[-1] in "aeiou" else x for w in _nudo(t).split() for x in _IN_BREVE.get(w, w).split() if x not in _VUOTE]


def _uno_e_tanti(x: str, y: str) -> bool:
    """«Nota» e «note», «voto» e «voti»; non «casa» e «caso»."""
    return len(x) == len(y) == 4 and x[:3] == y[:3] and {x[3], y[3]} in ({"a", "e"}, {"o", "i"}, {"e", "i"})


def _dice(detto: str, nome: str) -> bool:
    """In quel nome ci sono tutte le parole dette, anche accorciate («pagam», «quantit»)."""
    sue, parole = _radici(detto), [p for w in _nudo(nome).split() for p in _IN_BREVE.get(w, w).split()]
    corte = {w for w in _nudo(detto).split() if len(w) > 3 and w[-1] not in "aeiou"}
    return bool(sue) and all(a in _radici(nome) or a in corte and any(p.startswith(a) for p in parole) for a in sue)


_DI_TROPPO = frozenset(("colonn", "camp", "casell", "fogli", "tabell", "sched", "euro", "eur"))
_COL_NUMERO = frozenset(("telefon", "cellular", "fax", "ordin", "fattur", "document"))


def _dice_di_piu(detto: str, nome: str) -> bool:
    """«Colonna Stato», «prezzo in euro», «numero di telefono» sono «Stato», «Prezzo», «Telefono». «Data scadenza» invece non e' «Data», e «Quantita' arrivata» non e' «Quantita'»."""
    sue, tutte = _radici(nome), _radici(detto)
    return bool(sue) and set(sue) <= set(tutte) and all(x in _DI_TROPPO or x == "numer" and _COL_NUMERO.intersection(sue) or x == "indirizz" and "email" in sue for x in set(tutte) - set(sue))


def _battuto_male(detto: str, nome: str) -> bool:
    """«Telefno» e' «Telefono». Parola per parola, e con la stessa iniziale: «Carico» non e' «Scarico», «Turno 2» non e' «Turno 1»."""
    a, b = _nudo(detto).split(), _nudo(nome).split()
    if "".join(a) == "".join(b):   # «codicefiscale»
        return bool(a)
    return len(a) == len(b) and all(x == y or _radici(x) == _radici(y) != [] or _uno_e_tanti(x, y) or min(len(x), len(y)) > 4 and x.isalpha() and y.isalpha() and x[0] == y[0] and difflib.SequenceMatcher(None, x, y).ratio() > 0.84 for x, y in zip(a, b))


def _foglio_detto(libro: _Libro, detto: str) -> tuple[_Foglio, _Tabella | None]:
    """Il foglio col nome detto; o la tabella che si chiama cosi' (o che ha quel titolo sopra)."""
    liscio = cambia_parole._liscio(detto).strip()
    for prova in (lambda n: n.strip() == detto.strip(), lambda n: cambia_parole._liscio(n).strip() == liscio, lambda n: _nudo(n) == _nudo(detto), lambda n: _radici(n) == _radici(detto) != []):
        trovati = [f for f in libro.fogli if prova(f.nome)]
        if len(trovati) == 1:
            return trovati[0], None
    visti = [f for f in libro.fogli if not f.nascosto]
    tabelle = [(f, t) for f in visti for t in f.tabelle if t.titolo and _nudo(t.titolo) == _nudo(detto)]
    if len(tabelle) == 1:
        return tabelle[0]
    simili = [f for f in visti if _dice(detto, f.nome) or _dice_di_piu(detto, f.nome)]
    if len(simili) == 1:
        return simili[0], None
    raise Errore(f"il foglio «{detto}» non c'e'. I fogli sono: {_elenco(f.nome for f in visti)}")


_MESI_A_PAROLE = re.compile(r"(?<![a-z])(" + "|".join(sorted((n for n in _MESE if len(n) > 4 or n in ("mag", "may")), key=len, reverse=True)) + r")(?![a-z])")


_TIMBRO = re.compile(r"(?<![a-z])(?:aggiornat[oaie]|aggiornamento|stampat[oaie]|data (?:di )?stampa|stampa del|versione|revisione|rev|modificat[oaie]|ultima modifica|updated|printed|version|revised|stand vom|aktualisiert|gedruckt|mis a jour|imprime|actualizad[oa]|impres[oa]|atualizad[oa])(?![a-z])"
                     r"(?:[ .:]{0,3}(?:(?:al|il|del|in data|on|am|le|el)\b[ .:]{0,3}|:[ ]{0,3})[\n|]\s{0,3}|[ ]{0,3}\|\s{0,3})?(?:(?! [-–—] )(?:[^\n|,;]|,(?= ?20\d\d)))*")
_UNA_DATA = re.compile(r"(?<!\d)(?P<g>\d{1,2})[°.]? (?:di |de |of )?" + _MESI_A_PAROLE.pattern + r"(?: (?:del? )?20\d\d)?|(?<!\d)\d{1,2}[/.-]\d{1,2}[/.-]20\d\d(?!\d)|(?<!\d)20\d\d-\d\d-\d\d(?!\d)|(?<!\d)\d{1,2} [a-z]{3,4}\.? 20\d\d(?!\d)")
_DAL = re.compile(r"(?<!\d)(\d{1,2})[°.]? {0,2}(?:all?'?|a|-|–|—|/|to|bis|au|ao) {0,2}$")
_GRUPPO = re.compile(r"\b(?:gruppo|squadra|reparto|turno|settimana|sala|piano|sede|zona|ufficio|classe|sezione|team) (?:n[.°]? ?)?$")   # «Squadra 2 gennaio 2027»


def senza_altre_date(t: str) -> str:
    """Quello che c'e' scritto sopra a un foglio (gia' liscio, le caselle divise da «|» o a capo), senza le date che non dicono il suo mese: «Aggiornato al 28 dicembre 2026», «Roma, 28 dicembre»
    (1/1/2027: nel foglio di gennaio il 19 gennaio non si poteva scrivere). «Dal 1° al 31 gennaio» invece e' il suo mese, e «1 Gennaio», «2 Febbraio» sono fogli in fila."""
    fuori = []
    for x in re.split(r"([\n|])", _TIMBRO.sub(" ", t)):
        date = list(_UNA_DATA.finditer(x)) if len(x) > 5 else []
        if len(date) == 1:
            m = date[0]
            prima = x[max(0, m.start() - 20):m.start()]
            da = _DAL.search(prima)
            if not m["g"] or int(m["g"]) != _MESE[m[2]] and not (da and int(m["g"]) - int(da[1]) > 5) and not _GRUPPO.search(prima):
                x = x[:m.start()] + " " + x[m.end():]
        fuori.append(x)
    return "".join(fuori)


def _mese_del_foglio(t: _Tabella) -> int:
    """«Gennaio 2027» nel nome del foglio, o scritto sopra alla tabella: il suo mese. 0 = non si sa, o ce n'e' piu' d'uno."""
    f = t.foglio
    for testi in ([f.nome], [f.si_legge(r, c) for r in sorted(f.celle) if r < t.testa for c in f.celle[r]][:60]):
        if mesi := {_MESE[m[1]] for m in _MESI_A_PAROLE.finditer(senza_altre_date("\n".join(cambia_parole._liscio(" ".join(x[:200].split())) for x in testi)))}:
            return mesi.pop() if len(mesi) == 1 else 0
    return 0


def _il_giorno(t: _Tabella, detto: str) -> int:
    """«19», «19 gennaio», «martedi' 19», «19/01/2027»: la colonna di quel giorno, mai la diciannovesima. 0 = non parla di un giorno."""
    if any(c not in t.giorni and n.strip().lower() == detto.lower() for c, n in t.nomi.items()):
        return 0
    liscio = re.sub(r"(?:\.0|[t ]00:00(?::00)?(?:\.0+)?z?)$", "", " ".join(cambia_parole._liscio(detto).split()))
    liscio = re.sub(r"^(?:(?:il|la|colonna|col\.?|casella|giorno|giornata|del|di|data)\s)+", "", liscio)
    try:
        g = (q.year, q.month, q.day) if (q := _data_o_niente(liscio)) and re.search(r"[a-z/.-]", liscio) else None
    except ValueError:
        g = None
    giorno, mese, _anno_suo = (g[2], g[1], 0) if g else _giorno_di(liscio) or (0, 0, 0)
    if not giorno:
        return 0
    trovate = [c for c, (d, m, _a) in t.giorni.items() if d == giorno and (not mese or not m or m == mese)]
    suo = _mese_del_foglio(t) if mese and len({m for _d, m, _a in t.giorni.values()} | {0}) == 1 else 0
    if suo and suo != mese:
        raise Errore(f"nel foglio «{t.foglio.nome}» ci sono i giorni di {_MESI[suo - 1]}, non di {_MESI[mese - 1]}: se c'e' il foglio di quel mese, dillo in «foglio»")
    if len(trovate) > 1:
        raise Errore(f"di colonne col giorno {giorno} ce n'e' piu' d'una: {_elenco(f'{lettera(c)} «{t.nomi[c]}»' for c in trovate)}. Dimmi la lettera")
    if not trovate:
        raise Errore(f"il giorno «{detto}» non c'e'. Le colonne sono: {_elenco(_in_gruppo(t))}")
    return trovate[0]


def _in_gruppo(t: _Tabella) -> list[str]:
    """Le colonne con la loro lettera; i giorni, che sono tanti, tutti insieme: «C «1» … AG «31»»."""
    fuori, giorni = [], list(t.giorni)
    for c, n in t.nomi.items():
        if c in t.giorni:
            if c == giorni[0]:
                fuori.append(f"{lettera(c)} «{n[:30]}» … {lettera(giorni[-1])} «{t.nomi[giorni[-1]][:30]}» (un giorno per colonna: per il {t.giorni[giorni[len(giorni) // 2]][0]} scrivi «{t.nomi[giorni[len(giorni) // 2]]}», non la lettera)")
        else:
            fuori.append(f"{lettera(c)} «{n[:30]}»" if n and t.testa else lettera(c))
    return fuori


def _quale_colonna(t: _Tabella, detto) -> int:
    """La colonna col nome detto, anche scritto un po' diverso, o con la sua lettera."""
    detto = str(detto).strip()
    if not detto:
        raise Errore(f"manca quale colonna. Le colonne sono: {_elenco(t.colonne())}")
    nomi = {c: n for c, n in t.nomi.items() if n}
    senza_quadre = detto.strip("[]").strip() or detto
    if t.giorni and (c := _il_giorno(t, senza_quadre)):
        return c
    sue = _radici(senza_quadre)
    lettere = re.fullmatch(r"(?:colonna\s+)?([A-Za-z]{1,3})", senza_quadre, _I)
    prove = (lambda n: n.strip() == senza_quadre, lambda n: cambia_parole._liscio(n).strip() == cambia_parole._liscio(senza_quadre).strip(), lambda n: _nudo(n) != "" and _nudo(n) == _nudo(senza_quadre), None,
             lambda n: bool(sue) and _radici(n) == sue, lambda n: _dice(senza_quadre, n), lambda n: _dice_di_piu(senza_quadre, n), lambda n: _battuto_male(senza_quadre, n))
    for prova in prove:
        if prova is None:
            if lettere and t.c1 <= (c := conti.numero(lettere[1])) <= t.c2 and (lettere[1].isupper() or detto.lower().startswith("colonna") or not nomi):
                return c
            continue
        trovate = [c for c, n in nomi.items() if prova(n)]
        if len(trovate) == 1:
            return trovate[0]
        if trovate:
            raise Errore(f"di colonne «{detto}» ce n'e' piu' d'una: {_elenco(f'{lettera(c)} «{nomi[c]}»' for c in trovate)}. Dimmi la lettera")
    raise Errore(f"la colonna «{detto}» non c'e'. Le colonne sono: {_elenco(_in_gruppo(t) if t.giorni else (f'{lettera(c)} «{n}»' if n else lettera(c) for c, n in t.nomi.items()))}")


_UN_ORA = re.compile(r"(?<![\w:.,/-])([01]?\d|2[0-3]):([0-5]\d)(?![\d:/])")


class _Parole:
    """Le parole che stanno in una riga: «Rossi», «118», «Rossi 118», «Conad 25/12/2026»."""

    def __init__(self, detto):
        self.detto = " ".join((_generale(detto) if isinstance(detto, (int, float)) and not isinstance(detto, bool) else str(detto)).split())
        self.liscio = cambia_parole._liscio(self.detto)
        self.numeri, self.date, self.date_dette, self.ore = [], [], [], []
        resto = f" {self.liscio} "
        for m in list(re.finditer(r"(?<![\w/.-])(?:\d{1,4}[/.-]\d{1,2}[/.-]\d{2,4}|\d{1,2} (?:di )?[a-z]{3,9} \d{4}|\d{1,2} (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre))(?![\w/])", resto)):
            if g := _data_o_niente(m[0]):
                self.date.append(g)
                self.date_dette.append(_come_parola(" ".join(m[0].split())))
                resto = resto.replace(m[0], " ", 1)
        for m in list(_UN_ORA.finditer(resto)):   # «17:00»: in una colonna di ore vere e' un numero
            self.ore.append((int(m[1]) * 60 + int(m[2])) / 1440)
            resto = resto.replace(m[0], " ", 1)
        for m in list(re.finditer(r"(?<![\w.,/-])(?:€\s?)?-?\d{1,3}(?:\.\d{3})*(?:,\d{1,4})?(?:\s?(?:€|euro\b))?(?![\w,/]|\.\d)|(?<![\w.,/-])-?\d{1,12}(?:[.,]\d{1,4})?(?![\w,/]|\.\d)", resto)):
            if n := _numero_detto(m[0]):
                self.numeri.append((n[0], re.sub(r"[€\s]|euro", "", m[0])))
                resto = resto.replace(m[0], " ", 1)
        parole = re.findall(r"[^\s,;|«»\"]+", resto)
        self.parole = [w for w in parole if w not in _VUOTE and re.search(r"\w", w)] or ([] if self.numeri or self.date or self.ore else parole)
        self.intera = _come_parola(self.liscio)
        self.singole = [_come_parola(w) for w in self.parole]
        self._gia = {}

    def nel_testo(self, t: str) -> tuple[int, frozenset]:
        """Di un testo: 3 = e' proprio quello, 2 = lo contiene tutto, 0 = no; e quali delle parole ci sono."""
        if t not in self._gia:
            g = " ".join(cambia_parole._liscio(t).split())
            quali = {("p", i) for i, w in enumerate(self.singole) if w.search(g)} | {("n", i) for i, (_n, d) in enumerate(self.numeri) if _come_parola(d).search(g)}
            if self.ore:
                scritte = [(int(m[1]) * 60 + int(m[2])) / 1440 for m in _UN_ORA.finditer(g)]
                quali |= {("o", i) for i, o in enumerate(self.ore) if o in scritte}
            if self.date:   # «sabato 9 gennaio» scritto come testo, e la data vera
                quali |= {("d", i) for i, x in enumerate(self.date_dette) if x.search(g)}
                if g2 := _data_o_niente(t):
                    quali |= {("d", i) for i, x in enumerate(self.date) if x == g2}
            self._gia[t] = (3 if g == self.liscio else 2 if self.intera.search(g) else 0), frozenset(quali)
        return self._gia[t]

    def nella_riga(self, f: _Foglio, cc: dict[int, tuple], c1: int, c2: int) -> tuple[int, int]:
        """Quanto quella riga e' quella detta: 3 = una casella e' proprio quello, 2 = una casella lo contiene, 1 = le parole ci sono tutte, in caselle diverse; e in che colonna."""
        voto, dove, viste = 0, 0, set()
        for c, k in cc.items():
            if not c1 <= c <= c2 or k[2] is None:
                continue
            if k[1] in ("s", "str", "inlineStr"):
                v, quali = self.nel_testo(f.leggi_valore(k))
                viste |= quali
            elif k[1] == "n" and (self.numeri or self.date or self.ore):
                n, v = f.leggi_valore(k), 0
                uguali = {("n", i) for i, (x, _d) in enumerate(self.numeri) if abs(x - n) < 1e-9}
                if self.ore and n % 1 and _genere(f.libro.stili.codice(k[0])) in ("ora", "data e ora", "durata"):
                    uguali |= {("o", i) for i, o in enumerate(self.ore) if abs(n % 1 - o) < 1e-5}
                uguali |= {("d", i) for i, x in enumerate(self.date) if math.floor(n) == conti.in_numero(x, f.libro.dal_1904)}
                v = 3 if uguali and len(self.numeri) + len(self.date) + len(self.ore) + len(self.parole) == 1 else 0
                viste |= uguali
            else:
                continue
            if v > voto:
                voto, dove = v, c
        tutte = len(self.numeri) + len(self.date) + len(self.ore) + len(self.parole)
        return (voto, dove) if voto else (1 if tutte and len(viste) == tutte else 0, 0)


def _come_parola(w: str) -> re.Pattern:
    """Quella parola intera: «rossi» non e' quella di «rossini»."""
    return re.compile((r"(?<![^\W_])" if w[:1].isalnum() else "") + re.escape(w) + (r"(?![^\W_])" if w[-1:].isalnum() else ""))


_NEGATA = re.compile(r"(?<!\w)(?:non|senza|mai|no|niente|nessun[oa]?)\s+(?:[^\W\d_]{1,20}\s+){0,2}$")


def _al_contrario(testo: str, parola: re.Pattern) -> bool:
    """«Non pagato», «non ancora pagato»: la parola c'e', ma dice il contrario."""
    dove = [m.start() for m in parola.finditer(testo)]
    return bool(dove) and all(_NEGATA.search(testo[max(0, i - 60):i]) for i in dove)


class _Indice:
    """Di ogni riga il testo, le parole e i numeri; e di ogni parola le righe che ce l'hanno. Con cento nomi da cercare, il foglio non si rilegge cento volte."""

    def __init__(self, t: _Tabella):
        f, gia, self.righe, self.di_parola, self.di_numero = t.foglio, {}, {}, collections.defaultdict(set), collections.defaultdict(set)
        for r in t.dati:
            sue = [k for c, k in f.celle.get(r, {}).items() if t.c1 <= c <= t.c2 and k[2] is not None]
            testi = []
            for k in sue:
                if k[1] in ("s", "str", "inlineStr"):
                    if k[1:3] not in gia:
                        gia[k[1:3]] = " ".join(cambia_parole._liscio(f.leggi_valore(k)).split())
                    testi.append(gia[k[1:3]])
            testo = "\n".join(testi)
            self.righe[r] = testo, frozenset(re.findall(r"[^\W_]+", testo)), frozenset(f.leggi_valore(k) for k in sue if k[1] == "n")
            for w in self.righe[r][1]:
                self.di_parola[w].add(r)
            for n in self.righe[r][2]:
                self.di_numero[round(n, 6)].add(r)

    def da_guardare(self, p: _Parole) -> list[int]:
        """Le righe dove quelle parole ci sono tutte: solo li' vale la pena di guardare come."""
        nessuna = frozenset()
        intere = [self.di_parola.get(w, nessuna) for w in p.parole if w.isalnum()] + [self.di_parola.get(d, nessuna) | self.di_numero.get(round(n, 6), nessuna) for n, d in p.numeri if d.isalnum()]
        poche = min(intere, key=len, default=None)
        return [r for r in sorted(self.righe if poche is None else poche.intersection(*intere)) if _puo_dirlo(p, self.righe[r])]


def _puo_dirlo(p: _Parole, riga: tuple[str, frozenset, frozenset]) -> bool:
    testo, parole, numeri = riga
    c_e = lambda w: w in parole if w.isalnum() else w in testo  # noqa: E731
    return all(map(c_e, p.parole)) and all(c_e(d) or any(abs(x - n) < 1e-9 for x in numeri) for n, d in p.numeri)


# «Taglio e piega», «Spray per la piega»: un'altra voce, non quella che si chiama «Piega» e basta
_COMPOSTA = re.compile(r"(?<!\w)(?:e|ed|con|per|di|del|dello|della|al|alla|senza|and|with|for|of|und|mit|fur|et|avec|pour|y|con|para|com)(?!\w)|[+&]")


def _votate(t: _Tabella, p: _Parole, indice: _Indice | None = None) -> tuple[list[int], list[tuple[int, int]]]:
    """(le righe dei dati che dicono quelle parole, le caselle che dicono il contrario)."""
    f, voti = t.foglio, {}
    for r in t.dati if indice is None else indice.da_guardare(p):
        if cc := f.celle.get(r):
            v = p.nella_riga(f, cc, t.c1, t.c2)
            if v[0]:
                voti.setdefault(v[0], []).append((r, v[1]))
    contrarie = {(r, c) for r, c in voti.get(2, ()) if _al_contrario(" ".join(cambia_parole._liscio(f.si_legge(r, c)).split()), p.intera)}   # «pagato» non e' «non pagato»
    voti[2] = [q for q in voti.get(2, ()) if q not in contrarie]
    alto = max((v for v, qui in voti.items() if qui), default=0)
    righe = [r for r, _c in voti.get(alto, ())]
    if alto == 3 and len(p.parole) == 1 and not p.numeri and not p.date and not p.ore:   # «Rossi», e nella stessa colonna c'e' anche «Rossi Mario»: quale dei due? Con «tutte», tutti e due
        sue = {c for _r, c in voti[3]}
        righe += [r for r, c in voti[2] if c in sue and not _COMPOSTA.search(cambia_parole._liscio(f.si_legge(r, c)))]   # «Taglio e piega» non e' «Piega»
    return sorted(righe), sorted(contrarie)


_RIGA_N = re.compile(r"(?:la\s)?(?:riga|row|r\.)\s?(?:n\.?\s?|numero\s)?(\d{1,7})", _I)


def _righe_dette(t: _Tabella, quale, tutte: bool, solo_dati: bool, indice: _Indice | None = None) -> list[int]:
    """I numeri delle righe di cui si parla. Se non c'e', o sono piu' d'una e non si e' detto «tutte», Errore con quello che serve per dirlo meglio."""
    if isinstance(quale, (list, tuple, set)):
        if not quale:
            raise Errore("manca quale riga")
        indice = _Indice(t) if len(quale) > 4 else None
        return sorted({r for q in quale for r in _righe_dette(t, q, tutte, solo_dati, indice)})
    f, detto = t.foglio, " ".join(str(quale if quale is not None else "").split())
    if not detto:
        raise Errore(f"manca quale riga: le parole che ci sono scritte, o il suo numero (i dati vanno dalla {t.prima} alla {t.ultima})")
    if m := _RIGA_N.fullmatch(detto):
        return [_riga_vera(t, int(m[1]))]
    p = _Parole(quale)
    righe, contrarie = _votate(t, p, indice)
    if (not righe or _RIGA_DENTRO.search(detto) and not any(p.nella_riga(f, f.celle.get(r, {}), t.c1, t.c2)[0] > 1 for r in righe)) and (a_pezzi := _a_pezzi(t, detto)):
        righe = a_pezzi
    if len(righe) > 1 and not tutte:
        _quale_di_queste(t, detto, righe)
    if righe:
        return righe
    if contrarie:
        r, c = contrarie[0]
        raise Errore(f"«{detto}» c'e' solo dove si dice il contrario: «{f.si_legge(r, c)[:80]}» ({'riga ' if len(contrarie) == 1 else 'righe '}{_elenco((str(q) for q, _c in contrarie), 10)}). Se vuoi quelle, dimmi tutte le parole, o i numeri delle righe")
    dati = set(t.dati)
    altre = [r for r, cc in f.celle.items() if r not in dati and p.nella_riga(f, cc, 1, COLONNE)[0]]
    if altre and not solo_dati and len(altre) == 1:
        return altre
    if re.fullmatch(r"\d{1,7}", detto) and (t.prima <= int(detto) <= t.fine or not solo_dati and int(detto) in f.celle):
        return [int(detto)]
    if altre:
        r = altre[0]
        che = "quella dei nomi delle colonne" if r == t.testa else "quella dei totali" if r in t.totali else "fuori dai dati"
        raise Errore(f"«{detto}» c'e' solo nella riga {r}, che e' {che} ({t.in_parole(r)[:160]}): se e' proprio quella, dimmi «riga {r}»")
    raise Errore(f"nessuna riga dice «{detto}». " + _somigliano(t, p) + f"Le colonne sono: {_elenco(t.colonne())}. I dati vanno dalla riga {t.prima} alla {t.ultima}")


# «Marco Grassi riga 7», «Giocatore: Marco Grassi», «sabato 9 gennaio | 17:00 | Campo: 2 | Giocatore: Marco Grassi»: cosi' l'AI ripete la riga che ha letto nell'elenco, e «nessuna riga dice…» le e' costato venti giri (25/12/2026).
_RIGA_DENTRO = re.compile(r"(?:^|(?<=[\s,;:(\[|.-]))(?:(?:alla|nella|della|dalla|in|at|on)\s)?(?:la\s)?(?:riga|row)\s?(?:n\.?\s?|numero\s|number\s)?(\d{1,7})(?![\w/]|[.,:]\d)", _I)
_NOME_E_VALORE = re.compile(r"([^\W\d_][^:=|]{0,59}?)\s?(?::(?=\s|[^\d\s])|=)\s{0,3}(.*)", re.S)


def _i_pezzi(detto: str) -> tuple[int, list[str]]:
    """(il numero di riga detto, 0 se non c'e'; gli altri pezzi, uno per casella)."""
    numeri = list(_RIGA_DENTRO.finditer(detto))
    if len(numeri) != 1:
        n, resto = 0, detto
    else:
        n, resto = int(numeri[0][1]), detto[:numeri[0].start()] + " " + detto[numeri[0].end():]
    pezzi = [x.strip(" .…,:;()[]-–") for x in re.split(r"\s?\|\s?|\s?;\s|,\s(?=[^\W\d_][^,:=|]{0,40}[:=])", resto)]
    return n, [x for x in pezzi if x]


def _a_pezzi(t: _Tabella, detto: str) -> list[int]:
    """Le righe dette col numero e le parole insieme, coi nomi delle colonne, o copiate dall'elenco. [] = non e' scritto cosi', o non c'e'. Se il numero e le parole non vanno d'accordo, Errore."""
    f, (n, pezzi) = t.foglio, _i_pezzi(detto)
    nomi = sorted(((_nudo(x), c) for c, x in t.nomi.items() if _nudo(x)), key=lambda q: -len(q[0]))
    voci: list[tuple[int, str]] = []
    for x in pezzi:
        c, v = 0, x
        if m := _NOME_E_VALORE.fullmatch(x):
            try:
                c, v = _quale_colonna(t, m[1]), m[2].strip()
            except Errore:
                c = 0
        elif sua := next((c for nome, c in nomi if _nudo(x).startswith(nome + " ") and len(_nudo(x)) > len(nome) + 1), 0):   # «Giocatore Marco Grassi»
            quante = len(_nudo(t.nomi[sua]).split())
            c, v = sua, " ".join(x.split()[quante:])
        if v:
            voci.append((c, v))
    if not n and (not voci or len(voci) < 2 and not voci[0][0]):
        return []
    cercate = [(c, _Parole(v), " ".join(cambia_parole._liscio(v).split())) for c, v in voci]

    def dice(r: int) -> bool:
        cc = f.celle.get(r, {})
        return all(p.nella_riga(f, cc, c or t.c1, c or t.c2)[0] or any(" ".join(cambia_parole._liscio(f.si_legge(r, q)).split()) == liscio for q in ([c] if c else [q for q in cc if t.c1 <= q <= t.c2])) for c, p, liscio in cercate)
    if n and dice(_riga_vera(t, n)):
        return [n]
    trovate = [r for r in t.dati if dice(r)] if voci else []
    if n:
        parole = " | ".join(v for _c, v in voci)[:120]
        dove = f"«{parole}» sta {'alla riga' if len(trovate) == 1 else 'nelle righe'} {_elenco(map(str, trovate), 8)}" if trovate else f"e nessun'altra riga dice «{parole}»"
        raise Errore(f"la riga {n} non dice «{parole}»: dice «{t.in_parole(n)[:200]}», {dove}. Dimmi solo il numero giusto: «riga {trovate[0] if len(trovate) == 1 else n}»")
    return trovate


def _quale_di_queste(t: _Tabella, detto: str, righe: list[int]) -> None:
    raise Errore(f"«{detto}» c'e' in {len(righe)} righe: " + "; ".join(f"riga {r}: {t.in_parole(r)[:160]}" for r in sorted(righe)[:_ELENCO]) + (f"; e altre {len(righe) - _ELENCO}" if len(righe) > _ELENCO else "")
                 + ". Dimmi quale col numero («riga 7») o con piu' parole, oppure tutte=true se le vuoi tutte")


_NEGAZIONI = frozenset(("non", "senz", "mai", "no"))
_SI, _NO = frozenset("si s x v yes y ok vero true 1 ✓ ✔ ☑".split()), frozenset("no n falso false 0 - – ✗ ✘ ☐".split())


class _Tranne:
    """«Tranne quelle senza glutine»: le righe da lasciare fuori. Basta che una casella qualunque lo dica, anche in mezzo ad altre parole («Torta di carote (senza glutine)»), al singolare o al plurale; «riga 7» e' la riga 7."""

    def __init__(self, t: _Tabella, detto):
        self.t, self.righe, self.frasi, self.numeri, self._gia, self._caselle, self._mute = t, {}, {}, {}, {}, {}, {}
        self.segni, self.mesi, self.contrarie = {}, {}, {}
        for voce in detto if isinstance(detto, (list, tuple, set)) else [detto]:
            scritta = " ".join((_generale(voce) if isinstance(voce, (int, float)) and not isinstance(voce, bool) else str("" if voce is None else voce)).split())
            if m := _RIGA_N.fullmatch(scritta):
                self.righe[int(m[1])] = scritta
                continue
            if m := re.fullmatch(rf"(?:quell[ei] )?(?:(?:di|del mese di) )?({'|'.join(_MESI)})(?: (\d{{4}}))?", cambia_parole._liscio(scritta)):
                self.mesi[_MESI.index(m[1]) + 1, int(m[2] or 0)] = scritta
            if radici := self.radici(re.sub(r"^(?:(?:tutt[ei]|quell[aeio]|le|la|il|lo|i|gli) )+(?=\S)", "", cambia_parole._liscio(scritta))):
                self.frasi[radici] = scritta
            elif scritta:
                self.segni[scritta] = scritta   # un asterisco, una fogliolina accanto al nome
            if g := _data_o_niente(scritta):
                self.numeri[conti.in_numero(g, t.foglio.libro.dal_1904)] = scritta
            elif n := _numero_detto(scritta):
                self.numeri[n[0]] = scritta
        self.voci = list(dict.fromkeys((*self.righe.values(), *self.frasi.values(), *self.numeri.values(), *self.segni.values())))
        self.lunghe, self.cifre = sorted({len(q) for q in self.frasi}), bool(self.numeri) or any(any(x.isdigit() for x in w) for q in self.frasi for w in q)
        if len(self.voci) > 1000 or self.lunghe and self.lunghe[-1] > 40:
            raise Errore("«tranne» e' troppo lungo: bastano le parole che stanno in quelle righe, o i loro numeri")
        self.da_colonna = {}
        for c, nome in t.nomi.items():
            self._si_o_no(c, self.radici(nome))

    def radici(self, testo: str) -> tuple[str, ...]:
        """Le parole senza la fine: «vegana», «vegane» e «Vegano» sono la stessa."""
        if testo not in self._gia:
            self._gia[testo] = tuple(w[:-1] if len(w) > 4 and w[-1] in "aeiou" else w for w in _nudo(testo).split())
        return self._gia[testo]

    def _si_o_no(self, c: int, nome: tuple[str, ...]) -> None:
        """Una colonna «Senza glutine» coi si' e i no: quella riga lo dice se c'e' scritto si'. In una colonna «Glutine», se c'e' scritto no."""
        ha, f = lambda q: any(nome[i:i + len(q)] == q for i in range(len(nome) - len(q) + 1)), self.t.foglio
        dette = [(voce, _SI) for q, voce in self.frasi.items() if ha(q)] + [(voce, _NO) for q, voce in self.frasi.items() if q[0] in ("senz", "non", "no") and q[1:] and not ha(q) and "senz" not in nome and ha(q[1:])]
        if not dette:
            return
        scritte = {r: t for r in self.t.dati if (t := cambia_parole._liscio(f.si_legge(r, c)).strip())}
        strane = {r: t for r, t in scritte.items() if t not in _SI and t not in _NO}
        if not scritte or len(strane) * 2 > len(scritte):
            return   # una colonna di nomi, di prezzi: non risponde si' o no
        if strane:
            r, t = next(iter(strane.items()))
            raise Errore(f"nella colonna {lettera(c)} «{self.t.nomi[c]}» non c'e' solo si' o no (riga {r}: «{t[:60]}»): dimmi coi numeri quali righe lasciare fuori")
        for voce, quali in dette:
            for r, t in scritte.items():
                if t in quali:
                    self.da_colonna.setdefault(r, set()).add(voce)

    def dette(self, r: int) -> set[str]:
        """Quali delle parole dice quella riga. Nome e cognome possono stare in due caselle, ma allora ognuno ha la sua."""
        t, trovate, intere = self.t, {self.righe[r]} if r in self.righe else set(), set()
        trovate |= self.da_colonna.get(r, set())
        for c, k in t.foglio.celle.get(r, {}).items():
            if not t.c1 <= c <= t.c2 or k[2] is None or k[1] == "n" and self._muta(k[0]):
                continue
            come = k[:3]
            if come not in self._caselle:
                self._caselle[come] = self._casella(k)
            voci, radici, contrarie = self._caselle[come]
            trovate |= voci
            for voce in contrarie:
                self.contrarie.setdefault(voce, {})[r] = c
            intere.add(radici)
        return trovate | {voce for q, voce in self.frasi.items() if len(q) > 1 and voce not in trovate and all((w,) in intere for w in q)}

    def _muta(self, stile: int) -> bool:
        """Se fra le parole non c'e' nessuna cifra, i numeri non le dicono: a meno che non sia il loro formato a scriverne («12 pezzi», «25 dicembre»)."""
        if stile not in self._mute:
            self._mute[stile] = not self.cifre and not self.mesi and not re.search(r'mmm|ddd|"[^"]*[^\W\d_][^"]*"|\\[^\W\d_]', self.t.foglio.libro.stili.codice(stile), _I)
        return self._mute[stile]

    def _casella(self, k: tuple) -> tuple[frozenset, tuple[str, ...], frozenset]:
        """Che cosa dice una casella; le sue parole; e che cosa dice al contrario («non pagato»)."""
        f = self.t.foglio
        v, codice = f.leggi_valore(k), f.libro.stili.codice(k[0])
        voci = {self.numeri[n] for n in ({v, math.floor(v)} if _genere(codice) in ("data", "data e ora") else {v}) if n in self.numeri} if type(v) in (int, float) else set()
        radici = self.radici(v if type(v) is str else _come_si_legge(v, codice, f.libro.dal_1904))
        numero, contrarie = type(v) in (int, float), set()
        data = numero and _genere(codice) in ("data", "data e ora")
        if data and self.mesi and (g := conti.in_data(v, f.libro.dal_1904)):
            voci |= {self.mesi[q] for q in ((g.month, 0), (g.month, g.year)) if q in self.mesi}
        for n in self.lunghe:
            for i in range(len(radici) - n + 1):
                if (q := radici[i:i + n]) in self.frasi and not (numero and not data and "".join(q).isdigit()):   # «10» non e' in «10,50 €»
                    (contrarie if q[0] not in _NEGAZIONI and _NEGAZIONI.intersection(radici[max(0, i - 3):i]) else voci).add(self.frasi[q])
        if type(v) is str:
            voci |= {s for s in self.segni if s in v}
        return frozenset(voci | contrarie), radici, frozenset(contrarie - voci)


def _righe_scelte(L: _Lavoro, t: _Tabella, solo_dati: bool) -> list[int]:
    """Le righe di «quale», senza quelle di «tranne». Con tutte=true e senza «quale» sono tutte le righe dei dati."""
    a, f = L.a, t.foglio
    quale, tutte, tranne = a.get("quale"), bool(a.get("tutte")), a.get("tranne")
    if tranne in (None, "", []) or not (via := _Tranne(t, tranne)).voci:   # [""] e' come niente
        return _righe_dette(t, quale, tutte, solo_dati)
    dati = [r for r in t.dati if r <= t.ultima and any(f.piena(k) for c, k in f.celle.get(r, {}).items() if t.c1 <= c <= t.c2)]
    if quale in (None, "", []) and not tutte:
        raise Errore("«tranne» va con «quale», o con tutte=true se vuoi tutte le righe meno quelle")
    righe = dati if quale in (None, "", []) else _righe_dette(t, quale, True, solo_dati)
    guardate = sorted({*righe, *(r for r in f.celle if (t.testa or t.prima - 1) < r <= t.fine and r not in t.totali)})   # anche i titoli in mezzo, che non sono righe di dati
    dette = {r: qui for r in guardate if (qui := via.dette(r))}
    if (not dette or not any(set(qui) - set(via.righe.values()) for qui in dette.values())) and isinstance(tranne, str) and re.search(r"[,;|]", tranne):   # «senza glutine, vegane»: sono due cose
        via = _Tranne(t, [p for p in re.split(r"\s*[,;|]\s*", tranne) if p])
        dette = {r: qui for r in guardate if (qui := via.dette(r))}
    for voce, dove in via.contrarie.items():   # «pagato» e «non pagato»: quali?
        contrarie, dritte = [r for r in righe if r in dove], [r for r in righe if r not in dove and voce in dette.get(r, ())]
        if contrarie and dritte:
            r = contrarie[0]
            raise Errore(f"«{voce}» lo dicono le righe {_elenco((str(q) for q in dritte), 40)}, ma c'e' anche «{f.si_legge(r, dove[r])[:80]}» (righe {_elenco((str(q) for q in contrarie), 40)}): dimmi coi numeri quali lasciare fuori, tranne=[\"riga {dritte[0]}\"]")
    trovate = set().union(*dette.values())
    mai = [v for v in via.voci if v not in trovate]
    if not trovate:
        nel_nome = next((f"«{n}» e' il nome della colonna {lettera(c)}, non quello che dicono le righe" for c, n in t.nomi.items() if via.radici(n) in via.frasi), "")
        raise Errore(f"nessuna riga dice {_elenco((f'«{v}»' for v in mai), 6)}, e non so quali lasciare fuori. {nel_nome + '. ' if nel_nome else ''}{_somigliano(t, _Parole(mai[0]))}Dimmi le parole che ci sono scritte, o i numeri delle righe: tranne=[\"riga {dati[0] if dati else t.prima}\"]. Se vanno bene tutte, togli «tranne»")
    restano, fuori = [r for r in righe if r not in dette], [r for r in righe if r in dette]
    _non_e_un_titolo(t, {r for r in dette if r not in via.righe}, restano)
    if not restano:
        raise Errore(f"con «tranne» non resta nessuna riga: {'tutte dicono' if len(righe) > 1 else 'quella dice'} {_elenco((f'«{v}»' for v in sorted(trovate)), 6)} (" + "; ".join(f"riga {r}: {t.in_parole(r)[:160]}" for r in fuori[:4]) + ")")
    if len(restano) > 1 and not tutte:
        _quale_di_queste(t, " ".join(str(quale).split())[:200], restano)
    L.lasciate = {"quante": len(fuori), "righe": fuori, "quali": [t.in_parole(r) for r in fuori[:_ELENCO]], "non_trovate": mai}
    return restano


def _non_e_un_titolo(t: _Tabella, dette, restano: list[int]) -> None:
    """In un listino a parti, «Torte senza glutine» e' il titolo, e le torte sotto non lo dicono: lasciando fuori solo il titolo cambierebbero proprio loro."""
    f, restano = t.foglio, set(restano)

    def titolo(r: int) -> bool:
        piene = [(c, k) for c, k in f.celle[r].items() if t.c1 <= c <= t.c2 and f.piena(k)]
        return len(piene) == 1 < t.c2 - t.c1 + 1 or any(t.nomi.get(c) and k[1] in ("s", "str", "inlineStr") and _nudo(f.leggi_valore(k)) == _nudo(t.nomi[c]) for c, k in piene)   # o i nomi delle colonne, ripetuti
    capo, sotto, parti = 0, [], []
    for r in sorted(r for r in f.celle if (t.testa or t.prima - 1) < r <= t.fine and r not in t.totali):
        if titolo(r):
            capo, sotto = r if r in dette else 0, []
            if capo:
                parti.append((capo, sotto))
        elif capo:
            sotto.append(r)
    for r, sotto in parti:
        if restano.intersection(sotto) or not sotto and any(q > r for q in restano):
            c = next(c for c, k in f.celle[r].items() if t.c1 <= c <= t.c2 and f.piena(k))
            raise Errore(f"«{f.si_legge(r, c)[:80]}» (riga {r}) sembra il titolo delle righe sotto" + (f", dalla {sotto[0]} alla {sotto[-1]}" if sotto else "") + ", che da sole non lo dicono. Dimmi coi numeri quali lasciare fuori"
                         + (f": tranne=[{_elenco((chr(34) + f'riga {q}' + chr(34) for q in (r, *sotto)), 60)}]" if sotto else ""))


def _riga_vera(t: _Tabella, r: int) -> int:
    if not 0 < r <= RIGHE or r not in t.foglio.celle and not t.prima <= r <= t.fine:
        raise Errore(f"la riga {r} e' vuota: i dati vanno dalla riga {t.prima} alla {t.ultima}")
    return r


def _somigliano(t: _Tabella, p: _Parole) -> str:
    """Le righe che piu' ci somigliano: chi ha sbagliato una parola la seconda volta la scrive giusta."""
    voti = []
    for r in t.dati[:5000]:
        cc = t.foglio.celle.get(r, {})
        parole = {w for c in range(t.c1, t.c2 + 1) if (k := cc.get(c)) and k[1] in ("s", "str", "inlineStr") and k[2] for w in _nudo(t.foglio.leggi_valore(k)).split()}
        n = sum(1 for w in p.parole if w in parole or len(w) > 3 and difflib.get_close_matches(w, parole, 1, 0.75))
        if not n and p.numeri:
            n = any(str(d) in t.foglio.si_legge(r, c) for _x, d in p.numeri for c in cc if len(d) > 2)
        if n:
            voti.append((-int(n), r))
    return "Somigliano: " + "; ".join(f"riga {r}: {t.in_parole(r)[:160]}" for _n, r in sorted(voti)[:4]) + ". " if voti else ""


def _indizi(a: dict) -> tuple[list[str], list]:
    """(i nomi di colonna detti, le parole dette): servono a capire di che foglio e di che tabella si parla."""
    nomi = [a["colonna"]] if a.get("colonna") else []
    righe = a.get("righe")
    for r in [righe] if isinstance(righe, dict) else righe if isinstance(righe, (list, tuple)) else ():
        if isinstance(r, dict):
            nomi += [n for n in r if n != "quale"]
            if a.get("che") != "compila":
                break
    for v in (a.get("valore"), a.get("valori")):
        if isinstance(v, str) and v.startswith("="):
            nomi += [n.strip("@") for n in re.findall(r"\[(@?[^\[\]]{1,60})\]", v)] or re.findall(r"(?<![\w.!:$])[^\W\d_]{3,40}(?![\w.!:$(])", re.sub(r'"[^"]*+"|\'[^\']*+\'', " ", v[:8000]))
    quale = a.get("quale")
    if a.get("che") == "compila":
        quale = [next(iter(r.values())) if "quale" not in r else r["quale"] for r in (righe if isinstance(righe, (list, tuple)) else [righe]) if isinstance(r, dict) and r][:5]
    parole = [] if quale in (None, "") else [q for q in quale if q not in (None, "")] if isinstance(quale, (list, tuple)) else [quale]
    tranne = a.get("tranne") if not parole else None
    parole += [] if tranne in (None, "") else list(tranne) if isinstance(tranne, (list, tuple, set)) else [tranne]
    dette = []
    for q in parole:   # «Marco Grassi riga 7», «Giocatore: Marco Grassi»: conta Marco Grassi
        pezzi = _i_pezzi(q)[1] if isinstance(q, str) and (_RIGA_DENTRO.search(q) or "|" in q or _NOME_E_VALORE.fullmatch(q)) else [q]
        dette += [m[2].strip() if isinstance(x, str) and (m := _NOME_E_VALORE.fullmatch(x)) and m[2].strip() else x for x in pezzi]
    return [str(n) for n in dict.fromkeys(nomi)], dette


def _va_bene(t: _Tabella, nomi: list[str], parole: list) -> float:
    """Quanto quella tabella c'entra con quello che e' stato detto: 0 = niente, 1 = tutto."""
    voti = []
    for n in nomi:
        try:
            c = _quale_colonna(t, n)
            voti.append(1 if t.nomi.get(c) else 0.3)
        except Errore:
            voti.append(0)
    for q in parole:
        p = _Parole(q)
        voti.append(1 if any(p.nella_riga(t.foglio, t.foglio.celle.get(r, {}), t.c1, t.c2)[0] for r in (*t.dati, *t.totali, t.testa) if r) else 0)   # anche i totali: «Totale» in due fogli non si sa quale sia
    return sum(voti) / len(voti) if voti else 0


def _come_la_dice(t: _Tabella, q) -> int:
    """3 = c'e' una casella che dice proprio quello, 2 = una che lo dice insieme ad altro («Rossi Mario»), 1 = solo dentro al nome di un'altra cosa («Spray per la piega»), 0 = non c'e'."""
    p, f, meglio = _Parole(q), t.foglio, 0
    for r in t.dati:
        v, c = p.nella_riga(f, f.celle.get(r, {}), t.c1, t.c2)
        meglio = max(meglio, 3 if v == 3 else 0 if not v else 1 if _COMPOSTA.search(cambia_parole._liscio(f.si_legge(r, c))) else 2)
    return meglio


def _scegli(libro: _Libro, a: dict) -> tuple[_Foglio, _Tabella | None]:
    """Il foglio e la tabella giusti. «» = quello solo; se no quello che ha la colonna o le parole dette; se no il primo che si vede."""
    detto = " ".join(str(a.get("foglio") or "").split())
    nomi, parole = _indizi(a)
    if detto:
        f, t = _foglio_detto(libro, detto)
        return f, t or _tabella_giusta(f, nomi, parole, a)
    visti = [f for f in libro.fogli if not f.nascosto] or libro.fogli[:1]
    if len(visti) > 1 and a.get("casella") and "!" in str(a["casella"]):
        return _scegli(libro, {**a, "foglio": str(a["casella"]).rpartition("!")[0].strip("'")})
    if len(visti) > 1 and (nomi or parole):
        voti = [(max((_va_bene(t, nomi, parole) for t in f.tabelle), default=0), f) for f in visti]
        alto = max(v for v, _f in voti)
        migliori = [f for v, f in voti if v == alto and v > 0]
        if len(migliori) > 1 and parole:   # «Piega» e' una riga di «Servizi»; in «Prodotti» c'e' solo «Spray per la piega»
            come = [min(max((_come_la_dice(t, q) for t in f.tabelle), default=0) for q in parole) for f in migliori]
            if sorted(come)[-2] < 2 and max(come) == 3:
                migliori = [f for f, v in zip(migliori, come) if v == 3]
        if len(migliori) > 1:
            raise Errore(f"va bene per piu' fogli ({_elenco(f.nome for f in migliori)}): dimmi in quale, con «foglio»")
        visti = migliori or visti
    f = visti[0] if nomi or parole or a.get("casella") else next((f for f in visti if f.tabelle), visti[0])
    return f, _tabella_giusta(f, nomi, parole, a)


def _tabella_giusta(f: _Foglio, nomi: list[str], parole: list, a: dict) -> _Tabella | None:
    tabelle = f.tabelle
    if nomi and max((_va_bene(t, nomi, []) for t in tabelle), default=0) < 1:   # i nomi detti sono in una riga che non sembrava quella dei nomi
        for r in list(f.celle)[:200]:
            scritti = {cambia_parole._liscio(f.si_legge(r, c)).strip() for c, k in f.celle[r].items() if k[1] in ("s", "str", "inlineStr")}
            if len(scritti) > 1 and all(cambia_parole._liscio(n).strip() in scritti for n in nomi):
                forzate = _tabelle(f, r)
                if max((_va_bene(t, nomi, []) for t in forzate), default=0) == 1:
                    f._tabelle = tabelle = forzate
                    break
    if len(tabelle) < 2:
        return tabelle[0] if tabelle else None
    voti = [(_va_bene(t, nomi, parole) if nomi or parole else 0, t) for t in tabelle]
    alto = max(v for v, _t in voti)
    migliori = [t for v, t in voti if v == alto]
    if len(migliori) > 1 and a.get("che") == "aggiungi" and not nomi and (quanti := {len(r) for r in a.get("righe") or () if isinstance(r, (list, tuple))}):
        migliori = [t for t in migliori if quanti <= {len(t.nomi), len(_da_riempire(t))}] or migliori
    grandi = sorted(migliori, key=lambda t: -(len(t.dati) * (t.c2 - t.c1 + 1) + 3 * bool(t.testa)))
    grandi = grandi[:1] + [t for t in grandi[1:] if t.testa or not grandi[0].testa]   # due conti scritti sotto, senza nomi in cima, non sono un'altra tabella
    if len(grandi) > 1 and not a.get("casella") and len(grandi[1].dati) * (grandi[1].c2 - grandi[1].c1 + 1) * 4 > len(grandi[0].dati) * (grandi[0].c2 - grandi[0].c1 + 1) and (alto > 0 or a.get("che") != "scrivi" or parole):
        raise Errore(f"nel foglio «{f.nome}» ci sono {len(grandi)} tabelle: " + "; ".join(f"«{t.titolo}» " * bool(t.titolo) + f"alla riga {t.testa or t.prima}, colonne {_elenco((f'{lettera(c)} «{n}»' if n else lettera(c) for c, n in t.nomi.items()), 8)}" for t in grandi[:6])
                     + ". Dimmi quale: con «foglio» uguale al suo titolo, coi nomi che ha solo lei, con la lettera della colonna o col numero della riga")
    return grandi[0]


def _da_riempire(t: _Tabella) -> list[int]:
    """Le colonne che si scrivono a mano: non quelle che si calcolano da sole, ne' quelle unite alla colonna prima."""
    f, coperte = t.foglio.celle.get(t.ultima, {}), {c for c1, r1, c2, r2 in t.foglio.unite() if r1 <= t.ultima <= r2 for c in range(c1 + 1, c2 + 1)}
    return [c for c in range(t.c1, t.c2 + 1) if c not in coperte and (t.nomi.get(c) or f.get(c)) and type(f.get(c, _VUOTA)[3]) is not str]


# ------------------------------------------------------------------ una mossa: righe che entrano, righe che escono, dati che si allungano; e tutto quello che le guarda

class _Mossa:
    """Che cosa si muove nel foglio di una tabella. «da», «quante»: le righe che entrano; «tolte»: quelle che escono; «nuova»: l'ultima riga dei dati dopo la mossa (0 = i dati non si allungano).
    Chi finiva sull'ultima riga dei dati, dopo finisce su quella nuova: somme, filtri, grafici, area di stampa."""

    def __init__(self, t: _Tabella, da: int = 0, quante: int = 0, tolte=(), ultima: int = 0, nuova: int = 0, prima: int = 0):
        self.foglio, self.c1, self.c2, self.testa, self.da, self.quante, self.tolte = t.foglio, t.c1, t.c2, t.testa, da, quante, sorted(tolte)
        self.prima, self.ultima, self.nuova = prima or t.prima, ultima or t.ultima, nuova
        self.sporche, self.nomi_sporchi = set(), set()   # le formule che possono dare un altro risultato, e i nomi («Importi») che adesso sono di altre caselle

    # -------------------------------------------------- righe e zone

    def riga(self, r: int) -> int | None:
        """Dove finisce una riga. None = e' una di quelle tolte."""
        if self.tolte:
            i = bisect.bisect_left(self.tolte, r)
            return None if i < len(self.tolte) and self.tolte[i] == r else r - i
        return r + self.quante if self.quante and r >= self.da else r

    def righe(self, r1: int, r2: int) -> tuple[int, int] | None:
        """Dove finiscono le righe da r1 a r2, senza allungarle. None = sono uscite tutte."""
        if (r1, r2) == (1, RIGHE):
            return r1, r2
        if self.tolte:
            a, b = r1 - bisect.bisect_left(self.tolte, r1), r2 - bisect.bisect_right(self.tolte, r2)
            return (a, b) if a <= b else None
        return conti._entrate(r1, r2, self.da, self.quante, RIGHE) if self.quante else (r1, r2)

    def si_allunga(self, z: tuple[int, int, int, int]) -> bool:
        c1, r1, c2, r2 = z
        return bool(self.nuova) and self.ultima <= r2 < min(self.da or RIGHE, self.nuova) and r1 <= self.ultima and (r1 < r2 or self.prima >= self.ultima) and c1 <= self.c2 and c2 >= self.c1

    def zona(self, z: tuple[int, int, int, int], allunga: bool = True) -> tuple[int, int, int, int] | None:
        dopo = self.righe(z[1], z[3])
        if dopo is None:
            return None
        return z[0], dopo[0], z[2], self.nuova if allunga and self.si_allunga(z) else dopo[1]

    def zone(self, t: str, allunga: bool = True) -> str:
        """Un elenco di zone («A2:A12 C2:C12»), dopo la mossa. «» = non ne resta nessuna."""
        fuori = []
        for p in t.split():
            z = _zona(p)
            if not z:
                raise Errore(f"nel foglio c'e' una zona scritta in un modo che non conosco («{p[:40]}»): {_A_MANO}")
            if n := self.zona(z, allunga):
                fuori.append(p if n == z else _detta(n))
        return " ".join(fuori)

    # -------------------------------------------------- le formule

    def formula(self, testo: str, foglio: _Foglio | None, r: int = 0, c: int = 0, chi: str = "", nome: bool = False) -> tuple[str, bool]:
        """(la formula dopo la mossa, il suo risultato puo' cambiare?). «r», «c»: in che casella sta; «chi»: come si chiama quello che la contiene, per dire che cosa si romperebbe."""
        tocca = False

        def cambia(q: conti.Rif) -> bool:
            nonlocal tocca
            suo = nome_foglio(q)
            if suo is None:
                self._insieme_di_fogli(q)
                return False
            if suo != self.foglio.chiave or nome and not (q.fr1 and q.fr2):
                return False
            z = min(q.c1, q.c2), min(q.r1, q.r2), max(q.c1, q.c2), max(q.r1, q.r2)
            if q.tipo == "colonne":
                tocca = tocca or bool(self.tolte)
                return False
            dopo = self.righe(z[1], z[3])
            if dopo is None:
                raise Errore(f"{chi or self._chi(foglio, r, c)} («={testo[:120]}») guarda proprio la riga che togli, e resterebbe con un errore: prima cambia quella formula, o svuota la riga invece di toglierla")
            tocca = tocca or bool(self.tolte) and dopo[1] - dopo[0] != z[3] - z[1]
            if q.tipo != "casella" and self.ultima >= self.prima and self.si_allunga(z) and self._fino_in_fondo(foglio, r, c, q):
                dopo, tocca = (dopo[0], self.nuova), True
            if dopo == (z[1], z[3]):
                return False
            q.r1, q.r2 = dopo if q.r1 <= q.r2 else dopo[::-1]
            return True

        def nome_foglio(q: conti.Rif) -> str | None:
            suo = q.foglio(foglio.nome if foglio else "")
            return suo if suo or not q.dove else None
        nuova = conti.con_riferimenti(testo, cambia)
        if self.tolte and not tocca and re.search(r"\b[^\W\d]\w*+\[|\[\[?#|\[@", testo):
            tocca = True   # guarda una tabella per nome: le sue righe sono cambiate anche se la formula no
        return nuova, tocca

    @staticmethod
    def _chi(foglio: _Foglio | None, r: int, c: int) -> str:
        return f"la formula in {foglio.nome}!{lettera(c)}{r}" if foglio and r else "una formula"

    def _insieme_di_fogli(self, q: conti.Rif) -> None:
        """«Gennaio:Marzo!C5»: Excel non la sposta quando in uno solo dei fogli entra una riga, e il conto diventerebbe un altro."""
        if "[" in q.dove or q.tipo == "colonne":
            return
        libro, estremi = self.foglio.libro, [n.lower() for n in q.dove[:-1].strip("'").replace("''", "'").split(":")]
        dentro = [libro.tutti.index(n) for n in estremi if n in libro.tutti]
        if len(dentro) == 2 and min(dentro) <= self.foglio.indice <= max(dentro) and self.righe(q.r1, q.r2) != (q.r1, q.r2):
            raise Errore(f"una formula somma la stessa casella in piu' fogli ({q}), e spostando le righe in uno solo guarderebbe quella sbagliata: {_A_MANO}")

    def _fino_in_fondo(self, foglio: _Foglio | None, r: int, c: int, q: conti.Rif) -> bool:
        """Una formula dentro ai dati, che arriva all'ultima riga: guarda tutta la colonna («quanto pesa sul totale»), o fino a se' stessa (il progressivo)? Il secondo non si allunga."""
        if foglio is not self.foglio or not (self.prima <= r <= self.ultima and self.c1 <= c <= self.c2) or (q.fr2 if q.r1 <= q.r2 else q.fr1):
            return True
        if r != self.ultima:
            return min(q.r1, q.r2) <= self.prima
        sopra = foglio.com_era.get(r - 1, {}).get(c, _VUOTA)[3]
        return type(sopra) is str and any(str(x) == str(q) for x in conti.riferimenti(sopra))

    def speciale(self, f: tuple, foglio: _Foglio, r: int, c: int) -> tuple[tuple, bool]:
        """Una formula che riempie piu' caselle insieme: si sposta intera, o niente."""
        che, z, testo = f
        if foglio is self.foglio:
            dopo = self.zona(z, False)
            if dopo is None or dopo[3] - dopo[1] != z[3] - z[1] or che == "dataTable" and dopo != z:
                raise Errore(f"in {_detta(z)} c'e' una formula che riempie piu' caselle insieme, e non si puo' spezzare: {_A_MANO}")
            z = dopo
        nuova, tocca = self.formula(testo, foglio, r, c)
        if che == "dataTable" and nuova != testo:
            raise Errore(f"in {_detta(z)} c'e' una «tabella dati» (Analisi di simulazione), che non so spostare: {_A_MANO}")
        return (che, z, nuova), tocca

    def sulle_caselle(self) -> None:
        """Le righe del foglio al loro posto nuovo, e le formule di tutti i fogli che le guardano."""
        limite = min(self.da or RIGHE, self.tolte[0] if self.tolte else RIGHE, self.ultima if self.nuova else RIGHE)   # chi guarda solo piu' su resta com'e'
        for f in self.foglio.libro.fogli:
            if f is not self.foglio and not f.ha_formule():
                continue
            nuove = {}
            for r, cc in f.celle.items():
                qui = self.riga(r) if f is self.foglio else r
                if qui is None:
                    continue
                cambiate = None
                for c, k in cc.items():
                    if k[3] is None or type(k[3]) is str and "[" not in k[3] and (f is not self.foglio and "!" not in k[3] or not (self.tolte and ":" in k[3]) and all(int(n) < limite for n in re.findall(r"\d+", k[3]))):
                        continue
                    nuova, tocca = self.formula(k[3], f, r, c) if type(k[3]) is str else self.speciale(k[3], f, r, c)
                    if tocca:
                        self.sporche.add((f.chiave, qui, c))
                    if nuova != k[3]:
                        cambiate = cambiate if cambiate is not None else dict(cc)
                        cambiate[c] = (*k[:3], nuova)
                nuove[qui] = cambiate if cambiate is not None else cc
            f._celle, f._mie = nuove, set()
        self.foglio.da_dove = {n: r for r in self.foglio.righe if (n := self.riga(r)) is not None}

    # -------------------------------------------------- quello che sta intorno alle caselle

    def _regola(self, f: _Foglio, zone: str, dentro: str, quali: tuple[str, ...], chi: str) -> tuple[str, str]:
        """Una formattazione condizionale o una convalida: (le sue zone, quello che c'e' dentro). Le sue formule sono scritte per la prima casella: se quella riga esce, valgono per la prima che resta."""
        nuove, prime = zone, [z for p in zone.split() if (z := _zona(p))]
        giu = 0
        if f is self.foglio:
            nuove = self.zone(zone)
            if not nuove:
                return "", dentro
            if self.tolte and prime:
                while self.riga(prime[0][1] + giu) is None:
                    giu += 1
                if giu and min(z[1] for z in prime) != prime[0][1]:
                    raise Errore(f"nel foglio c'e' {chi} su piu' zone che non so accorciare: {_A_MANO}")

        def una(m: re.Match) -> str:
            t = _apri(m[2])
            n = self.formula(_copiatrice(t)(giu, 0) if giu else t, f, chi=chi)[0]
            return m[0] if n == t else m[1] + _chiudi(n) + m[3]
        for nome in quali:
            if nome in dentro:
                dentro = _testi_di(nome).sub(una, dentro)
        if "cfvo" in dentro:
            dentro = _segno("cfvo").sub(lambda m: self._valore_soglia(m, f, giu, chi), dentro)
        return nuove, dentro

    def _valore_soglia(self, m: re.Match, f: _Foglio, giu: int, chi: str) -> str:
        v = _attributi(m[2]).get("val", "")
        n = self.formula(_copiatrice(v)(giu, 0) if giu else v, f, chi=chi)[0] if re.search(r"[A-Za-z]", v) else v
        return m[0] if n == v else f"<{m[1]}cfvo{_con(m[2], val=n)}{m[3]}>"

    def contorno(self, f: _Foglio, x: str) -> str:
        """Tutto quello che nel foglio viene dopo le caselle: unioni, collegamenti, colori automatici, convalide, filtri, interruzioni di pagina."""
        if f is self.foglio:
            if _segno("customSheetView").search(x) and (self.quante or self.tolte):
                raise Errore(f"nel foglio ci sono delle visualizzazioni salvate, che non so spostare: {_A_MANO}")
            x = _ogni(x, "mergeCell", lambda a, d: None if ":" not in (z := self.zone(a.get("ref", ""), False)) else ({"ref": z}, d))   # una casella sola non e' piu' unita a niente
            for nome, quale, allunga in (("hyperlink", "ref", False), ("autoFilter", "ref", True), ("sortState", "ref", True), ("sortCondition", "ref", True), ("dataRef", "ref", False), ("webPublishItem", "sourceRef", False),
                                         ("protectedRange", "sqref", True), ("ignoredError", "sqref", True), ("cellWatch", "r", False), ("inputCells", "r", False)):
                x = _ogni(x, nome, self.con_la_zona(quale, allunga))
            x = self._interruzioni(x)
            self._oggetti_nel_foglio(x)

        def meta(a: dict, d: str | None):
            """«Vai a Vendite!B12»: Excel questi non li sposta, e poi portano alla riga sbagliata."""
            try:
                return ({"location": self.formula(a["location"], f)[0]} if a.get("location") else {}), d
            except Errore:   # porta alla riga che esce
                return {}, d

        def giorni(a: dict, d: str | None):
            """Dove stanno le date dei grafici dentro alle caselle."""
            i = m.start() if (m := _segno("sparklines").search(d or "")) else 0
            return {}, _testi_di("f").sub(lambda q: _testo_formula(self, q, "un grafico dentro a una casella", f), d[:i]) + d[i:] if i else d
        x = _ogni(_ogni(x, "hyperlink", meta), "sparklineGroup", giorni)
        if "linkedCell" in x or "listFillRange" in x:
            x = re.sub(r'(\s(?:linkedCell|listFillRange)=")([^"<>]+)(")', lambda q: _testo_formula(self, q, "un pulsante", f, True), x)

        def con_zone(chi: str, quali: tuple[str, ...]):
            def una(a: dict, d: str | None):
                if "sqref" not in a:
                    m = _testi_di("sqref").search(d or "")   # nelle estensioni di Excel 2010 le zone stanno dentro
                    zone, dentro = self._regola(f, m[2] if m else "", d or "", quali, chi) if m else ("x", d)
                    return None if not zone else ({}, dentro if not m or zone == m[2] else _testi_di("sqref").sub(lambda q: q[1] + zone + q[3], dentro, 1))
                zone, dentro = self._regola(f, a["sqref"], d or "", quali, chi)
                return None if not zone else ({"sqref": zone}, dentro if d is not None else None)
            return una
        x = _ogni(x, "conditionalFormatting", con_zone("una formattazione condizionale", ("formula", "f")))
        x = _ogni(x, "dataValidation", con_zone("una convalida dei dati", ("formula1", "formula2", "f")))
        x = _ogni(x, "sparkline", con_zone("un grafico dentro a una casella", ("f",)))
        for contenitore, voce in (("mergeCells", "mergeCell"), ("hyperlinks", "hyperlink"), ("dataValidations", "dataValidation"), ("conditionalFormattings", "conditionalFormatting"), ("sparklines", "sparkline"), ("sparklineGroup", "sparkline"),
                                  ("sparklineGroups", "sparklineGroup"), ("protectedRanges", "protectedRange"), ("ignoredErrors", "ignoredError"), ("cellWatches", "cellWatch"), ("rowBreaks", "brk")):
            x = _contati(x, contenitore, voce) if self.tolte and f is self.foglio else x
        return x

    def con_la_zona(self, quale: str, allunga: bool):
        """Per «_ogni»: lo stesso elemento con la sua zona dopo la mossa, o niente se la sua zona e' uscita. Chi parla di un altro foglio, o di un altro file, resta com'e'."""
        def una(a: dict, d: str | None):
            if quale not in a or "sheet" in a and (a["sheet"].lower() != self.foglio.chiave or _suo(a, "id")):
                return {}, d
            z = self.zone(a[quale], allunga)
            return ({quale: z}, d) if z else None
        return una

    def _interruzioni(self, x: str) -> str:
        """Una pagina che finisce dopo la riga 12 comincia dalla 13: e' con la 13 che si sposta."""
        visti = set()

        def una(m: re.Match) -> str:
            def riga(b: re.Match) -> str:
                n = _attributi(b[2]).get("id", "")
                dopo = self.righe(int(n) + 1, RIGHE - 1) if n.isdigit() else None
                if not dopo or dopo[0] in visti:
                    return ""
                visti.add(dopo[0])
                return b[0] if dopo[0] - 1 == int(n) else f"<{b[1]}brk{_con(b[2], id=dopo[0] - 1)}{b[3]}>"
            return m[0] if m[3] is None else m[0].replace(m[3], _segno("brk").sub(riga, m[3]), 1)
        return _elemento("rowBreaks").sub(una, x)

    def _oggetti_nel_foglio(self, x: str) -> None:
        """Pulsanti, caselle da spuntare, documenti incorporati: il loro posto e' scritto in tre pezzi diversi. Se stanno piu' su della mossa va bene, se no si lascia stare."""
        limite = self.da or (self.tolte[0] if self.tolte else RIGHE)
        for m in re.finditer(r"<(?:[\w.-]++:)?+anchor\b[^<>]*+>(.*?)</(?:[\w.-]++:)?+anchor>", x, re.S):
            if any(int(n) + 1 >= limite for n in re.findall(r"<(?:[\w.-]++:)?+row>(\d{1,7})<", m[1])):
                raise Errore(f"piu' in basso c'e' un pulsante o un oggetto che non so spostare: {_A_MANO}")

    def vista(self, x: str) -> str:
        """Dove sta il cursore, e la prima riga che si vede."""
        def una(m: re.Match) -> str:
            nuovi = {}
            for k, v in _attributi(m[2]).items():
                if k in ("activeCell", "sqref", "topLeftCell") and (z := self.zone(v, False)):
                    nuovi[k] = z
            return f"<{m[1]}{m[0][1 + len(m[1]):].split(None, 1)[0]}{_con(m[2], **nuovi)}{m[3]}>" if nuovi else m[0]
        for nome in ("selection", "pane"):
            x = _segno(nome).sub(una, x)
        return x


_testi_di = lru_cache(maxsize=64)(lambda nome: re.compile(rf"(<(?:[\w.-]++:)?+{nome}(?:\s[^<>]*+)?>)([^<]*+)(</)"))


def _ogni(x: str, nome: str, cambia) -> str:
    """Ogni elemento con quel nome passa da «cambia(attributi, quello che c'e' dentro)», che torna (gli attributi da cambiare, il dentro nuovo), o None per toglierlo."""
    if nome not in x:
        return x

    def uno(m: re.Match) -> str:
        a = _attributi(m[2])
        esito = cambia(a, m[3])
        if esito is None:
            return ""
        nuovi = {k: v for k, v in esito[0].items() if a.get(k) != v}
        if not nuovi and esito[1] == m[3]:
            return m[0]
        testa = f"<{m[1]}{nome}{_con(m[2], **nuovi)}"
        return testa + "/>" if esito[1] is None else f"{testa}>{esito[1]}</{m[1]}{nome}>"
    return _elemento(nome).sub(uno, x)


def _contati(x: str, contenitore: str, voce: str) -> str:
    """Un elenco rimasto senza voci si toglie, che vuoto non e' ammesso; se ne resta qualcuna, si rifa' il suo conto."""
    def uno(m: re.Match) -> str:
        n = len(_segno(voce).findall(m[3] or ""))
        if not n:
            return ""
        a = _attributi(m[2])
        nuovi = {k: n for k in ("count", "manualBreakCount") if a.get(k, "").isdigit() and (k == "count" or int(a[k]) > n)}
        return m[0] if all(a[k] == str(v) for k, v in nuovi.items()) else f"<{m[1]}{contenitore}{_con(m[2], **nuovi)}>{m[3]}</{m[1]}{contenitore}>"
    x = _elemento(contenitore).sub(uno, x) if contenitore in x else x
    return re.sub(r"<((?:[\w.-]++:)?+)ext\b[^<>]*+>\s*+</\1ext>", "", x) if "<" in x and "ext" in x else x


# ------------------------------------------------------------------ gli altri pezzi del file che guardano le caselle

def _sposta_fuori(m: _Mossa) -> None:
    """Nomi, tabelle, commenti, immagini, grafici, pivot: ognuno sta in un pezzo suo, e deve sapere della mossa."""
    libro, f = m.foglio.libro, m.foglio
    if (m.quante or m.tolte) and any(t in ("volatileDependencies", "macrosheet", "xlMacrosheet") for t, _p in libro.suoi.values()):
        raise Errore(f"ha dentro dei collegamenti dal vivo, che non so spostare: {_A_MANO}")
    _nomi_del_libro(m)
    senza = _senza_disegno(libro, f)
    for g in libro.fogli:
        for o in g.oggetti:
            _oggetto_dopo(m, o)
    suoi = {p: t for t, p in libro.legami(f.pezzo).values() if p}
    for p, t in suoi.items():
        for nome, quale, allunga in _CON_ZONE.get(t, ()):
            libro.metti(p, _ogni(libro.testo(p), nome, m.con_la_zona(quale, allunga)))
        if t == "vmlDrawing":
            libro.metti(p, _note_disegnate(m, libro.testo(p)))
        elif t == "pivotTable":
            _pivot_dov_e(m, libro.testo(p))
        elif t == "drawing":
            libro.metti(p, _ancore(m, libro.testo(p)))
    if _senza_disegno(libro, f) > senza:
        raise Errore(f"nel foglio ci sono dei commenti che non so spostare: {_A_MANO}")
    for nome, tipo in libro.tipi.items():
        casa = f if nome in suoi else None   # «$B$2» e basta e' una casella del foglio dove sta il disegno: se e' un altro, non si muove
        if tipo.endswith((".chart+xml", ".chartex+xml")):
            libro.metti(nome, _testi_di("sqref").sub(lambda q: _testo_formula(m, q, "un grafico"), _testi_di("f").sub(lambda q: _testo_formula(m, q, "un grafico"), libro.testo(nome))))
        elif tipo.endswith(".drawing+xml") and "textlink=\"" in (x := libro.testo(nome)):
            libro.metti(nome, re.sub(r'(\stextlink=")([^"<>]+)(")', lambda q: _testo_formula(m, q, "una forma disegnata", casa, True), x))   # noqa: B023
        elif tipo.endswith(".pivotcachedefinition+xml"):
            libro.metti(nome, _origine_pivot(m, libro.testo(nome)))
        elif tipo.endswith(".controlproperties+xml"):
            libro.metti(nome, re.sub(r'(\sfmla\w+=")([^"<>]+)(")', lambda q: _testo_formula(m, q, "un pulsante", casa, True), libro.testo(nome)))   # noqa: B023
        elif tipo.endswith(".vmldrawing") and "Fmla" in (x := libro.testo(nome)):
            libro.metti(nome, _FMLA.sub(lambda q: _testo_formula(m, q, "un pulsante", casa), x))   # noqa: B023


# Che cosa, nei pezzi legati al foglio, dice una sua casella: {il pezzo: (elemento, attributo, si allunga con i dati?)}.
_CON_ZONE = {"comments": (("comment", "ref", False),), "threadedComment": (("threadedComment", "ref", False),), "namedSheetView": (("nsvFilter", "ref", True), ("sortCondition", "ref", True)), "tableSingleCells": (("singleXmlCell", "r", False),)}
_FMLA = re.compile(r"(<(?:[\w.-]++:)?+Fmla(?:Link|Range|Group|Pict|Txbx)>)([^<]++)(</)")


def _testo_formula(m: _Mossa, q: re.Match, chi: str, casa: _Foglio | None = None, attributo: bool = False) -> str:
    """Un riferimento scritto fuori dalle caselle, dopo la mossa. «casa»: il foglio di chi lo dice, per quando il foglio non e' scritto."""
    t = _apri(q[2])
    n = m.formula(t, casa, chi=chi)[0]
    return q[0] if n == t else q[1] + (_chiudi(n).replace('"', "&quot;") if attributo else _chiudi(n)) + q[3]


def _nomi_del_libro(m: _Mossa) -> None:
    libro = m.foglio.libro
    x = libro.testo(libro.pezzo)
    dentro = _elemento("definedNames").search(x)
    if not dentro or not dentro[3]:
        return

    def uno(q: re.Match) -> str:
        a, t = _attributi(q[2]), _apri(q[3] or "")
        di_excel = a.get("name", "").startswith("_xlnm.")
        n, tocca = m.formula(t, None, chi=f"il nome «{a.get('name', '')}»", nome=not di_excel)
        if tocca:
            m.nomi_sporchi.add(a.get("name", "").lower())
        return q[0] if n == t else f"<{q[1]}definedName{q[2]}>{_chiudi(n)}</{q[1]}definedName>"
    nuovo = x[:dentro.start(3)] + _elemento("definedName").sub(uno, dentro[3]) + x[dentro.end(3):]
    libro.metti(libro.pezzo, nuovo)
    libro.dei_nomi = _nomi(nuovo)


def _oggetto_dopo(m: _Mossa, o: _Oggetto) -> None:
    """Una tabella di Excel dopo la mossa: la sua zona, il suo filtro, le formule delle sue colonne."""
    libro, x = m.foglio.libro, m.foglio.libro.testo(o.pezzo)
    if o.foglio is m.foglio:
        c1, r1, c2, r2 = o.zona
        dopo = m.zona(o.zona)
        dati = m.righe(r1 + o.nomi_in_cima, r2 - o.totali)
        if dopo is None or dati is None or o.nomi_in_cima and m.riga(r1) is None or o.totali and m.riga(r2) is None:
            raise Errore(f"la tabella «{o.nome}» resterebbe senza righe, o senza i nomi o i totali: svuota le caselle invece di togliere la riga, o {_A_MANO}")
        for nome in ("autoFilter", "sortState", "sortCondition"):
            x = _ogni(x, nome, lambda a, d: None if not (z := m.zone(a.get("ref", ""))) else ({"ref": z}, d))
        x = _segno("table").sub(lambda q: f"<{q[1]}table{_con(q[2], ref=_detta(dopo, True))}{q[3]}>" if dopo != o.zona else q[0], x, 1)
        o.zona = dopo
    for nome in ("calculatedColumnFormula", "totalsRowFormula"):
        if nome in x:
            x = _testi_di(nome).sub(lambda q: _testo_formula(m, q, f"la tabella «{o.nome}»") if "!" in q[2] or o.foglio is not m.foglio else _formula_di_colonna(m, q, o), x)
    libro.metti(o.pezzo, x)


def _formula_di_colonna(m: _Mossa, q: re.Match, o: _Oggetto) -> str:
    """La formula che la tabella mette da sola nelle righe nuove: quello che sta fuori dai dati si sposta con le sue righe."""
    t = _apri(q[2])
    try:
        n = m.formula(t, o.foglio, m.prima, o.zona[0])[0]
    except Errore:
        return q[0]   # e' scritta per una riga che non c'e' piu': Excel la riscrive quando serve
    return q[0] if n == t else q[1] + _chiudi(n) + q[3]


_DISEGNATO = re.compile(r"<((?:[\w.-]++:)?+)shape\b.*?</\1shape>\s*+", re.S)


def _casella_della_nota(t: str) -> tuple[int, int] | None:
    """Un commento sta anche in un disegno vecchio stile, che dice la sua casella: (riga, colonna). None = non e' un commento, e' un pulsante."""
    riga, colonna = (re.search(rf"<(?:[\w.-]++:)?+{q}>\s*+(\d{{1,7}})\s*+<", t) for q in ("Row", "Column"))
    return (int(riga[1]) + 1, int(colonna[1]) + 1) if riga and colonna and re.search(r"""\sObjectType\s?=\s?["']Note["']""", t) else None


def _riquadro(t: str) -> list[int]:
    """Da che colonna e riga a che colonna e riga sta un disegno vecchio stile: otto numeri, le righe sono il terzo e il settimo."""
    m = re.search(r"<(?:[\w.-]++:)?+Anchor>([^<]*+)<", t)
    numeri = [int(n) for n in re.findall(r"-?\d+", m[1])] if m else []
    return numeri if len(numeri) == 8 else []


def _nota_alla_riga(t: str, r: int) -> str:
    """Il commento disegnato, portato alla riga «r» col suo riquadro."""
    giu, numeri = r - _casella_della_nota(t)[0], _riquadro(t)
    t = re.sub(r"(<(?:[\w.-]++:)?+Row>\s*+)\d{1,7}", lambda m: f"{m[1]}{r - 1}", t, count=1)
    if numeri:
        numeri[2], numeri[6] = max(0, numeri[2] + giu), max(1, numeri[6] + giu)
        t = re.sub(r"(<(?:[\w.-]++:)?+Anchor>)[^<]*+", lambda m: m[1] + ", ".join(map(str, numeri)), t, count=1)
    return t


def _note_disegnate(m: _Mossa, x: str) -> str:
    limite = m.da or (m.tolte[0] if m.tolte else RIGHE)

    def una(q: re.Match) -> str:
        posto = _casella_della_nota(q[0])
        if not posto:
            if (n := _riquadro(q[0])) and n[6] + 1 >= limite:
                raise Errore(f"piu' in basso c'e' un pulsante o un oggetto che non so spostare: {_A_MANO}")
            return q[0]
        dopo = m.riga(posto[0])
        return "" if dopo is None else q[0] if dopo == posto[0] else _nota_alla_riga(q[0], dopo)
    return _DISEGNATO.sub(una, x)


def _senza_disegno(libro: _Libro, f: _Foglio) -> int:
    """Quanti commenti del foglio non hanno il loro disegno nella stessa casella: dopo una mossa non devono essere di piu', se no Excel dice che il file e' rovinato."""
    legami = [(t, libro.testo(p)) for t, p in libro.legami(f.pezzo).values() if p and t in ("comments", "vmlDrawing")]
    disegnate = {_casella_della_nota(m[0]) for t, x in legami if t == "vmlDrawing" for m in _DISEGNATO.finditer(x)}
    return sum(1 for t, x in legami if t == "comments" for m in _segno("comment").finditer(x) if _posto(_attributi(m[2]).get("ref", "")) not in disegnate)


def _pivot_dov_e(m: _Mossa, x: str) -> None:
    a = _primo(x, "location") or {}
    z = _zona(a.get("ref", ""))
    if not z or m.zona(z, False) != z:
        raise Errore(f"nello stesso foglio c'e' una tabella pivot piu' in basso, che non si puo' spostare cosi': {_A_MANO}")


def _origine_pivot(m: _Mossa, x: str) -> str:
    """Da dove prende i dati una pivot: se finiva sull'ultima riga, adesso arriva alla nuova."""
    for nome in ("worksheetSource", "rangeSet"):
        x = _ogni(x, nome, lambda a, d: ({"ref": m.zone(a["ref"])}, d) if a.get("ref") and a.get("sheet", "").lower() == m.foglio.chiave and not _suo(a, "id") and m.zone(a["ref"]) else ({}, d))
    return x


def _ancore(m: _Mossa, x: str) -> str:
    """Immagini, grafici e forme: ognuno dice da che riga a che riga sta. «oneCell» si sposta ma non si allunga, «absolute» sta fermo."""
    def riga(t: str, che: str) -> tuple[re.Match, int, int] | None:
        q = re.search(rf"<((?:[\w.-]++:)?+){che}>.*?<((?:[\w.-]++:)?+)row>\s*+(\d{{1,7}})\s*+</\2row>\s*+<\2rowOff>\s*+(-?\d{{1,12}})", t, re.S)
        return (q, int(q[3]) + 1, int(q[4])) if q else None

    def messa(t: str, che: str, r: int, scarto: int) -> str:
        q = riga(t, che)[0]
        return t[:q.start(3)] + str(r - 1) + t[q.end(3):q.start(4)] + str(scarto) + t[q.end(4):]

    def una(q: re.Match) -> str:
        t, come = q[0], _attributi(q[3]).get("editAs", "twoCell")
        da, a = riga(t, "from"), riga(t, "to")
        if come == "absolute" or not da:
            return t
        inizio = m.righe(da[1], RIGHE - 1)
        if m.tolte and a and m.righe(da[1], a[1] if a[2] else max(da[1], a[1] - 1)) is None:
            raise Errore(f"nella riga che togli c'e' un'immagine o un grafico: {_A_MANO}")
        nuovo = messa(t, "from", inizio[0], da[2] if m.riga(da[1]) else 0) if inizio[0] != da[1] or not m.riga(da[1]) else t
        if not a:
            return nuovo
        if come == "oneCell":
            fine, scarto = a[1] + inizio[0] - da[1], a[2]
        elif m.riga(a[1]) is None:
            fine, scarto = m.righe(1, a[1])[1] + 1, 0
        else:
            fine, scarto = (a[1], 0) if not a[2] and a[1] == m.da and da[1] < m.da else (m.riga(a[1]), a[2])
        return messa(nuovo, "to", fine, scarto) if (fine, scarto) != a[1:] else nuovo
    return re.sub(rf"<((?:[\w.-]++:)?+)(twoCellAnchor|oneCellAnchor)({_ATTR})\s*+>.*?</\1\2\s*+>", una, x, flags=re.S)


# ------------------------------------------------------------------ i conti: quali formule guardano quello che e' cambiato, e che cosa danno adesso

_IGNOTO = object()   # il risultato di una formula che non si sa
_PICCOLA = 50        # una zona di poche caselle si segna casella per casella
_DAPPERTUTTO = frozenset(("INDIRECT", "OFFSET", "CELL", "INFO"))   # non dicono che cosa guardano
_DI_POSTO = frozenset(("ROW", "ROWS", "COLUMN", "COLUMNS", "ADDRESS", "SHEET", "FORMULATEXT"))


class _Ambiente(conti.Ambiente):
    """Le caselle del libro, per chi fa i conti. «vecchio»: com'erano prima della richiesta."""

    def __init__(self, libro: _Libro, vecchio: bool = False, scadenza: float = 0.0, da_fare: set | None = None):
        super().__init__()
        self.libro, self.vecchio, self.dal_1904, self.scadenza, self.da_fare = libro, vecchio, libro.dal_1904, scadenza, {}
        for foglio, r, c in da_fare or ():
            self.da_fare.setdefault((foglio, c), set()).add(r)
        self._colonne, self._nascoste, self._fine, self._oggetti = {}, {}, {}, None
        self._nomi = {(n.nome.lower(), n.foglio): n.testo for n in (libro.nomi_prima if vecchio else libro.dei_nomi)}

    def celle(self, foglio: str) -> tuple[_Foglio, dict[int, dict[int, tuple]]]:
        f = self.libro.per_nome.get(foglio)
        if f is None:
            raise NonSo   # un foglio che non c'e', o che ha solo un grafico
        return f, f.prima if self.vecchio and f.prima is not None else f.celle

    def colonna(self, foglio: str, c: int) -> tuple[list[int], list]:
        """Le righe piene di una colonna, in ordine, e i loro valori."""
        if (q := self._colonne.get((foglio, c))) is None:
            f, celle = self.celle(foglio)
            righe, valori, ignote, leggi = [], [], self.da_fare.get((foglio, c), ()), f.leggi_valore
            for r in sorted([r for r, cc in celle.items() if c in cc]):
                k = celle[r][c]
                if k[2] is not None or k[3] is not None:
                    righe.append(r)
                    valori.append(_IGNOTO if k[2] is None or r in ignote else leggi(k))
            q = self._colonne[foglio, c] = righe, valori
        return q

    def segna(self, foglio: str, r: int, c: int, v) -> None:
        """Il risultato appena trovato. Le formule in «da_fare» hanno sempre il loro posto nella colonna."""
        righe, valori = self.colonna(foglio, c)
        valori[bisect.bisect_left(righe, r)] = v

    def valore(self, foglio: str, colonna_: int, riga: int):
        righe, valori = self.colonna(foglio, colonna_)
        i = bisect.bisect_left(righe, riga)
        if i == len(righe) or righe[i] != riga:
            return None
        if valori[i] is _IGNOTO:
            raise NonSo
        return valori[i]

    def zona(self, foglio: str, c1: int, r1: int, c2: int, r2: int):
        if c2 - c1 > 300:
            c2 = min(c2, self.fine(foglio)[0])
        pezzi = []
        for c in range(c1, c2 + 1):
            righe, valori = self.colonna(foglio, c)
            i, j = bisect.bisect_left(righe, r1), bisect.bisect_right(righe, r2)
            if i < j:
                pezzi.append((c, righe[i:j], valori[i:j]))
        if len(pezzi) == 1:
            c, righe, valori = pezzi[0]
            for r, v in zip(righe, valori):
                if v is _IGNOTO:
                    raise NonSo
                yield r, c, v
            return
        for r, c, v in sorted(((r, c, v) for c, righe, valori in pezzi for r, v in zip(righe, valori)), key=lambda q: q[:2]):
            if v is _IGNOTO:
                raise NonSo
            yield r, c, v

    def fine(self, foglio: str) -> tuple[int, int]:
        if foglio not in self._fine:
            _f, celle = self.celle(foglio)
            self._fine[foglio] = max((max(cc) for cc in celle.values() if cc), default=1), max(celle, default=1)
        return self._fine[foglio]

    def nome(self, nome: str, foglio: str) -> str | None:
        f = self.libro.per_nome.get(foglio)
        suo = self._nomi.get((nome.lower(), f.indice)) if f else None
        return suo if suo is not None else self._nomi.get((nome.lower(), None))

    def tabella(self, testo: str, foglio: str, colonna_: int, riga: int) -> tuple | None:
        """«Tabella1[Importo]», «Tabella1[[#Totals],[Importo]]», «[@Importo]»: la zona che dicono."""
        if self._oggetti is None:
            self._oggetti = [o for f in self.libro.fogli for o in f.oggetti]
        nome, _q, dentro = testo.partition("[")
        dentro = dentro[:-1].strip()
        zona = lambda o: o.era if self.vecchio else o.zona  # noqa: E731
        o = next((o for o in self._oggetti if (o.nome.lower() == nome.lower() if nome else o.foglio.chiave == foglio and zona(o)[0] <= colonna_ <= zona(o)[2] and zona(o)[1] <= riga <= zona(o)[3])), None)
        if o is None:
            return None
        (c1, r1, c2, r2), quali, colonne = zona(o), set(), []
        if dentro.startswith("@"):
            quali, dentro = {"#this row"}, dentro[1:].strip()
        if dentro and not dentro.startswith("["):
            dentro = f"[{dentro}]"
        for m in re.finditer(r"\[((?:[^\[\]']|'.)*+)\]|([,:])|\s++|(.)", dentro):
            if m[3]:
                return None
            if m[2]:
                colonne.append(m[2]) if m[2] == ":" else None
            elif m[1] is not None and m[1].startswith("#"):
                quali.add(m[1].lower())
            elif m[1] is not None:
                colonne.append(re.sub(r"'(.)", r"\1", m[1]).lower())
        if colonne:
            suoi = [n.lower() for n in o.colonne]
            quelle = [c for c in colonne if c != ":"]
            if len(suoi) != c2 - c1 + 1 or any(q not in suoi for q in quelle) or len(colonne) not in (1, 3) or len(colonne) == 3 and colonne[1] != ":":
                return None
            posti = [suoi.index(q) for q in quelle]
            c1, c2 = c1 + min(posti), c1 + max(posti)
        prima, ultima = r1 + o.nomi_in_cima, r2 - o.totali
        righe = {frozenset(): (prima, ultima), frozenset(("#data",)): (prima, ultima), frozenset(("#all",)): (r1, r2), frozenset(("#headers",)): (r1, r1) if o.nomi_in_cima else None, frozenset(("#totals",)): (r2, r2) if o.totali else None,
                 frozenset(("#headers", "#data")): (r1, ultima), frozenset(("#data", "#totals")): (prima, r2), frozenset(("#this row",)): (riga, riga) if o.foglio.chiave == foglio and prima <= riga <= ultima else None}.get(frozenset(quali))
        return (o.foglio.chiave, c1, righe[0], c2, righe[1]) if righe and righe[0] <= righe[1] else None

    def nascoste(self, foglio: str) -> dict[int, int]:
        if foglio not in self._nascoste:
            f, _celle = self.celle(foglio)
            verso = None if self.vecchio or f.da_dove is None else {o: n for n, o in f.da_dove.items()}
            righe = [r for r, (_s, attr, _d) in f.righe.items() if "hidden" in attr and _vera(_attributi(attr).get("hidden"))]
            filtri = [z for x in ((f.coda_era if self.vecchio else f.coda), *(self.libro.testo(o.pezzo) for o in f.oggetti)) for m in _elemento("autoFilter").finditer(x) if "filterColumn" in (m[3] or "") and (z := _zona(_attributi(m[2]).get("ref", "")))] if righe else []
            adesso = [n for r in righe if (n := r if verso is None else verso.get(r))]
            self._nascoste[foglio] = {r: 2 if any(z[1] < r <= z[3] for z in filtri) else 1 for r in adesso}
        return self._nascoste[foglio]

    def subtotale(self, foglio: str, colonna_: int, riga: int) -> bool:
        f = self.celle(foglio)[1].get(riga, {}).get(colonna_, _VUOTA)[3]
        return type(f) is str and re.search(r"\b(?:SUBTOTAL|AGGREGATE)\(", f, _I) is not None


class _Conti:
    """Chi guarda che cosa. Serve a rifare solo le formule che possono essere cambiate, ognuna dopo quelle che guarda."""

    def __init__(self, libro: _Libro):
        self.libro, self.lette, self.riempite = libro, {}, set()
        self.fogli = [f for f in libro.fogli if f._celle is not None or f.ha_formule()]

    def letta(self, testo: str) -> tuple:
        if testo not in self.lette:
            try:
                self.lette[testo] = conti.leggi(testo)
            except Malscritta:
                self.lette[testo] = None, conti.riferimenti(testo)
        return self.lette[testo]

    def formule(self) -> dict[tuple[str, int, int], object]:
        """{(foglio, riga, colonna): la formula}, di tutto il libro."""
        return {(f.chiave, r, c): k[3] for f in self.fogli for r, cc in f.celle.items() for c, k in cc.items() if k[3] is not None}

    def zone(self, amb: _Ambiente, dove: tuple[str, int, int], formula, giri: int = 0) -> list[tuple]:
        """Le zone che una formula guarda, anche passando dai nomi e dalle tabelle."""
        foglio, r, c = dove
        m, rif = self.letta(formula if type(formula) is str else formula[2])
        fuori, sue = [], conti._zone(rif, foglio)
        if m and not m.nomi and not m.tabelle and ("\0",) not in sue:   # quasi tutte
            return sue
        for z, q in zip(sue, rif):
            if len(z) == 5:
                fuori.append(z)
            elif "[" not in q.dove:   # «Gennaio:Marzo!C5»: la stessa casella in tutti i fogli da uno all'altro
                estremi = [n.lower() for n in q.dove[:-1].strip("'").replace("''", "'").split(":")]
                posti = [self.libro.tutti.index(n) for n in estremi if n in self.libro.tutti]
                fuori += [(n, q.c1, q.r1, q.c2, q.r2) for n in self.libro.tutti[min(posti):max(posti) + 1]] if len(posti) == 2 else []
        for t in m.tabelle if m else ():
            if z := amb.tabella(t, foglio, c, r):
                fuori.append(z)
        for d, n in m.nomi if m and giri < 5 else ():
            if (testo := amb.nome(n, conti.nome_del_foglio(d) if d else foglio)) is not None:
                fuori += self.zone(amb, dove, testo, giri + 1)
        return fuori

    def guardano(self, amb: _Ambiente, formule: dict, semi: dict[tuple[str, int], list[int]], gia: set, ferme: set) -> set:
        """Le formule che guardano una casella cambiata, quelle che guardano loro, e cosi' via. «semi»: {(foglio, colonna): le righe cambiate}; «gia»: quelle che si sanno gia' da rifare;
        «ferme»: quelle che hanno cambiato posto insieme a tutto quello che guardano."""
        singole, larghe = {}, {}
        for dove, formula in formule.items():
            for foglio, c1, r1, c2, r2 in self.zone(amb, dove, formula) if dove not in ferme else ():
                if c2 - c1 > 300:   # una riga intera: contano le colonne che ci sono
                    c2 = min(c2, max(amb.fine(foglio)[0], c1)) if foglio in self.libro.per_nome else c1
                if (r2 - r1 + 1) * (c2 - c1 + 1) <= _PICCOLA:
                    for r in range(r1, r2 + 1):
                        for c in range(c1, c2 + 1):
                            singole.setdefault((foglio, r, c), []).append(dove)
                else:
                    for c in range(c1, c2 + 1):
                        larghe.setdefault((foglio, c), []).append((r1, r2, dove))
        sporche, onda = set(), {k: sorted(v) for k, v in semi.items()}
        nuove = [d for d in gia if d in formule]
        while onda or nuove:
            for dove in nuove:
                sporche.add(dove)
                onda.setdefault((dove[0], dove[2]), []).append(dove[1])
            nuove = []
            for (foglio, c), righe in onda.items():
                righe.sort()
                for r in righe:
                    nuove += [d for d in singole.pop((foglio, r, c), ()) if d not in sporche]
                restano = []
                for q in larghe.get((foglio, c), ()):
                    if q[2] in sporche:
                        continue
                    i = bisect.bisect_left(righe, q[0])
                    if i < len(righe) and righe[i] <= q[1]:
                        nuove.append(q[2])
                    else:
                        restano.append(q)
                if (foglio, c) in larghe:
                    larghe[foglio, c] = restano
            nuove, onda = list(dict.fromkeys(d for d in nuove if d not in sporche)), {}
        return sporche

    def rifai(self, amb: _Ambiente, formule: dict, sporche: set, fidata) -> dict[tuple[str, int, int], object]:
        """I risultati nuovi, ognuno dopo quelli che gli servono. _IGNOTO = non si sa: un giro senza fine, una funzione che non conosciamo, o e' finito il tempo."""
        da_fare = {}
        for foglio, r, c in sorted(sporche):
            da_fare.setdefault((foglio, c), []).append(r)
        # Per ogni posto, dov'e' il prossimo ancora da fare (se' stesso, finche' non e' fatto): cosi' ventimila formule in fila non si ricontano ogni volta.
        prossimi = {k: list(range(len(righe) + 1)) for k, righe in da_fare.items()}
        esiti, aperte = {}, set()

        def manca(zone: list[tuple]) -> tuple | None:
            """Una casella ancora da fare, fra quelle che servono."""
            for foglio, c1, r1, c2, r2 in zone:
                for c in range(c1, c2 + 1) if c2 - c1 < 200 else [c for f, c in da_fare if f == foglio and c1 <= c <= c2]:
                    if righe := da_fare.get((foglio, c)):
                        p, i = prossimi[foglio, c], bisect.bisect_left(righe, r1)
                        j = i
                        while p[j] != j:
                            j = p[j]
                        while p[i] != j:
                            p[i], i = j, p[i]
                        if j < len(righe) and righe[j] <= r2:
                            return foglio, righe[j], c
            return None

        def fatta(dove: tuple, v) -> None:
            if dove not in esiti:
                i = bisect.bisect_left(da_fare[dove[0], dove[2]], dove[1])
                prossimi[dove[0], dove[2]][i] = i + 1
                esiti[dove] = v
                amb.segna(*dove, v)
        for prima in sorted(sporche):
            pila = [(prima, None)] if prima not in esiti else []
            while pila:
                dove, zone = pila[-1]
                if dove in esiti:
                    aperte.discard(dove)
                    pila.pop()
                    continue
                if zone is None:
                    aperte.add(dove)
                    zone = self.zone(amb, dove, formule[dove])
                    pila[-1] = dove, zone
                if time.monotonic() > self.scadenza:
                    for q in pila:
                        fatta(q[0], _IGNOTO)
                    break
                serve = manca(zone)
                if serve is None:
                    fatta(dove, self.una(amb, dove, formule[dove], fidata))
                elif serve in aperte:   # si guardano in tondo
                    fatta(serve, _IGNOTO)
                else:
                    pila.append((serve, None))
        return esiti

    def una(self, amb: _Ambiente, dove: tuple, formula, fidata):
        foglio, r, c = dove
        try:
            if type(formula) is not str:
                raise NonSo
            m, rif = self.letta(formula)
            if m is None:
                raise NonSo
            v = conti.risultato(m, rif, amb, foglio, c, r)
            return v if fidata(dove) else _IGNOTO
        except NonSo:
            return _IGNOTO

    # -------------------------------------------------- prima e dopo la richiesta

    def riempi(self) -> None:
        """I risultati che nel file mancano (lo fanno i programmi che scrivono il foglio senza aprirlo): si calcolano prima di cominciare, che cosi' si sa com'era."""
        formule = self.formule()
        mancano = {(q, r, c) for (q, r, c) in formule if self.libro.per_nome[q].celle[r][c][2] is None}
        a_zero = _vera((_primo(self.libro.testo(self.libro.pezzo), "calcPr") or {}).get("fullCalcOnLoad"))
        if a_zero and formule and all(self.libro.per_nome[q].celle[r][c][2] in (None, "0") for q, r, c in formule):
            mancano = set(formule)   # tutte a zero, e «rifai i conti quando apri»: non li ha fatti nessuno
        if mancano:
            self.scadenza = time.monotonic() + _SECONDI_DI_CONTI
            amb = _Ambiente(self.libro, scadenza=self.scadenza, da_fare=mancano)
            self._metti(self.rifai(amb, formule, mancano, lambda _d: True))
            self.riempite = mancano

    def dopo(self, semi: dict[tuple[str, int], list[int]], gia: set, mosse: str, ferme: set = frozenset(), nomi: set = frozenset()) -> dict:
        """Dopo la richiesta: i risultati nuovi. «mosse»: il foglio dove delle righe hanno cambiato posto; "" = nessuno. «nomi»: quelli che adesso sono di altre caselle."""
        formule = self.formule()
        if not formule:
            return {}
        amb, nomi, quanti = _Ambiente(self.libro), set(nomi), -1
        suoi = lambda m: m is not None and bool(m.nomi) and any(n.lower() in nomi for _d, n in m.nomi)  # noqa: E731
        while len(nomi) != quanti:   # un nome puo' essere fatto con un altro
            quanti = len(nomi)
            nomi |= {n.nome.lower() for n in self.libro.dei_nomi if suoi(self.letta(n.testo)[0])} if nomi else set()
        for dove, formula in formule.items():
            if (m := self.letta(formula if type(formula) is str else formula[2])[0]) and (suoi(m) or m.funzioni and (m.funzioni & _DAPPERTUTTO or mosse and m.funzioni & _DI_POSTO)):
                gia.add(dove)
        sporche = self.guardano(amb, formule, semi, gia, ferme)
        if not sporche:
            return {}
        self.scadenza = time.monotonic() + _SECONDI_DI_CONTI
        amb = _Ambiente(self.libro, scadenza=self.scadenza, da_fare=sporche)
        vecchio = _Ambiente(self.libro, True, self.scadenza)

        def fidata(dove: tuple) -> bool:
            """Con le caselle di prima, il conto da' quello che c'era scritto? Se no c'e' qualcosa che non sappiamo, e il risultato nuovo non lo diciamo."""
            foglio, r, c = dove
            f = self.libro.per_nome[foglio]
            r0 = f.da_dove.get(r) if f.da_dove is not None else r
            k0 = f.prima.get(r0, {}).get(c) if r0 else None
            if not k0 or type(k0[3]) is not str or k0[2] is None or (foglio, r0, c) in self.riempite:
                return True
            m, rif = self.letta(k0[3])
            return m is not None and _pari(conti.risultato(m, rif, vecchio, foglio, c, r0), f.leggi_valore(k0))
        esiti = self.rifai(amb, formule, sporche, fidata)
        self._metti(esiti)
        return esiti

    def _metti(self, esiti: dict) -> None:
        for (foglio, r, c), v in esiti.items():
            f = self.libro.per_nome[foglio]
            k = f.celle[r][c]
            nuova = _col_risultato(k, v, f.leggi_valore(k))
            if nuova is not k:
                f.riga_mia(r)[c] = nuova
            if v is _IGNOTO and type(k[3]) is tuple:   # le altre caselle della stessa formula hanno solo il risultato
                c1, r1, c2, r2 = k[3][1]
                for q in range(r1, r2 + 1):
                    for d in range(c1, c2 + 1):
                        if (q, d) != (r, c) and (altra := f.celle.get(q, {}).get(d)) and altra[2] is not None and altra[3] is None:
                            f.riga_mia(q)[d] = (altra[0], "n", None, None)


def _pari(a, b) -> bool:
    if type(a) in (int, float) and type(b) in (int, float):
        return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
    return type(a) is type(b) and a == b


def _col_risultato(k: tuple, v, era) -> tuple:
    """La casella col risultato nuovo della sua formula. Se e' lo stesso di prima resta lei."""
    if v is _IGNOTO:
        return k if k[2] is None else (k[0], "n", None, k[3])
    if era is not None and _pari(v, era):
        return k
    if type(v) is bool:
        return k[0], "b", "1" if v else "0", k[3]
    if type(v) is Sbaglio:
        return k[0], "e", str(v), k[3]
    return (k[0], "str", v, k[3]) if type(v) is str else (k[0], "n", repr(v), k[3])


# ------------------------------------------------------------------ di nuovo XML: le righe non toccate sono quelle di prima, lettera per lettera

def _scritto(f: _Foglio) -> str:
    """Il foglio come va nel file. Delle righe cambiate si riscrivono solo le caselle cambiate."""
    sciolte, forme, p = _da_sciogliere(f), f.forme, f.forme.p
    da_dove = f.da_dove if f.da_dove is not None else {r: r for r in f.righe}
    fuori, ultima = [f.testa], 0
    for n in sorted({*da_dove, *f.celle}):
        o, cc = da_dove.get(n), f.celle.get(n)
        spazio, attr, dentro = f.righe[o] if o else (_spazio(f), f.attributi.get(n, ""), None)
        era = f.com_era.get(o, {}) if o else {}
        uguale = cc is era or not cc and not era or cc == era
        if sciolte and uguale and any((n, c) in sciolte for c in era):
            uguale = False
        if n != o and o or not o:
            attr = _con(attr, r=n) if "r" in _attributi(attr) else f' r="{n}"{attr}'
        elif n != ultima + 1 and not _R.search(attr):   # senza numero vale «quella dopo»: ma quella prima adesso e' un'altra
            attr = f' r="{n}"{attr}'
        if not uguale:
            dentro = _caselle_scritte(f, n, o or 0, cc or {}, sciolte)
            attr = _larga(attr, cc)
        elif n != o and dentro:
            dentro = _numerata(f, o, n)
        fuori.append(f"{spazio}<{p}row{attr}/>" if not dentro and (o is None or f.righe[o][2] is None or not uguale) else f"{spazio}<{p}row{attr}>{dentro}{forme.chiude}")
        ultima = n
    return "".join(fuori) + f.coda


def _spazio(f: _Foglio) -> str:
    """Se il file va a capo a ogni riga, anche quelle nuove."""
    return next(iter(f.righe.values()))[0] if f.righe else ""


def _larga(attr: str, cc: dict[int, tuple] | None) -> str:
    """«spans» dice da che colonna a che colonna e' piena la riga: se adesso arriva piu' in la', va detto."""
    m = re.search(r"""\sspans\s*+=\s*+["'](\d{1,5}):(\d{1,5})["']""", attr)
    if not m or not cc or int(m[1]) <= min(cc) and max(cc) <= int(m[2]):
        return attr
    return f'{attr[:m.start()]} spans="{min(int(m[1]), min(cc))}:{max(int(m[2]), max(cc))}"{attr[m.end():]}'


def _da_sciogliere(f: _Foglio) -> set[tuple[int, int]]:
    """Una formula scritta una volta e condivisa da tante caselle: se una sola di quelle si e' mossa o e' cambiata, ognuna riprende la sua, scritta per intero."""
    fuori, verso = set(), {o: n for n, o in f.da_dove.items()} if f.da_dove is not None else None
    for posti in f.gregge.values():
        nuovi = [(verso.get(r) if verso is not None else r, c, f.com_era[r][c][3], r) for r, c in posti]
        if any(n != r or f.celle.get(n, {}).get(c, _VUOTA)[3] != testo for n, c, testo, r in nuovi):
            fuori |= {(n, c) for n, c, _t, _r in nuovi if n}
    return fuori


def _numerata(f: _Foglio, r: int, n: int) -> str:
    """Quello che c'era dentro alla riga «r», lettera per lettera, col numero della riga «n»."""
    dentro = f.righe[r][2] or "" if r in f.righe else ""
    return dentro if r == n else f.forme.posto.sub(lambda m: f"{m[1]}{m[2]}{n}", dentro)


def _caselle_scritte(f: _Foglio, n: int, o: int, cc: dict[int, tuple], sciolte: set) -> str:
    """Quello che va dentro alla riga «n», che prima era la «o» (0 = e' nuova)."""
    da, c1, c2 = f.prestate.get(n, (0, 0, 0))
    era, li = f.com_era.get(o, {}), f.com_era.get(da, {})
    grezze = lru_cache(maxsize=2)(lambda r: dict(zip(f.com_era.get(r, ()), f.forme.sola.findall(_numerata(f, r, n)))))
    fuori, ultima, inizio = [], 0, f'<{f.forme.p}c r="'
    for c in sorted(cc):
        k, t, sua = cc[c], "", da and c1 <= c <= c2
        if sua and c in li and k[3] is None and k[1:] == li[c][1:]:   # viene da un'altra riga, con tutto quello che aveva
            t = grezze(da)[c] if k[0] == li[c][0] else _rivestita(f, grezze(da)[c], k[0])
        elif not sua and c in era and k == era[c] and (n, c) not in sciolte:
            t = grezze(o)[c]
        elif k == _VUOTA and c not in era:
            continue
        t = t or _casella_scritta(f, n, c, k, grezze(o)[c] if c in era else None, era.get(c), (n, c) in sciolte)
        if c != ultima + 1 and not t.startswith(inizio) and "r" not in _attributi(f.forme.intera.match(t)[1]):   # senza posto vale «quella dopo»: ma quella prima adesso e' un'altra
            t = f'{inizio}{lettera(c)}{n}"{t[len(inizio) - 4:]}'
        fuori.append(t)
        ultima = c
    return "".join(fuori)


def _rivestita(f: _Foglio, t: str, s: int) -> str:
    """La stessa casella, con un altro stile."""
    m = f.forme.intera.match(t)
    return f"<{f.forme.p}c{_con(m[1], s=s or None)}{t[m.end(1):]}"


_ALTRI = re.compile(r"\s(?![rst]\s*+=)[\w:]")


def _casella_scritta(f: _Foglio, n: int, c: int, k: tuple, grezza: str | None, era: tuple | None, sciolta: bool) -> str:
    p, (s, t, v, formula) = f.forme.p, k
    m = f.forme.intera.match(grezza) if grezza else None
    stessa = era is not None and formula == era[3] and not sciolta
    altri = {a: b for a, b in _attributi(m[1]).items() if a not in ("r", "s", "t", "vm") and (a != "cm" or stessa and formula is not None)} if m and _ALTRI.search(m[1]) else {}   # «cm», «vm» parlano del contenuto di prima
    attr = f' r="{lettera(c)}{n}"' + (f' s="{s}"' if s else "") + ("" if t == "n" or v is None else f' t="{t}"') + "".join(f' {a}="{_chiudi(b).replace(chr(34), "&quot;")}"' for a, b in altri.items())
    dentro = ""
    if formula is not None:
        vecchia = f.forme.formula.search(m[2] or "") if m else None
        if stessa and vecchia:
            dentro = vecchia[0]
        elif type(formula) is tuple:
            dentro = f"<{p}f{_con(vecchia[1], ref=_detta(formula[1]))}>{_scrivibile(formula[2])}</{p}f>"
        else:
            sempre = ' ca="1"' if vecchia and _vera(_attributi(vecchia[1]).get("ca")) else ""
            dentro = f"<{p}f{sempre}>{_scrivibile(formula)}</{p}f>"
    if v is not None:
        dentro += f"<{p}is>{_segno_testo(p, v)}</{p}is>" if t == "inlineStr" else f"<{p}v>{_scrivibile(v)}</{p}v>"
    return f"<{p}c{attr}>{dentro}</{p}c>" if dentro else f"<{p}c{attr}/>"


def _grande(f: _Foglio) -> None:
    """«dimension»: da che casella a che casella c'e' qualcosa."""
    m = _segno("dimension").search(f.testa)
    if not m or not (piene := [(r, cc) for r, cc in f.celle.items() if cc]):
        return
    z = min(min(cc) for _r, cc in piene), min(r for r, _cc in piene), max(max(cc) for _r, cc in piene), max(r for r, _cc in piene)
    if _attributi(m[2]).get("ref") != _detta(z, True):
        f.testa = f"{f.testa[:m.start()]}<{m[1]}dimension{_con(m[2], ref=_detta(z, True))}{m[3]}>{f.testa[m.end():]}"


def _rifai_all_apertura(libro: _Libro) -> None:
    """Excel rifa' tutti i conti appena apre il file: quelli che qui non sappiamo fare, e per sicurezza anche gli altri."""
    x = libro.testo(libro.pezzo)
    if m := _segno("calcPr").search(x):
        libro.metti(libro.pezzo, f"{x[:m.start()]}<{m[1]}calcPr{_con(m[2], fullCalcOnLoad=1)}{m[3]}>{x[m.end():]}")
        return
    dopo = max((m.end() for nome in ("sheets", "functionGroups", "externalReferences", "definedNames") if (m := _elemento(nome).search(x))), default=0)
    if dopo:
        p = _segno("workbook").search(x)[1]
        libro.metti(libro.pezzo, f'{x[:dopo]}<{p}calcPr fullCalcOnLoad="1"/>{x[dopo:]}')


# ------------------------------------------------------------------ rileggere quello che si e' scritto, con un altro lettore

_NON_TORNA = f"rileggendolo dopo la modifica qualcosa non tornava ({{}}), e l'ho lasciato com'era: {_A_MANO}"


def _ben_scritto(x: bytes) -> bool:
    try:
        expat.ParserCreate().Parse(x, True)
    except expat.ExpatError:
        return False
    return True


def _riletto(libro: _Libro, f: _Foglio, x: bytes) -> None:
    """Il foglio nuovo letto da capo: deve dire quello che ci si aspetta. Le righe che non c'entrano sono uguali lettera per lettera a quelle di prima; le altre le legge un altro lettore, casella per casella."""
    if not _ben_scritto(x):
        raise Errore(_NON_TORNA.format(f.nome))
    t, da_dove, sciolte = x.decode(libro.come[f.pezzo]), f.da_dove if f.da_dove is not None else {r: r for r in f.righe}, _da_sciogliere(f)
    if len(t) < len(f.testa) + len(f.coda) or not t.startswith(f.testa) or not t.endswith(f.coda):
        raise Errore(_NON_TORNA.format(f.nome))
    toccate, senza = {n for n, cc in f.celle.items() if cc is not f.com_era.get(n)}, {n for n, _c in sciolte}
    visti, altre, p = [], [], f.forme.p
    for n, _spazio, attr, dentro in f.forme.righe(t[len(f.testa):len(t) - len(f.coda)]):
        visti.append(n)
        o = da_dove.get(n, 0)
        if n in toccate or n in senza or o != n or f.righe[n][1:] != (attr, dentro):
            gia, resto = _pari_pari(f, n, f.prestate.get(n, (o,))[0], dentro or "") if n not in senza else (0, dentro or "")
            altre.append((n, gia, f"<{p}row{attr}>{resto}{f.forme.chiude}"))
    if visti != sorted({*da_dove, *f.celle}):
        raise Errore(_NON_TORNA.format("le righe"))
    radice, apre = _segno("worksheet").search(f.testa), f.testa[f.testa.rindex("<"):]
    for i in range(0, len(altre), 1000):   # mille alla volta: un foglio intero cosi' occuperebbe troppa memoria
        blocco = altre[i:i + 1000]
        try:
            righe = ElementTree.fromstring(f"{radice[0]}{apre}{''.join(q[2] for q in blocco)}</{p}sheetData></{radice[1]}worksheet>")[0]
        except ElementTree.ParseError as exc:
            raise Errore(_NON_TORNA.format(f.nome)) from exc
        if len(righe) != len(blocco):
            raise Errore(_NON_TORNA.format("le righe"))
        for (n, gia, _r), riga in zip(blocco, righe):
            _riga_riletta(f, n, gia, riga, _attributi(f.righe[o][1] if (o := da_dove.get(n)) else f.attributi.get(n, "")), sciolte)


def _pari_pari(f: _Foglio, n: int, da: int, dentro: str) -> tuple[int, str]:
    """Una riga che ha cambiato posto, o con una casella in piu' in fondo, comincia lettera per lettera come quella di prima: (fino a che colonna, il resto da rileggere)."""
    era = f.com_era.get(da)
    if not era or not dentro.startswith(prima := _numerata(f, da, n)) or set(_NUMERO.findall(prima)) != {str(n)} or any(f.celle[n].get(c) != k for c, k in era.items()):
        return 0, dentro
    return max(era), dentro[len(prima):]


_NUMERO = re.compile(r"""\sr\s*+=\s*+["'][A-Za-z]++(\d++)["']""")


def _riga_riletta(f: _Foglio, n: int, ultima: int, riga: ElementTree.Element, attributi: dict[str, str], sciolte: set) -> None:
    """Le caselle dopo la colonna «ultima»: quelle prima sono gia' state confrontate."""
    spazio, detta, numero = riga.tag[:-3], str(n), conti.numero
    in_c, in_v, in_f, in_is, in_t, in_r = (spazio + q for q in ("c", "v", "f", "is", "t", "r"))
    suoi = {k.rpartition("}")[2]: v for k, v in riga.attrib.items() if k not in ("r", "spans")}
    if riga.get("r", detta) != detta or suoi != {k.rpartition(":")[2]: v for k, v in attributi.items() if k not in ("r", "spans")}:
        raise Errore(_NON_TORNA.format(f"riga {n}"))
    attese = {c: k for c, k in f.celle.get(n, {}).items() if c > ultima and (k[0] or k[2] is not None or k[3] is not None)}
    for e in riga:
        if e.tag != in_c:
            continue
        r, s, t, v, formula, che = e.get("r"), int(e.get("s") or 0), e.get("t", "n"), None, None, ""
        c = ultima + 1 if r is None else numero(r[:-len(detta)]) if r.endswith(detta) and r[:-len(detta)].isalpha() else 0
        if c <= ultima:
            raise Errore(_NON_TORNA.format(f"riga {n}"))
        ultima = c
        for d in e:
            if d.tag == in_v:
                v = d.text or ""
            elif d.tag == in_f:
                formula, che = d.text or "", d.get("t", "normal")
            elif d.tag == in_is:
                v = "".join(q.text or "" for g in d if g.tag in (in_t, in_r) for q in g.iter(in_t))
        k = attese.pop(c, _VUOTA)
        if t in ("str", "inlineStr"):
            v = _SEGRETO.sub(lambda m: chr(int(m[1], 16)), v) if v and "_x" in v else v
        elif v:
            v = v.strip()
        if s != k[0] or k[2] is None and v or k[2] is not None and (t != k[1] or v != k[2] and _a_capo(v or "") != _a_capo(k[2])):
            raise Errore(_NON_TORNA.format(f"casella {lettera(c)}{n}"))
        if (k[3] is None) != (formula is None) or che == "shared" and (n, c) in sciolte or formula is not None and che not in ("shared", "dataTable") and formula != k[3] and _a_capo(formula) != _a_capo(k[3] if type(k[3]) is str else k[3][2]):
            raise Errore(_NON_TORNA.format(f"formula in {lettera(c)}{n}"))
    if attese:
        raise Errore(_NON_TORNA.format(f"riga {n}"))


def _a_capo(t: str) -> str:
    return t.replace("\r\n", "\n").replace("\r", "\n") if "\r" in t else t


def _solo_quello(f: _Foglio, toccate: set[tuple[int, int]], tolte: set[int]) -> bool:
    """Ogni casella di prima e' ancora al suo posto con lo stesso contenuto e lo stesso aspetto, a parte quelle da cambiare e i risultati delle formule. Torna True se sono cambiate le righe o le formule."""
    verso, mosse = {o: n for n, o in f.da_dove.items()} if f.da_dove is not None else None, bool(tolte)
    for o, era in f.com_era.items():
        n = o if verso is None else verso.get(o)
        if n is None:
            if o not in tolte:
                raise Errore(_NON_TORNA.format(f"riga {o}"))
            continue
        adesso, mosse = f.celle.get(n, {}), mosse or n != o
        if adesso is era:
            continue
        for c in era.keys() | adesso.keys():
            k0, k = era.get(c, _VUOTA), adesso.get(c, _VUOTA)
            mosse = mosse or k[3] != k0[3]
            if k != k0 and (n, c) not in toccate and not (k[0] == k0[0] and (k0[3] is not None and k[3] is not None or _dentro_a_una_matrice(f, n, c))):
                raise Errore(_NON_TORNA.format(f"casella {lettera(c)}{n}"))
    vecchie = set(f.com_era) if f.da_dove is None else set(f.da_dove)
    for n, cc in f.celle.items():
        if n not in vecchie and any((n, c) not in toccate for c, k in cc.items() if k != _VUOTA):
            raise Errore(_NON_TORNA.format(f"riga {n}"))
        mosse = mosse or n not in vecchie and any(k[3] is not None for k in cc.values())
    return mosse


def _dentro_a_una_matrice(f: _Foglio, r: int, c: int) -> bool:
    return any(type(k[3]) is tuple and k[3][1][0] <= c <= k[3][1][2] and k[3][1][1] <= r <= k[3][1][3] for cc in f.celle.values() for k in cc.values()) if f.matrici else False


def _chiudi_libro(libro: _Libro, lavori: dict[str, tuple[set, set]]) -> bytes:
    """Dal modello al file. «lavori»: {foglio: (le caselle da cambiare, le righe tolte)}. Poi si riapre tutto."""
    prima_dopo, mosse = 0, False
    for f in libro.fogli:
        if f._celle is None:
            continue
        diverso = f.da_dove is not None or len(f._celle) != len(f.com_era) or any(cc is not f.com_era.get(r) and cc != f.com_era.get(r) for r, cc in f._celle.items())
        if diverso:
            mosse = _solo_quello(f, *lavori.get(f.chiave, (set(), set()))) or mosse
            if f.chiave in lavori:
                _grande(f)
            prima_dopo += sum(1 for cc in f._celle.values() for k in cc.values() if k[1] == "s" and k[2] is not None) - sum(1 for cc in f.com_era.values() for k in cc.values() if k[1] == "s" and k[2] is not None)
        if diverso or f.coda != f.coda_era or f.testa != f.testa_era:
            libro.metti(f.pezzo, _scritto(f))
    libro.scrivi_voci(prima_dopo)
    if libro._stili is not None and libro.pezzo_stili and libro._stili.nuovi:
        libro.metti(libro.pezzo_stili, libro._stili.scritto())
    if any(k[3] is not None for f in libro.fogli if f._celle is not None for cc in f._celle.values() for k in cc.values()):
        _rifai_all_apertura(libro)
        catena = next((p for t, p in libro.suoi.values() if t == "calcChain" and p), "")
        if catena and mosse:
            libro.togli(catena)
    nuovo = libro.richiuso()
    _riaperto(libro, nuovo)
    return nuovo


def _riaperto(libro: _Libro, dati: bytes) -> None:
    """Il file nuovo, riaperto da zero: i pezzi ci sono tutti, quelli non toccati sono uguali byte per byte, quelli cambiati si leggono e dicono quello che devono."""
    try:
        z = zipfile.ZipFile(io.BytesIO(dati))
        voci = {v.filename: v for v in z.infolist()}
        vecchie = {v.filename: v for v in libro.voci if v.filename not in libro.tolti}
        if list(voci) != list(vecchie) or any((voci[n].CRC, voci[n].file_size) != (v.CRC, v.file_size) for n, v in vecchie.items() if n not in libro.nuovi):
            raise Errore(_NON_TORNA.format("i pezzi del file"))
        nuovi = {n: z.read(n) for n in libro.nuovi if n in voci}
    except (zipfile.BadZipFile, zlib.error, ValueError, OSError) as exc:
        raise Errore(_NON_TORNA.format("il file")) from exc
    fogli = {f.pezzo: f for f in libro.fogli if f._celle is not None}
    for nome, x in nuovi.items():
        if nome in fogli:
            _riletto(libro, fogli[nome], x)
        elif not _ben_scritto(x) and (not nome.lower().endswith(".vml") or _ben_scritto(libro.zip.read(nome))):   # i disegni vecchio stile di Excel non sempre sono un XML giusto
            raise Errore(_NON_TORNA.format(nome.rpartition("/")[2]))
    if libro.pezzo_voci in nuovi and libro.nuove_voci:
        ultime = _ultimi_testi(nuovi[libro.pezzo_voci], len(libro.voci_testo) - len(libro.nuove_voci))
        if ultime != [_a_capo(t) for t in libro.nuove_voci]:
            raise Errore(_NON_TORNA.format("i testi"))


def _ultimi_testi(x: bytes, da: int) -> list[str]:
    fuori, quanti, dentro = [], 0, False
    p = expat.ParserCreate()
    p.buffer_text = True

    def apre(nome: str, _a: dict) -> None:
        nonlocal quanti, dentro
        nome = nome.rpartition(":")[2]
        if nome == "si":
            quanti += 1
            if quanti > da:
                fuori.append("")
        dentro = nome == "t"

    def testo(t: str) -> None:
        if dentro and quanti > da:
            fuori[-1] += t

    def chiude(_nome: str) -> None:
        nonlocal dentro
        dentro = False
    p.StartElementHandler, p.EndElementHandler, p.CharacterDataHandler = apre, chiude, testo
    p.Parse(x, True)
    return [_SEGRETO.sub(lambda m: chr(int(m[1], 16)), t) for t in fuori]


# ------------------------------------------------------------------ una richiesta, dall'inizio alla fine

class _Lavoro:
    """Il libro, la richiesta, e che cosa si e' toccato: serve a rifare i conti giusti, a controllare il file nuovo e a raccontare com'e' andata."""

    def __init__(self, libro: _Libro, a: dict):
        self.libro, self.a, self.penna, self.conti = libro, a, _Penna(libro), _Conti(libro)
        self.conti.riempi()
        self.toccate, self.ferme, self.mossa, self.come_e, self.in_ordine, self.colonne, self.parole_sue = set(), set(), None, None, None, {}, {}
        self.righe, self.prima, self.lasciate, self.cambi, self.regole, self.voci, self.altro = [], [], None, None, None, {}, None
        self.tornano = None   # un controllo in piu' sui risultati nuovi, prima di chiudere il file

    def scegli(self) -> tuple[_Foglio, _Tabella | None]:
        self.f, self.t = _scegli(self.libro, self.a)
        f = self.f
        if any(_vera(_attributi(m[2]).get("sheet")) for m in _segno("sheetProtection").finditer(f.coda)):
            raise Errore(f"il foglio «{f.nome}» e' protetto da chi l'ha fatto: per cambiarlo va tolta la protezione (Revisione, Rimuovi protezione foglio), se se ne ha il permesso")
        for g in self.libro.fogli:
            if g._celle is not None:
                g.da_adesso()
        return self.f, self.t

    def metti(self, r: int, c: int, k: tuple | None) -> None:
        """Una casella nuova; None = la svuota, e il suo aspetto resta."""
        if not (0 < r <= RIGHE and 0 < c <= COLONNE):
            raise Errore("il foglio finisce prima: li' non ci sono altre caselle")
        self.f.riga_mia(r)[c] = k if k is not None else (self.f.celle.get(r, {}).get(c, _VUOTA)[0], "n", None, None)
        self.toccate.add((r, c))

    def muovi(self, m: _Mossa) -> None:
        """Le righe si spostano, e tutto quello che le guarda con loro."""
        self.mossa = m
        m.sulle_caselle()
        for g in self.libro.fogli:
            if g._celle is not None:
                g.coda = m.contorno(g, g.coda)
            else:   # non ha formule, e le sue caselle non servono: ma una convalida o un colore possono guardare questo foglio
                x = self.libro.testo(g.pezzo)
                i = max(x.rfind("sheetData>"), x.rfind("sheetData/>"))
                self.libro.metti(g.pezzo, x[:i] + m.contorno(g, x[i:]) if i > 0 else x)
        m.foglio.testa = m.vista(m.foglio.testa)
        _sposta_fuori(m)

    def formula(self, detta: str, r: int, c: int) -> str:
        """«=[Importo]*0,22» → «C5*0.22», controllata: un file con una formula scritta male Excel dice che e' rovinato."""
        amb = _Ambiente(self.libro)
        come, testo = detta.strip()[:200], conti.in_inglese(_con_le_quadre(self.t, detta, amb) if self.t else detta)
        if self.t:
            fisse = "$" if r in self.t.dati else ""   # copiata piu' in basso, la colonna intera resta quella; in un totale no, che poi si copia di lato
            testo = _coi_posti(self.t, testo, lambda d: f"{lettera(d)}{r}", lambda d: f"{lettera(d)}{fisse}{self.t.prima}:{lettera(d)}{fisse}{self.t.fine}")
        try:
            testo = conti.da_scrivere(testo, frozenset(n.upper() for n, _f in amb._nomi))
            m, rif = conti.leggi(testo)
        except Malscritta as exc:
            raise Errore(f"la formula «{come}» non va: {exc}") from exc
        colonne = f". Le colonne sono: {_elenco(self.t.colonne())}" if self.t else ""
        for q in rif:
            suo = q.foglio(self.f.nome)
            if q.dove and suo not in self.libro.tutti:
                raise Errore(f"la formula «{come}» guarda il foglio «{q.dove[:-1]}», che non c'e'. I fogli sono: {_elenco(g.nome for g in self.libro.fogli)}")
            if suo == self.f.chiave and min(q.c1, q.c2) <= c <= max(q.c1, q.c2) and min(q.r1, q.r2) <= r <= max(q.r1, q.r2):
                raise Errore(f"la formula «{come}» guarda la sua stessa casella ({lettera(c)}{r}): girerebbe in tondo")
        for dove, n in m.nomi:
            if amb.nome(n, conti.nome_del_foglio(dove) if dove else self.f.chiave) is None:
                if self.t and not dove and len(n) > 2 and (c2 := _somiglia_a(self.t, n)):   # «=Prezzi*2», e la colonna e' «Prezzo»
                    return self.formula(re.sub(rf"(?<![\w.\[\"']){re.escape(n)}(?![\w.(\]\"'])", lambda _m: f"[{self.t.nomi[c2]}]", detta), r, c)
                raise Errore(f"nella formula «{come}» non so che cos'e' «{n}»" + (f": il nome di una colonna va fra parentesi quadre, [{n}]{colonne}" if self.t else ""))
        for n in m.tabelle:
            if amb.tabella(n, self.f.chiave, c, r) is None and not (self.t and self.t.oggetto and n.partition("[")[0].lower() in ("", self.t.oggetto.nome.lower())):
                raise Errore(f"nella formula «{come}» non trovo «{n}»{colonne}")
        return testo

    # -------------------------------------------------- alla fine

    def finito(self) -> tuple[bytes, dict]:
        f, m = self.f, self.mossa
        semi, gia = {}, set(m.sporche) if m else set()
        for r, c in self.toccate:
            semi.setdefault((f.chiave, c), []).append(r)
            if f.celle[r].get(c, _VUOTA)[3] is not None and (f.chiave, r, c) not in self.ferme:
                gia.add((f.chiave, r, c))
        if gia and f not in self.conti.fogli:   # le prime formule di questo foglio
            self.conti.fogli.append(f)
        esiti = self.conti.dopo(semi, gia, f.chiave if m and (m.quante or m.tolte) else "", self.ferme, m.nomi_sporchi if m else set())
        if self.tornano:
            self.tornano(esiti)
        nuovo = _chiudi_libro(self.libro, {f.chiave: (self.toccate, set(m.tolte) if m else set())})
        dopo = self.come_e() if self.come_e else [self.t.in_parole(r) for r in self.righe[:_ELENCO]]
        in_piu = {"lasciate": self.lasciate} if self.lasciate is not None else {}
        in_piu |= {"cambi": self.cambi} if self.cambi is not None else {}
        in_piu |= {"parole_sue": list(self.parole_sue)[:6]} if self.parole_sue else {}
        in_piu |= self.altro() if self.altro else {}
        return nuovo, {"foglio": f.nome, "righe": self.righe, "prima": self.prima[:_ELENCO], "dopo": dopo[:_ELENCO], "conti": self._conti_cambiati(esiti), "conti_nomi": {c: n for c, n in self.nomi_dei_conti.items() if n},
                       "da_rifare": sum(1 for g in self.conti.fogli for cc in g.celle.values() for k in cc.values() if k[3] is not None and k[2] is None), "colonne": self.t.colonne() if self.t else [], **in_piu}

    def _come_si_chiama(self, g, r: int, c: int) -> str:
        """«Quota per ragazza»: la scritta a sinistra del conto. Senza, un'AI vera ha detto «Prima rata (settembre)», e li' c'era scritto «a gennaio» (1/1/2027)."""
        nei_dati = self.t and g is self.f and self.t.prima <= r <= self.t.fine and r not in self.t.totali   # a sinistra c'e' «Affitto», una voce: il conto accanto alla tabella non e' suo (il quinto ricontrollo, 1/1/2027)
        vicine = [(r, k) for k in sorted((x for x in g.celle.get(r, {}) if x < c and not (nei_dati and self.t.c1 <= x <= self.t.c2)), reverse=True)]
        if not vicine or nei_dati:
            vicine += [(q, c) for q in range(r - 1, max(0, r - 200), -1) if c in g.celle.get(q, {})]
        for q, k in vicine:
            v = g.leggi_valore(g.celle[q][k])
            if isinstance(v, str) and re.search(r"[^\W\d_]{2}", v) and not v.startswith("="):
                return " ".join(v.split())[:50]
        return ""

    def _conti_cambiati(self, esiti: dict) -> list[list[str]]:
        """Le formule col risultato diverso: prima i totali, poi quelle dentro ai dati."""
        self.nomi_dei_conti = {}
        fuori, dati = [], range(self.t.prima, max(self.t.fine, max(self.righe, default=0)) + 1) if self.t else ()
        for (foglio, r, c), v in esiti.items():
            g = self.libro.per_nome[foglio]
            r0 = g.da_dove.get(r) if g.da_dove is not None else r
            k0 = g.prima.get(r0, {}).get(c, _VUOTA) if r0 else _VUOTA
            if v is _IGNOTO or k0[3] is None or k0[2] is None or self.in_ordine and g is self.f and r in self.in_ordine and self.t.c1 <= c <= self.t.c2:
                continue   # mettendo in ordine, i conti dentro ai dati hanno solo cambiato riga
            prima, dopo = (_come_si_legge(g.leggi_valore(k), self.libro.stili.codice(k[0]), self.libro.dal_1904) for k in (k0, g.celle[r][c]))
            if prima != dopo:
                suo = g is self.f
                fuori.append((suo and r in dati and r0 not in self.t.totali and self.t.c1 <= c <= self.t.c2, not suo, r, c, [("" if suo else conti.fra_apici(g.nome) + "!") + f"{lettera(c)}{r}", prima, dopo]))
                if not fuori[-1][0]:   # dentro ai dati la riga si vede gia' intera
                    self.nomi_dei_conti[fuori[-1][-1][0]] = self._come_si_chiama(g, r, c)
        return [q[-1] for q in sorted(fuori, key=lambda q: q[:4])[:_ELENCO]]


# «[Importo]» da solo, non dentro a «Tabella1[Importo]» ne' fra virgolette.
_QUADRE_SOLE = re.compile(r'("(?:[^"]|"")*+"|[\w.\\]++\[(?:[^\[\]]|\[[^\[\]]*+\])*+\]|\[\[(?:[^\[\]]|\[[^\[\]]*+\])*+\])|\[@?\[?([^\[\]"@#]{1,120})\]?\]')


_PASSO = re.compile(r'"(?:[^"]|"")*+"|\'(?:[^\']|\'\')*+\'|[\w.\\]++\[(?:[^\[\]]|\[[^\[\]]*+\])*+\]|\[\[(?:[^\[\]]|\[[^\[\]]*+\])*+\]|\[(?P<riga>@?)\[?(?P<nome>[^\[\]"@#]{1,120})\]?\]|(?P<fun>[^\W\d][\w.]*+)?+(?P<apre>\()|(?P<chiude>\))|(?P<virgola>,)|[\w.]++|\S')
_DI_UNA_COLONNA = frozenset("SUM AVERAGE AVERAGEA MIN MAX MINA MAXA COUNT COUNTA COUNTBLANK PRODUCT SUMSQ MEDIAN MODE MODE.SNGL STDEV STDEV.S STDEV.P STDEVP VAR VAR.S VAR.P VARP".split())   # con un argomento solo
_LA_VOGLIONO = {"COUNTIF": (1,), "SUMIF": (1, 3), "AVERAGEIF": (1, 3), "COUNTIFS": range(1, 256, 2), "RANK": (2,), "RANK.EQ": (2,), "RANK.AVG": (2,), "LARGE": (1,), "SMALL": (1,), "MATCH": (2,), "INDEX": (1,), "LOOKUP": (2, 3), "XLOOKUP": (2, 3), "SUBTOTAL": range(2, 256),
                "PERCENTRANK": (1,), "PERCENTRANK.INC": (1,), "PERCENTILE": (1,), "PERCENTILE.INC": (1,), "QUARTILE": (1,), "QUARTILE.INC": (1,), **dict.fromkeys(("SUMIFS", "AVERAGEIFS", "MAXIFS", "MINIFS"), (1, *range(2, 256, 2)))}


def _coi_posti(t: _Tabella, testo: str, della_riga, intera) -> str:
    """I nomi fra quadre al loro posto. «[Importo]» e' la casella della stessa riga; ma dove una funzione vuole una colonna («SUM([Importo])», il primo posto di «COUNTIF») e' la colonna intera: se no «=[Importo]/SUM([Importo])» farebbe 1 dappertutto. «[@Importo]» e' sempre la riga."""
    pila, nomi, prima = [["", 1, None]], [], ""   # la funzione, a che argomento siamo, dentro a quale altra
    for m in _PASSO.finditer(testo):
        if nomi and nomi[-1][4] is None:   # il nome e' tutto l'argomento, se prima e dopo c'e' una parentesi o una virgola
            nomi[-1][4], nomi[-1][5] = nomi[-1][3] and bool(m["chiude"] or m["virgola"]), nomi[-1][5] or m[0] == ":"
        if m["nome"]:
            nomi.append([m, pila[-1], pila[-1][1], prima in ("(", ","), None, prima == ":"])
        elif m["apre"]:
            pila.append([(m["fun"] or "(").upper(), 1, pila[-1]])
        elif m["chiude"] and len(pila) > 1:
            pila.pop()
        elif m["virgola"]:
            pila[-1][1] += 1
        prima = "(" if m["apre"] else m[0]
    fuori, da = [], 0
    for m, dove, posto, _inizio, solo, da_a in nomi:
        c, tutta = _quale_colonna(t, m["nome"]), False
        if not m["riga"] and not da_a:   # «[Gen]:[Mar]»: da una colonna all'altra, sulla riga
            tutta = solo and (dove[0] in _DI_UNA_COLONNA and dove[1] == 1 or posto in _LA_VOGLIONO.get(dove[0], ()))
            while dove and not tutta:
                if dove[0] == "SUMPRODUCT":
                    tutta = True
                elif dove[0] in _DI_UNA_COLONNA and dove[1] == 1:
                    raise Errore(f"dentro a {dove[0]}(…) «{m['nome']}» puo' voler dire la casella della riga o tutta la colonna: se e' la riga scrivi [@{m['nome']}]; se e' la colonna mettila da sola, {dove[0]}([{m['nome']}]), o usa SUMPRODUCT o SUMIF")
                dove = dove[2]
        fuori += testo[da:m.start()], (intera if tutta else della_riga)(c)
        da = m.end()
    return "".join(fuori) + testo[da:]


def _con_le_quadre(t: _Tabella, v: str, amb: _Ambiente) -> str:
    """«=Prezzo*1,1» → «=[Prezzo]*1,1»: il nome di una colonna si capisce anche senza parentesi quadre. Restano com'erano le parole fra virgolette, le funzioni, gli altri fogli, e i nomi che il libro ha gia'."""
    del_libro = {cambia_parole._liscio(n) for n, _f in amb._nomi}
    nomi = {k: n for c, n in t.nomi.items() if n and re.search(r"[^\W\d_]", n) and not re.search(r'["\[\]#@]', n) and (k := " ".join(cambia_parole._liscio(n).split())) not in ("vero", "falso", "true", "false") and k not in del_libro}
    for k in list(nomi):   # «Q1» e' una colonna, ma anche una casella: se la casella sta qui dentro, vale lei
        if (posto := _posto(k)) and t.c1 <= posto[1] <= t.c2 and posto[0] <= max(t.fine, *t.totali, 0):
            del nomi[k]
    if not nomi or len(v) > 8000:
        return v
    uno = "|".join(re.escape(k).replace("\\ ", r"\s{1,9}") for k in sorted(nomi, key=len, reverse=True))
    cerca = re.compile(rf"""(?<![\w.!:$\]'])(?:({uno})\s{{0,9}}:\s{{0,9}}({uno})|({uno}))(?![\w.!:$\['(]|\s{{1,9}}\()|"(?:[^"]|"")*+"|'(?:[^']|'')*+'|\[(?:[^\[\]]|\[[^\[\]]*+\])*+\]""")
    fuori, da = [], 0
    for m in cerca.finditer(cambia_parole._liscio(v)):
        if m[1] or m[3]:   # «Gen:Mar» sono i mesi, non le colonne GEN e MAR del foglio
            fuori += v[da:m.start()], ":".join(f"[{nomi[' '.join(q.split())]}]" for q in m.groups() if q)
            da = m.end()
    return "".join(fuori) + v[da:]


def _somiglia_a(t: _Tabella, nome: str) -> int:
    try:
        c = _quale_colonna(t, nome)
    except Errore:
        return 0
    return c if (n := t.nomi.get(c)) and not re.search(r'["\[\]#@]', n) and _nudo(n) != _nudo(nome) else 0


def _formula_detta(v) -> bool:
    si = isinstance(v, str) and v.lstrip().startswith("=") and len(v.strip()) > 1
    if si and len(v) > 8000:
        raise Errore("la formula e' troppo lunga: in una casella ne sta una fino a 8.000 caratteri")
    return si


# ---- le formule di un file che nasce adesso (documenti._excel, 25/12/2026): «=B2+*3», «=SOMMA(B2:B5» o «=== Totale ===» scritte come formule, ed Excel all'apertura diceva «contenuto illeggibile»
class _Nascente:
    """Un foglio che ancora non c'e': i nomi delle colonne, e fin dove arrivano i dati. Basta per mettere le caselle al posto dei nomi."""
    oggetto, c1, totali, giorni = None, 1, {}, {}

    def __init__(self, nomi, ultima: int, testa: int = 1, corto: bool = False):
        self.testa, self.cima, self.prima = testa, testa, testa + 1
        self.nomi = {i: re.sub(r"(?<=[aeiouAEIOU])['’](?!\w)", "", str(n or "").strip()) for i, n in enumerate(nomi, 1)}
        self.c2, self.fine, self.ultima, self.dati = max(1, len(self.nomi)), ultima, ultima, range(self.prima, ultima + 1)
        if not corto:   # «Prezzo unitario (€)» nella formula e' «Prezzo unitario»; «Prezzo (netto)» e «Prezzo (lordo)» restano quelli interi
            corti = [" ".join(re.sub(r"\([^()]*\)|[€$£%]", " ", n).split()) for n in self.nomi.values()]
            self.corta = _Nascente([n if [q.lower() for q in corti].count(n.lower()) == 1 else "" for n in corti], ultima, testa, True)

    def colonne(self) -> list[str]:
        return [n for n in self.nomi.values() if n]


def _con_la_parentesi(v: str) -> str:
    """«=SOMMA(B2:B5» → «=SOMMA(B2:B5)», «=SOMMA(B2:B5))» senza quella in piu'. "" = non si capisce dove va: «=(B2+B3*2» sono due conti diversi."""
    aperte, fuori = [], re.sub(r'"[^"]*"', lambda m: '"' + "x" * (len(m[0]) - 2) + '"', v)
    if fuori.count('"') % 2:
        return ""
    for i, x in enumerate(fuori):
        if x == "(":
            aperte.append(i)
        elif x == ")":
            if not aperte:
                return v[:i] + v[i + 1:] if not fuori[i + 1:].strip(" )") else ""
            aperte.pop()
    if not aperte or len(aperte) > 6:
        return ""
    dentro = re.sub(r"\([^()]*\)", "", fuori[aperte[-1] + 1:])
    segni = re.findall(r"[+\-*/^&]", re.split(r";|,(?!\d)|(?<!\d),", dentro)[-1])
    funzione = aperte[-1] > 0 and re.match(r"[\w.]", fuori[aperte[-1] - 1])
    return v.rstrip() + ")" * len(aperte) if dentro.strip() and len(segni) <= (0 if funzione else 1) else ""


def formula_nuova(detta: str, nomi, r: int, c: int, ultima: int, fogli=(), testa: int = 1, del_libro=()) -> str:
    """La formula com'e' giusta per la casella (r, c) di un foglio che nasce adesso: le caselle al posto dei nomi delle colonne («=Prezzo*Quantita'»), la parentesi che manca. Errore = perche' non sta in piedi.
    «del_libro»: i nomi definiti e le tabelle che il file ha gia'."""
    t, perche = _Nascente(nomi, ultima, testa), ""

    def fuori(v: str, che) -> str:   # quello che sta fra virgolette resta com'e'
        return '"'.join(che(x) if i % 2 == 0 else x for i, x in enumerate(v.split('"')))
    v = "=" + fuori(detta.strip().lstrip("= "), lambda x: x.replace("’", "'"))
    if "!" not in v:
        v = fuori(v, lambda x: re.sub(r"(?<=[aeiouAEIOU])'(?!\w)", "", x))   # «Quantita'»
    segni = fuori(v, lambda x: x.translate({ord("×"): "*", ord("÷"): "/", ord("−"): "-", ord("·"): "*"}))
    for prova in dict.fromkeys((v, segni, _con_la_parentesi(segni))):
        if not prova:
            continue
        try:
            return _nata(t, prova, r, c, frozenset(str(x).lower() for x in fogli), frozenset(str(x).lower() for x in del_libro))
        except (Malscritta, Errore) as exc:
            perche = perche or str(exc)
    raise Errore(perche or "non e' una formula")


def _nata(t: _Nascente, v: str, r: int, c: int, fogli: frozenset[str], del_libro: frozenset[str] = frozenset(), volte: int = 0) -> str:
    amb = types.SimpleNamespace(_nomi={})
    testo = conti.in_inglese(_con_le_quadre(t.corta, _con_le_quadre(t, v, amb), amb))
    testo = conti.da_scrivere(_coi_posti(t, testo, lambda d: f"{lettera(d)}{r}", lambda d: f"{lettera(d)}{t.prima}:{lettera(d)}{r - 1 if d == c and r > t.prima else t.fine}"))   # «=SOMMA(Prezzo)» sotto ai prezzi: quelli sopra
    m, rif = conti.leggi(testo)
    for dove, n in m.nomi:
        if n.lower() in del_libro:
            continue
        if not dove and len(n) > 2 and volte < 20 and (d := _somiglia_a(t, n)):   # «=Prezzo*2», e la colonna e' «Prezzo (€)»
            return _nata(t, re.sub(rf"(?<![\w.\[\"']){re.escape(n)}(?![\w.(\]\"'])", lambda _m: f"[{t.nomi[d]}]", v), r, c, fogli, del_libro, volte + 1)
        raise Errore(f"non so che cos'e' «{n}»")
    if manca := next((n for n in m.tabelle if not n.partition("[")[0] or n.partition("[")[0].lower() not in del_libro), ""):
        raise Errore(f"non trovo «{manca}»")
    for q in rif:
        if q.dove and q.foglio("") not in fogli:
            raise Errore(f"guarda il foglio «{q.dove[:-1]}», che in questo file non c'e'")
        if not q.dove and min(q.c1, q.c2) <= c <= max(q.c1, q.c2) and min(q.r1, q.r2) <= r <= max(q.r1, q.r2):   # il totale di «B2:B6» scritto in B6: girerebbe in tondo
            if q.tipo != "zona" or not (q.r1 < r == q.r2 or q.r1 == r == q.r2 and q.c1 < c == q.c2):
                raise Errore(f"guarda la sua stessa casella ({lettera(c)}{r})")
            c2, r2 = (q.c2, r - 1) if q.r1 < r else (c - 1, r)
            testo = re.sub(rf"(?<![\w$!])(\$?{lettera(q.c1)}\$?{q.r1}:)\$?{lettera(q.c2)}\$?{q.r2}(?!\d)", lambda x: f"{x[1]}{lettera(c2)}{r2}", testo)
    return testo


# ------------------------------------------------------------------ le convalide: «in questa colonna ci va solo Si' o No»

def _ammessa(L: _Lavoro, r: int, c: int, k: tuple | None) -> tuple | None:
    """Se quella casella accetta solo certe cose, il valore e' uno di quelli? Le maiuscole si aggiustano; se non c'e', Excel non l'avrebbe accettato e nemmeno noi."""
    if k is None or k[3] is not None:
        return k
    for zone, a, elenco, prima, dopo in _regole(L):
        if not any(z[0] <= c <= z[2] and z[1] <= r <= z[3] for z in zone):
            continue
        severa = _vera(a.get("showErrorMessage")) and a.get("errorStyle", "stop") == "stop"
        if a.get("type") == "list":
            ferma = elenco.startswith('"') or (m := conti.leggi(elenco)) and m[1] and all(q.fc1 and q.fr1 and q.fc2 and q.fr2 for q in m[1]) if _si_legge_bene(elenco) else False
            if not ferma or elenco not in L.voci:   # tremila righe con lo stesso elenco: si legge una volta
                L.voci[elenco] = _voci_ammesse(L, elenco, r, c)
            return _nell_elenco(L, r, c, k, L.voci[elenco], severa)
        if severa and a.get("type") in ("whole", "decimal", "date", "time", "textLength"):
            _nei_limiti(L, r, c, k, a, prima, dopo)
    return k


def _si_legge_bene(formula: str) -> bool:
    try:
        return bool(formula) and (formula.startswith('"') or conti.leggi(formula) is not None)
    except (NonSo, Malscritta):
        return False


def _regole(L: _Lavoro) -> list[tuple]:
    """Le convalide del foglio: (dove valgono, attributi, da dove viene l'elenco, primo limite, secondo)."""
    if L.regole is None or L.regole[0] is not L.f.coda:
        L.regole = L.f.coda, []
        for m in _elemento("dataValidation").finditer(L.f.coda) if "dataValidation" in L.f.coda else ():
            a, dentro = _attributi(m[2]), m[3] or ""
            dice = lambda *nomi: next((_apri(q[2]) for n in nomi if n in dentro and (q := _testi_di(n).search(dentro))), "")  # noqa: E731, B023
            L.regole[1].append(([z for p in (a.get("sqref") or dice("sqref")).split() if (z := _zona(p))], a, dice("formula1", "f"), dice("formula1"), dice("formula2")))
    return L.regole[1]


def _voci_ammesse(L: _Lavoro, formula: str, r: int, c: int) -> list[str]:
    """Le voci di un elenco a discesa, come si leggono. Nessuna = non si sa (le da' un conto)."""
    if formula.startswith('"') and formula.endswith('"') and len(formula) > 1:
        return [v.strip() for v in formula[1:-1].replace('""', '"').split(",")]
    amb = _Ambiente(L.libro)
    try:
        zone = L.conti.zone(amb, (L.f.chiave, r, c), formula)
        m, rif = conti.leggi(formula)
        if len(zone) != 1 or m.funzioni or len(rif) + len(m.nomi) + len(m.tabelle) != 1:
            return []
        g = amb.celle(zone[0][0])[0]
        return [g.si_legge(q, d).strip() for q, d, _v in amb.zona(*zone[0])]
    except (NonSo, Malscritta):
        return []


def _nell_elenco(L: _Lavoro, r: int, c: int, k: tuple, voci: list[str], severa: bool) -> tuple:
    detto = _come_si_legge(L.f.leggi_valore(k), L.libro.stili.codice(k[0]), L.libro.dal_1904).strip()
    for prova in (str, cambia_parole._liscio, _nudo):
        for t in voci:
            if prova(t) and prova(t) == prova(detto):
                return k if t == detto or k[1] not in ("s", "inlineStr") else L.libro.casella_di_testo(k[0], t)
    if voci and severa:
        raise Errore(f"in {lettera(c)}{r} si puo' mettere solo una di queste voci: {_elenco(voci, 40)}. «{detto[:60]}» non c'e'")
    return k


def _nei_limiti(L: _Lavoro, r: int, c: int, k: tuple, a: dict, prima: str, dopo: str) -> None:
    """Un numero fra due limiti scritti li': 1 e 10. Se i limiti li da' un conto non si guarda."""
    v, che = L.f.leggi_valore(k), a["type"]
    n = len(v) if che == "textLength" and type(v) is str else v if type(v) in (int, float) else None
    try:
        x, y = float(prima), float(dopo or prima)
    except ValueError:
        return
    come = a.get("operator", "between")
    va = n is not None and {"between": x <= n <= y, "notBetween": not x <= n <= y, "equal": n == x, "notEqual": n != x, "greaterThan": n > x, "lessThan": n < x, "greaterThanOrEqual": n >= x, "lessThanOrEqual": n <= x}.get(come, True)
    if va and (che != "whole" or float(n).is_integer()):
        return
    x, y = (_data_scritta(q, "dd/mm/yyyy", L.libro.dal_1904) if che == "date" else _data_scritta(q, "h:mm", False) if che == "time" else _generale(q) for q in (x, y))
    parole = {"between": f"fra {x} e {y}", "notBetween": f"non fra {x} e {y}", "equal": f"uguale a {x}", "notEqual": f"diverso da {x}", "greaterThan": f"piu' grande di {x}", "lessThan": f"piu' piccolo di {x}", "greaterThanOrEqual": f"da {x} in su", "lessThanOrEqual": f"fino a {x}"}
    cosa = {"whole": "un numero intero", "decimal": "un numero", "date": "una data", "time": "un'ora", "textLength": "un testo con tante lettere:"}[che]
    raise Errore(f"in {lettera(c)}{r} il foglio accetta solo {cosa} {parole.get(come, '')}, e «{_come_si_legge(v, L.libro.stili.codice(k[0]), L.libro.dal_1904)[:60]}» non va")


# ------------------------------------------------------------------ scrivere in una casella

def _scrivi(L: _Lavoro) -> None:
    a = L.a
    if "valore" not in a:
        raise Errore("manca «valore»: che cosa scrivere (\"\" svuota la casella)")
    v = "" if a["valore"] is None else a["valore"]
    f, t = L.scegli()
    if casella := str(a.get("casella") or "").strip():
        posti = [_casella_detta(f, casella)]
        t = L.t = next((q for q in f.tabelle if q.c1 <= posti[0][1] <= q.c2 and (q.testa or q.prima) <= posti[0][0] <= max(q.fine, *q.totali, 0)), None)
        _non_e_una_riga_nuova(f, *posti[0], v)
    else:
        if not t:
            raise Errore(f"nel foglio «{f.nome}» non trovo una tabella: dimmi la casella, per esempio casella=\"B7\"")
        scelte = _righe_scelte(L, t, False)
        sua = _quale_colonna(t, a["colonna"]) if a.get("colonna") else 0
        posti = [(r, _colonna_dove(t, a, r, sua)) for r in scelte]
    if t and t.testa and _formula_detta(v) and any(r == t.testa for r, _c in posti):   # il totale scritto sopra al titolo della colonna (1/1/2027)
        raise Errore(f"{lettera(posti[0][1])}{t.testa} e' il titolo della colonna «{t.nomi.get(posti[0][1]) or lettera(posti[0][1])}», e un conto li' lo cancellerebbe. Un totale in fondo: che=\"aggiungi\", con la riga nuova. Un conto in ogni riga: che=\"colonna\"")
    righe = L.righe = sorted({r for r, _c in posti})
    L.come_e = lambda: [_in_parole(f, t, r, posti) for r in righe[:_ELENCO]]
    _non_da_sole(L, posti)
    L.prima, erano, spostati = L.come_e(), {}, _di_quanto(L, posti, v)
    for r, c in posti:
        k0 = f.celle.get(r, {}).get(c) or (f.fondo(r, c), "n", None, None)
        k = _da_mettere(L, v, r, c, k0) if spostati is None else spostati[r, c]
        if not f.piena(k0) if k is None else k[3] == k0[3] and (k[3] is not None or _pari(f.leggi_valore(k), f.leggi_valore(k0))):
            continue
        if t and t.oggetto and r == t.testa:
            _nome_nuovo(L, t, c, k)
        erano[r, c] = f.si_legge(r, c) if "hyperlink" in f.coda else ""
        L.metti(r, c, k)
    _indirizzi_nuovi(L, erano)
    if not erano:
        r, c = posti[0]
        gia = f"c'e' gia' scritto «{f.si_legge(r, c)}»" if f.piena(f.celle.get(r, {}).get(c, _VUOTA)) else "non c'e' gia' niente"
        raise GiaCosi(f"nel foglio «{f.nome}», in {_elenco((f'{lettera(c)}{r}' for r, c in posti), 6)}, {gia}: non c'era niente da cambiare")


# ------------------------------------------------------------------ «2 euro in piu'», «il 10% in meno»: un numero che parte da quello che c'e'

_CAMBI = 40   # quanti se ne raccontano, uno per uno
_DI_PIU = re.compile(r"(?:€\s?)?([+\-−x×*/])\s?((?:€\s?)?\d[\d.,'’ ]{0,24}(?:\s?(?:%|€|euro|eur))?)", _I)
_DENARO = re.compile(r"[€$£]|\b(?:prezz|import|cost|tariff|euro|spes|canon|affitt|stipend|sald|listin|pric|amount)\w{0,3}\b")


# «da 50,00 €», «circa 30», «12,00 € al kg», «3 pezzi»: un numero con accanto le sue parole, scritto come testo. Solo queste: in «in attesa di 50 €» la parola non e' del numero.
_CON_LE_SUE_PAROLE = re.compile(
    r"(?P<a>(?:a partire da|da|circa|ca\.?|min(?:imo)?\.?|max\.?|massimo|fino a|from|about|up to|ab|dès|desde|[~≈])? ?)(?P<n>(?:[€$£] ?)?\d[\d.,]{0,20}(?: ?(?:€|\$|£|euro\b))?)"
    r"(?P<d> ?(?:/ ?[^\W\d_]{1,12}|(?:al|alla|allo|a|per|il|la|lo) [^\W\d_]{1,14}|(?:all|l)['’][^\W\d_]{2,10}|cad\.?(?:aun[oa])?|\+ ?iva|iva (?:incl|escl|compr)\w*|circa|kg|g|gr|hg|l|lt|ml|cl|m|cm|mm|km|mq|pz\.?|pezz[oi]|ore|ora|min|minut[oi]|giorn[oi]|mes[ei]|ann[oi]|person[ae]|post[oi]|nott[ei])?)", _I)


def _che_moneta(t: str) -> str:
    return re.sub(r"euros?|eur", "€", "".join(cambia_parole._MONETA.findall(t)).strip().lower())


def _con_le_sue(era, nuovo) -> str | None:
    """«da 50,00 €» e adesso 52,5: «da 52,50 €». None = non c'era un numero con le sue parole, o il valore nuovo ne ha di sue (1/1/2027: il «da» spariva, e nessuno lo diceva)."""
    m = _CON_LE_SUE_PAROLE.fullmatch(era.strip()) if isinstance(era, str) and len(era) < 60 else None
    vecchio = m and cambia_parole._solo_un_importo(m["n"])
    if not vecchio or isinstance(nuovo, bool) or not isinstance(nuovo, (str, int, float)):
        return None
    detto = nuovo.strip() if isinstance(nuovo, str) else _generale(nuovo)
    n = cambia_parole._solo_un_importo(detto)
    sua, nuova = _che_moneta(m["n"]), _che_moneta(detto)
    if not n or nuova and nuova != sua and (sua or m["d"].strip()) or not (m["a"] + m["d"]).strip() and not (sua or "," in vecchio):   # un «12» scritto come testo puo' essere un codice
        return None
    if sua and re.search(r",\d$", n):   # «52,5 €» non si scrive
        n += "0"
    numero = m["n"].replace(vecchio, cambia_parole._scritto_come(vecchio, n), 1) if sua or not nuova else detto
    return m["a"] + numero + m["d"]


def _detto_di_quanto(v) -> tuple[str, Decimal, str] | None:
    """«+2», «-1,50 €», «+10%», «x2»: (il segno, quanto, «euro» o «percento» o «»). None = un valore come un altro, anche «+393331234567»."""
    m = _DI_PIU.fullmatch(v.strip()) if isinstance(v, str) and len(v) < 40 else None
    n = _numero_detto(m[2]) if m else None
    if not n or n[1] == "percento" and m[1] not in "+-−" or not n[1] and len(re.sub(r"\D", "", m[2])) > 7 and not re.search(r"[.,]", m[2]):
        return None
    return {"−": "-", "×": "*", "x": "*", "X": "*"}.get(m[1], m[1]), Decimal(repr(n[0])), n[1]


def _di_quanto(L: _Lavoro, posti: list[tuple[int, int]], v) -> dict[tuple[int, int], tuple] | None:
    """Le caselle col numero spostato, se «v» dice di quanto («+2», «-10%»); None = «v» e' il valore da scrivere. Si fa solo se in tutte c'e' gia' un numero scritto: se no si dice dove non c'e', e che cosa c'e'."""
    quanto = _detto_di_quanto(v)
    if not quanto:
        return None
    f, t, fuori, guai = L.f, L.t, {}, []
    celle = {(r, c): f.celle.get(r, {}).get(c) or (f.fondo(r, c), "n", None, None) for r, c in posti}
    numero = lambda k: k[3] is None and k[1] == "n" and k[2] is not None  # noqa: E731
    if not any(map(numero, celle.values())) and all(k[3] is None for k in celle.values()):   # in una colonna di telefoni «+39» e' un testo
        colonne = {c: _Colonna(t, c) for _r, c in posti} if t else {}
        if colonne and all(q.che == "testo" for q in colonne.values()) and not any(type(x := f.leggi_valore(k)) is str and (_numero_detto(x) or _con_le_sue(x, 1)) for k in celle.values()):
            return None
    L.cambi = []
    for (r, c), k in celle.items():
        try:
            nuova = _ammessa(L, r, c, _spostato(L, k, quanto, t.nomi.get(c, "") if t else "", f"{lettera(c)}{r}"))
        except Errore as exc:
            guai.append((r, str(exc)))
            continue
        fuori[r, c] = nuova
        if len(L.cambi) < _CAMBI:
            L.cambi.append([r, *(_numero_intero(L, q) for q in (k, nuova))])
    if guai:
        dette = "; ".join(che + (f" (riga {r}: {t.in_parole(r)[:120]})" if t else "") for r, che in guai[:_ELENCO]) + (f"; e altre {len(guai) - _ELENCO}" if len(guai) > _ELENCO else "")
        altre = f", o lascia fuori quelle righe: tranne=[{_elenco((chr(34) + f'riga {r}' + chr(34) for r, _q in guai), 40)}]" if len(guai) < len(celle) else ""
        raise Errore(f"«{v.strip()}» cambia un numero che c'e' gia', ma {dette}. Non ho toccato niente: per quelle dimmi il valore giusto (un numero come -5 passalo come numero, non fra virgolette){altre}")
    return fuori


def _spostato(L: _Lavoro, k: tuple, quanto: tuple[str, Decimal, str], nome: str, dove: str) -> tuple:
    """La casella col numero nuovo. Con le percentuali si arrotonda ai decimali che si vedono: due se sono soldi, e mai meno di quelli che il numero aveva."""
    f, (s, t, v, formula), (segno, q, unita) = L.f, k, quanto
    codice = L.libro.stili.codice(s)
    che = _genere(codice)
    if formula is not None:
        guarda = _elenco(dict.fromkeys(str(x) for x in conti.riferimenti(formula)), 4) if type(formula) is str else ""
        raise Errore(f"in {dove} c'e' un conto: ={(formula if type(formula) is str else formula[2])[:160]}, che si rifa' da solo" + (f" quando cambi {guarda}" if guarda else ""))
    if f.piena(k) and t in ("s", "str", "inlineStr") and (nuovo := _spostato_a_parole(str(f.leggi_valore(k)), quanto)):
        return L.libro.casella_di_testo(s, nuovo)
    if v is None or t != "n":
        raise Errore(f"in {dove} c'e' un testo: «{str(f.leggi_valore(k))[:60]}»" if f.piena(k) and t in ("s", "str", "inlineStr") else f"in {dove} c'e' «{_come_si_legge(f.leggi_valore(k), codice)}»" if f.piena(k) else f"{dove} e' vuota")
    letto = _come_si_legge(f.leggi_valore(k), codice, L.libro.dal_1904)
    if che in ("data", "ora", "data e ora", "durata"):
        raise Errore(f"in {dove} c'e' {'una data' if che.startswith('data') else 'un orario'}: {letto}")
    n = Decimal(repr(conti.tondo(float(v))))
    if che == "percento" and unita:
        raise Errore(f"in {dove} c'e' una percentuale ({letto}), e «{segno}{_generale(float(q * 100))}%» puo' voler dire due cose: {_generale(conti.tondo(float((n + (q if segno == '+' else -q)) * 100)))}% o {_generale(conti.tondo(float(n * (1 + (q if segno == '+' else -q)) * 100)))}%. Dimmi il valore nuovo"
                     if unita == "percento" else f"in {dove} c'e' una percentuale ({letto}), non dei soldi")
    if segno == "/" and not q:
        raise Errore("per zero non si puo' dividere")
    if segno in "+-" and unita != "percento":
        passo = q / 100 if che == "percento" and abs(q) >= 1 else q   # «+1» su 22% e' 23%
        nuovo = n + passo if segno == "+" else n - passo
    else:
        nuovo = n * (1 + q if segno == "+" else 1 - q) if unita == "percento" else n * q if segno == "*" else n / q
        nuovo = nuovo.quantize(Decimal(1).scaleb(-_decimali(codice, nome, n)), rounding=ROUND_HALF_UP)
    return L.penna.numero(s, conti.tondo(float(nuovo)))


def _spostato_a_parole(era: str, quanto: tuple[str, Decimal, str]) -> str | None:
    """«da 50,00 €» e «+5%»: «da 52,50 €»."""
    segno, q, unita = quanto
    m = _CON_LE_SUE_PAROLE.fullmatch(era.strip())
    x = _numero_detto(m["n"]) if m and _con_le_sue(era, 1) else None
    if not x or segno == "/" and not q:
        return None
    n = Decimal(repr(x[0]))
    nuovo = n * (1 + (q if segno == "+" else -q)) if unita == "percento" else n * q if segno == "*" else n / q if segno == "/" else n + q if segno == "+" else n - q
    return _con_le_sue(era, conti.tondo(float(nuovo.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))))


def _decimali(codice: str, nome: str, n: Decimal) -> int:
    """A quanti decimali arrotondare un numero che era «n»."""
    che, sezione = _genere(codice), _NON_CONTA.sub("", _sezioni(codice)[0])
    m = re.search(r"\.([0#?]{1,15})", sezione)
    visti = (len(m[1]) if m else 0) + 2 * (che == "percento") if che else 2   # «Generale» li fa vedere tutti
    denaro = re.search(r"[€$£]", codice) or _DENARO.search(cambia_parole._liscio(nome))
    return min(15, max(visti, 2 if denaro else 0, -min(0, n.normalize().as_tuple().exponent)))


def _numero_intero(L: _Lavoro, k: tuple) -> str:
    """Il numero come si legge nella casella; se la casella ne nasconde un pezzo («50 €» per 49,50), tutto."""
    v = L.f.leggi_valore(k)
    if isinstance(v, str):   # «da 52,50 €»
        return v
    letto = _come_si_legge(v, L.libro.stili.codice(k[0]))
    n = _numero_detto(letto)
    return letto if n and _pari(n[0], v) else _generale(v)


def _in_parole(f: _Foglio, t: _Tabella | None, r: int, posti: list[tuple[int, int]]) -> str:
    """La riga com'e'. Fuori da una tabella, solo la casella."""
    if t and r != t.testa:
        return t.in_parole(r)
    return " | ".join(f"{lettera(c)}{r}: {f.si_legge(r, c)[:200] or 'vuota'}" for q, c in posti if q == r)


def _casella_detta(f: _Foglio, detta: str) -> tuple[int, int]:
    """«B7», «Spese!B7», «$B$7». Se e' unita ad altre, vale la prima, come quando ci si clicca sopra."""
    foglio, _s, sola = detta.rpartition("!")
    if foglio and foglio.strip("'").replace("''", "'").lower() != f.chiave:
        raise Errore(f"la casella «{detta}» e' in un altro foglio: qui siamo in «{f.nome}»")
    posto = _posto(sola)
    if not posto and (z := _zona(sola)) and (z[:2] == z[2:] or z in f.unite()):
        posto = z[1], z[0]
    if not posto:
        raise Errore(f"«{detta}» non e' una casella: una casella sola si dice con la lettera e il numero, per esempio B7")
    return next(((r1, c1) for c1, r1, c2, r2 in f.unite() if c1 <= posto[1] <= c2 and r1 <= posto[0] <= r2), posto)


def _non_e_una_riga_nuova(f: _Foglio, r: int, c: int, v) -> None:
    """Scritta una casella alla volta sotto all'ultima riga, una riga nuova resterebbe fuori dai totali, dai colori e dai filtri. Un totale scritto a mano invece va bene."""
    if v == "" or _formula_detta(v) or isinstance(v, str) and _TOTALE.match(v):
        return
    for t in f.tabelle:
        if t.testa and t.dati and r == t.fine + 1 and t.c1 <= c <= t.c2 and not any(f.piena(k) for d, k in f.celle.get(r, {}).items() if t.c1 <= d <= t.c2):
            raise Errore(f"la riga {r} e' la prima libera sotto alla tabella: una riga nuova si mette con che=\"aggiungi\" e «righe», cosi' i totali e i colori la comprendono. Le colonne sono: {_elenco(t.colonne())}")


def _colonna_dove(t: _Tabella, a: dict, r: int, sua: int) -> int:
    f, c = t.foglio, sua
    if not c:   # «Nome | Telefono»: cambiando la riga di Rossi, e' il telefono
        q = a.get("quale")
        _voto, qui = _Parole(q[0] if isinstance(q, (list, tuple)) else q).nella_riga(f, f.celle.get(r, {}), t.c1, t.c2) if q else (0, 0)
        altre = [c for c in range(t.c1, t.c2 + 1) if c != qui]
        if not qui or len(altre) != 1:
            raise Errore(f"manca quale colonna. Le colonne sono: {_elenco(t.colonne())}")
        c = altre[0]
    for c1, r1, c2, r2 in f.unite():
        if c1 <= c <= c2 and r1 <= r <= r2 and (r, c) != (r1, c1):
            raise Errore(f"la casella {lettera(c)}{r} e' unita a {lettera(c1)}{r1}, dove c'e' scritto «{f.si_legge(r1, c1)[:80]}»: se vuoi cambiare quella, dimmi casella=\"{lettera(c1)}{r1}\"")
    return c


def _non_da_sole(L: _Lavoro, posti: list[tuple[int, int]]) -> None:
    """Le caselle che si riempiono tutte insieme (una formula matrice, una tabella pivot) non si cambiano una per una."""
    f = L.f
    for zone, perche in (([z for z, *_x in f.matrici], "c'e' una formula che riempie piu' caselle insieme, e una sola non si puo' cambiare: " + _A_MANO),
                         (_pivot_qui(f), "c'e' una tabella pivot, che si riempie da sola: cambia i dati da cui parte, e poi in Excel premi Aggiorna")):
        for c1, r1, c2, r2 in zone:
            if any(c1 <= c <= c2 and r1 <= r <= r2 for r, c in posti):
                raise Errore(f"in {_detta((c1, r1, c2, r2))} {perche}")


def _da_mettere(L: _Lavoro, v, r: int, c: int, era: tuple) -> tuple | None:
    """La casella nuova. None = va svuotata."""
    f, t = L.f, L.t
    if _formula_detta(v):
        return era[0], "n", None, L.formula(v, r, c)
    if era[3] is not None:
        guarda = _elenco(dict.fromkeys(str(q) for q in conti.riferimenti(era[3])), 4)
        raise Errore(f"in {lettera(c)}{r} c'e' una formula (={era[3][:200]}), e si calcola da sola" + (f": cambia le caselle che guarda ({guarda})" if guarda else "") + ", o dimmi una formula nuova che comincia con =")
    nei_dati = t and t.testa != r and r not in t.totali
    if era[1] in ("s", "str", "inlineStr") and f.piena(era) and (suo := _con_le_sue(prima := str(f.leggi_valore(era)), v)):
        m = _CON_LE_SUE_PAROLE.fullmatch(prima.strip())
        if m and (sue := (m["a"] + m["d"]).strip()):
            L.parole_sue[sue] = None
        if sue or not m or (x := _numero_detto(m["n"])) is None or x != _numero_detto(suo):
            return _ammessa(L, r, c, L.libro.casella_di_testo(era[0], suo))
        v = prima.strip()   # «238,50» scritto come testo, e gli si scrive proprio 238,50: e' per farlo diventare un numero, che la somma conti (1/1/2027)
        if L.libro.stili.xf and L.libro.stili.genere(era[0]) == "testo":   # formato «Testo»: un numero li' dentro resterebbe un testo
            era = (L.libro.stili.con(era[0], "General"), *era[1:])
    s = era[0] if era[0] or not nei_dati or c in f.celle.get(r, {}) else _stile_vicino(t, r, c)
    if nei_dati and c not in L.colonne:   # tremila righe, la stessa colonna
        L.colonne[c] = _Colonna(t, c)
    return _ammessa(L, r, c, L.penna.casella(v, L.colonne[c] if nei_dati else _Colonna.sciolta(f, r, c), s, era))


def _stile_vicino(t: _Tabella, r: int, c: int) -> int:
    """Una casella mai toccata non ha nemmeno i bordi. Se nella riga accanto li ha, e le altre delle due righe sono vestite uguali, prende i suoi."""
    qui = t.foglio.celle.get(r, {})
    for q in (r - 1, r + 1, r - 2, r + 2):
        li = t.foglio.celle.get(q, {}) if t.prima <= q <= t.ultima else {}
        if li.get(c, _VUOTA)[0] and all(k[0] == li[d][0] for d, k in qui.items() if t.c1 <= d <= t.c2 and d in li):
            return li[c][0]
    return 0


_POSTA = re.compile(r"[^\s@<>]{1,64}@[^\s@<>]{1,190}\.[A-Za-z]{2,24}")


def _indirizzi_nuovi(L: _Lavoro, erano: dict[tuple[int, int], str]) -> None:
    """Un'email o un sito su cui si clicca: cambiata la scritta, il clic porterebbe ancora a quello vecchio. Adesso porta al nuovo; se la scritta nuova non e' un indirizzo, non porta piu' da nessuna parte."""
    f, libro = L.f, L.libro
    cartella, _s, nome = f.pezzo.rpartition("/")
    dove = libro.vero(f"{cartella}/_rels/{nome}.rels") if erano and "hyperlink" in f.coda else ""
    if not dove:
        return
    nudo = lambda t: re.sub(r"^(?:mailto:|https?://)", "", urllib.parse.unquote(t).strip().lower()).rstrip("/")  # noqa: E731
    clic = [(_posto(a.get("ref", "")), _suo(a, "id")) for a in (_attributi(m[2]) for m in _segno("hyperlink").finditer(f.coda))]
    quanti, x = collections.Counter(quale for _posto_suo, quale in clic), libro.testo(dove)
    porta = {a.get("Id"): a.get("Target", "") for a in (_attributi(m[2]) for m in _segno("Relationship").finditer(x))}
    nuovi, via = {}, set()
    for posto, quale in clic:
        era = nudo(erano.get(posto, ""))
        if not era or not quale or nudo(porta.get(quale, "")) != era:
            continue   # «clicca qui»: la scritta e l'indirizzo sono due cose diverse
        adesso = f.si_legge(*posto).strip()
        nuovo = "mailto:" + adesso if _POSTA.fullmatch(adesso) else adesso if re.fullmatch(r"https?://[^\s<>\"]+", adesso, _I) else "http://" + adesso if re.fullmatch(r"www\.[^\s<>\"]+", adesso, _I) else ""
        if nuovo and quanti[quale] == 1:
            nuovi[quale] = nuovo
        else:
            via.add(posto)
    if nuovi:
        libro.metti(dove, _ogni(x, "Relationship", lambda a, d: ({"Target": nuovi[a["Id"]]} if a.get("Id") in nuovi else {}, d)))
    if via:
        f.coda = _contati(_ogni(f.coda, "hyperlink", lambda a, d: None if _posto(a.get("ref", "")) in via else ({}, d)), "hyperlinks", "hyperlink")


def _nome_nuovo(L: _Lavoro, t: _Tabella, c: int, k: tuple | None) -> None:
    """Il nome di una colonna di una tabella di Excel sta anche nel pezzo della tabella, e i conti la chiamano cosi': cambiano insieme, se no Excel dice che il file e' rovinato."""
    o, nuovo, i = t.oggetto, "" if k is None else L.f.leggi_valore(k), c - t.oggetto.zona[0]
    if type(nuovo) is not str or not nuovo.strip() or k[3] is not None or len(nuovo) > 255:
        raise Errore("e' il nome di una colonna di una tabella di Excel: non puo' essere vuoto, ne' un numero o una formula")
    if len(o.colonne) != o.zona[2] - o.zona[0] + 1 or nuovo.lower() in (n.lower() for j, n in enumerate(o.colonne) if j != i):
        raise Errore(f"nella tabella c'e' gia' una colonna «{nuovo[:80]}»: due con lo stesso nome non ci possono stare")
    vecchio, o.colonne[i], quale = o.colonne[i], nuovo, iter(range(len(o.colonne)))
    nome = _apri(_scrivibile(nuovo)).replace("\n", "_x000a_")
    L.libro.metti(o.pezzo, _segno("tableColumn").sub(lambda m: f"<{m[1]}tableColumn{_con(m[2], name=nome)}{m[3]}>" if next(quale) == i else m[0], L.libro.testo(o.pezzo)))
    _nei_conti(L.libro, o, vecchio, nuovo)


def _nei_conti(libro: _Libro, o: _Oggetto, vecchio: str, nuovo: str) -> None:
    """«Tabella1[Prezzo]», «[@Prezzo]»: dove le formule dicono il nome vecchio di una colonna, adesso dicono quello nuovo."""
    scritto = re.sub(r"(['#\[\]@])", r"'\1", nuovo)
    lei = lambda t: re.sub(r"'(.)", r"\1", t).strip().lower() == vecchio.lower()  # noqa: E731

    def cambiata(testo: str, suo: bool) -> str:
        def una(m: re.Match) -> str:
            if m["tab"] is None:
                return m[0]
            nome, _q, dentro = m["tab"].partition("[")
            if nome.lower() != o.nome.lower() if nome else not suo:
                return m[0]
            chiocciola, dentro = ("@", dentro[1:-1]) if dentro.startswith("@") else ("", dentro[:-1])
            if lei(dentro):
                return f"{m[0][:len(m[0]) - len(m['tab'])]}{nome}[{chiocciola}{scritto}]"
            return f"{m[0][:len(m[0]) - len(m['tab'])]}{nome}[{chiocciola}{re.sub(r'\[((?:[^\[\]\x27]|\x27.)*+)\]', lambda q: f'[{scritto}]' if lei(q[1]) else q[0], dentro)}]"
        return conti._PEZZO.sub(una, testo) if "[" in testo else testo
    for f in libro.fogli:
        if f._celle is None:
            continue
        c1, r1, c2, r2 = o.zona
        for r in list(f.celle):
            for c, k in list(f.celle[r].items()):
                if type(k[3]) is str and "[" in k[3] and (n := cambiata(k[3], f is o.foglio and c1 <= c <= c2 and r1 <= r <= r2)) != k[3]:
                    f.riga_mia(r)[c] = (*k[:3], n)
        for altra in f.oggetti:
            x = libro.testo(altra.pezzo)
            for nome in ("calculatedColumnFormula", "totalsRowFormula"):
                x = _testi_di(nome).sub(lambda m: m[1] + _chiudi(cambiata(_apri(m[2]), altra is o)) + m[3], x) if nome in x else x  # noqa: B023
            libro.metti(altra.pezzo, x)
    x = libro.testo(libro.pezzo)
    libro.metti(libro.pezzo, _testi_di("definedName").sub(lambda m: m[1] + _chiudi(cambiata(_apri(m[2]), False)) + m[3], x))
    libro.dei_nomi = _nomi(libro.testo(libro.pezzo))

# ------------------------------------------------------------------ tante caselle in una volta: «per ogni bambino telefono e allergie»

_COMPILATE, _DELLE_ALTRE, _NOMI = 60, 40, 200   # quante se ne raccontano


def _compila(L: _Lavoro) -> None:
    """Ogni voce di «righe» e' una riga del foglio, trovata col suo «quale» o con la prima colonna che nomina («Codice»: «A101»), e le caselle da riempire. Una riga che non si trova, o si trova due volte, non ferma le altre."""
    a, f_t = L.a, L.scegli()
    f, t = f_t
    voci = _voci(a.get("righe"))
    if not t:
        raise Errore(f"nel foglio «{f.nome}» non trovo una tabella da compilare: scrivi le caselle una per una, con che=\"scrivi\" e «casella»")
    colonne = {n: _quale_colonna(t, n) for n in dict.fromkeys(n for voce in voci for n in voce if n != "quale")}   # una che non c'e' ferma tutto
    voci = _con_la_chiave_davanti(t, voci, colonne)
    trovate, chi = _righe_delle_voci(t, voci, colonne)
    volute, nominate, non_trovate, ambigue = {}, {}, [], []
    for voce, (righe, altrove) in zip(voci, trovate):
        chiave = next(iter(voce))
        for n in voce:
            if n != "quale" and n != chiave:
                nominate[colonne[n]] = None
        detto = " ".join(str(voce[chiave] if voce[chiave] is not None else "").split()) or f"una riga senza «{chiave}»"
        if not righe:
            righe = _riga_sotto(f, t, voce, chiave, colonne, detto)
        if len(righe) != 1:
            (ambigue.append([detto[:200], righe[:_DELLE_ALTRE]]) if righe else non_trovate.append(detto[:200] + altrove))
            continue
        for n, v in voce.items():
            if n in ("quale", chiave) or v is None or isinstance(v, str) and not v.strip():
                continue
            posto = righe[0], _colonna_dove(t, {"colonna": n}, righe[0], colonne[n])
            if posto in volute and str(volute[posto]).strip() != str(v).strip():
                raise Errore(f"per la riga {posto[0]} ({t.in_parole(posto[0])[:120]}), nella colonna «{t.nomi.get(posto[1]) or lettera(posto[1])}», ci sono due valori diversi: «{str(volute[posto])[:60]}» e «{str(v)[:60]}». Dimmi quale")
            volute[posto] = v
    nuove, gia = _da_compilare(L, volute, bool(a.get("solo_vuote")))
    if not nuove:
        raise GiaCosi(_perche_niente(t, gia, non_trovate, ambigue) + (". Se sono righe nuove da mettere, la stessa chiamata con «che»: «aggiungi»" if non_trovate and not ambigue and all("quale" not in v and len(v) > 1 for v in voci) else ""))
    righe = L.righe = sorted({r for r, _c in nuove})
    L.come_e = lambda: [_in_parole(f, t, r, list(nuove)) for r in righe[:_ELENCO]]
    L.prima, erano = L.come_e(), {(r, c): f.si_legge(r, c) for r, c in nuove}
    for (r, c), k in nuove.items():
        L.metti(r, c, k)
    _indirizzi_nuovi(L, erano)
    nome = lambda c: t.nomi.get(c) or lettera(c)  # noqa: E731

    def altro() -> dict:
        """Alla fine, coi conti rifatti."""
        for q in gia:   # quello che una formula dice adesso, non prima
            q[2] = q[2] if (r := q[0], c := q[4])[1] == 0 else f.si_legge(r, c)[:200] + q[5]
        vuote = [(r, quali) for r in t.dati if r <= t.ultima and (quali := [nome(c) for c in nominate if not f.piena(f.celle.get(r, {}).get(c, _VUOTA))]) and any(f.piena(k) for c, k in f.celle.get(r, {}).items() if t.c1 <= c <= t.c2)]
        come = lambda r: " ".join(x for c in chi if (x := f.si_legge(r, c).strip()))[:120] or t.in_parole(r)[:120]  # noqa: E731
        return {"compilate": [[r, nome(c), erano[r, c][:200], f.si_legge(r, c)[:200]] for r, c in list(nuove)[:_COMPILATE]], "quante": len(nuove), "gia_scritte": [q[:4] for q in gia[:_DELLE_ALTRE]],
                "non_trovate": non_trovate[:_NOMI] + [f"e altre {len(non_trovate) - _NOMI}"] * (len(non_trovate) > _NOMI), "ambigue": ambigue[:_NOMI] + [[f"e altre {len(ambigue) - _NOMI}", []]] * (len(ambigue) > _NOMI), "restano_vuote": [[r, come(r), quali] for r, quali in vuote[:_DELLE_ALTRE]]}
    L.altro = altro


_DI_SOTTO = re.compile(r"(?:sub ?)?total|somma\b|saldo|tot\b|complessiv|in tutto|media\b|(?:resto|resta|restano)\b|rimanenz|differenz|iva\b|sconto|netto|lordo|da (?:pagare|avere|dare)|acconto|avanz|utile|sum\b|grand total|average|balance")


def _riga_sotto(f: _Foglio, t: _Tabella, voce: dict, chiave: str, colonne: dict[str, int], detto: str) -> list[int]:
    """«Totale», sotto ai dati, con la casella ancora vuota: l'utente l'ha preparata per riempirla (2/1/2027: «Totale» restava vuoto, e si aggiungeva una riga doppia). Con dentro qualcosa, anche una formula, non si tocca."""
    if len(detto) < 3 or not _DI_SOTTO.match(" ".join(detto.split()).lower()):   # «Promemoria: benzina, bollo» scritto sotto alla tabella non aspetta la spesa della benzina
        return []
    dati, dove = set(t.dati), colonne.get(chiave)
    uguali = [r for r, cc in f.celle.items() if r > t.ultima and r not in dati and any(" ".join(f.si_legge(r, c).split()).lower().rstrip(" :") == detto.lower().rstrip(" :") for c in ([dove] if dove else cc))]
    if len(uguali) != 1 or uguali[0] > t.ultima + 12:
        return []
    return uguali if all(not f.piena(f.celle[uguali[0]].get(colonne[n], _VUOTA)) for n in voce if n not in ("quale", chiave)) else []


def _voci(righe) -> list[dict]:
    """Le voci di «righe», una per riga del foglio. «quale» puo' essere un elenco: le stesse cose in piu' righe."""
    fuori = []
    for voce in [righe] if isinstance(righe, dict) else righe if isinstance(righe, (list, tuple)) else []:
        if not isinstance(voce, dict) or not voce:
            fuori = []
            break
        voce = {"quale" if str(n).strip().lower() == "quale" else str(n).strip(): v for n, v in voce.items()}
        quali = voce["quale"] if "quale" in voce else None
        for q in quali if isinstance(quali, (list, tuple)) else [quali]:
            fuori.append({"quale": q, **{n: v for n, v in voce.items() if n != "quale"}} if "quale" in voce else voce)
    if not fuori or all(len(voce) < 2 for voce in fuori):
        raise Errore("manca che cosa scrivere: «righe» e' una lista di dizionari, uno per ogni riga del foglio: [{\"quale\": \"Amato Leo\", \"Telefono\": \"333 5550311\"}], o con la colonna dove cercarla per prima: [{\"Codice\": \"A101\", \"Arrivati\": 12}]")
    if len(fuori) > 20_000 or any(isinstance(voce[next(iter(voce))], str) and len(voce[next(iter(voce))]) > 1000 for voce in fuori):
        raise Errore("«righe» e' troppo lungo: dividilo in piu' volte")
    return fuori


_E_UNA_SIGLA = re.compile(r"(?i)^(?:n|n\.|nr\.?|n°|numero|num\.?|id|cod\.?|codice|matricola|targa|progressivo|articolo|rif\.?|riferimento)\b")
_NON_DICE_CHI = re.compile(r"(?i)\b(?:import\w|prezz\w|quot\w|euro|cost\w|total\w|saldo|accont\w|quantit\w+|pezzi|litri|km|kg|ore|ora|orario|et[aà]|anni|tel\w*|cell\w*|note?|stato|pagat\w|presen\w+)\b|€")


def _con_la_chiave_davanti(t: _Tabella, voci: list[dict], colonne: dict[str, int]) -> list[dict]:
    """La riga si cerca con la prima colonna nominata, e un'AI le scrive in ordine sparso: {"Di chi è": "Greta Villa", "Telefono": "…", "Numero": "3"}. Tre oggetti su dieci restavano senza nome (2/1/2027).
    Vale un'altra colonna solo se dice di chi e' la riga (valori tutti diversi, e non un prezzo), se li' c'e' proprio quello, e se un'altra colonna cosi' non la smentisce: «Bassi Rita, 60» non e' la riga di Conti Ugo.
    - In ogni voce una prima diversa: quella che ne trova di piu', se ne trova piu' di meta'. Chi non c'e' resta «non trovato».
    - Sempre la stessa, ma non trova: solo se le trova tutte, e in quelle righe il posto della prima e' ancora vuoto."""
    if not 0 < len(voci) <= 2000 or any("quale" in voce for voce in voci):
        return voci
    prime = collections.Counter(next(iter(voce)) for voce in voci)
    sparse, prima, viste = len(prime) > 1, next(iter(voci[0])), {}

    def colonna(n: str) -> _Valori:
        if n not in viste:
            viste[n] = _Valori(t, colonne[n])
        return viste[n]

    def uguali(n: str, v) -> list[int]:
        detto = " ".join((_generale(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else "" if v is None else str(v)).split())
        return colonna(n).righe(detto, solo_uguali=True) if detto else []

    if not sparse and all(uguali(prima, voce[prima]) for voce in voci):
        return voci
    nomi = sorted({n for voce in voci[:200] for n in voce if n in colonne}, key=lambda n: (-prime[n], colonne[n]))[:12]

    def dice_chi(n: str) -> str:
        """"" = non dice di chi e' la riga; «data»: trova, ma se e' un'altra non smentisce; «si»."""
        testi = {k: rr for k, rr in colonna(n).testi.items() if k}
        if len(testi) < 2 or any(len(rr) > 1 for rr in testi.values()) or _NON_DICE_CHI.search(n):
            return ""
        numeri = colonna(n).numeri
        if sum(map(len, numeri.values())) * 2 <= len(testi):
            return "si"
        if all(_data_o_niente(k) for k in list(testi)[:20]):
            return "data"
        return "si" if _E_UNA_SIGLA.search(n) or all(type(x) is int or float(x).is_integer() for x in numeri) and max(numeri) - min(numeri) == len(numeri) - 1 and min(numeri) in (0, 1) else ""
    come = {n: dice_chi(n) for n in nomi}

    def righe(chiavi: list[str]) -> list[int | None]:
        fuori = []
        for voce, n in zip(voci, chiavi):
            r = rr[0] if come.get(n) and n in voce and len(rr := uguali(n, voce[n])) == 1 else None
            if r is not None and any(c == "si" and altra != n and altra in voce and str(voce[altra] if voce[altra] is not None else "").strip() and t.foglio.piena(t.foglio.celle.get(r, {}).get(colonne[altra], _VUOTA)) and r not in uguali(altra, voce[altra])
                                     for altra, c in come.items()):
                r = None
            fuori.append(r)
        return fuori

    quante = lambda rr: len({r for r in rr if r is not None})  # noqa: E731
    meglio, scelta = quante(righe([next(iter(voce)) for voce in voci])) - 1 if sparse else 0, None   # in ordine sparso, a pari merito vale una colonna sola per tutte
    for n in [n for n in nomi if come[n] and (sparse or n != prima)][:4]:
        q = quante(rr := righe([n] * len(voci)))
        if q <= meglio or sparse and q * 2 <= len(voci) or not sparse and (q < len(voci) or any(t.foglio.piena(t.foglio.celle.get(r, {}).get(colonne[prima], _VUOTA)) for r in rr)):
            continue
        meglio, scelta = q, n
    if not scelta or not sparse and any(rr for rr, _altrove in _righe_delle_voci(t, voci[:200], colonne)[0]):   # «Ferri Ana»: scritta un po' diversa, ma c'e'
        return voci
    return [{scelta: voce[scelta], **voce} if str(voce.get(scelta) if voce.get(scelta) is not None else "").strip() else voce for voce in voci]


def _righe_delle_voci(t: _Tabella, voci: list[dict], colonne: dict[str, int]) -> tuple[list[tuple[list[int], str]], tuple[int, ...]]:
    """(per ogni voce le sue righe, e dove altro sta il nome; le colonne dove stanno i nomi). I nomi si cercano tutti nello stesso posto: se gli altri bambini stanno nella colonna «Bambino», «Rossi Anna» che e' solo fra i genitori non si e' trovata."""
    indice, posti, esiti, della_colonna = None, collections.Counter(), [], {}
    for voce in voci:
        chiave = next(iter(voce))
        v = voce[chiave]
        detto = " ".join((_generale(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else "" if v is None else str(v)).split())
        if not detto:
            esiti.append([])
        elif chiave != "quale":
            c = colonne[chiave]
            if c not in della_colonna:
                della_colonna[c] = _Valori(t, c)
            esiti.append(della_colonna[c].righe(detto))
            posti[c,] += 1
        elif m := _RIGA_N.fullmatch(detto):
            esiti.append([r] if t.prima <= (r := int(m[1])) <= t.fine and r not in t.totali else [])
        elif (_RIGA_DENTRO.search(detto) or "|" in detto or _NOME_E_VALORE.fullmatch(detto)) and (qui := _a_pezzi_se(t, detto)):
            esiti.append(qui)
        else:
            indice, p, qui = indice or _Indice(t), _Parole(v), collections.defaultdict(list)
            for r in indice.da_guardare(p):
                for voto, posto in _dove_lo_dice(t.foglio, p, t.foglio.celle[r], t.c1, t.c2):
                    qui[posto].append((voto, r))
            for posto, rr in qui.items():
                posti[posto] += (10 if p.parole else 5) + max(rr)[0]   # un numero da solo puo' essere anche un prezzo: conta meno di un nome
            esiti.append((p, detto, qui))
    alto = max(posti.values(), default=0)
    pari = sorted((q for q, v in posti.items() if v == alto), key=lambda q: (len(q), q))   # piu' d'una alla pari: valgono tutte, e se le righe sono diverse la voce e' ambigua
    li = lambda posto: any(set(posto) <= set(q) or set(q) <= set(posto) for q in pari)  # noqa: E731
    fuori = []
    for esito in esiti:
        altrove = ""
        if isinstance(esito, tuple):
            p, detto, qui = esito
            sue = [q for posto, rr in qui.items() if li(posto) for q in rr]
            voto = max((v for v, _r in sue), default=0)
            solo = len(p.parole) == 1 and not p.numeri and not p.date and not p.ore   # «Rossi», e c'e' anche «Rossi Mario»: quale dei due?
            esito = sorted({r for v, r in sue if v == voto or voto == 3 and solo and v == 2})
            if len(esito) > 1 and len(detto) <= _SIGLA and len(proprio := [r for r in esito if any(li((col,)) and t.foglio.si_legge(r, col).strip() == detto for col in t.foglio.celle[r])]) == 1:
                esito = proprio   # «B» e «b»: due righe diverse
            if not posti and re.fullmatch(r"\d{1,7}", detto) and t.prima <= int(detto) <= t.fine:   # solo se sono tutti numeri di riga: fra dei codici, un «12» che non c'e' non e' la riga 12
                esito = [int(detto)]
            if qui and not esito:
                altrove = f" (c'e' solo in {_elenco((f'«{t.nomi.get(c) or lettera(c)}»' for c in sorted({c for posto in qui for c in posto})), 3)}, riga {_elenco((str(r) for r in sorted({r for rr in qui.values() for _v, r in rr})), 5)})"
        fuori.append((esito, altrove))
    return fuori, max((q for q in posti if set(pari[0]) <= set(q)), key=len) if pari else ()   # il cognome da solo, o col nome accanto


def _a_pezzi_se(t: _Tabella, detto: str) -> list[int]:
    try:
        return _a_pezzi(t, detto)
    except Errore:
        return []


def _dove_lo_dice(f: _Foglio, p: _Parole, cc: dict[int, tuple], c1: int, c2: int) -> list[tuple[int, tuple[int, ...]]]:
    """In quali colonne quella riga dice quelle parole, e quanto bene: tutte in una casella, o il cognome in una e il nome nell'altra."""
    fuori = []
    for c in cc:
        voto = p.nella_riga(f, cc, c, c)[0] if c1 <= c <= c2 else 0
        if voto and not (voto == 2 and _al_contrario(" ".join(cambia_parole._liscio(f.leggi_valore(cc[c])).split()), p.intera)):
            fuori.append((voto, (c,)))
    if not fuori and p.nella_riga(f, cc, c1, c2)[0] == 1:
        viste, posto = set(), []
        for c, k in cc.items():
            if c1 <= c <= c2 and k[1] in ("s", "str", "inlineStr") and k[2] is not None and (nuove := p.nel_testo(f.leggi_valore(k))[1] - viste):
                viste |= nuove
                posto.append(c)
        fuori = [(1, tuple(posto))] if posto else []
    return fuori


_SIGLA = 3   # quante lettere ha al piu' una sigla: li' maiuscola e minuscola sono due cose diverse. Un nome no: «ROSSI» e «Rossi» restano due righe da scegliere


class _Valori:
    """Che cosa c'e' in una colonna, e in quali righe."""

    def __init__(self, t: _Tabella, c: int):
        f = self.f = t.foglio
        self.c, self.testi, self.numeri, self.sigle = c, collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
        for r in t.dati:
            if (k := f.celle.get(r, {}).get(c)) and k[2] is not None:
                self.testi[" ".join(cambia_parole._liscio(f.si_legge(r, c)).split())].append(r)
                self.sigle[f.si_legge(r, c).strip()].append(r)
                if type(v := f.leggi_valore(k)) in (int, float):
                    self.numeri[v].append(r)

    def righe(self, detto: str, solo_uguali: bool = False) -> list[int]:
        """Prima proprio quello. Se non c'e' e non e' un codice, anche dentro ad altre parole: «Bini» in «Bini Sara». «A101» invece non e' «A101-B»."""
        liscio = cambia_parole._liscio(detto)
        qui = self.testi.get(liscio)
        if qui and len(qui) > 1 and len(detto) <= _SIGLA and len(self.sigle.get(detto, ())) == 1:   # «B» e «b» nella legenda di uno schema sono due colori (2/1/2027)
            return list(self.sigle[detto])
        if not qui and (g := _data_o_niente(detto)):
            qui = self.numeri.get(conti.in_numero(g, self.f.libro.dal_1904))
        if not qui and (n := _numero_detto(detto)):
            qui = self.numeri.get(n[0])
        if qui or solo_uguali or any(x.isdigit() for x in detto):
            return sorted(qui or ())
        p = _Parole(detto)
        voti = {}
        for testo, rr in self.testi.items():
            voto, quali = p.nel_testo(testo)
            voto = voto or int(bool(p.parole) and len(quali) == len(p.parole))
            if voto and not (voto == 2 and _al_contrario(testo, p.intera)):
                voti.setdefault(voto, []).extend(rr)
        return sorted(voti[max(voti)]) if voti else []


def _da_compilare(L: _Lavoro, volute: dict[tuple[int, int], object], solo_vuote: bool) -> tuple[dict[tuple[int, int], tuple], list[list]]:
    """(le caselle nuove, quelle che erano gia' scritte). Un valore che non puo' andare ferma tutto, con tutti i perche': meglio rifare la chiamata che lasciarla a meta'."""
    f, t, nuove, gia, guai = L.f, L.t, {}, [], []
    piene_insieme = [z for z, *_x in f.matrici] + _pivot_qui(f)
    for (r, c), v in volute.items():
        k0 = f.celle.get(r, {}).get(c) or (f.fondo(r, c), "n", None, None)
        detto, adesso = (_generale(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v).strip())[:200], f.si_legge(r, c)[:200]
        conto = f" (si calcola da sola: ={(k0[3] if type(k0[3]) is str else k0[3][2])[:100]})" if k0[3] is not None else ""
        if conto or f.piena(k0) and solo_vuote or any(c1 <= c <= c2 and r1 <= r <= r2 for c1, r1, c2, r2 in piene_insieme):
            gia.append([r, t.nomi.get(c) or lettera(c), adesso + conto, detto, c if conto else 0, conto])
            continue
        if f.piena(k0) and (k0[1] == "n" or k0[1] in ("s", "str", "inlineStr") and _con_le_sue(str(f.leggi_valore(k0)), 1)) and _detto_di_quanto(v):
            guai.append(f"in {lettera(c)}{r} c'e' gia' {adesso}, e «{detto}» puo' voler dire due cose: per cambiarlo di tanto usa che=\"scrivi\", se no passa il numero senza virgolette")
            continue
        try:
            k = _da_mettere(L, v, r, c, k0)
        except Errore as exc:
            guai.append(str(exc) if f"{lettera(c)}{r}" in str(exc) else f"in {lettera(c)}{r}: {exc}")
            continue
        if k is None or k[3] == k0[3] and k[3] is None and _pari(f.leggi_valore(k), f.leggi_valore(k0)):
            gia.append([r, t.nomi.get(c) or lettera(c), adesso, detto, 0, ""])
        else:
            nuove[r, c] = k
    if guai:
        raise Errore("non ho scritto niente, perche' " + "; ".join(guai[:_ELENCO]) + (f"; e altre {len(guai) - _ELENCO}" if len(guai) > _ELENCO else "") + ". Correggi quelle (o toglile) e ripeti la chiamata")
    return nuove, gia


def _perche_niente(t: _Tabella, gia: list[list], non_trovate: list[str], ambigue: list[list]) -> str:
    perche = []
    if gia:
        perche.append(f"{'era' if len(gia) == 1 else 'erano'} gia' {'scritta' if len(gia) == 1 else 'scritte'} " + "; ".join(f"riga {q[0]}, «{q[1]}»: {q[2][:80]}" for q in gia[:_ELENCO]) + (f"; e altre {len(gia) - _ELENCO}" if len(gia) > _ELENCO else ""))
    if non_trovate:
        perche.append(f"non trovo {_elenco((f'«{q[:80]}»' for q in non_trovate), 12)}")
    perche += [f"«{q[:80]}» c'e' in piu' righe ({_elenco((str(r) for r in rr), 12)})" for q, rr in ambigue[:_ELENCO]]
    return f"non ho cambiato niente: {'. '.join(perche) or 'non c’era nessun valore da scrivere'}. Le colonne sono: {_elenco(t.colonne())}"


def _pivot_qui(f: _Foglio) -> list[tuple[int, int, int, int]]:
    """Le zone delle tabelle pivot di quel foglio."""
    return [z for tipo, p in f.libro.legami(f.pezzo).values() if tipo == "pivotTable" and p and (z := _zona((_primo(f.libro.testo(p), "location") or {}).get("ref", "")))]




# ------------------------------------------------------------------ aggiungere righe

_PROGRESSIVI = frozenset("n nr num numero prog progressivo pos posizione id riga ord ordine".split())


def _aggiungi(L: _Lavoro) -> None:
    a = L.a
    f, t = L.scegli()
    if not t:
        _da_zero(L, _senza_trattini(_righe_in_piu(a.get("righe"), 0, True)))
        return
    if t.oggetto and t.oggetto.di_fuori:
        raise Errore(f"la tabella «{t.oggetto.nome}» la riempie un collegamento a un'altra fonte: una riga scritta a mano sparirebbe al prossimo aggiornamento")
    da_dire = _da_riempire(t)
    righe = [q for r in _righe_in_piu(a.get("righe"), len(da_dire)) if (q := _in_colonne(t, r, da_dire)) is not None]
    if not righe:
        raise Errore(f"manca la riga da aggiungere: «righe» e' una lista di righe, ognuna coi valori nell'ordine delle colonne ({_elenco(t.colonne())}) o un dizionario {{colonna: valore}}")
    if len(righe) > 1:   # le righe rimandate con la testata in cima: «ditta | prezzo | scadenza» finiva in fondo al foglio come una ditta (AI vera, 27/12/2026)
        nudo = lambda x: re.sub(r"[\W_]+", " ", str(x)).strip().lower()  # noqa: E731
        righe = [q for q in righe if not (len(q) > 1 and all(isinstance(v, str) and nudo(v) and nudo(v) == nudo(t.nomi.get(c) or "") for c, v in q.items()))] or righe
    dopo = _dopo_quale(t, a.get("quale"))
    gruppo = next((g for g in t.gruppi if g[0] <= dopo <= g[1]), (t.prima, t.ultima, 0)) if dopo else (t.prima, t.ultima, 0)
    in_fondo = not dopo or dopo == gruppo[1]
    modelli = _da_copiare(t, dopo or t.ultima, gruppo[0])
    # Prima i posti: le righe gia' pronte (bordate, col loro numero), poi quelle nuove in fondo.
    colonne = {c: _Colonna(t, c) for c in range(t.c1, t.c2 + 1)}
    tutte_dette, c_erano = righe, _CeGia()
    if a.get("anche_doppie") is not True:
        righe, c_erano = _chi_c_e_gia(L, t, righe, colonne)
    fila = _in_fila(t, colonne, a.get("in_fila"), tutte_dette, righe)
    if not righe:
        _solo_quelle(L, c_erano)
        return
    if a.get("anche_doppie") is not True:
        _gia_ci_sono(t, righe, colonne)
    usate, posti = set(), []
    for q in righe:
        r = _riga_pronta(L, t, q, usate, colonne) if not dopo and t.dati else None
        if r:
            usate.add(r)
        posti.append(r)
    nuove = posti.count(None)
    primo = dopo + 1 if dopo else t.fine + 1
    spinta = nuove and _sotto_c_e_qualcosa(t, primo)
    if spinta:
        try:
            _niente_accanto(t, primo)
        except Errore:   # entrate e uscite una accanto all'altra: se prima del totale ci sono delle righe vuote, si usano quelle
            if dopo or any(f.piena(k) for r in range(primo, primo + nuove) for c, k in f.celle.get(r, {}).items() if t.c1 <= c <= t.c2) or any(r1 < primo + nuove and r2 >= primo and c1 <= t.c2 and c2 >= t.c1 for c1, r1, c2, r2 in f.unite()):
                raise
            spinta = False
    k = primo
    for i, r in enumerate(posti):
        if r is None:
            posti[i], k = k, k + 1
    if posti and max(posti) > RIGHE:
        raise Errore("il foglio e' pieno: altre righe non ci stanno")
    scritte = [_riga_nuova(L, t, q, r, r in usate, modelli[(r - primo) % len(modelli)] if modelli else 0, colonne) for q, r in zip(righe, posti)]
    unite = [z for z in f.unite() if modelli and z[1] == z[3] == modelli[-1] and t.c1 <= z[0]]
    _progressivo(t, posti, usate, scritte, modelli)
    catena = _a_catena(f, t, list(range(gruppo[0], gruppo[1] + 1))) if not in_fondo or max(posti) > gruppo[1] else set()
    attributi = {r: _attributi_da(f, modelli[(r - primo) % len(modelli)]) for r in posti if r not in usate and modelli and (spinta or r not in f.righe)}
    L.muovi(_Mossa(t, da=primo if spinta else 0, quante=nuove if spinta else 0, prima=gruppo[0], ultima=gruppo[1], nuova=max(posti) if in_fondo and max(posti) > gruppo[1] else 0))
    f.attributi.update(attributi)
    for r, caselle in zip(posti, scritte):
        for c, casella in caselle.items():
            if type(casella) is int:   # una colonna che si calcola da sola: la formula di quella riga, ma qui
                m, giusta = casella, f.celle[casella][c]
                casella = (giusta[0] if r not in usate else f.celle.get(r, {}).get(c, giusta)[0], "n", None, _copiatrice(giusta[3])(r - m, 0))
            L.metti(r, c, casella)
    if unite and any(r not in usate for r in posti):
        _uniscile(f, [(c1, r, c2, r) for r in posti if r not in usate for c1, _r1, c2, _r2 in unite])
    if catena and not in_fondo:
        _in_mezzo(L, t, catena, dopo, posti)
    if catena:
        _l_ultimo_saldo(L, t, catena, gruppo[1] if in_fondo else dopo, posti, in_fondo)
    L.righe = posti
    if fila or c_erano:
        giu = lambda r: r + (nuove if spinta and r >= primo else 0)  # noqa: E731
        erano = {(giu(r), c): f.si_legge(giu(r), c) for r, c in c_erano.nuove}
        for (r, c), k in c_erano.nuove.items():
            L.metti(giu(r), c, k)
        L.altro = lambda: {**({"in_fila": fila} if fila else {}), **c_erano.racconto(t, giu, erano)}


def _in_mezzo(L: _Lavoro, t: _Tabella, catena: set[int], dopo: int, posti: list[int]) -> None:
    """Righe messe in mezzo al saldo riga per riga: quella sotto riparte dalle nuove e non da quella di prima, che se no i loro soldi non li conta nessuno (1/1/2027: 20 euro di pane «dopo la luce», e «in cassa» uguale)."""
    f, sotto = t.foglio, max(posti) + 1

    def riparte(q: conti.Rif) -> bool:
        if q.foglio(f.nome) != f.chiave or q.r1 != dopo or q.r2 != dopo or not t.c1 <= q.c1 <= t.c2:
            return False
        q.r1 = q.r2 = sotto - 1
        return True
    for c in catena:
        k = f.celle[sotto][c]
        L.metti(sotto, c, k := (*k[:3], conti.con_riferimenti(k[3], riparte)))
        for r in posti:
            L.metti(r, c, (f.celle.get(r, {}).get(c, k)[0], "n", None, _copiatrice(k[3])(r - sotto, 0)))


def _l_ultimo_saldo(L: _Lavoro, t: _Tabella, catena: set[int], era: int, posti: list[int], in_fondo: bool = True) -> None:
    """«In cassa: =E17», e le righe nuove arrivano alla 20: l'ultimo saldo adesso e' E20 (1/1/2027: il totale in fondo restava quello di prima), anche se chi lo guarda sta in un altro foglio.
    «Dicembre», «Saldo al 31/12/2026» arriva fin dove arrivano le righe nuove di quel periodo: per una spesa di gennaio resta li'. «era»: la riga prima delle nuove; se non sono in fondo, si guardano solo i periodi."""
    f, nuove = t.foglio, sorted(posti)
    fine = nuove[-1] if in_fondo else max(t.dati) + len(nuove)
    del_giorno = next((c for c in range(t.c1, t.c2 + 1) if _giorno_della_riga(f, era, c)), 0)
    ricorre = _che_ricorre(f, catena, era)

    def guarda(g: _Foglio, formula, quali) -> bool:
        return type(formula) is str and any(q.foglio(g.nome) == f.chiave and q.tipo == "casella" and q.c1 in catena and quali(q.r1) for q in conti.riferimenti(formula))

    def adesso(g: _Foglio, r: int, c: int, formula: str) -> int:
        """La riga che deve guardare quella casella."""
        quando = _giorno_della_riga(f, era, del_giorno)
        periodo = _di_che_periodo(t, max(t.fine, fine), g, r, c, quando)
        if periodo is None and not in_fondo:
            return era
        if periodo is None:   # «In cassa», «Saldo attuale». In un altro foglio, se accanto ce n'e' un'altra che guarda un saldo in mezzo e nemmeno lei dice di quando, sono una serie: non si tocca
            serie = g is not f and any(guarda(g, k[3], lambda n: t.prima < n < era) and _di_che_periodo(t, 0, g, q, d, None) is None for q, cc in g.celle.items() for d, k in cc.items())
            return era if serie else nuove[-1]
        if not periodo or not quando or not periodo[0] <= quando <= periodo[1] or not {q.c1 for q in conti.riferimenti(formula) if q.foglio(g.nome) == f.chiave and q.r1 == era} <= ricorre:
            return era
        fin_li = era
        for n in nuove:
            if n != fin_li + 1 or not (q := _giorno_della_riga(f, n, del_giorno)) or q > periodo[1]:
                break
            fin_li = n
        return fin_li
    for g in L.conti.fogli:
        for r, cc in list(g.celle.items()):
            for c, k in list(cc.items()):
                if type(k[3]) is not str or str(era) not in k[3] or g is f and t.testa <= r <= fine and t.c1 <= c <= t.c2 or not guarda(g, k[3], lambda n: n == era) or (qui := adesso(g, r, c, k[3])) == era:
                    continue

                def cambia(q: conti.Rif, qui: int = qui, g: _Foglio = g) -> bool:
                    if q.foglio(g.nome) != f.chiave or q.tipo != "casella" or q.r1 != era or q.c1 not in catena:
                        return False
                    q.r1 = q.r2 = qui
                    return True
                giusta = (*k[:3], conti.con_riferimenti(k[3], cambia))
                if g is f:
                    L.metti(r, c, giusta)
                else:
                    g.riga_mia(r)[c] = giusta
                    L.mossa.sporche.add((g.chiave, r, c))


def _che_ricorre(f: _Foglio, catena: set[int], ultima: int) -> set[int]:
    """Delle colonne «a catena», quelle dove ogni riga riparte dal risultato di quella sopra: il saldo. «Consumo: =B3-B2» guarda sopra, ma ogni riga fa per se'."""
    return {c for c in catena if type(k := f.celle.get(ultima, {}).get(c, _VUOTA)[3]) is str and any(q.foglio(f.nome) == f.chiave and q.c1 == c and q.r1 < ultima for q in conti.riferimenti(k))}


def _giorno_della_riga(f: _Foglio, r: int, c: int, anche_senza_anno: bool = False) -> datetime.date | None:
    """La data scritta in quella casella. «9/10» e basta non dice di che anno e'."""
    k = f.celle.get(r, {}).get(c, _VUOTA)
    v = f.leggi_valore(k)
    if type(v) is str:
        return _data_o_niente(v) if anche_senza_anno or re.search(r"\d{4}|\d[/.-]\d{1,2}[/.-]\d{2}\b", v) else None
    return conti.in_data(int(v), f.libro.dal_1904) if type(v) in (int, float) and 31 < v < 2_900_000 and _specie(f, k) == "data" else None


_UN_PERIODO = frozenset("mese mesi mensile anno annuale trimestre semestre quadrimestre settimana quindicina fine chiusura precedente scorso scorsa prossimo month monthly year quarter week end closing previous last next".split())

_ADESSO = frozenset("adesso oggi ora attuale attualmente corrente now today current".split())


def _di_che_periodo(t: _Tabella, fine: int, g: _Foglio, r: int, c: int, quando: datetime.date | None):
    """Di quando e' il saldo scritto li', da come si chiama: «Dicembre» → (1/12, 31/12), «Saldo al 31/12/2026» → (…, quel giorno). None = non lo dice («In cassa»); False = di un periodo che non si capisce («fine mese»)."""
    f, anno = t.foglio, quando.year if quando else 0
    accanto = g is f and t.testa <= r <= fine and not t.c1 <= c <= t.c2   # un riquadro di fianco alla tabella: le voci della tabella non sono il suo nome
    a_sinistra = next((s for d in sorted((d for d in g.celle.get(r, {}) if d < c and not (accanto and t.c1 <= d <= t.c2)), reverse=True) if (s := g.si_legge(r, d).strip())), "")
    sopra = "" if g is f and t.c1 <= c <= t.c2 else next((s for q in range(r - 1, max(0, r - 200), -1) if (k := g.celle.get(q, {}).get(c)) and k[3] is None and _specie(g, k) in ("testo", "data") and (s := g.si_legge(q, c).strip())), "")
    detto = _periodo(f"{a_sinistra} {sopra}", anno)
    if detto is None and g is not f and _periodo(f.nome, anno) is None:   # «Cassa» di tutto l'anno, e il foglio «Dicembre». Se ogni mese ha il suo foglio, quello dopo riparte sempre dall'ultimo saldo
        suo = _periodo(g.nome, anno or 2000)
        detto = (suo if anno else False) if suo else None
    return detto


def _periodo(detto: str, anno: int):
    parole, anni = _nudo(detto).split(), {int(x) for x in re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", detto)}
    mesi = [i for i, w in enumerate(parole) if w in _MESE]
    try:
        if m := re.search(r"(?<![\d/.-])(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{4}|\d{2}))?(?![\d/.-])", detto):
            return (datetime.date.min, datetime.date(_anno(m[3]) if m[3] else anno, int(m[2]), int(m[1]))) if m[3] or anno else False
        if len({_MESE[parole[i]] for i in mesi}) > 1 or len(anni) > 1:
            return False
        if mesi:
            i = mesi[0]
            suo = next(iter(anni), 2000 + int(parole[i + 1]) if i + 1 < len(parole) and re.fullmatch(r"[2-9]\d", parole[i + 1]) else anno)   # «gen-27»
            if not suo:
                return False
            primo = datetime.date(suo, _MESE[parole[i]], 1)
            if i and re.fullmatch(r"[12]?\d|3[01]", parole[i - 1]) and parole[i - 1] != "0":
                return datetime.date.min, primo.replace(day=int(parole[i - 1]))
            if "inizio" in parole:
                return datetime.date.min, primo - datetime.timedelta(1)
            return primo, (primo + datetime.timedelta(31)).replace(day=1) - datetime.timedelta(1)
        if anni:
            suo = next(iter(anni))
            return datetime.date(suo, 1, 1), datetime.date(suo, 12, 31)
    except (ValueError, OverflowError):
        return False
    if _ADESSO & set(parole):
        return None
    return False if _UN_PERIODO & set(parole) or re.search(r"\b[qt][1-4]\b", " ".join(parole)) else None


# ---- chi nel foglio c'e' gia' (25/12/2026)
# «Da gennaio la piega la faccio pagare 22 euro, aggiornami il listino»: l'AI ha aggiunto una seconda «Piega», e il prezzo di prima e' rimasto. «Aggiungi quelle persone, chi c'e' gia' lascialo com'e'»: «Longo Fabio» e' finito nel foglio
# due volte, con un'altra tessera. Una riga col nome di una che c'e' gia' non e' nuova. Che cosa farne lo dice la richiesta («chi_c_e»: «aggiorna» o «lascia», lo mette il server); se non lo dice, ci si ferma.
_CHI = re.compile(r"(?:cognome|nome|nominativ|name|full name|surname|first name|last name|client|soci[oa]?|alliev|alunn|bambin|pazient|dipendent|collaborator|giocat|atlet|iscritt|person|contatt|contact|fornitor|aziend|ditta|ragione social|prodott|articol|servizi|"
                  r"trattament|piatt|titol|libr|modell|material|attrezz|product|item|service|customer|member|employee|student|patient|supplier|company|title)\w{0,4}\b")
_NATO = re.compile(r"\bnasc|\bnat[oaie]\b|birth|\bdob\b|complean|geburt|naissance|nacim")
_NON_E_UN_FATTO = re.compile(r"iscri|tesser|aggiorn|modific|updat|regist|creat|assun|scad|rinnov|expir|joined|since|visita|certificat|\bdal\b")   # una data della persona, non di quello che e' successo quel giorno
_QUANDO = re.compile(r"\b(?:giorno|data|ora|ore|orario|quando|turno|mese|settimana|periodo|date|day|time|month|week|shift)\b")
_RESTA_SUO = re.compile(r"(?:n|nr|num|numero|id|no|number)|(?:(?:numero|num|n|nr|id|codice|cod|no|number) (?:(?:di|del|della|de|of) )?)?(?:tessera|socio|cliente|matricola|protocollo|pratica|card|member|badge)|cod(?:ice)?|code|codice fiscale|matricola")


class _CeGia:
    """Le righe dette che nel foglio c'erano gia': quali caselle cambiano, quali restano, e chi si lascia com'e'."""

    def __init__(self):
        self.nuove, self.gia, self.lasciate, self.nomi = {}, [], [], {}

    def __bool__(self) -> bool:
        return bool(self.nuove or self.gia or self.lasciate)

    def racconto(self, t: _Tabella, giu, erano: dict) -> dict:
        nome = lambda c: t.nomi.get(c) or lettera(c)  # noqa: E731
        return {"c_erano": [[chi, giu(r)] for chi, r in self.lasciate[:_DELLE_ALTRE]], "corrette": [[giu(r), nome(c), erano[giu(r), c][:200], t.foglio.si_legge(giu(r), c)[:200]] for r, c in list(self.nuove)[:_COMPILATE]],
                "gia_scritte": [[giu(q[0]), *q[1:4]] for q in self.gia[:_DELLE_ALTRE]]}


def _parole_in_fila(v) -> tuple[str, ...]:
    """«Fabio Longo» e «Longo Fabio» sono la stessa persona."""
    return tuple(sorted(_nudo(str(v if v is not None else "")).split()))


class _ChiE:
    """La colonna che dice chi o che cosa e' ogni riga (o le due, cognome e nome), e in che riga sta ognuno. posto = () se nessuna lo dice: una data, dei negozi che tornano."""

    def __init__(self, t: _Tabella, colonne: dict[int, _Colonna]):
        f, self.posto, self.righe, self.per_nome = t.foglio, (), {}, False
        nomi = {c: _nudo(t.nomi.get(c, "")) for c in range(t.c1, t.c2 + 1)}
        testi = [c for c in nomi if colonne[c].che == "testo" and not _DI_UNO_SOLO.fullmatch(nomi[c])]
        chi = [c for c in testi if _CHI.match(nomi[c])]
        due = [next((c for c in chi if re.fullmatch(come, nomi[c])), 0) for come in (r"cognome|surname|last name", r"nome|name|first name")]
        prove = ([tuple(due)] if all(due) else []) + [(c,) for c in chi if not all(due) or c not in due] + [(c,) for c in testi[:1] if c not in chi]
        dati = [r for r in t.dati if t.prima <= r <= t.ultima]
        for posto in prove:
            righe, quante = collections.defaultdict(list), 0
            for r in dati:
                cc = f.celle.get(r, {})
                if v := _parole_in_fila(" ".join(str(f.leggi_valore(k)) for c in posto if (k := cc.get(c)) and k[2] is not None)):
                    righe[v].append(r)
                    quante += 1
            if quante >= (1 if posto[0] in chi else 3) and len(righe) >= 0.9 * quante and quante >= 0.5 * len(dati):
                self.posto, self.righe, self.per_nome = posto, righe, posto[0] in chi
                return

    def chi(self, q: dict[int, object]) -> str:
        return " ".join(" ".join(str(q[c]).split()) for c in self.posto if q.get(c) is not None and str(q[c]).strip()) if self.posto and all(str(q.get(c) if q.get(c) is not None else "").strip() for c in self.posto) else ""


def _chi_c_e_gia(L: _Lavoro, t: _Tabella, righe: list[dict[int, object]], colonne: dict[int, _Colonna]) -> tuple[list[dict[int, object]], _CeGia]:
    """(le righe nuove davvero, quelle che c'erano gia'). Stesso nome e un'altra data di nascita: e' un'altra persona. Lo stesso cliente in un altro giorno: e' un'altra visita."""
    f, a, chi_e, esito = t.foglio, L.a, _ChiE(t, colonne), _CeGia()
    nomi = {c: _nudo(t.nomi.get(c, "")) for c in range(t.c1, t.c2 + 1)}
    codici = [c for c in nomi if _DI_UNO_SOLO.fullmatch(nomi[c])]
    if not chi_e.posto and not codici:
        return righe, esito
    come = a.get("chi_c_e") if a.get("chi_c_e") in ("aggiorna", "lascia") else ""
    nascita = [c for c in nomi if _NATO.search(nomi[c])]
    quando = [c for c in nomi if c not in nascita and c not in chi_e.posto and (colonne[c].che in ("data", "ora") or _QUANDO.search(nomi[c])) and not _NON_E_UN_FATTO.search(nomi[c])]

    def vale(c: int, v):
        """Un valore detto o scritto, da mettere a confronto."""
        if v is None or not str(v).strip():
            return None
        if colonne[c].che in ("data", "ora") or c in nascita:
            m = _momento(v if isinstance(v, str) else v.isoformat()) if isinstance(v, (str, datetime.date)) else None
            o = _ora_detta(v) if isinstance(v, str) and not m else None
            return conti.in_numero(m[0], f.libro.dal_1904) + (m[1] or 0) if m else round(o, 6) if o is not None else round(v, 6) if isinstance(v, (int, float)) else _nudo(str(v))
        n = _numero_detto(v) if isinstance(v, str) else (v, "") if isinstance(v, (int, float)) else None
        return n[0] if n else re.sub(r"\s", "", _nudo(str(v)))
    ancora, dubbi, volute, viste, del_codice = [], [], {}, {}, {}

    def dal_codice(q: dict[int, object]) -> tuple[str, list[int]]:
        """Senza il nome, la riga la dice il codice: «A101»."""
        for c in codici:
            if (v := vale(c, q.get(c))) is None:
                continue
            if c not in del_codice:
                del_codice[c] = collections.defaultdict(list)
                for r in t.dati:
                    if (x := vale(c, f.valore(r, c))) is not None:
                        del_codice[c][x].append(r)
            if len(del_codice[c]) > 1 and len(rr := del_codice[c].get(v, [])) == 1:
                return str(q[c]).strip(), rr
        return "", []
    for q in righe:
        chi = chi_e.chi(q)
        chi, rr = (chi, chi_e.righe.get(_parole_in_fila(chi), [])) if chi else dal_codice(q)
        stesso = lambda r, c: vale(c, f.valore(r, c)) == vale(c, q.get(c))  # noqa: B023, E731
        incerto = ""
        if rr and (n := next((c for c in nascita if vale(c, q.get(c)) is not None), 0)):
            uguali, mute = [r for r in rr if stesso(r, n)], [r for r in rr if vale(n, f.valore(r, n)) is None]
            sicure = uguali or [r for r in mute if any(c not in chi_e.posto and c != n and vale(c, q.get(c)) is not None and stesso(r, c) for c in q)]
            incerto = "" if sicure or not mute else f"senza data di nascita (riga {mute[0]}), e potrebbe essere un'altra persona con lo stesso nome: chiedilo all'utente"
            rr = sicure or mute
        altra_volta = rr and any(vale(c, q.get(c)) is not None and vale(c, f.valore(rr[0], c)) is not None and not stesso(rr[0], c) for c in quando)
        if not rr or quando and (altra_volta and not (come == "aggiorna" and chi_e.per_nome) or not come):   # un appuntamento, una spesa: la stessa persona un'altra volta
            ancora.append(q)
            continue
        cambiano = {c: v for c, v in q.items() if c not in chi_e.posto and v is not None and str(v).strip() and not stesso(rr[0], c)}
        if incerto:
            dubbi.append((chi, rr, {}, f"c'e' gia' {incerto}"))
        elif come == "lascia":
            esito.lasciate.append((chi, rr[0]))
        elif not come and (not cambiano or any(vale(c, q.get(c)) is not None and stesso(rr[0], c) for c in codici)):
            ancora.append(q)   # proprio uguale, o con lo stesso codice: lo dice _gia_ci_sono
        elif len(rr) > 1 or altra_volta or not come:
            dubbi.append((chi, rr, cambiano, "c'e' gia'" if len(rr) == 1 else f"c'e' gia' in {len(rr)} righe"))
        else:
            for c, v in cambiano.items():
                if _RESTA_SUO.fullmatch(nomi[c]) and vale(c, f.valore(rr[0], c)) is not None:   # la tessera di chi c'e' gia' resta la sua
                    esito.gia.append([rr[0], t.nomi.get(c) or lettera(c), f.si_legge(rr[0], c)[:200], str(v)[:200]])
                elif volute.setdefault((rr[0], c), v) is not v and str(volute[rr[0], c]).strip() != str(v).strip():
                    raise Errore(f"per «{chi}» (riga {rr[0]}), nella colonna «{t.nomi.get(c) or lettera(c)}», ci sono due valori diversi: «{str(volute[rr[0], c])[:60]}» e «{str(v)[:60]}». Dimmi quale")
            viste[chi] = rr[0]
            if not cambiano:
                esito.lasciate.append((chi, rr[0]))
    if dubbi:
        _di_chi_parla(t, chi_e, dubbi, len(righe) - len(dubbi))
    if volute:
        esito.nuove, gia = _da_compilare(L, volute, False)
        esito.gia += [q[:4] for q in gia]
    esito.nomi = viste
    return ancora, esito


def _di_chi_parla(t: _Tabella, chi_e: _ChiE, dubbi: list[tuple], altre: int) -> None:
    """C'e' gia', e non si sa se l'utente voleva cambiarla o metterne un'altra uguale: si dicono le due chiamate."""
    una = t.nomi.get(chi_e.posto[0]) if len(chi_e.posto) == 1 else ""   # «Servizio»: «Piega», che con «quale» e' anche «Taglio e piega»
    voci = [{**({una: chi} if una and len(rr) == 1 else {"quale": f"riga {rr[0]}"}), **{t.nomi.get(c) or lettera(c): str(v) for c, v in cambiano.items()}} for chi, rr, cambiano, _come in dubbi[:12] if cambiano]
    raise Errore(_elenco((f"«{chi[:80]}» {come}: riga {rr[0]}, {t.in_parole(rr[0])[:200]}" for chi, rr, _c, come in dubbi), 8) + ". Una riga col suo nome c'e' gia', e una in piu' sarebbe un doppione"
                 + (f". Se l'utente vuole cambiare quella che c'e': {json.dumps({'che': 'compila', 'righe': voci}, ensure_ascii=False)}, con lo stesso «file»" if voci else "")
                 + ". Se e' davvero un'altra, con lo stesso nome: la stessa chiamata con «anche_doppie»: true" + (f". Le altre {altre} sono nuove: aggiungile con una chiamata a parte" if altre else ""))


def _solo_quelle(L: _Lavoro, c_erano: _CeGia) -> None:
    """Tutte quelle da aggiungere c'erano gia': si scrivono solo le caselle cambiate, o niente."""
    f, t, nuove = L.f, L.t, c_erano.nuove
    if not nuove:
        chi = _elenco((f"«{chi[:60]}» (riga {r})" for chi, r in c_erano.lasciate or c_erano.nomi.items()), 12)
        restano = "; ".join(f"riga {q[0]}, «{q[1]}»: {q[2][:80]}" for q in c_erano.gia[:_ELENCO])
        raise GiaCosi(f"nel foglio c'e' gia' {chi}, e non ho aggiunto doppioni" + (f". Restano com'erano {restano}" if restano else ""))
    righe = L.righe = sorted({r for r, _c in nuove})
    L.come_e = lambda: [_in_parole(f, t, r, list(nuove)) for r in righe[:_ELENCO]]
    L.prima, erano = L.come_e(), {(r, c): f.si_legge(r, c) for r, c in nuove}
    for (r, c), k in nuove.items():
        L.metti(r, c, k)
    _indirizzi_nuovi(L, erano)
    L.altro = lambda: {**(d := c_erano.racconto(t, lambda r: r, erano)), "corrette": [], "compilate": d["corrette"], "quante": len(nuove), "invece": "compila"}


# ---- «il numero che viene dopo» (25/12/2026): lo sa il foglio. L'AI contava anche le persone da saltare, e le tessere nuove erano 46, 48, 50 e 51.
_CON_NUMERO = re.compile(r"(\D{0,12}?)(\d{1,9})(\D.{0,12})?")


def _serie(t: _Tabella, c: int) -> tuple[str, str, int, int, bool] | None:
    """La numerazione di quella colonna: (che cosa c'e' prima del numero, dopo, quante cifre, l'ultimo, e' un testo). «A-045» → ("A-", "", 3, 45, True)."""
    f, letti = t.foglio, []
    for r in t.dati:
        k = f.celle.get(r, {}).get(c)
        if r > t.ultima or not k or k[2] is None:
            continue
        v = f.leggi_valore(k)
        m = _CON_NUMERO.fullmatch(v.strip()) if type(v) is str else None
        if k[3] is not None or not m and type(v) is not int:
            return None
        letti.append((m[1], m[3] or "", len(m[2]) if m[2][0] == "0" else 0, int(m[2]), True) if m else ("", "", 0, v, False))
    if len(letti) < 2 or len(set(letti)) < 0.9 * len(letti):
        return None
    ultima = letti[-1]
    simili = [q for q in letti if q[0] == ultima[0] and q[1] == ultima[1] and q[4] == ultima[4]]
    return (ultima[0], ultima[1], max(q[2] for q in simili), max(q[3] for q in simili), ultima[4]) if len(simili) * 2 > len(letti) or len(simili) > 2 else None


def _in_fila(t: _Tabella, colonne: dict[int, _Colonna], detta, tutte: list[dict[int, object]], nuove: list[dict[int, object]]) -> dict | None:
    """Mette i numeri alle righe nuove, se l'utente li ha chiesti in fila (detta = {"nome": «tessera», "dette": [i numeri che ha detto lui]}), o se l'AI li aveva messi in fila contando anche chi c'era gia'."""
    if not nuove or not t.testa:
        return None
    nomi = {c: _nudo(t.nomi.get(c, "")) for c in range(t.c1, t.c2 + 1)}
    buone = [c for c in nomi if (nomi[c] in _PROGRESSIVI or _DI_UNO_SOLO.fullmatch(nomi[c]) or re.match(r"(?:tessera|protocollo|fattura|ricevuta|numero|n|nr|num|card|badge)\b", nomi[c])) and not re.search(r"mail|\bpec\b|iban|iva\b|fiscale", nomi[c])
             and colonne[c].che in ("numero", "testo")]
    detta = detta if isinstance(detta, dict) else {"nome": detta} if isinstance(detta, str) else None
    if detta and (sue := [c for c in buone if set(_radici(str(detta.get("nome") or ""))) & set(_radici(nomi[c]))]):
        buone = sue
    serie = {c: s for c in buone if (s := _serie(t, c))}
    if not serie:
        return None
    c = next(iter(serie))
    pre, post, cifre, ultimo, testo = serie[c]

    def numero(q: dict) -> int | None:
        m = _CON_NUMERO.fullmatch(str(q.get(c) if q.get(c) is not None else "").strip())
        return int(m[2]) if m else None
    dati = [numero(q) for q in tutte]
    if not detta and not (len(nuove) < len(tutte) and all(n is not None for n in dati) and dati == list(range(ultimo + 1, ultimo + 1 + len(dati)))):
        return None
    if detta and any(n in (detta.get("dette") or ()) for n in dati if n is not None):   # «a Verdolini la 60»: quello l'ha detto lui
        return None
    erano = [numero(q) for q in nuove]
    for i, q in enumerate(nuove, ultimo + 1):
        q[c] = f"{pre}{str(i).zfill(cifre)}{post}" if testo else i
    return {"colonna": t.nomi.get(c) or lettera(c), "numeri": [str(q[c]) for q in nuove[:40]], "ultimo": f"{pre}{str(ultimo).zfill(cifre)}{post}", "cambiati": any(n is not None and n != i for i, n in enumerate(erano, ultimo + 1))}


# «Codice», «N. fattura», «Targa», «E-mail»: ne esiste uno solo per riga
_DI_UNO_SOLO = re.compile(r"(?:cod|codice|code|codigo|id|sku|ean|isbn|iban|matricola|matricule|matricula|targa|plate|kennzeichen|immatriculation|e ?mail|mail|pec|partita iva|p ?iva|vat|nif|cif|referenza|reference|referencia|ref|rif|"
                          r"seriale|serial|artikelnummer|art nr|kundennummer|rechnungsnummer|(?:codice|cod|code|codigo|numero|num|n|nr|no|number|id) (?:(?:di|del|della|dell|de|du|do|of|a) )?(?:articolo|prodotto|cliente|fornitore|socio|"
                          r"fiscale|barre|interno|ean|art|fattura|ordine|tessera|pratica|telaio|serie|article|product|customer|client|supplier|invoice|order|serial|item|produit|facture|commande|producto|articulo|factura|pedido|"
                          r"produto|artigo|fatura)|(?:item|product|customer|client|order|invoice|serial|article) (?:id|code|number|no|nr))")
GUARDATE = 5000   # righe del foglio, dal fondo


def _gia_ci_sono(t: _Tabella, righe: list[dict[int, object]], colonne: dict[int, _Colonna]) -> None:
    """Da aggiungere ci sono righe che nel foglio stanno gia'. Un'AI che doveva riempire la colonna «Arrivati» ha aggiunto in fondo gli stessi articoli, coi loro codici: l'ordine finiva coi doppioni (25/12/2026)."""
    f = t.foglio
    dati = [r for r in t.dati if t.prima <= r <= t.ultima][-GUARDATE:]

    def detto(c: int, v):
        if isinstance(v, (datetime.date, datetime.datetime)) or isinstance(v, str) and colonne[c].che == "data":
            m = _momento(v if isinstance(v, str) else v.isoformat())
            return conti.in_numero(m[0], f.libro.dal_1904) + (m[1] or 0) if m else _nudo(str(v))
        n = _numero_detto(v) if isinstance(v, str) else None
        return n[0] if n else _nudo(v) if isinstance(v, str) else v

    def scritto(r: int, c: int):
        v = f.valore(r, c)
        n = _numero_detto(v) if isinstance(v, str) else None
        return n[0] if n else _nudo(v) if isinstance(v, str) else v

    colonna, uno_solo = {}, {}   # {colonna: {valore: [righe]}}, letta una volta sola
    def dove(c: int, v) -> list[int]:
        if c not in colonna:
            colonna[c] = {}
            for r in dati:
                if (x := scritto(r, c)) is not None and x != "" and not isinstance(x, Sbaglio):
                    colonna[c].setdefault(round(x, 6) if type(x) in (int, float) else x, []).append(r)
            uno_solo[c] = bool(_DI_UNO_SOLO.fullmatch(_nudo(t.nomi.get(c, "")))) and len(colonna[c]) > 1 and all(len(q) == 1 for q in colonna[c].values())
        return colonna[c].get(round(v, 6) if type(v) in (int, float) else v, [])

    doppie, uguali = [], 0
    for q in righe:
        piene = {c: detto(c, v) for c, v in q.items() if v is not None and str(v).strip() and not _formula_detta(v)}
        if not piene:
            continue
        trovate = [dove(c, v) for c, v in piene.items()]
        tutte = set(trovate[0]).intersection(*trovate[1:]) if len(piene) > 1 or t.c1 == t.c2 else set()
        if tutte:
            doppie.append((q, max(tutte)))
            uguali += 1
            continue
        for c, v in piene.items():
            r = next(iter(dove(c, v)), 0) if uno_solo.get(c) or c in colonna and uno_solo[c] else 0
            altro_giorno = r and any(colonne[d].che == "data" and scritto(r, d) not in (None, "", w) for d, w in piene.items() if d != c)   # lo stesso articolo, consegnato un'altra volta
            if r and not altro_giorno and not _solo_numerata(t, r, _costanti(t, r)):
                doppie.append(({c: q[c]}, r))
                break
    if not doppie:
        return
    chi = _elenco(f"{' | '.join(str(v)[:40] for v in list(q.values())[:4] if v is not None and str(v).strip())} (riga {r})" for q, r in doppie[:12])
    resta = len(righe) - len(doppie)
    raise Errore((f"{len(doppie)} delle {len(righe)} righe da aggiungere ci sono gia'" if resta else "queste righe ci sono gia'" if len(doppie) > 1 else "questa riga c'e' gia'") + f" nel foglio: {chi}"
                 + (". Per scrivere nelle loro caselle non si aggiungono: ripeti con «che»: «compila» e le stesse «righe»" if uguali < len(doppie) else "")
                 + (f". Le altre {resta} sono nuove: aggiungi solo quelle" if resta else "") + ". Solo se l'utente le vuole davvero due volte, ripeti con «anche_doppie»: true")


def _righe_in_piu(righe, quante: int, tutte: bool = False) -> list:
    """Le righe dette, una per una: liste, dizionari, o testi coi valori divisi da tab, | o ;. «tutte»: in un foglio che nasce adesso restano anche quelle vuote e quelle di trattini, che nelle formule sono
    contate: senza, «=SOMMA(B4:B6)» sotto a una riga vuota lasciava fuori una voce (1/1/2027)."""
    if isinstance(righe, dict):
        righe = [righe]
    if isinstance(righe, str):
        righe = [_pezzi_di(r, quante) or [r] for r in righe.splitlines()] if tutte else [r for r in righe.splitlines() if r.strip()]
    if not isinstance(righe, (list, tuple)) or not righe:
        return []
    dette = [r for r in righe if not (tutte and isinstance(r, str) and not r.strip())]
    if not any(isinstance(r, (list, tuple, dict)) for r in righe) and quante != 1 and not all(isinstance(r, str) and (len(dette) > 1 or quante > 1) and _pezzi_di(r, quante) for r in dette):
        righe = [list(righe)]   # una riga sola, senza la sua lista intorno
    fuori = []
    for r in righe:
        r = _pezzi_di(r, quante) or [r] if isinstance(r, str) else [r] if not isinstance(r, (list, tuple, dict)) else r
        piena = any(x is not None and str(x).strip() for x in (r.values() if isinstance(r, dict) else r))
        if tutte or piena and not _di_trattini(r):
            fuori.append(r if piena else [])
    while fuori and not fuori[-1]:
        fuori.pop()
    dizionari = any(isinstance(r, dict) for r in fuori)
    return [r or ({} if dizionari else []) for r in fuori]


def _di_trattini(r) -> bool:
    """«---|---», la riga sotto ai nomi di una tabella scritta a mano."""
    return bool(r) and not isinstance(r, dict) and all(isinstance(x, str) and re.fullmatch(r"\s*:?-{2,}:?\s*", x) for x in r)


def _senza_trattini(righe: list) -> list:
    """Via le righe di trattini. Chi ha scritto le formule di solito le ha contate, e allora i riferimenti salgono con le righe; se no sono gia' giusti. Lo dicono le formule: «=B5*C5» guarda la sua riga, «=SOMMA(B3:B5)» finisce in quella sopra."""
    via = [r for r, v in enumerate(righe, 1) if _di_trattini(v)]
    if not via:
        return righe
    sale, contate = lambda r: r - bisect.bisect_left(via, r), 0  # noqa: E731
    rif = lambda v: [q for q in conti.riferimenti(v) if not q.dove and q.tipo in ("casella", "zona")] if _formula_detta(v) else []  # noqa: E731
    for r, valori in enumerate(righe, 1):
        su = next((q for q in range(r - 1, 0, -1) if q not in via), 0) if r > via[0] else 0
        for c, v in enumerate(valori if su and not isinstance(valori, dict) else (), 1):
            for q in rif(v):
                if q.r1 != q.r2:
                    contate += (q.r2 in (su, r - 1)) - (q.r2 == sale(r) - 1)
                elif q.c1 != c:
                    contate += (q.r1 == r) - (q.r1 == sale(r))

    def su_di(q: conti.Rif) -> bool:
        if q.dove or q.tipo not in ("casella", "zona"):
            return False
        q.r1, q.r2 = sale(q.r1), sale(q.r2) - (q.r1 != q.r2 and q.r2 in via)
        return True
    return [[conti.con_riferimenti(v, su_di) if contate >= 0 and _formula_detta(v) else v for v in valori] if isinstance(valori, (list, tuple)) else valori for r, valori in enumerate(righe, 1) if r not in via]


def _pezzi_di(t: str, quante: int) -> list[str] | None:
    """«25/12/2026; Conad; 45,90» → tre valori. None = e' un valore solo."""
    for segno in ("\t", "|", ";"):
        if segno in t:
            pezzi = [p.strip() for p in (t.strip().strip("|") if segno == "|" else t.strip(" \n").rstrip(";") if segno == ";" else t).split(segno)]
            return pezzi if len(pezzi) > 1 else None
    pezzi = [p.strip() for p in re.split(r",\s", t)]
    return pezzi if len(pezzi) > 1 and len(pezzi) == quante else None


def _in_colonne(t: _Tabella, r, da_dire: list[int]) -> dict[int, object] | None:
    """La riga detta, come {colonna: valore}. None = era di nuovo la riga dei nomi."""
    if isinstance(r, dict):
        fuori = {}
        for nome, v in r.items():
            c = _quale_colonna(t, nome)
            if c in fuori:
                raise Errore(f"«{nome}» e un altro nome vanno tutti e due nella colonna {lettera(c)} «{t.nomi[c]}»: le colonne sono {_elenco(t.colonne())}")
            fuori[c] = v
        return fuori
    valori = list(r)
    if t.testa and len(valori) > 1 and [_nudo(str(v)) for v in valori] == [_nudo(t.nomi[c]) for c in range(t.c1, t.c2 + 1)][:len(valori)]:
        return None
    tutte = [c for c in range(t.c1, t.c2 + 1) if t.nomi.get(c) or not t.testa]
    dove = da_dire if len(valori) <= len(da_dire) else tutte
    while len(valori) > len(dove) and (valori[-1] is None or not str(valori[-1]).strip()):
        valori.pop()
    if len(valori) > len(tutte) or len(da_dire) < len(valori) < len(tutte):
        calcolate = [t.nomi.get(c) or lettera(c) for c in tutte if c not in da_dire]
        raise Errore(f"i valori sono {len(valori)}, e le colonne da riempire {len(da_dire)}: {_elenco(t.nomi.get(c) or lettera(c) for c in da_dire)}" + (f" ({_elenco(calcolate)}: si calcola da sola)" if len(calcolate) == 1 else f" ({_elenco(calcolate)}: si calcolano da sole)" if calcolate else "")
                     + ". Per non sbagliare passa un dizionario {colonna: valore}")
    _nell_ordine(t, dove, valori)
    return dict(zip(dove, valori))


def _che_e(v) -> str:
    """Un valore detto, a occhio: «data», «numero», «testo», «» = niente."""
    if v is None or isinstance(v, str) and not v.strip():
        return ""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return "numero"
    if isinstance(v, (datetime.date, datetime.datetime)) or isinstance(v, str) and _data_o_niente(v.strip()) or isinstance(v, str) and v.strip().lower() in _VICINI:
        return "data"
    return "numero" if isinstance(v, str) and _numero_detto(v) else "testo"


def _nell_ordine(t: _Tabella, dove: list[int], valori: list) -> None:
    """Una lista di valori va nell'ordine delle colonne. Il nome del negozio sotto «Data» e la data sotto «Negozio» vuol dire che l'ordine e' un altro."""
    fuori_posto, orfani = [], []
    for c, v in zip(dove, valori):
        vuole, e = _Colonna(t, c), _che_e(v)
        che = {"percento": "numero", "ora": ""}.get(vuole.che, vuole.che)
        if e and che in ("data", "numero") and e != che and not vuole.con_testi and not _formula_detta(v):
            fuori_posto.append((che, c, v))
        elif e in ("data", "numero") and che == "testo" and not any(_che_e(x) == e for x in vuole.testi[-20:]):
            orfani.append(e)
    if any(che in orfani or any(_che_e(v) == che for q, _c, v in fuori_posto if q != che) for che, _c, _v in fuori_posto):
        _che, c, v = fuori_posto[0]
        raise Errore(f"i valori non sono nell'ordine delle colonne: «{str(v)[:60]}» finirebbe sotto «{t.nomi.get(c) or lettera(c)}». L'ordine e': {_elenco(t.nomi.get(d) or lettera(d) for d in dove)}. Per non sbagliare passa un dizionario {{colonna: valore}}")


def _dopo_quale(t: _Tabella, quale) -> int:
    """La riga dopo cui va quella nuova; 0 = in fondo ai dati."""
    if quale not in (None, "", []):
        r = _righe_dette(t, quale, False, True)[0]
        if not t.prima <= r <= t.ultima or r in t.totali:
            raise Errore(f"dopo la riga {r} non si puo': i dati vanno dalla riga {t.prima} alla {t.ultima}")
        return 0 if r == t.ultima and not t.gruppi else r
    if t.gruppi:
        raise Errore(f"i dati sono divisi in {len(t.gruppi)} parti, ognuna col suo totale: " + "; ".join(f"righe {a}-{b}, totale alla {c}" for a, b, c in t.gruppi[:8]) + f". Dimmi dopo quale riga va, con «quale»: per esempio «riga {t.gruppi[-1][1]}»")
    return 0


def _da_copiare(t: _Tabella, ultima: int, prima: int) -> list[int]:
    """Le righe da cui le nuove prendono l'aspetto: l'ultima; se i colori sono alternati, le ultime due, che si danno il cambio."""
    if ultima < prima:
        return []
    stili = lambda r: [t.foglio.celle.get(r, {}).get(c, _VUOTA)[0] for c in range(t.c1, t.c2 + 1)]  # noqa: E731
    if ultima - 2 >= prima and stili(ultima) != stili(ultima - 1) and stili(ultima) == stili(ultima - 2) and (ultima - 3 < prima or stili(ultima - 1) == stili(ultima - 3)):
        return [ultima - 1, ultima]
    return [ultima]


def _attributi_da(f: _Foglio, modello: int) -> str:
    """Gli attributi di una riga nuova: quelli della riga che copia, senza il numero e senza «nascosta». L'altezza solo se e' decisa a mano, o se e' quella di tutte."""
    if modello not in f.righe:
        return ""
    attr, sopra = f.righe[modello][1], _attributi(f.righe[modello - 1][1]) if modello - 1 in f.righe else {}
    a = _attributi(attr)
    via = {k: None for k in ("r", "hidden", "collapsed", "spans") if k in a}
    if "ht" in a and not _vera(a.get("customHeight")) and a["ht"] != sopra.get("ht"):
        via["ht"] = None
    return _con(attr.rstrip(), **via)


def _riga_pronta(L: _Lavoro, t: _Tabella, valori: dict[int, object], usate: set[int], colonne: dict[int, _Colonna]) -> int | None:
    """Una riga gia' preparata dove mettere questi valori: quella col giorno giusto e il resto vuoto («25/12» in un calendario), o la prima libera. None = va fatta."""
    f, dati = t.foglio, {}
    for c, v in valori.items():
        if colonne[c].che == "data" and isinstance(v, (str, datetime.date)) and (m := _momento(v if isinstance(v, str) else v.isoformat()[:10])):
            dati[c] = conti.in_numero(m[0], f.libro.dal_1904)
    libera = lambda r: all(k[3] is None and (not f.piena(k) or c in dati and _pari(f.leggi_valore(k), dati[c]) or _uguale_a(L, k, valori[c])) for c in valori if (k := f.celle.get(r, {}).get(c)))  # noqa: E731
    for c, n in dati.items():
        for r in range(t.prima, t.fine + 1):
            if r not in usate and _pari(f.valore(r, c), n) and libera(r) and (r > t.ultima or _solo_numerata(t, r, _costanti(t, r))):
                return r
    return next((r for r in range(t.ultima + 1, t.fine + 1) if r not in usate and libera(r)), None)


def _uguale_a(L: _Lavoro, k: tuple, v) -> bool:
    """Nella riga pronta c'e' gia' scritto proprio quello («13», il numero della riga)."""
    n = _numero_detto(v) if isinstance(v, str) else (v, "") if type(v) in (int, float) else None
    return n is not None and k[1] == "n" and _pari(L.f.leggi_valore(k), n[0])


def _sotto_c_e_qualcosa(t: _Tabella, primo: int) -> bool:
    """Sotto alla tabella c'e' altro (i totali, un'altra tabella, un grafico)? Se no si scrive e basta, senza spostare niente."""
    f = t.foglio
    if any(r >= primo and any(f.piena(k) for c, k in cc.items() if t.c1 <= c <= t.c2) for r, cc in f.celle.items()):
        return True
    if any(r2 >= primo and c1 <= t.c2 and c2 >= t.c1 for c1, _r1, c2, r2 in (*f.unite(), *(o.zona for o in f.oggetti if o is not t.oggetto))):
        return True
    for che, p in f.libro.legami(f.pezzo).values():
        if che == "pivotTable" and p and (z := _zona((_primo(f.libro.testo(p), "location") or {}).get("ref", ""))) and z[3] >= primo and z[0] <= t.c2 and z[2] >= t.c1:
            return True
        if che == "drawing" and p and any(r2 >= primo and c1 <= t.c2 and c2 >= t.c1 for c1, _r1, c2, r2 in _disegni(f.libro.testo(p))):
            return True
    return False


def _disegni(x: str) -> list[tuple[int, int, int, int]]:
    """Dove stanno immagini e grafici: (colonna, riga, colonna, riga)."""
    fuori = []
    for m in re.finditer(r"<((?:[\w.-]++:)?+)(twoCellAnchor|oneCellAnchor)\b.*?</\1\2\s*+>", x, re.S):
        nn = [int(n) + 1 for n in re.findall(r"<(?:[\w.-]++:)?+(?:col|row)>\s*+(\d{1,7})\s*+<", m[0])[:4]]
        if len(nn) >= 2:
            fuori.append((nn[0], nn[1], *(nn[2:4] if len(nn) == 4 else (nn[0] + 5, nn[1] + 10))))
    return fuori


def _niente_accanto(t: _Tabella, primo: int) -> None:
    """Le righe nuove attraversano tutto il foglio. Se accanto c'e' un'altra cosa che passa di li', si troverebbe una riga vuota in mezzo."""
    f = t.foglio
    sopra, sotto = f.celle.get(primo - 1, {}), f.celle.get(primo, {})
    for c in sorted(sopra.keys() & sotto.keys()):
        if not t.c1 <= c <= t.c2 and f.piena(sopra[c]) and f.piena(sotto[c]):
            raise Errore(f"accanto alla tabella, nelle stesse righe, c'e' altro («{f.si_legge(primo, c)[:60]}» in {lettera(c)}{primo}): una riga nuova li' in mezzo lo spezzerebbe. {_A_MANO_GRANDE}")
    for o in f.oggetti:
        if o is not t.oggetto and o.zona[1] < primo <= o.zona[3]:
            raise Errore(f"accanto c'e' la tabella «{o.nome}», nelle stesse righe: una riga nuova li' in mezzo la spezzerebbe. {_A_MANO_GRANDE}")


def _riga_nuova(L: _Lavoro, t: _Tabella, valori: dict[int, object], r: int, pronta: bool, modello: int, colonne: dict[int, _Colonna]) -> dict[int, object]:
    """Le caselle di una riga nuova. Un numero al posto di una casella = «la formula di quella riga, copiata qui»."""
    f, fuori = t.foglio, {}
    copia = f.celle.get(modello, {})
    for c in range(t.c1, t.c2 + 1):
        qui = f.celle.get(r, {}).get(c) if pronta or r > t.fine and not copia else None
        s = qui[0] if qui and (qui[0] or pronta) else copia[c][0] if c in copia else f.fondo(r, c) if not copia else 0
        v, calcola = valori.get(c), _si_calcola(t, c, modello)
        if qui and qui[3] is not None and (c not in valori or not _formula_detta(v)):
            if c in valori and str(v or "").strip():
                raise Errore(f"in {lettera(c)}{r} c'e' gia' una formula (={str(qui[3])[:120]}), e si calcola da sola: non dare un valore per «{t.nomi.get(c) or lettera(c)}»")
            continue
        if _formula_detta(v):
            fuori[c] = (s, "n", None, L.formula(v, r, c))
        elif calcola and (v is None or not str(v).strip() or _gia_quello(L, t, c, r, modello, v, valori)):
            fuori[c] = calcola if type(calcola) is int else (s, "n", None, calcola)
        elif c in valori:
            k = _ammessa(L, modello if modello and not pronta else r, c, L.penna.casella(v, colonne[c], s, qui))
            fuori[c] = k or (s, "n", None, None)
        elif s and not qui:
            fuori[c] = (s, "n", None, None)
    if not any(type(k) is tuple and f.piena(k) for k in fuori.values()):
        raise Errore(f"la riga e' vuota. Le colonne sono: {_elenco(t.colonne())}")
    return fuori


def _si_calcola(t: _Tabella, c: int, modello: int) -> int | str:
    """Quella colonna si calcola da sola? Il numero della riga da cui copiare la formula, o la formula che la tabella di Excel mette da se'. 0 = no."""
    f = t.foglio
    k = f.celle.get(modello, {}).get(c, _VUOTA)[3]
    if type(k) is tuple:
        raise Errore(f"in {lettera(c)}{modello} c'e' una formula matrice, che non so continuare: {_A_MANO}")
    if k is None:
        x = f.libro.testo(t.oggetto.pezzo) if t.oggetto else ""
        colonne = [m[3] or "" for m in _elemento("tableColumn").finditer(x)] if "calculatedColumnFormula" in x else []
        sua = _testi_di("calculatedColumnFormula").search(colonne[c - t.c1]) if len(colonne) == t.c2 - t.c1 + 1 else None
        return _apri(sua[2]) if sua and not conti.riferimenti(_apri(sua[2])) and not modello else 0
    if any(q.foglio(f.nome) == f.chiave and q.tipo != "colonne" and (q.r1 == modello and not q.fr1 or q.r2 == modello and not q.fr2) for q in conti.riferimenti(k)) or re.search(r"\[@|\[#This Row\]|\bROW\(\)", k, _I):
        return modello
    sopra = f.celle.get(modello - 1, {}).get(c, _VUOTA)[3] if modello > t.prima else None
    return modello if type(sopra) is str and _copiatrice(sopra)(1, 0) == k else 0


def _gia_quello(L: _Lavoro, t: _Tabella, c: int, r: int, modello: int, v, valori: dict[int, object]) -> bool:
    """Il valore detto e' quello che la formula della colonna darebbe da sola (l'IVA fatta a mente): allora resta la formula."""
    f = t.foglio
    detto = v if type(v) in (int, float) else (_numero_detto(v) or (None,))[0] if isinstance(v, str) else None
    k = f.celle.get(modello, {}).get(c, _VUOTA)[3]
    if detto is None or type(k) is not str:
        return False
    qui = {}
    for d, x in valori.items():
        n = x if type(x) in (int, float) else (_numero_detto(x) or (None,))[0] if isinstance(x, str) else None
        qui[d] = n if n is not None else x
    amb = _Ambiente(L.libro)
    try:
        dato = conti.calcola(_copiatrice(k)(r - modello, 0), lambda foglio, d, q: qui.get(d) if q == r and foglio == f.chiave else amb.valore(foglio, d, q), f.chiave, c, r)
    except NonSo:
        return False
    return type(dato) in (int, float) and abs(dato - detto) < 0.0051


def _progressivo(t: _Tabella, posti: list[int], usate: set[int], scritte: list[dict], modelli: list[int]) -> None:
    """La colonna «N.» con 1, 2, 3…: se il numero non e' stato detto, la riga nuova prende quello dopo."""
    f, c = t.foglio, t.c1
    if not t.testa or not modelli or _nudo(t.nomi.get(c, "")) not in _PROGRESSIVI | {""} or t.ultima - t.prima < 1:
        return
    ultimi = [f.celle.get(r, {}).get(c, _VUOTA) for r in range(max(t.prima, t.ultima - 4), t.ultima + 1)]
    valori = [f.leggi_valore(k) if k[3] is None else None for k in ultimi]
    if any(type(v) is not int for v in valori) or any(b - a != 1 for a, b in zip(valori, valori[1:])):
        return
    for r, riga in sorted(zip(posti, scritte), key=lambda q: q[0]):
        if r not in usate and r > t.ultima and (c not in riga or riga[c] == (riga[c][0], "n", None, None)):
            riga[c] = (riga[c][0] if c in riga else ultimi[-1][0], "n", str(valori[-1] + r - t.ultima), None)


def _uniscile(f: _Foglio, zone: list[tuple[int, int, int, int]]) -> None:
    """Nelle righe nuove sono unite le stesse caselle della riga che copiano."""
    m = _elemento("mergeCells").search(f.coda)
    nuove = "".join(f'<{m[1]}mergeCell ref="{_detta(z)}"/>' for z in zone)
    f.coda = f.coda[:m.start()] + _allungato(m, "mergeCells", nuove, len(zone)) + f.coda[m.end():]


def _da_zero(L: _Lavoro, dette: list) -> None:
    """Un foglio vuoto: coi dizionari prima i nomi delle colonne, poi le righe."""
    f = L.f
    if any(f.piena(k) for cc in f.celle.values() for k in cc.values()):
        raise Errore(f"nel foglio «{f.nome}» non trovo una tabella dove aggiungere righe: scrivi le caselle una per una, con che=\"scrivi\" e «casella»")
    if not dette or len({isinstance(r, dict) for r in dette}) > 1:
        raise Errore("manca «righe»: una lista di righe, tutte coi valori in fila o tutte come dizionari {colonna: valore}")
    if isinstance(dette[0], dict):
        nomi = list(dict.fromkeys(str(n) for r in dette for n in r))
        dette = [nomi, *([{str(n): v for n, v in r.items()}.get(n) for n in nomi] for r in dette)]
    f.attributi = {}
    for r, valori in enumerate(dette, 1):
        for c, v in enumerate(valori, 1):
            s = f.celle.get(r, {}).get(c, (f.fondo(r, c),))[0]
            k = (s, "n", None, L.formula(v, r, c)) if _formula_detta(v) else L.penna.casella(v, _Colonna.sciolta(f, r, c), s)
            if k:
                L.metti(r, c, k)
    L.righe = sorted({r for r, _c in L.toccate})
    f._tabelle = None
    L.t = next(iter(f.tabelle), None)
    L.come_e = lambda: [L.t.in_parole(r) if L.t else " | ".join(f.si_legge(r, c) for c in sorted(f.celle[r])) for r in L.righe[:_ELENCO]]


# ------------------------------------------------------------------ togliere righe

def _togli(L: _Lavoro) -> None:
    f, t = L.scegli()
    if not t:
        raise Errore(f"nel foglio «{f.nome}» non trovo una tabella con delle righe da togliere: per svuotare una casella usa che=\"scrivi\" con valore=\"\"")
    righe = L.righe = _righe_scelte(L, t, True)
    via = set(righe)
    for r in righe:
        sua = next((q for q in (t, *f.tabelle) if (q.testa or q.prima) <= r <= max(q.fine, *q.totali, 0)), None)
        for c, k in sorted(f.celle.get(r, {}).items()):
            if sua and not sua.c1 <= c <= sua.c2 and f.piena(k):
                raise Errore(f"nella riga {r}, accanto alla tabella, c'e' anche altro («{f.si_legge(r, c)[:60]}» in {lettera(c)}{r}), e sparirebbe con lei: svuota le caselle con che=\"scrivi\" e valore=\"\", oppure {_A_MANO}")
    for c1, r1, c2, r2 in f.unite():
        if r1 in via and any(r not in via for r in range(r1, r2 + 1)):
            raise Errore(f"la casella {lettera(c1)}{r1} («{f.si_legge(r1, c1)[:60]}») e' unita a quelle sotto, fino alla riga {r2}: togliendo solo questa riga sparirebbe quello che c'e' scritto per tutte. {_A_MANO_GRANDE}")
    L.prima, L.come_e = [t.in_parole(r) for r in righe[:_ELENCO]], list
    agganciate = _scavalca(f, t, via)
    L.muovi(_Mossa(t, tolte=righe))
    for r, c in agganciate:
        n = r - sum(x < r for x in via)
        L.metti(n, c, f.celle[n][c])


def _scavalca(f: _Foglio, t: _Tabella, via: set[int]) -> list[tuple[int, int]]:
    """Il saldo riga per riga quando una riga sparisce: quella sotto riparte da quella sopra, e «in cassa» guarda l'ultima rimasta (1/1/2027: «togli la bolletta che ho messo due volte» non si poteva). Torna le caselle cambiate."""
    posti, fatte = [r for r in t.dati if r <= t.ultima], []
    restano = [r for r in posti if r not in via]
    if not restano or not via & set(posti):
        return fatte
    for c in _a_catena(f, t, posti):
        if posti[0] in via and _parte_da_li(f, t, posti, c):
            continue   # si parte da li': senza quella riga il saldo non ha piu' un inizio
        sopra = lambda r: next((x for x in reversed(restano) if x <= r), None)  # noqa: E731, B023

        def cambia(q: conti.Rif, suo: int = 0) -> bool:
            if q.foglio(f.nome) != f.chiave or q.tipo != "casella" or q.r1 != q.r2 or q.r1 not in via or q.r1 == suo or not t.c1 <= q.c1 <= t.c2 or (nuova := sopra(q.r1)) is None:
                return False
            q.r1 = q.r2 = nuova
            return True
        for r, cc in list(f.celle.items()):
            if r in via:
                continue
            for d, k in list(cc.items()):
                if type(k[3]) is not str or t.testa <= r <= t.ultima and d != c:
                    continue
                if r in restano and r == restano[0] and r != posti[0]:   # le prime non ci sono piu': comincia lei, come cominciava la prima
                    giusta = _portata(f, f.celle[posti[0]][c][3], posti[0], r)
                elif r in restano:
                    giusta = conti.con_riferimenti(k[3], cambia)
                else:   # fuori dalla tabella: solo chi guarda proprio il saldo
                    giusta = conti.con_riferimenti(k[3], lambda q: q.c1 == q.c2 == c and cambia(q))  # noqa: B023
                if giusta != k[3]:
                    f.riga_mia(r)[d] = (*k[:3], giusta)
                    fatte.append((r, d))
    return fatte


# ------------------------------------------------------------------ una colonna nuova

def _nuova_colonna(L: _Lavoro) -> None:
    a, stili = L.a, L.libro.stili
    f, t = L.scegli()
    nome, v, valori = " ".join(str(a.get("nome_colonna") or "").split()), a.get("valore"), a.get("valori")
    if not nome:
        raise Errore("manca «nome_colonna»: il titolo della colonna nuova")
    if not t or not t.testa:
        raise Errore(f"nel foglio «{f.nome}» non trovo una tabella coi nomi delle colonne in cima: scrivi le caselle una per una, con che=\"scrivi\" e «casella»")
    gia = [c for c, n in t.nomi.items() if cambia_parole._liscio(n).strip() == cambia_parole._liscio(nome).strip()]
    if gia == [t.c2] and a.get("rifai") is True and t.c2 > t.c1 and not t.oggetto:   # l'ha appena fatta Jack, in questa stessa richiesta, e i conti erano sbagliati: si rifa' al suo posto (1/1/2027)
        for r in range(t.testa, max(t.fine, *t.totali, 0) + 1):
            if t.c2 in f.celle.get(r, {}):
                L.metti(r, t.c2, None)
        t.nomi.pop(t.c2, None)
        t.c2 -= 1
    elif gia:
        raise Errore(f"la colonna «{nome}» c'e' gia', e' la {lettera(gia[0])}: per cambiarla usa che=\"scrivi\" con colonna=\"{nome}\"")
    if t.oggetto and t.oggetto.di_fuori:
        raise Errore(f"la tabella «{t.oggetto.nome}» la riempie un collegamento a un'altra fonte: {_A_MANO}")
    c, righe = t.c2 + 1, [r for r in t.dati if r <= t.ultima]
    _posto_libero(t, c)
    tutti = [valori] if isinstance(valori, str) else valori if isinstance(valori, (list, tuple)) else []
    if tutti and _formula_detta(tutti[0]) and all(x == tutti[0] for x in tutti):   # una formula sola: vale per tutte le righe
        v, valori = tutti[0], None
    v = _con_le_quadre(t, v, _Ambiente(L.libro)) if _formula_detta(v) else v
    if valori is not None and (not isinstance(valori, (list, tuple)) or len(valori) != len(righe)):
        raise Errore(f"«valori» dev'essere una lista con un valore per ogni riga: le righe dei dati sono {len(righe)}, dalla {t.prima} alla {t.ultima}" + (f", e i valori sono {len(valori)}" if isinstance(valori, (list, tuple)) else ""))
    stile = {r: _vestito(f, r, t.c2) for r in range(t.testa, max(t.fine, *t.totali, 0) + 1)}
    L.metti(t.testa, c, L.libro.casella_di_testo(_senza_formato(L, stile[t.testa]), nome))
    if _formula_detta(v) and valori is None:
        formula, codice = _per_ogni_riga(L, t, v, c), _formato_del_conto(L, t, v, nome)
        nuove = {r: (stili.con(stile[r], codice), "n", None, formula(r)) for r in righe}
        # Le righe gia' pronte, con le altre formule gia' scritte: anche questa.
        nuove |= {r: (stili.con(stile[r], codice), "n", None, formula(r)) for r in range(t.ultima + 1, t.fine + 1) if any(type(k[3]) is str for d, k in f.celle.get(r, {}).items() if t.c1 <= d <= t.c2)}
    else:
        formula, nuove = None, {}
        for r, x in zip(righe, valori if valori is not None else [v] * len(righe)):
            s = _senza_formato(L, stile[r])
            nuove[r] = (s, "n", None, L.formula(x, r, c)) if _formula_detta(x) else L.penna.casella(x, _Colonna.sciolta(f, r, c), s) or (s, "n", None, None)
        codice = next((q for q in (_FORMATO["euro"], _FORMATO["decimali"]) if any(k[2] is not None and k[1] == "n" and stili.codice(k[0]) == q for k in nuove.values())), "")
        if codice:   # «12» e «15,50» nella stessa colonna: si scrivono tutti con la virgola
            nuove = {r: (stili.con(k[0], codice), *k[1:]) if k[1] == "n" and k[2] is not None and stili.genere(k[0]) in ("", "numero") else k for r, k in nuove.items()}
    numeri = formula is not None or bool(righe) and all(k[1] == "n" and stili.genere(k[0]) in ("", "numero") for k in nuove.values()) and any(k[2] is not None for k in nuove.values())
    if numeri and not (formula and _guarda_altre_righe(formula(t.prima))):
        nuove |= _somme_accanto(L, t, c, nome, codice)
    for r, s in stile.items():
        if r not in nuove and r > t.testa and s:
            nuove[r] = _senza_formato(L, s), "n", None, None
    for r, k in nuove.items():
        L.metti(r, c, k)
    if t.oggetto:
        _colonna_nell_oggetto(L, t, nome, formula(t.prima) if formula and not conti.riferimenti(formula(t.prima)) else "", nuove.get(t.oggetto.zona[3], _VUOTA)[3] if t.oggetto.totali else None)
    _larghezza(f, t.c2, c)
    _anche_lei(L, t, c)
    t.nomi[c], t.c2, L.righe = nome, c, righe


def _guarda_altre_righe(formula: str) -> bool:
    """Una quota, una classifica, «quante volte»: la somma in fondo alla colonna non vorrebbe dire niente."""
    return any(q.tipo != "casella" and q.r1 != q.r2 for q in conti.riferimenti(formula)) or bool(re.search(r"\w\[(?!\[#|@)", formula))


def _posto_libero(t: _Tabella, c: int) -> None:
    f, fine = t.foglio, max(t.fine, *t.totali, 0)
    if c > COLONNE:
        raise Errore("il foglio e' gia' largo quanto puo': un'altra colonna non ci sta")
    for r in range(t.testa, fine + 1):
        for d in (c, c + 1):
            if (k := f.celle.get(r, {}).get(d)) and f.piena(k):
                raise Errore(f"subito dopo la tabella c'e' gia' altro («{f.si_legge(r, d)[:60]}» in {lettera(d)}{r}), e una colonna nuova li' non ci sta: {_A_MANO}")
    if any(c1 <= c <= c2 and r1 <= fine and r2 >= t.testa for c1, r1, c2, r2 in (*f.unite(), *(o.zona for o in f.oggetti if o is not t.oggetto), *(z for z, *_x in f.matrici))):
        raise Errore(f"subito dopo la tabella le caselle sono gia' prese: {_A_MANO}")


def _vestito(f: _Foglio, r: int, c: int) -> int:
    """Lo stile di quella casella, che ci sia nel file o no."""
    k = f.celle.get(r, {}).get(c)
    return k[0] if k else f.fondo(r, c)


def _senza_formato(L: _Lavoro, s: int) -> int:
    """Lo stesso aspetto, ma non il formato del numero di chi stava accanto: la colonna dopo «Data» non e' per forza di date."""
    return s if L.libro.stili.genere(s) in ("", "testo") else L.libro.stili.con(s, "General")


def _fra_quadre(nome: str) -> str:
    """Il nome di una colonna come va dentro alle parentesi quadre di una formula."""
    return re.sub(r"(['#\[\]@])", r"'\1", nome)


def _per_ogni_riga(L: _Lavoro, t: _Tabella, v: str, c: int):
    """La formula detta, riga per riga. In una tabella di Excel i nomi delle colonne restano nomi, come li scrive lui."""
    o, prima = t.oggetto, L.formula(v, t.prima, c)
    if o and _QUADRE_SOLE.search(v):
        suo = lambda d: _fra_quadre(o.colonne[d - t.c1])  # noqa: E731
        scritta = _coi_posti(t, conti.in_inglese(v), lambda d: f"{o.nome}[[#This Row],[{suo(d)}]]", lambda d: f"{o.nome}[{suo(d)}]")
        prima = conti.da_scrivere(scritta)
    sue = [q.r1 for q in conti.riferimenti(prima) if _di_una_riga(q, t)]
    if sue and set(sue) != {t.prima} and len(set(sue)) == 1 and sue[0] <= t.fine and "[" not in v:   # «=C2*0,22» e i dati cominciano alla 4: era la formula di una riga qualunque
        def porta(q: conti.Rif) -> bool:
            q.r1 = q.r2 = t.prima if _di_una_riga(q, t) else q.r1
            return True
        prima = conti.con_riferimenti(prima, lambda q: _di_una_riga(q, t) and porta(q))
    copia = _copiatrice(prima)
    return lambda r: copia(r - t.prima, 0)


def _di_una_riga(q: conti.Rif, t: _Tabella) -> bool:
    return q.tipo == "casella" and not q.fr1 and t.c1 <= q.c1 <= t.c2 and q.foglio(t.foglio.nome) == t.foglio.chiave


def _formato_del_conto(L: _Lavoro, t: _Tabella, v: str, nome: str) -> str:
    """Il formato di una colonna di conti: quello della prima colonna di numeri che nomina. Una quota («=[A]/[B]») non e' in euro."""
    if "%" in nome or re.search(r"\bperc", nome, _I):
        return "0.0%"
    if re.fullmatch(r"=\s{0,3}\[[^\[\]]{1,99}\]\s{0,3}/\s{0,3}\[[^\[\]]{1,99}\]\s{0,3}", v.strip()):
        return "0.00"
    detta, stili = conti.in_inglese(v), L.libro.stili
    if re.match(r"=?\s{0,3}(?:COUNT\w{0,5}|RANK[.\w]{0,4}|MATCH|LEN|YEAR|MONTH|DAY)\(", detta):   # quante volte, il posto in classifica: non sono euro
        return "General"
    if re.search(r"/\s{0,3}(?:\(\s{0,3}){0,3}(?:SUM|SUMIFS?|MAX|MIN|AVERAGE|SUBTOTAL)\(", detta):   # una parte del totale
        return "0.0%" if not re.search(r"\*\s{0,3}100\b|\bROUND", detta) else "0.0"
    citate = [_quale_colonna(t, m[2]) for m in _QUADRE_SOLE.finditer(detta) if not m[1]] + [q.c1 for q in conti.riferimenti(detta) if _di_una_riga(q, t)]
    codici = [stili.codice(k[0]) for d in citate if (k := next((k for r in reversed(t.dati) if (k := t.foglio.celle.get(r, {}).get(d)) and t.foglio.piena(k)), None))]
    return next((x for x in codici if _genere(x) == "numero"), "General")


def _somme_accanto(L: _Lavoro, t: _Tabella, c: int, nome: str, codice: str) -> dict[int, tuple]:
    """Se nelle righe dei totali le altre colonne hanno la somma, ce l'ha anche quella nuova: {riga: la casella}. Una percentuale non si somma."""
    f, o, fuori = t.foglio, t.oggetto, {}
    for r in t.totali if "%" not in codice else ():
        sua = bool(o and o.totali and r == o.zona[3])   # la riga dei totali della tabella di Excel
        fonti = [d for d in range(t.c1, t.c2 + 1) if _somma_di_sopra(f, r, d, t.testa) or type(k := f.celle.get(r, {}).get(d, _VUOTA)[3]) is str and re.match(r"SUBTOTAL\(1?0?9,\w*\[|SUM\(\w+\[", k)]
        if not fonti:
            continue
        s, _t, _v, formula = f.celle[r][fonti[-1]]
        if not re.match(r"(?:SUM|SUBTOTAL\(1?0?9)\b", formula):
            continue   # una media, un massimo: non si sa se vale anche per questa
        if sua:
            formula = f"SUBTOTAL(109,{o.nome}[{_fra_quadre(nome)}])"
        elif "[" in formula:
            formula = re.sub(r"\[[^\[\]]*+\]", lambda _m: f"[{_fra_quadre(nome)}]", formula, count=1)
        else:
            formula = _copiatrice(formula)(0, c - fonti[-1])
        fuori[r] = L.libro.stili.con(s, codice or "General"), "n", None, formula
    return fuori


def _colonna_nell_oggetto(L: _Lavoro, t: _Tabella, nome: str, formula: str, totale: str | None) -> None:
    """La colonna nuova anche nel pezzo della tabella di Excel: il suo nome, la sua formula, il suo totale."""
    o = t.oggetto
    x = L.libro.testo(o.pezzo)
    m = _elemento("tableColumns").search(x)
    if not m or len(o.colonne) != t.c2 - t.c1 + 1:
        raise Errore(f"la tabella «{o.nome}» e' scritta in un modo che non conosco: {_A_MANO}")
    p, numero = m[1], max(int(_attributi(n[2]).get("id") or 0) for n in _segno("tableColumn").finditer(m[3])) + 1
    attr = _con("", id=numero, name=_apri(_scrivibile(nome)), **({"totalsRowFunction": "sum"} if totale else {}))
    nuova = f"<{p}tableColumn{attr}><{p}calculatedColumnFormula>{_chiudi(formula)}</{p}calculatedColumnFormula></{p}tableColumn>" if formula else f"<{p}tableColumn{attr}/>"
    x = x[:m.start()] + _allungato(m, "tableColumns", nuova, 1) + x[m.end():]
    c1, r1, c2, r2 = o.zona
    o.zona = c1, r1, c2 + 1, r2
    x = _segno("table").sub(lambda q: f"<{q[1]}table{_con(q[2], ref=_detta(o.zona, True))}{q[3]}>", x, 1)
    x = _ogni(x, "autoFilter", lambda a, d: ({"ref": _detta((z[0], z[1], z[2] + 1, z[3]))}, d) if (z := _zona(a.get("ref", ""))) and z[2] == c2 else ({}, d))
    o.colonne.append(nome)
    L.libro.metti(o.pezzo, x)


def _larghezza(f: _Foglio, da: int, c: int) -> None:
    """La colonna nuova e' larga come quella accanto. Le larghezze stanno a gruppi («dalla 6 in poi»), e un gruppo si spezza."""
    m = _elemento("cols").search(f.testa)
    voci = [(int(a["min"]), int(a["max"]), n) for n in _segno("col").finditer(m[3] or "") if (a := _attributi(n[2])).get("min", "").isdigit() and a.get("max", "").isdigit()] if m else []
    sua = next((n for a, b, n in voci if a <= da <= b), None)
    if not sua or any(a <= da and c <= b for a, b, _n in voci):
        return
    nuove = [(c, f"<{sua[1]}col{_con(sua[2], min=c, max=c, **{k: None for k in ('hidden', 'collapsed') if k in _attributi(sua[2])})}/>")]
    for a, b, n in voci:
        nuove += [(x, f"<{n[1]}col{_con(n[2], min=x, max=y) if (x, y) != (a, b) else n[2]}/>") for x, y in (((a, c - 1), (c + 1, b)) if a <= c <= b else ((a, b),)) if x <= y]
    f.testa = f"{f.testa[:m.start()]}<{m[1]}cols{m[2]}>{''.join(t for _a, t in sorted(nuove))}</{m[1]}cols>{f.testa[m.end():]}"


def _anche_lei(L: _Lavoro, t: _Tabella, c: int) -> None:
    """Il filtro, i colori automatici e l'area di stampa che coprivano tutta la tabella coprono anche la colonna nuova."""
    f, libro, fine = t.foglio, L.libro, max(t.fine, *t.totali, 0)
    tutta = lambda c1, r1, c2, r2: c1 <= t.c1 and c2 == t.c2 and r1 <= fine and r2 >= t.testa and (r1, r2) != (1, RIGHE)  # noqa: E731
    zone = lambda s: " ".join(_detta((z[0], z[1], c, z[3])) if (z := _zona(p)) and tutta(*z) else p for p in s.split())  # noqa: E731
    f.coda = _ogni(f.coda, "autoFilter", lambda a, d: ({"ref": zone(a.get("ref", ""))}, d))
    f.coda = _ogni(f.coda, "conditionalFormatting", lambda a, d: ({"sqref": zone(a["sqref"])}, d) if a.get("sqref") else ({}, _testi_di("sqref").sub(lambda q: q[1] + zone(q[2]) + q[3], d) if d else d))

    def fin_li(q: conti.Rif) -> bool:
        va = q.tipo == "zona" and q.foglio("") == f.chiave and tutta(q.c1, q.r1, q.c2, q.r2)
        q.c2 = c if va else q.c2
        return va

    def nome(q: re.Match) -> str:
        testo = _apri(q[3] or "")
        nuovo = conti.con_riferimenti(testo, fin_li) if _attributi(q[2]).get("name") in ("_xlnm._FilterDatabase", "_xlnm.Print_Area") else testo
        return q[0] if nuovo == testo else f"<{q[1]}definedName{q[2]}>{_chiudi(nuovo)}</{q[1]}definedName>"
    libro.metti(libro.pezzo, _elemento("definedName").sub(nome, libro.testo(libro.pezzo)))
    libro.dei_nomi = _nomi(libro.testo(libro.pezzo))


# ------------------------------------------------------------------ mettere in ordine

def _ordina(L: _Lavoro) -> None:
    a = L.a
    f, t = L.scegli()
    if not t or not a.get("colonna"):
        raise Errore(f"manca «colonna»: in base a che cosa ordinare. Le colonne sono: {_elenco(t.colonne())}" if t else f"nel foglio «{f.nome}» non trovo una tabella da ordinare")
    c = _quale_colonna(t, a["colonna"])
    if t.gruppi:
        raise Errore(f"i dati sono divisi in {len(t.gruppi)} parti, ognuna col suo totale: mettendole in ordine si mescolerebbero. {_A_MANO_GRANDE}")
    if t.oggetto and t.oggetto.di_fuori:
        raise Errore(f"la tabella «{t.oggetto.nome}» la riempie un collegamento a un'altra fonte: {_A_MANO}")
    posti = [r for r in t.dati if r <= t.ultima and any(f.piena(k) for d, k in f.celle.get(r, {}).items() if t.c1 <= d <= t.c2)]
    if len(posti) < 2:
        raise GiaCosi("c'e' una riga sola: e' gia' in ordine")
    catena = _a_catena(f, t, posti)
    mosse = _del_posto(L, t, posti, catena)
    _niente_titoli(f, t, posti)
    ordine = _in_ordine(f, t, posti, c, bool(a.get("al_contrario")))
    if ordine != posti:
        _non_si_staccano(f, t, posti, c, ordine, bool(a.get("al_contrario")))
    _si_puo_ordinare(L, t, posti, catena, dict(zip(posti, ordine)), mosse)
    if ordine == posti:
        raise GiaCosi(f"le righe sono gia' in ordine di «{t.nomi.get(c) or lettera(c)}»" + (", dal piu' grande" if a.get("al_contrario") else ""))
    if c in catena or ordine[0] != posti[0] and any(_parte_da_li(f, t, posti, d) for d in catena):   # si parte da un numero scritto a mano, «in cassa 318,60»: quella riga resta la prima
        raise Errore(f"il saldo in {_elenco(f'«{t.nomi.get(d) or lettera(d)}»' for d in sorted(catena))} parte dalla riga {posti[0]} e si calcola una riga dopo l'altra: in quest'ordine non tornerebbe. {_A_MANO_GRANDE}")
    L.prima, L.righe, L.in_ordine = [t.in_parole(r) for r in posti[:_ELENCO]], posti, set(posti)
    fissi, vecchie = _a_righe_alterne(t, posti), {r: f.celle.get(r, {}) for r in posti}
    verso = {o: n for n, o in zip(posti, ordine)}   # la riga «o» va al posto «n»
    for n, o in zip(posti, ordine):
        if n == o:
            continue
        for d in range(t.c1, t.c2 + 1):
            k, li = vecchie[o].get(d), vecchie[n].get(d)
            if d in catena or k is None and li is None:
                continue
            k = k or (f.fondo(o, d), "n", None, None)
            if fissi:   # le righe una bianca e una grigia restano una bianca e una grigia
                k = (li[0] if li else f.fondo(n, d), *k[1:])
            if type(k[3]) is str:
                k = (*k[:3], _portata(f, k[3], o, n))
                if d not in mosse and _solo_la_sua_riga(L, k[3], n):
                    L.ferme.add((f.chiave, n, d))
            L.metti(n, d, k)
        f.prestate[n] = o, t.c1, t.c2
    _seguono(L, t, verso)
    L.tornano = lambda esiti: _tornano(L, t, posti, catena, mosse, esiti)


def _parte_da_li(f: _Foglio, t: _Tabella, posti: list[int], c: int) -> bool:
    """Il primo saldo non conta il movimento della sua riga: «318,60» scritto a mano, ma anche «=1000+250» e «=Anno2026!B1». Quella riga resta la prima: una spesa messa li' non la conterebbe nessuno (1/1/2027, 200 euro spariti)."""
    def sue(r: int) -> set[int]:
        k = f.celle.get(r, {}).get(c, _VUOTA)[3]
        return {d for q in conti.riferimenti(k) if q.foglio(f.nome) == f.chiave and q.r1 == q.r2 == r for d in range(min(q.c1, q.c2), max(q.c1, q.c2) + 1)} if type(k) is str else set()
    return type(f.celle.get(posti[0], {}).get(c, _VUOTA)[3]) is not str or not sue(posti[1]) <= sue(posti[0])


def _del_posto(L: _Lavoro, t: _Tabella, posti: list[int], catena: set[int]) -> set[int]:
    """Le colonne dove il risultato non dipende solo dalla riga: il saldo, e chi guarda il saldo della sua riga («=SE(E6<0;…)», che teneva scritto il risultato di prima: 1/1/2027)."""
    f, guardano = t.foglio, {}
    for r in posti:
        for c, k in f.celle.get(r, {}).items():
            if t.c1 <= c <= t.c2 and type(k[3]) is str:
                guardano.setdefault(c, set()).update({d for q in L.conti.letta(k[3])[1] for d in range(min(q.c1, q.c2), min(max(q.c1, q.c2), t.c2) + 1)} if _solo_la_sua_riga(L, k[3], r) else {0})
    fuori = set(catena)
    while altre := {c for c, cc in guardano.items() if c not in fuori and (0 in cc or cc & fuori)}:
        fuori |= altre
    return fuori


def _tornano(L: _Lavoro, t: _Tabella, posti: list[int], catena: set[int], mosse: set[int], esiti: dict) -> None:
    """Le righe sono le stesse, solo in un altro ordine: fuori di li' nessun numero puo' diventare un altro, e nemmeno l'ultimo saldo (1/1/2027). Possono cambiare solo i conti fatti su tutta la colonna di un saldo:
    il piu' basso, quante volte e' sceso sotto zero; e quelli che guardano loro."""
    f, amb, righe, ricorre, libere = t.foglio, _Ambiente(L.libro), set(posti), _che_ricorre(t.foglio, catena, posti[-1]), []
    for (foglio, r, c), v in esiti.items():   # in fila: ognuno viene dopo quelli che guarda
        g = L.libro.per_nome[foglio]
        dentro = g is f and t.c1 <= c <= t.c2 and r in righe
        k0, k = g.prima.get(r, {}).get(c, _VUOTA), g.celle[r][c]
        if v is _IGNOTO or k0[2] is None or dentro and not (r == posti[-1] and c in ricorre) or _pari(g.leggi_valore(k0), g.leggi_valore(k)):
            continue
        zone = [z for z in L.conti.zone(amb, (foglio, r, c), k[3]) if len(z) == 5]
        if not dentro and (_su_tutta(L, t, posti, mosse, k[3], zone) or any(z[0] == q and z[2] <= n <= z[4] and z[1] <= d <= z[3] for z in zone for q, n, d in libere)):
            libere.append((foglio, r, c))
            continue
        prima, dopo = (_come_si_legge(g.leggi_valore(q), L.libro.stili.codice(q[0]), L.libro.dal_1904) for q in (k0, k))
        raise Errore(f"{'' if g is f else conti.fra_apici(g.nome) + '!'}{lettera(c)}{r}" + (f" («{n}»)" if (n := L._come_si_chiama(g, r, c)) else "") + f" adesso dice {prima}, e con le righe in quest'ordine direbbe {dopo}. {_A_MANO_GRANDE}")


def _su_tutta(L: _Lavoro, t: _Tabella, posti: list[int], mosse: set[int], formula, zone: list[tuple]) -> bool:
    """Un conto su tutta la colonna del saldo («il saldo piu' basso»), o sull'ultimo: non su una riga precisa, e non «la quarta»."""
    m = L.conti.letta(formula)[0] if type(formula) is str else None
    if m is None or m.funzioni & (_DAPPERTUTTO | _DI_POSTO) or "INDEX" in m.funzioni and not m.funzioni & {"MATCH", "XMATCH"}:
        return False
    sue = [z for z in zone if z[0] == t.foglio.chiave and z[1] <= t.c2 and z[3] >= t.c1 and z[2] <= posti[-1] and z[4] >= posti[0]]
    return any(z[1] <= c <= z[3] for z in sue for c in mosse) and all(z[4] > z[2] or z[2] == posti[-1] for z in sue)


_NON_E_UN_GIORNO = re.compile(r"scad|entro|deadline|\bdue\b|consegn|rinnov|expir|termin|richiam")   # «Scadenza» vuota: non scade, e in fondo ci va bene
_DI_UN_TITOLO = frozenset("anno mese di del settimana trimestre semestre quadrimestre stagione year month week quarter".split())


def _niente_titoli(f: _Foglio, t: _Tabella, posti: list[int]) -> None:
    """«DICEMBRE», «ANNO 2027» da soli in mezzo alle righe: il loro posto e' sopra a quelle del loro mese, e in un altro ordine finirebbero tutti insieme in fondo (1/1/2027)."""
    piene = {r: [c for c in range(t.c1, t.c2 + 1) if f.piena(f.celle.get(r, {}).get(c, _VUOTA))] for r in posti}
    sole = [r for r in posti if len(piene[r]) == 1 and f.celle[r][piene[r][0]][3] is None]
    if not sole or len(sole) * 2 > len(posti) or sorted(map(len, piene.values()))[len(posti) // 2] < 2:
        return
    altre = [r for r in posti if len(piene[r]) > 1]

    def periodo(t: str) -> bool:
        parole = _nudo(t).split()
        return all(w in _MESE or w in _DI_UN_TITOLO or re.fullmatch(r"(?:19|20)?\d\d?", w) for w in parole) and any(w in _MESE or w in ("anno", "year") or re.fullmatch(r"(?:19|20)\d\d", w) for w in parole)
    for r in sole:
        c = piene[r][0]
        detto = f.si_legge(r, c).strip()
        sotto = [f.si_legge(q, c).strip() for q in altre if _specie(f, f.celle[q].get(c, _VUOTA)) in ("testo", "numero")]
        di_periodo = periodo(detto) and not any(map(periodo, sotto))   # «Mese | Spesa», e dicembre non ce l'ha ancora: e' una riga come le altre
        gridato = len(t.nomi) > 2 and len(detto) > 3 and detto.isupper() and sum(x.isupper() for x in sotto) * 4 < len(sotto)
        vestito = len(t.nomi) > 2 and f.libro.stili.vistoso(f.celle[r][c][0]) and sum(f.libro.stili.vistoso(f.celle[q].get(c, _VUOTA)[0]) for q in altre) * 4 < len(altre)
        if di_periodo or gridato or vestito:
            raise Errore(f"fra le righe ci sono dei titoli («{detto[:40]}», riga {r}): mettendo in ordine finirebbero lontano dalle loro righe. {_A_MANO_GRANDE}")


def _non_si_staccano(f: _Foglio, t: _Tabella, posti: list[int], c: int, ordine: list[int], al_contrario: bool) -> None:
    """In un elenco gia' in ordine di data, la riga senza data e' la seconda spesa di quel giorno, e la riga vuota divide un mese dall'altro: mettendolo in ordine si staccherebbero (1/1/2027)."""
    giorni = {r: g for r in posti if (g := _giorno_della_riga(f, r, c, True))}
    if len(giorni) < 3 or _NON_E_UN_GIORNO.search(_nudo(t.nomi.get(c) or "")):
        return
    fila = []
    for r in giorni:   # da sopra, fin dove le date sono in ordine: dopo ci sono le righe aggiunte in fondo
        if fila and (giorni[r] < giorni[fila[-1]] if not al_contrario else giorni[r] > giorni[fila[-1]]):
            break
        fila.append(r)
    if len(fila) < 3 or len(fila) * 2 < len(giorni):
        return
    if senza := [r for r in posti if r not in giorni and r < fila[-1]]:
        raise Errore(f"{'una riga non ha' if len(senza) == 1 else f'{len(senza)} righe non hanno'} la data ({_elenco((f'la {r}, «{t.in_parole(r)[:50]}»' for r in senza), 2)}): mettendo in ordine finirebbe{'ro' * (len(senza) > 1)} in fondo, lontano dal suo giorno. "
                     f"Scrivi la data anche li', e poi si ordina")
    buco = next((b for a, b in zip(posti, posti[1:]) if b > a + 1 and a < fila[-1]), 0)
    if buco and {r for r, _n in zip(ordine, (p for p in posti if p < buco))} != {p for p in posti if p < buco}:
        raise Errore(f"la riga {buco - 1} e' vuota e divide l'elenco in due: mettendo in ordine, le righe di sopra e di sotto si mescolerebbero. {_A_MANO_GRANDE}")


def _a_catena(f: _Foglio, t: _Tabella, posti: list[int]) -> set[int]:
    """Le colonne come il saldo di cassa, «=E16+C17-D17»: ogni riga guarda quella sopra, tutte allo stesso modo. Quel conto e' del posto e non della riga: in ordine ci vanno le altre colonne, e lui si rifa' (1/1/2027)."""
    fuori: set[int] = set()
    if len(posti) < 3 or posti != list(range(posti[0], posti[-1] + 1)):
        return fuori
    for c in range(t.c1, t.c2 + 1):
        formule = [f.celle.get(r, {}).get(c, _VUOTA)[3] for r in posti]
        if any(type(x) is not str for x in formule[1:]):
            continue
        uguali, sopra = set(), False
        for r, x in zip(posti[1:], formule[1:]):
            righe = [(q.r1, q.r2, q.tipo) for q in conti.riferimenti(x) if q.foglio(f.nome) == f.chiave and t.c1 <= q.c1 <= t.c2]
            if any(b != q or tipo != "casella" or b not in (r, r - 1) for b, q, tipo in righe):
                uguali.add(None)
                break
            sopra = sopra or any(b == r - 1 for b, _q, _t in righe)

            def su(q: conti.Rif, r: int = r) -> bool:
                if q.foglio(f.nome) != f.chiave or not t.c1 <= q.c1 <= t.c2:
                    return False
                q.r1 = q.r2 = q.r1 - r + posti[1]
                return True
            uguali.add(conti.con_riferimenti(x, su))
        if sopra and len(uguali) == 1 and None not in uguali and not (type(formule[0]) is str and any(q.foglio(f.nome) == f.chiave and q.r1 in posti and q.r1 != posti[0] for q in conti.riferimenti(formule[0]))):
            fuori.add(c)
    return fuori


def _in_ordine(f: _Foglio, t: _Tabella, posti: list[int], c: int, al_contrario: bool) -> list[int]:
    """Le righe nell'ordine nuovo: numeri e date, poi i testi (con «2» prima di «10»), poi vero e falso, poi gli errori; le vuote in fondo, sempre."""
    valori = {r: f.valore(r, c) for r in posti}
    if ignota := next((r for r in posti if valori[r] is None and f.celle.get(r, {}).get(c, _VUOTA)[3] is not None), None):
        raise Errore(f"in {lettera(c)}{ignota} c'e' un conto che non so fare, e non so dove metterla: {_A_MANO}")
    valori = {r: None if type(v) is str and not v.strip() else v for r, v in valori.items()}
    testi = [v for v in valori.values() if type(v) is str]
    lettura = next((come for come in (_data_o_niente, lambda x: (_numero_detto(x) or (None,))[0], _posto_nell_anno) if testi and all(come(x) is not None for x in testi)), None)

    def chiave(r: int) -> tuple:
        v = valori[r]
        if type(v) is Sbaglio:
            return 3, 0
        if type(v) is bool:
            return 2, v
        if type(v) is str and lettura:   # date e importi scritti come testi: contano per quello che dicono
            v = lettura(v)
            v = conti.in_numero(v, f.libro.dal_1904) if isinstance(v, datetime.date) else v
        if type(v) is str:
            return 1, [(0, int(p), "") if p.isdecimal() else (1, 0, p) for p in re.findall(r"\d{1,18}|\D+", " ".join(cambia_parole._liscio(v).split()))]
        return 0, v
    return sorted((r for r in posti if valori[r] is not None), key=chiave, reverse=al_contrario) + [r for r in posti if valori[r] is None]


def _posto_nell_anno(t: str) -> int | None:
    """«gennaio», «feb»: il mese; «lunedi'»: il giorno."""
    n = _nudo(t)
    giorni = [_nudo(g) for g in _GIORNI]
    return _MESE.get(n) or (giorni.index(n) if n in giorni else None)


def _a_righe_alterne(t: _Tabella, posti: list[int]) -> bool:
    """I colori sono una riga si' e una no? Allora sono del posto, non della riga."""
    stili = [tuple(t.foglio.celle.get(r, {}).get(c, _VUOTA)[0] for c in range(t.c1, t.c2 + 1)) for r in posti]
    return len(stili) > 2 and stili[0] != stili[1] and all(a == b for a, b in zip(stili, stili[2:]))


def _portata(f: _Foglio, formula: str, o: int, n: int) -> str:
    """Una formula che va dalla riga «o» alla «n»: le caselle della sua riga vanno con lei, le altre restano quelle."""
    def cambia(q: conti.Rif) -> bool:
        if q.foglio(f.nome) != f.chiave or q.tipo == "colonne" or not q.r1 == q.r2 == o:
            return False
        q.r1 = q.r2 = n
        return True
    return conti.con_riferimenti(formula, cambia)


def _solo_la_sua_riga(L: _Lavoro, formula: str, n: int) -> bool:
    """La formula guarda solo la sua riga? Allora si e' spostata con tutto quello che guarda, e il risultato e' lo stesso di prima."""
    m, rif = L.conti.letta(formula)
    return m is not None and not m.nomi and not m.tabelle and not m.funzioni & (_DAPPERTUTTO | _DI_POSTO) and all(q.r1 == q.r2 == n and not q.dove for q in rif)


def _si_puo_ordinare(L: _Lavoro, t: _Tabella, posti: list[int], catena: set[int] = frozenset(), ci_va: dict[int, int] | None = None, mosse: set[int] = frozenset()) -> None:
    """Tutto quello che, cambiando l'ordine, resterebbe attaccato alla riga sbagliata."""
    f, libro, dati, prima, ultima = t.foglio, L.libro, set(posti), posti[0], posti[-1]
    if any("hidden" in f.righe[r][1] and _vera(_attributi(f.righe[r][1]).get("hidden")) for r in range(prima, ultima + 1) if r in f.righe):
        raise Errore("fra i dati ci sono righe nascoste, forse da un filtro: mostrale tutte, e poi si mettono in ordine")
    _niente_note_accanto(t, posti)
    dentro = lambda z: z[0] <= t.c2 and z[2] >= t.c1 and z[1] <= ultima and z[3] >= prima  # noqa: E731
    if any(dentro(z) for z in f.unite()):
        raise Errore(f"fra i dati ci sono caselle unite, e mettendo in ordine le righe si spezzerebbero: {_A_MANO}")
    if any(dentro(z) for z, *_x in f.matrici):
        raise Errore(f"fra i dati c'e' una formula che riempie piu' caselle insieme: {_A_MANO}")
    for z in (z for che, p in libro.legami(f.pezzo).values() if che == "drawing" and p for z in _disegni(libro.testo(p))):
        if dentro((z[0], z[1], z[0], z[1])):
            raise Errore(f"fra i dati c'e' un'immagine o un grafico, e non seguirebbe la sua riga: {_A_MANO}")
    for nome, chi in (("conditionalFormatting", "un colore automatico"), ("dataValidation", "una convalida"), ("sparkline", "un grafico dentro a una casella"), ("ignoredError", ""), ("protectedRange", "una zona protetta")):
        for m in _elemento(nome).finditer(f.coda) if chi else ():
            zone = _attributi(m[2]).get("sqref") or ((q := _testi_di("sqref").search(m[3] or "")) and q[2]) or ""
            zone = [z for p in zone.split() if (z := _zona(p)) and dentro(z)]
            coperte = {(r, c) for z in zone for r in range(max(z[1], prima), min(z[3], ultima) + 1) for c in range(max(z[0], t.c1), min(z[2], t.c2) + 1)} if any(z[1] > prima or z[3] < ultima for z in zone) else set()
            colonne = {c for _r, c in coperte}
            if any((r, c) not in coperte for r in posti for c in colonne):
                raise Errore(f"{chi} vale solo per alcune delle righe ({_elenco((_detta(z) for z in zone), 4)}), e mettendole in ordine finirebbe su quelle sbagliate: {_A_MANO}")

    fin_li, alto, a_che_punto = {0}, -1, {p: i for i, p in enumerate(posti)}   # i posti dove, da sopra a li', ci sono le stesse righe di prima: il saldo non cambia
    for i, p in enumerate(posti if ci_va else ()):
        alto = max(alto, a_che_punto[ci_va[p]])
        if alto == i:
            fin_li.add(p)

    def guarda(formula: str, g: _Foglio | None, r: int, c: int, chi: str) -> None:
        for q in conti.riferimenti(formula):
            z = min(q.c1, q.c2), min(q.r1, q.r2), max(q.c1, q.c2), max(q.r1, q.r2)
            if q.foglio(g.nome if g else "") != f.chiave or not dentro(z) or z[1] <= prima and z[3] >= ultima:
                continue
            if catena and g is f and r in dati and c in catena:
                continue   # il saldo stesso: si rifa'
            if g is f and r in dati and t.c1 <= c <= t.c2 and z[1] == z[3] == r:
                continue   # la sua stessa riga: va con lei
            if z[0] == z[2] in catena and z[1] == z[3]:
                if z[1] == ultima or z[1] in fin_li:
                    continue   # «in cassa» e' sempre l'ultimo; e un saldo piu' in alto della prima riga che si sposta resta quello
                di_chi = L._come_si_chiama(g, r, c) if g else ""   # «Novembre: =Cassa!E4» (1/1/2027: diventava il saldo di un altro giorno, e nessuno lo diceva)
                raise Errore(f"{chi} ({f'«{di_chi}», ' if di_chi else ''}«={formula[:80]}») guarda il saldo della riga {z[1]}: con le righe in un altro ordine sarebbe il saldo di un altro giorno. {_A_MANO_GRANDE}")
            sopra = max((p for p in posti if p < z[1]), default=0) if any(z[0] <= d <= z[2] for d in mosse) else 0
            if ci_va and sopra in fin_li and all(z[1] <= ci_va[p] <= z[3] for p in posti if z[1] <= p <= z[3]):
                continue   # «=SUM(C3:C20)», e la riga 2 e' «in cassa a inizio ottobre», che resta la prima: dentro ci sono sempre le stesse righe (1/1/2027)
            raise Errore(f"{chi} («={formula[:120]}») guarda proprio {_detta(z)}: con le righe in un altro ordine il conto cambierebbe. {_A_MANO_GRANDE}")
    for (foglio, r, c), formula in L.conti.formule().items():
        g = libro.per_nome[foglio]
        testo, chi = formula if type(formula) is str else formula[2], f"la formula in {'' if g is f else conti.fra_apici(g.nome) + '!'}{lettera(c)}{r}"
        guarda(testo, g, r, c, chi)
        if _cerca_alla_cieca(L, t, g, testo):
            raise Errore(f"{chi} («={testo[:80]}») cerca le caselle con INDIRETTO o SCARTO, e non si vede quali: con le righe in un altro ordine il conto potrebbe cambiare. {_A_MANO_GRANDE}")
    for nome, tipo in libro.tipi.items():
        for q in _testi_di("f").finditer(libro.testo(nome)) if tipo.endswith((".chart+xml", ".chartex+xml")) else ():
            guarda(_apri(q[2]), None, 0, 0, "un grafico")
    for n in libro.dei_nomi:
        if not n.nome.startswith("_xlnm."):
            guarda(n.testo, None, 0, 0, f"il nome «{n.nome}»")


def _cerca_alla_cieca(L: _Lavoro, t: _Tabella, g: _Foglio, formula: str) -> bool:
    """«=INDIRETTO("Cassa!E4")», «=SCARTO(Cassa!E1;3;0)»: guarda una riga di questa tabella senza dire quale?"""
    m, rif = L.conti.letta(formula)
    if m is None or not m.funzioni & {"INDIRECT", "OFFSET"}:
        return False
    fra_virgolette = " ".join(re.findall(r'"([^"]*)"', formula)).lower()
    return g is t.foglio or any(q.foglio(g.nome) == t.foglio.chiave for q in rif) or "INDIRECT" in m.funzioni and (t.foglio.chiave in fra_virgolette or "!" in fra_virgolette)


def _niente_note_accanto(t: _Tabella, posti: list[int]) -> None:
    """«Da richiamare», scritto due colonne piu' in la' accanto a Rossi: con le righe in un altro ordine finirebbe accanto a Bianchi. Un'altra tabella coi suoi nomi, o un riassunto coi suoi conti, invece non c'entra."""
    f, nomi = t.foglio, set(map(str.lower, t.nomi.values()))
    altre = [q for q in f.tabelle if q.c2 < t.c1 or q.c1 > t.c2]
    sue = lambda q: q.oggetto or q.testa and q.c2 > q.c1 and (q.testa != t.testa or nomi & set(map(str.lower, q.nomi.values())))  # noqa: E731
    altrove = [(q.c1, q.c2, q.testa or q.prima, max(q.fine, *q.totali, 0)) for q in altre if sue(q)]
    for r in posti:
        fuori = {c: k for c, k in f.celle[r].items() if not t.c1 <= c <= t.c2 and f.piena(k)}
        for c, k in fuori.items():
            conto = k[3] is not None or any(fuori[d][3] is not None and all(e in fuori for e in range(min(c, d), max(c, d))) for d in fuori)   # un conto, o il suo nome: «Media | =MEDIA(C4:C10)»
            if not conto and not any(c1 <= c <= c2 and r1 <= r <= r2 for c1, c2, r1, r2 in altrove):
                raise Errore(f"accanto alla tabella c'e' altro («{f.si_legge(r, c)[:60]}» in {lettera(c)}{r}), e non seguirebbe la sua riga: {_A_MANO}")


def _seguono(L: _Lavoro, t: _Tabella, verso: dict[int, int]) -> None:
    """I commenti e i collegamenti vanno con la loro riga; il segno «ordinato per…» di prima non vale piu'."""
    f, libro = t.foglio, L.libro
    senza = _senza_disegno(libro, f)

    def una(zona: str) -> str:
        z = _zona(zona)
        return _detta((z[0], verso.get(z[1], z[1]), z[2], verso.get(z[1], z[1]))) if z and z[1] == z[3] and t.c1 <= z[0] and z[2] <= t.c2 else zona
    sposta = lambda a, d: ({"ref": una(a.get("ref", ""))}, d)  # noqa: E731
    f.coda = _ogni(_ogni(f.coda, "hyperlink", sposta), "sortState", lambda a, d: None if (z := _zona(a.get("ref", ""))) and z[1] <= t.ultima and z[3] >= t.prima else ({}, d))
    if t.oggetto:
        libro.metti(t.oggetto.pezzo, _ogni(libro.testo(t.oggetto.pezzo), "sortState", lambda a, d: None))
    for che, p in libro.legami(f.pezzo).values():
        if p and che in ("comments", "threadedComment"):
            libro.metti(p, _ogni(libro.testo(p), "comment" if che == "comments" else "threadedComment", sposta))
        elif p and che == "vmlDrawing":
            libro.metti(p, _DISEGNATO.sub(lambda m: _nota_portata(t, m[0], verso), libro.testo(p)))
    if _senza_disegno(libro, f) > senza:
        raise Errore(f"nel foglio ci sono dei commenti che non so spostare: {_A_MANO}")


def _nota_portata(t: _Tabella, x: str, verso: dict[int, int]) -> str:
    posto = _casella_della_nota(x)
    return _nota_alla_riga(x, verso[posto[0]]) if posto and t.c1 <= posto[1] <= t.c2 and posto[0] in verso else x


# ------------------------------------------------------------------ da fuori

_CHE = {"aggiungi": _aggiungi, "scrivi": _scrivi, "compila": _compila, "togli": _togli, "colonna": _nuova_colonna, "ordina": _ordina}
_CORTO = 1500   # quanto puo' essere lungo il racconto


def _al_sicuro(fatto):
    """Un file rovinato puo' inciampare dappertutto: da qui esce sempre un Errore che si capisce."""
    try:
        return fatto()
    except Errore:
        raise
    except cambia_parole.Errore as exc:   # la firma digitale, la password
        raise Errore(str(exc)) from exc
    except (zipfile.BadZipFile, zlib.error, UnicodeError, struct.error, EOFError, NotImplementedError, ValueError, KeyError, IndexError) as exc:
        raise Errore("non si legge bene, forse e' rovinato: aprilo col suo programma, che forse lo ripara, e salvalo di nuovo") from exc
    except Exception as exc:
        raise Errore(f"non ci sono riuscito, e l'ho lasciato com'era: {_A_MANO}") from exc


def fai(dati: bytes, nome: str, a: dict) -> tuple[bytes, dict]:
    """(il file nuovo, che cosa e' successo). «a» dice che cosa fare: {"che": "aggiungi" | "scrivi" | "compila" | "togli" | "colonna" | "ordina", "foglio", "righe", "quale", "tranne", "colonna", "valore", "casella", "tutte",
    "solo_vuote", "nome_colonna", "valori", "al_contrario"}. Con «scrivi», un valore come «+2 €», «-10%» o «x2» parte dal numero che c'e' gia'. Se non si puo' fare di sicuro, Errore: il file resta quello di prima."""
    if not nome.lower().endswith(TIPI):
        raise Errore("so cambiare solo i fogli .xlsx e .xlsm: un altro tipo aprilo col suo programma e salvalo come .xlsx")
    a = {**a, "che": str(a.get("che") or "").strip().lower()}
    if nuove := a["che"] == "compila" and a.get("chi_c_e") == "lascia":   # «aggiungi quelle persone, chi c'e' gia' lascialo com'e'», e l'AI ha detto «compila»: sono righe nuove (25/12/2026)
        a = {**a, "che": "aggiungi", "solo_vuote": None}
    che = _CHE.get(a["che"])
    if not che:
        raise Errore(f"«che» dev'essere uno di questi: {', '.join(_CHE)}")

    for nome_a in ("foglio", "quale", "tranne", "colonna", "casella", "nome_colonna"):
        voci = a.get(nome_a) if isinstance(a.get(nome_a), (list, tuple, set)) else [a.get(nome_a)]
        if len(voci) > 5000 or any(isinstance(v, str) and len(v) > 1000 for v in voci):
            raise Errore(f"«{nome_a}» e' troppo lungo: bastano poche parole")

    if a.get("tranne") not in (None, "", []) and (a.get("che") not in ("scrivi", "togli") or a.get("casella")):
        raise Errore("«tranne» va con «scrivi» o «togli», insieme a «quale» o a tutte=true" + (", e non con «casella»" if a.get("casella") else ""))

    if a.get("solo_vuote") and che is not _compila and str(a.get("che") or "").strip().lower() != "aggiungi":   # aggiungendo righe non si tocca niente di quello che c'e': va da se' (26/12/2026)
        raise Errore("«solo_vuote» va con che=\"compila\"")

    def fatto() -> tuple[bytes, dict]:
        L = _Lavoro(_Libro(dati), a)
        che(L)
        dopo, r = L.finito()
        return dopo, {"invece": "aggiungi", **r} if nuove else r
    return _al_sicuro(fatto)


def racconta(dati: bytes, nome: str, foglio: str = "") -> str:
    """Com'e' fatto: di ogni foglio le colonne con la loro lettera, quante righe, l'ultima e quella dei totali. Corto: serve a scrivere la chiamata giusta."""
    if not nome.lower().endswith(TIPI):
        raise Errore("so leggere solo i fogli .xlsx e .xlsm")

    def fatto() -> str:
        libro = _Libro(dati)
        scelti = [_foglio_detto(libro, foglio)[0]] if foglio.strip() else libro.fogli
        c = _Conti(libro)
        c.riempi()
        # Prima di tutti il nome; poi, finche' ci sta, i particolari: un foglio dopo l'altro, quelli in vista per primi. Dodici mesi con le stesse colonne: si dicono una volta.
        uguali = {}
        for f in scelti:
            forma = tuple((t.testa, t.c1, *t.nomi.values()) for t in f.tabelle)
            if forma and all(q[0] for q in forma):
                uguali.setdefault(forma, f.nome)
        come = {f.chiave: n for f in scelti if (n := uguali.get(tuple((t.testa, t.c1, *t.nomi.values()) for t in f.tabelle))) and n != f.nome}
        righe = [f"Foglio «{f.nome}»" + " (nascosto)" * f.nascosto + ": " + _in_breve(f) for f in scelti]
        while len(scelti) > 1 and len("\n".join(righe)) > _CORTO - 200:
            scelti, righe = scelti[:-1], righe[:-1]
        altri = f"\nAltri {len(libro.fogli) - len(scelti)} fogli." if len(scelti) < len(libro.fogli) and not foglio.strip() else ""
        for quanto in (1, 2):
            for i in sorted(range(len(scelti)), key=lambda i: scelti[i].nascosto):
                piena = righe[:i] + [f"Foglio «{scelti[i].nome}»" + " (nascosto)" * scelti[i].nascosto + ": " + _per_intero(scelti[i], quanto, come.get(scelti[i].chiave, ""))] + righe[i + 1:]
                if len("\n".join(piena)) + len(altri) <= _CORTO:
                    righe = piena
        return ("\n".join(righe) + altri)[:_CORTO]
    return _al_sicuro(fatto)


def _protetto(f: _Foglio) -> str:
    return "protetto, non si puo' cambiare; " if any(_vera(_attributi(m[2]).get("sheet")) for m in _segno("sheetProtection").finditer(f.coda)) else ""


def _in_breve(f: _Foglio) -> str:
    n = sum(1 for t in f.tabelle for r in t.dati if r <= t.ultima)
    return _protetto(f) + ("una riga" if n == 1 else f"{n} righe" if n else "vuoto" if not any(f.piena(k) for cc in f.celle.values() for k in cc.values()) else "poche caselle")


def _per_intero(f: _Foglio, quanto: int, come: str = "") -> str:
    """«quanto»: 1 = le colonne e le righe; 2 = anche l'ultima riga e i totali, com'e' scritta ognuna. «come»: un foglio gia' detto, con le stesse colonne."""
    if not f.tabelle:
        sparse = [f"{lettera(c)}{r} «{f.si_legge(r, c)[:40]}»" for r in sorted(f.celle) for c in sorted(f.celle[r]) if f.piena(f.celle[r][c])]
        return _protetto(f) + (f"niente tabella; le caselle scritte: {_elenco(sparse, 6 * quanto)}" if sparse else "vuoto")
    dette = []
    for t in f.tabelle:
        nome, n = f"«{t.titolo[:40]}», " if t.titolo and (len(f.tabelle) > 1 or t.oggetto) else "", sum(1 for r in t.dati if r <= t.ultima)
        colonne = _elenco(_in_gruppo(t), 20)
        calcolate = _elenco((f"{lettera(c)} (={k[:40]})" for c in range(t.c1, t.c2 + 1) if type(k := f.celle.get(t.ultima, {}).get(c, _VUOTA)[3]) is str), 4) if quanto > 1 else ""
        testo = nome + (f"le stesse colonne di «{come}»" if come else f"nomi delle colonne alla riga {t.testa}: {colonne}" if t.testa else f"senza i nomi in cima, colonne {colonne}")
        testo += "; sotto, le iniziali dei giorni della settimana" * (t.giorni != {} and t.cima > t.testa)
        testo += "; ancora nessuna riga di dati" if not n else f"; una riga di dati, la {t.prima}" if n == 1 else f"; {n} righe di dati, dalla {t.prima} alla {t.ultima}"
        if quanto > 1:
            testo += f"; pronte da riempire fino alla {t.fine}" if t.fine > t.ultima else ""
            testo += f"; l'ultima: {t.in_parole(t.ultima)[:240]}" if t.ultima >= t.prima else ""
            testo += f"; si calcola da sola {calcolate}" if calcolate else ""
        testo += f"; totali alla riga {_elenco(t.totali, 6)}" + (f": {t.in_parole(t.totali[0])[:160]}" if quanto > 1 else "") if t.totali else ""
        dette.append(testo)
    return _protetto(f) + ". Poi: ".join(dette) + "."


def riempi_conti(dati: bytes) -> bytes:
    """Un .xlsx appena fatto da un programma, con le formule senza risultato: qui ogni formula che sappiamo calcolare riceve il suo, cosi' si legge anche in un'anteprima.
    Se qualcosa non torna, restituisce i dati di prima: il file va bene lo stesso, i conti li fa Excel quando lo apre."""
    try:
        libro = _Libro(dati)
        c = _Conti(libro)
        c.riempi()
        return _chiudi_libro(libro, {}) if c.riempite else dati
    except Exception:  # noqa: BLE001 - e' un di piu': non deve mai fermare chi sta salvando un file
        return dati
