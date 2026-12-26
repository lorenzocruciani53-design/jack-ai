"""Una cartella l'ha chiesta l'utente, e dentro non c'e' niente: lo si dice, e non si racconta che e' piena (26/12/2026).

Provando con un'AI vera: «le cose da neonato tutte in una cartella Neonato». La cartella non e' mai nata, e la risposta raccontava che c'era, con due file dentro; il controllo finale diceva che andava tutto bene, perche'
confrontava i file con la divisione e non le cartelle chieste con quelle fatte.
- quali():  le cartelle chieste dove non e' andato niente. Non quelle che si vedono da fuori («i video in Video», e di video non ce ne sono: si sa) ne' quelle che c'erano gia', che cos'hanno dentro non si e' guardato;
- manca():  la risposta dice che c'e' dentro qualcosa: «se ce n'e' qualcuno spostalo, se no non raccontarlo». verita(): ci insiste, e lo dice il codice;
- dillo():  la risposta non ne parla: si aggiunge una riga, nella lingua dell'utente, senza un altro giro.
Una domanda a parte all'AI («quali di questi vanno in Neonato?») si e' provata e non si fa: con una cartella di Carnevale ci metteva anche la fodera del divano. Chiesti tutti insieme, con le cartelle dette dall'utente davanti
(in_quale_cartella.py), erano giusti tutti e otto. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import re

from . import azioni_pc, fatto_lingue, in_ordine, in_quale_cartella
from .quale_riga import liscio

_NESSUNO = re.compile(r"(?i)\b(?:nessun\w?|niente|nulla|vuot[ae]|non (?:ne )?(?:ho|abbiamo|c['’]|ci sono|esist|risult)\w*|non (?:l['’]|la |le )?ho|senza file|zero|none|no files?|nothing|empty|not found|didn['’]t|keine?|leer|nichts|aucune?|vide|rien|ningun\w?|ningún|nada|vac[ií][oa]s?|nenhum\w?|vazi[oa]s?)\b")
_DICE = {"it": "Per {} non ho trovato nessun file.", "en": "I didn't find any files for {}.", "de": "Für {} habe ich keine Dateien gefunden.", "fr": "Je n'ai trouvé aucun fichier pour {}.", "es": "No he encontrado ningún archivo para {}.",
         "pt": "Não encontrei nenhum ficheiro para {}."}


_CHIEDE_IN_FONDO = re.compile(r"(?<=[.!:\n])[^.!?\n]{1,300}\?\Z")


def _nome(dove) -> str:
    return liscio(re.split(r"[\\/]", str(dove or "").rstrip("\\/ "))[-1])


def segna(stato: dict, cartella: str, elenco: str) -> None:
    """Le cartelle che c'erano gia' la prima volta che si e' guardato."""
    stato.setdefault("c_erano", {}).setdefault(_nome(cartella), {liscio(c) for c in in_quale_cartella.cartelle_li(elenco)})


def quali(chiesto, cartella: str, piene, c_erano=()) -> list[str]:
    """piene: le cartelle dove e' andato qualcosa. Solo quelle di cui ha detto che cosa ci va: «le ricevute del dentista in Spese mediche»."""
    from . import divisa_dall_app   # solo qui: si appoggia a in_ordine, come questo
    no = {*map(_nome, piene), *map(liscio, c_erano), *divisa_dall_app.ferme(chiesto), *map(liscio, in_ordine.posti(str(chiesto or ""))), _nome(cartella)}
    return list(dict.fromkeys(r["in"] for r in in_ordine.regole(chiesto) if r["parole"] and not r["resto"] and not r.get("altri") and liscio(r["in"]) not in no and _nome(r["in"]) not in no))


def _vuote(stato: dict) -> list[str]:
    """A cose fatte. [] anche quando non si puo' sapere."""
    o = stato.get("in_ordine") or {}
    if not o.get("dove") or not o.get("con_regole"):
        return []
    messi = [a.get("in") for n, a, e in [*(stato.get("fatti_prima") or []), *(stato.get("fatti_pc") or [])] if n == "pc_file_cambia" and isinstance(a, dict) and a.get("azione") != "crea_cartella" and not re.match(r"\s*(?:Errore|NON )", str(e))]
    return quali(o["chiesto"], o["cartella"], [*o["dove"].values(), *messi], (stato.get("c_erano") or {}).get(_nome(o["cartella"]), ()))


def _frasi_con(risposta, nome: str) -> list[str]:
    """Le frasi della risposta che parlano di quella cartella: col suo nome scritto con la maiuscola, come l'ha detto l'utente. Le domande no: «quali metto in Carnevale?»."""
    return [f for f in re.split(r"(?<=[.!?;])\s+|\n+", str(risposta or "")[:12000]) if not f.rstrip().endswith("?") and re.search(rf"(?<!\w){re.escape(nome)}(?!\w)", f)]


def _raccontate(stato: dict, risposta) -> list[str]:
    return [n for n in _vuote(stato) if (ff := _frasi_con(risposta, n)) and not any(_NESSUNO.search(f) for f in ff)]


def manca(stato: dict, risposta) -> str:
    """Racconta che c'e' dentro qualcosa. "" = va bene."""
    storte = _raccontate(stato, risposta)
    if not storte:
        return ""
    o = stato["in_ordine"]
    fuori = [f for f in o["file"] if f not in o["dove"] and f not in (o.get("fermi") or ())]
    return (f"NON FATTO: in {in_ordine._virgolette(storte, 6)} non c'e' nessun file. " + (f"Sono rimasti fuori {in_ordine._virgolette(fuori, 15)}: se ce n'e' qualcuno che ci va, spostalo adesso con pc_file_cambia. " if fuori else "")
            + "Se no va bene cosi', ma non raccontare che c'e' dentro qualcosa: di' all'utente che di quelli non ne hai trovati.")


def verita(stato: dict, risposta) -> str:
    """Ci insiste."""
    storte = _raccontate(stato, risposta)
    return f"in «{storte[0]}» non c'è nessun file" if storte else ""


def dillo(stato: dict, risposta):
    """La risposta, con in fondo le cartelle chieste e rimaste senza file, quando non ne parla."""
    if not isinstance(risposta, str) or not risposta.strip() or not (stato.get("in_ordine") or {}).get("dove") or azioni_pc.domanda_vera(risposta) or in_ordine.fuori_posto(stato)[0]:
        return risposta
    mute = [n for n in _vuote(stato) if not re.search(rf"(?i)(?<!\w){re.escape(n)}(?!\w)", risposta)]
    lingua = fatto_lingue.lingua(stato["in_ordine"]["chiesto"]) if mute else ""
    if not mute or lingua not in _DICE:
        return risposta
    prima, chiede = risposta.rstrip(), ""
    if (m := _CHIEDE_IN_FONDO.search(prima)) and m.start():   # «Vuoi che faccia anche…?» resta l'ultima cosa
        prima, chiede = prima[:m.start()].rstrip(), "\n\n" + m[0].strip()
    return prima + "\n\n" + _DICE[lingua].format(in_ordine._virgolette(mute, 6)) + chiede
