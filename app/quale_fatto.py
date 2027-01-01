"""Quale? «Chiudi WhatsApp e Spotify e alza il volume»: chiuso solo Spotify, «ho chiuso WhatsApp e Spotify» passava, perche' qualcosa era stato
chiuso davvero. Lo stesso per «ho scritto a Marco e a Paola» con un messaggio solo, e per due promemoria con uno (22/12/2026).

Una bugia si puo' dire in troppi modi («Dario pure», «via tutto», «di nuovo alle 7:15») per conoscerli tutti: qui si parte dai fatti. Il quaderno
(ragionamento.Quaderno) dice che cosa e' riuscito e che cosa no, la richiesta dice che cosa voleva: quello che manca si sa prima di leggere la risposta
(cosa_manca). Poi si guarda soltanto se la risposta lo da' per fatto (dette: quella frase si toglie) o se non lo ammette da nessuna parte (taciute: la
verita' si aggiunge in fondo, comunque l'abbia raccontata).
Nel dubbio resta com'e', perche' togliere una cosa vera e' un difetto uguale: un clic o un comando possono aver chiuso o mandato proprio quello che
manca, un nome della rubrica che non si riconosce puo' essere lui, quello che era gia' stato fatto prima vale ancora. Solo regole, niente AI."""
from __future__ import annotations

import functools
import re
import unicodedata
from typing import NamedTuple

from . import argini, azioni_pc, fine_sito


class Cosa(NamedTuple):
    nome: str            # come si dice all'utente: «WhatsApp», «Paola», «7:15»
    cerca: str           # come la puo' nominare la risposta (sul testo di _leggi)
    esito: str = ""      # se Jack ci ha provato e non e' andata: che cosa ha risposto lo strumento; "" se non ci ha nemmeno provato
    vista: bool = False   # ha guardato com'e' adesso: «WhatsApp era già chiuso», «quello delle 16 c'era già» puo' essere vero
    dubbia: bool = False  # nella richiesta c'e', ma forse non era da fare: vale solo se la risposta dice chiaro di averla fatta, non se dice «Fatto!»


# Rifiutata dal codice perche' l'utente non la voleva: «non sono riuscito a chiudere tutte le finestre, se vuoi ci riprovo» era una scusa per una cosa mai chiesta (26/12/2026).
_NON_VOLUTA = re.compile(r"(?i)l'utente (?:non (?:l')?ha chiesto|ha detto di lasciare)|\be non ha chiesto di\b")


class Manca(NamedTuple):
    che: str               # "chiudi", "scrivi" o "crea"
    fatti: list[str]       # quello che e' stato fatto davvero
    mancano: list[Cosa]
    altri: str = ""        # gli altri nomi in gioco: dicono di chi parla ogni pezzo di frase
    frase: str = ""        # la frase che lo da' per fatto


# ------------------------------------------------------------------ leggere
@functools.lru_cache(maxsize=2048)
def _liscia(c: str) -> str:
    if c in "*_`«»“”\"":
        return " "
    if c in "è’":
        return "è" if c == "è" else "'"
    d = unicodedata.normalize("NFKD", c)[:1].lower()
    return d if len(d) == 1 and d.isascii() else c


# «Chiuso» detto con un non: «non sono più aperti», «non è rimasto aperto nessuno dei due» («non era aperto» no). E «senza problemi» non e' un problema.
_NON_PIU = re.compile(r"\bnon\s+(?!era|c'era|risultava)(?:[\w']+\s+){0,3}?(?:piu\b(?!\s+(?:possibil|riusc|trov))(?:\s+(?:apert|attiv)\w+)?|(?:apert|attiv)[oaie]\b)"
                      r"(?:\s+nessun\w*(?:\s+de\w+\s+\w+)?)?|\bnessun\w*(?:\s+[\w']+){0,4}?\s+(?:apert|attiv)[oaie]\b")
_NE_NE = re.compile(r"(chiuso\x01[^.!?;:\x01]{0,80}?\b)((?:apert|attiv)[oaie])\b")
_PER_MEZZO = re.compile(r"(?<=\w\s)via(?=\s+(?:whatsapp|telegram|e?-?mail|posta|sms|messaggio)\b)")   # «l'ho mandato via WhatsApp»: non e' «via WhatsApp!»
_SENZA = re.compile(r"\bsenza\s+(?:salvar\w*|problem\w+|error\w+|intopp\w+|perder\w+(?:\s+\w+)?)")


def _leggi(testo: str, che: str = "") -> str:
    """Senza accenti, minuscolo, senza grassetti e virgolette, e lungo uguale: i punti trovati qui valgono sul testo vero. «è» resta: non e' «e»."""
    t = re.sub(r"(?m)^([^\S\n]*)\*(?=\s)", r"\1-", testo).replace("È", "è")
    t = re.sub(r"\w[èé]|[èé]\w", lambda m: m.group(0).replace("è", "e").replace("é", "e"), t).replace("é", "è")
    t = re.sub(r"(?<![\w'])e'(?=\s)", "è ", "".join(map(_liscia, t)))
    t = _MODI_DI_DIRE.sub(lambda m: " " * len(m.group()), _SENZA.sub(lambda m: " " * len(m.group()), t))
    if che != "chiudi":
        return t
    # «Non hai più né Photoshop né il browser aperti»: anche quell'«aperti» e' un chiuso.
    t = _NE_NE.sub(lambda m: m.group(1) + " " * len(m.group(2)), _NON_PIU.sub(lambda m: "chiuso\x01".ljust(len(m.group())), t))
    return _PER_MEZZO.sub("   ", t.replace("\x01", " "))


def _piatto(testo) -> str:
    return " ".join(re.sub(r"[^a-z0-9]", " ", _leggi(str(testo or "")).replace("è", "e")).split())


def _arg(passo: str, nome: str) -> str:
    return (re.search(rf"\b{nome}=(.*?)(?=, \w+=|\)$|$)", passo.partition("(")[2]) or ["", ""])[1].strip()


_FINE = re.compile(r"(?<!^\d)(?<!\n\d)[.!?…]{1,5}(?=[\s)\]]|$)|\n")   # cinque e basta: una fila di puntini senza fine fermerebbe Jack
_PUNTO = re.compile(r"\s*(?:[-•–·]|\d{1,2}[.)])\s")


def _frasi(t: str):
    """(da, a, la riga sopra se questa e' un punto di un elenco)."""
    da, sopra = 0, ""
    for a in [m.end() for m in _FINE.finditer(t)] + [len(t)]:
        if t[da:a].strip():
            punto = bool(_PUNTO.match(t[da:a]))
            yield da, a, sopra if punto else ""
            sopra = sopra if punto else t[da:a]
        da = a


# ------------------------------------------------------------------ che cosa dice la risposta di un nome
_DICE = {che: re.compile(r) for che, r in {
    "chiudi": r"\b(?:(?:ri)?chius|terminat|spent|sistemat|sparit|fermat)[oaie]\b|\bvia\b",
    "scrivi": r"\b(?:scritt|mandat|inviat|spedit|inoltrat|rispost|comunicat|recapitat|consegnat|girat|avvisat|avvertit|informat|contattat|salutat|ringraziat|"
              r"invitat|partit|arrivat|ricevut|dett|chiest|raggiunt)[oaie]\b|\bin\s+(?:copia|viaggio)\b|\bsann?o\b|\bfatti\b|\bfatto\s+sapere\b",
    "crea": r"\b(?:creat|impostat|mess|aggiunt|salvat|fissat|programmat|segnat|inserit|preparat|attivat|pront|annotat|registrat|pianificat|copert)[oaie]\b|\bpreso\s+nota\b|"
            r"\bti\s+(?:chiam|svegli|ricord|avvis|arriv|mand|telefon|facci)\w*|\b(?:trovi|hai|promemoria|svegli[ae]|avvis[oi]|fatt[oi])\b|\bc'[eè]\b|"
            r"\bin\s+(?:calendario|agenda)\b"}.items()}
_FATTO_ORA = {"chiudi": re.compile(r"\b(?:ho|abbiamo)\s+(?:\w+\s+){0,2}?(?:ri)?chius|\bstat[oaie]\s+(?:\w+\s+)?chius|^\W*chius"),
              "crea": re.compile(r"\b(?:ho|abbiamo)\s+(?:\w+\s+){0,2}?(?:creat|mess|impostat|aggiunt|segnat|fissat|programmat|inserit)|\bstat[oaie]\s+(?:\w+\s+)?\w+at[oaie]\b")}
_NO = (r"\b(?:hai|avevi|avete)\s+(?:\w+\s+){0,2}?\w+(?:at|it|ut|ott|ess|us|ert|ost)[oaie]\b|\b(?:non|no|nessun\w*|purtroppo|riman\w+|rimast\w+|rest[aoi]|restat\w+|lasciat\w+|vuoi|vuole|conferm(?:i|are|armi|ato)|(?:tua|mia|una)\s+conferma|riesc\w+|riuscit\w+|riuscir\w+|manc\w+|"
       r"impuntat\w*|incastrat\w*|piantat\w*|rifiut\w*|resist\w+|ancora\s+(?:da|l[iì]|su|in\s+attesa|niente)|fallit\w*|errore|annull\w*|niente|solo|soltanto|lasci\w*\s+(?:stare|perdere)|salt(?:o|at\w+)|bloccat\w*|(?:ri)?prov(?:o|a|i|ato|are|iamo|er\w+)|(?<!\bti\s)(?<!\bvi\s)aspett\w+|attend\w+|attesa|devo|dovr\w+|serv(?:e|ono|ir\w+)|"
       r"impossibil\w*|introvabil\w*|irraggiungibil\w*|occupat[oaie]|forse|bozz[ae]%s)\b|[?❌✖🚫⛔]")
_AMMETTE = {"chiudi": re.compile(_NO % r"|apert[oaie]|aprir\w+|chied\w+|salvare"), "scrivi": re.compile(_NO % ""), "crea": re.compile(_NO % r"|passat[aeio]|c'era(?:no)?\s+gia|gia\s+(?:c'era(?:no)?|present\w+|in\s+(?:agenda|calendario|programma|lista))|esist\w+\s+gia|devi|(?:dimmi|mi\s+dici|fammi\s+sapere)\s+(?:quando|a\s+che|che\s+(?:ora|giorno)|l'ora|il\s+giorno)")}
# Se la frase non lo nomina, deve parlare proprio di quello che non e' andato: «non ti scappa niente», «niente più distrazioni», «Word è aperto», «ti serve altro?» no.
_AMMETTE_ALTROVE = re.compile(
    r"\bnon\s+(?:\w+\s+|\w+'){0,2}?(?:(?:ho|abbiamo|va|fa|vuole|era|erano|ancora|c'è)\b|(?:è|sono|si\s+è|si\s+sono)\s+(?:stat|riusc|andat|partit|arrivat|chius|apert|mandat|possibil|ancora|tutt|success|volut|lasciat)\w*|"
    r"(?:riesc|riusc|trov|poss|pot|risult|rispond|funzion|esist|tutt|fatt|compar|part|arriv|bast|mand|chiud|chius|apr|scritt|creat|mess|lasci|ved)\w*)|"
    r"\bnon\s+(?:mi\s+)?hai\s+(?:dett|dat|specificat|indicat|scritt|confermat)\w+|\bpurtroppo\b|\bproblem\w*|\bintopp\w*|\berror\w*|\bfallit\w*|\bmanc(?:a|ano|ava|ante)\b|"
    r"\bne\s+(?:rest|riman)\w+|\b(?:rest|riman)\w*\s+(?:solo|uno|una|fuori|da|apert\w+|indietro|ancora)\b|\brimast[oaie]\b|\b(?:solo|soltanto)\s+(?:a|per|un[oa]?|il\s+prim\w+|la\s+prim\w+)\b|\bun[oa]\s+sol[oa]\b|"
    r"\b(?:tranne|eccetto|quasi|parzial\w+|in\s+parte|a\s+meta|forse|bozz[ae]|in\s+sospeso|in\s+attesa|attendo|aspetto|mi\s+serv\w+|devo\s+(?:sapere|avere))\b|"
    r"\b(?:ri)?prov(?:o|i|at[oaie]|iamo|are|er\w+)\b|\b(?:impossibil|introvabil|irraggiungibil|annull|impuntat|incastrat|piantat|rifiut)\w*|\b(?:saltat|occupat|bloccat|lasciat|sospes)[oaie]\b|"
    r"\bniente\s+(?:da\s+fare|promemoria|messaggi\w*|mail|svegli\w*|event\w*|chat)\b|\bnessun\w*\s+(?:tracci|chat|risultat|contatt|messagg|promemoria|svegli|rispost)\w*|"
    r"\blasci\w*\s+(?:stare|perdere)\b|\bno\b(?=\s*(?:$|[.,;!]))|\b(?:dimmi|mi\s+dici|fammi\s+sapere)\s+(?:quando|quale?\b|come\s+(?:si\s+chiama|fare|faccio)|dove|chi\b|cosa\s+f|a\s+che|che\s+(?:ora|giorno)|l'ora|il\s+giorno|se\s+(?:l[oaie]\b|devo|posso|salv|riprov|chiud))|\bancora\s+(?:apert|attiv|da\b|li\b|su\b|nient|no\b)|\bchied\w+\s+(?:se|conferma|di\s+salvare)\b|\bsalvare\b|[?❌✖🚫⛔]")
# «Ti serve altro?», «vuoi che faccia qualcos'altro?»: la domanda di chi ha finito.
_CONGEDO = re.compile(r"(?<!l')\b(?:altro|aiut\w+|bisogno)\b")
_OFFRE_ALTRO = re.compile(r"\b(?:serv|poss|vuoi|bisogno|far|aiut)\w*\b")
# «Vuoi che ti segni anche l'incontro?», «ti serve che prepari due appunti?»: una cosa in piu', non quella che manca. «Vuoi che lo chiuda lo stesso?» si'.
_IN_PIU = re.compile(r"^\W*(?:vuoi|ti\s+serv(?:e|ono)|ti\s+va|posso|desideri|preferisci)\b.*\b(?:anche|pure|inoltre)\b|^\W*ti\s+serv(?:e|ono)\s+che\b", re.S)
_QUELLA = re.compile(r"\b(?:riprov|ritent|rifac|salv|chiud|forz|conferm|comunque|stesso|nuovo|ancora)\w*|\bche\s+(?:te\s+)?(?:l[oaie]|gli|l')(?![\w'])\s*\w")
_NON_VICINO = re.compile(r"(?:\b(?:non|tranne|eccetto|salvo|meno|senza|manca\w*|no|se|quando|prima\s+di|avevi|hai)|(?<!ho )\bappena)\b[^,;:.]{0,40}$")
# Il «chiuso» e' subito prima del nome: quello che viene dopo la virgola parla d'altro. Dopo un altro nome non ci dev'essere niente in mezzo («Audacity chiuso, …»).
_GIA_DETTO = {che: (re.compile(rf"(?:{r.pattern})(?:\W+\w[\w']*+){{0,6}}\W*$"), re.compile(rf"(?:{r.pattern})(?:[ ']+(?!e\b)\w[\w']*+){{0,6}}[ ']*$")) for che, r in _DICE.items()}
_ALTRO_VERBO = {"chiudi": re.compile(r"\b\w{2,}(?:at|it|ut|ott|ess|ert)[oaie]\b|\b(?:ho|è|era|sono|ha|sta)\b"),
                "scrivi": re.compile(r"\b\w{3,}at[oaie]\b|\b(?:lett|sentit|vist|apert)[oaie]\b|\b(?:ho|abbiamo|è|sono)\b"),
                "crea": re.compile(r"\b(?:ho|è|sono|devi|parte|comincia|inizia|finisce)\b")}
_PURE = re.compile(r"\b(?:pure|anche|idem|uguale|lo\s+stesso)\b")
_MA = re.compile(r"\b(?:ma|pero|anche\s+se|tranne|solo\s+che)\b")
# «Ho chiuso Spotify, WhatsApp l'ho ridotto»: l'ultimo nome dell'elenco comincia un'altra frase.
_NUOVA = re.compile(r"\s+(?:l'|(?:lo|la|li|le|è|era|erano|sono|ho|si|mi|ti|gli|ha|hanno|va|viene|risulta\w*)\b)")
_TRA = re.compile(r"(?:\s|[,&/+']|\b(?:e|ed|sia|anche|pure|poi|infine|ne|a|ad|al|alla|allo|all|ai|il|lo|la|i|gli|le|l|per|con|di|del|dei|delle|su|via|tramite|whatsapp|"
                  r"telegram|mail|mi[oa]|su[oa]|tu[oa]|alle|ore|app|sched[ae]|finestr[ae]|grupp[oi]|quell[aoei])\b)*")
# Un «che» o i due punti: da li' in poi parla il messaggio. «Sia a Marco che a Paola» no.
_CONTENUTO = re.compile(r"\b(?:che|se|perche|dicendo\w*)\b|:|\bdi\s+\w+[aei]r(?:e|gli|le|si|lo|la|mi|ti)\b")
_L_HA_SCRITTO = re.compile(rf"\W*(?:l'\s*|gli\s+|le\s+|lo\s+)?(?:ho|abbiamo|è|sono)\s+(?:\w+\s+){{0,2}}?(?:{_DICE['scrivi'].pattern})")
_TUTTI = re.compile(r"\b(?:entramb[ie]|ambedue|tutt[ie]\s+e\s+(?:due|tre|quattro|cinque|sei|\d))\b")
_TUTTO = re.compile(r"\b(?:chiuso|mandato|inviato|segnato|sistemato|via)\s+tutto\b|\btutto\s+(?:è\s+)?(?:chiuso|mandato|inviato|segnato|sistemato|a\s+posto|pronto)\b|"
                    r"^\W*(?:(?:ok|okay|ecco|perfetto|certo)\W+)?(?:tutto\s+)?fatto\b(?!\s+(?:solo|in\s+parte|male|sapere))|"
                    # «Chiusi!», «Messaggi inviati», «Avvisati tutti», «Ho preso nota di tutto»
                    r"^\W*(?:chius|mandat|inviat|spedit|avvisat|creat|segnat|impostat|fissat|programmat|aggiunt|salvat)[ei](?:\s+tutt[ei])?\W*$|\bpreso\s+nota\s+di\s+tutto\b|"
                    r"\b(?:messaggi|mail|promemoria|sveglie|eventi|appuntamenti|impegni|programmi|finestre|app)\s+(?:\w+\s+)?(?:chius|mandat|inviat|spedit|creat|segnat|impostat|fissat|"
                    r"programmat|aggiunt|salvat)[ei]\b(?!\s*:)")
# Dentro c'e' un «non», ma non ammette niente: «non ti scappa niente», «non hai scampo».
_MODI_DI_DIRE = re.compile(r"\bnon\s+(?:(?:ti|vi)\s+(?:scapp|sfugg|preoccup|dimentic|perd)\w*(?:\s+(?:niente|nulla|piu)){0,2}|hai\s+(?:piu\s+)?scampo|preoccup\w+|dimentic\w+|te\s+ne\s+\w+|"
                           r"(?:devi|dovrai|serve|occorre)\s+(?:piu\s+)?(?:pensar\w*|preoccup\w+|far\w*|altro)(?:\s+(?:niente|nulla|altro))?|c'[eè]\s+(?:problema|di\s+che|pericolo)|"
                           r"manca\s+(?:niente|nulla|piu\s+niente))\b|\bniente\s+(?:paura|panico|ansia|di\s+che|altro)\b|\bnessun\s+problema\b|\bnon\s+solo\b")


def _nel_messaggio(f: str, gruppi: list, k: int, dopo: str) -> bool:
    """«Ho scritto a Marco che Paola arriva»: Paola sta nelle parole del messaggio. «..., e a papà ho chiesto il vino» no."""
    for m in _CONTENUTO.finditer(f, 0, gruppi[k][0]):
        if m.group(0) == "che" and f[:m.start()].count("sia ") > f[:m.start()].count(" che "):
            continue
        if m.group(0) == ":" and not any(a <= m.start() for _da, a, _chi in gruppi[:k]):
            continue   # «Avvisati: Marco e Paola»: un elenco, non un messaggio
        return not _L_HA_SCRITTO.match(dopo)
    return False


def _come(che: str, f: str, gruppi: list, k: int, sopra: str, provata: bool, ultimo: bool) -> int | None:
    """Che cosa dice la frase f dei nomi del gruppo k: 1 li da' per fatti, -1 ammette che mancano (o lo chiede), 0 niente, None parla d'altro.
    provata: lo strumento ha risposto di no, quindi basta che stia in una frase che racconta cose fatte. ultimo: il nome chiude un elenco."""
    da, a, _chi = gruppi[k]
    prima, dopo = f[gruppi[k - 1][1] if k else 0:da][-300:], f[a:gruppi[k + 1][0] if k + 1 < len(gruppi) else len(f)][:300]
    if f.rstrip(" )\n").endswith("?"):
        return -1
    dice, ammette = _DICE[che], _AMMETTE[che]
    if che == "scrivi":
        if _nel_messaggio(f, gruppi, k, dopo):
            return None
        dopo = _CONTENUTO.split(dopo)[0]
    vicina = re.split(r"[;:–—(]", prima)[-1]
    if _NON_VICINO.search(vicina) or not k and ammette.search(vicina):
        return -1
    pezzi, gia, nuova = re.split(r"[;:–—(]", dopo), bool(_GIA_DETTO[che][bool(k)].search(prima)), bool(_NUOVA.match(dopo))
    if gia and nuova and len(_chi) > 1:   # «Ho chiuso Word e Spotify è ancora aperto»: gli altri sono detti, l'ultimo ha la sua frase
        if not ultimo:
            return 1
        gia = False
    if gia:
        pezzi = re.split(r",(?!\s*(?:ma|pero|anche\s+se|solo\s+che)\b)", pezzi[0])[:1]
    for p in pezzi:
        si, no = dice.search(p), ammette.search(p)
        if no and (not si or no.start() < si.start() or _MA.search(p[si.end():no.start()])):
            return -1
        if si or gia:
            return 1
    if provata or _PURE.search(vicina + dopo):
        return int(bool(dice.search(f) or dice.search(sopra)))
    if ultimo and nuova:
        return 0
    in_mezzo = " ".join(f[x[1]:y[0]] for x, y in zip(gruppi[:k], gruppi[1:k + 1]))   # «Ho chiuso Spotify e ridotto WhatsApp»: un altro verbo
    return int(bool(dice.search(f[:gruppi[0][0]]) or dice.search(sopra)) and not _ALTRO_VERBO[che].search(in_mezzo))


def _gruppi(f: str, nomi: re.Pattern, vale) -> list[tuple[int, int, list[int]]]:
    """I nomi di una frase, messi insieme quando stanno in un elenco: (da, a, quali cose che mancano, -1 per le altre)."""
    gruppi = []
    for m in nomi.finditer(f):
        chi = int(m.lastgroup[1:]) if m.lastgroup != "altro" and vale(int(m.lastgroup[1:]), m.start()) else -1
        if gruppi and m.start() - gruppi[-1][1] <= 40:
            tra = f[gruppi[-1][1]:m.start()]
            if "sia " in f[:gruppi[-1][0]]:
                tra = re.sub(r"\bche\b", "e", tra)
            if _TRA.fullmatch(tra):
                gruppi[-1] = (gruppi[-1][0], m.end(), gruppi[-1][2] + [chi])
                continue
        gruppi.append((m.start(), m.end(), [chi]))
    return gruppi


def _bugie(testo: str, m: Manca, certe) -> Manca | None:
    t, detti, tutti, nominati = _leggi(testo, m.che), {}, None, False
    nomi = re.compile("|".join([*(f"(?P<c{i}>{c.cerca})" for i, c in enumerate(m.mancano)), *([f"(?P<altro>{m.altri})"] if m.altri else [])]))

    def vale(i: int, dove: int) -> bool:
        """«Foto e video mandati»: una persona ha la maiuscola, o «a» davanti. «YouTube su Chrome»: Chrome dice dov'era."""
        if m.che == "chiudi":
            return not _DENTRO.search(f[max(0, dove - 12):dove])
        return m.che != "scrivi" or not m.mancano[i].dubbia or testo[da + dove].isupper() or bool(_DI_CASA.match(m.mancano[i].nome)) or bool(re.search(r"\b(?:a|lui|lei)\b", f[max(0, dove - 2):dove + 3]))
    for da, a, sopra in _frasi(t):
        f = t[da:min(a, da + 1500)]
        gruppi = _gruppi(f, nomi, vale)
        nominati = nominati or bool(gruppi)
        for k, (_da, _a, chi) in enumerate(gruppi):
            for n, i in enumerate(chi):
                if i < 0:
                    continue
                come = _come(m.che, f, gruppi, k, sopra, bool(m.mancano[i].esito), n > 0 and n == len(chi) - 1)
                if come and m.mancano[i].vista and not _FATTO_ORA[m.che].search(f):
                    come = -1
                if come == -1:
                    detti[i] = None
                elif come == 1 or come == 0 and m.mancano[i].nome in certe:
                    detti.setdefault(i, (da, a))
        if tutti is None and not _AMMETTE[m.che].search(f):
            tutto = _TUTTO.search(f)
            if _TUTTI.search(f) and _DICE[m.che].search(f + sopra) or tutto and "fatto" not in tutto.group(0):
                tutti = (da, a, False)
            elif tutto:   # «Fatto!» e basta vale per tutto; «Fatto: ho chiuso Spotify» dice da solo che cosa ha fatto
                tutti = (da, a, True)
    falsi = {i: dove for i, dove in detti.items() if dove}
    zitti = [i for i, c in enumerate(m.mancano) if i not in detti and not c.dubbia]
    if tutti and not (tutti[2] and nominati):
        falsi |= {i: tutti[:2] for i in zitti if not m.mancano[i].vista}
    if not falsi:
        return None
    da, a = min(falsi.values())
    return m._replace(frase=" ".join(testo[da:a].split())[:150], mancano=[c for i, c in enumerate(m.mancano) if i in falsi or i in zitti])


_ITALIANO = re.compile(r"(?i)\b(?:ho|è|sono|hai|gli|della|nel|alle|delle|fatto|tutt[oi]|ecco|adesso|puoi|anche|dimmi|domani|già|che|di|il|(?:chius|apert|spent|mandat|scritt|creat|impostat|avvisat)[oaie])\b")
_STRANIERO = re.compile(r"(?i)\b(?:the|and|is|are|your|you|has|been|el|los|las|y|está|es|que|he|et|les|des|vous|pour|und|der|das|ist|ich|não|você|para|com|os|uma)\b|[^\W\d_\u0000-\u024f]")


def _in_italiano(testo: str) -> bool:
    return bool(_ITALIANO.search(testo)) or not _STRANIERO.search(fine_sito.senza(testo))


def _senza_eco(f: str, sue: set) -> str:
    """Senza le parole della richiesta: a «scrivigli che confermo» risponde «conferma spedita», e quel «conferma» non chiede niente."""
    return re.sub(r"\w{5,}", lambda m: " " if m.group()[:5] in sue else m.group(), f) if sue else f


def taciute(testo, mancanze: list[Manca], chiesto="") -> list[Manca]:
    """Quello che manca di sicuro e che la risposta non ammette da nessuna parte: o tace, o lo da' per fatto in un modo che non si conosce («i tuoi sono
    avvisati», «Steam è sistemato»). La frase vera in piu' non fa danno; il silenzio si', perche' lui crede che sia fatto."""
    zitte, sue_parole = [], {p[:5] for p in _piatto(argini.estremi(chiesto)).split() if len(p) > 4} - {"apert", "ancor", "nient", "nessu"}
    for m in mancanze if isinstance(testo, str) and testo.strip() and _in_italiano(testo) else ():   # in un'altra lingua non si sa se l'ha detto
        t, cose = _leggi(testo, m.che), []
        frasi = [t[da:min(a, da + 1500)] for da, a, _sopra in _frasi(t)]
        frasi = [f for f in frasi if not (f.rstrip().endswith("?") and _CONGEDO.search(f) and _OFFRE_ALTRO.search(f))]
        in_piu = [f.rstrip().endswith("?") and bool(_IN_PIU.search(f)) and not _QUELLA.search(f) for f in frasi]
        # Di un messaggio, dopo i due punti c'e' quello che dice: «ora lo sanno tutti: niente partita».
        altrove = [not piu and bool(_AMMETTE_ALTROVE.search(_senza_eco(f.split(":")[0] if m.che == "scrivi" else f, sue_parole))) for f, piu in zip(frasi, in_piu)]
        for c in m.mancano:
            if c.dubbia or c.vista:
                continue
            sue = [n for n, f in enumerate(frasi) if re.search(c.cerca, f)] if c.cerca else []
            if m.che == "resto":
                if not any(altrove):
                    cose.append(c)
                continue
            # «Word è aperto e la musica è a posto»: aperto e' Word, non dice niente di Spotify.
            suo = lambda f: _APERTO.sub(lambda x: x.group() if re.search(c.cerca, x.group()) else " ", f) if m.che == "chiudi" else f  # noqa: E731, B023
            if not (any(_AMMETTE[m.che].search(_senza_eco(suo(frasi[n]), sue_parole)) or altrove[n + 1:n + 2] == [True] for n in sue) if sue else any(altrove)):
                cose.append(c)
        if cose:
            zitte.append(m._replace(mancano=cose))
    return zitte


# ------------------------------------------------------------------ i programmi
_STESSO = {"whatsapp web": "whatsapp", "google chrome": "chrome", "microsoft edge": "edge", "mozilla firefox": "firefox", "microsoft teams": "teams",
           "google drive": "drive", "visual studio code": "vs code", "esplora risorse": "esplora file", "notepad": "blocco note",
           "gmail": "posta", "messenger": "facebook"}
_BROWSER = {"browser", "chrome", "edge", "firefox", "opera", "brave", "safari"}
_ALTRI_NOMI = {"safari", "signal", "audacity", "gimp", "slack", "onenote", "calendario", "minecraft", "fortnite", "roblox", "valorant", "twitch", "prime video", "notion", "figma",
               "canva", "trello", "anteprima", "finder", "dropbox", "pinterest", "reddit", "wikipedia", "amazon", "ebay", "premiere", "illustrator", "autocad", "libreoffice"}
_PROGRAMMI = sorted({_piatto(n) for n in (azioni_pc._NOMI_NOTI | _ALTRI_NOMI) - {"x", "foto", "orologio", "la posta"}}, key=len, reverse=True)
_UN_NOME = re.compile(r"\b(?:" + "|".join(map(re.escape, _PROGRAMMI)) + r")\b")
_APERTO = re.compile(_UN_NOME.pattern + r"\s+(?:è|era)\s+(?:\w+\s+)?apert[oa]\b")
_SOLO_SUL_PC = {"word", "excel", "powerpoint", "photoshop", "paint", "blocco note", "calcolatrice", "esplora file", "vlc", "obs", "terminale", "vs code", "audacity", "gimp",
                "gestione attivita", "impostazioni", "steam"}
_SITI = {"youtube", "posta", "facebook", "instagram", "netflix", "twitter", "linkedin", "tiktok", "chatgpt", "drive", "calendario", "twitch", "prime video", "notion", "figma", "canva", "trello",
         "pinterest", "reddit", "wikipedia", "amazon", "ebay"}   # chiuso il browser, chiusi anche loro
_DETTO_ANCHE = {"powerpoint": r"presentazion[ei]|slide", "spotify": "musica", "excel": r"foglio(?:\s+di\s+calcolo)?", "word": r"document[oi]", "posta": r"e?-?mail"}
_VERBI = re.compile(
    r"(?P<altro>\b(?:non|senza|invece\s+di|prima\s+di|dopo\s+aver|se|quando|appena|evita\s+di)\s+(?:\w+\s+){0,2}?(?:chiu|(?:ri)?apr)\w+|"
    r"\b(?:ho|hai|ha|abbiamo|avevo|avevi)\s+(?:\w+\s+){0,2}?chius\w+|\b(?:mett|lasci|segn|ricord|svegli|avvis|rispond|dic|tien|tener|mantien|"
    r"scriv|scritt|mand|cerc|alz|abbass|suon|guard|controll|torn|minimizz|riduc|spost)\w*|\b(?:tranne|eccetto|salvo|meno|fuorche|dimmi|dopo|quando|senza|vai|usa|passa|non|ma)\b)|"
    r"(?P<apri>\b(?:ri)?apri(?:mi|re|rmi|ci|lo|la|li|le)?\b|\b(?:avvi|lanci)a(?:mi|re|lo|la)?\b)|(?P<chiudi>\b(?:ri)?chiu(?:d\w*|si\w*|so)\b|\b(?:spegn|ammazz|kill|arrest)\w*|\btermina(?:re|te)?\b|\bfuori\b|\bbasta\s+con\b|\besci\s+da\w*)")
# Tra «chiudi» e un nome ci stanno solo gli altri nomi e queste parole: altrimenti forse parla d'altro («chiudi Word, mi serve solo Excel»).
_ELENCO = re.compile(r"\b(?:e|ed|anche|pure|poi|subito|ora|adesso|infine|sia|per\s+(?:favore|piacere)|perfavore|grazie|jack|tutt[oiae]|il|lo|la|i|gli|le|l|un|una|app|"
                     r"applicazion[ei]|programm[ai]|finestr[ae]|sched[ae]|sit[oi]|pagin[ae]|di|del|della|dei|delle|d|quell[oaie]|mi[oae]|miei|entramb[ie]|due|tre|web|desktop)\b|\bsia\b.*\bche\b")
# Ci ripensa, o lascia scegliere: «chiudi WhatsApp, anzi no, Spotify», «alle 8 o alle 9».
_RIPENSA = re.compile(r"\b(?:anzi|oppure|od?|piuttosto|meglio|(?<!^)scusa(?!\s+(?:il|se|ma|per|jack)\b)|sbagli\w*|cioe|no|massimo)\b")
_LASCIALO = re.compile(r"\s+(?:invece\s+)?(?:no|non|lasci\w+|tien\w+|mantien\w+|resta|rimane|deve\s+rest\w+)\b")
_DENTRO = re.compile(r"\b(?:in|su|sul|da|dal|nel|dentro|con|tramite)\s+$")   # «la scheda di YouTube su Chrome»: Chrome dice dov'e'
_NON_TITOLO = {"finestra", "scheda", "senza", "nome", "pagina", "docx", "xlsx", "pptx", "documento", "programma", "microsoft", "google", "arrivo"}
_GUARDA = re.compile(r"pc_(?:finestre|foto_schermo|guarda_schermo|leggi_schermo|elementi|finestra_leggi|aspetta|browser_aspetta)\(")
_BELLI = {"whatsapp": "WhatsApp", "youtube": "YouTube", "powerpoint": "PowerPoint", "vs code": "VS Code", "vlc": "VLC", "obs": "OBS", "gimp": "GIMP", "chatgpt": "ChatGPT",
          "tiktok": "TikTok", "linkedin": "LinkedIn", "itunes": "iTunes", "posta": "la posta", "browser": "il browser", "blocco note": "il blocco note",
          "calcolatrice": "la calcolatrice", "terminale": "il terminale", "gestione attivita": "la gestione attività", "impostazioni": "le impostazioni"}


def _chi_e(nome) -> list[str]:
    """I programmi nominati, col loro nome solo: «WhatsApp Web - Google Chrome» -> whatsapp, chrome."""
    return [_STESSO.get(n, n) for n in _UN_NOME.findall(_piatto(nome).replace("vscode", "vs code"))]


def _titolo(cosa: str) -> list[str]:
    """Le parole del titolo di una finestra che non sono il programma: «Contratto.docx - Word» -> contratto."""
    return [p for p in _UN_NOME.sub(" ", _piatto(cosa)).split() if len(p) > 3 and p not in _NON_TITOLO]


def _bello(cosa: str) -> str:
    """«Contratto.docx - Word» -> «Contratto» (tra virgolette: e' il titolo della finestra); «whatsapp» -> WhatsApp."""
    solo = re.sub(r"\.\w{2,5}\b|\s+[-–—]\s+.*$", "", cosa).strip() or cosa
    if _titolo(cosa):
        return f"«{solo}»"
    return _BELLI.get(_piatto(solo), solo[:1].upper() + solo[1:] if solo.islower() else solo)


def _nomi_di(chi: str) -> str:
    return r"\b(?:" + "|".join(r"\s+".join(map(re.escape, n.split())) for n in _PROGRAMMI if _STESSO.get(n, n) == chi) + r")\b"


def _col_verbo(chiesto: str, voluto: str, impliciti: bool = False) -> dict[str, bool]:
    """I programmi che voleva chiudere (o aprire), e se e' un dubbio: ogni nome va col verbo che ha davanti («chiudi Word e apri Spotify»), o col primo dopo
    («Discord s'è piantato, chiudilo»). impliciti: senza nessun verbo («ora anche WhatsApp e Signal»), se intanto Jack ha chiuso qualcosa."""
    t = _piatto(chiesto)
    verbi, voluti, incerto = [(m.start(), m.end(), m.lastgroup) for m in _VERBI.finditer(t)], {}, bool(_RIPENSA.search(t))
    for m in _UN_NOME.finditer(t):
        n = _STESSO.get(m.group(0), m.group(0))
        if davanti := next((x for x in reversed(verbi) if x[0] < m.start()), None):
            verbo, tra = davanti[2], t[davanti[1]:m.start()]
        else:
            verbo, tra = (verbi[0][2], t[m.end():verbi[0][0]]) if verbi else ("chiudi" if impliciti else "", t[:m.start()])
            if verbi and (suo := _UN_NOME.search(t, verbi[0][1])) and not _ELENCO.sub(" ", t[verbi[0][1]:suo.start()]).strip():
                continue   # «... nel file Excel e chiudi Word»: quel «chiudi» e' di Word
        if verbo == voluto and not _LASCIALO.match(t, m.end()) and not (n in _BROWSER and _DENTRO.search(t[:m.start()])):
            voluti[n] = voluti.get(n, True) and (incerto or bool(_ELENCO.sub(" ", _UN_NOME.sub(" ", tra)).strip()))
    return voluti


_SENZA_FILE = re.compile(r"(?:pc_|crea_promemoria|chiamami|calendario_|attivita_|posta_|elenca_promemoria|meteo|ricerca_)")


# Chiesti insieme ad altro sul PC: (come si chiama, come lo chiede, che cosa lo copre).
_LIVELLI = [("regolare il volume", re.compile(r"\b(?:volume|audio|suono)\b"), re.compile(r"volume|audio|suono|muto")),
            ("regolare la luminosità", re.compile(r"\bluminosit"), re.compile(r"(?i)luminosit|schermo")),
            ("fermare la musica", re.compile(r"\b(?:spegni|ferma|stoppa|chiudi|togli|(?:metti\s+)?in\s+pausa)\s+(?:la\s+)?musica\b"), re.compile(r"(?i)musica|spotify|itunes|youtube|vlc|media|browser|chrome|edge|firefox|muto"))]


# «Mandale il verbale con allegato il PDF»: da qui partono solo parole. «Digli che l'allegato non si apre» parla d'altro.
_ALLEGA = re.compile(r"\ballega(?:re|mi|gli|le|ci|l[oaie])?\b|\b(?:mand|invi|sped|inoltr|scriv)\w*\b(?:(?!\bche\b)[^.!?;:\n]){0,80}?\b(?:in|con)\s+(?:l'|gli\s+)?allegat[oaie]\b")


def _resto(passi: list, chiesto: str, prima: str, agito: bool, pc: bool) -> Manca | None:
    """«Chiudi Excel e abbassa il volume», «chiudi Telegram e apri la calcolatrice»: il volume e i programmi da aprire, quando intanto Jack ha fatto altro sul PC e
    quello non l'ha nemmeno provato. Un clic o un comando possono essere proprio quello: allora non si dice niente. E l'allegato di una mail partita."""
    descritti, t = [p for p, _ok, _e in passi], _voluto(chiesto)
    if not agito or not all(map(_SENZA_FILE.match, descritti)) or _RIPENSA.search(t) or any(map(_PUO_MANDARE.match, descritti)):
        return None
    if _ALLEGA.search(t) and any(ok and p.split("(")[0] in _MANDANO for p, ok, _e in passi):
        return Manca("resto", [], [Cosa("allegare il file", "")])
    if not pc and not any(p.startswith("pc_") for p in descritti):
        return None
    regola = "regola" in azioni_pc.chiede(chiesto)
    mancano = [Cosa(nome, "") for nome, vuole, copre in _LIVELLI if (regola or nome == "fermare la musica") and vuole.search(t) and not any(map(copre.search, descritti))]
    aperti = [p for p in descritti if "apri" in azioni_pc.famiglie(p) and not p.startswith("pc_messaggio(")]
    da_aprire, nominati = _col_verbo(chiesto, "apri"), {c for p in descritti for c in _chi_e(p)}
    if all(set(_chi_e(p)) & set(da_aprire) for p in aperti):   # ha aperto altro: puo' essere quello, con un altro nome
        mancano += [Cosa(f"aprire {_bello(c)}", "") for c, dubbia in da_aprire.items() if not dubbia and c not in nominati and not (c in _SITI | _BROWSER and nominati & _BROWSER)]
    prima = _leggi(prima)
    return Manca("resto", [], mancano) if mancano and not re.search(r"\b(?:volume|luminosit\w+|musica|apert[oa])\b", prima) else None


def un_browser(passo: str) -> bool:
    """Ha chiuso un browser: «Facebook e Gmail erano tutti e due in Edge, e ho chiuso quello» e' vero con un passo solo."""
    return passo.startswith("pc_chiudi(") and bool(set(_chi_e(_arg(passo, "cosa"))) & _BROWSER)


def _puo_chiudere(passo: str) -> bool:
    """Un clic, un tasto, un comando o un altro lavoro di Jack che puo' aver chiuso qualunque cosa (systeminfo no; un comando che non si legge tutto si')."""
    if passo.startswith(("pc_chiudi(", "connettore_usa(")):
        return False
    famiglie = azioni_pc.famiglie(passo)
    return passo.startswith(("avvia_lavoro", "squadra_")) or "chiudi" in famiglie or "libero" in famiglie and (
        not passo.startswith(("pc_comando(", "esegui_comando(")) or "…" in _arg(passo, "comando"))


def _detto_prima(prima: str, che: str, cerca: str) -> bool:
    """Una risposta di prima (con azioni vere) l'aveva gia' dato per fatto."""
    t = _leggi(prima, che)
    return any(re.search(cerca, t[da:a]) and _DICE[che].search(t[da:a]) and not _AMMETTE[che].search(t[da:a]) for da, a, _s in _frasi(t))


def _programmi(passi: list, chiesto: str, prima: str, agito: bool) -> Manca | None:
    chiusi, falliti, sconosciuti, libero = [], {}, False, False   # falliti: la finestra -> (come si chiama, che cosa ha risposto lo strumento)
    for passo, ok, esito in passi:
        cosa = _arg(passo, "cosa")
        if not passo.startswith("pc_chiudi("):
            if _puo_chiudere(passo):
                falliti, libero = {}, True
        elif ok or esito.startswith("NON ERA APERTO"):
            chi = set(_chi_e(cosa))
            sconosciuti = sconosciuti or not chi
            falliti = {k: v for k, v in falliti.items() if k != _piatto(cosa) and not (chi & set(_chi_e(v[0])) and not _titolo(cosa))}
            chiusi.append((cosa, ok))
        elif esito.startswith("NON CHIUSO") or _piatto(cosa) not in {_piatto(c) for c, _ok in chiusi}:   # chiamato due volte per sbaglio: era gia' chiuso
            falliti[_piatto(cosa)] = (cosa, esito)
    if not chiusi and not falliti and not (agito and all(_SENZA_FILE.match(p) for p, _ok, _e in passi)):   # «chiudi l'Excel con i totali»: sul file, non sul PC
        return None
    a_posto = {c for cosa, _ok in chiusi for c in _chi_e(cosa)}
    a_posto |= {"posta", "outlook"} if a_posto & {"posta", "outlook"} else set()   # «chiudi la posta»: Outlook, o Gmail
    voluti, mancano = _col_verbo(chiesto, "chiudi", bool(chiusi)), []
    for cosa, esito in falliti.values():
        chi, titolo = _chi_e(cosa), _titolo(cosa)
        cerca = [rf"\b{re.escape(p)}\b" for p in titolo]
        if not titolo or not set(chi) & a_posto:   # due finestre di Word: conta il titolo
            cerca += [_nomi_di(c) for c in chi] + [rf"\b(?:{_DETTO_ANCHE[c]})\b" for c in chi if c in _DETTO_ANCHE]
        if set(chi) & _BROWSER and not a_posto & _BROWSER:
            cerca.append(r"\bbrowser\b")
        mancano.append(Cosa(_bello(cosa), "|".join(cerca) or rf"\b{re.escape(_piatto(cosa) or '-')}\b", esito or "no", False, bool(_NON_VOLUTA.search(esito))))
    guardato = any(_GUARDA.match(p) for p, _ok, _e in passi)
    if not libero and not sconosciuti and (any(ok for _c, ok in chiusi) or not guardato):
        gia = a_posto | {c for p, _ok, _e in passi if not _GUARDA.match(p) for c in _chi_e(_arg(p, "cosa") if p.startswith("pc_chiudi(") else p)}
        if a_posto & _BROWSER:
            # «Chiudi Facebook e la posta»: chiuso il browser, chiusi tutti e due. «Chiudi il browser e Spotify» no: sono due cose (se non ha visto che era li').
            gia |= {"browser"} | (_SITI if set(voluti) & _BROWSER and not guardato else set(voluti) - _SOLO_SUL_PC)
        if "browser" in a_posto:
            gia |= _BROWSER
        anche = lambda c: _nomi_di(c) + (rf"|\b(?:{_DETTO_ANCHE[c]})\b" if c in _DETTO_ANCHE else "")  # noqa: E731
        mancano += [Cosa(_bello(c), anche(c), "", guardato, dubbia) for c, dubbia in voluti.items() if c not in gia and not _detto_prima(prima, "chiudi", _nomi_di(c))]
    if not mancano:
        return None
    altri = [_nomi_di(c) for c in dict.fromkeys([*a_posto, *voluti])] + [rf"\b{re.escape(p)}\b" for cosa, _ok in chiusi for p in _titolo(cosa)]
    no = {c.nome for c in mancano}
    return Manca("chiudi", [n for cosa, ok in chiusi if ok and (n := _bello(cosa)) not in no], mancano, "|".join(dict.fromkeys(altri)))


# ------------------------------------------------------------------ le persone
_A = r"(?:(?:ad?|al|allo|alla)\s+|all'\s*)"
_MANDA_A = re.compile(rf"(?i)\b(?P<v>(?:scriv|rispond|comunic|chied|dill|dirl)(?!\w*[ai]t[oaie]\b)\w*|fai\s+sapere|di['ì]|di(?=\s+(?:ad?|al|alla|allo)\s)|(?:mand|invi|sped|inoltr|gir(?!an|av|er|ass|[oò]\b|(?:a|i|are|iamo)\s+(?:(?:un|il|i|dei|la|le|una)\s+)?(?:film|serie|scen[ae]|documentari\w*|spot)\b)|augur)(?!\w*[ai]t[oaie]\b)\w*|"   # «dove girano film a Matera?», «che c'è in giro a Lecce?» (31/12/2026)
                      rf"(?<!una\s)(?<!la\s)(?<!le\s)(?:e-?mail|mail|messaggio|whatsapp|sms)(?=\s+(?:ad?|al|alla|allo)\s))(?=\W)[^.!?\n:]{{0,60}}?\b{_A}"
                      r"(?=(?P<e>[^.!?\n:«\"]{2,90}))")   # (?=...): «chiedi a Nando se viene e di' a Tina che ho prenotato» sono due
_AVVISA = re.compile(r"(?i)\b(?P<v>(?:avvis|avvert|inform|contatt|salut|ringrazi)(?:a|are|i|iamo)?)\s+(?=(?P<e>[^.!?\n:«\"]{2,90}))")
_DI_MANDARE = re.compile(r"(?i)mand|invi|sped|inoltr|gir|di['ì]?$|avvis|avvert|inform")   # «scrivi a Marco» puo' voler dire «preparami il testo», questi no
_MANDA_COSE = re.compile(r"(?i)mand|invi|sped|inoltr|gir|e?-?mail|messaggio|whatsapp|sms")   # questi reggono anche una cosa: «manda a marco foto e video»
_E_A = re.compile(rf"(?:[,;]|\b(?:e|poi|invece)\b)\s*(?:(?:e|poi|anche|pure|invece)\s+)*{_A}(?P<e>[^\W\d_][\w']+(?:\s+[A-ZÀ-Ý][\w']+)?)"
                  r"(?=(?P<p>\s+(?:(?:che|se|grazie|ciao|auguri|ok|okay|buon\w*)\b|di\s+(?:non\s+)?\w+[aei]r(?:e|gli|le|si|lo|la|mi|ti|ci)\b))|\s+di\b|\s+(?:per|il|lo|la|i|gli|le|un|una|invece|su|via|con|quell\w+)\b|\s+l'|\s*[.,;!?]|\s*$)")
_E_COSA_A = re.compile(rf"(?:[,;]|\b(?:e|poi)\b)\s+(?:(?:il|lo|la|i|gli|le|un|una|uno|anche|quell\w+)\b|l'|un')\s*(?:[\w']+\s+){{0,3}}?{_A}(?P<e>[^\W\d_][\w']+)")
_COPIA = re.compile(r"(?i)\b(?:mett\w+|aggiung\w+|con)\s+(?:anche\s+)?(?P<e>[^\W\d_][\w']+)\s+in\s+copia|\bin\s+copia\s+(?:anche\s+)?(?:ad?\s+)?(?P<f>(?-i:[A-ZÀ-Ý])[\w']+)")
_GRUPPO = re.compile(r"\b[Gg]rupp[oi]\s+(?:del(?:la)?\s+|di\s+|dell')?(?P<e>[A-ZÀ-Ý][\w']+|(?!(?:che|di|se|per|su|via|con|whatsapp|telegram|dove|delle?|dei|degli|il|la|e|a)\b)[a-zà-ÿ]{3,})"
                     r"(?:\s+e\s+(?P<f>[A-ZÀ-Ý][\w']+))?")
# «Nel gruppo Mare rispondi a Gigi»: Gigi lo legge li'. «Scrivi nel gruppo e a Paola» no.
_LI_A = re.compile(rf"(?i)(?:\W+(?!(?:e|ed|poi)\b)\w[\w']*+){{0,3}}?\W+(?:scriv|rispond|comunic|chied|di['ì]?\W|fai\s+sapere|mand|invi|inoltr)\w*(?:\W+(?!(?:e|ed|poi)\b)\w[\w']*+){{0,2}}?\W+{_A}(?P<e>[^.!?\n:«\"]{{2,90}})")
_INDIRIZZO = re.compile(r"\b([^\W\d_])([\w+-]{0,64}+)[\w.+-]{0,64}+@[\w-]+(?:\.[\w-]+)+")   # «a ennio@example.com» si legge «a Ennio»
_CI_PENSA_LUI = re.compile(rf"(?i)\b(?:(?:di|dir|chiedi|chieder|scrivi)(?:gli|le)|(?:di['ì]?|chiedi|scrivi|manda)\s+{_A})(?:(?!\bricordati\b)[^.!?\n]){{0,80}}?\bdi\s+$")   # «... e digli di avvisare Gigi»
_ANCHE_A = re.compile(rf"(?i)^\W*(?:(?:ok|bene|e|ed|ora|adesso|poi|anche|pure|idem|uguale|(?:la\s+)?stessa\s+cosa|lo\s+stesso)\W+)+{_A}(?P<v>)(?P<e>[^.!?\n:«\"]{{2,60}}?)\s*+[?!.]*+\s*$")
_E_LUI = re.compile(rf"(?i)^\W*(?:(?:ok|bene|e|ed|ora|adesso|poi|anche|pure)\W+)*{_A}(?P<e>[^\W\d_][\w']+)\s*+[?!.]*+\s*$")
_FINE_NOMI = re.compile(r"(?i)\s(?:che|di|su|per|via|con|dal|dalla|sul|nel|in|se|tramite|digli|dille|dicendo|chiedi\w*|quell\w+|"
                        r"e\s+(?:poi|dimmi|alza|abbassa|metti|mettil\w|apri|chiudi|crea|ricorda\w*|segna|svegliami|porta|fai|fammi|cerca|manda\w*|scriv\w*|di|avvisa))\b|\s['‘“]|\s+e\s+d[iì]'")
_DI_CASA = re.compile(r"(?i)(?:mamma|pap[aà]|babbo|nonn[aoi]|zi[aoe]|sorell[ae]|fratell[oi]|moglie|marito|figli[aoe]?|cugin[aoie]|nipot[ei]|suocer[aoi]|cognat[aoei]|ragazz[ao]|fidanzat[ao]|"
                      r"cap[oai]|prof\w*|avvocat[oa]|commercialista|dottor\w*|medic[oa]|dentista|idraulic[oa]|elettricista|vicin[aoie]|collegh?[aei]|direttor\w+|segretari[ao]|"
                      r"president\w+|padron[ae]|amic[aoi]|maestr[aoe]|insegnant[ei]|allenator[ei]|client[ei]|geometra|architett[oa]|parrucchier[ae]|veterinari[oa])$")
_NESSUNO = {"tutti", "tutte", "lui", "lei", "loro", "me", "te", "noi", "voi", "casa", "cena", "pranzo", "letto", "posto", "parte", "domani", "stasera", "natale", "capodanno",
            "pasqua", "ferragosto", "destra", "sinistra", "schermo", "stampa", "video", "mano", "voce", "tempo", "fine", "inizio", "distanza", "richiesta", "caso", "turno", "quelli", "quelle", "quello", "quella", "altri", "un", "una", "chi", "che", "mezzogiorno", "mezzanotte", "scuola", "lavoro"}
_COSA = re.compile(r"(?i)(?:^|(?<!\s)\s++)(?:il|lo|la|i|gli|le|un|una|uno|quest[oaie]|tutt[oaie]|foto|video|file|document\w+|messagg\w+|e?-?mail|link|indirizz\w+|numer\w+|pdf|audio|vocal\w+|"
                   r"sold\w+|invit\w+|augur\w+|salut\w+|baci\w*|appunt\w+|list[ae]|ricett\w+|preventiv\w+|fattur\w+|contratt\w+|verbal\w+|posizion\w+|screenshot|immagin\w+|gif|not[ae]|"
                   r"curriculum|ricevut\w+|bigliett\w+|programm\w+|orar\w+|conferm\w+|rispost\w+|copi[ae]|niente|qualcosa|subito|oggi|domani|stasera|adesso|ora|dopo|entro|prima|alle|"
                   r"verso|grazie|ciao|buon\w*|ok|okay|no|s[iì]|va\s+bene|certo|perfetto|anche|pure|invece|appena|quando|perch\w+)\b.*$|(?<!\s)\s++(?:l|un)'.*$")
_PUO_MANDARE = re.compile(r"^(?:pc_(?!(?:messaggio|chiudi|apri|impostazioni|finestre|foto_schermo|foto_pagina|elementi|leggi_schermo|guarda_schermo|scorri|aspetta|"
                          r"finestra_leggi|accendi|accedi|browser_(?:apri|leggi|elementi|scorri|guarda|chiudi|aspetta))\()\w+|esegui_comando|connettore_usa|"
                          r"avvia_\w+|\w*(?:lavor|squadra|frecc|mani)\w*)\(")
_MANDANO = {"pc_messaggio": ("a",), "posta_scrivi": ("a", "cc"), "posta_a_tanti": ("destinatari",), "team_scrivi": ("dove",)}
_MANDA_A_CAPO = re.compile(r"(?i)\ba\s+(?:parte|capo|memoria|monte|fondo|quel\s+paese|fuoco|puntino)\b")
_UN_VERBO = re.compile(r"(?i)(?:scriv|mand|svegli|ricord|apri|chiud|mett|alz|abbass|crea|segn|cerc|dimmi|fammi|fai|poi|avvis|chiam|guard|controll|legg|aggiung|prenot|compr|spegn|accend)\w*\b")
_NEL_TESTO = re.compile(r"(?i)\b(?:che|se|perch[eé]|dicendo\w*)\b|[:«\"]|\bdi\s+\w+[aei]re?\b")   # da li' in poi e' quello che c'e' scritto nel messaggio


# «Quanto costa spedire un pacco a Milano?», «come si manda una raccomandata a Londra?», «mando mia figlia a Londra»: e sotto alla risposta c'era «non ho scritto a Milano» (31/12/2026).
_PER_POSTA = re.compile(r"(?i)(?:mand|invi|sped|inoltr)\w*\s+(?:(?:un[oa']?|il|lo|la|i|gli|le|l'|dei|delle|degli|del|della|dell'|due|tre|quattro|cinque|sei|\d{1,4}|qualche|quest[oaie]|mi[oae]|grand[ei]|grosso|piccol[oi])\s*){0,3}\b"
                        r"(?:pacc(?:o|hi|hett[oi])|raccomandat[ae]|plic(?:o|hi)|merc[ei]|vin[oi]|bottigli[ae]|fiori|valigi[ae]|bagagli\w*|cartolin[ae]|telegramm[ai]|vaglia|mobili|scatol\w{1,3}|bici\w*|moto|scooter|macchina|dolci|vestiti|scarpe|container|bancal[ei]|pallet)\b")
_SI_LEGGE = re.compile(r"(?i)\b(?:foto|video|file|docum|messag|e?-?mail|link|indirizz|numer|pdf|audio|vocal|invit|augur|salut|bac[io]|appunt|list|ricett|preventiv|fattur|contratt|verbal|posizion|screenshot|immagin|curriculum|ricevut|bigliett|programm|orar|conferm|rispost|copi|not[ae]|test[oi]|report|relazion|whatsapp|sms|dat[oi]|"
                       r"tutt|quest|quell|cos[ae]|sold|bonific|letter)")


def _va_in_un_posto(m: re.Match) -> bool:
    """Quello che si manda viaggia davvero, o «a Lecce» e' dove, non a chi."""
    if _PER_POSTA.match(m[0]):
        return True
    if not re.match(r"(?i)mand|invi|sped|gir", m["v"]) or not (chi := re.match(r"[^\W\d_][\w'’]+(?:\s+[A-ZÀ-Ý][\w'’]+)?", m["e"])):
        return False
    from . import in_che_citta, solo_la_cosa   # qui: li conosce chi cerca sul web
    in_mezzo = m[0][len(m["v"]):].rsplit(None, 1)[0].strip()
    if _piatto(chi[0]).split()[0] in solo_la_cosa._CITTA_E_NOMI or not in_che_citta._posti(chi[0]):
        return False
    return bool(in_mezzo) and not _SI_LEGGE.search(in_mezzo) or m["v"].lower().startswith("gir") and not in_mezzo


def _chiesti(chiesto: str, solo_da_mandare: bool = False) -> dict[str, bool]:
    """Le persone (e i gruppi) a cui voleva scrivere, come le ha chiamate, e se e' un dubbio: «scrivi a marco e a paola che arrivo», «... e a papà di prendere il pane».
    solo_da_mandare: con un verbo che vuol dire mandare davvero («avvisa», «di'»)."""
    testo, nomi = _INDIRIZZO.sub(lambda m: m.group(1).upper() + m.group(2), _MANDA_A_CAPO.sub(" ", chiesto.replace("’", "'"))), []
    trovati = sorted([*_MANDA_A.finditer(testo), *_AVVISA.finditer(testo)], key=lambda m: m.start())
    trovati = [m for m in trovati or filter(None, [_ANCHE_A.match(testo)])
               if (not solo_da_mandare or _DI_MANDARE.match(m.group("v"))) and not _CI_PENSA_LUI.search(testo[max(0, m.start() - 120):m.start()]) and not (m.re is _MANDA_A and _va_in_un_posto(m))]
    for m in trovati:
        primi = _FINE_NOMI.split(" " + m.group("e"))[0]
        pezzi = re.split(r"(?i)\s*[,&+/]\s*|\s+(?:e|ed|sia)\s+", re.sub(r"(?i)\s+(?:e|ed)\s*$", "", primi))
        cose, ripensa = bool(_MANDA_COSE.match(m.group("v"))), bool(_RIPENSA.search(_piatto(primi)))
        for n, pezzo in enumerate(pezzi):
            nudo = re.sub(rf"(?i)^\s*(?:(?:e|ed|anche|pure|subito|sia)\s+)*(?:{_A})?", "", pezzo)
            if _UN_VERBO.match(nudo) or re.search(r"(?i)\bio\b", nudo):   # «..., svegliami alle 7», «Paola la sento io»
                break
            nome = re.sub(r"(?i)^(?:(?:il|la|lo|i|le|mi[oae]|tu[oae]|su[oae])\s+|l'\s*)+", "", nudo)
            if nome != nudo and not nome[:1].isupper() and not _DI_CASA.match((nome.split() or [""])[0]):
                break   # «a Marco questo file e il contratto»: da qui in poi sono cose
            if re.match(r"(?i)grupp[oi]\b", nome):   # quello lo trova _GRUPPO
                continue
            taglio = _COSA.search(nome)
            nome = nome[:taglio.start()] if taglio else nome
            if n == 0 and nome[:1].islower() and not _DI_CASA.match(nome) and (re.search(r"(?i)\W(?:al|allo|alla|all')\s*$", " " + testo[:m.end()]) or solo_da_mandare
                                                                              and not _NEL_TESTO.search(testo, m.start("e"), m.start("e") + len(primi) + 6)):
                break   # «manda il file al telefono»
            sicuro = n == 0 or len(nudo) < len(pezzo.strip()) or nome[:1].isupper() or bool(_DI_CASA.match(nome)) or not cose or bool(taglio)
            nomi.append((nome, ripensa or not sicuro))
            if taglio or len(_piatto(nome).split()) > 2 and nome.islower():
                break
    if nomi:
        da = trovati[0].start()
        dentro = m.start() if (m := _NEL_TESTO.search(testo, trovati[0].start("e"))) else len(testo)
        for m in _E_A.finditer(testo, da):
            nel_testo = m.start() > dentro
            in_fila = not nel_testo and re.match(r"\s*(?:[:.;!?]|$)", testo[m.end():])   # «al gruppo e pure a irene: campo prenotato»
            if not (m.group("e")[:1].isupper() or _DI_CASA.match(m.group("e")) or m.group("p") or in_fila) or nel_testo and not m.group("p") and re.search(rf"\b{_A}[A-ZÀ-Ý]", testo[dentro:m.start()]):
                continue   # «che vado a Roma e a Napoli»
            nomi.append((m.group("e"), nel_testo and not m.group("p")))
        nomi += [(m.group("e"), False) for m in _E_COSA_A.finditer(testo, da, dentro) if m.group("e")[:1].isupper() or _DI_CASA.match(m.group("e"))]
    nomi += [(g, False) for m in [*_COPIA.finditer(testo), *_GRUPPO.finditer(testo)] for g in m.group("e", "f") if g]
    puliti = {}   # il nome liscio -> (come l'ha scritto, se e' un dubbio)
    for nome, dubbio in nomi:
        nome = nome.strip(" '")
        p = _piatto(nome)
        if 2 <= len(p) <= 30 and len(p.split()) <= (2 if nome.islower() else 3) and p.split()[0] not in _NESSUNO and not re.search(r"^(?:[dfs]|[a-z]{2})\w*[aei]r(?:e|mi|gli|lo|la)$", nome):
            puliti[p] = (puliti[p][0], puliti[p][1] and dubbio) if p in puliti else (nome, dubbio)
    return dict(puliti.values())


def _stessa(nome: str, rubrica: str) -> bool:
    """«Marco» e «Marco Rossi», «mia mamma» e «Mamma», «Marta» e «marta@example.com»."""
    n, r = (re.sub(r"^(?:(?:il|la|i|le|l|mio|mia|tuo|tua|suo|sua)\s+)+", "", _piatto(x)) for x in (nome, rubrica))
    return bool(n and r) and (n in r or r in n or n.split()[0] in r.split())


def _come_si_chiama(nome: str) -> str:
    """Come lo puo' chiamare la risposta: «Marco Rossi» anche «Marco», «avvocato@example.com» «avvocato»."""
    parole = [p for p in _piatto(re.split(r"[@<]", nome)[0]).split() if len(p) > 1]
    if not parole:
        return re.escape(_piatto(nome) or nome)
    prima = parole[0] if len(parole[0]) > 2 and not _DI_CASA.match(parole[0]) else ""
    return r"\b(?:" + "|".join(dict.fromkeys(x for x in (r"\s+".join(parole), prima) if x)) + r")\b"


_NON_E_UNO = re.compile(r"(?i)(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica|domani|oggi|stasera|natale|pasqua|capodanno|ferragosto|carnevale|"
                         r"pranzo|cena|colazione|merenda|casa|scuola|lavoro|mezzogiorno|mezzanotte|estate|inverno|primavera|autunno)(?![^\W\d_])")   # «e ad aprile?» dopo «che tempo fa a marzo?» (1/1/2027: «l'utente ha chiesto di scrivere a aprile»)
_HA_SCRITTO = re.compile(r"(?i)(?<!c'è )(?<!c'e' )(?<!sta )(?<!era )\b(?:scritt|mandat|inviat|rispost|avvisat|girat|inoltrat|messagg)")


def _persone(passi: list, chiesto: str, prima: str, agito: bool) -> Manca | None:
    chiesti = _chiesti(chiesto)
    provati = {_piatto(r) for p, _ok, _e in passi for k in _MANDANO.get(p.split("(")[0], ()) for r in re.split(r"\s*[,;\n]\s*", _arg(p, k))}
    for c in [c for c in chiesti if len(provati & set(_piatto(c).split())) > 1]:   # «a marco paola e gigi», detto senza virgole: Marco e Paola sono due
        chiesti |= dict.fromkeys(c.split(), chiesti.pop(c))
    gruppi = [(m.start(), g, m.end()) for m in _GRUPPO.finditer(chiesto) for g in m.group("e", "f") if g]
    scritti, falliti, incerto = [], {}, False
    come = lambda r: next((c for c in chiesti if _stessa(c, r)), re.split(r"[@<]", r)[0].strip() or r)  # noqa: E731 - come la chiama lui
    for passo, ok, esito in passi:
        nome = passo.split("(")[0]
        if _PUO_MANDARE.match(passo):   # un clic puo' averlo mandato
            falliti, incerto = {}, True
        if nome == "posta_bozza":
            falliti |= {come(r): "bozza" for r in re.split(r"\s*[,;]\s*", _arg(passo, "a")) if r}
        if nome not in _MANDANO:
            continue
        a_chi = [r for k in _MANDANO[nome] for r in re.split(r"\s*[,;\n]\s*", _arg(passo, k)) if r]
        incerto = incerto or not a_chi or any("…" in r for r in a_chi)
        for r in a_chi:
            if not ok:
                if not any(_stessa(r, s) for s in scritti):   # un secondo messaggio non partito: a lui ha gia' scritto
                    falliti[come(r)] = esito or "no"
                continue
            scritti.append(r)
            if not any(_stessa(c, r) for c in chiesti):   # «Bianchi Scuola»: puo' essere «la prof» che prima non si trovava
                falliti, incerto = {}, True
            falliti = {n: e for n, e in falliti.items() if not _stessa(n, r)}
    nessuno = agito and not scritti and not falliti and not incerto   # «manda a Marco «ci sei?» e chiudi Chrome»: ha chiuso Chrome e basta
    if nessuno:   # «scrivi a Paola» puo' voler dire «preparami il testo»: allora conta solo se dice di averle scritto davvero
        sicuri = {*_chiesti(chiesto, solo_da_mandare=True), *(m.group(1).upper() + m.group(2) for m in _INDIRIZZO.finditer(chiesto))}
        chiesti = {c: d or c not in sicuri for c, d in chiesti.items()}
    da_solo = not passi and _E_LUI.match(chiesto.replace("’", "'"))   # «e a Ennio?», senza fare niente
    if da_solo and _NON_E_UNO.match(da_solo.group("e").strip()):
        da_solo = None
    if da_solo:
        # Se in questa chat non ha ancora scritto a nessuno e' un dubbio: «e al plurale?» dopo una declinazione non e' una persona (24/12/2026).
        chiesti = {da_solo.group("e"): not _HA_SCRITTO.search(prima)}
    # «Di' a Marco, Paola e Gigi che si gioca, siamo tutti nel gruppo Mare»: scritto li', le persone dette prima lo sanno.
    scritti_li = [(da, a) for da, g, a in gruppi if any(_stessa(g, r) for r in scritti)]
    li = chiesto[:max((da for da, _a in scritti_li), default=0)] + " ".join(_FINE_NOMI.split(" " + m.group("e"))[0] for _da, a in scritti_li if (m := _LI_A.match(chiesto, a)))
    chiesti = {c: d for c, d in chiesti.items() if any(c == g for _da, g, _a in gruppi) or c not in li}
    mancano = [Cosa(n, _come_si_chiama(n), e, False, bool(_NON_VOLUTA.search(e))) for n, e in falliti.items()]
    if not incerto and (scritti or da_solo or nessuno):
        mancano += [Cosa(c, _come_si_chiama(c) + (r"|\b(?:a\s+)?(?:lui|lei)\b" if da_solo else ""), "", False, dubbia) for c, dubbia in chiesti.items()
                    if not any(_stessa(c, r) for r in [*scritti, *falliti]) and not _detto_prima(prima, "scrivi", _come_si_chiama(c))]
    if not mancano:
        return None
    return Manca("scrivi", list(dict.fromkeys(map(come, scritti))), mancano, "|".join(dict.fromkeys(map(_come_si_chiama, [*map(come, scritti), *chiesti]))))


# ------------------------------------------------------------------ promemoria, sveglie ed eventi: si riconoscono dall'ora
_CREANO = re.compile(r"^(?:crea_promemoria|chiamami|calendario_crea|attivita_aggiungi)\(")
_CREA_ALTRO = re.compile(r"^(?:connettore_usa|registra_\w+|ricorda_\w+|avvia_\w+|squadra_\w+|programma_\w+|team_\w+|note_crea|documento_crea|crea_(?!promemoria)\w+|(?:scrivi|modifica)_\w+)\(")
_A_PAROLE = {n: i for i, n in enumerate("zero una due tre quattro cinque sei sette otto nove dieci undici dodici".split())}
_ORA = re.compile(r"\b(?:alle|per\s+le|verso\s+le)\s+(?P<h>\d{1,2}|" + "|".join(list(_A_PAROLE)[1:]) + r")\b(?:\s*[:.]\s*(?P<m>\d{2})\b|\s+e\s+(?:(?P<q>mezz[ao]|un\s+quarto|venti|dieci)|(?P<n>[0-5][05]))\b)?"
                  r"(?:\s+(?:di|del|della)\s+(?P<p>sera|pomeriggio|notte|mattin[ao]))?|"
                  r"(?<![\d:.,/])(?P<h2>\d{1,2})(?::(?P<m2>[0-5]\d)|\s+e\s+(?P<q2>mezz[ao]|un\s+quarto))\b(?!\s*(?:euro|€|%|kg|chil|litr|or[ae]\b|ann|mes))|\ball'\s*(?P<u>una)\b|\ba\s+(?P<z>mezzogiorno|mezzanotte)\b")
_GIORNO = re.compile(r"\bil\s+(?P<g>\d{1,2})\b(?![:.,/]\d)(?:\s+(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre))?")
_MINUTI = {"mezza": 30, "mezzo": 30, "un quarto": 15, "venti": 20, "dieci": 10}
_RACCONTA = (r"(?:che|è|perche|quando|se|ho|hai|abbiamo|dev\w+|dobbiamo|part(?:e|o|ono|iamo)|inizia\w*|cominci\w+|finisc\w+|arriv\w+|esc(?:o|e|ono)|usciamo|torn(?:o|a|iamo)|"
             r"prima|dopo|dura|sono|siamo|sara\w*|vien[ei]|vengono|vado|va|vanno|andiamo|passa\w*|chiud(?:e|ono)|apr(?:e|ono)|entr(?:o|a|iamo)|stacc(?:o|a)|scade|tocca|fa|fanno|"
             r"danno|gioca\w*|atterra|decolla|mi|ci|si|invece)\b|c'[eè]")
_ADESSO_FA = re.compile(r"\s*(?!(?:che|perche|quando|se|prima|dopo)\b)" + _RACCONTA)   # «alle 20 chiude il negozio»; «alle 5 e 15 che non mi sveglio» no
# «Avvisa Paola che si parte alle 6 e svegliami alle 5»: le 6 stanno nel messaggio.
_NEL_MESSAGGIO = re.compile(r"\b(?:scriv|avvis(?!am)|avvert|inform|dic|dill|digl|mand|rispond|comunic|chied|dirgl|di(?=\W+ad?\b))\w*\b(?:(?!\b(?:ricordam|svegliam|mett|segn|impost|cre)).)*$")
_E_POI = re.compile(r"\s*(?:,|;|\be\b|\bpoi\b|\n)|.*(?:,|;|\be|\bpoi)\s*$|"
                    r".*(?:,|;|\n|\b(?:e|poi)\b)\s*(?:anche\s+|pure\s+|un\s+|una\s+|la\s+|il\s+)?(?:svegli|ricordam|mett|chiamam|segna|aggiung|impost|crea|fiss|promemoria|appuntament|event|avvisam)\w*(?:\s+[\w']+){0,3}\s*$", re.S)
_UN_ELENCO = re.compile(r"\b(?:promemoria|svegli[ae]|event[oi]|appuntament[oi]|ricordam\w*|segnam\w*)\b[^:.\n]{0,25}:(?!\d)")   # «promemoria: bollo il 28, tagliando il 29»


def _insieme(t: str, modo: re.Pattern, valore) -> tuple[list, bool]:
    """Le ore (o i giorni) di cose diverse chieste insieme: «il latte alle 18 e la palestra alle 20», «alle 8 la pastiglia e alle 20 la cena». Un'ora che racconta
    («svegliami alle 7, il treno è alle 9», «dalle 9 alle 10») non chiede niente. E se e' un dubbio («svegliami alle 7, colazione alle 8»: manca una «e»)."""
    if _RIPENSA.search(t):
        return [], True
    trovate = [m for m in modo.finditer(t) if not re.search(r"\b(?:dalle|dal)\s+[\w:.]+(?:\s+e\s+\w+)?\s*$", t[max(0, m.start() - 25):m.start()])]
    elenco = m.end() if (m := _UN_ELENCO.search(t)) else len(t)
    quali, uniti = set(), False
    for i, (x, y) in enumerate(zip(trovate, trovate[1:])):
        tra, poi = t[x.end():y.start()], t[y.end():y.end() + 12]
        if (len(tra) <= 90 and (_E_POI.match(tra) or x.start() > elenco and re.search(r"[,;\n]|\be\b", tra)) and not re.search(rf"\b{_RACCONTA}", tra) and not _ADESSO_FA.match(poi)
                and not any(_NEL_MESSAGGIO.search(re.split(r"[.!?\n]", t[max(0, z.start() - 120):z.start()])[-1]) for z in (x, y))):
            quali |= {i, i + 1}
            uniti = uniti or x.start() > elenco or bool(re.search(r"\b(?:e|poi|anche)\b|;|\n", tra))
    return list(dict.fromkeys(valore(trovate[i]) for i in sorted(quali))), not uniti


def _ora(m: re.Match) -> tuple[int, int]:
    if m.group("z") or m.group("u"):
        return {"mezzogiorno": (12, 0), "mezzanotte": (0, 0)}.get(m.group("z"), (1, 0))
    if m.group("h2"):   # «sveglia domani 6 e mezza»
        return int(m.group("h2")) % 24, int(m.group("m2") or _MINUTI.get(" ".join((m.group("q2") or "").split()), 0))
    h = int(m.group("h")) if m.group("h").isdigit() else _A_PAROLE[m.group("h")]
    if m.group("p") in ("sera", "pomeriggio") and h < 12:
        h += 12
    return h % 24, int(m.group("m") or m.group("n") or _MINUTI.get(" ".join((m.group("q") or "").split()), 0))


def _detta(ora: tuple[int, int], anche_dodici: bool) -> str:
    """Come la risposta puo' dire un'ora: «alle 19», «le 19:00», «alle 7 di sera», «alle sette»."""
    (h, m), forme, prima = ora, [], r"(?:\b(?:alle|delle|le|ore|dalle)\s+|\b(?:d?all|dell)'\s*)"
    for x in sorted({h, h - 12 if h > 12 and anche_dodici else h}):
        parola = next((n for n, i in _A_PAROLE.items() if i == x and i), "")
        detto = rf"(?:0?{x}{'|' + parola if parola else ''})"
        if m:
            forme.append(rf"(?<![\d:.])0?{x}\s*[:.]\s*{m:02d}(?!\d)")
            forme += [rf"{prima}{detto}\s+e\s+{q}\b" for q, v in _MINUTI.items() if v == m]
        else:
            forme += [rf"{prima}{detto}\b(?![:.]\d)(?!\s+e\s+(?:mezz|un\s+quarto|venti\b|dieci\b))", rf"(?<![\d:.])0?{x}[:.]00(?!\d)"]
    return "|".join(forme + ([r"\bmezzogiorno\b"] if ora == (12, 0) else [r"\bmezzanotte\b"] if ora == (0, 0) else []))


def _uguale(a, b) -> bool:
    """Lo stesso giorno, o la stessa ora detta in dodici o in ventiquattro."""
    return a == b or isinstance(a, tuple) and a[1] == b[1] and a[0] % 12 == b[0] % 12


def _simili(a: str, b: str) -> bool:
    """Lo stesso promemoria riprovato («Buttare la pasta», «buttare la pasta oggi») o un altro («Banca»)?"""
    x, y = (set(p for p in _piatto(s).split() if len(p) > 3) for s in (a, b))
    return not x or not y or bool(x & y)


def _quando(creati: list, chieste: tuple[list, bool], visto: bool, leggi, detta, nome, nominate) -> Manca | None:
    volute, dubbia = chieste
    fatte = [leggi(q) for q, _x, ok, _e in creati if ok]
    male = {leggi(q): e or "no" for q, _x, ok, e in creati if not ok}
    if None in fatte or None in male:
        return None
    resto, mai = list(fatte), []
    for o in volute:   # prima le ore precise: «alle 8 e alle 20» sono due
        resto.remove(o) if o in resto else mai.append(o)
    for o in list(mai):
        if (r := next((r for r in resto if _uguale(o, r)), None)) is not None:
            resto.remove(r)
            mai.remove(o)
    male = {o: e for o, e in male.items() if not any(_uguale(o, f) for f in fatte)}
    # Creato a un'altra ora: puo' essere quello che manca («un po' prima»), se quell'ora non l'aveva detta lui per un'altra cosa.
    altri = [r for r in resto if not any(_uguale(r, x) for x in nominate if x not in volute)]
    mai = [o for o in mai if not any(_uguale(o, x) for x in male)] if fatte and len(altri) < len(mai) < len(volute) else []
    tutte = [*volute, *fatte, *male]
    # Un promemoria solo, «Marco alle 18 e Paola alle 19»: c'e' anche quello.
    mai = [o for o in mai if not any(re.search(detta(o, tutte), _leggi(x)) for _q, x, ok, _e in creati if ok)]
    if not mai and not male:
        return None
    mancano = [Cosa(nome(o), detta(o, tutte), male.get(o, ""), visto and o not in male, dubbia and o not in male or bool(_NON_VOLUTA.search(male.get(o, "")))) for o in [*male, *mai]]
    return Manca("crea", [nome(o) for o in fatte], mancano, "|".join(dict.fromkeys(detta(o, tutte) for o in fatte)))


# Chiesti insieme ad altro, e nemmeno provati: «chiudi Word e svegliami alle 7», «scrivi a Ennio e mettimela in calendario lunedì alle 10».
_METTERE = r"(?:mett|impost|cre|fiss|aggiung|attiv|punt|segn|inser)(?!\w*(?:at|it)[oaie]\b)\w*"
_DA_CREARE = [(re.compile(chiesto), che, nome, detto) for chiesto, che, nome, detto in (
    (rf"\bsvegli(?:ami|arci|aci)\b|\b{_METTERE}\s+(?:\w+\s+){{0,2}}?(?:svegli[ae]|allarme)\b", "sveglia", "la sveglia", r"\bsvegli\w*|\ballarme\b"),
    (rf"\bricorda(?:me|mi|rme|rmi)\w*\b(?!\s+(?:un\s+(?:po|attimo)\s+)?(?:cosa|che\s+(?:cosa|or[ae]|giorno)|come|dove|quando|quant\w+|quale?|chi|perche|se|il\s+(?:nome|numero|codice|titolo|prezzo|programma)|la\s+(?:password|via|data|formula|ricetta)|l'(?:orario|ora|indirizzo)|gli\s+(?:orari|appuntamenti|impegni)|i\s+(?:\w+\s+)?(?:impegni|appuntamenti|compleanni|turni)|le\s+(?:cose|scadenze|date))\b)|\bavv(?:is(?:a|ar)|ert(?:i|ir))mi\b(?!\s+(?:quando|se|appena|non|che)\b)|\b{_METTERE}\s+(?:\w+\s+){{0,5}}?promemoria\b", "promemoria", "il promemoria", r"\bpromemoria\b|\bti\s+(?:ricord|avvis)\w*"),
    (rf"\b{_METTERE}\b[^.!?]{{0,60}}\b(?:in|sul|nel)\s+(?:calendario|agenda)\b", "calendario", "l'evento in calendario", r"\b(?:calendario|agenda|evento|appuntamento)\b"))]
_UN_GIORNO = re.compile(r"\b(?:tra|fra)\s+(?:un'?\s*ora|mezz'?\s*ora|un\s+po|poco|\w+\s+(?:minuti|ore|giorni|settimane))\b|\b(?:oggi|stasera|domani|dopodomani|domattina|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|settimana|mese|giorno|sera|mattina)\b")


# «Metti la cena con Ennio mercoledì alle 20», «segnami la partita di domenica alle 15»: un impegno con la sua ora («metti il volume», «aggiungi alla tabella» no).
_SEGNA = re.compile(r"\b(?:(?:segna|metti|fissa)ti(?=\s+(?:il|lo|la|i|gli|le|un\w*|anche|pure)\b|\s+l')|(?<!\bdi\s)(?<!\bda\s)(?<!\bper\s)(?<!\bdevo\s)(?:mett|segn|fiss|aggiung|inser)(?!\w*(?:at|it)[oaie]\b)\w*)\b(?!\s+che\b)")
_NON_IMPEGNO = re.compile(r"\b(?:che|volume|luminosit\w*|audio|music\w*|canzon\w+|playlist|bran[oi]|film|serie|video|foto|timer|file|document\w*|fogli\w*|tabell\w*|list[ae]|elenc\w+|test[oi]|titol\w+|"
                          r"rig[ah]\w*|colonn\w+|cell[ae]|slide|presentazion\w+|post|annunci\w*|messaggi\w*|mail|diario|registro|pausa|programma|scaletta|frase|punto|paragraf\w+|appunti|not[ae]|insieme|a\s+posto|in\s+(?:ordine|bella|carica)|da\s+parte)\b")
_DOPO_E = re.compile(r"[.;!?\n]|\b(?:e|ed|poi)\s+(?=(?:scriv|mand|svegli|ricord|apri|chiud|mett|alz|abbass|crea|segn|cerc|dimmi|fammi|fai|avvis|chiam|guard|controll|legg|aggiung|prenot|spegn|accend)\w*\b)")
_A_JACK = re.compile(r"(?:^|[,;.!?\n]|\b(?:e|ed|poi|anche|inoltre|infine|quindi|mi|puoi|potresti|dovresti|vorrei|voglio|favore|piacere|jack|ok|ciao|ora|adesso))\s*$")


_DI_TEMPO = set("oggi stasera domani dopodomani domattina lunedi martedi mercoledi giovedi venerdi sabato domenica mattina pomeriggio sera notte giorno giorni settimana prossima prossimo "
                "minuti ore prima dopo alle dalle entro verso mezza mezzo quarto mezzogiorno mezzanotte anche pure inoltre favore piacere grazie calendario agenda promemoria sveglia "
                "della delle dello degli sulla questa questo quella quello devo dobbiamo".split())


def _sue_parole(s: str) -> set[str]:
    return {p[:5] for p in _piatto(s).split() if len(p) > 3 and p not in _DI_TEMPO and not p.isdigit()}


def _volute(t: str, chiesto: str, passi: list) -> list[tuple[str, str, str, set]]:
    """Ogni cosa che ha chiesto di creare: (genere, come si chiama, come la puo' nominare la risposta, le parole sue). «Scrivi a Rita svegliami alle 7»: quello sta nel
    messaggio. t: chiesto letto da _voluto, lungo uguale."""
    mandati = " ".join(_leggi(_arg(p, "testo")) for p, _ok, _e in passi if p.split("(")[0] in _MANDANO)

    def suo(m: re.Match) -> bool:
        prima = re.split(r"[.!?\n]", t[max(0, m.start() - 160):m.start()])[-1]
        return bool(_A_JACK.search(prima) or not _NEL_MESSAGGIO.search(prima)) and not re.search(rf"\b{m.group().split()[0]}\b", mandati)
    trovate = {}
    for vuole, che, nome, detto in _DA_CREARE:
        for m in filter(suo, vuole.finditer(t)):
            trovate.setdefault(m.start(), (che, nome, detto, m.end()))
    for m in _SEGNA.finditer(t) if all(_SENZA_FILE.match(p) for p, _ok, _e in passi) else ():
        coda = _DOPO_E.split(t[m.end():m.end() + 100])[0]
        if (ora := _ORA.search(coda)) and not _NON_IMPEGNO.search(coda) and suo(m) and not any(da <= m.start() < x[3] for da, x in trovate.items()):
            o = _ora(ora)
            trovate[m.start()] = ("impegno", f"l'impegno delle {o[0]}:{o[1]:02d}", _detta(o, True), m.end())
    volute, inizi = [], sorted(trovate)
    for da, poi in zip(inizi, [*inizi[1:], len(t)]):
        che, nome, detto, a = trovate[da]
        fine = m.start() if (m := re.compile(r"[.;!?\n]|\b(?:e|poi)\s*$").search(t, a, poi)) else poi
        parole = set() if re.match(r"\w+\s+(?:anche\s+|pure\s+)?che\b", t[da:fine]) else _sue_parole(re.sub(r"^\w+", "", t[da:fine]))   # «ricordami anche che scade»: spiega
        if che == "promemoria" and (di := re.search(r"(?i)\s(d(?:i\s+|')[^,.;!?\n]{3,60})", chiesto[da:fine])):
            nome = "il promemoria " + " ".join(di.group(1).split())
        volute.append((che, nome, detto, parole))
    return volute


def _non_tutte(creati: list, volute: list, t: str) -> Manca | None:
    """«Segna il dentista giovedì alle 11 e ricordami mercoledì sera di preparare i documenti», con l'evento solo: ne ha chieste piu' di quante ne ha provate, e di quella
    non c'e' traccia. Senza parole sue («... e ricordamelo un'ora prima») non si sa."""
    if not 0 < len(creati) < len(volute) or _RIPENSA.search(t) or any("…" in x[1] for _che, x in creati):
        return None
    fatte = set().union(*(_sue_parole(testo) for _che, (_q, testo, _ok, _e) in creati))
    mancano = []
    for che, nome, _detto, parole in volute:
        if che == "sveglia":
            c_e = any(strumento == "chiamami" or "svegl" in _piatto(testo) for strumento, (_q, testo, _ok, _e) in creati)
        elif che == "calendario":
            c_e = any(strumento == "calendario_crea" for strumento, _x in creati)
        else:
            c_e = not parole or bool(parole & fatte)
        if not c_e:
            mancano.append(Cosa(nome, r"\bsvegli\w*" if che == "sveglia" else r"\b(?:calendario|agenda)\b" if che == "calendario" else r"\b(?:" + "|".join(sorted(parole)) + r")\w*"))
    return Manca("crea", [f"«{x[1]}»" for _che, x in creati if x[2] and x[1]], mancano) if 0 < len(mancano) < len(volute) else None


def _orari(passi: list, chiesto: str, prima: str, agito: bool) -> Manca | None:
    if any(_CREA_ALTRO.match(p) or _CREANO.match(p) and "ripeti=ore" in p for p, _ok, _e in passi):
        return None
    creati, t = [(p.split("(")[0], (_arg(p, "quando") or _arg(p, "inizio") or _arg(p, "scadenza"), _arg(p, "testo") or _arg(p, "titolo"), ok, e))
                 for p, ok, e in passi if _CREANO.match(p)], _voluto(chiesto)
    visto = any(re.match(r"(?:elenca_promemoria|calendario_eventi|attivita_elenco)\(", p) for p, _ok, _e in passi)   # «quello delle 16 c'era già»
    if not creati:
        if not (agito or visto) or _RIPENSA.search(t) or any(_PUO_MANDARE.match(p) for p, _ok, _e in passi) or not (_ORA.search(t) or _UN_GIORNO.search(t)):
            return None
        mancano = [Cosa(nome, detto, "", visto) for _che, nome, detto, _sue in _volute(t, chiesto, passi) if not _detto_prima(prima, "crea", detto)]
        return Manca("crea", [], mancano) if mancano else None
    # Un tentativo andato male e poi rifatto (a un'altra ora, con un altro testo quasi uguale) non manca piu'.
    con_che = [(che, x) for n, (che, x) in enumerate(creati) if x[2] or not any(y[2] and che == altro and _simili(x[1], y[1]) for altro, y in creati[n + 1:])]
    creati = [x for _che, x in con_che]
    return (_quando(creati, _insieme(t, _ORA, _ora), visto, lambda q: (int(x[1]), int(x[2])) if (x := re.search(r"[T ](\d{2}):(\d{2})", q)) else None,
                    lambda o, tutte: _detta(o, ((o[0] + 12) % 24, o[1]) not in tutte), lambda o: f"{o[0]}:{o[1]:02d}", list(map(_ora, _ORA.finditer(t))))
            or _quando(creati, _insieme(t, _GIORNO, lambda m: int(m.group("g"))), visto, lambda q: int(x[1]) if (x := re.match(r"\d{4}-\d{2}-(\d{2})", q)) else None,
                       lambda g, _tutte: rf"\b(?:il|del|l')\s*0?{g}\b(?![:.,/]\d)|(?<![\d/.:])0?{g}\s*[/.-]\s*\d{{1,2}}\b|\b{g}\s+(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b", str, [int(m.group("g")) for m in _GIORNO.finditer(t)])
            or (None if visto else _non_tutte(con_che, _volute(t, chiesto, passi), t)))


# «Ho creato i due promemoria», con uno solo: qui conta il numero, anche senza ore.
_NUMERI = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5, "2": 2, "3": 3, "4": 4, "5": 5}
_QUANTI = re.compile(r"\b(?:entramb[ie]\s+(?:i|le|gli)|(?P<n>due|tre|quattro|cinque|[2-5]))\s+(?:promemoria|svegli[ae]|event[oi]|appuntament[oi]|impegn[oi]|chiamate)\b")
_CREATO = re.compile(r"\b(?:creat|impostat|mess|aggiunt|salvat|fissat|programmat|segnat|inserit|preparat|attivat)[oaie]\b")


def _contati(testo: str, passi: list, prima: str) -> Manca | None:
    fatti = [p for p, ok, _e in passi if ok and _CREANO.match(p)]
    if not fatti or _DICE["crea"].search(_leggi(prima)) or any(_CREA_ALTRO.match(p) for p, _ok, _e in passi):
        return None
    cose = [_arg(p, "testo") or _arg(p, "titolo") for p in fatti]
    if any(re.search(r"\se\s|[,;+&]", c) for c in cose):   # «latte e pane»: uno solo, ma ci sono tutte e due le cose
        return None
    t = _leggi(testo)
    for da, a, _sopra in _frasi(t):
        f = t[da:a]
        if (m := _QUANTI.search(f)) and (n := _NUMERI[m.group("n") or "due"]) > len(fatti) and _CREATO.search(f) and not _AMMETTE["crea"].search(f) and not re.search(
                r"\bsol(?:o|tanto)\b", f):
            return Manca("crea", cose, [Cosa(str(n - len(fatti)), "")], "", " ".join(testo[da:a].split())[:150])
    return None


# ------------------------------------------------------------------ per verita.py
_INCOLLATO = re.compile(r"\n[^\S\n]*\n|(?im:^[^\w\n]*(?:inoltrato|da|from|oggetto|subject|a|to)\s*:)")


def _solo_la_richiesta(chiesto: str) -> str:
    """Senza quello che ha incollato: «rispondi a questa mail: «... avvisa Marco e Paola ...»» chiede solo di rispondere. Una richiesta lunghissima non si indovina."""
    chiesto = _INCOLLATO.split(chiesto.strip(), maxsplit=1)[0]
    if len(chiesto) > 600:
        return ""
    return re.sub(r"«[^»]{12,}»|“[^”]{12,}”|\"[^\"]{12,}\"", lambda m: "«" + " " * (len(m.group()) - 2) + "»", chiesto)


def _voluto(chiesto: str) -> str:
    """La richiesta da leggere parola per parola: il punto di un indirizzo («marta@example.com») non finisce la frase."""
    return _leggi(_INDIRIZZO.sub(lambda m: m.group().replace(".", "_"), chiesto))


def cosa_manca(passi: list, chiesto="", prima="", agito: bool = False, pc: bool = False) -> list[Manca]:
    """Quello che voleva (o che Jack ha provato a fare) e che non e' stato fatto, dai soli fatti. passi: (descrizione, riuscito, esito) di tutti i passi, in ordine.
    prima: le risposte di prima di questa chat, quelle con azioni vere. agito: in questa risposta ha fatto davvero almeno una cosa. pc: puo' usare un PC."""
    chiesto, prima = _solo_la_richiesta(str(chiesto or "")), str(prima or "")[-6000:]
    return [m for m in (_programmi(passi, chiesto, prima, agito), _persone(passi, chiesto, prima, agito), _orari(passi, chiesto, prima, agito),
                        _resto(passi, chiesto, prima, agito, pc)) if m]


def dette(testo, passi: list, mancanze: list[Manca], certe=frozenset(), prima="") -> list[Manca]:
    """Quello che manca e che la risposta da' per fatto, per ogni genere: la prima frase che lo dice, con le cose dette li' o taciute (quelle ammesse sono gia' a
    posto). certe: i nomi gia' trovati falsi nella risposta intera, quando questo ne e' solo un pezzo («- 12:00 bollette»)."""
    if not isinstance(testo, str) or not testo.strip():
        return []
    trovate = [b for m in mancanze if m.che != "resto" and (b := _bugie(testo, m, certe))]   # «ho aperto Word» senza averlo aperto lo sa gia' azioni_pc.frase_falsa
    if not any(m.che == "crea" for m in trovate) and (contati := _contati(testo, passi, prima)):
        trovate.append(contati)
    return trovate


def _in_fila(nomi) -> str:
    nomi = [n for n in dict.fromkeys(" ".join(str(n).split()) for n in nomi) if n]
    return ", ".join(nomi[:-1]) + " e " + nomi[-1] if len(nomi) > 1 else "".join(nomi)


def verita(m: Manca) -> str:
    """Quello che legge l'utente al posto della frase falsa (o in fondo, se la risposta tace)."""
    fatti, mancano, esiti = _in_fila(m.fatti), [c.nome for c in m.mancano], [c.esito for c in m.mancano]
    tutti = lambda parole: all(re.search(parole, e) for e in esiti)  # noqa: E731
    no = ": non mi hai dato l'ok." if tutti(r"^\W*L'utente NON") else ""
    if m.che == "chiudi":
        perche = no or (f": {'chiedono' if len(mancano) > 1 else 'chiede'} se salvare. Dimmi cosa faccio." if tutti("alvare") else
                        ". Se vuoi ci riprovo: dimmelo." if any(esiti) else ". Se vuoi lo faccio: dimmelo.")
        return (f"Ho chiuso {fatti}, ma non {_in_fila(mancano)}" if fatti else f"Non {'sono riuscito a chiudere' if all(esiti) else 'ho chiuso'} {_in_fila(mancano)}") + perche
    if m.che == "scrivi":
        a = lambda nomi: _in_fila([f"a {n if n[:1].isupper() or _DI_CASA.match(n.split()[0]) else n.title()}" for n in nomi])  # noqa: E731
        perche = no or (": non trovo la chat. Dimmi come si chiama in rubrica." if tutti("(?i)non trovo la chat") else ". Se vuoi scrivo anche lì: dimmelo.")
        if not fatti and not no and not any(esiti):   # non ci ha nemmeno provato: non e' detto che da qui possa
            perche = ". Se vuoi ci provo: dimmelo."
        return (f"Ho scritto {a(m.fatti)}, ma non {a(mancano)}" if fatti else f"Non ho scritto {a(mancano)}") + perche
    if m.che == "resto":
        if mancano == ["allegare il file"]:
            return "Non ho allegato niente: da qui mando solo parole."
        fatto = {"regolare": "regolato", "fermare": "fermato", "aprire": "aperto"}
        return "Non ho " + ", e non ho ".join(f"{fatto[v]} {cosa}" for v, _, cosa in (n.partition(" ") for n in mancano)) + ". Se vuoi lo faccio: dimmelo."
    if any(not c.cerca for c in m.mancano):   # contati, senza sapere quali
        return (f"Ne ho creato uno solo: {fatti}." if len(m.fatti) == 1 else f"Ne ho creati {len(m.fatti)}: {fatti}.") + " Se vuoi creo anche il resto: dimmelo."
    if not any(c.nome[:1].isdigit() for c in m.mancano):
        return f"Non ho messo {_in_fila(mancano)}. Se vuoi lo faccio: dimmelo."
    quelli = lambda quando: _in_fila([f"quello delle {q}" if ":" in q else f"quello del {q}" for q in quando])  # noqa: E731
    perche = no or (": quell'ora è già passata." if tutti("futuro") else f". Se vuoi {'lo' if len(mancano) == 1 else 'li'} creo: dimmelo.")
    return (f"Ho creato solo {quelli(m.fatti)}, non {quelli(mancano)}" if fatti else f"Non ho creato {quelli(mancano)}") + perche


def nota_tace(m: Manca) -> str:
    """Quello che ha chiesto, che non ha nemmeno provato a fare e che la risposta non ammette: prima di dirglielo, si prova a farlo."""
    modo = {"chiudi": "chiudere {}", "scrivi": "scrivere a {}", "resto": "{}"}.get(m.che, "creare {}")
    return (f"(Controllo automatico di Jack, non dell'utente) L'utente ha chiesto anche questo: {_in_fila([modo.format(c.nome) for c in m.mancano])}. Non risulta fatto, e la tua risposta non lo "
            "dice. Rileggi la sua richiesta: se lo voleva davvero fallo adesso con lo strumento giusto, se non ci riesci o ti manca qualcosa dillo; se non lo voleva non farlo. "
            "Poi riscrivi la risposta, senza nominare questo controllo.")


def nota(m: Manca) -> str:
    """La nota che rimanda l'AI a fare quello che manca, o a dire com'e' andata."""
    if not m.frase:   # trovato insieme a una bugia, ma questo l'ha solo taciuto
        return nota_tace(m)
    che = {"chiudi": "risulta chiuso solo", "scrivi": "risulta scritto solo a", "crea": "risulta creato solo"}[m.che]
    andati = "; ".join(f"{c.nome}: «{' '.join(c.esito.split())[:90]}»" for c in m.mancano if c.esito not in ("", "no"))
    return (f"(Controllo automatico di Jack, non dell'utente) Hai scritto «{m.frase}», ma {che}: {_in_fila(m.fatti) or 'niente'}. Manca: "
            f"{_in_fila([c.nome for c in m.mancano if c.cerca]) or 'il resto'}. " + (f"Lo strumento aveva risposto {andati}. Di' com'e' andata. " if andati else
            "Fallo adesso con lo stesso strumento, uno per volta, poi racconta solo quello che e' successo davvero. ") + "Se non ci riesci, dillo.")
