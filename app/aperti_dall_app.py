"""I documenti che l'app apre per dividere una cartella arrivano anche all'AI (26/12/2026).

Provando Jack con un'AI vera: «dentro Attestati fammi una cartella per ogni persona e spostaci i suoi. Poi fammi un foglio Excel con la persona, il corso e la scadenza». I sette attestati li ha aperti l'app, per
capire di chi erano, e la divisione era giusta. All'AI pero' sono arrivate solo le chiamate gia' pronte: che cosa c'era scritto dentro non l'ha mai visto, e nel foglio ha messo quattro corsi e quattro scadenze
inventati di sana pianta. Nessuna regola se n'e' accorta, perche' per l'app quei documenti «non erano stati letti».

Adesso, quando la richiesta fa anche altro con quello che c'e' scritto (un documento nuovo, un conto, un'altra tappa), i testi vanno sotto l'elenco della cartella, come se li avesse letti lei: valgono le stesse
regole di ogni lettura (una riga per ognuno, le scadenze, i nomi veri), e la tappa dopo li ha davanti. Se sono troppi o troppo lunghi non si mostra niente, come prima: li leggera' lei.
- da_mostrare(): quali, o nessuno;
- sotto():       come si dicono;
- mai_visti():   sta per creare un documento, e quei testi non li ha ancora avuti davanti.
Solo regole. Sta sul server: vale per ogni computer."""
from __future__ import annotations

from . import nella_cartella, somme

QUANTI, LUNGO, IN_TUTTO = 12, 1990, 4000   # documenti, lettere di ognuno (oltre, l'app stessa ne ha letto solo l'inizio), lettere di tutti insieme


def _fa_altro(stato: dict, intera) -> bool:
    """Dividerli non e' tutto: con quello che c'e' scritto si fa un documento, un conto, o c'e' un'altra tappa."""
    t = stato.get("tappe") or {}
    return bool(nella_cartella.da_creare(intera) or somme.vuole(intera) or len(t.get("tutte") or ()) > int(t.get("ora") or 0) + 1)


def da_mostrare(stato: dict, intera, crudi: list, testi: dict) -> list[dict]:
    """I documenti arrivati dal PC, da far vedere all'AI. [] = no: non serve, li ha gia' visti, o non ci stanno tutti."""
    if stato.get("aperti_mostrati") or stato.get("aperti_dall_app") or not isinstance(intera, str) or not _fa_altro(stato, intera):
        return []
    buoni = list({str(d.get("dove") or d.get("nome")): d for d in crudi if isinstance(d, dict) and d.get("dati")}.values())
    if buoni and all(str(d.get("dove") or "") in (stato.get("documenti_letti") or {}) for d in buoni):
        return []   # li ha gia' letti lei, tutti: rimetterglieli davanti e' solo un giro in piu'
    lunghi = [len(str(testi.get(str(d.get("nome")), ""))) for d in buoni]
    if not 1 <= len(buoni) <= QUANTI or any(d.get("a_meta") for d in buoni) or not all(0 < n < LUNGO for n in lunghi) or sum(lunghi) > IN_TUTTO:
        return []
    return buoni


def sotto(stato: dict, testo: str, quanti: int) -> str:
    """Sotto l'elenco della cartella, prima della divisione."""
    if not testo.strip():
        return ""
    stato["aperti_mostrati"] = True
    return (f"\n\n(Per dividerli {'ho aperto io questo documento' if quanti == 1 else f'ho aperto io questi {quanti} documenti'}: qui sotto c'e' quello che c'e' scritto. Non serve riaprirli; se devi farne un foglio, una lettera "
            f"o un conto, i dati sono questi.)\n{testo.strip()}")


def mai_visti(stato: dict) -> str:
    """Sta per creare un documento coi dati di quei file, e non li ha mai avuti davanti: una volta sola."""
    visti = stato.pop("aperti_dall_app", "")
    return f"NON CREATO ANCORA: quello che c'e' scritto nei documenti non l'hai ancora visto, e i dati vanno presi da li'.{visti}\n\nRifai la chiamata adesso, coi dati presi da qui sopra." if visti else ""
