"""Chi risponde a una domanda di Jack sta ancora chiedendo la stessa cosa (26/12/2026).

«Marco sabato non viene: toglilo dal foglio del campo» … «Quale Marco?» … «Marco Grassi, quello delle cinque.» E l'AI: «Ho rimosso Marco Grassi», senza aver toccato il foglio. Da sola quella
risposta non e' un ordine, e nessun controllo la guardava: qui si ritrova la richiesta che aspettava. Gira sul server.

«Segna che Conti ha pagato» … «Quale dei due?» … «Paolo, quello dell'interno 11.» (la sera): il computer non l'ha nemmeno guardato, e ha risposto «Vuoi che io selezioni Dicembre?». Da allora la richiesta di
prima vale per tutto: per guardare le finestre aperte prima di cominciare (ai_router), e per ogni controllo che chiede «che cosa vuole» (estranei.chiesto)."""
from __future__ import annotations

import re

from . import azioni_pc, estranei, lavoro_pc, tappe, testo_in_chat
from .quale_riga import liscio

_SCELTE = re.compile(r"```[a-z]{2,12}[^\S\n]{0,3}\n([^`]{1,3000})```")   # i pulsanti sotto la risposta: la prima riga e' la domanda
_LASCIA = re.compile(r"\blasci\w*\s{1,3}(?:stare|perdere|cos[iì]|tutto|com)|\bannulla\b|\bnon\s{1,3}(?:importa|farlo|farla|toccar\w*|serve|fa niente|se ne fa)\b|\bfa niente\b|\b(?:faccio|penso|guardo) io\b|\blo faccio\b|\bfermat[ie]\b|"
                     r"\bne(?:ssun\w{1,4}|anche un\w)\b|\bnon (?:lo )?so\b|\b(?:never mind|forget it|leave it|neither|none of|cancel|don't|do not|i'll do)\b|\b(?:lass es|laisse|dejalo|deja)\b")
_RIPENSA = re.compile(r"\blascia(?:l[oaie]|mel[oaie])\b|\bmeglio (?:di )?no\b|\bripensandoci\b|\bcambiato (?:idea|programma)\b|\bnon (?:ancora|adesso|ora)\b|\b(?:devo|dobbiamo|fammi|fammici) pensar\w*|\bci penso\b|\bme ne occupo\b|"
                      r"\bho (?:gia |appena )?[^\W\d_]{3,14}(?:to|ta|ti|te|so|sa|si|se) (?:tutto )?io\b|\b(?:ho|ha|abbiamo|hanno) (?:gia|appena) (?:fatto|pensato|risolto)\b|\A\W*(?:ho |gia )?(?:fatto|risolto)\b|\bnon (?:mi )?(?:ricordo|saprei)\b|\bte lo dico\b|"
                      r"\A\W*aspetta(?:\W*\Z| che\b|,? (?:devo|chiedo|controllo|un attimo)\b)|\bbuona(?:notte|serata)\b|\b(?:tutto a posto|a posto cosi|va bene cosi)\b")
_NO_E_BASTA = re.compile(r"\W*(?:no|nope|nein|non)\b(?!.*\b(?:solo|soltanto|tranne|ma|pero|invece|quell\w*|tieni|togli|metti|only|except|but|just|\d+)\b).*")
_SOLO_NO = re.compile(r"\W*(?:no|niente|nulla|nothing|nope|nein|non|basta|stop)(?:\W{1,3}(?:grazie|thanks|danke|merci|gracias))?\W*")
INDIETRO = 5   # quante domande di fila si risalgono


def _chiedeva(testo) -> bool:
    """Jack aveva chiuso con una domanda che gli serviva per andare avanti, anche coi pulsanti delle scelte sotto."""
    t = _SCELTE.sub(lambda m: next((r.strip() for r in m[1].splitlines() if r.strip()), ""), str(testo or "")[-4000:])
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


def _aspettava(stato: dict) -> str:
    detto = " ".join(estranei._richiesta(stato).split("\n\n[Nota automatica")[0].split())
    piano = liscio(detto)
    if not detto or len(detto) > 240 or detto.endswith("?") or _LASCIA.search(piano) or _RIPENSA.search(piano) or _SOLO_NO.fullmatch(piano):
        return ""
    prima = [(chi, t.split("\n\n[Nota automatica")[0]) for chi, t in stato.get("detti_prima") or [] if isinstance(t, str)]
    from . import gia_concluso   # solo qui: e' lui che chiama questo file
    if len(prima) > 1 and gia_concluso.a_posto(gia_concluso._chat(stato), detto, prima[-2][1], prima[-1][1]):   # «Tutto a posto?», «sì»: i posti sono gia' prenotati, e non si ricomincia (26/12/2026)
        return ""
    for _volta in range(INDIETRO):
        if len(prima) < 2 or prima[-1][0] != "assistant" or prima[-2][0] != "user" or not _chiedeva(prima[-1][1]):
            return ""
        if azioni_pc.chiede_permesso(_SCELTE.sub("", prima[-1][1][-4000:])) and _NO_E_BASTA.fullmatch(piano):   # «Vuoi che li elimini?» «No, meglio tenerli»
            return ""
        if _da_fare(prima[-2][1]):
            return "" if _un_altra_cosa(detto, prima) else " ".join(prima[-2][1].split())[:1500]
        prima = prima[:-2]
    return ""
