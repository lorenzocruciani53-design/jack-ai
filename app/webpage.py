"""Legge il contenuto di un link qualsiasi (pagina HTML o PDF) che l'utente
condivide in chat, così Jack può rispondere basandosi su quello che c'è
scritto davvero, non solo sull'indirizzo del link.

Protezione anti-SSRF: accetta solo http/https, risolve il nome host e
rifiuta indirizzi IP privati/interni (es. 127.0.0.1, 169.254.169.254,
10.x, 192.168.x) prima di ogni richiesta, incluse quelle di un redirect.
Non è una protezione perfetta contro il "DNS rebinding" (l'IP potrebbe
cambiare tra il controllo e la connessione vera), ma blocca il caso comune
di qualcuno che chiede a Jack di leggere un indirizzo della rete interna.
"""
from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpx

MAX_PAGINA_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_CHARS = 12000
MAX_REDIRECT = 5


class LetturaLinkError(Exception):
    pass


def _ip_consentito(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str)
    return not (
        ip.is_private or ip.is_loopback or ip.is_link_local
        or ip.is_multicast or ip.is_reserved or ip.is_unspecified
    )


def _host_consentito(url: str) -> None:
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
    for info in indirizzi:
        if not _ip_consentito(info[4][0]):
            raise LetturaLinkError("questo link punta a un indirizzo di rete privato/interno: non posso leggerlo.")


# Piattaforme che offrono un endpoint "oEmbed" ufficiale e gratuito (pensato per chi vuole
# incorporare il contenuto altrove): niente scraping del sito (che per TikTok è una SPA in
# JavaScript, illeggibile con un semplice download HTML, e violerebbe comunque i suoi termini
# di servizio) - solo titolo/autore/miniatura, dati che la piattaforma stessa offre pubblicamente.
# Non è "vedere il video" nel senso di analizzarne i fotogrammi: è una descrizione onesta di
# cosa Jack può davvero ottenere da un link del genere senza violare nulla.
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


async def _leggi_oembed(url: str, endpoint: str) -> str:
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(endpoint, params={"url": url}, headers={"User-Agent": "Mozilla/5.0 (compatible; JackBot/1.0)"})
    if r.status_code >= 400:
        raise LetturaLinkError(
            "non riesco a leggere questo link (il video potrebbe essere privato, rimosso, o il "
            "link non è quello di un singolo video/pagina)."
        )
    dati = r.json()
    pezzi = [f"Titolo: {dati['title']}"] if dati.get("title") else []
    if dati.get("author_name"):
        pezzi.append(f"Autore/canale: {dati['author_name']}")
    if not pezzi:
        raise LetturaLinkError("il link non contiene informazioni leggibili (titolo/autore).")
    pezzi.append(
        "(Nota: queste sono solo le informazioni pubbliche del video - titolo e autore - non "
        "il contenuto video vero e proprio: non posso guardare o analizzare i fotogrammi di un "
        "video da un link esterno come questo, solo di un video che l'utente carica come allegato.)"
    )
    return "\n".join(pezzi)


async def leggi_pagina(url: str) -> str:
    """Scarica e restituisce il testo leggibile di una pagina web o di un PDF. Per link a
    piattaforme video che offrono un endpoint oEmbed pubblico (TikTok, YouTube, Vimeo),
    usa quello invece di provare a scaricare la pagina (inutile: sono applicazioni in
    JavaScript, non pagine HTML leggibili)."""
    _host_consentito(url)
    host_iniziale = urlparse(url).hostname or ""
    endpoint_oembed = _host_oembed(host_iniziale)
    if endpoint_oembed:
        return await _leggi_oembed(url, endpoint_oembed)
    url_corrente = url
    contenuto = b""
    content_type = ""

    async with httpx.AsyncClient(follow_redirects=False, timeout=20) as client:
        for _ in range(MAX_REDIRECT + 1):
            async with client.stream(
                "GET", url_corrente, headers={"User-Agent": "Mozilla/5.0 (compatible; JackBot/1.0)"}
            ) as r:
                if r.status_code in (301, 302, 303, 307, 308) and "location" in r.headers:
                    nuovo = r.headers["location"]
                    if not urlparse(nuovo).netloc:
                        nuovo = urljoin(str(r.url), nuovo)
                    url_corrente = nuovo
                    _host_consentito(url_corrente)
                    continue
                if r.status_code >= 400:
                    raise LetturaLinkError(f"la pagina ha risposto con errore {r.status_code}.")
                content_type = r.headers.get("content-type", "")
                async for chunk in r.aiter_bytes():
                    contenuto += chunk
                    if len(contenuto) > MAX_PAGINA_BYTES:
                        raise LetturaLinkError("la pagina è troppo grande da leggere.")
            break
        else:
            raise LetturaLinkError("troppi redirect.")

    if "application/pdf" in content_type:
        from . import attachments

        return attachments.extract_pdf_text(contenuto, max_chars=MAX_CHARS)

    if content_type.startswith(("image/", "video/", "audio/")):
        raise LetturaLinkError(
            f"questo link punta direttamente a un file {content_type.split('/')[0]} "
            f"({content_type}), non a una pagina: posso vederne solo il tipo, non il contenuto "
            "vero (serve che l'utente lo carichi come allegato in chat per quello)."
        )
    if "html" not in content_type and "text" not in content_type:
        raise LetturaLinkError(f"non so leggere questo tipo di contenuto ({content_type or 'sconosciuto'}).")

    from bs4 import BeautifulSoup

    soup = BeautifulSoup(contenuto, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    testo = soup.get_text("\n", strip=True)
    if not testo:
        raise LetturaLinkError("la pagina non contiene testo leggibile.")
    return testo[:MAX_CHARS]
