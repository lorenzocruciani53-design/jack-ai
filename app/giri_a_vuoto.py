"""Non girare a vuoto: la stessa ricerca con le parole in un altro ordine, la stessa cartella riletta uguale (24/12/2026).

Provando Jack con un'AI vera: per una fattura che stava nel gestionale dell'utente ha fatto piu' di trenta ricerche sul web, tutte con le stesse cinque
parole mescolate, cinque minuti in tutto. Un'AI piccola non si accorge di ripetersi, il codice si':
- gia_cercata(): la terza ricerca senza nemmeno una parola nuova non parte, e all'AI si dice che i risultati li ha gia';
- identico(): chi rilegge la stessa cosa e la trova uguale se lo sente dire, e la terza volta gli si dice di cambiare strada o di fermarsi;
- per_il_passo(): dirlo a un'AI piccola non basta (cercando un comando ha riletto la stessa finestra otto volte): dalla terza volta quello strumento, per un passo, non c'e';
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
TROPPE = 5   # risposte uguali per la terza volta o piu', in una risposta sola: poi si chiude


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


def segna_ricerca(stato: dict, query, esito: str) -> None:
    """Una ricerca non riuscita (motori fermi) non conta: quella si puo' rifare."""
    if (nuove := _parole(query)) and not str(esito).startswith(("Errore", "NON ")):
        stato.setdefault("ricerche_fatte", []).append(nuove)


def identico(stato: dict, nome: str, argomenti: dict, esito: str) -> str:
    """La nota da mettere in fondo quando lo stesso strumento, con gli stessi dati, risponde la stessa cosa. "" = e' la prima volta, o e' cambiata."""
    if _ASPETTANO.search(nome) or not isinstance(argomenti, dict):
        return ""
    dati = {k: v for k, v in argomenti.items() if k not in _NON_CONTANO and v not in (None, "", [], {})}
    chiave = nome + json.dumps(dati, sort_keys=True, ensure_ascii=False, default=str)
    impronta = hashlib.sha1(re.sub(r"\s+", " ", str(esito)).encode("utf-8", "replace")).hexdigest()
    visti = stato.setdefault("gia_visti", {})
    prima, volte = visti.get(chiave) or ("", 0)
    volte = volte + 1 if prima == impronta else 1
    visti[chiave] = (impronta, volte)
    stato["riposa"] = nome if volte >= 3 else ""   # un'altra cosa, o la stessa che adesso risponde diverso: torna a disposizione
    if volte < 2:
        return ""
    if volte == 2:
        return "\n(Uguale a prima: l'avevi gia' chiesto con gli stessi dati e la risposta e' la stessa. Non rifarlo: vai al passo dopo, o prendi un'altra strada.)"
    stato["sempre_uguale"] = stato.get("sempre_uguale", 0) + 1
    return (f"\n(E' la {volte}a volta, ed e' sempre uguale: cosi' non cambia. Fai una cosa DIVERSA adesso; se non ce n'e', fermati e di' all'utente in due frasi che cosa hai "
            "visto e che cosa manca.)")


def per_il_passo(stato: dict, tools: list[dict] | None) -> list[dict] | None:
    """Gli strumenti del passo dopo: quello che ha appena risposto tre volte la stessa cosa riposa un giro."""
    fermo = stato.get("riposa")
    altri = [t for t in tools or [] if t["function"]["name"] != fermo] if fermo else []
    return altri or tools


def basta(stato: dict) -> bool:
    """Ha girato a vuoto troppe volte, o l'utente l'ha fermato: il prossimo passo e' la risposta all'utente."""
    return bool(stato.get("schermo_fermato") or stato.get("rispondi_ora")) or stato.get("sempre_uguale", 0) >= TROPPE
