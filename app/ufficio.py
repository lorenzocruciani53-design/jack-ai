"""Word, Excel e PowerPoint letti un pezzo alla volta.

Questi file sono archivi compressi pieni di XML: 40 KB spediti possono diventare 100 MB aperti, e le librerie che li leggono
(python-docx, openpyxl, python-pptx) tengono in memoria tutto insieme. Qui il testo si prende mentre passa e il resto si
butta: la memoria e' sempre la stessa, qualunque cosa ci sia nel file, e ci si ferma appena il testo basta o e' passato troppo
tempo. Quelle librerie restano per CREARE i documenti (documenti.py, presentazioni.py, team_schede.py).

- testo_word(sorgente, massimo) e testo_powerpoint(sorgente, massimo): (testo, letto tutto?)
- fogli_excel(sorgente): (nome del foglio, righe), una riga alla volta, coi valori al loro posto
- apri_archivio(sorgente): per ogni altro ZIP che arriva da fuori

sorgente: i byte, o il percorso di un file su disco. TroppoGrande se il file e' fatto in un modo che un documento vero non ha."""
from __future__ import annotations

import collections
import contextlib
import datetime
import io
import itertools
import posixpath
import re
import time
import zipfile
import zlib
from xml.parsers import expat

from . import foglio
from .argini import TroppoGrande

SECONDI = 30                # oltre, si tiene quello che si e' letto
INDICE = 4_000_000          # byte dell'elenco dei file di un archivio (circa 40.000 file): Python lo carica tutto
PEZZO = 65_536              # byte aperti alla volta
SENZA_FINE = 3_000_000      # byte senza che finisca un solo pezzo di XML: nessun documento vero ne ha cosi'
PROFONDO = 400              # elementi uno dentro l'altro
TESTI_EXCEL = 60_000_000    # memoria per l'elenco delle parole di un Excel
MEMORIA = 75_000_000        # quella che puo' servire a leggere un documento (argini.posto)
CELLA_EXCEL = 32_767        # caratteri: il massimo di Excel
_ENORME = "è troppo grande da aprire qui: salvalo in PDF, o dividilo, e rimandalo."


class _Basta(Exception):
    """Il testo basta, o e' passato troppo tempo: non e' un errore."""


# ------------------------------------------------------------------ l'archivio

def apri_archivio(sorgente) -> zipfile.ZipFile:
    """Come zipfile.ZipFile, ma prima guarda quanto e' lungo l'elenco dei file: Python lo carica tutto, e in un archivio
    preparato apposta puo' pesare centinaia di MB."""
    if isinstance(sorgente, (bytes, bytearray)):
        sorgente = io.BytesIO(sorgente)
    with contextlib.nullcontext(sorgente) if hasattr(sorgente, "read") else open(sorgente, "rb") as f:
        fine = zipfile._EndRecData(f)  # la stessa lettura che fa ZipFile: due modi diversi di leggerlo si possono ingannare
    if fine and fine[zipfile._ECD_SIZE] > INDICE:
        raise TroppoGrande(_ENORME)
    return zipfile.ZipFile(sorgente)


class _Pacco:
    """Un documento di Office: i suoi pezzi per nome, e i collegamenti da un pezzo all'altro."""

    def __init__(self, sorgente, secondi: float):
        self.zip = apri_archivio(sorgente)
        self.scadenza = time.monotonic() + secondi
        self.pezzi = {i.filename.replace("\\", "/").lstrip("/").lower(): i for i in self.zip.infolist()}

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.zip.close()

    def passa(self, nome: str, lettore) -> None:
        for _ in self.a_pezzi(nome, lettore):
            pass

    def a_pezzi(self, nome: str, lettore):
        """Fa scorrere un pezzo di XML nel lettore (apre, chiude, testo) e si ferma dopo ogni parte letta."""
        info = self.pezzi.get(nome.lstrip("/").lower())
        if info is None:
            raise ValueError(f"manca una parte del documento ({nome})")
        if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            raise TroppoGrande(_ENORME)  # gli altri modi Python li apre tutti in una volta, e Office non li usa
        sigle, livello = {}, 0

        def corto(lungo: str) -> str:
            if len(sigle) > 2000:
                sigle.clear()
            sigle[lungo] = breve = _sigla(lungo)
            return breve

        def apre(nome, attributi):
            nonlocal livello
            livello += 1
            if livello > PROFONDO:
                raise TroppoGrande(_ENORME)
            lettore.apre(sigle.get(nome) or corto(nome), attributi)

        def chiude(nome):
            nonlocal livello
            livello -= 1
            lettore.chiude(sigle.get(nome) or corto(nome))

        def niente_dtd(*_):
            raise ValueError("il documento contiene istruzioni che un file di Office non ha")

        p = expat.ParserCreate(namespace_separator=" ")
        p.buffer_text = True
        p.StartElementHandler, p.EndElementHandler, p.CharacterDataHandler = apre, chiude, lettore.testo
        p.StartDoctypeDeclHandler = niente_dtd
        letti = 0
        with self.zip.open(info) as f:
            while dati := f.read(PEZZO):
                p.Parse(dati)
                letti += len(dati)
                if letti - max(p.CurrentByteIndex, 0) > SENZA_FINE:
                    raise TroppoGrande(_ENORME)
                if time.monotonic() > self.scadenza:
                    raise _Basta
                yield
        p.Parse(b"", True)
        yield

    def collegamenti(self, nome: str) -> dict[str, tuple[str, str]]:
        """{id: (tipo, pezzo)} dei collegamenti di un pezzo ('' = il documento intero)."""
        cartella, file = posixpath.split(nome)
        elenco = posixpath.join(cartella, "_rels", f"{file}.rels")
        lettore = _Collegamenti(cartella)
        if elenco.lower() in self.pezzi:
            self.passa(elenco, lettore)
        return lettore.trovati

    def principale(self) -> str:
        """Il pezzo da cui comincia il documento (di solito word/document.xml, ma non sempre)."""
        for tipo, pezzo in self.collegamenti("").values():
            if tipo == "officeDocument":
                return pezzo
        raise ValueError("non è un documento di Office")


_INDIRIZZI = re.compile(r"(wordprocessing|presentation|drawing|spreadsheet)ml(?:/2006)?/main$")
_SIGLE = {"wordprocessing": "w:", "presentation": "p:", "drawing": "a:", "spreadsheet": "s:"}


VUOTA = "(vuota)"


def _riga_di_documento(celle: list[str]) -> str:
    """Le caselle vuote si dicono se e' una tabella coi dati; dove sono quasi tutte vuote la tabella serve solo a mettere in ordine la pagina."""
    piene = sum(1 for c in celle if c)
    return " | ".join(c or VUOTA for c in celle if c or piene * 3 >= len(celle)) if piene else ""


def _sigla(lungo: str) -> str:
    """«http://…/wordprocessingml/2006/main p» diventa «w:p»."""
    indirizzo, _, nome = lungo.rpartition(" ")
    trovato = _INDIRIZZI.search(indirizzo)
    if trovato:
        return _SIGLE[trovato[1]] + nome
    return ("mc:" if indirizzo.endswith("markup-compatibility/2006") else "-:") + nome


def _attributo(attributi: dict, nome: str) -> str | None:
    """Un attributo con lo spazio dei nomi (w:val, r:id): si cerca dalla fine del nome."""
    for chiave, valore in attributi.items():
        if chiave.endswith(nome) and chiave[-len(nome) - 1:-len(nome)] == " ":
            return valore
    return None


class _Collegamenti:
    def __init__(self, cartella: str):
        self.cartella, self.trovati = cartella, {}

    def apre(self, nome, attributi):
        if nome == "-:Relationship" and attributi.get("TargetMode") != "External":
            if len(self.trovati) > 50_000:
                raise TroppoGrande(_ENORME)
            dove = posixpath.normpath(posixpath.join("/", self.cartella, attributi.get("Target") or "")).lstrip("/")
            self.trovati[attributi.get("Id")] = ((attributi.get("Type") or "").rsplit("/", 1)[-1], dove)

    def chiude(self, nome):
        pass

    def testo(self, dati):
        pass


class _Testo:
    """Le parti comuni a Word e PowerPoint: paragrafi, celle e righe delle tabelle. Ogni testo finito va nel contenitore
    aperto in quel momento (la pagina, o la cella): una tabella dentro una cella diventa righe della cella."""
    SALTA = {"mc:Fallback"}  # la copia per i programmi vecchi: direbbe tutto due volte

    def __init__(self, massimo: int):
        self.massimo, self.scritti = massimo, 0
        self.aperti: list[list[str]] = [[]]      # contenitori aperti: il primo e' il documento
        self.paragrafi: list[list[str]] = []     # paragrafi aperti (una casella di testo sta dentro un paragrafo)
        self.righe: list[list[str]] = []         # righe di tabella aperte: i testi delle celle
        self.saltati, self.prende = 0, False

    def testo(self, dati):
        if self.prende and self.paragrafi:
            self.scrivi(dati)

    def scrivi(self, dati: str) -> None:
        self.paragrafi[-1].append(dati)
        self.scritti += len(dati)
        if self.scritti > self.massimo:
            raise _Basta

    def metti(self, testo: str) -> None:
        dove = self.aperti[-1]
        if testo or len(dove) < 2 or dove[-1] or dove[-2]:  # al massimo due righe vuote di fila
            dove.append(testo)
            self.scritti += 1

    def finisci(self) -> None:
        """Il testo rimasto aperto quando ci si ferma a meta'."""
        while self.paragrafi:
            self.metti("".join(self.paragrafi.pop()))
        while len(self.aperti) > 1:
            sospeso = "\n".join(self.aperti.pop()).strip()
            riga = [*(self.righe.pop() if self.righe else []), sospeso]
            self.metti(" | ".join(c for c in riga if c))


# ------------------------------------------------------------------ Word

_RICHIAMI = {"w:footnoteReference": "footnote", "w:endnoteReference": "endnote", "w:commentReference": "comment"}


class _Word(_Testo):
    # Tabulazioni e misure del paragrafo, e il testo che risulta spostato altrove.
    SALTA = _Testo.SALTA | {"w:pPr", "w:moveFrom", "w:sectPr", "w:tblPr", "w:tblGrid", "w:rPr"}
    SEGNI = {"w:tab": "\t", "w:ptab": "\t", "w:cr": "\n", "w:noBreakHyphen": "-"}

    def __init__(self, massimo):
        super().__init__(massimo)
        self.sopra: list[dict[int, str]] = []   # per ogni tabella aperta: colonna -> testo della cella sopra
        self.celle: list[list] = []             # per ogni cella aperta: [larga quante colonne, unita a quella sopra?]
        self.colonna: list[int] = []            # per ogni riga aperta
        self.richiami: dict[tuple[str, str], str] = {}   # (che nota, il suo numero dentro al file) -> le parole a cui e' attaccata

    def apre(self, nome, attributi):
        if self.saltati or nome in self.SALTA:
            self.saltati += 1
        elif nome == "w:t":
            self.prende = True
        elif nome == "w:p":
            self.paragrafi.append([])
        elif nome in _RICHIAMI:
            if self.paragrafi and len(self.richiami) < 300:
                self.richiami[_RICHIAMI[nome], _attributo(attributi, "id") or ""] = " ".join("".join(self.paragrafi[-1]).split())[-45:]
        elif nome in self.SEGNI:
            if self.paragrafi:
                self.scrivi(self.SEGNI[nome])
        elif nome == "w:br":
            if self.paragrafi and (_attributo(attributi, "type") or "textWrapping") == "textWrapping":
                self.scrivi("\n")
        elif nome == "w:tbl":
            self.sopra.append({})
        elif nome == "w:tr":
            self.righe.append([])
            self.colonna.append(0)
        elif nome == "w:tc":
            self.aperti.append([])
            self.celle.append([1, False])
        elif nome == "w:gridSpan" and self.celle:
            larga = _attributo(attributi, "val") or ""
            self.celle[-1][0] = int(larga) if re.fullmatch(r"[1-9]\d?", larga) else 1  # Word arriva a 63 colonne
        elif nome == "w:vMerge" and self.celle:
            self.celle[-1][1] = (_attributo(attributi, "val") or "continue") == "continue"

    def chiude(self, nome):
        if self.saltati:
            self.saltati -= 1
        elif nome == "w:t":
            self.prende = False
        elif nome == "w:p" and self.paragrafi:
            self.metti("".join(self.paragrafi.pop()))
        elif nome == "w:tc" and self.celle and len(self.aperti) > 1:
            testo = "\n".join(self.aperti.pop()).strip()
            larga, unita = self.celle.pop()
            if self.righe and self.sopra and self.colonna:
                sopra, colonna = self.sopra[-1], self.colonna[-1]
                if unita and not testo:  # unita a quella sopra: vale il suo testo, se no la riga non si capisce
                    testo = sopra.get(colonna, "")
                    self.scritti += len(testo)
                if colonna < 100:
                    sopra[colonna] = testo
                self.colonna[-1] += larga
                self.righe[-1].append(testo)
        elif nome == "w:tr" and self.righe:
            self.colonna.pop()
            self.metti(_riga_di_documento(self.righe.pop()))
            if self.scritti > self.massimo:
                raise _Basta
        elif nome == "w:tbl" and self.sopra:
            self.sopra.pop()


class _NoteDiWord(_Word):
    """Le note a pie' di pagina, quelle in fondo e i commenti: ognuna col suo numero, e i commenti con chi li ha scritti."""

    def __init__(self, massimo):
        super().__init__(massimo)
        self.note: list[tuple[str, str, str]] = []   # (numero dentro al file, di chi, testo)
        self.adesso = None

    def apre(self, nome, attributi):
        if nome in ("w:footnote", "w:endnote", "w:comment"):
            self.adesso = None if (_attributo(attributi, "type") or "normal") != "normal" else (_attributo(attributi, "id") or "", " ".join((_attributo(attributi, "author") or "").split())[:60])   # la riga che le divide dalla pagina non e' una nota
            self.aperti = [[]]
        else:
            super().apre(nome, attributi)

    def chiude(self, nome):
        if nome in ("w:footnote", "w:endnote", "w:comment"):
            if self.adesso and (testo := " ".join(" ".join(self.aperti[0]).split())):
                self.note.append((*self.adesso, testo))
            self.adesso, self.aperti = None, [[]]
        else:
            super().chiude(nome)


def _le_note(pacco: _Pacco, richiami: dict) -> str:
    """Le note e i commenti, dopo il testo: «l'importo e' IVA esclusa» stava li', e Jack non lo vedeva (1/1/2027). Nel testo non ci sono segni in piu': le parole da cambiare restano quelle vere."""
    fuori = []
    for che, come in (("footnote", "Nota a piè di pagina"), ("endnote", "Nota in fondo"), ("comment", "Commento")):
        if f"word/{che}s.xml" not in pacco.pezzi:
            continue
        lettore = _NoteDiWord(40_000)
        try:
            pacco.passa(f"word/{che}s.xml", lettore)
        except _Basta:
            pass
        except (ValueError, TroppoGrande, expat.ExpatError, zipfile.BadZipFile, zlib.error, OSError):
            continue
        ordine = [n for c, n in richiami if c == che]
        for numero, chi, testo in sorted(lettore.note, key=lambda x: ordine.index(x[0]) if x[0] in ordine else 999):
            if numero in ordine:   # quella rimasta nel file dopo che il suo richiamo e' stato tolto non si vede nella pagina
                dopo = richiami[che, numero]
                fuori.append(f"({come}{f' {ordine.index(numero) + 1}' if che != 'comment' else f' di {chi}' if chi else ''}{f', dopo «{dopo}»' if dopo else ''}: {testo[:1500]})")
    return "\n".join(fuori[:200])


_SOLO_IL_NUMERO = re.compile(r"(?i)\b(?:pagina|pag|page|seite|di|of|von|de)\b|[\W\d_]+")


def _in_ogni_pagina(pacco: _Pacco) -> str:
    """Le righe in cima e in fondo a ogni pagina: il telefono da cambiare c'era anche li', e chi aveva letto il documento non lo sapeva (1/1/2027)."""
    fuori = []
    for come, dove in (("header", "In cima"), ("footer", "In fondo")):
        for pezzo in sorted(p for p in pacco.pezzi if re.fullmatch(rf"word/{come}\d{{0,3}}\.xml", p))[:6]:
            lettore = _Word(2000)
            try:
                pacco.passa(pezzo, lettore)
            except _Basta:
                lettore.finisci()
            except (ValueError, TroppoGrande, expat.ExpatError, zipfile.BadZipFile, zlib.error, OSError):
                continue
            testo = " / ".join(" ".join(r.split()) for r in lettore.aperti[0] if r.strip())
            if len(_SOLO_IL_NUMERO.sub("", testo)) >= 3:
                fuori.append(f"({dove} a ogni pagina: {testo[:1000]})")
    return "\n".join(dict.fromkeys(fuori))


def testo_word(sorgente, massimo: int, secondi: float = SECONDI) -> tuple[str, bool]:
    """(testo, letto tutto?) di un .docx: paragrafi e tabelle nell'ordine in cui sono nella pagina, una riga per ogni riga di
    tabella («cella | cella»). Per ultime le scritte che si ripetono in cima e in fondo alle pagine."""
    lettore, tutto, pagine = _Word(massimo), True, ""
    with _Pacco(sorgente, secondi) as pacco:
        try:
            pacco.passa(pacco.principale(), lettore)
            pagine = "\n".join(x for x in (_le_note(pacco, lettore.richiami) if lettore.richiami else "", _in_ogni_pagina(pacco)) if x)
        except _Basta:
            tutto = False
            lettore.finisci()
    testo = "\n".join(lettore.aperti[0]).strip()
    return (f"{testo}\n{pagine}".strip() if pagine and testo else testo)[:massimo], tutto


# ------------------------------------------------------------------ PowerPoint

class _Presentazione:
    def __init__(self):
        self.diapositive: list[str] = []

    def apre(self, nome, attributi):
        if nome == "p:sldId" and len(self.diapositive) < 5000:
            self.diapositive.append(_attributo(attributi, "id") or "")

    def chiude(self, nome):
        pass

    def testo(self, dati):
        pass


class _Diapositiva(_Testo):
    """Ogni forma con del testo, e le righe delle tabelle. Delle note del relatore solo il riquadro delle note (lì accanto
    ci sono anche il numero e la miniatura della diapositiva)."""

    def __init__(self, massimo, note=False):
        super().__init__(massimo)
        self.note, self.riquadro = note, ""

    def apre(self, nome, attributi):
        if self.saltati or nome in self.SALTA:
            self.saltati += 1
        elif nome == "a:t":
            self.prende = True
        elif nome == "a:p":
            self.paragrafi.append([])
        elif nome == "a:br":
            if self.paragrafi:
                self.scrivi("\n")
        elif nome == "p:sp":
            self.riquadro = ""
        elif nome == "p:ph":
            self.riquadro = attributi.get("type") or ""
        elif nome in ("p:txBody", "a:tc"):
            self.aperti.append([])
        elif nome == "a:tr":
            self.righe.append([])

    def chiude(self, nome):
        if self.saltati:
            self.saltati -= 1
        elif nome == "a:t":
            self.prende = False
        elif nome == "a:p" and self.paragrafi:
            self.metti("".join(self.paragrafi.pop()))
        elif nome in ("p:txBody", "a:tc") and len(self.aperti) > 1:
            testo = "\n".join(self.aperti.pop())
            if self.note and self.riquadro != "body":
                return
            if nome == "a:tc" and self.righe:
                self.righe[-1].append(testo.strip())
            elif testo.strip():
                self.metti(testo)
        elif nome == "a:tr" and self.righe:
            self.metti(_riga_di_documento(self.righe.pop()))


def testo_powerpoint(sorgente, massimo: int, secondi: float = SECONDI) -> tuple[str, bool]:
    """(testo, letto tutto?) di un .pptx: il testo di ogni diapositiva, con le note del relatore."""
    pagine, scritti, tutto = [], 0, True
    with _Pacco(sorgente, secondi) as pacco:
        principale = pacco.principale()
        elenco = _Presentazione()
        try:
            pacco.passa(principale, elenco)
            dove = pacco.collegamenti(principale)
            for numero, chiave in enumerate(elenco.diapositive, start=1):
                tipo, pezzo = dove.get(chiave, ("", ""))
                if tipo != "slide" or pezzo.lower() not in pacco.pezzi:
                    continue
                lettore, testi = _Diapositiva(massimo - scritti), []
                try:
                    pacco.passa(pezzo, lettore)
                    testi = [t for t in lettore.aperti[0] if t.strip()]
                    for altro, note in pacco.collegamenti(pezzo).values():
                        if altro == "notesSlide" and note.lower() in pacco.pezzi:
                            lettore = _Diapositiva(massimo - scritti, note=True)
                            pacco.passa(note, lettore)
                            scritto = "\n".join(lettore.aperti[0]).strip()
                            if scritto:
                                testi.append(f"[Note del relatore: {scritto}]")
                            break
                except _Basta:
                    tutto = False
                    lettore.finisci()
                    testi = testi or [t for t in lettore.aperti[0] if t.strip()]
                if testi:
                    pagine.append(f"[Diapositiva {numero}]\n" + "\n".join(testi))
                    scritti += len(pagine[-1])
                if not tutto or scritti >= massimo:
                    tutto = tutto and numero == len(elenco.diapositive)
                    break
        except _Basta:
            tutto = False
    return "\n\n".join(pagine).strip()[:massimo], tutto


# ------------------------------------------------------------------ Excel

class _Cartella:
    """I fogli, nell'ordine in cui si vedono, e se le date partono dal 1904 (i vecchi Mac)."""

    def __init__(self):
        self.fogli: list[tuple[str, str]] = []
        self.dal_1904 = False

    def apre(self, nome, attributi):
        if nome == "s:sheet" and len(self.fogli) < 2000:
            self.fogli.append(((attributi.get("name") or "")[:200], _attributo(attributi, "id") or ""))
        elif nome == "s:workbookPr":
            self.dal_1904 = attributi.get("date1904") in ("1", "true", "on")

    def chiude(self, nome):
        pass

    def testo(self, dati):
        pass


class _Parole:
    """L'elenco dei testi: le celle ne scrivono solo il numero."""

    def __init__(self):
        self.testi: list[str] = []
        self.pesa, self.voce, self.prende, self.pronuncia = 0, [], False, 0

    def apre(self, nome, attributi):
        if nome == "s:t":
            self.prende = not self.pronuncia
        elif nome == "s:si":
            self.voce = []
        elif nome == "s:rPh":  # come si pronuncia, nei file giapponesi
            self.pronuncia += 1

    def chiude(self, nome):
        if nome == "s:t":
            self.prende = False
        elif nome == "s:rPh":
            self.pronuncia -= 1
        elif nome == "s:si":
            testo = "".join(self.voce).replace("x005F_", "")
            self.testi.append(testo[:CELLA_EXCEL])
            self.pesa += len(testo) * 2 + 60
            self.voce = []
            if self.pesa > TESTI_EXCEL:
                raise _Basta

    def testo(self, dati):
        if self.prende and len(self.voce) < 20_000:
            self.voce.append(dati)


class _Stili:
    """Quali celle sono date: Excel le scrive come numeri, e' il formato a dirlo."""

    def __init__(self):
        self.scritti: dict[str, str] = {}
        self.formati: list[str] = []
        self.dentro = False

    def apre(self, nome, attributi):
        if nome == "s:numFmt" and len(self.scritti) < 20_000:
            self.scritti[attributi.get("numFmtId") or ""] = (attributi.get("formatCode") or "")[:250]
        elif nome == "s:cellXfs":
            self.dentro = True
        elif nome == "s:xf" and self.dentro and len(self.formati) < 70_000:
            self.formati.append(attributi.get("numFmtId") or "0")

    def chiude(self, nome):
        if nome == "s:cellXfs":
            self.dentro = False

    def testo(self, dati):
        pass

    def date(self) -> dict[str, bool]:
        """{numero dello stile: e' una durata?} solo per quelli che sono date, ore o durate."""
        from openpyxl.styles.numbers import builtin_format_code, is_date_format, is_timedelta_format
        visti: dict[str, bool | None] = {}
        for formato in set(self.formati):
            codice = self.scritti.get(formato) or (builtin_format_code(int(formato)) if re.fullmatch(r"\d{1,3}", formato) else None)
            visti[formato] = bool(is_timedelta_format(codice)) if codice and is_date_format(codice) else None
        return {str(i): visti[f] for i, f in enumerate(self.formati) if visti[f] is not None}


class _Foglio:
    def __init__(self, parole: list[str], date: dict[str, bool], dal_1904: bool, colonne: int):
        from openpyxl.utils.datetime import MAC_EPOCH, WINDOWS_EPOCH, from_excel, from_ISO8601
        self.da_excel, self.da_iso = from_excel, from_ISO8601
        self.parole, self.date, self.colonne = parole, date, colonne
        self.epoca = MAC_EPOCH if dal_1904 else WINDOWS_EPOCH
        self.pronte: list[list] = []
        self.riga: dict[int, object] = {}
        self.colonna, self.tipo, self.stile = 0, "n", "0"
        self.valore: list[str] = []
        self.lungo, self.prende, self.pronuncia = 0, False, 0

    def apre(self, nome, attributi):
        if nome == "s:c":
            self.colonna = _colonna(attributi.get("r") or "") or self.colonna + 1
            self.tipo, self.stile = attributi.get("t") or "n", attributi.get("s") or "0"
            self.valore, self.lungo = [], 0
        elif nome == "s:v" or nome == "s:t" and self.tipo == "inlineStr" and not self.pronuncia:
            self.prende = True
        elif nome == "s:row":
            self.riga, self.colonna = {}, 0
        elif nome == "s:rPh":
            self.pronuncia += 1

    def chiude(self, nome):
        if nome in ("s:v", "s:t"):
            self.prende = False
        elif nome == "s:c":
            if self.valore and self.colonna <= self.colonne:
                valore = self.leggi("".join(self.valore))
                if valore is not None:
                    self.riga[self.colonna] = valore
            self.valore = []
        elif nome == "s:row" and self.riga:
            self.pronte.append([self.riga.get(i) for i in range(1, max(self.riga) + 1)])
            self.riga = {}
        elif nome == "s:rPh":
            self.pronuncia -= 1

    def testo(self, dati):
        if self.prende and self.lungo < CELLA_EXCEL:
            self.valore.append(dati)
            self.lungo += len(dati)

    def leggi(self, scritto: str):
        """Il valore della cella, come lo da' openpyxl: testo, numero, vero o falso, data."""
        if self.tipo in ("str", "inlineStr", "e"):
            return scritto[:CELLA_EXCEL]
        try:
            if self.tipo == "s":
                n = int(scritto)
                return self.parole[n] if 0 <= n < len(self.parole) else "[testo non letto]"
            if self.tipo == "b":
                return bool(int(scritto))
            if self.tipo == "d":
                return self.da_iso(scritto)
            numero = float(scritto) if re.search(r"[.eE]", scritto) else int(scritto)
        except ValueError:
            return scritto[:200]
        if self.stile not in self.date:
            return numero
        try:
            return self.da_excel(numero, self.epoca, timedelta=self.date[self.stile])
        except (OverflowError, ValueError, ArithmeticError):
            return numero


def _colonna(cella: str) -> int:
    """«AB12» e' la colonna 28 (0 se non e' scritto come una cella)."""
    n = 0
    for c in cella[:4]:
        if not "A" <= c <= "Z":
            break
        n = n * 26 + ord(c) - 64
    return n


def fogli_excel(sorgente, colonne: int = 1000, secondi: float = SECONDI, tagliato=lambda: None):
    """(nome del foglio, righe) per ogni foglio di un .xlsx, nell'ordine in cui si vedono. Le righe arrivano una alla volta, solo
    quelle con qualcosa dentro, coi valori al loro posto (None dove la cella e' vuota). Le righe di un foglio vanno lette
    prima di passare al prossimo, e finche' si leggono il generatore va tenuto in una variabile (se no l'archivio si chiude).
    tagliato() si chiama se ci si ferma prima della fine: chi importa li' solleva un errore, per non perdere righe in silenzio."""
    with _Pacco(sorgente, secondi) as pacco:
        principale = pacco.principale()
        cartella, parole, stili = _Cartella(), _Parole(), _Stili()
        pacco.passa(principale, cartella)
        dove = pacco.collegamenti(principale)
        for tipo, lettore in (("sharedStrings", parole), ("styles", stili)):
            pezzo = next((p for t, p in dove.values() if t == tipo), "")
            if pezzo.lower() in pacco.pezzi:
                try:
                    pacco.passa(pezzo, lettore)
                except _Basta:
                    tagliato()
        date = stili.date()
        for nome, chiave in cartella.fogli:
            tipo, pezzo = dove.get(chiave, ("", ""))
            if tipo == "worksheet" and pezzo.lower() in pacco.pezzi:
                yield nome, _righe(pacco, pezzo, _Foglio(parole.testi, date, cartella.dal_1904, colonne), tagliato)


def _righe(pacco: _Pacco, pezzo: str, foglio: _Foglio, tagliato):
    try:
        for _ in pacco.a_pezzi(pezzo, foglio):
            pronte, foglio.pronte = foglio.pronte, []
            yield from pronte
    except _Basta:
        yield from foglio.pronte
        tagliato()


def _con_le_vuote(riga: list, testata: list | None) -> str:
    """Una riga di una tabella coi buchi al loro posto. «Amato Leo | sì» non dice se «sì» e' l'allergia o la quota pagata: le caselle vuote sparivano, e le ultime della riga anche
    (25/12/2026). Fuori dalle tabelle, e nei fogli larghissimi, si leggono solo quelle piene."""
    if testata is None or len(testata) > 40 or not any(v is not None for v in riga[:len(testata)]):
        return " | ".join(str(v) for v in riga if v is not None)
    intera = [*riga, *([None] * (len(testata) - len(riga)))]
    da = next(i for i, v in enumerate(testata) if v is not None)
    return " | ".join(VUOTA if v is None else str(v) for i, v in enumerate(intera) if v is not None or i >= da and i < len(testata) and testata[i] is not None)


def _e_una_testata(riga: list) -> bool:
    """Almeno due parole di fila, corte, una per colonna: i nomi delle colonne. Anche «Cognome e nome | 7/11 | 14/11 | 21/11», le date delle lezioni: sotto, di «x | x | x» non si sapeva a quali era mancato (1/1/2027)."""
    piene = [v for v in riga if v is not None]
    if sum(isinstance(v, (datetime.date, datetime.time)) for v in piene) > 1:
        piene = [str(v) if isinstance(v, (datetime.date, datetime.time)) else v for v in piene]
    return len(piene) > 1 and all(isinstance(v, str) and v.strip() and len(v) <= 60 and not v.rstrip().endswith(":") for v in piene) and len({v.strip().lower() for v in piene}) == len(piene)


def _a_giorni(riga: list, prossime: list[list]):
    """Se quella riga ha in cima i giorni del mese: (da che posto, quanti, i nomi di tutte le colonne). Serve a dire di ogni «F» di che giorno e' (1/1/2027)."""
    if len(riga) < 8 or not foglio.giorni_in_fila(riga) or not (trovati := foglio.giorni_in_cima(riga, [r for r in prossime if not ((q := foglio.giorni_in_fila(riga)) and foglio.le_iniziali(r, q[0], len(q[1])))])):
        return None
    da, giorni = trovati
    nomi = ["" if v is None else " ".join(str(v).split()) for v in riga]
    detti = nomi[da:da + len(giorni)]
    if any(len(n) > 8 for n in detti) or len(set(detti)) < len(detti):   # «2027-01-19 00:00:00»
        nomi[da:da + len(giorni)] = foglio.nomi_dei_giorni(giorni)
    return da, len(giorni), nomi


def _coi_giorni(riga: list, griglia) -> str:
    """«Bruno Sala | Magazzino | 4: F | 5: F | 13: P | Giorni di ferie: 2»: le caselle vuote erano sparite, e «F | F | P» non dice di che giorno sono."""
    da, quanti, nomi = griglia
    if not any(v is not None for v in riga[da:]) and sum(v is not None for v in riga) < 2:   # «MAGAZZINO», un titolo in mezzo
        return " | ".join(str(v) for v in riga if v is not None)
    if foglio.le_iniziali(riga, da, quanti):   # «v | s | d | l»: che giorno e' ognuno
        return " | ".join(["(giorni della settimana)", *(f"{nomi[i]}: {riga[i]}" for i in range(da, min(len(riga), da + quanti)) if riga[i] is not None)])
    prima = [VUOTA if v is None else str(v) for i, v in enumerate([*riga[:da], *([None] * (da - len(riga)))]) if v is not None or nomi[i]]
    return " | ".join([*prima, *(f"{nomi[i] if i < len(nomi) and nomi[i] else 'colonna ' + foglio.lettera(i + 1)}: {v}" for i, v in enumerate(riga) if i >= da and v is not None)])


def _coi_posti(riga: list, testata: list, numeri: list[int]) -> str:
    """«D | 1: Tosi | 7: Ughetti | 8: Ughetti | vuoti: dal 2 al 6 (5 di fila), dal 9 al 12 (4 di fila)»: di una piantina si dice chi c'e' in ogni posto, e quali sono vuoti. Una colonna in mezzo (il corridoio) spezza la fila."""
    dentro = [(i, riga[i] if i < len(riga) else None) for i in numeri]
    if not any(v is not None for v in riga[:numeri[0]]) or any(v is not None for _i, v in dentro) and not any(isinstance(v, str) for _i, v in dentro):   # «Posti liberi | 76»
        return " | ".join(str(v) for v in riga if v is not None)
    altri = [f"{' '.join(str(testata[i]).split()) if i < len(testata) and testata[i] is not None else 'colonna ' + foglio.lettera(i + 1)}: {v}" for i, v in enumerate(riga) if i > numeri[0] and i not in numeri and v is not None]
    vuoti = []
    for i, v in dentro:
        if v is None and vuoti and vuoti[-1][-1] == i - 1:
            vuoti[-1].append(i)
        elif v is None:
            vuoti.append([i])
    vuoti = [f"dal {testata[v[0]]} al {testata[v[-1]]} ({len(v)} di fila)" if len(v) > 1 else str(testata[v[0]]) for v in vuoti]
    return " | ".join([*(str(v) for v in riga[:numeri[0]] if v is not None), *(f"{testata[i]}: {v}" for i, v in dentro if v is not None), *altri, *([f"vuoti: {', '.join(vuoti)}"] if vuoti else [])])


def testo_excel(sorgente, massimo: int, secondi: float = SECONDI) -> tuple[str, bool]:
    """(testo, letto tutto?) di un .xlsx: ogni foglio, una riga di testo per riga («cella | cella»)."""
    pezzi, scritti, tagli = [], 0, []
    for nome, righe in fogli_excel(sorgente, secondi=secondi, tagliato=lambda: tagli.append(nome)):
        pezzi.append(f"[Foglio: {nome}]")
        scritti += len(pezzi[-1]) + 1
        testata = griglia = sala = None
        sue = 0   # le righe gia' lette sotto ai giorni
        attesa = collections.deque()   # le righe dopo, lette solo quando servono a capire se questa e' la riga dei giorni
        while (riga := attesa.popleft() if attesa else next(righe, None)) is not None:
            nuova = None
            if (testata is None or griglia or len(testata) * 2 < len(riga)) and len(riga) > 7 and foglio.giorni_in_fila(riga):
                attesa.extend(itertools.islice(righe, max(0, 6 - len(attesa))))
                nuova = _a_giorni(riga, list(attesa))
            if not nuova and not griglia and len(riga) > 4 and sum(type(v) is int for v in riga) > 3:
                attesa.extend(itertools.islice(righe, max(0, 6 - len(attesa))))
                if posti := foglio.posti_in_cima(riga, list(attesa)):   # la piantina di una sala (2/1/2027)
                    testata, sala = riga, posti
                    pezzi.append(" | ".join(" ".join(str(v).split()) for v in riga if v is not None))
                    scritti += len(pezzi[-1]) + 1
                    continue
            if sala and foglio.altri_titoli(riga):
                testata, sala = riga, None
            if nuova:   # «Nome | Reparto | 1 | 2 | … | 31»
                testata, griglia, sue = riga, nuova, 0
                pezzi.append(" | ".join(n for n in nuova[2] if n))
            else:
                if griglia and sue and any(v is not None for v in riga[griglia[0]:]) and foglio.altri_titoli(riga):   # sotto ai turni c'e' un'altra tabella: «Ada | 1: 333111» non e' il primo del mese (1/1/2027)
                    testata, griglia = riga, None
                pezzi.append(_coi_giorni(riga, griglia) if griglia else _coi_posti(riga, testata, sala) if sala else _con_le_vuote(riga, testata))
                sue += not pezzi[-1].startswith("(giorni della settimana)")
            if testata is None and _e_una_testata(riga):
                testata = riga
            scritti += len(pezzi[-1]) + 1
            if scritti > massimo:
                return "\n".join(pezzi).strip()[:massimo], False
    return "\n".join(pezzi).strip()[:massimo], not tagli
