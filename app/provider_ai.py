"""Più servizi AI gratuiti oltre a OpenRouter (Groq, NVIDIA NIM, Google Gemini, Cloudflare
Workers AI), usati in 2 modi:
1) come RISERVA automatica quando OpenRouter esaurisce il limite giornaliero gratuito
   (vedi ai_router._chiama_con_riserve) - cosi' Jack continua a rispondere invece di
   fermarsi, usando la quota gratuita di un altro servizio;
2) per un secondo parere sulle domande difficili (vedi ai_router._soluzione_indipendente e
   _secondo_parere): un modello di un'altra famiglia risolve per conto suo o rilegge la bozza.

Tutti e 4 sono compatibili con il formato "OpenAI" delle chiamate (stesso schema richiesta/
risposta di OpenRouter), quindi li chiamiamo tutti con lo stesso codice, cambiando solo
indirizzo/chiave/intestazioni. Nessuno di questi richiede una carta di credito; sono tutti
opzionali - quelli senza una chiave impostata vengono saltati in automatico.

I modelli disponibili su ciascun servizio cambiano nel tempo (compaiono/spariscono), quindi
NON li scriviamo fissi nel codice: li chiediamo al servizio stesso (endpoint /models) e li
teniamo in cache per un'ora, cosi' restano sempre aggiornati da soli."""
from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from typing import Callable

import httpx

from . import argini, config, neuroni, quote_ai, scelta_ai, testo_interno

DURATA_CACHE_MODELLI = 3600  # secondi


@dataclass
class Provider:
    id: str
    nome: str
    base_url: str  # senza /chat/completions o /models finali
    chiave: Callable[[], str]
    intestazioni_extra: Callable[[], dict] = field(default_factory=lambda: (lambda: {}))
    # Filtro sui modelli elencati da /models: alcuni servizi elencano anche modelli di
    # trascrizione/embedding/immagini che non sanno fare una chat normale.
    accetta_modello: Callable[[str], bool] = field(default_factory=lambda: (lambda m: True))


def _parole_da_escludere(m: str) -> bool:
    m = m.lower()
    return any(p in m for p in (
        "whisper", "embed", "rerank", "tts", "guard", "moderation", "image", "vision-only",
        "safety", "-pii", "detector", "translate", "calibration", "clip", "starcoder",
        "orpheus",  # modello vocale (audio), non chat testuale
        "cosmos-reason",  # endpoint diverso da quello universale di chat, da' 404 su /v1/chat/completions
        "lyria",  # modello Google di generazione musicale, non chat testuale
        "allam",  # testato il 9/12/2026 su Groq: risponde sempre 400 Bad Request su chat normale
    ))


# Capacita' possibili di un modello, dedotte dal nome (euristica gratuita: nessuna chiamata
# in più, nessun test reale). Serve per scegliere il modello giusto per il tipo di richiesta
# (es. un modello "codice" per una domanda di programmazione) tra quelli che un provider offre
# in un dato momento, invece di prenderne uno qualsiasi. Un modello può avere più capacità.
CAPACITA_VISIONE = "visione"
CAPACITA_CODICE = "codice"
CAPACITA_RAGIONAMENTO = "ragionamento"  # modelli grandi/da ragionamento: meglio per sintesi e domande difficili
CAPACITA_VELOCE = "veloce"  # modelli piccoli: risposta rapida, adatti a chat semplice
CAPACITA_GENERICO = "generico"  # nessuna specializzazione individuata: va bene per conversazione normale

_INDIZI_CAPACITA = {
    CAPACITA_VISIONE: (
        "vl", "vision", "-v-", "multimodal", "omni",
        # modelli che vedono le immagini anche se il nome non lo dice
        "llama-4", "scout", "maverick", "gemma-3", "gemma3", "pixtral", "llava", "gemini-",
        "gpt-4o", "mistral-small-3.1", "mistral-small-3.2", "kimi-vl", "phi-4-multimodal",
    ),
    CAPACITA_CODICE: ("coder", "-code", "code-", "codestral", "devstral"),
    CAPACITA_RAGIONAMENTO: (
        "think", "reasoner", "reasoning", "r1", "qwq", "o1", "o3", "ultra", "large", "max",
        "70b", "72b", "90b", "405b", "235b", "120b", "instruct-2",
    ),
    CAPACITA_VELOCE: (
        "mini", "small", "nano", "lite", "flash", "fast", "1b", "2b", "3b", "4b", "7b", "8b", "9b",
    ),
}


def capacita_modello(nome: str) -> set[str]:
    """Tagga un modello con le capacità plausibili dedotte dal nome. Un modello di
    ragionamento molto grande può anche essere lento: qui "veloce" e "ragionamento" sono
    etichette su assi diversi (specializzazione vs dimensione), non si escludono a vicenda."""
    m = nome.lower()
    tag = {c for c, indizi in _INDIZI_CAPACITA.items() if any(i in m for i in indizi)}
    if not tag:
        tag.add(CAPACITA_GENERICO)
    return tag


PROVIDERS: list[Provider] = [
    Provider(
        id="openrouter", nome="OpenRouter",
        base_url="https://openrouter.ai/api/v1",
        chiave=lambda: config.OPENROUTER_API_KEY,
        intestazioni_extra=lambda: {"HTTP-Referer": config.SITE_URL, "X-Title": config.SITE_NAME},
        accetta_modello=lambda m: m.endswith(":free") and not _parole_da_escludere(m),
    ),
    Provider(
        id="groq", nome="Groq",
        base_url="https://api.groq.com/openai/v1",
        chiave=lambda: config.GROQ_API_KEY,
        accetta_modello=lambda m: not _parole_da_escludere(m),
    ),
    Provider(
        id="mistral", nome="Mistral",
        base_url="https://api.mistral.ai/v1",
        chiave=lambda: config.MISTRAL_API_KEY,
        accetta_modello=lambda m: not _parole_da_escludere(m) and "ocr" not in m and "voxtral" not in m,
    ),
    Provider(
        id="nvidia_nim", nome="NVIDIA NIM",
        base_url="https://integrate.api.nvidia.com/v1",
        chiave=lambda: config.NVIDIA_NIM_API_KEY,
        accetta_modello=lambda m: not _parole_da_escludere(m),
    ),
    Provider(
        id="gemini", nome="Google Gemini",
        base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        # solo con la fatturazione accesa: il livello gratuito non e' ammesso per utenti europei (config.py)
        chiave=lambda: config.GOOGLE_API_KEY if config.GOOGLE_A_PAGAMENTO else "",
        accetta_modello=lambda m: not _parole_da_escludere(m),
    ),
    Provider(
        id="cloudflare", nome="Cloudflare Workers AI",
        base_url=(
            f"https://api.cloudflare.com/client/v4/accounts/{config.CLOUDFLARE_ACCOUNT_ID}/ai/v1"
        ),
        chiave=lambda: config.CLOUDFLARE_API_TOKEN,
        accetta_modello=lambda m: not _parole_da_escludere(m),
    ),
]


def provider_configurati() -> list[Provider]:
    return [p for p in PROVIDERS if p.chiave() and scelta_ai.permessa(p.id)]


_cache_modelli: dict[str, tuple[float, list[str]]] = {}


async def _elenco_grezzo(provider: Provider) -> list[str]:
    """Chiede al servizio l'elenco modelli. Cloudflare Workers AI non ha un endpoint
    /models in stile OpenAI: usa un endpoint suo (ai/models/search) con una forma diversa,
    e segnala nelle "properties" quali modelli richiedono il piano Workers a pagamento
    (quelli li scartiamo, qui vogliamo solo quelli davvero gratuiti)."""
    headers = {"Authorization": f"Bearer {provider.chiave()}", **provider.intestazioni_extra()}
    if provider.id == "cloudflare":
        url = f"{provider.base_url.rsplit('/ai/', 1)[0]}/ai/models/search"
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(url, headers=headers, params={"task": "Text Generation", "per_page": 50})
        if r.status_code >= 400:
            return []
        dati = r.json()
        nomi = []
        for m in dati.get("result", []):
            if not isinstance(m, dict) or not m.get("name"):
                continue
            proprieta = {p.get("property_id"): p.get("value") for p in m.get("properties", []) if isinstance(p, dict)}
            if str(proprieta.get("require_workers_paid", "")).lower() == "true":
                continue  # richiede il piano a pagamento: non è gratis, saltalo
            nomi.append(m["name"])
        return nomi
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(f"{provider.base_url}/models", headers=headers)
    if r.status_code >= 400:
        return []
    dati = r.json()
    return [m["id"] for m in dati.get("data", []) if isinstance(m, dict) and m.get("id")]


async def modelli_disponibili(provider: Provider) -> list[str]:
    """Elenco di modelli di CHAT (non trascrizione/embedding/ecc.) che il provider offre
    ora, chiesto davvero al servizio (non una lista scritta a mano) e tenuto in cache."""
    if not provider.chiave():
        return []
    attuale = _cache_modelli.get(provider.id)
    if attuale and time.monotonic() - attuale[0] < DURATA_CACHE_MODELLI:
        return attuale[1]
    try:
        nomi = await _elenco_grezzo(provider)
    except (httpx.RequestError, ValueError, KeyError, TypeError):
        return attuale[1] if attuale else []
    nomi = [n for n in nomi if provider.accetta_modello(n)]
    if provider.id == "nvidia_nim":
        # Su NVIDIA NIM i modelli di publisher terzi (Z.ai, Mistral, Moonshot, ecc.) sono
        # verificati nel catalogo ma nei test sono risultati inaffidabili sull'endpoint
        # universale di chat (404, 503, o cosi' lenti/sovraccarichi da andare in timeout:
        # sono spesso modelli enormi, es. 320B-1T parametri). Solo i modelli pubblicati da
        # NVIDIA stessa (nvidia/...) sono risultati rapidi e affidabili nei test: usiamo
        # solo quelli, anche se significa rinunciare a varietà su questo provider.
        nomi = [n for n in nomi if n.startswith("nvidia/")]
    _cache_modelli[provider.id] = (time.monotonic(), nomi)
    return nomi


# I campi in piu' che un modello aggiunge alla sua risposta (annotations, reasoning...) fanno
# rifiutare il messaggio quando lo si rimanda, e dopo uno strumento si finiva sui servizi lenti.
_CAMPI_MESSAGGIO = ("role", "content", "tool_calls", "tool_call_id", "name")


def _pulito(messaggio: dict) -> dict:
    return {k: v for k, v in messaggio.items() if k in _CAMPI_MESSAGGIO}


pulito = _pulito  # anche per chi chiama i servizi da se' (il gemello NVIDIA in ai_router)


def _id_mistral(vecchio) -> str:
    """Mistral accetta solo id di 9 lettere e cifre per le chiamate agli strumenti (gli altri servizi ne danno di piu'
    lunghi, es. «call_abc...»): se la risposta era iniziata altrove, li si accorcia sempre allo stesso modo."""
    testo = str(vecchio or "")
    if re.fullmatch(r"[A-Za-z0-9]{9}", testo):
        return testo
    return hashlib.sha1(testo.encode()).hexdigest()[:9]


def _per_mistral(messaggi: list[dict]) -> list[dict]:
    fuori = []
    for m in messaggi:
        m = dict(m)
        if m.get("tool_calls"):
            m["tool_calls"] = [{**c, "id": _id_mistral(c.get("id"))} for c in m["tool_calls"]]
        if m.get("role") == "tool":
            m["tool_call_id"] = _id_mistral(m.get("tool_call_id"))
        fuori.append(m)
    return fuori


async def chiama(provider: Provider, messages: list[dict], model: str, tools: list[dict] | None,
                  timeout: int = 120, extra: dict | None = None) -> dict:
    """Chiamata diretta a un provider (formato OpenAI). Solleva httpx.HTTPStatusError o
    httpx.RequestError in caso di problema, TestoTagliato se in uno strumento c'e' un testo a meta': chi chiama decide
    come reagire (qui restiamo generici, senza i messaggi italiani di errore pensati per OpenRouter in ai_router.py)."""
    payload: dict = {"model": model, "messages": [_pulito(m) for m in messages], **scelta_ai.quanto_scrivere(provider.id, model)}
    if provider.id == "mistral":
        payload["messages"] = _per_mistral(payload["messages"])
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    if extra:
        payload.update(extra)  # es. reasoning_effort per i modelli che pensano
    headers = {"Authorization": f"Bearer {provider.chiave()}", **provider.intestazioni_extra()}
    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.post(f"{provider.base_url}/chat/completions", json=payload, headers=headers)
    r.raise_for_status()
    quote_ai.da_risposta(provider.id, model, getattr(r, "headers", None))  # quota finita scritta nelle intestazioni: riposa subito
    dati = r.json()
    if provider.id == "cloudflare":
        neuroni.segna(model, neuroni.token(quote_ai.dimensione(payload["messages"], tools)), neuroni.token(len(r.text)), dati.get("usage") if isinstance(dati, dict) else None)
    try:
        messaggio = dati["choices"][0]["message"]
        controlla_testi(provider.id, model, messaggio)
        if isinstance(messaggio.get("content"), str):
            messaggio["content"] = togli_pensieri(argini.sfoltisci(messaggio["content"]))
            if testo_interno.sistema(messaggio, messages, tools,  # uno strumento chiamato scrivendolo nel testo
                                     tagliata=dati["choices"][0].get("finish_reason") == "length"):
                dati["choices"][0]["finish_reason"] = "tool_calls"   # tanti passi di fila, fino al massimo: il primo e' intero, e parte
        if dati["choices"][0].get("finish_reason") == "length":
            # Il modello e' arrivato al massimo della lunghezza. Chi chiama lo sa da «tagliata» e, se la risposta
            # e' per l'utente, glielo dice con con_avviso_tagliata() (qui no: di qui passano anche le chiamate di
            # servizio, che vogliono il testo nudo). Gli strumenti chiamati a meta' non si eseguono.
            dati["tagliata"] = True
            if togli_chiamate_incomplete(messaggio) or messaggio.pop("chiamata_rotta", False):
                dati["passo_tagliato"] = True
    except (KeyError, IndexError, TypeError, AttributeError):
        pass
    return dati


def testo_risposta(risultato: dict) -> str:
    try:
        return togli_pensieri(argini.sfoltisci(risultato["choices"][0]["message"].get("content") or ""))
    except (KeyError, IndexError, TypeError):
        return ""


# ---------------------------------------------------------------- risposta tagliata per lunghezza
# Un modello che arriva al massimo dei token smette di scrivere a meta' frase. Prima il testo usciva cosi', senza
# una parola, e uno strumento chiamato a meta' spariva in silenzio (o partiva con gli argomenti vuoti). Ora in
# fondo c'e' una riga che lo dice: l'utente sa che non e' finita e che basta scrivere «continua».
AVVISO_TAGLIATA = "*(La risposta si è interrotta qui perché era troppo lunga: scrivi «continua» e vado avanti.)*"
# Per uno strumento tagliato a meta' «continua» da solo rifarebbe lo stesso passo troppo lungo: la riga dice (anche
# al modello, che al giro dopo la rilegge) di rifarlo a pezzi.
AVVISO_PASSO_TAGLIATO = ("*(Mi sono fermato prima di finire perché il passaggio era troppo lungo: scrivi «continua» "
                         "e lo rifaccio a pezzi più piccoli.)*")


def con_avviso_tagliata(testo: str | None, passo_tagliato: bool = False) -> str:
    """Il testo di una risposta tagliata per lunghezza con, in fondo, la riga che lo dice. `passo_tagliato`: il
    taglio e' caduto dentro uno strumento (che non e' stato eseguito); vale anche se non c'e' nessun testo."""
    testo = (testo or "").rstrip()
    if testo.endswith((AVVISO_TAGLIATA, AVVISO_PASSO_TAGLIATO)):
        return testo  # gia' messa: mai due volte
    if not testo:
        return AVVISO_PASSO_TAGLIATO
    if testo.count("```") % 2:
        testo += "\n```"  # tagliata dentro un blocco di codice: si chiude, se no la riga finisce nel codice
    return f"{testo}\n\n{AVVISO_PASSO_TAGLIATO if passo_tagliato else AVVISO_TAGLIATA}"


# Qwen su Groq ferma a 1.008 caratteri ogni testo scritto dentro uno strumento, e dichiara di aver finito: una pagina e un programma,
# uguali al carattere (24/12/2026). Un file, una pagina o un documento uscivano a meta' e sembravano interi. Quelli piu' corti vanno
# bene; da 1.000 in su la risposta non si usa e la da' un'altra AI: cosi' non serve sapere che cosa c'e' scritto dentro.
_TAGLIA_I_TESTI = (("groq", "qwen", 1000),)


class TestoTagliato(ValueError):
    """Un'AI che taglia i testi lunghi negli strumenti (vedi _TAGLIA_I_TESTI): quella risposta non si usa."""


def taglia_i_testi(servizio: str, modello: str) -> int:
    """Da quanti caratteri in su questa AI taglia un testo scritto dentro uno strumento (0: non li taglia)."""
    return next((da for s, m, da in _TAGLIA_I_TESTI if s == servizio and m in (modello or "").lower()), 0)


def _piu_lungo(cosa) -> int:
    """Il testo piu' lungo dentro gli argomenti di uno strumento, anche in fondo a elenchi e schede."""
    if isinstance(cosa, str):
        return len(cosa)
    dentro = cosa.values() if isinstance(cosa, dict) else cosa if isinstance(cosa, list) else ()
    return max(map(_piu_lungo, dentro), default=0)


def controlla_testi(servizio: str, modello: str, messaggio: dict) -> None:
    """Solleva TestoTagliato se in uno strumento c'e' un testo che questa AI ha di sicuro lasciato a meta'."""
    if not (da := taglia_i_testi(servizio, modello)):
        return
    for chiamata in messaggio.get("tool_calls") or []:
        argomenti = (chiamata.get("function") or {}).get("arguments")
        if isinstance(argomenti, str):
            try:
                argomenti = json.loads(argomenti)
            except ValueError:
                continue  # non si legge: ci pensa chi esegue gli strumenti
        if (lungo := _piu_lungo(argomenti)) >= da:
            raise TestoTagliato(f"testo tagliato a {lungo} caratteri in {(chiamata.get('function') or {}).get('name')}")


def _argomenti_interi(chiamata, ultima: bool) -> bool:
    """Gli argomenti di uno strumento sono un JSON intero? Tagliati a meta' non si leggono. Vuoti vanno bene (uno
    strumento senza argomenti), ma non nell'ultima chiamata di una risposta tagliata: li' non erano ancora arrivati."""
    try:
        argomenti = chiamata["function"]["arguments"]
    except (KeyError, TypeError):
        return False
    if isinstance(argomenti, dict):  # qualche servizio li da' gia' letti
        return True
    if argomenti is None or (isinstance(argomenti, str) and not argomenti.strip()):
        return not ultima
    try:
        return isinstance(json.loads(argomenti), dict)
    except (ValueError, TypeError):
        return False


def togli_chiamate_incomplete(messaggio: dict) -> bool:
    """Da usare SOLO su una risposta tagliata per lunghezza: toglie dal messaggio (formato OpenAI) gli strumenti
    chiamati con gli argomenti incompleti, che non vanno eseguiti. Vero se ne ha tolto qualcuno."""
    chiamate = messaggio.get("tool_calls")
    if not isinstance(chiamate, list) or not chiamate:
        return False
    intere = [c for n, c in enumerate(chiamate) if _argomenti_interi(c, n == len(chiamate) - 1)]
    if len(intere) == len(chiamate):
        return False
    if intere:
        messaggio["tool_calls"] = intere
    else:
        messaggio.pop("tool_calls", None)
    return True


# Alcuni modelli gratuiti (Gemma, DeepSeek, Qwen...) scrivono il loro ragionamento dentro la risposta, tra
# <think>…</think> o <thought>…</thought>: non e' per l'utente.
_TAG_PENSIERO = ("think", "thought", "thinking")
_RE_APERTO = re.compile(r"^\s*<(think|thought|thinking)>", re.I)


def togli_pensieri(testo: str) -> str:
    if not testo or "<" not in testo:
        return testo
    if _RE_APERTO.match(testo):
        filtro = FiltroPensieri()
        return (filtro.metti(testo) + filtro.fine()).lstrip()
    chiusa = re.search(r"</(think|thought|thinking)>", testo, re.I)
    if chiusa and not re.search(r"<(think|thought|thinking)>", testo, re.I):
        return testo[chiusa.end():].lstrip()  # modelli che scordano l'apertura e mettono solo la chiusura
    return testo


class FiltroPensieri:
    """Toglie il pensiero grezzo all'inizio della risposta anche quando arriva a pezzi (in diretta): trattiene
    solo i primi caratteri finche' non e' chiaro se iniziano con <think>, cosi' la diretta non rallenta.
    metti(pezzo) -> quello che si puo' mostrare subito; fine() -> l'eventuale resto. «pensa» = sta pensando.
    Un pensiero mai chiuso (il modello si e' fermato a meta') non e' una risposta: fine() da' "" e «aperto» e' vero,
    cosi' chi chiama prova un altro modello invece di mostrare il ragionamento grezzo."""

    def __init__(self) -> None:
        self.stato = "inizio"  # inizio -> dentro -> fuori
        self.attesa = ""
        self.chiusura = ""
        self.pensa = False
        self.pensiero = []
        self.aperto = False

    def metti(self, pezzo: str) -> str:
        if self.stato == "fuori":
            return pezzo
        self.attesa += pezzo
        if self.stato == "inizio":
            m = _RE_APERTO.match(self.attesa)
            if m:
                self.stato, self.pensa = "dentro", True
                self.chiusura = f"</{m.group(1).lower()}>"
                self.attesa = self.attesa[m.end():]
            else:
                testa = self.attesa.lstrip().lower()
                if not testa or any(f"<{t}>".startswith(testa) for t in _TAG_PENSIERO):
                    return ""  # potrebbe essere l'inizio di <think>: ancora un pezzetto
                self.stato = "fuori"
                fuori, self.attesa = self.attesa, ""
                return fuori
        i = self.attesa.lower().find(self.chiusura)
        if i < 0:
            coda = len(self.chiusura)
            if len(self.attesa) > coda:  # il pensiero non si mostra: si tiene a parte, qui solo la coda
                self.pensiero.append(self.attesa[:-coda])
                self.attesa = self.attesa[-coda:]
            return ""
        self.stato, self.pensa = "fuori", False
        fuori, self.attesa = self.attesa[i + len(self.chiusura):].lstrip(), ""
        return fuori

    def fine(self) -> str:
        fuori = self.attesa if self.stato == "inizio" else ""
        self.aperto = self.stato == "dentro"
        self.attesa, self.pensiero = "", []
        return fuori
