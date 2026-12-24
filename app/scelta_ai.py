"""Quale AI risponde a cosa (22/12/2026, Lorenzo: «fare scegliere a Jack il modello migliore per fare una determinata cosa,
il migliore in quel campo»).

Prima quasi ogni messaggio andava alla stessa AI piccola, che per sbagliare meno pensava 8 secondi prima della prima
parola, e la si chiedeva a OpenRouter, che da' 50 risposte gratuite al giorno per tutto Jack: a mezzogiorno erano gia'
finite, e le AI che stanno solo li' non rispondevano mai. Adesso ogni richiesta ha una scaletta: le AI in ordine, dalla
migliore per quel campo (campi.py), ognuna dal servizio che ha posto suo. Se una e' piena o risponde vuoto tocca
subito alla prossima; se e' lenta a partire la prossima parte insieme a lei e risponde chi comincia prima; finita la scaletta
c'e' la catena di sempre (ai_router._chiama_libero).

COME SI CAMBIA CHI RISPONDE: solo CLASSIFICA, qui sotto. I nomi sono in CERVELLI. I numeri vengono dalle prove del 22/12
(31 domande vere in tutti i campi e 30 domande trappola, dalla strada vera di Jack): sono in MOTORI_AI.md, 3a.

Qui non si chiama nessuna AI e non si guarda se c'e' posto: lo fa ai_router, che conosce chiavi, quote e riposi."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

from . import campi

SPENTO, MEDIO, ALTO = "spento", "medio", "alto"   # quanto pensa prima di rispondere
_ORDINE = {SPENTO: 0, MEDIO: 1, ALTO: 2}


@dataclass(frozen=True)
class Cervello:
    dove: tuple[tuple[str, str], ...]   # (servizio, modello): dove si trova, dal posto con piu' quota
    addestra: bool = True               # chi lo offre gratis puo' usare i testi per addestrare: mai con dati riservati
    di_prova: bool = False              # condizioni d'uso «solo per prove»: fuori con SENZA_AI_DI_PROVA=1
    vede: bool = False                  # guarda le foto
    pensa_piano: bool = False           # pensando ci mette decine di secondi: con «medio» risponde diretto


CERVELLI: dict[str, Cervello] = {
    # Il piu' grande dei gratuiti con quota larga. Prima parola in 2 secondi, anche pensando un attimo.
    "ultra": Cervello((("nvidia_nim", "nvidia/nemotron-3-ultra-550b-a55b"),
                       ("openrouter", "nvidia/nemotron-3-ultra-550b-a55b:free")), di_prova=True),
    # Svelto e preciso anche senza pensare (12 domande di legge, tasse e salute su 12), vede le foto; meno portato per gli
    # strumenti. Se pensa, 14 secondi di attesa.
    "super": Cervello((("nvidia_nim", "nvidia/nemotron-3.5-super-vl-120b-a12b"),
                       ("openrouter", "nvidia/nemotron-3.5-super-vl:free")), di_prova=True, vede=True, pensa_piano=True),
    # Italiano ottimo, prima parola in un secondo; circa 170 risposte al giorno, e Cloudflare non addestra coi testi.
    "gemma": Cervello((("cloudflare", "@cf/google/gemma-4-26b-a4b-it"),), addestra=False, vede=True, pensa_piano=True),
    # Il gratuito piu' forte sulla carta (codice, lavori lunghi), ma sta solo su OpenRouter e a volte fa la fila 20 secondi.
    "glm": Cervello((("openrouter", "z-ai/glm-5.3:free"),), addestra=False),
    # Velocissimi, 100 risposte al giorno l'uno, richieste corte. Qwen c'e' anche su Cloudflare, ma li' costa come sei risposte
    # di Gemma, e quella quota serve anche a memoria, dettatura e foto.
    "oss": Cervello((("groq", "openai/gpt-oss-120b"), ("cloudflare", "@cf/openai/gpt-oss-120b")), addestra=False),
    "qwen": Cervello((("groq", "qwen/qwen3.8-27b"),), addestra=False),
}

# Per ogni campo le AI dalla migliore, con quanto devono pensare. Tra le gratuite la piu' brava quasi ovunque e' una sola
# (Ultra): cambia quanto pensa, e soprattutto chi viene dopo quando e' piena, che dipende dal campo:
# - azioni e notizie: chi usa bene gli strumenti (Super senza pensare risponde a memoria 4 volte su 16);
# - conti: Super fa 30 trappole su 30 anche senza pensare;
# - testi, idee, traduzioni: Gemma scrive il miglior italiano dopo Ultra;
# - consigli, salute e legge: Super, piu' informato; Gemma e' piu' generica.
CLASSIFICA: dict[str, tuple[tuple[str, str], ...]] = {
    campi.CHIACCHIERA: (("ultra", SPENTO), ("gemma", SPENTO), ("super", SPENTO), ("qwen", SPENTO)),
    campi.DOMANDA: (("ultra", SPENTO), ("super", SPENTO), ("gemma", SPENTO), ("oss", MEDIO)),
    campi.ATTUALITA: (("ultra", SPENTO), ("gemma", SPENTO), ("qwen", SPENTO), ("super", SPENTO)),
    campi.CONTI: (("ultra", MEDIO), ("super", SPENTO), ("oss", MEDIO), ("gemma", SPENTO)),
    campi.DECISIONE: (("ultra", MEDIO), ("super", SPENTO), ("gemma", SPENTO), ("oss", MEDIO)),
    campi.TESTO: (("ultra", SPENTO), ("gemma", SPENTO), ("super", SPENTO), ("qwen", SPENTO)),
    campi.TRADUZIONE: (("ultra", MEDIO), ("gemma", SPENTO), ("super", SPENTO), ("qwen", SPENTO)),
    campi.RIASSUNTO: (("ultra", SPENTO), ("super", SPENTO), ("gemma", SPENTO), ("qwen", SPENTO)),
    campi.CODICE: (("ultra", MEDIO), ("glm", MEDIO), ("super", SPENTO), ("gemma", SPENTO), ("qwen", SPENTO)),
    campi.PROCEDURA: (("ultra", SPENTO), ("super", SPENTO), ("gemma", SPENTO), ("oss", MEDIO)),
    campi.IDEE: (("ultra", SPENTO), ("gemma", SPENTO), ("super", SPENTO), ("qwen", SPENTO)),
    campi.DELICATO: (("ultra", MEDIO), ("super", SPENTO), ("gemma", SPENTO), ("oss", MEDIO)),
    campi.AZIONE: (("ultra", SPENTO), ("gemma", SPENTO), ("oss", MEDIO), ("super", SPENTO)),
}
PRIMA_DI_TUTTE = "ultra"   # la piu' brava: a chi oggi ha gia' scritto tanto (Gratis oltre la soglia) risponde per ultima
# Le foto in chat prima a Gemma: legge anche le scritte piccole e risponde in pochi secondi, mentre il controllo delle immagini di
# NVIDIA a volte e' fermo (503). Lo schermo del PC, guardato tante volte di fila, prima a Super: ha piu' quota.
FOTO, SCHERMO = "foto", "schermo"
CLASSIFICA[FOTO] = (("gemma", SPENTO), ("super", SPENTO))
CLASSIFICA[SCHERMO] = (("super", SPENTO), ("gemma", SPENTO))
# I lavori che si guardano prima di pagarli (opere.py), misurati il 23/12/2026 sulla stessa richiesta. Le bozze si aspettano con gli
# occhi sullo schermo: prima chi le scrive in 2 secondi (Super 11; Ultra, in coda, nessuna risposta in 25). Un'app e' codice lungo:
# gpt-oss la scrive intera in 5 secondi (con «alto» finisce il suo spazio pensando), Qwen si ferma a meta', Super ci mette piu' di un minuto.
BOZZE, PAGINE, APP = "bozze", "pagine", "app"
CLASSIFICA[BOZZE] = (("oss", MEDIO), ("qwen", SPENTO), ("super", SPENTO), ("gemma", SPENTO), ("ultra", SPENTO))
CLASSIFICA[PAGINE] = (("super", SPENTO), ("ultra", SPENTO), ("gemma", SPENTO), ("oss", MEDIO), ("qwen", SPENTO))
CLASSIFICA[APP] = (("oss", MEDIO), ("ultra", MEDIO), ("glm", MEDIO), ("super", SPENTO), ("qwen", SPENTO))
# Chi scrive una ricerca o una risposta ragionata a fondo (a_fondo.py): una quindicina di pagine da leggere, quindi chi ha spazio; gpt-oss e
# Qwen su Groq non ce la fanno. Il piano lo fanno le BOZZE, i conti e il controllo le PAGINE.
RICERCA = "ricerca"
CLASSIFICA[RICERCA] = (("super", MEDIO), ("ultra", MEDIO), ("gemma", SPENTO), ("glm", MEDIO), ("oss", MEDIO))
# Chi decide in un attimo se prima di rispondere conviene guardare sul web (smista.py): una riga sola, quindi le due piu' svelte.
SMISTA = "smista"
# Gemma (una riga le costa quasi niente) e poi Qwen quando Super dice di no: capire se uno sta male non puo' dipendere da una sola (24/12/2026).
CLASSIFICA[SMISTA] = (("super", SPENTO), ("gemma", SPENTO), ("qwen", SPENTO))
# Chi rilegge una risposta gia' data (rilettura.py): nessuno aspetta, quindi pensa. gpt-oss e Qwen no: hanno 100 risposte al giorno, servono a chi scrive.
RILEGGE = "rilegge"
CLASSIFICA[RILEGGE] = (("super", ALTO), ("ultra", MEDIO))
# E le cose che si vedono senza pensarci: gli errori d'italiano (bozze.py), se la risposta va d'accordo con le schede del manuale.
RIGUARDA = "riguarda"
CLASSIFICA[RIGUARDA] = (("super", SPENTO), ("gemma", SPENTO))
# Un progetto intero da controllare (progetti_controllo.py): tanto materiale da confrontare, quindi chi ha spazio e pensa. Chi rilegge e' un'altra.
PROGETTO, PROGETTO_RILEGGE = "progetto", "progetto_rilegge"
CLASSIFICA[PROGETTO] = (("ultra", MEDIO), ("super", MEDIO), ("gemma", SPENTO), ("glm", MEDIO), ("oss", MEDIO))
CLASSIFICA[PROGETTO_RILEGGE] = (("super", ALTO), ("ultra", MEDIO), ("gemma", SPENTO), ("glm", MEDIO), ("oss", MEDIO))
# Una domanda da ragionare a fondo (ragionamento.profonda) o un lavoro lungo, qualunque sia il campo.
A_FONDO = (("ultra", MEDIO), ("super", ALTO), ("glm", ALTO), ("oss", ALTO))

# Secondi senza nessun segno di vita (chi pensa ne da' mentre pensa) prima che parta anche la prossima AI: vince chi
# comincia prima (ai_router._Gara). Di solito la prima parola arriva in 1-2 secondi; quando il servizio e' in coda anche in 20.
PAZIENZA = {SPENTO: 3.0, MEDIO: 4.0, ALTO: 6.0}
# E dopo quanti la si lascia del tutto.
ATTESA = {SPENTO: 25, MEDIO: 30, ALTO: 45}


@dataclass(frozen=True)
class Passo:
    cervello: str
    servizio: str
    modello: str
    pensiero: str

    @property
    def attesa(self) -> int:
        return ATTESA[self.pensiero]

    @property
    def pazienza(self) -> float:
        return PAZIENZA[self.pensiero]


def senza_di_prova() -> bool:
    """Prima di vendere Jack: SENZA_AI_DI_PROVA=1 sul server toglie le AI che si possono usare solo per provare."""
    return os.environ.get("SENZA_AI_DI_PROVA", "").strip() == "1"


def permessa(servizio: str, modello: str = "") -> bool:
    """Si puo' usare questa AI? Con SENZA_AI_DI_PROVA=1 quelle di NVIDIA no, da nessuna strada: ne' dal loro servizio ne'
    prese da OpenRouter. Lo chiedono anche le riserve (ai_router, provider_ai): fino al 22/12/2026 l'interruttore valeva solo
    per la scaletta, e quando le altre erano piene rispondevano lo stesso loro."""
    return not (senza_di_prova() and (servizio == "nvidia_nim" or modello.lower().startswith("nvidia/")))


def scaletta(campo: str, a_fondo: bool = False, pensiero_minimo: str = SPENTO, riservati: bool = False,
             evita: str | tuple[str, ...] = "") -> list[Passo]:
    """Le AI da provare, in ordine. a_fondo: domanda difficile o lavoro lungo. pensiero_minimo: pensa almeno cosi'.
    riservati: posta, Drive, documenti del Team: solo chi non addestra coi testi. evita: il cervello che ha appena dato
    una risposta che non e' piaciuta («Rigenera»): va in fondo, cosi' risponde un altro (o piu' d'uno, nell'ordine in cui hanno provato)."""
    voci = list(A_FONDO if a_fondo else CLASSIFICA.get(campo) or CLASSIFICA[campi.DOMANDA])
    provati = (evita,) if isinstance(evita, str) else tuple(evita)
    if any(provati):
        voci.sort(key=lambda v: provati.index(v[0]) + 1 if v[0] in provati else 0)
    fuori: list[Passo] = []
    seconde: list[Passo] = []
    for nome, pensiero in voci:
        c = CERVELLI[nome]
        if (riservati and c.addestra) or (c.di_prova and senza_di_prova()):
            continue
        if _ORDINE[pensiero_minimo] > _ORDINE[pensiero]:
            pensiero = pensiero_minimo
        if c.pensa_piano and pensiero == MEDIO:
            pensiero = SPENTO
        for n, (servizio, modello) in enumerate(c.dove):
            passo = Passo(nome, servizio, modello, pensiero)
            # La seconda casa di un'AI (di solito OpenRouter, con 50 risposte al giorno per tutti) solo dopo tutte le prime.
            (seconde if n else fuori).append(passo)
    return fuori + seconde


def quanto_scrivere(servizio: str, modello: str) -> dict:
    """Su Cloudflare gpt-oss si ferma da solo dopo 256 token (pensieri compresi) se non gli si dice quanto puo' scrivere: le risposte
    uscivano tagliate dopo un centinaio di parole (visto nell'esame del 23/12/2026). Gli altri modelli scrivono finche' serve."""
    return {"max_tokens": 6000} if servizio == "cloudflare" and "gpt-oss" in modello else {}


def parametri(servizio: str, modello: str, pensiero: str) -> dict:
    """Come si dice a ogni servizio quanto pensare (provato su ognuno il 22/12). {} = come fa da solo."""
    m = modello.lower()
    if servizio == "openrouter":
        return {}  # ci pensa ai_router._parametro_pensiero
    if "gpt-oss" in m:
        return {"reasoning_effort": {SPENTO: "low", MEDIO: "medium", ALTO: "high"}.get(pensiero, "medium"), **quanto_scrivere(servizio, modello)}
    if servizio == "groq" and "qwen" in m:
        return {"reasoning_effort": "none"} if pensiero != ALTO else {}
    if servizio in ("cloudflare", "nvidia_nim") and pensiero != ALTO and ("gemma" in m or "qwen" in m or "glm" in m or "super-vl" in m):
        return {"chat_template_kwargs": {"enable_thinking": False}}
    if servizio == "nvidia_nim" and "nemotron" in m and pensiero == SPENTO:
        return {"chat_template_kwargs": {"enable_thinking": False}}
    return {}


def pensa_al_massimo(servizio: str, modello: str, parole: int) -> dict:
    """Un tetto a quanto pensa, per chi lo capisce: Super, che di suo a volte pensa due minuti (provato il 23/12/2026: con un tetto di 500
    ha smesso a 499 e ha risposto, in 8 secondi invece di 26), e la piccola Lightning (24/12: 7 secondi invece di 78 e di 116). {} = non c'e' modo di dirglielo."""
    return {"reasoning_budget": parole} if servizio == "nvidia_nim" and re.search("super-vl|lightning", modello.lower()) else {}


# La piu' piccola arriva quando le altre sono piene, e chi scrive sta gia' aspettando: per una riga da mandare pensava due minuti. Un testo lo scrive di getto,
# per il resto pensa un attimo (parole di pensiero).
LA_PICCOLA_PENSA = 400
LA_BRAVA_PENSA = 2000      # chi ragiona a fondo: senza tetto a volte due minuti, con questo meno di uno
DI_GETTO = frozenset({campi.TESTO, campi.CHIACCHIERA, campi.TRADUZIONE, campi.RIASSUNTO})


def cervello_di(modello: str) -> str:
    """Il nome in CERVELLI del modello che ha risposto ('' se non e' tra questi)."""
    return next((nome for nome, c in CERVELLI.items() if any(m == modello for _, m in c.dove)), "")
