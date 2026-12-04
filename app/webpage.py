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


async def leggi_pagina(url: str) -> str:
    """Scarica e restituisce il testo leggibile di una pagina web o di un PDF."""
    _host_consentito(url)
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
