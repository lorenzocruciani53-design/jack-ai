"""Non girare a vuoto: la stessa ricerca con le parole in un altro ordine, la stessa cartella riletta uguale (24/12/2026).

Provando Jack con un'AI vera: per una fattura che stava nel gestionale dell'utente ha fatto piu' di trenta ricerche sul web, tutte con le stesse cinque
parole mescolate, cinque minuti in tutto. Un'AI piccola non si accorge di ripetersi, il codice si':
- gia_cercata(): la terza ricerca senza nemmeno una parola nuova non parte, e all'AI si dice che i risultati li ha gia';
- identico(): chi rilegge la stessa cosa e la trova uguale se lo sente dire, e la terza volta gli si dice di cambiare strada o di fermarsi; lo stesso per chi cambia una parola ogni
  volta e riceve sempre lo stesso errore (25/12/2026: venticinque «sposta», e mancava la cartella d'arrivo);
- per_il_passo(): dirlo a un'AI piccola non basta (cercando un comando ha riletto la stessa finestra otto volte): dalla terza volta quello strumento, per un passo, non c'e';
- rifiutata(): il gesto che l'app non rifa', perche' l'ha gia' visto andare a vuoto, vale come una risposta uguale (30/12/2026: «milano» scritto venti volte nella stessa casella di ucicinemas.it, cinque minuti);
- basta(): se continua lo stesso, si chiude con quello che si e' visto. E si chiude subito quando l'utente ha fermato Jack sul PC: un'AI piccola provava altri tredici gesti.

Vale per una risposta sola (i conti stanno in «stato»): nel messaggio dopo si ricomincia, perche' intanto le cose cambiano."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata

RICERCHE = ("ricerca_web", "ricerca_approfondita")
_VUOTE = frozenset("""di del della dello dei delle degli da dal dalla in nel nella nei nelle per con su sul sulla il lo la le gli un una uno che chi come cosa quale quali quando dove ed
o oppure e sono non piu the of for and in on to is are what how where de el los las en y por para le les des et pour un une du der die das und fur von zu""".split())
_NON_CONTANO = ("spiegazione", "pensiero", "perche", "manda_a", "mi_aspetto")   # dette ogni volta con altre parole
_ASPETTANO = re.compile(r"aspetta|data_ora|foto_schermo$")   # aspettare due volte e' normale
_NON_RIUSCITO = re.compile(r"(?:PC\w*: )?(?:Errore|NON [A-Z]{4,}|FERMO AL GESTO|SENZA EFFETTO)")
_FINESTRA_DOPO = re.compile(r"\n(?:\(|Adesso[,.:] )")   # quello che viene dopo l'errore: la finestra com'e' adesso, le altre note
_GIA_FATTO = re.compile(r"(?:PC\w*: )?(?:NON CAMBIATO: quest[ae] righ[ae] c|In [^\n]{1,200} non c'era niente da cambiare)")
TROPPE = 5   # risposte uguali per la terza volta o piu', in una risposta sola: poi si chiude
DI_FILA = 3   # e se sono una dietro l'altra, senza niente di diverso in mezzo, bastano queste (29/12/2026: la stessa pagina aperta otto volte)


def _parole(testo) -> frozenset[str]:
    piatto = "".join(c for c in unicodedata.normalize("NFD", str(testo or "").lower()) if unicodedata.category(c) != "Mn")
    return frozenset(p for p in re.findall(r"[^\W_]+", piatto) if (len(p) > 2 or p.isdigit()) and p not in _VUOTE)


def gia_cercata(stato: dict, query) -> str:
    """Quello che si risponde all'AI invece di cercare ancora. "" = la ricerca si fa."""
    nuove = _parole(query)
    simili = [p for p in stato.get("ricerche_fatte") or [] if len(p & nuove) * 2 >= len(nuove)]
    if not nuove or len(simili) < 2 or nuove - frozenset().union(*simili):
        return ""
    return (f"NON RIFATTA: in questa risposta hai gia' cercato {len(simili)} volte queste stesse parole, e i risultati sono qui sopra. Rispondi con quello che hai trovato. Se la "
            "cosa sta nei file o in un programma dell'utente, sul web non c'e': guarda li'. Se non hai modo, di' in una frase che cosa non hai trovato.")


def come_chiave(query) -> str:
    return " ".join(re.findall(r"\w+", str(query or "").lower()))


def fatte(stato: dict) -> set[str]:
    """Le ricerche gia' fatte in questa richiesta, dall'AI o dall'app: parola per parola."""
    fuori = set()
    for m in stato.get("messages") or ():
        for c in m.get("tool_calls") or () if isinstance(m, dict) else ():
            f = c.get("function") or {}
            if f.get("name") in RICERCHE:
                try:
                    fuori.add(come_chiave((json.loads(f.get("arguments") or "{}") or {}).get("query")))
                except (ValueError, AttributeError, TypeError):
                    pass
    return fuori - {""}


def segna_ricerca(stato: dict, query, esito: str) -> None:
    """Una ricerca non riuscita (motori fermi) non conta: quella si puo' rifare."""
    if (nuove := _parole(query)) and not str(esito).startswith(("Errore", "NON ")):
        stato.setdefault("ricerche_fatte", []).append(nuove)


def _sempre_quell_errore(stato: dict, nome: str, esito: str) -> str:
    """Lo stesso strumento risponde lo stesso errore, parola per parola, con dati ogni volta un po' diversi. Tre file che non ci sono danno tre errori diversi: quelli non contano."""
    errore = " ".join(_FINESTRA_DOPO.split(str(esito))[0].split())
    if _GIA_FATTO.match(errore):   # le sette righe c'erano gia', e le ha rimandate cinque volte, ogni volta in un altro ordine (27/12/2026)
        quante = stato["gia_fatto"] = stato.get("gia_fatto", 0) + 1
        if quante < 2:
            return ""
        stato["riposa"] = nome
        stato["sempre_uguale"] = stato.get("sempre_uguale", 0) + (quante > 2)
        return f"\n(E' la {quante}a volta che quello che vuoi scrivere c'e' gia': questa parte e' FINITA, e non si rifa'. Fai quello che manca ancora della richiesta; se non manca niente rispondi adesso all'utente.)"
    if not _NON_RIUSCITO.match(errore):
        return ""
    visti = stato.setdefault("stessi_errori", {})
    quante = visti[nome, errore] = visti.get((nome, errore), 0) + 1
    if quante < 3:
        return ""
    if quante > 3:
        stato["riposa"] = nome
    stato["sempre_uguale"] = stato.get("sempre_uguale", 0) + 1
    return (f"\n(E' la {quante}a volta che {nome} risponde questo stesso errore, anche se cambi i dati. Rileggi che cosa chiede: da' proprio quello che manca, o prendi un'altra strada. Se "
            "non ce n'e', fermati e di' all'utente in due frasi che cosa hai fatto e che cosa manca.)")


def _chiave(nome: str, argomenti: dict) -> str:
    return nome + json.dumps({k: v for k, v in argomenti.items() if k not in _NON_CONTANO and v not in (None, "", [], {})}, sort_keys=True, ensure_ascii=False, default=str)


def va_avanti(stato: dict, chiamate) -> bool:
    """Fra le chiamate dell'AI ce n'e' una mai fatta: sta andando avanti. La stessa identica, riscritta fra un richiamo e l'altro, no (29/12/2026: undici giri sulla stessa pagina)."""
    fatte = stato.get("gia_visti") or {}
    for c in chiamate or ():
        f = c.get("function") or {}
        try:
            argomenti = json.loads(f.get("arguments") or "{}")
        except (TypeError, ValueError):
            return True
        if not isinstance(argomenti, dict) or _chiave(str(f.get("name")), argomenti) not in fatte:
            return True
    return False


def identico(stato: dict, nome: str, argomenti: dict, esito: str) -> str:
    """La nota da mettere in fondo quando lo stesso strumento, con gli stessi dati, risponde la stessa cosa. "" = e' la prima volta, o e' cambiata."""
    if _ASPETTANO.search(nome) or not isinstance(argomenti, dict):
        return ""
    chiave = _chiave(nome, argomenti)
    impronta = hashlib.sha1(re.sub(r"\s+", " ", str(esito)).encode("utf-8", "replace")).hexdigest()
    visti = stato.setdefault("gia_visti", {})
    prima, volte = visti.get(chiave) or ("", 0)
    volte = volte + 1 if prima == impronta else 1
    visti[chiave] = (impronta, volte)
    stato["uguali_di_fila"] = stato.get("uguali_di_fila", 0) + 1 if volte >= 3 else 0
    stato["riposa"] = nome if volte >= 3 else ""   # un'altra cosa, o la stessa che adesso risponde diverso: torna a disposizione
    if volte < 3 and (nota := _sempre_quell_errore(stato, nome, esito)):
        return nota
    if volte < 2:
        return ""
    if volte == 2:
        return "\n(Uguale a prima: l'avevi gia' chiesto con gli stessi dati e la risposta e' la stessa. Non rifarlo: vai al passo dopo, o prendi un'altra strada.)"
    stato["sempre_uguale"] = stato.get("sempre_uguale", 0) + 1
    return (f"\n(E' la {volte}a volta, ed e' sempre uguale: cosi' non cambia. Fai una cosa DIVERSA adesso; se non ce n'e', fermati e di' all'utente in due frasi che cosa hai "
            "visto e che cosa manca.)")


def rifiutata(stato: dict, nome: str, conta: int = 1, subito: bool = False) -> None:
    """L'AI voleva rifare un gesto che non serve, e l'app non l'ha fatto. Dirglielo non basta: quello strumento riposa un giro (subito: gia' dalla prima volta) e dalla seconda di fila conta come una risposta uguale.
    Intanto la pagina la cambia l'app (al_posto_suo.fuori_dal_vicolo)."""
    volte = stato["rifiutate"] = stato.get("rifiutate", 0) + conta
    if subito or volte > 1:
        stato["riposa"] = nome
    if conta and volte > 1:
        stato["sempre_uguale"] = stato.get("sempre_uguale", 0) + 1


def riuscita(stato: dict, muove: bool, esito) -> None:
    """Un gesto andato a buon fine: la fila di quelli rifiutati ricomincia. Rileggere la stessa pagina no: non ha cambiato niente."""
    if muove and stato.get("rifiutate") and not _NON_RIUSCITO.match(str(esito)):
        stato["rifiutate"] = 0


def per_il_passo(stato: dict, tools: list[dict] | None) -> list[dict] | None:
    """Gli strumenti del passo dopo: quello che ha appena risposto tre volte la stessa cosa riposa un giro."""
    fermo = stato.get("riposa")
    altri = [t for t in tools or [] if t["function"]["name"] != fermo] if fermo else []
    return altri or tools


def basta(stato: dict) -> bool:
    """Ha girato a vuoto troppe volte, o l'utente l'ha fermato: il prossimo passo e' la risposta all'utente."""
    return bool(stato.get("schermo_fermato") or stato.get("rispondi_ora")) or stato.get("sempre_uguale", 0) >= TROPPE or stato.get("uguali_di_fila", 0) >= DI_FILA
