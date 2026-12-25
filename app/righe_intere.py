"""Una riga intera che cambia posto, o se ne va: «sposta Rosa dai Verdi ai Gialli», «togli il latte dalla lista», «metti in ordine alfabetico gli invitati» (25/12/2026).

Provando Jack con un'AI vera: «nelle squadre delle bocce sposta Rosa dai Verdi ai Gialli e Bruno nei Blu». Nel file ogni nome sta sulla sua riga, sotto alla sua squadra. Di strumenti c'era solo
«cambia queste parole in queste altre»: l'AI ha scritto «Rosa» in fondo al file, sotto alla merenda, e nei Verdi e' rimasta. Qui la riga si prende da dove sta e si mette in fondo al gruppo dove va, col
segno e col numero delle vicine, e in Word e LibreOffice col loro aspetto. Vale anche coi nomi in fila, «Verdi: Rosa, Ettore e Bianca». Prima di salvare si controlla che non si sia persa una parola.

sposta() e togli() girano sul PC, da file_pc; dette() sul server: dalla richiesta e da quello che c'e' scritto nel file, le mosse gia' pronte.
Errore = (perche', com'e' scritto li' vicino); non e' stato toccato niente."""
from __future__ import annotations

import io
import re
import zipfile

from . import cambia_parole, nel_documento
from .nel_documento import _figli, _interno, _nudo, _NUMERO, _PUNTO

Errore, GiaCosi = cambia_parole.Errore, cambia_parole.GiaCosi
TESTI = (".txt", ".md", ".log", ".tex")
TIPI = (*TESTI, *nel_documento.TIPI)
MASSIMO = 200          # righe in una volta
_I = re.IGNORECASE
_SPUNTA = re.compile(r"^\s*+(?:\[[ xX✓]?\]|[☐☑☒])\s*+")
_SEGNATO = re.compile(r"^\s*+(?:[*_=~-]{2,6}|\[)\s?[^*_=~\[\]]{2,60}+(?:[*_=~-]{2,6}|\])\s?:?\s*+$")
_IN_FILA = re.compile(r"^(\s*+(?:[-–•·*]\s+)?\**[^:,;\n]{1,60}+:\**\s+)(\S.*)$", re.S)   # «Verdi: Rosa, Ettore, Bianca»
_E_ULTIMO = re.compile(r"\s+(e|ed|and|&|und|et|y)\s+(?=[^,;]+$)")
_SOLO_IL_SEGNO = re.compile(r"^[\s\-–•·*▪◦○●☐☑☒\[\]xX\d.);,]*$")


class _Carta:
    """Un file di testo, un Word o un testo di LibreOffice: le sue righe nell'ordine in cui si leggono, e come se ne toglie e se ne mette una."""

    def __init__(self, x: str, tipo: str, stili: str = ""):
        self.x, self.tipo, self.stili = x, tipo, stili
        self.capo = "\r\n" if "\r\n" in x else "\n"
        self.leggi()

    def leggi(self) -> None:
        if self.tipo == "word":
            self.b = nel_documento._blocchi_word(self.x, self.stili)
        elif self.tipo == "libre":
            self.b = nel_documento._blocchi_libre(self.x)
        else:
            self.b, da = [], 0
            for r in self.x.splitlines(keepends=True):
                self.b.append(nel_documento._Blocco("p", da, da + len(r), r.rstrip("\r\n").lstrip("\ufeff")))
                da += len(r)
        self.generi = self._generi()

    def _generi(self) -> list[str]:
        """Che cosa fa da titolo a un gruppo di righe, e di che genere e': un titolo vero, «Verdi:», «VERDI», «**Verdi**», «# Verdi», tutto in grassetto, o la prima di un gruppo staccato dagli altri."""
        fuori = []
        for i, b in enumerate(self.b):
            t = b.testo.strip()
            lettere = [c for c in t if c.isalpha()]
            fuori.append("" if not t or b.che != "p" else "titolo" if b.titolo else "#" if re.match(r"#{1,6}\s", t) else ":" if t.endswith(":") and len(t) <= 80 else "segni" if _SEGNATO.match(t) and not _SPUNTA.match(t)
                         else "maiuscolo" if len(lettere) >= 2 and len(t) <= 60 and t == t.upper() and t != t.lower() else "grassetto" if self._grassa(b) and len(t) <= 80 else "")
        pieni = sum(1 for b in self.b if b.testo.strip())
        for genere in ("maiuscolo", "grassetto"):   # se lo sono quasi tutte, non distingue niente
            if fuori.count(genere) * 5 > pieni * 3:
                fuori = ["" if g == genere else g for g in fuori]
        vuota = lambda k: not 0 <= k < len(self.b) or not self.b[k].testo.strip()  # noqa: E731
        capi = [i for i in range(len(self.b)) if not vuota(i) and vuota(i - 1) and not vuota(i + 1) and self.b[i].che == "p" and not _PUNTO.match(self.b[i].testo) and not _NUMERO.match(self.b[i].testo)]
        for i in capi if len(capi) > 1 else ():
            fuori[i] = fuori[i] or "capo"
        return fuori

    def _grassa(self, b) -> bool:
        if self.tipo != "word":
            return False
        pezzo = self.x[b.da:b.a]
        giri = [pezzo[i:f] for n, i, f in _figli(pezzo, *_interno(pezzo, 0, len(pezzo))) if n == "w:r"]
        giri = [g for g in giri if nel_documento._testo_word(g).strip()]
        return bool(giri) and all(re.search(r'<w:b(?:\s+w:val="(?:1|true|on)")?\s*/>', g.partition("<w:t")[0]) for g in giri)

    def sotto(self, i: int) -> list[int]:
        """Le righe del gruppo che sta sotto a quel titolo."""
        voci, vuoto, staccate = [], False, None
        for k in range(i + 1, len(self.b)):
            b = self.b[k]
            if not b.testo.strip():
                vuoto = True
                continue
            if self.generi[k] and (self.generi[k] == self.generi[i] or self.generi[k] in ("titolo", "#") or b.titolo and b.titolo <= (self.b[i].titolo or 9)) or b.che == "riga":
                break
            if voci and self._segnata(self.b[voci[-1]]) != self._segnata(b):   # dopo l'elenco puntato, una frase normale: non e' una voce
                break
            if vuoto:
                if staccate is False or voci and staccate is None:   # le voci sono attaccate: una riga vuota chiude il gruppo
                    break
                staccate = True
            elif voci or staccate is None:
                staccate = False
            voci.append(k)
            vuoto = False
        return voci

    @staticmethod
    def _segnata(b) -> bool:
        return bool(b.elenco or _PUNTO.match(b.testo) or _NUMERO.match(b.testo))

    def di_chi(self, i: int) -> int:
        """Il titolo sotto cui sta quella riga. -1 = nessuno."""
        return next((k for k in range(i - 1, -1, -1) if self.generi[k] and i in self.sotto(k)), -1)

    def togli(self, i: int) -> None:
        b, prima, dopo = self.b[i], self.b[i - 1] if i else None, self.b[i + 1] if i + 1 < len(self.b) else None
        da, a = b.da, b.a
        if self.tipo == "word" and ("<w:sectPr" in self.x[da:a] or "<w:drawing" in self.x[da:a] or "<w:pict" in self.x[da:a]):
            raise Errore("quella riga tiene insieme un pezzo della pagina (una foto o un cambio di formato): spostala dal suo programma")
        if self.tipo == "testo" and not self.x[da:a].endswith(("\n", "\r")) and da:   # l'ultima, senza a capo: resta senza a capo quella prima
            da -= len(self.capo) if self.x[:da].endswith(self.capo) else 1
        elif prima is not None and dopo is not None and not prima.testo.strip() and not dopo.testo.strip() and prima.che == dopo.che == b.che and self._vuota_davvero(dopo):
            a = dopo.a   # era sola fra due righe vuote: ne resta una
        self.x = self.x[:da] + self.x[a:]
        self.leggi()

    def _vuota_davvero(self, b) -> bool:
        return not re.search(r"<(?:w:drawing|w:pict|w:sectPr|w:br|draw:)", self.x[b.da:b.a])

    def metti(self, i: int, prima: bool, testo: str, pezzo: str = "") -> None:
        """Una riga dopo (o prima di) quella: vestita come le vicine, o col suo pezzo com'era."""
        vicino = self.b[i]
        if self.tipo != "testo":
            if pezzo and vicino.che == ("voce" if pezzo.startswith("<text:list-item") else "p"):
                dove = vicino.da if prima else vicino.a
                self.x = self.x[:dove] + pezzo + self.x[dove:]
            else:
                self.x = nel_documento._accanto(self.x, self.b, i, prima, [testo], self.tipo == "libre")[0]
        else:
            _m, pezzi = nel_documento._in_elenco_o_no(self.b, i, False, [testo]) if not self.generi[i] else (None, [("", testo)])
            t = pezzi[0][1]
            if not self.generi[i] and not _PUNTO.match(vicino.testo) and not _NUMERO.match(vicino.testo) and (rientro := re.match(r"[ \t]+", vicino.testo)):
                t = rientro[0] + t.strip()
            finisce = self.x[:vicino.a].endswith(("\n", "\r"))
            vuota = lambda k: not 0 <= k < len(self.b) or not self.b[k].testo.strip()  # noqa: E731
            in_mezzo = self.capo if not self.generi[i] and vuota(i - 1) and vuota(i + 1) and nel_documento._staccati(self.b) else ""
            if prima:
                self.x = self.x[:vicino.da] + t + self.capo + in_mezzo + self.x[vicino.da:]
            else:
                self.x = self.x[:vicino.a] + ("" if finisce else self.capo) + in_mezzo + t + (self.capo if finisce else "") + self.x[vicino.a:]
        self.leggi()

    def numeri(self) -> list[tuple[int, int]]:
        """Le file numerate a mano: [(il primo numero, quale fila e')], solo quelle coi numeri uno dopo l'altro."""
        return [(int(_NUMERO.match(self.b[g[0]].testo)[1]), n) for n, g in enumerate(self._file()) if [int(_NUMERO.match(self.b[i].testo)[1]) for i in g] == list(range(p := int(_NUMERO.match(self.b[g[0]].testo)[1]), p + len(g)))]

    def _file(self) -> list[list[int]]:
        gruppi: list[list[int]] = []
        for i, b in enumerate(self.b):
            if _NUMERO.match(b.testo):
                if gruppi and gruppi[-1][-1] == i - 1:
                    gruppi[-1].append(i)
                else:
                    gruppi.append([i])
        return gruppi

    def rinumera(self, erano: list[tuple[int, int]], quante: int) -> None:
        """«1. Ettore, 3. Bianca» dopo che «2. Rosa» se n'e' andata: i numeri scritti a mano tornano in fila. In Word li fa lui."""
        file = self._file()
        if self.tipo != "testo" or len(file) != quante:   # una fila e' sparita, o se n'e' divisa una: i numeri restano come sono
            return
        for primo, n in erano:
            for k, i in enumerate(self._file()[n]):
                m, b = _NUMERO.match(self.b[i].testo), self.b[i]
                if int(m[1]) != primo + k:
                    self.x = self.x[:b.da + m.start(1)] + str(primo + k) + self.x[b.da + m.end(1):]
                    self.leggi()

    def suo_pezzo(self, i: int, sorelle: list[int]) -> str:
        """In Word e LibreOffice: com'e' fatta, se ha qualcosa di suo (un link, il grassetto che le sorelle non hanno). "" = e' come le altre, e prende l'aspetto di quelle dove va."""
        if self.tipo == "testo":
            return ""
        pezzo = lambda k: self.x[self.b[k].da:self.b[k].a]  # noqa: E731
        mio, altra = pezzo(i), next((pezzo(k) for k in sorelle if k != i), "")
        if self.tipo == "word":
            colori = {nel_documento._solo(mio, a, f, "w:rPr") for n, a, f in _figli(mio, *_interno(mio, 0, len(mio))) if n == "w:r" and nel_documento._testo_word(mio[a:f]).strip()}
            ricco = len(colori) > 1 or re.search(r"<w:(?:hyperlink|fldSimple|fldChar|footnoteReference|endnoteReference|object)\b", mio)
            return mio if ricco or altra and nel_documento._carattere_word(mio) != nel_documento._carattere_word(altra) else ""
        stili = lambda p: re.findall(r'<text:(?:p|h|span)\b[^<>]*?\stext:style-name="([^"]*)"', p)  # noqa: E731
        return mio if "<text:a " in mio or len(set(stili(mio))) > 2 or altra and stili(mio) != stili(altra) else ""


# ------------------------------------------------------------------ trovare

def _quali(testi: list[str], cerca: str) -> list[int]:
    c = _nudo(cerca)
    parole, nudi = c.split(), [_nudo(t) for t in testi]
    for prova in (lambda t: t == c, lambda t: t.startswith(c + " "), lambda t: f" {c} " in f" {t} ", lambda t: len(parole) > 1 and all(p in t.split() for p in parole)) if c else ():
        if trovate := [i for i, t in enumerate(nudi) if t and prova(t)]:
            return trovate
    return []


def _riga(carta: _Carta, cerca: str, fra=None) -> int:
    dove = [i for i in (fra if fra is not None else range(len(carta.b))) if carta.b[i].testo.strip()]
    trovate = [dove[i] for i in _quali([carta.b[k].testo for k in dove], cerca)]
    if not trovate:
        raise Errore("NON C'E'\n" + cambia_parole._vicine([b.testo for b in carta.b], cerca))
    if len(trovate) > 1:
        voci = [i for i in trovate if not carta.generi[i]] if fra is None else trovate
        if len(voci) != 1:
            elenco = "; ".join(f"«{' '.join(carta.b[i].testo.split())[:70]}»" + (f" sotto «{carta.b[t].testo.strip()[:40]}»" if (t := carta.di_chi(i)) >= 0 else "") for i in trovate[:6])
            raise Errore(f"«{cerca[:60]}» c'e' in {len(trovate)} righe ({elenco}): ripeti con la riga intera, o con «da» = il titolo sotto cui sta")
        return voci[0]
    return trovate[0]


def _titolo(carta: _Carta, cerca: str) -> int:
    teste = [i for i, g in enumerate(carta.generi) if g]
    trovate = [teste[i] for i in _quali([carta.b[k].testo for k in teste], cerca)]
    if len(trovate) > 1:
        con_voci = [i for i in trovate if carta.sotto(i)]
        trovate = con_voci or trovate
    if len(trovate) > 1:
        raise Errore(f"di titoli «{cerca[:60]}» ce n'e' {len(trovate)} ({'; '.join('«' + carta.b[i].testo.strip()[:60] + '»' for i in trovate[:5])}): ripeti con «sotto» scritto per intero")
    return trovate[0] if trovate else -1


# ------------------------------------------------------------------ i nomi in fila: «Verdi: Rosa, Ettore e Bianca»

def _fila(testo: str) -> tuple[str, list[str], str, str, str] | None:
    """(«Verdi: », [i nomi], che cosa li divide, la «e» prima dell'ultimo, il punto in fondo)."""
    m = _IN_FILA.match(testo)
    if not m:
        return None
    resto = m[2].rstrip()
    coda = "." if resto.endswith(".") and not resto.endswith("..") else ""
    resto = resto[:-1] if coda else resto
    divide = ";" if ";" in resto else ","
    pezzi = [p.strip() for p in resto.split(divide)]
    e = _E_ULTIMO.search(pezzi[-1])
    if e:
        pezzi[-1:] = [pezzi[-1][:e.start()].strip(), pezzi[-1][e.end():].strip()]
    return (m[1], pezzi, divide + " ", e[1] if e else "", coda) if all(pezzi) and max(map(len, pezzi)) <= 60 else None


def _di_fila(testa: str, nomi: list[str], divide: str, e: str, coda: str) -> str:
    if e and len(nomi) > 1:
        return testa + divide.join(nomi[:-1]) + f" {e} " + nomi[-1] + coda
    return testa + divide.join(nomi) + (coda if nomi else "")


def _in_fila(carta: _Carta, mossa: dict) -> list[tuple[str, str]] | None:
    """La stessa mossa quando i nomi stanno in fila dopo il titolo: [(la riga com'era, com'e' adesso)]. None = non e' scritto cosi'."""
    file = [(i, f) for i, b in enumerate(carta.b) if b.che != "riga" and (f := _fila(b.testo))]
    chi = _nudo(mossa.get("riga") or "")
    ha = lambda f: next((k for k in _quali(f[1], chi)), None)  # noqa: E731
    da = [(i, f) for i, f in file if ha(f) is not None and (not mossa.get("da") or _quali([f[0]], mossa["da"]))]
    a = [(i, f) for i, f in file if mossa.get("sotto") and _quali([f[0]], mossa["sotto"])]
    if not a or not da or len(a) > 1:
        return None
    if any(i == a[0][0] for i, _f in da):
        raise GiaCosi(f"«{mossa['riga']}» sta gia' in «{a[0][1][0].strip(' :*')}»")
    if len(da) > 1:
        raise Errore(f"«{mossa['riga']}» c'e' in {len(da)} righe ({'; '.join('«' + f[0].strip() + '»' for _i, f in da[:5])}): ripeti con «da» = il titolo da cui toglierlo")
    (i, f), (j, g) = da[0], a[0]
    nome = f[1][ha(f)]
    return [(carta.b[i].testo, _di_fila(f[0], [n for n in f[1] if n != nome], *f[2:])), (carta.b[j].testo, _di_fila(g[0], [*g[1], nome], *g[2:]))]


# ------------------------------------------------------------------ le mosse

def _spoglia(testo: str) -> str:
    """Senza il trattino o il numero scritti a mano davanti."""
    return _NUMERO.sub("", _PUNTO.sub("", testo)).strip()


def _una(carta: _Carta, m: dict) -> str:
    """Fa una mossa. Torna che cosa e' successo."""
    chi = str(m.get("riga") or "").strip()
    if not chi:
        raise Errore("manca «riga»: quale riga spostare")
    fra = None
    if str(m.get("da") or "").strip() and (t := _titolo(carta, str(m["da"]))) >= 0 and _quali([carta.b[k].testo for k in carta.sotto(t)], chi):
        fra = carta.sotto(t)
    if altra := str(m.get("scambia_con") or "").strip():
        i, j = sorted((_riga(carta, chi, fra), _riga(carta, altra)))
        if i == j:
            raise Errore(f"«{chi}» e «{altra}» sono la stessa riga")
        a, b = carta.b[i], carta.b[j]
        if carta.tipo == "testo":
            va, vb = (re.match(r"(\s*(?:[-–•·*▪◦○●]\s+|\d{1,3}[.)]\s+)?)(.*?)(\s*)$", x.testo, re.S) for x in (a, b))
            nuovi = (va[1] + vb[2] + va[3], vb[1] + va[2] + vb[3])
            carta.x = carta.x[:a.da] + carta.x[a.da:a.a].replace(a.testo, nuovi[0], 1) + carta.x[a.a:b.da] + carta.x[b.da:b.a].replace(b.testo, nuovi[1], 1) + carta.x[b.a:]
        elif a.che != b.che:
            raise Errore(f"«{chi}» e «{altra}» stanno in due posti fatti in modo diverso: scambiale dal suo programma")
        else:
            carta.x = carta.x[:a.da] + carta.x[b.da:b.a] + carta.x[a.a:b.da] + carta.x[a.da:a.a] + carta.x[b.a:]
        carta.leggi()
        return f"«{_spoglia(a.testo)[:60]}» e «{_spoglia(b.testo)[:60]}» si sono scambiate di posto"
    sotto, vicina = str(m.get("sotto") or "").strip(), str(m.get("dopo") or m.get("prima") or "").strip()
    if not sotto and not vicina:
        raise Errore(f"dove va «{chi}»? Metti «sotto» = il titolo del gruppo, o «dopo» = la riga accanto a cui metterla")
    titolo = _titolo(carta, sotto) if sotto else -1
    if sotto and titolo < 0:
        try:
            titolo = _riga(carta, sotto)
        except Errore as exc:
            teste = [carta.b[i].testo.strip()[:50] for i, g in enumerate(carta.generi) if g and carta.sotto(i)]
            raise Errore(f"NON C'E'\n{sotto}: i gruppi qui sono " + ", ".join(f"«{t}»" for t in teste[:12]) if teste else str(exc)) from exc
    if sotto and (gia := _quali([carta.b[k].testo for k in carta.sotto(titolo)], chi)) and not m.get("in_cima") and not vicina:
        altrove = [i for i in _quali([b.testo for b in carta.b], chi) if i not in carta.sotto(titolo) and not carta.generi[i]]
        if not altrove or _nudo(carta.b[carta.sotto(titolo)[gia[0]]].testo) != _nudo(carta.b[altrove[0]].testo):
            raise GiaCosi(f"«{chi}» sta gia' sotto «{carta.b[titolo].testo.strip()[:60]}»")
    i = _riga(carta, chi, fra)
    if i == titolo or carta.generi[i] not in ("", "maiuscolo", "grassetto", "capo") and carta.sotto(i):
        raise Errore(f"«{chi}» e' il titolo di un gruppo, non una riga: si spostano le righe, una per una")
    if carta.b[i].che == "riga":
        raise Errore("quella e' la riga di una tabella: per cambiarle posto apri il documento col suo programma")
    da, testo = carta.di_chi(i), _spoglia(carta.b[i].testo)
    pezzo = carta.suo_pezzo(i, carta.sotto(da) if da >= 0 else [])
    numeri, file = carta.numeri(), len(carta._file())
    nome_da, nome_a = carta.b[da].testo.strip().rstrip(":") if da >= 0 else "", carta.b[titolo].testo.strip().rstrip(":") if titolo >= 0 else ""
    vicino = _riga(carta, vicina, carta.sotto(titolo) if titolo >= 0 and carta.sotto(titolo) else None) if vicina else -1
    if vicino == i:
        raise GiaCosi(f"«{chi}» e' gia' li'")
    carta.togli(i)
    giu = lambda k: k - 1 if k > i else k  # noqa: E731
    if i and i < len(carta.b) + 1 and titolo > i and len(carta.b) and not (0 <= giu(titolo) < len(carta.b) and carta.b[giu(titolo)].testo.strip().rstrip(":") == nome_a):
        titolo = _titolo(carta, nome_a) + 1 if _titolo(carta, nome_a) >= i else _titolo(carta, nome_a)   # se n'e' andata anche una riga vuota
    if vicina:
        vicino = _riga(carta, vicina)
        carta.metti(vicino, not str(m.get("dopo") or "").strip(), testo, pezzo)
    else:
        t = giu(titolo)
        voci = carta.sotto(t)
        carta.metti(voci[0] if voci and m.get("in_cima") else voci[-1] if voci else t, bool(voci and m.get("in_cima")), testo, pezzo)
    carta.rinumera(numeri, file)
    return f"«{testo[:60]}»" + (f": da «{nome_da[:40]}»" if nome_da and nome_da != nome_a else "") + (f" a «{nome_a[:40]}»" if nome_a else f" {'dopo' if m.get('dopo') else 'prima di'} «{vicina[:50]}»")


def _in_ordine(carta: _Carta, sotto: str, al_contrario: bool) -> str:
    """Le righe di un gruppo in ordine alfabetico."""
    if sotto:
        t = _titolo(carta, sotto)
        if t < 0:
            raise Errore("NON C'E'\n" + cambia_parole._vicine([b.testo for b in carta.b], sotto))
    else:
        gruppi = [(len(carta.sotto(i)), i) for i, g in enumerate(carta.generi) if g]
        gruppi = [g for g in gruppi if g[0] > 1]
        if len(gruppi) > 1:
            raise Errore("ci sono piu' gruppi (" + ", ".join(f"«{carta.b[i].testo.strip()[:40]}»" for _n, i in gruppi[:8]) + "): ripeti con «sotto» = quello da mettere in ordine")
        t = gruppi[0][1] if gruppi else -1
    voci = carta.sotto(t) if t >= 0 else [i for i, b in enumerate(carta.b) if b.testo.strip() and b.che != "riga"]
    if len(voci) < 2 or any(carta.b[i].che == "riga" for i in voci):
        raise Errore("li' non c'e' un elenco da mettere in ordine")
    chiave = lambda i: [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", _nudo(carta.b[i].testo)) if p]  # noqa: E731
    try:
        dopo = sorted(voci, key=chiave, reverse=al_contrario)
    except TypeError:   # «3 mele», «pere»: numeri e parole insieme
        dopo = sorted(voci, key=lambda i: _nudo(carta.b[i].testo), reverse=al_contrario)
    if dopo == voci:
        raise GiaCosi("sono gia' in quell'ordine")
    pezzi, x = {}, carta.x
    for i in voci:
        b = carta.b[i]
        m = re.match(r"(\s*(?:\d{1,3}[.)]\s+)?)(.*)$", b.testo, re.S) if carta.tipo == "testo" else None
        pezzi[i] = (m[1], m[2]) if m else ("", x[b.da:b.a])
    for posto, quale in sorted(zip(voci, dopo), key=lambda c: -c[0]):
        b = carta.b[posto]
        nuovo = x[b.da:b.a].replace(b.testo, pezzi[posto][0] + pezzi[quale][1], 1) if carta.tipo == "testo" else pezzi[quale][1]
        x = x[:b.da] + nuovo + x[b.a:]
    carta.x = x
    carta.leggi()
    return f"{len(voci)} righe" + (f" sotto «{carta.b[t].testo.strip().rstrip(':')[:40]}»" if t >= 0 else "") + (" in ordine contrario" if al_contrario else " in ordine alfabetico")


def _parole(carta: _Carta) -> list[str]:
    return sorted(p for b in carta.b for p in re.findall(r"[^\W_]+", _spoglia(b.testo)))


def _racconta(carta: _Carta, nomi: list[str]) -> str:
    """Come sono adesso i gruppi toccati."""
    righe = []
    for n in dict.fromkeys(x for x in nomi if x):
        t = _titolo(carta, n)
        if t >= 0 and (voci := carta.sotto(t)):
            righe.append(f"{carta.b[t].testo.strip().rstrip(':')[:60]}: " + ", ".join(_spoglia(carta.b[k].testo)[:60] for k in voci[:40]) + ("…" if len(voci) > 40 else ""))
        elif f := next((b.testo.strip() for b in carta.b if _fila(b.testo) and _quali([_fila(b.testo)[0]], n)), ""):
            righe.append(f[:400])
    return "\n".join(righe)


def _pulite(mosse) -> list[dict]:
    fuori = []
    for m in mosse if isinstance(mosse, list) else [mosse]:
        if not isinstance(m, dict):
            continue
        m = {str(k).strip().lower().replace(" ", "_"): v for k, v in m.items() if v not in (None, "", [], {})}
        for giusto, altri in (("riga", ("nome", "cosa", "che", "voce", "testo", "cerca", "quale")), ("sotto", ("a", "in", "verso", "gruppo", "titolo", "destinazione", "to")), ("da", ("from", "origine"))):
            m.setdefault(giusto, next((m[k] for k in altri if m.get(k)), None))
        quali = m["riga"] if isinstance(m["riga"], list) else [m["riga"]]
        fuori += [{**m, "riga": str(q)} for q in quali if q]
    return fuori


def _su(carta_di, mosse: list[dict], ordina: str, sotto: str) -> tuple[_Carta, list[str], list[str]]:
    """Tutte le mosse su quella carta. (la carta, che cosa e' successo, i gruppi toccati)."""
    carta, detto, gruppi = carta_di, [], []
    prima, gia = _parole(carta), []
    if ordina:
        detto.append(_in_ordine(carta, sotto, bool(re.match(r"(?i)contrar|decresc|desc|z|al_contr", ordina))))
        gruppi.append(sotto)
    for m in mosse:
        try:
            detto.append(_una(carta, m))
        except GiaCosi as exc:
            gia.append(str(exc))
        gruppi += [str(m.get("da") or ""), str(m.get("sotto") or "")]
    if not detto:
        raise GiaCosi("; ".join(gia) or "e' gia' cosi'")
    if _parole(carta) != prima:
        raise Errore("spostando si perdeva qualche parola, e non ho salvato niente: fallo dal suo programma")
    return carta, detto + gia, gruppi


def sposta(dati: bytes, nome: str, mosse, ordina: str = "", sotto: str = "") -> tuple[bytes, list[str], str]:
    """-> (il file nuovo, [che cosa e' successo], come sono adesso i gruppi toccati). «mosse»: [{"riga", "sotto" | "dopo" | "prima" | "scambia_con", "da", "in_cima"}]."""
    tipo = "." + nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    if tipo not in TIPI:
        raise Errore("e' una tabella: una riga cambia posto o gruppo con pc_foglio" if tipo in (".xlsx", ".xlsm", ".csv", ".ods") else f"in un file {tipo or 'cosi'} le righe non si spostano da qui: aprilo col suo programma")
    if len(dati) > cambia_parole.MASSIMO:
        raise Errore("e' troppo grande: aprilo col suo programma")
    mosse = _pulite(mosse)[:MASSIMO]
    if not mosse and not ordina:
        raise Errore("mancano le righe da spostare: «righe» = [{\"riga\": \"…\", \"sotto\": \"…\"}]")
    prova = _apri(dati, nome, tipo)
    if mosse and (cambi := _tutte_in_fila(prova, mosse)):
        fatto = dati
        for era, ora in cambi:
            fatto = cambia_parole.cambia(fatto, nome, era.strip(), ora.strip())[0]
        dopo = _apri(fatto, nome, tipo)
        if _parole_della_fila(prova) != _parole_della_fila(dopo):
            raise Errore("spostando si perdeva qualche parola, e non ho salvato niente: fallo dal suo programma")
        return fatto, [f"«{m['riga']}» a «{str(m.get('sotto') or '')}»" for m in mosse], _racconta(dopo, [str(m.get(k) or "") for m in mosse for k in ("da", "sotto")])
    detto: dict = {}

    def fai(carta: _Carta) -> _Carta:
        carta, detto["cose"], detto["gruppi"] = _su(carta, mosse, ordina, sotto)
        return carta
    fatto = _riscritto(dati, nome, tipo, fai)
    dopo = _apri(fatto, nome, tipo)
    return fatto, detto["cose"], _racconta(dopo, detto["gruppi"]) or "\n".join(b.testo.strip()[:80] for b in dopo.b if b.testo.strip())[:600]


def _parole_della_fila(carta: _Carta) -> list[str]:
    return sorted(p for b in carta.b for p in re.findall(r"[^\W_]+", b.testo) if p.lower() not in ("e", "ed", "and", "und", "et", "y"))


def _tutte_in_fila(carta: _Carta, mosse: list[dict]) -> list[tuple[str, str]]:
    """Le mosse coi nomi in fila, una dopo l'altra. [] = non sono scritti cosi'."""
    finta, cambi = _Carta("\n".join(b.testo.replace("\n", " ") for b in carta.b), "testo"), []
    for m in mosse:
        try:
            coppie = _in_fila(finta, m)
        except GiaCosi:
            if len(mosse) == 1:
                raise
            continue
        if coppie is None:
            return []
        for era, ora in coppie:
            finta.x = "\n".join(ora if b.testo == era else b.testo for b in finta.b)
            finta.leggi()
            cambi.append((era, ora))
    return cambi


def _apri(dati: bytes, nome: str, tipo: str) -> _Carta:
    if tipo in TESTI:
        return _Carta(cambia_parole._di_testo(dati, nome)[0], "testo")
    return cambia_parole._apri_documento(dati, lambda z: _carta_del_documento(z, tipo == ".odt")[0])


def _carta_del_documento(z: zipfile.ZipFile, libre: bool) -> tuple[_Carta, str, str]:
    cambia_parole.si_puo_toccare(z)
    nomi, pezzo = {v.filename: v for v in z.infolist()}, "content.xml" if libre else "word/document.xml"
    if pezzo not in nomi or nomi[pezzo].file_size > cambia_parole._PEZZO_MASSIMO:
        raise Errore("ha una struttura che da qui non si segue: aprilo col suo programma")
    x, come = cambia_parole._leggi_xml(z.read(pezzo))
    stili = cambia_parole._leggi_xml(z.read("word/styles.xml"))[0] if not libre and "word/styles.xml" in nomi else ""
    if not libre and "word/settings.xml" in nomi and re.search(r'<w:documentProtection\b[^<>]*w:enforcement="(?:1|true|on)"', cambia_parole._leggi_xml(z.read("word/settings.xml"))[0]):
        raise Errore("e' protetto: chi l'ha fatto non lascia cambiarlo. Serve la password, o l'originale senza protezione")
    return _Carta(x, "libre" if libre else "word", stili), pezzo, come


def _riscritto(dati: bytes, nome: str, tipo: str, fai) -> bytes:
    """Il file con dentro quello che «fai» ha cambiato; tutto il resto byte per byte."""
    if tipo in TESTI:
        testo, come = cambia_parole._di_testo(dati, nome)
        return fai(_Carta(testo, "testo")).x.encode(come, "surrogatepass" if come.startswith("utf-16") else "strict")

    def dentro(z: zipfile.ZipFile) -> bytes:
        with z:
            carta, pezzo, come = _carta_del_documento(z, tipo == ".odt")
            nuovo, fuori = fai(carta).x, io.BytesIO()
            nel_documento.ElementTree.fromstring(re.sub(r"^\s*<\?xml[^<>]*\?>", "", nuovo).encode("utf-8"))
            with zipfile.ZipFile(fuori, "w") as w:
                for v in z.infolist():
                    w.writestr(v, nuovo.encode(come) if v.filename == pezzo else z.read(v), compress_type=v.compress_type)
        return fuori.getvalue()
    return cambia_parole._apri_documento(dati, dentro)


# ------------------------------------------------------------------ una riga che se ne va

def togli(dati: bytes, nome: str, cerca: str) -> tuple[bytes, str] | None:
    """«Togli Rosa»: se e' una riga intera (o un nome in fila) se ne va la riga, non resta il buco. -> (il file nuovo, la riga tolta), o None: sono parole in mezzo a una frase, e si tolgono e basta."""
    tipo = "." + nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    cerca = cambia_parole._spoglia(cerca)
    if tipo not in TIPI or "\n" in cerca or len(dati) > cambia_parole.MASSIMO or not _nudo(cerca):
        return None
    carta, c = _apri(dati, nome, tipo), _nudo(cerca)
    intere = [i for i, b in enumerate(carta.b) if b.che != "riga" and b.testo.strip() and _nudo(b.testo) == c]
    file = [(i, f, k) for i, b in enumerate(carta.b) if b.che != "riga" and (f := _fila(b.testo)) for k, n in enumerate(f[1]) if _nudo(n) == c]
    if len(intere) == 1 and not file and not (carta.generi[intere[0]] and carta.sotto(intere[0])):
        tolta = carta.b[intere[0]].testo.strip()

        def fai(carta: _Carta) -> _Carta:
            numeri, file = carta.numeri(), len(carta._file())
            carta.togli(intere[0])
            carta.rinumera(numeri, file)
            return carta
        return _riscritto(dati, nome, tipo, fai), tolta
    if len(file) == 1 and not intere:
        i, f, k = file[0]
        nomi = [n for j, n in enumerate(f[1]) if j != k]
        return cambia_parole.cambia(dati, nome, carta.b[i].testo.strip(), _di_fila(f[0], nomi, *f[2:]).strip())[0], f[1][k]
    return None
