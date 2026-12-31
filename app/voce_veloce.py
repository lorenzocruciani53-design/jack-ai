"""Risposta a voce: deve partire subito. Un modello rapido, a pezzi, con istruzioni
brevi e senza strumenti. Se per rispondere servono strumenti (web, meteo, promemoria, PC...)
il modello lo dice con un segnale e si passa al percorso normale di Jack."""
from __future__ import annotations

import asyncio
import json
import re
import time
from datetime import datetime

import httpx

from . import config, promemoria, quote_ai, scelta_ai, voce

# Chi risponde a voce (servizio, modello), dal primo. Per chiacchierare conta partire subito. Per una domanda vera conta chi ne sa di piu':
# nell'esame del 23/12/2026 i due di Groq ne sbagliavano quasi una su due (i modi di dire, l'IMU, le ferie) e partivano solo mezzo
# secondo prima. gpt-oss ha un centinaio di risposte al giorno, le stesse di chi ricontrolla le domande difficili.
_OSS, _SUPER, _QWEN = ("groq", "openai/gpt-oss-120b"), ("nvidia_nim", "nvidia/nemotron-3.5-super-vl-120b-a12b"), ("groq", "qwen/qwen3.8-27b")
PER_CHIACCHIERARE, PER_SAPERE = (_OSS, _QWEN, _SUPER), (_SUPER, _OSS, _QWEN)
_SUBITO_DI_NUOVO = 0.4   # secondi: un attimo dopo un «troppe richieste» lo stesso modello quasi sempre risponde (misurato il 24/12/2026)
_CHIAVE = {"groq": lambda: config.GROQ_API_KEY, "nvidia_nim": lambda: config.NVIDIA_NIM_API_KEY}
SEGNALE = "[STRUMENTI]"
_SEGNO_STORTO = re.compile(r"\[[^\[\]\n]{0,40}\]?\W*")  # «[Jewels_1]»: il segnale scritto male dal modello piu' piccolo, e a voce si sentiva quello (23/12/2026)
_URL = {"groq": "https://api.groq.com/openai/v1/chat/completions", "nvidia_nim": "https://integrate.api.nvidia.com/v1/chat/completions"}

# A voce le parole arrivano dalla trascrizione, che ne storpia qualcuna: Jack rispondeva alla parola sbagliata (22/12/2026).
DETTATURA = ("Quello che dice l'utente arriva dalla trascrizione della voce, che a volte scambia una parola con una che suona "
             "simile: se una parola li' non c'entra, capisci dal resto della frase quale voleva dire e rispondi a quella, senza farglielo "
             "notare. Una parola strana o straniera in mezzo all'italiano di solito sono parole comuni divise o unite male: rileggila come suona e "
             "scegli la cosa piu' normale da chiedere, mai un titolo o un prodotto inventato. Chi parla si ferma, si corregge, ripete, sbadiglia o lascia una frase a meta': vale quello che voleva dire. Quando il senso piu' "
             "probabile e' chiaro rispondi a quello, senza chiedere conferma; chiedi, in poche parole, solo se le letture possibili "
             "sono davvero diverse, o se si tratta di scrivere a qualcuno, pagare o cancellare. ")

ISTRUZIONI = (
    "Sei Jack, un assistente AI, creato da Lorenzo Cruciani e Gianluca Neroni. "
    "Stai parlando a voce: rispondi sempre nella lingua in cui ti parla l'utente (qualsiasi lingua, anche se queste istruzioni sono in italiano), corretta e naturale, "
    "come in una telefonata tra amici, "
    "cominciando subito dalla risposta, senza premesse ne' «ci penso» o «un attimo». Di solito bastano 1-3 frasi brevi; "
    "ma se l'utente ti chiede una cosa lunga (contare, una storia, una ricetta, spiegare passo passo) falla per intero, "
    "senza rifiutare. Niente elenchi puntati, simboli, emoji, link o codice. I numeri scrivili in cifre («4.805 metri», «le 8:30», "
    "«28,35»): la voce li legge bene, e scritti a parole si sbagliano; i segni a parole (euro, per cento, piu', per). "
    f"{DETTATURA}"
    "Non inventare: se non sei sicuro dillo. Non dire mai di aver fatto qualcosa: qui non fai azioni. Non annunciare niente per dopo («te lo "
    "scrivo in chat», «ora ti preparo»): c'e' solo quello che dici adesso. Per l'utente "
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
    f"Rispondi nella lingua in cui ti parla l'utente. {DETTATURA}Usa gli strumenti quando servono (una sola ricerca se "
    "basta) e rispondi con quello che hanno trovato, senza inventare. Non dire MAI di aver fatto "
    "un'azione (promemoria, ricordare, creare, agire sul computer) se non hai chiamato in questa risposta lo "
    "strumento che la fa: per un promemoria chiama subito crea_promemoria, con data e ora in formato "
    "AAAA-MM-GGTHH:MM. Sai gia' che ore sono.\n"
)

_PARLA = {"en": "[App note: the user is speaking English, so talk to them in English.", "es": "[Nota de la app: el usuario habla español, háblale en español.",
          "fr": "[Note de l'app : l'utilisateur parle français, réponds-lui en français.", "de": "[Hinweis der App: Der Nutzer spricht Deutsch, antworte ihm auf Deutsch.",
          "pt": "[Nota da app: o utilizador fala português, responda em português.", "altra": "[App note: talk to the user in the language of their last sentence, not in Italian."}


# In inglese un titolo da solo («the sound of silence») non e' uno che parla: serve un verbo o una persona.
_PARLA_LUI = re.compile(r"(?i)\b(?:i|i'm|i've|i'll|you|me|my|we|our|it|he|she|they|is|are|was|do|does|did|can|could|should|would|will|what|what's|how|when|where|why|who|which|please|tell|give|show|help|write|make)\b")


def nota_lingua(messaggio: str, scelta: str = "", storia: list[dict] = (), scritta: bool = False) -> str:
    """Accanto alla frase, nella sua lingua: con le istruzioni e la chat in italiano, a una domanda in inglese Jack rispondeva in
    italiano. scelta: la lingua delle risposte decisa dall'utente nelle impostazioni, che vince sempre.
    scritta: in chat si incollano anche testi stranieri da farsi spiegare: vale solo una frase sua, corta, in una chat che non era in italiano."""
    lingua = "" if scelta else voce.lingua_certa(messaggio)
    if not lingua:
        return ""
    if scritta and lingua != "altra":
        parole = re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)*", messaggio.lower())
        sue = sum(p.replace("’", "'") in voce._SOLO_LORO[lingua] for p in set(parole))
        prima_lui = [m["content"] for m in storia if m.get("role") == "user" and isinstance(m.get("content"), str)]
        basta = 1 if lingua in ("en", "de") and len(parole) <= 5 or re.search(r"[¿¡ñ]", messaggio) else 2
        if (not 4 <= len(parole) <= 40 or sue < basta or lingua == "en" and not _PARLA_LUI.search(messaggio) or "call center" in messaggio.lower()
                or any(voce.lingua_certa(p) != lingua for p in prima_lui[-2:])):
            return ""
    prima = next((m["content"] for m in reversed(storia) if m.get("role") == "assistant" and isinstance(m.get("content"), str)), "")
    if lingua != "altra" and prima.rstrip().endswith("?") and len(messaggio.split()) <= 6 and voce.lingua_certa(prima) != lingua:
        return ""  # «Che canzone vuoi?» «The sound of silence»: e' la risposta, non un cambio di lingua
    return f"\n\n{_PARLA[lingua]} Words they ask you to translate or quote stay in the language they ask for.]"


# Strumenti, pagine e appunti dell'app sono in italiano, e un'AI piccola risponde nella lingua dell'ultima cosa che ha letto: «Wetter in Rom morgen» aveva la nota accanto, e dopo le
# previsioni la risposta era in italiano; «hôtel pas cher à Rome demain» lo diventava dopo un controllo (31/12/2026, con un'AI vera). Sta in fondo all'ultimo messaggio, a ogni passo.
_RISPONDI = {"en": "[App note: reply in English, even if the results and notes above are in Italian. A translation, or a text wanted in another language, stays in that language.]",
             "es": "[Nota de la app: responde en español, aunque los resultados y las notas de arriba estén en italiano. Una traducción, o un texto pedido en otro idioma, se queda en ese idioma.]",
             "fr": "[Note de l'app : réponds en français, même si les résultats et les notes ci-dessus sont en italien. Une traduction, ou un texte demandé dans une autre langue, reste dans cette langue.]",
             "de": "[Hinweis der App: Antworte auf Deutsch, auch wenn die Ergebnisse und Notizen oben auf Italienisch sind. Eine Übersetzung oder ein in einer anderen Sprache gewünschter Text bleibt in dieser Sprache.]",
             "pt": "[Nota da app: responda em português, mesmo que os resultados e as notas acima estejam em italiano. Uma tradução, ou um texto pedido noutra língua, fica nessa língua.]",
             "altra": "[App note: reply in the language of the user's last sentence, even if the results and notes above are in Italian.]"}


def _che_lingua_vuole(chiesto: str, prefs: dict, storia: list[dict]) -> str:
    """La lingua della risposta quando non e' l'italiano, "" se e' l'italiano o non si sa. Vince quella delle impostazioni, poi quella in cui ha appena scritto; «and tomorrow?», o un messaggio che non dice niente, resta nella lingua della chat o dell'app."""
    from . import fatto_lingue, note_tradotte, preferenze   # qui: si appoggiano a mezzo programma
    if (scelta := prefs.get("lingua") or "") in preferenze.LINGUE:
        return "" if scelta == "it" else scelta
    if scritta := voce.lingua_della_domanda(chiesto):
        return scritta
    if nota_lingua(chiesto, "", storia, scritta=True):
        return voce.lingua_certa(chiesto)
    if chiara := fatto_lingue.chiara(chiesto):   # «que tiempo hara en Roma esta semana?»: senza accenti la risposta usciva tutta in italiano (31/12/2026)
        return chiara
    if fatto_lingue.lingua(chiesto) == "it" or set(re.findall(r"[a-zà-öø-ÿ]+", chiesto.lower())) & (voce._SOLO_ITALIANE | voce._CERCA_ITALIANO):
        return ""
    if len(chiesto.split()) <= 6:
        prima = {chi: next((m["content"] for m in reversed(storia) if m.get("role") == chi and isinstance(m.get("content"), str)), "") for chi in ("user", "assistant")}
        if (sua := voce.lingua_della_domanda(prima["user"])) and note_tradotte._che_lingua(prima["assistant"]) == sua:
            return sua
    return app if (app := prefs.get("lingua_app") or "") in preferenze.LINGUE and app != "it" else ""


def in_fondo(chiesto, prefs: dict, storia: list[dict] = ()) -> str:
    """Il promemoria da mettere in fondo all'ultimo messaggio a ogni passo. "" = si risponde in italiano, o non si sa in che lingua."""
    from . import preferenze
    lingua = _che_lingua_vuole(chiesto, prefs, storia) if isinstance(chiesto, str) and chiesto.strip() else ""
    return lingua and (_RISPONDI.get(lingua) or f"[Nota dell'app: rispondi in {preferenze.LINGUE[lingua]}, anche se i risultati e le note qui sopra sono in italiano. Una traduzione, o un testo che vuole in un'altra lingua, resta in quella lingua.]")


# Quando l'app ha gia' cercato sul web (ai_router, da_cercare): i risultati bastano quasi sempre, e qui l'italiano e' migliore e la
# risposta immediata. Se non bastano il modello lo segnala, e si passa alla strada con gli strumenti.
_DAL_WEB = (f"\n\n[Nota dell'app: la ricerca sul web per questa domanda e' gia' fatta, i risultati sono qui sotto. Rispondi con quelli, in 1-3 "
            f"frasi, senza leggere indirizzi. Se la risposta li' non c'e', scrivi soltanto {SEGNALE}.]\n")
_NIENTE_DAL_WEB = ("\n\n[Nota dell'app: ho appena cercato sul web e non e' uscito niente. Se la risposta la sai, dilla; se non sei sicuro di un "
                   "numero o di una data, dillo in poche parole.]")

# Azioni e notizie fresche: mai dalla scorciatoia, o Jack direbbe "fatto" senza aver fatto niente.
# Parole intere o forme d'azione («segnami», «creami», «apri»), non pezzi di parola: «fotosintesi», «insegnami», «in
# generale», «ultimamente», «creativo», «filetto», «reazione», «domanda», «risposta», «giornalista» o «aprile»
# mandavano sulla strada lenta (1,5-3 secondi in piu' prima della prima parola) una frase su due (22/12).
# Le frasi da provare sono in tests/test_voce_veloce_strada.py: ogni azione che prima andava lenta ci va ancora.
_DEL_TEMPO = re.compile(r"(?i)meteo|che tempo|piov\w*|nevic\w*|temperatur\w*")   # con le previsioni gia' accanto alla domanda (cielo.py) lo strumento non serve
_SERVE_STRUMENTO = re.compile(
    r"ricord|promemoria|(?<!pre)avvis|svegli|appuntament|\bsegn(?:a|i|ami|ati|alo|ala|ali|amelo|atelo|are|arlo|arla|armi|arti|ato|ata)\b|"
    r"annota|memorizz|dimentic|\bsalv(?:a|ami|ati|alo|ala|ali|ale|amelo|atelo|are|arlo|arla|ato|ata|ataggio)\b|"
    r"\bcerc(?:a|ami|alo|ala|ali|ale|amelo|are|arlo|arla|armi|ato|ata|ando)\b|ricerc|notizi|\bultim[aeio]\b|"
    r"meteo|che tempo|piov|nevic|temperatur|prezz[oi]|quanto cost|quanto val|quotazion|bitcoin|borsa|\bazion[ie]\b|"
    r"\brisultat[oi]\b(?!\s+(?:di|del|della|dello|dell')\s*[\d(])|partita|classifica|orari|apert[oi]|apertur|chiusur|"
    r"\bapre\b|\bchiude\b|\bimmagin[ei]\b|\bfoto(?:grafi\w*)?\b|disegn|video|"
    r"\bcre(?:a|ami|amene|ale|alo|ala|ali|are|arlo|arla|armi)\b|\bgener(?:a|ami|alo|ala|are|arlo|arla|armi)\b|"
    r"\bapri(?:mi|lo|la|li|re|rlo|rla)?\b|chiudi|spegni|accendi|riavvia|volume|luminosit|schermo|computer|\bpc\b|"
    r"\bfiles?\b|cartell[ae]|"
    r"\bmand(?:a|ami|agli|ale|alo|ala|ali|amelo|atelo|aglielo|are|arlo|arla|arle|argli|armi|ato|ata|ati)\b|\binvi[aoi]\w*|"
    # «Mi scrivi una poesia?» la scrive la voce veloce; «Scrivi a Marco» e «scrivigli» no.
    r"\bscriv(?:i|imi|igli|ile|ere|ergli|erle)\b(?!\s+(?:una?|un'|qualche)\s*(?:poesia|poesie|storia|storie|canzone|"
    r"racconto|filastrocca|barzelletta|frase|frasi|rima|rime|tema|riassunto|haiku|indovinell[oi]))|"
    r"elimina|cancella|blocca|account|internet|online|\bchat\b|abbiamo (detto|parlato)|"
    # app collegate (Impostazioni > Connettori): musica, mail, calendario, documenti
    r"spotify|musica|canzon|brano|suona|\bmetti\b|\bin pausa\b|^\W*pausa\W*$|playlist|riproduc|mail|\bposta\b|"
    r"calendari|agenda|impegn|evento|documento|\bdrive\b|notion|todoist|dropbox|"
    # cose da fare, contatti, viaggi, video e appunti (anche dagli Echo con la skill di Alexa)
    r"attivit|da fare|devo fare|\blist[ae]\b|contatt|numero di|\btelefon(?:a|ami|agli|are|ata)\b|\btelefono di\b|"
    r"\bvol[oi]\b|hotel|albergh|youtube|appunt|\bnot[ae]\b|prenot|whatsapp|telegram|\bsms\b|"
    # «Chiamami tra due minuti»: e' Jack che ti chiama, serve lo strumento.
    r"\b(?:ri)?chiama(?:mi|rmi)\b|onenote|evernote|slack|riunion",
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
# Secondi per la prima parola (di solito ne basta mezzo): se il servizio e' in coda tocca al prossimo, e per qualche minuto si parte da un altro. Una pausa
# a meta' frase e' un'altra cosa: li' si aspetta, se no la risposta restava mozza.
_PRIMA_PAROLA = {"nvidia_nim": 3.5}
_PAUSA = httpx.Timeout(20, connect=3, read=8)
LENTE: dict[tuple[str, str], float] = {}  # (servizio, modello) -> fino a quando si prova per ultimo. Ci scrive anche la gara della chat (ai_router._Gara)
RIPOSO_LENTA = 180
LA_REGOLA = 3.5  # secondi che a voce si aspettano le pagine su una regola (regole.py): poi si risponde con quello che si sa, dicendo se non si e' sicuri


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
# A «hai chiuso WhatsApp?» o «hai pagato?» anche «Sì.» puo' essere falso: li' si aspetta la fine di ogni frase (il filtro dice quando: tutto()).
_OGNI_FRASE = re.compile(r"\S")
_FINE_FRASE = re.compile(r"[.!?…](?=\s)|\n")
_TROPPO_TRATTENUTO = 400
# «No, non si buttano nel secco»: la prima parola aspetta quello che la segue (un attimo: la voce comincia comunque da li'), perche' si possa togliere
# se dice il contrario (formato.prima_parola, il filtro la da' come `apertura`).
_SI_O_NO = re.compile(r"(?i)\s*(?:s[iì]|no)\s*[,.:;!]+\s+")
_FINE_PEZZO = re.compile(r"[.!?…:;,](?=\s)|\n")


class _Uscita:
    """Il testo che arriva dal modello, passato a `pezzo` man mano: con un filtro, le frasi a rischio escono solo
    intere e controllate. `detto` e' quello che e' uscito davvero (la risposta da salvare)."""

    def __init__(self, pezzo, filtro=None):
        self.pezzo, self.filtro = pezzo, filtro
        self.letto = 0  # quanto del testo del modello e' gia' passato
        self.detto = ""
        self.maiuscola = False  # tolta la prima parola, comincia da quella dopo

    def _manda(self, testo: str) -> None:
        if self.maiuscola and testo.strip():
            testo, self.maiuscola = testo.lstrip()[:1].upper() + testo.lstrip()[1:], False
        if testo:
            self.pezzo(testo)
            self.detto += testo

    def avanza(self, testo: str, fine: bool = False) -> None:
        self._passa(testo, fine)
        manca = getattr(self.filtro, "in_fondo", None) if fine else None
        if manca and (verita := manca(self.detto)):   # «Il campo è tuo giovedì.»: nessuna frase e' falsa per le regole, ma nessuno l'ha prenotato
            self._manda((" " if self.detto.strip() else "") + verita)

    def _passa(self, testo: str, fine: bool) -> None:
        if not self.filtro:
            self._manda(testo[self.letto:])
            self.letto = len(testo)
            return
        apertura = getattr(self.filtro, "apertura", None) if not self.letto else None
        if apertura and (prima := _SI_O_NO.match(testo)):
            pezzo = _FINE_PEZZO.search(testo, prima.end())
            if not (pezzo or fine or len(testo) > _TROPPO_TRATTENUTO):
                return
            inizio = testo[:pezzo.end() if pezzo else len(testo)]
            if apertura(inizio) != inizio:
                self.letto, self.maiuscola = prima.end(), True
        while self.letto < len(testo):
            resto = testo[self.letto:]
            rischio = (_OGNI_FRASE if getattr(self.filtro, "tutto", bool)() else _DA_CONTROLLARE).search(resto)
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


def _contesto_per_voce(contesto: str, tetto: int = 3000) -> str:
    """Quello che Jack sa dell'utente, per la voce veloce, al massimo `tetto` caratteri. Prima si tagliava la fine: con
    tanti ricordi sparivano proprio le ultime righe, cioe' nome, tono, lingua, istruzioni personali e piano (a voce chi
    aveva chiesto il Lei o l'inglese riceveva il tu e l'italiano). Ora restano l'inizio e la fine, e salta il mezzo:
    i ricordi in piu'."""
    contesto = contesto or ""
    if len(contesto) <= tetto:
        return contesto
    testa = contesto[: tetto // 3]
    coda = contesto[-(tetto - len(testa) - 3):]
    if "\n" in testa.strip("\n"):
        testa = testa.rsplit("\n", 1)[0]  # mai una riga a meta'
    if "\n" in coda:
        coda = coda.split("\n", 1)[1]
    return testa + "\n…\n" + coda


RECENTI = 8          # gli ultimi messaggi restano con le loro parole
PEZZO = 600          # lettere di ciascuno (dell'ultima risposta di Jack il doppio)
PRIMA_FRASE = 120    # delle frasi dette prima dall'utente resta questo...
PRIMA_LETTERE = 700  # ...e in tutto questo, circa 200 token: a voce le risposte gratuite sono contate
_VUOTA = re.compile(r"(?i)^\W*(?:s[iì]|no|ok(?:ay)?|va bene|bene|grazie(?: mille)?|certo|continua|vai(?: avanti)?|avanti|e poi|"
                    r"ciao(?: jack)?|perfetto|esatto|giusto|capito|dai|dimmi|ancora|non (?:lo )?so)?\W*$")


_LINK = re.compile(r"!?\[([^\]]*)\]\([^)\s]*\)|https?://\S+")  # allegati e indirizzi: di quelli lunghissimi resta il nome


def _corto(testo: str, tetto: int) -> str:
    """Intero se ci sta; se no l'inizio e la fine. Prima restava solo l'inizio: a «continua» Jack non vedeva dov'era
    arrivato con la storia."""
    if len(testo) <= tetto:
        return testo
    inizio = tetto // 3
    return testo[:inizio].rstrip() + " […] " + testo[inizio - tetto:].lstrip()


def _recenti(storia: list[dict]) -> list[dict]:
    ultimi = [m for m in storia[-RECENTI:] if m.get("role") in ("user", "assistant")]
    di_jack = next((m for m in reversed(ultimi) if m["role"] == "assistant"), None)
    return [{"role": m["role"], "content": _corto(str(m.get("content") or ""), PEZZO * 2 if m is di_jack else PEZZO)}
            for m in ultimi]


def _detto_prima(storia: list[dict], riassunto: str = "") -> str:
    """Quello che viene prima degli ultimi messaggi, in poche righe: le frasi dell'utente e, nelle chat lunghe, il
    riassunto (riassunto_chat.py), che a questa strada non arrivava. Senza, dopo quattro scambi a voce Jack non sapeva
    piu' il nome, la citta' o i gusti appena detti."""
    frasi, spazio = [], PRIMA_LETTERE
    for m in reversed(storia[:-RECENTI]):
        t = str(m.get("content") or "") if m.get("role") == "user" else ""
        t = " ".join(_LINK.sub(lambda x: x.group(1) or "", t).split())
        if _VUOTA.match(t):
            continue
        t = _corto(t, PRIMA_FRASE)
        spazio -= len(t) + 3
        if spazio < 0:
            break
        frasi.append(f"«{t}»")
    righe = []
    inizio = " ".join((riassunto or "").split(":\n", 1)[-1].split())  # senza le spiegazioni: solo cosa vi siete detti
    if inizio:
        righe.append("Com'e' cominciata: " + _corto(inizio, PRIMA_LETTERE))
    if frasi:
        righe.append("L'utente ha detto: " + " ".join(reversed(frasi)))
    if not righe:
        return ""
    return "\nPRIMA, IN QUESTA CONVERSAZIONE (per ricordare: rispondi solo all'ultima frase)\n" + "\n".join(righe) + "\n"


def per_un_testo(storia: list[dict], messaggio: str, contesto: str, fuso=None, riassunto: str = "") -> list[dict]:
    """La richiesta di un testo («scrivi a mia suocera che…») per l'AI che in chat scrive le lettere: quella svelta scriveva «lo dispiace davvero» (30/12/2026)."""
    return [{"role": "system", "content": f"{ISTRUZIONI}\n{adesso(fuso)}{_contesto_per_voce(contesto)}{_detto_prima(storia, riassunto)}"},
            *_recenti(storia), {"role": "user", "content": messaggio}]


async def rispondi(storia: list[dict], messaggio: str, contesto: str, pezzo, fuso=None, filtro=None,
                   riassunto: str = "", nota: str = "", dal_web: str | None = None, chiacchiera: bool = False, cielo_visto: bool = False,
                   riservati: bool = False) -> str | None:
    """La risposta (e `pezzo(testo)` man mano che arriva), oppure None se va usato il
    percorso normale. fuso = quello in cui vive l'utente (vedi adesso): senza, l'ora italiana.
    filtro(frase) -> frase: controlla le frasi a rischio prima che escano (vedi _DA_CONTROLLARE).
    riassunto: nelle chat lunghe, quello dei messaggi vecchi, che `storia` non ha.
    nota: accanto alla frase dell'utente, quello che l'app sa gia' (i conti con le date, in che lingua parla).
    dal_web: i risultati della ricerca gia' fatta dall'app ("" se non e' uscito niente, None se non ha cercato).
    chiacchiera: due parole tra amici, non una domanda (vedi PER_CHIACCHIERARE). riservati: ci sono dati che solo chi non addestra
    coi testi puo' leggere."""
    if not any(chiave() for chiave in _CHIAVE.values()) or serve_strumento(_DEL_TEMPO.sub(" ", messaggio) if cielo_visto else messaggio) and not dal_web:
        return None
    nota += "" if dal_web is None else _DAL_WEB + dal_web[:4500] if dal_web else _NIENTE_DAL_WEB
    messaggi = [{"role": "system", "content": f"{ISTRUZIONI}\n{adesso(fuso)}{_contesto_per_voce(contesto)}"
                                              f"{_detto_prima(storia, riassunto)}"},
                *_recenti(storia), {"role": "user", "content": messaggio + nota}]
    passeggero, di_nuovo = quote_ai.RIPOSI_PASSEGGERI[0], set()   # chi ha detto «troppe richieste» un attimo fa: si prova lo stesso, e una volta si richiede
    coda = sorted(PER_CHIACCHIERARE if chiacchiera else PER_SAPERE, key=lambda m: LENTE.get(m, 0) > time.monotonic())
    while coda:
        servizio, modello = chi = coda.pop(0)
        # Un modello con la quota finita (anche per le altre risposte di Jack) non si richiama a ogni frase: si passa
        # subito al successivo invece di aspettare ogni volta il suo rifiuto.
        if (not _CHIAVE[servizio]() or servizio == "nvidia_nim" and (riservati or not scelta_ai.permessa(servizio))
                or not quote_ai.disponibile(servizio, modello) and (quote_ai.torna_tra(servizio, modello) or 99) > passeggero):
            continue
        testo, uscita = "", _Uscita(pezzo, filtro)
        corpo = {"model": modello, "messages": messaggi, "stream": True, "max_tokens": 1200, **scelta_ai.parametri(servizio, modello, scelta_ai.SPENTO)}
        fretta = {"timeout": _PAUSA} if servizio == "nvidia_nim" else {}
        limite = asyncio.timeout(_PRIMA_PAROLA.get(servizio, 6))
        try:
            async with limite, _rete().stream("POST", _URL[servizio], json=corpo, headers={"Authorization": f"Bearer {_CHIAVE[servizio]()}"}, **fretta) as r:
                if r.status_code >= 400:
                    _segnala(modello, r.status_code)
                    try:
                        grezzo = (await r.aread()).decode("utf-8", "replace")[:500]
                    except httpx.HTTPError:
                        grezzo = ""
                    quote_ai.da_errore(servizio, modello, r.status_code, grezzo, r.headers)
                    if chi not in di_nuovo and (quote_ai.torna_tra(servizio, modello) or 99) <= passeggero:
                        di_nuovo.add(chi)
                        coda.insert(0, chi)
                        await asyncio.sleep(_SUBITO_DI_NUOVO)
                    continue
                async for riga in r.aiter_lines():
                    if not riga.startswith("data: {"):
                        continue
                    scelte = json.loads(riga[6:]).get("choices") or [{}]
                    testo += scelte[0].get("delta", {}).get("content") or ""
                    if testo and limite.when() is not None:
                        limite.reschedule(None)
                    inizio = testo.lstrip()
                    # Finche' potrebbe essere il segnale non si dice niente.
                    if SEGNALE.startswith(inizio[: len(SEGNALE)]) or _SEGNO_STORTO.fullmatch(inizio):
                        continue
                    if "<think>" in testo:
                        break
                    uscita.avanza(testo)
        except (httpx.HTTPError, ValueError, TimeoutError) as exc:
            if isinstance(exc, (TimeoutError, httpx.TimeoutException)):
                LENTE[(servizio, modello)] = time.monotonic() + RIPOSO_LENTA
            if uscita.letto:
                uscita.avanza(testo, fine=True)
                return uscita.detto.strip()  # gia' detto a meta': non si ricomincia
            continue
        if SEGNALE in testo or testo.strip() and _SEGNO_STORTO.fullmatch(testo.strip()):
            return None
        pulito = testo.split("<think>", 1)[0]  # il ragionamento ad alta voce non si dice
        if pulito.strip() and not SEGNALE.startswith(pulito.strip()[:len(SEGNALE)]):
            uscita.avanza(pulito, fine=True)
            if uscita.detto.strip():
                return uscita.detto.strip()
    return None
