"""Prima di «Salva»: quello che ha detto l'utente e' finito tutto nella finestra? (24/12/2026)

Provando Jack con un'AI vera: «inserisci Mario Verdolini, Via del Lago 12, Sabaudia, telefono…». Ha riempito sette campi giusti, ha saltato «Città» e ha premuto «Salva»: il programma
l'ha accettato, e il cliente e' rimasto senza citta'. Il campo vuoto si vede, e la parola che manca pure: lo guarda il codice, prima che il pulsante parta.
- un campo ancora vuoto, e un dato detto dall'utente (un nome, un numero, una mail) che non e' stato scritto da nessuna parte;
- un campo ancora vuoto di cui l'utente ha parlato («nelle note scrivi…»);
- una data detta e mai scritta, con un campo che ha ancora la sua («cliente dal 3 novembre», e nella scheda e' rimasto oggi);
- un menu a tendina rimasto su un'altra voce: «ritiro nella sede di Latina», nel modulo c'era gia' «Sabaudia», e il libro andava li' (all'utente poi diceva «a Latina»);
- una casella da spuntare, o una scelta, di cui ha parlato («è un'azienda», «iscrivilo alla newsletter»);
- un numero di telefono nel campo «Nome», e in «Telefono» ancora quello di prima (25/12/2026: una rubrica salvata cosi', e detto fatto);
- «tre notti, non due», e in «Notti» c'e' ancora 2 (25/12/2026: finiva nelle note, e la prenotazione restava di due);
- «Mostra l'ordine» col codice scritto e «Cognome» vuoto, quando «a nome Grassi» l'aveva detto (25/12/2026: «non troviamo questo ordine», e venti gesti a vuoto).
Quando una scheda si apre, queste cose si dicono subito: cosi' si sa dove mettere le mani, invece di scoprirlo al momento di salvare.

Ferma una volta sola: se lo si ripreme parte, perche' puo' aver ragione lei. Solo regole, niente AI. Sta sul server: vale per ogni computer e per ogni programma."""
from __future__ import annotations

import json
import re

from . import elenco_visto, fine_lavoro, ora_giusta, pc_pagina, quando_detto, quanto_in_tutto, quello_che_ha_gia, scambi
from . import spunte as le_spunte

PRIMA = "NON PREMUTO: prima controlla."   # ragionamento.Quaderno: la seconda volta lo stesso gesto e' quello giusto
_PREME = ("pc_browser_clicca", "pc_clicca_elemento")
_SCRIVE = ("pc_browser_scrivi", "pc_scrivi_testo")
_CAMPI = ("campo di testo", "area di testo", "menu a tendina")
_NON_UN_MODULO = re.compile(r"(?i)\b(?:carrello|cart|basket|carrito|panier|warenkorb|preferiti|wishlist|come|as|con nome|tutto|all)\b")
_DI_SERVIZIO = re.compile(r"(?i)\b(?:cerca|ricerca|trova|filtr\w*|search|find|filter|busca\w*|such\w*|recherch\w*|procura\w*|address and|barra degli|url|captcha|password|coupon|sconto|promo\w*)\b")
_DEI_FILE = re.compile(r"(?i)^(?:nome (?:del )?file|file name|salva come|save as|dateiname|nombre de archivo|nom du fichier)\b")
_COLLEGA = frozenset("di del dello della dei degli delle dell da dal de la le el van von den der d al y du des do dos san".split())
_NON_UN_DATO = frozenset("pdf pc windows mac macos linux word excel paint wifi internet google chrome edge firefox whatsapp email mail sms iva ok jack documenti documents dokumente desktop scrivania download downloads scaricati immagini pictures bilder".split())
# parole che stanno nel nome di tanti campi e non dicono di quale si parla
_GENERICHE = frozenset("campo testo inserisci scrivi della dello delle degli tuoi tuo tua vostro your the enter type numero dati altro altra qui questo questa cliente "
                       "voglio vorrei ricevere desidero accetto acconsento autorizzo essere avere fare want would like receive agree".split())   # «Voglio ricevere le offerte» non l'ha chiesta chi scrive «lo voglio per sei mesi» (26/12/2026)
# voci di un menu che sono anche parole di tutte le frasi
_NON_UNA_SCELTA = frozenset("si no non altro altra altri altre tutti tutte tutto nessuno nessuna niente scegli seleziona uno una select choose other none all any yes und oder".split())
_DELLA_PAGINA = re.compile(r"(?i)\b(?:ordina\w*|ordine per|sort\w*|mostra\w*|per pagina|per page|lingua|language|sprache|langue|idioma|valuta|currency|tema|theme|zoom|vista|view)\b")
_LETTERE = {p: n for n, tutte in enumerate((
    "due two zwei deux dos dois duas", "tre three drei trois tres", "quattro four vier quatre cuatro quatro", "cinque five funf cinq cinco", "sei six sechs seis", "sette seven sieben sept siete sete",
    "otto eight acht huit ocho oito", "nove nine neun neuf nueve", "dieci ten zehn dix diez dez", "undici eleven elf onze once", "dodici twelve zwolf douze doce doze", "tredici thirteen dreizehn treize trece treze",
    "quattordici fourteen vierzehn quatorze catorce", "quindici fifteen funfzehn quinze quince", "sedici sixteen sechzehn seize", "diciassette seventeen", "diciotto eighteen", "diciannove nineteen", "venti twenty zwanzig vingt veinte vinte"), 2)
    for p in tutte.split()}
_NUMERO = r"(?:\d{1,3}|" + "|".join(sorted(_LETTERE, key=len, reverse=True)) + ")"
# «Tre notti, non due, e le serve la culla»: quel «non» e' di «due», e la culla la vuole (25/12/2026: il controllo stava zitto). Dopo «, e», «ma» la frase riparte.
_RIPARTE = r",\s*(?:e|ed|et|y|and|und|pero|invece|anzi|mais|mas|sino|sondern)\b(?!\s+(?:nemmeno|neanche|neppure|nor|ni|non|not)\b)|\b(?:ma|but|aber)\b"
_NEGATO = (rf"\b(?:non|senza|niente|nessun[ao]?|nemmeno|neanche|neppure|no|not|nor|without|don't|sin|sans|pas|kein\w{{0,3}}|ohne|nicht|weder|sem|nao)\b(?!\s+(?:in\s+)?{_NUMERO}\s*[,:;)])"
           rf"(?:(?!{_RIPARTE})[^.;\n]){{0,24}}")


def _piano(testo) -> str:
    return pc_pagina.piano(testo).replace("’", "'")


def dati(chiesto) -> list[str]:
    """I dati che ha detto l'utente: nomi propri, numeri, codici, indirizzi di posta. Non le parole della richiesta, ne' le date e i numeri piccoli (che si scrivono in tanti modi)."""
    fuori, comincia = [], True
    chiesto = _DATA_DETTA.sub(lambda m: "," if _giorni(m[0]) else m[0], str(chiesto or "")[:4000])   # le date si guardano a parte
    for pezzo in re.split(r"([,;()«»\"\n]|[.:!?](?=\s|$))", chiesto):
        if re.fullmatch(r"[,;()«»\"\n]|[.:!?]", pezzo or ","):
            comincia = pezzo in (".", "!", "?", "\n") or comincia and not pezzo
            continue
        parole, fila = pezzo.split(), []
        nude = [re.sub(r"^(?:l|d|un|dell|all|dall|nell|sull|c|s)['’](?=\w)", "", p.strip("'’`.-–—_/\\*")) for p in parole]   # «l'Hotel», ma non «D'Amico»
        buone = [bool(n) and (n[0].isupper() or any(c.isdigit() for c in n) or "@" in n) for n in nude]
        if comincia and buone and not any(c.isdigit() or c == "@" for c in nude[0]):
            buone[0] = False   # «Apri», «Nel», «Prenota»: la maiuscola e' dell'inizio della frase
        for i, n in enumerate([*nude, ""]):
            if i < len(buone) and buone[i]:
                fila.append(n)
            elif fila and n.lower() in _COLLEGA and i + 1 < len(buone) and buone[i + 1]:
                fila.append(n)
            elif fila:
                fuori.append(" ".join(fila))
                fila = []
        comincia = False
    return [d for d in dict.fromkeys(fuori) if not (d.lower() in _NON_UN_DATO or re.fullmatch(r"[\d\s]{1,2}|(?:19|20)\d\d", d))]


_DATA_DETTA, _giorni = quando_detto.DATA_DETTA, quando_detto.giorni_di
_UNA_DATA = re.compile(r"\s*(?:\d{1,2}[/. -]\d{1,2}[/. -]\d{2,4}|\d{4}[/. -]\d{1,2}[/. -]\d{1,2})\s*(?:\d{1,2}[:.]\d{2}(?:[:.]\d{2})?)?\s*")


def _date(chiesto) -> list[str]:
    """Le date dette dall'utente: «3 novembre 2026», «9 gennaio», «12/05/2027». «4 persone» non lo e'."""
    return [d for d in dict.fromkeys(m[0] for m in _DATA_DETTA.finditer(quello_che_ha_gia.senza_quelle_di_prima(str(chiesto or "")[:4000]))) if _giorni(d)]


_PERIODO = re.compile(r"(?i)\b(?:dal|dall['’]|from|vom|du|del|desde|de)\s?(?:[^\W\d_]{3,10}\s)?\d{1,2}(?:\s[^\W\d_]{3,10})?(?:\s\d{4})?\s(?:al|all['’]|to|until|bis(?: zum)?|au|hasta|at[eé]|a)\s?(?:[^\W\d_]{3,10}\s)?\d{1,2}(?:\s(?:de\s)?[^\W\d_]{3,10})?(?:\s\d{4})?")
_DUE_GIORNI = re.compile(r"(?i)^\W*(?:dal|al|dall['’]|all['’]|arrivo|partenza|inizio|fine|check.?in|check.?out|from|to|start|end|von|bis|du|au|desde|hasta|llegada|salida|entrada)\b")


def _senza_periodi(chiesto: str, elenco: dict) -> str:
    """«Le guide dal 18 al 23 gennaio» dice di che foglio parla; in un modulo con un giorno solo quel 23 non ci va (26/12/2026). Con «Arrivo» e «Partenza» si'."""
    giorni = sum(1 for v in elenco.values() if v[0] in (*_CAMPI, "menu a tendina") and (_CAMPO_GIORNO.search(v[1]) or _DUE_GIORNI.search(v[1]) or _UNA_DATA.fullmatch(v[2] or "")))
    return _PERIODO.sub(" ", chiesto) if giorni == 1 else chiesto


_CAMPO_ORA = re.compile(r"(?i)\b(?:ora|ore|orari[oa]|quando|inizio|arrivo|ritiro|note|nota|messaggio|richiest[ae]|comunicazioni|time|hour|notes?|message|comments?|uhrzeit|zeit|anmerkung\w*|nachricht|heure|horaire|remarques?|hora|horario|notas|mensaje|mensagem|observa\w+)\b")
# Di chi e' quell'ora: «passo alle 16», «un tavolo per le 20:30» e' la sua; «alle 5 esco», «chiudono alle 20», «ricordamelo domani alle 9» no.
_VENGO = re.compile(r"\b(?:pass(?:o|iamo|a|ano|erei|eremo|ero|are)|veng(?:o|ono)|ven(?:iamo|ire)|viene|arriv\w{1,5}|ritir\w{1,5}|vado|andiamo|sar(?:o|emo)|ci vediamo|ci troviamo|prend(?:o|iamo)|prenot\w*|riserv\w*|fiss(?:a|ami|are|iamo|ato)|appuntament\w*|consegn\w*|tavol[oi]|cena|pranzo|visita|"
                    r"per le|per l una|come|coming|arriv\w+|pick(?:ing)? up|book\w*|reserv\w*|table|appointment|komme|kommen|abhol\w*|reservier\w*|termin|passe|viens|arrive|reserve\w*|vengo|paso|llego|recojo|chego|venho)\b")
_NON_SUA = re.compile(r"\b(?:esc[oe]|usciamo|chiu[ds]\w*|apr(?:e|ono|ite|iamo)|apert\w*|ricord\w*|sbrig\w*|riunion\w*|part(?:o|iamo|e|ono)|avvis\w*|chiam\w*|telefon\w*|svegl\w*|timer|promemoria|devo|dobbiamo|ho|abbiamo|hanno|inizi\w*|cominci\w*|finisc\w*|finiam\w*|lavoro|dorm\w*|treno|aereo|entro|"
                      r"close[sd]?|opens?|remind\w*|meeting|leave|leaving|call|have|schliess\w*|offnet|erinner\w*|ferm\w*|ouvr\w*|rappel\w*|cierr\w*|abr\w*|recuerd\w*)\b")
_CORREGGE = re.compile(r"\b(?:anzi|no|scusa\w*|pardon|cioe|volevo dire|mi sbaglio|meglio|facciamo|sorry|actually|rather|nein|perdon|desculp\w*)\b")
_PARTE_DEL_GIORNO = re.compile(r"\b(?:mattin|pomerigg|sera\b|serale|pranzo|cena|morning|afternoon|evening|vormittag|nachmittag|abend|matin|soir|apres midi|manana|tarde|noche|manha|noite)")
_FASCIA = re.compile(r"(?<!\d)([01]?\d|2[0-4])(?:[:.]([0-5]\d))?\s?(?:[-–—/]|alle|a|to|bis|till?|e|as)\s?(?:le\s)?([01]?\d|2[0-4])(?:[:.]([0-5]\d))?(?!\d)")


_DAVANTI_ALL_ORA = (r"(?:(?:verso|intorno|attorno|circa|dopo|prima|entro|per|around|about|after|before|by|gegen|nach|vor|vers|apres|avant|hacia|despues|antes)\s{1,3})?(?:a\s{1,3}|del\s{1,3})?"
                    r"(?:alle\s{1,3}|all['’]|le\s{1,3}|ore\s{1,3}|at\s{1,3}|um\s{1,3}|las\s{1,3}|as\s{1,3})?")


def _sue_ore(chiesto: str) -> dict[tuple[int, int], str]:
    """Le ore a cui viene, o per cui prenota: {(ora su dodici, minuti): com'e' scritta}. «Alle 4, anzi alle 5»: le 5."""
    dette: dict = {}
    for frase in re.split(r"[.!?;\n]+(?=\s|$)|,(?=\s)|\(|\)", chiesto[:4000]):
        ore, parole = ora_giusta.ore_dette(frase), " ".join(re.findall(r"\w+", _piano(frase)))
        if not ore or _NON_SUA.search(parole):
            continue
        corregge = bool(dette) and bool(_CORREGGE.search(parole))
        if not (corregge or _VENGO.search(parole) or len(parole.split()) <= 5):
            continue
        if corregge:
            dette = {}
        prima = _piano(frase)
        for k, come in ore.items():
            m = re.search(rf"\b({_DAVANTI_ALL_ORA})?" + re.escape(_piano(come)) + r"(?!\w)", prima)
            dette[k] = f"{m[1] if m and m[1] else 'alle '}{come}"   # «passo alle sei» arriva qui come «6»
    return dette


def _ore_rimaste(elenco: dict, vuoti: list, messi: list, chiesto: str) -> list[str]:
    """«Vengo alle 16», e il campo delle note o dell'orario e' vuoto: l'ora non c'e' scritta da nessuna parte, e il negozio non lo sa (25/12/2026)."""
    if not any(_CAMPO_ORA.search(n) for n in vuoti) or not (dette := _sue_ore(chiesto)):
        return []
    scelte = [v[1] for v in elenco.values() if v[0] in ("scelta", "casella") and v[2] in ("scelta", "spuntata")]
    if any(_PARTE_DEL_GIORNO.search(_piano(x)) and not _FASCIA.search(x) for x in (*scelte, *(v[2] for v in elenco.values() if v[0] == "menu a tendina"))):   # «Pomeriggio»: piu' di cosi' il modulo non vuole sapere
        return []
    c_e, fasce = set(), []
    for x in map(str, (*messi, *scelte)):
        c_e |= set(quando_detto.ore(x, True)) | set(ora_giusta.ore_dette(x))
        fasce += [(int(m[1]) * 60 + int(m[2] or 0), int(m[3]) * 60 + int(m[4] or 0)) for m in _FASCIA.finditer(x)]   # «Pomeriggio (15-18)»
    c_e |= {(int(v[2]) % 12, 0) for v in elenco.values() if v[0] in (*_CAMPI, "menu a tendina") and _CAMPO_ORA.search(v[1]) and re.fullmatch(r"\s*(?:[01]?\d|2[0-4])\s*", v[2])}   # «Ora»: 16
    if any(k in c_e or any(a <= x <= b for a, b in fasce for x in (k[0] * 60 + k[1], (k[0] + 12) * 60 + k[1])) for k in dette):
        return []
    return list(dette.values())[:2]


def _scritto(dato: str, parole: set, cifre: str) -> bool:
    """Quel dato c'e' gia'? Basta meta' delle sue parole: «Viale» si abbrevia, e nome e cognome stanno in due campi."""
    pezzi = [p in parole for p in re.findall(r"[a-z]{3,}", _piano(dato))]
    if numero := "".join(re.findall(r"\d+", dato)):
        pezzi.append(numero in cifre)
    return not pezzi or sum(pezzi) * 2 >= len(pezzi)


def _c_e(dato: str, scritte: set, titoli: set, cifre: str) -> bool:
    """Scritto da lui (basta meta' delle parole), o detto tutto intero dal titolo. «Giulia Verdolini» non e' scritta perche' il sito si chiama «Corsi Verdolini» (25/12/2026)."""
    parole = set(re.findall(r"[a-z]{3,}", _piano(dato)))
    return _scritto(dato, scritte, cifre) or bool(parole) and parole <= scritte | titoli and _scritto(dato, scritte | titoli, cifre)


def _ora_uguale(testo: str) -> str:
    return re.sub(r"(?<![\d.,])(\d{1,2})\.(?=\d\d(?![\d.,]))", r"\1:", testo)   # «20.30» e' «20:30»


def _ha_detto(voce: str, chiesto: str) -> bool:
    """L'utente ha detto proprio questa voce del menu? «Latina», «3 mesi», «20:30»; di «Contanti (alla consegna)» basta «contanti». «chiesto»: senza le date, gia' piano."""
    intera = _ora_uguale(_piano(voce)).strip(" .:-")
    for s in dict.fromkeys((intera, re.split(r"\s+[-–—(]|:\s", intera)[0].strip(" .:-"))):
        if s and s not in _NON_UNA_SCELTA and (len(s) > 2 or s.isdigit()) and re.search(rf"(?<![\w:.,/-]){re.escape(s)}(?!\w|[:.,/-]\d)", chiesto):
            return True
    return False


def _ne_ha_parlato(nome: str, chiesto: str) -> bool:
    """L'utente ha nominato questo campo o questa casella, e non per dire di no?"""
    for p in re.findall(r"[a-z]{4,}", _piano(nome)):
        if p in _GENERICHE:
            continue
        radice = re.escape(p if len(p) < 6 else p[:-1])
        if re.search(rf"(?<!\w){radice}", chiesto) and not re.search(rf"{_NEGATO}(?<!\w){radice}", chiesto):
            return True
    return False


_NO_DOPO = r"\w*(?:[^.,;:!?\n]{0,12}|\s*[:,]\s*)\b(?:no|non|niente|nessun[oa]?|neanche|nemmeno|not|nope|nicht|keine?n?|pas|n[ãa]o)\b(?!\s+(?:dimentic|scord|forget|vergess|oubli|olvid|esque))"


# «Quelli urgenti segnali come urgenti»: vale per qualcuno, e di questo non si sa. L'app la dava da spuntare anche per le camicie che urgenti non erano (26/12/2026).
_SOLO_ALCUNI = (r"\b(?:quell[ei]|quei|chi|quand\w+|dove|se|those|the(?= \w+ ones\b)|ones|only|who|which|if|when|where|wenn|falls|wer|diejenigen|ceux|celles|lorsqu\w+|quien\w*|los que|las que|cuando|donde|quem|os que|as que)"
                r"(?: (?:che|sono|e'|e|ha|hanno|era|erano|risulta\w*|that|are|is|has|have|sind|ist|qui|sont|est|son|es|estan|sao))*")


_SEGNA = re.compile(r"\b(?:segn|spunt|mett|marc|mark|tick|flag|set\b|put\b|markier|coch|marqu|assinal)\w*")


def _la_vuole(nome: str, detto: str) -> bool:
    """Di questa casella ha parlato, e non per dire di no: ne' «niente offerte», ne' «le offerte non le vuole»."""
    if not _ne_ha_parlato(nome, detto):
        return False
    parole = [p for p in re.findall(r"[a-z]{4,}", _piano(nome)) if p not in _GENERICHE]
    if any(_SEGNA.search(detto[max(0, m.start() - 40):m.end() + 40]) for p in parole for m in re.finditer(rf"{_SOLO_ALCUNI} {re.escape(p if len(p) < 6 else p[:-1])}\w{{0,2}}\b", detto)):
        return False
    return any(re.search(rf"(?<!\w){re.escape(p if len(p) < 6 else p[:-1])}(?!{_NO_DOPO})", detto) for p in re.findall(r"[a-z]{4,}", _piano(nome)) if p not in _GENERICHE)


_PARTI = (("mattin|morning|vormittag|morgen|matin|manana|manha", 0, 13), ("pomerigg|afternoon|nachmittag|apres-midi|tarde", 12, 19), ("\\bsera|serale|serali|evening|abend|\\bsoir|noche|noite", 17, 25))


def _all_ora_giusta(nome: str, detto: str) -> bool:
    """«Martedì mattina»: «Martedì 10:00» va bene, «Martedì 20:30» no. Senza un'ora, o se l'utente non ha detto quale parte del giorno, va bene."""
    ora, parti = re.search(r"(?<!\d)(\d{1,2})[:.]\d\d(?!\d)", nome), [(da, a) for come, da, a in _PARTI if re.search(come, detto)]
    return not ora or not parti or any(da <= int(ora[1]) < a for da, a in parti)


_DOVE_STA = re.compile(r"(?i)\s+(?:in|nel|nell[oae']|sul|sull[oae']|on|at|im|am|en|dans|sur|no|na|em)\b")


def _la_cosa(nome: str, elenco: dict) -> str:
    """Di che cosa parla davvero una casella: «Culla in camera» parla della culla, e «la camera, mettili nella sei» non la chiede (25/12/2026: una culla che nessuno voleva). Le parole che sono il
    nome di un altro campo della stessa finestra non contano."""
    capo = _DOVE_STA.split(nome, maxsplit=1)[0]
    capo = capo if any(p not in _GENERICHE for p in re.findall(r"[a-z]{4,}", _piano(capo))) else nome
    altri = {_piano(v[1]) for v in elenco.values() if v[0] in _CAMPI}
    suo = " ".join(p for p in capo.split() if _piano(p) not in altri)
    return suo if re.search(r"[a-z]{4,}", _piano(suo)) else capo


def _proprio_questa(nome: str, elenco: dict, detto: str) -> bool:
    """«Aggiungi la stufa a pellet» non parla di «Stufa a legna», che ha una parola in comune (26/12/2026: gliela dava da spuntare, gia' pronta). Conta quello che la distingue dalle altre caselle; se non ha
    niente di suo, ci vogliono tutte le sue parole."""
    pezzi = lambda n: {p if len(p) < 6 else p[:-1] for p in re.findall(r"[a-z]{4,}", _piano(n)) if p not in _GENERICHE}  # noqa: E731
    sue, altre = pezzi(nome), set().union(*(pezzi(v[1]) for v in elenco.values() if v[0] in ("casella", "scelta") and v[1] and _piano(v[1]) != _piano(nome)), set())
    if not sue & altre:
        return True
    c_e = lambda r: re.search(rf"(?<!\w){re.escape(r)}", detto) is not None  # noqa: E731
    return any(map(c_e, sue - altre)) if sue - altre else all(map(c_e, sue))


def _da_spuntare(elenco: dict, toccati: set, detto: str) -> list[str]:
    """Le caselle e le scelte di cui ha parlato e che non sono spuntate. In un gruppo se ne sceglie una sola: se quella presa va bene, le altre non mancano."""
    fuori, (voluti, via) = [], _scambi(elenco, detto)
    for n, v in elenco.items():
        if v[0] == "scelta" and v[1] in voluti and v[2].startswith("non ") and _all_ora_giusta(v[1], detto):   # «arriva giovedì, falla arrivare sabato»: ha nominato tutti e due, ma ne vuole uno
            if not any(g[1] in voluti for g in _il_gruppo(elenco, n)):
                fuori.append(v[1])
            continue
        if v[0] == "casella" and v[1] in voluti and v[2].startswith("non "):   # «al posto dei finocchi le arance»: anche se l'ha gia' toccata, adesso non c'e'
            fuori.append(v[1])
            continue
        if v[0] not in ("casella", "scelta") or not v[2].startswith("non ") or _piano(v[1]) in toccati or not _all_ora_giusta(v[1], detto) or v[1] in via or le_spunte.pubblicita_non_chiesta(v[1], detto):
            continue
        if not (le_spunte.la_vuole(v[1], detto) if le_spunte.di_che(v[1]) else _proprio_questa(v[1], elenco, detto) and _la_vuole(_la_cosa(v[1], elenco) if v[0] == "casella" else v[1], detto)):   # «Senza latte»: del latte dice di no, quindi si'
            continue
        if not any(g[2] == "scelta" and g[1] not in via and _ne_ha_parlato(g[1], detto) and _all_ora_giusta(g[1], detto) for g in _il_gruppo(elenco, n)):
            fuori.append(v[1])
    return fuori


def _il_gruppo(elenco: dict, n: int) -> list[tuple]:
    """Le altre scelte accanto a questa: se ne prende una sola."""
    gruppo = []
    for passo in (-1, 1) if elenco[n][0] == "scelta" else ():
        k = n + passo
        while elenco.get(k, ("",))[0] == "scelta":
            gruppo.append(elenco[k])
            k += passo
    return gruppo


def _scambi(elenco: dict, detto: str) -> tuple[list[str], list[str]]:
    return scambi.ruoli(detto, [v[1] for v in elenco.values() if v[0] in ("casella", "scelta")])


def _da_togliere(elenco: dict, toccati: set, detto: str) -> list[str]:
    """Le caselle ancora spuntate di quello che l'utente non vuole (piu')."""
    via = _scambi(elenco, detto)[1]   # «al posto dei finocchi le arance»
    return [v[1] for v in elenco.values() if v[0] == "casella" and v[2].startswith("spuntat") and (v[1] in via or _piano(v[1]) not in toccati and le_spunte.non_la_vuole(v[1], detto))]


def _nominata(nome: str, detto: str) -> bool:
    """Una sua parola c'e' in quello che ha detto l'utente, per dire di si' o di no. «Senza uova»: le uova."""
    parole = [p for p in re.findall(r"[a-z]{4,}", _piano(le_spunte.di_che(nome) or nome)) if p not in _GENERICHE]
    return any(re.search(rf"(?<!\w){re.escape(p if len(p) < 4 else p[:-1])}", detto) for p in parole)


def _caselle_da_sistemare(stato: dict, nome: str, a: dict, elenco: dict, toccati: set, detto: str) -> tuple[list[str], list[str], list[str]]:
    """(da spuntare, da togliere, cambiate senza che l'utente ne abbia parlato)."""
    nominate = {n for quali in _scambi(elenco, detto) for n in quali} | {v[1] for v in elenco.values() if v[0] == "casella" and _nominata(v[1], detto)}
    return _da_spuntare(elenco, toccati, detto), _da_togliere(elenco, toccati, detto), le_spunte.cambiate(stato, elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a), elenco, detto, nominate)


_CAMPO_TELEFONO = re.compile(r"(?i)\b(?:telefon\w*|cellular\w*|cell|tel|phone|mobile|handy|m[óo]vil|celular|portable|recapito|whatsapp)\b")
_CAMPO_MAIL = re.compile(r"(?i)\be-?mail\b|\bposta elettronica\b|\bcorreo\b|\bcourriel\b")
_CAMPO_NOME = re.compile(r"(?i)^\W*(?:nome|cognome|nome e cognome|nominativo|intestatario|(?:first |last |full )?name|surname|vorname|nachname|nombre|apellidos?|nom|pr[ée]nom|sobrenome|citt[aà]|city|stadt|ville|ciudad|cidade)\W*$")


_UN_ALTRO_NUMERO = re.compile(r"(?i)\b(?:ordin\w*|pratic\w*|codic\w*|fattur\w*|polizz\w*|contratt\w*|tesser\w*|matricol\w*|bollett\w*|client\w*|protocoll\w*|cont[oi]|articol\w*|serial\w*|imei|p\.? ?iva|partita iva|riferiment\w*|"
                              r"pacc\w*|spedizion\w*|prenotazion\w*|ricevut\w*|scontrin\w*|bolla|biglietto|order|invoice|policy|code|account|reference|tracking|booking|ticket|bestell\w*|rechnung\w*|kunden\w*|commande|facture|pedido|factura|"
                              r"encomenda|fatura)\b[^,;.!?\n]{0,24}$")


def _detto_come_telefono(dato: str, chiesto: str) -> bool:
    """«Il reso dell'ordine 12345678»: quello non e' il suo telefono, e nel campo «Telefono» ce n'era gia' uno giusto (25/12/2026)."""
    k = chiesto.find(dato)
    prima, cifre = chiesto[max(0, k - 50):k], re.sub(r"\D", "", dato)
    if _CAMPO_TELEFONO.search(prima[-30:]):
        return True
    return not _UN_ALTRO_NUMERO.search(prima) and (dato.strip().startswith("+") or 9 <= len(cifre) <= 11 and cifre[0] in "03" or bool(re.search(r"(?i)\b(?:numer\w*|chiam\w*|richiam\w*|number|call|nummer|num[ée]ro|n[úu]mero)\b[^,;.!?\n]{0,20}$", prima)))


def _un_telefono(t: str) -> str:
    """Le cifre, se e' un numero di telefono. "" = e' un'altra cosa."""
    cifre = re.sub(r"\D", "", str(t))
    return cifre if 6 <= len(cifre) <= 15 and re.fullmatch(r"[\s+()\d./-]+", str(t).strip()) and not _UNA_DATA.fullmatch(str(t)) else ""


def _fuori_posto(elenco: dict, chiesto: str) -> list[str]:
    """Un telefono dove va un nome; il telefono o la mail di prima, e l'utente ne ha detti altri. In un programma che si legge a vista il cursore puo' sembrare una cifra in piu'."""
    fuori = [f"In «{v[1][:40]}» c'e' scritto «{v[2][:40]}», che e' un numero di telefono: rimettici quello che c'era." for v in elenco.values() if v[0] in _CAMPI and _CAMPO_NOME.match(v[1]) and _un_telefono(v[2])]
    for quale, cosa in ((_CAMPO_TELEFONO, _un_telefono), (_CAMPO_MAIL, lambda t: t.strip().lower() if re.fullmatch(r"[^\s@]+@[^\s@]+\.\w+", str(t).strip()[:120]) else "")):
        detti = [d for d in dati(chiesto) if cosa(d) and (cosa is not _un_telefono or _detto_come_telefono(d, chiesto))]
        campi = [v for v in elenco.values() if v[0] in _CAMPI and quale.search(v[1])]
        if len(detti) == 1 and len(campi) == 1 and (c_e := cosa(campi[0][2])) and not c_e[:len(cosa(detti[0]))].endswith(cosa(detti[0])) and not c_e.endswith(cosa(detti[0])) and not cosa(detti[0]).endswith(c_e):
            fuori.append(f"In «{campi[0][1][:40]}» c'e' ancora «{campi[0][2][:60]}», e l'utente ha detto «{detti[0]}».")
    return fuori


_IN_PIU = r"(?:in piu|in meno|di piu|di meno|more|extra|less|fewer|additional|longer|mehr|weniger|de plus|de moins|mas|menos|a mais)"
_ANCORA = r"(?:altr[aeio]|un'altra|un altro|ancora|another|other|weitere\w?|autres?|otr[ao]s?|outr[ao]s?|piu di|almeno|circa|massimo|at least|about)"


def _conta_detta(nome: str, detto: str) -> tuple[int | None, str]:
    """(quanti, con le sue parole) del campo che si chiama cosi': «Notti» in «si ferma tre notti, non due» e' 3. (None, «una notte in piu'»): quanti lo sa chi legge il campo. (None, ""): non l'ha detto."""
    for p in re.findall(r"[a-z]{4,}", _piano(nome)):
        if p in _GENERICHE:
            continue
        sua = rf"{re.escape(p[:-1] if len(p) > 4 else p)}[a-z]{{0,2}}"
        if m := re.search(rf"(?<![\w.,:/-])(?:un[ao']?|one|ein\w{{0,2}}|une|{_NUMERO})\s?{sua}\s+{_IN_PIU}\b|(?<!\w)(?:un'altra|un altro|another|un autre|une autre|otr[ao]|outr[ao])\s+{sua}\b", detto):
            return None, m[0]
        dette = {}
        for m in re.finditer(rf"(?<![\w.,:/-])({_NUMERO})\s+{sua}\b|(?<!\w){sua}\s*(?::|=|\b(?:a|sono|to|auf|sur)\b)\s*({_NUMERO})\b(?![.,:/-]\d|\s*(?:euro|€|%))", detto):
            if not re.search(rf"(?<!\w){_ANCORA}\s+$", detto[max(0, m.start() - 14):m.start()]):
                n = m[1] or m[2]
                dette[int(n) if n.isdigit() else _LETTERE[n]] = m[0]
        if len(dette) == 1:
            return next(iter(dette.items()))
    return None, ""


_QUANTE_PERSONE = re.compile(r"(?i)^\W*+(?:(?:n\.?|numero|number of)\s*+)?(?:di\s++)?(?:persone|ospiti|coperti|partecipanti|posti|people|guests|persons|personen|g[äa]ste|personnes|personas|pessoas|h[óo]spedes)\W*+$")


def _conta_rimasta(elenco: dict, toccati: set, detto: str) -> list[str]:
    """I campi con un numero che non e' quello detto da lui, e che nessuno ha toccato."""
    fuori = []
    for tipo, nome, dentro in elenco.values():
        if tipo not in _CAMPI or not re.fullmatch(r"\d{1,3}", dentro.strip()) or _piano(nome) in toccati or _DI_SERVIZIO.search(nome):
            continue
        quanti, parole = _conta_detta(nome, detto)
        if not parole and _QUANTE_PERSONE.match(nome) and (n := quanto_in_tutto.quantita(detto).get("persona")):   # «sono in tre»
            quanti, parole = n, f"in {n}"
        if parole and quanti != int(dentro):
            fuori.append(f"In «{nome[:40]}» c'e' ancora «{dentro.strip()}», e l'utente ha detto «{parole[:40]}».")
    return fuori


def _parole_di(voci) -> set:
    return set(re.findall(r"[a-z]{3,}", _piano(" \n ".join(map(str, voci)))))


def segna(stato: dict, nome: str, a: dict, testo: str) -> None:
    """Dopo ogni gesto riuscito: che cosa ha scritto, e che cosa ha scelto."""
    if nome not in (*_PREME, *_SCRIVE) or testo.startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")):
        return
    chi = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    stato.setdefault("toccati_pc", set()).add(_piano(chi))
    if nome == "pc_browser_scrivi" and str(a.get("testo") or "").strip() and elenco_visto.tipo(stato, "browser", a.get("mano"), a) != "menu a tendina":
        stato["scritto_nei_siti"] = True   # «In quanti siete?» scelto dal menu non e' ancora un modulo riempito (modulo_vuoto.a_lui)
    stato["scritti_pc"] = [*(stato.get("scritti_pc") or [])[-199:], (str(a.get("testo") or "") if nome in _SCRIVE else chi)[:4000]]


def scambio_da_fare(stato: dict, nome: str, a: dict, chiesto) -> list[str]:
    """Gliel'ha gia' detto una volta, e ripreme «Salva» con «giovedì» ancora scelto: «arriva giovedì, falla arrivare sabato» non lascia dubbi, e quei clic li fa l'app prima di premere. [] = niente da mettere."""
    bottone = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome"))) if nome in _PREME else ""
    if not bottone or not isinstance(chiesto, str) or (str(a.get("mano") or ""), _piano(bottone)) not in (stato.get("ricontrollati") or ()) or not fine_lavoro._CHIUDE.search(bottone):
        return []
    elenco, detto = elenco_visto._elenco(stato, nome, a), _piano(chiesto)
    voluti, via = _scambi(elenco, detto)
    # «Il pranzo invece no», detto all'AI tre volte: ha rimandato il modulo col pranzo spuntato, e ha risposto «pranzo confermato» (AI vera, 27/12/2026). Togliere una spunta che l'utente non vuole lo fa l'app.
    toccati = stato.get("toccati_pc") or set()
    sicure = [f"casella: {n}" for n in _da_togliere(elenco, toccati, detto)] + [f"casella: {v[1]}" for v in elenco.values() if v[0] == "casella" and v[2].startswith("non ") and _piano(v[1]) not in toccati and le_spunte.di_che(v[1]) and le_spunte.la_vuole(v[1], detto) is True]
    if sicure and len(voluti) != 1 and len(sicure) == len(set(sicure)) <= 4:
        return sicure
    if len(voluti) != 1 or len(via) != 1:   # uno al posto di uno: qui non c'e' da scegliere
        return []
    com_e = {v[1]: v for v in elenco.values() if v[0] in ("casella", "scelta")}
    if com_e[voluti[0]][0] != com_e[via[0]][0]:
        return []
    storti = [n for n, si in ((voluti[0], True), (via[0], False)) if com_e[n][2].startswith("non ") == si and (si or com_e[n][0] == "casella")]
    return [f"{com_e[n][0]}: {n}" for n in storti]


def _di_caselle(spunte: list, via: list, storte: list) -> str:
    return ((f" Non spuntate, e l'utente ne ha parlato: {fila(spunte[:4])}." if spunte else "") + (f" Ancora spuntate, e l'utente non le vuole: {fila(via[:4])}." if via else "")
            + (f" Cambiate senza che l'utente ne abbia parlato, e vanno rimesse com'erano: {fila(storte[:10])}." if storte else ""))


def fila(voci) -> str:
    return ", ".join(f"«{v[:60]}»" for v in dict.fromkeys(voci))


def _messi(stato: dict, elenco: dict) -> tuple[list, list]:
    """(quello che c'e' scritto nei campi o che ha scritto lui, i titoli delle finestre)."""
    return [*(stato.get("scritti_pc") or []), *(v[2] for v in elenco.values() if v[2])], [*(stato.get("titoli_pc") or []), *(stato.get("finestre_inizio") or [])]


_SI_FERMA = re.compile(r"(?i)\bmanca(?:no)?\b|\bnon\s+(?:(?:è|e'|sono|ho|l'ho|li ho|l'abbiamo)\s+)?(?:stat[oaie]\s+)?(?:ancora\s+)?(?:stat[oaie]\s+)?(?:inviat|mandat|complet|salvat|prenotat|registrat|iscritt|scritt|inserit|compilat|finit)|"
                       r"\bresta(?:no)? da\b|\bda (?:completare|compilare|inserire)\b|\bmissing\b|\bnot (?:yet )?(?:been )?(?:sent|submitted|saved|completed|filled)\b|\bfehl(?:t|en)\b|\bfalta[n]?\b|\bil manque\b")


def resta(stato: dict, risposta: str, chiesto) -> str:
    """«Il modulo non è ancora inviato: manca il nome di Giulia Verdolini», e il nome gliel'aveva detto l'utente (25/12/2026): lo scrive e finisce, invece di fermarsi li'."""
    chi = stato.get("elenco_davanti") or ("", "", "")
    elenco = (stato.get("elenchi_pc") or {}).get(chi) or {}
    if not elenco or not isinstance(chiesto, str) or not _SI_FERMA.search(risposta):
        return ""
    vuoti = [v[1] for v in elenco.values() if v[0] in _CAMPI and v[1] and not v[2] and not _DI_SERVIZIO.search(v[1])]
    bottone = next((v[1] for v in elenco.values() if v[0] == "pulsante" and fine_lavoro._CHIUDE.search(v[1]) and not _NON_UN_MODULO.search(v[1])), "")
    messi, titoli = _messi(stato, elenco)
    scritte, altrove, cifre = _parole_di(messi), _parole_di(titoli), re.sub(r"\D", "", " \n ".join(map(str, [*messi, *titoli])))
    nomi = {_piano(v[1]) for v in elenco.values()}
    suoi = [d for d in dati(chiesto) if _piano(d) not in nomi and not _c_e(d, scritte, altrove, cifre)]
    if not vuoti or not bottone or not suoi:
        return ""
    return (f"Dici che manca qualcosa, ma te l'ha gia' detto l'utente: {fila(suoi[:6])}. Nella finestra sono ancora vuoti: {fila(vuoti[:6])}. Non fermarti: finisci adesso, con una fila sola di pc_passi, "
            f"uno «scrivi» per ogni campo e «{bottone[:40]}» in fondo.")


_COL_NUMERO = re.compile(r"\s*(\d{1,3})(?!\d|[.,:/]\d)\b")
_CI_RIPENSA = re.compile(r"\b(?:no|anzi|aspetta|meglio|invece|scusa|pardon|wait|actually|rather|sorry|nein|doch|lieber|non|plutot|mejor|perdona|melhor|alias)\b")


def numerata(nome: str, voci: list[str], detto: str) -> tuple[str, list[str]]:
    """Le voci di un menu cominciano col loro numero («6 - Tripla»), e lui l'ha detto a voce: «la camera diciamo la quattro, no, la quattro l'ho promessa, mettili nella sei». (quella giusta, tutte
    quelle nominate). Ha messo la 7, che non aveva detto nessuno (25/12/2026). «detto»: senza le date, gia' piano."""
    quali = {int(m[1]): v for v in voci if (m := _COL_NUMERO.match(v))}
    if len(quali) < 3 or len(quali) != len(voci) or not _ne_ha_parlato(nome, detto):
        return "", []
    sua = "|".join(re.escape(p[:-1] if len(p) > 4 else p) + r"[a-z]{0,2}" for p in re.findall(r"[a-z]{4,}", _piano(nome)) if p not in _GENERICHE)
    dette = [(m.start(), n) for m in re.finditer(
        rf"(?<![\w.,:/-])(?:(?:{sua})(?:\s+(?:numero|number|nummer|n\.|nr\.?|la|the|die))?|la|alla|nella|dalla|sulla|quella|numero|number|nummer|the|die)\s+({_NUMERO})(?!\w|[.,:/-]\d|\s*(?:euro|€|%|person\w*|notti|giorni|ospiti))", detto)
        if (n := int(m[1]) if m[1].isdigit() else _LETTERE[m[1]]) in quali]
    tutte = list(dict.fromkeys(quali[n] for _k, n in dette))
    if len(tutte) == 1:
        return tutte[0], tutte
    return (quali[dette[-1][1]] if len(tutte) > 1 and _CI_RIPENSA.search(detto[dette[0][0]:dette[-1][0]]) else ""), tutte


def _menu_rimasti(stato: dict, nome: str, a: dict, elenco: dict, chiesto: str, detto: str, toccati: set, gia: tuple, nomi: set) -> tuple[list, list]:
    """(i menu rimasti su un'altra voce: nome, voce di adesso, quella detta; i dati detti che non si trovano). Un menu ha sempre gia' dentro una voce: il modulo parte lo stesso, con quella."""
    parole, cifre = gia
    # Se l'ha scelta l'AI, o e' quella detta dall'utente, va bene cosi'.
    senza_date = _ora_uguale(_piano(_DATA_DETTA.sub(lambda m: "," if _giorni(m[0]) else m[0], chiesto[:4000])))
    voci, suoi = elenco_visto.scelte(stato, nome, a), {_piano(x) for x in stato.get("scritti_pc") or []}
    rimasti, mancano = [], []
    for tipo, chi_e, dentro in elenco.values():
        altre = voci.get(pc_pagina.piano(chi_e)) or [] if tipo == "menu a tendina" else []
        giusta, dette = numerata(chi_e, [*altre, *([dentro] if dentro and dentro not in altre else [])], senza_date) if altre else ("", [])
        if dette:   # l'ha detta lui, col numero: vale anche se quella di adesso l'ha scelta l'AI
            if dentro != giusta and dentro not in ([] if giusta else dette) and (dentro or toccati or giusta):
                rimasti.append((chi_e, dentro or "niente", giusta or dette[-1]))
            continue
        if tipo != "menu a tendina" or not dentro or _DI_SERVIZIO.search(chi_e) or _DELLA_PAGINA.search(chi_e) or _piano(dentro) in suoi or _ha_detto(dentro, senza_date):
            continue
        if altra := next((v for v in voci.get(pc_pagina.piano(chi_e)) or [] if _ha_detto(v, senza_date) and (not _scritto(v, parole, cifre) or _ne_ha_parlato(chi_e, detto))), ""):
            rimasti.append((chi_e, dentro, altra))
        elif _piano(chi_e) not in toccati and _ne_ha_parlato(chi_e, detto) and (fuori := [d for d in dati(chiesto) if _piano(d) not in nomi and not _scritto(d, parole, cifre)]):
            rimasti.append((chi_e, dentro, ""))
            mancano = [*dict.fromkeys([*mancano, *fuori])]
    return rimasti, mancano


def appena_aperta(stato: dict, nome: str, a: dict, esito: str, chiesto) -> str:
    """Si e' appena aperta una scheda gia' piena: di che cosa ha parlato l'utente, e com'e' adesso. Senza, «le serve la culla» finiva nelle note, con la casella «Culla» li' accanto (25/12/2026)."""
    pagina = nome.startswith("pc_browser_")
    m = re.search(r"Browser di Jack, mano \d+: «[^»\n]*» \((https?://[^\s)?#]{1,300})" if pagina else r"Adesso, finestra «([^»\n]*)»", esito)
    if not m or not isinstance(chiesto, str) or not chiesto.strip() or nome not in (*_PREME, "pc_finestre", "pc_apri", "pc_premi_tasti", "pc_browser_apri") or esito.startswith("Errore"):
        return ""
    elenco = elenco_visto._elenco(stato, nome if nome in _PREME else "pc_clicca_elemento", a)
    campi = [v for v in elenco.values() if v[0] in (*_CAMPI, "casella", "scelta") and v[1]]
    if len(campi) < 3 or not any(v[0] == "pulsante" and fine_lavoro._CHIUDE.search(v[1]) for v in elenco.values()) or any(_DEI_FILE.match(v[1]) for v in elenco.values()):
        return ""
    sua, detto, toccati = _sulla_sua_riga(elenco, chiesto), _piano(chiesto), set()
    # Un programma tiene l'elenco e la scheda nella stessa finestra: un'altra riga e' un'altra scheda. Di una riga che non e' quella dell'utente non si dice niente.
    quale = (m[1], *([v[2] for v in elenco.values() if v[0] in _CAMPI and v[2]][:2] if sua is not None else ()))
    if sua is False or quale in stato.setdefault("schede_dette", set()) or sum(1 for x in stato["schede_dette"] if x[0] == m[1]) >= 4:
        return ""
    stato["schede_dette"].add(quale)
    messi, titoli = _messi(stato, elenco)
    gia = (_parole_di(messi) | _parole_di(titoli), re.sub(r"\D", "", " \n ".join(map(str, [*messi, *titoli]))))
    rimasti, _m = _menu_rimasti(stato, "pc_clicca_elemento", a, elenco, chiesto, detto, toccati, gia, set())
    note = [*_conta_rimasta(elenco, toccati, detto), *_fuori_posto(elenco, chiesto)[:2], *(f"In «{n[:60]}» c'e' «{v[:60]}», e l'utente ha detto «{altra[:60]}», che e' fra le scelte." for n, v, altra in rimasti[:4] if altra)]
    altro = bool(note) or any(v[0] in _CAMPI and v[1] and not v[2] and not _DI_SERVIZIO.search(v[1]) for v in elenco.values())
    if spunte := _da_spuntare(elenco, toccati, detto):
        note.append(f"Non spuntate, e l'utente ne ha parlato: {fila(spunte[:4])}.")
    if via := _da_togliere(elenco, toccati, detto):
        note.append(f"Ancora spuntate, e l'utente non le vuole: {fila(via[:4])}.")
    # Solo quando qui non c'e' altro da scrivere: le caselle giuste e il pulsante, in una fila sola. Senza, un'AI piccola ne ha cambiate otto per scambiarne due (26/12/2026).
    bottone = next((v[1] for v in elenco.values() if v[0] == "pulsante" and fine_lavoro._CHIUDE.search(v[1]) and not _NON_UN_MODULO.search(v[1])), "")
    if (pagina or sua) and not altro and any(_scambi(elenco, detto)) and (pronta := le_spunte.pronta(elenco_visto._chiave(nome if nome in _PREME else "pc_clicca_elemento", str(stato.get("pc_id") or ""), a) if not pagina else ("browser", "", str(a.get("mano") or 1)), elenco, bottone, [*spunte[:4], *via[:4]], [])):
        note.append(f"Tutte le altre restano come sono. Gia' pronto: {pronta}")
    return ("\nDA SISTEMARE QUI, da quello che ha detto l'utente: " + " ".join(note)) if note else ""


def _sulla_sua_riga(elenco: dict, chiesto: str) -> bool | None:
    """Accanto alla scheda c'e' l'elenco: quella scelta e' la riga di cui parla l'utente? None = non c'e' un elenco, o non si capisce."""
    from . import la_sua_riga   # solo qui: si appoggia a questo
    righe = la_sua_riga._tabella(elenco)
    scelte = {n for n in righe if elenco[n][2] == "scelta"}
    sue = set(la_sua_riga.quali(righe, chiesto)) if scelte and len(righe) <= 400 else set()
    return bool(scelte & sue) if sue else None


# Un pulsante che non registra niente, ma vuole i campi che ha sopra.
_GUARDA = re.compile(r"(?i)^\W*(?:mostra|cerca|trova|vedi|visualizza|accedi|entra|verifica|controlla|continua|avanti|prosegui|vai|ok|consulta|traccia|segui|recupera|search|find|show|look ?up|view|check|next|continue|go|track|log ?in|sign in|"
                     r"retrieve|anzeigen|suchen|finden|weiter|prüfen|anmelden|rechercher|afficher|voir|suivant|continuer|suivre|consulter|buscar|ver|mostrar|siguiente|continuar|consultar|pesquisar|procurar|exibir|avançar|próximo)\b")
_CAMPO_PERSONA = re.compile(r"(?i)\b(?:nome|cognome|nominativo|intestatari[oa]|titolare|(?:sur|first |last |full )?name|vorname|nachname|nombre|apellidos?|nom|pr[ée]nom|sobrenome)\b")
_CAMPO_GIORNO = re.compile(r"(?i)\b(?:data|giorno|nascita|date|day|birth|datum|geburt\w*|naissance|fecha|nacimiento|nascimento)\b")
_CAMPO_CODICE = re.compile(r"(?i)\b(?:codice|cod|numero|n|nr|pratica|ordine|prenotazione|spedizione|tessera|matricola|riferimento|pnr|polizza|contratto|targa|cliente|code|number|order|booking|reference|ticket|policy|account|nummer|bestellung|"
                           r"buchung|num[ée]ro|commande|n[úu]mero|pedido|reserva|factura|fatura|fattura|bolletta)\b")
_A_NOME = re.compile(r"(?i)\b(?:a nome(?: di| del(?:la)?)?|intestat\w{1,3} a(?:lla)?|(?:mio |il |suo )?cognome(?: è| e'| di)?|in the name of|under the name|surname(?: is)?|auf den namen|au nom de|a nombre de|em nome de)\s++([^\W\d_][\w'’-]{1,30})")


def _per_questo_campo(campo: str, chiesto: str) -> list[str]:
    """Quello che l'utente ha detto e che in un campo con questo nome ci sta: «Grassi» in «Cognome», «OR-2318» in «Codice dell'ordine». [] = non si sa."""
    detti = dati(chiesto)
    if _CAMPO_MAIL.search(campo):
        return [d for d in detti if "@" in d]
    if _CAMPO_TELEFONO.search(campo):
        return [d for d in detti if _un_telefono(d) and _detto_come_telefono(d, chiesto)]
    if _CAMPO_PERSONA.search(campo):
        if sua := _A_NOME.search(chiesto):
            return [next((d for d in detti if sua[1] in d.split()), sua[1])]
        return [d for d in detti if not re.search(r"[\d@]", d)]
    if _CAMPO_GIORNO.search(campo):
        return _date(chiesto)
    if _CAMPO_CODICE.search(campo):
        return [d for d in detti if re.search(r"\d", d) and "@" not in d and not (_un_telefono(d) and _detto_come_telefono(d, chiesto))]
    return []


def _i_suoi_campi(elenco: dict, n: int) -> list[tuple]:
    """I campi che stanno subito sopra a quel pulsante."""
    fuori = []
    for k in sorted((k for k in elenco if k < n), reverse=True):
        if elenco[k][0] in ("pulsante", "link") and fuori:
            break
        if elenco[k][0] in _CAMPI and elenco[k][1]:
            fuori.insert(0, elenco[k])
    return fuori


# «Numero cliente» non vuole il numero della fattura: se il campo dice di che numero parla, deve averne parlato anche l'utente.
_DI_CHE_NUMERO = tuple(re.compile(rf"(?i)\b(?:{g})") for g in (
    r"ordin|order|bestell|command|pedid|encomend", r"prenot|book|reserv|réserv|buchung|vol[oi]\b|viagg|bigliett|ticket|tren[oi]|pnr|flight|flug", r"spediz|pacc|coll[oi]\b|consegn|track|shipment|parcel|sendung|paket|colis|env[ií]o|rastre",
    r"pratic", r"tesser|soci[oa]?\b|member|mitglied", r"polizz|assicur|policy|insur|versicher|seguro", r"contratt|contract|vertrag|contrat", r"client|customer|kunden", r"fattur|invoice|rechnung|factur|fatur", r"bollett|utenz|bill\b",
    r"targ|auto\b|macchin|veicol|moto|scooter|plate|vehicle|kennzeichen|plaque|matr[ií]cula", r"matricol", r"conto|account|konto|compte|cuenta|conta\b", r"serial|serie|imei"))


# Numeri e codici che non sono quelli dell'ordine: il fiscale, il CAP, quante persone, il civico, la carta.
_ALTRI_CODICI = re.compile(r"(?i)fiscal|steuer|\bnif\b|\bdni\b|\bssn\b|\btax\b|\bcap\b|post[ae]|\bzip\b|\bplz\b|person|ospit|coperti|nott[ei]|camer|guest|people|night|room|adult|bambin|child|quant|pezzi|piano|civic|intern[oa]|\bcasa\b|\bcart[ae]\b|"
                           r"\bcard\b|karte|tarjeta|cart[aã]o|\biban\b|\bcv[vc]\b|scaden|verific|\bsms\b|\botp\b|sicurezza|security|\bpin\b")


def si_cerca_cosi(stato: dict, nome: str, a: dict, esito: str, chiesto) -> str:
    """Davanti c'e' dove si cerca l'ordine, la prenotazione, la pratica, e codice e cognome l'utente li ha gia' detti: campi e pulsante in una fila sola. Un'AI ci metteva tre domande (26/12/2026)."""
    if nome not in (*_PREME, "pc_finestre", "pc_apri", "pc_premi_tasti", "pc_browser_apri") or not isinstance(chiesto, str) or not chiesto.strip() or esito.startswith(("Errore", "NON ")):
        return ""
    pagina = nome.startswith("pc_browser_")
    elenco, puliti = elenco_visto._elenco(stato, "pc_browser_clicca" if pagina else "pc_clicca_elemento", a), ""
    for n, v in list(elenco.items())[:300]:
        if v[0] != "pulsante" or not _GUARDA.match(v[1]) or not 1 <= len(campi := _i_suoi_campi(elenco, n)) <= 4 or any(c[0] != "campo di testo" or c[2] or _DI_SERVIZIO.search(c[1]) for c in campi):
            continue
        chiave, puliti = (pagina, v[1], *(c[1] for c in campi)), puliti or _senza_pulsanti(stato, chiesto)
        valori = [list(dict.fromkeys(_per_questo_campo(c[1], puliti))) for c in campi]
        codici = [c[1] for c, q in zip(campi, valori) if len(q) == 1 and re.search(r"\d", q[0]) and _CAMPO_CODICE.search(c[1]) and not _CAMPO_GIORNO.search(c[1]) and not _CAMPO_TELEFONO.search(c[1])]
        if any(_CAMPO_CODICE.search(c[1]) and _ALTRI_CODICI.search(c[1]) for c in campi):
            continue
        if chiave in stato.setdefault("cerche_dette", set()) or not codici or any(len(q) != 1 for q in valori) or len({q[0] for q in valori}) != len(valori):
            continue
        if any((suoi := [g for g in _DI_CHE_NUMERO if g.search(c)]) and not any(g.search(puliti) for g in suoi) for c in codici):
            continue
        stato["cerche_dette"].add(chiave)
        fila_ = {"dove": "browser" if pagina else "schermo", **({"mano": int(a["mano"])} if pagina and str(a.get("mano") or "").isdigit() else {}),
                 "passi": [*({"fai": "scrivi", "nome": f"campo di testo: {c[1]}", "testo": q[0]} for c, q in zip(campi, valori)), {"fai": "clicca", "nome": f"pulsante: {v[1]}"}]}
        return "\n(Quello che serve qui l'utente l'ha gia' detto. Gia' pronto, in una volta sola: pc_passi con " + json.dumps(fila_, ensure_ascii=False) + ")"
    return ""


def _senza_pulsanti(stato: dict, chiesto: str) -> str:
    """Fra le parole a cui l'utente risponde «sì» ci sono anche i nomi dei pulsanti che ha detto Jack: «Come funziona» non e' un dato suo (25/12/2026: «detto dall'utente e non scritto: «Come»»)."""
    letti = [t for t in stato.get("letti_pc") or () if isinstance(t, str)]
    visto = lambda q: any(re.search(rf"\d\. [^:\n]{{1,30}}: {re.escape(q)}(?!\w)", t) for t in letti)   # noqa: E731
    return re.sub(r"«([^«»\n]{2,60})»", lambda m: " " if visto(m[1].strip()) else m[0], chiesto, count=40) if letti else chiesto


def _prima_di_guardare(stato: dict, nome: str, a: dict, bottone: str, chiesto: str) -> str:
    """«Mostra l'ordine», «Trova la prenotazione», «Avanti»: un campo l'ha riempito, quello accanto e' vuoto, e che cosa ci va l'ha detto l'utente."""
    elenco, chi = elenco_visto._elenco(stato, nome, a), (str(a.get("mano") or ""), _piano(bottone))
    n, tipo, *_resto = elenco_visto._di_chi(elenco, a, False)
    if tipo != "pulsante" or chi in stato.setdefault("ricontrollati", set()):
        return ""
    campi, suoi = _i_suoi_campi(elenco, n), {_piano(x) for x in stato.get("scritti_pc") or []}
    if len(campi) < 2 or not any(v[2] and (_piano(v[1]) in (stato.get("toccati_pc") or ()) or _piano(v[2]) in suoi) for v in campi):
        return ""
    scritte, cifre = _parole_di(v[2] for v in campi), re.sub(r"\D", "", " ".join(v[2] for v in campi))
    chiesto = _senza_pulsanti(stato, chiesto)
    mancano = [(v[1], quali) for v in campi if not v[2] and not _DI_SERVIZIO.search(v[1])
               and (quali := [d for d in _per_questo_campo(v[1], chiesto) if not _scritto(d, scritte, cifre) and not _giorni(d) & set().union(*(_giorni(x[2]) for x in campi))][:3])]
    if not mancano:
        return ""
    stato["ricontrollati"].add(chi)
    return (f"{PRIMA} «{bottone[:40]}» non e' ancora partito: " + "; ".join(f"«{campo[:60]}» e' vuoto, e l'utente ha detto {fila(quali)}" for campo, quali in mancano[:4])
            + f". Scrivilo li' e poi «{bottone[:40]}», tutto in una fila sola di pc_passi. Se invece va bene cosi', premi di nuovo «{bottone[:40]}»: questa volta parte.")


_RISPOSTA = re.compile(r"(?:la pagina avvisa: |il programma ha risposto )((?:«[^«»\n]{1,400}»(?:, )?)+)")


def dopo_il_no(stato: dict, nome: str, a: dict, esito: str, chiesto) -> str:
    """«Non troviamo questo ordine: controlla il codice e il cognome», e i campi sono tornati vuoti: che cosa va in ognuno, con le parole dell'utente."""
    if nome not in _PREME or not isinstance(chiesto, str) or not (m := _RISPOSTA.search(esito[:4000])):
        return ""
    risposta, chiesto = _piano(m[1]), _senza_pulsanti(stato, chiesto)
    vuoti = [(v[1], quali[:2]) for v in elenco_visto._elenco(stato, nome, a).values() if v[0] in _CAMPI and v[1] and not v[2] and not _DI_SERVIZIO.search(v[1])
             and any(p[:-1] in risposta for p in re.findall(r"[a-z]{4,}", _piano(v[1])) if p not in _GENERICHE) and (quali := _per_questo_campo(v[1], chiesto))]
    bottone = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    return (f"\n(Adesso vuoti: " + "; ".join(f"«{campo[:60]}», e l'utente ha detto {fila(quali)}" for campo, quali in vuoti[:4])
            + f". Scrivili tutti e ripremi «{bottone[:40]}», in una fila sola di pc_passi.)") if vuoti and bottone else ""


def caselle_dopo_il_no(stato: dict, nome: str, a: dict, esito: str, chiesto) -> str:
    """«Ci vanno sette prodotti, e ne hai segnati 5»: rifiutato, e davanti ci sono ancora le caselle. Quelle da rimettere a posto e il pulsante, gia' pronti (26/12/2026: quindici gesti a caso)."""
    if nome not in _PREME or not isinstance(chiesto, str) or not esito.startswith("NON ACCETTATO"):
        return ""
    elenco, bottone = elenco_visto._elenco(stato, nome, a), pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    if not any(v[0] == "pulsante" and _piano(v[1]) == _piano(bottone) for v in elenco.values()):
        return ""
    spunte, via, storte = _caselle_da_sistemare(stato, nome, a, elenco, stato.get("toccati_pc") or set(), _piano(chiesto))
    pronta = le_spunte.pronta(elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a), elenco, bottone, [*spunte[:4], *via[:4], *storte[:10]], [])
    return f"\n(Le caselle non sono ancora quelle che vuole l'utente.{_di_caselle(spunte, via, storte)} Tutto insieme, gia' pronto: {pronta})" if pronta else ""


def _porta_altrove(elenco: dict, a: dict) -> bool:
    """«Prenota» nel menu in alto, e il modulo ha il suo pulsante «Prendi l'appuntamento»: e' una pagina, non manda via niente."""
    return elenco_visto._di_chi(elenco, a, False)[1] == "link" and any(v[0] == "pulsante" and v[1] and fine_lavoro._CHIUDE.search(v[1]) and not _NON_UN_MODULO.search(v[1]) for v in elenco.values())


def fermo(stato: dict, nome: str, a: dict, chiesto) -> str:
    """Si sta per premere «Salva», «Prenota», «Invia»…: che cosa resta fuori. "" = si preme."""
    if nome not in _PREME or not isinstance(chiesto, str) or not chiesto.strip() or elenco_visto.si_spunta(a.get("nome")):   # «casella: Mandatemi le novità» non e' il pulsante che manda
        return ""
    bottone = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    if _GUARDA.match(bottone) and not _NON_UN_MODULO.search(bottone):
        return _prima_di_guardare(stato, nome, a, bottone, chiesto)
    if not fine_lavoro._CHIUDE.search(bottone) or _NON_UN_MODULO.search(bottone):
        return ""
    elenco, chi = elenco_visto._elenco(stato, nome, a), (str(a.get("mano") or ""), _piano(bottone))
    if not elenco or any(_DEI_FILE.match(v[1]) for v in elenco.values()) or _porta_altrove(elenco, a):
        return ""
    from . import piu_persone   # solo qui: serve soltanto adesso
    if di_ognuno := piu_persone.fermo(stato, nome, a, elenco, bottone):   # tre iscritti in un modulo solo: che cosa manca a ognuno
        return di_ognuno
    toccati, detto, chiesto = stato.get("toccati_pc") or set(), _piano(chiesto), _senza_pulsanti(stato, chiesto)
    spunte, via, storte = _caselle_da_sistemare(stato, nome, a, elenco, toccati, detto)
    dette = stato.setdefault("caselle_ridette", {}).setdefault(chi, [])
    nuove = {*spunte, *via, *storte} - {n for giro in dette for n in giro}
    if chi in stato.setdefault("ricontrollati", set()):   # l'ha gia' premuto un'altra volta: si ferma di nuovo solo se intanto ha storto altre caselle
        if not nuove or len(dette) >= 3 or not storte:
            return ""
        dette.append({*spunte, *via, *storte})
        pronta = le_spunte.pronta(elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a), elenco, bottone, [*spunte[:4], *via[:4], *storte[:10]], [])
        return (f"{PRIMA} «{bottone[:40]}» non e' ancora partito: adesso le caselle non sono quelle che vuole l'utente." + _di_caselle(spunte, via, storte)
                + f" Tutto insieme, gia' pronto: {pronta}\nSe invece va bene cosi', premi di nuovo «{bottone[:40]}»: questa volta parte.")
    dette.append({*spunte, *via, *storte})
    vuoti = [v[1] for v in elenco.values() if v[0] in _CAMPI and v[1] and not v[2] and _piano(v[1]) not in toccati and not _DI_SERVIZIO.search(v[1])]
    messi, fuori_da_qui = _messi(stato, elenco)
    scritte, titoli, cifre = _parole_di(messi), _parole_di(fuori_da_qui), re.sub(r"\D", "", " \n ".join(map(str, [*messi, *fuori_da_qui])))
    parole = scritte | titoli
    nomi = {_piano(v[1]) for v in elenco.values()}   # «premi Salva» non e' un dato
    mancano = [d for d in dati(chiesto) if _piano(d) not in nomi and not _c_e(d, scritte, titoli, cifre)] if vuoti else []
    obbligati = [n for n in vuoti if n in elenco_visto.obbligatori(stato, nome, a)]
    parlati = [n for n in vuoti if _ne_ha_parlato(n, detto) or n in obbligati]
    # «Cliente dal» ha gia' dentro la data di oggi: il programma non si lamenta, e quella giusta non c'e' da nessuna parte.
    ferme = [(v[1], v[2]) for v in elenco.values() if v[0] in _CAMPI and _UNA_DATA.fullmatch(v[2]) and _piano(v[1]) not in toccati]
    giorni = set().union(*map(_giorni, messi)) if ferme or vuoti else set()
    date = [d for d in _date(_senza_periodi(chiesto, elenco)) if not _giorni(d) & giorni] if ferme or vuoti else []
    ferme = ([x for x in ferme if _ne_ha_parlato(x[0], detto)] or ferme) if date else []
    tendine = [v[1] for v in elenco.values() if v[0] == "menu a tendina" and v[1] in vuoti[:6]]
    rimasti, altri = _menu_rimasti(stato, nome, a, elenco, chiesto, detto, toccati, (parole, cifre), nomi)
    mancano = [*dict.fromkeys([*mancano, *altri, *_ore_rimaste(elenco, vuoti, messi, chiesto)])]
    storti = [*_conta_rimasta(elenco, toccati, detto), *_fuori_posto(elenco, chiesto)]
    if not (mancano or parlati or spunte or via or storte or date or rimasti or storti):
        return ""
    stato["ricontrollati"].add(chi)
    # Si sa tutto: le caselle, le voci giuste e il pulsante, in una chiamata pronta. A parole un'AI piccola ripremeva «Salva» e basta (26/12/2026).
    pronta = "" if mancano or parlati or date or storti or not all(altra for _n, _v, altra in rimasti) else \
        le_spunte.pronta(elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a), elenco, bottone, [*spunte[:4], *via[:4], *storte[:10]], [(n, altra) for n, _v, altra in rimasti[:4]])
    return (f"{PRIMA} «{bottone[:40]}» non e' ancora partito, perche' "
            + ("quello che ha detto l'utente non e' finito tutto al suo posto." if mancano or date or rimasti or spunte or via or storte or storti or set(parlati) - set(obbligati) else "c'e' ancora un campo obbligatorio vuoto.")
            + (f" Campi ancora vuoti: {fila(quali)}." if (quali := vuoti[:6] if mancano or date and not ferme else parlati) else "")
            + (f" Obbligatori: {fila(obbligati[:6])}; se l'utente non ha detto che cosa metterci, non inventarlo: chiediglielo." if obbligati else "")
            + "".join(f" {s}" for s in storti[:3])
            + "".join(f" In «{n[:60]}» c'e' ancora «{v}»." for n, v in ferme[:3])
            + "".join(f" In «{n[:60]}» c'e' ancora «{v[:60]}»" + (f", e l'utente ha detto «{altra[:60]}», che e' fra le scelte." if altra else ".") for n, v, altra in rimasti[:4])
            + (f" Detto dall'utente e non scritto da nessuna parte: {fila([*mancano, *date][:6])}." if mancano or date else "")
            + _di_caselle(spunte, via, storte)
            + (f" Una tendina si riempie cosi': {elenco_visto.si_riempie(stato, nome, a, tendine[:2])}." if tendine else "")
            + (f" Tutto insieme, gia' pronto: {pronta}\nSe invece" if pronta else f" Metti al suo posto quello che manca, tutto in una fila sola di pc_passi con «{bottone[:40]}» in fondo. Se invece")
            + f" va bene cosi', premi di nuovo «{bottone[:40]}»: questa volta parte.")
