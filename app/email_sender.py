"""Invio email per il recupero password, tramite l'API REST di Resend
(https://resend.com, gratis fino a 100 email al giorno / 3000 al mese).

Se RESEND_API_KEY non è impostata, invia_email solleva EmailError: il chiamante deve
mostrare un messaggio chiaro ("funzione non ancora configurata") invece di far
crashare la richiesta, come per gli altri servizi opzionali di questa app.
"""
from __future__ import annotations

import httpx

from . import config

RESEND_URL = "https://api.resend.com/emails"


class EmailError(Exception):
    pass


async def invia_email(destinatario: str, oggetto: str, corpo_html: str) -> None:
    if not config.RESEND_API_KEY:
        raise EmailError(
            "L'invio email non è configurato: serve una API key gratuita su resend.com "
            "nella variabile d'ambiente RESEND_API_KEY."
        )
    payload = {
        "from": config.RESEND_FROM_EMAIL,
        "to": [destinatario],
        "subject": oggetto,
        "html": corpo_html,
    }
    headers = {"Authorization": f"Bearer {config.RESEND_API_KEY}"}
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(RESEND_URL, json=payload, headers=headers)
    if r.status_code >= 400:
        raise EmailError(f"Invio email fallito ({r.status_code}): {r.text[:300]}")


async def invia_email_reset(destinatario: str, link: str) -> None:
    corpo_html = (
        f"<p>Hai chiesto di reimpostare la password del tuo account Jack.</p>"
        f'<p><a href="{link}">Clicca qui per scegliere una nuova password</a></p>'
        f"<p>Il link è valido per un'ora. Se non sei stato tu, ignora questa email.</p>"
    )
    await invia_email(destinatario, "Reimposta la tua password — Jack", corpo_html)
