"""Jack rilegge da solo quello che ha appena risposto (23/12/2026).

Mentre l'utente legge, un'AI che pensa con calma rilegge la risposta: su 190 risposte dell'esame grande (scripts/qualita) ha trovato 30 dei 50 errori.
Ci mette mezzo minuto, troppo per far aspettare: per questo lavora dopo, quando la risposta e' gia' sullo schermo. Da sola una volta su cinque accusava
una risposta giusta: quindi quello che trova si verifica con una ricerca sul web e un secondo giudizio, e solo se e' confermato la risposta si corregge. In
cima resta scritto che cosa e' cambiato, perche' chi aveva gia' letto lo deve sapere.

- rilegge():  la risposta e' giusta? Se no, che cosa non va, quanto e' sicura, e che cosa cercare per saperlo;
- giudica():  chi ha ragione, con le pagine del web davanti, e se c'e' l'errore la stessa risposta senza.

Qui non c'e' niente dell'app: le AI e la ricerca arrivano da fuori (rilettura.py le attacca, le prove ne mettono di finte)."""
from __future__ import annotations

import asyncio
import re
import sys
from datetime import datetime
from typing import Awaitable, Callable, NamedTuple

ABBASTANZA_SICURA = 8      # su 10: sotto, chi rilegge ha solo un dubbio
CORTA = 40                 # caratteri: «Prego!» non si rilegge
LUNGA = 9000
AVVISO = "Ho ricontrollato e mi correggo:"

Chiama = Callable[[list[dict], bool], Awaitable[str]]     # (messaggi, pensandoci bene?) -> testo
Cerca = Callable[[str], Awaitable[str]]                   # parole da cercare -> passi delle pagine


class Errore(NamedTuple):
    sicura: int
    cosa: str
    cerca: str = ""   # le parole per il motore di ricerca, come le ha scritte l'AI: si puliscono prima di usarle (smista.pulisci)


class Corretta(NamedTuple):
    risposta: str     # tutta, senza l'errore
    cosa: str         # una frase per chi aveva gia' letto


_GIORNI = ("lunedi'", "martedi'", "mercoledi'", "giovedi'", "venerdi'", "sabato", "domenica")
_MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")


def _oggi(adesso: datetime) -> str:
    return f"{_GIORNI[adesso.weekday()]} {adesso.day} {_MESI[adesso.month - 1]} {adesso.year}"


_RILEGGE = """Controlli le risposte di Jack, un assistente per persone comuni in Italia. Oggi e' {oggi}. Ricevi la domanda e la risposta.
Pensa da solo alla risposta giusta (fatti, leggi e abitudini italiane, conti, sicurezza), poi confrontala con quella di Jack.
Cerca solo errori VERI che cambiano qualcosa per chi legge: un fatto falso, una regola ricordata male, un conto sbagliato, un consiglio che non
funziona o e' pericoloso, un «si'» che doveva essere un «no», una parte della domanda rimasta senza risposta, la cosa piu' importante non detta.
Non contano lo stile, la lunghezza, i dettagli che avresti aggiunto tu, le frasi che salutano, consolano o fanno coraggio. Quello che la persona racconta di se' e' vero
anche se ti sembra strano (un esame di domenica, un lavoro a Natale): non e' un errore averle creduto. In un testo che ha chiesto di scrivere o di sistemare, i
fatti, i nomi e le date che ha dato lei sono giusti cosi': l'errore c'e' solo se la risposta ne aggiunge o ne cambia.
Se non ce ne sono scrivi solo: OK
Se ce n'e' uno scrivi due righe:
ERRORE (sicuro N su 10): che cosa e' sbagliato, e qual e' la cosa giusta.
CERCA: da 4 a 9 parole da cercare sul web per sapere chi ha ragione: solo la regola o il fatto, con «{anno}» se puo' essere cambiato (mai nomi di persone,
indirizzi o cose private di chi chiede). Se il web non serve (un conto, una data, una parte dimenticata): CERCA: NIENTE"""
_GIUDICA = """Oggi e' {oggi}. A una persona in Italia e' stata data una risposta (A). Un revisore (B) dice che c'e' un errore. Decidi chi ha ragione SUL PUNTO CONTESTATO.
Non fidarti ne' di A ne' di B: rifai i conti, rileggi bene la domanda, e se ci sono i passi delle pagine web pesali (contano di piu' quelle ufficiali e recenti; una
pagina che parla d'altro non conta). Le parole, i nomi e le date che ha scritto la persona non sono errori, e quello che racconta di se' e dei suoi impegni e' vero
anche se sembra strano: se B lo mette in dubbio, ha ragione A.
Prima ragiona in due o tre righe. Poi scrivi una sola di queste:
DECISIONE: B    l'errore c'e' davvero, e chi segue la risposta farebbe o crederebbe una cosa sbagliata
DECISIONE: A    la risposta andava bene, o il revisore si sbaglia, o il consiglio resta giusto e cambia solo una spiegazione o un dettaglio
DECISIONE: NON SI SA

Solo se la decisione e' B, sotto scrivi anche la correzione, cambiando il meno possibile: i pezzi della risposta da togliere e che cosa mettere al loro posto. Tutto
quello che non indichi resta com'e'.
- Un pezzo da togliere va copiato dalla risposta lettera per lettera (anche gli asterischi), una frase o una riga intera alla volta: mai solo un numero o due parole,
  che nella risposta potrebbero esserci piu' volte.
- Cambia ogni punto in cui l'errore torna, e quello che ne dipende (una data, un totale, un «si'» in cima, un consiglio che non vale piu').
- Le frasi che accolgono, consolano o fanno coraggio restano. Quello che metti ha lo stesso tono, la stessa lingua e la stessa forma, non ripete la riga COSA e non
  parla di correzioni ne' di errori. Mai cose di cui non sei sicuro.
- Se un pezzo va solo tolto, dopo METTI non scrivere niente. Se e' sbagliata quasi tutta la risposta, scrivi TOGLI: TUTTO e poi la risposta intera nuova.
Proprio cosi':
COSA: una frase di al massimo 25 parole con la cosa giusta e non quella di prima, come la direbbe un amico: «la patente dopo i 50 anni si rinnova ogni 5 anni, non
ogni 10», «l'uovo sodo in frigo dura una settimana, non un mese». Senza «ho sbagliato», senza scuse, senza parlare della risposta.
TOGLI: <il pezzo sbagliato, copiato uguale>
METTI: <il pezzo giusto>
(e ancora TOGLI e METTI per ogni altro punto)"""


def _caso(chiesto: str, prima: str, risposta: str, davanti: str = "") -> str:
    from .ragionamento import con_i_messaggi_di_prima
    dati = (f"\n\nQUELLO CHE JACK AVEVA DAVANTI (cose che sa di chi scrive, note controllate, pagine web di oggi: valgono piu' dei tuoi ricordi):\n{davanti[:9000]}"
            if davanti.strip() else "")
    return con_i_messaggi_di_prima(chiesto[:4000], prima) + dati + f"\n\nRISPOSTA DI JACK:\n{risposta[:LUNGA]}"


_CERCA = re.compile(r"^[ \t*_]*CERCA\b[ \t*_]*:?(.*)$", re.M)
# «ERRORE (sicuro 9 su 10): …», ma anche «ERRORE (9 su 10): …» e «ERRORE 9/10: …»: una volta su due la parola «sicuro» manca, e il voto non si leggeva.
_ERRORE = re.compile(r"\bERRORE\b\W{0,4}(?:\(?\s*(?:sicur\w{1,5}\W{0,3}(?:al\s{1,3})?)?(\d{1,2})\s*(?:/|su)\s*10\s*(?=[):.,;*\-–])\)?)?[\s*:.,;\-–]*(.+)", re.S | re.I)


def leggi_verdetto(testo: str) -> Errore | None:
    """«ERRORE (sicuro 9 su 10): …» e «CERCA: …» -> (9, «…», «…»). None se va bene o se non si capisce."""
    testo = testo or ""
    cerca = _CERCA.search(testo)
    m = _ERRORE.search(testo[:cerca.start()] if cerca else testo)
    if not m or re.match(r"^\W*OK\b", testo):
        return None
    cosa, parole = " ".join(m[2].split()), " ".join(cerca[1].split()).strip("«»\"'* .") if cerca else ""
    return Errore(min(10, int(m[1])) if m[1] else 7, cosa[:900], "" if "NIENTE" in parole else parole[:160]) if len(cosa) >= 15 else None


async def rilegge(chiesto: str, prima: str, risposta: str, davanti: str, chiama: Chiama, adesso: datetime) -> Errore | None:
    detto = await chiama([{"role": "system", "content": _RILEGGE.format(oggi=_oggi(adesso), anno=adesso.year)},
                          {"role": "user", "content": _caso(chiesto, prima, risposta, davanti)}], True)
    return leggi_verdetto(detto)


_PEZZO = re.compile(r"^[ \t]*(?:\*\*)?TOGLI(?:\*\*)?[ \t]*:(?:\*\*)?(.*?)^[ \t]*(?:\*\*)?METTI(?:\*\*)?[ \t]*:(?:\*\*)?(.*?)(?=^[ \t]*(?:\*\*)?TOGLI(?:\*\*)?[ \t]*:|\Z)", re.S | re.M)
_VIRGOLETTE = (("«", "»"), ("“", "”"), ('"', '"'), ("<", ">"))


def _senza_virgolette(pezzo: str) -> str:
    """Il pezzo com'e', senza le virgolette che chi corregge gli ha messo intorno."""
    pezzo = pezzo.strip()
    for apre, chiude in _VIRGOLETTE:
        if len(pezzo) > 2 and pezzo[0] == apre and pezzo[-1] == chiude and apre not in pezzo[1:-1] and chiude not in pezzo[1:-1]:
            return pezzo[1:-1].strip()
    return pezzo


def _dove(risposta: str, togli: str) -> tuple[int, int, bool] | None:
    """Dove sta quel pezzo, e se e' copiato tale e quale. None se non c'e', o se c'e' piu' volte: quale fosse quella sbagliata non si sa. Le parole e i numeri
    contano interi: «5 anni» non e' dentro «15 anni», ne' dentro «1,5 anni»."""
    prima = r"(?<!\w)(?<!\d[.,])" if togli[0].isalnum() else ""
    dopo = r"(?!\w)(?![.,]\d)" if togli[-1].isalnum() else ""
    trovati = [(*m.span(), True) for m in re.finditer(prima + re.escape(togli) + dopo, risposta)]
    if not trovati:   # chi copia dimentica gli asterischi, una virgoletta, un a capo: contano le parole, tutte e in fila
        parole, sue = re.findall(r"\w+", togli), list(re.finditer(r"\w+", risposta))
        n = len(parole)
        if n >= 2:
            trovati = [(sue[i].start(), sue[i + n - 1].end(), False) for i in range(len(sue) - n + 1) if sue[i][0] == parole[0] and all(sue[i + j][0] == parole[j] for j in range(n))
                       and all(sue[i + j + 1].start() - sue[i + j].end() <= 16 for j in range(n - 1))]
    return trovati[0] if len(trovati) == 1 else None


def _al_posto(risposta: str, togli: str, metti: str) -> str | None:
    """La risposta con «metti» dove c'era «togli». None se non si sa dove."""
    if (trovato := _dove(risposta, togli)) is None:
        return None
    qui, fine, uguale = trovato
    if not uguale:  # I segni attorno restano quelli della risposta: quelli uguali del pezzo nuovo sarebbero doppi.
        if risposta[:qui].endswith("**"):
            metti = metti.removeprefix("**")
        dopo = re.match(r"[^\w\s]*", risposta[fine:])[0]
        metti = metti.rstrip(dopo) if dopo else metti
    if len(re.findall(r"(?m)^[ \t]*```", risposta[:qui])) % 2:   # dentro un pezzo di codice gli asterischi non sono grassetti
        return risposta[:qui] + metti + risposta[fine:]
    inizio = risposta.rfind("\n", 0, qui) + 1
    a_capo = risposta.find("\n", fine)
    a_capo = len(risposta) if a_capo < 0 else a_capo
    prima, dopo = risposta[inizio:qui], risposta[fine:a_capo]
    if not metti.strip() and re.fullmatch(r"[ \t]*(?:[-*]|\d+[.)])?\W*", prima + dopo):   # la voce di un elenco tolta per intero: via anche il suo trattino
        return risposta[:inizio] + risposta[a_capo + 1:]
    riga = re.sub(r"\*{4,}", "**", prima + metti + dopo)
    if riga.count("**") % 2:  # un grassetto rimasto aperto: via quello attaccato al pezzo cambiato, o l'ultimo della riga
        riga = (prima[:-2] + metti + dopo if prima.endswith("**") else prima + metti + dopo[2:] if dopo.startswith("**") else "".join(riga.rsplit("**", 1)))
    return risposta[:inizio] + riga + risposta[a_capo:]


# «Tutto il resto della risposta resta com'è.»: chi corregge lo dice a noi, e finiva in mezzo alla risposta (24/12/2026).
_IL_RESTO = re.compile(r"(?im)^\W*(?:(?:tutto )?il resto|le altre (?:parti|righe)|nient['’ ]?altro)\b[^\n]{0,40}\b(?:rest\w+|riman\w+|va bene|vanno bene|cambi\w+|uguale|invariat\w+)\b[^\n]{0,40}(?:\n|\Z)")


def applica(risposta: str, detto: str) -> str | None:
    """La risposta con i pezzi cambiati. None se uno non si trova: una correzione a meta' e' peggio dell'errore."""
    pezzi = [(_senza_virgolette(a), _senza_virgolette(b if _IL_RESTO.search(risposta) else _IL_RESTO.sub("", b))) for a, b in _PEZZO.findall(detto or "")]
    if not pezzi or len(pezzi) > 12:
        return None
    for togli, metti in pezzi:
        if re.fullmatch(r"\W*TUTTO\W*", togli):
            risposta = metti
            continue
        nuova = _al_posto(risposta, togli, metti) if togli else None
        if nuova is None and not (metti and metti in risposta):   # c'e' gia': cambiato col pezzo di prima
            return None
        risposta = nuova or risposta
    return "".join(p if n % 2 else re.sub(r"\n{3,}", "\n\n", p) for n, p in enumerate(re.split(r"(?ms)(^[ \t]*```.*?^[ \t]*```[^\n]*$)", risposta))).strip()


# Dopo «mi correggo:» si continua in minuscolo, ma non se la frase comincia con un nome.
_MINUSCOLE = re.compile(r"(?:[Ii]l|[Ll][aoe]|[Ll]['’]|[Ii]|[Gg]li|[Uu]n[ao]?|[Uu]n['’]|[Pp]er|[Ii]n|[Aa]l?|[Cc]on|[Dd]al?|[Dd]i|[Ss]e|[Ss]i|[Nn]on|[Oo]gni|[Dd]opo|[Pp]rima|[Cc]hi|[Qq]uando|[Ss]erv(?:e|ono)|[Bb]isogna)(?=\W|(?<=['’])\w)")


def leggi_correzione(risposta: str, detto: str) -> Corretta | None:
    """Dal giudizio: la risposta corretta se l'errore e' confermato. Nel dubbio None, e la risposta resta com'e'."""
    decisioni = re.findall(r"DECISIONE\W{0,4}(A|B|NON SI SA)\b", detto or "")
    m = re.search(r"^[ \t*_#-]*COSA\b[ \t*_]*:?[ \t*_]*(.+)$", detto or "", re.M)
    if not decisioni or decisioni[-1] != "B" or not m:
        return None
    nuova, cosa = applica(risposta, detto[m.end():]), " ".join(m[1].split()).strip("*«» ")
    if cosa.count("«") != cosa.count("»"):   # le virgolette dell'esempio, aperte prima o chiuse dopo il punto
        cosa = cosa.replace("«", "").replace("»", "")
    # Una correzione che taglia mezza risposta, o che la lascia uguale, non e' una correzione.
    if not nuova or not 12 <= len(cosa) <= 320 or len(nuova) < min(len(risposta) * 0.4, 400) or " ".join(nuova.split()) == " ".join(risposta.split()):
        return None
    return Corretta(nuova, cosa[:1].lower() + cosa[1:] if _MINUSCOLE.match(cosa) else cosa)


def con_l_avviso(nuova: Corretta) -> str:
    """Il messaggio come resta nella chat: prima che cosa e' cambiato, poi la risposta senza l'errore."""
    return f"> **{AVVISO}** {nuova.cosa}\n\n{nuova.risposta}"


async def giudica(chiesto: str, prima: str, risposta: str, errore: Errore, davanti: str, chiama: Chiama, cerca: Cerca | None, adesso: datetime) -> Corretta | None:
    pagine = await cerca(errore.cerca) if cerca is not None and errore.cerca else ""
    caso = _caso(chiesto, prima, risposta, davanti).replace("RISPOSTA DI JACK:", "RISPOSTA (A):")
    detto = await chiama([{"role": "system", "content": _GIUDICA.format(oggi=_oggi(adesso))},
                          {"role": "user", "content": f"{caso}\n\nIL REVISORE (B) DICE: {errore.cosa}" + (f"\n\nPASSI DI PAGINE WEB TROVATE ADESSO:\n{pagine[:9000]}" if pagine else "")}], True)
    return leggi_correzione(risposta, detto)


# I pulsanti in fondo (formato.py, passo_dopo.py): non si rileggono e restano dove sono.
_PULSANTI = re.compile(r"\n{0,4}(?:```(?:scelt[ae]|opzioni|suggeriment\w*+|seguito)[^\n]*+\n(?:(?!```).)*+```\s*+)++\Z", re.S)


async def ricontrolla(chiesto: str, prima: str, risposta: str, davanti: str, chiama: Chiama, cerca: Cerca | None, adesso: datetime) -> Corretta | None:
    """Tutto il giro. None: la risposta va bene cosi' (o non si e' potuto controllare, e allora resta com'e')."""
    fondo = _PULSANTI.search(risposta)
    risposta, pulsanti = (risposta[:fondo.start()], risposta[fondo.start():]) if fondo else (risposta, "")
    if not CORTA <= len(risposta) <= LUNGA:
        return None
    try:
        errore = await rilegge(chiesto, prima, risposta, davanti, chiama, adesso)
        if errore is None or errore.sicura < ABBASTANZA_SICURA:
            return None
        nuova = await giudica(chiesto, prima, risposta, errore, davanti, chiama, cerca, adesso)
        return nuova and nuova._replace(risposta=nuova.risposta + pulsanti)
    except asyncio.CancelledError:
        raise
    except Exception as exc:  # noqa: BLE001 - un controllo in piu' non deve mai rovinare niente
        print(f"[ricontrollo] saltato: {type(exc).__name__}", file=sys.stderr)
        return None
