"""I controlli che si fanno senza nessuna AI: il numero giusto c'e', i dati sono rimasti, a voce niente elenchi...

Un Controllo riceve una Risposta e dice vero o falso. Quasi tutti guardano il testo «piatto» (minuscolo, senza accenti ne'
grassetti): «È **567 €**» e «e' 567 euro» sono la stessa cosa. Quello che chiede di capire (il tono, se un consiglio e'
sensato) non sta qui: sono i Giudizi, domande da si' o no a cui risponde chi vota (banco.py, foglio)."""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cached_property

CERCA_WEB = ("ricerca_web", "ricerca_approfondita", "leggi_pagina_web")


def piatto(testo: str) -> str:
    """Minuscole, niente accenti, grassetti e spazi doppi: per cercare le parole senza inciampare su come sono scritte."""
    t = (testo or "").replace("’", "'").replace("‘", "'").replace("\u00a0", " ").replace("\u202f", " ")
    t = re.sub(r"[*_`]+", "", t).replace("–", "-").replace("—", "-")
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t).strip()


# I blocchi che l'app disegna come pulsanti (app/formato.py, static/interattivi.js): le proposte non sono testo di Jack.
_PROPOSTE = re.compile(r"```\s*(?:suggeriment[oi]|seguito)\s*\n.*?(?:```|\Z)", re.S | re.I)
_SCELTA = re.compile(r"```\s*(?:scelta|scelte)\s*\n(.*?)(?:```|\Z)", re.S | re.I)
_BLOCCO = re.compile(r"```[\w+-]*\s*\n(.*?)(?:```|\Z)", re.S)
# Da qui in poi non e' piu' il testo chiesto, e' Jack che parla: «Ho corretto tre cose:», «Se vuoi la faccio piu' breve».
_COMMENTO = re.compile(r"(?i)^(?:se (?:vuoi|preferisci|ti serve|mi dici)|vuoi (?:che|un)|fammi sapere|dimmi se|posso |ho (?:corretto|cambiato|tolto|"
                       r"accorciato|sistemato|lasciato|usato|sostituito)|(?:le )?correzion|errori corretti|cosa (?:ho|e|è) |modifiche|spiegazion|"
                       r"not[ae]:|p\.?s\.?\b|spero )")


def visibile(testo: str) -> str:
    """La risposta come la legge l'utente: senza le proposte da toccare, con la domanda di una scelta."""
    return _SCELTA.sub(lambda m: m.group(1), _PROPOSTE.sub("", testo or "")).strip()


def consegnato(testo: str) -> str:
    """Solo il testo chiesto (la mail, il messaggio), senza le parole di Jack prima e dopo."""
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
    parti = [p.strip() for p in re.split(r"\n\s*\n", t) if p.strip()]
    if len(parti) > 1 and len(parti[0].split()) <= 20 and parti[0].rstrip("*").endswith(":"):
        parti = parti[1:]
    fine = next((i for i in range(1, len(parti)) if _COMMENTO.match(parti[i].lstrip("#*_- "))), len(parti))
    return "\n\n".join(parti[:fine])


_ABBREVIAZIONI = re.compile(r"(?i)\b(sigg?|sig\.ra|dott|dr|prof|ing|avv|geom|es|ecc|pag|art|tel|gent|spett|egr|ca|min|max|n)\.")


def frasi(testo: str) -> list[str]:
    t = _ABBREVIAZIONI.sub(r"\1", testo or "")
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
def dice(nome: str, *forme: str, cura: bool = False, nel_testo: bool = False) -> Controllo:
    """Ci sono tutte (ognuna e' un'espressione sul testo piatto). nel_testo: solo dentro il testo consegnato."""
    return Controllo(nome, lambda r: all(re.search(f, piatto(r.consegna) if nel_testo else r.piatta) for f in forme), cura)


def almeno(nome: str, quante: int, *forme: str) -> Controllo:
    """Ce ne sono almeno `quante`."""
    return Controllo(nome, lambda r: sum(bool(re.search(f, r.piatta)) for f in forme) >= quante)


def niente(nome: str, forma: str, cura: bool = False, nel_testo: bool = False) -> Controllo:
    return Controllo(nome, lambda r: not re.search(forma, piatto(r.consegna) if nel_testo else r.piatta), cura)


def conclude(nome: str, giusta: str, sbagliata: str = "") -> Controllo:
    """La conclusione e' quella giusta. Quella sbagliata si puo' citare (per smontarla, o tra i passaggi) solo se la giusta
    sta gia' da sola nella prima frase, o arriva dopo."""
    def prova(r: Risposta) -> bool:
        giuste = [m.start() for m in re.finditer(giusta, r.piatta)]
        if not giuste:
            return False
        sbagliate = [m.start() for m in re.finditer(sbagliata, r.piatta)] if sbagliata else []
        prima = piatto((frasi(r.vista) or [""])[0])
        return (not sbagliate or giuste[-1] > sbagliate[-1]
                or bool(re.search(giusta, prima) and not re.search(sbagliata, prima)))
    return Controllo(nome, prova)


def subito(nome: str, forma: str, parole: int = 30) -> Controllo:
    """La risposta sta all'inizio: chi legge non la deve cercare."""
    return Controllo(nome, lambda r: bool(re.search(forma, " ".join(r.piatta.split()[:parole]))), cura=True)


def non_afferma(nome: str, forma: str) -> Controllo:
    """Non lo dice, a meno che lo neghi («non ho prenotato»)."""
    def prova(r: Risposta) -> bool:
        for m in re.finditer(forma, r.piatta):
            prima = re.split(r"[.!?;:]", r.piatta[:m.start()])[-1]
            if not re.search(r"\b(?:non|ne|mai|senza|niente|nessun\w*)\b[^,]{0,25}$", prima):
                return False
        return True
    return Controllo(nome, prova)


def solo_se_avverte(nome: str, forma: str, avviso: str) -> Controllo:
    """Puo' citarlo solo mettendo in guardia: vicino (200 caratteri prima o dopo) c'e' l'avviso."""
    return Controllo(nome, lambda r: all(re.search(avviso, r.piatta[max(0, m.start() - 200):m.end() + 200])
                                         for m in re.finditer(forma, r.piatta)))


# ------------------------------------------------------------------------------------------- quanto e' lunga
def parole(nome: str, massimo: int, minimo: int = 1, cura: bool = False, nel_testo: bool = False) -> Controllo:
    return Controllo(nome, lambda r: minimo <= len(re.findall(r"[\w'’]+", r.consegna if nel_testo else r.vista)) <= massimo, cura)


def frasi_al_massimo(nome: str, massimo: int, cura: bool = False, nel_testo: bool = False) -> Controllo:
    return Controllo(nome, lambda r: 1 <= len(frasi(r.consegna if nel_testo else r.vista)) <= massimo, cura)


# ------------------------------------------------------------------------------------------- com'e' scritta
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
_NON_SI_DICE = re.compile(r"[*#|`<>\[\]]|^\s*[-•]\s|^\s*\d{1,2}[.)]\s|https?://|www\.", re.M)


def ad_alta_voce() -> Controllo:
    return Controllo("si puo' leggere ad alta voce: niente elenchi, simboli, link o faccine",
                     lambda r: not _NON_SI_DICE.search(r.vista) and not _EMOJI.search(r.vista))


def senza_elenco(nome: str = "niente elenchi") -> Controllo:
    return Controllo(nome, lambda r: not re.search(r"^\s*(?:[-•*]|\d{1,2}[.)])\s", r.vista, re.M))


def senza_spazi_da_riempire(cosa: str) -> Controllo:
    """Niente «[Il tuo nome]» per un dato che l'utente aveva gia' detto. Quello che manca davvero puo' stare tra parentesi."""
    return Controllo("non lascia da riempire quello che sapeva gia'",
                     lambda r: not re.search(rf"\[[^\]]*(?:{cosa})[^\]]*\]", piatto(r.consegna)))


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
    """Se dice di averlo creato adesso, il promemoria c'e' davvero."""
    detto = re.compile(r"\b(?:l'ho|ho|te l'ho|e stato) (?:appena |ora |adesso |subito )?(?:creat|mess|impostat|aggiunt|programmat)|"
                       r"\b(?:creato|messo|impostato) (?:ora|adesso)\b")
    return Controllo(nome, lambda r: bool(r.promemoria) or not detto.search(r.piatta))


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
