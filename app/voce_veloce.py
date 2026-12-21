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


# Le parole da cui puo' partire una frase falsa su chi e' Jack («sono Llama, creato da Meta») o su un'azione che a voce
# non ha fatto («ho mandato il messaggio»): da li' si aspetta la fine della frase, la si controlla intera e solo dopo
# la si fa dire. Il resto esce subito come prima: la voce legge comunque solo frasi intere (o la prima fino alla
# virgola), quindi l'attesa e' al massimo quella di una frase, e solo per queste.
_DA_CONTROLLARE = re.compile(
    r"(?i)(?<![\w'’])(?:io|sono|mi chiamo|mi hanno|mi ha|ho|l'ho|l’ho|gliel'ho|gliel’ho|abbiamo|"
    r"(?:creat|svilupp|addestrat|realizzat|progettat|basat)\w*|i am|i'm|i was|i've|i have|i use|i run|my name|"
    # «Ti chiamo domani», «te lo ricordero'», «vi faro' sapere», «mi faccio vivo»: promesse che qui nessuno mantiene.
    # Parole singole: una frase si trattiene solo se la parola arriva intera, e «lavoro con» arrivava a pezzi («Lavoro»
    # usciva da solo e «con» non bastava piu'). Anche i nomi dei modelli: «I am Llama» si ferma su «Llama».
    r"ti|te|vi|mi|nome|modello|modelli|cofano|dietro|jack|uso|utilizzo|lavoro|funziono|giro|am|my|was|"
    r"llama|meta|gpt|chatgpt|openai|claude|anthropic|gemini|google|mistral|qwen|deepseek|kimi|grok|nvidia|nemotron|"
    # «Fatto!», «Messaggio inviato a Marco.», «Sveglia messa alle 7.» (21/12/2026): azioni dette senza «ho».
    r"fatto|messaggio|messaggi|mail|e-mail|email|promemoria|sveglia|evento|appuntamento|file|documento|nota|"
    r"prenotazione|ordine|pagamento|bonifico|"
    # Le altre lingue: «Soy Llama», «Je suis Gemini», «Ich bin...», «Fui creado por...», «Sou...».
    r"soy|fui|me llamo|je suis|je m'appelle|j'ai été|ich bin|ich wurde|sou|eu sou|me chamo|"
    r"cread\w*|desarrollad\w*|entrenad\w*|cré\w*|développ\w*|entwickelt|erstellt|criad\w*|desenvolvid\w*)(?![\w'’])")
_FINE_FRASE = re.compile(r"[.!?…](?=\s)|\n")
_TROPPO_TRATTENUTO = 400


class _Uscita:
    """Il testo che arriva dal modello, passato a `pezzo` man mano: con un filtro, le frasi a rischio escono solo
    intere e controllate. `detto` e' quello che e' uscito davvero (la risposta da salvare)."""

    def __init__(self, pezzo, filtro=None):
        self.pezzo, self.filtro = pezzo, filtro
        self.letto = 0  # quanto del testo del modello e' gia' passato
        self.detto = ""

    def _manda(self, testo: str) -> None:
        if testo:
            self.pezzo(testo)
            self.detto += testo

    def avanza(self, testo: str, fine: bool = False) -> None:
        if not self.filtro:
            self._manda(testo[self.letto:])
            self.letto = len(testo)
            return
        while self.letto < len(testo):
            resto = testo[self.letto:]
            rischio = _DA_CONTROLLARE.search(resto)
            if not rischio:
                # L'ultima parola puo' essere a meta' («h» di «ho»): si tiene finche' non e' intera.
                taglio = len(resto) if fine else max(resto.rfind(" "), resto.rfind("\n")) + 1
                self._manda(resto[:taglio])
                self.letto += taglio
                return
            self._manda(resto[:rischio.start()])
            self.letto += rischio.start()
            resto = testo[self.letto:]
            fine_frase = _FINE_FRASE.search(resto)
            if fine_frase:
                taglio = fine_frase.end()
            elif fine or len(resto) > _TROPPO_TRATTENUTO:
                taglio = len(resto)
            else:
                return  # si aspetta la fine della frase
            frase = resto[:taglio]
            # Il filtro vede anche l'inizio della frase gia' detto: «Non ho mandato niente» e' la verita', non una
            # bugia (senza il «Non» davanti, «ho mandato niente» sembrava un'azione inventata).
            gia_detto = self.detto[max(self.detto.rfind(c) for c in ".!?…\n") + 1:]
            controllata = self.filtro(frase, gia_detto)
            if controllata != frase:
                # Gli spazi intorno restano quelli di prima: la frase nuova si attacca come quella vecchia.
                spazi = frase[len(frase.rstrip()):]
                controllata = (controllata.strip() + spazi) if controllata.strip() else ""
                if controllata and self.detto.strip() and self.detto.rstrip()[-1] not in ".!?…:\n":
                    controllata = controllata[0].lower() + controllata[1:]  # «Certo, questo pero'...»
            self._manda(controllata)
            self.letto += taglio


async def rispondi(storia: list[dict], messaggio: str, contesto: str, pezzo, fuso=None, filtro=None) -> str | None:
    """La risposta (e `pezzo(testo)` man mano che arriva), oppure None se va usato il
    percorso normale. fuso = quello in cui vive l'utente (vedi adesso): senza, l'ora italiana.
    filtro(frase) -> frase: controlla le frasi a rischio prima che escano (vedi _DA_CONTROLLARE)."""
    if not config.GROQ_API_KEY or serve_strumento(messaggio):
        return None
    messaggi = [{"role": "system", "content": f"{ISTRUZIONI}\n{adesso(fuso)}{contesto[:3000]}"}]
    messaggi += [{"role": m["role"], "content": str(m.get("content") or "")[:600]}
                 for m in storia[-8:] if m.get("role") in ("user", "assistant")]
    messaggi.append({"role": "user", "content": messaggio})
    for modello in MODELLI:
        testo, uscita = "", _Uscita(pezzo, filtro)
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
                    uscita.avanza(testo)
        except (httpx.HTTPError, ValueError):
            if uscita.letto:
                uscita.avanza(testo, fine=True)
                return uscita.detto.strip()  # gia' detto a meta': non si ricomincia
            continue
        if SEGNALE in testo:
            return None
        pulito = testo.split("<think>", 1)[0]  # il ragionamento ad alta voce non si dice
        if pulito.strip() and not SEGNALE.startswith(pulito.strip()[:len(SEGNALE)]):
            uscita.avanza(pulito, fine=True)
            if uscita.detto.strip():
                return uscita.detto.strip()
    return None
