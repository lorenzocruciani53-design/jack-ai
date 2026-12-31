"""Legge il contenuto di un link qualsiasi (pagina HTML o PDF) che l'utente
condivide in chat, così Jack può rispondere basandosi su quello che c'è
scritto davvero, non solo sull'indirizzo del link.

Protezione anti-SSRF: accetta solo http/https, risolve il nome host e
rifiuta indirizzi IP privati/interni (es. 127.0.0.1, 169.254.169.254,
10.x, 192.168.x) prima di ogni richiesta, incluse quelle di un redirect.
Sul server la connessione va poi proprio all'indirizzo controllato
(_SoloPubblici), come per le app collegate: un nome che al controllo porta
fuori e un attimo dopo dentro la rete interna ("DNS rebinding") non passa.

La risoluzione dei nomi e la lettura di pagine e PDF (che per una pagina
grande costano secondi) girano fuori dal giro principale: mentre Jack legge
un link, le risposte degli altri non si fermano.

Una pagina puo' essere preparata apposta per riempire la memoria: compressa
diventa grande mille volte tanto quando si apre (argini.agganci si ferma
prima), o ha milioni di pezzi. Per questo il testo si prende mentre passa
(_leggi), senza costruire la pagina in memoria, e ci si ferma quando basta.
"""
from __future__ import annotations

import asyncio
import functools
import ipaddress
import re
import socket
import ssl
import time
from html import unescape
from urllib.parse import urljoin, urlparse

import httpx

from . import argini, config, link_video

MAX_PAGINA_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_CHARS = 12000
MAX_REDIRECT = 5
MAX_SCHEDA_BYTES = 300_000  # la scheda oEmbed di un video: titolo e autore
SECONDI_TESTO = 8           # per prendere il testo di una pagina: oltre, resta quello che c'e'


class LetturaLinkError(Exception):
    pass


def _ip_consentito(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str.split("%")[0])
    if getattr(ip, "ipv4_mapped", None):  # ::ffff:127.0.0.1 e' 127.0.0.1
        ip = ip.ipv4_mapped
    return not (
        ip.is_private or ip.is_loopback or ip.is_link_local
        or ip.is_multicast or ip.is_reserved or ip.is_unspecified
        # "non globale" prende anche quello che i flag qui sopra non nominano, come 100.64.0.0/10 (CGNAT): un
        # indirizzo che non e' della rete pubblica non si raggiunge. getattr(..., True): se un giorno manca, non blocca di piu'.
        or not getattr(ip, "is_global", True)
    )


def _host_consentito(url: str) -> str:
    """Controlla che il link porti fuori (http/https, nessun indirizzo privato o interno) e ritorna l'indirizzo
    IP controllato: quello a cui collegarsi davvero."""
    pezzi = urlparse(url)
    if pezzi.scheme not in ("http", "https"):
        raise LetturaLinkError("posso leggere solo link http/https.")
    host = pezzi.hostname
    if not host:
        raise LetturaLinkError("link non valido.")
    try:
        indirizzi = socket.getaddrinfo(host, None)
    except socket.gaierror as exc:
        raise LetturaLinkError(f"non riesco a risolvere l'indirizzo del link: {exc}") from exc
    trovati = []
    for info in indirizzi:
        if not _ip_consentito(info[4][0]):
            raise LetturaLinkError("questo link punta a un indirizzo di rete privato/interno: non posso leggerlo.")
        trovati.append(info[4][0])
    if not trovati:
        raise LetturaLinkError("non riesco a risolvere l'indirizzo del link.")
    # Si preferisce IPv4: non tutti i server escono in IPv6, e con l'indirizzo fissato non c'e' un secondo tentativo.
    return next((ip for ip in trovati if ":" not in ip), trovati[0])


class _SoloPubblici(httpx.AsyncHTTPTransport):
    """Ogni richiesta (anche dopo un redirect) va all'indirizzo appena controllato, non a quello che il nome
    darebbe un attimo dopo: cosi' non si passa con un nome che al controllo porta fuori e poi dentro la rete
    interna (DNS rebinding). Il certificato e l'intestazione Host restano quelli del nome."""

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        scritto = request.url
        ip = await asyncio.to_thread(_host_consentito, str(scritto))
        if not ip or ip == scritto.host:
            return await super().handle_async_request(request)
        request.extensions = {**request.extensions, "sni_hostname": scritto.host}
        request.url = scritto.copy_with(host=ip)
        try:
            return await super().handle_async_request(request)
        finally:
            request.url = scritto  # chi legge la risposta vede l'indirizzo col nome, non quello col numero


@functools.lru_cache(maxsize=1)
def _certificati() -> ssl.SSLContext:
    """L'elenco dei certificati si carica una volta sola: rifarlo per ogni pagina fermava il server un quinto di secondo, e
    prima di una risposta se ne leggono fino a cinque insieme (22/12/2026)."""
    return httpx.create_ssl_context()


def _cliente(attesa: float, massimo: int = MAX_PAGINA_BYTES + 100_000) -> httpx.AsyncClient:
    """Sul server le richieste vanno solo all'indirizzo controllato; sul PC di casa resta il client di sempre,
    che passa anche dall'eventuale proxy del sistema (li' il controllo prima di ogni richiesta c'e' comunque)."""
    # Senza connessioni tenute aperte: ogni richiesta apre la sua, con il certificato controllato per quel nome.
    trasporto = _SoloPubblici(verify=_certificati(), limits=httpx.Limits(max_keepalive_connections=0)) if config.SERVER_PUBBLICO else None
    return httpx.AsyncClient(follow_redirects=False, timeout=attesa, transport=trasporto, verify=_certificati(),
                             headers=argini.INTESTAZIONI, event_hooks=argini.agganci(massimo, 45))


# Piattaforme con un endpoint oEmbed pubblico GIA' NOTO in anticipo (standard aperto, pensato
# per chi vuole incorporare il contenuto altrove): niente scraping del sito (che per TikTok è
# una SPA in JavaScript, illeggibile con un semplice download HTML) - solo titolo/autore/
# miniatura, dati che la piattaforma offre pubblicamente apposta per questo. NON è il video
# vero: Jack non scarica né analizza il contenuto video in sé da un link esterno, solo da un
# video che l'utente carica come allegato (vedi SYSTEM_PROMPT in ai_router.py).
_OEMBED = {
    "tiktok.com": "https://www.tiktok.com/oembed",
    "youtube.com": "https://www.youtube.com/oembed",
    "youtu.be": "https://www.youtube.com/oembed",
    "vimeo.com": "https://vimeo.com/api/oembed.json",
}


def _host_oembed(host: str) -> str | None:
    host = host.lower()
    for dominio, endpoint in _OEMBED.items():
        if host == dominio or host.endswith("." + dominio):
            return endpoint
    return None


_NOTA_OEMBED = (
    "(Nota: queste sono solo le informazioni pubbliche del video - titolo e autore - non "
    "il contenuto video vero e proprio: non posso guardare o analizzare i fotogrammi di un "
    "video da un link esterno come questo, solo di un video che l'utente carica come allegato.)"
)


async def _oembed_da_endpoint(url: str, endpoint: str, solo_video: bool = False) -> str | None:
    async with _cliente(15, MAX_SCHEDA_BYTES) as client:
        r = await client.get(endpoint, params={"url": url}, headers={"User-Agent": "Mozilla/5.0 (compatible; JackBot/1.0)"})
    if r.status_code >= 400:
        return None
    try:
        dati = r.json()
    except ValueError:
        return None
    if not isinstance(dati, dict) or (solo_video and dati.get("type") != "video"):
        return None  # un articolo (WordPress da' «rich»): si legge la pagina, non solo titolo e autore
    pezzi = [f"Titolo: {dati['title']}"] if dati.get("title") else []
    if dati.get("author_name"):
        pezzi.append(f"Autore/canale: {dati['author_name']}")
    if not pezzi:
        return None
    pezzi.append(_NOTA_OEMBED)
    return "\n".join(pezzi)


# Il testo si prende con un passaggio solo, senza mai tornare indietro: con le librerie, una pagina di 5 MB fatta di tag mai
# chiusi occupava due giga. Le regole sono quelle dei browser.
_SEGNO = re.compile(r"<(?:(/?)([a-zA-Z][^\s/>]*)|[!?/])")
_FINE_TAG = re.compile(r">|=\s*([\"'])")  # un «>» dentro le virgolette di un attributo non chiude il tag
_COMMENTO = re.compile(r"<!--(?:-?>|.*?--!?>)", re.S)
_ATTRIBUTO = re.compile(r"(?<![^\s=/>\"'])([^\s=/>\"']++)\s*+=\s*+(?:\"([^\"]*)\"|'([^']*)'|([^\s>\"']+))")
_CHIUDE = {n: re.compile(rf"</{n}(?=[\s/>])", re.I) for n in ("script", "style")}
_NON_SI_LEGGE = {"noscript", "template", "rt", "rp"}  # rt e rp: la pronuncia sopra gli ideogrammi


def _chiaro(testo: str) -> str:
    try:
        return unescape(testo).strip()
    except ValueError:  # «&#» seguito da migliaia di cifre
        return testo.strip()


def _fine_tag(html: str, i: int) -> int:
    while trovato := _FINE_TAG.search(html, i):
        if trovato[0] == ">":
            return trovato.end()
        i = html.find(trovato[1], trovato.end()) + 1
        if not i:
            break
    return len(html)


# I siti fatti con React mandano la pagina a pezzi: al posto giusto lasciano un segno, <template id="P:3">, e quello che ci va arriva in fondo, in <div hidden id="S:3">, con $RS("S:3","P:3") che nel browser lo
# rimette a posto. Letti in fila, gli orari di un film finivano in fondo alla pagina, senza il loro titolo (30/12/2026).
_PEZZO_IN_FONDO = re.compile(r'<div hidden(?:="")? id="([\w:-]{1,40})">')
_VA_MESSO = re.compile(r'\$R[A-Z]\("([\w:-]{1,40})","([\w:-]{1,40})"')   # $RS("S:3","P:3"), $RC("B:0","S:0"): il pezzo e' sempre quello con la S
_UN_SEGNO = re.compile(r'<template id="([\w:-]{1,40})">\s{0,9}</template>')
PEZZI = 400


def _in_ordine(html: str) -> str:
    """La pagina coi pezzi arrivati in fondo rimessi al loro posto. Se qualcosa non torna, resta com'era."""
    if "<div hidden" not in html or not _VA_MESSO.search(html):
        return html
    dove_va = {(uno if "S:" in uno else due): (due if "S:" in uno else uno) for uno, due in _VA_MESSO.findall(html)[:PEZZI]}   # il pezzo -> il segno che prende il suo posto
    pezzi, resto, a = {}, [], 0
    for m in list(_PEZZO_IN_FONDO.finditer(html))[:PEZZI]:
        if m.start() < a or m[1] not in dove_va:
            continue
        if (fine := html.find("</div><script", m.end())) < 0:
            break
        pezzi[dove_va[m[1]]] = html[m.end():fine]
        resto.append(html[a:m.start()])
        a = fine + 6
    fuori = "".join([*resto, html[a:]])
    for _giro in range(6):   # un pezzo puo' avere dentro il segno di un altro
        prima = len(pezzi)
        fuori = _UN_SEGNO.sub(lambda m: pezzi.pop(m[1], m[0]), fuori)
        if not pezzi or len(pezzi) == prima:
            break
    return fuori + "\n".join(["", *pezzi.values()])   # quelli senza un posto restano in fondo: niente si perde


RIGA_DI_TABELLA, CELLA = 300, 160   # piu' lunga di cosi' non e' una riga di dati: tanti siti tengono in una tabella la pagina intera


def _riga_intera(testi: list[str], celle: list[int]) -> None:
    """Una riga di tabella su una riga sola, «Sabato | 10:00 | 18:00»: una cella per riga, a chi tiene solo qualche pezzo della pagina arrivava «21:30 Sabato 10:00», senza l'ora in cui chiude (30/12/2026)."""
    piene = [" ".join(c) for c in (testi[a:b] for a, b in zip(celle, [*celle[1:], len(testi)])) if c]
    if len(piene) > 1 and sum(map(len, piene)) <= RIGA_DI_TABELLA and max(map(len, piene)) <= CELLA:
        testi[celle[0]:] = [" | ".join(piene)]


# «[email protected]»: certi siti scrivono l'indirizzo in un modo che solo il browser rimette in chiaro, e a chi chiedeva i contatti di una piscina arrivava quello (30/12/2026).
_POSTA_NASCOSTA = re.compile(r'<(a|span)\b[^>]{0,400}?\bdata-cfemail="([0-9a-f]{6,240})"[^>]{0,200}>[^<]{0,60}</\1>', re.I)


def _posta_in_chiaro(html: str) -> str:
    def leggi(m: re.Match) -> str:
        pezzi = bytes.fromhex(m[2]) if len(m[2]) % 2 == 0 else b"\0"
        posta = bytes(x ^ pezzi[0] for x in pezzi[1:]).decode("utf-8", "replace")
        return posta if re.fullmatch(r"[\w.+-]{1,80}@[\w.-]{3,120}", posta) else m[0]
    return _POSTA_NASCOSTA.sub(leggi, html) if "data-cfemail" in html else html


_UN_TELEFONO = re.compile(r"""\bhref\s?=\s?["']?tel:(\+?[\d\s./()-]{6,24})(?=["'\s>])""", re.I)   # «Chiama», «Telefono»: il numero sta solo nel link, e a chi lo chiedeva non arrivava (31/12/2026)


def _leggi(html: str, massimo: int, tabelle: bool = False) -> tuple[str | None, str, bool]:
    """(endpoint oEmbed, testo, ha degli script): un pezzo di testo per ogni tratto fra un tag e l'altro, finche' bastano.
    L'endpoint oEmbed molte piattaforme (non solo quelle note qui sopra) lo dichiarano da sole nell'intestazione, con
    <link type="application/json+oembed">: così «qualsiasi link video» funziona."""
    scadenza = time.monotonic() + SECONDI_TESTO
    testi, scritti, saltati, oembed, con_script = [], 0, [], None, False
    inizio = i = 0  # da dove comincia il testo ancora da prendere, e fin dove si e' guardato
    celle: list[int] | None = None   # dove comincia ogni cella della riga di tabella aperta adesso
    chiama: tuple[str, int] | None = None   # il numero del link aperto adesso, e dove comincia la sua scritta
    while inizio < len(html) and scritti <= massimo and time.monotonic() < scadenza:
        i = html.find("<", i)
        segno = _SEGNO.match(html, i) if i >= 0 else None
        if i >= 0 and not segno:  # un «<» qualsiasi: e' testo
            i += 1
            continue
        fine, tag, chiuso = i if i >= 0 else len(html), "", False
        pezzi = [] if saltati or fine == inizio else [_chiaro(html[inizio:fine])]
        if not segno:
            inizio = fine
        elif html.startswith("<!--", i):
            commento = _COMMENTO.match(html, i)
            inizio = commento.end() if commento else len(html)
        elif html.startswith("<![CDATA[", i):
            inizio = html.find("]]>", i) + 3
            inizio = inizio if inizio > 2 else len(html)
            pezzi += [] if saltati else [html[i + 9:inizio - 3].strip()]
        elif not segno[2]:
            inizio = html.find(">", i) + 1 or len(html)
        else:
            nome, inizio = segno[2].lower(), _fine_tag(html, segno.end())
            tag = segno[1] + nome if tabelle and nome in ("tr", "td", "th", "table") else ""
            if nome in ("rt", "rp", "ruby"):  # la loro chiusura spesso manca
                saltati = [s for s in saltati if s not in ("rt", "rp")]
            if tabelle and nome == "a":
                chiuso = bool(segno[1])
                if not chiuso and not saltati:
                    chiama = (" ".join(m[1].split()), len(testi) + bool(pezzi and pezzi[0])) if (m := _UN_TELEFONO.search(html, i, min(inizio, i + 2000))) else None
            if segno[1]:
                if nome in saltati:
                    del saltati[len(saltati) - 1 - saltati[::-1].index(nome):]
            elif nome in _CHIUDE:
                con_script = con_script or nome == "script"
                if html[inizio - 2] != "/":
                    chiude = _CHIUDE[nome].search(html, inizio)
                    inizio = chiude.start() if chiude else len(html)
            elif nome in _NON_SI_LEGGE and html[inizio - 2] != "/" and len(saltati) < 100:
                saltati.append(nome)
            elif nome == "link" and oembed is None:
                dati = {k.lower(): _chiaro(x or y or z) for k, x, y, z in _ATTRIBUTO.findall(html[i:min(inizio, i + 4000)])}
                oembed = dati.get("href") or None if dati.get("type") == "application/json+oembed" else None
        i = inizio
        for pezzo in pezzi:
            if pezzo:
                testi.append(pezzo)
                scritti += len(pezzo) + 1
        if chiuso and chiama:
            if len(re.findall(r"\d", " ".join(testi[chiama[1]:]))) < 6 and re.sub(r"\D", "", chiama[0])[-8:] not in re.sub(r"\D", "", " ".join(testi[-6:])):
                testi.append(chiama[0])
                scritti += len(chiama[0]) + 1
            chiama = None
        if tag in ("tr", "/tr", "table", "/table"):   # la fine della riga spesso non e' scritta; una tabella dentro una cella: quella di fuori non e' una riga di dati
            if celle and tag != "table":
                _riga_intera(testi, celle)
            celle = [] if tag == "tr" else None
        elif tag in ("td", "th") and celle is not None:
            celle.append(len(testi))
    return oembed, "\n".join(testi), con_script


# Le codifiche che si trovano sul web. Python ne conosce altre che su una pagina lunga non finiscono mai.
_CODIFICHE = re.compile(r"(?i)utf-?8|utf-?16(?:-?[lb]e)?|(?:windows|cp)-?\d{3,5}|iso[-_]?8859[-_]\d{1,2}|latin-?\d|(?:us-)?ascii|"
                        r"koi8-[ru]|macintosh|mac-?(?:roman|cyrillic)|gbk|gb2312|gb18030|big5(?:-?hkscs)?|euc-(?:jp|kr|tw)|"
                        r"shift[-_]?jis|sjis|ks_c_5601-1987|iso-2022-(?:jp|kr)|tis-620")


def _decodifica(contenuto: bytes, tipo: str) -> str:
    """Il testo grezzo della pagina: con la codifica che dice il sito, o la pagina, o quella che si indovina."""
    from bs4.dammit import EncodingDetector, UnicodeDammit

    contenuto, dal_segno = EncodingDetector.strip_byte_order_mark(contenuto)
    dal_sito = re.search(r"charset=[\"']?([\w.:-]+)", tipo)
    dalla_pagina = EncodingDetector.find_declared_encoding(contenuto[:20_000], is_html=True)
    dette = [n for n in (dal_sito and dal_sito[1], dalla_pagina) if n and _CODIFICHE.fullmatch(n)]
    for nome in (dal_segno, *dette, "utf-8"):
        # Come i browser: «latin-1» nei siti vuol dire Windows-1252 (euro e virgolette compresi).
        nome = "cp1252" if (nome or "").lower() in ("iso-8859-1", "latin-1", "latin1", "us-ascii", "ascii") else nome
        try:
            testo = contenuto.decode(nome, "replace") if nome else ""
        except LookupError:
            continue
        if testo and testo.count("\ufffd") * 100 <= len(testo):  # qualche carattere rovinato capita
            return testo
    return contenuto.decode(UnicodeDammit(contenuto[:50_000], is_html=True).original_encoding or "cp1252", "replace")


def testo_html(html: str, massimo: int = MAX_CHARS) -> str:
    """Il testo di un pezzo di HTML (anche una mail), un pezzo per riga. Al massimo circa `massimo` caratteri."""
    return _leggi(html, massimo)[1]


def _leggi_html(contenuto: bytes, url_pagina: str, cerca_oembed: bool, tipo: str = "", massimo: int = MAX_CHARS) -> tuple[str | None, str, bool]:
    """(indirizzo oEmbed dichiarato dalla pagina, testo leggibile, la pagina ha degli script). La pagina si
    legge una volta sola, e fuori dal giro principale."""
    href, testo, con_script = _leggi(_in_ordine(_posta_in_chiaro(_decodifica(contenuto, tipo))), massimo, tabelle=True)
    if not href or not cerca_oembed:
        return None, testo, con_script
    return (href if urlparse(href).netloc else urljoin(url_pagina, href)), testo, con_script


async def leggi_pagina(url: str, massimo: int = MAX_CHARS) -> str:
    """Come _leggi_pagina, ma ogni problema di rete o di contenuto diventa LetturaLinkError: Jack dice «non riesco a
    leggere il link» invece di far cadere tutta la risposta."""
    try:
        with argini.scaricando():
            return await _leggi_pagina(str(url or ""), massimo)
    except LetturaLinkError:
        raise
    except httpx.TimeoutException:
        raise LetturaLinkError("il sito non risponde in tempo.") from None
    except Exception as exc:  # noqa: BLE001 - sito irraggiungibile, link scritto male, PDF rovinato...
        raise LetturaLinkError("non riesco ad aprire questo link: sito non raggiungibile o contenuto non leggibile.") from exc


async def _leggi_pagina(url: str, massimo: int = MAX_CHARS) -> str:
    """Scarica e restituisce il testo leggibile di una pagina web o di un PDF. Per link a
    piattaforme video che offrono un endpoint oEmbed pubblico (noto in anticipo, come TikTok/
    YouTube/Vimeo, o scoperto dalla pagina stessa per altri siti), usa quello invece di provare
    a leggere la pagina come testo - restituendo solo titolo/autore pubblici, MAI il contenuto
    video vero (Jack non scarica video da link esterni, solo dagli allegati caricati)."""
    await asyncio.to_thread(_host_consentito, url)
    await asyncio.to_thread(_certificati)  # la prima volta fuori dal giro principale
    host_iniziale = urlparse(url).hostname or ""
    endpoint_oembed = _host_oembed(host_iniziale)
    if link_video._del_sito(url, "tiktok.com"):
        if visto := await link_video.leggi_tiktok(url):
            return visto
    if id_youtube := link_video.youtube(url):   # il video si guarda; titolo e autore intanto
        scheda, visto = await asyncio.gather(_oembed_da_endpoint(f"https://www.youtube.com/watch?v={id_youtube}", _OEMBED["youtube.com"]),
                                             link_video.guarda_youtube(id_youtube), return_exceptions=True)
        if isinstance(visto, str) and visto:
            sopra = scheda.replace(_NOTA_OEMBED, "").strip() + "\n" if isinstance(scheda, str) else ""
            return (f"{sopra}Hai GUARDATO e ascoltato questo video (se dura più di {link_video.MINUTI} minuti, solo i primi {link_video.MINUTI}: "
                    f"in quel caso dillo). Ecco cosa c'è:\n{visto}")
    if endpoint_oembed and not (host_iniziale.lower().endswith("youtube.com") and not id_youtube):   # un canale o una ricerca: la pagina
        risultato = await _oembed_da_endpoint(url, endpoint_oembed)
        if risultato:
            return risultato
        raise LetturaLinkError(
            "non riesco a leggere questo link (il video potrebbe essere privato, rimosso, o il "
            "link non è quello di un singolo video/pagina)."
        )
    url_corrente = url
    pezzi: list[bytes] = []
    content_type = ""

    async with _cliente(20) as client:
        for _ in range(MAX_REDIRECT + 1):
            async with client.stream(
                "GET", url_corrente, headers={"User-Agent": "Mozilla/5.0 (compatible; JackBot/1.0)"}
            ) as r:
                if r.status_code in (301, 302, 303, 307, 308) and "location" in r.headers:
                    nuovo = r.headers["location"]
                    if not urlparse(nuovo).netloc:
                        nuovo = urljoin(url_corrente, nuovo)
                    url_corrente = nuovo
                    await asyncio.to_thread(_host_consentito, url_corrente)
                    continue
                if r.status_code >= 400:
                    raise LetturaLinkError(f"la pagina ha risposto con errore {r.status_code}.")
                content_type = r.headers.get("content-type", "")
                letti = 0
                async for chunk in r.aiter_bytes():
                    pezzi.append(chunk)
                    letti += len(chunk)
                    if letti > MAX_PAGINA_BYTES:
                        raise LetturaLinkError("la pagina è troppo grande da leggere.")
            break
        else:
            raise LetturaLinkError("troppi redirect.")
    contenuto = b"".join(pezzi)

    if "application/pdf" in content_type:
        from . import attachments

        try:
            return await argini.in_corsia("documenti", attachments.extract_pdf_text, contenuto, MAX_CHARS)
        except attachments.PdfSenzaTesto:
            raise LetturaLinkError("questo PDF è una scansione (pagine fatte di immagini): da un link non riesco a "
                                   "leggerlo. Se l'utente lo allega in chat, ne guardo le prime pagine.") from None
        except attachments.AttachmentError as exc:
            raise LetturaLinkError(f"{exc}.") from exc

    if content_type.startswith(("image/", "video/", "audio/")):
        raise LetturaLinkError(
            f"questo link punta direttamente a un file {content_type.split('/')[0]} "
            f"({content_type}), non a una pagina: posso vederne solo il tipo, non il contenuto "
            "vero (serve che l'utente lo carichi come allegato in chat per quello)."
        )
    if "html" not in content_type and "text" not in content_type:
        raise LetturaLinkError(f"non so leggere questo tipo di contenuto ({content_type or 'sconosciuto'}).")

    href_oembed, testo, con_script = await asyncio.to_thread(_leggi_html, contenuto, url_corrente, "html" in content_type,
                                                          content_type, massimo)
    if href_oembed:
        try:
            await asyncio.to_thread(_host_consentito, href_oembed)
            risultato = await _oembed_da_endpoint(url_corrente, href_oembed, solo_video=True)
        except (LetturaLinkError, httpx.HTTPError, httpx.InvalidURL, ValueError):
            risultato = None  # la scheda del video non arriva: resta il testo della pagina
        if risultato:
            return risultato
    if "html" in content_type and link_video._del_sito(url_corrente, "vinted.it", "wallapop.com"):   # gli oggetti uno per riga, col loro link
        from . import negozi
        if oggetti := await asyncio.to_thread(lambda: negozi.della_pagina(url_corrente, _decodifica(contenuto, content_type))):
            return f"Gli annunci in questa pagina:\n{oggetti}"[:MAX_CHARS]
    if not testo:
        if con_script:
            raise LetturaLinkError("la pagina non contiene testo leggibile: si costruisce con JavaScript, che da qui "
                                   "non posso eseguire.")
        raise LetturaLinkError("la pagina non contiene testo leggibile.")
    return testo[:massimo]
