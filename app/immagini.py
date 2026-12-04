"""Generazione di immagini e brevi video a partire da una descrizione testuale.

Immagini: Pollinations (https://pollinations.ai).
- Con POLLINATIONS_API_KEY (chiave gratuita da enter.pollinations.ai) si usa l'API
  completa: immagini grandi, modelli migliori, nessun logo.
- Senza chiave si usa il servizio anonimo: gratis ma a 768 px, con un piccolo logo
  "pollinations.ai" in un angolo e un limite di una richiesta ogni ~45 secondi.
  Il logo fa parte delle condizioni del servizio anonimo: non lo ritagliamo.

Video: i modelli di vero video generativo sono tutti a pagamento. Qui produciamo
comunque un vero file video partendo dalle immagini: generiamo alcune inquadrature
diverse della stessa scena e le montiamo in un mp4 16:9 con movimenti di camera
(zoom e panoramiche) e dissolvenze incrociate, con ffmpeg (incluso via
imageio-ffmpeg, nessuna dipendenza di sistema). È un video animato dalle immagini,
non un filmato con movimento reale: va spiegato con chiarezza.
"""
from __future__ import annotations

import logging
import re
import subprocess
import tempfile
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from . import config

log = logging.getLogger("jack.immagini")

TIMEOUT = 120
TENTATIVI = 3  # il generatore ogni tanto risponde 502/503: ritentiamo con pausa.
ATTESA_MAX = 50  # secondi massimi di attesa se il servizio chiede di aspettare.

# Dimensioni (larghezza, altezza) per formato: (con chiave, anonimo).
# Il servizio anonimo accetta al massimo 768x768 pixel di area, mantenendo le proporzioni.
FORMATI = {
    "quadrato": ((1024, 1024), (768, 768)),
    "orizzontale": ((1344, 768), (1024, 576)),
    "verticale": ((768, 1344), (576, 1024)),
}

# Se la descrizione non indica già uno stile (disegno, cartone, 3D...), puntiamo al
# fotorealismo: è quello che ci si aspetta da "genera un'immagine di ...".
_RE_STILE = re.compile(
    r"photo|realistic|photograph|cinematic|painting|illustration|cartoon|anime|drawing|sketch|"
    r"watercolor|3d render|render|pixel art|logo|icon|vector|comic|manga|oil on canvas|"
    r"fotorealist|disegno|illustrazione",
    re.I,
)
_SUFFISSO_REALISTICO = (
    ", photorealistic, real photograph shot on a full-frame DSLR camera, 35mm lens, "
    "natural lighting, sharp focus, realistic textures and skin, highly detailed, 8k"
)

# Inquadrature diverse per i fotogrammi del video: stessa scena, camera diversa.
INQUADRATURE = [
    "wide establishing shot",
    "medium shot from a slightly different angle",
    "close-up of the main subject",
    "low angle dramatic shot",
    "wide shot from the side, golden light",
    "detail shot, shallow depth of field",
    "aerial view from above",
    "back to a wide shot of the whole scene",
]


class ImmagineError(Exception):
    pass


def usa_chiave() -> bool:
    return bool(config.POLLINATIONS_API_KEY)


def arricchisci_prompt(prompt: str) -> str:
    """Aggiunge indicazioni di realismo se la descrizione non specifica uno stile."""
    prompt = prompt.strip()
    if _RE_STILE.search(prompt):
        return prompt
    return prompt + _SUFFISSO_REALISTICO


def dimensioni(formato: str = "quadrato") -> tuple[int, int]:
    con_chiave, anonimo = FORMATI.get(formato, FORMATI["quadrato"])
    return con_chiave if usa_chiave() else anonimo


def _url_classico(prompt: str, width: int, height: int, seed: int | None) -> str:
    base = config.POLLINATIONS_IMAGE_URL
    testo = urllib.parse.quote(prompt[:1500], safe="")
    params = {"width": width, "height": height, "nologo": "true", "model": "flux"}
    if seed is not None:
        params["seed"] = seed
    return f"{base}{testo}?{urllib.parse.urlencode(params)}"


def _url_con_chiave(prompt: str, width: int, height: int, seed: int | None) -> str:
    base = config.POLLINATIONS_GEN_URL
    testo = urllib.parse.quote(prompt[:1500], safe="")
    params: dict = {"width": width, "height": height}
    if config.POLLINATIONS_MODEL:
        params["model"] = config.POLLINATIONS_MODEL
    if seed is not None:
        params["seed"] = seed
    return f"{base}{testo}?{urllib.parse.urlencode(params)}"


def _attesa_richiesta(r: httpx.Response, predefinita: float) -> float:
    try:
        return min(float(r.headers.get("retry-after", predefinita)), ATTESA_MAX)
    except ValueError:
        return predefinita


def _scarica(url: str, headers: dict | None) -> bytes | None:
    """Scarica un'immagine con tentativi. Ritorna None se l'accesso è negato
    (chiave non valida / senza credito), così si può ripiegare sul servizio anonimo."""
    ultimo_errore = ""
    for tentativo in range(TENTATIVI):
        pausa = 2 * (tentativo + 1)
        try:
            r = httpx.get(url, headers=headers, timeout=TIMEOUT, follow_redirects=True)
        except httpx.RequestError as exc:
            ultimo_errore = f"problema di rete: {exc}"
            time.sleep(pausa)
            continue
        if r.status_code in (401, 402, 403):
            if headers:
                return None  # chiave non valida o senza credito: ripiega
            # Anonimo: 402 = limite di richieste, aspettiamo quanto richiesto.
            ultimo_errore = "troppe richieste ravvicinate al servizio gratuito"
            time.sleep(_attesa_richiesta(r, 20))
            continue
        if r.status_code == 429:
            ultimo_errore = "servizio gratuito molto richiesto"
            time.sleep(_attesa_richiesta(r, pausa))
            continue
        if r.status_code >= 500:
            ultimo_errore = f"errore {r.status_code} dal generatore"
            time.sleep(pausa)
            continue
        if r.status_code >= 400:
            raise ImmagineError(f"il generatore di immagini ha risposto con errore {r.status_code}.")
        if not r.content or not r.headers.get("content-type", "").startswith("image/"):
            ultimo_errore = "risposta non valida"
            time.sleep(pausa)
            continue
        return r.content
    raise ImmagineError(
        f"il generatore di immagini non è disponibile in questo momento ({ultimo_errore}): riprova tra poco."
    )


def _scarica_immagine(prompt: str, width: int, height: int, seed: int | None = None) -> bytes:
    if usa_chiave():
        dati = _scarica(
            _url_con_chiave(prompt, width, height, seed),
            {"Authorization": f"Bearer {config.POLLINATIONS_API_KEY}"},
        )
        if dati is not None:
            return dati
        log.warning("Pollinations: chiave rifiutata o senza credito, uso il servizio anonimo.")
        # Il servizio anonimo ha un tetto di 768 px di area.
        scala = (768 * 768 / (width * height)) ** 0.5
        if scala < 1:
            width, height = int(width * scala) // 8 * 8, int(height * scala) // 8 * 8
    dati = _scarica(_url_classico(prompt, width, height, seed), None)
    assert dati is not None
    return dati


def genera_immagine(prompt: str, formato: str = "quadrato") -> tuple[str, bytes]:
    """Genera una singola immagine. Ritorna (content_type, bytes)."""
    if not prompt or not prompt.strip():
        raise ImmagineError("descrizione dell'immagine mancante.")
    larghezza, altezza = dimensioni(formato)
    dati = _scarica_immagine(arricchisci_prompt(prompt), larghezza, altezza)
    tipo = "image/png" if dati[:8] == b"\x89PNG\r\n\x1a\n" else "image/webp" if dati[8:12] == b"WEBP" else "image/jpeg"
    return tipo, dati


def _ffmpeg_exe() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


# Movimenti di camera, uno per inquadratura (a rotazione). Tutti su un'immagine
# ingrandita 2x prima dello zoompan, altrimenti il movimento "balla" a pixel interi.
_MOVIMENTI = [
    # zoom in al centro
    "z='min(1.0+0.0016*on,1.2)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
    # panoramica da sinistra a destra, leggermente ingrandita
    "z='1.18':x='(iw-iw/zoom)*on/{d}':y='ih/2-(ih/zoom/2)'",
    # zoom out
    "z='max(1.2-0.0016*on,1.0)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
    # panoramica da destra a sinistra
    "z='1.18':x='(iw-iw/zoom)*(1-on/{d})':y='ih/2-(ih/zoom/2)'",
]


def _crea_clip(ffmpeg: str, img: Path, clip: Path, indice: int, durata: float, fps: int, w: int, h: int) -> None:
    n = int(durata * fps)
    movimento = _MOVIMENTI[indice % len(_MOVIMENTI)].format(d=n)
    filtro = (
        f"scale={w * 2}:{h * 2}:force_original_aspect_ratio=increase,crop={w * 2}:{h * 2},"
        f"zoompan={movimento}:d={n}:s={w}x{h}:fps={fps},format=yuv420p"
    )
    try:
        subprocess.run(
            [ffmpeg, "-loop", "1", "-i", str(img), "-vf", filtro, "-frames:v", str(n),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-y", str(clip)],
            capture_output=True, timeout=120, check=True,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise ImmagineError(f"non sono riuscito a creare il video dai fotogrammi: {exc}") from exc


def genera_video(prompt: str, n_frame: int | None = None) -> tuple[str, bytes]:
    """Genera un breve video 16:9: alcune inquadrature della stessa scena con
    movimenti di camera e dissolvenze. Ritorna (content_type, bytes)."""
    if not prompt or not prompt.strip():
        raise ImmagineError("descrizione del video mancante.")
    n = max(2, min(n_frame or config.VIDEO_NUM_FRAME, len(INQUADRATURE)))
    base = arricchisci_prompt(prompt)
    # Fotogramma del video: 16:9. Il servizio anonimo dà 1024x576; con chiave 1344x768.
    larg_img, alt_img = dimensioni("orizzontale")
    w, h = 1280, 720
    durata, dissolvenza, fps = 3.0, 0.8, 25
    ffmpeg = _ffmpeg_exe()

    def scarica(i: int) -> bytes:
        testo = f"{base}, {INQUADRATURE[i]}"
        return _scarica_immagine(testo, larg_img, alt_img, seed=2000 + i * 17)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        # Con la chiave non c'è il limite per IP: scarichiamo qualche fotogramma in parallelo.
        # Senza chiave il servizio ne accetta uno alla volta: in sequenza.
        if usa_chiave():
            with ThreadPoolExecutor(max_workers=3) as pool:
                immagini = list(pool.map(scarica, range(n)))
        else:
            immagini = [scarica(i) for i in range(n)]

        clip_paths: list[Path] = []
        for i, dati in enumerate(immagini):
            img_file = tmp_path / f"img_{i}.jpg"
            img_file.write_bytes(dati)
            clip_file = tmp_path / f"clip_{i}.mp4"
            _crea_clip(ffmpeg, img_file, clip_file, i, durata, fps, w, h)
            clip_paths.append(clip_file)

        uscita = tmp_path / "video.mp4"
        cmd = [ffmpeg]
        for c in clip_paths:
            cmd += ["-i", str(c)]
        # Catena di dissolvenze incrociate tra clip consecutivi.
        passo = durata - dissolvenza
        parti = []
        precedente = "[0:v]"
        for k in range(1, len(clip_paths)):
            etichetta = f"[v{k}]"
            parti.append(
                f"{precedente}[{k}:v]xfade=transition=fade:duration={dissolvenza}:offset={passo * k:.2f}{etichetta}"
            )
            precedente = etichetta
        # Le JPEG sono a intervallo colore "full": lo portiamo a "tv" così l'mp4 è
        # un normale yuv420p, riprodotto correttamente da tutti i browser e telefoni.
        parti.append(f"{precedente}scale=out_range=tv,format=yuv420p[finale]")
        cmd += ["-filter_complex", ";".join(parti), "-map", "[finale]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", "-y", str(uscita)]
        try:
            subprocess.run(cmd, capture_output=True, timeout=240, check=True)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            raise ImmagineError(f"non sono riuscito a montare il video finale: {exc}") from exc

        return "video/mp4", uscita.read_bytes()
