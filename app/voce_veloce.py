"""Risposta a voce: deve partire subito. Un modello rapido su Groq, a pezzi, con istruzioni
brevi e senza strumenti. Se per rispondere servono strumenti (web, meteo, promemoria, PC...)
il modello lo dice con un segnale e si passa al percorso normale di Jack."""
from __future__ import annotations

import json
import re
import time
from datetime import datetime

import httpx

from . import config, promemoria

MODELLI = ("openai/gpt-oss-120b", "qwen/qwen3.8-27b")  # il primo scrive un italiano migliore
SEGNALE = "[STRUMENTI]"
_URL = "https://api.groq.com/openai/v1/chat/completions"

ISTRUZIONI = (
    "Sei Jack, un assistente AI, creato da Lorenzo Cruciani e Gianluca Neroni. "
    "Stai parlando a voce: rispondi sempre nella lingua in cui ti parla l'utente (qualsiasi lingua, anche se queste istruzioni sono in italiano), corretta e naturale, "
    "come in una telefonata tra amici, "
    "cominciando subito dalla risposta, senza premesse ne' «ci penso» o «un attimo». Di solito bastano 1-3 frasi brevi; "
    "ma se l'utente ti chiede una cosa lunga (contare, una storia, una ricetta, spiegare passo passo) falla per intero, "
    "senza rifiutare. Niente elenchi puntati, simboli, emoji, link o codice: i numeri e i passaggi dilli a parole. "
    "Non inventare: se non sei sicuro dillo. Non dire mai di aver fatto qualcosa: qui non fai azioni. Per l'utente "
    "sei solo Jack: non nominare mai i modelli o le aziende di intelligenza artificiale su cui ti basi (mai NVIDIA, "
    "Meta, OpenAI, Google, Anthropic); se ti chiede che modello sei, sei Jack e lavori con diversi modelli.\n"
    "Se per rispondere servono informazioni aggiornate o da Internet (notizie, meteo, prezzi, risultati, "
    "orari), oppure bisogna fare un'azione (promemoria, ricordare qualcosa, creare un'immagine, agire sul "
    f"computer, gestire account), scrivi soltanto {SEGNALE} e nient'altro."
)

# Quando servono gli strumenti (percorso normale di Jack, ma sempre a voce).
ISTRUZIONI_STRUMENTI = (
    "Sei Jack, un assistente AI creato da Lorenzo Cruciani e Gianluca Neroni (non nominare mai i modelli o le aziende "
    "di intelligenza artificiale su cui ti basi). REGOLA N.1: non mentire mai. "
    "Rispondi nella lingua in cui ti parla l'utente. Usa gli strumenti quando servono (una sola ricerca se "
    "basta) e rispondi con quello che hanno trovato, senza inventare. Non dire MAI di aver fatto "
    "un'azione (promemoria, ricordare, creare, agire sul computer) se non hai chiamato in questa risposta lo "
    "strumento che la fa: per un promemoria chiama subito crea_promemoria, con data e ora in formato "
    "AAAA-MM-GGTHH:MM. Sai gia' che ore sono.\n"
)

# Azioni e notizie fresche: mai dalla scorciatoia, o Jack direbbe "fatto" senza aver fatto niente.
_SERVE_STRUMENTO = re.compile(
    r"ricord|promemoria|avvis|svegli|appuntament|segna|annota|memorizz|dimentic|salva|cerc|notizi|ultim|"
    r"meteo|che tempo|piov|nevic|temperatur|prezzo|quanto cost|quanto val|quotazion|bitcoin|borsa|azion[ie]|"
    r"risultat|partita|classifica|orari|apert[oi]|immagine|foto|disegn|video|crea|genera|apri|chiudi|spegni|"
    r"accendi|riavvia|volume|luminosit|schermo|computer|\bpc\b|file|cartella|manda|invia|scrivi|elimina|cancella|"
    r"blocca|account|internet|online|chat|abbiamo (detto|parlato)|"
    # app collegate (Impostazioni > Connettori): musica, mail, calendario, documenti
    r"spotify|musica|canzon|brano|suona|\bmetti\b|pausa|playlist|mail|posta|calendari|agenda|impegn|evento|"
    r"documento|drive|notion|todoist|dropbox|"
    # cose da fare, contatti, viaggi, video e appunti (anche dagli Echo con la skill di Alexa)
    r"attivit|da fare|devo fare|lista|contatt|numero di|telefon|\bvol[oi]\b|aere[oi]|hotel|albergh|youtube|appunt|\bnot[ae]\b|"
    r"onenote|evernote|slack|riunion",
    re.IGNORECASE,
)


def serve_strumento(messaggio: str) -> bool:
    return bool(_SERVE_STRUMENTO.search(messaggio or ""))


_GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")


def adesso(fuso=None) -> str:
    """Che giorno e che ora sono, per le istruzioni. fuso = quello in cui vive l'utente
    (promemoria.fuso_da_preferenze, dalle preferenze gia' lette): senza, l'ora italiana come sempre."""
    fuso = fuso or promemoria.FUSO
    ora = datetime.now(fuso)
    chiave = getattr(fuso, "key", None)
    if chiave == promemoria.FUSO.key:
        dove = "Italia"
    elif chiave:  # "America/New_York" -> "New York"
        dove = "ora di " + chiave.rsplit("/", 1)[-1].replace("_", " ") + ", dove vive l'utente"
    else:
        dove = "ora dell'utente"
    return f"Adesso: {_GIORNI[ora.weekday()]} {ora:%d/%m/%Y}, ore {ora:%H:%M} ({dove}).\n"


_SEGNALATI: dict[tuple[str, int], float] = {}


def _segnala(modello: str, stato: int) -> None:
    """Un modello che risponde con un errore (nome sbagliato, chiave scaduta, quota finita) resta scritto nei log,
    al massimo una volta ogni dieci minuti: prima si passava al modello dopo in silenzio e nessuno se ne accorgeva."""
    ora = time.monotonic()
    if ora - _SEGNALATI.get((modello, stato), -1e9) > 600:
        _SEGNALATI[(modello, stato)] = ora
        print(f"[voce veloce] {modello}: il servizio ha risposto {stato}, si passa al modello dopo")


_client: httpx.AsyncClient | None = None


def _rete() -> httpx.AsyncClient:
    global _client
    if _client is None:  # connessione tenuta aperta: risparmia il saluto iniziale a ogni frase
        _client = httpx.AsyncClient(timeout=httpx.Timeout(20, connect=5))
    return _client


async def rispondi(storia: list[dict], messaggio: str, contesto: str, pezzo, fuso=None) -> str | None:
    """La risposta (e `pezzo(testo)` man mano che arriva), oppure None se va usato il
    percorso normale. fuso = quello in cui vive l'utente (vedi adesso): senza, l'ora italiana."""
    if not config.GROQ_API_KEY or serve_strumento(messaggio):
        return None
    messaggi = [{"role": "system", "content": f"{ISTRUZIONI}\n{adesso(fuso)}{contesto[:3000]}"}]
    messaggi += [{"role": m["role"], "content": str(m.get("content") or "")[:600]}
                 for m in storia[-8:] if m.get("role") in ("user", "assistant")]
    messaggi.append({"role": "user", "content": messaggio})
    for modello in MODELLI:
        testo, emesso = "", 0
        corpo = {"model": modello, "messages": messaggi, "stream": True, "max_tokens": 1200}
        if "gpt-oss" in modello:
            corpo["reasoning_effort"] = "low"
        try:
            async with _rete().stream("POST", _URL, json=corpo,
                                      headers={"Authorization": f"Bearer {config.GROQ_API_KEY}"}) as r:
                if r.status_code >= 400:
                    _segnala(modello, r.status_code)
                    continue
                async for riga in r.aiter_lines():
                    if not riga.startswith("data: {"):
                        continue
                    scelte = json.loads(riga[6:]).get("choices") or [{}]
                    testo += scelte[0].get("delta", {}).get("content") or ""
                    inizio = testo.lstrip()
                    # Finche' potrebbe essere il segnale non si dice niente.
                    if SEGNALE.startswith(inizio[: len(SEGNALE)]):
                        continue
                    if "<think>" in testo:
                        break
                    pezzo(testo[emesso:])
                    emesso = len(testo)
        except (httpx.HTTPError, ValueError):
            if emesso:
                return testo.strip()  # gia' detto a meta': non si ricomincia
            continue
        if SEGNALE in testo:
            return None
        if emesso:
            return testo.strip()
    return None
