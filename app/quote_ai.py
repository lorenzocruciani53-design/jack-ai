"""Quote e salute dei servizi AI gratuiti: sapere PRIMA di chiamare se un modello puo' rispondere.

I servizi gratuiti hanno quote in comune per tutto Jack (al minuto e al giorno) e a volte un modello si guasta
per ore. Prima Jack lo scopriva chiamando: ogni richiesta provava modelli gia' pieni o guasti, perdeva tempo e
consumava tentativi. Qui si ricorda, per ogni (servizio, modello):

- fino a quando riposa: quota del minuto o del giorno finita, modello guasto (es. NVIDIA «DEGRADED»), errori
  del server. Il tempo viene da «Retry-After» o dalle intestazioni del servizio quando ci sono;
- la richiesta piu' piccola che ha rifiutato perche' troppo grande (Groq risponde 413 sopra la sua quota di
  token al minuto): le richieste grandi almeno cosi' non ci vanno piu', quelle piccole si';
- quante risposte ha dato oggi, per il riepilogo e per scegliere chi ha piu' quota libera.

Tutto in memoria (Jack gira con un processo solo): niente letture del database nel percorso della risposta.
Dopo un riavvio si riparte da capo, e al primo rifiuto si reimpara."""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

from . import neuroni

RIPOSO_MINUTO = 60          # quota del minuto finita, senza indicazioni dal servizio
# Un rifiuto passeggero («troppe richieste», «servizio per un attimo non disponibile») senza un tempo scritto: misurato il 24/12/2026, un secondo dopo lo
# stesso modello risponde. Riposando subito un minuto intero le domande seguenti finivano a un'AI che ne sbagliava piu' di meta'. Solo chi rifiuta di
# nuovo, senza aver mai risposto in mezzo, riposa sempre di piu'. A passi piccoli: di notte NVIDIA ne accettava una decina al minuto, e un posto si
# liberava ogni 6 secondi circa; con riposi di 30 e 60 secondi lo si lasciava passare.
RIPOSI_PASSEGGERI = (3, 5, 8, 15, 30, RIPOSO_MINUTO)
# NVIDIA dice di no quando e' piena in quell'istante. Nell'esame del 24/12/2026 (quattro domande al minuto) coi passi qui sopra una domanda su quattro la
# trovava a riposo da un po', e rispondeva la piu' debole in 39 secondi: con lei i passi restano sempre piccoli.
RIPOSI_DI = {"nvidia_nim": (3, 4, 5, 6)}
DI_FILA = 300               # secondi: un rifiuto di mezz'ora fa non conta
RIPOSO_GUASTO = 30 * 60     # modello guasto o sparito: si riprova tra mezz'ora
RIPOSO_MASSIMO = 26 * 3600  # nessuna attesa piu' lunga di cosi', qualunque cosa dica il servizio
RIPOSO_PAGAMENTO = 6 * 3600   # il servizio vuole un piano a pagamento: si riprova ogni tanto, se intanto e' stato attivato
SERVE_PAGARE = "serve un piano a pagamento"
RICORDA_TROPPO_GRANDE = 3600  # per un'ora le richieste grandi non vanno a quel modello
GIORNO_FINITO = "quota del giorno finita"
TROPPE, ERRORE = "troppe richieste", "errore del servizio"
# Chi non riparte a mezzanotte UTC. Cloudflare lo scrive nelle sue regole, ma la quota torna molte ore dopo averla finita, mai a quell'ora
# (github.com/cloudflare/cloudflare-docs, segnalazione 34137; da noi il 22/12/2026 finita alle 19:14, il 23 alle 8:15 ancora
# niente, tornata verso le 13). Riprovando solo a mezzanotte si restava senza anche due giorni: si riprova ogni mezz'ora, un rifiuto e' immediato.
RIPROVA_GIORNO = {"cloudflare": 30 * 60}

_riposa: dict[tuple[str, str], tuple[float, str]] = {}   # (servizio, modello o "*") -> (fino a, perche')
_troppo_grande: dict[tuple[str, str], tuple[int, float]] = {}  # -> (dimensione rifiutata, fino a)
_rifiuti: dict[tuple[str, str], tuple[int, float]] = {}        # -> (rifiuti passeggeri di fila, quando l'ultimo)
_oggi: dict[str, object] = {"giorno": "", "conti": {}}

# Frasi con cui i servizi dicono che il modello non c'e' o e' guasto (non che la richiesta e' sbagliata).
_GUASTO = ("degraded", "cannot be invoked", "not found", "does not exist", "no endpoints", "is not available",
           "unavailable", "deprecated", "decommissioned", "no longer supported", "model_not_found")
# ...e che la quota finita e' quella del giorno.
_DEL_GIORNO = ("per-day", "per day", "daily", "free-models-per-day", "requests per day", "rpd", "tokens per day",
               "neurons", "quota exceeded for today")


def _ora() -> float:
    return time.time()


def _giorno() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _a_mezzanotte_utc() -> float:
    adesso = datetime.now(timezone.utc)
    domani = (adesso + timedelta(days=1)).replace(hour=0, minute=0, second=5, microsecond=0)
    return (domani - adesso).total_seconds()


def _secondi(valore) -> float | None:
    """«12», «1.5», «2m59.56s», «7.66s», «350ms» (formati di Retry-After e delle intestazioni di Groq)."""
    if valore is None:
        return None
    testo = str(valore).strip().lower()
    if not testo:
        return None
    try:
        return max(0.0, float(testo))
    except ValueError:
        pass
    totale, numero, trovato = 0.0, "", False
    i = 0
    while i < len(testo):
        c = testo[i]
        if c.isdigit() or c == ".":
            numero += c
        elif numero:
            unita = "ms" if testo.startswith("ms", i) else c
            moltiplica = {"h": 3600, "m": 60, "s": 1, "ms": 0.001}.get(unita)
            if moltiplica is None:
                return None
            totale += float(numero) * moltiplica
            numero, trovato = "", True
            i += len(unita) - 1
        i += 1
    return totale if trovato and not numero else None


def _intestazione(intestazioni, nome: str):
    if not intestazioni:
        return None
    try:
        return intestazioni.get(nome)
    except AttributeError:
        return None


def riposa(servizio: str, modello: str | None, secondi: float, perche: str = "") -> None:
    """Il modello (o, con modello None, tutto il servizio) non si chiama per tot secondi."""
    chiave = (servizio, modello or "*")
    fino = _ora() + min(RIPOSO_MASSIMO, max(1.0, secondi))
    if fino > _riposa.get(chiave, (0.0, ""))[0]:
        _riposa[chiave] = (fino, perche)


def _riposo_passeggero(servizio: str, modello: str | None) -> float:
    """Quanto riposa chi ha appena detto «adesso no» senza dire per quanto. OpenRouter un minuto: li' anche i tentativi andati male consumano le
    risposte del giorno."""
    if servizio == "openrouter":
        return RIPOSO_MINUTO
    chiave, adesso = (servizio, modello or "*"), _ora()
    quanti, quando = _rifiuti.get(chiave, (0, 0.0))
    riposi = RIPOSI_DI.get(servizio, RIPOSI_PASSEGGERI)
    if _riposa.get(chiave, (0.0, ""))[0] > adesso:   # erano partite insieme: vale come un rifiuto solo
        return riposi[max(0, min(quanti, len(riposi)) - 1)]
    quanti = quanti + 1 if adesso - quando < DI_FILA else 1
    _rifiuti[chiave] = (quanti, adesso)
    return riposi[min(quanti, len(riposi)) - 1]


def rifiuti_di_fila(servizio: str, modello: str) -> int:
    """Quante volte ha detto «adesso no» senza rispondere mai in mezzo, a chiunque."""
    quanti, quando = _rifiuti.get((servizio, modello), (0, 0.0))
    return quanti if _ora() - quando < DI_FILA else 0


def torna_tra(servizio: str, modello: str) -> float | None:
    """Tra quanti secondi si puo' richiamare chi ha rifiutato per un attimo. None se non riposa, o se riposa per altro (quota del giorno, guasto)."""
    fino, perche = _riposa.get((servizio, modello), (0.0, ""))
    resta = fino - _ora()
    return resta if resta > 0 and perche in (TROPPE, ERRORE) and _riposa.get((servizio, "*"), (0.0, ""))[0] <= _ora() else None


def disponibile(servizio: str, modello: str | None = None, dimensione: int = 0) -> bool:
    """Si puo' chiamare adesso? No se il servizio o il modello riposano, o se una richiesta grande come questa
    (in caratteri) e' gia' stata rifiutata come troppo grande."""
    adesso = _ora()
    if _riposa.get((servizio, "*"), (0.0, ""))[0] > adesso:
        return False
    if modello is None:
        return True
    if servizio == "cloudflare" and not neuroni.basta_per(modello):  # gli ultimi restano al confronto per significato
        return False
    if _riposa.get((servizio, modello), (0.0, ""))[0] > adesso:
        return False
    rifiutata, fino = _troppo_grande.get((servizio, modello), (0, 0.0))
    return not (dimensione and fino > adesso and dimensione >= rifiutata)


def prossimo_risveglio(entro: float) -> float | None:
    """Tra quanti secondi si libera il primo servizio o modello a riposo, se succede entro `entro` secondi (quota del
    minuto finita, errore passeggero). None se non riposa nessuno o se riposano tutti piu' a lungo (quota del giorno,
    modello guasto): li' aspettare non serve. Nemmeno per chi si riprova ogni tanto senza sapere se e' tornato."""
    adesso = _ora()
    attese = [fino - adesso for (servizio, _), (fino, perche) in _riposa.items()
              if 0 < fino - adesso <= entro and not (servizio in RIPROVA_GIORNO and perche == GIORNO_FINITO)]
    return min(attese) if attese else None


def ha_foto(messages: list[dict] | None) -> bool:
    return any(isinstance(p, dict) and p.get("type") == "image_url" for m in messages or [] if isinstance(m, dict) and isinstance(m.get("content"), list) for p in m["content"])


def dimensione(messages: list[dict] | None, tools: list[dict] | None = None) -> int:
    """Quanto e' grande una richiesta, in caratteri (basta per confrontarla con una rifiutata)."""
    totale = 0
    for m in messages or []:
        contenuto = m.get("content") if isinstance(m, dict) else None
        if isinstance(contenuto, str):
            totale += len(contenuto)
        elif isinstance(contenuto, list):
            totale += sum(len(str(p.get("text") or "")) if isinstance(p, dict) else 0 for p in contenuto) + 1000
        if isinstance(m, dict) and m.get("tool_calls"):
            totale += len(str(m["tool_calls"]))
    if tools:
        totale += len(str(tools))
    return totale


def conta(servizio: str) -> None:
    """Una risposta data: per il conto di oggi."""
    if _oggi["giorno"] != _giorno():
        _oggi.update(giorno=_giorno(), conti={})
    conti = _oggi["conti"]
    conti[servizio] = conti.get(servizio, 0) + 1


def usati_oggi(servizio: str) -> int:
    return _oggi["conti"].get(servizio, 0) if _oggi["giorno"] == _giorno() else 0


def da_risposta(servizio: str, modello: str, intestazioni) -> None:
    """Risposta riuscita: si conta e, se il servizio dice che la quota e' finita (Groq e OpenRouter lo scrivono
    nelle intestazioni), si mette a riposo SUBITO, senza aspettare il prossimo rifiuto."""
    conta(servizio)
    _rifiuti.pop((servizio, modello), None)
    for resto, attesa, del_giorno in (
        ("x-ratelimit-remaining-requests", "x-ratelimit-reset-requests", True),
        ("x-ratelimit-remaining-tokens", "x-ratelimit-reset-tokens", False),
        ("x-ratelimit-remaining", "x-ratelimit-reset", False),
    ):
        rimasti = _intestazione(intestazioni, resto)
        try:
            finiti = rimasti is not None and float(rimasti) <= 0
        except (TypeError, ValueError):
            finiti = False
        if not finiti:
            continue
        secondi = _secondi(_intestazione(intestazioni, attesa))
        if secondi is not None and secondi > 10 ** 9:  # OpenRouter: istante in millisecondi
            secondi = secondi / 1000 - _ora()
        if secondi is None:
            secondi = _a_mezzanotte_utc() if del_giorno else RIPOSO_MINUTO
        riposa(servizio, modello, secondi, "quota finita (intestazioni)")


def da_errore(servizio: str, modello: str | None, stato: int, testo: str = "", intestazioni=None,
              dimensione_richiesta: int = 0, foto: bool = False) -> str:
    """Un rifiuto del servizio: si capisce perche' e si decide per quanto non richiamarlo. Ritorna il motivo
    («giorno», «minuto», «troppo_grande», «guasto», «server», «chiave», «foto», «richiesta»). «foto»: nella richiesta ce n'era una."""
    t = (testo or "").lower()
    attesa = _secondi(_intestazione(intestazioni, "retry-after"))
    if stato >= 500 and foto:
        # NVIDIA controlla le immagini prima di guardarle, e a volte quel controllo e' fermo (24/12/2026): le foto le rifiuta, col testo lo stesso modello
        # risponde. Metterlo a riposo fermava anche il lavoro sul PC che stava facendo. Lo stesso rifiuto senza foto dura un attimo, e li' si richiede subito.
        return "foto"
    if stato == 413 or (stato in (400, 429) and ("too large" in t or "request_too_large" in t or "reduce the length" in t)):
        if modello and dimensione_richiesta:
            fino = _ora() + RICORDA_TROPPO_GRANDE
            prima = _troppo_grande.get((servizio, modello))
            piu_piccola = min(dimensione_richiesta, prima[0]) if prima and prima[1] > _ora() else dimensione_richiesta
            _troppo_grande[(servizio, modello)] = (piu_piccola, fino)
        return "troppo_grande"
    if stato == 429:
        if any(p in t for p in _DEL_GIORNO):
            # La quota del giorno e' del servizio intero (OpenRouter, Cloudflare): tutti i suoi modelli riposano.
            if servizio == "cloudflare":
                neuroni.finiti()
            riposa(servizio, None if servizio in ("openrouter", "cloudflare") else modello,
                   attesa if attesa and attesa > 60 else RIPROVA_GIORNO.get(servizio) or _a_mezzanotte_utc(), GIORNO_FINITO)
            return "giorno"
        riposa(servizio, modello, attesa or _riposo_passeggero(servizio, modello), TROPPE)
        return "minuto"
    if stato == 402:
        # Da dicembre 2026 le chiavi gratuite di Mistral rispondono cosi'. Senza riposo si riprovava a ogni messaggio, e la
        # Gestione contava ancora le sue risposte (uso_gratis). OpenRouter lo dice col credito in rosso: basta ricaricare.
        riposa(servizio, None, RIPOSO_GUASTO if servizio == "openrouter" else RIPOSO_PAGAMENTO, SERVE_PAGARE)
        return "chiave"
    if stato in (401, 403):
        riposa(servizio, None, RIPOSO_GUASTO, "chiave rifiutata")
        return "chiave"
    if stato in (404, 410) or (stato in (400, 422) and any(p in t for p in _GUASTO)):
        riposa(servizio, modello, RIPOSO_GUASTO, "modello guasto o sparito")
        return "guasto"
    if stato >= 500:
        riposa(servizio, modello, attesa or _riposo_passeggero(servizio, modello), ERRORE)
        return "server"
    return "richiesta"


def a_riposo(servizio: str, modello: str | None = None) -> str:
    """Il motivo per cui riposa adesso («quota del giorno finita»...), '' se non riposa."""
    fino, perche = _riposa.get((servizio, modello or "*"), (0.0, ""))
    return perche if fino > _ora() else ""


def riepilogo() -> dict:
    """Per la pagina di gestione: chi riposa e perche', e quante risposte oggi."""
    adesso = _ora()
    return {
        "riposano": [{"servizio": s, "modello": m, "minuti": round((fino - adesso) / 60), "perche": perche}
                     for (s, m), (fino, perche) in sorted(_riposa.items()) if fino > adesso],
        "oggi": dict(_oggi["conti"]) if _oggi["giorno"] == _giorno() else {},
    }


def azzera() -> None:
    """Per i test."""
    _riposa.clear()
    _troppo_grande.clear()
    _rifiuti.clear()
    _oggi.update(giorno="", conti={})
