"""Generazione di immagini e brevi video a partire da una descrizione testuale.

Immagini: usa Pollinations (https://pollinations.ai), gratuito e senza chiave.

Video: non esiste un servizio gratuito e affidabile di vera generazione video
testo→video. Qui produciamo comunque un vero file video partendo dalle immagini:
generiamo alcuni fotogrammi e li montiamo in un mp4 con un leggero movimento di
zoom/panoramica (effetto "Ken Burns") e dissolvenze, con ffmpeg (già incluso via
imageio-ffmpeg, nessuna dipendenza di sistema). È un video animato dalle
immagini, non un filmato con movimento reale: va spiegato con chiarezza.
"""
from __future__ import annotations

import subprocess
import tempfile
import time
import urllib.parse
from pathlib import Path

import httpx

from . import config

TIMEOUT = 90
TENTATIVI = 3  # Pollinations ogni tanto risponde 503/502: ritentiamo con pausa.


class ImmagineError(Exception):
    pass


def _url_pollinations(prompt: str, width: int, height: int, seed: int | None) -> str:
    base = config.POLLINATIONS_IMAGE_URL
    testo = urllib.parse.quote(prompt.strip()[:1000], safe="")
    params = {"width": width, "height": height, "nologo": "true", "model": "flux"}
    if seed is not None:
        params["seed"] = seed
    return f"{base}{testo}?{urllib.parse.urlencode(params)}"


def _scarica_immagine(prompt: str, width: int, height: int, seed: int | None = None) -> bytes:
    url = _url_pollinations(prompt, width, height, seed)
    ultimo_errore = ""
    for tentativo in range(TENTATIVI):
        try:
            r = httpx.get(url, timeout=TIMEOUT, follow_redirects=True)
        except httpx.RequestError as exc:
            ultimo_errore = f"problema di rete: {exc}"
            time.sleep(2 * (tentativo + 1))
            continue
        if r.status_code >= 500:
            # Sovraccarico temporaneo del generatore: ritenta.
            ultimo_errore = f"errore {r.status_code} dal generatore"
            time.sleep(2 * (tentativo + 1))
            continue
        if r.status_code >= 400:
            raise ImmagineError(f"il generatore di immagini ha risposto con errore {r.status_code}.")
        if not r.content or not r.headers.get("content-type", "").startswith("image/"):
            ultimo_errore = "risposta non valida"
            time.sleep(2 * (tentativo + 1))
            continue
        return r.content
    raise ImmagineError(f"il generatore di immagini non è disponibile in questo momento ({ultimo_errore}): riprova tra poco.")


def genera_immagine(prompt: str, width: int = 1024, height: int = 1024) -> tuple[str, bytes]:
    """Genera una singola immagine. Ritorna (content_type, bytes)."""
    if not prompt or not prompt.strip():
        raise ImmagineError("descrizione dell'immagine mancante.")
    dati = _scarica_immagine(prompt, width, height)
    return "image/jpeg", dati


def _ffmpeg_exe() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def genera_video(prompt: str, n_frame: int | None = None) -> tuple[str, bytes]:
    """Genera un breve video animando alcune immagini generate dal prompt.
    Ritorna (content_type, bytes). Richiede qualche secondo (una richiesta di
    immagine per fotogramma)."""
    if not prompt or not prompt.strip():
        raise ImmagineError("descrizione del video mancante.")
    n = max(2, min(n_frame or config.VIDEO_NUM_FRAME, 8))
    larghezza, altezza = 768, 768

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        clip_paths: list[str] = []
        for i in range(n):
            # Seed diverso per ogni fotogramma: immagini coerenti col prompt ma
            # con qualche variazione, così il montaggio ha movimento/varietà.
            dati = _scarica_immagine(prompt, larghezza, altezza, seed=1000 + i)
            img_file = tmp_path / f"img_{i}.jpg"
            img_file.write_bytes(dati)

            clip_file = tmp_path / f"clip_{i}.mp4"
            # Effetto Ken Burns: leggero zoom-in su ogni immagine, ~2 secondi.
            durata_sec = 2
            fps = 25
            n_frame_clip = durata_sec * fps
            zoom = "zoompan=z='min(zoom+0.0015,1.15)':d={d}:s={w}x{h}:fps={fps}".format(
                d=n_frame_clip, w=larghezza, h=altezza, fps=fps
            )
            try:
                subprocess.run(
                    [
                        _ffmpeg_exe(), "-loop", "1", "-i", str(img_file),
                        "-vf", zoom, "-c:v", "libx264", "-t", str(durata_sec),
                        "-pix_fmt", "yuv420p", "-y", str(clip_file),
                    ],
                    capture_output=True, timeout=60, check=True,
                )
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                raise ImmagineError(f"non sono riuscito a creare il video dai fotogrammi: {exc}") from exc
            clip_paths.append(str(clip_file))

        if not clip_paths:
            raise ImmagineError("non sono riuscito a generare i fotogrammi del video.")

        # Monta i clip uno dopo l'altro (concat demuxer: affidabile).
        lista = tmp_path / "lista.txt"
        lista.write_text("".join(f"file '{p}'\n" for p in clip_paths), encoding="utf-8")
        uscita = tmp_path / "video.mp4"
        try:
            subprocess.run(
                [
                    _ffmpeg_exe(), "-f", "concat", "-safe", "0", "-i", str(lista),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    "-y", str(uscita),
                ],
                capture_output=True, timeout=90, check=True,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            raise ImmagineError(f"non sono riuscito a montare il video finale: {exc}") from exc

        return "video/mp4", uscita.read_bytes()
