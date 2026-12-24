"""«Cosa c'e' di nuovo in Jack?»: le novita' vere, accanto alla domanda (24/12/2026).

Le novita' delle istruzioni sono decine di paragrafi: non ci stanno, e alla domanda non ne arrivava nessuna, a nessuna AI. Il giro guidato dell'app
(static/novita.js) ha gia' le parole giuste, dalla piu' recente, ed e' sempre aggiornato: ogni cosa nuova che si vede ci entra per regola."""
import re
from functools import lru_cache
from pathlib import Path

from . import campi, istruzioni, parla_di_jack

_GIRO = Path(__file__).resolve().parent.parent / "static" / "novita.js"
_PASSO = re.compile(r'\{ id: "([^"]+)"((?:(?!\{ id: ").)*?)titolo: "((?:[^"\\]|\\.)*)",\s*testo: "((?:[^"\\]|\\.)*)"', re.S)
# Per chi gestisce Jack, o per chi ha gia' una cosa che gli altri non vedono: a chi chiede le novita' non si raccontano.
_NON_PER_TUTTI = re.compile(r"amministratore|gestione", re.I)

# Quando: «novita' di questa settimana», «cos'e' cambiato dall'ultima volta». Non dice di che cosa si parla, e si salta.
_TEMPO = (r"(?:(?:di |in |da |con |con l' ?|d[ae]l(?:la)? |d[ae]ll' ?|nel(?:la)? |nell' ?|nelle |negli |per |a |all' ?)?(?:oggi|ieri|adesso|ora|stamattina|stavolta|ultimamente|recentemente|recent\w|ultim\w+ \w+|quest\w (?:settimana|mese|giorni|volta|periodo)|"
          r"questi giorni|settimana|mese|quando \w+(?: \w+){0,6}|un (?:po'?|mese|anno)|una settimana|(?:due|tre|qualche|\d+) \w+|natale|dicembre|gennaio|febbraio)|in giro|di (?:bello|interessante|utile))")
_LUI = (r"(?:(?:in|su|di|a|per|da|con|dentro|x|nel|sul|del|al)?(?: ?(?:quest'?a?|la tua|la vostra|la|nella|(?:nel|sul|del|al)?l'?))? ?(?:jack(?! (?:russel|nicholson|sparrow|white|black|london|daniel))|app(?:licazione)?(?= ?(?:$|[?!.,;:]|e |jack|tua|vostra|rispetto|ultim)))|"
        r"(?:da|in|con|su di|di|a) (?:te|voi)\b|(?:tu[aoe]|tuoi|vostr[aoei])\b|che (?:sai|puoi|riesci a|sapete) fare\b|qui(?: dentro)?\b|(?:nel|del|sul) (?:tuo|vostro) \w+|(?:nella|della|sulla) (?:tua|vostra) \w+)")
_NUOVE = (r"(?:nov(?:ita|ta|tia|iat|itta)|(?:funz\w+|cos[ae]|roba|chicc\w+|opzion[ei]|strument[oi]|trucc\w+|capacita|abilita) (?:nuov\w|in piu|aggiunt\w|appena \w+|(?:sono |hanno |avete |hai )?(?:arrivat|uscit|introdott|spuntat|mess|aggiunt)\w)|(?:nuov\w|ultim\w|recent\w) (?:funzion[ei]|cos[ae]|opzion[ei]|strument[oi]|trucch\w+|capacita|aggiunt[ae]|"
          r"version[ei]|aggiornament[oi]|rilasc\w+|modific\w+|introduzion[ei]|miglior\w+|implementazion[ei]|arrivi)|"
          r"(?:qualcosa|niente|nulla|cosa|che|qualche cosa) (?:(?:c'?e(?: stato)?|hai|avete|ci sono|sai fare|puoi fare|sapete fare|offri|porti|porta|mi (?:dici|racconti)|si (?:dice|racconta)|hanno (?:messo|aggiunto|fatto)|avete (?:messo|aggiunto|fatto|combinato)) )?"
          r"(?:\w+ )?di nuovo|aggiornament[oi])")
_CAMBIATE = r"(?:cosa|cos'?(?=h?[ae])|che|che cosa|quali cose|quanto) ?(?:\w+ ){0,2}?(?:cambia(?:to|no|ti)?|aggiunto|aggiunta|migliorat\w|inventat\w|introdott\w|sistemat\w|combinat\w|imparat\w)"
_CHIEDE = re.compile(rf"\b(?:{_NUOVE}|{_CAMBIATE})\b")
# Lo chiede a lui, o a chi lo fa, senza dire «Jack»: «sei cambiato in qualcosa?», «cosa vi siete inventati?», «cosa sai fare in piu'?».
_A_LUI = re.compile(
    r"\bsei (?:\w+ ){0,2}?(?:cambiat|aggiornat|divers|migliorat|rinnovat|evolut|potenziat)\w\b|\bti (?:sei|hanno) (?:\w+ )?(?:cambiat|aggiornat|migliorat|rinnovat|potenziat|insegnat|aggiunt|mess)\w\b|"
    r"\b(?:sai|puoi|riesci a|sapresti) fare (?:\w+ ){0,3}?(?:in piu|di piu|di nuovo|adesso|ora)\b|\b(?:adesso|ora|oggi) (?:\w+ ){0,3}?(?:sai|puoi|riesci a) fare\b(?=.*\bprima\b)|"
    r"\bhai (?:fatto progressi|imparato\b|(?:\w+ )?(?:qualcosa|cose|funzioni) (?:di )?nuov\w)|\bfai (?:\w+ ){0,2}?(?:cose|qualcosa) (?:di )?nuov\w|\b(?:cosa|che|che cosa) (?:vi siete|avete) (?:\w+ )?(?:inventat|mess|aggiunt|introdott|cambiat|combinat|migliorat)\w\b|"
    r"\baggiornami\b.{0,15}\b(?:su di te|sulle tue|sulle vostre)\b|\b(?:tue|vostre) (?:ultime |nuove |altre )*(?:funzioni (?:nuove|in piu)|novita)\b|\b(?:tu[aeo]|tuoi|vostr[aeoi]) (?:ultim|nuov|recent)\w (?:version|funz|cos|aggiornament|capacit|trucc|aggiunt|modific)\w*|\bavete (?:messo|aggiunto|introdotto|cambiato|migliorato) (?:anche |pure )?(?:qualcosa|altro|(?:qualche|altre|altri|delle|dei|una|nuove|nuovi) (?:\w+ )?(?:funz|cos|novit|trucc|strument|opzion)\w*)\b|\bvi siete dati da fare\b")
# «Cosa hanno aggiunto stavolta?»: chi, non lo dice.
_LORO = re.compile(r"\b(?:cosa|che|che cosa) hanno (?:\w+ )?(?:inventat|mess|aggiunt|introdott|cambiat|combinat|migliorat)\w\b|\bhanno (?:messo|aggiunto|introdotto) (?:qualcosa|altro)\b")
# Parole piu' larghe, che contano solo se si parla di Jack: «cosa mi sono perso?», «che ha di diverso rispetto a un mese fa».
_CAMBIO = re.compile(r"\b(?:nov(?:ita|ta)|divers[oaie]|cambiat[oaie]|cambiament\w|aggiornat[oaie]|miglior(?:at[oaie]|ament\w)|modific(?:a|he)|introduzion\w|introdott\w|evolut\w|evoluzion\w|progress\w|rinnovat\w|potenziat\w|(?:cosa|che) (?:mi (?:sono|son)|ho) pers[oa]|"
                     r"(?:messo|aggiunto|fatto|inventato|introdotto|imparato) (?:qualcosa|altro|di recente|di nuovo|ultimamente|cose)|in piu|prima (?:no|non)|aggiornami|di fresco)\b")
# Il guasto dopo un aggiornamento, quello che ha cambiato lui, come si cambia una cosa: non chiede che cosa c'e' di nuovo.
_NON_LO_CHIEDE = re.compile(
    r"\b(?:mio|mia|miei|mie|nostr\w) (?:\w+ ){1,3}?(?:e|si e|sono|si sono) (?:\w+ )?(?:cambiat|aggiornat|migliorat)\w|"
    r"\b(?:da )?dopo (?:l'|un |il |gli |quest\w |che )\b|\b(?!ho (?:\w+ )?aggiornato (?:l'app|jack|tutto).*\b(?:cosa|che|quali|novita)\b)(?:ho|abbiamo|avevo|devo|dovrei|voglio|vorrei|posso|potrei|per|da quando (?:ho|si e)|come) (?:\w+ )?(?:cambia|aggiorna|modifica|migliora)\w*|"
    r"\b(?:cambiat|aggiornat|migliorat|modificat|aggiunt|mess)[oaie] (?:il|lo|la|i|gli|le|un|una|uno|mio|mia|miei|mie|quel\w*|quest\w)\b|\b(?:mi|ci) (?:hanno|ha) (?:cambiat|aggiornat|modificat)|"
    r"\bnon (?:mi |si |ti )?(?:funziona|va|parte|apre|sente|risponde|vedo|trovo|riesco|collega|entra|carica|legge)|\bsi (?:chiude|blocca|impalla|pianta|scollega)|\berrore\b|\bferma(?:re|rlo)?\b|\bdisattiv")
_ALTRO = re.compile(r"^ (?!di (?:nuovo|bello|piu|diverso|utile|interessante)\b|in (?:qualcosa|meglio|peggio|cosa|che|piu)\b|a far\w*\b|da (?:far\w*|mostrar\w+|provare|raccontar\w+|dir\w+|vedere|usare|sapere)\b)"
                    r"(?:(?:su|di|da|a|in|(?:su|de|da|a|ne)(?:l|ll[oae]|i|gli)|per|con|riguardo|circa|tra|fra)\b|(?:sull|dell|dall|all|nell)')")
_DI_LUI = re.compile(rf"^[ ,]*{_LUI}")
# «Novita'?», «ciao, che c'e' di nuovo?»: tutta la domanda e' qui, senza dire di che cosa.
_E_BASTA = re.compile(rf"^(?:\W|\b(?:ciao|ehi|ehila|hey|salve|buon ?giorno|buona ?sera|allora|senti|scusa|ok|bene|ci (?:sono|son)|c'? ?e|ce|hai|avete|quali (?:sono)?|dovrei|devo|che|cosa|qualche|delle|le|la|altre|tutte|tante|mi (?:dici|racconti|elenchi|spieghi|fai vedere)|dimmi|"
                      rf"raccontami|sentiamo|vediamo|si dice|si racconta|bolle in pentola|da (?:raccontar|dir|far|mostrar)\w*|vorrei|volevo|mi piacerebbe|conoscere|sapere|vedere|dirmi|raccontarmi|jack|per favore|grazie|dai|please|e|o|ma|tu|voi|sai|ultim\w|recent\w|piu|con|nel|nell|l|fresc\w+|bell[aeio]|buon[aeio]|gross[aeio]|interessant\w|important\w|particolar\w|{_TEMPO})\b)*$")
_TESTA_DI_TEMPO = re.compile(rf"^(?: ?,? ?(?:{_TEMPO}|ci (?:sono|son)|c'?e|abbiamo|da (?:raccontar|mostrar|dir|far)\w*)\b)+")
# «L'app della banca», «l'app di WhatsApp»: non e' la sua.
_L_APP = re.compile(r"\b(?:quest(?:'|a) ?|'?sta? |(?:nel|al|del|dal|sul)?l' ?)app(?:licazione)?\b(?! (?:d[ie]l?|dell[ao]|dei|degli|delle|per)\b(?! jack)|(?: \w+)? dell')")


def _dopo(piatto: str, fine: int) -> str:
    """Quello che segue le parole trovate, senza i giorni: li' si dice di che cosa parla la domanda."""
    return _TESTA_DI_TEMPO.sub("", piatto[fine:])


def chiede(messaggio, storia=()) -> str:
    """"jack" se chiede le novita' di Jack; "forse" se chiede «novita'?» e basta, come primo messaggio; "magari" se parla di lui e di qualcosa che cambia; "" se no."""
    if not isinstance(messaggio, str) or not 3 <= len(messaggio) <= 300:
        return ""
    piatto = campi._piatto(messaggio)
    if not storia and re.fullmatch(r"\W*(?:(?:che|buone|quali) )?nuove\W*", piatto):
        return "forse"
    trovate = list(_CHIEDE.finditer(piatto))
    a_lui, loro = _A_LUI.search(piatto), _LORO.search(piatto)
    if not (trovate or a_lui or loro or _CAMBIO.search(piatto)) or _NON_LO_CHIEDE.search(piatto):
        return ""
    seguiti = [_dopo(piatto, m.end()) for m in trovate]
    if trovate and (any(_DI_LUI.match(s) for s in seguiti) or parla_di_jack.di_lui(messaggio)):
        return "jack"
    if any(_ALTRO.match(s) for s in seguiti):
        return ""
    if trovate and not (storia or a_lui) and _E_BASTA.match(_CHIEDE.sub(" ", piatto)):
        return "forse" if any(re.match(r"nov|.*di nuovo$", m.group(0)) for m in trovate) else "jack"   # «ci sono funzioni nuove?» non sono le notizie del giorno
    di_lui = _L_APP.search(piatto) or re.search(r"\bjack\b", piatto) and parla_di_jack.senza_chiamarlo(messaggio) == messaggio   # «Jack, ...» lo chiama e basta
    m = a_lui or loro or (trovate[0] if trovate else _CAMBIO.search(piatto)) if a_lui or loro or di_lui else None
    if not m or _ALTRO.match(_dopo(piatto, m.end())) and not _DI_LUI.match(_dopo(piatto, m.end())):
        return ""
    return "jack" if a_lui and not storia else "magari"   # a meta' di un discorso «sei cambiato» puo' averlo detto un altro


# Dentro istruzioni._RE_DOMANDA_SU_JACK: le parole che da sole non dicono di che cosa si parla.
_PAROLE_DI_NOVITA = re.compile(r"(?i)novit|di nuovo|ultim|cosa c")
# Quello che puo' stare intorno alla domanda senza chiedere altro: «ciao Jack, che c'e' di nuovo nella tua app?».
_INTORNO = re.compile(rf"{_LUI}|\b(?:tu[aoe]|vostr[aoei]|quest[aoei]|ultim[aoei]|sei|ti|nell?|dell?|all?|sull?|in|su|di|a|con|per)\b")


def di_jack(messaggio) -> bool:
    """«Cosa sai fare?», «che novita' ci sono?»: chiede di Jack. «Ci sono novita' sul bonus mobili?» no: si portava dietro tutto quello che Jack sa di se'."""
    trovate = [m.group(0) for m in istruzioni._RE_DOMANDA_SU_JACK.finditer(messaggio)] if isinstance(messaggio, str) else []
    return any(not _PAROLE_DI_NOVITA.match(t) for t in trovate) or bool(trovate and chiede(messaggio))


def e_basta(messaggio) -> bool:
    """Chiede le novita' e nient'altro: la guida di Jack (piani, impostazioni, sicurezza) non serve."""
    return bool(chiede(messaggio) and _E_BASTA.match(_INTORNO.sub(" ", _A_LUI.sub(" ", _CHIEDE.sub(" ", campi._piatto(messaggio))))))


@lru_cache(maxsize=1)
def _giro() -> tuple[tuple[str, str, bool], ...]:
    """(titolo, testo, solo in italiano) di ogni novita' del giro guidato, dalla piu' recente."""
    try:
        testo = _GIRO.read_text(encoding="utf-8")
    except OSError:
        return ()
    pulita = lambda s: re.sub(r'\\(["\'\\])', r"\1", s).strip()  # noqa: E731
    return tuple((pulita(titolo), pulita(detto), "inItaliano" in mezzo or 'LINGUA_APP || "it") === "it"' in mezzo)
                 for nome, mezzo, titolo, detto in _PASSO.findall(testo) if not _NON_PER_TUTTI.search(nome + titolo + mezzo))


def ultime(quante: int = 8, italiano: bool = True) -> list[tuple[str, str]]:
    return [(titolo, detto) for titolo, detto, solo_italiano in _giro() if italiano or not solo_italiano][:quante]


def accanto(come: str, italiano: bool = True, vocale: bool = False) -> str:
    """La nota da mettere accanto alla domanda. come: quello che dice chiede()."""
    novita = ultime(4 if vocale else 8, italiano) if come else []
    if not novita:
        return ""
    return ("\n\n[Nota dell'app, non dell'utente: le novita' di Jack, dalla piu' recente. Sono tutte vere e gia' disponibili:\n"
            + "\n".join(f"- {titolo}: {detto}" for titolo, detto in novita)
            + ("\nServono solo se chiede che cosa c'e' di nuovo o di diverso in Jack: se no non parlarne." if come == "magari" else "")
            + ("\nDigliene due o tre, a parole tue, in frasi brevi." if vocale else "\nUna frase per cominciare, poi quattro o cinque in un elenco, una riga ciascuna, con parole semplici.")
            + " Jack sei tu, e parli in prima persona: «Adesso mi ricontrollo da solo», non «Jack si ricontrolla da solo». Quelle che lavorano sul PC ci sono dal piano Plus, con Jack acceso sul PC: se ne racconti una, dillo."
            + " Non aggiungerne altre, non dire date e non cercare sul web."
            + ("" if vocale or come == "magari" else " Alla fine digli che le ultime si rivedono sullo schermo da Impostazioni › Assistenza › Le ultime novità.")
            + (" Forse voleva le notizie del giorno: l'ultima riga gli chiede se cercava quelle, senza pulsanti." if come == "forse" else "") + "]")
