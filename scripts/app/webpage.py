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

import asyncio
import ipaddress
import socket
import tempfile
from pathlib import Path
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


# Piattaforme per cui, oltre al titolo/autore pubblico (oEmbed), si prova anche a scaricare
# DAVVERO il video con yt-dlp e analizzarlo con la stessa pipeline usata per i video allegati
# (fotogrammi reali + trascrizione audio): vedi _scarica_e_analizza_video più sotto.
# ATTENZIONE (disclosure esplicita, voluta dall'utente nonostante il rischio): scaricare video
# da queste piattaforme con yt-dlp viola i loro Termini di Servizio, ed è fragile perché si
# rompe ogni volta che la piattaforma cambia qualcosa lato suo - per questo si ripiega sempre,
# senza errori visibili all'utente, sulle sole informazioni pubbliche (oEmbed) se il download
# vero non riesce (video privato/troppo lungo/troppo pesante/yt-dlp bloccato in quel momento).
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


# Durata massima del video che si prova a scaricare davvero (secondi): oltre questa soglia
# si ripiega su oEmbed senza nemmeno provare, per non appesantire il server gratuito con un
# download/transcodifica lunghi (va bene per quasi tutti i TikTok e per clip corte di YouTube).
_DURATA_MASSIMA_VIDEO = 240
_PESO_MASSIMO_VIDEO = 25 * 1024 * 1024  # 25 MB


def _scarica_video_sync(url: str, cartella: str) -> str | None:
    import imageio_ffmpeg
    import yt_dlp

    opzioni = {
        "outtmpl": str(Path(cartella) / "video.%(ext)s"),
        # Limite di risoluzione (480p) perché per i fotogrammi non serve altro, e di peso
        # (filesize<...): va messo DENTRO il selettore di formato, non solo in max_filesize
        # più sotto, altrimenti yt-dlp può comunque scegliere e scaricare per intero un
        # formato enorme (es. 4K) prima di scartarlo - inutile e pesante sul server gratuito.
        "format": (
            f"best[height<=480][filesize<{_PESO_MASSIMO_VIDEO}]/"
            f"bestvideo[height<=480][filesize<{_PESO_MASSIMO_VIDEO}]+bestaudio[filesize<{_PESO_MASSIMO_VIDEO}]/"
            "worst"
        ),
        "merge_output_format": "mp4",
        "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "socket_timeout": 20,
        "max_filesize": _PESO_MASSIMO_VIDEO,
    }
    with yt_dlp.YoutubeDL(opzioni) as ydl:
        info = ydl.extract_info(url, download=False)
        if (info or {}).get("duration") and info["duration"] > _DURATA_MASSIMA_VIDEO:
            return None
        ydl.download([url])
    trovati = list(Path(cartella).glob("video.*"))
    return str(trovati[0]) if trovati else None


async def _scarica_e_analizza_video(url: str) -> dict | None:
    """Scarica DAVVERO il video (con yt-dlp) e lo analizza con la stessa pipeline usata per i
    video allegati dall'utente (fotogrammi reali + trascrizione audio con Groq Whisper).
    Ritorna None - senza alzare errori - se qualcosa non va (video privato/troppo lungo/troppo
    pesante, yt-dlp bloccato dalla piattaforma in quel momento, nessun ffmpeg, ecc.): in quel
    caso chi chiama ripiega sulle sole informazioni pubbliche (oEmbed)."""
    from . import attachments

    with tempfile.TemporaryDirectory() as tmp:
        try:
            percorso = await asyncio.wait_for(asyncio.to_thread(_scarica_video_sync, url, tmp), timeout=45)
        except Exception:
            return None
        if not percorso:
            return None
        dati = Path(percorso).read_bytes()
        if not dati or len(dati) > _PESO_MASSIMO_VIDEO:
            return None
        try:
            return await attachments.analizza_video(dati, Path(percorso).name)
        except attachments.AttachmentError:
            return None


async def leggi_pagina(url: str) -> dict:
    """Scarica e restituisce il contenuto leggibile di una pagina web o di un PDF, come
    {"testo": str, "frames": list[str] | None, "trascrizione": str | None}. "frames" e'
    non-None SOLO quando per un link a una piattaforma video (TikTok/YouTube/Vimeo) si e'
    anche riusciti a scaricare e analizzare DAVVERO il video (vedi _scarica_e_analizza_video):
    altrimenti (pagina normale, o download video non riuscito) e' sempre None e si usa solo
    "testo" (contenuto della pagina, o solo titolo/autore pubblici via oEmbed)."""
    _host_consentito(url)
    host_iniziale = urlparse(url).hostname or ""
    endpoint_oembed = _host_oembed(host_iniziale)
    if endpoint_oembed:
        analisi = await _scarica_e_analizza_video(url)
        if analisi and analisi.get("frames"):
            return {"testo": "", "frames": analisi["frames"], "trascrizione": analisi.get("trascrizione")}
        # Download reale non riuscito: solo informazioni pubbliche, come prima.
        return {"testo": await _leggi_oembed(url, endpoint_oembed), "frames": None, "trascrizione": None}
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

        return {"testo": attachments.extract_pdf_text(contenuto, max_chars=MAX_CHARS), "frames": None, "trascrizione": None}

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
    return {"testo": testo[:MAX_CHARS], "frames": None, "trascrizione": None}
