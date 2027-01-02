"""Le foto top, coi modelli a pagamento (2/1/2027, scelti con Lorenzo dopo averli messi a confronto coi nomi nascosti).

Chi risponde in chat resta il cervello: capisce che serve una foto, scrive la descrizione e dice se basta quella di tutti
i giorni o se serve il massimo (scritte, loghi, volantini, «fammela al massimo»). Qui si passa la descrizione a chi la
disegna:

- FLUX 3.1 (BFL_API_KEY): le foto di tutti i giorni, 1,5 centesimi di dollaro l'una;
- GPT Image 2.6 (OPENAI_API_KEY): il massimo, circa 5 centesimi;
- GPT Image 2.5 (la stessa chiave): le modifiche alle foto, e le foto di tutti i giorni quando FLUX non c'e'.

Ogni chiave accende la sua parte e basta una delle due. Se un modello non risponde si prova il prossimo della fila; se non
risponde nessuno, TopNonRiuscita: chi chiama fa la foto gratuita, che non si paga.

FLUX puo' usare per addestrarsi tutto quello che riceve (condizioni per l'Europa, lette il 2/1/2027): riceve solo
descrizioni scritte, MAI una foto dell'utente e mai niente da una chat riservata. OpenAI non addestra con quello che
arriva dalle API, e lo tiene al massimo 30 giorni.

I crediti che si pagano sono quelli che la foto e' costata davvero (lo dice la risposta del servizio): nessun piano puo'
costare piu' di quanto si e' deciso."""
from __future__ import annotations

import base64
import copy
import logging
import math
import re
import threading
import time
from urllib.parse import urlparse

import httpx

from . import config, generatore

log = logging.getLogger("jack.foto_top")

FLUX, GPT, GPT_MASSIMO = "flux-3.1", "gpt-image-2.5", "gpt-image-2.6"
BFL_URL = "https://api.bfl.ai/v1/flux-3.1-image"
OPENAI_URL = "https://api.openai.com/v1/images/"

# Quanti crediti (1 = 0,001 $) bisogna avere liberi per provarci: un po' piu' del costo vero. Una modifica costa di piu'
# perche' si paga anche la foto che si manda.
PREVISTI = {FLUX: 20, GPT: 20, GPT_MASSIMO: 60}
PREVISTI_MODIFICA = {GPT: 50, GPT_MASSIMO: 90}
DI_SOLITO = {FLUX: 15, GPT: 15, GPT_MASSIMO: 55}   # quanto si dice agli utenti (Termini e risposte di Jack): il costo vero, di norma
# Modello e qualita' di OpenAI. Un quadrato 1024x1024: 439 token a «medium» con la 2.5, 1.756 a «high» con la 2.6.
_OPENAI = {GPT: ("gpt-image-2.5-sunburst", "medium"), GPT_MASSIMO: ("gpt-image-2.6-sunburst", "high")}
# Dollari per milione di token, uguali per i due (listino OpenAI del 2/1/2027).
_TESTO, _FOTO_LETTA, _FOTO_FATTA = 5, 8, 30
_MISURE_OPENAI = {"quadrato": "1024x1024", "orizzontale": "1536x1024", "verticale": "1024x1536"}

ATTESA_FLUX = 90        # secondi: di solito ne bastano pochi
ATTESA_OPENAI = 180     # il massimo puo' metterci piu' di un minuto
RIPOSO = 600            # chiave rifiutata o credito finito: per 10 minuti non si riprova, cosi' nessuno aspetta a vuoto


class Rifiutata(generatore.ImmagineError):
    """Il servizio non fa questa immagine per le sue regole di sicurezza. Non si passa a un altro: la risposta e' no."""

    def __init__(self) -> None:
        super().__init__("questa immagine non si puo' creare, per le regole di sicurezza del servizio. Non riprovare con la stessa "
                         "richiesta: dillo all'utente in una frase gentile, senza accusarlo, e proponi una versione diversa.")


class _NonVa(Exception):
    """Questo modello adesso non puo': si prova il prossimo. `riposo`: e' inutile richiederglielo subito."""

    def __init__(self, perche: str, riposo: bool = False) -> None:
        super().__init__(perche)
        self.riposo = riposo


_fermi: dict[str, tuple[float, str]] = {}   # servizio: (fino a quando, perche')
_chiusura = threading.Lock()


def _servizio(nome: str) -> str:
    return "flux" if nome == FLUX else "openai"


def _chiave(nome: str) -> str:
    return (config.BFL_API_KEY if nome == FLUX else config.OPENAI_API_KEY).strip()


def acceso(nome: str) -> bool:
    """C'e' la chiave: le pagine (piano, privacy) ne possono parlare."""
    return bool(_chiave(nome))


def problema(nome: str) -> str:
    """Perche' adesso non risponde, per la pagina Gestione; vuoto se va."""
    fino, perche = _fermi.get(_servizio(nome), (0, ""))
    return perche if fino > time.time() else ""


def _ferma(nome: str, perche: str) -> None:
    with _chiusura:
        _fermi[_servizio(nome)] = (time.time() + RIPOSO, perche)


def fila(massima: bool = False, modifica: bool = False, riservata: bool = False) -> list[str]:
    """I modelli da provare in ordine; vuota = le foto top per questa richiesta non ci sono.
    riservata: la chat ha dati che non devono arrivare a chi addestra (allegati, posta, PIN, temporanea, Team)."""
    nomi = [GPT_MASSIMO] if massima else []
    nomi += [GPT] if modifica or riservata else [FLUX, GPT]
    return [n for n in nomi if acceso(n)]


def previsti(nomi: list[str], modifica: bool = False) -> int:
    """I crediti da avere liberi per provare questa fila: quelli del piu' caro."""
    return max((PREVISTI_MODIFICA if modifica else PREVISTI)[n] for n in nomi)


# ---------------------------------------------------------------- basta quella di tutti i giorni, o serve il massimo?

_RE_MASSIMA = re.compile(
    r"\b(?:volantin\w*|locandin\w*|manifest[oi]|poster|flyer|brochure|dépliant|depliant|logo|loghi|logotip\w*|etichett\w*|insegn[ae]|"
    r"bigliett[oi] da visita|copertin[ae]|men[uù]|banner|infografic\w*|packaging|partecipazion[ei]|business card|label|"
    r"con (?:la )?scritta|con scritto|scrivici|(?:al|il) massimo|massima qualit\w*|alt[ao] qualit\w*|altissima qualit\w*|"
    r"ultra ?realistic\w*|iper ?realistic\w*|pi[uù] realistic\w*|best quality|high quality|highest quality)(?!\w)", re.I)


def vuole_massima(argomenti: dict, chiesto: str) -> bool:
    """Lo decide chi risponde (il campo «qualita»); se non l'ha detto si guarda la richiesta."""
    scelta = str(argomenti.get("qualita") or "").strip().lower()
    if scelta in ("massima", "normale"):
        return scelta == "massima"
    return bool(_RE_MASSIMA.search(str(chiesto or "")))


# Le prime parole sono quelle che contano: dieta.py puo' tagliare le descrizioni dopo 90 caratteri.
_CAMPO = {
    "genera_immagine": ("«normale» quasi sempre; «massima» solo per scritte, loghi, volantini, o se la chiede. Paesaggi, animali, ritratti e sfondi "
                        "sono «normale», a meno che l'utente voglia il massimo o la prima non gli sia piaciuta: la massima consuma piu' uso del piano"),
    "modifica_immagine": ("«normale» quasi sempre; «massima» solo per volti e scritte, o se la chiede, o se la prima modifica non gli e' piaciuta: "
                          "consuma piu' uso del piano"),
}
# Il modello del massimo sa scrivere: senza saperlo il cervello rispondeva a «fammi un volantino» con un testo (AI vera, 2/1/2027).
_SCRIVE = (" Con «qualita» massima le scritte escono giuste: usala anche per loghi, volantini, locandine e biglietti da vedere come immagine, e metti "
           "nel prompt fra virgolette le parole esatte da scrivere, nella lingua dell'utente, senza inventare dati che non ha detto.")
_con_campo: dict[tuple, dict] = {}


def col_campo(strumento: dict) -> dict:
    """Lo strumento col campo «qualita», da dare all'AI solo quando le foto top ci sono."""
    nome = strumento["function"]["name"]
    if nome not in _CAMPO:
        return strumento
    scrive = nome == "genera_immagine" and acceso(GPT_MASSIMO)
    if (nome, scrive) not in _con_campo:
        copia = copy.deepcopy(strumento)
        copia["function"]["parameters"]["properties"]["qualita"] = {
            "type": "string", "enum": ["normale", "massima"], "description": _CAMPO[nome]}
        if scrive:
            copia["function"]["description"] += _SCRIVE
        _con_campo[nome, scrive] = copia
    return _con_campo[nome, scrive]


# ---------------------------------------------------------------- le due strade

def _tipo(dati: bytes) -> str:
    if dati[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if dati[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if dati[:4] == b"RIFF" and dati[8:12] == b"WEBP":
        return "image/webp"
    raise _NonVa("non e' arrivata un'immagine")


def _di_bfl(url) -> str:
    """Gli indirizzi che FLUX da' per aspettare e per scaricare: solo i suoi, e solo cifrati."""
    parti = urlparse(str(url or ""))
    if parti.scheme != "https" or not (parti.hostname or "").endswith(".bfl.ai"):
        raise _NonVa("indirizzo inatteso")
    return str(url)


def _json(r: httpx.Response) -> dict:
    try:
        dati = r.json()
    except ValueError:
        return {}
    return dati if isinstance(dati, dict) else {}


def _flux(prompt: str, formato: str) -> tuple[bytes, float | None]:
    """Una foto con FLUX 3.1 «fast»: (immagine, dollari). Si chiede, si aspetta, si scarica."""
    larga, alta = generatore.FORMATI.get(formato, generatore.FORMATI["quadrato"])[0]
    chiave = {"x-key": _chiave(FLUX)}
    r = httpx.post(BFL_URL, headers=chiave, timeout=60, json={
        "prompt": prompt[:6000], "width": larga, "height": alta, "mode": "fast", "output_format": "jpeg"})
    if r.status_code in (401, 402, 403):
        raise _NonVa("il credito di FLUX e' finito" if r.status_code == 402 else "la chiave di FLUX non e' valida", riposo=True)
    if r.status_code != 200:
        raise _NonVa(f"risposta {r.status_code}")
    avviata = _json(r)
    dove, costo = _di_bfl(avviata.get("polling_url")), avviata.get("cost")
    fine = time.monotonic() + ATTESA_FLUX
    while time.monotonic() < fine:
        time.sleep(0.7)
        r = httpx.get(dove, headers=chiave, timeout=30)
        if r.status_code == 429 or r.status_code >= 500:
            continue
        esito = _json(r)
        stato = esito.get("status")
        if stato in ("Request Moderated", "Content Moderated"):
            raise Rifiutata()
        if stato == "Ready":
            if isinstance(esito.get("cost"), (int, float)):
                costo = esito["cost"]
            foto = httpx.get(_di_bfl((esito.get("result") or {}).get("sample")), timeout=60)
            if foto.status_code != 200:
                raise _NonVa(f"foto non scaricata: {foto.status_code}")
            return foto.content, costo / 100 if isinstance(costo, (int, float)) else None   # 1 credito di FLUX = 1 centesimo
        if stato not in ("Pending", "Reasoning", "Generating"):
            raise _NonVa(f"esito {stato or r.status_code}")
    raise _NonVa("ci mette troppo")


def _costo_openai(uso) -> float | None:
    """Dollari, dai token che dice la risposta. None se non li dice."""
    if not isinstance(uso, dict) or not uso.get("output_tokens"):
        return None
    dentro = uso.get("input_tokens_details") or {}
    foto = dentro.get("image_tokens") or 0
    testo = dentro.get("text_tokens")
    if testo is None:   # senza il dettaglio si conta tutto come foto, che costa di piu'
        foto, testo = max(foto, uso.get("input_tokens") or 0), 0
    return (testo * _TESTO + foto * _FOTO_LETTA + uso["output_tokens"] * _FOTO_FATTA) / 1_000_000


def _openai(nome: str, prompt: str, misura: str, foto: bytes | None = None) -> tuple[bytes, float | None]:
    """Una foto nuova, o quella mandata con le modifiche: (immagine, dollari)."""
    modello, qualita = _OPENAI[nome]
    chiesta = {"model": modello, "prompt": prompt[:12_000], "size": misura, "quality": qualita, "n": 1,
               "output_format": "jpeg", "output_compression": 92}
    if foto:
        chiesta["images"] = [{"image_url": f"data:{_tipo(foto)};base64,{base64.b64encode(foto).decode()}"}]
    for prova in range(2):
        r = httpx.post(OPENAI_URL + ("edits" if foto else "generations"), timeout=ATTESA_OPENAI, json=chiesta,
                       headers={"Authorization": f"Bearer {_chiave(nome)}"})
        if r.status_code == 200:
            break
        errore = _json(r).get("error") or {}
        codice = str(errore.get("code") or errore.get("type") or "") if isinstance(errore, dict) else ""
        if codice in ("moderation_blocked", "content_policy_violation"):
            raise Rifiutata()
        if r.status_code == 402 or codice in ("insufficient_quota", "billing_hard_limit_reached"):
            raise _NonVa("il credito di OpenAI e' finito", riposo=True)
        if r.status_code == 401:
            raise _NonVa("la chiave di OpenAI non e' valida", riposo=True)
        if r.status_code == 403:
            raise _NonVa("OpenAI non lascia usare le foto a questa chiave: di solito manca la verifica dell'organizzazione", riposo=True)
        if r.status_code == 429 and not prova:   # troppe foto nello stesso minuto: una sola attesa breve
            try:
                attesa = float(r.headers.get("retry-after") or 8)
            except ValueError:
                attesa = 8
            if attesa <= 15:
                time.sleep(max(attesa, 0))
                continue
        raise _NonVa(f"risposta {r.status_code} {codice}".strip())
    dati = _json(r)
    try:
        immagine = base64.b64decode(dati["data"][0]["b64_json"])
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise _NonVa("risposta senza immagine") from exc
    return immagine, _costo_openai(dati.get("usage"))


def _prova_la_fila(nomi: list[str], modifica: bool, fai) -> tuple[str, bytes, int]:
    """(tipo, immagine, crediti) dal primo che ci riesce."""
    for nome in nomi:
        if problema(nome):
            continue
        comincia = time.monotonic()
        try:
            dati, dollari = fai(nome)
            tipo = _tipo(dati)
        except _NonVa as exc:
            if exc.riposo:
                _ferma(nome, str(exc))
            log.warning("Foto top con %s: %s", nome, exc)
            continue
        except httpx.HTTPError as exc:
            log.warning("Foto top con %s: %s", nome, type(exc).__name__)
            continue
        stimati = previsti([nome], modifica)
        crediti = stimati if dollari is None else max(1, math.ceil(round(dollari * 1000, 3)))
        log.log(logging.WARNING if crediti > stimati else logging.INFO, "Foto top con %s: %s crediti (previsti %s), %.0f secondi.",
                nome, crediti, stimati, time.monotonic() - comincia)
        return tipo, dati, crediti
    raise generatore.TopNonRiuscita("nessun modello delle foto top ha risposto")


def crea(prompt: str, formato: str, modello: str) -> tuple[str, bytes, int]:
    """Una foto top: (tipo, immagine, crediti che e' costata). `modello`: la fila scelta da piani.prenota_foto; i nomi che
    non sono di qui sono modelli di Pollinations (FOTO_MODELLO_TOP) e si provano per ultimi."""
    prompt = (prompt or "").strip()
    if not prompt:
        raise generatore.ImmagineError("descrizione dell'immagine mancante.")
    nomi = generatore.modelli_in_fila(modello)
    miei = [n for n in nomi if n in PREVISTI]
    altri = [n for n in nomi if n not in PREVISTI]
    formato = formato if formato in _MISURE_OPENAI else "quadrato"
    try:
        return _prova_la_fila(miei, False, lambda nome: _flux(prompt, formato) if nome == FLUX
                              else _openai(nome, prompt, _MISURE_OPENAI[formato]))
    except generatore.TopNonRiuscita:
        if not altri:
            raise
    from . import piani
    tipo, dati = generatore.genera_immagine(prompt, formato, ",".join(altri))
    return tipo, dati, piani.crediti_foto_top()


def _misura_modifica(larga: int, alta: int) -> str:
    """Le proporzioni della foto mandata, a circa un megapixel: multipli di 16, mai oltre 3 a 1 (le regole di OpenAI)."""
    rapporto = min(3.0, max(1 / 3, larga / alta))
    w = math.sqrt(1_048_576 * rapporto)
    a, b = int(w) // 16 * 16, int(w / rapporto) // 16 * 16
    while a > 3 * b:
        a -= 16
    while b > 3 * a:
        b -= 16
    return f"{a}x{b}"


def modifica(foto: bytes, larga: int, alta: int, istruzioni: str, modello: str) -> tuple[str, bytes, int]:
    """La foto dell'utente con le modifiche chieste: (tipo, immagine, crediti). Solo con OpenAI: FLUX non la vede mai."""
    nomi = [n for n in generatore.modelli_in_fila(modello) if n in PREVISTI_MODIFICA]
    richiesta = f"{istruzioni.strip()}\n\nCambia solo quello che e' chiesto: volti, scritte, proporzioni e tutto il resto restano uguali."
    return _prova_la_fila(nomi, True, lambda nome: _openai(nome, richiesta, _misura_modifica(larga, alta), foto))
