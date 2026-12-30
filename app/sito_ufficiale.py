"""«Il prezzo lo trovi sul sito»: ci va Jack, col suo browser (30/12/2026).

«A che ora fanno Avengers stasera all'UCI Meridiana di Bologna, e quanto costa?»: gli orari li aveva trovati cercando, e il prezzo «non risulta da nessuna delle pagine che ho letto: lo trovi sul sito o
sull'app UCI». Sul sito c'era scritto, e il browser Jack ce l'ha: in quella richiesta non l'aveva mai aperto. Le ricerche leggono dei pezzi di pagine; in un sito invece si entra, si sceglie la sala e si legge.

Solo in Jack Code e in Auto, dove il browser e' il suo e per guardare un sito non serve chiedere; una volta per richiesta; mai per le cose private. Si apre la pagina principale: nell'indirizzo non c'e'
niente di quello che ha scritto l'utente."""
from __future__ import annotations

import json
import re

from . import basta_cosi, cerco_ancora, cielo, guida_strade, lo_fa_jack, mai_cercato, tappe

_I = re.IGNORECASE
_liscio = lo_fa_jack._liscio

# Le catene di cinema: l'orario e il prezzo di ogni sala stanno li'. Aperti da casa il 30/12/2026.
# «Danno Notorious di Hitchcock all'Odeon», «The Space Between Us»: li' e' il titolo di un film, e il cinema e' un altro (30/12/2026).
_CATENE = ((re.compile(r"\buci\b", _I), "https://ucicinemas.it/"), (re.compile(r"\b(?:the ?|(?:(?:a|da|de|ne)l)?lo )space\b(?! between)", _I), "https://www.thespacecinema.it/"), (re.compile(r"\bcinelandia\b", _I), "https://www.cinelandia.it/"),
           (re.compile(r"\b(?:a|da|ne|de)l (?:cinema |multisala )?notorious\b|\bnotorious cinemas?\b", _I), "https://www.notoriouscinemas.it/"))
_UN_CINEMA = re.compile(r"\b(?:cinemas?|cine|films?|sala|sale|spettacol[oi]|proiezion[ei]|proiett\w{1,6}|multisala|multiplex|bigliett[oi]|tickets?|(?:fanno|danno)(?! vedere\b))\b", _I)
_DI_CICLISMO = re.compile(r"\b(?:cicl(?:ismo|ist[aei]|ocross)|mondial[ei]|(?<!in )bici|mountain ?bike|pist\w|corridor[ei]|world ?tour|gar[ae]|gran ?fondo)\b", _I)   # «i mondiali UCI»; e «Notorious» e' anche dei Duran Duran
_IN_SALA = re.compile(r"\b(?:cinemas?|films?|multisala|multiplex)\b", _I)   # «la finale dei mondiali al cinema UCI Meridiana»
# Da sole non dicono di chi e' un sito: «museiroma.it» puo' essere di chiunque.
_POSTI_E_COSE = ("cinema|cinemas|teatro|museo|musei|galleria|mostra|esposizione|parco|giardino|castello|duomo|chiesa|piscina|palestra|centro|biblioteca|hotel|albergo|agriturismo|ristorante|pizzeria|trattoria|farmacia|ospedale|"
                 "clinica|studio|scuola|liceo|universita|corso|negozio|mercato|banca|treno|volo|traghetto|concerto|spettacolo|film|libro|partita|gara|evento|festival|sagra|fiera|stadio|terme|comune")
_COMUNI = frozenset([*_POSTI_E_COSE.split("|"), *("comunale comunali civico civica nazionale pubblico pubblica centrale storico storica citta provincia regione italia oggi domani stasera sera mattina pomeriggio notte lunedi martedi "
                                                  "mercoledi giovedi venerdi sabato domenica gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre euro persone bambini adulti ingresso biglietto").split()])
# «Il parco di Pompei», «la mostra di Caravaggio»: e' un paese, o una persona, e «caravaggio.it» non e' chi vende il biglietto.
_DI_QUALCOSA = re.compile(rf"\b(?:{_POSTI_E_COSE}) (?:(?:di|a|ad|in|su|del|dello|della|dei|degli|delle|sul|sulla|sui|sugli|sulle) |(?:d|dell|sull)')(\w+)(?: (\w+))?(?: (\w+))?")
_DI_MEZZO = re.compile(r"(?:\s|di|de|del|dell|dello|della|delle|dei|degli|il|lo|la|le|gli|al|alla|ai|da|dal|dalla|in|sul|nel|e|it|italia)*")   # «acquariodigenova.it», «museodelcinema.it», «dafulvio.it»
# «Quanto costa un idraulico» → idraulico.it, «rinnovare il passaporto» → passaporto.it: sono portali di chiunque, e Jack diceva «guardo sul sito ufficiale» (30/12/2026). Un sito e' di qualcuno se ne porta il nome: una parola con la
# maiuscola dentro la frase, o, quando detta tutto minuscolo, quella che viene dopo «agli», «costa», «apre», «la palestra»: «agli uffizi», «quanto costa gardaland». «Un idraulico», «la patente» no.
_DI_TUTTI = frozenset("casa mare montagna natale pasqua capodanno ferragosto epifania carnevale halloween passaporto patente mutuo matrimonio domicilio noleggio lavoro spesa andare entrare fare avere una uno the".split())
_UN_NOME = (rf"\b(?:(?:{_POSTI_E_COSE})(?: d(?:a|al|alla))?|costa(?:no)?|(?:ri)?apr(?:e|ono)|chiud(?:e|ono)|a|ad|agli|per|da) ", r"\b(?:un|uno|una|dei|degli|delle|quant[ie]|qualche|ogni|che|quale|quali|a|an|some|any) ")
# «Le terme di Saturnia», «l'acquario di Genova»: il nome e' tutto insieme, e «termedisaturnia.it» e' il suo. «Hotel a Rimini» e «corso di inglese» no: sono tanti.
_UNICI = re.compile(r"(?<!\bun )(?<!\buno )(?<!\buna )(?<!\bun')\b(acquario|zoo|bioparco|muse[oi]|castello|duomo|teatro|terme|parco|giardin[oi]|stadio|biblioteca|ospedale|universita|festival|grotte|funivia|planetario) ((?:di|del|dello|della|dei|degli|delle) |(?:d|dell)')(\w+)(?: (\w+))?(?: (\w+))?")
# Chi li rivende li mette nel nome: «biglietti-uffizi.com».
_DI_CHI_RIVENDE = re.compile(r"bigliett|ticket|prezz|orari|offert|scont|booking|prenot|tour|guid[ae]|visit", _I)


def _uscito_dalle_ricerche(stato: dict, chiesto: str) -> str:
    """Fra i siti trovati, quello che porta il nome della cosa, e solo quello: «uffizi.it» per gli Uffizi, «comune.lecce.it» per il Comune di Lecce."""
    piatto = guida_strade.piano(chiesto)
    parole, non_basta = sorted({p for p in re.findall(r"[a-z0-9]{3,}", piatto) if not _DI_CHI_RIVENDE.search(p)}, key=len, reverse=True), {p for m in _DI_QUALCOSA.finditer(piatto) for p in m.groups() if p}
    interi = {(m[1] + di + "".join(x or "" for x in m.groups()[2:n])).replace(" ", "") for m in _UNICI.finditer(piatto) for di in ("", re.sub(r"\W", "", m[2])) for n in (3, 4, 5)}
    grandi = {guida_strade.piano(m[1]) for m in re.finditer(r"(?<=[^\W\d_][ '’])([^\W\d_]{3,30})", chiesto) if m[1][0].isupper()}
    for fonte in stato.get("fonti") or ():
        url = str((fonte.get("url") if isinstance(fonte, dict) else fonte) or "")[:300]
        casa = re.sub(r"(?i)^https?://", "", url).split("/")[0].lower()
        piccolo = re.fullmatch(r"(?:www\.)?comune\.([a-z0-9-]{2,60})\.[a-z]{2}\.it", casa)   # «comune.surbo.le.it»: i Comuni piccoli hanno la sigla della provincia
        etichetta, fine, di_tutti = (f"comune{piccolo[1]}", "it", False) if piccolo else guida_strade._spezza(url)
        if di_tutti or fine not in ("it", "gov.it", "edu.it") or _DI_CHI_RIVENDE.search(etichetta):
            continue
        resto, sue = etichetta.replace("-", ""), []
        for p in parole:
            if p in resto:
                resto = resto.replace(p, " ", 1)
                sue.append(p)
        if re.fullmatch(r"[a-z0-9.-]+", casa) and _DI_MEZZO.fullmatch(resto) and (any(p not in _COMUNI and p not in cielo._POSTI and p not in non_basta and _di_qualcuno(p, piatto, grandi) for p in sue) or "comune" in sue and len(sue) > 1 or etichetta.replace("-", "") in interi):
            return f"https://{casa}/"
    return ""


def _di_qualcuno(p: str, piatto: str, grandi: set[str]) -> bool:
    """E' il nome di qualcuno, e non di una cosa che hanno tutti."""
    if p in _DI_TUTTI or re.search(_UN_NOME[1] + re.escape(p) + r"\b", piatto) or f"un'{p}" in piatto:
        return False
    return p in grandi or bool(re.search((r"\b(?:museo|teatro|castello) " if grandi else _UN_NOME[0]) + re.escape(p) + r"\b", piatto))


def quale(stato: dict, risposta: str) -> str:
    """L'indirizzo da cui cominciare. "" = non si sa, e lo sceglie l'AI."""
    chiesto = lo_fa_jack.le_sue_parole(stato)[:700]
    insieme = _liscio(f"{chiesto}\n{risposta[:6000]}")
    if _UN_CINEMA.search(insieme) and (_IN_SALA.search(_liscio(chiesto)) or not _DI_CICLISMO.search(insieme)):
        for detto in (chiesto, risposta[:6000]):
            if url := next((u for r, u in _CATENE if r.search(_liscio(detto))), ""):
                return url
    if s := guida_strade.sito(chiesto):   # «www.netflix.com» si'; «myaccount.google.com» e' il conto di uno, e i prezzi non ci sono
        url = guida_strade.casa_giusta(s[1], chiesto)
        casa = re.sub(r"(?i)^https?://", "", url).split("/")[0]
        if casa.startswith("www.") or casa.count(".") == 1:
            return url
    return _uscito_dalle_ricerche(stato, chiesto)


# «L'ingresso è libero», «domani è chiusa», «si entra sempre», «scade ogni 10 anni», «intero 8,50»: la risposta c'e', senza la cifra o l'ora che si aspettavano le regole. E un preventivo non sta scritto in nessun sito (30/12/2026).
_HA_DETTO = {
    "prezzo": re.compile(r"\b(?:gratis|gratuit[oaie]|ingresso (?:e )?(?:libero|offerto)|(?:entrata|accesso) (?:e )?liber[oa]|non si paga|senza pagare|offert[oaie] d\w+|bigliett\w{1,2} non serv\w+|non serv\w+ (?:il |nessun |alcun )?bigliett\w{1,2}|preventiv[oi]|sopralluog\w{1,2}|free|gratuite?s?)\b|"
                         r"\b(?:costa|costano|intero|ridott[oi]|bigliett[oi]|prezz[oi]|adult[oi])\b[^.\n\d]{0,20}\b\d{1,4}(?:[.,]\d{2})?\b(?! ?(?:%|ann|giorn|or[ae]\b|minut|mes))", _I),
    "orari": re.compile(r"\b(?:(?:e|resta|sara|rimane|rimarra|restera) (?:sempre )?(?:chius|apert)[oaie]|sempre (?:chius|apert)[oaie]|non (?:apre|aprono|chiude|chiudono) (?:mai|domani|oggi|di|il|la|per)|non apr(?:e|ono)\b(?=[.,;]|$)|(?:24|ventiquattro) ?(?:ore|h)?(?: su |/)(?:24|ventiquattro)|si entra sempre|a qualsiasi ora|closed|always open)\b", _I),
    "scadenza": re.compile(r"\b(?:ogni|dopo|dura(?:no)?|vale|valgono|per) (?:\w+ ){0,2}(?:\d{1,3}|un[oa]?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|dodici) (?:ann[oi]|mes[ei]|giorn[oi]|settiman[ae])\b|\b(?:entro|alla|dalla) (?:la )?fine d\w+|\bnon scad\w+", _I),
    "indirizzo": re.compile(r"\b(?:via|viale|piazza|piazzale|corso|largo|vicolo|contrada|localita|strada|borgo|lungomare|frazione|street|road) [^\n]{2,40}?\b\d{1,4}\b|\b(?:via|viale|piazza|corso|contrada|localita) (?-i:[a-z])\w{3,}", _I)}


_VUOLE_IL_SITO = re.compile(r"\b(?:(?:che|quale|quali|qual e (?:il|la)|dammi il|dimmi il|un|which|what) (?:app|applicazione|sito|siti|link|portale|website|site)|qual e l'app|dove (?:trovo|guardo|vedo|leggo|controllo|si (?:trovano|vedono|guardano|leggono)) (?:gli |i )?(?:orari|prezzi|tariffe))\b", _I)
_SOLO_LI = re.compile(r"\bnon (?:(?:lo|li|la|le|si) )?(?:danno|dicono|pubblicano|mettono|scrivono|trovano?|trova) (?:il prezzo |i prezzi |gli orari )?(?:ne )?(?:online|on line|in rete|sul (?:sito|web))\b", _I)


def _che_manca(stato: dict, risposta: str) -> str:
    """Che cosa voleva, e che nella risposta non c'e'. "" = c'e' tutto, o non si sa."""
    if _VUOLE_IL_SITO.search(_liscio(lo_fa_jack.le_sue_parole(stato)[:700])) or _SOLO_LI.search(_liscio(risposta)[:12_000]):   # «che app uso per gli orari dei bus?»: voleva proprio quella
        return ""
    chiesto, piatta = lo_fa_jack.le_sue_parole(stato)[:700], _liscio(risposta)[:12_000]
    for d in cerco_ancora._DATI:
        if d.chiede.search(_liscio(chiesto)) and not d.c_e.search(piatta) and not ((detto := _HA_DETTO.get(d.parola)) and detto.search(piatta)) and cerco_ancora._ne_parla_e_basta(risposta, d):
            return f"L'utente ti ha chiesto anche questo: {d.parola}. Nella risposta non c'e'."
    return "Hai scritto all'utente dove andare a guardare, e quello che voleva non c'e'." if cerco_ancora._solo_dove(chiesto, risposta) else ""


# «La visita dal mio psicologo», «la scuola di mio figlio»: e' roba sua, e un sito ufficiale non si va a indovinare. «Per me e mia moglie», «ci porto i miei figli» no: li' si chiede di un museo.
_PERSONA = r"(?:ragazz[oai]|figli[oae]?|mogli[e]?|marito|genitori|nonn[oaie]|amic[oaihe]{1,2}|fidanzat[oa]|compagn[oa]|sorell[ae]|fratell[oi]|madre|padre|mamma|papa|nipot[ei]|zi[oaei]|cugin[oaei]|suocer[oaei]|famiglia|bambin[oaei]|collegh?[aei])"
_MIO = r"(?:mi[oa]|miei|mie|nostr[oaie])"
# Detta a voce e' tutta una frase: «la mia ragazza vuole andare al museo egizio quanto costa il biglietto», «per il compleanno di mio figlio andiamo a Leolandia». Non e' di loro che chiede (30/12/2026).
_NON_E_DI_LORO = re.compile(rf"\bper (?:(?:il|lo|la|i|le|gli|un|una) |l'|un')?\w+ (?:di|del|della|dei|delle) {_MIO} \w+|\b(?:il|la|i|le|al|alla|ai|alle) {_MIO} {_PERSONA}\b", _I)
_CHIEDE = re.compile(r"\b(?:quant[oaie]|(?:a|per) che ora|che (?:or[ae]|orari\w?|giorn\w|numero|prezz\w)|quando|dammi|dimmi|mi (?:dici|dai|trovi|cerchi)|trovami|how much|what time|when)\b", _I)
_PAROLE_DEL_DATO = re.compile(r"\b(?:quant\w|che|or[ae]|orari\w?|cost\w{1,3}|prezz\w|bigliett\w{1,2}|ingress\w|entrar\w|entrata|apr\w{1,4}|chiu\w{1,4}|iniz\w{1,4}|comincia|quando|il|lo|la|i|le|gli|un|una|a|e|per|di|si|ci|paga\w{0,2}|vien\w|in|tutto|tutti|due|tre|quattro|persone|adult\w|bambin\w|\d{1,2})\b|\W", _I)
_E_DI_LUI = re.compile(r"(?<!\bper )(?<!\bcon )(?<!\be )(?<!\bporto )(?<!\bportare )(?<!\bportiamo )(?<!\baccompagno )\b(?:(?:il|lo|la|dal|dallo|dalla|del|dello|della|al|allo|alla|di|da|i|le|dei|delle|dai|dalle) |l')(?:mi[oa]|miei|mie|nostr[oaie]) \w", _I)


def _di_lui(chiesto: str) -> bool:
    """La cosa di cui chiede il prezzo o l'ora e' sua: «quanto costa la visita dal mio psicologo». Si guarda da dove comincia la domanda; se li' la cosa non c'e' («… quanto costa il biglietto»), tutto quello che ha detto."""
    m = _CHIEDE.search(chiesto)
    if m and _PAROLE_DEL_DATO.sub("", chiesto[m.start():]):
        return bool(_E_DI_LUI.search(chiesto[m.start():]))
    return bool(_E_DI_LUI.search(_NON_E_DI_LORO.sub(" ", chiesto)))


def _e_sua(stato: dict) -> bool:
    tutto = _liscio(lo_fa_jack.le_sue_parole(stato)[:700])
    chiede = _liscio(mai_cercato._la_domanda(lo_fa_jack.le_sue_parole(stato)[:700]))
    return _di_lui(chiede if _PAROLE_DEL_DATO.sub("", chiede) else tutto)   # «quanto costa?», e basta: di che cosa parla sta in quello che ha detto prima (30/12/2026)


def _puo(stato: dict) -> bool:
    attivi = str(stato.get("nomi_attivi") or "")
    return (bool(stato.get("luogo_pc")) and stato.get("modo") in ("auto", "ignora") and "pc_browser_apri" in attivi and "pc_browser_leggi" in attivi
            and not any(stato.get(k) for k in ("mandato_nel_sito", "browser_dove", "vocale", "privata", "detto_no", "schermo_fermato", "con_allegati", "con_foto")) and not tappe.attive(stato))


def manca(stato: dict, risposta) -> str:
    """La nota per chi, dopo aver cercato, lascia all'utente una cosa che sta scritta in un sito. "" = va bene cosi'."""
    if not isinstance(risposta, str) or not risposta.strip() or not _puo(stato) or not cerco_ancora._solo_web(stato) or not lo_fa_jack._cerca_e_basta(stato) or basta_cosi.roba_sua(stato) or basta_cosi.della_ditta(stato):
        return ""
    if not (perche := _che_manca(stato, risposta)) or _e_sua(stato) or not mai_cercato.dal_web(stato):   # «dal web»: li' in Auto per il suo browser non si chiede (ai_router._nel_suo_browser)
        return ""
    stato["mandato_nel_sito"] = stato["sul_pc"] = True   # da qui e' un lavoro nel browser, e valgono i controlli di chi ci lavora: fino in fondo
    url = quale(stato, risposta)
    if url:
        a = {"url": url, "mano": 1, "spiegazione": "Guardo sul sito ufficiale"}
        stato["da_guardare"] = ("pc_browser_apri", a)
        stato["resta_ancora"] = f"{perche} {_FINO_IN_FONDO}"
        apri = f"Comincia da qui: pc_browser_apri {json.dumps(a, ensure_ascii=False)}."
    else:
        apri = "Apri adesso con pc_browser_apri il sito ufficiale di quello che ha chiesto (se sono piu' d'uno, uno dopo l'altro, al massimo tre)."
    return f"(Controllo automatico di Jack, non dell'utente) {perche} Le ricerche non bastano, ma in un sito si entra: hai il browser di Jack, e per questa richiesta non l'hai ancora usato. {apri} {_FINO_IN_FONDO}"


_FINO_IN_FONDO = ("Va' fino alla pagina giusta (le sezioni, la ricerca del sito, la data, la sala o il prodotto che ha detto l'utente) e leggi li'. Poi rispondi per intero: quello che avevi gia' trovato e quello che hai letto adesso. "
                  "Non comprare, non prenotare e non accedere a niente. Se il sito non lo dice o non ti fa entrare, dillo in una riga: non mandare l'utente a guardare lui.")
