"""Pagamenti dei crediti extra con Stripe (pagina di pagamento di Stripe: Jack non vede mai la carta).

Come funziona:
1. Impostazioni › Piano › «Compra»: il server crea una pagina di pagamento Stripe (Checkout) col prezzo del
   pacchetto deciso QUI (mai quello mandato dal browser) e chi lo compra nei metadati.
2. L'utente paga sulla pagina di Stripe (carta, Apple Pay, Google Pay... quelli accesi nella dashboard).
3. Stripe avvisa Jack (webhook /api/pagamenti/stripe, firmato): i crediti extra si aggiungono.
   Anche al ritorno sulla chat Jack chiede a Stripe se il pagamento e' andato: cosi' funziona anche se il
   webhook tarda. I crediti si aggiungono una volta sola per pagamento (crediti.accredita_pagamento).

Da impostare sul server: STRIPE_SECRET_KEY (sk_test_... per provare, sk_live_... per i soldi veri) e
STRIPE_WEBHOOK_SECRET (whsec_..., dalla dashboard Stripe › Webhook, evento checkout.session.completed).
Senza STRIPE_SECRET_KEY i pacchetti restano «In arrivo».
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import os
import time

import httpx

from . import config, crediti, piani, users

API = "https://api.stripe.com/v1"
TOLLERANZA_FIRMA = 300  # secondi: un avviso piu' vecchio e' un tentativo di riusarlo
_trasporto = None  # nei test: un httpx.MockTransport al posto di Stripe


class PagamentoError(Exception):
    pass


def attivi() -> bool:
    return bool(os.environ.get("STRIPE_SECRET_KEY", "").strip())


async def _stripe(metodo: str, percorso: str, dati: dict | None = None) -> dict:
    chiave = os.environ.get("STRIPE_SECRET_KEY", "").strip()
    if not chiave:
        raise PagamentoError("I pagamenti non sono ancora attivi.")
    try:
        async with httpx.AsyncClient(base_url=API, timeout=20, transport=_trasporto) as client:
            r = await client.request(metodo, percorso, data=dati, headers={"Authorization": f"Bearer {chiave}"})
    except httpx.HTTPError as exc:
        raise PagamentoError("Stripe non risponde: riprova tra poco.") from exc
    if r.status_code >= 400:
        try:
            dettaglio = r.json().get("error", {}).get("message", "")
        except ValueError:
            dettaglio = r.text[:200]
        print(f"[pagamenti] Stripe {r.status_code}: {dettaglio}")
        raise PagamentoError("Il pagamento non è partito: riprova tra poco.")
    return r.json()


def _indirizzo(base: str) -> str:
    return (os.environ.get("SITE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or base or config.SITE_URL).rstrip("/")


async def crea_pagamento(username: str, indice: int, base: str = "") -> str:
    """Crea la pagina di pagamento Stripe per un pacchetto di crediti extra. Ritorna l'indirizzo dove andare."""
    if not attivi():
        raise PagamentoError("I pagamenti non sono ancora attivi.")
    if isinstance(indice, bool) or not isinstance(indice, int) or not 0 <= indice < len(crediti.PACCHETTI):
        raise PagamentoError("Pacchetto non valido.")
    if await asyncio.to_thread(piani.piano_di, username) == "gratis":
        raise PagamentoError("I crediti extra sono da Plus in su.")
    pacchetto = crediti.PACCHETTI[indice]
    quanti = pacchetto["crediti"]
    sito = _indirizzo(base)
    dati = {
        "mode": "payment",
        "locale": "it",
        "line_items[0][quantity]": "1",
        "line_items[0][price_data][currency]": "eur",
        "line_items[0][price_data][unit_amount]": str(pacchetto["centesimi"]),
        "line_items[0][price_data][product_data][name]": f"Jack · {quanti:,} crediti extra".replace(",", "."),
        "line_items[0][price_data][product_data][description]": "Non scadono. Si usano quando i crediti del piano sono finiti.",
        "metadata[username]": username,
        "metadata[crediti]": str(quanti),
        "payment_intent_data[metadata][username]": username,
        "payment_intent_data[metadata][crediti]": str(quanti),
        "success_url": f"{sito}/chat?crediti=ok&sessione={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{sito}/chat?crediti=annullato",
    }
    profilo = await asyncio.to_thread(users.ottieni_utente, username)
    email = (profilo or {}).get("email") or ""
    if "@" in email:
        dati["customer_email"] = email  # Stripe le manda la ricevuta
    sessione = await _stripe("POST", "/checkout/sessions", dati)
    if not sessione.get("url"):
        raise PagamentoError("Il pagamento non è partito: riprova tra poco.")
    return sessione["url"]


def _pacchetto_valido(sessione: dict) -> int:
    """Crediti del pagamento, solo se corrispondono davvero a un pacchetto e al suo prezzo (euro)."""
    try:
        quanti = int((sessione.get("metadata") or {}).get("crediti") or 0)
    except (TypeError, ValueError):
        return 0
    for p in crediti.PACCHETTI:
        if (p["crediti"] == quanti and sessione.get("amount_total") == p["centesimi"]
                and str(sessione.get("currency") or "").lower() == "eur"):
            return quanti
    return 0


def accredita(sessione: dict) -> tuple[str, int, bool, int] | None:
    """Da una sessione di Checkout pagata: (utente, crediti, aggiunti adesso?, totale extra). None se non e' pagata
    o non torna (pacchetto o prezzo sbagliati)."""
    if sessione.get("payment_status") != "paid":
        return None
    username = str((sessione.get("metadata") or {}).get("username") or "")
    quanti = _pacchetto_valido(sessione)
    if not username or not quanti or not sessione.get("id"):
        print(f"[pagamenti] sessione {sessione.get('id')} pagata ma non riconosciuta: controllala in Stripe")
        return None
    aggiunti, totale = crediti.accredita_pagamento(username, quanti, str(sessione["id"]))
    return username, quanti, aggiunti, totale


async def conferma(username: str, id_sessione: str) -> dict:
    """Al ritorno dalla pagina di pagamento: Jack chiede a Stripe com'e' andata (non si fida dell'indirizzo)."""
    if not id_sessione.startswith("cs_") or len(id_sessione) > 300:
        raise PagamentoError("Pagamento non trovato.")
    sessione = await _stripe("GET", f"/checkout/sessions/{id_sessione}")
    if str((sessione.get("metadata") or {}).get("username") or "") != username:
        raise PagamentoError("Pagamento non trovato.")
    esito = await asyncio.to_thread(accredita, sessione)
    if not esito:
        return {"pagato": False}
    _, quanti, _, totale = esito
    return {"pagato": True, "crediti": quanti, "extra": totale}


def firma_valida(corpo: bytes, intestazione: str, segreto: str, adesso: float | None = None) -> bool:
    """Controllo della firma di Stripe (intestazione Stripe-Signature: t=...,v1=...)."""
    if not segreto or not intestazione:
        return False
    parti = [x.split("=", 1) for x in intestazione.split(",") if "=" in x]
    tempi = [v for k, v in parti if k.strip() == "t"]
    firme = [v.strip() for k, v in parti if k.strip() == "v1"]
    if not tempi or not firme:
        return False
    try:
        quando = int(tempi[0])
    except ValueError:
        return False
    if abs((adesso or time.time()) - quando) > TOLLERANZA_FIRMA:
        return False
    attesa = hmac.new(segreto.encode(), f"{quando}.".encode() + corpo, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(attesa, f) for f in firme)
