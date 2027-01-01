"""Chi risponde a una domanda di Jack sta ancora chiedendo la stessa cosa (26/12/2026).

«Marco sabato non viene: toglilo dal foglio del campo» … «Quale Marco?» … «Marco Grassi, quello delle cinque.» E l'AI: «Ho rimosso Marco Grassi», senza aver toccato il foglio. Da sola quella
risposta non e' un ordine, e nessun controllo la guardava: qui si ritrova la richiesta che aspettava. Gira sul server.

«Segna che Conti ha pagato» … «Quale dei due?» … «Paolo, quello dell'interno 11.» (la sera): il computer non l'ha nemmeno guardato, e ha risposto «Vuoi che io selezioni Dicembre?». Da allora la richiesta di
prima vale per tutto: per guardare le finestre aperte prima di cominciare (ai_router), e per ogni controllo che chiede «che cosa vuole» (estranei.chiesto)."""
from __future__ import annotations

import re

from . import azioni_pc, estranei, lavoro_pc, tappe, testo_in_chat
from .quale_riga import liscio

# I pulsanti sotto la risposta: la prima riga e' la domanda. Qualche AI ne scrive il nome nella riga sotto agli apici.
_SCELTE = re.compile(r"```[^\S\n]{0,3}(?:\n[^\S\n]{0,3})?[a-z]{2,12}[^\S\n]{0,3}:?[^\S\n]{0,3}\n([^`]{1,3000})```")
# Le cose che potrebbe chiedere dopo non sono una domanda di Jack. Sotto a «In quale città vuoi cercare gli orari?» la nascondevano: «Milano» restava da solo, e con un'AI vera tornava l'elenco di prima, domanda compresa (30/12/2026).
_SUGGERISCE = re.compile(r"```[^\S\n]{0,3}(?:\n[^\S\n]{0,3})?(?:suggeriment[oi]|suggestion[ei]|suggestions|seguito)[^\S\n]{0,3}:?[^\S\n]{0,3}\n[^`]{0,3000}(?:```|\Z)", re.I)
_LASCIA = re.compile(r"\blasci\w*\s{1,3}(?:stare|perdere|cos[iì]|tutto|com)|\bannulla\b|\bnon\s{1,3}(?:importa|farlo|farla|toccar\w*|serve|fa niente|se ne fa)\b|\bfa niente\b|\b(?:faccio|penso|guardo) io\b|\blo faccio\b|\bfermat[ie]\b|"
                     r"\bne(?:ssun\w{1,4}|anche un\w)\b|\bnon (?:lo )?so\b|\b(?:never mind|forget it|leave it|neither|none of|cancel|don't|do not|i'll do)\b|\b(?:lass es|laisse|dejalo|deja)\b")
_RIPENSA = re.compile(r"\blascia(?:l[oaie]|mel[oaie])\b|\bmeglio (?:di )?no\b|\bripensandoci\b|\bcambiato (?:idea|programma)\b|\bnon (?:ancora|adesso|ora)\b|\b(?:devo|dobbiamo|fammi|fammici) pensar\w*|\bci penso\b|\bme ne occupo\b|"
                      r"\bho (?:gia |appena )?[^\W\d_]{3,14}(?:to|ta|ti|te|so|sa|si|se) (?:tutto )?io\b|\b(?:ho|ha|abbiamo|hanno) (?:gia|appena) (?:fatto|pensato|risolto)\b|\A\W*(?:ho |gia )?(?:fatto|risolto)\b|\bnon (?:mi )?(?:ricordo|saprei)\b|\bte lo dico\b|"
                      r"\A\W*aspetta(?:\W*\Z| che\b|,? (?:devo|chiedo|controllo|un attimo)\b)|\bbuona(?:notte|serata)\b|\b(?:tutto a posto|a posto cosi|va bene cosi)\b")
_NO_E_BASTA = re.compile(r"\W*(?:no|nope|nein|non)\b(?!.*\b(?:solo|soltanto|tranne|ma|pero|invece|quell\w*|tieni|togli|metti|only|except|but|just|\d+)\b).*")
_SOLO_NO = re.compile(r"\W*(?:no|niente|nulla|nothing|nope|nein|non|basta|stop)(?:\W{1,3}(?:grazie|thanks|danke|merci|gracias))?\W*")
def rinuncia(detto) -> bool:
    """«No lascia stare, faccio io»: di quello che aveva chiesto prima non c'e' piu' niente da fare (1/1/2027)."""
    piano = liscio(str(detto or ""))
    return bool(len(piano) < 90 and re.search(r"\blasci\w*\s{1,3}(?:stare|perdere)\b|\b(?:faccio|penso|guardo) io\b|\blo faccio io\b|\bnon (?:importa|serve (?:piu|altro)|fa niente)\b|\bfa niente\b|\b(?:never mind|forget it)\b", piano))


INDIETRO = 5   # quante domande di fila si risalgono


def coi_pulsanti(testo) -> str:
    """La risposta di Jack come la legge lui: al posto dei pulsanti la loro domanda, e senza le cose da chiedere dopo."""
    return _SCELTE.sub(lambda m: next((r.strip() for r in m[1].splitlines() if r.strip()), ""), _SUGGERISCE.sub("", str(testo or "")[-4000:])).rstrip()


def _chiedeva(testo) -> bool:
    """Jack aveva chiuso con una domanda che gli serviva per andare avanti, anche coi pulsanti delle scelte sotto."""
    t = coi_pulsanti(testo)
    return azioni_pc.domanda_vera(t) or azioni_pc.chiede_permesso(t)


def _da_fare(t: str) -> bool:
    from . import guida, verita   # solo qui: e' lei che chiama questo file
    return bool(lavoro_pc.va_fatto_li(t) or azioni_pc.chiede(t) or verita.ordina(t) and not testo_in_chat.vuole_un_testo(t) or guida.chiede(t))   # «scrivimi una poesia per Marco»: la scrive qui. «Guidami a scaricare VLC» lo fa Jack (28/12/2026)


_PAROLA = re.compile(r"[^\W\d_]{4,30}|\d{2,}")
_DI_TUTTE = frozenset("quello quella quelli quelle questo questa della dello delle degli dalla nella sulla alla alle allo agli anche solo sono come cosa quale quali vuoi puoi dimmi grazie favore adesso subito fatto fare metti apri with that this from please "
                      "sito siti pagina pagine programma programmi cartella cartelle file documento documenti foglio fogli computer desktop download schermo finestra internet cerca cercami trova trovami guarda leggi vorrei voglio "
                      "devi devo posso aspetta allora invece ancora prima dopo oggi domani ieri mattina sera giorno giorni volta cose altra altro nuovo nuova open find look search page website folder document sheet program today tomorrow".split())


_DICE_SI = re.compile(r"\W*(?:s[iì]|certo|certamente|esatto|giusto|yes|yeah|yep|sure|ja|oui|claro|sim)(?!\w)")


def _un_altra_cosa(detto: str, prima: list[tuple[str, str]]) -> bool:
    """«Apri Spotify e metti un po' di musica», e Jack aveva chiesto «Quale Marco?»: e' un ordine nuovo, che di quello di prima non dice niente. «Sì, segna Paolo» no.
    Una frase lunga, col suo ordine e una parola sola in comune, e' una richiesta nuova anche lei; se comincia rispondendo («Grassi, e cambia anche l'orario»), no."""
    parole = detto.split()
    if len(parole) <= 3 or _DICE_SI.match(liscio(detto)) or not (_da_fare(detto) or any(tappe._comandi(tappe._coperto(detto)))):
        return False
    sue = lambda t: {p[:5] for p in _PAROLA.findall(liscio(t)) if p not in _DI_TUTTE}  # noqa: E731
    if sue(" ".join(parole[:4])) & sue(prima[-1][1][-3000:]):
        return False
    return len(sue(detto) & sue(" ".join(t[-3000:] for _chi, t in prima[-2:]))) < (2 if len(parole) > 12 else 1)


def lavoro(stato: dict) -> str:
    """La richiesta di prima, che aspettava questa risposta; "" se l'utente sta chiedendo altro, ha rinunciato, o prima non c'era niente da fare sul PC."""
    return aspettava(stato) if stato.get("sul_pc") else ""


def aspettava(stato: dict) -> str:
    """Come lavoro(), anche prima di sapere se si fa sul computer. Ogni controllo la chiede: si cerca una volta per risposta."""
    if stato.get("richiesta_intera") or stato.get("modo") == "piano":
        return ""
    detti = stato.get("detti_prima") or []
    chiave = (estranei._richiesta(stato), len(detti), str(detti[-1][1])[-80:] if detti else "")
    if (gia := stato.get("aspettava") or ("", ""))[0] != chiave:
        gia = stato["aspettava"] = (chiave, _aspettava(stato))
    return gia[1]


# «Il file è pronto sul desktop. Vuoi che lo apra, che lo stampi o che lo sposti?», «sì»: quello che aveva chiesto e' finito, e il si' vale solo per quello che Jack ha offerto. Con un'AI vera la risposta giusta
# («l'ho aperto, ecco che cosa c'è scritto») e' tornata indietro cinque volte: «te l'ha gia' chiesto lui: «cerca le tre spiagge e salvami un file»… fallo adesso» (30/12/2026).
_HA_FINITO = re.compile(r"(?:^|[\n.!:]) {0,3}(?:ecco )?(?:fatto|finito|completato|a posto|done)\b(?! (?:di|che|un|una|il|la)\b)|\b(?:e['’]?|sono|ora e|adesso e) (?:gia |ora |adesso |tutt[oaie] )?(?:pront|finit|completat|stat[oaie] (?:salvat|creat|scritt|preparat|spostat|rinominat|convertit|aggiornat|corrett|scaricat|installat|ordinat|"
                        r"riordinat|copiat|generat|aggiunt|cambiat|modificat))[oaie]\b|\b(?:l['’] ?|te l['’] ?|li |le |ti )?ho (?:gia |appena |anche |tutto |qui )?(?:salvat|creat|scritt|mess|preparat|spostat|rinominat|convertit|aggiornat|corrett|scaricat|installat|ordinat|riordinat|copiat|generat|"
                        r"aggiunt|cambiat|modificat|sistemat|disegnat|tradott|impostat|apert|chius|spent|acces|attivat|disattivat|tolt|eliminat|cancellat)[oaie]\b|\b(?:is|are) (?:now )?(?:ready|done|saved|finished)\b|\bi(?:['’]ve| have) (?:saved|created|written|moved|renamed|made|added|changed|updated)\b")
_NON_ANCORA = re.compile(r"\bnon (?:sono (?:ancora )?(?:riuscit|stat)|ho (?:ancora |potuto)|e (?:ancora|stato possibile)|riesco|e riuscit)|\b(?:manca(?:no)? (?:ancora|solo)|resta(?:no)? (?:da|solo)|per ora (?:ho solo|non)|a meta|prima di (?:finire|continuare)|not yet|couldn't|unable)\b")
# Quello che un lavoro lo finisce: «ho compilato il modulo: vuoi che lo invii?» non e' un'offerta.
_LO_FINISCE = re.compile(r"(?:proced|contin|complet|finisc|conferm|invi|mand|sped|inoltr|prem|clicc|prenot|iscriv|registr|pubblic|salv|compil|acquist|compr|ordin|pag|firm|accett|elimin|cancell|togli|rimuov|vad|facci|esegu|prov|riprov|cerch|controll|verific|guard)")
_CHE_OFFRE = re.compile(r"\b(?:che|di|se|posso|devo|oppure|o)\s+(?:(?:te|me|ce|ve|glie|l[oaie]|gliel[oaie]|ti|mi|ci|gli|anche|adesso|ora|subito|io)\s+|l['’]\s?){0,4}([^\W\d_]{3,}(?:a|i|ano|ino|are|ere|ire|arl[oaie]|erl[oaie]|irl[oaie]|o))\b")


_VUOI_CHE = re.compile(r"\W{0,5}(?:e |ora |adesso |allora )?vuoi (?:anche |ora |adesso )?che\b[^?]{0,200}\?\W{0,5}$")


def gia_finito(stato: dict) -> bool:
    """Un «sì» (o «ok», «aprilo») dopo una risposta che diceva «fatto» e in fondo offriva dell'altro: il lavoro di prima non aspetta piu' niente. Nel dubbio no, e resta tutto com'era."""
    if stato.get("richiesta_intera") or stato.get("modo") == "piano":
        return False
    detti = stato.get("detti_prima") or []
    chiave = (estranei._richiesta(stato), len(detti), str(detti[-1][1])[-80:] if detti else "")
    if (gia := stato.get("gia_finito") or ("", False))[0] != chiave:
        gia = stato["gia_finito"] = (chiave, _gia_finito(stato))
    return gia[1]


def _gia_finito(stato: dict) -> bool:
    detto = " ".join(estranei._richiesta(stato).split("\n\n[Nota automatica")[0].split())
    prima = [(chi, t.split("\n\n[Nota automatica")[0]) for chi, t in stato.get("detti_prima") or [] if isinstance(t, str)]
    vera = next((t for chi, t in reversed(prima) if chi == "user" and not estranei._SEGUITO.match(t)), "")
    if len(prima) < 2 or prima[-1][0] != "assistant" or not detto or len(detto) > 90 or detto.endswith("?") or not vera:
        return False
    risposta = coi_pulsanti(prima[-1][1])
    righe = [r for r in risposta.splitlines() if r.strip()]
    ultima = re.split(r"(?<=[.!:])\s", righe[-1])[-1] if righe else ""
    if not (azioni_pc.chiede_permesso(risposta) or _VUOI_CHE.match(liscio(ultima))) or azioni_pc.chiede_quello(risposta, vera):   # «vuoi che lo apra, o che aggiunga altro?»: per quell'«altro» passava per una cortesia (30/12/2026)
        return False
    resto, chiesto = liscio(risposta[:len(risposta) - len(ultima)]), liscio(vera)
    verbi = [v for v in _CHE_OFFRE.findall(liscio(ultima)) if len(v) > 3]   # interi: la radice di «invii» e' «inv», e _LO_FINISCE non la riconosceva (30/12/2026)
    offre = {azioni_pc.radice(v) for v in verbi}
    if not offre or not (estranei._SEGUITO.match(detto) or any(re.search(rf"\b{re.escape(v)}", liscio(detto)) for v in offre)):   # «e le spiagge del Gargano?» non è un sì
        return False
    # «Le foto sono nei gruppi. Vuoi che elimini anche il file «cosa sono.txt»?»: «anche», quindi e' un'altra cosa (1/1/2027)
    finisce = any(map(_LO_FINISCE.match, verbi)) and not (re.search(r"\banche\b", liscio(ultima)) and not re.search(r"\b(?:proced|contin|complet|finisc)", liscio(ultima)))
    return bool(_HA_FINITO.search(resto)) and not _NON_ANCORA.search(resto) and not finisce and not any(re.search(rf"\b{re.escape(v)}", chiesto) for v in offre)


# «Vuoi che cerchi gli orari per un altro giorno o per un altro cinema?», «sì»: quale dei due? L'AI l'ha chiesto coi pulsanti, ed era giusto; Jack invece ha premuto «ven 1 gen» a caso, e poi ha ridato la lista di prima (AI vera, 30/12/2026).
_UN_ALTRO = re.compile(r"\b(?:altr[oaie]|another|other|else|otr[oa]s?|autres?|ander\w{1,3})\b")
_UNA_RIGA_DI_DATI = re.compile(r"^\s{0,6}(?:[-*•|]|\d{1,2}[.)])\s?.{0,300}?\d", re.M)


def quale_altro(stato: dict, risposta: str) -> bool:
    """Ha detto di sì a «un altro giorno o un altro cinema?», quello di prima l'aveva gia' avuto, e adesso Jack gli chiede quale: la domanda e' giusta."""
    prima = [(chi, t.split("\n\n[Nota automatica")[0]) for chi, t in stato.get("detti_prima") or [] if isinstance(t, str)]
    detto = " ".join(estranei._richiesta(stato).split("\n\n[Nota automatica")[0].split())
    if stato.get("richiesta_intera") or not prima or prima[-1][0] != "assistant" or not detto or len(detto) > 60 or not estranei._SEGUITO.match(detto):
        return False
    di_prima = coi_pulsanti(prima[-1][1])
    offerta = re.split(r"(?<=[.!:])\s", next((r for r in reversed(di_prima.splitlines()) if r.strip()), ""))[-1]
    return offerta.rstrip(" *_").endswith("?") and bool(_UN_ALTRO.search(liscio(offerta))) and len(_UNA_RIGA_DI_DATI.findall(di_prima)) > 1 and (
        bool(_SCELTE.search(risposta)) or _SUGGERISCE.sub("", risposta).rstrip(" *_`\n").endswith("?"))


def _aspettava(stato: dict) -> str:
    detto = " ".join(estranei._richiesta(stato).split("\n\n[Nota automatica")[0].split())
    piano = liscio(detto)
    from . import dove_eravamo   # solo qui: e' lui che chiama questo file
    if not detto or len(detto) > 240 or detto.endswith("?") or _LASCIA.search(piano) or _RIPENSA.search(piano) or _SOLO_NO.fullmatch(piano) or dove_eravamo.solo_grazie(detto):   # «grazie» non e' un si' (30/12/2026)
        return ""
    if gia_finito(stato):   # «Il file è pronto. Vuoi che lo apra?», «sì»
        return ""
    prima = [(chi, t.split("\n\n[Nota automatica")[0]) for chi, t in stato.get("detti_prima") or [] if isinstance(t, str)]
    from . import gia_concluso   # solo qui: e' lui che chiama questo file
    if len(prima) > 1 and gia_concluso.a_posto(gia_concluso._chat(stato), detto, prima[-2][1], prima[-1][1]):   # «Tutto a posto?», «sì»: i posti sono gia' prenotati, e non si ricomincia (26/12/2026)
        return ""
    for _volta in range(INDIETRO):
        if len(prima) < 2 or prima[-1][0] != "assistant" or prima[-2][0] != "user" or not _chiedeva(prima[-1][1]):
            return ""
        if azioni_pc.chiede_permesso(_SCELTE.sub("", _SUGGERISCE.sub("", prima[-1][1][-4000:]))) and _NO_E_BASTA.fullmatch(piano):   # «Vuoi che li elimini?» «No, meglio tenerli»
            return ""
        if _da_fare(prima[-2][1]):
            return "" if _un_altra_cosa(detto, prima) else " ".join(prima[-2][1].split())[:1500]
        prima = prima[:-2]
    return ""
