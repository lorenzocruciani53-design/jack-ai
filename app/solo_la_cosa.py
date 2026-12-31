"""La parte di frase che chiede di trovare qualcosa, e che cosa se ne puo' scrivere in un sito (29/12/2026).

«Ho il diabete, trovami delle scarpe comode sotto i 100 euro»: nell'indirizzo di Amazon andava la frase intera, malattia compresa; con «un regalo per mia moglie Giulia Verdolini» il suo nome. E «ieri ho
perso il treno da Milano a Roma, che rabbia» apriva gli orari dei treni. Chi parla dice insieme che cosa vuole e perche': a un sito serve solo la prima cosa, e a chi racconta non serve niente.
- leggi():         la frase divisa: quello che chiede, e lo stesso con quello che serve del resto («siamo in quattro», «abito a Bologna»). «chiede» vuota = racconta, domanda altro, vuole un testo;
- che_aggiunge():  di una frase detta dopo, quello che cambia la ricerca: «siamo in tre» si', «si chiama Luca e ha l'asma» no;
- senza_nomi():    via i recapiti e i nomi di chi conosce: «per mia moglie Giulia Verdolini» -> «per mia moglie»;
- e_la_testa():    «un ristorante vicino all'hotel Verdolini» cerca un ristorante, non un hotel;
- divisa():        «mio figlio è autistico, che centri ci sono a Bari?»: quello che racconta da una parte, la domanda dall'altra, e se la domanda si capisce da sola;
- per_il_motore(): quello che va a un motore di ricerca, senza le persone che ha nominato chi chiede e senza i suoi recapiti.
Nel dubbio «chiede» e' vuota: l'app non apre niente da sola, e decide l'AI. Solo regole, sul server. Per un caso nuovo: prima la frase in tests/test_solo_la_cosa.py."""
from __future__ import annotations

import functools
import re
from typing import NamedTuple

from . import conoscenti, fine_sito, guida_strade, pc_pagina

_I = re.IGNORECASE
_liscio = lambda t: pc_pagina.senza_accenti(str(t or "")).lower()  # noqa: E731


class Frase(NamedTuple):
    chiede: str = ""     # «trovami delle scarpe comode sotto i 100 euro»
    tutto: str = ""      # lo stesso, con quello che serve del resto: dove abita, quanti sono, quando parte, quanto puo' spendere
    insieme: str = ""    # anche le altre cose che ha chiesto: «un treno per Roma, e poi trovami un hotel»


# ------------------------------------------------------------------ recapiti e nomi

_RECAPITO = re.compile(r"[\w.+-]{1,64}@[\w-]{1,60}(?:\.[\w-]{1,30}){1,4}|\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}(?:\s?[A-Z0-9]{1,3})?\b|\b[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]\b|\b(?:\d{4}[ -]){3}\d{4}\b|"
                       r"(?<![\w.,/-])(?:(?:\+|00)39[\s./-]?)?(?:3\d{2}[\s./-]?\d{3}[\s./-]?\d{3,4}|3\d{2}[\s./-]?\d{2}[\s./-]?\d{2}[\s./-]?\d{2,3}|0\d{1,3}[\s./-]\d{5,8})(?![\w/-]|[.,]\d)|(?<![\w.,/-])\+\d{1,3}(?:[\s./-]?\d{2,4}){3,5}(?![\w/-])", _I)
_CHE_SONO = re.compile(r"[\s,;]{0,4}\b(?:(?:e\s+)?(?:il|la)\s+)?(?:mi[oa]\s+)?(?:codice\s+fiscale|partita\s+iva|p\.?\s?iva|iban|(?:numero\s+(?:di\s+)?)?(?:telefono|cellulare|cell|tel)|numero|(?:e-?)?mail|indirizzo)\s{0,3}(?:[eè]['’]?|sono|:)?\s{0,3}$", _I)
_NATO = re.compile(r"[\s,;(]{0,4}\bnat[oa]\s+(?:a\s+(?-i:[A-ZÀ-Þ])[\w'’-]{0,30}\s+)?(?:il|l['’]|nel)\s{0,3}[^,;.!?\n)]{1,24}?(?:\d{4}|(?=[,;.!?)]|$))", _I)
# Una via di casa ha un nome suo e subito dopo il numero civico: «via Roma 12», «corso Italia, 5». «Un corso di nuoto per bambini di 5 anni», «chi canta in piazza a Lecce il 31 dicembre», «la strada statale 16» non sono di nessuno: con cinque parole
# in mezzo se ne andava il corso, e al motore arrivava «5 anni Lecce prezzi» (30/12/2026). Chi detta scrive minuscolo: «via roma 12» basta cosi', «corso» e «piazza» solo dopo «in», «a», «da», perche' sono anche altro.
_DEL = r"(?:(?:di|de|del|dello|della|dei|degli|delle|al|alla|da)\s+|(?:dell|d|all|sant)['’]\s?)"
_NON_UNA_VIA = r"(?!(?:libera|lattea|crucis|francigena|statale|provinciale|regionale|comunale|europea)\b)"
_NON_COSI = (r"(?!(?:il|lo|la|i|gli|le|una?|uno|per|in|con|a|ad|da|dal|e|ed|o|che|non|su|sul|tra|fra|verso|fino|entro|sotto|sopra|circa|solo|almeno|quasi|dopo|prima|libera|lattea|crucis|francigena|statale|provinciale|regionale|comunale|europea|mare|terra|aerea|cavo|radio|"
             r"mail|e-?mail|pec|posta|corriere|fax|telefono|sms|chat|app|web|internet|whatsapp|telegram|bluetooth|usb|wifi|satellite|oggi|domani|subito|insieme|tutti|luned\w|marted\w|mercoled\w|gioved\w|venerd\w|sabato|domenica|livello|validit\w|corso)\b)")
_CHE_VIA = (r"(?:(?:(?-i:[IVXL]{1,5})|\d{1,2})\s+(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)|"
            rf"{_NON_UNA_VIA}{_DEL}?(?-i:[A-ZÀ-Þ])[\w'’.-]{{0,20}}(?:\s+{_DEL}?(?-i:[A-ZÀ-Þ])[\w'’.-]{{0,20}}){{0,4}})")
_VIA_MINUSCOLA = rf"{_DEL}?{_NON_COSI}[^\W\d_]{{2,16}}(?:\s+{_DEL}?{_NON_COSI}[^\W\d_]{{2,16}}){{0,3}}"
_UNA_MISURA = (r"(?:[€%°ªº]|(?:ann[oi]|mes[ei]|settiman[ae]|giorn[oi]|or[ae]|h|min|minut[oi]|euro|eur|gradi|km|chilometr[oi]|metr[oi]|mt?|cm|mm|mq|kg|chil[oi]|litr[oi]|mil[ae]|milion[ei]|person[ae]|post[oi]|incontr[oi]|lezion[ei]|livell[oi]|edizion[ei]|modul[oi]|credit[oi]|cfu|"
               r"volt[ae]|nott[ei]|ospit[ei]|bambin[oi]|ragazz[oi]|adult[oi]|partecipant[ei]|punt[oi]|stell[ae]|pezz[oi]|ruote|gomme|divani|mobili|documenti|concerti|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|"
               r"years?|months?|weeks?|days?|hours?|people|persons?)\b)")
_UNA_VIA = re.compile(rf"(?:(?:\b(?:in|di|a|da|al|vicino\s+a|abito\s+in)\s+)?\b(?:(?:via|viale|corso|piazza|piazzale|piazzetta|vicolo|largo|strada|contrada)\s+{_CHE_VIA}|(?:via|viale|vicolo|contrada)\s+{_VIA_MINUSCOLA})|"
                      rf"(?:\b(?:in|di|a|da|al|vicino\s+a|abito\s+in)\s+|(?<=\bindirizzo )|(?<=\bindirizzo [eè] )|(?<=\bindirizzo: ))(?:corso|piazza|piazzale|piazzetta|largo|strada)\s+{_VIA_MINUSCOLA})"
                      rf"(?:\s?,\s?|\s+)(?:(?:al\s+)?(?:n|nr|numero|civico)\b\.?\s?)?(?P<civico>\d{{1,4}}(?!\d|[.,:]\d)(?:\s?/\s?\w{{1,3}}|(?-i:[A-Z])\b|\s(?:bis|ter)\b)?)(?!\s?{_UNA_MISURA})(?P<paese>(?:\s?[,–-]\s?(?:\d{{5}}\s)?|\s\d{{5}}\s)(?=(?-i:[A-ZÀ-Þ])))?", _I)
_CI_ABITA = re.compile(r"\b(?:abit(?:o|a|iamo|ano)|viv(?:o|e|iamo|ono)|st(?:o|iamo)|risied\w{1,4}|resident\w|domicili\w{1,5}|cas[ae]|indirizz[oi])\b[^,;.!?\n]{0,20}$", _I)
# «Abito in via dei Mille, come disdico l'affitto?»: senza numero e' la sua solo se lo dice. «Parcheggio in piazza Duomo», «chi canta in piazza del Plebiscito?» si cercano (30/12/2026).
_ABITA_IN = re.compile(rf"\b(?:abit(?:o|a|iamo|ano)|viv(?:o|e|iamo|ono)|risied(?:o|e|iamo)|resident[ei]|domiciliat[oaie]|cas[ae](?:\s+(?:mia|nostra))?\s+(?:è|e['’])|indirizzo\s+(?:è|e['’]))\s+(?:in|a)\s+(?P<via>(?:via|viale|corso|piazza|piazzale|piazzetta|vicolo|largo|strada|contrada)\s+(?:{_CHE_VIA}|{_DEL}?{_NON_COSI}[^\W\d_]{{2,16}}))(?![\w'’])", _I)


def _via_di_casa(m: re.Match) -> str:
    """Al posto della via: niente, o « a » se dopo c'e' il paese. «Corso Allievi Carabinieri 2027», «concerto in piazza Duomo 31/12»: un anno e una data non sono un numero civico, se non dice che ci abita."""
    if re.fullmatch(r"(?:19|20)\d\d|\d{1,2}\s?/\s?(?:0[1-9]|1[0-2])", m["civico"]) and not re.search(r"(?i)\bvia(?:le)?\b", m[0]) and not _CI_ABITA.search(f"{m.string[max(0, m.start() - 40):m.start()]}{m[0][:9]}"):
        return m[0]
    return " a " if m["paese"] else " "


def senza_vie(testo: str, letto: str = "") -> str:
    """Senza l'indirizzo di casa: quello col numero civico, e quello senza se ha detto che ci abita (nel testo, o in «letto»)."""
    if any(c.isdigit() for c in testo):
        testo = _UNA_VIA.sub(_via_di_casa, testo)
    for m in _ABITA_IN.finditer(letto or testo):
        parole = re.findall(r"\w+", m["via"])
        if parole[-1] in _NOMI and (cognome := re.match(r"\s+[^\W\d_]{3,16}", m.string[m.end():])):   # «via giuseppe garibaldi»
            parole.append(cognome[0].strip())
        testo = re.sub(r"(?i)\b" + r"\W{1,3}".join(map(re.escape, parole)) + r"\b", " ", testo)
    return testo


# Targhe, PIN, password, codici, numeri di pratica: a un motore di ricerca non servono, e sono suoi: «quanto pago di bollo con la targa AB123CD?» usciva com'era (30/12/2026). «Un appartamento di 120 mq», «da 200 km», «codice errore 401», «corso 2027» no.
_NON_E_TARGA = r"(?!(?:km|cm|mm|ml|cl|dl|mt|lt|kg|gr|cv|cc|kw|hp|gb|tb|mb|kb|ah|hz|db|pz|mg|sl|xl|xs|ed|ad|al|da|ha|el|en|le|la|se|ne|st|nd|rd|th|am|pm|ex|at|et|fa|va|ca|re|me|te|ve|ma|sa)\b)"
_TARGA = rf"\b{_NON_E_TARGA}[A-HJ-NPR-TV-Za-hj-npr-tv-z]{{2}}[ -]?\d{{3}}[ -]?{_NON_E_TARGA}[A-HJ-NPR-TV-Za-hj-npr-tv-z]{{2}}\b"
_DI_CHE = r"(?:(?:de(?:l|lla|llo|i|gli|lle)|di|per\s+(?:il|la|lo))\s+|(?:dell|d|per\s+l)['’]\s?)"
_NON_E_UN_CODICE = r"(?![\w%€]|[.,]\d|\s?(?:€|euro|ann[oi]|mes[ei]|giorn[oi]|or[ae]|minut[oi]|cifre|numeri|tentativ\w|volt[ae]|persone)\b)"
_CODICI_SUOI = (
    re.compile(r"\btarg(?:a|he|at[aoie])\s{1,3}(?:(?:è|e['’]|n\.?|numero|:)\s{0,3}){0,2}(?P<c>[A-Z]{1,3}[ -]?\d{2,6}(?:[ -]?[A-Z]{1,2}\b)?)(?![\w])", _I),
    re.compile(rf"\b(?:pin|puk|cvv2?|cvc|otp|passcode|password|passw|psw|pwd|contrase[nñ]a|passwort|combinazione|parola\s+(?:d['’]ordine|chiave)|codic[ei]\s+(?:segret[oi]|pin|puk|d['’]accesso|{_DI_CHE}(?:accesso|sblocco|sicurezza|verifica|conferma|attivazione|recupero|porta|portone|cancello|allarme|antifurto|casa|cassaforte|sim|carta|bancomat|"
               rf"postamat|conto|app|telefono|cellulare|armadietto|lucchetto|valigia|garage|box|cassetta|condominio|citofono|ascensore|tastierino|wi-?fi|modem|router)))\b[^.;!?\n]{{0,40}}?(?<!\bnel )(?<!\bdel )(?<!\bdal )(?<![\w.,/-])(?P<c>\d{{3,10}}){_NON_E_UN_CODICE}", _I),
    re.compile(rf"\bcodic[ei]\s{{1,3}}(?:è|e['’]|:)\s{{0,3}}(?P<c>\d{{4,10}}){_NON_E_UN_CODICE}", _I),
    re.compile(r"\b(?:password|passw|psw|pwd|contrase[nñ]a|passwort)\b[^.;,!?\n]{0,30}?(?:\s(?:è|e['’]|era|is|es|ist)\s{1,3}|\s?[:=]\s?)(?P<c>(?=\S{0,40}[\d!@#$%&*_])\S{4,40}|(?-i:[A-ZÀ-Þ])\S{3,40})", _I),
    re.compile(r"\b(?:pratica|polizza|cliente|utente|contratto|tessera|conto(?:\s+corrente)?|matricola|verbale|pod|pdr|patente|passaporto|identit[aà]|raccomandata|spedizione|tracking|pacco|prenotazione|fattura|bolletta|sinistro|libretto)\s{1,3}(?:(?:n|nr|num|numero|codice|è|e['’])\b\.?:?\s{0,3}|:\s{0,3}){0,2}"
               r"(?P<c>(?=(?:[A-Z/-]{0,8}\d){4})(?!(?:19|20)\d\d\b)[A-Z0-9][A-Z0-9/-]{4,30})(?![\w]|[.,]\d|\s?(?:€|euro)\b)", _I))


def senza_codici(ricerca: str, chiesto: str = "") -> str:
    """Quello che va a un motore di ricerca, senza le targhe, i PIN e i codici che ha detto chi chiede."""
    nudo = lambda t: re.sub(r"\W", "", _liscio(t))  # noqa: E731
    suoi = {nudo(m["c"]) for t in (ricerca[:2000], chiesto[:2000]) for r in _CODICI_SUOI for m in r.finditer(t)}
    pulita = " ".join(p for p in re.sub(_TARGA, " ", ricerca).split() if nudo(p) not in suoi or not nudo(p))
    return ricerca if pulita == " ".join(ricerca.split()) else pulita


_SUOI = (r"(?:madre|padre|mamma|pap[aà]|babbo|genitori|mogli[e]|marito|figli[oae]?|figliol[oa]|nipot[ei]|nipotin[oaie]|nonn[oaie]|zi[oa]|zii|cugin[oaie]|cuginett[oaie]|cognat[oaie]|suocer[oaie]|sorell[ae]|sorellin[ae]|fratell[oi]|fratellin[oi]|"
         r"compagn[oaie]|fidanzat[oaie]|ragazz[oa]|amic[oai]|amich[ea]|colleg[ah][ie]?|cap[oa]|vicin[oaie]|padron[ea]|inquilin[oaie]|badante|dottore|dottoressa|medico|avvocato|maestr[oa]|prof(?:essor(?:e|essa))?|client[ei]|wife|husband|son|daughter|"
         r"mother|father|mom|dad|sister|brother|friend|boss|girlfriend|boyfriend)")
_MIO = r"(?:mi[oae]|miei|nostr[oaie]|su[oae]|suoi|my|our|his|her)"
_TITOLO = r"(?:signor[ae]?|signorina|sig\.?(?:ra|na)?|dott\.?(?:ssa|or|oressa)?|dottor(?:e|essa)?|prof\.?(?:ssa)?|professor(?:e|essa)?|ing\.?|avv\.?|geom\.?|rag\.?|mr\.?|mrs\.?|ms\.?)"
# Nomi che sono anche parole («per massimo 4 ospiti», «una vacanza serena»): valgono solo con la maiuscola.
_ANCHE_PAROLE = frozenset("massimo franco serena chiara aurora bruno fausto sara gaia clara vito elia eva lia nina lina benedetta domenico assunta viola rosa alba leone stella gioia celeste felice bianca linda".split())
_NOMI = conoscenti.NOMI - {"mamma", "papa", "babbo", "nonna", "nonno", "zia", "zio"} | _ANCHE_PAROLE | frozenset("mimmo fulvio ines nunzio nunzia amedeo arturo attilio biagio calogero cesare gerardo gilberto gioele giosue iolanda leonardo lidia ludovica ludovico luigina niccolo noe orazio oriana ottavio pasqualina rosetta rosina saverio teodoro tina titti vincenza yuri".split())
_COL_ACCENTO = lambda n: n[:-1] + {"a": "[aà]", "e": "[eèé]", "i": "[iì]", "o": "[oò]"}.get(n[-1], n[-1])  # noqa: E731   # «Nicolò», «Noè», «Giosuè»: negli elenchi stanno senza accento
_NOME = r"(?:" + "|".join(map(_COL_ACCENTO, sorted(_NOMI - _ANCHE_PAROLE, key=len, reverse=True))) + "|(?-i:" + "|".join(sorted((n.capitalize() for n in _ANCHE_PAROLE), key=len, reverse=True)) + r")(?!\s?\d))"
_GRANDE = r"(?-i:(?:(?:De|Di|Del|Della|Dello|Dal|Dalla|Lo|La|Li)\s+|[DdLl]['’]\s?)?[A-ZÀ-Þ][\w'’-]{0,30}[^\W\d_])"
_NON_IL_SUO_NOME = r"(?!(?-i:San|Santa|Santo|Villa|Porto|Monte|Castel|Piazza|Via|Corso|Viale|Borgo|Isola|Palazzo|Museo|Teatro|Stadio)\b|(?-i:Sant)['’])"
_CHI = rf"(?:\b{_NOME}\b(?:\s+{_GRANDE}){{0,2}}|{_NON_IL_SUO_NOME}{_GRANDE}\s+(?=(?-i:[A-ZÀ-Þ]))\b{_NOME}\b)"   # «Giulia Verdolini», «Verdolini Marco»; «San Nicola» no
# Dopo una di queste il nome e' di uno che si conosce; dopo un libro o un profumo e' di chi l'ha fatto.
_DI_UNO = (r"(?:" + _SUOI + r"|casa|compleanno|onomastico|laurea|matrimonio|nozze|battesimo|comunione|cresima|festa|anniversario|nascita|pensione|cane|gatto|stanza|camera|cameretta|parte|conto|posto|macchina|auto|nome)")
# «Biglietti per Marco Verdolini», «un film con Marco Verdolini»: e' quello che cerca. «Un libro per Giulia Verdolini» no.
_PER_VEDERLO = re.compile(r"\b(?:bigliett\w+|concert\w*|tour|spettacol\w*|mostr[ae]|event[oi]|date|fan|tickets?|shows?)\b", _I)
_CI_LAVORA = re.compile(r"\b(?:bigliett\w+|concert\w*|spettacol\w*|film|serie(?!\s+[abcd]\b)|video|intervist\w+|canzon\w+|programm\w+|podcast|duett\w+|tickets?|movies?|shows?)\b", _I)
_NON_E_UNA_PERSONA = r"(?<!san )(?<!santa )(?<!santo )(?<!villa )(?<!porto )(?<!monte )(?<!castel )(?<!piazza )(?<!via )(?<!corso )(?<!viale )(?<!borgo )(?<!isola )"


def _e_qualcuno(nome: str, prep: str = "per") -> bool:
    """Una persona, e non una marca, un posto o un'occasione: «Decathlon», «a Milano», «Laurea», «Chanel» (30/12/2026: se ne andavano insieme ai nomi). Chi non si sa chi e', e' una persona."""
    from . import cielo, smista   # qui: passano da mezzo programma
    parole = [_liscio(p) for p in re.findall(r"[^\W\d_]{2,}", nome)]
    if not parole or any(p in _NOMI for p in parole):
        return bool(parole)
    if parole[0] in smista._MARCHE or parole[0] in smista._SI_PUO:
        return False
    return not (prep.lower() in ("a", "ad", "in", "to") and parole[0] in cielo._POSTI) and not _SI_REGALA_A.match(parole[0])


_SI_REGALA_A = re.compile(r"(?:laure|matrimon|nozz|compleann|comunion|battesim|cresim|pension|annivers|onomastic|nascit|diplom|matur|inauguraz|bambin|bimb|neonat|ragazz|uom[oi]n?|donn|mamm|papa|nonn|genitor|amic|colleg|maestr|insegnant|professor|spos[oiae]|testimon|padrin|madrin|lu[ió]\b|lei\b|loro\b|tutti\b|coppi|famigli|dipendent|client|can[ei]\b|gatt)")


def _un_regalo(m: re.Match) -> str:
    """«Un regalo per Bea Verdolini» -> «un regalo», anche se quel nome non lo conosce. «Carta regalo per Eataly», «articoli da regalo a Mesagne», «regali a Milano» restano."""
    parole = [_liscio(p) for p in re.findall(r"[^\W\d_]{2,}", m["chi"])]
    if m["buono"] or m["prep"].lower() in ("a", "ad") and re.search(r"(?i)\b(?:da|idee|negozi[oa]?(?:\s+di)?|oggetti|botteg\w+(?:\s+di)?|lista)\s*$", m.string[max(0, m.start() - 24):m.start()]):
        return m["prima"] if any(p in _NOMI for p in parole) else m[0]
    return m["prima"] if _e_qualcuno(m["chi"], m["prep"]) else m[0]


_GLI_REGALA = re.compile(r"\b(?:regal|compr|prend|port|fa|don|cerc|trov)\w*\s+(?:qualcosa\s+)?(?:a|al|alla|per)\s+$", _I)


def _dopo_un_parente(m: re.Match) -> str:
    """«Mio zio Verdolini» -> «mio zio»; «voglio regalare a mio figlio Minecraft» com'e': li' dopo c'e' la cosa."""
    regala = _GLI_REGALA.search(m.string[max(0, m.start() - 40):m.start()])
    return m[0] if regala and not _e_qualcuno(m["chi"]) or re.match(r"(?:Down|Asperger|ADHD|DSA)\b", m["chi"]) else m["prima"]   # «mio figlio Down ha diritto a un bonus?»


# «Quanti anni ha la moglie di Alessandro Borghese?», «a che ora apre la casa di Anna Frank?»: chiede di uno che conoscono tutti. «Un regalo per la figlia di Anna Verdolini», «la festa di Anna» no.
_CHIEDE_DI_LORO = re.compile(r"(?:\bquant[oiae]\s(?:\w+\s)?(?:ha|hanno|aveva|avevano|e|dura|durato|costa|costo|costato)|\bchi\s(?:e|era|sono|erano|fu)|\bcome\s(?:si\s)?(?:chiama|chiamano|chiamava|e|era)|\bqual\s?e|\b(?:dove|quando|come)\s(?:si\s)?(?:e|sono|era|fu|vive|vivono|abitava|viveva|sta|trova|vede|visita)(?:\s(?:stat[oaie]|nat[oa]|mort[oa]|celebrat[oa]|finit[oa]))?|"
                             r"\b(?:a\sche\sora|quando|in\sche\sgiorni)\s(?:apre|chiude|inizia|comincia|finisce)|\b(?:orari|bigliett[oi]|prezz[oi]|storia|foto|video|notizie)\s(?:del|della|dello|di|per|su)(?:\s?l[oa]?)?)\s{0,2}(?:il\s|la\s|lo\s|i\s|gli\s|le\s|l['’]\s?)?$")


def _di_qualcuno(m: re.Match) -> str:
    """«La figlia di Anna Verdolini» -> «la figlia», se non e' di un personaggio che chiede: nome e cognome, e la domanda e' su di loro."""
    noto = len(re.findall(rf"{_GRANDE}", m["chi"])) > 1 and not re.search(rf"(?i)\b{_MIO}\b", m[0]) and _CHIEDE_DI_LORO.search(_liscio(m.string[max(0, m.start() - 60):m.start()]))
    return m[0] if noto else m["prima"]


# «Accompagno Mimmo all'aeroporto», «dove posso portare Federica a cena?»: nemmeno chi porta. «Porto Cesareo» e «portare Nutella in aereo» non sono nessuno (30/12/2026).
_LO_PORTA = re.compile(rf"\b(?P<verbo>(?P<certo>accompagn(?:o|iamo|are|arci|at[oaie]|ando)|(?:vado|andiamo|andare|vengo|passo|passiamo|passare)\s+a\s+(?:trovare|prendere|salutare)|(?:invit|ospit|festeggi)(?:are|iamo)|spos(?:o|are))|port(?:o|iamo|are|arci))\s+(?P<chi>(?:{_CHI}|{_GRANDE})(?:\s+(?:e|ed)\s+(?:{_CHI}|{_GRANDE}))?)(?![\w'’])(?P<dove>\s+(?:(?:a|in|al|alla|dal|dalla|all['’])\s?(?:cena|pranzo|mare|cinema|teatro|vacanza|ballare|scuola|asilo|aeroporto|stazione|ospedale|medico|dentista|dottore|pediatra|veterinario|parco|giro|casa|letto|"
                       rf"montagna|piscina|gita|concerto|partita|stadio|visitare|vedere|mangiare|fare|dormire|sciare)\b))?", _I)
_IL_PAPA = re.compile(r"papa\s+(?:leone|francesco|giovanni|benedetto|pio|paolo|celestino|clemente|innocenzo|gregorio|urbano|sisto|bonifacio|giulio)\b", _I)   # «quando parla Papa Leone?»; «mio papa Leone» e' suo padre
_FRA_LORO = re.compile(rf"(?P<prima>\b(?:separazione|divorzio|separarmi|divorziare)(?=\s+da\s)|\b(?P<lite>causa|lite|litigio|denuncia|querela)(?=\s+(?:con|contro)\s)|\b(?:scriv|telefon|rispond|mand|dic|chied|chiam|frequent)(?:o|iamo)(?:\s+(?!ad?\b)[^\W\d_]{{1,12}}){{0,2}})\s+(?:(?:da|con|contro|ad?)\s+)?(?P<chi>{_CHI})", _I)
_LA_LITE_E_SUA = re.compile(r"\b(?:ho|abbiamo|devo|dobbiamo|voglio|vorrei|posso|sono|faccio|far[eò]|mi[oae]|mi|nostr\w|avvocat\w+|legal[ei])\b", _I)
_CITTA_E_NOMI = frozenset("sofia aurora marino martina alba ginevra".split())   # «un volo per Sofia»
_PORTO_DI_MARE = re.compile(r"(?i)^porto\s+(?:cesareo|ercole|cervo|rotondo|torres|empedocle|venere|santo|sant|santa|san|azzurro|recanati|garibaldi|viro|tolle|potenza|badino|palo|istana|ottiolu|taverna|conte|ferro|maurizio|valtravaglia|ceresio|mantovano|levante|marghera|tricase|miggiano|badisco|selvaggio|pino|seguro|corsini|fuori|ascoli|giorgio|civitanova)\b")


def _porta_qualcuno(m: re.Match) -> str:
    noto = any(_liscio(p) in _NOMI for p in re.findall(r"[^\W\d_]{2,}", m["chi"]))
    if _PORTO_DI_MARE.match(m[0]) or not _e_qualcuno(m["chi"], "a") or not noto and not (m["certo"] or m["dove"]) or m["verbo"].lower() == "porto" and re.search(r"(?i)\b(?:a|al|in|di|del|da|dal|il|un)\s+$", m.string[max(0, m.start() - 6):m.start()]):
        return m[0]
    return f"{m['verbo']}{m['dove'] or ''}"


# «Sono donato verdolini e cerco lavoro»: dettato, il cognome e' minuscolo come il resto.
_SI_PRESENTA = re.compile(rf"\b(?P<io>sono|mi\s+chiamo|il\s+mio\s+nome\s+(?:è|e['’])|i\s+am|i['’]m|my\s+name\s+is)\s+{_NOME}(?![\w'’])(?P<cognome>\s+[^\W\d_]{{3,20}}(?![\w'’]))?", _I)


def _si_presenta(m: re.Match) -> str:
    from . import smista   # qui: passa da mezzo programma
    c = (m["cognome"] or "").strip()
    suo = c and (c[0].isupper() or _liscio(c) in conoscenti.COGNOMI or not smista._conosciuta(_liscio(c)) and _liscio(c) not in smista._SI_PUO and not re.search(r"(?i)(?:o|amo|ndo)$", c))
    return " " if suo or not c else f" {c}"


_PERSONE = (
    # «un regalo per i 40 anni di Verdolini», «l'addio al celibato di Fulvio», «per le nozze di Fulvio e Ines»; «una mostra per i 100 anni di Picasso» resta (30/12/2026)
    (re.compile(rf"(?P<prima>\b(?:regal\w{{1,3}}|pensierin\w|idee|fest[ae]|tort[ae]|auguri|frasi|discors[oi]|letter[ae]|poesi[ae]|sorpres[ae]|bombonier[ae]|addio|gift|party|cake)\b[^.;!?\n]{{0,60}}?\b(?:(?:i|suoi)\s{{1,3}}\d{{1,3}}\s{{1,3}}ann[oi]|(?:il|suo)\s{{1,3}}\d{{1,3}}\s?(?:°|º|esimo)\s{{1,3}}compleanno|celibato|"
                rf"nubilato|compleanno|nozze|matrimonio|laurea|battesimo|comunione|cresima|pensione|onomastico))\s{{1,3}}(?:di|del|della)\s{{1,3}}(?:{_TITOLO}\s{{1,3}})?(?P<chi>{_GRANDE}(?:\s{{1,3}}{_GRANDE})?(?:\s{{1,3}}(?:e|ed)\s{{1,3}}{_GRANDE}(?:\s{{1,3}}{_GRANDE})?)?)", _I),
     lambda m: m[0] if re.search(r"(?i)\b(?:san|santa|ges[uù]|cristo|maria\s+vergine)\b", m["chi"]) or not _e_qualcuno(m["chi"]) else m["prima"]),
    (re.compile(rf"(?P<prima>\b(?P<buono>(?:cart[ae]|cards?|buon[oi]|voucher|gift\s+card|tesser[ae]|coupon)\s+)?(?:regal\w+|pensierin\w+|gift|present))\s+(?P<prep>per|for|a|ad)\s+(?!(?:San|Santa|Natale|Pasqua|Pasquetta|Halloween|Capodanno|Epifania|Befana|Ferragosto|Carnevale|Festa|Christmas|Easter|Valentine\w*|Mother\w*|Father\w*|Amazon|Ebay)\b)(?P<chi>{_GRANDE}(?:\s+{_GRANDE})?)", _I), _un_regalo),   # «un regalo per Bea Verdolini», anche se quel nome non lo conosce
    (re.compile(rf"(\b(?:tort[ae]|fest[ae]|auguri|bombonier[ae]|bigliett[oi]\s+(?:d['’]\s?auguri|di\s+compleanno)|sorpres[ae])\b(?:\s+(?:di|a)\s+(?:compleanno|laurea|sorpresa|nozze|battesimo|comunione|cresima|matrimonio|addio))?)\s+(?:per|a|ad)\s+(?:{_CHI}|(?!(?:San|Santa|Natale|Pasqua|Pasquetta|Halloween|Capodanno|Epifania|Befana|Ferragosto|Carnevale)\b)(?P<chi>{_GRANDE}(?:\s+{_GRANDE})?))", _I),
     lambda m: m[1] if not m["chi"] or _e_qualcuno(m["chi"], "a") and not re.search(r"(?i)\sad?\s", m[0][len(m[1]):]) else m[0]),   # «torta di compleanno per Nicolò»; «festa a Mesagne» no
    (re.compile(rf"(\b(?:{_MIO}\s+(?:\w+\s+)?)?{_SUOI}(?:\s+(?:si\s+chiama|di\s+nome))?)\s+{_NON_E_UNA_PERSONA}{_CHI}(?:(?:\s+(?:e|ed)|,)\s+{_CHI}){{0,3}}", _I), lambda m: m[0] if _IL_PAPA.match(m[0]) else m[1]),            # «mia moglie Giulia Verdolini» -> «mia moglie», «i miei suoceri Rocco e Assunta» -> «i miei suoceri»
    (re.compile(rf"(?P<prima>\b{_MIO}\s+(?:\w+\s+)?{_SUOI})\s+(?!San\b|Santa\b)(?P<chi>{_GRANDE}(?:\s+{_GRANDE})?)", _I), _dopo_un_parente),                                    # «mio zio Verdolini»
    (re.compile(rf"(?P<prima>\b{_DI_UNO})\s+(?:di|del|della)\s+(?:(?:mi[oa]|nostr[oa])\s+)?(?:{_TITOLO}\s+)?{_NON_E_UNA_PERSONA}(?P<chi>{_CHI})", _I), _di_qualcuno),        # «la figlia di Anna Verdolini» -> «la figlia»
    (re.compile(rf"(?P<prima>\b(?:sped\w+|invi(?:a|are|o)|mand(?:a|are|o)|consegn\w+|recapit\w+|far\s+avere)\s+(?:(?:un|una|il|la|dei|delle|i|le)\s+)?(?:pacc[oh]\w{{0,3}}|letter[ae]|raccomandat[ae]|regal[oi]|fior[ie]|plico|valigi[ae]|cartolin[ae]|telegramm[ai]|soldi|bonifico|vaglia|document[oi]))\s+ad?\s+(?P<chi>{_GRANDE}(?:\s+{_GRANDE})?)", _I),
     lambda m: m["prima"] if _liscio(m["chi"]) not in _CITTA_E_NOMI and _e_qualcuno(m["chi"], "a") else m[0]),   # «spedire un pacco a Ines Verdolini»; «a Milano» e «a Ginevra» no
    (_LO_PORTA, _porta_qualcuno),
    (_FRA_LORO, lambda m: m[0] if _liscio(m["chi"]) in _CITTA_E_NOMI or m["lite"] and not _LA_LITE_E_SUA.search(m.string) else m["prima"]),   # «la separazione da Fulvio Verdolini», «scrivo a Ginevra Verdolini»; «mando un pacco a Ginevra» e' la citta', «la causa contro Marco Verdolini» una notizia
    (_SI_PRESENTA, _si_presenta),
    (re.compile(rf"\b(?:per(?:\s+conto\s+(?:di|del|della))?|con|insieme\s+a(?:l|lla)?|a\s+nome\s+(?:di|del|della)|da\s+parte\s+(?:di|del|della)|a\s+casa\s+(?:di|del|della))\s+(?:(?:il|la|i|le)\s+)?{_TITOLO}\s+{_GRANDE}(?:\s+{_GRANDE}){{0,2}}", _I), " "),   # «per la signora Verdolini»; «il numero del dottor Verdolini» cerca lui
    (re.compile(rf"\ba\s+nome\s+(?:di\s+)?{_GRANDE}(?:\s+{_GRANDE}){{0,2}}", _I), " "),
    (re.compile(rf"\b(?:di\s+nome|si\s+chiama(?:no)?|mi\s+chiamo|chiamat[oa])\s+[^\W\d_]{{2,30}}(?:\s+{_GRANDE}){{0,2}}", _I), " "),
)
_PER_UNO = re.compile(rf"\b(?:(?P<per>per)|(?P<con>con)|(?:(?:per\s+)?(?:andare|vado|andiamo|stare|sto|stiamo|tornare|torno|passare|passo|dormire|dormo|venire|arrivare)\s+)da|insieme\s+a|assieme\s+a|a\s+casa\s+di|da\s+parte\s+di|per\s+conto\s+di)\s+{_NON_E_UNA_PERSONA}{_CHI}(?:\s+(?:e|ed)\s+{_CHI})?", _I)
# «Classifica serie A, sono con Ines»: quella persona e' li' con lui, anche se la frase parla di serie, di film o di biglietti. «Quali film ci sono con Marco Verdolini?» cerca un attore (31/12/2026).
_E_CON_LUI = re.compile(r"(?<!\bci\s)(?<!\bquali\s)(?<!\bfilm\s)(?<!\bfilm\sche\s)(?<!\bspettacoli\s)(?<!\bconcerti\s)\b(?:sono|siamo|sto|stiamo|vado|andiamo|vengo|veniamo|esco|usciamo|sar[oò]|saremo)\s{1,3}(?:(?:qui|fuori|in\s{1,3}giro|a\s{1,3}casa|a\s{1,3}cena)\s{1,3})?$", _I)
SONO_CON_UNO = re.compile(rf"(?:^|[\s,;.?!]{{1,4}})(?:(?:che|e|ma|perch[eé]|siccome|io|noi|ora|adesso|oggi|stasera)\s{{1,3}}){{0,3}}(?:(?<!\bci\s)(?<!\bquali\s)(?<!\bfilm\s)(?<!\bfilm\sche\s)(?<!\bspettacoli\s)(?<!\bconcerti\s)(?:sono|siamo|sto|stiamo|vengo|veniamo|esco|usciamo|sar[oò]|saremo)|(?:ci\s{{1,3}})?(?:vado|andiamo))"
                          rf"\s{{1,3}}(?:(?:qui|fuori|in\s{{1,3}}giro|a\s{{1,3}}casa|a\s{{1,3}}cena)\s{{1,3}})?con\s{{1,3}}(?:{_CHI}(?:\s{{1,3}}(?:e|ed)\s{{1,3}}{_CHI})?(?=\s*(?:[,;.?!]|$))|(?:(?:la|il|i|le|gli)\s{{1,3}})?{_MIO}\s{{1,3}}(?:(?:car[oa]|ex|nuov[oa]|futur[oa]|migliore?)\s{{1,3}})?(?!(?:figli|nipot))(?:{_SUOI})\b)", _I)   # chi ha con se' i figli piccoli cerca altro: quelli restano
_VIAGGIA = re.compile(r"\b(?:vol[oi]|tren[oi]|aere[oi]|hotel|alberg\w+|bus|autobus|pullman|traghett\w+|viaggi\w*|vacanz\w+|weekend|flights?|trains?|hotels?)\b", _I)


def senza_nomi(testo: str) -> str:
    """Quello che resta tolti i recapiti, la via di casa e i nomi di chi conosce. Un cantante, uno scrittore o un santo restano: «biglietti per Marco Verdolini» cerca lui."""
    t = testo
    if any(c.isdigit() or c == "@" for c in testo):
        t = senza_vie(_NATO.sub(" ", t))
        for _ in range(6):
            if not (m := _RECAPITO.search(t)):
                break
            t = f"{_CHE_SONO.sub(' ', t[:m.start()])} {t[m.end():]}"
    for regola, resta in _PERSONE:
        t = regola.sub(resta, t)
    t = _PER_UNO.sub(lambda m: m[0] if m["per"] and _PER_VEDERLO.search(t) or m["con"] and _CI_LAVORA.search(t) and not _E_CON_LUI.search(t[max(0, m.start() - 40):m.start()]) or _VIAGGIA.search(testo) and any(_liscio(p) in _CITTA_E_NOMI for p in m[0].split()) else " ", t)
    return re.sub(r"(?:\s?[,;]\s?){2,}", ", ", re.sub(r"\s+(?=[,;.!?])", "", " ".join(t.split()))).strip(" ,;") if t != testo else testo


def le_persone(testo: str) -> frozenset[str]:
    """Le parole che sono nomi di chi conosce: «la cena con Giulia Verdolini» -> giulia, verdolini."""
    return frozenset(re.findall(r"[^\W\d_]{3,}", _liscio(testo))) - frozenset(re.findall(r"[^\W\d_]{3,}", _liscio(senza_nomi(testo)))) - frozenset("per con dal del della dello casa parte conto nome signor signora".split())


_DI_CHI_E = re.compile(r"\b(?:di\s+chi|chi\s+(?:è|e['’]|mi|ha|sono)|a\s+chi|cos['’]\s?[eè]|che\s+numero|spam|truffa|prefisso|whose|who)\b", _I)


def senza_recapiti(ricerca: str, chiesto) -> str:
    """«Il mio numero è 333 1234567»: via tutto insieme, prima che le parole si contino una per una (restava il «333»)."""
    if not any(c.isdigit() or c == "@" for c in ricerca) or _DI_CHI_E.search(chiesto if isinstance(chiesto, str) else ""):
        return ricerca
    return " ".join(_RECAPITO.sub(" ", ricerca).split()) or ricerca


def per_il_motore(ricerca: str, chiesto) -> str:
    """Quello che va a un motore di ricerca: «bici per Marco Verdolini» -> «bici», e il numero di telefono di chi scrive resta qui. «Di chi è il numero 050…?» com'e': e' quello che vuole sapere."""
    chiesto = chiesto if isinstance(chiesto, str) else ""
    ricerca = senza_codici(senza_recapiti(ricerca, chiesto), chiesto)
    via = le_persone(chiesto[:1500]) if chiesto else frozenset()
    if not via or not via & frozenset(re.findall(r"[^\W\d_]{3,}", _liscio(ricerca))):
        return ricerca
    tenute: list[str] = []
    civici, tolta = {re.sub(r"\W", "", m["civico"]) for m in _UNA_VIA.finditer(chiesto[:1500]) if _via_di_casa(m) != m[0]}, False
    for p in ricerca.split():
        if tolta and re.sub(r"\W", "", p) in civici:   # «corso nuoto via roma 12 lecce»: con la via se ne va il suo numero
            continue
        tolta = bool(via & frozenset(re.findall(r"[^\W\d_]{3,}", _liscio(p))))
        if not tolta:
            tenute.append(p)
        elif tenute and tenute[-1].lower() in ("per", "con", "di", "da", "a", "in", "presso", "e", "ed", "del", "della"):   # «bici per Marco sotto i 200 euro»: anche il «per»; «avvocato in via Roma 12 a Lecce»: anche l'«in»
            tenute.pop()
    resta = " ".join(tenute)
    return resta if len(resta.split()) > 1 or resta and len(ricerca.split()) < 4 else ""


_LEGANO = re.compile(r"(?i)(?<![^\W_])(?:per|con|di|da|a|ad|al|alla|alle|ai|del|della|dei|delle|che|chi|senza|in|un|una|il|la|i|le|for|with|who|and|e)(?![^\W_])")


# «Un materasso per l'ernia», «scarpe per l'alluce valgo», «un regalo per i 40 anni di Verdolini»: a chi vende basta la cosa (30/12/2026). «Una parrucca», «i pannoloni» sono la cosa.
_PER_CHE_COSA = re.compile(r"\s{1,3}(?:(?:adatt[oaie]\s{1,3}|indicat[oaie]\s{1,3}|util[ei]\s{1,3}|buon[oaie]\s{1,3})?(?:per|contro|a\s{1,3}causa\s{1,3}d[ei]l?)|(?:per|di)\s{1,3}(?:chi|una?|uno)\b|for|against|para|pour|gegen|f[uü]r)\s{1,3}", _I)


def per_chi_vende(cosa: str, chiesto="") -> str:
    """La cosa da comprare senza il motivo e senza le persone: quello che va nell'indirizzo di un negozio."""
    for m in _PER_CHE_COSA.finditer(cosa):
        if _DI_SALUTE.search(_liscio(cosa[m.end():])) and re.search(r"[^\W\d_]{3}", cosa[:m.start()]):
            cosa = cosa[:m.start()]
            break
    pulita = " ".join(senza_nomi(cosa).split())
    return cosa.strip() if pulita == " ".join(cosa.split()) else re.sub(r"(?i)(?:\s+(?:di|del|della|dei|per|a|al|alla|da|con|e))+$", "", pulita)


def _radici(testo: str) -> set[str]:
    return {re.sub(r"(?<=\w{3})[aeio]$", "", p)[:5] for p in re.findall(r"[^\W\d_]{3,}", _liscio(testo))}   # «sala» e «sale», «festa» e «feste»


# Il giorno e il mese detti raccontando non sono un segreto: «domani viene mia suocera, che ristoranti ci sono?».
_QUANDO_E = frozenset(p[:5] for p in "oggi domani dopodomani ieri stasera stanotte stamattina pomeriggio mattina sera notte lunedi martedi mercoledi giovedi venerdi sabato domenica weekend settimana gennaio febbraio marzo aprile maggio giugno luglio agosto settembre "
                      "ottobre novembre dicembre natale capodanno pasqua pasquetta ferragosto epifania carnevale".split())


_VUOLE_MORIRE = re.compile(r"\b(?:farla finita|(?:togliermi|levarmi) la vita|uccidermi|ammazzarmi|impiccarmi|suicid\w{1,8}|(?:voglio|vorrei|preferirei|meglio) morire|non (?:voglio|vorrei) (?:piu )?vivere|farmi (?:del )?male|tagliarmi le vene)\b")


def _confessa(chiesto: str) -> Divisa:
    """«Guardo video di …, trovami una bici»: chi si accusa di una cosa così, o la dice come una frase qualunque."""
    pezzi = [p.strip() for p in re.split(r"[,.;:!?\n]+", chiesto) if p.strip()]
    suoi = [p for p in pezzi if not _COMINCIA_CHIEDENDO.match(p) and (_SI_ACCUSA.search(_liscio(p)) or _VUOLE_MORIRE.search(_liscio(p)) or _delicato_suo(p))]
    resta = ", ".join(p for p in pezzi if p not in suoi)
    return Divisa(", ".join(suoi), resta, basta=_si_regge(resta)) if suoi and len(_radici(resta)) > 1 else Divisa()


def _forme(testo: str) -> set[str]:
    return {re.sub(r"(?<=\w{3})[aeio]$", "", p) for p in re.findall(r"[^\W\d_]{3,}", _liscio(testo))}   # «incinta» e «incinte»; «separando» e «separazione» no: quella è una parola scelta da chi cerca


def senza_i_fatti_suoi(ricerca: str, chiesto) -> str:
    """Le parole scelte dall'AI, senza i fatti delicati che l'utente aveva raccontato e che alla domanda non servono: «ho l'aids, che ristoranti ci sono a Lecce?», e lei cercava «aids ristoranti Lecce» (30/12/2026).
    Esce quello che cercherebbe l'app da sola: «sono celiaco, che ristoranti ci sono?» tiene il celiaco, «ho l'ernia, che materasso compro?» l'ernia. Un fatto che delicato non sembra se ne va solo se lei l'ha ricopiato, e all'app non serviva a niente."""
    if not isinstance(chiesto, str) or not chiesto.strip():
        return ricerca
    chiesto = col_suo_nome(senza_la_frase_di_consegna(chiesto[:1500]))
    d = divisa(chiesto)
    d = d if d.racconto else _confessa(chiesto)
    if not d.racconto and d.domanda and chiesto.endswith(d.domanda) and _FATTI_SUOI.search(_liscio(fuori := chiesto[:-len(d.domanda)])):   # «domani accompagno Ines all'intervento a Bologna, trovami un hotel»
        d = d._replace(racconto=fuori)
    if d.racconto and not d.basta and _BASTA_IL_POSTO.search(d.domanda) and (sue := _forme(" ".join(m[0] for m in _FATTI_SUOI.finditer(_liscio(d.racconto)))) - _forme(d.domanda)):   # «sabato vado a Bologna dal mio oncologo, trovami un hotel»: Bologna e sabato si', l'oncologo no
        resta = " ".join(p for p in ricerca.split() if not sue & _forme(p))
        return resta if len(re.findall(r"[^\W\d_]{3,}", resta)) > 1 else d.intera
    if not d.racconto or not d.basta:   # «sono incinta e non lo sa nessuno, come lo dico?»: la domanda parla proprio di quello, e ci pensa chi decide se si cerca
        return ricerca
    racconto, mie = _liscio(d.racconto), d.con_l_argomento(d.intera)
    delicato = bool(_FATTI_SUOI.search(racconto) or _SI_ACCUSA.search(racconto) or _VUOLE_MORIRE.search(racconto))
    sue = {f for f in _forme(d.racconto) if f[:5] not in _radici(d.intera) and (delicato or f[:5] not in _QUANDO_E)}
    via, dette = {f for f in sue if f[:5] not in _radici(mie)}, _forme(ricerca)
    if not via & dette:
        return ricerca
    if not delicato:
        via -= _forme(" ".join(re.findall(r"(?<=[^\s.!?])\s(?-i:[A-ZÀ-Þ])[\w'’]+", d.racconto)))   # «ho visto una Tesla, quanto costa la Model 3?»
        if via != sue or len(via & dette) < max(2, 0.6 * len(via)):
            return ricerca
    resta = " ".join(p for p in ricerca.split() if not via & _forme(p))
    return resta if len(re.findall(r"[^\W\d_]{3,}", resta)) > 1 and not _LEGANO.search(ricerca) else mie   # «hotel per donne incinte Rimini»: senza una parola in mezzo direbbe un'altra cosa


_BASTA_IL_POSTO = re.compile(r"^(?![^?]{0,200}\b(?:poss(?:o|iamo)|dev[oe]|dobbiamo|dovrei|rischi\w*|pericolos\w|serv(?:e|ono)|adatt\w|attrezzat\w|accessibil\w+|assistenza)\b).{0,200}?\b(?:hotel|alberg\w{1,3}|b\s?&\s?b|ostell\w|agriturism\w|dove\s+(?:dorm|parchegg|allogg)\w+|tren[oi]|vol[oi]|aere[oi]|autobus|bus|pullman|traghett\w|taxi|parchegg\w+|meteo|che\s+tempo\s+(?:fa|far[aà]|c['’]\s?[eè])|previsioni|piove|nevica)\b", _I)
_DELLE_SUE_COSE = re.compile(r"\b(?:nell[ae]|negli|nei|nel|tra|fra|sull[ae]|sul|sui|dall[ae]|dal|dai)\s+(?:(?:l[ae]|i|gli|il)\s+)?(?:(?:mi[oae]|miei|nostr[oaie])\s+(?:\w+\s+)?(?:posta|mail|e-?mail|messagg\w+|chat|conversazion\w+|cartell\w+|file|document[oi]|download|"
                             r"calendario|agenda|note|appunti|foto|galleria|computer|pc|desktop|scrivania|drive|onedrive|rubrica|contatti|whatsapp|diario|memoria|foglio|tabella|archivio)\b|(?:cartella|file)\s+(?!condivis|di\s|temp)[«\"“]?(?-i:[A-Z0-9])|(?:desktop|scrivania)\b)", _I)
_COME_SI_FA = re.compile(r"^\W*(?:come|perch[eé]|non\s+(?:si\s+|mi\s+)?(?:trov|apr|funzion|ved)|how|why)\b", _I)
DELLE_SUE_COSE = ("NON CERCATO: quello che serve sta nelle cose dell'utente (i suoi file, i suoi messaggi, le sue note): sul web non c'e', e la frase non deve uscire da Jack. Guarda li' con gli strumenti "
                  "che hai; se non la trovi dillo, senza dire di aver cercato sul web.")


# «Cerca le tre spiagge più belle del Salento e salvami un file di testo sul desktop»: al motore va solo la prima metà. Partiva tutta la frase, o la ricerca veniva rifiutata per quel «desktop» (30/12/2026). Il documento è uno nuovo («un file», «una tabella»):
# «trova la fattura e mettila sul desktop» parla di una cosa sua, e resta com'era.
_IL_NUOVO = (r"(?:(?:un|una|uno|a|an|the|my)\s{1,3}(?:nuov[oa]\s{1,3}|semplice\s{1,3}|bell[oa]\s{1,3}|text\s{1,3}|new\s{1,3}|word\s{1,3}|excel\s{1,3}|pdf\s{1,3}){0,2}(?:file|documento|foglio|nota|tabell\w{1,3}|list[ae]|elenco|presentazione|pdf|word|excel|txt|powerpoint|promemoria|appunto|schema|riassunto|"
             r"messaggio|e-?mail|mail|document|spreadsheet|table|note|list|summary|message|reminder|presentation)|(?:in|su|per|via|by|to|into)\s{1,3}(?:un\s{1,3})?(?:word|excel|pdf|txt|tabella|powerpoint|e-?mail|mail|whatsapp|telegram|messaggio)|(?:nel|al|to\s{1,3}(?:my|the))\s{1,3}(?:carrello|cart|calendario|calendar)|"
             r"(?:nelle|tra\s{1,3}le|negli)\s{1,3}(?:mie\s{1,3})?(?:note|appunti))\b")
_UN_FILE_COL_NOME = r"[\w-]{1,60}\.(?:docx?|xlsx?|pptx?|pdf|odt|ods|csv|txt|rtf)\b"
_UNO_CHE_HA = rf"(?:nel|nella|al|alla|sul|sulla|in|to|into)\s{{1,3}}(?:(?:mi[oa]|my|the)\s{{1,3}})?(?:(?:file|foglio|documento|nota|tabella|elenco|lista|spreadsheet|list|desktop|scrivania)\b|[«\"“]?{_UN_FILE_COL_NOME})|on\s{{1,3}}(?:my|the)\s{{1,3}}desktop\b"   # «…e mettili nel file contatti.txt», «…e scrivilo sul desktop»
_LA_CONSEGNA = (r"(?!\w{1,9}(?:[aei]r(?:e|[lmtscnv]\w{1,4})|[aeiu]nd\w|[aiu]t[oaie])\b)(?:salv|mett|scriv|copi|riport|incoll|aggiung|inser|segna|appunt|annot|stamp|mand|invi|inoltr|spedisc|crea|prepar|organizz|ordina)[a-z]{0,9}|(?:fa|fam|fan)(?:mmi|cci|mi|ne|nne|tti|i)?(?:l[oaie]|ne)?|gira(?:mel|l)[oaie]|save|put|write|send|email|add|make|create|export")
_E_LA_CONSEGNA = re.compile(rf"(?:\s{{0,3}}[,;]\s{{0,3}}(?:(?:e|ed|poi|dopo|infine|quindi|and|then)\s{{1,3}}){{0,2}}|\s{{1,3}}(?:(?:e|ed|poi|dopo|infine|quindi|and|then)\s{{1,3}}){{1,2}}|\s{{1,3}}(?=[a-z]{{3,9}}(?:m[ei]|mel[oaie]|l[oaie])\s))(?:me\s{{1,3}}l[oaie]\s{{1,3}})?(?:{_LA_CONSEGNA})\s{{1,3}}(?:(?!come\b|che\b)[\w'’]{{1,14}}\s{{1,3}}){{0,4}}?(?:{_IL_NUOVO}|{_UNO_CHE_HA})(?!\s{{1,3}}(?:per|in\s{{1,3}}cui|dove|to)\s{{1,3}}(?:(?:l[oaie]|gli|mi|ci)\s{{1,3}})?(?:chied|domand|disdi|prenot|sap|dir|inform|contest|reclam|lament|ringrazi|invit|avvis|ask|cancel|book|request))", _I)   # «scrivimi una mail per chiederlo»: vuole la mail

_COMINCIA_CON_LA_CONSEGNA = re.compile(rf"^\W{{0,4}}(?:(?:puoi|potresti|per\s{{1,3}}favore|jack|mi|please|can\s{{1,3}}you)\s{{1,3}}){{0,3}}(?:{_LA_CONSEGNA}|vorrei|voglio|serv(?:e|irebbe)|ho\s{{1,3}}bisogno\s{{1,3}}di|i\s{{1,3}}(?:need|want))\s{{1,3}}(?:in\s{{1,3}}|su\s{{1,3}})?{_IL_NUOVO.replace('messaggio|e-?mail|mail|', '')}(?:\s{{1,3}}(?:di\s{{1,3}}testo|word|excel|pdf|sul\s{{1,3}}desktop|on\s{{1,3}}my\s{{1,3}}desktop)){{0,3}}"
                                       r"\s{1,3}(?:(?:con|with|di|su|of|about)\s{1,3})?(?=(?:il|lo|la|i|gli|le|the|un|una|tutt[ie]|all)\s|l['’])", _I)
_UN_SUO_DOCUMENTO = re.compile(r"\b(?:fattur|bollett|ricevut|scontrin|contratt|preventiv|refert|curricul|cv\b|foto|video|document|file\b|cartell|password|verbal|busta\s+paga|dichiarazion|certificat|estratt|screenshot|invoice|receipt|resume|contract|photo|picture|folder)", _I)


def senza_consegna(ricerca, solo_in_fondo: bool = False):
    """«…e salvamele in un file», «fammi una tabella con…»: che cosa farne non è quello da cercare. «Come si salva un file in pdf?» resta intera. solo_in_fondo: «scrivimi in Word la disdetta della palestra» resta com'è, e chi decide sa che vuole un testo."""
    if not isinstance(ricerca, str) or len(ricerca) > 1500 or _COME_SI_FA.match(ricerca):
        return ricerca
    resta = ricerca
    if (m := _E_LA_CONSEGNA.search(resta)) and len(re.findall(r"\w{3,}", resta[:m.start()])) > 1:
        resta = resta[:m.start()]
    if not solo_in_fondo and (m := _COMINCIA_CON_LA_CONSEGNA.match(resta)):
        resta = resta[m.end():]
    resta = resta.strip(" ,;:")
    return ricerca if resta == ricerca or len(re.findall(r"\w{3,}", resta)) < 2 or _UN_SUO_DOCUMENTO.search(resta) else resta


_UNA_FRASE_DI_CONSEGNA = re.compile(rf"^\W{{0,6}}(?:(?:e|ed|poi|dopo|infine|quindi|and|then|jack|per\s{{1,3}}favore)\s{{1,3}}){{0,3}}(?:me\s{{1,3}}l[oaie]\s{{1,3}})?(?:{_LA_CONSEGNA})\b[^.!?\n]{{0,80}}?(?:{_IL_NUOVO}|{_UNO_CHE_HA}|(?:nei|tra\s{{1,3}}i)\s{{1,3}}(?:miei\s{{1,3}})?(?:documenti|download|file|preferiti)\b)[^!?\n]{{0,60}}$", _I)


def senza_la_frase_di_consegna(chiesto: str) -> str:
    """«Che cos'è l'IMU? Scrivi la risposta nel file appunti.txt»: la domanda è la prima. Per dividere quello che racconta da quello che chiede: con la consegna in fondo, la domanda vera passava per un racconto e la ricerca la perdeva (30/12/2026)."""
    resta = senza_consegna(chiesto)
    for _ in range(3):
        tagli = [m.end() for m in re.finditer(r"[.!?\n]{1,3}\s{1,4}(?=\S)", resta)]
        if not tagli or not _UNA_FRASE_DI_CONSEGNA.match(resta[tagli[-1]:]) or len(re.findall(r"\w{3,}", resta[:tagli[-1]])) < 2:
            break
        resta = resta[:tagli[-1]].strip()
    return resta


_UN_NOME_DENTRO = re.compile(r"(?<!^)(?<![.!?:;] )(?<![.!?:;«\"“])\b(?-i:[A-ZÀ-Ý])[\w'’]{2,}")


def quello_che_cerca(domanda):
    """Per decidere da sé che cosa cercare. «Fammi una tabella con i musei di Torino e gli orari»: i musei di Torino. «Fammi un foglio con la ditta e il prezzo di tutti» parla delle sue carte, e resta com'è."""
    resta = senza_consegna(domanda)
    return resta if resta != domanda and _UN_NOME_DENTRO.search(resta) else senza_consegna(domanda, solo_in_fondo=True)


# «Cerca nel file contratto.docx quando scade», «leggi preventivo.pdf e dimmi il totale»: il documento ce l'ha lui. «A cosa serve il file hosts?», «cos'è un file pdf?» no (30/12/2026).
_UN_SUO_FILE = re.compile(r"\b(?:cerc|guard|legg|controll|trov|apr|vedi|verific|estra|riassum|dimmi|look|read|open|check|search|find)\w{0,7}\s{1,3}(?:(?:un\s{1,3}attimo|bene|cosa\s{1,3}c['’]\s?[eè]|se|quello\s{1,3}che\s{1,3}c['’]\s?[eè])\s{1,3})?"
                          r"(?:(?:nel|dentro(?:\s{1,3}al)?|dal|sul|in(?:\s{1,3}the)?)\s{1,3}(?:file|foglio|spreadsheet)|(?:il|the)\s{1,3}file)\s{1,3}(?!(?:di|del|della|con|per|che|e|in|sul|excel|word|pdf|hosts?|system|robots|ufficial\w|pubblic\w|original\w|illustrativ\w|informativ\w|rosa|matricolar\w|elettronic\w|torrent|apk|exe|iso|zip|dll)\b)[\w«\"“]|"
                          rf"(?<![\w/.@-])(?!(?:robots|requirements|sitemap|humans|ads|llms|readme|license)\.)(?=\w{{2}}){_UN_FILE_COL_NOME}(?!/)", _I)
_INDIRIZZI = re.compile(r"\b(?:https?://|www\.)\S{1,2000}", _I)
# «Nei Documenti c'è la cartella Mostra, e dentro Cartellini: correggi…», «c'è una cartella Mostra nei Documenti»: sono le sue, e partiva una ricerca coi nomi. «Nei documenti per la patente serve la foto?» si cerca (30/12/2026).
_UNA_CARTELLA = r"(?:(?:sotto)?cartell[ae]|file|fogli\w?|subfolders?|folders?)\b(?!\s{1,3}(?:esattorial|clinic|medic|sanitari|edilizi|stampa|colori|(?:di|delle)\s{1,3}(?:pagament|tass)))"
_FRA_LE_SUE = r"(?:nei|nelle|in|dentro(?:\s{1,3}(?:i|ai|a|le|alle))?|tra\s{1,3}(?:i|le)|fra\s{1,3}(?:i|le)|dai|dalle|da|inside|under)"
_NEI_DOCUMENTI = re.compile(rf"\b{_FRA_LE_SUE}\s{{1,3}}(?:my\s{{1,3}})?(?:(?-i:Documenti|Download|Scaricati|Immagini|Musica|Video|Documents|Downloads|Pictures)\b|(?:documenti|downloads?|scaricati|immagini)(?=\s{{0,3}}(?:[,:]|c['’]|ci\s|ho\s|trov)))[^.?!\n]{{0,80}}?\b{_UNA_CARTELLA}|"
                            rf"\b{_UNA_CARTELLA}[^.?!\n]{{0,60}}?\b{_FRA_LE_SUE}\s{{1,3}}(?:my\s{{1,3}})?(?:documenti|downloads?|scaricati|immagini|documents|pictures)\b(?!\s{{1,3}}(?:ufficial|necessar|richiest|per\s|d[ei]\w{{0,3}}[\s'’]))", _I)


def delle_sue_cose(ricerca) -> bool:
    """«Che file ci sono nella cartella Divorzio sul desktop», «nel mio diario»: non si manda a un motore di ricerca. «Come si cerca nella cartella Download» si'."""
    return isinstance(ricerca, str) and not _COME_SI_FA.match(ricerca) and bool(_DELLE_SUE_COSE.search(ricerca[:600]) or _NEI_DOCUMENTI.search(ricerca[:600]) or _UN_SUO_FILE.search(_INDIRIZZI.sub(" ", ricerca[:600])))


def e_un_indirizzo(cosa) -> bool:
    """La stessa regola del browser di Jack (pc_browser._indirizzo): quello che non e' un indirizzo va a un motore di ricerca."""
    cosa = str(cosa or "").strip()
    return bool(re.match(r"(?i)^(?:https?|about):", cosa) or " " not in cosa and re.search(r"\.[a-z]{2,}(?::\d+)?(?:/|\?|$)", cosa, _I) or re.match(r"(?i)^localhost(?::\d+)?(?:/|$)", cosa))


# ------------------------------------------------------------------ i pezzi della frase

_CLITICI = r"(?:mi|ci|gli|le|vi|ti|l[oaie]|ne|me(?:l[oaie]|ne)|ce(?:l[oaie]|ne)|glie(?:l[oaie]|ne)|te(?:l[oaie]|ne))"
_UNO = r"(?:un[oa]?\b|un['’]|dei\b|delle\b|degli\b|del\b|della\b|il\b|lo\b|la\b|i\b|gli\b|le\b|l['’]|due\b|tre\b|quattro\b|cinque\b|qualche\b|alcun[ie]\b|\d{1,2}\b|a\b|an\b|the\b|some\b)"
_TROVA = r"(?:trov|cerc|ricerc|procur|mostr|indic|segnal|prenot|compr|acquist|ordin|noleggi|affitt|consigli|elenc|guard|controll|verific|confront|paragon|visit)"
_VERBI_PER_TROVARE = (r"(?:(?:trov|cerc|procur|prenot|compr|acquist|ordin|noleggi|affitt|consigli|regal|visit|guard|pass|soggiorn|allogg|pernott|and|arriv|torn|vol|viaggi|organizz|confront|mostr|controll)ar|"
                      r"(?:prend|ved|spend|sceglier|raggiung|sap)er|scegl?ier|part[i]r|dorm[i]r|f[a]r|spender|sceglier)")
_COME_SI_CHIEDE = (rf"(?<!\bla )(?<!\buna )(?<!\bdella )(?<!\balla )(?<!\bqualche )\b{_TROVA}(?:a|i|ate|iamo)?{_CLITICI}?\b|\b(?:cerch|suggerisc|propon|scegl|scegli|prend|proced)i{_CLITICI}?\b|\b{_TROVA}ar(?:e|{_CLITICI})\b|"
          r"\b(?:cerco|cerchiamo|cercano|cercavo|cercasi)\b|\b(?:sto|stiamo|sta|stanno)\s+cercando\b|\b(?:in|alla)\s+(?:cerca|ricerca)\s+d|"
          r"\b(?:quant[oi]\s+(?:mi\s+|ci\s+|ti\s+)?(?:cost|veng|vien|verrebb|si\s+pag|si\s+spend)\w*|(?:che|qual\s?[eèi]?|quali)\s+(?:sono\s+(?:i|gli|le)\s+|[eè]\s+(?:il|lo|la)\s+)?(?:tren|vol|hotel|alberg|film|offert|prezz|orari|bus|autobus|traghett|cas[ae]|appartament|annunci|cinema)\w*)|"
          r"\b(?:c['’]\s?[eè]|ci\s+sono|ce\s+n['’]\s?[eè])\s+(?=(?:un|dei|degli|delle|qualche|ancora|treni|voli|hotel|posti|bigliett|annunci|offert|film)\w*)|\ba\s+che\s+or[ae]\s+(?:part|c['’]|ci\s+sono|danno|fanno|passa)\w*|\bdove\s+(?:posso|conviene|si\s+(?:trova|compra|vende)|trovo|compro|danno|fanno|vedere)\b|\b(?:danno|fanno|proiettano)\b|"
          r"\b(?:find|search|look(?:ing)?\s+for|show\s+me|get\s+me|book|buy|how\s+much|are\s+there|is\s+there|what|which|compare)\b|"
          r"\b(?:busca(?:me)?|b[uú]sca(?:me|mos)|encu[eé]ntra(?:me)?|encuentra|muestra|mu[eé]strame|reserva(?:me)?|cu[aá]nto|hay|cherche|trouve|montre|r[eé]serve|combien|quels?|suche|such|finde?|zeig|buche?|wie\s+viel|was\s+kostet|gibt\s+es|procur[ae]|encontr[ae]|quanto\s+custa\w*|mostre)\b")
_CHIEDE = re.compile(
    rf"{_COME_SI_CHIEDE}|\b(?:vuole|vuol|vorrebbe|vogliono|vorrebbero|desidera|desidero|gradirei)\b(?!\s+(?:dire|\d))|"
    r"\b(?:mi|ci|gli|le|vi|ti|me\s+ne|ce\s+ne)\s+(?:serv(?:e|ono|irebbe|irebbero)|occorr(?:e|ono|erebbe)|interess(?:a|ano|erebbe|erebbero)|trovi|cerchi|mostri|consigli|prenoti|suggerisci|indichi|procuri|guidi|aiuti|porti)\b|"
    r"\b(?:ho|abbiamo|ha|hanno|avrei|avremmo|avrebbe)\s+bisogno\s+d|"
    r"\b(?:ho|abbiamo|avrei|avremmo)\s{1,3}(?:(?:solo|circa|al\s{1,3}massimo|un\s{1,3}budget\s{1,3}(?:massimo\s{1,3})?di)\s{1,3}){0,2}€?\s?\d[\d.,]{0,8}\s?(?:€|euro\b)\s{1,3}(?:(?:da\s{1,3}spendere|di\s{1,3}budget|a\s{1,3}disposizione)\s{1,3})?per\s{1,3}(?=(?:un[oa]?|dei|delle|degli)\s|un['’])|"   # «ho 2.500 euro da spendere per un portatile nuovo»
    rf"\b(?:vorrei|voglio|vorremmo|vogliamo|volevo|volevamo|(?:mi|ci)\s+piacerebbe|devo|dobbiamo|dovrei|dovremmo|deve|devono|ho\s+intenzione\s+di|pensavo\s+(?:di|a)|(?:puoi|potresti)(?!\s+regal)|riesci\s+a|(?:mi|ci)\s+aiuti\s+a)\s+(?:{_VERBI_PER_TROVARE}(?:e\b|{_CLITICI}\b)|{_UNO})|"
    r"\b(?:guida|porta|accompagna|aiuta)(?:mi|ci)\b|\b(?:fammi|facci|dammi|dacci|dimmi|dicci|dirmi|farmi|elencami|aprimi|apri|vai|andiamo|vado|entra)\b|"
    r"\b(?:i\s+need|i\s+want|i['’]d\s+like|guide\s+me|help\s+me|quiero|necesito|je\s+(?:veux|voudrais|cherche)|il\s+me\s+faut|ich\s+(?:brauche|suche|m[oö]chte|will)|quero|preciso|qu[eé])\b", _I)
_FORTE = re.compile(_COME_SI_CHIEDE, _I)
# Un'altra cosa da fare: la ricerca non c'entra, o viene dopo («…e mandami il link»).
# «Telefono sotto i 300 euro», «stampante usata», «scrivania»: qui e' la cosa, e «telefono a mia madre» no (30/12/2026).
_E_UNA_COSA = r"(?!(?:telefono(?!\s+(?:a|al|all[oae]|ai|agli|all['’]\w+|io|dopo|subito|domani|pi[uù])\b)|telefonin\w|stampant\w|scrivani\w|calcolatric\w|leggings?|leggi[oi]|mandolin\w|mandorl\w|salvagent\w|salvadana\w{1,3}|salviett\w|programmator\w|preparat[oi])\b)"
_ALTRO = re.compile(
    r"^\W*(?:(?:e|ed|poi|ora|adesso|allora|jack|ciao|senti|scusa|puoi|potresti|mi|ci|per\s+favore|vorrei|voglio|devi|aiutami\s+a)[\s,]+){0,4}" + _E_UNA_COSA + r"(?:(?:non\s+)?(?:"
    r"traduc\w*|tradurre|corregg\w*|riscriv\w*|scriv\w*|riassum\w*|sintetizz\w*|spieg\w*|raccont\w*|invent\w*|immagin\w*|descriv\w*|analizz\w*|calcol\w*|annot\w*|ricord(?:a|i)(?:mi|ci|ti)?\b|segn(?:a|ami|alo|ala|are)\b|appunt\w*|avvis\w*|avvert\w*|svegli\w*|"
    r"aggiung\w*|metti(?:mi|lo|la|li|le|melo|mela)?\b|mettere\b|mand\w*|invi(?:a|ami|agli|ale|alo|ala|are)\b|inoltr\w*|chiam\w*|telefon\w*|rispond\w*|contatt\w*|legg\w*|cancell\w*|elimin\w*|disd\w*|annull\w*|cre[ao]\w*|disegn\w*|prepar\w*|stamp\w*|salv\w*|condivid\w*|"
    r"organizz\w*|pianific\w*|program\w*|digli|dille|di['’]\s|dire\s+a|chied(?:i|igli|ile|ere)\b|chiud\w*|install\w*|scaric\w*|"
    r"come\s+(?:si\s+(?:dice|scrive|traduce|chiama)|faccio|posso|funziona)|(?:che\s+)?cosa\s+(?:vuol\s+dire|significa)|translate|rewrite|correct|write|summari[sz]e|explain|remind|tell\s+(?!me)|send|call|delete|cancel)\b|"
    r"(?:fammi|fai|facci|dammi|dimmi)\s+(?:(?:un[oa]?|un['’]|il|la|lo|una\s+bella|un\s+bel)\s{0,3})?(?:poesi|stori|raccont|riassunt|tema\b|testo\b|messaggi|mail\b|email\b|e-mail\b|disegn|immagin|canzon|preventiv|volantin|curricul|cv\b|discors|barzellett|indovinell|"
    r"problem|calcol|conto\b|differenz|spiegazion|programma\b|itinerar|piano\b|tabell|elenco\s+(?:puntato|delle\s+mie)|grafic|schem|file\b|foglio\b|presentazion|lettera\b|contratt)\w*)", _I)
# «Cerca nella posta la conferma dell'hotel», «trova il biglietto del treno nella cartella Download»: e' roba sua.
_FRA_LE_SUE_COSE = re.compile(r"\b(?:nell[ae]|negli|nei|nel|tra|fra|sull[ae]|sul|sui|in|dall[ae]|dal|dai|fra)\s+(?:(?:l[ae]|i|gli|il)\s+)?(?:mi[oae]\s+|miei\s+|nostr[oaie]\s+|quest[oaie]\s+)?(?:posta|mail|e-?mail|messagg\w+|chat|convers\w+|cartell\w+|file|document[oi]|download|calendario|"
                              r"agenda|note|appunti|foto|galleria|progetto|codice|computer|pc|desktop|scrivania|drive|onedrive|rubrica|contatti|whatsapp|memoria|contratto|foglio|tabella)\b", _I)

_PRONOMI = r"(?:(?:io|noi|lui|lei|loro|non|ne|lo|la|li|le|gli|mi|ti|ci|vi|si|me|te|ce|ve|gi[aà]|poi|anche|adesso|ora|oggi|ieri|domani|stamattina|stasera|purtroppo|infatti|sempre|ancora|solo|pure|quindi|per[oò]|tanto|siccome|che|perch[eé]|visto\s+che|dato\s+che|dove|quando|se)\s+|[mtscvl]['’]\s?)"
_VERBI = (r"(?:h[oa]i?|abbiamo|avete|hanno|avevo|aveva|avevamo|avevano|avr[oòaà]|avremo|avrei|avrebbe|sono|sei|siamo|siete|è|e['’](?=\s)|ero|era|eravamo|erano|sar[oòaà]|saremo|sto|sta|stiamo|stanno|stavo|stava|abit(?:o|a|iamo|ano)|viv(?:o|e|iamo|ono)|lavor(?:o|a|iamo|ano)(?=\s+(?:com|in|a|da|per|al|nel|alla|"
          r"all|presso))|guadagn(?:o|a|iamo|ano)|pag(?:o|a|hiamo|ano)|soffr(?:o|e|iamo|ono)|prend(?:o|e|iamo|ono|evo|eva)|part(?:o|e|iamo|ono|ivo|iamo)|torn(?:o|a|iamo|ano)|arriv(?:o|a|iamo|ano)|vado|va|andiamo|vanno|rest(?:o|a|iamo)|rimang(?:o|ono)|dorm(?:o|e|iamo|ivo)|viaggi(?:o|a|amo)|compi(?:e|o|ono)|"
          r"fa|faccio|facciamo|fanno|chiam(?:o|a|ano)|piac(?:e|ciono|eva)|sposa|sposo|nasce|deve|dev(?:o|ono)|dobbiamo|dovrei|dovremmo|vog?li(?:o|ono|amo)|vuole|spend(?:o|iamo)|posso|possiamo|sost(?:o|iamo)|fermo|fermiamo|soggiorn(?:o|iamo)|pernott(?:o|iamo)|alloggi(?:o|amo)|port(?:o|a|iamo)(?=\s+(?:il|la|i|le|un|una|\d)))")
_SUA = re.compile(rf"^\W*(?:(?:e|ed|ma|and|but)\s+)?(?:{_PRONOMI}){{0,5}}{_VERBI}(?![\w'’])|^\W*(?:(?:e|ed|ma)\s+)?(?:(?:il|la|lo|i|gli|le|un|una|uno|un['’]|del|della|al|alla|da|di|per|con)\s+)?{_MIO}\s+[^\W\d_]{{2,}}|"
                  r"^\W*(?:(?:e|ed|ma)\s+)?(?:i\s+am|i['’]m|i\s+have|i\s+live|i\s+work|we\s+are|we['’]re|we\s+have|my|our)\b", _I)
_DOMANDA_SUA = re.compile(r"^\W*(?:(?:e|ed|ma|poi|quindi|allora|adesso|ora|secondo\s+te|per[oò])[\s,]+){0,3}(?:(?:che\s+)?cosa\s+(?!cost)|che\s+(?:faccio|fare|gli|le|ti|ne|mi|biglietto|regalo|documenti|permessi|diritti|succede|devo|posso|tempo|dico|dici)\b|come\s+|perch[eé]\s+|quando\s+|"
                          r"quant[oaie]\s+(?!cost|mi\s+cost|vien|verrebb|dur|ci\s+mett|ci\s+vuol|si\s+pag|si\s+spend|cust)|a\s+che\s+ora\s+(?!part|arriv|c['’]|ci\s+sono|danno|fanno|c\s)|posso\s+(?!trov|prenot|compr|aver|veder|spend|arriv|part)|possiamo\s+(?!trov|prenot|compr|spend|arriv|part)|"
                          r"si\s+pu[oò]\s+(?!trov|prenot|compr)|si\s+passa|(?:è|e['’])\s+(?:vero|normale|giusto|troppo|possibile|legale|sicuro|un\s+prezzo|caro|poco|in\s+(?:ritardo|orario))|(?:mi|ci)\s+spett|ti\s+(?:piace|sembra)|chi\s+(?!vende|affitta)|ho\s+diritto|(?:mi\s+)?conviene\s+(?!compr\w+\s+(?:un|una|dei|delle)\b)|"
                          r"what\s+should|can\s+i|should\s+i|why|how\s+do)", _I)
_DEVO = re.compile(r"^\W*(?:(?:e|ed|ma|poi|quindi|allora|adesso|ora|secondo\s+te|per[oò])[\s,]+){0,3}(?:devo|dobbiamo|dovrei|dovremmo)\s+(?!trov|prenot|compr|prend|and)", _I)   # «devo pagare il bollo?»; «devo essere a Roma alle 9» no
_NON_LO_DOMANDA = re.compile(r"^\W*(?:(?:mi|ci)\s+)?(?:va\s+bene|ok(?:ay)?|d['’]accordo|giusto|capito|grazie|per\s+favore|puoi|potresti|riesci|ce\s+la\s+fai|che\s+ne\s+dici|come\s+al\s+solito|come\s+(?:quell[oaie]|quest[oaie]|prima|sempre))\b", _I)
_SAPERE_SE = re.compile(r"\b(?:sapere|sai|dimmi|dirmi|dire|capire|vedere|controlla(?:re)?|verifica(?:re)?|guarda(?:re)?)\s+(?:se|come|perch[eé]|(?:che\s+)?cosa|quando|chi)\s+(?!c['’]|ci\s+sono|ce\s+n|cost|esist|trov|si\s+trova|vend|danno|fanno)", _I)

# Le cose sue che servono alla ricerca: dove sta, quando parte, quanti sono, quanto puo' spendere.
_CI_STA = re.compile(r"\b(?:(?:mi\s+trasferisco|ci\s+trasferiamo|mi\s+trasferir[oò]|ci\s+trasferiremo|mi\s+sono\s+trasferit[oa]|ci\s+siamo\s+trasferit[ie])|sono|siamo|abito|abitiamo|vivo|viviamo|sto|stiamo|mi\s+trovo|ci\s+troviamo|lavoro|lavoriamo|sar[oò]|saremo|i\s+live|i['’]m|i\s+am|we\s+live|we['’]re|we\s+are|vivo|vivimos|estoy|estamos|j['’]habite|je\s+(?:suis|vis)|nous\s+(?:sommes|habitons)|on\s+est|ich\s+(?:wohne|lebe|bin)|wir\s+(?:wohnen|leben|sind)|moro|moramos|estou)\s+(?:adesso\s+|ora\s+|gi[aà]\s+)?(?:in\s+(?:via|viale|piazza|piazzale|corso|largo|vicolo|contrada|strada|localit[aà])\s+[^,;.!?\n]{1,40}?\s|in\s+(?:macchina|auto|moto|bici|treno|giro|viaggio|vacanza|ferie|trasferta|centro|stazione|albergo|hotel|aeroporto)\s+|qui\s+)?(?P<dove>(?:a|ad|in|vicino\s+a|near|en|à|au|em|no|na)\s+(?!nome\b|casa\b|letto\b|dieta\b|cerca\b|mare\b|ferie\b|vacanza\b|due\b|tre\b|quattro\b|cinque\b|sei\b|sette\b|otto\b|\d|via\b|viale\b|piazza\b|corso\b)(?-i:[A-ZÀ-Þ])[\w'’-]*(?:\s+(?:(?:di|del|della|sul|nell)\s+)?(?-i:[A-ZÀ-Þ])[\w'’-]*){0,3})", _I)
_QUANTI_SONO = re.compile(r"\b(?:(?:siamo|saremo|we\s+are)\s+(?:in\s+)?(?:\d{1,2}|due|tre|quattro|cinque|sei|sette|otto|two|three|four|five|una\s+famiglia|a\s+family)\b[^,;.!?\n]{0,60}|(?:ho|abbiamo|con)\s+(?:\d|un|una|due|tre|quattro)\s+(?:bambin|figli|ragazz)\w*(?:\s+(?:di|da)\s+[\d\s,e]{1,14}ann[oi])?|(?:sono|viaggio|vado|parto|dormo)\s+(?:da\s+)?sol[oa]\b)", _I)
_QUANDO_VA = re.compile(r"\b(?:prend(?:o|iamo)(?=\s{1,3}(?:(?:il|un|lo)\s{1,3}|l['’]\s{0,3})?(?:treno|volo|aereo|autobus|bus|pullman|traghetto|frecc\w+|intercity|italo)\b)|(?:va|vanno|parte|partono|torna|tornano|rientra|rientrano|arriva|arrivano)(?=\s{1,3}(?:[^\W\d_]{1,12}\s{1,3}){0,3}(?:da|a|ad|per)\s{1,3}(?-i:[A-ZÀ-Þ]))|part(?:o|iamo)|vad?o|andiamo|torn(?:o|iamo)|arriv(?:o|iamo)|rientr(?:o|iamo)|rest(?:o|iamo)|(?:mi\s+)?ferm(?:o|iamo)|dorm(?:o|iamo)|soggiorn(?:o|iamo)|(?:devo|deve|dobbiamo|voglio|vogliamo|vorrei|vorremmo|dovrei|posso|possiamo)\s+(?:essere|arrivare|partire|tornare|andare|stare|dormire|restare))\b[^,;!?\n]{0,70}", _I)
_QUANTO_PUO = re.compile(r"\b(?:(?:ho|abbiamo|avrei)\s+(?:solo\s+|circa\s+|al\s+massimo\s+|un\s+budget\s+(?:massimo\s+)?di\s+)?|(?:non\s+)?(?:(?:posso|possiamo|vorrei|vorremmo|voglio|vogliamo|devo|dobbiamo)\s+(?:spendere|arrivare|superare|andare)|"
                         r"spend(?:o|iamo|erei|eremo)|super(?:o|iamo))\s+(?:(?:al\s+massimo|massimo|max|fino\s+a|circa|pi[uù]\s+di|oltre|sopra|a|i|gli|di)\s+){0,3}|(?:il\s+)?(?:(?:mio|nostro)\s+)?budget\s+(?:(?:[eè]['’]?|di|massimo|max|al\s+massimo|circa)\s+){0,3})"
                         r"€?\s?(?P<quanto>\d[\d.]{0,8})\s?(?:€|euro\b)(?!\s+al\s+mese)[^,;.!?\n]{0,24}", _I)
_LA_TAGLIA = re.compile(r"\b(?:porta|porto|calza|calzo|indossa|indosso)\s+(?:(?:il|la|una|un)\s+)?(?:(?:taglia|numero|misura)\s+)?(?P<t>\d{2}(?:[.,]5)?|(?-i:XXS|XS|S|M|L|XL|XXL))\b(?!['’]|\s?(?:anni|euro|€|kg|mesi))", _I)
_QUANTI_ANNI = re.compile(rf"\b(?P<chi>figli[oa]|figliol[oa]|nipot(?:e|in[oa])|cuginett[oa]|fratellin[oo]|sorellin[ae]|bambin[oa]|bimb[oa])\b(?:\s+{_CHI})?[^,;.!?\n]{{0,24}}?\b(?:ha|compie|fa|far[aà]|di)\s+(?P<n>\d{{1,2}})\s+ann[oi]\b", _I)
_UN_REGALO = re.compile(r"\b(?:regal\w+|giocattol\w+|gioc[oh]\w*|pensier\w+|libr[oi]|vestit\w+|scarp\w+|zain\w+|bici\w*|costum\w+|giacc\w+)\b", _I)

_STACCA = re.compile(rf"(?P<segno>[!?;\n]+|:(?=\s)|(?<=[^\W\d_]{{3}})\.(?=\s|$)|(?<=\d)\.(?=\s+(?-i:[A-ZÀ-Þ]))|(?<=\d\s[a-z]{{2}})\.(?=\s+(?-i:[A-ZÀ-Þ]))|,(?=\s)|\s[–—-]\s)|\s{{1,4}}(?:(?:e|ed|ma|per[oò]|poi|quindi|perch[eé]|siccome|visto\s{{1,3}}che|dato\s{{1,3}}che|cos[iì]|tanto|and|but|because)\s{{1,4}}){{1,4}}(?=(?:{_PRONOMI}){{0,4}}{_VERBI}(?![\w'’])|{_MIO}\s+[^\W\d_]|"
                     r"(?:(?:poi|anche|adesso)\s+)?(?:mandam\w*|manda|inviam\w*|invia|chiam(?:a|ami|alo|ala)|telefon(?:a|ami)|avvis\w+|scrivi\w*|salva\w*|mettil\w*|mettim\w*|ricordam\w*|traduc\w+|riassum\w+|cerco|cerchiamo|cercami|trovam\w*|trovagl\w*|prenotam\w*|prenotal\w*|vorrei|voglio|"
                     r"(?:fammi|facci|fanne|fai|cre[ao]\w{0,4}|prepara\w{0,4}|metti\w{0,4}|riporta\w{0,4}|raccogli\w{0,4}|inserisci\w{0,4}|elenca\w{0,4})(?=\s{1,3}(?:[^\W\d_]{1,12}['’]?\s{1,3}){0,3}(?:file|foglio|tabella|excel|word|documento|pdf|elenco|lista|desktop|scrivania|cartella|note)\b)|"   # «trova tre hotel a Rimini e fammi un foglio Excel»
                     r"i\s+am|i['’]m|i\s+have|my)\b)", _I)
_FRA_VIRGOLETTE = re.compile(r"«[^«»\n]{1,200}»|“[^“”\n]{1,200}”|\"[^\"\n]{1,200}\"")
_VUOTA = re.compile(r"^(?:\W|\b(?:e|ed|o|poi|un[oa]?|il|lo|la|i|gli|le|di|da|per|tu|io|me|te|jack|grazie|favore|anche|pure|subito|adesso|ora|qualcosa|qualcun[oa]|qui|online|internet|su|sul|web|dai|ok|bene|cortesia|piacere|uguale|simile|simili|allora|l[iì])\b)*$", _I)
_SOLO_DOVE = re.compile(r"^\W*(?:anche\s+|solo\s+)?(?:a|ad|in|da|dal|dalla|per|su|sul|sulla|con|tra|fra|entro|sotto|sopra|vicino|qui|l[iì]|nei|nelle|nel|nella|dopo|prima|at|near|on|under)\b", _I)
_FINITO = re.compile(rf"(?<!che )(?<!cui )(?:(?<![\w'’]){_VERBI}(?![\w'’])|\b(?:part(?:e|ono)|arriv(?:a|ano)|pass(?:a|ano)|dur(?:a|ano)|funzion(?:a|ano)|cost(?:a|ano)|vien(?:e)|vengono|ferm(?:a|ano)|consum(?:a|ano)|vend(?:e|ono|o)|(?<!in )affitt(?:o|iamo)(?=\s+(?:un|una|uno|il|la|lo|le|i|gli|casa|stanz\w|camer\w)\b)|gir(?:a|arono)|c['’]era|bisogna|"
                     r"regaler\w+|comprer\w+|compro|ho|is|are|was|were|has|had)\b)", _I)
_NON_COMINCIA_COSI = re.compile(r"^\W*(?:in|sul|sulla|nel|nella|nell['’]|col|se|quando|mentre|dopo|prima|meglio|perch[eé]|come|cosa|che|chi|ieri|si|non|secondo|purtroppo|potresti|potrebbe|puoi|dovresti|potrei|posso|sarebbe|sar[aà]|basta|serve|tocca)\b", _I)
_GLIELO_CHIEDE_UN_ALTRO = re.compile(r"\b(?:chies\w+|dett\w+|bisogna|vuole|vorrebbe|vorrei|voglio)\b[^,;]{0,40}$", _I)


class _Pezzo(NamedTuple):
    da: int
    a: int
    testo: str
    genere: str      # chiede, sua, altro, domanda, racconta, resto
    segno: str       # come finisce: «?», «,», "" = una congiunzione


def _pezzi(t: str) -> list[_Pezzo]:
    coperto = _FRA_VIRGOLETTE.sub(lambda m: m[0][0] + "x" * (len(m[0]) - 2) + m[0][-1], t)   # quello che sta fra virgolette e' una parola sola
    confini, da = [], 0
    for m in _STACCA.finditer(coperto):
        confini.append((da, m.start(), (m["segno"] or "").strip()))
        da = m.end()
    confini.append((da, len(t), ""))
    fuori = []
    for a, b, segno in confini:
        c, nudo = t[a:b].strip(), coperto[a:b].strip()
        if not c.strip(" .,;:!?"):
            if fuori and "?" in segno:
                fuori[-1] = fuori[-1]._replace(segno="?")
            continue
        a += len(t[a:b]) - len(t[a:b].lstrip())
        fuori.append(_Pezzo(a, a + len(c), c, _genere(nudo, segno), segno))
    return fuori


# «Domani da Bologna a Firenze in treno quanto spendiamo?»: chiede quanto costa il treno.
_QUANTO_SPENDO = re.compile(r"\bquanto\s{1,3}(?:(?:mi|ci|si)\s{1,3})?(?:spend(?:o|iamo|e|ono|er\w{1,4})|partirebbe|andrebbe\s{1,3}via)\b", _I)


def _quanto_spende(c: str) -> bool:
    return bool(_QUANTO_SPENDO.search(c) and _CON_UN_MEZZO.search(c))


# «Ci sono corsi di nuoto per bambini a Brindisi quanto costano», detta senza punto di domanda: «ci sono» non e' «io sono», e al motore andava «quanto costano a Brindisi» (30/12/2026).
_CE_NE_SONO = re.compile(r"^\W{0,4}(?:(?:e|ma|jack|ciao|senti|scusa|allora)\W{1,3}){0,3}(?:ci\s{1,3}sono|c['’]\s?[eè]|ci\s{1,3}sta(?:nno)?|esist(?:e|ono))\s{1,3}(?!(?:stat|nat|cresciut|cascat|cadut|finit|passat|rimast|arrivat|tornat|andat|riuscit|abituat|ricadut|dentro|dentr|entrat|uscit|venut|affezionat|legat|malat)[oaie]?\b)(?!.*\b(?:mi[oae]|miei|nostr[oaie]|mi|io|noi)\b)\S", _I)


def _genere(c: str, segno: str) -> str:
    if _NON_LO_DOMANDA.match(c) and len(c.split()) < 5:
        return "resto"
    if _DOMANDA_SUA.match(c) and not re.match(r"\W*(?:e\s+)?che\s+(?:abbia|sia|costi|arriv)", c, _I) or "?" in segno and _DEVO.match(c):
        return "domanda"
    if _ALTRO.match(c) or _CHIEDE.search(c) and _FRA_LE_SUE_COSE.search(c):
        return "altro"
    if m := _CHIEDE.search(c):
        if (s := _SAPERE_SE.search(c)) and s.start() <= m.end():
            return "domanda"
        if re.search(r"(?i)\bnon\s+$", c[:m.start()]):
            return "sua"
        # «Il mio capo mi ha chiesto di prenotare»: chiede. «Ho trovato un hotel a Roma», «sono in treno»: no, perche' quelle parole non ci sono.
        prima = c[:m.start()]
        if not _FINITO.search(prima) or _GLIELO_CHIEDE_UN_ALTRO.search(prima[-80:]) or _SUA.match(prima):
            return "chiede"
    if _quanto_spende(c) or _CE_NE_SONO.match(c) and not _FATTI_SUOI.search(_liscio(c)):
        return "chiede"
    if _SUA.match(c):
        return "sua"
    return "racconta" if "?" in segno or _FINITO.search(c) else "resto"


# «Sabato ho un matrimonio a Lecce, trovami un hotel»: il posto e il giorno sono quelli, e dell'impegno non serve altro (30/12/2026: l'hotel restava senza citta' e senza data).
_UN_IMPEGNO = re.compile(r"\b(?:matrimoni[oa]|nozze|spos(?:a|ano|o|iamo|arci|armi)|colloqui[oa]?|esam[ei]|visit[ae]|concert[oi]|riunion[ei]|appuntament[oi]|convegn[oi]|congress[oi]|conferenz[ae]|cors[oi]|gar[ae]|partit[ae]|torne[oi]|fier[ae]|battesim[oi]|comunion[ei]|cresim[ae]|laure[ae]|fest[ae]|compleann[oi]|"
                         r"cen[ae]|pranz[oi]|funeral[ei]|incontr[oi]|event[oi]|trasfert[ae]|udienz[ae]|intervent[oi]|operar(?:mi|si|e|lo|la)|ricover\w*|spettacol[oi]|festival|mostr[ae]|radun[oi]|maraton[ae]|saggi[oi]?|meeting|workshop|stage|tirocinio|"
                         r"wedding|interview|exam|concert|conference|game|match|party|funeral|appointment|surgery|race|tournament)\b", _I)
_IN_UN_POSTO = re.compile(r"\b(?P<dove>(?:a|ad|in)\s+(?-i:[A-ZÀ-Þ])[\w'’-]*(?:\s+(?:(?:di|del|della|sul|nell)\s+)?(?-i:[A-ZÀ-Þ])[\w'’-]*){0,3})", _I)
_MESE = r"(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|may|june|july|august|september|october|november|december)"
_IN_CHE_GIORNO = re.compile(rf"\b(?:dal(?:l['’])?\s?\d{{1,2}}(?:\s{_MESE})?\sal(?:l['’])?\s?\d{{1,2}}(?:\s{_MESE})?|(?:(?:il|l['’]|on)\s?)?(?:(?:luned|marted|mercoled|gioved|venerd)[iì]|sabato|domenica|(?:mon|tues|wednes|thurs|fri|satur|sun)day)(?:\s(?:prossim[oa]|mattina|pomeriggio|sera))?(?:\s\d{{1,2}}(?:\s{_MESE})?)?|"
                             rf"(?:(?:il|l['’]|on)\s?)?\d{{1,2}}\s{_MESE}(?:\s\d{{4}})?|(?:on\s)?{_MESE}\s\d{{1,2}}\b|(?:il|l['’])\s?\d{{1,2}}(?:/\d{{1,2}})?(?!\s?(?:anni|euro|€|%))|domani|dopodomani|oggi|stasera|tomorrow|tonight|(?:tra|fra|in)\s(?:un|una|due|tre|quattro|\d{{1,2}}|two|three)\s(?:giorn[oi]|settiman[ae]|mes[ei]|days?|weeks?)|"
                             rf"(?:questo|il\sprossimo|nel|this|next)\s(?:weekend|week-end|fine\ssettimana)|a\s{_MESE})\b", _I)


# «Ho la comunione di mia nipote a Lecce, che regalo si fa?», «che cosa mi metto?»: qui conta che cos'e'.
_DIPENDE_DA_CHE_COS_E = re.compile(r"\b(?:regal\w*|vest\w*|indoss\w*|mi metto|mettermi|abito|abiti|scarpe|augur\w*|busta|discorso|brindisi|scriv\w*|comport\w*|galateo|gift|wear|dress)\b")


def _dell_impegno(c: str) -> str:
    """«Ho una visita oncologica a Milano lunedì prossimo» -> «a Milano lunedì prossimo»."""
    if not _UN_IMPEGNO.search(c) or not (m := _IN_UN_POSTO.search(c)):
        return ""
    return " ".join([m["dove"], *(g[0] for g in _IN_CHE_GIORNO.finditer(f"{c[:m.start()]} {' ' * len(m['dove'])}{c[m.end():]}"))])


def _utile(c: str) -> str:
    """Di quello che racconta, quello che serve alla ricerca."""
    dove = m["dove"] if (m := _CI_STA.search(c)) else _dell_impegno(c)
    altri = [m[0] for r in (_QUANTI_SONO, _QUANDO_VA) if (m := r.search(c))]
    if (m := _QUANDO_VA.search(c)) and (g := _IN_CHE_GIORNO.search(c[max(0, m.start() - 40):m.start()])):   # «domani devo essere a Firenze alle 10»: il giorno l'ha detto prima del verbo
        altri[-1] = f"{g[0]} {altri[-1]}"
    if m := _QUANTO_PUO.search(c):   # «non voglio spendere più di 500 euro»
        altri.append(f"massimo {m['quanto'].rstrip('.')} euro")
    taglia = f"{'taglia' if m['t'].isalpha() else 'numero'} {m['t']}" if (m := _LA_TAGLIA.search(c)) else ""
    return ", ".join(x.strip() for x in (dove, *altri, taglia) if x)


_ALTRI_VERBI = re.compile(rf"^(?:[\s,:]|\b(?:a|ad|di|che|mi|ci|gli|le|tu|me|poi|anche|subito|pure|per\s+favore)\b|\b{_TROVA}\w*|\b(?:ved|prend|scegl|suggerisc|find|search|show)\w*)+", _I)


def _dopo_i_verbi(t: str) -> str:
    return _ALTRI_VERBI.sub("", t, count=1)


_PRIMA_DOVE = re.compile(r"^\W*(?:(?:anche|solo)\s+)?(?:a|ad|in|da|dal|dalla|su|sul|sulla|nel|nella|at|near|on)\s+(?:(?:sito|app)\s+(?:di\s+)?)?[^\s,;]+(?:\s+(?-i:[A-ZÀ-Þ])[\w'’.-]*){0,3}\s*", _I)


_CON_UN_MEZZO = re.compile(r"\b(?:in|con|col|con\s+il|con\s+un)\s+(?:un\s+|una\s+)?(?:treno|aereo|volo|autobus|bus|pullman|traghetto|nave|hotel|albergo|b\s?(?:&|e)\s?b|bed\s+(?:and|&)\s+breakfast|agriturismo|ostello|appartamento|casa\s+vacanz\w+)(?![\w'’])", _I)   # «voglio andare in treno a Venezia»


# «Mi serve un hotel a Roma, cerca il meno caro»: e' lo stesso hotel, e qui dice solo come lo vuole (30/12/2026).
_SOLO_COME = re.compile(
    r"^\W{0,3}(?:(?:il|la|lo|i|gli|le|quell[oaie]|un[oa]?|qualcosa(?:\s{1,3}di)?|al|a|the)\s{1,3}|l['’]\s{0,3}){0,2}(?:(?:pi[uù]|meno)\s{1,3}(?:car|costos|economic|vicin|comod|bell|apprezzat|convenient|recent|nuov|veloc|rapid|legger|poten|silenzios|vendut|famos|central|buon|bass|adatt)\w{1,6}|"
    r"miglior(?:[ei]|(?:e\s{1,3})?\s?(?:prezzo|offerta|rapporto\b[^,;.!?\n]{0,24}))|(?:prezzo|costo)\s{1,3}(?:pi[uù]\s{1,3}basso|minore|migliore)|che\s{1,3}cost(?:a|ano|i|ino)\s{1,3}(?:di\s{1,3})?meno|economic[oaie]|cheapest|best(?:\s{1,3}price)?|closest)"
    r"(?:\s{1,3}(?:possibile|disponibil[ei]|di\s{1,3}tutt[ie]|che\s{1,3}(?:trovi|c['’]\s?[eè]|ci\s{1,3}sono)|(?:e|ed|ma)\s{1,3}(?:pi[uù]|meno)\s{1,3}\w{3,14}|(?:one|ones)))*\W*$", _I)
_CHE_MI_CONSIGLI = re.compile(r"^\W*(?:(?:e|tu|quindi|allora|secondo\s{1,3}te)\s{1,3}){0,3}(?:(?:che(?:\s{1,3}cosa)?|cosa|quale|quali|(?:che|quale)\s{1,3}(?:modello|marca|tipo))\s{1,3}(?:mi|ci)\s{1,3}(?:consigli|consiglieresti|suggerisci|suggeriresti|proponi)(?:\s{1,3}(?:di\s{1,3})?(?:prendere|comprare|scegliere))?|(?:mi|ci)\s{1,3}consigli\s{1,3}qualcosa|any\s{1,3}(?:advice|suggestions?|recommendations?))\W*$", _I)


def _solo_come(pezzi: list[_Pezzo]) -> list[_Pezzo]:
    """«…, cerca il meno caro» diventa «il meno caro», e «…, che mi consigli?» non c'e' piu': la cosa l'ha detta in un altro pezzo."""
    if len(pezzi) < 2:
        return pezzi
    fuori, tolti = [], 0
    for p in pezzi:
        if _CHE_MI_CONSIGLI.match(p.testo):
            tolti += 1
        elif p.genere == "chiede" and (m := _CHIEDE.search(p.testo)) and _SOLO_COME.match(dopo := _dopo_i_verbi(p.testo[m.end():])):
            tolti += 1
            fuori.append(p._replace(da=p.a - len(dopo), testo=dopo, genere="resto"))
        else:
            fuori.append(p)
    return fuori if tolti and any(p.genere == "chiede" and _la_dice(p.testo) for p in fuori) else pezzi


_CHE_TRENO = re.compile(r"\b(?:che|quale?|quali)\s{1,3}(?:(?:sono\s{1,3}(?:i|gli|le)|[eè]\s{1,3}(?:il|lo|la))\s{1,3})?(?:tren|vol[oi]|autobus|bus|traghett|hotel|alberg)\w{0,4}\b", _I)   # «domani vado a Firenze da Bologna, che treno prendo?»: la cosa e' nella domanda


def _la_dice(c: str) -> bool:
    """Dopo il verbo c'e' che cosa vuole: «trovami una bici», «trovami su Subito una bici» si', «trovamela», «cerca a Milano», «vai su Amazon» no."""
    if _CHE_TRENO.search(c) or _quanto_spende(c):
        return True
    for m in _CHIEDE.finditer(c):
        dopo = _dopo_i_verbi(c[m.end():])
        if _SOLO_DOVE.match(dopo):
            dopo = _dopo_i_verbi(_PRIMA_DOVE.sub("", dopo, count=1))
        if not _VUOTA.match(dopo) and not _SOLO_DOVE.match(dopo) or _CON_UN_MEZZO.match(c[m.end():].lstrip()):
            return True
    return False


def leggi(testo) -> Frase:
    return _leggi(testo if isinstance(testo, str) else "")


# «Ho rotto il frullatore, trovamene uno sotto i 50 euro», «la lavatrice non va più, trovamene una»: quello che cerca l'ha detto un attimo prima (30/12/2026).
_NE_VUOLE = re.compile(r"\b(?:(?:trova|cerca|prendi|compra|ordina|procura|consiglia|trovar|cercar|prender|comprar|procurar|consigliar)(?:me|ce)?(?P<che>ne|l[oaie])|(?:me|ce)\s{1,3}ne\s{1,3}(?:trov|cerch|consigl|prend|procur|indich|mostr|suggerisc|puoi\s{1,3}(?:trovar|cercar|consigliar|indicar|procurar|suggerir)|(?:sapresti|potresti)\s{1,3}(?:trovar|cercar|consigliar|indicar|procurar|suggerir))[ie]|dove\s{1,3}(?P<dove>ne|l[oaie])\s{1,3}(?:trovo|compro|prendo|troviamo|compriamo|posso\s{1,3}(?:trovare|comprare|prendere)))\b"
                       r"(?P<quanti>(?:\s{1,3}(?:un\s{1,3}altro\s{1,3}paio|un['’]?\s{0,3}altr[oa]|un\s{1,3}paio|un[oa]?|qualcun[oa]|qualche|altr[ei]|nuov[oaie]|simil[ei]|ugual[ei])\b){0,3})(?:\s{1,3}di(?=\s{1,3}[^\W\d_]{4,20}[ei]\b))?"
                       r"|\bfind\s{1,3}me\s{1,3}(?P<en>(?:another|a\s{1,3}new|a\s{1,3}similar)(?:\s{1,3}one)?|one|some)\b", _I)
_DA_COMPRARE = re.compile(r"€|\beuro\b|\busat[oaie]\b|\bsu\s{1,3}(?:amazon|ebay|subito|vinted|internet)\b|\bonline\b|\bin\s{1,3}offerta\b|\bscontat|\beconomic", _I)
_SI_RICOMPRA = re.compile(r"\b(?:finit|esaurit|consumat|rott|bucat|bruciat|scadut|fus)[oaie]\b", _I)   # «ho finito la carta della stampante, dove la trovo a Bologna?»; «ho perso le chiavi, dove le trovo?» no
_LO_DESIDERA = re.compile(r"\b(?:vuole|vorrebbe|desidera|vogliono|vorrebbero|vorrei|vorremmo|voglio|vogliamo|cerco|cerchiamo|sto\s{1,3}cercando|(?:mi|ci|gli|le)\s{1,3}serv\w{1,8})\b", _I)   # «mia figlia vuole un cane, dove lo trovo?»
_ROTTO = r"(?:rott|pers|finit|vist|rovinat|bruciat|buttat|dimenticat|rubat|smarrit|macchiat|bucat|cadut|mort|spent|scadut|fus|bloccat|consumat|vecchi|andat|esaurit)\w{1,5}"
_FIN_QUI = r"(?=\s{0,3}(?:[,;:.!?]|$)|\s{1,3}(?:non|è|e['’]|si|ma|per[oò]|perch[eé]|quando|ieri|oggi|stamattina|stanotte|adesso|ormai|che|e|di\s{1,3}mi[oa]|da\s{1,3}(?-i:[A-ZÀ-Þ])[\w'’]{1,20}|is|was)(?![\w'’]))"
_IL = r"(?P<il>(?:il|lo|la|i|gli|le|un|uno|una|del|dello|della|dei|degli|delle|due|tre|quattro|cinque|sei|\d{1,2}|my|the|an?|some)\s{1,3}|(?:l|un|dell)['’]\s{0,3})"
_DI_COSA = re.compile(rf"(?:\b(?:(?:ho|hai|ha|abbiamo|hanno)\s{{1,3}}(?:(?:gi[aà]|appena|quasi)\s{{1,3}})?{_ROTTO}|(?:ho|abbiamo|sono|siamo)\s{{1,3}}[^\W\d_]{{3,14}}\s{{1,3}}(?:in|da|al|alla|a)(?=\s{{1,3}}un)|(?:(?:mi|ci)\s{{1,3}})?(?:si\s{{1,3}})?(?:è|e['’]|sono)\s{{1,3}}{_ROTTO}|(?:mi|ci)\s{{1,3}}(?:serv\w{{1,6}}|piac\w{{1,6}}|manca\w{{0,2}})|"
                      rf"(?:devo|dobbiamo|dovrei|vorrei|voglio|vogliamo|volevo)\s{{1,3}}(?:(?:cambi|sostitu|ricompr|compr|prend|acquist|regal|trov)\w{{2,5}}\s{{1,3}})?|(?:ho|abbiamo)\s{{1,3}}(?:(?:gi[aà]|appena|quasi)\s{{1,3}})?(?:finito\s{{1,3}}di\s{{1,3}}(?:legg|guard|ved|gioc)\w{{2,5}}(?:\s{{1,3}}a)?|(?:letto|guardato|adorato|amato)(?=\s{{1,3}}(?:\w{{1,6}}['’]?\s{{0,3}}){{1,2}}(?:libr|romanz|giall|fumett|manga|film|seri[ea]\b|cartone|anime|document|videogi|gioco|podcast)))|(?:sto\s{{1,3}}cercando|cerco|cercavo|(?:ho|avrei)\s{{1,3}}bisogno\s{{1,3}}di)|(?:vuole|vorrebbe|desidera|chiede|vogliono|vorrebbero)(?:\s{{1,3}}(?:compr|prend|acquist|ricev)\w{{2,5}})?|i\s{{1,3}}(?:broke|lost|need|like))\s{{0,3}}|(?<=bisogno\sdi\s))"
                      rf"{_IL}(?:(?:mi[oae]|miei|nostr[oa])\s{{1,3}})?(?P<cosa>[^\W\d_][^,;:.!?\n]{{1,60}}?){_FIN_QUI}", _I)
_NON_VA_PIU = re.compile(rf"{_IL}?(?:(?:mi[oae]|miei|nostr[oa])\s{{1,3}})?(?P<cosa>[^\W\d_][\w'’-]{{2,20}}(?:\s{{1,3}}(?:d[aei]l?|della|dei|delle|per|a|of)\s{{1,3}}[\w'’-]{{2,20}}|\s{{1,3}}[^\W\d_]{{4,20}}[oaei])?)\s{{1,3}}"
                         rf"(?:non\s{{1,3}}(?:mi\s{{1,3}})?(?:va|funziona|parte|si\s{{1,3}}accende|scalda|raffredda|scarica|centrifuga|regge|tiene|carica|aspira|stampa)\w{{0,3}}(?:\s{{1,3}}pi[uù])?|(?:è|e['’]|sono)\s{{1,3}}(?:(?:ormai|molto|troppo|quasi)\s{{1,3}})?{_ROTTO}|si\s{{1,3}}(?:è|e['’]|sono)\s{{1,3}}{_ROTTO}|"
                         r"perde|fa\s{1,3}(?:rumore|fumo)|broke|is\s{1,3}broken|died|stopped\s{1,3}working|doesn['’]?t\s{1,3}work)(?![\w'’])", _I)


_IN_UNA_CITTA = r"\s{1,3}(?:a|ad|in|vicino\s{1,3}a)\s{1,3}(?-i:[A-ZÀ-Þ])[\w'’-]{1,20}"


# «Quale telefono sotto i 300 euro mi consigli?», «che ristorante mi consigli a Lecce?»: col verbo davanti e' una richiesta come le altre (30/12/2026).
_QUALE_MI_CONSIGLI = re.compile(r"(?:^|(?<=[,;.!?])\s{1,3})(?:(?:e|allora|senti|ciao|jack|scusa|secondo\s{1,3}te)[\s,]{1,3}){0,3}(?:quale|quali|che)\s{1,3}(?!cos)(?P<cosa>[^\W\d_][^?!;,\n]{2,90}?)\s{1,3}(?:mi|ci)\s{1,3}(?:consigli|consiglieresti|suggerisci|suggeriresti|proponi)(?:\s{1,3}di\s{1,3}(?:prendere|comprare|scegliere))?\b(?P<dopo>[^?!;\n]{0,80})[?!.\s]*$", _I)


# «Che materasso mi consigli? Massimo 400 euro», «quale lavatrice mi consigli? Budget 400 euro»: il limite lo dice dopo il punto interrogativo, e restava solo quello (30/12/2026, con un'AI vera).
_POI_IL_LIMITE = re.compile(r"\s{0,3}[?.,;]+\s{1,3}(?:(?:ho|abbiamo|con|e|il\s{1,3}mio|un|di|è|e['’])\s{1,3}){0,3}(?P<prima>(?:budget|massimo|max|al\s{1,3}massimo|sotto|entro|fino\s{1,3}a|meno\s{1,3}di|non\s{1,3}pi[uù]\s{1,3}di|(?:vorrei|posso|voglio|vorremmo|possiamo)\s{1,3}spendere|spendo|spendiamo|circa|tra|fra|da|i|gli)\b)?"
                            r"\s{0,3}[^?!;\n\d€]{0,20}(?P<quanto>(?:€\s?)?(?P<da>\d[\d.,]{0,7})\s{1,3}(?:e|ai|a|-)\s{1,3}(?:i\s{1,3})?\d[\d.,]{0,7}\s?(?:€|euro\b)|€\s?\d[\d.,]{0,7}|\d[\d.,]{0,7}\s?(?:€|euro\b))(?P<coda>[^?!;\n]{0,60})[\s.!]*$", _I)
_CODA_DEL_LIMITE = re.compile(r"^\s{0,3}(?:al\s{1,3}massimo|massimo|max|circa|pi[uù]\s{1,3}o\s{1,3}meno|in\s{1,3}tutto|di\s{1,3}budget|(?:da|di)\s{1,3}spendere|grazie(?:\s{1,3}mille)?|per\s{1,3}favore)\b", _I)


def _col_limite(t: str) -> str:
    if not (m := _POI_IL_LIMITE.search(t)) or not _QUALE_MI_CONSIGLI.search(t[:m.start()]):
        return t
    coda = m["coda"]
    while (c := _CODA_DEL_LIMITE.match(coda)):
        coda = coda[c.end():]
    quanto = f"tra {m['quanto']}" if m["da"] else f"massimo {m['quanto']}"
    virgola = "," if coda.strip(" ,.") and not re.match(r"(?i)\s{0,3}(?:a|al|per|di|in)\s", coda) else ""   # «a testa» sta attaccato al prezzo, «matrimoniale» no
    return " ".join(f"{t[:m.start()]} {quanto.rstrip('.,')}{virgola} {coda.strip(' ,.')}".split())


_UNO_SIMILE = re.compile(r"\s{0,3}(?:(?:un['’]?altr[oa]|uno|una|altri|altre|qualcuno|di)\s{1,3})?(?:simil[ei]|sullo\s{1,3}stesso\s{1,3}(?:genere|stile)|dello\s{1,3}stesso\s{1,3}(?:genere|tipo))\b", _I)


@functools.lru_cache(maxsize=256)
def col_suo_nome(t: str) -> str:
    """«…, trovamene uno sotto i 50 euro» -> «…, trovami frullatore sotto i 50 euro»; «quale telefono mi consigli sotto i 300 euro?» -> «consigliami telefono sotto i 300 euro». Se prima non ha detto che cosa, com'era."""
    t = _col_limite(t)
    if (m := _QUALE_MI_CONSIGLI.search(t)) and (re.search(r"(?i)\d\s?(?:€|euro\b)|€\s?\d", detto := f"{m['cosa']} {m['dopo']}") or _IN_UN_POSTO.search(detto)):
        return " ".join(f"{t[:m.start()]} consigliami {m['cosa']}{m['dopo']}".split()).rstrip(" ,.")
    m = _NE_VUOLE.search(t)
    prima = t[:m.start()] if m else ""
    if not m or (m["che"] or m["dove"] or "ne").lower() != "ne" and not _DA_COMPRARE.search(t[m.end():]) and not (m["dove"] and (_SI_RICOMPRA.search(prima) or _LO_DESIDERA.search(prima))):
        return t
    if not (dette := [x for r in (_DI_COSA, _NON_VA_PIU) for x in r.finditer(prima)]):
        return t
    detta = max(dette, key=lambda x: x.start("cosa"))
    cosa = re.sub(r"(?i)\s{1,3}(?:bell\w{1,8}|stupend\w|nuov[oaie])$", "", detta["cosa"].strip())
    if re.match(_IN_UNA_CITTA, t[m.end():], _I):   # «ho mangiato in un ristorante a Lecce, trovamene uno a Bologna»
        cosa = re.sub(f"{_IN_UNA_CITTA}$", "", cosa, flags=_I)
    if simile := _UNO_SIMILE.match(t, m.end()) or _UNO_SIMILE.search(m[0]):   # «ho finito il libro di Harry Potter, trovamene uno simile»: cercava quello che ha gia' letto (30/12/2026)
        nome, di, quale = (c[1], " ", c[2]) if (c := re.match(r"([^\W\d_A-ZÀ-Þ][^\WA-ZÀ-Þ]*(?:\s[^\W\d_A-ZÀ-Þ][^\WA-ZÀ-Þ]*){0,2}?)\s(?:di\s)?(\S*[A-ZÀ-Þ0-9].*)", cosa)) else cosa.partition(" di ")
        if di:   # «simile a» vuole un nome: «un ristorante buonissimo a Lecce, trovamene uno simile a Bologna» cerca e basta un ristorante buonissimo a Bologna
            return " ".join(f"trovami {nome} simile a {quale}{t[max(m.end(), simile.end() if simile.string is t else 0):]}".split())
        t = f"{t[:m.end()]}{t[max(m.end(), simile.end() if simile.string is t else 0):]}"
    il = (detta["il"] or "").strip().lower()
    uno = "find me a" if m["en"] else ("dove trovo " if m["dove"] else "trovami ") + ("una" if il in ("la", "una", "della") else "un" if il in ("il", "lo", "l'", "l’", "un", "uno", "un'", "un’", "del", "dello", "dell'", "dell’") else "")
    da = max((x.end() for x in re.finditer(r"(?i)[,;:.!?]|\b(?:e|ed|ma|perch[eé]|quindi|and|but)\b", prima[:detta.start()])), default=0)   # «mia figlia ha perso l'apparecchio»: via anche chi
    return " ".join(f"{prima[:da]} {prima[detta.end():].lstrip(' ,;:.')} {uno} {cosa}{t[m.end():]}".split()).lstrip(" ,;:.")   # «sto cercando un hotel a Rimini, trovamene uno sotto gli 80 euro» e' una richiesta sola


# «Sono a Bologna e domani devo andare a Firenze, che treno prendo?», «abito a Bologna, …»: si parte da dove sta (30/12/2026: arrivava a Bologna, e non partiva da nessuna parte).
_STA_A = re.compile(r"\b(?:sono|siamo|sar[oò]|saremo|abito|abitiamo|vivo|viviamo|sto|stiamo|mi\s{1,3}trovo|ci\s{1,3}troviamo|i\s{1,3}live|i['’]m|i\s{1,3}am|we['’]re)\s{1,3}(?:(?:adesso|ora|gi[aà]|qui|ancora|in\s{1,3}(?:vacanza|viaggio|ferie|trasferta|giro|hotel|albergo))\s{1,3}){0,2}(?:a|ad|in|at)\s{1,3}(?=(?-i:[A-ZÀ-Þ]))", _I)
_PARTE_DA = re.compile(r"\b(?:da|dal|dall['’]|from)\s{0,3}(?=(?-i:[A-ZÀ-Þ]))", _I)


@functools.lru_cache(maxsize=256)
def _parte_da_li(t: str) -> str:
    """Chi dice dove sta e poi che treno gli serve per andare da un'altra parte, parte da li'."""
    if _PARTE_DA.search(t) or not guida_strade._UN_MEZZO.search(t) or not (m := _STA_A.search(t)):
        return t
    fuori = f"{t[:m.start()]}da {t[m.end():]}"
    due = guida_strade.viaggio(fuori)
    return fuori if due and due[0] and due[1] and pc_pagina.piano(due[0]) != pc_pagina.piano(due[1]) else t


@functools.lru_cache(maxsize=512)
def _leggi(testo: str) -> Frase:
    t = " ".join(re.sub(r"\s*\n\s*", " ; ", str(testo or "").strip()[:900]).split())[:600]   # a capo e' un'altra cosa, o un altro messaggio
    t = _parte_da_li(col_suo_nome(t))
    pezzi = _solo_come(_pezzi(t))
    chiedono, altri = [i for i, p in enumerate(pezzi) if p.genere == "chiede"], [i for i, p in enumerate(pezzi) if p.genere == "altro"]
    if not pezzi or any(p.genere == "domanda" for p in pezzi) or altri and (not chiedono or altri[0] < chiedono[0]):
        return Frase()
    con_la_cosa = [i for i in chiedono if _la_dice(pezzi[i].testo)]
    if con_la_cosa:
        primo = next((i for i in con_la_cosa if _FORTE.search(pezzi[i].testo)), con_la_cosa[0])
        p = _dal_verbo(t, pezzi[primo])
    elif chiedono and chiedono[0] + 1 < len(pezzi) and pezzi[chiedono[0] + 1].genere == "resto" and not chiedono[0]:   # «trovami, se puoi, un hotel»
        primo = next((i for i in range(1, len(pezzi)) if pezzi[i].genere == "resto" and not _NON_COMINCIA_COSI.match(pezzi[i].testo) and not _SOLO_DOVE.match(pezzi[i].testo) and not _VUOTA.match(pezzi[i].testo)), None)
        if primo is None:
            return Frase()
        p = pezzi[primo]
    else:   # la cosa e basta: «un hotel a Napoli per il 10 gennaio»; «cuffie bluetooth sotto i 50 euro, trovamele»; «siamo in quattro, un hotel a Rimini»
        primo = next((i for i, x in enumerate(pezzi) if x.genere != "sua" or not (_QUANTI_SONO.match(x.testo) or _QUANDO_VA.match(x.testo))), 0)
        if pezzi[primo].genere != "resto" or "?" in pezzi[primo].segno or _NON_COMINCIA_COSI.match(pezzi[primo].testo) or primo and not re.match(rf"\W*{_UNO}", pezzi[primo].testo, _I):
            return Frase()
        p = pezzi[primo]
    dopo = []
    for x in pezzi[primo + 1:]:
        if x.genere != "resto":
            break
        dopo.append(x)
    resto = [x for i, x in enumerate(pezzi) if i != primo and x.genere == "resto"]
    altre = [x for i, x in enumerate(pezzi) if i != primo and i in con_la_cosa]
    ordine = lambda quali: sorted(quali, key=lambda x: x.da)  # noqa: E731
    return _finita(_unisci(t, [p, *dopo]), _unisci(t, ordine([p, *resto])), _unisci(t, ordine([p, *resto, *altre])), [x for i, x in enumerate(pezzi) if i != primo and x.genere != "resto"], t[pezzi[primo].da:p.da])


def _dal_verbo(t: str, p: _Pezzo) -> _Pezzo:
    """«Marco mi ha chiesto di trovargli una bici», «mia sorella vuole delle cuffie»: da dove chiede."""
    m = _CHIEDE.search(p.testo)
    prima = p.testo[:m.start()] if m else ""
    if not prima.strip() or not (_FINITO.search(prima) or _SUA.match(prima + " x") or re.match(rf"\W*{_CHI}\W*$", prima, _I)):
        return p
    return p._replace(da=p.da + m.start(), testo=p.testo[m.start():])


def _unisci(t: str, pezzi: list[_Pezzo]) -> str:
    """I pezzi scelti, con in mezzo quello che c'era fra uno e l'altro se stavano vicini."""
    fuori = ""
    for i, p in enumerate(pezzi):
        if i:
            fra = t[pezzi[i - 1].a:p.da]
            fuori += fra if len(fra) < 8 else "; "
        fuori += t[p.da:p.a]
    return " ".join(fuori.split()).strip(" ,;:")


# «Un regalo per mia nonna, le piacciono i cruciverba e l'orto»: i gusti sono quelli da cercare (30/12/2026).
_HA_GLI_ANNI = re.compile(r"\b(?:ha|compie|fa|far[aà]|(?:he|she)(?:\s+is|['’]s))\s{1,3}(?P<n>\d{1,2})\b(?:\s{1,3}ann[oi]\b|\s{1,3}years?\b)?(?=\s{0,3}(?:$|[,.;!]|e\b|and\b|old\b))", _I)   # «per mio nipote, ha 5 anni»
_COSA_LE_PIACE = re.compile(r"(?<!\bnon )\b(?:(?:le|gli|ci|mi)\s{1,3}piac(?:e|ciono)(?:\s{1,3}(?:molto|tanto|un\s{1,3}sacco|tantissimo))?|ama|adora|colleziona|va\s{1,3}matt[oa]\s{1,3}per|(?:[eè]|e['’])\s{1,3}(?:un[ao]?['’]?\s{0,3})?(?:appassionat[oa]|fan|tifos[oa])\s{1,3}d(?:i|ei|el|ella|egli|elle|ell['’])|gioca\s{1,3}a|suona|pratica|(?:he|she)\s{1,3}(?:loves|likes))"
                             r"\s{0,3}(?P<cosa>(?!\s?(?:quando|se|che|come|perch[eé]|non)\b)[^,.;:!?\n]{3,60})", _I)
_PAROLINE = re.compile(r"\b(?:i|il|la|le|gli|lo|un|una|uno|e|ed|o|di|del|dei|delle|della|a|al|the|and|fare|giocare|andare|leggere|cose|tutto|quello|che)\b|\b(?:l|un|dell|all)['’]", _I)


def _finita(chiede: str, tutto: str, insieme: str, altro: list[_Pezzo], prima: str) -> Frase:
    chiede, tutto, insieme = (_senza_code(senza_nomi(x)) for x in (chiede, tutto, insieme))
    racconti = [x.testo for x in altro if x.genere != "altro"] + [prima]
    utili = [senza_nomi(u) for c in racconti if (u := _utile(c)) and _liscio(u) not in _liscio(tutto)]
    if _UN_REGALO.search(chiede) and not re.search(r"\bann[oi]\b", chiede) and (anni := next((m for c in racconti if (m := _QUANTI_ANNI.search(c))), None)):
        chiede = f"{chiede} per {anni['chi'].lower()} di {anni['n']} anni"
    elif _UN_REGALO.search(chiede) and re.search(r"(?i)\b(?:per|for)\s+\w", chiede) and not re.search(r"\b(?:ann[oi]|years?)\b", chiede) and (anni := next((m for c in racconti if (m := _HA_GLI_ANNI.search(c)) and ("ann" in m[0].lower() or "year" in m[0].lower())), None)):
        chiede = f"{chiede} di {anni['n']} anni"
    if _UN_REGALO.search(chiede) and (gusti := next((" ".join(_PAROLINE.sub(" ", m["cosa"]).split()[:9]) for c in (*racconti, tutto) if (m := _COSA_LE_PIACE.search(c)) and m[0] not in chiede), "")) and (gusti := " ".join(senza_nomi(gusti).split()[:5])):
        chiede = re.sub(r"(?i)\bper\s{1,3}(?:il\s{1,3}|la\s{1,3})?mi[oa]\s{1,3}(?=\w)", "per ", f"{chiede} che ama {gusti}")   # le parole che entrano in una ricerca sono poche
    return Frase(chiede, "; ".join(x for x in (tutto, *utili) if x), "; ".join(x for x in (insieme, *utili) if x)) if chiede else Frase()


def che_aggiunge(testo: str) -> str:
    """Di una frase detta sotto ai risultati, quello che cambia la ricerca: «siamo in tre, sotto i 60 euro» com'e'; «si chiama Luca Verdolini e ha l'asma» niente."""
    t = " ".join(str(testo or "").split())[:600]
    if len(t.split()) < 2:
        return t
    pezzi, fuori, di_lui = _pezzi(t), [], []
    for i, p in enumerate(pezzi):
        if p.genere == "sua" or p.genere == "racconta" and "?" not in p.segno:
            if utile := _utile(p.testo):
                (di_lui if _FA_COSI.match(utile + " ") else fuori).append(utile)
        else:
            fuori.append(p.testo + ("?" if "?" in p.segno else ""))
    return " ".join(_senza_code(senza_nomi(", ".join(fuori + di_lui))).split())   # prima la cosa: di «dormo di fianco, matrimoniale» restava solo il fianco


# ------------------------------------------------------------------ la domanda, senza il racconto

# Da sole non dicono di che cosa: «che centri ci sono a Bari?» dopo «mio figlio è autistico». Allora serve anche quello che ha raccontato.
_GENERICHE = frozenset("""
quanto quanta quanti quante quale quali cosa cose come dove quando perche ogni quant sono siamo essere devo deve dobbiamo devono dovrei posso puoi possiamo possono potrei potrebbe serve servono bisogna conviene fare fatto fatta fanno faccio facciamo funziona funzionano costa costano costerebbe paga pago
pagare spetta spettano chiedere chiedo richiedere chiede andare vado vanno trovare trova trovo trovano trovami cerca cercami cercare cerchi dimmi dirmi dici dicono guidami vedere guardare guarda fammi sapere vicino vicina zona altro altri altra altre qualche alcuni alcune tutti tutte tutto bene meglio migliore migliori
buono buona buoni buone gratis gratuito gratuita gratuiti gratuite aperto aperta aperti aperte chiuso chiusa ancora adesso subito oggi domani stasera stanotte questa questo questi queste quello quella sera mattina pomeriggio notte dura durano durare puoi rivolgermi rivolgere consigliato consigliata consigli consiglia esiste esistono
stare resta restare senza solo prima dopo entro circa meno piu poco molto davvero anche pure invece dentro fuori sopra sotto dalla dalle dallo dagli della delle dello degli nella nelle nello negli alla alle allo agli sulla sulle sullo sugli contro verso mentre
centro centri posto posti luogo luoghi giorno giorni mese mesi anno anni settimana settimane tempo tempi durata visita visite scuola scuole casa case modo modi numero numeri indirizzo indirizzi telefono recapito recapiti orari orario prezzo prezzi costo costi tariffa tariffe
dottore dottori dottoressa medico medici specialista specialisti esperto esperti professionista professionisti ospedale ospedali clinica cliniche struttura strutture reparto reparti ambulatorio ambulatori cura cure curare terapia terapie farmaco farmaci medicina medicine medicinali esame esami analisi controllo controlli
assegno assegni aiuto aiuti diritto diritti soldi bonus contributo contributi agevolazione agevolazioni detrazione detrazioni associazione associazioni gruppo gruppi sintomo sintomi dieta cibo cibi mangiare attivita sport gioco giochi libro libri regalo regali corso corsi lavoro lavori offerta offerte domanda domande
documento documenti modulo moduli permesso permessi congedo congedi assenza assenze certificato certificati rischio rischi probabilita consiglio soluzione soluzioni rimedio rimedi ufficio uffici sportello sportelli servizio servizi pratica pratiche spesa spese risarcimento rimborso rimborsi multa sanzione sanzioni legge leggi norma
norme regola regole procedura requisiti termini termine scadenza scadenze assistenza garanzia ricambio ricambi riparazione riparazioni riparare manuale istruzioni officina negozio negozi modello modelli pezzo pezzi marca marche tipo tipi taglia misura misure colore alternativa alternative differenza differenze valore stima
vuole vogliono vuoi esce escono uscira usciranno scade scadono scadra inizia iniziano iniziera comincia cominciano finisce finiscono apre aprono aprira chiude chiudono chiudera prende prendono prendere compra comprano comprare compro compri vende vendono vendere succede succedera significa tocca riprende
informazioni informazione comunita notizie sara fara saranno faranno danno parte partono passa passano arriva arrivano chiamo sito siti pagina pagine persona persone bambini bambino ragazzi adulti anziani famiglia famiglie cosa passi passaggi errore errori problema problemi motivo motivi causa cause guida guide consulto parere opinione recensioni sportello cognome nome data
vale valgono valeva varranno prodotto prodotti
what where when which much many long best near open free price prices cost costs hours number phone address center centers centre centres places doctor doctors hospital hospitals clinic clinics school schools help find show need should would could there have does about with from this that
centros escuela escuelas colegio colegios hospitales medicos ayuda ayudas lugar lugares precio precios horario horarios donde cuanto cuanta cuantos cuantas cual cuales como cuando puedo puede podemos tengo tiene hacer comer cuesta cuestan
ecole ecoles hopital hopitaux medecin medecins aide aides lieux prix horaires quel quels quelle quelles combien comment quand puis peut faire manger coute coutent sont avoir droit
zentrum zentren schule schulen krankenhaus krankenhauser arzt arzte hilfe hilfen orte preis preise offnungszeiten welche welcher welches wieviel wann kann darf machen essen kostet kosten gibt haben sind""".split())
# «Che piatti ci vanno?», «quando gioca la prossima?», «quanto costa al metro quadro?», «chi è il regista?»: una parola c'e', e bastava quella per credere che la domanda stesse in piedi da sola: la palestra, l'Inter e il film sparivano.
# Contano solo se quello che ha detto prima non e' un fatto delicato: nel dubbio quello resta qui (30/12/2026).
_DICONO_POCO = frozenset("""
hanno vanno metro metri quadro quadri quadrato quadrati chilo chili litro litri grammi etto etti chilometro chilometri miglia gioca giocano giochera prossima prossimo prossime prossimi ultima ultimo ultime ultimi scrivo scriviamo scrivere chiamo chiamiamo chiamare tecnico tecnici materia materie
regista registi attore attori attrice attrici protagonista protagonisti oscar premi premio vinto vince vinse vinti trama finale finali sequel seguito stagione stagioni episodio episodi puntata puntate pagine capitoli autore autrice autori scritto scritta scrisse girato girata ambientato ambientata cantante consuma consumano consumo
piatto piatti distanza altezza larghezza lunghezza profondita peso pesa pesano potenza temperatura temperature gradi cambia cambiano cambio cottura ingrediente ingredienti dose dosi quantita porzioni classifica formazione risultato risultati biglietto biglietti colori versione versioni usato usati usata nuovo nuovi
qualita difetti pregi vantaggi svantaggi consumi dimensioni capienza velocita autonomia batteria funzioni accessori ingombro attrezzo attrezzi attrezzatura materiale materiali occorrente tecnica posizione frequenza volta volte livello livelli categoria tappa tappe squadra squadre avversario avversari campione campioni
mangia mangiano beve bevono vive vivono campa campano dorme dormono cresce crescono fiorisce fioriscono morde mordono vuole vogliono acqua sole ombra concime vaso vasi
terzo terza secondo seconda quarto quarta quinto quinta simile simili uguale uguali esce escono uscira partita partite spettacolo spettacoli replica repliche carte regole giocatori scarpe scorso scorsa anno anni danno vedo vediamo""".split())
# «Quante uova ci vogliono?», «quali sono garantiti?», «che repellente compro?»: per che cosa? di che cosa? Anche queste solo se quello che ha detto prima non e' delicato.
_CI_VUOLE = re.compile(r"\b(?:ci|ce ne) (?:vuole|vogliono|vanno) *(?:$|[?!.,;])|\bqual[ei] (?:sono|erano|saranno|restano) (?!(?:i|gli|le|l|la|il|stat[ei])\b)\w|\bsimil[ei]\b(?! ad?\b)|\b(?:che|qual[ei]?) \w+ (?:compro|prendo|uso|metto|scelgo|compriamo|prendiamo|usiamo|mettiamo|serve|servono) *(?:$|[?!.,;])")
# «Posso prendere l'aereo?», dopo «mi sono rotto una gamba».
_DI_LUI_SOLO = re.compile(r"\W{0,20}(?:e\s{1,9}|ma\s{1,9}|quindi\s{1,9}|allora\s{1,9})?(?:posso|possiamo|devo|dobbiamo|potrei|dovrei|rischio|rischiamo|(?:mi\s{1,9})?conviene|ha\s{1,9}senso|e\s{1,9}(?:vero|normale|grave|giusto|legale|possibile|pericolos\w)|secondo\s{1,9}te|can\s{1,9}i|should\s{1,9}i|am\s{1,9}i|is\s{1,9}it|puedo|podemos|puis-je|darf\s{1,9}ich|kann\s{1,9}ich)\b", _I)
# «Come la blocco?», «quanto costa cambiarla?», «che pensione le spetta?», «il suo conto», «quando deve fare il vaccino?»: parla di quello che ha detto prima.
_RIMANDA = re.compile(r"\b(?:che|qual[ei]?|quant[oaie])\s+(?:\w+\s+){1,2}(?:l[oai]|le|ne)\s+(?:vedo|trovo|compro|prendo|guardo|posso|devo|faccio|porto|metto|butto|pago|vendo|uso|mangio|lavo|ritiro|cambio|monto|smonto|riporto|vediamo|possiamo|dobbiamo|[^\W\d_]{1,14}(?:anno|ono))\b|"
                      r"\b(?:come|dove|quando|quanto|chi|cosa|perche|non|mi|se|me|te|ce|ve|glie|to|do i|can i)\s+(?:l[oaie]|ne|it|them|him|her)\b|\b\w{2,}(?:ar|er|ir)(?:l[oaie]|ne|gli)\b|\bfar(?:l[oaie]|ne|gli|mi|ci|si)\b|\b(?:che|qual[ei]?|quant[oaie])\s+(?:\w+\s+)?(?:gli|le)\s+\w+|\b(?:su[oae]|suoi|quest[oaie]|quell[oaie]|stess[oaie])\b(?!\s+(?:sera|mattina|notte|"
                      r"pomeriggio|settimana|weekend|mese|anno|estate|inverno|natale|capodanno))|\b(?:quando|quanto|cosa|come|dove|quant[ie]\s+\w+|che\s+\w+)\s+(?:deve|dovrebbe|puo|potrebbe|ha|avra|sta|spetta|spettano|rischia|prende|riceve)\b|\b(?:it|them|him|her|his|their|this|that)\b", _I)


# «Che lavori posso fare?», «che pena si rischia?», «che medicine posso prendere?»: dipende da quello che ha detto di se'.
_DIPENDE_DA_LUI = re.compile(r"\b(?:posso|possiamo|potrei|potremmo|devo|dobbiamo|dovrei|dovremmo)\s+(?:fare|avere|prendere|chiedere|ottenere|richiedere|mangiare|bere|usare|evitare|seguire|mettere|mettermi|indossare|assumere)\b|\b(?:si\s+)?rischi(?:a|o|ano|amo)\b|\bfa(?:nno)?\s+per\s+me\b")


_DI_UN_POSTO = re.compile(r"\b(?:a|ad|in|di|da|en|à|at|near|nach)\s+(?-i:[A-ZÀ-Þ])[\w'’-]*(?:\s+(?-i:[A-ZÀ-Þ])[\w'’-]*){0,3}", _I)
_CHE_TEMPO = re.compile(r"\b(?:che|quale|il) tempo (?:fa|fara|c e|ci sara|sara|e previsto)\b|\b(?:previsioni|meteo|piove|piovera|nevica|nevichera|temperatura|weather)\b")


# «Ho visto un documentario sulle balene, dove si vedono in Italia?», «mia zia ha i gerani, quando si potano?»: si vede che cosa? «Come si blocca un numero?» lo dice.
_SENZA_LA_COSA = re.compile(r"\bsi [^\W\d_]{2,20}\b(?= *(?:$|[?!.,;]|(?:a|ad|in|di|da|per|con|su|dopo|prima|ogni|oggi|domani|adesso|ora|ancora|gia|sempre|spesso|bene|meglio|qui|online|davvero|normalmente|di solito)\b))")


# «Dove posso dormire a Bologna?», «dove posso parcheggiare?», «conviene andare a Parigi in treno?»: la risposta e' la stessa per tutti. Col «posso» davanti sembrava dipendere da lui, e con «ho l'HIV» usciva anche quello (30/12/2026).
_PER_TUTTI = re.compile(
    r"\b(?:dove|in che|che|quali?|trov\w+|c'e|ci sono|cerc\w+|serv\w+|quanto)\b[^?]{0,60}\b(?:dormi|pernott|allogg|soggiorn|parchegg|fare (?:colazione|benzina|rifornimento|la spesa|un aperitivo|il bagno|merenda|pranzo|cena)\b|hotel|alberg|ostell|b&b|bed and breakfast|agriturism|campegg|resort|"
    r"ristorant|trattori|pizzeri|osteri|bar\b|pub\b|gelateri|pasticceri|cinema|film\b|teatr|concert|muse[oi]\b|mostr[ae]\b|discotec|parrucchier|barbier|supermercat|distributor|bancomat|taxi|autonoleggi|farmaci[ae] (?:\w+ )?(?:apert|di turno|di guardia|notturn))|"
    r"\bdove\b[^?]{0,20}\b(?:mangi|cen|pranz|ball|bev|bere|compr)\w*|"
    r"\bfarmaci[ae] (?:di turno|apert\w)|\bportare (?:il|la|un|una|i|le|l') ?\w+ (?:in|sul|sull'|nel|nell') ?(?:treno|aereo|autobus|bus|metro|nave|traghetto|hotel|albergo|spiaggia|ristorante)|"
    r"\b(?:which|what|where|find|any) [^?]{0,40}\b(?:hotel|restaurant|cinema|movie|parking|park|sleep|stay|flight|train|bus)\w*|\b(?:que|donde|cuant\w+|busc\w+) [^?]{0,40}\b(?:hotel|restaurante|cine|aparcar|dormir|vuelo|tren|autobus)\w*|"
    r"\b(?:quel\w*|ou|combien|trouv\w+) [^?]{0,40}\b(?:hotel|restaurant|cinema|garer|dormir|vol\b|train|bus)\w*|\b(?:welch\w*|wo|wie viel|find\w*|such\w*) [^?]{0,40}\b(?:hotel|restaurant|kino|parken|schlafen|ubernachten|flug|zug|bus)\w*")
_UN_MEZZO = re.compile(r"\b(?:tren[oi]|vol[oi]|aere[oi]|autobus|bus|pullman|traghett[oi]|nave|metropolitana|(?:la|in|della) metro|navett[ae])\b")
_SE_PUO_LUI = re.compile(r"\b(?:posso|possiamo|potrei|puo|possono|potrebbe|rischi\w*|pericolos\w|devo|dobbiamo)\b[^?]{0,20}\b(?:prend|sal|viaggi|vol|and|guid|mont)\w*")


# «Quanto prende uno psicologo a Bari, sono depresso», «c'è qualcuno che ripara i denti a Lecce, ho la piorrea»: il prezzo e l'indirizzo sono gli stessi per tutti, e quello che ha lui resta qui (30/12/2026).
_LO_FA_PER_LAVORO = re.compile(r"\bquant[oi] (?:si |mi |ci )?(?:prend|vien|veng|vogli|chied|vuole)\w* (?:di solito |in media |circa )?(?:un[oa]?|il|la|lo|i|gli|le|per|dal|dalla)\b|\bquanto (?:si |mi |ci )?(?:prend|vien|veng|vogli|chied|vuole)\w* (?:di solito |in media |circa )?(?:un'|l')|"
                               r"\b(?:qualcuno|uno|una|un posto|un negozio|un'officina|un centro|una ditta|un laboratorio|posti|negozi|centri|ditte|dove) (?:(?:che|dove|per) )?(?:(?:mi|ci|ti|si) )?(?:(?:posso|possiamo|potrei|puo|vado a) (?=far(?:e|mi|ci|si)\b))?(?:far(?:e|mi|ci|si)\b|ripar|aggiust|fanno|duplic|vend|stamp|cuc|lavano|mont|install|noleggi|affil|ritir|compr|insegn|tagli|tosa|sistem)\w*\b(?! (?:(?:le|gli|i|la|lo|un|una|delle|degli|dei|queste|questi) |l'|un')?(?:visit|esam|controll|cur[ae]\b|terapi|analisi|test\b|incontr|gruppi))")


def _per_tutti(domanda: str) -> bool:
    piatta = _liscio(domanda)
    if re.search(r"\b(?:che|cosa) (?:cosa )?(?:posso|possiamo|devo|dobbiamo|mi conviene) (?:mangi|bev|bere|ordin|prend|evit)", piatta):   # «sono celiaco, che posso mangiare al ristorante cinese?»
        return False
    return bool(_PER_TUTTI.search(piatta) or _LO_FA_PER_LAVORO.search(piatta)) or bool(_UN_MEZZO.search(piatta)) and not _SE_PUO_LUI.search(piatta)


_UN_PAESE_LUNGO = re.compile(r"\b[Aa]d?\s{1,3}[A-ZÀ-Þ][\w'’-]{1,30}(?:\s{1,3}[A-ZÀ-Þ][\w'’-]{1,30}){0,2}\s{1,3}(?:di|del|della|dei|delle|degli|sul|in|al)\s{1,3}[A-ZÀ-Þ][\w'’-]{1,30}")   # «come si rifà a San Vito dei Normanni?»


_IN_ONDA = re.compile(r"\b(?:in (?:tv|televisione|streaming|onda|prima serata)|alla (?:tv|televisione|radio)|su (?:rai\w*|canale 5|italia 1|rete 4|la7|netflix|sky|dazn|prime video)|al cinema)\b")   # «cosa c'e' stasera in tv, sono incinta»: usciva anche quello (31/12/2026)


def _si_regge(domanda: str, innocuo: bool = False) -> bool:
    """La domanda dice da sola di che cosa parla. innocuo: quello che ha raccontato non e' un fatto delicato, e puo' uscire anche se di parole la domanda ne ha qualcuna."""
    from . import smista   # qui: lui passa da mezzo programma
    domanda = fine_sito.senza(domanda)   # «quanto costa su verdolini.it?» si regge benissimo: quell'«it» non e' una cosa detta prima (30/12/2026)
    piatta = _liscio(domanda)
    if _CHE_TEMPO.search(piatta):
        return bool(_IN_UN_POSTO.search(domanda))
    piatta = _liscio(_DI_UN_POSTO.sub(" ", _UN_PAESE_LUNGO.sub(" ", domanda)))
    if _LO_FA_PER_LAVORO.search(piatta) or _IN_ONDA.search(piatta):
        return True
    if _RIMANDA.search(piatta) or innocuo and _CI_VUOLE.search(piatta):
        return False
    if _per_tutti(domanda):
        return True
    parole = re.findall(r"[^\W\d_]{4,}", _SENZA_LA_COSA.sub(" ", piatta))
    return not _DI_LUI_SOLO.match(piatta) and not _DIPENDE_DA_LUI.search(piatta) and any(w not in _GENERICHE and not (innocuo and w in _DICONO_POCO) and w not in smista._SI_PUO and not re.search(r"(?:are|ere|ire|ando|endo)$", w) for w in parole)


# Dopo un fatto delicato basta meno: «ho la scabbia, a che ora chiude l'Ikea di Bari?», «… che negozi sono aperti domenica a Lecce?», «… cosa si fa stasera a Lecce?», «… quanto costa un iPhone?» sono fatte di parole comuni, e usciva la scabbia (30/12/2026).
_ALTRE_COSE = re.compile(r"\b(?:officin|negoz|garanzi|ricamb|riparazion|riparar|istruzion|modell[oi]\b|marc(?:a|he)\b|tagli[ae]\b|color[ei]\b|offert|sit[oi]\b|cas[ae]\b(?! (?:famiglia|di (?:riposo|cura)|popolar)))|"
                         r"\b(?:a che ora|quando|fino a che ora|che giorn[oi]) (?:\w+ )?(?:chiud|apr|riapr|esc|inizi|cominc|finisc|part|arriv|gioc|cad)\w* (?:(?:il|la|lo|i|gli|le|un|una) |l'|un')\w|\bche (?:or[ae]|giorno) (?:sono|e|sara|cade)\b(?! (?:il|la|lo|le|i|gli)\b| l')")
_PER_CHIUNQUE = re.compile(r"\b(?:cors[oi]|sport|libr[oi]|gioc(?:o|hi)|lavor[oi]|scuol[ae]|uffici[o]?|event[oi]|feste)\b")
_MA_PER_LUI = re.compile(r"\b(?:disoccup|licenzi|lavoro|cassa integrazione|mobilit|autis|down|asperger|disab|invalid|handicap|dsa|disless|discalcul|adhd|iperattiv|incinta|gravid|parto|matern|bambin|ciec|sord|non vedent|ipoveden|carrozz|rotelle|bocciat|dipend|alcol|drog|tossic|clandestin|permesso|profug|rifugiat|stranier|"
                         r"sfratt|senza casa|senzatett|carcer|domiciliar|detenut|separ|divorz|orfan|affid|adott|obes|sovrappes|grass|demenz|alzheimer|parkinson|depress|ansia|panico|povert|infortun|riabilit)")
_DA_FARE_QUI = re.compile(r"\b(?:che|cosa) (?:cosa )?(?:si fa|fare|facciamo|c'e da (?:fare|vedere)|(?:posso|possiamo|si puo|potremmo|conviene) (?:fare|vedere|visitare)|vedere|visitare|succede)\b|\bcome (?:si |ci )?(?:arriv|raggiung|vad|vo\b|and)")


def _parla_d_altro(domanda: str, racconto: str) -> bool:
    from . import smista   # qui: lui passa da mezzo programma
    d = _liscio(domanda)
    if _RIMANDA.search(_liscio(_DI_UN_POSTO.sub(" ", fine_sito.senza(domanda)))) or _CHE_COSA_FA.search(d):   # «ho mal di testa, posso prendere la Tachipirina?»
        return False
    return bool(_ALTRE_COSE.search(d) or _PER_CHIUNQUE.search(d) and not _DIPENDE_DA_LUI.search(d) and not _MA_PER_LUI.search(_liscio(racconto)) or _DA_FARE_QUI.search(d) and _IN_UN_POSTO.search(domanda)
                or any(w in smista._PRODOTTI and w not in _GENERICHE for w in re.findall(r"[^\W\d_]{3,}", d)))


# «Consigliami un libro sulla depressione, ne soffro da anni»: di che cosa soffre sta gia' nella domanda, e fuori usciva «soffro anni» (30/12/2026).
_LO_RIPRENDE = re.compile(r"\W{0,9}(?:(?:perche|poiche|siccome|che|e|ma|purtroppo|io|anche io|anch'io|noi|visto che|dato che) ){0,3}(?:ne (?:soffr\w{1,5}|ho sofferto|abbiamo sofferto|sono (?:affett|malat|uscit|vittim|dipendent|ossessionat)\w{1,3}|ho (?:paura|bisogno|uno|una|gia|tanta|molta|avut\w))|"
                          r"ci (?:convivo|soffro|sono (?:dentro|passat\w|cascat\w|cadut\w)|lotto|sto (?:male|passando))|(?:ce|me|se) l'(?:ho|abbiamo|ha|hanno)|(?:l'|lo |la |li |le )(?:ho|abbiamo) (?:avut|sub[iì]t|pres|vissut)\w{1,3}|mi (?:capita|succede|e successo|e capitato|riguarda|tocca da vicino)|(?:lo|la) sto (?:passando|vivendo|affrontando))\b")


class Divisa(NamedTuple):
    racconto: str = ""     # «mio figlio è autistico»; "" = non racconta niente prima di chiedere, o dice solo dov'e'
    domanda: str = ""      # «che centri ci sono a Bari?»
    dove: str = ""         # «a Lecce», se il posto l'ha detto raccontando
    basta: bool = True     # la domanda si capisce da sola: «quanto costa un funerale a Roma?» si', «che centri ci sono a Bari?» no

    @property
    def intera(self) -> str:
        """La domanda, col posto che aveva detto prima: «sono a Lecce, che farmacie sono aperte stanotte?» -> «che farmacie sono aperte stanotte a Lecce»."""
        if not self.dove:
            return self.domanda
        prima, segno, poi = re.match(r"([^?]*)(\??)(.*)", re.sub(r"[ .,;:!?]+$", "", self.domanda), re.S).groups()   # «mi trovi una baby sitter? Abito a Casarano, serve per il 2 gennaio»: il posto accanto alla cosa
        return f"{prima} {self.dove}{segno}{poi}"

    def con_l_argomento(self, parole: str) -> str:
        """Le parole da cercare, con davanti quello che serve di quello che aveva raccontato: «Panda 2010 quanto costa cambiare la frizione».
        La salute, i soldi e i guai di casa escono solo se senza la domanda non vuol dire niente: per «che farmacia è aperta a Lecce?» che ha la febbre non serve."""
        racconto = _liscio(self.racconto)
        if not racconto or _SI_ACCUSA.search(racconto) or self.basta and _LO_RIPRENDE.match(racconto):
            return parole
        if not self.basta:
            sunto = _argomento(self.racconto, self.domanda)
            parole = " ".join(filter(None, (parole, self._il_giorno(f"{sunto} {parole}"))))
            if _CHI_CONOSCE.search(self.racconto) and _ha_una_marca(self.racconto) and not _FATTI_SUOI.search(racconto):   # «mio padre ha un iPhone 12, quanto dura la batteria?»
                sunto = _di_chi_conosce(self.racconto, self.domanda, False) or sunto
            return f"{sunto} {parole}" if sunto else f"{self.racconto}, {parole}"   # «sono celiaco, che posso mangiare?»: i fatti suoi li toglie chi manda la ricerca
        a_tavola = any(_A_TAVOLA.search(_liscio(self.domanda)) and not (m[0].startswith("diabet") and _UN_LOCALE.search(_liscio(self.domanda))) for m in _COME_MANGIA.finditer(racconto))   # un ristorante per celiaci si cerca, uno per diabetici no
        serve, delicato = a_tavola or bool(_DI_SALUTE.search(racconto)) and _riguarda_il_corpo(self.domanda, racconto), bool(_FATTI_SUOI.search(racconto))
        if _CHI_CONOSCE.search(self.racconto) or _CHI_STRANIERO.search(self.racconto):
            sunto, quanti = _di_chi_conosce(self.racconto, self.domanda, serve) if serve or not delicato else "", ""
        else:
            quanti = _in_quanti(self.racconto)
            suo = _QUANTI_SIAMO.sub(" ", self.racconto) if quanti else self.racconto
            sunto = _argomento(suo, self.domanda) if serve or not delicato and _dipende_da_lui(self.domanda) else _di_lui(suo, self.domanda)
        posto = "" if sunto or self.dove else _dov_era(self.racconto, self.domanda)
        return " ".join(x for x in (sunto, parole, posto, self._il_giorno(f"{sunto} {parole} {posto}"), quanti) if x)

    def _il_giorno(self, gia: str) -> str:
        """«Arrivo a Rimini domani, trovami un hotel» cercava «Rimini trovami un hotel» (31/12/2026): il giorno, se cerca un viaggio e nelle parole non c'e'."""
        if not (_VIAGGIA.search(gia) or _DI_VIAGGIO.search(gia)) or _IN_CHE_GIORNO.search(gia) or _PER_LA_FESTA.search(gia) or _FATTI_SUOI.search(_liscio(self.racconto)) or _NON_ADESSO.search(self.racconto):
            return ""
        g = _IN_CHE_GIORNO.search(self.racconto) or _PER_LA_FESTA.search(self.racconto)
        return g[0].strip() if g and re.sub(r"\W+$", "", g[0]).split()[-1].lower() not in gia.lower().split() else ""   # «Parigi maggio … volo da Bari»: il mese c'e' gia'


# «Soffro di emorroidi, che crema mi consigli?», «ho partorito da un mese, quando posso tornare in palestra?», «il cane ha la diarrea, che crocchette compro?»: senza il motivo la risposta non e' quella. Per la lavatrice, l'assicurazione e l'hotel non c'entra (30/12/2026).
_COSE_DI_SALUTE = re.compile(r"\b(?:crem[ae]\b(?! (?:solar|pasticcer|di caff|per le mani))|pomat|unguent|cerott|integrator|vitamin|tisan|colliri|sciropp|shampoo|sapon[ei]\b|deodorant|dentifrici|collutori|assorbent|pannolon|plantar|solett[ae]\b|tutor[ei]\b|busto\b|ginocchier|cavigliere|bustin[ei] (?:elastic|ortoped)|stampell|deambulator|"
                             r"misurator|termometr|saturimetr|aerosol|crocchett|mangim|medicin|farmac[oi]\b|rimed|antidolorific|antibiotic|antinfiammator|probiotic|ferment[oi] lattic|gocce\b|supposte|risonanz|tac\b|radiografi|ecografi|colonscopi|gastroscopi|mammografi|analisi\b|vaccin|anestesi|massagg|"
                             r"agopuntur|tatuagg|piercing|esercizi|ginnastica|dieta\b|diete\b|sintom)")
_PER_DORMIRE = (re.compile(r"\b(?:materass|cuscin|poltron|sedi[ae]\b|divan|scrivani|ret[ei]\b|letto\b)"), re.compile(r"\b(?:schien|coll[oi]\b|cervical|sciatic|erni|russ|insonn|artros|artrit|emorroid|reflusso|apnee|spall|gobb|scolios|dorm)"))
_PER_I_PIEDI = (re.compile(r"\b(?:scarp|sandal|ciabatt|pantofol|calz[ei]|stivali)"), re.compile(r"\b(?:alluc|pied[ei]|tallon|plantar|caviglia)"))
_PER_L_ARIA = (re.compile(r"\b(?:aspirapolver|purificator|umidificator|deumidificator|detersiv|lenzuol|coprimaterass|copricuscin)"), re.compile(r"\b(?:allerg|asm|acar|polver|rinit|raffreddor|dermatit)"))
_CHE_COSA_FA = re.compile(r"\b(?:posso|possiamo|potrei|puo|possono|potrebbe|devo|deve|si puo|fa (?:male|bene)|rischi\w*|pericolos\w|sconsigliat\w)\b[^?]{0,40}\b(?:mangi|bev|bere|assum|prend|palestr|sport|allen|corr|cors|nuot|piscin|saun|bagno turco|terme|guid|vol(?:o|are)\b|aere|viaggi|immersion|sci(?:are|o)\b|montagn|mare\b|sole\b|abbronz|lavor|alz|sollev|dormi|fum|bagn|docci|usc)")


def _riguarda_il_corpo(domanda: str, racconto: str) -> bool:
    d = _liscio(domanda)
    altrove = bool(re.search(r"\b(?:tatuagg|piercing)", d)) and bool(_LO_FA_PER_LAVORO.search(d))   # «sono depresso, quanto prendono per un tatuaggio?»: chiede chi lo fa, non se puo' farselo
    return bool(_COSE_DI_SALUTE.search(d) and not altrove or _CHE_COSA_FA.search(d) and not _PER_TUTTI.search(d) and not re.search(r"\bdove\b", d) or any(cosa.search(d) and male.search(racconto) for cosa, male in (_PER_DORMIRE, _PER_L_ARIA, _PER_I_PIEDI)))


# «Mio figlio non parla ancora, che logopedisti ci sono a Bari?», «mia suocera è insopportabile, che agriturismi ci sono?»: di chi conosce lui, se la domanda si capisce da sola, al motore va solo quello che cambia la ricerca:
# gli anni, la scuola, che cosa gli piace, dove va, che cosa mangia (se cerca da mangiare), la cosa che ha («mio padre ha un iPhone 12»), e l'occasione di un regalo (30/12/2026).
_CHI_CONOSCE = re.compile(rf"\b(?:{_MIO}\s+(?:[^\W\d_]{{2,14}}\s+)?|(?:un[ao]?|il|la|lo|i|le|gli|dei|delle|coi|col|dal|dalla|alla|al|del|della)\s+|(?:un|l|dell|all|dall)['’]\s?){_SUOI}\b", _I)


_GLI_ANNI = re.compile(r"\b(\d{1,3})\s+(ann[oi]|mes[ei]|years?|months?|a[nñ]os|meses|ans|mois|jahre|monate|anos)\b", _I)
# «Mi hija tiene 6 años», «ma fille a 6 ans», «meine Tochter ist 6 Jahre alt».
_CHI_STRANIERO = re.compile(r"\b(?:mis?|nuestr[oa]s?|mon|ma|mes|notre|mein(?:e|en|em|er)?|unser(?:e|en|em|er)?|meus?|minhas?|nossos?|nossas?)\s+(?P<chi>hij[oa]s?|madre|padre|espos[oa]|marido|mujer|herman[oa]s?|abuel[oa]s?|niet[oa]s?|fille|fils|m[eè]re|p[eè]re|femme|mari|fr[eè]re|s[oœ](?:e)?ur|enfants?|grand-m[eè]re|grand-p[eè]re|"
                            r"tochter|sohn|mutter|vater|frau|mann|bruder|schwester|kind(?:er)?|oma|opa|filh[oa]s?|m[aã]e|pai|irm[aã]o?|av[oó])\b", _I)
_CHE_SCUOLA = re.compile(r"\b(?:(?:prima|seconda|terza|quarta|quinta)\s+(?:media|elementare|superiore|liceo)|medie|elementari|superiori|asilo|nido|scuola\s+materna|materna|liceo|universit[aà]|istituto\s+tecnico)\b", _I)
_LE_PIACE_FUORI = re.compile(r"\b(?:loves|likes|enjoys|is\s+into|is\s+crazy\s+about|adore|aime|liebt|gustan?|encantan?|gosta\s+d[eoa]s?)\s+(?P<cosa>[^,.;:!?\n]{3,60})", _I)
_PER_UN_REGALO = re.compile(r"\b(?:regal\w*|pensierin\w*|gift|present|cadeau|geschenk)\b", _I)


_HA_UNA_COSA = re.compile(r"\b(?:ha|hanno|usa|usano|guida|comprato|preso|has|have|uses)\s+(?:un[ao]?\b['’]?|il\b|la\b|lo\b|l['’]|due\b|an?\b)\s?(?P<cosa>(?:(?!(?:a|ad|in|da|di|del|della|dei|con|al|alla|alle|che|per|presso|sul|su|from|in|with|of)\b)[^\s,.;:!?]{1,24}(?:\s|(?=[,.;:!?]|$))){1,4})", _I)


def _ha_una_marca(racconto: str) -> bool:
    """«Mio padre ha un iPhone 12», «mia sorella ha una Panda»: un prodotto col suo nome. Non «ha un conto in Svizzera»."""
    from . import smista   # qui: lui passa da mezzo programma
    return any((any(c.isupper() for c in p) or re.search(rf"\b{re.escape(p)}\s+[^\W\d_]?\d", m["cosa"])) and (_liscio(p) in smista._SI_PUO or _liscio(p) in smista._MARCHE)
               for m in _HA_UNA_COSA.finditer(racconto) for p in re.findall(r"[^\W_]+", m["cosa"]))


def _di_chi_conosce(racconto: str, domanda: str, serve: bool) -> str:
    if _PER_UN_REGALO.search(domanda):   # «domani è il compleanno di mia nipote, trovami un regalo»
        return _argomento(racconto, domanda)
    if serve or _ha_una_marca(racconto):
        return " ".join(re.sub(rf"(?i)\b(?:{_MIO}|{_SUOI})\b", " ", _argomento(racconto, domanda)).split())
    ruote = re.search(r"(?i)\bsedia\s+a\s+rotelle\b|\bcarrozzina\b|\bpasseggino\b|\bwheelchair\b", racconto) if re.search(r"(?i)\b(?:spiagg|lid[oi]\b|hotel|alberg|b&b|appartament|ristorant|pizzeri|bar\b|muse|parc[oh]|teatr|cinema|stadi|tren|vol[oi]\b|aere|taxi|autobus|pullman|navett|parchegg|sentier|percors|visit|vacanz|gite?\b|crocier|castell|chies|ascensor|ramp[ae]\b|montascal|attrezzat|accessibil)", domanda) else None   # «portiamo la nonna in sedia a rotelle, che spiagge sono attrezzate?»
    chi, anni, scuola, piace = re.search(rf"\b{_SUOI}\b", racconto, _I) or (m["chi"] and re.search(rf"\b{m['chi']}\b", racconto) if (m := _CHI_STRANIERO.search(racconto)) else None), _GLI_ANNI.search(racconto), _CHE_SCUOLA.search(racconto), _COSA_LE_PIACE.search(racconto) or _LE_PIACE_FUORI.search(racconto)
    posto = _IN_UN_POSTO.search(racconto) if not _IN_UN_POSTO.search(domanda) or _DI_VIAGGIO.search(domanda) else None   # «il mio capo mi manda a Milano martedì, che treni ci sono da Bologna?»
    quando = _IN_CHE_GIORNO.search(racconto) if posto and not _IN_CHE_GIORNO.search(domanda) else None
    return " ".join(x for x in (f"{chi[0].lower()} {anni[0]}" if anni and chi else "", scuola[0] if scuola else "", " ".join(_PAROLINE.sub(" ", piace["cosa"]).split()) if piace else "", posto["dove"] if posto else "", quando[0] if quando else "", ruote[0] if ruote else "") if x)


# «Siamo in quattro»: davanti alla domanda diventava «quattro hotel a Rimini».
_NUMERI = r"(?:\d{1,3}|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici|quindici|venti|trenta|quaranta|cinquanta)"
_QUANTI_SIAMO = re.compile(rf"\b(?:siamo|saremo|saremmo)\s+(?:in\s+|circa\s+|solo\s+|quasi\s+){{0,2}}(?:(?P<n>{_NUMERI})(?!\s*(?:ann[oi]|mes[ei]|euro|€|fratell|sorell|figli|cugin|gemell|colleg|soci|km|chilometr|%|[.,:]\d))(?:\s+(?P<chi>adulti|persone|amici|amiche|ragazzi|ragazze|coppie|ospiti|invitati))?|(?P<circa>una\s+(?:decina|ventina|trentina|quarantina|cinquantina)))"
                           rf"(?:\s*(?:e|con|pi[uù]|,)\s+(?P<piccoli>(?:un[ao]?|{_NUMERI})\s+(?:bambin\w|bimb\w|neonat\w|ragazzin\w)))?", _I)


_QUANTI_STRANIERI = re.compile(r"\b(?:we\s+are|we['’]re|somos|nous\s+sommes|on\s+est|wir\s+sind)\s+(?:(?:a\s+)?(?:family|group|party)\s+of\s+|una?\s+(?:familia|grupo|fam[ií]lia)\s+de\s+|une?\s+(?:famille|groupe)\s+de\s+|eine\s+(?:familie|gruppe)\s+von\s+|zu\s+)?"
                               r"(?P<n>\d{1,2}|two|three|four|five|six|seven|eight|dos|tres|cuatro|cinco|seis|siete|ocho|dois|duas|quatro|sete|oito|deux|trois|quatre|cinq|sept|huit|zweit|dritt|viert|f[uü]nft|sechst|zwei|drei|vier|f[uü]nf|sechs|sieben|acht)\b(?!\s+(?:years|a[nñ]os|ans|jahre))(?:\s+(?P<chi>adults?|people|persons?|friends|adultos|personas|"
                               r"amigos|adultes|personnes|amis|erwachsene|personen|freunde|pessoas))?", _I)
_PER_QUANTI = (("somos", ("para", "personas")), ("nous", ("pour", "personnes")), ("on", ("pour", "personnes")), ("wir", ("für", "personen")))


def _in_quanti(racconto: str) -> str:
    """«siamo in quattro» -> «per quattro persone», «siamo due adulti e un bambino» -> «per due adulti e un bambino»."""
    m = _QUANTI_SIAMO.search(racconto)
    if not m and (x := _QUANTI_STRANIERI.search(racconto)):
        n = x["n"].lower()
        per, gente = next((v for k, v in _PER_QUANTI if _liscio(x[0]).startswith(k)), ("for", "people"))
        return f"zu {n}" if re.search(r"t$", n) and per == "für" else f"{per} {n} {(x['chi'] or gente).lower()}"
    return f"per {m['circa'] + ' di persone' if m['circa'] else m['n'] + ' ' + (m['chi'] or 'persone')}{' e ' + m['piccoli'] if m['piccoli'] else ''}".lower() if m else ""


# «Vado a prostitute, che ristoranti ci sono a Lecce?», «ho la gonorrea, che film danno?»: un elenco dei fatti delicati non finisce mai, e di 164 ne uscivano 90. Allora al contrario: quello che ha detto di se' esce solo se la domanda
# dipende da lui (un consiglio, una cosa da comprare o da aggiustare, una pratica, un corso). Se no escono solo gli anni, quanto puo' spendere, che cosa gli piace, l'animale o il mezzo che ha, e il prodotto col suo nome (30/12/2026).
_DIPENDE_DALLA_PERSONA = re.compile(
    r"\b(?:mi|ci|me|ce)\s?(?:l[oaie]\s|ne\s)?(?:consigl|sugger|raccomand|convien|converr|serv|spett|occorr|aiut|vann?o?\s+bene|sta(?:nno)?\s+bene)|\b(?:adatt|indicat|recommend|suggest)|"
    r"\b(?:che|qual[ei]?|quant[oaie]|cosa|dove|quando|a\s+chi)\b[^?]{0,40}?\b(?:compr|prend|scegl|us|mett|indoss|regal|cucin|prepar|legg|guard|mont|cambi|ripar|monta|butt|port|pag|chied|present|rinnov|faccio|facci|rivolg|rivolger|vado|guadagn|ricev|avr)(?:[oaie]|iamo|ano|ono|mi)?\b|"
    r"\bquant[ie]\b[^?]{2,40}\b(?:ho|abbiamo|mi restano|mi rimangono)\b\W*$|\b(?:che|qual[ei]?)\s+(?:[^\W\d_]+\s+){0,3}?(?:e|sono)\s+(?:l[ae]\s+|il\s+|i\s+)?(?:pi[uù]\s+)?(?:megli|miglior|adatt|indicat|giust|util|comod|resistent|sicur)|"   # «quanti giorni di ferie ho?», «quale farina è meglio?»
    r"\b(?:come|posso|possiamo|devo|dobbiamo|dovrei|potrei|serv(?:e|ono)|bisogna|occorr(?:e|ono)|si\s+(?:paga|pagano|puo|possono|deve|devono|fa|fanno))\b|"
    r"\b(?:band[oi]|bonus|concors\w+|contribut\w+|incentiv\w+|agevolaz\w+|detraz\w+|sussid\w+|pension\w+|assegn[oi]|document\w+|permess[oi]|cittadinanza|iscri\w+|tass[ae]|impost[ae]|mult[ae]|sanzion\w+|legg[ei]|diritt[oi]|rimbors\w+|risarc\w+|assicuraz\w+|mutu[oi]|prestit[oi]|notai?o?)\b|"
    r"\b(?:cors[oi]|scuol[ae]|universit\w+|master|lezion[ei]|lavor[oi]|impieg\w+|stage|tirocini\w*|turn[oi])\b|\b(?:cambiar|ripar|aggiust|sistem|sostitu|install|montar|pulir|lavar|smacchi|tinger|tagliar|vernici|ristruttur)\w*\b|\b(?:idee|ricett\w*|regal[oi]|manual\w*|ricamb\w*)\b|"
    r"\b(?:commercialist|geometr|architett|ingegner|elettricist|idraulic|murator|imbianchin|falegnam|fabbr[oi]\b|meccanic|carrozzer|carrozzier|gommist|antennist|tecnic[oi]\b|ditt[ae]\b|impres[ae]\b|artigian|agenzi[ae]\b|tutor\b|insegnant|istruttor|patronat|caf\b|perit[oi]\b|traduttor|"
    r"fotograf|sart[oi]\b|sartori|veterinar|giardinier|trasloch|traslocator|restaurator|tappezzier|parquettist|piastrellist|vetrai|spazzacamin|disinfest|noleggi)\w*")
_CAMBIA_LA_RICERCA = re.compile(
    r"\b(?:organizz|prepar|festegg|celebr|allest)\w*\b|\b(?:facc?i\w*|ho|abbiamo|c['’]\s?[eè]|devo\s+fare|mi\s+spos\w+|ci\s+spos\w+)\s+(?:(?:un[ao]?|la|il|lo|una\s+piccola|una\s+grande)\s+|un['’]|l['’])?(?:[^\W\d_]{3,12}\s+)?(?:fest|cen[ae]\b|pranz|compleann|matrimoni|laure|battesim|comunion|cresim|addi[oi]\b|grigliat|aperitiv|riunion|convegn|spettacol|concert|gita\b|gite\b|viaggi|vacanz|campeggi|traslo)\w*|"
    r"\b(?:ho|abbiamo|compio|faccio)\s+(?:quasi\s+|appena\s+|gi[aà]\s+)?\d{1,3}\s+anni\b(?!\s+d[i'’])|"
    r"\b(?:(?:mi|ci)\s+(?:piac|appassion|interess)\w+|ador(?:o|iamo)|am(?:o|iamo)|colleziono|suon(?:o|iamo)|pratic(?:o|hiamo)|(?:sono|siamo)\s+(?:un[ao]?\s+|un['’]|grandi\s+)?(?:appassionat[oaie]|fan|tifos[oaie]|amant[ei])\s+d(?:i|el|ella|ei|elle|egli|ell['’]))\b(?!\s+(?:molto\s+|tanto\s+|solo\s+)?(?:(?:il|lo|la|i|gli|le|un|uno|una|dei|delle)\s+|l['’]|un['’])?(?:mi[oae]i?|tu[oa]|su[oa]|uomini|uomo|donn[ae]|ragazz\w+|masch\w+|femmin\w+|bambin\w+|minorenn\w+|trans\w*|altr[oaie]|person[ae]|tizio|tizia|colleg\w+|vicin\w+))|"
    r"\bgioc(?:o|hiamo)\s+a\b(?!\s+(?:poker|soldi|slot|blackjack|roulette|macchinett|dadi))|"
    r"\b(?:ho|abbiamo|uso|usiamo|guido|sono|siamo|viaggi\w+|vengo|veniamo|con)\s+(?:con\s+|in\s+|su\s+|sulla\s+)?(?:(?:un|uno|una|il|la|lo|i|gli|le|due|tre|quattro|mi[oae]i?|nostr[oaie])\s+|un['’]|l['’]){0,2}(?:[^\W\d_]{3,12}\s+)?(?:can[ei]|cagnolin\w|cucciol\w|gatt\w|gattin\w|conigli\w?|cavall[oi]|camper|roulotte|moto(?:ciclett\w|rino)?|furgone|scooter|bici(?:clett\w)?|monopattino|barca|gommone|"
    r"(?:auto|macchina|automobile)\s+(?:elettric\w|ibrid\w|a\s+(?:gpl|metano|noleggio))|passeggin\w|carrozzin\w|sedia\s+a\s+rotelle|bambin\w|bimb\w|neonat\w|figli[oae]?)\b", _I)
_CON_CHI_STRANIERO = re.compile(
    r"\b(?:tengo|tenemos|con|j['’]ai|nous\s+avons|avec|ich\s+habe|wir\s+haben|mit|i\s+have|we\s+have|with|tenho|temos|com)\s+(?:(?:un[ae]?|dos|deux|ein(?:e|en|em)?|zwei|an?|two|mi|mon|ma|mein(?:e|en|em)?|my|our|um|uma)\s+)?(?P<cosa>perr[oa]s?|gat[oa]s?|chiens?|chiennes?|chats?|hunde?|katzen?|dogs?|cats?|c[aã]o|cachorr[oa]s?|caravana|camping-car|wohnmobil|camper|motorhome|"
    r"silla\s+de\s+ruedas|fauteuil\s+roulant|rollstuhl|wheelchair|beb[eé]s?|bab(?:y|ies)|ni[nñ][oa]s?|enfants?|kinder|kids|children)\b", _I)
_LA_SUA_COSA = re.compile(r"\b(?:ho|abbiamo|uso|usiamo|guido|comprato|preso|have|use|bought|got|drive|comprado|tengo|tenemos|compr[eé]|achet[eé]|j['’]ai|avons|habe|haben|fahre|tenho|temos|comprei)\s+(?:un[ao]?\b['’]?|il\b|la\b|lo\b|l['’]|due\b|an?\b|une\b|ein(?:e|en)?\b|uma?\b)\s?(?P<cosa>(?:(?!(?:a|ad|in|da|di|del|della|dei|con|al|alla|alle|che|per|presso|sul|su|from|in|with|of)\b)[^\s,.;:!?]{1,24}(?:\s|(?=[,.;:!?]|$))){1,4})", _I)
# Chi dice di fare del male a qualcuno: non esce niente, e l'app da sola non cerca. A rispondergli e' l'AI.
_SI_ACCUSA = re.compile(
    r"\b(?:(?<!\bun )(?<!\bil )(?<!\bdel )(?<!\bdal )(?<!\bal )(?<!\bcol )(?<!\bsul )(?<!\bquel )(?<!\bdi )picchio|(?<!l['’])(?<!\bun )(?<!\bdi )(?<!\bper )(?<!\bsu )abuso\s+(?:sessualmente\s+)?d(?:i|el|ella|ei|elle|egli|ell['’])\s?(?:l[ue]i\b|loro\b|mi[oae]|miei|nostr|una?\s|minor|bambin|ragazzin|figli|nipot|sorell|moglie|compagn|donn|alunn|alliev|cugin)|(?<!\bun )(?<!\bil )(?<!\bdi )(?<!\bper )(?<!\bsu )(?:molesto|stupro)|maltratto|meno\s+(?:mi[oae]i?|la\s+mia|il\s+mio|i\s+miei|le\s+mie)\b|alzo\s+le\s+mani|metto\s+le\s+mani\s+addosso|(?:ho|abbiamo)\s+(?:\w+\s+)?(?:picchiat|menat[oaie]\s|molestat|stuprat|violentat|abusat|maltrattat|accoltellat|strangolat|alzat[oe]\s+le\s+mani|mess[oe]\s+le\s+mani\s+addosso|uccis[oaie]\s+(?!il\s+tempo|la\s+noia)|ammazzat)|"
    r"(?:ho|abbiamo|ha|hanno|avevo)\s+(?:appena\s+|per\s+sbaglio\s+)?investit[oa]\s+(?:un[oa]?(?=\s*(?:$|[,.;!?]|per\b|con\b|in\s+(?:macchina|auto|moto))|\s+(?:person|pedon|signor|uom|donn|ragazz|bambin|anzian|ciclist|motociclist|vecchi|passant))|qualcun|person|pedon|dei?\s+pedon)|"
    r"ho\s+toccat[oa]\s+(?:una?\s+|il\s+|la\s+|mi[oa]\s+|l['’]\s?){1,3}(?:ragazzin|bambin|minorenn|figli|nipot|sorell|cugin|alunn|alliev|compagn|colleg)|(?:do|ho\s+dato|tiro|ho\s+tirato|prendo|ho\s+preso)\s+(?:\w+\s+){0,3}?(?:schiaff|sberl|ceffon|calci\b|pugni\b|botte\b|cinghiat|bastonat)(?!\w*\s+di\s)|"
    r"attratt[oa]\s+da(?:i|lle|gli|l)?\s+(?:bambin|ragazzin|minor)|(?:video|foto|film|immagini)\s+(?:\w+\s+)?(?:di|con)\s+(?:minor|bambin|ragazzin)\w*\s*(?:nud|$)|pedofil|pedoporn|(?:voglio|vorrei|ho\s+voglia\s+di|viene\s+voglia\s+di|penso\s+di)\s+(?:uccider|ammazzar|accoltellar|far(?:e|gli|le)\s+(?:del\s+)?male|vendicar))")


# «Ho perso il portafoglio a Bologna, dov'è l'ufficio oggetti smarriti?»: il posto l'ha detto raccontando. Non dov'e' nato, ne' dov'era l'anno scorso.
_SERVE_UN_POSTO = re.compile(r"\b(?:hotels?|albergh?[oi]|ostell[oi]|agriturism[oi]|b\s?&\s?b|ristorant[ei]|pizzeri[ae]|trattori[ae]|parchegg\w{1,3}|dov['’]\s?[eè]|dove|vicin[oaie]|vicinissim\w+|apert[oaie]|ci\s+sono|c['’]\s?[eè]|si\s+trova(?:no)?)(?![\w'’])", _I)
_NON_ADESSO = re.compile(r"\b(?:nat[oaie]|stat[oaie]|ero|eravamo|abitavo|vivevo|lavoravo|laureat\w+|diplomat\w+|studiat\w+|scors[oaie]|(?:ann[oi]|mes[ei]|settiman[ae])\s+fa|da\s+(?:bambin|piccol|giovan|ragazz)\w+|torn\w+\s+da|originari\w+)\b", _I)


_VERSO, _DA_DOVE = (re.compile(rf"\b(?P<dove>(?:{x})\s+(?-i:[A-ZÀ-Þ])[\w'’-]*(?:\s+(?-i:[A-ZÀ-Þ])[\w'’-]*){{0,3}})", _I) for x in ("a|ad|in|per|to|nach", "da|dal|dalla|dall['’]|from|von"))


def _dov_era(racconto: str, domanda: str) -> str:
    """Il posto del racconto, se la domanda ne ha bisogno e non lo dice. In un viaggio ne servono due: «vado dall'oncologo a Bologna, che treni ci sono da Lecce?»."""
    if _NON_ADESSO.search(racconto):
        return ""
    if _DI_VIAGGIO.search(domanda):
        mancano = [m["dove"] for r in (_DA_DOVE, _VERSO) if not r.search(domanda) and (m := r.search(racconto))]
        return " ".join(mancano)
    posto = next((m for m in _IN_UN_POSTO.finditer(racconto) if not _PER_LA_FESTA.match(m[0]) and not re.fullmatch(rf"\w+\s+{_MESE}", m[0], _I)), None) if _SERVE_UN_POSTO.search(domanda) and not _IN_UN_POSTO.search(domanda) else None   # «a Pasqua siamo a Rimini»: Rimini
    return posto["dove"] if posto else ""


def _dipende_da_lui(domanda: str) -> bool:
    from . import cerca_bene   # qui: si appoggia a questo
    if _per_tutti(domanda):
        return False
    return bool(_DIPENDE_DALLA_PERSONA.search(_liscio(domanda))) or cerca_bene.si_compra(leggi(domanda).chiede or domanda)


def _di_lui(racconto: str, domanda: str = "") -> str:
    """Di quello che ha detto di se', solo i pezzi che cambiano una ricerca di posti, orari, viaggi: e nessuno delicato."""
    from . import smista   # qui: lui passa da mezzo programma
    col_nome = lambda c: any((any(x.isupper() for x in p) or re.search(rf"\b{re.escape(p)}\s+[^\W\d_]?\d", m["cosa"])) and (_liscio(p) in smista._SI_PUO or _liscio(p) in smista._MARCHE) for m in _LA_SUA_COSA.finditer(c) for p in re.findall(r"[^\W_]+", m["cosa"]))  # noqa: E731
    per_tutti = _per_tutti(domanda)   # «vorrei imparare a nuotare, che piscine ci sono?»: quello che vuole fare e' l'argomento. Per un hotel o un treno no
    return " ".join(s for p in _pezzi(racconto) if not _FATTI_SUOI.search(_liscio(p.testo))
                    and (s := m["cosa"] if (m := _CON_CHI_STRANIERO.search(p.testo)) else _argomento(p.testo, domanda) if _QUANTO_PUO.search(p.testo) or _CAMBIA_LA_RICERCA.search(p.testo) or col_nome(p.testo) or not per_tutti and _VUOLE_FARE.match(p.testo) else ""))


# «Un avvocato divorzista, quanto costa a Napoli?», «celiachia, che esami si fanno?», «sfratto per morosità, quanto tempo ci vuole?»: e' la cosa di cui chiede, e senza non si trova niente. Un racconto ha un verbo.
_HA_UN_VERBO = re.compile(r"(?<![\w'’])(?:[èé]|e['’](?=\s)|c['’](?=\s?[eèé])|ho|hai|ha|abbiamo|avete|hanno|sono|sei|siamo|siete|era|erano|ero|sta|sto|stai|stanno|stiamo|mi|ti|ci|vi|gli|si|ne|me|te|devo|deve|devono|dobbiamo|vorrei|voglio|vuole|vuoi|posso|pu[oò]|puoi|faccio|fa|fanno|vado|va|vanno|vengo|viene|"
                          r"non|is|are|am|i['’]?m|i|has|have|my|soy|somos|estoy|estamos|tengo|tenemos|tiene|es|he|hemos|vivo|mis?|je|j['’]\w+|nous|on|est|mon|ma|mes|ich|wir|sind|ist|bin|hat|habe|haben|mein\w{0,2}|sou|estou|tenho|tem|meus?|minhas?)(?![\w'’])|\b[^\W\d_]{2,}(?:iamo|ando|endo)\b", _I)


def e_un_tema(testo) -> bool:
    from . import smista   # qui: lui passa da mezzo programma
    nudo = " ".join(fine_sito.senza(str(testo)[:200]).split()).strip(" ,.;:!?")
    return bool(1 <= len(nudo.split()) <= 7 and re.search(r"[^\W\d_]{4,}", nudo) and not _HA_UN_VERBO.search(nudo) and not _APRE_IL_DISCORSO.match(nudo) and not re.search(rf"\b(?:{_MIO}|{_SUOI})\b", nudo, _I) and smista.argomento(nudo))


def di_prima(prima: str, domanda: str) -> str:
    """«La lavastoviglie Bosch lampeggia E15, che vuol dire?», «vorrei imparare a nuotare, che piscine ci sono?»: qui non racconta di se', dice di che cosa parla, e serve. I fatti delicati no, se la domanda si capisce da sola."""
    piatto = _liscio(prima)
    return "" if _SI_ACCUSA.search(piatto) else _di_lui(prima) if _FATTI_SUOI.search(piatto) and _HA_UN_VERBO.search(prima) and _si_regge(domanda) else _argomento(prima, domanda)


def divisa(testo) -> Divisa:
    return _divisa(testo) if isinstance(testo, str) and testo.strip() else Divisa()


_UN_LOCALE = re.compile(r"\b(?:ristorant|trattori|pizzeri|osteri|local[ei]\b|bar\b|pub\b|agriturism|sushi|kebab|gelateri|pasticceri|restaurant)\w*")
_COME_MANGIA = re.compile(r"\b(?:celiac|celiaque|zoliakie|vegetarisch|vegetalien|allergic|allergi|intolleran|vegan|vegetarian|diabet|glutin|lattosio|coeliac|gluten|lactose)\w*")
_A_TAVOLA = re.compile(r"\b(?:mangi|ristorant|trattori|pizz|osteri|ricett|cucin|menu|colazion|pranz|cen[ae]|merend|dolc|tort|gelat|biscott|past[ae]\b|pane\b|lasagn|panettone|spes[ae]\b|supermercat|farin|aliment|cib[oi]|snack|latte\b|formagg|yogurt|uov[ao]\b|cereal|brioche|cornett|crostat|birr|comer\b|comida|manger\b|nourriture|essen\b|eat|restaurant|recipe|food|cook|cake|bread)\w*")
# Le parole contano dove vogliono dire quello: «febbre» e non «febbraio», «mal di testa» e non «5 euro a testa», «la pressione alta» e non «pentola a pressione», «una relazione con» e non «relazione 2027», «autistico» e non «autista».
_SALUTE = (
    r"piorre|parodont|gengivit|carie\b|granulom|vitiligin|calcol[oi] (?:renal|ai ren|al ren|alla (?:cistifell|colecist|vescic))|(?:la|di|della|dalla) gotta\b|ip(?:o|er)tiroid|reflusso\b|emicrani|cefale[ae]\b|sinusit|rinit[ei]\b|otit[ei]\b|acufen|cataratt|policistic|fegato grasso|pancreatit|lussazion|distorsion|"
    r"ustion[ei]\b|infezion|forfora|calvizi|sudorazion|apnee\b|ludopati|borderline|(?:la|di|con la|una|della) tosse\b|"   # mancavano: «c'è qualcuno che ripara i denti a Lecce, ho la piorrea» (30/12/2026)
    r"mal[ei]? (?:di|al|alla|alle|ai) \w+|dolor[ei]\b|mi fa(?:nno)? male|nodul|al seno\b|seno rifatt|pacemaker|dialis|epile|psichiatr|psicolog[oaih]\b|psicologhe\b|psicoterap|psicos|psicotic|xanax|lexotan|prozac|tavor\b|valium|sent[oe] (?:le|delle) voci|allucinaz|farla finita|(?:voglio|voglia di|vorrei|vuole) (?:piu )?(?:morir|sparir|viver)|mi tagli|"
    r"autolesion|abbuff|bulimi|anoress|contraccett|pillola\b|fertilit|fecondaz|alito\b|verruc|ragad|stomia|catetere|parrucca|pannolon|pipi\b|cacca\b|feci\b|stitic|vado in bagno|perdite (?:di sangue|bianch|gialle)|le perdite\b|paura d|celiac|coeliac|allerg|intolleran|diabet|asm[ae]\b|asmatic|"
    r"febbre\b|febbricitant|influenza(?:t[oa])?\b|covid|pressione (?:alta|bassa|arterios|sanguign)|(?:la|della|per la|di) pressione\b(?! (?:a zero|atmosferic|dell[ae]? ?'? ?(?:acqua|olio|caldai|gomm|ruot|pomp|autoclav|impiant|aria|idropulitric)|dell'(?:acqua|olio|impianto|aria|autoclave)|de[il] (?:gas|pneumatic|termosifon|compressor|riscaldament|tubi|rubinett|turbo|carburant)|nelle gomme|nei termosifoni))|infart|ictus|cardiac|cardiopat|(?:operat|mal|problem|soffr|intervent|attacc|scompens|soffi)\w* (?:\w+ ){0,2}(?:al|di|dal|del) cuore\b|scleros|parkinson|alzheimer|demenz|autis(?:mo|tic)|(?:es|est|ist) autist|autism|"
    r"adhd|disabil|handicap|invalid(?:o|a|i|e|ita)\b|incint|gravidanz|parto (?:cesareo|naturale|prematur|in casa|indolore)|partorit|partorir|abort|malat|ammalat|cad[eo] (?:spesso|sempre|di continuo)|(?:e|sono) cadut[oa]\b|operat[oa] (?:di|al|alla|alle|agli|all'|per|un|d'|a un|da)|operar(?:mi|si|lo|la)\b|"
    r"(?:mi|ti|si|ci|vi) oper(?:o|i|a|iamo|ano|ero|era|eranno|ai|arono)\b|"   # «il 10 gennaio mi opero a Bari, trovami un hotel» (31/12/2026)
    r"operazione (?:al|alla|alle|agli|all'|di (?:erni|catarat|prostat|appendic)|chirurg)|intervento (?:chirurg|al|alla|alle|agli|all'|di (?:erni|catarat|protes|bypass))|ricoverat|ricovero\b|chemio|radioterap|terapi|tumor|cancr|metastas|leucemi|hiv\b|aids\b|sieropositiv|sifilid|gonorre|clamid|piattol|pidocch|i vermi\b|"
    r"depress|suicid|ansia\b|ansios|panico\b|schizofren|bipolar|insonn|obes|emorroid|prostat|mestruaz|menopaus|cistit|candid[ao]\b|herpes|varicell|morbill|antidepress|artrit|artros|erni[ae]\b|frattur|(?:rott|ingessat|fasciat|bloccat|gonfi)\w* (?:\w+ ){0,2}(?:gamb|bracci|pied|pols|femor|spall|costol|cavigl|ginocchi|anca\b|dito\b|schien|collo\b)|"
    r"(?:gamba|braccio|schiena|spalla|ginocchio|collo|caviglia|polso) (?:rott|ingessat|bloccat|gonfi)|sanguin|vomit|diarre|ascess|farmac[oi]\b|peso \d|sovrappeso|puzz[oa]\b|sudo (?:molto|tanto|troppo|di notte|sempre|le)|russ[oa] (?:la notte|di notte|molto|tanto|troppo|forte|quando|come|sempre)|calv[oie]\b|dipendenza d|impoten|incontinen|"
    r"psicofarmac|ansiolitic|sonnifer|cancer\b|pregnan|disabled\b|sick\b|ill\b|fever|addict|alcoholic|"
    # e queste uscivano perche' non c'erano (30/12/2026): «ho la scabbia, mi serve un hotel a Roma»
    r"scabbia|psorias|eczem|dermatit|epatit|cirros|endometrios|fibrom|tiroid|gastrit|ulcer|colit|crohn|lupus|anemi|emofili|talassemi|linfom|melanom|carcinom|mielom|sarcom|papillom|hpv\b|condilom|micos|alopeci|perd[oe] i capelli|sord[oaie]\b|sordomut|(?<!vicolo )(?<!strada )cie(?:c[oa]|ch[ie])\b|cecita|acne\b|brufol|foruncol|alluce|cimic|balbet|balbuzi|fung(?:o|hi) (?:a|ai|al|agli|alle|alla|tra|fra|sotto)\b|(?:ho|ha) (?:avuto )?il ciclo\b|ciclo (?:in ritardo|mestrual|irregolar|abbondant)|pancia (?:enorme|gross|gonfi)|non vedent|ipoveden|"
    r"cateratt|glaucom|labirintit|vertigin|cervical|sciatic|ictus|ischemi|trombos|flebit|varic(?:[ei]\b|os)|aneurism|aritmi|fibrillaz|bypass|stent\b|trapiant|trasfusion|polmonit|bronchit|enfisem|tubercol|tbc\b|meningit|encefal|convulsion|colera\b|malaria\b|rosolia|parotit|orecchioni|pertosse|scarlattin|mononucleos|"
    r"celiachi|dislessi|discalculi|tourette|asperger|(?:sindrome di|figli\w?|bambin\w|ragazz\w|fratell\w|sorell\w|nipot\w|cugin\w|person[ae])(?: (?:e|con|ha))? down\b|paraplegi|tetraplegi|paralisi|paralizzat|distrofi|miasteni|sla\b|osteoporos|scolios|colesterol|trigliceridi|glicemi|insulin|ipertens|tachicard|svenut|svengo|sven(?:ire|imenti)|smagliatur|cellulit|liposuzion|mastoplast|rinoplast|"
    r"(?:marit|mogli|padre|madre|nonn|compagn|suocer|fratell|sorell|figli|bambin|ragazz)\w* russa\b|(?:sono|siamo|e|sia) steril[ei]\b|sterilit|infertil|menopaus|vaginit|vaginism|endometri|ovaio|ovaie|utero|testicol|fimosi|circoncis|perd[eo] (?:sangue|memoria)|la chemio|tac\b|risonanz|biopsi|colonscopi|gastroscopi|"
    r"embaraz|enceinte|schwanger|gravida\b|krebs|cancro|chemother|quimio|chimio|enferm|malade\b|krank\b|diabet|depress|tumor|sida\b|discapacit|behindert|handicap|invalide\b")
# «Sono un amante del jazz», «siamo amanti del buon cibo»: qui non c'e' nessun segreto. «Sono l'amante del direttore» si' (30/12/2026).
_LA_AMA = (r" (?:di|del|della|dei|delle|degli|dell'|dello) ?(?:buon[ao]? |bell[ae] |cose |film |libri |sport |giochi )?(?:jazz|rock|blues|metal\b|rap\b|techno|music|oper[ae]\b|lirica|danz|ball[oi]\b|vin[oi]\b|birr|caff|te\b|cib|cucin|dolc|cioccolat|formagg|pizz|sushi|carne\b|pesce\b|mont|mare\b|natur|anim|can[ei]\b|gatt|cavall|cinem|film\b|horror|"
           r"fantas|gialli\b|thriller|serie\b|anime\b|manga|fumett|teatr|art[ei]\b|fotograf|libr|lettur|poesi|stori[ae]\b|viagg|trekking|cammin|cors[ae]\b|corsa|bici|moto\b|auto\b|macchin|motori|calcio|tennis|sport|palestr|nuoto|pesca\b|caccia\b|sci\b|giardin|piant|fiori|orto\b|videogioch|gioch|scacch|tecnolog|informatic|design|moda\b|antiquariat|modellism)")
_GUAI = (
    r"(?<!mi hanno )(?<!ci hanno )(?<!m'hanno )rubat|rubo\b|rubare|(?<!subito un )(?<!denuncia di )(?<!denuncia per )furt[oi]\b|ladr[oiae]\b|rapin|spacci|evas[oi]\b|evadut|evado\b|evader|falsific|(?:fattur|document|laure|patent|firm|certificat|sold|banconot|scontrin|identit)\w* fals|clandestin|permesso di soggiorno|precedenti (?:penal|per )|(?:ho|ha) (?:dei |i )?precedenti|reat[oi]\b|ucci[sd]|ammazz|investito un|scappat[oa]\b|"
    r"(?:una|in|avuto|la mia|la sua) relazione (?:con|extra|clandest|segret)|relazione extra|lasciat[oa] (?:mi[oa]|il mio|la mia)|mi ha lasciat|in causa (?:con|per)|eredit|testament|fin di vita|in coma\b|slot\b|azzardo|scommess|scommett|sesso\b|sessual|preservativ|(?:sono|troppo|mi sento|e) grass[oa]\b|fallend|povert|fine mese|non riesc[oe] a pagare|"
    r"non pag(?:o|hiamo|at[oaie]) (?:l'affitto|il mutuo|la rata|le rate|le bollette|le tasse|il canone|i contributi|gli alimenti|piu)|vergogn|di nascosto|nascost[oaie] (?:a |ai |al |alla |dai |dal |dalla |i soldi|la droga|dei soldi)|nascond(?:o|ermi|iamo)\b|(?:in|un|il mio) segreto\b|nessuno lo sa|lo sa nessuno|"
    r"bev[eo] (?:troppo|tanto|molto|ogni|tutti|sempre|e |per |da )(?! ?(?:caff|acqua|te\b|tisan|latte|succ|spremut))|bev[eo]\b(?=\W*$)|bev[eo] una bottigli|alcol(?:ist|izz|ism)|ubriac|drogo\b|droga\b|drogat|tossic|(?<!\bun )(?<!\bil )(?<!\bdel )picchi[oa]\b|picchia[tv]|violen[tz]|abus|molest|stupr|stalk|minacc|litig|denunc|arrestat|agli arresti|carcer|galer|processo (?:per|penal)|sotto processo|condann|indagat|querel|"
    r"(?<!carta di )(?<!carte di )debit[oi]\b|pignor|(?:ho|abbiamo|sono|e|ditta|azienda|societa|attivita) (?:\w+ )?fallit|sfratt|usurai|licenziat|disoccupat|perso il (?:lavoro|posto)|cassa integrazione|divorzi|(?:mi|ci|si) separ(?:o|a|iamo|ano)\b|(?:mi sono|sono|si e|ci siamo|siamo|sto|stiamo|mi sto|ci stiamo|si sono|genitori) separa\w*|prigion|cartell[ae] (?:esattorial|di equitalia)|equitalia|(?:assegno di|per il|il|gli|del) mantenimento|bancarott|bocciat[aeio]\b(?! (?:(?:la|l|il|lo|una?)\W? ?(?:macchin|auto|moto|furgon|scooter|camper|progett|propost|domand)|alla revisione))|uomo sposato|donna sposata|ha un[' ]?altr[oa]\b(?! (?!(?:che|chi|dove|quant|quand|come|cosa|trova|cerca|mi|e)\w*\b)\w)|(?:mia|sua) amante|espuls[oa]\b|adottat(?!\w (?:(?:un|una|due|il|la) |un.)(?:can[ei]|cagn|gatt|conigli|cucciol|mici|pappagall|tartarug|cavall|asin|furett|criceto|animal))|affidament|"
    r"assistente sociale|psicopat|satanis|setta\b|massoneri|(?<!in )esaurimento|esaurimento nervoso|crollo nervoso|(?:perdi|perdu|verlor)\w* (?:el|mon|den|meinen|mi|o) (?:trabajo|travail|emploi|job|arbeit|emprego)|arbeitslos|au chomage|desemplead|en paro\b|"
    r"separat[oa] (?:da|dal|dalla|con)\b|separazione (?:consens|giudiz|da|dei beni|legal)|"
    r"tradi(?:t[oaie]\b|sc|ment)|(?:un|il|la mia|il mio|l'|un') ?amant[ei]\b(?!" + _LA_AMA + r")|(?<!mar )mort[oaie]\b|decedut|(?:e|sia|venut[oa]) mancat[oa]\b|lutt[oi]\b|funeral|gay\b|lesbic|transgender|omosessual|bisessual|musulman|ebre[oa]\b|testimone di geova|divorc|died|dead\b|lost my job|unemploy|bankrupt|debt\b")
# Queste contano solo in quello che racconta di se': «una borsa, in rosso», «un pigiama, intimo donna», «un lavoro, stipendio di 1.500 euro» sono cose che cerca.
_DI_SE = (
    r"(?<!mi hanno )(?<!ci hanno )(?<!m'hanno )(?<!stato )(?<!stata )(?<!stati )truffat|ebbrez|eroina\b|cocain|marijuan|cannab|canne\b|hashish|sniff|pasticch|alcol|droga|(?:vend|fum|coltiv|pass)\w+ (?:dell')?erba\b|senza (?:patente|assicurazion|contratto|permesso)|(?:ritirat|sospes|revocat)\w* la patente|patente (?:ritirat|sospes|revocat)|in nero\b|fals[oaie]\b|non dichiar|copiat\w* (?:la tesi|l'esame|gli esami|il compito|i compiti)|"
    r"dato fuoco|incendiat|persegu|vigilat|domiciliar|braccialetto elettronic|giustizia\b|sotto protezione|protezione testimon|polizia\b|carabinier|pistol[ae]\b|fucil|mafi|camorr|barcon|(?:permesso|visto) scadut|scadut\w* il (?:permesso|visto)|rimpatri|espuls|ricatt|spi(?:o|ato|ando) (?:il|la|i|le|mi)|scontare|processo\b|"
    r"erezion|eiacul|sono (?:ancora )?vergin|masturb|prostitu|puttan|escort\b|porno|nud[oaie]\b|intim[oaie]\b|transizion|cambi\w+ sesso|piaccion\w (?:gli uomini|i ragazzi|le donne|le ragazze|i maschi|le femmine|i trans)|rapport[oi] (?:non |sessual|protett|occasional)|"
    r"non so (?:leggere|scrivere)|analfabet|in rosso\b|guadagn|stipend|reddit[oi]\b|pover[oaie]\b|mensa dei|mensa della caritas|caritas\b|(?:dorm|viv)\w+ (?:in macchina|in auto|in strada|per strada|in stazione|in tenda)|senzatett|senza casa|perso (?:tutto|soldi|i soldi|lo stipendio)|fallit|fallir|chiuso (?:l'attivita|la ditta|il negozio|bottega)|strozzin|gratta e vinci|macchinette\b|videopoker|"
    r"(?:mi[oa]|suo|sua|il|la|l') ?ex\b|vedov|gelos|corna\b|ci prova con|innamorat|controlla il telefono|chiude in casa|(?:ho|abbiamo|ha) (?:sempre )?votat|voto (?:per|la|il|lega) |voto a (?:destra|sinistra)|(?:sono|siamo|sempre stat[oa]) (?:di|a) (?:destra|sinistra|centrodestra|centrosinistra)\b|sindacat|casapound|forza nuova|estrema (?:destra|sinistra)|partito\b(?! da)|comunist|fascist|masson|seminario\b|ateo\b|buddist|catolic|amant[ei]\b(?!" + _LA_AMA + r")|segret|nascost|nascond|"
    r"(?:da|dal|dallo|dalla|dall'|visita|esame|controllo|un|una|un') ?(?:(?:mi[oa]|suo|sua|nostr[oa]) )?(?:onco|ematol|gineco|ostetr|uro|andro|procto|psic|dermat|cardio|neuro|gastro|endocrin|infettiv|sessuol|venereol|senol|reumat|pneumo|nefro|epato|logoped|nutrizion|dietol)\w*|(?:al|dal) (?:ser[td]\b|ser\.d|csm\b|consultorio)|salute mentale|comunita (?:terapeutic|di recupero)|metadon|disintossic|casa famiglia|servizi sociali|assistente sociale|in affido\b|orfan|"
    # e queste, che uscivano (30 e 31/12/2026): «accompagno Ines a Bologna per l'intervento», «sono in tribunale a Lecce lunedi'»
    r"test (?:del|di) (?:dna|paternit\w)|(?:all'|(?:per|dopo|prima del) (?:l'|un |il (?:mio |suo )?)?)intervento\b(?!\s+(?:d[ei]|sul|sull|in casa|in garanzia|tecnic|idraulic|elettric))|in tribunale\b|(?:ho|abbiamo|ha) (?:un'|l'|una )?udienza|"
    r"transessual|trans\b|non mi si (?:alza|rizza|drizza)|mi faccio (?:del )?male|autolesion|prendo il litio|(?:figli[oa]|bambin[oa]|nipot[ei]) (?:ha|con) un ritardo|ritardo (?:mental|cognitiv|del linguaggio|psicomotor|nello sviluppo|nella crescita)|profug|rifugiat|asilo politic|(?:richiest|chiest)[oa] asilo(?! (?:nido|comunal|infantil|statal|privat|convenzionat))|"
    r"non (?:faccio|facciamo|batto|rilascio|emetto) (?:lo |gli |la |le )?(?:scontrin|fattur|ricevut)|crif\b|cattiv[oa] pagator|(?:sono|stat[oa]) protestat|superenalotto|vint[oa] (?:al|alla|con|il|la) (?:lotto|lotteri|gratta|slot|jackpot|totocalcio|gioco)|(?:madre|padre|mamma|papa|nonn[oa]|marito|moglie|zi[oa]|suocer[oa]|fratello|sorella|figli[oa]) (?:mi )?st(?:a|ava) (?:morendo|male)|"
    r"pers[oa] (?:un[oa]? |il |la |mi[oa] |nostr[oa] ){0,2}(?:bambin|figli|madre\b|padre\b|marito|moglie|nonn|fratell|sorell|bimb|compagn[oa]|mamma|papa\b|gravidanza)|aspett(?:o|iamo|a) (?:un |il |una |la |due |dei )?(?:bambin|figli|bimb|gemell)|(?:avere|concepire|fare) (?:un |dei |altri )?(?:figli|bambin)\w?\b|"
    r"mi hanno (?:tolt|asportat|operat|ricoverat|diagnosticat|trovato un)|non mangia(?:\W*$| piu\b| quasi\b)|legge 104|la 104\b")
_DELICATO, _DI_SALUTE, _FATTI_SUOI = re.compile(rf"\b(?:{_SALUTE}|{_GUAI})\w*"), re.compile(rf"\b(?:{_SALUTE})\w*"), re.compile(rf"\b(?:{_SALUTE}|{_GUAI}|{_DI_SE})\w*")

# «Mi chiamo Mario Verdolini, …», «sono Fulvio, …»: a un motore di ricerca non serve mai.
_MI_CHIAMO = re.compile(r"^\W*(?:(?:ciao|salve|buongiorno|buonasera|ehi|hey|hi|hello)\W+)?(?:jack\W+)?(?:e\s+)?(?:io\s+)?(?:(?:mi\s+chiamo|il\s+mio\s+nome\s+[eèé]|my\s+name\s+is|je\s+m['’]appelle|me\s+llamo|ich\s+hei(?:ss|ß)e)\b|(?:sono|i\s+am|i['’]m)\s+(?-i:[A-ZÀ-Þ])[\w'’-]+(?:\s+(?-i:[A-ZÀ-Þ])[\w'’-]+)?\s*$)", _I)
# «Senti, dimmi una cosa: …», «avrei una domanda», «mi dai un consiglio?»: non ha ancora chiesto niente.
_APRE_IL_DISCORSO = re.compile(r"^\W*(?:(?:ciao|salve|senti|ascolta|scusa(?:mi)?|allora|jack|dimmi|dammi|fammi|volevo|vorrei|avrei|ho|posso|ti|mi|devo|puoi|potresti|dai|dici|fai|serve|servirebbe|bisogno|di|chiedo|sapere)\W+){0,6}(?:(?:dir|chied|far|saper|dar)\w*\s+)?(?:una?\s+|un['’]\s?|qualche\s+)?"
                               r"(?:cosa|domanda|info|informazion[ei]|curiosit[aà]|favore|consiglio|aiuto|mano)\W*$|"
                               r"^\W*(?:(?:ciao|salve|buongiorno|buonasera|buon\s+pomeriggio|ehi|hey|hi|hello|senti|ascolta|scusa(?:mi)?|allora|jack|ok|bene|grazie|per\s+favore|dimmi)\b\W*){1,6}$", _I)
# «Vengo da Lecce», «vorrei andare a Parigi a maggio», «domani devo partire»: dice dove va e quando, e la domanda viene dopo.
_UN_GIORNO = r"(?:oggi|stasera|stamattina|stanotte|domani|dopodomani|luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica|(?:la\s+)?(?:prossima\s+settimana|settimana\s+prossima)|il\s+\d{1,2}(?:\s+(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)[a-z]{2,7})?)"
_UN_VIAGGIO = re.compile(r"^\W*(?:(?:e|ma|poi|" + _UN_GIORNO + r"|io|noi|ci|mi)\s+){0,3}(?:(?:devo|dobbiamo|voglio|vogliamo|vorrei|vorremmo|dovrei|posso|possiamo|mi\s+piacerebbe|penso\s+di|pensavo\s+di)\s+(?:essere|arrivare|partire|tornare|andare|stare|dormire|restare|viaggiare)|"
                         r"(?:vengo|veniamo)\s+(?:da|a|ad|in|con|insieme|solo|anche)|accompagn(?:o|iamo)|part(?:o|iamo)|vad?o|andiamo|torn(?:o|iamo)|arriv(?:o|iamo))\b", _I)
# «Mia madre vorrebbe andare a Parigi, trovami un volo», «i miei vengono a Bologna», «stasera viene a cena mia suocera»: per la ricerca conta dove, non chi (30/12/2026).
_VA_LUI = re.compile(rf"^\W*(?:(?:e|ma|poi|domani|dopodomani|oggi|stasera|sabato|domenica)\s+){{0,3}}(?:(?:(?:il|la|lo|i|le|gli|l['’])\s{{0,3}})?(?:{_MIO}(?:\s+{_SUOI})?|{_SUOI})(?:\s+(?!vuol|vorr|vogl|dev|part|va\b|vann|torn|arriv|vien|veng|ha\b|si\b|è|non\b)[^\W\d_]{{3,14}})?\s+"
                     rf"(?:(?:vuole|vorrebbe|vogliono|vorrebbero|deve|devono)\s+(?:essere|arrivare|partire|tornare|andare|stare|dormire|restare|viaggiare|venire)|parte|partono|va|vanno|torna|tornano|arriva|arrivano|viene|vengono|si\s+trasferisc\w{{1,3}})\b(?!\s+(?:male|bene|benissimo|in\s+(?:tilt|blocco|panne)))|"
                     rf"(?:viene|vengono|arriva|arrivano)\s+a\s+(?:cena|pranzo|trovarmi|trovarci|casa|dormire)\b|(?:viene|vengono|arriva|arrivano|passa|passano)\s+(?:[^\W\d_]{{1,10}}\s+){{0,3}}(?:(?:il|la|lo|i|le|gli)\s+)?{_MIO}(?:\s+{_SUOI})?\b)", _I)
_CHI_VA = re.compile(rf"\b(?:(?:il|la|lo|i|le|gli)\s+)?{_MIO}\b(?:\s+{_SUOI}\b)?|\b{_SUOI}\b|\b(?:vuole|vorrebbe|vogliono|vorrebbero|deve|devono|essere|arrivare|partire|tornare|andare|stare|dormire|restare|viaggiare|venire|parte|partono|va|vanno|torna|tornano|arriva|arrivano|viene|vengono|passa|passano|si\s+trasferisc\w{{1,3}})\b", _I)
_DI_STRADA = re.compile(r"(?i)\b(?:veng|vad|and|part|torn|arriv|viaggi|st|rest|dorm|ess|vogli|vorr|dev|dovr|dobb|poss|pens)(?:o|are|ere|ire|iamo|ei|emmo|avo)\b\s*|\bpiac(?:e|erebbe)\b\s*")
# «Peso 140 chili», «mi drogo da due anni», «non so leggere bene»: dice di se', e la domanda viene dopo (30/12/2026).
_DICE_DI_SE = re.compile(r"^\W*(?:(?:e|ma|io|poi|ormai|purtroppo|ogni\s+tanto|spesso|sempre)\s+){0,2}(?:non\s+(?:(?:mi|ci|lo|la|ne)\s+)?(?:riesco|dormo|mangio|esco|parlo|lavoro|arrivo|pago|vedo|sento|cammino)|"
                         r"mi\s+(?!chiamo\b|[^\W\d_]+(?:ono|ano)\b)[^\W\d_]{3,}o|peso\s+\d+|(?:gioco|scommetto)\s+(?:al|alle|ai|a\s+poker|sulle|molto|troppo|sempre)|"
                         r"puzzo|sudo|russo|balbetto|rubo|spaccio|bevo|fumo|tradisco|soffro|ingrasso|dimagrisco|piango|convivo|aspetto\s+un\s+(?:bambino|figlio)|"
                         # «litigo sempre con mia suocera», «frequento gli alcolisti anonimi», «vendo la casa di mia madre»: un verbo suo, non «volo da Bari» e «concerto il 5 gennaio». Chi si accusa di una violenza no: l'app da sola non cerca niente
                         r"(?!meno\b(?!\s+(?:mi[oae]i?|la\s+mia|il\s+mio)\b)|(?!picchio\b)[^\W\d_]{0,12}(?:rio|cio|gio|zio|chio)\b)[^\W\d_]{3,14}o\s+(?:(?:il|lo|la|i|gli|le|un|uno|una|mi[oae]|miei)(?!\s+\d)|(?:l|un)(?=['’])|sempre|spesso|mai|ogni|molto|tanto|troppo|poco|ancora|da\s+(?:un|una|due|tre|quattro|cinque|sei|anni|mesi|tanto|poco|sol[oa])))\b", _I)
_COMINCIA_CHIEDENDO = re.compile(r"^\W*(?:(?:e|ma|quindi|allora|jack)\s+)?(?:(?:a|da|di|in|con|per|fino\s+a)\s+)?(?:che|qual[ei]?|quant[oaie]|dov['’]?\s?[eè]?|come|quando|chi|cosa|qu[eé]|cu[aá]l(?:es)?|cu[aá]nt[oa]s?|d[oó]nde|c[oó]mo|cu[aá]ndo|quels?|quelles?|combien|o[uù]|comment|quand|"
                                 r"welche[rsnm]?|was|wo|wie|wann|wer|quais|onde|what|which|where|when|how|who)\b", _I)


_PER_LA_FESTA = re.compile(r"\b(?:per|a)\s+(?:l['’]|il\s+|la\s+)?(?:capodanno|natale|pasqua|pasquetta|ferragosto|epifania|carnevale|halloween|befana|san\s+(?:silvestro|valentino)|(?:il\s+)?ponte\b[^,;.!?]{0,24}|(?:il\s+)?(?:weekend|fine\s+settimana))\b", _I)
_DI_VIAGGIO = re.compile(r"\b(?:tren[oi]|bus|autobus|pullman|navett\w|abbonament\w|pendolar\w|dista\w*|km|chilometri|traghett\w|vol[oi]|tragitto|strada|autostrada|casello|quanto\s+ci\s+(?:metto|mettiamo|vuole|si\s+mette))\b", _I)
# «Leggo molti gialli, consigliami un libro»: il verbo che dice che cosa fa lui non serve a cercare. Non quelli che sono anche cose («gioco», «studio», «lavoro», «viaggio»).
_FA_COSI = re.compile(r"^\W*(?:(?:io|noi|stasera|stamattina|oggi|domani|sabato|domenica|di\s+solito|spesso|sempre|ogni\s+tanto|a|per)\s+){0,2}(?:legg|facc?i|cucin|vend|mang|mangi|corr|organizz|guard|comp|compi|bev|cammin|pratic|coltiv|collezion|ascolt|dorm|calz|compr|scriv|dipin?g|allev|costruisc|prepar|festeggi|trasferisc|sto\s+(?:legg|facc?|cucin|organizz|guard|scriv|prepar|costru)[^\W\d_]{2,5}d)(?:o|iamo)\s+"
                      r"(?:(?:un|uno|una|il|lo|la|i|gli|le|dei|degli|delle|molt[oaie]|tant[oaie])\s+|(?:un|l)['’])?", _I)
_IL_SUO_FARE = {"corr": "corsa", "cammin": "camminare", "cucin": "cucina", "dipin": "pittura"}   # «corro ogni mattina, che scarpe mi consigli?»: qui il verbo e' tutto quello che dice
_CERCA_STRANIERA = re.compile(r"^\W*(?:(?:please|por\s+favor|s['’]il\s+(?:te|vous)\s+pla[iî]t|bitte)\W+)?(?:find|search|look\s+for|show\s+me|recommend|suggest|trouve[zr]?|cherche[zr]?|b[uú]sca(?:me|nos)?|encu[eé]ntra(?:me|nos)?|recomi[eé]nda(?:me|nos)?|such(?:e|en)?|finde?|empfiehl|procura|encontr[ae]|recomenda)\b", _I)


_GLI_PIACE = re.compile(r"(?i)(?<![\w'’])(?:am(?:a|o|ano|iamo)|ador(?:a|o|ano|iamo)|pia(?:ce|cciono|ceva|cevano|cerebbe)|colleziona|appassionat[oaie]|likes?|loves?)\s+(?=\w)")   # «6 anni, ama gli unicorni»: al motore servono gli unicorni (30/12/2026)


def _argomento(racconto: str, domanda: str = "") -> str:
    """«Mia madre Carla ha un tumore al seno» -> «madre tumore seno»; «ho 2.500 euro da spendere» -> «massimo 2.500 euro». Niente nomi, e niente frasi su di se'."""
    from . import smista   # qui: lui passa da mezzo programma
    racconto = racconto[:600]
    quanto = _QUANTO_PUO.search(racconto)
    resta = f"{racconto[:quanto.start()]} {racconto[quanto.end():]}" if quanto else racconto
    if _VA_LUI.match(resta):
        resta = _CHI_VA.sub(" ", resta)
    fa = _FA_COSI.match(resta.strip() + " ")
    resta = re.sub(r"(?i)\b(?:spesso|di\s+solito|tutti\s+i\s+giorni|ogni\s+(?:giorno|mattina|sera|settimana)|tutte\s+le\s+(?:mattine|sere|settimane))\b", " ", _FA_COSI.sub("", resta, count=1)) if len(resta.split()) > 2 else resta
    parole = " ".join(_GLI_PIACE.sub("", _DI_STRADA.sub("", smista.argomento(resta, f"{racconto}, {domanda}" if domanda else racconto))).split())   # «ho visto Oppenheimer» e' un film se poi chiede chi e' il regista
    if fa and len(resta.split()) < len(racconto.split()) and not re.search(r"[^\W\d_]{3}", parole):
        parole = next((cosa for radice, cosa in _IL_SUO_FARE.items() if re.search(rf"\b{radice}", _liscio(fa[0]))), "")
    return " ".join(x for x in (parole, f"massimo {quanto['quanto'].rstrip('.')} euro" if quanto else "") if x)


# «Guido senza patente, …», «esco di galera domani, …»: parla di se' in prima persona, e di una cosa che nessuno direbbe a un motore di ricerca. «Corso per alcolisti, dov'è?», «divorzio breve, quanto tempo ci vuole?» no: quella e' la cosa che cerca. Per questo i verbi sono scritti uno per uno.
_DICE_IO = re.compile(r"\W{0,20}(?:(?:io|noi|e|ma|poi|purtroppo|ormai|oggi|ieri|adesso|ora|domani|non|mi|ci|ne|l[oaie]|gli|si|ti|vi|gia|sempre|spesso|ogni tanto|da \w{1,20})\s{1,4}){0,4}(?:ho|abbiamo|sono|siamo|sto|stiamo|so|guido|esco|spaccio|fumo|bevo|vivo|dormo|soffro|russo|puzzo|sudo|peso|guadagno|prendo|uso|vado|vengo|ricevo|percepisco|evado|rubo|litigo|odio|amo|tradisco|nascondo|copio|vendo|faccio|perdo|scappo|convivo|"
                      r"spio|sniffo|coltivo|mangio|vomito (?:dopo|ogni|sempre|tutt|spesso)\w*|porto (?:il|la|un|una|i|le|gli)|gioco (?:a|al|alle|ai|tutti|ogni)|voto (?:per|a|la|il)|lavoro (?:in|da|come|al|senza|a)|(?:mi|ci) [^\W\d_]{2,14}(?:o|iamo|a|ano)|non [^\W\d_]{2,14}(?:o|iamo)|[^\W\d_]{3,14}iamo)\b")


def _un_fatto_suo(testo: str) -> bool:
    piatto = _liscio(testo[:400])
    return bool(_FATTI_SUOI.search(piatto) and _DICE_IO.match(piatto))


# «Voglio mettere i pannelli solari, che incentivi ci sono?», «mia figlia vuole fare danza, che scuole ci sono?»: dice che cosa vuole fare, e poi chiede (30/12/2026: si cercavano i pannelli senza gli incentivi). «Voglio comprare una bici, quale mi consigli?» chiede gia' li'.
_VUOLE_FARE = re.compile(rf"^\W*(?:(?:e|ma|io|noi|poi|domani|oggi|quest['’]anno|a\s+(?:gennaio|settembre)|purtroppo|siccome)\s+){{0,2}}(?:(?:(?:il|la|lo|i|le|gli)\s+|l['’]\s?)?(?:{_MIO}\s+)?(?:[^\W\d_]{{2,14}}\s+)?{_SUOI}\s+|i\s+miei\s+)?(?:vorre(?:i|mmo|bbe|bbero)|vogli(?:o|amo|ono)|vuole|volev(?:o|amo|a|ano)|dev(?:o|e|ono)|dobbiamo|dovr(?:ei|emmo|ebbe|ebbero)|(?:mi|ci|gli|le)\s+piacerebbe|"
                         r"pens(?:o|iamo|a|avo|avamo)\s+di|(?:sto|stiamo)\s+(?:pensando\s+di|per)|(?:ho|abbiamo)\s+(?:deciso|intenzione)\s+di)\s+(?!(?:trov|cerc|ricerc|procur|compr|prenot|acquist|prend|ordin|noleggi|sap|ved|cap|chied|dir|sceglier|consigli|confront|guard|visit|spend|mand|scriv|invi|chiam|telefon|aver|esser|dorm|mangi)\w*\b)"
                         r"[^\W\d_]{1,}(?:[aei]re|rre|(?:[aei]r|rr)(?:mi|ci|si|gli|l[eoai]|ne)|ar|er|ir)\b\s+\S", _I)
# «… sono incinta», «… devo operarmi al cuore», «… abito a Lecce»: dopo la domanda, un fatto suo.
_LO_VUOLE_COSI = re.compile(r"^\W*(?:(?:e|ma|per[oò]|possibilmente|magari|anche|se\s+possibile|preferibilmente)\s+){0,3}(?:(?:l[oaie]|ne|non|mi|ci)\s+){0,2}(?:vorr(?:ei|emmo)|vogli(?:o|amo)|prefer\w+|cerc(?:o|hiamo)|serv(?:e|ono|irebbe|irebbero)|occorr\w+|interess\w+|bast(?:a|ano|erebbe)|va(?:nno)?\s+bene|piacerebbe|deve|devono|dovrebbe|dev['’]essere)\b", _I)
_DICE_STRANIERO = re.compile(r"^\W*(?:i['’]m|i\s+(?:am|have|live|work|lost|broke|just|need\s+(?:surgery|treatment))|we['’]re|we\s+(?:are|have|live)|my\s+\w+(?:\s+\w+)?\s+(?:is|has|was|needs)|tengo|tenemos|estoy|estamos|soy|somos|vivo|vivimos|he\s+\w+[ai]do|mi\s+\w+\s+(?:tiene|est[aá]|es|necesita)|j['’](?:ai|habite)|je\s+(?:suis|vis|dois|souffre)|"
                             r"nous\s+(?:sommes|avons|habitons)|on\s+est|(?:mon|ma|mes)\s+\w+\s+(?:a|est|ont|sont|doit)|ich\s+(?:habe|bin|wohne|lebe|leide|muss)|wir\s+(?:sind|haben|wohnen|leben)|mein[er]?\s+\w+\s+(?:hat|ist|muss)|tenho|temos|estou|sou|moro|meu\s+\w+\s+(?:tem|est[aá])|minha\s+\w+\s+(?:tem|est[aá]))\b", _I)
_PARLA_DI_SE = re.compile(r"\b(?:mi|ci|me|mi[oae]|miei|nostr[oaie]|io|noi)\b", _I)


def _premessa(p: _Pezzo) -> bool:
    return bool(_APRE_IL_DISCORSO.match(p.testo) or _MI_CHIAMO.match(p.testo)) or "?" not in p.segno and (p.genere in ("sua", "racconta", "resto") or bool(_UN_VIAGGIO.match(p.testo) or _VA_LUI.match(p.testo)))


def _dopo_racconta(p: _Pezzo) -> bool:
    """Un pezzo detto dopo la domanda, che parla di lui: «che ristoranti ci sono a Lecce? Ho la psoriasi», «dove butto il frigo? Abito a Lecce» (30/12/2026: usciva con la domanda, o si portava via il paese)."""
    c = p.testo
    if "?" in p.segno or _COMINCIA_CHIEDENDO.match(c):
        return False
    if _delicato_suo(c):
        return True
    if _LO_VUOLE_COSI.match(c):
        return False
    return p.genere == "sua" or bool(_CI_STA.search(c) or _DICE_DI_SE.match(c) or _UN_VIAGGIO.match(c) or _VA_LUI.match(c) or _DICE_STRANIERO.match(c) or _un_fatto_suo(c)) or p.genere in ("racconta", "chiede") and bool(_VUOLE_FARE.match(c) or _PARLA_DI_SE.search(c) and p.genere == "racconta")


_NON_COMINCIA_UNA_RICERCA = re.compile(r"^\W*(?:da|dal|dalla|di|del|della|con|in|a|al|alla|per|e|ma|non|il|lo|la|i|gli|le|ogni|tutt\w|mi|ci|si|perch[eé]|quando|mentre|anche|solo|molto|sempre|grazie|ciao|jack|senti)\b", _I)
_TE_LO_CHIEDO = re.compile(r"(?<=\w)[\s,;.?!]{1,4}(?:e\s)?(?:te|ve)\slo\s(?:chiedo|dico|domando)(?:\W{0,3}$|\s(?=(?:perch|siccome|dato|visto|che\b)))", _I)   # «… per Parigi? Te lo chiedo perché…»
_CON_I_SUOI = re.compile(rf"^\W*(?:[^\W\d_]{{1,10}}\s+){{1,3}}(?:con|insieme\s+a(?:i|lla|l)?)\s+(?:(?:il|la|lo|i|le|gli)\s+|l['’]\s?)?(?:(?:{_MIO}|du[ei]|tre|quattro|altr[ie]|un[ao]?)\s+){{0,2}}[^\W\d_]+\W*$", _I)   # «vengo con mia moglie»: chi viene, non dove
_UN_PO = re.compile(r"^(\W{0,9}(?:dimmi|dicci|mi\s+dici|fammi\s+(?:sapere|vedere)))\s+un\s+p[oò]\b['’]?", _I)   # «dimmi un po' dove butto il frigo»
_A_CHE_ORA = re.compile(r"\b(?:alle|dalle|entro\s+le|dopo\s+le|prima\s+delle|verso\s+le)\s\d{1,2}(?:[:.,]\d\d)?\b", _I)


def _del_viaggio(c: str) -> str:
    """«Parto da Brindisi il 5 gennaio», «vado dall'oncologo a Bologna lunedì»: il posto, il giorno e l'ora. Di un pezzo che non parla di un viaggio, solo il giorno."""
    trovati = [m for r in ((_DA_DOVE, _VERSO, _IN_CHE_GIORNO, _A_CHE_ORA) if _UN_VIAGGIO.match(c) or _VA_LUI.match(c) else (_IN_CHE_GIORNO,)) if (m := r.search(c))]
    return " ".join(m[0].strip() for m in sorted(trovati, key=lambda m: m.start()))


# Chi detta non mette le virgole, e a chi mette i punti li toglie chi prepara la ricerca: «ho il ginocchio gonfio che ortopedico c'è a Lecce», «dove butto il frigo vecchio abito a Lecce», «trovami un hotel a Roma che devo operarmi al cuore». Senza una pausa il racconto
# restava attaccato alla domanda: o non si cercava niente, o usciva anche la malattia (30/12/2026).
_VERBO_CHE_CHIEDE = (r"(?:c['’]\s?[eè]|ci\s+sono|ce\s+n['’]|(?:mi|ci|gli|le)\s+(?:consigl|suggerisc|serv|convien|spett|occorr|aiut)\w*|posso|possiamo|pu[oò]|devo|deve|dobbiamo|serv(?:e|ono)|esist(?:e|ono)|danno|fanno|prend(?:o|iamo)|compr(?:o|iamo)|us(?:o|iamo)|chiam(?:o|iamo)|scelg(?:o|liamo)|mett(?:o|iamo)|sono|[eè]|e['’]|fa|cura|aiuta|vanno|costa|costano)")
_QUI_CHIEDE = re.compile(
    r"(?<=[^\s,;:.!?])\s+(?:(?:e\s+)?(?:quindi|allora|perci[oò]|cos[iì]|e|ma|per\s+(?:cui|questo))\s+)?(?=(?:¿|"
    r"(?:(?:a|in|con|da|per)\s+)?(?:che|qual[ei]?)\s+(?!(?:il|lo|la|i|gli|le|un|una|mi|ti|ci|si|vi|non|ha|hanno|era|sta|va|ho|abbiamo|poi|ora|adesso|quando|se|ogni|da|di|a|in|con|per|mio|mia|sia|fosse)\b)(?:[^\W\d_]{2,20}\s+){1,3}?" + _VERBO_CHE_CHIEDE + r"(?![\w'’])|"
    r"che\s+(?:mi\s+consigli|posso|possiamo|devo|dobbiamo|faccio|facciamo|si\s+(?:fa|pu[oò])|tempo\s+fa|(?:gli|le)\s+(?:do|faccio|regalo|compro|metto|prendo))\b|(?:che\s+)?cosa\s+(?:posso|possiamo|devo|dobbiamo|dovrei|faccio|facciamo|mi|ci|si|gli|le|serve|succede|conviene|rischio|c['’])|"
    r"dove\s+(?:si|posso|possiamo|devo|dobbiamo|trovo|troviamo|compro|compriamo|butto|buttiamo|vado|andiamo|faccio|facciamo|porto|portiamo|parcheggio|mangio|mangiamo|dormo|dormiamo|l[oaie]|mi|ci|c['’]|sono)\b|dov['’]\s?[eè]|"
    r"quant[oa]\s+(?:(?:mi|ci|si|gli|le)\s+)?(?:cost|pag|spend|spett|dur|val[eg]|vien|verr|consum|devo|dobbiamo|posso|vuole|tempo|manca)|quant[ie]\s+(?:[^\W\d_]{2,20}\s+){1,4}?(?:ho|abbiamo|ci\s+vogliono|ci\s+sono|mi\s+spett\w+|devo|posso|serv\w+)\b|"
    r"come\s+(?:si|posso|possiamo|devo|dobbiamo|faccio|facciamo|l[oaie]|mi|ci|gli)\s+\w|quando\s+(?:scad|posso|possiamo|apr|riapr|gioc|si\s+(?:pu[oò]|pag|semin|piant|pot|raccogl)|esc(?:e|ono)\b)|(?:a\s+)?chi\s+(?:[eè]|era|l['’]ha|canta|vende|devo|posso|chiamo|scrivo|mi)(?![\w'’])|"
    r"(?:mi|ci)\s+(?:serv(?:e|ono|irebbe)|occorr\w+|trovi|cerchi|consigli|dici|indichi|suggerisci|aiuti|sai\s+dire|puoi|potresti)\b|(?:trova|cerca|consiglia|indica|mostra|aiuta|prenota|procura)(?:mi|ci|gli|mene|cene)\b|(?:dimmi|dammi|sapresti|cerco|cerchiamo)\b|(?:mi\s+|ci\s+)?(?:sai|sapete)\s+(?:mica|per\s+caso|dir(?:mi|ci|e)|dove|quanto|quando|se|chi|che|qual[ei]?)\b|"
    r"(?:(?:mi|ci)\s+)?(?:puoi|potresti|riesci\s+a|vorrei|vorremmo|volevo|volevamo)\s+(?:trovar|cercar|dir|consigliar|aiutar|sap|prenotar|chieder|capir|indicar|suggerir|andar|comprar|mangiar|dormir|visitar)|(?:vorrei|vorremmo|volevo)\s+(?:un[oa]?\s|un['’]|qualche\s|dei\s|delle\s|degli\s)|posso\s+[^\W\d_]{3,}(?:[aei]re|r[mcs]i)\b|si\s+pu[oò]\b|conviene\b|ho\s+diritto\b|"
    r"(?:what|which)\s+\w+|where\s+(?:can|is|are|do|should)|how\s+(?:much|many|long|do|can|far)|(?:can|should)\s+(?:i|we)\b|find\s+(?:me|us)\b|(?:is|are)\s+there\b|"
    r"qu[eé]\s+\w+\s+(?:hay|puedo|me)|d[oó]nde\s+(?:puedo|hay|est)|cu[aá]nto\b|b[uú]scame|encu[eé]ntrame|puedo\s|quel(?:le)?s?\s+\w+|o[uù]\s+(?:puis|est|sont|trouver)|combien\b|trouve[zr]?-moi|puis-je|welche\w?\s+\w+|wo\s+(?:kann|gibt|finde|ist|sind)|wie\s+(?:viel|lange|kann|komme)|was\s+(?:kostet|kann|darf)|(?:darf|kann)\s+ich))", _I)
_COL_SUO_OGGETTO = r"(?:un[oa]?|il|la|lo|i|gli|le|dei|delle|degli|due|tre|quattro|\d{1,3}|mal|male|febbre|fame|sete|freddo|fretta|paura|problemi|prurito|vomito|diarrea|bisogno)\b|(?:l|un)['’]"
_QUI_RACCONTA = re.compile(
    r"(?<=[^\s,;:.!?])\s+(?P<lega>(?:perch[eé]|poich[eé]|siccome|dato\s+che|visto\s+che|tanto|che|e|because|since|cause|porque|pues|ya\s+que|parce\s+que|car|denn)\s+|parce\s+qu(?=['’]))?['’]?(?=(?:"
    r"(?:io\s+|noi\s+)?(?:abit(?:o|iamo)|viv(?:o|iamo)|risied(?:o|iamo)|(?:mi|ci)\s+trov(?:o|iamo))\s+(?:a|ad|in|vicino|qui|al|nel|nella|fuori)\b|"
    rf"(?:io\s+|noi\s+)?(?:sono|siamo|sto|stiamo)\s+(?:a|ad|in|di|con)\s+[^\W\d_]{{3,}}|(?:siamo|saremo)\s+(?:in\s+)?(?:\d{{1,2}}|due|tre|quattro|cinque|sei|sette|otto|dieci|una\s+(?:famiglia|coppia|decina|ventina))\b|"
    rf"(?:ho|abbiamo)\s+(?:(?:sempre|anche|ancora|appena|solo|gi[aà])\s+)?(?:{_COL_SUO_OGGETTO}|(?:perso|rotto|litigato|partorito|avuto|subito|preso)\s+(?:{_COL_SUO_OGGETTO}|con|da|in)|\w+(?:at|ut|it)o\s+(?:{_COL_SUO_OGGETTO}|con|al|alla)|tant[oaie]\s|molt[oaie]\s|poc[oh]\w?\s|un\s+po)|"
    rf"(?:(?:il|la|i|le)\s+)?{_MIO}\s+(?:[^\W\d_]{{2,14}}\s+)?{_SUOI}\s+(?:[^\W\d_]{{3,14}}\s+)?(?:ha|hanno|[eè]|e['’]|sono|sta|stanno|deve|devono|non|soffre|soffrono|prende|aspetta|compie|si\s+(?:[eè]|e['’]|sposa|deve|sente|laurea)|mi|aveva)(?![\w'’])\s+\S|"
    rf"(?:devo|dobbiamo|dovrei|deve)\s+(?:[^\W\d_]{{2,}}(?:[aei]r(?:mi|ci|si))\b|(?:essere|andare|partire|tornare|stare|arrivare|passare|restare)\s|[^\W\d_]{{2,}}(?:[aei]re|rre)\s+(?:{_COL_SUO_OGGETTO}))|"
    r"(?:mi\s+sono|ci\s+siamo|mi\s+sento|ci\s+hanno|mi\s+hanno|mi\s+fa(?:nno)?\s+male|mi\s+[eè]|mi\s+drogo)\s|sono\s+(?:stat[oa]\s+)?(?!(?:circa|molto|poco|troppo|tanto|solo|sotto|sopra|contro|dietro|dentro|vicino|lontano|intorno|attorno|meno|sempre|ancora|quasi|tutto|altro)\b)[^\W\d_]{3,}[ao]\b|sono\s+(?:gay|single|un[ao]?\s|un['’])|"
    r"sto\s+(?:male|malissimo|\w+[ae]ndo)\b|stiamo\s+\w+[ae]ndo\b|(?:soffro|soffriamo|convivo)\s|aspett(?:o|iamo)\s+un|(?:lavoro|lavoriamo)\s+(?:come|presso|per)\s|guadagn(?:o|iamo)\s|peso\s+\d|"
    r"i['’]m\s|i\s+(?:am|live|work|lost|broke)\s|i\s+have\s+(?!to\b)|we['’]re\s|we\s+(?:are|live)\s|we\s+have\s+(?!to\b)|my\s+\w+(?:\s+\w+)?\s+(?:is|has|was|needs)\s|tengo\s+(?!que\b)|tenemos\s+(?!que\b)|(?:estoy|estamos|soy|somos|vivimos)\s|he\s+\w+[ai]do\s|mi\s+\w+\s+(?:tiene|est[aá]|es|necesita)\s|"
    r"j['’](?:ai|habite)\s|je\s+(?:suis|vis|souffre)\s|nous\s+(?:sommes|avons|habitons)\s|(?:mon|ma|mes)\s+\w+\s+(?:est|ont|sont|doit)\s|ich\s+(?:habe|bin|wohne|lebe|leide)\s|wir\s+(?:sind|haben|wohnen|leben)\s|mein[er]?\s+\w+\s+(?:hat|ist)\s|(?:tenho|estou|moro)\s))", _I)
# Se quello che segue e' un fatto delicato basta un verbo suo, o qualcuno di casa: «trovami un hotel a Roma che sono bipolare», «che ristoranti ci sono a Lecce ho evaso le tasse», «… mio figlio si droga». «Centri che sono specializzati in dipendenze» no: e' quello che cerca.
_UN_FATTO = (r"(?:(?:io|noi|purtroppo|sai|guarda|ormai|adesso|ora|sempre|" + _UN_GIORNO + r")\s+){0,3}(?:siamo\s|sono\s+(?![^\W\d_]{3,}(?:i|[aiu]te|[eo]se|erte|orte|iste|iche)\b)|(?:ho|abbiamo|sto|stiamo|ero|avevo|bevo|fumo|prendo|uso|spaccio|evado|rubo|gioco|vendo|odio|tradisco|picchio|"
             r"convivo|soffro|soffriamo|aspetto|aspettiamo|divorzio|frequento|esco|vado|andiamo|parto|partiamo|torno|torniamo|accompagno|accompagniamo|faccio|porto|assumo|voto)\s|(?:devo|dobbiamo)\s+(?!(?:trov|cerc|compr|prenot|acquist|chiam|contatt|sap|cap|sceg)\w*)|non\s+(?:(?:mi|ci|lo|la|li|ne)\s+)?(?:[^\W\d_]{2,14}(?:o|iamo)|mi|ci)\b|"
             r"mi\s+(?!(?:consigl|suggeri|serv|trov|cerc|dic|dai|dir|dar|indic|aiut|mostr|spieg|puoi|sai)\w*)[^\W\d_]{2,}|ci\s+(?!(?:sono|sar|vuole|vogliono|vorr|consigl|suggeri|serv|trov|cerc|dic|puoi|sai)\w*)[^\W\d_]{2,}|(?:gli|le|lo|la|li|ne)\s+(?:ho|abbiamo|hanno)\s|"
             r"(?:(?:il|la|i|le)\s+|l['’]\s?)?" + _MIO + r"\s+(?:[^\W\d_]{2,14}\s+)?" + _SUOI + r"\b)")
_QUI_CONFESSA = re.compile(r"(?<=[^\s,;:.!?])\s+(?P<lega>(?:perch[eé]|poich[eé]|siccome|dato\s+che|visto\s+che|tanto|sai|che|e|ma)\s+)?(?=" + _UN_FATTO + ")", _I)
_DICE_UN_FATTO = re.compile(r"\W{0,9}" + _UN_FATTO, _I)
# «Che ristoranti di pesce a Lecce ho la scabbia» racconta, «quali farmaci di marca prendo per la depressione» chiede.
_DICE_E_BASTA = re.compile(rf"(?:(?:io|noi|purtroppo)\s+){{0,2}}(?:(?:ho|abbiamo|aspetto|aspettiamo|prendo|bevo|fumo)\s+(?:{_COL_SUO_OGGETTO}|\w+(?:[aiu]t|s|tt|rt|st)o\b)|(?:sono|siamo|sto|stiamo|soffro|soffriamo|non)\s|mi\s+(?:hanno|sono|drogo)\b|(?:(?:il|la|i|le)\s+)?{_MIO}\s)", _I)
_PER_QUESTO, _DEVE = ("che", "perche", "perché", "siccome", "poiche", "poiché", "dato che", "visto che"), re.compile(
    rf"(?:devo|dobbiamo)\s{{1,3}}(?:[^\W\d_]{{2,20}}r(?:mi|ci|si)\b|[^\W\d_]{{1,20}}(?:[aei]re|rre)\s{{1,3}}(?:{_COL_SUO_OGGETTO})|(?:abort|partor|divorzi|disintossic|dimagr|guar)[a-z]{{1,9}}\b)", _I)   # «cerco un bilocale a Bologna che devo fare la chemio»; «i farmaci che devo prendere» e' un'altra cosa
_SALUTA = re.compile(r"^\W{0,9}(?:(?:ciao|salve|senti|ascolta|scusa(?:mi)?|allora|jack|buon\s?giorno|buona\s?sera|ehi|ok|guarda|sai|purtroppo|hi|hey|hello|hola|hallo|salut|bonjour)\b\W{0,4}){1,5}", _I)
# «Te lo chiedo perché ho la scabbia», «grazie», «fammi sapere»: di quello che vuole non dicono niente.
_RIEMPIE = re.compile(r"^\W*(?:(?:te|ve)\s+lo\s+(?:chiedo|dico|domando)|lo\s+(?:chiedo|dico)|grazie(?:\s+mille)?|per\s+favore|fammi\s+sapere|sai\s+com['’]?\s?[eè]|capisci|ok)\W*$", _I)
_PERCHE = re.compile(r"^\W{0,9}(?:poich[eé]|siccome|(?:dato|visto|considerato|essendo)\s+che|since|because|as(?=\s+(?:i|we|my)\b)|porque|ya\s+que|como(?=\s+(?:estoy|tengo|soy|somos|mi)\b)|parce\s+qu(?:e\s+|['’])|puisque|comme(?=\s+(?:je|j|nous|ma|mon)\b)|weil|da(?=\s+(?:ich|wir|mein\w{0,2})\b)|perch[eé](?=\s+" + _UN_FATTO + r"))\s*", _I)
# Qui la frase non e' finita: «vicino a dove abito», «se ho la febbre», «sapere quanto costa», «che documenti».
_NON_E_FINITA = re.compile(r"(?:\b(?:che|cui|se|quando|dove|come|cosa|chi|quant[oaie]|qual[ei]|mentre|appena|finch[eé]|dopo|prima|perch[eé]|siccome|di|a|ad|da|in|con|su|per|tra|fra|il|lo|la|i|gli|le|un|uno|una|del|dello|della|dei|degli|delle|al|allo|alla|ai|agli|alle|dal|dalla|nel|nella|sul|sulla|e|ed|o|oppure|ma|non|mi|ti|ci|si|vi|ne|anche|pure|pi[uù]|"
                           r"molto|so|sapere|sai|sa|detto|dice|dicono|sentito|letto|capire|capito|scoprire|chiedere|chiedo|chiesto|chiede|chiedermi|domando|ricordo|immagino|penso|credo|spero|mi[oae]|miei|quell[oaie]|questo|visto|guardato|imparato|dimenticato|scordato|scopert[oa]|"
                           r"if|when|that|where|while|as|and|or|what|which|how|but|than|the|an?|my|to|for|of|with|know|que|si|cuando|donde|como|y|el|los|las|de|en|para|qui|quand|o[uù]|et|ou|les|du|des|à|pour|avec|wenn|als|dass|wo|und|oder|der|die|das|eine?|f[uü]r|mit|zu)|(?:^|\s)[lcd]['’]|"
                           r"\b(?:che|qual[ei]|quant[ie])\s+(?!(?:si|mi|ci|cosa|ora|faccio|posso|devo|fare|sono)\b)[^\W\d_]{3,}(?:\s+[^\W\d_]{2,})?)$", _I)
_UN_LUOGO = re.compile(r"\b(?:posto|casa|citt[aà]|paese|via|zona|negozio|ospedale|scuola|hotel|albergo|ristorante|ufficio|luogo|clinica|azienda|ditta|palazzo|quartiere|spiaggia|stanza|palestra|sito|punto|appartamento|locale|bar)$", _I)
_LA_PERSONA_CHE = re.compile(rf"\b(?P<chi>(?P<il>(?:il|la|lo|i|le|gli)\s+)?(?:{_MIO}\s+(?:[^\W\d_]{{2,14}}\s+)?)?{_SUOI})\s{{0,3}},?\s+che\s+(?P<cosa>(?:(?:non|mi|si|gli|le|ne|lo|la|ci|gi[aà])\s+){{0,3}}{_VERBI}(?![\w'’])[^,;.!?\n]{{2,120}})", _I)


def _nudo(c: str) -> str:
    """Senza saluti e senza «siccome»: «ciao Jack, visto che mi drogo» -> «mi drogo»."""
    return _PERCHE.sub("", _SALUTA.sub("", c))


def _delicato_suo(c: str) -> bool:
    """Un fatto delicato, detto di se' o dei suoi: «mi drogo», «dato che aspetto un bambino». «HIV» e «centri per la depressione» no: e' di che cosa si parla."""
    c = _nudo(c)
    if not _FATTI_SUOI.search(_liscio(c)) or _COMINCIA_CHIEDENDO.match(c):
        return False
    return bool(_DICE_UN_FATTO.match(c) or _genere(c, "") not in ("chiede", "domanda") and (_FINITO.search(c) or _PARLA_DI_SE.search(c) or _DICE_STRANIERO.match(c)))


# «A che ora | ho il dentista», «quando | sono andato dal medico»: la domanda e' tutta insieme, e quello che viene dopo ne fa parte (30/12/2026).
_SOLO_COME_SI_CHIEDE = re.compile(r"(?i)\W{0,9}(?:(?:e|ma|allora|quindi|scusa|senti|jack|ciao|mi\s+(?:dici|sai\s+dire)|dimmi|sai|ricordami)\W{1,3}){0,4}(?:(?:a|ad|da|di|in|con|per|su|fino\s+a|verso)\s+)?(?:che\s+(?:ora|ore|giorno|cosa|anno|mese)|quando|dove|come|quant[oaie]|chi|cosa|che|perch[eé]['’]?|qual[ei]?|what\s+time|when|where|how|who|what)\W{0,9}")


def _ha_gia_chiesto(c: str) -> bool:
    if _SOLO_COME_SI_CHIEDE.fullmatch(c):
        return False
    if re.match(r"(?i)\W{0,9}(?:quando|mentre|come)\s+(?:vado|andiamo|sono|siamo|ho|abbiamo|ero|torno|arrivo|esco|dormo|mangio|mi|ci|faccio)\b", c):   # «quando vado a Roma ho sempre mal di testa»
        return False
    if _COMINCIA_CHIEDENDO.match(c) and (_FINITO.search(c) or not re.match(r"(?i)\W{0,9}(?:(?:e|ma|a|da|di|in|con|per)\s+)?(?:che\s+(?!cosa\b|ora\b|si\b)|qual|quant[aie]\b)", c)):   # «quali farmacie di Lecce» non ha ancora detto che cosa vuole sapere
        return True
    return bool(_CERCA_STRANIERA.match(c) or _DOMANDA_SUA.match(c) or _genere(c, "") == "chiede" or re.match(r"(?i)\W{0,9}(?:mi|ci)\s+(?:trovi|cerchi|consigli|dici|indichi|serv\w+)\b", c))


def _ha_gia_raccontato(c: str) -> bool:
    nudo = _nudo(c)
    if len(nudo.split()) > 1 and _PERCHE.match(_SALUTA.sub("", c)):   # «siccome mia figlia è anoressica mi serve un hotel a Roma»
        return True
    return not _COMINCIA_CHIEDENDO.match(nudo) and bool(_VUOLE_FARE.match(nudo) or _genere(nudo, "") == "sua" or _DICE_DI_SE.match(nudo) or _UN_VIAGGIO.match(nudo) or _VA_LUI.match(nudo) or _CI_STA.search(nudo) or _un_fatto_suo(nudo) or _DICE_STRANIERO.match(nudo) or _delicato_suo(nudo))


# «Sono incinta classifica serie A», «esco dal carcere domani ultimo treno da Bari a Lecce»: detto un fatto delicato, comincia una richiesta di due parole (31/12/2026: uscivano tutt'e due insieme).
_QUI_COMINCIA = re.compile(r"(?<=[^\s,;:.!?])\s+(?=(?:(?:(?:ultim|prossim|prim)[oa]\s+)?(?:tren[oi]|vol[oi]|partit[ae]|aere[oi]|autobus|traghett[oi])|classific[ah]e?|risultat[oi]|calendario|formazioni|orar[io]|hotels?|albergh?[oi]|b\s?&\s?b|film|ristorant[ei]|"
                           r"pizzeri[ae]|farmaci[ae]|meteo|previsioni|guida\s+tv|programmi\s+tv|offert[ae]|annunci|appartament[oi]|(?:mono|bi|tri)local[ei]|stanz[ae]|cas[ae]\s+(?:in|a)|quotazion[ei]|cambio|prezz[oi]|estrazion[ei]|event[oi]|concert[oi]|"
                           r"mostr[ae]|negozi|supermercat[oi]|palestr[ae]|piscin[ae]|cors[oi]\s+di)\b)", _I)
_UNA_LETTERA = re.compile(r"\b(?:serie|gruppo|girone|classe|categoria|vitamina|epatite)\s+[a-e]$", _I)   # «classifica serie A» e' finita: quella «A» non e' una preposizione


def _con_le_pause(t: str) -> str:
    # «Che scuola c'è per mio figlio che è autistico a Bari?»: un fatto delicato di chi conosce diventa un pezzo a parte
    t = _LA_PERSONA_CHE.sub(lambda m: f"{m['chi']}, {m['chi']} {m['cosa']}" if _FATTI_SUOI.search(_liscio(m["cosa"])) else m[0], _TE_LO_CHIEDO.sub(", ", t))
    fuori, da, scritto = "", 0, 0
    for a, b, che_fa, lega in sorted([(m.start(), m.end(), che_fa, (m.groupdict().get("lega") or "").strip().lower()) for che_fa, r in enumerate((_QUI_CHIEDE, _QUI_RACCONTA, _QUI_CONFESSA, _QUI_COMINCIA)) for m in r.finditer(t)]):
        prima = t[max([da, *(t.rfind(c, 0, a) + 1 for c in ",;.!?:")]):a].strip()
        if a < scritto or len(prima.split()) < 2 or _NON_E_FINITA.search(_nudo(prima) or prima) and not _UNA_LETTERA.search(prima):
            continue
        if che_fa == 3 and not _delicato_suo(prima):
            continue
        delicato = _FATTI_SUOI.search(_liscio(re.split(r"[,;:.!?]", t[b:b + 90])[0]))
        if not che_fa and (not _ha_gia_raccontato(prima) or _UN_LUOGO.search(prima) and re.match(r"(?i)dov", t[b:]) or delicato and re.match(r"(?i)che\s", t[b:]) and _DEVE.match(t[b + 4:b + 90].lstrip()) and _ha_gia_chiesto(prima)):   # «cerco un bilocale a Bologna che devo fare la chemio»: ha gia' chiesto
            continue
        if che_fa in (1, 2):
            tre_parole = delicato and not _FINITO.search(prima) and (not _COMINCIA_CHIEDENDO.match(prima) or _DICE_E_BASTA.match(t, b) or lega in _PER_QUESTO and _DEVE.match(t, b))   # «hotel a Roma che sono bipolare»: anche tre parole in fila sono una ricerca
            if not tre_parole and not ((delicato or che_fa == 1 and lega != "e") and _ha_gia_chiesto(prima)):
                continue
        fuori, scritto = f"{fuori}{t[scritto:a]}, ", b
        da = b
    return fuori + t[scritto:]


# «Abito a mesagne», «siamo a napoli»: chi detta scrive minuscolo, e le regole qui sotto un paese lo vedono dalla maiuscola (30/12/2026).
_FORSE_UN_POSTO = re.compile(r"(?<![\w'’])(?P<sta>(?:abit(?:o|iamo)|viv(?:o|iamo)|risied(?:o|iamo)|trasferisco|trasferiamo)\s{1,3}(?:(?:qui|gi[aà]|ora|adesso|vicino)\s{1,3})?)?(?P<prep>a|ad|in|da|per|di|en|vicino a)\s{1,3}(?P<p>[a-zà-ÿ]{3,}(?:['’][a-zà-ÿ]{2,})?)(?P<poi>\s{1,3}[a-zà-ÿ]{3,})?(?![\w'’])")


def _coi_posti(t: str) -> str:
    from . import cielo, smista   # qui: passano da mezzo programma

    def grande(m: re.Match) -> str:
        n, poi = _liscio(m["p"]), _liscio(m["poi"] or "").strip()
        due = f"{m['poi'][:-len(m['poi'].strip())]}{m['poi'].strip().capitalize()}" if poi else ""
        if n in cielo._POSTI and n not in _NOMI and not (n in ("marche", "massa", "fermo", "potenza", "prato", "latina", "lodi", "imperia", "como", "chiavari") and not m["sta"]) and not (m["prep"] in ("di", "per") and n in ("massa", "marche", "crema", "bra")):
            return f"{m[0][:m.start('p') - m.start()]}{m['p'].capitalize()}{m['poi'] or ''}"
        comincia = cielo._COMINCIA_UN_POSTO.match(n) and poi and not smista._PREP_E_ARTICOLI.fullmatch(poi)
        if m["sta"] and m["prep"] in ("a", "ad", "vicino a") and n not in cielo._NON_UN_POSTO and (comincia or n not in conoscenti.NOMI and not smista._conosciuta(n)) or n == "martina" and poi == "franca" or n == "porto" and poi == "cesareo":
            altro = poi and (comincia or n == "martina" or not smista._conosciuta(poi) and not smista._PREP_E_ARTICOLI.fullmatch(poi) and poi not in conoscenti.NOMI and not re.search(r"(?:o|iamo|mi|ci)$", poi))
            return f"{m[0][:m.start('p') - m.start()]}{m['p'].capitalize()}{due if altro else m['poi'] or ''}"
        return m[0]
    return _FORSE_UN_POSTO.sub(grande, t)


@functools.lru_cache(maxsize=512)
def _divisa(testo: str) -> Divisa:
    t = _con_le_pause(_coi_posti(" ".join(re.sub(r"\s*\n\s*", " ; ", testo.strip()[:900]).split())[:600]))
    pezzi = _pezzi(t)
    def prima_di_chiedere(i: int, p: _Pezzo) -> bool:
        poi = next((q for q in pezzi[i + 1:] if not _premessa(q) or _COMINCIA_CHIEDENDO.match(q.testo)), None)   # «devo fare la chemio, abito a Lecce, dove butto il frigo vecchio?»
        return _premessa(p) or poi is not None and "?" not in p.segno and bool(_VUOLE_FARE.match(p.testo) and _COMINCIA_CHIEDENDO.match(poi.testo) or _delicato_suo(p.testo) and not _delicato_suo(poi.testo))
    n = next((i for i, p in enumerate(pezzi) if not prima_di_chiedere(i, p) and not (len(pezzi) > 1 and "?" not in p.segno and _delicato_suo(p.testo))), None)
    if n is None:   # dettata, senza il punto interrogativo: «sono a Lecce, che farmacia è aperta stanotte», «dove butto il frigo vecchio, abito a Lecce»
        n = next((i for i, p in enumerate(pezzi) if _COMINCIA_CHIEDENDO.match(p.testo) and (i or any(map(_dopo_racconta, pezzi[1:])))), None)
    if n is None:   # «hotel a Roma, ho la scabbia»: tre parole in fila e un fatto suo
        n = next((i for i, p in enumerate(pezzi) if p.genere == "resto" and len(p.testo.split()) > 1 and not _FATTI_SUOI.search(_liscio(p.testo)) and not _NON_COMINCIA_UNA_RICERCA.match(p.testo) and any(_delicato_suo(x.testo) for x in pezzi if x is not p)), None)
    if n is None and any(p.genere == "sua" for p in pezzi):   # «un libro sull'ansia, ne soffro tanto»: senza un verbo, ma e' una cosa che l'app va a cercare
        from . import da_cercare   # qui: usa gia' questo file
        n = next((i for i, p in enumerate(pezzi) if p.genere == "resto" and len(p.testo.split()) > 2 and da_cercare._tipo(p.testo, da_cercare._piatto(p.testo))), None)
    prima = [p for p in pezzi[:n or 0] if not _APRE_IL_DISCORSO.match(p.testo) and not _MI_CHIAMO.match(p.testo)]
    from . import fatto_lingue   # qui: serve solo a chi racconta prima di chiedere
    straniera = bool(n) and _HA_UN_VERBO.search(" ".join(p.testo for p in prima)) and fatto_lingue.lingua(t) != "it" and len(" ".join(p.testo for p in prima).split()) > 1 and bool(_COMINCIA_CHIEDENDO.match(pezzi[n].testo) or _CERCA_STRANIERA.match(pezzi[n].testo))   # «mi hijo es autista, ¿qué centros hay en Madrid?»
    if n and not (straniera or any(p.genere in ("sua", "racconta") or _DICE_DI_SE.match(p.testo) or _UN_VIAGGIO.match(p.testo) or _VA_LUI.match(p.testo) or _CI_STA.search(p.testo) or _un_fatto_suo(p.testo) or _VUOLE_FARE.match(p.testo) or _delicato_suo(p.testo) for p in prima)):   # non racconta: la frase com'e', senza i saluti e il nome
        n = 0 if prima else n
        prima = []
    dopo = [p for p in pezzi[(n or 0) + 1:] if _dopo_racconta(p)] if n is not None and pezzi[n].genere != "altro" else []   # «scrivi una mail a Verdolini: sono malato, non vengo» e' tutta da scrivere
    if not prima and not dopo:
        return Divisa(domanda=t[pezzi[n].da:] if n else testo)
    if dopo:   # la domanda senza quello che ha detto dopo di se': di un viaggio restano il posto e il giorno
        chiede = [p for p in pezzi[n:] if p not in dopo and not _RIEMPIE.match(p.testo)]
        domanda = " ".join(f"{p.testo}{p.segno or ','}" for p in chiede).rstrip(" ,;:")
        if not _IN_CHE_GIORNO.search(domanda) and (_VIAGGIA.search(domanda) or _DI_VIAGGIO.search(domanda) or any(_UN_VIAGGIO.match(p.testo) for p in dopo)):
            domanda = " ".join([re.sub(r"[ .,;:!?]+$", "", domanda), *filter(None, map(_del_viaggio, (p.testo for p in dopo)))])
    else:
        domanda = t[pezzi[n].da:]
    domanda = _UN_PO.sub(r"\1", domanda)
    dove, resta = "", []
    altro_posto = _IN_UN_POSTO.search(domanda) and not _DI_VIAGGIO.search(domanda)   # «abito a Lecce, che hotel ci sono a Roma?»: era «a Roma a Lecce»
    for p in [*prima, *dopo]:
        if m := _CI_STA.search(p.testo):
            qui = m["dove"] if _liscio(m["dove"]) not in _liscio(f"{domanda} {dove}") and not altro_posto else ""
            if qui and not _IN_CHE_GIORNO.search(domanda) and (g := _IN_CHE_GIORNO.search(p.testo, m.end()) or _PER_LA_FESTA.search(p.testo)):   # «siamo a Lecce per capodanno, che si fa?»
                qui = f"{qui} {g[0]}"
            dove = f"{dove} {qui}" if dove and qui and _DI_VIAGGIO.search(domanda) else dove or qui   # «lavoro a Bologna e abito a Modena, quanto costa l'abbonamento del treno?»: servono tutti e due
            senza = re.sub(r"^\W{0,9}(?:e|ma|and|but)\s|(?<![\s,;:])[\s,;:]{1,9}(?:e|ma|and|but)?$", "", " ".join(f"{p.testo[:m.start()]} {p.testo[m.end():]}".split()), flags=re.I)
            resta += [senza] if len(senza.split()) > 1 and any(x.genere == "sua" for x in _pezzi(senza)) else []   # «ho 30 anni e vivo a Roma»: resta che ha 30 anni
        elif not _DIPENDE_DA_CHE_COS_E.search(_liscio(domanda)) and (impegno := _dell_impegno(p.testo)):   # «lunedì ho una visita oncologica a Milano, che hotel ci sono?»: il posto e il giorno, e basta
            dove = dove or ("" if _IN_UN_POSTO.search(domanda) else impegno)
        else:
            resta.append(p.testo)
    racconto = _nudo(_unisci(t, prima) if not dopo and len(resta) == n else ", ".join(resta))
    from . import lavoro_pc   # qui: si appoggia a questo
    if lavoro_pc._INDIRIZZO.search(domanda):   # il sito l'ha detto lui: il resto non serve
        return Divisa("", domanda, dove)
    delicato = bool(_FATTI_SUOI.search(_liscio(racconto)))
    altrove = any((_UN_VIAGGIO.match(p.testo) or _VA_LUI.match(p.testo)) and not _CON_I_SUOI.search(p.testo) for p in prima) and not delicato and _argomento(racconto)   # «vorrei andare a Parigi, quanto costa un volo da Bari?»: il posto l'ha detto prima
    return Divisa(racconto, domanda, dove, (_si_regge(f"{domanda} {dove}", not delicato) or delicato and _parla_d_altro(f"{domanda} {dove}", racconto)) and not altrove)


# Dopo una persona, quello che si dice di lei: «per mio figlio che ha perso il suo», «per la figlia che ha la leucemia». Quello che le piace invece serve.
_FIN_LI = r"(?=\s+(?:sotto|entro|massimo|max|meno|fino|con\s+un\s+budget|da\s+\d)\b|[,;.!?\n]|$)"
_DI_LEI = re.compile(rf"(\b(?:{_MIO}\s+(?:\w+\s+)?)?{_SUOI}(?:\s+di\s+\d{{1,2}}\s+(?:ann[oi]|mes[ei]))?)\s{{0,3}},?\s+che\s+(?!(?:gli\s+|le\s+)?piac|am[ai]|ador|va\s+matt|colleziona|gioca\s+a|suona|pratica|(?:[eè]|e['’])\s+(?:un[ao]?['’]?\s*)?(?:appassionat|fan\b|tifos)|compie|far?[aà]?\s+\d|ha\s+\d{{1,2}}\s+ann)(?:(?:non|mi|si|gli|le|ne|lo|la|ci|gi[aà])\s+){{0,3}}{_VERBI}(?![\w'’])[^,;.!?\n]{{0,200}}?{_FIN_LI}", _I)
_PER_ANDARE_DA = re.compile(rf"\s+(?:per\s+(?:andare|stare|tornare|portare|accompagnare|trovare|vedere|incontrare|passare)\s+(?:[^,;.!?\n]{{0,40}}?\s)?)?(?:da|con|di|a)\s+(?:(?:il|la|lo|l['’]|i|le)\s{{0,3}})?{_MIO}\s+(?:\w+\s+)?{_SUOI}\b", _I)
_DA_CONSEGNARE = re.compile(r"\s+(?:da\s+(?:consegnare|spedire|mandare|ritirare|portare|recapitare)|con\s+consegna)\b[^,;.!?\n]*", _I)


def _senza_code(t: str) -> str:
    return " ".join(_DA_CONSEGNARE.sub(" ", _PER_ANDARE_DA.sub(" ", _DI_LEI.sub(r"\1", t))).split()).strip(" ,;:")


# ------------------------------------------------------------------ le parole per cercarla

_PER_CHI = re.compile(rf"\s{{0,3}}\bper\s+(?:(?:il|la|lo|i|le|gli|l['’])\s{{0,3}})?(?:{_MIO}\s+(?:\w+\s+)?)?(?P<chi>{_SUOI}|bambin[oa]|bimb[oa])\b(?:\s+(?:di\s+)?(?P<n>\d{{1,2}})\s+ann[oi])?", _I)
_PER_UNA_BAMBINA = re.compile(r"(?:figlia|figliola|nipotina|cuginetta|sorellina|bambina|bimba)$", _I)
_E_UN_REGALO = re.compile(r"\b(?:regal\w+|pensierin\w+|gift|present|geschenk|cadeau|regalo)\b", _I)


def per_cercarla(cosa: str) -> str:
    """Per chi e' una bici non si scrive in un sito di annunci: «bici per mio padre» -> «bici», «bici per mia figlia di 5 anni» -> «bici bambina». In un regalo conta, e resta."""
    if _E_UN_REGALO.search(cosa):
        return cosa
    return " ".join(_PER_CHI.sub(lambda m: (" bambina" if _PER_UNA_BAMBINA.search(m["chi"]) else " bambino") if m["n"] and int(m["n"]) < 14 or m["chi"].lower().startswith(("bambin", "bimb")) else " ", cosa).split())


# ------------------------------------------------------------------ che cosa cerca davvero

_UN_ALTRA_COSA = re.compile(r"\b(?:libr[oi]|romanz\w+|fumett\w*|raccont[oi]|stori[ae]|poesi[ae]|problem[ai]|modellin\w*|trenin\w*|plastic[oi]|gioc[oh]\w*|giocattol\w*|foto\w*|immagin\w*|disegn\w*|video|film|documentar\w*|canzon\w*|poster|ristorant\w*|pizzeri\w*|trattori\w*|osteri\w*|bar|"
                            r"parchegg\w*|lavor[oi]|sinonim\w*|informazion\w*|notizi\w*|recension\w*|numero|telefon[oi]|indirizz[oi]|contatt[oi]|mapp[ae]|itinerar\w*|distanz\w*|scioper\w*|rimbors\w*|reclam\w*|assicurazion\w*|taxi|navett[ae]|event[oi]|concert\w*|mostr[ae]|muse[oi]|spiagg\w*|"
                            r"poliz\w*|divis[ae]|unifor\w*|permess[oi]|licenz\w*|document[oi]|storia|significato|spes[ae]|scontrin\w*|fattur\w*|ricevut\w*)\b", _I)


def e_la_testa(chiede: str, regola: re.Pattern) -> bool:
    """«Un hotel vicino al teatro» cerca un hotel; «un ristorante vicino all'hotel», «un libro sui treni», «un lavoro in hotel» no."""
    m = regola.search(chiede)
    return bool(m) and not _UN_ALTRA_COSA.search(chiede[:m.start()])
