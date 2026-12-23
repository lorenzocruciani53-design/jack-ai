"""Gli argini: quanto pesa davvero quello che arriva da fuori, guardato PRIMA di aprirlo.

Jack ha un processo solo e 512 MB di memoria, per tutti. Una foto, un documento o una pagina web possono essere piccoli da
spedire e diventare enormi una volta aperti: qui si guarda la misura vera prima, e i lavori pesanti si fanno in fila.
- foto: apri_foto e misure_foto (chat, logo e schede del Team, foto da modificare);
- documenti: ufficio.py legge Word, Excel e PowerPoint un pezzo alla volta; i PDF hanno i loro limiti in attachments.py;
- risposte dei siti e dei servizi collegati: agganci, per i client httpx;
- testi: MASSIMO_MESSAGGIO, sfoltisci per le file interminabili di righe vuote, json_leggero;
- file caricati: carico e SU_DISCO, per non averne troppi tutti insieme.
I limiti sono larghi per chi usa Jack davvero (una foto da 108 megapixel, una scansione A4 a 600 punti, un libro in Word).
Si provano con tests/test_argini.py."""
from __future__ import annotations

import asyncio
import contextlib
import contextvars
import io
import json
import math
import re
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

# Per tutto Jack, anche per le librerie che aprono foto da sole (quella dei PDF): oltre il doppio di questi punti Pillow si
# rifiuta. Le foto dei telefoni piu' grandi passano da apri_foto, che ha i suoi conti.
Image.MAX_IMAGE_PIXELS = 20_000_000
warnings.filterwarnings("ignore", category=Image.DecompressionBombWarning)  # fino al doppio si apre: niente avvisi nel registro


class TroppoGrande(ValueError):
    """Il messaggio va dopo il nome della cosa: «foto.png» è troppo grande da aprire…"""


# ------------------------------------------------------------------ un posto per ogni lavoro pesante

MEMORIA = 200_000_000  # byte che i file aperti nello stesso momento possono occupare, di tutte le persone insieme
_occupata = 0
_POSTO = threading.Condition()
# Lavori che tengono occupato il processore: pochi alla volta, e in fila qui. Se aspettassero nei thread di tutti
# (web_comune.THREAD_ATTESE) basterebbero cento foto enormi per lasciare fuori le letture del database.
_CORSIE = {nome: ThreadPoolExecutor(max_workers=quanti, thread_name_prefix=nome)
           for nome, quanti in (("foto", 3), ("documenti", 2), ("filmati", 6))}


@contextlib.contextmanager
def posto(pesa: float, attesa: float = 60):
    """Aspetta che ci sia memoria per un lavoro che ne usa `pesa` byte. Quelli piccoli passano accanto a uno grande; due grandi
    insieme no."""
    global _occupata
    with _POSTO:
        if not _POSTO.wait_for(lambda: not _occupata or _occupata + pesa <= MEMORIA, attesa):
            raise TroppoGrande("non si apre adesso: sto già leggendo altri file molto grandi. Riprova tra un minuto.")
        _occupata += pesa
    try:
        yield
    finally:
        with _POSTO:
            _occupata -= pesa
            _POSTO.notify_all()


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


def _troppi_punti(larga: int, alta: int) -> TroppoGrande:
    return TroppoGrande(f"è troppo grande da aprire ({round(larga * alta / 1e6)} megapixel): mandala più piccola, o in formato JPG.")


def _apri_senza_leggere(dati: bytes) -> Image.Image:
    """La foto ancora da leggere: si sanno solo le misure. Un jpeg non ha il limite di tutti (si apre gia' ridotto)."""
    if dati[:3] == b"\xff\xd8\xff":
        return JpegImagePlugin.JpegImageFile(io.BytesIO(dati))
    larga, alta = _misura_webp(dati)
    if larga * alta * _A_PUNTO_FORMATO["WEBP"] > MEMORIA_FOTO:
        raise _troppi_punti(larga, alta)
    Image.init()
    try:
        img = Image.open(io.BytesIO(dati), formats=[f for f in _FORMATI if f in Image.OPEN])
    except Image.DecompressionBombError as exc:
        raise TroppoGrande("è troppo grande da aprire: mandala più piccola, o in formato JPG.") from exc
    if img.format == "TIFF":  # le mattonelle di un tiff possono essere molto piu' grandi della foto
        larga, alta = (int(img.tag_v2.get(t) or 0) for t in (322, 323))
        if larga * alta > max(4_000_000, img.width * img.height * 2):
            raise _troppi_punti(larga, alta)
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
        raise _troppi_punti(larga, alta)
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


class _Misurata(httpx.AsyncByteStream):
    """Il corpo di una risposta, aperto a pezzi piccoli: ci si ferma al massimo, non dopo averlo gia' in memoria."""

    def __init__(self, flusso, compressa: bool, massimo: int, secondi: float):
        self.flusso, self.massimo, self.secondi = flusso, massimo, secondi
        self.apre = zlib.decompressobj(47) if compressa else None  # 47: gzip o zlib, lo capisce da solo
        self.prima = True

    def _pezzi(self, dati: bytes):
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

    async def __aiter__(self):
        letti, fine = 0, time.monotonic() + self.secondi
        async for dati in self.flusso:
            for pezzo in (self._pezzi(dati) if self.apre else (dati,)):
                letti += len(pezzo)
                if letti > self.massimo:
                    raise RispostaTroppoGrande("La risposta e' troppo grande.")
                yield pezzo
            if time.monotonic() > fine:
                raise httpx.ReadTimeout("La risposta non finisce mai.")

    async def aclose(self) -> None:
        await self.flusso.aclose()


INTESTAZIONI = {"Accept-Encoding": "gzip, deflate"}  # i soli modi di comprimere che _Misurata sa aprire a pezzi


def agganci(massimo: int, secondi: float = 60) -> dict:
    """Per httpx.AsyncClient(event_hooks=..., headers=INTESTAZIONI): nessuna risposta, una volta aperta, supera `massimo` byte (o
    quelli chiesti da una singola richiesta, extensions={"massimo": ...}) ne' dura piu' di `secondi`. Quelle compresse piu'
    volte non si leggono. Chi va oltre solleva un httpx.HTTPError, come un sito che non risponde."""
    async def misura(r: httpx.Response) -> None:
        come = [c.strip().lower() for c in r.headers.get("content-encoding", "").split(",")]
        come = [c for c in come if c and c != "identity"]
        if len(come) > 1 or come and come[0] not in ("gzip", "x-gzip", "deflate"):
            raise httpx.DecodingError("Risposta compressa in un modo che non leggo.")
        if r.is_stream_consumed:  # gia' letta (le risposte finte delle prove)
            return
        r.stream = _Misurata(r.stream, bool(come), r.request.extensions.get("massimo", massimo), secondi)
        if come:
            del r.headers["content-encoding"]  # la apre _Misurata
    return {"response": [misura]}


# ------------------------------------------------------------------ testi

MASSIMO_MESSAGGIO = 200_000  # caratteri: un centinaio di pagine scritte nella casella. Oltre, si allega il file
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
    return next(islice(_PEZZI_JSON.finditer(grezzo), massimo, None), None) is None


# ------------------------------------------------------------------ il filo coi PC

FILO_STRETTO = 64 * 1024         # finche' il PC non ha detto chi e': un codice, un nome, una versione
FILO_LARGO = 10 * 1024 * 1024    # un PC riconosciuto: il file piu' grande che manda e' di 6 MB (pc_strumenti.MAX_ANTEPRIMA)
SCONOSCIUTI = 200                # fili aperti che non hanno ancora detto chi sono: in tutto...
SCONOSCIUTI_PER_RETE = 12        # ...e dalla stessa rete
FILI_PER_PERSONA = 8


class Filo:
    """Il filo con un PC (/ws/pc). Quanto pesa un messaggio lo decide la libreria del server, che di suo ne accetta da 16 MB e ne
    mette in fila 32 prima che Jack li legga. Qui comincia stretto, con un messaggio solo, e si allarga quando il PC ha detto chi e'.
    Va creato prima di ws.accept(). receive: quello del server (scope["jack_filo"], vedi main._LimiteCorpo)."""

    _nuovi: Counter = Counter()
    _di: Counter = Counter()

    def __init__(self, receive, rete: str = ""):
        self.rete, self.chi, self.massimo, self._dentro = rete, "", FILO_STRETTO, False
        self._avanti = asyncio.Event()
        self._letti = 0
        self._server = getattr(receive, "__self__", None)
        if not all(hasattr(self._server, nome) for nome in ("max_size", "max_queue", "read_message")):
            self._server = None   # nelle prove, o con un'altra libreria: resta il controllo in leggi()
            return
        messaggio_dopo = self._server.read_message

        async def con_calma():
            # Il massimo vale da quando la libreria si mette in attesa del messaggio dopo: dopo il primo aspetta che si sappia chi e'.
            if self._letti:
                await self._avanti.wait()
            self._letti += 1
            return await messaggio_dopo()
        self._server.read_message = con_calma
        self._server.max_size, self._server.max_queue = FILO_STRETTO, 1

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
            if self._server:
                self._server.max_size = FILO_LARGO
        self._avanti.set()
        return True

    def leggi(self, testo: str):
        """Il messaggio aperto. ValueError se non e' JSON, o se pesa troppo."""
        if len(testo) > self.massimo or len(testo) > FILO_STRETTO and not json_leggero(testo.encode("utf-8", "replace")):
            raise ValueError("messaggio troppo grande")
        return json.loads(testo)

    def esce(self) -> None:
        self._esce_dai_nuovi()
        if self.chi:
            _togli_uno(self._di, self.chi)
            self.chi = ""
        self._avanti.set()   # per salutare, la libreria deve poter leggere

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


class Conto:
    """Quanti byte di file ci sono adesso, di tutti e di ognuno. Oltre il massimo si dice di no; e una persona che ne ha gia' non
    arriva mai a occuparne piu' di meta'."""

    def __init__(self, massimo: int):
        self.massimo, self.usati, self.di = massimo, 0, Counter()
        self._chiave = threading.Lock()

    def aggiungi(self, peso: int, chi: str = "") -> bool:
        with self._chiave:
            suoi = self.di[chi] if chi else 0
            if self.usati + peso > self.massimo or suoi and suoi + peso > self.massimo // 2:
                return False
            self.usati += peso
            self.di[chi] += peso
            return True

    def togli(self, peso: int, chi: str = "") -> None:
        with self._chiave:
            self.usati -= peso
            self.di[chi] -= peso
            if self.di[chi] <= 0:
                del self.di[chi]


IN_MEMORIA = Conto(110 * 1024 * 1024)  # meta' (55 MB) a testa: un po' piu' del file piu' grande che si manda cosi' (50 MB, lo storico del Team)
SU_DISCO = Conto(400 * 1024 * 1024)  # i moduli con file, mentre arrivano (main._LimiteCorpo)


class Carico(list):
    """I file di una richiesta. Il loro peso si toglie dal conto con libera(), o da solo quando nessuno li usa piu'."""
    __slots__ = ("__weakref__", "_posa")

    def libera(self) -> None:
        self.clear()
        self._posa()


def carico(peso: int, chi: str = "") -> Carico | None:
    """Il posto per i file di una richiesta (una lista vuota da riempire), o None se in memoria ce ne sono gia' troppi."""
    if not IN_MEMORIA.aggiungi(peso, chi):
        return None
    c = Carico()
    c._posa = weakref.finalize(c, IN_MEMORIA.togli, peso, chi)
    return c
