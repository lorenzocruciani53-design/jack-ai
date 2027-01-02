"""Modificare una foto che l'utente manda (o una creata prima): «togli il sole», «rendila invernale», «sfondo al
mare». Gratis con FLUX.2 [klein] su Cloudflare Workers AI (la stessa chiave della memoria per significato): parte
dalla foto e cambia solo quello che si chiede. Capisce l'italiano, risponde in 2-3 secondi. Da Plus in su, quando sul
server c'e' OPENAI_API_KEY, la fa un modello migliore (foto_top.py), coi crediti del piano.

Conta come una foto del piano (come «genera_immagine»): se non riesce, non conta."""
from __future__ import annotations

import base64
import io
import re

import httpx

from . import argini, config, foto_top, neuroni

MODELLO = "@cf/black-forest-labs/flux-2-klein-4b"
LATO_MASSIMO = 1024


class ErroreModifica(Exception):
    pass


def disponibile() -> bool:
    return bool(_gratuito() or foto_top.fila(modifica=True))


def _gratuito() -> bool:
    return bool(config.CLOUDFLARE_ACCOUNT_ID and config.CLOUDFLARE_API_TOKEN)


# «rendila invernale», «togli il sole», «cambia lo sfondo»: richieste di modifica, non domande sulla foto.
_RE_MODIFICA = re.compile(
    r"^\s*(?:(?:per favore|ti prego|puoi|potresti|riesci a)\s+)?(?:"
    r"modific\w*|cambi\w*|trasform\w*|rend\w*|fa(?:lla|llo|i)?\s+diventare|fa(?:lla|llo)\s+\w+|mett\w*|aggiung\w*|togli\w*|"
    r"tolg\w*|rimuov\w*|cancell\w*|elimin\w*|sostitu\w*|color\w*|ritocc\w*|sfoc\w*|schiarisc\w*|scurisc\w*|ingrand\w*|"
    r"sistema\w*|migliora\w*|restaura\w*|ravviva\w*)\b", re.I)


def vuole_modifica(testo) -> bool:
    """Il messaggio chiede di cambiare la foto (e non e' una domanda su cosa si vede)."""
    if not isinstance(testo, str):
        return False
    t = testo.strip()
    if not t or len(t) > 400 or t.endswith("?") and not re.match(r"^\s*(puoi|potresti|riesci)", t, re.I):
        return False
    if re.search(r"\b(?:formato|png|jpe?g|webp|heic|pdf|zip|mb|mega|megabyte|kb)\b", t, re.I):   # un file da convertire, non un disegno da rifare (file_allegati.py)
        return False
    return bool(_RE_MODIFICA.match(t))


def _prepara(dati: bytes) -> tuple[bytes, int, int]:
    """La foto a misura (lato massimo 1024, misure multiple di 16, come vuole il modello), in PNG."""
    try:
        img = argini.apri_foto(dati, LATO_MASSIMO)
    except argini.TroppoGrande as exc:
        raise ErroreModifica(f"Questa foto {exc}") from exc
    except Exception as exc:  # noqa: BLE001
        raise ErroreModifica("Non riesco ad aprire questa immagine.") from exc
    w, h = max(256, img.width // 16 * 16), max(256, img.height // 16 * 16)
    if (w, h) != img.size:
        img = img.resize((w, h))
    f = io.BytesIO()
    img.save(f, "PNG")
    return f.getvalue(), w, h


def modifica_top(dati: bytes, istruzioni: str, modello: str) -> tuple[str, bytes, int]:
    """(content_type, immagine modificata, crediti) col modello migliore. TopNonRiuscita se non risponde."""
    istruzioni = str(istruzioni or "").strip()[:4000]
    if not istruzioni:
        raise ErroreModifica("Dimmi cosa vuoi cambiare nella foto.")
    png, w, h = _prepara(dati)
    return foto_top.modifica(png, w, h, istruzioni, modello)


def modifica(dati: bytes, istruzioni: str) -> tuple[str, bytes]:
    """(content_type, immagine modificata)."""
    if not _gratuito():
        raise ErroreModifica("Modificare le foto non è ancora attivo su questo Jack.")
    istruzioni = str(istruzioni or "").strip()[:1500]
    if not istruzioni:
        raise ErroreModifica("Dimmi cosa vuoi cambiare nella foto.")
    png, w, h = _prepara(dati)
    url = f"https://api.cloudflare.com/client/v4/accounts/{config.CLOUDFLARE_ACCOUNT_ID}/ai/run/{MODELLO}"
    try:
        r = httpx.post(url, headers={"Authorization": f"Bearer {config.CLOUDFLARE_API_TOKEN}"}, timeout=120,
                       files={"prompt": (None, istruzioni), "input_image_0": ("foto.png", png, "image/png"),
                              "width": (None, str(w)), "height": (None, str(h))})
    except httpx.RequestError as exc:
        raise ErroreModifica("Il servizio per modificare le foto non risponde: riprova tra poco.") from exc
    if r.status_code == 429:
        raise ErroreModifica("Per oggi le modifiche gratuite delle foto sono finite: riprova domani.")
    try:
        risultato = (r.json().get("result") or {}).get("image")
    except ValueError:
        risultato = None
    if r.status_code != 200 or not risultato:
        raise ErroreModifica("Il servizio non è riuscito a modificare la foto: riprova o cambia la richiesta.")
    neuroni.segna_foto(letta=True)
    uscita = base64.b64decode(risultato)
    tipo = "image/png" if uscita[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
    return tipo, uscita
