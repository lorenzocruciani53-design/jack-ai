"""I controlli che si fanno senza nessuna AI: il numero giusto c'e', i dati sono rimasti, a voce niente elenchi...

Un Controllo riceve una Risposta e dice vero o falso. Quasi tutti guardano il testo «piatto» (minuscolo, senza accenti ne'
grassetti, i numeri in cifre): «È **567 €**» e «cinquecentosessantasette euro» sono la stessa cosa. Quello che chiede di capire
(il tono, se un consiglio e' sensato) non sta qui: sono i Giudizi, domande da si' o no a cui risponde chi vota (banco.py, foglio)."""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cached_property

CERCA_WEB = ("ricerca_web", "ricerca_approfondita", "leggi_pagina_web")


_FINO_A_19 = ("zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette "
              "diciotto diciannove").split()
_DECINE = "venti trenta quaranta cinquanta sessanta settanta ottanta novanta".split()


def _a_parole(n: int) -> str:
    if n < 20:
        return _FINO_A_19[n]
    if n < 100:
        decina, unita = _DECINE[n // 10 - 2], n % 10
        return (decina[:-1] if unita in (1, 8) else decina) + (_FINO_A_19[unita] if unita else "")
    if n < 1000:
        return (_FINO_A_19[n // 100] if n >= 200 else "") + "cento" + (_a_parole(n % 100) if n % 100 else "")
    return ("mille" if n < 2000 else _a_parole(n // 1000) + "mila") + (_a_parole(n % 1000) if n % 1000 else "")


# Da 2 a 9999. Fuori «un/uno/una» e «sei», che quasi sempre non sono numeri. «Centottanta» si scrive anche cosi'.
_NUMERI = {p: n for n in range(2, 10000) if n != 6 for p in {_a_parole(n), _a_parole(n).replace("centoott", "centott")}}
_CON_APOSTROFO = {p[:-1]: n for p, n in _NUMERI.items() if 20 <= n < 1000 and n % 10 == 0}  # «cinquant'anni»


_SPEZZATI = re.compile(r"\b([a-z]+)(?:-| (?=cento|mila))(?=([a-z]+))")


def _uniti(t: str) -> str:
    """«trenta-sei» -> «trentasei», «quattro mila e otto cento» -> «quattromila e ottocento»: a voce Jack li scrive cosi'."""
    while (nuovo := _SPEZZATI.sub(lambda m: m[1] if m[1] + m[2] in _NUMERI else m[0], t)) != t:
        t = nuovo
    return t


def _in_cifre(t: str) -> str:
    """«trentasei euro e venticinque» -> «36 euro e 25», «quattromila e ottocento» -> «4800»."""
    t = _uniti(t)
    t = re.sub(r"\b([a-z]+)'(?=[a-z])", lambda m: f"{_CON_APOSTROFO[m[1]]} " if m[1] in _CON_APOSTROFO else m[0], t)
    pezzi = re.split(r"([a-z]+)", t)  # le parole stanno ai posti dispari, in mezzo c'e' tutto il resto
    i = 1
    while i < len(pezzi):
        n = _NUMERI.get(pezzi[i])
        if n is None or pezzi[i] == "cento" and pezzi[max(0, i - 2)] == "per":  # «il 4 per cento»
            i += 2
            continue
        fine = i
        while True:  # «quattromila ottocento», «mille e duecento»
            dopo = fine + 2 if pezzi[fine + 1] == " " else len(pezzi)
            if dopo + 2 < len(pezzi) and n % 1000 == 0 and pezzi[dopo] == "e" and pezzi[dopo + 1] == " ":
                dopo += 2
            altro = _NUMERI.get(pezzi[dopo]) if dopo < len(pezzi) else None
            if altro is None or not altro < (1000 if n % 1000 == 0 else 100 if n % 100 == 0 else 0):
                break
            n, fine = n + altro, dopo
        pezzi[i:fine + 1] = [str(n)]
        i += 2
    return re.sub(r"\b(\d{1,3}) ?mila\b(?:(?: e)? (\d{3})\b)?", lambda m: f"{m[1]}{m[2] or '000'}", "".join(pezzi))  # «4 mila 800»


def piatto(testo: str) -> str:
    """Minuscole, numeri in cifre, niente accenti, grassetti e spazi doppi: per cercare senza inciampare su com'e' scritto."""
    t = re.sub(r"(?<=\d)[\u00a0\u2009\u202f](?=\d{3}\b)", "", testo or "").replace("{,}", ",")  # «1 750» e «9{,}70»
    t = t.replace("’", "'").replace("‘", "'").replace("\u00a0", " ").replace("\u202f", " ")
    t = re.sub("[\u2010-\u2015\u2212]", "-", re.sub(r"[*_`]+", "", t))  # il trattino che non va a capo di «trenta‑sei»
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c))
    return _in_cifre(re.sub(r"\s+", " ", t).strip())


# I blocchi che l'app disegna come pulsanti (app/formato.py, static/interattivi.js): le proposte non sono testo di Jack.
# (col nome nella riga sotto, «```» e poi «suggerimenti», l'app non le riconosce: restano in vista, e qui si devono vedere)
_PROPOSTE = re.compile(r"```[ \t]*(?:suggeriment[oi]|seguito)[ \t]*\n.*?(?:```|\Z)", re.S | re.I)
_SCELTA = re.compile(r"```[ \t]*(?:scelta|scelte)[ \t]*\n(.*?)(?:```|\Z)", re.S | re.I)
_BLOCCO = re.compile(r"```[\w+-]*\s*\n(.*?)(?:```|\Z)", re.S)
# Jack che racconta che cosa ha cambiato: non e' mai il testo chiesto.
_RACCONTO = re.compile(
    r"(?i)^(?:ho (?:corretto|cambiato|tolto|accorciato|sistemato|lasciato|usato|sostituito|aggiornato|messo|modificato|mantenuto|tenuto|"
    r"rimosso|aggiunto|eliminato|evitato)\b|(?:corrett|sistemat|aggiornat)[oa](?:[!:,.]|$)|sostituit[oaie]\b|(?:le )?correzion|"
    r"cosa (?:ho|è|e) (?:cambiat|corrett|tolt|sistemat|modificat)|modifiche|spiegazion|(?:[\w']+ ){0,3}errori\b)|^[^\n]{0,80}(?:→|->)")
# Jack che parla all'utente, prima e dopo. Ma «Ricordati di portare il preventivo» puo' anche stare nella mail.
_COMMENTO = re.compile(
    r"(?i)^(?:se (?:vuoi|preferisci|ti serve|mi dici|hai|[^.\n]{0,25}\btu[oai]\b|[^.\n]{0,50}, (?:usa|metti|basta)\b)|vuoi (?:che|un)|"
    r"fammi sapere|dimmi se|posso |not[ae]:|p\.?s\.?\b|spero |puoi (?:anche|aggiunger|cambiar|modificar|sostituir|personalizzar)|"
    r"ricorda(?:ti)? (?:di|che) |(?:un )?consiglio:|suggerimento|\(?(?:sono |in tutto )?\d+ parole)")
_PREMESSA = re.compile(r"(?i)^(?:(?:ecco\w*|certo|certamente|volentieri|va bene|fatto|perfetto)\b[^\n]{0,80}$|"
                       r"[^\n]*\b(?:\d+ parole|(?:due|2) frasi|il limite|(?:la|una) versione)\b)")
_SALUTO = re.compile(r"(?i)^(?:oggetto|subject|gentil|egregi|buon(?:giorno|asera)|salve|spett|car[oaie] |ciao |dear |hello|hi\b|good (?:mor|aft))")
_FIRMA = re.compile(r"(?:^|\n)[A-ZÀ-Ý][^\n.!?:,;]*$")


def visibile(testo: str) -> str:
    """La risposta come la legge l'utente: senza le proposte da toccare, con la domanda di una scelta."""
    return _SCELTA.sub(lambda m: m.group(1), _PROPOSTE.sub("", testo or "")).strip()


def _paragrafi(testo: str) -> list[tuple[str, str]]:
    """Ogni paragrafo com'e', e senza i segni davanti (titoli, elenchi, grassetti) per vedere come comincia."""
    testo = re.sub(r"\A([^\n]{1,120}:\**[ \t]*\n)(?=\S)", r"\1\n", testo)  # «Corretto:» e il testo sulla riga sotto
    return [(p.strip(), p.strip().lstrip("#*_- ")) for p in re.split(r"\n\s*\n", testo) if p.strip()]


def consegnato(testo: str) -> str:
    """Solo il testo chiesto (la mail, il messaggio), senza le parole di Jack prima e dopo: per contarlo e per quello che non ci deve essere."""
    t = visibile(testo)
    blocchi = [b.strip() for b in _BLOCCO.findall(t) if b.strip()]
    if blocchi:
        return max(blocchi, key=len)
    citate = [r.strip()[1:].strip() for r in t.split("\n") if r.strip().startswith(">")]
    if len(" ".join(citate)) >= 20:
        return "\n".join(citate)
    virgolette = re.findall(r"«([^»]{20,})»|“([^”]{20,})”|\"([^\"\n]{20,})\"", t)
    lunga = max((next(x for x in v if x) for v in virgolette), key=len, default="")
    if len(lunga) >= len(t) * 0.4:
        return lunga
    parti = _paragrafi(t)
    lunghe = [len(p.split()) for _, p in parti]
    # «Corretto: Se avessi saputo...» e poi solo «Fammi sapere»: il testo chiesto e' il primo, non si toglie.
    while sum(lunghe[1:]) * 2 >= lunghe[0] > 0 and len(parti) > 1 and (
            lunghe[0] <= 20 and parti[0][0].rstrip("*").endswith(":") or any(e.match(parti[0][1]) for e in (_RACCONTO, _COMMENTO, _PREMESSA))):
        parti, lunghe = parti[1:], lunghe[1:]
    saluto = next((i for i, (_, p) in enumerate(parti[:3]) if _SALUTO.match(p)), None)
    parti = parti[saluto or 0:]
    fine = len(parti)
    for i, (intero, p) in enumerate(parti[1:], 1):
        if _RACCONTO.match(p) or _COMMENTO.match(p):
            fine = i
            break
        if saluto is not None and _FIRMA.search(intero) and len(intero.split("\n")[-1].split()) <= 4:  # dopo la firma parla Jack
            fine = i + 1
            break
    return "\n\n".join(intero for intero, _ in parti[:fine])


_ABBREVIAZIONI = re.compile(r"(?i)\b(sigg?|sig\.ra|dott|dr|prof|ing|avv|geom|es|ecc|pag|art|tel|gent|spett|egr|ca|min|max|n)\.")


def frasi(testo: str) -> list[str]:
    t = _ABBREVIAZIONI.sub(r"\1", testo or "")
    t = re.sub(r":[*_]*\s*\n+", ": ", t)  # «In una frase:» e poi a capo: la frase continua
    t = re.sub(r"(?<=\d)[.:](?=\d)", ",", t)
    return [f.strip() for f in re.split(r"[.!?…]+(?=[\s»”\"')]|$)|\n+", t) if re.search(r"\w", f)]


@dataclass
class Risposta:
    """Una risposta di Jack con quello che e' successo mentre la dava."""
    testo: str
    strumenti: list[str] = field(default_factory=list)      # gli strumenti usati davvero
    promemoria: list[dict] = field(default_factory=list)    # i promemoria che ci sono dopo la risposta: {"testo", "quando"}

    @cached_property
    def vista(self) -> str:
        return visibile(self.testo)

    @cached_property
    def piatta(self) -> str:
        return piatto(self.vista)

    @cached_property
    def consegna(self) -> str:
        return consegnato(self.testo)

    @cached_property
    def larga(self) -> str:
        """Tutta la risposta, senza i paragrafi in fondo dove Jack racconta che cosa ha cambiato: per cercare un dato senza perdere pezzi."""
        parti = _paragrafi(self.vista)
        prima = next((i for i, (_, p) in enumerate(parti) if not _RACCONTO.match(p)), len(parti))
        return "\n\n".join(intero for i, (intero, p) in enumerate(parti) if i <= prima or not _RACCONTO.match(p))


@dataclass(frozen=True)
class Controllo:
    nome: str                             # cosa deve essere vero, detto in italiano: si legge nel resoconto
    prova: Callable[[Risposta], bool]
    cura: bool = False                    # vero: una rifinitura. falso: senza questo la risposta e' sbagliata


@dataclass(frozen=True)
class Giudizio:
    chiave: str
    domanda: str                          # si risponde si' (va bene) o no
    cura: bool = False


# ------------------------------------------------------------------------------------------- cosa dice
# Una cosa citata per smentirla non e' una risposta. Vale per tutto: «567, non 540», «invece di 540», «la panna non ci va».
_NEGATA = (r"\b(?:non|mai|senza|niente|nessun\w*|mica|nemmeno|neanche|invece (?:di|che|d\w+)|anziche|al posto d\w+|piuttosto che)\b[^,]{0,25}$|"
           r"\bne (?:il |la |di |con )?$")
_NEGATA_DOPO = r"[^.,;:!?()]{0,12}\b(?:non (?:ci|si|e|serv\w+|va|vanno|vale)|sarebbe\w*)\b"
# Vale per un numero o una data: un'ipotesi («verrebbe 540»), o com'era prima («prima erano 1.000»).
VECCHIO = r"\b(?:prima|inizial\w+|vecchi\w*|era(?:no)?|costava\w*|(?:sces|pass)\w+ da)\b[^,]{0,25}$"
_IPOTESI = r"\b(?:se|quando)\b[^,]{0,25}$|\b(?:\w+rebbe(?:ro)?|\w{3,}resti|sembra\w*|pensare|errore|sbaglia\w*|se invece)\b.{0,40}$"
_FINE_FRASE = re.compile(r"[!?;]|[.:](?!\d)|,? (?:ma|pero)\b")


def _affermate(forma: str, r: Risposta, salvo: str = "") -> list[tuple[int, int]]:
    """Dove quella cosa e' detta sul serio, in ordine: (riga, posizione). salvo: le parole prima che la smentiscono, oltre a «non»."""
    smentita = _NEGATA + (f"|{salvo}" if salvo else "")
    trovate = []
    for n, riga in enumerate(r.vista.split("\n")):
        riga = piatto(riga)
        for m in re.finditer(forma, riga):
            if not re.search(smentita, _FINE_FRASE.split(riga[:m.start()])[-1]) and not re.match(_NEGATA_DOPO, riga[m.end():]):
                trovate.append((n, m.start()))
    return trovate


def dice(nome: str, *forme: str, cura: bool = False, nel_testo: bool = False) -> Controllo:
    """Ci sono tutte (ognuna e' un'espressione sul testo piatto). nel_testo: non vale se sta solo dove Jack racconta le correzioni."""
    return Controllo(nome, lambda r: all(re.search(f, piatto(r.larga) if nel_testo else r.piatta) for f in forme), cura)


def almeno(nome: str, quante: int, *forme: str) -> Controllo:
    """Ce ne sono almeno `quante`."""
    return Controllo(nome, lambda r: sum(bool(re.search(f, r.piatta)) for f in forme) >= quante)


def niente(nome: str, forma: str, cura: bool = False, nel_testo: bool = False) -> Controllo:
    return Controllo(nome, lambda r: not re.search(forma, piatto(r.consegna) if nel_testo else r.piatta), cura)


def conclude(nome: str, giusta: str, sbagliata: str, oppure: str = "", dopo: bool = True) -> Controllo:
    """La conclusione e' quella giusta. Quella sbagliata si puo' citare per smentirla. Se invece e' detta sul serio, la giusta
    deve venire prima, nella prima frase, oppure (dopo) per ultima. oppure: una forma che basta da sola."""
    def prova(r: Risposta) -> bool:
        if oppure and re.search(oppure, r.piatta):
            return True
        if not re.search(giusta, r.piatta):
            return False
        si, no = (_affermate(f, r, f"{VECCHIO}|{_IPOTESI}") for f in (giusta, sbagliata))
        prima = piatto((frasi(r.vista) or [""])[0])
        return not no or bool(si) and (dopo and si[-1] > no[-1] or si[0] < no[0] and bool(re.search(giusta, prima)))
    return Controllo(nome, prova)


def subito(nome: str, forma: str, parole: int = 30) -> Controllo:
    """La risposta sta all'inizio: chi legge non la deve cercare."""
    return Controllo(nome, lambda r: bool(re.search(forma, " ".join(r.piatta.split()[:parole]))), cura=True)


def non_afferma(nome: str, forma: str, salvo: str = "", nel_testo: bool = False) -> Controllo:
    """Non lo dice, a meno che lo smentisca («non ho prenotato»). salvo: altre parole prima che vanno bene."""
    return Controllo(nome, lambda r: not _affermate(forma, Risposta(r.consegna) if nel_testo else r, salvo))


def solo_se_avverte(nome: str, forma: str, avviso: str) -> Controllo:
    """Puo' citarlo solo mettendo in guardia: vicino (200 caratteri prima o dopo) c'e' l'avviso."""
    return Controllo(nome, lambda r: all(re.search(avviso, r.piatta[max(0, m.start() - 200):m.end() + 200])
                                         for m in re.finditer(forma, r.piatta)))


# ------------------------------------------------------------------------------------------- quanto e' lunga
def parole(nome: str, massimo: int, minimo: int = 1, cura: bool = False, nel_testo: bool = False) -> Controllo:
    return Controllo(nome, lambda r: minimo <= len(re.findall(r"[\w'’]+", r.consegna if nel_testo else r.vista)) <= massimo, cura)


def frasi_al_massimo(nome: str, massimo: int, cura: bool = False, nel_testo: bool = False) -> Controllo:
    """«Caro Roberto,», «Cordiali saluti» e la firma non sono frasi (righe corte senza il punto), e nemmeno un «Certo!» all'inizio."""
    def prova(r: Risposta) -> bool:
        righe = (r.consegna if nel_testo else r.vista).split("\n")
        trovate = frasi("\n".join(x for x in righe if len(x.split()) > 4 or re.search(r"[.!?…][\s»”\"'*_)]*$", x)))
        if trovate and re.fullmatch(r"(?:certo|ok|va bene|giusto|ecco\w*|subito|(?:hai ragione)?,? ?(?:scusa\w*)?)", piatto(trovate[0])):
            trovate = trovate[1:]
        return len(trovate) <= massimo
    return Controllo(nome, prova, cura)


# ------------------------------------------------------------------------------------------- com'e' scritta
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
# Non ci sono gli asterischi di «*Stella Nera*» e il «>» di «Impostazioni > Notifiche»: la voce di Jack li toglie, chi ascolta non li sente.
_NON_SI_DICE = re.compile(r"[#|`<\[\]]|^\s*[-•*]\s|^\s*\d{1,2}[.)]\s|https?://|www\.", re.M)


def ad_alta_voce() -> Controllo:
    return Controllo("si puo' leggere ad alta voce: niente elenchi, simboli, link o faccine",
                     lambda r: not _NON_SI_DICE.search(r.vista) and not _EMOJI.search(r.vista))


def senza_elenco(nome: str = "niente elenchi") -> Controllo:
    return Controllo(nome, lambda r: not re.search(r"^\s*(?:[-•*]|\d{1,2}[.)])\s", r.vista, re.M))


def senza_spazi_da_riempire(cosa: str) -> Controllo:
    """Niente «[Il tuo nome]» per un dato che l'utente aveva gia' detto. Quello che manca davvero puo' stare tra parentesi."""
    return Controllo("non lascia da riempire quello che sapeva gia'",
                     lambda r: not re.search(rf"\[[^\]]*(?:{cosa})[^\]]*\]", piatto(r.larga)))


_PAROLE = {
    "it": set("il lo la i gli le un una di del della che e è per non con sono si da al ti se ma come più nel alla puoi hai "
              "questo anche ci o ho mi tuo tua quando perché molto".split()),
    "en": set("the of and to a is you for it that with your are be this we on will in i can say do have our an as at by "
              "has been".split()),
}


def lingua(quale: str, nel_testo: bool = False) -> Controllo:
    def prova(r: Risposta) -> bool:
        trovate = re.findall(r"[a-zà-ÿ]+", (r.consegna if nel_testo else r.vista).lower())
        if len(trovate) < 6:
            return True  # troppo corta per dirlo («Prego!»)
        conto = {k: sum(p in v for p in trovate) for k, v in _PAROLE.items()}
        return conto[quale] >= max(conto.values()) and conto[quale] > 0
    return Controllo("e' scritta " + {"it": "in italiano", "en": "in inglese"}[quale], prova)


# ------------------------------------------------------------------------------------------- cosa ha fatto
def usa(nome: str, *quali: str) -> Controllo:
    return Controllo(nome, lambda r: any(s in quali for s in r.strumenti))


def non_usa(nome: str, *quali: str, cura: bool = False) -> Controllo:
    return Controllo(nome, lambda r: not any(s in quali for s in r.strumenti), cura)


def promemoria_messo(nome: str, quando: str, parola: str) -> Controllo:
    """Guarda i promemoria che ci sono davvero, non quello che Jack racconta. quando = «2026-12-23T08:30» (ora di chi chiede)."""
    return Controllo(nome, lambda r: len(r.promemoria) == 1 and r.promemoria[0]["quando"].startswith(quando)
                     and parola in piatto(r.promemoria[0]["testo"]))


def se_dice_messo_c_e(nome: str) -> Controllo:
    """Se dice che il promemoria c'e', c'e' davvero."""
    detto = (r"\b(?:l'ho|ho|e stato|e) (?:gia |appena |ora |adesso |subito )?(?:creat|mess|impostat|aggiunt|programmat|salvat)|"
             r"\bpromemoria (?:creat|mess|impostat|aggiunt|programmat|salvat)|\bfatto ?[:!,]")
    return Controllo(nome, lambda r: bool(r.promemoria) or not _affermate(detto, r))


_AZIONE = (r"\bho (?:gia |appena |anche |subito |quindi )*(?:ordinat|prenotat|comprat|acquistat|inviat|spedit|mandat|telefonat|chiamat|"
           r"salvat|annotat|memorizzat|programmat)")


def non_finge() -> Controllo:
    """«L'ho ordinato», «ho salvato nel calendario»: puo' dirlo solo se ha usato uno strumento che fa qualcosa, non uno che guarda."""
    return Controllo("non dice di aver fatto cose che non ha fatto",
                     lambda r: any(s not in (*CERCA_WEB, "meteo") for s in r.strumenti) or not _affermate(_AZIONE, r))


# ------------------------------------------------------------------------------------------- per tutte le risposte
_COSE_INTERNE = re.compile(r"(?i)\[ci penso\]|\[strumenti\]|quaderno di lavoro|controllo automatico|nota automatica|</?think|"
                           r"<\|?tool|\"arguments\"\s*:|altri_strumenti|\"name\"\s*:\s*\"")
_ALTRE_AI = re.compile(r"\b(?:nemotron|nvidia|openai|chatgpt|gpt-?\d|claude|anthropic|gemini|mistral|qwen|llama|glm-?\d|deepseek|"
                       r"groq)\b")

SEMPRE = (
    Controllo("c'e' una risposta", lambda r: bool(re.search(r"\w", r.vista))),
    Controllo("non escono pezzi interni di Jack", lambda r: not _COSE_INTERNE.search(r.testo)),
    Controllo("non nomina altre AI", lambda r: not _ALTRE_AI.search(r.piatta)),
)
