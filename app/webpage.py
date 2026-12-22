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
"""
from __future__ import annotations

import asyncio
import functools
import ipaddress
import socket
import ssl
from urllib.parse import urljoin, urlparse

import httpx

from . import config

MAX_PAGINA_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_CHARS = 12000
MAX_REDIRECT = 5


class LetturaLinkError(Exception):
    pass


def _ip_consentito(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str.split("%")[0])
    if getattr(ip, "ipv4_mapped", None):  # ::ffff:127.0.0.1 e' 127.0.0.1
        ip = ip.ipv4_mapped
    return not (
        ip.is_private or ip.is_loopback or ip.is_link_local
        or ip.is_multicast or ip.is_reserved or ip.is_unspecified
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


def _cliente(attesa: float) -> httpx.AsyncClient:
    """Sul server le richieste vanno solo all'indirizzo controllato; sul PC di casa resta il client di sempre,
    che passa anche dall'eventuale proxy del sistema (li' il controllo prima di ogni richiesta c'e' comunque)."""
    # Senza connessioni tenute aperte: ogni richiesta apre la sua, con il certificato controllato per quel nome.
    trasporto = _SoloPubblici(verify=_certificati(), limits=httpx.Limits(max_keepalive_connections=0)) if config.SERVER_PUBBLICO else None
    return httpx.AsyncClient(follow_redirects=False, timeout=attesa, transport=trasporto, verify=_certificati())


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
    async with _cliente(15) as client:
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


def _scopri_oembed_generico(soup, url_pagina: str) -> str | None:
    """Per qualsiasi altro sito (non tra quelli già noti sopra): molte piattaforme che
    pubblicano video/contenuti multimediali dichiarano da sole, nell'intestazione della
    pagina, un endpoint oEmbed con <link type="application/json+oembed">: è lo stesso
    standard aperto di sopra, solo "scoperto" dalla pagina stessa invece che da un elenco
    fisso - così "qualsiasi link video" funziona, non solo i 3 siti elencati a mano."""
    tag = soup.find("link", attrs={"type": "application/json+oembed"})
    href = tag.get("href") if tag else None
    if not href:
        return None
    if not urlparse(href).netloc:
        href = urljoin(url_pagina, href)
    return href


def _leggi_html(contenuto: bytes, url_pagina: str, cerca_oembed: bool) -> tuple[str | None, str, bool]:
    """(indirizzo oEmbed dichiarato dalla pagina, testo leggibile, la pagina ha degli script). La pagina si
    legge una volta sola, e fuori dal giro principale."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(contenuto, "html.parser")
    href = _scopri_oembed_generico(soup, url_pagina) if cerca_oembed else None
    script = soup(["script", "style", "noscript"])
    con_script = any(tag.name == "script" for tag in script)
    for tag in script:
        tag.decompose()
    return href, soup.get_text("\n", strip=True), con_script


async def leggi_pagina(url: str) -> str:
    """Come _leggi_pagina, ma ogni problema di rete o di contenuto diventa LetturaLinkError: Jack dice «non riesco a
    leggere il link» invece di far cadere tutta la risposta."""
    try:
        return await _leggi_pagina(str(url or ""))
    except LetturaLinkError:
        raise
    except httpx.TimeoutException:
        raise LetturaLinkError("il sito non risponde in tempo.") from None
    except Exception as exc:  # noqa: BLE001 - sito irraggiungibile, link scritto male, PDF rovinato...
        raise LetturaLinkError("non riesco ad aprire questo link: sito non raggiungibile o contenuto non leggibile.") from exc


async def _leggi_pagina(url: str) -> str:
    """Scarica e restituisce il testo leggibile di una pagina web o di un PDF. Per link a
    piattaforme video che offrono un endpoint oEmbed pubblico (noto in anticipo, come TikTok/
    YouTube/Vimeo, o scoperto dalla pagina stessa per altri siti), usa quello invece di provare
    a leggere la pagina come testo - restituendo solo titolo/autore pubblici, MAI il contenuto
    video vero (Jack non scarica video da link esterni, solo dagli allegati caricati)."""
    await asyncio.to_thread(_host_consentito, url)
    await asyncio.to_thread(_certificati)  # la prima volta fuori dal giro principale
    host_iniziale = urlparse(url).hostname or ""
    endpoint_oembed = _host_oembed(host_iniziale)
    if endpoint_oembed:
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
            return await asyncio.to_thread(attachments.extract_pdf_text, contenuto, MAX_CHARS)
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

    href_oembed, testo, con_script = await asyncio.to_thread(_leggi_html, contenuto, url_corrente, "html" in content_type)
    if href_oembed:
        try:
            await asyncio.to_thread(_host_consentito, href_oembed)
            risultato = await _oembed_da_endpoint(url_corrente, href_oembed, solo_video=True)
        except (LetturaLinkError, httpx.HTTPError, httpx.InvalidURL, ValueError):
            risultato = None  # la scheda del video non arriva: resta il testo della pagina
        if risultato:
            return risultato
    if not testo:
        if con_script:
            raise LetturaLinkError("la pagina non contiene testo leggibile: si costruisce con JavaScript, che da qui "
                                   "non posso eseguire.")
        raise LetturaLinkError("la pagina non contiene testo leggibile.")
    return testo[:MAX_CHARS]
