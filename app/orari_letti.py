"""«Dune: 14:10, 16:30, 18:00», e quegli orari non li aveva letti nessuno (28/12/2026).

Provando Jack con un'AI vera su un sito di cinema che gli orari li dice solo aprendo il film: ha letto i titoli, e accanto ne ha scritti quarantotto, tutti inventati e tutti verosimili. Chi ci crede resta fuori.
quando_detto.py guarda la prima riga di chi chiede «a che ora»; qui si guardano tutti, per le cose che si leggono in giro: film, treni, negozi, musei.
- manca(): la risposta torna indietro, con la strada per leggerli davvero;
- togli(): se li ridice, spariscono, e l'utente sa che non ci sono.
Solo regole, niente AI. Sta sul server."""
from __future__ import annotations

import datetime
import re

from . import cerca_bene, dove_eravamo, estranei, lo_fa_jack, quando_detto

_I = re.IGNORECASE
VOLTE = 2
_SI_LEGGONO = re.compile(
    r"\b(?:film|cinema|spettacol\w+|proiezion\w+|programmazione|tren[oi]|vol[oi]|aere[oi]|autobus|bus|pullman|traghett\w+|metro|tram|navett\w+|coincidenz\w+|orari[oi]?|che or[ae]|apert[oaie]|apr(?:e|ono)|apertur\w+|chius[oaie]|chiud\w+|chiusur\w+|partenz\w+|"
    r"concert\w+|teatr\w+|muse[oi]|mostr[ae]\b(?!mi)|partit[ae]|tv|televis\w+|canal[ei]|rai|farmaci[ae]|messa|messe|bibliotec\w+|sportell\w+|uffici\w*|ristorant\w+|pizzeri[ae]|negozi\w*|supermercat\w+|palestr\w+|piscin\w+|cors[oi]|lezion\w+|alba|tramonto|"
    r"movies?|showtimes?|trains?|flights?|ferr(?:y|ies)|open(?:ing)?|closes?|hours|museums?|shows?|matches|pharmac\w+|restaurants?|peliculas?|cines?|vuelos?|horarios?|abre|abierto|horaires?|ouvert\w*|seances?|vols?|zug|zuge|flug|fluge|kino|geoffnet|offnungszeit\w*)\b", _I)
# Un programma da inventare: li' gli orari li propone Jack.
_LI_FA_JACK = re.compile(r"\b(?:itinerari\w*|scalett\w+|turni\b|tabella di marcia|organizz\w+|pianific\w+|piano (?:di|per)|giornata tipo|orario (?:di studio|settimanale)|allenament\w+|programma(?:mi|ci|re)|agenda|calendario|itinerary|plan (?:me|my|a)|schedule (?:me|my))\b", _I)
_CON_VIRGOLA = re.compile(r"(?<![\d.,€$£])([01]?\d|2[0-4]),([0-5]\d)(?!\d|\s?(?:€|euro\b|eur\b))")   # «ore 20,30», com'e' scritto in tanti cinema


_adesso = datetime.datetime.now


def _letti(stato: dict) -> set[tuple[int, int]]:
    """Gli orari scritti in quello che ha letto, detti dall'utente o nei messaggi di prima, e che ore sono adesso."""
    fuori: set[tuple[int, int]] = set()
    for t in (*(stato.get("letti_pc") or ()), estranei.intera(stato), *(t for _chi, t in stato.get("detti_prima") or ())):
        t = str(t or "")[:200_000]
        fuori |= set(quando_detto.ore(t, True)) | {(int(m[1]) % 12, int(m[2])) for m in _CON_VIRGOLA.finditer(t)}
    adesso = _adesso()
    return fuori | {((adesso + datetime.timedelta(minutes=n)).hour % 12, (adesso + datetime.timedelta(minutes=n)).minute) for n in range(-15, 6)}


def _detti(risposta: str) -> dict[tuple[int, int], str]:
    return {(int(m[1]) % 12, int(m[2])): " ".join(m[0].split()) for m in quando_detto._ORA.finditer(re.sub(r"```.*?```", " ", risposta[:16_000], flags=re.S))}


def _dopo(stato: dict) -> str:
    """La richiesta di prima, se e' quella che continua e l'aveva fatta nel browser: gli orari nuovi li dovrebbe avere riletti (28/12/2026: «dopo le 8», e i treni dopo le 8 erano inventati)."""
    r, adesso = dove_eravamo._prima(stato), str(stato.get("chiesto") or stato.get("user_message") or "")
    if not r or not r["pagina"] or cerca_bene._ALTRO_LAVORO.search(adesso) or cerca_bene._ALTRO_TEMA.search(adesso):
        return ""
    return r["chiesto"] if cerca_bene.seguito(stato)[1] or dove_eravamo._continua(stato) else ""


def inventati(stato: dict, risposta) -> list[str]:
    """Gli orari della risposta che non stanno scritti da nessuna parte. [] = vanno bene, o qui non si puo' dire: uno solo puo' essere un conto («parte alle 8:10 e ci mette due ore»)."""
    if not isinstance(risposta, str) or not ((stato.get("browser_dove") or stato.get("pagine_viste")) and stato.get("letti_pc") or _dopo(stato)):
        return []
    chiesto = lo_fa_jack._liscio(f"{estranei.chiesto(stato)} {_dopo(stato)}")
    if not _SI_LEGGONO.search(chiesto) or _LI_FA_JACK.search(chiesto) or len(detti := _detti(risposta)) < 2:
        return []
    letti = _letti(stato)
    fuori = [com_e for ora, com_e in detti.items() if ora not in letti]
    return fuori if len(fuori) >= 4 or len(fuori) >= 2 and len(fuori) * 2 > len(detti) else []


_UNA_VOCE = re.compile(r"^\s*(?:[-*•·–|]|\d{1,2}[.)]\s|#{1,4}\s)")
_UN_CINEMA = re.compile(r"\b(?:cinema|cine|multisala|multiplex|uci|the space|sala|sale|teatro)\b", _I)
_FRA_VIRGOLETTE = re.compile(r"\*\*[^*\n]{1,120}\*\*|«[^»\n]{1,120}»|“[^”\n]{1,120}”|\"[^\"\n]{1,120}\"|(?<![\w*])\*[^*\n]{1,120}\*(?![\w*])|(?<!\w)_[^_\n]{1,120}_(?!\w)")


def _citta(stato: dict, risposta: str) -> str:
    """L'unica citta' di cui si parla: quella che ha detto l'utente, se no quella della risposta. "" = nessuna, o piu' d'una."""
    # Nella risposta conta la citta' dei cinema, non quella di un titolo: con «Napoli - New York» in programma si finiva nei cinema di Napoli (28/12/2026).
    detta = _FRA_VIRGOLETTE.sub(lambda m: m[0] if _UN_CINEMA.search(m[0]) else " ", "\n".join(r for r in risposta[:4000].split("\n") if not _UNA_VOCE.match(r) or _UN_CINEMA.search(r)))
    for testo in (estranei.intera(stato), detta):
        dette = {z.split("/")[1]: w for w in re.findall(r"[^\W\d_]{4,}(?:\s(?:Emilia|Calabria))?", testo) if w[:1].isupper() and (z := cerca_bene._zona(w))}
        if dette:
            return next(iter(dette.values())) if len(dette) == 1 else ""
    return ""


def _dove_ci_sono(stato: dict, risposta: str) -> str:
    """La strada per leggerli davvero, pronta da fare."""
    chiesto = lo_fa_jack._liscio(estranei.chiesto(stato))
    if re.search(r"\b(?:film|cinema|movies?|showtimes?)\b", chiesto) and (citta := _citta(stato, risposta)) and (url := cerca_bene.da_dove(f"che film danno stasera a {citta}")) and \
            not any("mymovies.it" in str(x) for x in (*(stato.get("diretti") or ()), *(stato.get("browser_dove") or {}).values())):
        stato["dritto_pronto"] = url
        return f"I cinema di {citta}, con gli orari di ogni film, sono tutti in una pagina: {lo_fa_jack._da_fare(stato, 'pc_browser_apri', {'url': url, 'spiegazione': 'Leggo gli orari di oggi'})}."
    if mano := lo_fa_jack._davanti(stato)[0]:
        return f"Leggili dove stanno: apri la voce giusta nella pagina che hai davanti (pc_browser_clicca, mano {mano}, poi pc_browser_leggi), o cerca la stessa cosa in un altro sito."
    if (r := dove_eravamo._prima(stato)) and r["pagina"] and _dopo(stato):
        return f"Rileggili dove li avevi letti prima: {lo_fa_jack._da_fare(stato, 'pc_browser_apri', {'url': r['aperto'] or r['pagina'][1], 'spiegazione': 'Riapro i risultati'})}."
    return "Leggili dove stanno scritti: apri la pagina giusta con pc_browser_apri, poi pc_browser_leggi."


def manca(stato: dict, risposta) -> str:
    """Prima che la risposta arrivi all'utente: la nota per leggerli davvero, "" se va bene cosi'."""
    if stato.get("orari_rimandati", 0) >= VOLTE or stato.get("schermo_fermato") or not (fuori := inventati(stato, risposta)):
        return ""
    stato["orari_rimandati"] = stato.get("orari_rimandati", 0) + 1
    return (f"(Controllo automatico di Jack, non dell'utente) Nella risposta ci sono orari che non stanno scritti in niente di quello che hai letto: {', '.join(f'«{x}»' for x in fuori[:8])}{' e altri' if len(fuori) > 8 else ''}. "
            f"Un orario inventato fa trovare chiuso, o fa perdere il film: non si scrive mai. {_dove_ci_sono(stato, risposta)} Poi ridai la risposta per intero, con gli orari che leggi davvero; quelli che non trovi lasciali fuori, e di' che non ci sono scritti.")


# Le stesse parole sono in note_tradotte.py, per chi non scrive in italiano.
ALCUNI = "Alcuni orari non li ho trovati scritti nelle pagine che ho letto, quindi non te li do a caso."
NESSUNO = "Gli orari non li ho trovati scritti nelle pagine che ho letto, quindi non te li do a caso."


def togli(stato: dict, risposta):
    """L'ultima difesa: gli orari mai letti spariscono dalla risposta, e l'utente lo sa."""
    if not inventati(stato, risposta):
        return risposta
    letti, righe, tolti, restano, dentro = _letti(stato), [], 0, 0, False

    def falso(m: re.Match) -> bool:
        return (int(m[1]) % 12, int(m[2])) not in letti
    for riga in risposta.split("\n"):
        dentro ^= riga.lstrip().startswith("```")
        ore = [] if dentro else list(quando_detto._ORA.finditer(riga))
        falsi = [m for m in ore if falso(m)]
        restano += len(ore) - len(falsi)
        if not falsi:
            righe.append(riga)
            continue
        tolti += len(falsi)
        if not _UNA_VOCE.match(riga):   # «comincia alle 20:30 e finisce alle 22:45»: senza l'orario la frase non dice niente
            frasi = [f for f in re.split(r"(?<=[.!?])\s+", riga) if not any(falso(m) for m in quando_detto._ORA.finditer(f))]
            if " ".join(frasi).strip():
                righe.append(" ".join(frasi))
            continue
        for m in reversed(falsi):
            prima = re.sub(r"(?:\s*(?:[,;/·•–—-]|\be\b|\band\b|\by\b))?\s*(?:\b(?:alle|dalle|ore|at|h)\s*)?$", "", riga[:m.start()], flags=_I)
            riga = prima + riga[m.end():]
        riga = re.sub(r"\(\s*[,;:]?\s*\)|(?<=[:|])\s*[,;/·]\s*", " ", riga)
        riga = re.sub(r"\|\s*(?=\|)", "| — ", riga) if riga.lstrip().startswith("|") else re.sub(r"[\s,;:–—-]+$", "", riga)
        if re.search(r"[^\W\d_]", riga):
            righe.append(riga)
    testo = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()
    if not tolti:
        return risposta
    return f"{testo}\n\n{ALCUNI if restano else NESSUNO}".strip()
