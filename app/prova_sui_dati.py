"""Il programma si prova davvero, ma i dati dell'utente restano com'erano (1/1/2027).

«Nel programma del noleggio mi manca il comando per quando la roba torna»: un'AI vera l'ha aggiunto bene, poi l'ha provato sui dati veri e ha «fatto rientrare» un paio di sci che erano ancora fuori. Il registro del negozio
diceva il falso, e nessuno lo diceva all'utente. Il PC adesso tiene una copia dei dati prima di ogni comando (pc_strumenti.DaUnComando): se il lavoro era sul programma e non sui dati, finite le prove Jack li
rimette com'erano prima della prima, e lo scrive.

Solo regole."""
from __future__ import annotations

import asyncio
import contextvars
import re
import time

from . import collegamento_pc, file_di_code

_I = re.IGNORECASE
CHIAVE = "dati_provati"
_UN_PROGRAMMA = re.compile(r"\b(?:programm(?:a|i|ino)|script|comand[oi]|funzion[ei]|codice|software|tool|bot|app|gioco|gestionale|pulsante|bottone|opzion[ei]|voce del menu|men[uù]|bug|errore|controllo|parametro|program|command|function|option|feature|button|"
                           r"[\w-]{1,40}\.(?:py|js|mjs|rb|php|go|sh|bat|cmd|ps1))\b", _I)
# «Mi manca il comando per…», «vorrei una funzione che…», «il comando rientro si blocca»: il lavoro e' sul programma
_CAMBIA_IL_PROGRAMMA = re.compile(rf"\b(?:manca(?:no|va)?|serv(?:e|irebbe|ono)|vorrei|voglio|aggiung\w*|mett\w*|cre[ai]\w*|fa(?:i|mmi|cci)|scriv\w*|implement\w*|correg\w*|sistem\w*|aggiust\w*|ripar\w*|modific\w*|cambi\w*|miglior\w*|add|fix|implement|change|write|need)\b(?:[^.;!?\n]|\.(?=\w)){{0,70}}?{_UN_PROGRAMMA.pattern}|"
                                  rf"{_UN_PROGRAMMA.pattern}(?:[^.;!?\n]|\.(?=\w)){{0,60}}?\b(?:si (?:blocca|pianta|ferma|chiude|rompe|impalla|inceppa)|non (?:funziona|va|parte|fa|mette|salva|stampa|conta|calcola|viene|vengono|si|ricorda|tiene|chiede|trova|legge|scrive|mostra)|d[aà] (?:un )?errore|sbaglia|crasha|[eè] (?:rotto|sbagliato|lento)|correggi\w*|sistema\w*|aggiusta\w*|mi manca|crashes|fails|is broken|does(?:n['’]t| not) work)", _I)
# «…usando noleggio.py», «segnalo col programma del noleggio»: il programma e' il mezzo, e il dato lo vuole cambiato davvero
_COL_PROGRAMMA = re.compile(rf"\b(?:col|coi|con (?:il|lo|la|l['’])|con|usa\w*|tramite|attraverso|using|with|use)\b\s{{0,3}}(?:il |lo |la |l['’] ?|i |the )?(?:\w{{1,20}} ){{0,2}}?(?:programm(?:a|ino)|script|gestionale|comando|program|[\w-]{{1,40}}\.(?:py|js|mjs|rb|php|go|sh|bat|cmd|ps1))\b", _I)
_IN_CIMA = r"(?:^|[.;:,!?\n]\s{0,3}|\b(?:e|poi|quindi|and|then|ma)\s{1,3})(?:per favore\s{1,3}|dopo\s{1,3}|infine\s{1,3}|alla fine\s{1,3}|poi\s{1,3}|quindi\s{1,3}|then\s{1,3}|please\s{1,3}|anche\s{1,3}|mi\s{1,3}){0,2}"
# «…e poi lancialo sui miei dati», «rifai il riepilogo», «segna che è rientrato»: il risultato lo vuole davvero. «Provalo» no: e' una prova
_LO_VUOLE_DAVVERO = re.compile(rf"{_IN_CIMA}(?:lanc(?:i|ia|ial[oaie])|esegu(?:i|il[oaie])|avvi(?:a|al[oaie])|fal[lo]o? (?:partire|girare|rientrare|uscire)|fa(?:i|mmi) (?:partire|girare|rientrare|uscire)|usal[oa]|applical[oaie]?|rifa(?:i|ll[oaie]|mmi)|"
                               r"rigenera\w{0,3}|ricrea\w{0,3}|ricalcola\w{0,3}|aggiorna\w{0,3}|converti\w{0,3}|importa\w{0,3}|registra\w{0,3}|segna(?:l[oaie]|mi|melo|mela)?|riordina\w{0,3}|sistemami i dati|run|execute|launch it|apply it|regenerate|update)\b|"
                               r"\b(?:puoi|potresti|riesci a|mi|me l[oa]|can you|could you)\s{1,3}(?:lanci|esegui|avvii|segni|registri|lanciar\w*|eseguir\w*|avviar\w*|segnar\w*|registrar\w*|run|execute)\b", _I)
# «Cancella quelli del 2024», «togli quelli doppi», «aumenta i prezzi»: un ordine, ed e' sul programma solo se dopo ne nomina un pezzo
_UN_ORDINE = re.compile(rf"{_IN_CIMA}(?:cancell(?:a|al[oaie])|elimin(?:a|al[oaie])|aument(?:a|al[oaie])|abbass(?:a|al[oaie])|togli(?:l[oaie])?|lev(?:a|al[oaie])|metti(?:l[oaie])?|aggiung(?:i|il[oaie])|sistem(?:a|al[oaie])|cambi(?:a|al[oaie])|corregg(?:i|il[oaie])|spost(?:a|al[oaie])|"
                        r"svuot(?:a|al[oaie])|azzer(?:a|al[oaie])|rinomin(?:a|al[oaie])|delete|remove|increase|change|add|set|"
                        # «…sistemalo e poi iscrivi Anna Neri»: la iscriveva e poi la toglieva (il settimo ricontrollo, 1/1/2027)
                        r"iscriv(?:i|il[oaie]|imi)|inserisc(?:i|il[oaie]|imi)|caric(?:a|al[oaie]|ami)|scaric(?:a|al[oaie]|ami)|chiud(?:i|il[oaie])|archivi(?:a|al[oaie])|unisc(?:i|il[oaie])|fond(?:i|il[oaie])|pulisc(?:i|il[oaie]|imi)|prenot(?:a|al[oaie]|ami)|vend(?:i|il[oaie])|"
                        r"applica|restituisc(?:i|il[oaie])|annull(?:a|al[oaie])|conferm(?:a|al[oaie])|pag(?:a|al[oaie])|incass(?:a|al[oaie])|riemp(?:i|il[oaie])|compil(?:a|al[oaie])|divid(?:i|il[oaie])|assegn(?:a|al[oaie])|scriv(?:i|il[oaie]|ici)|scal(?:a|al[oaie])|"
                        r"fa(?:i|mmi|gli|lle) (?:il|la|un|una|l['’]) ?(?:reso|rientro|iscrizion\w|ordin\w|vendit\w|prenotazion\w|pagament\w|scaric\w|caric\w|uscit\w|entrat\w|prestit\w)|import|mark|load|close|archive|merge|clean|insert|register|enter)\b", _I)
# «Archiviali», «uniscili», «puliscimi il file»: si dice dei dati, non del programma, e non e' «un comando che…»
_DEI_DATI = re.compile(r"\b(?:iscriv|inserisc|caric|scaric|chiud|archivi|unisc|fond|pulisc|prenot|vend|restituisc|annull|pag|incass|assegn|scal)(?:i|a)?(?:l[oaie]|mi)\b", _I)
# «Correggilo per favore», «sistemalo tu»: dopo non c'e' niente
_CORTESIE = re.compile(r"\b(?:per (?:favore|piacere|cortesia)|perfavore|grazie|please|pls|subito|adesso|ora|tu|te|anche|pure|bene|se (?:puoi|riesci)|mi raccomando|thanks?|thank you)\b", _I)
_PEZZO_DEL_PROGRAMMA = re.compile(rf"{_UN_PROGRAMMA.pattern}|\b(?:totale|titolo|intestazione|messaggio|stampa|scritta|calcolo|formula|somma|grafico|schermata|finestra|tasto|campo|filtro|ricerca|riga (?:di codice|\d+)|parte|possibilit[aà]|modo|cosa che|che (?:si|mi|quando|se|controll|avvis|stamp|chied))\b", _I)
_PROVA = re.compile(r"\b(?:prova|provalo|provala|testa|testalo|test)\b", _I)
# «npm install», «pip freeze >»: quello che serve al programma non e' un dato dell'utente, e non si annulla
_DEL_PROGRAMMA = re.compile(r"(?:^|[\\/])(?:package(?:-lock)?\.json|requirements[\w-]*\.txt|[tj]sconfig[\w.-]*\.json|composer\.json|pipfile(?:\.lock)?|[^\\/]+\.(?:toml|ini|cfg|md|lock|ya?ml))$", _I)


_FINE = re.compile(r"[;!?\n]|\.(?!\w)")
# «uno script che legge noleggi.csv e segna i rientri»: segna lo script, non e' un ordine
_CHE_FA = re.compile(rf"{_UN_PROGRAMMA.pattern}[^,:]{{0,40}}?\s(?:che|per|which|that|to)\s(?!(?:d[aà]|non|si|mi|ha)\b)[^,:]{{0,120}}$", _I)


def _vuole_il_dato(chiesto: str) -> bool:
    """Una frase della richiesta vuole che quei dati cambino davvero."""
    if _COL_PROGRAMMA.search(chiesto):
        return True
    for m in _LO_VUOLE_DAVVERO.finditer(chiesto):
        prima = _FINE.split(chiesto[max(0, m.start() - 160):m.start() + 1])[-1]
        if not _PROVA.search(m[0]) and not _CHE_FA.search(prima):
            return True
    for m in _UN_ORDINE.finditer(chiesto):
        dopo, prima = _FINE.split(chiesto[m.end():m.end() + 90])[0].split(", ")[0], _FINE.split(chiesto[max(0, m.start() - 160):m.start() + 1])[-1]
        if _DEI_DATI.search(m[0]):
            return True
        if _CHE_FA.search(prima):
            continue
        di_prima = bool(re.search(r"l[oaie]\W*$", m[0], _I)) and not re.search(r"\w", re.split(r",|(?:^|\s)(?:e|poi|and|then)\s", _CORTESIE.sub(" ", dopo))[0])   # «…non mette il totale in fondo: aggiungilo»: la cosa e' detta prima
        if di_prima and not re.search(r"\w", prima):   # «Nel programma il telefono non viene salvato. Sistemalo.»: e' la frase prima
            prima = next((x for x in reversed(_FINE.split(chiesto[max(0, m.start() - 300):m.start()])) if re.search(r"\w", x)), prima)
        if not _PEZZO_DEL_PROGRAMMA.search(prima if di_prima else dopo):
            return True
    return False


def _solo_un_risultato(stato: dict, dato: str) -> bool:
    """Il programma quel file lo scrive e non lo legge mai: e' il riepilogo che l'utente aspetta, non il suo registro."""
    nome = re.escape(file_di_code._corto(dato))
    for s, a, e in file_di_code._passi(stato):
        testo = str(a.get("contenuto") or "") if s == "scrivi_file" else str(e or "") if s == "leggi_file" else ""
        if not (m := re.search(rf"(?:(\w{{1,40}})\s{{0,3}}=\s{{0,3}})?[^\n=]{{0,60}}[\"'](?:[^\"'\n]{{0,80}}[\\/])?{nome}[\"']", testo[:200_000], _I)):
            continue
        chi = rf"(?:[\"'][^\"'\n]{{0,80}}{nome}[\"']" + (rf"|\b{re.escape(m[1])}\b" if m[1] else "") + ")"
        aperti = re.findall(rf"\b(?:open|createWriteStream|writeFile\w*|readFile\w*|read_csv|read_excel|to_csv|to_excel|load_workbook|save)\(\s{{0,3}}{chi}[^\n)]{{0,80}}", testo[:200_000], _I)
        if aperti:
            return all(re.search(r"(?i)^(?:createWriteStream|writeFile|to_csv|to_excel|save)|[\"'](?:mode=)?[wx]b?t?\+?[\"']", x) for x in aperti)
    return False


def _e_una_prova(stato: dict, dati: list[str], comando: str = "", anche_se_li_vuole: bool = False) -> list[str]:
    """Quali di questi dati un comando ha cambiato solo per provare. Solo se e' chiaro: il lavoro chiesto e' un pezzo del programma, il comando lancia quel programma, e niente dice che quei dati devono cambiare. «Segna che SC02 è
    rientrato», con il programma corretto per strada, tornava indietro, e la risposta diceva di si' (il sesto ricontrollo, 1/1/2027)."""
    chiesto = " ".join(str(file_di_code._detto(stato) or "")[:6000].split(" "))
    cambiati = set()
    for s, a, e in file_di_code._passi(stato):
        p = str(a.get("percorso") or "").lower()
        if s in ("scrivi_file", "modifica_file") and not file_di_code._ANDATA_MALE.match(e) and p.rsplit(".", 1)[-1] in file_di_code._PROGRAMMI and not (s == "scrivi_file" and str(e).startswith("Creato")):
            cambiati.add(file_di_code._corto(p))
    if not cambiati or not any(re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", comando.lower()) for n in cambiati):
        return []   # uno script scritto da Jack per cambiare i dati, o un'installazione: e' proprio il lavoro
    if not _CAMBIA_IL_PROGRAMMA.search(chiesto) or not anche_se_li_vuole and _vuole_il_dato(chiesto):
        return []
    da_cambiare = {file_di_code._corto(n) for n in file_di_code.da_cambiare(chiesto)}
    return [d for d in dati if file_di_code._corto(d) not in da_cambiare and not _DEL_PROGRAMMA.search(d) and not _solo_un_risultato(stato, d)]


def dopo(stato: dict, esito: dict, comando: str = "") -> str:
    """Dopo un comando: se ha scritto nei dati per prova, si segna, e all'AI si dice che ci pensa Jack."""
    dati = [d for d in esito.get("salvati") or [] if isinstance(d, str)] if isinstance(esito, dict) else []
    if not dati:
        return ""
    if not (prova := _e_una_prova(stato, dati, comando)):
        suoi = [d for d in dati if not _DEL_PROGRAMMA.search(d)]
        if not suoi or stato.get("dati_toccati") or not _e_una_prova(stato, suoi, comando, anche_se_li_vuole=True):
            return ""
        stato["dati_toccati"] = True   # ha chiesto il programma e anche un dato: quale dei due fosse questo comando lo sa l'AI
        return f"\n\n[Nota dell'app: questo comando ha scritto nei dati veri dell'utente ({_elenco(suoi)}). Se è quello che ha chiesto va bene così; se era solo una prova, rimetti tu com'era quel dato prima di rispondere, e dillo.]"
    segnati = stato.setdefault(CHIAVE, [])
    if (aperte := _APERTE.get()) is not None and not any(s is stato for s in aperte):
        aperte.append(stato)
    segnati += [d for d in prova if d not in segnati]
    return (f"\n\n[Nota dell'app: questa prova ha scritto nei dati veri dell'utente ({_elenco(prova)}). Finite le prove li rimette l'app com'erano prima: tu non toccarli. Nella risposta di' che era una prova, non che quella cosa e' stata "
            "registrata.]")


async def prima_di_scrivere(stato: dict, nome: str, percorso: str) -> None:
    """Jack sta per cambiare lui un file dei dati su cui ha appena provato: prima la prova si toglie, se no alla fine si annullava anche la sua modifica («manca SC04: mettilo», e SC04 spariva)."""
    segnati = stato.get(CHIAVE) or []
    if nome not in ("modifica_file", "scrivi_file", "elimina_file") or not (suoi := [d for d in segnati if file_di_code._corto(d) == file_di_code._corto(percorso)]):
        return
    stato[CHIAVE] = [d for d in segnati if d not in suoi]
    for d in suoi:
        if (await _ripristina(stato, d)).get("ok"):
            stato.setdefault("dati_rimessi", []).append(d)


# Chi preme Stop a meta' di una prova (o una risposta che cade) non arriva alla fine: i dati si rimettono lo stesso
_APERTE: contextvars.ContextVar[list | None] = contextvars.ContextVar("prove_aperte", default=None)
_IN_CORSO: set = set()


def comincia() -> tuple:
    return _APERTE.set(aperte := []), aperte


def finisce(segno, aperte: list[dict]) -> None:
    _APERTE.reset(segno)
    for stato in aperte:
        if stato.get(CHIAVE) and (stato.get("luogo_pc") or {}).get("cartella"):
            compito = asyncio.get_running_loop().create_task(rimetti(stato, ""))
            _IN_CORSO.add(compito)
            compito.add_done_callback(_IN_CORSO.discard)


def _elenco(nomi: list[str]) -> str:
    return ", ".join(nomi[:4]) + (f" e altri {len(nomi) - 4}" if len(nomi) > 4 else "")


async def _ripristina(stato: dict, dato: str) -> dict:
    luogo, chi = stato.get("luogo_pc") or {}, stato.get("chi")
    try:
        return await collegamento_pc.chiedi(stato["username"], luogo["pc"], "ripristina", {"cartella": luogo["cartella"], **(chi.argomenti if chi else {}), "percorso": dato, "da_secondi": da_secondi(stato), "solo_prove": True}, attesa=20)
    except Exception as exc:  # noqa: BLE001 - la risposta arriva lo stesso, e dice che non li ha rimessi
        print(f"[prova_sui_dati] non rimesso: {type(exc).__name__}: {exc}")
        return {}


async def rimetti(stato: dict, risposta: str) -> str:
    """Le prove sono finite: i dati tornano com'erano prima della prima. Nella risposta si dice."""
    dati, luogo, gia = stato.pop(CHIAVE, None) or [], stato.get("luogo_pc") or {}, stato.pop("dati_rimessi", None) or []
    if not (dati or gia) or not luogo.get("cartella"):
        return risposta
    fatti, no, misti = list(dict.fromkeys(gia)), [], []
    for d in dati[:20]:
        e = await _ripristina(stato, d)
        (fatti if e.get("ok") else misti if e.get("conflitto") == "misto" else no).append(d)
    fatti = list(dict.fromkeys(d for d in fatti if d not in no + misti))
    if fatti:
        risposta = f"{risposta.rstrip()}\n\nPer la prova ho usato i tuoi dati, poi li ho rimessi com'erano: {_elenco(fatti)}."
    if misti:
        risposta = f"{risposta.rstrip()}\n\nAttenzione: provando il programma ho scritto anche in {_elenco(misti)}, e dopo l'ho cambiato ancora: controlla che i dati siano giusti."
    if no:
        risposta = f"{risposta.rstrip()}\n\nAttenzione: la prova ha cambiato anche i tuoi dati, e non sono riuscito a rimetterli com'erano: {_elenco(no)}."
    return risposta


def da_secondi(stato: dict) -> int:
    """Quanti secondi fa e' cominciata questa richiesta: l'orologio del PC puo' essere un altro."""
    try:
        return max(1, int(time.time() - float(stato.get("comincia") or 0)) + 5)
    except (TypeError, ValueError):
        return 1
