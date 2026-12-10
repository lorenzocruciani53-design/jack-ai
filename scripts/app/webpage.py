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


async def _oembed_da_endpoint(url: str, endpoint: str) -> str | None:
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(endpoint, params={"url": url}, headers={"User-Agent": "Mozilla/5.0 (compatible; JackBot/1.0)"})
    if r.status_code >= 400:
        return None
    try:
        dati = r.json()
    except ValueError:
        return None
    pezzi = [f"Titolo: {dati['title']}"] if dati.get("title") else []
    if dati.get("author_name"):
        pezzi.append(f"Autore/canale: {dati['author_name']}")
    if not pezzi:
        return None
    pezzi.append(_NOTA_OEMBED)
    return "\n".join(pezzi)


def _scopri_oembed_generico(html: bytes, url_pagina: str) -> str | None:
    """Per qualsiasi altro sito (non tra quelli già noti sopra): molte piattaforme che
    pubblicano video/contenuti multimediali dichiarano da sole, nell'intestazione della
    pagina, un endpoint oEmbed con <link type="application/json+oembed">: è lo stesso
    standard aperto di sopra, solo "scoperto" dalla pagina stessa invece che da un elenco
    fisso - così "qualsiasi link video" funziona, non solo i 3 siti elencati a mano."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    tag = soup.find("link", attrs={"type": "application/json+oembed"})
    href = tag.get("href") if tag else None
    if not href:
        return None
    if not urlparse(href).netloc:
        href = urljoin(url_pagina, href)
    return href


async def leggi_pagina(url: str) -> str:
    """Scarica e restituisce il testo leggibile di una pagina web o di un PDF. Per link a
    piattaforme video che offrono un endpoint oEmbed pubblico (noto in anticipo, come TikTok/
    YouTube/Vimeo, o scoperto dalla pagina stessa per altri siti), usa quello invece di provare
    a leggere la pagina come testo - restituendo solo titolo/autore pubblici, MAI il contenuto
    video vero (Jack non scarica video da link esterni, solo dagli allegati caricati)."""
    _host_consentito(url)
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

    if "html" in content_type:
        href_oembed = _scopri_oembed_generico(contenuto, url_corrente)
        if href_oembed:
            try:
                _host_consentito(href_oembed)
                risultato = await _oembed_da_endpoint(url_corrente, href_oembed)
            except LetturaLinkError:
                risultato = None
            if risultato:
                return risultato

    from bs4 import BeautifulSoup

    soup = BeautifulSoup(contenuto, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    testo = soup.get_text("\n", strip=True)
    if not testo:
        raise LetturaLinkError("la pagina non contiene testo leggibile.")
    return testo[:MAX_CHARS]


# ------------------------------------------------------------------ browser di Jack Code
MAX_PAGINA_BROWSER = 4 * 1024 * 1024
# Nome onesto: siti come Wikipedia rifiutano chi si finge un browser da un server.
_UA_BROWSER = "Mozilla/5.0 (compatible; JackBrowser/1.0; +https://jack-ai-koka.onrender.com)"


async def pagina_per_browser(url: str) -> tuple[str, str]:
    """Scarica una pagina per il browser del pannello di Jack Code e la restituisce ripulita:
    niente script ne' iframe (si vede com'e', ma non esegue codice), con <base> per far
    funzionare immagini, stili e link. Quasi tutti i siti vietano di essere aperti dentro
    un'altra app (X-Frame-Options): cosi' invece si vedono. Ritorna (url finale, html)."""
    _host_consentito(url)
    url_corrente = url
    contenuto = b""
    content_type = ""
    async with httpx.AsyncClient(follow_redirects=False, timeout=20) as client:
        for _ in range(MAX_REDIRECT + 1):
            async with client.stream("GET", url_corrente, headers={
                "User-Agent": _UA_BROWSER, "Accept-Language": "it-IT,it;q=0.9,en;q=0.7",
                "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
            }) as r:
                if r.status_code in (301, 302, 303, 307, 308) and "location" in r.headers:
                    url_corrente = urljoin(str(r.url), r.headers["location"])
                    _host_consentito(url_corrente)
                    continue
                content_type = r.headers.get("content-type", "")
                if "html" not in content_type and "text" not in content_type:
                    raise LetturaLinkError("questo indirizzo non è una pagina web: aprilo con ↗.")
                async for chunk in r.aiter_bytes():
                    contenuto += chunk
                    if len(contenuto) > MAX_PAGINA_BROWSER:
                        raise LetturaLinkError("la pagina è troppo grande: aprila con ↗.")
                if r.status_code >= 400 and not contenuto:
                    raise LetturaLinkError(f"la pagina ha risposto con errore {r.status_code}.")
            break
        else:
            raise LetturaLinkError("troppi redirect.")

    from bs4 import BeautifulSoup

    soup = BeautifulSoup(contenuto, "html.parser")
    for tag in soup(["script", "noscript", "iframe", "frame", "frameset", "object", "embed", "base", "applet"]):
        tag.decompose()
    for tag in soup.find_all("meta"):
        if (tag.get("http-equiv") or "").lower() in ("refresh", "content-security-policy"):
            tag.decompose()
    for tag in soup.find_all(True):
        for attr in list(tag.attrs):
            valore = tag.attrs[attr]
            if attr.lower().startswith("on") or (
                isinstance(valore, str) and valore.strip().lower().startswith("javascript:")
            ):
                del tag.attrs[attr]
        if tag.name == "img" and tag.get("data-src") and not tag.get("src"):
            tag["src"] = tag["data-src"]  # immagini "pigre" che senza script non comparirebbero
    if not soup.head:
        soup.insert(0, soup.new_tag("head"))
    base = soup.new_tag("base", href=url_corrente)
    soup.head.insert(0, base)
    stile = soup.new_tag("style")
    stile.string = "html{scroll-behavior:auto}body{max-width:100%;overflow-x:auto}img{max-width:100%;height:auto}"
    soup.head.append(stile)
    return url_corrente, str(soup)
