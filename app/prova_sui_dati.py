"""Il programma si prova davvero, ma i dati dell'utente restano com'erano (1/1/2027).

«Nel programma del noleggio mi manca il comando per quando la roba torna»: un'AI vera l'ha aggiunto bene, poi l'ha provato sui dati veri e ha «fatto rientrare» un paio di sci che erano ancora fuori. Il registro del negozio
diceva il falso, e nessuno lo diceva all'utente. Il PC adesso tiene una copia dei dati prima di ogni comando (pc_strumenti.DaUnComando): se il lavoro era sul programma e non sui dati, finite le prove Jack li
rimette com'erano prima della prima, e lo scrive.

Solo regole."""
from __future__ import annotations

import re
import time

from . import collegamento_pc, file_di_code

_I = re.IGNORECASE
CHIAVE = "dati_provati"
_UN_PROGRAMMA = re.compile(r"\b(?:programm(?:a|i|ino)|script|comand[oi]|funzion[ei]|codice|software|tool|bot|app|gioco|gestionale|pulsante|opzione|voce del menu|bug|errore|program|command|function|option|feature|[\w-]{1,40}\.(?:py|js|mjs|rb|php|go|sh|bat|cmd|ps1))\b", _I)
# «…e poi lancialo sui miei dati», «rifai il riepilogo»: il risultato lo vuole davvero. «Provalo» no: e' una prova
_LO_VUOLE_DAVVERO = re.compile(r"(?:^|[.;:,!?\n]\s{0,3}|\b(?:e|poi|quindi|and|then)\s{1,3})(?:poi\s{1,3}|quindi\s{1,3}|then\s{1,3}|mi\s{1,3})?(?:lanci(?:a|al[oaie])|esegu(?:i|il[oaie])|avvi(?:a|al[oaie])|fal[lo]o? (?:partire|girare)|usal[oa]|applical[oaie]?|rifa(?:i|ll[oaie]|mmi)|"
                               r"rigenera\w{0,3}|ricrea\w{0,3}|ricalcola\w{0,3}|aggiorna\w{0,3}|converti\w{0,3}|importa\w{0,3}|registra\w{0,3}|riordina\w{0,3}|sistemami i dati|run it|execute it|launch it|apply it|regenerate|update)\b", _I)
_PROVA = re.compile(r"\b(?:prova|provalo|provala|testa|testalo|test)\b", _I)


def _e_una_prova(stato: dict, dati: list[str]) -> list[str]:
    """Quali di questi dati un comando ha cambiato solo per provare. Il lavoro chiesto e' il programma, e non che quei dati cambino."""
    chiesto = str(file_di_code._detto(stato) or "")[:6000]
    passi = file_di_code._passi(stato)
    scritti = [(s, str(a.get("percorso") or "").lower()) for s, a, e in passi if s in ("scrivi_file", "modifica_file") and not file_di_code._ANDATA_MALE.match(e)]
    scritti = [(s, p) for s, p in scritti if p.rsplit(".", 1)[-1] in file_di_code._PROGRAMMI]
    if not scritti or not (_UN_PROGRAMMA.search(chiesto) or any(s == "modifica_file" for s, _p in scritti)):
        return []   # uno script scritto da Jack per cambiare i dati: e' proprio il lavoro
    if any(not _PROVA.search(m[0]) for m in _LO_VUOLE_DAVVERO.finditer(chiesto)):
        return []
    da_cambiare = {file_di_code._corto(n) for n in file_di_code.da_cambiare(chiesto)}
    return [d for d in dati if file_di_code._corto(d) not in da_cambiare]


def dopo(stato: dict, esito: dict) -> str:
    """Dopo un comando: se ha scritto nei dati per prova, si segna, e all'AI si dice che ci pensa Jack."""
    dati = [d for d in esito.get("salvati") or [] if isinstance(d, str)] if isinstance(esito, dict) else []
    if not dati or not (prova := _e_una_prova(stato, dati)):
        return ""
    segnati = stato.setdefault(CHIAVE, [])
    segnati += [d for d in prova if d not in segnati]
    return (f"\n\n[Nota dell'app: questa prova ha scritto nei dati veri dell'utente ({_elenco(prova)}). Finite le prove li rimette l'app com'erano prima: tu non toccarli. Nella risposta di' che era una prova, non che quella cosa e' stata "
            "registrata.]")


def _elenco(nomi: list[str]) -> str:
    return ", ".join(nomi[:4]) + (f" e altri {len(nomi) - 4}" if len(nomi) > 4 else "")


async def rimetti(stato: dict, risposta: str) -> str:
    """Le prove sono finite: i dati tornano com'erano prima della prima. Nella risposta si dice."""
    dati, luogo, chi = stato.pop(CHIAVE, None) or [], stato.get("luogo_pc") or {}, stato.get("chi")
    if not dati or not luogo.get("cartella"):
        return risposta
    fatti, no = [], []
    for d in dati[:20]:
        try:
            e = await collegamento_pc.chiedi(stato["username"], luogo["pc"], "ripristina", {"cartella": luogo["cartella"], **(chi.argomenti if chi else {}), "percorso": d, "da_secondi": da_secondi(stato)}, attesa=20)
        except Exception as exc:  # noqa: BLE001 - la risposta arriva lo stesso, e dice che non li ha rimessi
            print(f"[prova_sui_dati] non rimesso: {type(exc).__name__}: {exc}")
            e = {}
        (fatti if e.get("ok") else no).append(d)
    if fatti:
        risposta = f"{risposta.rstrip()}\n\nPer la prova ho usato i tuoi dati, poi li ho rimessi com'erano: {_elenco(fatti)}."
    if no:
        risposta = f"{risposta.rstrip()}\n\nAttenzione: la prova ha cambiato anche i tuoi dati, e non sono riuscito a rimetterli com'erano: {_elenco(no)}."
    return risposta


def da_secondi(stato: dict) -> int:
    """Quanti secondi fa e' cominciata questa richiesta: l'orologio del PC puo' essere un altro."""
    try:
        return max(1, int(time.time() - float(stato.get("comincia") or 0)) + 5)
    except (TypeError, ValueError):
        return 1
