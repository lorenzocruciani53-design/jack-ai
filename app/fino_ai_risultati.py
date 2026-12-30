"""Ha scritto nella casella giusta e la pagina e' rimasta quella di prima: manca il pulsante «Cerca», o la voce da scegliere nell'elenco che si e' aperto (28/12/2026).

Provando con un'AI vera: su Booking ha scritto «Napoli» otto volte nella stessa casella, sempre con Invio, e «Search» stava li' accanto. All'utente ha detto che a Napoli sotto i 100 euro non c'e' niente: non
aveva mai cercato. Su Subito «Dove?» apre un elenco («Milano e provincia», «Milano (MI) comune»), e Invio lo chiude senza scegliere: nove volte di fila. Una persona sceglie la voce e preme il pulsante, senza
pensarci: lo fa l'app.
- dopo():   ha scritto. Se si e' aperto un elenco con quel nome sceglie la voce, se Invio non ha fatto niente preme il pulsante che cerca;
- fermo():  sta per riscrivere la stessa cosa nella stessa casella, e le altre volte non e' cambiato niente: gli si dice che cosa c'e' da premere. Lo stesso con un menu aperto e chiuso di continuo, e con la stessa
            cosa cercata e ricercata con parole sempre diverse;
- un_clic(): «scrivi» niente su un pulsante: voleva premerlo.
Cercare non cambia niente e non manda niente a nessuno. Mai con un messaggio, un destinatario, una password; mai se nel modulo manca ancora un campo obbligatorio. Solo sul server: vale per ogni computer."""
from __future__ import annotations

import asyncio
import re

from . import estranei, parole_pc
from .quale_riga import liscio

_I = re.IGNORECASE
_ANDATA_MALE = ("Errore", "NON ", "FERMATO", "PAUSA", "SENZA EFFETTO", "L'utente NON", "BLOCCAT")
_RIGA = re.compile(r"(?m)^(\d{1,3})\. ([a-zà-ù][a-zà-ù ]{2,24}): ([^\n]{1,260})$")
_CONTORNO = re.compile(r"\s*(?:\[[^\[\]]{1,30}\]|\((?:contiene «[^»]*»|spento|chius[oa]|apert[oa]|obbligatorio|facoltativo|sei qui|(?:non )?(?:scelta|spuntata)[^()]{0,20}|di: [^\n]{0,120}|costa [^()]{0,40}|suggerisce)\))\s*$")
_CONTROLLO = re.compile(r"\(CONTROLLO: ([^\n]{0,1500})")
_PAGINA = re.compile(r"\((https?://[^\s)]{4,400})\)")
_LAMPO = re.compile(r"e' comparso per un attimo ((?:«[^«»\n]{1,120}»(?:, | e )?){1,12})")
_ELENCO = re.compile(r"(?i)^(?:suggeriment[oi]|risultat[oi]|suggestions?|results?|vorschl[äa]ge|sugerencias|sugest[õo]es)\s*:?\s+(?=\S)")
_SI_SCEGLIE = frozenset(("pulsante", "link", "voce di menu", "voce", "opzione", "scelta", "scheda", "cella", "voce di elenco"))
_CAMPI = frozenset(("campo di testo", "area di testo", "menu a tendina"))
# Dove si scrive un posto: li' il sito vuole una voce del suo elenco. (Sei lingue, senza accenti.)
_UN_POSTO = re.compile(r"\b(?:dove|citta|comune|provincia|regione|localita|luogo|zona|partenza|parti|arrivo|stazione|aeroporto|destinazione|meta|origine|quartiere|cap|indirizzo|fermata|porto|"
                       r"where|city|town|place|location|destination|origin|departure|arrival|station|airport|from|going to|leaving|area|neighbou?rhood|"
                       r"ort|stadt|ziel|abfahrt|ankunft|bahnhof|flughafen|von|nach|ou|ville|lieu|depart|arrivee|gare|aeroport|donde|ciudad|lugar|origen|destino|estacion|aeropuerto|salida|llegada|onde|cidade|origem|partida|chegada|estacao|aeroporto)\b")
_CHE_CERCA = re.compile(r"(?:(?:avvia|fai|inizia|esegui|start|run) (?:la |una |a |the )?)?(?:cerca|ricerca|trova|search|find|buscar?|encontrar|rechercher|recherche|chercher|trouver|suchen?|finden|procurar|pesquisar)"
                        r"(?: (?:ora|adesso|now|hotel|hotels|alloggi\w?|vol[oi]|tren[oi]|bigliett[oi]|offert[ae]|disponibilita|soluzion[ei]|risultat[oi]|viaggi?o?|flights?|trains?|stays?|tickets?|case|auto|lavor[oi]|jobs?|annunci[oi]?|nel sito|sul sito))?|"
                        r"(?:mostra|vedi|visualizza|show|see|view|voir|ver|anzeigen) (?:(?:i|le|the|all|tutti|tutte|les|los|os|gli) )?(?:\d{1,6} )?(?:risultat[oi]|soluzion[ei]|disponibilita|offert[ae]|annunci|alloggi|results?|offers?|resultats?|resultados?|ergebnisse)")
_TROVATI = re.compile(r"\b(?:risultat\w+|trovat[oiae]|annunci|prodott[oi]|articol[oi]|offert[ae]|soluzion[ei]|results?|found|items|products|resultad\w+|resultats?|ergebnis\w*|treffer)\b")
# Qui Invio manda qualcosa a qualcuno, o la voce dell'elenco e' una persona.
_NON_QUI = re.compile(r"(?:a|to|an|para|per|cc|ccn|bcc)|.*\b(?:destinatar\w*|recipient\w*|invit\w*|partecipant\w*|participants?|person[ae]|people|contatt[oi]|contacts?|amic[oi]|friends?|tagga|menziona|assegna\w*|password|pin|codice|otp|code|iban|importo|amount|"
                      r"messagg\w*|message\w*|commento|comment|risposta|reply|chat|oggetto|subject)\b.*")


def _nudo(nome: str) -> str:
    """Il nome senza quello che ci mette il PC: «Dove? (contiene «Milano») [cursore qui]» → «Dove?»."""
    for _ in range(6):
        corto = _CONTORNO.sub("", nome).strip()
        if corto == nome:
            break
        nome = corto
    return nome


def _voci(esito: str) -> list[tuple[int, str, str, str]]:
    """(numero, che cos'e', nome, la riga intera) di quello che c'e' da premere, nell'ordine della pagina."""
    return [(int(m[1]), m[2], _nudo(m[3]), m[3]) for m in _RIGA.finditer(esito[:40_000])]


def _casella(a: dict, voci: list) -> int:
    """La posizione, fra le voci, del campo dove ha scritto. -1 = non si sa."""
    if nome := liscio(re.sub(r"^(?:campo di testo|area di testo|menu a tendina): ", "", str(a.get("nome") or ""))):
        campi = [i for i, v in enumerate(voci) if v[1] in _CAMPI]
        giusti = [i for i in campi if liscio(v2 := voci[i][2]) == nome or liscio(v2).startswith(nome) or nome.startswith(liscio(v2)) and len(liscio(v2)) > 3]
        if len(giusti) == 1:
            return giusti[0]
    qui = [i for i, v in enumerate(voci) if v[1] in _CAMPI and "[cursore qui]" in v[3]]
    return qui[0] if len(qui) == 1 else -1


def _e_quella(nome: str, testo: str) -> int:
    """Quanto una voce dell'elenco e' quello che ha scritto: 3 proprio quella, 2 quella con la provincia o il codice, 1 comincia cosi'. 0 = un'altra."""
    voce, vuole = liscio(_ELENCO.sub("", nome)).strip(" .,:;-"), liscio(testo).strip(" .,:;-")
    if not vuole or not voce:
        return 0
    if voce == vuole:
        return 3
    if voce.startswith(vuole) and re.match(r"[\s,(\-–|/]", voce[len(vuole):]):
        return 2 if re.match(r"[\s,\-–|/]*(?:\([^()]{1,24}\)?|[a-z]{2}\b|ital\w+|tutte|all)", voce[len(vuole):]) else 1
    return 0


def _scegli(voci: list, testo: str, nuove: bool = True) -> tuple[int, str] | None:
    """La voce dell'elenco che si e' aperto: quella che dice proprio cosi', se no la prima che comincia cosi'."""
    buone = [(q, -i, v) for i, v in enumerate(voci) if (not nuove or "[nuovo]" in v[3]) and v[1] in _SI_SCEGLIE and len(v[2]) <= 120 and (q := _e_quella(v[2], testo))]
    return max(buone)[2][0::2][:2] if buone else None   # numero e nome


def _cambiata(esito: str) -> bool:
    """La pagina e' un'altra, o dentro sono arrivati i risultati."""
    detto = (_CONTROLLO.search(esito[:4000]) or [""])[0]
    return "adesso sei su" in detto or bool(_TROVATI.search(liscio(re.sub(r"\be' comparso per un attimo (?:«[^«»\n]*»(?:, | e )?)+", " ", detto.partition("comparsi")[2] + detto.partition("si legge in piu'")[2]))))


def _il_pulsante(voci: list, dove: int) -> tuple[int, str] | None:
    """Il pulsante che fa partire quella ricerca: il piu' vicino alla casella, meglio se viene dopo. None = non c'e', o nel modulo manca ancora qualcosa."""
    if dove < 0:
        return None
    vicini = [(abs(i - dove) + (3 if i < dove else 0), v) for i, v in enumerate(voci) if v[1] in ("pulsante", "link") and abs(i - dove) <= 25 and "(spento)" not in v[3] and "(aperto)" not in v[3] and _CHE_CERCA.fullmatch(liscio(v[2]).strip(" .!»›>"))]
    if not vicini:
        return None
    quanto, v = min(vicini)
    fine = max(dove, next(i for i, x in enumerate(voci) if x is v))
    inizio = min(dove, next(i for i, x in enumerate(voci) if x is v))
    if any(x[1] in _CAMPI and "(obbligatorio)" in x[3] and "(contiene" not in x[3] for x in voci[max(0, inizio - 6):fine + 7]):
        return None   # «Arrivo» e' ancora vuoto
    return v[0], v[2]


def _chiave(stato: dict, a: dict) -> tuple:
    mano = str(a.get("mano") or 1)
    return mano, str((stato.get("browser_dove") or {}).get(mano) or ""), liscio(str(a.get("nome") or a.get("numero") or ""))[:80], liscio(str(a.get("testo") or ""))[:120]


def _davanti(stato: dict) -> dict:
    chi = stato.get("elenco_davanti") or ("", "", "")
    return ((stato.get("elenchi_pc") or {}).get(chi) or {}) if chi[0] == "browser" else {}


def _nome_di(stato: dict, a: dict) -> str:
    """Come si chiama quello che sta per premere, anche se ha detto solo il numero."""
    if not (nome := str(a.get("nome") or "")) and str(a.get("numero") or "").isdigit():
        nome = str((_davanti(stato).get(int(a["numero"])) or ("", ""))[1])
    return liscio(_nudo(re.sub(r"^\s*(?:\d{1,3}\. ?)?(?:[a-zà-ù][a-zà-ù ]{2,24}: )?", "", nome) or nome))[:80]


def un_clic(stato: dict, nome: str, a: dict) -> tuple[str, dict] | None:
    """«pc_browser_scrivi» con niente da scrivere, su un pulsante, un link o una scheda: lo voleva premere (Uffizi, 28/12/2026: quindici volte, e il menu si apriva e si chiudeva). Un campo vero invece si svuota."""
    if nome != "pc_browser_scrivi" or str(a.get("testo") or "").strip() or a.get("file") or a.get("serie") or "pc_browser_clicca" not in str(stato.get("nomi_attivi") or "") or not (cosa := _nome_di(stato, a)):
        return None
    tipi = {v[0] for v in _davanti(stato).values() if liscio(_nudo(str(v[1])))[:80] == cosa}
    if not tipi or tipi & _CAMPI:
        return None
    return "pc_browser_clicca", {k: v for k, v in a.items() if k not in ("testo", "sostituisci", "invio", "cerca")}


_APRE_E_CHIUDE = re.compile(r"\(CONTROLLO: [^\n]{0,300}?«([^«»\n]{1,120})» ora e' (?:aperto|chiuso)\b")
VOLTE_MENU = 3   # aperto, chiuso, aperto


def _segna_il_menu(stato: dict, nome: str, a: dict, esito: str) -> None:
    """Lo stesso menu aperto e chiuso di fila, senza fare altro in mezzo."""
    if nome not in ("pc_browser_clicca", "pc_browser_scrivi", "pc_browser_apri", "pc_browser_tasti") or esito.startswith(_ANDATA_MALE):
        return
    m, prima = _APRE_E_CHIUDE.search(esito[:4000]) if nome == "pc_browser_clicca" else None, stato.get("apre_e_chiude") or ("", 0)
    chi = f"{a.get('mano') or 1} {liscio(_nudo(m[1]))[:80]}" if m else ""
    stato["apre_e_chiude"] = (chi, prima[1] + 1 if chi and chi == prima[0] else 1 if chi else 0)


# Tre frigoriferi con la classe energetica: «frigorifero», «frigorifero basso consumo», «frigorifero classe energetica», «frigorifero 1 porta», «frigorifero piccolo», «frigorifero 135 litri». Dieci minuti, e quel dato stava dentro la
# scheda di ognuno (28/12/2026).
VOLTE_CERCA = 3
_NON_DICONO = frozenset("il lo la i gli le un uno una di del dello della dei degli delle da per con in su a al e ed o the a an of for with and to in on".split())


def _parole(testo) -> list[str]:
    return [p for p in re.findall(r"[^\W_]+", liscio(str(testo or ""))) if p not in _NON_DICONO]


def _radice(p: str) -> str:
    return p[:max(4, len(p) - 2)]


def _dove_cerca(stato: dict, a: dict) -> str:
    return re.sub(r"^www\.", "", re.sub(r"^https?://|[/:?#].*$", "", str((stato.get("browser_dove") or {}).get(str(a.get("mano") or 1)) or "").strip().lower()))


def _gira_intorno(stato: dict, a: dict) -> str:
    """La stessa cosa gia' cercata tre volte in quel sito, ogni volta con una parola in piu' che l'utente non ha detto. "" = si cerca."""
    nuove, sito = _parole(a.get("testo")), _dove_cerca(stato, a)
    if not a.get("invio") or not nuove or not sito or len(nuove[0]) < 4:
        return ""
    gia = [x for x in (stato.get("cercati") or {}).get(sito, ()) if _radice(nuove[0]) in {_radice(p) for p in _parole(x)}]
    dette = {_radice(p) for p in _parole(estranei.chiesto(stato))}
    if len(gia) < VOLTE_CERCA or len(nuove) > 1 and all(_radice(p) in dette for p in nuove[1:]):   # «il frigo Verdolini, quello Bianchi…»: le parole nuove le ha dette lui
        return ""
    return (f"NON CERCATO: su {sito} l'hai gia' cercato {len(gia)} volte con parole diverse ({', '.join(f'«{x[:50]}»' for x in gia[-4:])}), e torna sempre la stessa roba. Quello che manca non sta nell'elenco: sta dentro la pagina di "
            "ogni cosa. Apri quelle che hai gia' trovato, una per mano (pc_browser_clicca sul nome, poi pc_browser_leggi), e leggilo li'. Poi rispondi con quello che hai letto: se un dato non c'e' scritto da nessuna parte, dillo in una riga.")


# Cercava «milano» in un sito di cinema, e l'ha scritto nella casella «Email (obbligatorio)» delle novita' (28/12/2026).
_VUOLE_UNA_MAIL = re.compile(r"(?:(?:inserisci|scrivi|enter)\s)?(?:(?:la|il|the)\s)?(?:(?:tua|tuo|your)\s)?(?:indirizzo\s)?(?:e-?mail|mail|posta elettronica)\b(?!.{0,80}\b(?:telefono|cellulare|numero|phone|mobile|utente|username|user|codice|tessera|or|oppure|o)\b)", _I)


# La ricerca di ucicinemas.it apriva un riquadro vuoto: chiuso quello, l'AI ha riscritto «milano» nell'icona della ricerca, e poi ancora (30/12/2026).
_NON_UNA_VOCE = re.compile(r"\b(?:cerca\w*|ricerc\w*|search|suche\w*|recherch\w*|buscar|cookies?|accedi|registrati|login|sign)\b")


def segna_muta(stato: dict, sito: str) -> str:
    """L'app e' appena uscita da una ricerca che non risponde: quelle parole, in quelle caselle, non si scrivono piu'. Ritorna le parole, o "" se non era una ricerca."""
    provate = [(k[3], v[0]) for k, v in (stato.get("scritti_a_vuoto") or {}).items() if k[3] and v[0] > 1 and re.sub(r"^www\.", "", k[1].lower()) == sito]
    for testo, _volte in provate:
        stato.setdefault("ricerche_mute", {})[sito, testo] = (stato.get("caselle_a_vuoto") or {}).get((sito, testo)) or set()
    return provate[-1][0] if provate else ""


def _voci_del_sito(stato: dict, testo) -> str:
    """Le voci della pagina da cui si va avanti, prima quelle con le parole cercate: «UCI Cinemas Bicocca | Milano» per chi ha scritto «Milano»."""
    tutte = list(dict.fromkeys(str(v[1]) for v in _davanti(stato).values() if v[0] in ("link", "pulsante", "scheda") and 2 < len(str(v[1])) <= 90 and not _NON_UNA_VOCE.search(liscio(str(v[1])))))
    radici = [_radice(p) for p in _parole(testo) if len(p) > 3]
    prime = [v for v in tutte if any(r in liscio(v) for r in radici)][:6]
    voci = [*prime, *(v for v in tutte if v not in prime and len(v) <= 40)][:12]
    return f" ({', '.join(f'«{v}»' for v in voci)})" if voci else ""


def _ricerca_muta(stato: dict, a: dict) -> str:
    sito, casella = _dove_cerca(stato, a), _nome_di(stato, a)
    if len(provate := (stato.get("mute_nel_sito") or {}).get((sito, casella)) or ()) >= VOLTE_MUTE:   # «Milano», «in inglese», «V.O.»: non e' la parola, e' la ricerca di quel sito
        return (f"NON SCRITTO: la ricerca di {sito} non risponde, qualunque cosa ci scrivi: l'hai gia' provata con {', '.join(f'«{x[:40]}»' for x in provate[-4:])}. Quello che cerchi si raggiunge dalle voci del sito: apri quella giusta con "
                f"pc_browser_clicca{_voci_del_sito(stato, a.get('testo'))}, o leggi la pagina intera con pc_browser_leggi. Non dire all'utente che non c'e' niente: non l'hai ancora trovato.")
    mute = (stato.get("ricerche_mute") or {}).get((sito, liscio(" ".join(str(a.get("testo") or "").split()))[:120]))
    if mute is None:
        return ""
    tipi = {v[0] for v in _davanti(stato).values() if liscio(_nudo(str(v[1])))[:80] == casella}
    if casella not in mute and (not tipi or tipi & _CAMPI):   # un'altra casella, in un'altra pagina: li' puo' rispondere
        return ""
    return (f"NON SCRITTO: la ricerca di {sito} per «{str(a.get('testo'))[:60]}» non risponde, l'hai gia' provata. Quello che cerchi si raggiunge dalle voci del sito: apri quella giusta con pc_browser_clicca"
            + _voci_del_sito(stato, a.get("testo")) + ", o leggi la pagina intera con pc_browser_leggi. Non dire all'utente che non c'e' niente: non l'hai ancora trovato.")


def fermo(stato: dict, nome: str, a: dict) -> str:
    """Quello che si risponde a chi sta per scrivere la terza volta la stessa cosa nella stessa casella. "" = si scrive."""
    menu = stato.get("apre_e_chiude") or ("", 0)
    if nome == "pc_browser_clicca" and menu[1] >= VOLTE_MENU and menu[0] == f"{a.get('mano') or 1} {_nome_di(stato, a)}":
        stato["gesto_fermato"] = (nome, 1)
        return (f"NON CLICCATO: «{str(a.get('nome') or '')[:60]}» l'hai gia' aperto e chiuso {menu[1]} volte di fila, e dentro c'e' sempre la stessa cosa: quello che cerchi non e' li'. Fai una cosa diversa adesso: leggi la pagina intera con "
                "pc_browser_leggi, cerca la parola con pc_browser_elementi («cerca»), o vai su un altro sito con pc_browser_apri.")
    if nome == "pc_browser_scrivi" and not a.get("file") and (gira := _gira_intorno(stato, a)):
        stato["gesto_fermato"] = (nome, 0)   # i risultati li ha davanti: la pagina resta quella
        return gira
    if nome == "pc_browser_scrivi" and not a.get("file") and not a.get("serie") and (scrive := " ".join(str(a.get("testo") or "").split())) and "@" not in scrive and _VUOLE_UNA_MAIL.match(casella := _nome_di(stato, a)):
        return (f"NON SCRITTO: «{casella[:60]}» vuole un indirizzo email, e «{scrive[:60]}» non lo e'. Quasi sempre e' l'iscrizione alle novita' del sito, e all'utente non serve. Quello che cerchi sta in un altro punto: "
                "leggi la pagina intera con pc_browser_leggi, o apri la voce giusta con pc_browser_clicca.")
    if nome != "pc_browser_scrivi" or a.get("file"):
        return ""
    if muta := _ricerca_muta(stato, a):
        stato["gesto_fermato"] = (nome, 2)   # l'app l'ha gia' portata fuori di li', e ci torna: il passo dopo lo rifa' l'app
        return muta
    if (visto := (stato.get("scritti_a_vuoto") or {}).get(_chiave(stato, a), (0, "")))[0] < 2:
        return ""
    stato["gesto_fermato"] = (nome, 1)
    return (f"NON SCRITTO: «{str(a.get('testo'))[:60]}» in quella casella c'e' gia', l'hai scritto {visto[0]} volte e la pagina non e' cambiata. Riscriverlo non serve. {visto[1]}"
            "Fai una cosa diversa adesso: premi il pulsante che cerca, scegli la voce dall'elenco, o apri con pc_browser_apri l'indirizzo dei risultati. Non dire all'utente che non c'e' niente: non hai ancora cercato.")


# Venti ricerche di fila in ucicinemas.it, «Milano», «in inglese», «V.O.», e ogni volta cambiava solo l'indirizzo («?q=Milano»): quando l'indirizzo e' nuovo il PC non dice che cosa e' comparso, e anzi scriveva «Milano si vede, come ti
# aspettavi» (era quello nella casella). Si confronta la pagina con quella di prima, e se non c'e' niente di nuovo lo si dice subito (30/12/2026, con un'AI vera).
# Nel dubbio non si dice niente: se l'elenco e' tagliato (su Amazon i risultati stanno oltre le prime 35 voci), se il titolo parla della cosa cercata, se in quel sito una ricerca ha gia' risposto.
VOLTE_MUTE, ASPETTA_I_RISULTATI = 2, (1.2, 1.8)
_SI_VEDE = re.compile(r"\s*«[^«»\n]{1,120}» si vede, come ti aspettavi\.?")
_CHIUDE_LA_RICERCA = re.compile(r"(?:chiudi|close|esci|annulla|cancel|schliessen|cerrar|fermer|fechar)(?: (?:(?:la|the|il|die|el|le|a|o) )?(?:ricerca|search|riquadro|finestra|pannello|suche|busqueda|recherche|busca|pesquisa|overlay|panel))?")
_ELENCO_TAGLIATO, _RIQUADRO = "pc_browser_elementi con «cerca» per trovarli", re.compile(r"\(Davanti c'e' «([^«»\n]{1,120})»")
# «RISULTATI RICERCA», «Hai cercato: Milano», «Risultati per «Milano»»: il titolo, e sotto niente. («Nessun risultato per Milano» e «0 risultati», invece, sono una risposta.)
_SOLO_IL_TITOLO = re.compile(r"(?:i |tutti i |ecco i )?(?:risultati?|results?|search|suche|suchergebnisse|ergebnisse|resultados?|resultats?|ricerca|recherche|busqueda|pesquisa|hai cercato|stai cercando|la tua ricerca|you searched)\b[a-z\s:«»\"'.,-]{0,40}")
_FONDO_PAGINA = re.compile(r"partita iva|\bp\.? ?iva\b|capitale sociale|©|copyright|diritti riservati|rights reserved|codice fiscale|\bc\.f\.|registro (?:delle )?imprese")


def _parla_di(testo: str):
    """La prova se una riga dice tutte le parole cercate."""
    radici = [_radice(p) for p in _parole(testo) if len(p) > 2]
    return lambda riga: bool(radici) and all(r in liscio(riga) for r in radici)


def _novita(prima: dict, adesso: dict, vecchie: str, esito: str, testo: str) -> list[str] | None:
    """Le voci e le righe che prima di cercare non c'erano. None = da qui non si puo' dire. (Le caselle, «Chiudi la ricerca», i cookie e il titolo del riquadro coi risultati non contano.)"""
    davanti = _RIQUADRO.findall(esito[:3000])
    if not adesso or _ELENCO_TAGLIATO in esito and not davanti or (titolo := re.match(r"(?:\([^\n]*\)\n)?[^\n«»]{0,60}«([^\n]{1,200}?)» \(https?:", esito)) and _parla_di(testo)(titolo[1]):
        return None
    nomi = lambda voci: {liscio(_nudo(str(v[1]))) for v in voci.values() if v[0] not in _CAMPI}  # noqa: E731
    nuove, cercata, titoli = [n for n in nomi(adesso) - nomi(prima) if n and not _NON_UNA_VOCE.search(n)], liscio(testo), {liscio(x) for x in davanti}
    for riga in re.findall(r"(?m)^· ([^\n]{3,400})$", esito[:40_000].partition("\nNella pagina si legge")[2]):
        r = liscio(riga.rstrip(" ….")).strip()
        if r and r not in vecchie and r not in titoli and not (cercata and _SOLO_IL_TITOLO.fullmatch(r.replace(cercata, " ").strip())):
            nuove.append(r)
    return nuove


async def _se_e_muta(stato: dict, a: dict, casella: str, testo: str, esito: str, usa) -> str:
    """Ha cercato con la casella del sito e l'indirizzo e' cambiato. Se la pagina e' rimasta quella, lo si dice, si chiude il riquadro della ricerca e quelle parole li' non si riscrivono."""
    (chi, prima), sito, mano = stato.get("elenco_prima") or ((), {}), _dove_cerca(stato, a), a.get("mano") or 1
    if not sito or not prima or chi != stato.get("elenco_davanti") or not parole_pc.di_ricerca(casella) or sito in stato.get("ricerche_vive", ()):
        return esito
    dice, qui = _parla_di(testo), f"{sito}/"
    vecchie = liscio(" ".join(str(x)[:60_000] for x in [x for x in stato.get("letti_pc") or () if qui in str(x)[:900]][-5:]))
    for aspetta in (*ASPETTA_I_RISULTATI, None):
        nuove = _novita(prima, (stato.get("elenchi_pc") or {}).get(chi) or {}, vecchie, esito, testo)
        if nuove or nuove is None:
            if any(dice(x) for x in nuove or ()):
                stato.setdefault("ricerche_vive", set()).add(sito)   # questa ricerca risponde: due volte la stessa cosa da' le stesse voci, e non e' muta
            return esito
        if aspetta is None:
            break
        await asyncio.sleep(aspetta)   # qualche sito li mette un attimo dopo
        riletta = await usa("pc_browser_elementi", {"mano": mano})
        if riletta.startswith("FERMATO"):
            return riletta
        if riletta.startswith(_ANDATA_MALE):
            return esito
        esito = riletta
    pezzi = await usa("pc_browser_leggi", {"mano": mano, "cerca": testo})   # magari c'e', ma lontano da quello che si vede
    if pezzi.startswith("FERMATO"):
        return pezzi
    if not pezzi.startswith(_ANDATA_MALE) and any(dice(r) and liscio(r).strip() not in vecchie and not _FONDO_PAGINA.search(liscio(r)) for r in pezzi[:20_000].split("\n")[1:] if not r.startswith("In tutta la pagina non c'è scritto")):
        return f"{esito}\n\n{pezzi}"
    campo = liscio(_nudo(casella))[:80]
    stato.setdefault("ricerche_mute", {}).setdefault((sito, liscio(testo)[:120]), set()).add(campo)
    mute, chiave = stato.setdefault("mute_nel_sito", {}), (sito, campo)   # «Apri la ricerca» e la casella che si apre sono la stessa ricerca
    mute[sito, _nome_di(stato, a) or campo] = mute[chiave] = [*(mute.get(chiave) or mute.get((sito, _nome_di(stato, a))) or []), testo]
    if _RIQUADRO.search(esito[:3000]) and (x := next((v for v in _voci(esito) if v[1] in ("pulsante", "link") and _CHIUDE_LA_RICERCA.fullmatch(liscio(v[2]).strip(" .!×✕"))), None)):   # il menu del sito sta li' dietro
        chiusa = await usa("pc_browser_clicca", {"mano": mano, "numero": x[0], "nome": x[2], "spiegazione": "Chiudo la ricerca"})
        if chiusa.startswith("FERMATO"):
            return chiusa
        esito = esito if chiusa.startswith(_ANDATA_MALE) else chiusa
    return (f"(Dall'app: la ricerca di {sito} per «{testo[:60]}» non ha risposto: nella pagina c'e' solo quello che c'era gia' prima. Quello che cerchi si raggiunge dalle voci del sito{_voci_del_sito(stato, testo)}: "
            f"apri quella giusta con pc_browser_clicca. All'utente non dire che non c'e' niente: non l'hai ancora trovato.)\n{_SI_VEDE.sub('', esito)}")


# «Caricamento in corso…» e niente da premere: l'AI ha risposto «si apre a vuoto» (Webtic, 28/12/2026). Chi guarda aspetta un attimo.
_CARICA = re.compile(r"(?im)^[·\s]{0,4}(?:caricamento(?: in corso)?|attendere(?: prego)?|attendi(?: un attimo)?|loading|please wait|cargando|chargement(?: en cours)?|wird geladen|a carregar|carregando)[ .…]{0,6}$")
OGNI, VOLTE_ATTESA = 1.5, 4


async def _aspetta(stato: dict, nome: str, a: dict, esito: str, usa) -> str:
    """La pagina com'e' quando ha finito di caricarsi. Una volta per pagina: qualche sito quella scritta la tiene li' per sempre."""
    if nome not in ("pc_browser_apri", "pc_browser_clicca") or not isinstance(esito, str) or esito.startswith(_ANDATA_MALE) or not _CARICA.search(esito):
        return esito
    dove = re.search(r"\((https?://[^)\s]+)\)", esito)
    if not dove or dove[1] in (viste := stato.setdefault("aspettate", set())):
        return esito
    viste.add(dove[1])
    for _ in range(VOLTE_ATTESA):
        await asyncio.sleep(OGNI)
        nuovo = await usa("pc_browser_elementi", {"mano": a.get("mano") or 1})
        if nuovo.startswith("FERMATO"):
            return nuovo
        if nuovo.startswith(_ANDATA_MALE):
            return esito
        if not _CARICA.search(nuovo):
            return nuovo
    return esito


def rileggi(stato: dict, nome: str, a: dict) -> dict | None:
    """Sta per rifare uguale un gesto gia' andato a vuoto, e non cambia niente: la pagina che ha davanti la legge l'app, una volta (Cinelandia, 28/12/2026: sei volte «scrivi milano» in un'icona). None = e' gia' successo."""
    if nome not in ("pc_browser_clicca", "pc_browser_scrivi", "pc_browser_tasti") or "pc_browser_leggi" not in str(stato.get("nomi_attivi") or ""):
        return None
    mano = str(a.get("mano") or 1)
    dove = (mano, str((stato.get("dove_pc") or {}).get(("browser", str(stato.get("pc_id") or ""), mano)) or (stato.get("browser_dove") or {}).get(mano) or ""))
    if dove in (gia := stato.setdefault("riletta_ferma", set())) or len(gia) >= 4:
        return None
    gia.add(dove)
    return {"mano": int(mano) if mano.isdigit() else 1, **({"pc": a["pc"]} if a.get("pc") else {}), "spiegazione": "Leggo la pagina"}


async def dopo(stato: dict, nome: str, a: dict, esito: str, usa) -> str:
    """Com'e' andata, dopo aver scelto la voce e premuto il pulsante se servivano. «usa(nome, argomenti)»: il browser di Jack sul PC."""
    esito = await _aspetta(stato, nome, a, esito, usa)
    _segna_il_menu(stato, nome, a, esito)
    testo = " ".join(str(a.get("testo") or "").split())
    if nome != "pc_browser_scrivi" or a.get("serie") or a.get("file") or not 2 <= len(testo) <= 120 or esito.startswith(_ANDATA_MALE) or a.get("manda_a"):
        return esito
    voci, invio = _voci(esito), bool(a.get("invio"))
    dove = _casella(a, voci)
    casella = voci[dove][2] if dove >= 0 else str(a.get("nome") or "")
    piatta = liscio(casella).strip(" ?:.*")
    if not casella or _NON_QUI.fullmatch(piatta) or parole_pc.MESSAGGIO.search(casella) and not parole_pc.di_ricerca(casella):
        return esito
    mano, posto = a.get("mano") or 1, bool(_UN_POSTO.search(piatta))
    if invio and parole_pc.di_ricerca(casella) and (sito := _dove_cerca(stato, a)) and testo not in (gia := stato.setdefault("cercati", {}).setdefault(sito, [])):
        gia.append(testo)
    dette, tornato = "", ""
    if invio and _cambiata(esito):
        return await _se_e_muta(stato, a, casella, testo, esito, usa)
    # 1. l'elenco che si e' aperto sotto la casella
    voce = _scegli(voci, testo) if posto or not parole_pc.di_ricerca(casella) else None
    if not voce and invio and (lampo := _LAMPO.search(esito[:4000])) and any(_e_quella(x, testo) for x in re.findall(r"«([^«»\n]{1,120})»", lampo[1])):   # c'era, e Invio l'ha chiuso
        rifatto = await usa("pc_browser_scrivi", {"mano": mano, "nome": casella, "testo": testo, "sostituisci": True, "spiegazione": f"Scrivo «{testo[:40]}»"})
        if rifatto.startswith("FERMATO"):
            return rifatto
        if not rifatto.startswith(_ANDATA_MALE):
            esito, voci = rifatto, _voci(rifatto)
            voce, dove = _scegli(voci, testo) or _scegli([v for i, v in enumerate(voci) if i != dove], testo, nuove=False), _casella(a, voci)
    if voce and (posto or _e_quella(voce[1], testo) >= 2):
        altre = [v[2] for v in voci if v[0] != voce[0] and "[nuovo]" in v[3] and v[1] in _SI_SCEGLIE and _e_quella(v[2], testo)][:6]
        scelto = await usa("pc_browser_clicca", {"mano": mano, "numero": voce[0], "nome": voce[1], "spiegazione": f"Scelgo «{voce[1][:40]}»"})
        if scelto.startswith("FERMATO"):
            return scelto
        if not scelto.startswith(_ANDATA_MALE):
            esito, voci = scelto, _voci(scelto)
            dove = _casella(a, voci)
            tornato = f"Sotto «{casella[:50]}» si e' aperto un elenco, e ho scelto io «{voce[1][:80]}»" + (f" (le altre: {', '.join(f'«{x[:50]}»' for x in altre)})" if altre else "") + "."
    # 2. Invio non e' bastato: il pulsante
    if invio and not _cambiata(esito) and (tasto := _il_pulsante(voci, dove)):
        premuto = await usa("pc_browser_clicca", {"mano": mano, "numero": tasto[0], "nome": tasto[1], "spiegazione": f"Premo «{tasto[1][:40]}»"})
        if premuto.startswith("FERMATO"):
            return premuto
        if not premuto.startswith(_ANDATA_MALE):
            esito, tornato = premuto, f"{tornato} Invio li' non faceva partire la ricerca: ho premuto io «{tasto[1][:50]}».".strip()
        else:
            dette = f"Li' accanto c'e' «{tasto[1][:50]}» (il numero {tasto[0]}). "
    if not tornato and not _cambiata(esito):
        visti, chiave = stato.setdefault("scritti_a_vuoto", {}), _chiave(stato, a)
        visti[chiave] = (visti.get(chiave, (0, ""))[0] + 1, dette)
        stato.setdefault("caselle_a_vuoto", {}).setdefault((_dove_cerca(stato, a), liscio(testo)[:120]), set()).add(liscio(_nudo(casella))[:80])
    return f"({tornato})\n{esito}" if tornato else esito
