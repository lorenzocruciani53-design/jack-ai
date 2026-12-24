"""Generazione di immagini e brevi video a partire da una descrizione testuale.
(Il modulo immagini.py, con lo stesso nome di un tempo, ora rimpicciolisce le foto allegate.)

Il modello lo sceglie il piano dell'utente (piani.prenota_foto / piani.prenota_video): vuoto =
quello predefinito, gratuito.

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
import os
import re
import subprocess
import tempfile
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from . import config, neuroni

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
_PREFISSO_REALISTICO = "Documentary photograph, Nikon D850, 50mm lens, "
_SUFFISSO_REALISTICO = (
    ", RAW photo, real-world candid photograph, natural light, shallow depth of field, "
    "natural film grain, true-to-life muted colors, slightly imperfect, real dust and "
    "reflections, high resolution, unedited, not an illustration, not a painting, not CGI"
)

# Inquadrature diverse per i video con più fotogrammi: stessa scena, camera diversa.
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


# Opere da dipingere in Paint (pc_disegna_testo): la descrizione del soggetto la scrive il modello, qui si aggiunge
# la mano dell'artista. Ogni stile contiene una parola di stile (painting, drawing...) cosi' arricchisci_prompt non
# la trasforma in una foto; in coda le regole per un'opera che si ricopia bene col mouse: forme leggibili, tutta la
# superficie dipinta, niente scritte, firme, cornici o bordi bianchi.
STILI_ARTE = {
    "automatico": "fine art painting by a master painter, expressive professional brushwork, rich harmonious color",
    "olio": ("museum-quality oil painting on canvas in the tradition of the great masters, rich layered glazes, "
             "confident visible brushwork, luminous chiaroscuro"),
    "acquerello": ("professional watercolor painting, transparent luminous washes, soft wet-on-wet gradients, crisp "
                   "deliberate edges, granulating pigments"),
    "impressionismo": ("impressionist oil painting, broken color, lively textured brushstrokes, vibrant natural "
                       "light, plein air atmosphere"),
    "illustrazione": ("high-end editorial illustration, refined shapes, sophisticated shading, polished professional "
                      "finish, award-winning illustrator"),
    "concept_art": ("cinematic digital painting, concept art of a top film studio, epic atmosphere, volumetric light, "
                    "matte painting quality"),
    "carboncino": ("expressive charcoal and graphite drawing, masterful academic draftsmanship, dramatic value "
                   "contrast, subtle hatching, monochrome"),
    "pop_art": "bold pop art illustration, flat saturated colors, strong black outlines, graphic composition",
    "anime": "high quality anime key visual illustration, clean cel shading, vibrant colors, detailed background art",
    "fotografia": "",  # foto realistica: ci pensa arricchisci_prompt
}
_REGOLE_ARTE = (", masterpiece, clear focal point, balanced composition, expert control of light and values, "
                "harmonious palette, clean readable shapes, artwork filling the entire frame edge to edge, "
                "no text, no letters, no signature, no watermark, no frame, no border")


def prompt_artistico(descrizione: str, stile: str = "") -> str:
    """Il prompt per un'opera da dipingere: soggetto (dal modello) + stile + regole da artista."""
    descrizione = re.sub(r"\s+", " ", str(descrizione or "")).strip().rstrip(".")
    if not descrizione:
        raise ImmagineError("manca la descrizione di cosa dipingere.")
    stile = str(stile or "automatico").strip().lower().replace(" ", "_")
    tocco = STILI_ARTE.get(stile, STILI_ARTE["automatico"])
    if not tocco:
        return descrizione
    return f"{tocco}. {descrizione}{_REGOLE_ARTE}"


class ImmagineError(Exception):
    pass


# Le opere da dipingere si creano coi modelli di Workers AI: seguono lo stile richiesto e non mettono loghi.
# Costano «neuroni» della quota gratuita di 10.000 al giorno, la stessa di modifica foto e memoria (prezzi del
# 14/12/2026 per un'opera 1344x768): Lucid Origin ~3.000 (bellissimo ma 3 al giorno per TUTTI: no), FLUX.2 klein
# 9B ~1.370 (no), FLUX.2 klein 4B ~100, FLUX.1 schnell ~57. Si prova nell'ordine. Senza Workers AI si usa
# Pollinations solo con la chiave: il servizio anonimo mette il suo logo, e Jack lo dipingerebbe in Paint.
MODELLI_OPERA = ("@cf/black-forest-labs/flux-2-klein-4b", "@cf/black-forest-labs/flux-1-schnell")


def _con_proporzioni(dati: bytes, rapporto: float) -> tuple[str, bytes]:
    """L'opera con le proporzioni chieste (schnell le fa sempre quadrate): si ritaglia al centro."""
    import io
    from PIL import Image
    img = Image.open(io.BytesIO(dati))
    if abs(img.width / img.height - rapporto) < 0.03:
        return ("image/png" if dati[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"), dati
    if img.width / img.height > rapporto:
        nuova = int(img.height * rapporto)
        img = img.crop(((img.width - nuova) // 2, 0, (img.width + nuova) // 2, img.height))
    else:
        nuova = int(img.width / rapporto)
        img = img.crop((0, (img.height - nuova) // 2, img.width, (img.height + nuova) // 2))
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "PNG")
    return "image/png", buf.getvalue()


def _cloudflare(prompt: str, larghezza: int, altezza: int) -> tuple[str, bytes] | None:
    """Un'immagine coi modelli gratuiti di Workers AI (MODELLI_OPERA). None se non c'e' o non risponde."""
    import base64
    if not (config.CLOUDFLARE_ACCOUNT_ID and config.CLOUDFLARE_API_TOKEN) or not neuroni.basta_per(MODELLI_OPERA[0]):
        return None
    base = f"https://api.cloudflare.com/client/v4/accounts/{config.CLOUDFLARE_ACCOUNT_ID}/ai/run/"
    intestazioni = {"Authorization": f"Bearer {config.CLOUDFLARE_API_TOKEN}"}
    for modello in MODELLI_OPERA:
        try:
            if "flux-2" in modello:  # i FLUX.2 vogliono il modulo «multipart»; schnell vuole JSON
                r = httpx.post(base + modello, headers=intestazioni, timeout=TIMEOUT, files={
                    "prompt": (None, prompt), "width": (None, str(larghezza)), "height": (None, str(altezza))})
            else:
                r = httpx.post(base + modello, headers=intestazioni, timeout=TIMEOUT, json={"prompt": prompt})
            immagine = (r.json().get("result") or {}).get("image") if r.status_code == 200 else None
        except (httpx.RequestError, ValueError) as exc:
            log.warning("Immagine con %s: %s", modello, exc)
            continue
        if immagine:
            neuroni.segna_foto()
            return _con_proporzioni(base64.b64decode(immagine), larghezza / altezza)
        log.warning("Immagine con %s: risposta %s", modello, r.status_code)
    return None


def genera_opera(prompt: str, formato: str = "orizzontale") -> tuple[str, bytes]:
    """Un'opera per pc_disegna_testo. Ritorna (content_type, bytes)."""
    if not prompt or not prompt.strip():
        raise ImmagineError("descrizione dell'opera mancante.")
    prompt = arricchisci_prompt(prompt)[:2000]
    larghezza, altezza = FORMATI.get(formato, FORMATI["orizzontale"])[0]
    fatta = _cloudflare(prompt, larghezza, altezza)
    if fatta:
        return fatta
    if usa_chiave():  # come prima: con la chiave, il modello predefinito di Pollinations (niente logo da dipingere)
        dati = _scarica_immagine(prompt, larghezza, altezza)
        return ("image/png" if dati[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"), dati
    raise ImmagineError("per oggi le opere gratuite da dipingere sono finite: si riparte domani.")


# Foto standard in chat: prima coi modelli gratuiti di Workers AI (piu' belle e senza logo), ma solo fino a
# FOTO_CLOUDFLARE_AL_GIORNO al giorno per tutto Jack: la quota gratuita (10.000 «neuroni», ~100 a foto) serve
# anche a modifica foto, memoria e opere per Paint. Poi il servizio anonimo di Pollinations, gratuito.
# MAI la chiave Pollinations per le foto standard: con la chiave si pagano (anche quelle del Gratis).
FOTO_CLOUDFLARE_AL_GIORNO = int(os.environ.get("FOTO_CLOUDFLARE_AL_GIORNO", "40") or 0)
_CLOUDFLARE_OGGI = {"giorno": "", "fatte": 0}


def _prendi_foto_cloudflare() -> bool:
    oggi = time.strftime("%Y-%m-%d")
    if _CLOUDFLARE_OGGI["giorno"] != oggi:
        _CLOUDFLARE_OGGI.update(giorno=oggi, fatte=0)
    if _CLOUDFLARE_OGGI["fatte"] >= FOTO_CLOUDFLARE_AL_GIORNO:
        return False
    _CLOUDFLARE_OGGI["fatte"] += 1
    return True


class TopNonRiuscita(ImmagineError):
    """La foto top (modello a pagamento) non e' venuta: chi chiama la rifa' standard, senza farla pagare."""


def usa_chiave() -> bool:
    return bool(config.POLLINATIONS_API_KEY)


def arricchisci_prompt(prompt: str) -> str:
    """Aggiunge indicazioni di realismo se la descrizione non specifica uno stile."""
    prompt = prompt.strip()
    if _RE_STILE.search(prompt):
        return prompt
    return _PREFISSO_REALISTICO + prompt + _SUFFISSO_REALISTICO


def dimensioni(formato: str = "quadrato") -> tuple[int, int]:
    con_chiave, anonimo = FORMATI.get(formato, FORMATI["quadrato"])
    return con_chiave if usa_chiave() else anonimo


def _url_classico(prompt: str, width: int, height: int, seed: int | None) -> str:
    base = config.POLLINATIONS_IMAGE_URL
    testo = urllib.parse.quote(prompt[:1500], safe="")
    # Niente «nologo»: nell'uso anonimo il logo fa parte delle condizioni del servizio (vedi in cima al file).
    params = {"width": width, "height": height, "model": "flux"}
    if seed is not None:
        params["seed"] = seed
    return f"{base}{testo}?{urllib.parse.urlencode(params)}"


def _url_con_chiave(prompt: str, width: int, height: int, seed: int | None, modello: str = "") -> str:
    base = config.POLLINATIONS_GEN_URL
    testo = urllib.parse.quote(prompt[:1500], safe="")
    params: dict = {"width": width, "height": height}
    if modello or config.POLLINATIONS_MODEL:
        params["model"] = modello or config.POLLINATIONS_MODEL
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


def _scarica_immagine(prompt: str, width: int, height: int, seed: int | None = None, modello: str = "") -> bytes:
    if usa_chiave():
        dati = _scarica(
            _url_con_chiave(prompt, width, height, seed, modello),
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


def modelli_in_fila(modello: str) -> list[str]:
    """«nanobanana, seedream» -> ["nanobanana", "seedream"]: i modelli da provare in ordine."""
    return [m.strip() for m in (modello or "").split(",") if m.strip()]


def genera_immagine(prompt: str, formato: str = "quadrato", modello: str = "") -> tuple[str, bytes]:
    """Genera una singola immagine. Ritorna (content_type, bytes).
    Con `modello` (foto top, a pagamento): solo con la chiave; se non viene, TopNonRiuscita (mai una standard
    fatta passare per top). Senza: foto standard gratuita (Workers AI, poi Pollinations anonimo)."""
    if not prompt or not prompt.strip():
        raise ImmagineError("descrizione dell'immagine mancante.")
    if modello:
        if not usa_chiave():
            raise TopNonRiuscita("foto top non disponibili")
        larghezza, altezza = dimensioni(formato)
        dati = None
        # FOTO_MODELLO_TOP puo' essere una fila («nanobanana,seedream,gptimage»): se il primo non risponde si passa al
        # successivo; se non risponde nessuno, la foto standard gratuita (e non si paga).
        for uno in modelli_in_fila(modello):
            dati = _scarica(_url_con_chiave(arricchisci_prompt(prompt), larghezza, altezza, None, uno),
                            {"Authorization": f"Bearer {config.POLLINATIONS_API_KEY}"})
            if dati is not None:
                break
            log.warning("Foto top: %s non ha risposto, provo il prossimo.", uno)
        if dati is None:
            raise TopNonRiuscita("il modello delle foto top non ha risposto (chiave senza credito?)")
    else:
        con_chiave, anonimo = FORMATI.get(formato, FORMATI["quadrato"])
        fatta = _cloudflare(arricchisci_prompt(prompt)[:2000], *con_chiave) if _prendi_foto_cloudflare() else None
        if fatta:
            return fatta
        dati = _scarica(_url_classico(arricchisci_prompt(prompt), *anonimo, None), None)
        assert dati is not None
    tipo = "image/png" if dati[:8] == b"\x89PNG\r\n\x1a\n" else "image/webp" if dati[8:12] == b"WEBP" else "image/jpeg"
    return tipo, dati


def _ffmpeg_exe() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


# Movimenti di camera (z = zoom, x/y = posizione). {d} = numero di fotogrammi del clip.
# Tutti su un'immagine ingrandita 2x prima dello zoompan, altrimenti il movimento
# "balla" a pixel interi.
_MOVIMENTI = [
    # avvicinamento lento al centro
    "z='1.0+0.22*on/{d}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
    # panoramica da sinistra a destra, leggermente ingrandita
    "z='1.2':x='(iw-iw/zoom)*on/{d}':y='ih/2-(ih/zoom/2)'",
    # allontanamento
    "z='1.22-0.22*on/{d}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
    # panoramica da destra a sinistra
    "z='1.2':x='(iw-iw/zoom)*(1-on/{d})':y='ih/2-(ih/zoom/2)'",
    # avvicinamento con deriva verso l'alto a destra
    "z='1.0+0.25*on/{d}':x='(iw-iw/zoom)*on/{d}':y='(ih-ih/zoom)*(1-on/{d})'",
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
            capture_output=True, timeout=180, check=True,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise ImmagineError(f"non sono riuscito a creare il video dall'immagine: {exc}") from exc


def _video_vero(prompt: str, modello: str = "", secondi: int | None = None) -> bytes | None:
    """Video generativo vero (movimento reale) tramite un modello a pagamento di
    Pollinations. Ritorna None se non configurato o se non va a buon fine (chiave
    rifiutata, credito esaurito...): in quel caso si ripiega sul video animato."""
    modello = modello or config.POLLINATIONS_VIDEO_MODEL
    if not (usa_chiave() and modello):
        return None
    testo = urllib.parse.quote(arricchisci_prompt(prompt)[:1500], safe="")
    params = {
        "model": modello,
        "duration": secondi or config.VIDEO_DURATA_SECONDI,
        "aspectRatio": "16:9",
    }
    url = f"{config.POLLINATIONS_VIDEO_URL}{testo}?{urllib.parse.urlencode(params)}"
    try:
        r = httpx.get(
            url, headers={"Authorization": f"Bearer {config.POLLINATIONS_API_KEY}"},
            timeout=420, follow_redirects=True,
        )
    except httpx.RequestError as exc:
        log.warning("Pollinations video: errore di rete (%s), uso il video animato.", exc)
        return None
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("video/") or len(r.content) < 5000:
        log.warning("Pollinations video: risposta %s, uso il video animato.", r.status_code)
        return None
    return r.content


def genera_video(prompt: str, n_frame: int | None = None, modello: str = "",
                 secondi: int | None = None) -> tuple[str, bytes, bool]:
    """Genera un breve video. Ritorna (content_type, bytes, e_video_vero).

    - Con POLLINATIONS_API_KEY + POLLINATIONS_VIDEO_MODEL prova un video generativo
      vero (movimento reale; a pagamento).
    - Altrimenti (o se fallisce) anima un'immagine con movimenti di camera. Con
      n_frame > 1 monta più inquadrature con stacchi dal nero (non dissolvenze
      incrociate: tra soggetti diversi sembrerebbe una trasformazione)."""
    if not prompt or not prompt.strip():
        raise ImmagineError("descrizione del video mancante.")

    vero = _video_vero(prompt, modello, secondi)
    if vero is not None:
        return "video/mp4", vero, True

    n = max(1, min(n_frame or config.VIDEO_NUM_FRAME, len(INQUADRATURE)))
    base = arricchisci_prompt(prompt)
    larg_img, alt_img = dimensioni("orizzontale")
    w, h, fps = 1280, 720, 25
    # Un solo fotogramma: clip più lungo (nessun montaggio). Più fotogrammi: clip brevi.
    durata = float(secondi or 9) if n == 1 else 3.2
    stacco = 0.6
    ffmpeg = _ffmpeg_exe()

    def scarica(i: int) -> bytes:
        testo = base if n == 1 else f"{base}, {INQUADRATURE[i]}"
        return _scarica_immagine(testo, larg_img, alt_img, seed=2000 + i * 17)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        if n > 1 and usa_chiave():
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
        passo = durata - stacco
        parti = []
        precedente = "[0:v]"
        for k in range(1, len(clip_paths)):
            etichetta = f"[v{k}]"
            parti.append(
                f"{precedente}[{k}:v]xfade=transition=fadeblack:duration={stacco}:offset={passo * k:.2f}{etichetta}"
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

        return "video/mp4", uscita.read_bytes(), False
