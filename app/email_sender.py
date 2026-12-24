"""Invio email (recupero password e prova), con il primo servizio gratuito configurato:

1. Brevo (https://www.brevo.com, gratis 300 email al giorno): basta verificare il proprio
   indirizzo come mittente, NON serve un dominio. Funziona anche su Render gratuito.
   Variabili: BREVO_API_KEY, EMAIL_MITTENTE (l'indirizzo verificato su Brevo).
2. SMTP (es. Gmail con una "password per le app"): SMTP_HOST, SMTP_PORT, SMTP_USER,
   SMTP_PASSWORD, EMAIL_MITTENTE. Non va su Render gratuito (blocca le porte SMTP), va
   benissimo sul mini PC o sul PC.
3. Resend (RESEND_API_KEY): senza un dominio verificato consegna solo all'indirizzo di
   chi ha creato l'account Resend.

Se nessuno è configurato, invia_email solleva EmailError con un messaggio chiaro.
"""
from __future__ import annotations

import asyncio
import base64
import html
import os
import re
import smtplib
from email.message import EmailMessage
from email.utils import parseaddr

import httpx

from . import config, email_limiti
from .email_limiti import EmailError, TroppeEmail  # noqa: F401 - chi manda le cerca qui

RESEND_URL = "https://api.resend.com/emails"
BREVO_URL = "https://api.brevo.com/v3/smtp/email"


def _env(nome: str) -> str:
    return os.environ.get(nome, "").strip()


def servizio_configurato() -> str:
    """Nome del servizio che verra' usato, oppure "" se l'invio email non e' attivo."""
    if _env("BREVO_API_KEY") and _env("EMAIL_MITTENTE"):
        return "brevo"
    if _env("SMTP_HOST") and _env("SMTP_USER") and _env("SMTP_PASSWORD"):
        return "smtp"
    if config.RESEND_API_KEY:
        return "resend"
    return ""


def mittente() -> str:
    """L'indirizzo da cui partono le email di Jack ("" se l'invio non e' attivo)."""
    return (_env("EMAIL_MITTENTE") or _env("SMTP_USER") or parseaddr(config.RESEND_FROM_EMAIL or "")[1]).lower() if servizio_configurato() else ""


async def _brevo(destinatario: str, oggetto: str, corpo_html: str, allegati: list | None = None) -> None:
    payload = {
        "sender": {"name": config.SITE_NAME or "Jack", "email": _env("EMAIL_MITTENTE")},
        "to": [{"email": destinatario}],
        "subject": oggetto,
        "htmlContent": corpo_html,
    }
    if allegati:
        payload["attachment"] = [{"name": n, "content": base64.b64encode(d).decode()} for n, d in allegati]
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(BREVO_URL, json=payload, headers={"api-key": _env("BREVO_API_KEY"), "accept": "application/json"})
    if r.status_code >= 400:
        raise EmailError(f"Invio email fallito ({r.status_code}): {r.text[:300]}", r.status_code)


def _smtp_sincrono(destinatario: str, oggetto: str, corpo_html: str, allegati: list | None = None) -> None:
    msg = EmailMessage()
    msg["From"] = f"{config.SITE_NAME or 'Jack'} <{_env('EMAIL_MITTENTE') or _env('SMTP_USER')}>"
    msg["To"] = destinatario
    msg["Subject"] = oggetto
    msg.set_content("Apri questa email con un programma che mostra l'HTML.")
    msg.add_alternative(corpo_html, subtype="html")
    for nome, dati in allegati or []:
        msg.add_attachment(dati, maintype="application", subtype="octet-stream", filename=nome)
    porta = int(_env("SMTP_PORT") or "587")
    try:
        if porta == 465:
            with smtplib.SMTP_SSL(_env("SMTP_HOST"), porta, timeout=20) as s:
                s.login(_env("SMTP_USER"), _env("SMTP_PASSWORD"))
                s.send_message(msg)
        else:
            with smtplib.SMTP(_env("SMTP_HOST"), porta, timeout=20) as s:
                s.starttls()
                s.login(_env("SMTP_USER"), _env("SMTP_PASSWORD"))
                s.send_message(msg)
    except (smtplib.SMTPException, OSError) as exc:
        raise EmailError(f"Invio email fallito: {exc}") from exc


async def _resend(destinatario: str, oggetto: str, corpo_html: str, allegati: list | None = None) -> None:
    payload = {"from": config.RESEND_FROM_EMAIL, "to": [destinatario], "subject": oggetto, "html": corpo_html}
    if allegati:
        payload["attachments"] = [{"filename": n, "content": base64.b64encode(d).decode()} for n, d in allegati]
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(RESEND_URL, json=payload, headers={"Authorization": f"Bearer {config.RESEND_API_KEY}"})
    if r.status_code >= 400:
        raise EmailError(f"Invio email fallito ({r.status_code}): {r.text[:300]}", r.status_code)


async def invia_email(destinatario: str, oggetto: str, corpo_html: str, allegati: list | None = None) -> None:
    """allegati: [(nome_file, bytes)], facoltativi. Ogni email prende un posto tra quelle del giorno: se non l'ha gia' preso chi chiama
    (with email_limiti.posto(genere, ...)), conta come un avviso di sicurezza."""
    from . import ambiente_prova
    if not ambiente_prova.email_permessa(destinatario):  # Jack di prova: solo verso EMAIL_PROVA, le altre nei log
        ambiente_prova.scrivi_email_nei_log(destinatario, oggetto, corpo_html)
        return
    servizio = servizio_configurato()
    if not servizio:
        raise EmailError(
            "L'invio delle email non è ancora attivo: serve una chiave gratuita di Brevo "
            "(BREVO_API_KEY ed EMAIL_MITTENTE nelle impostazioni del server)."
        )
    with email_limiti.posto("avviso", destinatario):
        try:
            if servizio == "brevo":
                await _brevo(destinatario, oggetto, corpo_html, allegati)
            elif servizio == "smtp":
                await asyncio.to_thread(_smtp_sincrono, destinatario, oggetto, corpo_html, allegati)
            else:
                await _resend(destinatario, oggetto, corpo_html, allegati)
        except httpx.HTTPError as exc:  # il servizio non risponde: per chi chiama e' un'email non partita come le altre
            _segnala_guasto(type(exc).__name__)
            mai_partita = isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout))
            raise EmailError(f"Invio email fallito: {type(exc).__name__}", forse=not mai_partita) from exc
        except EmailError as exc:
            if exc.stato != 400:  # 400: quell'indirizzo non va bene, non e' un guasto
                _segnala_guasto(f"il servizio ha risposto {exc.stato}" if exc.stato else "il servizio non l'ha presa")
            raise


def _segnala_guasto(cosa: str) -> None:
    """Se le email smettono di partire (chiave scaduta, credito finito) nessuno si iscrive piu': chi gestisce Jack lo deve sapere."""
    from . import sentinella
    sentinella.segnala("email", cosa)


def senza_link(nome: str) -> str:
    """Un nome scelto da una persona (il suo, quello del Team) dentro un'email mandata a un'altra: se e' l'indirizzo di un sito, il
    programma di posta non lo fa diventare un link."""
    return re.sub(r"(?<=\w)([.:/@。．｡]+)(?=\w\w)(?!lli\b)", r"\1 ", str(nome or ""))  # «S.r.l.» e «F.lli» restano come sono


def _pagina(titolo: str, testo: str, link: str = "", testo_link: str = "", righe: list[str] | None = None,
            nota: str = "") -> str:
    """Email semplice: titolo, testo, eventuale elenco di righe (gia' sicure), bottone e nota in piccolo."""
    bottone = (
        f'<p style="margin:28px 0"><a href="{link}" style="background:#1f1f1f;color:#fff;text-decoration:none;'
        f'padding:12px 22px;border-radius:999px;font-weight:600;display:inline-block">{testo_link}</a></p>'
        if link else ""
    )
    elenco = ("<ul style=\"padding-left:20px;margin:14px 0\">" + "".join(f'<li style="margin:6px 0">{r}</li>' for r in righe)
              + "</ul>") if righe else ""
    piccola = f'<p style="color:#555;font-size:13px">{nota}</p>' if nota else ""
    return (
        '<div style="font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:480px;margin:0 auto;'
        'padding:28px;color:#1f1f1f;line-height:1.5">'
        f'<h2 style="margin:0 0 12px">{titolo}</h2><p>{testo}</p>{elenco}{bottone}{piccola}'
        '<p style="color:#777;font-size:13px">Jack</p></div>'
    )


def sicuro(testo) -> str:
    """Testo dell'utente (nomi, email) dentro un'email: niente HTML."""
    return html.escape(str(testo or ""), quote=True)


async def invia_codice(destinatario: str, cosa: str, codice: str, minuti: int) -> None:
    """Il codice a sei cifre per confermare un cambio importante (cosa: «cambiare la password»)."""
    corpo = _pagina(
        f"Il tuo codice: {codice}",
        f"Hai chiesto di {cosa} del tuo account Jack. Scrivi questo codice in Jack per confermare: vale {minuti} minuti.",
        nota="Se non sei stato tu, non scrivere il codice da nessuna parte e cambia la password: qualcuno potrebbe "
             "conoscerla. Nessuno di Jack ti chiederà mai questo codice.",
    )
    await invia_email(destinatario, f"{codice} è il tuo codice per {cosa} — Jack", corpo)


async def invia_avviso(destinatario: str, oggetto: str, titolo: str, testo: str, righe: list[str] | None = None,
                       link: str = "", testo_link: str = "", nota: str = "") -> None:
    """Avvisi del servizio: sicurezza dell'account, abbonamento, recesso. testo e righe sono gia' sicuri."""
    await invia_email(destinatario, f"{oggetto} — Jack", _pagina(titolo, testo, link, testo_link, righe, nota))


_COMPITI: set = set()


def in_sottofondo(coro) -> None:
    """Manda un'email senza far aspettare nessuno: se l'invio non e' attivo o non riesce, si annota e basta
    (un avviso che non parte non deve mai bloccare un cambio di password o un pagamento)."""
    if not servizio_configurato():
        coro.close()
        return

    async def sicuro_():
        try:
            await coro
        except Exception as exc:  # noqa: BLE001
            print(f"[email] avviso non inviato: {exc!r}")

    try:
        compito = asyncio.get_running_loop().create_task(sicuro_())
    except RuntimeError:
        coro.close()
        return
    _COMPITI.add(compito)
    compito.add_done_callback(_COMPITI.discard)


async def invia_email_reset(destinatario: str, link: str) -> None:
    corpo = _pagina(
        "Reimposta la password",
        "Hai chiesto di reimpostare la password del tuo account Jack. Il link vale un'ora; "
        "se non sei stato tu, ignora questa email.",
        link, "Scegli una nuova password",
    )
    await invia_email(destinatario, "Reimposta la tua password — Jack", corpo)


async def invia_email_conferma(destinatario: str, link: str, cambio: bool = False) -> None:
    if cambio:
        corpo = _pagina(
            "Conferma la tua nuova email",
            "Hai chiesto di usare questo indirizzo per il tuo account Jack. Apri il link entro 24 ore "
            "e da quel momento entrerai con questa email. Se non sei stato tu, ignora questo messaggio.",
            link, "Conferma l'email",
        )
        await invia_email(destinatario, "Conferma la tua nuova email — Jack", corpo)
        return
    corpo = _pagina(
        "Benvenuto in Jack",
        "Manca solo un passo: conferma che questa email è tua. Il link vale 24 ore. "
        "Se non hai creato tu l'account, ignora questo messaggio: senza conferma non si attiva.",
        link, "Conferma l'email",
    )
    await invia_email(destinatario, "Conferma la tua email — Jack", corpo)


async def invia_email_prova(destinatario: str) -> None:
    corpo = _pagina(
        "L'email di recupero funziona",
        "Questa è una prova: se un giorno dimentichi la password, il link per reimpostarla arriverà qui.",
    )
    await invia_email(destinatario, "Prova email di recupero — Jack", corpo)
