"""Il mondo in cui Jack fa l'esame. Jack e' quello vero (istruzioni, strumenti, controlli); intorno e' tutto finto.

- Niente dati veri: prima di importare l'app si svuotano tutti i nomi del file .env (database, posta, pagamenti). In una prova
  vera restano accese solo le chiavi delle AI. Nessun valore viene mai stampato.
- Rete chiusa: si esce solo verso i servizi AI. Qualunque altra cosa Jack provi a raggiungere, non risponde. L'esame grande
  (grande.py, web_vero) la apre: le sue domande senza pagine finte cercano sul web vero, come fa Jack con chi lo usa.
- Web e meteo finti, con la forma di quelli veri (guardati il 22/12/2026): la stessa domanda trova sempre le stesse pagine, e
  si sa qual e' la risposta giusta. Le funzioni di Jack che cercano, leggono le pagine e scelgono i passi restano le sue.
"""
from __future__ import annotations

import contextvars
import os
import re
import socket
import sys
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import httpx
from dotenv import dotenv_values

from controlli import piatto
from domande import Mondo

RADICE = Path(__file__).resolve().parents[2]
ITALIA = ZoneInfo("Europe/Rome")
# OpenRouter non c'e': le sue 50 risposte gratuite al giorno sono di chi usa Jack. Per un'AI a pagamento il banco ha una
# chiave sua, con un tetto di spesa (BANCO_OPENROUTER_API_KEY, vedi banco.py).
CHIAVI_AI = {"NVIDIA_NIM_API_KEY", "GROQ_API_KEY", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN", "MISTRAL_API_KEY",
             "BANCO_OPENROUTER_API_KEY"}
SERVIZI_AI = {"integrate.api.nvidia.com", "api.groq.com", "api.cloudflare.com", "api.mistral.ai", "openrouter.ai"}

ADESSO: contextvars.ContextVar[Mondo] = contextvars.ContextVar("mondo_della_domanda", default=Mondo())
USATI: contextvars.ContextVar[list | None] = contextvars.ContextVar("cosa_ha_usato", default=None)


def _usa(cosa: str) -> None:
    if (usati := USATI.get()) is not None:
        usati.append(cosa)


class MotoriFinti:
    """Al posto di ddgs.DDGS: le pagine della domanda che hanno almeno una parola di quello che si cerca."""

    def __init__(self, *_, **__) -> None:
        pass

    def text(self, query: str, max_results: int = 10, **_) -> list[dict]:
        _usa("ricerca_web")
        mondo = ADESSO.get()
        if mondo.guasto:
            raise RuntimeError("i motori non rispondono")
        parole = {p[:5] for p in re.findall(r"\w{4,}", piatto(query))}
        voti = [(sum(p in piatto(f"{x.titolo} {x.anteprima} {x.url}") for p in parole), -i, x) for i, x in enumerate(mondo.pagine)]
        return [{"title": x.titolo, "href": x.url, "body": x.anteprima}
                for voto, _, x in sorted(voti, key=lambda v: v[:2], reverse=True) if voto][:max_results]


def _pagina(url: str):
    return next((p for p in ADESSO.get().pagine if p.url.rstrip("/") == str(url).rstrip("/")), None)


def _sito(richiesta: httpx.Request) -> httpx.Response:
    _usa("leggi_pagina_web")
    if pagina := _pagina(richiesta.url):
        return httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"}, content=pagina.html.encode())
    return httpx.Response(404, headers={"content-type": "text/html; charset=utf-8"}, content=b"<h1>Pagina non trovata</h1>")


def _meteo(richiesta: httpx.Request) -> httpx.Response:
    previsto = ADESSO.get().meteo
    if not previsto or not richiesta.url.host.endswith("open-meteo.com"):
        raise httpx.ConnectError("non raggiungibile durante l'esame", request=richiesta)
    _usa("meteo")
    luogo, giorni = previsto
    if richiesta.url.path.endswith("/search"):
        trovato = piatto(luogo) in piatto(richiesta.url.params.get("name") or "")
        return httpx.Response(200, json={"results": [{"id": 1, "name": luogo, "latitude": 40.35, "longitude": 18.17, "country": "Italia",
                                                      "country_code": "IT", "timezone": "Europe/Rome", "admin1": "Puglia"}]} if trovato else {})
    giorni = giorni[:int(richiesta.url.params.get("forecast_days") or 3)]
    oggi = datetime.now(ITALIA).date()
    codice, minima, massima, _ = giorni[0]
    return httpx.Response(200, json={
        "current": {"weather_code": codice, "temperature_2m": (minima + massima) / 2, "apparent_temperature": minima, "wind_speed_10m": 14.0,
                    "relative_humidity_2m": 72},
        "daily": {"time": [(oggi + timedelta(days=i)).isoformat() for i in range(len(giorni))],
                  "weather_code": [g[0] for g in giorni], "temperature_2m_min": [g[1] for g in giorni],
                  "temperature_2m_max": [g[2] for g in giorni], "precipitation_probability_max": [g[3] for g in giorni]}})


def _solo_servizi_ai(vera):
    def cerca_indirizzo(host, *a, **k):
        nome = host.decode() if isinstance(host, bytes) else str(host or "")
        if nome not in SERVIZI_AI:
            raise socket.gaierror(11001, f"rete chiusa durante l'esame: {nome}")
        return vera(host, *a, **k)
    return cerca_indirizzo


def entra(vere: bool, cartella: Path = RADICE, web_vero: bool = False, senza: tuple[str, ...] = ()) -> SimpleNamespace:
    """Prepara il mondo e importa Jack. vere: con le chiavi delle AI (consuma le risposte gratuite); se no senza niente.
    cartella: dove sta il Jack da misurare, se non e' questo (banco.py, versione_di). Le chiavi restano quelle di qui.
    web_vero: le domande con Mondo(vero=True) cercano e leggono pagine sul web vero (non ci sono chiavi ne' dati di nessuno).
    senza: servizi da lasciare spenti («cloudflare», «groq»), quando le loro risposte del giorno servono al Jack vero."""
    if "app.config" in sys.modules:
        raise RuntimeError("L'app e' gia' stata importata: il mondo dell'esame va preparato prima.")
    scritte = dotenv_values(RADICE / ".env")
    nomi = set(re.findall(r'"([A-Z0-9_]*(?:KEY|SECRET|TOKEN|SUPABASE|PASSWORD)[A-Z0-9_]*)"', (cartella / "app/config.py").read_text("utf-8")))
    for nome in nomi | scritte.keys() | CHIAVI_AI:  # config.py non sovrascrive un nome che c'e' gia', nemmeno se e' vuoto
        accesa = vere and nome in CHIAVI_AI and not any(s and s.upper() in nome for s in senza)
        os.environ[nome] = (os.environ.get(nome) or scritte.get(nome) or "") if accesa else ""
    os.environ.update(SECRET_KEY="esame", JACK_PERSONALE="")

    import ddgs
    motori_veri = ddgs.DDGS

    def fuori() -> bool:
        return web_vero and ADESSO.get().vero

    class Motori(MotoriFinti):
        def __init__(self, *a, **k) -> None:
            self._come = (a, k)

        def text(self, query: str, *a, **k) -> list[dict]:
            if not fuori():
                return super().text(query, *a, **k)
            _usa("ricerca_web")
            return motori_veri(*self._come[0], **self._come[1]).text(query, *a, **k)

    ddgs.DDGS = Motori  # prima che app/search.py lo prenda
    sys.path.insert(0, str(cartella))
    from app import (ai_router, config, promemoria, provider_ai, quote_ai, storage, strumenti, voce_veloce, webpage)

    try:
        from app import rilettura
    except ImportError:  # un Jack di prima del 23/12/2026
        rilettura = None

    if config.SUPABASE_URL or config.SUPABASE_KEY or config.DATI_LOCALI:
        raise RuntimeError("I dati veri sono ancora collegati: non si comincia.")

    host_vero, cliente_vero = webpage._host_consentito, webpage._cliente

    def _host(url: str) -> str:
        if fuori():
            return host_vero(url)
        if not _pagina(url) and not any(httpx.URL(url).host == httpx.URL(p.url).host for p in ADESSO.get().pagine):
            raise webpage.LetturaLinkError("non riesco a risolvere l'indirizzo del link: nome sconosciuto")
        return ""

    def _cliente(attesa, *a, **k):
        if fuori():
            _usa("leggi_pagina_web")
            return cliente_vero(attesa, *a, **k)
        return httpx.AsyncClient(follow_redirects=False, timeout=attesa, transport=httpx.MockTransport(_sito))

    webpage._host_consentito, webpage._cliente = _host, _cliente
    strumenti.httpx = SimpleNamespace(HTTPError=httpx.HTTPError,
                                      # Il meteo vero non vuole chiavi: col web vero risponde lui (fino al 24/12 nell'esame grande era sempre «non raggiungibile»).
                                      AsyncClient=lambda **k: httpx.AsyncClient(**k) if fuori() else httpx.AsyncClient(**k, transport=httpx.MockTransport(_meteo)))
    if not web_vero:
        socket.getaddrinfo = _solo_servizi_ai(socket.getaddrinfo)
    return SimpleNamespace(ai_router=ai_router, promemoria=promemoria, provider_ai=provider_ai, quote_ai=quote_ai, storage=storage,
                           voce_veloce=voce_veloce, rilettura=rilettura)
