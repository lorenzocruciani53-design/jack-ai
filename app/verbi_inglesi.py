"""«Past simple di go», «paradigma di take», «verbo essere in inglese», «verbi irregolari inglesi» (1/1/2027).

Le forme sono state confrontate una per una con «List of English irregular verbs» di Wikipedia (tests/test_verbi_inglesi.py ne tiene l'impronta). Un verbo che non e' nell'elenco lo lascia all'AI:
puo' essere regolare, ma anche scritto male."""
from __future__ import annotations

import re

# infinito, past simple, participio, in italiano; «/» = tutte e due giuste
_ELENCO = """be was/were been essere|beat beat beaten battere|become became become diventare|begin began begun cominciare|bend bent bent piegare|bet bet bet scommettere|bite bit bitten mordere|bleed bled bled sanguinare|blow blew blown soffiare|break broke broken rompere
breed bred bred allevare|bring brought brought portare (qui)|build built built costruire|burn burnt/burned burnt/burned bruciare|burst burst burst scoppiare|buy bought bought comprare|catch caught caught prendere al volo|choose chose chosen scegliere|cling clung clung aggrapparsi|come came come venire
cost cost cost costare|creep crept crept strisciare|cut cut cut tagliare|deal dealt dealt trattare|dig dug dug scavare|do did done fare|draw drew drawn disegnare|dream dreamt/dreamed dreamt/dreamed sognare|drink drank drunk bere|drive drove driven guidare
eat ate eaten mangiare|fall fell fallen cadere|feed fed fed nutrire|feel felt felt sentire, sentirsi|fight fought fought combattere|find found found trovare|flee fled fled fuggire|fly flew flown volare|forbid forbade forbidden proibire|forget forgot forgotten dimenticare
forgive forgave forgiven perdonare|freeze froze frozen gelare|get got got ottenere, diventare|give gave given dare|go went gone andare|grind ground ground macinare|grow grew grown crescere|hang hung hung appendere|have had had avere|hear heard heard sentire (un suono)
hide hid hidden nascondere|hit hit hit colpire|hold held held tenere|hurt hurt hurt far male|keep kept kept tenere, mantenere|kneel knelt/kneeled knelt/kneeled inginocchiarsi|know knew known sapere, conoscere|lay laid laid posare|lead led led condurre|learn learnt/learned learnt/learned imparare
leave left left lasciare, partire|lend lent lent prestare|let let let lasciare, permettere|lie lay lain sdraiarsi|light lit/lighted lit/lighted accendere|lose lost lost perdere|make made made fare, creare|mean meant meant significare|meet met met incontrare|pay paid paid pagare
put put put mettere|read read read leggere|ride rode ridden cavalcare, andare in bici|ring rang rung suonare|rise rose risen sorgere, alzarsi|run ran run correre|say said said dire|see saw seen vedere|seek sought sought cercare|sell sold sold vendere
send sent sent mandare|set set set mettere, fissare|sew sewed sewn cucire|shake shook shaken scuotere|shine shone/shined shone/shined brillare|shoot shot shot sparare|show showed shown mostrare|shrink shrank shrunk restringersi|shut shut shut chiudere|sing sang sung cantare
sink sank sunk affondare|sit sat sat sedersi|sleep slept slept dormire|slide slid slid scivolare|smell smelt/smelled smelt/smelled odorare|speak spoke spoken parlare|spell spelt/spelled spelt/spelled dire lettera per lettera|spend spent spent spendere, passare (il tempo)|spill spilt/spilled spilt/spilled versare|spin spun spun girare
spit spat spat sputare|split split split dividere|spoil spoilt/spoiled spoilt/spoiled rovinare, viziare|spread spread spread spargere|spring sprang sprung balzare|stand stood stood stare in piedi|steal stole stolen rubare|stick stuck stuck attaccare|sting stung stung pungere|stink stank stunk puzzare
strike struck struck colpire|swear swore sworn giurare|sweep swept swept spazzare|swell swelled swollen gonfiarsi|swim swam swum nuotare|swing swung swung dondolare|take took taken prendere|teach taught taught insegnare|tear tore torn strappare|tell told told dire, raccontare
think thought thought pensare|throw threw thrown lanciare|understand understood understood capire|wake woke woken svegliarsi|wear wore worn indossare|weep wept wept piangere|win won won vincere|wind wound wound avvolgere|write wrote written scrivere"""
VERBI: dict[str, tuple[str, str, str]] = {}
for _riga in _ELENCO.replace("\n", "|").split("|"):
    _inf, _past, _pp, _ita = _riga.split(" ", 3)
    VERBI[_inf] = (_past, _pp, _ita)
_PIU_USATI = ("be have do go get make take come see know think say tell give find feel leave put bring buy begin break choose drink drive eat fall forget hear keep learn lose meet pay read run sell send sit sleep speak spend stand swim teach understand wear win write").split()

_TO_BE = """Il verbo **essere** in inglese, **to be**:

| | Presente | Forma breve | Negativa | Domanda | Passato |
|---|---|---|---|---|---|
| io | I am | I'm | I'm not | Am I? | I was |
| tu | you are | you're | you aren't | Are you? | you were |
| lui | he is | he's | he isn't | Is he? | he was |
| lei | she is | she's | she isn't | Is she? | she was |
| esso | it is | it's | it isn't | Is it? | it was |
| noi | we are | we're | we aren't | Are we? | we were |
| voi | you are | you're | you aren't | Are you? | you were |
| loro | they are | they're | they aren't | Are they? | they were |

Futuro: I will be. Participio: been. L'età si dice con to be: I am 12 years old."""
_TO_HAVE = """Il verbo **avere** in inglese, **to have**:

| | Presente | Negativa | Domanda | Passato |
|---|---|---|---|---|
| io, tu, noi, voi, loro | I have | I don't have | Do you have? | I had |
| lui, lei, esso | he has | he doesn't have | Does he have? | he had |

Per quello che si possiede si dice anche I have got (I've got), he has got (he's got). Futuro: I will have. Participio: had. Non si usa per l'età: «ho 12 anni» è I am 12."""
_TO_DO = """Il verbo **fare** in inglese, **to do**:

| | Presente | Negativa | Domanda | Passato |
|---|---|---|---|---|
| io, tu, noi, voi, loro | I do | I don't do | Do you do? | I did |
| lui, lei, esso | he does | he doesn't do | Does he do? | he did |

Participio: done. Do è per compiti e lavori (do the homework); quando si crea qualcosa si usa make (make a cake)."""
_VERBO = r"(?:del verbo |il verbo |verbo |di |del |to |')*(?P<v>[a-z]{2,10})'?"
_COSA = r"(?P<past>past simple|simple past|passato semplice|passato)|(?P<pp>participio passato|participio|past participle|terza forma)|(?P<tutto>paradigma|forme|le tre forme|forma irregolare)"
_CERCA = (re.compile(rf"(?:(?:qual è|quale è|qual'è|dimmi|scrivimi|come si dice) )?(?:il |le |la )?(?:{_COSA}) (?:inglese )?(?:irregolare )?{_VERBO}(?: in inglese| inglese)?"),
          re.compile(rf"(?:il verbo |verbo )?(?:to )?(?P<v>[a-z]{{2,10}})(?: al| nel)? (?:{_COSA})(?: in inglese| inglese)?"))
_LISTA = re.compile(r"(?:(?:la |una |dammi (?:la |una )?|fammi (?:la |una )?|scrivimi (?:la |una )?)?(?:lista|tabella|elenco)(?: completa| completo)? (?:dei |di |con i )?|(?:quali sono )?(?:i |dammi i |scrivimi i )?)(?:principali |più usati |più comuni )?verbi irregolari(?: (?:inglesi|in inglese|dell'inglese))(?: (?:più usati|più comuni|principali|con traduzione|con la traduzione))*")
_INTERO = re.compile(r"(?:(?:coniuga(?:mi|re)?|coniugazione(?: del| di)?|come si coniuga|presente del|il|scrivimi il) )?(?:il )?(?:verbo )?(?P<v>to be|be|essere|to have|have|avere|to do)(?P<ing> (?:in |al presente in )?inglese)?")


def _dette(v: str) -> str:
    return v.replace("/", " o ")


def risposta(testo) -> str:
    """La forma chiesta, o "" se il verbo non e' nell'elenco o la frase dice altro."""
    if not isinstance(testo, str) or not 5 <= len(testo) <= 100 or "\n" in testo:
        return ""
    t = " ".join(testo.replace("’", "'").replace('"', " ").replace("«", " ").replace("»", " ").split()).strip(" ?!.").lower()
    if m := _INTERO.fullmatch(t):
        if m["ing"] or m["v"].startswith("to ") and " " in t[3:] + " " * t.startswith(("coniuga", "come")):
            return {"be": _TO_BE, "essere": _TO_BE, "have": _TO_HAVE, "avere": _TO_HAVE, "do": _TO_DO}[m["v"].removeprefix("to ")]
        return ""
    if _LISTA.fullmatch(t):
        righe = "\n".join(f"| {v} | {_dette(VERBI[v][0])} | {_dette(VERBI[v][1])} | {VERBI[v][2]} |" for v in _PIU_USATI)
        return f"I {len(_PIU_USATI)} verbi irregolari inglesi più usati:\n\n| Infinito | Past simple | Participio | Italiano |\n|---|---|---|---|\n{righe}\n\nTutti gli altri verbi, i regolari, aggiungono -ed: play, played, played."
    for r in _CERCA:
        if not (m := r.fullmatch(t)) or m["v"] not in VERBI:
            continue
        past, pp, ita = VERBI[m["v"]]
        if (m["past"] in ("passato",) or m["pp"] == "participio") and not re.search(r"ingles|\bto ", t):   # «passato di have»: potrebbe essere altro
            return ""
        sotto = f"to {m['v']}, {_dette(past)}, {_dette(pp)}: {ita}"
        if m["tutto"]:
            return f"**{sotto}**."
        return f"**{_dette(past if m['past'] else pp)}**.\n\nParadigma: {sotto}." + (" Si scrive uguale al presente ma si legge «red»." if m["v"] == "read" else "")
    return ""
