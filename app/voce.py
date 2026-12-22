"""Voce di Jack: trascrizione di quello che dici e lettura delle risposte ad alta voce.

- Parlare: 8 voci naturali di Google (Gemini TTS, GOOGLE_API_KEY), una frase alla volta; se Google non
  risponde o la quota e' finita, le voci gratuite di Edge (libreria edge-tts, nessuna chiave).
- Ascoltare: Whisper gratuito su Groq (GROQ_API_KEY) o, in alternativa, su Cloudflare
  Workers AI (CLOUDFLARE_ACCOUNT_ID + CLOUDFLARE_API_TOKEN).
"""
from __future__ import annotations

import asyncio
import base64
import io
import re
import sys
import time
import wave

import httpx

from . import attachments, config

# Voci tra cui scegliere (Lorenzo, 19/12): 8 voci naturali di Google (Gemini TTS), 4 donne e 4 uomini con
# toni diversi, con nomi corti come quelle di Grok. Parlano da sole la lingua del testo. Si scelgono nella
# conversazione a voce (carte da scorrere, ognuna si presenta: static/voci/<id>.mp3); "colori" e' la sfera.
# Se Google non risponde (o la quota e' finita) si usa la voce di riserva (edge-tts, gratis) dello stesso genere.
VOCI = [
    {"id": "gemini-Achernar", "nome": "Sofia", "descr": "Dolce e tranquilla", "genere": "f", "colori": ["#f4b6c8", "#b7a6f0"]},
    {"id": "gemini-Sulafat", "nome": "Giulia", "descr": "Calda e accogliente", "genere": "f", "colori": ["#ffb37a", "#f2708a"]},
    {"id": "gemini-Laomedeia", "nome": "Marta", "descr": "Allegra e vivace", "genere": "f", "colori": ["#ffe07a", "#ff9f5a"]},
    {"id": "gemini-Kore", "nome": "Elena", "descr": "Decisa e diretta", "genere": "f", "colori": ["#9ad0ff", "#5a6cf0"]},
    {"id": "gemini-Achird", "nome": "Luca", "descr": "Amichevole, alla mano", "genere": "m", "colori": ["#8fe3b0", "#3fb6a8"]},
    {"id": "gemini-Charon", "nome": "Marco", "descr": "Chiaro e preciso", "genere": "m", "colori": ["#b8f0ff", "#4aa8e8"]},
    {"id": "gemini-Algenib", "nome": "Pietro", "descr": "Profondo e pacato", "genere": "m", "colori": ["#8a7cf0", "#3a2f8f"]},
    {"id": "gemini-Puck", "nome": "Nico", "descr": "Energico e brillante", "genere": "m", "colori": ["#ff8a5c", "#e8458b"]},
]
VOCI_VALIDE = {v["id"] for v in VOCI}
VOCE_PREDEFINITA = "gemini-Sulafat"
# Voci di prima: chi le aveva scelte sente la nuova piu' simile.
VOCI_SOSTITUITE = {
    "it-IT-IsabellaNeural": "gemini-Sulafat",
    "it-IT-ElsaNeural": "gemini-Sulafat",
    "pt-BR-ThalitaMultilingualNeural": "gemini-Sulafat",
    "en-US-AvaMultilingualNeural": "gemini-Sulafat",
    "en-US-EmmaMultilingualNeural": "gemini-Sulafat",
    "it-IT-DiegoNeural": "gemini-Achird",
    "it-IT-GiuseppeMultilingualNeural": "gemini-Achird",
    "en-US-AndrewMultilingualNeural": "gemini-Achird",
    "en-US-BrianMultilingualNeural": "gemini-Achird",
    "en-AU-WilliamMultilingualNeural": "gemini-Achird",
}
# Voci di riserva (gratis, sempre disponibili): italiane, e multilingue per le risposte in altre lingue.
_RISERVA = {"f": "it-IT-IsabellaNeural", "m": "it-IT-DiegoNeural"}
_MULTILINGUE = {"f": "en-US-AvaMultilingualNeural", "m": "en-US-BrianMultilingualNeural"}
# Ritmo naturale, come una persona che parla con calma: niente piu' scelta della velocita'.
RITMO = "+0%"
# Il modello vocale di Google: veloce, fatto per le conversazioni.
MODELLO_GEMINI = "gemini-3.8-flash-lite-tts"


def voce_valida(voce: str | None) -> str:
    voce = VOCI_SOSTITUITE.get(voce or "", voce or "")
    return voce if voce in VOCI_VALIDE else VOCE_PREDEFINITA


def genere_di(voce: str) -> str:
    return next((v["genere"] for v in VOCI if v["id"] == voce_valida(voce)), "f")


_PAROLE = {
    "it": {"il", "che", "di", "non", "sono", "per", "una", "della", "anche", "questo", "come", "però", "ciao", "grazie"},
    "en": {"the", "and", "you", "is", "are", "to", "of", "it", "that", "with", "this", "what", "have", "for", "your"},
    "es": {"el", "los", "las", "que", "es", "por", "pero", "muy", "también", "está", "gracias", "hola", "una", "del"},
    "fr": {"le", "les", "est", "et", "vous", "pour", "pas", "avec", "dans", "une", "des", "merci", "bonjour", "je"},
    "de": {"der", "die", "das", "und", "ist", "nicht", "sie", "ich", "mit", "ein", "eine", "auch", "danke", "hallo"},
    "pt": {"os", "não", "você", "está", "obrigado", "olá", "muito", "também", "uma", "para", "com", "isso"},
}


def lingua_del_testo(testo: str) -> str:
    """Indovina la lingua di una frase contando le parole piu' comuni (basta per scegliere la voce)."""
    parole = re.findall(r"[a-zà-öø-ÿ]+", testo.lower())
    if len(parole) < 3:
        return "it"
    punti = {l: sum(p in insieme for p in parole) for l, insieme in _PAROLE.items()}
    migliore = max(punti, key=punti.get)
    return migliore if punti[migliore] > punti["it"] and punti[migliore] >= 2 else "it"


def voce_per(testo: str, voce: str) -> str:
    """La voce di riserva (edge-tts) per questo testo: italiana, o multilingue se il testo e' in un'altra lingua."""
    genere = genere_di(voce)
    return _RISERVA[genere] if lingua_del_testo(testo) == "it" else _MULTILINGUE[genere]


class VoceError(Exception):
    pass


# Un riquadro della risposta (```tipo … ```), anche rimasto aperto: la voce puo' ricevere il testo a pezzi.
_RIQUADRO = re.compile(r"^[ \t]*```[ \t]*([\w+#.-]*)[^\n`]*\n(.*?)(^[ \t]*```[ \t]*$|\Z)", re.S | re.M)


def _leggi_riquadro(m: re.Match) -> str:
    """Una mail o una traduzione pronta si legge, una scelta con le sue opzioni, le proposte sotto la risposta no; un quiz e il
    codice si nominano soltanto. I tipi sono quelli di static/interattivi.js."""
    tipo, dentro, chiuso = m[1].lower(), m[2], m[3]
    if tipo == "testo" or (not tipo and not chiuso):  # senza tipo e aperto: la fine di un riquadro cominciato nel pezzo prima
        return dentro
    if tipo in ("suggerimento", "suggerimenti", "seguito"):
        return " "
    if tipo in ("quiz", "questionario"):
        return " (il quiz è in chat) "
    if tipo in ("scelta", "scelte", "opzioni"):
        righe = [r.strip() for r in dentro.splitlines() if r.strip()]
        opzioni = ", ".join(r.lstrip("-• ") for r in righe if r[0] in "-•")
        return " " + " ".join([*(r for r in righe if r[0] not in "-•"), opzioni + "."]) + " "
    return " (ti ho scritto del codice in chat) "


# Una voce di elenco: «- latte», «• uova», «* pane», «1. Mescola», «2) Inforna».
_VOCE_ELENCO = re.compile(r"^[ \t]*(?:[-•*+]|\d{1,3}[.)])[ \t]+(?=\S)")


def _pause_negli_elenchi(t: str) -> str:
    """Lette una dopo l'altra, le voci di un elenco finivano attaccate («latte uova pane»): ognuna chiude con una virgola
    (un punto se e' una frase lunga o l'ultima dell'elenco), cosi' la voce fa una pausa tra l'una e l'altra."""
    righe = t.split("\n")
    piene = [i for i, riga in enumerate(righe) if riga.strip()]
    for n, i in enumerate(piene):
        voce = _VOCE_ELENCO.match(righe[i])
        if not voce:
            continue
        corpo = righe[i].rstrip("*_`~ \t")  # «- **Latte**» -> la virgola va prima degli asterischi
        if len(corpo) <= voce.end() or corpo[-1] in ".,;:!?…":  # «* * *» (una riga di separazione) o gia' chiusa
            continue
        ancora = n + 1 < len(piene) and _VOCE_ELENCO.match(righe[piene[n + 1]])
        segno = "," if ancora and len(corpo) - voce.end() <= 40 else "."
        righe[i] = corpo + segno + righe[i][len(corpo):]
    return "\n".join(righe)


def testo_parlabile(testo: str) -> str:
    """Toglie dal testo quello che non ha senso leggere: codice, link, markdown, media."""
    t = _RIQUADRO.sub(_leggi_riquadro, testo or "")
    t = re.sub(r"```[^\n]*?```", " (ti ho scritto del codice in chat) ", t)
    t = _pause_negli_elenchi(t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"[*_#>`|~]+", " ", t)
    t = re.sub(r"^\s*[-•]\s+", "", t, flags=re.M)
    return re.sub(r"\s+", " ", t).strip()[:4000]


# Quando Google dice che la quota e' finita (o non risponde) non lo si richiama fino a quest'ora:
# intanto parla subito la voce di riserva, senza far aspettare l'utente.
_gemini_fermo_fino = 0.0
# Una pausa piu' lunga di cosi' non e' un intoppo di un momento: le voci naturali sono ferme (quota finita, chiave
# o nome del modello sbagliati) e l'app lo deve poter dire (naturali_disponibili, /api/voce/voci).
_PAUSA_BREVE = 120


def naturali_disponibili() -> bool:
    """Le 8 voci naturali possono parlare adesso? False senza chiave o quando il servizio e' fermo per un bel po':
    in quel caso si sente la voce di riserva (una donna e un uomo), e l'app lo dice invece di tacerlo."""
    return bool(config.GOOGLE_API_KEY) and _gemini_fermo_fino - time.time() <= _PAUSA_BREVE


def di_riserva(audio: bytes) -> bool:
    """Questo audio l'ha detto la voce di riserva (mp3) e non quella scelta (wav)?"""
    return bool(audio) and audio[:4] != b"RIFF"


def _wav(pcm: bytes, frequenza: int = 24000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(frequenza)
        w.writeframes(pcm)
    return buf.getvalue()


# Una sola connessione con le voci di Google, riusata frase dopo frase (come per le trascrizioni, attachments.py):
# aprirne una nuova per ogni frase costava ogni volta la stretta di mano col server, cioe' attesa in piu' prima di
# sentire Jack. Resta aperta un minuto e mezzo, piu' di quanto passa tra due risposte di una conversazione a voce.
_SERVER_GOOGLE = "https://generativelanguage.googleapis.com"
_CLIENT_VOCE: tuple[asyncio.AbstractEventLoop, httpx.AsyncClient] | None = None


def _client_voce() -> httpx.AsyncClient:
    global _CLIENT_VOCE
    ciclo = asyncio.get_running_loop()
    attuale = _CLIENT_VOCE
    if attuale is None or attuale[0] is not ciclo or attuale[1].is_closed:
        attuale = (ciclo, httpx.AsyncClient(timeout=httpx.Timeout(12, connect=4),
                                            limits=httpx.Limits(max_keepalive_connections=8, keepalive_expiry=90)))
        _CLIENT_VOCE = attuale
    return attuale[1]


async def _chiedi_a_google(url: str, corpo: dict, attesa: float = 12.0) -> httpx.Response:
    """Se Google aveva appena chiuso la connessione tenuta aperta (dopo una pausa lunga) si riprova una volta con una
    nuova, invece di far parlare la voce di riserva per mezzo minuto."""
    intestazioni = {"x-goog-api-key": config.GOOGLE_API_KEY}
    tempo = httpx.Timeout(attesa, connect=4)
    try:
        return await _client_voce().post(url, json=corpo, headers=intestazioni, timeout=tempo)
    except (httpx.RemoteProtocolError, httpx.ReadError, httpx.WriteError):
        return await _client_voce().post(url, json=corpo, headers=intestazioni, timeout=tempo)


async def scalda() -> None:
    """Apre in anticipo la connessione con le voci di Google mentre si trascrive quello che hai detto: cosi' la prima
    frase della risposta non aspetta la stretta di mano. Non chiede niente al servizio (non tocca la quota)."""
    if not config.GOOGLE_API_KEY or time.time() < _gemini_fermo_fino:
        return
    try:
        await _client_voce().get(_SERVER_GOOGLE + "/", timeout=httpx.Timeout(4))
    except httpx.HTTPError:
        pass  # la frase vera aprira' la sua


async def _parla_gemini(testo: str, voce: str) -> bytes | None:
    """Wav con la voce di Google, o None (niente chiave, quota finita, errore: si usa la riserva).
    Si manda solo il testo da dire: un'istruzione davanti verrebbe letta ad alta voce."""
    global _gemini_fermo_fino
    if not config.GOOGLE_API_KEY or time.time() < _gemini_fermo_fino:
        return None
    nome = voce.removeprefix("gemini-")
    url = f"{_SERVER_GOOGLE}/v1beta/models/{MODELLO_GEMINI}:generateContent"
    corpo = {"contents": [{"parts": [{"text": testo}]}],
             "generationConfig": {"responseModalities": ["AUDIO"],
                                  "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": nome}}}}}
    # Un testo lungo (tutto un messaggio da leggere ad alta voce) si prepara in piu' tempo: l'attesa massima cresce con
    # la lunghezza. Prima erano 12 secondi per tutti: un messaggio lungo non arrivava mai in tempo e, peggio, faceva
    # parlare la voce di riserva per mezzo minuto a TUTTI. Se un testo lungo non ce la fa, la riserva vale solo per lui.
    attesa = min(90.0, 12.0 + len(testo) * 0.02)
    try:
        r = await _chiedi_a_google(url, corpo, attesa)
    except httpx.HTTPError as exc:
        if isinstance(exc, (httpx.ReadTimeout, httpx.WriteTimeout)) and len(testo) > 400:
            print(f"[voce] un testo di {len(testo)} caratteri non e' arrivato in {int(attesa)} secondi: lo dice la riserva")
            return None
        _gemini_fermo_fino = time.time() + 30
        print(f"[voce] voci naturali non raggiungibili ({type(exc).__name__}): per 30 secondi parla la voce di riserva")
        return None
    # Ogni passaggio alla riserva resta scritto nei log: prima succedeva in silenzio, e un nome di modello sbagliato
    # o una chiave scaduta non si notavano mai (si sentiva solo una voce diversa).
    if r.status_code == 429:
        # Quota finita: Google dice quando riprovare (per quella del giorno, molte ore).
        attesa = 60.0
        try:
            for d in r.json().get("error", {}).get("details", []):
                if "retryDelay" in d:
                    attesa = float(str(d["retryDelay"]).rstrip("s"))
        except (ValueError, TypeError, AttributeError):
            pass
        attesa = min(max(attesa, 20.0), 6 * 3600)
        _gemini_fermo_fino = time.time() + attesa
        print(f"[voce] voci naturali: quota finita, per {int(attesa)} secondi parla la voce di riserva")
        return None
    if r.status_code >= 400:
        # 401, 403 e 404 (chiave o nome del modello sbagliati) non passano da soli: inutile riprovare ogni minuto.
        attesa = 600 if r.status_code in (401, 403, 404) else 60
        _gemini_fermo_fino = time.time() + attesa
        print(f"[voce] voci naturali: il servizio ha risposto {r.status_code}, per {attesa} secondi parla la voce di riserva")
        return None
    try:
        parte = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
        dati = base64.b64decode(parte["data"])
    except (KeyError, IndexError, ValueError, TypeError):
        return None
    if not dati:
        return None
    if dati[:4] == b"RIFF":
        return dati
    frequenza = int((re.search(r"rate=(\d+)", parte.get("mimeType", "")) or [None, 24000])[1])
    return _wav(dati, frequenza)


async def _parla_riserva(pulito: str, voce: str) -> bytes:
    import edge_tts

    dati = bytearray()
    try:
        async for pezzo in edge_tts.Communicate(pulito, voce_per(pulito, voce), rate=RITMO).stream():
            if pezzo["type"] == "audio":
                dati.extend(pezzo["data"])
    except Exception as exc:  # rete o servizio non raggiungibile
        raise VoceError("La voce non è disponibile in questo momento: riprova tra poco.") from exc
    if not dati:
        raise VoceError("La voce non ha prodotto audio: riprova.")
    return bytes(dati)


async def parla(testo: str, voce: str = VOCE_PREDEFINITA, velocita: str = "normale") -> bytes:
    """Audio della frase: wav con la voce scelta (Google) o, se non si puo', mp3 con la voce di riserva.
    velocita' e' ignorata (resta per chi la manda ancora): il ritmo e' sempre quello naturale."""
    pulito = testo_parlabile(testo)
    if not pulito:
        raise VoceError("Niente da leggere.")
    voce = voce_valida(voce)
    audio = await _parla_gemini(pulito, voce)
    return audio if audio else await _parla_riserva(pulito, voce)


def tipo_audio(audio: bytes) -> str:
    return "audio/wav" if audio[:4] == b"RIFF" else "audio/mpeg"


async def _trascrivi_cloudflare(dati: bytes, lingua: str) -> tuple[str, str]:
    """(testo, lingua riconosciuta), come la trascrizione principale."""
    url = (f"https://api.cloudflare.com/client/v4/accounts/{config.CLOUDFLARE_ACCOUNT_ID}"
           "/ai/run/@cf/openai/whisper-large-v3-turbo")
    corpo = {"audio": base64.b64encode(dati).decode()}
    if lingua != "auto":
        corpo["language"] = lingua
    if lingua in ("auto", "it"):
        corpo["initial_prompt"] = attachments._SUGGERIMENTO_VOCE  # «Ciao Jack» e non «cia»
    async with httpx.AsyncClient(timeout=attachments.attesa_trascrizione(len(dati) * 4 // 3)) as client:
        r = await client.post(url, json=corpo, headers={"Authorization": f"Bearer {config.CLOUDFLARE_API_TOKEN}"})
    if r.status_code >= 400:
        raise VoceError(f"Cloudflare {r.status_code}: {r.text[:150]}")
    d = r.json()
    risultato = d.get("result") if isinstance(d, dict) else None
    if not isinstance(risultato, dict):
        return "", lingua
    info = risultato.get("transcription_info") if isinstance(risultato.get("transcription_info"), dict) else {}
    return attachments._testo_parlato(risultato), str(info.get("language") or lingua).lower()


async def _trascrivi_mistral(dati: bytes, nome_file: str, lingua: str) -> tuple[str, str]:
    """Ultima riserva (Voxtral di Mistral): sul piano gratuito Mistral puo' usare le richieste per addestrarsi, per
    questo arriva solo dopo le altre due, quando la voce altrimenti non funzionerebbe affatto."""
    dati_form = {"model": "voxtral-mini-latest"}
    if lingua != "auto":
        dati_form["language"] = lingua
    async with httpx.AsyncClient(timeout=attachments.attesa_trascrizione(len(dati))) as client:
        r = await client.post("https://api.mistral.ai/v1/audio/transcriptions", data=dati_form,
                              files={"file": (nome_file or "voce.webm", dati)},
                              headers={"Authorization": f"Bearer {config.MISTRAL_API_KEY}"})
    if r.status_code >= 400:
        raise VoceError(f"Mistral {r.status_code}: {r.text[:150]}")
    d = r.json()
    if not isinstance(d, dict):
        return "", lingua
    return str(d.get("text") or "").strip(), str(d.get("language") or lingua).lower()


def trascrizione_attiva() -> bool:
    return bool(config.GROQ_API_KEY or (config.CLOUDFLARE_ACCOUNT_ID and config.CLOUDFLARE_API_TOKEN)
                or config.MISTRAL_API_KEY)


async def _con_correzioni(servizio, lingua: str) -> str:
    """Le stesse correzioni per le riserve: la frase corta capita in spagnolo si rifa' in italiano, e le frasi
    inventate sul silenzio si buttano. Prima valevano solo per il primo servizio."""
    testo, riconosciuta = await servizio(lingua)
    if attachments.da_rifare_in_italiano(lingua, riconosciuta, testo):
        try:
            testo, _ = await servizio("it")
        except (VoceError, httpx.HTTPError, ValueError):
            pass  # resta la prima: meglio quella che niente
    return attachments.pulisci_trascrizione(testo)


async def trascrivi(dati: bytes, nome_file: str = "voce.webm", lingua: str = "auto") -> str:
    """lingua "auto": la capisce da sola (con l'italiano favorito sulle frasi corte). Tre servizi uno dopo l'altro:
    il 22/12 Groq e Cloudflare erano finiti insieme e la voce non capiva piu' niente (errore 503). Qualunque
    problema di uno (anche la rete o un servizio bloccato) fa passare subito al successivo."""
    errori: list[str] = []
    if config.GROQ_API_KEY:
        try:
            return await attachments.transcribe_audio(dati, nome_file, lingua)
        except (attachments.AttachmentError, httpx.HTTPError, ValueError) as exc:
            errori.append(f"Groq: {exc}")
    if config.CLOUDFLARE_ACCOUNT_ID and config.CLOUDFLARE_API_TOKEN:
        try:
            return await _con_correzioni(lambda l: _trascrivi_cloudflare(dati, l), lingua)
        except (VoceError, httpx.HTTPError, ValueError) as exc:
            errori.append(str(exc) or repr(exc))
    if config.MISTRAL_API_KEY:
        try:
            return await _con_correzioni(lambda l: _trascrivi_mistral(dati, nome_file, l), lingua)
        except (VoceError, httpx.HTTPError, ValueError) as exc:
            errori.append(str(exc) or repr(exc))
    if errori:
        print("[voce] trascrizione non riuscita: " + " | ".join(e[:220] for e in errori), file=sys.stderr)
        raise VoceError("Non sono riuscito a capire: riprova tra un attimo.")
    print("[voce] per trascrivere serve GROQ_API_KEY (gratis su console.groq.com) o Cloudflare nelle impostazioni del server")
    raise VoceError("Capire la voce non è ancora attivo su questo Jack.")
