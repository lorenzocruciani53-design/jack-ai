"""Gli argini: quanto pesa davvero quello che arriva da fuori, guardato PRIMA di aprirlo.

Jack ha un processo solo e 512 MB di memoria, per tutti. Una foto, un documento o una pagina web possono essere piccoli da
spedire e diventare enormi una volta aperti: qui si guarda la misura vera prima, e i lavori pesanti si fanno in fila.
- foto: apri_foto e misure_foto (chat, logo e schede del Team, foto da modificare);
- documenti: ufficio.py legge Word, Excel e PowerPoint un pezzo alla volta; i PDF hanno i loro limiti in attachments.py;
- risposte dei siti e dei servizi collegati: agganci, per i client httpx, e scaricando, per chi ne usa di grandi;
- testi: MASSIMO_MESSAGGIO, sfoltisci per le file interminabili di righe vuote, json_leggero;
- file caricati: carico e SU_DISCO, per non averne troppi tutti insieme; quello che si apre di una richiesta sta in moduli.py;
- file che partono: SulDisco, che in memoria ne tiene un pezzetto; IN_USCITA per le altre risposte grandi;
- richieste: Turni, perche' una persona sola non ne faccia fare a Jack cento insieme (main._InFila);
- database: NEL_DATABASE e RISCRITTO, perche' una persona sola non lo riempia per tutti (main._LimiteCorpo, e dove si salva);
- tutto il resto: Cintura, l'ultima difesa. Chi chiede piu' memoria di quella che resta riceve un errore, e Jack resta acceso.
I limiti sono larghi per chi usa Jack davvero (una foto da 108 megapixel, una scansione A4 a 600 punti, un libro in Word).
Si provano con tests/test_argini.py."""
from __future__ import annotations

import asyncio
import contextlib
import contextvars
import ctypes
import gc
import io
import json
import math
import os
import re
import signal
import sys
import tempfile
import threading
import time
import warnings
import weakref
import zlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import islice

import httpx
from PIL import Image, ImageOps, JpegImagePlugin

from . import config

# Per tutto Jack, anche per le librerie che aprono foto da sole (quella dei PDF): oltre il doppio di questi punti Pillow si
# rifiuta. Le foto dei telefoni piu' grandi passano da apri_foto, che ha i suoi conti.
Image.MAX_IMAGE_PIXELS = 20_000_000
warnings.filterwarnings("ignore", category=Image.DecompressionBombWarning)  # fino al doppio si apre: niente avvisi nel registro


class TroppoGrande(ValueError):
    """Il messaggio va dopo il nome della cosa: «foto.png» è troppo grande da aprire…"""


# ------------------------------------------------------------------ un posto per ogni lavoro pesante

MEMORIA = 200_000_000  # byte che i file aperti nello stesso momento possono occupare, di tutte le persone insieme
INSIEME = 300_000_000  # gli stessi, piu' tutto quello che tengono i Conti: file caricati, risposte che partono, messaggi dei PC
_occupata = 0          # da posto()
_contata = 0           # dai Conti
_POSTO = threading.Condition()   # rientrante: un file di cui nessuno ha piu' bisogno puo' togliersi dal conto in qualunque momento
# Lavori che tengono occupato il processore: pochi alla volta, e in fila qui. Se aspettassero nei thread di tutti
# (web_comune.THREAD_ATTESE) basterebbero cento foto enormi per lasciare fuori le letture del database.
_CORSIE = {nome: ThreadPoolExecutor(max_workers=quanti, thread_name_prefix=nome)
           for nome, quanti in (("foto", 3), ("documenti", 2), ("filmati", 6))}


@contextlib.contextmanager
def posto(pesa: float, attesa: float = 60):
    """Aspetta che ci sia memoria per un lavoro che ne usa `pesa` byte. Quelli piccoli passano accanto a uno grande; due grandi
    insieme no."""
    global _occupata

    def ci_sta() -> bool:
        return not _occupata or _occupata + pesa <= MEMORIA and _occupata + _contata + pesa <= INSIEME
    with _POSTO:
        if not _POSTO.wait_for(ci_sta, attesa):
            raise TroppoGrande("non si apre adesso: sto già leggendo altri file molto grandi. Riprova tra un minuto.")
        _occupata += pesa
    try:
        yield
    finally:
        with _POSTO:
            _occupata -= pesa
            _POSTO.notify_all()


_ripulita = float("-inf")


def _ripulisci() -> bool:
    """Prima di dire che non c'e' posto: quello che nessuno usa piu', ma che Python non ha ancora buttato (succede dopo un errore), se
    ne va adesso. Al massimo una volta al minuto: ci mette un attimo, e intanto Jack e' fermo."""
    global _ripulita
    if time.monotonic() - _ripulita < 60:
        return False
    _ripulita = time.monotonic()
    gc.collect()
    return True


class Conto:
    """Quanti byte di una cosa ci sono adesso, di tutti e di ognuno. Oltre il massimo si dice di no; e una persona che ne ha gia' non
    arriva mai a occuparne piu' della sua parte (meta', se non e' detto). Quelli in memoria, sommati, non superano mai INSIEME."""

    def __init__(self, massimo: int, a_testa: int = 0, disco: bool = False):
        self.massimo, self.a_testa, self.disco, self.usati, self.di = massimo, a_testa or massimo // 2, disco, 0, Counter()

    def aggiungi(self, peso: int, chi: str = "", passa: bool = False) -> bool:
        """passa: anche oltre la sua parte, ma mai oltre il massimo di tutti."""
        return self._prende(peso, chi, passa) or _ripulisci() and self._prende(peso, chi, passa)

    def _prende(self, peso: int, chi: str, passa: bool) -> bool:
        with _POSTO:
            suoi = self.di[chi] if chi and not passa else 0
            if peso > 0 and (self.usati + peso > self.massimo or suoi and suoi + peso > self.a_testa
                             or not self.disco and _occupata + _contata + peso > INSIEME):
                return False
            self.somma(peso, chi)
            return True

    def pieno(self, chi: str = "") -> bool:
        """Adesso non c'e' posto per altro: chi conta con somma lo guarda prima di cominciare."""
        def lo_e() -> bool:
            return self.usati >= self.massimo or self.di.get(chi, 0) >= self.a_testa
        return lo_e() and not (_ripulisci() and not lo_e())

    def somma(self, peso: int, chi: str = "") -> None:
        global _contata
        with _POSTO:
            self.usati += peso
            self.di[chi] += peso
            if self.di[chi] <= 0:
                del self.di[chi]
            if not self.disco:
                _contata += peso
                if peso < 0:
                    _POSTO.notify_all()

    def togli(self, peso: int, chi: str = "") -> None:
        self.somma(-peso, chi)


# I file caricati. Meta' (55 MB) a testa: un po' piu' del piu' grande che si manda cosi' (50 MB, lo storico del Team).
IN_MEMORIA = Conto(110 * 2**20)
DI_CHAT = Conto(100 * 2**20, 40 * 2**20)  # le chat lunghissime, mentre Jack risponde
IN_USCITA = Conto(120 * 2**20, 24 * 2**20)  # le risposte grandi, finche' chi le ha chieste non le ha ricevute (main._InFila)
DAI_PC = Conto(80 * 2**20, 24 * 2**20)  # i messaggi grandi dei PC, mentre arrivano e finche' qualcuno usa quello che c'era dentro
DA_FUORI = Conto(50 * 2**20, 12 * 2**20)  # chi non e' entrato, per la rete da cui chiama: non tocca i conti degli altri
SU_DISCO = Conto(400 * 2**20, disco=True)  # i moduli con file, mentre arrivano (main._LimiteCorpo)
DAL_DISCO = Conto(300 * 2**20, 80 * 2**20, disco=True)  # i file che partono (SulDisco)
DAL_WEB = Conto(175 * 2**20, 30 * 2**20)  # quello che Jack scarica: pagine, allegati, risposte dei servizi. Contato tre volte, che aperto pesa di piu'
WEB_PIENO = 100 * 2**20   # da qui in su va avanti solo la prima cosa chiesta: la piu' grande pesa 75
SCATTO_WEB = 256 * 1024   # byte: una pagina normale non si conta nemmeno
ATTESA_WEB = 90           # secondi, per un posto
_IN_ARRIVO: dict[int, str] = {}   # le cose grandi che si stanno scaricando, dalla prima chiesta, e di chi sono
_SCARICATO: contextvars.ContextVar[list | None] = contextvars.ContextVar("jack_scaricato", default=None)


@contextlib.contextmanager
def scaricando():
    """Quello che si scarica qui dentro e' una cosa sola, e resta contato fino in fondo: di solito si prende il contenuto, la risposta si
    butta, e intanto quel contenuto si legge."""
    posti = []
    segno = _SCARICATO.set(posti)
    try:
        yield
    finally:
        _SCARICATO.reset(segno)
        while posti:
            posti.pop().libera()
        _IN_ARRIVO.pop(id(posti), None)


async def in_corsia(corsia: str, funzione, *argomenti):
    """Come asyncio.to_thread, per aprire foto, documenti e filmati (audio compresi)."""
    return await asyncio.get_running_loop().run_in_executor(_CORSIE[corsia], contextvars.copy_context().run, funzione, *argomenti)


# ------------------------------------------------------------------ foto

MEMORIA_FOTO = 170_000_000     # byte che una foto puo' occupare mentre si apre
PUNTI_A_STRISCE = 125_000_000  # un jpeg normale si apre una striscia alla volta e gia' ridotto: qui conta solo il tempo
# Solo questi: un'icona .ico, per esempio, dichiara la misura dell'icona e dentro puo' avere una foto qualsiasi.
_FORMATI = ("PNG", "WEBP", "GIF", "BMP", "TIFF", "AVIF", "HEIF")
# Byte per ogni punto mentre si apre e si rimpicciolisce (misurati il 23/12/2026): quelli trasparenti si copiano una volta in piu'.
_A_PUNTO = {"1": 2, "L": 2, "P": 5, "RGB": 4, "YCbCr": 4, "CMYK": 4}
_A_PUNTO_FORMATO = {"WEBP": 14, "AVIF": 10, "HEIF": 12, "TIFF": 8}


def _a_strisce(dati: bytes) -> bool:
    """Un jpeg che si apre una striscia alla volta. Quelli progressivi, o con i colori in passate separate, si tengono
    interi in memoria anche quando si chiedono gia' ridotti."""
    i, colori = 2, 0
    while i + 4 <= len(dati) and dati[i] == 0xFF:
        while i < len(dati) and dati[i] == 0xFF:
            i += 1
        segno, i = dati[i] if i < len(dati) else 0, i + 1
        if segno == 0x01 or 0xD0 <= segno <= 0xD8:
            continue
        if segno in (0xC0, 0xC1) and i + 7 < len(dati):
            colori = dati[i + 7]
        elif 0xC2 <= segno <= 0xCF and segno not in (0xC4, 0xC8, 0xCC):
            return False
        elif segno == 0xDA:
            return colori > 0 and i + 2 < len(dati) and dati[i + 2] == colori
        i += int.from_bytes(dati[i:i + 2], "big")
    return False


def _misura_webp(dati: bytes) -> tuple[int, int]:
    """Larghezza e altezza scritte all'inizio di un webp: la libreria prenota la memoria gia' aprendolo."""
    if dati[:4] != b"RIFF" or dati[8:12] != b"WEBP" or len(dati) < 30:
        return 0, 0
    if dati[12:16] == b"VP8X":
        return int.from_bytes(dati[24:27], "little") + 1, int.from_bytes(dati[27:30], "little") + 1
    if dati[12:16] == b"VP8L":
        n = int.from_bytes(dati[21:25], "little")
        return (n & 0x3FFF) + 1, (n >> 14 & 0x3FFF) + 1
    return int.from_bytes(dati[26:28], "little") & 0x3FFF, int.from_bytes(dati[28:30], "little") & 0x3FFF


def _troppi_punti() -> TroppoGrande:
    return TroppoGrande("è troppo grande da aprire: mandala più piccola, o in formato JPG.")


def _apri_senza_leggere(dati: bytes) -> Image.Image:
    """La foto ancora da leggere: si sanno solo le misure. Un jpeg non ha il limite di tutti (si apre gia' ridotto)."""
    if dati[:3] == b"\xff\xd8\xff":
        return JpegImagePlugin.JpegImageFile(io.BytesIO(dati))
    larga, alta = _misura_webp(dati)
    if larga * alta * _A_PUNTO_FORMATO["WEBP"] > MEMORIA_FOTO:
        raise _troppi_punti()
    Image.init()
    try:
        img = Image.open(io.BytesIO(dati), formats=[f for f in _FORMATI if f in Image.OPEN])
    except Image.DecompressionBombError as exc:
        raise TroppoGrande("è troppo grande da aprire: mandala più piccola, o in formato JPG.") from exc
    if img.format == "TIFF":  # le mattonelle di un tiff possono essere molto piu' grandi della foto
        larga, alta = (int(img.tag_v2.get(t) or 0) for t in (322, 323))
        if larga * alta > max(4_000_000, img.width * img.height * 2):
            raise _troppi_punti()
    return img


def misure_foto(dati: bytes) -> tuple[int, int]:
    """Larghezza e altezza, senza aprire la foto."""
    with _apri_senza_leggere(dati) as img:
        return img.size


def apri_foto(dati: bytes, lato: int, trasparenza: bool = False) -> Image.Image:
    """La foto dritta e rimpicciolita (lato lungo al massimo `lato`), sul bianco o con la sua trasparenza. TroppoGrande se
    aprirla riempirebbe la memoria; gli altri errori sono quelli di Pillow (foto rovinata, formato sconosciuto)."""
    img = _apri_senza_leggere(dati)
    larga, alta = img.size
    punti, scala = larga * alta, lato / max(larga, alta, 1)
    a_punto = max(_A_PUNTO.get(img.mode, 9), _A_PUNTO_FORMATO.get(img.format or "", 0))
    if img.mode == "P" and "transparency" in img.info:
        a_punto = max(a_punto, 9)
    pesa = punti * a_punto
    if img.format == "JPEG":
        intera = 0 if _a_strisce(dati) else punti * 6
        if scala < 1:  # si apre gia' ridotta: poca memoria. Una volta e mezza la misura finale, per non perdere nitidezza
            img.draft("RGB", (math.ceil(larga * scala * 1.5), math.ceil(alta * scala * 1.5)))
        pesa = intera + img.width * img.height * a_punto
    if pesa > MEMORIA_FOTO or punti > PUNTI_A_STRISCE:
        raise _troppi_punti()
    with posto(pesa):
        if img.mode == "1":
            img = img.convert("L")
        elif img.mode in ("P", "PA"):
            img = img.convert("RGBA" if img.mode == "PA" or "transparency" in img.info else "RGB")
        elif img.mode in ("LAB", "HSV"):  # non si possono rimpicciolire cosi' come sono
            img = img.convert("RGB")
        if scala < 1:
            img.thumbnail((lato, lato))  # prima piccola, poi il resto: ogni copia pesa quanto la foto
        img = ImageOps.exif_transpose(img)  # le foto del telefono restano dritte
        if trasparenza:
            return img.convert("RGBA")
        if img.mode != "RGB":
            piena = img.convert("RGBA")
            img = Image.new("RGB", piena.size, "white")
            img.paste(piena, mask=piena.getchannel("A"))
        img.load()
        return img


# ------------------------------------------------------------------ risposte dalla rete

class RispostaTroppoGrande(httpx.DecodingError):
    pass


class _APezzi:
    """Apre una risposta compressa un pezzo piccolo alla volta."""

    def __init__(self, flusso, compressa: bool):
        self.flusso = flusso
        self.apre = zlib.decompressobj(47) if compressa else None  # 47: gzip o zlib, lo capisce da solo
        self.prima = True

    def _pezzi(self, dati: bytes):
        if not self.apre:
            yield dati
            return
        while dati and not self.apre.eof:
            try:
                aperti = self.apre.decompress(dati, 65_536)
            except zlib.error as exc:
                if not self.prima:
                    raise httpx.DecodingError("Risposta rovinata.") from exc
                self.prima, self.apre = False, zlib.decompressobj(-15)  # «deflate» senza intestazione
                continue
            self.prima = False
            dati = self.apre.unconsumed_tail
            if aperti:
                yield aperti


class _Misurata(_APezzi, httpx.AsyncByteStream):
    """Il corpo di una risposta: ci si ferma al massimo, non dopo averlo gia' in memoria. E quelle grandi si contano (DAL_WEB): se
    una persona ne chiede tante insieme arrivano un po' alla volta."""

    def __init__(self, flusso, compressa: bool, massimo: int, secondi: float):
        super().__init__(flusso, compressa)
        self.massimo, self.secondi, self.chi, di_tutti = massimo, secondi, CHI.get(), _SCARICATO.get()
        self.suoi, self.posti = di_tutti is None, [] if di_tutti is None else di_tutti

    async def __aiter__(self):
        letti, contati, fine = 0, SCATTO_WEB, time.monotonic() + self.secondi
        async for dati in self.flusso:
            for pezzo in self._pezzi(dati):
                letti += len(pezzo)
                if letti > self.massimo:
                    raise RispostaTroppoGrande("La risposta e' troppo grande.")
                while letti > contati:
                    prima, contati = time.monotonic(), contati + SCATTO_WEB
                    self.posti.append(await self._posto())
                    fine += time.monotonic() - prima   # chi aspetta il posto non e' un sito lento
                yield pezzo
            if time.monotonic() > fine:
                raise httpx.ReadTimeout("La risposta non finisce mai.")

    async def _posto(self) -> Carico:
        """Se il posto non c'e' si aspetta. Va avanti sempre la cosa chiesta per prima, di una persona e di tutti: due a meta' si
        aspetterebbero per sempre."""
        io, fine = id(self.posti), time.monotonic() + ATTESA_WEB
        _IN_ARRIVO.setdefault(io, self.chi)
        while True:
            in_fila = list(_IN_ARRIVO.items())
            prima, sua = in_fila[0][0] == io, next((k for k, chi in in_fila if chi == self.chi), io) == io
            if prima or DAL_WEB.usati < WEB_PIENO:
                preso = carico(3 * SCATTO_WEB, self.chi, DAL_WEB, prima or sua)
                if preso is not None:
                    return preso
            if time.monotonic() > fine:
                raise RispostaTroppoGrande("Sto gia' scaricando troppe cose.")
            await asyncio.sleep(0.1)

    async def aclose(self) -> None:
        if self.suoi:
            _IN_ARRIVO.pop(id(self.posti), None)
        flusso, self.flusso = self.flusso, None   # httpx lo lega alla risposta, e la risposta a lui: resterebbe in memoria tutto
        if flusso is not None:
            await flusso.aclose()


INTESTAZIONI = {"Accept-Encoding": "gzip, deflate"}  # i soli modi di comprimere che _APezzi sa aprire


def _compressa(r: httpx.Response) -> bool:
    """La risposta e' compressa? (Da qui in poi la apre _APezzi, non piu' httpx.)"""
    come = [c.strip().lower() for c in r.headers.get("content-encoding", "").split(",")]
    come = [c for c in come if c and c != "identity"]
    if len(come) > 1 or come and come[0] not in ("gzip", "x-gzip", "deflate"):
        raise httpx.DecodingError("Risposta compressa in un modo che non leggo.")
    if come and not r.is_stream_consumed:
        del r.headers["content-encoding"]
    return bool(come)


def pezzi(r: httpx.Response):
    """Il corpo di una risposta (aperta con Client.stream e INTESTAZIONI), in pezzi che restano piccoli anche se era compressa."""
    apre = _APezzi(r.iter_raw(), _compressa(r))
    for dati in apre.flusso:
        yield from apre._pezzi(dati)


def agganci(massimo: int, secondi: float = 60) -> dict:
    """Per httpx.AsyncClient(event_hooks=..., headers=INTESTAZIONI): nessuna risposta, una volta aperta, supera `massimo` byte (o
    quelli chiesti da una singola richiesta, extensions={"massimo": ...}) ne' dura piu' di `secondi`. Quelle compresse piu'
    volte non si leggono. Chi va oltre solleva un httpx.HTTPError, come un sito che non risponde."""
    async def misura(r: httpx.Response) -> None:
        compressa = _compressa(r)
        if not r.is_stream_consumed:  # gia' letta: le risposte finte delle prove
            r.stream = _Misurata(r.stream, compressa, r.request.extensions.get("massimo", massimo), secondi)
    return {"response": [misura]}


# ------------------------------------------------------------------ testi

MASSIMO_MESSAGGIO = 200_000  # caratteri: un centinaio di pagine scritte nella casella. Oltre, si allega il file
MASSIMO_CHAT = 4_000_000     # caratteri di tutta una chat: duemila pagine. Jack la rilegge ogni volta che si apre e a ogni messaggio
RIGHE_VUOTE = 30             # di fila: oltre, ne restano 2
_TROPPI_SPAZI = re.compile(r"[^\S\n]{200,}")   # di fila, nella stessa riga: oltre, ne restano 20
_RIGHE = re.compile(r"\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]")


def estremi(testo, massimo: int = 12_000):
    """L'inizio e la fine di un testo lunghissimo: quello che si chiede a Jack sta li', in mezzo c'e' il testo incollato. Per i
    controlli che cercano frasi in quello che scrive l'utente: su cento pagine ci metterebbero un secondo, fermando tutti."""
    if not isinstance(testo, str) or len(testo) <= massimo:
        return testo
    return testo[:massimo * 2 // 3] + "\n" + testo[-(massimo // 3):]


def sfoltisci(testo):
    """Il testo senza le file interminabili di righe vuote e di spazi: i controlli di Jack cercano frasi, e su migliaia di righe
    vuote ci metterebbero secondi, fermando tutti. Un testo normale torna identico."""
    if not isinstance(testo, str) or len(testo) <= RIGHE_VUOTE:
        return testo
    testo = _TROPPI_SPAZI.sub(" " * 20, testo)
    tenute, vuote, tolte = [], 0, False
    for riga in _RIGHE.split(testo):
        if riga.strip():
            if vuote > RIGHE_VUOTE:
                del tenute[2 - vuote:]
                tolte = True
            vuote = 0
        else:
            vuote += 1
        tenute.append(riga)
    if vuote > RIGHE_VUOTE:
        del tenute[2 - vuote:]
        tolte = True
    return "\n".join(tenute) if tolte else testo


_PEZZI_JSON = re.compile(rb'"[^"\\]*+(?:\\.[^"\\]*+)*+"?|[\[{,]', re.S)


def json_leggero(grezzo: bytes, massimo: int = 400_000) -> bool:
    """Un JSON fatto di milioni di pezzetti («[[],[],[]…») aperto pesa venti volte tanto; uno grande perche' ha dentro un testo o
    una foto no. Si contano i pezzi prima di aprirlo."""
    if 3 * sum(map(grezzo.count, (b",", b"[", b"{"))) < massimo:   # quasi sempre: questo conto e' sei volte piu' svelto
        return True
    return next(islice(_PEZZI_JSON.finditer(grezzo), massimo, None), None) is None


# ------------------------------------------------------------------ il filo coi PC

FILO_STRETTO = 64 * 1024         # finche' il PC non ha detto chi e': un codice, un nome, una versione
FILO_LARGO = 10 * 1024 * 1024    # un PC riconosciuto: il file piu' grande che manda e' di 6 MB (pc_strumenti.MAX_ANTEPRIMA)
FILO_APERTO = 12 * 1024 * 1024   # quanto puo' occupare lo stesso messaggio, aperto: con una faccina, un carattere ne occupa quattro
FILO_CONTATO = 256 * 1024        # da qui in su un messaggio si conta (DAI_PC)
SCONOSCIUTI = 200                # fili aperti che non hanno ancora detto chi sono: in tutto...
SCONOSCIUTI_PER_RETE = 12        # ...e dalla stessa rete
FILI_PER_PERSONA = 8
ATTESA_FILO = 120                # secondi perche' un messaggio grande arrivi tutto (Jack smette di aspettarlo prima)
SFOGO = 30 * 1024 * 1024         # byte che i PC di una persona possono mandare tutti insieme (contati aperti: compressi, pochi KB bastano)
AL_SECONDO = 2 * 1024 * 1024     # ...e dopo, col contagocce: Jack li apre mentre gli altri aspettano
TROPPO_DAL_PC = "Quello che ha mandato il PC è troppo grande, o sono troppe cose insieme: riprova tra un minuto."


class Esito(dict):
    """Quello che un PC ha risposto, quando e' grande: finche' qualcuno lo usa resta contato in DAI_PC."""
    __slots__ = ("__weakref__",)


def _peso(dato) -> int:
    """I byte che occupa, piu' o meno, un JSON aperto."""
    peso, da_pesare = 0, [dato]
    while da_pesare:
        v = da_pesare.pop()
        peso += sys.getsizeof(v)
        if isinstance(v, dict):
            da_pesare += v
            da_pesare += v.values()
        elif isinstance(v, list):
            da_pesare += v
    return peso


class Filo:
    """Il filo con un PC (/ws/pc). La libreria del server di suo accetta messaggi da 16 MB, ne mette in fila 32 prima che Jack li
    legga, e di ognuno tiene piu' copie. Qui il filo comincia stretto, e si allarga quando il PC ha detto chi e'; ogni messaggio si
    legge quando Jack e' pronto e si apre appena e' arrivato, quelli grandi nel conto di tutti (DAI_PC). Alla libreria ne torna uno vuoto.
    Va creato prima di ws.accept(). receive: quello del server (scope["jack_filo"], vedi main._LimiteCorpo)."""

    _nuovi: Counter = Counter()
    _di: Counter = Counter()
    _smaltiti: dict[str, float] = {}   # quando ognuno avra' finito di smaltire, col contagocce, quello che ha mandato

    def __init__(self, receive, rete: str = ""):
        self.rete, self.chi, self.massimo, self._dentro, self._fuori = rete, "", FILO_STRETTO, False, False
        self._pronto, self._aperto, self._letti, self._contati = asyncio.Event(), None, 0, 0
        self._server = getattr(receive, "__self__", None)
        if not all(hasattr(self._server, nome) for nome in ("max_size", "max_queue", "read_data_frame", "reader")):
            self._server = None   # nelle prove, o con un'altra libreria: resta il controllo in apri()
            return
        self._pezzo, self._byte = self._server.read_data_frame, self._server.reader.readexactly
        self._server.read_data_frame, self._server.reader.readexactly = self._messaggio, self._leggi_byte
        self._server.max_size, self._server.max_queue = FILO_STRETTO, 1

    async def _messaggio(self, max_size):
        """Per la libreria e' read_data_frame. Legge un messaggio intero, anche spezzato, e lo apre: lo prende prossimo()."""
        await self._pronto.wait()
        self._pronto.clear()
        if (troppo := self._smaltiti.get(self.chi, 0) - time.monotonic() - SFOGO / AL_SECONDO) > 0:
            await asyncio.sleep(troppo)
        parti, self._letti = [], 0
        while True:
            pezzo = await self._pezzo(self.massimo - self._letti)
            if pezzo is None:
                return None   # ha salutato
            if pezzo.opcode != (0 if parti else 1):
                raise EOFError("solo testo")
            parti.append(pezzo.data)
            self._letti += len(pezzo.data)
            if pezzo.fin:
                break
            await self._conta(self._letti)
        if self.chi:
            self._smaltiti[self.chi] = max(self._smaltiti.get(self.chi, 0), time.monotonic()) + self._letti / AL_SECONDO
        try:
            self._aperto = self.apri(b"".join(parti))
        except (ValueError, RecursionError, MemoryError):
            self._aperto = None
        self._molla()
        return pezzo._replace(opcode=type(pezzo.opcode)(1), data=b"")

    async def _leggi_byte(self, quanti: int) -> bytes:
        if quanti <= FILO_STRETTO:
            return await self._byte(quanti)
        await self._conta(self._letti + quanti)
        async with asyncio.timeout(ATTESA_FILO):
            return await self._byte(quanti)

    async def _conta(self, peso: int) -> None:
        """Il messaggio che sta arrivando occupa `peso` byte: aspetta che ci sia posto."""
        fine = time.monotonic() + ATTESA_FILO / 2
        while self._fuori or peso > max(FILO_CONTATO, self._contati):
            if self._fuori or time.monotonic() > fine:
                raise EOFError("filo chiuso, o troppi messaggi grandi insieme")
            if self._letti:   # e' spezzato: il posto si prende tutto insieme, o tanti messaggi a meta' si aspetterebbero tra loro
                peso = FILO_LARGO
            if DAI_PC.aggiungi(peso - self._contati, self.chi):
                self._contati = peso
            else:
                await asyncio.sleep(0.05)

    def _molla(self) -> None:
        if self._contati:
            DAI_PC.togli(self._contati, self.chi)
            self._contati = 0

    def apri(self, grezzo: bytes):
        """Il messaggio aperto. ValueError se non e' JSON, o se pesa troppo."""
        if len(grezzo) > self.massimo or len(grezzo) > FILO_STRETTO and not json_leggero(grezzo, 200_000):
            raise ValueError("messaggio troppo grande")
        dati = json.loads(grezzo.decode())
        if len(grezzo) <= FILO_CONTATO:
            return dati
        if not isinstance(dati, dict) or not isinstance(dati.get("esito"), dict):
            raise ValueError("solo la risposta a una richiesta puo' essere grande")
        self._molla()   # da qui conta quanto occupa aperto
        peso = _peso(dati)
        if peso > FILO_APERTO or not DAI_PC.aggiungi(peso, self.chi):
            return {"tipo": dati.get("tipo"), "id": dati.get("id"), "esito": {"ok": False, "errore": TROPPO_DAL_PC}}
        dati["esito"] = Esito(dati["esito"])
        weakref.finalize(dati["esito"], DAI_PC.togli, peso, self.chi)
        return dati

    async def prossimo(self, ws):
        """Il messaggio dopo, aperto. ValueError se non e' JSON, o se pesa troppo."""
        self._pronto.set()
        testo = await ws.receive_text()
        dati, self._aperto = (self._aperto if self._server else self.apri(testo.encode("utf-8", "replace"))), None
        if dati is None:
            raise ValueError("messaggio che non si legge")
        return dati

    def entra(self) -> bool:
        """Falso se ci sono gia' troppi fili di sconosciuti: il PC riprova da solo dopo qualche secondo."""
        if self._nuovi.total() >= SCONOSCIUTI or self._nuovi[self.rete] >= SCONOSCIUTI_PER_RETE:
            return False
        self._nuovi[self.rete] += 1
        self._dentro = True
        return True

    def conosciuto(self, chi: str, largo: bool = True) -> bool:
        """Il PC e' di questa persona. Falso se ha gia' troppi fili aperti."""
        self._esce_dai_nuovi()
        if self._di[chi] >= FILI_PER_PERSONA:
            return False
        self._di[chi] += 1
        self.chi = chi
        if largo:
            self.massimo = FILO_LARGO
        for altro in [k for k, quando in self._smaltiti.items() if quando < time.monotonic()]:
            del self._smaltiti[altro]
        return True

    def esce(self) -> None:
        self._esce_dai_nuovi()
        self._molla()
        if self.chi:
            _togli_uno(self._di, self.chi)
            self.chi = ""
        self._fuori, self._aperto, self.massimo = True, None, FILO_STRETTO
        if self._server:   # per salutare, la libreria legge da sola
            self._server.read_data_frame, self._server.reader.readexactly = self._pezzo, self._byte
            self._pronto.set()

    def _esce_dai_nuovi(self) -> None:
        if self._dentro:
            _togli_uno(self._nuovi, self.rete)
            self._dentro = False


def _togli_uno(conto: Counter, nome: str) -> None:
    conto[nome] -= 1
    if conto[nome] <= 0:
        del conto[nome]


# ------------------------------------------------------------------ file caricati

TROPPI_FILE = "Stanno arrivando troppi file insieme: riprova tra un minuto."


class Carico(list):
    """I file di una richiesta. Il loro peso si toglie dal conto con libera(), o da solo quando nessuno li usa piu'."""
    __slots__ = ("__weakref__", "_posa")

    def libera(self) -> None:
        self.clear()
        self._posa()


def carico(peso: int, chi: str = "", conto: Conto = IN_MEMORIA, passa: bool = False) -> Carico | None:
    """Il posto per i file di una richiesta (una lista vuota da riempire), o None se in memoria ce ne sono gia' troppi."""
    if not conto.aggiungi(peso, chi, passa):
        return None
    c = Carico()
    c._posa = weakref.finalize(c, conto.togli, peso, chi)
    return c


def carico_chat(messaggi: list[dict], chi: str) -> Carico:
    """Il posto per i messaggi di una chat, che restano in memoria finche' Jack non ha risposto: da tenere fino ad allora. Quasi tutte
    pesano poco, e non si contano nemmeno."""
    testi = [m["content"] for m in messaggi if isinstance(m.get("content"), str)]
    if sum(map(len, testi)) > MASSIMO_CHAT:
        raise TroppoGrande("Questa chat è diventata lunghissima: continua in una chat nuova.")
    peso = sum(map(sys.getsizeof, testi))   # con una faccina, ogni carattere ne occupa quattro
    posto_suo = carico(peso if peso > 2**20 else 0, chi, DI_CHAT)
    if posto_suo is None:
        raise TroppoGrande("Stai facendo troppe cose insieme: riprova tra un minuto.")
    return posto_suo


class SulDisco:
    """Un file di passaggio, che si scrive una volta e si rilegge a pezzi: oltre un MB sta sul disco del server, non in memoria. Quando
    nessuno lo usa piu' sparisce da solo. TroppoGrande se ce ne sono gia' troppi."""

    def __init__(self, chi: str = ""):
        if DAL_DISCO.pieno(chi):
            raise TroppoGrande("non si apre adesso: ci sono troppi file aperti insieme. Riprova tra un minuto.")
        self.chi, self.file, self._scritti, self._chiave = chi, tempfile.SpooledTemporaryFile(max_size=2**20), [0], threading.Lock()
        weakref.finalize(self, self._sparito, self.file, chi, self._scritti)

    @staticmethod
    def _sparito(file, chi: str, scritti: list[int]) -> None:
        file.close()
        DAL_DISCO.togli(scritti[0], chi)

    @property
    def peso(self) -> int:
        return self._scritti[0]

    def write(self, dati: bytes) -> int:
        DAL_DISCO.somma(len(dati), self.chi)
        self._scritti[0] += len(dati)
        return self.file.write(dati)

    def pezzi(self, da: int = 0, fino: int | None = None, passo: int = 256 * 1024):
        """I byte da `da` a `fino` (escluso). Lo possono leggere in tanti insieme."""
        fino = self.peso if fino is None else fino
        while da < fino:
            with self._chiave:
                self.file.seek(da)
                dati = self.file.read(min(passo, fino - da))
            if not dati:
                return
            da += len(dati)
            yield dati


# ------------------------------------------------------------------ lo spazio nel database

CHI: contextvars.ContextVar[str] = contextvars.ContextVar("jack_chi", default="")   # di chi e' la richiesta (main._InFila)
PICCOLO = 64 * 1024   # un messaggio, una preferenza: passano ancora per un po'
POCO = 5 * 2**20      # chi ha messo meno di cosi' non si ferma quando e' finito lo spazio di tutti


class Crescita:
    """Quanti byte in un giorno, o in un minuto, per ognuno e per tutti: quelli che arrivano nel database, quelli che escono da Jack.
    Finito il suo, uno aspetta; finito quello di tutti, aspetta chi ne ha usato piu' di `poco`. Riparte da zero col giorno (o col
    minuto) nuovo, e quando Jack riparte."""

    NOMI = 20_000   # chi non e' entrato conta per la sua rete, e di reti ce ne sono a miliardi: oltre, si tengono quelli che pesano

    def __init__(self, ogni: str, a_testa: float, di_tutti: float, perche: str = "", poco: float = POCO):
        self.ogni, self.a_testa, self.di_tutti, self.perche, self.poco = ogni, a_testa, di_tutti, perche, poco
        self._quando, self._tutti, self.di = "", 0, Counter()

    def tutti(self) -> int:
        adesso = time.strftime(self.ogni)
        if adesso != self._quando:
            self._quando, self._tutti = adesso, 0
            self.di.clear()
        return self._tutti

    def somma(self, peso: int, chi: str, davvero: int | None = None) -> None:
        """davvero: quanto occupa, se `peso` e' solo quanto conta per quella persona."""
        with _POSTO:
            self._tutti = self.tutti() + (peso if davvero is None else davvero)
            self.di[chi] += peso
            if len(self.di) > self.NOMI:
                self.di = Counter(dict(self.di.most_common(self.NOMI // 4)))

    def pieno(self, chi: str, peso: int = 0) -> bool:
        """`chi` non puo' mettere altri `peso` byte, se non e' chi gestisce Jack (lo guarda basta)."""
        with _POSTO:
            tutti, suoi = self.tutti() + peso, self.di[chi] + peso
        return suoi > self.a_testa * (1 if peso > PICCOLO else 1.25) or tutti > self.di_tutti and suoi > self.poco

    def basta(self, chi: str, peso: int = 0) -> bool:
        """`chi` non puo' mettere altri `peso` byte. Puo' leggere il database: in un thread."""
        from . import piani
        return self.pieno(chi, peso) and (chi.startswith("rete:") or not piani._senza_limiti(chi))


# Quello che resta nel database: quello gratuito tiene 500 MB in tutto, e quando e' pieno non salva piu' niente per nessuno. Un file ci
# occupa un terzo in piu' del suo peso.
NEL_DATABASE = Crescita("%Y-%m-%d", 120 * 2**20, 240 * 2**20,
                        "Per oggi Jack ha già conservato tutto quello che poteva di quello che gli hai mandato: riprova domani.")
# Quello che si riscrive: una riga cambiata resta per circa un minuto anche com'era prima, finche' il database non fa pulizia.
RISCRITTO = Crescita("%Y-%m-%d %H:%M", 100 * 2**20, 200 * 2**20,
                     "Stai cambiando troppe cose tutte insieme: aspetta un minuto e riprova.")


def riscritto(peso: int) -> None:
    """Lo chiamano gli archivi, a ogni scrittura: conta per la persona che l'ha chiesta. I lavori del server non contano."""
    if chi := CHI.get():
        RISCRITTO.somma(peso, chi)


# ------------------------------------------------------------------ il traffico

# Quello che esce da Jack verso chiunque (le persone, il database, le AI) e quello che si legge dal database: nei piani gratuiti sono
# contati al mese, e sono di tutti. A ognuno ne va una parte al giorno, e la sentinella avvisa quando se ne usano tanti.
AL_GIORNO = config.TRAFFICO_MESE_GB * 2**30 / 30
_TROPPO = "Per oggi Jack ti ha già mandato tutto quello che poteva: riprova domani."
IN_GIRO = Crescita("%Y-%m-%d", AL_GIORNO * 2.4, AL_GIORNO * 6, _TROPPO, poco=AL_GIORNO / 8)   # 400 MB, un giga, 20 MB
RILETTO = Crescita("%Y-%m-%d", AL_GIORNO * 2.4, AL_GIORNO * 6, _TROPPO, poco=AL_GIORNO / 8)
# Gli installatori passano da qui solo per far vedere la percentuale: finiti questi (tre al giorno), la pagina li prende da dove sono.
INSTALLATORI = Crescita("%Y-%m-%d", AL_GIORNO * 0.4, AL_GIORNO * 0.6)
# Lo schermo del PC dal vivo sul telefono (rotte_schermo.py): 40 MB a testa, 70 in tutto. Di solito e' piu' di un'ora.
SCHERMI = Crescita("%Y-%m-%d", AL_GIORNO * 0.25, AL_GIORNO * 0.4, poco=AL_GIORNO / 40)
TESTATE = 300   # byte: quanto pesa una richiesta, o una risposta, anche vuota
_database = [""]   # il suo indirizzo
_di_httpx: list = []   # le sue funzioni, com'erano


class _DalDatabase(httpx.SyncByteStream):
    """Una risposta del database, che si pesa mentre arriva."""

    def __init__(self, vera, chi: str):
        self._vera, self._chi, self._peso = vera, chi, TESTATE

    def __iter__(self):
        for pezzo in self._vera:
            self._peso += len(pezzo)
            yield pezzo

    def close(self) -> None:
        peso, self._peso = self._peso, 0
        RILETTO.somma(peso, self._chi)
        self._vera.close()


def _parte(richiesta: httpx.Request) -> None:
    lunga = richiesta.headers.get("content-length", "")
    IN_GIRO.somma(TESTATE + (int(lunga) if lunga.isdigit() else 0), CHI.get())


def conta_il_traffico(database: str = "") -> None:
    """Da qui in poi ogni richiesta che Jack manda ad altri conta per chi l'ha fatta partire, e conta anche quello che si legge dal
    database. Dentro httpx, dove passano tutte: un servizio aggiunto domani e' gia' contato."""
    _database[0] = httpx.URL(database).host if database else ""
    if _di_httpx:
        return
    _di_httpx.extend([httpx.HTTPTransport.handle_request, httpx.AsyncHTTPTransport.handle_async_request])

    def manda(self, richiesta):
        _parte(richiesta)
        risposta = _di_httpx[0](self, richiesta)
        if richiesta.url.host == _database[0]:
            risposta.stream = _DalDatabase(risposta.stream, CHI.get())
        return risposta

    async def manda_async(self, richiesta):
        _parte(richiesta)
        return await _di_httpx[1](self, richiesta)

    httpx.HTTPTransport.handle_request, httpx.AsyncHTTPTransport.handle_async_request = manda, manda_async


# ------------------------------------------------------------------ richieste insieme

class TroppeInsieme(Exception):
    pass


class Turni:
    """Quante richieste di una persona Jack fa nello stesso momento. Le altre sue aspettano in fila: chi ne manda mille insieme
    rallenta solo se stesso."""

    def __init__(self, insieme: int, in_fila: int = 200):
        self.insieme, self.in_fila, self._di = insieme, in_fila, {}

    async def entra(self, chi: str):
        """Aspetta il turno e ritorna la funzione che lo lascia (chiamarla due volte non fa danni). TroppeInsieme se la sua fila e'
        gia' lunghissima."""
        chiave = id(asyncio.get_running_loop()), chi   # nelle prove i cicli sono piu' d'uno
        voce = self._di.setdefault(chiave, [asyncio.Semaphore(self.insieme), 0])   # i posti, e quante sono tra dentro e in fila
        if voce[1] >= self.insieme + self.in_fila:
            raise TroppeInsieme()
        voce[1] += 1

        def via() -> None:
            voce[1] -= 1
            if not voce[1]:
                self._di.pop(chiave, None)
        try:
            await voce[0].acquire()
        except BaseException:   # se n'e' andato mentre era in fila
            via()
            raise
        dentro = [True]

        def lascia() -> None:
            if dentro:
                dentro.clear()
                voce[0].release()
                via()
        return lascia


RICHIESTE = Turni(24)           # tutte quelle di una persona. Un browser ne fa una decina insieme, aprendo Jack
PAGINE = Turni(4, 100)          # le pagine da aprire, che le prepara il processore: tante insieme lo tolgono a tutto il resto
FILE_DELL_APP = Turni(100, 1000)  # pagine e programmi di Jack. Contano per la rete: dietro una sola ci puo' stare una scuola
DEI_SERVIZI = Turni(60, 100)    # Amazon e Stripe, che chiamano dalla stessa rete per tante persone
DI_SCONOSCIUTI = 1500           # richieste aperte da tutti quelli che non sono entrati, di qualunque rete
DI_FILE = Turni(6)              # foto, video e documenti da preparare
DI_TESTI = Turni(4)             # chat intere, ricerche. Quattro: tante quante le chat affiancate
TUTTI_I_TESTI = Turni(12, 1000)  # gli stessi, di tutti insieme: mentre si apre, una chat enorme occupa decine di MB
DI_ELENCHI = Turni(4)           # l'elenco delle chat, le schede e le fatture del Team: si leggono tutte ogni volta
DI_COPIE = Turni(1)             # un file con dentro tutto: ci vogliono anche dei minuti, e intanto le chat si aprono lo stesso
TUTTE_LE_COPIE = Turni(2)


@contextlib.asynccontextmanager
async def turno_di_testo(chi: str):
    """Per leggere una chat intera."""
    lascia = await DI_TESTI.entra(chi)
    try:
        lascia_tutti = await TUTTI_I_TESTI.entra("")
        try:
            yield
        finally:
            lascia_tutti()
    finally:
        lascia()


# ------------------------------------------------------------------ la cintura

MARGINE = 40 * 2**20         # byte che restano sempre liberi sotto il massimo del server
SPAZIO_LARGO = 160 * 2**20   # finche' ce n'e' di piu' si contano anche i thread nuovi: ognuno prenota 8 MB, quasi tutti mai usati
SENZA_FIATO = 90             # secondi con la memoria finita: non torna piu', si riparte puliti
_CONTENITORE = (   # dove Linux scrive il massimo di un contenitore, quanta ne usa, e quanta e' solo copia di file (si butta da sola)
    ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory.current", "/sys/fs/cgroup/memory.stat", ("inactive_file", "active_file")),
    ("/sys/fs/cgroup/memory/memory.limit_in_bytes", "/sys/fs/cgroup/memory/memory.usage_in_bytes", "/sys/fs/cgroup/memory/memory.stat",
     ("total_inactive_file", "total_active_file")))


def _leggi(percorso: str) -> str:
    with open(percorso, encoding="ascii") as f:
        return f.read()


class Cintura(threading.Thread):
    """L'ultima difesa della memoria, sui server Linux che ne hanno un massimo (Render: 512 MB). Se Jack lo supera il sistema lo
    spegne, e cade per tutti. Qui, dieci volte al secondo, si dice al sistema quanta ne puo' ancora prendere: chi ne chiede di piu'
    riceve un MemoryError, cioe' non riesce quella richiesta e basta. Se la memoria resta finita per un minuto e mezzo Jack si
    riavvia da solo, in ordine. Se qualcosa non torna (un server che conta la memoria in un altro modo) si slaccia da sola."""

    OGNI = 0.1

    def __init__(self, massimo: int, usata):
        super().__init__(name="cintura", daemon=True)
        self.massimo, self.usata, self.libera, self.allacciata = massimo, usata, massimo, False
        self._basta = threading.Event()

    def stringi(self) -> None:
        """Quanta memoria si puo' ancora chiedere, da adesso."""
        import resource
        self.libera = self.massimo - MARGINE - self.usata()
        presa = int(_leggi("/proc/self/statm").split()[5]) * resource.getpagesize()
        resource.setrlimit(resource.RLIMIT_DATA, (presa + max(0, self.libera) * (2 if self.libera > SPAZIO_LARGO else 1),
                                                  resource.getrlimit(resource.RLIMIT_DATA)[1]))

    def fili(self) -> None:
        """Quando tante richieste arrivano nello stesso istante, i thread nuovi prenotano in un decimo di secondo tutto quello che la
        cintura aveva lasciato, e gli ultimi non partono. Si rifanno i conti e si riprova: se la memoria manca davvero, no."""
        parte = threading.Thread.start

        def start(thread) -> None:
            try:
                parte(thread)
            except RuntimeError:
                if not self.allacciata:
                    raise
                self.stringi()
                parte(thread)
        threading.Thread.start = start

    def run(self) -> None:
        import resource
        duro = resource.getrlimit(resource.RLIMIT_DATA)[1]
        slaccia = lambda: resource.setrlimit(resource.RLIMIT_DATA, (duro, duro))  # noqa: E731
        finita_da, pulita, giro = 0.0, 0.0, 0
        while not self._basta.wait(self.OGNI):
            try:
                self.stringi()
                self.allacciata = True
                giro += 1
                if giro % 50 == 1 and self.libera > SPAZIO_LARGO:   # con tanta memoria libera un pezzo piccolo si deve poter prendere
                    bytearray(8 * 2**20)
            except MemoryError:
                if self.libera > SPAZIO_LARGO:
                    slaccia()
                    self.allacciata = False
                    print("[memoria] cintura slacciata: qui la memoria si conta in un altro modo", file=sys.stderr)
                    return
                continue
            except (OSError, ValueError, IndexError) as exc:
                slaccia()
                self.allacciata = False
                print(f"[memoria] cintura slacciata: {exc!r}", file=sys.stderr)
                return
            adesso = time.monotonic()
            if self.libera > 24 * 2**20:
                finita_da = 0.0
                continue
            finita_da = finita_da or adesso
            if adesso - pulita > 5:   # quella che nessuno usa piu', e quella che Python ha gia' lasciato, torna al sistema
                pulita = adesso
                with contextlib.suppress(Exception):
                    _ripulisci()
                    ctypes.CDLL(None).malloc_trim(0)
            if self.libera < 4 * 2**20 and adesso - finita_da > SENZA_FIATO:
                print("[memoria] finita da troppo tempo: mi riavvio", file=sys.stderr)
                slaccia()
                os.kill(os.getpid(), signal.SIGTERM)
                time.sleep(25)
                os._exit(1)
        slaccia()

    def togli(self) -> None:
        self._basta.set()


def _massimo_del_server():
    """(byte che il server puo' usare, funzione che dice quanti ne usa), o None se un massimo non c'e'."""
    def di_jack() -> int:
        return int(_leggi("/proc/self/statm").split()[1]) * os.sysconf("SC_PAGE_SIZE")
    scelto = os.environ.get("JACK_MEMORIA_MB", "").strip()   # deciso a mano (0: niente cintura)
    if scelto.isdigit():
        return (int(scelto) * 2**20, di_jack) if int(scelto) else None
    for massimo, usata, conti, copie in _CONTENITORE:
        try:
            quanto = int(_leggi(massimo))
            if quanto > 8 * 2**30:   # tanta: non e' un server piccolo
                return None

            def del_contenitore(usata=usata, conti=conti, copie=copie) -> int:
                di_file = sum(int(riga.split()[1]) for riga in _leggi(conti).splitlines() if riga.split()[0] in copie)
                return int(_leggi(usata)) - di_file
            del_contenitore()
            return quanto, del_contenitore
        except (OSError, ValueError, IndexError):
            continue
    return (512 * 2**20, di_jack) if os.environ.get("RENDER") else None


def allaccia() -> Cintura | None:
    """All'avvio del server. Su Windows, sul Mac e dove un massimo non c'e' non fa niente."""
    if not sys.platform.startswith("linux"):
        return None
    with contextlib.suppress(Exception):   # i pezzi grandi tornano subito al sistema, e la memoria non si sparpaglia tra i thread
        libreria = ctypes.CDLL(None)
        libreria.mallopt(-8, 2)            # M_ARENA_MAX
        libreria.mallopt(-3, 512 * 1024)   # M_MMAP_THRESHOLD
    with contextlib.suppress(Exception):   # quanti file e collegamenti insieme: tutti quelli che il sistema permette
        import resource
        ora, tanti = resource.getrlimit(resource.RLIMIT_NOFILE)
        if 0 <= ora < 65_536:
            resource.setrlimit(resource.RLIMIT_NOFILE, (65_536 if tanti == resource.RLIM_INFINITY else min(65_536, tanti), tanti))
    try:
        trovato = _massimo_del_server()
    except (OSError, ValueError, IndexError):
        trovato = None
    if not trovato:
        return None
    cintura = Cintura(*trovato)
    cintura.fili()
    cintura.start()
    print(f"[memoria] cintura allacciata: {trovato[0] // 2**20} MB", file=sys.stderr)
    return cintura
