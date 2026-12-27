"""Strumenti piccoli e sicuri per Jack: calcolatrice, data e ora, meteo.

Niente eval(): la calcolatrice legge l'espressione con ast e permette solo numeri,
operatori matematici e poche funzioni."""
from __future__ import annotations

import ast
import json
import math
import operator
import re
from datetime import datetime

import httpx

from . import tempo

# ------------------------------------------------------------------ calcolatrice

_OPERATORI_BIN = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_OPERATORI_UN = {ast.UAdd: operator.pos, ast.USub: operator.neg}


class ErroreCalcolo(Exception):
    pass


def _arrotonda(numero, cifre=0):
    """Come round, ma con poche cifre: arrotondare un numero intero a milioni di zeri occupa il processore per minuti."""
    if not isinstance(cifre, int) or abs(cifre) > 15:
        raise ErroreCalcolo("si arrotonda al massimo a 15 cifre")
    return round(numero, cifre or None)


_FUNZIONI = {
    "sqrt": math.sqrt, "radice": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "asin": math.asin, "acos": math.acos, "atan": math.atan, "log": math.log, "ln": math.log,
    "log10": math.log10, "log2": math.log2, "exp": math.exp, "abs": abs, "round": _arrotonda,
    "floor": math.floor, "ceil": math.ceil, "min": min, "max": max, "fattoriale": math.factorial,
    "factorial": math.factorial, "gradi": math.degrees, "radianti": math.radians,
}
_COSTANTI = {"pi": math.pi, "e": math.e, "tau": math.tau}
MAX_ESPONENTE = 10_000
MAX_NODI = 200


def _valuta(nodo, profondita=0):
    if profondita > 40:
        raise ErroreCalcolo("espressione troppo complessa")
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, (int, float)) and not isinstance(nodo.value, bool):
        return nodo.value
    if isinstance(nodo, ast.Name) and nodo.id.lower() in _COSTANTI:
        return _COSTANTI[nodo.id.lower()]
    if isinstance(nodo, ast.UnaryOp) and type(nodo.op) in _OPERATORI_UN:
        return _OPERATORI_UN[type(nodo.op)](_valuta(nodo.operand, profondita + 1))
    if isinstance(nodo, ast.BinOp) and type(nodo.op) in _OPERATORI_BIN:
        a, b = _valuta(nodo.left, profondita + 1), _valuta(nodo.right, profondita + 1)
        if isinstance(nodo.op, ast.Pow):
            if abs(b) > MAX_ESPONENTE:
                raise ErroreCalcolo("potenza troppo grande")
            # Stima le cifre del risultato PRIMA di calcolarlo: un conto come 99999**999 non
            # supera le soglie precedenti ma produce un numero con migliaia di cifre, che poi
            # va in errore solo al momento di scriverlo (Python limita le stringhe troppo lunghe).
            if abs(a) > 1 and isinstance(b, (int, float)) and abs(b) > 1:
                cifre_stimate = abs(b) * math.log10(abs(a))
                if cifre_stimate > 1000:
                    raise ErroreCalcolo("il risultato sarebbe un numero con troppe cifre da scrivere")
        return _OPERATORI_BIN[type(nodo.op)](a, b)
    if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name) and nodo.func.id.lower() in _FUNZIONI and not nodo.keywords:
        f = _FUNZIONI[nodo.func.id.lower()]
        argomenti = [_valuta(a, profondita + 1) for a in nodo.args]
        if f is math.factorial and (not isinstance(argomenti[0], int) or argomenti[0] > 2000):
            raise ErroreCalcolo("fattoriale non valido o troppo grande")
        return f(*argomenti)
    raise ErroreCalcolo("elemento non consentito")


def _sconto_o_aumento(testo: str) -> str:
    """«100+20%» = 120 e «80-25%» = 60 (come le calcolatrici): la percentuale in fondo e' di cio' che c'e' prima."""
    m = re.match(r"^(.*[\d)%])\s*([+-])\s*(\d+(?:\.\d+)?)\s*%\s*$", testo, re.S)
    if not m:
        return testo
    return f"({_sconto_o_aumento(m.group(1))})*(1{m.group(2)}{m.group(3)}/100)"


def _come_si_scrive(testo: str) -> str:
    """Il conto scritto all'italiana: «20% di 135», «1/3 di 90», «la metà di 45», «12 x 13», «1.250,50 € + 30 euro», «1.250.000 / 4»."""
    testo = re.sub(r"\s*(?:€|\b(?:euro|eur)\b)|€\s*", " ", testo, flags=re.I).strip(" =?")
    testo = re.sub(r"(?<![\d.,])\d{1,3}(?:\.\d{3}){1,4},\d{1,12}(?![\d.,])", lambda m: m[0].replace(".", "").replace(",", "."), testo)
    testo = re.sub(r"(?<![\d.,])\d{1,3}(?:\.\d{3}){2,5}(?![\d.,])", lambda m: m[0].replace(".", ""), testo)   # «1.250» da solo resta com'e': puo' essere 1,25
    testo = re.sub(r"\b(?:il |l')?(\d{1,12}(?:[.,]\d{1,12})?) ?% (?:di|del|dei|degli|della|su|of) (?=[\d(])", r"(\1/100)*", testo, flags=re.I)
    testo = re.sub(r"\b(\d{1,12}) ?/ ?(\d{1,12}) (?:di|dei|of) (?=[\d(])", r"(\1/\2)*", testo, flags=re.I)
    testo = re.sub(r"\b(?:la )?met[aà] di (?=[\d(])", "0.5*", testo, flags=re.I)
    testo = re.sub(r"\b(?:il )?(doppio|triplo) di (?=[\d(])", lambda m: "2*" if m[1].lower() == "doppio" else "3*", testo, flags=re.I)
    return re.sub(r"(?<!\b0)(?<=[\d)]) ?[xX] ?(?=[\d(])", "*", testo)


def conti_chiesti(argomenti) -> tuple[list[str], str]:
    """(i conti da fare, che cosa dire se non ce n'e' nessuno). Un'AI piccola lo scrive in altri modi: «espressioni»: ["…"], o gli otto numeri uno per uno (numero1, numero2…) senza dire
    che cosa farne, e leggeva «Espressione vuota o troppo lunga» (26/12/2026)."""
    a = argomenti if isinstance(argomenti, dict) else {}
    dati = next((a[k] for k in ("espressione", "espressioni", "expression", "expressions", "conto", "conti", "calcolo", "calcoli", "formula", "operazione") if a.get(k) not in (None, "", [])), "")
    if isinstance(dati, str) and dati.lstrip().startswith("[") and len(dati) <= 4000:
        try:
            dati = json.loads(dati)
        except ValueError:
            pass
    conti = [str(x).strip() for x in (dati if isinstance(dati, list) else [dati]) if isinstance(x, (str, int, float)) and str(x).strip()][:20]
    if conti:
        return conti, ""
    numeri = [str(v).strip() for v in a.values() if isinstance(v, (str, int, float)) and not isinstance(v, bool) and re.fullmatch(r"\s{0,3}-?\d{1,12}(?:[.,]\d{1,12})?\s{0,3}", str(v)[:40])][:40]
    somma = f" Se volevi sommarli: calcola(espressione=\"{' + '.join(numeri)}\")." if len(numeri) > 1 else ""
    return [], "Manca il conto: scrivilo tutto intero in «espressione», coi segni in mezzo ai numeri." + somma


def calcola(espressione: str, adesso: datetime | None = None) -> str:
    """Un conto esatto, anche con date e ore (tempo.py). adesso: nel fuso dell'utente, per «oggi» e «domani»."""
    if len(espressione or "") > 1000:   # prima di tutto: le ricerche qui sotto su migliaia di cifre fermerebbero Jack
        return "Espressione vuota o troppo lunga."
    if (con_date := tempo.calcola(espressione, adesso)) is not None:
        return con_date
    testo = _come_si_scrive((espressione or "").strip().replace("^", "**").replace("×", "*").replace("÷", "/"))
    # La virgola e' decimale (2,5), tranne dentro min/max/round dove serve come separatore
    # di argomenti (es. min(2,5) = minimo tra 2 e 5, non 2.5).
    if not re.search(r"\b(min|max|round)\s*\(", testo, re.I):
        testo = re.sub(r"(?<=\d),(?=\d)", ".", testo)
    testo = _sconto_o_aumento(testo)  # "100+20%" = 120, come le calcolatrici
    testo = re.sub(r"(\d+(?:\.\d+)?)\s*%(?!\s*[\d(])", r"(\1/100)", testo)  # "20%" = 0.2; "17 % 5" resta il resto
    if not testo or len(testo) > 300:
        return "Espressione vuota o troppo lunga."
    try:
        albero = ast.parse(testo, mode="eval")
        if sum(1 for _ in ast.walk(albero)) > MAX_NODI:
            return "Espressione troppo complessa."
        r = _valuta(albero.body)
        if isinstance(r, complex):
            return "Il risultato non è un numero reale (es. radice o potenza non definita per numeri negativi)."
        if isinstance(r, float):
            if math.isnan(r) or math.isinf(r):
                return "Il risultato non è un numero finito."
            r = round(r, 12)
            if r == int(r) and abs(r) < 1e15:
                r = int(r)
        return f"{espressione.strip()} = {r}"
    except ErroreCalcolo as exc:
        return f"Non posso calcolarla: {exc}."
    except ZeroDivisionError:
        return "Divisione per zero: non definita."
    except (ValueError, OverflowError, TypeError, SyntaxError, RecursionError):
        return "Espressione non valida o fuori dal dominio (es. radice di un numero negativo)."


# ------------------------------------------------------------------ data e ora

_GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
_MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
         "settembre", "ottobre", "novembre", "dicembre"]


def data_ora(fuso: str = "") -> str:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

    nome = (fuso or "Europe/Rome").strip()
    try:
        adesso = datetime.now(ZoneInfo(nome))
    except (ZoneInfoNotFoundError, ValueError, OSError):
        return (
            f"Fuso orario «{nome}» sconosciuto. Usa il formato 'Continente/Città', per esempio "
            "Europe/Rome, America/New_York, Asia/Tokyo."
        )
    return (
        f"{_GIORNI[adesso.weekday()].capitalize()} {adesso.day} {_MESI[adesso.month - 1]} {adesso.year}, "
        f"ore {adesso:%H:%M} (fuso {nome}, UTC{adesso:%z})."
    )


# ------------------------------------------------------------------ meteo (Open-Meteo, gratuito, senza chiave)

_CODICI_METEO = {
    0: "sereno", 1: "prevalentemente sereno", 2: "parzialmente nuvoloso", 3: "coperto",
    45: "nebbia", 48: "nebbia con brina", 51: "pioviggine leggera", 53: "pioviggine", 55: "pioviggine intensa",
    56: "pioggia gelata leggera", 57: "pioggia gelata", 61: "pioggia debole", 63: "pioggia", 65: "pioggia forte",
    66: "pioggia gelata", 67: "pioggia gelata forte", 71: "neve debole", 73: "neve", 75: "neve forte",
    77: "granelli di neve", 80: "rovesci deboli", 81: "rovesci", 82: "rovesci violenti",
    85: "rovesci di neve", 86: "rovesci di neve forti", 95: "temporale", 96: "temporale con grandine",
    99: "temporale con forte grandine",
}


async def meteo(luogo: str, giorni: int = 3) -> str:
    luogo = (luogo or "").strip()
    if not luogo:
        return "Dimmi di quale città vuoi il meteo."
    try:
        giorni = max(1, min(int(giorni or 3), 7))
    except (TypeError, ValueError):
        giorni = 3
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            g = await client.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={"name": luogo, "count": 1, "language": "it"},
            )
            g.raise_for_status()
            trovati = g.json().get("results") or []
            if not trovati:
                return f"Non trovo il luogo «{luogo}»: prova con il nome della città (e magari il Paese)."
            p = trovati[0]
            m = await client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": p["latitude"], "longitude": p["longitude"], "timezone": "auto", "forecast_days": giorni,
                    "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m",
                    "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                },
            )
            m.raise_for_status()
            d = m.json()
    except (httpx.HTTPError, ValueError, KeyError):
        return "Il servizio meteo non risponde in questo momento: riprova tra poco."
    try:
        c, g_ = d["current"], d["daily"]
        nome = ", ".join(x for x in (p.get("name"), p.get("admin1"), p.get("country")) if x)
        # round e non :.0f: con -0,3 gradi usciva «-0°C» (26/12/2026).
        righe = [
            f"Meteo per {nome}. Adesso: {_CODICI_METEO.get(c.get('weather_code'), 'n.d.')}, "
            f"{round(c['temperature_2m'])}°C (percepiti {round(c['apparent_temperature'])}°C), "
            f"umidità {c['relative_humidity_2m']}%, vento {c['wind_speed_10m']:.0f} km/h."
        ]
        for i, giorno in enumerate(g_["time"]):
            dt = datetime.fromisoformat(giorno)
            prob = g_["precipitation_probability_max"][i]
            righe.append(
                f"- {_GIORNI[dt.weekday()]} {dt.day} {_MESI[dt.month - 1]}: {_CODICI_METEO.get(g_['weather_code'][i], 'n.d.')}, "
                f"min {round(g_['temperature_2m_min'][i])}°C, max {round(g_['temperature_2m_max'][i])}°C"
                + (f", pioggia {prob}%" if prob is not None else "")
            )
        return "\n".join(righe)
    except (KeyError, TypeError, ValueError):
        return "Il servizio meteo ha risposto in un formato inatteso: riprova più tardi."


# ------------------------------------------------------------------ prezzi finanziari (gratuiti, senza chiave)
# Cripto: CoinGecko. Azioni/ETF: endpoint pubblico di Yahoo Finance. Cambi valuta: Frankfurter (tassi BCE).

_INTESTAZIONE_BROWSER = {"User-Agent": "Mozilla/5.0"}


async def _prezzo_cripto(simbolo: str) -> str:
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get("https://api.coingecko.com/api/v3/search", params={"query": simbolo})
        r.raise_for_status()
        monete = r.json().get("coins") or []
        if not monete:
            return f"Non trovo la criptovaluta «{simbolo}»."
        moneta = monete[0]
        p = await client.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={"ids": moneta["id"], "vs_currencies": "usd,eur", "include_24hr_change": "true"},
        )
        p.raise_for_status()
        dati = p.json().get(moneta["id"])
    if not dati:
        return f"Non trovo il prezzo di «{simbolo}»."
    var = dati.get("usd_24h_change")
    var_testo = f", variazione 24h {var:+.2f}%" if var is not None else ""
    return (
        f"{moneta.get('name', simbolo)} ({moneta.get('symbol', '').upper()}): "
        f"${dati['usd']:,.2f} / €{dati['eur']:,.2f}{var_testo}. Dati in tempo reale (fonte: CoinGecko)."
    )


async def _prezzo_azione(simbolo: str) -> str:
    s = simbolo.strip().upper()
    async with httpx.AsyncClient(timeout=15, headers=_INTESTAZIONE_BROWSER) as client:
        r = await client.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}")
        if r.status_code == 404:
            return f"Non trovo il titolo «{simbolo}»: prova con il ticker esatto, eventualmente con il mercato (es. AAPL, ENI.MI, VWCE.DE)."
        r.raise_for_status()
        risultati = (r.json().get("chart") or {}).get("result") or []
    if not risultati:
        return f"Non trovo il titolo «{simbolo}»: prova con il ticker esatto, eventualmente con il mercato (es. AAPL, ENI.MI, VWCE.DE)."
    meta = risultati[0].get("meta") or {}
    prezzo = meta.get("regularMarketPrice")
    if prezzo is None:
        return f"Non trovo il prezzo di «{simbolo}»."
    valuta = meta.get("currency", "")
    variazione = meta.get("regularMarketChangePercent")
    var_testo = f", variazione {variazione:+.2f}%" if variazione is not None else ""
    nome_mercato = meta.get("fullExchangeName", "")
    return (
        f"{meta.get('symbol', simbolo)} ({nome_mercato}): {prezzo:,.2f} {valuta}{var_testo}. "
        f"Dati in tempo reale (fonte: Yahoo Finance)."
    )


async def _prezzo_cambio(simbolo: str) -> str:
    parti = [p for p in re.split(r"[/\-\s]+", simbolo.strip().upper()) if p]
    da = parti[0] if parti else "USD"
    a = parti[1] if len(parti) > 1 else "EUR"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get("https://api.frankfurter.dev/v1/latest", params={"base": da, "symbols": a})
        r.raise_for_status()
        d = r.json()
    tasso = (d.get("rates") or {}).get(a)
    if tasso is None:
        return f"Non trovo il cambio {da}/{a}: controlla i codici valuta (es. USD, EUR, GBP, JPY)."
    return f"1 {da} = {tasso} {a} (dati del {d.get('date')}, fonte: Banca Centrale Europea via Frankfurter)."


async def prezzo_finanziario(tipo: str, simbolo: str) -> str:
    tipo = (tipo or "").strip().lower()
    simbolo = (simbolo or "").strip()
    if not simbolo:
        return "Dimmi di quale azione, criptovaluta o cambio valuta vuoi il prezzo."
    try:
        if tipo in ("cripto", "crypto", "criptovaluta"):
            return await _prezzo_cripto(simbolo)
        if tipo in ("cambio", "valuta", "forex"):
            return await _prezzo_cambio(simbolo)
        return await _prezzo_azione(simbolo)
    except (httpx.HTTPError, ValueError, KeyError, IndexError):
        return "Il servizio dei prezzi finanziari non risponde in questo momento: riprova tra poco."
