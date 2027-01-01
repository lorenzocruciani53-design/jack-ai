"""Una riga intera che cambia posto, o se ne va: «sposta Rosa dai Verdi ai Gialli», «togli il latte dalla lista», «metti in ordine alfabetico gli invitati» (25/12/2026).

Provando Jack con un'AI vera: «nelle squadre delle bocce sposta Rosa dai Verdi ai Gialli e Bruno nei Blu». Nel file ogni nome sta sulla sua riga, sotto alla sua squadra. Di strumenti c'era solo
«cambia queste parole in queste altre»: l'AI ha scritto «Rosa» in fondo al file, sotto alla merenda, e nei Verdi e' rimasta. Qui la riga si prende da dove sta e si mette in fondo al gruppo dove va, col
segno e col numero delle vicine, e in Word e LibreOffice col loro aspetto. Vale anche coi nomi in fila, «Verdi: Rosa, Ettore e Bianca».

Una riga e quelle che le stanno sotto (il telefono scritto piu' in dentro, un punto dentro al punto) sono un blocco solo: vanno insieme. O la modifica e' giusta, o si dice perche' no e il file resta
identico: prima di salvare si controlla che ogni riga ci sia ancora, con le sue note, i commenti, i segnalibri e le caselle.

sposta() e togli() girano sul PC, da file_pc; _Carta serve anche al server (righe_dette.py), per sapere chi sta sotto a che cosa.
Errore = (perche', com'e' scritto li' vicino); non e' stato toccato niente."""
from __future__ import annotations

import io
import re
import zipfile
from collections import Counter
from functools import lru_cache

from . import cambia_parole, nel_documento
from .nel_documento import _figli, _interno, _NON_UN_MESE, _nudo, _NUMERO, _PUNTO, _senza, _solo, _SPUNTA, _TOTALE

Errore, GiaCosi = cambia_parole.Errore, cambia_parole.GiaCosi
TESTI = (".txt", ".md", ".log", ".tex")
TIPI = (*TESTI, *nel_documento.TIPI)
MASSIMO = 200          # righe in una volta
_I = re.IGNORECASE
_SEGNATO = re.compile(r"^\s*+(?:[*_=~-]{2,6}|\[)\s?[^*_=~\[\]]{2,60}+(?:[*_=~-]{2,6}|\])\s?:?\s*+$")
_IN_FILA = re.compile(r"^(\s*+(?:[-–•·*]\s+)?\**[^:,;\n]{1,60}+:\**\s+)(\S.*)$", re.S)   # «Verdi: Rosa, Ettore, Bianca»
_E_ULTIMO = re.compile(r"\s+(e|ed|and|&|und|et|y)\s+(?=[^,;]+$)")
_STACCA = re.compile(r"^\s*+[-=_*~#.·—–]{3,}\s*+$")   # una riga fatta solo di segni
# Il seguito della riga di prima, anche quando non sta piu' in dentro: «(tel. 06 123)», un numero di telefono, un indirizzo di posta.
_SEGUITO = re.compile(r"^\s*+(?:[(→↳]|->|=>|(?:tel|cell|cellulare|telefono|mob|mobile|phone|handy|fax|e-?mail|mail|t[eé]l[eé]phone|tel[eé]fono|m[oó]vil|telefone)\b\s?[.:]?\s|\+?\d[\d ./-]{6,}$|"
                      r"[^\s@]{1,60}@[^\s@]{1,60}$)", _I)
_SEGNO_DAVANTI = re.compile(rf"(\s*+(?:[-–•·*▪◦○●]\s++|\d{{1,3}}[.)]\s++{_NON_UN_MESE})?+)(.*)$", re.S | _I)
_NUMERO_DAVANTI = re.compile(rf"(\s*+(?:\d{{1,3}}[.)]\s++{_NON_UN_MESE})?+)(.*)$", re.S | _I)
_CIFRE = re.compile(r"\d{1,3}")
_E_UN_ALTRO = re.compile(r"\s*+(?:[,;/&+]\s*+|(?:e|ed|and|und|et|y|o|oder|or|ou)\s++)([^\W\d_][^,;]*)")
_INDIRIZZI = {"via", "viale", "piazza", "corso", "largo", "vicolo", "strada", "loc", "località", "rue", "calle", "avenida", "rua"}

_UNITA = set("kg hg g gr mg grammi grammo etto etti chilo chili kilo kilos l lt lt. litro litri cl ml dl pz pezzo pezzi conf confezione confezioni pacco pacchi pacchetto pacchetti bottiglia bottiglie "
             "lattina lattine scatola scatole "
             "scatoletta scatolette vasetto vasetti busta buste bustina bustine dozzina dozzine fetta fette mazzo mazzi rotolo rotoli cassa casse sacco sacchi barattolo barattoli euro eur € $ % x n nr no "
             "di d of de da circa ca a pcs pc piece "
             "pieces bottle bottles can cans pack packs box boxes dozen liter liters litre litres pound pounds lb lbs oz stuck st flasche flaschen packung packungen dose dosen bouteille bouteilles paquet "
             "paquets boite boites botella botellas "
             "paquete paquetes caja cajas litros garrafa garrafas caixa caixas pacote pacotes gramos gramas cm mm m mt metri metro ore ora".split())
_A_PAROLE = set("un uno una due tre quattro cinque sei sette otto nove dieci dodici mezzo mezza mezzi one two three four five six half ein eine zwei drei vier funf deux trois quatre cinq dos tres cuatro "
                "cinco dois quatro".split())
_TITOLI_DI_CORTESIA = set("sig signor signora signorina dott dr dottor dottoressa dottssa ing avv geom rag arch prof professor professoressa don suor padre zio zia nonno nonna mr mrs ms miss herr frau mme "
                          "sr sra senor senora".split())

_ARTICOLI = set("il lo la i gli le l un uno una the a an der die das den ein eine einen les une des el los las unos unas o os as um uma".split())   # «- il pane» e' il pane


def _vuota(b) -> bool:
    return not b.testo.strip()


def _spoglia(testo: str) -> str:
    """Senza il trattino o il numero scritti a mano davanti."""
    return _NUMERO.sub("", _PUNTO.sub("", testo)).strip()


# Le stesse righe si riguardano a ogni mossa: di quelle corte ci si ricorda.
@lru_cache(maxsize=4096)
def _in_parole(testo: str) -> tuple[str, tuple]:
    """(la riga senza segni davanti, ((parola, da, a), ...))."""
    t = _SPUNTA.sub("", _spoglia(testo))
    return t, tuple((m[0], m.start(), m.end()) for m in re.finditer(r"[\w€$%]+", cambia_parole._liscio(t)))


@lru_cache(maxsize=4096)
def _ha_un_segno(testo: str) -> bool:
    return bool(_PUNTO.match(testo) or _NUMERO.match(testo) or _SPUNTA.match(testo) and _spoglia(testo))


def _e_quanto(parole: list[str]) -> bool:
    """«2 litri», «x2», «1,20 €», «di 3 pezzi»: dice solo quanto, niente che sia un'altra cosa."""
    numeri = sum(1 for p in parole if p[:1].isdigit() or p in _A_PAROLE or re.fullmatch(r"x\d+", p))
    return 0 < numeri and len(parole) <= 7 and all(p in _UNITA or p in _A_PAROLE or re.fullmatch(r"x?\d+[a-z]{0,2}", p) for p in parole)


def _e_frase(testo: str) -> bool:
    """Una frase, e non la voce di un elenco: «Rosa porta il pane.»"""
    parole = testo.split()
    return len(parole) > 14 or len(parole) > 3 and testo.rstrip().endswith((".", "!", "?", "…", ";"))


def _nomina(testo: str, cerca: list[str]) -> int:
    """Quella riga e' proprio lei? 3 = uguale; 2 = comincia cosi' («Rossi Ada, 4 persone»); 1 = prima ha solo un altro nome o quanto («Zia Rosa», «2 litri di latte»);
    -1 = sta in fila con altri («Rosa, Ettore e Bianca»); 0 = no, o la nomina e basta («il pane di Rosa»)."""
    t, pezzi = _in_parole(testo) if len(testo) < 400 else _in_parole.__wrapped__(testo)
    parole, n = [p[0] for p in pezzi], len(cerca)
    if not n or not parole:
        return 0
    if parole == cerca:
        return 3
    k = next((i for i in range(min(len(parole) - n, 4) + 1) if parole[i:i + n] == cerca), -1) if len(parole) > n else -1
    if k < 0:
        return 1 if 1 < n <= len(parole) <= n + 2 and set(cerca) <= set(parole) and not _e_frase(t) else 0
    if _e_frase(t):
        return 0
    dopo = t[pezzi[k + n - 1][2]:]
    in_fila = _E_UN_ALTRO.match(dopo)
    if in_fila and in_fila[1][0].isupper() and not _SEGUITO.match(in_fila[1]) and in_fila[1].split()[0].lower() not in _INDIRIZZI or k and re.search(r"[,;/&+]|\s(?:e|ed|and|und|et|y)\s", t[:pezzi[k][1]]):
        return -1
    if not k:
        return 2
    prima = [t[da:a] for _p, da, a in pezzi[:k]]
    return 1 if _e_quanto(parole[:k]) or all(p[0].isupper() or q in _TITOLI_DI_CORTESIA or q in _ARTICOLI for p, q in zip(prima, parole)) and k <= 3 else 0


class _Carta:
    """Un file di testo, un Word o un testo di LibreOffice: le sue righe nell'ordine in cui si leggono, e come se ne toglie, se ne mette e se ne scambia una."""

    def __init__(self, x: str, tipo: str, stili: str = ""):
        self.x, self.tipo, self.stili = x, tipo, stili
        self.segni: dict = {}   # dove sono finite le righe appena messe: {chi: a che punto del testo}
        self.leggi()

    def leggi(self) -> None:
        if self.tipo == "word":
            self.b = nel_documento._blocchi_word(self.x, self.stili)
        elif self.tipo == "libre":
            self.b = nel_documento._blocchi_libre(self.x)
        else:
            self.righe, self.b, da = nel_documento._righe(self.x), [], 0
            for r in self.righe:
                t = r.rstrip("\r\n")
                self.b.append(nel_documento._Blocco("p", da, da + len(r), t, livello=len(re.match(r"[ \t\u00a0]*", t)[0].expandtabs(4))))
                da += len(r)
        self.generi = self._generi()

    def _generi(self) -> list[str]:
        """Che cosa fa da titolo a un gruppo di righe, e di che genere e': un titolo vero, «Verdi:», «VERDI», «**Verdi**», «# Verdi», tutto in grassetto, quella sopra a un elenco coi punti, o la prima di un gruppo
        staccato dagli altri."""
        fuori, n = [], len(self.b)
        for b in self.b:
            t = b.testo.strip()
            lettere = [c for c in t if c.isalpha()]
            fuori.append("" if not t or b.che != "p" else "titolo" if b.titolo else "#" if re.match(r"#{1,6}\s", t) else ":" if t.endswith(":") and len(t) <= 80 else "segni" if _SEGNATO.match(t) and not _SPUNTA.match(t)
                         else "maiuscolo" if len(lettere) >= 2 and len(t) <= 60 and t == t.upper() and t != t.lower() else "grassetto" if self._grassa(b) and len(t) <= 80 else "")
        pieni = sum(1 for b in self.b if b.testo.strip())
        for genere in ("maiuscolo", "grassetto"):   # se lo sono quasi tutte, non distingue niente
            if fuori.count(genere) * 5 > pieni * 3:
                fuori = ["" if g == genere else g for g in fuori]
        vuota = lambda k: not 0 <= k < n or not self.b[k].testo.strip()  # noqa: E731
        # «Frutta», e sotto «- mele», «- pere». Con la minuscola potrebbe essere il seguito della voce di prima: vale solo se nel file si fa cosi' anche dove una voce prima non c'e'.
        sopra = [i for i in range(n - 1) if not fuori[i] and self.b[i].che == "p" and not vuota(i) and not self._segnata(self.b[i]) and not vuota(i + 1) and self._segnata(self.b[i + 1]) and self.b[i + 1].che != "riga"
                 and self.b[i + 1].livello >= self.b[i].livello and self._da_titolo(self.b[i].testo)]
        minuscole = any(self.b[i].testo.strip()[0].islower() and vuota(i - 1) for i in sopra)
        for i in sopra:
            if not self.b[i].testo.strip()[0].islower() or minuscole and len(self.b[i].testo.split()) <= 4:
                fuori[i] = "voci"
        capi = [i for i in range(n) if not vuota(i) and vuota(i - 1) and not vuota(i + 1) and self.b[i].che == "p" and not self._segnata(self.b[i])]
        for i in capi if len(capi) > 1 else ():
            fuori[i] = fuori[i] or "capo"
        return fuori

    @staticmethod
    def _da_titolo(testo: str) -> bool:
        t = testo.strip()
        return len(t) <= 80 and len(t.split()) <= 8 and t[-1] not in ".,;!?…" and not _SEGUITO.match(t) and not _e_quanto(_nudo(t).split()) and any(c.isalpha() for c in t)

    def _grassa(self, b) -> bool:
        if self.tipo != "word":
            return False
        pezzo = self.x[b.da:b.a]
        giri = [pezzo[i:f] for n, i, f in _figli(pezzo, *_interno(pezzo, 0, len(pezzo))) if n == "w:r"]
        giri = [g for g in giri if nel_documento._testo_word(g).strip()]
        return bool(giri) and all(re.search(r'<w:b(?:\s+w:val="(?:1|true|on)")?\s*/>', g.partition("<w:t")[0]) for g in giri)

    @staticmethod
    def _segnata(b) -> bool:
        return b.elenco or _ha_un_segno(b.testo[:400])

    # ---------------------------------------------------------------- chi sta con chi

    def fine(self, i: int) -> int:
        """Dove finisce il blocco di quella riga: lei e le sue figlie, che stanno piu' in dentro o ne sono il seguito senza segno. Si spostano insieme: da sole passerebbero a quella di sopra."""
        b, n, k = self.b[i], len(self.b), i + 1
        if b.che == "riga" or _vuota(b) or self.generi[i] in ("titolo", "#", ":", "segni"):
            return i + 1
        segnata, seguito = self._segnata(b), bool(_SEGUITO.match(b.testo))
        if self.generi[i] and not segnata and k < n and not _vuota(self.b[k]) and self._segnata(self.b[k]):   # «Rosa», e sotto «- tel. 333», «- via Roma»
            while k < n and not _vuota(self.b[k]) and self.b[k].che != "riga" and self._segnata(self.b[k]) and not self.generi[k]:
                k = self.fine(k)
            return k
        fine, staccata = k, False
        while k < n:
            c = self.b[k]
            if c.che == "riga":
                break
            if _vuota(c):
                k, staccata = k + 1, True
                continue
            if c.livello >= b.livello + 2 and self.generi[k] not in ("titolo", "#") and not (staccata and (self.generi[k] or not segnata)):
                k = fine = k + 1
                staccata = False
                continue
            if staccata or self.generi[k] or self._segnata(c) or not any(x.isalnum() for x in c.testo):
                break
            primo = c.testo.strip()[0]
            if not (_SEGUITO.match(c.testo) and not seguito or segnata and (primo.islower() or primo.isdigit() or not primo.isalnum())):
                break
            k = fine = k + 1
        return fine

    def sotto(self, i: int) -> list[int]:
        """Le righe del gruppo che sta sotto a quel titolo: una per blocco, senza le loro figlie."""
        voci, vuoto, staccate, k, n = [], False, None, i + 1, len(self.b)
        if not self.generi[i] and (fine := self.fine(i)) > i + 1:   # non ha l'aria di un titolo, ma ha delle righe sue
            while k < fine:
                if not _vuota(self.b[k]):
                    voci.append(k)
                k = max(k + 1, self.fine(k))
            return voci
        while k < n:
            b = self.b[k]
            if _vuota(b):
                k, vuoto = k + 1, True
                continue
            if self.generi[k] and (self.generi[k] == self.generi[i] or self.generi[k] in ("titolo", "#") or b.titolo and b.titolo <= (self.b[i].titolo or 9)) or b.che == "riga":
                break
            if _STACCA.match(b.testo):   # «-----» sotto al titolo, o alla fine del gruppo
                if voci:
                    break
                k, vuoto = k + 1, False
                continue
            if voci and self.b[voci[0]].livello >= self.b[i].livello + 2 and b.livello < self.b[voci[0]].livello - 1:   # torna in fuori: e' una sorella del titolo
                break
            if voci and self._segnata(self.b[voci[-1]]) != self._segnata(b):   # dopo l'elenco puntato, una frase normale: non e' una voce
                if not (self._segnata(b) and all(_e_frase(self.b[v].testo) for v in voci)):
                    break
                voci, staccate = [], None   # le frasi che lo presentano
            if vuoto and staccate is False:   # le voci sono attaccate: una riga vuota chiude il gruppo
                break
            staccate = vuoto
            voci.append(k)
            k, vuoto = self.fine(k), False
        return voci

    def blocco_di(self, i: int) -> int:
        """La prima riga del blocco in cui sta quella."""
        return next((k for k in range(i - 1, max(-1, i - 200), -1) if not _vuota(self.b[k]) and not self.generi[k] and self.fine(k) > i and self.blocco_di(k) == k), i) if i and not self.generi[i] else i

    def di_chi(self, i: int) -> int:
        """Il titolo sotto cui sta quella riga. -1 = nessuno."""
        testa = self.blocco_di(i)
        return next((k for k in range(testa - 1, -1, -1) if self.generi[k] and testa in self.sotto(k)), -1)

    # ---------------------------------------------------------------- prendere un pezzo

    def posto(self, i: int) -> tuple[int, int]:
        """Da dove a dove sta quel blocco. Se fra una riga e l'altra c'e' altro (una tabella, un riquadro che finisce li'), non e' un pezzo solo."""
        da, a = self.b[i].da, self.b[i].a
        for b in self.b[i + 1:self.fine(i)]:
            if b.da >= a and self.tipo != "testo" and self.x[a:b.da].strip():
                raise Errore(f"«{self._corta(i)}» e le righe che le stanno sotto non sono attaccate (in mezzo c'e' una tabella, un riquadro o la fine di un elenco): spostala dal suo programma")
            a = max(a, b.a)
        return da, a

    def _corta(self, i: int) -> str:
        return " ".join(_spoglia(self.b[i].testo).split())[:60]

    def _si_stacca(self, i: int, resta_il_paragrafo: bool = False) -> None:
        """Con quella riga se ne andrebbe un pezzo della pagina? Allora no, e si dice quale. «resta_il_paragrafo»: cambiano posto solo le parole, e l'interruzione di sezione resta li'."""
        if self.tipo == "testo":
            return
        da, a = self.posto(i)
        pezzo, chi = self.x[da:a], self._corta(i)
        if re.search(r"<(?:w:drawing|w:pict|w:object|draw:\w)", pezzo):
            raise Errore(f"nella riga «{chi}» c'e' una foto o un disegno: spostala dal suo programma")
        if re.search(r'<w:br\b[^<>]*w:type="(?:page|column)"', pezzo) or not resta_il_paragrafo and self._salta_pagina(pezzo):
            raise Errore(f"la riga «{chi}» tiene un'interruzione di pagina o di sezione, che se ne andrebbe con lei: spostala dal suo programma")
        if "<w:sectPr" in pezzo and not (resta_il_paragrafo and self.fine(i) == i + 1):
            raise Errore(f"la riga «{chi}» tiene un'interruzione di sezione, che se ne andrebbe con lei: spostala dal suo programma")
        if re.search(r"<w:rPr>(?:(?!</w:rPr>).){0,300}?<w:(?:del|moveFrom)\b", _solo(self.x, self.b[i].da, self.b[i].a, "w:pPr"), re.S):
            raise Errore(f"la riga «{chi}» ha una modifica da accettare o rifiutare: decidila nel suo programma, e poi si sposta")
        if che := _a_cavallo(pezzo, self.x):
            raise Errore(f"{che} comincia nella riga «{chi}» e finisce in un'altra (o al contrario), e spostandola si romperebbe: spostala dal suo programma")
        prima, dopo = self.x[max(0, da - 300):da].rstrip(), self.x[a:a + 300].lstrip()
        if not resta_il_paragrafo and (prima.endswith("<w:sdtContent>") and dopo.startswith("</w:sdtContent>") or prima.endswith("</w:tbl>") and not dopo.startswith(("<w:p>", "<w:p "))):
            raise Errore(f"la riga «{chi}» e' da sola in un riquadro o subito dopo una tabella, e senza di lei il documento non starebbe insieme: spostala dal suo programma")

    def _salta_pagina(self, pezzo: str) -> bool:
        if self.tipo == "word":
            return bool(re.search(r'<w:pageBreakBefore(?:\s+w:val="(?:1|true|on)")?\s*/>', pezzo))
        for stile in set(re.findall(r'<text:[ph]\b[^<>]*\stext:style-name="([^"]*)"', pezzo)):
            come = re.search(rf'<style:style\b[^<>]*\sstyle:name="{re.escape(stile)}"[^<>]*>', self.x)
            if come and (re.search(r'style:master-page-name="[^"]+"', come[0]) or not come[0].endswith("/>") and re.search(r'fo:break-(?:before|after)="(?:page|'
                r'column)"', self.x[come.end():self.x.find("</style:style>", come.end())])):
                return True
        return False

    def _davvero_vuota(self, b) -> bool:
        """Un paragrafo vuoto vuoto: ne' un segnalibro, ne' una foto, ne' un salto di pagina, ne' una riga disegnata da un margine all'altro."""
        pezzo = self.x[b.da:b.a]
        return self.tipo == "testo" or not self._ha_una_linea(pezzo) and not _nomi(pezzo) - {"w:p", "w:r", "text:p", "text:span", "w:proofErr", "w:lastRenderedPageBreak", "text:soft-page-break"} and "<w:sectPr" not in pezzo and not self._salta_pagina(pezzo)

    def _ha_una_linea(self, pezzo: str) -> bool:
        """«---» battuto in Word: un paragrafo vuoto col bordo sotto."""
        if self.tipo == "word":
            return "<w:pBdr>" in pezzo
        stile = re.match(r'<text:[ph]\b[^<>]*?\stext:style-name="([^"]*)"', pezzo)
        come = stile and re.search(rf'<style:style\b[^<>]*\sstyle:name="{re.escape(stile[1])}"[^<>]*(?<!/)>(?:(?!</style:style>).)*', self.x, re.S)
        return bool(stile and "horizontal" in stile[1].lower() or come and re.search(r'\sfo:border(?:-top|-bottom)?="(?!none)', come[0]))

    def _via(self, i: int) -> tuple[int, int]:
        """Che cosa si taglia togliendo quel blocco: anche una delle due righe vuote, se stava da solo in mezzo."""
        (da, a), f = self.posto(i), self.fine(i)
        if self.tipo == "testo" and i and not self.x[da:a].endswith(("\n", "\r")):   # l'ultima, senza a capo: resta senza a capo quella prima
            return da - len(self.righe[i - 1]) + len(self.b[i - 1].testo), a
        if 0 < i and f < len(self.b) and _vuota(self.b[i - 1]) and _vuota(self.b[f]) and self.b[i - 1].che == self.b[f].che == self.b[i].che and not self.x[a:self.b[f].da].strip() and self._davvero_vuota(self.b[f]):
            a = self.b[f].a
        return da, a

    # ---------------------------------------------------------------- vestirlo come le vicine

    def _righe_vestite(self, i: int, j: int) -> list[str]:
        """In un file di testo: le righe di quel blocco col segno, il numero e il rientro di quella accanto a cui vanno (-1 = nessuna: com'erano)."""
        righe = [b.testo for b in self.b[i:self.fine(i)]]
        era = re.match(r"[ \t]*", righe[0])[0]
        if j >= 0:
            m, n = _SEGNO_DAVANTI.match(self.b[j].testo), _NUMERO.match(self.b[j].testo)
            prima = f"{m[1][:n.start(1)]}{int(n[1]) + 1}{m[1][n.end(1):]}" if n else m[1]   # poi i numeri si rimettono in fila
            righe[0] = prima + _SEGNO_DAVANTI.match(righe[0])[2]
        ora = re.match(r"[ \t]*", righe[0])[0]
        return [righe[0], *(ora + r[len(era):] if r.startswith(era) and r.strip() else r for r in righe[1:])]

    def _semplice(self, i: int) -> bool:
        """Solo parole, tabulazioni e a capo: si puo' riscrivere come le vicine senza perdere niente. Tutto il resto (note, commenti, caselle, trattini fissi) si porta dietro com'e'."""
        if self.fine(i) > i + 1:
            return False
        pezzo = self.x[self.b[i].da:self.b[i].a]
        if self.tipo == "word":
            return not _nomi(pezzo) - {"w:p", "w:r", "w:t", "w:tab", "w:br", "w:cr", "w:proofErr", "w:lastRenderedPageBreak"} and not re.search(r"<w:(?:pPrChange|rPrChange|ins|del|moveFrom|moveTo|framePr)\b", pezzo)
        return not _nomi(pezzo) - {"text:p", "text:span", "text:s", "text:tab", "text:line-break", "text:list-item", "text:soft-page-break"} and len(re.findall(r"<text:p[\s>]", pezzo)) == 1

    def _come_le_altre(self, i: int, sorelle: list[int]) -> bool:
        """Non ha niente di suo nell'aspetto (il grassetto che le sorelle non hanno)."""
        pezzo = lambda k: self.x[self.b[k].da:self.b[k].a]  # noqa: E731
        mio, altra = pezzo(i), next((pezzo(k) for k in sorelle if k != i), "")
        if self.tipo == "word":
            colori = {_solo(mio, a, f, "w:rPr") for n, a, f in _figli(mio, *_interno(mio, 0, len(mio))) if n == "w:r" and nel_documento._testo_word(mio[a:f]).strip()}
            return len(colori) <= 1 and (not altra or nel_documento._carattere_word(mio) == nel_documento._carattere_word(altra))
        stili = lambda p: re.findall(r'<text:(?:p|h|span)\b[^<>]*\stext:style-name="([^"]*)"', p)  # noqa: E731
        return len(set(stili(mio))) <= 2 and (not altra or stili(mio) == stili(altra))

    def _pezzo_vestito(self, i: int, j: int) -> str:
        """In Word e LibreOffice: il blocco pronto da mettere accanto a quella riga (-1 = sotto a un titolo che non ha ancora niente: com'era)."""
        da, a = self.posto(i)
        pezzo, b = self.x[da:a], self.b[i]
        if j < 0:
            return f"{b.lista}{pezzo}</text:list>" if b.che == "voce" else pezzo
        c, sorelle = self.b[j], self.sotto(t) if (t := self.di_chi(i)) >= 0 else []
        modello, segno, suo = self.x[c.da:c.a], _SEGNO_DAVANTI.match(c.testo)[1].strip(), _SEGNO_DAVANTI.match(b.testo)[1].strip()
        if self._semplice(i) and self._come_le_altre(i, sorelle):
            testo = nel_documento._in_elenco_o_no(self.b, j, False, [_spoglia(b.testo)])[1][0][1]
            return nel_documento._paragrafo_word(modello, testo) if self.tipo == "word" else nel_documento._voce_libre(modello, testo) if c.che == "voce" else nel_documento._paragrafo_libre(modello, testo)
        if not (b.elenco and c.elenco) and (segno != suo or suo[:1].isdigit()):
            raise Errore(f"«{self._corta(i)}» ha dentro qualcosa di suo (un link, una nota, una casella) e il trattino o il numero li' sono scritti a mano: spostala dal suo programma")
        sorella = next((self.x[self.b[k].da:self.b[k].a] for k in sorelle if k != i), "")
        return self._vesti_word(i, pezzo, modello, sorella) if self.tipo == "word" else self._vesti_libre(b, c, pezzo, modello, sorella)

    def _vesti_word(self, i: int, pezzo: str, modello: str, sorella: str) -> str:
        """Le parole restano com'erano, con tutto quello che hanno dentro; il paragrafo prende l'aspetto (e l'elenco) di quello accanto, se non ne aveva uno suo."""
        testa = self.x[self.b[i].da:self.b[i].a]
        mia, sua, altra = (_solo(p, 0, len(p), "w:pPr") for p in (testa, modello, sorella or testa))
        if "<w:pPrChange" not in mia and _nuda(mia) == _nuda(altra):
            nuova = _con_dentro(_nuda(sua), [_solo(mia, 0, len(mia), "w:rPr") if mia else ""])
        else:
            nuova = mia
            for che in ("w:numPr", "w:pStyle"):
                a, b = _solo(mia, 0, len(mia), che) if mia else "", _solo(sua, 0, len(sua), che) if sua else ""
                nuova = nuova.replace(a, b, 1) if a and b else nuova
        apre = re.match(r"<w:p\b[^<>]*>", testa)[0]
        fuori = apre + nuova + testa[len(apre):].replace(mia, "", 1) if not apre.endswith("/>") else testa
        era, ora = (re.search(r'<w:numId w:val="(\d+)"', p) for p in (mia, nuova))
        figlie = pezzo[len(testa):]
        return fuori + (figlie.replace(era[0], ora[0]) if era and ora else figlie)

    def _vesti_libre(self, b, c, pezzo: str, modello: str, sorella: str) -> str:
        stile = lambda p: re.search(r'<text:[ph]\b[^<>]*\stext:style-name="([^"]*)"', p)  # noqa: E731
        mio, suo, altro = stile(pezzo), stile(modello), stile(sorella or pezzo)
        if mio and suo and altro and mio[1] == altro[1]:
            pezzo = pezzo[:mio.start(1)] + suo[1] + pezzo[mio.end(1):]
        if b.che == c.che:
            return pezzo
        if c.che == "voce":
            return f"<text:list-item>{pezzo}</text:list-item>"
        dentro = _figli(pezzo, *_interno(pezzo, 0, len(pezzo)))
        if len(dentro) != 1 or dentro[0][0] not in ("text:p", "text:h"):
            raise Errore(f"«{' '.join(b.testo.split())[:60]}» e' la voce di un elenco, con altre righe dentro, e li' un elenco non c'e': spostala dal suo programma")
        return pezzo[dentro[0][1]:dentro[0][2]]

    # ---------------------------------------------------------------- cambiare

    def _cambia(self, *cambi: tuple[int, int, str]):
        """Piu' pezzi in un colpo solo. Torna dove e' finito ogni punto di prima (None = se n'e' andato)."""
        pezzi, fin_qui, cambi = [], 0, sorted(cambi, key=lambda c: c[:2])
        for da, a, nuovo in cambi:
            if da < fin_qui:
                raise Errore("quelle righe stanno una dentro l'altra: spostale una alla volta")
            pezzi += [self.x[fin_qui:da], nuovo]
            fin_qui = a
        self.x = "".join([*pezzi, self.x[fin_qui:]])

        def adesso(p):
            sposta = 0
            for da, a, nuovo in cambi if p is not None else ():
                if p >= a:
                    sposta += len(nuovo) - (a - da)
                elif p >= da:
                    return None
            return None if p is None else p + sposta
        self.segni = {k: adesso(p) for k, p in self.segni.items()}
        return adesso

    def _numerate(self) -> list[tuple[int, int, list[int]]]:
        """Le file numerate a mano, coi numeri uno dopo l'altro: (il primo, di quanto crescono, le righe). In Word e LibreOffice li fa il programma."""
        fuori, fatte, i = [], set(), 0
        for i, b in enumerate(self.b) if self.tipo == "testo" else ():
            m = _NUMERO.match(b.testo)
            if not m or i in fatte:
                continue
            righe, numeri, k = [i], [int(m[1])], self.fine(i)
            while k < len(self.b):
                if _vuota(self.b[k]):
                    k += 1
                    continue
                altro = _NUMERO.match(self.b[k].testo)
                if not altro or altro[2] != m[2] or abs(self.b[k].livello - b.livello) > 1 or int(altro[1]) != numeri[-1] + 1 and not (int(altro[1]) == numeri[-1] and len(set(numeri)) == 1):
                    break
                righe.append(k)
                numeri.append(int(altro[1]))
                k = self.fine(k)
            fatte.update(righe)
            fuori.append((numeri[0], 0 if len(numeri) > 1 and numeri[1] == numeri[0] else 1, righe))
        return fuori

    def _rinumera(self, file: list[tuple[int, int, list[int]]]) -> None:
        """«1. Ettore, 3. Bianca» dopo che «2. Rosa» se n'e' andata: i numeri tornano in fila, tutti in una volta."""
        cambi = []
        for primo, passo, posti in file:
            for k, p in enumerate(sorted(p for p in posti if p is not None)):
                m = _CIFRE.match(self.x, p)
                if m and int(m[0]) != primo + k * passo:
                    cambi.append((m.start(), m.end(), str(primo + k * passo)))
        if cambi:
            self._cambia(*cambi)

    def _coi_numeri(self) -> list[tuple[int, int, list[int]]]:
        return [(primo, passo, [self.b[k].da + _NUMERO.match(self.b[k].testo).start(1) for k in righe]) for primo, passo, righe in self._numerate()]

    def togli(self, i: int) -> None:
        self._si_stacca(i)
        file = self._coi_numeri()
        adesso = self._cambia((*self._via(i), ""))
        self._rinumera([(primo, passo, [adesso(p) for p in posti]) for primo, passo, posti in file])
        self.leggi()

    def muovi(self, i: int, j: int, come: str, segno=None) -> None:
        """Il blocco «i» va «dopo» o «prima» del blocco «j», o «sotto» al titolo «j», che non ha ancora righe sue. «segno»: con che nome ricordarsi dov'e' finito."""
        self._si_stacca(i)
        titolo, prima = come == "sotto", come == "prima"
        modello = -1 if titolo else j
        ultima = (j + 1 if j + 1 < len(self.b) and _STACCA.match(self.b[j + 1].testo) else j) if titolo else self.fine(j) - 1   # sotto alla riga di trattini che sottolinea il titolo
        file, via = self._coi_numeri(), self._via(i)
        if self.tipo == "testo":
            righe, capo = self._righe_vestite(i, modello), nel_documento._a_capo(self.righe, j)
            vuota = lambda k: not 0 <= k < len(self.b) or _vuota(self.b[k])  # noqa: E731
            in_mezzo = capo if not titolo and vuota(j - 1) and vuota(ultima + 1) and nel_documento._staccati(self.b) else ""
            if prima:
                dove, davanti, nuovo = self.b[j].da, "", capo.join(righe) + capo + in_mezzo
            else:
                dove, finisce = self.b[ultima].a, self.righe[ultima].endswith(("\n", "\r"))
                davanti = ("" if finisce else capo) + in_mezzo
                nuovo = davanti + capo.join(righe) + (capo if finisce else "")
        else:
            pezzo = self._pezzo_vestito(i, modello)
            dove = self.b[j].da if prima else self.b[ultima].a if titolo else self.posto(j)[1]
            vuota = lambda k: 0 <= k < len(self.b) and _vuota(self.b[k])  # noqa: E731
            m = self.b[j]
            staccate = not titolo and m.che == "p" and not self._segnata(m) and (vuota(j - 1) or j == 0) and (vuota(ultima + 1) or ultima + 1 >= len(self.b)) and nel_documento._staccati(self.b)
            vuoto = (nel_documento._paragrafo_libre if self.tipo == "libre" else nel_documento._paragrafo_word)(self.x[m.da:m.a], "") if staccate else ""
            davanti, nuovo = ("", pezzo + vuoto) if prima else (vuoto + (self.b[i].lista if titolo and self.b[i].che == "voce" else ""), vuoto + pezzo)
        if via[0] < dove < via[1]:   # la riga vuota che se ne andava serve li'
            via = self.posto(i)
        self.segni[segno] = None
        adesso = self._cambia((*via, ""), (dove, dove, nuovo))
        qui = dove + len(davanti) - (via[1] - via[0] if via[1] <= dove else 0)
        self.segni[segno] = qui
        numero = _NUMERO.match(re.match(r"[^\r\n]*", self.x[qui:qui + 400])[0]) if self.tipo == "testo" else None
        nuove = []
        for primo, passo, posti in file:
            posti = [adesso(p) for p in posti]
            if numero and not titolo and _NUMERO.match(self.b[j].testo) and adesso(self.b[j].da + _NUMERO.match(self.b[j].testo).start(1)) in posti:
                posti.append(qui + numero.start(1))
            nuove.append((primo, passo, posti))
        if numero and titolo:
            nuove.append((1, 1, [qui + numero.start(1)]))
        self._rinumera(nuove)
        self.leggi()

    def a_quel_segno(self, segno) -> int:
        """Quale riga e' adesso quella messa con quel nome. -1 = non c'e'."""
        p = self.segni.get(segno)
        return next((k for k, b in enumerate(self.b) if b.da == p), -1) if p is not None else -1

    def scambia(self, i: int, j: int) -> None:
        """I due blocchi si danno il cambio: ognuno prende il segno, il numero e l'aspetto del posto dove va."""
        i, j = sorted((i, j))
        if j < self.fine(i):
            raise Errore(f"«{self._corta(j)}» sta sotto a «{self._corta(i)}»: non si possono scambiare")
        soli = self.fine(i) == i + 1 and self.fine(j) == j + 1
        for k in (i, j):
            self._si_stacca(k, resta_il_paragrafo=soli and self.tipo == "word")
        self._al_posto({i: j, j: i}, _SEGNO_DAVANTI, vesti=True)

    def _al_posto(self, chi: dict[int, int], davanti: re.Pattern, vesti: bool = False) -> None:
        """Al posto di ogni blocco, quell'altro. {posto: chi ci va}"""
        cambi = []
        soli = all(self.fine(k) == k + 1 for k in chi)
        for posto, quale in chi.items():
            da, a = self.posto(posto)
            if self.tipo == "testo":
                capo, ultima = nel_documento._a_capo(self.righe, posto), self.righe[self.fine(posto) - 1]
                segno = davanti.match(self.b[posto].testo)[1]
                righe = self._righe_vestite(quale, -1)
                era, ora = re.match(r"[ \t]*", righe[0])[0], re.match(r"[ \t]*", segno)[0]
                righe = [segno + davanti.match(righe[0])[2], *(ora + r[len(era):] if r.startswith(era) and r.strip() else r for r in righe[1:])]
                nuovo = capo.join(righe) + (capo if ultima.endswith(("\n", "\r")) else "")
            else:
                qui, suo = self.b[posto], self.b[quale]
                if qui.che != suo.che:
                    raise Errore(f"«{self._corta(posto)}» e «{self._corta(quale)}» stanno in due posti fatti in modo diverso: scambiale dal suo programma")
                vestito = vesti and (self._semplice(quale) and self._semplice(posto) or not soli)
                x, y = self.posto(quale)
                nuovo = self._pezzo_vestito(quale, posto) if vestito else self.x[x:y]
                if self.tipo == "word" and soli:   # il paragrafo resta al suo posto, con l'interruzione di sezione se ce l'ha: cambiano le parole
                    vecchio = self.x[da:a]
                    mia, sua = _solo(nuovo, 0, len(nuovo), "w:pPr"), _solo(vecchio, 0, len(vecchio), "w:pPr")
                    apre, del_segno = re.match(r"<w:p\b[^<>]*>", nuovo)[0], sua if vestito else mia
                    nuovo = apre + _con_dentro(sua, [_solo(del_segno, 0, len(del_segno), "w:rPr") if del_segno else ""]) + nuovo[len(apre):].replace(mia, "", 1)
            cambi.append((da, a, nuovo))
        self._cambia(*cambi)
        self.leggi()


# ------------------------------------------------------------------ dentro ai documenti

def _nomi(pezzo: str) -> set[str]:
    """Di che pezzi e' fatto, senza contare l'aspetto (w:pPr, w:rPr)."""
    return set(re.findall(r"<([A-Za-z][\w:.-]*)", re.sub(r"<w:pPr>(?:(?!</w:pPr>).)*</w:pPr>|<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>", "", pezzo, flags=re.S))) - {"w:pPr", "w:rPr"}


def _nuda(proprieta: str) -> str:
    """L'aspetto di un paragrafo, senza quello che e' del posto o di chi lo sta rivedendo."""
    p = _senza(proprieta, lambda n, _t: n in ("w:sectPr", "w:pPrChange", "w:pageBreakBefore", "w:framePr", "w:rPr"))
    return "" if re.fullmatch(r"<w:pPr\s*(?:/>|>\s*</w:pPr>)", p) else p


def _con_dentro(proprieta: str, caratteri: list[str]) -> str:
    """Quelle del paragrafo, con dentro il carattere del segno di paragrafo di un altro. In Word l'ordine conta: prima della sezione e delle modifiche in sospeso."""
    pezzi, coda = [], []
    for n, i, f in _figli(proprieta, *_interno(proprieta, 0, len(proprieta))) if proprieta else ():
        if n != "w:rPr":
            (coda if n in ("w:sectPr", "w:pPrChange") else pezzi).append(proprieta[i:f])
    dentro = "".join([*pezzi, *caratteri, *coda])
    return f"<w:pPr>{dentro}</w:pPr>" if dentro else ""


_COPPIE = (("un segnalibro", r'<w:bookmarkStart\b[^<>]*\sw:id="([^"]*)"', r'<w:bookmarkEnd\b[^<>]*\sw:id="([^"]*)"'), ("un commento", r'<w:commentRangeStart\b[^<>]*\sw:id="([^"]*)"', r'<w:commentRangeEnd\b[^<>]*\sw:id="([^"]*)"'),
           ("una modifica da accettare", r'<w:(?:move(?:From|To)|customXml\w{0,20})RangeStart\b[^<>]*\sw:id="([^"]*)"', r'<w:(?:move(?:From|To)|customXml\w{0,20})RangeEnd\b[^<>]*\sw:id="([^"]*)"'),
           ("un permesso", r'<w:permStart\b[^<>]*\sw:id="([^"]*)"', r'<w:permEnd\b[^<>]*\sw:id="([^"]*)"'),
           ("un campo", r'<w:fldChar\b[^<>]*w:fldCharType="(begin)"', r'<w:fldChar\b[^<>]*w:fldCharType="end()"'),
           ("un segnalibro", r'<text:(?:bookmark|reference-mark)-start\b[^<>]*\stext:name="([^"]*)"', r'<text:(?:bookmark|reference-mark)-end\b[^<>]*\stext:name="([^"]*)"'),
           ("una modifica da accettare", r'<text:change-start\b[^<>]*\stext:change-id="([^"]*)"', r'<text:change-end\b[^<>]*\stext:change-id="([^"]*)"'),
           ("una voce dell'indice", r'<text:(?:toc|alphabetical-index|user-index)-mark-start\b[^<>]*\stext:id="([^"]*)"', r'<text:(?:toc|alphabetical-index|user-index)-mark-end\b[^<>]*\stext:id="([^"]*)"'))


def _a_cavallo(pezzo: str, tutto: str) -> str:
    """Che cosa comincia li' dentro e non ci finisce (o al contrario). "" = niente."""
    for che, apre, chiude in _COPPIE:
        a, b = re.findall(apre, pezzo), re.findall(chiude, pezzo)
        if che == "un campo" and len(a) != len(b) or che != "un campo" and sorted(a) != sorted(b):
            return che
    finiti = set(re.findall(r'<office:annotation-end\b[^<>]*\soffice:name="([^"]*)"', pezzo))
    for nome in set(re.findall(r'<office:annotation\b[^<>]*\soffice:name="([^"]*)"', pezzo)) ^ finiti:   # un commento messo in un punto solo non ha la fine
        if nome in finiti or f'<office:annotation-end office:name="{nome}"' in tutto:
            return "un commento"
    return ""


# L'aspetto e le parole; tutto il resto sono cose che l'utente ci ha messo, e dopo devono esserci ancora tutte.
_COMUNI = re.compile(r"(?:w:(?:p|r|t|tab|tabs|br|cr|pPr|rPr|proofErr|lastRenderedPageBreak|rStyle|rFonts|b|bCs|i|iCs|caps|smallCaps|strike|dstrike|outline|shadow|emboss|imprint|noProof|snapToGrid|vanish|"
                     r"webHidden|color|spacing|w|kern|position|sz|szCs|"
                     r"highlight|u|effect|bdr|shd|fitText|vertAlign|rtl|cs|em|lang|eastAsianLayout|specVanish|oMath|pStyle|keepNext|keepLines|widowControl|numPr|numId|ilvl|suppressLineNumbers|pBdr|top|"
                     r"left|bottom|right|between|bar|suppressAutoHyphens|"
                     r"kinsoku|wordWrap|overflowPunct|topLinePunct|autoSpaceDE|autoSpaceDN|bidi|adjustRightInd|ind|contextualSpacing|mirrorIndents|suppressOverlap|jc|textDirection|textAlignment|"
                     r"textboxTightWrap|outlineLvl|divId|cnfStyle)|"
                     r"text:(?:p|h|span|s|tab|line-break|list|list-item|soft-page-break))$")


def _le_righe(blocchi) -> Counter:
    return Counter(("riga", " ".join(_spoglia(b.testo).split())) for b in blocchi if not _vuota(b))


def _cose(carta: _Carta) -> Counter:
    """Le righe, e quello che non e' ne' parole ne' aspetto (note, commenti, segnalibri, caselle, sezioni, foto): dopo uno spostamento devono essere le stesse."""
    fuori = _le_righe(carta.b)
    if carta.tipo != "testo":
        fuori.update(("cosa", m[0]) for m in re.finditer(r"<([A-Za-z][\w:.-]*)[^<>]*>", carta.x) if not _COMUNI.match(m[1]) or 'w:type="' in m[0] and m[1] == "w:br")
    return fuori


# ------------------------------------------------------------------ trovare

def _quali(testi: list[str], cerca: str) -> list[int]:
    """Quale titolo, o quale nome in fila: la piu' uguale vince."""
    c = _nudo(cerca)
    parole, nudi = c.split(), [_nudo(t) for t in testi]
    for prova in (lambda t: t == c, lambda t: t.startswith(c + " "), lambda t: f" {c} " in f" {t} ", lambda t: len(parole) > 1 and all(p in t.split() for p in parole)) if c else ():
        if trovate := [i for i, t in enumerate(nudi) if t and prova(t)]:
            return trovate
    return []


def _elenca(carta: _Carta, righe: list[int]) -> str:
    return "; ".join(f"«{' '.join(carta.b[i].testo.split())[:70]}»" + (f" sotto «{carta.b[t].testo.strip()[:40]}»" if (t := carta.di_chi(i)) >= 0 else "") for i in righe[:6])


def _quale(carta: _Carta, cerca: str, fra=None, gia=()) -> int:
    """La riga detta: quella uguale, o quella che comincia cosi'. Mai una frase che la nomina e basta. «gia»: le righe del gruppo dove deve andare; se e' solo li', ci sta gia'."""
    c = _nudo(cerca).split()
    posti = [i for i in (range(len(carta.b)) if fra is None else fra) if not _vuota(carta.b[i])]
    voti = {i: v for i in posti if (v := _nomina(carta.b[i].testo, c))}
    if not voti and len(c) > 1 and c[0] in _ARTICOLI:   # «il latte», e li' c'e' scritto «- latte»
        voti = {i: v for i in posti if (v := _nomina(carta.b[i].testo, c[1:]))}
    trovate = next((x for voto in (3, 2, 1) if (x := [i for i in posti if voti.get(i) == voto])), [])
    if not trovate:
        if insieme := [i for i in posti if voti.get(i) == -1]:
            raise Errore(f"«{cerca[:60]}» sta in una riga insieme ad altri ({_elenca(carta, insieme)}): la riga intera non si sposta. Con «cambia_testo» riscrivi quella riga senza, e quella dove va con")
        raise Errore("NON C'E'\n" + cambia_parole._vicine([b.testo for b in carta.b], cerca))
    if gia:
        altrove = [i for i in trovate if i not in gia]
        if not altrove:
            simili = [i for i in voti if i not in gia and voti[i] > 0]
            raise GiaCosi(f"«{cerca[:60]}» sta gia' sotto «{carta.b[t].testo.strip().rstrip(':')[:60]}»" + (f" (altrove c'e' {_elenca(carta, simili)}: se vuoi quella, ripeti con la riga intera)" if simili else "") if (t := carta.di_chi(trovate[0])) >= 0
                          else f"«{cerca[:60]}» sta gia' li'")
        trovate = altrove
    voci = [i for i in trovate if not (carta.generi[i] and carta.sotto(i))] or trovate
    if 1 < len(voci) < 50 and len({carta.b[i].testo for i in voci}) == 1 and len({carta.di_chi(i) for i in voci}) == 1 and all(carta.fine(i) == i + 1 for i in voci):   # due volte uguale nello stesso gruppo: una vale l'altra
        voci = voci[:1]
    if len(voci) != 1:
        raise Errore(f"«{cerca[:60]}» c'e' in {len(voci)} righe ({_elenca(carta, voci)}): ripeti con la riga intera, o con «da» = il titolo sotto cui sta")
    i = voci[0]
    altre = [r.strip() for r in carta.b[i].testo.split("\n")[1:] if r.strip()]   # Maiusc+Invio: piu' righe in un paragrafo solo
    if altre and voti[i] != 3 and re.search(r"<(?:w:br|w:cr|text:line-break)\b", carta.x[carta.b[i].da:carta.b[i].a]) and not all(_SEGUITO.match(r) or r[0].islower() or r[0].isdigit() for r in altre):
        raise Errore(f"«{cerca[:60]}» sta in un paragrafo solo insieme a «{altre[0][:40]}» (vanno a capo con Maiusc+Invio): spostando quello si sposterebbero tutti. Dividili con Invio nel suo programma, e poi si puo'")
    return i


def _titolo(carta: _Carta, cerca: str) -> int:
    teste = [i for i, g in enumerate(carta.generi) if g]
    trovate = [teste[i] for i in _quali([carta.b[k].testo for k in teste], cerca)]
    if len(trovate) > 1:
        con_voci = [i for i in trovate if carta.sotto(i)]
        trovate = con_voci or trovate
    if len(trovate) > 1:
        raise Errore(f"di titoli «{cerca[:60]}» ce n'e' {len(trovate)} ({'; '.join('«' + carta.b[i].testo.strip()[:60] + '»' for i in trovate[:5])}): ripeti con «sotto» scritto per intero")
    return trovate[0] if trovate else -1


def _dove(carta: _Carta, cerca: str) -> int:
    """Il titolo detto, o la riga detta: prima quelli scritti uguali, poi quelli che gli somigliano."""
    c = _nudo(cerca).split()
    uguali = [i for i, b in enumerate(carta.b) if not _vuota(b) and _nomina(b.testo, c) == 3]
    if len(uguali) == 1 and carta.b[uguali[0]].che != "riga":
        return uguali[0]
    if (t := _titolo(carta, cerca)) >= 0:
        return t
    try:
        return _quale(carta, cerca)
    except Errore as exc:
        teste = [carta.b[i].testo.strip()[:50] for i, g in enumerate(carta.generi) if g and carta.sotto(i)]
        raise Errore(f"NON C'E'\n{cerca}: i gruppi qui sono " + ", ".join(f"«{t}»" for t in teste[:12]) if teste and str(exc).startswith("NON C'E'") else str(exc)) from exc


def _righe_di(carta: _Carta, voci: list[int]) -> list[int]:
    return [k for v in voci for k in range(v, carta.fine(v))]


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
    da = [x for x in da if x[0] != a[0][0]]   # la stessa persona in due squadre: si toglie dall'altra
    if not da:
        raise GiaCosi(f"«{mossa['riga']}» sta gia' in «{a[0][1][0].strip(' :*')}»")
    if len(da) > 1:
        raise Errore(f"«{mossa['riga']}» c'e' in {len(da)} righe ({'; '.join('«' + f[0].strip() + '»' for _i, f in da[:5])}): ripeti con «da» = il titolo da cui toglierlo")
    (i, f), (j, g) = da[0], a[0]
    nome = f[1][ha(f)]
    return [(carta.b[i].testo, _di_fila(f[0], [n for n in f[1] if n != nome], *f[2:])), (carta.b[j].testo, _di_fila(g[0], [*g[1], nome], *g[2:]))]


# ------------------------------------------------------------------ le mosse

def _totali(carta: _Carta, voci: list[int]) -> list[int]:
    """Le righe «Totale: 5» in fondo a un gruppo: restano in fondo."""
    fuori = []
    for i in reversed(voci):
        if not _TOTALE.match(_spoglia(carta.b[i].testo)):
            break
        fuori.append(i)
    return fuori


def _a_mano(carta: _Carta, *titoli: int) -> str:
    """«Totale: 2» scritto a mano sotto a un gruppo che e' cambiato: non si tocca, ma si dice."""
    righe = [carta.b[k].testo.strip()[:50] for t in dict.fromkeys(titoli) if t >= 0 for k in _totali(carta, carta.sotto(t))]
    return f" (da rifare a mano: {', '.join(f'«{r}»' for r in righe)}, che non ho cambiato)" if righe else ""


def _una(carta: _Carta, m: dict) -> str:
    """Fa una mossa. Torna che cosa e' successo."""
    chi, sotto, vicina = (str(m.get(k) or "").strip() for k in ("riga", "sotto", "dopo"))
    come = "dopo" if vicina else "prima"
    vicina = vicina or str(m.get("prima") or "").strip()
    if not chi:
        raise Errore("manca «riga»: quale riga spostare")
    da = _dove(carta, str(m["da"])) if str(m.get("da") or "").strip() and _titolo(carta, str(m["da"])) >= 0 else -1
    fra = _righe_di(carta, carta.sotto(da)) if da >= 0 else None
    if altra := str(m.get("scambia_con") or "").strip():
        i, j = _quale(carta, chi, fra), _quale(carta, altra)
        if i == j:
            raise Errore(f"«{chi}» e «{altra}» sono la stessa riga")
        if "riga" in (carta.b[i].che, carta.b[j].che):
            raise Errore("quelle sono righe di una tabella: per cambiarle posto apri il documento col suo programma")
        detto = f"«{carta._corta(i)}» e «{carta._corta(j)}» si sono scambiate di posto"
        carta.scambia(i, j)
        return detto
    if not sotto and not vicina:
        raise Errore(f"dove va «{chi}»? Metti «sotto» = il titolo del gruppo, o «dopo» = la riga accanto a cui metterla")
    t = _dove(carta, sotto) if sotto else -1
    gruppo = t >= 0 and bool(carta.generi[t] or carta.fine(t) > t + 1)
    if t >= 0 and not gruppo:
        if f := _fila(carta.b[t].testo):
            raise Errore(f"sotto «{f[0].strip(' :*')}» i nomi stanno in fila su una riga sola («{carta.b[t].testo.strip()[:80]}»): riscrivi quella riga con «cambia_testo»")
        vicina, come = vicina or carta.b[t].testo, come if vicina else "dopo"   # non e' un titolo: subito sotto a quella riga
    voci = carta.sotto(t) if gruppo else []
    sue = _righe_di(carta, voci)
    if fra is not None and not any(_nomina(carta.b[k].testo, _nudo(chi).split()) > 0 for k in fra):   # non sta dove dicono: potrebbe essere un'altra persona
        i = _quale(carta, chi, None, () if vicina or m.get("in_cima") else sue)
        raise Errore(f"«{chi}» non sta sotto «{carta.b[da].testo.strip().rstrip(':')[:40]}»: c'e' {_elenca(carta, [i])}. Se e' quella ripeti senza «da», se no dillo all'utente")
    i = _quale(carta, chi, fra, () if vicina or m.get("in_cima") or fra is not None and da != t else sue)
    if carta.b[i].che == "riga":
        raise Errore("quella e' la riga di una tabella: per cambiarle posto apri il documento col suo programma")
    genere = carta.generi[i]
    if i == t or genere and carta.sotto(i) and (genere in ("titolo", "#", ":", "segni") or gruppo and genere == carta.generi[t]):
        raise Errore(f"«{chi}» e' il titolo di un gruppo, non una riga: si spostano le righe, una per una")
    if vicina:
        j = _quale(carta, vicina, sue if sue and any(_nomina(carta.b[k].testo, _nudo(vicina).split()) > 0 for k in sue) else None) if gruppo or t < 0 else t
        segno = (come, _nudo(vicina))
        if come == "dopo" and (messa := carta.a_quel_segno(segno)) >= 0:   # «a e b dopo d»: b va dopo a, nell'ordine in cui le ha dette
            j = messa
    else:
        totali, segno = set(_totali(carta, voci)), ("cima", _nudo(carta.b[t].testo))
        solo_totali, voci = bool(totali) and len(totali) == len(voci), [v for v in voci if v not in totali] or voci
        messa = carta.a_quel_segno(segno) if m.get("in_cima") else -1
        j, come = (messa, "dopo") if messa in voci else (voci[0], "prima") if voci and m.get("in_cima") else (voci[-1], "dopo") if voci else (t, "sotto")
        if solo_totali:   # sotto a quel titolo c'e' solo il totale
            j, come = voci[0], "prima"
        if not voci and (dopo := next((b for b in carta.b[t + 1:] if not _vuota(b)), None)) and dopo.che == "riga":
            raise Errore(f"sotto «{carta.b[t].testo.strip()[:40]}» c'e' una tabella, non un elenco: aggiungi la riga alla tabella, o apri il documento col suo programma")
    if i <= j < carta.fine(i) and i != j:
        raise Errore(f"«{vicina or sotto}» sta sotto a «{chi}»: non ci si puo' mettere accanto")
    if carta.b[j].che == "riga":
        raise Errore("li' c'e' una tabella: per metterci una riga apri il documento col suo programma")
    prossima = lambda k: next((x for x in range(carta.fine(k), len(carta.b)) if not _vuota(carta.b[x])), -1)  # noqa: E731
    if i == j or come == "dopo" and prossima(j) == i or come == "prima" and prossima(i) == j:
        carta.segni[segno] = carta.b[i].da
        raise GiaCosi(f"«{chi}» e' gia' li'")
    di, testo, figlie = carta.di_chi(i), carta._corta(i), len([k for k in range(i + 1, carta.fine(i)) if not _vuota(carta.b[k])])
    verso = t if gruppo else carta.di_chi(j)
    nome_da, nome_a = (carta.b[k].testo.strip().rstrip(":").strip()[:40] if k >= 0 else "" for k in (di, verso))
    accanto, totali = carta._corta(j), _a_mano(carta, *((di, verso) if di != verso else ()))
    carta.muovi(i, j, come, segno)
    return (f"«{testo}»" + (f" con {'la riga che le sta' if figlie == 1 else f'le {figlie} righe che le stanno'} sotto" if figlie else "") + (f": da «{nome_da}»" if nome_da and nome_da != nome_a else "")
            + (f" a «{nome_a}»" if gruppo and not vicina else f" {'dopo' if come == 'dopo' else 'prima di'} «{accanto}»") + totali)


# ------------------------------------------------------------------ in ordine

_PER_DATA = re.compile(r"\b(?:dat[ae]|date[ns]?|datum|fechas?|cronologic\w*|chronolog\w*|cronolog\w*|giorn[oi]|days?|jours?|tage?|dias?|scadenz[ae]|calendario|recent\w*|recient\w*|vecchi\w*|"
                       r"antic[ao]|nuov\w*|old\w*|new\w*|latest|earliest|neu\w*|alt\w*(?=este)|plus ancien\w*)\b")
_PER_NOME = re.compile(r"\b(?:nom[ei]|alfabet\w*|alphab\w*|names?|namen?|nombres?|noms?|az|za|a z|z a|dalla a alla z|dalla z alla a|lettera|letter|crescente|cresc|decresc\w*|asc\w*|desc\w*|"
                       r"contrari[oa]|rovescio|invers[oa]|reverse[d]?|si|true|1)\b")
_AL_CONTRARIO = re.compile(r"\b(?:contrari[oa]|al_contr\w*|rovesci\w*|invers[oa]|invertit[oa]|decresc\w*|desc\w*|reverse[d]?|z a|za|z alla a|absteigend|umgekehrt|decroissant|ultim[ei] prima|(?<!meno "
                           r")(?:recent[ei]|nuov[oaie]|recientes?|newest|latest|neueste\w*))\b")
_MESI = {n: k for k, nomi in enumerate((
    "gennaio gen january jan januar janner janvier janv enero ene janeiro", "febbraio feb february februar fevrier fevr febrero fevereiro fev", "marzo mar march marz mrz mars "
        "marco", "aprile apr april avril avr abril abr",
    "maggio mag may mai mayo maio", "giugno giu june jun juni juin junio junho", "luglio lug july jul juli juillet juil julio julho", "agosto ago august aug aout", "settembre sett set september sep sept "
        "septembre septiembre setembro",
    "ottobre ott october oct oktober okt octobre octubre outubro", "novembre nov november noviembre novembro", "dicembre dic december dec dezember dez decembre diciembre dezembro"), 1) for n in nomi.split()}
_INGLESI = set("january february march april may june july august september october november december".split())
_A_CIFRE = re.compile(r"(?<![\d/.,-])(?:(?P<aaaa>\d{4})[-/.](?P<mm>\d{1,2})[-/.](?P<gg>\d{1,2})|(?P<g>\d{1,2})(?P<s>[/.-])(?P<m>\d{1,2})(?:(?P=s)(?P<a>\d{4}|\d{2}))?)(?![\d/-]|[.,]\d)")
_A_LETTERE = re.compile(r"(?<![\d/.,-])(\d{1,2})(?:[°ºª.]|st|nd|rd|th|er|o)?\s+(?:(?:de|di|of)\s+)?([^\W\d_]{3,10})\b\.?(?:\s*,?\s*(?:del?\s+)?(\d{4})\b)?")
_MESE_PRIMA = re.compile(r"\b([a-z]{3,9})\s+(\d{1,2})(?:st|nd|rd|th)?\b(?![/.:]\d)(?:\s*,?\s*(\d{4})\b)?")
_ORA = re.compile(r"(?<![\d.:/])([01]?\d|2[0-3])[:.]([0-5]\d)(?![\d.:/])")


def _in_che_ordine(ordina: str) -> tuple[str, bool]:
    """«nome al contrario» → ("nome", True). Quello che non si sa fare si dice: un ordine alfabetico chiamato «per data» e' un ordine sbagliato."""
    t = _nudo(ordina)
    che = "data" if _PER_DATA.search(t) else "nome" if _PER_NOME.search(t) or t in ("tutto", "tutti", "tutte", "tutto l elenco", "all", "ordina", "ordine", "in ordine", "ordinato", "ordinate", "sort", "sorted") else ""
    if not che:
        raise Errore(f"le righe si mettono in ordine alfabetico («ordina»: \"nome\") o di data (\"data\"), anche al contrario (\"nome al contrario\"): «{ordina[:40]}» da qui non si puo'")
    return che, bool(_AL_CONTRARIO.search(t))


def _data(testo: str) -> tuple[int | None, int, int, bool, tuple[int, int], int] | None:
    """La prima data che c'e' in quella riga: (anno, mese, giorno, e' scritta a cifre?, i due numeri com'erano, dove finisce). None = non ce n'e'."""
    t = cambia_parole._liscio(testo)
    trovate = []
    for m in _A_CIFRE.finditer(t):
        if m["aaaa"]:
            trovate.append((m.start(), int(m["aaaa"]), int(m["mm"]), int(m["gg"]), False, (0, 0), m.end()))
        elif m["a"] or m["s"] == "/":   # «12.50» e' un prezzo e «10-12» un orario: senza l'anno vale solo «12/01»
            a = int(m["a"]) if m["a"] else None
            trovate.append((m.start(), a if a is None or a > 99 else a + (2000 if a < 70 else 1900), int(m["m"]), int(m["g"]), True, (int(m["g"]), int(m["m"])), m.end()))
    for m in _A_LETTERE.finditer(t):
        if m[2] in _MESI:
            trovate.append((m.start(), int(m[3]) if m[3] else None, _MESI[m[2]], int(m[1]), False, (0, 0), m.end()))
    for m in _MESE_PRIMA.finditer(t):
        if m[1] in _INGLESI:
            trovate.append((m.start(), int(m[3]) if m[3] else None, _MESI[m[1]], int(m[2]), False, (0, 0), m.end()))
    return min(trovate)[1:] if trovate else None


def _di_data(carta: _Carta, voci: list[int]) -> dict[int, tuple]:
    """La chiave di ogni riga, dalla sua data. Se in una non c'e', o non si capisce, si dice quale."""
    testo = lambda i: _PUNTO.sub("", carta.b[i].testo)  # noqa: E731
    date = {i: _data(testo(i)) for i in voci}
    if senza := [i for i in voci if date[i] is None]:
        raise Errore(f"in {len(senza)} {'riga' if len(senza) == 1 else 'righe'} su {len(voci)} non trovo una data ({_elenca(carta, senza[:3])}): in ordine di data non si puo'. In ordine alfabetico si': «ordina» = \"nome\"")
    if len({d[0] is None for d in date.values()}) > 1:
        raise Errore(f"in alcune righe la data ha l'anno e in altre no ({_elenca(carta, [i for i in voci if date[i][0] is None][:3])}): cosi' non so quale viene prima")
    cifre = [d[4] for d in date.values() if d[3]]
    americane = any(b > 12 for _a, b in cifre) and all(a <= 12 for a, _b in cifre)   # 12/28: prima il mese
    fuori = {}
    for i, (anno, mese, giorno, a_cifre, (primo, secondo), fine) in date.items():
        mese, giorno = (primo, secondo) if a_cifre and americane else (mese, giorno)
        if not 1 <= mese <= 12 or not 1 <= giorno <= 31:
            raise Errore(f"la data di {_elenca(carta, [i])} non si capisce: correggila, e poi le metto in ordine")
        ora = _ORA.search(testo(i), fine)
        fuori[i] = (anno or 0, mese, giorno, *((int(ora[1]), int(ora[2])) if ora else (-1, 0)))
    if any(k[3] < 0 for k in fuori.values()):   # l'ora conta solo se c'e' in tutte
        fuori = {i: k[:3] for i, k in fuori.items()}
    return fuori


def _di_nome(testo: str) -> list[tuple]:
    """«2 mele» prima di «10 mele», e i numeri prima delle parole."""
    return [(0, int(p), "") if k % 2 else (1, 0, p) for k, p in enumerate(re.split(r"(\d+)", _nudo(testo))) if p]


_TESTATE = set("nome nomi cognome telefono cellulare email mail data ora articolo prodotto quantita prezzo importo descrizione note indirizzo citta voce totale name phone date item product quantity price "
               "amount description address "
               "datum telefon menge preis artikel nom prenom telephone prix quantite nombre fecha precio cantidad producto telefone preco quantidade".split())
_PAROLE_DA_TITOLO = re.compile(r"\b(?:list[ae]|elenc[oh]i?|invitat[ie]|spesa|spese|cose|da fare|compiti|partecipanti|iscritt[ie]|present[ie]|assenti|squadr[ae]|grupp[oi]|rubrica|contatti|ingredienti|"
                               r"programma|turni|men[ue]|scadenze|appuntamenti|clienti|fornitori|"
                               r"lists?|guests?|shopping|to ?do|tasks|team|contacts|ingredients|schedule|deadlines|liste|gaste|einkauf\w*|aufgaben|termine|zutaten|invites|courses|taches|rendez vous|"
                               r"invitados|compras?|tareas|citas|convidados|tarefas|ingredientes)\b")


def _che_restano(carta: _Carta, voci: list[int], tutte: bool) -> list[int]:
    """Le righe che non si riordinano: il totale in fondo, e in cima il titolo o i nomi delle colonne. Se non si capisce si chiede: un titolo in mezzo ai nomi e' un elenco rovinato."""
    fuori = _totali(carta, voci)
    resto = [i for i in voci if i not in fuori]
    if tutte or len(resto) < 3:
        return fuori
    i, altre = resto[0], resto[1:]
    testo = lambda k: _spoglia(carta.b[k].testo)  # noqa: E731
    prima, parole = testo(i), _nudo(testo(i)).split()
    con_numeri = all(any(c.isdigit() for c in testo(k)) for k in altre)
    if con_numeri and not any(c.isdigit() for c in prima) and len(set(parole) & _TESTATE) >= min(2, len(parole)):   # «Nome   Telefono»
        return [i, *fuori]
    if carta.di_chi(i) >= 0:   # il titolo del gruppo c'e' gia'
        return fuori
    if carta._segnata(carta.b[i]) != carta._segnata(carta.b[altre[0]]):
        return [i, *fuori]
    if carta._segnata(carta.b[i]):
        return fuori
    nome = lambda t: all(p[0].isupper() or p[0].isdigit() or len(p) <= 3 for p in t.split())  # noqa: E731
    da_titolo = _PAROLE_DA_TITOLO.search(" ".join(parole)) and not any(_PAROLE_DA_TITOLO.search(_nudo(testo(k))) for k in altre)
    if da_titolo or prima[0].isupper() and all(testo(k)[0].islower() for k in altre):
        return [i, *fuori]
    lunghe = [len(testo(k).split()) for k in altre]
    if len(prima.split()) <= max(lunghe) and nome(prima) == nome(testo(altre[0])) or nome(prima) and all(nome(testo(k)) for k in altre):
        return fuori
    raise Errore(f"la prima riga, «{prima[:60]}», e' il titolo o una voce come le altre? Se e' il titolo ripeti con «sotto» = \"{prima[:60]}\"; se e' una voce, con «ordina» = \"nome, tutte\"")


def _in_ordine(carta: _Carta, sotto: str, ordina: str) -> str:
    """Le righe di un gruppo in ordine alfabetico o di data. Ognuna con le sue figlie."""
    che, al_contrario = _in_che_ordine(ordina)
    if sotto:
        t = _dove(carta, sotto)
        voci = carta.sotto(t)
    else:
        gruppi = [(len(carta.sotto(i)), i) for i, g in enumerate(carta.generi) if g]
        gruppi = [g for g in gruppi if g[0] > 1]
        if len(gruppi) > 1:
            raise Errore("ci sono piu' gruppi (" + ", ".join(f"«{carta.b[i].testo.strip()[:40]}»" for _n, i in gruppi[:8]) + "): ripeti con «sotto» = quello da mettere in ordine")
        t, voci, k = gruppi[0][1] if gruppi else -1, [], 0
        while not gruppi and k < len(carta.b):
            if not _vuota(carta.b[k]) and not _STACCA.match(carta.b[k].testo):
                voci.append(k)
            k = max(k + 1, carta.fine(k))
        voci = carta.sotto(t) if t >= 0 else voci
    if len(voci) < 2 or any(carta.b[i].che == "riga" for i in voci):
        raise Errore("li' non c'e' un elenco da mettere in ordine" + (": e' una tabella, si riordina col suo programma" if any(carta.b[i].che == "riga" for i in voci) else ""))
    ferme = _che_restano(carta, voci, bool(re.search(r"\b(?:tutt[aeio]|all|alle|todas?|todos?|toutes?|tous)\b", _nudo(ordina))))
    voci = [i for i in voci if i not in ferme]
    if frasi := [i for i in voci if _e_frase(_spoglia(carta.b[i].testo))]:
        if len(frasi) < len(voci) and not carta._segnata(carta.b[frasi[0]]):
            raise Errore(f"fra le righe c'e' una frase ({_elenca(carta, frasi[:2])}), e non e' una voce dell'elenco: ripeti con «sotto» = il titolo di quelle da mettere in ordine")
    if len(voci) < 2:
        raise Errore("li' non c'e' un elenco da mettere in ordine")
    if len({carta.b[i].livello // 2 for i in voci}) > 1 and carta.tipo != "testo":
        raise Errore("li' le voci non stanno tutte allo stesso livello: mettile in ordine dal loro programma")
    chiavi = _di_data(carta, voci) if che == "data" else {i: _di_nome(carta.b[i].testo) for i in voci}
    dopo = sorted(voci, key=chiavi.__getitem__, reverse=al_contrario)
    if [chiavi[i] for i in dopo] == [chiavi[i] for i in voci]:
        raise GiaCosi("sono gia' in quell'ordine")
    soli = all(carta.fine(i) == i + 1 for i in voci)
    for i in voci:
        carta._si_stacca(i, resta_il_paragrafo=soli and carta.tipo == "word")
    titolo = f" sotto «{carta.b[t].testo.strip().rstrip(':')[:40]}»" if t >= 0 else ""
    fermo = [i for i in ferme if i < voci[0]]
    detto = (f"{len(voci)} righe{titolo} in ordine {'di data' if che == 'data' else 'alfabetico'}{', al contrario' if al_contrario else ''}" + (f"; «{carta._corta(fermo[0])}» e' rimasta in cima" if fermo else ""))
    carta._al_posto(dict(zip(voci, dopo)), _NUMERO_DAVANTI)
    return detto


# ------------------------------------------------------------------ tutte insieme

def _racconta(carta: _Carta, nomi: list[str]) -> str:
    """Come sono adesso i gruppi toccati."""
    righe = []
    for n in dict.fromkeys(x for x in nomi if x):
        teste = [i for i, g in enumerate(carta.generi) if g]
        t = next((teste[k] for k in _quali([carta.b[i].testo for i in teste], n) if carta.sotto(teste[k])), -1)
        if t >= 0:
            voci = carta.sotto(t)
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
        if str(m.get("in_cima")).lower() in ("false", "no", "0", "none"):
            m.pop("in_cima", None)
        fuori += [{**m, "riga": str(q)} for q in quali if q]
    return fuori


def _su(carta: _Carta, mosse: list[dict], ordina: str, sotto: str) -> tuple[_Carta, list[str], list[str]]:
    """Tutte le mosse su quella carta. (la carta, che cosa e' successo, i gruppi toccati)."""
    detto, gruppi, gia, prima = [], [], [], _cose(carta)
    if ordina:
        try:
            detto.append(_in_ordine(carta, sotto, ordina))
        except GiaCosi as exc:
            if not mosse:
                raise
            gia.append(str(exc))
        gruppi.append(sotto)
    for m in mosse:
        try:
            detto.append(_una(carta, m))
        except GiaCosi as exc:
            gia.append(str(exc))
        gruppi += [str(m.get("da") or ""), str(m.get("sotto") or "")]
    if not detto:
        raise GiaCosi("; ".join(gia) or "e' gia' cosi'")
    if _cose(carta) != prima:
        raise Errore("spostando si perdeva qualche cosa, e non ho salvato niente: fallo dal suo programma")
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
    if mosse and not ordina and (cambi := _tutte_in_fila(prova, mosse)):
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
        return _Carta(cambia_parole._di_testo(dati, nome)[0].removeprefix("\ufeff"), "testo")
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
        segno = "\ufeff" if testo.startswith("\ufeff") else ""   # il segno in testa a un UTF-16 non e' della prima riga: se lei se ne va, resta
        return (segno + fai(_Carta(testo[len(segno):], "testo")).x).encode(come, "surrogatepass" if come.startswith("utf-16") else "strict")

    def dentro(z: zipfile.ZipFile) -> bytes:
        with z:
            carta, pezzo, come = _carta_del_documento(z, tipo == ".odt")
            nuovo, fuori = fai(carta).x, io.BytesIO()
            try:
                nel_documento.ElementTree.fromstring(re.sub(r"^\s*<\?xml[^<>]*\?>", "", nuovo).encode("utf-8"))
            except (nel_documento.ElementTree.ParseError, ValueError) as exc:
                raise Errore("cosi' il documento si romperebbe, e non ho salvato niente: fallo dal suo programma") from exc
            with zipfile.ZipFile(fuori, "w") as w:
                for v in z.infolist():
                    w.writestr(v, nuovo.encode(come) if v.filename == pezzo else z.read(v), compress_type=v.compress_type)
        return fuori.getvalue()
    return cambia_parole._apri_documento(dati, dentro)


# ------------------------------------------------------------------ una riga che se ne va

def _resto(testo: str, cerca: list[str]) -> list[str] | None:
    """Che altro c'e' in quella voce, oltre alle parole dette e al loro articolo: «il latte, 2 litri» → ["2", "litri"]. None = quelle parole non ci sono, o stanno in mezzo a una frase."""
    parole, n = _nudo(testo).split(), len(cerca)
    k = next((i for i in range(len(parole) - n + 1) if parole[i:i + n] == cerca), -1)
    if k < 0:
        return None
    prima, dopo = parole[:k - 1] if k and parole[k - 1] in _ARTICOLI else parole[:k], parole[k + n:]
    return None if prima and dopo and (len(parole) > 6 or _e_frase(testo)) else prima + dopo


def _in_un_elenco(carta: _Carta, i: int, sicuro: bool = False) -> bool:
    """E' la voce di un elenco, e non un pezzo di una lettera. «sicuro»: ha un segno davanti, o un titolo sopra."""
    b, vicine = carta.b[i], [carta.b[k].testo for k in (i - 1, i + 1) if 0 <= k < len(carta.b) and not _vuota(carta.b[k])]
    if carta._segnata(b):
        return True
    corta = lambda t: len(t.split()) <= 6 and not _e_frase(t) and t.rstrip()[-1] not in ",;:"  # noqa: E731
    return corta(b.testo) and ((t := carta.di_chi(i)) >= 0 and carta.generi[t] != "capo" or not sicuro and bool(vicine) and all(corta(t) for t in vicine))


def _in_riga(testo: str) -> tuple[str, list[str], str, str, str] | None:
    """Come _fila, anche senza un titolo davanti: «pane, latte, uova». Non «pane e salame», e non «Rosa;333;via Po», che e' la riga di una tabella."""
    if f := _fila(testo):
        return f
    davanti, resto = _SEGNO_DAVANTI.match(testo).groups()
    if not re.search(r"[,;] ", resto) or re.search(r"[,;][^\s\d]", resto) or not (f := _fila("x: " + resto)) or any(len(n.split()) > 4 for n in f[1]):
        return None
    return (davanti, *f[1:])


def togli(dati: bytes, nome: str, cerca: str) -> tuple[bytes, str] | None:
    """«Togli Rosa»: se e' una riga intera (o un nome in fila) se ne va la riga con le sue figlie, non resta il buco. -> (il file nuovo, la riga tolta), o None: sono parole in mezzo a una frase, e si tolgono e basta."""
    tipo = "." + nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    cerca = cambia_parole._spoglia(cerca)
    if tipo not in TIPI or "\n" in cerca or len(dati) > cambia_parole.MASSIMO or not _nudo(cerca):
        return None
    carta, c = _apri(dati, nome, tipo), _nudo(cerca).split()
    righe = [i for i, b in enumerate(carta.b) if b.che != "riga" and not _vuota(b)]
    intere = [i for i in righe if _nudo(carta.b[i].testo).split() == c]
    in_fila = [(i, f, k, n) for i in righe if (f := _in_riga(carta.b[i].testo)) for k, n in enumerate(f[1])]
    file = [(i, f, k) for i, f, k, n in in_fila if _nudo(n).split() == c]
    senza = re.sub(r"^\W*\w+(?:['’]\s*|\s+)", "", cerca) if 1 < len(c) < 60 and c[0] in _ARTICOLI else cerca
    if not intere and not file and senza != cerca and not any(cerca.lower() in carta.b[i].testo.lower() for i in righe):   # «il latte», e nella lista c'e' «- latte»
        return togli(dati, nome, senza)
    if len(intere) + len({i for i, _f, _k in file}) > 1:   # togliendo le parole da tutte resterebbero dei trattini soli e delle virgole in fila
        quali = sorted({*intere, *(i for i, _f, _k in file)})
        raise Errore(f"«{cerca[:60]}» c'e' in {len(quali)} righe ({_elenca(carta, quali)}) e non so quale togliere: "
                     + ("per una sola ripeti con «cerca» = tutta quella riga, insieme a quella sopra se sono uguali, scritte come sono li', e «testo» = come devono restare" if carta.tipo == "testo"
                        else "chiedi all'utente quale, e toglila dal suo programma"))
    if not intere and not file and (n := next((n for _i, _f, _k, n in in_fila if re.match(r"\s*[(–—-]", n[len(cerca):]) and _nudo(n[:len(cerca)]).split() == c), "")):   # «Rosa (capitana)»
        raise Errore(f"«{cerca[:60]}» e' solo una parte di «{n}»: per toglierlo tutto ripeti con «cerca» = \"{n}\"")
    if not intere and not file and cerca[-1:] not in ":;,(":
        # «Togli il latte», e nella lista c'e' «- latte 2 litri»: se ne va la riga, non resta «- 2 litri».
        voci = {i: r for i in righe if (r := _resto(carta.b[i].testo, c)) is not None and not _TOTALE.match(_spoglia(carta.b[i].testo)) and not _fila(carta.b[i].testo)}
        intere = [i for i, r in voci.items() if (not r or _e_quanto(r)) and _in_un_elenco(carta, i)]
        voci = [i for i in voci if i not in intere and _in_un_elenco(carta, i, sicuro=True)]
        file = [(i, f, k) for i, f, k, n in in_fila if (r := _resto(n, c)) is not None and (not r or _e_quanto(r))]
        if len(intere) + len(file) > 1 or not intere and not file and voci:
            quali = [*intere, *(i for i, _f, _k in file)] or voci
            esempio = " ".join(_spoglia(carta.b[quali[0]].testo).split())[:80]
            raise Errore(f"«{cerca[:60]}» e' solo una parte di {'quella riga' if len(quali) == 1 else 'quelle righe'} ({_elenca(carta, quali)}): per togliere la riga ripeti con «cerca» = \"{esempio}\"; per togliere solo quelle parole usa «cerca» = "
                         f"\"{esempio}\" e «testo» = come deve restare")
    if len(intere) == 1 and not file and not (carta.generi[intere[0]] and carta.sotto(intere[0])):
        i = intere[0]
        figlie = [" ".join(_spoglia(b.testo).split())[:60] for b in carta.b[i + 1:carta.fine(i)] if not _vuota(b)]
        tolta = carta.b[i].testo.strip() + (f" (e quello che le stava sotto: {', '.join(figlie[:6])})" if figlie else "")
        prima = _cose(carta)

        def fai(carta: _Carta) -> _Carta:
            via = _le_righe(carta.b[i:carta.fine(i)])
            carta.togli(i)
            if Counter({k: n for k, n in (prima - _cose(carta)).items() if k[0] == "riga"}) != via:   # le sue note e i suoi commenti se ne vanno con lei
                raise Errore("togliendola se ne andava anche qualcos'altro, e non ho salvato niente: fallo dal suo programma")
            return carta
        return _riscritto(dati, nome, tipo, fai), tolta
    if len(file) == 1 and not intere:
        i, f, k = file[0]
        nomi = [n for j, n in enumerate(f[1]) if j != k]
        return cambia_parole.cambia(dati, nome, carta.b[i].testo.strip(), _di_fila(f[0], nomi, *f[2:]).strip())[0], f[1][k]
    return None
